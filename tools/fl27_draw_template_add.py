"""Create draw/cup templates for Cup mode (fl26cupmode.txt).

    python tools/fl27_draw_template_add.py list
    python tools/fl27_draw_template_add.py add <master> <preset> [--ko N] [--cid N] [--out DIR|--install]
    python tools/fl27_draw_template_add.py add <master> custom --template <preset> [--ko N] [--cid N]
    python tools/fl27_draw_template_add.py custom <preset> [--out DIR|--install]

Presets are the templates a cup can inherit (like_master/like_ko/groups/cid):
a cup copied from them gets their phase rows, groups, calendar and draw screen.
two16 is the only own layout: two tables of 16 in boxes of four, with the
screen <master> line (A-D West / E-H East).

Fixed presets:
  groups2/3/5/12/16/32   group stage with N groups of four
  league10/32/36/48     league phase of N clubs (single group, scrollable boxes)
  ko36, groups8, groups6, groups4, world12, league, two16  (original presets)

custom is a callable preset: it resolves to one of the fixed presets (by name,
or with --groups/--league) and writes its line.  With the custom action the
line targets the native Cup Custom entry (cid 37, regulations 47/48); add
also accepts --cid so any fixed preset can be aimed at Cup Custom.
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
    "groups2": dict(like=9, like_ko=10, groups=2, cid=5, note="2 grupos de 4"),
    "groups3": dict(like=9, like_ko=10, groups=3, cid=5, note="3 grupos de 4"),
    "groups5": dict(like=9, like_ko=10, groups=5, cid=5, note="5 grupos de 4"),
    "world12": dict(
        like=879, like_ko=3292, groups=12, cid=27, note="12 grupos (Mundial)"
    ),
    "groups12": dict(like=879, like_ko=3292, groups=12, cid=27, note="12 grupos de 4"),
    "groups16": dict(like=879, like_ko=3292, groups=16, cid=27, note="16 grupos de 4"),
    "groups32": dict(like=879, like_ko=3292, groups=32, cid=27, note="32 grupos de 4"),
    "league": dict(
        like=1027, like_ko=6, groups=1, cid=2, note="fase de liga desplazable"
    ),
    "league10": dict(
        like=1027,
        like_ko=6,
        groups=1,
        cid=2,
        clubs=10,
        note="fase de liga de 10 clubes",
    ),
    "league32": dict(
        like=1027,
        like_ko=6,
        groups=1,
        cid=2,
        clubs=32,
        note="fase de liga de 32 clubes",
    ),
    "league36": dict(
        like=1027,
        like_ko=6,
        groups=1,
        cid=2,
        clubs=36,
        note="fase de liga de 36 clubes",
    ),
    "league48": dict(
        like=1027,
        like_ko=6,
        groups=1,
        cid=2,
        clubs=48,
        note="fase de liga de 48 clubes",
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

CUSTOM_MASTER = 47
CUSTOM_KO = 48
CUSTOM_CID = 37


def installed(game):
    return Path(game) / "SiderAddons" / "modules" / "fl26cupmode.txt"


def used_masters(text):
    return {int(m.group(1)) for m in re.finditer(r"^\s*cup\s+(\d+)", text, re.M)}


def resolve_preset(name, a):
    if name in PRESETS:
        return name, PRESETS[name]
    if name == "custom":
        template = getattr(a, "template", None)
        if template:
            return resolve_preset(template, a)
        if getattr(a, "groups", None) is not None:
            return resolve_preset("groups%d" % a.groups, a)
        if getattr(a, "league", None) is not None:
            return resolve_preset("league%d" % a.league, a)
        sys.exit("custom necesita --template <preset>, --groups N o --league N")
    sys.exit("preset desconocido: %s (list para verlos)" % name)


def described(name, v):
    extra = []
    if "clubs" in v:
        extra.append("%d clubes" % v["clubs"])
    return (
        f"{name:<10} copia de {v['like']}/{v['like_ko']}, {v['groups']} grupos, cid {v['cid']}"
        + (", " + ", ".join(extra) if extra else "")
        + (", con screen" if v.get("screen") else "")
        + f" -- {v['note']}"
    )


def main():
    p = argparse.ArgumentParser()
    p.add_argument("action", choices=("list", "add", "custom"))
    p.add_argument("master", nargs="?", type=str)
    p.add_argument("preset", nargs="?", type=str)
    p.add_argument("--ko", type=int)
    p.add_argument("--cid", type=int)
    p.add_argument("--template")
    p.add_argument("--groups", type=int)
    p.add_argument("--league", type=int)
    p.add_argument("--game", default=r"D:/SP Football Life 2027 - copia (2)")
    p.add_argument("--out")
    p.add_argument("--install", action="store_true")
    a = p.parse_args()
    if a.action == "list":
        for name, v in PRESETS.items():
            print(described(name, v))
        print(
            "custom     llama a un preset fijo: add <master> custom --template <preset> | --groups N | --league N"
        )
        print("           o escribe la linea de Cup Custom (cid 37): custom <preset>")
        return
    if a.action == "custom":
        if a.master is not None and a.master.isdigit() and a.preset:
            master, name = int(a.master), a.preset
        elif a.master is not None and a.master.isdigit():
            master, name = int(a.master), "custom"
        else:
            master, name = CUSTOM_MASTER, a.master or "custom"
        ko = a.ko or CUSTOM_KO
        cid = a.cid or CUSTOM_CID
    else:
        if not a.master or not a.preset or not a.master.isdigit():
            sys.exit("faltan master o preset (list para verlos)")
        master, name = int(a.master), a.preset
        ko = a.ko or master
        cid = None
    resolved, v = resolve_preset(name, a)
    if master in used_masters(installed(a.game).read_text(errors="replace")):
        sys.exit(f"el master {master} ya esta en fl26cupmode.txt")
    cid = cid if cid is not None else (a.cid if a.cid is not None else v["cid"])
    lines = [f"cup {master} {ko} {v['like']} {v['like_ko']} {v['groups']} {cid}"]
    if v.get("screen"):
        lines.append(f"screen {master}")
    block = "\n".join(lines) + "\n"
    if a.install:
        src = installed(a.game)
        text = src.read_text(errors="replace")
        if master in used_masters(text):
            sys.exit(f"el master {master} ya esta en fl26cupmode.txt")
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
