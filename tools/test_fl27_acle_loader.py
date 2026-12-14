from pathlib import Path

from lupa.luajit21 import LuaRuntime


source = Path(__file__).resolve().parents[1] / "sider/experimental/fl27acle.lua"
lua = LuaRuntime()
lua.globals().loader = lua.execute(source.read_text(encoding="utf-8"))
lua.execute(r"""
next = nil
local mode, missing, registered, active, calls
local draw = "groupLeagueTable.bin"
local standings = "rankingGroupLeaguePes.bin"
local root = "D:\\SiderAddons\\modules\\fl27acle\\"
local ctx = {sider_dir="D:\\SiderAddons\\"}
function ctx.register(event, fn)
  assert(event == "livecpk_get_filepath" and not registered)
  registered = fn
end
function log() end
function io.open(path)
  if path == missing or not mode then return nil end
  assert(path == root.."mode.txt" or path == root..draw or path == root..standings or path == root.."conference36.bin" or path == root.."fl27u15.bin" or path == root.."fl27cups.bin" or path == root.."fl27ic.bin" or path == root.."fl27tree.bin" or path == root.."fl27acl2.bin")
  return {read=function() return mode end, close=function() end}
end
ffi = {cdef=function() end, cast=function(_, ptr) return ptr end, C={}}
function ffi.C.acle_module(dll)
  if dll ~= missing then return dll end
end
function ffi.C.acle_proc(dll, symbol)
  assert((dll == "fl26cupmode.dll" and symbol == "fl26_cupmode_acle_layout")
      or (dll == "fl26swiss.dll" and symbol == "fl26_swiss_acle_layout"))
  if symbol ~= missing then
    return function() calls = calls + 1; return active end
  end
end
local function boot(value, absent)
  mode, missing, registered, calls = value, absent, nil, 0
  loader.init(ctx)
end
boot(); assert(not registered)
boot("unknown"); assert(not registered)
boot("draw", root..draw); assert(not registered)
boot("table", "fl26swiss.dll"); assert(not registered)
boot("draw", "fl26_cupmode_acle_layout"); assert(not registered)
for _, option in ipairs({"draw", "table", "both"}) do
  boot(option)
  assert(registered)
  for i=1,100000 do
    assert(not registered(ctx, "common/other/general/"..draw))
  end
  assert(calls == 0)
  for _, state in ipairs({0, 1, 3172, 3173, 3174, 3175, 3176, 3177, 36, 0, -1}) do
    active = state
    local d = registered(ctx, "COMMON\\menu\\general\\"..draw)
    local t = registered(ctx, "common/menu/general/"..standings)
    local layouts = {[1]=draw, [36]="conference36.bin", [3172]="fl27u15.bin", [3173]="fl27cups.bin", [3174]="fl27ic.bin", [3175]="fl27tree.bin", [3176]="fl27acl2.bin", [3177]="fl27acl2.bin"}
    assert(d == (option ~= "table" and layouts[state] and root..layouts[state] or nil))
    assert(t == (state == 1 and option ~= "draw" and root..standings or nil))
  end
  assert(calls == (option == "both" and 22 or 11), "calls " .. calls)
end
boot("draw", root.."fl27u15.bin")
active=3172
assert(not registered(ctx, "common/menu/general/"..draw))
""")
print("ACLE loader: OK")
