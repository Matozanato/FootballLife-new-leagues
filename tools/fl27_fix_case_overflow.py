# -*- coding: utf-8 -*-
"""Undo the overflow of the first fl27_case_names run: it wrote 70 bytes per name field, but some
fields are shorter, so it ran over the team abbreviation at +0x372 (36 teams with 4+ bytes abort the
game in strcpy_s) and possibly over Country.bin neighbours.

    python tools/fl27_fix_case_overflow.py --root <livecpk world> --backup <case-names backup> [--apply]

For each selection team the run rewrote, bytes +0x170..+0x472 come back from the backup; Country.bin
comes back whole. The capitals are then rewritten in place: never past the old string's own bytes.
"""

import argparse
import collections
import re
import shutil
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_menu_regroup as R
import pesdb
from fl27_case_names import LANG, SELG, is_caps, smart

LO, HI = 0x170, 0x472


def unpack(p):
    return bytearray(pesdb.wesys_unpack(p.read_bytes()))


def offsets(r):
    return {struct.unpack_from("<I", r, o + 8)[0]: o for o in range(0, len(r), 1532)}


def abbr(r, o):
    return bytes(r[o + 0x372:o + 0x37C]).split(b"\0")[0]


def inplace(buf, off):
    end = buf.find(b"\0", off)
    old = bytes(buf[off:end])
    s = old.decode("utf-8", "replace")
    if not is_caps(s):
        return 0
    new = smart(s).encode("utf-8")
    if new == old or len(new) > len(old):
        return 0
    buf[off:end] = new + b"\0" * (len(old) - len(new))
    return 1


def selection_teams(world, db):
    lines, lg = R.parse(world)
    cg = next(l for l in lines if l.startswith("confgroups "))
    slots = {int(x): int(y) for x, y in re.findall(r"(\d+):(\d+)", re.search(r"\bslots=(\S*)", cg).group(1))}
    ents = collections.defaultdict(list)
    for e in pesdb.entry_rows(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())):
        ents[e["comp"]].append(e["team"])
    return sorted({t for d in lg if slots.get(d["slot"]) in SELG and d["clubs"] == 1 for t in ents[d["cid"]]})


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--backup", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    db = Path(a.root) / "common/etc/pesdb"
    bk = Path(a.backup)
    cur, old = unpack(db / "Team.bin"), unpack(bk / "Team.bin")
    co, oo = offsets(cur), offsets(old)
    hit = [t for t in selection_teams(bk / "fl26world.txt", db) if t in co and t in oo]
    cased = 0
    for t in hit:
        o = co[t]
        cur[o + LO:o + HI] = old[oo[t] + LO:oo[t] + HI]
        cased += sum(inplace(cur, o + f) for f in LANG)
    cb = unpack(bk / "Country.bin")
    cc = sum(inplace(cb, i + f) for i in range(0, len(cb), 1420) for f in range(148, 1351, 70))
    long_abbr = [t for t, o in co.items() if len(abbr(cur, o)) > 3]
    print("equipos restaurados:", len(hit), "campos recapitalizados:", cased, "| Country.bin:", cc,
          "| abreviaturas de 4+ bytes tras arreglar:", len(long_abbr))
    if not a.apply:
        return
    if long_abbr:
        sys.exit("quedan abreviaturas largas: nada escrito")
    stamp = Path("D:/FL27-backups/case-overflow-fix-" + time.strftime("%Y%m%d-%H%M%S"))
    stamp.mkdir(parents=True)
    for n in ("Team.bin", "Country.bin"):
        shutil.copy2(db / n, stamp / n)
    (db / "Team.bin").write_bytes(pesdb.wesys_pack(bytes(cur)))
    (db / "Country.bin").write_bytes(pesdb.wesys_pack(bytes(cb)))
    print("hecho. respaldo:", stamp)


if __name__ == "__main__":
    main()
