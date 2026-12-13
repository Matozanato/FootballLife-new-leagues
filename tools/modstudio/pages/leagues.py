"""Leagues: every league in one list -- the game's and the ones the recipe adds -- by continent,
in the order they are dragged into.  The one picked is edited on the right: a league of the game
in the game's leagues panel, a league of ours with the league window."""
from PySide6.QtCore import QSignalBlocker, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QIcon, QPixmap
from shiboken6 import isValid
from PySide6.QtWidgets import (QAbstractItemView, QButtonGroup, QDialog, QDialogButtonBox, QHeaderView,
                               QHBoxLayout, QLabel, QLineEdit, QMenu, QPlainTextEdit,
                               QPushButton, QSplitter, QStackedWidget, QToolButton, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget, QFormLayout, QGridLayout, QScrollArea,
                               QTableWidget, QTableWidgetItem)
import fl26world
import leaguebuilder as B

from ..i18n import _
from ..league_order import CONTINENTS, LeagueOrder, added_division, continent_code, division_label, fold
from ..project import OTHERS, is_27
from ..ui import hint, row, in_steps, next_turn, run_job
from .. import anim, gamecrest, league_artwork, qualification_data as Q, theme
from .builder import (BuilderPage, GameLeagues, fmt_text, europe_text, tier_of, pixmap, others_labels,
                      built_plan, built_league, select_team_text, place_box,
                      apply_league_removal, plan_league_removal, conmebol_lost_text,
                      built_league_index, find_built_league, league_logo_preview, warm, world_dir, world_logo)

ROLE = Qt.UserRole
CONTINENT_ROLE = ROLE + 1
COUNTRY_ROLE = ROLE + 2


def keep_continent_places(leagues, keys, confeds):
    """the recipe's leagues reordered by the list on screen, each continent only among the places
    its leagues already hold: the list groups by continent, the recipe's order is the Build's
    (who gets a Select Team place), so a drag inside Oceania must not move Oceania behind Europe"""
    pos = {k: n for n, k in enumerate(keys)}
    cont = [confeds.get(L.get("country", ""), 0) for L in leagues]
    out = list(leagues)
    for c in set(cont):
        at = [i for i, x in enumerate(cont) if x == c]
        mine = sorted((leagues[i] for i in at), key=lambda L: pos.get("o" + L["name"], len(pos)))
        for i, L in zip(at, mine):
            out[i] = L
    return out


def updown_text(r, L, names=None):
    """how many clubs go up and down: with the league above, and with the league below. names:
    the game's own leagues by id (B468: a league under one of them said "2 with 30 above")"""
    out = []
    if L.get("above") not in (None, ""):
        up = L["above"]
        if isinstance(up, int) and names:
            up = names.get(up, up)
        out.append(_("%d with %s above") % (int(L.get("exchange", 3)), up))
    for M in r["leagues"]:
        if M.get("above") == L["name"]:
            out.append(_("%d with %s below") % (int(M.get("exchange", 3)), M["name"]))
    return ", ".join(out) or "—"


class LeagueArtworkTree(QTreeWidget):
    def __init__(self):
        super().__init__()
        self.country_flags = {}

    def set_country_flags(self, flags):
        self.country_flags = flags
        self.viewport().update()

    def drawBranches(self, painter, rect, index):
        super().drawBranches(painter, rect, index)
        if not self.country_flags:
            return
        flag = self.country_flags.get(index.data(COUNTRY_ROLE))
        width = min(rect.width(), self.indentation())
        if flag is None or flag.width() > width:
            return
        # Paint in the leaf's last indentation slot before the normal item decoration.
        left = rect.left() if self.isRightToLeft() else rect.right() + 1 - width
        x = left + (width - flag.width()) // 2
        y = rect.top() + (rect.height() - flag.height()) // 2
        painter.drawPixmap(x, y, flag)


class LeagueTree(LeagueArtworkTree):
    """the list: a league can be dragged up or down among the leagues of its continent, never
    into another continent or onto a league"""
    moved = Signal()

    def __init__(self):
        super().__init__()
        self.setHeaderHidden(True)
        self.setColumnCount(2)
        self.collapsed_continents = set()
        self.searching = False
        self.itemExpanded.connect(self._remember_expansion)
        self.itemCollapsed.connect(self._remember_expansion)
        self.setDragDropMode(QAbstractItemView.InternalMove)
        self.setDefaultDropAction(Qt.MoveAction)
        self.setSelectionMode(QAbstractItemView.SingleSelection)
        self.setDropIndicatorShown(True)

    def _remember_expansion(self, item):
        code = item.data(0, CONTINENT_ROLE)
        if self.searching or code is None:
            return
        if item.isExpanded():
            self.collapsed_continents.discard(code)
        else:
            self.collapsed_continents.add(code)

    def _ok(self, event):
        src = self.currentItem()
        dst = self.itemAt(event.position().toPoint())
        if not src or not src.parent() or not dst:
            return False
        if dst.parent() is None:             # a continent's own row: only the first place under it
            return dst is src.parent() and self.dropIndicatorPosition() == QAbstractItemView.BelowItem
        return dst.parent() is src.parent() and self.dropIndicatorPosition() != QAbstractItemView.OnItem

    def dragMoveEvent(self, event):
        super().dragMoveEvent(event)
        if not self._ok(event):
            event.ignore()

    def dropEvent(self, event):
        if not self._ok(event):
            event.ignore()
            return
        src = self.currentItem()
        dst = self.itemAt(event.position().toPoint())
        parent = src.parent()
        parent.removeChild(src)
        if dst is parent:
            at = 0
        else:
            at = parent.indexOfChild(dst) + (1 if self.dropIndicatorPosition() == QAbstractItemView.BelowItem else 0)
        parent.insertChild(at, src)
        self.setCurrentItem(src)
        # the move is done here; a MoveAction handed back would have the drag remove the source
        # row once more, and the league vanished from the list until it was filled again
        # (Discord, capital030: it showed after Ours and back to All)
        event.setDropAction(Qt.CopyAction)
        event.accept()
        self.moved.emit()


class RemoveLeaguesDialog(QDialog):
    """Select custom leagues and review the proposed recipe changes before committing."""
    def __init__(self, page):
        super().__init__(page)
        self.project = page.project
        self.country_search = page.country_search
        self.selected = set()
        self.changes = {}
        self.expanded_before_search = None
        self.setWindowTitle(_("Remove leagues..."))

        self.steps = QStackedWidget()
        layout = QVBoxLayout(self)
        layout.addWidget(self.steps, 1)
        picker = QWidget()
        pick_layout = QVBoxLayout(picker)
        pick_layout.setContentsMargins(0, 0, 0, 0)
        self.steps.addWidget(picker)
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Find a league or country..."))
        self.search.setAccessibleName(self.search.placeholderText())
        self.search.setClearButtonEnabled(True)
        pick_layout.addWidget(self.search)

        self.expand_all = QPushButton(_("Expand all"))
        self.collapse_all = QPushButton(_("Collapse all"))
        pick_layout.addWidget(row(self.expand_all, self.collapse_all, "stretch", stretch=False))
        self.empty = hint("")
        pick_layout.addWidget(self.empty)

        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([_("League"), _("Division")])
        self.tree.setHeaderHidden(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setIconSize(QSize(25, 16))
        self.tree.setVerticalScrollMode(QAbstractItemView.ScrollPerPixel)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        header = self.tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        pick_layout.addWidget(self.tree, 1)
        self.select_visible = QPushButton(_("Select visible"))
        self.deselect_all = QPushButton(_("Clear selection"))
        pick_layout.addWidget(row(self.select_visible, self.deselect_all, "stretch", stretch=False))
        self.groups = []
        self.country_items = {}
        self.country_flags = {}
        self.flags_requested = False
        self.league_rows = {}
        self.build_tree()

        review = QWidget()
        review_layout = QVBoxLayout(review)
        review_layout.setContentsMargins(0, 0, 0, 0)
        self.summary = hint("")
        self.details = QPlainTextEdit()
        self.details.setReadOnly(True)
        self.details.setAccessibleName(_("Removal details"))
        review_layout.addWidget(self.summary)
        review_layout.addWidget(self.details, 1)
        self.steps.addWidget(review)

        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        buttons.button(QDialogButtonBox.Cancel).setText(_("Cancel"))
        self.review = buttons.addButton(_("Review removal"), QDialogButtonBox.ActionRole)
        self.review.setObjectName("primary")
        self.back = buttons.addButton(_("Back"), QDialogButtonBox.ActionRole)
        self.confirm = buttons.addButton(_("Remove"), QDialogButtonBox.DestructiveRole)
        self.confirm.setObjectName("danger")
        for button in (self.expand_all, self.collapse_all, self.select_visible, self.deselect_all,
                       self.review, self.back, self.confirm):
            button.setAutoDefault(False)
        buttons.rejected.connect(self.reject)
        self.confirm.clicked.connect(self.accept)
        self.review.clicked.connect(self.show_review)
        self.back.clicked.connect(lambda: self.show_step(picker))
        self.counter = hint("")
        self.counter.setWordWrap(True)
        layout.addWidget(self.counter)
        layout.addWidget(buttons)

        self.expand_all.clicked.connect(lambda: self.set_expanded(True))
        self.collapse_all.clicked.connect(lambda: self.set_expanded(False))
        self.search.textChanged.connect(self.filter)
        self.tree.itemChanged.connect(self.check)
        self.tree.itemExpanded.connect(lambda _: self.update_selection())
        self.tree.itemCollapsed.connect(lambda _: self.update_selection())
        self.select_visible.clicked.connect(self.check_visible)
        self.deselect_all.clicked.connect(self.clear_selection)
        self.show_step(picker)
        self.filter("")
        room = self.screen().availableGeometry()
        self.resize(min(660, int(room.width() * 0.92)), min(540, int(room.height() * 0.88)))
        self.search.setFocus()

    def build_tree(self):
        project = self.project
        order = LeagueOrder(project)
        rows = []
        for league in project.recipe["leagues"]:
            if league.get("others"):
                continue
            name = league["name"]
            raw_country = league.get("country", "")
            country = order.country(raw_country)
            continent = continent_code(project.confeds.get(raw_country, 0))
            division = added_division(project, league)
            rows.append((order.key("o" + name, continent, country, division, name),
                         continent, country, name, division))
            if country and league.get("flag"):
                self.country_flags[country] = league["flag"]
        continents = {}
        names = dict(CONTINENTS)
        for _key, continent, country, name, division in sorted(rows):
            if continent not in continents:
                group = self.heading(self.tree, _(names[continent]))
                self.groups.append(group)
                continents[continent] = group
            if (continent, country) not in self.country_items:
                group = self.heading(continents[continent], country or _("Unknown country"))
                group.setData(0, ROLE, country)
                self.country_items[continent, country] = group
            item = QTreeWidgetItem(self.country_items[continent, country],
                                   [name, f"D{division}" if division else "\u2014"])
            self.league_rows[name] = item
            item.setToolTip(0, name)
            if division is None:
                item.setToolTip(1, _("Division could not be resolved"))
            item.setTextAlignment(1, Qt.AlignCenter)
            item.setCheckState(0, Qt.Unchecked)

    @staticmethod
    def heading(parent, label):
        group = QTreeWidgetItem(parent, [label])
        font = group.font(0)
        font.setBold(True)
        group.setFont(0, font)
        group.setToolTip(0, label)
        group.setTextAlignment(1, Qt.AlignCenter)
        group.setForeground(1, QBrush(QColor(theme.SUBTLE)))
        group.setCheckState(0, Qt.Unchecked)
        group.setExpanded(True)
        return group

    def showEvent(self, event):
        super().showEvent(event)
        if self.flags_requested:
            return
        self.flags_requested = True
        game = self.parent().app.game
        self.load_league_logos(game)
        base = self.project.base
        countries = {country: 0 for _continent, country in self.country_items if country}
        if not countries or not (self.country_flags or getattr(game, "folder", "")):
            return
        world = self.project.recipe.get("world", "")

        def ready(images):
            if isValid(self):
                for (_continent, country), group in self.country_items.items():
                    preview = QPixmap()
                    if country in images and preview.loadFromData(images[country]):
                        group.setIcon(0, QIcon(preview))

        run_job(lambda _progress: gamecrest.country_flags(game, base, countries, world, self.country_flags), ready,
                lambda _trace: None)

    def load_league_logos(self, game):
        world = self.project.recipe.get("world")
        directory = world_dir(game, world)
        leagues = [league for league in self.project.recipe["leagues"] if league["name"] in self.league_rows]
        if not leagues or not (directory or any(league.get("logo") for league in leagues)):
            return

        def read(_progress):
            index = built_league_index(built_plan(game, world)) if directory else {}
            paths = {league["name"]: (league.get("logo"),
                                     world_logo(directory, find_built_league(index, league).get("cid")))
                     for league in leagues}
            warm({path for pair in paths.values() for path in pair if path}, (16,))
            return paths

        def ready(paths):
            if isValid(self):
                with QSignalBlocker(self.tree):
                    for name, (custom, imported) in paths.items():
                        if preview := pixmap(custom, 16) or pixmap(imported, 16):
                            self.league_rows[name].setIcon(0, preview)

        run_job(read, ready, lambda _trace: None)

    @staticmethod
    def children(group):
        return (group.child(i) for i in range(group.childCount()))

    def visible_leagues(self):
        for continent in self.groups:
            if continent.isExpanded() and not continent.isHidden():
                for country in self.children(continent):
                    if country.isExpanded() and not country.isHidden():
                        yield from (item for item in self.children(country) if not item.isHidden())

    def set_expanded(self, expanded):
        with QSignalBlocker(self.tree):
            for group in (*self.groups, *self.country_items.values()):
                group.setExpanded(expanded)
        self.update_selection()

    def filter(self, text):
        query = fold(text.strip())
        matches_country = self.country_search(query) if query else None
        with QSignalBlocker(self.tree):
            if query and self.expanded_before_search is None:
                self.expanded_before_search = [(group, group.isExpanded())
                                               for group in (*self.groups, *self.country_items.values())]
            for continent in self.groups:
                continent_shown = False
                for country in self.children(continent):
                    country_match = not query or matches_country(country.data(0, ROLE))
                    country_shown = False
                    for item in self.children(country):
                        matches = country_match or query in fold(item.text(0))
                        item.setHidden(not matches)
                        country_shown |= matches
                    country.setHidden(not country_shown)
                    if query and country_shown:
                        country.setExpanded(True)
                    continent_shown |= country_shown
                continent.setHidden(not continent_shown)
                if query and continent_shown:
                    continent.setExpanded(True)
            if not query and self.expanded_before_search is not None:
                for group, expanded in self.expanded_before_search:
                    group.setExpanded(expanded)
                self.expanded_before_search = None
        self.empty.setText(_("No matching leagues.") if self.groups else _("No custom leagues to remove."))
        self.empty.setVisible(all(group.isHidden() for group in self.groups))
        self.update_selection()

    def check(self, item, column):
        if column != 0:
            return
        if item.parent() is None:
            names = {league.text(0) for country in self.children(item) for league in self.children(country)}
        elif item.childCount():
            names = {league.text(0) for league in self.children(item)}
        else:
            names = {item.text(0)}
        if item.checkState(0) == Qt.Unchecked:
            self.selected.difference_update(names)
        else:
            self.selected.update(names)
        self.update_selection()

    def check_visible(self):
        self.selected.update(item.text(0) for item in self.visible_leagues())
        self.update_selection()

    def clear_selection(self):
        self.selected.clear()
        self.update_selection()

    @staticmethod
    def update_group(group, checked, total):
        group.setText(1, f"{checked}/{total}")
        group.setCheckState(0, Qt.Unchecked if not checked else Qt.Checked if checked == total else Qt.PartiallyChecked)

    def update_selection(self):
        affected = set()
        with QSignalBlocker(self.tree):
            for continent in self.groups:
                checked = total = 0
                for country in self.children(continent):
                    selected = 0
                    for item in self.children(country):
                        on = item.text(0) in self.selected
                        item.setCheckState(0, Qt.Checked if on else Qt.Unchecked)
                        selected += on
                    if selected and (name := country.data(0, ROLE)):
                        affected.add(name)
                    self.update_group(country, selected, country.childCount())
                    checked += selected
                    total += country.childCount()
                self.update_group(continent, checked, total)
        self.counter.setText(_("Selected leagues: %(leagues)d  \u00b7  Affected countries: %(countries)d")
                             % {"leagues": len(self.selected), "countries": len(affected)})
        self.select_visible.setEnabled(any(item.text(0) not in self.selected for item in self.visible_leagues()))
        self.deselect_all.setEnabled(bool(self.selected))
        self.review.setEnabled(bool(self.selected))

    def show_step(self, widget):
        self.steps.setCurrentWidget(widget)
        reviewing = self.steps.currentIndex() == 1
        self.review.setVisible(not reviewing)
        self.back.setVisible(reviewing)
        self.confirm.setVisible(reviewing)
        if not reviewing:
            self.changes = {}

    def show_review(self):
        removed, self.changes, effects = plan_league_removal(self.project, self.selected)
        if not removed:
            return
        count = sum(int(L.get("clubs", 0)) for L in removed)
        self.summary.setText(_("Remove %(leagues)d league(s) with %(clubs)d club places and their custom data? "
                               "You can undo this in one step.") % {"leagues": len(removed), "clubs": count})
        lines = []
        # B537: first, it is the one that stops the next Build
        for key, label in (("conmebol", conmebol_lost_text()),
                           ("divisions", _("Promotion and relegation links removed")),
                           ("relegation", _("Relegation overrides cleared")),
                           ("playoffs", _("Promotion playoffs removed")),
                           ("borders", _("Zone borders updated")),
                           ("qualification", _("Continental qualification references removed")),
                           ("cups", _("Pre-season cups removed")),
                           ("trophies", _("Lower-division trophies removed")),
                           ("player_links", _("Squads with player references removed"))):
            if effects[key]:
                lines.extend([label, *sorted(set(effects[key]), key=fold), ""])
        lines.extend([_("Leagues and affected clubs"), ""])
        for L in removed:
            country = L.get("country")
            lines.append(f'{L["name"]} ({country})' if country else L["name"])
            game_clubs = {int(club["at"]): int(club["id"]) for club in L.get("game_clubs") or []}
            names = {"name": L["name"], "club_names": L.get("club_names") or []}
            for i in range(int(L.get("clubs", 0))):
                tid = game_clubs.get(i)
                if tid is None:
                    label = B.club_name(names, i)
                else:
                    label = _("%s (game club)") % (self.project.game_cl.get(tid) or (str(tid),))[0]
                lines.append("  - " + label)
            lines.append("")
        self.details.setPlainText("\n".join(lines))
        self.show_step(self.steps.widget(1))
        self.details.verticalScrollBar().setValue(0)
        self.details.setFocus()


class Leagues(BuilderPage):
    title = "Leagues"
    hint = ("Every league: the game's own and the ones you add. Drag a league to put it in order; pick one "
            "to change it on the right.")
    help = ("The list on the left has all the leagues by continent.\n"
            "- game: a league the game has; you can rename it, give it a logo and change its clubs.\n"
            "- ours: a league your world adds; Edit league changes its clubs, format and division.\n"
            "- changed: a league of the game you changed.\n\n"
            "Drag a league up or down to put the leagues of a continent in order.\n"
            "Cups > Game Countries / Our Countries edits domestic cups.\n"
            "Cups > Continental > Competitions manages continental competitions; Qualification edits their places.\n"
            "UEFA Ranking and First-season clubs are in Cups > Continental > UEFA > Qualification.\n"
            "Game content > Trophies manages trophy assignments.\n"
            "Use Remove leagues to select and review custom leagues before removing them together.\n"
            "Nothing reaches the game until Build and install.")

    zip_notice = True       # B487c: Make it editable... does not carry these changes (ui.Page)

    def __init__(self, app):
        super().__init__(app)
        self.action("Add league", self.add, "primary")
        self.action("Remove leagues", self.remove_leagues, "danger")
        more = QToolButton()
        more.setText(_("More") + "  ▾")
        more.setPopupMode(QToolButton.InstantPopup)
        m = QMenu(more)
        for label, name in (("Pre-season cups", "preseason"),
                            ("Competition names", "competition_names"),
                            ("Competition IDs", "competition_ids"),
                            # the order of the countries in Select Team; the 0.1.8 look left it and the
                            # two below out of this menu (Discord, laracroft7826 15.10.: "it was in the old one")
                            ("League order", "league_order"),
                            # the counties of Hungary, say, for the regional groups of a division (D2 09.12.2026:
                            # it was only a button of the New leagues page, not found from here)
                            ("Regions of a country", "edit_zones"),
                            ("Seasons of the game's leagues", "game_seasons")):
            m.addAction(_(label)).triggered.connect(lambda _c=False, n=name: getattr(self.nl(), n)())
        m.addAction(_("Confederation logos")).triggered.connect(self.confederation_logos)
        m.addSeparator()
        m.addAction(_("World name and file...")).triggered.connect(lambda: self.app.open_page("NewLeagues"))
        more.setMenu(m)
        self.actions.addWidget(more)

        split = QSplitter(Qt.Horizontal)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 10, 0)
        lv.setSpacing(8)
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Find a league or country..."))
        # B410 (Vicentico 10.11., GigaPack 343 leagues): every key refilled the whole list, the
        # places table (317 rows of boxes) and the crests of the league shown twice, 0.4-1.3 s a
        # key; now the list only, a moment after the last key
        self._find = QTimer(self)
        self._find.setSingleShot(True)
        self._find.setInterval(250)
        self._find.timeout.connect(lambda: self.fill(places=False))
        self.search.textChanged.connect(lambda *_a: self._find.start())
        lv.addWidget(self.search)
        chips = QHBoxLayout()
        chips.setSpacing(6)
        self.filter = QButtonGroup(self)
        self.chips = []
        for i, text in enumerate(("All", "Ours", "Changed")):
            b = QPushButton(_(text))
            self.chips.append((b, _(text)))
            b.setObjectName("tab")
            b.setCheckable(True)
            b.setChecked(i == 0)
            self.filter.addButton(b, i)
            chips.addWidget(b)
        chips.addStretch(1)
        self.filter.idClicked.connect(lambda *_a: self.fill(places=False))
        lv.addLayout(chips)
        self.tree = LeagueTree()
        self.tree.currentItemChanged.connect(lambda *_a: self.show_current())
        self.tree.moved.connect(self.save_order)
        # save_order sorts the recipe's leagues, so the rows' indexes into it are refilled after
        self.tree.moved.connect(lambda: QTimer.singleShot(0, self.fill))
        lv.addWidget(self.tree, 1)
        self.count = hint("")
        # B93 (vmican, 16.10.): the 0.2.3 table of places is back -- the order and where the last
        # Build put each league in Select Team -- behind a button next to the counter
        self.b_places = QPushButton(_("Places in Select Team"))
        self.b_places.setCheckable(True)
        self.b_places.setToolTip(_("The order of your leagues and where the last Build put each one in "
                                   "Select Team. * = the order changed since: Build again to see where it goes."))
        self.b_places.toggled.connect(lambda *_a: self.show_current())
        lv.addWidget(row(self.count, "stretch", self.b_places))
        split.addWidget(left)

        self.right = QStackedWidget()
        # a league of ours
        ours = QWidget()
        ov = QVBoxLayout(ours)
        ov.setContentsMargins(10, 0, 0, 0)
        ov.setSpacing(10)
        self.o_tag = QLabel(_("OURS"))
        self.o_tag.setObjectName("eyebrow")
        ov.addWidget(self.o_tag)
        self.o_name = QLabel("")
        self.o_name.setObjectName("bigtitle")
        self.o_logo = QLabel()
        self.o_logo.setFixedSize(64, 64)
        self.o_logo.setAlignment(Qt.AlignCenter)
        ov.addWidget(row(self.o_logo, self.o_name, "stretch"))
        f = QFormLayout()
        f.setHorizontalSpacing(18)
        f.setVerticalSpacing(8)
        self.o_form = f
        self.o_rows = {}
        for key in ("Country", "Clubs", "Format", "Division", "Up / down", "Continental qualification", "League ID"):
            lab = QLabel("")
            lab.setWordWrap(True)
            self.o_rows[key] = lab
            f.addRow(_(key), lab)
        ov.addLayout(f)
        self.o_crests = QGridLayout()
        self.o_crests.setSpacing(10)
        self.o_crests.setColumnStretch(5, 1)
        ov.addLayout(self.o_crests)
        b_edit = QPushButton(_("Edit league..."))
        b_edit.setObjectName("primary")
        b_edit.clicked.connect(lambda: self.on_ours("edit"))
        b_low = QPushButton(_("Add lower tier"))
        self.o_low = b_low
        b_low.clicked.connect(lambda: self.on_ours("add_lower"))
        b_clubs = QPushButton(_("Clubs and names"))
        b_clubs.clicked.connect(self.to_clubs)
        b_pl = QPushButton(_("Players"))
        b_pl.clicked.connect(self.to_players)
        b_rm = QPushButton(_("Remove"))
        b_rm.setObjectName("danger")
        b_rm.clicked.connect(lambda: self.on_ours("remove"))
        self.ours_exchange = QPushButton(_("Exchange clubs..."))
        self.ours_exchange.setEnabled(False)
        self.ours_exchange.clicked.connect(self.exchange_clubs)
        ov.addWidget(row(b_edit, b_low, b_clubs, b_pl, self.ours_exchange, "stretch", b_rm))
        ov.addStretch(1)
        # 0.2.4: in a scroll area of its own: at 1280x720 the rows (wrapped labels) were squeezed
        # into each other; now they keep their height and the panel scrolls
        o_sa = QScrollArea()
        o_sa.setWidgetResizable(True)
        o_sa.setFrameShape(QScrollArea.NoFrame)
        o_sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        o_sa.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        o_sa.setWidget(ours)
        self.right.addWidget(o_sa)
        # a league of the game: the game's leagues panel, without its own list
        self.game = GameLeagues(app)
        self.game_exchange = QPushButton(_("Exchange clubs..."))
        self.game_exchange.setEnabled(False)
        self.game_exchange.clicked.connect(self.exchange_clubs)
        self.game.club_actions.layout().insertWidget(2, self.game_exchange)
        self.game.list.parentWidget().hide()
        self.game.outer.setContentsMargins(10, 0, 0, 0)
        for i in range(self.game.actions.count()):
            w = self.game.actions.itemAt(i).widget()
            if w:
                w.hide()
        for lab in self.game.findChildren(QLabel, "hint"):
            if lab.parentWidget() is self.game and lab is not self.game.banner:
                lab.hide()
                break
        self.right.addWidget(self.game)
        self.empty = hint(_("Pick a league on the left."))
        self.empty.setAlignment(Qt.AlignCenter)
        self.right.addWidget(self.empty)
        # the places table (B93)
        self.places = QTableWidget(0, 6)
        self.places.setHorizontalHeaderLabels(["#", _("League"), _("Country"), _("Division"), _("Select Team"),
                                               _("League ID")])
        self.places.horizontalHeaderItem(0).setToolTip(_("The league's place in the order: the first ones get a "
                                                         "place in Select Team"))
        self.places.horizontalHeaderItem(4).setToolTip(_("Where the last Build put the league in Select Team. Pick a group "
                                                         "of the game's here and the league takes its place"))
        self.places.verticalHeader().hide()
        self.places.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.places.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.places.setAlternatingRowColors(True)
        self.places.horizontalHeader().setStretchLastSection(True)
        self.right.addWidget(self.places)
        split.addWidget(self.right)
        split.setSizes([340, 900])
        split.setStretchFactor(1, 1)
        self.exchange_status = hint("")
        self.exchange_status.setWordWrap(True)
        self.exchange_status.hide()
        self.outer.addWidget(self.exchange_status)
        self.outer.addWidget(split, 1)
        self.project.changed.connect(self.on_change(self.fill))
        self._countries = (None, None, {})        # (tables, {game league's regulation id: country})
        self._list_filtered = False
        self._flag_source = None

    def confederation_logos(self):
        from .world_presentation import ConfederationLogosDialog
        dialog = ConfederationLogosDialog(self, self.project)
        if dialog.finish():
            dialog.apply()

    def nl(self):
        """the New leagues page, whose tools the More menu and the buttons use"""
        return self.app.page("NewLeagues")

    def shown(self):
        self.need_tables()
        self.game.need_tables() or self.game.fill()
        self.fill()

    def refresh(self):
        self.fill()

    def plan_read(self):
        """the world's plan came in from the worker that read it (builder.built_plan then=): the
        page shows its ids and places now"""
        if self.isVisible():
            self.fill()

    # ---- the list ----
    def entries(self, order=None):
        """[(key, continent, name, kind, payload)] in the order to show: kind "game" / "ours";
        key "g<competition id>" / "o<name>"; payload the game's row or the recipe's index"""
        P = self.project
        changed = P.edits("leagues")
        out = []
        friendly = B.game_info(P.base).get("friendly_cids", set()) if P.base else set()
        for rid, cid, name, teams in sorted(P.game_lgs, key=lambda x: x[0]):
            if cid in friendly:              # the pre-season tournaments: cups, not leagues
                continue
            e = changed.get(str(rid), {})
            out.append(("g%d" % cid, P.game_confeds.get(cid, 0), e.get("name", name),
                        "changed" if e else "game", (rid, cid, name, teams)))
        # #140 (mato 17.11.): the game's clubs in no league were reachable only from the game's
        # leagues panel's own list, hidden here since 0.1.8 -- in the exe Edit club could not reach
        # them. The group is a row of the list now, under Other, its clubs on the right as a
        # league's. National teams stay on Players (Call up players...): Edit club on them (name,
        # manager, stadium) is not checked in the game
        for gid, name, teams in P.game_groups():
            if gid == OTHERS:
                out.append(("x%d" % gid, 0, name, "group", (gid, None, name, teams)))
        for i, L in enumerate(P.recipe["leagues"]):
            out.append(("o" + L["name"], P.confeds.get(L.get("country", ""), 0), L["name"], "ours", i))
        order = order if order is not None else LeagueOrder(P)
        return sorted(out, key=lambda e: order.key(e[0], e[1], order.country(self.country(e)),
                                                   self.division(e), e[2]))

    def country(self, e):
        """Country of a league from the recipe or the game's tables."""
        P = self.project
        kind, payload = e[3:]
        if kind == "ours":
            return P.recipe["leagues"][payload].get("country", "")
        if kind == "group":
            return ""
        if self._countries[:2] != (P.base, id(P.game_lgs)):
            try:
                self._countries = (P.base, id(P.game_lgs), B.game_league_countries(P.base, P.game_lgs) if P.base else {})
            except Exception:           # tables that do not read: the game's leagues by name only
                self._countries = (P.base, id(P.game_lgs), {})
        return self._countries[2].get(payload[0], "")

    def division(self, e):
        kind, payload = e[3:]
        if kind == "ours":
            return added_division(self.project, self.project.recipe["leagues"][payload])
        if kind != "group":
            return self.project.parent_tiers.get(payload[0])

    def country_search(self, query):
        """Match country names and aliases using the builder's country choices."""
        names = set(self.project.countries).union(B.COUNTRY_ALIASES.values())
        matching = {fold(country) for label, country in B.country_choices(names)
                    if query in fold(label)}
        matched = {}

        def matches(country):
            if country not in matched:
                name = fold(country)
                matched[country] = (query in name or name in matching
                                    or bool(matching and country not in names
                                            and fold(B.country_of(country, names)) in matching))
            return matched[country]

        return matches

    def load_country_flags(self, countries, custom):
        game = self.app.game
        base, world = self.project.base, self.project.recipe.get("world", "")
        source = game, getattr(game, "sider_dir", ""), base, world, countries, custom
        if source == self._flag_source:
            return
        self._flag_source = source
        self.tree.set_country_flags({})
        if not countries or not (custom or getattr(game, "folder", "")):
            return

        def ready(images):
            if not isValid(self) or self._flag_source is not source:
                return
            flags = {}
            for country, data in images.items():
                preview = QPixmap()
                if preview.loadFromData(data):
                    flags[country] = preview.scaled(16, 11, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.tree.set_country_flags(flags)

        run_job(lambda _progress: gamecrest.country_flags(game, base, countries, world, custom),
                ready, lambda _trace: None)

    def fill(self, places=True):
        """the list of leagues; places: the places table too and the league on the right shown
        again (a change of the world). The search and the All/Ours/Changed chips touch neither:
        the right side is shown again only when another league is the current one"""
        q = fold(self.search.text().strip())
        want = self.filter.checkedId()
        matches_country = self.country_search(q) if q else None
        self._list_filtered = bool(q or want)
        cur = self.tree.currentItem()
        key = cur.data(0, ROLE)[0] if cur and cur.data(0, ROLE) else None
        # antonimus_ 26.11.2026: after an edit of a league's name, or a league removed, the list went
        # back to its top -- it stays where it was scrolled to, the league renamed stays selected,
        # and for one removed the league that came after it on screen (or the one before)
        renamed = getattr(self.project, "renamed", None) or {}
        while key and key[:1] == "o" and key[1:] in renamed:
            key = "o" + renamed.pop(key[1:])
        after = []
        if cur is not None and cur.parent() is not None:
            rows = [(h.child(j).data(0, ROLE) or ("",))[0] for i in range(self.tree.topLevelItemCount())
                    for h in [self.tree.topLevelItem(i)] for j in range(h.childCount())]
            n = rows.index(cur.data(0, ROLE)[0]) if cur.data(0, ROLE) and cur.data(0, ROLE)[0] in rows else -1
            if n >= 0:
                after = rows[n + 1:] + rows[:n][::-1]
        view = (q, want)
        top = self.tree.verticalScrollBar().value() if view == getattr(self, "_view", None) else None
        self._view = view
        self.tree.blockSignals(True)
        self.tree.searching = bool(q)
        self.tree.clear()
        heads = {}
        for code, cname in CONTINENTS:
            h = QTreeWidgetItem([_(cname).upper(), ""])
            h.setData(0, CONTINENT_ROLE, code)
            h.setFlags(Qt.ItemIsEnabled | Qt.ItemIsDropEnabled)
            h.setForeground(0, QBrush(QColor(theme.SUBTLE)))
            fnt = h.font(0)
            fnt.setBold(True)
            fnt.setPointSizeF(fnt.pointSizeF() * 0.85)
            h.setFont(0, fnt)
            heads[code] = h
        tags = {"game": (_("game"), theme.SUBTLE), "ours": (_("ours"), theme.ACCENT),
                "changed": (_("changed"), theme.WARN), "group": (_("no league"), theme.SUBTLE)}
        pick, shown, total = None, 0, 0
        kinds, items = {}, {}
        r = self.project.recipe
        world = r.get("world")
        plan = built_plan(self.app.game, world, then=self.plan_read)
        artwork = built_league_index(plan)
        game = self.app.game
        directory = world_dir(game, world)
        stock = league_artwork.for_game(game)
        missing_logos = []
        game_edits = self.project.edits("leagues")
        order = LeagueOrder(self.project)
        countries = {}
        for e in self.entries(order):
            k, conf, name, kind, payload = e
            country = self.country(e)
            flag_country = order.country(country)
            if flag_country:
                countries[flag_country] = 0
            total += 1
            kinds[kind] = kinds.get(kind, 0) + 1
            if want == 1 and kind != "ours" or want == 2 and kind != "changed":
                continue
            if matches_country and q not in fold(name) and not matches_country(country):
                continue
            it = QTreeWidgetItem(["⠿  " + name, division_label(self.division(e), tags[kind][0])])
            it.setForeground(1, QBrush(QColor(tags[kind][1])))
            it.setTextAlignment(1, Qt.AlignRight | Qt.AlignVCenter)
            # the game's clubs in no league (#140) have no place in the order: not dragged
            it.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable
                        | (Qt.ItemIsDragEnabled if kind != "group" else Qt.NoItemFlags))
            it.setData(0, ROLE, e)
            if flag_country:
                it.setData(0, COUNTRY_ROLE, flag_country)
            if kind == "ours":
                pm = league_logo_preview(r["leagues"][payload], 20, directory, artwork)
            elif kind in ("game", "changed"):
                rid, cid, _original, _teams = payload
                path = game_edits.get(str(rid), {}).get("logo")
                pm = pixmap(path, 20) or pixmap(world_logo(directory, cid), 20)
                if not pm and stock:
                    pm = stock.preview(cid, 20)
                    if not pm:
                        missing_logos.append((cid, it))
            else:
                pm = None
            if pm:
                it.setIcon(0, pm)
            heads.get(conf, heads[0]).addChild(it)
            shown += 1
            if k == key:
                pick = it
            items[k] = it
        if pick is None and key:
            pick = next((items[k] for k in after if k in items), None)
        for code, _n in CONTINENTS:
            h = heads[code]
            if h.childCount():
                self.tree.addTopLevelItem(h)
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setSectionResizeMode(0, self.tree.header().ResizeMode.Stretch)
        self.tree.header().setSectionResizeMode(1, self.tree.header().ResizeMode.ResizeToContents)
        expanded = {code for code in heads if q or code not in self.tree.collapsed_continents}
        if pick is None:
            pick = next((h.child(0) for code, h in heads.items() if code in expanded and h.childCount()), None)
        if pick:
            self.tree.setCurrentItem(pick)          # signals still blocked: shown once, below
        for code, h in heads.items():
            if h.childCount():
                h.setExpanded(code in expanded)
        if top is not None:
            self.tree.verticalScrollBar().setValue(top)
        self.tree.blockSignals(False)
        custom = {order.country(league.get("country")): league["flag"]
                  for league in r["leagues"] if league.get("country") and league.get("flag")}
        self.load_country_flags(countries, custom)
        if missing_logos:
            def show_original_logos():
                for cid, item in missing_logos:
                    if isValid(item) and (preview := stock.preview(cid, 20)):
                        item.setIcon(0, preview)

            stock.request(game, (cid for cid, _item in missing_logos), self.tree, show_original_logos)
        now = pick.data(0, ROLE)[0] if pick and pick.data(0, ROLE) else None
        if places or now != key or now is None:
            self.show_current()
        # B93 (vmican, 16.10.): a group of clubs in no league ("Other Europe") is not a league --
        # it is counted apart, and the leagues with a place in Select Team are counted too
        groups = sum(1 for L in r["leagues"] if L.get("others"))
        ours = len(r["leagues"]) - groups
        groups += kinds.get("group", 0)         # the game's own clubs in no league (#140)
        total -= groups
        for (b, text), n in zip(self.chips, (total, ours, kinds.get("changed", 0))):
            b.setText("%s  %d" % (text, n))
        text = (_("%d leagues: %d of the game, %d of yours.") % (total, total - ours, ours)
                if shown == total + groups else _("%d of %d leagues shown.") % (shown, total + groups))
        if groups:
            text += "  " + (_("%d group of clubs in no league.") if groups == 1 else
                            _("%d groups of clubs in no league.")) % groups
        if plan:
            placed = sum(1 for p in plan.get("leagues") or [] if not p.get("others")
                         and p.get("slot") not in (None, fl26world.NO_SLOT))
            text += "  " + _("%d of yours with a place in Select Team.") % placed
        self.count.setText(text)
        if places:
            if self.places.isVisible():
                self.fill_places(plan)
            else:
                # B480 (17.11.2026): not on screen (Places in Select Team not pressed): on a turn of
                # its own. In the turn of a change of the world its 317 rows were 0.14-0.31 s of the
                # 0.55 s the window stood still at the end of Make it editable (220,000 players)
                self._places_plan = plan
                if not getattr(self, "_places_owed", False):
                    self._places_owed = True
                    next_turn(self.owed_places)

    def owed_places(self):
        """the places table, when fill() left it for later"""
        if getattr(self, "_places_owed", False):
            self._places_owed = False
            self.fill_places(self._places_plan)

    def fill_places(self, plan):
        """the places table: the order and where the last Build put each league in Select Team
        (the 0.2.3 New leagues columns # and Select Team, asked back by vmican, B93)"""
        r = self.project.recipe
        names = dict(self.project.parents)
        order = [L["name"] for L in r["leagues"] if not L.get("others")]
        was = [p.get("name") for p in (plan or {}).get("leagues") or []]
        rows = sorted(r["leagues"], key=lambda L: (bool(L.get("others")), order.index(L["name"]) if L["name"] in order else 0))
        self.places.setRowCount(len(rows))
        boxes = []
        for n, L in enumerate(rows):
            up = L.get("above")
            div = _("top") if up in (None, "") else _("below %s") % (names.get(up, up) if isinstance(up, int) else up)
            t = tier_of(self.project, up)
            if t:
                div = "%d  (%s)" % (t, div)
            b = built_league(self.app.game, r.get("world"), L, plan or {})
            cid = str(b["cid"]) if b.get("cid") is not None else (_("not built yet") if plan else "")
            if L.get("others"):
                num, seen, div, cid = "", _("no league (%s)") % others_labels().get(L["others"], L["others"]), "", ""
            else:
                num, seen = str(order.index(L["name"]) + 1), select_team_text(L, b, plan)
                if seen and b and L["name"] in was and was.index(L["name"]) != order.index(L["name"]):
                    seen += "  *"
            for c, v in enumerate((num, L["name"], L.get("country", ""), div, seen, cid)):
                it = QTableWidgetItem(v)
                if c == 0:
                    it.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
                self.places.setItem(n, c, it)
            pm = pixmap(L.get("logo"), 20)
            if pm:
                self.places.item(n, 1).setIcon(pm)
            self.places.removeCellWidget(n, 4)
            if not L.get("others") and not L.get("exhibition"):
                # the place of one of the game's "other" groups, picked here (vmican 02.11.)
                def box(n=n, L=L, seen=seen, b=b):
                    self.places.setCellWidget(n, 4, place_box(self, L, seen, b))
                    self.places.item(n, 4).setText("")
                boxes.append(box)
        # the combos of the rows on screen now, the rest while the window goes on answering (B411,
        # Vicentico 10.11.: the page took 2-3 s to open with a world of hundreds of leagues)
        in_steps(self, "places", boxes)
        self.places.resizeColumnsToContents()

    def save_order(self):
        """the order on screen into the recipe: league_order for the list, and the recipe's
        leagues in the same order (the order New leagues and Build use)"""
        groups = []
        for i in range(self.tree.topLevelItemCount()):
            h = self.tree.topLevelItem(i)
            groups.append([h.child(j).data(0, ROLE)[0] for j in range(h.childCount())])
        if self._list_filtered:
            # Reorder each continent's displayed keys in their original slots, leaving hidden keys in place.
            full = [e[0] for e in self.entries()]
            shown = {}
            for group in groups:
                order = iter(group)
                shown.update(dict.fromkeys(group, order))
            keys = [next(shown[k]) if k in shown else k for k in full]
        else:
            keys = [k for group in groups for k in group]
        r = self.project.recipe
        r["league_order"] = keys
        r["leagues"] = keep_continent_places(r["leagues"], keys, self.project.confeds)
        self.project.touch()

    # ---- the right side ----
    def current(self):
        it = self.tree.currentItem()
        return it.data(0, ROLE) if it else None

    def show_key(self, key):
        """pick the league of entries() key ("o<name>", "g<competition id>"); True when it is there
        (Build's Go there)"""
        if not self.tree.topLevelItemCount():
            self.fill()
        for i in range(self.tree.topLevelItemCount()):
            h = self.tree.topLevelItem(i)
            for it in [h] + [h.child(j) for j in range(h.childCount())]:
                e = it.data(0, ROLE)
                if e and e[0] == key:
                    h.setExpanded(True)
                    self.tree.setCurrentItem(it)
                    self.tree.scrollToItem(it)
                    return True
        return False

    def show_game_club(self, tid):
        """pick the game's league club tid plays in and the club in it; False when it plays in none"""
        for _rid, cid, _n, teams in self.project.game_lgs:
            if tid in teams and self.show_key("g%d" % cid):
                self.show_current()
                self.game.select_club(tid)
                return True
        return False

    def _right(self, w):
        """the right side shows w; another kind of thing than before fades in"""
        if self.right.currentWidget() is not w:
            anim.cover(self.right)
        self.right.setCurrentWidget(w)

    def exchange_clubs(self):
        from .exchange_clubs import open_exchange
        selected = self.current()
        if selected:
            open_exchange(self, selected[0])

    def update_exchange(self, selected):
        available = bool(selected and selected[3] != "group" and self.project.base)
        if available and selected[3] == "ours":
            available = not self.project.recipe["leagues"][selected[4]].get("others")
        self.game_exchange.setEnabled(available and selected[3] != "ours")
        self.ours_exchange.setEnabled(available and selected[3] == "ours")
        text = ""
        if available:
            recipe = self.project.recipe
            if (recipe.get("edits") or {}).get("swaps"):
                text = _("Legacy swaps are active. Open Exchange clubs to review or revert them.")
            else:
                try:
                    movements = (B.membership.config(recipe) or {}).get("movements", [])
                except B.membership.Error:
                    movements = []
                key = selected[0]

                def touches(ref):
                    if not isinstance(ref, dict):
                        return False
                    return key == ("g%s" % ref.get("competition") if ref.get("kind") == "game"
                                   else "o%s" % ref.get("league"))

                incoming = sum(touches(move.get("to")) for move in movements if isinstance(move, dict))
                outgoing = sum(touches(move.get("from")) for move in movements if isinstance(move, dict))
                if incoming or outgoing:
                    text = _("Membership batch: %d entering and %d leaving. Open Exchange clubs to see the effective roster.") % (incoming, outgoing)
        self.exchange_status.setText(text)
        self.exchange_status.setVisible(bool(text))

    def show_current(self):
        self.update_exchange(self.current())
        if self.b_places.isChecked():
            self.owed_places()                  # pressed before its turn came (fill())
            self._right(self.places)
            return
        e = self.current()
        if not e:
            self._right(self.empty)
            return
        k, conf, name, kind, payload = e
        if kind == "ours":
            if self.right.currentWidget() is not self.right.widget(0):
                anim.cover(self.right)
            self.show_ours(payload)
            self.right.setCurrentWidget(self.right.widget(0))
        else:
            g = self.game
            if g.search.text():
                g.search.setText("")
            for n, rowx in enumerate(g.shown_rows):
                if rowx[0] == payload[0]:
                    g.list.setCurrentRow(n)
                    break
            self._right(g)

    def show_ours(self, i):
        from .builder import built_plan, built_league, world_dir, world_crest, world_logo
        P = self.project
        r = P.recipe
        L = r["leagues"][i]
        names = dict(P.parents)
        up = L.get("above")
        div = _("top") if up in (None, "") else _("below %s") % (names.get(up, up) if isinstance(up, int) else up)
        t = tier_of(P, up)
        plan = built_plan(self.app.game, r.get("world"), then=self.plan_read)
        b = built_league(self.app.game, r.get("world"), L, plan or {})
        self.o_name.setText(L["name"])
        rows, concacaf, qualification_details = Q.league_concacaf_summary(
            r, L, P.confeds.get(L.get("country")), L.get("europe") or [])
        local = europe_text(L, is_27(self.app.game), rows=rows)
        qualification = ", ".join(([local] if local else []) + concacaf)
        self.o_rows["Continental qualification"].setToolTip("\n".join(qualification_details))
        vals = {"Country": L.get("country", ""), "Clubs": str(L.get("clubs", "")), "Format": fmt_text(L),
                "Division": ("%d  (%s)" % (t, div)) if t else div,
                "Up / down": updown_text(r, L, names),
                "Continental qualification": qualification or "—",
                "League ID": str(b["cid"]) if b.get("cid") is not None else
                (_("not built yet") if plan else "—")}
        # B54: a group of clubs in no league (plan["others"], e.g. Other Africa teams) never gets a
        # competition, so no league id, format or division: say what it is instead of "not built yet"
        others = L.get("others")
        if others:
            vals["League ID"] = _("no league (%s)") % others_labels().get(others, others)
        for k, v in vals.items():
            self.o_rows[k].setText(v)
        for k in ("Format", "Division", "Up / down", "Continental qualification"):
            self.o_form.setRowVisible(self.o_rows[k], not others)
        self.o_low.setEnabled(not others)
        # B89: a world installed from a zip carries no source pictures (the recipe's paths are the
        # author's); the built world folder has every crest and logo, so fall back to those
        wdir = world_dir(self.app.game, r.get("world"))
        pm = pixmap(L.get("logo"), 60) or pixmap(world_logo(wdir, b.get("cid")), 60)
        self.o_logo.setPixmap(pm if pm else QPixmap())
        self.o_logo.setVisible(bool(pm))
        self.show_crests(L, b, wdir)

    def show_crests(self, L, b=None, wdir=""):
        """the league's clubs, crest over short name, five to a row; `b` the built league (its team
        ids) and `wdir` the world folder, for the crests the build wrote (B89: zip worlds)"""
        from .builder import world_crest      # B103: was imported in show_ours only -> NameError here
        teams = list((b or {}).get("teams") or [])
        while self.o_crests.count():
            w = self.o_crests.takeAt(0).widget()
            if w:
                w.hide()
                w.setParent(None)
                w.deleteLater()
        P = self.project
        crests = list(L.get("club_crests") or [])
        abbrs = list(L.get("club_abbrs") or [])
        names = list(L.get("club_names") or [])
        kits = L.get("club_kits") or []
        game = {int(e.get("at", -1)): e for e in L.get("game_clubs") or []}
        for k in range(int(L.get("clubs") or 0)):
            path, kit = (crests[k] if k < len(crests) else None), (kits[k] if k < len(kits) else None)
            name = names[k] if k < len(names) and names[k] else ""
            abbr = abbrs[k] if k < len(abbrs) and abbrs[k] else ""
            if k in game:
                tid = int(game[k]["id"])
                ed = P.edits("clubs").get(str(tid), {})
                gname, gshort = P.game_cl.get(tid, (str(tid), ""))
                path, kit = ed.get("crest"), ed.get("kit") or None
                name, abbr = ed.get("name") or gname, ed.get("abbr") or gshort
            cell = QLabel()
            cell.setAlignment(Qt.AlignHCenter | Qt.AlignTop)
            cell.setFixedWidth(64)
            pm = pixmap(path, 44, kit)
            if not pm:
                tid = int(game[k]["id"]) if k in game else (teams[k] if k < len(teams) else None)
                pm = pixmap(world_crest(wdir, tid), 44)
                if not pm and k in game:          # B108: a club of the game keeps the game's crest
                    from .. import gamecrest
                    try:
                        pm = pixmap(gamecrest.crest(self.app.game, tid), 44)
                    except Exception:
                        pm = None
            if pm:
                cell.setPixmap(pm)
            else:
                cell.setText("—")
                cell.setFixedHeight(44)
            cap = QLabel(abbr or name[:3])
            cap.setObjectName("subtle")
            cap.setAlignment(Qt.AlignHCenter)
            box = QWidget()
            bv = QVBoxLayout(box)
            bv.setContentsMargins(0, 0, 0, 0)
            bv.setSpacing(2)
            bv.addWidget(cell, 0, Qt.AlignHCenter)
            bv.addWidget(cap)
            box.setToolTip(name)
            self.o_crests.addWidget(box, k // 5, k % 5)

    def to_clubs(self):
        """Clubs and names: the Clubs page on the league picked here (it showed the league last
        picked there -- Xxspedd 03.11.)"""
        e = self.current()
        self.app.open_page("NewClubs")
        if e and e[3] == "ours":
            nc = self.app.page("NewClubs")
            nc.combo.setCurrentText(e[2])
            nc.show_clubs()

    def to_players(self):
        """Players: that page on the league picked here, as Clubs and names"""
        e = self.current()
        self.app.open_page("Players")
        if e and e[3] == "ours":
            pp = self.app.page("Players")
            # findData() does not match a tuple: compared one by one, as Players keeps its pick
            i = next((n for n in range(pp.lg.count()) if pp.lg.itemData(n) == ("new", e[2])), -1)
            if i >= 0:
                pp.lg.setCurrentIndex(i)

    def on_ours(self, what):
        """run a New leagues button on the league picked here"""
        if what == "edit" and self._find.isActive():
            self._find.stop()
            self.fill(False)
        e = self.current()
        if not e or e[3] != "ours":
            return
        nl = self.nl()
        # the league named for New leagues' button, not its list filled to pick it there (B480,
        # 17.11.2026: Edit here filled New leagues' 317 rows, logos and Select Team boxes first --
        # 3.3 s of a stopped window with the GigaPack in the exe test of beta4p)
        nl._pick = e[4]
        try:
            if what == "edit":
                nl.edit(self.visible_edit_order, self.select_edit_league)
            else:
                getattr(nl, what)()
        finally:
            nl._pick = None

    def visible_edit_order(self):
        order = []
        for i in range(self.tree.topLevelItemCount()):
            group = self.tree.topLevelItem(i)
            if group.isHidden() or not group.isExpanded():
                continue
            for j in range(group.childCount()):
                item = group.child(j)
                if not item.isHidden():
                    entry = item.data(0, ROLE)
                    if entry[3] == "ours":
                        order.append(entry[4])
        return order

    def select_edit_league(self, index):
        self.show_key("o" + self.project.recipe["leagues"][index]["name"])

    def remove_leagues(self):
        dialog = RemoveLeaguesDialog(self)
        self.project.changed.connect(dialog.reject)
        try:
            confirmed = dialog.exec() == QDialog.Accepted
        finally:
            self.project.changed.disconnect(dialog.reject)
            dialog.deleteLater()
        if confirmed:
            apply_league_removal(self.project, dialog.changes)

    def add(self):
        self.nl().add()
