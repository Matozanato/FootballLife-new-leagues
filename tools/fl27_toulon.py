"""Torneo de Esperanzas de Toulon como copa jugable: 2 grupos de 4, tercer puesto y final.

La copa era una línea `ccup` con una eliminatoria sin regulación (3163). La fase de grupos pasa a
una regulación nueva y la final a la 750, igual que los demás torneos juveniles. Sin --apply no
escribe nada.

    python tools/fl27_toulon.py --root <mundo livecpk> --modules <modules> [--apply]
"""
import argparse
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mkleague as M
import pesdb
from fl27_copas_pendientes import World, build_catalogue, write_catalogue
from fl27_juveniles_aclelite import (HOSTS, KNOCKOUT_TEMPLATE, Builder, copy_emblems, fixed, loser,
                                     place, round_robin, winner)

RID = 750
NAME = "Torneo de Esperanzas de Toulon"
CODE = "FL_YG750_G"
GROUP_DAYS = [153, 156, 159]
FINAL_DAY = 164


def national_teams(w):
    """the one team of each single-club league named in the old ccup line, in its order"""
    line = next(l for l in w.lines if l.startswith("ccup %d " % RID))
    leagues = [int(e.split(":")[0]) for e in re.search(r" entry=(\S+)", line).group(1).split(",")]
    entries = pesdb.wesys_unpack((w.db / "CompetitionEntry.bin").read_bytes())
    teams = []
    for league in leagues:
        cid = M.reg_cid(w.regs, w.reg_offsets()[league])
        own = [int.from_bytes(entries[o + M.E_TEAM:o + M.E_TEAM + 4], "little")
               for o in range(0, len(entries), 12)
               if entries[o + M.E_CID] | entries[o + M.E_CID_HI] << 8 == cid]
        if len(own) != 1:
            raise SystemExit("la liga %d tiene %d equipos, se esperaba 1" % (league, len(own)))
        teams.append(own[0])
    return teams


def build(w):
    if w.find_code(CODE) is not None:
        raise SystemExit("ya aplicado: %s existe" % CODE)
    teams = national_teams(w)
    assert len(teams) == 8, teams
    b = Builder(w)
    cid = M.reg_cid(w.regs, w.reg_offsets()[RID])
    host = HOSTS["UEFA"]
    b.drop_lines(RID)
    groups = [round_robin([fixed(t) for t in teams[i::2]]) for i in range(2)]
    group_cid, (a, c) = b.add_group_stage(NAME + " - Fase de grupos", CODE, host, GROUP_DAYS,
                                          groups, RID)
    third = (0, place(a, 2), place(c, 2))
    final = (0, place(a, 1), place(c, 1))
    b.put_regulation(RID, cid, KNOCKOUT_TEMPLATE, NAME)
    b.add_cup(RID, NAME, host, GROUP_DAYS[-1] + 2, [[FINAL_DAY]], [third, final], ["Final"])
    b.emblems.append((cid, group_cid))
    return b, teams


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--modules", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--backups", default="D:/FL27-backups")
    a = ap.parse_args()
    w = World(a.root)
    modules = Path(a.modules)
    catalogue = modules / "fl26cups.txt"
    b, teams = build(w)
    rows = build_catalogue(w, catalogue.read_text(encoding="utf-8"))
    cups = sum(l.startswith("sline fl26_swiss_tcup ") for l in w.lines)
    assert cups <= 256
    print("equipos:", teams)
    print("copas tcup: %d (max 256); tablas de grupo hasta %d (max 255); catalogo: %d filas"
          % (cups, b.group_id - 1, len(rows)))
    if not a.apply:
        print("simulación: no se ha escrito nada")
        return
    backup = Path(a.backups) / ("toulon-" + time.strftime("%Y%m%d-%H%M%S"))
    backup.mkdir(parents=True)
    for path, label in ((w.db / "Competition.bin", "Competition.bin"),
                        (w.db / "CompetitionRegulation.bin", "CompetitionRegulation.bin"),
                        (w.root / "fl26world.txt", "fl26world.txt"),
                        (modules / "fl26world.txt", "modules-fl26world.txt"),
                        (catalogue, "fl26cups.txt")):
        if path.exists():
            shutil.copy2(path, backup / label)
    (w.db / "Competition.bin").write_bytes(pesdb.wesys_pack(bytes(w.comp)))
    (w.db / "CompetitionRegulation.bin").write_bytes(pesdb.wesys_pack(bytes(w.regs)))
    text = (w.eol.join(w.lines) + w.eol).encode("utf-8")
    (w.root / "fl26world.txt").write_bytes(text)
    if (modules / "fl26world.txt").exists():
        (modules / "fl26world.txt").write_bytes(text)
    write_catalogue(catalogue, rows)
    print("emblemas copiados:", copy_emblems(w, b.emblems))
    check = World(a.root)
    assert check.comp == w.comp and check.regs == w.regs and check.lines == w.lines, "round-trip"
    print("round-trip correcto. respaldo:", backup)


if __name__ == "__main__":
    main()
