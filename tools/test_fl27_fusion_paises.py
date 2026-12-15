"""fl27_fusion_paises.py: the copies go, the links follow, each pair swaps places both ways."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_fusion_paises as F  # noqa: E402

PERU = """league 1345 cid=502 slot=1236 tier=1 promote=0 demote=2 clubs=18 legs=2 cup=1042 cupall=1 cuptop=1345 cuplow=1353 cupn=36 name=Liga 1 Peru
league 1353 cid=347 slot=1239 tier=2 above=1345 promote=2 demote=2 clubs=18 name=Liga 2 Peru
league 1609 cid=1072 slot=1260 tier=3 above=1353 group=33 name=Liga 3 Peru A
league 1610 cid=1073 slot=1261 tier=3 above=1353 group=33 name=Liga 3 Peru B
league 1611 cid=1074 slot=1296 tier=4 above=1609 group=34 name=Copa Peru A
league 1612 cid=1075 slot=1298 tier=4 above=1609 group=34 name=Copa Peru B
gset 33 up=1353:2 low=1609:2:1353,1610:0:1353
gset 34 up=1609:4 low=1611:4:1609,1612:0:1609
gset 35 up=7:1 low=8:1:7
dates 1042 like=23
rcal 1353 219 143
ghome 1609 66632
ghome 1504 73562,73559
fans 0 3 73562 83383 5
confgroups slots=1236:1,1239:1 countries=1239:151 cups=767:1,2:1""".splitlines()
out, hits, slots = F.edit_world(PERU, F.PAISES["peru"])
assert out == ["league 1345 cid=502 slot=1236 tier=1 promote=0 demote=0 clubs=18 legs=2 name=Liga 1 Peru",
               "gset 35 up=7:1 low=8:1:7", "ghome 1504 83383,83381", "fans 0 3 83383 73562 5",
               "confgroups slots=1236:1 countries= cups=2:1"], out
assert hits == 4 and slots == {"1239", "1260", "1261", "1296", "1298"}
rows = [dict(team=t, rowid=i, comp=c, slot=1) for i, (t, c) in enumerate(((83381, 4200), (73559, 504), (66608, 347), (9, 5)))]
assert F.swap_rows(rows, F.PAISES["peru"], {347}) == [(73559, 0, 4200, 1), (83381, 1, 504, 1), (9, 3, 5, 1)]
for name, conf in F.PAISES.items():
    both = list(conf["real"]) + list(conf["real"].values())
    assert len(both) == len(set(both)), name
    assert not set(conf["attrs"]) & set(conf["drop"]), name
try:
    F.edit_world(["league 5 cid=5 slot=1 above=1353 name=X"] + PERU, F.PAISES["peru"])
    raise AssertionError("un enlace roto no se detecta")
except SystemExit:
    pass
print("ok")
