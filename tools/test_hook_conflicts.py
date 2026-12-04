r"""python tools/test_hook_conflicts.py

t2_ecom (21.11., ticket 1573479646249484471): newblood.lua, another mod's module listed before ours,
wraps the game's regen, save-load and appearance functions. In that game fl26appcap logged a
MISMATCH inside newblood's hook and ABORTED, and fl26regen "install FAILED (status 2)" (the regen
function's bytes were not the game's). Mod Studio said nothing about fl26regen, and of fl26appcap
that "the game's FL_2026.exe" was changed. Now checks.exe_problems names the other module and what
to do; a failure no other module explains keeps the old texts.

Also (21.11.): on FL27 the texts named "the Steam FL_2026.exe". They now name FL_2027.exe and the
build Mod Studio is tested on (FL27 with update 1.2 since 04.12.2026; 1.1 before), from sider.log's "Filename match" line.

A fake sider.log in a temporary folder; the lines are the shape the modules print (the newblood
lines as that player's sider.log has them, the game folder left out).
"""
import json, os, sys, tempfile, types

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


HEAD26 = "Sider DLL: version 7.3.3 (0)\nFilename match: \\FL_2026.exe\n"
HEAD27 = "Sider DLL: version 7.3.3 (0)\nFilename match: \\FL_2027.exe\n"
NEWBLOOD = (
    "Loading module: newblood.lua ...\n"
    "[newblood.lua] newblood: face pack loaded, 103 faces\n"
    "[newblood.lua] newblood: newblood: base 0000000140000000, regen@0000000141534CC0, load@00000001412E5EB0; "
    "count at block+0xd0bce8, side table +0x1676324 (25001), appearance 30024 x 72\n"
    "[newblood.lua] newblood: hook: 0000000141534CC0 -> 00007FFC2B7A3E90, 15 prologue byte(s), trampoline at 000000013FFF0000\n"
    "[newblood.lua] newblood: hook: 00000001412E5EB0 -> 00007FFC2B7A4280, 19 prologue byte(s), trampoline at 000000013FFE0000\n"
    "[newblood.lua] newblood: hooks: regen and load wrapped; potential seed 0x6e6577626c6f6f64\n"
    "[newblood.lua] newblood: hook: 00000001414BD160 -> 00007FFC2B7A1CA0, 15 prologue byte(s), trampoline at 000000013FFD0000\n"
    "[newblood.lua] newblood: hook: 00000001414BD220 -> 00007FFC2B7A1D20, 17 prologue byte(s), trampoline at 000000013FFC0000\n"
    "OK: Lua module initialized: newblood.lua (stack position: 9)\n")
CAPS = ("[fl26caps.lua] fl26caps: set 'x', 900 patches, verifying\n"
        "[fl26caps.lua] fl26caps: [1/900] 0x140001000 00 -> 01  x\n")
APPCAP = (
    "Loading module: fl26appcap.lua ...\n"
    "[fl26appcap.lua] fl26appcap: 37 patches, appearance table 30024 -> 65000, verifying\n"
    "[fl26appcap.lua] fl26appcap: MISMATCH at 0x1414bd22a: found fc7f0000909090, expected 0fb78152052600  "
    "[appearance cnt2 0x260552 -> 0x4c7252: lookup by id, pointer: count]\n"
    "[fl26appcap.lua] fl26appcap: ABORTED, 1 of 37 sites did not match. Nothing was written; the table keeps "
    "30,024 records. Is fl26appcap.lua listed after fl26regen.lua? It must come before it.\n")
REGEN2 = ("[fl26regen.lua] fl26regen: install FAILED (status 2) -- regen function signature mismatch. "
          "The game is unmodified.\n")


def run(text, folder=None):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "sider.log")
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)
    C._refused.clear()
    return C.exe_problems(types.SimpleNamespace(log_path=p, folder=folder))


# ---- the pure part ----
lines = (HEAD27 + NEWBLOOD + CAPS + APPCAP + REGEN2).splitlines(True)
ok("hook_conflicts: newblood.lua stopped fl26appcap (its 0x1414bd220 hook, 17 bytes) and fl26regen (status 2)",
   C.hook_conflicts(lines) == [("newblood.lua", ["fl26appcap.lua", "fl26regen.lua"])])
ok("fl26regen status 3 is the save loader's spot (newblood's 0x1412e5eb0 hook)",
   C.hook_conflicts((NEWBLOOD + REGEN2.replace("status 2", "status 3")).splitlines(True))
   == [("newblood.lua", ["fl26regen.lua"])])
ok("fl26regen's other statuses name no spot: no conflict guessed",
   C.hook_conflicts((NEWBLOOD + REGEN2.replace("status 2", "status 4")).splitlines(True)) == [])
ok("a foreign module's trampoline, its DLL's addresses and the exe base are no game code spots",
   C.hook_conflicts((NEWBLOOD + "[fl26x.lua] fl26caps: MISMATCH at 0x140000004: found 00, expected 01  [x]\n"
                     "[fl26x.lua] fl26caps: MISMATCH at 0x13fff0004: found 00, expected 01  [x]\n").splitlines(True)) == [])
ok("a mismatch past the bytes the hook took is not its doing",
   C.hook_conflicts((NEWBLOOD + "[fl26x.lua] fl26caps: MISMATCH at 0x141534cd0: found 00, expected 01  [x]\n"
                     ).splitlines(True)) == [])
ok("a plain decimal number in another module's line is not an address",
   C.hook_conflicts(("[other.lua] other: read 141534000 bytes, 5368709120 total\n" + REGEN2).splitlines(True)) == [])
ok("our own modules' lines are never 'another mod'",
   C.hook_conflicts(("[fl26regen.lua] fl26regen: regen@141534cc0 and load@1412e5eb0 wrapped 0x141534cc0\n"
                     + REGEN2).splitlines(True)) == [])
ok("a module in a subfolder ([common\\x.lua]) is another mod too",
   C.hook_conflicts(("[common\\x.lua] x: patched 0x1414bd228\n" + APPCAP).splitlines(True))
   == [("common\\x.lua", ["fl26appcap.lua"])])

# ---- what Mod Studio says ----
got = run(HEAD27 + NEWBLOOD + CAPS + APPCAP + REGEN2)
ok("t2_ecom: one error that names newblood.lua and both of ours, on the Lua modules page",
   len(got) == 1 and got[0][0] == "err" and got[0][3] == "Modules"
   and "newblood.lua" in got[0][2] and "fl26appcap.lua, fl26regen.lua" in got[0][2])
ok("... and says what to do (untick it in Tools > Lua modules, or keep it and ours stay off)",
   "untick newblood.lua in Tools > Lua modules" in got[0][2] and "stay off" in got[0][2])
ok("... and no 'exe changed' / Steam text for what newblood explains",
   not any("Steam" in g[2] or "FL_2026.exe" in g[2] or "FL_2027.exe" in g[2] for g in got))

got = run(HEAD27 + NEWBLOOD + CAPS + APPCAP + REGEN2
          + "[fl26nullguard9.lua] fl26caps: MISMATCH at 0x140cd6a18: found 00, expected 01  [x]\n"
            "[fl26nullguard9.lua] fl26caps: ABORTED, 1 of 2 sites did not match.\n")
ok("a refusal newblood does not explain still gets its own row, after the conflict",
   [g[0] for g in got] == ["err", "warn"] and "newblood.lua" in got[0][2]
   and "fl26nullguard9.lua" in got[1][2] and "fl26appcap" not in got[1][2])

ok("fl26regen failing with no other module to blame: nothing guessed", run(HEAD27 + CAPS + REGEN2) == [])

# ---- FL27: the exe's own name and FL27's build, never "the Steam FL_2026.exe" ----
REFUSE = ("[fl26caps.lua] fl26caps: MISMATCH at 0x140001000: found 00, expected 01  [x]\n"
          "[fl26caps.lua] fl26caps: ABORTED, 412 of 900 sites did not match.\n"
          "[fl26regs600.lua] fl26caps: ABORTED, 1 of 9 sites did not match.\n")
got = run(HEAD27 + REFUSE)
ok("FL27, fl26caps refused: FL_2027.exe and update 1.2, no Steam / FL_2026.exe",
   len(got) == 1 and got[0][0] == "err" and "fl26caps.lua, fl26regs600.lua" in got[0][2]
   and "FL_2027.exe" in got[0][2] and "update 1.2" in got[0][2]
   and "Steam" not in got[0][2] and "FL_2026" not in got[0][2])
got = run(HEAD26 + REFUSE)
ok("FL26 keeps its text (the Steam FL_2026.exe, by-hand A6)",
   len(got) == 1 and "Steam FL_2026.exe" in got[0][2] and "FL_2027" not in got[0][2])

NG9 = ("[fl26nullguard9.lua] fl26caps: MISMATCH at 0x140cd6a18: found 00, expected 01  [x]\n"
       "[fl26nullguard9.lua] fl26caps: ABORTED, 1 of 2 sites did not match.\n")
OURS_FIRST = "[fl26nullguard3.lua] fl26caps: [1/1] 0x140cd6a18 00 -> 01  redirect\n"
got = run(HEAD27 + CAPS + NG9)
ok("FL27, the exe's own change at the spot: the warning names FL_2027.exe, not Steam",
   len(got) == 1 and got[0][0] == "warn" and "FL_2027.exe" in got[0][2] and "Steam" not in got[0][2])
got = run(HEAD27 + CAPS + OURS_FIRST + NG9)
ok("FL27, a spot ours wrote first: Install now, with FL_2027.exe",
   len(got) == 1 and got[0][0] == "err" and "Install now" in got[0][2] and "FL_2027.exe" in got[0][2]
   and "FL_2026" not in got[0][2])

# no "Filename match" line: the game folder tells
g27 = tempfile.mkdtemp()
open(os.path.join(g27, "FL_2027.exe"), "wb").write(b"MZ")
got = run(REFUSE, folder=g27)
ok("no Filename match line: an FL_2027.exe folder still gets FL27's text", "FL_2027.exe" in got[0][2])
got = run(REFUSE)
ok("neither: FL26's text, as before", "Steam FL_2026.exe" in got[0][2])

# ---- every new text in every language, with as many %s ----
src =open(os.path.join(HERE, "modstudio", "checks.py"), encoding="utf-8").read()
import ast
want = []
for node in ast.walk(ast.parse(src)):
    if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "_" and node.args \
            and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str):
        s = node.args[0].value
        if "FL_2027.exe" in s or "changes the same game code" in s:
            want.append(s)
ok("four new texts found in checks.py", len(want) == 4)
for code in ("es", "fr", "pt", "hr"):
    text = json.load(open(os.path.join(HERE, "modstudio", "lang", code + ".json"), encoding="utf-8"))["text"]
    ok("%s: all four translated, the same number of %%s" % code,
       all(s in text and text[s].count("%s") == s.count("%s") for s in want))

# the CLI check names the exe of the folder
import leaguebuilder as B
said = []
os.makedirs(os.path.join(g27, "SiderAddons", "modules"))
with open(os.path.join(g27, "SiderAddons", "sider.log"), "w", encoding="utf-8") as f:
    f.write(HEAD27 + CAPS + NG9)
try:
    B.check(g27, log=said.append)
except Exception:
    pass
said = "\n".join(said)
ok("CLI check on FL27: 'found FL_2027.exe already changed'",
   "found FL_2027.exe already changed at its spot" in said and "FL_2026" not in said)
print("test_hook_conflicts: ok (%d)" % N)
