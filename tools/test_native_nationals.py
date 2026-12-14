"""Comprueba la conversion de selecciones mayores a listas nativas.

    python tools/test_native_nationals.py [--root <livecpk world>]

No escribe nada.  Verifica que las 155 selecciones de ligas de un equipo y las
8 de Country Classics Siglo XX estan en su linea nationals, sin liga, con su
Country.bin de continente, y que todas las ligas clasicas son exhibition.
"""

import argparse
import collections
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_classic_clubs7 as C
import fl27_native_nationals as N
import pesdb
import playeredit as E

DEFAULT = Path(r"D:/SP Football Life 2027 - copia (2)/SiderAddons/livecpk/_FL26Fusion")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(DEFAULT))
    a = ap.parse_args()
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    worlds = C.read_worlds(C.world_files(root))
    lines0 = worlds[0][4]

    nat = {}
    for l in lines0:
        m = re.match(r"nationals slot=(\d+) teams=([\d,]+) name=", l)
        if m:
            ids = [int(x) for x in m.group(2).split(",") if x]
            assert len(ids) == len(set(ids)), ("repetido slot", m.group(1))
            assert len(ids) <= 256, ("slot lleno", m.group(1), len(ids))
            nat[int(m.group(1))] = set(ids)
    assert sorted(nat) == [0, 1, 2, 3, 4], nat.keys()

    expected = {}
    conf_expected = {}
    for slot, ids, conf in N.SLOTS:
        for tid in ids:
            expected[tid] = slot
            conf_expected[tid] = conf
    for tid, slot in expected.items():
        assert tid in nat[slot], (tid, slot)
    # the two FIFA members were already in the native lines and stay there
    assert 81920 in nat[4] and 81921 in nat[1]

    country = pesdb.load("Country", db)
    fid_at = {}
    for o in range(0, len(country), 1420):
        fid = (int.from_bytes(country[o : o + 4], "little") >> 10) & 0x1FF
        fid_at[fid] = o
    teams = pesdb.team_rows(pesdb.load("Team", db))
    for tid, conf in conf_expected.items():
        fid = (int.from_bytes(teams[tid]["raw"][0x46:0x48], "little") >> 2) & 0x1FF
        assert country[fid_at[fid] + 5] == conf, (
            tid,
            fid,
            country[fid_at[fid] + 5],
            conf,
        )

    entries = pesdb.entry_rows(pesdb.load("CompetitionEntry", db))
    cnt = collections.Counter(r["comp"] for r in entries)
    left = []
    for c, n in cnt.items():
        if n != 1:
            continue
        r = next(r for r in entries if r["comp"] == c)
        t = teams.get(r["team"])
        if (
            t
            and t["raw"][0x53] & 0x80
            and not N.is_youth(t["name"])
            and "classic" not in t["name"].lower()
        ):
            left.append((c, r["team"], t["name"]))
    assert not left, left[:10]
    assert 4261 not in cnt, "Country Classics Siglo XX sigue teniendo liga"
    for r in entries:
        if r["comp"] == 4261:
            raise AssertionError("entrada de 4261")

    ci = next(l for l in lines0 if l.startswith("confgroups "))
    slots = {
        int(x.split(":")[0]): int(x.split(":")[1])
        for x in re.search(r"\bslots=(\S*)", ci).group(1).split(",")
        if x
    }
    g12 = {s for s, g in slots.items() if g == 12}
    rows = 0
    for l in lines0:
        m = re.match(r"league \d+ cid=(\d+) .*?slot=(\d+)", l)
        if m and int(m.group(2)) in g12:
            rows += 1
            assert "exhibition=1" in l, ("clasica sin exhibition", l[:100])
    assert rows == 13, rows

    assign = pesdb.load("PlayerAssignment", db)
    for tid in (93326, 93327, 93328, 93329, 93330, 93331, 93332, 93333):
        n = sum(
            1
            for o in range(0, len(assign), E.A_REC)
            if C.u32(assign, o + E.A_TID) == tid
        )
        assert n == 23, (tid, n)
        for suf in ("_r", "_r_l", "_r_ll"):
            p = root / "common/render/symbol/flag" / ("e_%06d%s.png" % (tid, suf))
            assert p.exists() and p.stat().st_size > 500, p

    print(
        "Native nationals: OK -- %d selecciones en nationals, 0 ligas de un equipo, 13 clasicas exhibition"
        % len(expected)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
