# -*- coding: utf-8 -*-
"""Pending FL27 cups: Copa Campeones, Copa Sur-Sudeste, Spanish names, emblems and the full Cup-mode catalogue.

    python tools/fl27_copas_pendientes.py --root <livecpk world> --modules <SiderAddons/modules> [--apply]

The youth, CONIFA, Sub-23 and Olympic cups already exist in the fused world as tcups; this only renames
them. The patch reads whatever the world holds now and adds to it, so it can run after other tools, and a
second run changes nothing. Dry run by default.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mkleague as M
import pesdb

M.CID_WIDE = True

TEMPLATE_CODE = "FL_YTH_INTU20"
MLS, LIGA_MX = 51, 221
PAULISTA, CARIOCA, MINEIRO, GAUCHO = 1592, 1585, 1579, 1589
PARANAENSE, CATARINENSE, CAPIXABA = 1582, 1590, 1574

RENAMES = {
    "FL_YTH_YL": "Liga Juvenil de la UEFA",
    "FL_YTH_LIBU20": "Copa Libertadores Sub-20",
    "FL_YTH_INTU20": "Copa Intercontinental Sub-20",
    "FL_CFC_CEUR": "Copa Europa de Fútbol CONIFA",
    "FL_CFC_CASI": "Copa Asia de Fútbol CONIFA",
    "FL_CFC_CAFR": "Copa África de Fútbol CONIFA",
    "FL_CFC_CSAM": "Copa América de Fútbol CONIFA",
    "FL_CFC_CNAM": "Copa Norteamérica de Fútbol CONIFA",
    "FL_CFC_COCE": "Copa Oceanía de Fútbol CONIFA",
    "FL_CFC_CMUN": "Copa Mundial de Fútbol CONIFA",
    "FL_O23_UEF23": "Eurocopa Sub-21",
    "FL_O23_AFC23": "Copa Asiática Sub-23",
    "FL_O23_PRE23": "Preolímpico Sudamericano Sub-23",
    "FL_O23_CAF23": "Copa Africana de Naciones Sub-23",
    "FL_O23_CON23": "Campeonato Sub-23 de CONCACAF",
    "FL_O23_OFC23": "Preolímpico de Oceanía Sub-23",
    "FL_O23_OLY23": "Torneo Olímpico de Fútbol",
}

# competition code -> emblem already in the world (confederation, CONIFA and age shields)
EMBLEMS = {
    "FL_YTH_YL": 9900, "FL_YTH_LIBU20": 9901, "FL_YTH_INTU20": 9802,
    "FL_CFC_CEUR": 9907, "FL_CFC_CASI": 9907, "FL_CFC_CAFR": 9907, "FL_CFC_CSAM": 9907,
    "FL_CFC_CNAM": 9907, "FL_CFC_COCE": 9907, "FL_CFC_CMUN": 9907,
    "FL_O23_UEF23": 9900, "FL_O23_AFC23": 9903, "FL_O23_PRE23": 9901, "FL_O23_CAF23": 9904,
    "FL_O23_CON23": 9902, "FL_O23_OFC23": 9905, "FL_O23_OLY23": 9803,
    "FL_PEN_CAMPEONES": 9902, "FL_PEN_SULSUDESTE": 9901,
}


def table_source(league, place):
    return 0x10000000 | league << 8 | place


def winner(tie):
    return 0x20000000 | tie


def build_south_ties():
    seeds = [table_source(r, p) for r, p in (
        (PAULISTA, 3), (CARIOCA, 3), (MINEIRO, 3), (GAUCHO, 3),
        (PAULISTA, 4), (CARIOCA, 4), (MINEIRO, 4), (GAUCHO, 4),
        (PARANAENSE, 2), (CATARINENSE, 2), (PARANAENSE, 3), (CAPIXABA, 1))]
    low = seeds[4:]
    ties = [(0, low[i], low[-1 - i]) for i in range(4)]
    ties += [(1, seeds[i], winner(3 - i)) for i in range(4)]
    ties += [(2, winner(4), winner(7)), (2, winner(5), winner(6))]
    ties.append((3, winner(8), winner(9)))
    return ties


# fill day, [(match day, round name)], ties
NEW_CUPS = [
    dict(code="FL_PEN_CAMPEONES", name="Copa Campeones", host=MLS, fill=252,
         rounds=[(266, "Final")],
         ties=[(0, table_source(MLS, 1), table_source(LIGA_MX, 1))]),
    dict(code="FL_PEN_SULSUDESTE", name="Copa Sur-Sudeste", host=PAULISTA, fill=120,
         rounds=[(130, "Play-off preliminar"), (144, "Cuartos de final"),
                 (158, "Semifinales"), (172, "Final")],
         ties=build_south_ties()),
]

# native rows of the catalogue; their names in Spanish
NATIVE = {
    1: "Mundial de Clubes", 2: "UEFA Champions League", 3: "UEFA Europa League",
    174: "UEFA Conference League",
    4: "Supercopa de Europa", 5: "Copa Libertadores", 8: "Liga de Campeones de la AFC",
    15: "FA Cup", 16: "Coppa Italia", 17: "Copa del Rey", 18: "Copa de Francia",
    24: "Copa de Brasil", 27: "Copa Mundial", 33: "Eurocopa", 34: "Copa América",
    35: "Copa Asiática", 36: "Copa Africana de Naciones", 42: "Copa de Alemania",
    43: "US Open Cup", 44: "Copa del Emperador",
}
# the Conference League is neither a ccup nor a tcup; 1210 is its league phase, as 1027 and 1029 are the others'
PREFERRED_REG = {174: 1210}


class World:
    def __init__(self, root):
        self.root = Path(root)
        self.db = self.root / "common/etc/pesdb"
        raw = (self.root / "fl26world.txt").read_bytes()
        self.eol = "\r\n" if b"\r\n" in raw else "\n"
        self.lines = raw.decode("utf-8").split(self.eol)
        if self.lines and not self.lines[-1]:
            self.lines.pop()
        self.comp = bytearray(pesdb.wesys_unpack((self.db / "Competition.bin").read_bytes()))
        self.regs = bytearray(pesdb.wesys_unpack((self.db / "CompetitionRegulation.bin").read_bytes()))

    def comp_offsets(self):
        return {M.comp_cid(self.comp, o): o for o in range(0, len(self.comp), M.COMP)}

    def reg_offsets(self):
        return {int.from_bytes(self.regs[o + M.R_ID:o + M.R_ID + 2], "little"): o
                for o in range(0, len(self.regs), M.REG)}

    def find_code(self, code):
        for cid, o in self.comp_offsets().items():
            if M.code_of(self.comp[o:o + M.COMP]) == code:
                return cid
        return None

    def regs_of(self, cid):
        return [r for r, o in self.reg_offsets().items() if M.reg_cid(self.regs, o) == cid]

    def reg_name(self, rid):
        o = self.reg_offsets()[rid] + M.name_at(0)
        return pesdb.cstr(bytes(self.regs[o:o + M.NAME_SLOT]))

    def set_line(self, prefix, line):
        for i, old in enumerate(self.lines):
            if old.startswith(prefix):
                self.lines[i] = line
                return
        self.lines.append(line)


def create_cup(w, cup):
    template_cid = w.find_code(TEMPLATE_CODE)
    if template_cid is None:
        raise SystemExit("template cup %s not found" % TEMPLATE_CODE)
    comps, regs = w.comp_offsets(), w.reg_offsets()
    template_rid = w.regs_of(template_cid)[0]
    cid = next(c for c in range(4094, 255, -1) if c not in comps)
    # a knockout needs an id under 1024 (above it the game reads group << 10 | base); 300..1023 is full,
    # so the highest free one below, skipping any id the world file still names
    used = {int(n) for line in w.lines if line.startswith(("sline ", "lphase ", "ccup ")) for n in line.split()[1:3] if n.isdigit()}
    rid = next((r for r in range(1023, 175, -1) if r not in regs and r not in used), None)
    if rid is None:
        raise SystemExit("no regulation id left between 176 and 1023")
    if len(regs) >= 4096:
        raise SystemExit("no regulation rows left (4096)")
    host_cid = M.reg_cid(w.regs, regs[cup["host"]])
    host = w.comp[comps[host_cid]:comps[host_cid] + M.COMP]

    row = bytearray(w.comp[comps[template_cid]:comps[template_cid] + M.COMP])
    row[M.CID_OFF], row[M.CID_HI] = cid & 0xff, cid >> 8
    row[M.REGION_OFF] = host[M.REGION_OFF]
    row[M.FLAG_OFF] = (row[M.FLAG_OFF] & ~7) | (host[M.FLAG_OFF] & 7)
    M.put(row, M.CODE_OFF, cup["code"], M.COMP - M.CODE_OFF)

    reg = bytearray(w.regs[regs[template_rid]:regs[template_rid] + M.REG])
    reg[M.R_ID:M.R_ID + 2] = rid.to_bytes(2, "little")
    reg[M.R_CID], reg[M.R_CID_HI] = cid & 0xff, cid >> 8
    M.put_names(reg, 0, cup["name"])
    w.comp += row
    w.regs += reg

    values = [rid, cup["fill"], 1 | 1 << 8, len(cup["rounds"])]
    for day, _ in cup["rounds"]:
        values += [1, day, 0]
    values.append(len(cup["ties"]))
    for tie in cup["ties"]:
        values += list(tie)
    w.lines.append("sline fl26_swiss_tcup " + " ".join(str(v) for v in values))
    w.lines.append("lphase %d %d 1" % (cup["host"], rid))
    w.lines.append("lpname %d %s" % (rid, cup["name"]))
    for k, (_, round_name) in enumerate(cup["rounds"]):
        w.lines.append("lpname %d %s" % (0xC000 + rid * 8 + k, round_name))
    return cid, rid


def rename_cup(w, code, name):
    cid = w.find_code(code)
    if cid is None:
        return False
    rid = w.regs_of(cid)[0]
    M.put_names(w.regs, w.reg_offsets()[rid], name)
    w.set_line("lpname %d " % rid, "lpname %d %s" % (rid, name))
    return True


def list_world_cups(w):
    """(rid, name) of every ccup and tcup of the world file"""
    names = {}
    for line in w.lines:
        if line.startswith("lpname "):
            _, key, name = line.split(" ", 2)
            names[int(key)] = name
    regs = w.reg_offsets()
    for line in w.lines:
        if line.startswith("ccup "):
            rid = int(line.split()[1])
            found = re.search(r" name=(.*)$", line)
            if rid in regs:
                yield rid, found.group(1) if found else w.reg_name(rid)
        elif line.startswith("sline fl26_swiss_tcup "):
            rid = int(line.split()[2])
            if rid in regs:
                host = w.reg_name(rid)
                label = names.get(rid)
                if label in (None, "Chave", "Fase final", "Final", "Supercopa"):
                    label = host
                yield rid, label


def build_catalogue(w, old_text):
    comps, regs = w.comp_offsets(), w.reg_offsets()
    old = {}
    for line in old_text.splitlines():
        found = re.match(r"cup (\d+) (\d+)", line)
        if found:
            old[int(found.group(1))] = int(found.group(2))
    rows, seen = [], set()
    for cid, name in NATIVE.items():
        if cid not in comps:
            continue
        own = w.regs_of(cid)
        if not own:
            continue
        wanted = PREFERRED_REG.get(cid, old.get(cid))
        reg = wanted if wanted in own else own[0]
        rows.append((cid, reg, name))
        seen.add(cid)
    for rid, name in list_world_cups(w):
        cid = M.reg_cid(w.regs, regs[rid])
        if cid in seen or cid not in comps or not 0 < cid < 4096:
            continue
        rows.append((cid, rid, name))
        seen.add(cid)
    for cid, rid in list_domestic_cups(w):
        if cid not in seen and 0 < cid < 4096:
            rows.append((cid, rid, w.reg_name(rid)))
            seen.add(cid)
    return rows


# the game's own cups and super cups, and the builder's (FL_<n>_CUP, _SUPER, _SCUP)
DOMESTIC_CODE = re.compile(r"(FL_\w+_(CUP|SUPER|SCUP)|(?!FIFA|CUSTOM|CHAMPIONS)[A-Z]+(_D1)?(_SUPER)?_CUP)$")


def list_domestic_cups(w):
    """(cid, rid) of every national cup and super cup: the ones a league names and the ones by code"""
    comps, regs = w.comp_offsets(), w.reg_offsets()
    own = {}
    for rid, offset in regs.items():
        own.setdefault(M.reg_cid(w.regs, offset), []).append(rid)
    found = {}
    for line in w.lines:
        if line.startswith("league "):
            for value in re.findall(r" s?cup=(\d+)", line.split(" name=")[0]):
                rid = int(value)
                if rid in regs:
                    found.setdefault(M.reg_cid(w.regs, regs[rid]), rid)
    for cid, offset in comps.items():
        if cid in own and DOMESTIC_CODE.match(M.code_of(w.comp[offset:offset + M.COMP])):
            found.setdefault(cid, min(own[cid]))
    return sorted(((cid, rid) for cid, rid in found.items() if cid in comps),
                  key=lambda row: w.reg_name(row[1]).casefold())


def write_catalogue(path, rows):
    path.write_bytes("".join("cup %d %d name=%s\r\n" % row for row in rows).encode("utf-8"))


def copy_emblems(w, apply):
    folder = w.root / "common/render/symbol/emblemLc"
    done, missing = 0, []
    for code, source in EMBLEMS.items():
        cid = w.find_code(code)
        if cid is None:
            continue
        fallback = {size: folder / ("emb_%04d%s.png" % (source, size)) for size in ("_l", "_ll")}
        for variant in ("", "_w", "_b"):
            for size in ("_l", "_ll"):
                src = folder / ("emb_%04d%s%s.png" % (source, variant, size))
                if not src.exists():
                    src = fallback[size]
                dst = folder / ("emb_%04d%s%s.png" % (cid, variant, size))
                if not src.exists():
                    missing.append(src.name)
                elif not dst.exists():
                    done += 1
                    if apply:
                        shutil.copy2(src, dst)
    return done, sorted(set(missing))


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--modules", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--catalogue-only", action="store_true", help="rewrite fl26cups.txt and nothing else")
    ap.add_argument("--backups", default="D:/FL27-backups")
    a = ap.parse_args()
    w = World(a.root)
    modules = Path(a.modules)
    catalogue_path = modules / "fl26cups.txt"
    before = (len(w.comp) // M.COMP, len(w.regs) // M.REG)

    if a.catalogue_only:
        rows = build_catalogue(w, catalogue_path.read_text(encoding="utf-8"))
        print("catalogo: %d filas" % len(rows))
        if a.apply:
            backup = Path(a.backups) / ("catalogo-copas-" + time.strftime("%Y%m%d-%H%M%S"))
            backup.mkdir(parents=True)
            shutil.copy2(catalogue_path, backup / "fl26cups.txt")
            write_catalogue(catalogue_path, rows)
            print("escrito. respaldo:", backup)
        return

    for cup in NEW_CUPS:
        if w.find_code(cup["code"]) is None:
            cid, rid = create_cup(w, cup)
            print("nueva: %s cid=%d reg=%d" % (cup["name"], cid, rid))
        else:
            print("ya existe:", cup["name"])
    renamed = sum(rename_cup(w, code, name) for code, name in RENAMES.items())
    old_catalogue = catalogue_path.read_text(encoding="utf-8") if catalogue_path.exists() else ""
    rows = build_catalogue(w, old_catalogue)
    after = (len(w.comp) // M.COMP, len(w.regs) // M.REG)
    print("competiciones %d -> %d, regulaciones %d -> %d (libres %d)" %
          (before[0], after[0], before[1], after[1], 4096 - after[1]))
    print("copas renombradas: %d de %d; catalogo: %d filas" % (renamed, len(RENAMES), len(rows)))

    if not a.apply:
        count, missing = copy_emblems(w, False)
        print("emblemas por copiar: %d; fuentes ausentes: %s" % (count, missing))
        print("simulacion: no se ha escrito nada")
        return

    backup = Path(a.backups) / ("copas-pendientes-" + time.strftime("%Y%m%d-%H%M%S"))
    backup.mkdir(parents=True)
    for path, label in ((w.db / "Competition.bin", "Competition.bin"),
                        (w.db / "CompetitionRegulation.bin", "CompetitionRegulation.bin"),
                        (w.root / "fl26world.txt", "fl26world.txt"),
                        (modules / "fl26world.txt", "modules-fl26world.txt"),
                        (catalogue_path, "fl26cups.txt")):
        if path.exists():
            shutil.copy2(path, backup / label)
    (w.db / "Competition.bin").write_bytes(pesdb.wesys_pack(bytes(w.comp)))
    (w.db / "CompetitionRegulation.bin").write_bytes(pesdb.wesys_pack(bytes(w.regs)))
    text = w.eol.join(w.lines) + w.eol
    (w.root / "fl26world.txt").write_bytes(text.encode("utf-8"))
    if (modules / "fl26world.txt").exists():
        (modules / "fl26world.txt").write_bytes(text.encode("utf-8"))
    write_catalogue(catalogue_path, rows)
    count, missing = copy_emblems(w, True)
    print("emblemas copiados: %d; fuentes ausentes: %s" % (count, missing))

    check = World(a.root)
    assert check.comp == w.comp and check.regs == w.regs and check.lines == w.lines, "round-trip"
    print("round-trip correcto. respaldo:", backup)


if __name__ == "__main__":
    main()
