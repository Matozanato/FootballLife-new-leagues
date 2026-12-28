r"""python tools/argentina/recipe_2027.py <recipe.json> <out.json>

A recipe with Argentina's 2026 clubs (Argentina-2026.fl26pack's, tools/argentina up to #171) with the 2027 ones: every club
of the pyramid to the division and zone where data/argentina2027.json has it, with all it has in the recipe (names, short
names, kits, ids, NewLife club, players, money). No club is added or lost and nothing outside Argentina changes. The Liga
Profesional is the game's own league: Godoy Cruz and Deportivo Madryn stay in the Primera Nacional's lists and
lpf.START_SWAPS trades them when the world is built. A recipe already converted comes out the same.
"""
import copy, json, os, sys

if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from argentina import norm, lpf, regional, BM, PN, PC, PR, FA  # noqa: E402

BY_CLUB = ("players", "club_money")          # the recipe's "<league>/<place>" keys


def lists_2027():
    """league name -> its clubs of 2027 (argentina2027.json's entries)"""
    d = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "argentina2027.json"), encoding="utf-8"))
    out = {BM: d["primera_b"]["clubes"]}
    for lg, key in ((PN, "primera_nacional"), (PC, "primera_c"), (FA, "federal_a"), (PR, "promocional")):
        for k, (zn, clubs) in enumerate(d[key]["zonas"].items()):
            out[lg if not k else "%s %s" % (lg, zn)] = clubs
    for reg, zones in d["regional"]["regioes"].items():
        for zn, clubs in zones.items():
            out[regional.zone_name(reg, zn)] = clubs
    return out


def convert(recipe, log=print):
    want, r = lists_2027(), copy.deepcopy(recipe)
    leagues = {L["name"]: L for L in r["leagues"] if L["name"] in want}
    if set(want) - set(leagues):
        raise SystemExit("recipe_2027: not in the recipe: %s" % ", ".join(sorted(set(want) - set(leagues))))
    pool = []                                # every club with what it has: (from, place, NewLife id, name, its values)
    for n, L in leagues.items():
        size, nl = L["clubs"], (L.get("newlife") or {}).get("clubs") or []
        vals = {k: v for k, v in L.items() if isinstance(v, list) and k.startswith("club_")}
        for i in range(size):
            pool.append({"at": (n, i), "nl": str(nl[i]) if i < len(nl) and nl[i] else "", "name": L["club_names"][i],
                         "raw": nl[i] if i < len(nl) else None, "val": {k: v[i] for k, v in vals.items() if i < len(v)},
                         "own": {s: r[s].pop("%s/%d" % (n, i)) for s in BY_CLUB if "%s/%d" % (n, i) in r.get(s, {})}})
    swap = {norm(down): up for up, _lg, down in lpf.START_SWAPS}
    placed, new = set(), {}

    def take(entry):                         # a club of the recipe by its NewLife club, else by its name; None: not known by either
        name = swap.get(norm(entry["nome"]), entry["nome"])
        nl = str(entry.get("nl") or "") if name == entry["nome"] else ""
        names = {norm(name), norm(name[:30])}
        hit = [i for i, c in enumerate(pool) if nl and c["nl"] == nl] or [i for i, c in enumerate(pool) if norm(c["name"]) in names]
        if len(hit) != 1 or hit[0] in placed:
            return None
        placed.add(hit[0])
        return pool[hit[0]]
    for n, clubs in want.items():
        new[n] = [take(c) for c in clubs]
    for n, clubs in new.items():             # a club the recipe writes another way: it did not move, the zone's own ones left over
        gaps = [i for i, c in enumerate(clubs) if c is None]
        left = [i for i, c in enumerate(pool) if i not in placed and c["at"][0] == n]
        if len(gaps) != len(left):
            raise SystemExit("recipe_2027: %s: not in the recipe: %s; left over: %s" % (
                n, ", ".join(want[n][i]["nome"] for i in gaps) or "-", ", ".join(pool[i]["name"] for i in left) or "-"))
        for g, i in zip(gaps, left):
            clubs[g] = pool[i]
            placed.add(i)
            log("recipe_2027: %s: %s stands for %s" % (n, pool[i]["name"], want[n][g]["nome"]))
    if len(placed) != len(pool):
        raise SystemExit("recipe_2027: without a place in 2027: %s" % ", ".join(c["name"] for i, c in enumerate(pool) if i not in placed))
    moved = 0
    for n, clubs in new.items():
        L = leagues[n]
        L["clubs"] = len(clubs)
        for k in {k for c in clubs for k in c["val"]}:
            L[k] = [c["val"].get(k) for c in clubs]
        if any(c["raw"] for c in clubs):
            L["newlife"] = dict(L.get("newlife") or next(x["newlife"] for x in leagues.values() if x.get("newlife")), clubs=[c["raw"] for c in clubs])
        for i, c in enumerate(clubs):
            moved += c["at"][0] != n
            for s, v in c["own"].items():
                r[s]["%s/%d" % (n, i)] = v
    log("recipe_2027: %d clubs, %d change division or zone" % (len(pool), moved))
    return r


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    with open(sys.argv[1], encoding="utf-8") as f:
        done = convert(json.load(f))
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(done, f, ensure_ascii=False, indent=1)
