# -*- coding: utf-8 -*-
"""Selection teams take the name of their league (the folder row): a one-team league of the
selection groups 6-13 and its team must read the same, so the Spanish team name (+0x9E) is set
to the league's name when it differs (Aymara, Sao Paulo ... carried 'Bolivia', the country).

    python tools/fl27_selection_names.py --root <livecpk world> [--apply]
"""

import argparse
import collections
import re
import shutil
import struct
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_menu_regroup as R
import pesdb

SELG = {6, 7, 8, 9, 10, 12, 13}


def nz(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    lines, lg = R.parse(root / "fl26world.txt")
    cg = next(l for l in lines if l.startswith("confgroups "))
    slots = {int(x): int(y) for x, y in re.findall(r"(\d+):(\d+)", re.search(r"\bslots=(\S*)", cg).group(1))}
    db = root / "common/etc/pesdb"
    raw = bytearray(pesdb.wesys_unpack((db / "Team.bin").read_bytes()))
    assert pesdb.wesys_pack(bytes(raw)) == (db / "Team.bin").read_bytes()
    off = {struct.unpack_from("<I", raw, o + 8)[0]: o for o in range(0, len(raw), 1532)}
    ents = collections.defaultdict(list)
    for e in pesdb.entry_rows(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())):
        ents[e["comp"]].append(e["team"])
    todo = []
    for d in lg:
        if slots.get(d["slot"]) in SELG and d["clubs"] == 1:
            for t in ents[d["cid"]]:
                o = off[t]
                es = bytes(raw[o + 0x9E:o + 0x9E + 70]).split(b"\0")[0].decode("utf-8", "replace")
                if nz(es) != nz(d["name"]):
                    todo.append((t, o, es, d["name"]))
    for t, o, es, name in todo[:40]:
        print(t, repr(es), "->", repr(name))
    print("a corregir:", len(todo))
    if not a.apply or not todo:
        return
    bak = Path("D:/FL27-backups/selection-names-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    shutil.copy2(db / "Team.bin", bak / "Team.bin")
    for t, o, es, name in todo:
        enc = name.encode("utf-8")[:69]
        raw[o + 0x9E:o + 0x9E + 70] = enc + b"\0" * (70 - len(enc))
    (db / "Team.bin").write_bytes(pesdb.wesys_pack(bytes(raw)))
    print("hecho. respaldo:", bak)


if __name__ == "__main__":
    main()
