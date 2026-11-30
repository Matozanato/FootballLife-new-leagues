"""Layout and presentation shared by the Players workspace and its editor tabs."""

from PySide6.QtCore import QItemSelection, QItemSelectionModel, QSignalBlocker, QSize, Qt
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import QGridLayout, QSizePolicy, QTreeWidget, QTreeWidgetItem, QWidget

from .. import theme


def rating_colour(value):
    if value >= 90:
        return "#72D6AD"
    if value >= 80:
        return "#AFD99A"
    if value >= 70:
        return "#E3CA78"
    if value >= 60:
        return "#E8AA79"
    return "#D99598"


def position_colour(position):
    if position == "GK":
        return "#E7BE73"
    if position in ("CB", "LB", "RB"):
        return "#85BAEC"
    if position in ("DMF", "CMF", "LMF", "RMF", "AMF"):
        return "#8CC9A3"
    if position in ("LWF", "RWF", "SS", "CF"):
        return "#DC999E"
    return theme.SUBTLE


class AdaptiveGrid(QWidget):
    """Reflow fields without replacing widgets or changing their stored signal connections."""

    def __init__(self, items, preferred_width, max_columns=3):
        super().__init__()
        self.items = list(items)
        self.active = self.items
        self.preferred_width = preferred_width
        self.max_columns = max_columns
        self.fit_all = False
        self._layout_columns = 0
        self.columns = 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(6)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.reflow(0)

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        return QSize(max(self.item_minimum_widths(), default=0), hint.height())

    def item_minimum_widths(self):
        return [max(widget.minimumWidth(), widget.minimumSizeHint().width()) for widget in self.active]

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow(event.size().width())

    def reflow(self, width=None):
        if width is None:
            width = self.width()
        spacing = self.grid.spacing()
        widths = [max(self.preferred_width, w) + spacing for w in self.item_minimum_widths()]
        needed = max(widths, default=self.preferred_width + spacing)
        columns = max(1, min(self.max_columns, (width + spacing) // needed))
        if self.fit_all and 0 < len(widths) <= self.max_columns and sum(widths) <= width + spacing:
            columns = len(widths)
        if columns == self.columns:
            return
        self.columns = columns
        while self.grid.count():
            self.grid.takeAt(0)
        for i, widget in enumerate(self.active):
            self.grid.addWidget(widget, i // columns, i % columns, Qt.AlignTop)
            widget.show()
        for i in range(max(columns, self._layout_columns)):
            self.grid.setColumnStretch(i, int(i < columns))
        self._layout_columns = columns

    def set_column_limit(self, columns, *, preferred_width=None, fit_all=False):
        self.max_columns = columns
        self.fit_all = fit_all
        if preferred_width is not None:
            self.preferred_width = preferred_width
        self.reflow()

    def set_active(self, active):
        if active != self.active:
            self.active = active
            self.columns = 0
            self.reflow()


class SquadItem(QTreeWidgetItem):
    def __lt__(self, other):
        column = self.treeWidget().sortColumn()
        if column in (0, 1, 4, 5, 8):
            left, right = self.text(column), other.text(column)
            left = int(left) if left.isdecimal() else (99 if column == 0 else -1)
            right = int(right) if right.isdecimal() else (99 if column == 0 else -1)
            if column == 0:
                return (bool(self.data(0, Qt.UserRole + 2)), left) < (bool(other.data(0, Qt.UserRole + 2)), right)
            return left < right
        return self.text(column).casefold() < other.text(column).casefold()


class SquadTree(QTreeWidget):
    dragged_player = None

    def keyPressEvent(self, event):
        if event.matches(QKeySequence.SelectAll):
            self.selectAll()
            event.accept()
        else:
            super().keyPressEvent(event)

    def setCurrentItem(self, item, column=0, command=QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Rows):
        super().setCurrentItem(item, column, command)

    def items(self):
        return (self.topLevelItem(i) for i in range(self.topLevelItemCount()))

    def selectAll(self):
        selection = QItemSelection()
        for item in self.items():
            if not item.isHidden():
                index = self.indexFromItem(item)
                selection.select(index, index)
        self.selectionModel().select(selection, QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Rows)

    def restore_selection(self, keys):
        selection = QItemSelection()
        for item in self.items():
            if item.data(0, Qt.UserRole) in keys:
                index = self.indexFromItem(item)
                selection.select(index, index)
        with QSignalBlocker(self):
            self.selectionModel().select(selection, QItemSelectionModel.ClearAndSelect | QItemSelectionModel.Rows)

    def startDrag(self, actions):
        selected = [item for item in self.items() if item.isSelected()]
        item = selected[0] if len(selected) == 1 else None
        if item is None or item.isHidden():
            return
        self.dragged_player = item.data(0, Qt.UserRole)
        try:
            super().startDrag(actions)
        finally:
            self.dragged_player = None
