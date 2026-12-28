"""The Liga Profesional for mundo040.py (lab, 21/11/2026): the 2027 format (approved 29/10/2026; La Página Millonaria
30/10/2026, El Litoral) on the game's own league (reg 30: 30 clubs, one round, 29 rounds in FL27, its shipped calendar
every 11 days January to December).
  30 rounds   the 29 of the game's round robin + one more meeting of each "clásico o emparejamiento" pair (home and
              away over the year: "la revancha de cada clásico/interzonal"); the extra meeting is a tcup round of 15
              fixed pairs on its own day, counted in the table (izone) [adaptação: it is the Clausura's 15th round]
              [lab 02/12/2026: replaced by L27 below, 30 league matchdays from the first season, the clasicos' rematch
              is the 15th of the Clausura, on 31/10 -- no cup]
  dates       [25/12/2026] the AFA's 2027 fixture: Apertura 24/01 to 09/05, Clausura 04/07 to 07/11, the finals 06/06 and
              12/12 [adaptação: the play-offs' other days, not published, off the CONMEBOL finals' days]
  tables      the annual one is the game's; Apertura / Clausura are counted by fl26swiss (lhalf: the Clausura from zero)
  play-offs   the first 16 of each half: 1 v 16, 2 v 15 ... (bracket 1-16 / 8-9 / 4-13 / 5-12 / 2-15 / 7-10 / 3-14 /
              6-11), one match, the better placed at home to the quarter-finals [adaptação: the pages say only "1° vs.
              16°"], semi-finals and final neutral; a level match goes to penalties [adaptação: not stated]
  Trofeo      the Apertura's champion v the Clausura's, one match, neutral, extra time and penalties, 19/12 (reg. LPF 2026
              art. 20-23); the same champion twice: [pendente]
  pairs       the 2026 draw's pairs (Wikipedia, "Emparejamientos", read as consecutive pairs) [a confirmar for 2027]"""
APERTURA = ["01-24", "02-01", "02-07", "02-14", "02-21", "02-28", "03-07", "03-14", "03-21", "04-04", "04-11", "04-18",
            "04-25", "05-02", "05-09"]
CLAUSURA = ["07-04", "07-11", "07-18", "07-25", "08-01", "08-15", "08-22", "08-29", "09-05", "09-12", "09-19", "10-10",
            "10-17", "10-28", "11-07"]
# 25/12/2026 (the user): the days of the AFA's 2027 fixture (La Pagina Millonaria, A24, es.wikipedia), 28/03, 08/08, 26/09,
# 03/10 and 24/10 free. The 14th of the Clausura is on Wednesday 28/10, not Saturday 31/10: the game plays the
# Libertadores' and the Sudamericana's semi-finals on 24/10 and 31/10, their finals on 21/11 and 28/11 (0x14298da30, the days
# of its knockout), so the Clausura's first two play-off rounds are on Wednesdays too. The 2nd matchday stays on 01/02, not 31/01, the transfer deadline day
assert len(APERTURA) == len(CLAUSURA) == 15 and not {"01-31", "08-31"} & set(APERTURA + CLAUSURA)
# 22/12/2026 (the user: "que la primera temporada sea como la 2027 real"): the pairs of the 2027 fixture -- the 15 that meet
# twice in data/fixture_lpf_2027.txt
PAIRS = [("Boca Juniors", "River Plate"), ("Independiente", "Racing Club"), ("Huracán", "San Lorenzo"),
         ("Newell's Old Boys", "Rosario Central"), ("Estudiantes (LP)", "Gimnasia y Esgrima (LP)"),
         ("Gimnasia y Esgrima (M)", "Independiente Rivadavia"), ("Banfield", "Lanús"), ("Belgrano", "Talleres (C)"),
         ("Argentinos Juniors", "Platense"), ("Tigre", "Vélez Sarsfield"), ("Instituto", "Unión"),
         ("Atlético Tucumán", "Central Córdoba (SdE)"), ("Sarmiento (J)", "Defensa y Justicia"),
         ("Barracas Central", "Deportivo Riestra"), ("Godoy Cruz", "Deportivo Madryn")]
# The 30-matchday format (fl26swiss "l27", tools/native/fl26l27.h), from the first season: one round robin of 29 rounds,
# Apertura matchdays 1-15 and Clausura 16-30; the clasico pairs are a round of their own, drawn onto an Apertura date,
# and their rematch is the same Clausura date with home and away swapped (so the second meeting is a league matchday,
# not a cup). The draw of the pairs' order and sides is new every season and promoted clubs inherit a relegated club's rival.
# L27 is PAIRS in the order and with the sides of the world tested in game. The order only decides which fixture a given
# draw gives, not whether it is sound.
L27 = [("Defensa y Justicia", "Sarmiento (J)"), ("Central Córdoba (SdE)", "Atlético Tucumán"),
       ("Deportivo Riestra", "Barracas Central"), ("San Lorenzo", "Huracán"),
       ("Estudiantes (LP)", "Gimnasia y Esgrima (LP)"), ("Godoy Cruz", "Deportivo Madryn"), ("Newell's Old Boys", "Rosario Central"),
       ("Instituto", "Unión"), ("Vélez Sarsfield", "Tigre"), ("Talleres (C)", "Belgrano"),
       ("Platense", "Argentinos Juniors"), ("Independiente", "Racing Club"), ("Lanús", "Banfield"),
       ("Boca Juniors", "River Plate"), ("Gimnasia y Esgrima (M)", "Independiente Rivadavia")]
assert sorted(map(sorted, L27)) == sorted(map(sorted, PAIRS))
DATES_27 = APERTURA + CLAUSURA
# 25/12/2026: the league's clubs of indirect filiation, with their province; the rest are direct. A club that goes down keeps it:
# its rival in the Primera Nacional's promotion and the league under it
INDIRECT = {"Central Córdoba (SdE)": "Santiago del Estero", "Atlético Tucumán": "Tucumán", "Godoy Cruz": "Mendoza",
            "Gimnasia y Esgrima (M)": "Mendoza", "Independiente Rivadavia": "Mendoza", "Deportivo Madryn": "Chubut",
            "Instituto": "Córdoba", "Talleres (C)": "Córdoba", "Belgrano": "Córdoba"}
# 25/12/2026 (the user): the first season's continental entrants are the real ones of 2027 (La Nación, Infobae, Ámbito, Dec. 2026).
# Boca goes in as the Sudamericana's champion; then the places in their order: five groups of the Libertadores (Clausura, Apertura,
# Copa Argentina, annual table), its phase 2, six of the Sudamericana. From the second season on, the rules
FIRST_YEAR = 2026                                   # the game's year of the first season
FIRST_HOLDER = "Boca Juniors"
FIRST_LIB_HOLDER = 137                              # SE Palmeiras (a club of the game): without it a stand-in, often an Argentine one, has that place
FIRST_ORDER = ["River Plate", "Belgrano", "Platense", "Rosario Central", "Argentinos Juniors", "Independiente Rivadavia",
               "Gimnasia y Esgrima (LP)", "Vélez Sarsfield", "Instituto", "Lanús", "Estudiantes (LP)", "Barracas Central"]
assert len({FIRST_HOLDER, *FIRST_ORDER}) == 13 and {FIRST_HOLDER, *FIRST_ORDER} <= {x for p in PAIRS for x in p}
assert set(INDIRECT) <= {x for p in PAIRS for x in p}
BRACKET =[(1, 16), (8, 9), (4, 13), (5, 12), (2, 15), (7, 10), (3, 14), (6, 11)]


HA, HC = 11, 12      # the LPF's Apertura and Clausura halves in the world of all the countries (Uruguay 1-2, Paraguay 3-4, Venezuela 5-6, Colombia 7-8, Peru 9-10)


def H(half, pos): return ("half", half, pos)


def playoffs(code, name, half, days, fill):
    ties = [(0, H(half, a), H(half, b)) for a, b in BRACKET]
    ties += [(1, ("w", k, None), ("w", k + 1, None)) for k in range(0, 8, 2)]          # 8-11
    ties += [(2, ("w", 8, None), ("w", 9, None)), (2, ("w", 10, None), ("w", 11, None))]   # 12-13
    ties += [(3, ("w", 12, None), ("w", 13, None))]                                    # 14
    return dict(code=code, name=name, host="LPF", logo="LPF PlayOffs.png", et=False, pens=True, tier=1, fill=fill, flags=2,
                rounds=[(1, 0, d, None) for d in days], names=["Oitavas de final", "Quartas de final", "Semifinais", "Final"],
                ties=ties, rtie=[])


def TROFEO_GROUP(tcd):
    """the Apertura's and the Clausura's champions and runners-up, and the tie-break's winner"""
    return [("w", 14, "LPF-AP"), ("w", 14, "LPF-CP"), ("l", 14, "LPF-AP"), ("l", 14, "LPF-CP"), ("w", 0, tcd)]


CUPS = [
    playoffs("LPF-AP", "Apertura - Playoffs", HA, ["05-16", "05-23", "05-30", "06-06"], "05-10"),
    playoffs("LPF-CP", "Clausura - Playoffs", HC, ["11-18", "11-25", "12-05", "12-12"], "11-08"),
    # the same champion twice: the two runners-up meet three days before (one match, neutral, extra time, penalties)
    # and the winner plays the Trofeo; the same runner-up twice: it plays the Trofeo straight away (reg. LPF 2026 art. 20-23)
    dict(code="LPF-TCD", name="Trofeo - desempate", host="LPF", et=True, pens=True, tier=1, fill="12-13",
         rounds=[(1, 0, "12-16", None)], names=["Desempate dos vices"],
         ties=[(0, ("cond", 1, 0), ("cond", 2, 0))], groups=[TROFEO_GROUP("LPF-TCD")], rtie=[]),
    dict(code="LPF-TC", name="Trofeo de Campeones", host="LPF", et=True, pens=True, tier=1, fill="12-13",
         rounds=[(1, 0, "12-19", None)], names=["Trofeo de Campeones"],
         ties=[(0, ("w", 14, "LPF-AP"), ("cond", 3, 0))], groups=[TROFEO_GROUP("LPF-TCD")], rtie=[]),
]

# the source's names -> the game's (FL27 2026 database)
GAME_NAME = {"Boca Juniors": "CA Boca Juniors", "River Plate": "CA River Plate", "Independiente": "CA Independiente",
             "Racing Club": "Racing Club", "Huracán": "CA Huracán", "San Lorenzo": "CA San Lorenzo",
             "Newell's Old Boys": "Newell's Old Boys", "Rosario Central": "CA Rosario Central",
             "Estudiantes (LP)": "Estudiantes de la Plata", "Gimnasia y Esgrima (LP)": "Gimnasia La Plata",
             "Gimnasia y Esgrima (M)": "Gimnasia de Mendoza", "Independiente Rivadavia": "Independiente Rivadavia",
             "Banfield": "CA Banfield", "Lanús": "Club Atlético Lanús", "Belgrano": "Club Atlético Belgrano",
             "Talleres (C)": "Club Atlético Talleres", "Argentinos Juniors": "Argentinos Juniors", "Platense": "CA Platense",
             "Tigre": "Club Atlético Tigre", "Vélez Sarsfield": "CA Vélez Sarsfield",
             "Instituto": "Instituto AC Córdoba", "Godoy Cruz": "Godoy Cruz", "Deportivo Madryn": "Deportivo Madryn", "Atlético Tucumán": "Atlético Tucumán",
             "Central Córdoba (SdE)": "Central Córdoba SDE", "Sarmiento (J)": "CA Sarmiento", "Unión": "Club Atlético Unión",
             "Barracas Central": "CA Barracas Central", "Deportivo Riestra": "Deportivo Riestra",
             "Defensa y Justicia": "Defensa y Justicia"}

# the promedio's two seasons before the career. 22/12/2026: the career starts with the season 2027, so its "2024" is the real
# 2025 and its "2025" the real 2026 (32 matches each): the official table at the start of 2027
# (datos-reales-2027/promedios-lpf-2027.txt, the user). Godoy Cruz keeps its 2025 (its last year in the LPF), Gimnasia (M)
# has 2026 only, Deportivo Madryn starts from zero
PROM_SEED = {"Rosario Central": (66, 62), "Boca Juniors": (62, 63), "Argentinos Juniors": (57, 60), "River Plate": (53, 55),
             "Independiente Rivadavia": (43, 57), "Lanús": (50, 50), "Barracas Central": (49, 47), "Vélez Sarsfield": (40, 56),
             "Gimnasia y Esgrima (LP)": (38, 57), "Independiente": (47, 47), "San Lorenzo": (51, 41), "Huracán": (47, 44),
             "Instituto": (34, 55), "Racing Club": (53, 36), "Estudiantes (LP)": (42, 47), "Tigre": (49, 39),
             "Belgrano": (37, 49), "Defensa y Justicia": (38, 47), "Unión": (39, 42), "Sarmiento (J)": (35, 40),
             "Deportivo Riestra": (52, 23), "Talleres (C)": (34, 39), "Newell's Old Boys": (33, 38), "Platense": (35, 36),
             "Central Córdoba (SdE)": (42, 27), "Banfield": (35, 33), "Atlético Tucumán": (34, 32), "Gimnasia y Esgrima (M)": (None, 41),
             "Godoy Cruz": (29, None), "Deportivo Madryn": (None, None)}
PROM_PJ = {2024: 32, 2025: 32}


# ---- 22/12/2026: the clubs of the first season. The Liga Profesional is the game's own league (comp 22), so the recipe keeps
# the promoted clubs in the Primera Nacional and their places are traded here: (the recipe's club, its league, the game's club)
LPF_CID = 22
START_SWAPS = [("Godoy Cruz", "Primera Nacional", "CA Aldosivi"),
               ("Deportivo Madryn", "Primera Nacional Zona B", "Estudiantes de Río Cuarto")]
FIXTURE_YEAR = 2026     # the career's year whose fixture is given (fl26swiss l27fx): its first


def start_swaps(by, ents, names, log=print):
    """by: the plan's leagues, by name -- the ones changed are copies; ents: CompetitionEntry (changed in place); names:
    team id -> the game's name. The two clubs of each START_SWAPS trade every place"""
    import leaguebuilder as B, mkleague as M
    of = {names.get(int.from_bytes(ents[o:o + 4], "little")): int.from_bytes(ents[o:o + 4], "little")
          for o in range(0, len(ents), M.ENT) if M.ent_cid(ents, o) == LPF_CID}
    for up, lg, down in START_SWAPS:
        L = dict(by[lg])
        if up not in L["club_names"]:
            raise SystemExit("argentina: %s is not in the %s: the recipe has the clubs of 2026 -- tools/argentina/recipe_2027.py "
                             "gives it the 2027 ones" % (up, lg))
        k = L["club_names"].index(up)
        a, b = int(L["teams"][k]), of.get(down)
        done = a in of.values()                         # a run before: the entries are traded already
        if done and not b:
            b = next((t for t, n in names.items() if n == down), None)
        if not b:
            raise SystemExit("argentina: %s is not in the Liga Profesional" % down)
        L["teams"] = [b if t == a else t for t in L["teams"]]
        L["club_names"] = [down if j == k else n for j, n in enumerate(L["club_names"])]
        by[lg] = L
        na, nb = (0, 0) if done else B.exchange_entries(ents, a, b)
        log("argentina: %s (%d) in the Liga Profesional, %s (%d) in the %s (%d and %d entries)" % (up, a, down, b, lg, na, nb))


def fixture():
    """the 450 matches of data/fixture_lpf_2027.txt, (home, away) in the matchdays' order (the Apertura's 15, then the Clausura's)"""
    import os
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "fixture_lpf_2027.txt")
    out = []
    for l in open(path, encoding="utf-8"):
        if not l.startswith("#") and l.strip():
            half, md, h, a = l.strip().split(";")
            out.append((int(md) + (0 if half.lower().startswith("a") else 15), h, a))
    out.sort(key=lambda x: x[0])
    assert [x[0] for x in out] == [md for md in range(1, 31) for _ in range(15)]
    return [(h, a) for _md, h, a in out]
