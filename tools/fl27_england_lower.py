# -*- coding: utf-8 -*-
"""England tiers 8-11 as present-only leagues (no promotion/relegation).

    python tools/fl27_england_lower.py <game dir> <stage dir> [base stage dir]

Creates, on top of the given base world (the installed Fusion world, or a
staged one from tools/fl27_brasil_cups.py), the English divisions below
tier 7 as standalone leagues: tier 8 (Step 4, 8 divisions), tier 9 (Step 5,
16), tier 10 (Step 6, 15) and tier 11 (the feeder leagues of the English
pyramid, 46). They carry no `above`, no promote/demote and no group set, so
nothing moves between them or into tier 7: they are there to be listed and
played, like the deepest Spanish groups.

The FA's 2026-27 allocations list the real clubs, but their team records do
not exist in this world's Team.bin (0 of ~994 parsed allocation names among
the teams without a league), so the fields are filled with team records
that exist in Team.bin and belong to no competition yet (ids >= 10000,
mostly clubs of other packs merged into Fusion). Sizes: 22/20/20/5.

Stage only: writes <stage>/modules/fl26world.txt, <stage>/fusion/
fl26world.txt and <stage>/pesdb/*.bin.
"""
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mkleague as M
from fl27_cupmode_big import PESDB, WORLD, comp_clubs, pesdb, reg_cids

T8 = ["Isthmian League South Central", "Isthmian League North", "Isthmian League South East",
      "Northern Premier League East", "Northern Premier League West", "Northern Premier League Midlands",
      "Southern League Central", "Southern League South"]
T9 = ["Combined Counties League Premier Division North", "Combined Counties League Premier Division South",
      "Eastern Counties League Premier Division", "Hellenic League Premier Division",
      "Midland League Premier Division", "North West Counties League Premier Division",
      "Northern Counties East League Premier Division", "Northern League Division One",
      "South West Peninsula League Premier Division East", "South West Peninsula League Premier Division West",
      "Southern Counties East League Premier Division", "Spartan South Midlands League Premier Division",
      "United Counties League Premier Division North", "United Counties League Premier Division South",
      "Wessex League Premier Division", "West Midlands Regional League Premier Division"]
T10 = ["Combined Counties League Division One", "Eastern Counties League Division One",
       "Eastern Senior League", "Hellenic League Division One", "Midland League Division One",
       "North West Counties League Division One North", "North West Counties League First Division South",
       "Northern Counties East League Division One", "Northern League Division Two",
       "Southern Counties East League Division One", "Spartan South Midlands League Division One",
       "United Counties League Division One", "Wessex League Division One",
       "South West Peninsula League Division One East", "South West Peninsula League Division One West"]
T11 = [
 "Anglian Combination Premier Division",
 "Bedfordshire County League Premier Division",
 "Cambridgeshire County League Premier Division",
 "Central Midlands League Premier Division North",
 "Central Midlands League Premier Division South",
 "Cheshire League Premier Division",
 "Devon Football League North East Division",
 "Devon Football League South West Division",
 "Dorset Premier League",
 "Essex Suffolk Border League Premier Division",
 "Essex Olympian League Premier Division",
 "Gloucestershire County League",
 "Hampshire Premier League Senior Division",
 "Hertfordshire Senior County League Premier Division",
 "Humber Premier League Premier Division",
 "Kent County League Premier Division",
 "Leicestershire Senior League Premier Division",
 "Lincolnshire League",
 "Liverpool Premier League Premier Division",
 "Manchester League Premier Division",
 "Middlesex County League Premier Division",
 "Midland League Division Two",
 "North Riding League Premier Division",
 "Northamptonshire Combination League Premier Division",
 "Northern Alliance Premier Division",
 "Nottinghamshire Senior League Senior Division",
 "Oxfordshire Senior League Premier Division",
 "Peterborough District League Premier Division",
 "Sheffield Hallamshire County Senior League Premier Division",
 "Somerset County League Premier Division",
 "Southern Combination League Division Two East",
 "Spartan South Midlands League Division Two",
 "St Piran League East Division",
 "St Piran League West Division",
 "Staffordshire County Senior League Premier Division",
 "Suffolk Ipswich League Senior Division",
 "Surrey Elite Intermediate League",
 "Thames Valley Premier League Premier Division",
 "Wearside League",
 "West Cheshire League Division One",
 "West Lancashire League Premier Division",
 "League Division One",
 "West Yorkshire League Premier Division",
 "Wiltshire Senior League Premier Division",
 "York League Premier Division",
 "Yorkshire Amateur League Supreme Division"
]
SIZES = {8: 22, 9: 20, 10: 20, 11: 5}
PLAN = [(8, n) for n in T8] + [(9, n) for n in T9] + [(10, n) for n in T10] + [(11, n) for n in T11]
TEMPLATE_REG = 1629


def main(argv):
    game = Path(argv[1])
    out = Path(argv[2])
    base = Path(argv[3]) if len(argv) > 3 else None
    fusedb = game / PESDB
    pesdb_dir = base / "pesdb" if base else fusedb
    sources = {
        "modules": (base / "modules" / "fl26world.txt") if base else (game / WORLD),
        "fusion": (base / "fusion" / "fl26world.txt") if base else (fusedb.parents[2] / "fl26world.txt"),
    }
    comp = bytearray(pesdb.wesys_unpack((pesdb_dir / "Competition.bin").read_bytes()))
    regs = bytearray(pesdb.wesys_unpack((pesdb_dir / "CompetitionRegulation.bin").read_bytes()))
    ent = bytearray(pesdb.wesys_unpack((pesdb_dir / "CompetitionEntry.bin").read_bytes()))
    cids = reg_cids(bytes(regs))
    clubs = comp_clubs(bytes(ent))
    assigned = {t for v in clubs.values() for t in v}
    traw = pesdb.wesys_unpack((fusedb / "Team.bin").read_bytes())
    pool = sorted({struct.unpack_from("<I", traw, i + 8)[0]
                   for i in range(0, len(traw), 1532)} - assigned)
    pool = [t for t in pool if t >= 10000]
    need = sum(SIZES[t] for t, _ in PLAN)
    if len(pool) < need:
        raise ValueError("only %d unassigned teams, %d needed" % (len(pool), need))
    worlds = {}
    for name, path in sources.items():
        raw = path.read_bytes()
        worlds[name] = (raw, raw.decode("utf-8").splitlines())
    used_regs = set(cids)
    for line in worlds["modules"][1]:
        m = re.match(r"ccup (\d+) ko=\d+ groups=(\d+)", line)
        if m:
            master, groups = int(m.group(1)), int(m.group(2))
            for g in range(groups):
                used_regs.add(master + 1024 * (g + 1))
    used_slots = set()
    for lines in (w[1] for w in worlds.values()):
        for line in lines:
            m = re.match(r"league (\d+) .* slot=(\d+)", line)
            if m:
                used_slots.add(int(m.group(2)))
    slot = max(used_slots) + 1
    top = max(cids.values())
    free_cids = list(range(top + 1, top + 1 + len(PLAN)))
    co = {M.comp_cid(comp, i): i for i in range(0, len(comp), M.COMP)}
    ro = {struct.unpack_from("<H", regs, i + 2)[0]: i for i in range(0, len(regs), M.REG)}
    if len(regs) // M.REG + len(PLAN) > 5200:
        raise ValueError("regulation rows would pass 5200")
    tcomp = co[cids[TEMPLATE_REG]]
    treg = ro[TEMPLATE_REG]
    rowid = max(r[1] for r in struct.iter_unpack("<III", bytes(ent))) + 1
    rid = 36000
    pos = 0
    made = []
    for tier, name in PLAN:
        while rid in used_regs:
            rid += 1
        cid = free_cids.pop(0)
        size = SIZES[tier]
        teams = pool[pos:pos + size]
        pos += size
        crow = comp[tcomp:tcomp + M.COMP]
        crow[M.CID_OFF], crow[M.CID_HI] = cid & 255, cid >> 8
        crow[M.REGION_OFF] = 2
        M.put(crow, M.CODE_OFF, "ENGL%d_%02d" % (tier, len(made)), M.COMP - M.CODE_OFF)
        comp += crow
        rrow = regs[treg:treg + M.REG]
        struct.pack_into("<HHH", rrow, 0, 0, rid, 0)
        rrow[M.R_TEAMS] = size
        M.put_names(rrow, 0, name)
        rrow[M.R_CID], rrow[M.R_CID_HI] = cid & 255, cid >> 8
        regs += rrow
        cids[rid] = cid
        used_regs.add(rid)
        for s, team in enumerate(teams, 1):
            ent += pesdb.entry_pack(team, rowid, cid, s)
            rowid += 1
        clubs[cid] = teams
        made.append((rid, cid, slot, tier, name, size))
        slot += 1
        rid += 1
    if reg_cids(bytes(regs)) != cids or comp_clubs(bytes(ent)) != clubs:
        raise ValueError("round-trip failed")
    for name, (raw, lines) in worlds.items():
        for rid_, cid, slot_, tier, lname, size in made:
            lines.append("league %d cid=%d region=2 country=204 conf=2 slot=%d tier=%d promote=0 demote=0 clubs=%d legs=2 name=%s"
                         % (rid_, cid, slot_, tier, size, lname))
            lines.append("rcal %d 219 114 0 0 32 80" % rid_)
        sep = "\r\n" if b"\r\n" in raw else "\n"
        folder = out / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "fl26world.txt").write_bytes((sep.join(lines) + sep).encode("utf-8"))
    folder = out / "pesdb"
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in (("Competition.bin", comp), ("CompetitionRegulation.bin", regs), ("CompetitionEntry.bin", ent)):
        (folder / name).write_bytes(pesdb.wesys_pack(bytes(data)))
    print("England 8-11:", len(made), "leagues,", pos, "teams;",
          "comps", len(comp) // M.COMP, "regs", len(regs) // M.REG, "entries", len(ent) // 12)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))