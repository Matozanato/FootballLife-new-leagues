--[[
fl26bodykit -- loader for fl26bodykit.dll: a player's own body parts (BODYKIT-PID-ENGINE).

The Bodykit root keeps per-player parts at
  Asset\model\character\face\real\<pid>\#Win\<part>.fmdl          (pants_in_sub, pants_out_sub, socks_*)
  Asset\model\character\face\real\<pid>\nocloth\#Win\<part>.fmdl  (pants_00X, shirt_*, sleeve_*)
The game never asks for them (it asks uniform\nocloth\<part> or the common part by code). The DLL
puts two detours in the uniform loader (0x141a8affc part join, 0x141a8a4f2 pants) and points the part's path at the player's
file when it is on disk; nothing changes for anyone else.

sider.log shows the redirects the DLL made ("redirect pid ...") and, from the game's own file
requests, the first per-player body files it read ("request ...").

ENTRADA-POLO: in a Master League match the user's club (_G.MLMYTEAM_CLUBE, from MLMyTeam) arrives in the polo
(bus, corridor, locker room) and is back in the match uniform from the first entrance cut on the pitch (ent_016).
The DLL dresses the entrance cast (FixDemoEntrance setup) and re-dresses the same actors when Lua sees the
pitch cut. The polo's files: MLMyTeam serves <club>\Asset\model\character\parts\polo\... per club.
sider.log: "fl26bodykit: entrance: ..." lines.
]]
local m = {}
local LOG_REQUESTS = 200      -- request lines written to sider.log per session (0 = none)
local POLO = 0                -- 1 = the user's Master League club arrives in the polo; 0 = off (no reinstall)
local POLO_CODE = 0x0c        -- fixdemo clothes code: 0x0c polo (outfit 3), 0x10 polo (outfit 1)
local POLO_KEEPER = 0         -- 1 = the keeper arrives in the polo too
local PITCH_CUT = 16          -- first entrance cut on the pitch (ent_016): the uniform comes back there

local dll_log, logbuf
local ticks, nreq = 0, 0
local ent_config, ent_pitch, pitched = nil, nil, true
local home_id, away_id
local sep = string.char(92)
local BODY = "face[" .. sep .. "/]real[" .. sep .. "/]%d+[" .. sep .. "/].-%.fmdl$"

-- the DLL writes its own counts ("parts N: ...") every 64 parts; a Lua line at after_set_conditions came
-- before the match load and read 0 (bk-pid-1..3), so there is none
local function drain()
  if not dll_log then return end
  local n = tonumber(dll_log(logbuf, 16384))
  if n > 0 then
    for line in ffi.string(logbuf, n):gmatch("[^\n]+") do log("fl26bodykit: " .. line) end
  end
end

-- -1 = nobody (not the Master League, or the user's club is not in this match), 0 = home, 1 = away
local function ent_side()
  local c = tonumber(_G.MLMYTEAM_CLUBE)
  if not c then return -1 end
  if tonumber(home_id) == c then return 0 elseif tonumber(away_id) == c then return 1 end
  return -1
end

function m.set_teams(ctx, home, away)
  home_id, away_id = home, away
  pitched = false
  if ent_config then
    local side = ent_side()
    ent_config(side, POLO_CODE, POLO_KEEPER)
    log(string.format("fl26bodykit: entrance: club %s, home %s, away %s -> side %d", tostring(_G.MLMYTEAM_CLUBE), tostring(home), tostring(away), side))
  end
end

function m.make_key(ctx, filename)
  ticks = ticks + 1
  if ticks % 32 == 0 then drain() end
  if not pitched then
    local cut = tonumber(filename:match("ent[" .. sep .. "/]cut_data[" .. sep .. "/]ent_(%d%d%d)"))
    if cut and cut >= PITCH_CUT then
      pitched = true
      ent_pitch()
      log("fl26bodykit: entrance: pitch cut ent_" .. string.format("%03d", cut) .. " -> uniform")
    end
  end
  if nreq < LOG_REQUESTS and filename:find(BODY) then
    nreq = nreq + 1
    log("fl26bodykit: request " .. filename)
  end
  return nil
end

local function load_dll(path)
  local n = ffi.C.fl26bodykit_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
  if n > 0 then
    local w = ffi.new("uint16_t[?]", n)
    ffi.C.fl26bodykit_MultiByteToWideChar(65001, 0, path, -1, w, n)
    local h = ffi.C.fl26bodykit_LoadLibraryW(w)
    if h ~= nil then return h end
  end
  return nil
end

function m.init(ctx)
  if ffi == nil then log("fl26bodykit: global ffi is nil -- set luajit.ext.enabled = 1"); return end
  ffi.cdef([[
    void* fl26bodykit_LoadLibraryW(const uint16_t*) __asm__("LoadLibraryW");
    int   fl26bodykit_MultiByteToWideChar(unsigned int, unsigned long, const char*, int, uint16_t*, int) __asm__("MultiByteToWideChar");
    void* fl26bodykit_GetProcAddress(void*, const char*) __asm__("GetProcAddress");
    void* fl26bodykit_GetModuleHandleA(const char*) __asm__("GetModuleHandleA");
    unsigned long fl26bodykit_GetLastError(void) __asm__("GetLastError");
  ]])
  local dir = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep
  local dllpath = dir .. "modules" .. sep .. "fl26bodykit.dll"
  local h = load_dll(dllpath)
  if h == nil then
    log(string.format("fl26bodykit: LoadLibrary failed (err %d): %s", tonumber(ffi.C.fl26bodykit_GetLastError()), dllpath)); return
  end
  local pi = ffi.C.fl26bodykit_GetProcAddress(h, "fl26_bodykit_install")
  local pl = ffi.C.fl26bodykit_GetProcAddress(h, "fl26_bodykit_log")
  if pi == nil or pl == nil then log("fl26bodykit: GetProcAddress failed"); return end
  local install = ffi.cast("int (*)(uint64_t, const char*)", pi)
  dll_log   = ffi.cast("int (*)(char*, int)", pl)
  logbuf = ffi.new("char[16384]")
  local base = ffi.cast("uint64_t", ffi.C.fl26bodykit_GetModuleHandleA(nil))
  if POLO == 1 then
    local ei = ffi.C.fl26bodykit_GetProcAddress(h, "fl26_bodykit_ent_install")
    local ec = ffi.C.fl26bodykit_GetProcAddress(h, "fl26_bodykit_ent_config")
    local ep = ffi.C.fl26bodykit_GetProcAddress(h, "fl26_bodykit_ent_pitch")
    local es = (ei ~= nil and ec ~= nil and ep ~= nil) and tonumber(ffi.cast("int (*)(uint64_t)", ei)(base)) or -1
    drain()
    if es == 0 then
      ent_config = ffi.cast("void (*)(int, int, int)", ec)
      ent_pitch  = ffi.cast("void (*)(void)", ep)
      ctx.register("set_teams", m.set_teams)
    else
      log(string.format("fl26bodykit: entrance polo off (status %d: -1 = old DLL, 2 = the game's bytes differ, 4 = memory)", es))
    end
  end
  -- shortcut: one root (the Bodykit cpk.root of sider.ini); another root with per-pid parts needs its own line here
  local root = dir .. "livecpk" .. sep .. "_Example" .. sep .. "Bodykit" .. sep .. "Asset" .. sep .. "model"
               .. sep .. "character" .. sep .. "face" .. sep .. "real" .. sep
  local status = tonumber(install(base, root))
  drain()
  if status ~= 0 then
    log(string.format("fl26bodykit: not installed (status %d: 2 = the game's bytes differ, 3 = no player folder under %s, 4 = memory)", status, root))
    if not ent_config then dll_log = nil; return end
  else
    log("fl26bodykit: on")
  end
  ctx.register("livecpk_make_key", m.make_key)
end

return m
