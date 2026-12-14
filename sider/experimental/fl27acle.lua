local m = {}
local routes = {}

local function add(root, dll, symbol, name)
  local path = root .. name
  local file = io.open(path, "rb")
  if not file then log("ACLE: missing " .. name); return end
  file:close()
  local handle = ffi.C.acle_module(dll)
  if handle == nil then log("ACLE: not loaded " .. dll); return end
  local ptr = ffi.C.acle_proc(handle, symbol)
  if ptr == nil then log("ACLE: missing " .. symbol); return end
  local conference, festival, groups, intercontinental, tree, acl2
  if name == "groupLeagueTable.bin" then
    local extra = io.open(root .. "conference36.bin", "rb")
    if extra then extra:close(); conference = root .. "conference36.bin" end
    local six = io.open(root .. "fl27u15.bin", "rb")
    if six then six:close(); festival = root .. "fl27u15.bin" end
    local eight = io.open(root .. "fl27cups.bin", "rb")
    if eight then eight:close(); groups = root .. "fl27cups.bin" end
    local ic = io.open(root .. "fl27ic.bin", "rb")
    if ic then ic:close(); intercontinental = root .. "fl27ic.bin" end
    local bracket = io.open(root .. "fl27tree.bin", "rb")
    if bracket then bracket:close(); tree = root .. "fl27tree.bin" end
    local two = io.open(root .. "fl27acl2.bin", "rb")
    if two then two:close(); acl2 = root .. "fl27acl2.bin" end
  end
  routes["common/menu/general/" .. name:lower()] = {
    active = ffi.cast("acle_active_fn", ptr), path = path, conference = conference, festival = festival, groups = groups, intercontinental = intercontinental, tree = tree, acl2 = acl2
  }
  return true
end

function m.get_filepath(ctx, filename)
  if not filename or #filename < 20 or filename:sub(-4):lower() ~= ".bin" then return end
  local route = routes[filename:gsub("\\", "/"):lower()]
  if not route then return end
  local variant = route.active()
  if variant == 3172 and route.festival then
    log("U15 layout " .. filename .. ": 4x6")
    return route.festival
  end
  if variant == 3173 and route.groups then
    log("Cups layout " .. filename .. ": 4x8")
    return route.groups
  end
  if variant == 3174 and route.intercontinental then
    log("Intercontinental layout " .. filename .. ": 5x2")
    return route.intercontinental
  end
  if variant == 3175 and route.tree then
    log("Tree layout " .. filename .. ": 4-2-1")
    return route.tree
  end
  if variant == 3176 and route.acl2 then
    log("AFC Two layout " .. filename .. ": 4x8")
    return route.acl2
  end
  if variant == 3177 and route.acl2 and filename:lower():find("groupleaguetable", 1, true) then
    log("BetPlay layout " .. filename .. ": 4x5")
    return route.acl2
  end
  if variant == 36 and route.conference then
    log("ACLE layout " .. filename .. ": 36")
    return route.conference
  end
  local enabled = variant == 1
  log("ACLE layout " .. filename .. (enabled and ": 16" or ": stock"))
  if enabled then return route.path end
end

function m.init(ctx)
  routes = {}
  if not ffi then return end
  local root = ctx.sider_dir:gsub("[/\\]+$", "") .. "\\modules\\fl27acle\\"
  local config = io.open(root .. "mode.txt", "r")
  if not config then return end
  local mode = config:read("*l")
  config:close()
  if mode ~= "draw" and mode ~= "table" and mode ~= "both" then return end
  ffi.cdef([[
    void* acle_module(const char*) __asm__("GetModuleHandleA");
    void* acle_proc(void*, const char*) __asm__("GetProcAddress");
    typedef int (*acle_active_fn)(void);
  ]])
  local enabled
  if mode ~= "table" then
    enabled = add(root, "fl26cupmode.dll", "fl26_cupmode_acle_layout", "groupLeagueTable.bin")
  end
  if mode ~= "draw" then
    enabled = add(root, "fl26swiss.dll", "fl26_swiss_acle_layout", "rankingGroupLeaguePes.bin") or enabled
  end
  if enabled then
    ctx.register("livecpk_get_filepath", m.get_filepath)
    log("ACLE layouts armed: " .. mode)
  end
end

return m
