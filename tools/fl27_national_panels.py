"""Give the created senior national teams their Select Team panels back, played like the natives.

    python tools/fl27_national_panels.py GAME BACKUP OUT

fl27_native_nationals.py moved the created senior national teams (Oceania, No-FIFA, CONIFA,
Regional, Country Classics Siglo XX) into the game's continent lists (Europa, Asia...) and dropped
their one-team leagues. The user wants them in their own panels, as before, but behaving like the
native national teams: those have no league of a season and play only where a cup enters them.

From BACKUP, the native-nationals-<stamp> folder that tool wrote before its change, this takes
back both world files and CompetitionEntry.bin, and then:

- marks each senior one-team national league exhibition=1: it stays the team's panel in Select
  Team, and is never registered in a Master League season (fl26joindll), like a native national
  team, which has no league; cups still enter the team by id;
- keeps the classic leagues exhibition=1 and the Country.bin confederations of the installed game
  (the part of fl27_native_nationals.py that is kept);
- drops the one-team leagues of China Taipei and South Sudan (32785/32786), which the native lists
  of Asia and Africa already hold, with their entries.

Writes the changed files to OUT, in the same places under SiderAddons; nothing in the game is
touched.
"""
import argparse
import re
import shutil
from pathlib import Path

import mkleague as M

DB = "livecpk/_FL26Fusion/common/etc/pesdb"
WORLDS = {"modules/fl26world.txt": "modules-fl26world.txt",
          "livecpk/_FL26Fusion/fl26world.txt": "_FL26Fusion-fl26world.txt"}
ENTRY = "CompetitionEntry.bin"
DUPLICATES = {32785: 81920, 32786: 81921}  # league: its national team, held by a native list
CLASSICS = re.compile(r" name=(Clubes Clásicos|Selecciones Clásicas|Marcas Clásicas) \d+/\d+$")


def senior_one_team(line):
    return (line.startswith("league ") and " clubs=1 " in line and " kickoff=166 " in line
            and " tier=0 " in line and not re.search(r"(?i) name=.* sub-\d+$", line))


def mark(line):
    if " exhibition=" in line:
        return line
    return line.replace(" kickoff=166 ", " kickoff=166 exhibition=1 ", 1)


def rewrite(text):
    nl = "\r\n" if "\r\n" in text else "\n"
    out, marked, dropped = [], 0, 0
    for line in text.split(nl):
        reg = re.match(r"league (\d+) ", line)
        if reg and int(reg.group(1)) in DUPLICATES:
            dropped += 1
            continue
        if senior_one_team(line) or (line.startswith("league ") and CLASSICS.search(line)):
            new = mark(line)
            marked += new != line
            line = new
        out.append(line)
    return nl.join(out), marked, dropped


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("backup", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    src = a.game / "SiderAddons"
    M.CID_WIDE, M.CID_LIMIT = True, 4096
    for rel, name in WORLDS.items():
        text = (a.backup / name).read_bytes().decode("utf-8")
        if not re.search(r"^nationals slot=4 ", text, re.M):
            raise SystemExit("%s: no nationals lines" % name)
        new, marked, dropped = rewrite(text)
        if dropped != len(DUPLICATES):
            raise SystemExit("%s: %d of the duplicated leagues found" % (name, dropped))
        (a.out / rel).parent.mkdir(parents=True, exist_ok=True)
        (a.out / rel).write_bytes(new.encode("utf-8"))
        print("%s: %d leagues marked exhibition, %d dropped" % (rel, marked, dropped))
    cids = set()
    for m in re.finditer(r"^league (\d+) cid=(\d+) ", (a.backup / WORLDS["modules/fl26world.txt"])
                         .read_bytes().decode("utf-8"), re.M):
        if int(m.group(1)) in DUPLICATES:
            cids.add(int(m.group(2)))
    ents = M.load(str(a.backup), ENTRY)
    keep, gone = [], []
    for i in range(0, len(ents), M.ENT):
        e = ents[i:i + M.ENT]
        (gone if M.ent_cid(e) in cids else keep).append(e)
    if sorted(int.from_bytes(e[M.E_TEAM:M.E_TEAM + 4], "little") for e in gone) != sorted(DUPLICATES.values()):
        raise SystemExit("cids %s hold other teams than %s" % (sorted(cids), sorted(DUPLICATES.values())))
    db = a.out / DB
    db.mkdir(parents=True, exist_ok=True)
    for n in ("Competition.bin", "CompetitionRegulation.bin"):
        shutil.copy2(src / DB / n, db / n)
    comp, regs = (M.load(str(db), n) for n in ("Competition.bin", "CompetitionRegulation.bin"))
    M.write_tables(str(a.out / "livecpk/_FL26Fusion"), comp, regs, b"".join(keep))
    print("entries %d -> %d" % (len(ents) // M.ENT, len(keep)))


if __name__ == "__main__":
    main()
