"""Reusable month/day controls using the Builder's fixed, non-leap calendar."""
from PySide6.QtCore import QDate, QLocale
from PySide6.QtWidgets import QDateEdit

import realcal
from . import i18n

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
