--[[
fl26caps -- runtime patch applier (nullguard19 set).

Defensive fix, NOT a capacity patch.  One block of 52 bytes rewritten in place; no trampoline, no
cave, no spare bytes anywhere else.

Set:     nullguard19
Summary: the second team-condition step of a Master League day (0x140fb3d40, the function right
         after nullguard18's 0x140fb3a80) leaves a team with an empty player list alone instead of
         dividing by its player count 0 (1 patch, 52 bytes at 0x140fb3d87)

The bug.  luiggi223 again (02.12.2026, FL 2027 1.2, his world and save, ModStudio candidate k050l
with nullguard18): Skip Match on day 223, then Next on the Libertadores round of 16 screen ends the
game with c0000094 (integer divide by zero) at FL_2027.exe+0xfb3def.  nullguard18 kept the first
step (0x140fb3a80) from its division; the step after it does the same sum for the same empty team
(the record with the empty-team id 0x3ffff that three players of the career name as their club):

    140fb3d87  mov  rbp, [rbx+0x10]
    140fb3d8b  sub  rbp, [rbx+8]
    140fb3d8f  sar  rbp, 5                 ; n, the players in the list (32-byte entries)
    140fb3d93  cmp  ebp, 0x23
    140fb3d96  ja   0x140fb3e63            ; more than 35: leave (0 is not caught)
    140fb3d9c  xor  ecx, ecx
    140fb3d9e  mov  [rsp+0x68], rdi        ; rdi kept in the caller's home space
    140fb3da3  mov  rdi, [rbx+0x10]
    140fb3da7  xor  eax, eax
    140fb3da9  mov  rbx, [rbx+8]
    140fb3dad  mov  [rsp+0x28], ecx
    140fb3db1  mov  [rsp+0x2c], rax
    140fb3db6  cmp  rbx, rdi
    140fb3db9  je   0x140fb3ddd            ; empty: rdi back, then on to the division
    ...
    140fb3de4  imul eax, ecx, 0x64
    140fb3def  div  ebp                    ; count * 100 / n, n = 0  (and again at 0x140fb3e17, 0x140fb3e3f)

The fix.  The block 0x140fb3d87..0x140fb3dbb is written again with the same work in the same order,
except that the bound check is 1..35 instead of 0..35, so an empty list leaves through 0x140fb3e63
(the step's own way out for a list of more than 35, before rdi is touched) and the cmp/je, which
can no longer be taken, is gone:

    mov rbp,[rbx+0x10] ; sub rbp,[rbx+8] ; sar rbp,5
    lea eax,[rbp-1] ; cmp eax,0x22 ; ja 0x140fb3e63        ; n - 1 above 34 (unsigned): n = 0 or n > 35
    xor ecx,ecx ; mov [rsp+0x68],rdi ; mov rdi,[rbx+0x10] ; xor eax,eax ; mov rbx,[rbx+8]
    mov [rsp+0x28],ecx ; mov [rsp+0x2c],rax ; nop (2 bytes)  -> the loop at 0x140fb3dc0 as before

eax is set again (xor eax,eax) before anything reads it.  A list of 1..35 players runs exactly as
before; nothing is set for the empty team, which has no player to act on.  The other functions of
the exe with the same "sar 5 / cmp 0x23" bound (0x140fb38b0, 0x140fb3ec4) divide by nothing.

Checked offline (tools/native/test_nullguard19.py): the block runs in an emulator (unicorn) against
the exe's own bytes for 0, 3, 35 and 36 players (patched and not), with rdi, the home slot and the
zeroed counters compared, and no jump of the exe lands inside the rewritten bytes.

Install:
  1. copy this file to <game>\SiderAddons\modules\fl26nullguard19.lua
  2. add to sider.ini, in the lua.module list:   lua.module = "fl26nullguard19.lua"
  3. start the game and read sider.log
Mod Studio ships it inside fl26guards.lua.  FL 2026 has other bytes there: it logs a mismatch and
writes nothing.

The exe has no ASLR (DllCharacteristics 0x8120), so the addresses are absolute and stable.
The applier checks that anyway by verifying the bytes before it writes anything.
--]]

local m = {}

local patches = {
  {va=0x140fb3d87,
   old="488b6b10482b6b0848c1fd0583fd230f87c700000033c948897c2468488b7b1033c0488b5b08894c2428488944242c483bdf7422",
   new="488b6b10482b6b0848c1fd058d45ff83f8220f87c400000033c948897c2468488b7b1033c0488b5b08894c2428488944242c6690",
   why="second team condition step (0x140fb3d40): an empty player list leaves at 0x140fb3e63 like one of more than 35, not divided by 0 at 0x140fb3def"},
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
  log(string.format("fl26caps: set '%s', %d patches, verifying", "nullguard19", n))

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
                      "nullguard19: a team with an empty player list is left out of the second team-condition step, not divided by 0 (0x140fb3d87)"))
  else
    log(string.format("fl26caps: PARTIAL: %d written, %d failed. The game is now in an "
                      .. "inconsistent state -- quit and report the addresses above.",
                      written, failed))
  end
end

return m
