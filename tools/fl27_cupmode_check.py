"""Check that every cup of fl26cupmode.txt follows the Cup mode pattern, and what its last test logged.

    python tools/fl27_cupmode_check.py --modules "<game>\\SiderAddons\\modules" [--pesdb <pesdb dir>]

A cup is playable in Cup mode (docs/research/fl27-modo-copa.md, "Receta") when it has:
  1. a `cup <groups> <ko> <like groups> <like ko> <n> <cid>` line in fl26cupmode.txt, the template
     one of the game's playable cups and <cid> given (without it the draw screen never opens);
  2. a `<cid> <confederation> <slots>` line in fl26cupconf.txt (the Select Team filter and the
     only leagues its pots take clubs from);
  3. dates for every group (`dates <groups + 1024 k> like=<like groups>`, tools/fl27_cup_dates.py)
     and for the stage and knockout, by a `ccup <groups> ko=<ko>` line or `dates` lines.
From the logs of the last game start (after the last "--- restart" line of fl26cupmode.log): what
the module installed, which pots each draw took, how fl26swiss dated each regulation and, with
fl26cupdiag, whether the day loop found the user's matches. With --pesdb the drawn clubs are
checked against the filter's leagues.
Exit 1 when a cup misses something of 1..3.
"""

import argparse
import re
import struct
import sys
from pathlib import Path

PLAYABLE = {
    (3, 4): 2,
    (5, 6): 3,
    (9, 10): 5,
    (15, 16): 8,
    (34, 35): 27,
    (41, 42): 33,
    (104, 43): 34,
    (44, 45): 35,
    (46, 46): 36,
    (47, 48): 37,
}
MAX_GROUPS = 16
MAX_CUPS = 1200


def read(p):
    return (
        p.read_text(encoding="utf8", errors="replace").splitlines()
        if p.exists()
        else []
    )


def parse_cups(lines):
    cups = []
    for l in lines:
        m = re.match(r"\s*cup\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)(?:\s+(\d+))?", l)
        if m:
            g = [int(x) if x else None for x in m.groups()]
            cups.append(
                dict(master=g[0], ko=g[1], like_m=g[2], like_ko=g[3], n=g[4], cid=g[5])
            )
    return cups


def parse_conf(lines):
    out = {}
    for l in lines:
        m = re.match(r"\s*(\d+)\s+(\d+)\s+([\d,]+)", l)
        if m:
            out[int(m.group(1))] = (
                int(m.group(2)),
                [int(x) for x in m.group(3).split(",") if x],
            )
    return out


def world_facts(lines):
    dates, ccup, leagues = {}, {}, {}
    for l in lines:
        m = re.match(r"dates\s+(\d+)\s+like=(\d+)", l)
        if m:
            dates[int(m.group(1))] = int(m.group(2))
        m = re.match(r"ccup\s+(\d+)\s+ko=(\d+)", l)
        if m:
            ccup[int(m.group(1))] = int(m.group(2))
        if l.startswith("league "):
            cid, slot = re.search(r"cid=(\d+)", l), re.search(r"slot=(\d+)", l)
            if cid and slot:
                leagues[int(cid.group(1))] = (
                    int(slot.group(1)),
                    l.split("name=", 1)[-1].strip(),
                )
    return dates, ccup, leagues


def static_checks(cups, conf, dates, ccup):
    problems = []
    if len(cups) > MAX_CUPS:
        problems.append("%d cup lines: the module takes %d" % (len(cups), MAX_CUPS))
    for c in cups:
        tag = "cup %d" % c["master"]
        if (c["like_m"], c["like_ko"]) not in PLAYABLE:
            problems.append(
                "%s: template %d/%d is not a playable cup of the game"
                % (tag, c["like_m"], c["like_ko"])
            )
        if not 0 <= c["n"] <= MAX_GROUPS:
            problems.append("%s: %d groups (1..%d)" % (tag, c["n"], MAX_GROUPS))
        if c["cid"] is None:
            problems.append(
                "%s: no cid on its line, the draw screen will not open" % tag
            )
        elif (
            c["cid"] not in conf
            and (c["like_m"], c["like_ko"])
            not in ((34, 35), (41, 42), (44, 45), (104, 43))
            and c["cid"] != 56
        ):
            problems.append(
                "%s: cid %d has no fl26cupconf.txt line (filter and pots)"
                % (tag, c["cid"])
            )
        for k in range(1, c["n"] + 1):
            g = c["master"] + 1024 * k
            if dates.get(g) != c["like_m"]:
                problems.append(
                    "%s: group %d has no `dates %d like=%d` (tools/fl27_cup_dates.py)"
                    % (tag, g, g, c["like_m"])
                )
        covered = ccup.get(c["master"]) == c["ko"] or (
            c["n"] == 0 and c["master"] <= 177 and c["ko"] <= 177
        )
        for reg, like in ((c["master"], c["like_m"]), (c["ko"], c["like_ko"])):
            if not covered and dates.get(reg) != like:
                problems.append(
                    "%s: regulation %d is dated by no ccup or dates line" % (tag, reg)
                )
    return problems


def last_run(lines):
    at = max(
        (i for i, l in enumerate(lines) if l.startswith("--- restart")), default=-1
    )
    return lines[at + 1 :]


def drawn_clubs(run, master):
    groups = {}
    for l in run:
        m = re.match(
            r"draw: cup %d group (\d+)(?: \((?:the game.s draw|drawn by the game)\))?:\s*(.*)$"
            % master,
            l,
        )
        if m:
            groups[int(m.group(1))] = [int(x) for x in m.group(2).split()]
    return groups


def club_comps(pesdb, clubs):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import mkleague as M

    e = M.load(str(pesdb), "CompetitionEntry.bin")
    want, out = set(clubs), {}
    for o in range(0, len(e) - 11, 12):
        t = struct.unpack_from("<I", e, o)[0]
        if t in want:
            out.setdefault(t, set()).add(M.ent_cid(e, o))
    return out


def report_logs(mod, cups, conf, leagues, pesdb):
    run = last_run(read(mod / "fl26cupmode.log"))
    if not run:
        print("logs: fl26cupmode.log has no run yet")
        return
    for l in run:
        if (
            l.startswith(("installed:", "draw: installed", "draw: ", "pots: "))
            and " group " not in l
            and "picked" not in l
            and "holds" not in l
            and "no row" not in l
        ):
            print("  log: " + l)
    sider = read(mod.parent / "sider.log")
    diag = read(mod / "fl26cupdiag.log")
    for c in cups:
        groups = drawn_clubs(run, c["master"])
        regs = {c["master"], c["ko"]} | {
            c["master"] + 1024 * k for k in range(1, c["n"] + 1)
        }
        dated = sorted(
            {
                int(x)
                for l in sider
                for x in re.findall(r"reg (\d+)(?: --)? dated as", l)
                if int(x) in regs
            }
        )
        print(
            "cup %d: %d group(s) drawn in the last run; regulations dated by fl26swiss: %s"
            % (
                c["master"],
                len(groups),
                " ".join(map(str, dated)) or "none (the game not started yet?)",
            )
        )
        days = [l for l in diag if "days on" in l]
        if days:
            print("  " + days[-1][:300])
        rebuilt = [
            l for l in diag if re.search(r"schedule: reg %d " % (c["master"] + 1024), l)
        ]
        if len(rebuilt) > 1:
            print(
                "  WARNING: group %d scheduled %d times: the day loop did not stop (dates?)"
                % (c["master"] + 1024, len(rebuilt))
            )
        if pesdb and groups and c["cid"] in conf:
            slots = set(conf[c["cid"]][1])
            clubs = [t for g in sorted(groups) for t in groups[g]]
            comps = club_comps(pesdb, clubs)
            bad, native = [], {}
            for t in clubs:
                cs = comps.get(t, set()) - {c["cid"]}
                ours = [leagues[x] for x in cs if x in leagues]
                if ours and not any(s in slots for s, _ in ours):
                    bad.append("%d (%s)" % (t, ", ".join(n for _, n in ours)))
                elif not ours:
                    for x in cs or {0}:
                        native[x] = native.get(x, 0) + 1
            print(
                "  drawn clubs outside the filter's leagues: %d of %d%s"
                % (len(bad), len(clubs), (": " + "; ".join(bad)) if bad else "")
            )
            if native:
                print(
                    "  in leagues of the game (not in fl26world.txt; their slot is checked by hand), clubs per cid: "
                    + " ".join("%d:%d" % kv for kv in sorted(native.items()))
                )


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--modules", required=True)
    ap.add_argument(
        "--pesdb", help="the world's pesdb folder, to check the drawn clubs' leagues"
    )
    a = ap.parse_args()
    mod = Path(a.modules)
    cups = parse_cups(read(mod / "fl26cupmode.txt"))
    conf = parse_conf(read(mod / "fl26cupconf.txt"))
    dates, ccup, leagues = world_facts(read(mod / "fl26world.txt"))
    print(
        "%d cup(s) in fl26cupmode.txt, %d filter line(s) in fl26cupconf.txt"
        % (len(cups), len(conf))
    )
    problems = static_checks(cups, conf, dates, ccup)
    for p in problems:
        print("MISSING: " + p)
    if not problems:
        print("pattern: every cup has its cid, filter and dates")
    report_logs(mod, cups, conf, leagues, Path(a.pesdb) if a.pesdb else None)
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
