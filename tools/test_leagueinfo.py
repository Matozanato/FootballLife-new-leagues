"""League Info metadata. Optionally exercise the retained Full world and its built plan."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import leaguebuilder as B
import leagueinfo as L
import fl26world as W
import mkleague as M
import mkworld


def parse(lines):
    return {tuple(map(int, ids)): [] if icons == "icons=-" else list(map(int, icons[6:].split(",")))
            for _, *ids, icons in map(str.split, lines)}


class EligibilityTests(unittest.TestCase):
    def setUp(self):
        self.addCleanup(mkworld.set_cid_wide, M.CID_WIDE)
        mkworld.set_cid_wide(True)

    def test_effective_field_and_routes(self):
        data = {name: bytearray() for name in ("Competition", "CompetitionRegulation", "CompetitionEntry")}

        def comp(cid, rid, region, kind, teams, code="", below=0):
            c, r = bytearray(M.COMP), bytearray(M.REG)
            M.set_comp_cid(c, cid)
            c[M.REGION_OFF] = M.enc_region(region)
            c[M.CODE_OFF:M.CODE_OFF+len(code)] = code.encode()
            M.set_reg_cid(r, cid)
            r[M.R_ID:M.R_ID+2] = rid.to_bytes(2, "little")
            r[M.R_BELOW:M.R_BELOW+2] = below.to_bytes(2, "little")
            r[M.R_TYPE], r[M.R_TEAMS] = kind, len(teams)
            data["Competition"].extend(c)
            data["CompetitionRegulation"].extend(r)
            for team in teams:
                e = bytearray(M.ENT)
                M.set_ent_cid(e, cid)
                e[:4] = team.to_bytes(4, "little")
                data["CompetitionEntry"].extend(e)

        comp(40, 51, 23, 4, range(1, 5), below=80)   # shipped league
        comp(41, 80, 23, 4, range(5, 9))            # custom lower division
        comp(42, 81, 23, 4, range(9, 13))           # no eligible route
        comp(99, 82, 23, 4, range(13, 17))          # unregistered pool
        comp(70, 701, 23, 3, [1, 5])                # explicit shared field
        comp(71, 702, 23, 3, [1, 5, 6, 7])          # chain field overrides seed
        comp(72, 703, 23, 3, [1, 5])                # promotion playoff
        comp(5, 10, 1, 3, [])
        comp(541, 632, 1, 3, [], "FL_LIBQ")
        comp(1, 1, 1, 3, [])
        comp(770, 710, 1, 3, [], "FL_INTERCONTINENTAL")
        comp(771, 711, 1, 3, [], "FL_LC_PHASE1_1")
        comp(517, 712, 1, 3, [], "FL_CONCACAF")
        leagues = [{"id": 80, "cid": 41, "slot": 180, "above": 51, "cup": 702, "cupn": 4},
                   {"id": 81, "cid": 42, "slot": 181, "above": 80}]
        lines = ["lpre 632 cup=0 feed=10 entry=701:0", "ccup 703 entry=51:1,80:1"]
        integrated = {"sources": [{"id": "51", "kind": "league"}], "access": {
            "leagues_cup": {"sources": ["51"]}, "champions_cup": {"sources": {}}}}
        pins = {"concacaf:FL_LC_PHASE1_1": {"cid": 771}, "ccup:FL_CONCACAF": {"cid": 517}}
        with patch.object(M, "load", side_effect=lambda _db, name: data[name[:-4]]):
            def metadata(generated, fifa=()):
                return parse(L.build_lines(None, leagues, {51: 17}, (1, 770, 5, 517, 771),
                    lines, (), [(51, 1, 3, 0)], integrated, generated, [{"cid": 72, "kind": "promo"}],
                    pins, fifa, (), 174))

            self.assertEqual(metadata({}), {(40, 51, 17): [1, 5, 70, 71],
                                             (41, 80, 180): [1, 5, 70], (42, 81, 181): []})
            result = metadata({"13": [517], "-14": [771]}, ["cwc32 ko=1 ic=710 iccid=770"])
            self.assertEqual(result[(40, 51, 17)], [1, 770, 5, 517, 771, 70])
            self.assertEqual(result[(41, 80, 180)], [1, 770, 5, 70])
            self.assertNotIn(99, {key[0] for key in result})

    def test_deduplicate_before_limit_and_old_world(self):
        result = L.resolve([(40, 51, 17)], {40: {1, 2, 3, 4, 5, 6, 99}},
                           [1, 2, 3, 4, 5], [5, 6, 7], {99: 5})
        self.assertEqual(result[(40, 51, 17)], [1, 2, 3, 4, 5, 6])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "fl26world.txt"
            leagues = [{"id": 51, "cid": 40, "slot": 17}]
            W.write_world(path, "old", leagues)
            self.assertEqual(parse(line for line in path.read_text().splitlines() if line.startswith("leagueinfo ")), {})
            W.write_world(path, "old", leagues, ccups=["leagueinfo 40 51 17 icons=-"])
            self.assertEqual(W.read_world(path), ("old", leagues))
            self.assertEqual(parse(line for line in path.read_text().splitlines() if line.startswith("leagueinfo ")),
                             {(40, 51, 17): []})
        with patch.object(B, "FL27", False):
            self.assertEqual(B.league_info_lines({}, None, (), (), ()), [])
        with patch.object(B, "FL27", True):
            self.assertEqual(B.league_info_lines({"in_game_league_navigation": "classic"}, None, (), (), ()), [])

    @unittest.skipUnless(os.environ.get("LEAGUEINFO_TEST_WORLD") and os.environ.get("LEAGUEINFO_TEST_PLAN"),
                         "set the Full lab world and its built plan")
    def test_full_lab(self):
        world = Path(os.environ["LEAGUEINFO_TEST_WORLD"])
        plan = json.loads(Path(os.environ["LEAGUEINFO_TEST_PLAN"]).read_text(encoding="utf-8-sig"))
        path = world / "fl26world.txt"
        _, leagues = W.read_world(path)
        lines = path.read_text(encoding="utf-8").splitlines()

        def records(*keys):
            return [line for line in lines if line.split(" ", 1)[0] in keys]

        access = [tuple(map(int, line.split()[1:])) for line in records("uefa")]
        with patch.object(B, "FL27", True):
            def metadata(places):
                return B.league_info_lines(plan, str(world / "common/etc/pesdb"), leagues,
                    records("ccup", "lpre"), places, records("cwc32"), records("cwcpts"))

            result = parse(metadata(access))
            without_brazil_cup_route = parse(metadata([p for p in access if p != (31, 0, 3, 29)]))
        by_cid = {cid: icons for (cid, _, _), icons in result.items()}
        self.assertEqual(result[(40, 51, 17)], [1, 770, 517, 771, 43])
        self.assertEqual(by_cid[212], [1, 770, 517, 771, 431, 432])
        self.assertEqual(by_cid[203], [1, 770, 517, 423])
        self.assertEqual(by_cid[208], [1, 770, 517, 778, 428])
        self.assertIn(5, by_cid[23])       # Chile
        self.assertIn(5, by_cid[21])       # Brazil A, independently of its national cup
        self.assertIn(24, by_cid[90])      # Brazil B, eligible for the national cup
        self.assertIn(5, by_cid[90])       # Copa do Brasil winner qualifies for Libertadores
        self.assertNotIn(5, without_brazil_cup_route[(90, 163, 122)])  # no promotion to Brazil A
        self.assertIn(2, by_cid[242])      # Serbia
        self.assertTrue(all(len(row) <= 6 and len(set(row)) == len(row) for row in result.values()))
        self.assertTrue(all(541 not in row for row in result.values()))


if __name__ == "__main__":
    unittest.main()
