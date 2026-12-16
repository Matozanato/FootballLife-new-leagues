"""Comprueba las listas nativas con carpetas de Classics (grupo 12).

    python tools/test_classic_lists.py [--world <livecpk world>]

No escribe nada.  Verifica el estado instalado tras fl27_classic_lists.py: las
cuatro listas confsubteams del grupo 12 (Clubes Clasicos 144, Country Clasicas
102, Marcas Clasicas 40, Classics Siglo XX 8), sus nombres/emblemas en
confsubnames, los 294 equipos en Team.bin, ninguna liga ni slot del grupo 12 y
las 14 competiciones/regulaciones/entradas antiguas quitadas.
"""

import argparse
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_classic_lists as C
import fl27_selection_lists as S
import fl27_sub_selection_lists as Sub
import mkleague as M
import pesdb

DEFAULT = S.DEFAULT_WORLD


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", default=str(DEFAULT))
    a = ap.parse_args()
    world = Path(a.world)
    C.verify(world, C.OLD_CIDS)
    Sub.verify(world)
    files = S.world_files(world)
    lines, _bom, _eol = S.read_world(files[0])
    if len(files) == 2:
        assert files[0].read_bytes() == files[1].read_bytes(), (
            "las dos copias del mundo difieren"
        )
    segs = [s for s in C.parse_confsubteams(lines) if s[0] == C.GROUP]
    assert len(segs) == len(C.FOLDERS), len(segs)
    want_counts = {spec["fold"]: spec["teams"] for spec in C.FOLDERS}
    subnames = C.parse_subnames(lines)
    all_ids = []
    by_fold = {}
    for _g, c, f, ids in segs:
        assert c == 0, (c, f)
        by_fold[f] = ids
        all_ids.extend(ids)
    assert [f for _g, _c, f, _ids in segs] == [spec["fold"] for spec in C.FOLDERS], [
        f for _g, _c, f, _ids in segs
    ]
    assert {f: len(ids) for f, ids in by_fold.items()} == want_counts, {
        f: len(ids) for f, ids in by_fold.items()
    }
    assert len(all_ids) == 294 and len(set(all_ids)) == 294
    for spec in C.FOLDERS:
        parent, cid_emb, label = subnames[spec["fold"]]
        assert parent == 0 and cid_emb == spec["cid"] and label == spec["label"]
    assert subnames[C.FOLDERS[0]["fold"]][2] == "Clubes Clásicos"
    assert subnames[C.FOLDERS[1]["fold"]][2] == "Country Clásicas"
    assert subnames[C.FOLDERS[2]["fold"]][2] == "Marcas Clásicas"
    assert subnames[C.FOLDERS[3]["fold"]][2] == "Classics Siglo XX"

    db = world / "common/etc/pesdb"
    teams = pesdb.team_rows(pesdb.load("Team", db))
    names = {f: {teams[t]["name"].strip() for t in ids} for f, ids in by_fold.items()}
    assert "1969 AC Milan" in names[766], sorted(names[766])[:5]
    assert "2015 Santa Fe" in names[766], sorted(names[766])[-5:]
    assert "Argentina Classics" in names[767], sorted(names[767])[:5]
    assert "Nike Stars" in names[768], sorted(names[768])[:5]
    assert "Colombia Siglo XX" in names[769], sorted(names[769])[:5]
    for tid in all_ids:
        assert tid in teams, tid
        assert teams[tid]["name"].strip(), tid
    # the 110 national classics keep their national bit; the 183 clubs/brands do not
    nat = sum(1 for tid in all_ids if teams[tid]["raw"][0x53] & 0x80)
    assert nat == 110, nat

    ci = next(l for l in lines if l.startswith("confgroups "))
    cg, _order = S.parse_confgroups(ci)
    assert C.GROUP not in cg["slots"].values(), "quedan slots del grupo 12"
    if "countries" in cg:
        assert set(cg["countries"]) <= set(cg["slots"])
    # region 222 is still used by Premier League U17/U19; it stays in confgroups/order
    assert any(l.startswith("league ") and "region=222" in l for l in lines), (
        "region 222 deberia seguir por Premier League U17/U19"
    )
    assert cg.get("regions", {}).get(222) == 0, "region 222 quitada de confgroups"
    order_line = next((l for l in lines if l.startswith("order ")), "")
    assert "222" in order_line.split(None, 1)[1].split(","), (
        "region 222 quitada de order"
    )
    confteams = S.parse_confteams(lines)
    assert {g: len(v) for g, v in confteams.items()} == {
        6: 11,
        7: 32,
        8: 91,
        9: 14,
        13: 4,
    }, {g: len(v) for g, v in confteams.items()}

    comp = pesdb.wesys_unpack((db / "Competition.bin").read_bytes())
    regs = pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    ents = pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    assert not any(
        M.comp_cid(comp, o) in C.OLD_CIDS for o in range(0, len(comp), M.COMP)
    ), "competicion de Classics en Competition.bin"
    assert not any(
        M.reg_cid(regs, o) in C.OLD_CIDS for o in range(0, len(regs), M.REG)
    ), "regulacion de Classics en CompetitionRegulation.bin"
    assert not any(r["comp"] in C.OLD_CIDS for r in pesdb.entry_rows(ents)), (
        "entrada de Classics en CompetitionEntry.bin"
    )
    zero_comp = sum(
        1 for o in range(0, len(comp), M.COMP) if not any(comp[o : o + M.COMP])
    )
    zero_reg = sum(
        1 for o in range(0, len(regs), M.REG) if not any(regs[o : o + M.REG])
    )
    assert zero_comp >= 1021, zero_comp
    assert zero_reg >= 1021, zero_reg

    # no old Classics league in the world
    for l in lines:
        if l.startswith("league "):
            nm = l.rsplit("name=", 1)[1]
            assert not re.match(
                r"^(Clubes Clásicos \d+/\d+|Selecciones Clásicas \d+/\d+|Marcas Clásicas \d+/\d+|Country Classics Siglo XX)$",
                nm,
            ), nm
    print(
        "Classics lists: OK -- 4 carpetas (144/102/40/8 = 294 equipos), 0 ligas del grupo 12, 0 competiciones antiguas"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
