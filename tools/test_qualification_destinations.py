"""Offline qualification destination round trips in both editors and the cup planner."""
import copy
import unittest
from contextlib import ExitStack
from unittest.mock import patch

import test_qualification as T
from modstudio import i18n
from modstudio.pages import qualification_presentation as P
from PySide6.QtWidgets import QDialog


Q, UI, C, B = T.Q, T.UI, T.C, T.builder


def data():
    recipe = T.data()
    africa = next(L for L in recipe["leagues"] if L["name"] == "Africa A")
    africa.update(europe=[[4, 7], [1, 6], [2, 7]], europe_pre=[[2, 7], [1, 6, 41]])
    north = next(L for L in recipe["leagues"] if L["name"] == "North")
    north.update(europe=[[1, 13]], europe_pre=[[1, 13, 27]])
    return recipe


def row(table, pos):
    for r in range(table.table.rowCount()):
        spin = table.table.cellWidget(r, 0)
        if spin.value() == pos:
            return spin, table.table.cellWidget(r, 1), table.table.cellWidget(r, 2)
    raise AssertionError(pos)


def choose(combo, destination):
    index = next(i for i in range(combo.count()) if combo.itemData(i) == destination)
    assert combo.model().item(index).isEnabled(), destination
    combo.setCurrentIndex(index)


class QualificationDestinationsTest(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        for target, attribute, kwargs in (
            (Q, "metadata", {"return_value": (T.NATIVES, T.ASSOCIATIONS, T.CONF)}),
            (C.B, "game_competitions", {"side_effect": lambda base: T.NATIVE if base else []}),
            (C.B, "game_tops", {"return_value": [(1, "Original cup league", False)]}),
            (UI, "run_job", {"side_effect": T.inline}),
            (UI, "game_is_27", {"return_value": True}),
            (B, "is_27", {"return_value": True}),
        ):
            self.stack.enter_context(patch.object(target, attribute, **kwargs))

    def page(self, conf=5):
        app, page, editor, q = T.page_for(data(), conf)
        self.addCleanup(page.close)
        return app, page, editor, q

    def test_backend_creates_preliminary_ties_for_each_destination(self):
        for conf, expected in ((3, {8, 15}), (5, {6, 7}), (7, {14})):
            self.assertEqual(Q.qualifying_cups(conf, True), expected)
            self.assertEqual(Q.qualifying_cups(conf, False), set())
            for cup in expected:
                with self.subTest(cup=cup):
                    editor = B.EuropeTable([[p, cup] for p in range(1, 6)], 12,
                                           competitions=Q.destinations(conf, {}), qualifying=expected)
                    choose(row(editor, 4)[1], (cup, True))
                    choose(row(editor, 5)[1], (cup, True))
                    # Match the builder plan input derived from saved integer recipe rows.
                    own = [(100, pos, target, 0) for pos, target in editor.places()]
                    marks = {(100, pos, target): 0 for pos, target in editor.preliminary_marks()}
                    cups, _notes = Q.B.ccup_plan(own, {100: 12}, pre=marks)
                    cup_plan = next(c for c in cups if c["number"] == cup)
                    self.assertTrue(cup_plan["pre"]["ties"])
                    self.assertIn((100, 4), [e for tie in cup_plan["pre"]["ties"] for e in tie])
                    self.assertIn((100, 1), cup_plan["entry"])

    def test_integrated_draft_apply_discard_and_undo(self):
        app, page, editor, q = self.page()
        project = app.project
        original = copy.deepcopy(project.recipe)
        table = T.choose(q, "league", "Africa A")
        spin, combo, _remove = row(table, 1)
        self.assertEqual([combo.itemData(i) for i in range(combo.count())], [6, (6, True), 7, (7, True)])
        self.assertEqual(combo.currentData(), (6, True))
        self.assertEqual(row(table, 2)[1].currentData(), (7, True))
        self.assertTrue(q.pre_box.isHidden())
        self.assertFalse(editor.dirty_keys())
        choose(combo, 6)
        self.assertEqual(q.table.places(), [[1, 6], [2, 7], [4, 7]])
        key = ("qualification", "pre", "Africa A")
        self.assertEqual(editor.dirty_keys(), {key})
        self.assertEqual(project.recipe, original)
        T.choose(q, "league", "Africa B")
        T.choose(q, "league", "Africa A")
        spin, combo, _remove = row(q.table, 1)
        choose(combo, (6, True))
        self.assertFalse(editor.dirty_keys())
        spin.setValue(3)
        self.assertEqual(Q.state(editor.preview(), key)[0][1], [[2, 7], [3, 6, 41]])
        choose(combo, (7, True))
        self.assertEqual(Q.state(editor.preview(), key)[0][1], [[2, 7], [3, 7]])
        choose(combo, (6, True))
        row(q.table, 2)[2].click()
        self.assertEqual(Q.state(editor.preview(), key)[0][1], [[3, 6, 41]])
        self.assertEqual(project.recipe, original)
        T.apply(page)
        saved = project.league("Africa A")
        self.assertEqual(saved["europe"], [[4, 7], [3, 6]])
        self.assertEqual(saved["europe_pre"], [[3, 6, 41]])
        self.assertTrue(all(type(c) is int for _, c in saved["europe"]))
        self.assertTrue(project.undo())
        self.assertEqual(project.recipe, original)
        self.assertTrue(project.redo())
        self.assertEqual(project.league("Africa A")["europe_pre"], [[3, 6, 41]])
        editor = T.editor(page)
        table = T.choose(editor.qualification, "league", "Africa A")
        table.set_places([])
        self.assertFalse(Q.state(editor.preview(), key)[0][0])
        T.discard(page)
        self.assertEqual(project.league("Africa A")["europe_pre"], [[3, 6, 41]])
        table = T.choose(T.editor(page).qualification, "league", "Africa A")
        self.assertEqual(row(table, 3)[1].currentData(), (6, True))
        self.assertEqual(project.league("North")["europe_pre"], [[1, 13, 27]])

    def test_edit_league_round_trip_cancel_and_preset(self):
        app, _page, _editor, _q = self.page()
        project = app.project
        league = project.league("Africa A")
        original = copy.deepcopy(project.recipe)
        with patch.object(project, "formations", return_value=[]):
            dialog = B.LeagueDialog(None, project, league)
            self.assertEqual(row(dialog.europe, 1)[1].currentData(), (6, True))
            dialog.ok()
            self.assertEqual(dialog.result(), QDialog.Accepted)
            self.assertEqual(dialog.league["europe"], league["europe"])
            self.assertEqual(dialog.league["europe_pre"], league["europe_pre"])
            dialog = B.LeagueDialog(None, project, league)
            row(dialog.europe, 1)[0].setValue(3)
            choose(row(dialog.europe, 2)[1], 7)
            dialog.reject()
            self.assertEqual(project.recipe, original)
            dialog.ok()
            self.assertEqual(dialog.result(), QDialog.Accepted)
            self.assertEqual(dialog.league["europe_pre"], [[3, 6, 41]])
            dialog = B.LeagueDialog(None, project, league)
            dialog.europe.preset.click()
            dialog.ok()
            self.assertEqual(dialog.result(), QDialog.Accepted)
            pairs = {tuple(r) for r in dialog.league["europe"]}
            self.assertEqual(dialog.league["europe_pre"], [m for m in league["europe_pre"] if tuple(m[:2]) in pairs])
            dialog = B.LeagueDialog(None, project, league)
            dialog.europe.set_places([])
            dialog.ok()
            self.assertEqual(dialog.result(), QDialog.Accepted)
            self.assertNotIn("europe_pre", dialog.league)

    def test_fl26_legacy_native_uefa_conmebol_and_concacaf(self):
        app, _page, editor, q = self.page()
        q.fl27 = False
        table = T.choose(q, "league", "Africa A")
        combo = row(table, 1)[1]
        self.assertEqual(combo.currentData(), (6, True))
        self.assertFalse(combo.model().item(combo.currentIndex()).isEnabled())
        self.assertEqual([combo.itemData(i) for i in range(combo.count() - 1)], [6, 7])
        self.assertTrue(q.pre_box.isHidden())
        self.assertFalse(editor.dirty_keys())
        q.fl27 = True
        for conf, kind, name, target in ((3, "game", "52", 5), (2, "league", "Europe One", 10),
                                         (4, "league", "South 0", 16), (6, "league", "North", 13)):
            with self.subTest(conf=conf):
                q.activate(conf)
                table = T.choose(q, kind, name)
                if not table.table.rowCount():
                    table.add()
                combo = table.table.cellWidget(0, 1)
                self.assertIn(target, [combo.itemData(i) for i in range(combo.count())])
                self.assertTrue(all(type(combo.itemData(i)) is int for i in range(combo.count())))
        self.assertFalse(q.pre_box.isHidden())
        checkbox = q.pre_list.itemAt(0).widget()
        self.assertTrue(checkbox.isChecked())
        checkbox.setChecked(False)
        checkbox.setChecked(True)
        self.assertEqual(Q.source_preliminary(q.current_source(), editor.preview()), [[1, 13, 27]])
        self.assertEqual(app.project.league("North")["europe_pre"], [[1, 13, 27]])

    def test_modern_concacaf_uses_destinations_and_keeps_legacy_marks(self):
        recipe = data()
        recipe["concacaf"] = {"version": 3, "champions_access": {
            "round_one": [{"source": "North", "rank": 1}]}}
        app, page, editor, q = T.page_for(recipe, 6)
        self.addCleanup(page.close)
        q.fl27 = True
        table = T.choose(q, "league", "North")
        self.assertTrue(q.pre_box.isHidden())
        self.assertEqual(q.pre_list.count(), 0)
        combo = row(table, 1)[1]
        self.assertNotEqual(combo.findData(13), -1)
        direct = combo.findData(Q.B.concacaf.ROUND_OF_16)
        self.assertNotEqual(direct, -1)
        combo.setCurrentIndex(direct)
        self.assertEqual(Q.source_preliminary(q.current_source(), editor.preview()), [[1, 13, 27]])
        T.apply(page)
        self.assertEqual(app.project.league("North")["europe_pre"], [[1, 13, 27]])

    def test_saved_foreign_rows_and_their_preliminary_marks_survive(self):
        recipe = data()
        league = next(L for L in recipe["leagues"] if L["name"] == "Africa A")
        league["europe"].append([5, 13])
        league["europe_pre"].append([5, 13, 17])
        app, page, editor, q = T.page_for(recipe, 5)
        self.addCleanup(page.close)
        table = T.choose(q, "league", "Africa A")
        self.assertEqual(q.pre_list.count(), 1)
        row(table, 1)[0].setValue(3)
        self.assertEqual(Q.source_preliminary(q.current_source(), editor.preview()),
                         [[2, 7], [5, 13, 17], [3, 6, 41]])
        T.apply(page)
        self.assertIn([5, 13], app.project.league("Africa A")["europe"])
        self.assertIn([5, 13, 17], app.project.league("Africa A")["europe_pre"])

    def test_new_backend_concacaf_destinations_remain_independent(self):
        with patch.object(Q.W, "CCUPS", Q.W.CCUPS + [(99, "Central American Cup", "TEST", 6, [])]):
            self.assertEqual(Q.qualifying_cups(6, True), set())
            self.assertNotIn(99, UI.PRE_CUPS)
        table = B.EuropeTable([[1, 99]], 12, competitions=[(13, "CONCACAF Champions Cup"),
                                                            (99, "CONCACAF Champions Cup Round One")])
        combo = row(table, 1)[1]
        self.assertEqual([combo.itemData(i) for i in range(combo.count())], [13, 99])
        self.assertEqual(table.places(), [[1, 99]])
        self.assertFalse(table.preliminary_marks())

    def test_presets_clear_summary_and_validation(self):
        app, _page, editor, q = self.page()
        T.choose(q, "league", "Africa A")
        source = q.current_source()
        recipe = app.project.recipe
        key = ("qualification", "pre", source.key)
        allocations = {r.target: r.places for r in P.allocation_rows(q.sources, recipe, 5, True)}
        self.assertEqual(allocations, {6: "0", (6, True): "1", 7: "1", (7, True): "1"})
        self.assertEqual(P.PresetPreview.assignments(source, recipe, True)[1], [(6, True)])
        self.assertTrue(any("CAF Champions League qualifying: 1" == text
                            for text in Q.overview(q.sources, recipe, 5, True)))
        ranked = [s for s in q.sources if s.kind == "league" and s.confederation == 5]
        changes, _notes, complete = Q.generate(recipe, q.sources, 5, ranked[1:], ranked[:1], {6: 4}, fl27=True)
        self.assertTrue(complete)
        preset = Q.preview(recipe, changes)
        self.assertEqual(Q.source_preliminary(source, preset), [[2, 7]])
        self.assertEqual(Q.source_preliminary(source, recipe), [[2, 7], [1, 6, 41]])
        changes = q.clear_changes()
        self.assertIn(key, changes)
        editor.set_qualification_batch(changes)
        self.assertFalse(Q.source_preliminary(source, editor.preview()))
        self.assertEqual(Q.state(editor.preview(), ("qualification", "pre", "North"))[0][1], [[1, 13, 27]])
        invalid = {key: (True, [[11, 6]])}
        self.assertTrue(Q.validate_changes(recipe, Q.preview(recipe, invalid), invalid, q.sources))

    def test_b547_clear_all_takes_the_generic_concacaf_marks(self):
        app, _page, editor, q = self.page(6)
        self.assertNotIn("concacaf", app.project.recipe)
        changes = q.clear_changes()
        self.assertIn(("qualification", "pre", "North"), changes)
        editor.set_qualification_batch(changes)
        self.assertFalse(Q.state(editor.preview(), ("qualification", "pre", "North"))[0][1])

    def test_b549_clear_all_takes_the_uefa_ranking_choices(self):
        recipe = data()
        recipe.update(uefa_rank=["g:17"], uefa_suppressed=["g:17"], uefa_replaced=["g:18"])
        app, page, editor, q = T.page_for(recipe, 2)
        self.addCleanup(page.close)
        changes = q.clear_changes()
        for k in ("uefa_rank", "uefa_suppressed", "uefa_replaced"):
            self.assertEqual(changes.get(("qualification", "root", k)), (False, None))
        self.assertNotIn(("qualification", "root", "uefa_seed"), changes)     # not in the recipe
        editor.set_qualification_batch(changes)
        self.assertNotIn("uefa_suppressed", editor.preview())
        _app, _page, _editor, caf = self.page(5)
        self.assertFalse(any(key[1] == "root" for key in caf.clear_changes()))

    def test_translations_cover_new_destinations(self):
        try:
            for code, _ in i18n.LANGUAGES[1:]:
                i18n.set_language(code)
                self.assertTrue(all(i18n._(label) != label for label in Q.QUALIFYING_NAMES.values()))
        finally:
            i18n.set_language("en")


if __name__ == "__main__":
    unittest.main()
