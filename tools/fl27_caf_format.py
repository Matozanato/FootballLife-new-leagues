"""CAF Champions League and Confederation Cup in the 2026-27 format: two preliminary rounds, then
16 clubs in 4 groups of 4 and an 8-club knockout (quarter-finals, semi-finals, final).

The preliminary round the world already plays (32 clubs, one match) becomes the first round. A
second round of 16 ties is added: each winner of the first round plays one of the 16 clubs that
went straight to the group stage until now, and the group stage takes the 16 winners. The old
CONCACAF pre-round 2280 (cup 2289, not in the world: its clubs already play the Central American
and Caribbean Cups) is dropped.

Reads the installed game and writes the changed files to OUT, in the same places under
SiderAddons; nothing in the game is touched.

    python tools/fl27_caf_format.py GAME OUT
"""
import argparse
import re
import shutil
from pathlib import Path

import mkeuropo
import mkleague as M

STEP, R_GROUPS = 1024, 0x10
GROUPS, CLUBS, KO_CLUBS = 4, 16, 8
FILL2, DAY2, CUP_FILL = 233, 236, 238
DB = "livecpk/_FL26Fusion/common/etc/pesdb"
TABLES = ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin")
WORLDS = ("modules/fl26world.txt", "livecpk/_FL26Fusion/fl26world.txt")
CUPMODE = "modules/fl26cupmode.txt"
DEAD_PRE = 2280
# groups master, knockout, cid, first pre-round, second pre-round, its competition, code, name
CUPS = (
    (2281, 2282, 1804, 2278, 3235, 1192, "FL_CAFPRE2CL", "Previa 2 CAF Champions"),
    (2283, 2284, 1805, 2279, 3236, 1193, "FL_CAFPRE2CC", "Previa 2 CAF Confed."),
)


def rid(row):
    return int.from_bytes(row[M.R_ID:M.R_ID + 2], "little")


def resize(out):
    comp, regs, ents = (M.load(str(out / DB), n) for n in TABLES)
    rows = [bytearray(regs[i:i + M.REG]) for i in range(0, len(regs), M.REG)]
    gone = {g + STEP * (k + 1) for g, *_ in CUPS for k in range(GROUPS, 8)}
    if len(gone & {rid(r) for r in rows}) != len(gone):
        raise SystemExit("the CAF cups do not have eight groups")
    rows = [r for r in rows if rid(r) not in gone]
    for groups, ko, *_ in CUPS:
        for r in rows:
            if rid(r) == groups:
                r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3f) | CLUBS
                r[R_GROUPS] = (r[R_GROUPS] & ~0x1f) | GROUPS
            elif rid(r) == ko:
                r[M.R_TEAMS] = (r[M.R_TEAMS] & ~0x3f) | KO_CLUBS
    M.write_tables(str(out / "livecpk/_FL26Fusion"), comp, b"".join(rows), ents)


def split(line, key):
    m = re.search(r" %s=(\S*)" % key, line)
    return m.group(1).split(",") if m and m.group(1) else []


def world(text):
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(newline)
    dead = [i for i, l in enumerate(lines) if l.startswith("lpre %d cup=2289 " % DEAD_PRE)]
    if len(dead) != 1:
        raise SystemExit("world file: no pre-round %d for cup 2289" % DEAD_PRE)
    del lines[dead[0]]
    added = []
    for groups, ko, _cid, first, second, *_ in CUPS:
        at = [i for i, l in enumerate(lines) if l.startswith("ccup %d " % groups)]
        if len(at) != 1 or " groups=8 " not in lines[at[0]] or " fill=" in lines[at[0]]:
            raise SystemExit("world file: no plain eight-group line for cup %d" % groups)
        line = lines[at[0]]
        entry = split(line, "entry")
        direct = [e for e in entry if int(e.split(":")[0]) % STEP != first % STEP or e.split(":")[1] != "0"]
        winners = ["%d:0" % (first + STEP * (k + 1)) for k in range(CLUBS)]
        if len(entry) != 32 or len(direct) != CLUBS or [e for e in entry if e not in direct] != winners:
            raise SystemExit("cup %d: 16 direct places and 16 winners of pre-round %d expected" % (groups, first))
        alts = []
        for alt in split(line, "alt"):
            index, league, rank = map(int, alt.split(":"))
            alts.append("%d:%d:%d" % (2 * direct.index(entry[index]) + 2, league, rank))
        ties = []
        for k in range(CLUBS):
            ties += [winners[k], direct[k]]
        line = re.sub(r" alt=\S*", "", line.replace(" groups=8 ", " groups=%d " % GROUPS))
        line = line.replace(" entry=" + ",".join(entry),
                            " entry=" + ",".join("%d:0" % (second + STEP * (k + 1)) for k in range(CLUBS)))
        lines[at[0]] = line.replace(" comp=", " fill=%d comp=" % CUP_FILL, 1)
        added.append("lpre %d cup=%d fill=%d days=%d,%d entry=%s single=1%s" % (
            second, ko, FILL2, DAY2, DAY2, ",".join(ties), " alt=" + ",".join(alts) if alts else ""))
    last = max(i for i, l in enumerate(lines) if l.startswith("lpre "))
    lines[last + 1:last + 1] = added
    return newline.join(lines)


def cupmode(text):
    for groups, ko, cid, *_ in CUPS:
        old = "cup %d %d 9 10 8 %d" % (groups, ko, cid)
        if text.count(old) != 1:
            raise SystemExit("%s: no line %r" % (CUPMODE, old))
        text = text.replace(old, "cup %d %d 9 10 %d %d" % (groups, ko, GROUPS, cid))
    return text


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    source = args.game / "SiderAddons"
    for rel in [f"{DB}/{n}" for n in TABLES] + list(WORLDS) + [CUPMODE]:
        (args.out / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / rel, args.out / rel)
    M.CID_WIDE, M.CID_LIMIT = True, 4096
    for rel in WORLDS:
        path = args.out / rel
        path.write_bytes(world(path.read_bytes().decode("utf-8")).encode("utf-8"))
    resize(args.out)
    for *_, second, cid, code, name in CUPS:
        mkeuropo.prerounds_single(str(args.out / DB), str(args.out / "livecpk/_FL26Fusion"), cid, code, name,
                                  [(second, CLUBS)], region=1, confederation=5)
    path = args.out / CUPMODE
    path.write_bytes(cupmode(path.read_bytes().decode("utf-8")).encode("utf-8"))
    print("CAF: Champions League and Confederation Cup with two pre-rounds, 4 groups of 4, knockout of 8")


if __name__ == "__main__":
    main()
