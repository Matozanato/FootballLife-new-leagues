r"""python tools/test_nullguard9_retry.py

sider/fl26nullguard9.lua (in fl26guards) run in LuaJIT (lupa) over a stand-in for the game's memory.
Football4Life's red test (24.11.2026): an init that took FL 2027's u32 layout changed the module's
own patch list, so after that init was refused (its trampoline padding taken), an init on FL 2026's
u16 layout in the same Lua state refused bytes that were right. Now each init chooses for itself;
the bytes it writes on either layout are the ones it always wrote (test_nullguard9_fl27.py checks
them against fl26caps.fl27).

Skipped (exit 0, says so) when lupa is not installed.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "sider", "fl26nullguard9.lua")
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


try:
    import lupa.luajit21 as engine
except ImportError:
    print("test_nullguard9_retry: SKIPPED (no lupa with LuaJIT 2.1: pip install lupa)")
    sys.exit(0)

src = open(SRC, encoding="utf-8").read()
TRAMP_VA, SITE_VA = 0x14252e8e0, 0x140cd6a18
tramp = bytes.fromhex(re.search(r'va=0x14252e8e0,\s*old="0+",\s*new="([0-9a-f]+)"', src).group(1))
site_old, site_new = (bytes.fromhex(x) for x in re.search(r'va=0x140cd6a18, old="([0-9a-f]+)",\s*new="([0-9a-f]+)"', src).groups())
wide_site = bytes.fromhex(re.search(r'WIDE_SITE = "([0-9a-f]+)"', src).group(1))
wide_tramp = bytes.fromhex(re.search(r'WIDE_TRAMP = "([0-9a-f]+)"', src).group(1))

FAKE = br"""
MEM, LOG = {}, {}
function log(s) LOG[#LOG + 1] = s end
memory = {
  read = function(va, n)
    local t = {}
    for i = 0, n - 1 do t[#t + 1] = string.char(MEM[va + i] or 0) end
    return table.concat(t)
  end,
  write = function(va, s) for i = 1, #s do MEM[va + i - 1] = s:byte(i) end end,
}
function put(va, s) for i = 1, #s do MEM[va + i - 1] = s:byte(i) end end
"""

lua = engine.LuaRuntime(encoding=None)
lua.execute(FAKE)
m = lua.eval(b"function(src) local f, e = loadstring(src, 'fl26nullguard9.lua'); if not f then error(e) end; return f() end")(src.encode())
G = lua.globals()


def game(site, padding=b"\0" * 32):
    lua.execute(b"MEM, LOG = {}, {}")
    G.put(TRAMP_VA, padding)
    G.put(SITE_VA, site)


def logs():
    return [G.LOG[i].decode() for i in range(1, len(G.LOG) + 1)]


def mem(va, n):
    return G.memory.read(va, n)


# FL 2027, the padding taken by another module: refused, nothing written
game(wide_site, b"\x90" * 32)
m.init(None)
ok("u32 layout, padding taken: ABORTED, nothing written",
   any("ABORTED" in l for l in logs()) and mem(SITE_VA, len(wide_site)) == wide_site)
# then FL 2026's bytes in the same Lua state (the retry Football4Life's test makes)
game(site_old)
m.init(None)
ok("then the u16 layout in the same Lua state: accepted and written (it was refused)",
   any("applied all 2 patches" in l for l in logs()) and not any("MISMATCH" in l for l in logs())
   and mem(TRAMP_VA, len(tramp)) == tramp and mem(SITE_VA, len(site_new)) == site_new)
# and FL 2027's again: its own bytes, not the u16 ones
game(wide_site)
m.init(None)
ok("then the u32 layout again: the u32 trampoline, the same jump",
   any("already u32" in l for l in logs()) and any("applied all 2 patches" in l for l in logs())
   and mem(TRAMP_VA, len(wide_tramp)) == wide_tramp and mem(SITE_VA, len(site_new)) == site_new)
ok("the u32 init logs the dword read in its line", any("mov edx,dword" in l for l in logs()))
game(site_old)
m.init(None)
ok("and the u16 layout after it: the u16 trampoline (movzx), not the u32 one",
   mem(TRAMP_VA, len(tramp)) == tramp and any("movzx edx,word" in l for l in logs()))
# another exe: refused as before
game(b"\xcc" * len(site_old))
m.init(None)
ok("neither layout: ABORTED, nothing written", any("ABORTED" in l for l in logs()) and mem(TRAMP_VA, 32) == b"\0" * 32)
print("test_nullguard9_retry: ok (%d)" % N)
