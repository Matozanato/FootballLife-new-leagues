"""Recipe-driven exchanges from the released Leagues workspace."""
import os

from PySide6.QtCore import QSignalBlocker, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor, QIcon, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QGroupBox, QHeaderView, QHBoxLayout,
                               QLabel, QLineEdit, QMessageBox, QPushButton,
                               QStyledItemDelegate, QTreeWidget, QTreeWidgetItem, QVBoxLayout)

import leaguebuilder as B
import membership

from .. import gamecrest
from ..i18n import _, tr
from ..pickers import ClubChoice, ClubCrests, LeagueChoice, LeaguePicker, search_text
from ..project import built_team_ids
from ..ui import error, hint, row, run_job
from .builder import built_league_index, built_plan, find_built_league, pixmap, world_crest, world_dir


def legacy_pairs(project):
    return (project.recipe.get("edits") or {}).get("swaps") or []


def plan_exchange(project, recipe, previous=None, *, catalog=False):
    if not project.base:
        raise B.BuildError(_("Unpack the game's tables in Settings before exchanging clubs."))
    B.use_game(project.app.game.folder)
    return B.plan(recipe, project.base, previous, exchange_view=catalog)


class ExchangePicker(LeaguePicker):
    artwork_changed = Signal()

    def refresh_logos(self, *args):
        super().refresh_logos(*args)
        self.artwork_changed.emit()


def tint(item, direction):
    colours = {_("↑ Promotion"): ("#20372d", "#8bd4a5"),
               _("↓ Relegation"): ("#39282c", "#f0a0a8")}.get(direction)
    for column in range(item.columnCount()):
        item.setData(column, Qt.UserRole + 2, colours[0] if colours else None)
        item.setForeground(column, QBrush(QColor(colours[1])) if colours else QBrush())


class MovementDelegate(QStyledItemDelegate):
    def paint(self, painter, option, index):
        super().paint(painter, option, index)
        colour = index.data(Qt.UserRole + 2)
        if colour:
            shade = QColor(colour)
            shade.setAlpha(85)
            painter.fillRect(option.rect, shade)


class ExchangePanel(QGroupBox):
    def __init__(self, title, on_league, on_selection):
        super().__init__(title)
        layout = QVBoxLayout(self)
        self.selector = ExchangePicker(self)
        self.selector.setAccessibleName(title)
        self.selector.currentIndexChanged.connect(on_league)
        self.logo = QLabel()
        self.logo.setFixedSize(40, 40)
        self.logo.setAlignment(Qt.AlignCenter)
        self.selector.previous.hide()
        self.selector.following.hide()
        font = self.selector.font()
        font.setBold(True)
        self.selector.setFont(font)
        league = QHBoxLayout()
        league.addWidget(self.logo)
        league.addWidget(self.selector, 1)
        layout.addLayout(league)
        self.selector.artwork_changed.connect(self.refresh_logo)
        self.info = hint("")
        layout.addWidget(self.info)
        self.problem = hint("")
        self.problem.setWordWrap(True)
        layout.addWidget(self.problem)
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Find a club..."))
        self.search.setAccessibleName(title + " " + _("club search"))
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter)
        layout.addWidget(self.search)
        self.list = QTreeWidget()
        self.list.setHeaderLabels([_("Club"), _("Movement")])
        self.list.header().setStretchLastSection(False)
        self.list.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.list.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.list.setRootIsDecorated(False)
        self.list.setIconSize(QSize(24, 24))
        self.list.setAlternatingRowColors(True)
        self.list.setSelectionMode(QAbstractItemView.NoSelection)
        self.list.setItemDelegate(MovementDelegate(self.list))
        self.list.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.list.setAccessibleName(title + " " + _("clubs"))
        self.list.itemChanged.connect(on_selection)
        layout.addWidget(self.list, 1)
        self.count = QLabel("")
        layout.addWidget(self.count)

    def refresh_logo(self):
        icon = self.selector.itemIcon(self.selector.currentIndex())
        if icon.isNull():
            self.logo.setText("—")
        else:
            self.logo.setPixmap(icon.pixmap(36, 36))

    def items(self):
        return [self.list.topLevelItem(i) for i in range(self.list.topLevelItemCount())]

    def selected(self):
        return [item for item in self.items() if item.checkState(0) == Qt.Checked]

    def filter(self, text):
        query = search_text(text)
        for item in self.items():
            item.setHidden(query not in search_text(item.text(0)))

    def clear(self):
        with QSignalBlocker(self.list):
            for item in self.items():
                if item.flags() & Qt.ItemIsUserCheckable:
                    item.setCheckState(0, Qt.Unchecked)


class ExchangeClubsDialog(QDialog):
    def __init__(self, parent, project, key, catalog, previous=None):
        super().__init__(parent)
        self.project, self.catalog = project, catalog
        self.previous = previous
        self.generation = getattr(project, "_gen", 0)
        self.setObjectName("adddialog")
        self.setWindowTitle(_("Exchange Clubs"))
        self.resize(1000, 820)
        self.setMinimumSize(760, 665)
        self.artwork = {}
        self.crests = ClubCrests(self)
        self.world = world_dir(project.app.game, project.recipe.get("world"))
        self.built = built_league_index(previous)
        self.recipes = {p["name"]: p for p in project.recipe.get("leagues", [])}
        self.newlife = {str(n): tid for p in self.built.values()
                        for n, tid in (p.get("newlife_tid") or {}).items()}
        self.stock_names = B.game_info(project.base)["clubs"]
        self.global_problem = membership.world_problem(project.recipe)
        country_ids = {fid: name for name, fid in B.country_ids(project.base)}
        country = catalog[key]["country"]
        self.choices = []
        for k, league in catalog.items():
            if k != key and (not country or league["country"] != country):
                continue
            original = league["ref"]["kind"] == "game"
            name = league["name"]
            edits = (project.recipe.get("edits") or {}).get("leagues") or {}
            edit = edits.get(str(league["ref"].get("regulation")), {})
            self.choices.append(LeagueChoice(k, edit.get("name") or name, country_ids.get(country, ""),
                                             original=original, competition_id=league["cid"],
                                             logo=edit.get("logo"), division=league["tier"]))
        self.labels = {c.key: c.name for c in self.choices}
        outer = QVBoxLayout(self)
        heading = QLabel(_("Exchange Clubs"))
        heading.setObjectName("bigtitle")
        outer.addWidget(heading)
        self.flag = QLabel("—")
        country_name = country_ids.get(country, "")
        outer.addWidget(row(self.flag, QLabel(country_name), "stretch"))
        outer.addWidget(hint(_("Select an equal number of clubs in both leagues, then review the exchange.")))
        if country_name:
            game, base, world = project.app.game, project.base, project.recipe.get("world", "")
            from shiboken6 import isValid

            def ready(images):
                if isValid(self) and images.get(country_name):
                    flag = QPixmap()
                    if flag.loadFromData(images[country_name]):
                        self.flag.setPixmap(flag.scaled(26, 18, Qt.KeepAspectRatio, Qt.SmoothTransformation))

            run_job(lambda _progress: gamecrest.country_flags(game, base, {country_name: country}, world),
                    ready, lambda _trace: None)
        self.warning = hint("")
        self.warning.setWordWrap(True)
        outer.addWidget(self.warning)
        panels = QHBoxLayout()
        self.source = ExchangePanel(_("Source league"), self.source_changed, self.refresh_summary)
        self.destination = ExchangePanel(_("Destination league"), self.destination_changed, self.refresh_summary)
        for panel in (self.source, self.destination):
            panels.addWidget(panel, 1)
        outer.addLayout(panels, 1)
        self.pending_box = QGroupBox(_("Pending movements"))
        pending_layout = QVBoxLayout(self.pending_box)
        self.pending = self.movement_table()
        self.pending.setMaximumHeight(132)
        pending_layout.addWidget(self.pending)
        outer.addWidget(self.pending_box)
        impact = QGroupBox(_("Impact summary"))
        impact_layout = QVBoxLayout(impact)
        impact_row, self.impact_cells = self.league_impact()
        impact_layout.addLayout(impact_row)
        self.status = hint("")
        self.status.setWordWrap(True)
        impact_layout.addWidget(self.status)
        self.preservation = hint(_("Club identities and TeamIDs, squads, kits, crests and league formats are preserved."))
        self.preservation.setWordWrap(True)
        impact_layout.addWidget(self.preservation)
        outer.addWidget(impact)
        self.validation = QTimer(self, singleShot=True, interval=350)
        self.validation.timeout.connect(self.validate_selection)
        self.source.selector.artwork_changed.connect(self.update_impact)
        self.destination.selector.artwork_changed.connect(self.update_impact)
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        buttons.rejected.connect(self.reject)
        self.clear_button = QPushButton(_("Clear selection"))
        self.clear_button.clicked.connect(self.clear)
        self.review_button = buttons.addButton(_("Review changes"), QDialogButtonBox.ActionRole)
        self.review_button.setObjectName("primary")
        self.review_button.clicked.connect(self.review)
        outer.addWidget(row(self.clear_button, "stretch", buttons, stretch=False))
        with QSignalBlocker(self.source.selector):
            self.source.selector.set_choices(self.choices, key)
        self.source.selector.set_flag_source(project.app.game, project, self.choices)
        self.source_changed()

    def source_changed(self, *_):
        chosen = self.source.selector.currentData()
        destinations = [c for c in self.choices if c.key != chosen]
        preferred = self.destination.selector.currentData()
        if not any(c.key == preferred for c in destinations):
            preferred = next((c.key for c in destinations if not self.catalog[c.key]["problem"]), None)
        with QSignalBlocker(self.destination.selector):
            self.destination.selector.set_choices(destinations, preferred)
        self.destination.selector.set_flag_source(self.project.app.game, self.project, destinations)
        self.refresh_lists()

    def destination_changed(self, *_):
        self.refresh_lists()

    def refresh_lists(self):
        a = self.catalog.get(self.source.selector.currentData())
        b = self.catalog.get(self.destination.selector.currentData())
        for panel, league, other in ((self.source, a, b), (self.destination, b, a)):
            self.fill(panel, league, other)
        self.refresh_summary()

    @staticmethod
    def direction(a, b):
        if a["tier"] < b["tier"]:
            return _("↓ Relegation")
        if a["tier"] > b["tier"]:
            return _("↑ Promotion")
        return _("↔ Exchange")

    def club_choice(self, club):
        ref = club["ref"]
        league = self.recipes.get(club.get("league"), {})
        place = club.get("place")
        tid = ref.get("id") if ref and ref["kind"] == "game" else None
        edited = ((self.project.recipe.get("edits") or {}).get("clubs") or {}).get(str(tid), {})
        names = league.get("club_names") or []

        def item(key):
            values = league.get(key) or []
            return values[place] if place is not None and place < len(values) else None

        if tid is not None:
            name = edited.get("name") or self.stock_names.get(tid, (str(tid),))[0]
            path, kit = edited.get("crest"), edited.get("kit")
        else:
            name = (B.club_name({"name": league["name"], "club_names": names}, place)
                    if league else str(club.get("replacement")))
            path, kit = item("club_crests"), item("club_kits")
            if ref and ref["kind"] == "newlife":
                tid = self.newlife.get(str(ref["id"]))
            elif league and place is not None:
                built = find_built_league(self.built, league)
                ids = built_team_ids(built, names, league["clubs"])
                tid = ids[place] if place < len(ids) else None
            elif isinstance(club.get("replacement"), int):
                tid = club["replacement"]
                name = self.stock_names.get(tid, (str(tid),))[0]
        key = membership._club_key(ref) if ref else ("replacement", name, tid)
        original = bool(ref and ref["kind"] == "game") or isinstance(club.get("replacement"), int)
        self.artwork[key] = path, kit
        return ClubChoice(key, name, team_id=tid, original=original)

    def club_crest_context(self):
        return self.world, self.generation

    def club_crest_loader(self, choices):
        game, directory = self.project.app.game, self.world
        artwork = {choice.key: self.artwork[choice.key] for choice in choices}

        def load(_progress):
            for club in choices:
                path, kit = artwork[club.key]
                if not path or not os.path.isfile(path):
                    path = world_crest(directory, club.team_id)
                    if not path and club.original:
                        path = gamecrest.crest(game, club.team_id)
                artwork[club.key] = path, kit
            return artwork

        return load

    def paint_crests(self):
        for panel in (self.source, self.destination):
            with QSignalBlocker(panel.list):
                for item in panel.items():
                    item.setIcon(0, self.crests.icon(item.data(0, Qt.UserRole + 1), self.paint_crests))
        self.fill_movements(self.pending)

    def fill(self, panel, league, other):
        with QSignalBlocker(panel.list):
            panel.list.clear()
            panel.problem.clear()
            panel.info.clear()
            if not league:
                panel.problem.setText(_("No second league is available in this country."))
                return
            origin = _("GAME") if league["ref"]["kind"] == "game" else _("OURS")
            panel.info.setText(_("Division %d · %s") % (league["tier"], origin))
            panel.problem.setText(tr(league["problem"] or ""))
            panel.problem.setVisible(bool(league["problem"]))
            problem = league["problem"] or self.global_problem or (
                other["problem"] if other else _("No second league is available in this country.")
            )
            clubs = [(self.club_choice(club), club["ref"]) for club in league["clubs"]]
            for choice, ref in sorted(clubs, key=lambda item: search_text(item[0].name)):
                item = QTreeWidgetItem([choice.name, ""])
                item.setData(0, Qt.UserRole, ref)
                item.setData(0, Qt.UserRole + 1, choice)
                if not problem and ref:
                    item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                    item.setCheckState(0, Qt.Unchecked)
                else:
                    item.setFlags(item.flags() & ~(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable))
                    explanation = tr(problem) if problem else _(
                        "This place is assigned by an existing game-club replacement."
                    )
                    item.setToolTip(0, explanation)
                    item.setData(0, Qt.AccessibleDescriptionRole, explanation)
                panel.list.addTopLevelItem(item)
            panel.filter(panel.search.text())
        self.paint_crests()

    def clear(self):
        self.source.clear()
        self.destination.clear()
        self.refresh_summary()

    def selection(self):
        return self.source.selected(), self.destination.selected()

    def refresh_summary(self, *_args):
        a, b = self.selection()
        keys = self.source.selector.currentData(), self.destination.selector.currentData()
        first, second = (self.catalog.get(k) for k in keys)
        eligible = bool(first and second and a and len(a) == len(b)
                        and not (first["problem"] or second["problem"] or self.global_problem))
        self.validation.stop()
        self.review_button.setEnabled(False)
        self.preservation.hide()
        self.update_impact()
        if self.global_problem:
            self.warning.setText(_("Country Rules are active. Use a world without Country Rules to exchange clubs."))
        elif not second:
            self.warning.setText(_("Add or choose another compatible league in this country."))
        else:
            self.warning.clear()
        self.warning.setVisible(bool(self.warning.text()))
        for panel, league, other, selected, incoming in ((self.source, first, second, a, b),
                                                         (self.destination, second, first, b, a)):
            size = len(league["clubs"]) if league else 0
            panel.count.setText(_("%d selected · Clubs: %d → %d") % (len(selected), size,
                                                                    size - len(selected) + len(incoming)))
            with QSignalBlocker(panel.list):
                for item in panel.items():
                    direction = self.direction(league, other) if other and item.checkState(0) == Qt.Checked else ""
                    item.setText(1, direction)
                    tint(item, direction)
        self.pending_box.setTitle(_("Pending movements · %d") % (len(a) + len(b)))
        self.fill_movements(self.pending)
        problem = self.warning.text() or (first and first["problem"]) or (second and second["problem"])
        if problem:
            self.status.setText(tr(problem))
        elif not a and not b:
            self.status.setText(_("No movements selected."))
        elif len(a) != len(b):
            self.status.setText(_("Unbalanced selection."))
        elif eligible:
            self.status.setText(_("Checking league sizes and movements…"))
            self.validation.start()

    def validate_selection(self):
        try:
            self.draft()
        except (B.BuildError, membership.Error, OSError, ValueError) as exc:
            self.status.setText(tr(str(exc)))
            self.review_button.setEnabled(False)
            return
        self.status.setText(_("Valid exchange — ready to review. Both league sizes are preserved."))
        self.preservation.show()
        self.review_button.setEnabled(True)

    def league_impact(self):
        layout = QHBoxLayout()
        cells = []
        for _index in range(2):
            icon, text = QLabel(), QLabel()
            icon.setFixedSize(32, 32)
            text.setWordWrap(True)
            text.setTextFormat(Qt.PlainText)
            layout.addWidget(row(icon, text), 1)
            cells.append((icon, text))
        return layout, cells

    def update_impact(self, cells=None):
        a, b = self.selection()
        for panel, cell, leaving, entering in zip((self.source, self.destination),
                                                 cells or self.impact_cells, (a, b), (b, a)):
            icon, text = cell
            key = panel.selector.currentData()
            size = len(self.catalog[key]["clubs"]) if key else 0
            logo = panel.selector.itemIcon(panel.selector.currentIndex())
            if logo.isNull():
                icon.setText("—")
            else:
                icon.setPixmap(logo.pixmap(30, 30))
            text.setText(_("%s · %d → %d clubs") % (self.labels[key], size, size - len(leaving) + len(entering))
                         if key else "—")

    @staticmethod
    def movement_table():
        table = QTreeWidget()
        table.setRootIsDecorated(False)
        table.setSelectionMode(QAbstractItemView.NoSelection)
        table.setIconSize(QSize(24, 24))
        table.setItemDelegate(MovementDelegate(table))
        table.setHeaderLabels([_("Club"), _("Movement"), _("From → To")])
        table.header().setStretchLastSection(False)
        table.header().setSectionResizeMode(0, QHeaderView.Stretch)
        table.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        table.header().setSectionResizeMode(2, QHeaderView.Stretch)
        return table

    def fill_movements(self, table):
        table.clear()
        first, second = (panel.selector.currentData() for panel in (self.source, self.destination))
        for origin, target, selected in zip((first, second), (second, first), self.selection()):
            if not origin or not target:
                continue
            a, b = self.catalog[origin], self.catalog[target]
            direction = self.direction(a, b)
            route = _("%s (D%d) → %s (D%d)") % (self.labels[origin], a["tier"], self.labels[target], b["tier"])
            for club in selected:
                item = QTreeWidgetItem([club.text(0), direction, route])
                item.setIcon(0, club.icon(0))
                tint(item, direction)
                table.addTopLevelItem(item)

    def draft(self):
        a, b = self.selection()
        first = self.catalog[self.source.selector.currentData()]
        second = self.catalog[self.destination.selector.currentData()]
        moves = membership.combine_exchange(self.project.recipe, first["ref"], second["ref"],
                                             [item.data(0, Qt.UserRole) for item in a],
                                             [item.data(0, Qt.UserRole) for item in b])
        recipe = dict(self.project.recipe)
        membership.set_movements(recipe, moves)
        plan_exchange(self.project, recipe, self.previous)
        return moves

    def review(self):
        if not self.review_button.isEnabled():
            return
        try:
            moves = self.draft()
        except (B.BuildError, membership.Error, OSError, ValueError) as exc:
            error(self, "Exchange clubs", tr(str(exc)))
            return
        review = QDialog(self)
        review.setObjectName("adddialog")
        review.setWindowTitle(_("Review Changes"))
        review.resize(900, 460)
        layout = QVBoxLayout(review)
        title = QLabel(_("Review Changes"))
        title.setObjectName("bigtitle")
        layout.addWidget(title)
        pair, cells = self.league_impact()
        self.update_impact(cells)
        layout.addLayout(pair)
        display = self.movement_table()
        self.fill_movements(display)
        layout.addWidget(display, 1)
        layout.addWidget(hint(_("Validated exchange · Both league sizes are preserved.")))
        note = hint(_("The clubs keep their identities, squads, crests and kits and league formats. Use Build & Install, then start a new Master League to play the changed world."))
        note.setWordWrap(True)
        layout.addWidget(note)
        buttons = QDialogButtonBox()
        back = buttons.addButton(_("Back"), QDialogButtonBox.RejectRole)
        back.clicked.connect(review.reject)
        apply = buttons.addButton(_("Apply Movements"), QDialogButtonBox.AcceptRole)
        apply.setObjectName("primary")
        apply.clicked.connect(review.accept)
        layout.addWidget(buttons)
        if review.exec() != QDialog.Accepted:
            return
        if self.generation != getattr(self.project, "_gen", 0):
            error(self, "Exchange clubs", _("The world changed during review. Reopen Exchange clubs and try again."))
            self.reject()
            return
        self.project.edit_membership(moves)
        self.accept()


class LegacySwapsDialog(QDialog):
    def __init__(self, parent, project, previous):
        super().__init__(parent)
        self.project, self.previous = project, previous
        self.setObjectName("adddialog")
        self.setWindowTitle(_("Existing legacy swaps"))
        self.resize(770, 430)
        layout = QVBoxLayout(self)
        title = QLabel(_("Existing legacy swaps"))
        title.setObjectName("bigtitle")
        layout.addWidget(title)
        heading = hint(_("Legacy swaps are active. Reverting them is one Undo/Redo step. Use Build & Install to update the installed world."))
        heading.setWordWrap(True)
        layout.addWidget(heading)
        swaps = QTreeWidget()
        swaps.setRootIsDecorated(False)
        swaps.setHeaderLabels([_("Club"), _("Original league"), _("Swaps with"), _("Original league")])
        game = B.game_info(project.base) if project.base else {}
        names, leagues = game.get("clubs", {}), game.get("league_of", {})
        edits = (project.recipe.get("edits") or {}).get("clubs") or {}

        def club(value):
            tid = int(value)
            return edits.get(str(tid), {}).get("name") or names.get(tid, (str(tid),))[0], leagues.get(tid, "—")

        for pair in legacy_pairs(project):
            try:
                a, b = pair
                values = [*club(a), *club(b)]
            except (TypeError, ValueError):
                values = [str(pair), "—", "—", "—"]
            item = QTreeWidgetItem(values)
            swaps.addTopLevelItem(item)
            if len(values) == 4 and values[2] != "—":
                for column, tid in ((0, int(a)), (2, int(b))):
                    edit = edits.get(str(tid), {})
                    try:
                        image = pixmap(edit.get("crest"), 24) or pixmap(gamecrest.crest(project.app.game, tid), 24)
                    except (OSError, ValueError):
                        image = None
                    if image:
                        item.setIcon(column, QIcon(image))
        for column in range(4):
            swaps.header().setSectionResizeMode(column, QHeaderView.Stretch)
        layout.addWidget(swaps, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        buttons.rejected.connect(self.reject)
        self.revert_button = buttons.addButton(_("Revert legacy swaps..."), QDialogButtonBox.ActionRole)
        self.revert_button.clicked.connect(self.revert)
        layout.addWidget(buttons)

    def revert(self):
        answer = QMessageBox.question(
            self, _("Revert all legacy swaps?"),
            _("This removes all legacy swaps from the recipe and keeps your other edits. "
              "Use Build & Install to restore the original placements for your next Master League. "
              "If swaps were your only edits, switch off the installed world to use the shipped placements."),
            QMessageBox.Yes | QMessageBox.Cancel, QMessageBox.Cancel)
        if answer != QMessageBox.Yes:
            return
        try:
            if self.project.revert_legacy_swaps(lambda draft: plan_exchange(self.project, draft, self.previous)):
                self.accept()
        except (B.BuildError, membership.Error, OSError, ValueError) as exc:
            error(self, "Revert legacy swaps", tr(str(exc)))


def open_exchange(page, key):
    project = page.project
    game = project.app.game
    previous = built_plan(game, project.recipe.get("world"))
    try:
        if legacy_pairs(project):
            LegacySwapsDialog(page, project, previous).exec()
            return
        catalog = plan_exchange(project, project.recipe, previous, catalog=True)["exchange_view"]
        if key not in catalog:
            raise B.BuildError(_("Select a league with a competition. Other Teams groups cannot exchange clubs."))
        ExchangeClubsDialog(page, project, key, catalog, previous).exec()
    except (B.BuildError, membership.Error, OSError, ValueError) as exc:
        error(page, "Exchange clubs", tr(str(exc)))
