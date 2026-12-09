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
