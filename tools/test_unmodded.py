r"""python tools/test_unmodded.py

0.5.0 (mato 24.11.2026): Play the original game and Take out of the game (modstudio/unmodded.py),
on fake game folders (FL 2027 with its tab-indented CRLF sider.ini, FL26 with a plain one). No game.

  - Play the original game: no lua.module line of ours on (rigcheck.ini_modules finds none, so no
    DLL of ours is loaded either), no world (its pesdb) and no content folder of ours; the game's own
    lines as they were; other people's mods off unless ticked to stay;
  - "As found" holding our modules (the case safe mode missed): they go off all the same;
  - back: sider.ini byte for byte as before, and every other file of SiderAddons too;
  - Take out of the game: the world and our modules off, other people's mods as they were; back
    (Put in the game) gives the same bytes; nothing of the world is deleted or changed;
  - the careers: the save folder goes aside with the world and comes back (saves.Switch);
  - a world switched on meanwhile: active() is over, back puts only the other people's mods on.
"""
import json, os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.pop("FL26_DIR", None)

from modstudio import backups, installer as I, profiles as PR, saves, unmodded as U
from modstudio.game import Game
from modstudio.siderini import SiderIni
import rigcheck

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def put(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(data if isinstance(data, bytes) else data.encode("utf-8"))


def tree(sd):
    """every file under SiderAddons (Mod Studio's own folder left out) with its bytes"""
    out = {}
    for top, dirs, files in os.walk(sd):
        if top == sd:
            dirs[:] = [d for d in dirs if d != backups.HOME]
        for f in files:
            p = os.path.join(top, f)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, sd)] = fh.read()
    return out


def diff(a, b):
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


FL27_FOUND = ("\r\n[sider]\r\n\tdebug = 0\r\n\tlivecpk.enabled = 1\r\n\texe.name = \"\\FL_2027.exe\"\r\n"
              "\tcpk.root = \".\\livecpk\\root\"\r\n\r\n\tlua.enabled = 1\r\n\tluajit.ext.enabled = 1\r\n\r\n"
              "\tlua.module = \"lib\\CommonLib.lua\"\r\n\tlua.module = \"switcher\\SPcolor.lua\"\r\n"
              "\tlua.module = \"common\\kits.lua\"\r\n\tlua.module = \"camera.lua\"\r\n"
              # a mod of someone else's there before Mod Studio first saw the game: in FL 2027 it is
              # not the game's own (a fresh install has no such line), so it goes off by default
              "\tlua.module = \"OldGraphics.lua\"\r\n"
              # Mod Studio was there before it first saw the game (a reinstall): As found has ours
              "\tlua.module = \"fl26caps.lua\"\r\n")
KITS_MAP = ('﻿# kits of the game\r\n101, "Game Club"\r\n'
            '#702, "My Kits\\Hajduk"  # (switched off by FL26 Mod Studio)\r\n'
            '702, "_FL26Live\\HNL\\Hajduk"   # FL26 Mod Studio: HNL/1\r\n'
            '# ---- added by FL26 Mod Studio: GigaPack ----\r\n'
            '703, "_FL26Live\\_packs\\CHLC\\Club"\r\n'
            '704 , "My Kits\\Rijeka"\r\n')
KITS_MAP_ORIGINAL = ('﻿# kits of the game\r\n101, "Game Club"\r\n702, "My Kits\\Hajduk"\r\n'
                     '# ---- added by FL26 Mod Studio: GigaPack ----\r\n704 , "My Kits\\Rijeka"\r\n')
BOARDS_MAP = ('11, _FL26Live\\A-League Men\n68, _FL26Live\\_packs\\CHLC\n17, _FL26Live\\HNL   # FL26 Mod Studio: HNL\n'
              '90, Game Boards\\Cup')
BOARDS_MAP_ORIGINAL = '90, Game Boards\\Cup'
FL26_FOUND = ("[sider]\ndebug = 1\ncpk.root = \".\\livecpk\\Add-On\\Arm e Thigh\"\n"
              ";OFF-ctl cpk.root = \".\\livecpk\\boot-root\"\ncpk.root = \".\\livecpk\\Anthems\"\n"
              "lua.module = \"camera.lua\"\n")


def make_game(t, fl27):
    """a game folder whose sider.ini the first time Mod Studio saw it was FOUND (saved as "As found"),
    then Mod Studio's modules, a world, its content folders and two mods of other people went in"""
    g = os.path.join(t, "FL27" if fl27 else "FL26", "Football Life %s" % ("2027" if fl27 else "2026"))
    put(os.path.join(g, "FL_2027.exe" if fl27 else "FL_2026.exe"), b"MZ")
    sd = os.path.join(g, "SiderAddons")
    nl = "\r\n" if fl27 else "\n"
    tab = "\t" if fl27 else ""
    found = FL27_FOUND if fl27 else FL26_FOUND
    put(os.path.join(sd, "sider.ini"), found)
    game = Game(g)
    PR.ensure_first(sd, SiderIni.load(game.ini_path))
    ours = ["fl26gameguard", "fl26joindll", "fl26chain", "fl26swiss", "fl26regions", "fl26cine"]
    text = found
    text += tab + 'cpk.root = ".\\livecpk\\_FL26Live"' + nl
    text += tab + 'cpk.root = ".\\livecpk\\FL26 Regen Faces"' + nl
    text += ('cpk.root = ".\\livecpk\\FL27 Playoff Indicators"' + nl) if fl27 else ""
    text += tab + ';cpk.root = ".\\livecpk\\_FL26Old"' + nl
    text += tab + 'cpk.root = ".\\livecpk\\TheirBoots"   ; boots of someone' + nl
    text += "; ---- FL26 Mod Studio: its modules, in the order they load. Mod Studio keeps this block ----" + nl
    text += "".join('lua.module = "%s.lua"%s' % (m, nl) for m in ours)
    text += "; ---- end of the FL26 Mod Studio modules ----" + nl
    text += ('lua.module = "fl27playoff.lua"' + nl) if fl27 else ""
    text += tab + 'lua.module = "ML_FastForward.lua"' + nl
    text += 'lua.module = "experimental\\fl26probe.lua"' + nl
    put(os.path.join(sd, "sider.ini"), text)
    for w in ("_FL26Live", "_FL26Old"):
        d = os.path.join(sd, "livecpk", w)
        put(os.path.join(d, "fl26world.txt"), "world %s\r\nleague 17 HNL\r\n" % w)
        put(os.path.join(d, "common", "etc", "pesdb", "Team.bin"), bytes(range(256)) * 4)
        put(os.path.join(d, "common", "etc", "pesdb", "Competition.bin"), b"\x01" * 64)
        put(os.path.join(d, "modules", "fl26regions.lua"), "-- regions of %s\n" % w)
    for r in ("root", "TheirBoots", "FL26 Regen Faces", "FL27 Playoff Indicators", "Anthems"):
        put(os.path.join(sd, "livecpk", r, "a.txt"), r)
    for m in ours + ["fl27playoff", "camera", "ML_FastForward"]:
        put(os.path.join(sd, "modules", m + ".lua"), "-- " + m)
    for d in ("fl26join.dll", "fl26swiss.dll", "fl27playoff.dll"):
        put(os.path.join(sd, "modules", d), b"MZ" + d.encode())
    put(os.path.join(sd, "modules", "fl26world.txt"), "world _FL26Live\r\nleague 17 HNL\r\n")
    put(os.path.join(sd, "content", "kit-server", "map.txt"), '701, "_FL26Live\\HNL\\Dinamo"   # FL26 Mod Studio: HNL/0\r\n')
    # the maps FL 2027's own common\kits.lua and common\scoreboards.lua read (k050a 30.11.2026: the
    # original game wore the world's kits and scoreboards): the game's line, one of yours we switched
    # off for one of ours, Build's line, the lines a world zip brought (no tag, a folder of the world)
    put(os.path.join(sd, "content", "kits", "map.txt"), KITS_MAP)
    put(os.path.join(sd, "content", "scoreboards", "map_competitions.txt"), BOARDS_MAP)
    # TheirBoots came with Install mods (a record), ML_FastForward by hand after Mod Studio
    I._save(sd, [{"name": "boots", "time": "20261120-200000", "parts": [], "created": [], "replaced": [],
                  "ini": [["cpk.root", ".\\livecpk\\TheirBoots"]], "map_added": {}, "map_removed": {}}])
    return game


def on_lines(ini):
    return [(e.key, e.value) for e in ini.entries() if e.enabled]


def switch(game, mode, keep=(), save_root=None, settings=None):
    """what the pages do: plan in the ini object, the careers' folder, sider.ini, the state"""
    ini = SiderIni.load(game.ini_path)
    st = U.switch_off(game, ini, mode, keep)
    on = saves.worlds_on(game, ini)
    sw = saves.Switch(settings or {}, game, on[0] if on else None, r=save_root)
    sw.go()
    ini.save(reason="test " + mode)
    U.save_state(game.sider_dir, st)
    U.maps_off(game, st)
    U.edit_off(st, sw.result is not None, r=save_root)
    U.save_state(game.sider_dir, st)
    return st, sw


def back(game, only=None, save_root=None, settings=None):
    ini = SiderIni.load(game.ini_path)
    st = U.load_state(game.sider_dir)
    on, notes = U.switch_back(game, ini, only)
    now = saves.worlds_on(game, ini)
    sw = saves.Switch(settings or {}, game, now[0] if now else None, r=save_root)
    sw.go()
    ini.save(reason="test back")
    notes += U.maps_back(game, st, only)
    if st.get("edit") and not only:
        notes += U.edit_back(st, r=save_root)
    if not only:
        U.drop_state(game.sider_dir)
    return on, notes


def ours_on(game, ini):
    return [e.value for e in ini.entries() if e.enabled and U.is_ours(game, e.key, e.value)]


def run(t, fl27):
    tag = "FL27" if fl27 else "FL26"
    game = make_game(t, fl27)
    sd = game.sider_dir
    r = os.path.join(t, tag + "-saves")
    put(os.path.join(r, "save", "ML0001"), b"career of the world")
    put(os.path.join(r, "save", "SYSTEM00000000"), b"settings")
    before = tree(sd)
    ini_before = open(game.ini_path, "rb").read()
    ini = SiderIni.load(game.ini_path)
    c = U.classify(game, ini)
    ok("%s classify: ours = the world, the face and playoff folders, every fl26* and fl27playoff" % tag,
       sorted(U.label(e.value) for e in c["ours"]) == sorted(
           ["_FL26Live", "FL26 Regen Faces"] + (["FL27 Playoff Indicators", "fl26caps.lua", "fl27playoff.lua"] if fl27 else [])
           + ["fl26gameguard.lua", "fl26joindll.lua", "fl26chain.lua", "fl26swiss.lua", "fl26regions.lua",
              "fl26cine.lua", "fl26probe.lua"]))
    ok("%s classify: other people's mods = the one Install mods put in and the one put in later" % tag,
       sorted(U.label(e.value) for e in c["others"]) == ["ML_FastForward.lua"] + (["OldGraphics.lua"] if fl27 else [])
       + ["TheirBoots"])
    ok("%s classify: the game's own setup is the rest of As found" % tag,
       all(not U.is_ours(game, e.key, e.value) for e in c["game"]) and len(c["game"]) == (5 if fl27 else 3))
    game_lines = [(e.key, e.value) for e in c["game"]]

    # ---- Play the original game, nothing kept ----
    saves.game_running = lambda: False          # the PC's own game is never asked
    st, sw = switch(game, U.ORIGINAL, save_root=r)
    ini = SiderIni.load(game.ini_path)
    ok("%s original: rigcheck finds no lua.module of ours on (so none of our DLLs loads)" % tag,
       not [m for m in rigcheck.ini_modules(sd) if U._base(m).startswith(("fl26", "fl27playoff"))])
    ok("%s original: no line of ours on (world, its pesdb, content folders, modules)" % tag, ours_on(game, ini) == [])
    ok("%s original: other people's mods off by default" % tag,
       not [v for k, v in on_lines(ini) if U.label(v) in ("TheirBoots", "ML_FastForward.lua")])
    ok("%s original: the game's own lines on as they were" % tag, on_lines(ini) == game_lines)
    ok("%s original: As found's fl26caps (Mod Studio there before) is off too" % tag,
       not fl27 or not any(e.enabled for e in ini.find("lua.module", "fl26caps.lua")))
    ok("%s original: the setup before is a profile" % tag,
       any(p["name"] == U.PROFILE[U.ORIGINAL] and PR.differences(SiderIni(ini_before.decode().replace("\r\n", "\n").split("\n")[:-1]), p) == (0, 0, 0)
           for p in PR.listing(sd)))
    after = tree(sd)
    maps = sorted(os.path.join("content", *p) for p in (("kit-server", "map.txt"), ("kits", "map.txt"),
                                                         ("scoreboards", "map_competitions.txt")))
    ok("%s original: only sider.ini and the content maps changed (nothing deleted, no world file touched)" % tag,
       diff(before, after) == sorted(["sider.ini"] + maps))
    ok("%s original: the game's kits map has no line of ours, yours switched off for ours on again" % tag,
       after[os.path.join("content", "kits", "map.txt")] == KITS_MAP_ORIGINAL.encode("utf-8"))
    ok("%s original: the scoreboards map has no world line (the game's own competition ids)" % tag,
       after[os.path.join("content", "scoreboards", "map_competitions.txt")] == BOARDS_MAP_ORIGINAL.encode("utf-8"))
    ok("%s original: Build's kit-server line out too" % tag, after[os.path.join("content", "kit-server", "map.txt")] == b"")
    ok("%s original: the state names the 3 maps" % tag, sorted(m[0] for m in U.load_state(sd)["maps"]) == maps)
    ok("%s original: the careers of the world went aside, the game without a world got a new save" % tag,
       os.path.isfile(os.path.join(r, "save__FL26Live", "ML0001")) and not os.path.exists(os.path.join(r, "save", "ML0001"))
       and os.path.isfile(os.path.join(r, "save", "SYSTEM00000000")))
    ok("%s original: active() says original, pending() the lines" % tag,
       U.active(game, ini) == U.ORIGINAL and len(U.pending(game, ini)) == len(st["off"]))
    on, notes = back(game, save_root=r)
    ok("%s back: sider.ini byte for byte as before" % tag, open(game.ini_path, "rb").read() == ini_before)
    ok("%s back: SiderAddons byte for byte as before" % tag, diff(before, tree(sd)) == [])
    ok("%s back: the world's careers are in save again" % tag,
       open(os.path.join(r, "save", "ML0001"), "rb").read() == b"career of the world")
    ok("%s back: no note, the state is gone" % tag, notes == [] and U.load_state(sd) is None)

    # ---- Play the original game, a mod of someone else kept ----
    st, sw = switch(game, U.ORIGINAL, keep=[".\\livecpk\\TheirBoots"], save_root=r)
    ini = SiderIni.load(game.ini_path)
    ok("%s original + keep: the ticked mod stays on, the other goes off" % tag,
       any(e.enabled for e in ini.find("cpk.root", ".\\livecpk\\TheirBoots"))
       and not any(e.enabled for e in ini.find("lua.module", "ML_FastForward.lua")) and ours_on(game, ini) == [])
    ok("%s original + keep: the state says it was kept" % tag, st["kept"] == [".\\livecpk\\TheirBoots"])
    back(game, save_root=r)
    ok("%s original + keep, back: sider.ini as before" % tag, open(game.ini_path, "rb").read() == ini_before)

    # ---- Take out of the game, then Put in the game ----
    st, sw = switch(game, U.TAKE_OUT, save_root=r)
    ini = SiderIni.load(game.ini_path)
    ok("%s take out: no world and no module of ours on" % tag, ours_on(game, ini) == [] and saves.worlds_on(game, ini) == [])
    ok("%s take out: other people's mods as they were" % tag,
       any(e.enabled for e in ini.find("cpk.root", ".\\livecpk\\TheirBoots"))
       and any(e.enabled for e in ini.find("lua.module", "ML_FastForward.lua")))
    ok("%s take out: the state names the world" % tag, st["worlds"] == ["_FL26Live"] and U.active(game, ini) == U.TAKE_OUT)
    ok("%s take out: nothing of the world deleted or changed, only sider.ini and the maps" % tag,
       diff(before, tree(sd)) == sorted(["sider.ini"] + maps))
    back(game, save_root=r)
    ok("%s take out, Put in the game: sider.ini byte for byte as before" % tag, open(game.ini_path, "rb").read() == ini_before)
    ok("%s take out, Put in the game: SiderAddons byte for byte as before" % tag, diff(before, tree(sd)) == [])

    # ---- Take out, then Play the original game on top, then back: all of it at once
    switch(game, U.TAKE_OUT, save_root=r)
    st, sw = switch(game, U.ORIGINAL, save_root=r)
    ini = SiderIni.load(game.ini_path)
    ok("%s take out + original: the note still has the world, the other mods off too" % tag,
       st["worlds"] == ["_FL26Live"] and U.active(game, ini) == U.ORIGINAL and ours_on(game, ini) == []
       and not any(e.enabled for e in ini.find("cpk.root", ".\\livecpk\\TheirBoots")))
    back(game, save_root=r)
    ok("%s take out + original, back: sider.ini byte for byte as before" % tag,
       open(game.ini_path, "rb").read() == ini_before and diff(before, tree(sd)) == [])

    # ---- a map changed meanwhile (the player added a kit line): back leaves it as it is now, and says so
    switch(game, U.ORIGINAL, save_root=r)
    kp = os.path.join(sd, "content", "kits", "map.txt")
    with open(kp, "ab") as f:
        f.write(b'705, "My Kits\\Osijek"\r\n')
    mine = open(kp, "rb").read()
    on, notes = back(game, save_root=r)
    ok("%s map changed meanwhile: back leaves it as the player has it now, with a note" % tag,
       open(kp, "rb").read() == mine and any("kits" in n and "map.txt" in n for n in notes))
    ok("%s map changed meanwhile: the other maps and sider.ini as before" % tag,
       open(game.ini_path, "rb").read() == ini_before
       and diff(before, tree(sd)) == [os.path.join("content", "kits", "map.txt")])
    put(kp, KITS_MAP)

    # ---- another world went in meanwhile (Activate on another card: Switch on turns ours on) ----
    switch(game, U.ORIGINAL, save_root=r)
    ini = SiderIni.load(game.ini_path)
    for e in ini.entries():
        if e.key == "cpk.root" and U.label(e.value) == "_FL26Old":
            ini.set_enabled(e, True)
        elif e.key == "lua.module" and U.label(e.value).startswith("fl26joindll"):
            ini.set_enabled(e, True)
    ini.save(reason="test: another world on")
    ini = SiderIni.load(game.ini_path)
    ok("%s another world on: active() is over, pending() still has the lines" % tag,
       U.active(game, ini) is None and U.pending(game, ini))
    ini2 = SiderIni.load(game.ini_path)
    on, notes = U.switch_back(game, ini2)
    ok("%s another world on: back leaves the old world off and says so" % tag,
       not any(e.enabled for e in ini2.find("cpk.root", ".\\livecpk\\_FL26Live")) and any("_FL26Live" in n for n in notes))
    on, notes = U.switch_back(game, ini, only="other")
    ok("%s another world on: only other people's mods back on" % tag,
       sorted(U.label(v) for v in on) == ["ML_FastForward.lua"] + (["OldGraphics.lua"] if fl27 else [])
       + ["TheirBoots"])


def run_edit(t):
    """sovamarlboro 30.11.: the world's squads stayed with the world out -- the Edit data. With
    "each world its own careers" on it goes with the careers; with it off it goes aside and back"""
    rd = lambda *a: open(os.path.join(*a), "rb").read()
    for per_world in (True, False):
        tag = "Edit data, careers per world %s:" % ("on" if per_world else "off")
        base = os.path.join(t, "edit-" + str(per_world))
        game = make_game(base, True)
        r = os.path.join(base, "saves")
        S = {"save_per_world": per_world}
        put(os.path.join(r, "save", "ML0001"), b"career of the world")
        put(os.path.join(r, "save", "EDIT00000000"), b"edit of the world")
        put(os.path.join(r, "save", "EDIT00000000.fl26x"), b"our clubs")
        st, sw = switch(game, U.TAKE_OUT, save_root=r, settings=S)
        sv = os.path.join(r, "save")
        if per_world:
            ok("%s Take out takes it along with the careers, nothing renamed" % tag,
               rd(r, "save__FL26Live", "EDIT00000000") == b"edit of the world" and st["edit"] == []
               and not any(n.endswith(".unmodded") for n in os.listdir(sv)))
        else:
            ok("%s Take out puts EDIT and .fl26x aside, the careers stay" % tag,
               sorted(st["edit"]) == [["EDIT00000000", "EDIT00000000.unmodded"],
                                      ["EDIT00000000.fl26x", "EDIT00000000.fl26x.unmodded"]]
               and not os.path.exists(os.path.join(sv, "EDIT00000000"))
               and rd(sv, "EDIT00000000.unmodded") == b"edit of the world" and rd(sv, "ML0001") == b"career of the world")
            ok("%s the state keeps the names (Back reads them from unmodded.json)" % tag,
               U.load_state(game.sider_dir)["edit"] == st["edit"])
            st2, _sw = switch(game, U.ORIGINAL, save_root=r, settings=S)
            ok("%s Play the original game after it leaves the first one's names" % tag,
               st2["edit"] == st["edit"] and rd(sv, "EDIT00000000.unmodded") == b"edit of the world")
            put(os.path.join(sv, "EDIT00000000"), b"edit of the original game")
        on, notes = back(game, save_root=r, settings=S)
        ok("%s Back: the world's Edit data in save again" % tag,
           rd(sv, "EDIT00000000") == b"edit of the world" and rd(sv, "EDIT00000000.fl26x") == b"our clubs"
           and not any(n.endswith(".unmodded") for n in os.listdir(sv)))
        if not per_world:
            kept = [n for n in os.listdir(sv) if n.startswith("EDIT00000000.before-back-")]
            ok("%s Back: an Edit data saved meanwhile is kept, and said" % tag,
               len(kept) == 1 and rd(sv, kept[0]) == b"edit of the original game" and any(kept[0] in n for n in notes))


def main():
    with tempfile.TemporaryDirectory() as t:
        os.environ[saves.ENV] = os.path.join(t, "unused-saves")
        run(t, True)
        run(t, False)
        run_edit(t)
    print("all %d ok" % N)


if __name__ == "__main__":
    main()
