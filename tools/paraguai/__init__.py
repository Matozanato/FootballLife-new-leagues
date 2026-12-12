"""Paraguay's own rules (Mod Studio, FL 2027): what a recipe with "country_rules": ["paraguai"] gets after the build has
written the world's tables and its world file -- leaguebuilder.build() calls apply(pl, root, base, log).  It runs AFTER
Uruguay's (the recipe of the shared world lists "uruguai" first), so every list it shares with Uruguay is MERGED, never replaced.
Formats, sources and decisions: D:\\FL26Lab\\GUIA-PARAGUAI-FL27.md (PY1-PY9, 7.1), HANDOFF-PARAGUAI.md.

Stage A of 25/11/2026 (configuration only, the engines of the Uruguay lab):
  Primera   the Apertura (rounds 0-21) and the Clausura (22-43) as halves (lhalf 3, 4); the league's table is the Tabla Acumulada
  B Nacional the 4 groups (L1/R1), the second phase of 8 (mphase: the 2 first of each group) and the semi-finals and final (BN-F)
  Pre Copa  the 17 departmental leagues behind one entry of the country's list (lvmenu), as the OFI
  Select    folders: Primera, Intermedia, B Metropolitana, B Nacional, Primera C, Pre Copa > departments
  New Year  fl26join's regional mover: tiers, the promedio of 3 seasons (rprom2: Primera 2 down, Intermedia 3, B 2), the
            relegation of an Intermedia club by its seat (home: B Metropolitana for Asuncion and up to 50 km, B Nacional else)
Not here yet: the cups (Copa Paraguay, Supercopa, Interligas), the odd/even year alternation, the repechaje, the unscheduled club."""
import collections, contextlib, io, json, os, re, unicodedata
import leaguebuilder as B
import andeskit as K
import mkleague as M
import mkeuropo as E
from argentina import wd, BIT_ET, BIT_PENS

CODE = "FL_PAR_"
HERE = os.path.dirname(os.path.abspath(__file__))
P, IM, BM, C = "Primera División Paraguay", "División Intermedia", "Primera B Metropolitana", "Primera C"
BN = ["Primera B Nacional", "B Nacional Grupo B", "B Nacional Grupo C", "B Nacional Grupo D"]
BN2 = "B Nacional Fase 2"
PRE_FIRST = "Pre Copa "


def T(lg, pos): return ("t", lg, pos)
def Wn(k, cup=None): return ("w", k, cup)
def Ls(k, cup=None): return ("l", k, cup)
def Tg(g, n): return ("tg", g, n)
def H(h, pos): return ("half", h, pos)
def Md(mode, g, slot): return ("md", mode, g, slot)
def Sq(lg, n): return ("sq", lg, n)
def Cwr(rid, k=0): return ("cwr", rid, k)
IZ = ("Interligas Zona A", "Interligas Zona B")


def nk(n):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower())


# clubs that are NOT of Asuncion or up to 50 km of it (the Intermedia relegates by this: B Nacional instead of B Metropolitana)
# [a confirmar: the APF's own list of the seats]
INTERIOR = {nk(x) for x in ("2 de Mayo", "Guaireña", "Atlético Paraguarí", "General Caballero JLM", "Deportivo Santaní",
                            "Sportivo Carapeguá", "Encarnación FC", "Quinceno FC", "15 de Mayo de Itapé")}

# 29/11/2026 (GUIA 7.2): the department of the clubs of the interior that may play the B Nacional -- where one goes when the B Nacional
# (at most 16) leaves it out: its department's Pre Copa. The B Nacional's 14 from Primera_División_B_Nacional_2026_Paraguay.wiki (its table of
# departments and of seats), the Intermedia's interior clubs from División_Intermedia_2026.wiki / Torneo_Apertura_2026 (their seats)
DEPT = {nk(k): v for k, v in {
    "Deportivo Unión": "Ñeembucú", "Guaraní (Fram)": "Itapúa", "12 de Junio (Interior)": "Cordillera", "1º de Setiembre": "Presidente Hayes",
    "Patriotas": "Alto Paraná", "3 de Febrero": "Alto Paraná", "13 de Junio": "Alto Paraná", "R.I. 3 Corrales": "Alto Paraná",
    "Ciudad Nueva": "Alto Paraná", "Pastoreo": "Caaguazú", "Deportivo Británico": "Alto Paraná", "Quinceno FC": "Guairá",
    "Choré Central": "San Pedro", "Guaraní (Minga Guazú)": "Alto Paraná",
    "Guaireña": "Guairá", "Atlético Paraguarí": "Paraguarí", "General Caballero JLM": "Alto Paraná", "Deportivo Santaní": "San Pedro",
    "Sportivo Carapeguá": "Paraguarí", "Encarnación FC": "Itapúa", "2 de Mayo": "Amambay", "15 de Mayo de Itapé": "Guairá",
}.items()}

PALIAS = {nk("Paraguarí"): nk("Atlético Paraguarí"), nk("Martín Ledesma"): nk("General Martín Ledesma"),
          nk("Olimpia (Itá)"): nk("Olimpia de Itá"), nk("1.º de Marzo"): nk("1º de Marzo")}   # the wikis' names -> the recipe's

CUPS = [
    # the semi-finals (the 8 of the second phase: 1st v 4th, 2nd v 3rd) and the final, two legs, penalties (2026: 1-1, 4-2 on penalties);
    # its winner goes up to the Intermedia in an even year (the odd years' repechaje: stage B)
    dict(code="BN-F", name="Fase final", host=BN[0], et=False, pens=True, tier=3, fill="10-30",
         rounds=[(2, 0, "11-04", "11-08"), (2, 0, "11-15", "11-19")], names=["Semifinais", "Final"],
         ties=[(0, T(BN2, 1), T(BN2, 4)), (0, T(BN2, 2), T(BN2, 3)), (1, Wn(0), Wn(1))], rtie=[(2, 2, 0, 1)]),   # even years only: the odd years' champion plays the repechaje
]


def copas(by, pre, cak_rid=None):
    """Copa Paraguay ("la Copa de Todos", GUIA 3.9) and the Supercopa (3.10) on the engines of the Uruguay lab.
    All one match, penalties at once [adaptacao: no neutral ground -- TC_F2_CAT, the club of the lower division at home;
    the Thursdays: no league plays then]; the 3rd place counts for the chain of the Libertadores' place.
      CP-1  Fase 1: the 29 of the B (17) and the C (12) among themselves (13 ties and a triangular), the 17 winners of the
            Pre Copa among themselves (7 ties and a triangular); 2 of each triangular go on -> 24
      CP    Fase 2 (those 24 and the Intermedia's 16: 20 ties), 16 avos (the 20 and the Primera's 12: 16 ties), oitavas,
            quartas, semifinais, 3rd place and final
      SUP   the champion of the Apertura or the Clausura with more points on the Acumulada v the Copa's champion
            (the same club: the title, no match: TC_F_SAMEWIN)"""
    X = [T(BM, i) for i in range(1, 18)] + [T(C, i) for i in range(1, 13)]                 # the B/C block: 29
    U = [T(n, 1) for n in pre]                                                             # the UFI block: 17 Pre Copa winners
    t1 = [(0, X[i], X[25 - i]) for i in range(13)] + [(0, U[i], U[13 - i]) for i in range(7)]
    t1 += [(0, X[26], X[27]), (1, X[27], X[28]), (2, X[28], X[26])]                         # triangular 1: ties 20-22
    t1 += [(0, U[14], U[15]), (1, U[15], U[16]), (2, U[16], U[14])]                         # triangular 2: ties 23-25
    cp1 = dict(code="CP-1", name="Copa Paraguay - Fase 1", own=True, under="CP", item="Fase 1", host=P, et=False, pens=True, tier=1,
               fill="05-28", flags=0, flags2=2, rounds=[(1, 0, d, None) for d in ("06-04", "06-18", "07-02")],
               names=["Primeira rodada", "Segunda rodada", "Terceira rodada"], ties=t1, rtie=[],
               tgroups=[dict(mode=0, keyfor=["CP"], ties=[20, 21, 22], item="Copa Paraguay - Triangular 1", host=BM),
                        dict(mode=0, keyfor=["CP"], ties=[23, 24, 25], item="Copa Paraguay - Triangular 2", host=BN[0])])
    Q = [Wn(i, "CP-1") for i in range(20)] + [Tg(("CP-1", 0), 1), Tg(("CP-1", 0), 2), Tg(("CP-1", 1), 1), Tg(("CP-1", 1), 2)]
    kt = [(0, Q[2 * i], Q[2 * i + 1]) for i in range(4)] + [(0, T(IM, i + 1), Q[8 + i]) for i in range(16)]   # ties 0-19
    kt += [(1, T(P, i + 1), Wn(i)) for i in range(12)] + [(1, Wn(12 + i), Wn(19 - i)) for i in range(4)]       # 20-35
    kt += [(2, Wn(20 + i), Wn(35 - i)) for i in range(8)]                                                       # 36-43
    kt += [(3, Wn(36 + 2 * i), Wn(37 + 2 * i)) for i in range(4)]                                               # 44-47
    kt += [(4, Wn(44), Wn(45)), (4, Wn(46), Wn(47))]                                                            # 48-49
    kt += [(5, Ls(48), Ls(49)), (5, Wn(48), Wn(49))]                                                            # 50 3rd place, 51 final (the last)
    cp = dict(code="CP", name="Copa Paraguay", own=True, item="Chave", host=P, et=False, pens=True, tier=1, fill="07-09",
              flags=0, flags2=2 | 8,
              rounds=[(1, 0, d, None) for d in ("07-23", "08-13", "09-24", "10-22", "11-12", "12-10")],
              names=["Fase 2", "16 avos de final", "Oitavas de final", "Quartas de final", "Semifinais", "3º lugar e final"],
              ties=kt, rtie=[])
    sup = dict(code="SUP", name="Supercopa Paraguay", own=True, item="Final", host=P, et=False, pens=True, tier=1, fill="12-11",
               flags=64, flags2=4, rounds=[(1, 0, "12-13", None)], names=["Final"],
               ties=[(0, Md(9, 1, 0), Md(9, 1, 1))], rtie=[],
               groups=[[H(3, 1), H(4, 1), T(P, 1)], [Md(16, 0, 0), Wn(51, "CP")]])
    # PROM-PY: the promedio's tie-break of the Primera (GUIA 3.4): the last safe v the first relegated when level, one match
    # [adaptacao: no neutral ground, penalties at once; the sides by fl26join's fl26_join_prom_pair, mode 11]
    prom = dict(code="PROM-P", name="Desempate do promedio", own=False, host=P, et=False, pens=True, tier=1, fill="12-07",
                flags=0, flags2=0, rounds=[(1, 0, "12-12", None)], names=["Jogo de desempate"],
                ties=[(0, Md(11, 0, 0), Md(11, 0, 1))], groups=[[T(P, 1)]], rtie=[])
    # REP: the repechaje of the odd years (GUIA 4.1): the B Metropolitana's runner-up v the B Nacional's champion, two legs [a confirmar:
    # the format; penalties at once], the winner up to the Intermedia
    rep_ = dict(code="REP", name="Repechaje", own=False, host=BM, et=False, pens=True, tier=3, fill="11-22", parity=2,
                flags=0, flags2=0, rounds=[(2, 0, "11-26", "12-03")], names=["Repechaje"],
                ties=[(0, T(BM, 2), Wn(2, "BN-F"))], rtie=[(0, 2, 0)])
    out = [cp1, cp, sup, prom, rep_]
    # IL: the Campeonato Nacional de Interligas (3.11): the 36 selections of the two lists, a preliminary of 4 ties (the weakest 8: 4 qualify),
    # the 32 (28 direct + 4), then two-leg rounds and a single-match final; only in even years, compressed into Oct-Dec [adaptacao: the real
    # edition runs Nov-Jan]; the champion and the runner-up are kept for the odd year's New Year (fl26join rkept: Intermedia, B Nacional)
    S = []
    for i in range(18):
        S += [Sq(IZ[0], i + 1), Sq(IZ[1], i + 1)]
    il = [(0, S[28], S[35]), (0, S[29], S[34]), (0, S[30], S[33]), (0, S[31], S[32])]                      # ties 0-3
    il += [(1, S[i], Wn(3 - i)) for i in range(4)] + [(1, S[4 + i], S[27 - i]) for i in range(12)]          # 4-19 (the 16 avos)
    il += [(2, Wn(4 + i), Wn(19 - i)) for i in range(8)]                                                     # 20-27 (oitavas)
    il += [(3, Wn(20 + i), Wn(27 - i)) for i in range(4)]                                                    # 28-31 (quartas)
    il += [(4, Wn(28), Wn(31)), (4, Wn(29), Wn(30))]                                                         # 32-33 (semifinais)
    il += [(5, Wn(32), Wn(33))]                                                                              # 34 (final)
    il_ = dict(code="IL", name="Campeonato Nacional de Interligas", own=True, item="Chave", host=P, et=False, pens=True, tier=1, fill="09-27",
               parity=1, flags=0, flags2=0,
               rounds=[(2, 0, "10-04", "10-11"), (2, 0, "10-18", "10-25"), (2, 0, "11-01", "11-08"), (2, 0, "11-15", "11-22"),
                       (2, 0, "11-29", "12-06"), (1, 0, "12-13", None)],
               names=["Fase preliminar", "16 avos de final", "Oitavas de final", "Quartas de final", "Semifinais", "Final"],
               ties=il, rtie=[], keep=[Wn(34), Ls(34)])
    out.append(il_)
    # SI: the Copa San Isidro de Curuguaty: the Interligas' champion v the champion of the Uruguayan OFI (Copa Nacional de Selecciones), one match
    # [a confirmar: the format and the date; menu "Internacional"]
    if cak_rid:
        out.append(dict(code="SI", name="Copa San Isidro de Curuguaty", own=True, item="Final", host=P, et=False, pens=True, tier=1, fill="12-14",
                        parity=1, intl=True, flags=0, flags2=0, rounds=[(1, 0, "12-20", None)], names=["Final"],
                        ties=[(0, Wn(34, "IL"), Cwr(cak_rid, 0))], rtie=[]))
    return out


def apply(pl, root, base, log=print):
    """the rules on a world just built: its tables (root/common/etc/pesdb) and its world file (root/fl26world.txt)"""
    country = next((lg.get("country") for lg in pl["leagues"] if lg["name"] == P), None)
    by = {lg["name"]: lg for lg in pl["leagues"] if lg.get("country") == country}
    if BM + " Paraguay" in by:
        by[BM] = by[BM + " Paraguay"]
    for n in (P, IM, BM, C, BN2) + tuple(BN):
        if n not in by:
            raise B.BuildError("paraguai: the recipe has no %r" % n)
    pre = [n for n in by if n.startswith(PRE_FIRST)]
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
    path = os.path.join(root, B.MARK)
    old = open(path, encoding="utf-8").read().splitlines()
    tg0 = sum(1 for l in old if l.startswith("sline fl26_swiss_tgroup "))      # Uruguay's ids come first
    def rid_by_code(code):
        for x in crow:
            if M.code_of(x) == code:
                for r_ in rows:
                    if M.reg_cid(r_) == M.comp_cid(x):
                        return int.from_bytes(r_[M.R_ID:M.R_ID + 2], "little")
        return None
    # 30/11/2026 (GUIA-URUGUAI 3.9, PY2): the Uruguayan side is the champion of the OFI's Copa Nacional de Selecciones (FL_URU_SEL), not of
    # the clubs' Copa Nacional A -- that one only stood in while the OFI's cup was not in the world
    cak_rid = rid_by_code("FL_URU_SEL")
    if cak_rid:
        log("paraguai: Copa San Isidro -- the Uruguayan side is the OFI's Copa Nacional de Selecciones champion (regulation %d)" % cak_rid)
    else:
        cak_rid = rid_by_code("FL_URU_CAK")
        if cak_rid:
            log("paraguai: Copa San Isidro -- no OFI cup in this world: the Copa Nacional A's champion stands in")
    if not cak_rid:
        log("paraguai: neither the OFI's cup nor the Uruguayan Copa Nacional A is in this world: no Copa San Isidro")
    cups = [dict(c) for c in CUPS] + copas(by, pre, cak_rid)
    tg_id = {}
    for c in cups:
        for q, tgd in enumerate(c.get("tgroups") or []):
            tg_id[(c["code"], q)] = tg0 + len(tg_id)
    for c in cups:
        host = by[c["host"]]
        cid, r = next(free_c), next(free_r)
        hc = next(x for x in crow if M.comp_cid(x) == host["cid"])
        row = bytearray(libc)
        M.set_comp_cid(row, cid)
        M.put(row, M.CODE_OFF, (CODE + c["code"].replace("-", ""))[:M.COMP - M.CODE_OFF - 1], M.COMP - M.CODE_OFF)
        if not c.get("intl"):                                   # an international cup keeps the Libertadores' region (the menu Internacional)
            row[M.REGION_OFF] = hc[M.REGION_OFF]
            row[6] = (row[6] & ~7) | (hc[6] & 7)
        g = bytearray(src)
        g[M.R_ID:M.R_ID + 2] = r.to_bytes(2, "little")
        M.set_reg_cid(g, cid)
        M.put_names(g, 0, c["name"] if c.get("own") else "%s - %s" % (host["name"], c["name"]))
        g[M.R_TEAMS] &= ~0x3f
        v = int.from_bytes(g[0x10:0x14], "little") & ~((1 << BIT_ET) | (1 << BIT_PENS))
        v |= (1 << BIT_ET if c["et"] else 0) | (1 << BIT_PENS if c["pens"] else 0)
        g[0x10:0x14] = v.to_bytes(4, "little")
        new_c += row; new_r += g
        rid_of[c["code"]] = r
        c["cid"], c["rid"] = cid, r

    # ---- 1b. the Pre Copa in the country's list: one entry (a competition and a regulation of its own, no clubs, no matches)
    # behind which the 17 departmental leagues stand (fl26swiss lvmenu), as the OFI
    pre_cid, pre_rid = next(free_c), next(free_r)
    hc = next(x for x in crow if M.comp_cid(x) == by[P]["cid"])
    row = bytearray(libc)
    M.set_comp_cid(row, pre_cid)
    M.put(row, M.CODE_OFF, CODE + "PRE", M.COMP - M.CODE_OFF)
    row[M.REGION_OFF] = hc[M.REGION_OFF]
    row[6] = (row[6] & ~7) | (hc[6] & 7)
    g = bytearray(src)
    g[M.R_ID:M.R_ID + 2] = pre_rid.to_bytes(2, "little")
    M.set_reg_cid(g, pre_cid)
    M.put_names(g, 0, "Pre Copa - Ligas Departamentais")
    g[M.R_TEAMS] &= ~0x3f
    new_c += row; new_r += g
    with contextlib.redirect_stdout(io.StringIO()):
        M.write_tables(root, bytes(comp) + bytes(new_c), bytes(regs) + bytes(new_r), ents)

    def enc(s, cup=None):
        if s[0] == "t":
            return 0x10000000 | by[s[1]]["rid"] << 8 | s[2]
        if s[0] == "half":
            return 0x70000000 | s[1] << 8 | s[2]
        if s[0] == "md":
            return 0x80000000 | s[1] << 16 | s[2] << 8 | s[3]
        if s[0] == "tg":
            return 0xD0000000 | tg_id[s[1]] << 8 | s[2]
        if s[0] == "sq":
            return 0x90000000 | by[s[1]]["rid"] << 8 | s[2]
        if s[0] == "cwr":
            return 0xB0000000 | s[1] << 8 | s[2]
        other = rid_of[s[2]] if s[2] and not (cup and s[2] == cup["code"]) else 0
        return (0x20000000 if s[0] == "w" else 0x30000000) | other << 8 | s[1]

    tg_pending = []
    for c in cups:
        v = [c["rid"], wd(c["fill"]), c["tier"] | (1 | c.get("flags", 0)) << 8 | c.get("flags2", 0) << 28, len(c["rounds"])]
        for q_, (legs, reseed, d1, d2) in enumerate(c["rounds"]):
            v += [legs | (0x10 if reseed else 0) | ((c.get("parity", 0) << 28) if q_ == 0 else 0), wd(d1), wd(d2) if d2 else 0]
        v.append(len(c["ties"]))
        for rd, a, b in c["ties"]:
            v += [rd, enc(a, c), enc(b, c)]
        if c.get("groups"):
            v.append(len(c["groups"]))
            for g_ in c["groups"]:
                v += [len(g_)] + [enc(x, c) for x in g_]
        lines.append("sline fl26_swiss_tcup " + " ".join(str(x) for x in v))
        if c.get("under"):          # a part of a cup: an item of the main cup's popup
            lines.append("lphase %d %d 1" % (rid_of[c["under"]], c["rid"]))
            lines.append("lpname %d %s" % (c["rid"], c.get("item", c["name"])))
        elif c.get("own"):          # a competition of its own: its knockout is the first item of its menu
            lines.append("lphase %d %d 1" % (c["rid"], c["rid"]))
            lines.append("lpname %d %s" % (c["rid"], c.get("item", "Chave")))
        else:
            lines.append("lphase %d %d 1" % (by[c["host"]]["rid"], c["rid"]))
            lines.append("lpname %d %s" % (c["rid"], c["name"]))
        for k, nm in enumerate(c["names"]):
            lines.append("lpname %d %s" % (0xC000 + c["rid"] * 8 + k, nm))
        for q, tgd in enumerate(c.get("tgroups") or []):
            tg_pending.append((c, tg_id[(c["code"], q)], tgd))
        if c.get("keep"):
            lines.append("sline fl26_swiss_keep %d %d %s" % (c["rid"], len(c["keep"]), " ".join(str(enc(x, c)) for x in c["keep"])))
    gs_tids = []
    for c, tid, tgd in tg_pending:   # a triangular's table: the cup's ties are its matches
        users = [rid_of[x] for x in tgd["keyfor"]]
        ix = tgd["ties"]
        lines.append("sline fl26_swiss_tgroup %d %d %d %d %s %d %s" % (
            tid, c["rid"], tgd["mode"], len(users), " ".join(str(x) for x in users), len(ix), " ".join(str(i) for i in ix)))
        # 01/12/2026: the triangulars are pages of one item of the Copa Paraguay (gstage), not items of the B's popups (the user)
        gs_tids.append(tid)
    # the categories of the one-match ties: the lower division is the higher category and plays at home
    cat = [(by[P]["rid"], 0), (by[IM]["rid"], 1), (by[BM]["rid"], 2), (by[C]["rid"], 3)] + [(by[n]["rid"], 2) for n in BN]
    cat += [(by[n]["rid"], 4) for n in pre]
    lines.append("sline fl26_swiss_cat %d %s" % (len(cat), " ".join("%d %d" % x for x in cat)))

    # ---- 2. the halves of the Primera: Apertura = rounds 0-21, Clausura = 22-43 (4 meetings), the Tabla Acumulada the league's own
    rid = by[P]["rid"]
    lines.append("sline fl26_swiss_lhalf 3 %d 0 21 0 0 0" % rid)
    lines.append("sline fl26_swiss_lhalf 4 %d 22 43 0 0 0" % rid)
    for h, nm in ((3, "Apertura"), (4, "Clausura")):
        lines.append("lphase %d %d 4" % (rid, h))
        lines.append("lpname %d %s" % (0xBF00 + h, nm))
    lines.append("lpname %d Tabla Acumulada" % rid)

    # ---- 3. B Nacional: the 4 groups (L1/R1 in Competition Info), the second phase asleep until its fill day
    ent_of = collections.defaultdict(list)
    for i in range(len(ents) // M.ENT):
        e = ents[i * M.ENT:(i + 1) * M.ENT]
        ent_of[M.ent_cid(e)].append(int.from_bytes(e[0:4], "little"))
    srcs = [T(g, p) for p in (1, 2) for g in BN]
    v = [by[BN2]["rid"], wd("08-18"), 0, len(srcs)] + [enc(x) for x in srcs]
    lines.append("sline fl26_swiss_mphase " + " ".join(str(x) for x in v))
    ids = ent_of.get(by[BN2]["cid"], [])
    late = [by[BN2]["rid"], len(ids)] + ids
    lines.append("lphase %d %d 2" % (by[BN[0]]["rid"], by[BN2]["rid"]))
    lines.append("lpname %d %s" % (0x8000 + by[BN2]["rid"], "Fase 2"))
    lines.append("lpname %d Grupo A" % by[BN[0]]["rid"])
    for o, nm in zip(BN[1:], ("Grupo B", "Grupo C", "Grupo D")):
        lines.append("lphase %d %d 3" % (by[BN[0]]["rid"], by[o]["rid"]))
        lines.append("lpname %d %s" % (by[o]["rid"], nm))

    # ---- 4. the Pre Copa's level (lvmenu): the 17 departments; their names are the leagues' own
    lines.append("sline fl26_swiss_lvmenu %d %d %s" % (pre_rid, len(pre), " ".join(str(by[n]["rid"]) for n in pre)))
    # 30/11/2026: the exhibition leagues that only hold clubs or selections (Interligas Zona A/B, Clubes de las Ligas A/B, Clubes locales 01-12)
    # out of Competition Info's list (fl26swiss cihide): they stood loose in Paraguay's list
    hold = [L["rid"] for n, L in by.items() if L.get("exhibition") and L.get("country") == by[P].get("country")]
    if hold:
        lines.append("sline fl26_swiss_cihide %d %s" % (len(hold), " ".join(str(r) for r in hold)))

    # ---- 5. Select Team: folders inside Paraguay's level (confsub), appended to Uruguay's; ids from 101 so they never meet its
    folds, fsub = [], []

    def folder(name, leagues, parent=0):
        f = 101 + len(folds)
        folds.append((f, parent, name))
        fsub.extend((by[n]["slot"], f) for n in leagues if n in by and by[n].get("slot", 255) < 1024)
        return f

    folder("Primera División", [P])
    folder("División Intermedia", [IM])
    folder("Primera B Metropolitana", [BM])
    folder("Primera B Nacional", BN + [BN2])
    folder("Primera C", [C])
    top_ = folder("Pre Copa", [])
    for n in pre:
        folder(n[len(PRE_FIRST):], [n], top_)

    # ---- 6. the New Year (fl26join's regional mover): tiers, the knockout's winner, the promedio of 3 seasons
    groups_, flags_, homes_ = [], [], []
    tier_of = {P: (1, 12, 0, 0), IM: (2, 16, 2, 0), BM: (3, 0, 2, 0), C: (4, 12, 2, 0)}
    for n in BN:
        tier_of[n] = (3, 0, 0, 0)
    for n in pre:
        tier_of[n] = (5, 0, 0, 0)
    for n, (t, size, up, down) in tier_of.items():
        groups_ += [by[n]["rid"], t, size, up, down, by[n]["slot"]]
        if n in (BM, C) or n in BN or n in pre:
            flags_ += [by[n]["rid"], 16]                  # RGF_SIZE: the clubs count follows the list each season
    # a club's home (the league its seat points to): Asuncion and up to 50 km -> B Metropolitana, else B Nacional's group A;
    # a Pre Copa club stays where it is
    for n in (P, IM, BM, C) + tuple(BN):
        for nm, t in zip(by[n].get("club_names") or [], by[n].get("teams") or []):
            home = by[BN[0]]["rid"] if (n in BN or nk(re.sub(r" \(PAR\)$", "", nm)) in INTERIOR) else by[BM]["rid"]
            homes_ += [t, home]
    for n in pre:
        for t in by[n].get("teams") or []:
            homes_ += [t, by[n]["rid"]]
    ties_ = []
    for c in cups:
        for tie, win, lose, *par in c["rtie"]:
            ties_ += [c["rid"], tie, win, lose | (par[0] << 6 if par else 0)]
    reg = [len(groups_) // 6] + groups_ + [len(homes_) // 2] + homes_ + [0] + [len(ties_) // 4] + ties_ + [0]
    zones_ = [4] + [by[n]["rid"] for n in BN]
    # the promedio of 3 seasons (2024, 2025 from the 2026 pages; no goal difference there: 0), one rule a league
    prom = json.load(open(os.path.join(HERE, "data", "promedio_2024_2025.json"), encoding="utf-8"))
    prom_lines = []
    for lg, key, tier, nd in ((P, "primera", 2, 2), (IM, "intermedia", 3, 3), (BM, "b", 4, 2)):
        ids = {nk(re.sub(r" \(PAR\)$", "", nm)): t for nm, t in zip(by[lg].get("club_names") or [], by[lg].get("teams") or [])}
        rows_ = []
        for nm, d in prom[key].items():
            t = ids.get(PALIAS.get(nk(nm), nk(nm))) or next((x for k_, x in ids.items() if k_.startswith(nk(nm)) or nk(nm).startswith(k_)), None)
            if t is None:
                log("paraguai: promedio: %r is not in the %s" % (nm, lg))
                continue
            for yr in ("2024", "2025"):
                if d[yr]:
                    rows_ += [t, int(yr), d[yr], d["pj"], 0]
        prom_lines.append("jline fl26_join_rprom2 %d %d 3 %d %d %d %s" % (by[lg]["rid"], tier, nd, rid_of["PROM-P"] if lg == P else 0,
                                                                         len(rows_) // 5, " ".join(str(x) for x in rows_)))
    # the odd/even years (GUIA 4.1): the B Metropolitana sends 2 up in an even year, 1 in an odd one (the runner-up plays the repechaje);
    # the Interligas' champion (kept from the even year's final) goes up to the Intermedia and its runner-up down to the B Nacional at
    # the odd year's New Year, leaving the lists of the two Interligas leagues
    prom_lines.append("jline fl26_join_rparity 1 %d 2 1" % by[BM]["rid"])
    if "IL" in rid_of:
        iz = [by[n]["rid"] for n in IZ if n in by]
        # 28/11/2026: the league's club goes up, not its selection: the selections (Interligas) map to the clubs of "Clubes de las Ligas A/B"
        # (leagues of no season, 18 each, in the same order); the clubs leave those leagues (they are the lists the kept club leaves), the selection stays
        pairs = []
        for zn, cn in (("Interligas Zona A", "Clubes de las Ligas A"), ("Interligas Zona B", "Clubes de las Ligas B")):
            if zn in by and cn in by:
                pairs += [x for a, b in zip(by[zn].get("teams") or [], by[cn].get("teams") or []) for x in (a, b)]
        if pairs:
            prom_lines.append("jline fl26_join_rmap %d %s" % (len(pairs) // 2, " ".join(str(x) for x in pairs)))
            iz = [by[n]["rid"] for n in ("Clubes de las Ligas A", "Clubes de las Ligas B") if n in by]
            log("paraguai: %d Interligas selections map to their league's club" % (len(pairs) // 2))
        prom_lines.append("jline fl26_join_rkept 2 %d %d 1 2 %d %s %d %d 2 2 %d %s" % (
            by[IM]["rid"], rid_of["IL"], len(iz), " ".join(str(x) for x in iz), by[BN[0]]["rid"], rid_of["IL"], len(iz), " ".join(str(x) for x in iz)))
        # 29/11/2026 (GUIA 7.2): the B Nacional at most 16 (4 groups of 4); it relegates nobody, so the worst placed staying leave at New Year
        # -- a league's club back to its "Clubes de las Ligas" list (its selection may send it up again), any other to the Pre Copa (tier 5)
        outs = []
        for cn in ("Clubes de las Ligas A", "Clubes de las Ligas B"):
            if cn in by:
                outs += [x for t in by[cn].get("teams") or [] for x in (t, by[cn]["rid"])]
        for n in (P, IM) + tuple(BN):
            for nm, t in zip(by[n].get("club_names") or [], by[n].get("teams") or []):
                d = DEPT.get(nk(re.sub(r" \(PAR\)$", "", nm)))
                if d and PRE_FIRST + d in by:
                    outs += [t, by[PRE_FIRST + d]["rid"]]
                elif n in BN:
                    log("paraguai: B Nacional club %r has no department: if left out it goes to the emptiest Pre Copa" % nm)
        # 04/12/2026: a Pre Copa's own club, gone up and now left out of the B Nacional, goes back to its Pre Copa -- it went to the
        # emptiest one, and the Pre Copa Concepción lost one club a year (3 -> 2 -> 1 by 2030: no league, no matches)
        listed = set(outs[0::2])
        for n in pre:
            for t in by[n].get("teams") or []:
                if t not in listed:
                    outs += [t, by[n]["rid"]]
        prom_lines.append("jline fl26_join_rcap 1 16 5 %d %s" % (len(BN), " ".join(str(by[n]["rid"]) for n in BN)))
        if outs:
            prom_lines.append("jline fl26_join_rcapout %d %s" % (len(outs) // 2, " ".join(str(x) for x in outs)))
    log("paraguai: %d cup(s), %d Pre Copa league(s), %d group(s) in the New Year, %d home(s)" % (len(cups), len(pre), len(groups_) // 6, len(homes_) // 2))

    # ---- 7. the places (GUIA 3.3): Libertadores PAR 1 and 2 the champions of the Apertura and the Clausura by the Acumulada
    # (position 252 / 253 of the Supercopa, which keeps them), PAR 4 the Copa's chain (249: champion, runner-up, 3rd, then the
    # table), PAR 3 the best of the Acumulada with no place; a club that goes down or will not play the Primera has none
    pr = by[P]["rid"]
    sup, cp = rid_of["SUP"], rid_of["CP"]
    # modern CONMEBOL (27/11/2026): PAR 1-2 the Supercopa's places in the groups; PAR 4 the Copa's chain (249: champion, runner-up, 3rd, then the table)
    # in the Libertadores' phase 2, PAR 3 the best of the Acumulada in the phase 1
    uefa = ["uefa %d 252 3 %d" % (sup, pr), "uefa %d 253 3 %d" % (sup, pr)]
    lines += uefa
    lines.append("sline fl26_swiss_parnext %d %d 2" % (pr, by[IM]["rid"]))

    # ---- write: merged into the world file (Uruguay's lines stay)

    def ints(l, head):
        return [int(x) for x in l[len(head):].split()]

    def merge_regional(a, b):
        def parts(v):
            p = 0; out = []
            for w in (6, 2, 3, 4, 2):
                k = v[p]; out.append(v[p + 1:p + 1 + k * w]); p += 1 + k * w
            return out
        v = []
        for w, x, y in zip((6, 2, 3, 4, 2), parts(a), parts(b)):
            z = x + y
            v += [len(z) // w] + z
        return v

    new, seen = [], set()
    for l in old:
        key = " ".join(l.split(" ", 2)[:2])
        if key == "jline fl26_join_regional":
            l = key + " " + " ".join(str(x) for x in merge_regional(ints(l, key), reg)); seen.add("regional")
        elif key == "jline fl26_join_rflags":
            l = l + " " + " ".join(str(x) for x in flags_)
        elif key == "jline fl26_join_rzones":
            v = ints(l, key); l = key + " " + " ".join(str(x) for x in [v[0] + 1] + v[1:] + zones_)
        elif key == "jline fl26_join_rlate":
            l = l + " " + " ".join(str(x) for x in late)
        elif re.match(r"^uefa %d \d+ [34] 0$" % pr, l):
            continue                                               # the recipe's provisional places of the Primera
        elif l.startswith("ccup ") and " comp=9 " in l + " ":
            m = re.search(r"entry=([\d:,]+)", l)
            toks = ["%d:1" % pr if tk_.startswith("%d:" % pr) else tk_ for tk_ in m.group(1).split(",")]   # the Acumulada's best with no Libertadores place
            l = l.replace(m.group(0), "entry=" + ",".join(toks))
        elif l.startswith("lpre "):        # the modern CONMEBOL: phase 2 (feed=8), phase 1, the Sudamericana's first stage
            if " feed=" in l:
                l = K.retarget(l, {"%d:3" % pr: ("%d:249" % cp, pr)})
            elif " po=1" in l:
                l = K.retarget(l, {"%d:4" % pr: ("%d:1" % pr, 0)})
            elif " single=1" in l and " cup=0 " not in l:
                m = re.search(r"entry=([\d:,]+)", l)
                toks = ["%d:1" % pr if tk_.startswith("%d:" % pr) else tk_ for tk_ in m.group(1).split(",")]
                l = l.replace(m.group(0), "entry=" + ",".join(toks))
        elif l.startswith("confsub slots="):
            l = l + "," + ",".join("%d:%d" % (s, f) for s, f in fsub)
        elif l.startswith("confsubnames "):
            l = l + "|" + "|".join("%d:%d:0:%s" % (f, p, n) for f, p, n in folds)
        new.append(l)
    if "regional" not in seen:
        raise B.BuildError("paraguai: the world file has no fl26_join_regional line (Uruguay's rules first)")
    if gs_tids:
        gs0 = sum(1 for l in new if l.startswith("sline fl26_swiss_gstage "))
        lines.append("sline fl26_swiss_gstage %d %d %d %s" % (gs0, rid_of["CP"], len(gs_tids), " ".join("1 %d" % t for t in gs_tids)))
        lines.append("lpname %d Triangulares" % (0xBE00 + gs0))
    new += lines + prom_lines
    open(path, "w", encoding="utf-8").write("\n".join(new) + "\n")
    log("paraguai: %d line(s) added to the world file" % (len(lines) + len(prom_lines)))
