"""FL27: completar los sistemas de ligas de Francia, Italia, Alemania, Portugal y Bélgica.

Fuente: Wikipedia (French football league system, Sistema de ligas de fútbol de Italia y
Divisiones regionales de fútbol de Italia, Sistema de ligas de fútbol de Alemania, Sistema de
ligas de futebol de Portugal y da Bélgica), leídas el 14.12.2026.

  spec <carpeta> [--newlife <carpeta>]   un JSON por país para fl27_ligas_newlife --custom
  link <root> [--apply]                  tier/above/promote/demote/group de las ligas nuevas,
                                         conjuntos gset y ghome, y los arreglos de estructura

Una división sin grupos bajo otra sin grupos va como par (fl26chain la mueve por encima del
nivel 5); una división de varios grupos va en un conjunto gset por nivel, con su ghome.
"""
import argparse
import collections
import csv
import io
import json
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mkleague as M  # noqa: E402
import pesdb  # noqa: E402

M.CID_WIDE = True
AGE = [18, 34]
MAX_SIDE = 96
FIRST_SET = 63


def suffixes(n):
    if n == 1:
        return [""]
    if n <= 26:
        return [" " + chr(65 + k) for k in range(n)]
    return [" %d" % (k + 1) for k in range(n)]


class Plan:
    def __init__(self, country):
        self.country = country
        self.leagues = []
        self.pairs = []
        self.sets = []
        self.fixes = []
        self.counter = collections.Counter()

    def league(self, title, tier, n, area, real=()):
        names = list(real)
        while len(names) < n:
            self.counter[area] += 1
            names.append("Club %s %03d" % (area, self.counter[area]))
        self.leagues.append({"title": title, "tier": tier, "clubs": names[:n]})
        return title

    def pair(self, upper, lower, n=2):
        self.pairs.append((upper, lower, n))

    def gset(self, lows, ups=None, reuse=None):
        auto = ups is None
        if auto:
            c = collections.Counter()
            for _ref, n, pref in lows:
                c[pref] += n
            ups = list(c.items())
        assert sum(n for _r, n in ups) == sum(n for _r, n, _p in lows)
        assert len(lows) <= MAX_SIDE
        self.sets.append((ups, lows, reuse, auto))

    def tree(self, nodes, promote=1):
        """nodes: (title or existing reg id, tier, size, parent, area[, promote]); size 0 = an
        existing league. A division alone under a league from tier 5 down goes as a pair, the
        rest in one set per tier"""
        kids = collections.Counter(n[3] for n in nodes if n[3] is not None)
        by_tier = collections.defaultdict(list)
        for node in nodes:
            ref, tier, size, parent, area = node[:5]
            pr = node[5] if len(node) > 5 else promote
            if size:
                self.league(ref, tier, size, area)
            if parent is None:
                continue
            if kids[parent] == 1 and tier >= 5:
                self.pair(parent, ref, max(pr, 1))
            else:
                by_tier[tier].append((ref, pr, parent))
        for tier in sorted(by_tier):
            lows = by_tier[tier]
            for k in range(0, len(lows), MAX_SIDE):
                self.gset(lows[k:k + MAX_SIDE])


def split_sides(groups):
    """[(region, [lows])] -> sets of at most MAX_SIDE lows, cut at a region"""
    out, cur = [], []
    for _region, lows in groups:
        if cur and len(cur) + len(lows) > MAX_SIDE:
            out.append(cur)
            cur = []
        cur += lows
    if cur:
        out.append(cur)
    return out


def spread(children, parents):
    """each child under a parent of the same unit, in turn"""
    return [(c, parents[k % len(parents)]) for k, c in enumerate(children)]


# --- Francia --------------------------------------------------------------------------------
FR_REGIONS = [
    ("Auvergne Rhône Alpes", [1643, 1644], [(d, "Départemental", 5) for d in (
        "Ain", "Allier", "Cantal", "Drôme-Ardèche", "Haute-Loire", "Haute-Savoie-Pays de Gex", "Isère",
        "Loire", "Lyon Métropole-Rhône", "Puy-de-Dôme", "Savoie")]),
    ("Bourgogne-Franche Comté", [1645, 1646], [(d, "Départemental", 4) for d in (
        "Côte-d'Or", "Doubs-Territoire de Belfort", "Haute-Saône", "Jura", "Nièvre", "Saône-et-Loire", "Yonne")]),
    ("Bretagne", [1647, 1648], [("Côtes-d'Armor", "Départemental", 4), ("Finistère", "Départemental", 4),
                                ("Ille-et-Vilaine", "Départemental", 5), ("Morbihan", "Départemental", 4)]),
    ("Centre Val de Loire", [1649], [("Cher", "Départemental", 5), ("Eure-et-Loir", "Départemental", 4),
                                     ("Indre", "Départemental", 5), ("Indre-et-Loire", "Départemental", 5),
                                     ("Loiret", "Départemental", 5), ("Loir-et-Cher", "Départemental", 4)]),
    ("Corse", [1650], []),
    ("Grand Est", [1651, 1652, 1653], [("Alsace", "District", 9), ("Ardennes", "Départemental", 4),
                                       ("Aube", "Départemental", 3), ("Haute-Marne", "Départemental", 4),
                                       ("Marne", "District", 4), ("Meurthe-et-Moselle", "Division", 4),
                                       ("Meuse", "Division", 3), ("Moselle", "Division", 4),
                                       ("Vosges", "Division", 4)]),
    ("Hauts de France", [1654, 1655], [("Aisne", "Départemental", 5), ("Artois", "Départemental", 7),
                                       ("Côte d'Opale", "Départemental", 7), ("Escaut", "Départemental", 7),
                                       ("Flandres", "Départemental", 7), ("Oise", "Départemental", 5),
                                       ("Somme", "Départemental", 7)]),
    ("Méditerranée", [1656], [("Alpes", "District", 3), ("Côte d'Azur", "District", 5),
                              ("Provence", "Départemental", 4), ("Grand Vaucluse", "District", 4),
                              ("Var", "Départemental", 4)]),
    ("Normandie", [1657, 1658], [(d, "Départemental", 4) for d in (
        "Calvados", "Eure", "Manche", "Orne", "Seine-Maritime")]),
    ("Nouvelle Aquitaine", [1659, 1660], [
        ("Charente", "Départemental", 5), ("Charente-Maritime", "Départemental", 4),
        ("Corrèze", "Départemental", 4), ("Creuse", "Départemental", 4), ("Deux-Sèvres", "Départemental", 5),
        ("Dordogne-Périgord", "Départemental", 4), ("Gironde", "Départemental", 4),
        ("Haute-Vienne", "Départemental", 5), ("Landes", "Départemental", 4),
        ("Lot-et-Garonne", "Départemental", 4), ("Pyrénées-Atlantiques", "Départemental", 4),
        ("Vienne", "Départemental", 6)]),
    ("Occitanie", [1661, 1662], [
        ("Ariège", "Départemental", 4), ("Aude", "Départemental", 4), ("Aveyron", "Départemental", 6),
        ("Haute-Garonne", "Départemental", 5), ("Hautes-Pyrénées", "Départemental", 4),
        ("Gard-Lozère", "Départemental", 4), ("Gers", "Départemental", 3), ("Hérault", "Départemental", 5),
        ("Lot", "Division", 4), ("Pyrénées-Orientales", "Départemental", 4), ("Tarn", "Division", 4),
        ("Tarn-et-Garonne", "Départemental", 5)]),
    ("Paris Ile de France", [1663, 1664], [
        ("Essonne", "Départemental", 5), ("Hauts-de-Seine", "Départemental", 6),
        ("Seine-et-Marne", "Départemental", 4), ("Seine-Saint-Denis", "Départemental", 5),
        ("Val d'Oise", "Départemental", 4), ("Val-de-Marne", "Départemental", 4),
        ("Yvelines", "Départemental", 6)]),
    ("Pays de la Loire", [1665, 1666], [
        ("Loire-Atlantique", "Départemental", 5), ("Maine-et-Loire", "Maine", 5),
        ("Mayenne", "Départemental", 4), ("Sarthe", "Départemental", 4), ("Vendée", "Division", 5)]),
]
MAINE = ["Première Division", "Deuxième Division", "Troisième Division", "Quatrième Division",
         "Cinquième Division"]


def france():
    p = Plan(208)
    r1_lows, d1_lows = [], []
    r1_ups = []
    for region, r1, districts in FR_REGIONS:
        r2 = p.league("Regional 2 %s" % region, 7, 14, region)
        r3 = p.league("Regional 3 %s" % region, 8, 14, region)
        r1_lows.append((r2, len(r1), r1[0]))
        r1_ups += [(g, 1) for g in r1]
        p.pair(r2, r3)
        if region == "Corse":
            p.pair(r3, p.league("Regional 4 Corse", 9, 12, region))
        for district, kind, depth in districts:
            prev = None
            for k in range(depth):
                title = ("%s %s" % (MAINE[k], district) if kind == "Maine"
                         else "%s %d %s" % (kind, k + 1, district))
                cur = p.league(title, 9 + k, 12, district)
                if prev is None:
                    d1_lows.append((cur, 1, r3))
                else:
                    p.pair(prev, cur)
                prev = cur
    p.gset(r1_lows, ups=r1_ups)
    p.gset(d1_lows)
    return p


# --- Italia ---------------------------------------------------------------------------------
# región, Eccellenza, Promozione, Prima, Seconda, Terza (None = la página no lo da), grupos de Serie D
IT_REGIONS = [
    ("Liguria", 1, 2, None, None, None, "A"),
    ("Piemonte-Valle d'Aosta", 2, 4, 8, 16, 17, "AA"),
    ("Lombardia", 3, 7, 12, 25, 34, "ABB"),
    ("Trentino-Alto Adige", 1, 2, None, None, None, "C"),
    ("Veneto", 2, 4, 8, 16, 19, "CC"),
    ("Friuli-Venezia Giulia", 1, 2, None, None, None, "C"),
    ("Emilia-Romagna", 2, 4, 8, 18, 20, "DD"),
    ("Toscana", 2, 3, 6, 12, 17, "DE"),
    ("Umbria", 1, 2, None, None, None, "E"),
    ("Marche", 1, 2, 4, None, None, "F"),
    ("Abruzzo", 1, 2, 4, 7, 12, "F"),
    ("Molise", 1, 1, None, None, None, "F"),
    ("Lazio", 2, 4, 8, 13, 15, "GG"),
    ("Sardegna", 1, 2, None, None, None, "G"),
    ("Campania", 2, 4, 8, 18, 23, "HI"),
    ("Puglia", 1, 2, 3, 4, 11, "H"),
    ("Basilicata", 1, 1, None, None, None, "H"),
    ("Calabria", 1, 2, 4, 8, 12, "I"),
    ("Sicilia", 2, 4, 10, 7, 13, "II"),
]
SERIE_D = {chr(65 + k): 1680 + k for k in range(9)}
IT_LEVELS = [("Eccellenza", 5, 16), ("Promozione", 6, 16), ("Prima Categoria", 7, 14),
             ("Seconda Categoria", 8, 12), ("Terza Categoria", 9, 10)]


def italy():
    p = Plan(215)
    per_level = [[] for _ in IT_LEVELS]
    for region, *counts, serie_d in IT_REGIONS:
        filled = []
        for k, c in enumerate(counts):
            filled.append(c if c is not None else (filled[-1] * 2 if k == 2 else filled[-1]))
        parents = [SERIE_D[x] for x in serie_d]
        for k, ((level, tier, size), n) in enumerate(zip(IT_LEVELS, filled)):
            groups = [p.league("%s %s%s" % (level, region, s), tier, size, region) for s in suffixes(n)]
            per_level[k].append((region, [(g, 1, par) for g, par in spread(groups, parents)]))
            parents = groups
    for k, groups in enumerate(per_level):
        for j, lows in enumerate(split_sides(groups)):
            p.gset(lows, reuse=45 if (k, j) == (2, 0) else None)
    for g in (1689, 1690, 1691, 1692):
        p.fixes.append((g, {"tier": "7"}))
    return p


# --- Alemania -------------------------------------------------------------------------------
def germany():
    p = Plan(210)
    bremen = p.league("Bremen-Liga", 5, 16, "Bremen")
    p.fixes.append(("gset43", (bremen, 1, 1358)))
    lows = []
    for title, area, up in [
            ("Verbandsliga Mecklenburg-Vorpommern", "Mecklenburg-Vorpommern", 1675),
            ("Brandenburg-Liga", "Brandenburg", 1675), ("Berlin-Liga", "Berlin", 1675),
            ("Verbandsliga Sachsen-Anhalt", "Sachsen-Anhalt", 1676), ("Thüringenliga", "Thüringen", 1676),
            ("Sachsenliga", "Sachsen", 1676), ("Rheinlandliga", "Rheinland", 1677),
            ("Saarlandliga", "Saarland", 1677), ("Verbandsliga Südwest", "Südwest", 1677),
            ("Verbandsliga Baden", "Baden", 1667), ("Verbandsliga Südbaden", "Südbaden", 1667),
            ("Verbandsliga Württemberg", "Württemberg", 1667)]:
        lows.append((p.league(title, 6, 16, area), 1, up))
    p.gset(lows)
    return p


# --- Portugal -------------------------------------------------------------------------------
PT_CDP = {"A": 1693, "B": 1694, "C": 1695, "D": 1696}
PT = [
    ("Porto", "A", [("Liga Pro", [18]), ("Divisão de Elite", [16, 16]), ("Divisão de Honra", [16, 16, 16]),
                    ("1.ª Divisão", [14, 14, 14, 14, 14])], " Série %d"),
    ("Braga", "A", [("Pró-Nacional", [18]), ("Divisão de Honra", [16, 16]),
                    ("1.ª Divisão", [14, 14, 14, 14, 13, 13])], " Série %s"),
    ("Viana do Castelo", "A", [("1.ª Divisão", [16]), ("2.ª Divisão", [18])], ""),
    ("Vila Real", "A", [("Divisão de Honra", [19])], ""),
    ("Bragança", "A", [("Divisão de Honra", [10])], ""),
    ("Aveiro", "B", [("Campeonato SABSEG", [18]), ("1.ª Divisão", [14, 14]), ("2.ª Divisão", [13, 12, 12])],
     "zona"),
    ("Viseu", "B", [("Divisão de Honra", [16]), ("1.ª Divisão", [10, 9, 9])], "zona"),
    ("Coimbra", "B", [("Divisão Elite", [14]), ("Divisão de Honra", [14]), ("2.ª Divisão", [18])], ""),
    ("Guarda", "B", [("1.ª Divisão", [14]), ("2.ª Divisão", [8])], ""),
    ("Madeira", "B", [("Divisão de Honra", [12]), ("1.ª Divisão", [13])], ""),
    ("Leiria", "C", [("Campeonato Lizsport", [16]), ("1.ª Divisão", [12, 11])], " Série %s"),
    ("Santarém", "C", [("1.ª Divisão", [16]), ("2.ª Divisão", [13, 12])], " Série %s"),
    ("Lisboa", "C", [("1.ª Divisão", [16]), ("2.ª Divisão", [16, 16]), ("3.ª Divisão", [16, 16, 16])],
     " Série %d"),
    ("Castelo Branco", "C", [("Liga Imotroféu", [9])], ""),
    ("Portalegre", "C", [("Liga Maxfinance Interior", [6])], ""),
    ("Angra do Heroísmo", "C", [("Campeonato de Futebol dos Açores", [10]), ("Campeonato Ilha Graciosa", [6])],
     ""),
    ("Ponta Delgada", "C", [("Campeonato São Miguel", [10])], ""),
    ("Horta", "C", [("Campeonato AFH", [5])], ""),
    ("Setúbal", "D", [("1.ª Divisão", [16]), ("2.ª Divisão", [16])], ""),
    ("Évora", "D", [("Divisão de Elite", [10]), ("Liga AFE", [11, 11])], " Série %s"),
    ("Beja", "D", [("1.ª Divisão", [12]), ("2.ª Divisão", [12, 11, 11])], " Série %s"),
    ("Algarve", "D", [("1.ª Divisão", [12]), ("2.ª Divisão", [10, 9])], "algarve"),
]
ZONES = {2: ["Norte", "Sul"], 3: ["Norte", "Centro", "Sul"]}


def portugal():
    p = Plan(228)
    p.fixes += [(1364, {"tier": "3", "above": "408", "promote": "1", "demote": "2", "group": "46"}),
                (1697, {"tier": "3", "above": "408", "promote": "1", "demote": "2", "group": "46"}),
                (408, {"demote": "2"})]
    for cdp, liga3 in ((1693, 1364), (1694, 1364), (1695, 1697), (1696, 1697)):
        p.fixes.append((cdp, {"tier": "4", "above": str(liga3), "promote": "1", "group": "25"}))
    p.fixes.append(("gset46", "gset 46 up=408:2 low=1364:1:408,1697:1:408"))
    p.fixes.append(("gset25", "gset 25 up=1364:2,1697:2 low=1693:1:1364,1694:1:1364,1695:1:1697,1696:1:1697"))
    levels = collections.defaultdict(list)
    for assoc, cdp, divs, style in PT:
        parents = [PT_CDP[cdp]]
        for k, (name, sizes) in enumerate(divs):
            n = len(sizes)
            if n == 1:
                sfx = [""]
            elif style == "zona":
                sfx = [" Zona " + z for z in ZONES[n]]
            elif style == "algarve":
                sfx = [" Série Barlavento", " Série Sotavento"]
            elif "%d" in style:
                sfx = [style % (j + 1) for j in range(n)]
            else:
                sfx = [style % chr(65 + j) for j in range(n)]
            groups = [p.league("AF %s %s%s" % (assoc, name, s), 5 + k, size, assoc)
                      for s, size in zip(sfx, sizes)]
            levels[k].append((assoc, [(g, 1, par) for g, par in spread(groups, parents)]))
            parents = groups
    for k in sorted(levels):
        for lows in split_sides(levels[k]):
            p.gset(lows)
    return p


# --- Bélgica --------------------------------------------------------------------------------
# provincia, nombre neerlandés/francés de cada nivel, división 3 encima, grupos de P2, P3, P4
BE = [
    ("West-Vlaanderen", "Provinciale West-Vlaanderen", "nl", 1753, [2, 3, 4]),
    ("Oost-Vlaanderen", "Provinciale Oost-Vlaanderen", "nl", 1753, [3, 5, 5]),
    ("Antwerpen", "Provinciale Antwerpen", "nl", 1754, [2, 4, 5]),
    ("Limburg", "Provinciale Limburg", "nl", 1754, [3, 4, 4]),
    ("Brabant", "Provinciale Brabant", "fr", 1755, [3, 6, 9]),
    ("Hainaut", "Provinciale Hainaut", "fr", 1755, [3, 5, 8]),
    ("Namur", "Provinciale Namur", "fr", 1756, [2, 3, 4]),
    ("Luxembourg", "Provinciale Luxembourg", "fr", 1756, [3, 5, 0]),
    ("Liège", "Provinciale Liège", "fr", 1756, [3, 5, 6]),
]
BE_REAL = {"Namur": "Namur Provincial Division", "Brabant": "Brabant Bruxelles Provincial Division (ACFF)"}
BE_SIZE = [16, 14, 14, 12]


def belgium(newlife=None):
    p = Plan(197)
    real = collections.defaultdict(list)
    if newlife:
        for z in sorted(Path(newlife).glob("NewLife-*.zip")):
            with zipfile.ZipFile(z) as f:
                if "clubs.csv" in f.namelist():
                    for r in csv.DictReader(io.TextIOWrapper(f.open("clubs.csv"), "utf-8-sig")):
                        for prov, league in BE_REAL.items():
                            if r["country"] == "197" and r["league"] == league and r["in_game"] == "0":
                                real[prov].append("nl:" + r["newlife_id"])
    levels = collections.defaultdict(list)
    for prov, name, lang, d3, counts in BE:
        pool = real.get(prov, [])
        parents = [d3]
        for k, n in enumerate([1] + counts):
            if not n:
                break
            ordinal = ["1ste", "2de", "3de", "4de"][k] if lang == "nl" else ["1re", "2e", "3e", "4e"][k]
            groups = []
            for s in suffixes(n):
                take, pool = pool[:BE_SIZE[k]], pool[BE_SIZE[k]:]
                groups.append(p.league("%s %s%s" % (ordinal, name, s), 6 + k, BE_SIZE[k], prov, take))
            levels[k].append((prov, [(g, 1, par) for g, par in spread(groups, parents)]))
            parents = groups
    for k in sorted(levels):
        for lows in split_sides(levels[k]):
            p.gset(lows)
    return p


# --- Hungría --------------------------------------------------------------------------------
# vármegye, NB III encima, y por nivel (I. a IV. osztály) los grupos (nombre o "", clubes)
HU_NB3 = {"NE": 433, "NW": 434, "SE": 435, "SW": 436}
HU = [
    ("Bács-Kiskun", "SE", [[("", 16)], [("Északi", 16), ("Déli", 16)],
                           [("Északi", 16), ("Közép", 15), ("Déli", 15)]]),
    ("Békés", "SE", [[("", 16)], [("", 16)], [("A", 15), ("B", 10)]]),
    ("Borsod-Abaúj-Zemplén", "NE", [[("", 18)], [("Északi", 16), ("Keleti", 16), ("Közép", 16)],
                                    [(g, 12) for g in ("Miskolci", "Encsi", "Szerencsi", "Zempléni",
                                                       "Kazincbarcikai", "Mezőcsáti")]]),
    ("Budapesti", "NW", [[("", 18)], [("", 16)], [("Első", 8), ("Második", 8)],
                         [("Első", 16), ("Második", 16)]]),
    ("Csongrád-Csanád", "SE", [[("", 16)], [("", 14)], [("Homokháti", 11), ("Tisza-Maros", 10)]]),
    ("Fejér", "SW", [[("", 16)], [("Atlantic", 16), ("Femol", 16)],
                     [("Északi", 13), ("Közép", 14), ("Déli", 13)]]),
    ("Győr-Moson-Sopron", "NW", [[("", 16)], [("Győri", 16), ("Soproni", 16), ("Mosonmagyaróvári", 16)],
                                 [("Győri", 16), ("Kapuvári", 18), ("Mosonmagyaróvári", 16), ("Csornai", 18)],
                                 [("", 6)]]),
    ("Hajdú-Bihar", "NE", [[("", 18)], [("", 16)], [("Nyugati", 8), ("Keleti", 8)]]),
    ("Heves", "NE", [[("", 16)], [("Nyugati", 17), ("Keleti", 16)], [("", 15)]]),
    ("Jász-Nagykun-Szolnok", "SE", [[("", 18)], [("", 18)], [("", 16)]]),
    ("Komárom-Esztergom", "NW", [[("", 16)], [("", 15)], [("Északi", 11), ("Déli", 10)]]),
    ("Nógrád", "NE", [[("Nyugati", 11), ("Keleti", 12)], [("Déli", 10), ("Keleti", 14), ("Nyugati", 16)],
                      [("Balassagyarmati", 13), ("Rétsági", 13)]]),
    ("Pest", "SE", [[("", 16)], [("Ro-La Kft.", 14), ("Vabu Sport", 14), ("Vésnők Kft.", 14)],
                    [("Gödöllői", 14), ("Monori", 12), ("Nagykátai", 12), ("Ráckevei", 10), ("Szentendrei", 12),
                     ("Váci", 14)]]),
    ("Somogy", "SW", [[("", 16)], [("Északi", 16), ("Déli", 16)], [("Balaton", 12), ("Kapos", 12),
                                                                    ("Dél-Somogy", 12)], [("", 13)]]),
    ("Szabolcs-Szatmár-Bereg", "NE", [[("", 16)], [("Első", 16), ("Második", 16), ("Harmadik", 16)],
                                      [("Nyíregyházi", 12), ("Kisvárdai", 12), ("Fehérgyarmati", 12),
                                       ("Mátészalkai", 14), ("Vásárosnaményi", 10)],
                                      [("Nyíregyházi", 16), ("Fehérgyarmati", 12)]]),
    ("Tolna", "SW", [[("", 16)], [("", 16)], [("Nyugati", 16), ("Keleti", 16)]]),
    ("Vas", "NW", [[("", 16)], [("Szombathelyi", 16), ("Körmendi", 16), ("Sárvári", 14)],
                   [("Szombathely-Nyugati", 16), ("Szombathely-Északi", 16), ("Sárvári", 14)]]),
    ("Veszprém", "NW", [[("", 16)], [("Nyugati", 14), ("Keleti", 15)], [("", 12)], [("", 10)]]),
    ("Zala", "SW", [[("", 16)], [("Északi", 16), ("Déli", 16)],
                    [("Északi", 15), ("Déli", 16), ("Közép", 16), ("Keleti", 16), ("Nyugati", 14)]]),
]
HU_LEVEL = ["I.", "II.", "III.", "IV."]


def hungary():
    p = Plan(212)
    nodes = [(961, 4, 0, 436, "Baranya")]
    for county, zone, levels in HU:
        parents = [HU_NB3[zone]]
        for k, groups in enumerate(levels):
            here = []
            for name, size in groups:
                title = "%s vármegyei %s osztály%s" % (county, HU_LEVEL[k], " %s csoport" % name if name else "")
                here.append(title)
            for title, (name, size), parent in zip(here, groups, [x[1] for x in spread(here, parents)]):
                nodes.append((title, 4 + k, size, parent, county))
            parents = here
    for name, size in (("Mohácsi", 15), ("Szigetvári", 16)):
        nodes.append(("Baranya vármegyei IV. osztály %s csoport" % name, 7, size, 963, "Baranya"))
    p.tree(nodes)
    return p


# --- Croacia --------------------------------------------------------------------------------
HR_TOP = [("4. NL Rijeka", 14, 939), ("4. NL Središte Zagreb A", 16, 936), ("4. NL Središte Zagreb B", 16, 936),
          ("MŽNL Osijek-Vinkovci", 16, 938), ("MŽNL Brod-Požega", 14, 938)]
# condado, liga encima del nivel 6, y por nivel 6-9: (nombre, [clubes de cada grupo])
HR = [
    ("Istria", ["4. NL Rijeka"], [("Elite League of Istria County", [14]), ("First League of Istria County", [12]),
                                  ("Second League of Istria County", [10, 9])]),
    ("Primorje-Gorski Kotar", ["4. NL Rijeka"], [("First League of Primorje-Gorski Kotar County", [14]),
                                                 ("Second League of Primorje-Gorski Kotar County", [7])]),
    ("Lika-Senj", ["4. NL Rijeka"], [("League of Lika-Senj County", [7])]),
    ("Zagreb", ["4. NL Središte Zagreb A"], [("First League of Zagreb", [16]), ("Second League of Zagreb", [13])]),
    ("Zagreb County", ["4. NL Središte Zagreb B"], [("Premier League of Zagreb County", [18]),
                                                    ("Unified First League of Zagreb County", [16]),
                                                    ("Second League of Zagreb County", [12, 11])]),
    ("Sisak-Moslavina", ["4. NL Središte Zagreb A"], [("First League of Sisak-Moslavina County", [14]),
                                                      ("Second League of Sisak-Moslavina County", [11, 11])]),
    ("Karlovac", ["4. NL Središte Zagreb B"], [("First League of Karlovac County", [8]),
                                               ("Second League of Karlovac County", [13])]),
    ("Krapina-Zagorje", ["4. NL Središte Zagreb A"], [("First League of Krapina-Zagorje County", [10]),
                                                      ("Second League of Krapina-Zagorje County", [10])]),
    ("Međimurje", [940], [("Premier League of Međimurje County", [14]), ("First League of Međimurje County", [14]),
                          ("Second League of Međimurje County", [14]), ("Third League of Međimurje County", [8, 8])]),
    ("Varaždin", [940], [("Elite League of Varaždin County", [12]), ("First League of Varaždin County", [12]),
                         ("Second League of Varaždin County", [14]), ("Third League of Varaždin County", [9, 9])]),
    ("Bjelovar-Bilogora", [940], [("First League of Bjelovar-Bilogora County", [14]),
                                  ("Second League of Bjelovar-Bilogora County", [14]),
                                  ("Third League of Bjelovar-Bilogora County", [12, 12])]),
    ("Koprivnica-Križevci", [940], [("Elite League of Koprivnica-Križevci County", [14]),
                                    ("First League of Koprivnica-Križevci County", [14]),
                                    ("Second League of Koprivnica-Križevci County", [14]),
                                    ("Third League of Koprivnica-Križevci County", [12])]),
    ("Virovitica-Podravina", [940], [("Premier League of Virovitica-Podravina County", [13]),
                                     ("First League of Virovitica-Podravina County", [14]),
                                     ("Second League of Virovitica-Podravina County", [10, 9]),
                                     ("Third League of Virovitica-Podravina County", [7, 7])]),
    ("Osijek-Baranja", ["MŽNL Osijek-Vinkovci"], [("First League of Osijek-Baranja County", [16]),
                                                  ("Second League of Osijek-Baranja County", [12, 12, 12, 12, 12, 11]),
                                                  ("Third League of Osijek-Baranja County", [9, 9, 9, 9])]),
    ("Vukovar-Syrmia", ["MŽNL Osijek-Vinkovci"], [("First League of Vukovar-Syrmia County", [16]),
                                                  ("Second League of Vukovar-Syrmia County", [11, 11, 10]),
                                                  ("Third League of Vinkovci", [10])]),
    ("Brod-Posavina", ["MŽNL Brod-Požega"], [("First League of Brod-Posavina County", [14]),
                                             ("Second League of Brod-Posavina County", [12, 12]),
                                             ("Third League of Brod-Posavina County", [11, 11])]),
    ("Požega-Slavonia", ["MŽNL Brod-Požega"], [("First League of Požega-Slavonia County", [12]),
                                               ("Second League of Požega-Slavonia County", [11])]),
    ("Dubrovnik-Neretva", [937], [("First League of Dubrovnik-Neretva County", [12]),
                                  ("Second League of Dubrovnik-Neretva County", [9])]),
    ("Split-Dalmatia", [937], [("First League of Split-Dalmatia County", [14]),
                               ("Second League of Split-Dalmatia County", [10]),
                               ("Championship of the island of Hvar", [9])]),
    ("Šibenik-Knin", [937], [("First League of Šibenik-Knin County", [7])]),
    ("Zadar", [937], [("First League of Zadar County", [14]), ("Second League of Zadar County", [9])]),
]


def croatia():
    p = Plan(200)
    nodes = [(t, 5, n, up, "4NL " + t.split()[-1]) for t, n, up in HR_TOP]
    for county, parents, levels in HR:
        for k, (name, sizes) in enumerate(levels):
            titles = [name + s for s in suffixes(len(sizes))]
            for (title, parent), size in zip(spread(titles, parents), sizes):
                nodes.append((title, 6 + k, size, parent, county))
            parents = titles
    p.tree(nodes)
    return p


# --- México ---------------------------------------------------------------------------------
def mexico():
    p = Plan(124)
    tdp = ["Liga TDP Grupo %d" % (k + 1) for k in range(17)]
    nodes = [(t, 6, 14, 1891, "TDP", 1 if k < 4 else 0) for k, t in enumerate(tdp)]
    for z in range(8):
        nodes.append(("Sector Amateur Zona %d" % (z + 1), 7, 16, tdp[z * 2], "Amateur Zona %d" % (z + 1)))
    p.tree(nodes)
    return p


# --- Estados Unidos (ligas cerradas: sin enlaces) -------------------------------------------
def usa():
    p = Plan(135)
    p.league("National Independent Soccer Association", 3, 8, "NISA")
    for conf in ("Northeast", "Mid Atlantic", "South Atlantic", "Southeast", "Great Lakes", "Central",
                 "Mountain", "Western"):
        p.league("USL League Two %s" % conf, 4, 14, "USL2 " + conf)
    for conf in ("Midwest", "Northeast", "Southeast", "Mid-Atlantic", "Great Lakes", "Southwest"):
        p.league("NPSL %s" % conf, 4, 12, "NPSL " + conf)
    for g, n in (("East", 13), ("West", 12)):
        p.league("NISA Nation %s" % g, 5, n, "NISA Nation " + g)
    return p


# --- Rusia ----------------------------------------------------------------------------------
def russia():
    p = Plan(230)
    nodes = [(g, 3, 0, 411, "") for g in (2452, 2453, 2454)]
    zones = ["Noroeste", "Anillo de Oro", "Centro (Moscú)", "Centro (Óblast de Moscú)", "Sur", "Chernozemye",
             "Urales y Siberia Occidental", "Privolzhye", "Lejano Oriente", "Siberia"]
    for k, z in enumerate(zones):
        nodes.append(("Liga Amateur de Rusia %s" % z, 4, 14, (2452, 2453, 2454)[k % 3], "LFL " + z))
    p.tree(nodes)
    return p


# --- Turquía --------------------------------------------------------------------------------
def turkey():
    p = Plan(190)
    nodes = [("Bölgesel Amatör Lig %d. Grup" % (k + 1), 5, 14, (941, 942, 943)[k % 3], "BAL %d" % (k + 1))
             for k in range(12)]
    p.tree(nodes)
    return p


# --- Dinamarca ------------------------------------------------------------------------------
def denmark():
    p = Plan(203)
    nodes = [(2502, 4, 0, 364, "")]
    ds = ["Danmarksserien Pulje %d" % (k + 1) for k in range(4)]
    nodes += [(t, 5, 10, 2502, "Danmarksserien") for t in ds]
    six = {"København": [("Københavnsserien", [14])], "Sjælland": [("Sjællandsserien", [14, 14])],
           "Fyn": [("Fynsserien", [14])], "Jylland": [("Jyllandsserien 1", [8, 8]), ("Jyllandsserien 2", [8, 8, 8])]}
    region_top = {}
    k = 0
    for region, divs in six.items():
        region_top[region] = []
        for name, sizes in divs:
            for s, size in zip(suffixes(len(sizes)), sizes):
                nodes.append((name + s, 6, size, ds[k % 4], region))
                region_top[region].append(name + s)
                k += 1
    low = [  # región, padre (región de nivel 6), nombre, [clubes por división] de los niveles 7-11
        ("København", "København", [("DBU Københavns Serie 1", [13, 13]), ("DBU Københavns Serie 2", [13] * 3),
                                    ("DBU Københavns Serie 3", [13] * 5), ("DBU Københavns Serie 4", [11] * 9),
                                    ("DBU Københavns Serie 5", [9] * 4)]),
        ("Bornholm", "København", [("Bornholmsserien", [8]), ("DBU Bornholms Serie 1/2", [8]),
                                   ("DBU Bornholms Serie 3", [12])]),
        ("Sjælland", "Sjælland", [("DBU Sjællands Serie 1", [14, 14]), ("DBU Sjællands Serie 2", [12] * 4),
                                  ("DBU Sjællands Serie 3", [12] * 8), ("DBU Sjællands Serie 4", [12] * 12),
                                  ("DBU Sjællands Serie 5", [12] * 10)]),
        ("Lolland-Falster", "Sjælland", [("Lolland-Falsterserien", [8]), ("DBU Lolland-Falsters Serie 1", [11]),
                                         ("DBU Lolland-Falsters Serie 2", [12]),
                                         ("DBU Lolland-Falsters Serie 3", [8, 8])]),
        ("Fyn", "Fyn", [("DBU Fyns Serie 1", [6] * 4), ("DBU Fyns Serie 2", [6] * 8), ("DBU Fyns Serie 3", [12] * 6),
                        ("DBU Fyns Serie 4", [12] * 8)]),
        ("Jylland", "Jylland", [("DBU Jyllands Serie 1", [8] * 6), ("DBU Jyllands Serie 2", [8] * 12),
                                ("DBU Jyllands Serie 3", [8] * 24), ("DBU Jyllands Serie 4", [8] * 48),
                                ("DBU Jyllands Serie 5", [6] * 65)]),
    ]
    for area, top, divs in low:
        parents = region_top[top]
        for j, (name, sizes) in enumerate(divs):
            titles = [name + s for s in suffixes(len(sizes))]
            for (title, parent), size in zip(spread(titles, parents), sizes):
                nodes.append((title, 7 + j, size, parent, area))
            parents = titles
    p.tree(nodes)
    return p


FIRST_BATCH = (208, 215, 210, 228, 197)


def plans(newlife=None):
    return [france(), italy(), germany(), portugal(), belgium(newlife), hungary(), croatia(), mexico(), usa(),
            russia(), turkey(), denmark()]


# --- spec -----------------------------------------------------------------------------------
def write_specs(folder, newlife, only=()):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    total = collections.Counter()
    for p in plans(newlife):
        if only and p.country not in only:
            continue
        spec ={"country": p.country,
                "leagues": [{"title": L["title"], "tier": L["tier"], "age": AGE, "clubs": L["clubs"]}
                            for L in p.leagues]}
        (folder / ("piramide-%d.json" % p.country)).write_text(json.dumps(spec, ensure_ascii=False, indent=1),
                                                                encoding="utf-8")
        clubs = sum(len(L["clubs"]) for L in p.leagues)
        matches = sum(len(L["clubs"]) * (len(L["clubs"]) - 1) for L in p.leagues)
        total.update(ligas=len(p.leagues), clubes=clubs, partidos=matches, pares=len(p.pairs), conjuntos=len(p.sets))
        print("país %d: %d ligas, %d clubes, %d partidos, %d pares, %d conjuntos, niveles hasta %d"
              % (p.country, len(p.leagues), clubs, matches, len(p.pairs), len(p.sets),
                 max(L["tier"] for L in p.leagues)))
    print(dict(total))


# --- link -----------------------------------------------------------------------------------
def kv_set(line, key, value):
    head, sep, name = line.partition(" name=")
    if re.search(r" %s=\S+" % key, head):
        head = re.sub(r" %s=\S+" % key, " %s=%s" % (key, value), head)
    else:
        head = head + " %s=%s" % (key, value)
    return head + sep + name


def link(root, apply):
    root = Path(root)
    wf = root / "fl26world.txt"
    module_wf = root.parent.parent / "modules/fl26world.txt"
    raw = wf.read_bytes()
    if module_wf.exists() and module_wf.read_bytes() != raw:
        raise SystemExit("los dos fl26world.txt no son iguales")
    eol = "\r\n" if b"\r\n" in raw else "\n"
    lines = raw.decode("utf-8-sig").splitlines()
    by_title, by_id, at = {}, {}, {}
    for j, l in enumerate(lines):
        if l.startswith("league "):
            rid = int(l.split()[1])
            title = l.split(" name=", 1)[1]
            if title in by_title and by_title[title] != rid:
                by_title[title] = None
            else:
                by_title.setdefault(title, rid)
            by_id[rid] = j
    ents = pesdb.wesys_unpack((root / "common/etc/pesdb/CompetitionEntry.bin").read_bytes())
    entries = collections.defaultdict(list)
    for o in range(0, len(ents), M.ENT):
        row = pesdb.entry_rows(bytes(ents[o:o + M.ENT]))[0]
        entries[row["comp"]].append(row["team"])
    gset_at = {}
    for j, l in enumerate(lines):
        if l.startswith("gset "):
            gset_at[int(l.split()[1])] = j
    next_k = max(max(gset_at) + 1, FIRST_SET)

    missing = []

    def rid_of(ref):
        if isinstance(ref, int):
            return ref
        r = by_title.get(ref)
        if r is None:
            missing.append(ref)
        return r

    def setf(rid, **kw):
        j = by_id[rid]
        for k, v in kw.items():
            lines[j] = kv_set(lines[j], k, v)

    def cid_of(rid):
        return int(re.search(r" cid=(\d+)", lines[by_id[rid]]).group(1))

    new_lines, homes, stats = [], {}, collections.Counter()
    for p in plans():
        for L in p.leagues:
            r = rid_of(L["title"])
            if r is not None:
                setf(r, tier=L["tier"])
        for upper, lower, n in p.pairs:
            u, w = rid_of(upper), rid_of(lower)
            if u is None or w is None:
                continue
            setf(w, above=u, promote=n)
            setf(u, demote=n)
            stats["pares"] += 1
        for fix in p.fixes:
            ref, what = fix
            if isinstance(ref, int):
                setf(ref, **what)
            elif ref == "gset43":
                title, n, up = what
                r = rid_of(title)
                j = gset_at[43]
                if r is not None and ":%d:" % r not in lines[j]:
                    lines[j] = lines[j].replace(" low=", " low=%d:%d:%d," % (r, n, up))
                    lines[j] = re.sub(r"(up=(?:\S*,)?)%d:(\d+)" % up,
                                      lambda m: "%s%d:%d" % (m.group(1), up, int(m.group(2)) + n), lines[j])
                    j_up = by_id[up]
                    old = int(re.search(r" demote=(\d+)", lines[j_up]).group(1))
                    setf(up, demote=old + n)
                    setf(r, above=up, promote=n, group=43)
                    homes[r] = entries[cid_of(r)]
            elif ref.startswith("gset"):
                lines[gset_at[int(ref[4:])]] = what
        for ups, lows, reuse, auto in p.sets:
            lows_r = [(rid_of(w), n, rid_of(pref)) for w, n, pref in lows]
            lows_r = [x for x in lows_r if x[0] is not None and x[2] is not None]
            if auto:
                c = collections.Counter()
                for _w, n, pref in lows_r:
                    c[pref] += n
                ups_r = list(c.items())
            else:
                ups_r = [(rid_of(u), n) for u, n in ups]
                ups_r = [x for x in ups_r if x[0] is not None]
            if sum(n for _u, n in ups_r) != sum(n for _w, n, _p in lows_r):
                raise SystemExit("conjunto descuadrado: %r" % (ups_r,))
            k = reuse if reuse is not None else next_k
            if reuse is None:
                next_k += 1
            for u, n in ups_r:
                setf(u, demote=n)
            for w, n, pref in lows_r:
                setf(w, above=pref, promote=n, group=k)
                homes[w] = entries[cid_of(w)]
            text = "gset %d up=%s low=%s" % (k, ",".join("%d:%d" % x for x in ups_r),
                                            ",".join("%d:%d:%d" % x for x in lows_r))
            if reuse is not None and reuse in gset_at:
                lines[gset_at[reuse]] = text
            else:
                new_lines.append(text)
            stats["conjuntos"] += 1
            stats["grupos"] += len(lows_r)
    have_home = {int(l.split()[1]) for l in lines if l.startswith("ghome ")}
    for w in sorted(homes):
        if w not in have_home and homes[w]:
            new_lines.append("ghome %d %s" % (w, ",".join(str(t) for t in homes[w])))
            stats["ghome"] += 1
    print(dict(stats), "| ligas sin encontrar: %d" % len(set(missing)))
    for t in sorted(set(missing))[:30]:
        print("  falta:", t)
    if not apply:
        print("ensayo: no se ha escrito nada")
        return
    last = max(j for j, l in enumerate(lines) if l.startswith(("gset ", "ghome ", "gborder ", "poff ")))
    lines[last + 1:last + 1] = new_lines
    bak = Path("D:/FL27-backups/piramides-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    shutil.copy2(wf, bak / "fl26world.txt")
    data = (b"\xef\xbb\xbf" if raw[:3] == b"\xef\xbb\xbf" else b"") + (eol.join(lines) + eol).encode("utf-8")
    wf.write_bytes(data)
    if module_wf.exists():
        shutil.copy2(module_wf, bak / "modules-fl26world.txt")
        module_wf.write_bytes(data)
    print("escrito; copia en", bak)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("spec")
    s.add_argument("folder")
    s.add_argument("--newlife")
    s.add_argument("--only", default="", help="países separados por comas")
    k = sub.add_parser("link")
    k.add_argument("root")
    k.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    if a.cmd == "spec":
        write_specs(a.folder, a.newlife, {int(x) for x in a.only.split(",") if x})
    else:
        link(a.root, a.apply)


if __name__ == "__main__":
    main()
