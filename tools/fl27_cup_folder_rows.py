"""Nodos de carpeta para el menu de copas: tres raices, los paises o confederaciones y las cinco
edades. Escribe fl26cupfolds.txt y crea una competicion y una regulacion por nodo (el menu muestra
el nombre de la regulacion, como en una copa)."""

import argparse
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_fifa_cups as f
import mkleague as M
import pesdb

FIRST = 4200
AGES = ["Mayores", "Sub 23", "Sub 20", "Sub 17", "Sub 15"]


def rows(raw, size):
    return [bytearray(raw[i : i + size]) for i in range(0, len(raw), size)]


def rid(r):
    return int.from_bytes(r[2:4], "little")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game", type=Path)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    mods = a.game / "SiderAddons/modules"
    db = a.game / "SiderAddons/livecpk/_FL26Fusion/common/etc/pesdb"
    M.CID_WIDE = True
    M.CID_LIMIT = 65536
    packed = {}

    def read(name):
        packed[name] = (db / (name + ".bin")).read_bytes()
        return rows(pesdb.wesys_unpack(packed[name]), pesdb.REC[name])

    comps, regs = read("Competition"), read("CompetitionRegulation")
    used_c = {M.comp_cid(c) for c in comps}
    used_r = {rid(r) for r in regs}
    cats = []
    for line in (
        (mods / "fl26cupfolders.txt")
        .read_text(encoding="utf8", errors="replace")
        .splitlines()
    ):
        p = line.split("|")
        if len(p) == 7 and p[0].startswith("folder "):
            cats.append((p[0][7:], p[1], p[2], p[4], p[5], p[6]))
    roots = []
    subs = {}
    for root, sub, age, cid, reg, _n in cats:
        if root not in roots:
            roots.append(root)
        subs.setdefault(root, [])
        if sub not in subs[root]:
            subs[root].append(sub)
    nodes, nid = [], FIRST

    def new_node(kind, key, label, parent=0, depth=1):
        nonlocal nid
        while nid in used_c or nid in used_r:
            nid += 1
        nodes.append((kind, key, label, parent, depth, nid))
        nid += 1
        return nodes[-1][5]

    root_ids = {}
    for r in roots:
        root_ids[r] = new_node(1, r, r, 0, 1)
    for r in roots:
        for s in subs[r]:
            new_node(2, s, s, root_ids[r], 2)
    age_ids = {}
    for ag in AGES:
        age_ids[ag] = new_node(3, ag, ag, 0, 3)
    lines = ["folds %d %d" % (len(nodes), 0)]
    for kind, key, label, parent, depth, nid in nodes:
        lines.append("node %d %d %d %d %s" % (nid, kind, parent, depth, label))
    print(
        "nodos", len(nodes), "raices", roots, "subs", {r: len(subs[r]) for r in roots}
    )
    if not a.apply:
        print("\n".join(lines[:6]))
        return
    for kind, key, label, parent, depth, nid in nodes:
        comp = bytearray(M.REC if False else 36)
        comp[8:12] = (nid & 0xFFFF).to_bytes(2, "little") + b"\0\0"
        comp[0x0A] = nid >> 16
        M.put(comp, 8, "FL_FOLDER", 28)
        comps.append(comp)
        reg = bytearray(2352)
        struct.pack_into("<H", reg, 2, nid)
        flags = 2 << 9
        struct.pack_into("<I", reg, 16, flags)
        M.set_reg_cid(reg, nid)
        reg[11] = 2
        M.put_names(reg, 0, label)
        regs.append(reg)
    for name, recs in (("Competition", comps), ("CompetitionRegulation", regs)):
        raw = b"".join(recs)
        blob = pesdb.wesys_pack(raw, packed[name][:3])
        (db / (name + ".bin")).write_bytes(blob)
    (mods / "fl26cupfolds.txt").write_text("\n".join(lines) + "\n", encoding="utf8")
    print("escrito", mods / "fl26cupfolds.txt")


if __name__ == "__main__":
    main()
