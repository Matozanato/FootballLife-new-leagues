"""Chile's own rules (Mod Studio, FL 2027): what a recipe with "country_rules": [..., "chile"] gets after the build has written the world's tables and its
world file -- leaguebuilder.build() calls apply(pl, root, base, log).  It runs AFTER the countries before it, so every list it shares with them is MERGED.
Formats, sources and decisions: D:\\FL26Lab\\GUIA-CHILE-FL27.md (ANFP's bases 2026, the 2027 places; D1-D7 of 27/11/2026).

  Liga de Primera   the game's own league (reg 67, comp 23, 16 clubs): 30 rounds, the 2 last go down; Libertadores CHI 1-2 the table's first two, CHI 3 the
                    Copa de la Liga's champion, CHI 4 the winner of the Copa Chile's champion v the table's 3rd (CH4: one match), its loser and the
                    table's 4th-6th the Sudamericana; the Supercopa's four (from 2027)
  Copa de la Liga   16 clubs of the Primera, 4 groups of 4 home and away, the leaders: semi-finals in two legs, a final in one match
  Copa Chile        the 16 of the Primera and the 16 of the Primera B in 8 groups of 4 (2 + 2; the B plays the first two rounds, the Primera joins in June),
                    the first two of each: round of 16, quarter-finals, semi-finals in two legs, a final in one match [adaptacao: the groups are drawn
                    by pots, not by Norte/Sur]
  Primera B         30 rounds; the champion goes up, the 2nd to the 8th play the Liguilla (3v8, 4v7, 5v6, the 2nd v the best of them), its winner
                    goes up; the last goes down to the Segunda
  Segunda           2 zones of 7, then (mid-year leagues) a Liguilla of the title (the 3 first of each) and of the descent (the 3 last): the champion up,
                    the 2 last down [adaptacao: the 4th of each zone's play-off and the ANFA's promotion are left out; no points kept]
  Tercera A         14, 26 rounds; the champion and the Liguilla's winner (2nd-5th) go up, the 4 last go down
  Tercera B         2 zones of 14; the 2 zone winners and the winners of 2nd v 3rd across the zones go up [adaptacao: the ANFA's associations are not in the
                    world: the 4 that go up are the 4 that came down]"""
import json, os
import leaguebuilder as B
import mkleague as M
from argentina import wd
import andeskit as K
from andeskit import T, Wn, Ls, Rk, Tg, H, Md, Cw, LY, Sq, rr_ties

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = "FL_CHI_"
LP = "LP"                                     # the game's Liga de Primera (reg 67, comp 23)
RID_LP, CID_LP = 67, 23
CB = "Primera B Chile"
SN, SS, TA, TN, TS = "Segunda Profesional Norte", "Segunda Profesional Sur", "Tercera A Chile", "Tercera B Norte", "Tercera B Sur"
ST, SD = "Segunda Liguilla Titulo", "Segunda Liguilla Descenso"
AS = "Asociaciones ANFA Chile"
GD_CC, GD_CL = 8, 9                           # the draws of the Copa Chile and of the Copa de la Liga (Colombia 6, Ecuador 7)
# a group of the Copa Chile: seats 0, 1 the Primera's (pots 0, 1), 2, 3 the B's (pots 2, 3); the B plays the first two rounds alone
SCHED = [(0, 2, 3), (1, 3, 2), (2, 0, 2), (2, 1, 3), (3, 2, 0), (3, 3, 1), (4, 0, 3), (4, 1, 2), (5, 3, 0), (5, 2, 1), (6, 0, 1), (7, 1, 0)]


# the clubs' places on a line from the north to the south (the region's number x 10: Arica 10 ... Magallanes 160; the capital 70), for the Copa Chile's
# zones (fl26swiss gdgeo): the clubs of the Primera, the Primera B, the Segunda and the Tercera A, and the Tercera B's known ones; a club with none is at 70
GEO = {"audax italiano": 70, "cobresal": 40, "colo colo": 70, "coquimbo unido": 50, "concepcion": 110, "la serena": 50, "limache": 60, "everton": 60,
       "huachipato": 110, "nublense": 100, "o higgins": 80, "palestino": 70, "la calera": 60, "universidad catolica": 70, "universidad de chile": 70,
       "universidad de concepcion": 110, "cobreloa": 30, "san luis": 60, "antofagasta": 30, "wanderers": 60, "magallanes": 70, "san marcos": 10, "recoleta": 70,
       "copiapo": 40, "union espanola": 70, "iquique": 20, "puerto montt": 140, "temuco": 120, "curico": 90, "santa cruz": 80, "san felipe": 60, "rangers": 90,
       "colina": 70, "salamanca": 50, "concon": 60, "ovalle": 50, "san joaquin": 70, "santiago city": 70, "trasandino": 60, "colchagua": 80, "linares": 90,
       "rengo": 80, "general velasquez": 70, "lota": 110, "osorno": 140, "santiago morning": 70, "aguara": 70, "atletico oriente": 70, "chimbarongo": 80,
       "cabrero": 110, "constitucion": 90, "rancagua": 80, "futuro": 70, "imperial": 120, "lautaro": 70, "malleco": 120, "puente alto": 70, "naval": 110,
       "quintero": 60, "rodelindo": 70, "paipote": 40, "buenos aires": 90, "ceff": 40, "vallenar": 40, "mejillones": 30, "talagante": 70, "glorias navales": 60,
       "hualpen": 110, "laja": 110, "valdivia": 130, "fernandez vial": 110, "nacimiento": 110, "iberia": 110, "pumanque": 80, "paillaco": 130}


def geo_of(name):
    import unicodedata, re
    k = re.sub(r"[^a-z0-9 ]", " ", unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower())
    k = " ".join(k.split())
    best = None
    for g, v in GEO.items():
        if g in k and (best is None or len(g) > len(best[0])):
            best = (g, v)
    return best[1] if best else None


def cups(by):
    out = []
    # ---- Copa Chile: 8 groups, the first two of each to the round of 16
    seats = [[("gd", GD_CC, g * 4 + s) for s in range(4)] for g in range(8)]
    ties, tgs = [], []
    for g in range(8):
        ix = []
        for r, a, b in SCHED:
            ix.append(len(ties))
            ties.append((r, seats[g][a], seats[g][b]))
        tgs.append(dict(mode=0, keyfor=["CCHK"], ties=ix, item="Copa Chile - Grupo %s" % "ABCDEFGH"[g], host=LP, noitem=True))
    out.append(dict(code="CCHG", name="Copa Chile - Grupos", own=True, under="CCHK", item="Fase de grupos", host=LP, et=False, pens=False, tier=1, noitem=True,
                    gstage=dict(owner="CCHK", item="Fase de grupos", pages=[[g] for g in range(8)]), fill="01-20",
                    rounds=[(1, 0, d, None) for d in ("02-04", "03-04", "06-17", "07-01", "07-15", "07-29", "08-12", "08-26")],
                    names=["Fecha %d" % i for i in range(1, 9)], ties=ties, rtie=[], tgroups=tgs))
    kt = [(0, Tg(("CCHG", g), 1), Tg(("CCHG", g ^ 1), 2)) for g in range(8)]
    kt += [(1, Wn(0), Wn(1)), (1, Wn(2), Wn(3)), (1, Wn(4), Wn(5)), (1, Wn(6), Wn(7))]
    kt += [(2, Wn(8), Wn(9)), (2, Wn(10), Wn(11)), (3, Wn(12), Wn(13))]
    out.append(dict(code="CCHK", name="Copa Chile", own=(56, 68), item="Eliminatorias", host=LP, et=False, pens=True, tier=1, fill="08-29", flags=2 | 16,
                    rounds=[(2, 0, "09-15", "09-22"), (2, 0, "10-06", "10-13"), (2, 0, "12-02", "12-09"), (1, 0, "12-16", None)],
                    names=["Oitavas de final", "Quartas de final", "Semifinais", "Final"], ties=kt, rtie=[],
                    groups=[[Tg(("CCHG", g), 1) for g in range(8)], [Tg(("CCHG", g), 2) for g in range(8)]]))
    # ---- the Libertadores play-off: the Copa's champion v the Primera's 3rd, one match (the better placed at home)
    out.append(dict(code="CH4", name="Playoff Libertadores", own=False, item="Jogo",   # 30/11/2026: an item of the Liga de Primera, not its own entry
                host=LP, et=True, pens=True, tier=1, fill="12-17", flags=2,
                    rounds=[(1, 0, "12-23", None)], names=["Jogo unico"], ties=[(0, Wn(14, "CCHK"), T(LP, 3))], rtie=[]))
    # ---- Copa de la Liga: 4 groups of 4 (home and away), semi-finals in two legs, a final in one match
    seats = [[("gd", GD_CL, g * 4 + s) for s in range(4)] for g in range(4)]
    ties, tgs, base = [], [], 0
    for g in range(4):
        t_, ix = rr_ties(seats[g], base)
        ties += t_
        base += len(t_)
        tgs.append(dict(mode=0, keyfor=["CLK"], ties=ix, item="Copa de la Liga - Grupo %s" % "ABCD"[g], host=LP, noitem=True))
    out.append(dict(code="CLG", name="Copa de la Liga - Grupos", own=True, under="CLK", item="Fase de grupos", host=LP, et=False, pens=False, tier=1, noitem=True,
                    gstage=dict(owner="CLK", item="Fase de grupos", pages=[[g] for g in range(4)]), fill="03-05",
                    rounds=[(1, 0, d, None) for d in ("03-17", "03-31", "04-14", "04-28", "05-12", "05-26")], names=["Fecha %d" % i for i in range(1, 7)],
                    ties=ties, rtie=[], tgroups=tgs))
    out.append(dict(code="CLK", name="Copa de la Liga", own=True, item="Eliminatorias", host=LP, et=False, pens=True, tier=1, fill="06-10", flags=16,
                    rounds=[(2, 0, "08-18", "09-01"), (1, 0, "10-28", None)], names=["Semifinais", "Final"],
                    ties=[(0, Tg(("CLG", 0), 1), Tg(("CLG", 2), 1)), (0, Tg(("CLG", 1), 1), Tg(("CLG", 3), 1)), (1, Wn(0), Wn(1))], rtie=[]))
    # ---- Supercopa: the four (the Copa de la Liga's and the Copa Chile's champions of the year before, the Primera's 1st and 2nd), single matches
    # 02/12/2026 (the user): played in 2026 too -- the real Final Four of Vina del Mar (semi-finals 20 and 21/01, final 25/01: Coquimbo Unido
    # champion on penalties); from 2027 the sources
    out.append(dict(code="CSUP", name="Supercopa de Chile", own=True, item="Final Four", host=LP, et=False, pens=True, tier=1, fill="01-02", flags=2,
                    y1=(2026, [("Coquimbo Unido", "Deportes Limache"), ("Universidad Católica", "Huachipato FC")], [LP]),
                    rounds=[(1, 0, "01-21", None), (1, 0, "01-25", None)], names=["Semifinais", "Final"],
                    ties=[(0, LY(LP, 1), Cw("CLK", 2)), (0, LY(LP, 2), Cw("CCHK", 2)), (1, Wn(0), Wn(1))], rtie=[]))
    # ---- Segunda: the repechaje of the 4th of each zone (two legs): its winner joins the title's liguilla, its loser the descent's (7 clubs each)
    out.append(dict(code="SREP", name="Repechaje", host=SN, et=False, pens=True, tier=3, fill="07-13", flags=16,
                    rounds=[(2, 0, "07-18", "07-25")], names=["Repechaje"], ties=[(0, T(SN, 4), T(SS, 4))], rtie=[]))
    # ---- Primera B: the Liguilla of access (the 2nd v the lowest winner of the quarter-finals, reseeded)
    out.append(dict(code="BLG", name="Liguilla de ascenso", host=CB, et=False, pens=True, tier=2, fill="11-16", flags=16,
                    rounds=[(2, 0, "11-21", "11-25"), (2, 1, "11-28", "12-02"), (2, 0, "12-06", "12-10")],
                    names=["Quartas de final", "Semifinais", "Final"],
                    ties=[(0, T(CB, 3), T(CB, 8)), (0, T(CB, 4), T(CB, 7)), (0, T(CB, 5), T(CB, 6)),
                          (1, T(CB, 2), Wn(2)), (1, Wn(1), Wn(0)), (2, Wn(3), Wn(4))], rtie=[(5, 1, 0)]))
    # ---- Tercera A: the Liguilla (2nd-5th): semi-finals and final in two legs; its winner goes up with the champion
    out.append(dict(code="TAL", name="Liguilla de ascenso", host=TA, et=False, pens=True, tier=4, fill="10-18", flags=16,
                    rounds=[(2, 0, "10-24", "10-31"), (2, 0, "11-07", "11-14")], names=["Semifinais", "Final"],
                    ties=[(0, T(TA, 2), T(TA, 5)), (0, T(TA, 3), T(TA, 4)), (1, Wn(0), Wn(1))], rtie=[(2, 3, 0)]))
    # ---- Tercera B: the 2nd of a zone v the 3rd of the other, two legs; the winners go up
    out.append(dict(code="TBP", name="Playoffs de ascenso", host=TN, et=False, pens=True, tier=5, fill="11-01", flags=16,
                    rounds=[(2, 0, "11-07", "11-14")], names=["Playoffs"],
                    ties=[(0, T(TN, 2), T(TS, 3)), (0, T(TS, 2), T(TN, 3))], rtie=[(0, 4, 0), (1, 4, 0)]))
    return out


def apply(pl, root, base, log=print):
    kit = K.Kit(pl, root, base, log, CODE)
    by = kit.by
    by[LP] = {"name": LP, "rid": RID_LP, "cid": CID_LP, "region": -1, "slot": 255}
    PH = [ST, SD]
    for n in [CB, SN, SS, TA, TN, TS, AS] + PH:
        if n not in by:
            raise B.BuildError("chile: the recipe has no %r" % n)
    cs = cups(by)
    kit.add_cups(cs)
    rid_of = kit.rid_of
    kit.write_tables()
    kit.cup_lines()
    L = kit.lines
    # ---- the draws: the Copa Chile (8 groups of 4: the Primera's 1-8, 9-16, the B's 1-8, 9-16) and the Copa de la Liga (4 groups by the table)
    # 01/12/2026: the season's clubs (strongest squad first), not the table -- on 20/01 the tables are not this season's yet: 2026 drew
    # 16 of the 32, 2027 28 (the groups played with empty seats)
    kit.draw_lines([dict(id=GD_CC, seed=83, ng=8, sz=4, fields=[(Sq(LP, p), T(LP, p)) for p in range(1, 17)] + [(Sq(CB, p), T(CB, p)) for p in range(1, 17)]),
                    dict(id=GD_CL, seed=89, ng=4, sz=4, fields=[(T(LP, p), None) for p in range(1, 17)])])
    # the Copa Chile's zones: every club of the pyramid on the line from the north to the south (the Primera's from the game's list)
    geo = []
    for n in (CB, SN, SS, TA, TN, TS):
        for nm, t in zip(by[n].get("club_names") or [], by[n].get("teams") or []):
            g_ = geo_of(nm)
            if g_ is not None:
                geo += [t, g_]
    gc = B.game_clubs(base)
    for reg_, _c, _n, teams in B.game_leagues(base):
        if reg_ == RID_LP:
            for t in teams:
                g_ = geo_of(gc.get(t, ("",))[0])
                if g_ is None:
                    log("chile: no place on the line for %r" % gc.get(t))
                else:
                    geo += [t, g_]
    L.append("sline fl26_swiss_gdgeo %d %d %s" % (GD_CC, len(geo) // 2, " ".join(str(x) for x in geo)))
    # ---- the Segunda's two leagues of the second half of the year (the 3 first of each zone / the 3 last): fl26swiss mphase
    ent = kit.ent_of()
    late = []

    def mph(lg, fill, after, srcs, host, name):
        v = [by[lg]["rid"], wd(fill), by[after]["rid"], len(srcs)] + [kit.enc(x) for x in srcs]
        L.append("sline fl26_swiss_mphase " + " ".join(str(x) for x in v))
        ids = ent.get(by[lg]["cid"], [])
        late.extend([by[lg]["rid"], len(ids)] + ids)
        L.append("lphase %d %d 2" % (by[host]["rid"], by[lg]["rid"]))
        L.append("lpname %d %s" % (0x8000 + by[lg]["rid"], name))
    mph(ST, "07-27", SN, [T(SN, 1), T(SS, 1), T(SN, 2), T(SS, 2), T(SN, 3), T(SS, 3), Wn(0, "SREP")], SN, "Liguilla do titulo")
    mph(SD, "07-27", SN, [T(SN, 5), T(SS, 5), T(SN, 6), T(SS, 6), T(SN, 7), T(SS, 7), Ls(0, "SREP")], SN, "Liguilla do descenso")
    # zones of one popup: the Segunda's two zones, the Tercera B's two
    for a, b, na, nb in ((SN, SS, "Norte", "Sul"), (TN, TS, "Norte", "Sul")):
        L.append("lpname %d %s" % (by[a]["rid"], na))
        L.append("lphase %d %d 3" % (by[a]["rid"], by[b]["rid"]))
        L.append("lpname %d %s" % (by[b]["rid"], nb))

    folds, fsub, folder = kit.folders(701)
    folder("Primera B Chile", [CB])
    folder("Segunda Profesional", [SN, SS, ST, SD])
    folder("Tercera A Chile", [TA])
    folder("Tercera B Chile", [TN, TS, AS])

    # ---- the New Year (fl26join's regional mover): the Primera (the game's league, RGF_EXT) 2 down; the B: champion up, last down; ...
    # the holding league of the associations comes first: its old clubs lead the list the mover writes (the oldest waits longest)
    groups_ = [by[AS]["rid"], 6, 0, 0, 0, by[AS]["slot"], RID_LP, 1, 16, 0, 2, 255,   # 30/11/2026: 16 kept (the pyramid fills it from the Primera B)
                 by[CB]["rid"], 2, 16, 1, 1, by[CB]["slot"], by[SN]["rid"], 3, 7, 0, 0, by[SN]["slot"],
               by[SS]["rid"], 3, 7, 0, 0, by[SS]["slot"], by[TA]["rid"], 4, 14, 1, 4, by[TA]["slot"],
               by[TN]["rid"], 5, 14, 1, 2, by[TN]["slot"], by[TS]["rid"], 5, 14, 1, 2, by[TS]["slot"]]
    flags_ = [RID_LP, 4, by[AS]["rid"], 32]
    ties_ = []
    for c in cs:
        for tie, win, lose, *par in c["rtie"]:
            ties_ += [c["rid"], tie, win, lose | (par[0] << 6 if par else 0)]
    reg = kit.regional_line(groups_, [], [], ties_, [])
    rlast = [by[SD]["rid"], 2, 4, 0, 0]
    rfirst = [by[ST]["rid"], 1, 2, 0, 0]

    # ---- the places: Libertadores CHI 1-2 the table's first two, CHI 3 the Copa de la Liga's champion, CHI 4 the play-off's winner; Sudamericana the
    # play-off's loser and the table's next three
    # modern CONMEBOL: CHI 1-2 the groups; CHI 3 the Copa de la Liga's champion and CHI 4 the play-off's winner in the Libertadores' phase 2
    L += ["uefa %d 1 3 0" % RID_LP, "uefa %d 2 3 0" % RID_LP]
    qual = {"f2": {"%d:3" % RID_LP: ("%d:0" % rid_of["CLK"], RID_LP), "%d:4" % RID_LP: ("%d:0" % rid_of["CH4"], RID_LP)}}

    def sud(l):
        swap = {"%d:5" % RID_LP: "%d:250" % rid_of["CH4"], "%d:6" % RID_LP: "%d:1" % RID_LP, "%d:7" % RID_LP: "%d:1" % RID_LP, "%d:8" % RID_LP: "%d:1" % RID_LP}
        return K.sud_swap(l, RID_LP, swap, {"%d:250" % rid_of["CH4"]: RID_LP})
    kit.write_world(reg, flags_, folds, fsub, [], drop=[r"^uefa %d " % RID_LP], sud=sud, rlate=late, rlast=rlast, rfirst=rfirst, qual=qual)
    log("chile: %d cup(s), %d mid-year league(s), Select Team folders %d" % (len(cs), len(PH), len(folds)))
