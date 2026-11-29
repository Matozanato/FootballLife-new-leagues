r"""python tools/test_build_after_fixes.py

Two things the LONGBOX exe test found (27.11.2026, exe c54ce9a8, an editable GigaPack on the rig):

1. Build > "0. Install the modules" put the caps set in, but this process went on with what it read at
   start (TOP_BAND off), and the plan before Build kept saying "Build did not start: ... regulation ids
   920..1022 ... which the caps set in this game does not date -- Install the modules ..." until
   Mod Studio was started again. install_modules now reads the game again (use_game) at its end, for
   every caller (Build page, Build and install, Home's Install, the Install page).
2. A Remove of an editable world left part of its folder (the .modstudio-edited mark and Asset, no
   fl26world.txt), and the next Build stopped: "was not made by the league builder ... left alone".
   Such a folder is Mod Studio's own and is built over now; one with neither mark is still left alone.

No game: the steps around them are stand-ins.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B

fails = []
tmp = tempfile.mkdtemp(prefix="buildfix_")


class Stop(Exception):
    pass


try:
    # --- 1: install_modules reads the game again --------------------------------------------------
    game = os.path.join(tmp, "game")
    sider = os.path.join(game, "sider")
    pack = os.path.join(tmp, "pack")
    for d in (os.path.join(sider, "modules"), os.path.join(pack, "modules")):
        os.makedirs(d)
    open(os.path.join(pack, "modules.txt"), "w").write("")
    seen = []
    saved = {k: getattr(B, k) for k in ("pack_dir", "ini_lines", "world_modules", "ensure_modules", "use_game",
                                    "install_playoff_display")}
    saved_find = B.siderdir.find
    try:
        B.pack_dir = lambda: pack
        B.ini_lines = lambda g: ([], None)
        B.world_modules = lambda g: {}
        B.ensure_modules = lambda *a, **k: None
        B.siderdir.find = lambda g: sider
        B.use_game = lambda g: seen.append(g)
        B.install_playoff_display = lambda *a, **k: None   # #166: its own test
        B.install_modules(game, log=lambda t: None, settle=0)
    finally:
        for k, v in saved.items():
            setattr(B, k, v)
        B.siderdir.find = saved_find
    print("install_modules: use_game after it %s" % seen)
    if seen != [game]:
        fails.append("install_modules does not read the game again (use_game %s)" % seen)

    # --- 2: Build over what a Remove left of an editable world ------------------------------------
    world = "_FL26Leftover"
    livecpk = os.path.join(sider, "livecpk")

    def build_says(marks):
        out = os.path.join(livecpk, world)
        shutil.rmtree(out, ignore_errors=True)
        os.makedirs(os.path.join(out, "Asset"))
        for m in marks:
            open(os.path.join(out, m), "w").write("")
        said = []
        keep = (B.flpaths.use_game, B.use_game, B.use_squad, B.conf_logos_kept, B.siderdir.find)
        try:
            B.flpaths.use_game = lambda *a: None
            B.use_game = lambda g: None
            B.use_squad = lambda pl: None
            B.siderdir.find = lambda g: sider

            def stop(*a):
                raise Stop()
            B.conf_logos_kept = stop             # the first step after the check of the folder
            try:
                B.build({"world": world, "leagues": []}, None, game, replace=True, log=said.append)
                return "built", said
            except Stop:
                return "went on", said
            except B.BuildError as e:
                return "error: %s" % e, said
        finally:
            (B.flpaths.use_game, B.use_game, B.use_squad, B.conf_logos_kept, B.siderdir.find) = keep

    for marks, want in (((B.EDITED,), "went on"), ((B.MARK,), "went on"), ((B.MARK, B.EDITED), "went on"),
                        ((), "error"), ((".modstudio",), "error")):
        got, said = build_says(marks)
        print("folder with %-40s -> %s%s" % (", ".join(marks) or "no mark", got[:90],
                                             ("  [%s]" % said[0][-70:]) if said else ""))
        if not got.startswith(want):
            fails.append("folder with %s: %s, wanted %s" % (marks or "no mark", got, want))
        if want == "error" and "was not made by the league builder" not in got:
            fails.append("folder with %s: not the 'left alone' error: %s" % (marks or "no mark", got))
        if marks == (B.EDITED,) and not any("built again over it" in t for t in said):
            fails.append("a leftover built over without a word in the log")
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("FAIL\n" + "\n".join(fails) if fails else "test_build_after_fixes: OK")
sys.exit(1 if fails else 0)
