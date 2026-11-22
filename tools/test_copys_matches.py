r"""python tools/test_copys_matches.py -- copy S (the Cup save) carries the cup's matches.

t2_ecom 22.11.2026 and the FL Testovi run on b9afd9f2 (FL27 + GigaPack, Cup > EURO 2024):
a Cup save loaded and the game died (0xc0000409) on the first day.  In the dump the cup's
18 fixture records and the calendar's 36 match ids (65536..65571) were back, and all
131000 match records were empty.  Copy S keeps 500 match records and copied them as block
records 0..499, while fl26match in FL27 hands match ids out from 65536 and a match lives
in the record of its id.  The FL27 set moves S's window to block records 65536..66035
(patchset.copys_match_window); this checks the generated sets independently:

  - FL27: both S loops' block side addresses the match table at record FIRST, FIRST being
    what sider/fl26match.fl27.lua hands out, and the window fits the table;
  - FL26 (ids from 0): the sites stay on record 0;
  - with an exe (FL26_EXE): the two sites are the `add reg, imm32` of the two loops whose
    counter runs to 500.
"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

N = 0
STRIDE = 0x254
SITES = {0x1413FC621: "S -> block", 0x1413FC9E2: "block -> S"}
LOOPS = {0x1413FC621: 0x1413FC636, 0x1413FC9E2: 0x1413FC9F8}  # the `cmp counter, 500` of each loop


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %2d - %s" % (N, name))


def patched(path):
    out = {}
    for m in re.finditer(r'\{va=(0x[0-9a-f]+), old="([0-9a-f]+)", new="([0-9a-f]+)", why="([^"]*)"',
                         open(path, encoding="utf-8").read()):
        out[int(m.group(1), 16)] = (bytes.fromhex(m.group(2)), bytes.fromhex(m.group(3)), m.group(4))
    return out


def first_of(lua):
    m = re.search(r"^local FIRST, MASK = (\d+),", open(lua, encoding="utf-8").read(), re.M)
    return int(m.group(1))


def main():
    first = first_of(os.path.join(ROOT, "sider", "fl26match.fl27.lua"))
    ok("fl26match.fl27.lua hands match ids out from %d" % first, first == 65536)
    p = patched(os.path.join(ROOT, "sider", "fl26caps.fl27.lua"))
    base = int(re.search(r"rec596 imm: 0xe9ff08 -> (0x[0-9a-f]+)",
                         open(os.path.join(ROOT, "sider", "fl26caps.fl27.lua"), encoding="utf-8").read()).group(1), 16)
    cap = int(re.search(r"\.m(\d+)\.", open(os.path.join(ROOT, "sider", "fl26caps.fl27.lua"),
                                              encoding="utf-8").read()).group(1))
    ok("the window %d..%d fits the table of %d" % (first, first + 499, cap), first + 500 <= cap)
    for va, side in SITES.items():
        old, new, why = p[va]
        ok("FL27 %s: the shipped base 0xe9ff08 is what it replaces" % side, old[-4:] == struct.pack("<I", 0xE9FF08))
        got = struct.unpack("<I", new[-4:])[0]
        ok("FL27 %s: block record %d (0x%x = 0x%x + %d * 0x254)" % (side, first, got, base, first),
           got == base + first * STRIDE and old[:-4] == new[:-4])
    a, b = (struct.unpack("<I", p[va][1][-4:])[0] for va in SITES)
    ok("save and load use the same window", a == b)

    f26 = os.path.join(ROOT, "sider", "fl26caps.lua")
    if os.path.isfile(f26):
        q = patched(f26)
        ok("FL26 hands ids out from 0", first_of(os.path.join(ROOT, "sider", "fl26match.lua")) == 0)
        for va, side in SITES.items():
            ok("FL26 %s: no window (record 0)" % side,
               va not in q or "copy S (Cup save)" not in q[va][2])

    import flpaths
    if not os.path.isfile(flpaths.EXE):
        print("skip - no exe (set FL26_EXE): the two loops")
        print("1..%d" % N)
        return
    import callindex
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
    d, _, sva, ro, rsz = callindex.code_section()
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    for va, side in SITES.items():
        i = next(md.disasm(bytes(d[ro + va - sva: ro + va - sva + 16]), va))
        ok("%s: 0x%x is add %s, 0xe9ff08" % (side, va, i.op_str.split(",")[0]),
           i.mnemonic == "add" and i.op_str.endswith("0xe9ff08") and bytes(i.bytes) == p[va][0])
        c = next(md.disasm(bytes(d[ro + LOOPS[va] - sva: ro + LOOPS[va] - sva + 16]), LOOPS[va]))
        ok("%s: the loop runs to 500 records (%s %s)" % (side, c.mnemonic, c.op_str),
           c.mnemonic == "cmp" and c.op_str.endswith("0x1f4"))
    print("1..%d" % N)


if __name__ == "__main__":
    main()
