"""Players: the squad of one club -- a new club of the recipe or one of the game's -- and every
field of each player.  Changes go into the recipe (lbplayers.py) and into the world at Build."""
import os
from copy import deepcopy
from functools import cache

from PySide6.QtCore import QEvent, QItemSelectionModel, Qt, QSignalBlocker, QTimer
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import (QAbstractItemView, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFileDialog,
                               QFormLayout, QGridLayout, QHeaderView, QHBoxLayout, QInputDialog, QLabel, QLayout, QLineEdit, QMenu,
                               QPushButton, QScrollArea, QSizePolicy, QSpinBox, QSplitter, QStackedWidget,
                               QStyle, QTabBar, QTabWidget, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget)
from shiboken6 import isValid

import lbplayers as P
import leaguebuilder as B
import playeredit as E
from .. import filecache, gamecrest, theme
from ..i18n import _, tr
from ..league_order import LeagueOrder, continent_code
from ..pickers import ClubChoice, ClubCrests, ClubPicker, ClubPickerDialog, LeagueChoice, LeaguePicker, recipe_league_choices, search_text
from ..pitch import Pitch, default_places
from ..project import built_team_ids
from ..ui import hint, row, ask, error, info, section, run_job, denied, copy_id
from .builder import BuilderPage, game_club_editor, pixmap, tier_of, world_crest, world_dir
from .player_bulk import BulkPlayerEditor, attribute_groups, bulk_plan, bulk_preview, snapshot_attributes
from .squad_operations import RosterPlayer, SquadSelection, draft_removal, draft_transfer, review_roster
from .players_workspace import (AdaptiveGrid, BasicInfoGrid, PLAYER_INFO_GROUPS, SquadItem, SquadTree,
                                ability_heading, position_colour, rating_colour)

RATING = ["-", "B", "A"]          # position ratings 0 1 2, as the game's Edit mode shows them
NEW = "+"                          # key prefix of a player added to a game club: "+0", "+1" ...
ABILITIES = (
    ("Attacking", ("Offensive Awareness", "Finishing", "Heading", "Place Kicking", "Curl", "Kicking Power")),
    ("Technical", ("Ball Control", "Dribbling", "Tight Possession", "Low Pass", "Lofted Pass")),
    ("Physical", ("Speed", "Acceleration", "Jump", "Physical Contact", "Balance", "Stamina")),
    ("Defending", ("Defensive Awareness", "Ball Winning", "Aggression")),
    ("Goalkeeping", ("GK Awareness", "GK Catching", "GK Clearing", "GK Reflexes", "GK Reach")),
)
SKILLS = (
    ("Dribbling", "Scissors Feint|Double Touch|Flip Flap|Marseille Turn|Sombrero|Cross Over Turn|Cut Behind & Turn|"
                  "Scotch Move|Step On Skill control"),
    ("Shooting", "Heading (skill)|Long Range Drive|Chip shot control|Long Range Shooting|Knuckle Shot|Dipping Shot|"
                 "Rising Shots|Acrobatic Finishing|First-time Shot|Penalty Specialist"),
    ("Passing", "Heel Trick|One-touch Pass|Through Passing|Weighted Pass|Pinpoint Crossing|Outside Curler|Rabona|"
                "No Look Pass|Low Lofted Pass|Long Throw"),
    ("Defending", "Man Marking|Track Back|Interception|Acrobatic Clear"),
    ("Goalkeeping", "GK Low Punt|GK High Punt|GK Long Throw|GK Penalty Saver"),
    ("Teamwork", "Gamesmanship|Captaincy|Super-Sub|Fighting Spirit"),
    ("Playing traits", "Trickster|Mazing Run|Speeding Bullet|Incisive Run|Long Ball Expert|Early Cross|Long Ranger"),
)
POSITION_PLACES = (
    (0, 0, 4, 50), (1, 1, 11, 50), (2, 2, 13, 12), (3, 3, 13, 88),
    (4, 4, 19, 50), (5, 5, 26, 50), (6, 6, 26, 12), (7, 7, 26, 88), (8, 8, 33, 50),
    (9, 9, 42, 12), (10, 10, 42, 88), (11, 11, 39, 67), (12, 12, 46, 50),
)


def commit_player_fields(page):
    if not page.club or page._filling or getattr(page, "_committing", False):
        return
    if getattr(page, "_editor_recipe", page.project.recipe) is not page.project.recipe:
        return
    if page.cur is not None and page.cur.startswith(NEW):
        shown = page._copy_entries.get(page.cur)
        if shown is not None and page.squad_copy_entries().get(page.cur) is not shown:
            return
    page._committing = True
    try:
        club_id = getattr(page, "club_id", None)
        if club_id is not None and not club_id.isReadOnly() and club_id.isModified():
            club_id.setModified(False)
            page.set_club_id()
        if page.cur is None:
            return
        rating = getattr(page, "rating", None)
        if rating is not None and rating.lineEdit().isModified():
            rating.lineEdit().setModified(False)
            rating.interpretText()
        for key, widget in list(page.ed.items()):
            if isinstance(widget, QLineEdit) and not widget.isReadOnly() and widget.isModified():
                widget.setModified(False)
                page.edited(key)
            elif isinstance(widget, QSpinBox) and widget.lineEdit().isModified():
                widget.lineEdit().setModified(False)
                widget.interpretText()
            elif key == "Nationality" and isinstance(widget, QComboBox) and widget.lineEdit().isModified():
                widget.lineEdit().setModified(False)
                index = widget.findText(widget.currentText(), Qt.MatchFixedString)
                if index >= 0:
                    widget.setCurrentIndex(index)
                else:
                    widget.setEditText(widget.itemText(widget.currentIndex()))
    finally:
        page._committing = False


class Players(BuilderPage):
    title = "Players"
    hint = ("The squad of a club: names, shirt numbers, the starting eleven (the first eleven by squad "
            "order), positions, abilities and skills. Works for the new clubs of your world and for the "
            "game's clubs; the changes are written into your world when you Build. Players can move to "
            "another club (Transfer to), and a national team calls up whom you pick.")

    def __init__(self, app):
        super().__init__(app)
        self.club = None               # recipe key: "<tid>" or "<league>/<k>"
        self.rows = []                 # the club's players as they are, before changes
        self.cur = None                # key of the player in the inspector
        self._filling = False
        self.league_choices = {}
        self.league_countries = None
        self.club_countries = None
        settings = getattr(app, "settings", None)
        self.preferences = settings if isinstance(settings, dict) else {}
        selection = self.preferences.get("players_selection")
        self._pending_selection = selection if isinstance(selection, dict) else None
        sizes = self.preferences.get("players_split", [500, 500])
        self.panel_sizes = sizes if isinstance(sizes, list) and len(sizes) == 2 and all(
            isinstance(size, int) and size > 0 for size in sizes) else [500, 500]
        self._expanded = False
        self._orphan_club = None
        self._club_crest_key = None
        self._portrait_key = None
        self._club_choices = {}
        self.portrait_timer = QTimer(self)
        self.portrait_timer.setInterval(150)
        self.portrait_timer.setSingleShot(True)
        self.portrait_timer.timeout.connect(self.load_player_portrait)
        self.b_best = self.action("Best eleven", self.best_eleven, tip="Put the strongest player for each place of the "
                                  "club's formation at the top of the squad order")
        self.b_more = self.more([("Squad level...", self.squad_level, "Raise or lower every ability of the whole squad"),
                   ("Import a squad from a table...", self.import_table,
                    "Any CSV of players -- typed by hand, off a website, from Football Manager or an EA FC "
                    "database -- becomes this club's squad"),
                   None,
                   ("Import CSV...", self.import_csv),
                   ("Export CSV...", self.export_csv),
                   ("Export all players (CSV)...", self.export_world,
                    "Every player of the world in the game, at every club and without one, in one table "
                    "for Excel: ids, clubs, leagues"),
                   None,
                   ("Import transfers...", self.import_transfers,
                    "A CSV of transfers (player, to, and from if two players share a name) moves every "
                    "player of it to his new club at Build"),
                   None, ("Undo all changes of this club", self.undo_club, None)])
        self.actions.removeWidget(self.b_best)
        self.actions.removeWidget(self.b_more)

        pick = QHBoxLayout()
        pick.addWidget(QLabel(_("League")))
        self.lg = LeaguePicker()
        self.lg.setMinimumWidth(170)       # 0.2.4: the row fits the window's usual 1080 width
        self.lg.currentIndexChanged.connect(self.league_picked)
        pick.addLayout(self.lg.navigation_layout())
        pick.addWidget(QLabel(_("Club")))
        self.cl = ClubPicker()
        self.picker_crests = ClubCrests(self)
        self.cl.panel.model.crests = self.picker_crests
        self.cl.setMinimumWidth(150)
        self.cl.currentIndexChanged.connect(self.club_selected)
        pick.addLayout(self.cl.navigation_layout())
        pick.addWidget(QLabel(_("Club ID")))
        self.club_id = QLineEdit()
        self.club_id.setFixedWidth(90)
        self.club_id.editingFinished.connect(self.set_club_id)
        pick.addWidget(self.club_id)
        self.copy_club_id = self.id_copy_button("Copy Team ID")
        pick.addWidget(self.copy_club_id)
        self.find = QPushButton(_("Find a club in the world..."))
        self.find.clicked.connect(self.find_club)
        pick.addWidget(self.find)
        pick.addStretch(1)
        self.outer.addLayout(pick)

        self.split = QSplitter(Qt.Horizontal)
        self.split.setChildrenCollapsible(False)
        self.left = QWidget()
        lv = QVBoxLayout(self.left)
        lv.setContentsMargins(0, 0, 6, 0)
        lv.setSpacing(5)
        lv.addWidget(self.club_context_box())
        self.squad_search = QLineEdit()
        self.squad_search.setPlaceholderText(_("Find a player or ID..."))
        self.squad_search.setAccessibleName(_("Find a player or ID..."))
        self.squad_search.setClearButtonEnabled(True)
        self.squad_search.textChanged.connect(self.filter_squad)
        self.position_filter = QComboBox()
        self.position_filter.setAccessibleName(_("Position"))
        self.position_filter.addItem(_("All positions"), "")
        for position in E.POSITIONS:
            self.position_filter.addItem(position, position)
        self.position_filter.currentIndexChanged.connect(self.filter_squad)
        self.modified_filter = QCheckBox(_("Modified only"))
        self.modified_filter.toggled.connect(self.filter_squad)
        lv.addWidget(row(self.squad_search, self.position_filter, self.modified_filter, stretch=False))
        self.selected_refs = set()
        self.bulk_editor = None
        self._attributes_recipe = self.attribute_clipboard = None
        self._updating_squad = False
        self._copy_entries = {}
        self.tree = SquadTree()
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        headers = [_("Order"), _("No."), _("Name"), _("Pos"), _("Age"), _("Rating"),
                   _("Foot"), _("Changed"), _("Player ID")]
        self.tree.setHeaderLabels(headers)
        for column, label in enumerate(headers):
            self.tree.headerItem().setToolTip(column, label)
        # Reserve room for Name when Qt's sort indicator increases section size hints.
        self.tree.header().setProperty("_fit", True)
        self.tree.header().setStretchLastSection(False)
        self.tree.header().setStyleSheet("QHeaderView::section { padding: 6px 3px; }")
        # PR #175 review: a translated name is wider than the English one ("Edad", "Idade" in 34 px):
        # a column is at least as wide as its name in the header's font
        hh = self.tree.header()
        margin = 2 * hh.style().pixelMetric(QStyle.PM_HeaderMargin, None, hh)
        for c, w in enumerate((56, 32, 125, 46, 34, 45, 38, 63, 66)):
            self.tree.setColumnWidth(c, max(w, hh.fontMetrics().horizontalAdvance(headers[c]) + margin))
        self.tree.header().setSectionResizeMode(2, QHeaderView.Stretch)
        self.tree.sortByColumn(0, Qt.AscendingOrder)
        self.tree.setSortingEnabled(True)
        self.tree.itemSelectionChanged.connect(self.selection_changed)
        self.tree.setDragEnabled(True)                  # a player dragged onto the pitch
        self.tree.setDragDropMode(QAbstractItemView.DragOnly)
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.copy_player_id)
        self.tree.setMinimumHeight(100)
        lv.addWidget(self.tree, 1)
        self.selection_hint = hint(_("Ctrl+Click to toggle · Shift+Click for a range · Ctrl+A selects visible players"))
        lv.addWidget(self.selection_hint)
        self.selection_label = hint("")
        review = QPushButton(_("Review selected"))
        review.clicked.connect(self.review_squad_selection)
        clear = QPushButton(_("Clear selection"))
        clear.clicked.connect(self.tree.clearSelection)
        self.bulk_button = QPushButton(_("Bulk edit"))
        self.bulk_button.setObjectName("primary")
        self.bulk_button.clicked.connect(self.open_bulk)
        for button in (review, clear):
            button.setObjectName("rowbtn")
        self.selection_controls = row(self.selection_label, review, clear, self.bulk_button, stretch=False)
        self.selection_controls.hide()
        lv.addWidget(self.selection_controls)
        self.b_add = QPushButton(_("Add player"))
        self.b_add.clicked.connect(self.add_player)
        self.b_add.setToolTip(_("A copy of the selected player joins the end of the squad"))
        self.b_remove = QPushButton(_("Remove from club"))
        self.b_remove.clicked.connect(self.remove_player)
        self.b_up = QPushButton(_("Order up"))
        self.b_up.clicked.connect(lambda: self.shift(-1))
        self.b_down = QPushButton(_("Order down"))
        self.b_down.clicked.connect(lambda: self.shift(1))
        self.b_sign = QPushButton(_("Sign players..."))
        self.b_sign.clicked.connect(self.sign_players)
        self.b_transfer = QPushButton(_("Transfer to..."))
        self.b_transfer.setToolTip(_("Move the selected players to another club while keeping their national call-ups."))
        self.b_transfer.clicked.connect(self.transfer)
        self.squad_actions = AdaptiveGrid(
            (self.b_up, self.b_down, self.b_add, self.b_remove, self.b_sign, self.b_transfer,
             self.b_best, self.b_more), 110, max_columns=4)
        lv.addWidget(self.squad_actions)

        right = QWidget()
        right.setMinimumWidth(300)
        rv = QVBoxLayout(right)
        rv.setContentsMargins(6, 0, 0, 0)
        rv.setSpacing(5)
        self.workspace_tabs = QTabBar()
        self.workspace_tabs.setExpanding(False)
        self.workspace_tabs.setDrawBase(False)
        self.workspace_tabs.setUsesScrollButtons(False)
        self.workspace_tabs.setElideMode(Qt.ElideNone)
        self.workspace_tabs.addTab(_("Player Editor"))
        self.workspace_tabs.addTab(_("Formation"))
        self.workspace_tabs.currentChanged.connect(self.set_workspace_mode)
        self.expand_editor = QPushButton(_("Expand editor"))
        self.expand_editor.clicked.connect(self.toggle_editor)
        rv.addWidget(row(self.workspace_tabs, "stretch", self.expand_editor, stretch=False))
        self.workspace = QStackedWidget()
        self.workspace.addWidget(self._inspector())
        formation_page = QWidget()
        formation_layout = QVBoxLayout(formation_page)
        formation_layout.setContentsMargins(0, 0, 0, 0)
        self.foot = hint("")
        self.pitch = Pitch()
        self.pitch.setMinimumHeight(185)
        self.pitch.setToolTip(_("The first eleven in the club's formation. Drag a player from the list onto "
                                "a place, or drag one place onto another to swap the two players."))
        self.pitch.setDraggable(True)
        self.pitch.picked.connect(self.pick_place)
        self.pitch.dropped.connect(self.put_at)
        self.pitch.swapped.connect(self.swap_places)
        formation_layout.addWidget(self.pitch, 1)
        self.formation_empty = hint(_("Formation editing is available for added clubs."))
        self.formation_empty.setAlignment(Qt.AlignCenter)
        formation_layout.addWidget(self.formation_empty, 1)
        formation_layout.addWidget(self.foot)
        self.workspace.addWidget(formation_page)
        rv.addWidget(self.workspace, 1)
        self.split.addWidget(self.left)
        self.split.addWidget(right)
        self.split.setStretchFactor(0, 1)
        self.split.setStretchFactor(1, 1)
        self.split.setSizes(self.panel_sizes)
        self.split_save = QTimer(self)
        self.split_save.setSingleShot(True)
        self.split_save.setInterval(250)
        self.split_save.timeout.connect(self.save_preferences)
        self.split.splitterMoved.connect(self.split_moved)
        self.outer.addWidget(self.split, 1)
        self.set_workspace_mode(1 if self.preferences.get("players_workspace") == "formation" else 0, save=False)
        self.selection_changed()
        self.project.changed.connect(self.recipe_changed)

    def heightForWidth(self, width):
        # UI test 15.11.2026 (beta 4f, 1920x1080 maximized): Save under the inspector showed only
        # after scrolling the page. The hints wrap, so the page's scroll area asks height-for-width,
        # and the layout's answer is the preferred height -- the whole Basics form and the pitch.
        # Only the minimum belongs here: the tabs and the pitch scroll inside (as on the Cups page).
        return self.outer.minimumHeightForWidth(width)

    def save_preferences(self):
        if save := getattr(self.app, "save_settings", None):
            save()

    def preference(self, key, value, *, delayed=False):
        if self.preferences.get(key) != value:
            self.preferences[key] = value
            if delayed:
                self.split_save.start()
            else:
                self.save_preferences()

    def split_moved(self, *_args):
        if not self._expanded:
            left, right = self.split.sizes()
            if left and right:
                left_ratio = round(1000 * left / (left + right))
                self.panel_sizes = [left_ratio, 1000 - left_ratio]
                self.preference("players_split", self.panel_sizes, delayed=True)

    def set_workspace_mode(self, index, *, save=True):
        if save:
            commit_player_fields(self)
        if index == 1:
            self.close_bulk()
            if self._expanded:
                self.toggle_editor()
        self.workspace.setCurrentIndex(2 if index == 0 and self.bulk_editor is not None else index)
        with QSignalBlocker(self.workspace_tabs):
            self.workspace_tabs.setCurrentIndex(index)
        self.expand_editor.setVisible(index == 0)
        if index == 1:
            self.draw_pitch()
        elif self.cur is not None and (current := self.current_view()):
            self._portrait_key = None
            self.update_player_header(current[0], current[1], current[2])
        if save:
            self.preference("players_workspace", "formation" if index else "editor")

    def toggle_editor(self):
        commit_player_fields(self)
        if not self._expanded:
            self.split_moved()
        self._expanded = not self._expanded
        self.left.setVisible(not self._expanded)
        if not self._expanded:
            self.split.setSizes(self.panel_sizes)
        self.basics_content.setMaximumWidth(960 if self._expanded else 16777215)
        self.basic_info_heading.setVisible(not self._expanded)
        available_width = self.split.widget(1).width() - 22  # workspace and Basics body margins
        if self._expanded:
            available_width = min(960, self.split.width() - 22)
        self.basic_general_grid.set_column_limit(4 if self._expanded else 3, width=available_width)
        self.basic_info_grid.set_expanded(self._expanded, available_width)
        self.basic_art_grid.set_column_limit(2 if self._expanded else 1, width=available_width)
        self.positions_grid.set_column_limit(2 if self._expanded else 1)
        self.ability_grid.set_column_limit(5 if self._expanded else 3)
        self.skill_grid.set_column_limit(len(SKILLS) if self._expanded else 3,
                                         preferred_width=140 if self._expanded else 200, fit_all=self._expanded)
        if self.bulk_editor is not None:
            self.bulk_editor.set_expanded(self._expanded)
        self.expand_editor.setText(_("Restore split") if self._expanded else _("Expand editor"))
        self.resize_position_pitch()

    def eventFilter(self, watched, event):
        if (event.type() == QEvent.Resize and hasattr(self, "positions_scroll")
                and watched is self.positions_scroll.viewport()):
            self.resize_position_pitch()
        return super().eventFilter(watched, event)

    def resize_position_pitch(self):
        viewport = self.positions_scroll.viewport()
        width = viewport.width() - 16
        if self._expanded and width >= 666:
            width = (width - 6) // 2
        height = min(420, viewport.height() - 12, int((width - 16) / 1.75) + 16)
        self.position_pitch.setFixedHeight(max(205, height) if self._expanded else 205)

    def club_context_box(self):
        self.club_crest = self.picture_label(36)
        self.club_crest.setAccessibleName(_("Crest"))
        self.club_title = QLabel()
        self.club_title.setTextFormat(Qt.PlainText)
        self.club_title.setWordWrap(True)
        self.club_title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        font = self.club_title.font()
        font.setBold(True)
        self.club_title.setFont(font)
        self.club_summary = hint("")
        self.club_summary.setTextFormat(Qt.PlainText)
        identity = QVBoxLayout()
        identity.setSpacing(2)
        identity.addWidget(self.club_title)
        identity.addWidget(self.club_summary)
        self.b_edit_club = QPushButton(_("Edit club"))
        self.b_edit_club.clicked.connect(self.edit_club)
        box = QWidget()
        layout = QHBoxLayout(box)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.club_crest, 0, Qt.AlignTop)
        layout.addLayout(identity, 1)
        layout.addWidget(self.b_edit_club, 0, Qt.AlignTop)
        return box

    @staticmethod
    def picture_label(size):
        label = QLabel()
        label.setObjectName("picview")
        label.setAlignment(Qt.AlignCenter)
        label.setFixedSize(size, size)
        return label

    # ---- the inspector ----
    def _inspector(self):
        w = QWidget()
        v = QVBoxLayout(w)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(5)
        self.player_portrait = self.picture_label(49)
        self.player_portrait.setAccessibleName(_("Portrait"))
        self.i_title = QLabel("")
        self.i_title.setTextFormat(Qt.PlainText)
        self.i_title.setWordWrap(True)
        self.i_title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.i_title.setObjectName("bigtitle")
        self.i_sub = hint("")
        self.i_sub.setTextFormat(Qt.PlainText)
        self.i_rating = QLabel("")
        self.i_rating.setToolTip(_("Rating"))
        self.i_rating.setObjectName("cardvalue")
        identity = QVBoxLayout()
        identity.setSpacing(2)
        identity.addWidget(self.i_title)
        identity.addWidget(self.i_sub)
        header = QHBoxLayout()
        header.addWidget(self.player_portrait, 0, Qt.AlignTop)
        header.addLayout(identity, 1)
        header.addWidget(self.i_rating, 0, Qt.AlignTop)
        v.addLayout(header)
        self.ed = {}                   # field -> widget
        self.lab = {}                  # field -> its label (turns accent when changed)
        tabs = QTabWidget()
        self.tabs = tabs
        tabs.addTab(self._scroll(self._basics()), _("Basics"))
        self.positions_scroll = self._scroll(self._positions())
        self.positions_scroll.viewport().installEventFilter(self)
        tabs.addTab(self.positions_scroll, _("Positions"))
        tabs.addTab(self._scroll(self._abilities()), _("Abilities"))
        tabs.addTab(self._skills(), _("Skills"))
        v.addWidget(tabs, 1)
        self.change_legend = hint(_("Blue text indicates modified fields."))
        self.change_legend.setStyleSheet("color: " + theme.ACCENT)
        self.change_legend.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.b_save = QPushButton(_("Save"))
        self.b_save.setToolTip(_("Keep what you changed for this player now. The game shows it after Build."))
        self.b_save.clicked.connect(self.save_player)
        self.b_undo = QPushButton(_("Undo changes to this player"))
        self.b_undo.clicked.connect(self.undo_player)
        actions = row(self.b_save, self.b_undo, self.change_legend, stretch=False)
        actions.layout().setStretch(2, 1)
        v.addWidget(actions)
        return w

    @staticmethod
    def tab_body():
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(5)
        return body, layout

    @staticmethod
    def id_copy_button(action):
        button = QPushButton(_("Copy"))
        button.setObjectName("rowbtn")
        button.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        button.setToolTip(_(action))
        button.setAccessibleName(_(action))
        button.setEnabled(False)
        button.clicked.connect(lambda: copy_id(button.property("copyId"), button))
        return button

    @staticmethod
    def set_copy_id(button, value, limit):
        value = str(value or "")
        valid = value.isascii() and value.isdecimal() and 0 < int(value) <= limit
        button.setProperty("copyId", value if valid else "")
        button.setEnabled(valid)

    def labelled_field(self, key, widget, title, accessory=None):
        cell = QWidget()
        layout = QVBoxLayout(cell)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(2)
        if key is None:
            label = QLabel(_(title))
            label.setWordWrap(True)
            layout.addWidget(label)
            layout.addWidget(widget)
        else:
            self._add(layout, key, widget, title, accessory)
        return cell

    def _basics(self):
        basic, shell = self.tab_body()
        # Ask the scroll area to re-evaluate the content size on the first layout change.
        shell.setSizeConstraint(QLayout.SetMinAndMaxSize)
        self.basics_content, layout = self.tab_body()
        layout.setContentsMargins(0, 0, 0, 0)
        shell.addWidget(self.basics_content)
        shell.addStretch(1)
        layout.addWidget(section("General"))
        name = QLineEdit()
        name.setMaximumWidth(360)
        id_field = QLineEdit()
        id_field.setMaximumWidth(126)
        self.copy_basics_id = self.id_copy_button("Copy Player ID")
        self.basic_general_grid = AdaptiveGrid((
            self.labelled_field("name", name, "Name"),
            self.labelled_field("id", id_field, "Player ID", self.copy_basics_id),
            self.labelled_field("shirt", self._spin(1, 99), "Shirt number"),
            self.labelled_field("order", self._spin(0, 63), "Squad order"),
        ), 155)
        layout.addWidget(self.basic_general_grid)

        self.basic_info_heading = section("Player information")
        layout.addWidget(self.basic_info_heading)
        pos = QComboBox()
        pos.addItems(E.POSITIONS)
        pos.setMaximumWidth(104)
        self.rating = self._spin(40, 99)
        self.rating.setToolTip(_("The rating of the list, made of the abilities the position leans on. "
                                 "Changing it moves every ability by the same amount."))
        self.rating.valueChanged.connect(self.set_rating)
        nat = QComboBox()
        nat.setEditable(True)
        nat.setInsertPolicy(QComboBox.NoInsert)
        nat.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        nat.setMinimumContentsLength(12)
        nat.setMaximumWidth(250)
        nat.lineEdit().editingFinished.connect(lambda: commit_player_fields(self))
        foot = QComboBox()
        for direction in ("Right", "Left"):
            foot.addItem(_(direction), direction)
        foot.setMaximumWidth(104)
        fields = [self.labelled_field("Registered Position", pos, "Position"),
                  self.labelled_field(None, self.rating, "Rating"),
                  self.labelled_field("Nationality", nat, "Nationality")]
        for n in ("Age", "Height (cm)", "Weight (kg)"):
            fields.append(self.labelled_field(n, self._spin(*E.LIMITS[n]), n))
        fields.append(self.labelled_field("Stronger Foot", foot, "Stronger foot"))
        for n in ("Weak Foot Usage", "Weak Foot Accuracy", "Form", "Injury Resistance", "Playing Style"):
            fields.append(self.labelled_field(n, self._spin(*E.LIMITS[n]), n))
        self.ed["Playing Style"].setToolTip(_("Playing style is the game's number: copy it from a player with that style "
                                             "(Export CSV shows it). The CSV keeps the country's number for nationality."))
        nat.setToolTip(self.ed["Playing Style"].toolTip())
        order = ("Registered Position", "Rating", "Nationality", "Age", "Height (cm)", "Weight (kg)",
                 "Stronger Foot", "Weak Foot Usage", "Weak Foot Accuracy", "Form", "Injury Resistance", "Playing Style")
        groups = [(title, tuple(order.index(key) for key in keys)) for title, keys in PLAYER_INFO_GROUPS]
        self.basic_info_grid = BasicInfoGrid(fields, groups)
        layout.addWidget(self.basic_info_grid)

        layout.addWidget(section("Appearance"))
        face_card, face_layout = self.tab_body()
        face_layout.setContentsMargins(0, 0, 0, 0)
        face_layout.setSpacing(3)
        portrait_card, portrait_layout = self.tab_body()
        portrait_layout.setContentsMargins(0, 0, 0, 0)
        portrait_layout.setSpacing(3)
        face = QLineEdit()
        face.setReadOnly(True)
        face.setPlaceholderText(_("the game's face"))
        pick_face = QPushButton(_("Choose..."))
        pick_face.setToolTip(_("A face folder: the one with #Win\\face.fpk in it, or a face mod holding one face"))
        pick_face.clicked.connect(self.choose_face)
        no_face = QPushButton(_("Clear"))
        no_face.clicked.connect(lambda: self.set_face(""))
        lab = QLabel(_("Face"))
        face_layout.addWidget(lab)
        face_layout.addWidget(row(face, pick_face, no_face, stretch=False))
        self.ed["face"], self.lab["face"] = face, lab
        self.face_note = hint("")
        face_layout.addWidget(self.face_note)
        portrait = QLineEdit()
        portrait.setReadOnly(True)
        portrait.setPlaceholderText(_("the face's own, or the game's"))
        pick_portrait = QPushButton(_("Choose..."))
        pick_portrait.setToolTip(_("A picture of the player (PNG or JPG): his small portrait in the squad lists, "
                                   "made 180 x 180 at Build. It wins over a face folder's own portrait."))
        pick_portrait.clicked.connect(self.choose_portrait)
        no_portrait = QPushButton(_("Clear"))
        no_portrait.clicked.connect(lambda: self.set_portrait(""))
        lab = QLabel(_("Portrait"))
        portrait_layout.addWidget(lab)
        portrait_layout.addWidget(row(portrait, pick_portrait, no_portrait, stretch=False))
        self.ed["portrait"], self.lab["portrait"] = portrait, lab
        self.basic_art_grid = AdaptiveGrid((face_card, portrait_card), 325, max_columns=1)
        layout.addWidget(self.basic_art_grid)
        layout.addStretch(1)
        return basic

    def _positions(self):
        body, layout = self.tab_body()
        self.position_pitch = Pitch()
        self.position_pitch.setFixedHeight(205)
        controls, column = self.tab_body()
        column.setContentsMargins(0, 0, 0, 0)
        column.addWidget(hint(_("A = natural position, B = can play there, - = not at all.")))
        fields = []
        for position in E.POSITIONS:
            combo = QComboBox()
            combo.addItems(RATING)
            fields.append(self.labelled_field(position, combo, position))
        column.addWidget(AdaptiveGrid(fields, 78, max_columns=5))
        self.positions_grid = AdaptiveGrid((self.position_pitch, controls), 330, max_columns=1)
        layout.addWidget(self.positions_grid)
        layout.addStretch(1)
        return body

    def _abilities(self):
        body, layout = self.tab_body()
        cards = []
        for title, keys in ABILITIES:
            card, rows = self.tab_body()
            rows.setContentsMargins(0, 0, 4, 0)
            rows.addWidget(ability_heading(title))
            form = QGridLayout()
            form.setHorizontalSpacing(8)
            form.setVerticalSpacing(3)
            form.setColumnStretch(0, 1)
            rows.addLayout(form)
            for name in keys:
                spin = self._spin(40, 99)
                spin.setAlignment(Qt.AlignRight)
                self._add(form, name, spin, name)
                spin.valueChanged.connect(lambda value, w=spin: self.colour_rating(w, value))
                self.colour_rating(spin, spin.value())
            cards.append(card)
        self.ability_grid = AdaptiveGrid(cards, 181)
        layout.addWidget(self.ability_grid)
        layout.addStretch(1)
        return body

    def _skills(self):
        body, layout = self.tab_body()
        self.skill_count = hint("")
        self.selected_skills = QCheckBox(_("Show selected only"))
        self.selected_skills.toggled.connect(self.update_skills)
        layout.addWidget(row(self.skill_count, "stretch", self.selected_skills, stretch=False))
        content, rows = self.tab_body()
        cards = []
        self.skill_groups = []
        for title, fields in SKILLS:
            card, column = self.tab_body()
            column.setContentsMargins(0, 0, 0, 0)
            column.setSpacing(2)
            column.addWidget(section(title))
            keys = fields.split("|")
            for name in keys:
                check = QCheckBox(_(name).replace("&", "&&"))
                column.addWidget(check)
                self.ed[name], self.lab[name] = check, check
                check.toggled.connect(lambda _on, key=name: self.edited(key))
            cards.append(card)
            self.skill_groups.append((card, keys))
        self.skill_grid = AdaptiveGrid(cards, 200)
        rows.addWidget(self.skill_grid)
        rows.addStretch(1)
        layout.addWidget(self._scroll(content), 1)
        self.update_skills()
        return body

    def update_skills(self, *_args):
        selected = self.selected_skills.isChecked()
        total = 0
        visible = []
        for card, keys in self.skill_groups:
            checked = [key for key in keys if self.ed[key].isChecked()]
            total += len(checked)
            card.setVisible(not selected or bool(checked))
            if not selected or checked:
                visible.append(card)
            for key in keys:
                self.ed[key].setVisible(not selected or key in checked)
        self.skill_grid.set_active(visible)
        self.skill_count.setText(_("%d selected skills") % total)

    def update_familiarity(self):
        levels = [max(0, self.ed[pos].currentIndex()) for pos in E.POSITIONS]
        colours = {i: ("#A5AEB7", "#E7BE73", "#8CC9A3")[level] for i, level in enumerate(levels)}
        markers = {i: RATING[level] for i, level in enumerate(levels)}
        label_colours = {i: position_colour(pos) for i, pos in enumerate(E.POSITIONS)}
        self.position_pitch.show_places(POSITION_PLACES, colours=colours, markers=markers, label_colours=label_colours)

    @staticmethod
    def colour_rating(widget, value):
        colour = rating_colour(value)
        if isinstance(widget, QSpinBox):
            style = "QSpinBox:enabled, QSpinBox QLineEdit:enabled { color: %s; }" % colour
        else:
            style = "color: %s;" % colour
        if widget.styleSheet() != style:
            widget.setStyleSheet(style)

    def _spin(self, lo, hi):
        s = QSpinBox()
        s.setRange(lo, hi)
        s.setFixedWidth(66)
        return s

    def _scroll(self, w):
        s = QScrollArea()
        s.setWidgetResizable(True)
        s.setFrameShape(QScrollArea.NoFrame)
        s.setWidget(w)
        return s

    def _add(self, form, key, widget, label, accessory=None):
        lab = QLabel(_(label))
        lab.setWordWrap(True)
        lab.setBuddy(widget)
        if isinstance(form, QGridLayout):
            index = form.rowCount() if form.count() else 0
            form.addWidget(lab, index, 0)
            form.addWidget(widget, index, 1)
        elif isinstance(form, QFormLayout):
            form.addRow(lab, widget)
        else:
            form.addWidget(lab)
            if accessory is None:
                form.addWidget(widget)
            else:
                form.addWidget(row(widget, accessory, "stretch", stretch=False))
        self.ed[key], self.lab[key] = widget, lab
        if isinstance(widget, QLineEdit):
            widget.editingFinished.connect(lambda: commit_player_fields(self))
        elif isinstance(widget, QSpinBox):
            widget.valueChanged.connect(lambda _v, k=key: self.edited(k))
        elif isinstance(widget, QComboBox):
            widget.currentIndexChanged.connect(lambda _i, k=key: self.edited(k))

    def _get(self, key):
        w = self.ed[key]
        if isinstance(w, QLineEdit):
            return w.text().strip()
        if isinstance(w, QSpinBox):
            return str(w.value())
        if isinstance(w, QCheckBox):
            return "1" if w.isChecked() else "0"
        if key in E.POSITIONS:
            return str(w.currentIndex())
        if key == "Nationality":
            i = w.findText(w.currentText())     # typed text counts only when it names a country
            return str(w.itemData(i if i >= 0 else w.currentIndex()))
        return w.currentData() if key == "Stronger Foot" else w.currentText()

    def _set(self, key, val):
        w = self.ed[key]
        val = "" if val is None else str(val)
        if isinstance(w, QLineEdit):
            w.setText(val)
        elif isinstance(w, QSpinBox):
            w.setValue(int(val) if val.lstrip("-").isdigit() else w.minimum())
        elif isinstance(w, QCheckBox):
            w.setChecked(val == "1")
        elif key in E.POSITIONS:
            w.setCurrentIndex(int(val) if val.isdigit() else 0)
        elif key == "Nationality":
            self.fill_countries()
            i = w.findData(int(val)) if val.isdigit() else -1
            if i < 0 and val.isdigit():           # a number the table does not name: keep it
                w.addItem("%s (%s)" % (_("unknown country"), val), int(val))
                i = w.count() - 1
            w.setCurrentIndex(max(0, i))
        else:
            if key == "Stronger Foot":
                try:
                    val = E.show(key, E.parse(key, val))
                except ValueError:
                    pass
                i = w.findData(val)
            else:
                i = w.findText(val)
            w.setCurrentIndex(max(0, i))

    def fill_countries(self):
        w = self.ed["Nationality"]
        base = self.project.base
        if getattr(self, "_countries_base", None) == base:
            return
        self._countries_base = base
        try:
            self._country_choices = [(fid, name) for name, fid in B.country_ids(base)] if base else []
        except (OSError, ValueError, SystemExit):
            self._country_choices = []
        with QSignalBlocker(w):
            w.clear()
            for fid, name in self._country_choices:
                w.addItem(name, fid)

    # ---- which club ----
    stale = False       # the recipe changed while the page was hidden (#44)

    def shown(self):
        if self.need_tables():
            return
        self.say("")
        if self.lg.count() == 0 or self.stale:
            self.fill_leagues()

    def refresh(self):
        # B332 (snellejelle_2 05.11.2026, errors.log of 0.3.0): with no game tables (a switch between
        # FL26 and FL27, or before they are unpacked) the squad came from nowhere and a club with
        # players who join it crashed the page ('NoneType' object has no attribute 'row' in
        # joiner_row); now the banner says so and the clubs show what the recipe has
        self.need_tables()
        self.fill_leagues()

    def recipe_changed(self):
        if self._attributes_recipe is not self.project.recipe:
            self._attributes_recipe = self.attribute_clipboard = None
        if self._updating_squad:
            return
        if self.isVisible():
            self.fill_leagues()
        else:
            # a recipe opened or a league added elsewhere: fill the lists again on the next visit
            self.stale = True

    def fill_leagues(self):
        commit_player_fields(self)
        P_ = self.project
        self.stale = False
        if self.league_countries is None or self.league_countries[:2] != (P_.base, id(P_.game_lgs)):
            try:
                countries = B.game_league_countries(P_.base, P_.game_lgs) if P_.base else {}
            except (OSError, ValueError, SystemExit):
                countries = {}
            self.league_countries = (P_.base, id(P_.game_lgs), countries)
        countries = self.league_countries[2]
        order = LeagueOrder(P_)
        choices = recipe_league_choices(P_, lambda name: ("new", name), order)
        league_edits = (P_.recipe.get("edits") or {}).get("leagues") or {}
        friendly = B.friendly_cids(P_.game_lgs)
        for rid, cid, name, _teams in P_.game_lgs:
            if cid in friendly:
                continue
            edit = league_edits.get(str(rid), {})
            name = edit.get("name", name)
            country = order.country(countries.get(rid, ""))
            continent = continent_code(P_.game_confeds.get(cid, 0))
            division = P_.parent_tiers.get(rid)
            choices.append(LeagueChoice(("game", rid), name, country,
                                        original=True, competition_id=cid, logo=edit.get("logo"),
                                        continent=continent, division=division,
                                        display_order=order.key(f"g{cid}", continent, country, division, name)))
        for gid, name, teams in P_.game_groups():   # the game's "Others" sections
            choices.append(LeagueChoice(("game", gid), "%s  (%d)" % (name, len(teams)),
                                        original=True, special=True, continent=0,
                                        display_order=order.key(f"x{gid}", 0, "", None, name)))
        self.league_choices = {choice.key: choice for choice in choices}
        previous = self.lg.currentData()
        saved = self._pending_selection or {}
        saved_league = saved.get("league")
        saved_league = tuple(saved_league) if isinstance(saved_league, (tuple, list)) and len(saved_league) == 2 else None
        preferred = saved_league or previous
        self.lg.set_choices(choices, preferred)
        current = self.league_choices.get(self.lg.currentData())
        selected = saved.get("club") if saved else self.club
        if selected is not None and not isinstance(selected, str):
            selected = None
        if current and preferred in current.former_keys and selected and not selected.isdigit():
            name, _, place = selected.rpartition("/")
            if name == preferred[1] and place.isdigit():
                selected = P.new_key(current.name, int(place))
        if saved.get("orphan") and selected and selected.isdigit() and int(selected) in P_.game_cl:
            self._orphan_club = selected
            self._pending_selection = None
        elif not saved.get("orphan") and current and (preferred == current.key or preferred in current.former_keys):
            self._pending_selection = None
        self.lg.set_flag_source(self.app.game, P_, choices)
        self.fill_clubs(selected)

    def new_names(self, L):
        names = list(L.get("club_names") or [])
        return [(names[k] if k < len(names) and names[k] else "%s %02d" % (L["name"], k + 1))
                for k in range(L.get("clubs", 0))]

    def game_name(self, tid):
        e = ((self.project.recipe.get("edits") or {}).get("clubs") or {}).get(str(tid), {})
        return e.get("name") or self.project.game_cl.get(tid, ("?", ""))[0]

    def league_picked(self, *_args):
        self._pending_selection = None
        self._orphan_club = None
        self.fill_clubs()

    def club_selected(self, *_args):
        self._pending_selection = None
        self.club_picked()

    def fill_clubs(self, selected=None):
        commit_player_fields(self)
        key = self.lg.currentData()
        league = self.league_choices.get(key)
        choices = []
        if self._orphan_club and int(self._orphan_club) in self.project.game_cl:
            choices = [self.original_club(int(self._orphan_club))]
        elif league is not None and key[0] == "new":
            L = self.project.league(key[1])
            if L:
                choices = self.added_league_clubs(L, league, self.built_club_leagues())
        elif league is not None:
            teams = next((t for r, c, n, t in self.project.game_lgs if r == key[1]), None)
            if teams is None:
                teams = next((t for g, n, t in self.project.game_groups() if g == key[1]), [])
            choices = [self.original_club(tid, league) for tid in teams if tid in self.project.game_cl]
        self.cl.set_choices(choices, selected if selected is not None else self.club)
        self._club_choices = {choice.key: choice for choice in choices}
        self.find.setEnabled(bool(self.league_choices or self.project.game_cl))
        self.club_picked()

    def original_club(self, tid, league=None, country=""):
        name, short = self.project.game_cl[tid]
        edit = ((self.project.recipe.get("edits") or {}).get("clubs") or {}).get(str(tid), {})
        return ClubChoice(str(tid), edit.get("name") or name, edit.get("abbr") or short, tid, True,
                          country or (league.country if league else ""), league.name if league else "",
                          league.key if league else None)

    def built_club_leagues(self):
        # Read IDs from an already loaded plan. Opening a picker must not load a world plan from disk.
        root = getattr(self.app.game, "livecpk_dir", None)
        world = self.project.recipe.get("world")
        if not root or not world:
            return {}
        held = filecache.json_kept(os.path.join(root, world, "leaguebuilder-plan.json"))
        if not held or not isinstance(held[0], dict):
            return {}
        return {league["name"]: league for league in (held[0].get("leagues") or [])
                if isinstance(league, dict) and "name" in league}

    def added_league_clubs(self, L, league, built, countries=None):
        countries = countries or {}
        placed = {int(entry.get("at", -1)): int(entry["id"]) for entry in L.get("game_clubs") or []}
        short = L.get("club_abbrs") or []
        pinned = L.get("club_ids") or []
        newlife = (L.get("newlife") or {}).get("clubs") or []
        newlife_ids = self.project.recipe.get("newlife_ids") or {}
        plan = next((built[n] for n in [L["name"], *reversed(L.get("built_as") or [])] if n in built), {})
        previous = built_team_ids(plan, L.get("club_names") or [], L["clubs"])
        choices = []
        for k, name in enumerate(self.new_names(L)):
            if k in placed:
                # A moved original keeps its real ID. Clubs absent in this game edition stay out.
                if placed[k] in self.project.game_cl:
                    choices.append(self.original_club(placed[k], league, countries.get(placed[k], "")))
                continue
            tid = pinned[k] if k < len(pinned) else None
            if not tid and k < len(newlife):
                tid = newlife_ids.get(str(newlife[k]))
            if not tid and k < len(previous):
                tid = previous[k]
            abbr = (short[k] or "") if k < len(short) else ""
            choices.append(ClubChoice(P.new_key(L["name"], k), name, abbr,
                                      tid, country=league.country, league=league.name, league_key=league.key))
        return choices

    def global_club_choices(self):
        P_ = self.project
        if self.club_countries is None or self.club_countries[0] != P_.base:
            try:
                names = {fid: name for name, fid in B.country_ids(P_.base)} if P_.base else {}
                countries = {tid: names.get(fid, "") for tid, fid in B.club_countries(P_.base).items()} if names else {}
            except (OSError, ValueError, SystemExit):
                countries = {}
            self.club_countries = (P_.base, countries)
        countries = self.club_countries[1]
        built = self.built_club_leagues()
        choices = []
        for L in P_.recipe["leagues"]:
            league = self.league_choices.get(("new", L["name"]))
            if league is not None:
                choices.extend(self.added_league_clubs(L, league, built, countries))
        memberships = {}
        for rid, _cid, _name, teams in P_.game_lgs:
            for tid in teams:
                memberships.setdefault(tid, []).append(("game", rid))
        for gid, _name, teams in P_.game_groups():
            for tid in teams:
                memberships.setdefault(tid, []).append(("game", gid))
        for tid, (name, _) in sorted(P_.game_cl.items(), key=lambda row: row[1][0].casefold()):
            for key in memberships.get(tid, [None]):
                choices.append(self.original_club(tid, self.league_choices.get(key), countries.get(tid, "")))
        return choices

    # ---- ids of the recipe's own ----
    def show_club_id(self):
        key = self.club
        self.club_id.blockSignals(True)
        if not key:
            self.club_id.setText("")
            self.club_id.setReadOnly(True)
        elif key.isdigit():
            self.club_id.setText(key)
            self.club_id.setReadOnly(True)
            self.club_id.setToolTip(_("The game's own clubs keep their ids: its kits, crests, faces and "
                                      "saves are keyed on them."))
        else:
            lg, _s, k = key.rpartition("/")
            L = self.project.league(lg) or {}
            ids = list(L.get("club_ids") or [])
            nl = list((L.get("newlife") or {}).get("clubs") or [])
            if int(k) < len(nl) and nl[int(k)]:
                self.club_id.setText(str(self.newlife_id(L, int(k)) or ""))
                self.club_id.setReadOnly(True)
                self.club_id.setPlaceholderText("")
                self.club_id.setToolTip(_("A NewLife club takes the world id Build gives it: its kits, crests "
                                          "and the Kit Server's map.txt are keyed on it."))
                self.club_id.blockSignals(False)
                self.set_copy_id(self.copy_club_id, self.club_id.text(), B.CLUB_ID_MAX)
                return
            self.club_id.setText(str(ids[int(k)]) if int(k) < len(ids) and ids[int(k)] else "")
            self.club_id.setReadOnly(False)
            self.club_id.setPlaceholderText(_("at Build"))
            self.club_id.setToolTip(_("Empty: Build gives the next free id. Or type the id a kit, crest or "
                                      "face pack was made for: %d to %d, one no other club has.")
                                    % (self.first_club_id(), B.CLUB_ID_MAX))
        self.club_id.blockSignals(False)
        self.set_copy_id(self.copy_club_id, self.club_id.text(), B.CLUB_ID_MAX)

    def newlife_id(self, L, k):
        """the world id plan() gives this league's NewLife club k (#90 / #88)"""
        if self.project.base is None:
            return None
        try:
            m, _free = B.newlife_tids(self.project.recipe.get("leagues") or [], self.project.base,
                                         self.project.recipe.get("newlife_ids"))
        except Exception:
            return None
        nl = list((L.get("newlife") or {}).get("clubs") or [])
        return m.get(int(nl[k])) if k < len(nl) and nl[k] else None

    def first_club_id(self):
        return max(t for t in self.project.game_cl if t < B.CLUB_ID_MAX) + 1 if self.project.game_cl else 71578

    def set_club_id(self):
        key = self.club
        if not key or key.isdigit() or self.club_id.isReadOnly():
            return
        self.club_id.setModified(False)
        lg, _s, k = key.rpartition("/")
        L = self.project.league(lg)
        if L is None:
            return
        text = self.club_id.text().strip()
        ids = list(L.get("club_ids") or [])
        ids += [""] * (int(k) + 1 - len(ids))
        if text == str(ids[int(k)] or ""):
            return
        if text:
            lo = self.first_club_id()
            used = {str(i) for M in self.project.recipe["leagues"] for n, i in enumerate(M.get("club_ids") or [])
                    if i and not (M is L and n == int(k))}
            bad = (_("a club id is a number") if not text.isdigit() else
                   _("%s is a club of the game") % text if int(text) in self.project.game_cl
                   or int(text) in self.project.game_nat or int(text) in self.project.game_other else
                   _("a new club's id is %d to %d") % (lo, B.CLUB_ID_MAX) if not lo <= int(text) <= B.CLUB_ID_MAX else
                   _("another new club has id %s") % text if text in used else None)
            if bad:
                self.say(bad, "err")
                self.show_club_id()
                return
        ids[int(k)] = int(text) if text else ""
        while ids and ids[-1] == "":
            ids.pop()
        if ids:
            L["club_ids"] = ids
        else:
            L.pop("club_ids", None)
        self.say(_("Club id %s: kits, crests and the squad of this club are made for it at Build.") % text
                 if text else "", "ok" if text else None)
        self.project.mark()
        self.set_copy_id(self.copy_club_id, text, B.CLUB_ID_MAX)

    def is_national(self, key=None):
        key = self.club if key is None else key
        return bool(key) and key.isdigit() and int(key) in set(self.project.game_nat)

    def ref_of(self, key):
        """the player of this squad's row `key` as a "join" list names him"""
        if key in (self.changes().get("join") or []):
            return key
        return key if self.club.isdigit() else "%s/%s" % (self.club, key)

    def moves(self):
        """{player ref: the club key he joins} for every club (not national team) that signs someone"""
        out = {}
        national = {str(tid) for tid in self.project.game_nat}
        for club, c in self.project.players().items():
            if club not in national:
                for ref in c.get("join") or []:
                    out[str(ref)] = club
        return out

    def club_label(self, key):
        if key.isdigit():
            return self.game_name(int(key))
        lg, _s, k = key.rpartition("/")
        L = self.project.league(lg)
        names = self.new_names(L) if L else []
        return names[int(k)] if L and k.isdigit() and int(k) < len(names) else key

    def game_player(self, key):
        """is `key` the id of a game player who is not in this club: one of another club, or one
        of no club (a free agent: he signs for this one)"""
        if not str(key).isdigit() or self.is_national() or self.project.squads() is None:
            return False
        try:
            self.project.squads().row(int(key))
        except KeyError:
            return False
        return self.home_of(str(key)) != self.club

    def home_of(self, ref):
        """the club key a player belongs to before any transfer (None: no club)"""
        src, n = P.split_ref(ref)
        if src is not None:
            return src
        sq = self.project.squads()                   # None: no game tables (B332)
        return next((str(t) for t in (sq.clubs_of.get(n, []) if sq else []) if not self.is_national(str(t))), None)

    def joiner_row(self, ref):
        """a player who joins this club, as the rows show him (before this club's changes)"""
        src, n = P.split_ref(ref)
        sq = self.project.squads()
        if src is None:
            try:
                if sq is None:                     # no game tables (B332): who he is is not known here
                    raise KeyError(n)
                r = sq.row(n)
            except KeyError:
                return {"player": ref, "name": "?"}
            r["from"] = ", ".join(self.game_name(t) for t in sq.clubs_of.get(n, [])) or _("no club")
            return r
        proto = sq.proto() if sq is not None else []
        r = dict(proto[n]) if n is not None and n < len(proto) else {}
        r.update(((self.project.players().get(src) or {}).get("edits") or {}).get(str(n), {}))
        r["player"] = ref
        r["from"] = self.club_label(src)
        return r

    def find_club(self):
        if self.stale or not self.lg.count():
            self.fill_leagues()
        dialog = ClubPickerDialog(self, self.global_club_choices(), selected=self.club)
        if dialog.exec():
            self.select_club(dialog.choice.key, dialog.choice.league_key)
        dialog.deleteLater()

    def show_club(self, key):
        """open a club by its recipe key (other pages call this)"""
        if self.project.base is None:
            return
        if not key.isdigit():
            lgname = key.rpartition("/")[0]
            data = ("new", lgname)
        else:
            tid = int(key)
            rid = next((r for r, c, n, t in self.project.game_lgs if tid in t), None)
            if rid is None:
                rid = next((g for g, n, t in self.project.game_groups() if tid in t), None)
            data = ("game", rid)
        if self.lg.count() == 0 or self.stale:
            self.fill_leagues()
        self.select_club(key, data)

    def select_club(self, key, league_key):
        commit_player_fields(self)
        self._pending_selection = None
        i = self.lg.findData(league_key)
        if i >= 0:
            self._orphan_club = None
            with QSignalBlocker(self.lg):
                self.lg.setCurrentIndex(i)
            self.lg.update_arrows()
            self.fill_clubs(key)
        elif key.isdigit() and int(key) in self.project.game_cl:   # a club in no league
            self._orphan_club = key
            self.fill_clubs(key)

    def club_picked(self):
        commit_player_fields(self)
        key = self.cl.currentData()
        if key != self.club or getattr(self, "_editor_recipe", None) is not self.project.recipe:
            self.cur = None
            self.selected_refs.clear()
            self._copy_entries.clear()
            self.close_bulk()
        self.club = key
        self._editor_recipe = self.project.recipe
        if key is not None and not self._pending_selection:
            league = self.lg.currentData()
            self.preference("players_selection", {"league": list(league) if league else None,
                                                  "club": key, "orphan": bool(self._orphan_club)})
        self.show_club_id()
        sq = self.project.squads()
        if not key or sq is None:
            self.rows = []
        elif key.isdigit():
            self.rows = sq.squad(int(key))
        else:
            self.rows = sq.proto()
        self.update_club_crest()
        self.fill_squad()

    def edit_club(self):
        commit_player_fields(self)
        if not self.club:
            return
        recipe = self.project.recipe
        league = self.league_choices.get(self.lg.currentData())
        context = {"country": league.country, "league": league.name} if league and not self._orphan_club else {}
        if self.club.isdigit():
            tid = int(self.club)
            if tid not in self.project.game_cl:
                return
            if league and league.original:
                context["division"] = self.project.parent_tiers.get(league.key[1])
            dialog, save = game_club_editor(self, tid, context)
        else:
            name, _, slot = self.club.rpartition("/")
            source = self.project.league(name)
            if not source or not slot.isdigit() or int(slot) >= source["clubs"]:
                return
            page = self.app.page("NewClubs")
            place = int(slot)
            team_id = self.club_id.text().strip()
            context.update(league=name, country=source.get("country"),
                           division=None if source.get("others") else tier_of(self.project, source.get("above")),
                           position=(place + 1, source["clubs"]), team_id=team_id or None,
                           fallback_name=self.cl.currentText())
            dialog, save = page.new_club_editor(source, place, context)
            dialog.setParent(self, dialog.windowFlags())
        if dialog.finish() and dialog.result and self.project.recipe is recipe and save():
            self.project.touch(separate_undo=True)
        dialog.deleteLater()

    def club_artwork(self, key):
        """Local crest or generated shield for a club referenced by an editor."""
        if key and key.isdigit():
            edits = ((self.project.recipe.get("edits") or {}).get("clubs") or {}).get(key, {})
            return edits.get("crest"), edits.get("kit")
        if key:
            name, _, place = key.rpartition("/")
            if place.isdigit():
                league = self.project.league(name) or {}
                k = int(place)
                crests, kits = league.get("club_crests") or [], league.get("club_kits") or []
                return (crests[k] if k < len(crests) else None, kits[k] if k < len(kits) else None)
        return None, None

    def club_crest_context(self):
        return getattr(self.project, "_gen", 0), id(self.project.recipe), self.project.recipe.get("world"), id(self.app.game)

    def club_crest_loader(self, choices):
        from .builder import built_plan, built_league_index, find_built_league, warm

        game = self.app.game
        world = self.project.recipe.get("world")
        requests = [(choice, self.club_artwork(choice.key),
                     self.project.league(choice.league) if not choice.original and not choice.team_id else None)
                    for choice in choices]

        def load(_progress):
            directory = world_dir(game, world) if hasattr(game, "ok") else ""
            index = None
            ids = {}
            artwork = {}
            for choice, (path, kit), league in requests:
                if path and os.path.isfile(path) or not path and kit:
                    artwork[choice.key] = path, kit
                    continue
                tid = choice.team_id
                if tid is None and league and directory:
                    if index is None:
                        index = built_league_index(built_plan(game, world))
                    name = league["name"]
                    if name not in ids:
                        ids[name] = built_team_ids(find_built_league(index, league),
                                                   league.get("club_names") or [], league["clubs"])
                    place = int(choice.key.rsplit("/", 1)[1])
                    tid = ids[name][place] if place < len(ids[name]) else None
                found = world_crest(directory, tid) or (gamecrest.crest(game, tid) if choice.original else None)
                artwork[choice.key] = found, None
            warm({path for path, _ in artwork.values() if path}, (24,))
            return artwork

        return load

    def update_club_crest(self):
        key = self.club
        path, kit = self.club_artwork(key)
        choice = self._club_choices.get(key)
        tid = int(key) if key and key.isdigit() else choice.team_id if choice else None
        game = self.app.game
        world = self.project.recipe.get("world")
        signature = (key, tid, path, kit, getattr(game, "folder", ""), world)
        if signature == self._club_crest_key:
            return
        self._club_crest_key = signature
        preview = pixmap(path, 34, kit)
        if preview:
            self.club_crest.setPixmap(preview)
        else:
            self.club_crest.clear()
        if not preview and tid is not None and getattr(game, "folder", ""):
            def ready(found):
                if isValid(self) and self._club_crest_key == signature and found:
                    photo = pixmap(found, 34)
                    if photo:
                        self.club_crest.setPixmap(photo)

            run_job(lambda _progress: world_crest(world_dir(game, world), tid)
                    or (gamecrest.crest(game, tid) if key.isdigit() else None),
                    ready, lambda _trace: None)

    # ---- the squad ----
    def changes(self, create=False):
        pl = self.project.players()
        if create:
            return pl.setdefault(self.club, {})
        return pl.get(self.club) or {}

    def view(self):
        """[(key, row as it will be, what changed)] in squad order, removed players last"""
        self.state = {}                # key -> text of the Changed column for a player who moves
        if not self.club:
            return []
        c = self.changes()
        ed = c.get("edits") or {}
        gone = set(c.get("remove") or [])
        out = []
        for r in self.rows:
            ch = ed.get(r["player"], {})
            m = dict(r)
            m.update(ch)
            out.append((r["player"], m, ch, r["player"] in gone))
        moves = {} if self.is_national() else self.moves()
        if moves:
            for i, (key, m, ch, g) in enumerate(out):
                dest = moves.get(self.ref_of(key))
                if dest and dest != self.club:
                    out[i] = (key, m, ch, True)
                    self.state[key] = _("to %s") % self.club_label(dest)
        base = self.next_order()
        for i, a in enumerate(c.get("add") or []):
            like = next((r for r in self.rows if r["player"] == str(a.get("like"))), self.rows[0] if self.rows else {})
            m = dict(like)
            m.update({"player": NEW + str(i), "order": str(base + i), "shirt": ""})
            m.update({k: v for k, v in a.items() if k != "like"})
            out.append((NEW + str(i), m, a, False))
        base += len(c.get("add") or [])
        for ref in c.get("join") or []:
            m = self.original(ref)
            self.state[ref] = (_("called up") if self.is_national() else _("from %s") % m.get("from", "?"))
            m = dict(m)
            ch = ed.get(ref, {})
            m.update(ch)
            out.append((ref, m, ch, False))
        # a player who comes with no shirt number gets the lowest free one at Build: show that one
        # (Risto 04.10.: the box showed 1, its lowest value, for every signing)
        taken = {str(m.get("shirt", "")).strip() for k, m, ch, g in out if not g}
        for k, m, ch, g in out:
            if not g and not str(m.get("shirt", "")).strip():
                keeper = str(m.get("Registered Position", "")).strip().upper() == "GK"
                free = [n for n in range(1, 100) if str(n) not in taken]
                good = [n for n in free if (n in E.KEEPER_SHIRTS) == keeper]     # Build's rule (jibibi 18.10.)
                pick = ([n for n in E.KEEPER_SHIRTS if n in good] if keeper else good) or free
                m["shirt"] = str(pick[0])
                taken.add(m["shirt"])
        if self.club and not self.club.isdigit() and not any("order" in ch for ch in ed.values()):
            live = [dict(m, player=k) for k, m, ch, g in out if not g]
            auto = P.best_eleven(live, self.lineup(live))                        # what Build will do
            for k, m, ch, g in out:
                m["order"] = auto.get(k, m.get("order", ""))
        out.sort(key=lambda x: (x[3], int(x[1].get("order") or 0) if str(x[1].get("order", "")).isdigit() else 99))
        return out

    def squad_copy_entries(self):
        return {NEW + str(index): entry for index, entry in enumerate(self.changes().get("add") or ())}

    def fill_squad(self):
        commit_player_fields(self)
        self._filling = True
        copies = self.squad_copy_entries()
        keep = {key for key in self.selected_refs
                if key not in self._copy_entries or copies.get(key) is self._copy_entries[key]}
        self.selected_refs = keep
        self._copy_entries = copies
        self.tree.clear()
        new_club = bool(self.club) and not self.club.isdigit()
        squad = self.view()
        built_ids = cache(self.built_ids)
        for key, m, ch, gone in squad:
            name = m.get("name") or (_("(numbered name)") if new_club else "")
            it = SquadItem([m.get("order", ""), m.get("shirt", ""), name, m.get("Registered Position", ""),
                                  m.get("Age", ""), str(P.rating(m)), m.get("Stronger Foot", "")[:1],
                                  self.state.get(key) or
                                  (_("leaves") if gone else (_("new") if key.startswith(NEW) else
                                                             (_("%d fields") % P.fields_set(ch) if P.fields_set(ch) else ""))),
                                  self.player_id(key, ch, built_ids=built_ids)])
            it.setData(0, Qt.UserRole, key)
            it.setData(0, Qt.UserRole + 2, gone)
            it.setToolTip(2, name)
            if str(m.get("order", "")).isdigit() and int(m["order"]) < 11 and not gone:
                f = it.font(2)
                f.setBold(True)
                it.setFont(2, f)
            if gone:
                for c in range(9):
                    it.setForeground(c, QBrush(QColor(theme.SUBTLE)))
                f = it.font(2)
                f.setStrikeOut(True)
                it.setFont(2, f)
            if not m.get("name"):
                it.setForeground(2, QBrush(QColor(theme.SUBTLE)))
            self.style_squad_row(it, key, m, ch, gone)
            self.tree.addTopLevelItem(it)
        self.tree.restore_selection(keep)
        national = self.is_national()
        self.b_sign.setEnabled(bool(self.club))
        self.b_sign.setText(_("Call up players...") if national else _("Sign players..."))
        self.b_sign.setToolTip(_("Players of any club join the national team and stay at their clubs")
                               if national else _("Players of other clubs move to this one (a transfer)"))
        self.b_edit_club.setEnabled(bool(self.club))
        self.b_best.setEnabled(bool(self.rows))
        self.filter_squad(commit=False)
        self.update_club_context(squad)
        if not any(item.isSelected() for item in self.tree.items()):
            first = next((item for item in self.tree.items() if not item.isHidden()), None)
            if first is not None:
                self.tree.setCurrentItem(first, 0, QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Rows)
        self._filling = False
        self.selection_changed(squad=squad)
        self.draw_pitch(squad)

    def style_squad_row(self, item, key, values, changes, gone):
        changed = bool(changes or gone or key in self.state or key.startswith(NEW))
        item.setData(0, Qt.UserRole + 1, changed)
        if not gone:
            item.setForeground(3, QBrush(QColor(position_colour(values.get("Registered Position")))))
            item.setForeground(5, QBrush(QColor(rating_colour(P.rating(values)))))
            item.setForeground(7, QBrush(QColor(theme.ACCENT)) if changed else QBrush())

    def update_club_context(self, squad):
        self.club_title.setText(self.cl.currentText() if self.club else "")
        self.club_crest.setVisible(bool(self.club))
        if not self.club:
            self.club_summary.clear()
            self.foot.clear()
            return
        active, modified, changes = [], set(), 0
        for key, values, fields, gone in squad:
            if not gone:
                active.append(values)
            roster_change = gone or key in self.state or key.startswith(NEW)
            # For a copied player, the source identifier is part of the add operation.
            count = P.fields_set(fields) - int(key.startswith(NEW) and "like" in fields) + int(roster_change)
            if count:
                modified.add(key)
                changes += count
        dot = "  \u00b7  "
        counts = (_("%d active players") % len(active), _("%d modified players") % len(modified),
                  _("%d total changes") % changes)
        summary = _("Modified players include arrivals and departures. Total changes counts individual field edits "
                    "and squad moves.")
        self.club_summary.setToolTip(summary)
        self.foot.setText(dot.join(counts))
        tips = [summary, _("The first eleven by squad order (bold) start.")]
        if not self.club.isdigit():
            tips.append(_("New clubs start with the same squad, and Build picks its best "
                          "eleven unless you set the order here."))
        self.foot.setToolTip("\n\n".join(tips))
        ages = [int(m["Age"]) for m in active if str(m.get("Age", "")).isdigit()]
        stats = list(counts)
        if active:
            stats.append(_("Avg. rating %d") % round(sum(P.rating(m) for m in active) / len(active)))
        if ages:
            stats.append(_("Avg. age %.1f") % (sum(ages) / len(ages)))
        if not self._orphan_club:
            stats.insert(0, self.lg.currentText())
        self.club_summary.setText("  ·  ".join(part for part in stats if part))

    def filter_squad(self, *_args, commit=True):
        if commit:
            commit_player_fields(self)
        query = search_text(self.squad_search.text()).lstrip("#")
        position = self.position_filter.currentData()
        modified = self.modified_filter.isChecked()
        with QSignalBlocker(self.tree):
            for i in range(self.tree.topLevelItemCount()):
                item = self.tree.topLevelItem(i)
                matches = (not query or query in search_text(item.text(2)) or query in item.text(8))
                matches = matches and (not position or item.text(3) == position)
                matches = matches and (not modified or item.data(0, Qt.UserRole + 1))
                item.setHidden(not matches)
            self.tree.restore_selection(self.selected_refs)
        if not self._filling:
            self.update_selection_controls()

    def selection_changed(self, *, squad=None):
        if self._filling:
            return
        selected = {item.data(0, Qt.UserRole) for item in self.tree.items() if item.isSelected()}
        if selected != self.selected_refs:
            self.close_bulk()
        # A pending edit still belongs to self.cur. Its row refresh must retain the new selection.
        self.selected_refs = selected
        self.update_selection_controls()
        self.inspect(squad=squad)

    def update_selection_controls(self):
        count = len(self.selected_refs)
        hidden = sum(item.isHidden() and item.data(0, Qt.UserRole) in self.selected_refs for item in self.tree.items())
        self.selection_label.setText(_("%(selected)d selected · %(hidden)d hidden") % {"selected": count, "hidden": hidden})
        self.selection_controls.setVisible(count > 1 or bool(hidden))
        self.bulk_button.setVisible(count > 1)
        single = count == 1
        national = self.is_national()
        self.b_add.setEnabled(single and bool(self.club) and self.club.isdigit() and not national)
        self.b_remove.setEnabled(bool(count))
        self.b_transfer.setEnabled(bool(count) and not national
                                   and any(not key.startswith(NEW) for key in self.selected_refs))
        self.b_up.setEnabled(single)
        self.b_down.setEnabled(single)
        self.b_save.setEnabled(single)
        if self.bulk_editor is not None:
            self.bulk_editor.set_selection(count, hidden)

    def review_squad_selection(self):
        selection = self.squad_selection()
        if selection is None:
            return
        dialog = QDialog(self)
        dialog.setObjectName("adddialog")
        dialog.setWindowTitle(_("Review selected"))
        layout = QVBoxLayout(dialog)
        table = QTreeWidget()
        table.setRootIsDecorated(False)
        table.setHeaderLabels([_("Name"), _("Player ID"), _("Hidden by filters")])
        for item in self.tree.items():
            key = item.data(0, Qt.UserRole)
            if key not in self.selected_refs:
                continue
            entry = QTreeWidgetItem([item.text(2), item.text(8), _("Yes") if item.isHidden() else ""])
            entry.setData(0, Qt.UserRole, key)
            entry.setCheckState(0, Qt.Checked)
            table.addTopLevelItem(entry)
        table.header().setSectionResizeMode(0, QHeaderView.Stretch)
        layout.addWidget(table)
        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        box.accepted.connect(dialog.accept)
        box.rejected.connect(dialog.reject)
        layout.addWidget(box)
        dialog.resize(530, 385)
        if dialog.exec() == QDialog.Accepted and self.check_selection(selection):
            self.tree.restore_selection({table.topLevelItem(i).data(0, Qt.UserRole)
                                         for i in range(table.topLevelItemCount())
                                         if table.topLevelItem(i).checkState(0) == Qt.Checked})
            self.selection_changed()

    def open_bulk(self):
        commit_player_fields(self)
        if len(self.selected_refs) < 2 or not self.club or self.bulk_editor is not None:
            return
        self.fill_countries()
        self.bulk_editor = BulkPlayerEditor(getattr(self, "_country_choices", ()), ABILITIES, SKILLS,
                                            POSITION_PLACES, self.project)
        self.bulk_editor.preview.connect(self.preview_bulk)
        self.bulk_editor.canceled.connect(self.close_bulk)
        self.workspace.addWidget(self.bulk_editor)
        self.bulk_editor.set_expanded(self._expanded)
        self.set_workspace_mode(0, save=False)
        self.update_selection_controls()

    def close_bulk(self):
        editor = self.bulk_editor
        if editor is None:
            return
        self.bulk_editor = None
        self.workspace.setCurrentIndex(0)
        self.workspace.removeWidget(editor)
        editor.deleteLater()

    def bulk_targets(self):
        hidden = {item.data(0, Qt.UserRole) for item in self.tree.items() if item.isHidden()}
        built_ids = cache(self.built_ids)
        return [(key, values.get("name") or _("(numbered name)"), self.player_id(key, changes, built_ids=built_ids),
                 values, gone, key in hidden)
                for key, values, changes, gone in self.view() if key in self.selected_refs]

    def squad_selection(self):
        commit_player_fields(self)
        rows = tuple(deepcopy(self.bulk_targets()))
        if not self.club or not rows or len(rows) != len(self.selected_refs):
            return None
        return SquadSelection(self.project.recipe, getattr(self.project, "_gen", 0), self.club, rows)

    def selection_is_current(self, selection):
        return (self.project.recipe is selection.recipe and self.club == selection.club
                and getattr(self.project, "_gen", 0) == selection.generation
                and self.selected_refs == {row[0] for row in selection.rows}
                and tuple(self.bulk_targets()) == selection.rows)

    def check_selection(self, selection):
        if self.selection_is_current(selection):
            return True
        self.say(_("The squad changed. Review the selection and preview again."), "err")
        return False

    def preview_bulk(self):
        editor = self.bulk_editor
        if editor is not None and (operations := editor.operations()):
            self.preview_attributes(operations, editor.countries, parent=editor)

    def preview_attributes(self, operations, countries, *, parent, selection=None, summary="", copy_registered=False):
        selection = selection or self.squad_selection()
        if selection is None:
            return
        plan = bulk_plan(selection.rows, operations, {int(key) for key in countries},
                         copy_registered=copy_registered)
        if (bulk_preview(parent, plan, countries, summary=summary) and self.check_selection(selection)
                and (parent is self or self.bulk_editor is parent)):
            self.apply_bulk(plan, deepcopy(self.changes()))

    def apply_bulk(self, plan, draft):
        if any(player.problems for player in plan) or not any(player.values for player in plan):
            return False
        for player in plan:
            if not player.values:
                continue
            if player.ref.startswith(NEW):
                draft["add"][int(player.ref[1:])].update(player.values)
                continue
            edits = draft.setdefault("edits", {})
            patch = edits.setdefault(player.ref, {})
            base = self.original(player.ref)
            for key, value in player.values.items():
                if str(base.get(key, "")) == value and key not in player.explicit:
                    patch.pop(key, None)
                else:
                    patch[key] = value
            if not patch:
                edits.pop(player.ref)
        if not draft.get("edits"):
            draft.pop("edits", None)
        return self.commit_squad_updates({self.club: draft})

    def commit_squad_updates(self, updates, *, reset_selection=False):
        players = self.project.players()
        changed = {key: value for key, value in updates.items() if (players.get(key) or {}) != value}
        if not changed:
            return False
        self.close_bulk()
        if reset_selection:
            self.selected_refs.clear()
            self.cur = None
        players.update(changed)
        for key, value in changed.items():
            if not value:
                players.pop(key)
        self._copy_entries = self.squad_copy_entries()
        self._updating_squad = True
        try:
            self.project.touch(separate_undo=True, where=("players", frozenset(changed)))
        finally:
            self._updating_squad = False
        self.fill_squad()
        return True

    def copied_attributes(self):
        return self.attribute_clipboard if self._attributes_recipe is self.project.recipe else None

    def copy_attributes(self):
        selection = self.squad_selection()
        if selection is None or len(selection.rows) != 1:
            return
        _key, name, pid, values, _gone, _hidden = selection.rows[0]
        source = "%s (%s)" % (name, pid) if pid else name
        club_name = self.cl.currentText()
        if club_name:
            source += " · " + club_name
        self.attribute_clipboard = snapshot_attributes(source, values)
        self._attributes_recipe = selection.recipe
        self.say(_("Copied attributes from %s.") % source, "ok")

    def paste_attributes(self):
        clipboard = self.copied_attributes()
        selection = self.squad_selection()
        if clipboard is None or selection is None:
            return
        groups = attribute_groups(self, clipboard.source, len(selection.rows))
        if not groups or clipboard is not self.copied_attributes() or not self.check_selection(selection):
            return
        summary = _("Source: %(source)s · Destinations: %(count)d · Groups: %(groups)s") % {
            "source": clipboard.source, "count": len(selection.rows), "groups": ", ".join(_(group) for group in groups)}
        self.preview_attributes(clipboard.operations(groups), {}, parent=self, selection=selection, summary=summary,
                                copy_registered="Positions" in groups)

    def copy_player_id(self, point):
        item = self.tree.itemAt(point)
        if item is None:
            return
        if not item.isSelected():
            self.tree.setCurrentItem(item)
        pid = item.text(8)
        selection = self.squad_selection()
        menu = QMenu(self.tree)
        action = menu.addAction(_("Copy Player ID"), lambda: copy_id(pid, self.tree.viewport(), point))
        action.setEnabled(pid.isdecimal() and 0 < int(pid) <= P.PID_MAX)

        def menu_action(label, enabled, operation):
            action = menu.addAction(_(label), lambda: operation() if self.check_selection(selection) else None)
            action.setEnabled(selection is not None and enabled)

        menu.addSeparator()
        menu_action("Copy attributes", len(self.selected_refs) == 1, self.copy_attributes)
        menu_action("Paste attributes", self.copied_attributes() is not None, self.paste_attributes)
        menu.addSeparator()
        menu_action("Bulk edit", len(self.selected_refs) > 1, self.open_bulk)
        menu_action("Transfer to...", self.b_transfer.isEnabled(), self.transfer)
        menu_action("Remove from club", self.b_remove.isEnabled(), self.remove_player)
        menu.aboutToHide.connect(menu.deleteLater)
        menu.popup(self.tree.viewport().mapToGlobal(point))

    # ---- the formation (new clubs) ----
    def places(self, live=None):
        """a new club's formation places: its own, its league's, or the one Build picks from its
        squad (auto_formation); None: the engine's 4-2-3-1"""
        if not self.club or self.club.isdigit():
            return None
        p = self.project.club_places(self.club)
        if p is None:
            e = self.auto_formation(live)
            p = e["places"] if e else None
        return p

    def auto_formation(self, live=None):
        """0.2.4: the formation Build picks for a new club with none of its own, from its squad
        (lbplayers.pick_formation; live: the squad's rows, else the view's); None when it has
        one, or when its order is set here (Build keeps the 4-2-3-1 for that)"""
        if not self.club or self.club.isdigit() or self.project.club_places(self.club) is not None:
            return None
        if any("order" in ch for ch in (self.changes().get("edits") or {}).values()):
            return None
        if live is None:
            live = [dict(m, player=k) for k, m, ch, g in self.view() if not g]
        return P.pick_formation(live, self.project.formations())

    def lineup(self, live=None):
        import mktactics
        p = self.places(live)
        return mktactics.roles(p) if p else None

    def draw_pitch(self, squad=None):
        new_club = bool(self.club) and not self.club.isdigit()
        self.pitch.setVisible(new_club)
        self.formation_empty.setVisible(not new_club)
        if not new_club:
            return
        names, mark, live = {}, None, []
        for k, m, ch, gone in self.view() if squad is None else squad:
            if not gone:
                live.append(dict(m, player=k))
            o = str(m.get("order", ""))
            if gone or not o.isdigit() or int(o) > 10:
                continue
            nm = m.get("name") or (m.get("Registered Position", "") + " " + str(P.rating(m)))
            names[int(o)] = nm if len(nm) <= 18 else nm[:17] + "."
            if k == self.cur:
                mark = int(o)
        places = self.places(live) or default_places()
        colours = {place: position_colour(E.POSITIONS[role]) for place, role, _depth, _width in places}
        self.pitch.show_places(places, names, mark, colours=colours)

    def pick_place(self, place):
        """a click on a place selects the player standing there"""
        live = [x for x in self.view() if not x[3]]
        if place >= len(live):
            return
        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i)
            if it.data(0, Qt.UserRole) == live[place][0]:
                self.tree.setCurrentItem(it, 0, QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Rows)
                return

    def swap_places(self, a, b):
        """the players on two places of the eleven change places"""
        if not self.club or self.club.isdigit():
            return
        live = [x for x in self.view() if not x[3]]
        if max(a, b) >= len(live):
            return
        live[a], live[b] = live[b], live[a]
        self.set_orders({x[0]: str(n) for n, x in enumerate(live)})

    def put_at(self, place):
        """the selected player takes the place (order) clicked; whoever was there takes his"""
        key = self.tree.dragged_player or self.cur
        if not key or not self.club or self.club.isdigit():
            return
        live = [x for x in self.view() if not x[3]]
        i = next((n for n, x in enumerate(live) if x[0] == key), None)
        if i is None or place >= len(live) or i == place:
            return
        live[i], live[place] = live[place], live[i]
        self.set_orders({x[0]: str(n) for n, x in enumerate(live)})

    def current_view(self, squad=None):
        if len(self.selected_refs) != 1:
            return None
        key = next(iter(self.selected_refs))
        return next((v for v in (self.view() if squad is None else squad) if v[0] == key), None)

    def inspect(self, *, squad=None):
        if self._filling:
            return
        if squad is None:
            commit_player_fields(self)
        v = self.current_view(squad)
        self.cur = v[0] if v else None
        self._filling = True
        self.tabs.setEnabled(v is not None)
        if not v:
            self.i_title.setText(_("Select one player or choose Bulk edit.") if self.selected_refs else "")
            self.i_sub.setText("")
            self.i_rating.clear()
            self.ed["id"].clear()
            self.ed["id"].setPlaceholderText("")
            self.ed["id"].setToolTip("")
            self.set_copy_id(self.copy_basics_id, None, P.PID_MAX)
            self.player_portrait.clear()
            self._portrait_key = None
            self.portrait_timer.stop()
            self.pitch.mark = None
            self.pitch.update()
            self.b_undo.setEnabled(False)
            self._filling = False
            return
        key, m, ch, gone = v
        orig = self.original(key)
        if hasattr(self, "pitch") and self.pitch.isVisible():
            o = str(m.get("order", ""))
            self.pitch.mark = int(o) if o.isdigit() and int(o) <= 10 else None
            self.pitch.update()
        joining = key in (self.changes().get("join") or [])
        self.i_sub.setToolTip((_("called up from %s") if self.is_national() else _("joins from %s"))
                           % orig.get("from", "?") if joining else
                           self.state.get(key, "") + "   " + _("player %s") % key if key in self.state else
                           _("player %s") % key if key.isdigit() and self.club.isdigit() else
                           (_("new player (a copy of %s)") % (orig.get("name") or "?") if key.startswith(NEW)
                            else _("place %d in the squad") % (int(key) + 1)))
        for k in self.ed:
            self._set(k, m.get(k, ""))
            self._mark(k, k in ch and str(ch[k]) != str(orig.get(k, "")))
        # a new club's player gets a random name that fits his nationality at Build: say so in the box
        self.ed["name"].setPlaceholderText(_("a random name that fits his nationality is given at Build until you type a name")
                                           if not self.club.isdigit() else "")
        self.rating.setValue(P.rating(m))
        self.b_undo.setEnabled(bool(ch) and not key.startswith(NEW))
        self.show_face_note(m.get("face", ""))
        self.update_player_header(key, m, ch)
        self.update_familiarity()
        self.update_skills()
        self._filling = False

    def update_player_header(self, key, values, changes):
        name = values.get("name") or _("(numbered name)")
        self.i_title.setText(name)
        pid = self.player_id(key, changes)
        nationality = self.ed["Nationality"].currentText() if str(values.get("Nationality", "")).isdigit() else ""
        age = values.get("Age")
        details = [nationality, self.cl.currentText(), values.get("Registered Position"),
                   "%s %s" % (_("Age"), age) if age else ""]
        self.show_player_id(key, changes, pid)
        self.i_sub.setText("  ·  ".join(str(detail) for detail in details if detail))
        rating = P.rating(values)
        self.i_rating.setText(str(rating))
        self.colour_rating(self.i_rating, rating)
        self.colour_rating(self.rating, rating)
        self.update_player_portrait(values, pid)

    def show_player_id(self, key, changes, pid):
        field = self.ed["id"]
        own = self.own_id(key)
        field.setReadOnly(not own)
        valid = pid.isascii() and pid.isdecimal() and 0 < int(pid) <= P.PID_MAX
        shown = pid if valid else ""
        if own:
            pinned = str(changes.get("id") or "").strip()
            text = shown if pinned else ""
            field.setPlaceholderText(shown if not pinned else "")
            tip = _("Empty: Build gives the next free id. Or type the id a face, portrait or option "
                    "file was made for: above %d (the game's own), up to %d, one nobody else has.") % (
                        self.top_pid(), P.PID_MAX)
            if shown and not pinned:
                tip = _("%d at the last Build") % int(shown) + "\n\n" + tip
        else:
            text = shown
            field.setPlaceholderText("")
            tip = _("The game's own players keep their ids: faces, portraits and saves are keyed on "
                    "them. A new club's player can take an id of your own on his own club's page.")
        if not field.isModified() and field.text() != text:
            field.setText(text)
        field.setToolTip(tip)
        self.set_copy_id(self.copy_basics_id, shown, P.PID_MAX)

    def update_player_portrait(self, values, pid):
        portrait, folder = values.get("portrait"), values.get("face")
        game = self.app.game
        world = self.project.recipe.get("world")
        signature = (portrait, folder, pid, getattr(game, "folder", ""), world)
        if signature == self._portrait_key:
            return
        self.portrait_timer.stop()
        self._portrait_key = signature
        preview = pixmap(portrait, 46)
        if not preview and folder:
            import lbfaces
            try:
                face = lbfaces.find(folder)
                preview = pixmap(lbfaces.portrait(face), 46) if face else None
            except (OSError, ValueError):
                pass
        if not preview and pid and pid.isdigit():
            roots = (world_dir(game, world), getattr(game, "folder", ""))
            preview = next((image for root in roots if root
                            if (image := pixmap(os.path.join(root, "common", "render", "symbol", "player",
                                                           pid + ".dds"), 46))), None)
        if preview:
            self.player_portrait.setPixmap(preview)
        else:
            self.player_portrait.clear()
            if pid and pid.isdigit() and getattr(game, "folder", "") and self.workspace.currentIndex() == 0:
                self.portrait_timer.start()

    def load_player_portrait(self):
        signature = self._portrait_key
        if not signature or self.workspace.currentIndex() != 0:
            return
        pid = int(signature[2])
        game = self.app.game

        def ready(path):
            if isValid(self) and self._portrait_key == signature and path:
                photo = pixmap(path, 46)
                if photo:
                    self.player_portrait.setPixmap(photo)

        run_job(lambda _progress: gamecrest.player_portrait(game, pid), ready, lambda _trace: None)

    def show_face_note(self, folder):
        if not folder:
            self.ed["face"].setToolTip(_("A face is moved to this player's id when you Build, so it can come "
                                         "from any face mod."))
            self.face_note.hide()
            return
        self.face_note.show()
        import lbfaces
        bad = lbfaces.check(folder)
        if bad:
            self.face_note.setText(_("Problem: %s") % bad[0])
            return
        face = lbfaces.find(folder)
        self.face_note.setText(_("A face made for player %s%s.") % (
            lbfaces.old_id(face), _(", with a portrait") if lbfaces.portrait(face) else ""))

    def choose_face(self):
        if self.cur is None:
            return
        d = QFileDialog.getExistingDirectory(self, _("Choose the face folder"),
                                             self.app.settings.get("face_dir", ""))
        if d:
            self.app.settings["face_dir"] = os.path.dirname(d)
            self.set_face(d)

    def set_face(self, folder):
        if self.cur is None:
            return
        if folder:
            import lbfaces
            face = lbfaces.find(folder)
            bad = lbfaces.check(folder)
            if bad:
                error(self, "Players", bad[0] if face or os.path.isfile(os.path.join(folder, "#Win", "face.fpk"))
                      else _("There is no single face in %s (a folder with #Win\\face.fpk). "
                             "Pick the folder of one face.") % folder)
                return
            folder = os.path.normpath(face)
        self.ed["face"].setText(folder)
        self.edited("face")
        self.show_face_note(folder)

    def choose_portrait(self):
        if self.cur is None:
            return
        p, _f = QFileDialog.getOpenFileName(self, _("Portrait"), self.app.settings.get("portrait_dir", ""),
                                            _("Pictures") + " (*.png *.jpg *.jpeg *.bmp *.webp *.dds)")
        if p:
            self.app.settings["portrait_dir"] = os.path.dirname(p)
            self.set_portrait(os.path.normpath(p))

    def set_portrait(self, path):
        if self.cur is None:
            return
        bad = P.portrait_problem(path) if path else None
        if bad:
            error(self, "Players", bad)
            return
        self.ed["portrait"].setText(path)
        self.edited("portrait")

    def original(self, key):
        if key.startswith(NEW):
            a = (self.changes().get("add") or [])[int(key[1:])]
            return next((r for r in self.rows if r["player"] == str(a.get("like"))), {})
        c = self.changes()
        if key in (c.get("join") or []):              # he takes the next order, and a free shirt at Build
            r = dict(self.joiner_row(key))
            r.update(order=str(self.next_order() + len(c.get("add") or []) + c["join"].index(key)), shirt="")
            return r
        return next((r for r in self.rows if r["player"] == key), {})

    def next_order(self):
        """the order after the squad's last, where Build puts a player added or one who joins (its
        highest + 1: a base squad's orders have gaps -- FL26 2.2's 30 run to 34, FL27's to 37 -- so the
        squad's length, used up to 0.3.0, put a newcomer on an order a player had, B331)"""
        return max([int(r["order"]) for r in self.rows if str(r.get("order", "")).isdigit()] + [len(self.rows) - 1]) + 1

    def own_id(self, key):
        """can this row's player take an id of the recipe's own? a new club's, or one added here"""
        return bool(key) and (key.startswith(NEW) or (bool(self.club) and not self.club.isdigit() and key.isdigit()
                                                      and key not in (self.changes().get("join") or [])))

    def built_ids(self, club=None):
        """{player key: id} the last Build gave the players of `club` (this one), from the world folder"""
        game, world = self.app.game.folder, self.project.recipe.get("world")
        root = getattr(self.app.game, "livecpk_dir", None)
        if not game or not world or not root:
            return {}
        path = os.path.join(root, world, B.PLAYER_IDS)
        try:
            stamp = (path, os.path.getmtime(path))
        except OSError:
            return {}
        if getattr(self, "_built", (None,))[0] != stamp:
            self._built = (stamp, B.player_ids(game, world))
        return self._built[1].get(club or self.club) or {}

    def player_id(self, key, ch=None, *, built_ids=None):
        """the id of this row's player as text: the game's own, the one set in the recipe, or the
        one the last Build gave; empty when not known yet"""
        built_ids = built_ids or self.built_ids
        if ch and str(ch.get("id", "")).strip():
            return str(ch["id"]).strip()
        if ch and key.startswith(NEW) and str(ch.get("keep_id", "")).strip():
            return str(ch["keep_id"]).strip()           # moved up a place: the id the last Build gave him
        if key.isdigit() and self.club.isdigit():
            return key
        if "/" in key or (key.isdigit() and key in (self.changes().get("join") or [])):
            src, n = P.split_ref(key)
            if src is None:
                return str(n) if n is not None else ""
            source = (self.project.players().get(src) or {}).get("edits") or {}
            pinned = (source.get(str(n)) or {}).get("id")
            return str(pinned or built_ids(src).get(str(n), "")).strip()
        return str(built_ids().get(key, ""))

    def top_pid(self):
        sq = self.project.squads()
        if sq is None:
            return 0
        if not hasattr(sq, "_modstudio_top_pid"):
            sq._modstudio_top_pid = max(sq.index, default=0)
        return sq._modstudio_top_pid

    def _mark(self, key, on):
        lab = self.lab[key]
        style = "color: %s; font-weight: bold;" % theme.ACCENT if on else ""
        if key in E.POSITIONS:
            style += "text-decoration: underline;" if on else "color: %s;" % position_colour(key)
        lab.setStyleSheet(style)

    def edited(self, key, quiet=False):
        """quiet: no Undo step and no row update yet -- set_rating moves every ability and marks
        once after them"""
        if self._filling or self.cur is None or not self.club:
            return
        if key == "id" and not self.own_id(self.cur):
            return
        if key == "order":
            self.put_order(self.cur, int(self._get("order") or 0))
            return
        val = self._get(key)
        if key == "id" and val:
            bad = self.id_problem(val)
            if bad:
                self.say(bad, "err")
                self._filling = True
                old = next((m for player, m, _changes, _gone in self.view() if player == self.cur), {})
                self._set("id", old.get("id", ""))
                self._filling = False
                return
        orig = self.original(self.cur)
        if key == "name" and not val and not self.club.isdigit():
            val = ""
        rebased = None
        if self.cur.startswith(NEW):
            a = self.changes(True).setdefault("add", [])[int(self.cur[1:])]
            if key == "Registered Position" and val != a.get(key, orig.get(key)):
                v0 = self.current_view()
                rebased = P.new_position(a, val, self.rows, P.rating(v0[1]) if v0 else None)
            a[key] = val
        else:
            ed = self.changes(True).setdefault("edits", {})
            ch = ed.setdefault(self.cur, {})
            if val == str(orig.get(key, "")):
                ch.pop(key, None)
            else:
                ch[key] = val
            if key == "Registered Position" and val != orig.get(key):
                p = E.POSITIONS.index(val) if val in E.POSITIONS else None
                if p is not None and ch.get(val, orig.get(val)) != "2":
                    ch[val] = "2"             # a new position is a natural one, as playeredit does
                if p is not None and P.keeper_side(orig.get(key), val):
                    for q in E.POSITIONS:     # over the keeper line: none of the old side's (B201)
                        if P.keeper_side(q, val) and str(orig.get(q, "0")) != "0":
                            ch[q] = "0"
            if not ch:
                ed.pop(self.cur, None)
        err = P.check_edit({key: val}) if val != "" else []
        if err:
            self.say(err[0], "err")
        else:
            self.say("")
        if not quiet:
            self.project.mark(("players", self.club))
        self._mark(key, val != str(orig.get(key, "")))
        if not quiet:
            self.update_row()
            if key in E.POSITIONS:
                self.update_familiarity()
            if isinstance(self.ed.get(key), QCheckBox):
                self.update_skills()
        if key == "Registered Position" and self.cur.startswith(NEW):
            self.fill_squad()                 # his positions (and abilities) changed with it
            self.inspect()
            if rebased:
                self.say(_("Abilities taken from %s (%s), at the same rating.")
                         % (rebased.get("name") or rebased["player"], rebased.get("Registered Position", "")), "ok")
        elif key == "Registered Position":
            self.inspect()

    def id_problem(self, val):
        """why a player id cannot be taken, or None"""
        if not val.isdigit():
            return _("a player id is a number")
        top = self.top_pid()
        if not top < int(val) <= P.PID_MAX:
            return _("a new player's id is %d to %d (above the game's own)") % (top + 1, P.PID_MAX)
        for club, c in self.project.players().items():
            for k, ch in list((c.get("edits") or {}).items()) + [(NEW + str(i), a) for i, a in enumerate(c.get("add") or [])]:
                if str(ch.get("id", "")) == val and not (club == self.club and k == self.cur):
                    return _("another new player has id %s") % val
        return None

    def update_row(self):
        it = next((item for i in range(self.tree.topLevelItemCount())
                   if (item := self.tree.topLevelItem(i)).data(0, Qt.UserRole) == self.cur), None)
        squad = self.view()
        v = next((player for player in squad if player[0] == self.cur), None)
        if not it or not v:
            return
        key, m, ch, gone = v
        vals = [m.get("order", ""), m.get("shirt", ""), m.get("name") or _("(numbered name)"),
                m.get("Registered Position", ""), m.get("Age", ""), str(P.rating(m)),
                m.get("Stronger Foot", "")[:1],
                self.state.get(key) or
                (_("leaves") if gone else (_("new") if key.startswith(NEW) else
                                          (_("%d fields") % P.fields_set(ch) if P.fields_set(ch) else ""))),
                self.player_id(key, ch)]
        for c, t in enumerate(vals):
            it.setText(c, t)
        it.setToolTip(2, vals[2])
        self.style_squad_row(it, key, m, ch, gone)
        self.update_player_header(key, m, ch)
        self.update_club_context(squad)
        self.b_undo.setEnabled(bool(ch) and not key.startswith(NEW))
        with QSignalBlocker(self.rating):
            self.rating.setValue(P.rating(m))
        self.filter_squad(commit=False)
        if self.workspace.currentIndex() == 1:
            self.draw_pitch(squad)

    def set_rating(self, want):
        """the player's rating as the game shows it (B53): every ability moves by the same
        amount, as Squad level does for a whole squad, the amount that lands on it"""
        if self._filling or self.cur is None or not self.club:
            return
        v = next((row for row in self.view() if row[0] == self.cur), None)
        if v is None:
            return
        m = dict(v[1])
        m.update(P.shifted(m, P.shift_to([m], want)))
        self._filling = True
        for n, _b in E.ABILITIES:
            self._set(n, m[n])
        self._filling = False
        for n, _b in E.ABILITIES:
            self.edited(n, quiet=True)
        self.project.mark(("players", self.club))
        self.update_row()

    # ---- actions ----
    def save_player(self):
        """Save: what is typed in a field and not taken yet is taken (a field is otherwise taken
        when it is left), the world is written to its file now, and the page says so"""
        commit_player_fields(self)
        self.project.autosave()
        if self.project.dirty:
            self.say(_("Could not save your world: check the folder it is saved in."), "err")
        else:
            self.say(_("Saved. The game shows it after Build."), "ok")

    def undo_player(self):
        if self.cur and not self.cur.startswith(NEW):
            ed = self.changes().get("edits") or {}
            ch = ed.pop(self.cur, None)
            if ch and "order" in ch and any("order" in x for x in ed.values()):
                ed[self.cur] = {"order": ch["order"]}     # B331: his place stays, or he shares one
            self.project.mark()
            self.fill_squad()

    def undo_club(self):
        # as 0.4.1: everything of the club goes, its manager's picture and its stadium too (PR #175 review)
        if self.club and self.changes() and ask(self, "Players", _("Forget every change to this club's players?")):
            self.selected_refs.clear()
            self.project.players().pop(self.club, None)
            self.project.mark()
            self.fill_squad()

    def set_orders(self, orders):
        """orders: {key: order text}; keys of added players too. Every player of the club gets his
        order written out, those not in `orders` (players who leave) after them.
        B331 (snellejelle_2 05.11.2026): an order equal to the player's "original" one was left out,
        and the original is the base squad's order for his place, which FL26 and FL27 number apart
        (place 25: 27 and 25; 28 in FL26 1.3's) -- a club ordered over one game's tables had two
        players on one order in the other's, and the Build stopped. A player who leaves kept his old order too, and had it
        back on top of someone else's when he was taken back."""
        auto = self.auto_formation()           # the formation shown, which the order is made for
        rest = [k for k, m, ch, g in self.view() if k not in orders]
        orders = dict(orders)
        orders.update({k: str(len(orders) + n) for n, k in enumerate(rest)})
        c = self.changes(True)
        ed = c.setdefault("edits", {})
        for key, o in orders.items():
            if key.startswith(NEW):
                c["add"][int(key[1:])]["order"] = o
            else:
                ed.setdefault(key, {})["order"] = o
        if auto is not None and any("order" in ch for ch in ed.values()):
            # 0.2.4: Build keeps a 4-2-3-1 for a squad ordered here, so the formation picked from
            # the squad, which this order is made for, becomes the club's own
            lg, _s, k = self.club.rpartition("/")
            L = self.project.league(lg)
            if L is not None and k.isdigit():
                forms = list(L.get("club_formations") or [])
                forms += [""] * (int(k) + 1 - len(forms))
                forms[int(k)] = auto["label"]
                L["club_formations"] = forms
        self.project.mark()
        self.fill_squad()

    def put_order(self, key, place):
        """Squad order typed for one player: he moves to that place and the ones between move up one.
        B331: the number alone was written, so two players could have one order (Jong Genk: 26 twice).
        A move, not a swap: the box changes with every digit typed (2, then 26), and two moves of
        one player end where the last puts him."""
        live = [x[0] for x in self.view() if not x[3]]
        if key not in live:                    # one who leaves has no place in the order
            self.fill_squad()
            return
        live.remove(key)
        live.insert(max(0, min(place, len(live))), key)
        self.set_orders({k: str(n) for n, k in enumerate(live)})

    def shift(self, d):
        v = self.view()
        live = [x for x in v if not x[3]]
        i = next((n for n, x in enumerate(live) if x[0] == self.cur), None)
        if i is None or not 0 <= i + d < len(live):
            return
        live[i], live[i + d] = live[i + d], live[i]
        self.set_orders({x[0]: str(n) for n, x in enumerate(live)})

    def best_eleven(self):
        if not self.rows:
            return
        live = [dict(m, player=k) for k, m, ch, gone in self.view() if not gone]
        self.set_orders(P.best_eleven(live, self.lineup(live)))
        self.say(_("The strongest eleven for the club's formation now head the squad order."), "ok")

    def squad_level(self):
        if not self.rows:
            return
        live = [(k, m) for k, m, ch, gone in self.view() if not gone]
        now = round(sum(P.rating(m) for k, m in live) / len(live))
        want, ok = QInputDialog.getInt(self, _("Squad level..."),
                                       _("The squad's average rating is %d. Make it:") % now, now, 40, 99)
        if not ok or want == now:
            return
        # the game's ratings do not move one for one with the abilities (B53): the move that
        # brings the average to `want`
        t = P.shift_to([m for k, m in live], want)
        c = self.changes(True)
        ed = c.setdefault("edits", {})
        for k, m in live:
            orig = self.original(k)
            target = c["add"][int(k[1:])] if k.startswith(NEW) else ed.setdefault(k, {})
            for n, v in P.shifted(m, t).items():
                if not k.startswith(NEW) and str(v) == str(orig.get(n, "")):
                    target.pop(n, None)
                else:
                    target[n] = str(v)
            if not k.startswith(NEW) and not target:
                ed.pop(k, None)
        self.project.mark()
        self.fill_squad()
        d, top, e = P.move(t)
        if top:
            self.say(_("Abilities moved by %+d, and the %d that count most for the rating by %+d.")
                     % (d, top, d + e), "ok")
        else:
            self.say(_("Every ability moved by %+d.") % d, "ok")

    def add_player(self):
        if not self.club or not self.club.isdigit() or not self.cur:
            return
        like = self.cur if not self.cur.startswith(NEW) else \
            str((self.changes().get("add") or [])[int(self.cur[1:])].get("like"))
        self.changes(True).setdefault("add", []).append({"like": like, "name": ""})
        self.project.mark()
        self.cur = NEW + str(len(self.changes()["add"]) - 1)
        self.selected_refs = {self.cur}
        self.fill_squad()
        self.ed["name"].setFocus()

    def roster_players(self, selection, moves, *, transferring=False):
        national = self.is_national(selection.club)
        result = []
        for key, name, pid, _values, gone, hidden in selection.rows:
            ref = self.ref_of(key)
            current = selection.club
            home = None
            problem = ""
            if not key.startswith(NEW):
                if transferring:
                    home = self.home_of(ref)
                if not national:
                    current = moves.get(ref) or (None if gone else selection.club)
            if transferring:
                if key.startswith(NEW):
                    problem = _("A player added here has no club to leave: remove him instead.")
                elif not self.valid_transfer_reference(ref):
                    problem = _("This player reference is unavailable in the current world.")
            elif key.startswith(NEW) and (not key[1:].isdecimal() or
                                            int(key[1:]) >= len(self.changes().get("add") or ())):
                problem = _("This player reference is unavailable in the current world.")
            result.append(RosterPlayer(key, ref, name, pid, hidden, home, current, problem))
        return result

    def remove_player(self):
        selection = self.squad_selection()
        if selection is None:
            return
        moves = {} if self.is_national() else self.moves()
        players = self.roster_players(selection, moves)
        if any(player.problem for player in players):
            review_roster(self, "Remove from club", [(player, player.problem) for player in players])
            return
        live = sum(not row[3] for row in self.view())
        updates, effects, reset, problem = draft_removal(
            self.project.players(), selection.club, players, live, self.is_national(),
            built=self.built_ids(selection.club))
        if len(players) > 1:
            confirmed = review_roster(self, "Remove from club", effects, problem=problem,
                                      confirmation=_("Apply %d roster changes") % len(effects))
            if not confirmed or problem:
                return
        elif problem:
            self.say(problem, "err")
            return
        if self.check_selection(selection):
            self.commit_squad_updates(updates, reset_selection=reset)

    def sign_players(self):
        """players of other clubs join this one: a national team calls them up, a club signs them"""
        from .playerpick import PickPlayers
        commit_player_fields(self)
        if not self.club or self.project.squads() is None:
            return
        recipe, club = self.project.recipe, self.club
        generation = getattr(self.project, "_gen", 0)
        game_clubs = self.project.game_cl
        national = self.is_national()
        here = {self.ref_of(k) for k, m, ch, g in self.view() if not g}
        country = None
        if national:
            if getattr(self, "_teams_for", None) is not self.project.base:
                self._teams = P.teams(self.project.base)
                self._teams_for = self.project.base
            country = self._teams.get(int(self.club), (True, None))[1]
        title = _("Call up players...") if national else _("Sign players...")
        dlg = PickPlayers(self, self.project, title, country, skip=here, national=national)
        accepted = dlg.exec()
        refs = [r for r in dlg.picked() if r not in here] if accepted else []
        dlg.deleteLater()
        if not refs:
            return
        if (self.project.recipe is not recipe or self.club != club or self.project.game_cl is not game_clubs
                or getattr(self.project, "_gen", 0) != generation):
            self.say(_("The squad changed. Review the selection and preview again."), "err")
            return
        moves = self.moves()
        back = [r for r in refs if not national and self.home_of(r) == self.club]
        for r in back:                                # one leaving here: his transfer is called off
            if r in moves:
                j = self.project.players()[moves[r]]["join"]
                j.remove(r)
                if not j:
                    self.project.players()[moves[r]].pop("join")
        refs = [r for r in refs if r not in back]
        if back:
            self.project.mark()
        if not refs:
            self.fill_squad()
            return
        live = sum(1 for k, m, ch, g in self.view() if not g)
        most = P.NATIONAL_MAX if national else P.CLUB_MAX
        if live + len(refs) > most:
            error(self, title, _("%d players and %d more is over %d, the most a %s has in the game. Remove "
                                 "someone first.") % (live, len(refs), most,
                                                      _("national team") if national else _("club")))
            return
        if not national:
            elsewhere = [r for r in refs if moves.get(r) and moves[r] != self.club]
            for r in elsewhere:                       # a player signs for one club at a time
                j = self.project.players()[moves[r]]["join"]
                j.remove(r)
                if not j:
                    self.project.players()[moves[r]].pop("join")
        j = self.changes(True).setdefault("join", [])
        j += [r for r in refs if r not in j]
        self.project.mark()
        self.fill_squad()
        self.say((_("%d players called up; they stay at their clubs.") if national else
                  _("%d players join this club; their old clubs lose them.")) % len(refs), "ok")

    def transfer_destinations(self):
        teams = {str(t) for _rid, _cid, _name, ts in self.project.game_lgs for t in ts}
        teams.update(map(str, self.project.game_other))
        choices = {}
        for choice in self.global_club_choices():
            if choice.key != self.club and (not choice.original or choice.key in teams):
                # One stable destination per club. Prefer the added-league placement when shown twice.
                choices.setdefault(choice.key, choice)
        return list(choices.values())

    def valid_transfer_reference(self, ref):
        club, number = P.split_ref(ref)
        squads = self.project.squads()
        if number is None or squads is None:
            return False
        if club is None:
            return number in squads.index
        league_name, _, slot = club.rpartition("/")
        league = self.project.league(league_name)
        return (league is not None and slot.isdecimal() and int(slot) < league["clubs"]
                and not any(int(entry.get("at", -1)) == int(slot) for entry in league.get("game_clubs") or ())
                and number < min(P.SQUAD, len(squads.proto())))

    def transfer_capacity(self, destination, moves):
        squad = self.project.squads()
        if squad is None:
            return None
        original = destination.isdigit()
        changes = self.project.players().get(destination) or {}
        rows = squad.squad(int(destination)) if original else squad.proto()
        released = set(changes.get("remove") or ())
        live = sum(key not in released and moves.get(key if original else "%s/%s" % (destination, key),
                                                     destination) == destination
                   for row in rows if (key := row["player"]))
        return live + len(changes.get("add") or ()) + len(set(changes.get("join") or ()))

    def transfer(self):
        from .playerpick import PickClub
        selection = self.squad_selection()
        if selection is None or self.is_national():
            return
        club = selection.club
        moves = self.moves()
        players = self.roster_players(selection, moves, transferring=True)
        title = "Transfer to..."
        if any(player.problem for player in players):
            review_roster(self, title, [(player, player.problem) for player in players])
            return
        game_clubs, game_leagues = self.project.game_cl, self.project.game_lgs
        entries = self.transfer_destinations()
        by_key = {entry.key: entry for entry in entries}
        source = self._club_choices.get(club) or ClubChoice(
            club, self.club_label(club), team_id=int(club) if club.isdigit() else None, original=club.isdigit())
        if len(players) == 1:
            player = players[0]
            source = by_key.get(player.current, source) if player.current else ClubChoice(None, _("no club"))
            _key, name, pid, values, _gone, _hidden = selection.rows[0]
            details = {"name": name, "position": values.get("Registered Position"), "age": values.get("Age"),
                       "rating": P.rating(values), "id": pid}
        else:
            details = [(player, self.club_label(player.current) if player.current else _("no club"))
                       for player in players]
        capacities = {}

        def validate(destination):
            if destination not in by_key:
                return _("Choose a destination club.")
            already_there = [player.name for player in players if player.current == destination]
            if already_there:
                return _("Already at the destination: %s") % ", ".join(already_there)
            if destination not in capacities:
                capacities[destination] = self.transfer_capacity(destination, moves)
            live = capacities[destination]
            if live is None:
                return _("The destination squad is unavailable.")
            if live + len(players) > P.CLUB_MAX:
                return _("The destination would have %(size)d players. The maximum is %(limit)d.") % {
                    "size": live + len(players), "limit": P.CLUB_MAX}
            return ""

        dialog = PickClub(self, details, source, entries, validate=validate)
        accepted = dialog.exec()
        destination = dialog.choice.key if accepted and dialog.choice is not None else None
        dialog.deleteLater()
        if destination is None or not self.check_selection(selection):
            return
        # Recheck destination eligibility and capacity after the dialog's nested event loop.
        capacities.clear()
        if self.project.game_cl is not game_clubs or self.project.game_lgs is not game_leagues:
            self.say(_("The squad changed. Review the selection and preview again."), "err")
            return
        problem = validate(destination)
        if problem:
            self.say(problem, "err")
            return
        updates = draft_transfer(self.project.players(), players, destination, self.is_national)
        if self.commit_squad_updates(updates):
            if len(players) == 1:
                player = players[0]
                caption = _("%s stays at %s.") if destination == player.home else _("%s moves to %s at Build.")
                self.say(caption % (player.name, self.club_label(destination)), "ok")
            else:
                self.say(_("%(count)d players move to %(club)s at Build.") % {
                    "count": len(players), "club": self.club_label(destination)}, "ok")

    def export_csv(self):
        if not self.rows:
            return
        name = self.cl.currentText() or "squad"
        p, _f = QFileDialog.getSaveFileName(self, _("Export CSV..."), name + ".csv", "CSV (*.csv)")
        if not p:
            return
        P.export_csv(p, [dict(m, player_id=self.player_id(k, ch)) for k, m, ch, gone in self.view() if not gone])
        self.app.status(_("Squad written to %s") % p)

    def export_world(self, parent=None):
        """Export all players (CSV)...: every player of the world in the game -- the game's and the
        world's new ones, at every club and the free agents -- in one CSV (exportplayers.py). The
        tables are the ones the game reads: the world switched on in sider.ini (built here or
        from a zip), else the game's own unpacked tables. Players > More and My world > More"""
        import exportplayers as X
        parent = parent or self
        title = _("Export all players (CSV)...")
        worlds = self.project.world_tables()
        db = worlds[0] if worlds else self.project.base
        if not db:
            error(parent, title, _("no game tables -- Settings > Unpack the game's tables"))
            return
        lives = self.project.live_worlds() if worlds else []
        name = (lives[0] if lives else "game") + "-players.csv"
        start = os.path.join(self.app.settings.get("players_csv_dir") or "", name)
        p, _f = QFileDialog.getSaveFileName(parent, title, start, "CSV (*.csv)")
        if not p:
            return
        self.app.settings["players_csv_dir"] = os.path.dirname(p)
        base, free = self.project.base, _("Free agent")

        def done(got):
            self.app.busy(False)
            self.app.status(_("%d players written to %s") % (got["players"], got["out"]))

        def failed(tb):
            self.app.busy(False)
            if not denied(parent, tb):
                error(parent, title, _("Nothing was written:") + "\n\n" + str(tb).strip().splitlines()[-1])
        self.app.busy(True, _("Exporting all players..."))
        run_job(lambda _progress: X.export(db, p, base=base, free=free), done, failed)

    def import_csv(self):
        if not self.rows:
            return
        p, _f = QFileDialog.getOpenFileName(self, _("Import CSV..."), "", "CSV (*.csv);;" + _("All files") + " (*.*)")
        if not p:
            return
        try:
            live = [dict(m, player=k) for k, m, ch, gone in self.view() if not gone and not k.startswith(NEW)]
            sq = self.project.squads()

            def elsewhere(key):                  # a game player of another club joins this one
                if not self.game_player(key):
                    return None
                return dict(self.joiner_row(key), player=key)
            got, err, joins = P.import_csv(p, live, elsewhere)
        except (P.Error, OSError, ValueError) as e:
            msg = str(e)
            if msg.startswith("unknown columns"):       # someone else's table (GitHub #58)
                msg += "\n\n" + _("Import CSV... reads back a table made with Export CSV... For a table from "
                                   "anywhere else (a PES editor, a website, Football Manager) use Import a "
                                   "squad from a table...")
            error(self, "Import CSV...", msg)
            return
        if err:
            error(self, "Import CSV...", _("Nothing imported:") + "\n\n" + "\n".join(err[:15]))
            return
        if joins:
            for club, cc in self.project.players().items():   # a player signs for one club at a time
                if club != self.club and not self.is_national(club) and cc.get("join"):
                    cc["join"] = [r for r in cc["join"] if str(r) not in joins]
                    if not cc["join"]:
                        cc.pop("join")
            c = self.changes(True)
            c["join"] = list(dict.fromkeys([str(r) for r in c.get("join") or []] + joins))
        ed = self.changes(True).setdefault("edits", {})
        for key, ch in got.items():
            orig = self.original(key)
            cur = ed.setdefault(key, {})
            for k, v in ch.items():
                if v == str(orig.get(k, "")) and k != "order":
                    cur.pop(k, None)
                else:
                    cur[k] = v
            if not cur:
                ed.pop(key, None)
        if any("order" in ch for ch in got.values()):
            # B331: a table's orders, as they come, can share one or leave players without one:
            # the squad in the order they make, every order written out
            self.set_orders({k: str(n) for n, (k, m, ch, g) in enumerate(x for x in self.view() if not x[3])})
        self.project.mark()
        self.fill_squad()
        text = _("%d players changed.") % len(got)
        if joins:
            text += "\n" + _("%d players of other clubs join this one.") % len(joins)
        info(self, "Import CSV...", text)

    def import_transfers(self):
        """a CSV of transfers for the whole world (jibibi 23.10.; mato: the player makes the table,
        off Transfermarkt or anywhere, Mod Studio reads it): each line's player joins its club as
        Transfer to... does it"""
        from .playerpick import candidates
        title = _("Import transfers...")
        if self.project.squads() is None:
            return
        p, _f = QFileDialog.getOpenFileName(self, title, self.app.settings.get("transfers_dir", ""),
                                            "CSV (*.csv *.txt);;" + _("All files") + " (*.*)")
        if not p:
            return
        self.app.settings["transfers_dir"] = os.path.dirname(p)
        players = []
        for r in candidates(self.project):
            ref = str(r["player"])
            src, _n = P.split_ref(ref)
            home = [src] if src is not None else [str(t) for t in r.get("clubs") or []
                                                  if not self.is_national(str(t))]
            players.append({"player": ref, "name": r.get("name") or "", "home": home})
        clubs = []
        for L in self.project.recipe["leagues"]:
            for k, n in enumerate(self.new_names(L)):
                clubs.append((n, P.new_key(L["name"], k)))
        teams = {t for r, c, n, ts in self.project.game_lgs for t in ts} | set(self.project.game_other)
        for tid in sorted(teams):
            if tid in self.project.game_cl:
                clubs.append((self.game_name(tid), str(tid)))
        try:
            got, err = P.import_transfers(p, players, clubs)
        except (P.Error, OSError, ValueError, UnicodeDecodeError) as e:
            error(self, title, tr(str(e)) + "\n\n" + _("The first line names the columns: player (his name or id), "
                                                  "to (the club he joins) and, if you like, from (his club now)."))
            return
        if not got:
            error(self, title, _("Nothing imported:") + "\n\n" + "\n".join(tr(x) for x in err[:20]))
            return
        pl = self.project.players()
        moved = stay = 0
        for ref, dest, _line in got:
            for club, cc in pl.items():                 # one club at a time
                if not self.is_national(club) and ref in [str(r) for r in cc.get("join") or []]:
                    cc["join"] = [r for r in cc["join"] if str(r) != ref]
            if dest != self.home_of(ref):
                pl.setdefault(dest, {}).setdefault("join", []).append(ref)
                moved += 1
            else:
                stay += 1
        for cc in pl.values():
            if "join" in cc and not cc["join"]:
                cc.pop("join")
        full = []                                        # Build leaves out the last to come (B46)
        moves, sq = self.moves(), self.project.squads()
        for dest in sorted({d for _r, d, _l in got}):
            c = pl.get(dest) or {}
            n = len(sq.by_club.get(int(dest), [])) if dest.isdigit() else len(sq.proto())
            n += len(c.get("join") or []) - len(c.get("remove") or [])
            n -= sum(1 for r, d in moves.items() if d != dest and self.home_of(r) == dest)
            if n > P.CLUB_MAX:
                full.append("%s: %d" % (self.club_label(dest), n))
        self.project.mark()
        if self.club:
            self.fill_squad()
        text = _("%d players move to their new clubs at Build.") % moved
        if stay:
            text += "\n" + _("%d are at that club already (a transfer of theirs was called off).") % stay
        if full:
            text += "\n\n" + (_("More than %d players at these clubs: Build leaves out the last ones to come.")
                              % P.CLUB_MAX) + "\n" + "\n".join(full[:15])
        if err:
            text += "\n\n" + _("%d lines left out:") % len(err) + "\n" + "\n".join(tr(x) for x in err[:20])
            if len(err) > 20:
                text += "\n..."
        info(self, title, text)

    def import_table(self):
        """a squad from any table of players (squadimport.py). A row with the game's id of a player
        of this club changes that player; with the id of a player of another club, that player
        joins this one (JamesNotLike 04.10.: the table's Tielemans took Bayindir's place and id and
        the game had two). The other rows take the club's remaining places in squad order; a game
        club gains or loses players to match, a new club keeps its 30 places and can lose players
        down to 18"""
        import squadimport as Q
        from .tableimport import ImportDialog
        if not self.rows or not self.club:
            return
        title = "Import a squad from a table..."
        p, _f = QFileDialog.getOpenFileName(self, _(title), "", "CSV (*.csv *.txt);;" + _("All files") + " (*.*)")
        if not p:
            return
        try:
            head, rows = Q.read_table(p)
        except (OSError, UnicodeError, ValueError) as e:
            error(self, title, str(e))
            return
        if not head or not rows:
            error(self, title, _("The table has no players in it."))
            return
        new = not self.club.isdigit()
        keys = [r["player"] for r in self.rows]
        room = (_("A new club has %d places: the table's first %d players take them, and places left over "
                  "leave the club (it keeps at least %d).") % (P.SQUAD, P.SQUAD, P.MIN_SQUAD) if new else
                _("The table's players take the places of the club's %d players in squad order; more are "
                  "added, fewer leave the club (it keeps at least %d).") % (len(keys), P.MIN_SQUAD))
        dlg = ImportDialog(self, os.path.basename(p), head, rows, room)
        if not dlg.exec():
            return
        mapping = dlg.mapping()
        if not any(t in ("name", "first", "last") for t in mapping.values()):
            error(self, title, _("Pick the column with the players' names."))
            return
        if self.changes() and not ask(self, "Players", _("This club already has changes to its players. "
                                                         "Replace them with the table?")):
            return
        base = self.project.base
        if getattr(self, "_model_for", None) is not base:
            self._model = Q.Model(self.project.squads().players)
            self._model_for = base
        countries = Q.Countries(B.country_ids(base))
        nation = None
        if new:
            L = self.project.league(self.club.rpartition("/")[0])
            nation = countries.find((L or {}).get("country", ""))
        players, warn = Q.convert(head, rows, mapping, self._model, countries, nation, level=dlg.level())
        if not players:
            error(self, title, _("No player could be read:") + "\n\n" + "\n".join(warn[:15]))
            return
        if new and len(players) > P.SQUAD:
            warn.append(_("The table has %d players; a new club takes the first %d.") % (len(players), P.SQUAD))
            players = players[:P.SQUAD]
        if len(players) < P.MIN_SQUAD:
            warn.append(_("The table has %d players; the club keeps %d, so %d stay as they were.")
                        % (len(players), P.MIN_SQUAD, P.MIN_SQUAD - len(players)))

        # who is who: a row of this club by its id, a game player of another club by his, the rest by place
        sq = self.project.squads()
        mine, joins, rest = {}, {}, []
        for pl in players:
            pid = pl.pop("_id", None)
            if pid and not new and pid in keys and pid not in mine:
                mine[pid] = pl
            elif (pid and pid not in joins and not (not new and pid in keys)
                  and self.game_player(pid)):
                joins[pid] = pl
            else:
                rest.append(pl)
        if not new and len(keys) - len(mine) + len(rest) + len(joins) > P.CLUB_MAX:
            warn.append(_("More than %d players: the last ones of the table were left out.") % P.CLUB_MAX)
        self.project.players().pop(self.club, None)
        for club, cc in self.project.players().items():  # a player signs for one club at a time
            if not self.is_national(club) and cc.get("join"):
                cc["join"] = [r for r in cc["join"] if str(r) not in joins]
                if not cc["join"]:
                    cc.pop("join")
        c = self.changes(True)
        if joins:
            c["join"] = list(joins)
        ed = c.setdefault("edits", {})
        free = [k for k in keys if k not in mine]
        placed = dict(mine)
        placed.update(zip(free, rest))
        for k, pl in list(placed.items()) + list(joins.items()):
            orig = self.original(k)
            ch = {f: v for f, v in pl.items() if v != str(orig.get(f, ""))}
            if ch:
                ed[k] = ch
        room = P.CLUB_MAX - len(keys) - len(joins)
        for pl in rest[len(free):][:max(0, room)] if not new else []:    # a game club only: the rest join it
            like = next((r["player"] for r in self.rows
                         if r.get("Registered Position") == pl["Registered Position"]), keys[0])
            c.setdefault("add", []).append(dict(pl, like=like))
        unused = [k for k in keys if k not in placed]
        keep = max(0, P.MIN_SQUAD - len(placed) - len(joins))     # the club keeps at least MIN_SQUAD
        gone = unused[keep:]
        if gone:
            c["remove"] = gone
        if not ed:
            c.pop("edits", None)
        self.project.mark()
        self.cur = None
        if new:
            self.fill_squad()                        # Build picks the best eleven of a new club
        else:
            self.set_orders(P.best_eleven([dict(m, player=k) for k, m, ch, g in self.view() if not g]))
        text = _("%d players imported.") % len(players)
        if mine or joins:
            text += "\n" + _("By player id: %d of this club changed, %d join from other clubs.") % (len(mine), len(joins))
        if warn:
            text += "\n\n" + "\n".join(warn[:12]) + ("\n..." if len(warn) > 12 else "")
        info(self, title, text)
