"""Argentina's own rules (Mod Studio, FL 2027): what a recipe with "country_rules": ["argentina"] gets after the
build has written the world's tables and its world file -- leaguebuilder.build() calls apply(pl, root, base, log).
Formats, sources and decisions: docs/developers/fork/argentina.md.

1. The zones: `lphase <host> <zone> 3`, `lpname <zone> Zona X` (Competition Info: one item, L1/R1 between zones);
   each zone set split again in even parts every New Year (`jline fl26_join_rzones`).
2. The knockouts (fl26swiss tcup): one competition and one regulation each (a copy of the Libertadores qualifying
   round, extra time / penalties as the rule says), behind an item of their league's popup (`lphase <host> <reg> 1`,
   `lpname`), filled from the tables: `sline fl26_swiss_tcup ...`. The Primera Nacional, the B Metro, the C, the
   Promocional, the Federal A (its phases: `sline fl26_swiss_mphase`), the Interior, the Regional's eight regions, the
   interzonal matches, the promotions, the LPF (Apertura / Clausura halves, play-offs, Trofeo de Campeones, clasicos).
3. The cups (copas.py): the Copa Argentina and the Supercopa Argentina played as tcups on the game's own competitions,
   the Supercopa Internacional and the Recopa de Campeones as new ones; the 2026 editions with their real clubs.
4. The New Year (fl26join's regional pyramid mover): tiers, homes by filiation and region, the knockouts' results,
   promedios, the Interior asleep in 2026, the Federal A's mid-season leagues.
5. Competition Info: the Regional's eight regions behind one entry (`sline fl26_swiss_lvmenu`); Select Team: folders
   inside Argentina (`confsub`, `confsubnames`, fl26confgroups); the competitions' emblems (data/logos)."""
import collections, contextlib, datetime, io, json, os, re, unicodedata
import leaguebuilder as B
import mkleague as M
import mkeuropo as E

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

PN, PNB = "Primera Nacional", "Primera Nacional Zona B"
BM = "Primera B Metropolitana (ARG)"
PC, PCB = "Primera C (ARG)", "Primera C (ARG) Zona B"
PR, PRB = "Torneo Promocional Amateur", "Torneo Promocional Amateur Zona B"
FA = "Torneo Federal A"
TI = "Torneo Argentino del Interior"
LPF = 30
SEED = 0x08000000
BIT_AWAY, BIT_ET, BIT_PENS = 24, 25, 27
# lab 02/12/2026: the names of the rounds, pages and items (lpname lines) in Spanish, as in the world tested in game;
# SPANISH = False keeps the Portuguese ones of this module. Replaced in this order, as parts of the names.
SPANISH = True
ES = [("Oitavas de final", "Octavos de final"), ("Quartas de final", "Cuartos de final"), ("Semifinais", "Semifinales"),
      ("Desempate dos vices", "Desempate de subcampeones"), ("Mata-mata regional", "Eliminatoria regional"),
      ("ª rodada", "ª ronda"), ("Promoção com o ", "Promoción con el "), ("Promoção com a ", "Promoción con la "),
      ("Promoção", "Promoción"), ("Repescagem", "Repechaje"), ("Final do 1º acesso", "Final por el primer ascenso"),
      ("Final do acesso", "Final por el ascenso"), ("Desfiliação", "Desafiliación"), ("Final do Reducido", "Final del Reducido"),
      ("Final da Reválida", "Final de la Reválida"), ("º jogo", "º partido"), ("Jogos", "Partidos"), ("Chave", "Cuadro"),
      ("Clássicos", "Clásicos"), (" Data ", " Fecha ")]


def spanish(line):
    for a, b in ES:
        line = line.replace(a, b)
    return line


def wd(mmdd):
    """a "MM-DD" of 2026 as the world file's day -- prueba 4 (09/12/2026, the user): the other countries' days (Uruguay,
    Paraguay, Peru, Chile, Colombia, Ecuador, Venezuela, Bolivia: their cups, phases and Colombia's league dates) were
    the year's day + 1, 2 days after the date written; now the game's day, as gd.  Never before day 3 (04/01): fl26join's
    New Year pass comes after our hook of day 1 (in-game log of test 3), and a cup filled before it takes last season's leagues --
    the supercopas' fills of 02/01 stay on day 3, as they were"""
    return max(gd(mmdd), 3)


def gd(mmdd):
    """prueba 3 (09/12/2026, in game: the Copa Argentina's round of 08/04 played on Friday 10/04): the game's day is the
    year's day from 0 (1 January = 0; the trace's "day 48" is Wed 18.02.2026); wd was that + 2 until prueba 4"""
    m, d = (int(x) for x in mmdd.split("-"))
    return datetime.date(2026, m, d).timetuple().tm_yday - 1


def norm(s):
    s = re.sub(r"\s*\(ARG\)\s*$", "", s or "")           # a club or league named for the world of all the countries ("Quilmes (ARG)")
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower())


# ---- the knockouts (sources: ("t", league, pos), ("b", league, k from the bottom), ("w"|"l", tie[, cup code]),
#      ("seed", source) a forced top seed of a reseeded round). Rounds: (legs, reseed, day1, day2).
def T(lg, pos): return ("t", lg, pos)
def Bt(lg, k): return ("b", lg, k)
def Wn(k, cup=None): return ("w", k, cup)
def Ls(k, cup=None): return ("l", k, cup)
def S(src): return ("seed", src)


BASE_CUPS = [
    # Primera Nacional (3.2): the final of the 1st promotion, the Reducido (no extra time, a level tie to the better
    # placed), the Reducido's final (penalties). Dates: GUIA 3.2 (31/10 .. 12/12); the order of the final and the
    # 2nd phase [adaptação]: the final's loser enters the 2nd phase, so the final comes first.
    dict(code="PN-FIN", name="Final do 1º acesso", host=PN, et=True, pens=True, tier=2, fill="10-25",
         rounds=[(1, 0, "11-08", None)], names=["Final"],
         ties=[(0, T(PN, 1), T(PNB, 1))], rtie=[(0, 1, 0)]),
    dict(code="PN-RED", name="Reducido", host=PN, et=False, pens=False, tier=2, fill="10-25",
         rounds=[(1, 0, "10-31", None), (2, 1, "11-14", "11-21"), (2, 1, "11-28", "12-05")],
         names=["1ª fase", "2ª fase", "Semifinais"],
         ties=[(0, T(PN, 2), T(PNB, 8)), (0, T(PNB, 2), T(PN, 8)), (0, T(PN, 3), T(PNB, 7)), (0, T(PNB, 3), T(PN, 7)),
               (0, T(PN, 4), T(PNB, 6)), (0, T(PNB, 4), T(PN, 6)), (0, T(PN, 5), T(PNB, 5)),
               (1, Wn(0), Wn(1)), (1, Wn(2), Wn(3)), (1, Wn(4), Wn(5)), (1, Wn(6), S(Ls(0, "PN-FIN"))),
               (2, Wn(7), Wn(8)), (2, Wn(9), Wn(10))], rtie=[]),
    dict(code="PN-RFIN", page_of="PN-RED", name="Final do Reducido", host=PN, et=False, pens=True, tier=2, fill="12-06",
         rounds=[(2, 1, "12-09", "12-13")], names=["Final"],
         ties=[(0, Wn(11, "PN-RED"), Wn(12, "PN-RED"))], rtie=[(0, 1, 0)]),
    # Primera B Metropolitana (3.3): the 2nd to the 9th, reseeded 1..8 by the table each round; penalties
    dict(code="BM-RED", name="Reducido", host=BM, et=False, pens=True, tier=3, fill="11-01",
         rounds=[(2, 1, "11-07", "11-14"), (2, 1, "11-21", "11-28"), (2, 1, "12-05", "12-12")],
         names=["Quartas de final", "Semifinais", "Final"],
         ties=[(0, T(BM, 2), T(BM, 3)), (0, T(BM, 4), T(BM, 5)), (0, T(BM, 6), T(BM, 7)), (0, T(BM, 8), T(BM, 9)),
               (1, Wn(0), Wn(1)), (1, Wn(2), Wn(3)), (2, Wn(4), Wn(5))], rtie=[(6, 2, 0)]),
    # Primera C (3.5): final (the second leg at the better's: a reseeded round of two), Reducido of 12 + the final's
    # loser in the semi-finals, the desafiliación (the two last, one match, neutral), the promotion v the Promocional
    dict(code="PC-FIN", name="Final do 1º acesso", host=PC, et=False, pens=True, tier=4, fill="10-11",
         rounds=[(2, 1, "10-17", "10-24")], names=["Final"],
         ties=[(0, T(PC, 1), T(PCB, 1))], rtie=[(0, 3, 0)]),
    dict(code="PC-RED", name="Reducido", host=PC, et=False, pens=True, tier=4, fill="10-11",
         rounds=[(2, 0, "10-17", "10-24"), (2, 1, "10-31", "11-07"), (2, 1, "11-14", "11-21"), (2, 1, "11-28", "12-05")],
         names=["1ª fase", "2ª fase", "Semifinais", "Final"],
         ties=[(0, T(PC, 2), T(PCB, 7)), (0, T(PCB, 2), T(PC, 7)), (0, T(PC, 3), T(PCB, 6)), (0, T(PCB, 3), T(PC, 6)),
               (0, T(PC, 4), T(PCB, 5)), (0, T(PCB, 4), T(PC, 5)),
               (1, Wn(0), Wn(1)), (1, Wn(2), Wn(3)), (1, Wn(4), Wn(5)),
               (2, Wn(6), Wn(7)), (2, Wn(8), S(Ls(0, "PC-FIN"))),
               (3, Wn(9), Wn(10))], rtie=[(11, 3, 0)]),
    dict(code="PC-DES", name="Desfiliação", host=PC, et=True, pens=True, tier=4, fill="10-11",
         rounds=[(1, 0, "10-24", None)], names=["Desfiliação"],           # the day [a confirmar]
         ties=[(0, Bt(PC, 1), Bt(PCB, 1))], rtie=[(0, 0, 5)]),
    # Promocional (3.7): final (two legs) and Reducido (the 2nd to the 4th + the final's loser in the semi-finals);
    # the key and the days [a confirmar] (only the AFA rules of 2025)
    dict(code="PR-FIN", name="Final do acesso", host=PR, et=False, pens=True, tier=5, fill="10-04",
         rounds=[(2, 1, "10-10", "10-17")], names=["Final"],
         ties=[(0, T(PR, 1), T(PRB, 1))], rtie=[(0, 4, 0)]),
    dict(code="PR-RED", name="Reducido", host=PR, et=False, pens=True, tier=5, fill="10-04",
         rounds=[(2, 0, "10-10", "10-17"), (2, 1, "10-24", "10-31"), (2, 1, "11-07", "11-14")],
         names=["1ª fase", "Semifinais", "Final"],
         ties=[(0, T(PR, 2), T(PRB, 4)), (0, T(PRB, 2), T(PR, 4)), (0, T(PR, 3), T(PRB, 3)),
               (1, Wn(0), Wn(1)), (1, Wn(2), S(Ls(0, "PR-FIN"))), (2, Wn(3), Wn(4))], rtie=[]),
    # the promotion: the desafiliación's winner (the C's, at home in the second leg; level: it stays) v the
    # Promocional's Reducido winner. Days [a confirmar]
    dict(code="PC-PRO", name="Promoção", host=PC, et=False, pens=False, tier=4, fill="11-15",
         rounds=[(2, 0, "11-21", "11-28")], names=["Promoção"],
         ties=[(0, Wn(0, "PC-DES"), Wn(5, "PR-RED"))], rtie=[(0, 4, 5)]),
]

# the Interior's zones: two regions each [adaptação, 19/11 the sources give no pairs]
INTERIOR_PAIRS = [("Norte", "Litoral Norte"), ("Centro", "Cuyo"), ("Litoral Sur", "Bonaerense Pampeana Norte"),
                  ("Bonaerense Pampeana Sur", "Patagónica")]
SHORT = {"Bonaerense Pampeana Norte": "Pampeana Norte", "Bonaerense Pampeana Sur": "Pampeana Sur"}




# the 2027 promotions (La Gaceta 22/10/2026, Jujuy al Momento 26/10/2026; the representatives: 21/11/2026 the user,
# "vamos do seu critério": the losers of the access finals): two legs, the lower club at home first, a level aggregate
# keeps the upper club (TC_F_BETTER, no extra time, no penalties). From the first season, which has the 2027 clubs and rules.
# 25/12/2026 (the user, after a New Year in game; Dec. 2026's press): each zone's 16th -- the 3rd from the bottom, over the two
# relegated -- v a rival by its filiation, direct: the B Metro, indirect: the Federal A ("rival": fl26swiss fil_rival, group 0).
# The rivals: the loser of the B's Reducido final and of the Reválida's; when both 16ths are of one filiation, the second plays the
# best of that Reducido's (Reválida's) beaten semi-finalists [adaptação: no rule out for that case]
PM_GROUP = [Bt(PN, 3), Bt(PNB, 3), Ls(6, "BM-RED"), ("camp", "BM-RED", 3), Ls(0, "FA-REVF"), ("camp", "FA-REV", 3)]
PROMOS = [
    dict(code="PM-PNBM", name="Promoción Zona A", host=PN, et=False, pens=False, tier=2, fill="12-14",
         rounds=[(2, 0, "12-16", "12-20")], names=["Promoción"], groups=[PM_GROUP],
         ties=[(0, Bt(PN, 3), ("rival", 0))], rtie=[(0, 2, 3)]),
    dict(code="PM-PNFA", name="Promoción Zona B", host=PN, et=False, pens=False, tier=2, fill="12-14",
         rounds=[(2, 0, "12-16", "12-20")], names=["Promoción"], groups=[PM_GROUP],
         ties=[(0, Bt(PNB, 3), ("rival", 1))], rtie=[(0, 2, 3)]),
    dict(code="PM-BMC", name="Promoção com a Primera C", host=BM, et=False, pens=False, tier=3, fill="12-14",
         rounds=[(2, 0, "12-16", "12-20")], names=["Promoção"],
         ties=[(0, Bt(BM, 3), Ls(11, "PC-RED"))], rtie=[(0, 3, 4)]),
]


# lab 23/11/2026: the Copa Sudamericana of Mod Studio (ccup 9, the recipe's game_europe 30: 1-6) fills its 32 from the
# game's leagues after ours -- the LPF's 7th to the 13th too: 13 Argentine clubs. As the real cup: six of Argentina and
# six of Brazil; the rest from Chile and Colombia, the world's only other South American leagues [adaptacao: the real
# group stage has four of each other country, through the first stage]. The pots (8 entries each) stay as built.
SUD_KEEP = {30: 6, 29: 12}          # league reg -> its last place kept
SUD_MORE = (67, 168)                # Chile, Colombia: the next places, alternately
# 08/12/2026 (the CONMEBOL world, Part 2 -- the user: "lugares de Libertadores y Sudamericana desde mi formato, con la regla de
# 2028 de la prueba17, sin agregar lugares de más"): the LPF's places the recipe gives the modern cups keep their count, only
# their ranks change. fl26swiss takes, from a place's rank down, the first club with no Libertadores place (lpre_fill: a
# Libertadores phase skips the clubs reserved for it; the modern Sudamericana's ccup_fill skips lib_taken and the
# qualifying's clubs), so
#   - the qualifying (phase 2, the lpre with feed=8; classic: uefa <LPF> <rank> 4 0): from the annual table's 3rd: a 3rd
#     with a place gives it to the 4th, and so on;
#   - the Sudamericana: from the 4th -- the next six of the annual table with no Libertadores place.
# 25/12/2026: until then the 9th and the 3rd (prueba17), a rule the clubs voted down ("va a seguir el formato que teniamos":
# Infobae 29/10/2026, La Gaceta)
LIBQ_FROM, SUD_FROM = 3, 4
LIB_KO = 10                     # the Libertadores' knockout


def lpf_ranks(line, first, lpf):
    """(line, n): the LPF's ranked places of a ccup / lpre line's entry= renumbered first, first + 1, ... in their order
    (a cup winner's 0 and the special ranks 249-255 left alone); n of them"""
    m = re.search(r"entry=([0-9:,]+)", line)
    if not m:
        return line, 0
    out, k = [], 0
    for e in m.group(1).split(","):
        a, _, b = e.partition(":")
        if a.isdigit() and b.isdigit() and int(a) == lpf and 1 <= int(b) < 249:
            e = "%d:%d" % (lpf, first + k)
            k += 1
        out.append(e)
    return line[:m.start(1)] + ",".join(out) + line[m.end(1):], k


def own_regional_lines(seen, pending, merge_regional):
    """22/12/2026: the world-file lines of fl26join's regional mover that a world without
    the earlier countries' rules (Uruguay's, #178, write `jline fl26_join_regional` and `jline fl26_join_rflags`
    first) does not have, so the Argentine pyramid's go on their own lines instead of being merged into those.
    seen: what the merge found ("regional", "rflags"); pending: the Argentine lists; merge_regional: andeskit's
    (Kit.merge_regional). Until now such a world stopped the Build ("Uruguay's rules first")."""
    out = []
    if "regional" not in seen:
        out.append("jline fl26_join_regional " + " ".join(str(x) for x in merge_regional([0, 0, 0, 0, 0], pending["regional"])))
    if "rflags" not in seen and pending.get("rflags"):
        out.append("jline fl26_join_rflags " + " ".join(str(x) for x in pending["rflags"]))
    return out


def modern_suda(line):
    """the modern Copa Sudamericana's ccup line: 8 groups, the Libertadores phase 3's losers in it (fl26swiss modern_suda_ccup)"""
    m = re.search(r"entry=([0-9:,]+)", line)
    return line.startswith("ccup ") and " groups=8 " in line + " " and bool(m) and "8:255" in m.group(1).split(",")


def sud_holder(line, tid):
    """the first season's champion of the Copa Sudamericana, on the knockout regulation (ko=) of this world's own ccup line"""
    from . import lpf
    return "sline fl26_swiss_fholder %s %d %d" % (re.search(r"\sko=(\d+)", line).group(1), lpf.FIRST_YEAR, tid)


def sud_field(line):
    if not line.startswith("ccup ") or "name=Copa Sudamericana" not in line:
        return line
    m = re.search(r"entry=([0-9:,]+)", line)
    ent = [tuple(int(x) for x in e.split(":")) for e in m.group(1).split(",")]
    nxt = {r: max([k for rr, k in ent if rr == r and k <= SUD_KEEP.get(rr, 99)] or [0]) for r in SUD_MORE}
    out, turn = [], 0
    for r, k in ent:
        if r in SUD_KEEP and k > SUD_KEEP[r]:
            r2 = SUD_MORE[turn % len(SUD_MORE)]; turn += 1
            nxt[r2] += 1
            r, k = r2, nxt[r2]
        out.append("%d:%d" % (r, k))
    return line[:m.start(1)] + ",".join(out) + line[m.end(1):]


def apply(pl, root, base, log=print):
    """the rules on a world just built: its tables (root/common/etc/pesdb) and its world file (root/fl26world.txt)"""
    from . import regional, ti, fa, copas, iz, lpf
    CUPS = [dict(c) for c in BASE_CUPS] + regional.cups() + [dict(c) for c in ti.CUPS] + [dict(c) for c in fa.CUPS] \
        + [dict(c) for c in copas.CUPS]
    by = {L["name"]: L for L in pl["leagues"]}
    data = json.load(open(os.path.join(HERE, "argentina2027.json"), encoding="utf-8"))
    db = os.path.join(root, "common", "etc", "pesdb")
    comp, regs, ents = (M.load(db, n) for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"))
    rows = [regs[i * M.REG:(i + 1) * M.REG] for i in range(len(regs) // M.REG)]
    crow = [comp[i * M.COMP:(i + 1) * M.COMP] for i in range(len(comp) // M.COMP)]
    # run again: the knockouts of a run before (codes FL_ARG_...) go first, so they are not added twice
    ours = {M.comp_cid(x) for x in crow if M.code_of(x).startswith("FL_ARG_")}
    if ours:
        crow = [x for x in crow if M.comp_cid(x) not in ours]
        rows = [x for x in rows if M.reg_cid(x) not in ours]
        comp, regs = bytearray(b"".join(crow)), bytearray(b"".join(rows))
        log("a run before: %d knockout competition(s) taken out first" % len(ours))
    used_r = {int.from_bytes(x[M.R_ID:M.R_ID + 2], "little") for x in rows}
    used_c = {M.comp_cid(x) for x in crow}
    import idpin   # prueba 5 (09/12/2026): a competition keeps the ids its code had (the recipe's id_pin)
    pin = idpin.Pin(pl, used_r, used_c, max(L["cid"] for L in pl["leagues"]))
    free_r, free_c = pin.free_r, pin.free_c
    src = next(x for x in rows if int.from_bytes(x[M.R_ID:M.R_ID + 2], "little") == E.LIB_QUAL)
    libc = next(x for x in crow if M.comp_cid(x) == E.LIB_CID)
    lines = []
    pending = {}      # the lists merged into the earlier countries' lines at the end

    # ---- 0. the first season's clubs of the LPF (lpf.START_SWAPS: the 2027 promoted and relegated)
    ents, gnames = bytearray(ents), {}
    for d in (db, base):
        for tid, (nm, _ab) in B.game_clubs(d).items():
            gnames.setdefault(tid, nm)
    lpf.start_swaps(by, ents, gnames, log)

    # ---- 1. the zones
    zone_of = {}
    for n, L in by.items():
        m = re.match(r"^(.*) Zona (\S+)$", n)
        if not m or m.group(1) not in by or L.get("country") != by[PN].get("country") or by[m.group(1)].get("country") != L.get("country"):
            continue                       # 30/11/2026: Argentina's own zones only (the names are the whole world's)
        host = by[m.group(1)]
        zone_of[L["rid"]] = (host["rid"], m.group(2))
    hosts = {h for h, _z in zone_of.values()}
    for r, (h, z) in sorted(zone_of.items()):
        lines.append("lphase %d %d 3" % (h, r))
        lines.append("lpname %d Zona %s" % (r, z))
    for h in sorted(hosts):
        second = [z for r, (hh, z) in zone_of.items() if hh == h]
        lines.append("lpname %d Zona %s" % (h, "A" if any(z.isalpha() for z in second) else "1"))
    # lab 22/11/2026: zones split again in even parts each New Year (fl26join rz_balance): the Interior and each region
    # of the Regional -- the Regional's 190 ended 2027 with one club and stopped the pyramid
    name_of = {L["rid"]: n for n, L in by.items()}
    sets = [h for h in sorted(hosts) if name_of.get(h, "").startswith(("Regional ", "Torneo Argentino del Interior"))
            or name_of.get(h, "") in (PN, PC, PR, FA)]   # 30/11/2026: the two zones of the Primera Nacional, the Primera C and the Promocional too
    # (the B Metro's relegated all fell into the C's Zona A: 17 and 11 by 2028); lab 02/12/2026 (in-game log of test 12, the user's OK):
    # the Federal A too, its clubs by distance (jline fl26_join_rzgeo below)
    rz, fit = [0], []
    for h in sets:
        # lab 03/12/2026: in the zones' order (rzfit merges a zone into its neighbour by number; the Litoral Norte's
        # Zona 2 has the highest reg)
        zs = [h] + sorted((r for r, (hh, _z) in zone_of.items() if hh == h),
                          key=lambda r: (int(zone_of[r][1]) if zone_of[r][1].isdigit() else 999, zone_of[r][1], r))
        reg_set = name_of.get(h, "").startswith("Regional ")
        # 02/12/2026 (SF4): the Litoral Sur's Santa Fe zones (1-4, the leagues' champions) kept even among themselves, apart from Entre
        # Rios's (5-7) -- one set of 7 sent the Santa Fe champions to Entre Rios's zones (2027: the Interprovincial's, Totorense's, Verense's)
        sf_z = [by[regional.zone_name("Litoral Sur", "Zona %d" % z)]["rid"] for z in range(1, 5) if regional.zone_name("Litoral Sur", "Zona %d" % z) in by]
        if name_of.get(h) == regional.zone_name("Litoral Sur", "Zona 1") and len(sf_z) == 4 and any(n in by for n in __import__("argentina.santafe", fromlist=["LIGAS"]).LIGAS):
            for part in (sf_z, [r for r in zs if r not in sf_z]):
                if len(part) > 1:
                    rz += [len(part)] + part; rz[0] += 1
                    if reg_set and part is not sf_z:   # 08/12/2026: rzfit for Entre Rios's zones; Santa Fe's keep nissin's champions' zones
                        fit.append(part[0])
            continue
        rz += [len(zs)] + zs; rz[0] += 1
        if reg_set:
            fit.append(h)
    pending["rzones"] = rz
    # lab 03/12/2026 (the user, item 5: "zonas de 4 a 6"): from the season 2027 each region of the Regional in zones of
    # 4-6 clubs, as many as its clubs fill, the others left with no clubs that season (fl26join rz_fit) -- a set is named by
    # its first zone (with Santa Fe, the Litoral Sur's Entre Rios part only)
    lines.append("jline fl26_join_rzfit %d %d %d %d %s" % (regional.FIT_FROM, regional.FIT_MIN, regional.FIT_MAX, len(fit),
                                                         " ".join(str(x) for x in fit)))

    # ---- 2. the knockouts (and the interzonal matches, whose pairs are team ids of this build)
    lpf_ids = [int.from_bytes(ents[i * M.ENT:i * M.ENT + 4], "little") for i in range(len(ents) // M.ENT)
               if M.ent_cid(ents[i * M.ENT:(i + 1) * M.ENT]) == 22]
    lpf_tid = {gnames.get(t): t for t in lpf_ids}
    cl = [(0, ("team", lpf_tid[lpf.GAME_NAME[b]]), ("team", lpf_tid[lpf.GAME_NAME[a]])) for a, b in lpf.PAIRS]
    clasicos = dict(code="LPF-CL", name="Clássicos", host="LPF", logo="LPF.png", et=False, pens=False, tier=1, fill="10-25",
                    rounds=[(1, 0, lpf.CLAUSURA[-1], None)], names=["Clássicos"], ties=cl, rtie=[], izone=["LPF"])
    CUPS[:] = [c for c in CUPS if not c.get("izone") and not c["code"].startswith("PM-") and not c["code"].startswith("LPF-")]         + iz.cups(by, {k: v2 for k, v in lpf.GAME_NAME.items() for v2 in [lpf_tid.get(v)] if v2}) + PROMOS + lpf.CUPS + [clasicos]
    rid_of = {}
    new_c, new_r = bytearray(), bytearray()
    by["LPF"] = {"name": "Liga Profesional", "rid": LPF, "cid": 22, "region": -1, "slot": 255}   # the game's league (reg 30, comp 22)
    regs = bytearray(regs)
    own_cids = set()
    for c in CUPS:
        host = by[c["host"]]
        if isinstance(c.get("own"), tuple):     # lab 23/11/2026: the game's cup, its regulation made a tcup in place
            cid, r = c["own"]
            at = next(i for i in range(len(regs) // M.REG) if int.from_bytes(regs[i * M.REG + M.R_ID:i * M.REG + M.R_ID + 2], "little") == r)
            old = bytes(regs[at * M.REG:(at + 1) * M.REG])
            g = bytearray(src)
            g[M.R_ID:M.R_ID + 2] = r.to_bytes(2, "little")
            M.set_reg_cid(g, cid)
            for k in range(M.NAME_SLOTS):        # its names as the game has them
                o = M.name_at(k)
                n = M.R_CID_HI - o if M.CID_WIDE and k == M.NAME_SLOTS - 1 else M.NAME_SLOT
                g[o:o + n] = old[o:o + n]
            g[M.R_TEAMS] &= ~0x3f
            v = int.from_bytes(g[0x10:0x14], "little") & ~((1 << BIT_AWAY) | (1 << BIT_ET) | (1 << BIT_PENS))
            v |= (1 << BIT_ET if c["et"] else 0) | (1 << BIT_PENS if c["pens"] else 0)
            g[0x10:0x14] = v.to_bytes(4, "little")
            regs[at * M.REG:(at + 1) * M.REG] = g
            ci = next(i for i in range(len(comp) // M.COMP) if M.comp_cid(comp[i * M.COMP:(i + 1) * M.COMP]) == cid)
            comp = bytearray(comp)
            comp[ci * M.COMP + 6] = (libc[6] & ~7) | (comp[ci * M.COMP + 6] & 7)   # a knockout's kind, as our tcups' (the super cup's was 0x04)
            own_cids.add(cid)
            rid_of[c["code"]] = r
            c["cid"], c["rid"] = cid, r
            continue
        cid, r = pin.take("FL_ARG_" + c["code"].replace("-", ""))
        hc = next(x for x in crow if M.comp_cid(x) == host["cid"])
        row = bytearray(libc)
        M.set_comp_cid(row, cid)
        M.put(row, M.CODE_OFF, "FL_ARG_" + c["code"].replace("-", ""), M.COMP - M.CODE_OFF)
        row[M.REGION_OFF] = hc[M.REGION_OFF]
        row[6] = (row[6] & ~7) | (hc[6] & 7)
        g = bytearray(src)
        g[M.R_ID:M.R_ID + 2] = r.to_bytes(2, "little")
        M.set_reg_cid(g, cid)
        # 25/12/2026: a competition without an emblem shows its name in the list, and one of 42 bytes came out blank (40 did not)
        nm = c["name"] if c.get("own") else "%s - %s" % (host["name"], c["name"])
        M.put_names(g, 0, spanish(nm).replace("por el primer ascenso", "por el ascenso") if SPANISH else nm)   # a competition of its own: its name alone
        g[M.R_TEAMS] &= ~0x3f
        v = int.from_bytes(g[0x10:0x14], "little") & ~((1 << BIT_AWAY) | (1 << BIT_ET) | (1 << BIT_PENS))
        v |= (1 << BIT_ET if c["et"] else 0) | (1 << BIT_PENS if c["pens"] else 0)
        g[0x10:0x14] = v.to_bytes(4, "little")
        new_c += row; new_r += g
        rid_of[c["code"]] = r
        c["cid"], c["rid"] = cid, r

    def enc(s, cup):
        if s[0] == "seed":
            return SEED | enc(s[1], cup)
        if s[0] == "alt":                                # a winner, or the tie's loser when the winner is in already
            return 0x04000000 | enc(s[1], cup)
        if s[0] == "str":                                # this season's clubs, strongest squad first
            return 0x90000000 | by[s[1]]["rid"] << 8 | s[2]
        if s[0] == "prev":                               # last season's final table, clubs still in the league
            return 0xA0000000 | by[s[1]]["rid"] << 8 | s[2]
        if s[0] == "any":                                # prueba 7: last season's final table, wherever the club plays now
            return 0xA0000000 | 0x02000000 | by[s[1]]["rid"] << 8 | s[2]
        if s[0] == "best":                               # prueba 7: a tcbest table (fl26swiss TCB_REG 0xF800 | id), its k-th
            return 0xA0000000 | 0x02000000 | (0xF800 | s[1]) << 8 | s[2]
        if s[0] == "kept":                               # a cup's last winner (0) / runner-up (1), kept
            return 0xB0000000 | rid_of[s[1]] << 8 | s[2]
        if s[0] == "t":
            return 0x10000000 | by[s[1]]["rid"] << 8 | s[2]
        if s[0] == "b":
            return 0x10000000 | by[s[1]]["rid"] << 8 | 0x80 | s[2]
        if s[0] == "cond":                               # the Trofeo's sides (fl26swiss mode 1, 2, 3 of group g)
            return 0x80000000 | s[1] << 16 | s[2] << 8
        if s[0] == "half":                               # the LPF's Apertura / Clausura table
            return 0x70000000 | s[1] << 8 | s[2]
        if s[0] == "fil":
            return 0x60000000 | s[1] << 7 | s[2]
        if s[0] == "rival":                              # the rival by filiation of group 0's place 0 / 1
            return 0x60001000 | s[1]
        if s[0] == "camp":                               # a cup's clubs by campaign, the n-th
            return 0xF0000000 | rid_of[s[1]] << 8 | s[2]
        if s[0] == "team":                               # a fixed club (the interzonal pairs)
            return 0x50000000 | s[1]
        if s[0] == "r":
            return 0x40000000 | s[1] << 8 | s[2]
        if s[0] == "rest":                               # mphase: the rest of a zone from place p
            return 0x10000000 | by[s[1]]["rid"] << 8 | 0x40 | s[2]
        base = 0x20000000 if s[0] == "w" else 0x30000000
        other = rid_of[s[2]] if s[2] and s[2] != cup["code"] else 0
        return base | other << 8 | s[1]

    for c in CUPS:
        if c["code"] == "LPF-CL":
            # lab 02/12/2026, the 2027 format (lpf.L27): the clasicos' rematch is the league's 30th matchday, not a cup.
            # The cup keeps its competition and regulation rows above, so the comp / reg ids are those of the world
            # tested in game (dropping them shifts every id after them); it has no lines: no matches, no item.
            lines.append("sline fl26_swiss_l27 %d %s" % (LPF, " ".join(str(lpf_tid[lpf.GAME_NAME[x]]) for p in lpf.L27 for x in p)))
            lines.append("sline fl26_swiss_l27fx %d %d %s" % (LPF, lpf.FIXTURE_YEAR, " ".join(
                str(lpf_tid[lpf.GAME_NAME[x]]) for m in lpf.fixture() for x in m)))      # 22/12/2026: the first season's real fixture
            lines.append("sline fl26_swiss_ldates %d %d %s" % (LPF, len(lpf.DATES_27), " ".join(str(gd(x)) for x in lpf.DATES_27)))
            lines.append("sline fl26_swiss_lhalf %d %d 0 14 0 0 0" % (lpf.HA, LPF))   # the Apertura, then the Clausura (halves 11 / 12:
            lines.append("sline fl26_swiss_lhalf %d %d 15 29 0 0 0" % (lpf.HC, LPF))   # nissin's numbers, the other countries use 1-10)
            # their tables, items of the LPF's menu (lhview); 03/12/2026 (the user): the promedios' table too, the reserved
            # half id 60 (fl26swiss PROM_HID: the clubs by promedio, fl26join's seasons and the live table; free in the world
            # of all the countries: halves 1-30, group tables from 64)
            for h, nm in ((lpf.HA, "Apertura"), (lpf.HC, "Clausura"), (60, "Promedios")):
                lines.append("lphase %d %d 4" % (LPF, h))
                lines.append("lpname %d %s" % (0xBF00 + h, nm))
            continue
        v = [c["rid"], gd(c["fill"]), c["tier"] | (1 | c.get("flags", 0)) << 8 | c.get("until", 0) << 16, len(c["rounds"])]   # TC_F_BETTER (+HOMEBEST)
        for k, (legs, reseed, d1, d2) in enumerate(c["rounds"]):
            v += [legs | (0x10 if reseed else 0) | ((c.get("start", 0) << 16) if k == 0 else 0), gd(d1), gd(d2) if d2 else 0]
        v.append(len(c["ties"]))
        for rd, a, b in c["ties"]:
            v += [rd, enc(a, c), enc(b, c)]
        if c.get("groups"):
            v.append(len(c["groups"]))
            for g in c["groups"]:
                v += [len(g)] + [enc(x, c) for x in g]
        lines.append("sline fl26_swiss_tcup " + " ".join(str(x) for x in v))
        if c.get("pkonly"):   # lab 03/12/2026: a level match straight to penalties (its own line: the tcup line's flag bits are all taken)
            lines.append("sline fl26_swiss_tcpk %d" % c["rid"])
        if c.get("y1"):   # lab 23/11/2026: one year's real first round (the 2026 cups), by the world's club names
            yr, pairs = c["y1"]
            tid_of = dict(lpf_tid)
            for L in by.values():
                for t, nm in zip(L.get("teams") or [], L.get("club_names") or []):
                    tid_of.setdefault(nm, int(t))
                    if nm.endswith(" (ARG)"):
                        tid_of.setdefault(nm[:-6], int(t))
            miss = [nm for pr in pairs for nm in pr if isinstance(nm, str) and nm not in tid_of]
            if miss:
                raise SystemExit("%s %d: club(s) not in this world: %s" % (c["code"], yr, miss))
            y = [c["rid"], yr, len(pairs)] + [0x50000000 | tid_of[nm] if isinstance(nm, str) else enc(nm, c) for pr in pairs for nm in pr]
            lines.append("sline fl26_swiss_tcupy " + " ".join(str(x) for x in y))
            if c.get("derbies"):   # prueba 3 (09/12/2026): the clasicos in opposite halves of the first round (fl26swiss tcderby)
                miss = [nm for pr in c["derbies"] for nm in pr if nm not in tid_of]
                if miss:
                    raise SystemExit("%s: clasico club(s) not in this world: %s" % (c["code"], miss))
                lines.append("sline fl26_swiss_tcderby %d %d %s" % (c["rid"], len(c["derbies"]),
                             " ".join(str(tid_of[nm]) for pr in c["derbies"] for nm in pr)))
            if c.get("draw"):   # prueba 5 (09/12/2026): the first round drawn from that year (fl26swiss tcdraw)
                dy, roles = c["draw"]
                lines.append("sline fl26_swiss_tcdraw %d %d %d %s" % (c["rid"], dy, len(roles), " ".join(str(r) for r in roles)))
        if c["code"] == "CA":   # prueba 7: the best 8th of the Primera Nacional's zones, ranked at New Year (fl26swiss tcbest)
            for t, place, lgs in copas.TCBEST:
                lines.append("sline fl26_swiss_tcbest %d %d %d %s" % (t, place, len(lgs), " ".join(str(by[x]["rid"]) for x in lgs)))
        if c.get("izdraw"):   # prueba 7: the interzonal drawn from that year, the clasicos fixed (fl26swiss izdraw)
            yr, zones, k, pairs = c["izdraw"]
            lines.append("sline fl26_swiss_izdraw %d %d %d %d %d %d %s" % (c["rid"], yr, by[zones[0]]["rid"], by[zones[1]]["rid"], k,
                                                                          len(pairs), " ".join("%d %d" % p for p in pairs)))
        if c.get("late"):   # lab 03/12/2026: the cup's format from a year on, its first round's sources (fl26swiss tcupl)
            yr, rd, srcs = c["late"]
            y = [c["rid"], yr, rd, len(srcs) // 2] + [enc(x, c) for x in srcs]
            lines.append("sline fl26_swiss_tcupl " + " ".join(str(x) for x in y))
        if c.get("izone"):
            lines.append("sline fl26_swiss_izone %d %d %s" % (c["rid"], len(c["izone"]), " ".join(str(by[z]["rid"]) for z in c["izone"])))
        if c.get("own"):   # lab 23/11/2026: a cup of its own -- its knockout is the first item of its own menu (fl26swiss)
            lines.append("lphase %d %d 1" % (c["rid"], c["rid"]))
            lines.append("lpname %d %s" % (c["rid"], c.get("item", "Chave")))
        for h in ([] if c.get("own") else c.get("hosts") or [c["host"]]):   # a competition of its own: no popup item
            lines.append("lphase %d %d 1" % (by[h]["rid"], c["rid"]))
        if not c.get("own"):
            lines.append("lpname %d %s" % (c["rid"], c["name"]))
        if c.get("page_of"):   # lab 21/11/2026: the final is the last page of its knockout's item, not an item of its own
            lines.append("lphase %d %d 5" % (next(x for x in CUPS if x["code"] == c["page_of"])["rid"], c["rid"]))
        for k, nm in enumerate(c["names"]):
            lines.append("lpname %d %s" % (0xC000 + c["rid"] * 8 + k, nm))
        log("%-8s comp %3d reg %3d  %d round(s), %d tie(s)  (%s)" % (c["code"], c["cid"], c["rid"], len(c["rounds"]),
                                                                       len(c["ties"]), c["name"]))
    # lab 23/11/2026 (the user's "solution 1"): the Regional's eight regions behind one entry of Argentina's competition
    # list, "Torneo Regional Federal Amateur" -- a competition and a regulation of their own (no clubs, no matches);
    # choosing it shows the regions in place, each with its popup (fl26swiss lvmenu, the estaduais' list level)
    hosts_rg = [regional.zone_name(reg, "Zona 1") for reg in data["regional"]["regioes"]]
    hosts_rg = [h for h in hosts_rg if h in by]
    rg_entry_cid = 0
    if hosts_rg:
        cid, r = pin.take("FL_ARG_REGIONAL")
        hc = next(x for x in crow if M.comp_cid(x) == by[hosts_rg[0]]["cid"])
        row = bytearray(libc)
        M.set_comp_cid(row, cid)
        M.put(row, M.CODE_OFF, "FL_ARG_REGIONAL", M.COMP - M.CODE_OFF)
        row[M.REGION_OFF] = hc[M.REGION_OFF]
        row[6] = (row[6] & ~7) | (hc[6] & 7)
        g = bytearray(src)
        g[M.R_ID:M.R_ID + 2] = r.to_bytes(2, "little")
        M.set_reg_cid(g, cid)
        M.put_names(g, 0, "Torneo Regional Federal Amateur")
        g[M.R_TEAMS] &= ~0x3f
        new_c += row; new_r += g
        lines.append("sline fl26_swiss_lvmenu %d %d %s" % (r, len(hosts_rg), " ".join(str(by[h]["rid"]) for h in hosts_rg)))
        rg_entry_cid = cid
        log("REGIONAL entry comp %3d reg %3d over %d region(s): %s" % (cid, r, len(hosts_rg), ", ".join(hosts_rg)))
    # 02/12/2026 (GUIA-SANTAFE-LIGAS SF1-SF6): the 19 leagues of the Federacion Santafesina behind one entry, "Ligas de Santa Fe",
    # as the Regional's regions (lvmenu)
    from . import santafe as _sf
    sf_lgs = [n for n in _sf.LIGAS if n in by]
    sf_entry_cid = 0
    if sf_lgs:
        cid, r = pin.take("FL_ARG_LIGASSF")
        hc = next(x for x in crow if M.comp_cid(x) == by[sf_lgs[0]]["cid"])
        row = bytearray(libc)
        M.set_comp_cid(row, cid)
        M.put(row, M.CODE_OFF, "FL_ARG_LIGASSF", M.COMP - M.CODE_OFF)
        row[M.REGION_OFF] = hc[M.REGION_OFF]
        row[6] = (row[6] & ~7) | (hc[6] & 7)
        g = bytearray(src)
        g[M.R_ID:M.R_ID + 2] = r.to_bytes(2, "little")
        M.set_reg_cid(g, cid)
        M.put_names(g, 0, "Ligas de Santa Fe")
        g[M.R_TEAMS] &= ~0x3f
        new_c += row; new_r += g
        lines.append("sline fl26_swiss_lvmenu %d %d %s" % (r, len(sf_lgs), " ".join(str(by[h]["rid"]) for h in sf_lgs)))
        sf_entry_cid = cid
        log("SANTA FE entry comp %3d reg %3d over %d league(s)" % (cid, r, len(sf_lgs)))
    if own_cids:   # the game's cups played as tcups: no entries of their own (the tcup puts the clubs in)
        ents = b"".join(ents[i * M.ENT:(i + 1) * M.ENT] for i in range(len(ents) // M.ENT)
                        if M.ent_cid(ents[i * M.ENT:(i + 1) * M.ENT]) not in own_cids)
    with contextlib.redirect_stdout(io.StringIO()):
        M.write_tables(root, bytes(comp) + bytes(new_c), bytes(regs) + bytes(new_r), ents)
    # the Federal A's mid-season phases: filled by fl26swiss (mphase), asleep until then (fl26join rlate), items of
    # the Federal A's popup (lphase 2: the phase's table, its zones with L1/R1)
    ent_of = collections.defaultdict(list)
    for i in range(len(ents) // M.ENT):
        e = ents[i * M.ENT:(i + 1) * M.ENT]
        ent_of[M.ent_cid(e)].append(int.from_bytes(e[0:4], "little"))
    late = []
    for lg, fill, after, srcs, groups in fa.MPHASES:
        cup = {"code": "MP"}
        v = [by[lg]["rid"], gd(fill), by[after]["rid"], len(srcs)] + [enc(x, cup) for x in srcs]
        if groups:
            v.append(len(groups))
            for g in groups:
                v += [len(g)] + [enc(x, cup) for x in g]
        lines.append("sline fl26_swiss_mphase " + " ".join(str(x) for x in v))
        ids = ent_of.get(by[lg]["cid"], [])
        late += [by[lg]["rid"], len(ids)] + ids
    pending["rlate"] = late
    for lg, nm in ((fa.F2A, "2ª fase"), (fa.RVA, "Reválida - 1ª etapa")):
        lines.append("lphase %d %d 2" % (by[fa.Z1]["rid"], by[lg]["rid"]))
        lines.append("lpname %d %s" % (0x8000 + by[lg]["rid"], nm))   # the item; the zone title keeps "Zona A"
    rl = []
    for lg, k, tier, a, b in fa.RLAST:
        rl += [by[lg]["rid"], k, tier, a, b]
    # prueba 6 (10/12/2026, the user: "colores en las tablas del ascenso ... según el formato real"): each table's strip
    # by place, what this package's knockouts and fl26join do with it (fl26swiss zpaint: 101.. count from the bottom;
    # 3 green, 4 amber, 5 red). The Primera Nacional's last two of each zone go down (AFA 2026, Boletín 6823; fl26join
    # sends places 17 and 18 down), the C's last plays the desafiliación.
    UP, PO, DN = 3, 4, 5
    paint = [(z, 0, 0, [(1, 1, UP), (2, 8, PO), (103, 103, 6), (102, 101, DN)]) for z in (PN, PNB)]   # final; Reducido; promotion; down
    paint += [(BM, 0, 0, [(1, 1, UP), (2, 9, PO), (102, 101, DN)])]                       # up; Reducido; down
    paint += [(z, 0, 0, [(1, 1, UP), (2, 7, PO), (101, 101, DN)]) for z in (PC, PCB)]     # final; Reducido; desafiliación
    paint += [(z, 0, 0, [(1, 1, UP), (2, 4, PO)]) for z in (PR, PRB)]                     # final; Reducido
    paint += [(z, 0, 0, [(1, 4, UP), (5, 5, PO)]) for z in (fa.Z1, fa.Z2, fa.Z3, fa.Z4)]  # 2ª fase; a 5th (two of four)
    paint += [(z, 0, 0, [(1, 4, UP), (5, 101, PO)]) for z in (fa.F2A, fa.F2B)]            # Zona Campeonato; Reválida
    paint += [(lg, a, b, [(1, 5, PO), (100 + k, 101, DN)]) for lg, k, tier, a, b in fa.RLAST]   # Reválida; down
    for lg, y0, y1, rr in paint:
        if lg in by:
            lines.append("sline fl26_swiss_zpaint %d %d %d %d %s" % (by[lg]["rid"], y0, y1, len(rr),
                                                                        " ".join("%d %d %d" % r for r in rr)))

    # ---- 3. the New Year: tiers, homes, maps, the knockouts' results
    entries = collections.defaultdict(list)
    for i in range(len(ents) // M.ENT):
        e = ents[i * M.ENT:(i + 1) * M.ENT]
        entries[M.ent_cid(e)].append(int.from_bytes(e[0:4], "little"))
    prov_region = collections.defaultdict(collections.Counter)
    for reg, zs in data["regional"]["regioes"].items():
        for cl in zs.values():
            for x in cl:
                prov_region[norm(x.get("provincia"))][reg] += 1
    prov_region = {p: cn.most_common(1)[0][0] for p, cn in prov_region.items()}
    regional_host = {}
    for reg in data["regional"]["regioes"]:
        regional_host[reg] = by["Regional %s" % SHORT.get(reg, reg)]["rid"]
    # each club: its filiation and its province (the sources' "Distribución geográfica" for the PN and the Federal A)
    info = {}
    for key in ("primera_nacional", "primera_c", "federal_a", "promocional"):
        for zn, cl in data[key]["zonas"].items():
            for x in cl:
                info[norm(x["nome"])] = x
    for x in data["primera_b"]["clubes"]:
        info[norm(x["nome"])] = x
    # 21/11/2026: by the NewLife id first -- a name in the build may be cut at 30 letters ("Club Atlético Argentino de
    # Mer") or lose its "Club Social y Deportivo": the B Metro's Argentino (Q), Talleres (RdE), Argentino (M), San Martín (B)
    info_nl = {str(x["nl"]): x for x in info.values() if x.get("nl")}
    for k, pv in json.load(open(os.path.join(HERE, "provincias.json"), encoding="utf-8")).items():
        if k in info:   # the sources' "Distribucion geografica" (Wikipedia 2026), read once into the data file
            info[k].setdefault("provincia", pv)
    # Buenos Aires (the city and its suburbs) is direct filiation; the province's interior goes by its region
    promo_a = by[PR]["rid"]

    sf_casa = {}                                     # 02/12/2026 (SF4): the clubs of a Santa Fe league playing elsewhere: its rid
    for lab, lg_ in _sf.CASA.items():
        if lg_ in by:
            sf_casa[("nl", _sf.WORLD_NL[lab]) if lab in _sf.WORLD_NL else ("nm", lab)] = by[lg_]["rid"]

    def home_of(name, lg, nl=None):
        h_ = sf_casa.get(("nl", int(nl))) if nl else None
        h_ = h_ or sf_casa.get(("nm", name))
        if h_:
            return h_
        x = info_nl.get(str(nl)) if nl else None
        x = x or info.get(norm(name))
        if lg.startswith("Regional") or lg.startswith(PR) or lg in sf_lgs:   # 02/12/2026: a Santa Fe league is its clubs' home (SF4 later)
            return by[lg]["rid"]
        if not x:
            return 0
        if x.get("filiacao") == "direta":
            return promo_a
        reg = prov_region.get(norm(x.get("provincia")), None)
        return regional_host.get(reg, 0) if reg else 0

    groups, homes, flags, direct = [], [], [], []
    tiers = [(LPF, 1, 0, 0)]      # the LPF: by promedio, then the annual table's last still up (rprom)
    for n, L in by.items():
        if n == "Liga Controle" or L["region"] != by[PN]["region"] or n in fa.PHASES or L.get("exhibition"):   # the pyramid: region 17
            # 30/11/2026: not the exhibition leagues (the Ligas Santafesinas, region 17 since they left their own): they never close,
            # and the New Year waited for them -- nobody moved anywhere in 2027->2028
            continue
        t = 2 if n.startswith(PN) else 3 if n in (BM,) or n.startswith(FA) else 4 if n.startswith(PC) or n.startswith(TI) \
            else 5
        up = 1 if n == BM else 0
        down = 2 if n.startswith(PN) or n == BM else 0
        if n in sf_lgs:                              # 02/12/2026 (SF4): below the Regional; up: 2026's places (SLOTS), fl26swiss's order (255) with champions
            k_ = _sf.SLOTS.get(n, (0, 0))[0]
            t, up = 6, (255 if k_ and n in _sf.CHAMPS else k_)
        tiers.append((L["rid"], t, up, down))
        names = L.get("club_names") or []
        nl_of = {int(t): nl for nl, t in (L.get("newlife_tid") or {}).items()}
        for k, tid in enumerate(L.get("teams") or []):
            h = home_of(names[k] if k < len(names) else "", n, nl_of.get(int(tid)))
            x = info_nl.get(str(nl_of.get(int(tid)))) or info.get(norm(names[k] if k < len(names) else ""))
            if (x and x.get("filiacao") == "direta") or n in (BM,) or n.startswith(PC) or n.startswith(PR):
                direct.append(tid)
            if h:
                homes.append((tid, h))
    for nm in (x for p in lpf.PAIRS for x in p):     # 25/12/2026: the LPF's clubs too (they had neither)
        pv = lpf.INDIRECT.get(nm)
        if pv is None:
            direct.append(lpf_tid[lpf.GAME_NAME[nm]])
        homes.append((lpf_tid[lpf.GAME_NAME[nm]], regional_host[prov_region[norm(pv)]] if pv else promo_a))
    for rid, t, up, down in tiers:
        slot = 255 if rid == LPF else next(L["slot"] for L in by.values() if L["rid"] == rid)
        groups += [rid, t, 0, up, down, slot]
    sf_back = {by[regional.zone_name("Litoral Sur", "Zona %d" % z)]["rid"] for z in set(_sf.REGZONE.values())
               if regional.zone_name("Litoral Sur", "Zona %d" % z) in by} if sf_lgs else set()
    flags = [LPF, 4] + [x for rid, _t, _u, _d in tiers if rid != LPF for x in (rid, 16 | (64 if rid in sf_back else 0))]   # RGF_EXT; RGF_SIZE (D12); RGF_BACK (SF4)
    # the maps: a Regional zone -> its region's Interior zone and Federal A zone; a Promocional zone -> C and B Metro
    fa_zone = {}
    for zn, cl in data["federal_a"]["zonas"].items():
        cnt = collections.Counter(prov_region.get(norm(info.get(norm(x["nome"]), {}).get("provincia")), None) for x in cl)
        lg = FA if zn == "Zona 1" else "%s %s" % (FA, zn)
        for reg, k in cnt.items():
            # lab 05/12/2026: a tie goes to the zone where the region weighs most (Pampeana Norte: 6 clubs in zones 1
            # and 4 once provincias.json gave zone 1 two more; zone 4, 6 of 9, as before them and as tested in game)
            if reg and (reg not in fa_zone or (k, k / len(cl)) > fa_zone[reg][1]):
                fa_zone[reg] = (by[lg]["rid"], (k, k / len(cl)))
    ti_zone = {}
    for z, pair in enumerate(INTERIOR_PAIRS):
        lg = TI if z == 0 else "%s Zona %d" % (TI, z + 1)
        for reg in pair:
            if lg in by:
                ti_zone[reg] = by[lg]["rid"]
            else:
                log("no league %s in this build: region %s has no Interior zone" % (lg, reg))
    maps = []
    for reg, zs in data["regional"]["regioes"].items():
        short = SHORT.get(reg, reg)
        for zn in zs:
            lg = "Regional %s" % short if zn == "Zona 1" else "Regional %s %s" % (short, zn)
            if lg in by and reg in ti_zone and reg in fa_zone:
                maps += [by[lg]["rid"], ti_zone[reg], fa_zone[reg][0]]
    maps += [by[PR]["rid"], by[PC]["rid"], by[BM]["rid"], by[PRB]["rid"], by[PCB]["rid"], by[BM]["rid"]]
    for n in sf_lgs:                                 # 02/12/2026 (SF4): a Santa Fe league -> its Regional zone and the region's Interior zone
        zl = regional.zone_name("Litoral Sur", "Zona %d" % _sf.SLOTS.get(n, (0, _sf.REGZONE[n]))[1])   # 02/12 (item 5): 2026's zone
        if zl in by and "Litoral Sur" in ti_zone:
            maps += [by[n]["rid"], by[zl]["rid"], ti_zone["Litoral Sur"]]
    ties = []
    for c in CUPS:
        for tie, win, lose in c["rtie"]:
            ties += [c["rid"], tie, win, lose]
    v = [len(groups) // 6] + groups + [len(homes)] + [x for h in homes for x in h] + [len(maps) // 3] + maps \
        + [len(ties) // 4] + ties + [0]
    pending["regional"] = v
    # lab 02/12/2026: the Federal A's zones evened out by distance (fa.NEAR): a row for each home district of the Regional
    # (its clubs' province), one for the Promocional's (direct filiation) and home 0, and one for each club of the
    # Primera Nacional and the Federal A whose province is known (its home is its region's, too wide: the Regional's
    # Centro holds Santiago del Estero and Catamarca, the NOA's in the Federal A)
    zl = [fa.Z1, fa.Z2, fa.Z3, fa.Z4]
    if all(z in by for z in zl):
        hrows = [(0, fa.near(None))] + [(by[n]["rid"], fa.near(None)) for n in (PR, PRB) if n in by]
        for reg, zs in data["regional"]["regioes"].items():
            for zn, cl in zs.items():
                lg = regional.zone_name(reg, zn)
                pv = collections.Counter(norm(x.get("provincia")) for x in cl if x.get("provincia")).most_common(1)
                if lg in by and pv:
                    hrows.append((by[lg]["rid"], fa.near(pv[0][0], reg)))
        crows = []
        for n, L in by.items():
            if not (n.startswith(PN) or n.startswith(FA)) or n in fa.PHASES:
                continue
            names = L.get("club_names") or []
            nl_of = {int(t): nl for nl, t in (L.get("newlife_tid") or {}).items()}
            for k, tid in enumerate(L.get("teams") or []):
                x = info_nl.get(str(nl_of.get(int(tid)))) or info.get(norm(names[k] if k < len(names) else ""))
                if x and x.get("filiacao") != "direta" and x.get("provincia"):
                    crows.append((int(tid), fa.near(norm(x["provincia"]), zone=n if n in zl else None)))
        gv = [4] + [by[z]["rid"] for z in zl] + [len(hrows)] + [y for h, d in hrows for y in [h] + d]             + [len(crows)] + [y for t, d in crows for y in [t] + d]
        lines.append("jline fl26_join_rzgeo " + " ".join(str(x) for x in gv))
        log("Federal A zones by distance: %d home row(s), %d club row(s)" % (len(hrows), len(crows)))
    # 21/11/2026 (the first 0.4.0 test: every Argentine league stopped at the end of June, closed at the July teardown
    # as an August-May one): the region plays January to December -- its leagues close at New Year (fl26join)
    lines.append("season %d 1" % by[PN]["region"])
    pending["rflags"] = flags
    # the Libertadores' Argentine places (GUIA 3.1, AFA): ARG 1 the Apertura's champion, ARG 2 the Clausura's, ARG 3 the
    # Copa Argentina's (the game's reg 59), each falling to the annual table's next club without a place; ARG 4 and 5
    # the annual table's best without one; ARG 6 the next, in the 2nd qualifying phase (LIBQ). `uefa <reg> <pos> <comp>
    # <alt>`, comp 3 = the group stage, 4 = the qualifying; pos 0 = the winner of reg. The Copa Sudamericana's
    # (ARG 1-6 the next six) stay the game's own: the access list has no Sudamericana place [pendente: copas]
    # modern CONMEBOL (27/11/2026): ARG 1-3 the Apertura's, the Clausura's and the Copa Argentina's champions and ARG 4-5 the annual table's best
    # without a place are the five places of the groups; ARG 6, the table's next, is the recipe's own token 30:6 of the Libertadores' phase 2, and
    # the Sudamericana's six direct places the table's 7th-12th (the recipe's game_europe 30)
    # 08/12/2026 (Part 2): the 2028 rule of the lab (prueba17) on the recipe's own places, their count kept -- ARG 6 from
    # the annual table's 9th, the Sudamericana's six from its 3rd (lpf_ranks, in the merge below)
    ap, cp = rid_of["LPF-AP"], rid_of["LPF-CP"]
    for reg_, pos, comp_, alt in ((ap, 0, 3, LPF), (cp, 0, 3, LPF), (59, 0, 3, LPF), (LPF, 1, 3, 0), (LPF, 2, 3, 0)):
        lines.append("uefa %d %d %d %d" % (reg_, pos, comp_, alt))
    seed = []
    for nm, (p24, p25) in lpf.PROM_SEED.items():
        tid = lpf_tid[lpf.GAME_NAME[nm]]
        for y, p in ((2024, p24), (2025, p25)):
            if p is not None:
                seed += [tid, y, p, lpf.PROM_PJ[y]]
    lines.append("jline fl26_join_rprom %d 2 %d %s" % (LPF, len(seed) // 4, " ".join(str(x) for x in seed)))
    lines.append("sline fl26_swiss_forder %d %d %s" % (LPF, lpf.FIRST_YEAR, " ".join(str(lpf_tid[lpf.GAME_NAME[x]]) for x in lpf.FIRST_ORDER)))
    pending["sud_holder"] = lpf_tid[lpf.GAME_NAME[lpf.FIRST_HOLDER]]      # its line in the merge below: the cup's ids are the world's
    lines.append("sline fl26_swiss_fholder %d %d %d" % (LIB_KO, lpf.FIRST_YEAR, lpf.FIRST_LIB_HOLDER))
    lines.append("sline fl26_swiss_filiation " + " ".join(str(x) for x in sorted(set(direct))))
    inv = [x for c in CUPS if c.get("invite") for x in (c["rid"],) + tuple(c["invite"])]
    pending["rinvite"] = inv
    pending["rlast"] = rl
    rh = []
    for z, pair in enumerate(INTERIOR_PAIRS):
        lg = TI if z == 0 else "%s Zona %d" % (TI, z + 1)
        if lg not in by:
            continue
        for reg in pair:
            zs = data["regional"]["regioes"].get(reg) or data["regional"]["regioes"].get(reg.replace("ó", "o")) or {}
            homes_ = [by[regional.zone_name(reg, zn)]["rid"] for zn in zs if regional.zone_name(reg, zn) in by]
            if reg == "Litoral Sur":                 # 02/12/2026 (SF4): the Santa Fe leagues are homes of the region too
                homes_ += [by[n]["rid"] for n in sf_lgs]
            rh += [by[lg]["rid"], 2, 5, ti.FROM, 0, len(homes_)] + homes_
    lines.append("jline fl26_join_rlasth " + " ".join(str(x) for x in rh))
    sleep = []
    for n, L in by.items():
        if n.startswith(TI):
            ids = entries.get(L["cid"], [])
            sleep += [L["rid"], len(ids)] + ids
    pending["rsleep"] = sleep
    log("mover: %d league(s), %d home(s), %d map(s), %d tie rule(s); Interior asleep on %d placeholder(s); "
          "regions -> Federal A zone: %s" % (len(groups) // 6, len(homes), len(maps) // 3, len(ties) // 4,
                                             len(sleep) - 2 * 4, {k: v[0] for k, v in fa_zone.items()}))
    have_nl = {str(nl) for L in by.values() for nl in (L.get("newlife_tid") or {})}
    missing = [n for n, x in info.items() if str(x.get("nl")) not in have_nl
               and not any(n == norm(nm) for L in by.values() for nm in (L.get("club_names") or []))]
    if missing:
        log("clubs of the sources with no club of the build (no home):", missing[:20])

    # lab 23/11/2026 (the user, Select Team of a new Master League: "every zone grouped, not so many rows"): folders
    # inside Argentina's level (fl26confgroups confsub): each division's zones and phases under one row, the Regional
    # under "Regionais" and each region under its own row
    folds, fsub = [], []
    def folder(name, parent, cid, leagues):
        f = 801 + len(folds)
        folds.append("%d:%d:%d:%s" % (f, parent, cid, name))
        fsub.extend("%d:%d" % (by[n]["slot"], f) for n in leagues if n in by and by[n].get("slot", 255) < 1024)
        return f
    zones_of = lambda h: [h] + sorted((n for n in by if n.startswith(h + " Zona ")), key=lambda n: int(re.sub(r"\D", "", n.rsplit(" ", 1)[1]) or 0) if n.rsplit(" ", 1)[1].isdigit() else n)
    folder(PN, 0, 0, [PN, PNB])
    folder(PC, 0, 0, [PC, PCB])
    folder(FA, 0, 0, [FA] + [n for n in by if n.startswith(FA + " ") and n not in fa.PHASES])
    # lab 05/12/2026 (the user): the Federal A's 2nd phase and Reválida out of Select Team -- they hold placeholder
    # clubs until fl26swiss mphase fills them in August. Folder 255 = hidden (fl26confgroups 05/12/2026; a DLL before
    # it shows them as a folder with no name)
    fsub.extend("%d:255" % by[n]["slot"] for n in fa.PHASES if n in by and by[n].get("slot", 255) < 1024)
    folder(PR, 0, 0, [PR, PRB])
    folder(TI, 0, 0, zones_of(TI))
    rg = folder("Regionais", 0, rg_entry_cid, [])
    for h in hosts_rg:
        folder(h, rg, 0, zones_of(h))
    if sf_lgs:
        folder("Ligas de Santa Fe", 0, sf_entry_cid, sf_lgs)
    log("Select Team folders: %d, %d league(s) in them" % (len(folds), len(fsub)))
    if fa.REAL_NAMES:
        fa.real_names(by, db, log)

    # ---- write: merged with the lines of the countries before (their regional mover, flags, reserve/late lists, zones, invitations, Select Team)
    if SPANISH:   # lab: Argentina's own item names in Spanish (ES); False keeps the recipe's Portuguese
        lines = [spanish(l) if l.startswith("lpname ") else l for l in lines]
    import andeskit as K
    path = os.path.join(root, B.MARK)
    new, seen = [], set()
    given = {3: 0, 4: 0, 17: 0, 9: 0}             # the recipe's LPF places: groups, qualifying (classic), phase 2, Sudamericana
    for l in open(path, encoding="utf-8").read().splitlines():
        key = " ".join(l.split(" ", 2)[:2])
        if key == "jline fl26_join_regional":
            l = key + " " + " ".join(str(x) for x in K.Kit.merge_regional(K.Kit.ints(l, key), pending["regional"]))
            seen.add("regional")
        elif key == "jline fl26_join_rflags":
            l = l + " " + " ".join(str(x) for x in pending["rflags"])
            seen.add("rflags")
        elif key == "jline fl26_join_rzones":
            v0 = K.Kit.ints(l, key)
            l = key + " " + " ".join(str(x) for x in [v0[0] + pending["rzones"][0]] + v0[1:] + pending["rzones"][1:])
            seen.add("rzones")
        elif key in ("jline fl26_join_rlate", "jline fl26_join_rlast", "jline fl26_join_rinvite", "jline fl26_join_rsleep"):
            name = key.split("_")[-1]
            l = l + " " + " ".join(str(x) for x in pending[name])
            seen.add(name)
        elif re.match(r"^uefa %d \d+ [34] 0$" % LPF, l):
            given[int(l.split()[3])] += 1
            continue                                                # the recipe's provisional places of the Liga Profesional
        elif l.startswith("lpre ") and re.search(r"\sfeed=8(\s|$)", l):   # 08/12/2026: the Libertadores' phase 2
            l, k = lpf_ranks(l, LIBQ_FROM, LPF)
            given[17] += k
        elif modern_suda(l):                                          # 08/12/2026: the modern Copa Sudamericana
            l, k = lpf_ranks(l, SUD_FROM, LPF)
            given[9] += k
            new.append(sud_holder(l, pending["sud_holder"]))
        elif l.startswith("confsub slots="):
            l = l + "," + ",".join(fsub)
            seen.add("confsub")
        elif l.startswith("confsubnames "):
            l = l + "|" + "|".join(folds)
        new.append(l)
    alone = own_regional_lines(seen, pending, K.Kit.merge_regional)
    if alone:
        log("argentina: no earlier country's regional line (a world without Uruguay's rules): the "
            "Argentine pyramid's own")
    new += alone
    for name, key in (("rzones", "jline fl26_join_rzones"), ("rlate", "jline fl26_join_rlate"), ("rlast", "jline fl26_join_rlast"),
                      ("rinvite", "jline fl26_join_rinvite"), ("rsleep", "jline fl26_join_rsleep")):
        if name not in seen and pending.get(name):
            new.append(key + " " + " ".join(str(x) for x in (pending[name] if name != "rzones" else pending[name])))
    # 08/12/2026: a classic world's qualifying place(s) (uefa ... 4): as many as the recipe gave, from the 9th (prueba17)
    lines += ["uefa %d %d 4 0" % (LPF, LIBQ_FROM + i) for i in range(given[4])]
    ours = sum(1 for l in lines if re.match(r"^uefa \d+ \d+ 3 %d$" % LPF, l) or re.match(r"^uefa %d \d+ 3 0$" % LPF, l))
    log("argentina: the LPF's continental places -- Libertadores groups %d (the recipe gave %d), qualifying %d from the %dth "
        "(phase 2 %d, classic %d), Sudamericana %d from the %drd" % (ours, given[3], given[17] + given[4], LIBQ_FROM, given[17],
        given[4], given[9], SUD_FROM))
    if given[3] and ours != given[3]:
        log("argentina: WARNING -- the recipe gives the LPF %d Libertadores group place(s); the AFA format writes %d" % (given[3], ours))
    if "confsub" not in seen:
        new.append("confsub slots=" + ",".join(fsub))
        new.append("confsubnames " + "|".join(folds))
    open(path, "w", encoding="utf-8").write(chr(10).join(new + lines) + chr(10))
    log("argentina: %d line(s) of the world file" % len(lines))
    from . import emblems
    emb = {c["cid"]: c["logo"] for c in CUPS if c.get("logo")}
    emb.update({by[n]["cid"]: f for n, f in emblems.LEAGUES.items() if n in by})
    if rg_entry_cid:
        emb[rg_entry_cid] = emblems.REGIONAL
    emblems.write(root, emb, log)
    from . import santafe          # 30/11/2026: the Copa Federacion and the Copa Santa Fe (Federacion Santafesina)
    santafe.apply(pl, root, base, log)
