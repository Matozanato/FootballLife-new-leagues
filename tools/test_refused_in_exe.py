r"""python tools/test_refused_in_exe.py

B145 (Schmiddi 18.10.): fl26nullguard9 ABORTED because FL_2026.exe itself already had a jump at its
spot (another mod's crash fix) -- no module of ours wrote there that game. Mod Studio said "refused
bytes another module had already changed ... Home > Install now", which Install now cannot fix.
Now that case is a warning that names the exe; a spot one of OUR modules wrote first is still the
B80 error (old module / one twice / out of order), and a refused fl26caps is still the exe error.
"""
import os, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from modstudio import checks as C

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


CAPS = "[fl26caps.lua] fl26caps: set 'beta024b9', 900 patches, verifying\n"
NG9 = ("[fl26nullguard9.lua] fl26caps: set 'nullguard9', 2 patches, verifying\n"
       "[fl26nullguard9.lua] fl26caps: MISMATCH at 0x140cd6a18: found 8b542440e9ca7c850190909090, "
       "expected 8b542440488b4c24480fb71491  [redirect]\n"
       "[fl26nullguard9.lua] fl26caps: ABORTED, 1 of 2 sites did not match. Nothing was written.\n")
# an old copy of ours that wrote the same spot earlier in that game
OURS_FIRST = ("[fl26nullguard3.lua] fl26caps: [1/1] 0x140cd6a18 8b542440488b4c24480fb71491 -> "
              "e9c37e85019090909090909090  redirect\n")


def run(text):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "sider.log")
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    C._refused.clear()
    return C.exe_problems(types.SimpleNamespace(log_path=p))


got = run(CAPS + "[fl26caps.lua] fl26caps: [1/900] 0x140001000 00 -> 01  x\n" + NG9)
ok("B145: the exe's own change at the spot is a warning, not Install now",
   len(got) == 1 and got[0][0] == "warn" and "fl26nullguard9.lua" in got[0][2]
   and "another mod" in got[0][2] and "Install now" not in got[0][2])

got = run(CAPS + OURS_FIRST + NG9)
ok("a spot one of our modules wrote first is still the B80 error (Install now)",
   len(got) == 1 and got[0][0] == "err" and "Install now" in got[0][2])

two = NG9.replace("nullguard9", "nullguard8").replace("0x140cd6a18", "0x140001000")
got = run(CAPS + "[fl26caps.lua] fl26caps: [1/900] 0x140000fff 0000 -> 0101  x\n" + NG9 + two)
ok("both at once: the error for ours, the warning for the exe's",
   [g[0] for g in got] == ["err", "warn"] and "fl26nullguard8.lua" in got[0][2]
   and "fl26nullguard9.lua" in got[1][2] and "fl26nullguard9.lua" not in got[0][2])

got = run("[fl26caps.lua] fl26caps: MISMATCH at 0x140001000: found 00, expected 01  [x]\n"
          "[fl26caps.lua] fl26caps: ABORTED, 412 of 900 sites did not match.\n" + NG9)
ok("fl26caps refused: still the 'not the Steam exe' error",
   len(got) == 1 and got[0][0] == "err" and "Steam" in got[0][2])

ok("no ABORTED: nothing", run(CAPS) == [])

# 25.11.2026 (Football4Life's log cut): fl26caps logs its first site, every 256th and its last, so
# the site it wrote under nullguard9's spot is in no "[i/n]" line -- its patch list in the game's
# modules folder says it wrote there: still the B80 error, not the exe's change
def run_with_caps(text, rows):
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "modules"))
    with open(os.path.join(d, "modules", "fl26caps.lua"), "w", encoding="utf-8") as f:
        f.write("local patches = {\n" + "".join(
            '  {va=0x%x, old="%s", new="%s", why="x"},\n' % (va, "00" * k, "01" * k) for va, k in rows) + "}\n")
    p = os.path.join(d, "sider.log")
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    C._refused.clear()
    return C.exe_problems(types.SimpleNamespace(log_path=p))


ROWS = [(0x140001000 + 16 * i, 1) for i in range(899)] + [(0x140cd6a1c, 4)]
QUIET = CAPS + "[fl26caps.lua] fl26caps: [1/900] 0x140001000 00 -> 01  x\n" \
             + "[fl26caps.lua] fl26caps: [900/900] 0x140cd6a1c 00000000 -> 01010101  x\n" \
             + "[fl26caps.lua] fl26caps: applied all 900 patches -- x\n" + NG9
got = run_with_caps(QUIET.replace("[900/900] 0x140cd6a1c", "[900/900] 0x140cd6000"), ROWS)
ok("log cut: a spot fl26caps wrote without a line of its own is still the B80 error (its patch list)",
   len(got) == 1 and got[0][0] == "err" and "Install now" in got[0][2])
got = run_with_caps(QUIET.replace("[900/900] 0x140cd6a1c", "[900/900] 0x140cd6000"), ROWS[:-1])
ok("log cut: a fl26caps.lua of another size than the log's set is not taken for it (the exe's warning)",
   len(got) == 1 and got[0][0] == "warn" and "fl26nullguard9.lua" in got[0][2])
got = run_with_caps(CAPS + "[fl26caps.lua] fl26caps: [1/900] 0x140001000 00 -> 01  x\n" + NG9, ROWS[:-1] + [(0x140009000, 4)])
ok("log cut: fl26caps's list does not cover the spot -- still the exe's warning",
   len(got) == 1 and got[0][0] == "warn")



# the same in the CLI check (leaguebuilder.check, what "Check" prints)
import leaguebuilder as B
g = tempfile.mkdtemp()
open(os.path.join(g, "FL_2026.exe"), "wb").write(b"MZ")
os.makedirs(os.path.join(g, "SiderAddons", "modules"))
with open(os.path.join(g, "SiderAddons", "sider.log"), "w", encoding="utf-8") as f:
    f.write(CAPS + NG9)
said = []
try:
    B.check(g, log=said.append)
except Exception:
    pass
said = "\n".join(said)
ok("check: the exe's own change is said as such, not 'Install now'",
   "already changed at its spot by another mod" in said and "Install now" not in said)

# 21.11. (three FL27 tickets): fl26caps refused 1 of its 7981 sites -- the exe is the right one, a
# DLL of another mod had hooked that spot before sider. Not "use the Steam FL_2026.exe".
HOOKED = ("[fl26caps.lua] fl26caps: MISMATCH at 0x140ea4c58: found ff2500000000, expected 8b87f4cb6e01  [x]\n"
          "[fl26caps.lua] fl26caps: ABORTED, 1 of 7981 sites did not match. Nothing was written; the game is "
          "unmodified. This usually means the exe is a different build\n"
          "[fl26regs600.lua] fl26regs: ABORTED, 0x1414b87dd is 41be2c010000, expected 41bed0070000\n")
d27 = tempfile.mkdtemp()
p27 = os.path.join(d27, "sider.log")
open(p27, "w", encoding="utf-8").write(HOOKED)
C._refused.clear()
got = C.exe_problems(types.SimpleNamespace(log_path=p27, exe=os.path.join(d27, "FL_2027.exe")))
ok("1 of 7981: another mod's hook, named with the game's own exe and the DLL advice",
   len(got) == 1 and got[0][0] == "err" and "FL_2027.exe" in got[0][2] and "7980 of its 7981" in got[0][2]
   and "dinput8.dll" in got[0][2] and "Steam" not in got[0][2] and "FL_2026" not in got[0][2]
   and "fl26caps.lua, fl26regs600.lua" in got[0][2])
open(p27, "w", encoding="utf-8").write(HOOKED.replace("1 of 7981", "4000 of 7981"))
C._refused.clear()
got = C.exe_problems(types.SimpleNamespace(log_path=p27, exe=os.path.join(d27, "FL_2027.exe")))
ok("4000 of 7981: another build of the exe, the old error", len(got) == 1 and "not the Steam build" in got[0][2])
print("test_refused_in_exe: ok (%d)" % N)
