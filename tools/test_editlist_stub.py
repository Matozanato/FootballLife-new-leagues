r"""python tools/test_editlist_stub.py

EDIT3 (FL Testovi 01.12.2026, notes/test-gp2/k050j/EDIT3): with sider/experimental/fl26editlist.lua
on, Edit > Save writes nothing (no second dialog); with only it off it saves. The stub at the end
of 0x141ee68f0 now notes each caller (its return address; the caller of 0x141ee70a0 when that is
the one asking) in a ring the module logs, and modules\fl26editlist_diag.txt can give callers the
game's own list ("skip <hex>") or cap the slots added ("max <n>").

The stub the module builds (build, in LuaJIT through lupa) is run here in unicorn, as the game
would: a stand-in push_back at 0x14047be40, the stack as 0x141ee68f0 has it at 0x141ee7086, and
the run ends where the stub jumps back (0x141ee708b):
  * a direct caller: every slot pushed, rbx as the epilogue wants it, the caller in the ring;
  * through 0x141ee70a0: the ring has 0x141ee70a0's caller, not 0x141ee70b5;
  * a skipped caller: nothing pushed, still in the ring, rbx right;
  * 65 calls: the ring's count goes on, the oldest is overwritten;
  * the slot table holds 700 slots (the page's 0xc00);
then the module's poll logs each call with its caller's name, and read_diag reads the file.

Skipped (exit 0, says so) without lupa, unicorn or capstone.
"""
import ctypes, os, struct, sys, tempfile

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


try:
    import lupa.luajit21 as engine
    import unicorn as U
    from unicorn import x86_const as X
except ImportError as e:
    print("test_editlist_stub: SKIPPED (%s)" % e)
    sys.exit(0)

HERE = os.path.dirname(os.path.abspath(__file__))
MOD = os.path.join(HERE, "..", "sider", "experimental", "fl26editlist.lua")
PUSH, BACK, VIA = 0x14047be40, 0x141ee708b, 0x141ee70b5
C = 0x15e800000
STACK = 0x7ff000000
VEC = 0x7fe000000                       # begin, end, cap; the data right after
SAVED_RBX = 0x1122334455667788


def main():
    lua = engine.LuaRuntime(encoding=None)       # the page is bytes, not UTF-8
    lua.execute(b"""
        ffi = require("ffi")
        LOG = {}
        function log(s) LOG[#LOG + 1] = s end
        memory = {}
    """)
    src = open(MOD, "rb").read()
    m = lua.execute(src)
    T = m._test

    def build(slots, skip):
        tl = lua.table_from(slots)
        sk = lua.table_from(skip)
        body = T.build(C, tl, sk)
        return None if body is None else bytes(body)

    def run(body, ret28, ret58, calls=1, ring0=None):
        mu = U.Uc(U.UC_ARCH_X86, U.UC_MODE_64)
        mu.mem_map(C, 0x1000)
        mu.mem_write(C, body)
        if ring0:
            mu.mem_write(C + 0xd00, ring0)
        mu.mem_map(PUSH & ~0xfff, 0x2000)
        # push_back(rcx = vector, rdx = &value): *end++ = *rdx
        mu.mem_write(PUSH, bytes([0x8b, 0x02,                     # mov eax, [rdx]
                                  0x4c, 0x8b, 0x41, 0x08,         # mov r8, [rcx+8]
                                  0x41, 0x89, 0x00,               # mov [r8], eax
                                  0x48, 0x83, 0x41, 0x08, 0x04,   # add qword [rcx+8], 4
                                  0xc3]))                         # ret
        mu.mem_map(BACK & ~0xfff, 0x1000)
        mu.mem_map(VEC, 0x10000)
        mu.mem_map(STACK - 0x10000, 0x20000)
        mu.mem_write(VEC, struct.pack("<QQQ", VEC + 0x100, VEC + 0x100, VEC + 0x8000))
        for _ in range(calls):
            rsp = STACK - 0x1000
            mu.mem_write(rsp, b"\0" * 0x80)
            mu.mem_write(rsp + 0x28, struct.pack("<Q", ret28))
            mu.mem_write(rsp + 0x38, struct.pack("<Q", SAVED_RBX))
            mu.mem_write(rsp + 0x58, struct.pack("<Q", ret58))
            mu.reg_write(X.UC_X86_REG_RSP, rsp)
            mu.reg_write(X.UC_X86_REG_RBX, VEC)
            mu.emu_start(C + 0x20, BACK, count=200000)
            ok_rip = mu.reg_read(X.UC_X86_REG_RIP) == BACK
        b, e, _ = struct.unpack("<QQQ", mu.mem_read(VEC, 24))
        pushed = list(struct.unpack("<%dI" % ((e - b) // 4), mu.mem_read(b, e - b))) if e > b else []
        cnt = struct.unpack("<I", mu.mem_read(C + 0xd00, 4))[0]
        ring = list(struct.unpack("<64Q", mu.mem_read(C + 0xd08, 64 * 8)))
        return dict(rip_ok=ok_rip, rbx=mu.reg_read(X.UC_X86_REG_RBX), rsp=mu.reg_read(X.UC_X86_REG_RSP),
                    rsp0=rsp, pushed=pushed, cnt=cnt, ring=ring, mem=bytes(mu.mem_read(C, 0x1000)))

    slots = [28, 49, 40, 200, 464]
    body = build(slots, [])
    ok("the page is built (%d bytes, within 0x1000)" % len(body), body is not None and len(body) <= 0x1000)

    r = run(body, 0x140c11c04, 0xdead)
    ok("a direct caller: the stub ends at the jump back", r["rip_ok"])
    ok("... every slot pushed in order (%s)" % r["pushed"], r["pushed"] == slots)
    ok("... rbx is the epilogue's [rsp+0x38], rsp as it was", r["rbx"] == SAVED_RBX and r["rsp"] == r["rsp0"])
    ok("... the ring has one call, from 0x140c11c04", r["cnt"] == 1 and r["ring"][0] == 0x140c11c04)

    r = run(body, VIA, 0x140bfcb43)
    ok("through 0x141ee70a0: the ring has its caller (Teams, 0x140bfcb43), slots pushed",
       r["cnt"] == 1 and r["ring"][0] == 0x140bfcb43 and r["pushed"] == slots and r["rbx"] == SAVED_RBX)

    body2 = build(slots, [0x140c2d6fd, 0x140c11c04])
    r = run(body2, VIA, 0x140c2d6fd)
    ok("a skipped caller through 0x141ee70a0: nothing pushed, still in the ring, rbx right",
       r["rip_ok"] and r["pushed"] == [] and r["cnt"] == 1 and r["ring"][0] == 0x140c2d6fd and r["rbx"] == SAVED_RBX)
    r = run(body2, 0x140c11c04, 0)
    ok("a skipped direct caller: nothing pushed", r["pushed"] == [] and r["cnt"] == 1)
    r = run(body2, VIA, 0x140bfcb43)
    ok("a caller not in the skip list: every slot pushed", r["pushed"] == slots)
    ok("the skip list is at +0xc00, 0-ended",
       struct.unpack_from("<QQQ", body2, 0xc00) == (0x140c2d6fd, 0x140c11c04, 0))

    r = run(body, 0x140c256b3, 0, calls=65)
    ok("65 calls: count 65, every slot of the ring the caller",
       r["cnt"] == 65 and all(a == 0x140c256b3 for a in r["ring"]) and len(r["pushed"]) == 65 * len(slots))

    big = list(range(124, 124 + 700))
    bb = build(big, [])
    ok("700 slots fit before the skip list", bb is not None and struct.unpack_from("<I", bb, 0x100 + 700 * 4)[0] == 0xffffffff)
    ok("767 slots do not: no page (the module then writes nothing)", build(list(range(767)), []) is None)

    # the module's poll: each call logged with the caller's name
    buf = ctypes.create_string_buffer(8 + 64 * 8)
    T.ring(ctypes.addressof(buf))
    struct.pack_into("<I", buf, 0, 2)
    struct.pack_into("<QQ", buf, 8, 0x140bfcb43, 0x140c2d704)
    lua.execute(b"LOG = {}")
    T.poll(b"key 0xd")
    logs = [v.decode() for v in lua.eval(b"LOG").values()]
    ok("poll: one line a call, the caller named, where it was seen (%s)" % logs,
       len(logs) == 2 and "list call 1 from 0x140bfcb43 Edit > Teams list" in logs[0]
       and "its call 1; seen at key 0xd" in logs[0] and "list call 2 from 0x140c2d704 0x140c2d6a0" in logs[1])
    lua.execute(b"LOG = {}")
    T.poll(b"a file")
    ok("poll again with no new call: nothing", len(list(lua.eval(b"LOG").values())) == 0)
    struct.pack_into("<I", buf, 0, 70)
    for i in range(64):
        struct.pack_into("<Q", buf, 8 + i * 8, 0x123456789)
    T.poll(b"a file")
    logs = [v.decode() for v in lua.eval(b"LOG").values()]
    ok("68 new calls: 4 not logged said, the 64 the ring holds logged (%d lines)" % len(logs),
       "4 list calls not logged" in logs[0] and len(logs) == 65 and "(not one of the eleven)" in logs[1])

    # the diag file
    sider = tempfile.mkdtemp()
    os.makedirs(os.path.join(sider, "modules"))
    lua.execute(b"CTX = {}")
    ctx = lua.eval(b"CTX")
    ctx.sider_dir = (sider + os.sep).encode("mbcs")
    ok("no diag file: nil", T.read_diag(ctx) is None)
    with open(os.path.join(sider, "modules", "fl26editlist_diag.txt"), "w") as f:
        f.write("# EDIT4\nskip 0x140c2d6fd\nskip 140c11c04\nmax 0\nnonsense 5\n")
    d = T.read_diag(ctx)
    ok("the diag file: two skips (with or without 0x), max 0",
       list(d.skip.values()) == [0x140c2d6fd, 0x140c11c04] and d.max == 0)
    # EDIT5: noslot / first, then max
    with open(os.path.join(sider, "modules", "fl26editlist_diag.txt"), "w") as f:
        f.write("noslot 146\nmax 68\n")
    d = T.read_diag(ctx)
    sl = lua.table(*([28, 49, 40] + list(range(181, 140, -1))))
    got = list(T.shape(sl, d).values())
    ok("noslot 146, max 68: 68 slots without 146 (145 in its place) %s" % got[-3:],
       len(got) == 44 - 1 and 146 not in got and got[-1] == 141)
    real67 = [28, 49, 40, 41, 42, 74, 80, 61, 62, 64, 66, 81, 82, 83, 85, 86, 87, 68, 107, 108, 109, 110, 111, 113,
              29, 43, 71, 72, 75, 76, 77, 112] + list(range(181, 146, -1))      # FL Testovi EDIT4 maxn, max 67
    ok("the EDIT4 list of max 67 has 67 slots", len(real67) == 67)
    sl = lua.table(*(real67 + [146, 145, 144]))
    got = list(T.shape(sl, d).values())
    ok("noslot 146, max 68: the 67 of EDIT4 and 145", got == real67 + [145])
    with open(os.path.join(sider, "modules", "fl26editlist_diag.txt"), "w") as f:
        f.write("first 146\nmax 1\n")
    d = T.read_diag(ctx)
    ok("first 146, max 1: slot 146 alone", list(T.shape(sl, d).values()) == [146])
    with open(os.path.join(sider, "modules", "fl26editlist_diag.txt"), "w") as f:
        f.write("first 146\nfirst 28\n")
    d = T.read_diag(ctx)
    got = list(T.shape(sl, d).values())
    ok("first 146, first 28 (no max): those two first, the rest in order",
       got[:4] == [146, 28, 49, 40] and len(got) == len(list(sl.values())))
    print("test_editlist_stub: ok (%d)" % N)


if __name__ == "__main__":
    main()
