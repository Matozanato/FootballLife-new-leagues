"""Draft, validate and preview squad edits before the Players page changes the recipe."""
from dataclasses import dataclass, field

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QHeaderView,
                               QScrollArea, QSpinBox, QTabWidget, QTreeWidget,
                               QTreeWidgetItem, QVBoxLayout, QWidget)

import lbplayers as P
import playeredit as E
from ..i18n import _, tr
from ..ui import hint, row, section
from .players_workspace import AdaptiveGrid

BASICS = ("Nationality", "Age", "Height (cm)", "Weight (kg)", "Rating", "Stronger Foot",
          "Weak Foot Usage", "Weak Foot Accuracy", "Form", "Injury Resistance", "Playing Style")
ABILITY_NAMES = {name for name, _bit in E.ABILITIES}
SKILL_NAMES = {name for name, _bit in E.SKILLS}
POSITION_NAMES = set(E.POSITIONS)
DISCRETE_FIELDS = SKILL_NAMES | POSITION_NAMES
FAMILIARITY = ("-", "B", "A")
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


class BulkPlayerEditor(QWidget):
    preview = Signal()
    canceled = Signal()

    def __init__(self, countries, ability_groups, skill_groups):
        super().__init__()
        self.countries = {str(key): name for key, name in countries}
        self.controls = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)
        layout.addWidget(section("Bulk edit"))
        self.selection = hint("")
        layout.addWidget(self.selection)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)

        basics = QFormLayout()
        for key in BASICS:
            if key in ("Nationality", "Stronger Foot"):
                choices = countries if key == "Nationality" else [("Right", _("Right")), ("Left", _("Left"))]
                basics.addRow(_(key), self.choice(key, [(name, str(value)) for value, name in choices]))
            else:
                basics.addRow(_(key), self.number(key, (40, 99) if key == "Rating" else E.LIMITS[key]))
        self.add_tab("Basics", basics)

        positions = QFormLayout()
        for name in E.POSITIONS:
            positions.addRow(_(name), self.choice(name, [("A", "2"), ("B", "1"), (_("Unavailable"), "0")]))
        self.add_tab("Positions", positions)

        abilities = QVBoxLayout()
        abilities.addWidget(hint(_("Rating is applied before individual ability adjustments.")))
        abilities.addWidget(self.group_grid(ability_groups, lambda key: self.number(key, E.LIMITS[key], relative=True)))
        abilities.addStretch(1)
        self.add_tab("Abilities", abilities)

        skills = QVBoxLayout()
        groups = [(title, names.split("|")) for title, names in skill_groups]
        skills.addWidget(self.group_grid(groups, lambda key: self.choice(key, [(_("Add"), "1"), (_("Remove"), "0")])))
        skills.addStretch(1)
        self.add_tab("Skills", skills)

        buttons = QDialogButtonBox(QDialogButtonBox.Cancel)
        preview = buttons.addButton(_("Preview changes"), QDialogButtonBox.ActionRole)
        preview.clicked.connect(self.preview.emit)
        buttons.rejected.connect(self.canceled.emit)
        layout.addWidget(buttons)

    def set_selection(self, count, hidden):
        self.selection.setText(_("%(selected)d selected · %(hidden)d hidden") % {"selected": count, "hidden": hidden})

    def add_tab(self, title, layout):
        body = QWidget()
        body.setLayout(layout)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(body)
        scroll.setFrameShape(QScrollArea.NoFrame)
        self.tabs.addTab(scroll, _(title))

    def group_grid(self, groups, make):
        cards = []
        for title, names in groups:
            card = QWidget()
            column = QVBoxLayout(card)
            column.setContentsMargins(0, 0, 0, 0)
            column.addWidget(section(title))
            form = QFormLayout()
            form.setRowWrapPolicy(QFormLayout.WrapLongRows)
            for key in names:
                form.addRow(_(key), make(key))
            column.addLayout(form)
            cards.append(card)
        return AdaptiveGrid(cards, 265)

    def choice(self, key, choices):
        combo = QComboBox()
        combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        combo.setMinimumContentsLength(13)
        combo.addItem(_("Unchanged"), None)
        for text, value in choices:
            combo.addItem(text, value)
        self.controls[key] = combo, None
        return combo

    def number(self, key, bounds, *, relative=False):
        choices = [(_("Set value"), "set")]
        if relative:
            choices += [(_("Increase by"), "increase"), (_("Decrease by"), "decrease")]
        combo = self.choice(key, choices)
        spin = QSpinBox()
        spin.setFixedWidth(69)

        def update():
            mode = combo.currentData()
            lo, hi = bounds
            spin.setRange(0, hi - lo) if mode in ("increase", "decrease") else spin.setRange(lo, hi)
            spin.setEnabled(mode is not None)

        combo.currentIndexChanged.connect(update)
        update()
        self.controls[key] = combo, spin
        return row(combo, spin, stretch=False)

    def operations(self):
        result = {}
        for key, (combo, spin) in self.controls.items():
            choice = combo.currentData()
            if choice is not None:
                if spin is not None:
                    spin.interpretText()
                result[key] = (choice, spin.value()) if spin is not None else ("set", choice)
        return result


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
