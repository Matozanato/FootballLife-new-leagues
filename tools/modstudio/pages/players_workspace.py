"""Layout and presentation shared by the Players workspace and its editor tabs."""

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QGridLayout, QSizePolicy, QTreeWidget, QWidget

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
        self.columns = 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(6)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Preferred)
        self.reflow(0)

    def minimumSizeHint(self):
        hint = super().minimumSizeHint()
        width = max((max(w.minimumWidth(), w.minimumSizeHint().width()) for w in self.active), default=0)
        return QSize(width, hint.height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.reflow(event.size().width())

    def reflow(self, width=None):
        if width is None:
            width = self.width()
        spacing = self.grid.spacing()
        needed = max(self.preferred_width, self.minimumSizeHint().width())
        columns = max(1, min(self.max_columns, (width + spacing) // (needed + spacing)))
        if columns == self.columns:
            return
        self.columns = columns
        for widget in self.items:
            self.grid.removeWidget(widget)
        for i, widget in enumerate(self.active):
            self.grid.addWidget(widget, i // columns, i % columns, Qt.AlignTop)
        for i in range(self.max_columns):
            self.grid.setColumnStretch(i, int(i < columns))

    def set_active(self, active):
        if active != self.active:
            self.active = active
            self.columns = 0
            self.reflow()


class SquadTree(QTreeWidget):
    dragged_player = None

    def startDrag(self, actions):
        item = self.currentItem()
        if item is None or item.isHidden():
            return
        self.dragged_player = item.data(0, Qt.UserRole)
        try:
            super().startDrag(actions)
        finally:
            self.dragged_player = None
