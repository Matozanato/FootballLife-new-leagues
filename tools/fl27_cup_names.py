# -*- coding: utf-8 -*-
"""Short Spanish names for the cups whose name the game draws blank.

    python tools/fl27_cup_names.py <game dir> [--apply]

The game draws a name of up to 38 letters (an accented letter counts as one) and leaves the row
blank from 39 on (docs/known-issues.md, #101). 63 cups of the Cup menu had a longer name, some of
them in Portuguese ("Playoff do 3º acesso") or English ("... Super Cup"). NAMES gives each one a
Spanish name of 38 letters or fewer, written into the 20 language slots of its regulation
(CompetitionRegulation.bin of the world), into its lpname line in fl26world.txt (both copies) and
into its name= label in fl26cups.txt. Backs up under D:\\FL27-backups\\nombres-copas-<stamp>.
"""

import re
import shutil
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb

MAXLEN = 38
REC = 2352
WORLD = "SiderAddons/livecpk/_FL26Fusion"
REGS = WORLD + "/common/etc/pesdb/CompetitionRegulation.bin"
WORLDS = ("SiderAddons/modules/fl26world.txt", WORLD + "/fl26world.txt")
CUPS = "SiderAddons/modules/fl26cups.txt"

NAMES = {
    258: "Copa Africana Sub-17 - Grupos",
    259: "Campeonato Sub-17 CONCACAF - Grupos",
    261: "Campeonato Sub-17 de Oceanía - Grupos",
    264: "Copa Africana Sub-20 - Grupos",
    265: "Campeonato Sub-20 CONCACAF - Grupos",
    267: "Campeonato Sub-20 de Oceanía - Grupos",
    271: "AFC Champions League Elite - Liga",
    273: "Torneo de Toulon - Fase de grupos",
    303: "Segunda División - Playoff 3º ascenso",
    304: "Primera Divisional C - Final Inicial",
    305: "Primera Divisional C - 2º ascenso",
    306: "Primera División - Desempate promedio",
    307: "Segunda División - Desempate promedio",
    504: "Primera Paraguay - Desempate promedio",
    516: "Liga FUTVE 2 Occidental - Ascenso",
    517: "Liga FUTVE 2 Occidental - Ascenso",
    521: "Copa Simón Bolívar - SCZ/CBBA/LPZ",
    522: "Copa Simón Bolívar - TJA/CHQ/ORU",
    523: "Copa Simón Bolívar - BEN/PAN/PTS",
    527: "División Profesional - Promoción",
    556: "Dptal. Huancavelica - Grupo final",
    569: "Dptal. Madre de Dios - Eliminatoria",
    597: "Primera Nacional A - Final 1º ascenso",
    602: "Segunda Prof. Chile Norte - Repechaje",
    605: "Tercera B Chile Norte - Ascenso",
    607: "Primera Nacional A - Final Reducido",
    609: "Primera C (ARG) - Final 1º ascenso",
    612: "Promocional Amateur - Final ascenso",
    616: "Regional Litoral Norte - Eliminatoria",
    617: "Regional Litoral Sur - Eliminatoria",
    620: "Regional Pampeana Norte - Eliminatoria",
    621: "Regional Pampeana Sur - Eliminatoria",
    622: "Regional Patagónica - Eliminatoria",
    624: "Argentino del Interior - Playoffs",
    625: "Argentino del Interior - Repechaje",
    634: "Primera Nacional A - Promoción B Metro",
    635: "Primera Nacional A - Prom. Federal A",
    636: "Primera B Metro - Promoción Primera C",
    647: "Liga Esperancina - Apertura final",
    648: "Liga Esperancina - Clausura final",
    649: "Liga Santafesina - Clausura final",
    651: "Liga Dptal. San Martín - Supercopa",
    1162: "Supercopa de Corea del Norte",
    1229: "Supercopa de Nigeria",
    1245: "Supercopa de Zimbabue",
    1255: "Supercopa de El Salvador",
    2129: "Supercopa de Guinea-Bisáu",
    2156: "Supercopa de Nueva Caledonia",
    2162: "Supercopa de Guinea Ecuatorial",
    2184: "Supercopa de Cabo Verde",
    2188: "Supercopa de Santo Tomé y Príncipe",
    2190: "Supercopa de Taiwán",
    2200: "Supercopa de Antigua y Barbuda",
    2226: "Supercopa de Vanuatu",
    2244: "Supercopa de las Islas Caimán",
    2250: "Supercopa de Turcas y Caicos",
    2254: "Supercopa de Islas Vírgenes EE. UU.",
    33761: "Eliminatoria CONCACAF 2ª ronda Grupo A",
    33762: "Eliminatoria CONCACAF 2ª ronda Grupo B",
    33763: "Eliminatoria CONCACAF 2ª ronda Grupo C",
    33764: "Eliminatoria CONCACAF 2ª ronda Grupo D",
    33765: "Eliminatoria CONCACAF 2ª ronda Grupo E",
    33766: "Eliminatoria CONCACAF 2ª ronda Grupo F",
}


def names_of(rec):
    return [pesdb.cstr(rec[0x14 + k * 115:0x14 + (k + 1) * 115]) for k in range(20)]


def reg_plan(raw, names):
    """[(record offset, reg, longest old name, new name)] for the records whose name changes"""
    out = []
    for o in range(0, len(raw) - REC + 1, REC):
        rid = struct.unpack_from("<H", raw, o + 2)[0]
        if rid in names:
            old = names_of(raw[o:o + REC])
            if any(n != names[rid] for n in old):
                out.append((o, rid, max(old, key=len), names[rid]))
    return out


def reg_apply(raw, plan):
    b = bytearray(raw)
    for o, _rid, _old, new in plan:
        r = bytearray(b[o:o + REC])
        pesdb.reg_set_name(r, new)
        b[o:o + REC] = r
    return bytes(b)


def lp_name(lp, old, new):
    """the new text of an lpname line: the whole new name when the line held the whole old one, the
    new phase (after the first " - ") when it held only the old phase, None when it is neither"""
    if lp == old:
        return new
    if old.endswith(" - " + lp) and " - " in new:
        return new.split(" - ", 1)[1]
    return None


def lines_apply(text, names, kind, old=None):
    """text with the name of each `lpname <reg> <name>` (kind "lpname", old: {reg: old name}) or
    `cup <cid> <reg> ... name=<name>` (kind "cup") line of a reg in names replaced; (text, lines
    changed)"""
    out, n = [], 0
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\r\n")
        end = line[len(body):]
        if kind == "lpname":
            m = re.match(r"(lpname (\d+) )(.*)$", body)
            rid = int(m.group(2)) if m else None
            if m and rid in names and rid in (old or {}):
                new = lp_name(m.group(3).strip(), old[rid], names[rid])
                if new is not None and new != m.group(3):
                    body, n = m.group(1) + new, n + 1
        else:
            m = re.match(r"(cup \d+ (\d+) .*name=)(.*)$", body)
            if m and int(m.group(2)) in names and m.group(3) != names[int(m.group(2))]:
                body, n = m.group(1) + names[int(m.group(2))], n + 1
        out.append(body + end)
    return "".join(out), n


def too_long(raw, regs):
    """[(reg, name)] of the regulations in regs whose name the game would draw blank"""
    out = []
    for o in range(0, len(raw) - REC + 1, REC):
        rid = struct.unpack_from("<H", raw, o + 2)[0]
        if rid in regs:
            n = max(names_of(raw[o:o + REC]), key=len)
            if len(n) > MAXLEN:
                out.append((rid, n))
    return out


def menu_regs(text):
    return {int(m.group(1)) for m in re.finditer(r"^cup \d+ (\d+)", text, re.M)}


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("--"):
        print(__doc__)
        return 1
    game = Path(a[0])
    bad = [(r, n) for r, n in NAMES.items() if len(n) > MAXLEN or pesdb.game_text(n) != n]
    assert not bad, bad
    packed = (game / REGS).read_bytes()
    raw = pesdb.wesys_unpack(packed)
    cups = (game / CUPS).read_bytes().decode("utf-8")
    plan = reg_plan(raw, NAMES)
    old = {rid: o for _off, rid, o, _new in plan}
    worlds = []
    for w in WORLDS:
        p = game / w
        if p.exists() and all(p.resolve() != q.resolve() for q, _t, _n in worlds):
            t = p.read_bytes().decode("utf-8")
            worlds.append((p,) + lines_apply(t, NAMES, "lpname", old))
    cups_new, ncup = lines_apply(cups, NAMES, "cup")
    print("regulations renamed: %d record(s); lpname lines: %s; fl26cups.txt labels: %d"
          % (len(plan), ", ".join("%s %d" % (p.parent.name, n) for p, _t, n in worlds), ncup))
    for _o, rid, old, new in plan[:80]:
        print("  %5d  %-52s -> %s" % (rid, old[:52], new))
    if "--apply" not in a:
        left = too_long(raw, menu_regs(cups))
        print("cups of the menu with a name over %d: %d (sin aplicar)" % (MAXLEN, len(left)))
        return 0
    backup = Path(r"D:\FL27-backups\nombres-copas-%s" % time.strftime("%Y%m%d-%H%M%S"))
    backup.mkdir(parents=True)
    shutil.copy2(game / REGS, backup / "CompetitionRegulation.bin")
    shutil.copy2(game / CUPS, backup / "fl26cups.txt")
    for k, (p, _t, _n) in enumerate(worlds):
        shutil.copy2(p, backup / ("fl26world-%d.txt" % k))
    raw = reg_apply(raw, plan)
    (game / REGS).write_bytes(pesdb.wesys_pack(raw, packed[:3]))
    (game / CUPS).write_bytes(cups_new.encode("utf-8"))
    for p, t, _n in worlds:
        p.write_bytes(t.encode("utf-8"))
    left = too_long(raw, menu_regs(cups_new))
    print("written; cups of the menu still over %d: %d %s; backup %s" % (MAXLEN, len(left), left[:5], backup))
    return 0


if __name__ == "__main__":
    sys.exit(main())
