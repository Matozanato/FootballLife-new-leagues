--[[
fl26swiss -- loader for fl26swiss.dll: gives a 36-club league phase the modern UEFA draw
(Champions League and Europa League since 2024), which the engine cannot express in data.

Why (docs/league-phase-swiss-decode.md): a league regulation always plays a complete round
robin. The schedule context is built by 0x1413f29e0, which fixes the number of matchdays at
rounds * (clubs - 1), and the pairings come from the circle method written out inline in
0x1413f3e00. Thirty-six clubs therefore means 35 matchdays and 630 matches. No field anywhere
says "each club plays eight opponents". The DLL replaces 0x1413f3e00 for the regulations listed
below and writes the draw itself; every other competition keeps the original code.

The draw is generated and checked by tools/mkswiss.py: 144 matches, every club with 8 different
opponents, exactly two from each pot of nine, exactly four home and four away. Each of the eight
rounds is a perfect matching of all 36 clubs, split over two matchdays of nine, because a
fixture record holds 16 match slots and the emitter drops the rest without a word. So the
competition runs over 16 matchdays and needs 16 dates.

What this module does NOT do, and what still has to be set up separately:
  * the regulations themselves -- one league row of 36 clubs with a single round (rounds = 1),
    plus a play-off of 16 and a knockout of 16 under the same competition, the way the shipped
    Champions League already carries reg 2 and reg 4;
  * the 36 entries in CompetitionEntry.bin, in seeding order, pot 1 first: the draw treats
    positions 0-8 as pot 1, 9-17 as pot 2, 18-26 as pot 3 and 27-35 as pot 4;
  * fixture dates. They are chosen by regulation id from a table in the exe (0x1415802e8) and
    our free ids land in the case that returns no dates at all. That is a patch of its own.

Configure REGS below with the regulation ids of the league-phase rows. Anything not listed is
untouched. It is safe to list an id that does not exist yet.

The world file. When SiderAddons\modules\fl26world.txt exists (written by FL26 Mod Studio's
League Builder), the module hands the DLL three things from it: the world's league list
(whose calendars then follow each league's own size), its split seasons (`split` lines:
regular phase and group phases) and its UEFA places (`uefa` lines, the access list; a world
file without any leaves the DLL's compiled list in place). A DLL too old to take one of these
keeps its built-in one and the log says so. Without the file it behaves as before.

Log: the DLL keeps a small text log; this loader drains it into sider.log every 32 file opens
and on F8. Requires sider.ini: luajit.ext.enabled = 1 (global ffi). Sider's sandbox has no
pcall and no require.
--]]

local m = {}

-- regulation ids of the 36-club league phases, in date order: the first plays on the module's
-- sixteen days, each next one two days later. 1027 = the Champions League's one group of 36,
-- 1029 = the Europa League's, both reshaped in place by tools/mkreshape.py (world _FL26G39UCL36):
-- the draw only fills groups, so the league phase is a single group, and the DLL also takes the
-- group builder 0x1413f3c30 aside for it. 1210 = the Conference League's group of 36
-- (competition 174, regulation 186, cloned from the reshaped Europa League by tools/mkphases.py,
-- world _FL26G39UECL); in a world without it the DLL says so and leaves it out.
local REGS = { 1027, 1029, 1210 }

-- Conference League entrants the first time round, after the Europa League's cut-offs and the
-- regulation's own entries: clubs from the European first divisions that are in neither the
-- Champions League nor the Europa League entries of the world (tools/mkuecl.py prints them).
local UECL = { 4071, 4145, 320, 4124, 403, 242, 5845, 174, 5196, 270, 5202, 2067, 1219, 4180,
               361, 4219, 227, 180, 246, 2380, 5191, 9016, 1948, 1989, 1832, 2621, 377, 259,
               4220, 129, 1329, 344, 5954, 2009, 5295, 2020 }

-- The UEFA access list comes from the world file's uefa lines; without one,
-- fl26swiss.dll's compiled list is used (it knows only the shipped leagues, whose ids are the
-- same in every world, and tops the rest up from the big five). One entry per place:
-- { regulation, position, competition, alt }. competition: 0 = Champions League, 1 = Europa
-- League, 2 = Conference League, 3 = Libertadores, 4 = Libertadores qualifying, 5 = AFC
-- Champions League (an older DLL skips 3-5). Position 0 means the winner of that regulation (a
-- domestic cup); when the winner already has a place, or there is none, the place goes to the
-- next free position of league alt (0 = the place is lost). Places are handed out in list
-- order, so list the Champions League first. Example: { 17, 1, 0, 0 } = Premier League
-- champion to the Champions League; { 23, 0, 1, 17 } = cup 23's winner to the Europa League,
-- else the next Premier League club. A table set here is used when there is no world file.
local ACCESS = nil

local dll_log, dll_stats, dll_ko_tick, logbuf, statbuf, regbuf
local ticks, cq_frames = 0, 0
local cq_drain = false
local cq_participants, cq_buf
local cq_page = 0

local function drain(reason)
  if not dll_log then return end
  for _ = 1, 256 do                      -- the club-list watch (or a Fast Forward) can write many buffers
    local n = tonumber(dll_log(logbuf, 4096))
    if n <= 0 then break end
    for line in ffi.string(logbuf, n):gmatch("[^\n]+") do log(line) end
  end
  if reason then
    dll_stats(statbuf)
    log(string.format("fl26swiss: %s -- calls %d, league phases written %d, left to the game %d, "
                      .. "pairs off the grid %d, calendars written %d",
                      reason, tonumber(statbuf[0]), tonumber(statbuf[1]), tonumber(statbuf[2]),
                      tonumber(statbuf[3]), tonumber(statbuf[4])))
  end
end

function m.make_key(ctx, filename)
  ticks = ticks + 1
  if dll_ko_tick and ticks % 64 == 0 then dll_ko_tick() end
  if ticks % 32 == 0 then drain(nil) end
  return nil
end

function m.display_frame(ctx)
  cq_frames = cq_frames + 1
  if cq_frames % 120 == 0 then drain(nil) end
end

local u15 = {page=0, names={}, groups={}, labels={}, view=nil}
local cup_info = {page=0, view=nil, pages=nil, buf=nil, text=""}
local function init_u15(ctx,h)
  local proc = ffi.C.GetProcAddress(h,"fl26_swiss_u15_view")
  if proc == nil then return end
  local root = ctx.sider_dir:gsub("[/\\]+$", "") .. "\\modules\\"
  local f = io.open(root.."fl27u15.txt","r")
  if not f then return end
  local teams = {}
  for line in f:lines() do
    local id,name = line:match("^(%d+) (.+)")
    if id then
      teams[#teams+1] = tonumber(id)
      u15.names[tonumber(id)] = name
    end
  end
  f:close()
  if #teams ~= 189 then return end
  local order = "A B C D E F G H J K L M N O P Q R S T U W X Y Z AB AC AD AE AF AA I V"
  local pos = 1
  for name in order:gmatch("%S+") do
    local n = (name=="AA" or name=="I" or name=="V") and 5 or 6
    local group = {}
    for i=1,n do group[i]=teams[pos]; pos=pos+1 end
    u15.groups[name]=group
  end
  for i=1,32 do u15.labels[i]=i<=26 and string.char(64+i) or "A"..string.char(38+i) end
  u15.view=ffi.cast("int (*)(int,int*,int)",proc)
  u15.buf=ffi.new("int[33]")
  log("Mundial Sub-15: 189 equipos, 32 grupos, 6 caminos | U")
end

local function festival_page()
  local p=u15.page
  local buf=u15.buf
  local n=tonumber(u15.view(p-1,buf,33))
  local lines={}
  if p<=32 then
    local label=u15.labels[p]
    local seeds=u15.groups[label]
    lines[1]="MUNDIAL SUB-15   |   Grupo "..label.."   •   "..p.."/32   |   "..(n>0 and "Clasificación" or "Sorteo")
    for i=1,#seeds do
      local j=4*(i-1)
      local id=n>0 and tonumber(buf[j]) or seeds[i]
      local result=n>0 and string.format("    PJ %d    DG %+d    %d pts",tonumber(buf[j+1]),tonumber(buf[j+3]),tonumber(buf[j+2])) or ""
      lines[#lines+1]=i..". "..(u15.names[id] or tostring(id))..result.."    → "..string.char(64+i)
    end
    if #seeds==5 then lines[#lines+1]="Un descanso por selección" end
  else
    local tier=p-32
    local letter=string.char(64+tier)
    lines[1]="MUNDIAL SUB-15   |   Categoría "..letter.."   •   "..tier.."/6"
    local step=n>0 and tonumber(buf[32]) or 0
    local count=tier==6 and 29 or 32
    if n==0 then
      lines[2]="Se clasifican los equipos que terminen en la posición "..tier.." de cada grupo."
      if tier==6 then lines[3]="Pase directo: sextos de T, G y F." end
    else
      local width=32
      for i=1,step do width=width/2 end
      local first=u15.slice*8
      for j=first,first+7 do
        local id=tonumber(buf[j])
        local start=j-j%width
        local endpos=start+width
        if endpos>count then endpos=count end
        if id~=0 then
          local range=step==5 and tostring(j+1) or (start+1) .. "–" .. endpos
          lines[#lines+1]=range.."   "..(u15.names[id] or tostring(id))..(step<5 and tonumber(buf[j%2==0 and j+1 or j-1])==0 and "   • Pase directo" or "")
        end
      end
    end
  end
  lines[#lines+1]="←/→ Grupo   ↑/↓ Bloque   Inicio/Fin A/AF   C Categorías   U Volver"
  return table.concat(lines,"\n")
end
local co_view, co_page, co_text = nil, 0, ""
local function show_betplay(page)
  co_page = page
  if page == 0 then return end
  local title = page <= 2 and "Liga II" or page <= 4 and "Torneo I" or page <= 6 and "Torneo II" or "Copa Colombia"
  local group = string.char(65 + (page <= 6 and (page-1)%2 or page-7))
  local buf = ffi.new("char[2048]")
  local n = tonumber(co_view(page-1,buf,2048))
  co_text = title .. " | Grupo " .. group .. "\n" .. (n > 0 and ffi.string(buf,n) or "Sin partidos registrados.\n")
    .. "Izq/Der: grupo | B: volver"
end

local function show_cup(page)
  cup_info.page=page
  if page==0 then return end
  local n=tonumber(cup_info.view(page-1,cup_info.buf,2048))
  cup_info.text = "Fases de la competicion\n" .. (n>0 and ffi.string(cup_info.buf,n) or "Sin fases registradas.\n")
    .. "Izq/Der: fase | F/B: volver"
end

function m.overlay_on(ctx)
  if u15.page>0 then return festival_page() end
  if cup_info.page>0 then return cup_info.text end
  if co_page > 0 then return co_text end
  local title = "CONCACAF Champions Cup | B: BetPlay | U: Mundial Sub-15"
  if not cq_participants then return title .. "\nF8: qualification diagnostics" end
  local n = tonumber(cq_participants(cq_page, cq_buf, 2048))
  if n <= 0 then return title .. "\nNo confirmed field for this edition.\nF8: qualification diagnostics" end
  local headings = { "5 direct Round-of-16 entrants", "Round One entrants 1-11", "Round One entrants 12-22" }
  return title .. " | " .. headings[cq_page + 1] .. "\n" ..
    ffi.string(cq_buf, n) .. "Left/Right: change list | F8: qualification diagnostics"
end

function m.key_down(ctx, vkey)
  if u15.view and vkey==0x55 then
    u15.page=u15.page==0 and 1 or 0
    u15.slice=0
    return
  end
  if u15.page>0 then
    local p=u15.page
    if vkey==0x43 then u15.page=p>32 and 1 or 33; u15.slice=0
    elseif vkey==0x24 then u15.page=1
    elseif vkey==0x23 then u15.page=32
    elseif vkey==0x25 or vkey==0x27 then
      local d=vkey==0x25 and -1 or 1
      u15.page=p<=32 and 1+(p-1+d)%32 or 33+(p-33+d)%6
    elseif vkey==0x26 or vkey==0x28 then
      local d=vkey==0x26 and -1 or 1
      if p<=32 then u15.page=1+(p-1+8*d)%32 else u15.slice=(u15.slice+d)%4 end
    end
    return
  end
  if cup_info.view and vkey==0x46 and u15.view then
    local pages=tonumber(cup_info.pages())
    if pages>0 then show_cup(cup_info.page==0 and 1 or 0) end
    return
  end
  if cup_info.page>0 then
    local pages=tonumber(cup_info.pages())
    if vkey==0x42 or vkey==0x46 then show_cup(0); return end
    if vkey==0x25 or vkey==0x27 then
      local d=vkey==0x25 and -1 or 1
      local p=cup_info.page
      if pages>0 then show_cup(1+(p-1+d+pages-1)%pages) end
    end
    return
  end
  if co_view and vkey==0x42 then show_betplay(co_page==0 and 1 or 0); return end
  if co_page>0 and (vkey==0x25 or vkey==0x27) then
    show_betplay(1+(co_page-1+(vkey==0x25 and 9 or 1))%10)
    return
  end
  if cq_participants and (vkey == 0x25 or vkey == 0x27) then
    cq_page = (cq_page + (vkey == 0x25 and 2 or 1)) % 3
    return
  end
  if vkey ~= 0x77 then return end
  -- Retry through the existing loader tick, then drain its result.
  if cq_drain and dll_ko_tick then dll_ko_tick() end
  drain("F8 report")
end

-- First-season list (optional): modules\fl26swiss-first.txt. While no final table has been kept
-- (the first season of a career, or after a restart between the end of a season and the August
-- draw), the three competitions take these clubs first, in this order; the access list fills
-- whatever is left. A line naming a competition starts its section; after that, every number in
-- brackets is a team id, and the rest of the line is ignored:
--   Champions League
--   Paris Saint-Germain (114)    Manchester City (173)
--   Europa League
--   AS Roma (125)
--   Conference League
--   ...
-- A number in brackets followed by a colon is a count in a heading ("IN DATABASE (34):") and is
-- skipped. Ids the game does not have are left out, and sider.log names them.
-- The world file: modules\fl26world.txt, written by FL26 Mod Studio's League Builder.
-- One table per league -- id, then whatever the line gives: cid, region, country, slot, tier,
-- above, promote, demote, clubs, legs (numbers), name (text) -- in file order. nil when there
-- is no file: the module then keeps the DLL's own lists, as it always has. Second result: the
-- split seasons, { total, regular, g1, g2, g3 } from `split <total> regular=<id> groups=<id>,<id>`.
-- Third: the UEFA access list, { regulation, position, competition, alt } from
-- `uefa <regulation> <position> <competition> <alt>`, in file order (see ACCESS). Fourth: the
-- continental cups the DLL runs itself (tools/mkccup.py, the League Builder's CAF, AFC Champions
-- League Two and Copa Sudamericana), { reg, ko, groups, {{reg, position}...} } from
-- `ccup <groups master> ko=<id> groups=<n> entry=<reg>:<position>,... name=<text>`, and the
-- options a league cup or a pre-season cup adds: fill=<day> national=1 days=<d>,<d>,...
-- clubs=<team id>,... (c.opts, fl26_swiss_ccup_opts). Sixth: the qualifying rounds in front of
-- the August play-offs, { competition, round, regulation } from `qround <competition> <round>
-- <regulation>` (10 / 11 / 12, round 3 or 2, FL 2027 also 1 in July, and 0 for Prijedlog C's Europa /
-- Conference League play-off of 32; fl26_swiss_qrounds). Seventh: the league cups'
-- pre-rounds, { reg, cup knockout, fill day, {day, day}, {{reg, position}...} } from
-- `lpre <reg> cup=<ko> fill=<day> days=<d>,<d> entry=<reg>:<position>,...` (fl26_swiss_lpre).
-- A single-match league cup (0.2.0) adds like=<shipped cup> (its knockout is a copy of that
-- domestic cup, dated by it: fl26_swiss_ccup_like, called before fl26_swiss_ccup) and
-- draw=byes|random|seeded|off (its cup draw, fl26_swiss_cupdraw; byes when not given).
-- A league play-off (0.2.5, the Liga FUTVE) is a group cup that fills its groups the day after a
-- phase ends and dates them itself: gdays=<d>,<d>,... gives the group matchdays (the groups are
-- then dealt in the order of entry=, not drawn), adv=1 sends only the winner of each group to the
-- knockout, and kolike=<shipped regulation> is the shipped cup whose calendar dates the knockout
-- (the Belgium Super Cup for a one-match final), and src=<ko1>,<ko2> makes a knockout the final of
-- two cups, its field their two champions (or none when it is the same club: the title is theirs).
-- They go to fl26_swiss_ccup_gdays / _adv / _kolike / _src,
-- called after fl26_swiss_ccup.
local confed = {}               -- read_world: the confed line, { flag, code } pairs
local cwc32 = nil               -- read_world: the cwc32 line, { ko, every, first, ic, iccid } (fl26_swiss_cwc)
local seasonsum = {}            -- read_world: the seasonsum lines, { total, half, half } (fl26_swiss_seasonsum)
local classics = {}             -- read_world: the classic lines, { reg, team, team, ... } (fl26_swiss_classic)
local gsplits = {}              -- read_world: the gsplit lines, { total, regular, top group, bottom group } (fl26_swiss_gsplits)
local CUPDRAW = { all = 1 }     -- read_world: the cupdraw lines, a mode per cup and one for all (0 off, 1 seeded, 2 random, 3 byes)
local DRAWMODE = { off = 0, seeded = 1, random = 2, byes = 3 }
-- the continental cups' default names (tools/fl26world.py CCUPS): a ccup line without comp=
local CCUP_COMP = { ["CAF Champions League"] = 6, ["CAF Confederation Cup"] = 7,
                    ["AFC Champions League Two"] = 8, ["Copa Sudamericana"] = 9,
                    ["CONCACAF Champions Cup"] = 13, ["OFC Champions League"] = 14,
                    ["AFC Challenge League"] = 15 }
local function read_world(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  if not f then return nil end
  local leagues, splits, uefa, ccups, dlike, qrounds, lpres = {}, {}, {}, {}, {}, {}, {}
  local cq, caribbean, central_probe, leagues_probe
  confed = {}
  cwc32 = nil
  seasonsum = {}
  classics = {}
  gsplits = {}
  CUPDRAW = { all = 1 }
  for line in f:lines() do
    if line:match("^%s*leagues_probe%s") then
      local version, data = line:match("^%s*leagues_probe%s+([12])%s+data=([%d,]+)%s*$")
      if not data or leagues_probe then error("Leagues Cup prototype: invalid contract") end
      leagues_probe = {tonumber(version)}
      for value in data:gmatch("%d+") do
        local n = tonumber(value)
        if n >= 262143 then error("Leagues Cup prototype: contract field out of range") end
        leagues_probe[#leagues_probe + 1] = n
      end
    end
    if line:match("^%s*central_probe%s") then
      local version, data = line:match("^%s*central_probe%s+([1234])%s+data=([%d,]+)%s*$")
      if not data or central_probe then error("Central American Cup prototype: invalid contract") end
      central_probe = {tonumber(version)}
      for value in data:gmatch("%d+") do
        local n = tonumber(value)
        if n >= 262143 then error("Central American Cup prototype: contract field out of range") end
        central_probe[#central_probe + 1] = n
      end
    end
    if line:match("^%s*caribbean%s") then
      local version, data = line:match("^%s*caribbean%s+([123])%s+data=([%d,]+)%s*$")
      if not data or caribbean then error("Caribbean Cup: invalid or duplicate contract") end
      caribbean = {}
      for v in data:gmatch("%d+") do
        local n = tonumber(v)
        if n > 65535 then error("Caribbean Cup: contract field out of range") end
        caribbean[#caribbean + 1] = n
      end
      if caribbean[1] ~= tonumber(version) then error("Caribbean Cup: contract versions disagree") end
    end
    local cv, cd = line:match("^%s*concacaf%s+(%d+)%s+data=([%d,]+)%s*$")
    if line:match("^%s*concacaf%s") then
      if not cv or (tonumber(cv) ~= 1 and tonumber(cv) ~= 2 and tonumber(cv) ~= 3) or cq then error("CONCACAF: invalid/duplicate runtime contract; rebuild the world") end
      cq = {}
      for value in cd:gmatch("%d+") do
        local n = tonumber(value)
        if n > 65535 then error("CONCACAF: runtime contract word exceeds uint16") end
        cq[#cq + 1] = n
      end
      if #cq < 7 or cq[1] ~= tonumber(cv) then error("CONCACAF: unsupported runtime contract") end
    end
    local lr, lrest = line:match("^%s*lpre%s+(%d+)(.*)$")
    if lr then
      local L = { tonumber(lr), tonumber(lrest:match("cup=(%d+)") or 0), tonumber(lrest:match("fill=(%d+)") or 0), {}, {} }
      L.alt = {}
      for d in (lrest:match("days=([%d,]+)") or ""):gmatch("%d+") do L[4][#L[4] + 1] = tonumber(d) end
      for er, ep in (lrest:match("entry=([%d:,]+)") or ""):gmatch("(%d+):(%d+)") do
        L[5][#L[5] + 1] = { tonumber(er), tonumber(ep) }
      end
      -- Optional same-source fallback for a cup-winner pre-stage entry:
      -- alt=<1-based entry index>:<league/association source>:<first rank>,...
      for ai, ar, af in (lrest:match("alt=([%d:,]+)") or ""):gmatch("(%d+):(%d+):(%d+)") do
        L.alt[#L.alt + 1] = { tonumber(ai), tonumber(ar), tonumber(af) }
      end
      -- cup=0 with po=1: a Libertadores qualifying phase.
      -- feed=8: this phase's winners replace the clubs in native reg 8 (phase 3).
      -- poko=1: the modern Sudamericana post-group play-off; its winners feed the round of 16.
      L.flags = (lrest:match("%spo=1") and 1 or 0)
              + (lrest:match("%sfeed=8") and 2 or 0)
              + (lrest:match("%spoko=1") and 4 or 0)
      L.single = lrest:match("%ssingle=1") ~= nil
      if (L[2] > 0 or L.flags > 0) and #L[4] == 2 and #L[5] >= 2 then
        lpres[#lpres + 1] = L
      end
    end
    local qc, qn, qr = line:match("^%s*qround%s+(%d+)%s+(%d+)%s+(%d+)")
    if qc then qrounds[#qrounds + 1] = { tonumber(qc), tonumber(qn), tonumber(qr) } end
    -- `dates <our cup> like=<shipped cup>`: a national cup or super cup of a new country is
    -- dated as the shipped cup it was copied from (the game dates cups by id, 2..175 only)
    -- `cupdraw seeded|random|off` (every cup) or `cupdraw <reg> seeded|random|off` (one cup)
    local cw1, cw2 = line:match("^%s*cupdraw%s+(%S+)%s*(%S*)")
    if cw1 then
      local M = DRAWMODE
      if tonumber(cw1) and M[cw2] then CUPDRAW[tonumber(cw1)] = M[cw2]
      elseif M[cw1] then CUPDRAW.all = M[cw1] end
    end
    local dr, drest = line:match("^%s*dates%s+(%d+)(.*)$")
    if dr then
      local dl = drest:match("like=(%d+)")
      local ds = drest:match("shift=(%d+)")
      local dd = {}
      for d in (drest:match("days=([%d,]+)") or ""):gmatch("%d+") do
        dd[#dd + 1] = tonumber(d)
      end
      if dl then
        dlike[#dlike + 1] = { tonumber(dr), tonumber(dl), tonumber(ds or 0), dd }
      end
    end
    local cid, crest = line:match("^%s*ccup%s+(%d+)(.*)$")
    if cid then
      -- the options are read from the line without its trailing name: a competition name is free
      -- text and could hold "days=" or "adv=" by accident
      local body = crest:gsub("%sname=.*$", "")
      local c = { tonumber(cid), tonumber(body:match("ko=(%d+)") or 0), tonumber(body:match("groups=(%d+)") or 0), {} }
      for er, ep in (body:match("entry=([%d:,]+)") or ""):gmatch("(%d+):(%d+)") do
        c[4][#c[4] + 1] = { tonumber(er), tonumber(ep) }
      end
      local fill, nat = tonumber(body:match("fill=(%d+)") or 0), tonumber(body:match("national=(%d+)") or 0)
      local days, clubs, gdays = {}, {}, {}
      -- gdays=<d>,...: the league play-off's own group matchdays (0.2.5). Taken out before days=
      -- is read: the plain pattern would find "days=" inside "gdays=" and date the knockout on
      -- the group days.
      for d in (body:match("%sgdays=([%d,]+)") or ""):gmatch("%d+") do gdays[#gdays + 1] = tonumber(d) end
      local no_gdays = body:gsub("%sgdays=[%d,]+", "")
      for d in (no_gdays:match("days=([%d,]+)") or ""):gmatch("%d+") do days[#days + 1] = tonumber(d) end
      for t in (body:match("clubs=([%d,]+)") or ""):gmatch("%d+") do clubs[#clubs + 1] = tonumber(t) end
      if fill > 0 or nat > 0 or #days > 0 or #clubs > 0 then
        c.opts = { fill = fill, national = nat, days = days, clubs = clubs }
      end
      -- the league play-off (0.2.5): its own group days (fl26_swiss_ccup_gdays), only the winner
      -- of each group through (fl26_swiss_ccup_adv), and the shipped cup whose calendar dates the
      -- knockout (fl26_swiss_ccup_kolike). Passed below, after the options.
      if #gdays > 0 then c.gdays = gdays end
      c.adv = tonumber(body:match("%sadv=(%d+)") or "")
      c.thirds = tonumber(body:match("%sthirds=(%d+)") or "")
      c.legs = tonumber(body:match("%slegs=(%d+)") or "")
      c.kolike = tonumber(body:match("%skolike=(%d+)") or "")
      -- src=<ko1>,<ko2>: a final of two cups (0.2.5): its field is the two champions, or none when
      -- they are the same club (the title is theirs and the match is not played)
      local sa, sb = body:match("%ssrc=(%d+),(%d+)")
      -- cid=<competition>: a final of two cups names its competition (its title is the league's)
      c.fcid = tonumber(body:match("%scid=(%d+)") or "")
      c.src = sa and { tonumber(sa), tonumber(sb) } or nil
      -- alt=<entry>:<league>[:<from>],...: a national cup winner's entry, the league its place
      -- falls back to and the first position of it to try (0.2.0, fl26_swiss_ccup_alt: the
      -- position rides in the bits above the league's ten)
      for a in (crest:match("alt=([%d:,]+)") or ""):gmatch("[^,]+") do
        local ae, al, af = a:match("^(%d+):(%d+):?(%d*)$")
        if ae then
          c.alt = c.alt or {}
          c.alt[#c.alt + 1] = { tonumber(ae), tonumber(al) + 1024 * math.min(tonumber(af) or 0, 63) }
        end
      end
      -- like=<shipped cup>: a single-match league cup (0.2.0); draw=: its cup draw
      c.like = tonumber(crest:match("%slike=(%d+)") or "")
      if c.like then c.draw = DRAWMODE[crest:match("%sdraw=(%a+)") or "byes"] or 3 end
      -- cal=1: a CONMEBOL cup on the South American February-December calendar.
      -- Strip the trailing name first so a competition name cannot accidentally match it.
      c.cal = body:match("%scal=1") ~= nil
      -- first=<team>,...: fallback clubs for entries whose previous-season winner does not exist
      -- yet (the first season's Recopa). From season two the retained winners take precedence.
      c.first = {}
      for t in (body:match("%sfirst=([%d,]+)") or ""):gmatch("%d+") do
        c.first[#c.first + 1] = tonumber(t)
      end
      -- comp=<n>: the League Builder's competition (6..9, 13..15) of a continental cup, for the
      -- standings' zone strip (fl26_swiss_ccup_zone). A world built before it has none: a cup
      -- that still has its default name is known by that
      c.comp = tonumber((crest:gsub("%sname=.*$", "")):match("%scomp=(%d+)") or "")
                 or CCUP_COMP[crest:match("%sname=(.-)%s*$") or ""]
      if c[2] > 0 then ccups[#ccups + 1] = c end   -- groups=0: a straight knockout
    end
    -- confed <flag>:<code>,...: each country's confederation, so a continental champion of
    -- ours replaces a club of its own confederation in the game's Club World Cup (0.2.0)
    -- cwc32 ko=<reg> every=<years> first=<year> ic=<reg> iccid=<cid>: Mod Studio's Club World
    -- Cup of 32 (its knockout, its cycle) and the old one kept as the Intercontinental
    local cwrest = line:match("^%s*cwc32%s+(.*)$")
    if cwrest then
      cwc32 = { tonumber(cwrest:match("ko=(%d+)") or 0), tonumber(cwrest:match("every=(%d+)") or 1),
                tonumber(cwrest:match("first=(%d+)") or 0), tonumber(cwrest:match("ic=(%d+)") or 0),
                tonumber(cwrest:match("iccid=(%d+)") or 0) }
    end
    local cf = line:match("^%s*confed%s+([%d:,]+)")
    if cf then
      for f, c in cf:gmatch("(%d+):(%d+)") do confed[#confed + 1] = { tonumber(f), tonumber(c) } end
    end
    -- seasonsum <total> parts=<half>,<half>: a season of two tournaments of the game (Colombia,
    -- the MLS) whose places go by both halves added together
    local st, srest2 = line:match("^%s*seasonsum%s+(%d+)(.*)$")
    if st then
      local e = { tonumber(st) }
      for v in (srest2:match("parts=([%d,]+)") or ""):gmatch("%d+") do
        if #e < 4 then e[#e + 1] = tonumber(v) end
      end
      if #e > 1 then seasonsum[#seasonsum + 1] = e end
    end
    -- classic <reg> <team> <team> ...: the clasico matchday's derby pairs, by team id
    -- (opt-in: a regulation with no classic line plays its plain round robin)
    local cr, crest = line:match("^%s*classic%s+(%d+)(.*)$")
    if cr then
      local e = { tonumber(cr) }
      for v in crest:gmatch("%d+") do e[#e + 1] = tonumber(v) end
      if #e >= 3 and (#e - 1) % 2 == 0 then classics[#classics + 1] = e end
    end
    local ur, up, uc, ua = line:match("^%s*uefa%s+(%d+)%s+(%d+)%s+(%d+)%s+(%d+)")
    if ur then uefa[#uefa + 1] = { tonumber(ur), tonumber(up), tonumber(uc), tonumber(ua) } end
    -- gsplit <total> regular=<id> groups=<top>,<bottom>: a split season of the game's own that a
    -- league of the world stands under (B425: a play-off's place of it is the final table's)
    local gt, grest = line:match("^%s*gsplit%s+(%d+)(.*)$")
    if gt then
      local a, b = (grest:match("groups=([%d,]+)") or ""):match("^(%d+),(%d+)")
      local g = { tonumber(gt), tonumber(grest:match("regular=(%d+)") or 0), tonumber(a or 0), tonumber(b or 0) }
      if g[2] > 0 and g[3] > 0 and g[4] > 0 then gsplits[#gsplits + 1] = g end
    end
    local sid, srest = line:match("^%s*split%s+(%d+)(.*)$")
    if sid then
      local s = { tonumber(sid), tonumber(srest:match("regular=(%d+)") or 0), 0, 0, 0 }
      local g = 3
      for v in (srest:match("groups=([%d,]+)") or ""):gmatch("%d+") do
        if g <= 5 then s[g] = tonumber(v); g = g + 1 end
      end
      -- carry=0: Apertura/Clausura, the group starts from zero points (fl26_swiss_nocarry)
      if srest:match("carry=0") then s.nocarry = true end
      if s[2] > 0 and s[3] > 0 then splits[#splits + 1] = s end
    end
    local id, rest = line:match("^%s*league%s+(%d+)(.*)$")
    if id and (rest == "" or rest:match("^%s")) then      -- a whole id: "league 12tail" is no league
      local L = { id = tonumber(id) }
      local name = rest:match("%sname=(.-)%s*$")
      if name then L.name = name; rest = rest:gsub("%sname=.*$", "") end
      for k, v in rest:gmatch("(%a+)=(%S*)") do          -- whole numbers, as fl26world.read_world
        if v:match("^%-?%d+$") then L[k] = tonumber(v) end
      end
      L.cup1 = tonumber((rest:match("%scup=(%S*)") or ""):match("^%d+$") or "")   -- the country cup: the first cup= of a line
      leagues[#leagues + 1] = L
    end
  end
  f:close()
  return leagues, splits, uefa, ccups, dlike, qrounds, lpres, cq, caribbean, central_probe, leagues_probe
end

-- `rcal <reg> <first> <last> <break from> <break to> <days> <also> [eu]` lines of the world file
-- (tools/realcal.py, 0.2.0): a league's real calendar, eight numbers each, eu 0 when left out
-- lab (12/11/2026, nissindiaz): `kcup reg=<R> top=<reg> low=<reg>,... size=<n> sf2=<day> fill=<f0..f7> days=<d0..d7>`
-- (fl26_swiss_kcup): reg, top, size, sf2, number of lows, lows, eight fill days, eight days
local function world_kcup(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  if not f then return nil end
  local out
  for line in f:lines() do
    local rest = line:match("^%s*kcup%s+(.*)$")
    if rest then
      local function nums(key)
        local t = {}
        for x in ((" " .. rest):match("%s" .. key .. "=([%d,]+)") or ""):gmatch("%d+") do t[#t + 1] = tonumber(x) end
        return t
      end
      local low, fill, days = nums("low"), nums("fill"), nums("days")
      if #fill == 8 and #days == 8 then
        out = { nums("reg")[1] or 0, nums("top")[1] or 0, nums("size")[1] or 32, nums("sf2")[1] or 0, #low }
        for _, x in ipairs(low) do out[#out + 1] = x end
        for _, x in ipairs(fill) do out[#out + 1] = x end
        for _, x in ipairs(days) do out[#out + 1] = x end
      end
    end
  end
  f:close()
  return out
end

local function world_rcal(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  local out = {}
  if not f then return out end
  for line in f:lines() do
    local rest = line:match("^%s*rcal%s+(.*)$")
    if rest then
      local v = {}
      for x in rest:gmatch("%d+") do v[#v + 1] = tonumber(x) end
      if #v >= 7 then
        v[8] = v[8] or 0
        out[#out + 1] = v
      end
    end
  end
  f:close()
  return out
end

-- `cupdays <reg> <day> ...` lines of the world file: { {reg, day, day ...}, ... }
local function world_cupdays(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  local out = {}
  if not f then return out end
  for line in f:lines() do
    local rest = line:match("^%s*cupdays%s+(.*)$")
    if rest then
      local v = {}
      for x in rest:gmatch("%d+") do v[#v + 1] = tonumber(x) end
      if #v >= 2 then out[#out + 1] = v end
    end
  end
  f:close()
  return out
end

-- `splitdays <reg> d,d,...` lines (fase 4, 31.10.: the Liga FUTVE from January to December): a
-- split phase's own round days, in place of the Scottish August-May line. { {reg, day, ...}, ... }
local function world_splitdays(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  local out = {}
  if not f then return out end
  for line in f:lines() do
    local rest = line:match("^%s*splitdays%s+(.*)$")
    if rest then
      local v = {}
      for x in rest:gmatch("%d+") do v[#v + 1] = tonumber(x) end
      if #v >= 2 then out[#out + 1] = v end
    end
  end
  f:close()
  return out
end

-- `tmap <reg> <tournament> [noleg0]` lines of the world file (Mod Studio's "ceremony"): a final of
-- ours that answers a tournament of the base game the world does not use, so its last match ends in
-- the trophy ceremony; noleg0: a two-legged final's first leg does not. { {reg, tournament, flags} }
local function world_tmap(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  local out = {}
  if not f then return out end
  for line in f:lines() do
    local r, t, rest = line:match("^%s*tmap%s+(%d+)%s+(%d+)(.*)$")
    if r then out[#out + 1] = { tonumber(r), tonumber(t), (rest or ""):match("noleg0") and 1 or 0 } end
  end
  f:close()
  return out
end

-- `contorder <reg> finals` lines of the world file (Mod Studio's "places_order"): the league whose
-- continental places follow its finals, not its table; { reg, ... }
local function world_contorder(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  local out = {}
  if not f then return out end
  for line in f:lines() do
    local r = line:match("^%s*contorder%s+(%d+)%s+finals")
    if r then out[#out + 1] = tonumber(r) end
  end
  f:close()
  return out
end

-- `firstabroad <reg> 0` lines of the world file (Mod Studio's "first_season_abroad": false): the
-- league that sends nobody abroad in its first season; { reg, ... }
local function world_firstabroad(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  local out = {}
  if not f then return out end
  for line in f:lines() do
    local r = line:match("^%s*firstabroad%s+(%d+)%s+0")
    if r then out[#out + 1] = tonumber(r) end
  end
  f:close()
  return out
end

-- `july <reg> <day>` lines of the world file: { {reg, day}, ... }
local function world_july(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  local out = {}
  if not f then return out end
  for line in f:lines() do
    local r, d = line:match("^%s*july%s+(%d+)%s+(%d+)")
    if r then out[#out + 1] = { tonumber(r), tonumber(d) } end
  end
  f:close()
  return out
end

-- `first <competition> <team id> ...` lines of the world file (0 Champions League, 1 Europa
-- League, 2 Conference League, 3 AFC Champions League): the clubs Mod Studio's "First-season
-- European clubs" put in the league phases (the AFC field) of a new career's first season;
-- { {competition, team id}, ... } or nil
local function world_first(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  if not f then return nil end
  local out = {}
  for line in f:lines() do
    local c, ids = line:match("^%s*first%s+(%d)%s+([%d%s]+)$")
    if c and tonumber(c) <= 3 then
      for t in ids:gmatch("%d+") do out[#out + 1] = { tonumber(c), tonumber(t) } end
    end
  end
  f:close()
  return #out > 0 and out or nil
end

-- `season <region> <type>` lines of the world file: { [region] = type }, 0 August-May, 1
-- January-December (fl26joindll hands the same lines to fl26join.dll, which answers the game)
local function world_seasons(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  local out = {}
  if not f then return out end
  for line in f:lines() do
    local r, t = line:match("^%s*season%s+(%d+)%s+(%d+)")
    if r then out[tonumber(r)] = tonumber(t) end
  end
  f:close()
  return out
end

-- `gsuper <reg> league=<reg> cup=<reg> region=<r> conf=<c>` lines of the world file: the super
-- cups Build gave leagues of the game (tools/leaguebuilder.py gsuper_lines), which have no league
-- line to carry them as scup=
local function world_gsupers(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  local out = {}
  if not f then return out end
  for line in f:lines() do
    local id, rest = line:match("^%s*gsuper%s+(%d+)(.*)$")
    if id then
      local G = { id = tonumber(id) }
      for k, v in rest:gmatch("(%a+)=(%-?%d+)") do G[k] = tonumber(v) end
      out[#out + 1] = G
    end
  end
  f:close()
  return out
end

-- `gset <k> up=<id>:<n>,... low=<id>:<n>:<pref>,...` lines of the world file (a set of groups,
-- moved by fl26chain): { league, clubs up, clubs down } for the standings' zone strip
-- (fl26_swiss_gzone, B458) -- an upper league's n go down, a lower group's n go up. The game
-- links one league to one league, so without this only the first group of a set has its colours.
local function world_gzones(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  local out = {}
  if not f then return out end
  for line in f:lines() do
    local rest = line:match("^%s*gset%s+%d+(.*)$")
    if rest then
      for id, n in (rest:match("%sup=([%d:,]+)") or ""):gmatch("(%d+):(%d+)") do
        out[#out + 1] = { tonumber(id), 0, tonumber(n) }
      end
      for id, n in (rest:match("%slow=([%d:,]+)") or ""):gmatch("(%d+):(%d+):?%d*") do
        out[#out + 1] = { tonumber(id), tonumber(n), 0 }
      end
    end
  end
  f:close()
  return out
end

-- The game's own leagues of a calendar-year region a `season <region> 0` line moves to
-- August-May: they are dated on the European league calendar (fl26_swiss_european). Only the
-- leagues: the region's cups take `dates <cup> like=<European cup>` lines. Experimental.
-- (leaguebuilder GAME_SEASONS): Brazil, Chile, China, Japan, Saudi Arabia
local SHIPPED_REGION_LEAGUES = { [16] = { 29, 163 }, [18] = { 67 }, [21] = { 120 }, [24] = { 52 }, [28] = { 162 } }

local FIRST_FILE = "fl26swiss-first.txt"
local function read_first(path)
  local f = io.open(path, "r")
  if not f then return nil end
  local list, comp = {}, nil
  for line in f:lines() do
    local up = line:upper()
    if up:find("CHAMPIONS") then comp = 0
    elseif up:find("EUROPA") then comp = 1
    elseif up:find("CONFERENCE") then comp = 2
    elseif comp then
      for id, after in line:gmatch("%((%d+)%)(%s*:?)") do
        if not after:find(":") then list[#list + 1] = { comp, tonumber(id) } end
      end
    end
  end
  f:close()
  return #list > 0 and list or nil
end

-- B294 (Pelda 30.10.): ctx.sider_dir is UTF-8, and LoadLibraryA reads a name in the system's
-- code page: with the game in a folder named with a Czech u-ring, no DLL of ours loaded (error 126)
-- and the leagues had no fixtures. LoadLibraryW takes any folder name. The wide calls are declared
-- under this module's own names (as fl26slotnames does), so no other module's declaration can clash.
local function load_dll(path)
  local n = ffi.C.fl26swiss_MultiByteToWideChar(65001, 0, path, -1, nil, 0)
  if n > 0 then
    local w = ffi.new("uint16_t[?]", n)
    ffi.C.fl26swiss_MultiByteToWideChar(65001, 0, path, -1, w, n)
    local h = ffi.C.fl26swiss_LoadLibraryW(w)
    if h ~= nil then return h end
  end
  return ffi.C.LoadLibraryA(path)
end

-- lab (17/11/2026): `lpname <reg> <name>` (fl26_swiss_lphase_name)
local function world_lpname(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  if not f then return nil end
  local out = {}
  for line in f:lines() do
    local r, nm = line:match("^%s*lpname%s+(%d+)%s+(.-)%s*$")
    if r and nm ~= "" then out[#out + 1] = { tonumber(r), nm } end
  end
  f:close()
  return #out > 0 and out or nil
end

-- lab (17/11/2026): `lphase <host reg> <phase reg> <text>` (fl26_swiss_lphase): text 2 a knockout item, 3 a group
-- (pages of the league's table, L1/R1), 4 a set of leagues behind one item (named by `lpname <0x8000 + host>`)
-- lab (21/11/2026): `sline <export> <numbers>` -> fl26swiss.dll's export int f(const uint32_t*, int), one call a line
-- (the knockouts on one regulation: fl26_swiss_tcup, fl26_swiss_rcup, fl26_swiss_icup, fl26_swiss_reserve ...)
local function world_slines(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  if not f then return {} end
  local out = {}
  for line in f:lines() do
    local name, rest = line:match("^%s*[sx]line%s+([%w_]+)%s*(.*)$")
    if name then
      local v = {}
      for x in rest:gmatch("%d+") do v[#v + 1] = tonumber(x) end
      out[#out + 1] = { name, v }
    end
  end
  f:close()
  return out
end

local function world_lphase(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26world.txt"
  local f = io.open(path, "r")
  if not f then return nil end
  local out = {}
  for line in f:lines() do
    local h, r, t = line:match("^%s*lphase%s+(%d+)%s+(%d+)%s+(%d+)")
    if h then out[#out + 1] = tonumber(h); out[#out + 1] = tonumber(r); out[#out + 1] = tonumber(t) end
  end
  f:close()
  return #out > 0 and out or nil
end

function m.init(ctx)
  local world, splits, uefa, ccups, dlike, qrounds, lpres, cq, caribbean, central_probe, leagues_probe = read_world(ctx)
  local regional = central_probe or leagues_probe or caribbean
  if central_probe and (#ccups > 0 or #lpres > 0 or cq or caribbean)
      and central_probe[1] < 3 and (central_probe[1] ~= 2 or not cq) then
    error("Central American Cup requires a standalone world or a dynamic Champions Cup feeder contract")
  end
  if caribbean and caribbean[1] == 1 and not cq then error("Caribbean Cup v1 requires the CONCACAF world contract") end
  if caribbean and #ccups == 0 then error("Caribbean Cup requires a continental registry entry") end
  if ffi == nil then log("fl26swiss: global ffi is nil -- set luajit.ext.enabled = 1"); return end
  ffi.cdef([[
    void*    LoadLibraryA(const char*);
    void*    fl26swiss_LoadLibraryW(const uint16_t*) __asm__("LoadLibraryW");
    int      fl26swiss_MultiByteToWideChar(unsigned int, unsigned long, const char*, int, uint16_t*, int) __asm__("MultiByteToWideChar");
    void*    GetProcAddress(void*, const char*);
    void*    GetModuleHandleA(const char*);
    unsigned long GetLastError(void);
    typedef int  (*fl26_swiss_install_t)(uint64_t, const uint16_t*, int);
    typedef int  (*fl26_swiss_log_t)(char*, int);
    typedef void (*fl26_swiss_stats_t)(uint32_t*);
    typedef void (*fl26_swiss_uecl_t)(const uint32_t*, int);
    typedef void (*fl26_swiss_ko_tick_t)(void);
    typedef int  (*fl26_swiss_access_t)(const uint16_t*, int);
    typedef int  (*fl26_swiss_first_t)(const uint32_t*, int);
    typedef void (*fl26_swiss_wm_report_t)(uint32_t*);
    typedef int  (*fl26_swiss_concacaf_version_t)(void);
  ]])

  local sep = string.char(92)
  local dllpath = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26swiss.dll"
  local h = load_dll(dllpath)
  if h == nil then
    if cq or regional then error("CONCACAF: could not load the matching fl26swiss.dll") end
    log(string.format("fl26swiss: LoadLibraryA failed (err %d): %s", tonumber(ffi.C.GetLastError()), dllpath)); return
  end
  local pi = ffi.C.GetProcAddress(h, "fl26_swiss_install")
  local pl = ffi.C.GetProcAddress(h, "fl26_swiss_log")
  local ps = ffi.C.GetProcAddress(h, "fl26_swiss_stats")
  if pi == nil or pl == nil or ps == nil then
    if cq or regional then error("CONCACAF: missing fl26swiss.dll installation exports") end
    log("fl26swiss: GetProcAddress failed"); return
  end
  local install = ffi.cast("fl26_swiss_install_t", pi)
  dll_log   = ffi.cast("fl26_swiss_log_t", pl)
  dll_stats = ffi.cast("fl26_swiss_stats_t", ps)
  logbuf, statbuf = ffi.new("char[4096]"), ffi.new("uint32_t[5]")

  regbuf = ffi.new("uint16_t[?]", #REGS)
  for i, r in ipairs(REGS) do regbuf[i - 1] = r end

  local base = ffi.cast("uint64_t", ffi.C.GetModuleHandleA(nil))
  -- Fail before installing hooks when this world's contract cannot be executed.
  local cqload = nil
  if cq then
    local version = ffi.C.GetProcAddress(h, "fl26_swiss_concacaf_version")
    cqload = ffi.C.GetProcAddress(h, "fl26_swiss_concacaf")
    if version == nil or cqload == nil or ffi.C.GetProcAddress(h, "fl26_swiss_seasonsum") == nil
      or ffi.C.GetProcAddress(h, "fl26_swiss_ccup_zone") == nil or ffi.C.GetProcAddress(h, "fl26_swiss_gsplits") == nil
      or tonumber(ffi.cast("fl26_swiss_concacaf_version_t", version)()) ~= 1 then
      error("CONCACAF: incompatible fl26swiss.dll; contract v1 required. Do not load this career.")
    end
  end
  if (cq and cq[1] == 2 and ffi.C.GetProcAddress(h, "fl26_swiss_concacaf_access_abi") == nil)
    or (cq and cq[1] == 3 and ffi.C.GetProcAddress(h, "fl26_swiss_regional_places_abi") == nil)
    or (caribbean and caribbean[1] == 3 and ffi.C.GetProcAddress(h, "fl26_swiss_regional_places_abi") == nil)
    or (central_probe and central_probe[1] == 4 and ffi.C.GetProcAddress(h, "fl26_swiss_regional_places_abi") == nil)
    or (caribbean and caribbean[1] == 2 and ffi.C.GetProcAddress(h, "fl26_swiss_caribbean_access_abi") == nil)
    or (central_probe and central_probe[1] == 3 and ffi.C.GetProcAddress(h, "fl26_swiss_central_access_abi") == nil)
    or (leagues_probe and leagues_probe[1] == 2 and ffi.C.GetProcAddress(h, "fl26_swiss_leagues_ids_abi") == nil) then
    error("CONCACAF: explicit-access world requires matching native modules")
  end
  local status = tonumber(install(base, regbuf, #REGS))
  if (cq or regional) and status ~= 0 then error("CONCACAF: required native installation failed (" .. status .. "); do not load a career") end
  if status == 0 then
    local pu = ffi.C.GetProcAddress(h, "fl26_swiss_uecl")
    if pu ~= nil then
      local ubuf = ffi.new("uint32_t[?]", #UECL)
      for i, c in ipairs(UECL) do ubuf[i - 1] = c end
      ffi.cast("fl26_swiss_uecl_t", pu)(ubuf, #UECL)
    end
    -- the leagues whose calendar follows their own size: the world file's, when there is one
    if world then
      if #qrounds > 0 then
        local pq = ffi.C.GetProcAddress(h, "fl26_swiss_qrounds")
        if pq == nil then
          log("fl26swiss: this fl26swiss.dll has no qualifying rounds (fl26_swiss_qrounds); the play-offs are played alone")
        else
          local qbuf = ffi.new("uint16_t[?]", 3 * #qrounds)
          for i, q in ipairs(qrounds) do qbuf[3 * i - 3], qbuf[3 * i - 2], qbuf[3 * i - 1] = q[1], q[2], q[3] end
          local k = tonumber(ffi.cast("fl26_swiss_access_t", pq)(qbuf, #qrounds))
          log(string.format("fl26swiss: world file -- %d qualifying round(s), %d taken", #qrounds, k))
        end
      end
      -- a world brings its own access list, or gets the DLL's
      if #uefa > 0 then ACCESS = uefa else ACCESS = nil end
      log(string.format("fl26swiss: world file -- %d leagues, %d split(s), %d UEFA place(s)%s", #world,
                        #splits, #uefa, #uefa == 0 and " (none: the DLL's own list)" or ""))
      local ps = ffi.C.GetProcAddress(h, "fl26_swiss_splits")
      if ps == nil then
        log("fl26swiss: this fl26swiss.dll takes no split list (fl26_swiss_splits); its built-in one stands")
      else
        local sbuf = ffi.new("uint16_t[?]", math.max(#splits * 5, 1))
        for i, s in ipairs(splits) do for j = 1, 5 do sbuf[(i - 1) * 5 + j - 1] = s[j] end end
        ffi.cast("fl26_swiss_access_t", ps)(sbuf, #splits)
        local nc = {}
        for _, s in ipairs(splits) do if s.nocarry then nc[#nc + 1] = s[1] end end
        if #nc > 0 then
          local pn = ffi.C.GetProcAddress(h, "fl26_swiss_nocarry")
          if pn == nil then
            log("fl26swiss: this fl26swiss.dll cannot start a Clausura from zero (fl26_swiss_nocarry); it keeps the Apertura's points")
          else
            local nbuf = ffi.new("uint16_t[?]", #nc)
            for i, t in ipairs(nc) do nbuf[i - 1] = t end
            ffi.cast("fl26_swiss_access_t", pn)(nbuf, #nc)
            log(string.format("fl26swiss: world file -- %d Apertura/Clausura season(s), no points carried", #nc))
          end
        end
        local co = world_contorder(ctx)
        if #co > 0 then
          local pc = ffi.C.GetProcAddress(h, "fl26_swiss_contorder")
          if pc == nil then
            log("fl26swiss: this fl26swiss.dll has no fl26_swiss_contorder -- the continental places follow the table")
          else
            local cbuf = ffi.new("uint16_t[?]", #co)
            for i, r in ipairs(co) do cbuf[i - 1] = r end
            ffi.cast("fl26_swiss_access_t", pc)(cbuf, #co)
          end
        end
        local fa = world_firstabroad(ctx)
        if #fa > 0 then
          local pf = ffi.C.GetProcAddress(h, "fl26_swiss_firstabroad")
          if pf == nil then
            log("fl26swiss: this fl26swiss.dll has no fl26_swiss_firstabroad -- the first season goes by squad strength")
          else
            local fbuf = ffi.new("uint16_t[?]", #fa)
            for i, r in ipairs(fa) do fbuf[i - 1] = r end
            ffi.cast("fl26_swiss_access_t", pf)(fbuf, #fa)
          end
        end
        local tm = world_tmap(ctx)
        if #tm > 0 then
          local pt = ffi.C.GetProcAddress(h, "fl26_swiss_tmap")
          if pt == nil then
            log("fl26swiss: this fl26swiss.dll has no fl26_swiss_tmap -- our finals end with no trophy ceremony")
          else
            local tbuf = ffi.new("uint16_t[?]", 3 * #tm)
            for i, v in ipairs(tm) do tbuf[3 * i - 3], tbuf[3 * i - 2], tbuf[3 * i - 1] = v[1], v[2], v[3] end
            local k = tonumber(ffi.cast("fl26_swiss_access_t", pt)(tbuf, #tm))
            log(string.format("fl26swiss: world file -- %d final(s) with a trophy ceremony, %d taken", #tm, k))
          end
        end
        local sd = world_splitdays(ctx)
        if #sd > 0 then
          local pd = ffi.C.GetProcAddress(h, "fl26_swiss_splitdays")
          if pd == nil then
            log("fl26swiss: this fl26swiss.dll has no fl26_swiss_splitdays -- the split phases keep the August-May line")
          else
            local flat = {}
            for _, v in ipairs(sd) do
              flat[#flat + 1] = v[1]; flat[#flat + 1] = #v - 1
              for j = 2, #v do flat[#flat + 1] = v[j] end
            end
            local dbuf = ffi.new("uint16_t[?]", #flat)
            for i, x in ipairs(flat) do dbuf[i - 1] = x end
            ffi.cast("fl26_swiss_access_t", pd)(dbuf, #flat)
            log(string.format("fl26swiss: world file -- %d split phase(s) with their own days", #sd))
          end
        end
      end
      if #gsplits > 0 then
        local pg = ffi.C.GetProcAddress(h, "fl26_swiss_gsplits")
        if pg == nil then
          log("fl26swiss: this fl26swiss.dll does not know the game's own split seasons (no fl26_swiss_gsplits) -- rebuild it; a play-off under one takes the regular phase's table")
        else
          local gbuf = ffi.new("uint16_t[?]", #gsplits * 4)
          for i, g in ipairs(gsplits) do for j = 1, 4 do gbuf[(i - 1) * 4 + j - 1] = g[j] end end
          ffi.cast("fl26_swiss_access_t", pg)(gbuf, #gsplits)
        end
      end
      if #seasonsum > 0 then
        local pw = ffi.C.GetProcAddress(h, "fl26_swiss_seasonsum")
        if pw == nil then
          log("fl26swiss: this fl26swiss.dll counts no whole season (fl26_swiss_seasonsum); those places read the first half")
        else
          local wbuf = ffi.new("uint16_t[?]", 4 * #seasonsum)
          for i, e in ipairs(seasonsum) do for j = 1, 4 do wbuf[4 * (i - 1) + j - 1] = e[j] or 0 end end
          local k = tonumber(ffi.cast("fl26_swiss_access_t", pw)(wbuf, #seasonsum))
          log(string.format("fl26swiss: world file -- %d whole season(s) of two tournaments, %d taken", #seasonsum, k))
        end
      end
      if #classics > 0 then
        local pc = ffi.C.GetProcAddress(h, "fl26_swiss_classic")
        if pc == nil then
          log("fl26swiss: this fl26swiss.dll plays no clasico matchday (fl26_swiss_classic); those leagues keep their plain round robin")
        else
          local pcf = ffi.cast("int (*)(uint32_t, const uint32_t*, int)", pc)
          local taken = 0
          for _, e in ipairs(classics) do
            local np = (#e - 1) / 2
            local buf = ffi.new("uint32_t[?]", 2 * np)
            for i = 1, 2 * np do buf[i - 1] = e[i + 1] end
            if tonumber(pcf(e[1], buf, np)) > 0 then taken = taken + 1 end
          end
          log(string.format("fl26swiss: world file -- clasico matchday on %d regulation(s), %d taken", #classics, taken))
        end
      end
      local function load_lpres()
        if not lpres or #lpres == 0 then return end

        local pl = ffi.C.GetProcAddress(h, "fl26_swiss_lpre")
        if pl == nil then
          log("fl26swiss: this fl26swiss.dll plays no pre-rounds (fl26_swiss_lpre); the world file's are not played")
          return
        end

        local llen = 0
        for _, L in ipairs(lpres) do
          llen = llen + 6 + 2 * #L[5]
        end

        local lbuf, q = ffi.new("uint16_t[?]", llen), 0
        for _, L in ipairs(lpres) do
          lbuf[q], lbuf[q + 1], lbuf[q + 2], lbuf[q + 3], lbuf[q + 4], lbuf[q + 5] =
            L[1], L[2], L[3], L[4][1], L[4][2], #L[5]
          q = q + 6
          for _, e in ipairs(L[5]) do
            lbuf[q], lbuf[q + 1] = e[1], e[2]
            q = q + 2
          end
        end

        local m = tonumber(ffi.cast("fl26_swiss_access_t", pl)(lbuf, #lpres))
        log(string.format("fl26swiss: world file -- %d pre-round(s), %d taken", #lpres, m))

        local nalt = 0
        for _, L in ipairs(lpres) do nalt = nalt + #(L.alt or {}) end
        if nalt > 0 then
          local pa = ffi.C.GetProcAddress(h, "fl26_swiss_lpre_alt")
          if pa == nil then
            log("fl26swiss: this fl26swiss.dll has no fl26_swiss_lpre_alt -- pre-stage cup-winner fallbacks stay empty")
          else
            local abuf, q = ffi.new("uint16_t[?]", 4 * nalt), 0
            for _, L in ipairs(lpres) do
              for _, a in ipairs(L.alt or {}) do
                abuf[q], abuf[q + 1], abuf[q + 2], abuf[q + 3] = L[1], a[1], a[2], a[3]
                q = q + 4
              end
            end
            local k = tonumber(ffi.cast("fl26_swiss_access_t", pa)(abuf, nalt))
            log(string.format("fl26swiss: world file -- %d pre-round cup-winner fallback(s), %d matched", nalt, k))
          end
        end

        local single = {}
        for _, L in ipairs(lpres) do
          if L.single then single[#single + 1] = L[1] end
        end
        if #single > 0 then
          local ps = ffi.C.GetProcAddress(h, "fl26_swiss_lpre_single")
          if ps == nil then
            log("fl26swiss: this fl26swiss.dll has no fl26_swiss_lpre_single -- single=1 pre-rounds are not played correctly")
          else
            local sbuf = ffi.new("uint16_t[?]", #single)
            for i, v in ipairs(single) do sbuf[i - 1] = v end
            local k = tonumber(ffi.cast("fl26_swiss_access_t", ps)(sbuf, #single))
            log(string.format("fl26swiss: world file -- %d one-match pre-round(s), %d matched", #single, k))
          end
        end

        local flagged = {}
        for _, L in ipairs(lpres) do
          if (L.flags or 0) > 0 then
            flagged[#flagged + 1] = L
          end
        end

        if #flagged > 0 then
          local pf = ffi.C.GetProcAddress(h, "fl26_swiss_lpre_flags")
          if pf == nil then
            log("fl26swiss: this fl26swiss.dll has no fl26_swiss_lpre_flags -- Libertadores qualifying phases are not played correctly")
          else
            local fbuf = ffi.new("uint16_t[?]", 2 * #flagged)
            for i, L in ipairs(flagged) do
              fbuf[2 * i - 2], fbuf[2 * i - 1] = L[1], L.flags
            end
            local k = tonumber(ffi.cast("fl26_swiss_access_t", pf)(fbuf, #flagged))
            log(string.format(
              "fl26swiss: world file -- %d flagged pre-round(s), %d matched",
              #flagged, k))
          end
        end
      end

      if #ccups > 0 then
        -- the single-match league cups first: fl26_swiss_ccup takes their fields by these
        local nlike = 0
        for _, c in ipairs(ccups) do if c.like then nlike = nlike + 1 end end
        if nlike > 0 then
          local pk = ffi.C.GetProcAddress(h, "fl26_swiss_ccup_like")
          if pk == nil then
            log("fl26swiss: this fl26swiss.dll has no single-match league cups (fl26_swiss_ccup_like); those cups are not played")
          else
            local kbuf, q = ffi.new("uint16_t[?]", 2 * nlike), 0
            for _, c in ipairs(ccups) do
              if c.like then kbuf[q], kbuf[q + 1] = c[2], c.like; q = q + 2 end
            end
            local m = tonumber(ffi.cast("fl26_swiss_access_t", pk)(kbuf, nlike))
            log(string.format("fl26swiss: world file -- %d single-match league cup(s), %d taken", nlike, m))
          end
        end
        local pc = ffi.C.GetProcAddress(h, caribbean and "fl26_swiss_ccup_caribbean" or "fl26_swiss_ccup")
        if pc == nil then
          if caribbean then error("Caribbean Cup requires the matching native registry") end
          log("fl26swiss: this fl26swiss.dll runs no continental cups (fl26_swiss_ccup); the world file's are not played")
        else
          local len = 0
          for _, c in ipairs(ccups) do len = len + 4 + 2 * #c[4] end
          local cbuf, p = ffi.new("uint16_t[?]", len), 0
          for _, c in ipairs(ccups) do
            cbuf[p], cbuf[p + 1], cbuf[p + 2], cbuf[p + 3] = c[1], c[2], c[3], #c[4]; p = p + 4
            for _, e in ipairs(c[4]) do cbuf[p], cbuf[p + 1] = e[1], e[2]; p = p + 2 end
          end
          local k
          if caribbean then
            local buf = ffi.new("uint16_t[?]", #caribbean)
            for i, v in ipairs(caribbean) do buf[i - 1] = v end
            local register = ffi.cast("int (*)(const uint16_t*, int, int, const uint16_t*, int)", pc)
            k = tonumber(register(cbuf, len, #ccups, buf, #caribbean))
            if k < 0 then error("Caribbean Cup: native registry rejected the contract") end
            log("fl26swiss: Caribbean Cup contract v1 loaded")
          else
            k = tonumber(ffi.cast("fl26_swiss_access_t", pc)(cbuf, #ccups))
          end
          log(string.format("fl26swiss: world file -- %d continental cup(s), %d accepted", #ccups, k))
          -- each continental cup's competition, for the standings' zone strip
          local zone = {}
          for _, c in ipairs(ccups) do if c.comp then zone[#zone + 1] = { c[2], c.comp } end end
          if #zone > 0 then
            local pz = ffi.C.GetProcAddress(h, "fl26_swiss_ccup_zone")
            if pz == nil then
              log("fl26swiss: this fl26swiss.dll has no fl26_swiss_ccup_zone -- the standings colour no place of our continental cups")
            else
              local zbuf = ffi.new("uint16_t[?]", 2 * #zone)
              for i, z in ipairs(zone) do zbuf[2 * i - 2], zbuf[2 * i - 1] = z[1], z[2] end
              local m = tonumber(ffi.cast("fl26_swiss_access_t", pz)(zbuf, #zone))
              log(string.format("fl26swiss: world file -- %d continental cup(s) for the zone strip, %d taken", #zone, m))
            end
          end
          local olen, nopt = 0, 0
          for _, c in ipairs(ccups) do
            if c.opts then olen = olen + 5 + #c.opts.days + #c.opts.clubs; nopt = nopt + 1 end
          end
          if nopt > 0 then
            local po = ffi.C.GetProcAddress(h, "fl26_swiss_ccup_opts")
            if po == nil then
              log("fl26swiss: this fl26swiss.dll takes no cup options (fl26_swiss_ccup_opts); league and pre-season cups run as continental ones")
            else
              local obuf, q = ffi.new("uint32_t[?]", olen), 0
              for _, c in ipairs(ccups) do
                local o = c.opts
                if o then
                  obuf[q], obuf[q + 1], obuf[q + 2], obuf[q + 3] = c[2], o.fill, o.national, #o.days; q = q + 4
                  for _, d in ipairs(o.days) do obuf[q] = d; q = q + 1 end
                  obuf[q] = #o.clubs; q = q + 1
                  for _, t in ipairs(o.clubs) do obuf[q] = t; q = q + 1 end
                end
              end
              local m = tonumber(ffi.cast("fl26_swiss_first_t", po)(obuf, nopt))
              log(string.format("fl26swiss: world file -- options for %d cup(s), %d matched", nopt, m))
            end
          end
          -- the league play-off (0.2.5): its own group days, its advancers and the shipped cup
          -- whose calendar dates its knockout. The three setters name their cup by the knockout id,
          -- so they are called after fl26_swiss_ccup, like the options above.
          local gd, gadv, gkl, gthird, glegs = {}, {}, {}, {}, {}
          for _, c in ipairs(ccups) do
            if c.gdays then gd[#gd + 1] = c end
            if c.adv then gadv[#gadv + 1] = c end
            if c.thirds then gthird[#gthird + 1] = c end
            if c.legs then glegs[#glegs + 1] = c end
            if c.kolike then gkl[#gkl + 1] = c end
          end
          if #gd > 0 then
            local pg = ffi.C.GetProcAddress(h, "fl26_swiss_ccup_gdays")
            if pg == nil then
              log("fl26swiss: this fl26swiss.dll has no league play-off group days (fl26_swiss_ccup_gdays); those cups keep the borrowed days")
            else
              local len = 0
              for _, c in ipairs(gd) do len = len + 2 + #c.gdays end
              local gbuf, q = ffi.new("uint16_t[?]", len), 0
              for _, c in ipairs(gd) do
                gbuf[q], gbuf[q + 1] = c[2], #c.gdays; q = q + 2
                for _, d in ipairs(c.gdays) do gbuf[q] = d; q = q + 1 end
              end
              local m = tonumber(ffi.cast("fl26_swiss_access_t", pg)(gbuf, #gd))
              log(string.format("fl26swiss: world file -- group days for %d cup(s), %d matched", #gd, m))
            end
          end
          if #gadv > 0 then
            local pa = ffi.C.GetProcAddress(h, "fl26_swiss_ccup_adv")
            if pa == nil then
              log("fl26swiss: this fl26swiss.dll has no league play-off advancers (fl26_swiss_ccup_adv); those cups send two a group")
            else
              local abuf = ffi.new("uint16_t[?]", 2 * #gadv)
              for i, c in ipairs(gadv) do abuf[2 * i - 2], abuf[2 * i - 1] = c[2], c.adv end
              local m = tonumber(ffi.cast("fl26_swiss_access_t", pa)(abuf, #gadv))
              log(string.format("fl26swiss: world file -- %d cup(s) with one advancer a group, %d matched", #gadv, m))
            end
          end
          if #gthird > 0 then
            local pt = ffi.C.GetProcAddress(h, "fl26_swiss_ccup_thirds")
            if pt == nil then
              log("fl26swiss: this fl26swiss.dll has no best thirds (fl26_swiss_ccup_thirds); those cups send two a group")
            else
              local tbuf = ffi.new("uint16_t[?]", 2 * #gthird)
              for i, c in ipairs(gthird) do tbuf[2 * i - 2], tbuf[2 * i - 1] = c[2], c.thirds end
              local m = tonumber(ffi.cast("fl26_swiss_access_t", pt)(tbuf, #gthird))
              log(string.format("fl26swiss: world file -- %d cup(s) with best thirds, %d matched", #gthird, m))
            end
          end
          if #glegs > 0 then
            local pl = ffi.C.GetProcAddress(h, "fl26_swiss_ccup_legs")
            if pl == nil then
              log("fl26swiss: this fl26swiss.dll has no single-leg groups (fl26_swiss_ccup_legs); those cups play home and away")
            else
              local lbuf = ffi.new("uint16_t[?]", 2 * #glegs)
              for i, c in ipairs(glegs) do lbuf[2 * i - 2], lbuf[2 * i - 1] = c[2], c.legs end
              local m = tonumber(ffi.cast("fl26_swiss_access_t", pl)(lbuf, #glegs))
              log(string.format("fl26swiss: world file -- %d cup(s) with single-leg groups, %d matched", #glegs, m))
            end
          end
          if #gkl > 0 then
            local pkl = ffi.C.GetProcAddress(h, "fl26_swiss_ccup_kolike")
            if pkl == nil then
              log("fl26swiss: this fl26swiss.dll has no league play-off knockout calendar (fl26_swiss_ccup_kolike); those knockouts keep the UEFA days")
            else
              local kbuf = ffi.new("uint16_t[?]", 2 * #gkl)
              for i, c in ipairs(gkl) do kbuf[2 * i - 2], kbuf[2 * i - 1] = c[2], c.kolike end
              local m = tonumber(ffi.cast("fl26_swiss_access_t", pkl)(kbuf, #gkl))
              log(string.format("fl26swiss: world file -- %d cup(s) with their knockout's own calendar, %d matched", #gkl, m))
            end
          end
          -- a final of two cups (0.2.5): the two champions, or none when it is the same club.
          -- Passed after fl26_swiss_ccup, like the options above.
          local gsrc = {}
          for _, c in ipairs(ccups) do if c.src then gsrc[#gsrc + 1] = c end end
          if #gsrc > 0 then
            local ps = ffi.C.GetProcAddress(h, "fl26_swiss_ccup_src")
            if ps == nil then
              log("fl26swiss: this fl26swiss.dll has no final of two cups (fl26_swiss_ccup_src); those finals keep their entries")
            else
              local sbuf = ffi.new("uint16_t[?]", 3 * #gsrc)
              for i, c in ipairs(gsrc) do
                sbuf[3 * i - 3], sbuf[3 * i - 2], sbuf[3 * i - 1] = c[2], c.src[1], c.src[2]
              end
              local m = tonumber(ffi.cast("fl26_swiss_access_t", ps)(sbuf, #gsrc))
              log(string.format("fl26swiss: world file -- %d final(s) of two cups, %d matched", #gsrc, m))
            end
          end
          -- 0.2.5: the split league whose title is that final's (the Liga FUTVE): {total, competition id}
          -- of every split league with a cid, so the DLL keeps the game's league title off the user's
          -- honours until the final of two cups is decided (fl26_swiss_title_league)
          if #gsrc > 0 then
            local pt = ffi.C.GetProcAddress(h, "fl26_swiss_title_league")
            if pt == nil then
              log("fl26swiss: this fl26swiss.dll does not move the league title to the final of two cups (fl26_swiss_title_league)")
            else
              local tb, tn = ffi.new("uint16_t[?]", 2 * math.max(#world + #gsrc, 1)), 0
              for _, c in ipairs(gsrc) do                  -- the final of two cups and its competition
                if c.fcid then tb[2 * tn], tb[2 * tn + 1] = c[2], c.fcid; tn = tn + 1 end
              end
              for _, L in ipairs(world) do
                for _, s in ipairs(splits) do
                  if L.cid and s[1] == L.id then tb[2 * tn], tb[2 * tn + 1] = L.id, L.cid; tn = tn + 1 end
                end
              end
              local m = tn > 0 and tonumber(ffi.cast("fl26_swiss_access_t", pt)(tb, tn)) or 0
              log(string.format("fl26swiss: world file -- %d split league title(s) decided by a final, %d taken", tn, m))
            end
          end
          -- CONMEBOL cups on the South American calendar, after their normal options
          -- (the fill day is one of those options).
          local cal = {}
          for _, c in ipairs(ccups) do if c.cal then cal[#cal + 1] = c[2] end end
          if #cal > 0 then
            local pk = ffi.C.GetProcAddress(h, "fl26_swiss_ccup_cal")
            if pk == nil then
              log("fl26swiss: this fl26swiss.dll has no fl26_swiss_ccup_cal -- cal=1 cups run on UEFA's year")
            else
              local kbuf = ffi.new("uint16_t[?]", #cal)
              for i, v in ipairs(cal) do kbuf[i - 1] = v end
              local m = tonumber(ffi.cast("fl26_swiss_access_t", pk)(kbuf, #cal))
              log(string.format("fl26swiss: world file -- %d cup(s) on the South American calendar, %d matched", #cal, m))
            end
          end

          -- Optional first-season fallbacks, primarily the Recopa: one team id for each
          -- winner entry. They are used only when the entry has no retained/live winner.
          local fc, flen = 0, 0
          for _, c in ipairs(ccups) do
            if c.first and #c.first > 0 then
              fc = fc + 1
              flen = flen + 2 + #c.first
            end
          end
          if fc > 0 then
            local pf = ffi.C.GetProcAddress(h, "fl26_swiss_ccup_first")
            if pf == nil then
              log("fl26swiss: this fl26swiss.dll has no fl26_swiss_ccup_first -- first-season cup fallbacks are ignored")
            else
              local fbuf, q = ffi.new("uint16_t[?]", flen), 0
              for _, c in ipairs(ccups) do
                if c.first and #c.first > 0 then
                  fbuf[q], fbuf[q + 1] = c[2], #c.first
                  q = q + 2
                  for _, t in ipairs(c.first) do fbuf[q] = t; q = q + 1 end
                end
              end
              local m = tonumber(ffi.cast("fl26_swiss_access_t", pf)(fbuf, fc))
              log(string.format("fl26swiss: world file -- %d cup(s) with first-season fallbacks, %d matched", fc, m))
            end
          end

          local alen = 0
          for _, c in ipairs(ccups) do alen = alen + (c.alt and #c.alt or 0) end
          if alen > 0 then
            local pa = ffi.C.GetProcAddress(h, "fl26_swiss_ccup_alt")
            if pa == nil then
              log("fl26swiss: this fl26swiss.dll has no fl26_swiss_ccup_alt; a cup winner's place stays empty when there is no winner")
            else
              local abuf, q = ffi.new("uint16_t[?]", 3 * alen), 0
              for _, c in ipairs(ccups) do
                for _, a in ipairs(c.alt or {}) do abuf[q], abuf[q + 1], abuf[q + 2] = c[2], a[1], a[2]; q = q + 3 end
              end
              local m = tonumber(ffi.cast("fl26_swiss_access_t", pa)(abuf, alen))
              log(string.format("fl26swiss: world file -- %d cup winner place(s), %d taken", alen, m))
            end
          end
          -- pre-rounds that feed this world's cups, plus Libertadores F1/F2
          load_lpres()
        end
      end
      if #ccups == 0 then
        load_lpres()
      end
      if central_probe then
        local register = ffi.C.GetProcAddress(h, "fl26_swiss_central_probe")
        if register == nil then error("Central American Cup prototype requires the matching runtime") end
        local buf = ffi.new("uint32_t[?]", #central_probe)
        for i, value in ipairs(central_probe) do buf[i - 1] = value end
        if ffi.cast("fl26_swiss_first_t", register)(buf, #central_probe) ~= 1 then
          error("Central American Cup prototype: native registry rejected the contract")
        end
        log("fl26swiss: Central American Cup prototype contract loaded")
      end
      if leagues_probe then
        local register = ffi.C.GetProcAddress(h, "fl26_swiss_leagues_probe")
        if register == nil then error("Leagues Cup prototype requires the matching runtime") end
        local buf = ffi.new("uint32_t[?]", #leagues_probe)
        for i, value in ipairs(leagues_probe) do buf[i - 1] = value end
        if ffi.cast("fl26_swiss_first_t", register)(buf, #leagues_probe) ~= 1 then
          error("Leagues Cup prototype: native registry rejected the contract")
        end
      end
      if cq then
        local buf = ffi.new("uint16_t[?]", #cq)
        for i, v in ipairs(cq) do buf[i - 1] = v end
        local accepted = tonumber(ffi.cast("fl26_swiss_access_t", cqload)(buf, #cq))
        if accepted ~= 1 then error("CONCACAF: DLL rejected contract (" .. accepted .. "); do not load a career") end
        log("fl26swiss: CONCACAF contract v" .. cq[1] .. " loaded: 22 preliminary entrants + 5 direct")
      end
      -- each country's confederation: the Club World Cup (with continental cups of ours) and the
      -- board objective of a club of ours outside UEFA (GitHub #43, any world)
      if cwc32 then
        local pw = ffi.C.GetProcAddress(h, "fl26_swiss_cwc")
        if pw == nil then
          log("fl26swiss: this fl26swiss.dll has no fl26_swiss_cwc; the Club World Cup of 32 and the Intercontinental stay off -- install Mod Studio's modules")
        else
          local wbuf = ffi.new("uint16_t[5]")
          for i = 1, 5 do wbuf[i - 1] = cwc32[i] end
          ffi.cast("fl26_swiss_access_t", pw)(wbuf, 5)
          log(string.format("fl26swiss: world file -- Club World Cup of 32 (knockout %d, every %d from %d), Intercontinental reg %d",
                            cwc32[1], cwc32[2], cwc32[3], cwc32[4]))
        end
      end
      if #confed > 0 then
        local pc = ffi.C.GetProcAddress(h, "fl26_swiss_confed")
        if pc == nil then
          log("fl26swiss: this fl26swiss.dll has no fl26_swiss_confed; our champions replace an African club in the game's Club World Cup")
        else
          local cbuf = ffi.new("uint16_t[?]", 2 * #confed)
          for i, p in ipairs(confed) do cbuf[2 * i - 2], cbuf[2 * i - 1] = p[1], p[2] end
          local m = tonumber(ffi.cast("fl26_swiss_access_t", pc)(cbuf, #confed))
          log(string.format("fl26swiss: world file -- confederations of %d countries", m))
        end
      end
      -- the country cups' draws: seeds against unseeded clubs (fl26_swiss_cupdraw). A cup of the
      -- world is a new country's (a `dates` line) or a cup a league line fills with its divisions
      -- (cupall=1: cuptop, cuplow, and the league itself); its divisions go top down
      do
        local cups, order = {}, {}
        local function add(reg, regs)
          if not reg or reg <= 0 then return end
          if not cups[reg] then cups[reg] = {}; order[#order + 1] = reg end
          for _, r in ipairs(regs) do
            local dup = false
            for _, x in ipairs(cups[reg]) do dup = dup or x == r end
            if r and r > 0 and not dup then table.insert(cups[reg], r) end
          end
        end
        for _, L in ipairs(world) do
          if L.cup1 and L.cupall == 1 then add(L.cup1, { L.cuptop or 0, L.cuplow or 0, L.id }) end
        end
        -- a single-match league cup: its divisions are its entries' leagues, in entry order (top first)
        local cdmode = {}
        for _, c in ipairs(ccups or {}) do
          if c.like and c.draw and c.draw > 0 then
            local regs = {}
            for _, e in ipairs(c[4]) do regs[#regs + 1] = e[1] end
            add(c[2], regs)
            cdmode[c[2]] = c.draw
          end
        end
        for _, d in ipairs(dlike or {}) do
          local regs = {}
          local byt = {}
          for _, L in ipairs(world) do if L.cup1 == d[1] then byt[#byt + 1] = L end end
          table.sort(byt, function(a, b) return (a.tier or 9) < (b.tier or 9) end)
          for _, L in ipairs(byt) do regs[#regs + 1] = L.id end
          add(d[1], regs)
        end
        local pcd = ffi.C.GetProcAddress(h, "fl26_swiss_cupdraw")
        if #order > 0 and pcd == nil then
          log("fl26swiss: this fl26swiss.dll cannot seed a cup draw (fl26_swiss_cupdraw); the cups are filled in list order")
        elseif #order > 0 then
          local len = 0
          for _, reg in ipairs(order) do len = len + 3 + #cups[reg] end
          local cbuf, q = ffi.new("uint16_t[?]", len), 0
          for _, reg in ipairs(order) do
            local mode = CUPDRAW[reg] or cdmode[reg] or CUPDRAW.all
            cbuf[q], cbuf[q + 1], cbuf[q + 2] = reg, mode, #cups[reg]
            q = q + 3
            for _, r in ipairs(cups[reg]) do cbuf[q] = r; q = q + 1 end
          end
          local k = tonumber(ffi.cast("fl26_swiss_access_t", pcd)(cbuf, #order))
          log(string.format("fl26swiss: world file -- %d cup draw(s), %d seeded or random (cupdraw %s)", #order, k,
                            ({ [0] = "off", "seeded", "random", "byes" })[CUPDRAW.all] or "?"))
        end
      end
      if dlike and #dlike > 0 then
        local pd = ffi.C.GetProcAddress(h, "fl26_swiss_datelike")
        if pd == nil then
          log("fl26swiss: this fl26swiss.dll cannot date a new country's cups (fl26_swiss_datelike); they will not be played")
        else
          local dbuf = ffi.new("uint16_t[?]", 2 * #dlike)
          for i, d in ipairs(dlike) do dbuf[2 * i - 2], dbuf[2 * i - 1] = d[1], d[2] end
          local k = tonumber(ffi.cast("fl26_swiss_access_t", pd)(dbuf, #dlike))
          log(string.format("fl26swiss: world file -- %d cup(s) dated as the cup they were copied from", k))
        end
      end

      -- Explicit per-record cup dates. Reset first so switching worlds in one
      -- Sider session cannot retain dates from the previous world.
      local explicit = {}
      for _, d in ipairs(dlike or {}) do
        if d[4] and #d[4] > 0 then
          explicit[#explicit + 1] = d
        end
      end

      local pdd = ffi.C.GetProcAddress(h, "fl26_swiss_datedays")
      if pdd == nil then
        if #explicit > 0 then
          log("fl26swiss: this fl26swiss.dll cannot set explicit cup dates (fl26_swiss_datedays)")
        end
      else
        local fdd = ffi.cast("fl26_swiss_access_t", pdd)
        local zero = ffi.new("uint16_t[1]")
        fdd(zero, 0)

        local kd = 0
        for _, d in ipairs(explicit) do
          local db = ffi.new("uint16_t[?]", 1 + #d[4])
          db[0] = d[1]
          for j, day in ipairs(d[4]) do
            db[j] = day
          end
          if tonumber(fdd(db, 1 + #d[4])) > 0 then
            kd = kd + 1
          end
        end

        if #explicit > 0 then
          log(string.format("fl26swiss: world file -- explicit dates set for %d cup(s)", kd))
        end
      end

      -- Always reset the optional date-shift table. Without this, switching from a
      -- calendar-year world to one without shifted cups in the same Sider session
      -- could leave the previous world's shifts alive in the DLL.
      local shifted = {}
      for _, d in ipairs(dlike or {}) do
        if d[3] and d[3] ~= 0 then
          shifted[#shifted + 1] = { d[1], d[3] }
        end
      end
      local ps = ffi.C.GetProcAddress(h, "fl26_swiss_dateshift")
      if ps == nil then
        if #shifted > 0 then
          log("fl26swiss: this fl26swiss.dll cannot shift cup dates (fl26_swiss_dateshift)")
        end
      else
        local sbuf = ffi.new("uint16_t[?]", math.max(2 * #shifted, 2))
        for i, d in ipairs(shifted) do
          sbuf[2 * i - 2], sbuf[2 * i - 1] = d[1], d[2]
        end
        local ks = tonumber(ffi.cast("fl26_swiss_access_t", ps)(sbuf, #shifted))
        if #shifted > 0 then
          log(string.format("fl26swiss: world file -- date shift set for %d cup(s)", ks))
        end
      end

      local pw = ffi.C.GetProcAddress(h, "fl26_swiss_leagues")
      if pw == nil then
        log("fl26swiss: this fl26swiss.dll takes no world file (fl26_swiss_leagues); its built-in league list stands")
      else
        local wbuf = ffi.new("uint16_t[?]", math.max(#world, 1))
        for i, L in ipairs(world) do wbuf[i - 1] = L.id end
        ffi.cast("fl26_swiss_access_t", pw)(wbuf, #world)
      end
      -- the leagues below a top division: a Libertadores stand-in is taken from them last
      -- (FL Testovi 23.11.2026: Fortaleza, of Brazil's second division, in the qualifying)
      -- A league of the game has no line of its own: its tier is one above the tier of the
      -- world's league whose above= it is (Brasileirao Serie B, reg 163: Serie C's above=163, tier=3)
      local pt = ffi.C.GetProcAddress(h, "fl26_swiss_tiers")
      if pt ~= nil then
        local tier, ids = {}, {}
        for _, L in ipairs(world) do
          if L.tier and not tier[L.id] then tier[L.id] = L.tier; ids[#ids + 1] = L.id end
        end
        for _, L in ipairs(world) do
          if L.above and L.tier and L.tier > 1 and not tier[L.above] then
            tier[L.above] = L.tier - 1; ids[#ids + 1] = L.above
          end
        end
        local tbuf = ffi.new("uint16_t[?]", math.max(2 * #ids, 2))
        for i, id in ipairs(ids) do
          tbuf[2 * i - 2], tbuf[2 * i - 1] = id, tier[id]
        end
        ffi.cast("fl26_swiss_access_t", pt)(tbuf, #ids)
      end
      -- the league-phase draw keeps clubs of one country apart: which country each league slot is
      local pn = ffi.C.GetProcAddress(h, "fl26_swiss_nations")
      if pn ~= nil then
        local nat = {}
        for _, L in ipairs(world) do
          if L.slot and L.country and L.slot >= 0 and L.slot ~= 123 and L.slot < 250 and L.country > 0 then nat[#nat + 1] = L end
        end
        local nbuf = ffi.new("uint16_t[?]", math.max(2 * #nat, 2))
        for i, L in ipairs(nat) do nbuf[2 * i - 2] = L.slot; nbuf[2 * i - 1] = L.country end
        ffi.cast("fl26_swiss_access_t", pn)(nbuf, #nat)
      end
      -- leagues of ours in a January-December region (Brazil, Argentina, Colombia, China, Chile,
      -- Saudi Arabia, Japan): rounds from mid February to early December (GitHub #27)
      -- ... or the regions a world file's `season <region> 1` line makes January-December (and
      -- not those a `season <region> 0` line makes August-May), as fl26joindll reads them
      local CAL_REGIONS = { [16] = true, [18] = true, [19] = true, [21] = true, [23] = true, [24] = true, [28] = true }
      local seasons = world_seasons(ctx)
      local cal, scups, scseen = {}, {}, {}
      local ascups, ascseen = {}, {}
      for _, L in ipairs(world) do
        local r = L.region
        local c = r ~= nil and (seasons[r] ~= nil and seasons[r] == 1 or seasons[r] == nil and CAL_REGIONS[r] == true)
        -- B234: an August-May top division of ours, its added super cup (a cup= of its own or not)
        if not c and (L.above == nil or L.above == 0) and L.scup and L.scup > 175 and not ascseen[L.scup] then
          ascups[#ascups + 1] = { L.scup, L.id, L.scupcup or L.cup1 or 0 }   -- scupcup=: the cup whose winner plays it (30.10., FUTVE)
          ascseen[L.scup] = true
        end
        if c then
          cal[#cal + 1] = L.id
          -- a top division's line only: a division under a league (above=) carries the
          -- region's super cup as scup= for fl26chain (GitHub #29), and taken here it made the
          -- champion of a new J2 under the J.League play the Japanese super cup
          local scc = L.scupcup or L.cup1   -- scupcup=: the cup whose winner plays it (FUTVE, fase 4)
          if (L.above == nil or L.above == 0) and L.scup and L.scup > 0 and scc and scc > 0
              and not scseen[L.scup] then
            scups[#scups + 1] = { L.scup, L.id, scc }
            scseen[L.scup] = true
          end
        end
      end
      -- a February-December league of the game's super cup (Supercopa de Chile, Rei): its
      -- league's champion v its region's cup winner of the season just ended, as a new league's
      for _, G in ipairs(world_gsupers(ctx)) do
        local r = G.region
        local c = r ~= nil and (seasons[r] ~= nil and seasons[r] == 1 or seasons[r] == nil and CAL_REGIONS[r] == true)
        if c and G.league and G.league > 0 and G.cup and G.cup > 0 and not scseen[G.id] then
          scups[#scups + 1] = { G.id, G.league, G.cup }
          scseen[G.id] = true
        end
      end
      -- the group sets' promotion and relegation places, for the same strip (B458)
      local gz = world_gzones(ctx)
      if #gz > 0 then
        local pg = ffi.C.GetProcAddress(h, "fl26_swiss_gzone")
        if pg == nil then
          log("fl26swiss: this fl26swiss.dll has no fl26_swiss_gzone -- of a set of groups only the first shows promotion and relegation")
        else
          local gbuf = ffi.new("uint16_t[?]", 3 * #gz)
          for i, z in ipairs(gz) do gbuf[3 * i - 3], gbuf[3 * i - 2], gbuf[3 * i - 1] = z[1], z[2], z[3] end
          local m = tonumber(ffi.cast("fl26_swiss_access_t", pg)(gbuf, #gz))
          log(string.format("fl26swiss: world file -- %d group place line(s) for the zone strip, %d league(s) taken", #gz, m))
        end
      end
      local pc = ffi.C.GetProcAddress(h, "fl26_swiss_calendar_year")
      if #cal > 0 and pc ~= nil then
        local cbuf = ffi.new("uint16_t[?]", #cal)
        for i, v in ipairs(cal) do cbuf[i - 1] = v end
        ffi.cast("fl26_swiss_access_t", pc)(cbuf, #cal)
      elseif #cal > 0 then
        log("fl26swiss: this fl26swiss.dll has no fl26_swiss_calendar_year -- January-December leagues keep the European dates")
      end

      local ps = ffi.C.GetProcAddress(h, "fl26_swiss_calendar_supercups")
      if #scups > 0 and ps ~= nil then
        local sbuf = ffi.new("uint16_t[?]", 3 * #scups)
        for i, s in ipairs(scups) do
          sbuf[3 * i - 3], sbuf[3 * i - 2], sbuf[3 * i - 1] = s[1], s[2], s[3]
        end
        local k = tonumber(ffi.cast("fl26_swiss_access_t", ps)(sbuf, #scups))
        log(string.format("fl26swiss: world file -- %d calendar-year Super Cup(s), %d taken", #scups, k))
      elseif #scups > 0 then
        log("fl26swiss: this fl26swiss.dll has no calendar-year Super Cup support")
      end
      local pa = ffi.C.GetProcAddress(h, "fl26_swiss_aug_supercups")
      if #ascups > 0 and pa ~= nil then
        local abuf = ffi.new("uint16_t[?]", 3 * #ascups)
        for i, s in ipairs(ascups) do
          abuf[3 * i - 3], abuf[3 * i - 2], abuf[3 * i - 1] = s[1], s[2], s[3]
        end
        local k = tonumber(ffi.cast("fl26_swiss_access_t", pa)(abuf, #ascups))
        log(string.format("fl26swiss: world file -- %d August-May Super Cup(s) of ours, %d taken", #ascups, k))
      end
      -- `july <reg> <day>`: a league that starts in July (Poland, Denmark, Croatia ...), its
      -- first round from that day on, from the second season (fl26_swiss_july)
      local july = world_july(ctx)
      local pj = ffi.C.GetProcAddress(h, "fl26_swiss_july")
      if #july > 0 and pj ~= nil then
        local jbuf = ffi.new("uint16_t[?]", 2 * #july)
        for i, v in ipairs(july) do jbuf[2 * i - 2] = v[1]; jbuf[2 * i - 1] = v[2] end
        ffi.cast("fl26_swiss_access_t", pj)(jbuf, #july)
      elseif #july > 0 then
        log("fl26swiss: this fl26swiss.dll has no fl26_swiss_july -- July leagues start in August")
      end
      do   -- the staged league cup on one regulation (kcup, nissindiaz): the Carabao Cup of the Master League
        local kc = world_kcup(ctx)
        if kc then
          local pk = ffi.C.GetProcAddress(h, "fl26_swiss_kcup")
          if pk == nil then
            log("fl26swiss: this fl26swiss.dll has no one-regulation league cup (fl26_swiss_kcup); the kcup line is not played")
          else
            local b = ffi.new("uint16_t[?]", #kc)
            for i, x in ipairs(kc) do b[i - 1] = x end
            local ok = tonumber(ffi.cast("int(*)(const uint16_t*, int)", pk)(b, #kc))
            log(string.format("fl26swiss: world file -- one-regulation league cup (reg %d) %s", kc[1], ok == 1 and "taken" or "refused"))
          end
        end
      end
      do   -- the zones of a competition, paged with L1/R1 on its table (lab, 17/11/2026; 0.4.0 port 20/11/2026)
        local lp = world_lphase(ctx)
        if lp then
          local pl = ffi.C.GetProcAddress(h, "fl26_swiss_lphase")
          if pl == nil then
            log("fl26swiss: this fl26swiss.dll has no league phases in the menu (fl26_swiss_lphase); the lphase lines are not used")
          else
            local b = ffi.new("uint32_t[?]", #lp)
            for i, x in ipairs(lp) do b[i - 1] = x end
            local k = tonumber(ffi.cast("int(*)(const uint32_t*, int)", pl)(b, #lp))
            log(string.format("fl26swiss: world file -- %d league phase(s) shown in their league's menu", k))
            local names = world_lpname(ctx)
            local pn = ffi.C.GetProcAddress(h, "fl26_swiss_lphase_name")
            if names and pn ~= nil then
              local fn = ffi.cast("int(*)(uint32_t, const char*)", pn)
              local c = 0
              for _, e in ipairs(names) do c = tonumber(fn(e[1], e[2])) end
              log(string.format("fl26swiss: world file -- %d phase item name(s)", c))
            elseif names then
              log("fl26swiss: this fl26swiss.dll has no fl26_swiss_lphase_name; the lpname lines are not used")
            end
          end
        end
      end
      for _, x in ipairs(world_slines(ctx)) do   -- lab 21/11/2026
        local fn = ffi.C.GetProcAddress(h, x[1])
        if fn == nil then log("fl26swiss: sline -- this DLL has no " .. x[1] .. "; the line is not used")
        else
          local b = ffi.new("uint32_t[?]", math.max(#x[2], 1))
          for i, y in ipairs(x[2]) do b[i - 1] = y end
          local k = tonumber(ffi.cast("int(*)(const uint32_t*, int)", fn)(b, #x[2]))
          log(string.format("fl26swiss: sline %s (%d values) -> %d", x[1], #x[2], k))
        end
      end
      -- `rcal`: the real calendar of a league of ours (fl26_swiss_rcal, 0.2.0); without the
      -- export (an older DLL) the leagues keep the calendar above
      local rcal = world_rcal(ctx)
      local pr = ffi.C.GetProcAddress(h, "fl26_swiss_rcal")
      if #rcal > 0 and pr ~= nil then
        local rbuf = ffi.new("uint16_t[?]", 8 * #rcal)
        for i, v in ipairs(rcal) do
          for k = 1, 8 do rbuf[8 * (i - 1) + k - 1] = v[k] end
        end
        ffi.cast("fl26_swiss_access_t", pr)(rbuf, #rcal)
      elseif #rcal > 0 then
        log("fl26swiss: this fl26swiss.dll has no fl26_swiss_rcal -- the leagues keep the old calendar")
      end
      -- `cupdays`: the days the cups of each league's country play on (fl26_swiss_cupdays):
      -- its rounds keep a day clear of them. 50 values a league: reg, count, 48 days
      local cupd = world_cupdays(ctx)
      local pcd2 = ffi.C.GetProcAddress(h, "fl26_swiss_cupdays")
      if #cupd > 0 and pcd2 ~= nil then
        local cb = ffi.new("uint16_t[?]", 50 * #cupd)
        for i, v in ipairs(cupd) do
          local o, n = 50 * (i - 1), math.min(#v - 1, 48)
          cb[o] = v[1]; cb[o + 1] = n
          for k = 1, n do cb[o + 1 + k] = v[k + 1] end
        end
        ffi.cast("fl26_swiss_access_t", pcd2)(cb, #cupd)
      elseif #cupd > 0 then
        log("fl26swiss: this fl26swiss.dll has no fl26_swiss_cupdays -- leagues keep clear of our own cups only")
      end
      local eu = {}
      for r, t in pairs(seasons) do
        if t == 0 and CAL_REGIONS[r] and SHIPPED_REGION_LEAGUES[r] then
          for _, id in ipairs(SHIPPED_REGION_LEAGUES[r]) do eu[#eu + 1] = id end
        end
      end
      local pe = ffi.C.GetProcAddress(h, "fl26_swiss_european")
      if #eu > 0 and pe ~= nil then
        local ebuf = ffi.new("uint16_t[?]", #eu)
        for i, v in ipairs(eu) do ebuf[i - 1] = v end
        ffi.cast("fl26_swiss_access_t", pe)(ebuf, #eu)
      elseif #eu > 0 then
        log("fl26swiss: this fl26swiss.dll has no fl26_swiss_european -- the moved league keeps its calendar-year dates")
      end
    end
    if ACCESS then
      local pa = ffi.C.GetProcAddress(h, "fl26_swiss_access")
      if pa == nil then
        log("fl26swiss: this fl26swiss.dll has no access list entry; the compiled list stands")
      else
        local abuf = ffi.new("uint16_t[?]", 4 * #ACCESS)
        for i, e in ipairs(ACCESS) do
          for j = 1, 4 do abuf[4 * (i - 1) + j - 1] = e[j] or 0 end
        end
        local k = tonumber(ffi.cast("fl26_swiss_access_t", pa)(abuf, #ACCESS))
        if k < 0 then log("fl26swiss: ACCESS has no valid entry; the compiled list stands")
        else log(string.format("fl26swiss: access list from this file, %d of %d places", k, #ACCESS)) end
      end
    end
    -- the world file's list first (Mod Studio), else a hand-written fl26swiss-first.txt
    local first, from = world_first(ctx), "the world file"
    if not first then
      first, from = read_first(ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. FIRST_FILE), FIRST_FILE
    end
    if first then
      local pf = ffi.C.GetProcAddress(h, "fl26_swiss_first")
      if pf == nil then
        log("fl26swiss: this fl26swiss.dll takes no first-season list; " .. FIRST_FILE .. " is not used")
      else
        local fbuf = ffi.new("uint32_t[?]", 2 * #first)
        local per = { 0, 0, 0, 0 }
        for i, e in ipairs(first) do
          fbuf[2 * i - 2] = e[1]; fbuf[2 * i - 1] = e[2]; per[e[1] + 1] = per[e[1] + 1] + 1
        end
        local k = tonumber(ffi.cast("fl26_swiss_first_t", pf)(fbuf, #first))
        log(string.format("fl26swiss: first-season list from %s: %d / %d / %d team ids, %d AFC (%d taken)",
                          from, per[1], per[2], per[3], per[4], k))
      end
    end
    local pk = ffi.C.GetProcAddress(h, "fl26_swiss_ko_tick")
    if pk ~= nil then dll_ko_tick = ffi.cast("fl26_swiss_ko_tick_t", pk) end
    -- FL 2027 display check: the DLL enforces it itself (status 31 above, fl26_swiss_ko_tick,
    -- fl26chain.dll); this is only a line in the log.
    local pwr = ffi.C.GetProcAddress(h, "fl26_swiss_wm_report")
    if pwr ~= nil then
      local wr = ffi.new("uint32_t[8]")
      ffi.cast("fl26_swiss_wm_report_t", pwr)(wr)
      if wr[0] == 0x4d575346 and wr[2] ~= 0 then        -- 'FSWM', FL 2027 build
        if wr[1] ~= 0 and wr[3] == 0 then
          log("fl26swiss: display check ok")
        else
          log("fl26swiss: display check " .. tonumber(wr[1]) .. "/" .. tonumber(wr[3]))
        end
      end
    end
    local ids = {}
    for _, r in ipairs(REGS) do ids[#ids + 1] = tostring(r) end
    log("fl26swiss: live -- 36-club league phase for regulation " .. table.concat(ids, ", ")
        .. "; 8 opponents each over 16 matchdays (F8 = report)")
    ctx.register("livecpk_make_key", m.make_key)
    ctx.register("key_down", m.key_down)
    if cq or central_probe or leagues_probe then
      cq_drain = true
      -- Fast Forward can go months without enough file opens to drain the DLL.
      ctx.register("display_frame", m.display_frame)
    end
    init_u15(ctx,h)
    local cv = ffi.C.GetProcAddress(h, "fl26_swiss_cup_view")
    local cp = ffi.C.GetProcAddress(h, "fl26_swiss_cup_pages")
    if cv ~= nil and cp ~= nil then
      cup_info.view=ffi.cast("int (*)(int, char*, int)", cv)
      cup_info.pages=ffi.cast("int (*)(void)", cp)
      cup_info.buf=ffi.new("char[2048]")
    end
    local co = ffi.C.GetProcAddress(h, "fl26_swiss_co_page")
    if co ~= nil then co_view = ffi.cast("int (*)(int, char*, int)", co) end
    if cq or co_view or u15.view or cup_info.view then
      local view = ffi.C.GetProcAddress(h, "fl26_swiss_concacaf_participants")
      if view ~= nil then
        cq_participants = ffi.cast("int (*)(int, char*, int)", view)
        cq_buf = ffi.new("char[2048]")
      end
      ctx.register("overlay_on", m.overlay_on)
    end
    drain(nil)
  else
    local msg = ({ [2] = "signature mismatch at 0x1413f3e00 -- wrong game build",
                   [12] = "signature mismatch at 0x14157f810 -- wrong game build",
                   [22] = "signature mismatch at 0x1413f3c30 -- wrong game build",
                   [3] = "VirtualAlloc failed", [4] = "VirtualProtect failed",
                   [31] = "display check",
                   [9] = "bad config (REGS empty or more than 8)" })[status] or "unknown"
    log("fl26swiss: install FAILED (status " .. status .. ") -- " .. msg .. ". The game is unmodified.")
    drain(nil)                                    -- the DLL's own lines say why
  end
end

return m
