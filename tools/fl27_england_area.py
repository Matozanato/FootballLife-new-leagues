# -*- coding: utf-8 -*-
"""Fix the area byte of the English tiers 8-11 competitions.

    python tools/fl27_england_area.py <game dir> <stage dir>

Competition row byte +3 is the area: region << 3 (England is region 2, so
0x10). tools/fl27_england_lower.py wrote the plain number (2), which reads
as area 0: those leagues had no area and Select Team did not place them
under England even with their slots registered. This copies the area of an
existing English competition (tier 7, regulation 1629) onto every England
competition of tiers 8-11 and checks it. Stage only.
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mkleague as M
from fl27_cupmode_big import PESDB, WORLD, pesdb, reg_cids

M.CID_WIDE = True
M.CID_LIMIT = 65536


def main(argv):
    game, out = Path(argv[1]), Path(argv[2])
    db = game / PESDB
    comp = bytearray(pesdb.wesys_unpack((db / "Competition.bin").read_bytes()))
    regs = pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    cids = reg_cids(regs)
    offsets = {M.comp_cid(comp, i): i for i in range(0, len(comp), M.COMP)}
    area = comp[offsets[cids[1629]] + M.REGION_OFF]
    print("England's area byte (1629): %d" % area)
    if not area:
        raise ValueError("the reference competition has no area")
    lines = (game / WORLD).read_text(encoding="utf-8").splitlines()
    targets = []
    for line in lines:
        m = re.match(r"league (\d+) cid=(\d+) .*country=204 .*tier=(\d+) ", line)
        if m and 8 <= int(m.group(3)) <= 11:
            targets.append((int(m.group(1)), int(m.group(2))))
    if len(targets) != 85:
        raise ValueError("expected 85 leagues, found %d" % len(targets))
    fixed = 0
    for _reg, cid in targets:
        pos = offsets[cid]
        if comp[pos + M.REGION_OFF] != area:
            comp[pos + M.REGION_OFF] = area
            fixed += 1
    for _reg, cid in targets:
        if comp[offsets[cid] + M.REGION_OFF] != area:
            raise ValueError("cid %d still wrong" % cid)
    folder = out / "pesdb"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "Competition.bin").write_bytes(pesdb.wesys_pack(bytes(comp)))
    print("fixed %d competition row(s); all 85 now at area %d" % (fixed, area))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
