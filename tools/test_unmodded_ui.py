r"""python tools/test_unmodded_ui.py

0.5.0: Take out of the game on My world's live card, Put in the game on it after, and GAME > Play the
original game (no mods)... / Back to my mods... in the whole window (QT_QPA_PLATFORM=offscreen), on
test_world_manage's fake game with Mod Studio's modules in its sider.ini. No game.

  - the GAME menu has Play the original game and Back to my mods, no "safe mode" any more;
  - Take out: the card says TAKEN OUT OF THE GAME with Put in the game, the header WORLD TAKEN OUT
    (not NOT READY), Home's red bar is not up for the modules; no line of ours on, UserMod (another
    person's mod) still on; Put in the game: sider.ini and every file byte for byte as before, the
    careers back in save;
  - Play the original game with nothing ticked: UserMod off too, the header ORIGINAL GAME; with
    UserMod ticked it stays; Back to my mods: byte for byte as before;
  - Profiles' old safe_mode() leads to the same.
  - rig kb8 (10.12.2026): after Delete the Build page and the header say "not built yet" at once (G2);
    the deleted world keeps its card after Activate of another, with Open (its recipe opens) and a
    Delete that only takes it off the list (G2); the header's note and state are whole at 1920, 1360
    and 1100 wide, one line each at 1920 (G3; real fonts, C:/Windows/Fonts).
"""
import os, shutil, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if os.path.isdir("C:/Windows/Fonts"):                 # the header's widths as on a real screen (rig kb8 G3)
    os.environ.setdefault("QT_QPA_FONTDIR", "C:/Windows/Fonts")
os.environ.pop("FL26_DIR", None)
T = tempfile.mkdtemp(prefix="unmodded-ui-")
os.environ["APPDATA"] = os.path.join(T, "appdata")
os.environ["FL26_SAVE_ROOT"] = os.path.join(T, "konami")

from test_world_manage import make_game, put
from test_unmodded import tree, diff

N = 0
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def settle(qa, secs=0.5):
    t0 = time.time()
    while time.time() - t0 < secs:
        qa.processEvents()
        time.sleep(0.02)


def main():
    try:
        run()
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("test_unmodded_ui: ok (%d)" % N)


def run():
    import json
    from PySide6.QtWidgets import QApplication, QDialog, QToolButton
    qa = QApplication.instance() or QApplication([])
    from modstudio import app as A, theme, saves as SV, ui as U, unmodded as UM, unmodded_ui as UU, profiles as PR
    from modstudio.siderini import SiderIni
    from modstudio import game as G
    SV.game_running = lambda: False
    G.Game.running = staticmethod(lambda: (False, False))
    asked, told = [], []
    UU.ask = lambda parent, title, text: asked.append((title, text)) or True
    UU.info = lambda parent, title, text: told.append((title, text))
    U.info = lambda parent, title, text: told.append((title, text))
    UU.error = lambda parent, title, text: (_ for _ in ()).throw(AssertionError("error box: %s: %s" % (title, text)))
    theme.apply(qa)
    game = make_game(T)
    sd = game.sider_dir
    # Mod Studio's modules in the game, the way Build leaves them; "As found" saw only camera.lua
    # (UserMod went in after: another person's mod)
    first = SiderIni.load(game.ini_path)
    for e in first.entries():
        if "UserMod" in e.value or "_FL26Live" in e.value:
            first.set_enabled(e, False)
    PR.save(sd, PR.capture(first, PR.FIRST, "the setup the program found"))
    # the module pack next to the program (out/lbpack), in place and switched on as Install the modules
    # leaves it, so the header is READY before and says WORLD TAKEN OUT / ORIGINAL GAME after
    import leaguebuilder as B
    pack = B.pack_dir()
    shutil.copytree(os.path.join(pack, "modules"), os.path.join(sd, "modules"), dirs_exist_ok=True)
    shutil.copytree(os.path.join(pack, "livecpk"), os.path.join(sd, "livecpk"), dirs_exist_ok=True)
    with open(os.path.join(pack, "modules.txt"), encoding="utf-8") as f:
        mods = [l.strip() for l in f if l.strip() and not l.startswith("#")]
    # the world's own fl26regions.lua, as Switch on copies it
    shutil.copy2(os.path.join(sd, "livecpk", "_FL26Live", "modules", "fl26regions.lua"), os.path.join(sd, "modules"))
    with open(game.ini_path, "ab") as f:
        f.write(b'cpk.root = ".\\livecpk\\FL26 Regen Faces"\r\n; ---- FL26 Mod Studio: its modules ----\r\n')
        f.write(b"".join(b'lua.module = "%s.lua"\r\n' % m.encode() for m in mods))
        f.write(b"; ---- end ----\r\n")
    put(os.path.join(sd, "sider.exe"), b"MZ")                 # a real game has it (the header says Sider OK)
    put(os.path.join(os.environ["FL26_SAVE_ROOT"], "save", "ML00000000"), b"career of _FL26Live")
    ms = os.path.join(os.environ["APPDATA"], "FL26ModStudio")
    os.makedirs(os.path.join(ms, "tables"))
    for x in ("_FL26Live", "_FL26Old"):
        put(os.path.join(ms, "recipes", x + ".json"), json.dumps({"world": x, "leagues": []}))
    with open(os.path.join(ms, "settings.json"), "w", encoding="utf-8") as f:
        json.dump({"game": game.folder, "tables": os.path.join(ms, "tables"), "check_updates": False}, f)
    w = A.Main()
    w.resize(1400, 860)
    w.show()
    settle(qa)
    before, ini_before = tree(sd), open(game.ini_path, "rb").read()
    kr = os.environ["FL26_SAVE_ROOT"]

    # ---- the GAME menu
    gm = next(b for b in w.findChildren(QToolButton) if b.menu() and b.text().startswith("Game"))
    items = [a.text() for a in gm.menu().actions()]
    ok("GAME menu: Play the original game (no mods)... and Back to my mods..., no safe mode: %s" % items,
       "Play the original game (no mods)..." in items and "Back to my mods..." in items
       and not any("safe mode" in t for t in items))

    # ---- My world: Take out on the live card
    w.open_page("Build")
    sec = w.my_world
    sec.refresh()
    settle(qa)
    cards = {c.world: c for c in sec.cards}
    live = cards["_FL26Live"]
    # mato 09.12.2026: one button, Activate / Deactivate; the green is the card's, not the button's
    ok("the live card offers Deactivate, a plain button (not the green of Activate): %r %r"
       % (live.go.text(), live.go.objectName()),
       live.go.text().endswith("Deactivate") and live.go.isEnabled() and live.go.objectName() != "go")
    live.go.click()
    settle(qa)
    ini = SiderIni.load(game.ini_path)
    ok("Deactivate asked first, with the careers line", asked and asked[-1][0] == "Deactivate"
       and "Master League" in asked[-1][1])
    ok("Take out: no line of ours on, UserMod still on",
       not [e for e in ini.entries() if e.enabled and UM.is_ours(game, e.key, e.value)]
       and any(e.enabled for e in ini.find("cpk.root", ".\\livecpk\\UserMod")))
    changed = diff(before, tree(sd))
    maps = [f for f in changed if f.startswith("content" + os.sep) and os.path.basename(f).lower().startswith("map")]
    ok("Take out: only sider.ini and the content maps changed", changed == sorted(["sider.ini"] + maps))
    ok("Take out: no map line of ours is left (k050a 30.11.: FL 2027's own kits.lua read them)",
       not [f for f in maps if b"# FL26 Mod Studio:" in open(os.path.join(sd, f), "rb").read()]
       and UM.load_state(sd) and len(UM.load_state(sd)["maps"]) == len(maps))
    ok("Take out: the careers of _FL26Live went aside", os.path.isfile(os.path.join(kr, "save__FL26Live", "ML00000000")))
    sec.refresh()
    settle(qa)
    cards = {c.world: c for c in sec.cards}
    c = cards["_FL26Live"]
    ok("the card: DEACTIVATED, Activate: %r / %r" % (c.eyebrow.text(), c.go.text()),
       "DEACTIVATED" in c.eyebrow.text().upper() and c.go.text().endswith("Activate") and c.go.isEnabled())
    ok("_FL26Old still says Activate", cards["_FL26Old"].go.text().endswith("Activate"))
    w.update_header()
    ok("the header: NO WORLD ACTIVE, not NOT READY: %r %r" % (w.h_ready.text(), w.h_ready.toolTip()), "NO WORLD ACTIVE" in w.h_ready.text())
    w.open_page("Overview")
    home = w.pages["Overview"]
    bars, own = [], home._problem
    home._problem = lambda cap, what, *a: bars.append(what) or own(cap, what, *a)
    home.refresh()
    settle(qa)
    ok("Home: no red bar for the modules switched off: %s" % bars,
       not any("not switched on" in b for b in bars))
    w.open_page("Build")
    sec.refresh()
    settle(qa)
    c = {x.world: x for x in sec.cards}["_FL26Live"]
    c.go.click()
    settle(qa)
    ok("Put in the game: sider.ini byte for byte as before", open(game.ini_path, "rb").read() == ini_before)
    ok("Put in the game: every file as before", diff(before, tree(sd)) == [])
    ok("Put in the game: the careers in save again", open(os.path.join(kr, "save", "ML00000000"), "rb").read()
       == b"career of _FL26Live")
    ok("Put in the game: the state is gone", UM.load_state(sd) is None)

    # ---- GAME > Play the original game, nothing ticked
    shown = []
    def accept(self, keep=()):
        shown.append([b.text() for b in self.boxes])
        for b in self.boxes:
            b.setChecked(b.value in keep)
        return QDialog.Accepted
    UU.OriginalDialog.exec = lambda self: accept(self)
    ok("Play the original game", w.play_original())
    ini = SiderIni.load(game.ini_path)
    ok("the dialog listed UserMod as another person's mod, unticked: %s" % shown, shown == [["UserMod"]])
    ok("original: no line of ours on, UserMod off too",
       not [e for e in ini.entries() if e.enabled and UM.is_ours(game, e.key, e.value)]
       and not any(e.enabled for e in ini.find("cpk.root", ".\\livecpk\\UserMod"))
       and any(e.enabled for e in ini.find("lua.module", "camera.lua")))
    w.update_header()
    ok("the header: ORIGINAL GAME: %r" % w.h_ready.text(), "ORIGINAL GAME" in w.h_ready.text())
    ok("Play the original game again: it is on already", not w.play_original() and "already" in told[-1][1])
    ok("Back to my mods", w.back_to_mods())
    ok("Back to my mods: sider.ini byte for byte as before", open(game.ini_path, "rb").read() == ini_before)
    ok("Back to my mods: every file as before", diff(before, tree(sd)) == [])

    # ---- UserMod ticked, through Profiles' old safe mode
    UU.OriginalDialog.exec = lambda self: accept(self, keep=(".\\livecpk\\UserMod",))
    w.page("Profiles").safe_mode()
    ini = SiderIni.load(game.ini_path)
    ok("safe mode leads to Play the original game; the ticked UserMod stays on",
       UM.active(game, ini) == UM.ORIGINAL and any(e.enabled for e in ini.find("cpk.root", ".\\livecpk\\UserMod")))
    ok("the setup before is a profile", any(p["name"] == UM.PROFILE[UM.ORIGINAL] for p in PR.listing(sd)))
    w.back_to_mods()
    ok("and back: byte for byte", open(game.ini_path, "rb").read() == ini_before and diff(before, tree(sd)) == [])
    ok("Back to my mods with nothing to put back says so", not w.back_to_mods() and "nothing" in told[-1][1])

    # ---- mato 09.12.2026 (Vicentico12: "an option to completely uninstall a world"): Delete of the
    # world in the game, no other world put in first; the game left as it was before Mod Studio
    from modstudio.pages import roots as RP, builder as PB, myworld as MW
    from modstudio import worlds as WL
    boxed = []
    RP.ask_box = lambda parent, title, text, box, checked=False: boxed.append((title, text, box, checked)) or (True, False)
    RP.error = UU.error
    w.open_page("Build")
    sec.refresh()
    settle(qa)
    c = {x.world: x for x in sec.cards}["_FL26Live"]
    ok("the live card's Delete is on", c.delete.isEnabled())
    c.delete.click()
    settle(qa)
    ini = SiderIni.load(game.ini_path)
    ok("Delete asked once, with the tick for a copy, off: %s" % [(b[0], b[2], b[3]) for b in boxed],
       len(boxed) == 1 and "Keep a copy" in boxed[0][2] and boxed[0][3] is False
       and "as it was before Mod Studio" in boxed[0][1])
    ok("Delete: the world's folder is gone, and no copy of it is kept (the tick was off): %s" % WL.backups_of(sd),
       not os.path.isdir(os.path.join(game.livecpk_dir, "_FL26Live"))
       and not [b for b in WL.backups_of(sd) if "_FL26Live" in str(b)])
    ok("Delete: no line of the world in sider.ini, no line of ours on, UserMod still on",
       not [e for e in ini.entries() if "_FL26Live" in e.value]
       and not [e for e in ini.entries() if e.enabled and UM.is_ours(game, e.key, e.value)]
       and any(e.enabled for e in ini.find("cpk.root", ".\\livecpk\\UserMod")))
    ok("Delete: the careers of _FL26Live went aside, kept",
       os.path.isfile(os.path.join(kr, "save__FL26Live", "ML00000000")))
    # rig kb8 G2 (10.12.2026): the Build page and the header kept "built already" until a restart
    settle(qa, 1.0)
    bst = w.pages["Build"].state.text()
    ok("Delete: the Build page's state says not built yet at once: %r" % bst,
       "not built yet" in bst and ": built" not in bst
       and sec.world_state.text() == bst.split("   ·   ")[0].split(". ")[0] + ("." if ". " in bst.split("   ·   ")[0] else ""))
    ok("Delete: Mod Studio remembers the deleted world and its recipe: %s" % MW.gone_worlds(w),
       [x["world"] for x in MW.gone_worlds(w)] == ["_FL26Live"]
       and os.path.isfile(MW.gone_worlds(w)[0]["path"]))
    st = UM.load_state(sd)
    ok("Delete: the note forgets the world (nothing of it to put back): %s" % (st and st.get("worlds")),
       st is not None and st.get("worlds") == [] and not [r for r in st["off"] if "_FL26Live" in r[1]])
    w.update_header()
    ok("the header: NO WORLD ACTIVE: %r" % w.h_ready.text(), "NO WORLD ACTIVE" in w.h_ready.text())
    sec.refresh()
    settle(qa)
    cards = {x.world: x for x in sec.cards}
    # its recipe stays (Build makes it again): its card says NOT BUILT YET, nothing of it on disk
    ok("My world: _FL26Live NOT BUILT YET (its recipe stays), _FL26Old says Activate: %s"
       % [(x, cards[x].eyebrow.text(), cards[x].go.text()) for x in cards],
       not cards["_FL26Live"].r["built"] and not cards["_FL26Live"].go.isEnabled()
       and cards["_FL26Live"].objectName() == "worldcard" and cards["_FL26Old"].go.text().endswith("Activate"))

    # ---- Activate of another world after it: Switch on puts the world in, and Mod Studio's other lines
    # come back with it (they stayed off after Take out + Activate in beta 3)
    PB.ask = lambda *a, **k: True
    MW.info = lambda parent, title, text: told.append((title, text))
    MW.error = UU.error
    cards["_FL26Old"].go.click()
    t0 = time.time()
    while sec._switching and time.time() - t0 < 60:
        qa.processEvents()
        time.sleep(0.02)
    settle(qa, 1.0)
    ini = SiderIni.load(game.ini_path)
    on = {e.value for e in ini.entries() if e.enabled}
    ok("Activate _FL26Old: it is the world in the game: %s" % WL.live(game), WL.live(game) == ["_FL26Old"])
    ok("Activate: every module of ours on again, the face pack too: %s"
       % [m for m in mods if (m + ".lua") not in on],
       all((m + ".lua") in on for m in mods) and ".\\livecpk\\FL26 Regen Faces" in on)
    ok("Activate: the note is gone", UM.load_state(sd) is None)
    sec.refresh()
    settle(qa)
    c = {x.world: x for x in sec.cards}["_FL26Old"]
    pic = c.grab().toImage()
    from PySide6.QtGui import QColor
    ok("the card of the world in the game is green all over: %s" % QColor(pic.pixel(pic.width() // 2, 6)).name(),
       c.objectName() == "worldlive" and c.go.text().endswith("Deactivate")
       and QColor(pic.pixel(pic.width() // 2, 6)).name().lower() == QColor(theme.LIVE_BG).name().lower())

    # ---- rig kb8 G2 (10.12.2026): the deleted world's card went with this Activate, and with it the way
    # back the Delete box promises. It stays, with Open
    cards = {x.world: x for x in sec.cards}
    k = cards.get("_FL26Live")
    ok("after Activate of another world the deleted one still has its card, Open on, Delete on, Rename off: %s"
       % ([(x, cards[x].eyebrow.text(), cards[x].go.text()) for x in cards],),
       k is not None and k.r["kept"] and not k.r["built"] and k.go.isEnabled() and k.go.text().endswith("Open")
       and k.delete.isEnabled() and not k.rename.isEnabled() and k.eyebrow.text() == "NOT BUILT YET")
    k.go.click()
    t0 = time.time()
    while w._busy and time.time() - t0 < 30:
        qa.processEvents()
        time.sleep(0.02)
    settle(qa)
    cards = {x.world: x for x in sec.cards}
    ok("Open: _FL26Live is the open world, its card the open one, the Build tab shows it: %s / %r"
       % (w.project.recipe.get("world"), w.pages["Build"].state.text()),
       w.project.recipe.get("world") == "_FL26Live" and cards["_FL26Live"].r["open"]
       and not cards["_FL26Live"].r["kept"] and "_FL26Live" in w.pages["Build"].state.text()
       and "not built yet" in w.pages["Build"].state.text() and w.stack.currentWidget() is sec)
    # another world open again: the card is a kept one once more; its Delete takes it off the list only
    w.project.open(os.path.join(ms, "recipes", "_FL26Old.json"), copy=True)
    sec.refresh()
    settle(qa)
    k = {x.world: x for x in sec.cards}["_FL26Live"]
    MW.ask = lambda parent, title, text: asked.append((title, text)) or True
    k.delete.click()
    settle(qa)
    ok("Delete on the kept card: asked, off the list, its recipe file stays: %s" % asked[-1][1],
       "off the list" in asked[-1][1] and "_FL26Live" not in {x.world for x in sec.cards}
       and MW.gone_worlds(w) == [] and os.path.isfile(os.path.join(ms, "recipes", "_FL26Live.json")))

    # ---- rig kb8 G3 (10.12.2026, es; en too): the header's note and state lost their ends in a window
    # narrower than the screen; they take more lines now, whole
    sec._open_zipped = True
    sec.update_note()
    w.pages["Build"].state.setText("GigaPack 1.0 came from a zip and is built already: no Build needed. To play it")
    sec.update_bar()
    for width in (1920, 1360, 1100):
        w.resize(width, 860)
        settle(qa, 0.3)
        whole = [(x.text(), x.width(), x.height(), x.heightForWidth(x.width()))
                 for x in (sec.note, sec.world_state)]
        ok("header at %d: the note and the state whole (%s)" % (width, whole),
           all(x.wordWrap() and x.heightForWidth(x.width()) <= x.height() for x in (sec.note, sec.world_state)))
        if width == 1920:
            ok("... at 1920 on one line each (as high as with no limit: %s)" % [(x.heightForWidth(x.width()), x.heightForWidth(5000)) for x in (sec.note, sec.world_state)],
               all(x.heightForWidth(x.width()) == x.heightForWidth(5000) for x in (sec.note, sec.world_state)))
    w.close()


if __name__ == "__main__":
    main()
