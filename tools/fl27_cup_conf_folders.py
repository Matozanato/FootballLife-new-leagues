"""Cup mode's national cups by confederation, then country: Nacional|<country>|... becomes
Nacional|<confederation>|<country>|... in fl26cupfolders.txt.

    python tools/fl27_cup_conf_folders.py GAME OUT

A country's confederation is the one most of its numbered divisions name in the world file (a
`league` line's conf=, as the competition row's bits: 2 UEFA, 3 AFC, 4 CONMEBOL, 5 CAF,
6 CONCACAF, 7 OFC), the country found by its Spanish name in the confnames line. A line already
by confederation is left as it is, so the script can run again. Needs fl26cup.dll with folders
of any depth (fl26cupfolders.h). Writes OUT/modules/fl26cupfolders.txt; the game is not touched.
"""
import argparse
import collections
import re
from pathlib import Path

WORLD, FOLDERS = "modules/fl26world.txt", "modules/fl26cupfolders.txt"
CONF = {2: "UEFA", 3: "AFC", 4: "CONMEBOL", 5: "CAF", 6: "CONCACAF", 7: "OFC"}


def confederations(world):
    ids = {}
    line = re.search(r"^confnames (.*)$", world, re.M)
    if not line:
        raise SystemExit("world file: no confnames line")
    for part in line.group(1).split("|"):
        m = re.match(r"(\d+):([^/]*)/", part)
        if m:
            ids.setdefault(m.group(2).strip(), int(m.group(1)))
    votes = collections.defaultdict(collections.Counter)
    for m in re.finditer(r"^league \d+ cid=\d+ region=\d+ country=(\d+) conf=(\d+) .*? tier=([1-9])", world, re.M):
        votes[int(m.group(1))][int(m.group(2))] += 1
    return {name: CONF.get(votes[i].most_common(1)[0][0]) if votes[i] else None for name, i in ids.items()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("out", type=Path)
    a = p.parse_args()
    src = a.game / "SiderAddons"
    conf = confederations((src / WORLD).read_bytes().decode("utf-8", "replace"))
    text = (src / FOLDERS).read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    out, moved, kept, missing = [], 0, 0, set()
    for line in text.split(nl):
        f = line.split("|")
        if line.startswith("folder Nacional|") and len(f) == 7:
            c = conf.get(f[1])
            if not c:
                missing.add(f[1])
            else:
                line = "|".join([f[0], c] + f[1:])
                moved += 1
        elif line.startswith("folder Nacional|"):
            kept += 1
        out.append(line)
    if missing:
        raise SystemExit("no confederation for %s" % sorted(missing))
    path = a.out / FOLDERS
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(nl.join(out).encode("utf-8"))
    print("%d national cups by confederation, %d already were" % (moved, kept))


if __name__ == "__main__":
    main()
