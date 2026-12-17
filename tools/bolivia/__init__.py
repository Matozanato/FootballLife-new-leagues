"""Bolivia's own rules (Mod Studio, FL 2027): what a recipe with "country_rules": [..., "bolivia"] gets after the build has written the world's
tables and its world file -- leaguebuilder.build() calls apply(pl, root, base, log); runs after Uruguay's, Paraguay's and Venezuela's, so every
list it shares with them is MERGED.  Formats, sources and decisions: D:\\FL26Lab\\GUIA-BOLIVIA-FL27.md (Reglamento de la Division Profesional
2026, art. 11-26; the Estatuto's art. 83-87; the Copa Simon Bolivar 2026).

  Division Profesional  16 clubs, 30 rounds; the 16th goes down, the 15th plays the Copa Simon Bolivar's runner-up in two legs (BREL)
  Copa Bolivia          the 16 in 4 groups of 4 by pots of the last table (gdraw 5, two legs), quarter-finals, semi-finals and final in two legs (BCG/BCK)
                        [adaptacao: the 2 "clasicos" of the real groups are not played; the tie-break by wins is the engine's points, goal difference]
  Copa Simon Bolivar    9 associations x 8 (the Primera A's 6 first and the Provincial's 2 of last year: the real lists of 2026 the first year):
                        2 groups of 4 each (SBP, two legs), the departmental quadrangular of their 2 first and 2nd (SBQ), 24 in 6 groups (SBG: the
                        6 big associations' 3rd go on), the 16 in a knockout of two legs (SBK); the champion goes up, the runner-up plays BREL
  Departmentals         the 9 associations' Primera A (16/12/10), Primera B (8) and Provincial (4, Pando 2): leagues; the 6 of the Primera A and 2 of the
                        Provincial are the next year's Copa Simon Bolivar; the Primera A's last 2 (1 in a small association) go down, the Primera B's 2 (1) up
  New Year              a club's home is its department's Provincial (fl26join's dist -> Primera B, Primera A map): the relegated of the Profesional
                        falls into its department's Primera A [adaptacao: the rule announced for 2027 sends it to the Copa Simon Bolivar first]"""
import json, os, re
import leaguebuilder as B
import mkleague as M
import andeskit as K
from andeskit import T, Wn, Ls, Rk, Tg, Md, Sq, LY, Fx, Fb, Gd, rr_ties

CODE = "FL_BOL_"
PRO = "División Profesional"
GD_CB = 5                              # the Copa Bolivia's draw (Uruguay 0-3, Venezuela 4)
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = json.load(open(os.path.join(HERE, "data", "bol_mundo.json"), encoding="utf-8"))
ORDER = DATA["order"]
SB_DAYS = lambda start, n: start                 # (kept for readability: the rounds below are listed by hand)
WED = lambda ds: [(1, 0, d, None) for d in ds]


def A(d): return "Primera A %s" % d
def Bl(d): return "Primera B %s" % d
def Pv(d): return "Provincial %s" % d


def sb_prelim(by, la_first, la_last, code, label):
    """the Copa Simon Bolivar's preliminary groups of associations ORDER[la_first:la_last]: seats 0-5 the Primera A's 1st-6th of last year (else the real
    2026 club), 6-7 the Provincial's 1st and 2nd; group 1 = seats 0, 3, 4, 7, group 2 = 1, 2, 5, 6 (a snake [adaptacao: no draw])"""
    ties, tgs, groups, base = [], [], [], 0
    for la, d in enumerate(ORDER[la_first:la_last]):
        info = DATA["deps"][d]
        a_t, p_t = by[A(d)].get("teams") or [], by[Pv(d)].get("teams") or []
        gone = set(info["gone"])
        seats = []
        for k in range(8):
            if k < 6:
                lyk = LY(A(d), k + 1)
                fx = a_t[k] if k < len(a_t) and info["real_a"][k] not in gone else None
            else:
                lyk = LY(Pv(d), k - 5)
                fx = p_t[k - 6] if k - 6 < len(p_t) else None
            # 01/12/2026: a seat left empty (a Provincial of 2 clubs, a club gone up or down: 3 a year missing in 2026-2027) takes the
            # next of the association's Primera A of last year (LY passes the clubs already in the round down the table)
            groups.append([lyk] + ([Fx(fx)] if fx else []) + [LY(A(d), 7), LY(A(d), 1)])
            seats.append(Fb(len(groups) - 1))
        for gi, order in enumerate(((0, 3, 4, 7), (1, 2, 5, 6))):
            t_, ix = rr_ties([seats[i] for i in order], base)
            ties += t_
            base += len(t_)
            tgs.append(dict(mode=0, keyfor=["SBQ"], ties=ix, item="Copa Simón Bolívar - Preliminar %d" % (gi + 1), host=A(d), noitem=True))
    # lab 27/11/2026: the 3 preliminaries are one item of the Copa Simon Bolivar, "Preliminar", 9 pages (an association's 2 groups each).
    # They stay 3 cups on purpose: one would need 216 ties and 72 fallback groups (TC_MAXT 160, TC_MAXG 24, limits of every
    # country's cups; a Wn index is 8 bits) -- the player sees one phase anyway (gstage item, the cups hidden from the list).
    gs = dict(owner="SBK", item="Preliminar", pages=[[(c_, 2 * i), (c_, 2 * i + 1)] for c_ in ("SBP1", "SBP2", "SBP3") for i in range(3)]) \
        if code == "SBP1" else None
    return dict(code=code, name="Copa Simón Bolívar - %s" % label, own=True, under="SBK", item="Preliminar (%s)" % label, host=PRO, et=False,
                noitem=True, gstage=gs,
                pens=False, tier=3, fill="04-29", rounds=WED(["05-06", "05-13", "05-20", "05-27", "06-03", "06-10"]),
                names=["Rodada %d" % i for i in range(1, 7)], ties=ties, rtie=[], groups=groups, tgroups=tgs)


def cups(by):
    out = []
    # ---- the Copa Simon Bolivar
    SBP = [("SBP1", 0, 3, "Santa Cruz, Cochabamba, La Paz"), ("SBP2", 3, 6, "Tarija, Chuquisaca, Oruro"), ("SBP3", 6, 9, "Beni, Pando, Potosí")]
    for code, a, b, label in SBP:
        out.append(sb_prelim(by, a, b, code, label))
    ties, tgs, base = [], [], 0
    for i, d in enumerate(ORDER):
        code, la = SBP[i // 3][0], i % 3
        seats = [Tg((code, 2 * la), 1), Tg((code, 2 * la + 1), 1), Tg((code, 2 * la), 2), Tg((code, 2 * la + 1), 2)]
        t_, ix = rr_ties(seats, base)
        ties += t_
        base += len(t_)
        tgs.append(dict(mode=0, keyfor=["SBG"], ties=ix, item="Copa Simón Bolívar - Cuadrangular", host=A(d), noitem=True))
    out.append(dict(code="SBQ", name="Copa Simón Bolívar - Cuadrangulares", own=True, under="SBK", item="Cuadrangulares departamentais", host=PRO,
                    noitem=True, gstage=dict(owner="SBK", item="Cuadrangulares", pages=[[a] for a in range(9)]),
                    et=False, pens=False, tier=3, fill="06-12", rounds=WED(["06-17", "06-24", "07-01", "07-08", "07-15", "07-22"]),
                    names=["Rodada %d" % i for i in range(1, 7)], ties=ties, rtie=[], tgroups=tgs))
    # the 24: the 6 big associations' 1st, 2nd and 3rd, the 3 small ones' 1st and 2nd; pots rotated so no group has two of one association
    F = [Tg(("SBQ", a), 1) for a in range(9)]
    S = [Tg(("SBQ", a), 2) for a in range(9)]
    Th = [Tg(("SBQ", a), 3) for a in range(6)]
    P4 = [F[6], F[7], F[8], S[6], S[7], S[8]]
    ties, tgs, base = [], [], 0
    for g in range(6):
        t_, ix = rr_ties([F[g], S[(g + 2) % 6], Th[(g + 4) % 6], P4[g]], base)
        ties += t_
        base += len(t_)
        tgs.append(dict(mode=0, keyfor=["SBK"], ties=ix, item="Copa Simón Bolívar - Grupo %s" % "ABCDEF"[g], host=PRO, noitem=True))
    out.append(dict(code="SBG", name="Copa Simón Bolívar - Grupos", own=True, under="SBK", item="Fase de grupos", host=PRO, et=False, pens=False,
                    noitem=True, gstage=dict(owner="SBK", item="Fase de grupos", pages=[[g] for g in range(6)]),
                    tier=3, fill="07-29", rounds=WED(["08-05", "08-12", "08-19", "08-26", "09-02", "09-09"]),
                    names=["Rodada %d" % i for i in range(1, 7)], ties=ties, rtie=[], tgroups=tgs))
    # the 16: 6 winners and the 2 best 2nds against the 4 other 2nds and the 4 best 3rds, two legs; then quarter-finals, semi-finals, final
    Sd_ = [Tg(("SBG", g), 1) for g in range(6)] + [Rk(1, 1), Rk(1, 2)]
    Op = [Rk(1, 3), Rk(1, 4), Rk(1, 5), Rk(1, 6), Rk(0, 1), Rk(0, 2), Rk(0, 3), Rk(0, 4)]
    kt = [(0, Sd_[i], Op[7 - i]) for i in range(8)]
    kt += [(1, Wn(0), Wn(7)), (1, Wn(3), Wn(4)), (1, Wn(1), Wn(6)), (1, Wn(2), Wn(5))]
    kt += [(2, Wn(8), Wn(9)), (2, Wn(10), Wn(11)), (3, Wn(12), Wn(13))]
    out.append(dict(code="SBK", name="Copa Simón Bolívar", own=True, item="Eliminatórias", host=PRO, et=False, pens=True, tier=3, fill="09-16", flags=16,
                    rounds=[(2, 0, "09-23", "09-30"), (2, 0, "10-14", "10-21"), (2, 0, "11-04", "11-11"), (2, 0, "11-18", "11-25")],
                    names=["Oitavas de final", "Quartas de final", "Semifinais", "Final"], ties=kt, rtie=[(14, 1, 0)],
                    groups=[[Tg(("SBG", g), 3) for g in range(6)], [Tg(("SBG", g), 2) for g in range(6)]]))
    # the promotion (art. 18): the 15th of the Profesional v the Copa Simon Bolivar's runner-up, two legs, the Profesional's club at home in the 2nd
    out.append(dict(code="BREL", name="Rebaixamento indireto", host=PRO, et=False, pens=True, tier=1, fill="11-30",
                    rounds=[(2, 0, "12-05", "12-12")], names=["Promoção"], ties=[(0, T(PRO, 15), Ls(14, "SBK"))], rtie=[(0, 1, 0)]))
    # ---- the Copa Bolivia (art. 16, 21, 22): the 16 of the Profesional in 4 groups of 4 by pots of last year's table (gdraw 5), two legs; then
    # quarter-finals (1A v 2D, 1C v 2B, 1B v 2C, 1D v 2A: the 1st at home in the 2nd leg), semi-finals, final in two legs
    ties, tgs, base = [], [], 0
    for g in range(4):
        t_, ix = rr_ties([Gd(GD_CB, g * 4 + s) for s in range(4)], base)
        ties += t_
        base += len(t_)
        tgs.append(dict(mode=0, keyfor=["BCK"], ties=ix, item="Copa Bolivia - Grupo %s" % "ABCD"[g], host=PRO, noitem=True))
    # lab 27/11/2026: the groups are the Copa Bolivia's own "Fase de grupos" (the game's group screen, A-D with L1/R1), not 4 items
    # of the Division Profesional (its popup went over the 16 the menu holds: the crash of 26/11/2026)
    out.append(dict(code="BCG", name="Copa Bolivia - Grupos", own=True, under="BCK", item="Fase de grupos", host=PRO, et=False, pens=False, tier=1,
                    noitem=True, gstage=dict(owner="BCK", item="Fase de grupos", pages=[[0], [1], [2], [3]]),
                    fill="08-12", rounds=WED(["08-19", "08-26", "09-02", "09-09", "09-16", "09-23"]),
                    names=["Rodada %d" % i for i in range(1, 7)], ties=ties, rtie=[], tgroups=tgs))
    kt = [(0, Tg(("BCG", 0), 1), Tg(("BCG", 3), 2)), (0, Tg(("BCG", 2), 1), Tg(("BCG", 1), 2)), (0, Tg(("BCG", 1), 1), Tg(("BCG", 2), 2)),
          (0, Tg(("BCG", 3), 1), Tg(("BCG", 0), 2)), (1, Wn(0), Wn(1)), (1, Wn(2), Wn(3)), (2, Wn(4), Wn(5))]
    out.append(dict(code="BCK", name="Copa Bolivia", own=True, item="Eliminatórias", host=PRO, et=False, pens=True, tier=1, fill="09-30", flags=16,
                    rounds=[(2, 0, "10-07", "10-14"), (2, 0, "10-28", "11-04"), (2, 0, "11-18", "11-25")],
                    names=["Quartas de final", "Semifinais", "Final"], ties=kt, rtie=[]))
    return out


def apply(pl, root, base, log=print):
    """the rules on a world just built: its tables (root/common/etc/pesdb) and its world file (root/fl26world.txt)"""
    kit = K.Kit(pl, root, base, log, CODE)
    by = kit.by
    for n in [PRO] + [f(d) for d in ORDER for f in (A, Bl, Pv)]:
        if n not in by:
            raise B.BuildError("bolivia: the recipe has no %r" % n)
    cs = cups(by)
    kit.add_cups(cs)
    rid_of = kit.rid_of
    # 30/11/2026: the departmentals' entry is made BEFORE the tables are written -- made after (as it was), its competition was never
    # written, its regulation id stayed free and Colombia's LI1 - Fase final took it: the 9 departmental leagues hid behind it
    mrid = kit.menu("DEP", "Ligas Departamentales de Bolivia", PRO, high=True)
    kit.write_tables()
    kit.cup_lines()
    L = kit.lines
    pr = by[PRO]["rid"]

    # ---- the Copa Bolivia's draw: 4 pots of 4 by last year's table (the squads' strength the first year); the "clasicos" are not kept apart
    field = [(LY(PRO, n), Sq(PRO, n)) for n in range(1, 17)]
    kit.draw_lines([dict(id=GD_CB, seed=71, ng=4, sz=4, fields=field)])

    # ---- the departmentals in the country's list (one entry "Ligas Departamentales", as the OFI): a department is its Primera A, the Primera B
    # and the Provincial zones of its popup
    L.append("sline fl26_swiss_lvmenu %d %d %s" % (mrid, len(ORDER), " ".join(str(by[A(d)]["rid"]) for d in ORDER)))
    for d in ORDER:
        a = by[A(d)]["rid"]
        L.append("lpname %d Primera A" % a)
        for lg, nm in ((Bl(d), "Primera B"), (Pv(d), "Provincial")):
            L.append("lphase %d %d 3" % (a, by[lg]["rid"]))
            L.append("lpname %d %s" % (by[lg]["rid"], nm))

    # ---- Select Team folders (ids from 301)
    folds, fsub, folder = kit.folders(301)
    folder("División Profesional", [PRO])
    for d in ORDER:
        folder(d, [A(d), Bl(d), Pv(d)])

    # ---- the New Year: tiers (Profesional fixed at 16; the departmentals follow their lists), a club's home = its department's Provincial
    groups_, flags_, homes_, maps_ = [], [], [], []
    up = DATA["up"]
    tier_of = {PRO: (1, 16, 0, 1)}
    for d in ORDER:
        tier_of[A(d)] = (2, 0, 0, up[d])
        tier_of[Bl(d)] = (3, 0, up[d], 0)
        tier_of[Pv(d)] = (4, 0, 0, 0)
    for n, (t, size, u, dn) in tier_of.items():
        groups_ += [by[n]["rid"], t, size, u, dn, by[n]["slot"]]
        flags_ += [by[n]["rid"], 16]
    for d in ORDER:
        for lg in (A(d), Bl(d), Pv(d)):
            for t in by[lg].get("teams") or []:
                homes_ += [t, by[Pv(d)]["rid"]]
        maps_ += [by[Pv(d)]["rid"], by[Bl(d)]["rid"], by[A(d)]["rid"]]
    pro_dep = DATA["pro_dep"]
    for nm, t in zip(by[PRO].get("club_names") or [], by[PRO].get("teams") or []):
        key = re.sub(r" \(BOL\)$", "", nm)
        d = pro_dep.get(key)
        if d:
            homes_ += [t, by[Pv(d)]["rid"]]
    ties_ = []
    for c in cs:
        for tie, win, lose, *par in c["rtie"]:
            ties_ += [c["rid"], tie, win, lose | (par[0] << 6 if par else 0)]
    reg = kit.regional_line(groups_, homes_, maps_, ties_, [])

    # ---- the places: Libertadores BOL 1, 2 the table's 1st and 2nd; BOL 3 the Copa's champion (else the best without a place), BOL 4 the next;
    # Sudamericana BOL 1 the Copa's runner-up (else the best without a place), then the next three of the table (art. 17)
    # modern CONMEBOL (27/11/2026): BOL 1-2 the groups; BOL 3 the Copa's champion in the phase 2, BOL 4 the table's next in the phase 1
    L += ["uefa %d 1 3 0" % pr, "uefa %d 2 3 0" % pr]
    qual = {"f2": {"%d:3" % pr: ("%d:0" % rid_of["BCK"], pr)}, "f1": {"%d:4" % pr: ("%d:1" % pr, 0)}}

    def sud(l):
        swap = {"%d:5" % pr: "%d:250" % rid_of["BCK"], "%d:6" % pr: "%d:1" % pr, "%d:7" % pr: "%d:1" % pr, "%d:8" % pr: "%d:1" % pr}
        return K.sud_swap(l, pr, swap, {"%d:250" % rid_of["BCK"]: pr})
    kit.write_world(reg, flags_, folds, fsub, [], drop=[r"^uefa %d \d+ [34] 0$" % pr], sud=sud, qual=qual)
    log("bolivia: %d cup(s), %d department(s), Select Team folders %d" % (len(cs), len(ORDER), len(folds)))
