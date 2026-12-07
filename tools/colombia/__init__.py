"""Colombia's own rules (Mod Studio, FL 2027): what a recipe with "country_rules": [..., "colombia"] gets after the build has written the
world's tables and its world file -- leaguebuilder.build() calls apply(pl, root, base, log).  It runs AFTER Uruguay's, Paraguay's, Venezuela's
and Bolivia's, so every list it shares with them is MERGED, never replaced.  Formats, sources and decisions: D:\\FL26Lab\\GUIA-COLOMBIA-FL27.md
(Dimayor's Reglamento Liga 2026 V12, art. 4-34; the Torneo BetPlay's and the Copa BetPlay's of 2026; the Difutbol's Reglamento Interclubes 2026).

  Liga BetPlay   the game's own league (reg 119 = 168 Liga I + 169 Liga II, comp 122, the 20 clubs of 2026), the way the Liga Profesional is:
                 Liga I (19 rounds) -> quarter-finals, semi-finals, final in two legs (CLI); Liga II (19 rounds) -> two quadrangulares of the
                 8 best (CLQ) and their leaders' final (CLF); the annual table (Reclasificacion) is the sum of the two; the promedio of 3 years
                 (6 tournaments) relegates 2; Libertadores COL 1 the Liga I's champion, COL 2 the Liga II's, COL 3-4 the Reclasificacion's best
                 with no place; Sudamericana the Copa's champion and the 3 next; Superliga: the two champions of the year before, two legs
  Torneo BetPlay 16 clubs, 30 rounds in two halves (15 each): each half's 8 best in 2 quadrangulares (TBQ1/TBQ2) and a final (TBF1/TBF2);
                 the two champions play the Gran Final (TBGF, the winner goes up), its loser plays the best of the annual table with no final
                 (TBREP, the winner goes up) [adaptacao: the 3rd to 6th place of the table]
  Primera C      27 regional groups (leagues, double round robin); the 88 qualifiers (2 of 4-6 clubs, 3 of 7-8, 4 of 9-10, 5 of 11-12) play the
                 seven phases of the Fase final (CCF): second and third phases by zone, fourth to sixth national, semi-finals, final, two legs,
                 the odd fields filled by the best loser (TC_F2_TIEKEY)
  Copa BetPlay   36 clubs: 1A the 9th-20th of the Liga I and the 9th-16th of the Torneo BetPlay's 1st half in 4 groups of 5 (3 + 2, single
                 round, gdraw 6); 1B the 8 best of each (A 1 v B 8 ..., the B side decides at home); the round of 16 (the 8 of the groups v the
                 8 winners of 1B), quarter-finals, semi-finals, final in two legs
  New Year       fl26join's regional mover: the Liga BetPlay by promedio (rprom2: 3 seasons, 2 down), the Gran Final's winner and the repechaje's
                 up; no C -> B access in 2027 (the real C Especial is a 2028 matter)"""
import collections, os, re, json
import leaguebuilder as B
import mkleague as M
from argentina import wd
import andeskit as K
from andeskit import T, Wn, Ls, Rk, Tg, H, Md, Cw, rr_ties

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = "FL_COL_"
LI, LI1, LI2 = "LI", "LI1", "LI2"         # the game's league: the whole season (119), the Liga I (168), the Liga II (169)
RID_LI, RID_LI1, RID_LI2, CID_LI = 119, 168, 169, 122
TB = "Torneo BetPlay"
C1 = "Primera C1"
CG = ["Primera C Grupo %d" % i for i in range(1, 28)]
HB1, HB2 = 7, 8                           # the Torneo BetPlay's halves (Uruguay 1-2, Paraguay 3-4, Venezuela 5-6)
GD_CB = 6                                 # the Copa BetPlay's draw (Uruguay 0-3, Venezuela 4, Bolivia 5)
ZONE = {}                                 # group number -> zone, from col_mundo.json


def qual(n):
    """how many of a group go to the second phase (Reglamento Interclubes 2026, art. 24)"""
    return 2 if n <= 6 else 3 if n <= 8 else 4 if n <= 10 else 5


def quad_cup(code, name, host, src, finalcode, dates, fill):
    """the 8 best of a table in two quadrangulares of 4 (two legs): the 1st heads A, the 2nd B; 3rd-8th by the snake [adaptacao: no draw]"""
    A = [src(p) for p in (1, 4, 5, 8)]
    Bx = [src(p) for p in (2, 3, 6, 7)]
    t1, i1 = rr_ties(A, 0)
    t2, i2 = rr_ties(Bx, len(t1))
    return dict(code=code, name=name, host=host, et=False, pens=False, tier=1, fill=fill, quiet=True,
                gstage=dict(owner=host, item=name, pages=[[0], [1]]),
                rounds=[(1, 0, d, None) for d in dates], names=["Rodada %d" % i for i in range(1, 7)], ties=t1 + t2, rtie=[],
                tgroups=[dict(mode=0, keyfor=[finalcode], ties=i1, item="%s - Grupo A" % name, host=host, noitem=True),
                         dict(mode=0, keyfor=[finalcode], ties=i2, item="%s - Grupo B" % name, host=host, noitem=True)])


def rr5(seats, base):
    """a single round robin of 5 (one rests a round): 5 rounds of 2 matches; returns (ties, their indexes)"""
    s = list(range(5)) + [None]
    ties, ix = [], []
    for r in range(5):
        for k in range(3):
            a, b = s[k], s[5 - k]
            if a is None or b is None:
                continue
            ix.append(base + len(ties))
            ties.append((r, seats[a], seats[b]))
        s = [s[0], s[5]] + s[1:5]
    return ties, ix


def fold(xs):
    """pairs of a bracket by seed: the first v the last"""
    n = len(xs)
    return [(xs[i], xs[n - 1 - i]) for i in range(n // 2)]


def c_pairs(zone_groups, sizes):
    """the second phase of one zone: the qualifiers (group, place) by place then by group, paired best v worst, never two of one group"""
    lst = []
    for p in range(1, 6):
        lst += [(g, p) for g in zone_groups if qual(sizes[g]) >= p]
    out, a, b = [], list(lst), []
    while a:
        x = a.pop(0)
        j = next((k for k in range(len(a) - 1, -1, -1) if a[k][0] != x[0]), None)
        if j is None:                       # only one group left: pair within it
            j = len(a) - 1
        out.append((x, a.pop(j)))
    return out


def cups(by, sizes, zones):
    out = []
    # ---- Liga I: the 8 best of its table, quarter-finals, semi-finals, final in two legs; the better placed decides at home (art. 12-14)
    t = [(0, T(LI1, 1), T(LI1, 8)), (0, T(LI1, 2), T(LI1, 7)), (0, T(LI1, 3), T(LI1, 6)), (0, T(LI1, 4), T(LI1, 5)),
         (1, Wn(0), Wn(3)), (1, Wn(1), Wn(2)), (2, Wn(4), Wn(5))]
    out.append(dict(code="CLI", name="Fase final", host=LI1, et=False, pens=True, tier=1, fill="05-04", flags=16,
                    rounds=[(2, 0, "05-09", "05-16"), (2, 0, "05-23", "05-30"), (2, 0, "06-03", "06-07")],
                    names=["Quartas de final", "Semifinais", "Final"], ties=t, rtie=[]))
    # ---- Liga II: 2 quadrangulares of the 8 best and their leaders' final (art. 21-26)
    out.append(quad_cup("CLQ", "Quadrangulares", LI2, lambda p: T(LI2, p), "CLF", ["11-07", "11-14", "11-21", "11-28", "12-02", "12-05"], "11-01"))
    out.append(dict(code="CLF", name="Final do Finalización", host=LI2, et=False, pens=True, tier=1, fill="12-06", flags=16,
                    rounds=[(2, 0, "12-09", "12-13")], names=["Final"],
                    ties=[(0, Tg(("CLQ", 0), 1), Tg(("CLQ", 1), 1))], rtie=[]))
    # ---- Torneo BetPlay: each half's quadrangulares and final, the Gran Final, the repechaje
    out.append(quad_cup("TBQ1", "Quadrangulares I", TB, lambda p: H(HB1, p), "TBF1", ["05-09", "05-16", "05-23", "05-30", "06-06", "06-13"], "05-03"))
    out.append(dict(code="TBF1", name="Final do 1o semestre", popup="Finais", host=TB, et=False, pens=True, tier=2, fill="06-14", flags=16,   # 04/12/2026 (the user): the 3 finals one item, the popup had 14
                    rounds=[(2, 0, "06-20", "06-27")], names=["Final do 1o semestre"], ties=[(0, Tg(("TBQ1", 0), 1), Tg(("TBQ1", 1), 1))], rtie=[]))
    out.append(quad_cup("TBQ2", "Quadrangulares II", TB, lambda p: H(HB2, p), "TBF2", ["10-31", "11-07", "11-14", "11-21", "11-28", "12-05"], "10-25"))
    out.append(dict(code="TBF2", name="Final do 2o semestre", page_of="TBF1", host=TB, et=False, pens=True, tier=2, fill="12-06", flags=16,
                    rounds=[(2, 0, "12-09", "12-13")], names=["Final do 2o semestre"], ties=[(0, Tg(("TBQ2", 0), 1), Tg(("TBQ2", 1), 1))], rtie=[]))
    # the Gran Final: the two semester champions, two legs, the better placed of the annual table at home in the 2nd; the same club twice goes up with no match
    out.append(dict(code="TBGF", name="Final anual", page_of="TBF1", host=TB, et=False, pens=True, tier=2, fill="12-14", flags=16 | 64,
                    rounds=[(2, 0, "12-16", "12-20")], names=["Final anual"], ties=[(0, Md(9, 1, 0), Md(9, 1, 1))],
                    groups=[[T(TB, 1)], [Wn(0, "TBF1"), Wn(0, "TBF2")]], rtie=[(0, 1, 0)]))
    # the repechaje: the Gran Final's loser v the best of the annual table's 3rd-6th place [adaptacao: the best with no final]
    out.append(dict(code="TBREP", name="Repechaje", host=TB, et=False, pens=True, tier=2, fill="12-21", flags=16,
                    rounds=[(2, 0, "12-23", "12-27")], names=["Repechaje"], ties=[(0, Ls(0, "TBGF"), Rk(0, 1))],
                    groups=[[T(TB, p) for p in (3, 4, 5, 6)]], rtie=[(0, 1, 0)]))
    # ---- Copa BetPlay: 1A four groups of 5 (3 of the A + 2 of the B), single round
    seats = [[("gd", GD_CB, g * 5 + s) for s in range(5)] for g in range(4)]
    ties, tgs, base = [], [], 0
    for g in range(4):
        t_, ix = rr5(seats[g], base)
        ties += t_
        base += len(t_)
        tgs.append(dict(mode=0, keyfor=["CCK"], ties=ix, item="Copa BetPlay - Grupo %s" % "ABCD"[g], host=LI1, noitem=True))
    out.append(dict(code="CCG", name="Copa BetPlay - Grupos", own=True, under="CCK", item="Fase de grupos", host=LI1, et=False, pens=False, tier=1,
                    noitem=True, gstage=dict(owner="CCK", item="Fase de grupos", pages=[[g] for g in range(4)]),
                    fill="05-07", rounds=[(1, 0, d, None) for d in ("05-14", "05-28", "06-25", "07-09", "07-23")],
                    names=["Rodada %d" % i for i in range(1, 6)], ties=ties, rtie=[], tgroups=tgs))
    # 1B: the A's 1st-8th v the B's 8th-1st (the B side decides at home), then the round of 16, quarter-finals, semi-finals, final
    kt = [(0, H(HB1, 9 - p), T(LI1, p)) for p in range(1, 9)]
    q1 = [Tg(("CCG", g), 2) for g in range(4)] + [Tg(("CCG", g), 1) for g in range(4)]       # the 8 of the groups: runners-up v the best 1B winners
    kt += [(1, q1[k], Wn(k)) for k in range(8)]
    kt += [(2, Wn(8), Wn(9)), (2, Wn(10), Wn(11)), (2, Wn(12), Wn(13)), (2, Wn(14), Wn(15))]
    kt += [(3, Wn(16), Wn(17)), (3, Wn(18), Wn(19)), (4, Wn(20), Wn(21))]
    out.append(dict(code="CCK", name="Copa BetPlay", own=(123, 126), item="Eliminatorias", host=LI1, et=False, pens=True, tier=1, fill="07-30", flags=16,
                    rounds=[(2, 0, "08-06", "08-13"), (2, 0, "09-10", "09-17"), (2, 0, "10-01", "10-08"), (2, 0, "11-05", "11-12"), (2, 0, "12-03", "12-10")],
                    names=["Fase 1B", "Oitavas de final", "Quartas de final", "Semifinais", "Final"], ties=kt, rtie=[],
                    groups=[[Tg(("CCG", g), 2) for g in range(4)], [Tg(("CCG", g), 1) for g in range(4)]]))
    # ---- Superliga: the two champions of the year before, two legs; the same club twice: no match
    # 02/12/2026 (the user): 2026 the real sides -- Junior (Finalizacion 2025) at home on 15/01 (1-1), Santa Fe (Apertura 2025) on 21/01 (3-0)
    out.append(dict(code="CSUP", name="Superliga", own=(124, 131), item="Final", host=LI1, et=False, pens=True, tier=1, fill="01-02", flags=64,
                    y1=(2026, [("Junior FC", "Independiente Santa Fe")], [LI]),
                    rounds=[(2, 0, "01-15", "01-21")], names=["Final"], ties=[(0, Md(9, 0, 0), Md(9, 0, 1))],
                    groups=[[Cw("CLI", 2), Cw("CLF", 2)]], rtie=[]))
    # ---- Primera C: the Fase final, seven phases
    out.append(c_final(by, sizes, zones))
    return out


def c_final(by, sizes, zones):
    ties, grp = [], []
    zl = {z: [g for g in sorted(sizes) if zones[g] == z] for z in ("Centro", "Caribe", "Santanderes")}
    src = lambda g, p: T(CG[g - 1], p)
    # phase 2 (round 0): by zone
    r0, z_ix = [], {}
    for z in ("Centro", "Caribe", "Santanderes"):
        z_ix[z] = []
        for (a, b) in c_pairs(zl[z], sizes):
            z_ix[z].append(len(ties) + len(r0))
            r0.append((0, src(*a), src(*b)))
    ties += r0
    # best losers of the odd zones: groups 0 (Caribe), 1 (Santanderes)
    grp.append([Ls(k) for k in z_ix["Caribe"]])
    grp.append([Ls(k) for k in z_ix["Santanderes"]])

    def next_round(rnd, win_by_zone):
        out = []
        for z, ws in win_by_zone.items():
            for a, b in fold(ws):
                out.append((rnd, a, b))
        return out
    wc = [Wn(k) for k in z_ix["Centro"]]
    wl = [Wn(k) for k in z_ix["Caribe"]] + [Rk(0, 1)]
    ws = [Wn(k) for k in z_ix["Santanderes"]] + [Rk(1, 1)]
    # phase 3 (round 1): by zone, the fields made even by the best losers
    base1 = len(ties)
    r1 = []
    for z, w in (("Centro", wc), ("Caribe", wl), ("Santanderes", ws)):
        for a, b in fold(w):
            r1.append((1, a, b))
    ties += r1
    w1 = [Wn(base1 + i) for i in range(len(r1))]
    grp.append([Ls(base1 + i) for i in range(len(r1))])
    # phase 4 (round 2): national, 23 winners + the best loser of phase 3
    f2 = w1 + [Rk(2, 1)]
    base2 = len(ties)
    r2 = [(2, a, b) for a, b in fold(f2)]
    ties += r2
    w2 = [Wn(base2 + i) for i in range(len(r2))]
    base3 = len(ties)
    r3 = [(3, a, b) for a, b in fold(w2)]
    ties += r3
    w3 = [Wn(base3 + i) for i in range(len(r3))]
    base4 = len(ties)
    r4 = [(4, a, b) for a, b in fold(w3)]
    ties += r4
    w4 = [Wn(base4 + i) for i in range(len(r4))] + [Rk(3, 1)]
    grp.append([Ls(base4 + i) for i in range(len(r4))])
    base5 = len(ties)
    r5 = [(5, a, b) for a, b in fold(w4)]
    ties += r5
    w5 = [Wn(base5 + i) for i in range(len(r5))]
    ties.append((6, w5[0], w5[1]))
    return dict(code="CCF", name="Fase final", own=False, item="Fase final",   # 30/11/2026: an item of the Primera C (its Grupo 1), not its own entry
                host=CG[0], et=False, pens=True, tier=3, fill="09-01",
                flags=16, flags2=1,
                rounds=[(2, 0, "09-12", "09-19"), (2, 0, "10-03", "10-10"), (2, 0, "10-17", "10-24"), (2, 0, "10-31", "11-07"),
                        (2, 0, "11-14", "11-21"), (2, 0, "11-28", "12-05"), (2, 0, "12-12", "12-19")],
                names=["Segunda fase", "Terceira fase", "Quarta fase", "Quinta fase", "Sexta fase", "Semifinais", "Final"], ties=ties, rtie=[], groups=grp)


def apply(pl, root, base, log=print):
    """the rules on a world just built: its tables (root/common/etc/pesdb) and its world file (root/fl26world.txt)"""
    mundo = json.load(open(os.path.join(HERE, "data", "col_mundo.json"), encoding="utf-8"))
    sizes = {int(g): len(v["clubs"]) for g, v in mundo["C"].items()}
    zones = {int(g): v["zone"] for g, v in mundo["C"].items()}
    kit = K.Kit(pl, root, base, log, CODE)
    by = kit.by
    # the game's league as three "leagues" of the kit: the whole season (119), the first tournament (168) and the second (169), one competition
    for n, rid in ((LI, RID_LI), (LI1, RID_LI1), (LI2, RID_LI2)):
        by[n] = {"name": n, "rid": rid, "cid": CID_LI, "region": -1, "slot": 255}
    for n in [TB, C1] + CG:
        if n not in by:
            raise B.BuildError("colombia: the recipe has no %r" % n)
    cs = cups(by, sizes, zones)
    kit.add_cups(cs)
    rid_of, enc = kit.rid_of, kit.enc
    kit.write_tables()
    kit.cup_lines()
    L = kit.lines

    # ---- the Copa BetPlay's draw: 5 pots of 4 -- the A's 9th-12th, 13th-16th, 17th-20th (Liga I) and the B's 9th-12th, 13th-16th (1st half)
    field = [T(LI1, p) for p in range(9, 13)] + [T(LI1, p) for p in range(13, 17)] + [T(LI1, p) for p in range(17, 21)] \
        + [H(HB1, p) for p in range(9, 13)] + [H(HB1, p) for p in range(13, 17)]
    kit.draw_lines([dict(id=GD_CB, seed=61, ng=4, sz=5, fields=[(x, None) for x in field])])

    # ---- the Liga I / Liga II dates (the real 2026 calendar, 19 rounds each) and the Torneo BetPlay's halves
    d1 = ["01-17", "01-24", "01-31", "02-07", "02-11", "02-14", "02-21", "02-28", "03-07", "03-11", "03-14", "03-21", "03-28", "04-04", "04-08",
          "04-11", "04-18", "04-25", "05-02"]
    d2 = ["07-18", "07-25", "08-01", "08-08", "08-12", "08-15", "08-22", "08-29", "09-02", "09-05", "09-12", "09-19", "09-23", "09-26", "10-03",
          "10-10", "10-14", "10-17", "10-24"]
    L.append("sline fl26_swiss_ldates %d %d %s" % (RID_LI1, len(d1), " ".join(str(wd(x)) for x in d1)))
    L.append("sline fl26_swiss_ldates %d %d %s" % (RID_LI2, len(d2), " ".join(str(wd(x)) for x in d2)))
    tbr = by[TB]["rid"]
    L.append("sline fl26_swiss_lhalf %d %d 0 14 0 0 0" % (HB1, tbr))
    L.append("sline fl26_swiss_lhalf %d %d 15 29 0 0 0" % (HB2, tbr))
    for h, nm in ((HB1, "Apertura"), (HB2, "Finalización")):
        L.append("lphase %d %d 4" % (tbr, h))
        L.append("lpname %d %s" % (0xBF00 + h, nm))
    L.append("lpname %d Reclasificacion" % tbr)
    # the C's groups: one popup, the zone in each name
    g0 = by[CG[0]]["rid"]
    L.append("lpname %d Grupo 1" % g0)
    for k in range(1, 27):
        L.append("lphase %d %d 3" % (g0, by[CG[k]]["rid"]))
        L.append("lpname %d Grupo %d" % (by[CG[k]]["rid"], k + 1))

    # ---- Select Team folders (ids from 301 up; Bolivia's 301-)
    folds, fsub, folder = kit.folders(401)
    folder("Torneo BetPlay", [TB])
    folder("Primera C1", [C1])
    pc = folder("Primera C", [])
    for z, nm in (("Centro", "Centro"), ("Caribe", "Caribe"), ("Santanderes", "Santanderes")):
        folder("Primera C - %s" % nm, [CG[g - 1] for g in sorted(sizes) if zones[g] == z], pc)

    # ---- the New Year (fl26join's regional mover): the Liga BetPlay (a league of the game's, RGF_EXT) by promedio, the Torneo BetPlay's two up
    groups_, flags_ = [], []
    groups_ += [RID_LI1, 1, 20, 0, 0, 255]   # 30/11/2026: Art. 5, 20 clubs kept (the pyramid fills it from the Torneo BetPlay)
    flags_ += [RID_LI1, 4 | 16]
    groups_ += [tbr, 2, 16, 0, 2, by[TB]["slot"]]            # the B sends 2 down to the C1 from the 2028 closing on (rdown: none before)
    flags_ += [tbr, 16]
    c1 = by[C1]["rid"]
    groups_ += [c1, 3, 30, 2, 2, by[C1]["slot"]]             # the C1: 30 clubs, 2 up to the B, 2 down to the C's groups
    flags_ += [c1, 2]                                         # RGF_EMPTY: it has no clubs until the New Year of 2027
    homes_ = []
    for n in CG:
        groups_ += [by[n]["rid"], 4, 0, 0, 0, by[n]["slot"]]  # the C's groups are tier 4 from the start: tier 3 is the C1's
        flags_ += [by[n]["rid"], 1 | 16]                      # RGF_HOME: a club comes back to its own group; RGF_SIZE
        for t in by[n].get("teams") or []:
            homes_ += [t, by[n]["rid"]]
    ties_ = []
    for c in cs:
        for tie, win, lose, *par in c["rtie"]:
            ties_ += [c["rid"], tie, win, lose | (par[0] << 6 if par else 0)]
    reg = kit.regional_line(groups_, homes_, [], ties_, [])
    # the promedio: Dimayor's tabla del descenso (6 tournaments: 2024, 2025 and the season in play), the 2 worst go down
    prom = mundo["promedio"]
    tid = {k: v for k, v in mundo["game_tid"].items()}
    rows_ = []
    for nm, (pj24, p24, pj25, p25) in prom.items():
        t = tid.get(nm)
        if t is None:
            log("colombia: promedio: %r has no team id" % nm)
            continue
        if pj24:
            rows_ += [t, 2024, p24, pj24, 0]
        if pj25:
            rows_ += [t, 2025, p25, pj25, 0]
    ent = kit.ent_of()
    sleep_ids = ent.get(by[C1]["cid"], [])
    ccf = rid_of["CCF"]
    inv = [x for yr in range(2027, 2034) for x in (ccf, 2, 3, yr)]   # 30/11/2026: the season is the one CLOSING (fl26join): the C1 is filled
    # in 2026 by the pyramid (its 30, tier 3 short of 30); from the turn that closes 2027 on, the C's 2 finalists go up. Before, "30 in 2027"
    # came one turn late and put 30 more in a full C1 (54 -- the mover then sent 24 of its own clubs down)
    # 05/12/2026 (the user): the game's own playoffs of the Liga I and II (160, 161) never enter a season -- ours (CLI, CLQ/CLF) decide
    # the halves; they played beside ours, two champions a half (fl26join rblock: enter_season answered false)
    extra = ["jline fl26_join_rblock 160 161",
             "jline fl26_join_rdown %d 2026 0 %d 2027 0" % (tbr, tbr),
             "jline fl26_join_rshape %d 2028 30 1" % c1,
             "jline fl26_join_rsleep %d %d %s" % (c1, len(sleep_ids), " ".join(str(x) for x in sleep_ids)),
             "jline fl26_join_rinvite " + " ".join(str(x) for x in inv),
             "jline fl26_join_rtotal %d %d %d" % (RID_LI, RID_LI1, RID_LI2),
             "jline fl26_join_rprom2 %d 2 3 2 0 %d %s" % (RID_LI, len(rows_) // 5, " ".join(str(x) for x in rows_))]

    # ---- the places: Libertadores COL 1 the Liga I's champion, COL 2 the Liga II's, COL 3-4 the annual table's best with no place;
    # Sudamericana COL 1 the Copa's champion, COL 2-4 the annual table's best with no place
    # modern CONMEBOL: COL 1-2 the groups, COL 3-4 the Reclasificacion's next two in the Libertadores' phase 2 (the native places 168:3 and 168:4)
    L += ["uefa %d 0 3 %d" % (rid_of["CLI"], RID_LI), "uefa %d 0 3 %d" % (rid_of["CLF"], RID_LI)]
    qual = {"f2": {"%d:3" % RID_LI1: ("%d:3" % RID_LI, 0), "%d:4" % RID_LI1: ("%d:4" % RID_LI, 0)}}

    def sud(l):
        swap = {"%d:5" % RID_LI1: "%d:0" % rid_of["CCK"], "%d:6" % RID_LI1: "%d:1" % RID_LI, "%d:7" % RID_LI1: "%d:1" % RID_LI,
                "%d:8" % RID_LI1: "%d:1" % RID_LI}
        return K.sud_swap(l, RID_LI1, swap, {"%d:0" % rid_of["CCK"]: RID_LI})
    kit.write_world(reg, flags_, folds, fsub, extra, drop=[r"^uefa (168|169|119) "], sud=sud, qual=qual)
    log("colombia: %d cup(s), the Liga BetPlay's promedio %d rows, Select Team folders %d" % (len(cs), len(rows_) // 5, len(folds)))
