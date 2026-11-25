--[[
fl26kitguard -- the Kit Server's goalkeeper pick on a club with no kit of the game.

What went wrong. With "Kits you can edit in the game" (the recipe's editable_kits) a new club
borrows no kit from a club of the game, so it has no licensed kit and ctx.kits.get(team, kit)
answers nil for it. The Kit Server (common\kits.lua) picks the goalkeepers' kits at every
kick-off in choose_gk_kits, which reads p_home.ShirtColor1 off that answer without looking:

    [string "common\kits.lua"]:1143: attempt to index local 'p_home' (a nil value)

and the match never starts (Discord, LumpierTheGunner, 2026-10-07: every match crashed with
the box ticked).

What this does. ctx.kits.get is looked up on every call, so it can be wrapped once here for
every module. Only when the answer is nil AND the caller is choose_gk_kits does the wrapper
hand back a neutral grey kit: that function wants nothing but the two shirt colours, to pick
goalkeeper kits that stand out from them. Every other caller still gets nil, so the Kit
Server's "unlicensed, kits disabled" test (has_kit = ctx.kits.get(team, 0)) and its fallbacks
work as before. Sider has no debug library, so the caller is told apart by the order of calls
instead: choose_gk_kits asks ctx.kits.get_current_kit_id(side) and right away
ctx.kits.get(<that side's team>, <that kit id>). The id is remembered when it is asked and used up
by the next get; get_current_team forgets it, because the licence test in load_configs_for_team is
always reached after a get_current_team or with no kit id asked at all.

Only a kit id that came back for side 0 (home) or 1 (away) is remembered: an ask that fails (no id)
or names another side forgets the one before, so the next get cannot use up an earlier ask's id
(Football4Life, 24.11.2026). An init again wraps nothing twice; it only forgets the id asked.
]]

local m = {}
local GREY = "#808080"
local guarded = {}   -- ctx.kits tables wrapped here -> their state, so an init again wraps nothing twice

function m.init(ctx)
  local k = ctx.kits
  if type(k) ~= "table" or type(k.get) ~= "function" or type(k.get_current_kit_id) ~= "function" then
    log("fl26kitguard: ctx.kits.get not there -- nothing to guard")
    return
  end
  local st = guarded[k]
  if st then
    st.ctx, st.side, st.kit = ctx, nil, nil
    log("fl26kitguard: ctx.kits.get already wrapped -- the kit id asked before is forgotten")
    return
  end
  st = { ctx = ctx, side = nil, kit = nil, count = 0 }
  guarded[k] = st
  local get, cur_kit, cur_team = k.get, k.get_current_kit_id, k.get_current_team
  k.get_current_kit_id = function(side, ...)
    st.side, st.kit = nil, nil
    local id, is_gk = cur_kit(side, ...)
    if id ~= nil and (side == 0 or side == 1) then st.side, st.kit = side, id end
    return id, is_gk
  end
  if type(cur_team) == "function" then
    k.get_current_team = function(...)
      st.side, st.kit = nil, nil
      return cur_team(...)
    end
  end
  k.get = function(team, kit, ...)
    local side, akit = st.side, st.kit
    st.side, st.kit = nil, nil
    local r = get(team, kit, ...)
    if r == nil and side ~= nil and kit == akit then
      local want
      if side == 0 then want = st.ctx.home_team else want = st.ctx.away_team end
      if want ~= nil and team == want then
        st.count = st.count + 1
        if st.count <= 20 then
          log(string.format("fl26kitguard: team %s has no kit of the game (kit %s) -- grey for the goalkeeper pick",
                            tostring(team), tostring(kit)))
        end
        return { ShirtColor1 = GREY, ShirtColor2 = GREY }
      end
    end
    return r
  end
  log("fl26kitguard: ctx.kits.get wrapped -- a club without a kit of the game no longer stops the goalkeeper pick")
end

return m
