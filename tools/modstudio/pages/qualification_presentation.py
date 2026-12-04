"""Read-only presentation of existing qualification calculations and preset results."""
from collections import Counter
from dataclasses import dataclass
from PySide6.QtCore import QRectF, QSize, Qt
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLabel, QCheckBox, QTreeWidget,
                              QTreeWidgetItem, QHeaderView, QFrame, QHBoxLayout,
                              QLineEdit, QPlainTextEdit)
import fl26world as W
from .. import qualification_data as Q, i18n, theme
from ..i18n import _
from ..ui import hint, Fold, suppress_cell_highlight
from .leagues import fold

CHANGE_COLOR = "#f5ad40"


def destination_name(target, recipe):
    if isinstance(target, tuple):
        return _(Q.QUALIFYING_NAMES[target[0]])
    names = dict(W.COMPETITIONS)
    if target in Q.B.concacaf.ACCESS_TARGETS:
        names.update(Q.concacaf_destinations(recipe))
    if target in (3, 9) and Q.modern(recipe):
        return _("%s — group stage") % _(names[target])
    return _(names[target]) if target in names else _("Unavailable destination")


def position_name(position, association=False):
    if association:
        return _("Association rank %d") % position
    if position == 0:
        return _("Cup winner")
    if position < 0 or i18n.CODE != "en":
        return _("Position %d") % position
    suffix = "th" if 10 <= position % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(position % 10, "th")
    return _("%s place") % (str(position) + suffix)


@dataclass(frozen=True)
class AllocationRow:
    target: int | tuple
    name: str
    places: str
    status: str
    problem: bool = False
    assigned: int | None = None
    required: int | None = None
    invalid: bool = False


def allocation_rows(sources, recipe, conf, fl27=False, routes=None, concacaf_access=None, pending=False):
    counts = {} if conf == 6 else Q.allocation_counts(sources, recipe, conf, fl27)[0]
    allowed = dict(Q.destinations(conf, recipe))
    rows = []
    if conf == 6:
        access = concacaf_access or {}
        totals = Q.concacaf_totals(access)
        config = Q.read_concacaf(recipe)
        for target, name in allowed.items():
            key = Q.B.concacaf.ACCESS_TARGETS[target]
            if key in totals:
                n, capacity = totals[key]
            else:
                branch = Q.CONCACAF_ACCESS[key]
                n = len(config[branch].get(key, ()))
                capacity = Q.B.concacaf.REGIONAL_TOTALS.get(key)
                if capacity is None:
                    status = _("Checking the current competition plan...") if pending else _("Plan unavailable")
                    rows.append(AllocationRow(target, name, "?", status, assigned=n))
                    continue
            status = (_("Complete") if n == capacity else _("%d still to assign") % (capacity - n)
                      if n < capacity else _("%d above capacity") % (n - capacity))
            report = access.get("champions_cup" if key in Q.B.concacaf.ACCESS_STAGES else key, {})
            rows.append(AllocationRow(target, name, "%d / %d" % (n, capacity), status, n != capacity,
                                      n, capacity, bool(report.get("errors"))))
    elif conf == 2 and fl27:
        for c in UEFA_COMPETITIONS:
            if c not in allowed:
                continue
            status = _("Entry routes depend on the current competition plan.")
            problem = False
            if routes is not None:
                phase, qualifying, overflow = routes[c]
                status = _("%(phase)d league-phase entries, %(qualifying)d qualifying entries")
                status %= dict(phase=phase, qualifying=qualifying)
                if overflow:
                    problem = True
                    status += " / " + _("%d without a planner slot") % overflow
            rows.append(AllocationRow(c, destination_name(c, recipe), compact_uefa(counts, c), status, problem))
    elif conf == 2:
        comps = [c for c, n in counts.items() for _i in range(n)] + [e[2] for e in W.HOLDERS]
        for c, (n, capacity) in W.europe_count(comps, bool(recipe.get("uecl", True))).items():
            status = (_("%d automatically filled") % (capacity - n) if n < capacity else
                      _("%d above direct places; qualifying/access rules apply") % (n - capacity) if n > capacity else
                      _("Direct places filled"))
            rows.append(AllocationRow(c, destination_name(c, recipe), "%d / %d" % (n, capacity), status))
        for c in (10, 11, 12):
            if c in allowed:
                rows.append(AllocationRow(c, destination_name(c, recipe), str(counts[c]), _("Resolved by access list and seeding")))
    elif conf == 4 and Q.modern(recipe):
        for c, capacity in Q.MODERN_TOTALS.items():
            if c == 18:
                continue
            n = counts[c]
            status = (_("Complete") if n == capacity else _("%d still to assign") % (capacity - n)
                      if n < capacity else _("%d above capacity") % (n - capacity))
            rows.append(AllocationRow(c, destination_name(c, recipe), "%d / %d" % (n, capacity), status, n != capacity,
                                      n, capacity))
    else:
        qualifying = Q.qualifying_cups(conf, fl27)
        for c in allowed:
            status = _("Check plan for final field")
            places = str(counts[c])
            if conf == 4:
                status = _("Game defaults and custom places")
                places = _("%d explicit places") % counts[c]
            elif c == 5:
                status = _("Native access retained; check plan")
            rows.append(AllocationRow(c, destination_name(c, recipe), places, status, assigned=counts[c]))
            if c in qualifying:
                target = (c, True)
                rows.append(AllocationRow(target, destination_name(target, recipe), str(counts[target]), status, assigned=counts[target]))
    return rows


UEFA_COMPETITIONS = (0, 1, 2)


def configured_uefa(source, recipe):
    return Counter(c for entry in Q.editable_rows(source, recipe)
                   if (pair := Q.place_key(entry)) is not None
                   and (c := pair[1]) in (*UEFA_COMPETITIONS, *W.PLAYOFFS))


def compact_uefa(counts, cup):
    phase, qualifying = counts[cup], counts[cup + W.UCLQ]
    if phase and qualifying:
        return f"{phase} + {qualifying}Q"
    if qualifying:
        return f"{qualifying}Q"
    return str(phase)


def configured_uefa_totals(sources, recipe):
    totals = Counter()
    for source in sources:
        totals.update(configured_uefa(source, recipe))
    return [AllocationRow(c, destination_name(c, recipe),
                          compact_uefa(totals, c) if c != 2 or recipe.get("uecl", True) else _("Inactive"),
                          _("Configured places"))
            for c in UEFA_COMPETITIONS]


def uefa_entry_stage_notes(fl27, uecl):
    notes = [_("Configured league-phase places can enter qualifying when the league phase is full. "
               "The world plan determines the format and final entry stages.")]
    if fl27 and uecl:
        # The room calculation needs an access list with all three qualifying destinations present.
        access = [(0, 0, c, 0) for c in W.PLAYOFFS]
        for rounds, label in ((W.C_CONFIG, _("FL27 expanded qualifying")),
                              (W.CW_CONFIG, _("FL27 wide Conference qualifying"))):
            room = W.direct_room(access, rounds)
            notes.append(_("%(format)s — worldwide league-phase capacity: CL %(cl)d, EL %(el)d, ECL %(ecl)d.")
                         % dict(format=label, cl=room[0], el=room[1], ecl=room[2]))
        notes += [_("In the wide format, Conference League places configured for the league phase enter its play-off or qualifying. "
                    "In either expanded format, some Conference League qualifying places can move to Europa League qualifying."),
                  _("With the FL27 first-round format, Europa League qualifying places enter Conference League qualifying.")]
    elif not uecl:
        notes.append(_("Conference League is disabled; saved places are inactive."))
    return notes


def uefa_breakdown(source, recipe, fl27):
    rows = [pair for entry in Q.editable_rows(source, recipe) if (pair := Q.place_key(entry)) is not None]
    lines = []
    for c in UEFA_COMPETITIONS:
        name = destination_name(c, recipe)
        if c == 2 and not recipe.get("uecl", True):
            name += " (" + _("Inactive") + ")"
        lines += [name]
        for target, label in ((c, _("Configured for the league phase")), (c + W.UCLQ, _("Configured for qualifying"))):
            positions = ", ".join(position_name(p) for p, cup in rows if cup == target)
            lines.append(_("%(stage)s: %(places)s") % dict(stage=label, places=positions or _("No place")))
        lines.append("")
    if source.kind == "game" and Q.effective(source, recipe) != Q.editable_rows(source, recipe):
        inherited = [pair for entry in source.native if (pair := Q.place_key(entry)) is not None
                     and pair[1] in (*UEFA_COMPETITIONS, *W.PLAYOFFS)]
        if inherited:
            lines.append(_("The game retains these inherited entries: %s")
                         % ", ".join("%s — %s" % (position_name(pos), destination_name(cup, recipe))
                                     for pos, cup in inherited))
            lines.append("")
    uecl = recipe.get("uecl", True)
    wide_redirects = sum(cup == 2 for _position, cup in rows)
    if fl27 and uecl and wide_redirects:
        lines += [_("If the world uses wide Conference qualifying, all %d of this association's configured "
                    "Conference League league-phase places enter qualifying instead.") % wide_redirects, ""]
    return lines + uefa_entry_stage_notes(fl27, uecl)


class AllocationBar(QWidget):
    """Paint proportions without adding a focusable control or imposing a column width."""
    def __init__(self, segments):
        super().__init__()
        self.segments = segments
        self.setFixedHeight(5)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(theme.LINE2))
        left = 0.0
        for fraction, color in self.segments:
            width = self.width() * fraction
            painter.fillRect(QRectF(left, 0, width, self.height()), QColor(color))
            left += width


def allocation_stage(target, conf):
    if isinstance(target, tuple):
        return target[0], _("Preliminary round")
    if conf == 6 and target in (Q.B.concacaf.TARGET, Q.B.concacaf.ROUND_OF_16):
        return Q.B.concacaf.TARGET, _("Round One" if target == Q.B.concacaf.TARGET else "Round of 16")
    if conf == 4:
        stages = {3: (3, "Group stage"), 4: (3, "Qualifying"), W.LIB_F1: (3, "Phase 1"),
                  W.LIB_F2: (3, "Phase 2"), 9: (9, "Group stage"), W.SUD_FIRST: (9, "First stage")}
        if target in stages:
            group, stage = stages[target]
            return group, _(stage)
    if target in Q.qualifying_cups(conf, True):
        return target, _("Direct places")
    return target, ""


class AllocationOverview(QWidget):
    def __init__(self, owner):
        super().__init__()
        self.owner = owner
        self.rows = ()
        self._displayed = None
        self.panels = {}
        self.logo_labels = {}
        self.layout_body = QVBoxLayout(self)
        self.layout_body.setContentsMargins(0, 0, 0, 0)
        self.layout_body.setSpacing(5)
        self.groups = QVBoxLayout()
        self.groups.setSpacing(5)
        self.layout_body.addLayout(self.groups)
        self.routes = Fold("Effective entry routes")
        self.field_help = Fold("How qualification works")
        self.field_help.body.addWidget(hint(_("Configured places show the represented entry routes. Check the competition plan for the final field.")))
        self.layout_body.addWidget(self.field_help)
        self.route_text = hint("")
        self.routes.body.addWidget(self.route_text)
        self.layout_body.addWidget(self.routes)
        owner.competition_artwork_changed.connect(self.refresh_icons)

    def identity(self, target):
        if target in UEFA_COMPETITIONS and self.owner.confederation.currentData() == 2:
            key = ("game:ucl", "game:uel", "uecl")[target]
        else:
            conf = self.owner.confederation.currentData()
            candidates = [c for c in self.owner.rows if c.confederation == conf]
            match = next((c for c in candidates if target in c.targets), None)
            if match is None:
                match = next((c for c in candidates if c.storage == "generated" and c.number == target), None)
            key = match.key if match else None
        c = self.owner.competitions.get(key)
        if c is None:
            return None, ""
        return key, self.owner._values[("identity", key, "name")] or c.title or _(c.name)

    def refresh_icons(self):
        for key, label in self.logo_labels.items():
            icon = self.owner.competition_icon(key)
            label.setPixmap(icon.pixmap(22))
            label.setVisible(not icon.isNull())

    def panel(self, competition_id, key, title):
        card = QFrame()
        card.setObjectName("allocationCompetition")
        card.setStyleSheet("QFrame#allocationCompetition { border: 1px solid %s; background: %s; }"
                           % (theme.BORDER, theme.PANEL))
        layout = QVBoxLayout(card)
        layout.setContentsMargins(7, 5, 7, 5)
        layout.setSpacing(3)
        header = QHBoxLayout()
        header.setSpacing(5)
        if key:
            logo = QLabel()
            logo.setFixedSize(22, 22)
            logo.hide()
            header.addWidget(logo)
            self.logo_labels[key] = logo
        name = QLabel(title)
        name.setWordWrap(True)
        name.setObjectName("section")
        header.addWidget(name, 1)
        layout.addLayout(header)
        self.groups.addWidget(card)
        self.panels[competition_id] = card
        return layout

    def display(self, rows, conf, recipe, sources, fl27):
        self.rows = tuple(rows)
        configured = Counter()
        if conf == 2:
            for source in sources:
                configured.update(configured_uefa(source, recipe))
        grouped = {}
        identities = {}
        for row in rows:
            target, stage = allocation_stage(row.target, conf)
            if conf == 2 and row.target in W.PLAYOFFS:
                continue
            key, name = self.identity(target)
            identities[target] = key, name or row.name
            grouped.setdefault(target, []).append((stage, row))
        display = self.rows, configured, identities, conf, fl27, i18n.CODE
        if display == self._displayed:
            return
        self._displayed = display
        while self.groups.count():
            card = self.groups.takeAt(0).widget()
            card.hide()
            card.deleteLater()
        self.panels.clear()
        self.logo_labels.clear()
        guidance = []
        for target, stages in grouped.items():
            key, name = identities[target]
            layout = self.panel(target, key, name)
            if conf == 2:
                direct, qualifying = configured[target], configured[target + W.UCLQ]
                total = direct + qualifying
                line = QHBoxLayout()
                for text, count, color in (("Direct places: %d", direct, theme.ACCENT),
                                           ("Qualifying places: %d", qualifying, theme.WARN)):
                    label = hint(_(text) % count)
                    label.setStyleSheet("color: %s;" % color)
                    line.addWidget(label, 1)
                layout.addLayout(line)
                layout.addWidget(hint(_("Total configured places: %d") % total))
                segments = [(direct / total, theme.ACCENT), (qualifying / total, theme.WARN)] if total else []
                layout.addWidget(AllocationBar(segments))
                guidance.append(name + ": " + stages[0][1].status)
                continue
            if conf in (3, 5, 7):
                direct = sum(r.assigned or 0 for _stage, r in stages if not isinstance(r.target, tuple))
                preliminary = next((r.assigned for _stage, r in stages if isinstance(r.target, tuple)), None)
                total = direct + (preliminary or 0)
                metrics = QHBoxLayout()
                for caption, value, color in (("Direct", direct, theme.ACCENT),
                                               ("Preliminary", preliminary, theme.WARN),
                                               ("Configured", total, theme.TEXT)):
                    if value is None:
                        continue
                    column = QVBoxLayout()
                    column.setSpacing(1)
                    column.addWidget(hint(_(caption)))
                    number = QLabel(str(value))
                    number.setStyleSheet("color: %s;" % color)
                    column.addWidget(number)
                    metrics.addLayout(column, 1)
                layout.addLayout(metrics)
                layout.addWidget(AllocationBar([(direct / total, theme.ACCENT),
                                                ((preliminary or 0) / total, theme.WARN)] if total else []))
                continue
            for stage, row in stages:
                label = hint((stage + "  /  " if stage else "") +
                             (_("%d / %d places") % (row.assigned, row.required) if row.required is not None else
                              _("%d assigned") % row.assigned if row.assigned is not None else row.places))
                layout.addWidget(label)
                status = hint(_("Invalid allocation") if row.invalid else row.status)
                layout.addWidget(status)
                if row.required is not None:
                    color = (theme.DANGER if row.invalid or row.assigned > row.required else
                             theme.GOOD if row.assigned == row.required else theme.WARN)
                    status.setStyleSheet("color: %s;" % color)
                    if row.required > 0:
                        layout.addWidget(AllocationBar([(min(1.0, row.assigned / row.required), color)]))
        self.field_help.setVisible(conf in (3, 5, 7))
        self.routes.setVisible(bool(guidance))
        if guidance:
            self.route_text.setText("\n".join(guidance + uefa_entry_stage_notes(fl27, recipe.get("uecl", True))))
        self.refresh_icons()


class PresetPreview(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.summary = hint("")
        layout.addWidget(self.summary)
        self.show_unchanged = QCheckBox(_("Show unchanged sources"))
        self.show_unchanged.toggled.connect(self.populate)
        layout.addWidget(self.show_unchanged)
        self.legend = hint(_("Highlighted in orange: changed qualification places"))
        self.legend.setStyleSheet("color: %s;" % CHANGE_COLOR)
        layout.addWidget(self.legend)
        self.tree = QTreeWidget()
        suppress_cell_highlight(self.tree)
        self.tree.setColumnCount(3)
        self.tree.setHeaderLabels([_("Qualification source"), _("Current"), _("Proposed")])
        self.tree.setWordWrap(True)
        self.tree.setMinimumHeight(0)
        for col in range(3):
            self.tree.header().setSectionResizeMode(col, QHeaderView.Stretch)
        layout.addWidget(self.tree, 1)
        self.details = Fold("Show technical details")
        self.technical = QPlainTextEdit()
        self.technical.setReadOnly(True)
        self.technical.setMaximumHeight(150)
        self.details.body.addWidget(self.technical)
        layout.addWidget(self.details)
        self._data = None

    def display(self, sources, included, before, after, conf, changes, notes, complete, all_sources=None, warning_count=None, fl27=False):
        self._data = sources, before, after, conf, changes
        self._fl27 = fl27
        qualifying = bool(Q.qualifying_cups(conf, fl27))
        self._all_sources = sources if all_sources is None else all_sources
        changed_places = sum(sum(old.get(p) != new.get(p) for p in old.keys() | new.keys())
                             for s in sources for old, new in [(self.assignments(s, before, qualifying), self.assignments(s, after, qualifying))])
        conf_name = {2: "UEFA", 3: "AFC", 4: "CONMEBOL", 5: "CAF", 6: "CONCACAF", 7: "OFC"}[conf]
        status = _("Ready for draft") if complete else _("Review required — proposal cannot be confirmed")
        warnings = len(notes) if warning_count is None else warning_count
        problems = [r.name + ": " + r.status for r in self.totals(after, conf) if r.problem]
        summary = _("%s · %d included sources · %d changed places") % (conf_name, included, changed_places)
        self.summary.setText(summary + "\n" + status + ("\n" + "; ".join(problems) if problems else "")
                             + ("\n" + _("%d warnings — review technical details before confirming.") % warnings if warnings and complete else "")
                             + ("\n" + _("UEFA ranking and seeding will also be updated.") if conf == 2 and any(k[:2] == ("qualification", "root") for k in changes) else "")
                             + ("\n" + _("Review validation warnings in Show technical details.") if notes and not complete else ""))
        raw = []
        for source in sources:
            raw.extend([source.name, "Current: %r" % Q.effective(source, before), "Proposed: %r" % Q.effective(source, after)])
        raw += Q.overview(self._all_sources, after, conf, fl27) + notes
        self.technical.setPlainText("\n".join(raw))
        self.populate()

    def totals(self, recipe, conf):
        return allocation_rows(self._all_sources, recipe, conf, self._fl27)

    @staticmethod
    def assignments(source, recipe, qualifying=False):
        result = {}
        marks = Q.preliminary_index(Q.source_preliminary(source, recipe)) if qualifying else {}
        for row in Q.effective(source, recipe):
            try:
                p, target = map(int, row)
                result.setdefault(p, []).append(Q.qualify_destination(p, target, marks))
            except (TypeError, ValueError):
                continue
        return result

    def populate(self, *_args):
        if self._data is None:
            return
        sources, before, after, conf, changes = self._data
        fl27 = self._fl27
        qualifying = bool(Q.qualifying_cups(conf, fl27))
        self.tree.clear()
        totals = QTreeWidgetItem([_("Allocation overview"), _("Current"), _("Proposed")])
        old_totals = {r.target: r for r in self.totals(before, conf)}
        for row in self.totals(after, conf):
            old = old_totals.get(row.target)
            values = [row.name, (old.places + " · " + old.status) if old else _("No place"), row.places + " · " + row.status]
            child = QTreeWidgetItem(values)
            for col, value in enumerate(values):
                child.setToolTip(col, value)
            totals.addChild(child)
        self.tree.addTopLevelItem(totals)
        totals.setExpanded(True)
        groups = []
        for source in sources:
            old, new = self.assignments(source, before, qualifying), self.assignments(source, after, qualifying)
            changed = old != new or source.draft_key in changes
            if not changed and not self.show_unchanged.isChecked():
                continue
            group = QTreeWidgetItem([source.name + " — " + source.country,
                                     _("Changed") if changed else _("Unchanged"), ""])
            group.setToolTip(0, group.text(0))
            for pos in sorted(old.keys() | new.keys(), key=lambda p: (p == 0, p)):
                current = ", ".join(destination_name(c, before) for c in old.get(pos, [])) or _("No place")
                proposed = ", ".join(destination_name(c, after) for c in new.get(pos, [])) or _("No place")
                child = QTreeWidgetItem([position_name(pos, source.kind == "association"), current, proposed])
                different = old.get(pos) != new.get(pos)
                child.setData(0, Qt.UserRole, different)
                for col, text in enumerate((child.text(0), current, proposed)):
                    child.setToolTip(col, text)
                    child.setForeground(col, QColor(CHANGE_COLOR if different else "#98a5b5"))
                group.addChild(child)
            if not group.childCount():
                group.addChild(QTreeWidgetItem([_("No explicit places"), _("No place"), _("No place")]))
            groups.append((not changed, source.name.casefold(), group))
        for _unchanged, _name, group in sorted(groups, key=lambda g: g[:2]):
            self.tree.addTopLevelItem(group)
            group.setExpanded(True)


class UefaReview(QWidget):
    """Review effective UEFA access changes for the current ranking proposal."""
    def __init__(self, neutral_flag):
        super().__init__()
        self._neutral_flag = neutral_flag
        self._flags = {}
        self._groups = []
        self.changed_associations = 0
        layout = QVBoxLayout(self)
        self.summary = hint("")
        layout.addWidget(self.summary)
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Find a country or league..."))
        self.search.setAccessibleName(self.search.placeholderText())
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.filter_groups)
        layout.addWidget(self.search)

        self.tree = QTreeWidget()
        suppress_cell_highlight(self.tree)
        self.tree.setHeaderLabels([_("Association / position"), _("Change"), _("Current"), _("Proposed")])
        self.tree.setWordWrap(True)
        self.tree.setIconSize(QSize(26, 18))
        self.tree.setMinimumHeight(65)
        for col in (0, 2, 3):
            self.tree.header().setSectionResizeMode(col, QHeaderView.Stretch)
        self.tree.header().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        layout.addWidget(self.tree, 1)
        self.empty = hint("")
        layout.addWidget(self.empty)

        self.warnings, self.warning_text = self.add_fold(layout, "Allocation warnings")
        self.totals, self.total_text = self.add_fold(layout, "Allocation overview")
        self.details, self.technical = self.add_fold(layout, "Show technical details")

    @staticmethod
    def add_fold(layout, title):
        fold_widget = Fold(title)
        text = QPlainTextEdit()
        text.setReadOnly(True)
        text.setAccessibleName(_(title))
        text.setMinimumHeight(65)
        text.setMaximumHeight(110)
        fold_widget.body.addWidget(text)
        layout.addWidget(fold_widget)
        return fold_widget, text

    @staticmethod
    def assignments(source, recipe):
        return {p: Counter(c for c in targets if c in (*UEFA_COMPETITIONS, *W.PLAYOFFS))
                for p, targets in PresetPreview.assignments(source, recipe).items()}

    def set_flags(self, icons):
        self._flags.update(icons)
        for source, item in self._groups:
            item.setIcon(0, self._flags.get(source.country, self._neutral_flag))

    def clear_proposal(self, status):
        self.tree.clear()
        self._groups = []
        self.changed_associations = 0
        self.summary.setText(status)
        for widget in (self.search, self.tree, self.empty, self.warnings, self.totals, self.details):
            widget.hide()

    def display(self, sources, included, before, after, notes, complete, fl27):
        for widget in (self.search, self.tree, self.totals, self.details):
            widget.show()
        self.tree.clear()
        self._groups = []
        for source in sorted(sources, key=lambda s: (fold(s.country), fold(s.name))):
            old, new = self.assignments(source, before), self.assignments(source, after)
            positions = []
            for pos in sorted(old.keys() | new.keys(), key=lambda p: (p == 0, p)):
                current, proposed = old.get(pos, Counter()), new.get(pos, Counter())
                if current == proposed:
                    continue
                if not current:
                    label, color = _("Added"), "#7fcb9b"
                elif not proposed:
                    label, color = _("Removed"), "#f19292"
                else:
                    label, color = _("Modified"), CHANGE_COLOR
                values = (position_name(pos), label,
                          ", ".join(destination_name(c, before) for c in sorted(current.elements())) or _("No place"),
                          ", ".join(destination_name(c, after) for c in sorted(proposed.elements())) or _("No place"))
                child = QTreeWidgetItem(list(values))
                child.setForeground(1, QColor(color))
                for col, value in enumerate(values):
                    child.setToolTip(col, value)
                positions.append(child)
            if not positions:
                continue
            title = "%s — %s" % (source.country, source.name)
            count = len(positions)
            group = QTreeWidgetItem([title, str(count)])
            group.setToolTip(0, title)
            group.setToolTip(1, _("Changed qualification positions: %d") % count)
            group.addChildren(positions)
            self.tree.addTopLevelItem(group)
            group.setExpanded(False)
            self._groups.append((source, group))
        self.set_flags({})
        self.changed_associations = len(self._groups)
        inactive = _("Conference League is off. Existing Conference allocations are retained as inactive data, not generated anew.")
        warnings = [note for note in notes if note != inactive]
        summary = _("%(included)d included associations · %(changed)d associations with place changes · %(warnings)d warnings")
        self.summary.setText(summary % dict(included=included, changed=self.changed_associations, warnings=len(warnings))
                             + ("\n" + _("Review required — proposal cannot be confirmed") if not complete else ""))
        self.filter_groups(self.search.text())

        self.warnings.setVisible(bool(warnings))
        context = _("These warnings describe the ranking proposal. If a competition runs out of room, "
                    "the remaining entries can miss out. The final world plan determines which places fit.")
        self.warning_text.setPlainText(context + "\n\n" + "\n\n".join(warnings))
        old = {r.target: r.places for r in configured_uefa_totals(sources, before)}
        self.total_text.setPlainText(_("Configured places") + "\n" + "\n".join(
            "%s: %s → %s" % (r.name, old[r.target], r.places) for r in configured_uefa_totals(sources, after)))

        raw = []
        for source in sources:
            raw.extend([source.name, _("Current: %s") % repr(Q.effective(source, before)),
                        _("Proposed: %s") % repr(Q.effective(source, after))])
        raw += uefa_entry_stage_notes(fl27, after.get("uecl", True)) + list(notes)
        for key, label in (("uefa_rank", _("UEFA association order")), ("uefa_off", _("Excluded UEFA associations")),
                           ("uefa_seed", _("UEFA seeding"))):
            raw.extend([label, _("Current: %s") % repr(before.get(key)), _("Proposed: %s") % repr(after.get(key))])
        self.technical.setPlainText("\n".join(raw))

    def filter_groups(self, text):
        query = fold(text.strip())
        visible = 0
        for source, item in self._groups:
            match = query in fold(source.country) or query in fold(source.name)
            item.setHidden(not match)
            visible += match
        self.empty.setVisible(not visible)
        self.empty.setText(_("No changed associations match the search.") if self._groups else
                           _("No qualification positions change. Ranking order and seeding can still change."))
