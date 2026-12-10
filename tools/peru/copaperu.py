"""Copa Peru (GUIA 3.4, P2/P3/P11), 24/11/2026 -- what the build plays:

  Departamental  one league a department (Feb-Jun, one round: the district / provincial stage [adaptacao, P11]) and, from
                 21/06 to 23/08, the department's own stages as cups of the league's popup. The shape of each is the one of
                 2026 from its stage on where a fixed number of clubs takes part (FORMATS: groups home and away, knockout
                 rounds in two legs, a final group of four home and away, or a final in one match); the field comes from the
                 league's table (seeded 1..F). [adaptacao: the stages before it (the clubs that did not reach it) are the
                 league itself; Huancavelica, Pasco and Tacna (6 clubs) go straight to their final group; the real groups
                 of Junin, Piura, Puno and Loreto are simplified to the clubs the league has.] The champion and the runner-up
                 go to the Nacional (the first two places of the last stage's table, or the final's winner and loser).
  Nacional       two competitions of their own: Fase 1 (Cruces Zonales, art. 18): the 25 champions and the 25 runners-up, 150
                 fixed matches (data/nacional_fase1.json), one table with relative points (tgroup mode 1), the 32 best go on;
                 Fases 2-6: 1v32 ... in two legs (16-avos, octavos), quarter-finals, semi-finals and final in one match (the
                 better placed at home [adaptacao: in Lima]). Champion -> Liga 2, runner-up -> Liga 3 (rtie)."""
import datetime
import json
import os

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

DEP = "Departamental "
# P11 (GUIA-PERU 10): "1" the department's league plays February-June (the district and provincial stages as one round) and its table seeds the
# departmental stage; "2" (FL26_PERU_P11=2) the department's league never plays (fl26join RGF_HOLD) and the departmental stage of the real
# format starts on 21/06 from the clubs' squad strength [adaptacao: the stages before it are not played; the real field is the strongest of the list]
import os as _os
P11 = _os.environ.get("FL26_PERU_P11", "1")
NAC = "NAC"

# the Liga 3 group (region) of each department: Liga 3 2026's own groups (north, Lima/coast, centre/east, south); the Liga 2
# group of a department is 1 for Liga 3 groups 1 and 3, 2 for 2 and 4 (receita_peru.py has the same table)
REGION = {
    "Tumbes": 1, "Piura": 1, "Lambayeque": 1, "La Libertad": 1, "Cajamarca": 1, "Amazonas": 1,
    "Lima": 2, "Callao": 2, "Áncash": 2, "Ica": 2,
    "Junín": 3, "Pasco": 3, "Huánuco": 3, "Huancavelica": 3, "San Martín": 3, "Loreto": 3, "Ucayali": 3,
    "Arequipa": 4, "Cusco": 4, "Puno": 4, "Tacna": 4, "Moquegua": 4, "Apurímac": 4, "Ayacucho": 4, "Madre de Dios": 4,
}

# the stages of each department, from the one with a fixed field on (en.wikipedia "2026 Ligas Departamentales del Peru"):
#   ("grp", sizes, adv, take)   groups home and away of these sizes; the first `adv` of each go on, the best `take` by their place
#                               in the group, then points, goal difference, goals
#   ("ko", K, to, legs)         a bracket of K clubs 1vK ... (two legs unless legs = 1) down to `to` clubs left (1: the final,
#                               in one match, is the last stage)
#   ("fg", n)                   a final group of n clubs, home and away
FORMATS = {
    "Amazonas":      [("ko", 8, 1, 2)],
    "Áncash":        [("ko", 16, 4, 2), ("fg", 4)],
    "Apurímac":      [("ko", 8, 4, 2), ("fg", 4)],
    "Arequipa":      [("ko", 8, 4, 2), ("fg", 4)],
    "Ayacucho":      [("ko", 16, 1, 2)],
    "Cajamarca":     [("ko", 16, 4, 2), ("fg", 4)],
    "Callao":        [("grp", (4, 4, 4, 4), 2, 8), ("ko", 8, 1, 1)],
    "Cusco":         [("grp", (4, 4, 3, 4, 4, 3), 2, 8), ("ko", 8, 1, 2)],
    "Huancavelica":  [("fg", 4)],
    "Huánuco":       [("ko", 8, 1, 2)],
    "Ica":           [("ko", 8, 1, 2)],
    "Junín":         [("grp", (4, 4, 4, 4), 2, 8), ("grp", (4, 4), 2, 4), ("fg", 4)],
    "La Libertad":   [("grp", (4, 4, 4, 4), 1, 4), ("ko", 4, 1, 2)],
    "Lambayeque":    [("grp", (4, 4, 4, 4, 4), 4, 16), ("ko", 16, 1, 2)],
    "Lima":          [("ko", 16, 1, 2)],
    "Loreto":        [("grp", (4, 3, 4, 3), 1, 4), ("fg", 4)],
    "Madre de Dios": [("ko", 4, 1, 2)],
    "Moquegua":      [("fg", 4)],
    "Pasco":         [("fg", 4)],
    "Piura":         [("grp", (3, 3, 3, 3, 3, 3, 3), 2, 8), ("ko", 8, 1, 2)],
    "Puno":          [("grp", (4, 4, 4, 4), 2, 8), ("ko", 8, 1, 2)],
    "San Martín":    [("ko", 16, 1, 2)],
    "Tacna":         [("fg", 4)],
    "Tumbes":        [("grp", (4, 4), 2, 4), ("fg", 4)],
    "Ucayali":       [("ko", 8, 4, 2), ("fg", 4)],
}


def T(lg, pos): return ("t", lg, pos)
def Wn(k, cup=None): return ("w", k, cup)
def Ls(k, cup=None): return ("l", k, cup)
def Rk(g, n): return ("r", g, n)
def Tg(g, n): return ("tg", g, n)       # the n-th place of group table g (tgroup): g = (cup code, group)


def md(day):
    return day.strftime("%m-%d")


BRACKET = {16: [(1, 16), (8, 9), (4, 13), (5, 12), (2, 15), (7, 10), (3, 14), (6, 11)],
           8: [(1, 8), (4, 5), (2, 7), (3, 6)], 4: [(1, 4), (2, 3)]}
RR3 = [[(0, 1)], [(0, 2)], [(1, 2)]]
RR4 = [[(0, 1), (2, 3)], [(0, 2), (1, 3)], [(0, 3), (1, 2)]]
NAMES = {16: "Oitavas de final", 8: "Quartas de final", 4: "Semifinais", 2: "Final"}


def home_away(rr):
    """a single round robin by matchday, then the same pairs with the homes reversed"""
    return rr + [[(b, a) for a, b in day] for day in rr]


def rounds_of(K, to):
    out = []
    while K > to:
        out.append(K)
        K //= 2
    return out


def matchdays(stages):
    n = 0
    for st in stages:
        if st[0] in ("grp", "fg"):
            n += 6
        else:
            n += sum(1 if (k == 2 or st[3] == 1) else 2 for k in rounds_of(st[1], st[2]))
    return n


def slots(n):
    """n matchdays ending on 23/08/2026 (a Sunday): Sundays and Wednesdays alternating, oldest first"""
    d, out, step = datetime.date(2026, 8, 23), [], 4
    for _ in range(n):
        out.append(d)
        d -= datetime.timedelta(days=step)
        step = 7 - step
    return out[::-1]


def dep_cups(idx, dep, league, clubs):
    """the cups of one department: [cup dicts], (the champion's source, the runner-up's source)"""
    stages = FORMATS[dep]
    first = stages[0]
    need = sum(first[1]) if first[0] == "grp" else first[1]
    assert need <= clubs, (dep, need, clubs)
    days = slots(matchdays(stages))
    di = 0
    inp = [("sq", league, p) if P11 == "2" else T(league, p) for p in range(1, need + 1)]
    cups, final, cand = [], None, None
    fill = "06-15"
    ngrp = sum(1 for s in stages if s[0] == "grp")
    for si, st in enumerate(stages):
        code = "DEP%02d%s" % (idx, "ABC"[si])
        nxt = "DEP%02d%s" % (idx, "ABC"[si + 1]) if si + 1 < len(stages) else None
        if st[0] in ("grp", "fg"):
            sizes = st[1] if st[0] == "grp" else (st[1],)
            adv, take = (st[2], st[3]) if st[0] == "grp" else (0, 0)
            G = len(sizes)
            seats = [[None] * s for s in sizes]          # pot j (the j-th best of each group) in a snake
            pos = 0
            for j in range(max(sizes)):
                gs = [g for g in range(G) if sizes[g] > j]
                pot = inp[pos:pos + len(gs)]
                pos += len(gs)
                for g, x in zip(gs, pot[::-1] if j % 2 else pot):
                    seats[g][j] = x
            ties, tgs = [], []
            rounds = [(1, 0, md(d), None) for d in days[di:di + 6]]
            di += 6
            for g in range(G):
                idxs = []
                for r, day in enumerate(home_away(RR4 if sizes[g] == 4 else RR3)):
                    for a, b in day:
                        idxs.append(len(ties))
                        ties.append((r, seats[g][a], seats[g][b]))
                label = "Grupo %s" % "ABCDEFGH"[g] if st[0] == "grp" else "Grupo final"
                if ngrp > 1 and st[0] == "grp":
                    label = "Fase %d - %s" % (si + 1, label)
                tgs.append(dict(mode=0, keyfor=[nxt] if nxt else [], ties=idxs, item=label))
            c = dict(code=code, name="Grupos" if st[0] == "grp" else "Grupo final", host=league, et=False, pens=False,
                     tier=4, fill=fill, flags=0, rounds=rounds, names=["Fecha %d" % i for i in range(1, 7)], ties=ties,
                     rtie=[], tgroups=tgs)
            if cand:
                c["groups"] = [cand]
            cups.append(c)
            if nxt:
                cand = [Tg((code, g), p) for g in range(G) for p in range(1, adv + 1)]
                inp = [Rk(0, n) for n in range(1, take + 1)]
            else:
                final = (Tg((code, 0), 1), Tg((code, 0), 2))
        else:
            K, to, legs = st[1], st[2], st[3]
            rs = rounds_of(K, to)
            ties = [(0, inp[a - 1], inp[b - 1]) for a, b in BRACKET[K]]
            start = 0
            for r in range(1, len(rs)):
                prev = rs[r - 1] // 2                     # the ties of the round before
                ties += [(r, Wn(start + 2 * j), Wn(start + 2 * j + 1)) for j in range(prev // 2)]
                start += prev
            rounds, names = [], []
            for k in rs:
                if k == 2 or legs == 1:
                    rounds.append((1, 0, md(days[di]), None))
                    di += 1
                else:
                    rounds.append((2, 0, md(days[di]), md(days[di + 1])))
                    di += 2
                names.append(NAMES[k])
            c = dict(code=code, name="Mata-mata", host=league, et=False, pens=True, tier=4, fill=fill,
                     flags=(2 | 16) if legs == 2 else 2, rounds=rounds, names=names, ties=ties, rtie=[])
            if cand:
                c["groups"] = [cand]
            cups.append(c)
            if to == 1:
                final = (Wn(len(ties) - 1, code), Ls(len(ties) - 1, code))
            else:
                inp = [Wn(len(ties) - to + j, code) for j in range(to)]      # the winners of the last round
        cand = cand if st[0] != "ko" else None
        fill = md(days[di - 1] + datetime.timedelta(days=1))
    return cups, final


def cups(by):
    """the departmental cups and the Nacional, from the leagues of the build"""
    deps = sorted(n for n in by if n.startswith(DEP))
    out, final = [], {}
    for i, lg in enumerate(deps, 1):
        cs, fin = dep_cups(i, lg[len(DEP):], lg, by[lg]["clubs"])
        out += cs
        final[lg[len(DEP):]] = fin
    # Nacional, Fase 1 (art. 18, Cruces Zonales): the 25 champions (1) and the 25 runners-up (2), 6 fixed matches each, one table
    # with relative points; the 32 best go on. The matches are the regulation's own (data/nacional_fase1.json): the first named
    # plays at home.
    data = json.load(open(os.path.join(HERE, "nacional_fase1.json"), encoding="utf-8"))
    ties1, rounds1 = [], []
    days1 = ["08-30", "09-06", "09-09", "09-13", "09-20", "09-27"]       # Sundays; the 3rd matchday is a Wednesday (art. 18)
    for f in range(1, 7):
        for a, x, b, y in data[str(f)]:
            ties1.append((f - 1, final[a][x - 1], final[b][y - 1]))
        rounds1.append((1, 0, days1[f - 1], None))
    nac1 = dict(code="NAC1", name="Etapa Nacional - Cruces Zonales", own=True, under=NAC, item="Cruces Zonales",   # 30/11/2026: under the Etapa Nacional
                host=DEP + "Lima", et=False,
                pens=False, tier=4, fill="08-24", flags=0, rounds=rounds1, names=["Fecha %d" % f for f in range(1, 7)],
                ties=ties1, rtie=[], tgroups=[dict(mode=1, keyfor=["NAC"], ties=None, item="Tabla única")])
    assert len(ties1) == 150
    # Fases 2-6: the places 1..32 of the table, 1 vs 32 ...; 16-avos and octavos in two legs (the better placed hosts the 2nd),
    # the fixed bracket A..H / 1..4 (not reseeded), quarter-finals, semi-finals and final one match [adaptacao: the better
    # placed at home; in the regulation they are in Lima]
    ties = [(0, Tg(("NAC1", 0), i + 1), Tg(("NAC1", 0), 32 - i)) for i in range(16)]
    ties += [(1, Wn(i), Wn(15 - i)) for i in range(8)]                                   # octavos A..H: llave i vs 17 - i
    ties += [(2, Wn(16 + i), Wn(16 + 7 - i)) for i in range(4)]                          # cuartos: A-H, B-G, C-F, D-E
    ties += [(3, Wn(24 + 0), Wn(24 + 1)), (3, Wn(24 + 2), Wn(24 + 3))]
    ties += [(4, Wn(28), Wn(29))]
    nac = dict(code=NAC, name="Etapa Nacional", own=True, item="Chave", host=DEP + "Lima", et=False, pens=True,
               tier=4, fill="09-29", flags=2 | 16,
               rounds=[(2, 0, "10-04", "10-11"), (2, 0, "10-18", "10-25"), (1, 0, "11-01", None), (1, 0, "11-08", None),
                       (1, 0, "11-15", None)],
               names=["16-avos de final", "Oitavas de final", "Quartas de final", "Semifinais", "Final"],
               ties=ties, rtie=[(len(ties) - 1, 2, 3)])
    assert len(ties) == 31
    out += [nac1, nac]
    return out
