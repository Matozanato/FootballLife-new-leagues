"""Create draw/cup templates for Cup mode (fl26cupmode.txt).

    python tools/fl27_draw_template_add.py list
    python tools/fl27_draw_template_add.py add <master> <preset> [--ko N] [--out DIR|--install]

Presets are the native templates a cup can inherit (like_master/like_ko/groups/cid):
a cup copied from them gets their phase rows, groups, calendar and draw screen.
`two16` is the only own layout: two tables of 16 in boxes of four, with the
`screen <master>` line (A-D West / E-H East).
"""

import argparse
import re
import shutil
import sys
from datetime import datetime
from pathlib import Path

PRESETS = {
    "ko36": dict(
        like=46, like_ko=46, groups=0, cid=36, note="eliminatoria nativa (FA Cup)"
    ),
    "groups8": dict(
        like=9, like_ko=10, groups=8, cid=5, note="8 grupos de 4 (Sudamericana)"
    ),
    "groups6": dict(
        like=41, like_ko=42, groups=6, cid=33, note="6 grupos de 4 (Eurocopa)"
    ),
    "groups4": dict(
        like=44, like_ko=45, groups=4, cid=35, note="4 grupos de 4 (Copa Asiatica)"
    ),
    "world12": dict(
        like=879, like_ko=3292, groups=12, cid=27, note="12 grupos (Mundial)"
    ),
    "league": dict(
        like=1027, like_ko=6, groups=1, cid=2, note="fase de liga desplazable"
    ),
    "two16": dict(
        like=15,
        like_ko=16,
        groups=2,
        cid=8,
        screen=True,
        note="dos tablas de 16 (A-D/E-H)",
    ),
}


def installed(game):
    return Path(game) / "SiderAddons" / "modules" / "fl26cupmode.txt"


def used_masters(text):
    return {int(m.group(1)) for m in re.finditer(r"^\s*cup\s+(\d+)", text, re.M)}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("list", "add"))
    p.add_argument("master", nargs="?", type=int)
    p.add_argument("preset", nargs="?")
    p.add_argument("--ko", type=int)
    p.add_argument("--game", default=r"D:/SP Football Life 2027 - copia (2)")
    p.add_argument("--out")
    p.add_argument("--install", action="store_true")
    a = p.parse_args()
    if a.action == "list":
        for name, v in PRESETS.items():
            print(
                f"{name:<8} copia de {v['like']}/{v['like_ko']}, {v['groups']} grupos, cid {v['cid']}"
                f"{', con screen' if v.get('screen') else ''} -- {v['note']}"
            )
        return
    if not a.master or not a.preset or a.preset not in PRESETS:
        sys.exit("faltan master o preset (list para verlos)")
    src = installed(a.game)
    text = src.read_text(errors="replace")
    if a.master in used_masters(text):
        sys.exit(f"el master {a.master} ya esta en fl26cupmode.txt")
    v = PRESETS[a.preset]
    ko = a.ko or a.master
    lines = [f"cup {a.master} {ko} {v['like']} {v['like_ko']} {v['groups']} {v['cid']}"]
    if v.get("screen"):
        lines.append(f"screen {a.master}")
    block = "\n".join(lines) + "\n"
    if a.install:
        dest = src
        backup = src.with_name(f"fl26cupmode.txt.{datetime.now():%Y%m%d-%H%M%S}.bak")
        shutil.copyfile(src, backup)
        src.write_text(text.rstrip() + "\n" + block, encoding="utf8")
        print(f"instalado en {src} (respaldo {backup.name})")
    else:
        out = Path(a.out or ".") / "fl26cupmode.add.txt"
        out.write_text(block, encoding="utf8")
        print(f"escrito {out}")
    print(block, end="")
    print(
        "Falta: nations <master> ... en fl26cupnations.txt y el catalogo/carpeta si debe verse en el menu."
    )


if __name__ == "__main__":
    main()
