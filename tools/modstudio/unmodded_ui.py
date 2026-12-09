"""the questions and boxes of Play the original game, Deactivate (My world) and Back to my mods
(unmodded.py does the switching). My world's card, Home and the GAME menu call these."""
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QDialog, QDialogButtonBox, QLabel, QScrollArea, QVBoxLayout,
                               QWidget)

from . import saves, unmodded as U
from .i18n import _
from .ui import ask, can_write, error, info, save_note, save_switch

CAREERS = lambda: _("Master League careers made with the world are for the world: do not load one while "
                    "the world is out of the game, and do not load a career of the original game while "
                    "the world is in. Start a new Master League after each switch.")


def taken_out(app):
    """the worlds the last switch took out while it holds (My world's cards say Put in the game)"""
    ini = app.ini() if app.game.ok() else None
    if not U.active(app.game, ini):
        return []
    st = U.load_state(app.game.sider_dir) or {}
    return list(st.get("worlds") or [])


def _careers(sw):
    line = sw.ask_text() if sw is not None else ""
    return (line + "\n\n" if line else "") + CAREERS()


def _running_ok(parent, app, title):
    g, s = app.game.running()
    return not g or ask(parent, title, _("The game is running. The change takes effect at the next start. "
                                         "Switch anyway?"))


def _apply(parent, app, ini, sw, reason):
    """the careers' folder, then sider.ini; the careers come back when sider.ini cannot be written"""
    try:
        sw.go()
    except saves.SaveError as e:
        error(parent, reason, str(e))
        return False
    try:
        app.save_ini(ini, reason)
    except BaseException:
        try:
            sw.undo()
        except Exception:
            pass
        raise
    return True


def _done(parent, app):
    """the pages follow sider.ini themselves (bus.ini_changed, app.save_ini); the header now"""
    app.update_header()


class OriginalDialog(QDialog):
    """Play the original game: what goes off, other people's mods as boxes (none ticked: they go off
    too), the careers"""

    def __init__(self, parent, game, c, sw):
        super().__init__(parent)
        self.setWindowTitle(_("Play the original game"))
        v = QVBoxLayout(self)
        worlds = U.worlds_in(game, c["ours"])
        head = _("The game starts as it came, with its own leagues and teams. Mod Studio switches off "
                 "everything of its own in sider.ini: %s, its modules and its content folders.") % (
            ", ".join(worlds) if worlds else _("no world is in the game"))
        head += "\n\n" + _("Nothing is deleted. GAME > Back to my mods puts it all back as it was.")
        t = QLabel(head)
        t.setWordWrap(True)
        t.setMinimumWidth(520)
        v.addWidget(t)
        self.boxes = []
        if c["others"]:
            v.addWidget(QLabel(_("Other mods in the game. Tick the ones to keep on (the rest go off too):")))
            inner = QWidget()
            iv = QVBoxLayout(inner)
            iv.setContentsMargins(4, 2, 4, 2)
            for e in c["others"]:
                b = QCheckBox(U.label(e.value))
                b.setToolTip(e.value)
                b.setChecked(False)
                b.value = e.value
                self.boxes.append(b)
                iv.addWidget(b)
            iv.addStretch(1)
            sc = QScrollArea()
            sc.setWidgetResizable(True)
            sc.setWidget(inner)
            sc.setMaximumHeight(320)
            sc.setMinimumHeight(min(320, 28 * len(self.boxes) + 12))
            v.addWidget(sc)
        w = QLabel(_careers(sw))
        w.setWordWrap(True)
        w.setObjectName("cardnote")
        v.addWidget(w)
        bb = QDialogButtonBox(QDialogButtonBox.Cancel)
        go = bb.addButton(_("Play the original game"), QDialogButtonBox.AcceptRole)
        go.setDefault(True)
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)

    def keep(self):
        return [b.value for b in self.boxes if b.isChecked()]


def play_original(parent, app):
    """GAME > Play the original game (no mods)..."""
    title = "Play the original game"
    ini = app.ini() if app.game.ok() else None
    if ini is None:
        error(parent, title, _("Choose the game folder first: Settings > Game folder."))
        return False
    if U.active(app.game, ini) == U.ORIGINAL:
        info(parent, title, _("The original game is on already. GAME > Back to my mods puts your mods back."))
        return False
    c = U.classify(app.game, ini)
    if not c["ours"] and not c["others"]:
        info(parent, title, _("No mod is switched on: the game is the original already."))
        return False
    if not can_write(parent, app.game):
        return False
    sw = save_switch(parent, app, None, title=title)
    if sw is None:
        return False
    d = OriginalDialog(parent, app.game, c, sw)
    if d.exec() != QDialog.Accepted or not _running_ok(parent, app, title):
        return False
    st = U.switch_off(app.game, ini, U.ORIGINAL, d.keep())
    if not _apply(parent, app, ini, sw, "Play the original game"):
        return False
    U.save_state(app.game.sider_dir, st)
    U.maps_off(app.game, st)
    U.edit_off(st, sw.result is not None)
    U.save_state(app.game.sider_dir, st)
    save_note(parent, sw)
    _done(parent, app)
    info(parent, title, _("The original game is on: start the game as always. %d lines of sider.ini are "
                          "switched off, nothing is deleted.") % len(st["off"]) + "\n\n" +
         _("GAME > Back to my mods puts them back on."))
    return True


def take_out(parent, app, world=None):
    """My world > Deactivate (0.5.0 beta 3: "Take out"; mato 09.12.2026: one button, Activate /
    Deactivate): the world and Mod Studio's modules off, other mods as they are"""
    title = "Deactivate"
    ini = app.ini() if app.game.ok() else None
    if ini is None:
        return False
    c = U.classify(app.game, ini)
    if not c["ours"]:
        info(parent, title, _("Nothing of Mod Studio's is in the game."))
        return False
    if not can_write(parent, app.game):
        return False
    sw = save_switch(parent, app, None, title=title)
    if sw is None:
        return False
    from .ui import shown_world
    name = shown_world(app, world) if world else ", ".join(U.worlds_in(app.game, c["ours"])) or _("the world")
    text = _("Deactivate %s? The game starts as it was before Mod Studio, with its own leagues.") % name + "\n\n" + \
        _("Mod Studio's modules go off with it, your other mods stay as they are. Nothing is deleted: the "
          "world stays on disk and here in My world, and Activate puts it back as it was.") + \
        "\n\n" + _careers(sw)
    if not ask(parent, title, text) or not _running_ok(parent, app, title):
        return False
    if not switch_out(parent, app, ini, sw, "Deactivate"):
        return False
    app.status(_("%s is deactivated. Activate on its card puts it back.") % name)
    return True


def switch_out(parent, app, ini, sw, reason):
    """the switch of Deactivate, asked already: Mod Studio's lines off in `ini`, the careers aside
    (sw), the maps without our lines, the note for Activate / Back to my mods. Delete of the world in
    the game makes it too, before the world goes (pages/roots.py). True when it is done"""
    st = U.switch_off(app.game, ini, U.TAKE_OUT)
    if not _apply(parent, app, ini, sw, reason):
        return False
    U.save_state(app.game.sider_dir, st)
    U.maps_off(app.game, st)
    U.edit_off(st, sw.result is not None)
    U.save_state(app.game.sider_dir, st)
    save_note(parent, sw)
    _done(parent, app)
    return True


def back(parent, app):
    """GAME > Back to my mods, and Put in the game of a world taken out: the lines the last switch
    put off, on again. When another world went in meanwhile only the other mods come back"""
    title = "Back to my mods"
    ini = app.ini() if app.game.ok() else None
    st = U.load_state(app.game.sider_dir) if ini is not None else None
    if not st or not U.pending(app.game, ini):
        U.drop_state(app.game.sider_dir) if st else None
        info(parent, title, _("There is nothing to put back: no mod was switched off with Play the original "
                              "game or Deactivate."))
        return False
    if not can_write(parent, app.game):
        return False
    now = saves.worlds_on(app.game, ini)
    only = "other" if now else None
    new = now[0] if now else ((st.get("worlds") or [None])[0])
    sw = save_switch(parent, app, new, title=title)
    if sw is None:
        return False
    what = _("Your mods go back on as they were before %s.") % (
        _("Play the original game") if st.get("mode") == U.ORIGINAL else _("Deactivate"))
    if only:
        what += "\n\n" + _("%s is in the game now, so it stays: only your other mods come back.") % ", ".join(now)
    if not ask(parent, title, what + "\n\n" + _careers(sw)) or not _running_ok(parent, app, title):
        return False
    on, notes = U.switch_back(app.game, ini, only)
    if not _apply(parent, app, ini, sw, "Back to my mods"):
        return False
    notes += U.maps_back(app.game, st, only)
    if st.get("edit") and only:
        notes.append(_("Your Edit data of before stays aside (%s): another world is in the game now. "
                       "Rename it back in the save folder when that world goes out.") % ", ".join(a for _n, a in st["edit"]))
    elif st.get("edit"):
        notes += U.edit_back(st)
    U.drop_state(app.game.sider_dir)
    save_note(parent, sw)
    _done(parent, app)
    text = _("Back as before: %d lines of sider.ini are on again.") % len(on)
    if notes:
        text += "\n\n" + "\n".join(notes[:20])
    info(parent, title, text)
    return True
