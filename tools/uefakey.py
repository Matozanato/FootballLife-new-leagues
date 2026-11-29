"""The UEFA key: European places from a ranking of the countries, the way UEFA hands them out.

The modder puts the European top divisions of a world in order -- the game's own (Premier League,
LaLiga ...) and the new ones whose country is in UEFA -- and the key gives every one its places:
which positions go to the Champions League, its qualifying, the Europa League, the Conference
League and their qualifying. The result is written where the places always were (a new league's
"europe", the recipe's "game_europe" for the game's own), so any of it can still be changed by
hand afterwards, and "uefa_seed", the order fl26swiss should hand the qualifying places out in.

KEY is UEFA's access list for 2024-27 cut to what the world has: no first qualifying round, so
the second is the lowest (fl26world.QCONFIGS, all nine rounds), and the yearly extra Champions
League place for the two best associations of the season before given for good to rank 1.
    LP    Champions League, league phase          EL    Europa League, league phase
    PO    Champions League play-off               ELQ2  Europa League second qualifying round
    Q3    Champions League third qualifying round KL    Conference League, league phase
    Q2    Champions League second qual. round     KLQ2  Conference League second qual. round
"K" is the national cup's winner (going down the league when the winner already has a place).
LP 26 + the two title holders, EL 19 + one, KL 20: with the play-off winners and the clubs that
drop down from the rounds above, 36 in each league phase.

With fewer ranked leagues than KEY has rows (31), the places of the missing ranks are not lost:
each of them goes, tier by tier, to the next club of the strongest leagues in turn -- the first
league's next club, then the second's ... -- so every competition stays full. Past 31 a league
gets no place in an FL 2026 world; the notes say so. In each league the stronger competitions take the higher
positions (a league with a Champions League third qualifying place and a Europa League place
gives the higher one to the Champions League).

FL 2027 (antonimus_ 25.11.2026, beta bug forum 1575281483042660525: "53 ranked UEFA associations,
but only the first 31 receive European qualification places"): its world has first qualifying
rounds (fl26world.CW_CONFIG: 56 / 40 / 74 new qualifying clubs), so KEY27 goes on past 31 as the
ranks 29-31 do -- every association's champion in the Champions League's qualifying (Q1), its cup
winner and places 2 and 3 in the Conference League's (KLQ1), the weakest tiers, seeded last. Build
gave only the champion of an unranked association a Champions League place (leaguebuilder q1_tail).
The places of missing ranks are still only those of the first 31.
"""
import collections

TIERS = ["LP", "PO", "Q3", "Q2", "EL", "ELQ2", "KL", "KLQ2", "Q1", "KLQ1"]       # strongest first
COMP = {"LP": 0, "PO": 10, "Q3": 10, "Q2": 10, "EL": 1, "ELQ2": 11, "KL": 2, "KLQ2": 12, "Q1": 10, "KLQ1": 12}
CUP = "K"
NAMES = {"LP": "Champions League", "PO": "Champions League play-off",
         "Q3": "Champions League third qualifying round", "Q2": "Champions League second qualifying round",
         "EL": "Europa League", "ELQ2": "Europa League qualifying", "KL": "Conference League",
         "KLQ2": "Conference League qualifying", "Q1": "Champions League qualifying",
         "KLQ1": "Conference League qualifying"}

KEY = {}


def _row(ranks, key=KEY, **tiers):
    for r in ranks:
        key[r] = {t: list(tiers.get(t, [])) for t in TIERS}


_R = lambda a, b: range(a, b + 1)
_row([1], LP=[1, 2, 3, 4, 5], EL=[CUP, 6], KL=[7])
_row(_R(2, 4), LP=[1, 2, 3, 4], EL=[CUP, 5], KL=[6])
_row([5], LP=[1, 2, 3], PO=[4], EL=[CUP, 5], KL=[6])
_row([6], LP=[1, 2], PO=[3], EL=[CUP, 4], KL=[5])
_row([7], LP=[1], PO=[2], EL=[CUP, 3], KL=[4])
_row(_R(8, 10), LP=[1], PO=[2], EL=[CUP], ELQ2=[3], KL=[4])
_row(_R(11, 12), PO=[1], Q3=[2], EL=[CUP], ELQ2=[3], KL=[4])
_row(_R(13, 15), Q3=[1], Q2=[2], ELQ2=[CUP, 3], KL=[4])
_row([16], Q3=[1], Q2=[2], ELQ2=[CUP], KL=[3])
_row(_R(17, 18), Q3=[1], ELQ2=[CUP], KL=[2])
_row(_R(19, 20), Q2=[1], ELQ2=[CUP], KL=[2])
_row(_R(21, 28), Q2=[1], KLQ2=[CUP, 2])
# 0.2.0: ranks 29-31 (Albania, Montenegro, North Macedonia in the modpack), whose clubs really
# start in the first qualifying round, which the world does not have: the champion in the
# Champions League's second qualifying round, the cup winner and places 2 and 3 in the
# Conference League's. Those rounds hold sixteen clubs each (CAP), so with all 31 ranks filled
# the last places listed get none (assign's notes say which)
_row(_R(29, 31), Q2=[1], KLQ2=[CUP, 2, 3])
RANKS = len(KEY)
TOTAL = collections.Counter({t: sum(len(KEY[r][t]) for r in KEY) for t in TIERS})
assert +TOTAL == {"LP": 26, "PO": 8, "Q3": 8, "Q2": 17, "EL": 19, "ELQ2": 16, "KL": 20, "KLQ2": 25}
# FL 2027: UEFA's 55 associations (54 with Russia out), past 31 as ranks 29-31 but in the first
# qualifying rounds (above)
KEY27 = dict(KEY)
_row(_R(32, 55), key=KEY27, Q1=[1], KLQ1=[CUP, 2, 3])
RANKS27 = len(KEY27)
# the new qualifying clubs CW_CONFIG's rounds take (fl26world.qual_room) and the league phases'
# direct entrants there (fl26world.direct_room: 28 / 12 / 0 -- the Europa League's direct places
# past 12 and every Conference League one go to their play-offs, qualifying places)
ROOM27 = {"CL": 56, "EL": 40, "ECL": 74}
DIRECT27 = {"CL": 28, "EL": 12, "ECL": 0}
# the clubs each tier's competition round takes (fl26world.QCONFIGS with all nine rounds: sixteen
# a qualifying round; the league phases' direct entrants as ever)
CAP = {"LP": 26, "PO": 8, "Q3": 8, "Q2": 16, "EL": 19, "ELQ2": 16, "KL": 20, "KLQ2": 16, "Q1": 0, "KLQ1": 0}

# UEFA's association ranking for 2026-27 (the 2025 coefficients), Russia left out as UEFA does;
# Country.bin's names. The modder reorders as they like.
DEFAULT_ORDER = [
    "England", "Italy", "Spain", "Germany", "France", "Netherlands", "Portugal", "Belgium",
    "Czech Republic", "Turkey", "Norway", "Greece", "Austria", "Scotland", "Poland", "Denmark",
    "Switzerland", "Israel", "Cyprus", "Sweden", "Croatia", "Serbia", "Ukraine", "Hungary",
    "Romania", "Slovakia", "Slovenia", "Bulgaria", "Azerbaijan", "Ireland", "Moldova", "Iceland",
    "Bosnia and Herzegovina", "Armenia", "Latvia", "Kosovo", "Finland", "Kazakhstan",
    "Faroe Islands", "Malta", "Northern Ireland", "Lithuania", "Liechtenstein", "Estonia",
    "Albania", "Montenegro", "Luxembourg", "Wales", "Georgia", "North Macedonia", "Belarus",
    "Andorra", "Gibraltar", "San Marino",
]
OUT_BY_DEFAULT = {"Russia"}      # in the game, suspended by UEFA: unticked until the modder ticks it

# the game's own top divisions in UEFA countries as the game ships them (regulation -> country).
# What a regulation holds is read from the tables in use (game_countries): this is only the
# answer for a league whose clubs name no country
GAME_LEAGUES = {17: "England", 18: "Italy", 19: "Spain", 20: "France", 21: "Netherlands",
                22: "Portugal", 50: "Germany", 115: "Belgium", 116: "Russia", 117: "Greece",
                118: "Turkey", 133: "Scotland", 141: "Denmark"}


def game_countries(base):
    """{regulation: country} of the game's top divisions in a UEFA country, read from the tables
    in use: a top division's country is the one most of its clubs are of
    (leaguebuilder.game_league_countries), and it is here when that country is in UEFA. A
    database mod moves leagues into other leagues' places -- UML 2026 v3 has Ligue 1 where the
    Russian Premier Liga was -- and the regulation ids alone (GAME_LEAGUES) showed it as Russia,
    left it out as Russia is, and gave France's place in the key to whatever sat in Ligue 1's
    slot (Yanis, 14.10.). The game's own tables give GAME_LEAGUES exactly."""
    import leaguebuilder as B
    countries = B.game_league_countries(base)
    conf = B.country_confederations(base)
    out = {}
    for rid, _name, _clubs, _shipped in B.game_europe_tops(base):
        c = countries.get(rid)
        if c is None:
            c = GAME_LEAGUES.get(rid)      # no club with a country: as the game ships it
        elif conf.get(c) != 2 and not (c not in conf and c == GAME_LEAGUES.get(rid)):
            c = None
        if c:
            out[rid] = c
    return out


def candidates(recipe, base):
    """[{"id", "name", "country", "clubs", "cup", "game"}] of the world's European top divisions:
    the game's own (id "g<regulation>") and the recipe's new ones in a UEFA country (id = the
    league's name), not yet ranked"""
    import leaguebuilder as B
    import mkleague as M
    comp, regs = M.load(base, "Competition.bin"), M.load(base, "CompetitionRegulation.bin")
    regrow = {int.from_bytes(regs[i * M.REG + M.R_ID:i * M.REG + M.R_ID + 2], "little"): regs[i * M.REG:(i + 1) * M.REG]
              for i in range(len(regs) // M.REG)}
    region_of_cid = {M.comp_cid(comp, i * M.COMP): M.dec_region(comp[i * M.COMP + M.REGION_OFF])
                     for i in range(len(comp) // M.COMP)}
    out = []
    country = game_countries(base)
    for rid, name, clubs, _shipped in B.game_europe_tops(base):
        if rid in country:
            cup = B.home_cup(regrow, region_of_cid, region_of_cid.get(M.reg_cid(regrow[rid])))
            out.append({"id": "g%d" % rid, "name": name, "country": country[rid], "clubs": clubs,
                        "cup": cup is not None, "game": True})
    conf = B.country_confederations(base)
    for L in recipe.get("leagues") or []:
        # a group of clubs in no league (others) has no table to give places from: it took a rank
        # and its places were lost at Build (B290, Micarodvzla22 30.10.: "Croatian clubs (no league)")
        if L.get("above") or L.get("exhibition") or L.get("others") or conf.get(L.get("country", "")) != 2:
            continue
        out.append({"id": L["name"], "name": L["name"], "country": L.get("country", ""),
                    "clubs": int(L.get("clubs") or 0), "cup": bool(L.get("cup")), "game": False})
    return out


def ranked(recipe, base, candidate_rows=None):
    """(the candidates in the recipe's uefa_rank order, the ones left out): a recipe without a
    ranking yet gets DEFAULT_ORDER by country, Russia left out; a league new since the ranking
    was saved goes in by its country's default rank"""
    # The integrated editor already loaded these candidates in a worker. Reuse
    # exactly the same ordering without repeating database scans on the UI thread.
    cands = candidates(recipe, base) if candidate_rows is None else candidate_rows
    saved = [str(x) for x in recipe.get("uefa_rank") or []]
    if not saved:
        on = [c for c in cands if c["country"] not in OUT_BY_DEFAULT]
        return sorted(on, key=lambda c: (default_rank(c["country"]), not c["game"], c["name"])),             [c for c in cands if c["country"] in OUT_BY_DEFAULT]
    by = {c["id"]: c for c in cands}
    out = [by[i] for i in saved if i in by]
    off = set(str(x) for x in recipe.get("uefa_off") or [])
    for c in cands:
        if c["id"] not in saved and c["id"] not in off and c["country"] not in OUT_BY_DEFAULT:
            k = next((j for j, o in enumerate(out) if default_rank(o["country"]) > default_rank(c["country"])), len(out))
            out.insert(k, c)
    return out, [c for c in cands if c not in out]


def apply(recipe, leagues, left_out=(), fl27=False):
    """write the key's places for leagues (ranked, strongest first) into the recipe: each new
    league's "europe" (its non-UEFA places, Libertadores ones and the like, are kept), the
    game's leagues' "game_europe" (a game league left out gets an empty list: no places, not
    the game's), "uefa_rank", "uefa_off" and "uefa_seed". fl27: the world is FL 2027's (KEY27).
    Returns the notes."""
    places, seed, notes = assign(leagues, fl27=fl27)
    uefa = {0, 1, 2, 10, 11, 12}
    ge = dict(recipe.get("game_europe") or {})
    by_name = {L["name"]: L for L in recipe.get("leagues") or []}
    for c in list(leagues) + list(left_out):
        mine = places.get(c["id"], [])
        if c["game"]:
            ge[c["id"][1:]] = mine
        elif c["id"] in by_name:
            L = by_name[c["id"]]
            L["europe"] = [e for e in L.get("europe") or [] if int(e[1]) not in uefa] + mine
    recipe["game_europe"] = ge
    recipe["uefa_rank"] = [c["id"] for c in leagues]
    recipe["uefa_off"] = [c["id"] for c in left_out]
    recipe["uefa_seed"] = [list(s) for s in seed]
    return notes


def default_rank(country):
    return DEFAULT_ORDER.index(country) if country in DEFAULT_ORDER else len(DEFAULT_ORDER)


def assign(leagues, tiers=None, fl27=False):
    """leagues: [{"id", "clubs", "cup"}] in rank order (cup: the country has a national cup).
    Returns ({id: [[position, competition], ...]}, seed, notes): position 0 is the cup winner;
    tiers, a dict, gets {id: [(tier, position), ...]};
    seed is [(id, position, competition)] in the order fl26swiss should take them (tier by tier,
    then by rank), notes are sentences for whatever could not be placed. fl27: KEY27, and the
    notes count the FL 2027 world's qualifying room (room27)."""
    key = KEY27 if fl27 else KEY
    ranks = len(key)
    slots = collections.defaultdict(list)          # id -> [(tier, is_cup)]
    count = collections.Counter()
    notes = []
    n = len(leagues)
    for r, L in enumerate(leagues[:ranks], 1):
        for t in TIERS:
            for p in key[r][t]:
                slots[L["id"]].append((t, p == CUP and bool(L.get("cup"))))
                count[t] += 1
    for L in leagues[ranks:]:
        notes.append("%s: rank %d -- the key has places for %d leagues, so no European place"
                     % (L.get("name", L["id"]), leagues.index(L) + 1, ranks))
    # the missing ranks' places (of the first 31 only): tier by tier, one to each league in rank
    # order, round and round
    room = {L["id"]: L["clubs"] for L in leagues[:ranks]}
    for t in TIERS:
        if count[t] > CAP[t] and not fl27:
            notes.append("%s: %d places for %d clubs -- the last %d listed (the lowest ranks) get none"
                         % (NAMES[t], count[t], CAP[t], count[t] - CAP[t]))
        need = min(TOTAL[t], CAP[t]) - count[t]
        k = 0
        while need > 0 and n:
            ids = [L["id"] for L in leagues[:RANKS] if len(slots[L["id"]]) - sum(c for _t, c in slots[L["id"]]) < room[L["id"]]]
            if not ids:
                notes.append("%s: %d place(s) left over -- the leagues have no more clubs" % (NAMES[t], need))
                break
            L = ids[k % len(ids)]
            slots[L].append((t, False))
            need -= 1
            k += 1
    # positions: the strongest competition the highest, the cup winner apart
    out, order = {}, []
    if fl27:
        notes += room27(count)
    for rank, L in enumerate(leagues[:ranks]):
        pos = 0
        places = []
        for t, is_cup in sorted(slots[L["id"]], key=lambda s: TIERS.index(s[0])):
            if is_cup:
                places.append((t, 0))
            else:
                pos += 1
                if pos > L["clubs"]:
                    notes.append("%s: no club left for a %s place" % (L.get("name", L["id"]), NAMES[t]))
                    continue
                places.append((t, pos))
        out[L["id"]] = [[p, COMP[t]] for t, p in places]
        if tiers is not None:
            tiers[L["id"]] = places
        order += [(TIERS.index(t), rank, p, L["id"], COMP[t]) for t, p in places]
    seed = [(lid, p, c) for _t, _r, p, lid, c in sorted(order, key=lambda o: (o[0], o[1], o[2] == 0, o[2]))]
    return out, seed, notes


SHORT = {"LP": "CL", "PO": "CL play-off", "Q3": "CL 3rd qual. round", "Q2": "CL 2nd qual. round",
         "EL": "EL", "ELQ2": "EL 2nd qual. round", "KL": "ECL", "KLQ2": "ECL 2nd qual. round",
         "Q1": "CL 1st qual. round", "KLQ1": "ECL 1st qual. round"}


def room27(count):
    """notes for the places an FL 2027 world's qualifying has no room for (ROOM27), by competition;
    count: {tier: places}. The Conference League's qualifying places past its room fill the Europa
    League's first (fl26world.c_places); at Build the strongest get the room, the last none"""
    cl = sum(count[t] for t in ("PO", "Q3", "Q2", "Q1")) + max(0, count["LP"] - DIRECT27["CL"])
    el = count["ELQ2"] + max(0, count["EL"] - DIRECT27["EL"])
    ecl = count["KLQ2"] + count["KLQ1"] + max(0, count["KL"] - DIRECT27["ECL"])
    up = max(0, min(ROOM27["EL"] - el, ecl - ROOM27["ECL"]))
    el, ecl = el + up, ecl - up
    return ["%s: %d places for %d clubs -- the last %d listed (the lowest ranks) get none"
            % (name, have, ROOM27[c], have - ROOM27[c])
            for c, name, have in (("CL", NAMES["Q1"], cl), ("EL", NAMES["ELQ2"], el), ("ECL", NAMES["KLQ1"], ecl))
            if have > ROOM27[c]]


def table(leagues, tiers):
    """the result as text, a line per league: '1. Premier League: CL 1, 2, 3, 4, 5; EL cup, 6; ECL 7'
    (tiers as assign() fills it)"""
    lines = []
    for r, L in enumerate(leagues, 1):
        by = collections.OrderedDict()
        for t, p in tiers.get(L["id"]) or []:
            by.setdefault(SHORT[t], []).append("cup" if p == 0 else str(p))
        txt = "; ".join("%s %s" % (c, ", ".join(v)) for c, v in by.items()) or "no place"
        lines.append("%d. %s: %s" % (r, L.get("name", L["id"]), txt))
    return lines


if __name__ == "__main__":
    import sys
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 12
    Ls = [{"id": i, "name": DEFAULT_ORDER[i], "clubs": 18, "cup": True} for i in range(n)]
    tiers = {}
    pl, seed, notes = assign(Ls, tiers)
    print("\n".join(table(Ls, tiers)))
    print(collections.Counter(c for v in pl.values() for _p, c in v))
    print("\n".join(notes))


def capacity_routes(entries, rounds, uecl):
    """Static access-order slots for an ordinary summer, before clubs/results are known.

    Routes are (competition, stage), with None as the league-phase stage.
    A missing stage for a rejected row is expressed separately, in the overflow list.
    """
    import fl26world as W
    direct = W.direct_room(entries, rounds)
    qualifying = {r: W.q_room(rounds, r) for r in rounds}
    european = set(W.PLAYOFFS) | set(direct)
    accepted, overflow = [], []
    for entry in entries:
        target = entry[2]
        if target not in european or (not uecl and target in (2, W.UECLQ)):
            continue
        explicit = target in W.PLAYOFFS
        competition = W.PLAYOFFS[target][0] if explicit else target
        if not explicit and direct[competition]:
            direct[competition] -= 1
            accepted.append((entry, (competition, None)))
            continue
        destinations = [competition]
        if explicit and competition == 1 and (2, 3) in qualifying and not W.c_world(rounds):
            destinations.append(2)
        actual = next(((c, stage) for c in destinations for stage in range(len(W.QSTAGES))
                       if qualifying.get((c, stage), 0)), None)
        if actual is None:
            # A Q1-mode Europa entry with no slot left competes for Conference room.
            overflow.append((entry, (destinations[-1], "qualifying" if explicit or any(
                c == competition for c, _ in qualifying) else "phase")))
        else:
            qualifying[actual] -= 1
            accepted.append((entry, actual))
    return accepted, overflow


def fit_capacity(rows, source_order, compose):
    """Fit ranked rows using a caller that recomposes the real planner list.

    Delete additional league entries first, then cup winners, then champions.
    Recompose after every removal, as participation can change the format.
    Finally retry the removed rows strongest-first, retaining only feasible additions.
    `rows` maps (source regulation, domestic position) to a configured target.
    """
    import fl26world as W
    rank = {rid: i for i, rid in enumerate(source_order)}
    def priority(key):
        rid, pos = key
        # The cup winner (position zero) is an independent domestic entry.
        return (0 if pos == 1 else 1 if pos == 0 else 2, rank[rid], pos)

    initial = dict(rows)
    active = dict(rows)
    dropped = []
    routes = compose(active)
    while routes["overflow"]:
        crowded = {slot for _, slot in routes["overflow"]}
        contenders = {(W.place_league(e), e[1]) for e, _ in routes["overflow"] if e not in W.HOLDERS}
        contenders.update((W.place_league(e), e[1]) for e, (c, stage) in routes["accepted"]
                          if e not in W.HOLDERS and
                          (c, "phase" if stage is None else "qualifying") in crowded)
        mutable = contenders & active.keys()
        if not mutable:
            break
        key = max(mutable, key=priority)
        dropped.append(key)
        del active[key]
        routes = compose(active)
    if not routes["overflow"]:
        for key in sorted(dropped, key=priority):
            test = dict(active)
            test[key] = initial[key]
            result = compose(test)
            if not result["overflow"]:
                active, routes = test, result
    return active, routes


def first_season_slots(picks, rounds, direct, uecl):
    """Upper bounds for valid first-season picks with July rounds inactive."""
    import fl26world as W
    active = [r for r in rounds if r[1] < len(W.QSTAGES) - 1]
    room = {c: sum(W.q_room(rounds, r, active) for r in active if r[0] == c) for c in direct}
    result = []
    for c, refs in enumerate(picks[:3]):
        if refs and (c != 2 or uecl):
            phase = min(len(refs), direct[c])
            qualifying = min(len(refs) - phase, room[c])
            result.append((c, len(refs), phase, qualifying, len(refs) - phase - qualifying))
    return result
