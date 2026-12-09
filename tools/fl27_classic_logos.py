# -*- coding: utf-8 -*-
"""Logos of the Classics group and its leagues from the artwork in Downloads\\Logos.

    python tools/fl27_classic_logos.py --root <livecpk world> [--cids 3342,3352,...] [--apply]

classics.png -> group emblem 9917; clubes classics.png -> Clubes Clásicos leagues;
paises classics.png -> Selecciones Clásicas leagues; marcas classics.png -> Marcas Clásicas leagues.
The leagues are found by name in fl26world.txt, so new "n/6" leagues are picked up too.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import lbassets
import fl27_menu_regroup as R

ART = Path(r"C:\Users\viarm\Downloads\Logos")
KINDS = (("clubes classics.png", r"^Clubes Cl"), ("paises classics.png", r"^Selecciones Cl"),
         ("marcas classics.png", r"^Marcas Cl"))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    _, lg = R.parse(root / "fl26world.txt")
    jobs = [(9917, "Classics", ART / "classics.png")]
    for png, pat in KINDS:
        for d in lg:
            if re.search(pat, d["name"]):
                jobs.append((d["cid"], d["name"], ART / png))
    for cid, name, png in jobs:
        print(cid, name, "<-", png.name)
    if not a.apply:
        return
    emb = root / "common/render/symbol/emblemLc"
    bak = Path("D:/FL27-backups/classic-logos-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True, exist_ok=True)
    for cid, _, _ in jobs:
        for p in emb.glob("emb_%04d*.png" % cid):
            shutil.copy2(p, bak / p.name)
    for cid, name, png in jobs:
        lbassets.league_logo(str(root), cid, name, str(png))
    print("hecho. respaldo:", bak)


if __name__ == "__main__":
    main()
