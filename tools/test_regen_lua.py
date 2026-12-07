r"""python tools/test_regen_lua.py

sider/fl26regen.lua run in LuaJIT (lupa), with ffi and the DLL's exports as Lua stand-ins: what
its file rewrite answers for a new player of the world, a regen and anyone else, and the timing
added for the Game Plan lag (21.11., ticket 1573478092771434706): a faces pass or a portrait
lookup of 20 ms or more is written into sider.log as "fl26regen: slow: ...", a quick one is not,
and a pass the DLL skipped (-1, too soon after the last) is not timed. The overlay and the F10
report count the new players' portraits sent to a pack portrait.

Skipped (exit 0, says so) when lupa is not installed.
"""
import os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(os.path.dirname(HERE), "sider", "fl26regen.lua")
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


try:
    import lupa.luajit21 as engine          # Sider runs LuaJIT
except ImportError:
    print("test_regen_lua: SKIPPED (no lupa with LuaJIT 2.1: pip install lupa)")
    sys.exit(0)

FAKE = r"""
FAKE = { now = 0, pass_ms = 0, pass_ret = 100, faces_called = 0, is = {}, face = {}, nnew = 0 }
LOG, REG = {}, {}
function log(s) LOG[#LOG + 1] = s end
local procs = {
  fl26_regen_install = function(base, flags) return FAKE.status or 0 end,
  fl26_regen_log = function(buf, n) return 0 end,
  fl26_regen_stats = function(t) for i = 0, 7 do t[i] = 0 end end,
  fl26_regen_is = function(id) return FAKE.is[id] or 0 end,
  fl26_regen_faces_load = function(p) return 32760 end,
  fl26_regen_face = function(id) return FAKE.face[id] or -1 end,
  fl26_regen_faces = function()
    FAKE.faces_called = FAKE.faces_called + 1
    FAKE.now = FAKE.now + FAKE.pass_ms
    return FAKE.pass_ret
  end,
  fl26_regen_new = function(lo, hi, keep) FAKE.nnew = FAKE.nnew + 1; return FAKE.nnew end,
  fl26_regen_copy = function(a, b) return 0 end,
  fl26_regen_capture_watch = function(p, a) return FAKE.capture_watch or 0 end,
  fl26_regen_capture_id = function() return FAKE.cap_id or 0 end,
  fl26_regen_capture_face = function() return FAKE.cap_face or -1 end,
}
ffi = {
  cdef = function() end,
  C = {
    fl26regen_MultiByteToWideChar = function() return 0 end,
    fl26regen_WideCharToMultiByte = function() return 0 end,
    LoadLibraryA = function(p) FAKE.dll = p; return "h" end,
    GetProcAddress = function(h, name) return procs[name] end,
    GetModuleHandleA = function() return 0 end,
    GetLastError = function() return 0 end,
    fl26regen_QueryPerformanceFrequency = function(p) p[0] = 1000000; return 1 end,
    fl26regen_QueryPerformanceCounter = function(p) p[0] = FAKE.now * 1000; return 1 end,
  },
  cast = function(t, p) return p end,
  new = function(t) return { [0] = 0 } end,
  string = function(buf, n) return "" end,
}
"""

sider = tempfile.mkdtemp()
os.makedirs(os.path.join(sider, "modules"))
with open(os.path.join(sider, "modules", "fl26world.txt"), "w", encoding="utf-8") as f:
    f.write("newfaces 100-200\n")
regen = os.path.join(
    sider, "livecpk", "FL26 Regen Faces", "common", "render", "symbol", "player", "regen"
)
os.makedirs(regen)
for name in ("78.dds", "12.dds", "regen.dds"):
    with open(os.path.join(regen, name), "wb") as f:
        f.write(b"DDS ")

lua = engine.LuaRuntime()
lua.execute(FAKE)
src = open(SRC, encoding="utf-8").read()
m = lua.eval("function(src) local f, e = loadstring(src, 'fl26regen.lua'); if not f then error(e) end; return f() end")(src)
G = lua.globals()
ctx = lua.eval("function(dir) return { sider_dir = dir, register = function(ev, fn) REG[ev] = fn end } end")(sider + "\\")
m.init(ctx)
logs = lambda: [G.LOG[i] for i in range(1, len(G.LOG) + 1)]
ok("init: the DLL from modules, the pack, live", G.FAKE.dll.endswith("modules\\fl26regen.dll")
   and any("face pack loaded, 32760 faces" in l for l in logs()) and any("live" in l for l in logs()))
ok("init: rewrite, make_key and get_filepath registered",
   G.REG["livecpk_rewrite"] is not None and G.REG["livecpk_make_key"] is not None
   and G.REG["livecpk_get_filepath"] is not None)
ok("init: the world file's newfaces read", G.FAKE.nnew == 1 and any("101 new players" in l for l in logs()))

PORT = "common\\render\\symbol\\player\\%d.dds"
FACE = "Asset\\model\\character\\face\\real\\%d\\face_high.fmdl"
G.FAKE.face[150] = 78
key = m.make_key(None, PORT % 150)
ok("a new player with a pack face: make_key returns the stable synthetic portrait key",
   key == "fl26regen\\portrait\\78.dds" and m.rewrite(None, PORT % 150) is None)
ok("the synthetic key resolves to the pack portrait",
   m.get_filepath(None, PORT % 150, key) == os.path.join(regen, "78.dds"))
ok("a new player's 3D face request is left alone", m.rewrite(None, FACE % 150) is None)
ok("a new player without a pack portrait (-1): key and rewrite leave him alone",
   m.make_key(None, PORT % 151) is None and m.rewrite(None, PORT % 151) is None)
ok("other files: make_key, rewrite and get_filepath leave them alone",
   m.make_key(None, "common\\etc\\x.bin") is None
   and m.rewrite(None, "common\\etc\\x.bin") is None
   and m.get_filepath(None, "common\\etc\\x.bin", "other\\key") is None)
G.FAKE.face[198] = 78
G.FAKE.face[199] = 80
shared = m.make_key(None, PORT % 198)
missing = m.make_key(None, PORT % 199)
ok("players sharing a destination share its stable synthetic key",
   shared == "fl26regen\\portrait\\78.dds")
ok("a missing portrait asset returns no path and leaves the request to the game",
   missing == "fl26regen\\portrait\\80.dds"
   and m.rewrite(None, PORT % 199) is None
   and m.get_filepath(None, PORT % 199, missing) is None)
with open(os.path.join(regen, "80.dds"), "wb") as f:
    f.write(b"DDS ")
ok("the resolver keeps no negative cache after the asset appears",
   m.get_filepath(None, PORT % 199, missing) == os.path.join(regen, "80.dds"))
ok("malformed and wrong-filename synthetic keys are refused",
   m.get_filepath(None, PORT % 150, "fl26regen\\portrait\\bad.dds") is None
   and m.get_filepath(None, "common\\etc\\x.bin", key) is None)
G.FAKE["is"][7] = 1
G.FAKE.face[7] = 12
ok("a regen's face: hidden (face\\real\\regen\\)",
   m.rewrite(None, FACE % 7) == "Asset\\model\\character\\face\\real\\regen\\face_high.fmdl")
key = m.make_key(None, PORT % 7)
ok("a regen's portrait: his pack face's through the synthetic key",
   key == "fl26regen\\portrait\\12.dds" and m.rewrite(None, PORT % 7) is None
   and m.get_filepath(None, PORT % 7, key) == os.path.join(regen, "12.dds"))
G.FAKE["is"][8] = 1
key = m.make_key(None, PORT % 8)
ok("a regen without a pack portrait: the regen.dds fallback reaches the existing DDS",
   key == "fl26regen\\portrait\\fallback.dds" and m.rewrite(None, PORT % 8) is None
   and m.get_filepath(None, PORT % 8, key) == os.path.join(regen, "regen.dds"))

def ticks(n):
    for _ in range(n):
        m.make_key(None, "x")

before = len(logs())
G.FAKE.pass_ms = 150
ticks(32)
new = logs()[before:]
ok("every 32 file requests a faces pass", G.FAKE.faces_called == 1)
ok("a pass of 150 ms is logged as slow, with its records",
   any(l.startswith("fl26regen: slow: faces pass (100 records) took 150.0 ms") for l in new))
before = len(logs())
G.FAKE.pass_ms = 5
ticks(32)
ok("a pass of 5 ms is not logged", G.FAKE.faces_called == 2 and not any("slow" in l for l in logs()[before:]))
G.FAKE.pass_ms = 300
G.FAKE.pass_ret = -1
ticks(32)
ok("a pass the DLL skipped (-1) is not timed", G.FAKE.faces_called == 3 and not any("slow" in l for l in logs()[before:]))
G.FAKE.pass_ret = 100
G.FAKE.pass_ms = 50
before = len(logs())
ticks(32 * 30)
slow = [l for l in logs()[before:] if "slow:" in l]
ok("slow calls: the first 20 in all, then every 100th (30 more passes -> 19 more lines)", len(slow) == 19)

text = m.overlay_on(None)
ok("overlay: new players' portraits served from the pack", "new players' portraits served from the pack 3;" in text
   and "calls of 20 ms or more 31" in text)
before = len(logs())
m.key_down(None, 0x79)
ok("F10 report: the same counts in sider.log",
   any("3 portraits of new players served from the pack; 31 call(s) of 20 ms or more" in l
       for l in logs()[before:]))

# install failed: nothing registered, the reason logged
lua2 = engine.LuaRuntime()
lua2.execute(FAKE)
lua2.globals().FAKE.status = 2
m2 = lua2.eval("function(src) return loadstring(src, 'fl26regen.lua')() end")(src)
ctx2 = lua2.eval("function(dir) return { sider_dir = dir, register = function(ev, fn) REG[ev] = fn end } end")(sider + "\\")
m2.init(ctx2)
G2 = lua2.globals()
ok("install FAILED (status 2): logged, nothing registered",
   any("install FAILED (status 2)" in G2.LOG[i] for i in range(1, len(G2.LOG) + 1))
   and G2.REG["livecpk_rewrite"] is None and G2.REG["livecpk_get_filepath"] is None)

capture_sider = tempfile.mkdtemp()
capture_modules = os.path.join(capture_sider, "modules")
os.makedirs(capture_modules)
with open(os.path.join(capture_modules, "fl26world.txt"), "w", encoding="utf-8") as f:
    f.write("newfaces 100-200\nnewfaces3d 201\n")
with open(os.path.join(capture_modules, "fl26regen_capture.txt"), "w", encoding="utf-8") as f:
    f.write("player 160 face 79\n")
capture_regen = os.path.join(
    capture_sider, "livecpk", "FL26 Regen Faces", "common", "render", "symbol", "player", "regen"
)
os.makedirs(capture_regen)
for name in ("78.dds", "79.dds"):
    with open(os.path.join(capture_regen, name), "wb") as f:
        f.write(b"DDS ")
lua4 = engine.LuaRuntime()
lua4.execute(FAKE)
lua4.globals().FAKE.capture_watch = 1
lua4.globals().FAKE.cap_id = 160
lua4.globals().FAKE.cap_face = 79
m4 = lua4.eval("function(src) return loadstring(src, 'fl26regen.lua')() end")(src)
ctx4 = lua4.eval("function(dir) return { sider_dir = dir, register = function(ev, fn) REG[ev] = fn end } end")(capture_sider + "\\")
m4.init(ctx4)
G4 = lua4.globals()
G4.FAKE.face[160] = 78
G4.FAKE.face[161] = 78
G4.FAKE["is"][7] = 1
G4.FAKE.face[7] = 78
key = m4.make_key(None, PORT % 160)
ok("capture mode serves the selected player's capture portrait while keeping the original filename",
   key == "fl26regen\\portrait\\79.dds" and m4.rewrite(None, PORT % 160) is None
   and m4.get_filepath(None, PORT % 160, key) == os.path.join(capture_regen, "79.dds"))
ok("capture mode keeps other players' assignments and skips newfaces3d without a portrait",
   m4.make_key(None, PORT % 161) == "fl26regen\\portrait\\78.dds"
   and m4.make_key(None, PORT % 201) is None)
ok("capture mode hides selected and actual-regen 3D faces",
   m4.rewrite(None, FACE % 160) == "Asset\\model\\character\\face\\real\\regen\\face_high.fmdl"
   and m4.rewrite(None, FACE % 7) == "Asset\\model\\character\\face\\real\\regen\\face_high.fmdl")

# the world file's face lines (Football4Life, 24.11.2026): read once for both lists, and a token is
# taken whole or skipped -- "-7" is not player 7, "12junk" not 12, "15-" not 15, "20-10" no range,
# "12:9bad" does not dress 12 as 9; commas and semicolons separate like spaces; the order stays
sider3 = tempfile.mkdtemp()
os.makedirs(os.path.join(sider3, "modules"))
with open(os.path.join(sider3, "modules", "fl26world.txt"), "w", encoding="utf-8") as f:
    f.write("# fl26world 1\nworld X\nleague 17 slot=2 name=A\n"
            "newfaces 300-310 -7 12junk 15- 20-10 400,401;402 4294967296\n"
            "newfaces3d 500\n"
            "faceapp 12:9bad 600:36912 -3:4 700:40510,701:1\n")
lua3 = engine.LuaRuntime()
lua3.execute(FAKE)
lua3.execute("""
  NEW, COPY, OPENS = {}, {}, 0
  local open = io.open
  io.open = function(p, mode)
    if p:find("fl26world.txt", 1, true) then OPENS = OPENS + 1 end
    return open(p, mode)
  end
""")
G3 = lua3.globals()
G3.FAKE.nnew = 0
lua3.execute("""
  local procs_new = function(lo, hi, keep) NEW[#NEW + 1] = lo .. "-" .. hi .. "/" .. keep; FAKE.nnew = FAKE.nnew + 1; return FAKE.nnew end
  local procs_copy = function(a, b) COPY[#COPY + 1] = a .. ":" .. b; return #COPY end
  local gp = ffi.C.GetProcAddress
  ffi.C.GetProcAddress = function(h, name)
    if name == "fl26_regen_new" then return procs_new end
    if name == "fl26_regen_copy" then return procs_copy end
    return gp(h, name)
  end
""")
m3 = lua3.eval("function(src) return loadstring(src, 'fl26regen.lua')() end")(src)
ctx3 = lua3.eval("function(dir) return { sider_dir = dir, register = function(ev, fn) REG[ev] = fn end } end")(sider3 + "\\")
m3.init(ctx3)
logs3 = [G3.LOG[i] for i in range(1, len(G3.LOG) + 1)]
new3 = [G3.NEW[i] for i in range(1, len(G3.NEW) + 1)]
copy3 = [G3.COPY[i] for i in range(1, len(G3.COPY) + 1)]
ok("face tokens: only whole ids and ascending ranges, in their order (newfaces, then newfaces3d)",
   new3 == ["300-310/0", "400-400/0", "401-401/0", "402-402/0", "500-500/1"])
ok("face tokens: only whole <id>:<id> pairs, in their order", copy3 == ["600:36912", "700:40510", "701:1"])
ok("face tokens: the count of new players is the valid ranges' (15)", any("15 new players" in l for l in logs3))
ok("face tokens: the skipped ones said in one line, with the first",
   any('7 face token(s) of fl26world.txt skipped' in l and '"-7"' in l for l in logs3))
ok("the world file is opened once for both lists", G3.OPENS == 1)

# "poolface <id>:<k>" (mato 22.11.2026, the face by the miniface): each whole pair goes to
# fl26_regen_pick, before the new players are given (the first faces pass already has them); the
# file still opened once; a DLL without fl26_regen_pick (an older module) just skips the lines
def poolface_run(with_pick):
    sider4 = tempfile.mkdtemp()
    os.makedirs(os.path.join(sider4, "modules"))
    with open(os.path.join(sider4, "modules", "fl26world.txt"), "w", encoding="utf-8") as f:
        f.write("# fl26world 1\nworld X\nnewfaces 300-302\n"
                "poolface 300:17 301:32759,302:0 0:5 303:x -4:2 304:-1\n"
                "faceapp 600:36912\n")
    lua4 = engine.LuaRuntime()
    lua4.execute(FAKE)
    lua4.execute("""
      CALLS, OPENS = {}, 0
      local open = io.open
      io.open = function(p, mode)
        if p:find("fl26world.txt", 1, true) then OPENS = OPENS + 1 end
        return open(p, mode)
      end
      local procs_pick = function(id, k) CALLS[#CALLS + 1] = "pick " .. id .. ":" .. k; return #CALLS end
      local procs_new = function(lo, hi, keep) CALLS[#CALLS + 1] = "new " .. lo .. "-" .. hi; return 1 end
      local gp = ffi.C.GetProcAddress
      ffi.C.GetProcAddress = function(h, name)
        if name == "fl26_regen_pick" then return WITH_PICK and procs_pick or nil end
        if name == "fl26_regen_new" then return procs_new end
        return gp(h, name)
      end
    """)
    G4 = lua4.globals()
    G4.WITH_PICK = with_pick
    m4 = lua4.eval("function(src) return loadstring(src, 'fl26regen.lua')() end")(src)
    m4.init(lua4.eval("function(dir) return { sider_dir = dir, register = function(ev, fn) REG[ev] = fn end } end")(sider4 + "\\"))
    return ([G4.CALLS[i] for i in range(1, len(G4.CALLS) + 1)],
            [G4.LOG[i] for i in range(1, len(G4.LOG) + 1)], G4.OPENS)


calls4, logs4, opens4 = poolface_run(True)
ok("poolface: the whole pairs, in their order, before the new players (%s)" % calls4,
   calls4 == ["pick 300:17", "pick 301:32759", "pick 302:0", "new 300-302"])
ok("poolface: id 0, a word or a sign is skipped and said", any('4 face token(s) of fl26world.txt skipped' in l for l in logs4))
ok("poolface: the count logged", any("3 new player(s) wear the pool face named for them" in l for l in logs4))
ok("poolface: the world file opened once", opens4 == 1)
calls5, logs5, _ = poolface_run(False)
ok("poolface with an older DLL (no fl26_regen_pick): the new players as before, no error",
   calls5 == ["new 300-302"] and not any("pool face named" in l for l in logs5))
print("test_regen_lua: ok (%d)" % N)
