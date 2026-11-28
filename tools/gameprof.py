r"""python gameprof.py <pid | exe name> <out.txt> [--every 0.02] [--seconds 900] [--stop-file PATH]
                    [--depth 32] [--all-threads]

Where the game spends a slow stretch (mato 22.11.2026: "Morat cemo malo i na loading vremenima
poraditi ocito, ocito ljude muci kroz master lugu"). The notes of 15.11. (notes/loading-vremena-1511.md
section 6) could not say what the game does in the 220-350 s after a new Master League's manager is
confirmed, in the fixed part of a Next, or on the red screen after Skip Match: sider.log has no times
and the game no symbols. This samples it instead.

Every --every seconds each thread that took processor since the sample before is suspended, its stack
walked (dbghelp StackWalk64 with the module's own unwind data, as hangstacks.py), and resumed. At the
end (--seconds, the --stop-file appearing, the process gone, or Ctrl+C) the report says:
  - per thread: samples and processor taken;
  - SELF: the function the busy thread was in (the top frame), counted;
  - INCLUSIVE: every function on the stack, once per sample -- a slow loop and all its callers;
  - the commonest stacks (top 6 frames).
A function is "module!0xVA" of its start (the module's .pdata via SymFunctionTableAccess64); for the
game's exe the VA is the preferred one (0x140000000 + rva), the address our disassembly uses.
A sample file (<out>.raw, one line per sample: time, thread, frames) stays for a second look per phase.

Read-only for the target apart from the short suspend of each sampled thread. Windows, 64-bit.
"""
import collections
import ctypes as C
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hangstacks as H

EXE_VA = 0x140000000
H.k32.WaitForSingleObject.restype, H.k32.WaitForSingleObject.argtypes = C.c_ulong, [C.c_void_p, C.c_ulong]


class RUNTIME_FUNCTION(C.Structure):
    _fields_ = [("BeginAddress", C.c_ulong), ("EndAddress", C.c_ulong), ("UnwindData", C.c_ulong)]


class Prof:
    def __init__(self, pid, depth):
        self.pid, self.depth = pid, depth
        self.hp = H.k32.OpenProcess(H.PROCESS_ALL, False, pid)
        if not self.hp:
            raise SystemExit("cannot open process %d (error %d)" % (pid, C.get_last_error()))
        H.dbg.SymInitialize(self.hp, None, True)
        buf = C.create_string_buffer(1232 + 16)
        self._buf = buf
        b = C.addressof(buf)
        self.ctx = b + (16 - b % 16) % 16
        self.cpu = {}
        self.taken = collections.Counter()
        self.samples = collections.Counter()
        self.handles = {}
        self.modinfo = {}
        self.fstart = {}
        self.tids, self.tids_at = [], -1.0

    def thread(self, tid):
        h = self.handles.get(tid)
        if h is None:
            h = H.k32.OpenThread(H.THREAD_ALL, False, tid)
            self.handles[tid] = h
        return h

    def alive(self):
        return H.k32.WaitForSingleObject(self.hp, 0) != 0      # 0 = signalled = the process ended

    def busy(self, all_threads, now=0.0):
        if now - self.tids_at >= 1.0:                       # the thread list once a second: a
            self.tids, self.tids_at = H.threads_of(self.pid), now   # snapshot of all of Windows' threads is slow
        out = []
        for tid in self.tids:
            h = self.thread(tid)
            if not h:
                continue
            u, k = H.cpu(h)
            was = self.cpu.get(tid)
            self.cpu[tid] = u + k
            if was is not None:
                self.taken[tid] += u + k - was
            if all_threads or (was is not None and u + k - was > 0):
                out.append((tid, h))
        return out

    def stack(self, h):
        if H.k32.SuspendThread(h) == 0xFFFFFFFF:
            return None
        frames = []
        try:
            C.memset(self.ctx, 0, 1232)
            C.c_ulong.from_address(self.ctx + 0x30).value = H.CONTEXT_FULL
            if not H.k32.GetThreadContext(h, self.ctx):
                return None
            sf = H.STACKFRAME64()
            sf.AddrPC.Offset, sf.AddrPC.Mode = C.c_ulonglong.from_address(self.ctx + 0xF8).value, 3
            sf.AddrStack.Offset, sf.AddrStack.Mode = C.c_ulonglong.from_address(self.ctx + 0x98).value, 3
            sf.AddrFrame.Offset, sf.AddrFrame.Mode = C.c_ulonglong.from_address(self.ctx + 0xA0).value, 3
            for _ in range(self.depth):
                if not H.dbg.StackWalk64(H.AMD64, self.hp, h, C.byref(sf), self.ctx, None,
                                         H.dbg.SymFunctionTableAccess64, H.dbg.SymGetModuleBase64, None):
                    break
                if not sf.AddrPC.Offset:
                    break
                frames.append(sf.AddrPC.Offset)
        finally:
            H.k32.ResumeThread(h)
        return frames

    def module(self, addr):
        base = H.dbg.SymGetModuleBase64(self.hp, addr)
        if not base:
            return 0, "?"
        m = self.modinfo.get(base)
        if m is None:
            mod = H.IMAGEHLP_MODULE64()
            mod.SizeOfStruct = 0x248
            name = "?"
            if H.dbg.SymGetModuleInfo64(self.hp, addr, C.byref(mod)):
                name = mod.ModuleName.decode("ascii", "replace")
            m = self.modinfo[base] = name
        return base, m

    def func(self, addr):
        """module!0xSTART of the function holding addr (exe: the preferred VA)"""
        got = self.fstart.get(addr)
        if got:
            return got
        base, mod = self.module(addr)
        rf = H.dbg.SymFunctionTableAccess64(self.hp, addr) if base else None
        if rf:
            start = RUNTIME_FUNCTION.from_address(rf).BeginAddress
        else:
            start = (addr - base) if base else addr
        if base and mod.lower().startswith("fl_20"):
            got = "%s!0x%x" % (mod, EXE_VA + start)
        elif base:
            got = "%s+0x%x" % (mod, start)
        else:
            got = "0x%x" % addr
        self.fstart[addr] = got
        return got

    def here(self, addr):
        base, mod = self.module(addr)
        if base and mod.lower().startswith("fl_20"):
            return "0x%x" % (EXE_VA + addr - base)
        return "%s+0x%x" % (mod, addr - base) if base else "0x%x" % addr


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    target, out = argv[0], argv[1]
    opt = {"--every": "0.02", "--seconds": "900", "--stop-file": "", "--depth": "32"}
    all_threads = "--all-threads" in argv
    for i, a in enumerate(argv):
        if a in opt and i + 1 < len(argv):
            opt[a] = argv[i + 1]
    every, seconds, depth = float(opt["--every"]), float(opt["--seconds"]), int(opt["--depth"])
    stop = opt["--stop-file"]
    if target.isdigit():
        pid = int(target)
    else:
        got = H.pid_of(target)
        if not got:
            print("no process", target)
            return 1
        pid = got[0][0]
    p = Prof(pid, depth)
    raw = open(out + ".raw", "w", encoding="utf-8")
    t0 = time.perf_counter()
    stacks = []
    why = "the time limit"
    p.busy(all_threads)                                  # the first processor reading of every thread
    try:
        while True:
            time.sleep(every)
            now = time.perf_counter() - t0
            if now > seconds:
                break
            if stop and os.path.exists(stop):
                why = "the stop file"
                break
            if not p.alive():
                why = "the process gone"
                break
            for tid, h in p.busy(all_threads, now):
                fr = p.stack(h)
                if not fr:
                    continue
                p.samples[tid] += 1
                stacks.append((now, tid, fr))
                raw.write("%.3f %d %s\n" % (now, tid, " ".join(p.here(a) for a in fr)))
    except KeyboardInterrupt:
        why = "Ctrl+C"
    raw.close()
    span = time.perf_counter() - t0
    self_c, incl_c, stack_c = collections.Counter(), collections.Counter(), collections.Counter()
    for _, tid, fr in stacks:
        fs = [p.func(a) for a in fr]
        self_c[fs[0]] += 1
        for f in set(fs):
            incl_c[f] += 1
        stack_c[" < ".join(fs[:6])] += 1
    n = len(stacks) or 1
    with open(out, "w", encoding="utf-8") as f:
        f.write("gameprof: pid %d, %.1f s, every %.3f s, stopped by %s, %d samples\n\n"
                % (pid, span, every, why, len(stacks)))
        f.write("threads (samples, processor taken while sampled):\n")
        for tid, c in p.samples.most_common(12):
            f.write("  %6d  %6d samples  %7.1f s cpu\n" % (tid, c, p.taken[tid]))
        f.write("\nSELF (the function the thread was in), top 40:\n")
        for fn, c in self_c.most_common(40):
            f.write("  %5.1f %%  %6d  %s\n" % (100.0 * c / n, c, fn))
        f.write("\nINCLUSIVE (on the stack), top 60:\n")
        for fn, c in incl_c.most_common(60):
            f.write("  %5.1f %%  %6d  %s\n" % (100.0 * c / n, c, fn))
        f.write("\nSTACKS (top 6 frames, innermost first), top 30:\n")
        for st, c in stack_c.most_common(30):
            f.write("  %5.1f %%  %6d  %s\n" % (100.0 * c / n, c, st))
    for h in p.handles.values():
        if h:
            H.k32.CloseHandle(h)
    H.dbg.SymCleanup(p.hp)
    H.k32.CloseHandle(p.hp)
    print("gameprof: %d samples in %.1f s (%s) -> %s" % (len(stacks), span, why, out))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
