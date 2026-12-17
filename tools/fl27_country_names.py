"""Names for the countries Select Team shows that the world names nowhere.

    python tools/fl27_country_names.py --world <modules dir or fl26world.txt> [--apply]

A country's row in Select Team reads "+ <confnames name> (n)". A territory added with its leagues
only (Martinique, Abkhazia ...) had no confnames entry and its row read "+ (1)". Each such
country gets the name of its one-team selection league in Oceania / No-FIFA (that league is named
after the country), else the name in TERRITORY when one of its leagues carries the hint. Without
--apply it only reports; with it the world file is backed up next to itself and rewritten.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

OCEANIA, NOFIFA = 6, 7
TERRITORY = {
    100: ("San Martín", "Saint-Martin", "Saint-Martin"),
    160: ("Abjasia", "Abkhazia", "APSNY"),
    175: ("Chipre del Norte", "Northern Cyprus", "KTFF"),
    179: ("Groenlandia", "Greenland", "Coca Cola GM"),
}
LEAGUE = re.compile(r"\s*league\s+\d+\s+(.*)$")


def pairs(s):
    return [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", s)]


def name_countries(lines):
    """the lines with every grouped country named; (lines, report, unnamed)"""
    gi = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    ni = next(i for i, l in enumerate(lines) if l.startswith("confnames "))
    keys = dict(re.findall(r"(\w+)=(\S+)", lines[gi]))
    grp = dict(pairs(keys.get("slots", "")))
    ctry = dict(pairs(keys.get("countries", "")))
    names = [
        (int(c), v.strip())
        for c, v in re.findall(r"(\d+):([^|]+)", lines[ni].split(" ", 1)[1])
    ]
    have = {c for c, _ in names}
    selection, leagues = {}, {}
    for l in lines:
        m = LEAGUE.match(l)
        if not m:
            continue
        rest = m.group(1)
        sm, nm = re.search(r"\bslot=(\d+)", rest), re.search(r"\bname=(.*)$", rest)
        if not sm or not nm:
            continue
        slot, name = int(sm.group(1)), nm.group(1).strip()
        c = ctry.get(slot)
        if c is None:
            continue
        leagues.setdefault(c, []).append(name)
        cl = re.search(r"\bclubs=(\d+)", rest)
        if cl and cl.group(1) == "1" and grp.get(slot) in (OCEANIA, NOFIFA):
            selection.setdefault(c, name)
    report, unnamed = [], []
    for c in sorted({c for s, c in ctry.items() if s in grp}):
        if c in have:
            continue
        t = TERRITORY.get(c)
        if c in selection:
            es = en = selection[c]
        elif t and any(t[2].lower() in n.lower() for n in leagues.get(c, [])):
            es, en = t[0], t[1]
        else:
            unnamed.append((c, leagues.get(c, [])[:2]))
            continue
        names.append((c, "%s/%s" % (es, en)))
        have.add(c)
        report.append("country %d: %s" % (c, es))
    out = list(lines)
    out[ni] = "confnames " + "|".join("%d:%s" % (c, v.replace("|", "/")) for c, v in names)
    return out, report, unnamed


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    p = Path(a.world)
    if p.is_dir():
        p = p / "fl26world.txt"
    raw = p.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf8").splitlines()
    out, report, unnamed = name_countries(lines)
    for r in report:
        print(r)
    for c, lg in unnamed:
        print("country %d has no name: %s" % (c, lg))
    print("%d name(s) added, %d country(ies) still unnamed" % (len(report), len(unnamed)))
    if a.apply and report:
        bak = p.with_name(p.name + ".bak-" + time.strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(p, bak)
        p.write_bytes((nl.join(out) + (nl if raw.endswith(nl.encode()) else "")).encode("utf8"))
        print("written: %s (backup %s)" % (p, bak.name))
    return 1 if unnamed else 0


if __name__ == "__main__":
    sys.exit(main())
