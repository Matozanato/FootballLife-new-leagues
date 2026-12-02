--[[
fl26caps -- runtime patch applier (nullguard18 set).

Defensive fix, NOT a capacity patch.  The 4-byte target of one conditional jump rewritten in place.

Set:     nullguard18
Summary: the team-condition step of a Master League day (offline::mode::Layer4thProcess18, slot 3,
         0x140fb3a80) no longer divides by a team's player count when that count is 0
         (1 patch at 0x140fb3b0c)

The bug.  luiggi223 (02.12.2026, FL 2027 1.2, his own world, a career in its first season):
Continue on day 223 (the Libertadores round of 16, second leg) ends the game with c0000094 (integer
divide by zero) at FL_2027.exe+0xfb3c4c, every time from the same save.  0x140fb3a80 is handed a
context [r12+8] with a team handle and that team's player list (32-byte entries) and works out,
for three thresholds of the team record (+0x64c, +0x652), the share of the list's players:

    140fb3ac3  mov  rsi, [r12+8]          ; the context
    140fb3ac8  mov  rax, [rsi+0x10]
    140fb3acc  sub  rax, [rsi+8]
    140fb3ad0  sar  rax, 5                ; n, the number of players in the list
    140fb3ad4  mov  [rbp-0x30], rax
    140fb3ad8  cmp  eax, 0x23 ; ja 0x140fb3d23   (more than 35: left alone; 0 is not)
    ...
    140fb3b01  mov  r14, [rsi+0x10]
    140fb3b05  mov  rsi, [rsi+8]
    140fb3b09  cmp  rsi, r14
    140fb3b0c  je   0x140fb3bb4           ; empty list: straight to the thresholds
    ...
    140fb3c46  imul eax, [rbx+0x20], 0x64
    140fb3c4a  xor  edx, edx
    140fb3c4c  div  dword [rbp-0x30]      ; count * 100 / n, n = 0

The full dump of the rig (round 5, 02.12.) shows the context's handle 0xffffc2a9: slot 681 of the
game's team table holds a record with the game's own empty-team id 0x3ffff (no name, no data), and
three players of the career (107061 Cristiano da Silva, 91905 Adrian Damasiewicz, 182800 Tristan
Himes; in the world as built at Sporting Cristal, Jagiellonia and Orlando City) name it as their
club.  The game queues the club of those players for the step (0x140f9add0), finds no context
for it and makes a new one (0x140f2b670) with an empty list, so n is 0.  How the three got there is
open; this guard is the line that keeps a career going whatever leaves such a list empty.

The fix.  The je at 0x140fb3b0c, taken exactly when the list is empty (n = 0), now goes to
0x140fb3ca8 instead of 0x140fb3bb4: the way the step leaves when no threshold is crossed (it frees
the work tree in rdi = [rbp-0x20] and returns).  An empty list never reaches the division; a list
with players runs as before.  Nothing is set for the empty team, which has no player to act on.

    old  0f 84 a2 00 00 00   je 0x140fb3bb4
    new  0f 84 96 01 00 00   je 0x140fb3ca8

Checked offline (tools/native/test_nullguard18.py): the site and the code after it run in an
emulator (unicorn) with an empty list and one of three players, against the exe's own bytes, and
the site's old bytes, the code around it and that no jump lands inside the rewritten bytes.

Install:
  1. copy this file to <game>\SiderAddons\modules\fl26nullguard18.lua
  2. add to sider.ini, in the lua.module list:   lua.module = "fl26nullguard18.lua"
  3. start the game and read sider.log
Mod Studio ships it inside fl26guards.lua.  FL 2026 has other bytes there: it logs a mismatch and
writes nothing.

The exe has no ASLR (DllCharacteristics 0x8120), so the addresses are absolute and stable.
The applier checks that anyway by verifying the bytes before it writes anything.
--]]

local m = {}

local patches = {
  {va=0x140fb3b0c,
   old="0f84a2000000",
   new="0f8496010000",
   why="Layer4thProcess18 team condition (0x140fb3a80): an empty player list leaves the step (0x140fb3ca8), not divided by 0 at 0x140fb3c4c"},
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

function m.init(ctx)
  local n = #patches
  log(string.format("fl26caps: set '%s', %d patches, verifying", "nullguard18", n))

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

  -- pass 2: write, then read back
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
                      "nullguard18: a team with an empty player list is left out of the day's team-condition step, not divided by 0 (0x140fb3b0c)"))
  else
    log(string.format("fl26caps: PARTIAL: %d written, %d failed. The game is now in an "
                      .. "inconsistent state -- quit and report the addresses above.",
                      written, failed))
  end
end

return m
