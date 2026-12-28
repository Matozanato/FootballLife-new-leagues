"""(23/11/2026, the user: "participants and matches at the start of the season, as the game's other cups"): every
cup is filled on 02/01 (01/12/2026, the user: day 1 or 2) -- its clubs are known by then (the 2026 real ones; then last year's titles and table, and this
season's leagues after the New Year) -- so Competition Info shows its clubs and ties from the season's start.

Argentina's cups on Mod Studio 0.4.0 (lab, 23/11/2026; GUIA-ARGENTINA-FL27.md 3.8-3.9, D2): fl26swiss tcups.

- Copa Argentina: the game's own competition (comp 49, reg 59) played as a tcup in place -- its name, its emblem and
  the Libertadores' ARG 3 (`uefa 59 0 3 30`) stay. 64 clubs: the 30 of the LPF, 15 of the Primera Nacional, 10 of the
  Federal A, 5 of the B Metro and 4 of the C (the 2026 quotas). Who of each division: from 2027 by last season, as
  the AFA's Boletín Especial 6812 (prueba 7, ASC below; until prueba 6 the strongest squads of this season's leagues).
  Six rounds of one match; a level match goes straight to penalties (no extra time) [a confirmar]. Neutral ground in
  the real cup: here the first club named is at home [adaptacao]. The round of 64 pairs the LPF's strongest with the
  ascenso's weakest; the four strongest of the ascenso meet each other [adaptacao: the real draw goes by zones].
  From 2027 (prueba 5, the user) those are only the pots: the round is DRAWN every year from the career's seed (fl26swiss
  tcdraw): the seeds within their bands, the ascenso's rivals and its two ties by lot, the clasicos in opposite halves.
  the first season: the real draw (CA_START). Days: the round of 64 from 28/01 and the final on 02/12 (2026); the rounds between [a confirmar], on Wednesdays off
  the Libertadores' days.
- Supercopa Argentina: the game's own (comp 79, reg 92) in place. Last season's Copa winner v the Trofeo de Campeones'
  winner (the Trofeo's runner-up when one club won both; reg. LPF 2026 art. 29). One match, extra time and penalties,
  12/11. 2026: the real clubs (Independiente Rivadavia v Estudiantes).
- Supercopa Internacional (new competition): the Trofeo's winner (at home: the organiser's) v last season's champion
  of the Liga (the annual table's 1st; the 2nd when the Trofeo's winner is the champion; no relegated club: art. 30).
  One match, extra time and penalties, 26/09 (the 2026 date). 2026: the real clubs.
- Recopa de Campeones (new competition, art. 31): the winners of the Copa Argentina, the Supercopa Argentina and the
  Supercopa Internacional, a triangular of three matches (J1 SA v SI, J2 Copa v J1's loser, J3 Copa v J1's winner),
  a level match straight to penalties, 3/2/1/0 points (fl26swiss TC_F_TRI). Replacements as art. 31. Days: 17, 20 and
  24/06, between the Apertura and the Clausura [adaptacao]. The first season: the real clubs.
"""

PN, PNB = "Primera Nacional", "Primera Nacional Zona B"
BM = "Primera B Metropolitana (ARG)"
PC, PCB = "Primera C (ARG)", "Primera C (ARG) Zona B"
FA1, FA2, FA3, FA4 = "Torneo Federal A", "Torneo Federal A Zona 2", "Torneo Federal A Zona 3", "Torneo Federal A Zona 4"
F2A, F2B = "Torneo Federal A 2ª fase", "Torneo Federal A 2ª fase Zona B"            # fa.py: the 2nd phase's zones
RVA, RVB = "Torneo Federal A Reválida", "Torneo Federal A Reválida Zona B"          # fa.py: the Reválida's zones
PN8 = 1                                                                            # the tcbest table of the PN's 8ths


def Str(lg, k): return ("str", lg, k)
def Any(lg, k): return ("any", lg, k)       # prueba 7: last season's final table, wherever the club plays now
def Best(t, k): return ("best", t, k)       # prueba 7: the k-th of a tcbest table (the best 8th of the two zones)
def W(k, cup=None): return ("w", k, cup)
def Ls(k, cup=None): return ("l", k, cup)
def Kept(cup, runner): return ("kept", cup, runner)
def Alt(src): return ("alt", src)


# prueba 3 (09/12/2026, the user): from 2027 the bracket has seeds -- last season's annual table's 16 first, one in each pair
# of ties (the round of 32's), in the bracket's order: 1 and 2 in opposite halves, 1-4 in four quarters; they meet in the round
# of 16 at the earliest, each v the ascenso's weakest. The other 14 of the LPF (strongest squads) each v the ascenso too: no
# two of the LPF in the round of 64. The clasicos in opposite halves (fl26swiss tcderby; the 2026 real draw has them so)
SEEDS16 = [1, 16, 8, 9, 4, 13, 5, 12, 2, 15, 7, 10, 3, 14, 6, 11]
DERBIES = [("CA Boca Juniors", "CA River Plate"), ("Racing Club", "CA Independiente"), ("CA Rosario Central", "Newell's Old Boys"),
           ("Estudiantes de la Plata", "Gimnasia La Plata"), ("CA San Lorenzo", "CA Huracán"),
           ("Club Atlético Talleres", "Club Atlético Belgrano"), ("CA Banfield", "Club Atlético Lanús"),
           ("Club Atlético Unión", "Colón (ARG)"), ("Atlético Tucumán", "San Martín (T)"),
           ("Godoy Cruz", "Independiente Rivadavia")]


# prueba 7 (10/12/2026, the user: "que la clasificación a la Copa Argentina desde 2027 sea como la regla real (Boletín AFA
# 6812)"): every club by LAST season (AFA, Boletín Especial 6812, 05/01/2026: "los clubes integrantes de la Primera
# División Temporada 2026" and the ascenso's "temporada 2026"). The ascenso's 34:
#   Primera Nacional 15  the 7 first of each zone's final table and the best 8th of the two ("mayor cantidad de puntos,
#                        mejor diferencia de goles, mayor cantidad de goles a favor y, por último, sorteo": fl26swiss tcbest)
#   B Metro 5            its champion (the table's 1st), its 2nd promotion's winner (the Reducido) and the 3 first of the
#                        table besides them
#   Primera C 4          its champion (the final of the 1st promotion), its Reducido's winner and the best of each zone
#                        besides them ("los dos equipos mejor ubicados en cada una de las Zonas": one a zone, 4 in all)
#   Federal A 10         the AFA leaves them to the Consejo Federal; the user (10/12/2026): the 4 best of each zone of
#                        the 2nd phase and the best of each Reválida zone (its first stage)
# A club is taken wherever it plays now (fl26swiss TC_SRC_ANY): the Primera Nacional's promoted are among its 15, the
# LPF's relegated among the LPF's 30. The kept winners first (seed-marked: fl26swiss takes them before the tables), so a
# table's place passes over them ("exceptuados los antes mencionados"). the first season: the real draw (CA_START)
ASC = ([("seed", Kept("BM-RED", 0)), ("seed", Kept("PC-FIN", 0)), ("seed", Kept("PC-RED", 0))]
       + [Any(PN, k) for k in range(1, 8)] + [Any(PNB, k) for k in range(1, 8)] + [Best(PN8, 1)]
       + [Any(BM, k) for k in range(1, 5)] + [Any(PC, 1), Any(PCB, 1)]
       + [Any(F2A, k) for k in range(1, 5)] + [Any(F2B, k) for k in range(1, 5)] + [Any(RVA, 1), Any(RVB, 1)])
TCBEST = [(PN8, 8, [PN, PNB])]                     # sline fl26_swiss_tcbest: the 8ths of the Primera Nacional's zones


def _copa():
    asc = ASC
    assert len(asc) == 34
    ties = []
    for s in SEEDS16:                                     # a pair of ties: the seed's, then the other
        ties.append((0, ("seed", Any("LPF", s)), asc[34 - s]))                         # seed s v an ascenso club
        if s <= 2:
            ties.append((0, asc[s - 1], asc[4 - s]))                                  # two of the ascenso
        else:
            u = 17 - s                                                                # the rest of the LPF: its 17th-30th
            ties.append((0, Any("LPF", 16 + u), asc[18 - u]))
    first, n = 0, 32
    for r in range(1, 6):                                 # the bracket: the winners of ties 2i and 2i+1
        ties += [(r, W(first + 2 * i), W(first + 2 * i + 1)) for i in range(n // 2)]
        first += n
        n //= 2
    assert len(ties) == 63
    return dict(code="CA", name="Copa Argentina", host="LPF", own=(49, 59), y1=(2026, CA_START), et=False, pens=True, tier=1, fill="01-04",
                # prueba 4 (09/12/2026, in-game log of test 3): drawn on 02/01 (day 1) it came before fl26join's New Year pass and took
                # last season's LPF and Primera Nacional; 04/01 (day 3, as in pruebas 1-2) has this season's leagues
                pkonly=True,   # lab: a level tie goes straight to penalties, no extra time (as tested in game): sline fl26_swiss_tcpk
                # prueba 3 (09/12/2026, the user: 2-3 days between a club's matches): Wednesdays 4+ days from every
                # Libertadores / Sudamericana day and 3+ from the LPF's Saturdays (were 08/04, 09/09, 14/10: the eve of a cup)
                rounds=[(1, 0, "01-28", None), (1, 0, "04-22", None), (1, 0, "07-15", None), (1, 0, "09-30", None),      # 30/09: the game's Libertadores quarter-finals are on 23/09
                        (1, 0, "10-07", None), (1, 0, "12-02", None)],
                names=["32avos de final", "16avos de final", "Oitavas de final", "Quartas de final", "Semifinais",
                       "Final"], ties=ties, rtie=[], derbies=DERBIES,
                # prueba 5 (09/12/2026, the user): from 2027 the first round DRAWN (fl26swiss tcdraw), the ties above being its pots:
                # role 1-16 the seed of that rank (its band's places), 0x40 another of the LPF, 0x80 two of the ascenso
                draw=(2027, [r for s in SEEDS16 for r in (s, 0x80 if s <= 2 else 0x40)]))


CA_FINAL = 62

# the first season's cups are the real 2027 ones (22/12/2026, the user), played in the career's 2026; from its second season
# the criteria above. Copa Argentina 2027: the draw's 32 ties (datos-reales-2027/copa-argentina-2027-32avos.txt), the first
# named at home, in the bracket's order (La Nación, UNO Santa Fe and es.wikipedia agree): 1-2, 3-4 ... meet in the round of 32.
# Names: the world's clubs (the build's, the game's for the LPF)
CA_START = [("CA San Lorenzo", "Kimberley"), ("Instituto AC Córdoba", "Deportivo Morón"),
            ("CA Vélez Sarsfield", "San Martín (F)"), ("CA Rosario Central", "Douglas Haig"),
            ("Club Atlético Lanús", "Olimpo"), ("Defensa y Justicia", "Colón"),
            ("Deportivo Riestra", "Gimnasia y Esgrima (J)"), ("CA Platense", "Berazategui"),
            ("Racing Club", "Cipolletti"), ("Gimnasia de Mendoza", "Ferrocarril Midland"),
            ("CA Sarmiento", "Deportivo Maipú"), ("Gimnasia La Plata", "Excursionistas"),
            ("Club Atlético Belgrano", "Sacachispas"), ("Club Atlético Unión", "Temperley"),
            ("Central Córdoba SDE", "Camioneros"), ("CA River Plate", "Sol de América (F)"),
            ("CA Boca Juniors", "Atenas (RC)"), ("Atlético Tucumán", "Ciudad de Bolívar"),
            ("Godoy Cruz", "Colegiales"), ("Club Atlético Talleres", "Luján"),
            ("Estudiantes de la Plata", "Arsenal Fútbol Club de Sarandí"), ("CA Aldosivi", "Almirante Brown"),
            ("Independiente Rivadavia", "Tristán Suárez"), ("CA Independiente", "Defensores de Belgrano (VR)"),
            ("Argentinos Juniors", "Club Sportivo Italiano"), ("CA Barracas Central", "Atlanta"),
            ("Deportivo Madryn", "Gimnasia y Tiro (S)"), ("CA Banfield", "Club Atlético Talleres de Reme"),
            ("Newell's Old Boys", "Cañuelas"), ("Club Atlético Tigre", "Alvarado"),
            ("Estudiantes de Río Cuarto", "Ferro Carril Oeste"), ("CA Huracán", "Gimnasia y Esgrima (C)")]
# Supercopa Argentina 2027: Boca (Copa Argentina 2026) v River (Trofeo de Campeones 2026). Supercopa Internacional 2027: River
# (the Trofeo) v Boca (the 2026 annual table's 1st). [a confirmar: derived from the winners, not announced yet]

CUPS = [
    _copa(),
    dict(code="SA", name="Supercopa Argentina", host="LPF", own=(79, 92), et=True, pens=True, tier=1, fill="01-02", item="Final",
         y1=(2026, [("CA Boca Juniors", "CA River Plate")]), rounds=[(1, 0, "11-12", None)], names=["Final"],
         ties=[(0, Kept("CA", 0), Alt(W(0, "LPF-TC")))], rtie=[]),
    dict(code="SI", name="Supercopa Internacional", host="LPF", own=True, logo="supercopa_internacional.png", et=True, pens=True, tier=1, fill="01-02", item="Final",
         y1=(2026, [("CA River Plate", "CA Boca Juniors")]), rounds=[(1, 0, "09-26", None)], names=["Final"],
         ties=[(0, W(0, "LPF-TC"), ("prev", "LPF", 1))], rtie=[]),
    dict(code="RC", name="Recopa de Campeones", host="LPF", own=True, logo="recopa_ai.png", et=False, pens=True, tier=1, fill="01-02", item="Jogos",
         # 25/12/2026 (the user): from the first season. The real first edition: Estudiantes v Rosario Central, then Boca v the
         # loser and Boca v the winner (Urgente24 04/12/2026), put off from January to between the Apertura and the Clausura
         # (La Voz del Chaco 10/12/2026): its days there, every season [adaptação: the new days are not out]
         y1=(2026, [("Estudiantes de la Plata", "CA Rosario Central"), ("CA Boca Juniors", Ls(0)), ("CA Boca Juniors", W(0))]),
         flags=4, rounds=[(1, 0, "06-17", None), (1, 0, "06-20", None), (1, 0, "06-24", None)],   # not 13/06: the Libertadores' round of 16
         names=["1º jogo", "2º jogo", "3º jogo"],
         ties=[(0, ("cond", 4, 0), ("cond", 5, 0)), (1, ("cond", 6, 0), Ls(0)), (2, ("cond", 6, 0), W(0))],
         groups=[[Kept("CA", 0), Kept("SA", 0), Kept("SA", 1), Kept("SI", 0), Kept("SI", 1), Kept("CA", 1)]], rtie=[]),
]
