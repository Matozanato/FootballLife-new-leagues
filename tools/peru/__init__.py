"""Peru's own rules (Mod Studio, FL 2027): what a recipe with "country_rules": ["peru"] gets after the build has written
the world's tables and its world file -- leaguebuilder.build() calls apply(pl, root, base, log).
Formats, sources and decisions: D:\\FL26Lab\\GUIA-PERU-FL27.md (P1-P11), HANDOFF-PERU.md.

Skeleton of 23/11/2026 (this file), step 1 of the HANDOFF's list:
1. Liga 1: the Apertura (rounds 0-16) and the Clausura (17-33) as halves (`fl26_swiss_lhalf`, their tables are items of
   the league's popup), the play-offs as a tcup behind an item of the popup (`lphase`).
2. The CONMEBOL places are the recipe's ("europe" of the Liga 1: 1-4 Libertadores, 5-8 Sudamericana, by the annual table).
3. Not here yet (HANDOFF "Falta"): the conditional play-offs (E3), Liga 2/3 phases and knockouts, Copa Peru, Tradicion
   Copera, Copa de la Liga, Recopa, the New Year mover's rules (levels, homes, reserves), Select Team folders."""
import collections, contextlib, io, json, os, re
import leaguebuilder as B
import mkleague as M
import mkeuropo as E
import andeskit as K
from argentina import wd, SEED, BIT_AWAY, BIT_ET, BIT_PENS

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")

HA, HC = 9, 10          # the Liga 1's halves in the world of all the countries (Uruguay 1-2, Paraguay 3-4, Venezuela 5-6, Colombia 7-8)
CODE = "FL_PER_"          # the codes of our competitions: a run before takes them out first
L1 = "Liga 1"


def T(lg, pos): return ("t", lg, pos)
def Wn(k, cup=None): return ("w", k, cup)
def Ls(k, cup=None): return ("l", k, cup)
def H(half, pos): return ("half", half, pos)
def Rk(g, n): return ("r", g, n)          # the n-th best of group g (the tcup's `groups`)
def PO(g, slot): return ("po", g, slot)   # the Liga 1 play-offs' sides (fl26swiss po_slot: the 5 cases of GUIA 3.1)


# ---- Liga 2 (GUIA 3.2) and Liga 3 (3.3): the regional groups are leagues; the mid-year phases are leagues that
# fl26swiss fills from the groups' tables (mphase: league, fill day, the league whose table follows, sources, groups).
L2, L2G2 = "Liga 2", "Liga 2 Grupo 2"
L3 = ["Liga 3", "Liga 3 Grupo 2", "Liga 3 Grupo 3", "Liga 3 Grupo 4"]
CA, CB, CC = ("Liga 2 Grupo Campeonato " + x for x in "ABC")
DA, DB = ("Liga 2 Grupo Descenso " + x for x in "AB")
FFA, FFB, FFC, FFD = ("Liga 3 Fase Final " + x for x in "ABCD")
PH2 = (CA, CB, CC, DA, DB)
PH3 = (FFA, FFB, FFC, FFD)
MPHASES = [
    # (league, fill day, the league whose table the fill waits for, the sources, ranked groups, bonus points [(source, pts)])
    # 3.2 7.2.1: the regional leaders and the best 2nd +2, the other 2nd and the 3rds +1; 7.2.2: the 9ths -1 (the points are
    # a byte: a 9th with no point yet shows 0, see lbonus)
    (CA, "09-01", L2, [T(L2, 1), T(L2G2, 3), T(L2, 4), T(L2G2, 6)], [], [(T(L2, 1), 2), (T(L2G2, 3), 1)]),
    (CB, "09-01", L2, [T(L2G2, 1), T(L2, 3), T(L2G2, 4), T(L2, 6)], [], [(T(L2G2, 1), 2), (T(L2, 3), 1)]),
    (CC, "09-01", L2, [T(L2, 2), T(L2G2, 2), T(L2, 5), T(L2G2, 5)], [[T(L2, 2), T(L2G2, 2)]],
     [(Rk(0, 1), 2), (Rk(0, 2), 1)]),
    (DA, "09-01", L2, [T(L2, 7), T(L2G2, 8), T(L2, 9)], [], [(T(L2, 9), -1)]),
    (DB, "09-01", L2, [T(L2G2, 7), T(L2, 8), T(L2G2, 9)], [], [(T(L2G2, 9), -1)]),
    # 3.3: +2 to the regional group's 1st, +1 to its 2nd
    (FFA, "10-19", L3[0], [T(L3[0], 1), T(L3[1], 2), T(L3[0], 3), T(L3[1], 4)], [], [(T(L3[0], 1), 2), (T(L3[1], 2), 1)]),
    (FFB, "10-19", L3[0], [T(L3[1], 1), T(L3[0], 2), T(L3[1], 3), T(L3[0], 4)], [], [(T(L3[1], 1), 2), (T(L3[0], 2), 1)]),
    (FFC, "10-19", L3[0], [T(L3[2], 1), T(L3[3], 2), T(L3[2], 3), T(L3[3], 4)], [], [(T(L3[2], 1), 2), (T(L3[3], 2), 1)]),
    (FFD, "10-19", L3[0], [T(L3[3], 1), T(L3[2], 2), T(L3[3], 3), T(L3[2], 4)], [], [(T(L3[3], 1), 2), (T(L3[2], 2), 1)]),
]
# the New Year's mover, next step: the last of each descent group goes down to the Liga 3 (GUIA 1)
DOWN = [(DA, 1), (DB, 1)]


# The knockouts. Liga 1 play-offs (GUIA 3.1, E3): the field is the half champions (only if among the annual table's first 8)
# and the annual 1st and 2nd, five cases (fl26swiss po_slot, the group below: Apertura's champion, Clausura's, the annual
# 1st..8th): four clubs 1v4 and 2v3 then the final; three, the best direct to the final; two, the final only; one club that
# won both halves is the champion and the others play 3rd v 4th and the winner v the 2nd. Two legs, level on aggregate to
# penalties, no extra time. Dates [a confirmar]: the Liga 1 ends 22/11, the play-offs end 13/12 (2026).
CUPS = [
    dict(code="L1-PO", name="Playoffs", host=L1, et=False, pens=True, tier=1, fill="11-22",
         rounds=[(2, 0, "11-28", "12-02"), (2, 0, "12-06", "12-13")], names=["Semifinais", "Final"],
         groups=[[H(HA, 1), H(HC, 1)] + [T(L1, p) for p in range(1, 9)]],
         ties=[(0, PO(0, 0), PO(0, 1)), (0, PO(0, 2), PO(0, 3)), (1, PO(0, 4), PO(0, 5))], rtie=[]),
    # Liga 2 play-offs (3.2, 7.3.1-7.3.4). Semi-finals: the leaders of A, B, C and the best 2nd of the three, all by the
    # ACCUMULATED table (TC_F_ACCUM), reseeded 1v4, 2v3, two legs (the better placed decides at home: the 2nd leg).
    # Final (two legs, the better by the accumulated at home in the 2nd leg: TC_F_HOME2; the champion goes up) and the
    # repechage (the semi-finals' losers) in one round; then the 2nd place's match: the final's loser (at home) v the
    # repechage's winner, one match, penalties; its winner goes up. Days [a confirmar].
    # rtie: (tie, tier of the winner, tier of the loser), the New Year's mover (next step)
    dict(code="L2-PO", name="Playoffs", host=L2, et=False, pens=True, tier=2, fill="10-12", flags=8 | 16,
         rounds=[(2, 1, "10-16", "10-20"), (2, 0, "10-24", "10-28"), (1, 0, "11-01", None)],
         names=["Semifinais", "Final e repescagem", "Jogo pelo 2º lugar"],
         ties=[(0, T(CA, 1), T(CB, 1)), (0, T(CC, 1), Rk(0, 1)),
               (1, Wn(0), Wn(1)), (1, Ls(0), Ls(1)),
               (2, Ls(2), Wn(3))],
         groups=[[T(CA, 2), T(CB, 2), T(CC, 2)]], rtie=[(2, 1, 0), (4, 1, 0)]),
    # Liga 3 (3.3): quarter-finals 1A v 2B, 1B v 2A, 1C v 2D, 1D v 2C (the 2nd hosts the 1st leg: it is named last), semi-finals
    # (winners 1 v 2, 3 v 4) and final in two legs, the better by the accumulated table at home in the 2nd leg; level on
    # aggregate to penalties. Its champion goes up
    dict(code="L3-PO", name="Playoffs", host=L3[0], et=False, pens=True, tier=3, fill="11-16", flags=8 | 16,
         rounds=[(2, 0, "11-21", "11-25"), (2, 0, "11-28", "12-02"), (2, 0, "12-06", "12-10")],
         names=["Quartas de final", "Semifinais", "Final"],
         ties=[(0, T(FFA, 1), T(FFB, 2)), (0, T(FFB, 1), T(FFA, 2)), (0, T(FFC, 1), T(FFD, 2)), (0, T(FFD, 1), T(FFC, 2)),
               (1, Wn(0), Wn(1)), (1, Wn(2), Wn(3)), (2, Wn(4), Wn(5))], rtie=[(6, 2, 0)]),
]


def apply(pl, root, base, log=print):
    """the rules on a world just built: its tables (root/common/etc/pesdb) and its world file (root/fl26world.txt)"""
    by = {L["name"]: L for L in pl["leagues"]}
    if L1 not in by:
        raise B.BuildError("peru: the recipe has no %r" % L1)
    liga1 = by[L1]
    db = os.path.join(root, "common", "etc", "pesdb")
    comp, regs, ents = (M.load(db, n) for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"))
    rows = [regs[i * M.REG:(i + 1) * M.REG] for i in range(len(regs) // M.REG)]
    crow = [comp[i * M.COMP:(i + 1) * M.COMP] for i in range(len(comp) // M.COMP)]
    # run again: the competitions of a run before go first, so they are not added twice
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
    pending = {}      # the lists merged into the earlier countries' lines at the end

    # ---- 1. the cups: one competition and one regulation each (a copy of the Libertadores qualifying round)
    from . import copaperu, copas
    cups = [dict(c) for c in CUPS] + copaperu.cups(by) + copas.cups(by, L1, [L2, L2G2], "L1-PO")
    tg_id = {}        # (cup code, group) -> the tgroup id, after the countries before
    path = os.path.join(root, B.MARK)
    old_lines = open(path, encoding="utf-8").read().splitlines()
    tg0 = sum(1 for l in old_lines if l.startswith("sline fl26_swiss_tgroup "))
    for c in cups:
        for q, tgd in enumerate(c.get("tgroups") or []):
            tg_id[(c["code"], q)] = tg0 + len(tg_id)
    for c in cups:
        host = by[c["host"]]
        cid, r = next(free_c), next(free_r)
        hc = next(x for x in crow if M.comp_cid(x) == host["cid"])
        row = bytearray(libc)
        M.set_comp_cid(row, cid)
        M.put(row, M.CODE_OFF, CODE + c["code"].replace("-", ""), M.COMP - M.CODE_OFF)
        row[M.REGION_OFF] = hc[M.REGION_OFF]
        row[6] = (row[6] & ~7) | (hc[6] & 7)
        g = bytearray(src)
        g[M.R_ID:M.R_ID + 2] = r.to_bytes(2, "little")
        M.set_reg_cid(g, cid)
        M.put_names(g, 0, c["name"] if c.get("own") else "%s - %s" % (host["name"], c["name"]))   # a competition of its own: its name alone
        g[M.R_TEAMS] &= ~0x3f
        v = int.from_bytes(g[0x10:0x14], "little") & ~((1 << BIT_AWAY) | (1 << BIT_ET) | (1 << BIT_PENS))
        v |= (1 << BIT_ET if c["et"] else 0) | (1 << BIT_PENS if c["pens"] else 0)
        g[0x10:0x14] = v.to_bytes(4, "little")
        new_c += row; new_r += g
        rid_of[c["code"]] = r
        c["cid"], c["rid"] = cid, r

    def enc(s, cup):        # the tcup's sources (as tools/argentina)
        if s[0] == "seed":
            return SEED | enc(s[1], cup)
        if s[0] == "sq":                         # the n-th club of the league this season, strongest squad first (P11 = 2: a league that never plays)
            return 0x90000000 | by[s[1]]["rid"] << 8 | s[2]
        if s[0] == "t":
            return 0x10000000 | by[s[1]]["rid"] << 8 | s[2]
        if s[0] == "po":                         # the Liga 1 play-offs' side (group, slot)
            return 0xC0000000 | s[1] << 8 | s[2]
        if s[0] == "tg":                         # the n-th place of a group table (tgroup <id>): s[1] = (cup code, group)
            return 0xD0000000 | tg_id[s[1]] << 8 | s[2]
        if s[0] == "cl":                         # a seat of a Copa de la Liga group (fl26swiss cl_member)
            return 0xE0000000 | s[1] << 8 | s[2]
        if s[0] == "cl1":                        # the Recopa's second side (the group lists the three sources)
            return 0xE0010000 | s[1] << 8
        if s[0] == "cw":                         # a cup's winner (2) / runner-up (3) of the final before this calendar year
            return 0xB0000000 | rid_of[s[1]] << 8 | s[2]
        if s[0] == "rk":                         # the n-th of a cup's campaign order
            return 0xF0000000 | rid_of[s[1]] << 8 | s[2]
        if s[0] == "r":                          # the n-th best of a group of the tcup
            return 0x40000000 | s[1] << 8 | s[2]
        if s[0] == "half":                       # Liga 1's Apertura / Clausura table
            return 0x70000000 | s[1] << 8 | s[2]
        base_ = 0x20000000 if s[0] == "w" else 0x30000000
        other = rid_of[s[2]] if s[2] and s[2] != cup["code"] else 0
        return base_ | other << 8 | s[1]

    tg_pending = []
    for c in cups:
        host = by[c["host"]]
        v = [c["rid"], wd(c["fill"]), c["tier"] | (1 | c.get("flags", 0)) << 8, len(c["rounds"])]
        for k, (legs, reseed, d1, d2) in enumerate(c["rounds"]):
            v += [legs | (0x10 if reseed else 0), wd(d1), wd(d2) if d2 else 0]
        v.append(len(c["ties"]))
        for rd, a, b in c["ties"]:
            v += [rd, enc(a, c), enc(b, c)]
        if c.get("groups"):
            v.append(len(c["groups"]))
            for g in c["groups"]:
                v += [len(g)] + [enc(x, c) for x in g]
        lines.append("sline fl26_swiss_tcup " + " ".join(str(x) for x in v))
        if c.get("tgroups"):   # 01/12/2026: a group stage -- one item (gstage, below) with its groups as pages, in place of the cup's item
            pass               # and of one item per group in the league's popup (the Liga 1 asked 20: over the 15 rows the popup holds)
        elif c.get("under"):    # 30/11/2026: a stage of another cup -- an item of that cup's popup, out of Peru's list (the user's point 2)
            lines.append("lphase %d %d 1" % (rid_of[c["under"]], c["rid"]))
            lines.append("lpname %d %s" % (c["rid"], c.get("item", c["name"])))
        elif c.get("own"):    # its knockout is the first item of its own menu
            lines.append("lphase %d %d 1" % (c["rid"], c["rid"]))
            lines.append("lpname %d %s" % (c["rid"], c.get("item", "Chave")))
        else:                 # an item of its league's popup
            lines.append("lphase %d %d 1" % (host["rid"], c["rid"]))
            lines.append("lpname %d %s" % (c["rid"], c["name"]))
        for k, nm in enumerate(c["names"]):
            lines.append("lpname %d %s" % (0xC000 + c["rid"] * 8 + k, nm))
        for q, tgd in enumerate(c.get("tgroups") or []):   # a group stage's tables (E2): the cup's ties are its matches
            tg_pending.append((c, tg_id[(c["code"], q)], tgd))
        log("%-8s comp %3d reg %3d  %d round(s), %d tie(s)  (%s)" % (c["code"], c["cid"], c["rid"], len(c["rounds"]),
                                                                       len(c["ties"]), c["name"]))
    gs_pend = {}
    for c, tid, tgd in tg_pending:
        users = [rid_of[x] for x in tgd["keyfor"]] + [c["rid"]] * 0
        ix = tgd["ties"] if tgd["ties"] is not None else list(range(len(c["ties"])))
        lines.append("sline fl26_swiss_tgroup %d %d %d %d %s %d %s" % (
            tid, c["rid"], tgd["mode"], len(users), " ".join(str(x) for x in users), len(ix), " ".join(str(i) for i in ix)))
        own_ = rid_of[c["under"]] if c.get("under") else c["rid"] if c.get("own") else by[c["host"]]["rid"]
        gs_pend.setdefault(c["code"], (c, own_, []))[2].append(tid)
        continue
        # an item of the host league's popup (where the table screen exists); a cup of its own has the item in its menu too
        for h_ in ([rid_of[c["under"]]] if c.get("under") else [c["rid"]] if c.get("own") else []) + [by[c["host"]]["rid"]]:
            lines.append("lphase %d %d 4" % (h_, K.TGV_BASE + tid))
        lines.append("lpname %d %s" % (0xBF00 + K.TGV_BASE + tid, tgd["item"]))
    with contextlib.redirect_stdout(io.StringIO()):
        M.write_tables(root, bytes(comp) + bytes(new_c), bytes(regs) + bytes(new_r), ents)

    # ---- 1b. the groups (Liga 2 Grupo 2, Liga 3 Grupo 2-4: zones of their league, L1/R1 between them in Competition
    # Info) and the mid-year phases (mphase: filled by fl26swiss from the groups' tables, asleep on placeholders until then)
    zone_of = {}
    for n, L in by.items():
        m = re.match(r"^(.*) Grupo (\S+)$", n)
        # 30/11/2026: Peru's own only -- the whole world's names made Colombia's "Primera C Grupo 1..27" zones of Paraguay's "Primera C"
        if m and m.group(1) in by and m.group(2).isdigit() and L.get("country") == by[m.group(1)].get("country") == by[L1].get("country"):
            zone_of[L["rid"]] = (by[m.group(1)]["rid"], m.group(2))
    for r_, (h_, z_) in sorted(zone_of.items()):
        lines.append("lphase %d %d 3" % (h_, r_))
        lines.append("lpname %d Grupo %s" % (r_, z_))
    for h_ in sorted({h for h, _z in zone_of.values()}):
        lines.append("lpname %d Grupo 1" % h_)
    ent_of = collections.defaultdict(list)
    for i in range(len(ents) // M.ENT):
        e = ents[i * M.ENT:(i + 1) * M.ENT]
        ent_of[M.ent_cid(e)].append(int.from_bytes(e[0:4], "little"))
    late = []
    for lg, fill, after, srcs, grps, bonus in MPHASES:
        cup = {"code": "MP"}
        v = [by[lg]["rid"], wd(fill), by[after]["rid"], len(srcs)] + [enc(x, cup) for x in srcs]
        if grps:
            v.append(len(grps))
            for g in grps:
                v += [len(g)] + [enc(x, cup) for x in g]
        lines.append("sline fl26_swiss_mphase " + " ".join(str(x) for x in v))
        # E1: the bonus points (lbonus): the clubs asked of their sources at each table build, nothing stored
        lines.append("sline fl26_swiss_lbonus %d %d %s" % (by[lg]["rid"], len(bonus), " ".join(
            "%d %d" % (enc(sx, cup), pt & 0xffffffff) for sx, pt in bonus)))
        ids = ent_of.get(by[lg]["cid"], [])
        late += [by[lg]["rid"], len(ids)] + ids
        host_ = by[L2 if lg in PH2 else L3[0]]       # an item of the first group's popup (the phase's table)
        lines.append("lphase %d %d 2" % (host_["rid"], by[lg]["rid"]))
        lines.append("lpname %d %s" % (0x8000 + by[lg]["rid"], lg.split(" ", 2)[2]))
    pending["rlate"] = late
    # E1: the accumulated table (Regional + Final phase) of the Liga 2 and of the Liga 3: TC_F_ACCUM keys read it
    lines.append("sline fl26_swiss_lacc " + " ".join(str(by[n]["rid"]) for n in [L2, L2G2] + list(PH2) + L3 + list(PH3)))
    log("peru: %d mid-year phase(s), %d group(s) under their league" % (len(MPHASES), len(zone_of)))

    # ---- 2. the halves: Apertura = rounds 0-16, Clausura = 17-33 (34 rounds; the 2nd leg reverses the homes), each with
    # its own table, items of the Liga 1's popup (lhview); the table of a half counts the league's matches of those rounds
    rid = liga1["rid"]
    lines.append("sline fl26_swiss_lhalf %d %d 0 16 0 0 0" % (HA, rid))
    lines.append("sline fl26_swiss_lhalf %d %d 17 33 0 0 0" % (HC, rid))
    for h, nm in ((HA, "Apertura"), (HC, "Clausura")):
        lines.append("lphase %d %d 4" % (rid, h))
        lines.append("lpname %d %s" % (0xBF00 + h, nm))

    # ---- 2b. Select Team: folders inside Peru's level (confsub): each division's groups and phases under one row, the 25
    # departmental leagues under "Copa Perú"
    folds, fsub = [], []

    def folder(name, leagues, parent=0):
        f = 501 + len(folds)
        folds.append("%d:%d:0:%s" % (f, parent, name))
        fsub.extend("%d:%d" % (by[n]["slot"], f) for n in leagues if n in by and by[n].get("slot", 255) < 1024)
        return f

    folder("Liga 2", [L2, L2G2] + list(PH2))
    folder("Liga 3", L3 + list(PH3))
    # 24/11/2026 (the user): Ligas Departamentais > Fase Regional > the 25 departments (each one's popup: table + knockout).
    # The Fase Nacional is a competition of its own (no league, no club to start a career with), so it has no row here:
    # it is reached from the Competition Info of its clubs
    top = folder("Ligas Departamentais", [])
    folder("Fase Regional", sorted(n for n in by if n.startswith(copaperu.DEP)), top)
    log("peru: Select Team folders: %d, %d league(s) in them" % (len(folds), len(fsub)))

    # ---- 3. the New Year (fl26join's regional pyramid mover, GUIA 1): tiers, sizes, homes by department, the maps, the
    # knockouts' results, the phases' last places, the reserve rule (E4) and the fill by a cup's campaign
    # tiers: Liga 1 (18), Liga 2's two groups (9 + 9), Liga 3's four groups (9 x 4 = 36: P5 completes it), the 25 departments
    groups_, flags_ = [], []
    tier_of = {L1: (1, 18, 0, 2), L2: (2, 9, 0, 0), L2G2: (2, 9, 0, 0)}
    for n in L3:
        tier_of[n] = (3, 9, 0, 2)                 # the 2 last of each regional group go down to the Copa Perú (GUIA 1)
    for n in by:
        if n.startswith(copaperu.DEP):
            tier_of[n] = (4, 0, 0, 0)
    for n, (t, size, up, down) in tier_of.items():
        groups_ += [by[n]["rid"], t, size, up, down, by[n]["slot"]]
        flags_ += [by[n]["rid"], 16 | (32 if n.startswith(copaperu.DEP) and copaperu.P11 == "2" else 0)]   # RGF_SIZE; RGF_HOLD: P11 = 2, a department's league never plays
    dep_league = {n[len(copaperu.DEP):]: by[n]["rid"] for n in by if n.startswith(copaperu.DEP)}
    dep_of = json.load(open(os.path.join(HERE, "departamentos.json"), encoding="utf-8"))
    homes_, tid_of = [], {}
    for n, (t, _s, _u, _d) in tier_of.items():
        names = by[n].get("club_names") or []
        for k, tid in enumerate(by[n].get("teams") or []):
            nm = names[k] if k < len(names) else ""
            tid_of[nm] = tid
            if t == 4:
                homes_.append((tid, by[n]["rid"]))
            elif nm in dep_of and dep_of[nm] in dep_league:
                homes_.append((tid, dep_league[dep_of[nm]]))
            else:
                log("peru: club %r of %s has no department: no home" % (nm, n))
    maps_ = []
    for dep, rid_ in sorted(dep_league.items()):
        g3 = L3[copaperu.REGION[dep] - 1]
        maps_ += [rid_, by[g3]["rid"], by[L2 if copaperu.REGION[dep] in (1, 3) else L2G2]["rid"]]
    ties_ = []
    for c in cups:
        for tie, win, lose in c["rtie"]:
            ties_ += [c["rid"], tie, win, lose]
    res_ = []
    for nm, par in json.load(open(os.path.join(HERE, "reservas.json"), encoding="utf-8")).items():
        if nm in tid_of and par in tid_of:
            res_ += [tid_of[nm], tid_of[par]]
        else:
            log("peru: reserve %r / first team %r: not in the build" % (nm, par))
    # the Copa de la Liga's groups by proximity: each club's department on a line from the north to the south; the first
    # season's real draw (14/05/2026, the Wikipedia es page, San Marcos added to group I: the world has no withdrawal)
    geo_of_dep = {d: i for i, d in enumerate(copas.GEO)}
    rev_dep = {r_: d for d, r_ in dep_league.items()}
    geo = [(tid, geo_of_dep[rev_dep[h_]]) for tid, h_ in homes_ if h_ in rev_dep]
    for i in range(0, len(geo), 100):
        lines.append("sline fl26_swiss_clgeo %d %s" % (len(geo[i:i + 100]), " ".join("%d %d" % x for x in geo[i:i + 100])))
    lines.append("sline fl26_swiss_clcfg %d 2 %d %d" % (liga1["rid"], by[L2]["rid"], by[L2G2]["rid"]))
    real = json.load(open(os.path.join(HERE, "copa_liga_2026.json"), encoding="utf-8"))
    cl_ = []
    for gi, letter in enumerate("ABCDEFGHIJ"):
        for j, nm in enumerate(real[letter]):
            if nm in tid_of:
                cl_ += [tid_of[nm], gi, j]
            else:
                log("peru: Copa de la Liga 2026: %r is not in the build" % nm)
    lines.append("sline fl26_swiss_clreal 2026 %d %s" % (len(cl_) // 3, " ".join(str(x) for x in cl_)))
    # +2 in the next year's Liga 1 table to the Copa de la Liga's champion (the final before this calendar year)
    lines.append("sline fl26_swiss_lbonus %d 1 %d 2" % (liga1["rid"], enc(("cw", "CLK", 2), {"code": "X"})))
    v = [len(groups_) // 6] + groups_ + [len(homes_)] + [x for h in homes_ for x in h] + [len(maps_) // 3] + maps_         + [len(ties_) // 4] + ties_ + [len(res_) // 2] + res_
    pending["regional"] = v
    pending["rflags"] = flags_
    lines.append("jline fl26_join_rrtop 0")          # a reserve of a Liga 1 club may play in the Liga 2 (GUIA 3.2)
    # the last of each descent group goes down to the Liga 3 (GUIA 1); both are phases of the Liga 2, out of the groups
    pending["rlast"] = [x for dn, _k in DOWN for x in (by[dn]["rid"], 1, 3, 0, 0)]
    # a short tier is filled by a cup's campaign (the reserve rule: the 3rd of the accumulated table goes up in place of a
    # reserve champion or runner-up of the Liga 2; the Liga 3's champion likewise; the Liga 3 completed with the Nacional's best)
    lines.append("jline fl26_join_rfill 1 %d 2 %d 3 %d" % (rid_of["L2-PO"], rid_of["L3-PO"], rid_of["NAC"]))
    log("peru: New Year: %d league(s), %d home(s), %d map(s), %d tie rule(s), %d reserve(s)" %
        (len(groups_) // 6, len(homes_), len(maps_) // 3, len(ties_) // 4, len(res_) // 2))

    # ---- 3. the places (GUIA 3.1): the recipe's "europe" of the Liga 1 (1-4 Libertadores, 5-8 Sudamericana) are the
    # annual table's; the play-offs' 1st-4th [pendente E3: they would decide 1-4 by `uefa <reg> <pos> ...` of the cup]

    # Libertadores (GUIA 3.1): the play-offs' champion first (`uefa <cup> 0 3 <alt>`: its winner, the annual table's next club
    # without a place when it already has one), then the annual 1st-3rd without a place: the builder's 4th is taken out.
    # [adaptacao: the vice, the 3rd and the 4th of the play-offs are the annual table's next, not the final's loser and the
    # semi-finals' losers; the Sudamericana 5th-8th stay the annual table's]
    # (27/11/2026, CONMEBOL review) every association of the template gives the group stage two places and the qualifying two: Peru 1 the play-offs'
    # champion and Peru 2 the annual table's first without a place, Peru 3-4 the table's next two (they were four in the group stage)
    po = rid_of["L1-PO"]
    # (the modern CONMEBOL: Peru 3 and 4 are the table's next two in the Libertadores' phases 2 and 1, the recipe's own tokens L1:3 and L1:4)
    lines += ["uefa %d 0 3 %d" % (po, liga1["rid"]), "uefa %d 1 3 0" % liga1["rid"]]
    drop = "uefa %d 4 3 0" % liga1["rid"]

    # ---- write: merged with the lines of the countries before (their regional mover, flags, reserve/late lists, Select Team folders)
    new, seen = [], set()
    for l in old_lines:
        key = " ".join(l.split(" ", 2)[:2])
        if key == "jline fl26_join_regional":
            l = key + " " + " ".join(str(x) for x in K.Kit.merge_regional(K.Kit.ints(l, key), pending["regional"]))
            seen.add("regional")
        elif key == "jline fl26_join_rflags":
            l = l + " " + " ".join(str(x) for x in pending["rflags"])
        elif key == "jline fl26_join_rlate":
            l = l + " " + " ".join(str(x) for x in pending["rlate"])
            seen.add("rlate")
        elif key == "jline fl26_join_rlast":
            l = l + " " + " ".join(str(x) for x in pending["rlast"])
            seen.add("rlast")
        elif l == drop or re.match(r"^uefa %d \d+ [34] 0$" % liga1["rid"], l) or re.match(r"^uefa %d 0 3 %d$" % (po, liga1["rid"]), l):
            continue
        elif l.startswith("confsub slots="):
            l = l + "," + ",".join(fsub)
        elif l.startswith("confsubnames "):
            l = l + "|" + "|".join(folds)
        new.append(l)
    if "regional" not in seen:
        raise B.BuildError("peru: the world file has no fl26_join_regional line (Uruguay's rules first)")
    if "rlate" not in seen:
        new.append("jline fl26_join_rlate " + " ".join(str(x) for x in pending["rlate"]))
    if "rlast" not in seen:
        new.append("jline fl26_join_rlast " + " ".join(str(x) for x in pending["rlast"]))
    gs0 = sum(1 for l in new if l.startswith("sline fl26_swiss_gstage "))   # 01/12/2026: the group stages after any of the file
    for k, (code, (c, own_, tids)) in enumerate(gs_pend.items()):
        per = -(-len(tids) // 12)                      # 12 pages at most (GS_PAGES), up to 4 groups a page
        pages = [tids[i:i + per] for i in range(0, len(tids), per)]
        lines.append("sline fl26_swiss_gstage %d %d %d %s" % (gs0 + k, own_, len(pages), " ".join(" ".join(str(x) for x in [len(pg)] + pg) for pg in pages)))
        lines.append("lpname %d %s" % (0xBE00 + gs0 + k, c.get("item") or c["name"]))
    open(path, "w", encoding="utf-8").write(chr(10).join(new + lines) + chr(10))
    log("peru: %d line(s) of the world file" % len(lines))
