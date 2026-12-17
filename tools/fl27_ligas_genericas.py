"""Data for the requested leagues nobody has clubs for: invented clubs and players.

Used by `fl27_ligas_newlife.py --generic`. build() adds synthetic clubs and squads to the NewLife
dictionaries and returns the jobs, one per requested competition the world still lacks. Players
take their ratings from the weaker half of NewLife's players of that country and their names from
the first names and surnames found there.
"""

import collections
import re
from pathlib import Path

import fl27_match_requested as Q

CLUBS_PER_LEAGUE = 12
SQUAD = 22

# covered by fl27_ligas_newlife.LEAGUES (real clubs)
REAL = {
    "Primera División Amateur", "I Liqa", "3rd Bohemian Football League A", "3rd Bohemian Football League B",
    "Moravian-Silesian Football League", "Erovnuli Liga 2", "Liga 3", "Liga Alef North", "Liga Alef South",
    "Druga crnogorska liga", "2. MFL", "3. SNL", "Ettan Norra", "NPL NSW", "NPL Victoria", "NPL Queensland",
    "Football NSW League 1", "Northern League One", "Bahraini Second Division", "Iran League 2 Group 1",
    "Iran League 2 Group 2", "Japan Football League", "Jordanian First Division League",
    "Oman First Division League", "K3 League", "Tajikistan First League", "UAE Second Division League",
    "UAE Third Division League", "Ghana Division One - Zone 3", "Ligue 2 MTN - Poule B", "Senegal Ligue 2",
    "Second Division - Western Cape", "Second Division - Eastern Cape", "Liga de Fútbol Segunda División",
}
REAL |= {"Gamma Ethniki - Group %d" % n for n in range(1, 7)}
REAL |= {"III liga - Group %s" % n for n in ("I", "II", "III", "IV")}
REAL |= {"Liga III - Series %s" % n for n in ("I", "II", "III", "IV", "V", "VI", "VII", "VIII")}
REAL |= {"Russian Second League Division %s" % n for n in ("A", "B1", "B2")}
REAL |= {"Saudi Third Division League - Group %s" % n for n in "ABCD"}

# already in the world under another name (docs/research/fl27-competiciones-solicitadas-cruce.md)
SAME = re.compile(
    r"^(Liga Prom Tigo|MTN Elite Two|Elite Two|Motsepe Foundation Championship|National First Division|"
    r"League 2 LNFA Centre.*|Ligue 2 Centre-(Est|Ouest)|Liga Transcomer|Segunda División de Nicaragua|"
    r"Primera División C|Segunda Federaci[oó]n.*|Campeonato de Portugal - Serie [A-D]|Southern League|"
    r"LS Pro|Ontario Premier League 1|USL League One)$")

WORDS = [
    (r"\bSecond Division\b", "Segunda división"), (r"\bFirst Division\b", "Primera división"),
    (r"\bThird Division\b", "Tercera división"), (r"\bDivision (One|1|I)\b", "Primera división"),
    (r"\bDivision (Two|2|II)\b", "Segunda división"), (r"\bSecond League\b", "Segunda liga"),
    (r"\bFirst League\b", "Primera liga"), (r"\bPremier League\b", "Liga premier"),
    (r"\bRegional League\b", "Liga regional"), (r"\bRegion League\b", "Liga regional"),
    (r"\bState League\b", "Liga estatal"), (r"\bAmateur League\b", "Liga amateur"),
    (r"\bNational League\b", "Liga nacional"), (r"\bNational Division\b", "División nacional"),
    (r"\b(Groupe|Group|Poule|Pool|Zone(?! Football)|Series)\b", "grupo"), (r"\bRegion\b", "región"),
    (r"\bNorthern Cape\b", "Cabo Septentrional"), (r"\bNorth West\b", "Noroeste"), (r"\bChampions League\b", "Liga de campeones"),
    (r"\bNord[- ]Est\b", "noreste"), (r"\bNord[- ]Ouest\b", "noroeste"), (r"\bNorth[- ]East\b", "noreste"),
    (r"\bNorth[- ]West\b", "noroeste"), (r"\bSouth[- ]East\b", "sureste"), (r"\bSouth[- ]West\b", "suroeste"),
    (r"\b(North|Nord|Northern)\b", "norte"), (r"\b(South|Sud|Southern)\b", "sur"),
    (r"\b(East|Est|Eastern)\b", "este"), (r"\b(West|Ouest|Western)\b", "oeste"),
    (r"\b(Central|Center|Centre)\b", "centro"), (r"\bLeague\b", "Liga"), (r"\bDivision\b", "División"),
    (r" - ", " "),
]


ADJECTIVE = re.compile(
    r"^(Tanzanian|Ugandan|Cypriot|Walloon|Ukrainian|Cambodian|Chinese|Iraqi|Jordanian|Kuwaiti|Kyrgyz|Lao|"
    r"Lebanese|Mongolian|Syrian|Vietnamese|Yemeni|Egyptian|Ethiopian|Kenyan|Liberian|Zimbabwe|Botswana|"
    r"Uzbekistan|Kazakhstan|Afghanistan) ")


def spanish(name):
    for a, b in WORDS:
        name = re.sub(a, b, name)
    name = " ".join(name.split())
    return name[:1].upper() + name[1:]


def build(world, lines, clubs, squads, level):
    countries = {}
    cn = next(l for l in lines if l.startswith("confnames "))
    for c, v in re.findall(r"(\d+):([^|]+)", cn.split(" ", 1)[1]):
        countries.setdefault(int(c), v.split("/")[0])
    pools = collections.defaultdict(list)
    everyone = []
    for i, c in clubs.items():
        rows = squads.get(i, [])
        pools[int(c["country"] or 0)] += rows
        everyone += rows
    jobs, numbers, fake, seen = [], collections.Counter(), 900000000, set()
    titles = {l.split(" name=", 1)[1] for l in lines if l.startswith("league ")}
    for r in Q.match(Path(world)):
        if r["status"] == "PRESENTE" or r["name"] in REAL or SAME.match(r["name"]):
            continue
        if r["cid"] is None:
            jobs.append((None, r["tier"], r["name"], None))
            continue
        cid = r["cid"]
        country = countries.get(cid, r["country"])
        title = spanish(ADJECTIVE.sub("", r["name"]))
        if ADJECTIVE.match(r["name"]):
            title = "%s de %s" % (title, country)
        if title in titles or title in seen:
            title = "%s (%s)" % (title, country)
        if title in seen or title in titles:
            continue
        seen.add(title)
        pool = pools[cid] if len(pools[cid]) >= 60 else everyone[cid * 97 % 5000::37]
        weak = sorted(pool, key=level)[:max(60, len(pool) // 2)]
        keepers = [p for p in weak if p["Registered Position"] == "GK"] or \
                  [p for p in everyone if p["Registered Position"] == "GK"][:200]
        others = [p for p in weak if p["Registered Position"] != "GK"]
        firsts = [p["name"].split()[0] for p in pool if " " in p["name"]]
        lasts = [p["name"].split()[-1] for p in pool if " " in p["name"]]
        key = "generic:%d:%s" % (cid, title)
        for _ in range(CLUBS_PER_LEAGUE):
            fake += 1
            numbers[cid] += 1
            i = str(fake)
            clubs[i] = {"newlife_id": i, "name": "Club %s %02d" % (country, numbers[cid]),
                        "country": str(cid), "league": key}
            for k in range(SQUAD):
                h = fake * 131 + k * 7919
                src = keepers if k < 3 else others
                p = dict(src[h % len(src)])
                p["name"] = "%s %s" % (firsts[h % len(firsts)], lasts[(h // 7 + k) % len(lasts)])
                p["Nationality"] = str(cid) if 0 < cid < 512 else p["Nationality"]
                squads[i].append(p)
        jobs.append((cid, r["tier"], title, key))
    return jobs


YOUTH_17 = re.compile(r"(?i)sub.?1[6-8]|\bu-?1[6-8]\b|juvenil|youth|primavera|junior")
YOUTH_20 = re.compile(r"(?i)sub.?(19|20|21|23)|\bu-?(19|20|21|23)\b|reserv|primavera|juvenil|youth")
UEFA = "2"


def build_youth(lines, pool_clubs, pool_squads, level, age, parents, crest_of, clubs, squads, crests, nations):
    """one job per country with club leagues and no youth league of that age (Sub-20: outside UEFA).
    Its clubs are the youth sides of the country's top clubs: "<club> Sub-17", the parent's crest,
    22 invented players of the age from the weaker half of NewLife's players of that country"""
    countries = {}
    cn = next(l for l in lines if l.startswith("confnames "))
    for c, v in re.findall(r"(\d+):([^|]+)", cn.split(" ", 1)[1]):
        countries.setdefault(int(c), v.split("/")[0])
    pools = collections.defaultdict(list)
    everyone = []
    for i, c in pool_clubs.items():
        rows = pool_squads.get(i, [])
        pools[int(c["country"] or 0)] += rows
        everyone += rows
    leagues = collections.defaultdict(list)
    for l in lines:
        if not l.startswith("league "):
            continue
        d = dict(re.findall(r"(\w+)=(\S+)", l.split(" name=", 1)[0]))
        if int(d.get("clubs", 0)) > 1:
            leagues[(int(d["country"]), d["conf"])].append((int(d.get("tier", 0)), int(d["cid"]), l.split(" name=", 1)[1]))
    youth = YOUTH_17 if age == 17 else YOUTH_20
    jobs, fake = [], 910000000 + age * 1000000
    done = set()
    for (country, conf), ls in sorted(leagues.items()):
        if country in done or any(youth.search(n) for _t, _c, n in ls):
            continue
        if age == 20 and conf == UEFA:
            continue
        done.add(country)
        name = countries.get(country)
        if not name:
            continue
        seniors = sorted((t if t > 0 else 99, c) for t, c, n in ls if not YOUTH_20.search(n) and not YOUTH_17.search(n))
        picked = []
        for _t, cid in seniors:
            for tid, club in parents(cid):
                if tid not in [p[0] for p in picked] and club:
                    picked.append((tid, club))
            if len(picked) >= CLUBS_PER_LEAGUE:
                break
        picked = picked[:CLUBS_PER_LEAGUE]
        if len(picked) < 8:
            continue
        pool = pools[country] if len(pools[country]) >= 60 else everyone[country * 97 % 5000::37]
        weak = sorted(pool, key=level)[:max(60, len(pool) // 2)]
        keepers = [p for p in weak if p.get("Registered Position") == "GK"] or \
                  [p for p in everyone if p.get("Registered Position") == "GK"][:200]
        others = [p for p in weak if p.get("Registered Position") != "GK"]
        firsts = [p["name"].split()[0] for p in pool if " " in p["name"]]
        lasts = [p["name"].split()[-1] for p in pool if " " in p["name"]]
        title = "Liga sub-%d de %s" % (age, name)
        key = "youth%d:%d" % (age, country)
        for tid, club in picked:
            fake += 1
            i = str(fake)
            clubs[i] = {"newlife_id": i, "name": "%s Sub-%d" % (club[:62], age), "country": str(country), "league": key}
            crests[i] = crest_of(tid)
            for k in range(SQUAD):
                h = fake * 131 + k * 7919
                src = keepers if k < 3 else others
                p = dict(src[h % len(src)])
                p["name"] = "%s %s" % (firsts[h % len(firsts)], lasts[(h // 7 + k) % len(lasts)])
                p["Age"] = str(age - 2 + h % 3)
                if country in nations:
                    p["Nationality"] = str(country)
                squads[i].append(p)
        jobs.append((country, 1, title, key))
    return jobs


def build_custom(spec, lines, pool_clubs, pool_squads, level, parent_of, members_of, crest_of,
                 clubs, squads, crests, nations, pool_crests=None):
    """leagues described in a JSON spec: {"country": id, "leagues": [{"title", "tier", "age": [lo, hi],
    "suffix", "clubs": [names] or "from_cid": cid, "country": id of this league, else the spec's}]}. A club takes the crest of the club of the world its
    name matches (parent_of), its name plus the suffix, and invented players of that age"""
    pools = {}

    def players_of(country):
        """the keepers, the others, the first names and the surnames invented players take, from
        NewLife's players of that country (any country when it has fewer than 60)"""
        if country not in pools:
            pool = [r for i, c in pool_clubs.items() if int(c["country"] or 0) == country
                    for r in pool_squads.get(i, [])]
            if len(pool) < 60:
                pool = [r for rows in pool_squads.values() for r in rows][country * 97 % 5000::37]
            weak = sorted(pool, key=level)[:max(60, len(pool) // 2)]
            pools[country] = ([p for p in weak if p.get("Registered Position") == "GK"] or weak,
                              [p for p in weak if p.get("Registered Position") != "GK"] or weak,
                              [p["name"].split()[0] for p in pool if " " in p["name"]],
                              [p["name"].split()[-1] for p in pool if " " in p["name"]])
        return pools[country]

    jobs, fake = [], 950000000
    for n, lg in enumerate(spec["leagues"]):
        country = int(lg.get("country", spec["country"]))
        keepers, others, firsts, lasts = players_of(country)
        if "from_cid" in lg:
            entries = members_of(int(lg["from_cid"]))
        else:
            entries = [(None if name.startswith("nl:") or lg.get("invented") else parent_of(name), name)
                       for name in lg["clubs"]]
        lo, hi = lg["age"]
        key = "custom:%d:%d" % (country, n)
        for tid, club in entries:
            if club.startswith("nl:"):
                i = club[3:]
                if i in pool_clubs and pool_squads.get(i):
                    clubs[i] = dict(pool_clubs[i], league=key)
                    squads[i] = list(pool_squads[i])
                    crests[i] = (pool_crests or {}).get(i)
                continue
            fake += 1
            i = str(fake)
            clubs[i] = {"newlife_id": i, "name": "%s%s" % (club[:60], lg.get("suffix", "")),
                        "country": str(country), "league": key}
            crests[i] = crest_of(tid) if tid else None
            for k in range(SQUAD):
                h = fake * 131 + k * 7919
                src = keepers if k < 3 else others
                p = dict(src[h % len(src)])
                p["name"] = "%s %s" % (firsts[h % len(firsts)], lasts[(h // 7 + k) % len(lasts)])
                p["Age"] = str(lo + h % (hi - lo + 1))
                if country in nations:
                    p["Nationality"] = str(country)
                squads[i].append(p)
        jobs.append((country, int(lg["tier"]), lg["title"], key))
    return jobs
