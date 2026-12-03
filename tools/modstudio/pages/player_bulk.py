"""Draft, validate and preview squad edits before the Players page changes the recipe."""
from dataclasses import dataclass, field

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QIcon, QPixmap
from shiboken6 import isValid
from PySide6.QtWidgets import (QBoxLayout, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFrame, QGridLayout, QHeaderView, QLayout,
                               QLabel, QLineEdit, QListWidget, QListWidgetItem, QPushButton,
                               QScrollArea, QSizePolicy, QTabWidget, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

import lbplayers as P
import playeredit as E
from .. import gamecrest, theme
from ..i18n import _, tr
from ..pickers import search_text
from ..optional_spinbox import OptionalSpinBox
from ..pitch import Pitch
from ..ui import hint, row, run_job, section
from .players_workspace import AdaptiveGrid, PLAYER_INFO_GROUPS, ability_heading, position_colour, rating_colour

BASICS = ("Nationality", "Age", "Height (cm)", "Weight (kg)", "Rating", "Stronger Foot",
          "Weak Foot Usage", "Weak Foot Accuracy", "Form", "Injury Resistance", "Playing Style")
ABILITY_NAMES = {name for name, _bit in E.ABILITIES}
SKILL_NAMES = {name for name, _bit in E.SKILLS}
POSITION_NAMES = set(E.POSITIONS)
DISCRETE_FIELDS = SKILL_NAMES | POSITION_NAMES
FAMILIARITY = ("-", "B", "A")
POSITION_STATES = {None: "#A5AEB7", "0": "#A5AEB7", "1": "#E7BE73", "2": "#8CC9A3"}
ATTRIBUTE_GROUPS = {
    "Abilities": tuple(name for name, _bit in E.ABILITIES),
    "Positions": ("Registered Position", *E.POSITIONS),
    "Skills": tuple(name for name, _bit in E.SKILLS),
    "Playing style": ("Playing Style",),
    "Physical information": ("Age", "Height (cm)", "Weight (kg)", "Stronger Foot",
                             "Weak Foot Usage", "Weak Foot Accuracy", "Form", "Injury Resistance"),
}


@dataclass(frozen=True)
class AttributeSnapshot:
    source: str
    fields: tuple

    def operations(self, groups):
        keys = {key for group in groups for key in ATTRIBUTE_GROUPS[group]}
        return {key: ("set", value) for key, value in self.fields if key in keys}


def snapshot_attributes(source, values):
    fields = (key for group in ATTRIBUTE_GROUPS.values() for key in group)
    return AttributeSnapshot(source, tuple((key, value) for key in fields if (value := field_value(values, key)) != ""))


def attribute_groups(parent, source, count):
    dialog = QDialog(parent)
    dialog.setObjectName("adddialog")
    dialog.setWindowTitle(_("Paste attributes"))
    layout = QVBoxLayout(dialog)
    summary = hint(_("Copy from %(source)s to %(count)d selected players.") % {"source": source, "count": count})
    summary.setTextFormat(Qt.PlainText)
    layout.addWidget(summary)
    groups = {}
    for title, fields in ATTRIBUTE_GROUPS.items():
        box = QCheckBox(_(title))
        box.setToolTip(", ".join(_(name) for name in fields))
        groups[title] = box
        layout.addWidget(box)
    buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
    preview = buttons.addButton(_("Preview changes"), QDialogButtonBox.AcceptRole)
    preview.setEnabled(False)
    for box in groups.values():
        box.toggled.connect(lambda: preview.setEnabled(any(box.isChecked() for box in groups.values())))
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    dialog.resize(425, 250)
    return [title for title, box in groups.items() if box.isChecked()] if dialog.exec() == QDialog.Accepted else []


@dataclass
class PlayerChange:
    ref: str
    name: str
    pid: str
    hidden: bool
    values: dict = field(default_factory=dict)
    detail: list = field(default_factory=list)
    problems: list = field(default_factory=list)
    explicit: set = field(default_factory=set)


def field_value(values, key):
    """Read sparse rows the same way as individual skill, familiarity and rating displays."""
    value = values.get(key)
    value = "" if value is None else str(value)
    if not value and key in DISCRETE_FIELDS:
        return "0"
    if not value and key in ABILITY_NAMES:
        return "40"
    return value


def equivalent(key, before, after):
    if before == after:
        return True
    try:
        return E.parse(key, before) == E.parse(key, after)
    except ValueError:
        return False


def bulk_plan(targets, operations, nationality_ids, *, copy_registered=False):
    """Return the complete preview. Keep the source rows unchanged, even for an invalid draft."""
    plan = []
    for ref, name, pid, values, departed, hidden in targets:
        change = PlayerChange(ref, name, pid, hidden)
        plan.append(change)
        if not operations:
            continue
        if departed:
            change.problems.append(_("This player is leaving the squad."))
            continue
        draft = dict(values)
        notices = {}
        registered = values.get("Registered Position")
        if str(registered).isdigit() and int(registered) < len(E.POSITIONS):
            registered = E.POSITIONS[int(registered)]
        previous_position = registered
        if copy_registered and "Registered Position" in operations:
            action, value = operations["Registered Position"]
            try:
                if action != "set":
                    raise ValueError
                new_position = E.POSITIONS[E.parse("Registered Position", str(value))]
                draft["Registered Position"] = new_position
                if new_position != registered and operations.get(new_position) != ("set", "2"):
                    draft[new_position] = "2"
                    notices[new_position] = _("Natural at the new registered position")
                registered = new_position
            except (ValueError, IndexError):
                message = _("Invalid bulk value for %s.") % _("Registered Position")
                change.problems.append(message)
                change.detail.append(("Registered Position", str(registered or ""), str(value), message))
        for key, (action, value) in operations.items():
            value = str(value)
            if key in ABILITY_NAMES or (copy_registered and key == "Registered Position"):
                continue
            if key == "Rating" and action == "set" and value.isdecimal() and 40 <= int(value) <= 99:
                continue
            valid = key in BASICS or key in POSITION_NAMES or key in SKILL_NAMES
            if not valid or key == "Rating" or action != "set" or not value:
                change.problems.append(_("Invalid bulk value for %s.") % _(key))
                change.detail.append((key, field_value(values, key), value, _("Invalid value")))
                continue
            problem = P.check_edit({key: value})
            if key in POSITION_NAMES:
                if key in notices and value in ("0", "1", "2"):
                    continue
                if key == registered and value != "2" and field_value(values, key) != value:
                    problem = [_("The registered position must remain natural.")]
                elif value not in ("0", "1", "2"):
                    problem = [_("Choose A, B or unavailable.")]
            if key == "Nationality" and (not value.isdecimal() or int(value) not in nationality_ids):
                problem = [_("Choose a nationality from the current game tables.")]
            if problem:
                message = tr(problem[0])
                change.problems.append(message)
                change.detail.append((key, field_value(values, key), value, message))
            else:
                draft[key] = value

        rating_target = operations.get("Rating")
        if rating_target and rating_target[0] == "set":
            target = str(rating_target[1])
            if target.isdecimal() and 40 <= int(target) <= 99:
                movement = P.shift_to([draft], int(target))
                if movement:
                    adjusted = P.shifted(draft, movement)
                    for key, value in adjusted.items():
                        if value in ("40", "99") and value != field_value(draft, key):
                            notices[key] = _("At ability limit")
                    draft.update(adjusted)
                if P.rating(draft) != int(target):
                    notices["Rating"] = _("Closest attainable rating")
        for key in (name for name, _bit in E.ABILITIES if name in operations):
            action, amount = operations[key]
            text = str(amount)
            lo, hi = E.LIMITS[key]
            if action not in ("set", "increase", "decrease") or not text.isdecimal() or not (
                    lo <= int(text) <= hi if action == "set" else 0 <= int(text) <= hi - lo):
                change.problems.append(_("Invalid bulk value for %s.") % _(key))
                change.detail.append((key, field_value(values, key), text, _("Invalid value")))
                continue
            requested = int(text)
            if action != "set":
                old = field_value(draft, key)
                if not old.isdecimal():
                    change.problems.append(_("Invalid bulk value for %s.") % _(key))
                    change.detail.append((key, old, text, _("Invalid value")))
                    continue
                requested = int(old) + (requested if action == "increase" else -requested)
            clamped = max(lo, min(hi, requested))
            if clamped != requested:
                notices[key] = _("Clamped from %d") % requested
            draft[key] = str(clamped)

        for key in dict.fromkeys((*operations, *notices, *ATTRIBUTE_GROUPS["Abilities"])):
            if key == "Rating" or key not in draft:
                continue
            before, after = field_value(values, key), field_value(draft, key)
            # The game clears the previous side's familiarity on a goalkeeper change unless
            # the recipe explicitly provides it, even when the copied value equals the old one.
            keep = (copy_registered and key in POSITION_NAMES and after in ("1", "2")
                    and previous_position in POSITION_NAMES and P.keeper_side(previous_position, registered)
                    and P.keeper_side(key, registered))
            if keep:
                change.explicit.add(key)
            if keep or not equivalent(key, before, after):
                change.values[key] = after
                message = _("Kept across the goalkeeper change") if keep and before == after else notices.get(key, "")
                change.detail.append((key, before, after, message))
            elif key in notices:
                change.detail.append((key, before, after, notices[key]))
        old_rating, new_rating = P.rating(values), P.rating(draft)
        if old_rating != new_rating or rating_target and (change.values or "Rating" in notices):
            status = notices.get("Rating", "")
            if rating_target and str(rating_target[1]) != str(new_rating) and not status:
                status = _("Rating after ability adjustments")
            change.detail.insert(0, ("Rating", str(old_rating), str(new_rating), status))
    return plan


class NationalityPicker(QPushButton):
    """Choose an existing game country ID. Search never commits a value."""
    changed = Signal()
    flags_ready = Signal()

    def __init__(self, countries, project):
        super().__init__(_("Choose nationality"))
        self.countries = sorted(countries.items(), key=lambda entry: (search_text(entry[1]), int(entry[0])))
        self.project = project
        self.country_id = None
        self.flags = {}
        self.loading_flags = False
        self.flags_loaded = False
        self.setAccessibleName(_("Nationality"))
        self.clicked.connect(self.choose)

    def currentData(self):
        return self.country_id

    def load_flags(self):
        if self.flags_loaded or self.loading_flags or self.project is None:
            return
        project = self.project
        game = getattr(getattr(project, "app", None), "game", None)
        countries = {name: int(key) for key, name in self.countries}
        recipe = project.recipe
        world = recipe.get("world", "")
        custom = {league.get("country"): league["flag"] for league in recipe["leagues"] if league.get("flag")}
        self.loading_flags = True

        def loaded(flags):
            if not isValid(self):
                return
            self.loading_flags = False
            self.flags_loaded = True
            for name, data in flags.items():
                pixmap = QPixmap()
                if pixmap.loadFromData(data):
                    self.flags[name] = QIcon(pixmap)
            if self.country_id is not None:
                self.setIcon(self.flags.get(dict(self.countries)[self.country_id], QIcon()))
            self.flags_ready.emit()

        base = project.base
        run_job(lambda _progress: gamecrest.country_flags(game, base, countries, world, custom),
                loaded, lambda _trace: loaded({}))

    def choose(self):
        dialog = NationalityDialog(self)
        self.flags_ready.connect(dialog.update_flags)
        self.load_flags()
        if dialog.exec() == QDialog.Accepted:
            item = dialog.results.currentItem()
            self.country_id = item.data(Qt.UserRole)
            self.setText(item.text())
            self.setToolTip(item.text())
            self.setIcon(item.icon())
            self.changed.emit()
        dialog.deleteLater()


class NationalityDialog(QDialog):
    def __init__(self, picker):
        super().__init__(picker)
        self.picker = picker
        self.setObjectName("adddialog")
        self.setWindowTitle(_("Choose nationality"))
        layout = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Find a country"))
        self.search.setAccessibleName(self.search.placeholderText())
        self.search.installEventFilter(self)
        layout.addWidget(self.search)
        self.results = QListWidget()
        self.results.setAccessibleName(_("Nationality"))
        layout.addWidget(self.results, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        self.choose_button = buttons.addButton(QDialogButtonBox.Ok)
        self.choose_button.setAutoDefault(False)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self.results.currentItemChanged.connect(lambda item, _old: self.choose_button.setEnabled(item is not None))
        self.results.itemActivated.connect(lambda _item: self.accept())
        self.search.textChanged.connect(self.filter_countries)
        self.search.returnPressed.connect(self.accept)
        self.filter_countries()
        self.search.setFocus()
        self.resize(340, 400)

    def filter_countries(self):
        query = search_text(self.search.text().strip())
        self.results.clear()
        selected = None
        for key, name in self.picker.countries:
            if query in search_text(name):
                item = QListWidgetItem(self.picker.flags.get(name, QIcon()), name)
                item.setData(Qt.UserRole, key)
                self.results.addItem(item)
                if key == self.picker.country_id:
                    selected = item
        self.results.setCurrentItem(selected or self.results.item(0))
        self.choose_button.setEnabled(self.results.currentItem() is not None)

    def update_flags(self):
        for index in range(self.results.count()):
            item = self.results.item(index)
            item.setIcon(self.picker.flags.get(item.text(), QIcon()))

    def eventFilter(self, watched, event):
        if watched is self.search and event.type() == QEvent.KeyPress and event.key() in (Qt.Key_Up, Qt.Key_Down):
            step = 1 if event.key() == Qt.Key_Down else -1
            index = min(self.results.count() - 1, max(0, self.results.currentRow() + step))
            self.results.setCurrentRow(index)
            return True
        return super().eventFilter(watched, event)

    def accept(self):
        if self.results.currentItem() is not None:
            super().accept()


class PositionChoices(AdaptiveGrid):
    def reflow(self, width=None):
        super().reflow(width)
        # A narrower column beside the pitch can add rows without resizing the outer page.
        self.setMinimumHeight(self.grid.minimumSize().height())


class PositionLayout(QWidget):
    def __init__(self, pitch, controls):
        super().__init__()
        box = QBoxLayout(QBoxLayout.TopToBottom, self)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(6)
        box.addWidget(pitch, 1, Qt.AlignTop)
        box.addWidget(controls, 1, Qt.AlignTop)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        direction = QBoxLayout.LeftToRight if event.size().width() >= 666 else QBoxLayout.TopToBottom
        if direction != self.layout().direction():
            self.layout().setDirection(direction)
            self.updateGeometry()


class BulkPlayerEditor(QWidget):
    preview = Signal()
    canceled = Signal()

    def __init__(self, countries, ability_groups, skill_groups, position_places, project=None):
        super().__init__()
        self.countries = {str(key): name for key, name in countries}
        self.controls = {}
        self.active_basics = {}
        self.selected_count = 0
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        self.selection = hint("")
        self.selection.setWordWrap(False)
        layout.addWidget(row(section("Bulk edit"), "stretch", self.selection, stretch=False))
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)

        self.nationality = NationalityPicker(self.countries, project)
        self.nationality.changed.connect(self.validate_draft)
        self.expanded = False
        self.enabled_basics = hint("")
        basics = QWidget()
        basic_layout = self.content_layout(basics)
        basic_layout.addWidget(self.enabled_basics)
        cards = []
        for title, fields in PLAYER_INFO_GROUPS:
            card = QFrame()
            card.setObjectName("bulkBasicsGroup")
            card.setStyleSheet("QFrame#bulkBasicsGroup { background: %s; border: 1px solid %s; border-radius: 4px; }"
                               % (theme.PANEL, theme.BORDER))
            column = self.content_layout(card)
            column.setContentsMargins(7, 5, 7, 6)
            column.addWidget(section(title))
            column.addWidget(AdaptiveGrid([self.basic_field(key) for key in fields if key in BASICS],
                                          133, max_columns=2))
            cards.append(card)
        self.basics_grid = AdaptiveGrid(cards, 200)
        basic_layout.addWidget(self.basics_grid)
        self.add_tab("Basics", basics, 1000, _("Check a field to edit it. Unchecked fields keep each player's value."))

        self.position_pitch = Pitch()
        self.position_pitch.setMinimumHeight(205)
        self.position_pitch.setFixedHeight(205)
        self.position_pitch.setAttribute(Qt.WA_TransparentForMouseEvents)
        self.position_places = position_places
        positions = PositionChoices([self.position_field(name) for name in E.POSITIONS], 105, max_columns=5)
        legend = hint("")
        legend.setTextFormat(Qt.RichText)
        labels = (("Keep", None), ("A", "2"), ("B", "1"), ("Unavailable", "0"))
        legend.setText(" &nbsp; ".join(f'<span style="color:{POSITION_STATES[key]}">{_(text)}</span>'
                                        for text, key in labels))
        controls = QWidget()
        controls_layout = self.content_layout(controls)
        controls_layout.setSizeConstraint(QLayout.SetMinimumSize)
        controls_layout.addWidget(legend)
        controls_layout.addWidget(positions)
        self.position_grid = PositionLayout(self.position_pitch, controls)
        self.positions_scroll = self.add_tab("Positions", self.position_grid, 1300,
                       _("The pitch shows pending edits only. A is natural, B is playable and - is unavailable."))
        self.position_pitch.installEventFilter(self)
        for name in E.POSITIONS:
            self.controls[name][0].currentIndexChanged.connect(self.update_pitch)
        self.update_pitch()

        self.ability_grid = self.group_grid(ability_groups, self.ability_field, 238,
                                           lambda title, _names: ability_heading(title))
        self.add_tab("Abilities", self.ability_grid, 1580, _("Rating is applied before individual ability adjustments."))
        groups = [(title, names.split("|")) for title, names in skill_groups]
        self.skill_grid = self.group_grid(groups, self.skill_field, 203)
        self.add_tab("Skills", self.skill_grid, 1600)

        self.feedback = hint("")
        self.feedback.setStyleSheet("color: " + theme.DANGER)
        layout.addWidget(self.feedback)
        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        self.preview_button = buttons.addButton(_("Preview changes"), QDialogButtonBox.ActionRole)
        self.preview_button.clicked.connect(self.preview.emit)
        buttons.rejected.connect(self.canceled.emit)
        layout.addWidget(buttons)
        self.validate_draft()

    def set_selection(self, count, hidden):
        self.selected_count = count
        self.selection.setText(_("%(selected)d selected · %(hidden)d hidden") % {"selected": count, "hidden": hidden})
        self.validate_draft()

    def set_expanded(self, expanded):
        self.expanded = expanded
        self.ability_grid.set_column_limit(5 if expanded else 3)
        self.skill_grid.set_column_limit(len(self.skill_grid.items) if expanded else 3,
                                        preferred_width=190 if expanded else 203)
        self.resize_pitch()

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Resize and watched is self.position_pitch and event.oldSize().width() != event.size().width():
            self.resize_pitch()
        return super().eventFilter(watched, event)

    def resize_pitch(self):
        viewport = self.positions_scroll.viewport()
        width = self.position_pitch.width()
        height = min(320, viewport.height() - 12, int((width - 16) / 1.75) + 16)
        self.position_pitch.setFixedHeight(max(205, height) if self.expanded else 205)

    @staticmethod
    def content_layout(parent):
        layout = QVBoxLayout(parent)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        return layout

    def add_tab(self, title, content, maximum, note=None):
        body = QWidget()
        layout = QVBoxLayout(body)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(5)
        if note:
            layout.addWidget(hint(note))
        content.setMaximumWidth(maximum)
        strip = row(content, stretch=True)
        strip.layout().setStretch(0, 1)
        strip.layout().setStretch(1, 0)
        layout.addWidget(strip)
        layout.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        scroll.setFrameShape(QScrollArea.NoFrame)
        self.tabs.addTab(scroll, _(title))
        return scroll

    def group_grid(self, groups, place, width, heading=None):
        cards = []
        for title, names in groups:
            card = QWidget()
            column = self.content_layout(card)
            column.addWidget(heading(title, names) if heading else section(title))
            grid = QGridLayout()
            grid.setHorizontalSpacing(6)
            grid.setVerticalSpacing(3)
            grid.setColumnStretch(3, 1)
            column.addLayout(grid)
            for index, name in enumerate(names):
                place(grid, index, name)
            cards.append(card)
        return AdaptiveGrid(cards, width)

    @staticmethod
    def place_choice(grid, index, key, control):
        caption = QLabel(_(key).replace("&", "&&"))
        caption.setWordWrap(True)
        caption.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        caption.setBuddy(control)
        grid.addWidget(caption, index, 0)
        grid.addWidget(control, index, 1, Qt.AlignLeft)

    def position_field(self, key):
        control = self.choice(key, [(_("Set A"), "2"), (_("Set B"), "1"), (_("Unavailable"), "0")], keep="Keep")
        control.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        control.setMaximumWidth(130)
        label = QLabel(_(key))
        label.setBuddy(control)
        label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        label.setStyleSheet("color: " + position_colour(key))
        cell = QWidget()
        column = self.content_layout(cell)
        column.setSizeConstraint(QLayout.SetMinimumSize)
        column.addWidget(label)
        column.addWidget(control)
        return cell

    def skill_field(self, grid, index, key):
        control = self.choice(key, [(_("Add"), "1"), (_("Remove"), "0")], keep="Keep")
        self.place_choice(grid, index, key, control)

    def choice(self, key, choices, keep="Unchanged"):
        combo = QComboBox()
        combo.setAccessibleName(_(key))
        combo.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        combo.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        combo.addItem(_(keep), None)
        for text, value in choices:
            combo.addItem(text, value)
        self.controls[key] = combo, None

        def changed():
            value = combo.currentData()
            combo.setStyleSheet("" if value is None else "color: " + (theme.DANGER if value == "0" else theme.ACCENT))
            self.validate_draft()

        combo.currentIndexChanged.connect(changed)
        return combo

    def number(self, key, bounds):
        field = OptionalSpinBox(*bounds)
        field.setFixedWidth(66)
        field.setAccessibleName(_(key))
        field.lineEdit().textChanged.connect(self.validate_draft)
        return field

    def basic_field(self, key):
        active = QCheckBox(_(key).replace("&", "&&"))
        self.active_basics[key] = active
        if key == "Nationality":
            field = self.nationality
            field.setFixedWidth(max(130, field.sizeHint().width()))
        elif key == "Stronger Foot":
            field = self.choice(key, [(_("Right"), "Right"), (_("Left"), "Left")], keep="Choose a value")
        else:
            field = self.number(key, (40, 99) if key == "Rating" else E.LIMITS[key])
        field.setEnabled(False)
        self.controls[key] = field, None
        active.setStyleSheet("QCheckBox:checked { color: " + theme.ACCENT + "; }")
        active.toggled.connect(field.setEnabled)
        active.toggled.connect(self.validate_draft)
        cell = QWidget()
        column = self.content_layout(cell)
        column.addWidget(active)
        column.addWidget(field, 0, Qt.AlignLeft)
        return cell

    def ability_field(self, grid, index, key):
        mode = self.choice(key, [(_("Set"), "set"), (_("Increase"), "increase"), (_("Decrease"), "decrease")])
        value = self.number(key, E.LIMITS[key])
        self.controls[key] = mode, value
        value.setFixedWidth(60)
        policy = value.sizePolicy()
        policy.setRetainSizeWhenHidden(True)
        value.setSizePolicy(policy)
        value.hide()

        def changed():
            action = mode.currentData()
            lo, hi = E.LIMITS[key]
            value.setRange(0, hi - lo) if action in ("increase", "decrease") else value.setRange(lo, hi)
            value.clear()
            value.setVisible(action is not None)
            self.validate_draft()

        mode.currentIndexChanged.connect(changed)
        self.place_choice(grid, index, key, mode)
        grid.addWidget(value, index, 2, Qt.AlignLeft)

    def update_pitch(self, *_args):
        levels = [self.controls[pos][0].currentData() for pos in E.POSITIONS]
        colours = {i: POSITION_STATES[level] for i, level in enumerate(levels)}
        markers = {i: "" if level is None else FAMILIARITY[int(level)] for i, level in enumerate(levels)}
        label_colours = {i: position_colour(pos) for i, pos in enumerate(E.POSITIONS)}
        self.position_pitch.show_places(self.position_places, colours=colours, markers=markers, label_colours=label_colours)

    def read_draft(self):
        result, problems = {}, []
        for key, (control, amount) in self.controls.items():
            if key in self.active_basics and not self.active_basics[key].isChecked():
                continue
            numeric = amount if amount is not None else control if isinstance(control, OptionalSpinBox) else None
            choice = control.currentData() if not isinstance(control, OptionalSpinBox) else None
            if key not in self.active_basics and choice is None:
                continue
            value = numeric.draft_value() if numeric is not None else choice
            if numeric is not None:
                if value is None:
                    problems.append(_("Enter a value from %(min)d to %(max)d for %(field)s.") %
                                    {"min": numeric.minimum, "max": numeric.maximum, "field": _(key)})
                if amount is not None:
                    colour = rating_colour(value) if value is not None and choice == "set" else theme.TEXT if value is not None else theme.DANGER
                    style = "color: " + colour
                    if amount.styleSheet() != style:
                        amount.setStyleSheet(style)
            elif value is None:
                problems.append(_("Choose a value for %s.") % _(key))
            result[key] = (choice if amount is not None else "set", value)
        return result, problems

    def validate_draft(self, *_args):
        result, problems = self.read_draft()
        self.enabled_basics.setText(_("Enabled fields: %d") % sum(box.isChecked() for box in self.active_basics.values()))
        self.feedback.setText(problems[0] if problems else "")
        self.feedback.setVisible(bool(problems))
        self.preview_button.setEnabled(self.selected_count > 0 and bool(result) and not problems)

    def operations(self):
        result, problems = self.read_draft()
        return None if problems else result


def bulk_preview(parent, plan, countries, summary=""):
    dialog = QDialog(parent)
    dialog.setObjectName("adddialog")
    dialog.setWindowTitle(_("Preview changes"))
    layout = QVBoxLayout(dialog)
    if summary:
        context = hint(summary)
        context.setTextFormat(Qt.PlainText)
        layout.addWidget(context)
    affected = sum(bool(player.values) for player in plan)
    invalid = sum(bool(player.problems) for player in plan)
    layout.addWidget(hint(_("%(affected)d affected · %(hidden)d hidden · %(invalid)d invalid") % {
        "affected": affected, "hidden": sum(player.hidden for player in plan), "invalid": invalid}))
    table = QTreeWidget()
    table.setHeaderLabels([_("Player / field"), _("Old value"), _("New value"), _("Status")])
    table.header().setSectionResizeMode(0, QHeaderView.Stretch)
    table.setColumnWidth(1, 125)
    table.setColumnWidth(2, 125)
    table.setColumnWidth(3, 225)

    def shown(key, value):
        if key == "Nationality":
            return countries.get(value, value)
        if key in POSITION_NAMES and value in ("0", "1", "2"):
            return FAMILIARITY[int(value)]
        if key in SKILL_NAMES and value in ("0", "1"):
            return _("Yes") if value == "1" else _("No")
        return value

    for player in plan:
        title = "%s (%s)" % (player.name, player.pid or player.ref)
        status = ([_("Hidden by filters")] if player.hidden else []) + player.problems
        if not player.values and not player.problems:
            status.append(_("Unchanged"))
        item = QTreeWidgetItem([title, "", "", " · ".join(status)])
        item.setToolTip(3, "\n".join(status))
        table.addTopLevelItem(item)
        for key, old, new, message in player.detail:
            line = QTreeWidgetItem([_(key), shown(key, old), shown(key, new), message])
            line.setToolTip(3, message)
            item.addChild(line)
        if player.problems or any(detail[3] for detail in player.detail) or len(plan) <= 3:
            item.setExpanded(True)
    layout.addWidget(table, 1)
    buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
    apply = buttons.addButton(_("Apply changes"), QDialogButtonBox.AcceptRole)
    apply.setEnabled(bool(affected) and not invalid)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    dialog.resize(820, 490)
    return dialog.exec() == QDialog.Accepted
