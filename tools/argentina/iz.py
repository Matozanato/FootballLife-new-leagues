"""The interzonal matches for mundo040.py (lab, 21/11/2026), counted in each club's zone table (fl26swiss izone):
  Primera Nacional  one rival, home and away (argentina2026.json "interzonal", from the source)
  Primera C         three rivals, home and away ("tres fechas interzonales sin repetición de encuentros, local y
                    visitante ... conforme el sorteo": AFA Boletín 6825, art. 2). The 84 matches (fecha, home, away)
                    read from the Wikipedia page's wikitext (21/11/2026): c_interzonal_2026.json
Days: the source's interzonal fechas (PN 7 and 25; C 4, 8, 12, 20, 24, 28), each on its weekend's Sunday (one day a
round in the game; the zones' rounds are on Saturdays) -- prueba 7: the PN's fecha 25 on Saturday 15/08, as played.

prueba 7 (10/12/2026, the user: "2026 con los cruces reales, desde 2027 clásicos reales fijos y el resto sorteado ... la
Primera C con el mismo sistema"): from 2027 both are DRAWN every year from the career's seed (fl26swiss izdraw): the
clasicos below first, in their order of priority (a club's first one that can be played: both clubs in the league, one
in each zone), in the first interzonal date and its return; the rest by lot, home by lot, the return the other way. The
Primera C: three rivals a club, the clasico one of them. 2026: the real pairs and fixture (the ties below)."""
import json, os, re, unicodedata

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
PN, PNB, PC, PCB = "Primera Nacional", "Primera Nacional Zona B", "Primera C (ARG)", "Primera C (ARG) Zona B"
BM = "Primera B Metropolitana (ARG)"
FA = ["Torneo Federal A"] + ["Torneo Federal A Zona %d" % k for k in (2, 3, 4)]
# 22/12/2026: a club that left the C -> the one in its place in the 2026 matches below
C_NOW = {"Berazategui": "UAI Urquiza", "Luján": "Club Atlético Ituzaingó", "Muñiz": "Barrancas FC"}
C_RIVALS = {
    "Argentino de Rosario": ["Yupanqui", "Atlas", "Central Córdoba"],
    "Berazategui": ["Central Córdoba", "Fénix", "Atlas"],
    "Centro Español": ["Leones de Rosario", "Central Córdoba", "Fénix"],
    "Defensores de Cambaceres": ["General Lamadrid", "Leones de Rosario", "Sportivo Barracas"],
    "Deportivo Paraguayo": ["Central Ballester", "Sportivo Barracas", "Luján"],
    "Estrella del Sur": ["Luján", "Cañuelas", "Yupanqui"],
    "J. J. de Urquiza": ["Muñiz", "El Porvenir", "General Lamadrid"],
    "Juventud Unida": ["Claypole", "Muñiz", "El Porvenir"],
    "Leandro N. Alem": ["Cañuelas", "Central Ballester", "Muñiz"],
    "Lugano": ["Sportivo Barracas", "Luján", "Leones de Rosario"],
    "Mercedes": ["El Porvenir", "Claypole", "Deportivo Español"],
    "Puerto Nuevo": ["Fénix", "Yupanqui", "Central Ballester"],
    "Sacachispas": ["Atlas", "Deportivo Español", "Claypole"],
    "Victoriano Arenas": ["Deportivo Español", "General Lamadrid", "Cañuelas"],
}
# fechas 7 and 25: 7 on Sunday 29/03 (the source's 21/03 was put back a week with the whole tournament, Cadena 3; played
# 29/03: Central Norte 1-0 Gimnasia y Tiro, Güemes 2-2 Mitre), 25 on Saturday 15/08 (prueba 7, the user: as played --
# Godoy Cruz v Maipú at 18:00, Mitre v Güemes: Diario Uno, El Sol, Diario Panorama)
PN_DAYS = ["03-29", "08-15"]
# prueba 7 (10/12/2026, the user's OK on the list and its order): the real clasicos of the Primera Nacional's clubs, in the
# order of priority (a club with two plays the first that can be): es.wikipedia "Anexo:Clásicos del fútbol argentino"
# (1-5, 9-12), El Sol / Los Andes (6: "el duelo mendocino"), El Gráfico / La Nación (7: "el clásico salteño"), Diario
# Panorama (8: "el clásico santiagueño"). Banfield, Central Córdoba (SdE), Platense and Tigre are of the LPF in 2026: their
# clasico counts the years both are in the Primera Nacional. Not taken: Defensores de Belgrano v Los Andes (another Los
# Andes, Ramallo's)
PN_CLASICOS = [("Atlanta", "Chacarita Juniors"), ("Los Andes", "Temperley"), ("All Boys", "Nueva Chicago"),
               ("Almagro (ARG)", "Estudiantes (BA)"), ("Almirante Brown", "Deportivo Morón"),
               ("Godoy Cruz", "Deportivo Maipú"), ("Central Norte (S)", "Gimnasia y Tiro (S)"), ("Mitre (SdE)", "Güemes (SdE)"),
               ("Godoy Cruz", "San Martín (SJ)"), ("Banfield", "Los Andes"), ("Central Córdoba (SdE)", "Güemes (SdE)"),
               ("Platense", "Tigre")]
# the Primera C's (es.wikipedia, the same annex)
PC_CLASICOS = [("General Lamadrid", "J.J. Urquiza"), ("Lugano", "Yupanqui"), ("Muñiz", "Juventud Unida")]
# 22/12/2026: the first season (the career's 2026) is the real 2027: the Primera Nacional's pairs are the draw's
# (argentina2027.json "interzonal"); the Primera C's are not out, so they are drawn from the first year
IZ_FROM, C_FROM = 2027, 2026
PC_DAYS = {4: "03-22", 8: "04-19", 12: "05-17", 20: "07-19", 24: "08-16", 28: "09-13"}   # fechas 4..28, the Sunday
# the C's 84 interzonal matches as the source lists them (fecha, home, away): c_interzonal_2026.json, read from the
# Wikipedia page's wikitext 21/11/2026 -- the same 42 pairs as C_RIVALS, each twice, one home each


def norm(s):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower())


def team_finder(by, leagues):
    """name -> team id among the clubs of those leagues (exact, then one containing the other)"""
    pool = []
    for lg in leagues:
        L = by[lg]
        for nm, tid in zip(L.get("club_names") or [], L.get("teams") or []):
            pool.append((norm(nm), tid, nm))

    alias = {"J. J. de Urquiza": "J.J. Urquiza", "Leandro N. Alem": "L.N. Alem", "Leones de Rosario": "Leones"}

    def find(name):
        k = norm(alias.get(name, name))
        hit = [t for n, t, _ in pool if n == k] or [t for n, t, _ in pool if k and (k in n or n in k)]
        if len(set(hit)) != 1:
            raise SystemExit("interzonal: %r -> %d club(s) of %s" % (name, len(set(hit)), leagues))
        return hit[0]
    return find


def matchings(rivals):
    """the 3-regular pairs as three perfect matchings (augmenting paths; König says they exist)"""
    edges = {(a, b) for a, bs in rivals.items() for b in bs}
    left = sorted(rivals)
    out = []
    while edges:
        match = {}

        def aug(a, seen):
            for b in sorted(x for y, x in edges if y == a):
                if b in seen:
                    continue
                seen.add(b)
                if b not in match or aug(match[b], seen):
                    match[b] = a
                    return True
            return False
        for a in left:
            if not aug(a, set()):
                raise SystemExit("interzonal: no perfect matching left at %s" % a)
        rnd = sorted((a, b) for b, a in match.items())
        out.append(rnd)
        edges -= set(rnd)
    return out


def cups(by, lpf_tid=None):
    """lpf_tid: the LPF's clubs (lpf.py's short names -> team id), for the clasicos of clubs of the LPF in 2026"""
    data = json.load(open(os.path.join(HERE, "argentina2027.json"), encoding="utf-8"))
    fpn = team_finder(by, [PN, PNB])
    fpc = team_finder(by, [PC, PCB])

    others = [BM, "Torneo Promocional Amateur Zona B"] + FA
    rest = team_finder(by, others)
    away = {norm(n) for lg in others for n in by[lg].get("club_names") or []}

    def fcl(find, name):            # a clasico of a club playing in another league now counts the years both are here
        if lpf_tid and name in lpf_tid:
            return int(lpf_tid[name])
        return int((rest if norm(name) in away else find)(name))
    pn_cl = [(fcl(fpn, a), fcl(fpn, b)) for a, b in PN_CLASICOS]
    pc_cl = [(fcl(fpc, a), fcl(fpc, b)) for a, b in PC_CLASICOS]
    for cl in (pn_cl, pc_cl):
        if len({t for p in cl for t in p}) != len({x for p in (PN_CLASICOS if cl is pn_cl else PC_CLASICOS) for x in p}):
            raise SystemExit("interzonal: two clasico names give one club")
    team = lambda tid: ("team", tid)
    # one match a round, in date order: the first half's (the first named at home), then the same pairs the other
    # way round in the second half [adaptação: who is at home first]
    pairs = [(fpn(a), fpn(b)) for a, b in data["primera_nacional"]["interzonal"]]
    pn_ties = [(0, team(a), team(b)) for a, b in pairs] + [(1, team(b), team(a)) for a, b in pairs]
    # 25/12/2026: the C's zones are 2027's, its interzonal pairs are not out: the ones here only hold the places (three rounds and
    # the same the other way round), fl26swiss draws them from the first season (C_FROM)
    za, zb = ([fpc(x["nome"]) for x in data["primera_c"]["zonas"][z]] for z in ("Zona A", "Zona B"))
    pc_ties = [(r + h * 3, team((a, b)[h]), team((b, a)[h])) for h in (0, 1) for r in range(3)
               for i, a in enumerate(za) for b in [zb[(i + r) % len(zb)]]]
    return [
        dict(code="PN-IZ", name="Interzonal", host=PN, et=False, pens=False, tier=2, fill="03-20",
             rounds=[(1, 0, d, None) for d in PN_DAYS], names=["Data 7", "Data 25"],
             ties=pn_ties, rtie=[],
             izone=[PN, PNB], izdraw=(IZ_FROM, [PN, PNB], 1, pn_cl)),
        dict(code="PC-IZ", name="Interzonal", host=PC, et=False, pens=False, tier=4, fill="03-15",
             rounds=[(1, 0, PC_DAYS[f], None) for f in sorted(PC_DAYS)], names=["Data %d" % f for f in sorted(PC_DAYS)],
             ties=sorted(pc_ties, key=lambda t: t[0]), rtie=[],
             izone=[PC, PCB], izdraw=(C_FROM, [PC, PCB], 3, pc_cl)),
    ]
