"""fl27_paraguay_fusion.py's world lines: the copies go, the links follow, the real clubs stay."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_paraguay_fusion as F  # noqa: E402

WORLD = """league 427 cid=449 slot=289 tier=1 promote=0 demote=0 clubs=12 name=Primera
league 342 cid=848 slot=204 tier=2 above=1349 promote=0 demote=0 clubs=16 group=2 name=Intermedia
league 1349 cid=343 slot=1197 tier=1 cup=1041 cuptop=1349 cuplow=342 name=Copia
league 1350 cid=344 slot=1199 above=1349 name=Copia
league 880 cid=3293 slot=1426 above=342 name=Copia
league 1605 cid=1068 slot=1209 above=1350 name=Copia
league 1607 cid=1070 slot=1233 above=1605 name=Copia
league 1351 cid=345 slot=1201 tier=3 above=1350 promote=1 demote=0 clubs=17 group=24 name=Primera B
league 1460 cid=457 slot=1213 tier=4 above=1453 clubs=4 group=29 name=Pre Copa Cordillera
gset 2 up=1349:2 low=342:0:1349,1350:2:1349
gset 3 up=1:2 low=2:2:1
rcal 1349 219 143
dates 1041 like=23
ghome 342 73522,73525
ghome 1350 77799
ghome 1460 69494
confgroups slots=204:1,1197:1 countries=1197:150,289:150 cups=1:1,511:1
jline fl26_join_regional 1 427 1 12 0 0 289 1 69466 1351 0 0 0
jline fl26_join_rcapout 1 73506 1470""".splitlines()

out, hits, slots = F.edit_world(WORLD)
text = "\n".join(out)
assert slots == {"1197", "1199", "1426", "1209", "1233"}
assert not any(" %d " % r in line[:14] for r in F.DROP for line in out)
assert "league 342 cid=848 slot=204 tier=2 above=427 promote=0 demote=0 clubs=16 name=Intermedia" in out
assert "above=342 promote=0 demote=0 clubs=17 name=Primera B" in text
assert "league 1460 cid=457 slot=1213 tier=4 above=1453 clubs=5 name=Pre Copa Cordillera" in out
assert "gset 2 " not in text and "gset 3 up=1:2" in text and "dates 1041" not in text
assert "ghome 342 66503,66497" in out and "ghome 1460 69494,66574" in out
assert "confgroups slots=204:1 countries=289:150 cups=1:1" in out
assert "jline fl26_join_regional 1 427 1 12 0 0 289 3 1261 1351 66573 1462 66574 1460 0 0 0" in out
assert "jline fl26_join_rcapout 3 66490 1470 66573 1462 66574 1460" in out
assert hits == 4
assert len(set(F.REAL.values())) == len(F.REAL) == 41
print("ok")
