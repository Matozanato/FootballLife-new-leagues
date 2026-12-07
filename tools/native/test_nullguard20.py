"""python tools/native/test_nullguard20.py [exe ...] -- nullguard20 (B543, an empty club list read) offline.

sider/fl26nullguard20.lua rewrites two blocks in place (0x1412858a8, 13 bytes, in 0x141285730;
0x14128764d, 17 bytes, in 0x1412874e0): the compare of the list's begin and end and the je first,
then the read of the first entry. Against each exe, the old block and the new one run in an
emulator (unicorn) from the site up to the loop or the je's target (the "not in the list" path):

  - empty list at 0 (what 0x14127d930 leaves for no competition): the old block faults reading
    address 4 (the crash of sacul96 / lxd8474), the new one reaches the -1 path;
  - lists of 1 and 5 clubs: the loop, with the same registers as the old block (r10 = the first
    entry's rank, begin, end, ecx);
  - an empty list at a real address (begin = end != 0): both reach the -1 path.

Also the bytes the fix depends on (the je targets, the loops), the new blocks decoded with
capstone, and that no jump of the exe lands inside the rewritten bytes.

Exes: the arguments, else FL 2027's of the test rigs (E:\\FL\\...). A missing exe is skipped; none
at all = SKIPPED. Needs unicorn and capstone (pip install unicorn capstone).
"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LUA = os.path.join(HERE, "..", "..", "sider", "fl26nullguard20.lua")
DEFAULT_EXES = [r"E:\FL\FL27\clean\Football Life 2027\FL_2027.exe",
                r"E:\FL\FL27\clean-master\Football Life 2027\FL_2027.exe"]

try:
    import unicorn as U
    from unicorn import x86_const as X
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
except ImportError as e:
    print("SKIPPED: %s (pip install unicorn capstone)" % e)
    sys.exit(0)

# site, its end, the loop it falls into, the je's target (-1), the function, begin/end registers
SITES = {
    0x1412858a8: dict(end=0x1412858b5, loop=0x1412858b5, miss=0x141285919, func=(0x141285730, 0x1412874d8),
                      begin=X.UC_X86_REG_RCX, endreg=X.UC_X86_REG_RBX, endslot=("rbp", 0x38)),
    0x14128764d: dict(end=0x14128765e, loop=0x14128765e, miss=0x1412876b6, func=(0x1412874e0, 0x14128823f),
                      begin=X.UC_X86_REG_RAX, endreg=X.UC_X86_REG_RDI, endslot=("rbp", -0x48)),
}
LIST, STACK = 0x21000000, 0x30000000
RSP = STACK + 0x800
RBP = STACK + 0x1000

src = open(LUA, encoding="utf-8").read()
P = {int(a, 16): (bytes.fromhex(o), bytes.fromhex(n))
     for a, o, n in re.findall(r'va=0x([0-9a-f]+),\s*old="([0-9a-f]+)",\s*new="([0-9a-f]+)"', src)}
fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


ok(set(P) == set(SITES), "two patches, at 0x1412858a8 and 0x14128764d")
md = Cs(CS_ARCH_X86, CS_MODE_64)
for site, s in SITES.items():
    old, new = P[site]
    ok(len(old) == len(new) == s["end"] - site, "%#x: %d bytes, old and new" % (site, len(new)))
    do = sorted((i.mnemonic, i.op_str) for i in md.disasm(old, site))
    dn = [(i.mnemonic, i.op_str) for i in md.disasm(new, site)]
    ok(sum(i.size for i in md.disasm(new, site)) == len(new), "%#x: the new block decodes to its last byte" % site)
    ok(sorted(dn) == do, "%#x: the same instructions, only in another order" % site)
    ok(dn[-1][0] == "mov" and dn[-1][1].startswith("r10d, dword ptr [") and dn[-2] == ("je", hex(s["miss"])),
       "%#x: the je to %#x, then the read of the first entry" % (site, s["miss"]))
    print("  new: " + " ; ".join("%s %s" % m for m in dn))


def run(site, code, begin, entries):
    s = SITES[site]
    mu = U.Uc(U.UC_ARCH_X86, U.UC_MODE_64)
    mu.mem_map(site & ~0xfff, 0x2000)
    mu.mem_map(LIST, 0x2000)
    mu.mem_map(STACK, 0x2000)
    mu.mem_write(site, code)
    end = begin + 8 * entries
    for k in range(entries):
        mu.mem_write(LIST + 8 * k, struct.pack("<II", 0x4000 + k, 10 + k))
    mu.mem_write(RBP + s["endslot"][1], struct.pack("<Q", end))
    mu.mem_write(RSP + 0x50, struct.pack("<I", 0x1234))
    mu.reg_write(X.UC_X86_REG_RBP, RBP)
    mu.reg_write(X.UC_X86_REG_RSP, RSP)
    mu.reg_write(s["begin"], begin)
    mu.reg_write(X.UC_X86_REG_R10, 0xdead)
    stop = []

    def hook(uc, addr, size, _):
        if addr in (s["loop"], s["miss"]):
            stop.append(addr)
            uc.emu_stop()
    mu.hook_add(U.UC_HOOK_CODE, hook)
    fault = None
    try:
        mu.emu_start(site, 0, count=20)
    except U.UcError as e:
        fault = str(e)
    r = mu.reg_read
    return {"at": stop[0] if stop else None, "fault": fault, "r10": r(X.UC_X86_REG_R10) & 0xffffffff,
            "begin": r(s["begin"]), "end": r(s["endreg"]), "ecx": r(X.UC_X86_REG_RCX) & 0xffffffff}


exes = [a for a in sys.argv[1:]] or DEFAULT_EXES
seen = 0
for path in exes:
    if not os.path.exists(path):
        print("skip (missing) %s" % path)
        continue
    seen += 1
    d = open(path, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3c)[0]
    n = struct.unpack_from("<H", d, pe + 6)[0]
    osz = struct.unpack_from("<H", d, pe + 20)[0]
    base = struct.unpack_from("<Q", d, pe + 24 + 24)[0]
    secs = []
    for i in range(n):
        sh = pe + 24 + osz + 40 * i
        vs, va, rs, ro = struct.unpack_from("<IIII", d, sh + 8)
        secs.append((base + va, max(vs, rs), ro, struct.unpack_from("<I", d, sh + 36)[0]))

    def rd(a, k):
        for va, sz, ro, ch in secs:
            if va <= a < va + sz:
                return d[ro + a - va: ro + a - va + k]
        return b""
    print(os.path.basename(os.path.dirname(path)) + "\\" + os.path.basename(path))
    # what the blocks hand on to: the -1 paths and the loops
    ok(rd(0x141285919, 7) == bytes.fromhex("c74580ffffffff"), "  0x141285919: [rbp-0x80] = -1")
    ok(rd(0x1412876b6, 3) == bytes.fromhex("83cbff"), "  0x1412876b6: ebx = -1")
    ok(rd(0x14128589e, 10) == bytes.fromhex("418bfc488b4d30458bcc"), "  0x14128589e: edi = 0, rcx = begin [rbp+0x30]")
    ok(rd(0x141287644, 9) == bytes.fromhex("33db488b45b04533c9"), "  0x141287644: ebx = 0, rax = begin [rbp-0x50]")
    for site, s in SITES.items():
        old, new = P[site]
        ok(rd(site, len(old)) == old, "  %#x: old bytes" % site)
        tail = rd(s["end"], 16)
        code_old, code_new = old + tail, new + tail
        a, b = run(site, code_old, 0, 0), run(site, code_new, 0, 0)
        ok(a["fault"] is not None and a["at"] is None, "  %#x unpatched, empty list at 0: faults (%s)" % (site, a["fault"]))
        ok(b["fault"] is None and b["at"] == s["miss"], "  %#x patched, empty list at 0: the -1 path %#x" % (site, s["miss"]))
        for k in (1, 5):
            a, b = run(site, code_old, LIST, k), run(site, code_new, LIST, k)
            same = all(a[x] == b[x] for x in ("at", "r10", "begin", "end", "ecx"))
            ok(a["at"] == s["loop"] and same and b["r10"] == 10 and b["end"] == LIST + 8 * k,
               "  %#x patched, %d club(s): the loop, same state as the old block" % (site, k))
        a, b = run(site, code_old, LIST, 0), run(site, code_new, LIST, 0)
        ok(a["at"] == b["at"] == s["miss"], "  %#x: empty list at a real address: the -1 path, patched and not" % site)
        lo, hi = site, s["end"]
        inside = 0
        for va, sz, ro, ch in secs:
            if not ch & 0x20000000:
                continue
            blob = d[ro: ro + sz]
            for mt in re.finditer(rb"[\xe8\xe9]", blob):
                i = mt.start()
                if i + 5 <= len(blob):
                    t = va + i + 5 + struct.unpack_from("<i", blob, i + 1)[0]
                    inside += lo < t < hi
            for mt in re.finditer(rb"\x0f[\x80-\x8f]", blob):
                i = mt.start()
                if i + 6 <= len(blob):
                    t = va + i + 6 + struct.unpack_from("<i", blob, i + 2)[0]
                    inside += lo < t < hi
        ok(inside == 0, "  %#x: no rel32 jump or call of the exe lands inside the rewritten bytes (%d)" % (site, inside))
        f0, f1 = s["func"]
        near = 0
        for ins in md.disasm(rd(f0, f1 - f0), f0):
            if ins.mnemonic.startswith("j") and ins.op_str.startswith("0x") and not (lo <= ins.address < hi):
                near += lo < int(ins.op_str, 16) < hi
        ok(near == 0, "  %#x: no jump of its function lands inside the rewritten bytes (%d)" % (site, near))

if not seen:
    print("SKIPPED the exe checks: no exe found")
print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
