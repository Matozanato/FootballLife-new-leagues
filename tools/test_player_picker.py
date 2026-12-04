"""Offline transfer, signing, and national call-up dialog regressions."""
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
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialog

from modstudio import i18n, theme
from modstudio.pages import playerpick as UI, players as PP
from modstudio.pages.playerpick_data import player_catalog, player_source
from modstudio.pages.players_workspace import position_colour, rating_colour
from modstudio.pickers import ClubChoice
from modstudio.project import Project

qa = QApplication.instance() or QApplication([])


def immediate(job, ready, _failed):
    ready(job(None))


def player(pid, name, age, rating, country, clubs, position="CF"):
    return {"player": str(pid), "name": name, "Age": str(age), "rating": rating, "Nationality": str(country),
            "Registered Position": position, "clubs": clubs, "order": "0", "shirt": "7", "Stronger Foot": "Right"}


class PickerTests(unittest.TestCase):
    def setUp(self):
        p = self.project = Project(None)
        p.base = "fixture-tables"
        p.countries = ["England", "Republic of Korea"]
        p.game_cl = {101: ("United", "UNI"), 202: ("United", "UTD"), 203: ("Other Club", "OTH"),
                     204: ("Unavailable", "UNA"), 900: ("England", "ENG"), 901: ("Korea", "KOR")}
        p.game_lgs = [(7, 70, "First Division", [101]), (8, 80, "Second Division", [202])]
        p.game_other = [203]
        p.game_nat = [900, 901]
        p.recipe["leagues"] = [{"name": "World League", "country": "England", "clubs": 2,
                                "club_names": ["Town", "Occupied"], "game_clubs": [{"at": 1, "id": 202}]}]
        records = [
            player(9, "Alex Same", 22, 78, 1, [101]), player(10, "Alex Same", 31, 94, 1, [202, 900]),
            player(11, "No club but called up", 24, 65, 1, [900], "CB"),
            player(12, "Free agent", 30, 71, 2, [], "GK"),
            player(13, "Pending move", 25, 81, 1, [101], "RB"),
            player(14, "Pending release", 19, 68, 1, [101], "CF"),
            player(15, "Pending call-up", 27, 77, 1, [101], "CB"),
        ]
        self.records = records
        by_id = {int(r["player"]): r for r in records}
        p.squads = lambda: SimpleNamespace(summary=lambda: self.records, proto=lambda: [player(0, "", 23, 72, 1, [])],
                                           squad=lambda tid: [dict(r) for r in records if tid in r["clubs"]],
                                           row=lambda pid: dict(by_id[pid]),
                                           clubs_of={pid: r["clubs"] for pid, r in by_id.items()}, index=by_id)
        p.recipe["players"] = {"101": {"remove": ["14"]},
                               "World League/0": {"join": ["13"], "edits": {"0": {"name": "World player", "id": "80020"}}},
                               "900": {"join": ["15"]}}
        self.app = SimpleNamespace(project=p, game=SimpleNamespace(ok=lambda: False, folder=""), settings={}, pages={},
                                   page=lambda _: None, say=lambda *_: None, open_page=lambda _: None)
        patcher = patch.object(PP.B, "country_ids", return_value=[("England", 1), ("Republic of Korea", 2)])
        patcher.start()
        self.addCleanup(patcher.stop)

    def dialog(self, *, national=False, skip=()):
        with patch.object(UI, "run_job", side_effect=immediate):
            d = UI.PickPlayers(None, self.project, "Call up players..." if national else "Sign players...",
                               1 if national else None, skip, national=national)
        self.addCleanup(d.close)
        d.resize(850, 590)
        d.show()
        qa.processEvents()
        return d

    @staticmethod
    def visible(d):
        return [player.ref for player in d.model.rows]

    @staticmethod
    def select(d, ref, modifier=Qt.NoModifier):
        table = d.tree if hasattr(d, "tree") else d.view
        model = table.model()
        entries = getattr(model, "rows")
        position = next(i for i, entry in enumerate(entries) if getattr(entry, "ref", getattr(entry, "key", None)) == ref)
        index = model.index(position, 0)
        table.scrollTo(index)
        point = table.visualRect(index).center()
        QTest.mouseClick(table.viewport(), Qt.LeftButton, modifier, point)

    def page(self):
        page = PP.Players(self.app)
        page.fill_leagues()
        self.addCleanup(page.close)
        return page

    def test_released_prototype_with_pending_transfer_stays_in_catalog(self):
        own = self.project.players()["World League/0"]
        own["remove"] = ["0"]
        self.project.players()["202"] = {"join": ["World League/0/0"]}
        rows, _countries, _clubs = player_catalog(player_source(self.project))
        moved = next(player for player in rows if player.ref == "World League/0/0")
        self.assertEqual(moved.clubs, ("202",))
        self.assertEqual(moved.player_id, 80020)

    def test_membership_uses_actual_club_and_pending_changes(self):
        before = deepcopy(self.project.recipe)
        rows, _, _ = player_catalog(player_source(self.project))
        got = {entry.ref: entry for entry in rows}
        self.assertEqual(got["13"].clubs, ("World League/0",))
        self.assertIn("Town", got["13"].where)
        self.assertEqual(got["14"].clubs, ())
        self.assertTrue(got["11"].national_team)
        self.assertEqual(got["11"].clubs, ())
        self.assertTrue(got["15"].national_team)
        self.assertEqual(got["World League/0/0"].player_id, 80020)
        self.assertNotIn("World League/1/0", got)
        self.assertEqual(self.project.recipe, before)

    def test_all_filters_use_known_ids_and_reset(self):
        d = self.dialog()
        self.assertIsNone(d.nat.currentData())
        self.assertTrue(d.nat.itemIcon(d.nat.currentIndex()).isNull())
        d.nat.showPopup()
        self.assertIsNone(d.nat.panel.matches[0].key)
        d.nat.panel.search.setText("south korea")
        self.assertEqual([choice.key for choice in d.nat.panel.matches], [2])
        d.nat.panel.choose_current()
        d.fill()
        self.assertEqual(self.visible(d), ["12"])
        d.reset.click()
        self.assertIsNone(d.nat.currentData())
        d.club.setCurrentIndex(d.club.findData("World League/0"))
        d.fill()
        self.assertCountEqual(self.visible(d), ["13", "World League/0/0"])
        d.minimum_age.setValue(24)
        d.maximum_age.setValue(26)
        d.minimum_rating.setValue(80)
        d.maximum_rating.setValue(85)
        d.position.setCurrentIndex(d.position.findData("RB"))
        d.fill()
        self.assertEqual(self.visible(d), ["13"])
        d.maximum_rating.setValue(80)
        d.fill()
        self.assertEqual(self.visible(d), [])
        d.reset.click()
        d.name.setText("#80020")
        self.assertTrue(d.filter_timer.isActive())
        QTest.qWait(210)
        self.assertEqual(self.visible(d), ["World League/0/0"])
        self.assertEqual(d.model.data(d.model.index(0, 6)), 80020)
        d.reset.click()
        d.free_agents.setChecked(True)
        d.fill()
        self.assertCountEqual(self.visible(d), ["11", "12", "14"])

    def test_duplicate_names_selection_review_and_numeric_sort(self):
        d = self.dialog()
        d.name.setText("Alex Same")
        d.fill()
        d.tree.sortByColumn(6, Qt.AscendingOrder)
        self.assertEqual(self.visible(d), ["9", "10"])
        d.tree.sortByColumn(2, Qt.DescendingOrder)
        self.assertEqual(self.visible(d), ["10", "9"])
        d.tree.sortByColumn(3, Qt.AscendingOrder)
        self.assertEqual(self.visible(d), ["9", "10"])
        self.select(d, "9")
        self.select(d, "10", Qt.ControlModifier)
        self.assertEqual(d.picked(), ["9", "10"])
        d.name.setText("#13")
        d.fill()
        self.assertEqual(d.picked(), ["9", "10"])
        d.name.setFocus()
        QTest.keyClick(d.name, Qt.Key_Return)
        self.assertTrue(d.isVisible())
        self.select(d, "13")
        d.review.setChecked(True)
        self.assertCountEqual(self.visible(d), ["9", "10", "13"])
        self.select(d, "10")
        d.unpick.click()
        self.assertEqual(d.picked(), ["9", "13"])
        self.assertEqual(d.confirm.text(), "Sign players (2)")
        d.review.setChecked(False)
        self.assertEqual(d.picked(), ["9", "13"])
        self.assertIn("13", [i.data(Qt.UserRole) for i in d.tree.selectionModel().selectedRows()])
        self.assertEqual(d.model.data(d.model.index(0, 1), Qt.ForegroundRole).color().name().upper(),
                         position_colour("RB"))
        self.assertEqual(d.model.data(d.model.index(0, 3), Qt.ForegroundRole).color().name().upper(),
                         rating_colour(81))

    def test_shift_selection_and_pagination_on_large_database(self):
        total = 60000
        self.records = [player(n + 1000, "Player %05d" % n, 25, 72, 1, []) for n in range(total)]
        d = self.dialog()
        self.assertEqual(len(d.hits), total + 1)  # One added player is also eligible.
        self.assertEqual(d.model.rowCount(), UI.PAGE_SIZE)
        self.assertIsInstance(d.model.rows[0].player_id, int)
        self.assertTrue(d.more.isVisible())
        d.tree.sortByColumn(6, Qt.AscendingOrder)
        self.select(d, "1000")
        self.select(d, "1002", Qt.ShiftModifier)
        self.assertEqual(d.picked(), ["1000", "1001", "1002"])
        d.more.click()
        self.assertEqual(d.model.rowCount(), UI.PAGE_SIZE * 2)
        self.select(d, "1400", Qt.ControlModifier)
        d.name.setText("#60999")
        d.fill()
        self.assertEqual(self.visible(d), ["60999"])
        self.assertEqual(d.picked(), ["1000", "1001", "1002", "1400"])

    def test_callup_nationality_removals_and_confirmation(self):
        d = self.dialog(national=True, skip=["9"])
        self.assertEqual(d.nat.currentData(), 1)
        # mato 30.11.2026 (as 0.4.1): the team's country first, but any other one can be picked
        self.assertTrue(d.nat.isEnabled())
        self.assertTrue(d.free.isVisible())
        self.assertNotIn("12", self.visible(d))
        self.assertNotIn("9", self.visible(d))
        d.nat.setCurrentIndex(d.nat.findData(2))
        d.fill()
        self.assertIn("12", self.visible(d))
        d.nat.setCurrentIndex(d.nat.findData(None))
        d.fill()
        self.assertIn("12", self.visible(d))
        d.nat.setCurrentIndex(d.nat.findData(1))
        d.fill()
        self.assertNotIn("12", self.visible(d))
        d.free.setChecked(True)
        d.fill()
        self.assertNotIn("11", self.visible(d))
        self.assertNotIn("15", self.visible(d))
        d.reset.click()
        self.assertEqual(d.nat.currentData(), 1)
        self.select(d, "13")
        self.assertEqual(d.confirm.text(), "Call up players (1)")

        page = self.page()
        from modstudio.project import NATIONAL
        page.select_club("900", ("game", NATIONAL))
        self.project._forget()

        def choose(callup):
            self.assertTrue(callup.national)
            self.assertEqual(callup.country, 1)
            self.assertNotIn("12", self.visible(callup))
            callup.tree.selectRow(self.visible(callup).index("13"))
            callup.accept()
            return callup.result()

        with (
            patch.object(UI, "run_job", side_effect=immediate),
            patch.object(UI.PickPlayers, "exec", choose),
            patch.object(PP.P, "teams", return_value={900: (True, 1)}),
        ):
            page.sign_players()
        self.assertIn("13", self.project.players()["900"]["join"])
        self.assertIn("13", self.project.players()["World League/0"]["join"])

    def test_signing_moves_previous_club_joins_without_touching_callups(self):
        page = self.page()
        page.select_club("202", ("game", 8))
        self.project.players()["900"]["join"].append("13")

        def choose(signing):
            self.assertFalse(signing.national)
            self.assertNotIn("10", self.visible(signing))
            model = signing.tree.selectionModel()
            from PySide6.QtCore import QItemSelectionModel
            for ref in ("12", "13"):
                index = signing.model.index(self.visible(signing).index(ref), 0)
                model.select(index, QItemSelectionModel.Select | QItemSelectionModel.Rows)
            signing.accept()
            return signing.result()

        with (
            patch.object(UI, "run_job", side_effect=immediate),
            patch.object(UI.PickPlayers, "exec", choose),
        ):
            page.sign_players()
        self.assertEqual(self.project.players()["202"]["join"], ["12", "13"])
        self.assertNotIn("join", self.project.players()["World League/0"])
        self.assertIn("13", self.project.players()["900"]["join"])

    def test_transfer_requires_a_destination_and_resolves_equal_names(self):
        page = self.page()
        clubs = [ClubChoice("101", "United", "UNI", 101, True, "England", "First Division"),
                 ClubChoice("202", "United", "UTD", 202, True, "France", "Second Division"),
                 ClubChoice("World League/0", "Town", "TWN", 80001, False, "England", "World League")]
        with TemporaryDirectory() as tmp:
            crest = str(Path(tmp) / "crest.png")
            image = QImage(32, 32, QImage.Format_RGB32)
            image.fill(Qt.blue)
            self.assertTrue(image.save(crest))
            self.project.edits("clubs")["101"] = {"crest": crest}
            self.project.edits("clubs")["202"] = {"crest": crest}
            d = UI.PickClub(page, {"name": "Alex Same", "position": "CF", "age": 22, "rating": 78, "id": "9"},
                            clubs[0], clubs)
            self.addCleanup(d.close)
            d.show()
            qa.processEvents()
            self.assertFalse(d.confirm.isEnabled())
            self.assertEqual(d.player_name.text(), "Alex Same")
            for field in ("CF", "22", "78", "9"):
                self.assertIn(field, d.player_details.text())
            self.assertFalse(d.source_picture.pixmap().isNull())
            self.assertNotIn("101", [choice.key for choice in d.panel.model.rows])
            for query in ("#202", "UTD", "France", "Second Division"):
                d.panel.search.setText(query)
                self.assertEqual([choice.key for choice in d.panel.model.rows], ["202"])
            d.panel.search.clear()
            d.panel.country.setText("fran")
            d.panel.league.setText("second")
            self.select(d.panel, "202")
            self.assertTrue(d.confirm.isEnabled())
            self.assertFalse(d.target_picture.pixmap().isNull())
            self.assertIn("Second Division", d.target_text.text())
            d.panel.league.setText("first")
            self.assertFalse(d.confirm.isEnabled())
            d.panel.league.setText("second")
            self.select(d.panel, "202")
            d.confirm.click()
            self.assertEqual(d.choice.key, "202")

    def test_transfer_keeps_references_and_can_cancel_a_pending_move(self):
        page = self.page()
        page.select_club("101", ("game", 7))
        original = next(page.tree.topLevelItem(i) for i in range(page.tree.topLevelItemCount())
                        if page.tree.topLevelItem(i).data(0, Qt.UserRole) == "9")
        page.tree.setCurrentItem(original)
        entries = {choice.key: choice for choice in page.transfer_destinations()}
        self.assertEqual(set(entries), {"World League/0", "202", "203"})
        self.assertEqual(entries["202"].league, "World League")
        self.project.players()["900"]["join"].append("9")

        def accept(club):
            def pick(dialog):
                row = next(i for i, choice in enumerate(dialog.panel.model.rows) if choice.key == club)
                dialog.panel.view.selectRow(row)
                dialog.confirm.click()
                return QDialog.Accepted
            return pick

        with patch.object(UI.PickClub, "exec", accept("World League/0")):
            page.transfer()
        self.assertIn("9", self.project.players()["World League/0"]["join"])
        self.assertIn("9", self.project.players()["900"]["join"])
        page.select_club("World League/0", ("new", "World League"))
        page.tree.setCurrentItem(next(page.tree.topLevelItem(i) for i in range(page.tree.topLevelItemCount())
                                     if page.tree.topLevelItem(i).data(0, Qt.UserRole) == "9"))
        with patch.object(UI.PickClub, "exec", accept("101")):
            page.transfer()
        self.assertNotIn("9", self.project.players()["World League/0"]["join"])
        self.assertIn("9", self.project.players()["900"]["join"])

    def test_transfer_shows_pending_source_when_opened_from_a_leaving_row(self):
        page = self.page()
        page.select_club("101", ("game", 7))
        page.tree.setCurrentItem(next(page.tree.topLevelItem(i) for i in range(page.tree.topLevelItemCount())
                                     if page.tree.topLevelItem(i).data(0, Qt.UserRole) == "13"))

        def cancel(dialog):
            self.assertEqual(dialog.current.key, "World League/0")
            self.assertNotIn("World League/0", [choice.key for choice in dialog.panel.model.rows])
            self.assertIn("Town", dialog.source_text.text())
            return QDialog.Rejected

        before = deepcopy(self.project.recipe)
        with patch.object(UI.PickClub, "exec", cancel):
            page.transfer()
        self.assertEqual(self.project.recipe, before)

    def test_localized_dialog_layouts_at_two_sizes(self):
        self.addCleanup(i18n.set_language, "en")
        page = self.page()
        clubs = [ClubChoice("101", "United", "UNI", 101, True, "England", "First Division"),
                 ClubChoice("202", "Town", "TWN", 202, True, "France", "Second Division")]
        for lang in ("en", "es", "fr", "hr", "pt"):
            i18n.set_language(lang)
            sign = self.dialog(national=True)
            transfer = UI.PickClub(page, {"name": "Alex Same", "position": "CF", "age": 22, "rating": 78},
                                   clubs[0], clubs)
            self.addCleanup(transfer.close)
            for dialog, table in ((sign, sign.tree), (transfer, transfer.panel.view)):
                dialog.setStyleSheet(theme.qss())
                dialog.show()
                for width, height in ((720, 500), (1000, 690)):
                    with self.subTest(language=lang, dialog=type(dialog).__name__, size=(width, height)):
                        dialog.resize(width, height)
                        qa.processEvents()
                        self.assertEqual((dialog.width(), dialog.height()), (width, height))
                        self.assertTrue(dialog.confirm.isVisible())
                        if width == 1000:
                            self.assertEqual(table.horizontalScrollBar().maximum(), 0)
                dialog.close()


if __name__ == "__main__":
    unittest.main()
