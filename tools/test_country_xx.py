"""Comprueba las 8 selecciones Country Classics Siglo XX ya nativas.

    python tools/test_country_xx.py [--root <livecpk world>]

Tras la conversion a listas natives, las ocho selecciones no tienen liga:
estan en nationals (0 Europa / 3 America del Sur), con sus 23 jugadores,
T_NATIONAL y sus escudos.
"""

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_classic_clubs7 as C
import pesdb
import playeredit as E

DEFAULT = Path(r"D:/SP Football Life 2027 - copia (2)/SiderAddons/livecpk/_FL26Fusion")
TEAMS = [
    (93326, "Colombia Siglo XX", 3),
    (93327, "Argentina Siglo XX", 3),
    (93328, "Brazil Siglo XX", 3),
    (93329, "España Siglo XX", 0),
    (93330, "Inglaterra Siglo XX", 0),
    (93331, "Italia Siglo XX", 0),
    (93332, "Francia Siglo XX", 0),
    (93333, "Alemania Siglo XX", 0),
]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(DEFAULT))
    a = ap.parse_args()
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    worlds = C.read_worlds(C.world_files(root))
    lines0 = worlds[0][4]
    assert not any(l.startswith("league ") and " cid=4261 " in l for l in lines0), (
        "Country Classics Siglo XX sigue siendo liga"
    )
    nat = {}
    for l in lines0:
        m = re.match(r"nationals slot=(\d+) teams=([\d,]+) name=", l)
        if m:
            nat[int(m.group(1))] = {int(x) for x in m.group(2).split(",") if x}
    teams = pesdb.team_rows(pesdb.load("Team", db))
    assign = pesdb.load("PlayerAssignment", db)
    for tid, name, slot in TEAMS:
        assert teams[tid]["name"] == name, (tid, teams[tid]["name"])
        assert tid in nat[slot], (tid, slot)
        t = teams[tid]
        assert t["raw"][0x53] & 0x80, ("seleccion", tid)
        assert t["raw"][0x4F] == 0x07, ("T_POOL", tid)
        n = sum(
            1
            for o in range(0, len(assign), E.A_REC)
            if C.u32(assign, o + E.A_TID) == tid
        )
        assert n == 23, (tid, n)
        for suf in ("_r", "_r_l", "_r_ll"):
            p = root / "common/render/symbol/flag" / ("e_%06d%s.png" % (tid, suf))
            assert p.exists() and p.stat().st_size > 500, p
    print("Country Classics Siglo XX: OK -- 8 selecciones en nationals (0/3), sin liga")
    return 0


if __name__ == "__main__":
    sys.exit(main())
