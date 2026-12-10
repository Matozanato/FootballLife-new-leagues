"""Uruguay's own rules (Mod Studio, FL 2027): what a recipe with "country_rules": ["uruguai"] gets after the build has
written the world's tables and its world file -- leaguebuilder.build() calls apply(pl, root, base, log).
Formats, sources and decisions: D:\\FL26Lab\\GUIA-URUGUAI-FL27.md (U1-U8, the map of the engines in 7b), HANDOFF-URUGUAI.md.

Stage 1 of 25/11/2026 (configuration only, the engines of Peru's lab/peru branch):
  Primera   the Apertura (rounds 0-14) and the Clausura (15-29) as halves (lhalf), items of the popup; the Intermedio's
            two groups (mphase, from the Apertura's table: GUIA 3.1) and their final (tcup INT-F); the annual table =
            the Primera's own table plus the Intermedio's matches (izone); the definition (tcup DEF: semi-final Apertura
            champion v Clausura champion, final v the annual leader) -- its special cases are stage 2 [C]
  Segunda   the Competencia's two series (mphase, from the Segunda's order at the fill day [adaptacao: the draw]) and
            their final (COMP-F); the Competencia's matches count in the Segunda's table (izone); the play-off 3v6, 4v5
            (SEG-PO; the Competencia champion's place is stage 2 [C])
  C         the Torneo Inicial's three series (zones of the Primera Divisional C), its semi-finals and final (C-INI), the
            Torneo Final (mphase: the 6 best of each series) and the second promotion (C-ASC)
  D         the play-off of the 8 best (D-PO) and the definition (D-DEF: the 1st v the play-off's winner)
  OFI       the zones A/B of the 3 split sectors (lphase 3) and their final (one match), the 17 departmental finals
            Capital v Interior in two legs (Flores' champion goes direct)
  Select    folders: Primera, Segunda, Divisional C, OFI > departments
Not here yet: the New Year's mover (stage 2, with the promedio of 2 seasons and its tie-break series), the cups (stage 3)."""
import collections, contextlib, io, json, os, re, unicodedata
import leaguebuilder as B
import andeskit as K
import mkleague as M
import mkeuropo as E
from argentina import wd, SEED, BIT_AWAY, BIT_ET, BIT_PENS

CODE = "FL_URU_"
P, IA, IB = "Primera División", "Torneo Intermedio Serie A", "Torneo Intermedio Serie B"
S, CA, CB = "Segunda División", "Competencia Serie A", "Competencia Serie B"
C1, C2, C3, CF = "Primera Divisional C", "C Inicial Serie B", "C Inicial Serie C", "C Torneo Final"
D = "Divisional D"


def T(lg, pos): return ("t", lg, pos)
def Wn(k, cup=None): return ("w", k, cup)
def Ls(k, cup=None): return ("l", k, cup)
def H(half, pos): return ("half", half, pos)
def Rk(g, n): return ("r", g, n)
def MD(mode, g, slot): return ("md", mode, g, slot)   # fl26swiss uy_mode 9 / 10
def UY(g, slot): return ("uy", g, slot)     # the Uruguayan definition's sides (fl26swiss uy_slot)
def LY(lg, n): return ("ly", lg, n)         # 0xA: the n-th of the league's last final table, clubs still in the league
def SQ(lg, n): return ("sq", lg, n)         # 0x9: the n-th club of the league this season, strongest squad first
def Cw(code, k): return ("cw", code, k)     # a cup's winner (2) / runner-up (3) of the final before this calendar year
def Sd(s): return ("seed", s)               # a forced seed of a reseeded round


# ---- the mid-year phases (mphase: league, fill day, the league whose last round must be played first or None, sources)
def rel_half(places):
    """a half's table source (0x7) is the n-th club NOT YET chosen in the phase, not an absolute place (the LPF asks consecutive
    places): the absolute places 1, 4, 5, 8 ... become 1, 3, 3, 5 ... (the place minus the chosen ones above it); asked absolutely the
    16th found 9 clubs left and the Intermedio was never filled (25/11/2026, reg 60 and 61: "a place has no club")"""
    out = []
    for i, p in enumerate(places):
        out.append(H(1, p - sum(1 for q in places[:i] if q < p)))
    return out


MPHASES = [
    # GUIA 3.1: "Group A: 1st, 4th, 5th, 8th, 9th, 12th, 13th, 16th of the Apertura; Group B: 2nd, 3rd, 6th, 7th, ..."
    (IA, "05-13", None, rel_half((1, 4, 5, 8, 9, 12, 13, 16))),
    (IB, "05-13", None, rel_half((2, 3, 6, 7, 10, 11, 14, 15))),
    # GUIA 3.2: two series of 7 drawn [adaptacao: the Segunda's order on the fill day, snake 1-4-5-8-9-12-13 / 2-3-6-7-...]
    (CA, "03-10", None, [T(S, p) for p in (1, 4, 5, 8, 9, 12, 13)]),
    (CB, "03-10", None, [T(S, p) for p in (2, 3, 6, 7, 10, 11, 14)]),
    # GUIA 3.3: the 6 best of each series of the Inicial
    (CF, "07-14", None, [T(lg, p) for p in range(1, 7) for lg in (C1, C2, C3)]),
]

# 2026's real series (GUIA 3.2; the 2027 on are drawn, U9)
COMP_2026 = {"A": ["Huracán", "Atenas", "Tacuarembó", "La Luz", "Uruguay Montevideo", "Cerrito", "Fénix"],
             "B": ["River Plate", "Oriental", "Rentistas", "Plaza Colonia", "Paysandú", "Miramar Misiones", "Colón"]}

CUPS = [
    # the Intermedio's final: the groups' leaders, one match at a neutral ground (the Centenario), extra time and
    # penalties (2025: 0-0, penalties); its winner: Sudamericana (3.1 E) and the Supercopa
    dict(code="INT-F", name="Intermedio - Final", host=P, et=True, pens=True, tier=1, fill="08-02",
         rounds=[(1, 0, "08-05", None)], names=["Final"], ties=[(0, T(IA, 1), T(IB, 1))], rtie=[]),
    # the definition (reg. 2021 Anexo art. 5): the Apertura's champion v the Clausura's, one match, extra time and
    # penalties; its winner v the annual table's leader, two matches, points then goal difference then extra time and
    # penalties (BIT_ET + BIT_PENS, no away goals); the leader is named first: it decides at home (the 2nd leg)
    # [stage 2 C: the same club in both halves is the champion with no match; the leader that won a half is the
    # champion by winning the semi-final]
    # fl26swiss uy_slot / uy_decide (TC_F_UYDEF 32): group 0 = the Apertura's champion, the Clausura's, the annual 1st
    # and 2nd; the same club in both halves is the champion with no match, the leader that won a half and wins the
    # semi-final is the champion with no final; the runner-up then the best of the annual table but the champion (art. 9 B)
    dict(code="DEF", name="Definição", host=P, et=True, pens=True, tier=1, fill="11-24", flags=32,
         rounds=[(1, 0, "11-27", None), (2, 0, "12-03", "12-06")], names=["Semifinal", "Final"],
         groups=[[H(1, 1), H(2, 1), T(P, 1), T(P, 2)]],
         ties=[(0, UY(0, 0), UY(0, 1)), (1, UY(0, 2), UY(0, 3))], rtie=[]),
    # the Competencia's final: the series' leaders, one match (2026: 2 May)
    dict(code="COMP-F", name="Competencia - Final", host=S, et=False, pens=True, tier=2, fill="04-28",
         rounds=[(1, 0, "05-02", None)], names=["Final"], ties=[(0, T(CA, 1), T(CB, 1))], rtie=[]),
    # the third promotion (3.2): 3rd v 6th and 4th v 5th of the accumulated table (the Segunda's own, the Competencia
    # counted in by izone), two legs, the better placed at home in the 2nd leg (HOME2), final likewise; penalties (U4)
    # [stage 2 C: the Competencia's champion takes the 6th place when it is outside the 6]
    dict(code="SEG-PO", name="Playoff do 3º acesso", host=S, et=False, pens=True, tier=2, fill="11-14", flags=16,
         rounds=[(2, 0, "11-15", "11-18"), (2, 0, "11-25", "12-05")], names=["Semifinais", "Final"],
         # mode 10: the 6th place is the Competencia's champion when it finished 7th to third last (2026: Fénix, 9th)
         ties=[(0, T(S, 3), MD(10, 0, 0)), (0, T(S, 4), T(S, 5)), (1, Wn(0), Wn(1))],
         groups=[[Wn(0, "COMP-F"), T(S, 6)]], rtie=[(2, 1, 2)]),
    # the Torneo Inicial (3.3): the series' winners and the best 2nd, semi-finals and final in one match [adaptacao: the
    # pairs fixed, A v best 2nd, B v C], penalties
    # + U5 [adaptacao]: the C keeps 28 -- one club down to the D a year: the two worst of the series' last places (the
    # general table) play one match at a neutral ground the same day (tie 2); the loser goes down (59 ids: one cup)
    dict(code="C-INI", name="Torneo Inicial - Final", host=C1, et=False, pens=True, tier=3, fill="06-29",
         rounds=[(1, 0, "07-04", None), (1, 0, "07-11", None)], names=["Semifinais e permanência", "Final"],
         ties=[(0, T(C1, 1), Rk(0, 1)), (0, T(C2, 1), T(C3, 1)), (0, Rk(1, 2), Rk(1, 3)), (1, Wn(0), Wn(1))],
         groups=[[T(C1, 2), T(C2, 2), T(C3, 2)], [T(C1, 0x81), T(C2, 0x81), T(C3, 0x81)]], rtie=[(2, 3, 4)]),
    # the second promotion (3.3): the Torneo Final's runner-up v the Inicial's champion, one match at a neutral ground
    # (2026: 6 December, Parque Palermo); its winner goes up
    # tie 1 is no match: the Torneo Final's champion against itself (mode 9 + TC_F_SAMEWIN: counted as won by it) -- the
    # way its direct promotion reaches the New Year's mover (rtie)
    dict(code="C-ASC", name="Definição do 2º acesso", host=C1, et=False, pens=True, tier=3, fill="11-25", flags=64,
         # (a round of its own: a round is made only when every source of it is decided, and this one never is)
         rounds=[(1, 0, "12-06", None), (1, 0, "12-06", None)], names=["Final", "Campeão do Torneo Final"],
         ties=[(0, T(CF, 2), Wn(3, "C-INI")), (1, MD(9, 0, 0), MD(9, 0, 1))],
         groups=[[T(CF, 1), T(CF, 1)]], rtie=[(0, 2, 3), (1, 2, 3)]),
    # U8: the promedio's tie-break as the real one (reg. 2021 art. 8 I): only when the last safe and the first relegated are
    # level; two matches "en régimen de puntos" (the better goal difference per match at home in the 2nd), a third
    # match when level on points (fl26swiss mode 12, promser) [adaptacao: the third has no extra time, penalties only --
    # one regulation for the three, and the first two may end level]
    dict(code="PROM-P", name="Desempate do promedio", host=P, et=False, pens=True, tier=1, fill="11-30",
         rounds=[(1, 0, "12-09", None), (1, 0, "12-13", None), (1, 0, "12-16", None)],
         names=["1º jogo", "2º jogo", "3º jogo"],
         ties=[(0, MD(11, 0, 1), MD(11, 0, 0)), (1, MD(11, 0, 0), MD(11, 0, 1)), (2, MD(12, 0, 0), MD(12, 0, 1))],
         groups=[[T(P, 1)]], rtie=[]),
    dict(code="PROM-S", name="Desempate do promedio", host=S, et=False, pens=True, tier=2, fill="11-16",
         rounds=[(1, 0, "11-22", None), (1, 0, "11-26", None), (1, 0, "11-29", None)],
         names=["1º jogo", "2º jogo", "3º jogo"],
         ties=[(0, MD(11, 0, 1), MD(11, 0, 0)), (1, MD(11, 0, 0), MD(11, 0, 1)), (2, MD(12, 0, 0), MD(12, 0, 1))],
         groups=[[T(S, 1)]], rtie=[]),
    # the Divisional D (3.4): the 8 best, one match at a neutral ground, then the definition: the regular phase's winner v
    # the play-off's winner [stage 2 C: no definition when they are the same club]
    dict(code="D-PO", name="Playoffs", host=D, et=False, pens=True, tier=4, fill="11-09", flags=2 | 64,
         rounds=[(1, 0, "11-14", None), (1, 0, "11-21", None), (1, 0, "11-28", None), (1, 0, "12-05", None)],
         names=["Quartas de final", "Semifinais", "Final", "Definição"],
         ties=[(0, T(D, 1), T(D, 8)), (0, T(D, 4), T(D, 5)), (0, T(D, 2), T(D, 7)), (0, T(D, 3), T(D, 6)),
               # mode 9 + TC_F_SAMEWIN: no definition when the regular phase's winner won the play-off too (it goes up)
               (1, Wn(0), Wn(1)), (1, Wn(2), Wn(3)), (2, Wn(4), Wn(5)), (3, MD(9, 0, 0), MD(9, 0, 1))],
         groups=[[T(D, 1), Wn(6)]], rtie=[(7, 3, 4)]),
    # ---- stage 3 (25/11/2026) ----
    # the Copa de la Liga (3.6): the 16 of the Primera, seeded by the annual table of the year before (0xA: the clubs still in the
    # league, in that order; the promoted last, strongest squad first -- 0x9), 1v16 ... one match, penalties, January. The bracket
    # keeps 1 and 2 apart until the final: the round-of-16 ties come 1v16, 2v15 ... 8v9 (reseed), the quarter-finals pair 1v16 with
    # 8v9, 4v13 with 5v12, 2v15 with 7v10, 3v14 with 6v11. [adaptacao: no neutral ground in the engine: the first named plays at
    # home] It needs last year's table: the first season (2026) has none, so it is played from 2027.
    dict(code="CLL", name="Copa de la Liga", own=True, item="Eliminatórias", host=P,   # 01/12/2026: a competition of its own (the user)
         et=False, pens=True, tier=1, fill="01-08", flags=0,
         rounds=[(1, 1, "01-11", None), (1, 0, "01-17", None), (1, 0, "01-24", None), (1, 0, "01-29", None)],
         names=["Oitavas de final", "Quartas de final", "Semifinais", "Final"],
         ties=[(0, Sd(f[2 * i]), Sd(f[2 * i + 1])) for i in range(8) for f in [[LY(P, n) for n in range(1, 14)] + [SQ(P, n) for n in range(1, 4)]]]
              + [(1, Wn(0), Wn(7)), (1, Wn(3), Wn(4)), (1, Wn(1), Wn(6)), (1, Wn(2), Wn(5)),
                 (2, Wn(8), Wn(9)), (2, Wn(10), Wn(11)), (3, Wn(12), Wn(13))],
         rtie=[]),
    # the Supercopa (3.7): the champion of the definition v the champion of the Intermedio, one match on 1 February; the same
    # club twice: the Intermedio's runner-up (the Recopa's pattern in Peru: the group lists the three sources). 2026: the real sides (copas.SUP_2026).
    dict(code="SUP", name="Supercopa Uruguaya", own=True, item="Final", host=P, et=True, pens=True, tier=1, fill="01-02", flags=2,   # 01/12/2026: drawn on 02/01; a competition of its own, as the other countries' (the user)
         rounds=[(1, 0, "02-01", None)], names=["Final"],
         ties=[(0, Cw("DEF", 2), ("cl1", 0, 0))],
         groups=[[Cw("DEF", 2), Cw("INT-F", 2), Cw("INT-F", 3)]], rtie=[]),
]


def ofi_cups(by):
    """ONE cup for the OFI's finals (3.8, circulars 2775/2829; 59 ids, 25/11/2026): round 1 the zones' finals of the 3
    split sectors (one match), round 2 the 17 departmental finals Capital v Interior in two legs (Flores' champion goes
    direct); an item of every OFI league's popup"""
    deps = collections.OrderedDict()
    for n in by:                       # "OFI Flores", "OFI <department> Capital|Interior", "... A|B" (the split sectors)
        m = re.match(r"^OFI (.+?)(?: (Capital|Interior))?(?: [AB])?$", n)
        if m:
            deps.setdefault(m.group(1), {}).setdefault(m.group(2) or "Capital", []).append(n)
    ties, champ, keep = [], {}, []
    for dep, sec in deps.items():
        for setor, lgs in sec.items():
            if len(lgs) == 1:
                champ[(dep, setor)] = T(lgs[0], 1)
            else:
                a, b = sorted(lgs)
                champ[(dep, setor)] = Wn(len(ties))
                ties.append((0, T(a, 1), T(b, 1)))
    for dep, sec in deps.items():
        if "Interior" in sec:
            # the Capital's representative named first = home in the 2nd leg; TC_F_ALTHOME (128) swaps the sides in odd
            # years: 2026's first leg at the Interior's (circular 2775), 2027's at the Capital's (2829), alternating since
            keep.append(Wn(len(ties)))              # stage 3: the departmental champion, kept for the next year's Copa A
            ties.append((1, champ[(dep, "Capital")], champ[(dep, "Interior")]))
        else:
            keep.append(next(iter(champ[(dep, s)] for s in sec)))          # a department of one sector (Flores): its league's champion
    hosts = [dept_host(sec) for sec in deps.values()]          # the finals are an item of each department's popup (its host league)
    cup = dict(code="OFI-F", name="Finais OFI", host=hosts[0], hosts=hosts, et=False, pens=True, tier=5, fill="11-30",
               flags=128, rounds=[(1, 0, "12-06", None), (2, 0, "12-13", "12-20")],
               names=["Finais das zonas", "Finais departamentais"], ties=ties, rtie=[], keep=keep)
    return [cup], deps


def dept_host(sec):
    """the league that stands for a department in the lists: its Capital's (the first zone when the Capital is split)"""
    return sorted(sec["Capital"])[0] if "Capital" in sec else sorted(next(iter(sec.values())))[0]


def dept_name(dep):
    return "OFI %s" % dep


def nk(n):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower())


def abbr(dep):
    return re.sub(r"[^A-Z]", "", "".join(w[0].upper() for w in dep.split()))[:3] + str(len(dep))


def apply(pl, root, base, log=print):
    """the rules on a world just built: its tables (root/common/etc/pesdb) and its world file (root/fl26world.txt)"""
    by = {L["name"]: L for L in pl["leagues"]}
    for n in (P, S, C1, D):
        if n not in by:
            raise B.BuildError("uruguai: the recipe has no %r" % n)
    db = os.path.join(root, "common", "etc", "pesdb")
    comp, regs, ents = (M.load(db, n) for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"))
    rows = [regs[i * M.REG:(i + 1) * M.REG] for i in range(len(regs) // M.REG)]
    crow = [comp[i * M.COMP:(i + 1) * M.COMP] for i in range(len(comp) // M.COMP)]
    ours = {M.comp_cid(x) for x in crow if M.code_of(x).startswith(CODE)}
    if ours:
        crow = [x for x in crow if M.comp_cid(x) not in ours]
        rows = [x for x in rows if M.reg_cid(x) not in ours]
        comp, regs = bytearray(b"".join(crow)), bytearray(b"".join(rows))
        log("a run before: %d competition(s) taken out first" % len(ours))
    used_r = {int.from_bytes(x[M.R_ID:M.R_ID + 2], "little") for x in rows}
    used_c = {M.comp_cid(x) for x in crow}
    top = max(L["cid"] for L in pl["leagues"])
    free_r = (x for x in range(300, 2000) if x not in used_r)
    free_c = (x for x in range(1, M.CID_LIMIT) if x not in used_c and x > top)
    src = next(x for x in rows if int.from_bytes(x[M.R_ID:M.R_ID + 2], "little") == E.LIB_QUAL)
    libc = next(x for x in crow if M.comp_cid(x) == E.LIB_CID)
    lines, rid_of, new_c, new_r = [], {}, bytearray(), bytearray()

    # ---- 1. the cups: one competition and one regulation each (a copy of the Libertadores qualifying round)
    ofi, deps = ofi_cups(by)
    from . import copas
    from . import selecciones
    cups = [dict(c) for c in CUPS] + ofi + copas.cups(by, deps, P, S, D, C1, C2, C3, CF) + selecciones.cups(by)
    tg_id = {}        # (cup code, group) -> the tgroup id
    for c in cups:
        for q, tgd in enumerate(c.get("tgroups") or []):
            tg_id[(c["code"], q)] = len(tg_id)
    for c in cups:
        host = by[c["host"]]
        cid, r = next(free_c), next(free_r)
        hc = next(x for x in crow if M.comp_cid(x) == host["cid"])
        row = bytearray(libc)
        M.set_comp_cid(row, cid)
        M.put(row, M.CODE_OFF, (CODE + c["code"].replace("-", ""))[:M.COMP - M.CODE_OFF - 1], M.COMP - M.CODE_OFF)
        row[M.REGION_OFF] = hc[M.REGION_OFF]
        row[6] = (row[6] & ~7) | (hc[6] & 7)
        g = bytearray(src)
        g[M.R_ID:M.R_ID + 2] = r.to_bytes(2, "little")
        M.set_reg_cid(g, cid)
        M.put_names(g, 0, c["name"] if c.get("own") else "%s - %s" % (host["name"], c["name"]) if len(host["name"]) + len(c["name"]) < 60 else c["name"])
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
        if s[0] == "t":
            return 0x10000000 | by[s[1]]["rid"] << 8 | s[2]
        if s[0] == "r":
            return 0x40000000 | s[1] << 8 | s[2]
        if s[0] == "half":
            return 0x70000000 | s[1] << 8 | s[2]
        if s[0] == "md":
            return 0x80000000 | s[1] << 16 | s[2] << 8 | s[3]
        if s[0] == "uy":
            return 0x80000000 | 7 << 16 | s[1] << 8 | s[2]
        if s[0] == "ly":
            return 0xA0000000 | by[s[1]]["rid"] << 8 | s[2]
        if s[0] == "sq":
            return 0x90000000 | by[s[1]]["rid"] << 8 | s[2]
        if s[0] == "cw":
            return 0xB0000000 | rid_of[s[1]] << 8 | s[2]
        if s[0] == "cl1":
            return 0xE0010000 | s[1] << 8
        if s[0] == "tg":                         # the n-th place of a group table (tgroup <id>): s[1] = (cup code, group)
            return 0xD0000000 | tg_id[s[1]] << 8 | s[2]
        if s[0] == "gd":                         # a seat of a drawn group (fl26swiss gd_member)
            return 0xE0020000 | s[1] << 8 | s[2]
        if s[0] == "kp":                         # a club the cup kept the year before (mode 13)
            return 0x80000000 | 13 << 16 | (rid_of[s[1]] - 256) << 8 | s[2]
        if s[0] == "kpl":                        # a kept club, this year's set when made, else last year's (mode 15)
            return 0x80000000 | 15 << 16 | (rid_of[s[1]] - 256) << 8 | s[2]
        if s[0] == "fb":                         # the first of the cup's group g that gives a club (mode 14)
            return 0x80000000 | 14 << 16 | s[1] << 8
        if s[0] == "fx":                         # a fixed club (team id)
            return 0x50000000 | s[1]
        if s[0] == "ly":
            return 0xA0000000 | by[s[1]]["rid"] << 8 | s[2]
        base_ = 0x20000000 if s[0] == "w" else 0x30000000
        other = rid_of[s[2]] if s[2] and s[2] != cup["code"] else 0
        return base_ | other << 8 | s[1]

    # the Copa AUF's amateur route: the OFI's ten of the Copa A, else (the first season) the real ten of 2026 as fixed clubs
    idx_o = copas.ofi_index(by)
    fx10 = [copas.find_team(idx_o, copas.A_DEP.get(lb), re.sub(r"\s*\(.*", "", lb), lb) for lb in copas.AUF_OFI_2026]
    if None in fx10:
        log("uruguai: AUF 2026's OFI clubs not found: %s" % [lb for lb, t in zip(copas.AUF_OFI_2026, fx10) if t is None])
    for c in cups:
        if c["code"] == "AUFA":
            for i in range(10):
                c["groups"][3 + i] = [c["groups"][3 + i][0]] + ([("fx", fx10[i])] if fx10[i] else [])
    tg_pending, keeps = [], []
    for c in cups:
        host = by[c["host"]]
        v = [c["rid"], wd(c["fill"]), c["tier"] | (1 | c.get("flags", 0)) << 8 | c.get("flags2", 0) << 28, len(c["rounds"])]
        for legs, reseed, d1, d2 in c["rounds"]:
            v += [legs | (0x10 if reseed else 0), wd(d1), wd(d2) if d2 else 0]
        v.append(len(c["ties"]))
        for rd, a, b in c["ties"]:
            v += [rd, enc(a, c), enc(b, c)]
        if c.get("groups"):
            v.append(len(c["groups"]))
            for g in c["groups"]:
                v += [len(g)] + [enc(x, c) for x in g]
        lines.append("sline fl26_swiss_tcup " + " ".join(str(x) for x in v))
        if c.get("under") and c.get("tgroups"):   # 01/12/2026: a group stage -- one item of the main cup, its groups as pages (gstage, below)
            pass
        elif c.get("under"):    # a part of a cup (AUF's groups and amateur route, the A's and B's groups): an item of the main cup's popup
            lines.append("lphase %d %d 1" % (rid_of[c["under"]], c["rid"]))
            lines.append("lpname %d %s" % (c["rid"], c.get("item", c["name"])))
        elif c.get("own"):    # a competition of its own: its knockout is the first item of its own menu
            lines.append("lphase %d %d 1" % (c["rid"], c["rid"]))
            lines.append("lpname %d %s" % (c["rid"], c.get("item", "Chave")))
        else:                 # an item of its league's popup
            for h_ in c.get("hosts") or [c["host"]]:
                lines.append("lphase %d %d 1" % (by[h_]["rid"], c["rid"]))
            lines.append("lpname %d %s" % (c["rid"], c["name"]))
        for k, nm in enumerate(c["names"]):
            lines.append("lpname %d %s" % (0xC000 + c["rid"] * 8 + k, nm))
        for q, tgd in enumerate(c.get("tgroups") or []):
            tg_pending.append((c, tg_id[(c["code"], q)], tgd))
        if c.get("keep"):
            keeps.append((c, c["keep"]))
    for code, pairs in copas.given(by, P).items():          # 2026's real sides (fl26_swiss_tcupy): the cups of January
        if code in rid_of and pairs and None not in [x for pr in pairs for x in pr]:
            lines.append("sline fl26_swiss_tcupy %d 2026 %d %s" % (rid_of[code], len(pairs), " ".join(
                "%d %d" % (enc(("fx", a), {"code": ""}), enc(("fx", b), {"code": ""})) for a, b in pairs)))
        elif code in rid_of:
            log("uruguai: the real 2026 sides of %s: a club not found" % code)
    gs_pend = {}
    for c, tid, tgd in tg_pending:      # a group stage's tables: the cup's ties are its matches (tgroup, as the Peru's)
        users = [rid_of[x] for x in tgd["keyfor"]]
        ix = tgd["ties"]
        lines.append("sline fl26_swiss_tgroup %d %d %d %d %s %d %s" % (
            tid, c["rid"], tgd["mode"], len(users), " ".join(str(x) for x in users), len(ix), " ".join(str(i) for i in ix)))
        if c.get("under"):   # 01/12/2026: a page of the cup's group stage (gstage), not an item of a league's popup -- the Segunda's
            gs_pend.setdefault(c["code"], (c, []))[1].append(tid)   # 8 "Copa A - Grupo" items took its popup to 16 rows and the game fell
            continue
        # an item of a league's popup (where a table screen exists: the cup of its own has none)
        lines.append("lphase %d %d 4" % (by[tgd.get("host", c["host"])]["rid"], K.TGV_BASE + tid))
        lines.append("lpname %d %s" % (0xBF00 + K.TGV_BASE + tid, tgd["item"]))
    for c, kp in keeps:                 # what a cup keeps when it is over (the Copa A's ten, the B's four, the OFI's 18)
        lines.append("sline fl26_swiss_keep %d %d %s" % (c["rid"], len(kp), " ".join(str(enc(x, c)) for x in kp)))
    # the draws of the groups (fl26_swiss_gdraw / gdrawreal) and the Copa B's skip-list: not the clubs of the A
    unmatched = []
    for d_ in copas.gdraws(by, deps, P, S, D):
        fld = [(enc(a, {"code": ""}), enc(b, {"code": ""}) if b else 0) for a, b in d_["fields"]]
        if len(fld) != d_["ng"] * d_["sz"]:
            log("uruguai: draw %d has %d club(s) for %d groups of %d: left out" % (d_["id"], len(fld), d_["ng"], d_["sz"]))
            continue
        lines.append("sline fl26_swiss_gdraw %d %d %d %d %d %s" % (d_["id"], d_["seed"], d_["ng"], d_["sz"], len(fld),
                                                                   " ".join("%d %d" % x for x in fld)))
        if d_.get("real") is not None:
            lines.append("sline fl26_swiss_gdrawreal %d 2026 %d %s" % (d_["id"], len(d_["real"]), " ".join("%d %d %d" % x for x in d_["real"])))
        unmatched += d_.get("miss") or []
    if unmatched:
        log("uruguai: clubs of the OFI cups not found in the world: %s" % unmatched)
    lines.append("sline fl26_swiss_skip %d 10 %s" % (rid_of["OFI-F"], " ".join(str(enc(("kpl", "CA-K", i), {"code": ""})) for i in range(1, 11))))
    sk = [("kp", "CA-K", i) for i in range(1, 11)] + [("kp", "CB-K", i) for i in range(1, 5)] + [("kp", "OFI-F", i) for i in range(1, 1 + len(ofi[0]["keep"]))]
    lines.append("sline fl26_swiss_skip %d %d %s" % (rid_of["CB-G"], len(sk), " ".join(str(enc(x, {"code": ""})) for x in sk)))
    # the categories of the one-match ties of the Copa AUF: the higher is at home (P, S 0; the C 1; the D 2; the OFI 3)
    cat = [(by[P]["rid"], 0), (by[S]["rid"], 0)] + [(by[n]["rid"], 1) for n in (C1, C2, C3, CF)] + [(by[D]["rid"], 2)]
    cat += [(by[n]["rid"], 3) for n in by if n.startswith("OFI ")]
    lines.append("sline fl26_swiss_cat %d %s" % (len(cat), " ".join("%d %d" % x for x in cat)))
    log("uruguai: %d cup(s) (%d of the OFI), %d tgroup(s), %d keep list(s)" % (len(cups), len(ofi), len(tg_pending), len(keeps)))
    # ---- 1b. the OFI in the country's list (the user's 25/11/2026 grouping, as Brazil's estaduais and Argentina's Regional):
    # one entry "OFI" -- a competition and a regulation of its own, no clubs, no matches -- behind which the 18 departments stand
    # (fl26swiss lvmenu); a department is its Capital's league (renamed "OFI <department>"), its Interior a zone of it (L1/R1)
    ofi_cid, ofi_rid = next(free_c), next(free_r)
    hc = next(x for x in crow if M.comp_cid(x) == by[P]["cid"])
    row = bytearray(libc)
    M.set_comp_cid(row, ofi_cid)
    M.put(row, M.CODE_OFF, CODE + "OFI", M.COMP - M.CODE_OFF)
    row[M.REGION_OFF] = hc[M.REGION_OFF]
    row[6] = (row[6] & ~7) | (hc[6] & 7)
    g = bytearray(src)
    g[M.R_ID:M.R_ID + 2] = ofi_rid.to_bytes(2, "little")
    M.set_reg_cid(g, ofi_cid)
    M.put_names(g, 0, "OFI - Ligas Departamentais")
    g[M.R_TEAMS] &= ~0x3f
    new_c += row; new_r += g
    regs = bytearray(regs)
    for dep, sec in deps.items():
        rid_h = by[dept_host(sec)]["rid"]
        for i in range(len(regs) // M.REG):
            if int.from_bytes(regs[i * M.REG + M.R_ID:i * M.REG + M.R_ID + 2], "little") == rid_h:
                b = bytearray(regs[i * M.REG:(i + 1) * M.REG])
                M.put_names(b, 0, dept_name(dep))
                regs[i * M.REG:(i + 1) * M.REG] = b
                break
    with contextlib.redirect_stdout(io.StringIO()):
        M.write_tables(root, bytes(comp) + bytes(new_c), bytes(regs) + bytes(new_r), ents)

    # ---- 2. the halves of the Primera: Apertura = rounds 0-14, Clausura = 15-29 (30 rounds, the 2nd reverses the homes)
    rid = by[P]["rid"]
    lines.append("sline fl26_swiss_lhalf 1 %d 0 14 0 0 0" % rid)
    lines.append("sline fl26_swiss_lhalf 2 %d 15 29 0 0 0" % rid)
    for h, nm in ((1, "Apertura"), (2, "Clausura")):
        lines.append("lphase %d %d 4" % (rid, h))
        lines.append("lpname %d %s" % (0xBF00 + h, nm))
    lines.append("lpname %d Tabla Anual" % rid)

    # ---- 3. the mid-year phases (asleep on placeholders until their fill day) and their matches in the tables (izone)
    ent_of = collections.defaultdict(list)
    for i in range(len(ents) // M.ENT):
        e = ents[i * M.ENT:(i + 1) * M.ENT]
        ent_of[M.ent_cid(e)].append(int.from_bytes(e[0:4], "little"))
    late = []
    for lg, fill, after, srcs in MPHASES:
        v = [by[lg]["rid"], wd(fill), by[after]["rid"] if after else 0, len(srcs)] + [enc(x, {"code": "MP"}) for x in srcs]
        lines.append("sline fl26_swiss_mphase " + " ".join(str(x) for x in v))
        ids = ent_of.get(by[lg]["cid"], [])
        late += [by[lg]["rid"], len(ids)] + ids
        host_ = by[P if lg in (IA, IB) else S if lg in (CA, CB) else C1]
        lines.append("lphase %d %d 2" % (host_["rid"], by[lg]["rid"]))
        lines.append("lpname %d %s" % (0x8000 + by[lg]["rid"], lg.replace("Torneo ", "").replace("C ", "")))
    lines.append("jline fl26_join_rlate " + " ".join(str(x) for x in late))
    # U9: the Competencia's series drawn every year (fl26swiss mpdraw); 2026's real series first (the Wikipedia es page)
    tid = {nm: t for nm, t in zip(by[S].get("club_names") or [], by[S].get("teams") or [])}
    ra = [tid.get(n) for n in COMP_2026["A"]]
    rb = [tid.get(n) for n in COMP_2026["B"]]
    if None in ra + rb:
        log("uruguai: Competencia 2026: club(s) not in the Segunda: %s" % [n for n in COMP_2026["A"] + COMP_2026["B"] if n not in tid])
    else:
        lines.append("sline fl26_swiss_mpdraw %d %d 2026 %d %s %d %s" % (by[CA]["rid"], by[CB]["rid"], len(ra),
                     " ".join(str(x) for x in ra), len(rb), " ".join(str(x) for x in rb)))
    # the annual table = the Primera's own + the Intermedio's; the Segunda's accumulated = its own + the Competencia's
    for ph, host in ((IA, P), (IB, P), (CA, S), (CB, S)):
        lines.append("sline fl26_swiss_izone %d 1 %d" % (by[ph]["rid"], by[host]["rid"]))

    # ---- 4. zones: the C's series (L1/R1 in Competition Info), the OFI's split sectors
    zones = [(C1, [C2, C3], ["Serie A", "Serie B", "Serie C"])]
    for dep, sec in deps.items():              # a department: its Capital's league(s), then its Interior's, with L1/R1 between them
        ls_, nm_ = [], []
        for setor in ("Capital", "Interior"):
            lgs = sorted(sec.get(setor, []))
            for j, n in enumerate(lgs):
                ls_.append(n)
                nm_.append(setor if len(lgs) == 1 else "%s %s" % (setor, "AB"[j]))
        if len(ls_) > 1:
            zones.append((ls_[0], ls_[1:], nm_))
    members = []
    for dep, sec in deps.items():            # the OFI's level (lvmenu): the departments; the Interior an item of its department's popup
        h = dept_host(sec)
        members.append(by[h]["rid"])
    lines.append("sline fl26_swiss_lvmenu %d %d %s" % (ofi_rid, len(members), " ".join(str(x) for x in members)))
    # 30/11/2026 (the user's point 2): the OFI selections' 9 series are tables of the Copa Nacional de Selecciones' popup (phase leagues,
    # lphase type 2), not 9 loose competitions of Uruguay's list
    if "SEL" in rid_of:
        for nm in selecciones.SERIES.values():
            if nm in by:
                lines.append("lphase %d %d 2" % (rid_of["SEL"], by[nm]["rid"]))
                lines.append("lpname %d %s" % (0x8000 + by[nm]["rid"], nm.replace("Sel ", "Série ")))
    for host, others, names in zones:
        lines.append("lpname %d %s" % (by[host]["rid"], names[0]))
        for o, nm in zip(others, names[1:]):
            lines.append("lphase %d %d 3" % (by[host]["rid"], by[o]["rid"]))
            lines.append("lpname %d %s" % (by[o]["rid"], nm))

    # ---- 5. Select Team: folders inside Uruguay's level (confsub)
    folds, fsub = [], []

    def folder(name, leagues, parent=0):
        f = len(folds) + 1
        folds.append("%d:%d:0:%s" % (f, parent, name))
        fsub.extend("%d:%d" % (by[n]["slot"], f) for n in leagues if n in by and by[n].get("slot", 255) < 1024)
        return f

    folder("Primera División", [P, IA, IB])
    folder("Segunda División", [S, CA, CB])
    folder("Divisional C", [C1, C2, C3, CF])
    top_ = folder("OFI", [])
    for dep, sec in deps.items():
        folder(dep, [n for lgs in sec.values() for n in sorted(lgs)], top_)
    lines.append("confsub slots=" + ",".join(fsub))
    lines.append("confsubnames " + "|".join(folds))
    log("uruguai: %d mid-year phase(s), %d zone set(s), Select Team folders %d" % (len(MPHASES), len(zones), len(folds)))

    # ---- 6. the New Year (fl26join's regional mover, GUIA 4): tiers, the knockouts' results, the promedio (rprom2)
    #   Primera  16, nobody direct: the promedio's 3 worst down (rprom2, its tie-break PROM-P)
    #   Segunda  14, the table's 1st and 2nd up, SEG-PO's winner up; the promedio's 2 worst down (PROM-S)
    #   C        3 series (zones kept even: rzones), the Torneo Final's champion and C-ASC's winner up, the loser of C-INI's play-out (tie 2) down
    #   D        12, D-PO's definition winner up
    #   OFI      the 38 sector leagues, nobody moves (no access to the AUF): each club's home is its league
    groups_, flags_, homes_ = [], [], []
    tier_of = {P: (1, 16, 0, 0), S: (2, 14, 2, 0), C1: (3, 0, 0, 0), C2: (3, 0, 0, 0), C3: (3, 0, 0, 0), D: (4, 0, 0, 0)}
    ofi_lgs = [n for sec in deps.values() for lgs in sec.values() for n in lgs]
    for n in ofi_lgs:
        tier_of[n] = (5, 0, 0, 0)
    for n, (t, size, up, down) in tier_of.items():
        groups_ += [by[n]["rid"], t, size, up, down, by[n]["slot"]]
        flags_ += [by[n]["rid"], 16]                  # RGF_SIZE: the clubs count follows the list each season
        if t == 5:
            homes_ += [x for tid_ in (by[n].get("teams") or []) for x in (tid_, by[n]["rid"])]
    ties_ = []
    for c in cups:
        for tie, win, lose in c["rtie"]:
            ties_ += [c["rid"], tie, win, lose]
    v = [len(groups_) // 6] + groups_ + [len(homes_) // 2] + homes_ + [0] + [len(ties_) // 4] + ties_ + [0]
    lines.append("jline fl26_join_regional " + " ".join(str(x) for x in v))
    lines.append("jline fl26_join_rflags " + " ".join(str(x) for x in flags_))
    lines.append("jline fl26_join_rzones 1 3 %d %d %d" % (by[C1]["rid"], by[C2]["rid"], by[C3]["rid"]))
    # the promedio: 2 seasons, 2025 from the 2026 pages' "Tabla del descenso" (data/promedio_2025.json; no goal
    # difference there: 0)
    p25 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "promedio_2025.json"), encoding="utf-8"))
    for lg, key, tier, nd, cup in ((P, "primera", 2, 3, "PROM-P"), (S, "segunda", 3, 2, "PROM-S")):
        ids = {nk(nm): t for nm, t in zip(by[lg].get("club_names") or [], by[lg].get("teams") or [])}
        rows_ = []
        for nm, pj_pts in p25[key].items():
            t = ids.get(nk(nm)) or next((x for k_, x in ids.items() if k_.startswith(nk(nm)) or nk(nm).startswith(k_)), None)
            if t is None:
                log("uruguai: promedio 2025: %r is not in the %s" % (nm, lg))
            elif pj_pts:
                rows_ += [t, 2025, pj_pts[1], pj_pts[0], 0]
        lines.append("jline fl26_join_rprom2 %d %d 2 %d %d %d %s" % (by[lg]["rid"], tier, nd, rid_of[cup], len(rows_) // 5,
                                                                    " ".join(str(x) for x in rows_)))
    log("uruguai: New Year: %d league(s), %d home(s), %d tie rule(s), promedio in 2 leagues" %
        (len(groups_) // 6, len(homes_) // 2, len(ties_) // 4))

    # ---- 7. the places (GUIA 3.1, stage 3): the list is handed out in order and a table place passes over a club that has one.
    # Libertadores: URU 1 the definition's champion, URU 2 its runner-up (the loser of the final; with no final the best of the
    # annual table but the champion), URU 4 the Copa AUF's champion (else the annual table), URU 3 the annual table.
    # Sudamericana: URU 1 the champion of a half-year without a place (else the annual table), URU 2 the Intermedio's champion
    # (else the annual table), then the annual table to four. The recipe's own lines of the Primera are replaced.
    pr = by[P]["rid"]
    # position 250 = the cup's runner-up, 251 = the champion of a half-year that has no place (fl26swiss, LAB-URU-3)
    # modern CONMEBOL (27/11/2026): URU 1-2 the groups; URU 3 the Copa AUF's champion in the Libertadores' phase 2 (else the annual table),
    # URU 4 the annual table's 3rd in the phase 1
    uefa = ["uefa %d 0 3 %d" % (rid_of["DEF"], pr), "uefa %d 250 3 %d" % (rid_of["DEF"], pr)]
    lines += uefa

    # ---- write: our lines replace the earlier ones of the same kinds (a world built again keeps none twice)
    keys = ("lphase", "lpname", "sline", "jline", "confsub", "confsubnames")
    path = os.path.join(root, B.MARK)
    def suda(l):
        # the Copa Sudamericana's line (a ccup, comp=9): Uruguay's four places are entry=11:5, 11:6, 11:7, 11:8 (the Primera's annual
        # table). The real ones: URU 1 the champion of a half-year without a place (301:251 -- 301 the definition, 251 = that), URU 2
        # the Intermedio's champion (300:0, a cup's winner), then the annual table; a place the champion has no right to goes to the
        # Primera's next club (alt=<entry>:<league>:<first rank>)
        lp = l.startswith("lpre ") and " single=1" in l and " cup=0 " not in l       # the modern Sudamericana's first stage (1-based alt)
        if lp and " feed=" not in l:
            pass
        elif not (l.startswith("ccup ") and " comp=9 " in l + " "):
            return qualf(l)
        m = re.search(r"entry=([\d:,]+)", l)
        toks = m.group(1).split(",")
        swap = {"%d:5" % pr: "%d:251" % rid_of["DEF"], "%d:6" % pr: "%d:0" % rid_of["INT-F"], "%d:7" % pr: "%d:5" % pr, "%d:8" % pr: "%d:6" % pr}
        alts = []
        if "%d:251" % rid_of["DEF"] not in toks:               # idempotent: a line already swapped keeps its entries
            for i, tk_ in enumerate(toks):
                if tk_ in swap:
                    toks[i] = swap[tk_]
        for i, tk_ in enumerate(toks):
            if tk_ in ("%d:251" % rid_of["DEF"], "%d:0" % rid_of["INT-F"]):
                alts.append("%d:%d:1" % (i + (1 if lp else 0), pr))   # 0-based: fl26_swiss_ccup_alt; an lpre line's are 1-based
        l = l.replace(m.group(0), "entry=" + ",".join(toks))
        l = re.sub(r" alt=[\d:,]+", "", l)
        if lp:
            return l + " alt=" + ",".join(alts)
        return l.replace(" fill=", " alt=" + ",".join(alts) + " fill=", 1)

    def qualf(l):
        # the Libertadores' phase 2 (an lpre line with feed=8) and phase 1: the Copa AUF's champion (cup winner, else the table), the table's 3rd
        if not l.startswith("lpre "):
            return l
        if " feed=" in l:
            return K.retarget(l, {"%d:3" % pr: ("%d:0" % rid_of["AUFK"], pr)})
        if " po=1" in l:
            return K.retarget(l, {"%d:4" % pr: ("%d:3" % pr, 0)})
        return l

    old = [suda(l) for l in open(path, encoding="utf-8").read().splitlines() if l.split(" ", 1)[0] not in keys and l not in lines
           and not re.match(r"^uefa %d \d+ \d+ \d+$" % pr, l) and not re.match(r"^uefa \d+ 0 [349] %d$" % pr, l) and not re.match(r"^uefa \d+ \d+ 9 %d$" % pr, l)]
    gs0 = sum(1 for l in old if l.startswith("sline fl26_swiss_gstage "))   # 01/12/2026: the group stages (gstage) after any of the file
    for k, (code, (c, tids)) in enumerate(gs_pend.items()):
        lines.append("sline fl26_swiss_gstage %d %d %d %s" % (gs0 + k, rid_of[c["under"]], len(tids), " ".join("1 %d" % t for t in tids)))
        lines.append("lpname %d %s" % (0xBE00 + gs0 + k, c.get("item", "Fase de grupos")))
    open(path, "w", encoding="utf-8").write("\n".join(old + lines) + "\n")
    log("uruguai: %d line(s) of the world file" % len(lines))
    selecciones.post(by, root, log)
