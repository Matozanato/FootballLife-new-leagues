"""Visual date overrides for the Apertura/Clausura calendar."""
from copy import deepcopy

from PySide6.QtCore import QEvent, QLocale, QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import QComboBox, QPushButton, QSizePolicy, QToolButton, QVBoxLayout, QWidget

import leaguebuilder as B
from .. import i18n, theme
from ..i18n import _
from ..month_day import DateRows, MonthDayEdit, YEAR_START, month_day_row
from ..ui import FlowLayout, hint, row

FIRST_DAY, LAST_DAY = 1, 363


def phase_labels():
    return {
        "apertura": _("Apertura regular season"), "clausura": _("Clausura regular season"),
        "groups_apertura": _("Apertura play-off groups"), "groups_clausura": _("Clausura play-off groups"),
        "final_apertura": _("Apertura final"), "final_clausura": _("Clausura final"),
        "grand_final": _("Grand final"), "cup": _("National cup"), "supercup": _("Super cup"),
    }


class PhaseOverview(QWidget):
    """Keep phase rows at their full height when an expanded detail changes the layout."""
    def event(self, event):
        result = super().event(event)
        layout = self.layout()
        if layout is not None and event.type() in (QEvent.Resize, QEvent.Show, QEvent.LayoutRequest):
            height = max(layout.minimumSize().height(), layout.heightForWidth(self.width()))
            if height != self.minimumHeight():
                self.setMinimumHeight(height)
        return result


class CalendarOverrides(QWidget):
    changed = Signal()

    def __init__(self, overrides, suggested_dates, cup_phase=None):
        super().__init__()
        self.overrides = overrides
        self.cup_phase = cup_phase
        self.suggested_dates = suggested_dates
        self.phases = {}
        self.editing = None
        self.date_fields = []
        self.expanded_phases = set()
        self.labels = phase_labels()
        layout = self.stack(self)
        self.mode = QComboBox()
        self.mode.setAccessibleName(_("Scheduling mode"))
        self.mode.addItem(_("Automatic (recommended)"), False)
        self.mode.addItem(_("Custom calendar overrides"), True)
        self.mode.setCurrentIndex(int(bool(self.saved_overrides())))
        self.reset_button = QPushButton(_("Reset to automatic"))
        mode_actions = FlowLayout()
        mode_actions.addWidget(self.mode)
        mode_actions.addWidget(self.reset_button)
        layout.addLayout(mode_actions)
        self.note = hint("")
        self.note.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        layout.addWidget(self.note)
        self.custom = QWidget()
        custom = self.stack(self.custom)
        layout.addWidget(self.custom)
        self.overview = PhaseOverview()
        self.overview.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self.overview_rows = self.stack(self.overview)
        self.overview_rows.setAlignment(Qt.AlignTop)
        custom.addWidget(self.overview)
        self.phase = QComboBox()
        self.phase.setAccessibleName(_("Competition phase"))
        self.edit_button = QPushButton(_("Edit dates"))
        self.phase_actions = QWidget()
        phase_buttons = FlowLayout(self.phase_actions)
        phase_buttons.addWidget(self.phase)
        self.phase.setVisible(cup_phase is None)
        phase_buttons.addWidget(self.edit_button)
        custom.addWidget(self.phase_actions)
        self.editor = QWidget()
        edit_layout = self.stack(self.editor)
        self.edit_title = self.description("")
        edit_layout.addWidget(self.edit_title)
        self.date_rows = DateRows()
        self.edit_form = self.date_rows.rows
        edit_layout.addWidget(self.date_rows)
        self.validation = self.description("")
        self.validation.setStyleSheet("color: %s;" % theme.WARN)
        edit_layout.addWidget(self.validation)
        self.apply_dates = QPushButton(_("Apply dates"))
        self.cancel_dates = QPushButton(_("Cancel"))
        edit_layout.addWidget(row(self.apply_dates, self.cancel_dates, "stretch", stretch=False))
        custom.addWidget(self.editor)
        for button in (self.edit_button, self.reset_button, self.apply_dates, self.cancel_dates):
            button.setAutoDefault(False)
        self.mode.currentIndexChanged.connect(self.update_mode)
        self.edit_button.clicked.connect(self.begin_edit)
        self.reset_button.clicked.connect(self.reset)
        self.cancel_dates.clicked.connect(self.finish_edit)
        self.apply_dates.clicked.connect(self.save_dates)
        self.update_overview()
        self.update_mode()

    @staticmethod
    def description(text):
        label = hint(text)
        label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        return label

    @staticmethod
    def stack(widget):
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        return layout

    def owns_phase(self, phase):
        return phase == self.cup_phase if self.cup_phase else phase not in ("cup", "supercup")

    def saved_overrides(self):
        return {phase: dates for phase, dates in self.overrides.items() if self.owns_phase(phase)}

    def set_phases(self, phases):
        phases = {key: count for key, count in phases.items() if self.owns_phase(key)}
        if phases == self.phases:
            return
        self.phases = phases
        selected = self.phase.currentData()
        with QSignalBlocker(self.phase):
            self.phase.clear()
            for key, count in phases.items():
                self.phase.addItem(self.labels[key], key)
            self.phase.setCurrentIndex(max(0, self.phase.findData(selected)))
        self.update_overview()
        self.update_mode()

    def update_mode(self, *_args):
        manual = bool(self.mode.currentData())
        available = bool(self.phases)
        self.custom.setVisible(manual)
        self.mode.setEnabled(available or bool(self.saved_overrides()))
        self.note.setText(
            _("Custom dates replace the automatic schedule for selected phases only.")
            if manual else _("Build schedules all matches automatically."))
        if not available:
            self.note.setText(_("Custom dates require a February to December Apertura & Clausura league with two play-off groups of four, a grand final and one meeting per opponent."))
        self.phase_actions.setVisible(available)
        self.reset_button.setVisible(manual)
        if self.editing is not None:
            self.validate_dates()
        self.editor.setVisible(manual and self.editing is not None)
        self.edit_button.setEnabled(self.editing is None)
        self.phase.setEnabled(self.editing is None)

    def update_overview(self):
        while self.overview_rows.count():
            item = self.overview_rows.takeAt(0)
            item.widget().hide()
            item.widget().deleteLater()
        keys = dict.fromkeys((*self.phases, *self.saved_overrides()))
        for key in keys:
            count = self.phases.get(key)
            days = self.overrides.get(key)
            if count is None:
                status = _("Saved override is unavailable with these settings.")
            elif key in self.overrides:
                status = _("Manual dates: %(actual)d/%(expected)d") % {
                    "actual": len(days) if isinstance(days, (list, tuple)) else 0, "expected": count}
            else:
                status = _("Automatic") + " \u00b7 " + _("Dates required: %d") % count
            title = f"{self.labels.get(key, key)} \u00b7 {status}"
            label = self.description(title)
            if key not in self.overrides:
                self.overview_rows.addWidget(label)
                continue
            locale = QLocale(i18n.CODE)
            dates = hint(", ".join(locale.toString(YEAR_START.addDays(day), "MMM d")
                                   if type(day) is int and FIRST_DAY <= day <= LAST_DAY else str(day)
                                   for day in days) if isinstance(days, (list, tuple)) else str(days))
            dates.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
            expand = QToolButton()
            expand.setCheckable(True)
            expand.setAccessibleName(self.labels.get(key, key))
            expand.setChecked(key in self.expanded_phases)

            def toggle(checked, phase=key, button=expand, detail=dates):
                button.setArrowType(Qt.DownArrow if checked else Qt.RightArrow)
                detail.setVisible(checked)
                if checked:
                    self.expanded_phases.add(phase)
                else:
                    self.expanded_phases.discard(phase)

            toggle(expand.isChecked())
            expand.toggled.connect(toggle)
            remove = QPushButton(_("Remove"))
            remove.setAutoDefault(False)
            remove.setAccessibleName(_("Remove") + " \u00b7 " + self.labels.get(key, key))
            remove.clicked.connect(lambda _checked=False, phase=key: self.remove_phase(phase))
            summary = row(expand, label, remove, stretch=False)
            summary.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
            summary.layout().setStretch(1, 1)
            self.overview_rows.addWidget(summary)
            self.overview_rows.addWidget(dates)

    def remove_phase(self, phase):
        if self.editing == phase:
            self.finish_edit()
        self.overrides.pop(phase, None)
        self.update_overview()
        self.changed.emit()

    def reset(self):
        self.finish_edit()
        for phase in self.saved_overrides():
            del self.overrides[phase]
        self.mode.setCurrentIndex(0)
        self.update_overview()
        self.update_mode()
        self.changed.emit()

    def begin_edit(self):
        phase = self.phase.currentData()
        if phase not in self.phases:
            return
        self.editing = phase
        count = self.phases[phase]
        self.edit_title.setText(f"{self.labels[phase]} \u00b7 " + _("Dates required: %d") % count)
        saved = self.overrides.get(phase, [])
        saved = saved if isinstance(saved, (list, tuple)) else []
        defaults = self.suggested_dates().get(phase, [])
        for index in range(count):
            fallback = defaults[index] if index < len(defaults) else FIRST_DAY
            day = saved[index] if index < len(saved) else fallback
            if not isinstance(day, int) or not FIRST_DAY <= day <= LAST_DAY:
                day = fallback
            field = MonthDayEdit(day, FIRST_DAY, LAST_DAY)
            field.dateChanged.connect(self.validate_dates)
            self.edit_form.addWidget(month_day_row(_("Matchday %d") % (index + 1), field))
            self.date_fields.append(field)
        self.update_mode()

    def edited_days(self):
        return [field.day() for field in self.date_fields]

    def validate_dates(self, *_args):
        days = self.edited_days()
        if self.phases.get(self.editing) != len(days):
            problem = _("This phase changed. Cancel and reopen it to edit the required dates.")
        elif days != sorted(set(days)):
            problem = _("Choose different dates in chronological order.")
        else:
            problem = ""
        self.validation.setText(problem)
        self.validation.setVisible(bool(problem))
        self.apply_dates.setEnabled(not problem)

    def save_dates(self):
        if self.apply_dates.isEnabled() and self.editing is not None:
            self.overrides[self.editing] = self.edited_days()
            self.finish_edit()
            self.update_overview()
            self.changed.emit()

    def finish_edit(self):
        self.editing = None
        self.date_fields.clear()
        while self.edit_form.count():
            field_row = self.edit_form.takeAt(0).widget()
            field_row.hide()
            field_row.deleteLater()
        self.update_mode()

    def value(self):
        return deepcopy(self.saved_overrides()) if self.mode.currentData() else {}
