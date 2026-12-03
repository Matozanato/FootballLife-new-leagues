"""Reusable month/day controls using the Builder's fixed, non-leap calendar."""
from PySide6.QtCore import QDate, QEvent, QLocale
from PySide6.QtWidgets import QComboBox, QDateEdit, QLabel, QSizePolicy, QVBoxLayout, QWidget

import realcal
from . import i18n, theme
from .i18n import _
from .ui import FlowLayout, hint, row

YEAR_START = QDate(2026, 1, 1)


class MonthDayEdit(QDateEdit):
    def __init__(self, day, first=0, last=364):
        super().__init__(YEAR_START.addDays(day))
        self.setLocale(QLocale(i18n.CODE))
        self.setDisplayFormat("MMM d")
        self.setCalendarPopup(True)
        self.setDateRange(YEAR_START.addDays(first), YEAR_START.addDays(last))

    def month_day(self):
        return self.date().toString("MM-dd")

    def day(self):
        return realcal.day(self.month_day())

def month_day_row(text, field, label_width=0):
    label = QLabel(text)
    label.setMinimumWidth(label_width)
    label.setBuddy(field)
    field.setAccessibleName(text)
    return row(label, field, stretch=False)


class DateRows(QWidget):
    """Reserve the wrapped rows' height even when an enclosing form ignores height-for-width."""
    def __init__(self):
        super().__init__()
        self.rows = FlowLayout(self, columns=2)

    def event(self, event):
        result = super().event(event)
        if event.type() in (QEvent.Resize, QEvent.Show, QEvent.LayoutRequest):
            height = self.rows.heightForWidth(self.width())
            if self.minimumHeight() != height:
                self.setMinimumHeight(height)
        return result


def cup_date_mode_row(mode, *actions):
    controls = QWidget()
    layout = FlowLayout(controls)
    label = QLabel(_("Cup dates"))
    label.setBuddy(mode)
    layout.addWidget(label)
    layout.addWidget(mode)
    for action in actions:
        layout.addWidget(action)
    return controls


class CupDateEditor(QWidget):
    """Six phase dates in season order, or the cup's existing default schedule."""
    def __init__(self, saved, defaults):
        super().__init__()
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        self.saved = list(saved or [])
        self.edited = False
        self.date_fields = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)
        self.mode = QComboBox()
        self.mode.setAccessibleName(_("Scheduling mode"))
        self.mode.addItem(_("Automatic (recommended)"), False)
        self.mode.addItem(_("Custom dates"), True)
        self.mode.setCurrentIndex(int(bool(self.saved)))
        layout.addWidget(cup_date_mode_row(self.mode))
        self.custom = QWidget()
        custom_layout = QVBoxLayout(self.custom)
        custom_layout.setContentsMargins(0, 0, 0, 0)
        custom_layout.setSpacing(4)
        self.warning = hint(_("Saved dates are invalid. Edit the dates or switch to automatic scheduling."))
        self.warning.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        self.warning.setStyleSheet("color: %s;" % theme.WARN)
        custom_layout.addWidget(self.warning)
        self.dates = DateRows()
        custom_layout.addWidget(self.dates)
        self.invalid_saved = bool(self.saved) and len(self.saved) != len(defaults)
        phases = (_("First round"), _("Second round"), _("Third round"), _("Quarter-final"), _("Semi-final"), _("Final"))
        label_width = max(self.fontMetrics().horizontalAdvance(title) for title in phases)
        for index, (title, default) in enumerate(zip(phases, defaults)):
            day = default
            if index < len(self.saved):
                try:
                    day = realcal.day(self.saved[index])
                except (ValueError, AttributeError, TypeError):
                    self.invalid_saved = True
            field = MonthDayEdit(day)
            field.dateChanged.connect(self.dates_changed)
            self.dates.rows.addWidget(month_day_row(title, field, label_width))
            self.date_fields.append(field)
        layout.addWidget(self.custom)
        self.mode.currentIndexChanged.connect(self.update_mode)
        self.warning.setVisible(self.invalid_saved)
        self.update_mode()

    def dates_changed(self, *_args):
        self.edited = True
        self.warning.hide()

    def update_mode(self, *_args):
        self.custom.setVisible(bool(self.mode.currentData()))
        self.updateGeometry()

    def value(self):
        if not self.mode.currentData():
            return []
        if self.invalid_saved and not self.edited:
            return list(self.saved)
        return [field.month_day() for field in self.date_fields]
