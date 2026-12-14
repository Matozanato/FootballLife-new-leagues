"""Comprueba Country Classics Siglo XX en el mundo FL27.

    python tools/test_country_xx.py [--root <livecpk world>]

No escribe nada.  Sale 0 cuando la liga, los ocho equipos, sus 23 jugadores y
los escudos estan en su sitio.
"""

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_classic_clubs7 as C
import fl27_country_xx as X
import pesdb
import playeredit as E

DEFAULT = Path(r"D:/SP Football Life 2027 - copia (2)/SiderAddons/livecpk/_FL26Fusion")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(DEFAULT))
    a = ap.parse_args()
    root = Path(a.root)
    worlds = C.read_worlds(C.world_files(root))
    found = []
    for _p, _b, _bom, _eol, lines in worlds:
        hit = [
            l for l in lines if l.startswith("league ") and "name=" + X.LEAGUE_NAME in l
        ]
        assert len(hit) == 1, (_p, hit)
        found.append(hit[0])
    assert len(set(found)) == 1, "los dos mundos no coinciden"
    line = found[0]
    cid = int(__import__("re").search(r"\bcid=(\d+)", line).group(1))
    rid = int(line.split()[1])
    slot = int(__import__("re").search(r"\bslot=(\d+)", line).group(1))
    assert "exhibition=1" in line and "clubs=8" in line, line
    assert any(
        ":%d" % X.GROUP in l and ("%d:%d" % (slot, X.GROUP)) in l
        for l in worlds[0][4]
        if l.startswith("confgroups ")
    ), "slot sin grupo 12"

    db = root / "common/etc/pesdb"
    comp = pesdb.load("Competition", db)
    regs = pesdb.load("CompetitionRegulation", db)
    ents = pesdb.load("CompetitionEntry", db)
    team = pesdb.load("Team", db)
    assign = pesdb.load("PlayerAssignment", db)
    player = pesdb.load("Player", db)
    teams = pesdb.team_rows(team)
    players = {}
    for o in range(0, len(player), E.P_REC):
        pid = int.from_bytes(player[o + E.P_ID : o + E.P_ID + 4], "little")
        players[pid] = player[o : o + E.P_REC]

    assert any(
        pesdb.cstr(comp[o + 8 : o + 36]) == X.NEW_CODE for o in range(0, len(comp), 36)
    ), "codigo"
    rows = [r for r in pesdb.entry_rows(ents) if r["comp"] == cid]
    assert len(rows) == 8 and sorted(r["slot"] for r in rows) == list(range(1, 9)), rows
    assert {teams[r["team"]]["name"] for r in rows} == set(X.COUNTRIES), "nombres"
    reg = [
        o
        for o in range(0, len(regs), 2352)
        if (regs[o + 8] | regs[o + 0x910] << 8) == cid
    ]
    assert len(reg) == 1, "regulacion"
    assert int.from_bytes(regs[reg[0] + 2 : reg[0] + 4], "little") == rid, "reg id"
    name = pesdb.cstr(regs[reg[0] + 0x14 : reg[0] + 0x14 + 115])
    assert name == X.LEAGUE_NAME, name

    allp = set()
    for r in rows:
        tid = r["team"]
        t = teams[tid]
        assert t["raw"][X.T_NATIONAL] & 0x80, ("seleccion", tid)
        assert t["raw"][X.T_POOL] == 0x07, ("T_POOL", tid)
        pids = [
            C.u32(assign, o + E.A_PID)
            for o in range(0, len(assign), E.A_REC)
            if C.u32(assign, o + E.A_TID) == tid
        ]
        assert len(pids) == 23, (tid, len(pids))
        assert len(set(pids)) == 23, ("repetido en el equipo", tid)
        assert not (set(pids) & allp), ("jugador en dos equipos", tid)
        allp |= set(pids)
        gk = sum(
            1 for p in pids if (int.from_bytes(players[p], "little") >> 434) & 15 == 0
        )
        assert gk >= 2, (tid, "porteros", gk)
        for suf in ("_r", "_r_l", "_r_ll"):
            f = root / "common/render/symbol/flag" / ("e_%06d%s.png" % (tid, suf))
            assert f.exists() and f.stat().st_size > 500, f

    print(
        "Country Classics Siglo XX: OK -- cid %d, reg %d, slot %d, 8 teams, 184 players"
        % (cid, rid, slot)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
