"""List the two clubs of every single-match cup, for the draw screen (fl27pairs.txt)."""

import argparse
from pathlib import Path

import pesdb


def pairs(game, world):
    modules = game / "SiderAddons/modules"
    db = game / "SiderAddons/livecpk" / world / "common/etc/pesdb"
    entries = {}
    for row in sorted(pesdb.entry_rows(pesdb.load("CompetitionEntry", db)), key=lambda r: r["slot"]):
        entries.setdefault(row["comp"], []).append(row["team"])
    found = {}
    for line in (modules / "fl26cupmode.txt").read_text().splitlines():
        parts = line.split()
        if not parts or parts[0] != "cup":
            continue
        master, ko, groups, cid = (int(parts[i]) for i in (1, 2, 5, 6))
        clubs = entries.get(cid, [])
        if master == ko and not groups and len(set(clubs)) == 2 and len(clubs) == 2:
            found[master] = clubs
    return found


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("--world", default="_FL26Fusion")
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    found = pairs(args.game, args.world)
    out = args.out or args.game / "SiderAddons/modules/fl27pairs.txt"
    out.write_text("".join(f"{reg} {a} {b}\n" for reg, (a, b) in sorted(found.items())), encoding="ascii")
    print(f"{out}: {len(found)} single-match cup(s)")
