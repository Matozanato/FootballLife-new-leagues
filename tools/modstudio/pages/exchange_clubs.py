"""Recipe-driven exchanges from the released Leagues workspace."""
import os

from PySide6.QtCore import QSignalBlocker, QSize, Qt
from PySide6.QtWidgets import (QAbstractItemView, QDialog, QDialogButtonBox, QGroupBox, QHeaderView, QHBoxLayout,
                               QLabel, QLineEdit, QMessageBox, QPlainTextEdit,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout)

import leaguebuilder as B
import membership

from .. import gamecrest
from ..i18n import _, tr
from ..pickers import ClubChoice, ClubCrests, LeagueChoice, LeaguePicker, search_text
from ..project import built_team_ids
from ..ui import error, hint
from .builder import built_league_index, built_plan, find_built_league, world_crest, world_dir


def legacy_pairs(project):
    return (project.recipe.get("edits") or {}).get("swaps") or []


def plan_exchange(project, recipe, previous=None, *, catalog=False):
    if not project.base:
        raise B.BuildError(_("Unpack the game's tables in Settings before exchanging clubs."))
    B.use_game(project.app.game.folder)
    return B.plan(recipe, project.base, previous, exchange_view=catalog)


class ExchangePanel(QGroupBox):
    def __init__(self, title, on_league, on_selection):
        super().__init__(title)
        layout = QVBoxLayout(self)
        self.selector = LeaguePicker(self)
        self.selector.setAccessibleName(title)
        self.selector.currentIndexChanged.connect(on_league)
        layout.addLayout(self.selector.navigation_layout())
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
        self.list.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.list.setAccessibleName(title + " " + _("clubs"))
        self.list.itemChanged.connect(on_selection)
        layout.addWidget(self.list, 1)
        self.count = QLabel("")
        layout.addWidget(self.count)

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
        self.setWindowTitle(_("Exchange clubs"))
        self.resize(860, 650)
        self.setMinimumSize(700, 520)
        self.artwork = {}
        self.crests = ClubCrests(self)
        self.world = world_dir(project.app.game, project.recipe.get("world"))
        self.built = built_league_index(previous)
        self.recipes = {p["name"]: p for p in project.recipe.get("leagues", [])}
        self.newlife = {str(n): tid for p in self.built.values()
                        for n, tid in (p.get("newlife_tid") or {}).items()}
        self.stock_names = B.game_info(project.base)["clubs"]
        self.global_problem = membership.world_problem(project.recipe)
        country_ids = dict(B.country_ids(project.base))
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
        message = hint(_("Select the same number of clubs in both leagues. Review the complete exchange before applying it."))
        message.setWordWrap(True)
        outer.addWidget(message)
        self.warning = hint("")
        self.warning.setWordWrap(True)
        outer.addWidget(self.warning)
        panels = QHBoxLayout()
        self.source = ExchangePanel(_("Source league"), self.source_changed, self.refresh_summary)
        self.destination = ExchangePanel(_("Destination league"), self.destination_changed, self.refresh_summary)
        for panel in (self.source, self.destination):
            panels.addWidget(panel, 1)
        outer.addLayout(panels, 1)
        self.summary = QLabel("")
        self.summary.setTextFormat(Qt.PlainText)
        self.summary.setWordWrap(True)
        self.summary.setMaximumHeight(64)
        outer.addWidget(self.summary)
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        buttons.rejected.connect(self.reject)
        self.clear_button = buttons.addButton(_("Clear selection"), QDialogButtonBox.ResetRole)
        self.clear_button.clicked.connect(self.clear)
        self.review_button = buttons.addButton(_("Review changes"), QDialogButtonBox.ActionRole)
        self.review_button.setObjectName("primary")
        self.review_button.clicked.connect(self.review)
        outer.addWidget(buttons)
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
            available = not (league["problem"] or self.global_problem or not other or other["problem"])
            clubs = [(self.club_choice(club), club["ref"]) for club in league["clubs"]]
            for choice, ref in sorted(clubs, key=lambda item: search_text(item[0].name)):
                item = QTreeWidgetItem([choice.name, ""])
                item.setData(0, Qt.UserRole, ref)
                item.setData(0, Qt.UserRole + 1, choice)
                if available and ref:
                    item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
                    item.setCheckState(0, Qt.Unchecked)
                else:
                    item.setFlags(item.flags() & ~Qt.ItemIsUserCheckable)
                    if not ref:
                        item.setToolTip(0, _("This place is assigned by an existing game-club replacement."))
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
        self.review_button.setEnabled(bool(first and second and a and len(a) == len(b)
                                           and not (first["problem"] or second["problem"] or self.global_problem)))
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
                    item.setText(1, self.direction(league, other)
                                 if other and item.checkState(0) == Qt.Checked else "")
        summary = _("Pending movements: %d") % (len(a) + len(b))
        if len(a) != len(b):
            summary += " · " + _("Select the same number in both leagues.")
        if a or b:
            sections = []
            for selected, target in ((a, keys[1]), (b, keys[0])):
                if selected:
                    names = ", ".join(item.text(0) for item in selected[:3])
                    if len(selected) > 3:
                        names += _(" and %d more") % (len(selected) - 3)
                    sections.append("%s → %s" % (names, self.labels[target]))
            summary += "\n" + "\n".join(sections)
        self.summary.setText(summary)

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
        review.setWindowTitle(_("Review club exchange"))
        review.resize(680, 470)
        layout = QVBoxLayout(review)
        layout.addWidget(hint(_("Review the clubs and their destinations.")))
        display = QPlainTextEdit()
        display.setReadOnly(True)
        display.setAccessibleName(_("Movements and league sizes"))
        a, b = self.selection()
        first, second = self.source.selector.currentData(), self.destination.selector.currentData()
        sections = []
        for source, target, items in ((first, second, a), (second, first, b)):
            initial = len(self.catalog[source]["clubs"])
            sections.append(_("%s · Clubs: %d → %d") % (self.labels[source], initial, initial))
            direction = self.direction(self.catalog[source], self.catalog[target])
            sections.extend("%s · %s → %s" % (item.text(0), direction, self.labels[target]) for item in items)
            sections.append("")
        display.setPlainText("\n".join(sections))
        layout.addWidget(display, 1)
        note = hint(_("The clubs keep their identities, squads, crests and kits. Use Build & Install, then start a new Master League to play the changed world."))
        note.setWordWrap(True)
        layout.addWidget(note)
        buttons = QDialogButtonBox()
        back = buttons.addButton(_("Back"), QDialogButtonBox.RejectRole)
        back.clicked.connect(review.reject)
        apply = buttons.addButton(_("Apply exchange"), QDialogButtonBox.AcceptRole)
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
        self.setWindowTitle(_("Existing legacy swaps"))
        self.resize(770, 430)
        layout = QVBoxLayout(self)
        heading = hint(_("This world has legacy swaps. Revert them all before using Exchange clubs."))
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
            swaps.addTopLevelItem(QTreeWidgetItem(values))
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
