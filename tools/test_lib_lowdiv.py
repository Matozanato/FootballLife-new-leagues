"""python tools/test_lib_lowdiv.py [world file] -- no lower-division club as a Libertadores stand-in.

FL Testovi 23.11.2026 (d9fd5ff4 candidate, GigaPack 1.0, new ML): "Libertadores qualifying reg 8
-- reserved ... 05d7012d replaced by CONMEBOL 0505c341". 0505c341 is Fortaleza EC, a club of
Brasileirao Serie B (reg 163, a league of the game) whose Master League slot is still the pool's
(73, Other Latin American -- as LDU Quito's, of Ecuador's top division), so conmebol_fallback took
it as the strongest pool club. Now fl26swiss.lua hands the DLL each league's tier
(fl26_swiss_tiers): the world's league lines, and a league of the game one above the tier of the
world's league whose above= it is (Serie C: tier=3 above=163). A club of a league below a top
division is taken last.

Checked here:
  - the source: fl26_swiss_tiers keeps tier > 1, lower_clubs gathers their clubs once per search, and
    conmebol_fallback ranks pool / others / lower division, the lower division last;
  - fl26swiss.lua passes the tiers, with above= giving a league of the game its own;
  - the lua derivation run (lupa) on the world file of the FL27 rig (the argument, else
    E:\\FL\\FL27\\clean\\...\\fl26world.txt, a GigaPack world): reg 163 is tier 2, every top league
    of CONMEBOL is not low;
  - the dumps (E:\\FL\\FL27\\dumps): Fortaleza EC and LDU Quito both have slot 73, so the slot
    alone cannot tell them apart.
A missing world file, dump or lupa is SKIPPED.
"""
import glob, mmap, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "native", "fl26swiss.c")
LUA = os.path.join(HERE, "..", "sider", "experimental", "fl26swiss.lua")
WORLD = r"E:\FL\FL27\clean\Football Life 2027\SiderAddons\modules\fl26world.txt"
fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


src = open(SRC, encoding="utf-8").read()
tiers = re.search(r"int fl26_swiss_tiers\([^)]*\)\s*\{.*?\n}\n", src, re.S)
ok(bool(tiers) and "> 1" in tiers.group(0) and "g_lowreg[g_nlow++]" in tiers.group(0),
   "fl26_swiss_tiers keeps the leagues below a top division")
low = re.search(r"static void lower_clubs\([^)]*\)\s*\{.*?\n}\n", src, re.S)
ok(bool(low) and "get_rec(g_lowreg[i])" in low.group(0) and "rec_clubs(r)[j]" in low.group(0),
   "lower_clubs gathers the clubs of those leagues once per search")
fb = re.search(r"static uint32_t conmebol_fallback\([^;{]*\)\s*\{.*?\n}\n", src, re.S)
body = fb.group(0) if fb else ""
ok("lower_clubs(&low)" in body and "clubset_has(&low, c) ? 2" in body and "best[0] ? best[0] : best[1] ? best[1] : best[2]" in body,
   "conmebol_fallback: pool, then others, a lower division last")
ok("national_team(blk, c)" in body and "lib_reserved(c)" in body, "conmebol_fallback keeps its other rules")

lua = open(LUA, encoding="utf-8").read()
blk = re.search(r'local pt = ffi\.C\.GetProcAddress\(h, "fl26_swiss_tiers"\)\s*if pt ~= nil then\s*'
                r'(local tier, ids = \{\}, \{\}.*?)\n\s*local tbuf', lua, re.S)
ok(bool(blk), "fl26swiss.lua passes the tiers (fl26_swiss_tiers)")
ok(bool(blk) and "L.above" in blk.group(1), "a league of the game gets its tier from above=")


def leagues(path):
    out = []
    for line in open(path, encoding="utf-8"):
        m = re.match(r"^\s*league\s+(\d+)(.*)$", line)
        if not m:
            continue
        rest = re.sub(r"\sname=.*$", "", m.group(2))
        L = {"id": int(m.group(1))}
        for k, v in re.findall(r"([A-Za-z]+)=(-?\d+)", rest):
            L[k] = int(v)
        out.append(L)
    return out


world = sys.argv[1] if len(sys.argv) > 1 else WORLD
lj = None
try:
    from lupa import luajit21 as lj
except ImportError:
    try:
        from lupa import lua54 as lj
    except ImportError:
        lj = None
if not os.path.exists(world):
    print("SKIPPED the world check: no %s" % world)
elif not lj or not blk:
    print("SKIPPED the lua run: no lupa (pip install lupa)")
else:
    W = leagues(world)
    rt = lj.LuaRuntime(unpack_returned_tuples=True)
    fn = rt.execute("return function(world)\n" + blk.group(1) + "\nreturn tier end")
    tbl = rt.table_from([rt.table_from(L) for L in W])
    got = fn(tbl)
    tier = {int(k): int(got[k]) for k in got.keys()}
    print(os.path.basename(world), "--", len(W), "league lines,", len(tier), "tiers")
    ok(tier.get(163) == 2, "reg 163 (Brasileirao Serie B, a league of the game): tier 2")
    conmebol_top = [L["id"] for L in W if L.get("conf") == 4 and L.get("tier") == 1]
    ok(all(tier.get(i) == 1 for i in conmebol_top), "%d top leagues of CONMEBOL: tier 1" % len(conmebol_top))
    ok(all(tier[L["id"]] == L["tier"] for L in W if "tier" in L), "every league line keeps its own tier")
    lowv = [i for i, t in tier.items() if t > 1]
    cap = int(re.search(r"#define MAX_LOW_REGS\s+(\d+)", src).group(1))
    ok(len(lowv) <= cap, "%d leagues below a top division fit MAX_LOW_REGS (%d)" % (len(lowv), cap))

seen = 0
for p in sorted(glob.glob(r"E:\FL\FL27\dumps\*.dmp")):
    with open(p, "rb") as f:
        d = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        i = d.find(((45 << 14) | 0x1439).to_bytes(4, "little") + b"Brasil")
        if i < 0:
            continue
        seen += 1
        base = i - 0x1439 * 0x690
        def rec(key):
            return d[base + (key & 0x3fff) * 0x690: base + (key & 0x3fff) * 0x690 + 0x690]
        slot = lambda r: r[0x41c] | (r[0x41b] << 8 & 0x100)
        f_, q = rec(0x0505c341), rec(0x01dcc581)
        ok(f_[4:16] == b"Fortaleza EC" and q[4:13] == b"LDU Quito" and slot(f_) == slot(q) == 73,
           "  %s: Fortaleza EC and LDU Quito both in slot 73" % os.path.basename(p))
if not seen:
    print("SKIPPED the dump check: no dump of a GigaPack world")

print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
