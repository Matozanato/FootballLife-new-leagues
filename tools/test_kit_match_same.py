"""python tools/test_kit_match_same.py -- mkkits.matched with the candidates' colours read once (27.11.2026)
picks the same donors as reading them at every comparison: 400 clubs, 120 donors, random colours, many
clubs of one colour (the lent-often cost decides those)."""
import os, random, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkkits as K

N = [0]


def ok(name, cond):
    N[0] += 1
    print("%s %d - %s" % ("ok" if cond else "not ok", N[0], name))
    if not cond:
        sys.exit(1)


def old_closest(cands, want, used, cols=None):
    def cost(c):
        col = K.colours_of(c[1])
        return 2 * K.cdist(want[0], col[0]) + K.cdist(want[1], col[1]) + 25 * used.get(c[0], 0)
    return min(cands, key=cost)


rnd = random.Random(27)


def blob():
    return bytes(rnd.randrange(256) for _ in range(4)) + bytes(rnd.choice((0, 255, rnd.randrange(256))) for _ in range(15)) + b"\0" * 8


pool = [(1000 + i, {"1st_realUni": blob(), "2nd_realUni": blob(), "1st_GK": blob()}) for i in range(120)]
clubs = [(5000 + i, "Club %d" % i) for i in range(400)]
hexes = ["#ffffff", "#000000", "#c8102e", "#003399", "#ffd700"]
colours = {}
for c in clubs:
    if rnd.random() < 0.1:
        continue
    pick = lambda: rnd.choice(hexes) if rnd.random() < 0.5 else "#%06x" % rnd.randrange(1 << 24)
    words = ["plain %s %s #ffffff" % (pick(), pick()), "plain %s %s #000000" % (pick(), pick())]
    if rnd.random() < 0.2:
        words.append("kit server")
    colours[c[0]] = words[:rnd.choice((1, 2, 3))]
new = K.matched(clubs, pool, colours)
keep = K.closest
K.closest = old_closest
try:
    old = K.matched(clubs, pool, colours)
finally:
    K.closest = keep
ok("the same donor and the same kit definitions for every club", new == old)
ok("the clubs of one colour still get different donors", len({d for _c, (d, _b) in new}) > 50)
print("%d cases passed" % N[0])
