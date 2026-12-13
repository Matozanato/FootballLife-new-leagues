"""Country-rule compatibility and staged publication checks using extracted FL27 tables."""

import copy
import hashlib
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import leaguebuilder as B
import membership as M
import mkleague as MK
import test_membership as T


class CountryRules(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="membership-country-rules-")
        self.addCleanup(self.temp.cleanup)
        self.game = T.game_root(self.temp.name)
        B.use_game(self.game)
        leagues = {rid: (cid, teams) for rid, cid, _name, teams in B.game_leagues(BASE)}
        self.leagues = leagues
        brazil = {"kind": "ours", "league": "Membership Linked Lower"}
        germany = {"kind": "ours", "league": "Membership German Test League"}
        self.recipe = {
            "world": "_MembershipCountryRules", "uecl": False,
            "leagues": [
                {"name": brazil["league"], "country": "Brazil", "clubs": 10,
                 "legs": 1, "above": 163, "exchange": 1},
                {"name": germany["league"], "country": "Germany", "clubs": 10, "legs": 1},
            ],
            M.FIELD: {"version": 1, "movements": [
                T.ours_move(brazil["league"], 0, brazil, T.BR_B),
                T.game_move(2450, T.BR_B, brazil),
                T.ours_move(germany["league"], 0, germany, self.game_ref(50)),
                T.game_move(4124, self.game_ref(50), germany),
            ]},
        }

    def game_ref(self, rid):
        return {"kind": "game", "competition": self.leagues[rid][0], "regulation": rid}

    def both_game(self, a, b):
        one, two = self.game_ref(a), self.game_ref(b)
        return [T.game_move(self.leagues[a][1][0], one, two),
                T.game_move(self.leagues[b][1][0], two, one)]

    def test_supported_rules_are_audited(self):
        self.assertEqual(set(B.COUNTRY_RULES), set(M.COUNTRY_RULE_SCOPE) | {"conmebol"})

    def test_no_rules_and_unrelated_rules_resolve_same_batch(self):
        plain = B.plan(self.recipe, BASE)
        for rules in (["argentina"], list(M.COUNTRY_RULE_SCOPE)):
            with self.subTest(rules=rules):
                draft = dict(self.recipe, country_rules=rules)
                original = copy.deepcopy(draft)
                plan = B.plan(draft, BASE)
                self.assertEqual(plan[M.FIELD], plain[M.FIELD])
                self.assertEqual(plan["settings"]["country_rules"], rules)
                self.assertEqual(draft, original)

    def test_mixed_batch_is_rejected_if_argentina_owns_an_endpoint(self):
        draft = copy.deepcopy(self.recipe)
        own = {"kind": "ours", "league": "Membership Argentine Test League"}
        draft["leagues"].append(dict(name=own["league"], country="Argentina", clubs=10, legs=1))
        draft[M.FIELD]["movements"] += [
            T.game_move(self.leagues[30][1][0], self.game_ref(30), own),
            T.ours_move(own["league"], 0, own, self.game_ref(30)),
        ]
        draft["country_rules"] = ["peru", "argentina"]
        initial = copy.deepcopy(draft)
        with self.assertRaisesRegex(B.PlanProblems, r"overlaps country rule 'argentina'.*regulation 30"):
            B.plan(draft, BASE)
        self.assertEqual(draft, initial)

    def test_fixed_cup_ownership_and_paraguay_uruguay_dependency(self):
        names = {"germany": 210, "argentina": 144, "uruguay": 152, "paraguay": 150}
        draft = dict(self.recipe, country_rules=["argentina"])
        state = B.plan(self.recipe, BASE)[M.FIELD]
        state["domestic_cup_rules"].append({"cup": 59, "competition": 49})
        with self.assertRaisesRegex(M.Error, "domestic cup regulation 59"):
            M.check_country_rules(state, draft, names, {})
        for move in state["movements"][:2]:
            move["country"] = 152
        with self.assertRaisesRegex(M.Error, "overlaps country rule 'paraguai'"):
            M.check_country_rules(state, dict(draft, country_rules=["paraguai"]), names, {})

    def test_shared_conmebol_scope(self):
        with self.assertRaisesRegex(B.PlanProblems, r"overlaps country rule 'conmebol'"):
            B.plan(dict(self.recipe, country_rules=["argentina", "conmebol"]), BASE)
        brazil = dict(self.recipe, leagues=[], membership={"version": 1, "movements": self.both_game(29, 163)})
        with self.assertRaisesRegex(B.PlanProblems, r"overlaps country rule 'conmebol'"):
            B.plan(dict(brazil, country_rules=["conmebol"]), BASE)
        france = dict(self.recipe, leagues=[], membership={"version": 1, "movements": self.both_game(20, 81)},
                      country_rules=["conmebol"])
        self.assertTrue(B.plan(france, BASE)[M.FIELD]["movements"])
        with self.assertRaisesRegex(B.PlanProblems, r"overlaps country rule 'conmebol'"):
            B.plan(dict(france, game_europe={"20": [[1, 1]]}), BASE)

    def test_unresolved_rule_and_existing_endpoint_limits(self):
        with self.assertRaisesRegex(B.PlanProblems, "cannot resolve the scope of country rule"):
            B.plan(dict(self.recipe, country_rules=["unknown-rule"]), BASE)
        youth = copy.deepcopy(self.recipe)
        youth["leagues"][1]["age_limit"] = [16, 19]
        with self.assertRaisesRegex(B.PlanProblems, "unsupported split, regional or youth"):
            B.plan(dict(youth, country_rules=["argentina"]), BASE)
        bad_swap = dict(self.recipe, edits={"swaps": [[1245, 2450]]}, country_rules=["argentina"])
        with self.assertRaisesRegex(B.PlanProblems, "cannot be combined with legacy"):
            B.plan(bad_swap, BASE)

    def test_real_conmebol_build_with_disjoint_shipped_leagues(self):
        draft = dict(self.recipe, leagues=[], country_rules=["conmebol"],
                     membership={"version": 1, "movements": self.both_game(20, 81)})
        with patch.dict(os.environ, {"FL26_LAB": self.temp.name}):
            built = Path(B.build(B.plan(draft, BASE), BASE, self.game, log=lambda *_: None))
        self.assertIn("sline fl26_swiss_libcal ", (built / B.MARK).read_text(encoding="utf-8"))
        plan = T.load_plan(self.game, draft["world"])
        self.assertEqual(B.recipe_from_plan(plan, BASE)[M.FIELD], draft[M.FIELD])
        self.assertEqual(B.recipe_from_plan(plan, BASE)["country_rules"], ["conmebol"])
        members = T.memberships(T.db_of(self.game, draft["world"]))
        for move in plan[M.FIELD]["movements"]:
            self.assertIn(move["team_id"], members[move["to"]["cid"]])
            self.assertNotIn(move["team_id"], members[move["from"]["cid"]])
        entries = MK.load(T.db_of(self.game, draft["world"]), "CompetitionEntry.bin")
        with (patch.dict(os.environ, {"FL26_LAB": self.temp.name}),
              patch.object(B, "pictures_only", return_value=False)):
            B.build(B.plan(draft, BASE, plan), BASE, self.game, replace=True, log=lambda *_: None)
        revised = T.load_plan(self.game, draft["world"])
        self.assertEqual(revised[M.FIELD]["effective_membership"], plan[M.FIELD]["effective_membership"])
        self.assertEqual(MK.load(T.db_of(self.game, draft["world"]), "CompetitionEntry.bin"), entries)

    def test_late_validation_is_atomic(self):
        draft = dict(self.recipe, country_rules=["argentina", "peru"])
        old = copy.deepcopy(draft)
        world = self.recipe["world"]
        published = Path(B.build(B.plan(self.recipe, BASE), BASE, self.game, log=lambda *_: None))
        before = T.load_plan(self.game, world)

        def fingerprints():
            return {p.relative_to(published): hashlib.sha256(p.read_bytes()).digest()
                    for p in published.rglob("*") if p.is_file()}

        def corrupt_rows(_plan, root, _base, _log):
            db = os.path.join(root, "common", "etc", "pesdb")
            tables = [MK.load(db, name) for name in
                      ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin")]
            ents = tables[2]
            # Remove one row from a membership-derived cup in the private staging world.
            off = next(i for i in range(0, len(ents), MK.ENT) if MK.ent_cid(ents, i) == 42)
            del ents[off:off + MK.ENT]
            MK.write_tables(root, *tables)

        def corrupt_access(_plan, root, _base, _log):
            with open(os.path.join(root, B.MARK), "a", encoding="utf-8") as stream:
                stream.write("uefa 163 1 3 0\n")

        real_import = B.importlib.import_module
        original_files = fingerprints()
        for mutate, message in ((corrupt_rows, "protected competition data for 42"),
                                (corrupt_access, "protected league or qualification directives")):
            with self.subTest(message=message):
                invoked = []

                def apply(name, *_args):
                    invoked.append(name)
                    if name == "peru":
                        mutate(*_args)

                def module(name, *args, **kwargs):
                    if name in draft["country_rules"]:
                        return type("TestRule", (), {"apply": staticmethod(lambda *a: apply(name, *a))})
                    return real_import(name, *args, **kwargs)

                guarded = B.plan(draft, BASE, before)
                with patch.object(B.importlib, "import_module", side_effect=module):
                    with self.assertRaisesRegex(B.BuildError, message):
                        B.build(guarded, BASE, self.game, replace=True, log=lambda *_: None)
                self.assertEqual(invoked, draft["country_rules"])
                self.assertEqual(fingerprints(), original_files)
                self.assertEqual(draft, old)

        invoked = []

        def disjoint(name, _plan, root, _base, _log):
            invoked.append(name)
            # A different country's qualification route can still be added.
            with open(os.path.join(root, B.MARK), "a", encoding="utf-8") as stream:
                stream.write("uefa 30 %d 3 0\n" % len(invoked))

        def modules(name, *args, **kwargs):
            if name in draft["country_rules"]:
                return type("TestRule", (), {"apply": staticmethod(lambda *a: disjoint(name, *a))})
            return real_import(name, *args, **kwargs)

        with patch.object(B.importlib, "import_module", side_effect=modules):
            B.build(B.plan(draft, BASE, before), BASE, self.game, replace=True, log=lambda *_: None)
        self.assertEqual(invoked, draft["country_rules"])
        after = T.load_plan(self.game, world)
        self.assertEqual(after[M.FIELD]["effective_membership"], before[M.FIELD]["effective_membership"])
        self.assertEqual([p["teams"] for p in after["leagues"]], [p["teams"] for p in before["leagues"]])


if __name__ == "__main__":
    BASE = sys.argv.pop(1)
    unittest.main()
