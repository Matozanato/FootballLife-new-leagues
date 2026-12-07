"""Offline world presentation regression tests. Only synthetic tables and artwork are used."""
from copy import deepcopy
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import zipfile

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PIL import Image
from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QDialogButtonBox, QTreeWidget

import continental_emblems as E
import lbassets
import leaguebuilder as B
import mkflags
from modstudio import installer, theme
from modstudio.pages import builder as UI
from modstudio.pages import leagues
from modstudio.pages import world_presentation as WP
from modstudio.project import Project

qa = QApplication.instance() or QApplication([])
WORLD = "_FL26PresentationTest"
CID = B.CONF_EMBLEM_CID


class PresentationTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.base = self.root / "tables"
        self.base.mkdir()
        self.pack = self.root / "pack"
        self.pack.mkdir()
        self.game = self.root / "game"
        self.game.mkdir()
        (self.game / "FL_2027.exe").touch()
        self.sider = self.game / "SiderAddons"
        self.live = self.sider / "livecpk"
        self.world = self.live / WORLD
        self.world.mkdir(parents=True)
        self.project = Project(None)
        self.project.app = SimpleNamespace(game=SimpleNamespace(folder=str(self.game), livecpk_dir=str(self.live), ok=lambda: True))
        self.project.adopt({"world": WORLD, "leagues": []}, None)
        config = patch.object(B, "pack_dir", return_value=str(self.pack))
        config.start()
        self.addCleanup(config.stop)

    def image(self, path, colour):
        path.parent.mkdir(parents=True, exist_ok=True)
        Image.new("RGBA", (40, 40), colour).save(path)
        return str(path)

    def pictures(self):
        return {mode: self.image(self.root / (mode + ".png"), colour)
                for mode, colour in (("default", "red"), ("dark", "blue"), ("light", "green"))}

    def make_tables(self):
        for name in ("Competition", "CompetitionRegulation", "CompetitionEntry", "Player"):
            (self.base / (name + ".bin")).write_bytes(B.pesdb.wesys_pack(b""))
        team = bytearray(B.W.T_REC)
        team[B.W.T_ID:B.W.T_ID + 4] = (500).to_bytes(4, "little")
        (self.base / "Team.bin").write_bytes(B.pesdb.wesys_pack(team))
        countries = []
        for fid, name in ((1, b"England"), (2, b"Japan")):
            row = bytearray(mkflags.COUNTRY_REC)
            row[:4] = (fid << 10).to_bytes(4, "little")
            row[mkflags.COUNTRY_EN:mkflags.COUNTRY_EN + len(name)] = name
            countries.append(row)
        (self.base / "Country.bin").write_bytes(b"".join(countries))

    def jobs(self, plan, gone=None):
        return B.picture_jobs(plan, str(self.base), lambda *_: None, gone)[0]

    def draw(self, jobs):
        for operation, args, _files in jobs:
            getattr(lbassets, operation)(str(self.world), *args)

    def color(self, path):
        with Image.open(self.world / path) as image:
            return image.getpixel((image.width // 2, image.height // 2))

    def test_menu_and_dialog_edits_cancel_reset_and_undo(self):
        paths = self.pictures()
        self.project.adopt({"world": WORLD, "leagues": [], "confederation_logos": {"OFC": paths["light"]},
                            E.ROOT: {"generated:6": {"dark": paths["dark"]}}}, None)
        before = deepcopy(self.project.recipe)
        # Exercise the actual Leagues action with a minimal QWidget as the page.
        from PySide6.QtWidgets import QWidget
        page = QWidget()
        page.project = self.project
        self.addCleanup(page.close)

        def finish(dialog):
            self.assertEqual(tuple(dialog.navigation.item(i).text() for i in range(dialog.navigation.count())),
                             B.CONF_GROUP_NAMES)
            self.assertEqual(len(dialog.fields), 18)
            for mode, path in paths.items():
                field = dialog.fields["UEFA", mode]
                with patch.object(UI.QFileDialog, "getOpenFileName", return_value=(path, "")):
                    field.pick()
                self.assertFalse(field.view.pixmap().isNull())
            dialog.reject()
            return False

        with patch.object(WP.ConfederationLogosDialog, "finish", finish):
            leagues.Leagues.confederation_logos(page)
        self.assertEqual(self.project.recipe, before)
        dialog = WP.ConfederationLogosDialog(page, self.project)
        for mode, path in paths.items():
            with patch.object(UI.QFileDialog, "getOpenFileName", return_value=(path, "")):
                dialog.fields["UEFA", mode].pick()
        dialog.ok()
        dialog.apply()
        after = deepcopy(self.project.recipe)
        self.assertEqual(after["confederation_logos"], {"OFC": paths["light"], "UEFA": paths["default"]})
        self.assertEqual(after[E.ROOT]["conf:UEFA"], {"dark": paths["dark"], "light": paths["light"]})
        self.assertEqual(after[E.ROOT]["generated:6"], before[E.ROOT]["generated:6"])
        self.assertTrue(self.project.undo())
        self.assertEqual(self.project.recipe, before)
        self.assertTrue(self.project.redo())
        self.assertEqual(self.project.recipe, after)
        reset = WP.ConfederationLogosDialog(page, self.project)
        reset.fields["UEFA", "dark"].clear()
        reset.ok()
        reset.apply()
        self.assertEqual(self.project.recipe[E.ROOT]["conf:UEFA"], {"light": paths["light"]})

    def test_default_and_variant_jobs_and_missing_source_fallback(self):
        paths = self.pictures()
        plan = {"leagues": [], "confederation_logos": {"UEFA": paths["default"]},
                E.ROOT: {"conf:UEFA": {"dark": paths["dark"], "light": paths["light"]}}}
        with patch.object(B, "FL27", True):
            jobs = self.jobs(plan)
            self.assertEqual([j[0] for j in jobs], ["league_logo", "continental_variant", "continental_variant"])
            self.draw(jobs)
            self.assertEqual(self.color(B.logo_files(CID)[0]), (255, 0, 0, 255))
            self.assertEqual(self.color(E.files(CID, "dark")[0]), (0, 0, 255, 255))
            self.assertEqual(self.color(E.files(CID, "light")[0]), (0, 128, 0, 255))
            plan["confederation_logos"]["UEFA"] = "source/d001/default.png"
            plan[E.ROOT]["conf:UEFA"]["dark"] = "source/d002/dark.png"
            B.conf_logos_kept(plan, str(self.world))
            gone = set()
            self.jobs(plan, gone)
            self.assertTrue(set(B.logo_files(CID)) <= gone)
            self.assertEqual(B.conf_logos(plan)[0], "source/d001/default.png")
        self.project.adopt(dict(plan, world=WORLD), None)
        dialog = WP.ConfederationLogosDialog(None, self.project)
        self.addCleanup(dialog.close)
        default, dark = (dialog.fields["UEFA", mode] for mode in ("default", "dark"))
        self.assertTrue(default.kept.endswith("emb_9900_l.png"))
        self.assertTrue(dark.kept.endswith("emb_9900_w_l.png"))
        self.assertFalse(dark.view.pixmap().isNull())
        self.assertEqual(dark.note.text(), "Picture from the installed world")
        self.assertEqual(plan[E.ROOT]["conf:UEFA"]["dark"], dark.path)

    def test_optional_pack_defaults_do_not_override_custom_pictures(self):
        paths = self.pictures()
        bundled = self.image(self.pack / "confederation-logos" / "UEFA.png", "purple")
        variant = self.image(self.pack / "confederation-logos" / "UEFA_dark.png", "yellow")
        self.image(self.pack / "confederation-logos" / "CAF_dark.png", "blue")
        group = {"leagues": []}
        with patch.object(B, "FL27", True):
            self.assertEqual(B.conf_logo_defaults(), {"UEFA": {"default": bundled, "dark": variant}})
            self.assertEqual([j[1][2] for j in self.jobs(group)], [bundled, variant])
            group["confederation_logos"] = {"UEFA": paths["default"]}
            self.assertEqual([j[1][2] for j in self.jobs(group)], [paths["default"]])
            group["confederation_logos"]["UEFA"] = str(self.root / "missing.png")
            self.assertEqual(self.jobs(group), [])
        with patch.object(B, "FL27", False):
            self.assertEqual(self.jobs({"leagues": []}), [])

    def test_navigation_plan_round_trip_and_only_grouping_changes(self):
        self.make_tables()
        base = str(self.base)
        recipe = {"world": WORLD, "leagues": [
            {"name": "One League", "country": "England", "clubs": 10},
            {"name": "Other League", "country": "Japan", "clubs": 10}]}
        with patch.object(B, "FL27", True), patch.object(B, "slot_countries", return_value={}):
            grouped = B.plan(recipe, base)
            classic = B.plan(dict(recipe, in_game_league_navigation="classic"), base)
            lines = B.confgroups_lines(grouped, base, {1: 2, 2: 3})
            self.assertTrue(lines[0].startswith("confgroups "))
            self.assertTrue(lines[1].startswith("confnames "))
            self.assertEqual(B.confgroups_lines(classic, base, {1: 2, 2: 3}), [])
            for k in grouped.keys() - {"settings", WP.NAVIGATION}:
                self.assertEqual(grouped[k], classic[k], k)
            restored = B.recipe_from_plan(classic, base)
            self.assertEqual(restored[WP.NAVIGATION], "classic")
            self.assertNotIn(WP.NAVIGATION, B.recipe_from_plan(grouped, base))
        with patch.object(B, "FL27", False):
            self.assertEqual(B.confgroups_lines(grouped, base, {}), [])
        self.assertEqual(B.league_navigation({}), "grouped")
        self.assertTrue(B.has_edits({"leagues": [], WP.NAVIGATION: "classic"}))

    def test_export_preserves_settings_and_world_assets(self):
        self.make_tables()
        paths = self.pictures()
        settings = {WP.NAVIGATION: "classic", "confederation_logos": {"UEFA": paths["default"]},
                    E.ROOT: {"conf:UEFA": {"dark": paths["dark"]}}}
        plan = {"world": WORLD, "leagues": [], "settings": settings, **settings}
        with patch.object(B, "FL27", True):
            self.draw(self.jobs(plan))
        (self.world / B.MARK).write_text("world " + WORLD + "\n", encoding="utf-8")
        (self.world / "leaguebuilder-plan.json").write_text(json.dumps(plan), encoding="utf-8")
        exported = self.root / "world.zip"
        with patch.dict(os.environ, {"FL26_LEDGER_STORE": str(self.root / "ledgers")}):
            installer.export_world(str(self.sider), WORLD, str(exported), prev_ledger=None)
        with zipfile.ZipFile(exported) as archive:
            prefix = "SiderAddons/livecpk/" + WORLD + "/"
            self.assertTrue(all(prefix + rel in archive.namelist() for rel in B.logo_files(CID)))
            portable = json.loads(archive.read(prefix + "leaguebuilder-plan.json"))
            recovered = B.recipe_from_plan(portable, str(self.base))
            self.assertEqual(recovered[WP.NAVIGATION], "classic")
            self.assertEqual(B.recipe_from_plan({key: value for key, value in portable.items() if key != "settings"},
                                                str(self.base))["confederation_logos"], recovered["confederation_logos"])
            self.assertTrue(recovered["confederation_logos"]["UEFA"].startswith("source/"))
            self.assertTrue(recovered[E.ROOT]["conf:UEFA"]["dark"].endswith("/dark.png"))

    def test_incremental_replaces_artwork_but_detects_navigation_changes(self):
        paths = self.pictures()
        settings = {"confederation_logos": {"UEFA": paths["default"]},
                    E.ROOT: {"conf:UEFA": {"dark": paths["dark"]}}}
        plan = {"world": WORLD, "leagues": [], "settings": deepcopy(settings), **deepcopy(settings)}
        out, base, game = str(self.world), str(self.base), str(self.game)
        with patch.object(B, "FL27", True), patch.object(B, "kits_for", return_value=None), \
                patch.object(B, "other_uniforms", return_value=[]), patch.object(B, "other_unicolors", return_value=[]), \
                patch.object(B.flpaths, "EXE", str(self.game / "FL_2027.exe")):
            keys = B.input_keys(plan, base, game)
            self.draw(self.jobs(plan))
            (self.world / B.MARK).write_text("world " + WORLD + "\n", encoding="utf-8")
            (self.world / "leaguebuilder-plan.json").write_text(json.dumps(plan), encoding="utf-8")
            (self.world / B.MANIFEST).write_text("".join(rel + "\t" + B.file_hash(self.world / rel) + "\n"
                                                        for rel in B.logo_files(CID)), encoding="utf-8")
            B.write_input(out, keys[0], plan, base, keys[1], keys[2], None, keys[3])
            changed = deepcopy(plan)
            changed[E.ROOT]["conf:UEFA"]["dark"] = paths["light"]
            changed["settings"][E.ROOT]["conf:UEFA"]["dark"] = paths["light"]
            self.assertEqual(B.input_keys(changed, base, game), keys)
            self.assertTrue(B.pictures_only(changed, base, game, out, keys[0], lambda *_: None, *keys[1:]))
            self.assertEqual(self.color(E.files(CID, "dark")[0]), (0, 128, 0, 255))
            classic = dict(changed, in_game_league_navigation="classic")
            classic_keys = B.input_keys(classic, base, game)
            self.assertTrue(all(a != b for a, b in zip(keys, classic_keys)))
            self.assertFalse(B.pictures_only(classic, base, game, out, classic_keys[0], lambda *_: None, *classic_keys[1:]))

    def test_small_dialogs_keep_actions_and_previews_available(self):
        dialog = WP.ConfederationLogosDialog(None, self.project)
        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        dialog.add_buttons(box)
        preview = WP.LeagueNavigationPreview(None)
        for window, actions in ((dialog, box), (preview, preview.findChild(QDialogButtonBox))):
            self.addCleanup(window.close)
            window.setStyleSheet(theme.qss())
            window.resize(640, 350)
            window.show()
            qa.processEvents()
            corner = actions.mapTo(window, QPoint(actions.width() - 1, actions.height() - 1))
            self.assertTrue(window.rect().contains(corner))
            self.assertTrue(actions.isVisible())
        for i in range(6):
            dialog.navigation.setCurrentRow(i)
            self.assertEqual(dialog.pages.currentIndex(), i)
            qa.processEvents()
            self.assertEqual(dialog.scroll.horizontalScrollBar().maximum(), 0)
        self.assertEqual(len(preview.findChildren(QTreeWidget)), 2)

    def test_world_navigation_control_undo_preview_and_fl26(self):
        widget = WP.LeagueNavigation(self.project)
        self.addCleanup(widget.close)
        self.assertEqual(widget.choice.currentData(), "grouped")
        widget.choice.setCurrentIndex(widget.choice.findData("classic"))
        self.assertEqual(self.project.recipe[WP.NAVIGATION], "classic")
        self.assertTrue(self.project.undo())
        widget.refresh()
        self.assertEqual(widget.choice.currentData(), "grouped")
        self.assertTrue(self.project.redo())
        widget.refresh()
        self.assertEqual(widget.choice.currentData(), "classic")
        dialog = WP.LeagueNavigationPreview(widget)
        dialog.setStyleSheet(theme.qss())
        self.addCleanup(dialog.close)
        grouped, classic = dialog.findChildren(QTreeWidget)
        self.assertEqual(grouped.topLevelItem(0).child(0).text(0), "England")
        self.assertEqual(classic.topLevelItem(0).childCount(), 0)
        with patch.object(WP, "is_27", return_value=False):
            widget.refresh()
            self.assertFalse(widget.choice.isEnabled())
            self.assertEqual(self.project.recipe[WP.NAVIGATION], "classic")


if __name__ == "__main__":
    unittest.main()
