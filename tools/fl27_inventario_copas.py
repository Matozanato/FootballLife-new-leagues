# -*- coding: utf-8 -*-
"""Inventory of the cups the Cup menu offers (modules/fl26cups.txt), classified by name.

    python tools/fl27_inventario_copas.py --catalog <fl26cups.txt> --out docs/research/fl27-inventario-copas.md
"""

import argparse
import re
from pathlib import Path

CATS = (
    ("Fases y play-offs (piezas de otra copa o liga)",
     r"play.?off|play.?in|\bfase\b|previa|clasificatori|qualif|tercer puesto|third place|losers|descenso|promoci|relegation|promotion|cuadrangular|repechaje|ascenso|liguilla|\bfinals?\b|round \d|\bronda\b|group|grupo|zona"),
    ("CONIFA", r"conifa"),
    ("Juveniles y Sub", r"sub.?\d\d|\bu.?\d\d\b|youth|juvenil|ol[ií]mpic|olympic|primavera"),
    ("Selecciones", r"mundial(?! de clubes)|world cup(?!.*club)|eurocopa|\beuro\b|copa am[eé]rica|nations|naciones|asian cup|asi[aá]tica|africa cup|gold cup|copa de oro|arab"),
    ("Continentales e internacionales de clubes",
     r"champions|campeones|libertadores|sudamericana|recopa|supercopa de europa|europa league|conference|afc |caf |concacaf|conmebol|uefa|ofc |intercontinental|mundial de clubes|leagues cup|central american|caribbean|cfu|shopee|asean|club"),
    ("Supercopas nacionales", r"super.?cup|supercopa|supercoppa|superta[cç]a|supercoupe|superliga|shield|troph|super copa"),
    ("Brasil: estaduales y regionales", r"copa (do|da) |paulista|carioca|gaucho|ga[uú]cho|mineiro|baiano|paranaense|catarinense|nordeste|copa verde|sul-sudeste|sur-sudeste|^copa rio|capixaba|goiano|cearense|pernambucano|potiguar"),
)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--catalog", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    cups = []
    for line in Path(a.catalog).read_text(encoding="utf-8-sig", errors="replace").splitlines():
        m = re.match(r"cup\s+(\d+)\s+(\d+)\s+name=(.*)", line)
        if m:
            cups.append((int(m[1]), int(m[2]), m[3].strip()))
    groups = {title: [] for title, _ in CATS}
    groups["Copas nacionales y regionales"] = []
    for reg, cid, name in cups:
        title = next((t for t, p in CATS if re.search(p, name, re.I)), "Copas nacionales y regionales")
        groups[title].append((name, reg, cid))
    order = ["Continentales e internacionales de clubes", "Selecciones", "Juveniles y Sub", "CONIFA",
             "Copas nacionales y regionales", "Brasil: estaduales y regionales", "Supercopas nacionales",
             "Fases y play-offs (piezas de otra copa o liga)"]
    out = ["# Inventario de copas del mundo FL27", "",
           "%d entradas en el catálogo del Modo Copa. La clasificación es por nombre: puede haber alguna mal ubicada." % len(cups),
           "", "| Bloque | Copas |", "|---|---|"]
    out += ["| %s | %d |" % (t, len(groups[t])) for t in order]
    for t in order:
        out += ["", "## %s (%d)" % (t, len(groups[t])), "", "| Copa | Regulación | Id |", "|---|---|---|"]
        out += ["| %s | %d | %d |" % (n.replace("|", "/"), r, c) for n, r, c in sorted(groups[t], key=lambda x: x[0].lower())]
    Path(a.out).write_text("\n".join(out) + "\n", encoding="utf-8")
    names = [n.lower() for _, _, n in cups]
    print(len(cups), {t: len(groups[t]) for t in order}, "nombres repetidos:", len(names) - len(set(names)))
    for t in order[:4]:
        print("==", t, "; ".join(sorted(n for n, _, _ in groups[t])))


if __name__ == "__main__":
    main()
