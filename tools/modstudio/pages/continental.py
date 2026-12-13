"""Master-detail continental competition editor; qualification is intentionally separate."""
from dataclasses import replace
from html import escape
from copy import deepcopy
from PySide6.QtCore import Qt, Signal, QEvent, QSize, QTimer
from PySide6.QtGui import QIcon
from shiboken6 import isValid
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QComboBox,
                              QListWidget, QListWidgetItem, QSplitter, QLineEdit, QLabel,
                              QScrollArea, QCheckBox, QPushButton, QSizePolicy,
                              QApplication, QDialog, QDialogButtonBox, QFrame, QLayout,
                              QStyle)

import leaguebuilder as B
from .. import apart, league_artwork, theme
from .. import competition_catalog as C
from .. import competition_guides as G
from .. import qualification_data as Q
from ..editor_containers import SectionTabs
from ..i18n import _, tr
from ..ui import FlowLayout, Fold, hint, row, ask, run_job
from .builder import (PictureField, CompetitionLogoVariant, built_plan, pixmap, world_copy,
                      world_dir, world_logo)
from .cup_editors import CupConflict


class CompetitionList(QListWidget):
    """Content-height list inside a full-height splitter pane, aligned at the top."""
    MAX_HEIGHT = 320

    def __init__(self, pane):
        super().__init__(pane)
        self.setMinimumWidth(160)
        self.setIconSize(QSize(22, 22))
        self.setTextElideMode(Qt.ElideRight)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        pane.installEventFilter(self)
        self.model().rowsInserted.connect(self.fit_height)
        self.model().rowsRemoved.connect(self.fit_height)
        self.model().dataChanged.connect(self.fit_height)

    def content_height(self):
        rows = sum(max(0, self.sizeHintForRow(i)) + 2 * self.spacing() for i in range(self.count()))
        margins = self.contentsMargins()
        viewport = self.viewportMargins()
        frame = max(2 * self.frameWidth(), margins.top() + margins.bottom())
        return rows + frame + viewport.top() + viewport.bottom()

    def fit_height(self, *_args):
        self.ensurePolished()
        self.doItemsLayout()
        available = max(1, self.parentWidget().contentsRect().height())
        height = min(self.content_height(), self.MAX_HEIGHT, available)
        if self.height() != height or self.minimumHeight() != height:
            self.setFixedHeight(height)

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Resize:
            self.fit_height()
        return super().eventFilter(watched, event)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_height()

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() in (QEvent.FontChange, QEvent.StyleChange):
            self.fit_height()


class ContinentalEditor(QWidget):
    changed = Signal()
    competition_artwork_changed = Signal()
    plan_changed = Signal()
    requires_tables = False

    @staticmethod
    def refresh_inputs(project):
        # Only the identity/settings/access fields displayed here. Never retain a
        # whole recipe, club roster or player database just to detect UI changes.
        recipe = project.recipe
        keys = ("uecl", "uecl_name", "uecl_logo", "ccup_names", "ccup_logos", C.E.ROOT,
                "concacaf", "conmebol", "game_europe", "conmebol_associations", "caf_super_cup",
                "caf_super_cup_logo", "samerica_super_cup", "samerica_super_cup_logo",
                "samerica_super_cup_first", "sudamericana_calendar", "uefa_rank", "uefa_off", "uefa_seed", "europe_first")
        fields = ("name", "country", "clubs", "above", "season", "exhibition", "others", "europe", "cup", "club_names")
        return ({k: recipe[k] for k in keys if k in recipe},
                (recipe.get("edits") or {}).get("competitions"),
                [dict({k: L[k] for k in fields if k in L},
                      club_sources=[(g.get("at"), g.get("id"), isinstance(g.get("swap"), dict))
                                    for g in L.get("game_clubs") or []]) for L in recipe.get("leagues") or []],
                Q.table_signature(project.base))

    def __init__(self, parent, project, draft=None):
        super().__init__(parent)
        self.project = project
        self.rows = C.catalog(project.base)
        self.competitions = {c.key: c for c in self.rows}
        self._values, self._sources = self.read(project.recipe)
        self._initial = dict(self._values)
        self._base = project.base
        self._loading = False
        self._generation = 0
        self._plan = None
        self._checking = False
        self._player_validation = None
        self._selected = None
        self.qualification = None
        self._qualification_view = {}
        self._competition_sizes = None
        self._competition_items = {}
        self._stages = None
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.confederation = QComboBox()
        for number, name in C.CONFEDERATIONS:
            self.confederation.addItem(name, number)
        selector = row(QLabel(_("Confederation")), self.confederation, "stretch", stretch=False)
        layout.addWidget(selector)
        self.settings_body = QWidget()
        settings_layout = QHBoxLayout(self.settings_body)
        settings_layout.setContentsMargins(0, 0, 0, 0)
        self.settings = {}
        for setting in C.SETTINGS:
            checkbox = QCheckBox(_(setting.label))
            checkbox.setChecked(self._values[("setting", setting.key)])
            checkbox.toggled.connect(lambda on, key=setting.key: self.setting_changed(key, on))
            settings_layout.addWidget(checkbox)
            self.settings[setting.key] = checkbox
        selector.layout().insertWidget(2, self.settings_body)
        self.tabs = SectionTabs()
        layout.addWidget(self.tabs, 1)
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.installEventFilter(self)
        list_pane = QWidget()
        list_pane.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Ignored)
        left = QVBoxLayout(list_pane)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(0)
        self.list = CompetitionList(list_pane)
        left.addWidget(self.list)
        left.addStretch(1)
        self.splitter.addWidget(list_pane)
        self.detail_scroll = scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        detail = QWidget()
        right = QVBoxLayout(detail)
        right.setContentsMargins(12, 0, 4, 4)
        right.setSizeConstraint(QLayout.SetMinimumSize)
        self.original_name = QLabel()
        self.original_name.setObjectName("cardtitle")
        self.original_name.setWordWrap(True)
        right.addWidget(self.original_name)
        right.addWidget(self.section_heading("Appearance"))
        self.identity_body = QWidget()
        identity = QVBoxLayout(self.identity_body)
        identity.setContentsMargins(0, 0, 0, 0)
        identity.setSpacing(6)
        self.name = QLineEdit()
        self.name.setMaxLength(60)
        self.name.setMinimumWidth(150)
        self.name.setMaximumWidth(360)
        name_label = QLabel(_("Name"))
        name_label.setBuddy(self.name)
        self.name.textChanged.connect(self.name_changed)
        name_row = row(name_label, self.name)
        name_row.layout().setStretch(1, 2)
        identity.addWidget(name_row)
        self.logo = PictureField(None, 40, asset_sources=True)
        self.logo.changed = self.logo_changed
        self.logo.preview_changed.connect(self.update_selected_icon)
        self.variant_logos = {}
        artwork = QWidget()
        artwork.setLayout(FlowLayout(spacing=14))
        artwork.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        for mode, label in (("main", "Logo"), ("dark", "Dark Mode Logo"), ("light", "Light Mode Logo")):
            panel = QWidget()
            panel_layout = QVBoxLayout(panel)
            panel_layout.setContentsMargins(0, 0, 0, 0)
            panel_layout.setSpacing(3)
            panel_layout.addWidget(QLabel(_(label)))
            if mode == "main":
                picture = self.logo
            else:
                picture = CompetitionLogoVariant(mode)
                picture.changed = lambda mode=mode: self.variant_changed(mode)
                self.variant_logos[mode] = picture
            panel_layout.addWidget(picture)
            artwork.layout().addWidget(panel)
        identity.addWidget(artwork)
        right.addWidget(self.identity_body)

        right.addWidget(self.section_heading("Competition Format"))
        self.stage_flow = QWidget()
        self.stage_layout = FlowLayout(self.stage_flow, spacing=5)
        self.stage_flow.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        right.addWidget(self.stage_flow)
        self.details = {key: hint("") for key in
                        ("Format and stages", "Availability", "Qualification overview", "Current plan")}
        right.addWidget(self.details["Format and stages"])
        right.addWidget(self.section_heading("Qualification Requirements"))
        for key in ("Availability", "Qualification overview", "Current plan"):
            right.addWidget(self.details[key])
        self.requirements = QWidget()
        self.requirements_layout = FlowLayout(self.requirements, spacing=6)
        self.requirements.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        right.addWidget(self.requirements)
        self.system_title = Fold("How this system works")
        right.addWidget(self.system_title)
        self.system_guide = QLabel()
        self.system_guide.setWordWrap(True)
        self.system_guide.setTextFormat(Qt.RichText)
        self.system_guide.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.system_title.body.addWidget(self.system_guide)
        right.addStretch()
        scroll.setWidget(detail)
        self.splitter.addWidget(scroll)
        self.splitter.setStretchFactor(0, 0)
        self.splitter.setStretchFactor(1, 1)
        self.splitter.splitterMoved.connect(lambda *_: self.remember_competition_sizes())
        self.tabs.addTab(self.splitter, _("Competitions"))
        self.qualification_host = QWidget()
        pending = QVBoxLayout(self.qualification_host)
        pending.setContentsMargins(0, 0, 0, 0)
        self.tabs.addTab(self.qualification_host, _("Qualification"))
        self.tabs.currentChanged.connect(self.qualification_tab)
        self.check_plan = QPushButton(_("Check Competition Plan"))
        self.check_plan.setObjectName("primary")
        self.check_plan.clicked.connect(lambda _checked: self.request_plan())
        self.plan_note = hint("")
        self.plan_note.setParent(self)
        self.plan_note.hide()
        self.plan_icon = QLabel()
        self.plan_status = QLabel()
        self.plan_details = QPushButton()
        self._plan_issues = []
        self.plan_details.clicked.connect(self.show_plan_details)
        self.plan_controls = row(self.plan_icon, self.plan_status, self.plan_details, self.check_plan, stretch=False)
        self.set_plan_status("unchecked")
        self.tabs.setCornerWidget(self.plan_controls, Qt.TopRightCorner)
        self.confederation.currentIndexChanged.connect(self.show_confederation)
        self.list.currentItemChanged.connect(self.show_competition)
        self.show_confederation()

    @staticmethod
    def section_heading(text):
        label = QLabel(_(text))
        label.setObjectName("section")
        return label

    def remember_competition_sizes(self):
        self._competition_sizes = self.splitter.sizes()

    def eventFilter(self, watched, event):
        if (watched is self.splitter and event.type() in (QEvent.Show, QEvent.Resize)
                and self._competition_sizes is None):
            QTimer.singleShot(0, self.initialize_competition_sizes)
        return super().eventFilter(watched, event)

    def initialize_competition_sizes(self):
        if not self.splitter.isVisible() or self._competition_sizes is not None:
            return
        width = self.splitter.width() - self.splitter.handleWidth()
        if width > 400:
            sidebar = round(width * 0.25)
            self.splitter.setSizes([sidebar, width - sidebar])

    def update_selected_icon(self):
        item = self._competition_items.get(self._selected)
        if item is not None and self.logo.path:
            preview = self.logo.view.pixmap()
            if preview and not preview.isNull():
                item.setIcon(QIcon(preview))
                self.competition_artwork_changed.emit()

    def competition_icon(self, key):
        item = self._competition_items.get(key)
        return item.icon() if item is not None else QIcon()

    def load_competition_icons(self):
        items = self._competition_items
        stock = None
        game = getattr(getattr(self.project, "app", None), "game", None)
        world = self.project.recipe.get("world", "")
        directory = world_dir(game, world) if game else ""
        if game:
            stock = league_artwork.for_game(game)

        def current():
            return isValid(self) and items is self._competition_items

        def set_icon(key, preview, default=False):
            if not preview:
                return
            items[key].setIcon(QIcon(preview))
            if default and key == self._selected and not self.logo.path:
                self.logo.default_preview = preview
                self.logo.show_it()

        def load():
            if not current():
                return
            plan = built_plan(game, world, then=load) if directory else None
            installed = {c["number"]: c.get("cid") for c in (plan or {}).get("ccups", ()) if "number" in c}
            missing = []
            for key, item in items.items():
                c = self.competitions[key]
                path = self._values[("identity", key, "logo")]
                cid = (c.number if c.storage == "game" else B.UECL_CID if c.storage == "uecl"
                       else installed.get(c.number))
                preview = pixmap(path, 40)
                if path and not preview:
                    preview = pixmap(world_copy(self.project, path, then=load), 40)
                if not preview:
                    preview = pixmap(world_logo(directory, cid), 40)
                if not preview and stock and c.storage == "game":
                    preview = stock.preview(cid, 40)
                    if not preview:
                        missing.append((cid, key, path))
                item.setIcon(QIcon())
                set_icon(key, preview, default=not path)
            if missing:
                def ready():
                    if current():
                        for cid, key, path in missing:
                            if self._values[("identity", key, "logo")] == path and items[key].icon().isNull():
                                set_icon(key, stock.preview(cid, 40), default=not path)
                        self.competition_artwork_changed.emit()

                stock.request(game, (cid for cid, _key, _path in missing), self.list, ready)
            self.competition_artwork_changed.emit()

        load()

    def read(self, recipe):
        values, sources = {}, {}
        for c in self.rows:
            for field in ("name", "logo", *C.E.MODES):
                key = ("identity", c.key, field)
                values[key] = C.identity(recipe, c, field)
                sources[key] = C.fingerprint(recipe, c, field)
        for setting in C.SETTINGS:
            key = ("setting", setting.key)
            values[key] = C.setting_value(recipe, setting)
            sources[key] = C.slot(recipe, C.setting_path(setting.key))
        tracked = {k for k in getattr(self, "_values", {}) if k[0] == "qualification"}
        for key in Q.keys(recipe) | tracked:
            values[key], sources[key] = Q.state(recipe, key)
        return values, sources

    def preview(self):
        recipe = C.preview_recipe(self.project.recipe, self.changes(), self.competitions)
        return B.clean_qualification_sources(recipe, self.project.base)

    def qualification_tab(self, index):
        if index != 1:
            return
        if self.qualification is None:
            from .qualification import QualificationEditor
            self.qualification = QualificationEditor(self)
            self.qualification_host.layout().addWidget(self.qualification)
            self.qualification.restore_view(self._qualification_view)
        self.qualification.activate(self.confederation.currentData())

    def set_qualification(self, key, value):
        if key not in self._values:
            self._values[key], self._sources[key] = Q.state(self.project.recipe, key)
            self._initial[key] = deepcopy(self._values[key])
        self._values[key] = deepcopy(value)
        self.edited(qualification_changed=True)

    def set_qualification_batch(self, changes):
        for key, value in changes.items():
            if key not in self._values:
                self._values[key], self._sources[key] = Q.state(self.project.recipe, key)
                self._initial[key] = deepcopy(self._values[key])
            self._values[key] = deepcopy(value)
        self.edited(qualification_changed=True)

    def dirty_keys(self):
        return {k for k, v in self._values.items() if v != self._initial[k]}

    def removed_draft_keys(self):
        names = {L.get("name") for L in self.project.recipe.get("leagues") or []}
        return {k for k in self.dirty_keys() if k[0] == "qualification" and k[1] in ("league", "pre") and k[2] not in names}

    def discard_removed_drafts(self):
        # Explicit action: preserve all edits for sources that still exist.
        for key in self.removed_draft_keys():
            self._values[key], self._sources[key] = Q.state(self.project.recipe, key)
            self._initial[key] = deepcopy(self._values[key])
        self.edited()
        if self.qualification is not None:
            self.qualification.activate(self.confederation.currentData())

    def normalized(self, key, value):
        if key[0] == "qualification":
            return value
        if key[0] == "setting":
            return value
        if key[2] in ("logo", *C.E.MODES):
            return value or None
        c = self.competitions[key[1]]
        name = value.strip()
        return None if not name or (c.storage != "uecl" and name == c.name) else name

    def changes(self):
        return {key: self.normalized(key, self._values[key]) for key in self.dirty_keys()}

    def view_state(self):
        return {"confederation": self.confederation.currentData(), "selected": self._selected,
                "tab": self.tabs.currentIndex(), "sizes": self._competition_sizes,
                "qualification": self.qualification.view_state() if self.qualification else self._qualification_view}

    def restore_view(self, view):
        self._qualification_view = view.get("qualification", {})
        self._selected = view.get("selected")
        index = self.confederation.findData(view.get("confederation"))
        self.confederation.setCurrentIndex(max(0, index))
        self.show_confederation()
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.UserRole) == view.get("selected"):
                self.list.setCurrentRow(i)
                break
        self.tabs.setCurrentIndex(view.get("tab", 0))
        if self.tabs.currentIndex() == 1:
            self.qualification_tab(1)
        if view.get("sizes"):
            self._competition_sizes = view["sizes"]
            self.splitter.setSizes(self._competition_sizes)

    def draft(self):
        return {"values": deepcopy(self._values), "initial": deepcopy(self._initial),
                "sources": deepcopy(self._sources), "base": self._base, "view": self.view_state()}

    def restore_draft(self, draft):
        self._values.update(draft["values"])
        self._initial.update(draft["initial"])
        self._sources.update(draft["sources"])
        self._base = draft["base"]
        self.sync_settings()
        self.restore_view(draft["view"])
        self.show_confederation()

    def sync_settings(self):
        self._loading = True
        for key, checkbox in self.settings.items():
            checkbox.setChecked(self._values[("setting", key)])
        self._loading = False

    def reconcile(self):
        """Refresh unedited fields; retain the original conflict baseline of edited fields."""
        dirty = self.dirty_keys()
        latest = list(C.catalog(self.project.base))
        found = {c.key for c in latest}
        latest += [replace(c, available=False) for c in self.rows if c.key not in found]
        self.rows = tuple(latest)
        self.competitions = {c.key: c for c in self.rows}
        values, sources = self.read(self.project.recipe)
        for key in values:
            if key not in dirty:
                self._values[key] = self._initial[key] = values[key]
                self._sources[key] = sources[key]
        self.invalidate_plan()
        self.sync_settings()
        self.show_confederation()

    def show_confederation(self, *_args):
        conf = self.confederation.currentData()
        if hasattr(self, "_plan_scope") and self._plan_scope != (conf == 2):
            self.invalidate_plan()
        self._plan_scope = conf == 2
        for setting in C.SETTINGS:
            self.settings[setting.key].setVisible(setting.confederation == conf)
        self.settings_body.setVisible(any(s.confederation == conf for s in C.SETTINGS))
        selected = self._selected
        preview = C.preview_recipe(self.project.recipe, self.changes(), self.competitions)
        self.list.blockSignals(True)
        self.list.clear()
        self._competition_items = {}
        for c in self.rows:
            if c.confederation != conf or not C.visible(c, preview):
                continue
            item = QListWidgetItem(self.list_title(c))
            item.setData(Qt.UserRole, c.key)
            item.setToolTip(item.text())
            self.list.addItem(item)
            self._competition_items[c.key] = item
            if c.key == selected:
                self.list.setCurrentItem(item)
        if self.list.currentRow() < 0:
            self.list.setCurrentRow(0)
        self.list.fit_height()
        self.list.blockSignals(False)
        self.load_competition_icons()
        self.show_competition(self.list.currentItem())
        if self.qualification is not None:
            self.qualification.activate(conf)

    def list_title(self, c):
        title = self._values[("identity", c.key, "name")] or c.title or c.name
        pending = any(("identity", c.key, f) in self.dirty_keys() for f in ("name", "logo", *C.E.MODES))
        return title + (" *" if pending else "")

    def show_competition(self, item, *_args):
        if item is None:
            return
        self._selected = item.data(Qt.UserRole)
        c = self.competitions[self._selected]
        self._loading = True
        self.original_name.setText(c.title or c.name)
        self.name.setPlaceholderText(c.name)
        self.name.setText(self._values[("identity", c.key, "name")])
        self.logo.empty = "(the game's own)" if c.storage == "game" else "(made for you)"
        # a world from a zip: its own copy where the logo's file is not on this PC (antonimus 26.11.)
        icon = item.icon()
        path = self._values[("identity", c.key, "logo")]
        self.logo.default_preview = icon.pixmap(40) if not path and not icon.isNull() else None
        self.logo.open_path(path, self.project)
        for mode, picture in self.variant_logos.items():
            picture.open_path(self._values[("identity", c.key, mode)], self.project)
        self.identity_body.setEnabled(c.available)
        self._loading = False
        # Choosing a competition changes its details. A confederation switch
        # activates Qualification with the new source list in show_confederation.
        self.refresh_competition_information(self.preview())

    def edited(self, *, qualification_changed=False):
        self.invalidate_plan()
        item = self.list.currentItem()
        if item:
            item.setText(self.list_title(self.competitions[self._selected]))
            item.setToolTip(item.text())
        self.refresh_information(qualification_changed=qualification_changed)
        self.changed.emit()

    def name_changed(self, text):
        if not self._loading and self._selected:
            self._values[("identity", self._selected, "name")] = text
            self.edited()

    def logo_changed(self):
        if not self._loading and self._selected:
            self._values[("identity", self._selected, "logo")] = self.logo.path
            self.logo.default_preview = None
            self.logo.show_it()
            self.load_competition_icons()
            self.edited()

    def variant_changed(self, mode):
        if not self._loading and self._selected:
            self._values[("identity", self._selected, mode)] = self.variant_logos[mode].path
            self.edited()

    def setting_changed(self, key, on):
        if not self._loading:
            self._values[("setting", key)] = on
            self.invalidate_plan()
            self.show_confederation()
            self.changed.emit()

    def invalidate_plan(self):
        self._generation += 1
        had_plan = self._plan is not None
        self._plan = None
        if had_plan:
            self.plan_changed.emit()
        self.set_plan_status("unchecked", _("Values changed while checking. Check the plan again for current information.")
                             if self._checking else "")
        self.check_plan.setEnabled(self.project.base is not None and not self._checking)

    def refresh_information(self, *, qualification_changed=False):
        recipe = Q.QualificationView(self.preview())
        self.refresh_competition_information(recipe)
        if self.qualification is not None and self.tabs.currentIndex() == 1:
            if qualification_changed:
                self.qualification.mark_sources(recipe)
            self.qualification.refresh_summary(recipe)

    @staticmethod
    def update_cards(layout, cards, *, progression=False):
        while layout.count():
            widget = layout.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        for index, (title, text) in enumerate(cards):
            card = QFrame()
            card.setObjectName("continentalStage")
            card.setStyleSheet("QFrame#continentalStage { border: 1px solid %s; border-radius: 4px; background: %s; }"
                               % (theme.BORDER, theme.PANEL2))
            content = QVBoxLayout(card)
            content.setContentsMargins(8, 4, 8, 4)
            content.setSpacing(1)
            heading = QLabel(title)
            heading.setObjectName("section")
            content.addWidget(heading)
            if text:
                content.addWidget(hint(text))
            layout.addWidget(row(QLabel(chr(0x2192)), card) if progression and index else card)
        layout.invalidate()
        layout.parentWidget().updateGeometry()

    def refresh_competition_information(self, recipe):
        if self._selected is None:
            return
        c = self.competitions[self._selected]
        plan = self._plan or {}
        field = (plan.get("cups") or {}).get(c.number)
        modern = C.modern(recipe)
        stages = G.progression(c, modern, field)
        if stages != self._stages:
            self._stages = stages
            self.update_cards(self.stage_layout, stages, progression=True)

        data = dict(C.information(c, recipe, native_limits=False))
        availability = data["Availability"]
        if c.storage == "generated" and c.confederation != 6:
            if c.information not in ("recopa", "caf-super") or C.visible(c, recipe):
                availability = _("Field depends on qualification and the current plan.")
        if c.storage == "uecl":
            availability = _("Enabled in this configuration.")
        self.details["Availability"].setText(availability)
        self.details["Format and stages"].setText(data["Format and stages"])
        access_key = "champions_cup" if c.number == B.concacaf.TARGET else c.visibility_setting
        access = plan.get("concacaf_access", {}).get(access_key)
        overview = data["Qualification overview"]
        cards = []
        if c.confederation == 6 and c.storage == "generated":
            if access_key == "leagues_cup":
                cards.append((_("Automatic entry"), _("%d clubs") % 36))
            elif access_key in ("champions_cup", "central_american_cup", "caribbean_cup"):
                config = Q.read_concacaf(recipe)
                if access_key == "champions_cup":
                    required = access["required"] if access else {}
                    for key, target in B.concacaf.ACCESS_TARGETS.items():
                        if target not in B.concacaf.ACCESS_STAGES:
                            continue
                        n = len(config["champions_access"].get(target, ()))
                        title = dict(Q.destinations(6, recipe)).get(key, str(key))
                        cards.append((title, self.assigned(n, required.get(target))))
                else:
                    n = len(config["regional_access"].get(access_key, ()))
                    cards.append((_("Domestic entries"), self.assigned(n, B.concacaf.REGIONAL_TOTALS[access_key])))
        elif c.targets:
            overview = _("Edit domestic places in Qualification. Inherited and automatic entries are resolved by the plan.")
            if c.confederation == 4 and modern:
                for target in c.targets:
                    if target in Q.MODERN_TOTALS and Q.MODERN_TOTALS[target]:
                        title = dict(Q.destinations(4, recipe)).get(target, c.name)
                        cards.append((title, self.assigned(C.configured_places(recipe, (target,)), Q.MODERN_TOTALS[target])))
            else:
                cards.append((_("Domestic entries"), self.assigned(C.configured_places(recipe, c.targets), None)))
        self.details["Qualification overview"].setText(overview)
        if getattr(self, "_requirement_cards", None) != cards:
            self._requirement_cards = cards
            self.update_cards(self.requirements_layout, cards)
        self.requirements.setVisible(bool(cards))

        stats = ""
        if field:
            stats = (_("%d participants; %d groups.") % (field["participants"], field["groups"]) if field["groups"]
                     else _("%d participants.") % field["participants"])
        elif self._plan and not plan.get("error") and c.storage == "generated" and access is None:
            stats = _("This competition is not included in the plan.")
        self.details["Current plan"].setText(stats)
        self.details["Current plan"].setVisible(bool(stats))
        sections = list(G.sections(self.confederation.currentData(), recipe, modern))
        metadata = [data["Type"], data["Source"]]
        if c.native_stages:
            metadata.append(dict(C.information(c, recipe))["Format and stages"])
        if access and access.get("errors"):
            sections.insert(0, (_("Qualification Requirements"), [tr(error) for error in access["errors"]]))
        if self._plan and not plan.get("error") and c.information in ("uefa", "uecl"):
            technical = dict(C.information(c, recipe, plan)).get("Current plan", "")
            if technical:
                metadata.append(technical)
        sections.insert(0, (_("Competition Format"), metadata))
        self.system_guide.setText("".join(
            "<h3>%s</h3><ul>%s</ul>" % (escape(title), "".join("<li>%s</li>" % escape(p) for p in paragraphs))
            for title, paragraphs in sections))
        self.check_plan.setEnabled(self.project.base is not None and not self._checking)

    @staticmethod
    def assigned(count, required):
        if required is None:
            return _("%d assigned") % count
        status = (_("Complete") if count == required else _("%d still to assign") % (required - count)
                  if count < required else _("%d above capacity") % (count - required))
        return _("%d / %d places") % (count, required) + " / " + status

    def invalidate_player_validation(self):
        self._player_validation = None

    def set_plan_status(self, state, note=""):
        if state not in ("issues", "warnings"):
            self._plan_issues = []
        status = {
            "unchecked": (_("Not checked"), theme.SUBTLE, QStyle.SP_MessageBoxInformation),
            "checking": (_("Checking"), theme.ACCENT, QStyle.SP_BrowserReload),
            "validated": (_("Plan validated"), theme.GOOD, QStyle.SP_DialogApplyButton),
            "issues": (_("Validation issues"), theme.DANGER, QStyle.SP_MessageBoxCritical),
            "warnings": (_("Validated with warnings"), theme.WARN, QStyle.SP_MessageBoxWarning),
        }
        text, color, graphic = status[state]
        icon = self.style().standardIcon(graphic)
        self.plan_note.setText(note)
        scope = _("World-wide plan check. UEFA also checks effective entry routes where supported.")
        self.check_plan.setToolTip(scope + ("\n" + note if note else ""))
        self.plan_icon.setPixmap(icon.pixmap(14))
        self.plan_icon.show()
        self.plan_status.setText(text)
        self.plan_status.setToolTip(self.check_plan.toolTip())
        self.plan_status.setStyleSheet("color: %s;" % color)
        self.plan_details.setText(_("View Details"))
        self.plan_details.setVisible(state in ("issues", "warnings"))

    def show_plan_details(self):
        if not self._plan_issues:
            return
        from .qualification_presentation import AllocationBar

        scope = _("World-wide plan check. UEFA also checks effective entry routes where supported.")
        summary = self.plan_status.text()
        report = [summary, scope]
        dialog = QDialog(self)
        dialog.setWindowTitle(_("Competition plan diagnostics"))
        layout = QVBoxLayout(dialog)
        heading = self.section_heading(summary)
        heading.setStyleSheet("color: %s;" % (theme.DANGER if summary == _("Validation issues") else theme.WARN))
        layout.addWidget(heading)
        layout.addWidget(hint(scope))
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        content = QWidget()
        body = QVBoxLayout(content)
        body.setContentsMargins(0, 0, 4, 0)
        previous = None
        for group, title, notes, allocations in sorted(self._plan_issues, key=lambda issue: issue[0]):
            if group != previous:
                body.addWidget(self.section_heading(group))
                report.append(group)
                previous = group
            panel = QFrame()
            panel.setStyleSheet("QFrame#planDiagnostic { background: %s; border: 1px solid %s; }"
                                % (theme.PANEL, theme.BORDER))
            panel.setObjectName("planDiagnostic")
            card = QVBoxLayout(panel)
            card.setContentsMargins(7, 5, 7, 5)
            card.setSpacing(3)
            card.addWidget(self.section_heading(title))
            lines = []
            for stage, assigned, required in allocations:
                line = stage + ": " + self.assigned(assigned, required)
                lines.append(line)
                card.addWidget(hint(line))
                if required:
                    color = theme.GOOD if assigned == required else theme.WARN if assigned < required else theme.DANGER
                    card.addWidget(AllocationBar([(min(assigned / required, 1), color)]))
            for note in notes:
                label = hint(note)
                label.setTextFormat(Qt.PlainText)
                label.setTextInteractionFlags(Qt.TextSelectableByMouse)
                card.addWidget(label)
            report.append("\n".join([title, *lines, *notes]))
            body.addWidget(panel)
        body.addStretch(1)
        scroll.setWidget(content)
        layout.addWidget(scroll)
        actions = QDialogButtonBox(QDialogButtonBox.Close)
        copy_report = actions.addButton(_("Copy Report"), QDialogButtonBox.ActionRole)
        copy_report.clicked.connect(lambda: QApplication.clipboard().setText("\n\n".join(report)))
        actions.rejected.connect(dialog.reject)
        layout.addWidget(actions)
        dialog.resize(480, 300)
        dialog.exec()

    def accept_plan_status(self, plan):
        issues = [(_("World"), _("Blocking validation error"), [tr(plan["error"])], ())] if plan.get("error") else []
        for note in plan.get("warnings", ()):
            issues.append((_("World"), _("Warning"), [tr(note)], ()))
        access = plan.get("concacaf_access", {})
        totals = Q.concacaf_totals(access)
        for key, cup in access.items():
            configured = cup.get("configured")
            empty = (not any(configured.values()) if isinstance(configured, dict) else configured == 0)
            if cup["ready"] or (empty and not cup.get("errors")):
                continue
            number = B.concacaf.CUP_NUMBERS[key]
            c = next((item for item in self.rows if item.number == number and item.confederation == 6), None)
            name = (self._values[("identity", c.key, "name")] if c else None) or _(B.concacaf.CUP_NAMES[number])
            lines = [tr(message) for message in cup.get("errors", ())]
            if key == "champions_cup":
                stages = (("round_of_16", _("Round of 16")), ("round_one", _("Round One")))
            else:
                stages = ((key, _("Domestic entries")),)
            allocations = tuple((label, *totals[stage]) for stage, label in stages if stage in totals)
            if any(assigned != required for _label, assigned, required in allocations):
                lines.append(_("Edit domestic places in Qualification. Inherited and automatic entries are resolved by the plan."))
            issues.append(("CONCACAF", _("%s omitted from the plan") % name, lines, allocations))
        for target, (_direct, _qualifying, overflow) in (plan.get("uefa_routes") or {}).items():
            if overflow:
                name = _("Champions League") if target == 0 else _("Europa League") if target == 1 else _("Conference League")
                issues.append(("UEFA", name, [_("%d without a planner slot") % overflow], ()))
        self._plan_issues = issues
        self.set_plan_status("issues" if plan.get("error") else "warnings" if issues else "validated",
                             "" if issues else _("Plan checked for the current values. Nothing was built or saved."))

    def request_plan(self, *, overview=False):
        if self._checking or not self.project.base:
            return
        generation, owner, base = self._generation, self.project.recipe, self.project.base
        recipe = C.preview_recipe(owner, self.changes(), self.competitions)
        context = apart.planning_context(self.project)
        uefa = self.confederation.currentData() == 2
        if self.confederation.currentData() == 6 and "concacaf" not in recipe:
            recipe["concacaf"] = C.concacaf_draft(recipe)
        validation = None
        if overview:
            key = (id(owner), getattr(self.project, "_gen", 0), base, context)
            if self._player_validation is None or self._player_validation[0] != key:
                self._player_validation = (key, C.PreviewPlayerValidation())
            validation = self._player_validation[1]
        self._checking = True
        self.check_plan.setEnabled(False)
        self.set_plan_status("checking", _("Checking the current competition plan..."))

        def done(result):
            if not isValid(self):
                return
            self._checking = False
            if (owner is self.project.recipe and base == self.project.base and generation == self._generation
                    and context == apart.planning_context(self.project)):
                self._plan = result
                self.accept_plan_status(result)
                self.plan_changed.emit()
            else:
                self.set_plan_status("unchecked",
                                     _("Values changed while checking. Check the plan again for current information."))
            self.refresh_information()

        def check(_progress):
            if uefa:
                return apart.uefa_plan_summary(recipe, base, *context)
            if validation is not None:
                return C.plan_summary(recipe, base, plan_recipe=lambda draft: B.plan(draft, base, player_check=validation.check))
            return C.plan_summary(recipe, base)

        run_job(check, done,
                lambda tb: done({"error": tb.strip().splitlines()[-1]}))

    def apply(self, recipe):
        changes = self.changes()
        if not changes:
            return False
        if self.removed_draft_keys():
            raise CupConflict(_("Some draft leagues were removed: %s. Undo the deletion to recover them, or use Discard removed league drafts in Qualification. Other edits are kept.")
                              % ", ".join(sorted(str(k[2]) for k in self.removed_draft_keys())))
        if self._base != self.project.base:
            raise CupConflict(_("The game tables changed. Your draft is kept; Discard to reload the current project."))
        current, sources = self.read(recipe)
        live = {c.key: c for c in C.catalog(self.project.base)}
        patches = {}
        for key, value in changes.items():
            if key[0] == "identity" and (key[1] not in live or not live[key[1]].available):
                raise CupConflict(_("This competition is not in the selected game's tables. Your draft is kept."))
            if current[key] == value or (not current[key] and value is None):
                continue
            if sources[key] != self._sources[key]:
                raise CupConflict(_("Competition settings changed elsewhere. Your draft is kept; Discard reloads the current project."))
            patches[key] = value
        proposed = C.preview_recipe(recipe, patches, self.competitions)
        qchanges = {k: v for k, v in patches.items() if k[0] == "qualification"}
        if qchanges:
            available = self.qualification.sources if self.qualification else ()
            if any(k[1] in ("game", "league", "association", "concacaf") for k in qchanges):
                try:
                    available = Q.sources(proposed, self.project.base, self.project.confeds)
                except (OSError, ValueError, B.BuildError) as exc:
                    raise CupConflict(_("Qualification sources could not be validated; the draft is kept. %s") % str(exc))
            first = self.qualification.first if self.qualification else None
            errors = Q.validate_changes(recipe, proposed, qchanges, available, first.aliases if first else None)
            if errors:
                raise CupConflict("\n".join(errors))
        mode_key = ("setting", "conmebol")
        was_modern = patches.get(mode_key) is False and C.modern(recipe)
        if was_modern:
            before_cleanup = Q.preview(recipe, qchanges)
            gone = B.modern_conmebol_places(before_cleanup)
            if gone and not ask(self, "South American places", _(C.MODERN_WARNING) % len(gone)):
                raise CupConflict(_("Modern CONMEBOL was not disabled. Your draft is kept."))
        # All conflict checks and the destructive-change warning precede every mutation.
        for key, value in patches.items():
            if key[0] == "qualification":
                Q.write(recipe, key, value)
            elif key[0] == "identity":
                C.write_identity(recipe, self.competitions[key[1]], key[2], value)
            elif key[1] == "conmebol":
                continue
            else:
                C.write_setting(recipe, key[1], value)
        if mode_key in patches:
            C.set_modern_mode(recipe, patches[mode_key], lambda _n: True, was_modern=was_modern)
        return bool(patches)
