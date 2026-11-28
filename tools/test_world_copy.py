"""A picture of a world from a zip that is not on this PC: Mod Studio shows the world's own copy in
its place on every page (world_copy, PictureField project=), and says "not on this PC" where the
world has none -- not "(file moved or deleted)" / "Unavailable" (antonimus 26.11., AFC Challenge
League on Cups; mato: "da bude intuitivnije").

    python tools/test_world_copy.py            synthetic plan + Qt fields
    FL_GIGAPACK_ZIP=...zip FL_BASE=<unpacked tables> python tools/test_world_copy.py   + the GigaPack's own plan
"""
import json
import os
import sys
import tempfile
import time
import types
import unittest
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PIL import Image
from PySide6.QtWidgets import QApplication

import continental_emblems as E
import leaguebuilder as B
qa = QApplication.instance() or QApplication([])
from modstudio.pages import builder as P            # noqa: E402

WORLD = "_W"


def game(root):
    return types.SimpleNamespace(livecpk_dir=root, ok=lambda: True)


def project(root, base=None, **recipe):
    r = {"world": WORLD}
    r.update(recipe)
    return types.SimpleNamespace(app=types.SimpleNamespace(game=game(root)), recipe=r, base=base)


def png(path, colour="red"):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.new("RGBA", (40, 40), colour).save(path)


def wait(cond, secs=120):
    end = time.time() + secs
    while time.time() < end:
        qa.processEvents()
        if cond():
            return True
        time.sleep(0.02)
    return False


class Synthetic(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = self.tmp.name
        self.wdir = os.path.join(self.root, WORLD)
        os.makedirs(self.wdir)
        P._COPIES.clear()
        self.here = os.path.join(self.root, "here.png")
        png(self.here, "blue")
        pl = {"leagues": [{"name": "L", "cid": 300, "logo": "source/d001/league.png", "teams": [40001, 40002],
                           "club_crests": ["source/d002/a.png", self.here], "country": 7,
                           "flag": "source/d003/flag.png", "club_names": ["A", "B"], "abbrs": ["AAA", "BBB"]}],
              "ccups": [{"number": 15, "cid": 519, "name": "AFC Challenge League", "logo": "source/d119/AFCP.png"}],
              E.ROOT: {"generated:15": {"dark": "source/d120/cup_15_dark.png", "light": "source/d119/AFCP.png"}}}
        with open(os.path.join(self.wdir, "leaguebuilder-plan.json"), "w", encoding="utf-8") as f:
            json.dump(pl, f)
        sym = os.path.join(self.wdir, "common", "render", "symbol")
        png(os.path.join(sym, "emblemLc", "emb_0519_l.png"))
        png(os.path.join(sym, "emblemLc", "emb_0519_w_l.png"), "white")
        png(os.path.join(sym, "emblemLc", "emb_0300_l.png"))
        png(os.path.join(sym, "flag", B.crest_files(40001)[0].rsplit("/", 1)[1]))
        # the world has no copy of the flag and of the light variant
        self.p = project(self.root)
        self.patch_native()

    def patch_native(self):
        was = E.native_ids
        E.native_ids = lambda base: set()
        self.addCleanup(setattr, E, "native_ids", was)

    def test_world_copy(self):
        c = P.world_copy(self.p, "source/d119/AFCP.png")
        self.assertTrue(c and c.endswith("emb_0519_l.png"), c)
        c = P.world_copy(self.p, "source/d120/cup_15_dark.png")
        self.assertTrue(c and c.endswith("emb_0519_w_l.png"), c)
        self.assertTrue(P.world_copy(self.p, "source/d001/league.png").endswith("emb_0300_l.png"))
        self.assertTrue(P.world_copy(self.p, "source/d002/a.png").endswith(B.crest_files(40001)[0].rsplit("/", 1)[1]))
        self.assertIsNone(P.world_copy(self.p, "source/d003/flag.png"))       # the world has none
        self.assertIsNone(P.world_copy(self.p, self.here))                    # it is on this PC
        self.assertIsNone(P.world_copy(self.p, "source/d999/other.png"))      # not in the plan
        self.assertIsNone(P.world_copy(project(self.root, world=None), "source/d119/AFCP.png"))

    def test_field_shows_the_worlds_copy(self):
        f = P.PictureField("source/d119/AFCP.png", 64, project=self.p)
        self.addCleanup(f.close)
        self.assertTrue(wait(lambda: f.kept), "the world's copy never came")
        self.assertFalse(f.view.pixmap().isNull())
        self.assertEqual(f.note.text(), "the world's own")
        self.assertIn("not on this PC", f.view.toolTip())
        f.clear()                                    # Clear: the default, no note
        self.assertEqual(f.view.text(), "(made for you)")
        self.assertTrue(f.note.isHidden())

    def test_field_without_a_copy(self):
        f = P.PictureField("source/d003/flag.png", 72, "(the game's own)", project=self.p)
        self.addCleanup(f.close)
        wait(lambda: "source/d003/flag.png" in (P._COPIES.get(os.path.join(self.wdir, "leaguebuilder-plan.json"), (0, {}))[1]), 30)
        qa.processEvents()
        self.assertIsNone(f.kept)
        self.assertEqual(f.view.text(), "(not on this PC)")
        self.assertNotIn("moved or deleted", f.view.text())
        self.assertIn("Build keeps the world's own picture if it has one", f.view.toolTip())

    def test_open_path(self):
        """a field opened anew on a row's picture (Cups > Continental, preseason cups) finds the copy too"""
        f = P.PictureField(None, 64, project=self.p)
        self.addCleanup(f.close)
        f.open_path("source/d119/AFCP.png")
        self.assertTrue(wait(lambda: f.kept), "the world's copy never came")
        self.assertEqual(f.note.text(), "the world's own")
        f.open_path(None)
        self.assertIsNone(f.kept)
        self.assertTrue(f.note.isHidden())

    def test_variant(self):
        v = P.CompetitionLogoVariant("dark")
        self.addCleanup(v.close)
        v.path = v.was = "source/d120/cup_15_dark.png"
        v.project = self.p
        v.kept = P.world_copy(self.p, v.path)
        v.show_it()
        self.assertFalse(v.view.pixmap().isNull())
        v.path = v.was = "source/d119/missing_light.png"
        v.kept = P.world_copy(self.p, v.path)
        v.show_it()
        self.assertEqual(v.view.text(), "Not on this PC")
        v.path = None
        v.show_it()
        self.assertEqual(v.view.text(), "Default")

    def test_picture_jobs_unchanged_without_missing(self):
        with open(os.path.join(self.wdir, "leaguebuilder-plan.json"), encoding="utf-8") as f:
            pl = json.load(f)
        a = B.picture_jobs(pl, None, lambda *x: None, set())
        missing = {}
        b = B.picture_jobs(pl, None, lambda *x: None, set(), missing)
        self.assertEqual(a, b)
        self.assertIn("source/d119/AFCP.png", missing)


@unittest.skipUnless(os.path.isfile(os.environ.get("FL_GIGAPACK_ZIP", "")), "FL_GIGAPACK_ZIP not set")
class GigaPack(unittest.TestCase):
    """the real plan: AFC Challenge League (generated 15, cid 519) and its dark/light emblems"""

    def test_afc_challenge_league(self):
        z = zipfile.ZipFile(os.environ["FL_GIGAPACK_ZIP"])
        top = "SiderAddons/livecpk/_FL26Megapack/"
        with tempfile.TemporaryDirectory() as root:
            w = os.path.join(root, WORLD)
            os.makedirs(w)
            with open(os.path.join(w, "leaguebuilder-plan.json"), "wb") as f:
                f.write(z.read(top + "leaguebuilder-plan.json"))
            pl = json.loads(z.read(top + "leaguebuilder-plan.json"))
            for n in z.namelist():
                if n.startswith(top + "common/render/symbol/emblemLc/emb_0519"):
                    p = os.path.join(w, *n[len(top):].split("/"))
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "wb") as f:
                        f.write(z.read(n))
            P._COPIES.clear()
            pr = project(root, base=os.environ.get("FL_BASE") or B.base_dir())
            c15 = next(c for c in pl["ccups"] if c["number"] == 15)
            got = P.world_copy(pr, c15["logo"])
            self.assertTrue(got and os.path.basename(got).startswith("emb_0519"), got)
            v = pl[E.ROOT]["generated:15"]
            self.assertTrue(P.world_copy(pr, v["dark"]).endswith("emb_0519_w_l.png"))
            light = P.world_copy(pr, v["light"])     # the same file as the default logo: either is right
            self.assertTrue(light and os.path.basename(light).startswith("emb_0519"), light)
            n = len(P._COPIES[os.path.join(w, "leaguebuilder-plan.json")][1])
            print("GigaPack plan: %d pictures not on this PC, AFC Challenge League -> %s" % (n, os.path.basename(got)))
            self.assertGreater(n, 1000)

            # Cups > Continental, the page antonimus was on (the exe showed "(not on this PC)" there,
            # 26.11.: ContinentalEditor set the field's path itself, without the world's copy)
            from modstudio.pages import continental as CP
            pr.recipe.update({"ccup_logos": {str(c["number"]): c["logo"] for c in pl["ccups"] if c.get("logo")},
                              E.ROOT: pl[E.ROOT], "leagues": []})
            pr.confeds = B.country_confederations(pr.base)
            ed = CP.ContinentalEditor(None, pr)
            self.addCleanup(ed.close)
            ed.confederation.setCurrentIndex(ed.confederation.findText("AFC"))
            qa.processEvents()
            items = [ed.list.item(i) for i in range(ed.list.count())]
            hit = [i for i in items if i.text().startswith("AFC Challenge League")]
            self.assertTrue(hit, [i.text() for i in items])
            ed.list.setCurrentItem(hit[0])
            self.assertTrue(wait(lambda: ed.logo.kept), "Continental: the world's copy never came")
            self.assertFalse(ed.logo.view.pixmap().isNull())
            self.assertEqual(ed.logo.note.text(), "the world's own")
            dark = ed.variant_logos["dark"]
            self.assertTrue(wait(lambda: dark.kept), "Continental: no copy of the dark logo")
            self.assertTrue(dark.kept.endswith("emb_0519_w_l.png"), dark.kept)
            self.assertFalse(dark.view.pixmap().isNull())
            self.assertFalse(ed.variant_logos["light"].view.pixmap().isNull())
            self.assertFalse(ed.changes(), "showing the world's copies changed nothing")


if __name__ == "__main__":
    unittest.main(verbosity=2)
