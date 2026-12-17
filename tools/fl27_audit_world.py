import re, sys
from pathlib import Path

sys.path.insert(0, "tools")
from fl27_cupmode_big import PESDB, WORLD, comp_clubs, pesdb, reg_cids

if len(sys.argv) != 2:
    sys.exit("Uso: python tools/fl27_audit_world.py <directorio FL27>")
game = Path(sys.argv[1])
ls = (game / WORLD).read_text(encoding="utf-8").splitlines()
regs_raw = pesdb.wesys_unpack((game / PESDB / "CompetitionRegulation.bin").read_bytes())
reg_ids = reg_cids(regs_raw)
clubs = comp_clubs(
    pesdb.wesys_unpack((game / PESDB / "CompetitionEntry.bin").read_bytes())
)
L = {}
for line in ls:
    m = re.match(r"league (\d+) (.*)$", line)
    if m:
        d = {k: int(v) for k, v in re.findall(r"(\w+)=(-?\d+)", m.group(2))}
        d["name"] = m.group(2).split("name=")[-1]
        L[int(m.group(1))] = d

print("=== INTEGRIDAD DE LA CADENA (above contra mundo + pesdb) ===")
broken = []
for r, d in L.items():
    up = d.get("above")
    if up and up not in L and up not in reg_ids:
        broken.append((r, up))
print("leagues in world: %d | regulations in pesdb: %d" % (len(L), len(reg_ids)))
print("above targets missing from BOTH: %s" % broken)

print("\n=== INGLATERRA: divisiones absolutas (pesdb + mundo) ===")
eng_world = {
    t: [r for r, d in L.items() if d.get("country") == 204 and d.get("region") == 2
        and d.get("tier") == t]
    for t in range(1, 12)
}
for tier, rid in ((1, 17), (2, 79)):
    if rid not in L and clubs.get(reg_ids.get(rid)):
        eng_world[tier].append(rid)
for t, regs in eng_world.items():
    print("  tier %2d: %2d" % (t, len(regs)))
for t in range(8, 12):
    upper = set(eng_world[t - 1])
    lower = set(eng_world[t])
    linked = sum(L[r].get("above") in upper for r in lower)
    print("  tier %d -> %d: above %d/%d" % (t, t - 1, linked, len(lower)))
    for line in ls:
        match = re.match(r"gset (\d+) up=(\S+) low=(\S+)", line)
        if not match:
            continue
        up, low = [{int(field.split(":")[0]) for field in part.split(",")}
                   for part in match.groups()[1:]]
        if up & upper and low & lower:
            print("    gset %s: arriba %d/%d, abajo %d/%d" % (
                match[1], len(up & upper), len(upper), len(low & lower), len(lower)))
print("\n=== COPA DE INGLATERRA ===")
cups = [l for l in ls if re.match(r"ccup \d+ ", l)]
names = {re.search(r"name=(.*)$", l).group(1): l for l in cups}
for rid, label in ((23, "FA Cup"), (86, "Community Shield"), (272, "Carabao Cup")):
    print("  %-40s %s" % (label, "reg %d" % rid if rid in reg_ids else "FALTA"))
for want in (

    "EFL Trophy",
    "FA Trophy",
    "FA Vase",
    "FA National League System Cup",
    "National League Promotion Play-off",
    "National League North Prom. Play-off",
    "National League South Prom. Play-off",

):
    hit = [n for n in names if n.startswith(want)]
    print("  %-40s %s" % (want, "OK " + hit[0] if hit else "FALTA"))

print("\n=== COPA DE BRASIL ===")
for l in cups:
    if " national=1 " not in l and re.search(r" entry=675:", l):
        print(
            "  revisar origen (entry=675):",
            re.search(r"ccup (\d+)", l).group(1),
            re.search(r"name=(.*)$", l).group(1),
        )
br_states = [
    r for r, d in L.items() if d.get("country") == 146 and "Campeonato" in d["name"]
]
a1 = [r for r in br_states if L[r].get("tier") == 1]
a2 = [r for r in br_states if L[r].get("tier") == 2]
print(
    "  estatales A1: %d | A2: %d | A2 con above a A1: %d"
    % (len(a1), len(a2), sum(1 for r in a2 if L[r].get("above") in a1))
)
for l in cups:
    n = re.search(r"name=(.*)$", l).group(1)
    if re.match(
        r"^Copa (do Nordeste|Paulista|Rio|Mineiro|Verde|Sur-Sudeste|Fares|Acre|FGF)", n
    ):
        ent = re.search(r"entry=(\S+)", l)
        reg = [int(x.split(":")[0]) for x in ent.group(1).split(",")] if ent else []
        ok = sum(1 for x in set(reg) if x in br_states)
        print("  %-32s ligas de origen: %d (%d estatales)" % (n, len(set(reg)), ok))
