"""Domestic cups and continental competitions of the open world."""
import os
from copy import deepcopy
from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QSizePolicy, QMessageBox)
from ..i18n import _
from .. import filecache, i18n, theme, qualification_data as Q
from ..editor_containers import SectionTabs
from ..ui import error, hint
from .builder import BuilderPage, PictureField
from .cup_editors import GameCupsEditor, OurCupsEditor, CupConflict
from .continental import ContinentalEditor
from .international import InternationalEditor


class Section(dict):
    """one tab of the page. Its "editor" may be owed (see Cups.owe): asking for it builds it first,
    so nobody -- a menu entry, Build, a test -- ever sees a tab that is not there yet"""

    def __getitem__(self, key):
        if key == "editor" and dict.get(self, "owed") is not None:
            dict.__getitem__(self, "page").pay(self)
        return dict.__getitem__(self, key)


class Cups(BuilderPage):
    title = "Cups"
    help = "Manage domestic cups and continental competitions. Apply keeps changes in your world; Build and install brings them into the game."

    zip_notice = True       # B487c: Make it editable... does not carry these changes (ui.Page)

    def __init__(self, app):
        super().__init__(app)
        # Reuse the empty bottom inset for the new content gap, retaining the
        # compact list's viewport even at the minimum supported window height.
        self.outer.setContentsMargins(18, 12, 18, 3)
        self.outer.setSpacing(6)
        self.discard_button = self.action("Discard changes", lambda: self.discard_section(self.current_section()))
        self.apply_button = self.action("Apply", lambda: self.apply_section(self.current_section()), "primary")
        self.discard_button.setEnabled(False)
        self.apply_button.setEnabled(False)
        self.more_button = self.more([("Competition names", lambda: app.page("NewLeagues").competition_names()),
                   ("Competition IDs", lambda: app.page("NewLeagues").competition_ids()),
                   ("Trophies", lambda: app.open_page("Trophies"))])
        # Keep the shared theme's original action dimensions and the 8px
        # title/help separation, independent of the page's vertical spacing.
        self.outer.takeAt(0)
        self.actions.setParent(None)
        self.header = QWidget(self)
        self.header.setObjectName("cupsHeader")
        self.header.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.header.setLayout(self.actions)
        self.actions.setContentsMargins(0, 0, 0, 0)
        self.actions.setSpacing(8)
        self.title_label = self.actions.itemAt(0).widget()
        self.help_button = self.actions.itemAt(1).widget()
        for widget in (self.title_label, self.help_button):
            self.actions.setAlignment(widget, Qt.AlignVCenter)
            widget.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
        self.outer.insertWidget(0, self.header)
        self.tabs = SectionTabs()
        self.outer.addWidget(self.tabs, 1)
        self.sections = []
        # International (feature/cwc32): FIFA's club cups -- the Intercontinental, the Club World Cup of 32
        for title, factory in (("Game Countries", GameCupsEditor), ("Our Countries", OurCupsEditor),
                               ("Continental", ContinentalEditor), ("International", InternationalEditor)):
            body = QWidget()
            layout = QVBoxLayout(body)
            # Real space outside the tab bar, not padding inside its labels.
            layout.setContentsMargins(0, 9 if factory is ContinentalEditor else 10, 0, 0)
            message = hint("")
            message.hide()
            layout.addWidget(message)
            section = Section(body=body, layout=layout, message=message, apply=self.apply_button,
                              discard=self.discard_button, factory=factory, editor=None, inputs=None, pictures={},
                              page=self, owed=None)
            if factory is ContinentalEditor:
                self.continental_section = section
            elif factory is InternationalEditor:
                self.international_section = section
            else:
                self.sections.append(section)
            self.tabs.addTab(body, _(title))
        # in the order of the tabs: current_section() is all_sections[tab index]
        self.all_sections = self.sections + [self.continental_section, self.international_section]
        self.tabs.currentChanged.connect(self.section_changed)
        self._recipe = None
        self._key = None
        # Only detached widget values and cup fields: no retained project/league/player copies.
        self._drafts = {}
        self._refresh_timer = QTimer(self, singleShot=True, interval=0, timeout=self.refresh)
        self._owed_timer = QTimer(self, singleShot=True, interval=100, timeout=self.pay_next)
        self.project.changed.connect(self.queue_refresh)

    def current_section(self):
        return self.all_sections[self.tabs.currentIndex()]

    def show_international(self):
        """the International tab (the old Leagues > More > Club World Cup comes here)"""
        self.tabs.setCurrentIndex(self.all_sections.index(self.international_section))

    def heightForWidth(self, width):
        # Status/banner text wraps, so the outer scroll area queries height-for-width.
        # QVBoxLayout's preferred height includes the detail scroll area's whole
        # sizeHint; only its minimum viewport belongs in the page minimum.
        return self.outer.minimumHeightForWidth(width)

    def section_changed(self, _index):
        self.tabs.updateGeometry()
        self.update_buttons(self.current_section())

    def sync_international_plan(self):
        continental = dict.get(self.continental_section, "editor")
        international = dict.get(self.international_section, "editor")
        if international is not None:
            international.set_checked_plan(continental._plan if continental is not None else None)

    @staticmethod
    def message(section, text):
        section["message"].setText(text)
        section["message"].setVisible(bool(text))

    def queue_refresh(self):
        # A plan may depend on fields outside the identity/access controls (e.g.
        # club sources). Invalidate even while hidden; never accept a stale worker
        # result just because the same editor now survives page navigation.
        editor = dict.get(self.continental_section, "editor")       # (an owed one has no plan yet)
        if editor is not None:
            editor.invalidate_player_validation()
            editor.invalidate_plan()
        # Player and club edits can emit changed very often. Do not rebuild hidden cup
        # tables for those; switching projects still captures and isolates pending drafts.
        # (11.11.: another world opened -- Activate, Open a world -- built all three tables here
        # behind the page on screen, 7-8 s of a window standing still with 317 leagues. shown()
        # does it when the page is opened; capture() keeps the old world's drafts under its key
        # then as it did now, and has_drafts() captures by itself)
        if self.isVisible():
            self._refresh_timer.start()

    def _tables(self):
        # A reload can keep the same base path (also used for custom table overlays).
        for section in getattr(self, "all_sections", ()):
            section["inputs"] = None
        super()._tables()

    def table_inputs(self):
        base = self.project.base
        return (base, tuple(filecache.stamp(os.path.join(base, name)) for name in
                            ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"))
                if base else ())

    def section_inputs(self, section, tables):
        factory = section["factory"]
        return (i18n.CODE, tables if factory is not OurCupsEditor else self.project.base,
                factory.refresh_inputs(self.project))

    def refresh_pictures(self, section, stamps):
        # A file can be replaced in-place outside this page. Refresh just its
        # preview, not hundreds of table widgets. Stat each distinct path once.
        editor = section["editor"]
        if editor is None:
            return
        for picture in editor.findChildren(PictureField):
            path = picture.path
            if path and path not in stamps:
                stamps[path] = filecache.stamp(path)
            value = (path, stamps.get(path))
            previous = section["pictures"].get(picture)
            if previous is not None and previous != value:
                picture.show_it()
            section["pictures"][picture] = value

    def project_key(self):
        path = self.project.path
        return (os.path.normcase(os.path.abspath(path)) if path else None,
                self.project.recipe.get("world", ""))

    def capture(self):
        if self._key is None:
            return
        drafts = {}
        for i, s in enumerate(self.all_sections):
            if s["owed"] is not None:                 # not built yet: the draft it waits with
                if s["owed"][1]:
                    drafts[i] = s["owed"][1]
            elif s["editor"] is not None and s["editor"].dirty_keys():
                drafts[i] = s["editor"].draft()
        if drafts:
            self._drafts[self._key] = drafts
        else:
            self._drafts.pop(self._key, None)

    def has_drafts(self):
        self.capture()
        return bool(self._drafts)

    def owe(self, section, draft=None):
        """replace_editor(section, draft) a moment later: the old editor goes now, the new one is
        built when the window has painted the tab on screen, or the moment anybody asks for it
        (11.11.: the three tables of a world of 317 leagues were 2.2 s of a window standing still
        when the page was opened; one at a time each is a fraction of that)"""
        old = dict.get(section, "editor") if section["owed"] is None else None
        view = old.view_state() if old is not None else (section["owed"] or ({}, None))[0]
        if old is not None:
            section["layout"].removeWidget(old)
            old.hide()
            old.deleteLater()
        dict.__setitem__(section, "editor", None)
        section["pictures"] = {}
        section["inputs"] = None
        section["owed"] = (view, draft)
        self.update_draft_tab(section, bool(draft))
        self._owed_timer.start()

    def pay(self, section):
        owed, section["owed"] = section["owed"], None
        if owed is not None:
            self.replace_editor(section, owed[1], view=owed[0])
            self.refresh_pictures(section, {})

    def pay_next(self):
        for section in self.all_sections:
            if section["owed"] is not None:
                self.pay(section)
                self._owed_timer.start()          # the next one after another turn of the window
                return

    def replace_editor(self, section, draft=None, view=None):
        section["owed"] = None
        old = section["editor"]
        view = old.view_state() if old is not None else (view or {})
        if old is not None:
            section["layout"].removeWidget(old)
            old.hide()
            old.deleteLater()
        section["editor"] = None
        section["pictures"] = {}
        if section["factory"] is GameCupsEditor and self.project.base is None and draft is None:
            self.message(section, _("The game's tables are not unpacked yet."))
        else:
            with theme.quiet(section["body"]):
                editor = section["factory"](section["body"], self.project, draft=draft)
                if isinstance(editor, (GameCupsEditor, OurCupsEditor)):
                    editor.suppress_cell_highlight()
            section["editor"] = editor
            if draft:
                editor.restore_draft(draft)
            else:
                editor.restore_view(view)
            editor.changed.connect(lambda s=section: self.update_section(s))
            if isinstance(editor, ContinentalEditor):
                editor.plan_changed.connect(self.sync_international_plan)
            if isinstance(editor, (ContinentalEditor, InternationalEditor)):
                self.sync_international_plan()
            section["layout"].addWidget(editor, 1)
            self.update_section(section)
        self.update_buttons(section)
        # Snapshot only this section's small input projection; unrelated player/
        # team data is never copied. Widget drafts have their own conflict baseline.
        section["inputs"] = deepcopy(self.section_inputs(section, self.table_inputs()))

    def update_buttons(self, section):
        if section is not self.current_section():
            return
        editor = section["editor"]
        dirty = editor is not None and bool(editor.dirty_keys())
        section["apply"].setEnabled(dirty and (not editor.requires_tables or self.project.base is not None))
        section["discard"].setEnabled(dirty)
        status = _("Unapplied changes (kept until closing).") if dirty else ""
        section["apply"].setToolTip(status)
        section["discard"].setToolTip(status)

    def update_draft_tab(self, section, dirty):
        if section is self.continental_section or section is self.international_section:
            index = self.all_sections.index(section)
            title = _("Continental") if section is self.continental_section else _("International")
            self.tabs.setTabText(index, title + (" *" if dirty else ""))

    def update_section(self, section):
        editor = section["editor"]
        dirty = editor is not None and bool(editor.dirty_keys())
        self.update_draft_tab(section, dirty)
        if dirty and (section is self.continental_section or section is self.international_section):
            status = _("Unapplied changes (kept until closing).")
        else:
            empty = editor is not None and not (editor.row_count() if hasattr(editor, "row_count") else editor.rows)
            status = _("No leagues available.") if not dirty and empty else ""
        self.message(section, status)
        self.update_buttons(section)

    def confirm_build_drafts(self, parent):
        # Ask the editors for drafts first: only a pending draft needs the page rebuilt. A
        # refresh on every Build click rebuilt every cup editor and loaded the game's tables
        # on the click (PR #177 review: 2-5 s stall, no Build without the game's tables).
        self.capture()
        if not self._drafts.get(self.project_key()) and not self._drafts.get(self._key):
            return True
        if self._recipe is not self.project.recipe:
            self.refresh()
            self.capture()
        drafts = self._drafts.get(self.project_key(), {})
        pending = [(section, title) for section, title in ((self.continental_section, "Continental"),
                   (self.international_section, "International")) if self.all_sections.index(section) in drafts]
        if not pending:
            return True
        dialog = QMessageBox(parent)
        dialog.setWindowTitle(_("Unapplied changes (kept until closing)."))
        dialog.setText(_("Unapplied changes in %s.") % ", ".join(_(title) for _section, title in pending))
        cancel = dialog.addButton(QMessageBox.Cancel)
        saved = dialog.addButton(_("Build without applying"), QMessageBox.DestructiveRole)
        apply = dialog.addButton(_("Apply and build"), QMessageBox.AcceptRole)
        dialog.setDefaultButton(cancel)
        dialog.exec()
        if dialog.clickedButton() is saved:
            return True
        if dialog.clickedButton() is not apply:
            return False
        if self._recipe is not self.project.recipe:
            self.refresh()
        return self.apply_build_drafts(pending, parent)

    def apply_build_drafts(self, pending, parent):
        recipe = self.project.recipe
        # Cup editors do not write player data. Avoid copying the largest part of big worlds.
        proposed = deepcopy({key: value for key, value in recipe.items() if key != "players"})
        if "players" in recipe:
            proposed["players"] = recipe["players"]
        changed = False
        qualification_changes = {}
        replaced_domestic_cup = None
        for section, title in pending:
            editor = section["editor"]
            if editor is None:
                return False
            try:
                applied = editor.apply(proposed, install=False) if isinstance(editor, InternationalEditor) else editor.apply(proposed)
            except CupConflict as exc:
                self.message(section, str(exc))
                error(parent, title, str(exc))
                return False
            changed |= applied
            if isinstance(editor, ContinentalEditor) and applied:
                qualification_changes = {key: value for key, value in editor.changes().items()
                                         if key[0] == "qualification"}
            if isinstance(editor, InternationalEditor) and applied:
                replacement = (proposed.get("club_world_cup") or {}).get("replace") or ""
                if replacement.startswith("cup:"):
                    replaced_domestic_cup = replacement[4:]
        if replaced_domestic_cup and any(league.get("cup") and league["name"].strip() == replaced_domestic_cup
                                         for league in recipe.get("leagues") or ()):
            try:
                self.validate_replacement_access(recipe, proposed, qualification_changes, replaced_domestic_cup)
            except CupConflict as exc:
                self.message(self.international_section, str(exc))
                error(parent, _("International"), str(exc))
                return False
        if changed:
            recipe.clear()
            recipe.update(proposed)
        for section, _title in pending:
            self.replace_editor(section)
        self.capture()
        if changed:
            self.project.touch(separate_undo=True)
        return True

    def validate_replacement_access(self, original, proposed, changes, replaced_league):
        try:
            sources = Q.sources(proposed, self.project.base, self.project.confeds)
            before = Q.sources(original, self.project.base, self.project.confeds)
        except (OSError, ValueError, Q.B.BuildError) as exc:
            raise CupConflict(_("Qualification sources could not be validated; the draft is kept. %s") % str(exc))
        access = {key: value for key, value in changes.items()
                  if key[1] in ("game", "league", "association", "concacaf", "pre")}
        errors = Q.validate_changes(original, proposed, access, sources) if access else []
        surviving_cups = {source.draft_key for source in sources if source.cup}
        # Also protect existing cup winners, even if the Continental draft edited a different field.
        for source in before:
            if (source.kind == "league" and str(source.key).strip() == replaced_league and source.cup
                    and source.draft_key not in surviving_cups):
                if any((place := Q.place_key(row)) and place[0] == 0 for row in Q.effective(source, proposed)):
                    ref = "cup:" + str(source.key) if source.confederation == 6 else source.name
                    problem = _("Unavailable qualification source: %s") % ref
                    if problem not in errors:
                        errors.append(problem)
        if errors:
            raise CupConflict("\n".join(errors))

    def refresh(self):
        if not hasattr(self, "sections"):
            return
        self._refresh_timer.stop()
        key = self.project_key()
        if self._recipe is not self.project.recipe:
            self.capture()
            self._recipe, self._key = self.project.recipe, key
            drafts = self._drafts.get(key, {})
            now = self.current_section()
            for i, section in enumerate(self.all_sections):
                if section is now:
                    self.replace_editor(section, drafts.get(i))
                else:
                    self.owe(section, drafts.get(i))
        else:
            # Save As / world rename changes the key, not the owner of the draft.
            if key != self._key:
                self.capture()
                saved = self._drafts.pop(self._key, {})
                self._key = key
                if saved:
                    self._drafts[key] = saved
            tables = self.table_inputs()
            for section in self.all_sections:
                if section["owed"] is not None:           # built from the project as it is, when paid
                    continue
                inputs = self.section_inputs(section, tables)
                if inputs == section["inputs"]:
                    continue
                editor = section["editor"]
                if editor is None or not editor.dirty_keys():
                    self.replace_editor(section)
                else:
                    if hasattr(editor, "reconcile"):
                        editor.reconcile()
                    self.message(section, _("Your draft is kept. Apply checks changes made elsewhere; Discard reloads the current project."))
                    self.update_buttons(section)
                    section["inputs"] = deepcopy(inputs)
        stamps = {}
        for section in self.all_sections:
            if section["owed"] is None:
                self.refresh_pictures(section, stamps)
        other = [k[1] for k in self._drafts if k != self._key]
        self.say(_("Other worlds have unapplied cup drafts, kept until closing. Reopen their project to resume: %s") % ", ".join(other) if other else "")

    def apply_section(self, section):
        if self._recipe is not self.project.recipe:
            self.refresh()
            return
        editor = section["editor"]
        if editor is None:
            return
        try:
            changed = editor.apply(self.project.recipe)
        except CupConflict as exc:
            self.message(section, str(exc))
            return
        # Reset this editor before touch emits changed; the other section's draft stays intact.
        self.replace_editor(section)
        self.capture()
        if changed:
            self.project.touch()

    def discard_section(self, section):
        if self._recipe is not self.project.recipe:
            self.refresh()
            return
        self.replace_editor(section)
        self.capture()

    def shown(self):
        self.refresh()
