"""The Torneo Federal A 2026 for mundo040.py (lab, 21/11/2026), GUIA-ARGENTINA-FL27.md 3.4:

  1st phase   the four zones of the recipe (10, 9, 9, 9), home and away, to 09/08
  2nd phase   two zones of 9, one round, from zero (mphase, from 16/08): A = the 1st-4th of Zonas 1 and 2 and the best
              5th; B = the 1st-4th of Zonas 3 and 4 and the 2nd best 5th (lab 02/12/2026, the user's OK: the zones are
              evened out every New Year -- 9/9/9/9 in 2027 -- so no zone has a 5th place of its own; 2026 gave Zona 1,
              of 10, its 1st-5th and the best 5th of the three zones of 9 to B)
  Reválida 1  the others in two zones, one round (mphase): A = the rest of Zonas 1 and 2 and the 3rd best 5th,
              B = the rest of Zonas 3 and 4 and the 4th best 5th [adaptação: the source splits them by geography]
  Zona Campeonato  1A v 4B, 2A v 3B, 1B v 4A, 2B v 3A, two legs, a level tie to the better placed; semi-finals two legs
              (reseeded by the 2nd phase's general table); the final one match, neutral, penalties: its winner goes up,
              its loser to the Reválida's 4th stage
  Reválida 2-6  2nd stage 24 (the Reválida zones' 1st-5th, the 2nd phase's 5th-9th, the four quarter-final losers),
              1 v 24 ... by the general table [adaptação: the order the source gives is the AFA's]; 3rd stage 12 + the two
              semi-final losers; 4th stage 7 + the final's loser; then 4 and 2; two legs, a level tie to the better
              placed, the last tie on penalties (its own regulation): its winner goes up
  down        the Reválida zones' last: 2 + 2 in 2026, 3 + 3 from 2027 (by points [adaptação: Zona A goes by promedio])
Days [a confirmar]: the 1st phase as the recipe; Sundays from 16/08, a midweek leg where the stages crowd."""
Z1, Z2, Z3, Z4 = "Torneo Federal A", "Torneo Federal A Zona 2", "Torneo Federal A Zona 3", "Torneo Federal A Zona 4"
F2A, F2B = "Torneo Federal A 2ª fase", "Torneo Federal A 2ª fase Zona B"
RVA, RVB = "Torneo Federal A Reválida", "Torneo Federal A Reválida Zona B"
PHASES = (F2A, F2B, RVA, RVB)


def T(lg, p): return ("t", lg, p)
def REST(lg, p): return ("rest", lg, p)


# mphase: (league, fill, after, sources, groups); group 0: the four zones' 5ths
FIFTHS = [[T(Z1, 5), T(Z2, 5), T(Z3, 5), T(Z4, 5)]]
MPHASES = [
    (F2A, "08-10", Z1, [T(Z1, p) for p in range(1, 5)] + [T(Z2, p) for p in range(1, 5)] + [("r", 0, 1)], FIFTHS),
    (F2B, "08-10", Z1, [T(Z3, p) for p in range(1, 5)] + [T(Z4, p) for p in range(1, 5)] + [("r", 0, 2)], FIFTHS),
    (RVA, "08-10", Z1, [REST(Z1, 6), REST(Z2, 6), ("r", 0, 3)], FIFTHS),
    (RVB, "08-10", Z1, [REST(Z3, 6), REST(Z4, 6), ("r", 0, 4)], FIFTHS),
]

# lab 02/12/2026 (in-game log of test 12: the zones 7/12/10/7 after the New Year 2027; the user's OK): the New Year evens the
# four zones out by distance (fl26join's `jline fl26_join_rzgeo`). Each province's level of distance to Zonas 1-4: 0 the
# zone of its area, 1 a neighbour, 2 far, 3 very far (fl26join's cost 0, 10, 25, 60: two short moves before a long one --
# the replay of prueba12 by the zones' order alone sent a club of the Chaco to Zona 4). Two zones at 0: a province the
# 2026 zones split -- Buenos Aires (its north in Zona 1, its coast and south in Zona 4), Córdoba (its east in Zona 1, the
# rest in Zona 3), Río Negro (the Alto Valle in Zona 3, Viedma in Zona 4); a club of the 2026 zones has its own at 0,
# the other at 1. The 2026 zones: 1 the Litoral and the north of Buenos Aires, 2 the NOA and the NEA, 3 the Centro, Cuyo
# and the north of Patagonia, 4 the coast and south of Buenos Aires and Patagonia [adaptação: the AFA draws them by
# distance each year]
NEAR = {               # Zona 1, 2, 3, 4
    "jujuy":             (3, 0, 2, 3),
    "salta":             (3, 0, 2, 3),
    "tucuman":           (2, 0, 1, 3),
    "santiagodelestero": (2, 0, 1, 3),
    "catamarca":         (2, 0, 1, 3),
    "larioja":           (2, 1, 0, 3),
    "misiones":          (2, 0, 3, 3),
    "formosa":           (2, 0, 3, 3),
    "chaco":             (1, 0, 2, 3),
    "corrientes":        (1, 0, 2, 3),
    "santafe":           (0, 1, 1, 2),
    "entrerios":         (0, 1, 2, 2),
    "cordoba":           (0, 2, 0, 2),
    "sanjuan":           (2, 2, 0, 3),
    "mendoza":           (2, 3, 0, 2),
    "sanluis":           (1, 3, 0, 2),
    "lapampa":           (1, 3, 0, 1),
    "neuquen":           (3, 3, 0, 1),
    "rionegro":          (3, 3, 0, 0),
    "chubut":            (3, 3, 1, 0),
    "santacruz":         (3, 3, 2, 0),
    "tierradelfuego":    (3, 3, 2, 0),
    "buenosaires":       (0, 3, 2, 0),
    None:                (0, 3, 2, 1),   # the city and its suburbs (direct filiation), or a club of no known province
}
# a Regional district of Buenos Aires: by its region (the south's, Bahía Blanca and Tres Arroyos, Zona 4 first)
NEAR_BA = {"Bonaerense Pampeana Sur": (2, 3, 1, 0), "Patagónica": NEAR["chubut"]}


def near(prov, region=None, zone=None):
    """a province's levels of distance to Zonas 1-4; region: a Regional district's; zone: a club's 2026 zone, the
    nearest of two of its province's at 0 (the AFA put Douglas Haig in Zona 1 and Olimpo in Zona 4)"""
    d = list(NEAR_BA[region] if prov == "buenosaires" and region in NEAR_BA else NEAR.get(prov) or NEAR[None])
    zl = [Z1, Z2, Z3, Z4]
    if zone in zl and d[zl.index(zone)] == 0:
        d = [1 if x == 0 and z != zone else x for x, z in zip(d, zl)]
    return d


CUPS = [
    dict(code="FA-ZC", name="Zona Campeonato", host=Z1, et=False, pens=False, tier=3, fill="10-12",
         rounds=[(2, 0, "10-18", "10-25"), (2, 1, "11-01", "11-08")], names=["Quartas de final", "Semifinais"],
         ties=[(0, T(F2A, 1), T(F2B, 4)), (0, T(F2A, 2), T(F2B, 3)), (0, T(F2B, 1), T(F2A, 4)), (0, T(F2B, 2), T(F2A, 3)),
               (1, ("w", 0, None), ("w", 1, None)), (1, ("w", 2, None), ("w", 3, None))], rtie=[]),
    dict(code="FA-ZCF", page_of="FA-ZC", name="Final do acesso", host=Z1, et=False, pens=True, tier=3, fill="11-09",
         rounds=[(1, 1, "11-15", None)], names=["Final"],
         ties=[(0, ("w", 4, "FA-ZC"), ("w", 5, "FA-ZC"))], rtie=[(0, 2, 0)]),
    dict(code="FA-REV", name="Reválida", host=Z1, et=False, pens=False, tier=3, fill="10-26",
         rounds=[(2, 1, "11-01", "11-08"), (2, 1, "11-15", "11-22"), (2, 1, "11-25", "11-29"), (2, 1, "12-02", "12-06")],
         names=["2ª etapa", "3ª etapa", "4ª etapa", "5ª etapa"],
         ties=[], rtie=[]),
    dict(code="FA-REVF", page_of="FA-REV", name="Final da Reválida", host=Z1, et=False, pens=True, tier=3, fill="12-07",
         rounds=[(2, 1, "12-09", "12-13")], names=["Final"], ties=[], rtie=[(0, 2, 0)]),
]


def _reválida():
    rev = next(c for c in CUPS if c["code"] == "FA-REV")
    field = [T(RVA, p) for p in range(1, 6)] + [T(RVB, p) for p in range(1, 6)] \
        + [T(F2A, p) for p in range(5, 10)] + [T(F2B, p) for p in range(5, 10)] + [("l", k, "FA-ZC") for k in range(4)]
    ties = [(0, field[i], field[i + 1]) for i in range(0, 24, 2)]                       # 0-11
    f3 = [("w", k, None) for k in range(12)] + [("l", 4, "FA-ZC"), ("l", 5, "FA-ZC")]
    ties += [(1, f3[i], f3[i + 1]) for i in range(0, 14, 2)]                            # 12-18
    f4 = [("w", k, None) for k in range(12, 19)] + [("l", 0, "FA-ZCF")]
    ties += [(2, f4[i], f4[i + 1]) for i in range(0, 8, 2)]                             # 19-22
    ties += [(3, ("w", 19, None), ("w", 20, None)), (3, ("w", 21, None), ("w", 22, None))]   # 23-24
    rev["ties"] = ties
    fin = next(c for c in CUPS if c["code"] == "FA-REVF")
    fin["ties"] = [(0, ("w", 23, "FA-REV"), ("w", 24, "FA-REV"))]


_reválida()
# the Reválida zones' last places: (league, n, tier, from season, to season)
RLAST = [(RVA, 2, 4, 2026, 2026), (RVB, 2, 4, 2026, 2026), (RVA, 3, 4, 2027, 0), (RVB, 3, 4, 2027, 0)]


# lab 05/12/2026 (the user: "the real names of the Federal A clubs, unless that changes more than the name"): the 2026
# clubs as Promiedos names them, in the game's Team.bin only (real_names, from apply). The plan keeps the recipe's
# names, so nothing else changes: the ids (the ledger goes by the plan's names), the crest and kit packs (they check the
# ledger), and this package's own matching by name (argentina2026.json, copas.CA_2026). False: the recipe's names.
REAL_NAMES = True
NAMES = {
    "Asociación Cultural y Deportiv": "Altos Hornos Zapla",          # 22/12/2026: the four up from the Regional
    "Club Deportivo Juventud Unida": "Juventud Unida (Gualeguaychú)",
    "Sport Club Pacífico": "Pacífico (General Alvear)",
    "Argentino (MM)": "Argentino (Monte Maíz)",
    "Atenas (RC)": "Atenas (Río Cuarto)",
    "Bartolomé Mitre (P)": "Bartolomé Mitre",
    "Defensores de Belgrano (VR)": "Defensores (Villa Ramallo)",
    "Defensores de Vilelas": "Defensores de Puerto Vilelas",
    "Gimnasia y Esgrima (CdU)": "Gimnasia de Concepción",
    "Gimnasia y Esgrima (C)": "Gimnasia (Chivilcoy)",
    "Huracán Las Heras": "Huracán (Las Heras)",
    "Independiente (C)": "Independiente (Chivilcoy)",
    "Juventud Unida Universitario": "Juventud Unida (San Luis)",
    "Ramón Santamarina": "Santamarina",
    "San Martín (F)": "San Martín (Formosa)",
    "San Martín (SM)": "San Martín (Mendoza)",
    "Sarmiento (LB)": "Sarmiento (La Banda)",
    "Sarmiento (R)": "Sarmiento (Resistencia)",
    "Sol de América (F)": "Sol de América",
    "Sol de Mayo (V)": "Sol de Mayo",
}


def real_names(by, db, log=print):
    """Team.bin (db: the world's pesdb folder): each club of NAMES, found by its recipe name in the plan's leagues (by),
    under its real name. A name in two leagues under two ids, a club with no record, or one whose Team.bin name is not
    the recipe's (renamed some other way) is left alone and said."""
    import os
    import mkleague as M, mkworld as W, pesdb
    ids = {}
    for L in by.values():
        for t, nm in zip(L.get("teams") or [], L.get("club_names") or []):
            if nm in NAMES and isinstance(t, int):
                ids.setdefault(nm, set()).add(t)
    tid = {}
    for nm, ts in ids.items():
        if len(ts) == 1:
            tid[ts.pop()] = nm
        else:
            log("Federal A names: %s is %d clubs (%s), left alone" % (nm, len(ts), sorted(ts)))
    raw = M.load(db, "Team.bin")
    done, kept, seen = [], [], set()
    for i in range(len(raw) // W.T_REC):
        o = i * W.T_REC
        t = int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little")
        if t not in tid:
            continue
        seen.add(t)
        now = bytes(raw[o + W.T_NAME:o + W.T_NAME + W.T_NAME_LEN]).split(b"\0")[0].decode("utf-8", "replace")
        old, new = pesdb.game_text(tid[t]), NAMES[tid[t]]
        if now == pesdb.game_text(new):
            continue                                   # a run before
        if now != old:
            kept.append("%d %s" % (t, now))
            continue
        M.put(raw, o + W.T_NAME, new, W.T_NAME_LEN)
        done.append(t)
    if done:
        open(os.path.join(db, "Team.bin"), "wb").write(pesdb.wesys_pack(bytes(raw)))
    missing = sorted(set(NAMES) - set(ids)) + ["%s (%d: no record)" % (tid[t], t) for t in sorted(set(tid) - seen)]
    log("Federal A names: %d club(s) under their real names" % len(done)
        + ("; not the recipe's name, left alone: %s" % kept if kept else "")
        + ("; not found: %s" % missing if missing else ""))
