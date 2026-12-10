"""Cups > International: FIFA's club competitions of the world (feature/cwc32).

The Intercontinental Cup is the game's own Club World Cup of today -- four clubs, the continental
champions, a semi-final and a final in mid-December -- and is always listed. "Add Club World Cup"
puts the Club World Cup of 32 into the world (the recipe's club_world_cup, leaguebuilder.cwc_config):
competition 1 becomes the 2025 format, and the four-club cup can stay as the Intercontinental, a
competition of its own. With no free competition id the Intercontinental takes the ids of a cup the
world builds, picked here (that cup is unticked in its league on Apply).
"""
import json
import os
import re
from copy import deepcopy

from PySide6.QtCore import Qt, Signal, QTimer, QEvent
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QListWidgetItem, QSplitter, QLabel,
                               QFormLayout, QScrollArea, QFrame, QCheckBox, QPushButton, QSizePolicy, QLayout,
                               QSpinBox, QLineEdit, QTreeWidget, QTreeWidgetItem, QAbstractItemView)

import leaguebuilder as B
import continental_emblems as E
from .. import filecache, league_artwork, theme
from ..competition_catalog import put
from ..i18n import _
from ..ui import FlowLayout, Fold, hint, row, ask, helped
from .builder import (PictureField, CompetitionLogoVariant, pixmap,
                      world_dir, world_logo)
from .continental import CompetitionList, ContinentalEditor
from .cup_editors import CupConflict

IC, CWC = "intercontinental", "club_world_cup"
DEFAULTS = {"on": False, "every": 4, "first": 2029, "keep_old": True, "old_name": B.CWC_OLD_NAME, "replace": None,
            "logo": None}
# the Intercontinental's logo is the game's Club World Cup's (competition 1): edits.competitions,
# as Competition Names keeps it, whether the cup of 32 is on or not (leaguebuilder.picture_jobs)
IC_LOGO = "ic_logo"
IC_CID = str(B.CLUB_WORLD_CUP_CID)
CWC_NAME = ("edits", "competitions", IC_CID, "name")
VARIANTS = {(cup, mode): (E.ROOT, E.key("international", cup), mode)
            for cup in (IC, CWC) for mode in E.MODES}


CWC_QUOTAS = {"UEFA": 12, "CONMEBOL": 6, "AFC": 5, "CAF": 4, "CONCACAF": 4, "OFC": 1}


def allocation_projection(plan):
    """Availability projection, using the same missing-cup check as Build's warning."""
    effective = dict(CWC_QUOTAS)
    transfers = []
    missing = dict(B.cwc_short_confeds(plan))
    for conf, count in missing.items():
        effective[conf] = 0
        destination = "AFC" if conf == "OFC" else None
        if destination:
            effective[destination] += count
        transfers.append((conf, destination, count))
    return effective, transfers


def checked_source(summary):
    """the plan Check Competition Plan's summary (competition_catalog.plan_summary) stands for in
    allocation_projection: its cups, and the integrated CONCACAF Champions Cup, which is not one
    of them (B612)"""
    return {"ccups": [{"number": number} for number in summary["cups"]],
            "concacaf_integration": {"access": summary.get("concacaf_access") or {}}}


def cwc_name(recipe):
    return ((recipe.get("edits") or {}).get("competitions") or {}).get(IC_CID, {}).get("name") or ""



def ic_logo(recipe):
    return (((recipe.get("edits") or {}).get("competitions") or {}).get(IC_CID) or {}).get("logo") or None


def put_ic_logo(recipe, path):
    """edits.competitions["1"].logo = path (an entry with neither name nor logo goes); True when changed"""
    if ic_logo(recipe) == (path or None):
        return False
    comps = recipe.setdefault("edits", {}).setdefault("competitions", {})
    entry = comps.setdefault(IC_CID, {})
    if path:
        entry["logo"] = path
    else:
        entry.pop("logo", None)
        if not (entry.get("name") or "").strip():
            comps.pop(IC_CID, None)
    return True

CWC_INFO = ("32 clubs, the 2025 format: eight groups of four played once, then a single-match knockout "
            "of sixteen, in June after the Champions League final. The draw is in late November of the "
            "year before.")
CWC_FIELD = ("12 UEFA, 6 CONMEBOL, 5 AFC, 4 CAF, 4 CONCACAF and 1 OFC. Each confederation takes the "
             "champions of its continental cup of the four seasons before the cup (a club with two titles "
             "counts once); the places left go to its best clubs in the confederation ranking (the points of "
             "the four seasons). The OFC place is the best OFC club of the OFC ranking; a world with no OFC "
             "club in the ranking gives it to the AFC. A place a confederation cannot fill (a world without its "
             "continental cup or its clubs) goes to the best club of the whole ranking not yet in, whatever its "
             "confederation. Any number of clubs of one country.")
CWC_NOTE = ("Build and install puts it in the game, with Mod Studio's modules. Start a new career "
            "afterwards: a career saved before keeps the old cup. Master League and League Mode get the "
            "confederation rankings (UEFA, CONMEBOL, CONCACAF, AFC, CAF and OFC) in Data > Ranking CWC.")
IC_INFO = ("The game's own Club World Cup: four clubs -- the continental champions -- a semi-final and a "
           "final in mid-December.")
IC_ALONE = ("In the game it is still the Club World Cup. Add the Club World Cup of 32 below to have both: "
            "this one then becomes a cup of its own under the name above, every December.")
IC_KEEP_HELP = ("The game's own Club World Cup -- four clubs, the continental champions, a semi-final and a "
                "final in mid-December -- stays in the world as a competition of its own, played every season "
                "under its name (the real Intercontinental Cup is that tournament).\n\n"
                "It needs a competition id of its own. When none is free, pick a cup of your world below: that "
                "cup is no longer built (it is unticked in its league), and the Intercontinental takes its "
                "place. A league cannot be given away here: take a league out on the Leagues page instead.\n\n"
                "Off: the old cup is gone, and the Club World Cup of 32 is the only one.")


def last_build(project):
    """(the plan of the world's last Build, its tables' folder or the game's): what is built now"""
    world = project.recipe.get("world") or ""
    game = getattr(getattr(project, "app", None), "game", None)
    livecpk = getattr(game, "livecpk_dir", "") if game is not None else ""
    root = os.path.join(livecpk, world) if world and livecpk else ""
    path = os.path.join(root, "leaguebuilder-plan.json") if root else ""
    try:
        plan = filecache.json_file(path) if path and os.path.exists(path) else None
    except (OSError, ValueError):
        plan = None                                 # a world never built, or a plan being written
    db = os.path.join(root, "common", "etc", "pesdb") if root else ""
    if not db or not os.path.exists(os.path.join(db, "CompetitionRegulation.bin")):
        db = project.base
    return (plan if isinstance(plan, dict) else {}), db


def config(recipe):
    """the editor's values of the recipe's club_world_cup (DEFAULTS when there is none)"""
    c = dict(DEFAULTS, **(recipe.get(CWC) or {}))
    c["on"] = bool(c.get("on"))
    c["keep_old"] = bool(c.get("keep_old", True))
    try:
        c["every"], c["first"] = int(c.get("every") or 4), int(c.get("first") or 2029)
    except (TypeError, ValueError):
        c["every"], c["first"] = 4, 2029
    if not c.get("old_name") or c["old_name"] in B.CWC_OLD_NAMES:
        c["old_name"] = B.CWC_OLD_NAME
    out = {k: c.get(k) for k in DEFAULTS}
    out[IC_LOGO] = ic_logo(recipe)
    out["cwc_name"] = cwc_name(recipe)
    for key, (_, target, mode) in VARIANTS.items():
        out[key] = (recipe.get(E.ROOT) or {}).get(target, {}).get(mode)
    return out


class InternationalEditor(QWidget):
    changed = Signal()
    requires_tables = False

    @staticmethod
    def refresh_inputs(project):
        recipe = project.recipe
        return (json.dumps(recipe.get(CWC), sort_keys=True), ic_logo(recipe), cwc_name(recipe),
                (recipe.get(E.ROOT) or {}).get(E.key("international", IC)),
                (recipe.get(E.ROOT) or {}).get(E.key("international", CWC)),
                [((L.get("name") or ""), bool(L.get("cup")), bool(L.get("supercup")))
                 for L in recipe.get("leagues") or []],
                [(g.get("league"), bool(g.get("super_cup")), bool(g.get("league_cup")))
                 for g in recipe.get("game_cups") or []])

    def __init__(self, parent, project, draft=None):
        super().__init__(parent)
        self.project = project
        self.rows = (IC, CWC)
        self._values = config(project.recipe)
        self._initial = dict(self._values)
        self._loading = False
        self._manual_sizes = None
        self._checked_plan = None
        self.logo_fields = {}
        self.plan, self.db = last_build(project)
        self.last_ids = self.plan.get("cup_ids") or {}
        self._free_ids = self.free_ids()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self.splitter = QSplitter(Qt.Horizontal)
        self.splitter.setChildrenCollapsible(False)
        self.splitter.installEventFilter(self)
        self.splitter.splitterMoved.connect(self.remember_sizes)
        pane = QWidget()
        pane.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Ignored)
        left = QVBoxLayout(pane)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(8)
        self.list = CompetitionList(pane)
        left.addWidget(self.list)
        self.add_button = QPushButton(_("Add Club World Cup"))
        self.add_button.setObjectName("primary")
        self.add_button.clicked.connect(self.add_cwc)
        left.addWidget(self.add_button)
        left.addStretch(1)
        self.splitter.addWidget(pane)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QScrollArea.NoFrame)
        detail = QWidget()
        self.right = right = QVBoxLayout(detail)
        right.setContentsMargins(12, 0, 4, 4)
        right.setSizeConstraint(QLayout.SetMinimumSize)
        self.title = QLabel()
        self.title.setObjectName("cardtitle")
        self.title.setWordWrap(True)
        right.addWidget(self.title)
        # -- the Intercontinental
        self.ic_body = QWidget()
        icv = QVBoxLayout(self.ic_body)
        icv.setContentsMargins(0, 0, 0, 0)
        self.name = self.name_field("old_name")
        self.ic_logo = self.appearance(icv, IC, self.name, IC_LOGO)
        self.add_format(icv, (("Semi-finals", _("%d clubs") % 4), ("Final", _("%d clubs") % 2)),
                        _("%d matches") % 3 + " / " + _("Every December"))
        self.keep = QCheckBox(_("Keep it, every December, as a cup of its own"))
        self.keep.toggled.connect(lambda on: self.set("keep_old", on))
        icv.addWidget(row(helped(self.keep, _(IC_KEEP_HELP), "Intercontinental Cup")))
        self.ic_state = QLabel("")
        self.ic_state.setWordWrap(True)
        icv.addWidget(self.ic_state)
        self.tree = QTreeWidget()
        self.tree.setHeaderLabels([_("Competition"), _("Competition ID")])
        self.tree.setRootIsDecorated(True)
        self.tree.setMinimumHeight(220)
        self.tree.setSelectionMode(QAbstractItemView.SingleSelection)
        self.tree.itemSelectionChanged.connect(self.tree_picked)
        icv.addWidget(self.tree)
        right.addWidget(self.ic_body)
        # -- the Club World Cup of 32
        self.cwc_body = QWidget()
        cv = QVBoxLayout(self.cwc_body)
        cv.setContentsMargins(0, 0, 0, 0)
        self.cwc_name = self.name_field("cwc_name")
        self.cwc_name.setPlaceholderText(_("Club World Cup"))
        self.cwc_logo = self.appearance(cv, CWC, self.cwc_name, "logo")
        self.add_format(cv, (("Group stage", _("8 groups of 4")), ("Round of 16", _("%d clubs") % 16),
                             ("Quarter-finals", _("%d clubs") % 8), ("Semi-finals", _("%d clubs") % 4),
                             ("Final", _("One match"))),
                        _("%d clubs") % 32 + " / " + _("%d matches") % 63 + " / " + _("No third-place match"))
        cv.addWidget(ContinentalEditor.section_heading("Qualification"))
        self.add_quotas(cv)
        guide = Fold("How qualification works")
        guide.body.addWidget(hint(_(CWC_FIELD)))
        guide.body.addWidget(hint(_(CWC_NOTE)))
        cv.addWidget(guide)
        self.last_edition = hint("")
        cv.addWidget(self.last_edition)
        f2 = QFormLayout()
        f2.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.every = QSpinBox()
        self.every.setRange(1, B.CWC_EVERY_MAX)
        self.every.valueChanged.connect(lambda v: self.set("every", v))
        self.first = QSpinBox()
        self.first.setRange(2000, 2200)
        self.first.valueChanged.connect(lambda v: self.set("first", v))
        f2.addRow(_("Every"), row(self.every, QLabel(_("years, first in")), self.first, "stretch"))
        cv.addWidget(hint(_("Competition ID: %d") % B.CLUB_WORLD_CUP_CID))
        cv.addWidget(ContinentalEditor.section_heading("Scheduled editions"))
        cv.addLayout(f2)
        self.editions = QWidget()
        self.edition_layout = FlowLayout(self.editions, spacing=5)
        cv.addWidget(self.editions)
        self._years = None
        self.remove_button = QPushButton(_("Remove Club World Cup"))
        self.remove_button.clicked.connect(self.remove_cwc)
        cv.addWidget(row(self.remove_button, "stretch"))
        right.addWidget(self.cwc_body)
        right.addStretch()
        scroll.setWidget(detail)
        self.splitter.addWidget(scroll)
        self.splitter.setStretchFactor(1, 1)
        layout.addWidget(self.splitter, 1)
        self.list.currentItemChanged.connect(lambda *_a: self.show_selected())
        self.fill_tree()
        self.sync()

    def remember_sizes(self, *_args):
        self._manual_sizes = self.splitter.sizes()

    def eventFilter(self, watched, event):
        if (watched is self.splitter and event.type() in (QEvent.Show, QEvent.Resize)
                and not self._manual_sizes):
            QTimer.singleShot(0, self.default_sizes)
        return super().eventFilter(watched, event)

    def default_sizes(self):
        if self.splitter.isVisible() and not self._manual_sizes:
            width = self.splitter.width() - self.splitter.handleWidth()
            if width > 400:
                self.splitter.setSizes([round(width * .25), round(width * .75)])

    def name_field(self, key):
        field = QLineEdit()
        field.setMaxLength(60)
        field.setMinimumWidth(150)
        field.setMaximumWidth(360)
        field.textChanged.connect(lambda value: self.set(key, value.strip() or (B.CWC_OLD_NAME if key == "old_name" else "")))
        return field

    def appearance(self, layout, cup, name, key):
        layout.addWidget(ContinentalEditor.section_heading("Appearance"))
        label = QLabel(_("Name"))
        label.setBuddy(name)
        fields = row(label, name)
        fields.layout().setStretch(1, 2)
        layout.addWidget(fields)
        artwork = QWidget()
        flow = FlowLayout(artwork, spacing=14)
        for mode, title in (("main", "Logo"), ("dark", "Dark Mode Logo"), ("light", "Light Mode Logo")):
            panel = QWidget()
            box = QVBoxLayout(panel)
            box.setContentsMargins(0, 0, 0, 0)
            box.setSpacing(3)
            box.addWidget(QLabel(_(title)))
            field = (PictureField(None, 40, empty="(the game's own)", asset_sources=True)
                     if mode == "main" else CompetitionLogoVariant(mode))
            field_key = key if mode == "main" else (cup, mode)
            field.changed = lambda k=field_key, picture=field: self.set(k, picture.path)
            self.logo_fields[field_key] = field
            if mode == "main":
                field.preview_changed.connect(lambda c=cup, picture=field: self.update_list_icon(c, picture))
            box.addWidget(field)
            flow.addWidget(panel)
        layout.addWidget(artwork)
        return self.logo_fields[key]

    @staticmethod
    def add_format(layout, stages, summary):
        layout.addWidget(ContinentalEditor.section_heading("Competition Format"))
        diagram = QWidget()
        flow = FlowLayout(diagram, spacing=5)
        ContinentalEditor.update_cards(flow, [(_(name), text) for name, text in stages], progression=True)
        layout.addWidget(diagram)
        layout.addWidget(hint(summary))

    def add_quotas(self, layout):
        body = QWidget()
        flow = FlowLayout(body, spacing=5)
        game = getattr(getattr(self.project, "app", None), "game", None)
        directory = world_dir(game, self.project.recipe.get("world")) if callable(getattr(game, "ok", None)) else ""
        defaults = B.conf_logo_defaults()
        custom = self.project.recipe.get("confederation_logos") or {}
        self.quota_labels = {}
        self.quota_scope = hint("")
        layout.addWidget(self.quota_scope)
        for conf in CWC_QUOTAS:
            name = next(group for group in B.CONF_GROUP_NAMES if group.upper() == conf)
            gid = B.CONF_GROUP_NAMES.index(name)
            picture = pixmap(custom.get(name), 22) or pixmap(world_logo(directory, B.CONF_EMBLEM_CID + gid), 22)
            picture = picture or pixmap(defaults.get(name, {}).get("default"), 22)
            card = QFrame()
            card.setObjectName("internationalQuota")
            card.setStyleSheet("QFrame#internationalQuota { background: %s; border: 1px solid %s; }"
                               % (theme.PANEL, theme.BORDER))
            panel = QVBoxLayout(card)
            panel.setContentsMargins(7, 4, 7, 4)
            panel.setSpacing(2)
            caption = QLabel(conf)
            if picture:
                logo = QLabel()
                logo.setPixmap(picture)
                panel.addWidget(row(logo, caption, stretch=False))
            else:
                panel.addWidget(caption)
            count_label = QLabel()
            count_label.setObjectName("section")
            panel.addWidget(count_label)
            self.quota_labels[conf] = count_label
            flow.addWidget(card)
        layout.addWidget(body)

        self.quota_fallback = hint("")
        layout.addWidget(self.quota_fallback)
        self.quota_build = hint("")
        layout.addWidget(self.quota_build)

    def set_checked_plan(self, plan):
        self._checked_plan = plan if plan and not plan.get("error") and "cups" in plan else None
        self.refresh_quotas()

    def refresh_quotas(self):
        built = self.plan if self.plan.get(CWC) else None
        plan = self._checked_plan
        if plan is not None:
            source = checked_source(plan)
            scope = _("Checked configuration: effective / standard places")
        elif built:
            source = built
            scope = _("Last Build: effective / standard places. Current configuration has not been checked.")
        else:
            source = None
            scope = _("Standard quotas. Current competition availability has not been checked.")
        self.quota_scope.setText(scope)
        effective, transfers = allocation_projection(source) if source is not None else (None, ())
        global_places = sum(count for _conf, destination, count in transfers if destination is None)
        for conf, standard in CWC_QUOTAS.items():
            self.quota_labels[conf].setText(str(standard) if effective is None else f"{effective[conf]} / {standard}")
        lines = []
        if transfers:
            for conf, destination, count in transfers:
                route = destination or _("Global ranking")
                lines.append(_("%(source)s to %(destination)s: %(count)d") %
                             dict(source=conf, destination=route, count=count))
        if source is not None:
            lines.append(_("Total: %d places") % (sum(effective.values()) + global_places))
            lines.append(_("Availability projection only. Career rankings determine the final field and any further fallback."))
        self.quota_fallback.setText("\n".join(lines))
        self.quota_fallback.setVisible(bool(lines))
        if plan is not None and built:
            prior, prior_transfers = allocation_projection(built)
            line = ", ".join(f"{conf} {count}" for conf, count in prior.items())
            remainder = sum(count for _conf, destination, count in prior_transfers if destination is None)
            if remainder:
                line += ", " + _("Global ranking") + f" {remainder}"
            self.quota_build.setText(_("Last Build: %s") % line)
        else:
            self.quota_build.clear()
        self.quota_build.setVisible(bool(self.quota_build.text()))

    def update_list_icon(self, cup, field):
        item = self.list.item(0 if cup == IC else 1)
        preview = field.view.pixmap()
        if item is not None and preview and not preview.isNull():
            item.setIcon(QIcon(preview))

    def update_artwork(self):
        game = getattr(getattr(self.project, "app", None), "game", None)
        directory = world_dir(game, self.project.recipe.get("world")) if callable(getattr(game, "ok", None)) else ""
        stock = league_artwork.for_game(game)
        relocated = (self.last_ids.get(B.CWC_KEY_IC) or {}).get("cid")
        built_cwc = bool(self.plan.get(CWC))
        for index, cup, field in ((0, IC, self.ic_logo), (1, CWC, self.cwc_logo)):
            item = self.list.item(index)
            if item is None:
                continue
            cid = (relocated if built_cwc else B.CLUB_WORLD_CUP_CID) if cup == IC else (
                B.CLUB_WORLD_CUP_CID if built_cwc else None)
            preview = (pixmap(field.path, 40) or pixmap(field.kept, 40)
                       or (pixmap(world_logo(directory, cid), 40) if not field.path else None))
            if not preview and not field.path and stock:
                preview = stock.preview(B.CLUB_WORLD_CUP_CID, 40)
                if not preview:
                    stock.request(game, [B.CLUB_WORLD_CUP_CID], self, self.update_artwork)
            field.default_preview = preview if not field.path else None
            field.show_it()
            item.setIcon(QIcon(preview) if preview else QIcon())

    # ---- values ----
    def set(self, key, value):
        if self._loading or self._values.get(key) == value:
            return
        self._values[key] = value
        self.show_state()
        if key in self.logo_fields:
            self.update_artwork()
        self.changed.emit()

    def dirty_keys(self):
        v, i = self._values, self._initial
        logo = {k for k in (IC_LOGO, (IC, "dark"), (IC, "light")) if v.get(k) != i.get(k)}   # written on or off
        if not v["on"] and not i["on"]:
            return logo                               # nothing else of it is written while it is off
        return {k for k in (*DEFAULTS, "cwc_name", (CWC, "dark"), (CWC, "light")) if v.get(k) != i.get(k)} | logo

    def draft(self):
        return {"values": deepcopy(self._values), "initial": deepcopy(self._initial), "view": self.view_state()}

    def restore_draft(self, draft):
        self._values.update(draft.get("values") or {})
        self._initial.update(draft.get("initial") or {})
        self.fill_tree()
        self.sync()
        self.restore_view(draft.get("view") or {})

    def view_state(self):
        it = self.list.currentItem()
        return {"selected": it.data(Qt.UserRole) if it is not None else IC, "sizes": self._manual_sizes}

    def restore_view(self, view):
        want = view.get("selected") or IC
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.UserRole) == want:
                self.list.setCurrentRow(i)
        if view.get("sizes"):
            self._manual_sizes = view["sizes"]
            self.splitter.setSizes(self._manual_sizes)

    def reconcile(self):
        self.plan, self.db = last_build(self.project)
        self.last_ids = self.plan.get("cup_ids") or {}
        self._free_ids = self.free_ids()
        self.fill_tree()
        self.show_state()
        self.update_artwork()

    # ---- the list ----
    def sync(self):
        """the widgets from the values"""
        self._loading = True
        v = self._values
        keep_sel = self.view_state()["selected"] if self.list.count() else IC
        self.list.clear()
        ic = QListWidgetItem(v["old_name"] if v["on"] else _(B.CWC_OLD_NAME))
        ic.setData(Qt.UserRole, IC)
        self.list.addItem(ic)
        if v["on"]:
            it = QListWidgetItem(v["cwc_name"] or _("Club World Cup"))
            it.setData(Qt.UserRole, CWC)
            self.list.addItem(it)
        self.add_button.setVisible(not v["on"])
        self.keep.setChecked(bool(v["keep_old"]))
        self.name.setText(v["old_name"] if v["old_name"] not in B.CWC_OLD_NAMES else _(B.CWC_OLD_NAME))
        self.every.setValue(int(v["every"]))
        self.first.setValue(int(v["first"]))
        self.cwc_name.setText(v["cwc_name"])
        for key, field in self.logo_fields.items():
            field.open_path(v.get(key), self.project)
        self.update_artwork()
        self._loading = False
        self.restore_view({"selected": keep_sel if v["on"] or keep_sel == IC else IC})
        if self.list.currentRow() < 0:
            self.list.setCurrentRow(0)
        self.show_selected()

    def show_selected(self):
        it = self.list.currentItem()
        key = it.data(Qt.UserRole) if it is not None else IC
        self.ic_body.setVisible(key == IC)
        self.cwc_body.setVisible(key == CWC)
        self.title.setText((self._values["cwc_name"] or _("Club World Cup")) if key == CWC else
                           (self._values["old_name"] if self._values["on"] else _(B.CWC_OLD_NAME)))
        self.show_state()

    def add_cwc(self):
        self._values["on"] = True
        self.sync()
        for i in range(self.list.count()):
            if self.list.item(i).data(Qt.UserRole) == CWC:
                self.list.setCurrentRow(i)
        self.changed.emit()

    def remove_cwc(self):
        self._values["on"] = False
        self.sync()
        self.changed.emit()

    # ---- the Intercontinental's competition id ----
    def free_ids(self):
        if not self.db:
            return None
        try:
            cids, _regs = B.free_comp_ids(self.db, low=self.plan.get("low_cids"))
        except (OSError, ValueError, TypeError, B.BuildError, SystemExit):
            return None
        held = {w.get("cid") for k, w in self.last_ids.items() if isinstance(w, dict) and k != B.CWC_KEY_IC}
        return [c for c in cids if c not in held]

    def fill_tree(self):
        self.tree.blockSignals(True)
        self.tree.clear()
        chosen = self._values.get("replace")
        groups = {}
        for key, label in (("league", "Leagues"), ("cup", "Cups"), ("super", "Super cups")):
            it = QTreeWidgetItem([_(label), ""])
            it.setFlags(Qt.ItemIsEnabled)
            f = it.font(0)
            f.setBold(True)
            it.setFont(0, f)
            self.tree.addTopLevelItem(it)
            groups[key] = it
        mine = B.cwc_replaceable(self.project.recipe, self.last_ids)
        if chosen and not any(k == chosen for _g, k, _n, _c in mine):
            ids = self.last_ids.get(B.CWC_KEY_IC) or self.last_ids.get(B.cwc_last_key(chosen)) or {}
            mine.append(("super" if chosen.startswith(("super:", "gsuper:")) else "cup", chosen,
                         chosen.partition(":")[2], ids.get("cid")))
        made, pick = set(), None
        for g, key, name, cid in sorted(mine, key=lambda e: (e[0], e[2].casefold())):
            it = QTreeWidgetItem([name, "" if cid is None else str(cid)])
            it.setData(0, Qt.UserRole, key)
            it.setToolTip(0, _("A cup your world builds: it is no longer built, and the Intercontinental takes its place"))
            groups[g].addChild(it)
            if isinstance(cid, int):
                made.add(cid)
            if key == chosen:
                pick = it
        try:
            rows = B.competition_ids(self.db, self.project.base) if self.db else []
        except (OSError, ValueError, TypeError, B.BuildError, SystemExit):
            rows = []
        superish = re.compile(r"super|supercopa|supercoppa|shield|troph[eé]e des champions|recopa|community", re.I)
        own = {w.get("cid") for w in self.last_ids.values() if isinstance(w, dict)}
        for cid, _regs, name, kind, _new in rows:
            if cid in made or cid in own or cid == 1:
                continue
            g = "league" if kind == "league" else "super" if superish.search(name or "") else "cup"
            it = QTreeWidgetItem([name or "?", str(cid)])
            it.setFlags(Qt.NoItemFlags)
            it.setToolTip(0, _("A league cannot give its place here: take it out on the Leagues page")
                          if g == "league" else _("A competition of the game or a continental one: it stays"))
            groups[g].addChild(it)
        groups["league"].setExpanded(False)
        groups["cup"].setExpanded(True)
        groups["super"].setExpanded(True)
        for c in range(2):
            self.tree.resizeColumnToContents(c)
        if pick is not None:
            pick.setSelected(True)
            self.tree.scrollToItem(pick)
        self.tree.blockSignals(False)

    def tree_picked(self):
        it = next(iter(self.tree.selectedItems()), None)
        self.set("replace", it.data(0, Qt.UserRole) if it is not None else None)

    def needs_pick(self):
        """True when the Intercontinental has no competition id unless a cup is picked"""
        v = self._values
        if not (v["on"] and v["keep_old"]) or v.get("replace"):
            return False
        own = self.last_ids.get(B.CWC_KEY_IC)
        free = self._free_ids
        return not (isinstance(own, dict) and own.get("cid")) and free is not None and not free

    def show_state(self):
        v = self._values
        on, keep = v["on"], v["keep_old"]
        for w in (self.keep,):
            w.setEnabled(on)
        for w in (self.name, self.tree):
            w.setEnabled(on and keep)
        years = tuple(v["first"] + i * v["every"] for i in range(4))
        if years != self._years:
            self._years = years
            ContinentalEditor.update_cards(self.edition_layout,
                                            [(str(year), _("Draw: late November %d") % (year - 1)) for year in years])
        item = self.list.item(1)
        if item:
            item.setText(v["cwc_name"] or _("Club World Cup"))
            if self.list.currentItem() is item:
                self.title.setText(item.text())
        built = self.plan.get(CWC)
        self.last_edition.setText(_("Last Build: first edition %d, every %d years.") % (built["first"], built["every"])
                                  if built and "first" in built and "every" in built else "")
        self.last_edition.setVisible(bool(self.last_edition.text()))
        self.refresh_quotas()
        if not on:
            text = _("Competition ID: %d") % B.CLUB_WORLD_CUP_CID + ". " + _(IC_ALONE)
        elif not keep:
            text = _("Not kept: the Club World Cup of 32 is the only one, and no competition id is needed.")
        else:
            own = self.last_ids.get(B.CWC_KEY_IC)
            free = self._free_ids
            if v.get("replace"):
                text = _("It takes the place of the cup picked below; that cup is no longer built.")
            elif isinstance(own, dict) and own.get("cid"):
                text = _("It keeps its competition id of the last Build (%d).") % own["cid"]
            elif free is None:
                text = _("Competition ID availability is unknown until the game tables are available.")
            elif free:
                text = _("Free competition ids: %d -- it takes one, nothing to pick.") % len(free)
            else:
                text = _("No free competition id: the world has all the 255 the game takes. Pick a cup below for "
                         "it to take the place of.")
        self.ic_state.setText(text)
        self.tree.setVisible(on and keep and (bool(v.get("replace")) or self.needs_pick()))
        it = self.list.item(0)
        if it is not None:
            it.setText(v["old_name"] if on else _(B.CWC_OLD_NAME))
            if self.list.currentItem() is it:
                self.title.setText(it.text())

    # ---- Apply ----
    def apply(self, recipe, *, install=True):
        v = self._values
        if self.needs_pick():
            raise CupConflict(_("No free competition id for the Intercontinental Cup. Pick a cup for it to take "
                                "the place of, or untick \"Keep it\"."))
        key = v.get("replace") if v["on"] and v["keep_old"] else None
        before = json.dumps(recipe.get(CWC), sort_keys=True)
        if key and key != (recipe.get(CWC) or {}).get("replace"):
            name = next((n for _g, k, n, _c in B.cwc_replaceable(recipe, self.last_ids) if k == key), key)
            if not ask(self, "Intercontinental Cup", _("%s is no longer built: it is unticked in its league, and the "
                                                       "Intercontinental takes its competition id. Go on?") % name):
                raise CupConflict(_("Not applied: your changes are kept."))
        changed = False
        if key:
            changed = B.cwc_untick(recipe, key) or changed
        if v["on"]:
            recipe[CWC] = {"on": True, "every": int(v["every"]), "first": int(v["first"]),
                           "keep_old": bool(v["keep_old"]), "old_name": v["old_name"] or B.CWC_OLD_NAME,
                           "replace": key, "logo": v.get("logo") or None}
            if not recipe[CWC]["logo"]:
                recipe[CWC].pop("logo")
        else:
            recipe.pop(CWC, None)
        after = json.dumps(recipe.get(CWC), sort_keys=True)
        changed = changed or after != before
        changed = put_ic_logo(recipe, v.get(IC_LOGO)) or changed
        if v["on"] and "cwc_name" in self.dirty_keys():
            put(recipe, CWC_NAME, v["cwc_name"] or None)
            changed = True
        for field in self.dirty_keys() & VARIANTS.keys():
            if v["on"] or field[0] == IC:
                put(recipe, VARIANTS[field], v[field] or None)
                changed = True
        if install and v["on"] and not self._initial["on"]:
            # the 32-club draw is fl26swiss.dll's and the rankings fl26contrank's / fl26cwc's: Mod
            # Studio's modules of this version must be in the game (Build and install puts them too)
            app = getattr(self.project, "app", None)
            build = app.page("Build") if app is not None and hasattr(app, "page") else None
            if build is not None and hasattr(build, "do_install"):
                QTimer.singleShot(0, build.do_install)
        return changed
