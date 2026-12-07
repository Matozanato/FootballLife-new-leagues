"""The Uruguayan cups of stage 3 (GUIA-URUGUAI-FL27.md 3.5, 3.8; 25/11/2026), on the engines of fl26swiss:

  AUF-G   Copa AUF, the professional route: 24 clubs (the 16 of the Primera, the 8 best of the Segunda) in 6 groups of 4 by
          pots, a single round robin (tgroup per group); the groups are drawn once a year (gdraw 0)
  AUF-A   Copa AUF, the amateur route: 8 clubs of the C (the Inicial's 4 semi-finalists and the next 4 of its table) in 4
          one-match ties, then 16 (those 4, the 2 best of the D, the 10 of the OFI that stay in the Copa A) in 8 [adaptacao:
          a C winner v an OFI club, a D v an OFI club, two OFI v two OFI]
  AUF-K   Copa AUF, the pro knockout (the 6 winners, the 6 runners-up and the 4 best 3rds: 8 one-match ties, reseeded), then
          the round of 16 (a pro winner v an amateur winner), the quarter-finals, the semi-finals and the final, one match;
          TC_F2_CAT: in a one-match tie the club of the higher category is at home (the amateur; two OFI clubs: the OFI one
          -- the real rule is the amateur at home in the round of 16 and the quarter-finals, the semi-finals and the final
          neutral [adaptacao: no neutral ground]); its champion: URU 4 of the Libertadores
  CA-G    Copa Nacional de Clubes "A" (OFI): 32 clubs in 8 groups of 4, home and away (gdraw 1; 2026: the real draw)
  CA-K    its knockout: round of 16 in two legs, the 9th-12th of the 16 (the best four of the 8 losers by their two games'
          table: TC_F2_TIEKEY) play 9v12 and 10v11 in one match, quarter-finals, semi-finals, final in two legs; the 8 winners
          of the round of 16 and the 2 winners of those matches stay in the A of the next year and go to the Copa AUF (keep)
  CB-G    Copa Nacional de Clubes "B": the 52 clubs by pots (gdraw 2: 13 groups of 4, only to pair the weakest two pots), a
          preliminary of 13 ties in two legs (the pots 3 and 4), then 40 clubs (26 direct, the 13 winners and the best loser) in
          10 groups of 4 (gdraw 3), home and away
  CB-K    its knockout: the 10 winners and the 2 best 2nds go direct, the 8 other 2nds play 4 matches (3rd v 10th ... 6th v 7th of
          the 2nds, the better placed at home), the 16 in two legs; the 4 semi-finalists go up to the A (keep)
  The OFI's finals (OFI-F) keep the 18 departmental champions of the year for the next year's A."""
import json
import os
import re
import unicodedata

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
GROUPS = "ABCDEFGHIJ"

RR1 = [[(0, 1), (2, 3)], [(0, 2), (1, 3)], [(0, 3), (1, 2)]]
RR2 = RR1 + [[(b, a) for a, b in day] for day in RR1]


def T(lg, pos): return ("t", lg, pos)
def Wn(k, cup=None): return ("w", k, cup)
def Ls(k, cup=None): return ("l", k, cup)
def Rk(g, n): return ("r", g, n)
def Tg(g, n): return ("tg", g, n)
def LY(lg, n): return ("ly", lg, n)
def SQ(lg, n): return ("sq", lg, n)
def Gd(i, idx): return ("gd", i, idx)          # a seat of the draw i: group * 4 + seat
def Kp(code, i): return ("kp", code, i)        # the i-th club the cup kept the year before
def Fb(g): return ("fb", g)                    # the first of the cup's group g that gives a club
def Fx(tid): return ("fx", tid)                # a fixed club (team id)
def Sd(s): return ("seed", s)


def nk(n):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower())


def k(n):
    n = unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower()
    n = re.sub(r"\(.*?\)", " ", n)
    n = re.sub(r"\b(club|atletico|social|y|deportivo|deportiva|cultural|futbol|football|fc|f c|sport|sportivo|de|del|la|el|"
               r"institucion|centro|asociacion|recreativo|recreativa)\b", " ", n)
    return re.sub(r"[^a-z0-9]", "", n)


def town(n):
    m = re.search(r"\(([^)]*)\)", n or "")
    return k(m.group(1)) if m else ""


# the Copa A 2026's clubs by department (from the report's list: checa_copas.py)
A_DEP = {"Uruguay (Bella Unión)": "Artigas", "Atenas (Tala)": "Canelones", "Vida Nueva (San Bautista)": "Canelones",
         "Cerro (Vergara)": "Cerro Largo", "Juventud (Colonia)": "Colonia", "Nacional (Nueva Helvecia)": "Colonia",
         "San Carlos (Colonia)": "Colonia", "Racing (Durazno)": "Durazno", "Wanderers (Durazno)": "Durazno",
         "Independiente (Trinidad)": "Flores", "Porongos (Trinidad)": "Flores", "Nacional (Florida)": "Florida",
         "Atlético Florida (Florida)": "Florida", "Barrio Olímpico (Minas)": "Lavalleja", "Lavalleja (Minas)": "Lavalleja",
         "Ituzaingó (Punta del Este)": "Maldonado", "Libertad (San Carlos)": "Maldonado", "San Carlos (San Carlos)": "Maldonado",
         "Bella Vista (Paysandú)": "Paysandú", "Laureles (Fray Bentos)": "Río Negro", "Peñarol (Rivera)": "Rivera",
         "Lavalleja (Rocha)": "Rocha", "Ferro Carril (Salto)": "Salto", "Arsenal (Salto)": "Salto", "Gladiador (Salto)": "Salto",
         "Universitario (Salto)": "Salto", "Campana (Libertad)": "San José", "Río Negro (San José)": "San José",
         "Sportivo Barracas (Dolores)": "Soriano", "Polancos (Nueva Palmira)": "Soriano", "Estudiantes (Tacuarembó)": "Tacuarembó",
         "Huracán (Treinta y Tres)": "Treinta y Tres"}
# the 10 of the OFI in the Copa AUF 2026 (the A 2025's that stayed): named by their A 2026 label
AUF_OFI_2026 = ["Ferro Carril (Salto)", "Gladiador (Salto)", "Libertad (San Carlos)", "Nacional (Florida)", "Porongos (Trinidad)",
                "Racing (Durazno)", "Río Negro (San José)", "San Carlos (San Carlos)", "Sportivo Barracas (Dolores)",
                "Wanderers (Durazno)"]


def ofi_index(by):
    """department -> [(base key, town key, team id, league name)] over the OFI leagues of the world"""
    idx = {}
    for n, L in by.items():
        m = re.match(r"^OFI (.+?)(?: (Capital|Interior))?(?: [AB])?$", n)
        if not m:
            continue
        for nm, t in zip(L.get("club_names") or [], L.get("teams") or []):
            idx.setdefault(m.group(1), []).append((k(nm), town(nm), t, n, nk(nm)))
    return idx


# clubs of the cups' lists the world holds under another (or a cut) name: (department, the list's name) -> the world's name
ALIAS = {("Colonia", "Juventud"): "Juventud de Colonia",
         ("Lavalleja", "Unión Barrio Coya"): "Unión Barrio Coya (José Pedro",
         ("Maldonado", "Punta del Este"): "Centro Cultural Democratico Pu",
         ("Rocha", "La Coronilla"): "De Pesca y Nautica la Coronill"}


def find_team(idx, dep, label, loc=""):
    """the team of a club of an OFI cup list (name, maybe with its town) in the department's leagues; None when none"""
    base0 = re.sub(r"\s*\(.*", "", label).strip()
    for (d_, nm_), world in ALIAS.items():
        if d_ == dep and nk(nm_) == nk(base0):
            for x in idx.get(dep, []):
                if x[4].startswith(nk(world)):
                    return x[2]
    base = k(label)
    tw = town(label) or k(loc)
    pool = idx.get(dep) or [x for v in idx.values() for x in v]
    hits = [x for x in pool if base and (x[0] == base or (len(base) > 3 and (x[0].endswith(base) or x[0].startswith(base) or base.endswith(x[0]) and len(x[0]) > 3)))]
    if len(hits) > 1 and tw:
        h2 = [x for x in hits if x[1] == tw]
        hits = h2 or hits
    return hits[0][2] if hits else None


def group_ties(gd, ng, rr, base=0, ids=None):
    """the matches of ng groups (seats gd's group * 4 + seat), one matchday a round: ties and, per group, their indexes"""
    ties, per = [], [[] for _ in range(ng)]
    for r, day in enumerate(rr):
        for g in range(ng):
            for a, b in day:
                per[g].append(base + len(ties))
                ties.append((r + (ids or 0), Gd(gd, g * 4 + a), Gd(gd, g * 4 + b)))
    return ties, per


def cups(by, deps, P, S, D, C1, C2, C3, CF):
    """the cups of this module; deps: the OFI's departments (ofi_cups); P, S, D, C1.. the league names"""
    out = []
    # ---- Copa AUF, the professional groups (3.5): draw 0 (24 clubs, 4 pots of 6)
    ties, per = group_ties(0, 6, RR1)
    out.append(dict(code="AUFG", name="Copa AUF - Grupos", own=True, under="AUFK", item="Grupos (profissionais)", host=P, et=False, pens=False, tier=1,
                    fill="08-18", flags=0, rounds=[(1, 0, d, None) for d in ("08-25", "09-08", "09-22")],
                    names=["Fecha 1", "Fecha 2", "Fecha 3"], ties=ties, rtie=[],
                    tgroups=[dict(mode=0, keyfor=["AUFK"], ties=per[g], item="Copa AUF - Grupo %s" % GROUPS[g]) for g in range(6)]))
    # ---- Copa AUF, the amateur route: 4 ties of the C, then 8 of the 16
    # group 0: the C's 2nds and 3rds of the three series (the Inicial's table: the 4 after its 4 semi-finalists are the ranks 2-5,
    # the best 2nd being a semi-finalist); 1, 2: the D's two (last year's table, else the strongest squads); 3-12: the OFI's
    # ten (kept by the Copa A, else the 2026 real ones: fixed clubs, filled in by apply)
    ties = [(0, Wn(0, "C-INI"), Rk(0, 5)), (0, Ls(0, "C-INI"), Rk(0, 4)), (0, Wn(1, "C-INI"), Rk(0, 3)), (0, Ls(1, "C-INI"), Rk(0, 2))]
    ties += [(1, Fb(3 + i), Wn(i)) for i in range(4)]
    ties += [(1, Fb(7), Fb(1)), (1, Fb(8), Fb(2))]
    ties += [(1, Fb(9), Fb(10)), (1, Fb(11), Fb(12))]
    out.append(dict(code="AUFA", name="Copa AUF - Rota amadora", own=True, under="AUFK", item="Rota amadora", host=P, et=False, pens=True, tier=1,
                    fill="08-30", flags=0, flags2=2, rounds=[(1, 0, "09-05", None), (1, 0, "09-29", None)],
                    names=["Primeira etapa (C)", "Segunda etapa"], ties=ties, rtie=[],
                    groups=[[T(C1, 2), T(C2, 2), T(C3, 2), T(C1, 3), T(C2, 3), T(C3, 3)],
                            [LY(D, 1), SQ(D, 1)], [LY(D, 2), SQ(D, 2)]] + [[Kp("CA-K", i), None] for i in range(1, 11)]))
    # ---- Copa AUF, the pro knockout and the final phase (all one match)
    field = [Tg(("AUFG", g), 1) for g in range(6)] + [Tg(("AUFG", g), 2) for g in range(6)] + [Rk(0, n) for n in range(1, 5)]
    ties = [(0, field[2 * i], field[2 * i + 1]) for i in range(8)]
    ties += [(1, Wn(i), Wn(4 + i, "AUFA")) for i in range(8)]
    ties += [(2, Wn(8), Wn(9)), (2, Wn(10), Wn(11)), (2, Wn(12), Wn(13)), (2, Wn(14), Wn(15))]
    ties += [(3, Wn(16), Wn(17)), (3, Wn(18), Wn(19))]
    ties += [(4, Wn(20), Wn(21))]
    out.append(dict(code="AUFK", name="Copa AUF", own=True, item="Chave", host=P, et=True, pens=True, tier=1, fill="10-01",
                    flags=0, flags2=2,
                    rounds=[(1, 1, "10-06", None), (1, 0, "10-20", None), (1, 0, "11-03", None), (1, 0, "11-26", None),
                            (1, 0, "12-19", None)],
                    names=["Segunda etapa (profissionais)", "Oitavas de final", "Quartas de final", "Semifinais", "Final"],
                    ties=ties, rtie=[], groups=[[Tg(("AUFG", g), 3) for g in range(6)]]))
    # ---- Copa A (OFI): the groups, 8 of 4, home and away (3.8); 2026 May 9 - June 14
    ties, per = group_ties(1, 8, RR2)
    out.append(dict(code="CA-G", name="Copa Nacional A - Grupos", own=True, under="CA-K", item="Fase de grupos", host=P, et=False, pens=False, tier=5,
                    fill="05-02", flags=0, rounds=[(1, 0, d, None) for d in ("05-09", "05-16", "05-23", "05-30", "06-06", "06-13")],
                    names=["Fecha %d" % i for i in range(1, 7)], ties=ties, rtie=[],
                    tgroups=[dict(mode=0, keyfor=["CA-K"], ties=per[g], item="Copa A - Grupo %s" % GROUPS[g], host=S) for g in range(8)]))
    kt = []
    for a, b in ((0, 1), (2, 3), (4, 5), (6, 7)):           # the winner first named: it decides the 2nd leg at home
        kt += [(0, Tg(("CA-G", a), 1), Tg(("CA-G", b), 2)), (0, Tg(("CA-G", b), 1), Tg(("CA-G", a), 2))]
    kt += [(1, Rk(0, 1), Rk(0, 4)), (1, Rk(0, 2), Rk(0, 3))]                            # the permanence: 9v12, 10v11
    kt += [(2, Wn(0), Wn(2)), (2, Wn(1), Wn(3)), (2, Wn(4), Wn(6)), (2, Wn(5), Wn(7))]
    kt += [(3, Wn(10), Wn(12)), (3, Wn(11), Wn(13)), (4, Wn(14), Wn(15))]
    out.append(dict(code="CA-K", name="Copa Nacional - Divisional A", own=True, item="Fase final", host=P, et=False, pens=True, tier=5, fill="07-18",
                    flags=2, flags2=1,
                    rounds=[(2, 0, "07-25", "08-01"), (1, 0, "08-08", None), (2, 0, "08-15", "08-22"), (2, 0, "08-29", "09-05"),
                            (2, 0, "09-12", "09-19")],
                    names=["Oitavas de final", "Permanência", "Quartas de final", "Semifinais", "Final"],
                    ties=kt, rtie=[], groups=[[Ls(i) for i in range(8)]], keep=[Wn(i) for i in range(8)] + [Wn(8), Wn(9)]))
    # ---- Copa B (OFI): the preliminary of 13 ties (two legs) then the 10 groups; 2026 April - June
    pre = [(0, Gd(2, g * 4 + 2), Gd(2, g * 4 + 3)) for g in range(13)]
    gt, per = group_ties(3, 10, RR2, base=13, ids=1)
    out.append(dict(code="CB-G", name="Copa Nacional B - Grupos", own=True, under="CB-K", item="Fase de grupos", host=P, et=False, pens=True, tier=5,
                    fill="04-04", flags=0, flags2=1,
                    rounds=[(2, 0, "04-11", "04-18")] + [(1, 0, d, None) for d in ("05-02", "05-09", "05-23", "05-30", "06-13", "06-27")],
                    names=["Preliminar"] + ["Fecha %d" % i for i in range(1, 7)], ties=pre + gt, rtie=[],
                    groups=[[Ls(i) for i in range(13)]],
                    tgroups=[dict(mode=0, keyfor=["CB-K"], ties=per[g], item="Copa B - Grupo %s" % GROUPS[g], host=C1) for g in range(10)]))
    rep = [(0, Rk(0, 3), Rk(0, 10)), (0, Rk(0, 4), Rk(0, 9)), (0, Rk(0, 5), Rk(0, 8)), (0, Rk(0, 6), Rk(0, 7))]
    f16 = [Tg(("CB-G", g), 1) for g in range(10)] + [Rk(0, 1), Rk(0, 2)] + [Wn(i) for i in range(4)]
    kt = rep + [(1, f16[2 * i], f16[2 * i + 1]) for i in range(8)]
    kt += [(2, Wn(4), Wn(11)), (2, Wn(7), Wn(8)), (2, Wn(5), Wn(10)), (2, Wn(6), Wn(9))]     # 1v16 with 8v9, 4v13 with 5v12 ...
    kt += [(3, Wn(12), Wn(13)), (3, Wn(14), Wn(15)), (4, Wn(16), Wn(17))]
    out.append(dict(code="CB-K", name="Copa Nacional - Divisional B", own=True, item="Fase final", host=P, et=False, pens=True, tier=5, fill="07-11",
                    flags=2, flags2=1,
                    rounds=[(1, 0, "07-18", None), (2, 1, "08-01", "08-08"), (2, 0, "08-22", "08-29"), (2, 0, "09-05", "09-12"),
                            (2, 0, "09-19", "09-26")],
                    names=["Repescagem", "Oitavas de final", "Quartas de final", "Semifinais", "Final"],
                    ties=kt, rtie=[], groups=[[Tg(("CB-G", g), 2) for g in range(10)]], keep=[Wn(12 + i) for i in range(4)]))
    return out


def team_in(by, league, label):
    """the team of a Primera / Segunda club by its name (the AUF's own names)"""
    key = nk(label)
    L = by.get(league) or {}
    for nm, t in zip(L.get("club_names") or [], L.get("teams") or []):
        if nk(nm) == key or k(nm) == k(label):
            return t
    return None


def auf_real(by, P, S):
    """the real draw of the Copa AUF 2026's professional route: (team, group 0-5, seat) from the page's six group tables"""
    t = open(os.path.join(HERE, "Copa_AUF_Uruguay_2026.wiki"), encoding="utf-8", errors="replace").read()
    out, miss = [], []
    for g in range(6):
        i = t.find("==== Grupo %d ====" % (g + 1))
        j = t.find("{{Partidos", i)
        names = []
        for n in re.findall(r"\{\{AUF\|([^}|]+)\}\}", t[i:j]):
            if n not in names:
                names.append(n)
        for seat, n in enumerate(names[:4]):
            tm = team_in(by, P, n) or team_in(by, S, n)
            if tm is None:
                miss.append(n)
            else:
                out.append((tm, g, seat))
    return out, miss


def b_real(by, idx, data):
    """the real groups of the Copa B 2026 (40 clubs: the 14 of the preliminary are among them): (team, group 0-9, seat)"""
    t = open(os.path.join(HERE, "Copa_Nacional_de_Clubes_B_2026.wiki"), encoding="utf-8", errors="replace").read()
    out, miss = [], []
    for g in range(10):
        i = t.find("=== Grupo %s ===" % GROUPS[g])
        nxt = t.find("=== Grupo ", i + 10)
        sec = t[i:nxt if nxt > 0 else len(t)]
        for seat, lab in enumerate(re.findall(r"\|eq=([^|}]+)", sec)[:4]):
            lab = lab.strip()
            base = re.sub(r"\s*\(.*", "", lab).strip()
            tw = town(lab)
            ent = [e for e in data["copaB"] if k(e["club"]) == k(base) and
                   (not tw or tw == k(e.get("localidad", "")) or tw in k(e.get("localidad", "")) or k(e.get("localidad", "")) in tw)]
            ent = ent or [e for e in data["copaB"] if k(e["club"]) == k(base)]
            tm = find_team(idx, ent[0]["dep"], ent[0]["club"], ent[0].get("localidad", "")) if ent else None
            if tm is None:
                miss.append(lab)
            else:
                out.append((tm, g, seat))
    return out, miss


# the real 2026 sides of the Copa de la Liga's round of 16, in the tie slots that make the real quarter-finals and semi-finals
# with the bracket's static pairing (tie 0 v 7, 3 v 4, 1 v 6, 2 v 5; semi-finals: the first two quarter-finals, the other two)
CLL_2026 = [("Nacional", "Deportivo Maldonado"), ("Peñarol", "Central Español"), ("Boston River", "Danubio"),
            ("Defensor Sporting", "Progreso"), ("Juventud", "Montevideo Wanderers"), ("Liverpool", "Albion"),
            ("Racing", "Cerro"), ("Montevideo City Torque", "Cerro Largo")]
SUP_2026 = [("Nacional", "Peñarol")]                  # the 2025 champion v the Intermedio's 2025 champion, 1 February 2026


def given(by, P):
    """the real first-round sides of 2026: cup code -> [(team, team)]"""
    out = {}
    for code, pairs in (("CLL", CLL_2026), ("SUP", SUP_2026)):
        out[code] = [(team_in(by, P, a), team_in(by, P, b)) for a, b in pairs]
    return out


def gdraws(by, deps, P, S, D):
    """the draws of the groups (fl26_swiss_gdraw): id, seed, groups, size, fields [(source, fallback)], real (club label -> group, seat)"""
    idx = ofi_index(by)
    data = json.load(open(os.path.join(HERE, "copas_ofi_2026.json"), encoding="utf-8"))
    d = []
    # 0: the Copa AUF's professional route: the Primera's 16 by strength, then the Segunda's 8 (last year's table, else strength)
    ar, am = auf_real(by, P, S)
    d.append(dict(id=0, seed=11, ng=6, sz=4, fields=[(SQ(P, n), None) for n in range(1, 17)] + [(LY(S, n), SQ(S, n)) for n in range(1, 9)], real=ar, miss=am))
    # 1: the Copa A: the 10 that stayed, the B's 4 semi-finalists, the 18 departmental champions; 2026: the real draw
    f = [Kp("CA-K", i) for i in range(1, 9)] + [Kp("CA-K", 9), Kp("CA-K", 10)] + [Kp("CB-K", i) for i in range(1, 5)] \
        + [Kp("OFI-F", i) for i in range(1, 19)]
    real, miss = [], []
    letters = {}
    for lab, gl in data["copaA_grupos"].items():
        dep = A_DEP.get(lab)
        t = find_team(idx, dep, re.sub(r"\s*\(.*", "", lab), lab) if dep else None
        if t is None:
            miss.append(lab)
            continue
        g = GROUPS.index(gl)
        letters[g] = letters.get(g, 0) + 1
        real.append((t, g, letters[g] - 1))
    d.append(dict(id=1, seed=22, ng=8, sz=4, fields=[(x, None) for x in f], real=real, miss=miss))
    # 2: the Copa B's 52: by the sectors' quotas of 2026 (the clubs of the list in each OFI league), best placed first; skip: the A's
    quota, real, miss = {}, [], []
    items = []
    for e in data["copaB"]:
        t = find_team(idx, e["dep"], e["club"], e.get("localidad", ""))
        lg = next((x[3] for v in idx.values() for x in v if x[2] == t), None) if t else None
        if t is None:
            miss.append("%s (%s)" % (e["club"], e["localidad"]))
        else:
            quota[lg] = quota.get(lg, 0) + 1
            items.append(t)
    leagues = sorted(quota)
    if sum(quota.values()) < 52:                       # a club of the list not found: its place goes to the biggest sectors
        order = sorted(leagues, key=lambda x: -quota[x])
        i = 0
        while sum(quota.values()) < 52 and order:
            quota[order[i % len(order)]] += 1
            i += 1
    fld = []
    for n in range(1, max(quota.values()) + 1):
        for lg in leagues:
            if quota[lg] >= n:
                fld.append((LY(lg, n), SQ(lg, n)))
    fld = fld[:52]
    real = [(t, i % 13, i // 13) for i, t in enumerate(items[:52])]
    d.append(dict(id=2, seed=33, ng=13, sz=4, fields=fld, real=[], miss=miss))     # 2026: the preliminary's outcome is the real groups (draw 3)
    # 3: the Copa B's groups: 26 direct (the pots 1 and 2 of the draw 2), the 13 winners of the preliminary and its best loser
    f = [Gd(2, g * 4) for g in range(13)] + [Gd(2, g * 4 + 1) for g in range(13)] + [Wn(i) for i in range(13)] + [Rk(0, 1)]
    br, bm = b_real(by, idx, data)
    d.append(dict(id=3, seed=44, ng=10, sz=4, fields=[(x, None) for x in f], real=br, miss=bm))
    return d
