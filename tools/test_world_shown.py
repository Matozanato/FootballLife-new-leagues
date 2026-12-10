"""python tools/test_world_shown.py

26.11.2026, mato: "malo me muci kaj nam se gigapack pojavljuje kao fl26megapack". The folder of the
GigaPack world stays _FL26Megapack (careers, ids and the pack's Update go by it, mato 21.11.), but
on screen Mod Studio now names it by its pack, "GigaPack 1.0" (worlds.shown): the header's ACTIVE
WORLD box (the folder in its tip), Overview, the Build page's line and its questions, Switch on,
Export, Install's lines, My world's lines, Delete, Restore, the final check after an install and
the careers line of a world switch (saves.label). A world with no pack name keeps its folder's.

Checked, without a game (a stand-in SiderAddons in a temp folder):
  - worlds.shown: the folder's name with no ledger, the pack's with one, the open recipe's
    pack_version first, "" and None as they are, the folder's when the game cannot be read;
  - ui.shown_world: the same through an app (its game and the open recipe), never fails;
  - saves.label: the pack's with a game, the folder's without, "the game without a world" for none;
  - saves.Switch.ask_text names GigaPack 1.0, never _FL26Megapack, and still the save folder;
  - checks.ready_check: "The world GigaPack 1.0 is installed";
  - the header and Overview set the box from worlds.shown and keep the folder in the tip (source);
  - the Build finished window: "GigaPack 1.0 is installed." and its World built row (the exe test
    of 242959dd still showed _FL26Megapack there); the Build page's line for a ready world
    ("GigaPack 1.0 came from a zip and is built already"), its tip and Build's question; Home's
    Ready to play card and the reasons of restore points (Home's recent changes, Restore points).
"""
import os, shutil, sys, tempfile
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


import idledger as D
from modstudio import worlds as WL, saves, checks
from modstudio.ui import shown_world

tmp = tempfile.mkdtemp(prefix="fl26-shown-")
try:
    sd = os.path.join(tmp, "SiderAddons")
    lc = os.path.join(sd, "livecpk")
    for w in ("_FL26Megapack", "_FL26Mine"):
        os.makedirs(os.path.join(lc, w))
    g = SimpleNamespace(livecpk_dir=lc, sider_dir=sd, ini_path=os.path.join(sd, "sider.ini"),
                        folder=tmp)

    ok("shown: no pack name -> the folder's", WL.shown(g, "_FL26Megapack") == "_FL26Megapack")
    with open(os.path.join(lc, "_FL26Megapack", D.LEDGER), "w", encoding="utf-8") as f:
        f.write('{"format": "fl26ids-ledger", "version": "GigaPack 1.0", "after": {"version": "GigaPack beta 4"}}')
    ok("shown: the pack's name from the ledger its zip brought", WL.shown(g, "_FL26Megapack") == "GigaPack 1.0")
    ok("shown: a world of its own keeps the folder's name", WL.shown(g, "_FL26Mine") == "_FL26Mine")
    ok("shown: the open recipe's pack_version first",
       WL.shown(g, "_FL26Megapack", {"world": "_FL26Megapack", "pack_version": "GigaPack 1.1"}) == "GigaPack 1.1")
    ok("shown: '' and None as they are", WL.shown(g, "") == "" and WL.shown(g, None) is None)
    ok("shown: a game that cannot be read -> the folder's", WL.shown(None, "_FL26Megapack") == "_FL26Megapack"
       and WL.shown(SimpleNamespace(), "_FL26Megapack") == "_FL26Megapack")

    app = SimpleNamespace(game=g, project=SimpleNamespace(recipe={"world": "_FL26Mine"}))
    ok("ui.shown_world: through the app", shown_world(app, "_FL26Megapack") == "GigaPack 1.0"
       and shown_world(app, "_FL26Mine") == "_FL26Mine")
    ok("ui.shown_world: an app with no project, or none at all, never fails",
       shown_world(SimpleNamespace(game=g), "_FL26Megapack") == "GigaPack 1.0"
       and shown_world(None, "_FL26Megapack") == "_FL26Megapack")

    ok("saves.label: the pack's with a game", saves.label("_FL26Megapack", g) == "GigaPack 1.0")
    ok("saves.label: the folder's without one (as before)", saves.label("_FL26Megapack") == "_FL26Megapack")
    ok("saves.label: no world -> the game without a world",
       saves.label("", g) == saves.label(None) == "the game without a world")

    sw = saves.Switch({}, g, "_FL26Mine", old="_FL26Megapack", r=os.path.join(tmp, "save"))
    sw.on = True
    os.makedirs(os.path.join(tmp, "save"), exist_ok=True)
    try:
        text = sw.ask_text()
    except Exception as e:                       # owner() may want more of a save folder
        text = "error: %r" % e
    ok("Switch.ask_text names GigaPack 1.0 and not the folder (%s)" % text[:160],
       "GigaPack 1.0" in text and "of _FL26Megapack " not in text)

    with open(os.path.join(lc, "_FL26Megapack", "fl26world.txt"), "w") as f:
        f.write("x")
    rc = checks.ready_check(g, "_FL26Megapack")
    ok("ready_check: 'The world GigaPack 1.0 is installed' (%s)" % rc[:1],
       rc and rc[0] == ("ok", "The world GigaPack 1.0 is installed"))

    src = open(os.path.join(HERE, "modstudio", "app.py"), encoding="utf-8").read()
    ok("the header's ACTIVE WORLD box: worlds.shown, the folder in its tip",
       "seen = [WL.shown(g, w, self.project.recipe) for w in live]" in src
       and 'st["world"].set(seen[0], "info"' in src and '"livecpk\\\\" + w' in src)
    src = open(os.path.join(HERE, "modstudio", "pages", "overview.py"), encoding="utf-8").read()
    ok("Overview's world box: the pack's name, the folder in its tip",
       'st["world"].set(pack or w, "info"' in src)

    # the Build page's line for a ready world from a zip, its buttons' tip and Build's question
    # (D1 of the 716f6fc6 chain still showed "_FL26Megapack came from a zip and is built already")
    src = open(os.path.join(HERE, "modstudio", "pages", "builder.py"), encoding="utf-8").read()
    ok("Build page: a ready world's line and tip name it by its pack, Build's question too",
       "seen = [shown_world(self.app, x) for x in ready]" in src
       and 'It is built already.") % ", ".join(seen)' in src and '"yet.") % ", ".join(seen))' in src
       and 'w = ", ".join(shown_world(self.app, x) for x in ready)' in src
       and '", ".join(ready)' not in src)
    ok("Competition IDs: 'the world in the game (GigaPack 1.0)'",
       '% shown_world(getattr(parent, "app", None), project.live_worlds()[0]))' in src
       and '% project.live_worlds()[0])' not in src)

    # restore points' reasons (Home's recent changes, Restore points): the world's shown name
    from modstudio.pages.restore import reason_text
    rt = reason_text("Switch on _FL26Megapack: its leagues in the Kick Off list", lambda x: shown_world(app, x))
    ok("restore reason: 'Switch on GigaPack 1.0: its leagues ...' (%s)" % rt,
       rt == "Switch on GigaPack 1.0: its leagues in the Kick Off list")
    ok("restore reason: no name mapper -> as kept; a reason with no world as it is",
       reason_text("Switch on _FL26Megapack: the world file") == "Switch on _FL26Megapack: the world file"
       and reason_text("Switch on: kits map", lambda x: "X") == "Switch on: kits map")
    src = open(os.path.join(HERE, "modstudio", "pages", "overview.py"), encoding="utf-8").read()
    ok("Home's Ready to play card and recent changes: the shown name",
       '% shown_world(self.app, ready[0]))' in src and 'reason_text(h.get("reason"), lambda x: shown_world(self.app, x))' in src)

    # Make it editable (D3 of the 617174ca chain: "_FL26Megapack came ready in a zip...", "...can be
    # changed now", and the bar's "copying _FL26Megapack: ..."), Delete's word, Stadiums' lines
    src = open(os.path.join(HERE, "modstudio", "pages", "myworld.py"), encoding="utf-8").read()
    ok("My world: Make it editable's question, its done word, its wait word, Delete's word",
       '"After a Build of it, start a new Master League.") % shown_world(self.app, w)):' in src
       and 'Restore points.") % shown_world(self.app, w)' in src
       and '"shows the copy).") % shown_world(self.app, self._editing))' in src
       # mato 09.12.2026: Delete works on the world in the game too (no refusal text any more)
       and 'title, path = shown_world(self.app, w), recipe_path(self.app, w)' in src
       and '_("%s is deleted.") % title' in src and "LIVE_NO_DELETE" not in src)
    src = open(os.path.join(HERE, "modstudio", "pages", "stadiums.py"), encoding="utf-8").read()
    ok("Stadiums: Reading ... and its new clubs line",
       '_("Reading %s ...") % shown_world(self.app, w)' in src
       and '% (shown_world(self.app, self.world), len(self.game))' in src)
    g.content_dir = os.path.join(sd, "content")
    os.makedirs(g.content_dir, exist_ok=True)
    with open(os.path.join(lc, "_FL26Megapack", "big.bin"), "wb") as f:
        f.write(b"x" * 4096)
    said = []
    was = WL.TELL_EVERY
    WL.TELL_EVERY = 1
    try:
        WL.backup(g, "_FL26Megapack", log=said.append)
    except Exception as e:
        said.append("error: %r" % e)
    finally:
        WL.TELL_EVERY = was
    ok("the copy before Make it editable: 'copying GigaPack 1.0: ...' on the bar (%s)" % said[:1],
       any(x.startswith("copying GigaPack 1.0: ") for x in said)
       and not any(x.startswith("copying _FL26Megapack") for x in said))

    # the Build finished window (AfterBuild): its title line and "World built" row
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QWidget, QLabel
    qa = QApplication.instance() or QApplication([])
    from modstudio.pages.builder import AfterBuild
    parent = QWidget()
    parent.app = app
    d = AfterBuild(parent, {"world": "_FL26Megapack", "secs": 1745, "leagues": 317, "clubs": 4494,
                            "running": False, "edit": None})
    texts = [l.text() for l in d.findChildren(QLabel)]
    ok("Build finished: 'GigaPack 1.0 is installed.' and World built GigaPack 1.0 (%s)" % texts[:4],
       "GigaPack 1.0 is installed." in texts and "GigaPack 1.0" in texts
       and not any("_FL26Megapack" in x for x in texts))
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("1..%d" % N)
print("ALL OK")
