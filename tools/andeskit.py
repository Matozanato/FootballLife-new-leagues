"""What the country rules of Venezuela and Bolivia (tools/venezuela, tools/bolivia) share -- the plumbing the Paraguay's apply() does inline:
a cup is one competition and one regulation (a copy of the Libertadores qualifying round), its ties and groups go to the world file as a
`sline fl26_swiss_tcup`, its popup items as lphase / lpname, the group tables as tgroup; the New Year's mover, the Select Team folders and
the places are MERGED into the lines the countries before it (Uruguay, Paraguay) wrote, never replaced.
Sources of a tie: ("t", league, place) ("w", tie, cup) ("l", tie, cup) ("r", group, n) ("tg", (cup code, group), place) ("half", id, place)
("md", mode, group, slot) ("sq", league, n) ("ly", league, n) ("fx", team id) ("fb", group) ("gd", draw, seat) ("cw", cup code, 0/2/3) ("seed", s)"""
import collections, contextlib, io, json, os, re, unicodedata
import leaguebuilder as B
import mkleague as M
import mkeuropo as E
from argentina import wd, SEED, BIT_ET, BIT_PENS, BIT_AWAY


def T(lg, pos): return ("t", lg, pos)
def Wn(k, cup=None): return ("w", k, cup)
def Ls(k, cup=None): return ("l", k, cup)
def Rk(g, n): return ("r", g, n)
def Tg(g, n): return ("tg", g, n)
def H(h, pos): return ("half", h, pos)
def Md(mode, g, slot): return ("md", mode, g, slot)
def Sq(lg, n): return ("sq", lg, n)
def LY(lg, n): return ("ly", lg, n)
def Fx(tid): return ("fx", tid)
def Fb(g): return ("fb", g)
def Gd(i, idx): return ("gd", i, idx)
def Cw(code, k): return ("cw", code, k)
def Sd(s): return ("seed", s)


def nk(n):
    return re.sub(r"[^a-z0-9]", "", unicodedata.normalize("NFKD", n or "").encode("ascii", "ignore").decode().lower())


RR1 = [[(0, 1), (2, 3)], [(0, 2), (1, 3)], [(0, 3), (1, 2)]]
RR2 = RR1 + [[(b, a) for a, b in day] for day in RR1]


def rr_ties(seats, base, rnd0=0, rr=RR2):
    """the ties of one group of 4 (seats: 4 sources), one matchday a round from rnd0; returns (ties, their indexes)"""
    ties, ix = [], []
    for r, day in enumerate(rr):
        for a, b in day:
            ix.append(base + len(ties))
            ties.append((rnd0 + r, seats[a], seats[b]))
    return ties, ix


# 04/12/2026: the ids an own=(cid, rid) cup drew and left unused (add_cups) -- the next country's Kit must not take them, or every cup
# after it moves (a career saved before keeps its ids); one build is one process, so a module set is enough
RESERVED_R, RESERVED_C = set(), set()

TGV_BASE = 64   # fl26swiss: a popup item id (lphase type 4) from here on is a group table (tgroup), under it a half (lhalf); 16 till 02/12/2026


class Kit:
    TGV_BASE = TGV_BASE
    def __init__(self, pl, root, base, log, code):
        self.by = {L["name"]: L for L in pl["leagues"]}
        self.root, self.log, self.code = root, log, code
        db = os.path.join(root, "common", "etc", "pesdb")
        comp, regs, self.ents = (M.load(db, n) for n in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"))
        rows = [regs[i * M.REG:(i + 1) * M.REG] for i in range(len(regs) // M.REG)]
        crow = [comp[i * M.COMP:(i + 1) * M.COMP] for i in range(len(comp) // M.COMP)]
        ours = {M.comp_cid(x) for x in crow if M.code_of(x).startswith(code)}
        if ours:
            crow = [x for x in crow if M.comp_cid(x) not in ours]
            rows = [x for x in rows if M.reg_cid(x) not in ours]
            comp, regs = bytearray(b"".join(crow)), bytearray(b"".join(rows))
            log("a run before: %d competition(s) taken out first" % len(ours))
        self.comp, self.regs, self.crow, self.rows = comp, regs, crow, rows
        used_r = {int.from_bytes(x[M.R_ID:M.R_ID + 2], "little") for x in rows}
        used_c = {M.comp_cid(x) for x in crow}
        top = max(L["cid"] for L in pl["leagues"])
        self.free_r = (x for x in range(300, 2000) if x not in used_r and x not in RESERVED_R)
        self.free_c = (x for x in range(1, M.CID_LIMIT) if x not in used_c and x > top and x not in RESERVED_C)
        self.src = next(x for x in rows if int.from_bytes(x[M.R_ID:M.R_ID + 2], "little") == E.LIB_QUAL)
        self.libc = next(x for x in crow if M.comp_cid(x) == E.LIB_CID)
        self.lines, self.rid_of, self.new_c, self.new_r = [], {}, bytearray(), bytearray()
        self.path = os.path.join(root, B.MARK)
        self.old = open(self.path, encoding="utf-8").read().splitlines()
        self.tg0 = sum(1 for l in self.old if l.startswith("sline fl26_swiss_tgroup "))
        self.tg_id = {}
        self.gs0 = sum(1 for l in self.old if l.startswith("sline fl26_swiss_gstage "))
        self.gs_n = 0
        self.cups = []
        self.pending_tg = []
        self.own_cids = set()   # 04/12/2026: the game's cups played as our tcups (add_cups, own=(cid, rid))

    # ---- competitions and regulations
    def _row(self, cid, rid, name, host, intl=False):
        hc = next(x for x in self.crow if M.comp_cid(x) == self.by[host]["cid"])
        row = bytearray(self.libc)
        M.set_comp_cid(row, cid)
        if not intl:
            row[M.REGION_OFF] = hc[M.REGION_OFF]
            row[6] = (row[6] & ~7) | (hc[6] & 7)
        g = bytearray(self.src)
        g[M.R_ID:M.R_ID + 2] = rid.to_bytes(2, "little")
        M.set_reg_cid(g, cid)
        M.put_names(g, 0, name)
        g[M.R_TEAMS] &= ~0x3f
        return row, g

    def add_cups(self, cups):
        for c in cups:
            for q, tgd in enumerate(c.get("tgroups") or []):
                self.tg_id[(c["code"], q)] = self.tg0 + len(self.tg_id)
        for c in cups:
            host = self.by[c["host"]]
            cid, r = next(self.free_c), next(self.free_r)
            if isinstance(c.get("own"), tuple):
                # 04/12/2026 (the user: "países em que duplicados as ligas e copas nativas"): the game's cup (Copa BetPlay, Superliga,
                # Copa Chile), its regulation made our tcup in place -- the way argentina/__init__.py plays the Copa Argentina and the
                # Supercopa. The ids drawn above are left unused, so the cups after it keep theirs (a career saved before keeps them).
                RESERVED_R.add(r); RESERVED_C.add(cid)
                cid, r = c["own"]
                at = next(i for i in range(len(self.regs) // M.REG)
                          if int.from_bytes(self.regs[i * M.REG + M.R_ID:i * M.REG + M.R_ID + 2], "little") == r)
                old = bytes(self.regs[at * M.REG:(at + 1) * M.REG])
                g = bytearray(self.src)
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
                self.regs[at * M.REG:(at + 1) * M.REG] = g
                ci = next(i for i in range(len(self.comp) // M.COMP) if M.comp_cid(self.comp[i * M.COMP:(i + 1) * M.COMP]) == cid)
                self.comp[ci * M.COMP + 6] = (self.libc[6] & ~7) | (self.comp[ci * M.COMP + 6] & 7)   # a knockout's kind, as our tcups'
                self.own_cids.add(cid)
                self.rid_of[c["code"]] = r
                c["cid"], c["rid"] = cid, r
                continue
            row, g = self._row(cid, r, c["name"] if c.get("own") else "%s - %s" % (host["name"], c["name"]), c["host"], c.get("intl"))
            M.put(row, M.CODE_OFF, (self.code + c["code"].replace("-", ""))[:M.COMP - M.CODE_OFF - 1], M.COMP - M.CODE_OFF)
            v = int.from_bytes(g[0x10:0x14], "little") & ~((1 << BIT_ET) | (1 << BIT_PENS))
            v |= (1 << BIT_ET if c["et"] else 0) | (1 << BIT_PENS if c["pens"] else 0)
            g[0x10:0x14] = v.to_bytes(4, "little")
            self.new_c += row; self.new_r += g
            self.rid_of[c["code"]] = r
            c["cid"], c["rid"] = cid, r
        self.cups += cups

    def menu(self, code, name, host, high=False):
        """a competition of the country's list with no clubs and no matches (the Pre Copa / OFI entry): returns its regulation id.
        high (30/11/2026): its regulation id from the top of the free ones (1999 down), so the ids of the cups of the countries
        after it do not move (a career saved before keeps them)"""
        if high:
            used = {int.from_bytes(x[M.R_ID:M.R_ID + 2], "little") for x in self.rows}
            used |= {int.from_bytes(self.new_r[i + M.R_ID:i + M.R_ID + 2], "little") for i in range(0, len(self.new_r), M.REG)}
            r = next(x for x in range(1999, 1500, -1) if x not in used)
            usedc = {M.comp_cid(x) for x in self.crow} | {M.comp_cid(self.new_c[i:i + M.COMP]) for i in range(0, len(self.new_c), M.COMP)}
            cid = next(x for x in range(M.CID_LIMIT - 1, 0, -1) if x not in usedc)   # the competition id from the top too
            row, g = self._row(cid, r, name, host)
            M.put(row, M.CODE_OFF, self.code + code, M.COMP - M.CODE_OFF)
            self.new_c += row; self.new_r += g
            return r
        cid, r = next(self.free_c), next(self.free_r)
        row, g = self._row(cid, r, name, host)
        M.put(row, M.CODE_OFF, self.code + code, M.COMP - M.CODE_OFF)
        self.new_c += row; self.new_r += g
        return r

    def write_tables(self):
        if self.own_cids:   # the game's cups played as tcups: no entries of their own (the tcup puts the clubs in), as argentina/__init__.py
            self.ents = bytearray(b"".join(self.ents[i * M.ENT:(i + 1) * M.ENT] for i in range(len(self.ents) // M.ENT)
                                           if M.ent_cid(self.ents[i * M.ENT:(i + 1) * M.ENT]) not in self.own_cids))
        with contextlib.redirect_stdout(io.StringIO()):
            M.write_tables(self.root, bytes(self.comp) + bytes(self.new_c), bytes(self.regs) + bytes(self.new_r), self.ents)

    def ent_of(self):
        d = collections.defaultdict(list)
        for i in range(len(self.ents) // M.ENT):
            e = self.ents[i * M.ENT:(i + 1) * M.ENT]
            d[M.ent_cid(e)].append(int.from_bytes(e[0:4], "little"))
        return d

    # ---- sources
    def enc(self, s, cup=None):
        by, rid_of = self.by, self.rid_of
        k = s[0]
        if k == "seed":
            return SEED | self.enc(s[1], cup)
        if k == "t":
            return 0x10000000 | by[s[1]]["rid"] << 8 | s[2]
        if k == "r":
            return 0x40000000 | s[1] << 8 | s[2]
        if k == "half":
            return 0x70000000 | s[1] << 8 | s[2]
        if k == "md":
            return 0x80000000 | s[1] << 16 | s[2] << 8 | s[3]
        if k == "ly":
            return 0xA0000000 | by[s[1]]["rid"] << 8 | s[2]
        if k == "sq":
            return 0x90000000 | by[s[1]]["rid"] << 8 | s[2]
        if k == "cw":
            return 0xB0000000 | rid_of[s[1]] << 8 | s[2]
        if k == "tg":
            return 0xD0000000 | self.tg_id[s[1]] << 8 | s[2]
        if k == "gd":
            return 0xE0020000 | s[1] << 8 | s[2]
        if k == "fb":
            return 0x80000000 | 14 << 16 | s[1] << 8
        if k == "fx":
            return 0x50000000 | s[1]
        other = rid_of[s[2]] if s[2] and not (cup and s[2] == cup["code"]) else 0
        return (0x20000000 if k == "w" else 0x30000000) | other << 8 | s[1]

    def year_sides(self, c):
        """`sline fl26_swiss_tcupy <reg> <year> <n> <A B> x n`: c["y1"] = (year, [(club, club)], [league, ...]) -- the clubs looked
        for by name (accents and case aside) among the entries of those leagues; a club not found or found twice stops the build"""
        yr, pairs, lgs = c["y1"]
        if not hasattr(self, "_tname"):
            import pesdb
            raw = pesdb.wesys_unpack(open(os.path.join(self.root, "common", "etc", "pesdb", "Team.bin"), "rb").read())
            self._tname = {t: x["name"] for t, x in pesdb.team_rows(raw).items()}
        ents = self.ent_of()
        pool = {t for lg in lgs for t in ents.get(self.by[lg]["cid"], [])}
        out = []
        for pr in pairs:
            for nm in pr:
                hit = [t for t in pool if nk(self._tname.get(t, "")) == nk(nm)]
                if len(hit) != 1:
                    raise B.BuildError("%s %d: club %r found %d time(s) in %s" % (c["code"], yr, nm, len(hit), lgs))
                out.append(0x50000000 | hit[0])
        self.log("%s: the real %d side(s) of %d: %s" % (c["code"], len(pairs), yr, "; ".join(" v ".join(pr) for pr in pairs)))
        return "sline fl26_swiss_tcupy %d %d %d %s" % (c["rid"], yr, len(pairs), " ".join(str(x) for x in out))

    # ---- the cups' lines of the world file
    def cup_lines(self):
        lines, rid_of = self.lines, self.rid_of
        for c in self.cups:
            v = [c["rid"], wd(c["fill"]), c["tier"] | (1 | c.get("flags", 0)) << 8 | c.get("until", 0) << 16 | c.get("flags2", 0) << 28, len(c["rounds"])]
            for q_, (legs, reseed, d1, d2) in enumerate(c["rounds"]):
                v += [legs | (0x10 if reseed else 0) | (((c.get("parity", 0) << 28) | (c.get("from", 0) << 16)) if q_ == 0 else 0), wd(d1), wd(d2) if d2 else 0]
            v.append(len(c["ties"]))
            for rd, a, b in c["ties"]:
                v += [rd, self.enc(a, c), self.enc(b, c)]
            if c.get("groups"):
                v.append(len(c["groups"]))
                for g_ in c["groups"]:
                    v += [len(g_)] + [self.enc(x, c) for x in g_]
            lines.append("sline fl26_swiss_tcup " + " ".join(str(x) for x in v))
            if c.get("y1"):   # 02/12/2026 (the user): one year's real first round (the 2026 super cups), by the club's name in the given leagues
                lines.append(self.year_sides(c))
            if c.get("noitem"):
                pass                                           # its pages are an item of another (gstage)
            elif c.get("under"):
                lines.append("lphase %d %d 1" % (rid_of[c["under"]], c["rid"]))
                lines.append("lpname %d %s" % (c["rid"], c.get("item", c["name"])))
            elif c.get("own"):
                lines.append("lphase %d %d 1" % (c["rid"], c["rid"]))
                lines.append("lpname %d %s" % (c["rid"], c.get("item", "Chave")))
            elif not c.get("quiet"):
                lines.append("lphase %d %d 1" % (self.by[c["host"]]["rid"], c["rid"]))
                lines.append("lpname %d %s" % (c["rid"], c.get("popup", c["name"])))   # 04/12/2026: popup = the item's name when it is not the cup's
            if c.get("page_of"):   # 04/12/2026: its pages are the last of another cup's item (fl26swiss lphase type 5), not an item of its own
                lines.append("lphase %d %d 5" % (rid_of[c["page_of"]], c["rid"]))
            for k, nm in enumerate(c["names"]):
                lines.append("lpname %d %s" % (0xC000 + c["rid"] * 8 + k, nm))
            for q, tgd in enumerate(c.get("tgroups") or []):
                self.pending_tg.append((c, self.tg_id[(c["code"], q)], tgd))
            if c.get("keep"):
                lines.append("sline fl26_swiss_keep %d %d %s" % (c["rid"], len(c["keep"]), " ".join(str(self.enc(x, c)) for x in c["keep"])))
        for c, tid, tgd in self.pending_tg:
            users = [rid_of[x] for x in tgd["keyfor"]]
            ix = tgd["ties"]
            lines.append("sline fl26_swiss_tgroup %d %d %d %d %s %d %s" % (
                tid, c["rid"], tgd["mode"], len(users), " ".join(str(x) for x in users), len(ix), " ".join(str(i) for i in ix)))
            if tgd.get("noitem"):
                continue                                       # shown by a gstage on the group screen
            lines.append("lphase %d %d 4" % (self.by[tgd.get("host", c["host"])]["rid"], self.TGV_BASE + tid))
            lines.append("lpname %d %s" % (0xBF00 + self.TGV_BASE + tid, tgd["item"]))
        # lab 27/11/2026: a cup's group stage on the game's group screen, one item in the owner's popup, pages with L1/R1
        # (PROPOSTA-POPUP-HIERARQUIA-FL27.md); gstage = dict(owner=<cup code>, item=<name>, pages=[[tgroup index of this cup or (cup code, index), ...], ...])
        for c in self.cups:
            g = c.get("gstage")
            if not g:
                continue
            gid = self.gs0 + self.gs_n
            self.gs_n += 1
            own = rid_of[g["owner"]] if g["owner"] in rid_of else self.by[g["owner"]]["rid"]   # a cup code or a league name
            v = [gid, own, len(g["pages"])]
            for pg in g["pages"]:
                v += [len(pg)] + [self.tg_id[q if isinstance(q, tuple) else (c["code"], q)] for q in pg]   # (code, index): a group of another cup
            lines.append("sline fl26_swiss_gstage " + " ".join(str(x) for x in v))
            lines.append("lpname %d %s" % (0xBE00 + gid, g["item"]))

    def draw_lines(self, draws):
        """draws: [dict(id, seed, ng, sz, fields [(source, fallback or None)])] -> fl26_swiss_gdraw lines"""
        for d in draws:
            fld = [(self.enc(a), self.enc(b) if b else 0) for a, b in d["fields"]]
            assert len(fld) == d["ng"] * d["sz"], (d["id"], len(fld))
            self.lines.append("sline fl26_swiss_gdraw %d %d %d %d %d %s" % (d["id"], d["seed"], d["ng"], d["sz"], len(fld),
                                                                           " ".join("%d %d" % x for x in fld)))

    # ---- Select Team folders (confsub): ids from `first`, never meeting the countries before
    def folders(self, first):
        folds, fsub = [], []

        def folder(name, leagues, parent=0):
            f = first + len(folds)
            folds.append((f, parent, name))
            fsub.extend((self.by[n]["slot"], f) for n in leagues if n in self.by and self.by[n].get("slot", 255) < 1024)
            return f
        return folds, fsub, folder

    # ---- the world file: merged with the lines the countries before wrote
    @staticmethod
    def ints(l, head):
        return [int(x) for x in l[len(head):].split()]

    @staticmethod
    def merge_regional(a, b):
        def parts(v):
            p = 0
            out = []
            for w in (6, 2, 3, 4, 2):
                k = v[p]
                out.append(v[p + 1:p + 1 + k * w])
                p += 1 + k * w
            return out
        v = []
        for w, x, y in zip((6, 2, 3, 4, 2), parts(a), parts(b)):
            z = x + y
            v += [len(z) // w] + z
        return v

    def regional_line(self, groups_, homes_, maps_, ties_, resv_):
        return [len(groups_) // 6] + groups_ + [len(homes_) // 2] + homes_ + [len(maps_) // 3] + maps_ + [len(ties_) // 4] + ties_ + [len(resv_) // 2] + resv_

    def write_world(self, reg, flags_, folds, fsub, extra, drop=(), sud=None, rlate=None, rlast=None, rfirst=None, qual=None):
        """reg: the regional line's values (regional_line); flags_: rflags pairs; folds/fsub: Select Team; extra: our other lines (jline etc.
        after the cups'); drop: regexes of the earlier lines to take out (the recipe's provisional places of this country); sud: f(line) for
        the Sudamericana's ccup line"""
        new, seen = [], set()
        for l in self.old:
            key = " ".join(l.split(" ", 2)[:2])
            if key == "jline fl26_join_rlate" and rlate:
                l = l + " " + " ".join(str(x) for x in rlate)
                seen.add("rlate")
            elif key == "jline fl26_join_rfirst" and rfirst:
                l = l + " " + " ".join(str(x) for x in rfirst)
                seen.add("rfirst")
            elif key == "jline fl26_join_rlast" and rlast:
                l = l + " " + " ".join(str(x) for x in rlast)
                seen.add("rlast")
            elif key == "jline fl26_join_regional":
                l = key + " " + " ".join(str(x) for x in self.merge_regional(self.ints(l, key), reg))
                seen.add("regional")
            elif key == "jline fl26_join_rflags":
                l = l + " " + " ".join(str(x) for x in flags_)
            elif any(re.match(d, l) for d in drop):
                continue
            elif l.startswith("ccup ") and " comp=9 " in l + " " and sud:
                l = sud(l)
            elif l.startswith("lpre "):        # the modern CONMEBOL's stages: Libertadores phase 1 and 2, the Sudamericana's first stage
                if " feed=" in l and qual and qual.get("f2"):
                    l = retarget(l, qual["f2"])
                elif " po=1" in l and " feed=" not in l and qual and qual.get("f1"):
                    l = retarget(l, qual["f1"])
                elif " single=1" in l and " cup=0 " not in l and sud:
                    l = sud(l)
            elif l.startswith("confsub slots="):
                l = l + "," + ",".join("%d:%d" % (s, f) for s, f in fsub)
            elif l.startswith("confsubnames "):
                l = l + "|" + "|".join("%d:%d:0:%s" % (f, p, n) for f, p, n in folds)
            new.append(l)
        if "regional" not in seen:
            raise B.BuildError("%s: the world file has no fl26_join_regional line (Uruguay's rules first)" % self.code)
        if rlate and "rlate" not in seen:
            new.append("jline fl26_join_rlate " + " ".join(str(x) for x in rlate))
        if rfirst and "rfirst" not in seen:
            new.append("jline fl26_join_rfirst " + " ".join(str(x) for x in rfirst))
        if rlast and "rlast" not in seen:
            new.append("jline fl26_join_rlast " + " ".join(str(x) for x in rlast))
        new += self.lines + extra
        open(self.path, "w", encoding="utf-8").write("\n".join(new) + "\n")
        self.log("%s: %d line(s) added to the world file" % (self.code, len(self.lines) + len(extra)))


def retarget(l, mapping):
    """a modern CONMEBOL stage line (`lpre ... entry=<reg>:<pos>,... [alt=<entry 1-based>:<league>:<rank>,...]`): the entry tokens of `mapping`
    ({old token: (new token, league whose next club takes the place when the new token gives none, or 0)}) are replaced"""
    m = re.search(r"entry=([\d:,]+)", l)
    if not m:
        return l
    toks = m.group(1).split(",")
    ma = re.search(r" alt=([\d:,]+)", l)
    alts = [x for x in ma.group(1).split(",") if x] if ma else []
    for i, tk in enumerate(toks):
        if tk in mapping:
            new, altl = mapping[tk]
            toks[i] = new
            if altl:
                alts.append("%d:%d:1" % (i + 1, altl))
    l = l.replace(m.group(0), "entry=" + ",".join(toks))
    if ma:
        l = l.replace(ma.group(0), "")
    return l + (" alt=" + ",".join(alts) if alts else "")


def sud_swap(l, pr, swap, alt_of):
    """the Sudamericana's ccup line: the entry tokens `<league rid>:<rank>` listed in swap become the ones given; alt_of: the entry tokens whose
    place falls back to <league rid> from rank 1 when the cup gives no club (an alt= entry is <index>:<league>:<first rank>); existing alt= kept"""
    m = re.search(r"entry=([\d:,]+)", l)
    toks = m.group(1).split(",")
    new = list(toks)
    for i, tk in enumerate(toks):
        if tk in swap:
            new[i] = swap[tk]
    alts = []
    for i, tk in enumerate(new):
        if tk in alt_of:
            alts.append("%d:%d:1" % (i + (1 if l.startswith("lpre ") else 0), alt_of[tk]))
    l = l.replace(m.group(0), "entry=" + ",".join(new))
    ma = re.search(r" alt=([\d:,]+)", l)
    if ma:
        l = l.replace(ma.group(0), " alt=" + ",".join([x for x in ma.group(1).split(",") if x] + alts))
    elif alts:
        l = l.replace(" fill=", " alt=" + ",".join(alts) + " fill=", 1)
    return l
