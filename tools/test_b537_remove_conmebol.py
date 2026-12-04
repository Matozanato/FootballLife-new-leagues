r"""python tools/test_b537_remove_conmebol.py -- B537, part 2 (28.11.2026, rc0411c D3b on k9): 169
leagues of the editable GigaPack removed, the first leagues of Bolivia, Ecuador, Peru, Uruguay and
Venezuela among them; Build and install then stopped at once on "modern CONMEBOL setup is
incomplete: Libertadores groups ..." (leaguebuilder.validate_modern_conmebol_access), and Remove
had said nothing of it. With the modern CONMEBOL competitions on, Remove's review (Leagues >
Remove leagues) now lists the removed leagues' places in them first, under a line that says
Build will not start until other South American leagues or countries get them; the older
Remove of the league page writes the same into its log. pages.builder.conmebol_places_lost.
"""
import copy, os, sys, unittest
from types import SimpleNamespace
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QPushButton

import fl26world
from modstudio.pages import builder as P
from modstudio.pages.leagues import Leagues, RemoveLeaguesDialog
from modstudio.project import Project


def league(name, country, **options):
    return dict(name=name, country=country, clubs=10, club_names=["%s FC" % name], **options)


BOLIVIA = league("Division Profesional", "Bolivia",
                 europe=[[1, 3], [2, 3], [3, fl26world.LIB_F2], [4, 9], [5, fl26world.SUD_FIRST],
                         [6, fl26world.SUD_FIRST]])
PERU = league("Liga 1", "Peru", europe=[[1, 3], [2, fl26world.LIB_F1]])
NOPLACES = league("Liga 2", "Peru", above="Liga 1")
ITALY = league("Serie C", "Italy", europe=[[1, 2]])


def recipe(modern=True):
    r = {"leagues": copy.deepcopy([BOLIVIA, PERU, NOPLACES, ITALY])}
    if modern:
        r["conmebol"] = "modern"
    else:
        # a classic world: Libertadores and Sudamericana places only (a place in a modern-only
        # stage turns the modern competitions on by itself, leaguebuilder.recipe_has_modern_conmebol)
        for L in r["leagues"]:
            if L.get("europe"):
                L["europe"] = [e for e in L["europe"] if e[1] not in fl26world.CONMEBOL_STAGE_IDS]
    return r


class ConmebolPlacesLost(unittest.TestCase):
    def test_lines(self):
        r = recipe()
        got = P.conmebol_places_lost(r, r["leagues"])
        self.assertEqual(got, ["Division Profesional: Libertadores groups 2, Libertadores Fase 2 1, "
                               "Copa Sudamericana groups 1, Copa Sudamericana Fase 1 2",
                               "Liga 1: Libertadores groups 1, Libertadores Fase 1 1"])

    def test_classic_world_says_nothing(self):
        # without the modern competitions the classic Libertadores has no global field to fill
        r = recipe(modern=False)
        self.assertEqual(P.conmebol_places_lost(r, r["leagues"][1:2]), [])

    def test_league_without_conmebol_places(self):
        r = recipe()
        self.assertEqual(P.conmebol_places_lost(r, [r["leagues"][2], r["leagues"][3]]), [])

    def test_bad_conmebol_value_left_to_build(self):
        r = recipe()
        r["conmebol"] = "both"
        self.assertEqual(P.conmebol_places_lost(r, r["leagues"]), [])

    def test_malformed_place_skipped(self):
        r = recipe()
        L = dict(PERU, europe=[["x"], [1], [1, 3]])
        self.assertEqual(P.conmebol_places_lost(r, [L]), ["Liga 1: Libertadores groups 1"])

    def test_plan_league_removal_effect(self):
        p = Project(None)
        p.recipe.update(recipe())
        _removed, _changes, effects = P.plan_league_removal(p, ["Liga 1", "Serie C"])
        self.assertEqual(effects["conmebol"], ["Liga 1: Libertadores groups 1, Libertadores Fase 1 1"])
        _removed, _changes, effects = P.plan_league_removal(p, ["Serie C"])
        self.assertEqual(effects["conmebol"], [])


class RemoveReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.qt = QApplication.instance() or QApplication([])

    def review(self, modern):
        p = Project(None)
        p.countries = ["Bolivia", "Peru", "Italy"]
        p.confeds = {"Bolivia": 4, "Peru": 4, "Italy": 2}
        p.recipe.update(recipe(modern))
        p._forget()
        app = SimpleNamespace(project=p, game=SimpleNamespace(ok=lambda: False, folder=""),
                              settings={}, page=lambda _: None)
        page = Leagues(app)
        action = next(b for b in page.findChildren(QPushButton) if b.text() == "Remove leagues")
        seen = {}

        def look(dialog):
            dialog.show()
            items = dialog.league_rows      # PR #177: the picker is a continent > country tree
            items["Liga 1"].setCheckState(0, Qt.Checked)
            dialog.review.click()
            seen["text"] = dialog.details.toPlainText()
            return 0

        with patch.object(RemoveLeaguesDialog, "exec", look):
            action.click()
        return seen["text"]

    def test_review_shows_lost_places_first(self):
        text = self.review(True)
        lines = text.splitlines()
        self.assertEqual(lines[0], P.conmebol_lost_text())
        self.assertEqual(lines[1], "Liga 1: Libertadores groups 1, Libertadores Fase 1 1")

    def test_review_of_classic_world_has_no_such_line(self):
        self.assertNotIn(P.conmebol_lost_text(), self.review(False))


if __name__ == "__main__":
    unittest.main()
