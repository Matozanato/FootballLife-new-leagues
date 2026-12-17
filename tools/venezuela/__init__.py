"""Venezuela's own rules (Mod Studio, FL 2027): what a recipe with "country_rules": [..., "venezuela"] gets after the build has written the
world's tables and its world file -- leaguebuilder.build() calls apply(pl, root, base, log).  It runs AFTER Uruguay's and Paraguay's, so every
list it shares with them is MERGED, never replaced.  Formats, sources and decisions: D:\\FL26Lab\\GUIA-VENEZUELA-FL27.md (Normas Reguladoras
2026 of the Liga FUTVE, art. 104-108; the Segunda's format of 26/11/2026; the Tercera's of 2024).

  Liga FUTVE   14 clubs, 26 rounds: the Apertura (rounds 0-12) and the Clausura (13-25) as halves (lhalf 5, 6), the Tabla Acumulada the league's
               own table; each half's quadrangulares (the 8 best in 2 groups of 4, two legs: tgroups of the cups VAPQ / VCLQ) and its single final
               (VAPF / VCLF, extra time and penalties); the Gran Final Absoluta (VGF: the two champions, two legs, the better placed of the
               Acumulada at home in the 2nd, penalties, no away goals; the same club twice is the champion with no match)
  Liga FUTVE 2 two groups (Occidental 9, Oriental 8), four meetings; the 4 first of each go to the quarter-finals in two legs (VSEGF); its
               champion goes up (a "B" side may not: the reserve rule of the mover); the worst of one group goes down, in the other the worst
               plays the Tercera's runner-up in two legs (VTPOE / VTPOO, the years alternate: [adaptacao] the engine ranks by place, not by
               points a game across groups of 9 and 8)
  Tercera      the 18 clubs of the 2024's national phase in 8 interregional chaves (leagues); the 8 winners play quarter-finals, semi-finals
               and a final in two legs (VTERF); the champion goes up. [adaptacao] the 22 state leagues are not played: their 18 champions are the field
  Copa Venezuela  the 14 of the Segunda that are not "B" and the 6 of the Primera outside the Apertura's quadrangulares: 5 groups of 4 by pots
               (gdraw 4, two legs); the 5 winners and the 3 best 2nds join the 8 of the Apertura's quadrangulares in a round of 16, single match
  Supercopa    the champion of the Primera v the Copa's champion of the year before, from 2027, the same club: no match
  Places       Libertadores VEN 1 the absolute champion, VEN 2 the Acumulada's 1st (its place passes over a club that has one), VEN 3 the absolute
               runner-up, VEN 4 the next of the Acumulada; Sudamericana: the Apertura's and the Clausura's runners-up, then the Acumulada"""
import collections, os, re
import leaguebuilder as B
import mkleague as M
from argentina import wd
import andeskit as K
from andeskit import T, Wn, Ls, Rk, Tg, H, Md, Cw, Fx, rr_ties

CODE = "FL_VEN_"
P, CO, OR = "Liga FUTVE", "Liga FUTVE 2 Occidental", "Liga FUTVE 2 Oriental"
TI = ["Tercera Interregional %d" % i for i in range(1, 9)]
HAP, HCL = 5, 6                       # the halves' ids (Uruguay 1-2, Paraguay 3-4)
GD_CV = 4                             # the Copa Venezuela's draw (Uruguay 0-3)
RIDS = {}
YEARS = range(2026, 2034)
SAT = ["05-02", "05-09", "05-16", "05-23", "05-30", "06-06"]
SAT2 = ["10-10", "10-17", "10-24", "10-31", "11-07", "11-14"]


def quad_cup(code, name, half, finalcode, dates, fill):
    A = [H(half, p) for p in (1, 4, 5, 8)]            # the 1st heads A, the 2nd B; the 3rd-4th, 5th-6th, 7th-8th split [adaptacao: the draw by pairs]
    Bx = [H(half, p) for p in (2, 3, 6, 7)]
    t1, i1 = rr_ties(A, 0)
    t2, i2 = rr_ties(Bx, len(t1))
    # lab 27/11/2026: the 2 groups are one item of the Liga FUTVE ("Cuadrangulares Apertura", A and B with L1/R1), not 2 items; the cup
    # is not listed on its own (PROPOSTA-POPUP-HIERARQUIA-FL27.md, rule 4: a phase of the league stays in the league)
    return dict(code=code, name=name, host=P, et=False, pens=False, tier=1, fill=fill, quiet=True,
                gstage=dict(owner=P, item=name, pages=[[0], [1]]),
                rounds=[(1, 0, d, None) for d in dates], names=["Rodada %d" % i for i in range(1, 7)], ties=t1 + t2, rtie=[],
                tgroups=[dict(mode=0, keyfor=[finalcode], ties=i1, item="Cuadrangular %s - Grupo A" % name.split()[-1], host=P, noitem=True),
                         dict(mode=0, keyfor=[finalcode], ties=i2, item="Cuadrangular %s - Grupo B" % name.split()[-1], host=P, noitem=True)])


def cups(by, skip_b):
    out = []
    out.append(quad_cup("VAPQ", "Cuadrangulares Apertura", HAP, "VAPF", SAT, "04-29"))
    out.append(dict(code="VAPF", name="Final do Apertura", host=P, et=True, pens=True, tier=1, fill="06-08",
                    rounds=[(1, 0, "06-13", None)], names=["Final"], ties=[(0, Tg(("VAPQ", 0), 1), Tg(("VAPQ", 1), 1))], rtie=[]))
    out.append(quad_cup("VCLQ", "Cuadrangulares Clausura", HCL, "VCLF", SAT2, "10-06"))
    out.append(dict(code="VCLF", name="Final do Clausura", host=P, et=True, pens=True, tier=1, fill="11-16",
                    rounds=[(1, 0, "11-21", None)], names=["Final"], ties=[(0, Tg(("VCLQ", 0), 1), Tg(("VCLQ", 1), 1))], rtie=[]))
    # the Gran Final Absoluta (art. 105/106): two legs, the better placed of the Acumulada at the 2nd (HOME2), penalties and no away goals;
    # the two titles of one club: it is the champion with no match (mode 9 + TC_F_SAMEWIN)
    out.append(dict(code="VGF", name="Gran Final Absoluta", host=P, et=False, pens=True, tier=1, fill="11-24", flags=16 | 64,
                    rounds=[(2, 0, "11-28", "12-05")], names=["Final"], ties=[(0, Md(9, 1, 0), Md(9, 1, 1))],
                    groups=[[T(P, 1)], [Wn(0, "VAPF"), Wn(0, "VCLF")]], rtie=[]))
    # Liga FUTVE 2: the quarter-finals, semi-finals and final in two legs (the better placed at home in the 2nd), the champion up
    out.append(dict(code="VSEGF", name="Fase final", host=CO, et=False, pens=True, tier=2, fill="09-29", flags=16,
                    rounds=[(2, 0, "10-03", "10-10"), (2, 0, "10-17", "10-24"), (2, 0, "10-31", "11-07")],
                    names=["Quartas de final", "Semifinais", "Final"],
                    ties=[(0, T(CO, 1), T(OR, 4)), (0, T(OR, 1), T(CO, 4)), (0, T(CO, 2), T(OR, 3)), (0, T(OR, 2), T(CO, 3)),
                          (1, Wn(0), Wn(3)), (1, Wn(1), Wn(2)), (2, Wn(4), Wn(5))], rtie=[(6, 1, 0)]))
    # Tercera: the 8 chaves' winners
    out.append(dict(code="VTERF", name="Fase final", host=TI[0], et=False, pens=True, tier=3, fill="10-20", flags=16,
                    rounds=[(2, 0, "10-24", "10-31"), (2, 0, "11-07", "11-14"), (2, 0, "11-21", "11-28")],
                    names=["Quartas de final", "Semifinais", "Final"],
                    ties=[(0, T(TI[0], 1), T(TI[1], 1)), (0, T(TI[2], 1), T(TI[3], 1)), (0, T(TI[4], 1), T(TI[5], 1)), (0, T(TI[6], 1), T(TI[7], 1)),
                          (1, Wn(0), Wn(1)), (1, Wn(2), Wn(3)), (2, Wn(4), Wn(5))], rtie=[(6, 2, 0)]))
    # the Tercera's runner-up v the 2nd worst of the Segunda (the Segunda's club first named: it is at home in the 2nd leg); the engine ranks
    # by place, so the groups take turns: even years the Occidental's last goes down and the Oriental's plays, odd years the other way
    out.append(dict(code="VTPOE", name="Playoff de acesso", host=CO, et=False, pens=True, tier=2, fill="11-30", parity=1,
                    rounds=[(2, 0, "12-05", "12-12")], names=["Playoff"], ties=[(0, T(OR, 8), Ls(6, "VTERF"))], rtie=[(0, 2, 3, 1)]))
    out.append(dict(code="VTPOO", name="Playoff de acesso", host=CO, et=False, pens=True, tier=2, fill="11-30", parity=2,
                    rounds=[(2, 0, "12-05", "12-12")], names=["Playoff"], ties=[(0, T(CO, 9), Ls(6, "VTERF"))], rtie=[(0, 2, 3, 2)]))
    # Copa Venezuela: 5 groups of 4 drawn by pots (gdraw 4), two legs; then the round of 16 in a single match
    gs = [[("gd", GD_CV, g * 4 + s) for s in range(4)] for g in range(5)]
    ties, tgs, base = [], [], 0
    for g in range(5):
        t_, ix = rr_ties([("gd", GD_CV, g * 4 + s) for s in range(4)], base)
        ties += t_
        base += len(t_)
        tgs.append(dict(mode=0, keyfor=["VCVK"], ties=ix, item="Copa Venezuela - Grupo %s" % "ABCDE"[g], host=P, noitem=True))
    # lab 27/11/2026: the groups are the Copa Venezuela's own "Fase de grupos" (A-E with L1/R1), not 5 items of the Liga FUTVE
    out.append(dict(code="VCVG", name="Copa Venezuela - Grupos", own=True, under="VCVK", item="Fase de grupos", host=P, et=False, pens=False, tier=1,
                    noitem=True, gstage=dict(owner="VCVK", item="Fase de grupos", pages=[[g] for g in range(5)]),
                    fill="06-20", rounds=[(1, 0, d, None) for d in ("06-24", "07-01", "07-08", "07-15", "07-22", "07-29")],
                    names=["Rodada %d" % i for i in range(1, 7)], ties=ties, rtie=[], tgroups=tgs))
    W = [Rk(1, n) for n in range(1, 6)] + [Rk(0, n) for n in range(1, 4)]            # the 8 that come from the groups: winners then the best 2nds
    seed = [H(HAP, p) for p in range(1, 9)]                                          # the 8 of the Apertura's quadrangulares
    kt = [(0, seed[i], W[7 - i]) for i in range(8)]
    kt += [(1, Wn(0), Wn(7)), (1, Wn(3), Wn(4)), (1, Wn(1), Wn(6)), (1, Wn(2), Wn(5))]
    kt += [(2, Wn(8), Wn(9)), (2, Wn(10), Wn(11)), (3, Wn(12), Wn(13))]
    out.append(dict(code="VCVK", name="Copa Venezuela", own=True, item="Eliminatórias", host=P, et=True, pens=True, tier=1, fill="08-19",
                    rounds=[(1, 0, "08-26", None), (1, 0, "09-30", None), (1, 0, "11-04", None), (1, 0, "12-16", None)],
                    names=["Oitavas de final", "Quartas de final", "Semifinais", "Final"], ties=kt, rtie=[],
                    groups=[[Tg(("VCVG", g), 2) for g in range(5)], [Tg(("VCVG", g), 1) for g in range(5)]]))
    # the Supercopa (art. 101): the champion of the Primera v the Copa's champion of the year before, a single match; one club: no match
    out.append(dict(code="VSUP", name="Supercopa Venezuela", own=True, item="Final", host=P, et=True, pens=True, tier=1, fill="01-02", flags=64,   # 01/12/2026: drawn on 02/01 as the Argentine cups (the user), the final stays on 22/03
                    rounds=[(1, 0, "03-22", None)], names=["Final"], ties=[(0, Md(9, 0, 0), Md(9, 0, 1))],
                    groups=[[Cw("VGF", 2), Cw("VCVK", 2)]], rtie=[]))
    return out


def apply(pl, root, base, log=print):
    """the rules on a world just built: its tables (root/common/etc/pesdb) and its world file (root/fl26world.txt)"""
    kit = K.Kit(pl, root, base, log, CODE)
    by = kit.by
    for n in [P, CO, OR] + TI:
        if n not in by:
            raise B.BuildError("venezuela: the recipe has no %r" % n)

    def team(lg, nm):
        for n_, t in zip(by[lg].get("club_names") or [], by[lg].get("teams") or []):
            if n_ == nm:
                return t
        return None
    b_teams = [("Zamora B", CO, "Zamora", P), ("Academia Puerto Cabello B", CO, "Academia Puerto Cabello", P), ("Monagas B", OR, "Monagas", P)]
    skip_b = [team(lg, n) for n, lg, _, _ in b_teams]
    parents = [team(plg, pn) for _, _, pn, plg in b_teams]
    if None in skip_b + parents:
        raise B.BuildError("venezuela: a reserve side or its parent is not in the recipe: %s %s" % (skip_b, parents))
    cs = cups(by, skip_b)
    kit.add_cups(cs)
    rid_of, enc = kit.rid_of, kit.enc

    # the Libertadores / Sudamericana: Tabla Acumulada's places and the cups' (positions 250: the runner-up of a cup's final)
    pr = by[P]["rid"]
    kit.write_tables()
    kit.cup_lines()
    L = kit.lines
    # the draw of the Copa Venezuela: 5 pots of 4 -- the pot 0 the 5 best of the 6 of the Primera outside the quadrangulares, ... [adaptacao: by
    # pots, not by geography]; the Segunda's 14 that are not "B" by their order (the B's pass over)
    seg = [T(CO, i) if k == 0 else T(OR, i) for i in range(1, 8) for k in (0, 1)]
    field = [H(HAP, p) for p in range(9, 14)] + [H(HAP, 14)] + seg[0:4] + seg[4:9] + seg[9:14]
    assert len(field) == 20, len(field)
    kit.draw_lines([dict(id=GD_CV, seed=57, ng=5, sz=4, fields=[(x, None) for x in field])])
    L.append("sline fl26_swiss_skip %d %d %s" % (rid_of["VCVG"], len(skip_b), " ".join(str(enc(("fx", t))) for t in skip_b)))

    # ---- halves of the Primera: Apertura rounds 0-12, Clausura 13-25
    L.append("sline fl26_swiss_lhalf %d %d 0 12 0 0 0" % (HAP, pr))
    L.append("sline fl26_swiss_lhalf %d %d 13 25 0 0 0" % (HCL, pr))
    for h, nm in ((HAP, "Apertura"), (HCL, "Clausura")):
        L.append("lphase %d %d 4" % (pr, h))
        L.append("lpname %d %s" % (0xBF00 + h, nm))
    L.append("lpname %d Tabla Acumulada" % pr)

    # ---- Liga FUTVE 2 (two groups) and the Tercera's chaves: zones of one popup
    L.append("lpname %d Occidental" % by[CO]["rid"])
    L.append("lphase %d %d 3" % (by[CO]["rid"], by[OR]["rid"]))
    L.append("lpname %d Oriental" % by[OR]["rid"])
    L.append("lpname %d Chave 1" % by[TI[0]]["rid"])
    for k in range(1, 8):
        L.append("lphase %d %d 3" % (by[TI[0]]["rid"], by[TI[k]]["rid"]))
        L.append("lpname %d Chave %d" % (by[TI[k]]["rid"], k + 1))

    # ---- Select Team folders (ids from 201)
    folds, fsub, folder = kit.folders(201)
    folder("Liga FUTVE", [P])
    folder("Liga FUTVE 2", [CO, OR])
    folder("Tercera", TI)

    # ---- the New Year (fl26join's regional mover)
    groups_, flags_ = [], []
    tier_of = {P: (1, 14, 0, 1), CO: (2, 9, 0, 0), OR: (2, 8, 0, 0)}
    for n in TI:
        tier_of[n] = (3, 0, 0, 0)
    for n, (t, size, up, down) in tier_of.items():
        groups_ += [by[n]["rid"], t, size, up, down, by[n]["slot"]]
        flags_ += [by[n]["rid"], 16]
    ties_ = []
    for c in cs:
        for tie, win, lose, *par in c["rtie"]:
            ties_ += [c["rid"], tie, win, lose | (par[0] << 6 if par else 0)]
    resv = [x for p_ in zip(skip_b, parents) for x in p_]
    reg = kit.regional_line(groups_, [], [], ties_, resv)
    extra = ["jline fl26_join_rrtop 0"]       # a reserve may play one tier below its first team (the Segunda under the Primera)
    rl = []
    for yr in YEARS:                          # the direct relegation of the Segunda: the Occidental's last in even years, the Oriental's in odd
        rl += [by[CO if yr % 2 == 0 else OR]["rid"], 1, 3, yr, yr]
    extra.append("jline fl26_join_rlast " + " ".join(str(x) for x in rl))

    # ---- the places: Libertadores VEN 1 the absolute champion (VGF, the same club twice included), VEN 2 the Acumulada's first without a
    # place, VEN 3 the absolute runner-up (or, with no final, the Acumulada's best but the champion), VEN 4 the next of the Acumulada
    # modern CONMEBOL (27/11/2026): VEN 1-2 the groups; VEN 3 the absolute runner-up in the Libertadores' phase 2, VEN 4 the Acumulada's next in phase 1
    L += ["uefa %d 0 3 %d" % (rid_of["VGF"], pr), "uefa %d 1 3 0" % pr]
    qual = {"f2": {"%d:3" % pr: ("%d:250" % rid_of["VGF"], pr)}, "f1": {"%d:4" % pr: ("%d:1" % pr, 0)}}

    def sud(l):
        # the 4 Sudamericana places (tokens <Primera rid>:5..8): the Apertura's and the Clausura's runners-up (cups' position 250), the
        # Acumulada's two best without a place; a place the cup does not give goes to the Acumulada
        swap = {"%d:5" % pr: "%d:250" % rid_of["VAPF"], "%d:6" % pr: "%d:250" % rid_of["VCLF"], "%d:7" % pr: "%d:1" % pr, "%d:8" % pr: "%d:1" % pr}
        return K.sud_swap(l, pr, swap, {"%d:250" % rid_of["VAPF"]: pr, "%d:250" % rid_of["VCLF"]: pr})
    kit.write_world(reg, flags_, folds, fsub, extra, drop=[r"^uefa %d \d+ [34] 0$" % pr], sud=sud, qual=qual)
    log("venezuela: %d cup(s), %d reserve side(s), Select Team folders %d" % (len(cs), len(skip_b), len(folds)))
