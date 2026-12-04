"""Offline picker and page-integration regressions with small fixtures."""
import json
import os
import time
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import QEvent, Qt
from PySide6.QtGui import QColor, QImage
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QVBoxLayout, QWidget

from modstudio import gamecrest, i18n, league_artwork, pickers, theme
from modstudio.pages.builder import NewClubs
from modstudio.pages import leagues
from modstudio.pages.leagues import Leagues
from modstudio.pages.players import Players
from modstudio.pickers import ClubChoice, ClubPicker, ClubPickerDialog, LeagueChoice, LeaguePicker
from modstudio.project import NATIONAL, OTHERS, Project

qa = QApplication.instance() or QApplication([])


class PickerTests(unittest.TestCase):
    def host(self, picker):
        window = QWidget()
        layout = QVBoxLayout(window)
        if isinstance(picker, LeaguePicker):
            layout.addLayout(picker.navigation_layout())
        else:
            layout.addWidget(picker)
        window.show()
        self.addCleanup(window.close)
        self.addCleanup(picker.hidePopup)
        qa.processEvents()
        return window

    def test_league_groups_navigation_filters_and_refresh(self):
        picker = LeaguePicker()
        self.host(picker)
        b = LeagueChoice(("new", "B"), "B added", "England")
        c = LeagueChoice(("new", "C"), "C added", "Usa")
        a = LeagueChoice(("game", 18), "A original", "England", True)
        other = LeagueChoice(("game", OTHERS), "Other clubs (no league)", original=True, special=True)
        picker.set_choices([b, c, a, other])
        self.assertEqual(picker.panel.visible_keys, [b.key, a.key, c.key, other.key])
        self.assertEqual(picker.currentData(), b.key)
        self.assertFalse(picker.previous.isEnabled())
        picker.following.click()
        self.assertEqual(picker.currentData(), a.key)
        QTest.keyClick(picker, Qt.Key_Down)
        self.assertEqual(picker.currentData(), c.key)
        picker.set_choices([other, c, b, a])
        self.assertEqual(picker.currentData(), c.key)

        QTest.mouseClick(picker, Qt.LeftButton)
        qa.processEvents()
        self.assertTrue(picker.popup.isVisible())
        self.assertLessEqual(picker.popup.height(), 340)
        picker.panel.search.setText("United States")
        self.assertEqual(picker.panel.visible_keys, [c.key])
        self.assertFalse(picker.following.isEnabled())
        self.assertFalse(picker.previous.isEnabled())
        picker.panel.search.clear()
        picker.panel.source.setCurrentIndex(2)
        self.assertEqual(picker.panel.visible_keys, [other.key, a.key])
        self.assertEqual(picker.panel.view.topLevelItem(0).text(0), "Others")
        self.assertFalse(picker.panel.view.topLevelItem(0).flags() & Qt.ItemIsSelectable)
        QTest.keyClick(picker.panel.search, Qt.Key_Down)
        QTest.keyClick(picker.panel.view, Qt.Key_Return)
        self.assertEqual(picker.currentData(), a.key)
        self.assertFalse(picker.popup.isVisible())
        self.assertFalse(picker.following.isEnabled())
        picker.previous.click()
        self.assertEqual(picker.currentData(), other.key)
        picker.showPopup()
        picker.panel.search.setText("no results")
        QTest.keyClick(picker.panel.search, Qt.Key_Escape)
        self.assertEqual(picker.currentData(), other.key)
        self.assertFalse(picker.popup.isVisible())

    def test_both_league_pickers_follow_sidebar_order(self):
        p = Project(None)
        p.base = "offline-tables"
        p.countries = ["Chile", "England", "France"]
        p.confeds = {"Chile": 4, "England": 2, "France": 2}
        p.game_lgs = [(15, 101, "A English second", []), (7, 102, "Z English first", [])]
        p.game_confeds = {101: 2, 102: 2}
        p.parent_tiers = {15: 2, 7: 1}
        p.squads = lambda: None
        p.recipe["leagues"] = [
            {"name": "A Chilean", "country": "Chile", "clubs": 0},
            {"name": "A English third", "country": "England", "clubs": 0, "above": 15},
            {"name": "French first", "country": "France", "clubs": 0},
            {"name": "Z English second added", "country": "England", "clubs": 0, "above": 7},
        ]
        original_recipe_order = list(p.recipe["leagues"])
        app = SimpleNamespace(project=p, game=SimpleNamespace(ok=lambda: False), pages={},
                              page=lambda _: None, open_page=lambda _: None, say=lambda *_: None)
        sidebar, players, clubs = Leagues(app), Players(app), NewClubs(app)
        for page in (sidebar, players, clubs):
            self.addCleanup(page.close)
        countries = {7: "England", 15: "England"}

        def check_order(expected):
            with patch.object(pickers.B, "game_league_countries", return_value=countries), \
                    patch.object(pickers.B, "game_info", return_value={}):
                sidebar_rows = sidebar.entries()
                players.fill_leagues()
                clubs.refresh()
            self.assertEqual([row[2] for row in sidebar_rows], expected)
            self.assertEqual([players.league_choices[key].name for key in players.lg.panel.visible_keys], expected)
            self.assertEqual(clubs.combo.panel.visible_keys, [row[2] for row in sidebar_rows if row[3] == "ours"])
            self.assertEqual(p.recipe["leagues"], original_recipe_order)

        check_order(["Z English first", "A English second", "Z English second added",
                     "A English third", "French first", "A Chilean"])
        p.recipe["league_order"] = ["oA English third", "oFrench first", "g102", "g101",
                                    "oZ English second added", "oA Chilean"]
        check_order(["A English third", "French first", "Z English first", "A English second",
                     "Z English second added", "A Chilean"])
        picker = players.lg
        picker.setCurrentIndex(picker.findData(("new", "A English third")))
        picker.following.click()
        self.assertEqual(picker.currentText(), "French first")
        picker.following.click()
        self.assertEqual(picker.currentData(), ("game", 7))
        picker.showPopup()
        europe = picker.panel.view.topLevelItem(0)
        self.assertEqual([europe.child(i).text(0) for i in range(europe.childCount())],
                         ["England", "France", "England"])
        picker.panel.search.setText("England")
        europe = picker.panel.view.topLevelItem(0)
        self.assertEqual(picker.panel.view.topLevelItemCount(), 1)
        self.assertEqual(europe.childCount(), 1)
        self.assertTrue(europe.isExpanded() and europe.child(0).isExpanded())
        self.assertTrue(picker.panel.rows[("new", "A English third")].text(1).startswith("D3 "))
        self.assertTrue(picker.panel.rows[("game", 15)].text(1).startswith("D2 "))
        self.assertEqual(picker.neighbours(), (("new", "A English third"), ("game", 15)))
        self.assertEqual(picker.currentData(), ("game", 7))
        self.assertEqual(p.recipe["league_order"], ["oA English third", "oFrench first", "g102", "g101",
                                                   "oZ English second added", "oA Chilean"])

    def test_preseason_tournament_is_excluded_from_league_navigation(self):
        p = Project(None)
        p.game_lgs = [(7, 101, "First league", [1, 2]),
                      (8, 102, "Pre-season friendly Cup", [1, 4]),
                      (9, 103, "Second league", [3, 4])]
        p.game_confeds = {101: 2, 102: 2, 103: 2}
        p.parent_tiers = {7: 1, 8: 1, 9: 2}
        p.squads = lambda: None
        app = SimpleNamespace(project=p, game=SimpleNamespace(ok=lambda: False), pages={},
                              page=lambda _: None, open_page=lambda _: None, say=lambda *_: None)
        players = Players(app)
        self.addCleanup(players.close)
        players.fill_leagues()
        picker = players.lg
        self.assertEqual(picker.panel.visible_keys, [("game", 7), ("game", 9)])
        picker.following.click()
        self.assertEqual(picker.currentData(), ("game", 9))
        picker.previous.click()
        self.assertEqual(picker.currentData(), ("game", 7))
        picker.panel.search.setText("Pre-season")
        self.assertEqual(picker.panel.visible_keys, [])
        self.assertEqual(p.game_lgs[1], (8, 102, "Pre-season friendly Cup", [1, 4]))

    def test_flag_on_country_heading_with_a_custom_picture(self):
        picker = LeaguePicker()
        self.host(picker)
        project = Project(None)
        choice = LeagueChoice("first", "First", "England")
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "flag.png")
            image = QImage(30, 18, QImage.Format_RGB32)
            image.fill(Qt.green)
            self.assertTrue(image.save(path))
            project.recipe["leagues"] = [{"name": choice.name, "country": choice.country, "flag": path}]
            picker.set_choices([choice])
            picker.set_flag_source(SimpleNamespace(), project, [choice])
            with patch.object(pickers, "run_job", side_effect=lambda job, ready: ready(job(None))):
                picker.showPopup()
            self.assertFalse(dict(picker.panel.groups)["England"].icon(0).isNull())

    def test_selected_league_logo_follows_navigation(self):
        picker = LeaguePicker()
        self.host(picker)
        project = Project(None)
        with TemporaryDirectory() as folder:
            image = QImage(32, 32, QImage.Format_RGB32)
            image.fill(Qt.green)
            path = str(Path(folder) / "league.png")
            self.assertTrue(image.save(path))
            project.recipe["leagues"] = [{"name": "Added", "logo": path}]
            added = LeagueChoice("Added", "Added", "England")
            original = LeagueChoice(("game", 7), "Original", "England", original=True, competition_id=9)
            entries = [added, original]
            picker.set_choices(entries, added.key)
            game = SimpleNamespace(folder=folder)
            picker.set_flag_source(game, project, entries)
            self.assertFalse(picker.itemIcon(picker.currentIndex()).isNull())
            with patch.object(gamecrest, "league_logos", return_value={9: Path(path).read_bytes()}) as stock, \
                    patch.object(league_artwork, "run_job", side_effect=lambda job, ready, failed: ready(job(None))):
                picker.following.click()
                qa.processEvents()
                self.assertEqual(picker.currentData(), original.key)
                self.assertFalse(picker.itemIcon(picker.currentIndex()).isNull())
                picker.previous.click()
                picker.following.click()
                stock.assert_called_once_with(game, {9})

    def test_sidebar_country_flags_use_the_existing_indentation(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            logo = root / "logo.png"
            image = QImage(25, 16, QImage.Format_RGB32)
            image.fill(Qt.blue)
            self.assertTrue(image.save(str(logo)))
            flags = {}
            for country, color in (("England", Qt.red), ("Chile", Qt.green)):
                path = root / f"{country}.png"
                image.fill(color)
                self.assertTrue(image.save(str(path)))
                flags[country] = path.read_bytes()

            p = Project(None)
            p.base = folder
            p.countries = ["England", "Chile"]
            p.game_lgs = [(7, 101, "Original", [])]
            p.game_confeds = {101: 2}
            p.parent_tiers = {7: 1}
            p.confeds = {"Chile": 4}
            p.edits("leagues")["7"] = {"logo": str(logo)}
            p.recipe["leagues"] = [{"name": "Added", "country": "Chile", "clubs": 0,
                                     "logo": str(logo), "flag": str(root / "Chile.png")}]
            game = SimpleNamespace(ok=lambda: False, folder=folder)
            app = SimpleNamespace(project=p, game=game, pages={}, page=lambda _: None)
            sidebar = Leagues(app)
            def dispose_sidebar():
                sidebar.close()
                sidebar.deleteLater()
                qa.sendPostedEvents(sidebar, QEvent.DeferredDelete.value)

            self.addCleanup(dispose_sidebar)
            sidebar.setStyleSheet(theme.qss())
            sidebar.resize(900, 450)
            jobs = []
            with patch.object(pickers.B, "game_info", return_value={}), \
                    patch.object(pickers.B, "game_league_countries", return_value={7: "England"}), \
                    patch.object(leagues, "run_job", side_effect=lambda work, ready, _: jobs.append((work, ready))), \
                    patch.object(gamecrest, "country_flags", return_value=flags) as loader:
                sidebar.show()
                sidebar.fill()
                qa.processEvents()
                tree = sidebar.tree
                self.assertEqual(tree.topLevelItemCount(), 2)
                rows = [tree.topLevelItem(i).child(0) for i in range(2)]
                self.assertTrue(all(not row.icon(0).isNull() and not row.childCount() for row in rows))
                before = tree.viewport().grab().toImage()
                bounds = [tree.visualItemRect(row) for row in rows]
                headers = [tree.visualItemRect(tree.topLevelItem(i)) for i in range(2)]
                self.assertEqual(len(jobs), 1)
                work, ready = jobs[0]
                ready(work(None))
                qa.processEvents()
                after = tree.viewport().grab().toImage()
                self.assertEqual([tree.visualItemRect(row) for row in rows], bounds)
                for rect, color in zip(bounds, (Qt.red, Qt.green)):
                    x = rect.left() - tree.indentation() // 2
                    y = rect.center().y()
                    self.assertNotEqual(before.pixelColor(x, y), QColor(color))
                    self.assertEqual(after.pixelColor(x, y), QColor(color))
                    self.assertEqual(after.copy(rect), before.copy(rect))
                for rect in headers:
                    self.assertEqual(after.copy(rect), before.copy(rect))

                sidebar.search.setText("Chile")
                sidebar.fill(places=False)
                self.assertEqual(tree.topLevelItemCount(), 1)
                self.assertEqual(len(jobs), 1)
                loader.assert_called_once_with(game, p.base, {"England": 0, "Chile": 0}, p.recipe["world"],
                                               {"Chile": str(root / "Chile.png")})

    def test_original_league_artwork_is_batched_and_shared(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            project = Project(None)
            project.game_lgs = [(7, 101, "First", []), (8, 102, "Second", []),
                                (9, 103, "Custom", []), (10, 104, "Imported", [])]
            project.game_confeds = dict.fromkeys(range(101, 105), 2)
            project.squads = lambda: None
            game = SimpleNamespace(ok=lambda: True, folder=folder, livecpk_dir=folder)
            app = SimpleNamespace(project=project, game=game, pages={}, page=lambda _: None,
                                  open_page=lambda _: None, say=lambda *_: None)
            sidebar, players = Leagues(app), Players(app)
            self.addCleanup(sidebar.close)
            self.addCleanup(players.close)
            self.addCleanup(players.lg.hidePopup)
            emblem_dir = "common/render/symbol/emblemLc"
            world_logos = root / project.recipe["world"] / emblem_dir
            world_logos.mkdir(parents=True)

            def picture(path, color):
                image = QImage(32, 32, QImage.Format_RGB32)
                image.fill(color)
                self.assertTrue(image.save(str(path)))
                return path

            custom = picture(root / "custom.png", Qt.red)
            picture(world_logos / "emb_0103_l.png", Qt.blue)
            picture(world_logos / "emb_0104_l.png", Qt.blue)
            first = picture(root / "first.png", Qt.green).read_bytes()
            second = picture(root / "second.png", Qt.yellow).read_bytes()
            edits = project.edits("leagues")
            edits.update({"9": {"logo": str(custom)}, "10": {"logo": "author/missing.png"}})
            archive = str(root / "art.cpk")
            Path(archive).touch()
            wanted = [f"{emblem_dir}/emb_0101_l.png", f"{emblem_dir}/emb_0102_ll.png"]

            def unpack(_archive, destination, parts):
                for entry in parts:
                    path = Path(destination) / entry
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(first if entry == wanted[0] else second)

            def verify(item, color):
                self.assertEqual(item.toImage().pixelColor(item.width() // 2, item.height() // 2), color)

            original_reader = gamecrest.league_logos
            with patch.object(gamecrest, "_cpks", return_value=[archive]), \
                    patch("cpkread.names", return_value=wanted) as index, \
                    patch("cpkread.extract", side_effect=unpack) as extracts, \
                    patch.object(gamecrest, "league_logos",
                                 side_effect=lambda game, cids: original_reader(game, cids, root / "cache")) as reader:
                sidebar.game.fill()
                sidebar.fill()
                sidebar.show_key("g101")
                sidebar.show_key("g102")
                players.fill_leagues()
                picker = players.lg
                picker.setCurrentIndex(picker.findData(("game", 7)))
                picker.showPopup()
                for _ in range(100):
                    qa.processEvents()
                    if not picker.itemIcon(picker.currentIndex()).isNull():
                        break
                    time.sleep(0.01)
                index.assert_called_once_with(archive)
                extracts.assert_called_once()
                self.assertEqual(extracts.call_args.args[2], wanted)
                reader.assert_called_once_with(game, {101, 102})
                verify(sidebar.game.logo.view.pixmap(), Qt.yellow)
                verify(picker.itemIcon(picker.currentIndex()).pixmap(20), Qt.green)
                for row, color in enumerate((Qt.green, Qt.yellow, Qt.red, Qt.blue)):
                    rid = 7 + row
                    verify(picker.panel.rows[("game", rid)].icon(0).pixmap(20), color)
                    sidebar.show_key(f"g{101 + row}")
                    verify(sidebar.tree.currentItem().icon(0).pixmap(20), color)
                    verify(sidebar.game.logo.view.pixmap(), color)
                self.assertEqual(sidebar.game.logo.path, "author/missing.png")
                self.assertEqual(edits["10"]["logo"], "author/missing.png")

    def test_reload_invalidates_cached_original_artwork_and_misses(self):
        from modstudio import league_artwork

        with TemporaryDirectory() as folder:
            game = SimpleNamespace(folder=folder, sider_dir="")
            owner = QWidget()
            self.addCleanup(owner.close)
            archive = Path(folder) / "original.cpk"
            archive.write_bytes(b"initial")

            def picture(color):
                image = QImage(24, 24, QImage.Format_RGB32)
                image.fill(color)
                path = Path(folder) / (color.name() + ".png")
                self.assertTrue(image.save(str(path)))
                return path.read_bytes()

            initial, updated = picture(QColor(Qt.red)), picture(QColor(Qt.green))
            completed = []
            pending = []
            with patch.object(league_artwork, "run_job", side_effect=lambda fn, done, _fail: pending.append((fn, done))):
                old = league_artwork.for_game(game)
                old.request(game, (101, 102), owner, lambda: completed.append("original"))
                qa.processEvents()
                pending.pop()[1]({101: initial})
                self.assertIsNone(old.preview(102, 20))
                old.request(game, (102,), owner, lambda: self.fail("cached miss was queried"))
                old.request(game, (103,), owner, lambda: self.fail("retired result was delivered"))
                qa.processEvents()
                obsolete = pending.pop()[1]
                archive.write_bytes(b"replacement")
                project = Project(None)
                project.app = SimpleNamespace(game=game)
                from modstudio.pages.builder import B
                with patch.object(project, "tables_dir", return_value=folder), \
                        patch.object(project, "own_tables", return_value=folder), \
                        patch.object(project, "_tables_of", return_value=folder), \
                        patch.object(B, "KITS_FALLBACK", []), \
                        patch.object(B, "base_dir", side_effect=B.BuildError("fixture has no tables")):
                    project.load_tables()
                current = league_artwork.for_game(game)
                current.request(game, (101, 102), owner, lambda: completed.append("updated"))
                qa.processEvents()
                obsolete({103: initial})
                pending.pop()[1]({101: updated, 102: updated})
                self.assertEqual(completed, ["original", "updated"])
                for cid in (101, 102):
                    self.assertEqual(current.preview(cid, 20).toImage().pixelColor(10, 10), QColor(Qt.green))
                self.assertIsNone(current.preview(103, 20))

    def test_compact_club_search_stays_scrollable_and_keeps_ids(self):
        picker = ClubPicker()
        self.host(picker)
        added = ClubChoice("League/4", "Águila", "AGU", 80000)
        original = ClubChoice("1207", "United", "UTD", 1207, True)
        entries = [added, original] + [ClubChoice(str(i), "Club %d" % i) for i in range(200, 500)]
        picker.set_choices(entries)
        picker.showPopup()
        qa.processEvents()
        self.assertLessEqual(picker.popup.height(), 310)
        self.assertGreater(picker.panel.view.verticalScrollBar().maximum(), 0)
        for query in ("Aguila", "AGU", "#80000"):
            picker.panel.search.setText(query)
            self.assertEqual(picker.panel.model.rows, [added])
        picker.panel.search.setText("UTD")
        QTest.keyClick(picker.panel.search, Qt.Key_Return)
        self.assertEqual(picker.currentData(), "1207")
        self.assertFalse(picker.popup.isVisible())
        picker.set_choices([original, added])
        self.assertEqual(picker.currentData(), "1207")
        self.assertEqual(picker.panel.model.data(picker.panel.model.index(0, 3)), "Original")

    def test_global_filters_pick_the_right_club_with_duplicate_names(self):
        a = ClubChoice("First/0", "United", "UTD", country="England", league="First", league_key=("new", "First"))
        b = ClubChoice("70", "United", "UTD", 70, True, "Chile", "Second", ("game", 23))
        dialog = ClubPickerDialog(None, [a, b])
        self.addCleanup(dialog.close)
        dialog.panel.search.setText("UTD")
        dialog.panel.country.setText("chile")
        dialog.panel.league.setText("first")
        self.assertEqual(dialog.panel.model.rows, [])
        buttons = dialog.findChild(QDialogButtonBox)
        self.assertFalse(buttons.button(QDialogButtonBox.Ok).isEnabled())
        dialog.panel.league.setText("second")
        self.assertEqual(dialog.panel.model.rows, [b])
        buttons.button(QDialogButtonBox.Ok).click()
        self.assertEqual(dialog.choice, b)

    def test_pages_keep_their_eligibility_and_route_original_and_added_ids(self):
        p = Project(None)
        p.base = "offline-tables"
        p.countries = ["England", "Chile"]
        p.game_cl = {10: ("Original reserve", "RES"), 12: ("Original City", "CTY"),
                     14: ("No league", "NLG"), 99: ("England", "ENG")}
        p.game_lgs = [(42, 17, "Original", [10, 12])]
        p.game_other = [14]
        p.game_nat = [99]
        p.squads = lambda: None
        p.recipe["leagues"] = [
            {"name": "Added", "clubs": 4, "country": "Chile", "club_names": ["Same", "Same", "Missing", "Fourth"],
             "club_abbrs": ["FST", "SEC"], "club_ids": [80001],
             "game_clubs": [{"at": 2, "id": 777}, {"at": 3, "id": 10}]},
            {"name": "Other New Clubs", "clubs": 1, "country": "England", "others": "europe"},
        ]
        p.edits("leagues")["42"] = {"name": "Renamed original"}
        p.edits("clubs")["10"] = {"name": "Renamed reserve", "abbr": "RNR"}
        app = SimpleNamespace(project=p, game=SimpleNamespace(ok=lambda: False, folder=""), pages={},
                              page=lambda _: None, open_page=lambda _: None, say=lambda *_: None)
        page = Players(app)
        clubs = NewClubs(app)
        self.addCleanup(page.close)
        self.addCleanup(clubs.close)
        with patch.object(pickers.B, "game_league_countries", return_value={42: "England"}):
            page.fill_leagues()
        self.assertEqual(page.lg.currentData(), ("new", "Added"))
        self.assertEqual(set(page.league_choices),
                         {("new", "Added"), ("new", "Other New Clubs"), ("game", 42),
                          ("game", NATIONAL), ("game", OTHERS)})
        self.assertEqual(page.league_choices[("game", 42)].name, "Renamed original")
        self.assertEqual(page.league_choices[("game", 42)].country, "England")
        self.assertEqual([x.key for x in page.cl.panel.model.rows], ["Added/0", "Added/1", "10"])
        self.assertEqual(page.cl.panel.model.rows[0].team_id, 80001)
        self.assertEqual(page.cl.panel.model.rows[-1].short_name, "RNR")
        page.show_club("Added/1")
        page.fill_leagues()
        self.assertEqual(page.club, "Added/1")
        matches = [x for x in page.global_club_choices() if x.key == "10"]
        self.assertEqual([x.league_key for x in matches], [("new", "Added"), ("game", 42)])
        self.assertEqual(matches[0].name, "Renamed reserve")
        with patch.object(ClubPickerDialog, "exec", lambda dialog: (dialog.choose(matches[0]), dialog.result())[1]):
            page.find_club()
        self.assertEqual(page.lg.currentData(), ("new", "Added"))
        self.assertEqual(page.club, "10")
        page.show_club("14")
        self.assertEqual(page.lg.currentData(), ("game", OTHERS))
        self.assertEqual(page.club, "14")
        clubs.refresh()
        self.assertEqual(clubs.combo.count(), 2)
        self.assertTrue(clubs.combo.panel.source.isHidden())
        clubs.combo.setCurrentText("Other New Clubs")
        clubs.refresh()
        self.assertEqual(clubs.league()["name"], "Other New Clubs")
        page.show_club("Added/1")
        clubs.combo.setCurrentText("Added")
        p.recipe["leagues"][0]["name"] = "Renamed added"
        p.rename_league("Added", "Renamed added")
        page.fill_leagues()
        clubs.refresh()
        self.assertEqual(page.lg.currentData(), ("new", "Renamed added"))
        self.assertEqual(page.club, "Renamed added/1")
        self.assertEqual(clubs.league()["name"], "Renamed added")

    def test_club_picker_crests_from_local_world_and_game(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            project = Project(None)
            world = root / project.recipe["world"]
            flags = world / "common/render/symbol/flag"
            flags.mkdir(parents=True)
            image = QImage(32, 32, QImage.Format_RGB32)
            image.fill(Qt.red)
            local = str(root / "local.png")
            self.assertTrue(image.save(local))
            self.assertTrue(image.save(str(flags / "e_080001_r.png")))
            (world / "leaguebuilder-plan.json").write_text(
                json.dumps({"leagues": [{"name": "Added", "teams": [80000, 80001]}]}), encoding="utf-8")
            project.recipe["leagues"] = [{"name": "Added", "clubs": 2, "club_names": ["Local", "Imported"],
                                          "club_crests": [local, "author/missing.png"]}]
            game = SimpleNamespace(ok=lambda: True, folder=folder, livecpk_dir=folder)
            app = SimpleNamespace(project=project, game=game, pages={}, page=lambda _: None, say=lambda *_: None)
            page = Players(app)
            self.addCleanup(page.close)
            choices = [ClubChoice("Added/0", "Local", league="Added"),
                       ClubChoice("Added/1", "Imported", league="Added"),
                       ClubChoice("10", "Original", team_id=10, original=True)]
            page.cl.set_choices(choices, "Added/1")
            model = page.cl.panel.model
            with patch("modstudio.gamecrest.crest", return_value=local) as fallback:
                for _ in range(2):
                    for row in range(3):
                        model.data(model.index(row, 0), Qt.DecorationRole)
                for _ in range(100):
                    qa.processEvents()
                    time.sleep(0.02)
                    icons = [model.data(model.index(row, 0), Qt.DecorationRole) for row in range(3)]
                    if all(not icon.isNull() for icon in icons):
                        break
                self.assertEqual([icon.isNull() for icon in icons], [False] * 3)
                self.assertFalse(page.cl.itemIcon(page.cl.currentIndex()).isNull())
                fallback.assert_called_once_with(game, 10)
                self.assertEqual(project.recipe["leagues"][0]["club_crests"][1], "author/missing.png")
                dialog = ClubPickerDialog(page, choices)
                self.assertFalse(dialog.panel.model.data(dialog.panel.model.index(2, 0), Qt.DecorationRole).isNull())
                dialog.close()

    def test_picker_labels_are_localized(self):
        self.addCleanup(i18n.set_language, "en")
        for language in ("es", "fr", "hr", "pt"):
            i18n.set_language(language)
            picker = LeaguePicker()
            self.assertNotEqual(picker.following.toolTip(), "Next league")
            self.assertNotEqual(picker.panel.source.accessibleName(), "League source")
            self.assertNotEqual(ClubPickerDialog(None, []).windowTitle(), "Select club")


if __name__ == "__main__":
    unittest.main()
