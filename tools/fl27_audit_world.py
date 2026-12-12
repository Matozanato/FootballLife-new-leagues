import re, sys
from pathlib import Path

sys.path.insert(0, "tools")
from fl27_cupmode_big import PESDB, WORLD, comp_clubs, pesdb, reg_cids

game = Path(r"D:/SP Football Life 2027 - copia (2)")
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

print("\n=== INGLATERRA: niveles reales (pesdb + mundo) ===")
eng_world = {
    t: [r for r, d in L.items() if d.get("country") == 204 and d.get("tier") == t]
    for t in range(1, 12)
}
for t in range(1, 12):
    print("  tier %2d: %2d" % (t, len(eng_world[t])))
linked = {
    r: L[r].get("above") for r in L if L[r].get("country") == 204 and L[r].get("above")
}
print("  ligas inglesas con above: %d" % len(linked))
print(
    "  tier 7 -> 8: %s" % [r for r in eng_world[7] if L[r].get("above") in eng_world[8]]
    or "NINGUNO (cadena cortada)"
)
print(
    "  tier 8 -> 9: %s"
    % ([r for r in eng_world[8] if L[r].get("above") in eng_world[9]] or "NINGUNO")
)
print(
    "  tier 9 -> 10: %s"
    % ([r for r in eng_world[9] if L[r].get("above") in eng_world[10]] or "NINGUNO")
)
print(
    "  tier 10 -> 11: %s"
    % ([r for r in eng_world[10] if L[r].get("above") in eng_world[11]] or "NINGUNO")
)
sets = [
    l
    for l in ls
    if l.startswith("gset ") and any(str(x) in l for x in eng_world[6] + eng_world[7])
]
print("  gsets con tiers 6-7: %s" % sets)

print("\n=== COPA DE INGLATERRA ===")
cups = [l for l in ls if re.match(r"ccup \d+ ", l)]
names = {re.search(r"name=(.*)$", l).group(1): l for l in cups}
for want in (
    "FA Cup",
    "EFL Trophy",
    "FA Trophy",
    "FA Vase",
    "FA National League System Cup",
    "National League Promotion Play-off",
    "National League North Prom. Play-off",
    "National League South Prom. Play-off",
    "FA Community Shield",
):
    hit = [n for n in names if n.startswith(want)]
    print("  %-40s %s" % (want, "OK " + hit[0] if hit else "FALTA"))

print("\n=== COPA DE BRASIL ===")
for l in cups:
    if re.search(r" entry=675:", l):
        print(
            "  campo imposible (entry=675):",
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
