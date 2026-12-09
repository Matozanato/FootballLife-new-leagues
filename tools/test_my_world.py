r"""python tools/test_my_world.py

0.2.4 (mato 15.10., variant A): one section, My world, in place of Build and edit your world,
Import your world and NewLife Database.
  - the bar has five numbered items: Home, My world, Game content, Tools, Settings; Build, Import
    your world and NewLife Database still open (inside My world, with no tab lit);
  - My world shows a card for each world on disk: the one in the game green (IN THE GAME NOW)
    with Export / Rename / Delete, Delete asks for it too; another world has Put in the game, and
    pressing it switches that world on in sider.ini and turns its card green;
  - Cups is a real My world page; the previous tools remain accessible;
  - a card says "1 league · 1 new club", not "1 leagues" (B70);
  - + Add... tells a league package (.fl26pack, with its leagues to tick), a world zip and the
    NewLife Database folder apart.

The whole window in this process (QT_QPA_PLATFORM=offscreen), a fake game folder and APPDATA in
a temp folder. No game.
"""
import json, os, shutil, sys, tempfile, time, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.pop("FL26_DIR", None)
T = tempfile.mkdtemp(prefix="myworld-")
os.environ["APPDATA"] = os.path.join(T, "appdata")      # before modstudio.app reads it (APPDIR)
os.environ["FL26_SAVE_ROOT"] = os.path.join(T, "konami")  # Put in the game switches the save folder: a fake one

from test_world_manage import make_game, put

N = 0
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def settle(qa, secs=1.0):
    t0 = time.time()
    while time.time() - t0 < secs:
        qa.processEvents()
        time.sleep(0.02)


def main():
    try:
        run()
    finally:
        shutil.rmtree(T, ignore_errors=True)
    print("test_my_world: ok (%d)" % N)


def run():
    from PySide6.QtWidgets import QApplication, QPushButton
    from PySide6.QtGui import QColor
    qa = QApplication.instance() or QApplication([])
    from modstudio import app as A, theme, worlds as WL
    from modstudio.pages import myworld as M, builder as PB, install as PI
    pi_errors = []                           # Import your world: "choose the game folder first" ...
    PI.error = lambda parent, title, text, *a, **k: pi_errors.append(text)
    PB.ask = lambda *a, **k: False           # "unpack the game's tables?" (NewLife, no tables here): no
    from modstudio import saves as SV, ui as U
    SV.game_running = lambda: False          # the fake save folder: whatever runs on this PC
    from modstudio import game as G
    G.Game.running = staticmethod(lambda: (False, False))   # rename/delete: the real game may run on this PC
    from modstudio.pages import roots as RPm
    RPm.error = lambda parent, title, text: (_ for _ in ()).throw(AssertionError("error box: %s: %s" % (title, text)))
    notes = []
    U.info = lambda parent, title, text: notes.append(text)
    put(os.path.join(os.environ["FL26_SAVE_ROOT"], "save", "ML00000000"), b"career of _FL26Live")
    theme.apply(qa)
    game = make_game(T)
    ms = os.path.join(os.environ["APPDATA"], "FL26ModStudio")
    os.makedirs(os.path.join(ms, "tables"))
    for x in ("_FL26Live", "_FL26Old"):         # Build's copies of their recipes (Project.copies_dir)
        put(os.path.join(ms, "recipes", x + ".json"), json.dumps({"world": x, "leagues": []}))
    # a Build stopped on an error leaves its work folder <world>.building behind (French UI test 18.10.:
    # it showed as one more world card, with Activate on it)
    put(os.path.join(game.livecpk_dir, "_FL26Live.building", "common", "etc", "pesdb", "Team.bin"), b"half")
    with open(os.path.join(ms, "settings.json"), "w", encoding="utf-8") as f:
        json.dump({"game": game.folder, "tables": os.path.join(ms, "tables"), "check_updates": False}, f)
    ok("the window's settings are in the temp APPDATA", A.APPDIR == ms)
    w = A.Main()
    w.resize(1400, 860)
    w.show()
    settle(qa, 0.5)

    # ---- the bar
    texts = [b.text() for b in w.nav_group.buttons()]
    ok("the bar: five numbered items, %s" % texts,
       texts == ["1. Home", "2. My world", "3. Game content  ▾", "4. Tools  ▾", "5. Settings"])
    ok("no Build and edit your world / Import your world / NewLife Database in the bar",
       not any(k in w.nav_buttons for k in ("Build", "Import", "NewLife")))
    # B82 (16.10.): Build is the first tab of My world; the others still open inside it with no tab lit
    for name in ("Build", "Install", "NewLife", "Packages", "NewLeagues"):
        w.open_page(name)
        qa.processEvents()
        sec = w.my_world
        lit = [n for n, b in sec.tab_btn.items() if b.isChecked()]
        ok("%s still opens, inside My world, %s" % (name, "as the lit Build tab" if name == "Build" else "with no tab lit"),
           w.stack.currentWidget() is sec and sec.tabs.currentWidget() is w.holder_of[name]
           and lit == (["Build"] if name == "Build" else [])
           and w.nav_buttons["World"].isChecked())
    ok("B82: Build is the first tab", list(sec.tab_btn) [0] == "Build")
    w.open_page("Leagues")
    qa.processEvents()
    ok("Leagues is the lit tab of My world", w.my_world.tab_btn["Leagues"].isChecked())
    ok("the tabs include a real Cups page",
       [b.text() for b in w.my_world.tab_btn.values()]
       == ["Build", "Leagues", "Clubs", "Players", "Kits", "Stadiums", "Cups"])
    w.my_world.tab_btn["Cups"].click()
    qa.processEvents()
    ok("Cups opens as the lit page in My world",
       w.my_world.tabs.currentWidget() is w.holder_of["Cups"]
       and w.my_world.tab_btn["Cups"].isChecked())
    ok("Cups has domestic editors and Continental",
       [w.page("Cups").tabs.tabText(i) for i in range(3)]
       == ["Game Countries", "Our Countries", "Continental"])
    continental = w.page("Cups").continental_section["editor"]
    ok("Continental has Competitions and integrated Qualification",
       [continental.tabs.tabText(i) for i in range(2)] == ["Competitions", "Qualification"]
       and continental.confederation.count() == 6)
    # All previous tools remain reachable, with Pre-season outside the new Cups page.
    tools = []
    w.page("NewLeagues").preseason = lambda: tools.append("preseason")
    from PySide6.QtWidgets import QToolButton
    more = next(b for b in w.page("Leagues").findChildren(QToolButton)
                if b.menu() and any(a.text() == "Pre-season cups" for a in b.menu().actions()))
    more.menu().actions()[0].trigger()
    ok("Pre-season cups remains accessible from Leagues > More", tools == ["preseason"])
    ok("Competition names remains in More and Trophies has its own Game content page",
       "Competition names" in {a.text() for a in more.menu().actions()} and "Trophies" in w.pages
       and w.section_of["Trophies"] == "Trophies")
    w.open_page("Build")
    qa.processEvents()
    ok("opening Build unchecks Cups", not w.my_world.tab_btn["Cups"].isChecked())
    w.open_page("Leagues")
    settle(qa, 1.0)

    # ---- the cards
    sec = w.my_world
    cards = {c.world: c for c in sec.cards}
    ok("a card for each world on disk, the live one first, none for a Build's work folder: %s" % list(cards),
       list(cards) == ["_FL26Live", "_FL26Old"])
    ok("the world in the game is the open one", w.project.recipe.get("world") == "_FL26Live")
    live = cards["_FL26Live"]
    ok("the live card: worldlive, IN THE GAME NOW", live.objectName() == "worldlive"
       and "IN THE GAME NOW" in live.eyebrow.text())
    ok("the live card is 420 x 120", (live.width(), live.height()) == (M.CARD_W, M.CARD_H))
    pic = live.grab().toImage()
    ok("its border is the theme's green", QColor(pic.pixel(0, pic.height() // 2)).name().lower()
       == QColor(theme.GOOD).name().lower())
    ok("its background is the live green", QColor(pic.pixel(pic.width() // 2, 4)).name().lower()
       == QColor(theme.LIVE_BG).name().lower())
    btns = [b.text() for b in live.findChildren(QPushButton)]
    # 0.5.0: its first button takes it out of the game (unmodded.py; mato 09.12.2026: Deactivate, the
    # same button as Activate); IN THE GAME NOW and the green card say it is live
    ok("the live card has Deactivate / Export / Rename / Delete: %s" % btns,
       # (offscreen has no theme font: its wider words can take the signs off, fit_buttons)
       any(t in btns for t in ("⇪ Export...", "Export...")) and all(t in btns for t in ("Rename", "Delete"))
       and live.go.text().endswith("Deactivate")
       and live.go.isEnabled())
    fit = [(b.text(), b.geometry().right(), b.width(), b.fontMetrics().horizontalAdvance(b.text()))
           for b in (live.go, live.export, live.rename, live.delete)]
    # offscreen has no theme font: the words are measured against Export's, which fits on screen
    ok("the live card's buttons are inside it, each word inside its button: %s" % fit,
       all(r < M.CARD_W for _t, r, wd, adv in fit) and all(adv <= wd for _t, r, wd, adv in fit))
    # UI test fr 30.11.2026: "⏏  Retirer" touched its button's edge, "⇪ Exporter..." lost its dots. With
    # words too long for the card the signs go, the words stay whole
    was = (live.go.text(), live.export.text())
    live.go.setText("⏏  Retirer du jeu maintenant")
    live.export.setText("⇪ Exporter ce monde...")
    live.fit_buttons()
    ok("words too long for the card: the buttons lose their signs, not their words (%s / %s)"
       % (live.go.text(), live.export.text()),
       live.go.text() == "Retirer du jeu maintenant" and live.export.text() == "Exporter ce monde...")
    # FL Testovi k050e fr: "Mettre dans le jeu" without its sign still did not fit ("RE DANS LI"):
    # the sides of the buttons get narrower, then the letters smaller, until the row is in the card
    live.go.setText("▶  Mettre dans le jeu maintenant")
    live.export.setText("⇪ Exporter ce monde...")
    live.rename.setText("Renommer ce monde")
    row = (live.go, live.export, live.rename, live.delete)

    def wide():
        for b in row:
            b.ensurePolished()
        return sum(b.sizeHint().width() for b in row) + 18
    before = wide()
    live.fit_buttons()
    after = wide()
    # (offscreen's font is wider than the theme's: the row may still not fit here, it gets narrower)
    ok("a row still too wide without the signs: the buttons get narrower, words whole (%d -> %d)"
       % (before, after), after < before - 40 and "padding" in live.go.styleSheet()
       and live.go.text() == "Mettre dans le jeu maintenant")
    for b in row:
        b.setStyleSheet("")
    live.rename.setText("Rename")
    live.go.setText(was[0])
    live.export.setText(was[1])
    # mato 09.12.2026: Delete works on the world in the game too (Vicentico12: uninstall a world). A press
    # asks once, with the copy as a tick (off); No deletes nothing
    from modstudio.pages import roots as RP0
    said, keep = [], RP0.ask_box
    RP0.ask_box = lambda parent, title, text, box, checked=False: (said.append((title, text, box, checked)), (False, False))[1]
    try:
        live.delete.click()
    finally:
        RP0.ask_box = keep
    ok("Delete on the world in the game asks (the game as before Mod Studio, a copy only if ticked); No keeps it: %s"
       % [(t, b, c) for t, _x, b, c in said],
       live.delete.isEnabled() and "before Mod Studio" in live.delete.toolTip() and len(said) == 1
       and said[0][0] == "Delete world" and "as it was before Mod Studio" in said[0][1]
       and "Keep a copy" in said[0][2] and said[0][3] is False
       and live.world in WL.live(sec.app.game)
       and os.path.isdir(os.path.join(sec.app.game.sider_dir, "livecpk", live.world)))
    old = cards["_FL26Old"]
    ok("the other world: worldcard, NOT IN THE GAME, Activate",
       old.objectName() == "worldcard" and old.eyebrow.text() == "NOT IN THE GAME"
       and old.go.text().endswith("Activate") and old.go.isEnabled() and old.delete.isEnabled())
    ok("+ New world after the cards", sec.new_world.text() == "+ New world")
    ok("the counters: competitions and new countries", "/ 255" in sec.c_comps.text()
       and "/ 99" in sec.c_regions.text())
    ok("the Master League note in the header; one Build and install button only, on the Build tab (B82)",
       "Master League" in sec.note.text() and not hasattr(sec, "build") and hasattr(sec, "world_state"))

    # ---- Put in the game: the switch, then the cards again
    PB.ask = lambda *a, **k: True
    boxes = []
    M.info = lambda parent, title, text: boxes.append(("info", text))
    M.error = lambda parent, title, text: boxes.append(("error", text))
    old.go.click()
    # B104 (David, 17.10.): the switch runs in the background, the cards wait meanwhile, a box says the end
    ok("Put in the game: the cards wait (buttons off), the card says Switching _FL26Old on",
       sec._switching == "_FL26Old" and all(not c.isEnabled() for c in sec.cards)
       and any(c.world == "_FL26Old" and c.info.text() == "Switching _FL26Old on" for c in sec.cards))
    t0 = time.time()
    while sec._switching and time.time() - t0 < 60:
        qa.processEvents()
        time.sleep(0.02)
    settle(qa, 0.5)
    ok("Put in the game: over, the cards back on, a box says %s" % boxes,
       not sec._switching and all(c.isEnabled() for c in sec.cards)
       and len(boxes) == 1 and boxes[0][0] == "info"
       and boxes[0][1].startswith("_FL26Old is in the game now. Start a new Master League with it."))
    ok("Put in the game switched _FL26Old on in sider.ini, _FL26Live off", WL.live(game) == ["_FL26Old"])
    ok("its recipe is the open one now (the tabs change it)", w.project.recipe.get("world") == "_FL26Old")
    bp = w.page("Build")
    ok("the Build page under the cards is _FL26Old's now, not _FL26Live's: %r / %r"
       % (bp.what.text(), bp.state.text()),
       "World _FL26Old:" in bp.state.text() and "_FL26Live" not in bp.what.text() + bp.state.text())
    kr = os.environ["FL26_SAVE_ROOT"]
    ok("Put in the game switched the save folder: _FL26Live's career in save__FL26Live, save is _FL26Old's",
       open(os.path.join(kr, "save__FL26Live", "ML00000000"), "rb").read() == b"career of _FL26Live"
       and os.path.isdir(os.path.join(kr, "save")) and not os.listdir(os.path.join(kr, "save")))
    ok("the first time the player is told where the careers are", len(notes) == 1 and "save__FL26Live" in notes[0])
    st = w.page("Settings")
    st.refresh()
    ok("Settings: Each world keeps its own careers, on", st.per_world.isChecked())
    st.per_world.setChecked(False)
    ok("Settings: unticked, the setting is off", w.settings.get(SV.SETTING) is False)
    st.per_world.setChecked(True)
    cards = {c.world: c for c in sec.cards}
    ok("the cards follow: _FL26Old green and first", sec.cards[0].world == "_FL26Old"
       and cards["_FL26Old"].objectName() == "worldlive" and cards["_FL26Live"].objectName() == "worldcard"
       and cards["_FL26Live"].go.isEnabled() and cards["_FL26Old"].go.text().endswith("Deactivate"))

    # ---- B116 (jibibi 17.10.): two worlds on in sider.ini (edited by hand) -- the live cards offer
    # Keep only this one (they all said Active with the button off: no way back to one world)
    ini = game.ini_path
    lines = open(ini, encoding="utf-8").read().splitlines()
    lines = [l.lstrip(";# " + chr(9)) if "cpk.root" in l and "_FL26Live" in l else l for l in lines]
    open(ini, "w", encoding="utf-8").write(chr(10).join(lines) + chr(10))
    sec.refresh()
    cards = {c.world: c for c in sec.cards}
    ok("B116: two worlds on, both cards green with Keep only this one (on): %s"
       % [(c.world, c.go.text(), c.go.isEnabled()) for c in sec.cards],
       sorted(WL.live(game)) == ["_FL26Live", "_FL26Old"]
       and all(cards[x].objectName() == "worldlive" and cards[x].go.text().endswith("Keep only this one")
               and cards[x].go.isEnabled() for x in ("_FL26Live", "_FL26Old")))
    boxes.clear()
    cards["_FL26Old"].go.click()
    t0 = time.time()
    while sec._switching and time.time() - t0 < 60:
        qa.processEvents()
        time.sleep(0.02)
    settle(qa, 0.5)
    cards = {c.world: c for c in sec.cards}
    ok("B116: Keep only this one left _FL26Old alone in the game, its card live again: %s / %s"
       % (WL.live(game), boxes),
       WL.live(game) == ["_FL26Old"] and cards["_FL26Old"].go.text().endswith("Deactivate")
       and cards["_FL26Live"].go.text().endswith("Activate")
       and len(boxes) == 1 and boxes[0][0] == "info")
    ok("B116: the save folder stayed _FL26Old's (no swap to itself)",
       os.path.isfile(os.path.join(kr, "save__FL26Live", "ML00000000")) and not os.listdir(os.path.join(kr, "save")))

    # ---- Rename on a card: in the background, the cards wait meanwhile (B66) and keep their order (B75)
    from modstudio.pages import roots as RP
    from PySide6 import QtWidgets
    RP.ask = lambda *a, **k: True
    QtWidgets.QInputDialog.getText = staticmethod(lambda *a, **k: ("_FL26Live2", True))
    before = [c.world for c in sec.cards]
    sec.rename("_FL26Live")
    ok("Rename on a card: the cards wait (buttons off), the card says Renaming _FL26Live...",
       sec._renaming == "_FL26Live" and all(not c.rename.isEnabled() and not c.export.isEnabled() for c in sec.cards)
       and any(c.world == "_FL26Live" and c.info.text() == "Renaming _FL26Live..." for c in sec.cards))
    t0 = time.time()
    while sec._renaming and time.time() - t0 < 60:
        qa.processEvents()
        time.sleep(0.02)
    settle(qa, 0.5)
    after = [c.world for c in sec.cards]
    ok("Rename on a card: done, the renamed card in the same place: %s -> %s" % (before, after),
       not sec._renaming and after == [x.replace("_FL26Live", "_FL26Live2") for x in before]
       and all(c.rename.isEnabled() for c in sec.cards))

    # ---- + Add...
    pk = os.path.join(T, "SerieCD.fl26pack")
    with zipfile.ZipFile(pk, "w") as z:
        z.writestr("manifest.json", json.dumps({
            "format": "fl26pack", "format_version": 1, "name": "Serie C+D", "version": "1",
            "leagues": [{"name": "Serie C", "country": "Italy", "clubs": 20},
                        {"name": "Serie D", "country": "Italy", "clubs": 18}]}))
    wz = os.path.join(T, "FL26-Modpack.zip")
    with zipfile.ZipFile(wz, "w") as z:
        z.writestr("SiderAddons/livecpk/_FL26Modpack/fl26world.txt", "world _FL26Modpack\n")
    nl = os.path.join(T, "NewLife 1.5")
    for f in ("players.csv", "clubs.csv", "newlife.json"):
        put(os.path.join(nl, "NewLife-1.5", f), "x")
    nz = os.path.join(T, "nl15-whole.zip")
    with zipfile.ZipFile(nz, "w") as z:
        for f in ("players.csv", "clubs.csv", "newlife.json"):
            z.writestr(f, "x")
    other = os.path.join(T, "ball.zip")
    with zipfile.ZipFile(other, "w") as z:
        z.writestr("ball/config.txt", "x")
    ok("kind_of: .fl26pack", M.kind_of(pk) == ("pack", pk))
    ok("kind_of: world zip", M.kind_of(wz) == ("world", wz))
    ok("kind_of: NewLife folder (one level deeper too)", M.kind_of(nl) == ("newlife", nl))
    ok("kind_of: NewLife in one zip", M.kind_of(nz)[0] == "newlife-zip")
    ok("kind_of: any other zip goes to Import your world", M.kind_of(other) == ("mod", other))
    ok("kind_of: not there", M.kind_of(os.path.join(T, "nope.zip"))[0] == "")
    card = {"world": "_FL26X", "title": "_FL26X", "built": True, "when": "", "open": False, "live": False}
    ok("B70: a card says 1 league · 1 new club, not 1 leagues · 1 new clubs: %s"
       % M.info_text(dict(card, leagues=1, clubs=1)), M.info_text(dict(card, leagues=1, clubs=1)) == "1 league · 1 new club")
    ok("and 2 leagues · 0 new clubs", M.info_text(dict(card, leagues=2, clubs=0)) == "2 leagues · 0 new clubs")
    d = M.AddDialog(sec, sec.card_title())
    ok("the window: Add to <world>", d.windowTitle() == "Add to _FL26Old")
    ok("Add is off until something is picked", not d.add.isEnabled())
    d.pick(pk)
    ok("a package: Found: league package, 2 leagues, 38 clubs: %s" % d.found.text(),
       d.kind == "pack" and 'league package "Serie C+D" (2 leagues, 38 clubs)' in d.found.text())
    ok("its leagues to tick, all ticked", d.picked() == ["Serie C", "Serie D"])
    ok("Add on", d.add.isEnabled())
    big = os.path.join(T, "Modpack86.fl26pack")
    with zipfile.ZipFile(big, "w") as z:
        z.writestr("manifest.json", json.dumps({
            "format": "fl26pack", "format_version": 1, "name": "FL26 Modpack leagues", "version": "0.2.2",
            "leagues": [{"name": "League %d" % i, "country": "Land", "clubs": 16} for i in range(86)]}))
    d.pick(big)
    d.show()
    settle(qa, 0.3)
    avail = d.screen().availableGeometry().height()
    ok("86 leagues (David, 17.10.): the window fits the screen (%d of %d), the leagues scroll, Add is shown"
       % (d.frameGeometry().height(), avail),
       len(d.picked()) == 86 and d.frameGeometry().height() <= avail
       and d.ticks_box.verticalScrollBar().maximum() > 0 and d.add.isVisible())
    d.hide()
    d.pick(pk)
    d.pick(wz)
    ok("a world zip: Found: a world zip", d.kind == "world" and "world zip" in d.found.text()
       and d.ticks.count() == 0 and d.add.isEnabled())
    d.pick(nl)
    ok("the NewLife folder: Found: NewLife Database", d.kind == "newlife" and "NewLife Database" in d.found.text())
    d.pick(nz)
    ok("NewLife in one zip: unpack it first, Add off", d.kind == "" and not d.add.isEnabled()
       and "unpack" in d.found.text())
    d.pick(other)
    ok("anything else: Import your world looks inside", d.kind == "mod" and d.add.isEnabled())
    d.pick(wz)
    ip = w.page("Install")
    installed, real_check = [], ip.final_check
    ip.final_check = lambda world: installed.append(world)
    d.go()
    qa.processEvents()
    ok("Add with a world zip opens Import your world inside My world",
       w.stack.currentWidget() is sec and sec.tabs.currentWidget() is w.holder_of["Install"])
    # 07.11. (mato): the one button installs the world zip too, nothing more to press
    t0 = time.time()
    while not installed and time.time() - t0 < 120:
        qa.processEvents()
        time.sleep(0.02)
    settle(qa, 0.5)
    ip.final_check = real_check
    # 10.11.2026: the switch stopped on "the module pack is missing" (no out/lbpack) and the error box
    # went nowhere -- the box's text is in the line now
    ok("and installs it, to its end check: %s %s" % (installed, pi_errors[-1:] if not installed else ""),
       len(installed) == 1 and WL.live(game) == installed)
    # jibibi 17.10.: the NewLife Database took him twenty minutes to find under More
    ok("NewLife Database has its own button by + Add...: %r" % sec.newlife_btn.text(),
       sec.newlife_btn.isVisible() and sec.newlife_btn.text() == "NewLife Database")
    opened, real = [], w.open_page
    w.open_page = lambda name: opened.append(name)    # the page itself is test 6's (with no tables here it sends on to Settings)
    sec.newlife_btn.click()
    w.open_page = real
    ok("the button opens the NewLife page, as More > NewLife Database does: %s" % opened, opened == ["NewLife"])
    d.deleteLater()

    # the row of world cards folds away and stays folded (Xxspedd, 17.10.)
    ok("the world cards show at first", not sec.cards_area.isHidden() and "▾" in sec.fold.text())
    sec.fold.click()
    qa.processEvents()
    ok("Worlds folds them away, and the settings keep it",
       sec.cards_area.isHidden() and "▸" in sec.fold.text() and w.settings.get("cards_folded") is True)
    sec.fold.click()
    qa.processEvents()
    ok("and opens them again", not sec.cards_area.isHidden() and w.settings.get("cards_folded") is False)

    # ---- B123 (Vicentico, 17.10.): after Import your world switched a zip's world on, Leagues and the
    # other tabs still showed the world in the game before it until Mod Studio started again
    # (since 07.11. the world zip above is in the game now, + Add... installed it; it brings no recipe,
    # so the open one is still the world before it)
    live_now = WL.live(game)[0]
    was = w.project.recipe.get("world")
    other = next(c.world for c in sec.cards if c.world not in (live_now, was))
    ok("B123: before, the open recipe is not %s (%s, %s in the game)" % (other, was, live_now), was != other)
    checked = []
    ip.final_check = lambda world: checked.append(world)
    # This fake-game test checks the UI recipe refresh, not the distribution pack.
    # A source checkout need not have out/lbpack (install_modules otherwise fails first).
    from unittest.mock import patch
    import threading
    from modstudio import checks as CK
    read_on, real_ready = [], CK.ready_check

    def ready(g, world):
        read_on.append(threading.current_thread() is threading.main_thread())
        return real_ready(g, world)
    with patch("leaguebuilder.install_modules"), patch.object(CK, "ready_check", ready):
        ip.world_on({"world": other})
        t0 = time.time()
        while not checked and time.time() - t0 < 60:
            qa.processEvents()
            time.sleep(0.02)
        settle(qa, 0.3)
        ok("B123: the switch ran to its end check", checked == [other])
        # B419 (12.11.2026): the end check read the plan of a big world on the GUI thread, 3 s of a
        # window standing still. Its rows are read in the worker that reads the recipe
        ok("B419: what the end check shows was read in the worker, once (%s)" % read_on,
           read_on == [False] and ip.ready_rows and ip.ready_rows[0] == other)
        ip.final_check = real_check
        with patch.object(ip, "say", lambda *a, **k: None), patch.object(ip, "show_fix", lambda *a, **k: None),                 patch("modstudio.pages.install.info", lambda *a, **k: None), patch.object(ip, "edit_check", lambda *a: None):
            ip.final_check(other)
        ok("B419: ... and the end check takes those rows, it reads nothing itself (%s)" % read_on,
           read_on == [False] and ip.ready_rows is None)
        ip.final_check = lambda world: checked.append(world)
    ok("B123: %s is in the game" % other, WL.live(game) == [other])
    ok("B123: its recipe is the open one now, not %s's (the tabs show its leagues)" % live_now,
       w.project.recipe.get("world") == other)
    bp = w.page("Build")
    bp.refresh()
    ok("B123: the Build page says %s: %r" % (other, bp.state.text()),
       ("World %s:" % other) in bp.state.text() and live_now not in bp.what.text() + bp.state.text()
       and (not was or was == other or was not in bp.what.text() + bp.state.text()))
    from PySide6.QtWidgets import QMessageBox
    with patch.object(w.page("Cups"), "has_drafts", return_value=True), \
            patch.object(QMessageBox, "exec", return_value=QMessageBox.Cancel):
        ok("closing warns about unapplied cup drafts and Cancel keeps the window open", not w.close() and w.isVisible())
    w.close()
    qa.processEvents()


if __name__ == "__main__":
    main()
