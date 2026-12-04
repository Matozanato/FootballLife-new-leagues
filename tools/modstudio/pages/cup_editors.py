"""Domestic cup widgets shared by the Cups page and the legacy dialog entry points.

Drafts contain only cup fields, never whole leagues, players or project snapshots.
"""
from PySide6.QtCore import Qt, Signal, QEvent
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLineEdit, QTableWidget,
                              QTableWidgetItem, QCheckBox, QHeaderView)
import leaguebuilder as B
from ..i18n import _
from ..pickers import country_text, search_text
from ..ui import hint, suppress_cell_highlight, in_steps
from .builder import PictureField, OWN_CUP_FIELDS, own_cup_values

OUR_FIELDS = OWN_CUP_FIELDS
# The rows a cup table makes at once (the ones on screen); the rest come a few per turn of the
# event loop (ui.in_steps). Cups on a GigaPack (174 top divisions, 9 widgets a row) stood the
# window still 0.6 s at its first opening (FL26_STALLS, exe 0.4.1c, 27.11.2026)
FIRST_ROWS = 14             # 52 px rows: what a 1080p window shows of the table
GAME_FIELDS = ("league_cup", "super_cup", "name", "logo", "super_name", "super_logo")


def league_source(league):
    return {k: league[k] for k in OUR_FIELDS + ("name", "above", "season", "exhibition", "others")
            if k in league}


class CupConflict(ValueError):
    pass


class CupTable(QTableWidget):
    """Share spare width between names, retaining readable fields on narrow pages."""
    name_columns = ()

    def edit(self, index, *args):
        # QAbstractItemView.mouseMoveEvent calls edit(NoEditTriggers) even for
        # button-free hover. With setCellWidget(), Qt focuses the persistent
        # editor before checking the trigger, scrolling a clipped row into view.
        # Keep the normal mouse-move path (hover/selection/drag auto-scroll), but
        # don't activate an editor merely because the pointer passed over it.
        if len(args) == 2:
            trigger, event = args
            if (trigger == self.EditTrigger.NoEditTriggers and event is not None
                    and event.type() == QEvent.MouseMove
                    and event.buttons() == Qt.NoButton):
                return False
        return super().edit(index, *args)

    def fit_names(self):
        if not self.name_columns:
            return
        fixed = sum(self.columnWidth(c) for c in range(self.columnCount()) if c not in self.name_columns)
        width = max(160, (self.viewport().width() - fixed) // len(self.name_columns))
        for col in self.name_columns:
            if self.columnWidth(col) != width:
                self.setColumnWidth(col, width)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.fit_names()


class CupEditor(QWidget):
    changed = Signal()
    requires_tables = False

    def __init__(self, parent, project):
        super().__init__(parent)
        self.v = QVBoxLayout(self)
        self.v.setContentsMargins(0, 0, 0, 0)
        self.project = project

    def suppress_cell_highlight(self):
        suppress_cell_highlight(self.table)

    def start_rows(self, keys, make):
        """the table's rows, keys[i] the row's key: make(i) -> (row tuple, [widgets of columns 1..])
        builds one. The first FIRST_ROWS now, the rest while the window goes on answering; until a
        row is built, its state is the recipe's (initial_row) or what restore() put aside for it"""
        self._keys, self._make = list(keys), make
        self._rows = [None] * len(self._keys)
        self._pending, self._wired = {}, False
        for i in range(min(FIRST_ROWS, len(self._keys))):
            self.build_row(i)
        in_steps(self, "cup-rows", [lambda i=i: self.build_row(i) for i in range(FIRST_ROWS, len(self._keys))],
                 first=0)

    def build_row(self, i):
        if self._rows[i] is not None:
            return
        try:
            self.table.rowCount()
        except RuntimeError:            # the editor is gone (Discard, a refresh) before its last rows
            return
        row, cells = self._make(i)
        for col, w in enumerate(cells, 1):
            self.table.setCellWidget(i, col, w)
        self._rows[i] = row
        if self._wired:
            self.wire(cells)
        if i in self._pending:
            self.set_row(i, self._pending.pop(i))

    def finish_rows(self):
        for i in range(len(self._rows)):
            self.build_row(i)

    @property
    def rows(self):
        """every row's tuple of widgets (all built first)"""
        self.finish_rows()
        return self._rows

    def row_count(self):
        return len(self._keys)

    def wire(self, cells):
        for widget in cells:
            if isinstance(widget, QCheckBox):
                widget.toggled.connect(self.changed)
            elif isinstance(widget, QLineEdit):
                widget.textChanged.connect(self.changed)
            elif isinstance(widget, PictureField):
                widget.changed = self.changed.emit

    def row_state(self, row):
        if self._rows[row] is None:
            return self._pending.get(row) or self.initial_row(row)
        values = []
        for col in range(1, self.table.columnCount()):
            widget = self.table.cellWidget(row, col)
            values.append(widget.isChecked() if isinstance(widget, QCheckBox) else
                          widget.text() if isinstance(widget, QLineEdit) else widget.path)
        return tuple(values)

    def set_row(self, row, values):
        for col, value in enumerate(values, 1):
            widget = self.table.cellWidget(row, col)
            if isinstance(widget, QCheckBox):
                widget.setChecked(value)
            elif isinstance(widget, QLineEdit):
                widget.setText(value)
            else:
                widget.path = value
                widget.show_it()

    def setup(self):
        self.table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Find a league or country"))
        self._search_rows = None
        self.search.textChanged.connect(self.filter_rows)
        self.v.insertWidget(1, self.search)
        # Let the table own horizontal scrolling, not the outer page. Names share spare width.
        header = self.table.horizontalHeader()
        header.setStretchLastSection(False)
        self.table.name_columns = (2, 5) if isinstance(self, GameCupsEditor) else (2, 5, 8)
        for col in self.table.name_columns:
            header.setSectionResizeMode(col, QHeaderView.Interactive)
        self.table.fit_names()
        self.table.setMinimumWidth(0)
        self._initial = self.state()
        self._sources = self.sources(self.project.recipe)
        self._values = self.row_values()
        self._base = self.project.base
        self._wired = True
        for row in self._rows:
            if row is not None:
                self.wire(row[1:] if isinstance(self, GameCupsEditor) else row[1])

    def keys(self):
        return list(self._keys)

    def state(self):
        return {key: self.row_state(row) for row, key in enumerate(self._keys)}

    def restore(self, state):
        later = False
        for row, key in enumerate(self._keys):
            if key not in state:
                continue
            if self._rows[row] is None:
                values = tuple(state[key])
                later = later or values != self.row_state(row)
                self._pending[row] = values
            else:
                self.set_row(row, state[key])
        if later:
            self.changed.emit()

    def filter_rows(self, text):
        want = search_text(text)
        if want and self._search_rows is None:
            countries = self.search_countries()
            aliases = {search_text(alias): country for alias, country in B.COUNTRY_ALIASES.items()}
            self._search_rows = []
            for row, country in enumerate(countries):
                canonical = aliases.get(search_text(country), country)
                name = search_text(self.table.item(row, 0).text())
                self._search_rows.append((name, country_text(canonical)))
        for row in range(self.table.rowCount()):
            self.table.setRowHidden(row, bool(want) and all(want not in text for text in self._search_rows[row]))

    def dirty_keys(self):
        return {k for k, v in self.state().items() if v != self._initial.get(k)}

    def draft(self):
        return {"state": self.state(), "initial": self._initial, "sources": self._sources,
                "search": self.search.text(), "base": self._base, "values": self._values,
                "tops": getattr(self, "tops", None), "leagues": getattr(self, "leagues", None)}

    def view_state(self):
        return {"search": self.search.text()}

    def restore_view(self, view):
        self.search.setText(view.get("search", ""))

    def restore_draft(self, draft):
        # Rebuild from the original sources first: even a league removed externally remains
        # visible until the user explicitly discards its draft. apply() detects the conflict.
        self._initial = draft["initial"]
        self._sources = draft["sources"]
        self._base = draft["base"]
        self._values = draft["values"]
        self.restore(draft["state"])
        self.search.setText(draft["search"])

    def row_values(self):
        return ({c["league"]: c for c in self.value()} if isinstance(self, GameCupsEditor) else self.value())

    def sources(self, recipe):
        if isinstance(self, GameCupsEditor):
            return {int(c["league"]): dict(c) for c in recipe.get("game_cups") or []
                    if str(c.get("league")).isdigit()}
        return {L["name"]: league_source(L) for L in recipe.get("leagues") or []
                if L.get("above") in (None, "") and not L.get("exhibition") and not L.get("others")}

    def apply(self, recipe):
        dirty = self.dirty_keys()
        if not dirty:
            return False
        if self._base != self.project.base:
            raise CupConflict(_("The game tables changed. Your draft is kept; Discard to reload the current project."))
        if isinstance(self, GameCupsEditor):
            live_tops = {rid: has_super for rid, _name, has_super in B.game_tops(self.project.base)}
            old_tops = {rid: has_super for rid, _name, has_super in self.tops}
            if any(k not in live_tops or live_tops[k] != old_tops[k] for k in dirty):
                raise CupConflict(_("The game's leagues changed. Discard to reload the current project."))
        current = self.sources(recipe)
        fields = GAME_FIELDS if isinstance(self, GameCupsEditor) else OUR_FIELDS
        values = self.row_values()
        patches = {}
        missing = object()
        for key in dirty:
            before, now = self._sources.get(key, {}), current.get(key, {})
            desired = values.get(key, {})
            # Context changes (renaming/removal, division or season) require an explicit reload.
            if isinstance(self, OurCupsEditor) and (key not in current or any(
                    now.get(k) != before.get(k) for k in ("above", "season", "exhibition", "others"))):
                raise CupConflict(_("A league was removed, renamed or changed its season/division. Discard to reload the current project."))
            if isinstance(self, GameCupsEditor) and ((key not in values and now != before)
                    or (key in self._sources and key not in current and key in values)):
                raise CupConflict(_("Cup settings changed elsewhere. Your draft is kept; Discard to reload the current project."))
            patch = {}
            for field in fields:
                old, new, live = before.get(field, missing), desired.get(field, missing), now.get(field, missing)
                # Compare to the initial widget serialization, so merely editing a name does
                # not normalize untouched legacy flags or names elsewhere in the same row.
                if new == self._values.get(key, {}).get(field, missing):
                    continue
                if live != old and live != new:
                    raise CupConflict(_("Cup settings changed elsewhere. Your draft is kept; Discard to reload the current project."))
                patch[field] = new
            merged = dict(now)
            for field, value in patch.items():
                if value is missing:
                    merged.pop(field, None)
                else:
                    merged[field] = value
            if isinstance(self, OurCupsEditor) and merged.get("supercup") and not merged.get("cup"):
                raise CupConflict(_("The national cup changed elsewhere. Discard to reload the current project before enabling its super cup."))
            patches[key] = patch
        changed = False
        if isinstance(self, GameCupsEditor):
            cups = [dict(c) for c in recipe.get("game_cups") or []]
            for key, patch in patches.items():
                item = next((c for c in cups if str(c.get("league")) == str(key)), None)
                if item is None:
                    item = {"league": key}
                    cups.append(item)
                for field, value in patch.items():
                    if value is missing:
                        item.pop(field, None)
                    else:
                        item[field] = value
                if key not in values:
                    cups.remove(item)
            if cups != (recipe.get("game_cups") or []):
                if cups:
                    recipe["game_cups"] = cups
                else:
                    recipe.pop("game_cups", None)
                changed = True
        else:
            by_name = {L["name"]: L for L in recipe.get("leagues") or []}
            for key, patch in patches.items():
                league = by_name[key]
                for field, value in patch.items():
                    if value is missing:
                        if field in league:
                            league.pop(field)
                            changed = True
                    elif league.get(field, missing) != value:
                        league[field] = value
                        changed = True
        return changed


class GameCupsEditor(CupEditor):
    """the recipe's game_cups: a league cup, and a super cup where the game has none, for the
    game's own top divisions (the Carabao Cup for the Premier League)"""
    requires_tables = True

    @staticmethod
    def refresh_inputs(project):
        return [{k: cup[k] for k in ("league",) + GAME_FIELDS if k in cup}
                for cup in project.recipe.get("game_cups") or []]

    def __init__(self, parent, project, draft=None):
        super().__init__(parent, project)
        self.tops = draft["tops"] if draft else B.game_tops(project.base)
        have = {int(c["league"]): c for c in project.recipe.get("game_cups") or [] if str(c.get("league")).isdigit()}
        self.v.insertWidget(0, hint(_("A league cup is the league and the one below it, up to 44 clubs (the "
                                      "Premier League and the Championship), one match a round from late "
                                      "August to mid-March (a calendar-year league: September to December), drawn at random; the league's own clubs get the "
                                      "byes and start in the second round. A super cup -- the "
                                      "champion v the cup winner in late July (a calendar-year league: at the end "
                                      "of January) -- only where the game has none. "
                                      "Empty name = the league's name and League Cup / Super Cup; "
                                      "no logo = an emblem with the cup's initials.")))
        self.table = CupTable(len(self.tops), 7)
        self.table.setHorizontalHeaderLabels([_("League"), _("League cup"), _("Name"), _("Logo"),
                                              _("Super cup"), _("Name"), _("Logo")])
        self.table.verticalHeader().hide()
        self._have = have
        for i, (rid, name, has_super) in enumerate(self.tops):
            item = QTableWidgetItem(name)
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(i, 0, item)
            self.table.setRowHeight(i, 52)

        def make(i):
            rid, name, has_super = self.tops[i]
            c = have.get(rid, {})
            lc, ln = QCheckBox(), QLineEdit(c.get("name", ""))
            lc.setChecked(bool(c) and bool(c.get("league_cup", True)))
            sc, sn = QCheckBox(), QLineEdit(c.get("super_name", ""))
            sc.setChecked(bool(c.get("super_cup")) and not has_super)
            ln.setPlaceholderText(name + " League Cup")
            sn.setPlaceholderText(_("the game has one") if has_super else name + " Super Cup")
            lg = PictureField(c.get("logo"), 32, compact=True, project=self.project)
            sg = PictureField(c.get("super_logo"), 32, compact=True, project=self.project)
            sc.setEnabled(not has_super)
            sn.setEnabled(not has_super)
            sg.setEnabled(not has_super)
            return (rid, lc, ln, lg, sc, sn, sg), [lc, ln, lg, sc, sn, sg]
        self.start_rows([rid for rid, _n, _s in self.tops], make)
        self.table.resizeColumnsToContents()
        pic = PictureField(None, 32, compact=True).sizeHint().width() + 12
        for col, w in ((2, 220), (5, 220), (3, pic), (6, pic)):
            self.table.setColumnWidth(col, w)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setMinimumSize(0, 300)
        self.v.insertWidget(1, self.table, 1)
        self.setup()

    def search_countries(self):
        countries = {}
        if self.project.base and self.tops:
            try:
                countries = B.game_league_countries(self.project.base, self.project.game_lgs or None)
            except (OSError, ValueError, B.BuildError, SystemExit):
                # The CLI table reader raises SystemExit if Country.bin is missing.
                pass
        return [countries.get(rid, "") for rid, _name, _has_super in self.tops]

    def initial_row(self, i):
        """the row's state as make() builds it, from the recipe"""
        rid, _name, has_super = self.tops[i]
        c = self._have.get(rid, {})
        return (bool(c) and bool(c.get("league_cup", True)), c.get("name", ""), c.get("logo") or None,
                bool(c.get("super_cup")) and not has_super, c.get("super_name", ""), c.get("super_logo") or None)

    def value(self):
        cups = []
        for rid, (lc, ln, lg, sc, sn, sg) in zip(self._keys, (self.row_state(i) for i in range(len(self._keys)))):
            if not (lc or sc):
                continue
            c = {"league": rid, "league_cup": lc, "super_cup": sc}
            for key, t in (("name", ln), ("super_name", sn)):
                if t.strip():
                    c[key] = t.strip()
            for key, path in (("logo", lg), ("super_logo", sg)):
                if path:
                    c[key] = path
            cups.append(c)
        return cups


class OurCupsEditor(CupEditor):
    """the cups of the world's own leagues in one table -- the national cup, the super cup and the
    league cup of every top division (no league above it, not an exhibition league, not the clubs
    in no league): the same recipe fields Edit league writes"""

    @staticmethod
    def refresh_inputs(project):
        return [dict(league_source(L), country=L.get("country") or "") for L in project.recipe.get("leagues") or []
                if L.get("above") in (None, "") and not L.get("exhibition") and not L.get("others")]

    def __init__(self, parent, project, draft=None):
        super().__init__(parent, project)
        self.leagues = draft["leagues"] if draft else self.refresh_inputs(project)
        self.v.insertWidget(0, hint(_("The cups of your own leagues in one place: for each top division its "
                                      "national cup (the league and the division below it), the super cup "
                                      "(champion v cup winner, it needs the national cup) and a league cup. "
                                      "The same as Edit league. Empty name = the league's name and Cup / "
                                      "Super Cup / League Cup; no logo = an emblem with the cup's initials.")))
        heads = [_("League"), _("National cup"), _("Name"), _("Logo"), _("Super cup"), _("Name"), _("Logo"),
                 _("League cup"), _("Name"), _("Logo")]
        self.table = CupTable(len(self.leagues), len(heads))
        self.table.setHorizontalHeaderLabels(heads)
        self.table.verticalHeader().hide()
        # in its place before the rows come (11.11.: put there after them, the table took all its
        # 1,700 cell widgets through the theme a second time, 0.3 s of the 1 s for 190 leagues)
        self.table.setMinimumSize(0, 300)
        self.v.insertWidget(1, self.table, 1)
        self.table.setUpdatesEnabled(False)
        for i, L in enumerate(self.leagues):
            item = QTableWidgetItem(L.get("name", ""))
            item.setFlags(item.flags() & ~Qt.ItemIsEditable)
            self.table.setItem(i, 0, item)
            self.table.setRowHeight(i, 52)

        def make(i):
            L = self.leagues[i]
            name = L.get("name", "")
            cells = []
            for key, ph in (("cup", " Cup"), ("supercup", " Super Cup"), ("league_cup", " League Cup")):
                on = QCheckBox()
                on.setChecked(bool(L.get(key)))
                nm = QLineEdit(L.get(key + "_name", ""))
                nm.setPlaceholderText(name + ph)
                lg = PictureField(L.get(key + "_logo"), 32, compact=True, project=self.project)
                cells += [on, nm, lg]
            cup, scup, lcup = cells[0], cells[3], cells[6]

            def follow(_on=False, cup=cup, scup=scup):
                scup.setEnabled(cup.isChecked())
            cup.toggled.connect(follow)
            follow()
            if L.get("season") == "calendar":
                lcup.setChecked(bool(L.get("league_cup")))
                lcup.setEnabled(bool(L.get("league_cup")))
                lcup.setToolTip(_("A league playing February to December has no split or league cup yet."))
            return (L, cells), cells
        self.start_rows([L["name"] for L in self.leagues], make)
        self.table.resizeColumnsToContents()
        pic = PictureField(None, 32, compact=True).sizeHint().width() + 12
        for col in (2, 5, 8):
            self.table.setColumnWidth(col, 200)
        for col in (3, 6, 9):
            self.table.setColumnWidth(col, pic)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setUpdatesEnabled(True)
        self.setup()

    def search_countries(self):
        current = {league["name"]: league.get("country") or "" for league in self.project.recipe["leagues"]}
        return [current.get(league["name"], league.get("country", "")) for league in self.leagues]

    def initial_row(self, i):
        """the row's state as make() builds it, from the recipe"""
        L = self.leagues[i]
        out = []
        for key in ("cup", "supercup", "league_cup"):
            out += [bool(L.get(key)), L.get(key + "_name", ""), L.get(key + "_logo") or None]
        return tuple(out)

    def value(self):
        result = {}
        for i, key in enumerate(self._keys):
            t = self.row_state(i)
            result[key] = own_cup_values([(t[n], t[n + 1], t[n + 2]) for n in (0, 3, 6)])
        return result
