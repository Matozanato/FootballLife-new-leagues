"""Player selection for signing and call-ups, and the transfer destination dialog."""

from PySide6.QtCore import (QAbstractTableModel, QEvent, QItemSelection, QItemSelectionModel, QModelIndex,
                            QSignalBlocker, Qt, QTimer, Signal)
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QHeaderView,
                               QLabel, QLineEdit, QPushButton, QSpinBox, QTableView, QVBoxLayout, QWidget)
from shiboken6 import isValid

import lbplayers as P
import playeredit as E

from .. import gamecrest
from ..i18n import _
from ..pickers import ClubPickerDialog, FilterChoice, FilterPicker, country_text, search_text
from ..country_picker import CountryChoice, CountryPicker
from ..ui import hint, row, run_job
from .builder import pixmap, world_crest, world_dir
from .playerpick_data import player_catalog, player_source
from .players_workspace import AdaptiveGrid, position_colour, rating_colour

PAGE_SIZE = 250


def candidates(project):
    """Keep the base player references and original memberships used by CSV transfer import."""
    sq = project.squads()
    teams = project.names()[0]
    out = []
    for r in sq.summary():
        r = dict(r)
        r["where"] = ", ".join(teams.get(t, "#%d" % t) for t in r["clubs"]) or _("no club")
        out.append(r)
    proto = sq.proto()
    pl = project.players()
    for L in project.recipe["leagues"]:
        names = list(L.get("club_names") or [])
        for k in range(L.get("clubs", 0)):
            key = P.new_key(L["name"], k)
            club = names[k] if k < len(names) and names[k] else "%s %02d" % (L["name"], k + 1)
            ed = (pl.get(key) or {}).get("edits") or {}
            gone = set((pl.get(key) or {}).get("remove") or [])
            for r in proto:
                if r["player"] in gone:
                    continue
                m = dict(r)
                m.update(ed.get(r["player"], {}))
                m["player"] = P.new_ref(L["name"], k, int(r["player"]))
                m["name"] = m.get("name") or _("(numbered name)")
                m["rating"] = P.rating(m)
                m["where"] = "%s  (%s)" % (club, L["name"])
                out.append(m)
    return out


class PlayerTable(QAbstractTableModel):
    sort_requested = Signal(int, object)
    HEADERS = ("Name", "Pos", "Age", "Rating", "Nationality", "Club", "Player ID")
    FIELDS = ("name", "position", "age", "rating", "nationality", "where", "player_id")
    NUMERIC = (2, 3, 6)

    def __init__(self, parent):
        super().__init__(parent)
        self.rows = []

    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.rows)

    def columnCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.HEADERS)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return _(self.HEADERS[section])

    def data(self, index, role=Qt.DisplayRole):
        if not index.isValid():
            return None
        player = self.rows[index.row()]
        column = index.column()
        if role in (Qt.DisplayRole, Qt.ToolTipRole):
            return getattr(player, self.FIELDS[column])
        if role == Qt.ForegroundRole:
            if column == 1:
                return QBrush(QColor(position_colour(player.position)))
            if column == 3 and player.rating is not None:
                return QBrush(QColor(rating_colour(player.rating)))
        if role == Qt.TextAlignmentRole and column in self.NUMERIC:
            return int(Qt.AlignRight | Qt.AlignVCenter)
        if role == Qt.UserRole:
            return player.ref

    def replace(self, rows):
        self.beginResetModel()
        self.rows = rows
        self.endResetModel()

    def append(self, rows):
        if not rows:
            return
        at = len(self.rows)
        self.beginInsertRows(QModelIndex(), at, at + len(rows) - 1)
        self.rows.extend(rows)
        self.endInsertRows()

    def sort(self, column, order=Qt.AscendingOrder):
        if column >= 0:
            self.sort_requested.emit(column, order)


class PickPlayers(QDialog):
    """Search players and keep checked references across filters, sorting and result pages."""

    def __init__(self, parent, project, title, country=None, skip=(), *, national=False):
        super().__init__(parent)
        self.setWindowTitle(_(title))
        self.country = country
        self.national = national
        self.skip = set(map(str, skip))
        self.rows, self.hits, self.by_ref = [], [], {}
        self.selected = {}
        self.sort_column, self.sort_order = 3, Qt.DescendingOrder
        self.loading, self.closed = True, False
        self.finished.connect(self.close_catalog)
        self.filter_timer = QTimer(self)
        self.filter_timer.setInterval(160)
        self.filter_timer.setSingleShot(True)
        self.filter_timer.timeout.connect(self.fill)

        layout = QVBoxLayout(self)
        layout.setSpacing(7)
        self.name = QLineEdit()
        self.name.setPlaceholderText(_("Find a player or ID..."))
        self.name.setAccessibleName(_("Find a player or ID..."))
        self.name.setClearButtonEnabled(True)
        self.name.installEventFilter(self)
        self.nat = CountryPicker("Nationality", project, empty="any country", allow_empty=True)
        self.club = FilterPicker("Club")
        self.position = QComboBox()
        self.position.setAccessibleName(_("Position"))
        self.position.addItem(_("All positions"), "")
        for name in E.POSITIONS:
            self.position.addItem(name, name)
        self.minimum_age, self.maximum_age = self.bounds("Age")
        self.minimum_rating, self.maximum_rating = self.bounds("Rating")
        self.filters = AdaptiveGrid((
            self.filter_field(None, self.name), self.filter_field("Nationality", self.nat),
            self.filter_field("Club", self.club), self.filter_field("Position", self.position),
            self.filter_field("Age", row(self.minimum_age, QLabel("–"), self.maximum_age)),
            self.filter_field("Rating", row(self.minimum_rating, QLabel("–"), self.maximum_rating)),
        ), 175, max_columns=3)
        layout.addWidget(self.filters)
        self.free_agents = QCheckBox(_("Only free agents"))
        self.free = QCheckBox(_("Only players with no national team"))
        self.free.setVisible(national)
        self.reset = QPushButton(_("Reset filters"))
        self.reset.clicked.connect(self.reset_filters)
        layout.addWidget(row(self.free_agents, "stretch", self.reset, stretch=False))
        layout.addWidget(self.free)
        for widget in (self.nat, self.club, self.position):
            widget.currentIndexChanged.connect(self.schedule_filter)
        for widget in (self.minimum_age, self.maximum_age, self.minimum_rating, self.maximum_rating):
            widget.valueChanged.connect(self.schedule_filter)
            widget.lineEdit().installEventFilter(self)
        for widget in (self.free_agents, self.free):
            widget.toggled.connect(self.schedule_filter)
        self.name.textChanged.connect(self.schedule_filter)

        self.tree = QTableView()
        self.model = PlayerTable(self.tree)
        self.tree.setModel(self.model)
        self.tree.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tree.setAlternatingRowColors(True)
        self.tree.verticalHeader().hide()
        header = self.tree.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for col, width in enumerate((0, 48, 48, 65, 112, 153, 84)):
            if col:
                self.tree.setColumnWidth(col, width)
        header.setSortIndicator(self.sort_column, self.sort_order)
        self.tree.setSortingEnabled(True)
        self.model.sort_requested.connect(self.set_sort)
        self.tree.selectionModel().selectionChanged.connect(self.selection_changed)
        self.tree.doubleClicked.connect(self.pick_double_click)
        layout.addWidget(self.tree, 1)

        self.note = hint(_("Loading players..."))
        self.review = QCheckBox(_("Review selected"))
        self.review.toggled.connect(self.fill)
        self.unpick = QPushButton(_("Deselect highlighted"))
        self.unpick.clicked.connect(self.deselect_highlighted)
        self.unpick.hide()
        self.more = QPushButton(_("Load more"))
        self.more.clicked.connect(self.load_more)
        self.more.hide()
        layout.addWidget(self.note)
        layout.addWidget(row(self.more, self.review, "stretch", self.unpick, stretch=False))
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.confirm = buttons.button(QDialogButtonBox.Ok)
        self.confirm.setAutoDefault(False)
        buttons.button(QDialogButtonBox.Cancel).setText(_("Cancel"))
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.update_count()

        room = self.screen().availableGeometry()
        self.resize(min(1010, int(room.width() * .94)), min(680, int(room.height() * .9)))
        self.name.setFocus()
        source = player_source(project)
        run_job(lambda _progress: player_catalog(source), self.catalog_ready, self.catalog_failed)

    @staticmethod
    def filter_field(title, widget):
        field = QWidget()
        layout = QVBoxLayout(field)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        label = QLabel(_(title) if title else _("Player search"))
        label.setBuddy(widget)
        layout.addWidget(label)
        layout.addWidget(widget)
        return field

    @staticmethod
    def bounds(label):
        low, high = QSpinBox(), QSpinBox()
        for widget, caption in ((low, _("Minimum %s") % _(label)), (high, _("Maximum %s") % _(label))):
            widget.setRange(0, 99)
            widget.setSpecialValueText(_("Any"))
            widget.setAccessibleName(caption)
            widget.setToolTip(caption)
            widget.setFixedWidth(86)
        return low, high

    def close_catalog(self, *_args):
        self.closed = True
        self.filter_timer.stop()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.KeyPress and event.key() in (Qt.Key_Return, Qt.Key_Enter):
            parent = watched.parent()
            if isinstance(parent, QSpinBox):
                parent.interpretText()
            self.fill()
            return True
        return super().eventFilter(watched, event)

    def catalog_ready(self, result):
        if not isValid(self) or self.closed:
            return
        rows, countries, clubs = result
        self.rows = [player for player in rows if player.ref not in self.skip]
        self.by_ref = {player.ref: player for player in self.rows}
        choices = [CountryChoice(fid, name, name, fid, country_text(name)) for fid, name in countries.items()]
        if self.country is not None and self.country not in countries:
            name = "%s (%s)" % (_("unknown country"), self.country)
            choices.append(CountryChoice(self.country, name, ""))
        self.nat.set_countries(choices, self.country)
        # mato 30.11.2026 (as 0.4.1): the national team's country first, any other one can be picked
        # (a player of two nationalities, or one Team.bin gives another country than his Nationality)
        self.nat.setEnabled(True)
        self.club.set_choices([FilterChoice(None, _("All clubs"))] + [
            FilterChoice(key, name, ("#" + key) if key.isdigit() else "")
            for key, name in sorted(clubs.items(), key=lambda item: search_text(item[1]))])
        self.loading = False
        self.fill()

    def catalog_failed(self, _trace):
        if isValid(self) and not self.closed:
            self.loading = False
            self.note.setText(_("Could not load players."))

    def schedule_filter(self, *_args):
        self.filter_timer.start()

    def reset_filters(self):
        widgets = (self.name, self.nat, self.club, self.position, self.minimum_age, self.maximum_age,
                   self.minimum_rating, self.maximum_rating, self.free_agents, self.free, self.review)
        blockers = [QSignalBlocker(widget) for widget in widgets]
        self.name.clear()
        self.nat.setCurrentIndex(max(0, self.nat.findData(self.country)))
        self.club.setCurrentIndex(0)
        self.position.setCurrentIndex(0)
        for widget in widgets[4:8]:
            widget.setValue(0)
        for checkbox in widgets[8:]:
            checkbox.setChecked(False)
        del blockers
        self.fill()

    def set_sort(self, column, order):
        self.sort_column, self.sort_order = column, order
        self.fill()

    def fill(self, *_args):
        self.filter_timer.stop()
        if self.loading:
            return
        review = self.review.isChecked()
        if review:
            self.hits = [self.by_ref[ref] for ref in self.selected]
        else:
            country = self.nat.currentData()
            club = self.club.currentData()
            position = self.position.currentData()
            text = search_text(self.name.text())
            pid = text.lstrip("#")
            id_search = pid.isdigit()
            min_age, max_age = self.minimum_age.value(), self.maximum_age.value()
            min_rating, max_rating = self.minimum_rating.value(), self.maximum_rating.value()
            free, uncalled = self.free_agents.isChecked(), self.national and self.free.isChecked()
            self.hits = [p for p in self.rows if
                         (country is None or p.country_id == country) and (club is None or club in p.clubs)
                         and (not position or p.position == position)
                         and (not free or not p.clubs) and (not uncalled or not p.national_team)
                         and (not text or text in p.search_name or id_search and pid in str(p.player_id))
                         and ((not min_age and not max_age) or
                              p.age is not None and (not min_age or p.age >= min_age) and (not max_age or p.age <= max_age))
                         and ((not min_rating and not max_rating) or p.rating is not None and
                              (not min_rating or p.rating >= min_rating) and (not max_rating or p.rating <= max_rating))]
        col, desc = self.sort_column, self.sort_order == Qt.DescendingOrder
        field = self.model.FIELDS[col]
        if col in self.model.NUMERIC:
            known = [p for p in self.hits if getattr(p, field) is not None]
            unknown = [p for p in self.hits if getattr(p, field) is None]
            self.hits = sorted(known, key=lambda p: getattr(p, field), reverse=desc) + unknown
        else:
            self.hits.sort(key=lambda p: p.search_name if col == 0 else search_text(getattr(p, field)), reverse=desc)
        self.filters.setEnabled(not review)
        self.free_agents.setEnabled(not review)
        self.free.setEnabled(not review)
        self.unpick.setVisible(review)
        self.unpick.setEnabled(False)
        with QSignalBlocker(self.tree.selectionModel()):
            self.model.replace(self.hits[:PAGE_SIZE])
            self.restore_selection(0)
        self.tree.scrollToTop()
        self.update_count()

    def load_more(self):
        at = self.model.rowCount()
        with QSignalBlocker(self.tree.selectionModel()):
            self.model.append(self.hits[at:at + PAGE_SIZE])
            self.restore_selection(at)
        self.update_count()

    def restore_selection(self, start):
        if self.review.isChecked():
            return
        selection = QItemSelection()
        for i in range(start, self.model.rowCount()):
            if self.model.rows[i].ref in self.selected:
                index = self.model.index(i, 0)
                selection.select(index, index)
        self.tree.selectionModel().select(selection, QItemSelectionModel.Select | QItemSelectionModel.Rows)

    def selection_changed(self, selected, deselected):
        if self.review.isChecked():
            self.unpick.setEnabled(self.tree.selectionModel().hasSelection())
            return
        for index in deselected.indexes():
            if index.column() == 0:
                self.selected.pop(self.model.rows[index.row()].ref, None)
        for index in selected.indexes():
            if index.column() == 0:
                self.selected[self.model.rows[index.row()].ref] = None
        self.update_count()

    def deselect_highlighted(self):
        for index in self.tree.selectionModel().selectedRows():
            self.selected.pop(self.model.rows[index.row()].ref, None)
        self.fill()

    def update_count(self):
        count = len(self.selected)
        self.confirm.setText((_("Call up players (%d)") if self.national else _("Sign players (%d)")) % count)
        self.confirm.setEnabled(bool(count))
        self.review.setEnabled(bool(count) or self.review.isChecked())
        if not self.loading:
            shown, total = self.model.rowCount(), len(self.hits)
            self.more.setVisible(shown < total)
            self.note.setText(_("Showing %d of %d") % (shown, total) + "  ·  " + _("Selected: %d") % count)
            self.note.setToolTip(_("Pick several with Ctrl or Shift."))

    def picked(self):
        return list(self.selected)

    def pick_double_click(self, _index):
        if not self.review.isChecked():
            self.accept()

    def accept(self):
        if self.selected:
            super().accept()


class PickClub(ClubPickerDialog):
    """Transfer a player with the global Club Picker as the destination selector."""

    def __init__(self, parent, player, current, entries, *, validate=None):
        self.current = current
        self.validate_destination = validate
        self.validation = None
        entries = [entry for entry in entries if entry.key != current.key]
        super().__init__(parent, entries, title="Transfer to...",
                         columns=("Club", "Country", "League", "Team ID", "Source"),
                         require_selection=True, confirmation="Transfer player")
        self.source_picture, self.source_text, source = self.club_card("Current club")
        self.target_picture, self.target_text, target = self.club_card("Destination")
        if isinstance(player, list):
            from .squad_operations import roster_table
            self.player_name = QLabel(_("%d selected players") % len(player))
            hidden = sum(entry.hidden for entry, _status in player)
            self.player_details = hint(_("%d selected players are hidden by squad filters.") % hidden if hidden else "")
            self.player_details.setVisible(bool(hidden))
            table = roster_table(player, "Current club")
            table.setMaximumHeight(142)
            self.layout().insertWidget(0, table)
            self.confirm.setText(_("Transfer %d players") % len(player))
            self.resize(self.width(), min(675, int(self.screen().availableGeometry().height() * .90)))
        else:
            self.player_name = QLabel(player["name"])
            rating = player.get("rating")
            self.player_details = hint("  \u00b7  ".join(text for text in (
                player.get("position"), "%s %s" % (_("Age"), player["age"]) if player.get("age") else "",
                _("Rating %d") % rating if rating is not None else "",
                _("Player ID: %s") % player["id"] if player.get("id") else "",
            ) if text))
        self.player_name.setObjectName("title")
        self.player_name.setTextFormat(Qt.PlainText)
        self.player_name.setWordWrap(True)
        self.player_details.setTextFormat(Qt.PlainText)
        self.layout().insertWidget(0, self.player_name)
        self.layout().insertWidget(1, self.player_details)
        self.layout().insertWidget(3 if isinstance(player, list) else 2, row(source, target, stretch=False))
        if validate is not None:
            self.validation = hint("")
            self.validation.setProperty("state", "err")
            self.validation.setTextFormat(Qt.PlainText)
            self.layout().insertWidget(self.layout().count() - 1, self.validation)
        self.set_club_card(self.source_picture, self.source_text, current)
        self.set_club_card(self.target_picture, self.target_text, None)
        self.crest_timer = QTimer(self)
        self.crest_timer.setInterval(150)
        self.crest_timer.setSingleShot(True)
        self.crest_timer.timeout.connect(self.load_destination_crest)
        self.panel.view.selectionModel().selectionChanged.connect(self.destination_changed)
        self.panel.filtered.connect(self.destination_changed)
        self.update_confirmation()

    def destination_problem(self, choice):
        return self.validate_destination(choice.key) if choice is not None and self.validate_destination else ""

    def update_confirmation(self, *_args):
        choice = self.panel.current_choice()
        problem = self.destination_problem(choice)
        self.confirm.setEnabled(choice is not None and not problem)
        if self.validation is not None:
            self.validation.setText(problem)
            self.validation.setVisible(bool(problem))

    def choose(self, choice):
        if not self.destination_problem(choice):
            super().choose(choice)

    @staticmethod
    def club_card(title):
        crest = QLabel()
        crest.setObjectName("picview")
        crest.setFixedSize(42, 42)
        crest.setAlignment(Qt.AlignCenter)
        label = hint("")
        label.setTextFormat(Qt.PlainText)
        details = QWidget()
        layout = QVBoxLayout(details)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        layout.addWidget(QLabel(_(title)))
        layout.addWidget(label)
        return crest, label, row(crest, details, stretch=False)

    def destination_changed(self, *_args):
        self.crest_timer.stop()
        choice = self.panel.current_choice()
        self.set_club_card(self.target_picture, self.target_text, choice, lazy=True)

    def set_club_card(self, picture, label, choice, lazy=False):
        picture.clear()
        picture.setVisible(choice is not None)
        label.setText("  ·  ".join(text for text in (choice.name, choice.league) if text)
                      if choice else _("Choose a destination club"))
        if choice is None:
            return
        path, kit = self.parentWidget().club_artwork(choice.key)
        photo = pixmap(path, 38, kit)
        if photo:
            picture.setPixmap(photo)
        elif choice.team_id:
            if lazy:
                self.crest_timer.start()
            else:
                self.load_crest(picture, choice)

    def load_destination_crest(self):
        choice = self.panel.current_choice()
        if choice is not None:
            self.load_crest(self.target_picture, choice)

    def load_crest(self, picture, choice):
        parent = self.parentWidget()
        game, world = parent.app.game, parent.project.recipe.get("world")
        if not getattr(game, "folder", ""):
            return

        def ready(path):
            if isValid(self) and path and (picture is self.source_picture or choice == self.panel.current_choice()):
                photo = pixmap(path, 38)
                if photo:
                    picture.setPixmap(photo)

        run_job(lambda _progress: world_crest(world_dir(game, world), choice.team_id)
                or (gamecrest.crest(game, choice.team_id) if choice.original else None), ready, lambda _trace: None)
