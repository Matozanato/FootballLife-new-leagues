# -*- coding: utf-8 -*-
"""Short names for the new English leagues, and an optional confgroups trace.

    python tools/fl27_england_names.py <game dir> <stage dir> [--trace]

The 85 leagues of tiers 8-11 carry the full competition names and Select
Team cuts them ("Combined Counties League Premier Division North"). This
rewrites the `name=` of their world lines and the name slots of their
regulation rows to short forms that fit the list ("Combined Counties N").
With --trace it also adds `trace=1` to the confgroups line, so the module
writes what slot went to which country to modules\\fl26confgroups-trace.txt
on the next boot (useful when a league does not show up).
"""

import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mkleague as M
from fl27_cupmode_big import PESDB, WORLD, pesdb

M.CID_WIDE = True
M.CID_LIMIT = 65536

SHORT = {
    "Isthmian League South Central": "Isthmian South Central",
    "Isthmian League North": "Isthmian North",
    "Isthmian League South East": "Isthmian South East",
    "Northern Premier League East": "NPL East",
    "Northern Premier League West": "NPL West",
    "Northern Premier League Midlands": "NPL Midlands",
    "Southern League Central": "Southern Central",
    "Southern League South": "Southern South",
    "Combined Counties League Premier Division North": "Combined Counties North",
    "Combined Counties League Premier Division South": "Combined Counties South",
    "Eastern Counties League Premier Division": "Eastern Counties",
    "Hellenic League Premier Division": "Hellenic Premier",
    "Midland League Premier Division": "Midland Premier",
    "North West Counties League Premier Division": "North West Counties",
    "Northern Counties East League Premier Division": "Northern Counties East",
    "Northern League Division One": "Northern League One",
    "South West Peninsula League Premier Division East": "SW Peninsula East",
    "South West Peninsula League Premier Division West": "SW Peninsula West",
    "Southern Counties East League Premier Division": "Southern Counties East",
    "Spartan South Midlands League Premier Division": "Spartan South Midlands",
    "United Counties League Premier Division North": "United Counties North",
    "United Counties League Premier Division South": "United Counties South",
    "Wessex League Premier Division": "Wessex Premier",
    "West Midlands Regional League Premier Division": "West Midlands",
    "Combined Counties League Division One": "Combined Counties Div 1",
    "Eastern Counties League Division One": "Eastern Counties Div 1",
    "Eastern Senior League": "Eastern Senior",
    "Hellenic League Division One": "Hellenic Div 1",
    "Midland League Division One": "Midland Div 1",
    "North West Counties League Division One North": "North West Counties N",
    "North West Counties League First Division South": "North West Counties S",
    "Northern Counties East League Division One": "Northern Counties East 1",
    "Northern League Division Two": "Northern League Two",
    "Southern Counties East League Division One": "Southern Counties East 1",
    "Spartan South Midlands League Division One": "Spartan South Midlands 1",
    "United Counties League Division One": "United Counties Div 1",
    "Wessex League Division One": "Wessex Div 1",
    "South West Peninsula League Division One East": "SW Peninsula Div 1 E",
    "South West Peninsula League Division One West": "SW Peninsula Div 1 W",
    "Anglian Combination Premier Division": "Anglian Combination",
    "Bedfordshire County League Premier Division": "Bedfordshire County",
    "Cambridgeshire County League Premier Division": "Cambridgeshire County",
    "Central Midlands League Premier Division North": "Central Midlands North",
    "Central Midlands League Premier Division South": "Central Midlands South",
    "Cheshire League Premier Division": "Cheshire",
    "Devon Football League North East Division": "Devon North East",
    "Devon Football League South West Division": "Devon South West",
    "Dorset Premier League": "Dorset Premier",
    "Essex Suffolk Border League Premier Division": "Essex Suffolk Border",
    "Essex Olympian League Premier Division": "Essex Olympian",
    "Gloucestershire County League": "Gloucestershire",
    "Hampshire Premier League Senior Division": "Hampshire Premier",
    "Hertfordshire Senior County League Premier Division": "Hertfordshire Senior",
    "Humber Premier League Premier Division": "Humber Premier",
    "Kent County League Premier Division": "Kent County",
    "Leicestershire Senior League Premier Division": "Leicestershire Senior",
    "Lincolnshire League": "Lincolnshire",
    "Liverpool Premier League Premier Division": "Liverpool Premier",
    "Manchester League Premier Division": "Manchester",
    "Middlesex County League Premier Division": "Middlesex County",
    "Midland League Division Two": "Midland Two",
    "North Riding League Premier Division": "North Riding",
    "Northamptonshire Combination League Premier Division": "Northamptonshire Comb",
    "Northern Alliance Premier Division": "Northern Alliance",
    "Nottinghamshire Senior League Senior Division": "Nottinghamshire Senior",
    "Oxfordshire Senior League Premier Division": "Oxfordshire Senior",
    "Peterborough District League Premier Division": "Peterborough District",
    "Sheffield Hallamshire County Senior League Premier Division": "Sheffield Hallamshire",
    "Somerset County League Premier Division": "Somerset County",
    "Southern Combination League Division Two East": "Southern Combination E",
    "Spartan South Midlands League Division Two": "Spartan South Midlands 2",
    "St Piran League East Division": "St Piran East",
    "St Piran League West Division": "St Piran West",
    "Staffordshire County Senior League Premier Division": "Staffordshire Senior",
    "Suffolk Ipswich League Senior Division": "Suffolk Ipswich",
    "Surrey Elite Intermediate League": "Surrey Elite",
    "Thames Valley Premier League Premier Division": "Thames Valley",
    "Wearside League": "Wearside",
    "West Cheshire League Division One": "West Cheshire One",
    "West Lancashire League Premier Division": "West Lancashire",
    "League Division One": "County Division One",
    "West Yorkshire League Premier Division": "West Yorkshire",
    "Wiltshire Senior League Premier Division": "Wiltshire Senior",
    "York League Premier Division": "York Premier",
    "Yorkshire Amateur League Supreme Division": "Yorkshire Amateur",
}


def main(argv):
    game, out = Path(argv[1]), Path(argv[2])
    trace = "--trace" in argv
    db = game / PESDB
    regs = bytearray(
        pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    )
    reg_off = {
        int.from_bytes(regs[i + 2 : i + 4], "little"): i
        for i in range(0, len(regs), M.REG)
    }
    renamed = 0
    for name, rel in (
        ("modules", WORLD),
        ("fusion", "SiderAddons/livecpk/_FL26Fusion/fl26world.txt"),
    ):
        raw = (game / rel).read_bytes()
        lines = raw.decode("utf-8").splitlines()
        for i, line in enumerate(lines):
            m = re.match(r"league (\d+) cid=\d+ .*country=204 .*tier=(\d+) ", line)
            if not m or not 8 <= int(m.group(2)) <= 11:
                continue
            reg = int(m.group(1))
            old = re.search(r"name=(.*)$", line).group(1)
            new = SHORT.get(old)
            if not new:
                raise ValueError("no short name for %r" % old)
            lines[i] = line[: line.index("name=")] + "name=" + new
            pos = reg_off[reg]
            M.put_names(regs, pos, new)
            renamed += 1
        if trace:
            k = next(j for j, l in enumerate(lines) if l.startswith("confgroups "))
            if "trace=" not in lines[k]:
                lines[k] += " trace=1"
        sep = "\r\n" if b"\r\n" in raw else "\n"
        folder = out / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "fl26world.txt").write_bytes((sep.join(lines) + sep).encode("utf-8"))
    if renamed != 170:
        raise ValueError("renamed %d lines, expected 170 (85 x 2 worlds)" % renamed)
    folder = out / "pesdb"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "CompetitionRegulation.bin").write_bytes(pesdb.wesys_pack(bytes(regs)))
    longest = max(len(v) for v in SHORT.values())
    print(
        "renamed %d world lines, %d regulation rows; longest new name %d"
        % (renamed, len(SHORT), longest)
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
