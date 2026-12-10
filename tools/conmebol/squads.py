r"""Squads of the CONMEBOL pack (28/11/2026): the players the collector (scrapling-test, Codex) took from Football Manager 2027, and made-up ones for
the clubs it has none for.

Called by leaguebuilder.build before the placeholder squads are filled (lbplayers.fill_newlife / fill_tiers), for a recipe whose country_rules name
"conmebol". It writes the plan's "players" -- the "edits" of a club's places, as the recipe's players do (lbplayers) -- for every new club that has no squad
of its own yet (a NewLife club keeps its own: "newlife_id" in an edit):

  1. a club the collector has (same country, name folded as in crests.py: no fuzzy guess) gets its real players: the best 30 by Current Ability, three
     keepers at least; a player listed at two clubs (a loan) plays where the loan row puts him; abilities from the CA (RATING below) by squadimport's
     Model (what a player of that position and rating has in the game); a squad of fewer than 22 is filled up with made-up players;
  2. any other club gets a whole squad of made-up players: names drawn from the real ones of its league, else its region, else its country (first name
     and surname apart, never a real full name), abilities from the level of its division in its country (the real clubs of the same tier; one tier
     lower is LOWER_STEP less).
Everything is seeded by the club's key, so a second Build makes the same players (their ids then stay: lbplayers._keep_ids).
"""
import csv, glob, os, random, re, zlib, collections, statistics

from . import crests
import squadimport as S
import playeredit as E

SRC = crests.SRC
RATING = (24.76, 0.4195)        # rating = a + b * CA: fitted on 6757 players the NewLife database and the collector both have (r = 0.88)
LOWER_STEP = 2.5                # a tier below the lowest the collector knows: this much less
FLOOR, CEIL = 42, 90
SQUAD = 30                      # places of a club (lbplayers.SQUAD at Build time)
MIN_REAL = 22                   # a squad of fewer real players is made up to this many
TEMPLATE = ["GK"] * 3 + ["CB"] * 5 + ["LB"] * 2 + ["RB"] * 2 + ["DMF"] * 3 + ["CMF"] * 3 + ["AMF"] * 2 + ["LMF", "RMF"] + ["LWF"] * 2 + ["RWF"] * 2 + ["CF"] * 4
AGES = (17, 18, 19, 20, 21, 22, 23, 24, 25, 25, 26, 26, 27, 27, 28, 28, 29, 30, 31, 32, 33, 34, 36)
FOOT = {"right": "Right", "left": "Left", "either": "Right", "both": "Right"}
MONTH = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}


def rating(ca):
    return int(max(FLOOR - 2, min(CEIL + 9, round(RATING[0] + RATING[1] * ca))))


def fm_positions(cell):
    """Football Manager's "D/WB/M R", "AM RL, ST", "GK" -> squadimport's "D (R), WB (R), M (R), AM (RL), ST" """
    out = []
    for part in (cell or "").split(","):
        t = part.split()
        if not t:
            continue
        sides = ""
        if len(t) > 1 and re.fullmatch(r"[RLC]+", t[-1]):
            sides = t.pop()
        for role in "".join(t).split("/"):
            out.append("%s (%s)" % (role, sides) if sides else role)
    return ", ".join(out)


def load(src=SRC):
    """{country: {club key: {"name": club, "players": [row, ...]}}} of the squads the collector holds, a player once (the loan row wins)"""
    by = {}
    for f in glob.glob(os.path.join(src, "**", "elencos.csv"), recursive=True):
        ct = crests.country_of(os.path.dirname(f))
        if not ct:
            continue
        try:
            rows = list(csv.DictReader(open(f, encoding="utf-8-sig", newline="")))
        except OSError:
            continue
        clubs = collections.defaultdict(list)
        for r in rows:
            clubs[(r.get("club_id"), r.get("club_name"))].append(r)
        for (cid, nm), rs in clubs.items():
            for k in crests.keys(nm or ""):
                if k:
                    d = by.setdefault(ct, {}).setdefault(k, {})
                    if cid not in d or len(rs) > len(d[cid]["players"]):
                        d[cid] = {"name": nm, "players": rs}
    out = {}
    for ct, ks in by.items():                      # a key two collector clubs share is ambiguous: dropped, as the crests are
        out[ct] = {k: next(iter(v.values())) for k, v in ks.items() if len(v) == 1}
    return out


def dedupe(sets):
    """a player id in two clubs (a loan): the row of the club he is on loan at"""
    best = {}
    for ct, ks in sets.items():
        for k, d in ks.items():
            for r in d["players"]:
                pid = r.get("player_id")
                loan = "loan" in (r.get("squad_tags") or "")
                if pid not in best or (loan and not best[pid][1]):
                    best[pid] = (r, loan, d["name"])
    keep = collections.defaultdict(set)
    for pid, (r, _l, club) in best.items():
        keep[club].add(pid)
    for ct, ks in sets.items():
        for k, d in ks.items():
            d["players"] = [r for r in d["players"] if r.get("player_id") in keep[d["name"]]]
    return sets


def find(sets, ct, name):
    """the collector's club for a world club: the same folded name (crests.keys), else the club's initials ("ADT" = Asociacion Deportiva Tarma),
    else the only club whose words hold every word of the name -- never a guess between two"""
    by = sets.get(ct) or {}
    for k in sorted(crests.keys(name), key=len, reverse=True):
        if k in by:
            return by[k]
    clubs = {}
    for d in by.values():
        clubs.setdefault(d["name"], d)
    t = crests.fold(name)
    core = {w for w in t if w not in crests.GENERIC}
    if len(t) == 1 and 2 <= len(t[0]) <= 5:
        hit = [d for d in clubs.values() if "".join(w[0] for w in crests.fold(d["name"]) if w not in ("de", "del", "la", "y")) == t[0]
               and len(d["players"]) >= 11]
        if len(hit) == 1:
            return hit[0]
    if core and any(len(w) >= 4 for w in core):
        hit = [d for d in clubs.values() if core <= set(crests.fold(d["name"])) and len(d["players"]) >= 11]
        if len(hit) == 1:
            return hit[0]
    return None


def real_club(c):
    return any(e.get("newlife_id") for e in (c.get("edits") or {}).values())


def birth(age, rng):
    return "%04d-%02d-%02d" % (2026 - int(age), rng.randint(1, 12), rng.randint(1, 28))


def born_of(text):
    m = re.search(r"(\d+)\w*\s+([A-Za-z]{3})\w*\s+(\d{4})", text or "")
    if m and m.group(2).lower() in MONTH:
        return "%s-%02d-%02d" % (m.group(3), MONTH[m.group(2).lower()], max(1, min(28, int(m.group(1)))))
    return None


class Names:
    """first names and surnames per scope, from the real players"""

    def __init__(self):
        self.first, self.last, self.all = collections.defaultdict(list), collections.defaultdict(list), set()

    def add(self, scope, name):
        t = (name or "").split()
        self.all.add(" ".join(t).lower())
        if len(t) >= 2:
            for s in scope:
                self.first[s].append(t[0])
                self.last[s].append(t[-1])

    def draw(self, scopes, rng):
        for s in scopes:
            if len(self.first[s]) >= 60:
                for _ in range(20):
                    f, l = rng.choice(self.first[s]), rng.choice(self.last[s])
                    nm = "%s %s" % (f, l)
                    if nm.lower() not in self.all:
                        self.all.add(nm.lower())
                        return nm
        return "Jugador %d" % rng.randint(100, 999)


def fill(pl, base, log=print):
    """pl["players"]: real squads and made-up ones for the clubs that have none (in place)"""
    import lbplayers, leaguebuilder as B
    players = pl.setdefault("players", {})
    sets = dedupe(load())
    model = S.Model.from_base(base)
    countries = S.Countries(B.country_ids(base))
    names = Names()
    for ct, ks in sets.items():
        seen = set()
        for k, d in ks.items():
            if id(d) in seen:
                continue
            seen.add(id(d))
            for r in d["players"]:
                names.add(("c:" + ct, "c:" + ct), r.get("name"))
    # the world's clubs, which the collector has
    todo, tiers = [], collections.defaultdict(list)
    for L in pl["leagues"]:
        ct = crests.COUNTRY.get(L.get("country"))
        cn = L.get("club_names") or []
        for k, nm in enumerate(cn):
            key = lbplayers.new_key(L["name"], k)
            c = players.get(key) or {}
            if real_club(c) and len(c.get("edits") or {}) >= MIN_REAL:
                continue                  # a NewLife squad: his own (a short one is made up to MIN_REAL + 2 below)
            d = None if nm.startswith("Reserva ") or real_club(c) else find(sets, ct, nm)
            todo.append((L, k, nm, key, c, d, ct))
            if d and len(d["players"]) >= 11:
                rs = sorted((rating(int(r["ca"])) for r in d["players"] if (r.get("ca") or "").isdigit()), reverse=True)[:22]
                if rs:
                    tiers[(ct, L.get("tier") or 1)].append(sum(rs) / len(rs))
    for L, k, nm, key, c, d, ct in todo:      # the league's and the region's own names
        if d:
            for r in d["players"]:
                names.add(("l:" + L["name"], "r:%s:%s" % (ct, L.get("region"))), r.get("name"))
    level = {key: statistics.mean(v) for key, v in tiers.items()}

    def tier_level(ct, tier):
        if (ct, tier) in level:
            return level[(ct, tier)]
        have = sorted(t for (c2, t) in level if c2 == ct)
        if have:
            t0 = max((t for t in have if t < tier), default=None)
            if t0 is not None:
                return max(FLOOR + 4, level[(ct, t0)] - LOWER_STEP * (tier - t0))
            return level[(ct, have[0])] + LOWER_STEP * (have[0] - tier)
        return max(FLOOR + 4, lbplayers.TIER_LEVEL[min(tier, len(lbplayers.TIER_LEVEL)) - 1] - 8 - LOWER_STEP * max(0, tier - 5))

    real_n = fake_n = clubs_real = clubs_fake = 0
    for L, k, nm, key, c, d, ct in todo:
        rng = random.Random(zlib.crc32(key.encode("utf-8")))
        nat = L.get("country")
        rows, kept = [], []
        if d:
            ps = [r for r in d["players"] if (r.get("ca") or "").isdigit() and r.get("name")]
            ps.sort(key=lambda r: -int(r["ca"]))
            gk = [r for r in ps if (r.get("position") or "").strip() == "GK"][:3]
            kept = gk + [r for r in ps if r not in gk][:SQUAD - len(gk)]
            if len(kept) < 11:
                kept = []
        pool = ("l:" + L["name"], "r:%s:%s" % (ct, L.get("region")), "c:" + ct)
        lvl = tier_level(ct, L.get("tier") or 1)
        edits = dict(c.get("edits") or {})
        gone = set(c.get("remove") or [])
        own = [lbplayers.level({a: str(b) for a, b in ch.items()}) for ch in edits.values() if ch.get("Registered Position")]
        if own:                                # a short NewLife squad: the rest is as good as its weaker half
            lvl = sorted(own)[len(own) // 4]
        free = [x for x in range(SQUAD) if str(x) not in edits and str(x) not in gone]
        table = [("name", "position", "age", "nationality", "height", "foot", "overall")]
        born = []
        for r in kept:
            table.append((r["name"], fm_positions(r.get("position")), r.get("age") or "25", r.get("nation") or "", r.get("height") or "",
                          FOOT.get((r.get("foot") or "").lower(), "Right"), str(rating(int(r["ca"])))))
            born.append(born_of(r.get("birth_date_as_displayed")))
        n_real = len(kept)
        want = min(len(free), (SQUAD if not (kept or own) else max(MIN_REAL + 2 - len(edits), n_real)))
        need = list(TEMPLATE)
        for ch in edits.values():              # positions the squad has, taken off the template
            if ch.get("Registered Position") in need:
                need.remove(ch["Registered Position"])
        for r in table[1:]:
            q = (S.positions(r[1]) or [""])[0]
            if q in need:
                need.remove(q)
        while len(table) - 1 < want:
            pos = need.pop(0) if need else rng.choice(TEMPLATE)
            age = rng.choice(AGES)
            v = int(max(FLOOR, min(CEIL, round(rng.gauss(lvl - (4 if kept else 0), 6)))))
            if pos == "GK":
                v = max(FLOOR, v - 2)
            table.append((names.draw(pool, rng), pos, str(age), str(nat), "", "Left" if rng.random() < 0.2 else "Right", str(v)))
            born.append(birth(age, rng))
        head = list(table[0])
        mapping = {i: t for i, t in enumerate(head)}
        out, warn = S.convert(head, [list(r) for r in table[1:]], mapping, model, countries, nat)
        used = 0
        for place, (p, b) in zip(free, zip(out, born)):
            p = {x: y for x, y in p.items() if not x.startswith("_")}
            if b:
                p["birth_date"] = b
            edits[str(place)] = p
            used += 1
        c = dict(c)
        c["edits"] = edits
        gone |= {str(x) for x in free[used:]}
        if gone:
            c["remove"] = sorted(gone, key=lambda x: int(x) if x.isdigit() else 1 << 30)
        players[key] = c
        if kept:
            clubs_real += 1
            real_n += n_real
            fake_n += len(out) - n_real
        else:
            clubs_fake += 1
            fake_n += len(out)
    log("conmebol squads: %d clubs with their real squad (%d players, %d made up to fill), %d clubs with made-up squads (names by league / region / country)"
        % (clubs_real, real_n, fake_n, clubs_fake))
    return clubs_real, clubs_fake
