"""python tools/native/test_nullguard19.py [exe ...] -- nullguard19 (luiggi223 on k050l, divide by zero) offline.

sider/fl26nullguard19.lua rewrites the 52-byte block at 0x140fb3d87 (the second team-condition step,
0x140fb3d40): the bound check becomes 1..35, so an empty player list leaves at 0x140fb3e63.
Against each exe, the old block and the new one run in an emulator (unicorn) up to the loop
(0x140fb3dc0), the way out (0x140fb3e63) or the old empty-list target (0x140fb3ddd):

  - patched, 0 players: leaves at 0x140fb3e63 with rdi untouched (it is saved only after the check);
  - patched, 3 and 35 players: the loop, with the same registers and stack as the old block
    (rbp = n, rbx = first, rdi = end, [rsp+0x68] = the caller's rdi, [rsp+0x28..0x33] = 0);
  - patched, 36 players: leaves at 0x140fb3e63, as before;
  - unpatched, 0 players: 0x140fb3ddd, the path that reaches the div at 0x140fb3def.

Also the bytes around it the fix depends on (the divs, the way out), the new block decoded with
capstone, and that no jump of the exe lands inside the rewritten bytes.

Exes: the arguments, else FL 2027's of the test rigs (E:\\FL\\...). A missing exe is skipped; none
at all = SKIPPED. Needs unicorn and capstone (pip install unicorn capstone).
"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
LUA = os.path.join(HERE, "..", "..", "sider", "fl26nullguard19.lua")
DEFAULT_EXES = [r"E:\FL\FL27\clean\Football Life 2027\FL_2027.exe",
                r"E:\FL\FL27\clean-master\Football Life 2027\FL_2027.exe"]

try:
    import unicorn as U
    from unicorn import x86_const as X
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
except ImportError as e:
    print("SKIPPED: %s (pip install unicorn capstone)" % e)
    sys.exit(0)

SITE, END = 0x140fb3d87, 0x140fb3dbb
LOOP, EXIT, OLD_T = 0x140fb3dc0, 0x140fb3e63, 0x140fb3ddd
FUNC, FUNC_END = 0x140fb3d40, 0x140fb3e7e
CTX, LIST, STACK = 0x20000000, 0x21000000, 0x30000000
RDI = 0x1122334455667788
SP = STACK + 0x1000

src = open(LUA, encoding="utf-8").read()
P = {int(a, 16): (bytes.fromhex(o), bytes.fromhex(n))
     for a, o, n in re.findall(r'va=0x([0-9a-f]+),\s*old="([0-9a-f]+)",\s*new="([0-9a-f]+)"', src)}
fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


ok(set(P) == {SITE}, "one patch, at 0x140fb3d87")
old, new = P[SITE]
ok(len(old) == len(new) == END - SITE, "52 bytes, old and new")

md = Cs(CS_ARCH_X86, CS_MODE_64)
dec = [(i.address, i.mnemonic, i.op_str) for i in md.disasm(new, SITE)]
ok(sum(i.size for i in md.disasm(new, SITE)) == len(new), "the new block decodes to its last byte")
ok(("cmp", "eax, 0x22") in [(m, o) for _, m, o in dec] and ("lea", "eax, [rbp - 1]") in [(m, o) for _, m, o in dec],
   "bound check n - 1 <= 34")
ok(any(m == "ja" and o == hex(EXIT) for _, m, o in dec), "ja goes to 0x140fb3e63")
ok(not any(m.startswith("j") and m != "ja" for _, m, o in dec), "no other jump in the new block")
print("  new: " + " ; ".join("%s %s" % (m, o) for _, m, o in dec))


def run(code, entries):
    mu = U.Uc(U.UC_ARCH_X86, U.UC_MODE_64)
    mu.mem_map(SITE & ~0xfff, 0x2000)
    mu.mem_map(CTX, 0x1000)
    mu.mem_map(LIST, 0x2000)
    mu.mem_map(STACK, 0x2000)
    mu.mem_write(SITE, code)
    mu.mem_write(CTX + 8, struct.pack("<QQ", LIST, LIST + 32 * entries))
    mu.mem_write(SP + 0x28, b"\xee" * 0x48)
    mu.reg_write(X.UC_X86_REG_RBX, CTX)
    mu.reg_write(X.UC_X86_REG_RDI, RDI)
    mu.reg_write(X.UC_X86_REG_RSP, SP)
    mu.reg_write(X.UC_X86_REG_RAX, 0xdead)
    stop = []

    def hook(uc, addr, size, _):
        if addr in (LOOP, EXIT, OLD_T):
            stop.append(addr)
            uc.emu_stop()
    mu.hook_add(U.UC_HOOK_CODE, hook)
    mu.emu_start(SITE, 0, count=40)
    r = lambda reg: mu.reg_read(reg)
    return {"at": stop[0] if stop else None, "rbp": r(X.UC_X86_REG_RBP) & 0xffffffff,
            "rbx": r(X.UC_X86_REG_RBX), "rdi": r(X.UC_X86_REG_RDI), "eax": r(X.UC_X86_REG_RAX) & 0xffffffff,
            "home": bytes(mu.mem_read(SP + 0x68, 8)), "cnt": bytes(mu.mem_read(SP + 0x28, 12))}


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
    ok(rd(SITE, len(old)) == old, "  site old bytes")
    ok(rd(0x140fb3ddd, 5) == bytes.fromhex("488b7c2468"), "  0x140fb3ddd: rdi = [rsp+0x68] (the old empty path)")
    for dv in (0x140fb3def, 0x140fb3e17, 0x140fb3e3f):
        ok(rd(dv, 2) == bytes.fromhex("f7f5"), "  %#x: div ebp" % dv)
    ok(rd(EXIT, 5) == bytes.fromhex("488b4c2438"),
       "  0x140fb3e63: the way out (mov rcx, [rsp+0x38], the cookie)")
    ok(rd(LOOP, 4) == bytes.fromhex("0fb64b18"), "  0x140fb3dc0: the loop (movzx ecx, byte [rbx+0x18])")
    code_old = rd(SITE, LOOP - SITE)
    code_new = new + code_old[len(new):]
    e = run(code_new, 0)
    ok(e["at"] == EXIT and e["rdi"] == RDI, "  patched, 0 players: 0x140fb3e63, rdi untouched")
    for k in (3, 35):
        a, b = run(code_new, k), run(code_old, k)
        same = all(a[x] == b[x] for x in ("at", "rbp", "rbx", "rdi", "home", "cnt"))
        ok(a["at"] == LOOP and same and a["rbp"] == k and a["rdi"] == LIST + 32 * k and a["rbx"] == LIST
           and a["home"] == struct.pack("<Q", RDI) and a["cnt"] == bytes(12),
           "  patched, %d players: the loop, same state as the old block" % k)
    ok(run(code_new, 36)["at"] == EXIT and run(code_old, 36)["at"] == EXIT, "  36 players: leaves, patched and not")
    ok(run(code_old, 0)["at"] == OLD_T, "  unpatched, 0 players: 0x140fb3ddd (on to the div)")
    inside = 0
    for va, sz, ro, ch in secs:
        if not ch & 0x20000000:
            continue
        blob = d[ro: ro + sz]
        for mt in re.finditer(rb"[\xe8\xe9]", blob):
            i = mt.start()
            if i + 5 <= len(blob):
                t = va + i + 5 + struct.unpack_from("<i", blob, i + 1)[0]
                inside += SITE < t < END
        for mt in re.finditer(rb"\x0f[\x80-\x8f]", blob):
            i = mt.start()
            if i + 6 <= len(blob):
                t = va + i + 6 + struct.unpack_from("<i", blob, i + 2)[0]
                inside += SITE < t < END
    ok(inside == 0, "  no rel32 jump or call of the exe lands inside the rewritten bytes (%d)" % inside)
    near = 0
    for ins in md.disasm(rd(FUNC, FUNC_END - FUNC), FUNC):
        if ins.mnemonic.startswith("j") and ins.op_str.startswith("0x") and not (SITE <= ins.address < END):
            near += SITE < int(ins.op_str, 16) < END
    ok(near == 0, "  no jump of the function lands inside the rewritten bytes (%d)" % near)

if not seen:
    print("SKIPPED the exe checks: no exe found")
print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
