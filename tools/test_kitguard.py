r"""python tools/test_kitguard.py

sider/experimental/fl26kitguard.lua (in fl26lateguards) run in LuaJIT (lupa) over a stand-in for
the Kit Server's ctx.kits: the goalkeeper pick on a club with no kit of the game gets the grey kit,
nothing else does. Football4Life's review (24.11.2026): the kit id asked last must not outlive an
ask that failed, an ask for a side that is neither home (0) nor away (1), or an init again; and an
init again must not wrap ctx.kits a second time.

Skipped (exit 0, says so) when lupa is not installed.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "sider", "experimental", "fl26kitguard.lua")
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


try:
    import lupa.luajit21 as engine
except ImportError:
    print("test_kitguard: SKIPPED (no lupa with LuaJIT 2.1: pip install lupa)")
    sys.exit(0)

SETUP = r"""
LOG = {}
function log(s) LOG[#LOG + 1] = s end
KITS = {
  -- team 5 (home) and 6 (away) have no kit of the game; 7 has
  get = function(team, kit) if team == 7 then return { ShirtColor1 = "#ff0000" } end return nil end,
  get_current_kit_id = function(side)
    if FAIL then error("no kit for side " .. tostring(side)) end
    if NOID then return nil end
    return 0, false
  end,
  get_current_team = function(side) return side == 0 and 5 or 6 end,
}
CTX = { kits = KITS, home_team = 5, away_team = 6 }
function grey(r) return r ~= nil and r.ShirtColor1 == "#808080" end
"""


def fresh():
    lua = engine.LuaRuntime()
    lua.execute(SETUP)
    m = lua.eval("function(src) local f, e = loadstring(src, 'fl26kitguard.lua'); if not f then error(e) end; return f() end")(
        open(SRC, encoding="utf-8").read())
    m.init(lua.globals().CTX)
    return lua, m


lua, m = fresh()
E = lua.eval
ok("the goalkeeper pick on a home club without a kit: grey",
   E("(function() KITS.get_current_kit_id(0); return grey(KITS.get(5, 0)) end)()"))
ok("the same for the away club", E("(function() KITS.get_current_kit_id(1); return grey(KITS.get(6, 0)) end)()"))
ok("the id is used up by one get: the next get is nil (the licence test)",
   E("(function() KITS.get_current_kit_id(0); KITS.get(5, 0); return KITS.get(5, 0) == nil end)()"))
ok("get_current_team forgets the id",
   E("(function() KITS.get_current_kit_id(0); KITS.get_current_team(0); return KITS.get(5, 0) == nil end)()"))
ok("a club with a kit of the game keeps its kit",
   E("(function() CTX.home_team = 7; KITS.get_current_kit_id(0); local r = KITS.get(7, 0); CTX.home_team = 5; return r.ShirtColor1 == '#ff0000' end)()"))
ok("an ask that raised forgets the id asked before it",
   E("(function() KITS.get_current_kit_id(0); FAIL = true; local okc = pcall(KITS.get_current_kit_id, 1); FAIL = false;"
     " return (not okc) and KITS.get(5, 0) == nil end)()"))
ok("an ask with no id forgets the id asked before it",
   E("(function() KITS.get_current_kit_id(0); NOID = true; KITS.get_current_kit_id(0); NOID = false; return KITS.get(5, 0) == nil end)()"))
ok("a side that is neither 0 nor 1 is not taken for the away side",
   E("(function() KITS.get_current_kit_id(2); return KITS.get(6, 0) == nil end)()"))
ok("side 0 with no home team is not taken for the away side",
   E("(function() CTX.home_team = nil; KITS.get_current_kit_id(0); local r = KITS.get(6, 0); CTX.home_team = 5; return r == nil end)()"))

lua.execute("W = KITS.get; KITS.get_current_kit_id(0)")
m.init(lua.globals().CTX)
ok("init again: ctx.kits is not wrapped a second time", E("KITS.get == W"))
ok("init again: the id asked before it is forgotten", E("KITS.get(5, 0) == nil"))
ok("init again: the guard still works", E("(function() KITS.get_current_kit_id(0); return grey(KITS.get(5, 0)) end)()"))
logs = [lua.globals().LOG[i] for i in range(1, len(lua.globals().LOG) + 1)]
ok("the grey kit is logged (at most 20 lines)", 1 <= sum("grey for the goalkeeper pick" in l for l in logs) <= 20)
print("test_kitguard: ok (%d)" % N)
