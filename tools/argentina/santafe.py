"""Copa Federacion and Copa Santa Fe (Federacion Santafesina de Futbol), 30/11/2026 -- es.wikipedia "Copa Santa Fe 2026" and "Copa Federacion
Santafesina 2026" (read 30/11/2026); the clubs the world did not have are in the recipe's "Ligas Santafesinas 1..5" (exhibition, no season:
fl27/argentina/santafe/add_clubes_santafe.py). Every club is a fixed one (fl26swiss source 0x5: the club wherever it plays), so a club that
went up or down still plays its federation's cups [adaptacao: in reality the field follows the divisions of the year].

  CF-G  Copa Federacion, groups: 40 clubs, 10 zones of 4 (2026's), one round robin, 25/01 01/02 08/02
  CF-K  Copa Federacion, final phase: the 10 zone winners and the 6 best runners-up, two legs, penalties after the aggregate
        (octavos 22/02-01/03 reseeded 1v16 by the groups' table [adaptacao: the real pairings are not in the source], cuartos, semis, final
        to 12/04)
  SF    Copa Santa Fe, two legs (first named at home first) to the tercera etapa, then one match, the final in two legs; penalties, no
        extra time:
        1a etapa (03-10/05): the 38 of the regional leagues, 2026's 19 ties
        2a etapa (24-31/05): the 19 winners and Sportivo Suardi (Liga Regional San Francisco), 2026's 10 ties
        3a etapa (21/06-05/07): the 10 winners, 7 clubs of the AFA's divisions and Brown (San Vicente, Liga Rafaelina), and 7 of the Copa
            Federacion: [adaptacao] the winners of its octavos 1-7 -- one already in the field (2026: Atletico Tostado, finalist of the
            Federacion and in the Santa Fe from the 1a etapa) gives its place to the club it beat (fl26swiss TC_SRC_ALT); the ties are
            ordered so that every club that can be both is placed before the Federacion's
        octavos (19/07): the 12 winners and the 3 of the Liga Profesional (Newell's, Rosario Central, Union) and Colon
        cuartos (16/08), semifinais (13/09), final (31/10 and 21/11)"""
import os
import leaguebuilder as B
import andeskit as K
from andeskit import Wn, Ls, Rk, Tg, Fx

CODE = "FL_ASF_"
HOST = "Primera Nacional"
PREFIX = "Ligas Santafesinas"
# 02/12/2026 (GUIA-SANTAFE-LIGAS.md): the 19 leagues of the Federacion in the recipe (fl27/argentina/santafe/add_ligas_santafe.py), in menu order
LIGAS = ["Liga Santafesina", "Asociación Rosarina", "Liga Rafaelina", "Liga Esperancina", "Liga Cañadense", "Liga Venadense", "Liga Casildense",
         "Liga Regional del Sud", "Liga Departamental San Martín", "Liga Deportiva del Sur", "Liga Galvense", "Liga Interprovincial",
         "Liga Ocampense", "Liga Reconquistense", "Liga Ceresina", "Liga Paivense", "Liga Sanlorencina", "Liga Totorense", "Liga Verense"]
# SF2: Apertura and Clausura where the league plays them (the others: one annual tournament)
# 02/12/2026 (SF3): the leagues north to south -- the Copa Santa Fe's 1a etapa pairs each league's 1st with the next one's 2nd from 2027,
# the Copa Federacion's zones take the 3rd and 4th in this order
RING = ["Liga Ocampense", "Liga Reconquistense", "Liga Verense", "Liga Ceresina", "Liga Paivense", "Liga Santafesina", "Liga Esperancina",
        "Liga Rafaelina", "Liga Galvense", "Liga Departamental San Martín", "Liga Totorense", "Liga Sanlorencina", "Liga Cañadense",
        "Liga Casildense", "Asociación Rosarina", "Liga Regional del Sud", "Liga Deportiva del Sur", "Liga Interprovincial", "Liga Venadense"]
# SF4 (02/12/2026): each league's champion goes up to the Regional's Santa Fe zone of its area (Litoral Sur, zones 1-4 -- 2026's 12 Santa Fe
# places) [adaptacao: the zone by the league's area]; the clubs that play elsewhere in 2026 have their league as home (escolha_clubes.csv, "casa")
REGZONE = {"Liga Ocampense": 1, "Liga Reconquistense": 1, "Liga Verense": 1, "Liga Ceresina": 1, "Liga Paivense": 1,
           "Liga Santafesina": 2, "Liga Esperancina": 2, "Liga Rafaelina": 2,
           "Liga Galvense": 3, "Liga Departamental San Martín": 3, "Liga Totorense": 3, "Liga Sanlorencina": 3, "Liga Cañadense": 3,
           "Asociación Rosarina": 4, "Liga Casildense": 4, "Liga Regional del Sud": 4, "Liga Deportiva del Sur": 4, "Liga Interprovincial": 4,
           "Liga Venadense": 4}
CASA = {"Sportivo Las Parejas": "Liga Cañadense", "Club Atlético Belgrano de Areq": "Liga Casildense", "Atlético San Jorge": "Liga Departamental San Martín",
        "Los Andes (Alcorta)": "Liga Deportiva del Sur", "Juventud (Esperanza)": "Liga Esperancina", "San Lorenzo (Esperanza)": "Liga Esperancina",
        "Ferrocarril del Estado": "Liga Rafaelina", "Club Sportivo Norte de Rafaela": "Liga Rafaelina", "Club Sportivo Ben Hur": "Liga Rafaelina",
        "Atlético Tostado": "Liga Ceresina", "Def. de Villa Cassini": "Liga Sanlorencina", "Puerto San Martín Fútbol": "Liga Sanlorencina",
        "Ciclón Racing": "Liga Santafesina", "Colón (San Justo)": "Liga Santafesina", "Sanjustino": "Liga Santafesina",
        "Cosmos Fútbol Club": "Liga Santafesina", "Studebaker": "Liga Venadense", "Club Sportivo Bernardino Rivad": "Liga Venadense"}
# SF4 (02/12/2026, the user: "resolver item 5"): the Regional's Santa Fe places of each league are 2026's -- its clubs in the Litoral Sur's
# zones 1-4 that year (Colon and Sanjustino in zone 1, Cosmos and Ciclon in zone 2: the Santafesina 4; San Lorenzo and Juventud: the
# Esperancina 2; Rivadavia and Studebaker: the Venadense 2; San Jorge, Ben Hur, Puerto San Martin, Los Andes: 1 each). (places, zone);
# the other 12 leagues send nobody. The first of the league's order go up: its champions first (CHAMPS), then the table
SLOTS = {"Liga Santafesina": (4, 1), "Liga Esperancina": (2, 2), "Liga Departamental San Martín": (1, 3), "Liga Rafaelina": (1, 3),
         "Liga Sanlorencina": (1, 3), "Liga Venadense": (2, 4), "Liga Deportiva del Sur": (1, 4)}
# SF2 (02/12/2026, "resolver item 1"): the zones of a half -- lzone ids 25-30: (league, half) -> (zone A id, zone B id)
ZONES = {("Liga Esperancina", 0): (25, 26), ("Liga Esperancina", 1): (27, 28), ("Liga Santafesina", 1): (29, 30)}
# SF2 (02/12/2026): the rounds' days of the two leagues with knockouts (fl26swiss ldates): the Apertura's, then the Clausura's
LDAYS = {"Liga Esperancina": ["03-08", "03-15", "03-22", "03-29", "04-05", "04-12", "04-19", "04-26", "05-03",
                              "06-21", "06-28", "07-05", "07-12", "07-19", "07-26", "08-02", "08-09", "08-16"],
         "Liga Santafesina": ["03-08", "03-15", "03-22", "03-29", "04-05", "04-12", "04-19",
                              "05-17", "05-24", "05-31", "06-07", "06-14", "06-21", "06-28"]}
H0 = 13   # the halves' ids from here (Uruguay 1-2, Paraguay 3-4, Venezuela 5-6, Colombia 7-8, Peru 9-10, the LPF 11-12): 13-24
APCL = ["Liga Santafesina", "Liga Esperancina", "Liga Cañadense", "Liga Regional del Sud", "Liga Departamental San Martín", "Liga Deportiva del Sur"]
GAME = {"Newell's Old Boys": 1241, "Rosario Central": 1242, "Unión (Santa Fe)": 2538}
# the world's clubs by NewLife id (or by name when it has none)
WORLD_NL = {"Atlético Tostado": 103492, "Colón (San Justo)": 99980, "Sanjustino": 99940, "Juventud (Esperanza)": 102859,
            "Ferrocarril del Estado": 102855, "Atlético San Jorge": 99867, "Studebaker": 110176, "Los Andes (Alcorta)": 99995,
            "Sportivo Suardi": 102865, "Sportivo Las Parejas": 99878, "9 de Julio (Rafaela)": 109860, "Argentino (Rosario)": 104626,
            "Central Córdoba (Rosario)": 98361, "Leones de Rosario": 103891, "Atlético de Rafaela": 98359,
            "San Lorenzo (Esperanza)": 111270, "Def. de Villa Cassini": 103504}
WORLD_NAME = {"Colón (Santa Fe)": ("Colón (ARG)",), "Ciclón Racing": ("Club Atlético Ciclón Racing",)}
# 1a etapa, 2026's 19 ties (first named at home in the first leg)
SF1 = [("Atlético y Tiro (Reconquista)", "Huracán (Villa Ocampo)"), ("Recreativo V. Guillermina", "Romang FC"),
       ("Atlético Tostado", "Ferrocarril (Vera)"), ("Libertad (Sunchales)", "Unión (San Guillermo)"),
       ("Sarmiento (Margarita)", "Colón (San Justo)"), ("Jorge Newbery (Gálvez)", "Central San Carlos"),
       ("Sanjustino", "Poli. Llambi Campbell"), ("Polideportivo Videla", "Atlético Irigoyense"),
       ("Juventud (Esperanza)", "Ferrocarril del Estado"), ("ADEO (Cañada de Gómez)", "Atlético San Jorge"),
       ("Atlético Piamonte", "Atlético Carcarañá"), ("Def. de Villa Felisa", "Timbuense"), ("Club Maciel", "Def. de Villa Cassini"),
       ("Pablo VI (Rosario)", "Empalme Central"), ("Central Argentino (Fighiera)", "Unión (Álvarez)"),
       ("Studebaker", "Independiente (Bigand)"), ("Los Andes (Alcorta)", "Unión y Cultura (Murphy)"),
       ("Unión Deportiva (Los Molinos)", "Independiente (Chañar Lad.)"), ("Club Arteaga", "El Porvenir del Norte")]
# Copa Federacion 2026, the 10 zones
CF = [["Reconquista FC", "Racing (Reconquista)", "Deportivo Tacuarendí", "Tiro Federal (Las Toscas)"],
      ["Racing El Campesino", "Gimnasia (Vera)", "Platense Porvenir", "Atlético Fortín Olmos"],
      ["Atlético Tostado", "Central San Javier", "Huracán (La Criolla)", "Unión (San Guillermo)"],
      ["Ciclón Racing", "Sportivo Guadalupe", "Barrio Oeste (Gálvez)", "Sportivo Videla"],
      ["Náutico El Quillá", "Sportivo del Norte", "San Lorenzo (Esperanza)", "Ateneo Inmaculada"],
      ["Domingo F. Sarmiento", "Juventud Unida (Humboldt)", "Independiente (Ataliva)", "Argentino Quilmes (Rafaela)"],
      ["Atlético María Juana", "La Hidráulica (Frontera)", "La Emilia (San Jorge)", "Juventud Guadalupe"],
      ["Morning Star", "Alba Juniors (Coronda)", "Beltrán FC", "Def. de Villa Felisa"],
      ["Unión (Arroyo Seco)", "Racing (Teodelina)", "Studebaker", "Sportivo Bombal"],
      ["Deportivo Gödeken", "Centenario (S. J. Esquina)", "Unión y Cultura (Murphy)", "Sportsman Carmelense"]]
RR1 = [[(0, 1), (2, 3)], [(0, 2), (1, 3)], [(0, 3), (1, 2)]]


def teams(pl):
    """{club label: team id} of every club the cups name"""
    by_nl, by_name = {}, {}
    for L in pl["leagues"]:
        nl = (L.get("newlife") or {}).get("clubs") or []
        for i, (nm, t) in enumerate(zip(L.get("club_names") or [], L.get("teams") or [])):
            by_name.setdefault(nm, t)
            if i < len(nl) and nl[i]:
                by_nl.setdefault(int(nl[i]), t)
    out = dict(GAME)
    for lab, i in WORLD_NL.items():
        out[lab] = by_nl.get(i)
    for lab, names in WORLD_NAME.items():
        out[lab] = next((by_name[n] for n in names if n in by_name), None)
    for L in pl["leagues"]:
        if L["name"].startswith(PREFIX) or L["name"] in LIGAS:   # 02/12/2026: and the 19 leagues of the Federacion
            for nm, t in zip(L.get("club_names") or [], L.get("teams") or []):
                out[nm] = t
    return out


def Ly(lg, n): return ("ly", lg, n)
def H(h, pos): return ("half", h, pos)
def Md(mode, g, slot): return ("md", mode, g, slot)
def Fb(g): return ("fb", g)
def Cw(code, k): return ("cw", code, k)
def CwK(code, pre): return ("cwk", code, pre)       # the half-year champion a cup kept (TC_F2_HALVES): 0xC000 the Apertura's, 0xB000 the Clausura's


def half(lg, j):
    """the lhalf id of league lg's Apertura (j 0) / Clausura (j 1)"""
    return H0 + 2 * APCL.index(lg) + j


# SF3 (02/12/2026): the leagues whose Apertura and Clausura champions are known a year later: they enter the cups first
CHAMPS = {"Liga Esperancina": (Cw("ESP-AK", 2), Cw("ESP-CK", 2)), "Liga Santafesina": (CwK("SFL-CK", 0xC000), CwK("SFL-CK", 0xB000)),
          "Liga Regional del Sud": (CwK("RDS-SUP", 0xC000), CwK("RDS-SUP", 0xB000)),
          "Liga Departamental San Martín": (CwK("SM-SUP", 0xC000), CwK("SM-SUP", 0xB000))}


def league_cups():
    """SF2 (02/12/2026): the Esperancina's and the Santafesina's knockouts, the Supercopas of the Regional del Sud and San Martin"""
    out = []
    # Esperancina: the 8 best of each half [adaptacao: one table of 10, not 2 zones of 5 -- the 4 best of each zone, 8 of 10, went on],
    # cuartos and semis two legs (the better placed second at home), the final one match (the better placed at home [adaptacao: neutral])
    for j, (code, nm, fill, days) in enumerate((("ESP-AK", "Apertura - Fase final", "05-05", ("05-10", "05-17", "05-24", "05-31", "06-07")),
                                                 ("ESP-CK", "Clausura - Fase final", "08-18", ("08-23", "08-30", "09-06", "09-13", "09-20")))):
        za, zb = ZONES[("Liga Esperancina", j)]
        # 02/12/2026 (item 1): 2 zones of 5, the 4 best of each: 1A v 4B, 2A v 3B, 1B v 4A, 2B v 3A; semis (1A/4B) v (2B/3A), (1B/4A) v (2A/3B)
        kt = [(0, H(zb, 4), H(za, 1)), (0, H(zb, 3), H(za, 2)), (0, H(za, 4), H(zb, 1)), (0, H(za, 3), H(zb, 2))]
        kt += [(1, Wn(3), Wn(0)), (1, Wn(1), Wn(2)), (2, Wn(4), Wn(5))]
        out.append(dict(code=code, name=nm, host="Liga Esperancina", et=False, pens=True, tier=5, fill=fill, flags=2 | 16, flags2=0,
                        rounds=[(2, 0, days[0], days[1]), (2, 0, days[2], days[3]), (1, 0, days[4], None)],
                        names=["Cuartos de final", "Semifinales", "Final"], ties=kt, rtie=[]))
    # Santafesina: the Apertura's champion is its table's 1st (one round robin); the Clausura's 4 best to one-match semis and final
    # [adaptacao: one round robin, not 2 zones of 4 two legs]; the two half-year champions kept in December (SF3)
    h1, h2 = half("Liga Santafesina", 0), half("Liga Santafesina", 1)
    out.append(dict(code="SFL-CK", name="Clausura - Fase final", host="Liga Santafesina", et=False, pens=True, tier=5, fill="07-01",
                    flags=2, flags2=4, rounds=[(1, 0, "07-05", None), (1, 0, "07-12", None)], names=["Semifinales", "Final"],
                    ties=[(0, H(ZONES[("Liga Santafesina", 1)][1], 2), H(ZONES[("Liga Santafesina", 1)][0], 1)),   # 02/12 (item 1): 1A v 2B, 1B v 2A
                          (0, H(ZONES[("Liga Santafesina", 1)][0], 2), H(ZONES[("Liga Santafesina", 1)][1], 1)), (1, Wn(0), Wn(1))], rtie=[],
                    groups=[[H(h1, 1), Wn(2)]]))
    # the Supercopas: the Apertura's champion v the Clausura's, one match, penalties, at the start of the next season [adaptacao: the better
    # placed at home, not neutral]; no match when one club won both (TC_F_SAMEWIN); the champions kept from 5 December (fl26_swiss_hdec)
    for code, lg in (("RDS-SUP", "Liga Regional del Sud"), ("SM-SUP", "Liga Departamental San Martín")):
        out.append(dict(code=code, name="Supercopa", host=lg, et=False, pens=True, tier=5, fill="02-01", flags=64 | 2, flags2=4,
                        rounds=[(1, 0, "02-15", None)], names=["Final"], ties=[(0, Md(9, 1, 0), Md(9, 1, 1))], rtie=[],
                        groups=[[H(half(lg, 0), 1), H(half(lg, 1), 1)], [CwK(code, 0xC000), CwK(code, 0xB000)]]))
    return out


def cups(T):
    """the Copa Federacion and the Copa Santa Fe: 2026 the real clubs (given, tcupy), from 2027 the leagues' tables of the year before (SF3)"""
    f = lambda lab: Fx(T[lab])
    out = []
    # ---- Copa Federacion: the zones (one round robin), then the final phase. From 2027 the 3rd and 4th of each league and the 5th of the
    # Rosarina and the Rafaelina, 10 zones of 4 by area
    # 02/12/2026 (item 6): a league with half-year champions: its order is the champions, then the table (mode 17) -- the Santa Fe takes
    # its 1st and 2nd, the Federacion its 3rd and 4th, so no club plays both
    fg = []

    # 02/12/2026 (test): every league by its order -- Ly(lg, k) passes over the clubs no longer in the league (a champion gone up to the
    # Regional), the Santa Fe's seats also over the clubs already in the round, so the Federacion's 3rd was the Santa Fe's 2nd (5 clubs
    # in both cups in 2027). One group per league and cup (TC_MAXG 24)
    gidx = {}

    def order(lg, k, gl):
        key = (id(gl), lg)
        if key not in gidx:
            gl.append(([CHAMPS[lg][0], CHAMPS[lg][1]] if lg in CHAMPS else []) + [Ly(lg, 1)])
            gidx[key] = len(gl) - 1
        return Md(17, gidx[key], k)
    A = [order(n, 3, fg) for n in RING]
    B = [order(n, 4, fg) for n in RING]
    A.insert(RING.index("Liga Rafaelina") + 1, order("Liga Rafaelina", 5, fg))
    B.insert(RING.index("Asociación Rosarina") + 1, order("Asociación Rosarina", 5, fg))
    zones = [[A[2 * z], A[2 * z + 1], B[(2 * z + 2) % 20], B[(2 * z + 3) % 20]] for z in range(10)]
    gt, per, given = [], [[] for _ in CF], []
    for r, day in enumerate(RR1):
        for g, z in enumerate(CF):
            for a, b in day:
                per[g].append(len(gt))
                gt.append((r, zones[g][a], zones[g][b]))
                given.append((f(z[a]), f(z[b])))
    out.append(dict(code="CF-G", name="Copa Federación - Zonas", own=True, under="CF-K", item="Fase de grupos", host=HOST, et=False, pens=False, noitem=True,
                    tier=5, fill="01-02", flags=0, rounds=[(1, 0, d, None) for d in ("01-25", "02-01", "02-08")],
                    names=["Fecha 1", "Fecha 2", "Fecha 3"], ties=gt, rtie=[], given=given, groups=fg,
                    tgroups=[dict(mode=0, keyfor=["CF-K"], ties=per[g], item="Copa Federación - Zona %d" % (g + 1), noitem=True) for g in range(10)],
                    gstage=dict(owner="CF-K", item="Fase de grupos", pages=[[g] for g in range(10)])))
    f16 = [Tg(("CF-G", g), 1) for g in range(10)] + [Rk(0, n) for n in range(1, 7)]
    kt = [(0, f16[2 * i], f16[2 * i + 1]) for i in range(8)]
    kt += [(1, Wn(0), Wn(1)), (1, Wn(2), Wn(3)), (1, Wn(4), Wn(5)), (1, Wn(6), Wn(7))]
    kt += [(2, Wn(8), Wn(9)), (2, Wn(10), Wn(11)), (3, Wn(12), Wn(13))]
    out.append(dict(code="CF-K", name="Copa Federación", own=True, item="Fase final", host=HOST, et=False, pens=True, tier=5, fill="02-15",
                    flags=0, flags2=0,
                    rounds=[(2, 1, "02-22", "03-01"), (2, 0, "03-08", "03-15"), (2, 0, "03-22", "03-29"), (2, 0, "04-05", "04-12")],
                    names=["Octavos de final", "Cuartos de final", "Semifinales", "Final"],
                    ties=kt, rtie=[], groups=[[Tg(("CF-G", g), 2) for g in range(10)]], keep=[Wn(13), Ls(13)]))
    # ---- Copa Santa Fe. From 2027 the 1a etapa: each league's 1st v the next league's 2nd (north to south), the 2nd at home first; the
    # leagues with Apertura and Clausura send their two champions first, then the table (SF3)
    groups = []

    def seat(lg, j):
        return order(lg, j + 1, groups)
    st = [(0, seat(RING[(i + 1) % len(RING)], 1), seat(n, 0)) for i, n in enumerate(RING)]   # 0-18
    sgiven = [(f(a), f(b)) for a, b in SF1]
    w = lambda k: Wn(k)
    st += [(1, w(0), w(1)), (1, w(2), w(3)), (1, w(4), w(5)), (1, w(6), w(7)), (1, f("Sportivo Suardi"), w(8)),
           (1, w(9), w(10)), (1, w(11), w(12)), (1, w(13), w(14)), (1, w(15), w(16)), (1, w(17), w(18))]   # 19-28
    sgiven += [(0, 0)] * 10
    cf = lambda k: ("alt", Wn(k, "CF-K"))
    # the 3a etapa: 2026's Brown (San Vicente) -- from 2027 a club of the Liga Rafaelina's (Brown's league), its 6th [adaptacao]
    st += [(2, w(20), order("Liga Rafaelina", 6, groups)), (2, w(25), f("Sportivo Las Parejas")), (2, w(27), f("Leones de Rosario")),
           (2, w(23), f("Atlético de Rafaela")), (2, w(26), f("Central Córdoba (Rosario)")),
           (2, w(19), cf(0)), (2, w(21), cf(1)), (2, w(22), cf(2)), (2, w(24), cf(3)), (2, w(28), cf(4)),
           (2, f("9 de Julio (Rafaela)"), cf(5)), (2, f("Argentino (Rosario)"), cf(6))]       # 29-40
    sgiven += [(0, f("Brown (San Vicente)"))]
    st += [(3, w(29), w(30)), (3, w(31), f("Unión (Santa Fe)")), (3, w(32), f("Colón (Santa Fe)")), (3, w(33), w(34)),
           (3, w(35), f("Newell's Old Boys")), (3, w(36), w(37)), (3, w(38), f("Rosario Central")), (3, w(39), w(40))]   # 41-48
    st += [(4, w(41), w(42)), (4, w(43), w(44)), (4, w(45), w(46)), (4, w(47), w(48))]     # 49-52
    st += [(5, w(49), w(50)), (5, w(51), w(52)), (6, w(53), w(54))]                         # 53-55
    out.append(dict(code="SF", name="Copa Santa Fe", own=True, item="Chave", host=HOST, et=False, pens=True, tier=5, fill="01-02",
                    flags=0, flags2=0,
                    rounds=[(2, 0, "05-03", "05-10"), (2, 0, "05-24", "05-31"), (2, 0, "06-21", "07-05"), (1, 0, "07-19", None),
                            (1, 0, "08-16", None), (1, 0, "09-13", None), (2, 0, "10-31", "11-21")],
                    names=["Primera etapa", "Segunda etapa", "Tercera etapa", "Octavos de final", "Cuartos de final", "Semifinales",
                           "Final"],
                    ties=st, rtie=[], keep=[Wn(55), Ls(55)], groups=groups, given=sgiven))
    return out


class SKit(K.Kit):
    def enc(self, s, cup=None):
        if s[0] == "cwk":                                   # 02/12/2026: a half-year champion a cup kept (cupwin 0xC000 / 0xB000 | reg), before this year
            return 0xB0000000 | (s[2] | self.rid_of[s[1]]) << 8 | 2
        if s[0] == "alt":                                   # fl26swiss TC_SRC_ALT: the loser when the winner is in the field already
            return 0x04000000 | super().enc(s[1], cup)
        return super().enc(s, cup)


def apply(pl, root, base, log=print):
    if not any(L["name"].startswith(PREFIX) for L in pl["leagues"]):
        log("santafe: no %s leagues in the recipe: no Copa Santa Fe" % PREFIX)
        return
    T = teams(pl)
    if not T.get("Colón (Santa Fe)"):
        candidates = [tid for league in pl["leagues"] if league["name"].startswith("Primera Nacional")
                      for name, tid in zip(league.get("club_names") or [], league.get("teams") or []) if name == "Colón"]
        if len(candidates) == 1:
            T["Colón (Santa Fe)"] = candidates[0]
    labels = {x for t in SF1 for x in t} | {x for z in CF for x in z} | set(GAME) | {
        "Sportivo Suardi", "Brown (San Vicente)", "Sportivo Las Parejas", "Leones de Rosario", "Atlético de Rafaela",
        "Central Córdoba (Rosario)", "9 de Julio (Rafaela)", "Argentino (Rosario)", "Colón (Santa Fe)"}
    miss = sorted(x for x in labels if not T.get(x))
    if miss:
        raise B.BuildError("santafe: clubs not found in the world: %s" % ", ".join(miss))
    kit = SKit(pl, root, base, log, CODE)
    if HOST not in kit.by:
        raise B.BuildError("santafe: the recipe has no %r" % HOST)
    kit.add_cups(cups(T) + (league_cups() if all(n in kit.by for n in APCL) else []))
    kit.write_tables()
    kit.cup_lines()
    for c in kit.cups:   # 02/12/2026: 2026's real clubs, given (tcupy, any round; a 0 keeps the tie's own source)
        if c.get("given"):
            v = [x for pr in c["given"] for x in ((kit.enc(pr[0], c) if pr[0] else 0), (kit.enc(pr[1], c) if pr[1] else 0))]
            kit.lines.append("sline fl26_swiss_tcupy %d 2026 %d %s" % (c["rid"], len(c["given"]), " ".join(str(x) for x in v)))
    hd = [kit.rid_of[x] for x in ("SFL-CK", "RDS-SUP", "SM-SUP") if x in kit.rid_of]   # the champions kept in December (fl26_swiss_hdec)
    if hd:
        kit.lines.append("sline fl26_swiss_hdec %s" % " ".join(str(x) for x in hd))
    for n, days in LDAYS.items():   # SF2: the rounds' days of the leagues with knockouts
        if n in kit.by:
            kit.lines.append("sline fl26_swiss_ldates %d %d %s" % (kit.by[n]["rid"], len(days), " ".join(str(K.wd(d)) for d in days)))
    # 30/11/2026: the Ligas Santafesinas only hold clubs -- out of Competition Info's list
    hold = [L["rid"] for L in pl["leagues"] if L["name"].startswith(PREFIX)]
    kit.lines.append("sline fl26_swiss_cihide %d %s" % (len(hold), " ".join(str(r) for r in hold)))
    # 02/12/2026 (SF2): Apertura and Clausura of the leagues that play them -- halves of the league (2 legs: the first leg, the second)
    for k, n in enumerate(x for x in APCL if x in kit.by):
        L = kit.by[n]
        rounds = 2 * (len(L.get("club_names") or L.get("teams") or []) - 1)
        for j, (nm, r0, r1) in enumerate((("Apertura", 0, rounds // 2 - 1), ("Clausura", rounds // 2, rounds - 1))):
            h = H0 + 2 * k + j
            kit.lines.append("sline fl26_swiss_lhalf %d %d %d %d 0 0 0" % (h, L["rid"], r0, r1))
            if (n, j) in ZONES:                    # 02/12/2026 (item 1): the half's zones are its items
                for z, zid in enumerate(ZONES[(n, j)]):
                    kit.lines.append("sline fl26_swiss_lzone %d %d 2 %d" % (zid, h, z))
                    kit.lines.append("lphase %d %d 4" % (L["rid"], zid))
                    kit.lines.append("lpname %d %s - Zona %s" % (0xBF00 + zid, nm, "AB"[z]))
                continue
            kit.lines.append("lphase %d %d 4" % (L["rid"], h))
            kit.lines.append("lpname %d %s" % (0xBF00 + h, nm))
    # 02/12/2026 (item 2): the Santafesina's final and the two Supercopas on neutral ground -- a ground of the league, neither side's
    # (the first club of the league's list that is not playing: its Team.bin stadium, +0x3C); fl26swiss.lua's set_stadium asks the DLL
    import pesdb
    traw = pesdb.wesys_unpack(open(os.path.join(root, "common", "etc", "pesdb", "Team.bin"), "rb").read())
    trow = pesdb.team_rows(traw)
    for code, lg, day in (("SFL-CK", "Liga Santafesina", "07-12"), ("RDS-SUP", "Liga Regional del Sud", "02-15"),
                          ("SM-SUP", "Liga Departamental San Martín", "02-15")):
        if code not in kit.rid_of or lg not in kit.by:
            continue
        pairs = [(int(t), trow[int(t)]["raw"][0x3C]) for t in (kit.by[lg].get("teams") or []) if int(t) in trow][:48]
        kit.lines.append("sline fl26_swiss_neutral %d %d %d %s" % (kit.rid_of[code], K.wd(day), len(pairs),
                                                                   " ".join("%d %d" % pr for pr in pairs)))
    # 02/12/2026 (item 5): who of a league with half-year champions goes up to the Regional (fl26join up 255 -> fl26_swiss_promoted)
    for n, (k, _z) in SLOTS.items():
        if n in CHAMPS and n in kit.by:
            src = [kit.enc(x) for x in CHAMPS[n]]
            kit.lines.append("sline fl26_swiss_lorder %d %d %d %s" % (kit.by[n]["rid"], k, len(src), " ".join(str(x) for x in src)))
    path = os.path.join(root, B.MARK)
    old = open(path, encoding="utf-8").read().rstrip("\n").split("\n")
    open(path, "w", encoding="utf-8").write("\n".join(old + kit.lines) + "\n")
    log("santafe: Copa Federacion and Copa Santa Fe -- %d clubs, %d line(s) of the world file (regulations %s)"
        % (len(labels), len(kit.lines), ", ".join("%s %d" % (c, r) for c, r in kit.rid_of.items())))
