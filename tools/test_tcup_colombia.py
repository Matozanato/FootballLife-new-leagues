"""Offline check of the ported tcup core with Colombia's real world-file lines.

    python tools/test_tcup_colombia.py [<fl26swiss.dll>] [<fl26world.txt>]

Feeds the installed world file's `sline fl26_swiss_tcup` / `_lhalf` lines to the DLL's
parsers: every line of the eleven Colombian regulations (126 Copa BetPlay, 533-538 the
Torneo BetPlay's cuadrangulares, 539 its group stage) must be accepted, and a bad line
must be refused without changing the count. Nothing of the game runs.
"""

import ctypes
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
DLL = (
    Path(sys.argv[1])
    if len(sys.argv) > 1
    else Path(r"C:/Users/viarm/AppData/Local/Temp/opencode/fl26swiss.dll")
)
WORLD = (
    Path(sys.argv[2])
    if len(sys.argv) > 2
    else Path(r"D:/SP Football Life 2027 - copia (2)/SiderAddons/modules/fl26world.txt")
)
REGS = (126, 530, 531, 532, 533, 534, 535, 536, 537, 538, 539)
LHALF = (7, 8)

dll = ctypes.CDLL(str(DLL))
tcup = dll.fl26_swiss_tcup
tcup.restype = ctypes.c_int
tcup.argtypes = [ctypes.POINTER(ctypes.c_uint32), ctypes.c_int]
lhalf = dll.fl26_swiss_lhalf
lhalf.restype = ctypes.c_int
lhalf.argtypes = [ctypes.POINTER(ctypes.c_uint32), ctypes.c_int]


def call(fn, values):
    buf = (ctypes.c_uint32 * max(1, len(values)))(*values)
    return fn(buf, len(values))


def lines(export):
    out = {}
    for line in WORLD.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^\s*sline " + export + r" ((?:\d+ ?)+)$", line)
        if m:
            out.setdefault(int(m.group(1).split()[0]), []).append(
                [int(x) for x in m.group(1).split()]
            )
    return out


tc = lines("fl26_swiss_tcup")
lh = lines("fl26_swiss_lhalf")
checks = 0


def ok(name, cond):
    global checks
    assert cond, name
    checks += 1
    print("  ok  " + name)


tgroup = dll.fl26_swiss_tgroup
tgroup.restype = ctypes.c_int
tgroup.argtypes = [ctypes.POINTER(ctypes.c_uint32), ctypes.c_int]
tg = lines("fl26_swiss_tgroup")
GROUPS = (72, 73, 74, 75, 76, 77, 78, 79, 80, 81)

ok("the world file has the eleven Colombian cups", all(r in tc for r in REGS))
ok("it has the ten group tables", all(g in tg for g in GROUPS))
ok("it has the Torneo BetPlay's two halves", all(i in lh for i in LHALF))

count = 0
for reg in REGS:
    for values in tc[reg]:
        previous = count
        count = call(tcup, values)
        assert count == previous + 1
        ok("tcup reg %d taken (count %d)" % (reg, count), count > 0)
ok("every tcup line taken: %d" % count, count >= len(REGS))

before = count
ok("a line of two values is refused", call(tcup, [999, 1]) == before)
ok("an empty line is refused", call(tcup, []) == before)
ok(
    "a tie in a round past the cup's rounds is refused",
    call(tcup, [998, 100, 257, 1, 1, 10, 0, 1, 5, 1, 2]) == before,
)

after = 0
gtaken = 0
for gid in GROUPS:
    for values in tg[gid]:
        gtaken = call(tgroup, values)
        ok("tgroup %d taken (the table now holds %d)" % (gid, gtaken), gtaken == gid + 1)
ok("a tgroup with three values is refused", call(tgroup, [99, 533, 0]) == gtaken)

for hid in LHALF:
    for values in lh[hid]:
        after = call(lhalf, values)
        ok("lhalf %d taken (the table now holds %d)" % (hid, after), after == hid + 1)
ok("an lhalf of six values is refused", call(lhalf, [15, 2011, 0, 14, 0, 0]) == after)
ok("an lhalf id past the table is refused", call(lhalf, [99, 2011, 0, 14, 0, 0, 0]) == after)


# what the eight regulations declare: rounds, legs and ties, read from the same numbers
def shape(values):
    nr = values[3]
    rounds = [values[4 + 3 * i : 7 + 3 * i] for i in range(nr)]
    nt = values[4 + 3 * nr]
    ties = [values[5 + 3 * nr + 3 * i : 8 + 3 * nr + 3 * i] for i in range(nt)]
    return rounds, ties


rounds, ties = shape(tc[126][0])
ok(
    "126 Copa BetPlay: 5 rounds, 23 ties (8-8-4-2-1)",
    len(rounds) == 5 and len(ties) == 23,
)
ok("126: every round two legs", all(r[0] == 2 for r in rounds))
per = [sum(1 for t in ties if t[0] == r) for r in range(5)]
ok("126: 8, 8, 4, 2, 1 ties by round", per == [8, 8, 4, 2, 1])

for reg in (533, 535):
    rounds, ties = shape(tc[reg][0])
    ok(
        "reg %d: 6 matchdays of one match, 24 ties" % reg,
        len(rounds) == 6 and all(r[0] == 1 for r in rounds) and len(ties) == 24,
    )
    per = [sum(1 for t in ties if t[0] == r) for r in range(6)]
    ok("reg %d: 4 ties a matchday (two groups of four)" % reg, per == [4] * 6)

for reg in (534, 536):
    rounds, ties = shape(tc[reg][0])
    ok(
        "reg %d: the final, one two-leg tie" % reg,
        len(rounds) == 1 and len(ties) == 1 and rounds[0][0] == 2,
    )

rounds, ties = shape(tc[537][0])
ok("537: the annual final, one two-leg tie", len(rounds) == 1 and len(ties) == 1)

print("%d checks OK: the tcup core reads Colombia's eleven cups" % checks)

draw = dll.fl26_swiss_gdraw
draw.argtypes = tcup.argtypes
pots = lines("fl26_swiss_gdraw")[6][0]
assert call(draw, pots) == 20
assert call(draw, pots[:-1]) == 0
assert call(tcup, tc[126][0]) == count
assert all(lh[i][0][1:4] == [2011, 15*(i-7), 15*(i-7)+14] for i in LHALF)
assert not any(line.startswith("classic ") for line in WORLD.read_text(encoding="utf8").splitlines())
print("BetPlay: five pots, both halves and disabled classics OK")

dates = dll.fl26_swiss_co_dates
dates.argtypes = [ctypes.c_uint16, ctypes.POINTER(ctypes.c_uint32), ctypes.c_int]
for reg, singles, doubles in [(126,5,5),(530,0,3),(531,6,1),(533,6,1),(535,6,1),(539,5,0)]:
    buf = (ctypes.c_uint32*45)()
    n = dates(reg,buf,15)
    assert n == singles+2*doubles
    assert list(buf[:3*n:3]) == list(range(62,62+5*n,5))
    assert list(buf[2:3*n:3]) == [2]*singles+[0,1]*doubles
    assert len(set(buf[1:3*n:3])) == singles+doubles
    assert dates(reg,buf,n-1)==0
print("BetPlay: Cup mode dates OK")
