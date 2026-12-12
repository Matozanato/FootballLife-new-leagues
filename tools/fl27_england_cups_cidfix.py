# -*- coding: utf-8 -*-
"""Give the English cups catalog-valid competition ids (< 4095).

    python tools/fl27_england_cups_cidfix.py <game dir> <stage dir>

The cups built by tools/fl27_england_cups.py took master cids 4252+ (after
the largest in the world). The Cup-mode folder catalog (fl26cups.txt read
by fl26cup.lua) rejects any cid > 4095, and load_folders in
fl26cupfolders.h rejects the whole folders file when its count differs
from the catalog - so those lines broke every cup folder. This stage
remaps the four master cids onto free ids below 4096 (1198..1195), in the
tthree pesdb tables and in fl26cupmode.txt / fl26cupconf.txt, and appends
the missing registrations: catalog rows in fl26cups.txt and folder lines
in fl26cupfolders.txt. Validate the stage with tools/fl27_cup_classify.py
(pointed at <stage>/modules) before deploying.
"""
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mkleague as M
from fl27_cupmode_big import PESDB, WORLD, comp_clubs, pesdb, reg_cids

M.CID_WIDE = True
M.CID_LIMIT = 65536

REMAP = {4252: 1198, 4254: 1197, 4256: 1196, 4258: 1195}
CUPS = [  # master reg, ko reg, old cid, name, slot-source tier (0 = 365/366)
    (36085, 36086, 4252, "EFL Trophy", 0),
    (36087, 36088, 4254, "FA Trophy", 8),
    (36089, 36090, 4256, "FA Vase", 9),
    (36091, 36092, 4258, "FA National League System Cup", 11),
]


def tier_regs(lines, tier):
    return [int(m.group(1)) for l in lines
            for m in [re.match(r"league (\d+) .*country=204 .*tier=%d " % tier, l)] if m]


def slot_of(lines, reg):
    line = next(l for l in lines if l.startswith("league %d " % reg))
    return int(re.search(r"slot=(\d+)", line).group(1))


def main(argv):
    game = Path(argv[1])
    out = Path(argv[2])
    db = game / PESDB
    mods = game / "SiderAddons/modules"
    comp = bytearray(pesdb.wesys_unpack((db / "Competition.bin").read_bytes()))
    regs = bytearray(pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes()))
    ent = bytearray(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes()))
    cids = reg_cids(bytes(regs))
    used = set(cids.values())
    for old, new in REMAP.items():
        if old not in used or new in used:
            raise ValueError("remap %d->%d: source %s target %s" % (old, new, old in used, new in used))
    for i in range(0, len(comp), M.COMP):
        cid = M.comp_cid(comp, i)
        if cid in REMAP:
            M.set_comp_cid(comp, REMAP[cid], i)
    for i in range(0, len(regs), M.REG):
        cid = M.reg_cid(regs, i)
        if cid in REMAP:
            M.set_reg_cid(regs, REMAP[cid], i)
    rows = []
    for team, rowid, cs in struct.iter_unpack("<III", bytes(ent)):
        cid = (cs & 0xff) | (cs >> 24) << 8
        slot = (cs >> 8) & 0xffff
        rows.append(pesdb.entry_pack(team, rowid, REMAP.get(cid, cid), slot))
    ent = bytearray(b"".join(rows))
    cids2 = reg_cids(bytes(regs))
    clubs2 = comp_clubs(bytes(ent))
    for _m, _k, old, _n, _t in CUPS:
        if REMAP[old] not in clubs2 or len(clubs2[REMAP[old]]) != 48:
            raise ValueError("field lost for cid %d" % REMAP[old])
    lines = (game / WORLD).read_text(encoding="utf-8").splitlines()
    texts = {}
    for fname in ("fl26cupmode.txt", "fl26cupconf.txt", "fl26cupfolders.txt", "fl26cups.txt"):
        raw = (mods / fname).read_bytes()
        sep = "\r\n" if b"\r\n" in raw else "\n"
        texts[fname] = [raw.decode("utf-8").rstrip("\r\n"), sep]
    for master, ko, old, name, tier in CUPS:
        new = REMAP[old]
        src = [365, 366] if tier == 0 else tier_regs(lines, tier)
        texts["fl26cupmode.txt"][0] += texts["fl26cupmode.txt"][1] + "cup %d %d 9 10 8 %d" % (master, ko, new)
        texts["fl26cupconf.txt"][0] += texts["fl26cupconf.txt"][1] + "%d 0 %s" % (new, ",".join(str(slot_of(lines, r)) for r in src))
        texts["fl26cupfolders.txt"][0] += texts["fl26cupfolders.txt"][1] + "folder Nacional|Inglaterra|Mayores|Copa|%d|%d|%s" % (new, master, name)
        texts["fl26cups.txt"][0] += texts["fl26cups.txt"][1] + "cup %d %d name=%s" % (new, master, name)
    (out / "pesdb").mkdir(parents=True, exist_ok=True)
    for name, data in (("Competition.bin", comp), ("CompetitionRegulation.bin", regs), ("CompetitionEntry.bin", ent)):
        (out / "pesdb" / name).write_bytes(pesdb.wesys_pack(bytes(data)))
    (out / "modules").mkdir(parents=True, exist_ok=True)
    for fname, (text, sep) in texts.items():
        (out / "modules" / fname).write_bytes((text + sep).encode("utf-8"))
    print("cidfix staged:", REMAP)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))