"""fl27_england_lower_clubs.py: complete leagues, distinct abbreviations, balanced links, world edits."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_england_level8 as X  # noqa: E402
import fl27_england_lower_clubs as T  # noqa: E402

assert len(T.CLUBS) == 77 and T.KENT not in T.CLUBS
for r, v in T.CLUBS.items():
    assert 13 <= len(v) <= 22 and len(set(v)) == len(v) and all(len(c.encode()) < 70 for c in v), r
    abbrs = X.make_abbrs(v)
    assert len(set(abbrs)) == len(v) and all(len(x) == 3 and x.isalnum() and x.isascii() for x in abbrs), (r, abbrs)
assert set(T.CLUBS) | {T.KENT} == set(T.LEVEL9) | set(T.LEVEL10) | set(T.LEVEL11)
assert (len(T.LEVEL9), len(T.LEVEL10), len(T.LEVEL11)) == (16, 17, 45)
assert set(T.LEVEL10.values()) <= set(T.LEVEL9) and set(T.LEVEL11.values()) <= set(T.LEVEL10)
assert set(T.LEVEL9.values()) == set(range(36000, 36008))
assert not set(T.HOME) & T.RECYCLE and not set(T.HOME.values()) & T.RECYCLE
for links in T.SETS.values():
    up, low = T.gset_line(60, links).split(" up=")[1].split(" low=")
    assert sum(int(x.split(":")[1]) for x in up.split(",")) == len(low.split(","))
    ups = [int(x.split(":")[0]) for x in up.split(",")]
    assert {int(x.split(":")[0]): ups[int(x.split(":")[2])] for x in low.split(",")} == links
world = ["league 36024 cid=4191 slot=3038 tier=10 promote=0 demote=0 clubs=20 legs=2 group=61 above=36008 name=CC 1",
         "rcal 36024 219 114 0 0 32 80", "league 36046 cid=4213 slot=3060 tier=11 clubs=5 legs=2 name=Devon South West",
         "ccup 36091 entry=36045:1,36046:1,36047:1 name=x", "gset 61 up=1:1 low=2:1:0", "fans 0 5 70 700", "nations 70"]
new = T.edit_world(world, {36024: 22, 36046: 20, T.NEW: 18}, {70: 71}, (300, 3099))
assert new[0] == world[0].replace("clubs=20", "clubs=22")
assert new[1] == ("league 37000 cid=300 slot=3099 tier=10 promote=0 demote=0 clubs=18 legs=2 group=61 above=36016 "
                  "name=Western Div 1")
assert new[2:4] == [world[1], "rcal 37000 219 114 0 0 32 80"]
assert new[4] == ("league 36046 cid=4213 slot=3060 tier=10 clubs=20 legs=2 group=61 above=36017 "
                  "name=Southern Combination Div 1")
assert new[5] == "ccup 36091 entry=36045:1,36041:2,36047:1 name=x" and new[7:] == ["fans 0 5 71 700", "nations 70"]
assert new[6] == T.gset_line(61, T.LEVEL10)
print("ok")
