# -*- coding: utf-8 -*-
"""Validate the Cup-mode classification of an installation or a stage dir.

    python tools/fl27_cup_classify.py <game dir | modules dir>

The folder parser (load_folders in tools/native/fl26cupfolders.h) loads
fl26cupfolders.txt against the catalog that fl26cup.lua builds from
fl26cups.txt (lines `cup <cid> <reg> name=...`, cid <= 4095 or the whole
catalog is rejected). It fails - and the cup menu loses ALL its folders -
if a folder cid is duplicated, if the folder count differs from the
catalog count, or if a folder reg differs from the catalog reg for its
cid. A classified cup therefore needs all of: its ccup/tcup line in
fl26world.txt, its cup line in fl26cupmode.txt, its conf line in
fl26cupconf.txt (or nations), its catalog row in fl26cups.txt
(cid <= 4095!) and its folder line
`folder <path>|<master cid>|<master reg>|<Name>` in fl26cupfolders.txt.

Fatal: catalog row with cid > 4095; duplicate folder cid; folder set or
reg differing from the catalog. Warnings: cupmode cups without a conf
line, catalog cids without a cupmode line. Exit 1 on fatal errors.
"""
import sys
from pathlib import Path


def main(argv):
    arg = Path(argv[1])
    mods = arg if (arg / "fl26cups.txt").exists() else arg / "SiderAddons/modules"
    catalog = {}
    errors = []
    for n, line in enumerate((mods / "fl26cups.txt").read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
        w = line.split()
        if len(w) >= 3 and w[0] == "cup":
            try:
                cid, reg = int(w[1]), int(w[2])
            except ValueError:
                errors.append("catalog line %d: bad numbers" % n)
                continue
            if cid > 4095 or reg > 65534:
                errors.append("catalog line %d: cid %d/reg %d rejected by the Lua catalog" % (n, cid, reg))
            catalog.setdefault(cid, reg)
    folders = {}
    for n, line in enumerate((mods / "fl26cupfolders.txt").read_text(encoding="utf-8", errors="ignore").splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split("|")
        try:
            cid, reg = int(parts[4]), int(parts[5])
        except Exception:
            errors.append("folders line %d: bad fields: %s" % (n, line[:70]))
            continue
        if cid in folders:
            errors.append("folders line %d: duplicate cid %d" % (n, cid))
        folders[cid] = reg
    if len(folders) != len(catalog):
        errors.append("folder lines %d != catalog cups %d" % (len(folders), len(catalog)))
    for cid, reg in catalog.items():
        if cid not in folders:
            errors.append("catalog cid %d: no folder line" % cid)
        elif folders[cid] != reg:
            errors.append("catalog cid %d: folder reg %d != catalog reg %d" % (cid, folders[cid], reg))
    for cid in folders:
        if cid not in catalog:
            errors.append("folder cid %d: not in catalog" % cid)
    cups = []
    for line in (mods / "fl26cupmode.txt").read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.startswith("cup "):
            v = [int(x) for x in line.split()[1:] if x.lstrip("-").isdigit()]
            if len(v) >= 2:
                cups.append(v[-1])
    conf = set()
    for fname in ("fl26cupconf.txt", "fl26cupnations.txt"):
        p = mods / fname
        if p.exists():
            for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
                w = line.split()
                if w and w[0].isdigit():
                    conf.add(int(w[0]))
    warnings = ["cupmode cid %d: not in catalog (no folder home)" % c for c in cups if c not in catalog]
    warnings += ["cupmode cid %d: no conf/nations line" % c for c in cups if c not in conf]
    for w in warnings[:15]:
        print("WARN", w)
    if errors:
        for e in errors[:15]:
            print("ERROR", e)
        print("INVALID: %d error(s), %d warning(s) - cup menu would lose its folders" % (len(errors), len(warnings)))
        return 1
    print("OK: %d catalog cups = %d folder lines, %d warning(s)" % (len(catalog), len(folders), len(warnings)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))