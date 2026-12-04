"""Dedicated UEFA presentation and shared change legend; controlled metadata only.

Reuses the actual uefakey algorithm and existing CUPS persistence. No Build or
country-specific native mapping investigation is performed.
"""
import copy
import os
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
from unittest.mock import patch
import test_qualification as T
from test_uefa_capacity import normalized_plan, world
import test_conmebol_auto_allocation as Auto
from test_qualification_ux import text_items
from test_cups_layout import rect, settle
from modstudio.pages import continental as Continental, qualification_presentation as P
from modstudio import gamecrest, i18n, theme
import cpkread
import mkflags
from PIL import Image
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QIcon, QPixmap
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QPushButton, QAbstractItemView

Q, UI, qa = T.Q, T.UI, T.qa
LABEL = "Enable Libertadores new format, Sudamericana and Recopa Sudamericana"
N = 0


def ok(label, condition):
    global N
    assert condition, label
    N += 1
    print("ok %d - %s" % (N, label))


def preflight_fixture(recipe, on, off, base, folder, preferred, recipe_path, lang):
    return Q.preflight_uefa(recipe, on, off, base, UI.game_is_27(None))


def dedicated():
    app, page, e, q = T.page_for()
    original = copy.deepcopy(app.project.recipe)
    dialog = UI.UefaRankingDialog(q, e.preview(), q.sources)
    ok("UEFA Ranking is a dedicated interface, not a generic PresetDialog", not isinstance(dialog, UI.PresetDialog) and dialog.conf == 2)
    ok("UEFA title and confirmation identify the ranking action", dialog.windowTitle() == "UEFA Ranking" and dialog.buttons.button(QDialogButtonBox.Ok).text() == "Apply UEFA ranking to draft")
    primary = "\n".join((dialog.instructions.text(), dialog.preview.summary.text(), dialog.preview.search.placeholderText()))
    ok("UEFA primary instructions and summary contain no generic preset terminology", "preset" not in primary.casefold() and "Ready for draft" not in primary and "included sources" not in primary)
    ok("ranking instructions explain allocations, seeding and the unsaved CUPS draft", all(s in primary for s in ("qualification", "seeding", "unsaved CUPS draft")))
    ok("drag-and-drop and multi-selection are preserved", dialog.list.dragDropMode() == QAbstractItemView.InternalMove and dialog.list.selectionMode() == QAbstractItemView.ExtendedSelection)
    order = [s.draft_key for s in dialog.ranking()[0]]
    dialog.list.setCurrentItem(dialog.list.topLevelItem(1))
    dialog.list.topLevelItem(1).setSelected(True)
    dialog.move(-1)
    dialog.start_preflight()
    ok("Up/Down still changes ranking order and refreshes the comparison", [s.draft_key for s in dialog.ranking()[0]] != order and repr(dialog.proposed["uefa_seed"]) in dialog.preview.technical.toPlainText())
    reset = next(b for b in dialog.findChildren(QPushButton) if b.text() == "UEFA's order")
    reset.click()
    dialog.start_preflight()
    ok("UEFA's order resets using the existing default ordering", [s.draft_key for s in dialog.ranking()[0]] == order)
    on, off = dialog.ranking()
    checked = Q.preflight_uefa(original, on, off, "fake-tables", False)
    expected = Q.preview(original, checked["changes"])
    ok("preflight is read-only and checks every retained ranked route",
       checked["complete"] and not checked["overflow"] and app.project.recipe == original)
    ok("CURRENT/PROPOSED comparison and seeding details remain available",
       dialog.preview.tree.headerItem().text(2) == "Current" and dialog.preview.tree.headerItem().text(3) == "Proposed"
       and "UEFA seeding" in dialog.preview.technical.toPlainText())
    ok("review groups start collapsed and describe only positions that changed",
       all(not group.isExpanded() and group.childCount() == int(group.text(1))
           and all(group.child(i).text(2) != group.child(i).text(3) for i in range(group.childCount()))
           for group in (dialog.preview.tree.topLevelItem(i) for i in range(dialog.preview.tree.topLevelItemCount()))))
    generic = UI.PresetDialog(q, e.preview(), q.sources, 3)
    ok("generic comparison previews retain their unchanged-source toggle and original legend",
       generic.preview.show_unchanged.text() == "Show unchanged sources"
       and generic.preview.legend.text() == "Highlighted in orange: changed qualification places"
       and generic.windowTitle() == "Generate qualification preset")
    generic.deleteLater()
    dialog.resize(640, 420)
    dialog.show()
    settle()
    ok("ranking opens on the compact table with a separate review tab",
       dialog.tabs.currentIndex() == 0 and not dialog.preview.isVisible() and dialog.list.isVisible()
       and dialog.list.header().count() == 7 and dialog.legend.isVisible())
    dialog.tabs.setCurrentWidget(dialog.preview)
    settle()
    ok("review search, collapsed technical details and confirmation fit the smaller window",
       dialog.preview.search.isVisible() and dialog.preview.details.inner.isHidden()
       and rect(dialog.preview.details.head, dialog).right() < dialog.width()
       and rect(dialog.buttons, dialog).bottom() < dialog.height())
    ok("the tab counter counts changed associations explicitly",
       dialog.tabs.tabText(1) == "Review changes (%d associations)" % dialog.preview.tree.topLevelItemCount())
    if os.environ.get("UEFA_UI_CAPTURE"):
        dialog.grab().save(os.environ["UEFA_UI_CAPTURE"] + "-ranking.png")
    dialog.reject()
    with patch.object(UI.UefaRankingDialog, "exec", return_value=QDialog.Rejected) as opened, \
            patch.object(UI, "PresetDialog", side_effect=AssertionError("generic UEFA dialog")):
        q.rank_button.click()
    ok("UEFA toolbar calls the dedicated ranking interface and Cancel leaves everything unchanged", opened.called and app.project.recipe == original and not e.dirty_keys())
    def accept_ranking(d):
        d.start_preflight()
        d.confirm()
        assert d.result() != QDialog.Accepted and d._verified["complete"]
        assert d.tabs.currentWidget() is d.preview
        assert "Planner entry routes" in d.preflight_text.toPlainText()
        d.confirm()
        return d.result()
    with patch.object(UI.UefaRankingDialog, "exec", accept_ranking), \
            patch.object(UI, "PresetDialog", side_effect=AssertionError("generic UEFA dialog")):
        q.rank_button.click()
    ok("confirmation changes only the shared unsaved CUPS draft", app.project.recipe == original and bool(e.dirty_keys()))
    T.discard(page)
    ok("Discard restores the prior UEFA configuration", app.project.recipe == original and not T.editor(page).dirty_keys())
    e, q = T.editor(page), T.editor(page).qualification
    with patch.object(UI.UefaRankingDialog, "exec", accept_ranking):
        q.rank_button.click()
    T.apply(page)
    saved = copy.deepcopy(app.project.recipe)
    ok("Apply persists the capacity-checked UEFA proposal", all(saved[k] == expected[k] for k in ("uefa_rank", "uefa_off", "uefa_seed", "game_europe")))
    ok("one Undo restores the original configuration", app.project.undo() and app.project.recipe == original)
    settle()
    ok("Redo restores the complete UEFA ranking result", app.project.redo() and app.project.recipe == saved)
    settle()
    page.close()


def ranking_operations():
    app, page, e, q = T.page_for()
    dialog = UI.UefaRankingDialog(q, e.preview(), q.sources)
    dialog.show()
    settle()
    table = dialog.list
    original = dialog.ranking()
    proposal = copy.deepcopy(dialog.proposal)
    dialog.search.setText("english league")
    rows = [item for item in table.rows() if not item.isHidden()]
    ok("league search hides rows without changing order, exclusions, or the proposal",
       len(rows) == 1 and rows[0].text(2) == "England" and dialog.ranking() == original
       and dialog.proposal == proposal and table.dragDropMode() == QAbstractItemView.NoDragDrop)
    dialog.search.setText("England")
    ok("country search finds all associations with that country name",
       rows[0] in [item for item in table.rows() if not item.isHidden()]
       and all(item.text(2) == "England" for item in table.rows() if not item.isHidden()))
    rows[0].setCheckState(0, Qt.Unchecked)
    dialog.search.clear()
    ok("a checkbox edit while filtered persists after clearing search",
       rows[0].data(0, Qt.UserRole) in dialog.ranking()[1] and rows[0].text(0) == chr(0x2014))
    dialog.reset_uefa()
    ok("default reset restores original inclusion and priority", dialog.ranking() == original)
    items = table.rows()
    table.setCurrentItem(items[0])
    items[1].setSelected(True)
    accepted = []
    point = table.visualItemRect(items[2]).bottomLeft()
    point.setX(20)
    table.dropEvent(SimpleNamespace(source=lambda: table, position=lambda: QPointF(point),
                                    setDropAction=lambda action: accepted.append(action),
                                    accept=lambda: accepted.append(True), ignore=lambda: accepted.append(False)))
    dialog.start_preflight()
    ok("dragging a selected block preserves its internal order and recalculates the ranking",
       accepted == [Qt.CopyAction, True] and table.rows()[:3] == [items[2], items[0], items[1]]
       and repr(dialog.proposed["uefa_seed"]) in dialog.preview.technical.toPlainText())
    dialog.move(-1)
    ok("Up moves the selected block back together", table.rows() == items)
    dialog.start_preflight()
    with patch.object(QDialog, "exec", return_value=QDialog.Rejected) as details:
        dialog.details.click()
    ok("selection opens an accessible allocation breakdown", details.called)
    ok("operations in the modal leave the project and draft untouched", not e.dirty_keys())
    dialog.reject()
    page.close()


def preflight_guard():
    app, page, editor, q = T.page_for()
    recipe, sources, _excluded = world(53)
    pending = []

    def queue(task, done, failed):
        pending.append((task, done, failed))

    with patch.object(UI, "game_is_27", return_value=True), patch.object(UI, "run_job", side_effect=queue), \
            patch.object(UI.UefaRankingDialog, "load_flags"):
        dialog = UI.UefaRankingDialog(q, recipe, sources)
        dialog._validation_timer.setInterval(0)
        dialog.show()
        settle()
        first_job = pending.pop()
        dialog.list.topLevelItem(0).setCheckState(0, Qt.Unchecked)
        # Reset while a result is in flight. Search neither cancels nor schedules a check.
        dialog.reset_uefa()
        dialog.search.setText(dialog.list.topLevelItem(0).text(2))
        settle()
        dialog.confirm()
        button = dialog.buttons.button(QDialogButtonBox.Ok)
        ok("reset clears unvalidated totals and blocks Apply while the previous request finishes",
           not pending and dialog.total.text() == "Planner validation pending"
           and dialog.list.topLevelItem(0).text(4) == chr(0x2014)
           and not button.isEnabled() and dialog.result() != QDialog.Accepted and not editor.dirty_keys())
        task, done, _failed = first_job
        done(task(None))
        settle()
        ok("a stale result is discarded and reset automatically validates the latest order",
           dialog._verified is None and not button.isEnabled() and len(pending) == 1)

        task, done, failed = pending.pop()
        failed("RuntimeError: no free region left for Cura" + chr(0xe7) + "ao")
        dialog.confirm()
        ok("planner failure leaves totals and Apply unavailable and shows the underlying error",
           dialog._verified is None and not button.isEnabled() and not dialog.retry.isHidden()
           and "validation failed" in dialog.total.text()
           and "no free region left" in dialog.preflight_text.toPlainText() and not editor.dirty_keys())

        dialog.retry.click()
        settle()
        task, done, _failed = pending.pop()
        result = task(None)
        done(result)
        ranked, excluded = dialog.ranking()
        raw, _generated, _notes = Q.prepare_uefa_ranking(recipe, ranked, excluded, True)
        raw_totals = P.configured_uefa_totals(ranked + excluded, raw)
        fitted_totals = P.configured_uefa_totals(ranked + excluded, Q.preview(recipe, result["changes"]))
        ok("successful reset validation replaces the access-key totals with the fitted totals",
           result["complete"] and result["reduced"]
           and [total.places for total in raw_totals] == ["26 + 55Q", "19 + 16Q", "20 + 91Q"]
           and [total.places for total in fitted_totals] == ["26 + 55Q", "19 + 16Q", "20 + 70Q"]
           and dialog.total.text() == "Configured totals for listed associations: " + ("  " + chr(0xb7) + "  ").join(
               label + " " + total.places for label, total in zip(("CL", "EL", "ECL"), fitted_totals))
           and button.isEnabled() and dialog.tabs.currentWidget() is not dialog.preview)
        dialog.search.clear()
        settle()
        ok("search does not rerun a successful preflight", not pending and dialog._verified is result)

        dialog.reset_uefa()
        settle()
        _task, done, _failed = pending.pop()
        done(dict(result, complete=False, overflow=[("Fixed league", 2, 12)]))
        dialog.confirm()
        ok("known fixed overflow blocks confirmation and identifies the affected entry",
           dialog.result() != QDialog.Accepted and not button.isEnabled()
           and "Fixed league" in dialog.preflight_text.toPlainText() and not editor.dirty_keys())

        dialog.reset_uefa()
        settle()
        _task, done, _failed = pending.pop()
        dialog.reject()
        done(result)
        ok("a result finishing after Cancel cannot apply a proposal",
           not editor.dirty_keys() and dialog.result() == QDialog.Rejected and not pending)
    page.close()


def cups_uefa_allocations():
    rid = str(Q.W._GER)
    native = Q.Source("game", rid, "Bundesliga", "Germany", 2, 18, True, ((1, 0), (0, 1)))
    recipe = T.data()
    recipe["game_europe"] = {rid: [[1, 0], [0, 1], [2, 10]]}
    metadata = (T.NATIVES + (native,), T.ASSOCIATIONS, T.CONF)
    with patch.object(Q, "metadata", return_value=metadata), patch.object(UI, "game_is_27", return_value=True):
        app, page, editor, q = T.page_for(recipe)
        T.choose(q, "game", rid)
        ok("an FL27 original league displays existing saved places and cup-winner rows",
           q.own.isChecked() and sorted(q.table.places()) == sorted(recipe["game_europe"][rid])
           and app.project.recipe["game_europe"][rid] == recipe["game_europe"][rid] and not editor.dirty_keys())

        ranked, excluded = Q.ranked_sources(q.sources, editor.preview(), 2)
        result = Q.preflight_uefa(editor.preview(), ranked, excluded, "fake-tables", True)
        expected = Q.preview(recipe, result["changes"])
        editor.set_qualification_batch(result["changes"])
        q.activate(2)
        for kind, key, rows in (
            ("game", rid, expected["game_europe"][rid]),
            ("league", "Europe Two", next(L["europe"] for L in expected["leagues"] if L["name"] == "Europe Two"))
        ):
            T.choose(q, kind, key)
            ok("fitted %s allocations appear in the draft editor" % kind,
               bool(rows) and sorted(q.table.places()) == sorted(rows))
        ok("inspecting the proposal keeps the existing project allocations intact", app.project.recipe == recipe)
        T.apply(page)
        q = T.editor(page).qualification
        T.choose(q, "game", rid)
        ok("applied Bundesliga allocations are present in storage and in the table",
           app.project.recipe["game_europe"][rid] == expected["game_europe"][rid]
           and sorted(q.table.places()) == sorted(expected["game_europe"][rid]))
        editor = T.editor(page)
        with patch.object(Continental, "run_job", side_effect=T.inline), \
                patch.object(UI.apart, "uefa_plan_summary", return_value={"uefa_routes": {
                    0: (28, 16, 0), 1: (12, 40, 0), 2: (0, 74, 0)}}) as planner:
            editor.request_plan()
        ok("the UEFA overview uses the isolated read-only planner on the current recipe",
           planner.call_args.args == (editor.preview(), app.project.base, *UI.apart.planning_context(app.project))
           and "12 league-phase entries" in q.summary.route_text.text())
        page.close()

    recipe, ranked, excluded = world(53)
    result = Q.preflight_uefa(recipe, ranked, excluded, "fake-tables", True)
    fitted = Q.preview(recipe, result["changes"])
    checked = T.C.plan_summary(fitted, "fake-tables", fl27=True)
    routes = checked["uefa_routes"]
    pending = {r.target: r for r in P.allocation_rows(ranked + excluded, fitted, 2, True)}
    viewed = {r.target: r for r in P.allocation_rows(ranked + excluded, fitted, 2, True, routes)}
    ok("FL27 displays the fitted configured domestic totals without claiming direct slots are filled",
       [pending[c].places for c in (0, 1, 2)] == ["26 + 55Q", "19 + 16Q", "20 + 70Q"]
       and all("depend on" in pending[c].status for c in pending))
    ok("checked overview separates estimated FL27 routes from configured places",
       routes[1][0] == 12 and routes[2][0] == 0 and routes[2][1] > 0
       and "12 league-phase entries" in viewed[1].status and "0 league-phase entries" in viewed[2].status
       and all(viewed[c].places == pending[c].places for c in viewed))
    inactive = P.allocation_rows(ranked + excluded, dict(fitted, uecl=False), 2, True)
    ok("disabled Conference League stays hidden in the FL27 overview", [r.target for r in inactive] == [0, 1])


def entry_stages():
    app, page, e, q = T.page_for()
    recipe, sources, _excluded = world(55)
    with patch.object(UI, "game_is_27", return_value=True):
        dialog = UI.UefaRankingDialog(q, recipe, sources)
        dialog.start_preflight()
    dialog.setStyleSheet(theme.qss())
    dialog.resize(640, 420)
    dialog.show()
    settle()
    ok("all 55 associations fit a scrollable small-window ranking",
       dialog.list.topLevelItemCount() == 55 and dialog.list.verticalScrollBar().maximum() > 0
       and rect(dialog.buttons, dialog).bottom() < dialog.height())
    ok("FL27 ranks past 31 receive configured qualifying allocations", dialog.list.topLevelItem(40).text(4) == "1Q")
    ok("confirmed format reduces overflow and shows concrete changes in Review",
       dialog._verified["complete"] and dialog._verified["reduced"]
       and "Reduced for capacity" in dialog.preflight_text.toPlainText()
       and "Transfers between competitions" in dialog.preflight_text.toPlainText())
    ok("short notation separates configured league-phase and qualifying entries",
       P.compact_uefa({0: 3, 10: 1}, 0) == "3 + 1Q")
    source = sources[0]
    details = "\n".join(P.uefa_breakdown(source, dialog.proposed, True))
    ok("FL27 breakdown shows configured rows and conditional game stages",
       "Configured for the league phase" in details and "Configured for qualifying" in details
       and "CL 28, EL 12, ECL 4" in details and "CL 28, EL 12, ECL 0" in details
       and "all 1 of this association's" in details and "Europa League qualifying" in details)
    ok("FL26 omits FL27 stage redirects", "FL27" not in "\n".join(P.uefa_breakdown(source, dialog.proposed, False)))
    inactive = dict(dialog.proposed, uecl=False)
    ok("disabled Conference places remain present in the breakdown and inactive in totals",
       "Conference League (Inactive)" in "\n".join(P.uefa_breakdown(source, inactive, True))
       and P.configured_uefa_totals(sources, inactive)[2].places == "Inactive")
    dialog.close()
    page.close()


def flags():
    with TemporaryDirectory() as temp:
        root = Path(temp)
        install, sider, cache = root / "game", root / "sider", root / "cache"
        archive = install / "Data" / "dt.cpk"
        archive.parent.mkdir(parents=True)
        archive.touch()
        sider.mkdir()
        (sider / "sider.ini").write_text('cpk.root = "pack"\n', encoding="utf-8")
        names = {"England": 7, "Wales": 23, "Scotland": 24, "Ireland": 25, "Belgium": 26, "Denmark": 27}
        records = []
        for name, fid in names.items():
            record = bytearray(mkflags.COUNTRY_REC)
            record[:4] = (fid << 10).to_bytes(4, "little")
            record[mkflags.COUNTRY_EN:mkflags.COUNTRY_EN + len(name)] = name.encode()
            records.append(record)
        (root / "Country.bin").write_bytes(b"".join(records))

        def image(path, color):
            path.parent.mkdir(parents=True, exist_ok=True)
            Image.new("RGBA", (48, 32), color).save(path)

        image(root / "custom.png", "red")
        image(sider / "livecpk/_FL26Flags" / gamecrest.FLAG / "flag_023.png", "green")
        image(sider / "pack" / gamecrest.FLAG / "flag_024.png", "blue")
        image(install / gamecrest.FLAG / "flag_027.png", "magenta")
        assets = [gamecrest.FLAG + leaf for leaf in ("flag_025.png", "flag_26_l.png")]

        def extract(_archive, directory, files):
            for rel in files:
                image(Path(directory) / rel, "yellow")

        game = SimpleNamespace(folder=str(install), sider_dir=str(sider), livecpk_dir=str(sider / "livecpk"))
        requests = {name: 0 for name in names} | {"Missing": 0}
        custom = {"England": str(root / "custom.png"), "Wales": str(root / "broken.png")}
        (root / "broken.png").write_bytes(b"invalid image")
        with patch.object(cpkread, "names", return_value=assets) as toc, \
                patch.object(cpkread, "extract", side_effect=extract) as extracted:
            got = gamecrest.country_flags(game, str(root), requests, "_FL26Flags", custom, str(cache))
            again = gamecrest.country_flags(game, str(root), requests, "_FL26Flags", custom, str(cache))
        colors = {name: Image.open(BytesIO(png)).getpixel((0, 0))[:3] for name, png in got.items()}
        ok("Country.bin flags resolve from recipe, built world, Sider, loose game files and CPKs",
           colors == {"England": (255, 0, 0), "Wales": (0, 128, 0), "Scotland": (0, 0, 255),
                      "Ireland": (255, 255, 0), "Belgium": (255, 255, 0), "Denmark": (255, 0, 255)})
        ok("CPK flags are extracted as a batch and reused by later screens", got == again and toc.call_count == 1
           and extracted.call_count == 1 and set(extracted.call_args.args[2]) == set(assets))
        ok("unresolved countries return no artwork for the neutral fallback", "Missing" not in got)

    app, page, editor, q = T.page_for()
    with patch.object(gamecrest, "country_flags", return_value={"England": got["England"]}) as load:
        dialog = UI.UefaRankingDialog(q, editor.preview(), q.sources)
    rows = dialog.list.rows()
    england = next(item for item in rows if item.text(2) == "England")
    other = next(item for item in rows if item.text(2) != "England")
    ok("worker results replace the neutral icon only for resolved countries",
       load.call_count == 1 and england.toolTip(1) == "England" and other.toolTip(1) == "Flag unavailable"
       and england.icon(1).cacheKey() != other.icon(1).cacheKey() and not other.icon(1).isNull())
    dialog.close()
    page.close()


def review_changes():
    one = Q.Source("league", "North League", "North League", "Wales", 2, 12)
    two = Q.Source("league", "South League", "South League", "France", 2, 12)
    unchanged = Q.Source("league", "Stable League", "Stable League", "Italy", 2, 12)
    original = {"leagues": [
        dict(name=one.key, europe=[[1, 0], [2, 10], [3, 1], [5, 6]]),
        dict(name=two.key, europe=[]),
        dict(name=unchanged.key, europe=[[1, 0], [2, 11]]),
    ]}
    proposed = {"leagues": [
        dict(name=one.key, europe=[[1, 0], [2, 11], [4, 12], [5, 7]]),
        dict(name=two.key, europe=[[1, 0]]),
        dict(name=unchanged.key, europe=[[2, 11], [1, 0]]),
    ], "uefa_seed": [[two.key, 1, 0]]}
    fallback = QPixmap(24, 16)
    fallback.fill(QColor("gray"))
    real = QPixmap(24, 16)
    real.fill(QColor("blue"))
    dialog = P.UefaReview(QIcon(fallback))
    dialog.resize(620, 410)
    dialog.show()
    sources = [one, two, unchanged]
    inactive = "Conference League is off. Existing Conference allocations are retained as inactive data, not generated anew."
    notes = ["Conference League qualifying: 80 places for 74 clubs", inactive]
    dialog.display(sources, 3, original, proposed, notes, True, True)
    france, wales = [dialog.tree.topLevelItem(i) for i in range(dialog.tree.topLevelItemCount())]
    ok("summary counts included associations, changed groups, and warnings separately",
       dialog.summary.text() == "3 included associations · 2 associations with place changes · 1 warnings"
       and dialog.changed_associations == 2 and france.text(1) == "1" and wales.text(1) == "3"
       and not france.isExpanded() and not wales.isExpanded())
    ok("modified, removed, and added positions are labeled and unrelated rows are omitted",
       [(wales.child(i).text(0), wales.child(i).text(1)) for i in range(wales.childCount())]
       == [("2nd place", "Modified"), ("3rd place", "Removed"), ("4th place", "Added")]
       and wales.child(1).text(3) == "No place" and wales.child(2).text(2) == "No place")
    real_icon = QIcon(real)
    dialog.set_flags({"Wales": real_icon})
    ok("review groups get cached flag icons and retain a neutral fallback",
       wales.icon(0).cacheKey() == real_icon.cacheKey() and france.icon(0).cacheKey() != real_icon.cacheKey()
       and not france.icon(0).isNull())
    wales.setExpanded(True)
    dialog.search.setText("south league")
    ok("league search retains group totals while hiding nonmatches", wales.isHidden()
       and not france.isHidden() and dialog.changed_associations == 2)
    dialog.search.setText("Wales")
    ok("country search preserves expanded state", not wales.isHidden() and wales.isExpanded() and france.isHidden())
    dialog.search.setText("no match")
    ok("no matching changes gives explicit feedback", dialog.empty.isVisible() and "match the search" in dialog.empty.text())
    dialog.search.clear()
    ok("the warning fold explains capacity consequences and the technical fold is collapsed",
       "entries can miss out" in dialog.warning_text.toPlainText() and notes[0] in dialog.warning_text.toPlainText()
       and inactive not in dialog.warning_text.toPlainText() and dialog.details.inner.isHidden()
       and "UEFA seeding" in dialog.technical.toPlainText())
    dialog.display(sources, 3, proposed, dict(proposed, uefa_seed=[]), [], True, True)
    ok("seeding-only changes show an empty comparison with technical details still available",
       dialog.tree.topLevelItemCount() == 0 and dialog.changed_associations == 0
       and "seeding can still change" in dialog.empty.text())
    dialog.close()


def localized_ranking():
    try:
        for code, _name in i18n.LANGUAGES[1:]:
            i18n.set_language(code)
            app, page, e, q = T.page_for()
            dialog = UI.UefaRankingDialog(q, e.preview(), q.sources)
            dialog.setStyleSheet(theme.qss())
            dialog.resize(640, 420)
            dialog.show()
            settle()
            ok("localized ranking controls at 640x420 (%s)" % code,
               dialog.search.placeholderText() != "Find a country or league..."
               and dialog.details.text() != "Allocation breakdown..."
               and rect(dialog.details, dialog).right() < dialog.width()
               and rect(dialog.buttons, dialog).bottom() < dialog.height())
            dialog.close()
            page.close()
    finally:
        i18n.set_language("en")


def localized_allocation_overview():
    header = "Effective entry routes"
    pending = "Entry routes depend on the current competition plan."
    checked = "%(phase)d league-phase entries, %(qualifying)d qualifying entries"
    overflow = "%d without a planner slot"
    explanation = ("Configured places describe domestic destinations. Check the current competition plan for "
                   "effective entry routes. These routes are estimates before season results and first-season rules.")
    totals = "%s: %d configured places"
    try:
        for code, _name in i18n.LANGUAGES[1:]:
            i18n.set_language(code)
            tr = i18n._
            _app, page, _editor, q = T.page_for(conf=2)
            overview = q.summary
            overview.display(P.allocation_rows([], {}, 2, True), 2, {}, (), True)
            pending_text = overview.route_text.text()
            overview.display(P.allocation_rows([], {}, 2, True, {c: (17, 23, 1) for c in (0, 1, 2)}),
                             2, {}, (), True)
            notes = Q.overview([], {}, 2, True)
            ok("all six Allocation Overview messages load and format in %s" % code,
               all(tr(key) != key for key in (header, pending, checked, overflow, explanation, totals))
               and overview.routes.text == tr(header) and tr(pending) in pending_text
               and (tr(checked) % dict(phase=17, qualifying=23)
                    + " / " + tr(overflow) % 1) in overview.route_text.text()
               and notes[:2] == [tr(explanation), tr(totals) % (tr("Champions League"), 0)])
            page.close()
    finally:
        i18n.set_language("en")


def conmebol_label():
    app, page, e, q = T.page_for(Auto.world(), 4)
    checkbox = e.settings["conmebol"]
    before = copy.deepcopy(app.project.recipe)
    ok("CONMEBOL checkbox has the exact requested English label", checkbox.text() == LABEL)
    ok("label changes neither checkbox state nor recipe serialization", checkbox.isChecked() and app.project.recipe == before)
    for width, height in ((1366, 768), (1080, 640)):
        page.resize(width, height)
        page.show()
        settle()
        ok("long CONMEBOL label fits without clipping at %dx%d" % (width, height), checkbox.width() >= checkbox.minimumSizeHint().width() and rect(checkbox, page).right() < page.width())
    if os.environ.get("UEFA_UI_CAPTURE"):
        page.grab().save(os.environ["UEFA_UI_CAPTURE"] + "-conmebol.png")
    changes = UI.A.generate(before, "fake-tables")
    with patch.object(UI, "PresetDialog", side_effect=AssertionError("CONMEBOL ranking")):
        q.generate_button.click()
    ok("CONMEBOL automatic qualification allocation still produces exactly the same allocation", {k: v for k, v in e.changes().items() if k[0] == "qualification"} == changes and app.project.recipe == before)
    T.discard(page)
    e, q = T.editor(page), T.editor(page).qualification
    e.settings["conmebol"].setChecked(False)
    T.apply(page)
    ok("renamed checkbox still saves the existing classic-mode field", not Q.modern(app.project.recipe) and not any("Enable Libertadores" in k for k in app.project.recipe))
    e = T.editor(page)
    e.settings["conmebol"].setChecked(True)
    T.apply(page)
    ok("renamed checkbox still saves modern mode under the same key", app.project.recipe["conmebol"] == Q.B.CONMEBOL_MODERN)
    i18n.set_language("es")
    app2, page2, e2, q2 = T.page_for(Auto.world(), 4)
    page2.resize(1080, 640)
    page2.show()
    settle()
    check2 = e2.settings["conmebol"]
    ok("localized CONMEBOL label remains readable at the smaller window", check2.text() == i18n._(LABEL) and check2.width() >= check2.minimumSizeHint().width() and rect(check2, page2).right() < page2.width())
    page2.close()
    i18n.set_language("en")
    page.close()


if __name__ == "__main__":
    with patch.object(Q, "metadata", return_value=(T.NATIVES, T.ASSOCIATIONS, T.CONF)), \
            patch.object(UI.A, "playable_native_rids", return_value={str(s.key) for s in T.NATIVES}), \
            patch.object(T.C.B, "game_competitions", side_effect=lambda base: T.NATIVE if base else []), \
            patch.object(T.C.B, "game_tops", return_value=[(1, "Original cup league", False)]), \
            patch.object(UI, "run_job", side_effect=T.inline), \
            patch.object(UI.apart, "uefa_preflight", side_effect=preflight_fixture), \
            patch.object(Q.B, "plan", side_effect=normalized_plan), \
            patch.object(Q.B, "uefa_country_table", return_value={}):
        dedicated()
        ranking_operations()
        preflight_guard()
        cups_uefa_allocations()
        entry_stages()
        flags()
        review_changes()
        localized_ranking()
        localized_allocation_overview()
        conmebol_label()
    print("test_uefa_ranking_ui: ok (%d)" % N)
