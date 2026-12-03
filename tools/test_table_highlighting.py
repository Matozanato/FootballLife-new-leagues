"""Offline checks for scoped highlighting on informational cells."""
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QColor, QIcon
from PySide6.QtTest import QTest
from PySide6.QtWidgets import (QAbstractItemView, QApplication, QLineEdit, QTableWidget,
                               QTableWidgetItem, QTreeWidgetItem, QVBoxLayout, QWidget)

from modstudio import theme
from modstudio.pages.qualification_presentation import AllocationOverview, AllocationRow, PresetPreview, UefaReview
from modstudio.pickers import LeaguePicker
from modstudio.ui import suppress_cell_highlight


class CellHighlightTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def show(self, view):
        window = QWidget()
        window.setStyleSheet(theme.qss())
        layout = QVBoxLayout(window)
        search = QLineEdit()
        layout.addWidget(search)
        layout.addWidget(view)
        window.resize(560, 260)
        window.show()
        search.setFocus()
        QTest.mouseMove(search, QPoint(5, 5))
        self.qt.processEvents()
        self.addCleanup(window.close)
        return window, search

    def test_allocation_focus_hover_and_status_colors(self):
        view = AllocationOverview()
        view.setAlternatingRowColors(True)
        view.display([AllocationRow(1, "First", "5", "Ready"),
                      AllocationRow(2, "Second", "?", "Plan unavailable", True)])
        _window, search = self.show(view)
        first, second = view.topLevelItem(0), view.topLevelItem(1)
        self.assertEqual(second.foreground(2).color(), QColor("#f5ad40"))
        points = [QPoint(view.viewport().width() - 15, view.visualItemRect(row).center().y())
                  for row in (first, second)]

        def colors():
            image = view.viewport().grab().toImage()
            return [image.pixelColor(point) for point in points]

        normal = colors()
        self.assertNotEqual(*normal)
        view.setCurrentItem(first)
        view.setFocus()
        QTest.keyClick(view, Qt.Key_Down)
        self.assertIs(view.currentItem(), second)
        self.assertEqual(view.selectedItems(), [])
        QTest.mouseMove(view.viewport(), points[1])
        self.qt.processEvents()
        self.assertEqual(colors(), normal)
        search.setFocus()
        self.assertTrue(search.hasFocus())

    def test_table_hover_and_current_cell_preserve_backgrounds(self):
        view = QTableWidget(3, 1)
        for i in range(3):
            view.setItem(i, 0, QTableWidgetItem("Value"))
        view.setAlternatingRowColors(True)
        view.item(2, 0).setBackground(QColor("#987654"))
        _window, search = self.show(view)
        points = [QPoint(70, view.visualItemRect(view.item(i, 0)).center().y()) for i in range(3)]

        def colors():
            image = view.viewport().grab().toImage()
            return [image.pixelColor(point) for point in points]

        normal = colors()
        self.assertNotEqual(normal[0], normal[1])
        QTest.mouseMove(view.viewport(), points[2])
        self.qt.processEvents()
        self.assertNotEqual(colors(), normal)
        QTest.mouseMove(search, QPoint(5, 5))
        suppress_cell_highlight(view)
        self.qt.processEvents()
        self.assertEqual(colors(), normal)
        view.setCurrentCell(2, 0)
        view.setFocus()
        QTest.mouseMove(view.viewport(), points[2])
        self.qt.processEvents()
        self.assertEqual(colors(), normal)
        self.assertEqual(view.selectedItems(), [])

    def test_review_trees_remain_expandable_and_picker_remains_selectable(self):
        for review in (PresetPreview(), UefaReview(QIcon())):
            self.addCleanup(review.close)
            view = review.tree
            parent = QTreeWidgetItem(view, ["Group"])
            child = QTreeWidgetItem(parent, ["Entry"])
            view.setCurrentItem(parent)
            QTest.keyClick(view, Qt.Key_Right)
            self.assertTrue(parent.isExpanded())
            QTest.keyClick(view, Qt.Key_Down)
            self.assertIs(view.currentItem(), child)
            self.assertEqual(view.selectionMode(), QAbstractItemView.NoSelection)
        picker = LeaguePicker()
        self.addCleanup(picker.close)
        self.assertNotEqual(picker.panel.view.selectionMode(), QAbstractItemView.NoSelection)


if __name__ == "__main__":
    unittest.main()
