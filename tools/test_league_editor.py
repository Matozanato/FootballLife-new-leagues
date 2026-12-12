"""Offline League Editor regressions with small in-memory worlds."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from PySide6.QtCore import QDate, Qt
from PySide6.QtGui import QImage
from PySide6.QtWidgets import QDialog, QDialogButtonBox, QLabel, QPushButton, QSizePolicy, QWidget

from test_qualification import qa
from modstudio import gamecrest, i18n, qualification_data as Q, theme
from modstudio.pitch import default_places
from modstudio.pages import builder as UI, leagues as league_page
from modstudio.project import Project


class LeagueEditorTests(unittest.TestCase):
    def setUp(self):
        self.project = Project(None)
        self.project.recipe["leagues"] = []
        self.project.countries = ["Chile", "England", "Japan", "Nigeria", "Canada", "New Zealand"]
        self.project.confeds = dict(zip(self.project.countries, (4, 2, 3, 5, 6, 7)))

    def dialog(self, league=None, fl27=True, **kwargs):
        with patch.object(UI, "is_27", return_value=fl27), patch.object(self.project, "formations", return_value=[
            {"label": "4-4-2", "clubs": 1, "places": [(p, role, depth + 1, width)
                                                       for p, role, depth, width in default_places()]}]):
            dialog = UI.LeagueDialog(None, self.project, league, **kwargs)
        self.addCleanup(dialog.close)
        return dialog

    def league(self, **changes):
        return dict({"name": "Test League", "country": "England", "clubs": 12, "legs": 2, "exchange": 3}, **changes)

    def targets(self, dialog):
        dialog.europe.add()
        box = list(dialog.europe.place_rows())[-1][1]
        return {box.itemData(i) for i in range(box.count()) if box.model().item(i).isEnabled()}

    def test_special_qualification_preview_and_eligibility(self):
        self.project.recipe["conmebol"] = UI.B.CONMEBOL_MODERN
        league = self.league(country="Chile", season="calendar", places_order="finals",
                             apertura={"playoff": 8, "playoff_format": "groups", "grand_final": True},
                             europe=[[1, 3], [3, 9], [5, 9], [6, 3], [0, 3]])
        d = self.dialog(league)
        self.assertFalse(d.porder.isHidden())
        left, right = (d.priority_groups[number][1].text() for number in (3, 9))
        self.assertIn("Position 1", left)
        self.assertIn("Clausura final loser", left)
        self.assertIn("National runner-up", right)
        self.assertIn("Apertura final loser", right)
        self.assertNotIn("Position 0", left)
        d.noabroad.click()
        self.assertIn("No clubs enter", d.first_season_preview.text())
        self.assertFalse(d.reassignment_note.isHidden())
        self.assertNotEqual(d.first_season_status.text(), d.special_status_markup(True))
        d.europe.set_places([[2, 3]])
        self.assertIn("Best eligible club", d.priority_groups[3][1].text())
        self.assertNotIn("National champion", d.priority_groups[3][1].text())
        self.project.recipe.pop("conmebol")
        d.special_qualification_state()
        self.assertFalse(d.porder.isHidden())
        self.assertFalse(d.porder.isEnabled())
        self.assertFalse(d.special_heading.isHidden())
        self.assertIn("Modern CONMEBOL", d.finals_requirements.text())
        self.assertIn("4 of 5 requirements met", d.finals_requirements.text())
        self.assertNotIn("&#128274;", d.finals_requirements.text())
        self.assertIn("Meet all the requirements below", d.finals_requirements.text())
        self.assertIn("Cups \u2192 Continental", d.finals_requirements.text())
        self.assertFalse(d.finals_note.isHidden())
        self.assertTrue(d.first_season_requirements.isHidden())
        self.assertTrue(d.porder.isChecked())
        self.assertFalse(d.noabroad.isHidden())
        d.gf.setCurrentIndex(0)
        self.assertFalse(d.noabroad.isHidden())
        self.assertFalse(d.noabroad.isEnabled())
        self.assertNotIn("Modern CONMEBOL", d.first_season_requirements.text())
        self.assertIn("3 of 4 requirements met", d.first_season_requirements.text())
        self.assertIn("League format", d.first_season_requirements.text())
        self.assertTrue(d.noabroad.isChecked())
        self.assertFalse(d.clear_special.isHidden())
        d.gf.setCurrentIndex(d.gf.findData("two_legs"))
        self.assertTrue(d.noabroad.isEnabled())
        self.assertTrue(d.noabroad.isChecked())
        self.assertFalse(d.porder.isEnabled())
        d.gf.setCurrentIndex(0)
        d.clear_special.click()
        self.assertFalse(d.porder.isChecked())
        self.assertFalse(d.noabroad.isChecked())

    def test_special_qualification_uses_competition_artwork(self):
        with TemporaryDirectory() as tmp:
            custom = Path(tmp) / "libertadores.png"
            built = Path(tmp) / "emblem.png"
            image = QImage(22, 22, QImage.Format_RGB32)
            image.fill(Qt.green)
            self.assertTrue(image.save(str(custom)))
            image.fill(Qt.blue)
            self.assertTrue(image.save(str(built)))
            self.project.recipe.update(conmebol=UI.B.CONMEBOL_MODERN, ccup_logos={"3": str(custom)})
            league = self.league(country="Chile", season="calendar", places_order="finals",
                                 apertura={"playoff": 8, "playoff_format": "groups", "grand_final": True})
            d = self.dialog(league)
            self.assertFalse(d.priority_groups[3][0].pixmap().isNull())
            self.assertTrue(d.priority_groups[9][0].isHidden())
            d.app = SimpleNamespace(game=SimpleNamespace(ok=lambda: True, livecpk_dir=tmp))
            with patch.object(UI, "built_plan", return_value={"ccups": [{"number": 9, "cid": 200}]}), \
                    patch.object(UI, "world_logo", side_effect=lambda directory, cid: str(built) if cid == 200 else None):
                d.refresh_priority_artwork()
            self.assertFalse(d.priority_groups[9][0].pixmap().isNull())
            self.assertEqual(d.priority_groups[9][0].pixmap().toImage().pixelColor(10, 10).name(), "#0000ff")

    def test_finals_priorities_fit_and_scroll_at_both_window_sizes(self):
        self.project.recipe["conmebol"] = UI.B.CONMEBOL_MODERN
        d = self.dialog(self.league(country="Chile", season="calendar", places_order="finals",
                                    apertura={"playoff": 8, "playoff_format": "groups", "grand_final": True},
                                    europe=[[rank, 3 if rank <= 6 else 9] for rank in range(1, 13)]))
        for _rank, combo in d.europe.place_rows():
            combo.setItemText(combo.currentIndex(), combo.currentText() + " " + "Qualifying competition " * 5)
        d.special_qualification_state()
        d.setStyleSheet(theme.qss())
        d.show()
        d.navigation.setCurrentRow(d.QUALIFICATION)
        scroll = d.stack.currentWidget()
        for width, height in ((640, 385), (850, 640)):
            with self.subTest(width=width):
                d.resize(width, height)
                qa.processEvents()
                for number, final_rank in ((3, 6), (9, 12)):
                    label = d.priority_groups[number][1]
                    self.assertIn(f"Position {final_rank}", label.text())
                    self.assertEqual(label.sizePolicy().verticalPolicy(), QSizePolicy.Minimum)
                    self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()))
                    viewport = scroll.viewport()
                    scrollbar = scroll.verticalScrollBar()
                    bottom = label.mapTo(viewport, label.rect().bottomLeft())
                    scrollbar.setValue(scrollbar.value() + bottom.y() - viewport.height() + 1)
                    bottom = label.mapTo(viewport, label.rect().bottomLeft())
                    self.assertTrue(viewport.rect().contains(bottom))
                self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)

    def test_special_qualification_compact_layout_in_all_languages(self):
        self.project.recipe["conmebol"] = UI.B.CONMEBOL_MODERN
        league = self.league(country="Chile", season="calendar", places_order="finals", first_season_abroad=False,
                             apertura={"playoff": 8, "playoff_format": "groups", "grand_final": True},
                             europe=[[1, 3], [5, 9]])
        self.addCleanup(i18n.set_language, "en")
        for code, _name in i18n.LANGUAGES:
            with self.subTest(language=code):
                i18n.set_language(code)
                d = self.dialog(league)
                d.setStyleSheet(theme.qss())
                d.resize(640, 385)
                d.show()
                d.navigation.setCurrentRow(d.QUALIFICATION)
                qa.processEvents()
                self.assertEqual(d.stack.currentWidget().horizontalScrollBar().maximum(), 0,
                                 (d.stack.currentWidget().viewport().width(), d.porder.minimumSizeHint().width(),
                                  d.noabroad.minimumSizeHint().width()))
                self.assertTrue(d.finals_preview.isVisible())
                self.assertTrue(d.season_preview.isVisible())
                d.gf.setCurrentIndex(0)
                qa.processEvents()
                self.assertTrue(d.special_heading.isVisible())
                self.assertTrue(d.finals_requirements.isVisible())
                self.assertTrue(d.first_season_requirements.isVisible())
                self.assertEqual(d.stack.currentWidget().horizontalScrollBar().maximum(), 0)
                if code != "en":
                    self.assertNotEqual(d.special_heading.text(), "Special qualification rules")
                d.close()

    def test_configuration_summary_tracks_draft_and_opens_sections(self):
        d = self.dialog(self.league())
        for index, (button, _heading) in d.configuration_rows.items():
            button.click()
            self.assertEqual(d.navigation.currentRow(), index)
        d.season.setCurrentIndex(d.season.findData("calendar"))
        self.assertIn("February to December", d.configuration[d.FORMAT].text())
        d.cup.setChecked(True)
        d.supercup.setChecked(True)
        self.assertIn("Super cup", d.configuration[d.CUPS].text())
        d.cup.setChecked(False)
        self.assertEqual(d.configuration[d.CUPS].text(), "None")
        d.formation.combo.setCurrentIndex(1)
        self.assertEqual(d.configuration[d.FORMATION].text(), "4-4-2")
        d.europe.set_places([[1, 0], [2, 10], [3, 1]])
        self.assertEqual(d.configuration[d.QUALIFICATION].text(), "Champions League (2)  \u00b7  Europa League (1)")
        self.assertIn("matchdays", d.configuration[d.FORMAT].text())

    def test_concacaf_places_in_both_league_summaries(self):
        league = self.league(country="Honduras", cup=True, europe=[[4, 13]])
        name = league["name"]
        self.project.countries.append("Honduras")
        self.project.confeds["Honduras"] = 6
        self.project.recipe["leagues"] = [league]
        game = SimpleNamespace(folder="", ok=lambda: False)
        app = SimpleNamespace(project=self.project, game=game, page=lambda _page: None)
        page = league_page.Leagues(app)
        self.addCleanup(page.close)
        summary = page.o_rows["Continental qualification"]

        for version in (2, 3):
            with self.subTest(version=version):
                self.project.recipe["concacaf"] = {
                    "version": version, "modules": {"central_american_cup": True},
                    "champions_access": {
                        "round_of_16": [{"source": name, "rank": 2}],
                        "round_one": [{"source": "cup:" + name, "rank": 1}]},
                    "regional_access": {
                        "central_american_cup": [{"source": name, "places" if version == 2 else "rank": 1}]}}
                before = deepcopy(self.project.recipe)
                page.show_ours(0)
                d = self.dialog(league)
                expected = "1 CAC, 2 CCC-R16, Cup winner CCC-R1"
                self.assertEqual(summary.text(), expected)
                self.assertEqual(d.configuration[d.QUALIFICATION].text(), expected)
                shortcut, _ = d.configuration_rows[d.QUALIFICATION]
                for tooltip in (summary.toolTip(), shortcut.toolTip()):
                    self.assertIn("Position 2: CONCACAF Champions Cup (Round of 16)", tooltip)
                    self.assertIn("Cup winner: CONCACAF Champions Cup (Round One)", tooltip)
                    self.assertIn("Position 1: CONCACAF Central American Cup", tooltip)
                d.name.setText("Renamed draft")
                self.assertEqual(d.configuration[d.QUALIFICATION].text(), expected)
                d.cup.setChecked(False)
                self.assertEqual(d.configuration[d.QUALIFICATION].text(), "1 CAC, 2 CCC-R16")
                self.assertEqual(self.project.recipe, before)

        self.project.recipe.pop("concacaf")
        page.show_ours(0)
        self.assertEqual(summary.text(), "4 CONCACAF")
        d = self.dialog(league, fl27=False)
        self.assertIn("CONCACAF Champions Cup (1)", d.configuration[d.QUALIFICATION].text())

    def test_leagues_summary_label_in_all_languages(self):
        game = SimpleNamespace(folder="", ok=lambda: False)
        app = SimpleNamespace(project=self.project, game=game, page=lambda _page: None)
        self.addCleanup(i18n.set_language, i18n.CODE)
        for language, expected in (
            ("en", "Continental qualification"), ("es", "Clasificaci\u00f3n continental"),
            ("fr", "Qualification continentale"), ("hr", "Kontinentalne kvalifikacije"),
            ("pt", "Classifica\u00e7\u00e3o continental"),
        ):
            with self.subTest(language=language):
                i18n.set_language(language)
                page = league_page.Leagues(app)
                self.addCleanup(page.close)
                field = page.o_rows["Continental qualification"]
                self.assertEqual(page.o_form.labelForField(field).text(), expected)

    def test_league_logo_editors_sync_and_save(self):
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "logo.png")
            image = QImage(16, 16, QImage.Format_RGB32)
            image.fill(Qt.green)
            self.assertTrue(image.save(path))
            for section in ("identity_logo", "logo"):
                with self.subTest(section=section):
                    league = self.league()
                    d = self.dialog(league)
                    general = d.forms[d.GENERAL]
                    self.assertEqual(general.getWidgetPosition(d.identity_logo)[0],
                                     general.getWidgetPosition(d.clubs)[0] + 1)
                    field = getattr(d, section)
                    other = d.logo if field is d.identity_logo else d.identity_logo
                    with patch.object(UI.QFileDialog, "getOpenFileName", return_value=(path, "")):
                        field.pick()
                        self.assertEqual(other.path, path)
                        self.assertEqual(other.note.text(), "Custom picture")
                        self.assertEqual(other.view.pixmap().toImage(), field.view.pixmap().toImage())
                        self.assertFalse(d.summary_logo.pixmap().isNull())
                        other.clear()
                        self.assertIsNone(field.path)
                        self.assertEqual(field.note.text(), "Generated at build time")
                        self.assertTrue(field.view.pixmap().isNull())
                        self.assertTrue(d.summary_logo.pixmap().isNull())
                        field.pick()
                    d.ok()
                    self.assertEqual(d.result(), QDialog.Accepted, d.validation_message.text())
                    self.assertEqual(d.league["logo"], path)
                    self.assertNotIn("logo", league)

    def test_league_logo_fallback_clear_and_cancel(self):
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "missing.png")
            kept = str(Path(tmp) / "built.png")
            image = QImage(16, 16, QImage.Format_RGB32)
            image.fill(Qt.blue)
            self.assertTrue(image.save(kept))
            league = self.league(logo=path)
            self.project.recipe["leagues"] = [league]
            for save in (False, True):
                with self.subTest(save=save), patch.object(UI, "built_logo", return_value=kept):
                    d = self.dialog(league)
                    for field in (d.logo, d.identity_logo):
                        self.assertEqual(field.note.text(), "Picture from the installed world")
                        self.assertFalse(field.view.pixmap().isNull())
                    d.competition_type.setCurrentIndex(d.competition_type.findData("others"))
                    self.assertFalse(d.identity_logo.isEnabled())
                    self.assertEqual(d.identity_logo.note.text(), d.logo.note.text())
                    d.competition_type.setCurrentIndex(d.competition_type.findData("league"))
                    self.assertTrue(d.identity_logo.isEnabled())
                    d.identity_logo.clear()
                    if save:
                        d.ok()
                        self.assertEqual(d.result(), QDialog.Accepted, d.validation_message.text())
                        self.assertNotIn("logo", d.league)
                    else:
                        d.reject()
                        self.assertEqual(d.result(), QDialog.Rejected)
                        self.assertEqual(d.league["logo"], path)
                    self.assertEqual(self.project.recipe["leagues"][0]["logo"], path)

    def test_logo_pick_and_clear_update_both_sections(self):
        parent = self.league()
        self.project.recipe["leagues"] = [parent]
        top = self.dialog(self.league(name="Top draft", cup=True, supercup=True, league_cup=True))
        lower = self.dialog(self.league(name="Lower draft", above=parent["name"],
                                        trophy=True, playoff={"places": [3, 6]}))
        fl26 = self.dialog(lower.orig, fl27=False)
        self.assertTrue(fl26.competition_logos[fl26.trophy_logo].isHidden())
        with TemporaryDirectory() as tmp:
            path = str(Path(tmp) / "logo.png")
            image = QImage(16, 16, QImage.Format_RGB32)
            image.fill(Qt.green)
            self.assertTrue(image.save(path))
            for d, fields in ((top, (top.cup_logo, top.supercup_logo, top.lcup_logo)),
                              (lower, (lower.trophy_logo, lower.po_logo))):
                for field in fields:
                    peer = d.competition_logos[field]
                    self.assertFalse(peer.isHidden())
                    for source, other in ((field, peer), (peer, field)):
                        with patch.object(UI.QFileDialog, "getOpenFileName", return_value=(path, "")):
                            source.pick()
                        self.assertEqual(other.path, path)
                        self.assertFalse(other.view.pixmap().isNull())
                        other.clear()
                        self.assertIsNone(source.path)
                        self.assertTrue(source.view.pixmap().isNull())
                    with patch.object(UI.QFileDialog, "getOpenFileName", return_value=(path, "")):
                        peer.pick()
                d.ok()
                self.assertEqual(d.result(), QDialog.Accepted, d.validation_message.text())
                self.assertTrue(all(d.league[field.key] == path for field in fields))
        self.assertEqual(self.project.recipe["leagues"], [parent])

    def test_section_is_global_and_persisted_as_an_application_setting(self):
        from modstudio import app as studio

        with TemporaryDirectory() as tmp, patch.object(studio, "APPDIR", tmp), \
                patch.object(studio, "SETTINGS", str(Path(tmp) / "settings.json")):
            app = SimpleNamespace(settings=studio.load_settings())
            app.save_settings = lambda: studio.save_settings(app.settings)
            self.project.app = app
            d = self.dialog(self.league())
            d.navigation.setCurrentRow(d.APPEARANCE)
            d.reject()
            app.settings = studio.load_settings()
            self.assertEqual(app.settings[d.SECTION_SETTING], "Appearance")
            self.project = Project(app)
            self.project.countries = ["England"]
            self.project.confeds = {"England": 2}
            self.assertEqual(self.dialog(self.league(name="Different league")).navigation.currentRow(), d.APPEARANCE)
            new = self.dialog(new=self.league())
            new.add_buttons(QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel))
            self.assertEqual(new.navigation.currentRow(), d.GENERAL)
            self.assertFalse(hasattr(new, "previous_button"))
            self.assertEqual(studio.load_settings()[d.SECTION_SETTING], "Appearance")
            app.settings[d.SECTION_SETTING] = "Former section"
            self.assertEqual(self.dialog(self.league()).navigation.currentRow(), d.GENERAL)
            self.assertNotIn(d.SECTION_SETTING, self.project.recipe)

    def test_filtered_editor_navigation_validates_and_saves_individual_undo_steps(self):
        self.project.recipe["leagues"] = [
            self.league(name="Visible A"), self.league(name="Hidden"),
            self.league(name="Visible B", clubs=20), self.league(name="Visible C", season="august"),
        ]
        self.project.recipe["league_order"] = ["oVisible B", "oHidden", "oVisible A", "oVisible C"]
        self.project._forget()
        game = SimpleNamespace(folder="", ok=lambda: False)
        pages = {}
        app = SimpleNamespace(project=self.project, game=game, settings={}, say=lambda *a: None,
                              pages=pages, page=pages.get, open_page=lambda _page: None)
        self.project.app = app
        pages["NewLeagues"] = new_leagues = UI.NewLeagues(app)
        page = league_page.Leagues(app)
        self.addCleanup(new_leagues.close)
        self.addCleanup(page.close)
        page.show()
        page.search.setText("Visible")
        page._find.stop()
        page.fill()
        self.assertEqual(page.visible_edit_order(), [2, 0, 3])
        self.assertTrue(page.show_key("oVisible B"))
        visits = []

        def visit(d):
            visits.append(d.orig["name"])
            if len(visits) == 1:
                self.assertFalse(d.previous_button.isEnabled())
                self.assertTrue(d.next_button.isEnabled())
                self.assertIn("Save changes", d.next_button.toolTip())
                d.navigation.setCurrentRow(d.APPEARANCE)
                d.legs.setValue(UI.B.LEGS_MAX)
                d.next_button.click()
                self.assertEqual(d.result(), QDialog.Rejected)
                self.assertEqual(d.navigation.currentRow(), d.FORMAT)
                self.assertFalse(self.project.can_undo())
                d.legs.setValue(2)
                d.name.setText("No longer matches")
                d.navigation.setCurrentRow(d.CUPS)
                d.next_button.click()
            elif len(visits) == 2:
                self.assertEqual(d.navigation.currentRow(), d.CUPS)
                self.assertEqual(page.visible_edit_order(), [0, 3])
                self.assertFalse(d.previous_button.isEnabled())
                d.cup.setChecked(True)
                d.next_button.click()
            elif len(visits) == 3:
                self.assertFalse(d.next_button.isEnabled())
                d.previous_button.click()
            else:
                self.assertTrue(d.cup.isChecked())
                d.cup.setChecked(False)
                d.reject()
            return d.result()

        with patch.object(UI.LeagueDialog, "exec", visit):
            page.on_ours("edit")
        self.assertEqual(visits, ["Visible B", "Visible A", "Visible C", "Visible A"])
        self.assertTrue(self.project.recipe["leagues"][0]["cup"])
        self.assertEqual(self.project.recipe["leagues"][3]["season"], "august")
        self.assertTrue(self.project.undo())
        self.assertNotIn("cup", self.project.recipe["leagues"][0])
        self.assertEqual(self.project.recipe["leagues"][2]["name"], "No longer matches")
        self.assertTrue(self.project.undo())
        self.assertEqual(self.project.recipe["leagues"][2]["name"], "Visible B")
        self.assertFalse(self.project.can_undo())

    def test_resize_and_uncached_newlife_refill_share_an_undo_step(self):
        league = self.league(newlife={"clubs": [0] * 12 + [123]})
        self.project.recipe["leagues"] = [league]
        self.project.base = "offline-tables"
        self.project._forget()
        app = SimpleNamespace(project=self.project, game=SimpleNamespace(folder="", ok=lambda: False),
                              settings={}, pages={}, page=lambda _page: None, busy=lambda *_: None,
                              say=lambda *_: None, open_page=lambda _page: None)
        page = UI.NewLeagues(app)
        self.addCleanup(page.close)
        page.refresh()
        page.tree.setCurrentItem(page.tree.topLevelItem(0))

        def grow(d):
            d.clubs.setValue(13)
            d.ok()
            return d.result()

        def refill(recipe, _release, source, places, _info):
            self.assertEqual(places, [12])
            recipe["players"][source["name"] + "/12"] = {"name": "Restored squad"}
            return ["Restored club"]

        with TemporaryDirectory() as tmp, patch.object(UI.LeagueDialog, "exec", grow), \
                patch.object(UI.N, "Release", return_value=object()) as load, \
                patch.object(UI.N, "refill", side_effect=refill), patch.object(UI.B, "game_info"):
            app.settings["newlife"] = tmp
            page.edit()
        load.assert_called_once()
        self.assertEqual(self.project.recipe["leagues"][0]["clubs"], 13)
        self.assertIn(league["name"] + "/12", self.project.recipe["players"])
        self.assertTrue(self.project.undo())
        self.assertEqual(self.project.recipe["leagues"][0]["clubs"], 12)
        self.assertNotIn(league["name"] + "/12", self.project.recipe["players"])
        self.assertFalse(self.project.can_undo())

    def test_navigation_header_and_cancel_on_a_small_screen(self):
        league = self.league()
        self.project.recipe["leagues"] = [league]
        before = deepcopy(self.project.recipe)
        d = self.dialog(league)
        d.setStyleSheet(theme.qss())
        buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        d.add_buttons(buttons)
        d.resize(640, 385)
        d.show()
        qa.processEvents()
        self.assertEqual([d.navigation.item(i).text() for i in range(d.navigation.count())], list(d.SECTIONS))
        d.name.setText("New name")
        d.clubs.setValue(13)
        for i in range(7):
            d.navigation.setCurrentRow(i)
            qa.processEvents()
            self.assertEqual(d.stack.currentIndex(), i)
            self.assertTrue(buttons.button(QDialogButtonBox.Ok).isVisible())
            self.assertLessEqual(d.height(), 385)
            self.assertLessEqual(d.width(), 640)
            self.assertEqual(d.stack.currentWidget().horizontalScrollBar().maximum(), 0, d.SECTIONS[i])
        self.assertEqual(d.summary_name.text(), "New name")
        self.assertIn("Division 1", d.summary_details.text())
        self.assertIn("13 clubs", d.summary_details.text())
        d.navigation.setCurrentRow(d.GENERAL)
        self.assertEqual(d.name.text(), "New name")
        d.reject()
        self.assertEqual(self.project.recipe, before)

    def test_header_uses_shared_flag_resolver_and_ignores_stale_results(self):
        self.project.app = SimpleNamespace(game=SimpleNamespace(folder="offline-fixture"))
        self.project.base = "offline-tables"
        d = self.dialog(self.league())
        requests = []
        with TemporaryDirectory() as tmp:
            png = Path(tmp) / "flag.png"
            picture = QImage(24, 15, QImage.Format_RGB32)
            picture.fill(Qt.green)
            self.assertTrue(picture.save(str(png)))
            with patch.object(UI, "run_job", side_effect=lambda job, ready, failed: requests.append((job, ready))), \
                    patch.object(UI.gamecrest, "country_flags", return_value={"England": png.read_bytes()}) as flags:
                d.show()
                d.flag_timer.stop()
                d.load_country_flag()
                job, ready = requests[-1]
                data = job(None)
                self.assertEqual(flags.call_args.args[2], {"England": 0})
                d.country.setCurrentText("Chile")
                ready(data)
                self.assertTrue(d.summary_flag.isHidden())
                d.country.setCurrentText("England")
                d.flag_timer.stop()
                d.load_country_flag()
                job, ready = requests[-1]
                ready(job(None))
                self.assertFalse(d.summary_flag.pixmap().isNull())
                self.assertFalse(d.flag.view.pixmap().isNull())
                self.assertEqual(d.flag.note.text(), "Default game flag")
                self.assertFalse(flags.call_args.kwargs["include_world"])

    def test_default_flag_excludes_the_current_world_layer(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            sider = root / "SiderAddons"
            world = sider / "livecpk" / "_FL26World"
            rel = Path(gamecrest.FLAG) / "flag_001.png"
            for folder, color in ((root, Qt.blue), (world, Qt.red)):
                (folder / rel.parent).mkdir(parents=True)
                image = QImage(24, 15, QImage.Format_RGB32)
                image.fill(color)
                self.assertTrue(image.save(str(folder / rel)))
            (sider / "sider.ini").write_text('cpk.root = "./livecpk/_FL26World"\n', encoding="utf-8")
            game = SimpleNamespace(folder=str(root), sider_dir=str(sider), livecpk_dir=str(world.parent))
            args = (game, None, {"England": 1}, world.name)
            installed = gamecrest.country_flags(*args)["England"]
            default = gamecrest.country_flags(*args, include_world=False)["England"]
            self.assertNotEqual(installed, default)
            self.assertEqual(QImage.fromData(default).pixelColor(0, 0), QImage(str(root / rel)).pixelColor(0, 0))

    def test_upper_league_picker_filters_searches_and_protects_hierarchy(self):
        england = self.league(name="English Premier")
        chile = self.league(name="División Primera", country="Chile")
        current = self.league(name="English Second", above=chile["name"])
        child = self.league(name="Direct child", above=current["name"])
        grandchild = self.league(name="Grandchild", above=child["name"])
        invalid = self.league(name="Invalid cycle", above="Invalid cycle")
        loose = self.league(name="Group only", others="europe")
        exhibition = self.league(name="Exhibition only", exhibition=True)
        self.project.recipe["leagues"] = [england, chile, current, child, grandchild, invalid, loose, exhibition]
        d = self.dialog(current)
        self.assertEqual(d.above.currentData(), chile["name"])
        self.assertEqual(set(d.above.candidates), {england["name"], chile["name"]})
        picker = UI.LeagueAboveDialog(d.above)
        self.addCleanup(picker.close)
        def visible():
            return {item.text(1) for item, _country, _key in picker.rows if not item.isHidden()}
        self.assertEqual(visible(), {england["name"], chile["name"]})   # saved cross-country link
        picker.search.setText("chile division")
        self.assertEqual(visible(), {chile["name"]})
        picker.search.setText("no matches")
        self.assertFalse(picker.buttons.button(QDialogButtonBox.Ok).isEnabled())
        self.assertFalse(picker.top.isHidden())
        picker.reject()
        self.assertEqual(d.above.currentData(), chile["name"])

        d.country.setCurrentText("Chile")
        picker = UI.LeagueAboveDialog(d.above)
        self.addCleanup(picker.close)
        self.assertEqual(visible(), {chile["name"]})
        picker.other.setChecked(True)
        self.assertEqual(visible(), {chile["name"], england["name"]})
        picker.search.setText("england premier")
        self.assertEqual(visible(), {england["name"]})
        picker.choose()
        self.assertEqual(picker.choice, england["name"])
        with patch.object(UI.LeagueAboveDialog, "exec", lambda dialog: (dialog.choose_top(), dialog.result())[1]):
            d.above.showPopup()
        self.assertIsNone(d.above.currentData())

    def test_upper_league_picker_uses_native_country_tiers_and_flags(self):
        self.project.parents = [(17, "Original Championship")]
        self.project.parent_tiers = {17: 2}
        self.project.split_of = {17: 41}
        self.project.base = "offline-tables"
        self.project.app = SimpleNamespace(game=SimpleNamespace(folder="offline-game"))
        d = self.dialog(new=self.league())
        with TemporaryDirectory() as tmp:
            flag = Path(tmp) / "flag.png"
            image = QImage(25, 16, QImage.Format_RGB32)
            image.fill(Qt.green)
            self.assertTrue(image.save(str(flag)))
            def inline(job, ready, failed):
                ready(job(None))
            with patch.object(UI, "run_job", side_effect=inline), \
                    patch.object(UI.B, "game_league_countries", return_value={41: "England"}), \
                    patch.object(UI.gamecrest, "country_flags", return_value={"England": flag.read_bytes()}):
                picker = UI.LeagueAboveDialog(d.above)
        self.addCleanup(picker.close)
        item = picker.table.topLevelItem(0)
        self.assertFalse(item.isHidden())
        self.assertEqual([item.text(i) for i in (1, 2, 3)], ["Original Championship", "England", "D2"])
        self.assertFalse(item.icon(0).isNull())
        picker.choose()
        self.assertEqual(picker.choice, 17)

    def test_promotion_preview_and_pyramid_fit(self):
        upper = self.league(name="A long league name for the division above " * 3)
        sibling = self.league(name="Group B", above=upper["name"], clubs=16)
        current = self.league(name="Group A", above=upper["name"], exchange=3)
        child = self.league(name="Regional Group", above=current["name"], exchange=2)
        self.project.recipe["leagues"] = [upper, sibling, current, child]
        d = self.dialog(current)
        d.setStyleSheet(theme.qss())
        d.show()
        d.navigation.setCurrentRow(d.PYRAMID)
        scroll = d.stack.currentWidget()

        def assert_fits(widget):
            scroll.ensureWidgetVisible(widget, 0, 0)
            qa.processEvents()
            self.assertTrue(widget.isVisibleTo(d), widget.objectName())
            self.assertTrue(widget.parentWidget().rect().contains(widget.geometry()), widget.objectName())
            self.assertGreaterEqual(widget.height(), widget.minimumSizeHint().height(), widget.objectName())
            if widget.hasHeightForWidth():
                self.assertGreaterEqual(widget.height(), widget.heightForWidth(widget.width()), widget.objectName())
            if widget.focusPolicy() != Qt.NoFocus:
                point = widget.mapTo(scroll.viewport(), widget.rect().center())
                if not scroll.viewport().rect().contains(point):
                    bar = scroll.verticalScrollBar()
                    bar.setValue(bar.value() + point.y() - scroll.viewport().height() // 2)
                    qa.processEvents()
                    point = widget.mapTo(scroll.viewport(), widget.rect().center())
                self.assertTrue(scroll.viewport().rect().contains(point), widget.accessibleName() or widget.objectName())

        self.assertEqual(d.division_exchange.down, 2)
        self.assertTrue(d.relegate.isHidden())
        d.relegation_mode.setCurrentIndex(d.relegation_mode.findData(True))
        d.relegate.setValue(1)
        self.assertIn("Fixed: 1. Effective: 2.", d.pyramid_warning.text())
        self.assertIn("Set how many clubs", d.relegation_note.text())
        self.assertIn("sets the exchange in both modes", d.relegation_note.text())
        d.relegation_mode.setCurrentIndex(d.relegation_mode.findData(False))
        self.assertTrue(d.relegate.isHidden())
        self.assertIsNone(d.fixed_relegation())
        self.assertIn("lower league's promotion count sets the exchange", d.relegation_note.text())

        for width, height in ((640, 385), (850, 640), (1100, 720)):
            with self.subTest(width=width):
                d.resize(width, height)
                qa.processEvents()
                mode = d.relegation_mode
                panel = d.relegation_controls
                pos = mode.mapTo(panel, mode.rect().topLeft())
                mode_width = mode.width()
                mode.setCurrentIndex(mode.findData(True))
                qa.processEvents()
                self.assertEqual(mode.mapTo(panel, mode.rect().topLeft()), pos)
                self.assertEqual(mode.width(), mode_width)
                count_pos = d.relegate.mapTo(panel, d.relegate.rect().center())
                mode_pos = mode.mapTo(panel, mode.rect().center())
                self.assertLessEqual(abs(count_pos.y() - mode_pos.y()), 2)
                self.assertLessEqual(d.relegate.mapTo(panel, d.relegate.rect().topLeft()).x() - pos.x() - mode_width, 6)
                assert_fits(d.relegate)
                mode.setCurrentIndex(mode.findData(False))
                d.promo_kind.setCurrentIndex(d.promo_kind.findData("places"))
                d.promo_from.setValue(2)
                d.promo_to.setValue(5)
                d.promo_with.setText("Group B")
                qa.processEvents()
                self.assertFalse(d.playoff_warning.isVisible())
                self.assertIn("2 direct + 1 play-off", d.exchange_note.text())
                self.assertEqual(d.promotion_logo_title.text(), "Promotion play-off logo")
                self.assertIn("play-off eligibility", self.playoff_outcomes(d)[2])
                self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                for field in (d.promo_kind, d.promo_from, d.promo_to, d.promo_with, d.playoff_preview,
                              d.promotion_logo_note, *d.promotion_logo_panel.findChildren(QPushButton)):
                    assert_fits(field)
                preview_bottom = d.playoff_preview.layout().itemAt(d.playoff_preview.layout().count() - 1).widget()
                self.assertTrue(d.playoff_preview.rect().contains(preview_bottom.geometry()))
                self.assertIs(d.promotion_logo_panel.parentWidget(), d.playoff_controls)
                self.assertGreater(d.promotion_logo_panel.y(), d.playoff_preview.geometry().bottom())
                self.assertTrue(d.playoff_controls.rect().contains(d.promotion_logo_panel.geometry()))
                d.promo_kind.setCurrentIndex(d.promo_kind.findData("tie"))
                qa.processEvents()
                self.assertEqual(d.promotion_logo_title.text(), "Relegation play-off logo")
                self.assertIn("Upper division opponent", self.playoff_outcomes(d)[-1])
                self.assertTrue(d.promo_positions.isHidden())
                assert_fits(d.playoff_preview)
                d.promo_kind.setCurrentIndex(0)
                qa.processEvents()
                self.assertTrue(d.playoff_preview.isHidden())
                self.assertTrue(d.promotion_logo_panel.isHidden())
                self.assertIn("standings decide", d.playoff_note.text())
        d.promo_kind.setCurrentIndex(d.promo_kind.findData("places"))
        d.promo_with.setText("Unlinked Group")
        self.assertIn("Additional groups must be in this division", d.playoff_warning.text())
        d.ap.setChecked(True)
        self.assertIn("format or season", d.playoff_warning.text())
        d.promo_kind.setCurrentIndex(0)
        d.po.setCurrentIndex(d.po.findData(4))
        qa.processEvents()
        self.assertEqual(d.promotion_logo_title.text(), "Tournament play-off logo")
        self.assertFalse(d.promotion_logo_panel.isHidden())

    @staticmethod
    def playoff_outcomes(dialog):
        layout = dialog.playoff_preview.layout()
        return [layout.itemAt(i).widget().layout().itemAt(1).widget().text() for i in range(layout.count())]

    def test_parallel_groups_preview_updates_with_the_parent_and_name(self):
        first = self.league(name="First Division")
        other = self.league(name="Other First Division")
        edited = self.league(name="Second North", above=first["name"])
        sibling = self.league(name="Second South", above=first["name"])
        children = [self.league(name="Third " + group, above=edited["name"], exchange=1)
                    for group in ("North", "South", "East")]
        children[0]["zone_clubs"] = ["Home club"]
        children[1]["playoff"] = {"tie": True}
        self.project.recipe["leagues"] = [first, other, edited, sibling, *children]
        d = self.dialog(edited)

        def row_text():
            return " ".join(label.text() for _logo, *labels in d.pyramid_rows.values() for label in labels)

        for name in ("First Division", "Second North", "Second South", "Third North", "Third South", "Third East"):
            self.assertIn(name, row_text())
        self.assertIn("D3", row_text())
        total = list(d.pyramid_totals.values())[-1]
        self.assertIn("Combined:", total.text())
        self.assertIn("2 direct", total.text())
        self.assertIn("1 via play-off", total.text())
        self.assertIn(theme.GOOD, total.text())
        self.assertIn(theme.ACCENT, total.text())
        self.assertIn("Regional assignments configured", row_text())
        self.assertIn("remaining places evenly", d.relegation_note.text())
        self.assertEqual(d.division_exchange.down, 3)
        d.show()
        d.navigation.setCurrentRow(d.PYRAMID)
        bands = d.division_overview.findChildren(UI.DivisionBand)
        self.assertEqual([len(band.cards) for band in bands], [1, 2, 3])
        for width, expected_columns in ((640, 2), (1100, 3), (640, 2)):
            d.resize(width, 500)
            qa.processEvents()
            self.assertEqual(bands[-1].columns, expected_columns)
            for band in bands:
                self.assertTrue(all(band.rect().contains(card.geometry()) for card in band.cards))
        d.relegation_mode.setCurrentIndex(1)
        d.relegate.setValue(2)
        self.assertIsNone(d.division_exchange.down)
        self.assertIn("groups send 3 clubs up", d.pyramid_warning.text())
        d.relegate.setValue(3)
        self.assertEqual(d.division_exchange.down, 3)
        self.assertTrue(d.pyramid_warning.isHidden())
        d.relegation_mode.setCurrentIndex(0)
        d.above.setCurrentIndex(d.above.findData(other["name"]))
        self.assertNotIn("Second South", row_text())
        self.assertIn("Other First Division", row_text())
        self.assertIn("Third North", row_text())
        d.name.setText("New name")
        self.assertIn("New name", row_text())
        self.assertEqual(edited["above"], first["name"])
        d.above.setCurrentIndex(0)
        self.assertNotIn("Upper division", row_text())
        self.assertIn("D1", row_text())

    def test_promotion_preview_keeps_planner_balancing_and_recipe_values(self):
        top = self.league(name="First Division")
        north = self.league(name="Second North", above=top["name"], relegate=1)
        south = self.league(name="Second South", above=top["name"])
        groups = [self.league(name=f"Third {i}", above=parent["name"], exchange=count)
                  for i, (parent, count) in enumerate(((north, 1), (north, 1), (south, 2)))]
        self.project.recipe["leagues"] = [top, north, south, *groups]
        saved = deepcopy(south)
        d = self.dialog(south)
        self.assertEqual(d.division_exchange.down, 3)
        d.ok()
        self.assertEqual(d.result(), QDialog.Accepted, d.validation_message.text())
        self.assertEqual(d.league, saved)
        d = self.dialog(south)
        d.relegation_mode.setCurrentIndex(1)
        d.relegate.setValue(3)
        d.ok()
        self.assertEqual(d.league["relegate"], 3)
        self.project.recipe["leagues"][2] = d.league
        d = self.dialog(d.league)
        self.assertEqual(d.fixed_relegation(), 3)
        d.relegation_mode.setCurrentIndex(0)
        d.ok()
        self.assertEqual(d.result(), QDialog.Accepted, d.validation_message.text())
        self.assertNotIn("relegate", d.league)
        bottom = self.dialog(groups[0])
        self.assertTrue(bottom.relegation_controls.isHidden())
        self.assertEqual(bottom.division_exchange.rows[bottom.division_exchange.current]["tier"], 3)
        for fl27 in (False, True):
            with self.subTest(fl27=fl27):
                top["season"] = "calendar"
                d = self.dialog(self.project.recipe["leagues"][2], fl27=fl27)
                self.assertEqual(d.division_exchange.down, 3 if fl27 else None)

    def test_promotion_overview_uses_cached_league_artwork(self):
        with TemporaryDirectory() as tmp:
            picture = Path(tmp) / "league.png"
            image = QImage(22, 22, QImage.Format_RGB32)
            image.fill(Qt.green)
            self.assertTrue(image.save(str(picture)))
            a = self.league(name="Lower North", above="17", logo=str(picture))
            b = self.league(name="Lower South", above=17, logo="missing-original.png")
            self.project.recipe["leagues"] = [a, b]
            self.project.parents = [(17, "Shipped upper league")]
            self.project.parent_tiers = {17: 1}
            self.project.game_lgs = [(17, 40, "Shipped upper league", list(range(18)))]
            d = self.dialog(a)
            d.app = SimpleNamespace(game=SimpleNamespace(ok=lambda: True, livecpk_dir=tmp))
            stock = SimpleNamespace(preview=lambda cid, size: UI.pixmap(str(picture), size) if cid == 40 else None)
            saved = deepcopy(self.project.recipe)
            with patch.object(UI.league_artwork, "for_game", return_value=stock), \
                    patch.object(UI, "built_plan", return_value={"leagues": [{"name": b["name"], "cid": 100}]}), \
                    patch.object(UI, "world_logo", side_effect=lambda _directory, cid: str(picture) if cid == 100 else None), \
                    patch.object(UI.B, "plan", side_effect=AssertionError("Full planner called")):
                d.navigation.setCurrentRow(d.PYRAMID)
                d.exchange.setValue(2)
                self.assertEqual(d.division_exchange.effective_down(17), 5)
                for rid, (logo, _name, _details) in d.pyramid_rows.items():
                    with self.subTest(rid=rid):
                        self.assertFalse(logo.isHidden())
                        self.assertFalse(logo.pixmap().isNull())
            self.assertEqual(self.project.recipe, saved)

    def test_localized_sections_and_qualification_labels(self):
        try:
            for code in ("es", "fr", "hr", "pt"):
                with self.subTest(language=code):
                    i18n.set_language(code)
                    d = self.dialog(self.league(country="Nigeria"))
                    d.setStyleSheet(theme.qss())
                    d.resize(640, 385)
                    d.show()
                    d.navigation.setCurrentRow(d.QUALIFICATION)
                    qa.processEvents()
                    self.assertEqual(d.stack.currentWidget().horizontalScrollBar().maximum(), 0)
                    self.assertNotEqual(d.navigation.item(d.FORMAT).text(), "League format")
                    self.assertNotEqual(d.navigation.item(d.QUALIFICATION).text(), "Continental qualification")
                    self.assertNotEqual(d.format_note.text(), "22 matches per club, 22 matchdays")
        finally:
            i18n.set_language("en")

    def test_apertura_panels_render_and_scroll_in_all_languages(self):
        league = self.league(country="Chile", season="calendar",
                             apertura={"playoff": 8, "playoff_format": "groups", "grand_final": True})
        self.addCleanup(i18n.set_language, "en")
        for language, _label in i18n.LANGUAGES:
            i18n.set_language(language)
            d = self.dialog(league)
            d.setStyleSheet(theme.qss())
            d.show()
            d.navigation.setCurrentRow(d.FORMAT)
            scroll = d.stack.currentWidget()
            for width, height in ((640, 385), (850, 640), (1120, 760)):
                with self.subTest(language=language, width=width):
                    d.resize(width, height)
                    qa.processEvents()
                    viewport = scroll.viewport()
                    scrollbar = scroll.verticalScrollBar()
                    self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                    for field in (d.fa_logo, d.fc_logo, d.gf_logo):
                        buttons = field.findChildren(QPushButton)
                        self.assertEqual(buttons[0].mapTo(field, buttons[0].rect().topLeft()).y(),
                                         buttons[1].mapTo(field, buttons[1].rect().topLeft()).y())
                        self.assertGreaterEqual(field.note.height(), field.note.heightForWidth(field.note.width()))
                        self.assertTrue(field.rect().contains(field.note.mapTo(field, field.note.rect().bottomRight())))
                    for panel in (*d.ap_panels, d.caldays_row):
                        self.assertTrue(panel.isVisible())
                        for label in panel.findChildren(QLabel):
                            if label.isVisible() and label.wordWrap() and label.text():
                                self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()), label.text())
                                bottom = label.mapTo(viewport, label.rect().bottomLeft())
                                scrollbar.setValue(scrollbar.value() + bottom.y() - viewport.height() + 1)
                                self.assertTrue(viewport.rect().contains(label.mapTo(viewport, label.rect().bottomLeft())))
                        self.assertFalse(viewport.grab().isNull())
            if language == "en":
                self.assertEqual(d.format_note.text(), "Each tournament: 11 matches per club, 11 matchdays\n"
                                 "Total: 22 matches per club, 22 matchdays\n"
                                 "Play-offs add matches for clubs that qualify.")
                d.po.setCurrentIndex(d.po.findData(4))
                self.assertFalse(d.ap_playoff_format.isVisible())
                self.assertTrue(all(panel.isVisible() for panel in d.ap_tournament_panels))
                self.assertTrue(all(not panel.isVisible() for panel in d.ap_tournament_finals))
                self.assertTrue(d.ap_grand_requirement.isVisible())
                d.po.setCurrentIndex(d.po.findData(0))
                self.assertTrue(all(not panel.isVisible() for panel in d.ap_tournament_panels))
                d.season.setCurrentIndex(d.season.findData("august"))
                self.assertFalse(d.caldays_row.isVisible())
            d.close()

    def test_format_panel_layouts_at_both_sizes(self):
        self.addCleanup(i18n.set_language, "en")
        for language, _label in i18n.LANGUAGES:
            i18n.set_language(language)
            d = self.dialog(self.league())
            d.setStyleSheet(theme.qss())
            d.show()
            d.navigation.setCurrentRow(d.FORMAT)
            scroll = d.stack.currentWidget()
            for button, panels in ((d.rr, (d.regular_panel, d.calendar_panel)),
                                   (d.split, (d.regular_panel, d.split_panel, d.calendar_panel)),
                                   (d.ap, (*d.ap_panels, d.calendar_panel))):
                button.setChecked(True)
                for width, height in ((640, 385), (850, 640), (1120, 760)):
                    with self.subTest(language=language, format=button.text(), width=width):
                        d.resize(width, height)
                        qa.processEvents()
                        self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                        for panel in panels:
                            self.assertTrue(panel.isVisible())
                            scroll.ensureWidgetVisible(panel, 0, 0)
                            for label in panel.findChildren(QLabel):
                                if label.isVisible() and label.wordWrap() and label.text():
                                    self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()))
                            self.assertFalse(scroll.viewport().grab().isNull())
                        if button is d.ap:
                            self.assertTrue(all(not panel.isVisible() for panel in d.ap_tournament_finals))
                            self.assertFalse(d.ap_grand_fields.isVisible())
            d.close()

    def test_calendar_overrides_modes_dates_and_format_changes(self):
        league = self.league(country="Chile", clubs=14, season="calendar", cup=True, supercup=True,
                             apertura={"playoff": 8, "playoff_format": "groups", "grand_final": True})
        d = self.dialog(league)
        editor = d.calendar_editor
        self.assertFalse(editor.mode.currentData())
        self.assertEqual(d.calendar_days_value(), {})
        self.assertEqual(editor.phases["apertura"], 13)
        self.assertEqual(editor.phases["groups_apertura"], 6)
        self.assertNotIn("cup", editor.phases)
        self.assertNotIn("supercup", editor.phases)
        self.assertEqual(d.cup_calendar.phases, {"cup": 7})
        self.assertEqual(d.supercup_calendar.phases, {"supercup": 1})
        d.ok()
        self.assertNotIn("calendar_days", d.league)

        d = self.dialog(dict(league, calendar_days={"final_apertura": [157], "grand_final": [342, 345]}))
        editor = d.calendar_editor
        self.assertTrue(editor.mode.currentData())
        edit = lambda key: editor.phase_buttons[key].click()
        edit("final_apertura")
        self.assertEqual(editor.date_fields[0].date(), QDate(2026, 6, 7))
        editor.date_fields[0].setDate(QDate(2026, 2, 29))
        self.assertTrue(editor.date_fields[0].date().isValid())
        editor.date_fields[0].setDate(QDate(2026, 6, 8))
        editor.apply_dates.click()
        self.assertEqual(d.calendar_days_value()["final_apertura"], [158])
        edit("grand_final")
        first, second = editor.date_fields
        second.setDate(first.date())
        self.assertFalse(editor.apply_dates.isEnabled())
        second.setDate(QDate(2026, 12, 13))
        self.assertTrue(editor.apply_dates.isEnabled())
        editor.apply_dates.click()
        self.assertEqual(d.calendar_days_value()["grand_final"], [342, 346])
        d.po_fmt.setCurrentIndex(d.po_fmt.findData("knockout"))
        self.assertEqual(len(editor.phases), 0)
        self.assertEqual(d.calendar_days_value()["final_apertura"], [158])
        d.po_fmt.setCurrentIndex(d.po_fmt.findData("groups"))
        self.assertGreater(len(editor.phases), 0)
        d.supercup.setChecked(False)
        self.assertEqual(len(d.supercup_calendar.phases), 0)
        editor.remove_phase("grand_final")
        self.assertEqual(d.calendar_days_value(), {"final_apertura": [158]})
        editor.reset_button.click()
        self.assertFalse(editor.mode.currentData())
        self.assertEqual(d.calendar_days_value(), {})

    def test_domestic_calendar_overrides_are_in_cups_and_reset_independently(self):
        saved = {"final_apertura": [157], "cup": [65, 107, 149, 191, 233, 275, 317], "supercup": [27]}
        league = self.league(country="Chile", clubs=14, season="calendar", cup=True, supercup=True,
                             apertura={"playoff": 8, "playoff_format": "groups", "grand_final": True},
                             calendar_days=saved)
        d = self.dialog(league)
        d.setStyleSheet(theme.qss())
        d.show()
        d.navigation.setCurrentRow(d.CUPS)
        d.supercup_calendar.phase_buttons["supercup"].click()
        scroll = d.stack.currentWidget()
        for width, height in ((640, 385), (850, 640), (1120, 760)):
            with self.subTest(width=width):
                d.resize(width, height)
                qa.processEvents()
                self.assertTrue(d.cup_calendar.isVisible())
                self.assertTrue(d.supercup_calendar.isVisible())
                field = d.supercup_calendar.date_fields[0]
                scroll.ensureWidgetVisible(field)
                viewport = scroll.viewport()
                hit = viewport.childAt(field.mapTo(viewport, field.rect().center()))
                self.assertTrue(hit is field or hit is not None and field.isAncestorOf(hit))
                self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                self.assertFalse(viewport.grab().isNull())
        d.supercup_calendar.cancel_dates.click()
        d.calendar_editor.reset_button.click()
        self.assertEqual(d.calendar_days_value(), {key: saved[key] for key in ("cup", "supercup")})
        d.cup_calendar.reset_button.click()
        self.assertEqual(d.calendar_days_value(), {"supercup": [27]})
        d.cup.setChecked(False)
        self.assertEqual(len(d.supercup_calendar.phases), 0)
        self.assertEqual(d.calendar_days_value(), {"supercup": [27]})
        d.supercup_calendar.reset_button.click()
        self.assertEqual(d.calendar_days_value(), {})
        d = self.dialog(league)
        d.ok()
        self.assertEqual(d.league["calendar_days"], saved)

    def test_scheduling_table_stays_readable_after_edit_transitions(self):
        self.project.parents = [(17, "Second Division")]
        self.project.parent_tiers = {17: 2}
        calendar = self.league(country="Chile", clubs=14, season="calendar", cup=True, supercup=True,
                               apertura={"playoff": 8, "playoff_format": "groups", "grand_final": True},
                               calendar_days={"final_apertura": [157], "cup": [65, 107, 149, 191, 233, 275, 317],
                                              "supercup": [27]})
        cases = ((calendar, "calendar_editor", "final_apertura"), (calendar, "cup_calendar", "cup"),
                 (calendar, "supercup_calendar", "supercup"),
                 (self.league(league_cup=True), "lcup_days", "cup"),
                 (self.league(above="17", trophy=True), "trophy_days", "cup"))
        for league, attribute, phase in cases:
            d = self.dialog(league)
            d.setStyleSheet(theme.qss())
            d.resize(640, 385)
            d.show()
            d.navigation.setCurrentRow(d.FORMAT if attribute == "calendar_editor" else d.CUPS)
            editor = getattr(d, attribute)
            scroll = d.stack.currentWidget()
            editor.mode.setCurrentIndex(1)
            saved = editor.value()

            def check_table():
                qa.processEvents()
                table = editor.overview
                scroll.ensureWidgetVisible(table)
                qa.processEvents()
                self.assertFalse(editor.editor.isVisible())
                self.assertTrue(table.isVisible())
                self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                for button in editor.phase_buttons.values():
                    self.assertTrue(button.isEnabled())
                    self.assertGreaterEqual(button.height(), button.minimumSizeHint().height())
                    for bounds in (table, editor.custom, editor):
                        self.assertTrue(bounds.rect().contains(button.mapTo(bounds, button.rect().bottomRight())),
                                        (attribute, bounds.size(), button.mapTo(bounds, button.rect().bottomRight())))
                for label in table.findChildren(QLabel):
                    if label.isVisible():
                        self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()))
                if attribute != "calendar_editor":
                    column = d.forms[d.CUPS]
                    for i in range(column.indexOf(editor) + 1, column.count()):
                        item = column.itemAt(i)
                        if not item.isEmpty():
                            self.assertGreater(item.geometry().top(), editor.geometry().bottom())
                            break
                    divider = d.cup_form(d.finals_presentation_heading).itemAt(
                        d.cup_form(d.finals_presentation_heading).getWidgetPosition(d.finals_presentation_heading)[0] - 1,
                        UI.QFormLayout.ItemRole.SpanningRole).widget()
                    self.assertGreater(divider.geometry().top(), editor.geometry().bottom())
                button = editor.phase_buttons[phase]
                scroll.ensureWidgetVisible(button)
                qa.processEvents()
                viewport = scroll.viewport()
                hit = viewport.childAt(button.mapTo(viewport, button.rect().center()))
                self.assertIs(hit, button)
                self.assertFalse(viewport.grab().isNull())

            for width, height in ((640, 385), (830, 470), (1010, 470)):
                with self.subTest(attribute=attribute, width=width):
                    d.resize(width, height)
                    check_table()
                    for _ in range(2):
                        editor.phase_buttons[phase].click()
                        qa.processEvents()
                        self.assertTrue(editor.editor.isVisible())
                        for date in editor.date_fields:
                            scroll.ensureWidgetVisible(date)
                            viewport = scroll.viewport()
                            hit = viewport.childAt(date.mapTo(viewport, date.rect().center()))
                            self.assertTrue(hit is date or hit is not None and date.isAncestorOf(hit))
                        editor.cancel_dates.click()
                        check_table()
                        self.assertEqual(editor.value(), saved)
                    editor.phase_buttons[phase].click()
                    self.assertTrue(editor.apply_dates.isEnabled())
                    editor.apply_dates.click()
                    check_table()
                    saved = editor.value()
                    editor.mode.setCurrentIndex(0)
                    qa.processEvents()
                    self.assertFalse(editor.overview.isVisible())
                    editor.mode.setCurrentIndex(1)
                    check_table()
                    self.assertEqual(editor.value(), saved)
                    editor.reset_button.click()
                    qa.processEvents()
                    self.assertFalse(editor.overview.isVisible())
                    self.assertFalse(editor.value())
                    editor.mode.setCurrentIndex(1)
                    check_table()
                    saved = editor.value()
            d.close()
            qa.processEvents()
            d = self.dialog(league)
            d.show()
            d.navigation.setCurrentRow(d.FORMAT if attribute == "calendar_editor" else d.CUPS)
            editor = getattr(d, attribute)
            scroll = d.stack.currentWidget()
            editor.mode.setCurrentIndex(1)
            check_table()
            d.close()

    def test_domestic_calendar_visibility_follows_unsaved_format_and_cups(self):
        d = self.dialog(self.league(country="Chile", clubs=14))
        d.show()
        d.navigation.setCurrentRow(d.CUPS)
        self.assertTrue(d.cup_calendar.isVisible())
        self.assertIn("Enable the national cup", d.cup_calendar.note.text())
        d.cup.setChecked(True)
        d.supercup.setChecked(True)
        self.assertFalse(d.cup_calendar.mode.isEnabled())
        self.assertIn("Apertura", d.cup_calendar.note.text())
        d.ap.setChecked(True)
        d.season.setCurrentIndex(d.season.findData("calendar"))
        d.po_fmt.setCurrentIndex(d.po_fmt.findData("groups"))
        d.gf.setCurrentIndex(d.gf.findData("two_legs"))
        qa.processEvents()
        self.assertTrue(d.cup_calendar.mode.isEnabled())
        self.assertTrue(d.supercup_calendar.mode.isEnabled())
        for editor, key, count in ((d.cup_calendar, "cup", 7), (d.supercup_calendar, "supercup", 1)):
            editor.mode.setCurrentIndex(1)
            editor.phase_buttons[key].click()
            self.assertEqual(len(editor.date_fields), count)
            editor.cancel_dates.click()
        d.rr.setChecked(True)
        self.assertFalse(d.supercup_calendar.mode.isEnabled())
        self.assertIn("Apertura", d.supercup_calendar.note.text())

    def test_calendar_override_editor_layouts_in_all_languages(self):
        self.addCleanup(i18n.set_language, "en")
        league = self.league(country="Chile", clubs=14, season="calendar",
                             apertura={"playoff": 8, "playoff_format": "groups", "grand_final": True},
                             calendar_days={"final_apertura": [157]})
        for language, _name in i18n.LANGUAGES:
            i18n.set_language(language)
            d = self.dialog(league)
            d.setStyleSheet(theme.qss())
            d.show()
            d.navigation.setCurrentRow(d.FORMAT)
            editor = d.calendar_editor
            editor.phase_buttons["apertura"].click()
            self.assertEqual(len(editor.date_fields), 13)
            scroll = d.stack.currentWidget()
            viewport = scroll.viewport()
            for width, height in ((640, 385), (850, 640), (1120, 760)):
                with self.subTest(language=language, width=width):
                    d.resize(width, height)
                    qa.processEvents()
                    self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                    self.assertGreaterEqual(editor.date_rows.height(),
                                            editor.edit_form.heightForWidth(editor.date_rows.width()))
                    for label in editor.overview.findChildren(QLabel):
                        if label.isVisible() and label.text():
                            self.assertGreaterEqual(label.height(), label.heightForWidth(label.width()), label.text())
                    for button in editor.overview.findChildren(QPushButton):
                        if button.isVisible():
                            self.assertGreaterEqual(button.height(), button.minimumSizeHint().height())
                            self.assertTrue(editor.overview.rect().contains(
                                button.mapTo(editor.overview, button.rect().bottomRight())))
                    last = editor.date_fields[-1]
                    self.assertTrue(editor.date_rows.rect().contains(
                        last.mapTo(editor.date_rows, last.rect().bottomRight())))
                    scroll.ensureWidgetVisible(last)
                    self.assertTrue(viewport.rect().contains(last.mapTo(viewport, last.rect().bottomRight())))
                    scroll.ensureWidgetVisible(editor.apply_dates)
                    self.assertTrue(viewport.rect().contains(editor.apply_dates.mapTo(
                        viewport, editor.apply_dates.rect().bottomRight())))
                    self.assertFalse(viewport.grab().isNull())
            d.close()

    def test_apertura_legacy_recipe_round_trip(self):
        for spec in (True, {"playoff": 8, "playoff_format": "groups", "grand_final": True,
                            "names": {"final_apertura": "Apertura Cup"},
                            "logos": {"final_apertura": "author/apertura.png"}}):
            league = self.league(clubs=14, apertura=spec)
            d = self.dialog(deepcopy(league), fl27=False)
            d.ok()
            self.assertEqual(d.result(), QDialog.Accepted)
            self.assertEqual(d.league, league)

    def test_round_robin_split_and_apertura(self):
        d = self.dialog(self.league(clubs=13))
        self.assertIn("24 matches per club, 26 matchdays", d.format_note.text())
        d.split.setChecked(True)
        d.group_sizes[0].setValue(6)
        d.ok()
        self.assertEqual(d.navigation.currentRow(), d.FORMAT)
        self.assertIn("One club remaining", d.split_feedback.text())
        d.group_sizes[1].setValue(7)
        self.assertIn("Regular season: 24 matches per club, 26 matchdays", d.format_note.text())
        self.assertIn("Split stage: 10 / 12 extra matches per club, up to 14 matchdays", d.format_note.text())
        self.assertIn("Total: 34 / 36 matches per club, 40 matchdays", d.format_note.text())
        d.ok()
        self.assertEqual(d.league["split"], dict(legs=2, groups=[6, 7], group_legs=2))
        spec = {"legs": 1, "groups": [6, 6], "group_legs": [2, 1]}
        split = self.dialog(self.league(legs=1, split=spec))
        split.ok()
        self.assertEqual(split.league["split"], spec)
        apertura = self.dialog(self.league(clubs=10))
        self.assertEqual(apertura.ap.text(), "Apertura && Clausura")
        apertura.ap.setChecked(True)
        apertura.alegs.setValue(2)
        apertura.po.setCurrentIndex(apertura.po.findData(4))
        self.assertIn("36 matchdays", apertura.format_note.text())
        apertura.ok()
        self.assertEqual(apertura.league["apertura"], {"playoff": 4, "legs": 2})
        self.assertEqual(self.dialog(self.league(), fl27=False).alegs.maximum(), 1)

    def test_default_split_groups_follow_club_count_and_keep_manual_drafts(self):
        d = self.dialog(new=self.league(clubs=16))
        d.split.setChecked(True)
        self.assertEqual(d.split_sizes(), [8, 8])
        self.assertIn("16 of 16 clubs assigned", d.split_feedback.text())
        d.clubs.setValue(17)
        self.assertEqual(d.split_sizes(), [9, 8])
        d.group_sizes[0].setValue(10)
        self.assertIn("One excess club", d.split_feedback.text())
        d.group_count.setCurrentIndex(d.group_count.findData(3))
        self.assertEqual(d.split_sizes(), [6, 6, 5])
        d.group_count.setCurrentIndex(d.group_count.findData(2))
        self.assertEqual(d.split_sizes(), [10, 8])
        d.group_sizes[1].setValue(7)
        self.assertIn("at most", d.split_feedback.text())
        d.slegs.setValue(1)
        d.ok()
        self.assertEqual(d.league["split"]["groups"], [10, 7])

    def test_existing_unbalanced_split_stays_visible_until_corrected(self):
        league = self.league(clubs=16, split={"legs": 1, "groups": [6, 6], "group_legs": [2, 1]})
        before = deepcopy(league)
        d = self.dialog(league)
        self.assertEqual(d.split_sizes(), [6, 6])
        d.ok()
        self.assertEqual(d.navigation.currentRow(), d.FORMAT)
        self.assertIn("4 clubs remaining", d.split_feedback.text())
        self.assertIn("before saving", d.split_feedback.text())
        self.assertNotEqual(d.result(), QDialog.Accepted)
        self.assertEqual(d.league, before)
        d.group_sizes[1].setValue(10)
        d.ok()
        self.assertEqual(d.result(), QDialog.Accepted)
        self.assertEqual(d.league["split"]["groups"], [6, 10])
        self.assertEqual(d.league["split"]["group_legs"], [2, 1])
        self.assertEqual(league, before)

    def test_calendar_feedback_explains_disabled_control(self):
        parent = self.league(name="Upper League", season="calendar")
        self.project.recipe["leagues"] = [parent]
        d = self.dialog(new=self.league(above=parent["name"]))
        self.assertFalse(d.season.isEnabled())
        self.assertEqual(d.season.currentData(), "calendar")
        self.assertIn("league above", d.calendar_note.text())
        d.above.setCurrentIndex(0)
        self.assertTrue(d.season.isEnabled())
        self.assertTrue(d.calendar_note.isHidden())
        d.competition_type.setCurrentIndex(d.competition_type.findData("exhibition"))
        self.assertFalse(d.season.isEnabled())
        self.assertIn("do not play a season", d.calendar_note.text())
        d.competition_type.setCurrentIndex(d.competition_type.findData("others"))
        self.assertFalse(d.season.isEnabled())
        self.assertIn("no season calendar", d.calendar_note.text())

    def test_native_parent_parallel_groups_and_preselected_lower_tier(self):
        upper = self.league(name="Premier")
        group_a = self.league(name="Group A", above="Premier", exchange=2)
        self.project.recipe["leagues"] = [upper, group_a]
        d = self.dialog(new=self.league(name="Group B", above="Premier", exchange=3))
        self.assertEqual(d.division(), 2)
        d.promo_kind.setCurrentIndex(d.promo_kind.findData("places"))
        d.promo_from.setValue(7)
        d.promo_to.setValue(3)
        d.ok()
        self.assertEqual(d.navigation.currentRow(), d.PYRAMID)
        d.promo_from.setValue(3)
        d.promo_to.setValue(4)
        d.promo_with.setText("Group A")
        d.ok()
        self.assertEqual(d.league["playoff"], {"places": [3, 4], "with": ["Group A"]})
        self.assertEqual(d.league["above"], "Premier")
        self.project.parents = [(17, "Original Second Division")]
        self.project.parent_tiers = {17: 2}
        lower = self.dialog(new=self.league(above="17"))
        self.assertEqual(lower.division(), 3)
        self.assertTrue(lower.cup_join.isEnabled())
        lower.cup_join.setChecked(True)
        lower.trophy.setChecked(True)
        lower.trophy_name.setText("Third cup name")
        lower.trophy_days.mode.setCurrentIndex(1)
        lower.trophy_days.phase_buttons["cup"].click()
        lower.trophy_days.apply_dates.click()
        lower.ok()
        self.assertTrue(lower.league["cup_join"], lower.validation_message.text())
        self.assertTrue(lower.league["trophy"])
        self.assertEqual(lower.league["above"], "17")

    def test_add_edit_lower_tier_and_undo_via_existing_actions(self):
        self.project.adopt({"world": "_FL26TestLeagueEditor", "leagues": []}, None)
        view = QWidget()
        view.project = self.project
        view.need_tables = lambda _need: False
        view.selected = lambda: 0
        view._under = lambda _row, _name: False
        view.tree = SimpleNamespace(setCurrentItem=lambda _item: None, topLevelItem=lambda i: i)
        name = ["First"]
        def accept(dialog):
            dialog.name.setText(name[0])
            dialog.country.setCurrentText("England")
            dialog.ok()
            self.assertEqual(dialog.result(), QDialog.Accepted, dialog.validation_message.text())
            return True

        with patch.object(UI.LeagueDialog, "finish", accept):
            UI.NewLeagues.add(view)
            self.project._snap_at = 0
            name[0] = "Second tier"
            UI.NewLeagues.add_lower(view)
            self.project._snap_at = 0
            name[0] = "Renamed"
            UI.NewLeagues.edit(view)
        self.assertEqual(self.project.recipe["leagues"][1]["above"], "Renamed")
        self.assertTrue(self.project.undo())
        self.assertEqual(self.project.recipe["leagues"][1]["above"], "First")
        self.assertTrue(self.project.redo())
        self.assertEqual(self.project.recipe["leagues"][1]["above"], "Renamed")

    def test_domestic_cup_rows_follow_name_logo_schedule_order(self):
        d = self.dialog(self.league())
        column = d.forms[d.CUPS]
        for name, logo, schedule in (
            (d.cup_name, d.cup_logo, d.cup_calendar),
            (d.supercup_name, d.supercup_logo, d.supercup_calendar),
            (d.lcup_name, d.lcup_logo, d.lcup_days),
            (d.trophy_name, d.trophy_logo, d.trophy_days),
        ):
            form = d.cup_form(name)
            position = form.getWidgetPosition(name)[0]
            labels = [label for label in schedule.mode.parentWidget().findChildren(QLabel)
                      if label.buddy() is schedule.mode]
            self.assertEqual([label.text() for label in labels], ["Cup dates"])
            self.assertEqual(form.getWidgetPosition(d.competition_logos[logo])[0], position + 1)
            self.assertEqual(column.itemAt(column.indexOf(schedule) - 1).layout(), form)
        form = d.cup_form(d.finals_presentation_heading)
        position = form.getWidgetPosition(d.finals_presentation_heading)[0]
        self.assertEqual(position, form.getWidgetPosition(d.fl27_note)[0] + 2)

    def test_domestic_cup_date_editors_defaults_and_layout(self):
        self.addCleanup(i18n.set_language, "en")
        self.project.parents = [(17, "Original Second Division")]
        self.project.parent_tiers = {17: 2}
        for language, _name in i18n.LANGUAGES:
            i18n.set_language(language)
            for options, attribute, defaults in (
                ({"league_cup": True}, "lcup_days", UI.B.LEAGUE_KO_DAYS),
                ({"above": "17", "trophy": True}, "trophy_days", UI.B.TROPHY_DAYS),
            ):
                d = self.dialog(self.league(**options))
                field = getattr(d, attribute)
                self.assertEqual(field.value(), [])
                field.mode.setCurrentIndex(1)
                self.assertTrue(field.editor.isHidden())
                field.phase_buttons["cup"].click()
                self.assertEqual(field.edited_days(), [UI.B.day_md(day) for day in defaults])
                d.setStyleSheet(theme.qss())
                d.show()
                d.navigation.setCurrentRow(d.CUPS)
                scroll = d.stack.currentWidget()
                for width, height in ((640, 385), (850, 640), (1120, 760)):
                    with self.subTest(language=language, field=attribute, width=width):
                        d.resize(width, height)
                        qa.processEvents()
                        self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                        self.assertTrue(field.isVisible())
                        field.mode.setCurrentIndex(0)
                        qa.processEvents()
                        automatic_height = field.height()
                        self.assertFalse(field.date_rows.isVisible())
                        field.mode.setCurrentIndex(1)
                        qa.processEvents()
                        self.assertGreater(field.height(), automatic_height)
                        artwork = d.competition_logos[d.lcup_logo if attribute == "lcup_days" else d.trophy_logo]
                        for date in field.date_fields:
                            self.assertTrue(field.date_rows.rect().contains(
                                date.mapTo(field.date_rows, date.rect().bottomRight())))
                            self.assertLess(artwork.mapTo(d, artwork.rect().bottomLeft()).y(),
                                            date.mapTo(d, date.rect().topLeft()).y())
                        viewport = scroll.viewport()
                        bar = scroll.verticalScrollBar()
                        self.assertGreaterEqual(field.custom.height(),
                                                field.custom.layout().heightForWidth(field.custom.width()))
                        self.assertEqual(field.date_fields[0].mapTo(field, field.date_fields[0].rect().topLeft()).y(),
                                         field.date_fields[1].mapTo(field, field.date_fields[1].rect().topLeft()).y())
                        for date in field.date_fields:
                            bottom = date.mapTo(viewport, date.rect().bottomRight())
                            bar.setValue(bar.value() + bottom.y() - viewport.height() + 1)
                            self.assertTrue(viewport.rect().contains(date.mapTo(viewport, date.rect().bottomRight())))
                            hit = viewport.childAt(date.mapTo(viewport, date.rect().center()))
                            self.assertTrue(hit is date or hit is not None and date.isAncestorOf(hit))
                        self.assertFalse(scroll.viewport().grab().isNull())
                field.cancel_dates.click()
                self.assertTrue(field.editor.isHidden())
                self.assertEqual(field.value(), [])
                field.phase_buttons["cup"].click()
                field.apply_dates.click()
                self.assertTrue(field.editor.isHidden())
                self.assertEqual(field.value(), [UI.B.day_md(day) for day in defaults])
                qa.processEvents()
                self.assertIn(i18n._("Custom"), [label.text() for label in field.overview.findChildren(QLabel)
                                                 if not label.isHidden()])
                field.reset_button.click()
                self.assertEqual(field.value(), [])
                d.close()
        i18n.set_language("en")
        old_game = self.dialog(self.league(league_cup=True), fl27=False)
        self.assertTrue(old_game.lcup_days.isHidden())

    def test_domestic_cup_dates_keep_legacy_recipe_representation(self):
        dates = [UI.B.day_md(day) for day in UI.B.LEAGUE_KO_DAYS]
        league = self.league(league_cup=True, league_cup_days=dates)
        d = self.dialog(deepcopy(league))
        self.assertEqual(d.lcup_days.value(), dates)
        d.ok()
        self.assertEqual(d.league, league)
        d = self.dialog(deepcopy(league))
        d.lcup_days.mode.setCurrentIndex(0)
        d.ok()
        self.assertNotIn("league_cup_days", d.league)

    def test_cup_state_dates_and_picture_round_trip(self):
        d = self.dialog(self.league())
        d.cup.setChecked(True)
        d.cup_name.setText("National")
        d.supercup.setChecked(True)
        d.cup.setChecked(False)
        self.assertFalse(d.supercup.isEnabled())
        d.cup.setChecked(True)
        self.assertTrue(d.supercup.isChecked())
        d.lcup.setChecked(True)
        d.lcup_days.mode.setCurrentIndex(1)
        d.lcup_days.phase_buttons["cup"].click()
        first, second = d.lcup_days.date_fields[:2]
        original_date = second.date()
        second.setDate(first.date())
        d.ok()
        self.assertEqual(d.navigation.currentRow(), d.CUPS)
        self.assertNotIn("cup", d.league)
        second.setDate(original_date)
        d.lcup_days.apply_dates.click()
        with TemporaryDirectory() as tmp:
            name = str(Path(tmp) / "logo.png")
            logo = QImage(16, 16, QImage.Format_RGB32)
            logo.fill(Qt.green)
            self.assertTrue(logo.save(name))
            with patch.object(UI.QFileDialog, "getOpenFileName", return_value=(name, "")):
                for field in (d.logo, d.flag, d.cup_logo, d.supercup_logo, d.lcup_logo, d.po_logo):
                    field.pick()
            self.assertFalse(d.summary_logo.pixmap().isNull())
            self.assertIn("Inactive", d.po_logo.note.text())
            self.assertEqual(d.po_logo.path, name)
            d.ok()
            self.assertEqual(d.result(), QDialog.Accepted, d.validation_message.text())
            self.assertEqual({d.league[k] for k in ("logo", "flag", "cup_logo", "supercup_logo",
                                                   "league_cup_logo", "playoff_logo")}, {name})
        self.assertTrue(d.league["supercup"])
        self.assertEqual(d.league["cup_name"], "National")

    def test_league_formation_pitch_sizes_to_content(self):
        d = self.dialog(self.league())
        d.setStyleSheet(theme.qss())
        d.show()
        d.navigation.setCurrentRow(d.FORMATION)
        scroll = d.stack.currentWidget()
        pitch = d.formation.pitch
        sizes = []
        for width, height in ((640, 385), (850, 640), (1120, 760)):
            with self.subTest(width=width):
                d.resize(width, height)
                qa.processEvents()
                self.assertEqual(scroll.horizontalScrollBar().maximum(), 0)
                field = pitch._field()
                self.assertAlmostEqual(field.width() / field.height(), 105 / 68)
                self.assertGreaterEqual(pitch.height(), pitch.heightForWidth(pitch.width()))
                self.assertLessEqual(pitch.height(), 350)
                self.assertFalse(pitch.grab().isNull())
                sizes.append((field.width(), pitch._rad(), pitch._label_font().pointSizeF()))
        self.assertGreater(sizes[1][0], sizes[0][0])
        self.assertGreater(sizes[1][1], sizes[0][1])
        self.assertGreater(sizes[1][2], sizes[0][2])
        self.assertEqual(sizes[2], sizes[1])

    def test_formation_selection_and_competition_type(self):
        d = self.dialog(self.league())
        self.assertEqual(d.formation.value(), "")
        self.assertIn("Automatic", d.formation.combo.currentText())
        self.assertFalse(d.formation.pitch.isHidden())
        self.assertIn("Illustrative formation", d.formation_note.text())
        self.assertEqual(d.formation.pitch.places, default_places())
        d.formation.combo.setCurrentIndex(1)
        self.assertFalse(d.formation.pitch.isHidden())
        self.assertTrue(d.formation_note.isHidden())
        self.assertEqual(d.formation.pitch.places, d.formation.formations[0]["places"])
        d.formation.combo.setCurrentIndex(0)
        self.assertEqual(d.formation.pitch.places, default_places())
        d.formation.combo.setCurrentIndex(1)
        d.competition_type.setCurrentIndex(d.competition_type.findData("exhibition"))
        self.assertFalse(d.split.isEnabled())
        d.competition_type.setCurrentIndex(d.competition_type.findData("others"))
        self.assertIn("no league fixtures", d.format_note.text())
        d.clubs.setValue(1)
        d.others.setCurrentIndex(d.others.findData("classic"))
        d.ok()
        self.assertEqual(d.league["others"], "classic")
        self.assertEqual(d.league["formation"], "4-4-2")
        self.assertNotIn("legs", d.league)
        imported = self.dialog(self.league(formation="Imported formation"))
        self.assertTrue(imported.formation.pitch.isHidden())
        self.assertIn("unavailable", imported.formation_note.text())
        imported.ok()
        self.assertEqual(imported.league["formation"], "Imported formation")

    def test_destinations_match_cups_and_game_edition(self):
        for country, conf in self.project.confeds.items():
            for fl27 in (False, True):
                with self.subTest(country=country, fl27=fl27):
                    d = self.dialog(self.league(country=country), fl27=fl27)
                    expected = {c for c, _ in Q.destinations(conf, self.project.recipe)
                                if c != UI.B.concacaf.TARGET}   # #172: Round One by the CONCACAF access
                    expected |= {(c, True) for c in Q.qualifying_cups(conf, fl27)}
                    self.assertEqual(self.targets(d), expected)
                    self.assertIn("Confederation", d.confederation_note.text())
                    self.assertEqual(d.europe.preset.text(), "Preset")
                    self.assertIn(": 1", d.qualification_totals.text())
        self.project.recipe["conmebol"] = "modern"
        self.assertEqual(self.targets(self.dialog(self.league(country="Chile"))), {3, 9, 16, 17, 19})
        self.project.recipe["uecl"] = False
        self.assertEqual(self.targets(self.dialog(self.league())), {0, 1, 10, 11})

    def test_legacy_places_and_seeds_require_explicit_country_change_decision(self):
        league = self.league(country="Nigeria", cup=True, europe=[[1, 6], [0, 7], [2, 13]],
                             europe_pre=[[1, 6, 42], [2, 13, 17]], untouched={"keep": True})
        d = self.dialog(league)
        self.assertIn("CONCACAF", d.qualification_warning.text())
        d.country.setCurrentText("Chile")
        d.ok()
        self.assertEqual(d.navigation.currentRow(), d.QUALIFICATION)
        self.assertEqual(d.league, league)
        d.keep_legacy_places.setChecked(True)
        d.ok()
        self.assertEqual(d.result(), QDialog.Accepted, d.validation_message.text())
        self.assertEqual(d.league["europe"], league["europe"])
        self.assertEqual(d.league["europe_pre"], league["europe_pre"])
        self.assertEqual(d.league["untouched"], {"keep": True})
        d = self.dialog(league)
        d.competition_type.setCurrentIndex(d.competition_type.findData("exhibition"))
        d.ok()
        self.assertEqual(d.navigation.currentRow(), d.QUALIFICATION)
        self.assertFalse(d.europe.add_button.isEnabled())
        d.europe.set_places([])
        d.ok()
        self.assertTrue(d.league["exhibition"])
        self.assertNotIn("europe", d.league)
        self.assertNotIn("europe_pre", d.league)


if __name__ == "__main__":
    unittest.main()
