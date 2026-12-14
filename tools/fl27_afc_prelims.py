"""Master League preliminary rounds of the AFC Champions League Two and the AFC Challenge League.

One match a tie, filled on day 218 and played on day 225; the group stage is filled on day 227
with the winners. Cup mode is not touched: it starts at the group stage.

Run after fl27_afc_challenge.py is installed. Reads the game and writes the changed files to OUT,
in the same places under SiderAddons; nothing in the game is touched.

    python tools/fl27_afc_prelims.py GAME OUT
"""
import argparse
import re
import shutil
from pathlib import Path

import mkeuropo
import mkleague as M

STEP = 1024
FILL, DAY, CUP_FILL = 218, 225, 227
DB = "livecpk/_FL26Fusion/common/etc/pesdb"
TABLES = ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin")
WORLDS = ("modules/fl26world.txt", "livecpk/_FL26Fusion/fl26world.txt")
# cup, knockout, preliminary regulation, competition id, code, name, ties (the first place of a
# tie is the one the cup had directly)
ROUNDS = (
    (2285, 2286, 3233, 1190, "FL_AFCPRE2", "Previa AFC Champions 2",
     (("94:1", "121:4"), ("171:1", "94:3"), ("96:1", "456:4"))),
    (2292, 2293, 3234, 1191, "FL_AFCPRE3", "Previa AFC Challenge",
     (("62:2", "110:1"), ("60:1", "110:2"), ("62:1", "60:2"), ("461:1", "1737:1"),
      ("93:2", "457:1"), ("482:1", "459:1"), ("482:2", "459:2"), ("140:2", "460:1"),
      ("462:1", "458:1"))),
)


def world(text):
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(newline)
    added = []
    for cup, ko, reg, _cid, _code, _name, ties in ROUNDS:
        at = [i for i, l in enumerate(lines) if l.startswith("ccup %d " % cup)]
        if len(at) != 1 or " fill=" in lines[at[0]]:
            raise SystemExit("world file: no plain line for cup %d" % cup)
        line = lines[at[0]]
        entry = re.search(r" entry=(\S+)", line).group(1).split(",")
        for k, (holder, _) in enumerate(ties):
            entry[entry.index(holder)] = "%d:0" % (reg + STEP * (k + 1))
        line = line.replace(re.search(r" entry=\S+", line).group(0), " entry=" + ",".join(entry))
        lines[at[0]] = line.replace(" comp=", " fill=%d comp=" % CUP_FILL, 1)
        added.append("lpre %d cup=%d fill=%d days=%d,%d entry=%s single=1" % (
            reg, ko, FILL, DAY, DAY, ",".join(p for tie in ties for p in tie)))
    last = max(i for i, l in enumerate(lines) if l.startswith("lpre "))
    lines[last + 1:last + 1] = added
    return newline.join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    source = args.game / "SiderAddons"
    for rel in [f"{DB}/{n}" for n in TABLES] + list(WORLDS):
        (args.out / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source / rel, args.out / rel)
    M.CID_WIDE, M.CID_LIMIT = True, 4096
    for _cup, _ko, reg, cid, code, name, ties in ROUNDS:
        mkeuropo.prerounds_single(str(args.out / DB), str(args.out / "livecpk/_FL26Fusion"), cid, code, name,
                                  [(reg, len(ties))], region=1, confederation=0)
    for rel in WORLDS:
        path = args.out / rel
        path.write_bytes(world(path.read_bytes().decode("utf-8")).encode("utf-8"))
    print("previas: AFC Champions League Two 3 cruces, AFC Challenge League 9")


if __name__ == "__main__":
    main()
