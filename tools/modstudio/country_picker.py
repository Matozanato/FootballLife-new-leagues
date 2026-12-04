"""A searchable country dropdown with caller-supplied values and shared flag previews."""
from collections import OrderedDict
from dataclasses import dataclass
from weakref import WeakSet

from PySide6.QtCore import QPoint, QSignalBlocker, QSize, QStringListModel, Qt, QTimer
from PySide6.QtGui import QIcon, QPixmap
from PySide6.QtWidgets import QComboBox
from shiboken6 import isValid

from . import gamecrest
from .i18n import _
from .pickers import FilterResults, PopupPicker, search_text
from .ui import run_job


@dataclass(frozen=True)
class CountryChoice:
    key: object
    name: str
    country: str
    flag_id: int = 0
    aliases: str = ""

    @property
    def flag(self):
        return self.country, self.flag_id


class CountryListModel(QStringListModel):
    def data(self, index, role=Qt.DisplayRole):
        if index.isValid() and role == Qt.DecorationRole:
            panel = self.parent()
            if index.row() < len(panel.matches):
                return panel.flags.get(panel.matches[index.row()].flag)
        return super().data(index, role)


class CountryResults(FilterResults):
    def __init__(self):
        super().__init__("Find a country")
        self.flags = {}
        self.model = CountryListModel(self)
        self.view.setModel(self.model)
        self.view.setIconSize(QSize(20, 14))

    def show_flags(self, flags):
        self.flags = flags
        if self.matches:
            self.model.dataChanged.emit(self.model.index(0), self.model.index(len(self.matches) - 1), [Qt.DecorationRole])


class CountryFlags:
    BATCH_SIZE = 10

    def __init__(self, game, base, world, custom):
        self.game, self.base, self.world, self.custom = game, base, world, custom
        self.icons = {}
        self.waiting = {}
        self.running = set()
        self.owners = WeakSet()

    def request(self, owner, flags):
        self.owners.add(owner)
        missing = (key for key in flags if key not in self.icons and key not in self.running)
        self.waiting = dict.fromkeys((*missing, *self.waiting))
        self.load()

    def load(self):
        if self.running or not self.waiting:
            return
        batch = tuple(self.waiting)[:self.BATCH_SIZE]
        self.running = set(batch)
        for key in batch:
            del self.waiting[key]
        countries = {name: ident for name, ident in sorted(batch)}

        def ready(images):
            for key in batch:
                pixmap = QPixmap()
                if key[0] in images:
                    pixmap.loadFromData(images[key[0]])
                self.icons[key] = QIcon(pixmap) if not pixmap.isNull() else QIcon()
            self.running = set()
            for owner in tuple(self.owners):
                if isValid(owner) and owner.flag_cache is self:
                    owner.update_flags()
            self.load()

        run_job(lambda _progress: gamecrest.country_flags(self.game, self.base, countries, self.world, self.custom),
                ready, lambda _trace: ready({}))


_FLAGS = OrderedDict()


class CountryPicker(PopupPicker):
    def __init__(self, title, project=None, *, empty=None, allow_empty=False):
        super().__init__(CountryResults(), title, 300, 340)
        self.project = project
        self.empty = empty
        self.allow_empty = allow_empty
        self.entries = {}
        self.flag_cache = None
        self.setIconSize(QSize(20, 14))
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(14)
        self.currentIndexChanged.connect(self.request_current_flag)
        self.flag_timer = QTimer(self, singleShot=True, interval=0)
        self.flag_timer.timeout.connect(self.request_popup_flags)
        self.panel.model.modelReset.connect(self.flag_timer.start)
        self.panel.view.verticalScrollBar().valueChanged.connect(lambda _value: self.flag_timer.start())

    def set_countries(self, choices, selected=None):
        choices = sorted(choices, key=lambda entry: search_text(entry.name))
        if self.allow_empty:
            choices.insert(0, CountryChoice(None, _(self.empty), ""))
        self.entries = {entry.key: entry for entry in choices}
        with QSignalBlocker(self):
            self.set_choices(choices, selected)
            if self.empty is not None and not self.allow_empty:
                self.insertItem(0, _(self.empty), None)
                self.setCurrentIndex(0)
        self.update_flags()
        self.request_current_flag()

    def setCurrentText(self, text):
        # Preserve a saved spelling or unavailable country so the editor's existing validation can handle it.
        index = self.findText(text, Qt.MatchFixedString)
        if index < 0:
            self.addItem(text)
            index = self.count() - 1
        self.setCurrentIndex(index)

    def request_current_flag(self, *_args):
        if self.isVisible() and (entry := self.entries.get(self.currentData())) and entry.country:
            self.request_flags((entry.flag,))

    def showEvent(self, event):
        super().showEvent(event)
        self.request_current_flag()

    def showPopup(self):
        self.panel.selected = self.currentData()
        self.panel.search.clear()
        self.panel.filter()
        super().showPopup()
        self.flag_timer.start()

    def request_popup_flags(self):
        if self.popup.isVisible():
            view = self.panel.view
            first = max(0, view.indexAt(QPoint(1, 1)).row())
            last = view.indexAt(QPoint(1, max(1, view.viewport().height() - 2))).row()
            entries = self.panel.matches[first:max(last + 1, first + CountryFlags.BATCH_SIZE)]
            self.request_flags(tuple(entry.flag for entry in entries if entry.country))

    def request_flags(self, flags):
        project = self.project
        if project is None or not flags:
            return
        game = getattr(getattr(project, "app", None), "game", None)
        folder = getattr(game, "folder", "")
        recipe = project.recipe
        world = recipe.get("world") or ""
        custom = {row["country"]: row["flag"] for row in recipe.get("leagues", []) if row.get("country") and row.get("flag")}
        if not folder and not custom:
            if self.flag_cache is not None:
                self.flag_cache = None
                self.update_flags()
            return
        key = folder, project.base, world, tuple(sorted(custom.items()))
        if key not in _FLAGS:
            _FLAGS[key] = CountryFlags(game, project.base, world, custom)
            if len(_FLAGS) > 8:
                _FLAGS.popitem(last=False)
        _FLAGS.move_to_end(key)
        if self.flag_cache is not _FLAGS[key]:
            self.flag_cache = _FLAGS[key]
            self.update_flags()
        self.flag_cache.request(self, flags)

    def update_flags(self):
        icons = self.flag_cache.icons if self.flag_cache else {}
        self.panel.show_flags(icons)
        for index in range(self.count()):
            entry = self.entries.get(self.itemData(index))
            flag = icons.get(entry.flag) if entry else None
            icon = flag or QIcon()
            if icon.cacheKey() != self.itemIcon(index).cacheKey():
                self.setItemIcon(index, icon)
