"""Read-only subset of BobZ96's world validator for append-only exports."""
import argparse
from pathlib import Path
import zlib

from formato import REC
from records import cid, index, u32


def require(ok, message):
    if not ok:
        raise ValueError(message)


def audit(base, overlay=None):
    keys, counts = {}, {}
    for root in (base, overlay):
        if root is not None:
            require(root.is_dir(), "Expected a directory of tables")
    if overlay is not None:
        names = {p.name for p in overlay.iterdir() if p.suffix.lower() == ".bin"}
        require(names and names <= {n + ".bin" for n in REC}, "Empty or unsupported overlay")
    for name in ("Coach", "Team", "Player", "Competition", "CompetitionRegulation",
                 "CompetitionEntry", "PlayerAssignment", "Tactics", "TacticsFormation", "Derby"):
        path = base / (name + ".bin")
        old = index(path, name)
        replacement = overlay / path.name if overlay else None
        rows = index(replacement, name) if replacement and replacement.exists() else old
        if rows is not old:
            require(all(rows.get(k) == v for k, v in old.items()), name + ": changed or missing row")
            require([k for k in rows if k in old] == list(old), name + ": changed order")
        keys[name] = set(rows)
        counts[name] = (len(rows), len(rows) - len(old))
        slots, pairs, new_pairs = set(), set(), set()
        for k, row in rows.items():
            def link(target, value):
                require(value in keys[target], name + ": missing " + target)
            if name == "Team":
                link("Coach", u32(row, 0))
            elif name == "CompetitionRegulation":
                link("Competition", cid(row, 8, 2320))
            elif name == "CompetitionEntry":
                comp, team = cid(row, 8, 11), u32(row, 0)
                link("Competition", comp)
                link("Team", team)
                require((comp, row[9]) not in slots, "Duplicate entry position")
                if k not in old:
                    require(row[9] != 0, "Zero entry position")
                slots.add((comp, row[9]))
                if (comp, team) in pairs and ((comp, team) in new_pairs or k not in old):
                    raise ValueError("Duplicate new entrant")
                pairs.add((comp, team))
                if k not in old:
                    new_pairs.add((comp, team))
            elif name == "PlayerAssignment":
                player, team = u32(row, 4), u32(row, 8)
                link("Player", player)
                link("Team", team)
                shirt = (u32(row, 12) & 1023) + 1
                require(k in old or shirt <= 99, "New shirt outside range")
                require((team, shirt) not in slots, "Duplicate shirt")
                require((team, player) not in pairs, "Duplicate assignment")
                slots.add((team, shirt))
                pairs.add((team, player))
            elif name == "Tactics":
                link("Team", u32(row, 4))
            elif name == "TacticsFormation":
                link("Tactics", u32(row, 0))
            elif name == "Derby":
                link("Team", u32(row, 0))
                link("Team", u32(row, 4))
    return counts


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("base", type=Path)
    parser.add_argument("overlay", type=Path, nargs="?")
    args = parser.parse_args()
    try:
        for name, (total, extra) in audit(args.base, args.overlay).items():
            print(f"{name}: {total} (+{extra})")
    except (OSError, ValueError, zlib.error) as error:
        parser.exit(1, str(error) + "\n")
