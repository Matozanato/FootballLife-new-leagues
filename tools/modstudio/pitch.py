"""A pitch with a formation on it: the eleven places, each with its role and optionally a name.

Places are mktactics' (place, role, depth, width): depth 3 (the goal line) .. 46 (up front),
width 0 (left) .. 100 (right) as the team attacks -- drawn attacking up the widget, or, when the
widget is wider than tall, attacking to the right (room for the names under a squad list)."""
from PySide6.QtCore import Qt, QMimeData, QPointF, QRectF, QSize, Signal
from PySide6.QtGui import QColor, QDrag, QFont, QFontMetrics, QPainter, QPen
from dataclasses import dataclass
from PySide6.QtWidgets import QComboBox, QLabel, QSizePolicy, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget

import mktactics
import lbplayers
from . import theme
from .i18n import _
from .pickers import PopupPicker, Results, search_text

GRASS, GRASS2, LINE = "#2E6B3A", "#2A6235", "#CFE3D2"
DEPTH = 50.0

# where the engine's fixed 4-2-3-1 (lbplayers.LINEUP) stands, for a club with no formation of its own
_SPOTS = {"GK": [(3, 50)], "CB": [(10, 38), (10, 62)], "RB": [(12, 85)], "LB": [(12, 15)],
          "DMF": [(19, 38), (19, 62)], "RMF": [(31, 85)], "LMF": [(31, 15)], "AMF": [(32, 50)],
          "CF": [(43, 50)]}


def default_places():
    used, out = {}, []
    for n, role in enumerate(lbplayers.LINEUP):
        k = used.get(role, 0)
        used[role] = k + 1
        d, w = _SPOTS[role][k]
        out.append((n, mktactics.ROLES.index(role), d, w))
    return out


class Pitch(QWidget):
    """the formation; clicking a place emits picked(place). With draggable on, a place can be
    dragged onto another (swapped(a, b)), and a row of a list dropped on one (dropped(place))"""
    picked = Signal(int)
    swapped = Signal(int, int)
    dropped = Signal(int)
    MIME = "application/x-fl26-place"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.places, self.names, self.mark = default_places(), {}, None
        self.colours, self.markers, self.label_colours = {}, {}, {}
        self.hover, self.press, self.draggable = None, None, False
        self.setMinimumSize(220, 250)
        self.setMouseTracking(True)

    def show_places(self, places, names=None, mark=None, *, colours=None, markers=None, label_colours=None):
        self.places = list(places) if places else default_places()
        self.names = names or {}
        self.mark = mark
        self.colours, self.markers = colours or {}, markers or {}
        self.label_colours = label_colours or {}
        self.update()

    def _flat(self):
        return self.width() > self.height() * 1.2

    def _field(self):
        m = 8
        r = QRectF(m, m, self.width() - 2 * m, self.height() - 2 * m)
        if self._flat():
            w = min(r.width(), r.height() * 1.75)
            return QRectF(r.center().x() - w / 2, r.top(), w, r.height())
        h = r.height()
        w = min(r.width(), h * 0.85)                # a little wider than a real pitch: room for names
        return QRectF(r.center().x() - w / 2, r.top(), w, h)

    def _at(self, depth, width):
        f = self._field()
        if self._flat():
            return QPointF(f.left() + f.width() * (0.05 + 0.9 * depth / DEPTH),
                           f.top() + f.height() * (0.06 + 0.78 * width / 100.0))
        return QPointF(f.left() + f.width() * (0.08 + 0.84 * width / 100.0),
                       f.bottom() - f.height() * (0.04 + 0.9 * depth / DEPTH))

    def _rad(self):
        f = self._field()
        return max(10.0, min(f.width(), f.height()) / 22)

    def _label_font(self):
        font = QFont(self.font())
        font.setPointSizeF(max(8.0, font.pointSizeF() - 0.5))
        return font

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        f = self._field()
        p.fillRect(self.rect(), QColor(theme.PANEL))
        flat = self._flat()
        for i in range(8):                          # mown stripes
            if flat:
                band = QRectF(f.left() + f.width() * i / 8, f.top(), f.width() / 8, f.height())
            else:
                band = QRectF(f.left(), f.top() + f.height() * i / 8, f.width(), f.height() / 8)
            p.fillRect(band, QColor(GRASS if i % 2 else GRASS2))
        p.setPen(QPen(QColor(LINE), 1.2))
        p.drawRect(f)
        if flat:
            p.drawLine(QPointF(f.center().x(), f.top()), QPointF(f.center().x(), f.bottom()))
            p.drawEllipse(f.center(), f.height() * 0.14, f.height() * 0.14)
            for left in (True, False):              # penalty and goal areas
                bw, bh = f.width() * 0.15, f.height() * 0.58
                x = f.left() if left else f.right() - bw
                p.drawRect(QRectF(x, f.center().y() - bh / 2, bw, bh))
                gw, gh = f.width() * 0.055, f.height() * 0.26
                x = f.left() if left else f.right() - gw
                p.drawRect(QRectF(x, f.center().y() - gh / 2, gw, gh))
        else:
            p.drawLine(QPointF(f.left(), f.center().y()), QPointF(f.right(), f.center().y()))
            p.drawEllipse(f.center(), f.width() * 0.14, f.width() * 0.14)
        for top in (() if flat else (True, False)):     # penalty and goal areas
            bw, bh = f.width() * 0.58, f.height() * 0.15
            y = f.top() if top else f.bottom() - bh
            p.drawRect(QRectF(f.center().x() - bw / 2, y, bw, bh))
            gw, gh = f.width() * 0.26, f.height() * 0.055
            y = f.top() if top else f.bottom() - gh
            p.drawRect(QRectF(f.center().x() - gw / 2, y, gw, gh))
        small = self._label_font()
        bold = QFont(small)
        bold.setBold(True)
        rad = self._rad()
        fm = QFontMetrics(small)
        line = fm.height()
        spots = [self._at(d, w) for _p, _r, d, w in self.places]
        for n, (place, role, depth, width) in enumerate(self.places):
            c = spots[n]
            # a label is as wide as the gap to the nearest place beside it, so two centre
            # backs side by side do not write their names over each other
            room = min([abs(o.x() - c.x()) for m, o in enumerate(spots)
                        if m != n and abs(o.y() - c.y()) < rad + 2 * line] + [170.0]) - 6
            on = place == self.mark or place == self.hover
            colour = self.colours.get(place)
            p.setPen(QPen(QColor("#FFFFFF" if on else "#10301A"), 2 if on else 1))
            p.setBrush(QColor(colour or (theme.WARN if role == 0 else (theme.ACCENT if on else "#F2F5F3"))))
            p.drawEllipse(c, rad, rad)
            p.setFont(bold)
            p.setPen(QColor("#FFFFFF" if not colour and (on or role == 0) else "#10301A"))
            p.drawText(QRectF(c.x() - rad, c.y() - rad, 2 * rad, 2 * rad),
                       Qt.AlignCenter, self.markers.get(place, str(place)))
            label = mktactics.ROLES[role]
            name = self.names.get(place)
            p.setFont(small)
            if flat:
                # one line, the role and the surname: the places of a line stand close one under
                # the other; the label may reach the circle of the nearest place beside it
                gap = min([abs(o.x() - c.x()) for m, o in enumerate(spots)
                           if m != n and abs(o.y() - c.y()) < rad + line] + [120.0])
                room = 2 * (gap - rad) - 8
                if name:
                    label = fm.elidedText(label + " " + name.split()[-1], Qt.ElideRight, int(max(room, 2 * rad)))
                box = QRectF(c.x() - room / 2 - 20, c.y() + rad + 1, room + 40, line + 2)
                self._label(p, box, Qt.AlignHCenter | Qt.AlignTop, label, self.label_colours.get(place))
                continue
            if name:
                label += "\n" + fm.elidedText(name, Qt.ElideRight, int(max(room, 2 * rad)))
            if role == 0 and not flat:              # the goalkeeper's label beside him: below is the line
                room = f.right() - c.x() - rad - 4
                box = QRectF(c.x() + rad + 4, c.y() - line, room, 2 * line + 2)
                if name:
                    label = mktactics.ROLES[role] + "\n" + fm.elidedText(name, Qt.ElideRight, int(room))
                self._label(p, box, Qt.AlignLeft | Qt.AlignTop, label, self.label_colours.get(place))
                continue
            box = QRectF(c.x() - room / 2 - 20, c.y() + rad + 1, room + 40, 2 * line + 2)
            self._label(p, box, Qt.AlignHCenter | Qt.AlignTop, label, self.label_colours.get(place))
        p.end()

    @staticmethod
    def _label(p, box, align, text, colour=None):
        """text on a dark plate, so it reads over the grass and the lines"""
        r = p.boundingRect(box, align, text).adjusted(-4, -1, 4, 1)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(10, 25, 15, 170))
        p.drawRoundedRect(r, 4, 4)
        p.setPen(QColor(colour or "#FFFFFF"))
        p.drawText(box, align, text)

    def place_at(self, pos):
        """the place under a point, or None"""
        best = None
        for place, _r, depth, width in self.places:
            c = self._at(depth, width)
            d = (c.x() - pos.x()) ** 2 + (c.y() - pos.y()) ** 2
            if best is None or d < best[0]:
                best = (d, place)
        return best[1] if best and best[0] < (self._rad() * 2.2) ** 2 else None

    def setDraggable(self, on):
        self.draggable = on
        self.setAcceptDrops(on)

    @staticmethod
    def _pos(e):
        return e.position() if hasattr(e, "position") else QPointF(e.pos())

    def mousePressEvent(self, e):
        place = self.place_at(self._pos(e))
        self.press = (place, self._pos(e)) if place is not None else None
        if place is not None and not self.draggable:
            self.picked.emit(place)

    def mouseMoveEvent(self, e):
        if not self.draggable:
            return
        if not self.press:
            self.setCursor(Qt.OpenHandCursor if self.place_at(self._pos(e)) is not None else Qt.ArrowCursor)
            return
        place, at = self.press
        if (self._pos(e) - at).manhattanLength() < 8:
            return
        self.press = None
        drag = QDrag(self)
        mime = QMimeData()
        mime.setData(self.MIME, str(place).encode())
        drag.setMimeData(mime)
        drag.exec(Qt.MoveAction)

    def mouseReleaseEvent(self, e):
        if self.draggable and self.press:
            self.picked.emit(self.press[0])
        self.press = None

    def _accepts(self, e):
        md = e.mimeData()
        return md.hasFormat(self.MIME) or (e.source() is not None and e.source() is not self
                                            and md.hasFormat("application/x-qabstractitemmodeldatalist"))

    def dragEnterEvent(self, e):
        if self._accepts(e):
            e.acceptProposedAction()

    def dragMoveEvent(self, e):
        if not self._accepts(e):
            return
        place = self.place_at(self._pos(e))
        if place != self.hover:
            self.hover = place
            self.update()
        if place is None:
            e.ignore()
        else:
            e.acceptProposedAction()

    def dragLeaveEvent(self, _e):
        self.hover = None
        self.update()

    def dropEvent(self, e):
        place = self.place_at(self._pos(e))
        self.hover = None
        self.update()
        if place is None:
            return
        e.acceptProposedAction()
        md = e.mimeData()
        if md.hasFormat(self.MIME):
            a = int(bytes(md.data(self.MIME)).decode())
            if a != place:
                self.swapped.emit(a, place)
        else:
            self.dropped.emit(place)


class LeagueFormationPitch(Pitch):
    """Responsive landscape preview for the League Editor."""
    ASPECT = 105 / 68
    MARGIN = 8
    MAX_WIDTH = 525

    def __init__(self):
        super().__init__()
        self.setMinimumSize(220, 0)
        self.setMaximumWidth(self.MAX_WIDTH)
        policy = QSizePolicy(QSizePolicy.Preferred, QSizePolicy.Maximum)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def heightForWidth(self, width):
        margin = 2 * self.MARGIN
        return round((min(width, self.MAX_WIDTH) - margin) / self.ASPECT) + margin

    def sizeHint(self):
        return QSize(self.MAX_WIDTH, self.heightForWidth(self.width()))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.setMinimumHeight(self.heightForWidth(event.size().width()))

    def _flat(self):
        return True

    def _field(self):
        field = QRectF(self.rect()).adjusted(self.MARGIN, self.MARGIN, -self.MARGIN, -self.MARGIN)
        width = min(field.width(), field.height() * self.ASPECT)
        height = width / self.ASPECT
        return QRectF(field.center().x() - width / 2, field.center().y() - height / 2, width, height)

    def _label_font(self):
        font = super()._label_font()
        font.setPointSizeF(font.pointSizeF() * max(1.0, min(1.2, self._field().width() / 400)))
        return font


@dataclass(frozen=True)
class FormationChoice:
    key: object
    name: str
    shape: str = ""
    aliases: str = ""


class FormationResults(Results):
    def __init__(self):
        super().__init__("Find a formation or club...")
        self.view = QTreeWidget()
        self.view.setHeaderHidden(True)
        self.view.setUniformRowHeights(True)
        self.view.setRootIsDecorated(False)
        self.view.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.layout_.addWidget(self.view)
        self.layout_.addWidget(self.empty)
        self.search.textChanged.connect(self.filter)
        self.view.itemClicked.connect(lambda item, _col: self.choose_current())
        self.view.itemActivated.connect(lambda item, _col: self.choose_current())

    def set_entries(self, entries, selected):
        self.entries = entries
        self.selected = selected
        self.filter()

    def filter(self):
        self.view.clear()
        query = search_text(self.search.text())
        groups = {}
        first = selected = None
        for choice in self.entries:
            if query not in search_text(" ".join((choice.name, choice.shape, choice.aliases, str(choice.key)))):
                continue
            item = QTreeWidgetItem([choice.name])
            item.setToolTip(0, choice.name)
            item.setData(0, Qt.UserRole, choice)
            parent = None
            if choice.shape:
                parent = groups.get(choice.shape)
                if parent is None:
                    parent = QTreeWidgetItem([choice.shape])
                    parent.setFlags(Qt.ItemIsEnabled)
                    groups[choice.shape] = parent
                    self.view.addTopLevelItem(parent)
                    parent.setExpanded(True)
            (parent.addChild if parent is not None else self.view.addTopLevelItem)(item)
            if first is None:
                first = item
            if choice.key == self.selected:
                selected = item
        self.view.expandAll()
        self.view.setCurrentItem(selected or first)
        self.show_matches(first is not None)

    def current_choice(self):
        item = self.view.currentItem()
        return item.data(0, Qt.UserRole) if item else None


class FormationSelector(PopupPicker):
    def __init__(self):
        super().__init__(FormationResults(), "Formation", 390, 320)
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(16)

    def showPopup(self):
        self.panel.selected = self.currentData()
        self.panel.search.clear()
        self.panel.filter()
        super().showPopup()


def formation_entry(formations, value, resolve=None):
    if not value:
        return None
    value = str(value).strip()
    entry = next((e for e in formations if value == e["label"]), None)
    if entry is None and value.isdecimal():
        entry = resolve(value) if resolve else None
        if entry is None:
            entry = next((e for e in formations if str(e.get("club", "")) == value), None)
    return entry


class FormationPick(QWidget):
    """A searchable formation selector with a preview of the saved or inherited choice."""

    def __init__(self, formations, current="", first=None, first_places=None, parent=None, *,
                 resolve=None, inherited="", show_automatic_note=True, league_preview=False):
        super().__init__(parent)
        self.formations = formations
        self.resolve = resolve
        self.inherited = inherited
        self.first_places = first_places
        self.show_automatic_note = show_automatic_note
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        self.combo = FormationSelector()
        entries = [FormationChoice("", first or _("Picked from each club's squad"))]
        for e in formations:
            shape = e.get("name", e["label"].split(" (", 1)[0])
            label = "%s   (%s)" % (e["label"], _("%d clubs") % e["clubs"])
            entries.append(FormationChoice(e["label"], label, shape, str(e.get("club", ""))))
        if current and all(entry.key != current for entry in entries):
            entry = formation_entry(formations, current, resolve)
            label = entry["label"] if entry else _("Saved formation %s") % current
            shape = entry.get("name", "") if entry else ""
            entries.insert(1, FormationChoice(current, label, shape))
        self.combo.set_choices(entries, current or "")
        self.combo.setToolTip(self.combo.currentText())
        self.combo.currentTextChanged.connect(self.combo.setToolTip)
        v.addWidget(self.combo)
        self.note = QLabel()
        self.note.setObjectName("hint")
        self.note.setWordWrap(True)
        v.addWidget(self.note)
        self.pitch = LeagueFormationPitch() if league_preview else Pitch()
        if not league_preview:
            self.pitch.setFixedHeight(260)
        v.addWidget(self.pitch)
        self.combo.currentIndexChanged.connect(self.redraw)
        self.redraw()

    def value(self):
        return self.combo.currentData() or ""

    def display_name(self):
        selected = self.value()
        entry = formation_entry(self.formations, selected, self.resolve)
        return entry["label"] if entry else self.combo.currentText()

    def redraw(self, *_args):
        selected = self.value()
        reference = selected or self.inherited
        entry = formation_entry(self.formations, reference, self.resolve)
        places = entry.get("places") if entry else self.first_places if not selected else None
        self.pitch.setVisible(bool(places) or not reference)
        if places or not reference:
            self.pitch.show_places(places)
        self.note.setText(
            _("This saved formation is kept. A pitch preview is unavailable in the current game tables.")
            if not places and reference else
            _("Illustrative formation. Automatic selection varies by club squad.") if not reference else "")
        self.note.setVisible(bool(self.note.text()) and (bool(reference) or self.show_automatic_note))
        self.pitch.setToolTip(self.note.text())


def places_of(formations, label):
    """The places of a catalogue formation, if available."""
    entry = formation_entry(formations, label)
    return entry.get("places") if entry else None
