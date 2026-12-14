"""AFC Challenge League at its real size: 5 groups of 4 and 8 clubs in the knockout.

Reads the installed game and writes the changed files to OUT, in the same places under
SiderAddons; nothing in the game is touched.

    python tools/fl27_afc_challenge.py GAME OUT
"""
import argparse
import re
import shutil
from pathlib import Path

import mkleague as M

STEP, R_GROUPS = 1024, 0x10
CID, GROUPS_REG, KO_REG = 1810, 2292, 2293
DB = "livecpk/_FL26Fusion/common/etc/pesdb"
TABLES = ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin")
WORLDS = ("modules/fl26world.txt", "livecpk/_FL26Fusion/fl26world.txt")
CUPMODE = "modules/fl26cupmode.txt"

# pot order: fl26swiss deals the twelve western places to A-C and the eight eastern ones to D-E
WEST = "138:1 62:2 121:3 62:1 138:2 60:1 171:2 93:1 94:2 461:1 121:2 93:2".split()
EAST = "96:2 456:2 482:1 140:2 140:1 462:1 456:3 482:2".split()
def rid(row):
    return int.from_bytes(row[M.R_ID:M.R_ID + 2], "little")


def resize(out, listed):
    comp, regs, ents = (M.load(str(out / DB), n) for n in TABLES)
    rows = [bytearray(regs[i:i + M.REG]) for i in range(0, len(regs), M.REG)]
    gone = {GROUPS_REG + g * STEP for g in (6, 7, 8)}
    rows = [r for r in rows if rid(r) not in gone]
    for r in rows:
        if rid(r) == GROUPS_REG:
            r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3f) | 20
            r[R_GROUPS] = (r[R_GROUPS] & ~0x1f) | 5
        elif rid(r) == KO_REG:
            r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3f) | 8
    entries = [bytearray(ents[i:i + M.ENT]) for i in range(0, len(ents), M.ENT)]
    old = [e for e in entries if M.ent_cid(e) == CID]
    entries = [e for e in entries if M.ent_cid(e) != CID]
    clubs = []
    for place in WEST + EAST:
        reg, pos = map(int, place.split(":"))
        lst = listed[reg]
        clubs.append(next(t for t in lst[pos - 1:] + lst if t not in clubs))
    for i, (e, club) in enumerate(zip(old, clubs)):
        e[M.E_TEAM:M.E_TEAM + 4] = club.to_bytes(4, "little")
        e[M.E_ORDER] = i + 1
    if len(old) < 20:
        raise SystemExit("competition %d holds %d entries, 20 needed" % (CID, len(old)))
    M.write_tables(str(out / "livecpk/_FL26Fusion"), comp, b"".join(rows), b"".join(entries + old[:20]))


def world(text):
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(newline)
    at = [i for i, l in enumerate(lines) if l.startswith("ccup %d " % GROUPS_REG)]
    if len(at) != 1 or " groups=8 " not in lines[at[0]]:
        raise SystemExit("world file: no eight-group line for cup %d" % GROUPS_REG)
    line = re.sub(r" alt=\S+", "", lines[at[0]].replace(" groups=8 ", " groups=5 "))
    lines[at[0]] = re.sub(r" entry=\S+", " entry=" + ",".join(WEST + EAST), line)
    return newline.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    source = args.game / "SiderAddons"
    for rel in [f"{DB}/{n}" for n in TABLES] + list(WORLDS) + [CUPMODE]:
        (args.out / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / rel, args.out / rel)
    comp, regs, ents = (M.load(str(args.out / DB), n) for n in TABLES)
    cid_of = {rid(regs[i:i + M.REG]): M.reg_cid(regs[i:i + M.REG]) for i in range(0, len(regs), M.REG)}
    by_cid = {}
    for i in range(0, len(ents), M.ENT):
        e = ents[i:i + M.ENT]
        by_cid.setdefault(M.ent_cid(e), []).append(
            (e[M.E_ORDER], int.from_bytes(e[M.E_TEAM:M.E_TEAM + 4], "little")))
    wanted = {int(p.split(":")[0]) for p in WEST + EAST}
    listed = {r: [t for _, t in sorted(by_cid.get(cid_of.get(r), []))] for r in wanted}
    empty = sorted(r for r, l in listed.items() if len(l) < 4)
    if empty:
        raise SystemExit("leagues without four clubs: %s" % empty)
    resize(args.out, listed)
    for rel in WORLDS:
        path = args.out / rel
        path.write_bytes(world(path.read_bytes().decode("utf-8")).encode("utf-8"))
    path = args.out / CUPMODE
    text = path.read_bytes().decode("utf-8")
    old = "cup 2292 2293 9 10 8 1810"
    if text.count(old) != 1:
        raise SystemExit("%s: no line %r" % (CUPMODE, old))
    path.write_bytes(text.replace(old, "cup 2292 2293 9 10 5 1810").encode("utf-8"))
    print("AFC Challenge League: 20 clubs in 5 groups, knockout of 8")


if __name__ == "__main__":
    main()
