"""Run from a scratch directory containing the patched sider/experimental Lua scripts."""
from pathlib import Path
import re
from lupa.luajit21 import LuaRuntime

if not __debug__:
    raise SystemExit("Run without Python optimization")

vm = LuaRuntime()
vm.execute("""
io.open = function()
  return { lines = function() return sample:gmatch("[^\\n]+") end, close = function() end }
end
""")
sample = """league 801 clubs=12 name=Test
league 801tail
confsub slots=1:2
confsubnames 1:2:3:North
confgroups slots=1:2 fifa=4:5
confnames.eng 3:Example
brpickuf 20 101,102 Example
ftier 1 101 102
fdiv 1 801
ftitulo 850
"""
vm.globals().sample = sample
ctx = vm.table(sider_dir=".")

def parser(name, function="read_world"):
    text = Path("sider/experimental", "fl26"+name+".lua").read_text(encoding="utf8")
    vm.compile(text)
    block = re.search(r"local function "+function+r"\(.*?\nend\b", text, re.S)
    return vm.execute(block[0]+"\nreturn "+function)

groups = parser("confgroups", "read_line")("")
assert groups.subs[1][2] == 2 and groups.subnames[1][4] == "North"
assert groups.fifa[1][2] == 5 and groups.lnames[1][3] == "Example"
assert groups.views[1][2][2] == 102
clubs = parser("clubs")(ctx)
assert len(clubs[0]) == 1 and clubs[4][2][1] == 102
assert len(clubs[5].ftier) == 2 and clubs[5].ftitulo[1] == 850
swiss = parser("swiss")
line = "uecl " + " ".join(map(str, range(1, 37))) + "\n"
vm.globals().sample = sample + line
result = swiss(ctx)
assert len(result) == 12 and result[-1][36] == 36 and len(result[0]) == 1
for bad in (line + line, "uecl 1 2", line.replace(" 36", " 35")):
    vm.globals().sample = sample + bad
    assert swiss(ctx)[-1] is False
print("Three Studio Lua modules compiled and synthetic world checks passed")

# Both the periodic path and the regional F8 retry must call the reload guard first.
text = Path("sider/experimental/fl26swiss.lua").read_text(encoding="utf8")
start = text.index("local function guarded_ko_tick()")
end = text.index("\nend", text.index("function m.key_down", start)) + 4
vm.execute("""
local ticks, brasil_portao_tentativas = 0, 0
local m, events, cq_drain = {}, "", true
local function drain() end
local function brasil_portao() events = events .. "G" end
local function dll_ko_tick() events = events .. "T" end
""" + text[start:end] + """
for i=1,63 do m.make_key() end
assert(events == "")
m.make_key()
assert(events == "GT")
m.key_down(nil, 0x77)
assert(events == "GTGT")
""")
print("Reload guard precedes periodic and regional retry ticks")

vm.globals().sample = """league 801 clubs=12 name=One
league 802tail
league 803 clubs=9tail
brpickuf 406 1 Example
brpickuf 406 1 Duplicate
brpickuf 465 1 Excluded
brpickplace 410 199 Example
"""
leagues = parser("comptab")(ctx)
assert len(leagues) == 2 and leagues[1].clubs == 12 and leagues[2].clubs is None
assert len(vm.globals().BR_PICK_SLOTS) == 1
assert vm.globals().PICK_PLACES[1][2] == 199
match = Path("sider/fl26match.lua").read_text(encoding="utf8")
vm.compile(match)
assert "local FIRST, MASK = 65536, 0xffffffff" in match
regen = Path("sider/fl26regen.lua").read_text(encoding="utf8")
vm.compile(regen)
assert regen.count('ctx.register("livecpk_rewrite"') == 1
assert 'ctx.register("livecpk_get_filepath"' in regen
assert "    youth(h, dllpath)" in regen
start = regen.index("  local flags = FLAGS")
end = regen.index("  local status = tonumber(install(base, flags))", start)
choose = vm.execute("local FLAGS = 3; local function log() end; return function(NEWGEN, CONVERT_OLD, png) "
                    + regen[start:end] + " return flags end")
assert choose(False, True, 1) == 3 and choose(True, True, None) == 3
assert choose(True, False, 1) == 7 and choose(True, True, 1) == 15
print("Table parsing, match defaults and optional generation flags passed")

# Exercise the ordering code, including an existing league and a repeated view.
text = Path("sider/experimental/fl26comptab.lua").read_text(encoding="utf8")
start = text.index("    local last_brazil = 199")
end = text.index("    install_order(", start)
vm.execute("""
local slot_rank, slot_after, order, NSLOTS = {[199]=1}, {[407]=199}, {407}, 465
local BR_PICK_SLOTS = {406,407}
local PICK_PLACES = {{410,199},{410,199},{411,411},{412,465}}
""" + text[start:end] + """
assert(#order == 3 and order[2] == 406 and order[3] == 410)
assert(slot_rank[410] == 1 and slot_rank[406] > 1 and slot_rank[406] < 2)
""")
