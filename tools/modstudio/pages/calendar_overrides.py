"""Visual date overrides for the Apertura/Clausura calendar."""
from copy import deepcopy

from PySide6.QtCore import QEvent, QLocale, Qt, QTimer, Signal
from PySide6.QtWidgets import QComboBox, QGridLayout, QLabel, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget

import leaguebuilder as B
import realcal
from .. import i18n, theme
from ..i18n import _, tr
from ..month_day import DateRows, MonthDayEdit, YEAR_START, cup_date_mode_row, month_day_row
from ..ui import FlowLayout, hint, row

FIRST_DAY, LAST_DAY = 1, 363


def phase_labels():
    return {
        "apertura": _("Apertura regular season"), "clausura": _("Clausura regular season"),
        "groups_apertura": _("Apertura play-off groups"), "groups_clausura": _("Clausura play-off groups"),
        "final_apertura": _("Apertura final"), "final_clausura": _("Clausura final"),
        "grand_final": _("Grand final"), "cup": _("National cup"), "supercup": _("Super cup"),
    }


class SchedulingContent(QWidget):
    """Propagate wrapped content height through the enclosing form after visibility changes."""
    def event(self, event):
        result = super().event(event)
        if event.type() in (QEvent.Resize, QEvent.Show, QEvent.LayoutRequest):
            self.refresh_height()
        return result

    def refresh_height(self):
        layout = self.layout()
        if layout is not None:
            height = max(layout.minimumSize().height(), layout.heightForWidth(self.width()))
            if height != self.minimumHeight():
                self.setMinimumHeight(height)


class PhaseCell(QLabel):
    def __init__(self, text):
        super().__init__(text)
        self.setWordWrap(True)
        self.setContentsMargins(5, 3, 5, 3)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.setMinimumHeight(self.heightForWidth(event.size().width()))


class CalendarOverrides(SchedulingContent):
    changed = Signal()
    day_bounds = FIRST_DAY, LAST_DAY

    def __init__(self, overrides, suggested_dates, cup_phase=None):
        super().__init__()
        self.overrides = overrides
        self.cup_phase = cup_phase
        self.suggested_dates = suggested_dates
        self.phases = {}
        self.editing = None
        self.date_fields = []
        self.phase_buttons = {}
        self.unavailable_reason = ""
        self.labels = phase_labels()
        layout = self.stack(self)
        self.mode = QComboBox()
        self.mode.setAccessibleName(_("Scheduling mode"))
        self.mode.addItem(_("Automatic (recommended)"), False)
        self.mode.addItem(_("Custom calendar overrides"), True)
        self.mode.setCurrentIndex(int(bool(self.saved_overrides())))
        self.reset_button = QPushButton(_("Reset to automatic"))
        if cup_phase:
            layout.addWidget(cup_date_mode_row(self.mode, self.reset_button))
        else:
            mode_actions = FlowLayout()
            mode_actions.addWidget(self.mode)
            mode_actions.addWidget(self.reset_button)
            layout.addLayout(mode_actions)
        self.note = hint("")
        self.note.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        layout.addWidget(self.note)
        self.custom = SchedulingContent()
        custom = self.stack(self.custom)
        layout.addWidget(self.custom)
        self.overview = SchedulingContent()
        self.overview.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self.overview_rows = QGridLayout(self.overview)
        self.overview_rows.setContentsMargins(0, 0, 0, 0)
        self.overview_rows.setSpacing(0)
        self.overview_rows.setColumnStretch(0, 2)
        self.overview_rows.setColumnStretch(2, 1)
        self.overview_rows.setAlignment(Qt.AlignTop)
        custom.addWidget(self.overview)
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
        self.remove_dates = QPushButton(_("Remove"))
        self.remove_dates.setAutoDefault(False)
        self.remove_dates.clicked.connect(lambda: self.remove_phase(self.editing))
        edit_layout.addWidget(row(self.apply_dates, self.cancel_dates, self.remove_dates, "stretch", stretch=False))
        custom.addWidget(self.editor)
        for button in (self.reset_button, self.apply_dates, self.cancel_dates):
            button.setAutoDefault(False)
        self.mode.currentIndexChanged.connect(self.update_mode)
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

    def set_phases(self, phases, unavailable_reason=""):
        phases = {key: count for key, count in phases.items() if self.owns_phase(key)}
        if phases != self.phases:
            self.phases = phases
            self.update_overview()
        self.unavailable_reason = unavailable_reason
        self.update_mode()

    def update_mode(self, *_args):
        manual = bool(self.mode.currentData())
        available = bool(self.phases)
        self.custom.setVisible(manual)
        self.mode.setEnabled(available or bool(self.saved_overrides()))
        self.note.setText(self.unavailable_reason if not available and self.unavailable_reason else
                          _("Custom dates replace the automatic schedule for selected phases only.")
                          if manual else _("Build schedules all matches automatically."))
        self.reset_button.setVisible(manual)
        if self.editing is not None:
            self.validate_dates()
        self.editor.setVisible(manual and self.editing is not None)
        self.remove_dates.setVisible(self.editing in self.overrides)
        for button in self.phase_buttons.values():
            button.setEnabled(self.editing is None)
        # Visibility changes must invalidate both enclosing layouts, bottom-up.
        for container in (self.custom, self):
            container.layout().invalidate()
            container.refresh_height()
            container.updateGeometry()

    def update_overview(self):
        while self.overview_rows.count():
            item = self.overview_rows.takeAt(0)
            item.widget().hide()
            item.widget().deleteLater()
        self.phase_buttons.clear()
        keys = dict.fromkeys((*self.phases, *self.saved_overrides()))
        self.overview.setVisible(bool(keys))
        if not keys:
            return
        for col, title in enumerate((_("Phase"), _("Dates required"), _("Status"))):
            label = PhaseCell(title)
            font = label.font()
            font.setBold(True)
            label.setFont(font)
            self.overview_rows.addWidget(label, 0, col)
        locale = QLocale(i18n.CODE)
        for index, key in enumerate(keys, 1):
            count = self.phases.get(key)
            saved = key in self.overrides
            status = _("Unavailable") if count is None else _("Custom") if saved else _("Automatic")
            title = self.labels.get(key, key)
            color = theme.ROW if index % 2 else theme.ROW_ALT
            for col, value in enumerate((title, str(count) if count is not None else "\u2014", status)):
                label = PhaseCell(value)
                label.setStyleSheet(f"background-color: {color};")
                if col == 2 and saved:
                    days = self.overrides[key]
                    if isinstance(days, (tuple, list)):
                        label.setToolTip(", ".join(locale.toString(YEAR_START.addDays(day), "MMM d")
                                                   if type(day) is int and FIRST_DAY <= day <= LAST_DAY else str(day)
                                                   for day in days))
                self.overview_rows.addWidget(label, index, col)
            button = QPushButton(_("Edit") if count is not None else _("Remove"))
            button.setAutoDefault(False)
            button.setAccessibleName(button.text() + " \u00b7 " + title)
            if count is None:
                button.clicked.connect(lambda _checked=False, phase=key: self.remove_phase(phase))
            else:
                button.clicked.connect(lambda _checked=False, phase=key: self.begin_edit(phase))
            self.phase_buttons[key] = button
            action = row(button, stretch=False)
            action.layout().setContentsMargins(4, 2, 4, 2)
            action.setAttribute(Qt.WA_StyledBackground)
            action.setObjectName("calendarPhaseAction")
            action.setStyleSheet(f"QWidget#calendarPhaseAction {{ background-color: {color}; }}")
            self.overview_rows.addWidget(action, index, 3)

    def remove_phase(self, phase):
        if self.editing == phase:
            self.finish_edit()
        self.overrides.pop(phase, None)
        self.update_overview()
        self.update_mode()
        self.changed.emit()

    def reset(self):
        self.finish_edit()
        for phase in self.saved_overrides():
            del self.overrides[phase]
        self.mode.setCurrentIndex(0)
        self.update_overview()
        self.update_mode()
        self.changed.emit()

    def begin_edit(self, phase):
        if phase not in self.phases:
            return
        self.editing = phase
        count = self.phases[phase]
        self.edit_title.setText(f"{self.labels[phase]} \u00b7 " + _("Dates required: %d") % count)
        saved = self.overrides.get(phase, [])
        saved = saved if isinstance(saved, (list, tuple)) else []
        defaults = self.suggested_dates().get(phase, [])
        for index in range(count):
            first, last = self.day_bounds
            fallback = defaults[index] if index < len(defaults) else first
            day = saved[index] if index < len(saved) else fallback
            day = self.initial_day(day, fallback)
            field = MonthDayEdit(day, first, last)
            field.dateChanged.connect(self.validate_dates)
            self.edit_form.addWidget(month_day_row(self.date_label(index), field))
            self.date_fields.append(field)
        self.update_mode()
        parent = self.parentWidget()
        while parent is not None and not isinstance(parent, QScrollArea):
            parent = parent.parentWidget()
        if parent is not None:
            QTimer.singleShot(0, self, lambda: parent.ensureWidgetVisible(self.edit_title, 0, 8))

    def initial_day(self, day, fallback):
        first, last = self.day_bounds
        return day if isinstance(day, int) and first <= day <= last else fallback

    def date_label(self, index):
        return _("Matchday %d") % (index + 1)

    def date_problem(self, days):
        return _("Choose different dates in chronological order.") if days != sorted(set(days)) else ""

    def edited_days(self):
        return [field.day() for field in self.date_fields]

    def validate_dates(self, *_args):
        days = self.edited_days()
        if self.phases.get(self.editing) != len(days):
            problem = _("This phase changed. Cancel and reopen it to edit the required dates.")
        else:
            problem = self.date_problem(days)
        self.validation.setText(problem)
        self.validation.setVisible(bool(problem))
        self.apply_dates.setEnabled(not problem)

    def save_dates(self):
        if self.apply_dates.isEnabled() and self.editing is not None:
            self.overrides[self.editing] = self.edited_days()
            self.finish_edit()
            self.update_overview()
            self.update_mode()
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

class CupRoundDates(CalendarOverrides):
    """The shared scheduling interface for a cup whose recipe stores six MM-DD strings."""
    day_bounds = 0, 364

    def __init__(self, saved, defaults, phase_title, validate):
        self.rounds = (_("First round"), _("Second round"), _("Third round"),
                       _("Quarter-final"), _("Semi-final"), _("Final"))
        self.validate_cup = validate
        super().__init__({"cup": list(saved)} if saved else {}, lambda: {"cup": defaults}, cup_phase="cup")
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self.labels["cup"] = phase_title
        self.set_phases({"cup": len(defaults)})

    def initial_day(self, day, fallback):
        if isinstance(day, str):
            try:
                day = realcal.day(day)
            except ValueError:
                day = fallback
        return super().initial_day(day, fallback)

    def date_label(self, index):
        return self.rounds[index]

    def edited_days(self):
        return [field.month_day() for field in self.date_fields]

    def date_problem(self, days):
        try:
            self.validate_cup(days)
        except B.BuildError as error:
            return tr(str(error))
        return ""

    def value(self):
        return super().value().get("cup", [])
