--[[
fl26menukits -- the kits Mod Studio drew for new clubs, worn in the Master League menus too.

What went wrong (B175 for drawn kits; Michele, GigaPack 1.0, 30.11.2026): the menus (Team info,
Player info, player search) dress a club by its kit definition in the world, and a new club's
definition was a lent club's. Kit Server puts the club's own kit on only at set_kits, so until the
first match of the session the club wore the lent kit there. B506 fixed it for the clubs with real
kits by copying their textures into the world; the kits Mod Studio draws are 3,894 folders in the
GigaPack, 1.7 GB more if copied.

What this does. The Build (tools/mkkits.py --drawn) gives such a club a definition naming the files
of its drawn kit, u<id><var><suffix> (u71763p1, u71763p1_back ...), the names they already have in the
kit library, and lists each club's folder in fl26menukits.txt beside the definitions:
"<team id><TAB><folder within the kit library>". When the game asks for one of those textures, this
module answers with that file in the kit library (content\kits or content\kit-server). A texture it
cannot find there is left to the game (a log line says so), and nothing else is touched: a name that
is not u<id><var> of a listed club is not ours. In a match Kit Server names its own textures
(k<id>p<n>), so the two never ask for the same file.

A line may have a third column, "<TAB><id>": the kit's files carry that id, the one the club had when
the kit was drawn (645 GigaPack kits: Brisbane Roar 72291's are u71734p1 ...; k050k 01.12.2026, its
goalkeeper wore Shandong's kit in Player Info). The game still asks for u72291p1; the file looked for
in the folder is u71734p1.
]]

local m = {}
local SEP = string.char(92)
local TEAM_DIR = "common\\character0\\model\\character\\uniform\\team\\"
local LIBS = { "content\\kits\\", "content\\kit-server\\" }   -- lbservers.SPFL_KITS, KITS

local folder = {}    -- team id -> folder within the kit library
local fileid = {}    -- team id -> the id its kit's files carry, when it is another
local roots = {}     -- the kit libraries there are, full paths ending in a backslash
local found = {}     -- texture file name -> full path, or false
local mine = {}      -- full path -> true: the keys make_key gave
local served, missed, said = 0, 0, 0

local function exists(p)
  local f = io.open(p, "rb")
  if f then f:close(); return true end
  return false
end

local function world_name(dir)
  local f = io.open(dir .. "modules" .. SEP .. "fl26world.txt", "r")
  if not f then return nil end
  local w
  for line in f:lines() do
    w = line:match("^world%s+(.-)%s*$")
    if w then break end
  end
  f:close()
  return w
end

function m.make_key(ctx, filename)
  if not string.find(filename, "#windx11", 1, true) then return nil end
  local fname, tid, var = string.match(filename, "(u(%d+)([pg]%d)[%w_]*%.ftex)$")
  if not fname then return nil end
  local rel = folder[tonumber(tid)]
  if not rel then return nil end
  local p = found[fname]
  if p == nil then
    p = false
    local disk = fname
    local fid = fileid[tonumber(tid)]
    if fid then disk = "u" .. fid .. string.sub(fname, #tid + 2) end
    for _, r in ipairs(roots) do
      local q = r .. rel .. SEP .. var .. SEP .. disk
      if exists(q) then p = q; break end
    end
    found[fname] = p
    if p then
      mine[p] = true
      served = served + 1
    else
      missed = missed + 1
      if said < 20 then
        said = said + 1
        log(string.format("fl26menukits: %s is not in %s -- left to the game", fname, rel))
      end
    end
  end
  return p or nil
end

function m.get_filepath(ctx, filename, key)
  if key and mine[key] then return key end
  return nil
end

function m.key_down(ctx, vkey)
  if vkey == 0x79 then                                  -- F10
    log(string.format("fl26menukits: %d drawn kit texture(s) served, %d not found", served, missed))
  end
end

function m.init(ctx)
  folder, fileid, roots, found, mine = {}, {}, {}, {}, {}
  served, missed, said = 0, 0, 0
  local dir = ctx.sider_dir:gsub("[/" .. SEP .. "]+$", "") .. SEP
  local w = world_name(dir)
  if not w then
    log("fl26menukits: no world switched on -- nothing to serve")
    return
  end
  local f = io.open(dir .. "livecpk" .. SEP .. w .. SEP .. TEAM_DIR .. "fl26menukits.txt", "r")
  if not f then
    log("fl26menukits: " .. w .. " names no drawn kit in its kit definitions -- nothing to serve")
    return
  end
  local n = 0
  for line in f:lines() do
    local t, rel = line:match("^(%d+)\t([^\t\r]+)")
    if t then
      folder[tonumber(t)] = rel
      local fid = line:match("^%d+\t[^\t\r]+\t(%d+)")
      if fid and fid ~= t then fileid[tonumber(t)] = fid end
      n = n + 1
    end
  end
  f:close()
  for _, l in ipairs(LIBS) do
    if exists(dir .. l .. "map.txt") then roots[#roots + 1] = dir .. l end
  end
  if n == 0 or #roots == 0 then
    log(string.format("fl26menukits: %d club(s) listed, %d kit librarie(s) -- nothing to serve", n, #roots))
    return
  end
  ctx.register("livecpk_make_key", m.make_key)
  ctx.register("livecpk_get_filepath", m.get_filepath)
  ctx.register("key_down", m.key_down)
  log(string.format("fl26menukits: %d club(s) of %s wear their drawn kits in the menus (from %s) (F10 = report)",
                    n, w, table.concat(roots, ", ")))
end

return m
