--[[
fl26caps -- runtime patch applier (nullguard16 set).

Defensive fix, NOT a capacity patch.  5 bytes rewritten in place, a 38-byte stub on a page this
module allocates at 0x164400000.

Set:     nullguard16
Summary: the day's match loop (0x141333b49..0x141333d7f) no longer simulates a fixture one of whose
         sides is still "to be decided" (team key 0xffffffff): it goes the way the game already
         sends a match it does not play (1 patch at 0x141333ce3 + the stub)

The bug.  FL Testovi 22./23.11.2026, FL 2027 1.1, GigaPack 1.0, Become a Legend with Curico Unido
(Primera B de Chile, cup=68 cupall=1: the game's Copa Chile with the league's clubs in it): on
2.9.2026 Advance ends the game with c0000005 at FL_2027.exe+0x1333485 (dump
FL_2027.exe.21936.dmp, thread 7392).  The stack:

    0x141333b49  the day's match loop: for each of the day's matches
    0x141332dd0  simulate a computer match (0x141331d60 the other branch)
    0x141332f90  build a side's list of scorers' candidates from its line-up (12-byte entries)
    0x141333420  with dl=1 reads five entries of that list without looking whether it has any

The match being simulated (id 68412, Copa Chile round 0x33, 2.9.2026) had home 0xffffffff: the
winner of the tie Curico Unido -- the user's club -- played on 18. and 25.2. (1-0, then 1-0 and
0-2 in extra time) was never written into the next round.  Its round-2 tie (68396/68397, 22.4. and
6.5., against Union Espanola) was left unplayed by the game itself, and the September tie the
winner of that goes to was then simulated with an empty side: no line-up, an empty list, the
null read.  Of the 65464 fixtures in the save that is the only past one with a side still open.

Why April passed and September did not.  The loop asks 0x1414e18f0 for each side's controller
byte (+0x41d of the team; 0xff = the computer).  For a key it cannot find -- 0xffffffff -- it
answers 0, so the loop takes the match for one with a human side and leaves it unplayed, but only
while the byte at +0x17893fc of the game block (lower tail +0x4255b7c with fl26caps) is 0.  When
that byte is set, the match goes to the simulation, empty side and all.

The fix.  The loop's last test before the simulation,

    141333ce3  test sil, sil        ; sil set: leave the match unplayed
    141333ce6  jne  0x141333d4e

becomes a jmp to the stub, which makes the same test and also leaves the match unplayed when
either side's key (match record +0x14 home, +0x18 away) is 0xffffffff, counting those in the
dword at 0x164400040:

    164400000  test sil, sil
    164400003  jne  0x141333d4e                 ; as before
    164400009  cmp  dword [rbx+0x14], -1
    16440000d  je   0x16440001a
    16440000f  cmp  dword [rbx+0x18], -1
    164400013  je   0x16440001a
    164400015  jmp  0x141333ce8                 ; both sides known: simulate, as before
    16440001a  lock inc dword [0x164400040]     ; a side to be decided
    164400021  jmp  0x141333d4e                 ; left unplayed, the April way

0x141333d4e is the loop's own "next match" path, the one a played match (bit 30 of +4) and the
sil case take.  rbx is the match record there (0x1414bc990's answer, read at 0x141333cd9).  The
fixture stays unplayed, as the round-2 one did; nothing of the bracket is invented.

What it does not do: it does not find the user's tie's winner.  Why the result of the user's tie
was not carried into the next round (the user's club, ids past 65535, extra time) is still open
(B513 in the notes); only the crash is fixed here.

Checked offline (tools/native/test_nullguard16.py): the stub run in an emulator (unicorn) from the
bytes below with both sides known, sil set, home or away 0xffffffff, and the site's old bytes and
its only users checked against the exe.

Install:
  1. copy this file to <game>\SiderAddons\modules\fl26nullguard16.lua
  2. add to sider.ini, in the lua.module list:   lua.module = "fl26nullguard16.lua"
  3. start the game and read sider.log
Mod Studio ships it inside fl26guards.lua.  Needs luajit.ext.enabled = 1 (the page).

The exe has no ASLR (DllCharacteristics 0x8120), so the addresses are absolute and stable.
The applier checks that anyway by verifying the bytes before it writes anything.
--]]

local m = {}

local PAGE = 0x164400000

local patches = {
  {va=0x164400000,
   old="0000000000000000000000000000000000000000000000000000000000000000000000000000",
   new="4084f60f85453df3dc837b14ff740b837b18ff7405e9ce3cf3dcf0ff051f000000e9283df3dc",
   why="stub: the loop's own sil test, then a side 0xffffffff -> unplayed (counted at 0x164400040)"},
  {va=0x141333ce3,
   old="4084f67566",
   new="e918c30c23",
   why="day's match loop 0x141333b49: the last test before the simulation -> the stub at 0x164400000"},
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
    log("fl26caps: nullguard16: global ffi is nil -- set luajit.ext.enabled = 1 in sider.ini")
    return false
  end
  if not m.cdef then
    -- a name of our own: another module may already have declared VirtualAlloc
    ffi.cdef([[ void* fl26ng16_VirtualAlloc(void*, size_t, uint32_t, uint32_t) asm("VirtualAlloc"); ]])
    m.cdef = true
  end
  local function try(kind)
    local p = ffi.C.fl26ng16_VirtualAlloc(ffi.cast("void*", page), 0x1000, kind, 0x40)
    return p ~= nil and tonumber(ffi.cast("uint64_t", p)) or 0
  end
  local got = try(0x3000)
  if got ~= page then got = try(0x1000) end
  if got ~= page then
    log(string.format("fl26caps: nullguard16: could not get the page at 0x%x (got 0x%x)", page, got))
    return false
  end
  return true
end

function m.init(ctx)
  local n = #patches
  log(string.format("fl26caps: set '%s', %d patches, verifying", "nullguard16", n))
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
                      "nullguard16: a match with a side still to be decided is left unplayed, not simulated (0x141333ce3)"))
  else
    log(string.format("fl26caps: PARTIAL: %d written, %d failed. The game is now in an "
                      .. "inconsistent state -- quit and report the addresses above.",
                      written, failed))
  end
end

return m
