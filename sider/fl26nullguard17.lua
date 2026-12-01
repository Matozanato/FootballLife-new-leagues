--[[
fl26caps -- runtime patch applier (nullguard17 set).

Defensive fix, NOT a capacity patch.  5 bytes rewritten in place, a 24-byte stub on a page this
module allocates at 0x164500000.

Set:     nullguard17
Summary: a new Master League with "ML Players" no longer picks a random player from an empty list
         of the user's club (0x14132a8c6): with nothing to pick it goes the way Real Players goes
         (1 patch at 0x14132a8c6 + the stub)

The bug.  B531 (yongmiss 27.11.2026, FL 2027 1.2, GigaPack): Master League > new career > Choose
Squad Type = ML Players > any club > OK ends the game with c0000005 at FL_2027.exe+0x132a8fe.
0x141329ef0 (called only while a career is created, from 0x1412695b0) takes, for the user's club
when the byte at +0x17893f4 of the game block is 0 (ML Players), the club's players whose +0x150
is 0 into a list and then lowers attribute 0x2d of randomly picked ones:

    14132a8c6  xor  ebx, ebx
    14132a8c8  sub  r12, r13          ; r13 the list's first entry, r12 its end
    14132a8cb  sar  r12, 3            ; the number of entries
    14132a8d0  ...  0x1415149e0       ; a random index below that number (0 for an empty list)
    14132a8fe  mov  rcx, [r13+rdi*8]  ; read before the loop's bound is tested

The loop body runs before its bound is tested, so an empty list is read at [null]. The full dumps
of the rig (01.12., k050j/B531) show the user's club with no players at all: the Master League's
default players never reached it (fl26clubs answered slot 72, the ML Default clubs, with a league
of ours; fixed there). This guard is the second line: whatever leaves the list empty, the game
does not crash on it.

The fix.  The first 5 bytes become a jmp to the stub, which does what they did and leaves the block
when the list is empty, counting that in the dword at 0x164500040:

    164500000  xor  ebx, ebx
    164500002  sub  r12, r13
    164500005  je   0x16450000c              ; empty: nothing to pick
    164500007  jmp  0x14132a8cb             ; as before
    16450000c  lock inc dword [0x164500040]
    164500013  jmp  0x14132a995             ; the path Real Players (the byte at +0x17893f4) takes

0x14132a995 is where the jne at 0x14132a8c0 sends Real Players and where the loop goes when it is
done; it clears the list itself.  An empty list only skips the lowering of attribute 0x2d, which
had no player to act on anyway.

Checked offline (tools/native/test_nullguard17.py): the stub run in an emulator (unicorn) with an
empty list (null and not null) and one of three entries, and the site's old bytes, the code around
it and that no rel32 jump lands inside the rewritten bytes against the exe.

Install:
  1. copy this file to <game>\SiderAddons\modules\fl26nullguard17.lua
  2. add to sider.ini, in the lua.module list:   lua.module = "fl26nullguard17.lua"
  3. start the game and read sider.log
Mod Studio ships it inside fl26guards.lua.  Needs luajit.ext.enabled = 1 (the page).

The exe has no ASLR (DllCharacteristics 0x8120), so the addresses are absolute and stable.
The applier checks that anyway by verifying the bytes before it writes anything.
--]]

local m = {}

local PAGE = 0x164500000

local patches = {
  {va=0x164500000,
   old="000000000000000000000000000000000000000000000000",
   new="33db4d2be57405e9bfa8e2dcf0ff052d000000e97da9e2dc",
   why="stub: the site's own xor/sub, then an empty list -> 0x14132a995 (counted at 0x164500040)"},
  {va=0x14132a8c6,
   old="33db4d2be5",
   new="e935571d23",
   why="ML Players squad (0x141329ef0): the random pick from the user's club list -> the stub at 0x164500000"},
}

local function unhex(s)
  local out = {}
  for i = 1, #s, 2 do
    out[#out + 1] = string.char(tonumber(string.sub(s, i, i + 1), 16))
  end
  return table.concat(out)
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
    log("fl26caps: nullguard17: global ffi is nil -- set luajit.ext.enabled = 1 in sider.ini")
    return false
  end
  if not m.cdef then
    -- a name of our own: another module may already have declared VirtualAlloc
    ffi.cdef([[ void* fl26ng17_VirtualAlloc(void*, size_t, uint32_t, uint32_t) asm("VirtualAlloc"); ]])
    m.cdef = true
  end
  local function try(kind)
    local p = ffi.C.fl26ng17_VirtualAlloc(ffi.cast("void*", page), 0x1000, kind, 0x40)
    return p ~= nil and tonumber(ffi.cast("uint64_t", p)) or 0
  end
  local got = try(0x3000)
  if got ~= page then got = try(0x1000) end
  if got ~= page then
    log(string.format("fl26caps: nullguard17: could not get the page at 0x%x (got 0x%x)", page, got))
    return false
  end
  return true
end

function m.init(ctx)
  local n = #patches
  log(string.format("fl26caps: set '%s', %d patches, verifying", "nullguard17", n))
  if not reserve(PAGE) then
    log("fl26caps: ABORTED before verifying. Nothing was written; the game is unmodified.")
    return
  end

  -- pass 1: read only.  Nothing is written until every site has been confirmed.
  local bad = 0
  for i = 1, n do
    local p = patches[i]
    local want = unhex(p.old)
    local cur = memory.read(p.va, #want)
    if cur ~= want then
      log(string.format("fl26caps: MISMATCH at 0x%x: found %s, expected %s  [%s]",
                        p.va, tohex(cur), p.old, p.why))
      bad = bad + 1
    end
  end
  if bad > 0 then
    log(string.format("fl26caps: ABORTED, %d of %d sites did not match. "
                      .. "Nothing was written; the game is unmodified.", bad, n))
    return
  end

  -- pass 2: write (the stub first, so the jmp never points at an empty page), then read back
  local written, failed = 0, 0
  for i = 1, n do
    local p = patches[i]
    local new = unhex(p.new)
    memory.write(p.va, new)
    local back = memory.read(p.va, #new)
    if back == new then
      written = written + 1
      log(string.format("fl26caps: [%d/%d] 0x%x %s  %s", i, n, p.va, "rewritten", p.why))
    else
      failed = failed + 1
      log(string.format("fl26caps: WRITE FAILED at 0x%x (%s) -- read back %s",
                        p.va, p.why, tohex(back)))
      break
    end
  end

  if failed == 0 then
    log(string.format("fl26caps: applied all %d patches -- %s", written,
                      "nullguard17: an ML Players squad with no player to pick is left as it is, not read at null (0x14132a8c6)"))
  else
    log(string.format("fl26caps: PARTIAL: %d written, %d failed. The game is now in an "
                      .. "inconsistent state -- quit and report the addresses above.",
                      written, failed))
  end
end

return m
