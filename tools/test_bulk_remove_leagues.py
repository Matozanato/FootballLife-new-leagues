"""Offline Qt coverage for the Remove leagues action."""
import copy
import os
import unittest
from types import SimpleNamespace
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QPoint, Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog, QDialogButtonBox, QPushButton

from modstudio import i18n, theme
from modstudio.pages import builder
from modstudio.pages.leagues import Leagues, RemoveLeaguesDialog
from modstudio.project import Project


def league(name, country="Hungary", clubs=10, **options):
    return dict(name=name, country=country, clubs=clubs, club_names=[f"{name} FC"], **options)


class LeagueRemovalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def setUp(self):
        self.project = p = Project(None)
        p.countries = ["Hungary", "Côte d'Ivoire", "Japan"]
        p.confeds = {"Hungary": 2, "Côte d'Ivoire": 5, "Japan": 3}
        p.parents = [(26, "Original League")]
        p.parent_tiers = {26: 1, 27: 2}
        p.game_lgs = [(26, 20, "Original League", [])]
        p.game_cl = {101: ("Original FC", ""), 202: ("Another Original FC", "")}
        p.recipe.update(
            leagues=[league("Pyramid", above=26, relegate=3),
                     league("North", above="Pyramid", europe=[[1, 2]],
                            game_clubs=[{"at": 1, "id": 101}, {"at": 2, "id": 202}]),
                     league("South", above="Pyramid", playoff={"places": [1, 2], "with": [" North "]},
                            zone_border=[{"club": "South FC", "to": "North"}]),
                     league("Third", above=" nOrTh ", playoff={"tie": True}, trophy=True, trophy_name="Third Trophy"),
                     league("Ivory League", "Côte d'Ivoire"), league("J League", "Japan"),
                     league("Other clubs", others="europe")],
            players={"North/0": {"edits": {"0": {"name": "New player"}}},
                     "South/0": {"join": ["North/0/1", "42"], "roles": {"captain": "North/0/1"},
                                 "edits": {"North/0/1": {"shirt": 9}}},
                     "101": {"edits": {"123": {"name": "Original player"}}},
                     "202": {"newlife_game": True, "edits": {"321": {"name": "Imported player"}}}},
            club_money={"North/0": 500, "South/0": 200},
            preseason_cups=[{"name": "Retire Cup", "clubs": [" north/0 ", 101, 102, 103]},
                            {"name": "Keep Cup", "clubs": ["South/0", 101, 102, 103]}],
            europe_first={"ucl": [" NORTH/1", "South/0", 101], "afc": ["J League/0"]},
            uefa_rank=["g26", "North", "South"], uefa_off=["North"],
            uefa_seed=[["North", 1, 2], ["g26", 1, 2], ["South", 2, 2]],
            game_europe={"26": [[1, 2]]}, edits={"leagues": {"26": {"name": "Edited original"}}},
            league_order=["g20", "oNorth", "oSouth", "oIvory League"],
            packs={"demo": {"leagues": ["North", "South"], "players": ["North/0", "South/0"]}},
        )
        p._forget()
        app = SimpleNamespace(project=p, game=SimpleNamespace(ok=lambda: False, folder=""),
                              settings={}, page=lambda _: None)
        self.page = Leagues(app)
        self.action = next(button for button in self.page.findChildren(QPushButton)
                           if button.text() == "Remove leagues")

    @staticmethod
    def items(dialog):
        return {item.text(0): item for group in dialog.groups for item in dialog.matching(group)}

    def test_selection_filtering_and_collapse(self):
        d = RemoveLeaguesDialog(self.page)
        d.show()
        items = self.items(d)
        self.assertNotIn("Original League", items)
        self.assertNotIn("Edited original", items)
        self.assertNotIn("Other clubs", items)
        north = items["North"]
        europe = north.parent()
        self.assertEqual(europe.text(0), "Europe")
        self.assertEqual(north.text(2), "Hungary")
        d.tree.setCurrentItem(north)
        QTest.keyClick(d.tree, Qt.Key_Space)
        self.assertEqual(europe.checkState(0), Qt.PartiallyChecked)
        self.assertEqual(d.counter.text(), "1 selected")
        d.tree.setCurrentItem(europe)
        QTest.keyClick(d.tree, Qt.Key_Space)
        self.assertEqual(d.selected, {"North", "South", "Pyramid", "Third"})
        europe.setExpanded(False)
        d.select_visible.click()
        self.assertEqual(len(d.selected), 6)
        d.deselect_all.click()
        d.select_visible.click()
        self.assertEqual(d.selected, {"Ivory League", "J League"})
        d.search.setText("cote")
        self.assertEqual(set(self.items(d)), {"Ivory League"})
        items["Ivory League"].parent().setCheckState(0, Qt.Unchecked)
        self.assertEqual(d.selected, {"J League"})
        d.search.setText("nORth")
        self.assertEqual(set(self.items(d)), {"North"})
        europe.setCheckState(0, Qt.Checked)
        self.assertEqual(d.selected, {"J League", "North"})
        d.search.setText("not a match")
        self.assertEqual(d.counter.text(), "2 selected")
        self.assertFalse(d.select_visible.isEnabled())
        d.search.clear()
        self.assertFalse(europe.isExpanded())
        d.close()

    def test_division_column_handles_parallel_and_unresolved_divisions(self):
        self.project.recipe["leagues"].extend([
            league("Numeric regulation", above="26"),
            league("Missing parent", above="Absent League"),
            league("Missing regulation", above=99),
            league("Not a shipped parent", above=27),
            league("Under other clubs", above="Other clubs"),
            league("Cycle A", above=" cycle b "),
            league("Cycle B", above="Cycle A"),
            league("Fifth", above="Third"),
            league("Sixth", above="Fifth"),
            league("Seventh", above="Sixth"),
            league("Eighth", above="Seventh"),
        ])
        d = RemoveLeaguesDialog(self.page)
        columns = d.tree.topLevelItem(0)
        self.assertEqual([columns.text(i) for i in range(3)], ["LEAGUE", "DIVISION", "COUNTRY"])
        self.assertEqual(columns.textAlignment(1), Qt.AlignCenter)
        self.assertLess(d.tree.columnWidth(1), d.tree.columnWidth(2))
        items = self.items(d)
        expected = {"Ivory League": "D1", "Pyramid": "D2", "Numeric regulation": "D2",
                    "North": "D3", "South": "D3", "Third": "D4",
                    "Fifth": "D5", "Sixth": "D6", "Seventh": "D7"}
        for name, division in expected.items():
            with self.subTest(name=name):
                self.assertEqual(items[name].text(1), division)
                self.assertEqual(items[name].textAlignment(1), Qt.AlignCenter)
        for name in ("Missing parent", "Missing regulation", "Not a shipped parent",
                     "Under other clubs", "Cycle A", "Cycle B", "Eighth"):
            with self.subTest(name=name):
                self.assertEqual(items[name].text(1), chr(0x2014))
                self.assertTrue(items[name].toolTip(1))
        self.assertNotIn("Other clubs", items)
        d.close()

    def test_remove_leagues_sits_between_add_and_more(self):
        actions = self.page.actions
        widgets = [actions.itemAt(i).widget() for i in range(actions.count())]
        add, remove, more = widgets[-3:]
        self.assertEqual(add.text(), "Add league")
        self.assertIs(remove, self.action)
        self.assertEqual(remove.objectName(), "danger")
        self.assertTrue(more.text().startswith("More"))
        self.assertFalse(any(a.text().startswith("Remove leagues") for a in more.menu().actions()))

    def test_cancel_from_review_keeps_recipe_and_undo_history(self):
        p = self.project
        p.recipe["note"] = "prior edit"
        p.touch()
        self.assertTrue(p.undo())
        before = copy.deepcopy(p.recipe)
        history = (list(p._undo), list(p._redo), p._gen, p.dirty)

        def cancel(dialog):
            dialog.show()
            self.items(dialog)["North"].setCheckState(0, Qt.Checked)
            dialog.review.click()
            self.assertIn("Retire Cup", dialog.details.toPlainText())
            self.assertIn("North FC", dialog.details.toPlainText())
            self.assertIn("Original FC (game club)", dialog.details.toPlainText())
            self.assertIn("10", dialog.summary.text())
            dialog.back.click()
            self.assertEqual(dialog.selected, {"North"})
            dialog.review.click()
            QTest.keyClick(dialog, Qt.Key_Escape)
            return dialog.result()

        with patch.object(RemoveLeaguesDialog, "exec", cancel):
            self.action.click()
        self.assertEqual(p.recipe, before)
        self.assertEqual((p._undo, p._redo, p._gen, p.dirty), history)

    def test_toolbar_removes_once_and_undo_restores_all_dependencies(self):
        p = self.project
        before_prior_edit = copy.deepcopy(p.recipe)
        p.recipe["note"] = "prior edit"
        p.touch()
        before = copy.deepcopy(p.recipe)
        leagues, players = p.recipe["leagues"], p.players()
        signals = []
        p.changed.connect(lambda: signals.append("changed"))

        def confirm(dialog):
            dialog.show()
            for name in ("North", "Ivory League"):
                self.items(dialog)[name].setCheckState(0, Qt.Checked)
            dialog.review.click()
            self.assertEqual(p.recipe, before)
            details = dialog.details.toPlainText()
            for label in ("Third", "South", "Retire Cup", "Champions League", "Pyramid", "Ivory League FC",
                          "Third Trophy"):
                self.assertIn(label, details)
            dialog.confirm.click()
            return dialog.result()

        with patch.object(RemoveLeaguesDialog, "exec", confirm):
            self.action.click()
        self.assertEqual(signals, ["changed"])
        r = p.recipe
        self.assertIs(r["leagues"], leagues)
        self.assertIs(r["players"], players)
        self.assertEqual([L["name"] for L in r["leagues"]], ["Pyramid", "South", "Third", "J League", "Other clubs"])
        self.assertNotIn("above", p.league("Third"))
        self.assertNotIn("playoff", p.league("Third"))
        self.assertNotIn("trophy", p.league("Third"))
        self.assertNotIn("zone_border", p.league("South"))
        self.assertNotIn("playoff", p.league("South"))
        self.assertNotIn("relegate", p.league("Pyramid"))
        self.assertEqual(p.league("South")["above"], "Pyramid")
        self.assertEqual(r["players"]["South/0"], {"join": ["42"], "roles": {}, "edits": {}})
        self.assertEqual(r["players"]["101"], before["players"]["101"])
        self.assertNotIn("202", r["players"])
        self.assertNotIn("North/0", r["players"])
        self.assertEqual(r["club_money"], {"South/0": 200})
        self.assertEqual(r["preseason_cups"], before["preseason_cups"][1:])
        self.assertEqual(r["europe_first"], {"ucl": ["South/0", 101], "afc": ["J League/0"]})
        self.assertEqual(r["uefa_rank"], ["g26", "South"])
        self.assertEqual(r["uefa_seed"], before["uefa_seed"][1:])
        self.assertEqual(r["uefa_off"], [])
        self.assertEqual(r["game_europe"], before["game_europe"])
        self.assertEqual(r["edits"], before["edits"])
        self.assertEqual(p.game_lgs[0][2], "Original League")
        self.assertEqual(r["league_order"], ["g20", "oSouth"])
        self.assertEqual(r["packs"]["demo"], {"leagues": ["South"], "players": ["South/0"]})
        after = copy.deepcopy(r)
        r["note"] = "next edit"
        p.touch()
        self.assertTrue(p.undo())
        self.assertEqual(r, after)
        self.assertTrue(p.undo())
        self.assertEqual(r, before)
        self.assertTrue(p.redo())
        self.assertEqual(r, after)
        self.assertTrue(p.undo())
        self.assertTrue(p.undo())
        self.assertEqual(r, before_prior_edit)

    def test_original_leagues_cannot_be_removed_by_name_or_id(self):
        p = self.project
        before = copy.deepcopy(p.recipe)
        removed, changes, _ = builder.plan_league_removal(p, ["Original League", "Edited original", "g20", 26])
        self.assertEqual(removed, [])
        builder.apply_league_removal(p, changes)
        self.assertEqual(p.recipe, before)
        self.assertFalse(p.can_undo())

    def test_individual_remove_still_uses_confirmation_and_shared_cleanup(self):
        p = self.project
        app = SimpleNamespace(project=p, game=self.page.app.game, settings={}, page=lambda _: None)
        page = builder.NewLeagues(app)
        page._pick = 1
        with patch.object(builder, "ask", return_value=False):
            page.remove()
        self.assertIsNotNone(p.league("North"))
        with patch.object(builder, "ask", return_value=True) as ask:
            page.remove()
        self.assertIn("Remove North", ask.call_args.args[2])
        self.assertIsNone(p.league("North"))
        self.assertNotIn("playoff", p.league("South"))

    def test_large_world_review_fits_small_window_in_all_languages(self):
        p = self.project
        p.recipe["leagues"] = [league(f"League {n:03d}", clubs=15) for n in range(343)]
        try:
            for code, _ in i18n.LANGUAGES:
                with self.subTest(language=code):
                    i18n.set_language(code)
                    if code != "en":
                        self.assertNotEqual(i18n._("Remove leagues"), "Remove leagues")
                    d = RemoveLeaguesDialog(self.page)
                    d.setStyleSheet(theme.qss())
                    d.resize(540, 360)
                    d.show()
                    self.qt.processEvents()
                    self.assertLessEqual(d.height(), 360)
                    self.assertTrue(d.tree.isHeaderHidden())
                    columns = d.tree.topLevelItem(0)
                    self.assertIs(d.tree.itemAt(10, 5), columns)
                    self.assertEqual([columns.text(i) for i in range(3)],
                                     [i18n._(text).upper() for text in ("League", "Division", "Country")])
                    controls = (d.search, d.select_visible, d.deselect_all, d.counter, d.review)
                    positions = [widget.mapTo(d, QPoint()) for widget in controls]
                    scroll = d.tree.verticalScrollBar()
                    self.assertGreater(scroll.maximum(), 0)
                    scroll.setValue(scroll.maximum())
                    self.qt.processEvents()
                    self.assertIsNot(d.tree.itemAt(10, 5), columns)
                    self.assertLess(d.tree.visualItemRect(columns).bottom(), 0)
                    self.assertEqual([widget.mapTo(d, QPoint()) for widget in controls], positions)
                    d.select_visible.click()
                    self.assertEqual(len(d.selected), 343)
                    d.review.click()
                    self.qt.processEvents()
                    self.assertGreater(d.details.verticalScrollBar().maximum(), 0)
                    self.assertTrue(d.confirm.isVisible())
                    self.assertTrue(d.findChild(QDialogButtonBox).isVisible())
                    self.assertTrue(d.rect().contains(d.findChild(QDialogButtonBox).geometry()))
                    d.reject()
                    self.assertEqual(d.result(), QDialog.Rejected)
        finally:
            i18n.set_language("en")


if __name__ == "__main__":
    unittest.main()
