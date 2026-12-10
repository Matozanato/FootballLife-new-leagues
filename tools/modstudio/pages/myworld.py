"""My world (0.2.4, variant A of the mockups, mato 15.10.): one section for your world instead of
Build and edit your world, Import your world and NewLife Database.

    header   MY WORLD; the competitions and new countries of the world in the game against the
             game's limits; Build and install (the Build page's own button)
    cards    every world on disk (livecpk\\_FL26...): the one in the game green, Put in the game on
             the others; Export / Rename / Delete on each; + New world
    tabs     the pages that change the open world (Leagues, Clubs, Players, Kits, Stadiums, Cups);
             Cups embeds domestic and continental editors; + Add... and More on the right

Nothing here builds, switches, exports, renames, deletes or installs by itself: the buttons call
what the pages already do (Build: build_all, do_on, do_export, new_world; Content folders:
rename_world, delete_world; League packages: add_pack; Import your world: look; NewLife: load).
"""
import bigjson
import fnmatch, json, os, time, zipfile

from PySide6.QtCore import QSize, Qt, QTimer
from PySide6.QtGui import QCursor, QGuiApplication
from PySide6.QtWidgets import (QCheckBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel, QMenu,
                               QPushButton, QScrollArea, QStackedWidget, QToolButton, QVBoxLayout, QWidget)

import leaguebuilder as B
from .. import filecache, installer as I, letgo, procstat, theme, worlds as WL
from ..i18n import _
from ..ui import ask, can_write, denied, error, info, next_turn, run_job
from ..ui import shown_world

PLAN = "leaguebuilder-plan.json"
# competitions the game has room for: B.W.CID_MAX, read when it is needed -- 255, or 1023 once the
# game's caps set has the cidwide step (leaguebuilder.use_game)
NEW_COUNTRIES = B.REGION_LAST - B.REGION_FIRST + 1      # regions for new countries (29..127: 99)
CARD_W, CARD_H, NEW_W = 420, 120, 140
KINDS = "world zip (Modpack) · .fl26pack (league package) · NewLife Database (folder or zips)"


def new_countries():
    """regions for new countries in the game chosen now: 99 (29..127), 227 (29..255) with an FL
    2027 caps set that has the regions step (leaguebuilder.use_regions)"""
    return B.REGION_LAST - B.REGION_FIRST + 1


# ---- worlds deleted with their leagues kept ----------------------------------------------------
# rig kb8 G2 (10.12.2026): after Delete the world's card said NOT BUILT YET while its recipe was the
# open one, and went with the next Activate of another world -- and with it the way back the Delete
# box promises ("Your leagues stay in Mod Studio ... so you can build it again"). Delete remembers it
# here, per game folder: {world, title, path of its recipe}; its card stays, with Open on it.
GONE = "deleted_worlds"


def _game_key(game):
    return os.path.normcase(os.path.abspath(game.folder or ""))


def gone_worlds(app, disk=None):
    """the deleted worlds of the game chosen now whose recipe is still on disk, and which are not
    built again (on disk once more: an ordinary card)"""
    g = app.game
    if not g.ok():
        return []
    keep = (app.settings.get(GONE) or {}).get(_game_key(g)) or []
    on = {w.lower() for w in (WL.worlds(g) if disk is None else disk)}
    return [x for x in keep if isinstance(x, dict) and x.get("world") and x["world"].lower() not in on
            and os.path.isfile(str(x.get("path") or ""))]


def _keep_gone(app, rows):
    allg = dict(app.settings.get(GONE) or {})
    if rows:
        allg[_game_key(app.game)] = rows
    else:
        allg.pop(_game_key(app.game), None)
    app.settings[GONE] = allg
    try:
        app.save_settings()
    except Exception:
        pass


def remember_gone(app, world, title, path):
    """Delete took the world off the disk; its recipe at path stays (nothing when there is none)"""
    if not path or not os.path.isfile(path):
        return
    rows = [x for x in gone_worlds(app) if x["world"].lower() != world.lower()]
    rows.append({"world": world, "title": title, "path": os.path.abspath(path)})
    _keep_gone(app, rows)


def forget_gone(app, world):
    _keep_gone(app, [x for x in gone_worlds(app) if x["world"].lower() != world.lower()])


def recipe_path(app, world):
    """the file the world's leagues are in: the open recipe's own file (saved first) when it is the open
    world, else the copy the last Build kept"""
    P = app.project
    if str(P.recipe.get("world") or "").strip().lower() == world.lower():
        P.autosave()
        if P.path:
            return P.path
    return os.path.join(P.copies_dir(), world + ".json")


# ---- what the cards and the header say -------------------------------------------------------
def world_rows(app):
    """the cards, in order: the world in the game first, then the others on disk newest first, then the open
    world when it is not built yet. Each a dict: world, title (a ready world's pack name), live,
    built, zipped (from Import your world), open (the world the tabs change), when (built),
    exportable, and leagues / clubs when the open recipe says them"""
    g, P = app.game, app.project
    ok = g.ok()
    disk = WL.worlds(g) if ok else []
    live = WL.live(g) if ok else []
    open_w = str(P.recipe.get("world") or "").strip()
    def age(w):
        try:
            return -os.path.getmtime(os.path.join(g.livecpk_dir, w))
        except OSError:
            return 0
    names = sorted(disk, key=lambda w: (w not in live, age(w), w.lower()))
    if open_w and open_w.lower() not in {w.lower() for w in disk}:
        names.append(open_w)
    gone = {x["world"]: x for x in gone_worlds(app, disk)} if ok else {}
    for w in gone:
        if w.lower() not in {n.lower() for n in names}:
            names.append(w)
    rows = []
    for w in names:
        built = w in disk
        d = os.path.join(g.livecpk_dir, w) if ok else ""
        zipped = built and I.ready_world(g, w)
        # 21.11.2026: the pack's name ("GigaPack 1.0") also once it is made editable or built here,
        # not only while it is the zip's ready world (worlds.pack_name); the folder name stays
        pack = WL.pack_name(g, w, P.recipe) if ok else ""
        if w in gone and w != open_w:
            pack = gone[w].get("title") or pack
        try:
            when = time.strftime("%d.%m. %H:%M", time.localtime(os.path.getmtime(d))) if built else ""
        except OSError:
            when = ""
        r = {"world": w, "title": pack or w, "live": w in live, "many": len(live) > 1, "built": built,
             "zipped": zipped,
             "open": w == open_w, "when": when,
             "exportable": built and os.path.isfile(os.path.join(d, I.WORLD_FILE)),
             # a deleted world's recipe, for Open on its card (not when it is the open world)
             "kept": gone[w]["path"] if w in gone and w != open_w else ""}
        if r["open"]:                    # Home's numbers of the open world
            # a group of clubs in no league is no league: apart.plan_numbers counts it apart too (B141:
            # the card said 81 while the world was open, 80 once it was not)
            r["leagues"] = sum(1 for L in P.recipe.get("leagues") or [] if not L.get("others"))
            r["clubs"] = sum(B.new_club_count(L) for L in P.recipe.get("leagues") or [])
        rows.append(r)
    return rows


def plan_summaries(game, worlds):
    """{world: leagues, new clubs and new countries of the built world, from its
    leaguebuilder-plan.json} (None without one), worked out again only when a file changes. A big
    world's plan takes seconds to read, and reading it holds the window too (10.11.): read in a
    process of its own (apart.numbers), called from a worker thread"""
    from .. import apart
    out, far = {}, []
    for w in worlds:
        path = os.path.join(game.livecpk_dir, w, PLAN)
        key = filecache.stamps([path])
        have = filecache.kept("myworld-plan", [path], key)
        if have:
            out[w] = have[0]
            continue
        # B480 round 3 (17.11.2026): a plan this process holds already (Make it editable and Build
        # read the world's plan for the pages) is counted here, in a moment. The plan process reads
        # it again from the disk: the GigaPack's is 2 GB in memory, and two of them at once (two
        # refreshes after Make it editable) with 2 GB free stood the whole PC still for seconds --
        # the window 3.5 s, the exe test of beta4r
        held = filecache.json_kept(path)
        if held is not None:
            try:
                got = apart.plan_numbers(held[0])
            except (AttributeError, KeyError, TypeError, ValueError):
                got = None
            else:
                filecache.keep("myworld-plan", [path], key, got)
                out[w] = got
                continue
        far.append((w, path, key))
    if far:
        for (w, path, key), got in zip(far, apart.numbers([x[1] for x in far])):
            filecache.keep("myworld-plan", [path], key, got)
            out[w] = got
    return out


def competitions(project):
    """how many competitions the world in the game has (the game's tables without one): the rows
    of Leagues > More > Competition IDs (leaguebuilder.competition_ids); None when unknown"""
    room = competition_room(project)
    return room[0] if room else None


def competition_room(project):
    """(competitions the world in the game has, how many it can have), None when unknown. The room
    is what it has and the ids a Build can still give a new league or cup: CID_FROM..255 (the low
    ones too for a world built with them, B159) without the game's own and the Conference League's.
    B279 (gianito9 29.10.): "212 / 255" on Modpack r12 while its Build found no free id -- the ids
    under 130 are the game's, a world never gets the 43 the old count promised."""
    worlds = project.world_tables()
    db = worlds[0] if worlds else project.base
    if not db:
        return None

    def make():
        have = {c[0] for c in B.competition_ids(db)}
        base = project.base
        if not base or os.path.abspath(base) == os.path.abspath(db):
            game = have
        else:
            game = {c[0] for c in B.competition_ids(base)}
        low = any(c < B.CID_FROM and c not in game for c in have)
        free = [c for c in B.W.cid_pool(B.CID_FROM, low) if c not in have and c != B.UECL_CID]
        return len(have), len(have) + len(free)
    paths = [os.path.join(d, "CompetitionRegulation.bin") for d in (db, project.base) if d]
    try:
        return filecache.by_files("myworld-room-%d" % B.W.CID_MAX, paths, make)
    except (OSError, ValueError):
        return None


def info_text(r, short=False):
    """the dim line of a card: only what is known. short: without the world's folder name"""
    bits = [r["world"]] if r["title"] != r["world"] and not short else []
    if r.get("leagues") is not None:        # B70: "1 leagues"
        bits.append(_("%d league") % 1 if r["leagues"] == 1 else _("%d leagues") % r["leagues"])
    if r.get("clubs") is not None:
        bits.append(_("%d new club") % 1 if r["clubs"] == 1 else _("%d new clubs") % r["clubs"])
    bits.append(_("built %s") % r["when"] if r["built"] and r["when"] else "" if r["built"] else _("not built yet"))
    if r["open"] and not r["live"]:
        bits.append(_("open here"))          # the tabs below change this one
    return " · ".join(b for b in bits if b)


def kind_of(path):
    """what + Add... was given: ("pack", path) a league package, ("newlife", folder) the NewLife
    Database (a release folder, or the folder of its NewLife-....zip parts), ("world", path) a
    world zip or folder, ("newlife-zip", path) a whole release packed in one zip (to unpack first),
    ("mod", path) anything else (Import your world looks inside); ("", path) when it is not there"""
    path = os.path.normpath(path.rstrip("\\/")) if path else ""
    if not path or not os.path.exists(path):
        return "", path
    if os.path.isdir(path):
        from .. import newlife as N
        if N.find(path):
            return "newlife", path
        for top, dirs, files in os.walk(path):
            if I.WORLD_FILE in files or any(WL.is_world(d) for d in dirs):
                return "world", path
            if top.count(os.sep) - path.count(os.sep) >= 3:
                dirs[:] = []
        return "mod", path
    low = path.lower()
    if low.endswith(".fl26pack"):
        return "pack", path
    if fnmatch.fnmatch(os.path.basename(low), "newlife-*.zip"):
        return "newlife", os.path.dirname(path)
    if low.endswith(".zip"):
        try:
            with zipfile.ZipFile(path) as z:
                names = [n.replace("\\", "/") for n in z.namelist()]
        except (zipfile.BadZipFile, OSError):
            return "mod", path
        base = {n.rsplit("/", 1)[-1].lower() for n in names}
        if {"newlife.json", "clubs.csv", "players.csv"} <= base:
            return "newlife-zip", path            # a whole release in one zip: the page reads folders
        if I.WORLD_FILE in base or any(WL.is_world(seg) for n in names for seg in n.split("/")[:-1]):
            return "world", path
    return "mod", path


# ---- the widgets -----------------------------------------------------------------------------
def carry_added(before, rec):
    """B146 (Tysonche35 18.10.): leagues added to a ready world from a zip before Make it editable
    went with the recipe read again from its plan. The ones of `before` (the recipe open till then)
    that the plan does not have go on at the end of `rec`; their names.
    B487 (pop1806 16.11.): a league of the plan renamed before it (Edit league...) was not in the
    plan under its new name, so it went on as an added one, a second league beside the plan's
    under the old name, with no players. It is the plan's league under the name given it now:
    renamed in `rec` as Edit league renames (project.rename_in: its players, the leagues under it,
    pre-season cups, packages, and built_as, so Build gives it the ids it has). Which league it was
    is told as Build tells it (leaguebuilder.build, built_as newest last; an old name a league of
    `before` still has is that league's own). The rest of `rec`'s league is the plan's, as for
    every league the plan has"""
    from ..project import rename_in
    have = {L.get("name") for L in rec.get("leagues") or []}
    now = {L.get("name") for L in (before or {}).get("leagues") or []}
    used = set()
    for L in (before or {}).get("leagues") or []:
        nm = L.get("name")
        if L.get("others") or not nm or nm in have:
            continue
        was = next((x for x in reversed(L.get("built_as") or []) if x in have and x not in now and x not in used),
                   None)
        if was is None:
            continue
        used.add(was)
        next(P for P in rec["leagues"] if P.get("name") == was)["name"] = nm
        rename_in(rec, was, nm)
    have = {L.get("name") for L in rec.get("leagues") or []}
    out = []
    for L in (before or {}).get("leagues") or []:
        if L.get("others") or not L.get("name") or L.get("name") in have:
            continue
        rec.setdefault("leagues", []).append(L)
        have.add(L["name"])
        out.append(L["name"])
    return out


def carry_edits(before, rec):
    """B487 (pop1806 16.11., "I changed players' names, it did not apply"): the players (Players
    page: names, squads, coaches) and the edit tab (game leagues, clubs, competitions, swaps)
    changed in a ready world before Make it editable went with the recipe read again from its
    plan. `before` was read from that same plan (app: fresh install, B468), so what it has other
    than the plan is the person's: those entries go into `rec`. Run after carry_added (a renamed
    league's players are under its new name in both). An entry the person took out entirely is
    not told from one never there: the plan's stays. Returns how many entries were carried"""
    n = 0
    pl = rec.setdefault("players", {})
    for k, v in ((before or {}).get("players") or {}).items():
        if pl.get(k) != v:
            pl[k] = v
            n += 1
    ed = rec.setdefault("edits", {})
    for kind, v in ((before or {}).get("edits") or {}).items():
        mine = ed.get(kind)
        if isinstance(v, dict) and isinstance(mine, dict):
            for k, x in v.items():
                if mine.get(k) != x:
                    mine[k] = x
                    n += 1
        elif isinstance(v, list) and isinstance(mine, list):
            new = [x for x in v if x not in mine]
            mine.extend(new)
            n += len(new)
        elif v != mine and v not in (None, {}, []):
            ed[kind] = v
            n += 1
    return n


def unstick(b):
    """B70: a menu button (Cups) whose menu item opened a window kept the look of the mouse over
    it -- the window took the mouse, the button never heard it leave -- so Cups stayed lit on the
    page opened next (Build details). Unless the mouse is on it, it is not under the mouse."""
    if b.underMouse() and not b.rect().contains(b.mapFromGlobal(QCursor.pos())):
        b.setAttribute(Qt.WA_UnderMouse, False)
        b.update()


class SubTabs(QStackedWidget):
    """the pages of My world, one at a time, under a row of tab buttons; League packages, Import a
    world zip and NewLife Database have no tab (More, + Add...): none is lit"""

    def __init__(self):
        super().__init__()
        self.buttons = {}                    # page holder -> its tab button

    def setCurrentWidget(self, w):
        super().setCurrentWidget(w)
        self.sync()

    def sync(self):
        for h, b in self.buttons.items():
            b.setChecked(h is self.currentWidget())


class LineLabel(QLabel):
    """a label of the header: one line when the window has room for it, else as many as it needs
    (word wrap) -- never cut off (rig kb8 G3, 10.12.2026)"""
    def __init__(self, *a):
        super().__init__(*a)
        self.setWordWrap(True)

    def sizeHint(self):
        s = super().sizeHint()
        m = self.contentsMargins()
        fm = self.fontMetrics()
        one = (max(fm.horizontalAdvance(self.text()), fm.boundingRect(self.text()).width())
               + m.left() + m.right() + 2 * self.margin() + 8)
        return QSize(max(s.width(), one), s.height())


class WheelRow(QScrollArea):
    """the row of world cards: the mouse wheel moves it left and right (it has no up and down)"""
    def wheelEvent(self, e):
        d = e.angleDelta()
        step = d.y() or d.x()
        if not step:
            return super().wheelEvent(e)
        bar = self.horizontalScrollBar()
        bar.setValue(bar.value() - step)
        e.accept()


class WorldCard(QFrame):
    """one world: IN THE GAME NOW on green; Active / Activate, Export, Rename, Delete"""

    def __init__(self, sec, r):
        super().__init__()
        self.r, self.world = r, r["world"]
        self.setObjectName("worldlive" if r["live"] else "worldcard")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setFixedSize(CARD_W, CARD_H)
        v = QVBoxLayout(self)
        v.setContentsMargins(12, 8, 10, 9)
        v.setSpacing(0)
        top = QHBoxLayout()
        top.setSpacing(8)
        txt = QVBoxLayout()
        txt.setSpacing(1)
        # 0.5.0: Deactivated (or Play the original game): Activate puts back exactly what went off
        # (unmodded.switch_back)
        taken = not r["live"] and r["world"] in getattr(sec, "_taken", ())
        eye = QLabel(("● " + _("IN THE GAME NOW")) if r["live"] else _("DEACTIVATED") if taken else
                     _("NOT IN THE GAME") if r["built"] else _("NOT BUILT YET"))
        eye.setObjectName("worldeyebrow")
        self.eyebrow = eye
        eye.setProperty("state", "live" if r["live"] else "")
        theme.caps(eye)
        txt.addWidget(eye)
        nr = QHBoxLayout()
        nr.setSpacing(8)
        self.name = QLabel()
        self.name.setObjectName("worldname")
        self.name.setToolTip(r["world"])
        nr.addWidget(self.name)
        if r["zipped"]:
            tag = theme.caps(QLabel(_("From zip")))
            tag.setObjectName("srctag")
            tag.setProperty("state", "zip")
            tag.setToolTip(_("A ready world, put in with Import your world (a world zip)"))
            nr.addWidget(tag, 0, Qt.AlignVCenter)
        nr.addStretch(1)
        txt.addLayout(nr)
        self.info = QLabel()
        self.info.setObjectName("cardnote")
        txt.addWidget(self.info)
        top.addLayout(txt, 1)
        v.addLayout(top)
        v.addStretch(1)
        bot = QHBoxLayout()
        bot.setSpacing(6)
        bot.addStretch(1)
        # every card says it: Active (green, the world in the game now) or Activate -- testers of the
        # 0.2.4 beta did not know which world was on (mato 16.10.)
        self.go = QPushButton(("● " + _("Active")) if r["live"] else ("▶  " + _("Activate")))
        self.go.setObjectName("go")
        self.go.setProperty("state", "live" if r["live"] else "")
        if r["live"] and r.get("many"):
            # B116 (jibibi 17.10.): two worlds switched on (sider.ini edited by hand) -- every live
            # card said Active with its button off, so My world had no way back to one world
            self.go.setText("▶  " + _("Keep only this one"))
            self.go.setCursor(Qt.PointingHandCursor)
            self.go.setToolTip(_("More than one world is switched on in sider.ini; only one should be. "
                                 "This one stays in the game, the others go out (they stay on disk)."))
            self.go.clicked.connect(lambda: sec.put_in_game(self.world))
        elif r["live"]:
            # 0.5.0 (Cam, NoobPilot 24.11.: how do I play without the world?): the world in the game
            # has the way out on its own card. mato 09.12.2026: one button, Activate turns into
            # Deactivate (beta 3 had a green "Take out" that looked like the old Active); the green
            # of the whole card says the world is in the game, the button is a plain one
            self.go.setText("⏏  " + _("Deactivate"))
            self.go.setObjectName("plain")
            self.go.setCursor(Qt.PointingHandCursor)
            self.go.setToolTip(_("This is the world in the game now. Deactivate it and the game starts as it was "
                                 "before Mod Studio, with its own leagues: the world and Mod Studio's modules "
                                 "are switched off, nothing is deleted, and Activate brings it back as it was."))
            self.go.clicked.connect(lambda: sec.take_out(self.world))
        elif taken:
            self.go.setText("▶  " + _("Activate"))
            self.go.setCursor(Qt.PointingHandCursor)
            self.go.setToolTip(_("Back in the game as it was before Deactivate: the same world, "
                                 "the same modules, its careers"))
            self.go.clicked.connect(lambda: sec.put_back(self.world))
        elif r["built"]:
            self.go.setCursor(Qt.PointingHandCursor)
            self.go.setToolTip(_("Switch this world on in sider.ini (the one in the game now goes out; it stays "
                                 "on disk). Start a new Master League with it."))
            self.go.clicked.connect(lambda: sec.put_in_game(self.world))
        elif r.get("kept"):
            # deleted, its leagues kept (rig kb8 G2): Open brings them to the tabs, Build and install
            # puts the world back in the game
            self.go.setText("▶  " + _("Open"))
            self.go.setCursor(Qt.PointingHandCursor)
            self.go.setToolTip(_("Deleted from the game; Mod Studio keeps its leagues. Open puts them on the "
                                 "tabs, then Build and install puts the world back in the game."))
            self.go.clicked.connect(lambda: sec.open_kept(self.world))
        else:
            self.go.setEnabled(False)
            self.go.setToolTip(_("Not built yet: Build and install first"))
        bot.addWidget(self.go)
        self.export = QPushButton("⇪ " + _("Export..."))
        self.export.setObjectName("blue")
        self.export.clicked.connect(lambda: sec.export(self.world))
        if not r["exportable"]:
            self.export.setEnabled(False)
            self.export.setToolTip(_("Not built yet: Build and install first"))
        else:
            self.export.setToolTip(_("One .zip of this world for another PC (Import your world installs it there)"))
        self.rename = QPushButton(_("Rename"))
        self.rename.clicked.connect(lambda: sec.rename(self.world))
        self.delete = QPushButton(_("Delete"))
        self.delete.setObjectName("danger")
        self.delete.clicked.connect(lambda: sec.delete(self.world))
        if r["live"]:
            # mato 09.12.2026: the world in the game is deleted too, the game left as before Mod Studio
            self.delete.setToolTip(_("Out of the game and off the disk: the game starts as it was before Mod "
                                     "Studio. A copy in Restore points only if you tick it"))
        elif r.get("kept"):
            self.delete.setToolTip(_("Off this list. Its leagues stay in their file: Open a world... opens them "
                                     "again."))
        elif not r["built"]:
            self.delete.setEnabled(False)
            self.delete.setToolTip(_("Nothing of it is on disk yet"))
        else:
            self.delete.setToolTip(_("Out of the game and off the disk; a copy in Restore points only if you tick it"))
        if r.get("kept"):
            self.rename.setEnabled(False)
            self.rename.setToolTip(_("Not built yet: Build and install first"))
        elif not r["built"]:
            self.rename.setToolTip(_("The name of a world not built yet: World name and file"))
        for b in (self.export, self.rename, self.delete):
            bot.addWidget(b)
        v.addLayout(bot)
        self.fit_buttons()
        self.set_title()
        self.set_note()

    def fit_buttons(self):
        """the row of buttons in the card's width: without their signs (⏏ ▶ ⇪) when the words are
        long (UI test fr, 30.11.2026: "⏏  Retirer" touched its button's edge, "⇪ Exporter..." lost its dots)"""
        row = [self.go, self.export, self.rename, self.delete]
        for b in row:
            b.ensurePolished()

        def width():
            return sum(b.sizeHint().width() for b in row) + 6 * (len(row) - 1)
        if width() > CARD_W - 24:
            for b in (self.go, self.export):
                t = b.text()
                if t[:1] in "⏏▶⇪":
                    b.setText(t[1:].lstrip())
        # FL Testovi k050e fr (30.11.2026): after Retirer the card's "Mettre dans le jeu" showed
        # "RE DANS LI" -- without its sign still too wide. Then the buttons' sides get narrower,
        # and last their letters a little smaller, until the row fits
        for style in ("padding-left: 7px; padding-right: 7px;",
                      "padding-left: 5px; padding-right: 5px; font-size: 9pt;",
                      "padding-left: 4px; padding-right: 4px; font-size: 8pt;"):
            if width() <= CARD_W - 24:
                break
            for b in row:
                b.setStyleSheet(style)
                b.ensurePolished()

    def set_note(self):
        """the dim line in the room the card has: whole, else without the folder name, else cut with
        "..."; the whole line stays in its tip (the UI tour, pt, 11.11.: "_FL26Megapack · 317
        campeonatos · 4494 clubes novos · construído 10.11. 10:49" was 20 pixels wider than the card)"""
        self.info.ensurePolished()
        fm, room = self.info.fontMetrics(), CARD_W - 30
        whole = info_text(self.r)
        text = whole
        if fm.horizontalAdvance(text) > room:
            text = info_text(self.r, short=True)
        if fm.horizontalAdvance(text) > room:
            text = fm.elidedText(text, Qt.ElideRight, room)
        self.info.setText(text)
        self.info.setToolTip(whole if text != whole else "")

    def set_title(self):
        room = CARD_W - 40 - (90 if self.r["zipped"] else 0)
        self.name.setText(self.name.fontMetrics().elidedText(self.r["title"], Qt.ElideRight, max(80, room)))

    def set_info(self, summ):
        """the leagues and new clubs of its plan, once they are read; the pack's name its plan keeps
        (pack_version) when nothing else named it"""
        if summ and summ.get("pack") and self.r["title"] == self.r["world"]:
            self.r["title"] = summ["pack"]
            self.set_title()
            self.set_note()
        if summ and self.r.get("leagues") is None:
            self.r.update(leagues=summ["leagues"], clubs=summ["clubs"])
            self.set_note()


class DropZone(QFrame):
    """the dashed box of + Add...: a file or folder dropped on it"""

    def __init__(self, on_path):
        super().__init__()
        self.on_path = on_path
        self.setObjectName("dropzone")
        self.setAcceptDrops(True)

    def _hot(self, on):
        self.setProperty("hot", bool(on))
        theme.repolish(self)

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()
            self._hot(True)

    def dragLeaveEvent(self, e):
        self._hot(False)

    def dropEvent(self, e):
        self._hot(False)
        paths = [u.toLocalFile() for u in e.mimeData().urls() if u.toLocalFile()]
        if paths:
            self.on_path(paths[0])


class AddDialog(QDialog):
    """+ Add...: one window for a world zip (Modpack), a league package and the NewLife Database;
    it says what it found, and Add hands it to the page that already does it"""

    def __init__(self, sec, name):
        super().__init__(sec)
        self.sec, self.app = sec, sec.app
        self.path, self.kind, self.where, self.man = None, "", "", None
        self.setWindowTitle(_("Add to %s") % name)
        self.setObjectName("adddialog")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setMinimumWidth(640)
        v = QVBoxLayout(self)
        v.setContentsMargins(22, 18, 22, 18)
        v.setSpacing(10)
        head = theme.caps(QLabel(_("Add to %s") % name))
        head.setObjectName("pagetitle")
        v.addWidget(head)
        self.drop = DropZone(self.pick)
        dv = QVBoxLayout(self.drop)
        dv.setContentsMargins(20, 22, 20, 20)
        dv.setSpacing(14)
        r = QHBoxLayout()
        r.addStretch(1)
        r.addWidget(QLabel(_("Drop it here or")))
        b1 = QPushButton(_("Choose a file..."))
        b1.clicked.connect(self.pick_file)
        b2 = QPushButton(_("Choose a folder..."))
        b2.clicked.connect(self.pick_folder)
        r.addWidget(b1)
        r.addWidget(b2)
        r.addStretch(1)
        dv.addLayout(r)
        k = QLabel(_(KINDS))
        k.setObjectName("cardnote")
        k.setAlignment(Qt.AlignCenter)
        dv.addWidget(k)
        v.addWidget(self.drop)
        self.found = QLabel("")
        self.found.setObjectName("found")
        self.found.setWordWrap(True)
        self.found.hide()
        v.addWidget(self.found)
        box = QWidget()
        self.ticks = QVBoxLayout(box)
        self.ticks.setContentsMargins(0, 0, 0, 0)
        self.ticks.setSpacing(6)
        # a package's leagues scroll: the Modpack's 86 pushed Add and Cancel below the screen (David, 17.10.)
        self.ticks_box = QScrollArea()
        self.ticks_box.setWidgetResizable(True)
        self.ticks_box.setFrameShape(QScrollArea.NoFrame)
        self.ticks_box.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.ticks_box.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        self.ticks_box.setWidget(box)
        scr = self.screen() or QGuiApplication.primaryScreen()
        self.ticks_box.setMaximumHeight(int((scr.availableGeometry().height() if scr else 900) * 0.45))
        self.ticks_box.hide()
        v.addWidget(self.ticks_box, 1)
        self.after = QLabel("")
        self.after.setObjectName("cardnote")
        self.after.setWordWrap(True)
        self.after.setTextFormat(Qt.RichText)
        self.after.hide()
        v.addWidget(self.after)
        bb = QHBoxLayout()
        bb.addStretch(1)
        cancel = QPushButton(_("Cancel"))
        cancel.clicked.connect(self.reject)
        self.add = QPushButton(_("Add"))
        self.add.setObjectName("blue")
        self.add.setStyleSheet("padding: 6px 22px;")
        self.add.setEnabled(False)
        self.add.clicked.connect(self.go)
        bb.addWidget(cancel)
        bb.addWidget(self.add)
        v.addLayout(bb)

    def pick_file(self):
        p, _f = QFileDialog.getOpenFileName(self, _("Choose a file..."), self.app.settings.get("add_dir", ""),
                                            _("World zip, league package, NewLife") + " (*.zip *.fl26pack *.7z);;"
                                            + _("All files") + " (*)")
        if p:
            self.pick(p)

    def pick_folder(self):
        p = QFileDialog.getExistingDirectory(self, _("Choose a folder..."), self.app.settings.get("add_dir", ""))
        if p:
            self.pick(p)

    def pick(self, path):
        """what it is, in one green line; a league package's leagues to tick"""
        self.path = path
        self.kind, self.where = kind_of(path)
        self.app.settings["add_dir"] = os.path.dirname(os.path.normpath(path))
        while self.ticks.count():
            w = self.ticks.takeAt(0).widget()
            if w is not None:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        self.ticks_box.hide()
        self.after.hide()
        self.man = None
        base = os.path.basename(self.where or path)
        state, text = "", ""
        if self.kind == "pack":
            import lbpackage as K
            try:
                self.man = K.manifest(path)
            except K.Error as e:
                self.kind, state, text = "", "err", _("Not a league package that can be read: %s") % e
            else:
                Ls = self.man.get("leagues") or []
                text = "✓ " + _('Found: league package "%s" (%d leagues, %d clubs)') % (
                    self.man.get("name") or base, len(Ls), sum(int(L.get("clubs") or 0) for L in Ls))
                # mato 07.11.: a package made on the other game (FL26 / FL 2027) says so before Add
                other = I.pack_wrong_game(self.app.game.folder if self.app.game else None, path, self.man)
                if other:
                    state, text = "err", text + "\n" + other
                for L in Ls:
                    c = QCheckBox("%s — %s, %d %s" % (L["name"], L.get("country", ""), int(L.get("clubs") or 0),
                                                           _("clubs")))
                    c.setChecked(True)
                    c.name = L["name"]
                    c.toggled.connect(self.count)
                    self.ticks.addWidget(c)
                self.ticks_box.setVisible(bool(Ls))
                same = (self.man.get("name") or "").strip().casefold()
                old = [p for p in K.packs(self.app.project.recipe).values()
                       if (p.get("name") or "").strip().casefold() == same]
                self.replaces = bool(old)
                self.count()
        elif self.kind == "world":
            text = "✓ " + _("Found: a world zip, %s. Install puts it in the game as a world of its own, "
                                 "nothing to build.") % base
        elif self.kind == "newlife":
            from .. import newlife as N
            parts = N.parts_in(N.find(self.where) or self.where)
            text = "✓ " + (_("Found: NewLife Database, %d parts in %s") % (len(parts), self.where) if parts else
                                _("Found: NewLife Database in %s") % self.where) + ". " + \
                _("Add opens it on the NewLife page: pick its leagues there.")
        elif self.kind == "newlife-zip":
            self.kind, state = "", "err"
            text = _("%s is the NewLife Database in one zip: unpack it, then Choose a folder... on what "
                     "came out.") % base
        elif self.kind == "mod":
            text = _("%s is not a world zip, a league package or the NewLife Database. Add opens Import your "
                     "world, which looks inside it.") % base
        else:
            state, text = "err", _("%s is not there.") % path
        self.found.setText(text)
        self.found.setProperty("state", state)
        theme.repolish(self.found)
        self.found.show()
        # 07.11. mato: people added a package and never built it; one button does it all now
        self.add.setText(_("Add and install") if self.kind == "pack" else
                         _("Install the world") if self.kind == "world" else _("Add"))
        self.add.setEnabled(bool(self.kind))

    def picked(self):
        return [self.ticks.itemAt(i).widget().name for i in range(self.ticks.count())
                if isinstance(self.ticks.itemAt(i).widget(), QCheckBox) and self.ticks.itemAt(i).widget().isChecked()]

    def count(self):
        """Competitions after adding: the world in the game's, and one more for each league ticked"""
        room = competition_room(self.app.project)
        if room is None:
            self.after.hide()
            return
        after, cap = room[0] + len(self.picked()), room[1]
        colour = theme.DANGER if after > cap else theme.TEXT
        text = _("Competitions after adding: %s") % ('<b style="color:%s">%d / %d</b>' % (colour, after, cap))
        text += " · " + _("Add and install adds them and builds your world")
        if getattr(self, "replaces", False):
            text += "<br>" + _("Your world has this package already: Add puts this version in its place.")
        self.after.setText(text)
        self.after.show()
        self.add.setEnabled(bool(self.picked()))

    def go(self):
        kind, path, where = self.kind, self.path, self.where
        if kind == "pack":
            leagues = self.picked()
            if not leagues:
                error(self, "Add a league package", _("Tick at least one league."))
                return
            self.accept()
            packs = self.app.page("Packages")
            if packs.add_pack(path, leagues=leagues):
                self.app.status(packs.banner.text())
                build = self.app.page("Build")
                self.app.open_page("Build")
                build.build_all()
        elif kind == "newlife":
            self.accept()
            nl = self.app.page("NewLife")
            if nl.rel is None:
                self.app.settings["newlife"] = where          # NewLife.shown() reads it from there
                self.app.open_page("NewLife")
            else:
                self.app.open_page("NewLife")
                nl.load(where)
        elif kind in ("world", "mod"):
            self.accept()
            self.app.open_page("Install")
            self.app.page("Install").look(path, auto=kind == "world")


class MyWorld(QWidget):
    """the section: header, world cards, tabs; tabs = [(name, holder)] with a tab, inside = the
    same for the pages reached from More and + Add..."""

    def __init__(self, app, tabs, inside):
        super().__init__()
        self.app = app
        self.setObjectName("page")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.cards = []
        self._progress = ""
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(self._head())
        v.addWidget(self._cards())
        v.addWidget(self._tabrow(tabs))
        self.tabs = SubTabs()
        for n, h in tabs + inside:
            self.tabs.addWidget(h)
            if n in self.tab_btn:
                self.tabs.buttons[h] = self.tab_btn[n]
        self.tabs.sync()                    # the first page is open without a setCurrentWidget
        v.addWidget(self.tabs, 1)
        self._stale = True
        self._seen = None
        self._soon = QTimer(self, singleShot=True, interval=300, timeout=self.refresh_if_shown)
        for sig in (app.bus.ini_changed, app.bus.content_changed, app.bus.game_changed):
            sig.connect(self.later)
        app.project.changed.connect(self.recipe_changed)
        # the Build button follows the Build page's (off for a ready world, while it builds)
        QTimer(self, interval=1500, timeout=lambda: self.isVisible() and self.update_bar()).start()

    # ---- building it ----
    def _head(self):
        w = QWidget()
        h = QHBoxLayout(w)
        h.setContentsMargins(18, 8, 14, 4)
        h.setSpacing(18)
        t = theme.caps(QLabel(_("My world")))
        t.setObjectName("pagetitle")
        h.addWidget(t)
        # Xxspedd (17.10., beta): the row of world cards takes a lot of room -- it folds away and
        # stays folded across starts; the world in the game is still named in the header above
        self.fold = QToolButton()
        self.fold.setObjectName("fold")
        self.fold.setCursor(Qt.PointingHandCursor)
        self.fold.setAutoRaise(True)
        self.fold.clicked.connect(lambda: self.fold_cards(not self.cards_area.isHidden()))
        h.addWidget(self.fold, 0, Qt.AlignVCenter)
        h.addStretch(1)
        self.c_comps = QLabel()
        self.c_comps.setObjectName("counter")
        self.c_comps.setToolTip(_("Competitions (leagues and cups) of the world in the game, and how many it can "
                                  "have: a new league or cup takes a free id from 130 to %d, the lower ones are "
                                  "the game's. Leagues > More > Competition IDs lists them.") % B.W.CID_MAX)
        self.c_regions = QLabel()
        self.c_regions.setObjectName("counter")
        self.c_regions.setToolTip(_("Countries the world in the game adds to the game's own; there is room for %d.")
                                  % new_countries())
        self.note = LineLabel()
        self.note.setObjectName("mlnote")
        self.note.setToolTip(_("A career saved before keeps the world it started with: after Build and install "
                               "or Activate, start a new Master League."))
        # one Build and install button only, on the Build tab (mato 16.10.: three of them on one screen
        # and testers pressed the wrong one); here the open world's state in a few words
        # rig kb8 G3 (10.12.2026, es; en too): in a window narrower than the screen (1360, the first
        # start's) these two lost their ends -- "... aún no llegan", "no hace falta B": a second line now
        self.world_state = LineLabel()
        self.world_state.setObjectName("cardnote")
        # B85 (mato 17.10.): a ready world from a zip is changed in place, under its own name
        self.b_edit = QPushButton(_("Make it editable..."))
        self.b_edit.setObjectName("blue")
        self.b_edit.setToolTip(_("Build is off for a world that came ready in a zip. This makes it a world you "
                                 "can change and Build, in place and under its own name; all of it is "
                                 "copied first (Restore points)."))
        self.b_edit.clicked.connect(self.make_editable)
        self.b_edit.hide()
        for x in (self.c_comps, self.c_regions, self.note, self.b_edit, self.world_state):
            h.addWidget(x, 0, Qt.AlignVCenter)
        self.set_counter(self.c_comps, "Competitions", None, B.W.CID_MAX)
        self.set_counter(self.c_regions, "New countries", None, new_countries())
        self.update_note()
        return w

    def _cards(self):
        sa = WheelRow()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QScrollArea.NoFrame)
        sa.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        sa.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        inner = QWidget()
        self.row = QHBoxLayout(inner)
        self.row.setContentsMargins(18, 4, 18, 0)
        self.row.setSpacing(12)
        self.row.addStretch(1)
        sa.setWidget(inner)
        sa.setFixedHeight(CARD_H + 4 + 12)          # the cards, and a scroll bar when there are many
        self.cards_area = sa
        self.fold_cards(bool(self.app.settings.get("cards_folded")), keep=False)
        return sa

    def fold_cards(self, folded, keep=True):
        """hide (folded) or show the row of world cards; keep: remember it in the settings"""
        self.cards_area.setHidden(folded)
        self.fold.setText(("▸  " if folded else "▾  ") + _("Worlds"))
        self.fold.setToolTip(_("Show the world cards") if folded else _("Hide the world cards to make room"))
        if keep:
            self.app.settings["cards_folded"] = folded
            try:
                self.app.save_settings()
            except Exception:
                pass

    def _tabrow(self, tabs):
        wrap = QWidget()
        wv = QVBoxLayout(wrap)
        wv.setContentsMargins(12, 0, 12, 0)
        w = QWidget()
        w.setObjectName("subtabs")
        w.setAttribute(Qt.WA_StyledBackground, True)
        h = QHBoxLayout(w)
        h.setContentsMargins(0, 0, 0, 0)
        h.setSpacing(0)
        self.tab_btn = {}
        from modstudio.app import TAB_TITLE
        for n, _h in tabs:
            b = QPushButton(_(TAB_TITLE.get(n) or self.app.pages[n].title))
            b.setObjectName("subtab")
            b.setCheckable(True)
            b.setCursor(Qt.PointingHandCursor)
            b.setAccessibleName(b.text())
            b.clicked.connect(lambda _c=False, p=n: self.app.open_page(p))
            self.tab_btn[n] = b
            h.addWidget(b, 0, Qt.AlignBottom)
        h.addStretch(1)
        self.add_btn = QPushButton("+ " + _("Add..."))
        self.add_btn.setObjectName("blue")
        self.add_btn.setStyleSheet("padding: 6px 16px;")
        self.add_btn.setToolTip(_("A world zip (Modpack), a league package (.fl26pack) or the NewLife Database"))
        self.add_btn.clicked.connect(self.add)
        more = QToolButton()
        more.setText(_("More") + "  ▾")
        more.setPopupMode(QToolButton.InstantPopup)
        mm = QMenu(more)
        for label, page in (("League packages", "Packages"),
                            ("Import a world zip", "Install"), ("NewLife Database", "NewLife")):
            mm.addAction(_(label)).triggered.connect(lambda _c=False, p=page: self.app.open_page(p))
        mm.addSeparator()
        mm.addAction(_("Content folders")).triggered.connect(self.content_folders)
        mm.addAction(_("Export all players (CSV)...")).triggered.connect(
            lambda _c=False: self.app.page("Players").export_world(self))
        more.setMenu(mm)
        self.more = more
        # jibibi 17.10.: twenty minutes to find the NewLife Database under More -- its own button
        self.newlife_btn = QPushButton(_("NewLife Database"))
        self.newlife_btn.setObjectName("go")
        self.newlife_btn.setStyleSheet("padding: 6px 16px;")
        self.newlife_btn.setToolTip(_("The NewLife Database: real squads of today for your world's leagues and the "
                                      "game's own (for modders; to play a ready Modpack you do not need it)"))
        self.newlife_btn.clicked.connect(lambda: self.app.open_page("NewLife"))
        h.addWidget(self.newlife_btn, 0, Qt.AlignVCenter)
        h.addSpacing(4)
        h.addWidget(self.add_btn, 0, Qt.AlignVCenter)
        h.addSpacing(4)
        h.addWidget(more, 0, Qt.AlignVCenter)
        wv.addWidget(w)
        wrap.setContentsMargins(0, 0, 0, 4)
        return wrap

    # ---- now ----
    def set_counter(self, label, cap, n, limit):
        over = n is not None and n > limit
        label.setText('<span style="color:%s; font-size:7pt;">%s</span>&nbsp;&nbsp;<b style="color:%s">%s / %d</b>'
                      % (theme.SUBTLE, _(cap).upper(), theme.DANGER if over else theme.TEXT,
                         "—" if n is None else n, limit))

    def update_note(self):
        if hasattr(self, "b_edit"):
            self.b_edit.setVisible(bool(getattr(self, "_open_zipped", False)) and not self._progress)
        if self._progress:
            self.note.setText(self._progress)
            self.note.setStyleSheet("color: %s;" % theme.ACCENT)
        elif getattr(self, "_open_zipped", False):
            # the open world came from a zip: the tabs change its recipe, but no Build puts that in
            # the game yet (0.2.5: apply the change in place) -- said here, over every tab
            self.note.setText("⚠ " + _("a world from a zip: changes made here do not reach the game yet"))
            self.note.setStyleSheet("")
        else:
            self.note.setText("⚠ " + _("changes need a new Master League"))
            self.note.setStyleSheet("")

    def update_bar(self, progress=None):
        """the world's state as the Build page says it; progress: the build's time and step, "" when over"""
        if progress is not None:
            self._progress = progress
            self.update_note()
        b = self.app.pages.get("Build")
        if b is not None and hasattr(b, "state"):
            # the first sentence here, all of it in the tooltip (the UI tour, 11.11.: a world from
            # a zip says three sentences, cut off at the window's edge at 1920 in every language)
            first = b.state.text().split("   ·   ")[0]
            self.world_state.setText(first.split(". ")[0] + ("." if ". " in first else ""))
            self.world_state.setToolTip(b.state.text().replace("   ·   ", "\n"))

    def later(self, *_a):
        self._stale = True
        self._soon.start()

    def recipe_changed(self):
        """a change of the open world: the cards again only when it is another world (or its size)"""
        r = self.app.project.recipe
        seen = (id(r), r.get("world"), len(r.get("leagues") or []))
        if seen != self._seen:
            self.later()

    def refresh_if_shown(self):
        if self.isVisible():
            self.refresh()

    def shown(self):
        if self._stale:
            self.refresh()
        self.update_bar()
        unstick(self.more)
        from .. import anim
        anim.stagger(self.cards, self)

    def refresh(self):
        """the cards and the counts, from what is on disk now"""
        self._stale = False
        r = self.app.project.recipe
        self._seen = (id(r), r.get("world"), len(r.get("leagues") or []))
        rows = world_rows(self.app)
        from .. import unmodded_ui
        self._taken = unmodded_ui.taken_out(self.app)
        self._open_zipped = any(x["open"] and x["zipped"] for x in rows)
        self.update_note()
        while self.row.count():
            it = self.row.takeAt(0)
            if it.widget() is not None:
                # B83: off the screen at once, deleteLater can wait for a message box to close
                it.widget().hide()
                it.widget().setParent(None)
                it.widget().deleteLater()
        self.cards = []
        for x in rows:
            c = WorldCard(self, x)
            self.cards.append(c)
            self.row.addWidget(c)
        nw = QPushButton("+ " + _("New world"))
        nw.setObjectName("newworld")
        # as wide as its words need: "+ Nouveau monde" did not fit the 140 px that "+ New world" does
        # (French UI test 18.10.)
        nw.setFixedSize(max(NEW_W, nw.sizeHint().width() + 8), CARD_H)
        nw.setCursor(Qt.PointingHandCursor)
        nw.setToolTip(_("An empty world of your own (File > New world), then add its leagues"))
        nw.clicked.connect(lambda: self.app.page("Build").new_world())
        self.new_world = nw
        self.row.addWidget(nw)
        self.row.addStretch(1)
        if getattr(self, "_renaming", None) or getattr(self, "_switching", None):
            self.hold_cards()                         # a rename or a switch still runs (B66, B104)
        room = competition_room(self.app.project)
        self.set_counter(self.c_comps, "Competitions", room and room[0], room[1] if room else B.W.CID_MAX)
        live = [x["world"] for x in rows if x["live"]]
        if not live:
            self.set_counter(self.c_regions, "New countries", None, new_countries())
        self.update_bar()
        # the plans of the built worlds: their leagues and clubs, the live one's countries
        g = self.app.game
        want = [x["world"] for x in rows if x["built"] and (x.get("leagues") is None or x["live"])]
        if not want:
            return

        self.summaries(want, live[0] if live else None)

    def summaries(self, want, live):
        """the cards' leagues and clubs and the live world's countries, from the built worlds' plans,
        by a worker. One at a time (B480 round 3, 17.11.2026: the refresh at the end of Make it
        editable and the one ini_changed asked for 0.3 s later each started a plan process for the
        GigaPack's plan, side by side): asked again while one works, it runs again after it, for the
        worlds asked last"""
        if getattr(self, "_summing", False):
            self._sum_next = (want, live)
            return
        self._summing = True
        g = self.app.game

        def done(got):
            self._summing = False
            for c in self.cards:
                if c.world in got:
                    c.set_info(got[c.world])
            if live and live in got:
                s = got[live]
                self.set_counter(self.c_regions, "New countries", s["regions"] if s else None, new_countries())
            more()

        def failed(_tb):
            self._summing = False
            more()

        def more():
            nxt, self._sum_next = getattr(self, "_sum_next", None), None
            if nxt is not None:
                self.summaries(*nxt)
        run_job(lambda progress: plan_summaries(g, want), done, failed)

    # ---- the buttons ----
    def make_editable(self):
        """B85: the open world, a ready world from a zip, becomes one Build may change -- in place,
        under its own name (worlds.make_editable: all of it into a world backup first). Its recipe
        is read again from the plan it carries; a copy of the recipe open before stays next to it
        (<world>.json.before-edit)"""
        title = _("Make it editable")
        if getattr(self, "_editing", None):
            # 24.11.2026 (FL Testovi, rc3a66): the button stayed on while the copy ran, a second
            # click started a second copy of the same world beside the first, and it stopped on the
            # first one's rename (.modstudio -> .modstudio-edited). One at a time; the status bar says it
            info(self, title, _("%s is being made editable now: wait until it is done (the status bar "
                                "shows the copy).") % shown_world(self.app, self._editing))
            return
        g, project = self.app.game, self.app.project
        w = project.recipe.get("world") or ""
        if not I.ready_world(g, w):
            return
        run_g, run_s = g.running()
        if run_g or run_s:
            error(self, title, _("Close the game first: it has the world's files open."))
            return
        if project.base is None:
            error(self, title, _("no game tables -- Settings > Unpack the game's tables"))
            return
        if not ask(self, title, _(
                "%s came ready in a zip. Make it a world you can change and Build?\n\n"
                "It stays where it is, under its own name. All of it is copied first: Restore points > "
                "Put this copy back makes it the ready world again.\n\n"
                "After a Build of it, start a new Master League.") % shown_world(self.app, w)):
            return
        if not can_write(self, g):
            return
        try:
            project.autosave()                    # the recipe open now keeps its changes
        except Exception:
            pass
        copies, base = project.copies_dir(), project.base
        mine = project.recipe if project.recipe.get("world") == w else None
        carried = []

        def job(progress):
            # (the window is busy: nothing changes the recipe under this copy. On the window's
            # thread it was 1.9 s of a stopped window, B480)
            before = bigjson.loads(bigjson.dumps(mine)) if mine is not None else {}
            # B480 round 3: the gigabytes copied come in at low memory priority (Windows takes them
            # back first, not the window's memory), and what Windows put out of this process in the
            # copy comes back now, in big reads with Python's lock let go, before the work below
            # (and the pages after it) goes over the recipe page by page with the lock held
            low = procstat.low_memory_priority(thread=True)
            try:
                folder = WL.make_editable(g, w, log=lambda t: progress(str(t)[:90]))   # B431: the MB copied
            finally:
                if low:
                    procstat.normal_memory_priority()
            procstat.bring_back()
            with open(os.path.join(g.livecpk_dir, w, "leaguebuilder-plan.json"), encoding="utf-8") as f:
                plan = bigjson.load(f)
            rec = B.recipe_from_plan(plan, base)
            # B480 round 3: the plan read here went at the end of the line above, in one call of C
            # with Python's lock held (millions of objects): freed by letgo's thread, in small steps
            letgo.drop(plan)
            del plan
            from ..app import warm_game_info
            warm_game_info(base)                  # B480: not on the window's thread at adopt()
            carried[:] = carry_added(before, rec)
            carry_edits(before, rec)              # B487: the players' names etc. changed before
            os.makedirs(copies, exist_ok=True)
            kept = os.path.join(copies, w + ".json")
            if os.path.exists(kept):
                os.replace(kept, kept + ".before-edit")
            with open(kept + ".tmp", "w", encoding="utf-8") as f:
                json.dump(rec, f, indent=1, ensure_ascii=False)
            os.replace(kept + ".tmp", kept)
            # B480: both were the window's (9 s of a stopped window at the end): what was kept of
            # the ready world's files is dropped here, and the recipe is read back here
            filecache.forget_under(os.path.join(g.livecpk_dir, w))
            # (and the two recipes this made, freed in small steps by letgo's thread: freed here
            # at once, each kept Python's lock for seconds with the GigaPack, B480)
            letgo.drop(rec, before)
            del rec, before
            with open(kept, encoding="utf-8") as f:
                read = bigjson.load(f)
            # 16.11. (hangstacks, 6.3-6.6 s of a stopped window at the end): adopt's copy for Undo and the
            # world's plan the pages read next were the window's too. Both are made here
            for k, v in (("leagues", []), ("edits", {}), ("players", {})):
                read.setdefault(k, v)             # as adopt does, before the copy it compares with
            snap = project._split(read)
            try:
                filecache.json_file(os.path.join(g.livecpk_dir, w, "leaguebuilder-plan.json"))
            except (OSError, ValueError):
                pass
            # the header's look at the modules after it too (the world's own modules were copied
            # with it): on the window's thread most of a 4 s stop, the exe test of beta4p (B480)
            from .. import checks
            checks.warm_modules(g)
            return folder, kept, read, snap

        def done(r):
            self.app.busy(False)
            self._editing = None
            folder, kept, read, snap = r
            try:
                project.adopt(read, kept, copy=True, snap=snap)
                self.app.settings["last_recipe"] = kept
            except Exception as e:
                error(self, title, str(e))
            # B480: the rest on turns of their own -- in the turn of adopt() (the page on screen
            # filled in it) the header, the pages and the box were 0.45-0.55 s of a stopped window
            # with 220,000 players
            next_turn(rest)

        def rest():
            self.app.bus.ini_changed.emit()
            self.app.bus.content_changed.emit()
            self.refresh()
            try:
                self.app.page("Build").refresh()  # its Build buttons were off for the ready world
            except Exception:
                pass
            said = _("%s can be changed now. When your changes are done, Build it, then start a "
                     "new Master League.\n\nThe copy of it as it came: Restore points.") % shown_world(self.app, w)
            if carried:
                said += "\n\n" + _("Kept the leagues you added before: %s.") % ", ".join(carried)
            next_turn(lambda: info(self, title, said))

        def failed(tb):
            self.app.busy(False)
            self._editing = None
            if not denied(self, tb):
                error(self, title, _("It stopped, the world was not changed:") + "\n\n" + str(tb).strip().splitlines()[-1])
        self._editing = w
        self.app.busy(True)
        run_job(job, done, failed,
                progress=lambda t: self.app.status_busy.setText("● " + t))   # B431

    def card_title(self):
        """the name + Add... adds to: the open world's card title (a ready world's pack name)"""
        w = self.app.project.recipe.get("world") or ""
        for c in self.cards:
            if c.world == w:
                return c.r["title"]
        return w

    def put_in_game(self, w):
        """Put in the game: the Build page's 3. Switch it on, for this world; then the world's
        recipe opens as at a start (the tabs change the world in the game). B104 (David, 17.10.): the
        switch runs in the background with every card's buttons off -- on the GUI thread the window
        froze for a minute and the clicks made meanwhile landed on the cards in their new order,
        switching the old world back on -- and a box says at the end how it went"""
        def over(ok):
            if ok and WL.live(self.app.game) == [w]:
                self.ours_back()
                # its recipe is read in the background, the cards stay held meanwhile: on the GUI
                # thread the Modpack's (132 MB) stood the window still for 9-11 s (coldstart, 17.10.)
                run_job(lambda _progress: self.app.live_recipe(), done=opened,
                        failed=lambda _tb: opened(False))
                return
            self._switching = None
            self.refresh()
            self.app.open_page("Build")              # its log says why
            error(self, "Switch on", _("%s is not in the game: the log on this page says why.") % shown_world(self.app, w))

        def opened(found):
            self._switching = None
            note = self.app.open_live_world(found)
            text = _("%s is in the game now. Start a new Master League with it.") % shown_world(self.app, w)
            self.app.status(note or text)
            self.refresh()
            if note:
                # another world's recipe is open now: the tabs and the Build page under the
                # cards showed the old one's file and "built" (exe test 17.10.)
                self.app.bus.content_changed.emit()
                try:
                    self.app.page("Build").refresh()
                except Exception:
                    pass
            info(self, "Switch on", text + ("\n\n" + note if note else ""))

        self._switching = w
        self.hold_cards()
        if not self.app.page("Build").do_on(w, done=over):
            self._switching = None
            self.hold_cards()

    def export(self, w):
        self.app.page("Build").do_export(w)

    def rename(self, w):
        if not any(c.world == w and c.r["built"] for c in self.cards):
            self.app.open_page("NewLeagues")         # not built: the name is the open world's own
            return
        # B66: the rename runs in the background; the cards wait (their buttons off) until it is over
        def over(new):
            self._renaming = None
            if new:
                self.app.status(_("%s is now %s.") % (w, new))
            self.refresh()
        self._renaming = w
        self.hold_cards()
        if not self.app.page("Roots").rename_world(w, done=over):
            self._renaming = None
            self.hold_cards()

    def ours_back(self):
        """after Activate of a world while Deactivate (or Delete of the world in the game, or Play the
        original game) holds Mod Studio's lines off: Switch on put the world and its own modules on,
        the rest of ours come back here (unmodded.ours_back; mato 09.12.2026: they stayed off)"""
        from .. import unmodded as U
        try:
            ini = self.app.ini()
            if U.ours_back(self.app.game, ini):
                self.app.save_ini(ini, "Activate")
            if not U.pending(self.app.game, self.app.ini()):
                U.drop_state(self.app.game.sider_dir)
        except Exception as e:                    # the world is in; the Home page says what is off
            self.app.status(_("Mod Studio's modules could not all be switched on: %s") % e)

    def take_out(self, w):
        """the live card's Deactivate (unmodded_ui; beta 3: Take out)"""
        from .. import unmodded_ui
        if unmodded_ui.take_out(self, self.app, w):
            self.build_state()
            self.refresh()

    def put_back(self, w):
        """Activate on a card Deactivated: the lines Deactivate put off, on again, byte for byte"""
        from .. import unmodded_ui
        if unmodded_ui.back(self, self.app):
            self.build_state()
            self.refresh()
            if WL.live(self.app.game) == [w]:
                self.app.status(_("%s is in the game again.") % shown_world(self.app, w))

    def hold_cards(self):
        """while a world is renamed or switched on: every card's buttons off, the card it is about
        says so"""
        r = getattr(self, "_renaming", None)
        w = r or getattr(self, "_switching", None)
        for c in self.cards:
            c.setEnabled(not w)
            if w and c.world == w:
                c.info.setText((_("Renaming %s...") if r else _("Switching %s on")) % shown_world(self.app, w))
            elif not w:
                c.set_note()

    def delete(self, w):
        # mato 09.12.2026: the world in the game too (roots.delete_world takes Mod Studio's modules off
        # with it); the Content folders page says how it went
        if any(c.world == w and c.r.get("kept") for c in self.cards):
            title = shown_world(self.app, w)
            row = next((x for x in gone_worlds(self.app) if x["world"] == w), None)
            title = (row or {}).get("title") or title
            if ask(self, "Delete world", _("Take %s off the list? Its leagues stay in %s: Open a world... "
                                           "opens them again.") % (title, (row or {}).get("path", ""))):
                forget_gone(self.app, w)
            self.refresh()
            return
        title, path = shown_world(self.app, w), recipe_path(self.app, w)
        if self.app.page("Roots").delete_world(w):
            remember_gone(self.app, w, title, path)
            self.app.status(_("%s is deleted.") % title)
        self.build_state()
        self.refresh()

    def build_state(self, tries=120):
        """the Build page's words from what is on disk now: its state line is the header's too
        (update_bar). Rig kb8 G2 (10.12.2026): after Delete both still said "came from a zip and is
        built already" until Mod Studio started again. While a job runs (its buttons are held; after
        Delete the Content folders page still reads the folders) it waits for it, up to half a minute:
        a Build that runs longer says its state itself at the end"""
        if getattr(self.app, "_busy", 0):
            if tries:
                QTimer.singleShot(250, lambda: self.build_state(tries - 1))
            return
        try:
            self.app.page("Build").refresh()
        except Exception:
            pass
        self.update_bar()

    def open_kept(self, w):
        """Open on a deleted world's card: its recipe becomes the open one (read off the window's
        thread: a GigaPack's is over 100 MB), then the Build tab"""
        row = next((x for x in gone_worlds(self.app) if x["world"] == w), None)
        if row is None:
            self.refresh()
            return
        P = self.app.project
        P.autosave()                                  # the world open now keeps its changes
        path = row["path"]
        for c in self.cards:
            c.setEnabled(False)
        self.app.busy(True, _("Opening %s ...") % row["title"])

        def done(rec):
            self.app.busy(False)
            try:
                P.adopt(rec, path, copy=os.path.normcase(os.path.dirname(os.path.abspath(path)))
                        == os.path.normcase(os.path.abspath(P.copies_dir())))
            except (B.BuildError, ValueError) as e:
                failed(str(e))
                return
            self.app.settings["last_recipe"] = path
            self.app.bus.content_changed.emit()
            self.build_state()
            self.refresh()
            self.app.open_page("Build")

        def failed(text):
            self.app.busy(False)
            self.refresh()
            error(self, "Open a world...", text)

        run_job(lambda _progress: bigjson.load(open(path, encoding="utf-8")), done=done,
                failed=lambda tb: failed(str(tb).strip().splitlines()[-1] if str(tb).strip() else ""))

    def add(self):
        AddDialog(self, self.card_title()).exec()

    def content_folders(self):
        self.app.open_page("Roots")
        r = self.app.pages.get("Roots")
        if r is not None and hasattr(r, "show_worlds"):
            r.show_worlds.setChecked(True)
