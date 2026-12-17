"""The Peruvian cups outside the Copa Perú (GUIA-PERU-FL27.md 3.5-3.7, 24/11/2026), on the engines of fl26swiss:

  Copa de la Liga   CLG: the groups -- ten (k = N - 30 of four, the rest of three), every club of the Liga 1 and the Liga 2
                    but the reserves, a single round robin (three matchdays), one table a group (tgroup, mode 2: the second
                    of a group of three ranks below the second of a group of four); the groups come from the engine
                    (fl26_swiss_clgeo / clcfg: by proximity, the clubs of each league on a line from the north to the south),
                    the first season from the real draw of 14/05/2026 (clreal).
                    CLK: the knockout -- the 16 best (the group winners, then the seconds), 1v16 ... one match, the better
                    placed at home, the semi-finals in two legs, the final one match. Its champion: +2 points in the next
                    year's Liga 1 table (lbonus, the winner of the final before this calendar year) and the Recopa.
  Recopa            REC: one match in January, the Liga 1's champion (the play-offs' winner) v the Copa de la Liga's
                    champion (its runner-up if they are the same club). Local: the better placed at home [adaptacao: in Lima].
  Tradicion Copera  TRG: 16 clubs -- the 3rd to the 18th of the Nacional's campaign [adaptacao: the real 8 clubs invited 'by
                    tradition' are not known; the next best of the Nacional take their place] in 4 groups of 4 by pots (snake),
                    home and away (six matchdays); TRK: the 4 group winners, semi-finals and final in two legs. The champion
                    goes up to the Liga 3."""
import datetime
import json
import os

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

# the departments along a line from the north coast to the south (the Copa de la Liga's groups by proximity)
GEO = ["Tumbes", "Piura", "Lambayeque", "Cajamarca", "Amazonas", "La Libertad", "San Martín", "Loreto", "Áncash", "Huánuco",
       "Ucayali", "Lima", "Callao", "Pasco", "Junín", "Huancavelica", "Ica", "Ayacucho", "Apurímac", "Cusco", "Madre de Dios",
       "Puno", "Arequipa", "Moquegua", "Tacna"]

# the six pairs of a group of four, by matchday (seats 0-3): a single round robin, then the same pairs with the homes reversed
RR = [[(0, 1), (2, 3)], [(0, 2), (1, 3)], [(0, 3), (1, 2)]]
RR2 = RR + [[(b, a) for a, b in day] for day in RR]


def T(lg, pos): return ("t", lg, pos)
def Wn(k, cup=None): return ("w", k, cup)
def Ls(k, cup=None): return ("l", k, cup)
def Rk(g, n): return ("r", g, n)
def Tg(g, n): return ("tg", g, n)
def Cl(g, j): return ("cl", g, j)             # a seat of a group of the Copa de la Liga
def Cw(code, k): return ("cw", code, k)       # the cup's winner (2) / runner-up (3) before this calendar year
def Cr(code, n): return ("rk", code, n)       # the n-th of the cup's campaign order


def md(day): return day.strftime("%m-%d")


def cups(by, l1, l2s, l1po):
    """the cups of this module; l1 / l2s: the league names, l1po: the code of the Liga 1's play-offs"""
    out = []
    # ---- Copa de la Liga: the groups
    ties, rounds, groups = [], [], []
    days = ["06-13", "06-20", "06-27"]
    for r in range(3):
        rounds.append((1, 0, days[r], None))
    gt = []
    for g in range(10):
        idx = []
        for r in range(3):
            for a, b in RR[r]:
                idx.append(len(ties))
                ties.append((r, Cl(g, a), Cl(g, b)))
        gt.append(dict(mode=2, keyfor=["CLK"], ties=idx, item="Copa Liga - Grupo %s" % "ABCDEFGHIJ"[g]))
    out.append(dict(code="CLG", name="Copa de la Liga - Grupos", under="CLK", item="Fase de grupos", host=l1,   # 01/12/2026: a stage of the cup of its own
                    et=False, pens=False, tier=2, fill="05-14", flags=0,
                    rounds=rounds, names=["Fecha 1", "Fecha 2", "Fecha 3"], ties=ties, rtie=[], tgroups=gt))
    # ---- Copa de la Liga: the knockout (octavos one match, the better placed at home; semi-finals two legs)
    cand = []
    for g in range(10):
        cand += [Tg(("CLG", g), 1), Tg(("CLG", g), 2)]
    bracket = [(1, 16), (8, 9), (4, 13), (5, 12), (2, 15), (7, 10), (3, 14), (6, 11)]
    kt = [(0, Rk(0, a), Rk(0, b)) for a, b in bracket]
    kt += [(1, Wn(2 * i), Wn(2 * i + 1)) for i in range(4)]
    kt += [(2, Wn(8), Wn(9)), (2, Wn(10), Wn(11))]
    kt += [(3, Wn(12), Wn(13))]
    out.append(dict(code="CLK", name="Copa de la Liga", own=True, item="Eliminatórias", host=l1,   # 01/12/2026: a competition of its own (the user)
                    et=True, pens=True, tier=2, fill="06-29",
                    flags=2 | 16, rounds=[(1, 0, "07-11", None), (1, 0, "08-26", None), (2, 0, "09-27", "10-04"),
                                          (1, 0, "11-15", None)],
                    names=["Oitavas de final", "Quartas de final", "Semifinais", "Final"], ties=kt, groups=[cand],
                    rtie=[]))
    # ---- Recopa (from 2027: the 2026 winners are the first it knows)
    out.append(dict(code="REC", name="Recopa", own=True, item="Final", host=l1,   # 01/12/2026: a competition of its own (the user)
                    et=True, pens=True, tier=2, fill="01-02", flags=2,
                    rounds=[(1, 0, "01-24", None)], names=["Final"],
                    ties=[(0, Cw(l1po, 2), ("cl1", 0, 0))], groups=[[Cw(l1po, 2), Cw("CLK", 2), Cw("CLK", 3)]], rtie=[]))
    # ---- Tradicion Copera: groups by pots (the 3rd-18th of the Nacional), home and away, then the winners
    ties, rounds = [], []
    days = ["11-22", "11-25", "11-29", "12-02", "12-06", "12-09"]
    for r in range(6):
        rounds.append((1, 0, days[r], None))
    seats = [[Cr("NAC", 3 + g), Cr("NAC", 10 - g), Cr("NAC", 11 + g), Cr("NAC", 18 - g)] for g in range(4)]
    gt = []
    for g in range(4):
        idx = []
        for r in range(6):
            for a, b in RR2[r]:
                idx.append(len(ties))
                ties.append((r, seats[g][a], seats[g][b]))
        gt.append(dict(mode=0, keyfor=["TRK"], ties=idx, item="Tradición - Grupo %s" % "ABCD"[g]))
    out.append(dict(code="TRG", name="Tradición Copera - Grupos", own=True, under="TRK", item="Fase de grupos",   # 30/11/2026: under the Tradición Copera
                    host=l1, et=False, pens=False,
                    tier=4, fill="11-16", flags=0, rounds=rounds, names=["Fecha %d" % i for i in range(1, 7)], ties=ties,
                    rtie=[], tgroups=gt))
    kt = [(0, Tg(("TRG", 0), 1), Tg(("TRG", 3), 1)), (0, Tg(("TRG", 1), 1), Tg(("TRG", 2), 1)), (1, Wn(0), Wn(1))]
    out.append(dict(code="TRK", name="Tradición Copera", own=True, item="Chave", host=l1, et=False, pens=True, tier=4,
                    fill="12-10", flags=2 | 16, rounds=[(2, 0, "12-13", "12-16"), (2, 0, "12-20", "12-23")],
                    names=["Semifinais", "Final"], ties=kt, rtie=[(2, 3, 0)]))
    return out
