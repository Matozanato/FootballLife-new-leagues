"""python tools/native/test_nullguard16.py [exe ...] -- nullguard16 (BAL Copa Chile crash) offline.

sider/fl26nullguard16.lua's stub is run in an emulator (unicorn), entered through the site's new
jmp at 0x141333ce3, over a match record in memory:

  - both sides known, sil 0: back at 0x141333ce8 (the simulation), the counter untouched;
  - sil 1 (the loop's own "leave it"): 0x141333d4e, counter untouched;
  - home 0xffffffff, away 0xffffffff, both: 0x141333d4e, counter + 1 each;
  - rbx, rsi and the stack pointer as they went in.

Against each exe: the site's old bytes, the loop around it (the record read at 0x141333cd9, the
jne to 0x141333d4e), and that no rel32 jump or call of the exe lands inside the 5 rewritten bytes.

Exes: the arguments, else FL 2027's of the test rigs (E:\\FL\\...). A missing exe is skipped; none
at all = SKIPPED. Needs unicorn (pip install unicorn).
"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LUA = os.path.join(HERE, "..", "..", "sider", "fl26nullguard16.lua")
DEFAULT_EXES = [r"E:\FL\FL27\clean\Football Life 2027\FL_2027.exe",
                r"E:\FL\FL27\clean-master\Football Life 2027\FL_2027.exe"]

try:
    import unicorn as U
    from unicorn import x86_const as X
except ImportError as e:
    print("SKIPPED: %s (pip install unicorn)" % e)
    sys.exit(0)

SITE, BACK, SKIP = 0x141333ce3, 0x141333ce8, 0x141333d4e
PAGE, COUNTER = 0x164400000, 0x164400040
REC, STACK = 0x20000000, 0x30000000

src = open(LUA, encoding="utf-8").read()
P = {int(a, 16): (bytes.fromhex(o), bytes.fromhex(n))
     for a, o, n in re.findall(r'va=0x([0-9a-f]+),\s*old="([0-9a-f]+)",\s*new="([0-9a-f]+)"', src)}
fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


def run(home, away, sil):
    mu = U.Uc(U.UC_ARCH_X86, U.UC_MODE_64)
    mu.mem_map(SITE & ~0xfff, 0x1000)
    mu.mem_map(PAGE, 0x1000)
    mu.mem_map(REC, 0x1000)
    mu.mem_map(STACK, 0x2000)
    mu.mem_write(SITE, P[SITE][1])
    mu.mem_write(PAGE, P[PAGE][1])
    mu.mem_write(REC, struct.pack("<IIHBBIIII", 68412, 0x40330044, 2026, 9, 2, 1, 19, home, away))
    mu.reg_write(X.UC_X86_REG_RBX, REC)
    mu.reg_write(X.UC_X86_REG_RSI, sil)
    mu.reg_write(X.UC_X86_REG_RSP, STACK + 0x1000)
    end = []

    def code(uc, addr, size, _):
        if addr in (BACK, SKIP):
            end.append(addr)
            uc.emu_stop()
    mu.hook_add(U.UC_HOOK_CODE, code)
    mu.emu_start(SITE, 0, count=64)
    regs = (mu.reg_read(X.UC_X86_REG_RBX), mu.reg_read(X.UC_X86_REG_RSI), mu.reg_read(X.UC_X86_REG_RSP))
    return (end[0] if end else None), struct.unpack("<I", mu.mem_read(COUNTER, 4))[0], regs


ok(set(P) == {SITE, PAGE}, "two patches: the site and the stub")
ok(P[PAGE][0] == bytes(len(P[PAGE][1])), "the stub's old bytes are the empty page")
ok(SITE + 5 + struct.unpack("<i", P[SITE][1][1:5])[0] == PAGE and P[SITE][1][0] == 0xe9, "the site jumps to the stub")
KNOWN = 0x47b70842
for home, away, sil, want, cnt, what in (
        (0x2240126, KNOWN, 0, BACK, 0, "both sides known: simulated"),
        (0x2240126, KNOWN, 1, SKIP, 0, "sil set: unplayed, as the game does"),
        (0xffffffff, KNOWN, 0, SKIP, 1, "home to be decided: unplayed, counted"),
        (KNOWN, 0xffffffff, 0, SKIP, 1, "away to be decided: unplayed, counted"),
        (0xffffffff, 0xffffffff, 0, SKIP, 1, "both to be decided: unplayed, counted"),
        (0xffffffff, KNOWN, 0x100, SKIP, 1, "only sil (not esi's upper bits) is the loop's test")):
    at, n, regs = run(home, away, sil)
    ok(at == want and n == cnt and regs == (REC, sil, STACK + 0x1000),
       "%s (ended at %s, counter %d)" % (what, hex(at) if at else None, n))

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
        s = pe + 24 + osz + 40 * i
        vs, va, rs, ro, ch = struct.unpack_from("<IIII", d, s + 8) + (struct.unpack_from("<I", d, s + 36)[0],)
        secs.append((base + va, max(vs, rs), ro, ch))

    def rd(a, k):
        for va, sz, ro, ch in secs:
            if va <= a < va + sz:
                return d[ro + a - va: ro + a - va + k]
        return b""
    print(os.path.basename(os.path.dirname(path)) + "\\" + os.path.basename(path))
    ok(rd(SITE, 5) == P[SITE][0], "  site old bytes %s" % rd(SITE, 5).hex())
    ok(rd(0x141333cd9, 3) == bytes.fromhex("8b4304"), "  the loop reads the record in rbx (mov eax, [rbx+4])")
    ok(rd(0x141333ce1, 2) == bytes.fromhex("756b"), "  the played-match test jumps to the same 0x141333d4e")
    ok(rd(SKIP, 5) == bytes.fromhex("488b742438"), "  0x141333d4e is the loop's next-match path (mov rsi, [rsp+0x38])")
    inside = 0
    for va, sz, ro, ch in secs:
        if not ch & 0x20000000:
            continue
        blob = d[ro: ro + sz]
        for mt in re.finditer(rb"[\xe8\xe9]", blob):
            i = mt.start()
            if i + 5 > len(blob):
                continue
            t = va + i + 5 + struct.unpack_from("<i", blob, i + 1)[0]
            if SITE < t < SITE + 5:
                inside += 1
        for mt in re.finditer(rb"\x0f[\x80-\x8f]", blob):
            i = mt.start()
            if i + 6 > len(blob):
                continue
            t = va + i + 6 + struct.unpack_from("<i", blob, i + 2)[0]
            if SITE < t < SITE + 5:
                inside += 1
    ok(inside == 0, "  no rel32 jump or call lands inside the rewritten bytes (%d)" % inside)

if not seen:
    print("SKIPPED the exe checks: no exe found")
print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
