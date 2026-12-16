"""Comprueba las listas nativas jerárquicas de las selecciones Sub (grupo 10).

    python tools/test_sub_selection_lists.py [--world <livecpk world>]

No escribe nada.  Verifica el estado instalado tras fl27_sub_selection_lists.py: 24 listas
confsubteams (6 continentes x Sub-15/17/20/23) con 852 selecciones únicas y nacionales en
Team.bin, sin slots ni ligas de un equipo del grupo 10, con confsubnames y las listas
mayores (confteams) intactas.
"""

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_selection_lists as S
import fl27_sub_selection_lists as Sub
import mkleague as M
import pesdb

DEFAULT = S.DEFAULT_WORLD
EXPECTED_BY_CONT = {
    310: {"Sub-15": 46, "Sub-17": 46, "Sub-20": 46, "Sub-23": 46},
    309: {"Sub-15": 54, "Sub-17": 54, "Sub-20": 54, "Sub-23": 54},
    314: {"Sub-15": 35, "Sub-17": 35, "Sub-20": 35, "Sub-23": 35},
    308: {"Sub-15": 10, "Sub-17": 10, "Sub-20": 10, "Sub-23": 10},
    315: {"Sub-15": 12, "Sub-17": 12, "Sub-20": 12, "Sub-23": 12},
    307: {"Sub-15": 56, "Sub-17": 56, "Sub-20": 56, "Sub-23": 56},
}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", default=str(DEFAULT))
    a = ap.parse_args()
    world = Path(a.world)
    Sub.verify(world)
    lines, _bom, _eol = S.read_world(S.world_files(world)[0])
    db = world / "common/etc/pesdb"
    M.CID_WIDE = True
    segs = [s for s in Sub.parse_confsubteams(lines) if s[0] == 10]
    assert len(segs) == 24, len(segs)
    byc = {}
    all_ids = []
    for g, c, f, ids in segs:
        assert g == 10
        byc.setdefault(c, {})[f] = ids
        all_ids.extend(ids)
    assert set(byc) == set(EXPECTED_BY_CONT), sorted(byc)
    subnames = Sub.parse_subnames(lines)
    for c, want in EXPECTED_BY_CONT.items():
        got = {subnames[f][2]: len(ids) for f, ids in byc[c].items()}
        assert got == want, (c, got)
    assert len(all_ids) == 852 and len(set(all_ids)) == 852
    teams = pesdb.team_rows(pesdb.load("Team", db))
    for tid in all_ids:
        assert tid in teams, tid
        assert teams[tid]["raw"][0x53] & 0x80, (tid, teams[tid]["name"])
    assert all(teams[t]["name"] for t in all_ids), (
        "selección Sub sin nombre en Team.bin"
    )

    confteams = S.parse_confteams(lines)
    assert {g: len(v) for g, v in confteams.items()} == {
        6: 11,
        7: 32,
        8: 91,
        9: 14,
        13: 4,
    }
    ci = next(l for l in lines if l.startswith("confgroups "))
    cg, _order = S.parse_confgroups(ci)
    assert 10 not in set(cg["slots"].values()), "quedan slots del grupo 10"
    folders = {f for c in byc for f in byc[c]}
    submap = Sub.parse_submap(lines)
    assert not (set(submap.values()) & folders), "confsub apunta a carpetas Sub"
    assert len(submap) > 0, "confsub debería conservar las demás carpetas"
    for f in folders:
        parent, cid_emb, cat = subnames[f]
        assert parent == 0 and cat in Sub.CATEGORIES and 9912 <= cid_emb <= 9915, (
            f,
            subnames[f],
        )

    leagues = [l for l in lines if l.startswith("league ")]
    sub_left = [
        l
        for l in leagues
        if "clubs=1 " in l
        and "kickoff=166 " in l
        and "tier=0 " in l
        and re.search(r" Sub-(15|17|20|23)$", l.rsplit("name=", 1)[1])
    ]
    assert not sub_left, sub_left[:5]
    natives = [l for l in lines if l.startswith("nationals ")]
    assert sorted(
        int(re.search(r"teams=([\d,]+)", l).group(1).count(",") + 1) for l in natives
    ) == [10, 35, 46, 54, 55]

    comp = pesdb.wesys_unpack((db / "Competition.bin").read_bytes())
    regs = pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    zero_comp = sum(
        1 for o in range(0, len(comp), M.COMP) if not any(comp[o : o + M.COMP])
    )
    zero_reg = sum(
        1 for o in range(0, len(regs), M.REG) if not any(regs[o : o + M.REG])
    )
    assert zero_comp >= 1007, zero_comp
    assert zero_reg >= 1007, zero_reg
    print(
        "Sub selection lists: OK -- 24 listas (6 continentes x 4 categorias), 852 selecciones, 0 ligas Sub de un equipo"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
