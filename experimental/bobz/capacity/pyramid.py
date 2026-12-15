"""Run from the patched FL Mod Studio checkout. Write to a NEW world only."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path.cwd() / "tools"))
import mkleague as m
import fl26world as world
from records import index, primeiro_par_livre
from formato import read_world

base, out, league, cup = sys.argv[1:]
base, out = Path(base), Path(out)
# Replace these synthetic identifiers with free keys and your own ordered fields.
upper = list(range(99001, 99009))
lower = list(range(99009, 99017))
region, country = 60, 411
if out.exists():
    raise SystemExit("Choose a new output directory")
if len(set(upper + lower)) != 16:
    raise SystemExit("Overlapping divisions")
if not set(upper + lower) <= index(base / "Team.bin", "Team").keys():
    raise SystemExit("Unknown participant")
for table, reserved in (("Competition", {1201, 1202, 1203}),
                        ("CompetitionRegulation", {801, 802, 803})):
    occupied = reserved.intersection(index(base / (table + ".bin"), table))
    if occupied:
        raise SystemExit("Occupied " + table + " keys: " + str(sorted(occupied)))
m.CID_WIDE = True
comp, regs, ents = (m.load(base, n + ".bin") for n in
                    ("Competition", "CompetitionRegulation", "CompetitionEntry"))
before = len(regs)
for cid, rid, tier, field in [(1201, 801, 1, upper), (1202, 802, 2, lower)]:
    m.add_league(comp, regs, ents, cid, rid, m.enc_region(region),
                 "Aurora Division " + str(tier), "AURORA_D" + str(tier),
                 field, proto_code=league, tier=tier)
regs[before:before+2] = (802).to_bytes(2, "little")
m.add_league(comp, regs, ents, 1203, 803, m.enc_region(region),
             "Aurora Cup", "AURORA_CUP", upper + lower, proto_code=cup)
if [regs[before + k*m.REG + m.R_TYPE] for k in range(3)] != [4, 4, 3]:
    raise SystemExit("Use a regular league and knockout cup as templates")
out.mkdir()
m.write_tables(out, comp, regs, ents)
db = out / "common/etc/pesdb"
for n in ("Competition", "CompetitionRegulation", "CompetitionEntry"):
    rows = index(db / (n + ".bin"), n)
    if n == "CompetitionRegulation":
        print("Next independent regulation pair", primeiro_par_livre(rows))
leagues, splits = world.from_tables(str(out), str(base))
if {x["id"] for x in leagues} != {801, 802}:
    raise SystemExit("Unexpected phases. Check the league template")
for row in leagues:
    row["country"] = country
    if row["id"] == 802 and row.get("above") != 801:
        raise SystemExit("Lower division is disconnected")
target = out / "fl26world.txt"
world.write_world(str(target), out.name, leagues, splits)
print(read_world(target)[:2])
