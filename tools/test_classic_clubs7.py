"""Comprueba la liga Clubes Clasicos 7/7 del mundo FL27.

    python tools/test_classic_clubs7.py [--root <livecpk world>]

No escribe nada.  Comprueba el mundo, las tablas, las plantillas y los escudos;
sale 0 cuando todo esta en su sitio.
"""

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_classic_clubs7 as C
import mkleague as M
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

    line = None
    for _p, _b, _bom, _eol, lines in worlds:
        found = [
            x
            for x in lines
            if x.startswith("league ") and "name=Clubes Clásicos 7/7" in x
        ]
        assert len(found) == 1, (_p, found)
        if line is None:
            line = found[0]
        else:
            assert found[0] == line, "los dos fl26world.txt no coinciden"
    slot = int(re.search(r"\bslot=(\d+)", line).group(1))
    rid = int(line.split()[1])
    cid = int(re.search(r"\bcid=(\d+)", line).group(1))
    assert "exhibition=1" in line, line
    assert "clubs=%d" % len(C.NEW) in line, line
    assert any(
        "slots=" in x and (":%d" % C.GROUP) in x and ("%d:%d" % (slot, C.GROUP)) in x
        for x in worlds[0][4]
        if x.startswith("confgroups ")
    ), "slot sin grupo 12"

    team = pesdb.load("Team", db)
    comp = pesdb.load("Competition", db)
    regs = pesdb.load("CompetitionRegulation", db)
    ents = pesdb.load("CompetitionEntry", db)
    assign = pesdb.load("PlayerAssignment", db)
    teams = pesdb.team_rows(team)

    comps = [r for r in pesdb.comp_rows(comp) if r["id"] == cid]
    assert len(comps) == 1 and comps[0]["code"] == C.NEW_CODE, comps
    reg_rows = [o for o in range(0, len(regs), M.REG) if M.reg_cid(regs, o) == cid]
    assert len(reg_rows) == 1, "regulacion"
    assert int.from_bytes(regs[reg_rows[0] + 2 : reg_rows[0] + 4], "little") == rid, (
        "reg id"
    )
    reg = pesdb.reg_rows(regs[reg_rows[0] : reg_rows[0] + M.REG])[0]
    assert reg["type"] == 4 and reg["teams"] == len(C.NEW), reg
    assert reg["name"] == "Clubes Clásicos 7/7", reg["name"]
    for i, old in enumerate(C.OLD_CIDS):
        got = [r for r in pesdb.reg_rows(regs) if r["comp"] == old]
        assert len(got) == 1 and got[0]["name"] == "Clubes Clásicos %d/7" % (i + 1), (
            old,
            got,
        )

    rows = [r for r in pesdb.entry_rows(ents) if r["comp"] == cid]
    assert len(rows) == len(C.NEW), len(rows)
    assert sorted(r["slot"] for r in rows) == list(range(1, len(rows) + 1))
    got = {teams[r["team"]]["name"]: r["team"] for r in rows}
    want = {"%d %s" % (e[0], e[2]) for e in C.NEW}
    assert set(got) == want, sorted(set(got) ^ want)
    tids = [r["team"] for r in rows]
    assert len(set(tids)) == len(tids)
    for tid in tids:
        t = teams[tid]
        assert t["raw"][C.T_POOL] == 0x07, ("T_POOL", tid, t["raw"][C.T_POOL])
        assert t["raw"][C.T_NATIONAL] & 0x80 == 0, ("seleccion", tid)
        n = sum(
            1
            for o in range(0, len(assign), E.A_REC)
            if C.u32(assign, o + E.A_TID) == tid
        )
        assert n >= 18, (tid, n)
        for suf in ("_r", "_r_l", "_r_ll"):
            p = root / "common/render/symbol/flag" / ("e_%06d%s.png" % (tid, suf))
            assert p.exists() and p.stat().st_size > 500, p

    # no classic team of the world plays two classic leagues
    classic = [
        r for r in pesdb.entry_rows(ents) if r["comp"] in C.OLD_CIDS or r["comp"] == cid
    ]
    seen = {}
    for r in classic:
        assert r["team"] not in seen, (r["team"], seen[r["team"]], r["comp"])
        seen[r["team"]] = r["comp"]

    print(
        "Classic Clubs 7/7: OK -- cid %d, reg %d, slot %d, %d teams, %d files"
        % (cid, rid, slot, len(rows), len(tids) * 3)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
