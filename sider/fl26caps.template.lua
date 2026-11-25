--[[
fl26caps -- runtime patch applier for the FL26 array-capacity work.

GENERATED FILE. Do not edit: it is produced by tools/patchset.py from patches/<set>.json
and sider/fl26caps.template.lua. Editing it by hand loses the guarantee that every byte
below came from disassembling the instruction at that address.

Set:     --[[SET]]
Summary: --[[SUMMARY]]
Caps:    --[[CAPS]]

What it does, and the one rule it follows: read every target address first and compare it
against the bytes the generator saw in the exe; only if all of them match does it write
anything. A half-applied layout is worse than no patch at all, so a single mismatch aborts
the whole set and the game runs unmodified.

Sider's Lua sandbox does not provide `pcall` -- no shipped module uses it, and the first
version of this file died on it at startup, before writing anything. So nothing here is
wrapped: the verify pass only reads, and it runs to completion before the write pass
begins. If a call does fail, Sider logs the error and does not activate the module, which
during the verify pass simply means the game runs unmodified.

Install:
  1. copy this file to <game>\SiderAddons\modules\fl26caps.lua
  2. add to sider.ini, in the [modules] list:   lua.module = "fl26caps.lua"
  3. start the game and read sider.log -- it says exactly what happened

The exe has no ASLR (DllCharacteristics 0x8120), so the addresses are absolute and stable.
The applier checks that anyway by verifying the bytes.
--]]

local m = {}

local patches = {
--[[PATCHES]]
}

-- Pages outside the exe that some patches above write to (the fixture-date stub lives on
-- one since 0.1.7: the zero padding at the end of .trace, where it used to be, is where
-- other people's mods put their hooks too). Reserved before the verify pass, so a page we
-- could not get shows up there as a mismatch and nothing is written.
local PAGES = { --[[PAGES]] }

-- Many sites of a set hold the same bytes (the same cmp or lea grown the same way), so a literal
-- is turned into bytes once per init and looked up after that (Football4Life, 24.11.2026).
local function unhex(s, seen)
  local bytes = seen and seen[s]
  if bytes then return bytes end
  local out = {}
  for i = 1, #s, 2 do
    out[#out + 1] = string.char(tonumber(string.sub(s, i, i + 1), 16))
  end
  bytes = table.concat(out)
  if seen then seen[s] = bytes end
  return bytes
end

local function tohex(s)
  if s == nil then return "nil" end
  local out = {}
  for i = 1, #s do
    out[#out + 1] = string.format("%02x", string.byte(s, i))
  end
  return table.concat(out)
end

local function reserve(page)
  if ffi == nil then
    log("fl26caps: global ffi is nil -- set luajit.ext.enabled = 1 in sider.ini")
    return false
  end
  if not m.cdef then
    -- a name of our own: another module may already have declared VirtualAlloc, and
    -- declaring it twice is an error
    ffi.cdef([[ void* fl26caps_VirtualAlloc(void*, size_t, uint32_t, uint32_t) asm("VirtualAlloc"); ]])
    m.cdef = true
  end
  local function try(kind)
    local p = ffi.C.fl26caps_VirtualAlloc(ffi.cast("void*", page), 0x1000, kind, 0x40)
    return p ~= nil and tonumber(ffi.cast("uint64_t", p)) or 0
  end
  -- MEM_COMMIT|MEM_RESERVE, PAGE_EXECUTE_READWRITE; MEM_COMMIT alone if the page was
  -- already reserved (fl26cave.lua from an older install does that)
  local got = try(0x3000)
  if got ~= page then got = try(0x1000) end
  if got ~= page then
    log(string.format("fl26caps: could not get the page at 0x%x (got 0x%x)", page, got))
    return false
  end
  log(string.format("fl26caps: page 0x%x..0x%x ready", page, page + 0x1000))
  return true
end

-- The write pass logs its first site, every LOG_EVERY-th, its last and every failure: one line
-- per site was ~8000 lines of sider.log at every start of FL 2027 (Football4Life, 24.11.2026).
-- 1 = every site, for looking into one. Mod Studio's check takes the sites the caps set wrote
-- from its patch list (leaguebuilder.caps_writes), not from these lines; the small sets made from
-- this template (mkslots.py, mkslot7.py) keep LOG_EVERY = 1.
local LOG_EVERY = 256
local applied = false   -- every site written and read back by an init of this Lua state

function m.init(ctx)
  local n = #patches
  local seen = {}       -- unhex's bytes of this init, let go when it returns
  if applied then
    -- an init again in the same game: the bytes are ours already, so pass 1 would find every
    -- site "changed" and refuse. Only check that they still are.
    local intact = true
    for i = 1, n do
      local p = patches[i]
      local new = unhex(p.new, seen)
      if memory.read(p.va, #new) ~= new then intact = false; break end
    end
    if intact then
      log(string.format("fl26caps: all %d patches already applied -- verified, nothing written", n))
      return
    end
  end
  for _, page in ipairs(PAGES) do
    if not reserve(page) then
      log("fl26caps: ABORTED before verifying. Nothing was written; the game is unmodified.")
      return
    end
  end
  log(string.format("fl26caps: set '%s', %d patches, verifying", "--[[SET]]", n))

  -- pass 1: read only. Nothing is written until every single site has been confirmed.
  local bad = 0
  for i = 1, n do
    local p = patches[i]
    local want = unhex(p.old, seen)
    local cur = memory.read(p.va, #want)
    if cur ~= want then
      log(string.format("fl26caps: MISMATCH at 0x%x: found %s, expected %s  [%s]",
                        p.va, tohex(cur), p.old, p.why))
      bad = bad + 1
    end
  end
  if bad > 0 then
    log(string.format("fl26caps: ABORTED, %d of %d sites did not match. "
                      .. "Nothing was written; the game is unmodified. "
                      .. "This usually means the exe is a different build than the one "
                      .. "the patch set was generated from.", bad, n))
    return
  end

  -- pass 2: write, then read back, because writing to the code section can silently fail
  -- if the page is not made writable for us. Progress is logged as it goes (LOG_EVERY), so that
  -- if a write throws and Sider stops the module, the log still says how far it got.
  local written, failed = 0, 0
  for i = 1, n do
    local p = patches[i]
    local new = unhex(p.new, seen)
    memory.write(p.va, new)
    local back = memory.read(p.va, #new)
    if back == new then
      written = written + 1
      if i == 1 or i == n or i % LOG_EVERY == 0 then
        log(string.format("fl26caps: [%d/%d] 0x%x %s -> %s  %s",
                          i, n, p.va, p.old, p.new, p.why))
      end
    else
      failed = failed + 1
      log(string.format("fl26caps: WRITE FAILED at 0x%x (%s) -- read back %s",
                        p.va, p.why, tohex(back)))
    end
  end

  -- The patch has to land before the game allocates the edit block, and the log proves
  -- that it does: everything above is written during module init, which Sider finishes
  -- before it reports "Sider initialization complete", and the first `read_file::` line
  -- comes thousands of lines later. An earlier version of this file also registered a
  -- livecpk_get_filepath handler to re-read the first site at the first file request. It
  -- worked, but it made Sider log "lua ERROR from module_get_filepath" on every single
  -- file lookup -- 27811 of them in one session -- so it is gone. The ordering was never
  -- in doubt; the check was.

  if failed == 0 then
    applied = true
    log(string.format("fl26caps: applied all %d patches -- %s", written, "--[[SUMMARY]]"))
  else
    log(string.format("fl26caps: PARTIAL: %d written, %d failed. The game is now in an "
                      .. "inconsistent state -- quit and report the addresses above.",
                      written, failed))
  end
end

return m
