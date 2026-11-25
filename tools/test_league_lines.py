r"""python tools/test_league_lines.py

The world file's `league <id> key=value ... name=<name>` lines are read by nine Lua modules (fl26catlist,
fl26chain twice, fl26clubs, fl26comptab, fl26editlist, fl26joindll, fl26seasonend, fl26slotnames,
fl26swiss) and by tools/fl26world.read_world. Football4Life's review (24.11.2026): they must agree,
and take only whole numbers -- "league 12tail" is no league (it was league 12), "slot=5x" is no
slot (it was 5), and "id=9" in a name stays part of the name.

Here: the eight copies of the reader block are the same text, the old prefix reading is gone from
every module, the block (run in LuaJIT through lupa) and read_world give the same leagues for the
same lines, and fl26seasonend's world check, fl26chain's slot list and fl26swiss's first cup=
read the same way. Skipped (exit 0, says so) when lupa is not installed.
"""
import os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SIDER = os.path.join(os.path.dirname(HERE), "sider")
sys.path.insert(0, HERE)
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


try:
    import lupa.luajit21 as engine
except ImportError:
    print("test_league_lines: SKIPPED (no lupa with LuaJIT 2.1: pip install lupa)")
    sys.exit(0)

import fl26world

READERS = ["experimental/fl26catlist", "experimental/fl26chain", "experimental/fl26clubs", "experimental/fl26comptab",
           "experimental/fl26editlist", "experimental/fl26slotnames", "experimental/fl26swiss", "fl26joindll"]
src = {m: open(os.path.join(SIDER, m + ".lua"), encoding="utf-8").read() for m in READERS + ["experimental/fl26seasonend"]}
BLOCK = re.compile(r'^    local id, rest = line:match\("\^%s\*league%s\+\(%d\+\)\(\.\*\)\$"\)\n.*?\n      end\n', re.S | re.M)
blocks = {m: BLOCK.findall(src[m]) for m in READERS}
ok("each of the eight modules has one league reader block", all(len(b) == 1 for b in blocks.values()))
ok("the eight blocks are the same text", len({b[0] for b in blocks.values()}) == 1)
block = blocks[READERS[0]][0]
ok("the block takes a whole id and whole numbers", 'rest == "" or rest:match("^%s")' in block and '"(%a+)=(%S*)"' in block)
ok("no module keeps the old league reading (an id or a key by its leading digits)",
   not any(re.search(r'league%s\+\(%d\+\)\(\.\*\)\$"\)\n    if id then\n', s) for s in src.values()))

lua = engine.LuaRuntime()
read = lua.execute("return function(line)\n  local leagues = {}\n" + block
                   + "      leagues[#leagues + 1] = L\n    end\n  return leagues[1]\nend")

LINES = [
    "league 12tail slot=3 name=Broken",
    "league 12 slot=3x tier=1 name=Liga id=9 slot=7",
    "league 12 id=9 slot=5",
    "league 0 country=-1",
    "league 65535",
    "league 7\tslot=2 tier=2",
    "league",
    "league x slot=1",
    "  league 33 promote=2 demote=--1 clubs=18",
    "league 11 cid=130 region=60 country=198 slot=28 tier=1 promote=0 demote=2 clubs=12 legs=3 name=Premijer Liga BiH",
    "leagues 5 slot=1",
]


def lua_league(line):
    L = read(line)
    return None if L is None else {k: v for k, v in L.items()}


def py_league(line):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "fl26world.txt")
    with open(p, "w", encoding="utf-8") as f:
        f.write("# fl26world 1\nworld T\n" + line + "\n")
    return (fl26world.read_world(p)[1] or [None])[0]


got = {l: lua_league(l) for l in LINES}
ok('"league 12tail" is no league', got[LINES[0]] is None)
ok('"slot=3x" is no slot, "id=9" and "slot=7" in the name stay the name',
   got[LINES[1]] == {"id": 12, "tier": 1, "name": "Liga id=9 slot=7"})
ok('"id=9" outside the name is the id, as read_world takes it', got[LINES[2]] == {"id": 9, "slot": 5})
ok("league 0, country -1 and league 65535", got[LINES[3]] == {"id": 0, "country": -1} and got[LINES[4]] == {"id": 65535})
ok("a tab separates as a space does", got[LINES[5]] == {"id": 7, "slot": 2, "tier": 2})
ok('"league" and "league x" are no league', got[LINES[6]] is None and got[LINES[7]] is None)
ok('"demote=--1" is no number, the rest of the line is read', got[LINES[8]] == {"id": 33, "promote": 2, "clubs": 18})
ok("a line as Mod Studio writes it: every key", got[LINES[9]]["slot"] == 28 and got[LINES[9]]["name"] == "Premijer Liga BiH"
   and len(got[LINES[9]]) == 11)
ok('"leagues 5" is no league line', got[LINES[10]] is None)
for l in LINES:
    if l.strip() != "league" and not l.startswith("leagues"):
        ok("read_world agrees: %r" % l, py_league(l.replace("\t", " ")) == got[l])

# fl26seasonend: the world has a league in the season (exhibition 0) -- the same reading
fn = re.search(r"^local function world_has_leagues\(ctx\)\n.*?\nend\n", src["experimental/fl26seasonend"], re.S | re.M)
ok("fl26seasonend: world_has_leagues found", fn is not None)
has = lua.execute(fn.group(0) + "\nreturn world_has_leagues")


def season(text):
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "modules"))
    with open(os.path.join(d, "modules", "fl26world.txt"), "w", encoding="utf-8") as f:
        f.write(text)
    return has(lua.table_from({"sider_dir": d + "\\"}))


ok('fl26seasonend: only "league 12tail" -- no league in the season', season("league 12tail slot=2\n") is False)
ok("fl26seasonend: exhibition=1 -- no league in the season", season("league 12 exhibition=1\n") is False)
ok("fl26seasonend: exhibition=1x is no exhibition, as the readers take it", season("league 12 exhibition=1x\n") is True)
ok("fl26seasonend: exhibition=1 in the name is the name", season("league 12 name=Cup exhibition=1\n") is True)

# fl26chain: GSLOTS (league, its first slot=) off the line without its name
cl = re.search(r'^    local lid, lslot = .*$', src["experimental/fl26chain"], re.M).group(0)
gs = lua.execute("return function(line)\n  local head = line:gsub(\"%sname=.*$\", \"\")\n" + cl
                 + "\n  if lid and lslot then return tonumber(lid), tonumber(lslot) end\nend")
ok("fl26chain slots: league 12 slot=5", tuple(gs("league 12 slot=5 tier=1")) == (12, 5))
ok('fl26chain slots: "league 12tail" and "slot=5x" give none',
   gs("league 12tail slot=5") is None and gs("league 12 slot=5x") is None)
ok("fl26chain slots: slot= in the name is no slot", gs("league 12 name=A slot=5") is None)

# fl26swiss: the country cup is the first cup= of a line, a whole number
cup = re.search(r"^      L\.cup1 = .*$", src["experimental/fl26swiss"], re.M).group(0)
c1 = lua.execute("return function(rest)\n  local L = {}\n" + cup + "\n  return L.cup1\nend")
ok("fl26swiss cup1: the first cup= of the line", c1(" cup=12 cup=13") == 12)
ok('fl26swiss cup1: "cup=12x" is no cup', c1(" cup=12x cup=13") is None)
print("test_league_lines: ok (%d)" % N)
