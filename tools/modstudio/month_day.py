"""Reusable month/day controls using the Builder's fixed, non-leap calendar."""
from PySide6.QtCore import QDate, QEvent, QLocale
from PySide6.QtWidgets import QDateEdit, QLabel, QWidget

import realcal
from . import i18n
from .i18n import _
from .ui import FlowLayout, row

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
