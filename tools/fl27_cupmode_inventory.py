"""Which cups of the Cup mode menu are playable, and what each one needs (docs/research/fl27-modo-copa.md).

    python tools/fl27_cupmode_inventory.py --modules "<game>\\SiderAddons\\modules" --pesdb <pesdb dir> [--csv out.csv]

Every `cup <cid> <reg> name=...` line of fl26cups.txt (the menu) gets a status:
  playable       one of the game's 10 Cup mode cups, or a cup of fl26cupmode.txt
  groups         a cup with a group stage and a knockout (a `ccup` line with groups, or regulations
                 G and G + 1024 k): the recipe applies as it is (fl26cupmode.txt `cup` line)
  knockout       a knockout only (a national cup, a `ccup` without groups): needs a knockout-only
                 form of the `cup` line (template 46, the African Cup of Nations), not built yet
  league         a league-type regulation only: not a cup for this mode
and, for groups/knockout, whether fl26cupconf.txt has its filter line yet.
"""

import argparse
import csv
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mkleague as M  # noqa: E402

NATIVE_PLAYABLE = {2, 3, 5, 8, 27, 33, 34, 35, 36, 37}


def read(p):
    return p.read_text(encoding="utf8", errors="replace").splitlines() if p.exists() else []


def menu(lines):
    out = []
    for l in lines:
        m = re.match(r"\s*cup\s+(\d+)\s+(\d+)\s*(?:name=(.*))?$", l)
        if m:
            out.append((int(m.group(1)), int(m.group(2)), (m.group(3) or "").strip()))
    return out


def regs_by_cid(pesdb):
    raw = M.load(str(pesdb), "CompetitionRegulation.bin")
    out = {}
    for o in range(0, len(raw) - M.REG + 1, M.REG):
        rid = int.from_bytes(raw[o + M.R_ID:o + M.R_ID + 2], "little")
        out.setdefault(M.reg_cid(raw, o), []).append((rid, raw[o + M.R_TYPE]))
    return out


def classify(cid, regs, ccups, ours):
    if cid in NATIVE_PLAYABLE or cid in ours:
        return "playable", ""
    ids = {r for r, _ in regs}
    for master, (ko, groups) in ccups.items():
        if master in ids or ko in ids:
            return ("groups" if groups else "knockout"), "ccup %d ko=%d groups=%d" % (master, ko, groups)
    grouped = sorted(r for r in ids if r + 1024 in ids)
    if grouped:
        g = grouped[0]
        n = sum(1 for k in range(1, 17) if g + 1024 * k in ids)
        return "groups", "regs %d + %d group(s)" % (g, n)
    if not regs:
        return "unknown", "no regulation"
    types = sorted({t for _, t in regs})
    return ("knockout" if len(regs) <= 4 else "league"), "regs %s types %s" % (
        ",".join(str(r) for r, _ in sorted(regs)[:4]), ",".join(map(str, types)))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--modules", required=True)
    ap.add_argument("--pesdb", required=True)
    ap.add_argument("--csv")
    a = ap.parse_args()
    mod = Path(a.modules)
    ccups = {}
    for l in read(mod / "fl26world.txt"):
        m = re.match(r"ccup\s+(\d+)\s+ko=(\d+)\s+groups=(\d+)", l)
        if m:
            ccups[int(m.group(1))] = (int(m.group(2)), int(m.group(3)))
    ours = {int(m.group(1)) for l in read(mod / "fl26cupmode.txt")
            for m in [re.match(r"\s*cup\s+\d+\s+\d+\s+\d+\s+\d+\s+\d+\s+(\d+)", l)] if m}
    conf = {int(l.split()[0]) for l in read(mod / "fl26cupconf.txt") if re.match(r"\s*\d+\s+\d+", l)}
    regs = regs_by_cid(Path(a.pesdb))
    rows, count = [], {}
    for cid, reg, name in menu(read(mod / "fl26cups.txt")):
        status, why = classify(cid, regs.get(cid, []), ccups, ours)
        count[status] = count.get(status, 0) + 1
        rows.append(dict(cid=cid, reg=reg, name=name, status=status, shape=why,
                         filter="yes" if cid in conf else "no"))
    print("%d cup(s) in the menu: %s" % (len(rows), ", ".join("%s %d" % kv for kv in sorted(count.items()))))
    for r in rows:
        if r["status"] == "groups":
            print("  groups  cid %(cid)-5s %(name)s -- %(shape)s, filter %(filter)s" % r)
    if a.csv:
        with open(a.csv, "w", newline="", encoding="utf8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
        print("written " + a.csv)
    return 0


if __name__ == "__main__":
    sys.exit(main())
