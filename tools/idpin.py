"""prueba 5 (09/12/2026, the user: "comprobá que no cambien los ids del resto"): the ids of our own competitions (the countries'
cups, phases and list entries, made by the country rules after the plan) pinned to those of a world, by their competition code.

Each country's rules drew a cup's competition and regulation ids from the lowest free ones (range 300.. and above the leagues'
top competition id), in the order the cups are made. Taking leagues or cups out of the world (Bolivia's, Peru's, Ecuador's,
Paraguay's and Uruguay's small leagues, 09/12/2026) would hand their ids to the cups made after them -- Argentina's among
them -- and every pack keyed to those ids (the crests' logos, the scoreboards) would point at another competition.

The recipe's "id_pin" (leaguebuilder.RECIPE_SETTINGS keeps it in the plan):
    {"codes": {"<competition code>": [cid, rid], ...},   -- the world's own, read by `python idpin.py <world folder>`
     "rids": [...], "cids": [...]}                          -- more ids nobody new may take (optional)
A competition whose code is pinned takes its ids; any other one the lowest free ids that no pinned code holds."""
import json, os, sys
import mkleague as M


def key(code):
    """the code as the Competition table keeps it (put truncates it)"""
    return code[:M.COMP - M.CODE_OFF - 1]


class Pin:
    def __init__(self, pl, used_r, used_c, top, rmin=300):
        pl = pl or {}
        p = (pl.get("settings") or {}).get("id_pin") or pl.get("id_pin") or {}   # the plan keeps the recipe's keys in "settings"
        self.codes = {k: (int(v[0]), int(v[1])) for k, v in (p.get("codes") or {}).items()}
        self.hr = {v[1] for v in self.codes.values()} | {int(x) for x in p.get("rids") or []}
        self.hc = {v[0] for v in self.codes.values()} | {int(x) for x in p.get("cids") or []}
        self.used_r, self.used_c = used_r, used_c
        self.free_r = (x for x in range(rmin, 2000) if x not in used_r and x not in self.hr)
        self.free_c = (x for x in range(1, M.CID_LIMIT) if x not in used_c and x > top and x not in self.hc)
        self.took = []

    def pinned(self, code):
        return self.codes.get(key(code))

    def take(self, code):
        """(cid, rid) for the competition of this code"""
        v = self.pinned(code)
        self.took.append((key(code), bool(v)))
        if v and (v[0] in self.used_c or v[1] in self.used_r):   # a league (or a cup made before) has it now: never two with one id
            raise ValueError("idpin: %s's pinned ids (competition %d, regulation %d) are taken in this world" % (key(code), v[0], v[1]))
        return v if v else (next(self.free_c), next(self.free_r))

    def take_high(self, code, used_r, used_c):
        """a list entry's ids from the top down (andeskit.Kit.menu high)"""
        v = self.pinned(code)
        if v:
            return v
        r = next(x for x in range(1999, 1500, -1) if x not in used_r and x not in self.hr)
        cid = next(x for x in range(M.CID_LIMIT - 1, 0, -1) if x not in used_c and x not in self.hc)
        return cid, r


def read_world(folder, prefix="FL_"):
    """{code: [cid, rid]} of a world's competitions whose code starts with prefix"""
    db = os.path.join(folder, "common", "etc", "pesdb")
    comp, regs = M.load(db, "Competition.bin"), M.load(db, "CompetitionRegulation.bin")
    rid_of = {}
    for i in range(len(regs) // M.REG):
        r = regs[i * M.REG:(i + 1) * M.REG]
        rid_of.setdefault(M.reg_cid(r), []).append(int.from_bytes(r[M.R_ID:M.R_ID + 2], "little"))
    out = {}
    for i in range(len(comp) // M.COMP):
        row = comp[i * M.COMP:(i + 1) * M.COMP]
        code = M.code_of(row)
        if not code.startswith(prefix):
            continue
        cid = M.comp_cid(row)
        rs = rid_of.get(cid) or []
        if len(rs) != 1:
            print("  %s (cid %d): %d regulation(s): not pinned" % (code, cid, len(rs)))
            continue
        if code in out:
            print("  %s twice: not pinned" % code)
            out.pop(code)
            continue
        out[code] = [cid, rs[0]]
    return out


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    codes = read_world(sys.argv[1])
    print(json.dumps({"codes": codes}, ensure_ascii=False, sort_keys=True) if len(sys.argv) < 3 else "%d code(s)" % len(codes))
    if len(sys.argv) > 2:
        json.dump({"codes": codes}, open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False, sort_keys=True, indent=0)
