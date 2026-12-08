--[[
fl26regen -- loader for fl26regen.dll: regens are new players.

In Master League the game never adds a player. A retiring player is turned back into a
16-year-old in place -- same id, same name, same face, and the same potential, so a
regenerated star is the same star again. The DLL wraps that function (0x141534cc0) and the
save loader (0x1412e5eb0):

  * a regen gets a new potential before the game rebuilds him, so the game's own passes make
    him an ordinary 16-year-old most of the time (a bell curve around the database's middle,
    and now and then a real talent) -- you cannot tell which one from his ratings at 16;
  * a regen gets a new name: a family name and a given name of two other players of the same
    country, in that country's order, with the shirt spelling of the family name;
  * the save does not keep names, so after every load the DLL finds the regens again (younger
    than the database says they should be by now) and gives each the same name back;
  * a regen does not keep the old player's 3D face: the game finds a real face by the player id
    alone, so this loader sends that file request to a name that does not exist, and the game
    draws the generic head from his appearance data (FACES below);
  * with the face pack (modules\fl26regen_faces.bin and a livecpk root with
    common\render\symbol\player\regen\<n>.dds) a regen gets one of the pack's faces of his part
    of the world, and the portrait that goes with it. make_key keeps the original player portrait
    filename, returns a stable key for the pack portrait, and get_filepath resolves that key to
    the DDS. The pack holds game renders, so it is not in this repository: Mod Studio's module
    pack carries it, and "Install the modules" puts it in place. Without it a regen keeps the
    generic face.
  * the world's own new players (a new club's squad, an imported squad) would all have the same
    default look: the world file (modules\fl26world.txt) lists their ids in "newfaces" lines,
    and with the face pack each gets a pack face of his part of the world and its portrait, as a
    regen does ("newfaces3d": the 3D face only, the player keeps his own portrait). A player
    with his own face is not listed.
  * a player given a face made for another player (Mod Studio's Face) takes that player's
    appearance as well, from "faceapp <his id>:<the face's id>" lines: the face model brings
    the head, the appearance record the body and its skin colour (GitHub #102).
  * a new player can be given a face of the pool by its number: "poolface <his id>:<k>" lines
    (k = the face's place in fl26regen_faces.bin), over the one his id would pick (mato 22.11.:
    the face nearest his miniface's skin, hair and beard).
  * the game loads PlayerAppearance.bin into a table of 30,024 records without a check, so a
    face pack with more records wrote past it and Edit crashed (GitHub #65): the DLL caps that
    load at 30,023, whether or not the other parts are used. With fl26appcap.lua (listed
    BEFORE this module) the table holds 65,000 records and the cap is 64,999.

  * capture mode, for making the face pool's portraits (tools/facemini.py): only when
    modules\fl26regen_capture.txt is there at the start. "player <id> face <k>" in it draws that
    player with pack face k (the DLL reads the file every 100 ms and answers in
    fl26regen_capture.ack); his real face is hidden and his portrait is face k's. Never shipped.

FLAGS: 1 = new names, 2 = new potential; 3 = both.

Log: the DLL keeps a small text log; this loader drains it into sider.log every so often.
The counts show in the sider overlay (pick fl26regen there); F10 while it is shown also
writes them into sider.log. A call of this module that takes 20 ms or more (the faces pass, a
new player's portrait) is logged as "fl26regen: slow: ..." (Game Plan lag, 21.11.).

Requires sider.ini: luajit.ext.enabled = 1 (global ffi).
--]]

local m = {}
local FLAGS = 3
local FACES = true        -- hide the real face and portrait of a regen
local DEBUG = false       -- log the first face/portrait file names seen

local dll_log, dll_stats, dll_is, dll_face, dll_faces, logbuf, statbuf
local dll_cap_id, dll_cap_face  -- capture mode only
local nfaces = 0
local ncopies = 0
local ticks = 0
local hidden = 0
local portraits = 0       -- new players' portrait requests sent to a pack portrait

-- Game Plan lag (21.11., ticket 1573478092771434706): with this module on, the cursor on a new
-- player with a pack portrait costs one frame of 160-240 ms, every time; off, none. Every
-- portrait number of the shipped pack has its regen\<k>.dds (100 files, mszip checks it), so a
-- missing file is not it. To tell whether the time is spent here (the faces pass make_key starts,
-- or the rewrite) or in the game's load of the picture, a call of ours that takes SLOW_MS or more
-- is written into sider.log (the first 20, then every 100th).
local SLOW_MS = 20
local qpc, qpf, now_ms, ansi_path
local slow = 0
local function timed(what, t0)
  if not t0 then return end
  local ms = now_ms() - t0
  if ms < SLOW_MS then return end
  slow = slow + 1
  if slow <= 20 or slow % 100 == 0 then
    log(string.format("fl26regen: slow: %s took %.1f ms (%d slow call(s) so far)", what, ms, slow))
  end
end

local function drain(reason)
  if not dll_log then return end
  local n = tonumber(dll_log(logbuf, 4096))
  if n > 0 then
    for line in ffi.string(logbuf, n):gmatch("[^\n]+") do log("fl26regen: " .. line) end
  end
  if reason then
    dll_stats(statbuf)
    log(string.format("fl26regen: %s -- regens %d (named %d, new potential %d, past the side table %d); loads %d, named again %d, %d year(s) played; %d names in the pools",
                      reason, tonumber(statbuf[0]), tonumber(statbuf[1]), tonumber(statbuf[6]), tonumber(statbuf[7]),
                      tonumber(statbuf[2]), tonumber(statbuf[3]), tonumber(statbuf[4]), tonumber(statbuf[5])))
    log(string.format("fl26regen: %d actual-regen 3D face requests hidden; %d portraits of new players "
                      .. "served from the pack; %d call(s) of %d ms or more", hidden, portraits, slow, SLOW_MS))
  end
end

-- The game asks by common\render\symbol\player\<id>.dds. Keep that filename and give Sider a
-- stable key for the shared pack DDS instead; get_filepath below resolves the key. Rewriting the
-- portrait path caused Game Plan to repeat the resource request thousands of times (MS-GAMEPLAN).
local sep = string.char(92)
local PORTRAIT = "symbol" .. sep .. "player" .. sep .. "(%d+)%.dds$"
local PORTRAIT_KEY_NAMESPACE = "fl26regen" .. sep .. "portrait" .. sep
local portrait_dir

local function synthetic_portrait_key(k)
  if k >= 0 then return PORTRAIT_KEY_NAMESPACE .. k .. ".dds" end
  return PORTRAIT_KEY_NAMESPACE .. "fallback.dds"
end

local function synthetic_portrait_part(key)
  if type(key) ~= "string" or key:sub(1, #PORTRAIT_KEY_NAMESPACE) ~= PORTRAIT_KEY_NAMESPACE then
    return nil
  end
  local tail = key:sub(#PORTRAIT_KEY_NAMESPACE + 1)
  local k = tail:match("^(%d+)%.dds$")
  if k then return tonumber(k) end
  if tail == "fallback.dds" then return -1 end
end

local function portrait_synthetic_key(filename)
  local sid = filename:match(PORTRAIT)
  if not sid then return nil end
  local id = tonumber(sid)
  if dll_cap_id then
    local c = tonumber(dll_cap_id())
    if c > 0 and id == c then
      local k = tonumber(dll_cap_face())
      if k < 0 then return nil end
      return synthetic_portrait_key(k), "capture"
    end
  end
  if dll_is(id) ~= 0 then
    local k = nfaces > 0 and tonumber(dll_face(id)) or -1
    return synthetic_portrait_key(k), "regen"
  end
  if nfaces == 0 then return nil end
  local k = tonumber(dll_face(id))
  if k < 0 then return nil end
  return synthetic_portrait_key(k), "imported"
end

function m.make_key(ctx, filename)
  ticks = ticks + 1
  if ticks % 32 == 0 then
    drain(nil)
    if nfaces > 0 or ncopies > 0 then
      local t0 = now_ms and now_ms()
      local n = tonumber(dll_faces())
      if n >= 0 then timed("faces pass (" .. n .. " records)", t0) end
    end
  end
  local key, kind = portrait_synthetic_key(filename)
  if key and kind == "imported" then portraits = portraits + 1 end
  return key
end

-- Asset\model\character\face\real\<id>\...  and  common\render\symbol\player\<id>.dds
local FACE = "face" .. sep .. "real" .. sep .. "(%d+)" .. sep
local seen = 0
function m.rewrite(ctx, filename)
  local id = filename:match(FACE)
  local what = "face"
  if not id then id = filename:match(PORTRAIT); what = "portrait" end
  if not id then return nil end
  if DEBUG and seen < 80 then seen = seen + 1; log("fl26regen: [debug] " .. filename) end
  if what == "portrait" then return nil end
  if dll_cap_id then
    -- capture mode: the chosen player shows the capture face, never his own model or picture
    local c = tonumber(dll_cap_id())
    if c > 0 and tonumber(id) == c then
      return (filename:gsub(FACE, "face" .. sep .. "real" .. sep .. "regen" .. sep, 1))
    end
  end
  if dll_is(tonumber(id)) == 0 then return nil end
  hidden = hidden + 1
  if hidden <= 20 then log(string.format("fl26regen: %s of regen %s hidden (%s)", what, id, filename)) end
  return (filename:gsub(FACE, "face" .. sep .. "real" .. sep .. "regen" .. sep, 1))
end

local function resolve_synthetic_portrait(filename, key)
  local k = synthetic_portrait_part(key)
  if not k or not filename:match(PORTRAIT) then return nil end
  local leaf = k >= 0 and (k .. ".dds") or "regen.dds"
  local path = portrait_dir .. sep .. leaf
  local f = io.open(ansi_path(path), "rb")
  if not f then return nil end
  f:close()
  return path
end

function m.get_filepath(ctx, filename, key)
  return resolve_synthetic_portrait(filename, key)
end

-- sider hands key_down only to the module shown in its overlay, so the counts live there:
-- open the overlay, pick fl26regen, and F10 also writes them into sider.log
function m.overlay_on(ctx)
  drain(nil)
  if not dll_stats then return "fl26regen: not installed" end
  dll_stats(statbuf)
  return string.format("fl26regen  (F10 = write this into sider.log)\n"
                       .. "regens %d: named %d, new potential %d, past the side table %d\n"
                       .. "loads %d, named again %d, %d year(s) played; %d names in the pools\n"
                       .. "faces in the pack %d; actual-regen 3D face requests hidden %d\n"
                       .. "new players' portraits served from the pack %d; calls of %d ms or more %d",
                       tonumber(statbuf[0]), tonumber(statbuf[1]), tonumber(statbuf[6]), tonumber(statbuf[7]),
                       tonumber(statbuf[2]), tonumber(statbuf[3]), tonumber(statbuf[4]), tonumber(statbuf[5]),
                       nfaces, hidden, portraits, SLOW_MS, slow)
end

function m.key_down(ctx, vkey)
  if vkey == 0x79 then drain("F10 report") end      -- F10
end

-- The world file's face lines, read once for both lists below (Football4Life, 24.11.2026: it was
-- read twice at every start): { {rest of a newfaces line, 1 for newfaces3d} }, { rest of a faceapp line },
-- { rest of a poolface line }
local function face_lines(dllpath)
  local ranges, copies, picks = {}, {}, {}
  local f = io.open((dllpath:gsub("fl26regen%.dll$", "fl26world.txt")), "r")
  if not f then return ranges, copies, picks end
  for line in f:lines() do
    local kind, rest = line:match("^%s*(newfaces3?d?)%s+(.*)$")
    if kind == "newfaces" or kind == "newfaces3d" then
      ranges[#ranges + 1] = { rest, kind == "newfaces3d" and 1 or 0 }
    else
      rest = line:match("^%s*faceapp%s+(.*)$")
      if rest then
        copies[#copies + 1] = rest
      else
        rest = line:match("^%s*poolface%s+(.*)$")
        if rest then picks[#picks + 1] = rest end
      end
    end
  end
  f:close()
  return ranges, copies, picks
end

-- A token is taken whole or not at all (Football4Life, 24.11.2026): the old digit scan read
-- "-7" as player 7, "12junk" as 12, "15-" as 15 and "12:9bad" as 12 wearing 9's appearance.
-- Tokens are split at spaces, commas and semicolons; ids are unsigned 32-bit, as the DLL takes them.
local U32 = 4294967295
local skipped, skipped_example = 0, nil
local function skip(token)
  skipped = skipped + 1
  skipped_example = skipped_example or token
end

-- "newfaces 179673-179900 179950" / "newfaces3d 179901": the world's new players
local function new_players(add, ranges)
  local n, players, listed = 0, 0, 0
  for _, row in ipairs(ranges) do
    for token in row[1]:gmatch("[^%s,;]+") do
      local a, b = token:match("^(%d+)%-(%d+)$")
      local lo = tonumber(a or token:match("^%d+$") or "")
      local hi = b and tonumber(b) or lo
      if lo and hi >= lo and hi <= U32 then
        n = tonumber(add(lo, hi, row[2]))
        players = players + hi - lo + 1
        listed = listed + 1
      else
        skip(token)
      end
    end
  end
  if players > 0 then log(string.format("fl26regen: %d new players of the world get pack faces (%d ranges)", players, n)) end
  -- 24.11.2026 (t2_ecom): the DLL held 32,768 of more ranges and said nothing; the players of the
  -- ranges it did not take keep the game's default head
  if n < listed then
    log(string.format("fl26regen: WARNING the module holds %d of the %d ranges of fl26world.txt: "
                      .. "the new players of the other %d keep the game's default head", n, listed, listed - n))
  end
end

-- "faceapp 179700:36912 179701:40510": player 179700 wears the face made for 36912 (#102)
local function face_copies(copy, copies)
  local n = 0
  for _, rest in ipairs(copies) do
    for token in rest:gmatch("[^%s,;]+") do
      local to, from = token:match("^(%d+):(%d+)$")
      local dst, src = tonumber(to), tonumber(from)
      if dst and dst <= U32 and src <= U32 then
        n = tonumber(copy(dst, src))
      else
        skip(token)
      end
    end
  end
  if n > 0 then log(string.format("fl26regen: %d player(s) take the appearance of the face they were given", n)) end
  return n
end

-- "poolface 179700:1234 179701:88": player 179700 wears face 1234 of the pack (mato 22.11.)
local function face_picks(pick, picks)
  local n = 0
  for _, rest in ipairs(picks) do
    for token in rest:gmatch("[^%s,;]+") do
      local a, b = token:match("^(%d+):(%d+)$")
      local id, k = tonumber(a), tonumber(b)
      if id and id >= 1 and id <= U32 and k <= 2147483647 then
        n = tonumber(pick(id, k))
      else
        skip(token)
      end
    end
  end
  if n > 0 then log(string.format("fl26regen: %d new player(s) wear the pool face named for them", n)) end
  return n
end

-- "youth 1234 min=15 max=18 clubs=5001:0,5002:812" / "youthids 5001 180000-180029": the world's
-- youth leagues (Mod Studio's age limits). The DLL replaces a listed player of a youth club who is
-- older than "max" at New Year, through the game's own retirement (see fl26regen.c, "youth").
-- "clubs=" may be left out: the DLL reads the league's clubs from the game. Without any
-- "youthids" line (a world built before them) every player of a youth club counts -- a Become a
-- Legend player in one too, so the log says so.
local function youth(h, dllpath)
  local pc = ffi.C.GetProcAddress(h, "fl26_regen_youth_club")
  local pl = ffi.C.GetProcAddress(h, "fl26_regen_youth_league")
  local pi = ffi.C.GetProcAddress(h, "fl26_regen_youth_ids")
  local pa = ffi.C.GetProcAddress(h, "fl26_regen_youth_all")
  local pn = ffi.C.GetProcAddress(h, "fl26_regen_youth_install")
  if pc == nil or pl == nil or pi == nil or pa == nil or pn == nil then return end
  local club = ffi.cast("int (*)(uint32_t, int)", pc)
  local league = ffi.cast("int (*)(uint32_t, int)", pl)
  local ids = ffi.cast("int (*)(uint32_t, uint32_t)", pi)
  local f = io.open((dllpath:gsub("fl26regen%.dll$", "fl26world.txt")), "r")
  if not f then return end
  local leagues, clubs, ranges, full = 0, 0, 0, false
  for line in f:lines() do
    local w1, rest = line:match("^%s*(youth%a*)%s+(.*)$")
    if w1 == "youth" then
      local rid = tonumber(rest:match("^(%d+)") or "")
      local max = tonumber(rest:match("%smax=(%d+)") or "")
      if rid and max then
        local n = tonumber(league(rid, max))
        if n < 0 then full = true else leagues = n end
        for t in (rest:match("%sclubs=(%S+)") or ""):gmatch("(%d+):%d+") do
          n = tonumber(club(tonumber(t), max))
          if n < 0 then full = true else clubs = n end
        end
      end
    elseif w1 == "youthids" then
      local first = true
      for a, b in rest:gmatch("(%d+)%-?(%d*)") do
        if first then first = false   -- the team id
        else
          local lo = tonumber(a)
          local n = tonumber(ids(lo, b ~= "" and tonumber(b) or lo))
          if n > 0 then ranges = n end
        end
      end
    end
  end
  f:close()
  if leagues == 0 and clubs == 0 then return end
  if full then log("fl26regen: WARNING more youth leagues or clubs than the module holds; the rest keep their old players") end
  if ranges == 0 then
    ffi.cast("void (*)(int)", pa)(1)
    log("fl26regen: youth leagues without youthids lines: every player of their clubs counts, a Become a Legend player too")
  end
  local st = tonumber(ffi.cast("int (*)(void)", pn)())
  if st == 0 then
    log(string.format("fl26regen: youth leagues: %d league(s), %d club(s) listed, %d id range(s); too old players are replaced at New Year",
                      leagues, clubs, ranges))
  else
    log("fl26regen: youth leagues NOT active (status " .. st .. ": " .. (st == 2 and "the retirement pass is not this game's bytes" or "could not wrap it") .. ")")
  end
end

-- B294 (Pelda 30.10.): ctx.sider_dir is UTF-8, and LoadLibraryA reads a name in the system's
-- code page: with the game in a folder named with a Czech u-ring, no DLL of ours loaded (error 126)
-- and the leagues had no fixtures. LoadLibraryW takes any folder name. The wide calls are declared
-- under this module's own names (as fl26slotnames does), so no other module's declaration can clash.
local function load_dll(path)
  local n = ffi.C.fl26regen_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
  if n > 0 then
    local w = ffi.new("uint16_t[?]", n)
    ffi.C.fl26regen_MultiByteToWideChar(65001, 0, path, -1, w, n)
    local h = ffi.C.fl26regen_LoadLibraryW(w)
    if h ~= nil then return h end
  end
  return ffi.C.LoadLibraryA(path)
end

-- B294: a path the DLL opens itself (fopen) goes in the system's code page, the way it reads it;
-- a name that code page cannot hold stays as it was
ansi_path = function(path)
  local n = ffi.C.fl26regen_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
  if n <= 0 then return path end
  local w = ffi.new("uint16_t[?]", n)
  ffi.C.fl26regen_MultiByteToWideChar(65001, 0, path, -1, w, n)
  local k = ffi.C.fl26regen_WideCharToMultiByte(0, 0, w, -1, nil, 0, nil, nil)
  if k <= 0 then return path end
  local a = ffi.new("char[?]", k)
  ffi.C.fl26regen_WideCharToMultiByte(0, 0, w, -1, a, k, nil, nil)
  return ffi.string(a)
end

function m.init(ctx)
  if ffi == nil then log("fl26regen: global ffi is nil -- set luajit.ext.enabled = 1"); return end
  ffi.cdef([[
    void*    LoadLibraryA(const char*);
    void*    fl26regen_LoadLibraryW(const uint16_t*) __asm__("LoadLibraryW");
    int      fl26regen_MultiByteToWideChar(unsigned int, unsigned long, const char*, int, uint16_t*, int) __asm__("MultiByteToWideChar");
    int      fl26regen_WideCharToMultiByte(unsigned int, unsigned long, const uint16_t*, int, char*, int, const char*, int*) __asm__("WideCharToMultiByte");
    void*    GetProcAddress(void*, const char*);
    void*    GetModuleHandleA(const char*);
    unsigned long GetLastError(void);
    typedef int  (*fl26_regen_install_t)(uint64_t, int);
    typedef int  (*fl26_regen_log_t)(char*, int);
    typedef void (*fl26_regen_stats_t)(uint32_t*);
    typedef int  (*fl26_regen_is_t)(uint32_t);
    typedef int  (*fl26_regen_faces_load_t)(const char*);
    typedef int  (*fl26_regen_faces_t)(void);
    typedef int  (*fl26_regen_new_t)(uint32_t, uint32_t, int);
    typedef int  (*fl26_regen_copy_t)(uint32_t, uint32_t);
    typedef int  (*fl26_regen_pick_t)(uint32_t, int);
    typedef int  (*fl26_regen_capture_watch_t)(const char*, const char*);
    int      fl26regen_QueryPerformanceCounter(int64_t*) __asm__("QueryPerformanceCounter");
    int      fl26regen_QueryPerformanceFrequency(int64_t*) __asm__("QueryPerformanceFrequency");
  ]])
  qpc, qpf = ffi.new("int64_t[1]"), ffi.new("int64_t[1]")
  if ffi.C.fl26regen_QueryPerformanceFrequency(qpf) ~= 0 and tonumber(qpf[0]) > 0 then
    local per_ms = tonumber(qpf[0]) / 1000
    now_ms = function() ffi.C.fl26regen_QueryPerformanceCounter(qpc); return tonumber(qpc[0]) / per_ms end
  end
  local sep = string.char(92)
  local sider_dir = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "")
  local dllpath = sider_dir .. sep .. "modules" .. sep .. "fl26regen.dll"
  portrait_dir = sider_dir .. sep .. "livecpk" .. sep .. "FL26 Regen Faces"
    .. sep .. "common" .. sep .. "render" .. sep .. "symbol" .. sep .. "player" .. sep .. "regen"
  local h = load_dll(dllpath)
  if h == nil then
    log(string.format("fl26regen: LoadLibraryA failed (err %d): %s", tonumber(ffi.C.GetLastError()), dllpath)); return
  end
  local pi = ffi.C.GetProcAddress(h, "fl26_regen_install")
  local pl = ffi.C.GetProcAddress(h, "fl26_regen_log")
  local ps = ffi.C.GetProcAddress(h, "fl26_regen_stats")
  local pq = ffi.C.GetProcAddress(h, "fl26_regen_is")
  if pi == nil or pl == nil or ps == nil or pq == nil then log("fl26regen: GetProcAddress failed"); return end
  local install = ffi.cast("fl26_regen_install_t", pi)
  dll_log   = ffi.cast("fl26_regen_log_t", pl)
  dll_stats = ffi.cast("fl26_regen_stats_t", ps)
  dll_is    = ffi.cast("fl26_regen_is_t", pq)
  logbuf, statbuf = ffi.new("char[4096]"), ffi.new("uint32_t[8]")
  local pfl = ffi.C.GetProcAddress(h, "fl26_regen_faces_load")
  local pf1 = ffi.C.GetProcAddress(h, "fl26_regen_face")
  local pfa = ffi.C.GetProcAddress(h, "fl26_regen_faces")

  local base = ffi.cast("uint64_t", ffi.C.GetModuleHandleA(nil))
  local status = tonumber(install(base, FLAGS))
  if status == 0 then
    ctx.register("livecpk_make_key", m.make_key)
    ctx.register("overlay_on", m.overlay_on)
    ctx.register("key_down", m.key_down)
    local ranges, copies, picks   -- the world file's face lines, read at the first need
    local function rules()
      if not ranges then ranges, copies, picks = face_lines(dllpath) end
      return ranges, copies, picks
    end
    if FACES and pfl ~= nil and pf1 ~= nil and pfa ~= nil then
      dll_face  = ffi.cast("fl26_regen_is_t", pf1)
      dll_faces = ffi.cast("fl26_regen_faces_t", pfa)
      local pack = dllpath:gsub("fl26regen%.dll$", "fl26regen_faces.bin")
      nfaces = tonumber(ffi.cast("fl26_regen_faces_load_t", pfl)(ansi_path(pack)))
      log(nfaces > 0 and string.format("fl26regen: face pack loaded, %d faces", nfaces)
                     or "fl26regen: no face pack (" .. pack .. "), regens keep the generic face")
      -- f57: the new players whose look was changed in Edit, kept over a restart
      local ped = ffi.C.GetProcAddress(h, "fl26_regen_edits_file")
      if nfaces > 0 and ped ~= nil then
        local edits = dllpath:gsub("fl26regen%.dll$", "fl26regen_edits.txt")
        local nk = tonumber(ffi.cast("fl26_regen_faces_load_t", ped)(ansi_path(edits)))
        if nk > 0 then log(string.format("fl26regen: %d new player(s) keep the look changed in Edit (%s)", nk, edits)) end
      end
      -- before the new players: the faces pass gives each his face from the first scan on
      local ppick = ffi.C.GetProcAddress(h, "fl26_regen_pick")
      if nfaces > 0 and ppick ~= nil then
        local _, _, poolface = rules()
        face_picks(ffi.cast("fl26_regen_pick_t", ppick), poolface)
      end
      local pnew = ffi.C.GetProcAddress(h, "fl26_regen_new")
      if nfaces > 0 and pnew ~= nil then new_players(ffi.cast("fl26_regen_new_t", pnew), (rules())) end
      -- capture mode (tools/facemini.py): only with modules\fl26regen_capture.txt there now
      local captxt = dllpath:gsub("fl26regen%.dll$", "fl26regen_capture.txt")
      local cf = nfaces > 0 and io.open(ansi_path(captxt), "r")
      local pw = ffi.C.GetProcAddress(h, "fl26_regen_capture_watch")
      local pci = ffi.C.GetProcAddress(h, "fl26_regen_capture_id")
      local pcf = ffi.C.GetProcAddress(h, "fl26_regen_capture_face")
      if cf then
        cf:close()
        if pw ~= nil and pci ~= nil and pcf ~= nil then
          local ack = dllpath:gsub("fl26regen%.dll$", "fl26regen_capture.ack")
          if tonumber(ffi.cast("fl26_regen_capture_watch_t", pw)(ansi_path(captxt), ansi_path(ack))) == 1 then
            dll_cap_id = ffi.cast("fl26_regen_faces_t", pci)
            dll_cap_face = ffi.cast("fl26_regen_faces_t", pcf)
            log("fl26regen: CAPTURE MODE (" .. captxt .. "): delete that file and restart for a normal game")
          end
        else
          log("fl26regen: " .. captxt .. " is there but this DLL has no capture mode")
        end
      end
    end
    local pcopy = ffi.C.GetProcAddress(h, "fl26_regen_copy")
    if pfa ~= nil and pcopy ~= nil then
      dll_faces = dll_faces or ffi.cast("fl26_regen_faces_t", pfa)
      local _, faceapp = rules()
      ncopies = face_copies(ffi.cast("fl26_regen_copy_t", pcopy), faceapp)
    end
    if skipped > 0 then
      log(string.format("fl26regen: %d face token(s) of fl26world.txt skipped, not <id>, <id>-<id> or "
                        .. "<id>:<id> (the first: \"%s\")", skipped, skipped_example))
    end
    if FACES then
      ctx.register("livecpk_rewrite", m.rewrite)
      ctx.register("livecpk_get_filepath", m.get_filepath)
    end
    youth(h, dllpath)
    drain(nil)
    log("fl26regen: live, synthetic portrait keys from " .. portrait_dir
        .. " (counts in the sider overlay, F10 there = report)")
  else
    local msg = ({ [2] = "regen function signature mismatch", [3] = "save loader signature mismatch",
                   [4] = "an operand is not what this build expects", [5] = "out of memory",
                   [6] = "could not wrap a function" })[status] or "unknown"
    log("fl26regen: install FAILED (status " .. status .. ") -- " .. msg .. ". The game is unmodified.")
  end
end

return m
