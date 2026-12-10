r"""python tools/test_b613_build_install_plan.py

B613 (rig kb6 F1, 09.12.2026): after restore-clean (a game without Mod Studio's modules), Build and
install of an editable GigaPack stopped before it began: "Build did not start: ... are on regulation
ids 920..1022, which the caps set in this game does not date -- Install the modules of this Mod Studio,
then Build again". That button installs the modules first, but its plan was made before, with the caps
set the game had then (top_band: the game's fl26caps.lua AND the pack's both date the top band).

Now Build and install plans with the pack's caps set (leaguebuilder.planning_install): the top band and
the wide competition ids as they will be after its Install, and afterwards what was there before.
A plain Build (no install) still counts the game's set.

No game: fake Sider folders with a caps lua that has (or has not) the wide date stub.
"""
import os, shutil, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.pop("FL26_TOPBAND", None)
os.environ.pop("FL26_CIDWIDE", None)
import datecave
import fl26world as W
import leaguebuilder as B
import mkleague as M

fails, n = [], [0]


def ok(name, cond):
    n[0] += 1
    print("%s %d - %s" % ("ok" if cond else "not ok", n[0], name))
    if not cond:
        fails.append(name)


def caps_lua(path, top, wide):
    """a fl26caps lua: Set line (-cidwide when wide) and a date stub whose table dates 920..1022 when top"""
    table = bytearray([0] * datecave.TABLE_SIZE)
    if not top:
        for r in W.TOP_BAND:
            table[r] = datecave.NO_CALENDAR
    stub = b"\x90" * 0x64 + bytes(table)
    with open(path, "w", encoding="utf-8") as f:
        f.write("-- Set:     fl26caps.teams-coaches%s\n" % ("-cidwide" if wide else ""))
        f.write('Set:     fl26caps.teams-coaches%s\n' % ("-cidwide" if wide else ""))
        f.write('local p = {va=0x163000000, old="00", new="%s"}\n' % stub.hex())
        if wide:
            f.write("-- Caps:    teams=4800 players=123825 pk32=1\nCaps: teams=4800 players=123825 pk32=1\n")


tmp = tempfile.mkdtemp(prefix="b613_")
saved = {k: getattr(B, k) for k in ("pack_dir", "shipped_source")}
was = B.TOP_BAND, M.CID_WIDE
try:
    game = os.path.join(tmp, "game")
    mods = os.path.join(game, "sider", "modules")
    pack = os.path.join(tmp, "pack")
    os.makedirs(mods)
    os.makedirs(os.path.join(pack, "modules"))
    caps_lua(os.path.join(pack, "modules", "fl26caps.lua"), top=True, wide=True)
    B.pack_dir = lambda: pack
    B.shipped_source = lambda src, f, g: os.path.join(src, f)

    # --- the game without our modules (restore-clean) -------------------------------------------
    ok("a game without fl26caps.lua: top_band False (the plan before Build refused 920..1022)",
       B.top_band(game) is False)
    ok("... installing: the pack's set counts, top_band True", B.top_band(game, installing=True) is True)
    ok("... cid_wide False, installing True", B.cid_wide(game) is False and B.cid_wide(game, installing=True) is True)

    # rig kb8 G4 (10.12.): the room for new clubs is the pack's set's too, and its slots
    with open(os.path.join(pack, "modules", "fl26match.lua"), "w", encoding="utf-8") as f:
        f.write("local PLAYERS = true\n")
    with open(os.path.join(pack, "modules", "fl26slots250.lua"), "w", encoding="utf-8") as f:
        f.write("-- competition slots 123 -> 400\n")
    ok("a game without fl26caps.lua: installed_caps None (the plan used the bare game's room)",
       B.installed_caps(game) is None)
    ok("... installing: the pack's Caps line, players past 65533 with its fl26match PLAYERS on (%s)"
       % (B.installed_caps(game, installing=True),), B.installed_caps(game, installing=True) == (4800, 123825))
    ok("... slot_count installing: the pack's 400", B.slot_count(game, installing=True) == 400)

    B.TOP_BAND = False
    B.W.set_cid_wide(False)
    B.TEAM_CAP, B.PLAYER_CAP = B.GAME_CAPS["fl26"]
    import fl26world
    fl26world.set_slot_count(fl26world.SLOT_BASE)
    before = B.TEAM_CAP, B.PLAYER_CAP, fl26world.SLOT_COUNT
    with B.planning_install(game):
        inside = B.TOP_BAND, M.CID_WIDE
        caps_in = B.TEAM_CAP, B.PLAYER_CAP, fl26world.SLOT_COUNT
    ok("planning_install: inside, the top band and the wide ids on (%s)" % (inside,), inside == (True, True))
    ok("planning_install: inside, the room of the pack's set (%s) -- kb8 G4 '4504 new clubs, but the game has "
       "room for 1751 more'" % (caps_in,), caps_in == (4800, 123825, 400))
    ok("planning_install: after, as before (Build without install still counts the game's set)",
       (B.TOP_BAND, M.CID_WIDE) == (False, False))
    ok("... the caps and slots too", (B.TEAM_CAP, B.PLAYER_CAP, fl26world.SLOT_COUNT) == before)
    try:
        with B.planning_install(game):
            raise B.BuildError("x")
    except B.BuildError:
        pass
    ok("planning_install: put back after an error of the plan too", (B.TOP_BAND, M.CID_WIDE) == (False, False))

    # --- an old set in the game (Mod Studio updated, modules not installed yet) -------------------
    caps_lua(os.path.join(mods, "fl26caps.lua"), top=False, wide=False)
    ok("an old set in the game: top_band False, installing True",
       B.top_band(game) is False and B.top_band(game, installing=True) is True)
    # --- a pack that does not date it either: installing changes nothing ---------------------------
    caps_lua(os.path.join(pack, "modules", "fl26caps.lua"), top=False, wide=False)
    ok("a pack without the band: installing does not make one up", B.top_band(game, installing=True) is False)
    caps_lua(os.path.join(pack, "modules", "fl26caps.lua"), top=True, wide=True)
    # --- no pack (a source checkout): the game's set ---------------------------------------------
    B.pack_dir = lambda: os.path.join(tmp, "nopack")
    B.shipped_source = saved["shipped_source"]
    ok("no pack: installing counts the game's own set", B.top_band(game, installing=True) is False)
    B.pack_dir = lambda: pack
    B.shipped_source = lambda src, f, g: os.path.join(src, f)

    # --- the Build page: Build and install plans with planning_install, Build does not ------------
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance() or QApplication([])
    from modstudio.pages import builder as BP
    seen = []
    BP.plan_of = lambda *a, **k: seen.append(B.TOP_BAND) or {"leagues": []}
    BP.run_job = lambda job, done, failed: done(job(None))
    B.pin_newlife = lambda *a: False
    g = types.SimpleNamespace(folder=game)
    proj = types.SimpleNamespace(_gen=0, recipe={"leagues": []}, path=None)
    got = []
    fake = types.SimpleNamespace(plan_args=lambda: (proj.recipe, None, g), _hold=lambda busy: (lambda: None),
                                 project=proj, out=None, say=None, show_problems=None)
    B.TOP_BAND = False
    BP.Build.plan_bg(fake, got.append, "busy", installing=True)
    ok("plan_bg(installing=True): the plan sees the top band of the pack's set (%s)" % seen, seen == [True])
    ok("... and after it the game's again", B.TOP_BAND is False and got == [{"leagues": []}])
    seen.clear()
    BP.Build.plan_bg(fake, got.append, "busy")
    ok("plan_bg() (Build, Check the plan): the game's set (%s)" % seen, seen == [False])

    calls = []
    fb = types.SimpleNamespace(ready_blocks=lambda: False, stale_tables=lambda again: False,
                               cup_drafts_ready=lambda: True, _build_all_planned=None, build_all=None,
                               plan_bg=lambda then, busy, installing=False: calls.append(installing))
    BP.Build.build_all(fb)
    ok("Build and install asks plan_bg for the install's caps set", calls == [True])
finally:
    for k, v in saved.items():
        setattr(B, k, v)
    B.TOP_BAND = was[0]
    B.W.set_cid_wide(was[1])
    shutil.rmtree(tmp, ignore_errors=True)

print("1..%d" % n[0])
if fails:
    print("FAILED: %d" % len(fails))
    sys.exit(1)
print("test_b613_build_install_plan: ok (%d)" % n[0])
