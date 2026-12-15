"""List the draw-screen templates of Cup mode and which cups use each of them.

    python tools/fl27_cup_templates.py [juego] [--md salida.md]

Reads the installed modules (fl26cupmode.txt, fl26cups.txt) and mirrors the
like_screen lookup of tools/native/fl26cupmode.c: a cup copied from another cup
opens its template's screen (cid). The custom screens are reported apart: the
league phase's scrollable layout (2/3/174) and the two-table cups (master 15
built in, plus any `screen <master>` line of the file).
"""

import re
import sys
from collections import defaultdict
from pathlib import Path

LIKE = {3: 2, 5: 3, 9: 5, 15: 8, 34: 27, 41: 33, 104: 34, 44: 35, 46: 36, 47: 37}
SCREENS = {
    2: "fase de liga: cajas de 4 que se desplazan (Champions)",
    3: "fase de liga: cajas de 4 que se desplazan (Europa)",
    174: "fase de liga: cajas de 4 que se desplazan (Conference)",
    5: "grupos nativos de 8 (plantilla de la Europa League)",
    8: "dos tablas de 16 (AFC Elite; 16+16 con desplazamiento)",
    27: "grupos nativos de 12 (plantilla del Mundial)",
    33: "grupos nativos de 6 (plantilla de la Eurocopa)",
    34: "grupos nativos de 4 (plantilla de la Copa América)",
    35: "grupos nativos de 4 (plantilla de la Copa Asiática)",
    36: "eliminatoria nativa (plantilla de la FA Cup)",
    37: "Cup Custom: cuadricula variable de cajas de 4 (N>>2)",
}


def read_cups(modules):
    cups, screens = {}, []
    for line in (modules / "fl26cupmode.txt").read_text(errors="replace").splitlines():
        m = re.match(r"\s*screen\s+(\d+)", line)
        if m:
            screens.append(int(m.group(1)))
            continue
        m = re.match(
            r"\s*cup\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)(?:\s+(\d+))?", line
        )
        if m:
            master, ko, like_master, like_ko, groups, cid = (
                int(x or 0) for x in m.groups()
            )
            cups[master] = dict(
                master=master,
                ko=ko,
                like_master=like_master,
                like_ko=like_ko,
                groups=groups,
                cid=cid,
            )
    return cups, screens


def read_names(modules):
    """fl26cups.txt: `cup <cid> <master> name=<competition>`."""
    by_master = {}
    for line in (modules / "fl26cups.txt").read_text(errors="replace").splitlines():
        m = re.match(r"\s*cup\s+(\d+)\s+(\d+)\s+name=(.*)", line)
        if m:
            by_master.setdefault(int(m.group(2)), m.group(3).strip())
    return by_master


def screen_of(cup, cups):
    like = cup["like_master"]
    for _ in range(3):
        if like in LIKE:
            return LIKE[like]
        other = cups.get(like)
        if not other or other["like_master"] == like:
            break
        like = other["like_master"]
    return None


def main():
    game = Path(
        sys.argv[1] if len(sys.argv) > 1 else r"D:/SP Football Life 2027 - copia (2)"
    )
    modules = game / "SiderAddons" / "modules"
    cups, screens = read_cups(modules)
    names = read_names(modules)
    templates = defaultdict(list)
    for cup in cups.values():
        templates[screen_of(cup, cups) or cup["cid"]].append(cup)
    with_groups = sum(1 for c in cups.values() if c["groups"] >= 1)
    out = [
        f"{len(cups)} copas registradas ({with_groups} con fase de grupos, "
        f"{len(cups) - with_groups} eliminatorias), {len(templates)} pantallas de sorteo en uso:",
        "",
    ]
    for screen in sorted(templates, key=lambda s: (-len(templates[s]), s)):
        group = templates[screen]
        ko = sum(1 for c in group if c["groups"] < 1)
        name = SCREENS.get(screen, "pantalla heredada del juego")
        out.append(f"cid {screen:<4} {name}")
        out.append(
            f"          {len(group)} copas ({len(group) - ko} con grupos, {ko} eliminatorias)"
        )
        for cup in sorted(
            group, key=lambda c: (c["groups"] == 0, names.get(c["master"], ""))
        )[:6]:
            label = names.get(cup["master"], f"reg {cup['master']}")
            out.append(
                f"          - {label} ({cup['groups']} grupos, regs {cup['master']}/{cup['ko']})"
            )
        if len(group) > 6:
            out.append(f"          - ... y {len(group) - 6} más")
        out.append("")
    out.append(
        "Dos tablas de 16 (16+16 con desplazamiento): master 15 (AFC Elite, integrada)"
    )
    for master in screens:
        out.append(
            f"  y master {master}: {names.get(master, 'sin nombre en fl26cups.txt')}"
        )
    out.append("")
    out.append(
        "Herencia de pantalla (type_cid): "
        + ", ".join(f"{k}->{v}" for k, v in sorted(LIKE.items()))
    )
    print("\n".join(out))
    if "--md" in sys.argv:
        Path(sys.argv[sys.argv.index("--md") + 1]).write_text(
            "# Plantillas de sorteo e inventario de copas (FL27)\n\n```\n"
            + "\n".join(out)
            + "\n```\n",
            encoding="utf8",
        )


if __name__ == "__main__":
    main()
