"""Ecuador's own rules (Mod Studio, FL 2027): what a recipe with "country_rules": [..., "equador"] gets after the build has written the world's
tables and its world file -- leaguebuilder.build() calls apply(pl, root, base, log).  It runs AFTER the countries before it, so every list it
shares with them is MERGED, never replaced.  Formats, sources and decisions: D:\\FL26Lab\\GUIA-EQUADOR-FL27.md (LigaPro's reform of 29/09/2026 for 2027,
the 2026 format for the first season; the FEF's Ascenso Nacional 2026; E1-E6 of 27/11/2026).

  Serie A 2026  30 rounds, then (mid-year leagues, fl26swiss mphase, the points of the 30 rounds kept: lcarry) the 1st-6th in a hexagonal of the
                title, the 7th-10th in a quadrangular for one Sudamericana place, the 11th-16th in a hexagonal of the descent (2 down)
  Serie A 2027  30 rounds in two stages, the Copa de la Liga between (ECL: 16 clubs in 4 groups, the 8 in a single-match knockout, a Sudamericana
                place), then the playoffs (EPO): 5th-12th a single match, the 8 in the quarter-finals, semi-finals and final in two legs, a level
                tie to the better placed; the 13th-16th in a quadrangular of the descent (2 down)
  Serie B       22 rounds, hexagonal of access and of permanence with the points kept (2 up -- a reserve not -- and 2 down)
  Provincials   22 leagues, the Segunda Categoria; the first `quota` of each (22 / 16 / 8 / 4 clubs: 4 / 3 / 2 / 1) go to the Ascenso Nacional
  Ascenso       48 clubs: 8 hexagonals, 4 quadrangulares of the groups' two first, the final quadrangular of their leaders (2 up)
  Copa Ecuador  the provincial champions and the Serie B in single matches (the lower side at home), the 16 of the Serie A as visitors, the round of 16,
                quarter-finals and semi-finals in two legs, a final in one match; its champion Libertadores 4
  Supercopa     the Serie A's champion (the playoffs', before them the 2026 Hexagonal do Titulo's first) v the Copa's; 2026 the real sides; the same club twice: no match"""
import collections, json, os, re
import leaguebuilder as B
import mkleague as M
from argentina import wd
import andeskit as K
from andeskit import T, Wn, Ls, Rk, Tg, H, Md, Cw, rr_ties, RR1, Fb, LY

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = "FL_ECU_"
EA, EB = "LigaPro Serie A", "LigaPro Serie B"
HT, CS, HD, CD = "Serie A Hexagonal Titulo", "Serie A Cuadrangular Sul", "Serie A Hexagonal Descenso", "Serie A Cuadrangular Desc"
BA, BP = "Serie B Hexagonal Acesso", "Serie B Hexagonal Permanenc"
AG = ["Ascenso Nacional Grupo %d" % i for i in range(1, 9)]
AQ = ["Ascenso Nacional Quadr %d" % i for i in range(1, 5)]
AF = "Ascenso Nacional Final"
GD_CL = 7                                    # the Copa de la Liga's draw (Uruguay 0-3, Venezuela 4, Bolivia 5, Colombia 6)
SHORT = {"Santo Domingo de los Ts\u00e1chilas": "Santo Domingo"}
B_HOME = {"22 de Julio": "Pichincha", "9 de Octubre": "Guayas", "Atl\u00e9tico Rojiblanco": "Guayas", "Cuenca Juniors": "Azuay",
          "Cumbay\u00e1": "Pichincha", "El Nacional": "Pichincha", "Gualaceo": "Azuay", "Independiente Juniors": "Pichincha",
          "Liga de Portoviejo": "Manab\u00ed", "San Antonio FC": "Pichincha", "Sociedad Deportivo Santo Domingo": "Santo Domingo de los Ts\u00e1chilas",
          "Vinotinto del Ecuador": "Guayas"}
RESERVE = {"Independiente Juniors": "Independiente del Valle", "San Antonio FC": "Liga de Quito"}


def plg(prov):
    return "Provincial %s" % SHORT.get(prov, prov)


def fold(xs):
    n = len(xs)
    return [(xs[i], xs[n - 1 - i]) for i in range(n // 2)]


def national_groups(mundo):
    """the 48 of the Ascenso Nacional in 8 groups of 6: every province's 1st, then its 2nd ... in a snake over the 8 groups"""
    lst = []
    for p in range(1, 5):
        lst += [(prov, p) for prov, v in mundo["P"].items() if v["quota"] >= p]
    assert len(lst) == 48, len(lst)
    groups = [[] for _ in range(8)]
    for r in range(6):
        row = lst[8 * r:8 * r + 8]
        for g, x in zip(range(8), row[::-1] if r % 2 else row):
            groups[g].append(x)
    return groups


def cups(by, mundo):
    out = []
    # ---- Copa Ecuador (E4): 2 + 16 + 16 + 8 + 4 + 2 + 1 ties
    prov = list(mundo["P"])
    one = [p for p, v in mundo["P"].items() if v["quota"] == 1]
    pre = [p for p in ("Carchi", "Morona Santiago", "Sucumb\u00edos", "Zamora Chinchipe") if p in one]
    direct = [p for p in prov if p not in pre]
    ch = lambda p: T(plg(p), 1)
    kt = [(0, ch(pre[0]), ch(pre[1])), (0, ch(pre[2]), ch(pre[3]))]
    f20 = [ch(p) for p in direct] + [Wn(0), Wn(1)]                       # 18 champions + the 2 winners of the preliminary
    b12 = [T(EB, p) for p in range(1, 13)]
    for i in range(12):                                                   # the lower side at home: the provincial champion first
        kt.append((1, f20[i], b12[i]))
    for a, b in fold(f20[12:]):
        kt.append((1, a, b))
    w1 = [Wn(2 + i) for i in range(16)]
    for i in range(16):                                                   # the Serie A as visitors (the winner of the first stage at home)
        kt.append((2, w1[i], T(EA, i + 1)))
    kt += [(3, Wn(18 + 2 * j), Wn(19 + 2 * j)) for j in range(8)]       # round of 16, one match
    kt += [(4, Wn(34 + 2 * j), Wn(35 + 2 * j)) for j in range(4)]       # quarter-finals, two legs
    kt += [(5, Wn(42), Wn(43)), (5, Wn(44), Wn(45)), (6, Wn(46), Wn(47))]
    assert len(kt) == 49, len(kt)
    out.append(dict(code="ECE", name="Copa Ecuador", own=True, item="Chave", host=EA, et=False, pens=True, tier=1, fill="03-20", flags=2 | 16,
                    rounds=[(1, 0, "03-31", None), (1, 0, "04-21", None), (1, 0, "05-19", None), (1, 0, "06-30", None),
                            (2, 0, "08-18", "08-25"), (2, 0, "10-27", "11-03"), (1, 0, "11-29", None)],
                    names=["Preliminar", "Primeira etapa", "16-avos de final", "Oitavas de final", "Quartas de final", "Semifinais", "Final"],
                    ties=kt, rtie=[]))
    # ---- Supercopa Ecuador (E5): the Serie A's champion v the Copa's, a single match in May; the same club twice: no match
    # 02/12/2026 (the user): played every year -- 2026 the real one (13/05, Quito: Independiente del Valle 3-0 Universidad Catolica); the
    # Serie A's champion is the playoffs' (EPO, from 2027) or, before them, the 2026 Hexagonal do Titulo's first (a fallback chain, group 1)
    out.append(dict(code="ESUP", name="Supercopa Ecuador", own=True, item="Final", host=EA, et=False, pens=True, tier=1, fill="01-02", flags=64,
                    y1=(2026, [("Independiente del Valle", "Universidad Católica")], [EA]),
                    rounds=[(1, 0, "05-13", None)], names=["Final"], ties=[(0, Md(9, 0, 0), Md(9, 0, 1))],
                    groups=[[Fb(1), Cw("ECE", 2)], [Cw("EPO", 2), LY(HT, 1), T(HT, 1)]], rtie=[]))
    # ---- Serie A 2027: the playoffs (reform of 29/09/2026): 5th-12th one match, the 8 in the quarter-finals, semi-finals and final in two legs;
    # level on aggregate to the better placed of the table; no penalties
    t = [(0, T(EA, 5), T(EA, 12)), (0, T(EA, 6), T(EA, 11)), (0, T(EA, 7), T(EA, 10)), (0, T(EA, 8), T(EA, 9))]
    t += [(1, T(EA, 1), Wn(3)), (1, T(EA, 2), Wn(2)), (1, T(EA, 3), Wn(1)), (1, T(EA, 4), Wn(0))]
    t += [(2, Wn(4), Wn(7)), (2, Wn(5), Wn(6)), (3, Wn(8), Wn(9))]
    out.append(dict(code="EPO", name="Playoffs", host=EA, et=False, pens=False, tier=1, fill="09-15", flags=2 | 16, **{"from": 2027},
                    rounds=[(1, 0, "09-23", None), (2, 0, "10-07", "10-14"), (2, 0, "10-28", "11-04"), (2, 0, "11-18", "11-25")],
                    names=["Fase previa", "Quartas de final", "Semifinais", "Final"], ties=t, rtie=[]))
    # ---- Serie A 2027: the Copa de la Liga between the stages: 16 clubs in 4 groups of 4 (one round), the 8 in single matches; a Sudamericana place
    seats = [[("gd", GD_CL, g * 4 + s) for s in range(4)] for g in range(4)]
    ties, tgs, base = [], [], 0
    for g in range(4):
        t_, ix = rr_ties(seats[g], base, 0, RR1)
        ties += t_
        base += len(t_)
        tgs.append(dict(mode=0, keyfor=["ECLK"], ties=ix, item="Copa de la Liga - Grupo %s" % "ABCD"[g], host=EA, noitem=True))
    out.append(dict(code="ECLG", name="Copa de la Liga - Grupos", own=True, under="ECLK", item="Fase de grupos", host=EA, et=False, pens=False, tier=1,
                    noitem=True, gstage=dict(owner="ECLK", item="Fase de grupos", pages=[[g] for g in range(4)]), fill="05-30", **{"from": 2027},
                    rounds=[(1, 0, d, None) for d in ("06-03", "06-10", "06-17")], names=["Rodada %d" % i for i in range(1, 4)], ties=ties, rtie=[], tgroups=tgs))
    q = [Tg(("ECLG", g), 1) for g in range(4)] + [Tg(("ECLG", g), 2) for g in range(4)]
    kt = [(0, q[0], q[5]), (0, q[1], q[4]), (0, q[2], q[7]), (0, q[3], q[6]), (1, Wn(0), Wn(1)), (1, Wn(2), Wn(3)), (2, Wn(4), Wn(5))]
    out.append(dict(code="ECLK", name="Copa de la Liga", own=True, item="Eliminatorias", host=EA, et=False, pens=True, tier=1, fill="06-18", flags=2, **{"from": 2027},
                    rounds=[(1, 0, "06-24", None), (1, 0, "07-01", None), (1, 0, "07-08", None)], names=["Quartas de final", "Semifinais", "Final"],
                    ties=kt, rtie=[], groups=[]))
    return out


def apply(pl, root, base, log=print):
    """the rules on a world just built: its tables (root/common/etc/pesdb) and its world file (root/fl26world.txt)"""
    mundo = json.load(open(os.path.join(HERE, "data", "eq_mundo.json"), encoding="utf-8"))
    kit = K.Kit(pl, root, base, log, CODE)
    by = kit.by
    PV = [plg(p) for p in mundo["P"]]
    PH = [HT, CS, HD, CD, BA, BP] + AG + AQ + [AF]
    for n in [EA, EB] + PV + PH:
        if n not in by:
            raise B.BuildError("equador: the recipe has no %r" % n)
    cs = cups(by, mundo)
    kit.add_cups(cs)
    rid_of, enc = kit.rid_of, kit.enc
    # 02/12/2026 (the user): the 22 provincials behind one entry of the country's list (lvmenu, as the OFI / Bolivia's departmentals),
    # each with its own popup; made BEFORE the tables are written (bolivia: an entry made after was never written)
    # 02/12/2026 (the user): two levels -- "Segunda Categoria" in the country's list, in it the Ascenso Nacional (its popup) above and
    # "Provinciais" below, an entry of its own with the 22 provinces (fl26swiss lvmenu, many levels: DLL v12)
    seg = kit.menu("SEG", "Segunda Categoría", PV[0], high=True)
    prv = kit.menu("PRV", "Provinciais", PV[0], high=True)
    # the Ascenso Nacional an entry of its own: the final's league stands in the list as "Ascenso Nacional", its popup the groups,
    # the quadrangulares and the final (its regulation's name only: the world file keeps the recipe's)
    afc = by[AF]["cid"]
    kit.regs = bytearray(kit.regs)
    for i in range(0, len(kit.regs), M.REG):
        if M.reg_cid(kit.regs[i:i + M.REG]) == afc:
            g = bytearray(kit.regs[i:i + M.REG])
            M.put_names(g, 0, "Ascenso Nacional")
            kit.regs[i:i + M.REG] = g
    kit.write_tables()
    kit.cup_lines()
    L = kit.lines
    ar, br = by[EA]["rid"], by[EB]["rid"]

    # ---- the Copa de la Liga's draw: 4 pots of 4 by the table (the classics are not kept together [adaptacao])
    kit.draw_lines([dict(id=GD_CL, seed=71, ng=4, sz=4, fields=[(T(EA, p), None) for p in range(1, 17)])])

    # ---- the mid-year leagues (mphase): fill day, the league the fill waits for, the sources; the points kept (lcarry) and the years they play
    ent = kit.ent_of()
    late = []

    def mph(lg, fill, after, srcs, host, name, carry=None, years=None):
        v = [by[lg]["rid"], wd(fill), by[after]["rid"] if after else 0, len(srcs)] + [enc(x) for x in srcs]
        L.append("sline fl26_swiss_mphase " + " ".join(str(x) for x in v))
        if carry:
            L.append("sline fl26_swiss_lcarry %d %d" % (by[lg]["rid"], by[carry]["rid"]))
        if years:
            L.append("sline fl26_swiss_mpyear %d %d %d" % (by[lg]["rid"], years[0], years[1]))
        ids = ent.get(by[lg]["cid"], [])
        late.extend([by[lg]["rid"], len(ids)] + ids)
        if host:   # 01/12/2026: no host -- a page of a gstage (the Ascenso's groups and quadrangulares), not an item
            L.append("lphase %d %d 2" % (by[host]["rid"], by[lg]["rid"]))
        L.append("lpname %d %s" % (0x8000 + by[lg]["rid"], name))
    tab = lambda lg, a, b: [T(lg, p) for p in range(a, b + 1)]
    mph(HT, "09-15", EA, tab(EA, 1, 6), EA, "Hexagonal do Titulo", carry=EA, years=(0, 2026))
    mph(CS, "09-15", EA, tab(EA, 7, 10), EA, "Quadrangular Sul-Americana", carry=EA, years=(0, 2026))
    mph(HD, "09-15", EA, tab(EA, 11, 16), EA, "Hexagonal do Descenso", carry=EA, years=(0, 2026))
    mph(CD, "09-15", EA, tab(EA, 13, 16), EA, "Quadrangular do Descenso", years=(2027, 0))
    mph(BA, "08-25", EB, tab(EB, 1, 6), EB, "Hexagonal de Acesso", carry=EB)
    mph(BP, "08-25", EB, tab(EB, 7, 12), EB, "Hexagonal de Permanencia", carry=EB)
    # 01/12/2026: the Ascenso Nacional is the Segunda Categoria's national stage (FEF), not the Serie B's; 02/12/2026 (the user): its own entry,
    # the final's league -- its 8 groups one item and its 4 quadrangulares another, each a page (gstage, a league's table as a page: DLL v7),
    # and the final's own table
    af = by[AF]["rid"]
    groups = national_groups(mundo)
    last_prov = PV[0]
    for g, (lg, mem) in enumerate(zip(AG, groups)):
        mph(lg, "08-05", last_prov, [T(plg(p), k) for p, k in mem], None, "Ascenso Nacional - Grupo %d" % (g + 1))
    # the 4 quadrangulares of the groups' two first (snake: the 1st of a group with the 2nd of its neighbour), the final of their four leaders
    f = lambda g, p: T(AG[g], p)
    quad = [[f(0, 1), f(3, 2), f(4, 1), f(7, 2)], [f(1, 1), f(2, 2), f(5, 1), f(6, 2)], [f(2, 1), f(1, 2), f(6, 1), f(5, 2)], [f(3, 1), f(0, 2), f(7, 1), f(4, 2)]]
    for q, (lg, mem) in enumerate(zip(AQ, quad)):
        mph(lg, "10-01", AG[0], mem, None, "Ascenso Nacional - Quadrangular %d" % (q + 1))
    for item, lgs in (("Grupos", AG), ("Quadrangulares", AQ)):
        gid = kit.gs0 + kit.gs_n
        kit.gs_n += 1
        L.append("sline fl26_swiss_gstage %d %d %d %s" % (gid, af, len(lgs), " ".join("0 %d" % by[lg]["rid"] for lg in lgs)))
        L.append("lpname %d %s" % (0xBE00 + gid, item))
    mph(AF, "11-16", AQ[0], [T(lg, 1) for lg in AQ], None, "Ascenso Nacional - Final")
    L.append("lpname %d Final" % af)
    late_ids = late
    # the provincials: one entry, each province its own popup
    L.append("sline fl26_swiss_lvmenu %d 2 %d %d" % (seg, af, prv))
    L.append("sline fl26_swiss_lvmenu %d %d %s" % (prv, len(PV), " ".join(str(by[n]["rid"]) for n in PV)))

    # ---- the Serie B's halves (the 22 rounds; no halves for the A: its two stages of 2027 are the same league)
    # ---- Select Team folders
    folds, fsub, folder = kit.folders(601)
    folder("Serie A - Fases", [HT, CS, HD, CD])
    folder("Serie B", [EB, BA, BP])
    folder("Ascenso Nacional", AG + AQ + [AF])
    folder("Segunda Categoria - Provinciais", PV)

    # ---- the New Year (fl26join's regional mover)
    groups_, flags_ = [], []
    groups_ += [ar, 1, 16, 0, 0, by[EA]["slot"]]
    groups_ += [br, 2, 12, 0, 0, by[EB]["slot"]]
    flags_ += [ar, 16, br, 16]
    prov_rid = {p: by[plg(p)]["rid"] for p in mundo["P"]}
    homes_ = []
    for p, v in mundo["P"].items():
        n = plg(p)
        groups_ += [by[n]["rid"], 3, 0, 0, 0, by[n]["slot"]]
        flags_ += [by[n]["rid"], 1 | 16]
        for t in by[n].get("teams") or []:
            homes_ += [t, by[n]["rid"]]
    teams_of = {nm: t for n in (EA, EB) for nm, t in zip(by[n].get("club_names") or [], by[n].get("teams") or [])}
    teams_of.update({nm[:30]: t for nm, t in list(teams_of.items())})
    for dct in (B_HOME, RESERVE):                       # a name the game cut to 30 letters
        for k_ in list(dct):
            if k_[:30] != k_:
                dct[k_[:30]] = dct.pop(k_)
    for nm, prov in B_HOME.items():
        if nm in teams_of:
            homes_ += [teams_of[nm], prov_rid[prov]]
        else:
            log("equador: %r is not in the Serie B: no home" % nm)
    resv = []
    for r_, par in RESERVE.items():
        if r_ in teams_of and par in teams_of:
            resv += [teams_of[r_], teams_of[par]]
        else:
            log("equador: reserve %r / first team %r: not in the build" % (r_, par))
    reg = kit.regional_line(groups_, homes_, [], [], resv)
    rlast = [by[HD]["rid"], 2, 2, 2026, 2026, by[CD]["rid"], 2, 2, 2027, 0, by[BP]["rid"], 2, 3, 0, 0]
    rfirst = [by[BA]["rid"], 2, 1, 0, 0, by[AF]["rid"], 2, 2, 0, 0]
    extra = []

    # ---- the places: Libertadores ECU 1 the Serie A's champion (the playoffs'; the hexagonal's table the first season), ECU 2 the regular table's
    # first without a place, ECU 3 the playoffs' runner-up, ECU 4 the Copa Ecuador's champion; Sudamericana the table's next three and the
    # Copa de la Liga's champion (a place the cup does not give goes to the table)
    # modern CONMEBOL: ECU 1-2 the groups; ECU 3 the playoffs' runner-up in the phase 2, ECU 4 the Copa Ecuador's champion in the phase 1
    L += ["uefa %d 0 3 %d" % (rid_of["EPO"], by[HT]["rid"]), "uefa %d 1 3 0" % ar]
    qual = {"f2": {"%d:3" % ar: ("%d:250" % rid_of["EPO"], ar)}, "f1": {"%d:4" % ar: ("%d:0" % rid_of["ECE"], ar)}}

    def sud(l):
        swap = {"%d:5" % ar: "%d:1" % ar, "%d:6" % ar: "%d:1" % ar, "%d:7" % ar: "%d:1" % ar, "%d:8" % ar: "%d:0" % rid_of["ECLK"]}
        return K.sud_swap(l, ar, swap, {"%d:0" % rid_of["ECLK"]: ar})
    kit.write_world(reg, flags_, folds, fsub, extra, drop=[r"^uefa %d \d+ [34] 0$" % ar], sud=sud, rlate=late_ids, rlast=rlast, rfirst=rfirst, qual=qual)
    log("equador: %d cup(s), %d mid-year league(s), %d province(s), Select Team folders %d" % (len(cs), len(PH), len(PV), len(folds)))
