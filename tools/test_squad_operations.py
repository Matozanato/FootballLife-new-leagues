"""Offline regressions for the Players squad actions and their recipe transactions."""
from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QMenu

from tools import test_player_picker as fixtures
from modstudio.pages import playerpick, players
from modstudio.pages.player_bulk import ATTRIBUTE_GROUPS


class SquadOperationTests(TestCase):
    def setUp(self):
        self.fixture = fixtures.PickerTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.project = self.fixture.project
        self.page = self.fixture.page()
        self.page.select_club("101", ("game", 7))

    def select(self, *keys):
        self.page.tree.restore_selection(set(keys))
        self.page.selection_changed()
        self.assertEqual(self.page.selected_refs, set(keys))

    def snapshot(self):
        self.project._forget()
        return deepcopy(self.project.recipe)

    @staticmethod
    def accept_destination(destination, *, count=1):
        def accept(dialog):
            rows = dialog.panel.model.rows
            if count > 1:
                assert dialog.confirm.text() == "Transfer %d players" % count
            at = next(index for index, choice in enumerate(rows) if choice.key == destination)
            dialog.panel.view.selectRow(at)
            assert dialog.confirm.isEnabled(), dialog.validation.text()
            dialog.confirm.click()
            return QDialog.Accepted
        return accept

    def test_copy_across_leagues_uses_snapshot_and_preserves_destination_identity(self):
        source = self.project.players()["101"].setdefault("edits", {}).setdefault("9", {})
        source.update({"Speed": "86", "Captaincy": "1", "Age": "32", "Playing Style": "5",
                       "Nationality": "2", "name": "Source"})
        destinations = self.project.players()["World League/0"]["edits"]
        destinations["0"].update({"shirt": "12", "order": "3", "Nationality": "1",
                                   "face": "", "portrait": ""})
        self.page.fill_squad()
        self.select("9")
        self.page.copy_attributes()
        source["Speed"] = "91"
        source["Captaincy"] = "0"
        self.page.select_club("World League/0", ("new", "World League"))
        self.select("0", "13")
        self.page.squad_search.setText("World player")
        before = self.snapshot()
        groups = ["Abilities", "Skills", "Playing style", "Physical information"]
        with patch.object(players, "attribute_groups", return_value=groups) as choose, patch.object(
                players, "bulk_preview", return_value=True) as preview, patch.object(
                self.project, "_autosave_soon") as autosave:
            self.page.paste_attributes()
            autosave.assert_called_once()
        self.assertIn("Source", choose.call_args.args[1])
        self.assertEqual(choose.call_args.args[2], 2)
        self.assertIn("Skills", preview.call_args.kwargs["summary"])
        self.assertEqual(sum(player.hidden for player in preview.call_args.args[1]), 1)
        edits = self.project.players()["World League/0"]["edits"]
        for key in ("0", "13"):
            self.assertEqual(edits[key]["Speed"], "86")
            self.assertEqual(edits[key]["Captaincy"], "1")
            self.assertEqual(edits[key]["Age"], "32")
            self.assertEqual(edits[key]["Playing Style"], "5")
        for field in ("name", "id", "shirt", "order", "Nationality", "face", "portrait"):
            self.assertEqual(edits["0"][field], before["players"]["World League/0"]["edits"]["0"][field])
        self.assertEqual(self.project.players()["World League/0"]["join"], ["13"])
        self.assertEqual(len(self.project._undo), 1)
        self.assertTrue(self.project.undo())
        self.assertEqual(self.project.recipe, before)

    def test_positions_paste_keeps_other_groups_and_handles_keeper_switch(self):
        source = self.project.players()["101"].setdefault("edits", {}).setdefault("9", {})
        source.update({"Registered Position": "GK", "GK": "2", "LWF": "1"})
        raw_destination = next(row for row in self.fixture.records if row["player"] == "10")
        raw_destination["LWF"] = "1"
        self.page.fill_squad()
        self.select("9")
        self.page.copy_attributes()
        self.page.select_club("202", ("new", "World League"))
        self.select("10")
        self.snapshot()
        with patch.object(players, "attribute_groups", return_value=["Positions"]), patch.object(
                players, "bulk_preview", return_value=True):
            self.page.paste_attributes()
        edit = self.project.players()["202"]["edits"]["10"]
        self.assertEqual(edit["Registered Position"], "GK")
        self.assertEqual(edit["GK"], "2")
        self.assertEqual(edit["LWF"], "1")
        self.assertTrue(set(edit) <= set(ATTRIBUTE_GROUPS["Positions"]))

    def test_copy_clears_when_world_changes_and_noop_paste_does_not_save(self):
        self.select("9")
        self.page.copy_attributes()
        before = self.snapshot()
        with patch.object(players, "attribute_groups", return_value=["Abilities"]), patch.object(
                players, "bulk_preview", return_value=True), patch.object(self.project, "_autosave_soon") as autosave:
            self.page.paste_attributes()
            autosave.assert_not_called()
        self.assertEqual(self.project.recipe, before)
        self.assertFalse(self.project.can_undo())
        self.project.recipe = deepcopy(self.project.recipe)
        self.project.changed.emit()
        self.assertIsNone(self.page.copied_attributes())

    def test_bulk_transfer_carries_pending_edits_and_preserves_national_callups(self):
        self.project.players()["World League/0"]["edits"]["13"] = {"Age": "34", "Speed": "91", "portrait": "keep.png"}
        self.project.players()["900"]["join"].append("9")
        self.project.players()["101"].setdefault("edits", {})["13"] = {"name": "Home identity"}
        self.page.fill_squad()
        self.select("9", "13")
        before = self.snapshot()
        with patch.object(playerpick.PickClub, "exec", self.accept_destination("202", count=2)), patch.object(
                self.project, "_autosave_soon") as autosave:
            self.page.transfer()
            autosave.assert_called_once()
        changes = self.project.players()
        self.assertEqual(set(changes["202"]["join"]), {"9", "13"})
        self.assertEqual(changes["202"]["edits"]["13"], {"Age": "34", "Speed": "91", "portrait": "keep.png"})
        self.assertNotIn("13", changes["World League/0"].get("edits", {}))
        self.assertEqual(changes["101"]["edits"]["13"]["name"], "Home identity")
        self.assertIn("9", changes["900"]["join"])
        self.assertEqual(len(self.project._undo), 1)
        self.assertTrue(self.project.undo())
        self.assertEqual(self.project.recipe, before)

    def test_bulk_transfer_ineligible_player_destination_and_stale_selection_are_atomic(self):
        self.project.players()["101"]["add"] = [{"like": "9", "name": "Copy"}]
        self.page.fill_squad()
        self.select("9", "+0")
        before = self.snapshot()
        with patch.object(players, "review_roster") as review, patch.object(playerpick.PickClub, "exec") as dialog:
            self.page.transfer()
            dialog.assert_not_called()
            self.assertIn("added here", next(status for p, status in review.call_args.args[2] if p.key == "+0"))
        self.select("9", "13")

        def blocked(dialog):
            choices = {entry.key: entry for entry in dialog.panel.model.rows}
            self.assertNotIn("101", choices)
            row = dialog.panel.model.rows.index(choices["World League/0"])
            dialog.panel.view.selectRow(row)
            self.assertFalse(dialog.confirm.isEnabled())
            self.assertIn("Pending move", dialog.validation.text())
            dialog.choose(choices["World League/0"])
            self.assertIsNone(dialog.choice)
            return QDialog.Rejected

        with patch.object(playerpick.PickClub, "exec", blocked):
            self.page.transfer()

        def stale(dialog):
            dialog.choice = next(choice for choice in dialog.panel.model.rows if choice.key == "202")
            self.select("9")
            return QDialog.Accepted

        with patch.object(playerpick.PickClub, "exec", stale), patch.object(self.project, "_autosave_soon") as autosave:
            self.page.transfer()
            autosave.assert_not_called()
        self.assertEqual(self.project.recipe, before)
        self.assertFalse(self.project.can_undo())

    def test_destination_capacity_blocks_entire_transfer(self):
        self.select("9", "15")
        before = self.snapshot()

        def blocked(dialog):
            target = next(i for i, entry in enumerate(dialog.panel.model.rows) if entry.key == "202")
            dialog.panel.view.selectRow(target)
            self.assertFalse(dialog.confirm.isEnabled())
            self.assertIn("maximum is 2", dialog.validation.text())
            return QDialog.Rejected

        with patch.object(players.P, "CLUB_MAX", 2), patch.object(playerpick.PickClub, "exec", blocked):
            self.page.transfer()
        self.assertEqual(self.project.recipe, before)
        self.assertFalse(self.project.can_undo())

    def test_context_menu_and_shared_hints_follow_selection(self):
        self.page.resize(1120, 625)
        self.page.show()
        fixtures.qa.processEvents()
        self.select("9")
        self.page.copy_attributes()
        self.select("9", "15")
        current = next(item for item in self.page.tree.items() if item.data(0, Qt.UserRole) == "9")
        self.page.copy_player_id(self.page.tree.visualItemRect(current).center())
        menu = self.page.tree.findChild(QMenu)
        self.assertIsNotNone(menu)
        actions = {action.text(): action for action in menu.actions() if not action.isSeparator()}
        self.assertFalse(actions["Copy attributes"].isEnabled())
        for caption in ("Paste attributes", "Bulk edit", "Transfer to...", "Remove from club"):
            self.assertTrue(actions[caption].isEnabled(), caption)
        menu.close()
        self.assertTrue(self.page.selection_hint.isVisible())
        self.assertIn("Ctrl+A", self.page.selection_hint.text())
        self.assertTrue(self.page.selection_controls.isVisible())
        self.assertEqual(self.page.find.text(), "Find a club in the world...")
        for tab in range(self.page.tabs.count()):
            self.page.tabs.setCurrentIndex(tab)
            self.assertTrue(self.page.change_legend.isVisible())

    def test_bulk_remove_mixed_legacy_actions_and_hidden_players(self):
        self.project.players()["101"]["add"] = [{"like": "9", "name": "Unbuilt copy", "id": "80060"}]
        self.page.fill_squad()
        self.select("9", "+0", "13", "14")
        self.page.squad_search.setText("#9")
        before = self.snapshot()
        with patch.object(players, "review_roster", return_value=False) as confirm:
            self.page.remove_player()
        effects = {player.key: (player.hidden, message) for player, message in confirm.call_args.args[2]}
        self.assertEqual(effects["13"], (True, "Cancel transfer"))
        self.assertEqual(effects["+0"], (True, "Cancel added player"))
        self.assertEqual(effects["14"], (True, "Restore to squad"))
        self.assertEqual(self.project.recipe, before)
        with patch.object(players, "review_roster", return_value=True), patch.object(
                self.project, "_autosave_soon") as autosave:
            self.page.remove_player()
            autosave.assert_called_once()
        self.assertEqual(self.project.players()["101"], {"remove": ["9"]})
        self.assertNotIn("join", self.project.players()["World League/0"])
        self.assertEqual(self.project.players()["World League/0"]["edits"]["0"]["id"], "80020")
        self.assertIn(9, self.project.squads().index)
        self.assertTrue(self.project.undo())
        self.assertEqual(self.project.recipe, before)

    def test_national_bulk_remove_cancels_callups_without_releasing_club_players(self):
        self.page.select_club("900", ("game", -2))
        self.select("11", "15")
        self.assertFalse(self.page.b_transfer.isEnabled())
        before = self.snapshot()
        with patch.object(players, "review_roster", return_value=True):
            self.page.remove_player()
        self.assertEqual(self.project.players()["900"], {"remove": ["11"]})
        self.assertEqual(self.project.players()["101"], before["players"]["101"])
        self.assertTrue(self.project.undo())
        self.assertEqual(self.project.recipe, before)

    def test_scoped_squad_commit_refreshes_once_and_undo_has_no_bookkeeping_step(self):
        self.project.recipe["edits"] = {}
        before = self.snapshot()
        self.page.show()
        self.page.fill_leagues()
        self.assertEqual(self.project.recipe, before)
        with patch.object(self.page, "fill_squad", wraps=self.page.fill_squad) as refresh, patch.object(
                self.page, "fill_leagues", side_effect=AssertionError("unnecessary picker refresh")):
            self.assertTrue(self.page.commit_squad_updates({"101": {"remove": ["9", "14"]}}))
            refresh.assert_called_once()
        self.assertTrue(self.project.undo())
        self.assertEqual(self.project.recipe, before)
        self.assertFalse(self.project.can_undo())
        self.assertTrue(self.project.redo())
        self.assertEqual(self.project.players()["101"]["remove"], ["9", "14"])

    def test_undo_does_not_retarget_a_copy_selected_after_removal(self):
        self.project.players()["101"]["add"] = [{"like": "9", "name": "First copy"},
                                                 {"like": "9", "name": "Second copy"}]
        self.page.fill_squad()
        before = self.snapshot()
        self.select("+0")
        self.page.remove_player()
        self.select("+0")
        self.assertEqual(self.page.ed["name"].text(), "Second copy")
        self.page.ed["name"].insert(" pending")
        self.assertTrue(self.project.undo())
        self.page.fill_squad()
        self.assertNotIn("+0", self.page.selected_refs)
        self.assertEqual(self.project.recipe, before)

    def test_incoming_player_basics_uses_the_pinned_source_id_before_build(self):
        self.project.players().setdefault("203", {})["join"] = ["World League/0/0"]
        self.page.select_club("203", ("game", -3))
        self.select("World League/0/0")
        self.assertTrue(self.page.ed["id"].isReadOnly())
        self.assertEqual(self.page.ed["id"].text(), "80020")
        self.assertTrue(self.page.copy_basics_id.isEnabled())

    def test_minimum_new_squad_blocks_entire_removal(self):
        self.page.select_club("World League/0", ("new", "World League"))
        self.select("0", "13")
        before = self.snapshot()
        with patch.object(players, "review_roster", return_value=True) as confirm:
            self.page.remove_player()
        self.assertIn("at least", confirm.call_args.kwargs["problem"])
        self.assertEqual(self.project.recipe, before)
        self.assertFalse(self.project.can_undo())
