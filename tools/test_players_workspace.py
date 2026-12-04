"""Offline Players workspace, filter, edit and layout regressions."""
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QEvent, QPoint, QPointF, Qt, QMimeData, QThreadPool
from PySide6.QtGui import QDropEvent, QFontDatabase, QImage
from PySide6.QtTest import QTest
from time import monotonic, sleep
from PySide6.QtWidgets import QApplication, QMenu, QScrollArea

from modstudio import app as studio, gamecrest, i18n, theme
from modstudio import player_artwork
from modstudio.pages import builder as clubs, players as UI
from modstudio.pages.players_workspace import position_colour, rating_colour
from modstudio.project import Project
import playeredit as E

qa = QApplication.instance() or QApplication([])


class PlayerWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.project = Project(None)
        self.project.recipe["leagues"] = [
            {"name": "First league", "country": "England", "clubs": 2, "club_names": ["Town", "City"]},
            {"name": "Second league", "country": "Chile", "clubs": 1, "club_names": ["Athletic"]},
        ]
        self.project.confeds.update(England=2, Chile=4)
        self.project.game_cl = {91: ("Original club", "ORG"), 92: ("Loose club", "LOO")}
        self.project.game_lgs = [(7, 100, "Original league", [91])]
        self.rows = []
        for i, pos in enumerate(("GK", "CB", "LB", "RB", "DMF", "CMF", "AMF", "LMF", "RMF", "SS", "CF")):
            player = {name: str(60 + i) for name, _ in E.ABILITIES}
            player.update({"player": str(i), "name": "Player %02d" % i, "order": str(i), "shirt": str(i + 1),
                           "Age": str(21 + i), "Stronger Foot": "Right", "Registered Position": pos, pos: "2"})
            self.rows.append(player)
        self.project.squads = lambda: SimpleNamespace(
            proto=lambda: self.rows, squad=lambda _tid: [dict(p, player=str(550 + i)) for i, p in enumerate(self.rows)],
            index={560: 0})
        self.pages = {}
        self.app = SimpleNamespace(project=self.project, game=SimpleNamespace(ok=lambda: False, folder=""),
                                   settings={}, pages=self.pages, page=self.pages.get,
                                   open_page=lambda _: None, say=lambda *_: None)

    def page(self, app=None, width=1120, height=620, *, initial_league=("new", "First league")):
        page = UI.Players(app or self.app)
        self.addCleanup(self.dispose_page, page)
        page.resize(width, height)
        page.show()
        page.fill_leagues()
        if initial_league is not None:
            index = page.lg.findData(initial_league)
            if index >= 0:
                page.lg.setCurrentIndex(index)
        qa.processEvents()
        return page

    def dispose_page(self, page):
        # Closing a standalone test widget only hides it. Destroy its queued
        # timers, then let already submitted artwork jobs finish before the next mock.
        page.close()
        page.deleteLater()
        qa.sendPostedEvents(page, QEvent.DeferredDelete.value)
        self.assertTrue(QThreadPool.globalInstance().waitForDone(5000), "Players fixture jobs did not finish")
        qa.processEvents()

    @staticmethod
    def item(page, key):
        return next(page.tree.topLevelItem(i) for i in range(page.tree.topLevelItemCount())
                    if page.tree.topLevelItem(i).data(0, Qt.UserRole) == key)

    def visible(self, page):
        return [item.data(0, Qt.UserRole) for i in range(page.tree.topLevelItemCount())
                if not (item := page.tree.topLevelItem(i)).isHidden()]

    def test_commits_pending_edits_to_the_correct_player_and_club(self):
        page = self.page()
        page.tree.setCurrentItem(self.item(page, "1"))
        page.ed["name"].insert(" edited")
        page.tree.setCurrentItem(self.item(page, "2"))
        self.assertEqual(page.cur, "2")
        self.assertEqual(self.project.players()["First league/0"]["edits"]["1"]["name"], "Player 01 edited")
        self.assertNotIn("2", self.project.players()["First league/0"]["edits"])
        page.ed["name"].insert(" from formation")
        page.set_workspace_mode(1)
        self.assertEqual(self.project.players()["First league/0"]["edits"]["2"]["name"],
                         "Player 02 from formation")
        page.tree.setCurrentItem(self.item(page, "4"))
        self.assertEqual(page.workspace.currentIndex(), 1)
        page.ed["name"].insert(" before club")
        page.club_id.insert("80000")
        page.cl.following.click()
        self.assertEqual(page.club, "First league/1")
        self.assertEqual(self.project.recipe["leagues"][0]["club_ids"], [80000])
        self.assertEqual(self.project.players()["First league/0"]["edits"]["4"]["name"], "Player 04 before club")
        page.ed["name"].insert(" before league")
        page.lg.setCurrentIndex(page.lg.findData(("new", "Second league")))
        self.assertEqual(page.club, "Second league/0")
        self.assertTrue(any("before league" in edit.get("name", "")
                            for edit in self.project.players()["First league/1"]["edits"].values()))

    def test_filters_preserve_player_identity_and_formation_order(self):
        self.project.players()["First league/0"] = {"edits": {"4": {"id": "80014"}, "9": {"Age": "25"}}}
        page = self.page()
        self.assertEqual(page.tree.columnCount(), 9)
        page.squad_search.setText("#80014")
        self.assertEqual(self.visible(page), ["4"])
        page.squad_search.clear()
        page.position_filter.setCurrentIndex(page.position_filter.findData("SS"))
        page.modified_filter.setChecked(True)
        self.assertEqual(self.visible(page), ["9"])
        page.tree.setCurrentItem(self.item(page, "9"))
        page.set_workspace_mode(1)
        qa.processEvents()
        before = [player[0] for player in page.view() if not player[3]]
        dragged = before.index("9")
        page.tree.dragged_player = "9"
        spot = next((d, w) for place, _r, d, w in page.pitch.places if place == 0)
        data = QMimeData()
        data.setData("application/x-qabstractitemmodeldatalist", b"squad")
        drop = QDropEvent(QPointF(page.pitch._at(*spot)), Qt.MoveAction, data, Qt.LeftButton, Qt.NoModifier)
        page.pitch.dropEvent(drop)
        page.tree.dragged_player = None
        after = [player[0] for player in page.view() if not player[3]]
        self.assertEqual(after[0], "9")
        self.assertEqual(after[dragged], before[0])
        page.pitch.swapped.emit(0, 1)
        self.assertEqual(page.view()[1][0], "9")
        self.assertEqual(page.cur, "9")
        self.assertEqual(self.visible(page), ["9"])
        self.assertEqual(page.workspace.currentIndex(), 1)

    def test_workspace_tabs_counters_and_id_copy_follow_selection(self):
        self.project.players()["First league/0"] = {
            "edits": {"4": {"id": "80014", "Age": "30"}, "7": {"Height (cm)": "182"}},
            "remove": ["4"],
        }
        page = self.page()
        self.assertIn("10 active players", page.club_summary.text())
        self.assertIn("2 modified players", page.foot.text())
        self.assertIn("4 total changes", page.foot.text())
        self.assertFalse(page.copy_club_id.isEnabled())
        page.tree.setCurrentItem(self.item(page, "4"))
        self.assertEqual(page.ed["id"].text(), "80014")
        self.assertNotIn("80014", page.i_sub.text())
        self.assertTrue(page.copy_basics_id.isEnabled())
        page.copy_basics_id.click()
        self.assertEqual(qa.clipboard().text(), "80014")
        for index in (1, 0):
            page.workspace_tabs.repaint()
            tab = page.workspace_tabs.tabRect(index)
            self.assertTrue(page.workspace_tabs.rect().contains(tab))
            QTest.mouseClick(page.workspace_tabs, Qt.LeftButton, pos=tab.center())
            self.assertEqual(page.workspace.currentIndex(), index)
        page.cl.setCurrentIndex(page.cl.findData("First league/1"))
        self.assertIn("11 active players", page.foot.text())
        self.assertIn("0 modified players", page.foot.text())
        self.assertEqual(page.ed["id"].text(), "")
        self.assertEqual(page.ed["id"].placeholderText(), "")
        self.assertFalse(page.copy_basics_id.isEnabled())
        page.lg.setCurrentIndex(page.lg.findData(("game", 7)))
        page.copy_club_id.click()
        self.assertEqual(qa.clipboard().text(), "91")

    def test_basics_shows_numeric_built_id_and_keeps_automatic_id_unpinned(self):
        page = self.page()
        with patch.object(page, "built_ids", return_value={"0": 123456}):
            page.fill_squad()
            field = page.ed["id"]
            self.assertEqual(field.text(), "")
            self.assertEqual(field.placeholderText(), "123456")
            self.assertIn("at the last Build", field.toolTip())
            self.assertNotIn("123456", page.i_sub.text())
            with patch("modstudio.ui.QToolTip.showText") as feedback:
                page.copy_basics_id.click()
                self.assertEqual(qa.clipboard().text(), "123456")
                self.assertEqual(feedback.call_args.args[1], "Copied!")
            field.insert("80022")
            page.ed["Age"].setValue(32)
            self.assertEqual(field.text(), "80022")
            UI.commit_player_fields(page)
            self.assertEqual(page.changes()["edits"]["0"]["id"], "80022")
            field.clear()
            field.setModified(True)
            UI.commit_player_fields(page)
            self.assertEqual(field.text(), "")
            self.assertEqual(field.placeholderText(), "123456")
            self.assertNotIn("id", page.changes()["edits"]["0"])

    def test_all_rating_bands_render_in_editable_spin_text(self):
        saved_style = qa.styleSheet()
        self.addCleanup(qa.setStyleSheet, saved_style)
        qa.setStyleSheet(theme.qss())
        page = self.page()
        page.toggle_editor()
        page.tabs.setCurrentIndex(2)
        spin = page.ed["Acceleration"]
        field = spin.lineEdit()
        for value in (48, 64, 75, 85, 95):
            spin.setValue(value)
            qa.processEvents()
            colour = rating_colour(value).lower()
            self.assertEqual(field.palette().color(field.foregroundRole()).name(), colour)
            frame = field.grab().toImage()
            self.assertTrue(any(frame.pixelColor(x, y).name() == colour
                                for x in range(frame.width()) for y in range(frame.height())))
        self.assertIn(theme.ACCENT, page.lab["Acceleration"].styleSheet())

    def test_editor_keeps_every_field_and_updates_colours_and_header(self):
        page = self.page()
        expected = set(E.FIELDS) | {"name", "id", "shirt", "order", "face", "portrait"}
        self.assertEqual(set(page.ed), expected)
        page.tree.setCurrentItem(self.item(page, "4"))
        page.ed["CF"].setCurrentIndex(1)
        self.assertEqual(page.position_pitch.markers[E.POSITIONS.index("CF")], "B")
        self.assertEqual(page.position_pitch.colours[E.POSITIONS.index("CF")], "#E7BE73")
        page.ed["CF"].setCurrentIndex(2)
        self.assertEqual(page.position_pitch.markers[E.POSITIONS.index("CF")], "A")
        self.assertEqual(page.position_pitch.colours[E.POSITIONS.index("CF")], "#8CC9A3")
        page.ed["Acceleration"].setValue(92)
        self.assertIn(rating_colour(92), page.ed["Acceleration"].styleSheet())
        self.assertEqual(self.item(page, "4").foreground(3).color().name().upper(), position_colour("DMF"))
        self.assertIn("25", page.i_sub.text())
        self.assertIn("Town", page.i_sub.text())
        page.ed["Heading (skill)"].setChecked(True)
        page.ed["Captaincy"].setChecked(True)
        page.selected_skills.setChecked(True)
        self.assertEqual(page.skill_count.text(), "2 selected skills")
        self.assertTrue(page.ed["Double Touch"].isHidden())
        self.assertFalse(page.ed["Captaincy"].isHidden())
        page.ed["Captaincy"].setChecked(False)
        self.assertEqual(page.skill_count.text(), "1 selected skills")
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "portrait.png")
            picture = QImage(30, 30, QImage.Format_RGB32)
            picture.fill(Qt.green)
            self.assertTrue(picture.save(path))
            page.set_portrait(path)
            deadline = monotonic() + 3
            while page.player_portrait.pixmap().isNull() and monotonic() < deadline:
                qa.processEvents()
                sleep(0.01)
            self.assertFalse(page.player_portrait.pixmap().isNull())

    def test_edit_club_keeps_legacy_manager_portrait_and_undo_all_clears_it(self):
        entry = {"coach_portrait": "legacy-photo.png", "edits": {"4": {"name": "Changed"}}}
        self.project.players()["First league/0"] = entry
        page = self.page()
        self.pages["NewClubs"] = clubs.NewClubs(self.app)
        self.addCleanup(self.pages["NewClubs"].close)
        self.assertIsNone(getattr(page, "b_portrait", None))

        def check_dialog(dialog):
            self.assertEqual(dialog.portrait.path, "legacy-photo.png")
            self.assertIs(dialog.parent(), page)
            return False

        with patch.object(clubs.ClubDialog, "finish", check_dialog):
            page.b_edit_club.click()
        action = next(a for a in page.b_more.menu().actions() if a.text() == "Undo all changes of this club")
        with patch.object(UI, "ask", return_value=False) as confirm:
            action.trigger()
        confirm.assert_called_once()
        self.assertIn("edits", entry)
        with patch.object(UI, "ask", return_value=True):
            action.trigger()
        # PR #175 review (30.11.2026): as 0.4.1, Undo all forgets the whole club, manager's picture too
        self.assertNotIn("First league/0", self.project.players())

    def test_restart_remembers_mode_split_and_pickers(self):
        with TemporaryDirectory() as tmp, patch.object(studio, "APPDIR", tmp), \
                patch.object(studio, "SETTINGS", str(Path(tmp) / "settings.json")):
            self.app.save_settings = lambda: studio.save_settings(self.app.settings)
            page = self.page()
            self.assertLessEqual(abs(page.split.sizes()[0] - page.split.sizes()[1]), 2)
            page.cl.following.click()
            page.split.moveSplitter(650, 1)
            ratio = list(page.panel_sizes)
            self.assertNotEqual(ratio, [500, 500])
            page.set_workspace_mode(1)
            restarted = SimpleNamespace(**{**vars(self.app), "settings": studio.load_settings(),
                                           "save_settings": lambda: None})
            reopened = self.page(restarted, initial_league=None)
            self.assertEqual(reopened.workspace.currentIndex(), 1)
            self.assertEqual(reopened.lg.currentData(), ("new", "First league"))
            self.assertEqual(reopened.club, "First league/1")
            self.assertEqual(reopened.panel_sizes, ratio)
            reopened.set_workspace_mode(0)
            reopened.toggle_editor()
            self.assertTrue(reopened.left.isHidden())
            reopened.toggle_editor()
            self.assertFalse(reopened.left.isHidden())
            self.assertEqual(reopened.panel_sizes, ratio)
            page.split_save.stop()
            page.close()

    def test_original_selection_can_restore_after_tables_arrive(self):
        saved = {"league": ["game", 7], "club": "91", "orphan": False}
        self.app.settings["players_selection"] = saved
        leagues = self.project.game_lgs
        self.project.game_lgs = []
        page = self.page()
        self.assertEqual(self.app.settings["players_selection"], saved)
        self.project.game_lgs = leagues
        page.fill_leagues()
        self.assertEqual(page.lg.currentData(), ("game", 7))
        self.assertEqual(page.club, "91")

    def test_packed_portraits_reuse_source_specific_cache(self):
        import cpkread
        from PIL import Image

        with TemporaryDirectory() as tmp:
            root = Path(tmp) / "game"
            archives = root / "Data"
            archives.mkdir(parents=True)
            archive = archives / "portrait.cpk"
            archive.touch()
            game = SimpleNamespace(folder=str(root))
            entry = "common/render/symbol/player/550.dds"

            def extract(_archive, destination, files, *, index):
                path = Path(destination, *files[0].split("/"))
                path.parent.mkdir(parents=True)
                Image.new("RGBA", (32, 32), (20, 200, 40, 255)).save(path)

            with patch.object(gamecrest, "_names", return_value={entry}), \
                    patch.object(cpkread, "file_index", return_value=(0, {})), \
                    patch.object(cpkread, "extract", side_effect=extract) as call:
                cache = str(Path(tmp) / "cache")
                first = gamecrest.player_portrait(game, 550, cache)
                self.assertTrue(Path(first).is_file())
                self.assertEqual(gamecrest.player_portrait(game, 550, cache), first)
                self.assertIsNone(gamecrest.player_portrait(game, 551, cache))
                call.assert_called_once()

    def test_portrait_resolution_prefers_custom_then_installed_world(self):
        from io import BytesIO
        from PIL import Image
        import pesdb

        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            custom = root / "portrait.png"
            installed = root / "World" / "common/render/symbol/player/550.dds"
            installed.parent.mkdir(parents=True)
            Image.new("RGB", (20, 20), "blue").save(custom)
            texture = BytesIO()
            Image.new("RGBA", (32, 32), "red").save(texture, format="DDS", pixel_format="DXT5")
            installed.write_bytes(pesdb.wesys_pack(texture.getvalue()))
            source = str(custom), "", 550
            corrupt = str(root / "missing.png"), "", 550
            game = SimpleNamespace(folder=tmp, livecpk_dir=tmp)
            for request, colour in ((source, Qt.blue), (corrupt, Qt.red)):
                image = player_artwork.portrait_image(game, "World", *request)
                self.assertEqual(QImage.fromData(image).pixelColor(0, 0), colour)

    def test_header_portrait_ignores_stale_results_and_keeps_squad_text_only(self):
        page = self.page()
        artwork = page.portraits
        jobs = []
        image = QImage(20, 20, QImage.Format_RGB32)
        image.fill(Qt.red)
        first = page.tree.topLevelItem(0)
        height = page.tree.visualItemRect(first).height()
        with TemporaryDirectory() as tmp, patch.object(player_artwork, "run_job", side_effect=lambda _job, done, _fail: jobs.append(done)):
            path = Path(tmp) / "red.png"
            self.assertTrue(image.save(str(path)))
            artwork.select(pid=80)
            artwork.load()
            self.assertEqual(len(jobs), 1)
            artwork.select(pid=90)
            jobs.pop(0)(path.read_bytes())
            self.assertTrue(page.player_portrait.pixmap().isNull())
            artwork.load()
            jobs.pop(0)(path.read_bytes())
            self.assertEqual(page.player_portrait.pixmap().toImage().pixelColor(0, 0), Qt.red)
            artwork.select(pid=91)
            artwork.load()
            jobs.pop(0)(None)
            self.assertTrue(page.player_portrait.pixmap().isNull())
            artwork.select(pid=90)
            artwork.select(pid=91)
            artwork.load()
            self.assertFalse(jobs)
            self.assertTrue(first.icon(2).isNull())
            self.assertEqual(page.tree.visualItemRect(first).height(), height)

    def test_adaptive_editor_and_squad_at_two_window_sizes(self):
        self.addCleanup(i18n.set_language, "en")
        self.addCleanup(qa.setFont, qa.font())
        self.addCleanup(qa.setPalette, qa.palette())
        self.addCleanup(qa.setStyleSheet, qa.styleSheet())
        self.addCleanup(qa.setStyle, qa.style().objectName())
        if os.name == "nt" and not QFontDatabase.families():
            fonts = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
            for name in ("segoeui.ttf", "seguisb.ttf"):
                QFontDatabase.addApplicationFont(str(fonts / name))
        previous_filter = theme._CAPS
        theme.apply(qa)
        self.addCleanup(setattr, theme, "_CAPS", previous_filter)
        self.addCleanup(qa.removeEventFilter, theme._CAPS)
        for lang in ("en", "es", "fr", "hr", "pt"):
            i18n.set_language(lang)
            # Allow for the main window's sidebar, margins and banner around the page.
            page = self.page(width=1120, height=605)
            # First expansion of the initially displayed Basics tab, without a resize or tab change.
            self.assertEqual(page.tabs.currentIndex(), 0)
            fields = [page.ed[key] for key in ("Registered Position", "Nationality", "Stronger Foot")]
            parents = [field.parentWidget() for field in fields]
            page.toggle_editor()
            qa.processEvents()
            self.assertEqual([field.parentWidget() for field in fields], parents)
            self.assertEqual(len({field.mapTo(page.basics_content, QPoint()).y() for field in fields}), 1)
            self.assertGreaterEqual(page.change_legend.width(),
                                    page.change_legend.fontMetrics().horizontalAdvance(page.change_legend.text()))
            if lang == "en":
                basics = page.tabs.widget(0)
                self.assertEqual(basics.verticalScrollBar().maximum(), 0)
                appearance = page.ed["portrait"]
                self.assertLess(appearance.mapTo(basics.viewport(), appearance.rect().bottomLeft()).y(),
                                basics.viewport().height())
            page.toggle_editor()
            for width, height in ((1120, 605), (1675, 920)):
                page.resize(width, height)
                for i in range(page.tabs.count()):
                    with self.subTest(language=lang, size=(width, height), tab=i):
                        page.tabs.setCurrentIndex(i)
                        qa.processEvents()
                        tab = page.tabs.currentWidget()
                        scroll = tab if isinstance(tab, QScrollArea) else tab.findChild(QScrollArea)
                        self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                        self.assertTrue(page.b_save.isVisible())
                        bottom = page.b_save.mapTo(page, page.b_save.rect().bottomLeft()).y()
                        self.assertLess(bottom, height)
                        self.assertGreaterEqual(page.tree.height(), 100)
                page.set_workspace_mode(1, save=False)
                qa.processEvents()
                self.assertTrue(page.pitch.isVisible())
                page.set_workspace_mode(0, save=False)
                page.toggle_editor()
                for i in range(page.tabs.count()):
                    with self.subTest(language=lang, size=(width, height), expanded_tab=i):
                        page.tabs.setCurrentIndex(i)
                        for _ in range(4):
                            qa.processEvents()
                        tab = page.tabs.currentWidget()
                        scroll = tab if isinstance(tab, QScrollArea) else tab.findChild(QScrollArea)
                        self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                        if width == 1675 and lang == "en":
                            self.assertEqual(scroll.verticalScrollBar().maximum(), 0)
                if width == 1675:
                    self.assertEqual(page.positions_grid.columns, 2)
                    self.assertEqual(page.ability_grid.columns, 5)
                    self.assertGreater(page.skill_grid.columns, 3)
                page.toggle_editor()
                self.assertEqual(page.positions_grid.columns, 1)
            page.close()

    def test_copy_player_id_from_filtered_original_squad(self):
        page = self.page()
        page.lg.setCurrentIndex(page.lg.findData(("game", 7)))
        page.squad_search.setText("#551")
        self.assertEqual(self.visible(page), ["551"])
        page.tree.setCurrentItem(self.item(page, "551"))
        qa.processEvents()
        clipboard = qa.clipboard()
        self.addCleanup(clipboard.setText, clipboard.text())
        page.copy_player_id(page.tree.visualItemRect(self.item(page, "551")).center())
        menu = page.tree.findChild(QMenu)
        menu.actions()[0].trigger()
        menu.close()
        self.assertEqual(clipboard.text(), "551")


if __name__ == "__main__":
    unittest.main()
