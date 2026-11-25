r"""python tools/test_caps_log.py

sider/fl26caps.fl27.lua (and fl26caps.lua) run whole in LuaJIT (lupa) over a stand-in for the
game's memory (Football4Life's startup fixes, 24.11.2026, done on our template 25.11.):
  - the write pass logs its first site, every 256th and its last (33 lines for FL 2027's 8042
    sites, not one line each), and every site that fails its read back;
  - every site is still written with its own bytes, and read back;
  - a mismatch still refuses the whole set, nothing written;
  - an init again in the same Lua state finds the bytes it wrote and only checks them (it used to
    read all of them as "changed by someone" and refuse);
  - each distinct literal is decoded once per init (unhex's table).

Skipped (exit 0, says so) when lupa is not installed.
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SIDER = os.path.join(os.path.dirname(HERE), "sider")
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


try:
    import lupa.luajit21 as engine
except ImportError:
    print("test_caps_log: SKIPPED (no lupa with LuaJIT 2.1: pip install lupa)")
    sys.exit(0)

FAKE = r"""
local schar = string.char   -- the stand-ins' own, so the test below counts only the module's
MEM, LOG, WRITES = {}, {}, 0
FAIL_AT = nil          -- a site whose write does not stick
function log(s) LOG[#LOG + 1] = s end
memory = {
  read = function(va, n)
    local t = {}
    for i = 0, n - 1 do t[#t + 1] = schar(MEM[va + i] or 0) end
    return table.concat(t)
  end,
  write = function(va, s)
    WRITES = WRITES + 1
    if va == FAIL_AT then return end
    for i = 1, #s do MEM[va + i - 1] = s:byte(i) end
  end,
}
ffi = {
  cdef = function() end,
  C = { fl26caps_VirtualAlloc = function(p, size, kind, prot) return p end },
  cast = function(t, p) return p end,
}
function load_game(patches)
  -- the exe as the generator saw it: every site holds its old bytes
  MEM = {}
  for _, p in ipairs(patches) do
    for i = 1, #p.old, 2 do MEM[p.va + (i - 1) / 2] = tonumber(p.old:sub(i, i + 1), 16) end
  end
end
"""


def runtime(path):
    lua = engine.LuaRuntime(encoding=None)
    lua.execute(FAKE.encode())
    src = open(path, encoding="utf-8").read()
    # the module's patch list, for the stand-in exe (a copy: the module keeps its own local)
    lua.execute(src[src.index("local patches = {"):src.index("\n}\n", src.index("local patches = {")) + 3]
                .replace("local patches = {", "PATCHES = {", 1).encode())
    m = lua.eval(b"function(src) local f, e = loadstring(src, 'fl26caps.lua'); if not f then error(e) end; return f() end")(src.encode())
    return lua, m


def logs(lua):
    L = lua.globals().LOG
    return [L[i].decode("latin-1") for i in range(1, len(L) + 1)]


for name in ("fl26caps.fl27.lua", "fl26caps.lua"):
    path = os.path.join(SIDER, name)
    text = open(path, encoding="utf-8").read()
    if "LOG_EVERY" not in text:
        print("test_caps_log: %s is not on the log-cut template yet, skipped" % name)
        continue
    lua, m = runtime(path)
    G = lua.globals()
    n = len(G.PATCHES)
    rows = [(G.PATCHES[i].va, bytes.fromhex(G.PATCHES[i].old.decode()), bytes.fromhex(G.PATCHES[i].new.decode()))
            for i in range(1, n + 1)]
    G.load_game(G.PATCHES)
    m.init(None)
    out = logs(lua)
    sites = [l for l in out if re.match(r"fl26caps: \[\d+/\d+\]", l)]
    want = sorted({1, n} | set(range(256, n + 1, 256)))
    ok("%s: %d sites, %d progress lines (first, every 256th, last)" % (name, n, len(want)),
       [int(re.match(r"fl26caps: \[(\d+)/", l).group(1)) for l in sites] == want)
    ok("%s: applied all %d" % (name, n), any(l.startswith("fl26caps: applied all %d patches" % n) for l in out))
    want_mem = {}
    for va, _old, new in rows:
        for k, b in enumerate(new):
            want_mem[va + k] = b
    ok("%s: every site written once, memory holds the new bytes of the set" % name,
       G.WRITES == n and all(G.MEM[a] == b for a, b in want_mem.items()))
    if name == "fl26caps.fl27.lua":
        ok("%s: under 40 lines of sider.log in all (was one per site)" % name, len(out) < 40)

    # an init again in the same Lua state: only checked, nothing written
    before, w0 = len(out), G.WRITES
    m.init(None)
    again = logs(lua)[before:]
    ok("%s: init again -- the bytes are ours, verified, nothing written, no MISMATCH" % name,
       G.WRITES == w0 and any("already applied -- verified" in l for l in again)
       and not any("MISMATCH" in l or "ABORTED" in l for l in again))

    # a fresh game whose one site holds other bytes: refused whole, nothing written
    lua, m = runtime(path)
    G = lua.globals()
    G.load_game(G.PATCHES)
    va = rows[n // 2][0]
    G.MEM[va] = (G.MEM[va] + 1) % 256
    m.init(None)
    out = logs(lua)
    ok("%s: one site changed -- ABORTED, 1 MISMATCH line, nothing written" % name,
       G.WRITES == 0 and sum("MISMATCH" in l for l in out) == 1 and any("ABORTED, 1 of" in l for l in out))

    # a write that does not stick: named on its own line, PARTIAL
    lua, m = runtime(path)
    G = lua.globals()
    G.load_game(G.PATCHES)
    G.FAIL_AT = rows[6][0]
    m.init(None)
    out = logs(lua)
    ok("%s: a failed read back is logged with its address, then PARTIAL" % name,
       any(l.startswith("fl26caps: WRITE FAILED at 0x%x" % G.FAIL_AT) for l in out)
       and any("PARTIAL" in l for l in out))

    # the decode table: as many distinct literals as decodes (counted through string.char calls)
    lua, m = runtime(path)
    G = lua.globals()
    G.load_game(G.PATCHES)
    lua.execute(b"""
      local char = string.char
      CHARS = 0
      string.char = function(...) CHARS = CHARS + 1; return char(...) end
    """)
    m.init(None)
    lits = {x for _va, old, new in rows for x in (old, new)}
    nbytes = sum(len(x) for x in lits)
    ok("%s: each distinct literal decoded once (%d bytes decoded, %d without the table)"
       % (name, nbytes, sum(len(old) + len(new) for _va, old, new in rows)),
       G.CHARS == nbytes)

print("test_caps_log: ok (%d)" % N)
