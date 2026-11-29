"""Production admission tests using synthetic Format 2 catalogs and recipes."""
import copy
import csv
import io
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

import lbplayers as P
import newlife_catalog as C
import newlife_runtime as R
from modstudio import newlife as N
from test_newlife_explicit_skills import tables

CLUB = "98304"
OTHER = "199999"
ELIGIBLE = "401001"
HELD = "165207"


def fixture(folder, *, extra_clubs=(), extra_players=(), guarded=True):
    folder.mkdir()
    fields = ["newlife_id", "in_game", "name", "country", "league", "runtime_hold"]
    players = ("newlife_id", "game_id", "name", "club_id", "Nationality", "runtime_hold", "catalog_hold_key",
               "Registered Position", *N.SKILLS)
    with ZipFile(folder / "NewLife-synthetic.newlife", "w") as z:
        manifest = dict(format=2, version="synthetic", min_reader=R.MIN_READER if guarded else C.MIN_READER,
                        min_game=C.MIN_GAME, blocks={"teams": list(C.CLUBS)})
        if guarded:
            manifest["runtime_safety"] = R.VERSION
        z.writestr(C.V2_MANIFEST, json.dumps(manifest))
        for name, header, rows in [
            ("clubs", fields, [[CLUB, 0, "Catalog Club", 200, "Senior First", ""],
                              [100, 1, "Native Club", 200, "Native Division", ""], *extra_clubs]),
            ("players", players, [
                dict(newlife_id=ELIGIBLE, name="Eligible Player", club_id=CLUB, Nationality=200,
                     **dict.fromkeys(N.SKILLS, "0")),
                dict(newlife_id=HELD, name="Held Player", club_id=CLUB, Nationality=200,
                     runtime_hold="identity conflict"),
                dict(name="Deferred Player", club_id=CLUB, catalog_hold_key="temp-pending",
                     runtime_hold="unresolved alias"),
                dict(newlife_id=401002, name="Unverified Player", club_id=100, Nationality=""),
                dict(newlife_id=401003, name="Ready Native Squad Player", club_id=100, Nationality=200),
                *extra_players,
            ]),
        ]:
            output = io.StringIO(newline="")
            if name == "clubs":
                w = csv.writer(output)
                w.writerow(header)
                w.writerows(rows)
            else:
                w = csv.DictWriter(output, header)
                w.writeheader()
                w.writerows(rows)
            z.writestr(name + ".csv", output.getvalue())
    return N.Release(folder)


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory(prefix="newlife-admission-")
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_mixed_squad_manual_repick_and_saved_recipe(self):
        release = fixture(self.root / "release")
        league = {"name": "Manual League", "clubs": 2}
        recipe = {"leagues": [league]}
        N.put_club(recipe, release, league, 0, CLUB)
        key = P.new_key(league["name"], 0)
        entry = recipe["players"][key]
        self.assertEqual(set(entry["edits"]), {"0"})
        self.assertEqual(entry["edits"]["0"]["newlife_id"], ELIGIBLE)
        self.assertEqual([entry["edits"]["0"][f] for f in N.SKILLS], ["0"] * 48)
        self.assertEqual(R.notices(recipe), ["Skipped Held Player: identity conflict",
                                             "Skipped Deferred Player: unresolved alias"])
        N.repick(recipe, release, league, 0, [HELD])
        self.assertEqual(recipe["players"][key]["edits"], {})
        N.repick(recipe, release, league, 0, [HELD, ELIGIBLE])
        reopened = json.loads(json.dumps(recipe))
        R.check_recipe(reopened, valid_countries={"200"})
        self.assertEqual(reopened["leagues"][0]["newlife"]["clubs"][0], int(CLUB))
        row = reopened["players"][key]["edits"]["0"]
        stale = copy.deepcopy(reopened)
        stale_entry = stale["players"][key]["edits"]
        stale_entry["9999"] = stale_entry.pop("0")
        with self.assertRaisesRegex(ValueError, "Unapproved explicit runtime ID"):
            R.check_recipe(stale)
        row["newlife_id"] = HELD
        with self.assertRaisesRegex(ValueError, "Held NewLife player"):
            R.check_recipe(reopened)
        del reopened["newlife_safety"]
        with self.assertRaisesRegex(ValueError, "Refresh all Format 2"):
            R.check_recipe(reopened)

    def test_held_club_and_split_country_group(self):
        rel = fixture(self.root / "release", extra_clubs=[[OTHER, 0, "Country Missing", "", "Senior First", ""]])
        recipe = {"leagues": []}
        selected = next(r for r in rel.leagues(lambda _: "Country") if r["country"] and r["name"] == "Senior First")
        with self.assertRaisesRegex(N.Error, "held clubs.*Country Missing"):
            N.add_league(recipe, rel, selected)
        self.assertEqual(recipe, {"leagues": []})
        with self.assertRaisesRegex(N.Error, "Country Missing"):
            N.put_club(recipe, rel, {"name": "Manual", "clubs": 2}, 0, OTHER)
        league = {"name":"Manual", "clubs":2}
        recipe["leagues"].append(league)
        N.put_club(recipe, rel, league, 0, CLUB)
        league["newlife"]["clubs"][1] = int(OTHER)
        with self.assertRaisesRegex(ValueError, "held NewLife club"):
            R.check_recipe(recipe)

    def test_native_refresh_and_explicit_stale_claim(self):
        release = fixture(self.root / "release", extra_players=[
            dict(newlife_id="400901", game_id="9999", name="Stale Native", Nationality="200", club_id="100"),
            dict(newlife_id="400902", name="Native zeros", Nationality="200", club_id="100",
                 runtime_hold="unverified competing claim"),
        ])
        base = self.root / "base"
        tables(base, templates=False)
        self.assertEqual(N.game_twin(release, None)({"name":"Native zeros"}), "")
        recipe = {}
        n = N._game_squads(recipe, release, {"base": str(base)}, {100: "100"})
        self.assertEqual(n["held"], 3)
        self.assertEqual(n["add"], 1)
        self.assertEqual(recipe["players"]["100"]["add"][0]["newlife_id"], "401003")
        self.assertTrue(any("Stale Native" in r for r in R.notices(recipe)))
        R.check_recipe(recipe, valid_countries={"200"})
        changed = copy.deepcopy(recipe)
        changed["players"]["100"]["add"][0]["newlife_native"] = "9999"
        with self.assertRaisesRegex(ValueError, "Unapproved or stale"):
            R.check_recipe(changed)
        changed = copy.deepcopy(recipe)
        changed["players"]["100"]["add"][0]["Nationality"] = "0"
        with self.assertRaisesRegex(ValueError, "valid runtime nationality"):
            R.check_recipe(changed)

    def test_reject_held_explicit_and_duplicate_claims(self):
        a = dict(newlife_id="400903", game_id="1000", name="A", Nationality="200", club_id=CLUB)
        b = dict(a, newlife_id="400904", name="B")
        with self.assertRaisesRegex(N.Error, "duplicate native claim"):
            fixture(self.root / "duplicate", extra_players=[a, b])
        with self.assertRaisesRegex(N.Error, "Held, invalid or duplicate"):
            fixture(self.root / "held", extra_players=[dict(a, runtime_hold="identity hold")])
        self.assertTrue(all(not R.country(code) for code in ("", "0", "118", "260")))

    def test_old_v2_readable_but_needs_guarded_reimport(self):
        release = fixture(self.root / "old", guarded=False)
        self.assertIn(CLUB, release.clubs)
        with self.assertRaisesRegex(ValueError, "Refresh all Format 2"):
            R.check_recipe({"newlife_game": {"version": "1.7t2"}})
        R.check_recipe({"newlife_game": {"version": "1.6b4"}})
        with self.assertRaisesRegex(N.Error, "runtime admission"):
            N.put_club({}, release, {"name": "Manual", "clubs": 2}, 0, CLUB)


if __name__ == "__main__":
    unittest.main()
