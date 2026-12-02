"""python tools/native/test_nullguard18.py [exe ...] -- nullguard18 (luiggi223, divide by zero) offline.

sider/fl26nullguard18.lua retargets the je at 0x140fb3b0c (Layer4thProcess18, team condition).
Against each exe, the code from 0x140fb3b01 (the list's end and first entry read from the context,
the compare, the je) runs in an emulator (unicorn) with the patch applied:

  - an empty list: the je goes to 0x140fb3ca8, the step's way out, never to the division;
  - three players: on to 0x140fb3b12, the loop over the list, as before;
  - the unpatched bytes with an empty list go to 0x140fb3bb4 (the path that reaches the div).

Also the site's old bytes, the code the fix depends on (n into [rbp-0x30] at 0x140fb3ad4, the div
at 0x140fb3c4c, rdi = [rbp-0x20] at 0x140fb3afd and the exit's read of [rdi+8] at 0x140fb3ca8), and
that no jump lands inside the 6 rewritten bytes (rel32 over the exe, short ones in the function
decoded with capstone).

Exes: the arguments, else FL 2027's of the test rigs (E:\\FL\\...). A missing exe is skipped; none
at all = SKIPPED. Needs unicorn (pip install unicorn).
"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LUA = os.path.join(HERE, "..", "..", "sider", "fl26nullguard18.lua")
DEFAULT_EXES = [r"E:\FL\FL27\clean\Football Life 2027\FL_2027.exe",
                r"E:\FL\FL27\clean-master\Football Life 2027\FL_2027.exe"]

try:
    import unicorn as U
    from unicorn import x86_const as X
except ImportError as e:
    print("SKIPPED: %s (pip install unicorn)" % e)
    sys.exit(0)

try:
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
except ImportError:
    Cs = None

SITE, START, LOOP, OLD_T, EXIT = 0x140fb3b0c, 0x140fb3b01, 0x140fb3b12, 0x140fb3bb4, 0x140fb3ca8
FUNC, FUNC_END = 0x140fb3a80, 0x140fb3d34
CTX, LIST, STACK = 0x20000000, 0x21000000, 0x30000000

src = open(LUA, encoding="utf-8").read()
P = {int(a, 16): (bytes.fromhex(o), bytes.fromhex(n))
     for a, o, n in re.findall(r'va=0x([0-9a-f]+),\s*old="([0-9a-f]+)",\s*new="([0-9a-f]+)"', src)}
fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


ok(set(P) == {SITE}, "one patch, at 0x140fb3b0c")
old, new = P[SITE]
ok(old[:2] == new[:2] == b"\x0f\x84", "still a je, only its target changes")
ok(SITE + 6 + struct.unpack("<i", old[2:])[0] == OLD_T, "old target 0x140fb3bb4")
ok(SITE + 6 + struct.unpack("<i", new[2:])[0] == EXIT, "new target 0x140fb3ca8 (the step's way out)")


def run(code, entries):
    mu = U.Uc(U.UC_ARCH_X86, U.UC_MODE_64)
    mu.mem_map(START & ~0xfff, 0x2000)
    mu.mem_map(CTX, 0x1000)
    mu.mem_map(LIST, 0x1000)
    mu.mem_map(STACK, 0x2000)
    mu.mem_write(START, code)
    mu.mem_write(CTX + 8, struct.pack("<QQ", LIST, LIST + 32 * entries))
    mu.reg_write(X.UC_X86_REG_RSI, CTX)
    mu.reg_write(X.UC_X86_REG_RSP, STACK + 0x1000)
    stop = []

    def hook(uc, addr, size, _):
        if addr in (LOOP, OLD_T, EXIT):
            stop.append(addr)
            uc.emu_stop()
    mu.hook_add(U.UC_HOOK_CODE, hook)
    mu.emu_start(START, 0, count=8)
    return stop[0] if stop else None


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
    ok(rd(SITE, 6) == old, "  site old bytes %s" % rd(SITE, 6).hex())
    ok(rd(0x140fb3ad0, 8) == bytes.fromhex("48c1f8054889 45d0".replace(" ", "")),
       "  n = list size >> 5 into [rbp-0x30] (0x140fb3ad0)")
    ok(rd(0x140fb3c46, 9) == bytes.fromhex("6b43206433d2f775d0"), "  0x140fb3c4c divides by [rbp-0x30]")
    ok(rd(0x140fb3afa, 7) == bytes.fromhex("488bf8488945e0"), "  rdi = [rbp-0x20] = the work tree (0x140fb3afa)")
    ok(rd(EXIT, 8) == bytes.fromhex("488b7708488bde80"), "  0x140fb3ca8 frees the tree from rdi")
    code = rd(START, LOOP - START)
    ok(code[:11] == bytes.fromhex("4c8b7610488b7608493bf6"), "  0x140fb3b01: r14 = end, rsi = first, cmp")
    patched = code[:SITE - START] + new
    ok(run(patched, 0) == EXIT, "  empty list, patched: leaves at 0x140fb3ca8")
    ok(run(patched, 3) == LOOP, "  three players, patched: the loop at 0x140fb3b12 as before")
    ok(run(code, 0) == OLD_T, "  empty list, unpatched: 0x140fb3bb4 (on to the div)")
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
            if SITE < t < SITE + 6:
                inside += 1
        for mt in re.finditer(rb"\x0f[\x80-\x8f]", blob):
            i = mt.start()
            if i + 6 > len(blob):
                continue
            t = va + i + 6 + struct.unpack_from("<i", blob, i + 2)[0]
            if SITE < t < SITE + 6:
                inside += 1
    ok(inside == 0, "  no rel32 jump or call of the exe lands inside the rewritten bytes (%d)" % inside)
    # a short jump reaches only 128 bytes: the function's own (0x140fb3a80..0x140fb3d34), decoded
    # from its start; a byte scan here finds 0x7a in a call's rel32 and 0x76 in a mov's modrm
    if Cs is None:
        print("skip the function's short jumps: no capstone (pip install capstone)")
        continue
    near = 0
    for ins in Cs(CS_ARCH_X86, CS_MODE_64).disasm(rd(FUNC, FUNC_END - FUNC), FUNC):
        if ins.mnemonic.startswith("j") and ins.op_str.startswith("0x"):
            if SITE < int(ins.op_str, 16) < SITE + 6:
                near += 1
    ok(near == 0, "  no jump of the function lands inside the rewritten bytes (%d)" % near)

if not seen:
    print("SKIPPED the exe checks: no exe found")
print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
