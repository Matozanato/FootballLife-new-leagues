"""One integrated qualification view and ranking-preview workflow for all confederations."""
from collections import Counter
from copy import deepcopy
from types import SimpleNamespace
from shiboken6 import isValid
from PySide6.QtCore import QSize, QSignalBlocker, QTimer, Qt, Signal
from PySide6.QtGui import QColor, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QTreeWidget,
                              QTreeWidgetItem, QLabel, QPushButton, QCheckBox, QScrollArea,
                              QSplitter, QDialog, QDialogButtonBox,
                              QListWidget, QListWidgetItem, QAbstractItemView,
                              QComboBox, QHeaderView, QPlainTextEdit, QSizePolicy, QTabWidget)
import leaguebuilder as B
import fl26world as W
from .. import apart, gamecrest, i18n, league_artwork, qualification_data as Q, theme
from .. import conmebol_allocation as A
from .. import concacaf_allocation as CA
from ..editor_containers import EditorStack
from ..i18n import _
from ..ui import FlowLayout, hint, row, run_job, Fold, error, ask
from .qualification_presentation import (PresetPreview, UefaReview, AllocationOverview, allocation_rows,
                                         UEFA_COMPETITIONS, compact_uefa, configured_uefa,
                                         configured_uefa_totals, destination_name, uefa_breakdown)
from .leagues import COUNTRY_ROLE, LeagueArtworkTree, fold
from .builder import (EuropeTable, built_league_index, built_plan, league_logo_preview,
                      pixmap, world_dir, world_logo)


def game_is_27(editor):
    """the game of the project the qualification editor edits is FL 2027 (no project, a test: no)"""
    from modstudio.project import is_27
    project = getattr(getattr(editor, "owner", None), "project", None)
    return is_27(getattr(getattr(project, "app", None), "game", None))


# Keep the shipped CONCACAF preliminary controls. A new backend cup or access
# target stays out of the checkbox panel until it explicitly supports this path.
PRE_CUPS = frozenset(Q.QUALIFYING_NAMES) | {13}


def pre_places(rows, marks, cups=PRE_CUPS):
    """the places of rows a preliminary round can take, each [position, cup, ticked]; marks: the
    league's "europe_pre" ([position, cup] or [position, cup, seed])"""
    ticked = Q.preliminary_index(marks)
    return [[int(p), int(c), (int(p), int(c)) in ticked] for p, c in (r[:2] for r in rows or [])
            if int(c) in cups]


def pre_marks(places, marks):
    """the league's new "europe_pre" from pre_places' ticks, a mark's seed kept"""
    old = {}
    for m in marks or []:
        if len(m) > len(old.get((int(m[0]), int(m[1])), ())):
            old[(int(m[0]), int(m[1]))] = list(m)
    return [old.get((p, c), [p, c]) for p, c, on in places if on]


class RankingPreviewDialog(QDialog):
    """Shared calculations/confirmation; each tool supplies its own presentation."""
    title_text = "Generate qualification preset"
    intro_text = "Rank strongest first, drag or use Up/Down; untick sources to exclude them. Preview replacements before confirming. Confirmation changes only the unsaved CUPS draft."
    confirm_text = "Use preset draft"
    uefa_ranking = False

    def __init__(self, parent, recipe, sources, conf):
        super().__init__(parent)
        self.setObjectName("adddialog")
        self.setWindowTitle(_(self.title_text))
        self.recipe, self.sources, self.conf = recipe, sources, conf
        self.fl27 = game_is_27(parent)
        self.proposal = {}
        self.notes = []
        self.complete = False
        self.resize(940, 520)
        self.setMinimumSize(640, 360)
        layout = QVBoxLayout(self)
        self.instructions = hint(_(self.intro_text))
        layout.addWidget(self.instructions)
        splitter = QSplitter(Qt.Horizontal)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        self.list = QListWidget()
        self.list.setDragDropMode(QAbstractItemView.InternalMove)
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list.setMinimumWidth(160)
        on, off = Q.ranked_sources(sources, recipe, conf)
        for source, enabled in [(s, True) for s in on] + [(s, False) for s in off]:
            item = QListWidgetItem("%s (%s)" % (source.name, source.country))
            item.setData(Qt.UserRole, source)
            item.setFlags(item.flags() | Qt.ItemIsUserCheckable)
            item.setCheckState(Qt.Checked if enabled else Qt.Unchecked)
            self.list.addItem(item)
        lv.addWidget(self.list, 1)
        up, down = QPushButton(_("Up")), QPushButton(_("Down"))
        up.clicked.connect(lambda: self.move(-1))
        down.clicked.connect(lambda: self.move(1))
        reset = QPushButton(_("UEFA's order"))
        reset.setVisible(conf == 2)
        reset.clicked.connect(self.reset_uefa)
        lv.addWidget(row(up, down, reset, "stretch", stretch=False))
        self.sizes = {}
        if conf not in (2, 4):
            for target, title in Q.destinations(conf, recipe):
                if target == 5 or conf == 6:
                    continue
                field = QComboBox()
                options = [n for n in B.CCUP_SIZES if target not in W.CCUP_KNOCKOUT or n <= B.CCUP_KNOCKOUT_MAX]
                for size in options:
                    field.addItem(str(size), size)
                field.setToolTip(_("Explicit allocations to generate. Native fill can enlarge the final supported field; Check the plan shows its actual size."))
                field.currentIndexChanged.connect(self.refresh)
                self.sizes[target] = field
                label = QLabel(_(title))
                label.setWordWrap(True)
                lv.addWidget(row(label, field, stretch=False))
        splitter.addWidget(left)
        self.preview = PresetPreview()
        splitter.addWidget(self.preview)
        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 2)
        layout.addWidget(splitter, 1)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText(_(self.confirm_text))
        self.buttons.accepted.connect(self.confirm)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)
        self.list.itemChanged.connect(self.refresh)
        self.list.model().rowsMoved.connect(self.refresh)
        self.refresh()

    def ranking(self):
        items = [self.list.item(i) for i in range(self.list.count())]
        return ([it.data(Qt.UserRole) for it in items if it.checkState() == Qt.Checked],
                [it.data(Qt.UserRole) for it in items if it.checkState() != Qt.Checked])

    def move(self, direction):
        selected = [i for i in range(self.list.count()) if self.list.item(i).isSelected()]
        for i in (selected if direction < 0 else reversed(selected)):
            j = i + direction
            if not 0 <= j < self.list.count() or self.list.item(j).isSelected():
                continue
            item = self.list.takeItem(i)
            self.list.insertItem(j, item)
            item.setSelected(True)
        self.refresh()

    def reset_uefa(self):
        recipe = {k: v for k, v in self.recipe.items() if k not in ("uefa_rank", "uefa_off")}
        on, off = Q.ranked_sources(self.sources, recipe, 2)
        self.list.blockSignals(True)
        items = {self.list.item(i).data(Qt.UserRole).draft_key: self.list.item(i)
                 for i in range(self.list.count())}
        detached = [self.list.takeItem(0) for _i in range(self.list.count())]
        for source, enabled in [(s, True) for s in on] + [(s, False) for s in off]:
            item = items[source.draft_key]
            item.setCheckState(Qt.Checked if enabled else Qt.Unchecked)
            self.list.addItem(item)
        self.list.blockSignals(False)
        self.refresh()

    def calculate_proposal(self):
        on, off = self.ranking()
        try:
            self.proposal, self.notes, self.complete = Q.generate(
                self.recipe, self.sources, self.conf, on, off, {c: w.currentData() for c, w in self.sizes.items()},
                fl27=self.fl27)
        except (B.BuildError, TypeError, ValueError, IndexError) as exc:
            self.proposal, self.notes, self.complete = {}, [str(exc)], False
        return on, off, Q.preview(self.recipe, self.proposal)

    def refresh(self, *_args):
        if not hasattr(self, "buttons"):
            return
        on, off, after = self.calculate_proposal()
        notes = list(self.notes)
        if self.conf == 2:
            notes.append(_("UEFA association order, exclusions and qualifying seeding are included in this proposal."))
        elif self.conf not in (2, 4):
            notes.append(_("Selected fields specify explicit allocations. Existing fill and the current plan may change the final field; review before Build."))
        self.preview.display(on + off, len(on), self.recipe, after, self.conf, self.proposal, notes, self.complete,
                             all_sources=self.sources, warning_count=len(self.notes), fl27=self.fl27)
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(self.complete and bool(self.proposal))

    def confirm(self):
        self.refresh()
        if self.complete and self.proposal:
            self.accept()


class PresetDialog(RankingPreviewDialog):
    """Existing generic tool for confederations that retain ranking presets."""


class UefaRankingTable(QTreeWidget):
    """The visual order is the ranking; every association stays in the tree when filtering."""
    reordered = Signal()

    def rows(self):
        return [self.topLevelItem(i) for i in range(self.topLevelItemCount())]

    def replace_order(self, items):
        selected, current = self.selectedItems(), self.currentItem()
        with QSignalBlocker(self):
            while self.topLevelItemCount():
                self.takeTopLevelItem(self.topLevelItemCount() - 1)
            self.addTopLevelItems(items)
            if current is not None:
                self.setCurrentItem(current)
            for item in items:
                item.setSelected(item in selected)

    def dropEvent(self, event):
        if event.source() is not self or self.dragDropMode() != QAbstractItemView.InternalMove:
            event.ignore()
            return
        point = event.position().toPoint()
        target = self.itemAt(point)
        before = self.indexOfTopLevelItem(target) if target is not None else self.topLevelItemCount()
        if target is not None and point.y() > self.visualItemRect(target).center().y():
            before += 1
        items = self.rows()
        picked = [item for item in items if item.isSelected()]
        at = sum(not item.isSelected() for item in items[:before])
        remaining = [item for item in items if not item.isSelected()]
        self.replace_order(remaining[:at] + picked + remaining[at:])
        # The rows are already moved. A MoveAction would remove the dragged rows again.
        event.setDropAction(Qt.CopyAction)
        event.accept()
        self.reordered.emit()


class UefaRankingDialog(RankingPreviewDialog):
    title_text = "UEFA Ranking"
    confirm_text = "Apply UEFA ranking to draft"
    uefa_ranking = True

    def __init__(self, parent, recipe, sources, conf=2):
        if conf != 2:
            raise ValueError("UEFA Ranking requires UEFA sources")
        QDialog.__init__(self, parent)
        self.setObjectName("adddialog")
        self.setWindowTitle(_(self.title_text))
        self.recipe, self.sources, self.conf = recipe, sources, conf
        self.fl27 = game_is_27(parent)
        self.sizes = {}
        self.setMinimumSize(590, 340)
        screen = self.screen().availableGeometry()
        self.resize(min(860, int(screen.width() * 0.94)), min(570, int(screen.height() * 0.9)))

        layout = QVBoxLayout(self)
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)
        ranking = QWidget()
        panel = QVBoxLayout(ranking)
        self.instructions = hint(_("Rank associations by priority. Clear a checkbox to exclude an association. "
                                   "Confirmation updates qualification and seeding in the unsaved CUPS draft."))
        panel.addWidget(self.instructions)
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Find a country or league..."))
        self.search.setAccessibleName(self.search.placeholderText())
        self.search.setClearButtonEnabled(True)
        panel.addWidget(self.search)

        self.list = UefaRankingTable()
        self.list.setHeaderLabels([_("Rank"), "", _("Country"), _("League"), "CL", "EL", "ECL"])
        self.list.setRootIsDecorated(False)
        self.list.setUniformRowHeights(True)
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list.setDragDropMode(QAbstractItemView.InternalMove)
        self.list.setDefaultDropAction(Qt.MoveAction)
        self.list.setIconSize(QSize(28, 18))
        self.list.setMinimumHeight(75)
        header = self.list.header()
        header.setStretchLastSection(False)
        header.setSectionsMovable(False)
        for col, width in ((0, 66), (1, 38), (4, 62), (5, 62), (6, 62)):
            header.setSectionResizeMode(col, QHeaderView.Fixed)
            header.resizeSection(col, width)
        for col in (2, 3):
            header.setSectionResizeMode(col, QHeaderView.Stretch)
        self.list.headerItem().setToolTip(1, _("Country flag"))
        for col, c in enumerate(UEFA_COMPETITIONS, 4):
            self.list.headerItem().setToolTip(col, destination_name(c, recipe))

        placeholder = QPixmap(28, 18)
        placeholder.fill(QColor(theme.PANEL2))
        painter = QPainter(placeholder)
        painter.setPen(QColor(theme.SUBTLE))
        painter.drawRect(3, 3, 21, 11)
        painter.drawLine(8, 9, 19, 9)
        painter.end()
        neutral = QIcon(placeholder)
        on, off = Q.ranked_sources(sources, recipe, conf)
        for source, enabled in [(s, True) for s in on] + [(s, False) for s in off]:
            item = QTreeWidgetItem(["", "", source.country, source.name])
            item.setData(0, Qt.UserRole, source)
            item.setFlags((item.flags() | Qt.ItemIsUserCheckable) & ~Qt.ItemIsDropEnabled)
            item.setCheckState(0, Qt.Checked if enabled else Qt.Unchecked)
            item.setIcon(1, neutral)
            item.setToolTip(1, _("Flag unavailable"))
            item.setForeground(3, QColor(theme.SUBTLE))
            item.setToolTip(2, source.country)
            item.setToolTip(3, source.name)
            self.list.addTopLevelItem(item)
        panel.addWidget(self.list, 1)

        self.up, self.down = QPushButton(_("Up")), QPushButton(_("Down"))
        self.up.clicked.connect(lambda: self.move(-1))
        self.down.clicked.connect(lambda: self.move(1))
        reset = QPushButton(_("UEFA's order"))
        reset.clicked.connect(self.reset_uefa)
        self.details = QPushButton(_("Allocation breakdown") + "...")
        self.details.clicked.connect(self.show_breakdown)
        panel.addWidget(row(self.up, self.down, reset, "stretch", self.details, stretch=False))
        self.legend = hint(_("Configured places: 3 + 1Q means three league-phase places and one qualifying place. "
                             "Final entry stages depend on the world plan."))
        self.legend.setText(self.legend.text() + "\n" + "  /  ".join(
            "%s = %s" % (label, destination_name(c, recipe))
            for label, c in zip(("CL", "EL", "ECL"), UEFA_COMPETITIONS)))
        panel.addWidget(self.legend)
        self.total = hint("")
        panel.addWidget(self.total)
        self.tabs.addTab(ranking, _("Ranking"))

        self.preview = UefaReview(neutral)
        self.preflight_panel, self.preflight_text = self.preview.add_fold(self.preview.layout(), "Planner preflight")
        self._preflight_running = False
        self._verified = None
        self._revision = 0
        self._closed = False
        self._validation_timer = QTimer(self)
        self._validation_timer.setSingleShot(True)
        self._validation_timer.setInterval(300)
        self._validation_timer.timeout.connect(self.start_preflight)
        self.finished.connect(self.stop_preflight)
        self.retry = QPushButton(_("Retry planner validation"))
        self.retry.clicked.connect(self.refresh)
        self.preview.layout().addWidget(self.retry, 0, Qt.AlignLeft)
        project = getattr(getattr(parent, "owner", None), "project", None)
        self._base = getattr(project, "base", None)
        self._planner_context = apart.planning_context(project)
        self.tabs.addTab(self.preview, _("Review changes"))
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText(_(self.confirm_text))
        self.buttons.accepted.connect(self.confirm)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

        self.search.textChanged.connect(self.filter_ranking)
        self.list.itemSelectionChanged.connect(self.update_controls)
        self.list.itemChanged.connect(self.refresh)
        self.list.reordered.connect(self.refresh)
        self.refresh()
        if self.list.topLevelItemCount():
            self.list.setCurrentItem(self.list.topLevelItem(0))
        self.update_controls()
        self.load_flags(project)

    def ranking(self):
        items = self.list.rows()
        return ([it.data(0, Qt.UserRole) for it in items if it.checkState(0) == Qt.Checked],
                [it.data(0, Qt.UserRole) for it in items if it.checkState(0) != Qt.Checked])

    def filter_ranking(self, text):
        query = fold(text.strip())
        for item in self.list.rows():
            item.setHidden(bool(query) and not any(query in fold(item.text(c)) for c in (2, 3)))
        self.list.setDragDropMode(QAbstractItemView.NoDragDrop if query else QAbstractItemView.InternalMove)
        self.update_controls()

    def update_controls(self):
        current = self.list.currentItem()
        self.details.setEnabled(self.complete and current is not None and not current.isHidden())
        moving = not self.search.text().strip() and bool(self.list.selectedItems())
        for button in (self.up, self.down):
            button.setEnabled(moving)
            button.setToolTip(_("Clear the search to reorder associations.") if self.search.text().strip() else "")

    def move(self, direction):
        if self.search.text().strip():
            return
        items = self.list.rows()
        selected = [i for i, item in enumerate(items) if item.isSelected()]
        for i in selected if direction < 0 else reversed(selected):
            j = i + direction
            if 0 <= j < len(items) and not items[j].isSelected():
                items[i], items[j] = items[j], items[i]
        self.list.replace_order(items)
        self.refresh()

    def reset_uefa(self):
        recipe = {k: v for k, v in self.recipe.items() if k not in ("uefa_rank", "uefa_off")}
        on, off = Q.ranked_sources(self.sources, recipe, 2)
        items = {item.data(0, Qt.UserRole).draft_key: item for item in self.list.rows()}
        with QSignalBlocker(self.list):
            for source in on + off:
                items[source.draft_key].setCheckState(0, Qt.Checked if source in on else Qt.Unchecked)
        self.list.replace_order([items[source.draft_key] for source in on + off])
        self.filter_ranking(self.search.text())
        self.refresh()

    def showEvent(self, event):
        super().showEvent(event)
        if not self._closed and self._verified is None:
            self._validation_timer.start()

    def refresh(self, *_args):
        self._revision += 1
        self._verified = None
        self.proposed, self.notes, self.proposal = self.recipe, [], {}
        self.complete = False
        self.retry.hide()
        self.preflight_text.setPlainText(_("Checking and fitting the UEFA access list..."))
        self.preflight_panel.set_open(False)
        self.render_proposal(*self.ranking(), status=_("Planner validation pending"))
        if self.isVisible():
            self._validation_timer.start()

    def render_proposal(self, on, off, status=""):
        ranks = {source.draft_key: str(i) for i, source in enumerate(on, 1)}
        with QSignalBlocker(self.list):
            for item in self.list.rows():
                source = item.data(0, Qt.UserRole)
                rank = ranks.get(source.draft_key)
                item.setText(0, rank or "—")
                item.setToolTip(0, rank or _("Excluded from ranking"))
                counts = configured_uefa(source, self.proposed) if self.complete else {}
                for col, c in enumerate(UEFA_COMPETITIONS, 4):
                    value = "—"
                    if self.complete:
                        value = compact_uefa(counts, c) if c != 2 or self.proposed.get("uecl", True) else _("Inactive")
                    item.setText(col, value)
                    item.setTextAlignment(col, Qt.AlignCenter)
                    item.setToolTip(col, status or "%s — %s" % (destination_name(c, self.proposed), value))
        if self.complete:
            totals = configured_uefa_totals(on + off, self.proposed)
            status = _("Configured totals for listed associations: %s") % "  ·  ".join(
                "%s %s" % (label, total.places) for label, total in zip(("CL", "EL", "ECL"), totals))
        self.total.setText(status)
        if self._verified is None:
            self.preview.clear_proposal(status)
            self.tabs.setTabText(1, _("Review changes"))
        else:
            self.preview.display(on + off, len(on), self.recipe, self.proposed, self.notes, self.complete, self.fl27)
            self.tabs.setTabText(1, _("Review changes (%d associations)") % self.preview.changed_associations)
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(self.complete and bool(self.proposal))
        self.update_controls()

    def confirm(self):
        if self.complete and self.proposal:
            if self.tabs.currentWidget() is self.preview:
                self.accept()
            else:
                self.tabs.setCurrentWidget(self.preview)

    def stop_preflight(self, _result):
        self._closed = True
        self._validation_timer.stop()

    def start_preflight(self):
        if self._preflight_running or self._closed:
            return
        self._validation_timer.stop()
        on, off = self.ranking()
        revision = self._revision
        recipe, base, context = self.recipe, self._base, self._planner_context
        self._preflight_running = True

        def current():
            if not isValid(self) or self._closed:
                return False
            self._preflight_running = False
            if self._revision == revision:
                return True
            if not self._validation_timer.isActive():
                self._validation_timer.start()
            return False

        def ready(result):
            if not current():
                return
            self._verified = result
            self.complete = result["complete"]
            self.proposal = result["changes"] if self.complete else {}
            self.notes = list(result["notes"])
            if result["overflow"]:
                self.notes.append(_("Some fixed access entries still exceed capacity. Review them before retrying."))
            self.proposed = Q.preview(recipe, result["changes"])
            self.render_proposal(on, off, _("The proposal still exceeds planner capacity."))
            self.preflight_text.setPlainText("\n".join(self.preflight_lines(result)))
            self.preflight_panel.set_open(True)

        def failed(trace):
            if not current():
                return
            self.preflight_text.setPlainText(_("Planner check failed: %s") % trace.strip().splitlines()[-1])
            self.preflight_panel.set_open(True)
            self.retry.show()
            self.render_proposal(on, off, _("Planner validation failed. See Review changes for details."))

        run_job(lambda _progress: apart.uefa_preflight(recipe, on, off, base, *context), ready, failed)

    def preflight_lines(self, plan):
        from .qualification_presentation import position_name
        lines = [_("Planner routes are capacity estimates. Season results and first-season rules can change the actual entrants."),
                 _("The proposal still exceeds planner capacity.") if not plan["complete"] else
                 _("Checked. Review the routes, then apply the fitted proposal to the draft.") if plan["changes"] else
                 _("The ranking already matches this draft."),
                 _("League-phase capacity includes reserved titleholders and inherited access.")]
        for cup in UEFA_COMPETITIONS:
            if cup != 2 or self.proposed.get("uecl", True):
                lines.append(_("%(cup)s: %(direct)d phase places, %(qualifying)d qualifying entrants.")
                             % dict(cup=destination_name(cup, self.proposed), direct=plan["phase_room"][cup],
                                    qualifying=plan["qual_room"][cup + W.UCLQ]))
        for cup, count, phase, spill, overflow in plan["first"]:
            lines.append(_("%(cup)s first-season list: %(count)d picks, up to %(phase)d in the league phase "
                           "and up to %(spill)d in qualifying when July rounds are inactive.")
                         % dict(cup=destination_name(cup, self.proposed), count=count, phase=phase, spill=spill))
            if overflow:
                lines.append(_("%d first-season picks exceed the available slots in this scenario.") % overflow)
        for entries, label in ((plan["reduced"], _("Reduced for capacity")), (plan["overflow"], _("Unresolved access"))):
            if entries:
                lines.extend(("", label))
                lines.extend("%s / %s / %s" % (name, position_name(pos), destination_name(c, self.proposed))
                             for name, pos, c in entries)
        transfers = [row for row in plan["routes"] if (row[2] if row[2] < W.UCLQ else row[2] - W.UCLQ) != row[3]]
        for entries, label in ((transfers, _("Transfers between competitions")), (plan["routes"], _("Planner entry routes"))):
            if entries:
                lines.extend(("", label))
            for name, pos, target, cup, stage in entries:
                lines.append("%s / %s / %s → %s (%s)" % (
                    name, position_name(pos), destination_name(target, self.proposed),
                    destination_name(cup, self.proposed), _("League phase") if stage is None else _(W.QSTAGES[stage])))
        return lines


    def show_breakdown(self):
        item = self.list.currentItem()
        if not self.complete or item is None or item.isHidden():
            return
        source = item.data(0, Qt.UserRole)
        dialog = QDialog(self)
        dialog.setWindowTitle(_("Allocation breakdown"))
        layout = QVBoxLayout(dialog)
        title = hint("%s — %s" % (source.country, source.name))
        title.setTextFormat(Qt.PlainText)
        layout.addWidget(title)
        text = QPlainTextEdit()
        text.setReadOnly(True)
        text.setAccessibleName(_("Allocation breakdown"))
        text.setPlainText("\n".join(uefa_breakdown(source, self.proposed, self.fl27)))
        layout.addWidget(text, 1)
        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.button(QDialogButtonBox.Close).setText(_("Close"))
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.resize(min(520, self.width()), min(410, self.height()))
        dialog.exec()
        dialog.deleteLater()

    def load_flags(self, project):
        if project is None:
            return
        game = getattr(getattr(project, "app", None), "game", None)
        context = SimpleNamespace(**{key: getattr(game, key, "") for key in ("folder", "sider_dir", "livecpk_dir")})
        base, world = project.base, self.recipe.get("world", "")
        countries = {s.country: s.country_id for s in self.sources if s.confederation == 2}
        custom = {}
        for league in self.recipe.get("leagues") or []:
            if league.get("flag") and league.get("country") in countries:
                custom.setdefault(league["country"], league["flag"])

        def ready(images):
            if not isValid(self):
                return
            icons = {}
            for name, data in images.items():
                image = QPixmap()
                if image.loadFromData(data):
                    icons[name] = QIcon(image)
            with QSignalBlocker(self.list):
                for item in self.list.rows():
                    name = item.data(0, Qt.UserRole).country
                    if name in icons:
                        item.setIcon(1, icons[name])
                        item.setToolTip(1, name)
            self.preview.set_flags(icons)

        if countries:
            run_job(lambda _progress: gamecrest.country_flags(context, base, countries, world, custom),
                    ready, lambda _trace: None)


class QualificationEditor(QWidget):
    GROUPS = (("game", "Game leagues"), ("league", "Our leagues"), ("association", "Associations without playable leagues"))

    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.sources = ()
        self.conf = owner.confederation.currentData()
        self._signature = None
        self._token = 0
        self._loading = False
        self._mounting = False
        self._selected = None
        self._saved_view = {}
        self._wide_sizes = None
        self._flag_source = None
        self._sidebar_rows = None
        self._queries = {}
        self._selections = {}
        self.first = None
        self._pending_tool = None
        self._auto_running = False
        self._overview_plan = QTimer(self)
        self._overview_plan.setSingleShot(True)
        self._overview_plan.setInterval(250)
        self._overview_plan.timeout.connect(self.check_overview_plan)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 8, 0, 0)
        self.toolbar = QWidget()
        tools = FlowLayout(self.toolbar)
        tools.setContentsMargins(0, 0, 0, 0)
        tools.setSpacing(6)
        self.generate_button = QPushButton(_("Generate preset..."))
        self.generate_button.setObjectName("primary")
        self.generate_button.clicked.connect(self.generate_preset)
        self.rank_button = QPushButton(_("UEFA ranking..."))
        self.rank_button.clicked.connect(self.open_uefa_ranking)
        self.first_button = QPushButton(_("First-season clubs..."))
        self.first_button.clicked.connect(self.show_first)
        # antonimus_ 26.11.2026: to start a confederation's places again, each league was emptied by hand
        self.clear_button = QPushButton(_("Clear all places..."))
        self.clear_button.setToolTip(_("Your leagues and the associations of this confederation get no places; "
                                       "the game's leagues go back to the game's own places"))
        self.clear_button.clicked.connect(self.clear_all)
        for button in (self.generate_button, self.rank_button, self.first_button, self.clear_button):
            tools.addWidget(button)
        layout.addWidget(self.toolbar)
        self.stack = EditorStack()
        layout.addWidget(self.stack, 1)
        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 0, 0)
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Find a league or association..."))
        self.search.textChanged.connect(self.filter_sources)
        lv.addWidget(self.search)
        self.list = LeagueArtworkTree()
        self.list.setHeaderHidden(True)
        self.list.setIconSize(QSize(20, 20))
        self.list.setMinimumSize(160, 0)
        self.list.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        self.list.setIndentation(18)
        self.list.currentItemChanged.connect(self.select_source)
        lv.addWidget(self.list, 1)
        self.splitter.addWidget(left)
        self.scroll = QScrollArea()
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setWidgetResizable(True)
        self.scroll.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Ignored)
        right = QWidget()
        self.right_layout = QVBoxLayout(right)
        self.right_layout.setContentsMargins(12, 0, 4, 4)
        self.title = QLabel()
        self.title.setObjectName("cardtitle")
        self.title.setWordWrap(True)
        self.source_logo = QLabel()
        self.source_logo.setFixedSize(32, 32)
        self.source_logo.hide()
        self.source_flag = QLabel()
        self.source_flag.setFixedSize(25, 16)
        self.source_flag.hide()
        self.right_layout.addWidget(row(self.source_flag, self.source_logo, self.title))
        self.art_request = None
        self.world_art_plan = None
        self.world_art_index = {}
        self.flag_cache = {}
        self.flag_pending = set()
        self.active_flag = None
        self.description = hint("")
        self.right_layout.addWidget(self.description)
        self.removed_notice = hint("")
        self.right_layout.addWidget(self.removed_notice)
        self.discard_removed = QPushButton(_("Discard removed league drafts"))
        self.discard_removed.clicked.connect(owner.discard_removed_drafts)
        self.discard_removed.hide()
        self.right_layout.addWidget(self.discard_removed)
        self.own = QCheckBox(_("Own places for this league"))
        self.own.toggled.connect(self.toggle_own)
        self.right_layout.addWidget(self.own)
        self.legacy_association = QPushButton(_("Review saved association allocations..."))
        self.legacy_association.clicked.connect(self.review_linked_association)
        self.legacy_association.hide()
        self.right_layout.addWidget(self.legacy_association)
        self.table_host = QWidget()
        self.table_layout = QVBoxLayout(self.table_host)
        self.table_layout.setContentsMargins(0, 0, 0, 0)
        self.right_layout.addWidget(self.table_host)
        self.table = None
        # antonimus_ 26.11.2026: an African place straight into the cup or through its
        # preliminary round -- the Build had it ("europe_pre"), Mod Studio had no way to set it
        self.fl27 = game_is_27(self)
        self.pre_box = QWidget()
        pv = QVBoxLayout(self.pre_box)
        pv.setContentsMargins(0, 8, 0, 0)
        title = QLabel(_("Preliminary round"))
        title.setObjectName("section")
        pv.addWidget(title)
        pv.addWidget(hint(_("A ticked place plays a one-match preliminary round first, the winners go on into "
                            "the cup; the others go straight into the cup (its groups). None ticked: every "
                            "place goes straight in.")))
        self.pre_list = QVBoxLayout()
        pv.addLayout(self.pre_list)
        self.pre_box.hide()
        self.right_layout.addWidget(self.pre_box)
        self.warning = hint("")
        self.right_layout.addWidget(self.warning)
        self.summary_title = QLabel(_("Allocation overview"))
        self.summary_title.setObjectName("section")
        self.overview_body = QWidget()
        overview_layout = QVBoxLayout(self.overview_body)
        overview_layout.setContentsMargins(4, 0, 4, 4)
        overview_layout.addWidget(self.summary_title)
        self.summary = AllocationOverview(owner)
        overview_layout.addWidget(self.summary)
        overview_layout.addStretch(1)
        self.right_layout.addWidget(self.overview_body)
        self.explanation = Fold("How qualification works")
        self.explanation_text = hint("")
        self.explanation.body.addWidget(self.explanation_text)
        self.right_layout.addWidget(self.explanation)
        self.empty_state = hint("")
        self.right_layout.insertWidget(self.right_layout.indexOf(self.table_host), self.empty_state)
        self.right_layout.addStretch()
        self.scroll.setWidget(right)
        self.splitter.addWidget(self.scroll)
        self.overview_scroll = QScrollArea()
        self.overview_scroll.setWidgetResizable(True)
        self.overview_scroll.setFrameShape(QScrollArea.NoFrame)
        self.overview_scroll.setMinimumWidth(280)
        self.overview_scroll.hide()
        self.splitter.addWidget(self.overview_scroll)
        self.splitter.setStretchFactor(1, 2)
        self.splitter.setStretchFactor(2, 2)
        self.splitter.setSizes([240, 650])
        self.stack.addWidget(self.splitter)
        self.state = hint("")
        self.state.hide()
        layout.addWidget(self.state)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        wide = event.size().width() >= 1200
        if wide == (self.overview_scroll.widget() is self.overview_body):
            return
        if wide:
            self.right_layout.removeWidget(self.overview_body)
            self.overview_scroll.setWidget(self.overview_body)
            self.overview_scroll.show()
            self.scroll.setMinimumWidth(360)
            span = event.size().width() - 2 * self.splitter.handleWidth()
            self.splitter.setSizes(self._wide_sizes or [round(span * part) for part in (0.25, 0.45, 0.30)])
        else:
            self._wide_sizes = self.splitter.sizes()
            self.scroll.setMinimumWidth(0)
            self.overview_scroll.takeWidget()
            self.overview_scroll.hide()
            self.right_layout.insertWidget(self.right_layout.indexOf(self.explanation), self.overview_body)
        self.overview_body.show()

    def load_sidebar_artwork(self, rows):
        self._sidebar_rows = rows
        project = self.owner.project
        game = getattr(getattr(project, "app", None), "game", None)
        recipe = project.recipe
        base, world = project.base, recipe.get("world", "")
        directory = world_dir(game, world) if game else ""
        leagues = {league["name"]: league for league in recipe.get("leagues", ())}
        edits = (recipe.get("edits") or {}).get("leagues") or {}
        competition_ids = {rid: cid for rid, cid, _name, _teams in project.game_lgs}
        stock = league_artwork.for_game(game)
        countries = {source.country: source.country_id for source, _item in rows if source.country}
        custom = {league["country"]: league["flag"] for league in leagues.values()
                  if league.get("country") in countries and league.get("flag")}
        flag_source = (game, getattr(game, "sider_dir", ""), base, world, countries, custom)
        if flag_source != self._flag_source:
            self._flag_source = flag_source
            self.list.set_country_flags({})

            def flags_ready(images):
                if not isValid(self) or self._flag_source is not flag_source:
                    return
                flags = {}
                for country, data in images.items():
                    preview = QPixmap()
                    if preview.loadFromData(data):
                        flags[country] = preview.scaled(16, 11, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                self.list.set_country_flags(flags)

            if countries and (custom or getattr(game, "folder", "")):
                run_job(lambda _progress: gamecrest.country_flags(game, base, countries, world, custom),
                        flags_ready, lambda _trace: None)
        if not rows:
            return

        def plan_ready():
            if isValid(self) and self._sidebar_rows is rows:
                artwork = built_league_index(built_plan(game, world, then=plan_ready))
                for source, item in rows:
                    if source.kind == "league" and source.key in leagues:
                        preview = league_logo_preview(leagues[source.key], 20, directory, artwork)
                        if preview:
                            item.setIcon(0, preview)

        artwork = built_league_index(built_plan(game, world, then=plan_ready)) if directory else {}
        missing = []
        for source, item in rows:
            if source.kind == "league":
                preview = league_logo_preview(leagues.get(source.key, {}), 20, directory, artwork)
            else:
                rid = source.season_halves[0] if source.season_halves else int(source.key)
                rid = project.split_of.get(rid, rid)
                cid = competition_ids.get(rid)
                preview = pixmap(edits.get(str(rid), {}).get("logo"), 20) or pixmap(world_logo(directory, cid), 20)
                if not preview and stock and cid is not None:
                    preview = stock.preview(cid, 20)
                    if not preview:
                        missing.append((cid, item))
            if preview:
                item.setIcon(0, preview)
        if missing:
            def stock_ready():
                if isValid(self) and self._sidebar_rows is rows:
                    for cid, item in missing:
                        if preview := stock.preview(cid, 20):
                            item.setIcon(0, preview)

            stock.request(game, (cid for cid, _item in missing), self.list, stock_ready)

    def source_artwork(self, source):
        project = self.owner.project
        game = getattr(getattr(project, "app", None), "game", None)
        recipe = project.recipe
        world = recipe.get("world")
        league = project.league(source.key) if source and source.kind == "league" else None
        country = source.country if source else ""
        key = (source.draft_key if source else None, id(game), world, country, (league or {}).get("logo"))
        if key == self.art_request:
            return
        self.art_request = key
        self.active_flag = None
        self.source_logo.hide()
        self.source_flag.hide()
        if source is None:
            return

        def current():
            return isValid(self) and self.art_request == key

        def logo_ready():
            if not current():
                return
            directory = world_dir(game, world) if game else ""
            preview = None
            if league:
                plan = built_plan(game, world, then=logo_ready) if directory else None
                if plan is not self.world_art_plan:
                    self.world_art_plan = plan
                    self.world_art_index = built_league_index(plan)
                preview = league_logo_preview(league, 30, directory, self.world_art_index)
            elif source.kind == "game":
                rid = source.season_halves[0] if source.season_halves else int(source.key)
                game_rid = project.split_of.get(rid, rid)
                cid = next((cid for r, cid, _name, _teams in project.game_lgs if r == game_rid), None)
                custom = ((recipe.get("edits") or {}).get("leagues") or {}).get(str(game_rid), {})
                preview = pixmap(custom.get("logo"), 30) or pixmap(world_logo(directory, cid), 30)
                stock = league_artwork.for_game(game)
                if not preview and stock and cid is not None:
                    preview = stock.preview(cid, 30)
                    if not preview:
                        stock.request(game, [cid], self, logo_ready)
            self.source_logo.setPixmap(preview or QPixmap())
            self.source_logo.setVisible(bool(preview))

        logo_ready()
        flag_path = (league or {}).get("flag")
        flag_key = (id(game), project.base, world, country, flag_path)
        self.active_flag = flag_key
        def flag_ready(images):
            if not isValid(self):
                return
            self.flag_pending.discard(flag_key)
            photo = QPixmap()
            if images.get(country):
                photo.loadFromData(images[country])
            self.flag_cache[flag_key] = photo
            show_flag(photo)

        def show_flag(photo):
            if self.active_flag == flag_key:
                self.source_flag.setPixmap(photo.scaled(25, 16, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                self.source_flag.setVisible(not photo.isNull())

        if flag_key in self.flag_cache:
            show_flag(self.flag_cache[flag_key])
        elif country and flag_key not in self.flag_pending and (flag_path or getattr(game, "folder", "")):
            base = project.base
            self.flag_pending.add(flag_key)
            run_job(lambda _progress: gamecrest.country_flags(game, base, {country: source.country_id or 0},
                    world or "", {country: flag_path}), flag_ready, lambda _trace: flag_ready({}))

    def set_state(self, text):
        self.state.setText(text)
        self.state.setVisible(bool(text))

    def table_stamp(self):
        return Q.table_signature(self.owner.project.base)

    def recipe(self):
        return self.owner.preview()

    def activate(self, conf):
        if conf != self.conf:
            self._queries[self.conf] = self.search.text()
            self._selections[self.conf] = self._selected
            self.search.setText(self._queries.get(conf, ""))
            self._selected = self._selections.get(conf)
        self.conf = conf
        plan = self.owner._plan or {}
        if conf == 6 and plan and not plan.get("error") and not plan.get("concacaf_access"):
            self.owner.invalidate_plan()
        recipe = self.recipe()
        self.generate_button.setVisible(conf == 6 or conf != 2 and any(
            target != B.concacaf.TARGET for target, _name in Q.destinations(conf, recipe)))
        self.generate_button.setText(_("Auto-assign qualification places") if conf in (4, 6) else _("Generate preset..."))
        self.generate_button.setToolTip(_("Fixed quotas for all ten playable CONMEBOL top divisions. Requires Modern CONMEBOL; changes only the CUPS draft.") if conf == 4 else "")
        self.rank_button.setVisible(conf == 2)
        self.first_button.setVisible(conf == 2)
        if conf != 2 and self.first is not None and self.stack.currentWidget() is self.first:
            self.back_to_sources()
        fields = ("name", "country", "clubs", "above", "cup", "exhibition", "others")
        leagues = [{k: L[k] for k in fields if k in L} for L in recipe.get("leagues") or []]
        signature = (self.owner.project.base, self.table_stamp(), leagues,
                     Q.modern(recipe), list((recipe.get("game_europe") or {}).keys()),
                     list((recipe.get("conmebol_associations") or {}).keys()))
        if signature != self._signature:
            self._signature = deepcopy(signature)
            self._token += 1
            token, owner, base = self._token, self.owner.project.recipe, self.owner.project.base
            fallback = dict(self.owner.project.confeds)
            # Mode inference needs existing stage rows, but no players/rosters.
            snapshot = {"leagues": [dict(L, europe=deepcopy(actual.get("europe") or []))
                                     for L, actual in zip(leagues, recipe.get("leagues") or [])],
                        "game_europe": deepcopy(recipe.get("game_europe") or {}),
                        "conmebol_associations": deepcopy(recipe.get("conmebol_associations") or {}),
                        "conmebol": recipe.get("conmebol")}
            if snapshot["conmebol"] is None:
                snapshot.pop("conmebol")
            self._loading = True
            self.generate_button.setEnabled(False)
            self.rank_button.setEnabled(False)
            self.set_state(_("Loading qualification sources..."))
            names = {L["name"] for L in leagues}
            self.sources = tuple(s for s in self.sources if
                                 (s.kind != "league" or s.key in names) and
                                 (not s.linked_to or s.linked_to[1] != "league" or s.linked_to[2] in names))
            self.fill_sources()

            def done(result):
                if not isValid(self) or token != self._token or owner is not self.owner.project.recipe or base != self.owner.project.base:
                    return
                self.sources = result
                self._loading = False
                self.set_state("")
                self.fill_sources()

            def failed(trace):
                if not isValid(self) or token != self._token or owner is not self.owner.project.recipe or base != self.owner.project.base:
                    return
                self.sources = Q.sources(snapshot, None, fallback)
                self._loading = False
                self.fill_sources()
                self.set_state(_("Original league/association data could not be read. Stored values are preserved. %s") % trace.strip().splitlines()[-1])
            run_job(lambda _progress: Q.sources(snapshot, base, fallback), done, failed)
        elif not self._loading:
            self.fill_sources()
        if self.first is not None and self.stack.currentWidget() is self.first:
            self.first.activate()

    def current_source(self):
        return next((s for s in self.sources if s.draft_key == self._selected), None)

    def fill_sources(self):
        requested = self._selected
        self.list.blockSignals(True)
        self.list.clear()
        selected = None
        league_rows = []
        recipe = Q.QualificationView(self.recipe())
        for kind, title in self.GROUPS:
            group_sources = [s for s in self.sources if s.kind == kind and s.confederation == self.conf and not s.linked_to]
            if not group_sources:
                continue
            group = QTreeWidgetItem([_(title)])
            group.setFlags(group.flags() & ~Qt.ItemIsSelectable)
            self.list.addTopLevelItem(group)
            for source in group_sources:
                custom = recipe.source_marked(source)
                item = QTreeWidgetItem([source.name + (" ●" if custom else "")])
                item.setData(0, Qt.UserRole, source.draft_key)
                item.setToolTip(0, source.country)
                group.addChild(item)
                if kind != "association":
                    item.setData(0, COUNTRY_ROLE, source.country)
                    league_rows.append((source, item))
                if source.draft_key == self._selected:
                    selected = item
            group.setExpanded(True)
        self.load_sidebar_artwork(league_rows)
        self.list.blockSignals(False)
        self.filter_sources()
        if selected is None and self.list.topLevelItemCount():
            selected = self.list.topLevelItem(0).child(0)
        if selected:
            self.list.blockSignals(True)
            self.list.setCurrentItem(selected)
            self.list.blockSignals(False)
            linked = next((s for s in self.sources if s.draft_key == requested and s.linked_to), None)
            if linked:
                self._selected = linked.draft_key
            else:
                self._selected = tuple(selected.data(0, Qt.UserRole))
            self.mount_source(recipe)
        else:
            self._selected = None
            self.title.setText(_("No eligible qualification sources in this confederation."))
            self.description.clear()
            self.source_artwork(None)
            self.own.hide()
            self.legacy_association.hide()
            self.table_host.hide()
            self.pre_box.hide()
            self.empty_state.hide()
            self.warning.clear()
            self.refresh_summary(recipe)
        self.generate_button.setEnabled(not self._loading and not self._auto_running and
                                        (self.conf in (4, 6) or bool(self.list.topLevelItemCount())))
        self.rank_button.setEnabled(not self._loading and bool(self.list.topLevelItemCount()))
        if self._pending_tool and not self._loading:
            tool, self._pending_tool = self._pending_tool, None
            self.open_tool(tool)

    def open_tool(self, tool):
        if tool == "first":
            self.show_first()
        elif self._loading:
            self._pending_tool = tool
        elif self.generate_button.isEnabled():
            self.generate_preset()

    def filter_sources(self, *_args):
        query = self.search.text().casefold().strip()
        for i in range(self.list.topLevelItemCount()):
            group = self.list.topLevelItem(i)
            shown = 0
            for j in range(group.childCount()):
                item = group.child(j)
                show = query in (item.text(0) + " " + item.toolTip(0)).casefold()
                item.setHidden(not show)
                shown += show
            group.setHidden(not shown)

    def select_source(self, item, *_args):
        if item is None or not item.data(0, Qt.UserRole):
            return
        self._selected = tuple(item.data(0, Qt.UserRole))
        self.mount_source()

    def mount_source(self, recipe=None):
        source = self.current_source()
        if source is None:
            return
        self._mounting = True
        self.source_artwork(source)
        if recipe is None:
            recipe = Q.QualificationView(self.recipe())
        concacaf = source.confederation == 6
        present = concacaf or Q.state(recipe, source.draft_key)[0][0]
        self.title.setText("%s — %s" % (source.name, source.country))
        kind = _("Stored association allocations") if source.linked_to else {"game": _("Original game league"), "league": _("Mod Studio league"), "association": _("Association without playable league")}[source.kind]
        explanation = Q.inherited_text(source, recipe)
        if source.kind == "game":
            mode = _("Set custom qualification places") if present else _("Use the game's default qualification places")
            text = kind + " — " + mode
            if not present:
                text += "\n" + _("Read-only. Turn on custom places to edit the table.")
            # Keep special native-access limitations visible, with full explanations below.
            generic = _("Native access is retained. The rows below are read-only reference; enable Own places to replace them.")
            if explanation != generic:
                retained = _("This backend retains native access for empty or generated-cup-only overrides. The table edits your stored rows only; inherited entries still count in the overview. Explicit native destinations replace native access.")
                text += "\n" + (_("Some game defaults remain active alongside these custom places. See How qualification works.")
                                 if explanation == retained else explanation)
        elif source.kind == "league":
            text = kind + "\n" + _("Changes are shared with Edit League.")
        else:
            text = kind + "\n" + _("Ranks select eligible clubs automatically; they are not league positions.")
        self.description.setText(text)
        self.legacy_association.setVisible(bool(source.linked_to or any(s.linked_to == source.draft_key for s in self.sources)))
        self.legacy_association.setText(_("Back to playable league allocations") if source.linked_to else _("Review saved association allocations..."))
        self.own.setVisible(not concacaf and source.kind != "league")
        self.own.setText(_("Own places for this association") if source.kind == "association" else _("Set custom qualification places"))
        self.own.setChecked(present)
        if self.table is not None:
            self.table_layout.removeWidget(self.table)
            self.table.hide()
            self.table.deleteLater()
        rows = Q.editable_rows(source, recipe)
        choices = Q.concacaf_destinations(recipe, source) if concacaf else Q.destinations(source.confederation, recipe)
        unified = Q.qualifying_cups(source.confederation, True) if source.kind == "league" and not concacaf else ()
        if concacaf:
            self.description.setText(kind + "\n" + _("Assign one place per league position or eligible domestic cup winner."))
        try:
            self.table = EuropeTable(rows, source.clubs, competitions=choices,
                                     cup_winner=source.cup,
                                     position_label="Association rank" if source.kind == "association" else "League position",
                                     modern=Q.modern(recipe), preserve_legacy=True,
                                     preliminary=Q.source_preliminary(source, recipe) if unified else (),
                                     qualifying=unified if self.fl27 else (),
                                     saved_preliminary=Q.source_preliminary(source, self.owner.project.recipe) if unified else ())
        except (ValueError, TypeError, IndexError):
            self.table = EuropeTable([], source.clubs, competitions=choices, cup_winner=source.cup, preserve_legacy=True)
            self.warning.setText(_("Malformed stored rows are retained. Remove or replace them explicitly before applying this source."))
        self.table.preset.hide()
        self.table.changed = self.places_changed
        self.table_layout.addWidget(self.table)
        self.table.setEnabled(bool(choices) and (source.kind == "league" or present) and not source.invalid_link)
        self.table_host.show()
        empty = not rows
        self.empty_state.setText(_("No places yet. Use Add place to assign a competition.") if source.kind == "league" or present else
                                 _("No editable rows. The game's inherited access is explained in How qualification works."))
        self.empty_state.setVisible(empty)
        self._mounting = False
        self.mount_pre(source, recipe)
        self.resize_table()
        self.refresh_summary(recipe)

    def mount_pre(self, source, recipe):
        """Only the legacy generic CONCACAF cup still uses separate preliminary marks."""
        self._legacy_pre = self.fl27 and source.kind == "league" and "concacaf" not in recipe
        places = []
        if self._legacy_pre:
            places = pre_places(self.table.places(), Q.source_preliminary(source, recipe), {B.concacaf.TARGET})
        while self.pre_list.count() > len(places):
            widget = self.pre_list.takeAt(self.pre_list.count() - 1).widget()
            widget.hide()
            widget.deleteLater()
        names = dict(W.COMPETITIONS)
        for i, (p, c, on) in enumerate(places):
            item = self.pre_list.itemAt(i)
            if item is None:
                box = QCheckBox()
                box.toggled.connect(lambda checked, i=i: self.pre_toggled(i, checked))
                self.pre_list.addWidget(box)
            else:
                box = item.widget()
            label = "%s \u2192 %s" % (_("Cup winner") if p == B.CUP_WINNER else _("Position %d") % p,
                                     _(names.get(c, str(c))))
            if box.text() != label:
                box.setText(label)
            with QSignalBlocker(box):
                box.setChecked(on)
        self._pre = places
        self.pre_box.setVisible(bool(places))

    def pre_toggled(self, i, checked):
        source = self.current_source()
        if self._mounting or source is None or source.kind != "league":
            return
        self._pre[i][2] = checked
        key = ("qualification", "pre", source.draft_key[2])
        # a seed the saved recipe gives a mark stays, ticked off and on again in the draft
        saved = Q.state(self.owner.project.recipe, key)[0][1] or []
        current = Q.state(self.recipe(), key)[0][1] or []
        marks = pre_marks(self._pre, saved + current)
        marks = Q.merge_preliminary(current, marks, {B.concacaf.TARGET})
        self.owner.set_qualification(key, (bool(marks), marks or None))

    def review_linked_association(self):
        source = self.current_source()
        if source is None:
            return
        target = source.linked_to or next((s.draft_key for s in self.sources if s.linked_to == source.draft_key), None)
        if target:
            self._selected = target
            self.mount_source()

    def resize_table(self):
        if self.table is None:
            return
        table = self.table.table
        table.ensurePolished()
        table.horizontalHeader().ensurePolished()
        # One vertical scroll owner (the source detail panel), even for 40 ranks.
        table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        height = (table.horizontalHeader().sizeHint().height() + 2 * table.frameWidth()
                  + sum(table.rowHeight(i) for i in range(table.rowCount())) + 2)
        if table.minimumHeight() != height or table.maximumHeight() != height:
            table.setFixedHeight(height)
        self._sized_rows = table.rowCount()

    def toggle_own(self, enabled):
        if self._mounting:
            return
        source = self.current_source()
        if source is None:
            return
        rows = self.table.places() if self.table else []
        self.owner.set_qualification(source.draft_key, (True, rows) if enabled else (False, None))
        self.mount_source()

    def places_changed(self):
        if self._mounting or self.table is None:
            return
        source = self.current_source()
        if source is None or (source.kind != "league" and not self.own.isChecked()):
            return
        rows = self.table.places()
        if source.confederation == 6:
            changes = Q.concacaf_changes(source, self.recipe(), rows)
            if changes:
                self.owner.set_qualification_batch(changes)
        elif source.kind == "league" and Q.qualifying_cups(source.confederation, True):
            recipe = self.recipe()
            changes = {}
            previous = Q.editable_rows(source, recipe)
            pairs = Counter(Q.place_key(row) for row in rows)
            if pairs != Counter(Q.place_key(row) for row in previous):
                saved = Q.state(self.owner.project.recipe, source.draft_key)[0]
                if pairs == Counter(Q.place_key(row) for row in saved[1] or []):
                    changes[source.draft_key] = saved
                else:
                    # Keep surviving rows in recipe order, including imported destinations.
                    retained = []
                    for row in previous:
                        pair = Q.place_key(row)
                        if pairs[pair]:
                            retained.append(row)
                            pairs[pair] -= 1
                    for row in rows:
                        pair = Q.place_key(row)
                        if pairs[pair]:
                            retained.append(row)
                            pairs[pair] -= 1
                    changes[source.draft_key] = (True, retained)
            key = ("qualification", "pre", source.key)
            current = Q.source_preliminary(source, recipe)
            marks = Q.merge_preliminary(current, self.table.preliminary_marks(), Q.QUALIFYING_NAMES)
            if current != marks:
                changes[key] = (bool(marks), marks or None)
            if changes:
                self.owner.set_qualification_batch(changes)
        else:
            self.owner.set_qualification(source.draft_key, (True, rows))
        if self._legacy_pre:
            self.mount_pre(source, self.recipe())
        if self.table.table.rowCount() != self._sized_rows:
            self.resize_table()

    def mark_sources(self, recipe):
        by_key = {s.draft_key: s for s in self.sources}
        for i in range(self.list.topLevelItemCount()):
            group = self.list.topLevelItem(i)
            for j in range(group.childCount()):
                item = group.child(j)
                source = by_key[tuple(item.data(0, Qt.UserRole))]
                label = source.name + (" ●" if recipe.source_marked(source) else "")
                if item.text(0) != label:
                    item.setText(0, label)

    def showEvent(self, event):
        super().showEvent(event)
        if self.overview_plan_pending() and not self.owner._checking:
            self._overview_plan.start()

    def hideEvent(self, event):
        self._overview_plan.stop()
        super().hideEvent(event)

    def overview_plan_pending(self):
        return (self.conf == 6 and self.owner._plan is None and self.owner.project.base is not None
                and self.owner.tabs.currentIndex() == 1)

    def check_overview_plan(self):
        if self.isVisible() and self.overview_plan_pending():
            self.owner.request_plan(overview=True)

    def refresh_summary(self, recipe=None):
        if recipe is None:
            recipe = Q.QualificationView(self.recipe())
        self.clear_button.setEnabled(not self._loading and not self._auto_running and bool(self.clear_changes(recipe)))
        removed = self.owner.removed_draft_keys()
        self.removed_notice.setText(_("Drafts for removed leagues are kept: %s. Undo the deletion to recover them, or discard only those drafts.")
                                    % ", ".join(sorted(str(k[2]) for k in removed)) if removed else "")
        self.removed_notice.setVisible(bool(removed))
        self.discard_removed.setVisible(bool(removed))
        plan = self.owner._plan
        pending = self.overview_plan_pending()
        if pending and self.isVisible() and not self.owner._checking:
            self._overview_plan.start()
        access = (plan or {}).get("concacaf_access")
        routes = (plan or {}).get("uefa_routes")
        self.summary.display(allocation_rows(self.sources, recipe, self.conf, self.fl27, routes,
                                             concacaf_access=access, pending=pending),
                             self.conf, recipe, self.sources, self.fl27)
        explanation = Q.inherited_text(self.current_source(), recipe) if self.current_source() else ""
        if self.conf == 6 and ((recipe.get("concacaf") or {}).get("modules") or {}).get("caribbean_cup"):
            explanation += "\n" + _("Caribbean Cup: ten eligible domestic clubs. Its champion earns a bye and the runner-up and third-place winner enter the following January's Champions Cup Round One.")
        self.explanation_text.setText(explanation + "\n\n" + "\n".join(
            Q.overview(self.sources, recipe, self.conf, self.fl27, concacaf_access=access)))
        source = self.current_source()
        if source:
            warnings = Q.row_errors(source, Q.effective(source, recipe), recipe)
            if self.owner._plan and self.owner._plan.get("error"):     # the plan's numbers are on Competitions
                warnings.append(_("The plan could not be completed: %s") % self.owner._plan["error"])
            self.warning.setText("\n".join(warnings))
            self.warning.setVisible(bool(warnings))
            if self.table is not None:
                self.empty_state.setVisible(self.table.table.rowCount() == 0)

    def generate_preset(self):
        if self.conf == 2:
            self.open_uefa_ranking()
            return
        if self.conf in (4, 6):
            self.auto_assign()
            return
        self.review_ranking(PresetDialog)

    def clear_changes(self, recipe=None):
        """what Clear all places does to the confederation's sources: {draft key: value}, only the
        ones that change -- our leagues (True, []): europe [], no places; the game's leagues and the
        associations (False, None): the game's own places, none"""
        recipe = Q.QualificationView(self.recipe()) if recipe is None else recipe
        out = {}
        if self.conf == 6:
            refs = {ref for source in self.sources if source.confederation == 6 and source.kind != "association" and not source.invalid_link
                    for ref in (str(source.key), "cup:" + str(source.key))}
            config = Q.read_concacaf(recipe)
            for key, branch in Q.CONCACAF_ACCESS.items():
                rows = config[branch].get(key, [])
                kept = [row for row in rows if str(row["source"]) not in refs]
                if kept != rows:
                    out["qualification", "concacaf", key] = (bool(kept), kept or None)
            if (recipe.get("concacaf") or {}).get("version") in (2, 3):
                return out
        leagues = {league.get("name"): league for league in recipe.get("leagues", ())}
        qualifying = set(Q.qualifying_cups(self.conf, True))
        if self.conf == 6 and "concacaf" not in recipe:
            # B547 (antonimus_, 03.12.): the generic CONCACAF cup's Preliminary round marks are
            # marks too; Clear all left them
            qualifying.add(B.concacaf.TARGET)
        if self.conf == 2:
            # B549 (03.12.): the UEFA ranking's choices (Rank leagues) go with the places, or a game's
            # league it took out stays without its UEFA places after Clear all
            for k in Q.ROOTS:
                if k in recipe:
                    out[("qualification", "root", k)] = (False, None)
        roots = {"game": "game_europe", "association": "conmebol_associations"}
        for s in self.sources:
            if s.confederation != self.conf or s.invalid_link:
                continue
            want = (True, []) if s.kind == "league" else (False, None)
            league = leagues.get(s.key, {})
            removable = bool(league.get("europe")) if s.kind == "league" else s.key in (recipe.get(roots[s.kind]) or {})
            if removable:
                out[s.draft_key] = want
            if s.kind == "league" and qualifying:
                marks = league.get("europe_pre") or []
                kept = Q.merge_preliminary(marks, [], set(Q.QUALIFYING_NAMES) | qualifying)
                if marks != kept:
                    out[("qualification", "pre", s.key)] = (bool(kept), kept or None)
        return out

    def clear_all(self):
        if self._loading or self._auto_running:
            return
        changes = self.clear_changes()
        if not changes:
            return
        name = self.owner.confederation.currentText()
        sources = {("league" if kind == "pre" else kind, key) for _, kind, key in changes if kind not in ("concacaf", "root")}
        if any(kind == "concacaf" for _, kind, _key in changes):
            recipe = Q.QualificationView(self.recipe())
            sources.update((s.kind, s.key) for s in self.sources if s.confederation == 6 and Q.concacaf_rows(s, recipe))
        q = _("Clear every continental place of %s?\n\n%d leagues and associations change: your leagues and the "
              "associations get no places, the game's leagues go back to the game's own places. Nothing changes "
              "in your world until you press Apply; Discard changes brings the places back.") % (name, len(sources))
        if not ask(self, "Clear all places", q):
            return
        self.owner.set_qualification_batch(changes)
        self.activate(self.conf)

    def open_uefa_ranking(self):
        if self.conf == 2:
            self.review_ranking(UefaRankingDialog)

    def review_ranking(self, dialog_type):
        if self._loading:
            return
        owner, base = self.owner.project.recipe, self.owner.project.base
        baseline = {k: Q.state(owner, k)[1] for k in Q.keys(owner)}
        draft_before = deepcopy(self.owner._values)
        tables = self.table_stamp()
        dialog = dialog_type(self, self.recipe(), self.sources, self.conf)
        accepted = dialog.exec() == QDialog.Accepted
        proposal = deepcopy(dialog.proposal)
        dialog.deleteLater()
        if accepted:
            current = {k: Q.state(self.owner.project.recipe, k)[1] for k in Q.keys(self.owner.project.recipe)}
            if owner is not self.owner.project.recipe or base != self.owner.project.base or tables != self.table_stamp() or current != baseline or self.owner._values != draft_before:
                self.set_state(_("The project changed while reviewing UEFA Ranking. Open the ranking again; nothing was applied.") if self.conf == 2 else
                               _("The project changed while previewing. Generate the preset again; nothing was applied."))
                return
            self.owner.set_qualification_batch(proposal)
            self.activate(self.conf)

    def auto_assign(self):
        if self.conf not in (4, 6) or self._loading or self._auto_running:
            return
        recipe = self.recipe()
        concacaf = self.conf == 6
        if not concacaf and not Q.modern(recipe):
            error(self, "Cannot auto-assign qualification places", _("Enable Modern CONMEBOL competitions before using automatic allocation.")
                  + "\n\n" + _("No qualification places were changed."))
            return
        owner, base = self.owner.project.recipe, self.owner.project.base
        def allocation_snapshot(value):
            if not concacaf:
                return A.snapshot(value)
            return {key: deepcopy(value.get(key)) for key in
                    ("leagues", "concacaf", "game_europe", "_id_spent")}

        snapshot = allocation_snapshot(recipe)
        if concacaf:
            config = B.concacaf.integration_draft(recipe)
            if (any(config["champions_access"].values()) or any(config["regional_access"].values())) and not ask(
                    self, "Auto-assign qualification places",
                    _("Replace Champions Cup places and complete the enabled regional cups in the draft? Buildable regional allocations are kept.")):
                return
        draft = deepcopy(self.owner._values)
        tables = self.table_stamp()
        self._auto_running = True
        self.generate_button.setEnabled(False)
        self.clear_button.setEnabled(False)

        def calculate(_progress):
            try:
                return True, CA.generate(recipe, base) if concacaf else A.generate(snapshot, base)
            except (A.AllocationError, B.BuildError) as exc:
                return False, str(exc)

        def done(result):
            if not isValid(self):
                return
            self._auto_running = False
            self.clear_button.setEnabled(not self._loading and bool(self.clear_changes()))
            if owner is not self.owner.project.recipe or base != self.owner.project.base:
                return
            self.generate_button.setEnabled(not self._loading)
            if tables != self.table_stamp() or draft != self.owner._values or snapshot != allocation_snapshot(self.recipe()):
                error(self, "Cannot auto-assign qualification places", _("The world changed during automatic allocation. Try again; no qualification places were changed."))
                return
            success, value = result
            if not success:
                error(self, "Cannot auto-assign qualification places", value)
                return
            changes, access = value if concacaf else (value, None)
            if changes:
                self.owner.set_qualification_batch(changes)
            self.activate(self.conf)
            if concacaf:
                self.set_state(CA.summary(access))
            else:
                self.set_state(_("All 89 CONMEBOL places are set in the CUPS draft. Review them, then Apply to save or Discard changes to restore."))

        def failed(trace):
            import logging
            logging.getLogger(__name__).error("Automatic qualification allocation failed:\n%s", trace)
            done((False, _("The game or league data could not be verified. No qualification places were changed.")))

        run_job(calculate, done, failed)

    def show_first(self):
        if self.conf != 2:
            return
        if self.first is None:
            from .first_season import FirstSeasonEditor
            self.first = FirstSeasonEditor(self)
            self.stack.addWidget(self.first)
            self.first.restore_view(self._saved_view.get("first_view", {}))
        self.stack.setCurrentWidget(self.first)
        self.toolbar.hide()
        self.first.activate()

    def back_to_sources(self):
        self.stack.setCurrentWidget(self.splitter)
        self.toolbar.show()

    def view_state(self):
        return {"selected": self._selected, "search": self.search.text(),
                "first": self.first is not None and self.stack.currentWidget() is self.first,
                "first_view": self.first.view_state() if self.first else {},
                "sizes": self.splitter.sizes() if self.overview_scroll.widget() else self._wide_sizes,
                "queries": dict(self._queries), "selections": dict(self._selections)}

    def restore_view(self, state):
        self._saved_view = state
        self._queries = dict(state.get("queries", {}))
        self._selections = dict(state.get("selections", {}))
        selected = state.get("selected")
        self._selected = tuple(selected) if selected else None
        self.search.setText(state.get("search", ""))
        sizes = state.get("sizes")
        if sizes and len(sizes) == 3 and all(sizes):
            self._wide_sizes = sizes
            if self.overview_scroll.widget():
                self.splitter.setSizes(sizes)
        if state.get("first"):
            self.show_first()
