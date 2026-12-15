"""Comprueba las listas de selecciones de Oceania, No-FIFA, CONIFA, Regionales y WUFA.

    python tools/test_selection_lists.py [--world <livecpk world>]

No escribe nada.  Verifica el estado instalado tras fl27_selection_lists.py: una línea
confteams con 11/31/91/14/4 equipos (151 selecciones únicas, todas nacionales en Team.bin),
sin slots ni ligas de un equipo de esos grupos, las nativas de nationals intactas (200),
y las tablas sin las 151 competiciones de un equipo (al menos 155 filas de competición y
regulación a cero).  Las listas Sub tienen su prueba en test_sub_selection_lists.py.
"""

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_selection_lists as S
import fl27_cup_parents as C  # noqa: E402
import mkleague as M
import pesdb

DEFAULT = S.DEFAULT_WORLD


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", default=str(DEFAULT))
    a = ap.parse_args()
    world = Path(a.world)
    S.verify(world)
    files = S.world_files(world)
    if len(files) == 2:
        assert files[0].read_bytes() == files[1].read_bytes(), (
            "las dos copias del mundo difieren"
        )
    lines, _bom, _eol = S.read_world(files[0])
    db = world / "common/etc/pesdb"
    M.CID_WIDE = True

    ct = S.parse_confteams(lines)
    assert {g: len(v) for g, v in ct.items()} == S.EXPECTED, {
        g: len(v) for g, v in ct.items()
    }
    ids = {x for v in ct.values() for x in v}
    assert len(ids) == 151
    teams = pesdb.team_rows(pesdb.load("Team", db))
    for tid in ids:
        assert tid in teams, tid
        assert teams[tid]["raw"][0x53] & 0x80, (tid, teams[tid]["name"])
    for g, tid, name in (
        (6, 82889, "Nueva Zelanda"),
        (7, 81924, "Reunión"),
        (8, 81929, "Cataluña"),
        (9, 81968, "Andalucía"),
        (13, 82877, "Surrey"),
    ):
        assert tid in ct[g], (g, tid)
        assert teams[tid]["name"] == name, (tid, teams[tid]["name"])

    ci = next(l for l in lines if l.startswith("confgroups "))
    cg, _order = S.parse_confgroups(ci)
    assert not (set(cg["slots"].values()) & set(S.GROUPS)), (
        "quedan slots de esos grupos"
    )
    groups = {}
    for g in cg["slots"].values():
        groups[g] = groups.get(g, 0) + 1
    assert set(groups) == {0, 1, 2, 3, 4, 5, 11, 12}, groups
    assert set(cg["countries"]) <= set(cg["slots"]), "countries con slot inexistente"

    leagues = [l for l in lines if l.startswith("league ")]
    assert leagues, "no hay ligas en el mundo"
    league_slots = {int(S.field(l, "slot")) for l in leagues}
    assert len(league_slots) == len(leagues), "slots de liga repetidos"
    assert league_slots <= {int(x) for x in cg["slots"]}, "liga sin grupo"
    senior = []
    for l in leagues:
        if (
            "clubs=1 " in l
            and "kickoff=166 " in l
            and "tier=0 " in l
            and not re.search(r"(?i) name=.* sub-\d+$", l)
        ):
            senior.append(l[:120])
    assert not senior, senior[:5]
    natives = {}
    for l in lines:
        m = re.match(r"nationals slot=(\d+) teams=([\d,]+) name=(.*)", l)
        if m:
            natives[int(m.group(1))] = (len(m.group(2).split(",")), m.group(3).strip())
    assert natives == {
        0: (55, "Europa"),
        1: (54, "África"),
        2: (35, "Norte y Centroamérica"),
        3: (10, "América del Sur"),
        4: (46, "Asia"),
    }, natives
    assert not (
        ids
        & {
            int(x)
            for l in lines
            if l.startswith("nationals ")
            for x in S.field(l, "teams").split(",")
            if x
        }
    )

    comp = pesdb.wesys_unpack((db / "Competition.bin").read_bytes())
    regs = pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    ents = pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    zero_comp = sum(
        1 for o in range(0, len(comp), M.COMP) if not any(comp[o : o + M.COMP])
    )
    zero_reg = sum(
        1 for o in range(0, len(regs), M.REG) if not any(regs[o : o + M.REG])
    )
    assert zero_comp >= 155, zero_comp
    assert zero_reg >= 155, zero_reg
    assert ents and not len(ents) % M.ENT
    assert not C.find_orphans(regs), C.find_orphans(regs)
    comp_cids = {
        M.comp_cid(comp, o)
        for o in range(0, len(comp), M.COMP)
        if any(comp[o : o + M.COMP])
    }
    for l in leagues:
        assert int(S.field(l, "cid")) in comp_cids, l[:120]
    print(
        "Selection lists: OK -- 151 selecciones en 5 listas (11/31/91/14/4), 0 ligas de un equipo sénior, %d ligas"
        % len(leagues)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
