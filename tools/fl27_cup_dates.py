"""`dates` lines for the cups of fl26cupmode.txt, so their matches reach the calendar.

    python tools/fl27_cup_dates.py --modules <SiderAddons\\modules> [--apply]

The game dates a regulation by its id (0x14157f810): the shipped ids 1..175 and, for the groups
of a group stage, 1024 * k + id up to the seventh group; 0x141583980 gives a group (0x409) the
dates of its group stage (9). An added cup (2287, its groups 2287 + 1024 * k, its knockout 2288)
gets none: its matches are built but no day lists them, the day loop never finds the user's
match and runs on for years. fl26swiss dates a `ccup` line's group stage and knockout (a cal=1
cup as 9 and 10), but not its groups: ccup_of() takes a group for its cup only when
(id & 0x3ff) == the cup's regulation, never true for a regulation of 1024 and up. A `dates <reg>
like=<shipped>` line dates its regulation as the shipped one (like 2..175), so each cup line
`cup <groups> <ko> <like groups> <like ko> <n>` gives
    dates <groups> + 1024 * k like=<like groups> (k = 1..n),
the stage and the knockout too when no `ccup <groups>` line dates them, and the template's own
groups past the seventh (8201, the Libertadores' eighth: 84 of its 96 group matches were dated).
A knockout-only cup (0 groups) is left alone, its own lines too: it keeps the dates the League
Builder gave it (`dates <reg> like=23`, a national cup dated as the FA Cup), the same in the
Master League and in Cup mode. Writing like=46 (the template's) over them moved 470 national
cups of the Master League to the African Cup of Nations' days.
Without --apply it only reports; with it fl26world.txt is backed up next to itself and rewritten.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

NATIVE_GROUPS = 7


def wanted(cup_lines, world_lines=()):
    ccup = {}
    for l in world_lines:
        m = re.match(r"ccup\s+(\d+)\s+ko=(\d+)", l)
        if m:
            ccup[int(m.group(1))] = int(m.group(2))
    out = {}
    for l in cup_lines:
        m = re.match(r"\s*cup\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)", l)
        if not m:
            continue
        master, ko, like_m, like_ko, n = map(int, m.groups())
        if not (2 <= like_m <= 175 and 2 <= like_ko <= 175) or n == 0:
            continue
        if ccup.get(master) != ko:
            out[master] = like_m
            out[ko] = like_ko
        for k in range(1, n + 1):
            out[master + 1024 * k] = like_m
        for k in range(NATIVE_GROUPS + 1, n + 1):
            out[like_m + 1024 * k] = like_m
    return out


def add_dates(lines, want, ours=()):
    """the lines with a `dates` line for each wanted regulation, and none left of ours that is
    not wanted; (lines, added, removed)"""
    out, removed, have, last = [], [], set(), None
    for l in lines:
        m = re.match(r"dates\s+(\d+)\s+like=\d+\s*$", l)
        if m and int(m.group(1)) in ours and int(m.group(1)) not in want:
            removed.append(l)
            continue
        if re.match(r"dates\s+\d+\b", l):
            have.add(int(l.split()[1]))
            last = len(out)
        out.append(l)
    added = [
        "dates %d like=%d" % (r, k) for r, k in sorted(want.items()) if r not in have
    ]
    at = last + 1 if last is not None else len(out)
    out[at:at] = added
    return out, added, removed


def cup_regs(cup_lines):
    """every regulation of the cups of fl26cupmode.txt: stage, knockout, groups"""
    regs = set()
    for l in cup_lines:
        m = re.match(r"\s*cup\s+(\d+)\s+(\d+)\s+\d+\s+\d+\s+(\d+)", l)
        if m:
            master, ko, n = map(int, m.groups())
            if n == 0:
                continue
            regs.update([master, ko] + [master + 1024 * k for k in range(1, n + 1)])
    return regs


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--modules", required=True)
    ap.add_argument(
        "--world", help="fl26world.txt to change (default: the modules folder's)"
    )
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    mod = Path(a.modules)
    cups = (mod / "fl26cupmode.txt").read_text(encoding="utf8").splitlines()
    wf = Path(a.world) if a.world else mod / "fl26world.txt"
    raw = wf.read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf8").splitlines()
    out, added, removed = add_dates(lines, wanted(cups, lines), cup_regs(cups))
    for l in added:
        print("+ " + l)
    for l in removed:
        print("- " + l)
    print("%d dates line(s) added, %d removed in %s" % (len(added), len(removed), wf))
    if a.apply and (added or removed):
        bak = wf.with_name(wf.name + ".bak-" + time.strftime("%Y%m%d-%H%M%S"))
        shutil.copy2(wf, bak)
        wf.write_bytes(
            (nl.join(out) + (nl if raw.endswith(nl.encode()) else "")).encode("utf8")
        )
        print("written (backup %s)" % bak.name)
    return 0


if __name__ == "__main__":
    sys.exit(main())
