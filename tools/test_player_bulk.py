"""Offline squad multi-selection and atomic player batch editing regressions."""
from copy import deepcopy
from io import BytesIO
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch

from tools import test_players_workspace as fixtures
from PySide6.QtCore import QPoint, QPointF, Qt
from PySide6.QtGui import QWheelEvent
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QDialog, QTreeWidget

import lbplayers as P
import playeredit as E
from modstudio import country_picker, theme
from modstudio.pages import players
from modstudio.pages.player_bulk import bulk_plan
from modstudio.optional_spinbox import OptionalSpinBox

qa = fixtures.qa


class BulkPlayerTests(TestCase):
    def setUp(self):
        self.fixture = fixtures.PlayerWorkspaceTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.project = self.fixture.project

    def select(self, page, *refs):
        page.tree.restore_selection(set(refs))
        page.selection_changed()

    def test_ctrl_shift_select_all_filter_and_sort_by_player_reference(self):
        self.fixture.rows[0]["name"] = self.fixture.rows[2]["name"] = "Same name"
        page = self.fixture.page()
        page.set_workspace_mode(1)
        tree = page.tree
        item = lambda i: fixtures.PlayerWorkspaceTests.item(page, str(i))
        ordered = list(tree.items())
        for row, modifiers in ((ordered[0], Qt.NoModifier), (ordered[3], Qt.ShiftModifier)):
            QTest.mouseClick(tree.viewport(), Qt.LeftButton, modifiers, tree.visualItemRect(row).center())
        self.assertEqual(len(page.selected_refs), 4)
        row = ordered[1]
        QTest.mouseClick(tree.viewport(), Qt.LeftButton, Qt.ControlModifier, tree.visualItemRect(row).center())
        self.assertEqual(len(page.selected_refs), 3)
        self.assertIsNone(page.cur)
        self.assertTrue(page.b_remove.isEnabled())
        self.assertTrue(page.b_transfer.isEnabled())
        self.assertFalse(page.b_up.isEnabled())
        self.assertEqual(page.workspace.currentIndex(), 1)
        self.select(page, "0", "2", "4")
        page.squad_search.setText("Same name")
        self.assertEqual(page.selected_refs, {"0", "2", "4"})
        self.assertIn("1 hidden", page.selection_label.text())
        page.tree.sortByColumn(2, Qt.DescendingOrder)
        self.assertEqual(page.selected_refs, {"0", "2", "4"})
        self.assertTrue(item(4).isHidden())
        with patch.object(QDialog, "exec", lambda dialog: self.review(dialog)):
            page.review_squad_selection()
        self.assertEqual(page.selected_refs, {"0", "2"})
        self.select(page, "0", "2", "4")
        tree.setFocus()
        QTest.keyClick(tree, Qt.Key_A, Qt.ControlModifier)
        self.assertEqual(page.selected_refs, {"0", "2"})
        self.assertEqual(page.workspace.currentIndex(), 1)
        page.squad_search.clear()
        page.cl.following.click()
        self.assertLessEqual(len(page.selected_refs), 1)
        self.assertEqual(page.club, "First league/1")

    @staticmethod
    def review(dialog):
        table = dialog.findChild(QTreeWidget)
        for index in range(table.topLevelItemCount()):
            item = table.topLevelItem(index)
            if item.data(0, Qt.UserRole) == "4":
                item.setCheckState(0, Qt.Unchecked)
        return QDialog.Accepted

    def test_original_copied_joined_players_single_transaction_and_undo(self):
        self.project.players()["91"] = {
            "add": [{"like": "551", "name": "Duplicate", "id": "82000"}],
            "join": ["First league/1/2"],
            "edits": {"550": {"name": "Duplicate", "newlife_id": "unrelated"}},
        }
        page = self.fixture.page()
        page.lg.setCurrentIndex(page.lg.findData(("game", 7)))
        before = deepcopy(self.project.recipe)
        self.project._forget()
        self.select(page, "550", "+0", "First league/1/2")
        page.squad_search.setText("Duplicate")
        page.bulk_button.click()
        editor = page.bulk_editor
        self.assertIsNotNone(editor)
        self.assertEqual(editor.operations(), {})
        self.assertIn("1 hidden", editor.selection.text())
        for key, val in (("Age", 30), ("Height (cm)", 185)):
            field, _ = editor.controls[key]
            editor.active_basics[key].setChecked(True)
            field.lineEdit().setText(str(val))
        skill, _spin = editor.controls["Captaincy"]
        skill.setCurrentIndex(skill.findData("1"))
        self.assertEqual(self.project.recipe, before)
        with patch.object(players, "bulk_preview", return_value=False):
            page.preview_bulk()
        self.assertEqual(self.project.recipe, before)
        self.assertFalse(self.project.can_undo())
        emitted = []
        self.project.changed.connect(lambda: emitted.append(True))
        with patch.object(self.project, "_autosave_soon") as autosave, patch.object(
                players, "bulk_preview", return_value=True) as preview:
            page.preview_bulk()
            autosave.assert_called_once_with()
            plan = preview.call_args.args[1]
            self.assertEqual({row.ref for row in plan}, {"550", "+0", "First league/1/2"})
            self.assertEqual(sum(row.hidden for row in plan), 1)
        self.assertEqual(len(emitted), 1)
        self.assertIsNone(page.bulk_editor)
        changes = self.project.players()["91"]
        self.assertEqual(changes["add"][0]["id"], "82000")
        self.assertEqual(changes["edits"]["550"]["newlife_id"], "unrelated")
        for edit in (changes["add"][0], changes["edits"]["550"], changes["edits"]["First league/1/2"]):
            self.assertEqual((edit["Age"], edit["Height (cm)"], edit["Captaincy"]), ("30", "185", "1"))
        self.assertEqual(len(self.project._undo), 1)
        self.assertTrue(self.project.undo())
        self.assertEqual(self.project.recipe, before)

    def test_invalid_and_noop_do_not_change_world(self):
        page = self.fixture.page()
        self.select(page, "0", "1")
        before = deepcopy(self.project.recipe)
        self.project._forget()
        page.open_bulk()
        with patch.object(players, "bulk_preview", return_value=True):
            page.preview_bulk()
        self.assertEqual(before, self.project.recipe)
        self.assertFalse(self.project.can_undo())
        # Setting GK familiarity to B is invalid for the goalkeeper but valid for the other row.
        combos, _spin = page.bulk_editor.controls["GK"]
        combos.setCurrentIndex(combos.findData("1"))
        with patch.object(players, "bulk_preview", return_value=True) as preview:
            page.preview_bulk()
            plan = {player.ref: player for player in preview.call_args.args[1]}
        self.assertTrue(plan["0"].problems)
        self.assertEqual(plan["1"].values, {"GK": "1"})
        self.assertEqual(before, self.project.recipe)
        self.assertFalse(self.project.can_undo())
        page.close_bulk()
        self.assertEqual(before, self.project.recipe)

    def test_validation_rating_and_clamps(self):
        source = {name: "70" for name, _bit in E.ABILITIES}
        source.update({"Age": "23", "Registered Position": "CF", "CF": "2", "Captaincy": "1",
                       "name": "Keep", "id": "123"})
        targets = [("one", "Same", "123", source, False, False),
                   ("two", "Same", "124", dict(source, Age="24"), False, True)]
        changed = bulk_plan(targets, {"Rating": ("set", 85), "Finishing": ("increase", 59),
                                     "Speed": ("decrease", 59), "Captaincy": ("set", "0"),
                                     "Nationality": ("set", "18"), "CB": ("set", "1")}, {18})
        for row in changed:
            self.assertFalse(row.problems)
            self.assertEqual(row.values["Finishing"], "99")
            self.assertEqual(row.values["Speed"], "40")
            self.assertEqual(row.values["Captaincy"], "0")
            self.assertEqual(row.values["CB"], "1")
            self.assertNotIn("name", row.values)
            self.assertNotIn("id", row.values)
            self.assertTrue(any("Clamped" in detail[3] for detail in row.detail))
        rated = bulk_plan(targets, {"Rating": ("set", 85)}, {18})[0]
        self.assertEqual(P.rating(dict(source, **rated.values)), 85)
        ordered = bulk_plan(targets, {"Finishing": ("increase", 4), "Rating": ("set", 85)}, {18})[0]
        self.assertEqual(int(ordered.values["Finishing"]), int(rated.values["Finishing"]) + 4)
        for key, operation in (("Age", ("set", 90)), ("Captaincy", ("set", 2)),
                               ("Nationality", ("set", 99)), ("CF", ("set", 0)),
                               ("id", ("set", 900)), ("Speed", ("set", 130))):
            with self.subTest(key=key):
                self.assertTrue(bulk_plan(targets, {key: operation}, {18})[0].problems)
        self.assertEqual(source["Finishing"], "70")

    def test_draft_requires_explicit_valid_values_and_preserves_operations(self):
        page = self.fixture.page()
        self.select(page, "0", "1")
        page.open_bulk()
        editor = page.bulk_editor
        age, _ = editor.controls["Age"]
        age.lineEdit().setText("22")
        self.assertEqual(editor.operations(), {})
        age.clear()
        editor.active_basics["Age"].setChecked(True)
        self.assertIsNone(editor.operations())
        self.assertFalse(editor.preview_button.isEnabled())
        self.assertEqual(editor.enabled_basics.text(), "Enabled fields: 1")
        age.lineEdit().setText("90")
        self.assertIn("Age", editor.feedback.text())
        with patch.object(players, "bulk_preview") as preview:
            page.preview_bulk()
        preview.assert_not_called()
        age.lineEdit().setText("23")
        self.assertTrue(editor.preview_button.isEnabled())
        editor.active_basics["Age"].setChecked(False)
        self.assertEqual(editor.operations(), {})
        self.assertEqual(editor.enabled_basics.text(), "Enabled fields: 0")

        cb, _ = editor.controls["CB"]
        for val, mark in (("2", "A"), ("1", "B"), ("0", "-"), (None, "")):
            cb.setCurrentIndex(cb.findData(val))
            self.assertEqual(editor.position_pitch.markers[E.POSITIONS.index("CB")], mark)
            self.assertEqual(editor.operations(), {"CB": ("set", val)} if val is not None else {})
        skill, _ = editor.controls["Captaincy"]
        for val in ("1", "0", None):
            skill.setCurrentIndex(skill.findData(val))
            self.assertEqual(editor.operations(), {"Captaincy": ("set", val)} if val is not None else {})

        mode, amount = editor.controls["Finishing"]
        self.assertTrue(amount.isHidden())
        self.assertTrue(amount.sizePolicy().retainSizeWhenHidden())
        for action, num in (("set", "75"), ("increase", "4"), ("decrease", "8")):
            mode.setCurrentIndex(mode.findData(action))
            self.assertIsNone(editor.operations())
            self.assertFalse(amount.isHidden())
            amount.lineEdit().setText(num)
            self.assertEqual(editor.operations(), {"Finishing": (action, int(num))})
        mode.setCurrentIndex(0)
        self.assertTrue(amount.isHidden())
        self.assertEqual(editor.operations(), {})

    def test_nationality_dropdown_search_keyboard_and_ids(self):
        from PIL import Image

        game = SimpleNamespace(folder="country-picker-test")
        project = SimpleNamespace(app=SimpleNamespace(game=game), base=None, recipe={})
        editor = players.BulkPlayerEditor([(42, "Zulu"), (18, "Chile"), (2, "Austria")],
                                          players.ABILITIES, players.SKILLS, players.POSITION_PLACES, project)
        self.addCleanup(editor.close)
        editor.show()
        editor.set_selection(2, 0)
        editor.active_basics["Nationality"].setChecked(True)
        self.assertIsNone(editor.operations())
        picker = editor.nationality
        icon = BytesIO()
        Image.new("RGB", (20, 12), "red").save(icon, format="PNG")
        with patch.object(country_picker, "run_job", side_effect=lambda _job, ready, _fail: ready({"Chile": icon.getvalue()})):
            picker.showPopup()
            self.assertEqual([entry.name for entry in picker.panel.matches], ["Austria", "Chile", "Zulu"])
            picker.panel.search.setText("L")
            self.assertEqual([entry.key for entry in picker.panel.matches], ["18", "42"])
            qa.processEvents()
            flag = picker.panel.model.index(0, 0).data(Qt.DecorationRole)
            self.assertFalse(flag.isNull())
            picker.panel.search.setText("unknown")
            self.assertFalse(picker.panel.matches)
            picker.panel.search.setText("L")
            QTest.keyClick(picker.panel.search, Qt.Key_Down)
            QTest.keyClick(picker.panel.view, Qt.Key_Up)
            QTest.keyClick(picker.panel.view, Qt.Key_Return)
        self.assertEqual(picker.currentData(), "18")
        self.assertFalse(picker.itemIcon(picker.currentIndex()).isNull())
        self.assertEqual(editor.operations(), {"Nationality": ("set", "18")})
        picker.showPopup()
        picker.panel.search.setText("zulu")
        QTest.keyClick(picker.panel.search, Qt.Key_Escape)
        self.assertEqual(picker.currentData(), "18")

    def test_optional_spinbox_entry_arrows_and_wheel(self):
        spin = OptionalSpinBox(16, 45)
        self.addCleanup(spin.close)
        spin.setStyleSheet(theme.qss())
        spin.resize(66, 32)
        spin.show()
        spin.setFocus()
        qa.processEvents()
        self.assertIsNone(spin.draft_value())
        QTest.keyClicks(spin.lineEdit(), "90")
        self.assertIsNone(spin.draft_value())
        spin.clearFocus()
        self.assertEqual(spin.lineEdit().text(), "90")
        spin.lineEdit().clear()
        spin.setFocus()
        QTest.keyClicks(spin.lineEdit(), "25")
        self.assertEqual(spin.draft_value(), 25)
        QTest.mouseClick(spin, Qt.LeftButton, pos=QPoint(spin.width() - 7, 7))
        self.assertEqual(spin.draft_value(), 26)
        QTest.mouseClick(spin, Qt.LeftButton, pos=QPoint(spin.width() - 7, spin.height() - 7))
        self.assertEqual(spin.draft_value(), 25)
        wheel = QWheelEvent(QPointF(8, 8), QPointF(spin.mapToGlobal(QPoint(8, 8))), QPoint(), QPoint(0, 120),
                            Qt.NoButton, Qt.NoModifier, Qt.NoScrollPhase, False)
        qa.sendEvent(spin, wheel)
        self.assertEqual(spin.draft_value(), 26)

    def test_real_national_call_up_edit_stays_local_to_the_national_squad(self):
        self.project.game_nat = [92]
        self.project.players()["92"] = {"join": ["First league/1/2"]}
        page = self.fixture.page()
        page.select_club("92", ("game", -2))
        self.assertTrue(page.is_national())
        self.select(page, "550", "First league/1/2")
        plan = bulk_plan(page.bulk_targets(), {"Age": ("set", 29)}, set())
        self.assertTrue(page.apply_bulk(plan, deepcopy(page.changes())))
        self.assertEqual(self.project.players()["92"]["edits"]["First league/1/2"]["Age"], "29")
        self.assertNotIn("First league/1", self.project.players())
