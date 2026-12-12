# -*- coding: utf-8 -*-
"""Register the new leagues' slots in the Select Team map (confgroups).

    python tools/fl27_selectteam_slots.py <game dir> <stage dir>

Select Team places a league by its slot: the world's `confgroups` line maps
each slot to a confederation group (`slots=`) and to a country
(`countries=`). Tiers 8-11 of England were added as leagues with new slots
(3014-3098) but without those two entries, so the menu dropped them: they
belonged to no country row.

For every league whose country is C and whose slot is missing, the script
takes the group and country of a sibling league of the same C that is
already mapped, and appends `slot:group` / `slot:C`. Idempotent.
"""

import re
import sys
from pathlib import Path

WORLD = "SiderAddons/modules/fl26world.txt"
FUSION = "SiderAddons/livecpk/_FL26Fusion/fl26world.txt"


def patch(text):
    lines = text.splitlines()
    i = next(k for k, l in enumerate(lines) if l.startswith("confgroups "))
    line = lines[i]
    slots = {
        int(a): int(b)
        for a, b in re.findall(
            r"(\d+):(\d+)", re.search(r" slots=(\S*)", line).group(1)
        )
    }
    countries = {
        int(a): int(b)
        for a, b in re.findall(
            r"(\d+):(\d+)", re.search(r" countries=(\S*)", line).group(1)
        )
    }
    leagues = []
    for l in lines:
        m = re.match(r"league (\d+) .*country=(\d+) .*slot=(\d+)", l)
        if m:
            leagues.append((int(m.group(1)), int(m.group(2)), int(m.group(3))))
    by_country = {}
    for _r, c, s in leagues:
        if s in slots and s in countries:
            by_country.setdefault(c, (slots[s], countries[s]))
    add_slots, add_countries, skipped = [], [], 0
    for _r, c, s in sorted(leagues, key=lambda x: x[2]):
        if s in slots and s in countries:
            continue
        if c == 0 or c not in by_country:
            skipped += 1
            continue
        group, country = by_country[c]
        if country != c:
            raise ValueError("country %d maps to %d on a sibling" % (c, country))
        if s not in slots:
            add_slots.append("%d:%d" % (s, group))
        if s not in countries:
            add_countries.append("%d:%d" % (s, c))
    if not add_slots and not add_countries:
        return text, 0, skipped
    line = line.replace(
        re.search(r" slots=(\S*)", line).group(0),
        " slots="
        + re.search(r" slots=(\S*)", line).group(1)
        + ("," + ",".join(add_slots) if add_slots else ""),
        1,
    )
    line = line.replace(
        re.search(r" countries=(\S*)", line).group(0),
        " countries="
        + re.search(r" countries=(\S*)", line).group(1)
        + ("," + ",".join(add_countries) if add_countries else ""),
        1,
    )
    lines[i] = line
    sep = "\r\n" if "\r\n" in text else "\n"
    return (
        sep.join(lines) + (sep if text.endswith(("\n", "\r")) else ""),
        len(add_slots),
        skipped,
    )


def main(argv):
    game, out = Path(argv[1]), Path(argv[2])
    for name, rel in (("modules", WORLD), ("fusion", FUSION)):
        src = game / rel
        raw = src.read_bytes()
        text = raw.decode("utf-8")
        new, n, skipped = patch(text)
        print(name, "slots added:", n, "skipped:", skipped)
        folder = out / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "fl26world.txt").write_bytes(new.encode("utf-8"))
        check = new.splitlines()
        line = next(l for l in check if l.startswith("confgroups "))
        slots = {
            int(a)
            for a, _b in re.findall(
                r"(\d+):(\d+)", re.search(r" slots=(\S*)", line).group(1)
            )
        }
        countries = {
            int(a)
            for a, _b in re.findall(
                r"(\d+):(\d+)", re.search(r" countries=(\S*)", line).group(1)
            )
        }
        for l in check:
            m = re.match(r"league (\d+) .*slot=(\d+)", l)
            if m and int(m.group(1)) >= 36000:
                s = int(m.group(2))
                if s not in slots or s not in countries:
                    raise ValueError("slot %d still missing" % s)
        print(name, "slots added:", n, "skipped:", skipped)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
