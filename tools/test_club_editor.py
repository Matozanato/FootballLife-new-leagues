"""Offline Clubs page, Club Editor, and save-before-navigation regressions."""
from copy import deepcopy
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QApplication, QBoxLayout, QDialog, QDialogButtonBox, QPushButton

from modstudio import app as studio, i18n, theme
from modstudio.pages import builder as UI
from modstudio.pitch import default_places
from modstudio.project import Project

qa = QApplication.instance() or QApplication([])


class ClubEditorTests(unittest.TestCase):
    def setUp(self):
        self.project = Project(None)
        self.project.game_cl = {101: ("South original", "SOU"), 102: ("North original", "NOR"),
                                103: ("North original B", "NOB")}
        self.project.game_lgs = [(7, 70, "Original league", [102, 101, 103])]
        self.project.parent_tiers = {7: 1}
        self.league = {
            "name": "Test league", "country": "England", "clubs": 5,
            "club_names": ["North A", "Spare", "North B", "Spare", "North C"],
            "club_abbrs": ["AAA", "", "BBB", "", "CCC"], "club_coaches": ["Coach A"],
            "club_ids": [80000], "game_clubs": [{"at": 1, "id": 101}, {"at": 3, "id": 102}],
            "newlife": {"clubs": [0, 0, 504]},
        }
        self.project.recipe["leagues"] = [self.league, {"name": "Second league", "clubs": 1}]
        self.project.recipe["newlife_ids"] = {"504": 80504}
        self.project.recipe["edits"] = {"clubs": {"102": {"kit": "plain #000000 #ffffff", "extra": "keep"}}}
        self.app = SimpleNamespace(project=self.project, game=SimpleNamespace(ok=lambda: False, folder=""),
                                   page=lambda _: None, open_page=lambda _: None, say=lambda *_: None,
                                   settings={}, save_settings=lambda: None)

    def added_page(self):
        page = UI.NewClubs(self.app)
        self.addCleanup(page.close)
        page.resize(1000, 640)
        page.show()
        page.refresh()
        qa.processEvents()
        return page

    def original_page(self):
        page = UI.GameLeagues(self.app)
        self.addCleanup(page.close)
        page.resize(1000, 640)
        page.show()
        page.fill()
        page.list.setCurrentRow(1)
        qa.processEvents()
        return page

    def test_clubs_search_columns_and_copy_known_team_id(self):
        before = deepcopy(self.project.recipe)
        with patch.object(UI, "club_managers", return_value={102: "Original coach"}):
            page = self.added_page()
        self.assertEqual(before, self.project.recipe)
        self.assertEqual([page.tree.headerItem().text(i) for i in range(page.tree.columnCount())],
                         ["#", "Name", "Short name", "Team ID", "Crest", "Players changed", "Manager", "Region",
                          "Parent club"])
        self.assertFalse(page.tree.isColumnHidden(5))
        self.assertTrue(page.tree.isColumnHidden(7))   # Region (Dolokhov 08.12.): only for a country with regions
        self.assertTrue(page.tree.isColumnHidden(8))   # Parent club (Dolokhov 08.12.): only for a youth league
        self.assertEqual(page.tree.topLevelItem(0).text(6), "Coach A")
        self.assertEqual(page.tree.topLevelItem(3).text(6), "Original coach")
        for query, expected in (("north", [0, 2, 3, 4]), ("bbb", [2]), ("#80000", [0]),
                                ("#80504", [2]), ("101", [1])):
            page.club_search.setText(query)
            self.assertEqual(UI.visible_clubs(page.tree), expected)
        page.club_search.setText("80000")
        page.select_place(0)
        point = page.tree.visualItemRect(page.tree.topLevelItem(0)).center()
        clipboard = qa.clipboard()
        self.addCleanup(clipboard.setText, clipboard.text())
        UI.copy_team_id_menu(page.tree, point, 3)
        menu = page.tree.findChild(UI.QMenu)
        menu.actions()[0].trigger()
        menu.close()
        self.assertEqual(clipboard.text(), "80000")

    def test_club_actions_require_a_visible_selection(self):
        for page in (self.added_page(), self.original_page()):
            buttons = page.edit_button, page.players_button
            page.tree.setCurrentItem(None)
            self.assertTrue(all(not button.isEnabled() for button in buttons))
            page.tree.setCurrentItem(page.tree.topLevelItem(0))
            self.assertTrue(all(button.isEnabled() for button in buttons))
            page.club_search.setText("no matching club")
            self.assertTrue(all(not button.isEnabled() for button in buttons))

    def test_remembers_league_across_settings_reload_and_keeps_players_visible(self):
        with TemporaryDirectory() as tmp, patch.object(studio, "APPDIR", tmp), \
                patch.object(studio, "SETTINGS", str(Path(tmp) / "settings.json")):
            self.app.save_settings = lambda: studio.save_settings(self.app.settings)
            page = self.added_page()
            page.combo.setCurrentText("Second league")
            self.app.settings = studio.load_settings()
            self.assertEqual(self.app.settings[page.LEAGUE_SETTING], "Second league")
            restarted = self.added_page()
            self.assertEqual(restarted.combo.currentData(), "Second league")
            self.assertNotIn(page.LEAGUE_SETTING, self.project.recipe)

        self.app.save_settings = lambda: None
        used = []
        self.app.page = lambda _: SimpleNamespace(show_club=used.append)
        page.combo.setCurrentText("Test league")
        actions = [page.actions.itemAt(i).widget() for i in range(page.actions.count())]
        edit_at = next(i for i, action in enumerate(actions) if action and action.text() == "Edit club")
        players = actions[edit_at + 1]
        self.assertEqual(players.text(), "Players")
        for place, key in ((0, "Test league/0"), (3, "102")):
            page.select_place(place)
            players.click()
            self.assertEqual(used[-1], key)
        original = self.original_page()
        original.select_club(103)
        next(b for b in original.findChildren(QPushButton) if b.text() == "Players").click()
        self.assertEqual(used[-1], "103")

    def test_navigation_validates_skips_unchanged_and_undoes_each_saved_club(self):
        page = self.added_page()
        page.club_search.setText("north")
        page.select_place(0)
        baseline = deepcopy(self.project.recipe)
        self.project._forget()
        visits = []

        def visit(dialog):
            visits.append(dialog.header_name.text())
            visit_number = len(visits)
            if visit_number == 1:
                self.assertFalse(dialog.previous_button.isEnabled())
                self.assertIn("Club 1 of 5", dialog.header_details.text())
                self.assertEqual(dialog.copy_team_id.text(), "Team ID: 80000")
                self.assertEqual(dialog.id_copy_hint.text(), "(Click to copy ID)")
                self.assertFalse(dialog.id_copy_hint.isHidden())
                with patch("modstudio.ui.QToolTip.showText") as feedback:
                    dialog.copy_team_id.click()
                    self.assertEqual(qa.clipboard().text(), "80000")
                    self.assertEqual(feedback.call_args.args[1], "Copied!")
                self.assertIn("Division 1", dialog.header_details.text())
                self.assertIn("Save changes", dialog.next_button.toolTip())
                dialog.short.setText("!?")
                dialog.next_button.click()
                self.assertIn("letters and digits", dialog.validation_message.text())
                self.assertEqual(self.project.recipe, baseline)
                self.assertIsNone(dialog.result)
                dialog.short.setText("AAA")
                dialog.name.setText("Edited A")
                self.assertEqual(dialog.header_name.text(), "Edited A")
                dialog.next_button.click()
            elif visit_number == 2:
                self.assertFalse(dialog.previous_button.isEnabled())
                dialog.next_button.click()
            elif visit_number == 3:
                self.assertIsNone(dialog.kits)
                dialog.coach.setText("New original coach")
                dialog.next_button.click()
            else:
                self.assertFalse(dialog.next_button.isEnabled())
                dialog.name.setText("Discard me")
                dialog.reject()
                return QDialog.Rejected
            return QDialog.Accepted

        with patch.object(UI.ClubDialog, "exec", visit):
            page.edit()
        self.assertEqual(visits, ["North A", "North B", "North original", "North C"])
        self.assertEqual(self.league["club_names"][0], "Edited A")
        self.assertEqual(self.league["club_names"][4], "North C")
        self.assertEqual(self.project.edits("clubs")["102"],
                         dict(baseline["edits"]["clubs"]["102"], coach="New original coach"))
        self.assertTrue(self.project.undo())
        self.assertEqual(self.project.edits("clubs")["102"], baseline["edits"]["clubs"]["102"])
        self.assertTrue(self.project.undo())
        self.assertEqual(self.project.recipe, baseline)
        self.assertFalse(self.project.can_undo())

    def test_original_list_navigation_and_noop_drafts(self):
        page = self.original_page()
        page.club_search.setText("North")
        page.select_club(103)
        self.project._forget()
        baseline = deepcopy(self.project.recipe)
        visits = []

        def visit(dialog):
            visits.append(dialog.context["team_id"])
            self.assertIsNone(dialog.formation)
            if len(visits) == 1:
                self.assertFalse(dialog.next_button.isEnabled())
                self.assertTrue(dialog.previous_button.isEnabled())
                dialog.previous_button.click()
            else:
                self.assertFalse(dialog.previous_button.isEnabled())
                dialog.ok()
            return QDialog.Accepted

        with patch.object(UI.ClubDialog, "exec", visit):
            page.edit_club()
        self.assertEqual(visits, [103, 102])
        self.assertEqual(self.project.recipe, baseline)
        self.assertFalse(self.project.can_undo())

    def test_editor_layout_and_dynamic_previews(self):
        first = default_places()
        other = [(p, r, max(0, d - 1), w) for p, r, d, w in first]
        formations = [{"label": "4-4-2", "clubs": 2, "places": first},
                      {"label": "4-3-3", "clubs": 1, "places": other}]
        self.addCleanup(i18n.set_language, "en")
        for language in ("en", "es", "fr", "hr", "pt"):
            i18n.set_language(language)
            dialog = UI.ClubDialog(None, "Test Club", "ABC", None, coach="Coach", portrait="", formation="",
                                   formations=formations, league_formation="4-4-2", stadium={}, game_stadium=0,
                                   kits=("plain #332211 #ddeeff #227755", ""))
            dialog.setStyleSheet(theme.qss())
            buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
            dialog.add_buttons(buttons)
            dialog.show()
            for width, height in ((900, 740), (640, 460)):
                with self.subTest(language=language, size=(width, height)):
                    dialog.resize(width, height)
                    qa.processEvents()
                    self.assertEqual((dialog.width(), dialog.height()), (width, height))
                    self.assertEqual(dialog.scroll.horizontalScrollBar().maximum(), 0)
                    self.assertTrue(buttons.button(QDialogButtonBox.Ok).isVisible())
                    if width == 900:
                        self.assertEqual(dialog.manager_layout.direction(), QBoxLayout.LeftToRight)
                        self.assertEqual(dialog.kit_layout.direction(), QBoxLayout.LeftToRight)
            self.assertIn("4-4-2", dialog.formation.combo.currentText())
            self.assertEqual(dialog.formation.pitch.places, first)
            dialog.formation.combo.setCurrentIndex(dialog.formation.combo.findData("4-3-3"))
            self.assertEqual(dialog.formation.pitch.places, other)
            shirt = dialog.kits[0]
            previous = shirt.preview.pixmap().toImage()
            self.assertEqual(shirt.value(), "plain #332211 #ddeeff #227755")
            shirt.set(["#005500", "#0000ff"])
            self.assertNotEqual(shirt.preview.pixmap().toImage(), previous)
            shirt.clear.click()
            self.assertEqual(shirt.value(), "")
            if language == "en":
                with TemporaryDirectory() as tmp:
                    crest = str(Path(tmp) / "crest.png")
                    image = QImage(32, 32, QImage.Format_RGB32)
                    image.fill(Qt.green)
                    image.save(crest)
                    with patch.object(UI.QFileDialog, "getOpenFileName", return_value=(crest, "")):
                        dialog.crest.pick()
                    self.assertFalse(dialog.header_crest.pixmap().isNull())
                    dialog.crest.clear()
                    self.assertEqual(dialog.header_crest.text(), "Crest")
            dialog.close()


if __name__ == "__main__":
    unittest.main()
