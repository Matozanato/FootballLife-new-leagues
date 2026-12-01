"""python tools/native/test_nullguard17.py [exe ...] -- nullguard17 (B531, ML Players crash) offline.

sider/fl26nullguard17.lua's stub is run in an emulator (unicorn), entered through the site's new
jmp at 0x14132a8c6, with the user's club list in r13 (first entry) and r12 (end):

  - three entries: back at 0x14132a8cb (sar r12, 3) with r12 = 24 bytes, ebx 0, counter untouched;
  - empty, both null (the B531 dumps) and empty at a real address: 0x14132a995, counter + 1;
  - r13 and the stack pointer as they went in.

Against each exe: the site's old bytes, the code around it (the r13 load at 0x14132a8bc, the jne
to 0x14132a995 before it, the sar and the read at 0x14132a8fe after it), and that no rel32 jump or
call of the exe lands inside the 5 rewritten bytes.

Exes: the arguments, else FL 2027's of the test rigs (E:\\FL\\...). A missing exe is skipped; none
at all = SKIPPED. Needs unicorn (pip install unicorn).
"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LUA = os.path.join(HERE, "..", "..", "sider", "fl26nullguard17.lua")
DEFAULT_EXES = [r"E:\FL\FL27\clean\Football Life 2027\FL_2027.exe",
                r"E:\FL\FL27\clean-master\Football Life 2027\FL_2027.exe"]

try:
    import unicorn as U
    from unicorn import x86_const as X
except ImportError as e:
    print("SKIPPED: %s (pip install unicorn)" % e)
    sys.exit(0)

SITE, BACK, SKIP = 0x14132a8c6, 0x14132a8cb, 0x14132a995
PAGE, COUNTER = 0x164500000, 0x164500040
LIST, STACK = 0x20000000, 0x30000000

src = open(LUA, encoding="utf-8").read()
P = {int(a, 16): (bytes.fromhex(o), bytes.fromhex(n))
     for a, o, n in re.findall(r'va=0x([0-9a-f]+),\s*old="([0-9a-f]+)",\s*new="([0-9a-f]+)"', src)}
fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


def run(first, end):
    mu = U.Uc(U.UC_ARCH_X86, U.UC_MODE_64)
    mu.mem_map(SITE & ~0xfff, 0x2000)
    mu.mem_map(PAGE, 0x1000)
    mu.mem_map(STACK, 0x2000)
    mu.mem_write(SITE, P[SITE][1])
    mu.mem_write(PAGE, P[PAGE][1])
    mu.reg_write(X.UC_X86_REG_R13, first)
    mu.reg_write(X.UC_X86_REG_R12, end)
    mu.reg_write(X.UC_X86_REG_RBX, 0x1234)
    mu.reg_write(X.UC_X86_REG_RSP, STACK + 0x1000)
    stop = []

    def code(uc, addr, size, _):
        if addr in (BACK, SKIP):
            stop.append(addr)
            uc.emu_stop()
    mu.hook_add(U.UC_HOOK_CODE, code)
    mu.emu_start(SITE, 0, count=32)
    regs = (mu.reg_read(X.UC_X86_REG_R12), mu.reg_read(X.UC_X86_REG_R13), mu.reg_read(X.UC_X86_REG_RBX) & 0xffffffff,
            mu.reg_read(X.UC_X86_REG_RSP))
    return (stop[0] if stop else None), struct.unpack("<I", mu.mem_read(COUNTER, 4))[0], regs


ok(set(P) == {SITE, PAGE}, "two patches: the site and the stub")
ok(P[PAGE][0] == bytes(len(P[PAGE][1])), "the stub's old bytes are the empty page")
ok(P[SITE][1][0] == 0xe9 and SITE + 5 + struct.unpack("<i", P[SITE][1][1:5])[0] == PAGE, "the site jumps to the stub")
ok(P[PAGE][1][:5] == P[SITE][0], "the stub starts with the site's own xor ebx,ebx / sub r12,r13")
for first, end, want, cnt, r12, what in (
        (LIST, LIST + 24, BACK, 0, 24, "three entries: back to the sar, the pick goes on"),
        (0, 0, SKIP, 1, 0, "empty, both null (the B531 dumps): left, counted"),
        (LIST, LIST, SKIP, 1, 0, "empty at a real address: left, counted")):
    at, n, regs = run(first, end)
    ok(at == want and n == cnt and regs == (r12, first, 0, STACK + 0x1000),
       "%s (ended at %s, counter %d, r12 %#x)" % (what, hex(at) if at else None, n, regs[0]))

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
        vs, va, rs, ro = struct.unpack_from("<IIII", d, s + 8)
        secs.append((base + va, max(vs, rs), ro, struct.unpack_from("<I", d, s + 36)[0]))

    def rd(a, k):
        for va, sz, ro, ch in secs:
            if va <= a < va + sz:
                return d[ro + a - va: ro + a - va + k]
        return b""
    print(os.path.basename(os.path.dirname(path)) + "\\" + os.path.basename(path))
    ok(rd(SITE, 5) == P[SITE][0], "  site old bytes %s" % rd(SITE, 5).hex())
    ok(rd(0x14132a8bc, 4) == bytes.fromhex("4c8b6dd0"), "  r13 = the list's first entry (mov r13, [rbp-0x30])")
    ok(rd(0x14132a8c0, 6) == bytes.fromhex("0f85cf000000"), "  Real Players jumps to the same 0x14132a995")
    ok(rd(BACK, 4) == bytes.fromhex("49c1fc03"), "  0x14132a8cb is sar r12, 3")
    ok(rd(0x14132a8fe, 5) == bytes.fromhex("498b4cfd00"), "  0x14132a8fe reads [r13+rdi*8] (the B531 crash)")
    ok(rd(SKIP, 3) == bytes.fromhex("0f57c0"), "  0x14132a995 is the block's way out (xorps xmm0, xmm0)")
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
        for mt in re.finditer(rb"[\x70-\x7f\xeb]", blob):
            i = mt.start()
            if i + 2 > len(blob):
                continue
            t = va + i + 2 + struct.unpack_from("<b", blob, i + 1)[0]
            if SITE < t < SITE + 5 and abs(va + i - SITE) < 0x90:
                inside += 1
    ok(inside == 0, "  no jump or call lands inside the rewritten bytes (%d)" % inside)

if not seen:
    print("SKIPPED the exe checks: no exe found")
print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
