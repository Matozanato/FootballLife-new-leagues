--[[
fl26natrank -- the National Ranking by confederation, in the Master League and Become a Legend.

Data page: "National Ranking" (89) becomes a submenu (100) with the world list (89) and one
button per confederation (101 UEFA, 102 CONMEBOL, 104 CONCACAF, 107 AFC, 111 CAF, 112 OFC).
Load it after fl26contrank: it extends whatever button and page tables are in place.
Countries: modules/fl26natrank.txt, FIFA members only (tools/fl27_natconfed.py).

The screen is RankingTeam (0x140b108c0) with [this+0x90] = 1; its national list is copied entry
by entry into a vector (call at 0x140b109d1), sorted, and shown. The stubs are fl26contrank's
own club ones, in a page of this module: filter by the team's confederation, renumber 1..N,
use the vector's size. Menu flows and texts: tools/lbcwcmenu.py.

All or nothing: every site is read first; if one differs, nothing is written.
--]]

local m = {}

local PAGE_SIZE = 0x3000
local TABLE, CODE, FILTER, RENUM, COUNT = 0x100, 0x300, 0x360, 0x3d0, 0x420
local TITLE, TITLE_TAB, F_WORLD, REG = 0x500, 0x540, 0x580, 0x600
local UNIT_AT, BTN_ML, BTN_BL, PAGE_ML_A, PAGE_ML_B, PAGE_BL = 0x800, 0x1000, 0x1600, 0x1c00, 0x2000, 0x2400
local PSTRIDE, DATA_PAGE, WORLD_BTN, CAT = 0x2c, 5, 89, 100

-- id, confederation (the world file's confed line), button text, screen title (category 0x1a)
local UNITS = {
  { key = "EU", id = 101, confed = 2, text = 0x2ac, title = 0x2ba },
  { key = "SA", id = 102, confed = 4, text = 0x2ad, title = 0x2bb },
  { key = "NA", id = 104, confed = 6, text = 0x2ae, title = 0x2bc },
  { key = "AS", id = 107, confed = 3, text = 0x2af, title = 0x2bd },
  { key = "AF", id = 111, confed = 5, text = 0x2b0, title = 0x2be },
  { key = "OC", id = 112, confed = 7, text = 0x2b7, title = 0x2bf },
}
local CAT_TEXT = 0x2b9

-- fl26contrank's CAVE_HEX: club factories, filter (+0x60), renumber (+0xd0), count (+0x120)
local CAVE_HEX = table.concat({
  "c705f6fcffff00000000ff2500000000e007b14001000000ccccccccccccccccc705d6fcffff02000000ff2500000000",
  "e007b14001000000ccccccccccccccccc705b6fcffff04000000ff2500000000e007b14001000000cccccccccccccccc",
  "833d99fcffff00744a51524883ec288b124c89f948b880b54b4101000000ffd00fb780180400004531c03d0002000073",
  "0c4c8d0d68fdffff450fb604014883c4285a59443b0556fcffff7407ff0552fcffffc3ff2500000000c015b140010000",
  "00cccccccccccccccccccccccccccccc833d29fcffff007430488b83a00000004c8b83980000004c29c048c1e80431c9",
  "4839c173148d51014989c949c1e104438954080448ffc1ebe74889f131ffff2500000000f50ab14001000000cccccccc",
  "4c8b83a00000004c2b839800000049c1e804ff2500000000570bb140010000004883ec2848b8805da94001000000ffd0",
  "488d0db9fbffff48b890fce94001000000ffd0488d0dcefbffff48b890fce94001000000ffd04883c428c3",
})
local CLUB_RENUM_BACK, NAT_RENUM_BACK = "f50ab14001000000", "130ab14001000000"   -- 0x140b10a13
-- mov eax,[page] ; cmp eax,7 ; ja go ; lea r11,[go+0x2e..] ; mov eax,[r11+rax*4] ; test ; mov edx,eax
local TITLE_CODE = "83f80777114c8d1d2e000000418b048385c0740289c2ff25000000001047e54001000000"

local NAT_SCREEN, REGISTER, REG_CALL, REG_DONE = 0x140b10850, 0x140e9fc90, 0x140a956c9, 0x1436f5149
local WORLD_FACTORY = 0x1434a7ac0   -- registry: Common/CmnNationalRanking

local SITES = {
  { va = 0x140b109d1, old = "e8ea0b0000",     why = "national loop: call vector push_back" },
  { va = 0x140b10a0e, old = "488bce33ff",     why = "after the sort: mov rcx,rsi; xor edi,edi" },
  { va = 0x140b10a4a, old = "762c",           why = "rows: jbe to the out-of-range throw" },
  { va = 0x140b10a6c, old = "448b8500190000", why = "list size: mov r8d,[rbp+0x1900]" },
  { va = 0x140b1095a, old = "e8b13d3400",     why = "screen title: call set text" },
}

local MENUS = {
  { name = "Master League", btn = BTN_ML,
    leas = { { va = 0x140b86a30, op = "4c8d0d" }, { va = 0x140b87052, op = "488d3d" } },
    counts = { { va = 0x140b86a4a, op = "83f8" }, { va = 0x140b87085, op = "83fb" } },
    npages = 0x140b84f23,
    pages = { { va = 0x140b84f33, at = PAGE_ML_B }, { va = 0x140b84f3c, at = PAGE_ML_A } } },
  { name = "Become a Legend", btn = BTN_BL,
    leas = { { va = 0x140bbe800, op = "4c8d0d" }, { va = 0x140bbef32, op = "488d3d" } },
    counts = { { va = 0x140bbe81a, op = "83f8" }, { va = 0x140bbef65, op = "83fb" } },
    npages = 0x140bbdd7a,
    pages = { { va = 0x140bbdd80, at = PAGE_BL } } },
}

local function unhex(s)
  return (s:gsub("%x%x", function(h) return string.char(tonumber(h, 16)) end))
end
local function tohex(s)
  if s == nil then return "nil" end
  return (s:gsub(".", function(c) return string.format("%02x", c:byte()) end))
end
local function u32(v)
  v = v % 0x100000000
  return string.char(v % 256, math.floor(v / 256) % 256, math.floor(v / 65536) % 256,
                     math.floor(v / 16777216) % 256)
end
local function u64(v) return u32(v % 0x100000000) .. u32(math.floor(v / 0x100000000)) end
local function num(s, at)
  local a, b, c, d = s:byte(at, at + 3)
  return a + 256 * b + 65536 * c + 16777216 * d
end
local function signed(v) if v >= 0x80000000 then return v - 0x100000000 end return v end
local function rel32(from_end, to)
  local d = to - from_end
  if d < -0x80000000 or d > 0x7fffffff then return nil end
  return u32(d)
end

-- where the rip-relative lea at va points, or nil
local function lea_target(va, op)
  local got = memory.read(va, 7)
  if got == nil or got:sub(1, 3) ~= unhex(op) then return nil end
  return va + 7 + signed(num(got, 4))
end

-- a menu's tables as they are now; nil and the reason when they are not as expected
local function read_menu(mn)
  local table_at, count
  for _, s in ipairs(mn.leas) do
    local t = lea_target(s.va, s.op)
    if not t or (table_at and t ~= table_at) then return nil, string.format("button table lea at %x", s.va) end
    table_at = t
  end
  for _, s in ipairs(mn.counts) do
    local got = memory.read(s.va, 3)
    if got == nil or got:sub(1, 2) ~= unhex(s.op) or (count and got:byte(3) ~= count) then
      return nil, string.format("button count at %x", s.va)
    end
    count = got:byte(3)
  end
  if count + #UNITS + 1 > 127 then return nil, "too many buttons" end
  local n = memory.read(mn.npages, 6)
  if n == nil or n:sub(1, 2) ~= unhex("41b8") then return nil, string.format("page count at %x", mn.npages) end
  local npages = num(n, 3)
  if npages < 7 or npages > 15 then return nil, "page count " .. npages end
  local r = { count = count, npages = npages, buttons = memory.read(table_at, count * 16), pages = {} }
  for k, p in ipairs(mn.pages) do
    local t = lea_target(p.va, "488d15")
    if not t then return nil, string.format("page table lea at %x", p.va) end
    local data = memory.read(t, npages * PSTRIDE)
    local base, found = DATA_PAGE * PSTRIDE, nil
    if num(data, base + 1) ~= 7 then return nil, "the Data page is not where it was" end
    for slot = 0, 9 do
      if num(data, base + 5 + 4 * slot) == WORLD_BTN then found = slot end
    end
    if not found then return nil, "no National Ranking button on the Data page" end
    r.pages[k] = { data = data, at = base + 4 + 4 * found }
  end
  return r
end

-- FIFA members only (modules/fl26natrank.txt, tools/fl27_natconfed.py): the world's confed line
-- also puts No-FIFA territories under the AFC
local function read_confed(ctx)
  local sep = string.char(92)
  local path = ctx.sider_dir:gsub("[/" .. sep .. "]+$", "") .. sep .. "modules" .. sep .. "fl26natrank.txt"
  local f = io.open(path, "r")
  if not f then return nil, "no fl26natrank.txt (tools/fl27_natconfed.py)" end
  local map, n = {}, 0
  for line in f:lines() do
    local cf = line:match("^%s*natconfed%s+([%d:,]+)")
    if cf then
      for c, k in cf:gmatch("(%d+):(%d+)") do
        c, k = tonumber(c), tonumber(k)
        if c < 512 and k < 256 then map[c] = k; n = n + 1 end
      end
    end
  end
  f:close()
  if n == 0 then return nil, "fl26natrank.txt has no natconfed line" end
  return map, n
end

local function alloc()
  ffi.cdef([[ void* fl26natrank_VirtualAlloc(void*, size_t, uint32_t, uint32_t) asm("VirtualAlloc"); ]])
  local prefs = {}
  for k = 0, 47 do prefs[#prefs + 1] = 0x13a000000 - k * 0x100000 end
  for k = 0, 47 do prefs[#prefs + 1] = 0x154000000 + k * 0x100000 end
  for _, pref in ipairs(prefs) do
    local p = ffi.C.fl26natrank_VirtualAlloc(ffi.cast("void*", pref), PAGE_SIZE, 0x3000, 0x40)
    if p ~= nil then return tonumber(ffi.cast("uint64_t", p)) end
  end
  return nil
end

function m.init(ctx)
  if ffi == nil then log("fl26natrank: global ffi is nil -- set luajit.ext.enabled = 1"); return end
  local confed, n = read_confed(ctx)
  if not confed then log("fl26natrank: " .. n .. " -- nothing installed"); return end
  for _, s in ipairs(SITES) do
    local got = memory.read(s.va, #s.old / 2)
    if got ~= unhex(s.old) then
      log(string.format("fl26natrank: %x is %s, expected %s (%s) -- nothing written",
                        s.va, tohex(got), s.old, s.why))
      return
    end
  end
  local menus = {}
  for k, mn in ipairs(MENUS) do
    local r, why = read_menu(mn)
    if not r then log("fl26natrank: " .. mn.name .. " menu: " .. why .. " -- nothing written"); return end
    menus[k] = r
  end
  local call = memory.read(REG_CALL, 5)
  if call == nil or call:byte(1) ~= 0xe8 then log("fl26natrank: screen registration call moved -- nothing written"); return end
  local prev_reg = REG_CALL + 5 + signed(num(call, 2))
  local old_world = memory.read(WORLD_FACTORY, 8)
  local cave = alloc()
  if not cave then log("fl26natrank: no page for the stubs -- nothing written"); return end

  local page = ffi.cast("uint8_t*", cave)
  ffi.fill(page, PAGE_SIZE, 0)
  local function put(at, bytes) ffi.copy(page + at, bytes, #bytes) end
  for c, k in pairs(confed) do page[TABLE + c] = k end
  put(CODE, unhex((CAVE_HEX:gsub(CLUB_RENUM_BACK, NAT_RENUM_BACK))))
  -- title: mov eax,[rip -> page+0] then the shared tail
  put(TITLE, unhex("8b05") .. rel32(cave + TITLE + 6, cave) .. unhex(TITLE_CODE))
  for _, u in ipairs(UNITS) do put(TITLE_TAB + 4 * u.confed, u32(0x1a0000 + u.title)) end
  -- the world list: mode 0, then whatever factory it had
  put(F_WORLD, unhex("c705") .. rel32(cave + F_WORLD + 10, cave) .. u32(0) .. unhex("ff2500000000") .. old_world)

  local entries = {}
  for k, u in ipairs(UNITS) do
    local at = UNIT_AT + 0x100 * (k - 1)       -- entry +0, factory +0x40, path +0x60, class +0x90, button +0xc0
    put(at + 0x40, unhex("c705") .. rel32(cave + at + 0x4a, cave) .. u32(u.confed)
                   .. unhex("ff2500000000") .. u64(NAT_SCREEN))
    put(at + 0x60, "Common/CmnNationalRanking" .. u.key)
    put(at + 0x90, "RankingTeam::CreateObjectNat" .. u.key)
    put(at + 0xc0, "natrank" .. u.key:lower())
    put(at, u64(cave + at + 0x40) .. u64(cave + at + 0x90) .. u64(cave + at + 0x60) .. u64(1) .. u64(0))
    entries[k] = cave + at
    u.name_at = cave + at + 0xc0
  end

  -- registration: the call that was there, then our six screens
  local reg = unhex("4883ec2848b8") .. u64(prev_reg) .. unhex("ffd0")
  for _, e in ipairs(entries) do
    reg = reg .. unhex("48b9") .. u64(e) .. unhex("48b8") .. u64(REGISTER) .. unhex("ffd0")
  end
  put(REG, reg .. unhex("4883c428c3"))

  local function button(id, text, name)
    return u32(id) .. string.char(text % 256, math.floor(text / 256), 0x1a, 0) .. u64(name)
  end
  local writes = {}
  local function plan(va, bytes) writes[#writes + 1] = { va, bytes } end
  local function plan_rel(va, opcode, len, target)
    local r = rel32(va + len, target)
    if not r then return false end
    plan(va, opcode .. r)
    return true
  end
  local ok = true
  for k, mn in ipairs(MENUS) do
    local r = menus[k]
    local btns = r.buttons .. button(CAT, CAT_TEXT, 0)
    for _, u in ipairs(UNITS) do btns = btns .. button(u.id, u.text, u.name_at) end
    put(mn.btn, btns)
    for _, s in ipairs(mn.leas) do ok = plan_rel(s.va, unhex(s.op), 7, cave + mn.btn) and ok end
    for _, s in ipairs(mn.counts) do plan(s.va, unhex(s.op) .. string.char(r.count + #UNITS + 1)) end
    local sub = u32(CAT) .. u32(WORLD_BTN)
    for _, u in ipairs(UNITS) do sub = sub .. u32(u.id) end
    sub = sub .. string.rep("\0", PSTRIDE - #sub)
    for j, p in ipairs(mn.pages) do
      local old = r.pages[j]
      local data = old.data:sub(1, old.at) .. u32(CAT) .. old.data:sub(old.at + 5)
      put(p.at, data .. sub)
      ok = plan_rel(p.va, unhex("488d15"), 7, cave + p.at) and ok
    end
    plan(mn.npages, unhex("41b8") .. u32(r.npages + 1))
  end
  ok = plan_rel(0x140b109d1, "\232", 5, cave + FILTER) and ok
  local j_renum, j_count = rel32(0x140b10a0e + 5, cave + RENUM), rel32(0x140b10a6c + 5, cave + COUNT)
  local j_title, j_reg = rel32(0x140b1095a + 5, cave + TITLE), rel32(REG_CALL + 5, cave + REG)
  if not (ok and j_renum and j_count and j_title and j_reg) then
    log(string.format("fl26natrank: page 0x%x is out of jump range -- nothing written", cave))
    return
  end
  plan(0x140b10a0e, "\233" .. j_renum)
  plan(0x140b10a4a, unhex("7612"))                      -- jbe 0x140b10a5e: next row
  plan(0x140b10a6c, "\233" .. j_count .. "\144\144")
  plan(0x140b1095a, "\232" .. j_title)
  plan(WORLD_FACTORY, u64(cave + F_WORLD))

  for _, w in ipairs(writes) do memory.write(w[1], w[2]) end
  if memory.read(REG_DONE, 1) == "\0" then
    memory.write(REG_CALL, "\232" .. j_reg)
  else
    local register = ffi.cast("void (*)(void*)", REGISTER)
    for _, e in ipairs(entries) do register(ffi.cast("void*", e)) end
  end
  log(string.format("fl26natrank: National Ranking by confederation in %d menus; stubs at 0x%x, %d countries",
                    #MENUS, cave, n))
end

return m
