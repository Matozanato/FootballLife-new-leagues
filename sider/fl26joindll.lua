--[[
fl26joindll -- loader for fl26join.dll, the module that gets the added leagues into a
Master League season.

The problem it solves. A league can exist, show its clubs in every menu, be picked as your
own club -- and never be given a single match. Measured on 2026-09-22 on a world of 41 added
leagues, each a first division standing in a country of its own: 8 entered the season, 33
never did, in any run. Picking a club from one of the 33 also derailed the whole world build
(a season starting in January, 24 countries with a season instead of 55, less than half the
matches) -- no table, no fixtures, and a mid-season review in June.

Why. Competitions enter a season on two occasions. At creation the season builder
0x1413156e0 admits a fixed list of calendar-year competitions. Everything else enters in
play, when the calendar reaches a registration date and register_all 0x141343bf0 is called
with the ids due that day. That list of ids comes from a case table over ids 2..175 compiled
into the exe; it cannot be extended by data, and most free ids in it point at an empty case.
The door every competition goes through, 0x1413ac170, said YES to every one of our ids it
was ever shown. Nothing ever showed them.

What the DLL does. It appends the ids listed below to the vector register_all receives (the
game's ids first, in their order, then ours), leaving out any id whose record already
carries a season year, so a league that entered by another route is never registered twice.
When the season builder asks the door about one of our ids at creation, the DLL answers no
(the builder treats that as a skip) -- the three of our ids that reuse a shipped
calendar-year id would otherwise get two schedules. Result: 39 of the 40 leagues present
were dealt a full 38-round season; the 40th is a split-season format, which is a separate
problem. Nothing is written to any table; the game's own registration then runs exactly as
it does for its own leagues.

What it does not do. It does not invent dates: the fixture dates still come from the
rulebook id, see docs/how-it-works.md.

The season rollover (added 2026-09-23). The game closes last season's competitions in July
and the calendar-year ones at New Year, from a list compiled into the exe, and the added
leagues were never on it: they kept last season's year, their points and matches added up
season on season, and the next registration refused them. The DLL now adds the listed ids to
the July list (and keeps them off the New Year one, since their season runs August to May),
so they close and re-open with the shipped leagues: new year, empty tables, a fresh
schedule. Measured through a July rollover and on past New Year of the next season. Still
not measured: a season created with a shipped club as your team.

The world file. When SiderAddons\modules\fl26world.txt exists (written by FL26 Mod Studio's
League Builder), the module takes its list of league ids from the file's `league` lines
instead of the built-in IDS list below; a world file with no leagues registers nothing.
Without the file it behaves as before. Split-season group phases (the world file's
`split ... groups=` ids, collected in TD_EXTRA) are only put on the July close list, never
registered; this needs an fl26join.dll that exports fl26_join_teardown_extra, and the log says
so when it does not.

The other three hooks only watch: enter_season 0x14158f420 (every id that enters, with the
return address that asked), the builder (the include list it was handed) and the door (for
our ids: its answer, the record's flag, kind and club count, and the caller). None of them
runs any game code -- the record is found by walking the regulation array. Every line is
also appended to fl26join.log in the SiderAddons folder the moment it is written, so a crash
during season creation cannot lose the answer. That file is worth attaching to a report.

The observation ring lives at 0x14252ebe0, 0x208 bytes: a counter, a write index, and 256
slots. It sits above 0x14252e800 and clear of every module that claims padding there: the
nullguards (..0x14252e900), fl26chain's ring (..0x14252ea08), fl26hdr192's trampolines
(..0x14252eb24), and, above this ring, the experimental fl26augseason, fl26superguard and
fl26seasonend (0x14252ee00..0x14252eef0). Do not take cave space without checking all of
sider/*.lua first -- a module that finds its padding occupied refuses its patches and says
so in one line that is easy to miss.

Requires sider.ini: luajit.ext.enabled = 1 (global ffi). Sider's sandbox has no pcall.
Load it after the null guards and before fl26hdr127.lua / fl26hdr192.lua.
--]]

local m = {}

-- The rulebook (regulation) ids of YOUR added leagues: the `regulation` column mkworld.py
-- printed. These are the 39 ids a default mkworld.py run hands out, in order. An id that
-- has no record in your world is harmless (the door refuses it and the log says so); an id
-- of yours that is missing here is a league that may never get a season.
local IDS = { 11, 49, 60, 61, 62, 74, 76, 93, 94, 96, 98, 100, 109, 110, 111, 112, 113, 114,
              121, 138, 139, 140, 143, 144, 145, 146, 170, 171, 173, 174, 176,
              178, 179, 180, 181, 182, 183, 184, 185, 190 }

-- Split-season group phases: closed on the July teardown with the added leagues, never
-- registered (fl26swiss fills them when the regular phase ends). Filled from the world file's
-- split lines (groups=); empty when the world has no split.
local TD_EXTRA = {}

-- National and super cups of our calendar-year countries must join the season builder
-- at creation, like the shipped cups. They stay separate from IDS: IDS are leagues.
local BUILDER_EXTRA = {}
local JULY_EXTRA = {}
local BUILDER_CONF = {}
local CAL_CUPS = {}       -- B333: {calendar cup, its league}

-- Competition.bin confederation code -> regulation runtime code (+0x300 bits 25..28).
-- 2 UEFA, 3 AFC, 4 CONMEBOL, 5 CAF, 6 CONCACAF, 7 OFC.
local RUNTIME_CONF = { [2] = 1, [3] = 2, [4] = 5, [5] = 6, [6] = 3, [7] = 0 }

-- The world file: modules\fl26world.txt, written by FL26 Mod Studio's League Builder.
-- One table per league -- id, then whatever the line gives: cid, region, country, slot, tier,
-- above, promote, demote, clubs, legs (numbers), name (text) -- in file order. nil when
-- there is no file: the module then keeps the built-in list above.
-- lab (21/11/2026, from the 0.3.0 lab): `jline <export> <numbers>` -> fl26join.dll's export int f(const uint32_t*, int)
-- (the regional pyramid mover fl26_join_regional / rflags / rdown / rpool / rshape, the late league fl26_join_rlate)
local function world_lines(ctx, key)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  if not f then return {} end
  local out = {}
  for line in f:lines() do
    local name, rest = line:match("^%s*" .. key .. "%s+([%w_]+)%s*(.*)$")
    if name then
      local v = {}
      for x in rest:gmatch("%d+") do v[#v + 1] = tonumber(x) end
      out[#out + 1] = { name, v }
    end
  end
  f:close()
  return out
end

local function read_world(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  if not f then return nil end
  local leagues, regular, groups, seasons, gsupers = {}, {}, {}, {}, {}
  local cup_rollback = false
  for line in f:lines() do
    if line:match("^%s*leagues_probe%s+[12]%s") or line:match("^%s*central_probe%s+[1234]%s")
        or line:match("^%s*caribbean%s+[123]%s") then cup_rollback = true end
    -- `gsuper <reg> league= cup= region= conf=`: a super cup Build gave a league of the game,
    -- which has no league line of its own to carry it as scup=
    local gs, grest = line:match("^%s*gsuper%s+(%d+)(.*)$")
    if gs then
      local G = { id = tonumber(gs) }
      for k, v in grest:gmatch("(%a+)=(%-?%d+)") do G[k] = tonumber(v) end
      gsupers[#gsupers + 1] = G
    end
    -- `season <region> <type>`: the region's season type, 0 August-May, 1 January-December
    local sr, st = line:match("^%s*season%s+(%d+)%s+(%d+)")
    if sr then seasons[tonumber(sr)] = tonumber(st) end
    local tot, reg = line:match("^%s*split%s+(%d+)%s+regular=(%d+)")
    if tot then
      regular[tonumber(tot)] = tonumber(reg)
      local g = {}
      for v in (line:match("groups=([%d,]+)") or ""):gmatch("%d+") do g[#g + 1] = tonumber(v) end
      groups[tonumber(tot)] = g
    end
    local id, rest = line:match("^%s*league%s+(%d+)(.*)$")
    if id and (rest == "" or rest:match("^%s")) then      -- a whole id: "league 12tail" is no league
      local L = { id = tonumber(id) }
      local name = rest:match("%sname=(.-)%s*$")
      if name then L.name = name; rest = rest:gsub("%sname=.*$", "") end
      for k, v in rest:gmatch("(%a+)=(%S*)") do          -- whole numbers, as fl26world.read_world
        if v:match("^%-?%d+$") then L[k] = tonumber(v) end
      end
      leagues[#leagues + 1] = L
    end
  end
  f:close()
  return leagues, regular, groups, seasons, gsupers, cup_rollback
end

-- Shipped regions whose season is the calendar year (season type 1 in the exe's region table
-- read by 0x141576140: Brazil, Argentina, Colombia, China, Chile, Saudi Arabia, Japan). A league
-- of ours there closes at New Year with its region, not in July (GitHub #27). Regions 29 and up
-- are ours and European (fl26augseason).
local CAL_REGIONS = { [16] = true, [18] = true, [19] = true, [21] = true, [23] = true, [24] = true, [28] = true }
-- ... unless the world file's `season` lines say otherwise (a new country that plays February
-- to December: `season 45 1`); fl26join.dll then answers the game the same way.
local SEASONS = {}
local function cal_region(r)
  if r == nil then return false end
  if SEASONS[r] ~= nil then return SEASONS[r] == 1 end
  return CAL_REGIONS[r] == true
end

local CAVE_VA, CAVE_PAGE, CAVE_LEN = 0x14252ebe0, 0x14252e000, 0x208
local PAGE_EXECUTE_READWRITE = 0x40

local dll_log, dll_stats, logbuf, statbuf, idbuf
local ticks = 0

local function drain(reason)
  if not dll_log then return end
  for _ = 1, 32 do                       -- the season build writes more than one buffer's worth
    local n = tonumber(dll_log(logbuf, 4096))
    if n <= 0 then break end
    for line in ffi.string(logbuf, n):gmatch("[^\n]+") do log("fl26joindll: " .. line) end
  end
  if reason then
    dll_stats(statbuf)
    log(string.format("fl26joindll: %s -- register_all %d, ids appended %d, refused %d, entered %d, builds %d, door %d (refused %d, ours %d)",
                      reason, tonumber(statbuf[0]), tonumber(statbuf[1]), tonumber(statbuf[2]),
                      tonumber(statbuf[3]), tonumber(statbuf[4]), tonumber(statbuf[5]),
                      tonumber(statbuf[6]), tonumber(statbuf[7])))
  end
end

function m.make_key(ctx, filename)
  ticks = ticks + 1
  -- Every 32 ticks the DLL's text log is emptied into sider.log; every 512 ticks the
  -- counters come too. The counters are the only way to tell "the hook never fired" from
  -- "the hook fired and had nothing to say", and on 22.09 those two looked identical.
  if ticks % 512 == 0 then drain("tick")
  elseif ticks % 32 == 0 then drain(nil) end
  return nil
end

function m.key_down(ctx, vkey)
  if vkey == 0x79 then drain("F10 report") end      -- F10
end

-- B294 (Pelda 30.10.): ctx.sider_dir is UTF-8, and LoadLibraryA reads a name in the system's
-- code page: with the game in a folder named with a Czech u-ring, no DLL of ours loaded (error 126)
-- and the leagues had no fixtures. LoadLibraryW takes any folder name. The wide calls are declared
-- under this module's own names (as fl26slotnames does), so no other module's declaration can clash.
local function load_dll(path)
  local n = ffi.C.fl26joindll_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
  if n > 0 then
    local w = ffi.new("uint16_t[?]", n)
    ffi.C.fl26joindll_MultiByteToWideChar(65001, 0, path, -1, w, n)
    local h = ffi.C.fl26joindll_LoadLibraryW(w)
    if h ~= nil then return h end
  end
  return ffi.C.LoadLibraryA(path)
end

-- B294: a path the DLL opens itself (fopen) goes in the system's code page, the way it reads it;
-- a name that code page cannot hold stays as it was
local function ansi_path(path)
  local n = ffi.C.fl26joindll_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
  if n <= 0 then return path end
  local w = ffi.new("uint16_t[?]", n)
  ffi.C.fl26joindll_MultiByteToWideChar(65001, 0, path, -1, w, n)
  local k = ffi.C.fl26joindll_WideCharToMultiByte(0, 0, w, -1, nil, 0, nil, nil)
  if k <= 0 then return path end
  local a = ffi.new("char[?]", k)
  ffi.C.fl26joindll_WideCharToMultiByte(0, 0, w, -1, a, k, nil, nil)
  return ffi.string(a)
end

function m.init(ctx)
  if ffi == nil then log("fl26joindll: global ffi is nil -- set luajit.ext.enabled = 1 in sider.ini"); return end
  ffi.cdef([[
    void*    LoadLibraryA(const char*);
    void*    fl26joindll_LoadLibraryW(const uint16_t*) __asm__("LoadLibraryW");
    int      fl26joindll_MultiByteToWideChar(unsigned int, unsigned long, const char*, int, uint16_t*, int) __asm__("MultiByteToWideChar");
    int      fl26joindll_WideCharToMultiByte(unsigned int, unsigned long, const uint16_t*, int, char*, int, const char*, int*) __asm__("WideCharToMultiByte");
    void*    GetProcAddress(void*, const char*);
    void*    GetModuleHandleA(const char*);
    unsigned long GetLastError(void);
    int      VirtualProtect(void*, size_t, uint32_t, uint32_t*);
    typedef int  (*fl26_join_install_t)(uint64_t, uint64_t, const uint16_t*, int, const char*);
    typedef int  (*fl26_join_log_t)(char*, int);
    typedef void (*fl26_join_stats_t)(uint32_t*);
    typedef int  (*fl26_join_teardown_extra_t)(const uint16_t*, int);
    typedef int  (*fl26_join_calendar_t)(const uint16_t*, int);
    typedef int  (*fl26_join_cal_pairs_t)(const uint16_t*, int);
    typedef int  (*fl26_join_builder_extra_t)(const uint16_t*, int);
    typedef int  (*fl26_join_cal_cups_t)(const uint16_t*, int);
    typedef int  (*fl26_join_builder_conf_t)(const uint16_t*, int);
    typedef int  (*fl26_join_july_extra_t)(const uint16_t*, int);
    typedef int  (*fl26_join_season_types_t)(const uint8_t*, int);
    typedef int  (*fl26_join_regions_t)(void);
  ]])

  local old = ffi.new("uint32_t[1]")
  if ffi.C.VirtualProtect(ffi.cast("void*", CAVE_PAGE), 0x1000, PAGE_EXECUTE_READWRITE, old) == 0 then
    log("fl26joindll: VirtualProtect(cave) failed -- aborting"); return
  end
  memory.write(CAVE_VA, string.rep("\0", CAVE_LEN))

  local sep = string.char(92)
  local sider_dir = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "")
  local dllpath = sider_dir .. sep .. "modules" .. sep .. "fl26join.dll"
  local logpath = sider_dir .. sep .. "fl26join.log"
  local h = load_dll(dllpath)
  if h == nil then
    log(string.format("fl26joindll: LoadLibraryA failed (err %d): %s -- is fl26join.dll next to this file in modules?",
                      tonumber(ffi.C.GetLastError()), dllpath)); return
  end
  local pi = ffi.C.GetProcAddress(h, "fl26_join_install")
  local pl = ffi.C.GetProcAddress(h, "fl26_join_log")
  local ps = ffi.C.GetProcAddress(h, "fl26_join_stats")
  if pi == nil or pl == nil or ps == nil then log("fl26joindll: GetProcAddress failed"); return end
  local install = ffi.cast("fl26_join_install_t", pi)
  dll_log   = ffi.cast("fl26_join_log_t", pl)
  dll_stats = ffi.cast("fl26_join_stats_t", ps)
  logbuf, statbuf = ffi.new("char[4096]"), ffi.new("uint32_t[8]")

  local world, regular, groups, seasons, gsupers, cup_rollback = read_world(ctx)
  SEASONS = seasons or {}

  BUILDER_EXTRA = {}
  BUILDER_CONF = {}
  CAL_CUPS = {}
  JULY_EXTRA = {}
  if world then
    local seen = {}
    -- B234: the super cup of an August-May league of ours is not on the July builder's
    -- compiled list either, so it played the first season only
    local jseen = {}
    for _, L in ipairs(world) do
      if (L.exhibition or 0) == 0 and not cal_region(L.region)
          and L.scup and L.scup > 175 and not jseen[L.scup] then
        JULY_EXTRA[#JULY_EXTRA + 1] = { L.scup, RUNTIME_CONF[L.conf] or 15 }
        jseen[L.scup] = true
      end
    end
    for _, G in ipairs(gsupers or {}) do
      if not cal_region(G.region) and G.id > 175 and not jseen[G.id] then
        JULY_EXTRA[#JULY_EXTRA + 1] = { G.id, RUNTIME_CONF[G.conf] or 15 }
        jseen[G.id] = true
      end
    end
    -- B365: an added league in a region the exe holds to the calendar year and the world file
    -- to August (J3 under J2, the Saudi Second Division under the First) is off the July
    -- builder's list as well: it played its first season only. A shipped one (cid up to 175)
    -- is on the exe's own list.
    for _, L in ipairs(world) do
      if (L.exhibition or 0) == 0 and CAL_REGIONS[L.region] and not cal_region(L.region)
          and L.cid and L.cid > 175 and not jseen[L.id] then
        JULY_EXTRA[#JULY_EXTRA + 1] = { L.id, RUNTIME_CONF[L.conf] or 15 }
        jseen[L.id] = true
      end
    end
    for _, L in ipairs(world) do
      -- Added national and super cups are absent from the EXE's compiled calendar-year
      -- include list; shipped cups are already there.
      if (L.exhibition or 0) == 0 and cal_region(L.region)
          and L.cup and L.cup > 175 and not seen[L.cup] then
        BUILDER_EXTRA[#BUILDER_EXTRA + 1] = L.cup
        CAL_CUPS[#CAL_CUPS + 1] = { L.cup, L.id }   -- B333: the league it takes its clubs from
        local rc = RUNTIME_CONF[L.conf]
        if rc ~= nil then BUILDER_CONF[#BUILDER_CONF + 1] = { L.cup, rc } end
        seen[L.cup] = true
      end
      if (L.exhibition or 0) == 0 and cal_region(L.region)
          and L.scup and L.scup > 175 and not seen[L.scup] then
        BUILDER_EXTRA[#BUILDER_EXTRA + 1] = L.scup
        local rc = RUNTIME_CONF[L.conf]
        if rc ~= nil then BUILDER_CONF[#BUILDER_CONF + 1] = { L.scup, rc } end
        seen[L.scup] = true
      end
    end
    -- the super cup of a February-December league of the game (Supercopa de Chile, Rei): the
    -- builder's New Year list holds only the shipped cups, so it joins the season the same way
    -- (without it, it was dated in January and never played, Vicentico 13.10.)
    for _, G in ipairs(gsupers or {}) do
      if cal_region(G.region) and G.id > 175 and not seen[G.id] then
        BUILDER_EXTRA[#BUILDER_EXTRA + 1] = G.id
        local rc = RUNTIME_CONF[G.conf]
        if rc ~= nil then BUILDER_CONF[#BUILDER_CONF + 1] = { G.id, rc } end
        seen[G.id] = true
      end
    end
  end

  if world then
    IDS = {}
    local shown = 0
    for _, L in ipairs(world) do
      -- an exhibition league (exhibition=1) is for Kick Off only: never registered in a season
      if (L.exhibition or 0) == 0 then IDS[#IDS + 1] = L.id else shown = shown + 1 end
      -- A split league's regular phase goes in with it. At creation the season builder admits
      -- the phase along with its total, but register_all enters only the ids it is handed: a
      -- split registered there (a league outside the creation list) entered its total and
      -- never its regular phase, and played nothing. The groups stay out: fl26swiss fills them
      -- when the regular phase ends.
      if (L.exhibition or 0) == 0 and regular[L.id] then IDS[#IDS + 1] = regular[L.id] end
      -- ... but they are closed in July with the rest: left open, the Clausura kept its played
      -- matches and its season into the second season, and that finished season is the one the
      -- Apertura asks for in September (fl26join reg_post).
      -- fase 6 (the Liga FUTVE's phase 4): not a January-December league's -- its phases are closed
      -- at New Year with it (CAL below), so the Apertura's results stay on the calendar all year
      if (L.exhibition or 0) == 0 and groups[L.id] and not cal_region(L.region) then
        for _, g in ipairs(groups[L.id]) do TD_EXTRA[#TD_EXTRA + 1] = g end
      end
    end
    -- the count is the world file's leagues, as Checks compares it; the split phases that go
    -- in with them are named apart (Iceland, two Apertura/Clausura leagues, GitHub #45: "4
    -- leagues <- the file has 2" when nothing was wrong with the count)
    local phases = 0
    for _, L in ipairs(world) do
      if (L.exhibition or 0) == 0 and regular[L.id] then phases = phases + 1 end
    end
    log(string.format("fl26joindll: world file -- %d leagues%s%s", #IDS - phases + shown,
                      phases > 0 and string.format(" (+%d split phase(s) registered with them)", phases) or "",
                      shown > 0 and string.format(", %d exhibition only (not registered)", shown) or ""))
    if #IDS == 0 then
      if cup_rollback then
        local entry = ffi.C.GetProcAddress(h, "fl26_join_install_rollback")
        if entry == nil then error("fl26joindll: cup rollback requires the matching DLL") end
        local base = ffi.cast("uint64_t", ffi.C.GetModuleHandleA(nil))
        local status = tonumber(ffi.cast("int (*)(uint64_t)", entry)(base))
        if status ~= 0 then error("fl26joindll: cup rollback hook failed (" .. status .. ")") end
        log("fl26joindll: installed cup rollback with zero added leagues")
      end
      return
    end
  end
  idbuf = ffi.new("uint16_t[?]", #IDS)
  for i, v in ipairs(IDS) do idbuf[i - 1] = v end

  local base = ffi.cast("uint64_t", ffi.C.GetModuleHandleA(nil))
  local status = tonumber(install(base, CAVE_VA, idbuf, #IDS, ansi_path(logpath)))
  if status == 0 then
    log(string.format("fl26joindll: installed -- %d added leagues will be registered on the first registration day of the season; the DLL's own log is %s (F10 = counters)", #IDS, logpath))

    if #BUILDER_EXTRA > 0 then
      local pb = ffi.C.GetProcAddress(h, "fl26_join_builder_extra")
      if pb == nil then
        log("fl26joindll: this fl26join.dll has no fl26_join_builder_extra -- calendar-year cups are not added to the season builder")
      else
        local bbuf = ffi.new("uint16_t[?]", #BUILDER_EXTRA)
        for i, v in ipairs(BUILDER_EXTRA) do bbuf[i - 1] = v end
        local k = tonumber(ffi.cast("fl26_join_builder_extra_t", pb)(bbuf, #BUILDER_EXTRA))
        log(string.format("fl26joindll: %d calendar-year cup(s) added to the season builder", k))
      end
    end
    -- B333: nothing else gives those cups clubs (no season pass in a region of ours)
    if #CAL_CUPS > 0 then
      local pcc = ffi.C.GetProcAddress(h, "fl26_join_cal_cups")
      if pcc == nil then
        log("fl26joindll: this fl26join.dll has no fl26_join_cal_cups -- calendar-year cups of ours get no clubs (B333)")
      else
        local cb = ffi.new("uint16_t[?]", 2 * #CAL_CUPS)
        for i, e in ipairs(CAL_CUPS) do cb[2 * i - 2] = e[1]; cb[2 * i - 1] = e[2] end
        local k = tonumber(ffi.cast("fl26_join_cal_cups_t", pcc)(cb, #CAL_CUPS))
        log(string.format("fl26joindll: %d calendar-year cup(s) get their league's clubs when they join a season", k))
      end
    end
    if #BUILDER_CONF > 0 then
      local pc = ffi.C.GetProcAddress(h, "fl26_join_builder_conf")
      if pc == nil then
        log("fl26joindll: this fl26join.dll has no fl26_join_builder_conf -- added calendar-year cups keep their copied confederation")
      else
        local cbuf = ffi.new("uint16_t[?]", 2 * #BUILDER_CONF)
        for i, v in ipairs(BUILDER_CONF) do
          cbuf[2 * i - 2], cbuf[2 * i - 1] = v[1], v[2]
        end
        local k = tonumber(ffi.cast("fl26_join_builder_conf_t", pc)(cbuf, #BUILDER_CONF))
        log(string.format("fl26joindll: runtime confederation set for %d calendar-year cup(s)", k))
      end
    end

    if #JULY_EXTRA > 0 then
      local pj = ffi.C.GetProcAddress(h, "fl26_join_july_extra")
      if pj == nil then
        log("fl26joindll: this fl26join.dll has no fl26_join_july_extra -- the super cups of added August-May leagues play the first season only")
      else
        local jbuf = ffi.new("uint16_t[?]", 2 * #JULY_EXTRA)
        for i, v in ipairs(JULY_EXTRA) do
          jbuf[2 * i - 2], jbuf[2 * i - 1] = v[1], v[2]
        end
        local k = tonumber(ffi.cast("fl26_join_july_extra_t", pj)(jbuf, #JULY_EXTRA))
        log(string.format("fl26joindll: %d super cup(s) of added August-May leagues on the July season builder", k))
      end
    end

    if #TD_EXTRA > 0 then
      local pt = ffi.C.GetProcAddress(h, "fl26_join_teardown_extra")
      if pt == nil then log("fl26joindll: this fl26join.dll has no fl26_join_teardown_extra -- split groups will not be closed")
      else
        local tdbuf = ffi.new("uint16_t[?]", #TD_EXTRA)
        for i, v in ipairs(TD_EXTRA) do tdbuf[i - 1] = v end
        local kept = tonumber(ffi.cast("fl26_join_teardown_extra_t", pt)(tdbuf, #TD_EXTRA))
        log(string.format("fl26joindll: %d split group ids go on the July teardown only", kept))
      end
    end
    local CAL = {}
    for _, L in ipairs(world or {}) do
      if cal_region(L.region) and (L.exhibition or 0) == 0 then
        CAL[#CAL + 1] = L.id
        -- fase 6 (the Liga FUTVE's phase 4): a January-December split's phases go with their
        -- league -- kept out of the July teardown, closed at New Year, let in again with it on day 41
        if regular[L.id] then CAL[#CAL + 1] = regular[L.id] end
        for _, g in ipairs(groups[L.id] or {}) do CAL[#CAL + 1] = g end
      end
    end
    local SP = {}
    for r, t in pairs(SEASONS) do if r >= 0 and r < 256 and t >= 0 and t <= 3 then SP[#SP + 1] = { r, t } end end
    if #SP > 0 then
      local pst = ffi.C.GetProcAddress(h, "fl26_join_season_types")
      if pst == nil then log("fl26joindll: this fl26join.dll has no fl26_join_season_types -- the world's season lines are ignored")
      else
        local sbuf = ffi.new("uint8_t[?]", 2 * #SP)
        for i, e in ipairs(SP) do sbuf[2 * i - 2] = e[1]; sbuf[2 * i - 1] = e[2] end
        local k = tonumber(ffi.cast("fl26_join_season_types_t", pst)(sbuf, #SP))
        if k < 0 then log(string.format("fl26joindll: season types NOT set (status %d) -- see fl26join.log", k))
        else log(string.format("fl26joindll: %d region(s) given their season type by the world file", k)) end
      end
    end
      do   -- lab 17/11/2026: a regional pyramid moved as a whole at New Year (Brazil's Serie B/C/D)
        local sep = string.char(92)
        local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
        local f = io.open(path, "r")
        local G, H, Mp, T, R = {}, {}, {}, {}, {}
        if f then
          for line in f:lines() do
            local reg, rest = line:match("^%s*rgroup%s+(%d+)%s+(.*)$")
            if reg then
              local function num(k) return tonumber((" " .. rest):match("%s" .. k .. "=(%d+)") or "0") end
              G[#G + 1] = { tonumber(reg), num("tier"), num("size"), num("up"), num("down"), num("slot") }
            end
            local x = line:match("^%s*rhome%s+([%d:,]+)")
            if x then for a, b in x:gmatch("(%d+):(%d+)") do H[#H + 1] = { tonumber(a), tonumber(b) } end end
            x = line:match("^%s*rmap%s+([%d:,]+)")
            if x then for a, b, c in x:gmatch("(%d+):(%d+):(%d+)") do Mp[#Mp + 1] = { tonumber(a), tonumber(b), tonumber(c) } end end
            x = line:match("^%s*rtie%s+([%d:,]+)")
            if x then for a, b, c, d in x:gmatch("(%d+):(%d+):(%d+):(%d+)") do T[#T + 1] = { tonumber(a), tonumber(b), tonumber(c), tonumber(d) } end end
            x = line:match("^%s*reserve%s+([%d:,]+)")
            if x then for a, b in x:gmatch("(%d+):(%d+)") do R[#R + 1] = { tonumber(a), tonumber(b) } end end
          end
          f:close()
        end
        if #G > 0 then
          local pr = ffi.C.GetProcAddress(h, "fl26_join_regional")
          if pr == nil then log("fl26joindll: this fl26join.dll has no fl26_join_regional -- the regional pyramid keeps its clubs at New Year")
          else
            local v = { #G }
            for _, e in ipairs(G) do for _, y in ipairs(e) do v[#v + 1] = y end end
            v[#v + 1] = #H; for _, e in ipairs(H) do v[#v + 1] = e[1]; v[#v + 1] = e[2] end
            v[#v + 1] = #Mp; for _, e in ipairs(Mp) do v[#v + 1] = e[1]; v[#v + 1] = e[2]; v[#v + 1] = e[3] end
            v[#v + 1] = #T; for _, e in ipairs(T) do for _, y in ipairs(e) do v[#v + 1] = y end end
            v[#v + 1] = #R; for _, e in ipairs(R) do v[#v + 1] = e[1]; v[#v + 1] = e[2] end
            local buf = ffi.new("uint32_t[?]", #v)
            for i, y in ipairs(v) do buf[i - 1] = y end
            local k = tonumber(ffi.cast("int(*)(const uint32_t*, int)", pr)(buf, #v))
            log(string.format("fl26joindll: regional pyramid -- %d league(s), %d home(s), %d map(s), %d tie rule(s), %d reserve(s)", k, #H, #Mp, #T, #R))
          end
        end
      end
    for _, x in ipairs(world_lines(ctx, "jline")) do   -- lab 21/11/2026
      local fn = ffi.C.GetProcAddress(h, x[1])
      if fn == nil then log("fl26joindll: jline -- this DLL has no " .. x[1] .. "; the line is not used")
      else
        local b = ffi.new("uint32_t[?]", math.max(#x[2], 1))
        for i, y in ipairs(x[2]) do b[i - 1] = y end
        local k = tonumber(ffi.cast("int(*)(const uint32_t*, int)", fn)(b, #x[2]))
        log(string.format("fl26joindll: jline %s (%d values) -> %d", x[1], #x[2], k))
      end
    end
    if #CAL > 0 then
      local pc = ffi.C.GetProcAddress(h, "fl26_join_calendar")
      if pc == nil then log("fl26joindll: this fl26join.dll has no fl26_join_calendar -- January-December leagues close in July")
      else
        local cbuf = ffi.new("uint16_t[?]", #CAL)
        for i, v in ipairs(CAL) do cbuf[i - 1] = v end
        local n = tonumber(ffi.cast("fl26_join_calendar_t", pc)(cbuf, #CAL))
        log(string.format("fl26joindll: %d January-December league(s) close at New Year with their region", n))
      end
      -- B315: the pairs of them the DLL exchanges at New Year itself (in a region with no league
      -- of the game's no season-end pass has them), upper pairs first; a split total is left out
      local incal, byid = {}, {}
      for _, v in ipairs(CAL) do incal[v] = true end
      for _, L in ipairs(world or {}) do byid[L.id] = L end
      local function depth(L)
        local d, seen = 0, {}
        while L and L.above and byid[L.above] and not seen[L.id] do seen[L.id] = true; L = byid[L.above]; d = d + 1 end
        return d
      end
      local PAIRS = {}
      for _, L in ipairs(world or {}) do
        local U = L.above and byid[L.above]
        -- (groups of one division, GitHub #98: below, as one pair each)
        if U and not L.group and incal[L.id] and incal[U.id] and U.region == L.region and not (regular or {})[L.id] and not (regular or {})[U.id] then
          local n = math.min(U.demote or 0, L.promote or 0)
          if n > 0 then PAIRS[#PAIRS + 1] = { U.id, L.id, n, depth(U) } end
        end
      end
      -- huliaanos 26.11.2026: a group set under a league, January-December, in a region with no
      -- league of the game's (Ykkonen above Kakkonen A/B/C): no season-end pass has it either, and
      -- nobody moved. Each group is a pair with the league above; its relegated are the upper's
      -- last ones the groups before it did not take (the third's high byte, skip).
      local taken = {}
      for _, L in ipairs(world or {}) do
        local U = L.above and byid[L.above]
        if U and L.group and incal[L.id] and incal[U.id] and U.region == L.region and not (regular or {})[L.id] and not (regular or {})[U.id] then
          local k = taken[U.id] or 0
          local n = math.min(L.promote or 0, (U.demote or 0) - k)
          if n > 0 and k < 256 then
            PAIRS[#PAIRS + 1] = { U.id, L.id, n + 256 * k, depth(U) }
            taken[U.id] = k + n
          end
        end
      end
      table.sort(PAIRS, function(a, b) return a[4] < b[4] end)
      if #PAIRS > 0 then
        local pp = ffi.C.GetProcAddress(h, "fl26_join_cal_pairs")
        if pp == nil then log("fl26joindll: this fl26join.dll has no fl26_join_cal_pairs -- January-December leagues of a country of ours keep their clubs at New Year")
        else
          local pbuf = ffi.new("uint16_t[?]", 3 * #PAIRS)
          local txt = {}
          for i, e in ipairs(PAIRS) do
            pbuf[3 * i - 3] = e[1]; pbuf[3 * i - 2] = e[2]; pbuf[3 * i - 1] = e[3]
            txt[#txt + 1] = e[3] >= 256 and string.format("%d<->%d %d (after %d)", e[1], e[2], e[3] % 256, math.floor(e[3] / 256))
              or string.format("%d<->%d %d", e[1], e[2], e[3])
          end
          local n = tonumber(ffi.cast("fl26_join_cal_pairs_t", pp)(pbuf, #PAIRS))
          log(string.format("fl26joindll: %d January-December pair(s) exchanged at New Year: %s", n, table.concat(txt, ", ")))
        end
      end
    end
    -- fl26reg128: a career saved before it gets its regions back from the 6-bit field on load
    local prg = ffi.C.GetProcAddress(h, "fl26_join_regions")
    if prg == nil then log("fl26joindll: this fl26join.dll has no fl26_join_regions -- careers saved before fl26reg128 keep wrong regions")
    else
      local st = tonumber(ffi.cast("fl26_join_regions_t", prg)())
      if st ~= 0 then log(string.format("fl26joindll: old-career region repair NOT hooked (status %d) -- see fl26join.log", st)) end
    end
    ctx.register("livecpk_make_key", m.make_key)
    ctx.register("key_down", m.key_down)
    drain(nil)
  else
    local msg = ({ [2] = "register_all signature mismatch", [3] = "VirtualAlloc failed", [4] = "VirtualProtect failed",
                   [12] = "enter_season signature mismatch", [13] = "VirtualAlloc failed", [14] = "VirtualProtect failed",
                   [22] = "builder signature mismatch", [23] = "VirtualAlloc failed", [24] = "VirtualProtect failed",
                   [32] = "door signature mismatch", [33] = "VirtualAlloc failed", [34] = "VirtualProtect failed",
                   [9] = "bad id list" })[status] or "unknown"
    log("fl26joindll: install FAILED (status " .. status .. ") -- " .. msg .. ". The game is unmodified.")
  end
end

return m
