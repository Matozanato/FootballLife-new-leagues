"""Searchable selectors for caller-supplied leagues and clubs."""
from dataclasses import dataclass
from itertools import groupby
import unicodedata

from PySide6.QtCore import QAbstractTableModel, QEvent, QPoint, QSignalBlocker, QSize, QTimer, QStringListModel, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QIcon, QPixmap
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QComboBox, QDialog, QDialogButtonBox, QFrame,
                               QHeaderView, QHBoxLayout, QLabel, QLineEdit, QListView, QTableView, QToolButton,
                               QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)
from shiboken6 import isValid

import leaguebuilder as B
from . import gamecrest, theme
from .i18n import _
from .league_order import CONTINENTS, LeagueOrder, added_division, continent_code, division_label
from .ui import run_job


def search_text(text):
    return "".join(c for c in unicodedata.normalize("NFKD", str(text).casefold())
                   if not unicodedata.combining(c)).strip()


def country_text(country):
    return search_text(" ".join([country] + [alias for alias, name in B.COUNTRY_ALIASES.items()
                                            if name.casefold() == country.casefold()]))


def recipe_league_choices(project, key, order=None):
    order = order if order is not None else LeagueOrder(project)
    choices = []
    for league in project.recipe["leagues"]:
        name = league["name"]
        raw_country = league.get("country") or ""
        country = order.country(raw_country)
        continent = continent_code(project.confeds.get(raw_country, 0))
        division = added_division(project, league)
        choices.append(LeagueChoice(key(name), name, country,
                                    special=bool(league.get("others")),
                                    former_keys=tuple(key(old) for old in league.get("built_as") or []),
                                    continent=continent, division=division,
                                    display_order=order.key("o" + name, continent, country, division, name)))
    return choices


@dataclass(frozen=True)
class LeagueChoice:
    key: object
    name: str
    country: str = ""
    original: bool = False
    special: bool = False
    former_keys: tuple = ()
    competition_id: int | None = None
    logo: str | None = None
    continent: int | None = None
    division: int | None = None
    display_order: tuple = ()


@dataclass(frozen=True)
class ClubChoice:
    key: object
    name: str
    short_name: str = ""
    team_id: object = None
    original: bool = False
    country: str = ""
    league: str = ""
    league_key: object = None


@dataclass(frozen=True, slots=True)
class FilterChoice:
    key: object
    name: str
    aliases: str = ""


def source_text(choice):
    return _("Original") if choice.original else _("New")


class Results(QWidget):
    chosen = Signal(object)

    def __init__(self, placeholder):
        super().__init__()
        self.search = QLineEdit()
        self.search.setPlaceholderText(_(placeholder))
        self.search.setAccessibleName(_(placeholder))
        self.search.setClearButtonEnabled(True)
        self.search.installEventFilter(self)
        self.search.returnPressed.connect(self.choose_current)
        self.empty = QLabel(_("No matches"))
        self.empty.setAlignment(Qt.AlignCenter)
        self.empty.setObjectName("hint")
        self.layout_ = QVBoxLayout(self)
        self.layout_.setContentsMargins(0, 0, 0, 0)
        self.layout_.addWidget(self.search)

    def choose_current(self):
        choice = self.current_choice()
        if choice is not None:
            self.chosen.emit(choice)

    def eventFilter(self, watched, event):
        if isinstance(watched, QLineEdit) and event.type() == QEvent.KeyPress:
            if event.key() in (Qt.Key_Up, Qt.Key_Down):
                self.view.setFocus()
                QApplication.sendEvent(self.view, event)
                event.accept()
                return True
        return super().eventFilter(watched, event)

    def show_matches(self, count):
        self.empty.setVisible(not count)


class LeagueResults(Results):
    changed = Signal()
    KEY = Qt.UserRole

    def __init__(self):
        super().__init__("Find a league or country...")
        self.source = QComboBox()
        self.source.setAccessibleName(_("League source"))
        for name, value in (("All", None), ("New", False), ("Original", True)):
            self.source.addItem(_(name), value)
        self.layout_.addWidget(self.source)
        self.view = QTreeWidget()
        self.view.installEventFilter(self)
        self.view.setHeaderHidden(True)
        self.view.setUniformRowHeights(True)
        self.view.setRootIsDecorated(False)
        self.view.setItemsExpandable(False)
        self.view.setIconSize(QSize(25, 16))
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view.header().setStretchLastSection(False)
        self.view.setColumnCount(2)
        self.view.header().setSectionResizeMode(0, QHeaderView.Stretch)
        self.view.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.layout_.addWidget(self.view)
        self.layout_.addWidget(self.empty)
        self.entries = []
        self.filtered = []
        self.visible_keys = []
        self.rows = {}
        self.groups = []
        self.flags = {}
        self.logo_for = None
        self.selected_key = None
        self.search.textChanged.connect(self.filter)
        self.source.currentIndexChanged.connect(self.filter)
        self.view.itemActivated.connect(lambda item, col: self.choose_item(item))
        self.view.itemClicked.connect(lambda item, col: self.choose_item(item))

    def set_entries(self, entries, selected):
        self.selected_key = selected
        def group_key(choice):
            special = choice.special and (choice.continent is None or not choice.country)
            return choice.continent, special, "" if special else choice.country

        def searchable(choice):
            return choice, search_text(choice.name), country_text(choice.country)

        if entries and all(choice.display_order for choice in entries):
            # Preserve contiguous country runs when a saved drag order interleaves them.
            self.entries = [(key, [searchable(choice) for choice in group])
                            for key, group in groupby(entries, key=group_key)]
        else:
            grouped = {}
            for choice in entries:
                grouped.setdefault(group_key(choice), []).append(searchable(choice))
            self.entries = list(grouped.items())
        both = len({choice.original for choice in entries}) > 1
        self.source.setVisible(both)
        if not both:
            with QSignalBlocker(self.source):
                self.source.setCurrentIndex(0)
        self.filter()

    def filter(self):
        query = search_text(self.search.text())
        source = self.source.currentData()
        self.filtered = []
        for key, group in self.entries:
            _continent, special, country = key
            heading = search_text(_("Others") if special else country or _("Unknown country"))
            matching = [entry for entry, name, aliases in group
                        if (source is None or entry.original == source)
                        and (query in name or query in aliases or query in heading)]
            if matching:
                if self.filtered and self.filtered[-1][0] == key:
                    self.filtered[-1][1].extend(matching)
                else:
                    self.filtered.append((key, matching))
        self.visible_keys = [entry.key for _key, matching in self.filtered for entry in matching]
        if self.isVisible():
            choice = self.current_choice()
            self.render(choice.key if choice is not None else self.selected_key)
        self.changed.emit()

    def render(self, selected):
        self.view.clear()
        self.rows.clear()
        self.groups.clear()
        continents = {}
        continent_names = dict(CONTINENTS)
        for (continent, special, country), matching in self.filtered:
            heading = self.heading(_("Others") if special else country or _("Unknown country"))
            if continent is None:
                self.view.addTopLevelItem(heading)
            else:
                if continent not in continents:
                    parent = self.heading(_(continent_names[continent]).upper())
                    self.view.addTopLevelItem(parent)
                    parent.setFirstColumnSpanned(True)
                    parent.setExpanded(True)
                    continents[continent] = parent
                continents[continent].addChild(heading)
            heading.setFirstColumnSpanned(True)
            if country:
                self.groups.append((country, heading))
                heading.setIcon(0, self.flags.get(country, QIcon()))
            for entry in matching:
                item = QTreeWidgetItem([entry.name, division_label(entry.division, source_text(entry))])
                item.setData(0, self.KEY, entry)
                item.setToolTip(0, entry.name)
                if self.logo_for is not None:
                    item.setIcon(0, self.logo_for(entry))
                item.setForeground(1, QBrush(QColor(theme.ACCENT if not entry.original else theme.SUBTLE)))
                heading.addChild(item)
                self.rows[entry.key] = item
            heading.setExpanded(True)
        self.show_matches(len(self.rows))
        self.select(selected)

    @staticmethod
    def heading(label):
        heading = QTreeWidgetItem([label])
        heading.setFlags(Qt.ItemIsEnabled)
        heading.setForeground(0, QBrush(QColor(theme.SUBTLE)))
        font = heading.font(0)
        font.setBold(True)
        heading.setFont(0, font)
        return heading

    def select(self, key):
        item = self.rows.get(key) or next(iter(self.rows.values()), None)
        if item is not None:
            self.view.setCurrentItem(item)
            self.view.scrollToItem(item)

    def current_choice(self):
        item = self.view.currentItem()
        return item.data(0, self.KEY) if item is not None else None

    def choose_item(self, item):
        choice = item.data(0, self.KEY)
        if choice is not None:
            self.chosen.emit(choice)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.KeyPress and watched in (self.search, self.view):
            if event.key() in (Qt.Key_Up, Qt.Key_Down) and self.visible_keys:
                choice = self.current_choice()
                key = choice.key if choice is not None else self.selected_key
                if key in self.rows:
                    at = self.visible_keys.index(key) + (-1 if event.key() == Qt.Key_Up else 1)
                else:
                    at = 0
                self.view.setFocus()
                self.select(self.visible_keys[min(len(self.visible_keys) - 1, max(0, at))])
                return True
        return super().eventFilter(watched, event)

    def set_logos(self, logo_for):
        self.logo_for = logo_for
        for item in self.rows.values():
            item.setIcon(0, logo_for(item.data(0, self.KEY)))

    def set_flags(self, flags):
        self.flags = flags
        for country, item in self.groups:
            item.setIcon(0, flags.get(country, QIcon()))


class ClubCrests:
    """Resolve only requested club artwork, off the GUI thread for world and game files."""
    def __init__(self, parent):
        self.parent = parent
        self.context = None
        self.icons = {}
        self.pending = {}
        self.inflight = {}
        self.running = False
        self.timer = QTimer(parent, singleShot=True, interval=0)
        self.timer.timeout.connect(self.load)

    def icon(self, choice, ready):
        context = self.parent.club_crest_context()
        if self.context != context:
            self.context = context
            self.icons.clear()
            self.pending.clear()
            self.inflight = {}
        if choice.key in self.icons:
            return self.icons[choice.key]
        request = self.inflight.get(choice.key)
        if request is None:
            request = self.pending.setdefault(choice.key, (choice, set()))
        request[1].add(ready)
        if not self.running and not self.timer.isActive():
            self.timer.start()
        return QIcon()

    def load(self):
        if not self.pending:
            return
        context = self.context
        batch, self.pending = self.pending, {}
        self.inflight = batch
        resolve = self.parent.club_crest_loader([choice for choice, _ in batch.values()])
        self.running = True

        def ready(artwork):
            if not isValid(self.parent):
                return
            self.running = False
            self.inflight = {}
            if self.context == context == self.parent.club_crest_context():
                from .pages.builder import pixmap
                callbacks = set()
                for key, (_, listeners) in batch.items():
                    path, kit = artwork.get(key, (None, None))
                    photo = pixmap(path, 24, kit)
                    self.icons[key] = QIcon(photo) if photo else QIcon()
                    callbacks.update(listeners)
                for callback in callbacks:
                    callback()
            if self.pending:
                self.timer.start()

        run_job(resolve, ready, lambda _trace: ready({}))


class ClubTable(QAbstractTableModel):
    FIELDS = ("Club", "Short name", "Team ID", "Source", "Country", "League")

    def __init__(self, global_mode, parent, columns=None):
        super().__init__(parent)
        self.rows = []
        self.headers = columns or self.FIELDS[:6 if global_mode else 4]
        self.columns = [self.FIELDS.index(name) for name in self.headers]

    def rowCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.rows)

    def columnCount(self, parent=None):
        return 0 if parent is not None and parent.isValid() else len(self.headers)

    def headerData(self, section, orientation, role=Qt.DisplayRole):
        if orientation == Qt.Horizontal and role == Qt.DisplayRole:
            return _(self.headers[section])

    crests = None

    def artwork_ready(self):
        if isValid(self) and self.rows:
            self.dataChanged.emit(self.index(0, 0), self.index(len(self.rows) - 1, 0), [Qt.DecorationRole])

    def data(self, index, role=Qt.DisplayRole):
        if index.isValid() and role == Qt.DecorationRole and self.columns[index.column()] == 0 and self.crests:
            return self.crests.icon(self.rows[index.row()], self.artwork_ready)
        if not index.isValid() or role not in (Qt.DisplayRole, Qt.ToolTipRole):
            return None
        choice = self.rows[index.row()]
        values = (choice.name, choice.short_name, str(choice.team_id or ""), source_text(choice),
                  choice.country, choice.league)
        return values[self.columns[index.column()]]

    def replace(self, rows):
        self.beginResetModel()
        self.rows = rows
        self.endResetModel()


class ClubResults(Results):
    filtered = Signal()

    def __init__(self, global_mode=False, pick_on_click=False, *, columns=None, require_selection=False):
        super().__init__("Find a club...")
        self.require_selection = require_selection
        self.global_mode = global_mode
        self.country = self.league = None
        if global_mode:
            filters = QHBoxLayout()
            for attribute, label in (("country", "Country"), ("league", "League")):
                field = QLineEdit()
                field.setPlaceholderText(_(label))
                field.setAccessibleName(_(label))
                field.setClearButtonEnabled(True)
                field.textChanged.connect(self.filter)
                field.returnPressed.connect(self.choose_current)
                field.installEventFilter(self)
                filters.addWidget(field)
                setattr(self, attribute, field)
            self.layout_.addLayout(filters)
        self.view = QTableView()
        self.model = ClubTable(global_mode, self.view, columns)
        self.view.setModel(self.model)
        self.view.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.view.setSelectionMode(QAbstractItemView.SingleSelection)
        self.view.setAlternatingRowColors(True)
        self.view.verticalHeader().hide()
        header = self.view.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        widths = {"Short name": 65, "Team ID": 70, "Source": 75, "Country": 108, "League": 145}
        for column, field in enumerate(self.model.headers[1:], 1):
            header.setSectionResizeMode(column, QHeaderView.Interactive if global_mode else QHeaderView.Fixed)
            caption = self.model.headerData(column, Qt.Horizontal)
            self.view.setColumnWidth(column, max(widths[field], header.fontMetrics().horizontalAdvance(caption) + 18))
        self.layout_.addWidget(self.view)
        self.layout_.addWidget(self.empty)
        self.view.activated.connect(lambda index: self.choose_current())
        if pick_on_click:
            self.view.clicked.connect(lambda index: self.choose_current())
        self.entries = []
        self.selected_key = None
        self.search.textChanged.connect(self.filter)

    def set_entries(self, entries, selected=None):
        self.selected_key = selected
        self.entries = [
            (choice, search_text(choice.name), search_text(choice.short_name), str(choice.team_id or ""),
             country_text(choice.country), search_text(choice.league))
            for choice in entries
        ]
        self.filter()

    def filter(self):
        keep = self.current_choice()
        query = search_text(self.search.text())
        team_id = query.lstrip("#")
        country = search_text(self.country.text()) if self.country is not None else ""
        league = search_text(self.league.text()) if self.league is not None else ""
        rows = [choice for choice, name, short, tid, aliases, league_name in self.entries
                if (query in name or query in short or bool(team_id and team_id in tid)
                    or self.global_mode and (query in aliases or query in league_name))
                and country in aliases and league in league_name]
        self.model.replace(rows)
        self.show_matches(len(rows))
        self.select(keep, self.selected_key)
        self.filtered.emit()

    def select(self, choice=None, key=None):
        if self.model.rows:
            at = next((i for i, row in enumerate(self.model.rows) if row == choice), None)
            if at is None and (key is not None or not self.require_selection):
                at = next((i for i, row in enumerate(self.model.rows) if row.key == key),
                          None if self.require_selection else 0)
            if at is None:
                return
            index = self.model.index(at, 0)
            self.view.setCurrentIndex(index)
            self.view.scrollTo(index)

    def current_choice(self):
        index = self.view.currentIndex()
        if self.require_selection and not self.view.selectionModel().isSelected(index):
            return None
        return self.model.rows[index.row()] if index.isValid() else None


class PopupPicker(QComboBox):
    """Keep the compact selector and its IDs while supplying a bounded searchable popup."""

    def __init__(self, panel, name, width, height, parent=None):
        super().__init__(parent)
        self.setAccessibleName(_(name))
        self.panel = panel
        self.popup = QFrame(self, Qt.Popup)
        self.popup.setFrameShape(QFrame.StyledPanel)
        layout = QVBoxLayout(self.popup)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.addWidget(panel)
        self.popup_size = QSize(width, height)
        self.panel.chosen.connect(self.pick)

    def set_choices(self, entries, selected=None):
        keep = self.currentData() if selected is None else selected
        with QSignalBlocker(self):
            self.hidePopup()
            self.clear()
            for entry in entries:
                self.addItem(entry.name, entry.key)
            index = self.findData(keep)
            self.setCurrentIndex(max(0, index) if self.count() else -1)
        self.panel.set_entries(entries, self.currentData())
        self.setEnabled(bool(entries))

    def findData(self, key, role=Qt.UserRole, flags=Qt.MatchExactly | Qt.MatchCaseSensitive):
        if role == Qt.UserRole:
            # QVariant comparison does not match Python tuples used by Players' league selector.
            return next((i for i in range(self.count()) if self.itemData(i) == key), -1)
        return super().findData(key, role, flags)

    def pick(self, entry):
        index = self.findData(entry.key)
        if index < 0:
            return
        self.hidePopup()
        self.setCurrentIndex(index)
        self.setFocus()

    def showPopup(self):
        if not self.count():
            return
        if self.popup.isVisible():
            self.hidePopup()
            return
        room = self.screen().availableGeometry()
        below = self.mapToGlobal(QPoint(0, self.height()))
        above = below.y() - self.height() - room.top()
        height = min(self.popup_size.height(), max(room.bottom() - below.y() + 1, above))
        width = min(room.width(), max(self.width(), self.popup_size.width()))
        x = max(room.left(), min(below.x(), room.right() - width + 1))
        y = below.y() if below.y() + height <= room.bottom() + 1 else above + room.top() - height
        self.popup.setGeometry(x, y, width, height)
        self.popup.show()
        self.panel.search.setFocus()
        self.panel.search.selectAll()

    def hidePopup(self):
        self.popup.hide()
        super().hidePopup()

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Up, Qt.Key_Down, Qt.Key_Space, Qt.Key_Return, Qt.Key_Enter,
                            Qt.Key_F4, Qt.Key_Home, Qt.Key_End, Qt.Key_PageUp, Qt.Key_PageDown):
            self.showPopup()
            event.accept()
        elif event.text().isprintable() and event.text().strip() and not event.modifiers() & (
                Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier):
            self.showPopup()
            self.panel.search.setText(event.text())
            self.panel.search.end(False)
            event.accept()
        else:
            super().keyPressEvent(event)

    def wheelEvent(self, event):
        event.ignore()


class FilterResults(Results):
    """Text-only searchable options for filters whose identifiers need to stay intact."""

    def __init__(self, name):
        super().__init__(name)
        self.model = QStringListModel(self)
        self.view = QListView()
        self.view.setModel(self.model)
        self.view.setUniformItemSizes(True)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.view.clicked.connect(lambda _index: self.choose_current())
        self.view.activated.connect(lambda _index: self.choose_current())
        self.layout_.addWidget(self.view)
        self.layout_.addWidget(self.empty)
        self.search.textChanged.connect(lambda: self.filter())
        self.entries, self.matches = [], []
        self.selected = None

    def set_entries(self, entries, selected):
        self.selected = selected
        self.entries = [(choice, search_text(choice.name + " " + choice.aliases)) for choice in entries]
        self.filter()

    def filter(self):
        query = search_text(self.search.text())
        self.matches = [choice for choice, words in self.entries if query in words]
        self.model.setStringList([choice.name for choice in self.matches])
        self.show_matches(len(self.matches))
        if self.matches:
            row = next((i for i, choice in enumerate(self.matches) if choice.key == self.selected), 0)
            self.view.setCurrentIndex(self.model.index(row, 0))

    def current_choice(self):
        index = self.view.currentIndex()
        return self.matches[index.row()] if index.isValid() else None


class FilterPicker(PopupPicker):
    def __init__(self, name):
        super().__init__(FilterResults(name), name, 305, 300)
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(12)

    def showPopup(self):
        self.panel.selected = self.currentData()
        self.panel.search.clear()
        self.panel.filter()
        super().showPopup()


class LeaguePicker(PopupPicker):
    def __init__(self, parent=None):
        super().__init__(LeagueResults(), "League", 375, 340, parent)
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(14)
        self.flag_request = None
        self.flag_source = None
        self.logo_source = None
        self.choices_by_key = {}
        self.original_logos = {}
        self.pending_original_logos = set()
        self.currentIndexChanged.connect(self.refresh_logos)
        self.previous = self.arrow(Qt.LeftArrow, "Previous league", -1)
        self.following = self.arrow(Qt.RightArrow, "Next league", 1)
        self.currentIndexChanged.connect(self.update_arrows)
        self.panel.changed.connect(self.update_arrows)
        self.update_arrows()

    def set_choices(self, entries, selected=None):
        if entries and all(entry.display_order for entry in entries):
            entries = sorted(entries, key=lambda entry: entry.display_order)
        keep = self.currentData() if selected is None else selected
        if keep is not None and not any(entry.key == keep for entry in entries):
            keep = next((entry.key for entry in entries if keep in entry.former_keys), keep)
        self.choices_by_key = {entry.key: entry for entry in entries}
        super().set_choices(entries, keep)

    def arrow(self, direction, label, delta):
        button = QToolButton(self)
        button.setArrowType(direction)
        button.setToolTip(_(label))
        button.setAccessibleName(_(label))
        button.clicked.connect(lambda checked=False: self.move_selection(delta))
        return button

    def navigation_layout(self):
        layout = QHBoxLayout()
        layout.setSpacing(4)
        layout.addWidget(self.previous)
        layout.addWidget(self, 1)
        layout.addWidget(self.following)
        return layout

    def neighbours(self):
        keys = self.panel.visible_keys
        current = self.currentData()
        if current not in keys:
            return None, None
        at = keys.index(current)
        return keys[at - 1] if at else None, keys[at + 1] if at + 1 < len(keys) else None

    def update_arrows(self, *_args):
        before, after = self.neighbours()
        self.previous.setEnabled(before is not None)
        self.following.setEnabled(after is not None)
        self.panel.selected_key = self.currentData()

    def move_selection(self, step):
        key = self.neighbours()[0 if step < 0 else 1]
        if key is not None:
            self.setCurrentIndex(self.findData(key))

    def keyPressEvent(self, event):
        if event.key() in (Qt.Key_Up, Qt.Key_Down) and not event.modifiers():
            self.move_selection(-1 if event.key() == Qt.Key_Up else 1)
            event.accept()
        else:
            super().keyPressEvent(event)

    def set_flag_source(self, game, project, entries):
        self.logo_source = game, project
        countries = {entry.country: 0 for entry in entries
                     if entry.country and (entry.continent is not None or not entry.special)}
        added = {entry.name: entry.country for entry in entries if not entry.original and not entry.special}
        custom = {added[l["name"]]: l["flag"] for l in project.recipe["leagues"]
                  if l.get("flag") and added.get(l["name"])}
        source = (game, project.base, countries, project.recipe.get("world", ""), custom)
        if source != self.flag_source:
            self.flag_request = None
            self.panel.set_flags({})
            self.flag_source = source
        self.refresh_logos()

    def refresh_logos(self, *_args):
        if not isValid(self) or self.logo_source is None:
            return
        from .pages.builder import built_league_index, built_plan, league_logo_preview, pixmap, world_dir, world_logo

        game, project = self.logo_source
        world = project.recipe.get("world")
        opened = self.popup.isVisible()
        selected = self.choices_by_key.get(self.currentData())
        directory = world_dir(game, world) if hasattr(game, "ok") else ""
        selected_league = project.league(selected.name) if selected and not selected.original else None
        local_preview = pixmap(selected_league.get("logo"), 20) if selected_league else None
        plan = None
        if directory and (opened or selected_league and not local_preview):
            plan = built_plan(game, world, then=self.refresh_logos)
        index = built_league_index(plan)
        leagues = {league["name"]: league for league in project.recipe["leagues"]} if opened else {}

        def logo_for(entry):
            if entry.special:
                return QIcon()
            if entry.original:
                cid = entry.competition_id
                if cid is None:
                    return QIcon()
                preview = pixmap(entry.logo, 20) or pixmap(world_logo(directory, cid), 20)
                if not preview:
                    key = getattr(game, "folder", ""), cid
                    return self.original_logos.get(key, QIcon())
            else:
                league = leagues.get(entry.name) if opened else selected_league
                preview = league_logo_preview(league, 20, directory, index) if league else None
            return QIcon(preview) if preview else QIcon()

        if opened:
            self.panel.set_logos(logo_for)
        if selected is not None:
            icon = logo_for(selected)
            self.setItemIcon(self.currentIndex(), icon)
            if icon.isNull() and selected.original and selected.competition_id is not None:
                self.load_original_logo(game, selected.competition_id)

    def load_original_logo(self, game, cid):
        import flpaths
        import lbassets

        folder = getattr(game, "folder", "")
        key = folder, cid
        if not folder or folder != flpaths.GAME_DIR or key in self.original_logos or key in self.pending_original_logos:
            return
        self.pending_original_logos.add(key)

        def read(_progress):
            if flpaths.GAME_DIR != folder:
                return None
            variants = lbassets.game_emblem_files(cid)
            return variants.get("_l") or variants.get("_ll") or next(iter(variants.values()), None)

        def ready(data):
            if not isValid(self):
                return
            self.pending_original_logos.discard(key)
            preview = QPixmap()
            if data and preview.loadFromData(data):
                preview = preview.scaled(20, 20, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            self.original_logos[key] = QIcon(preview)
            self.refresh_logos()

        run_job(read, ready, lambda _trace: ready(None))

    def showPopup(self):
        super().showPopup()
        if not self.popup.isVisible():
            return
        self.panel.logo_for = None
        self.panel.render(self.currentData())
        self.refresh_logos()
        if self.flag_source is None or self.flag_request is self.flag_source:
            return
        game, base, countries, world, custom = self.flag_source
        source = self.flag_request = self.flag_source
        if not countries or not (custom or base and getattr(game, "folder", "")):
            return

        def ready(images):
            if isValid(self) and self.flag_source is source:
                flags = {}
                for country, image in images.items():
                    pixmap = QPixmap()
                    if pixmap.loadFromData(image):
                        flags[country] = QIcon(pixmap)
                self.panel.set_flags(flags)

        run_job(lambda _progress: gamecrest.country_flags(game, base, countries, world, custom), ready)


class ClubPicker(PopupPicker):
    def __init__(self, parent=None):
        super().__init__(ClubResults(pick_on_click=True), "Club", 430, 310, parent)
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(15)
        self.currentIndexChanged.connect(self.update_crest)

    def set_choices(self, entries, selected=None):
        self.choices_by_key = {choice.key: choice for choice in entries}
        super().set_choices(entries, selected)
        self.update_crest()

    def update_crest(self, *_args):
        if not isValid(self) or not self.panel.model.crests:
            return
        index = self.currentIndex()
        if index >= 0 and (choice := self.choices_by_key.get(self.currentData())):
            self.setItemIcon(index, self.panel.model.crests.icon(choice, self.update_crest))

    def navigation_layout(self):
        layout = QHBoxLayout()
        layout.setSpacing(4)
        self.previous = QToolButton(self)
        self.following = QToolButton(self)
        for button, arrow, label, step in (
            (self.previous, Qt.LeftArrow, "Previous club", -1),
            (self.following, Qt.RightArrow, "Next club", 1),
        ):
            button.setArrowType(arrow)
            button.setToolTip(_(label))
            button.setAccessibleName(_(label))
            button.clicked.connect(lambda checked=False, delta=step: self.step(delta))
        layout.addWidget(self.previous)
        layout.addWidget(self, 1)
        layout.addWidget(self.following)
        self.panel.filtered.connect(self.update_arrows)
        self.currentIndexChanged.connect(self.update_arrows)
        self.update_arrows()
        return layout

    def neighbours(self):
        keys = [choice.key for choice in self.panel.model.rows]
        current = self.currentData()
        if current not in keys:
            return None, None
        at = keys.index(current)
        return keys[at - 1] if at else None, keys[at + 1] if at + 1 < len(keys) else None

    def update_arrows(self, *_args):
        before, after = self.neighbours()
        self.previous.setEnabled(before is not None)
        self.following.setEnabled(after is not None)

    def step(self, delta):
        key = self.neighbours()[0 if delta < 0 else 1]
        if key is not None:
            self.setCurrentIndex(self.findData(key))

    def showPopup(self):
        self.panel.select(key=self.currentData())
        super().showPopup()


class ClubPickerDialog(QDialog):
    """Global mode for any caller that can supply eligible clubs and their IDs."""

    def __init__(self, parent, entries, selected=None, title="Select club", *, columns=None,
                 require_selection=False, confirmation="OK"):
        super().__init__(parent)
        self.setWindowTitle(_(title))
        self.choice = None
        self.panel = ClubResults(global_mode=True, columns=columns, require_selection=require_selection)
        self.panel.model.crests = getattr(parent, "picker_crests", None)
        self.panel.set_entries(entries, selected)
        self.panel.chosen.connect(self.choose)
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.confirm = buttons.button(QDialogButtonBox.Ok)
        self.confirm.setText(_(confirmation))
        buttons.button(QDialogButtonBox.Cancel).setText(_("Cancel"))
        self.panel.filtered.connect(self.update_confirmation)
        self.panel.view.selectionModel().selectionChanged.connect(self.update_confirmation)
        buttons.accepted.connect(self.panel.choose_current)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addWidget(self.panel)
        layout.addWidget(buttons)
        room = self.screen().availableGeometry()
        self.resize(min(860, int(room.width() * .90)), min(550, int(room.height() * .85)))
        self.panel.search.setFocus()
        self.update_confirmation()

    def update_confirmation(self, *_args):
        self.confirm.setEnabled(self.panel.current_choice() is not None)

    def choose(self, choice):
        self.choice = choice
        self.accept()
