--[[
fl26caps -- runtime patch applier (nullguard20 set).

Defensive fix, NOT a capacity patch.  Two blocks rewritten in place (13 and 17 bytes); no
trampoline, no cave, no spare bytes anywhere else.

Set:     nullguard20
Summary: two steps of a Master League day that look a club up in a competition's list read the
         list's first entry before they ask whether the list is empty; an empty list now goes the
         steps' own "not in the list" way (rank -1) instead of reading address 4 (2 patches)

The bug (B543).  sacul96 (28.11.2026, FL 2027, GigaPack): the game closes after the first Copa do
Brasil match, while the next day loads; Event Viewer: FL_2027.exe+0x12858a8.  lxd8474 (03.12.,
FL 2027 1.2, Bundesliga, "crashes after the final"): FL_2027.exe+0x128764d.  Both are the same
lookup in two functions the day's step 0x14128c850 calls one after the other (0x141285730, then
0x1412874e0).  0x14127d930 fills a list of the clubs of a competition (8-byte entries); for no
competition (0xffff), or one with no club, the list is empty -- begin = end = 0 -- and the code reads
the first entry's rank before it compares begin with end:

    1412858a1  mov  rcx, [rbp+0x30]           ; begin
    1412858a5  mov  r9d, r12d
    1412858a8  mov  r10d, [rcx+4]             ; <- begin 0: access violation at 4
    1412858ac  mov  rbx, [rbp+0x38]           ; end
    1412858b0  cmp  rcx, rbx
    1412858b3  je   0x141285919               ; empty: [rbp-0x80] = -1, "not in the list"

    141287646  mov  rax, [rbp-0x50]           ; begin (the second list)
    14128764a  xor  r9d, r9d
    14128764d  mov  r10d, [rax+4]             ; <- the same read
    141287651  mov  ecx, [rsp+0x50]
    141287655  mov  rdi, [rbp-0x48]           ; end
    141287659  cmp  rax, rdi
    14128765c  je   0x1412876b6               ; empty: ebx = -1, "not in the list"

The fix.  Each block is written again with the same instructions, the read of the first entry
moved after the je: the compare and the jump first, so an empty list takes the je before anything
reads it.  The je's target is the one the game already takes for a list without the club (the loop
ends without a match and falls to the same -1), so nothing new is reached:

    mov rbx,[rbp+0x38] ; cmp rcx,rbx ; je 0x141285919 ; mov r10d,[rcx+4]
    mov ecx,[rsp+0x50] ; mov rdi,[rbp-0x48] ; cmp rax,rdi ; je 0x1412876b6 ; mov r10d,[rax+4]

r10 is read only inside the loop (the first entry's rank, compared with every next one); ecx and
rdi are still set before the je, as the target reads them.  A list with clubs runs exactly as
before.  Whether that one club then plays in no competition the step can find is the game's own
"-1" case, which both steps already handle.

Checked offline (tools/native/test_nullguard20.py): both blocks run in an emulator (unicorn)
against the exe's own bytes, patched and not, for an empty list at 0 (the crash: the old blocks
fault at address 4, the new ones reach the -1 path) and lists of 1 and 5 clubs (same registers at
the loop as the old blocks), and no jump of the exe lands inside the rewritten bytes.

Install:
  1. copy this file to <game>\SiderAddons\modules\fl26nullguard20.lua
  2. add to sider.ini, in the lua.module list:   lua.module = "fl26nullguard20.lua"
  3. start the game and read sider.log
Mod Studio ships it inside fl26guards.lua.  FL 2026 has other bytes there: it logs a mismatch and
writes nothing.

The exe has no ASLR (DllCharacteristics 0x8120), so the addresses are absolute and stable.
The applier checks that anyway by verifying the bytes before it writes anything.
--]]

local m = {}

local patches = {
  {va=0x1412858a8,
   old="448b5104488b5d38483bcb7464",
   new="488b5d38483bcb7468448b5104",
   why="day step 0x141285730: an empty club list of a competition goes to its -1 path before its first entry is read"},
  {va=0x14128764d,
   old="448b50048b4c2450488b7db8483bc77458",
   new="8b4c2450488b7db8483bc7745c448b5004",
   why="day step 0x1412874e0: the same for its second list"},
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
  log(string.format("fl26caps: set '%s', %d patches, verifying", "nullguard20", n))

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
                      "nullguard20: an empty club list of a competition is not read in the day steps 0x141285730 / 0x1412874e0 (B543)"))
  else
    log(string.format("fl26caps: PARTIAL: %d written, %d failed. The game is now in an "
                      .. "inconsistent state -- quit and report the addresses above.",
                      written, failed))
  end
end

return m
