"""fl27_england_level8.py: 176 distinct clubs, distinct abbreviations, balanced promotion links."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_england_level8 as X  # noqa: E402

clubs = [c for v in X.CLUBS.values() for c in v]
assert len(X.CLUBS) == 8 and len(clubs) == len(set(clubs)) == 176 and all(len(v) == 22 for v in X.CLUBS.values())
for v in X.CLUBS.values():
    abbrs = X.make_abbrs(v)
    assert len(set(abbrs)) == 22 and all(len(x) == 3 and x.isalnum() for x in abbrs), abbrs
ups = list(X.ABOVE.values())
assert all(ups.count(u) == 2 for u in (1629, 1630, 1631, 1632))
world = ["league 36003 cid=4170 tier=8 above=1630 name=NPL East", "league 36008 cid=4175 above=36000 name=A",
         "gset 59 up=1629:2,1630:2,1631:2,1632:2 low=36002:1:1,36003:1:1", "fans 0 5 70 700 7", "jline x 70"]
new = X.edit_world(world, {70: 71})
assert new[0] == world[0].replace("above=1630", "above=1632") and new[1] == world[1] and new[4] == world[4]
assert new[2].endswith("low=36002:1:0,36003:1:3") and new[3] == "fans 0 5 71 700 7"
assert X.edit_world(new, {70: 71}) == new
assert X.set_confederation("70 4\r\n700 4\r\n71 2", {70}) == "70 2\r\n700 4\r\n71 2"
print("ok")
