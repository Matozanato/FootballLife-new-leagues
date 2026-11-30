"""Offline formation selector tests using the same tactics-row order as the game."""
from unittest import TestCase
from unittest.mock import patch

from PySide6.QtWidgets import QWidget
from tools import test_club_editor

import mktactics
from modstudio.pitch import FormationPick, default_places
from modstudio.pages.builder import ClubDialog
from modstudio.project import Project


class FormationPickerTests(TestCase):
    def test_groups_search_and_preserve_numeric_reference(self):
        project = Project(None)
        project.base = "fixture"
        project.game_cl = {245: ("Donor City", "DC")}
        first = default_places()
        actual = [(p, role, depth + 2, width) for p, role, depth, width in first]
        catalog = [
            {"label": "4-2-3-1 (Town)", "name": "4-2-3-1", "places": first, "clubs": 20},
            {"label": "4-2-3-1 (United)", "name": "4-2-3-1", "places": actual, "clubs": 9},
        ]
        rows = [(1001, 245, b""), (1002, 245, b"")]
        tables = {1001: [actual, [], []], 1002: [first, [], []]}
        with patch.object(mktactics, "read", return_value=(rows, tables, None)) as read:
            picker = FormationPick(catalog, 245, resolve=project.formation_reference)
            test_club_editor.qa.processEvents()
            self.assertEqual(picker.value(), 245)
            self.assertIn("Donor City", picker.combo.currentText())
            self.assertEqual(picker.pitch.places, actual)
            panel = picker.combo.panel
            panel.search.setText("United")
            group = panel.view.topLevelItem(0)
            self.assertEqual(group.text(0), "4-2-3-1")
            self.assertEqual(group.childCount(), 1)
            self.assertIn("9 clubs", group.child(0).text(0))
            panel.choose_current()
            self.assertEqual(picker.value(), catalog[1]["label"])
            self.assertEqual(picker.combo.popup_size.height(), 320)
            parent = QWidget()
            parent.project = project
            editor = ClubDialog(parent, "Test", "TST", None, formation="", league_formation="245",
                                formations=catalog)
            self.assertIn("Donor City", editor.formation.combo.currentText())
            self.assertEqual(editor.formation.pitch.places, actual)
            self.assertEqual(editor.formation.value(), "")
            read.assert_called_once_with("fixture")
            editor.close()
            picker.close()
            parent.close()

    def test_unresolved_explicit_or_inherited_formation_has_no_pitch(self):
        for current, inherited in (("999", ""), ("", "999")):
            picker = FormationPick([], current, inherited=inherited)
            self.assertEqual(picker.value(), current)
            self.assertTrue(picker.pitch.isHidden())
            self.assertIn("unavailable", picker.note.text())
            picker.close()
