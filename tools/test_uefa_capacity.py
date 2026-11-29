"""Offline UEFA capacity tests using normalized plan fixtures and the real access composer."""
from collections import Counter
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import fl26world as W
import idledger
import leaguebuilder as B
import mkflags
import regions
import siderdir
import uefakey as U
from modstudio import apart, qualification_data as Q

TARGETS = Q.UEFA_TARGETS


def normalized_plan(recipe, _base):
    """Represent the table IDs a plan would resolve. Capacity and format selection are real."""
    leagues = [dict(L, rid=850 + i, own_cup={"reg": 700 + i}, country=i + 1)
               for i, L in enumerate(recipe.get("leagues") or [])]
    native_ids = {int(key) for key in recipe.get("game_europe") or {}}
    regs = {rid: b"" for rid in set(W.ACCESS_COUNTRY) | native_ids}
    with patch.object(B, "access_reg", side_effect=lambda rid, *_: rid):
        flags = B.uefa_access_sources(recipe, leagues, regs, {})
    ids = {L["name"]: L["rid"] for L in leagues}
    ids.update({"g%d" % rid: rid for rid in regs})
    ge, replace = [], []
    for key, rows in (recipe.get("game_europe") or {}).items():
        rid = int(key)
        if Q.touches_native(rows):
            replace.append(rid)
        ge.extend((rid, p, c, 0) if p else (rid - 1, 0, c, rid) for p, c in rows if c in W.UEFA_LINE)
    return dict(leagues=leagues, game_europe=ge, game_replace=replace, uecl=recipe.get("uecl", True),
                uefa_seed=[(ids[key], p, c) for key, p, c in recipe.get("uefa_seed") or [] if key in ids],
                europe_first=[recipe.get("europe_first", {}).get(k, []) for k in ("ucl", "uel", "uecl")],
                **flags)


def world(n):
    # Include ranked originals where present so their ordinary shipped rows
    # are explicitly replaced. Titleholder entries stay in the fixture.
    originals = tuple(Q.Source("game", str(r), f"Original {r}", country, 2, 20, True,
                                tuple((p, c) for reg, p, c, _ in W.SHIPPED_ACCESS if reg == r))
                      for r, country in W.ACCESS_COUNTRY.items())
    custom = tuple(Q.Source("league", f"League {i:02}", f"League {i:02}", f"Country {i:02}", 2, 20, True)
                   for i in range(n))
    on = (originals + custom)[:n]
    off = originals[len(on):] if n < len(originals) else ()
    recipe = {"world": "_FL26UefaFixture", "leagues": [
        dict(name=s.name, country=s.country, clubs=s.clubs, cup=True) for s in on if s.kind == "league"]}
    return recipe, list(on), list(off)


def fit(recipe, on, off, fl27=True):
    with patch.object(B, "plan", side_effect=normalized_plan), patch.object(B, "uefa_country_table", return_value={}):
        return Q.preflight_uefa(recipe, on, off, "fixture", fl27)


class CapacityTests(unittest.TestCase):
    def test_isolated_fl27_preflight_plans_regions_past_127(self):
        with TemporaryDirectory(prefix="uefa-regions-") as tmp:
            root = Path(tmp)
            base = root / "tables"
            base.mkdir()
            comp, regs, entries = [], [], []
            excluded = world(0)[2]
            for cid, source in enumerate(excluded, 1):
                c, r, e = bytearray(B.M.COMP), bytearray(B.M.REG), bytearray(B.M.ENT)
                B.M.set_comp_cid(c, cid)
                B.M.set_reg_cid(r, cid)
                B.M.set_ent_cid(e, cid)
                rid = int(source.key)
                r[B.M.R_ID:B.M.R_ID + 2] = rid.to_bytes(2, "little")
                r[B.M.R_TYPE] = 4
                B.M.set_tier(r, 1)
                e[B.M.E_TEAM:B.M.E_TEAM + 4] = (500).to_bytes(4, "little")
                comp.append(c)
                regs.append(r)
                entries.append(e)
            for table, rows in (("Competition", comp), ("CompetitionRegulation", regs),
                                ("CompetitionEntry", entries), ("Player", [])):
                (base / (table + ".bin")).write_bytes(B.pesdb.wesys_pack(b"".join(rows)))
            team = bytearray(B.W.T_REC)
            team[B.W.T_ID:B.W.T_ID + 4] = (500).to_bytes(4, "little")
            (base / "Team.bin").write_bytes(B.pesdb.wesys_pack(team))
            names = ["Test Country %d" % i for i in range(B.M.REGION_MAX - B.REGION_FIRST + 1)]
            names.append("Curaçao")
            country_rows = []
            for country_id, name in enumerate(names, 1):
                row = bytearray(mkflags.COUNTRY_REC)
                row[:4] = (country_id << 10).to_bytes(4, "little")
                encoded = name.encode("utf-8")
                row[mkflags.COUNTRY_EN:mkflags.COUNTRY_EN + len(encoded)] = encoded
                country_rows.append(row)
            (base / "Country.bin").write_bytes(b"".join(country_rows))

            game = root / "game"
            selected = "Second Sider"
            modules = game / selected / "modules"
            modules.mkdir(parents=True)
            (game / "FL_2027.exe").touch()
            (modules.parent / "sider.ini").touch()
            (game / "SiderAddons").mkdir()
            (game / "SiderAddons" / "sider.ini").touch()
            wide = ('{va=0x%x, old="%s", new="%s", why="regions: parser"}\n'
                    % (regions.PARSER, regions.PARSER_OLD, regions.PARSER_NEW))
            (modules / "fl26caps.lua").write_text(wide, encoding="utf-8")
            pack = root / "pack"
            (pack / "modules").mkdir(parents=True)
            (pack / "modules.txt").touch()
            caps = pack / "modules" / "fl26caps.fl27.lua"

            source = Q.Source("league", "Test League 0", "Test League 0", names[0], 2, 10)
            recipe = {"world": "_TestUefaRegions", "game": "fl27", "leagues": [
                dict(name="Test League %d" % i, country=name, clubs=10) for i, name in enumerate(names)]}
            before = deepcopy(recipe)
            # A source checkout with no module pack must consult the active Sider.
            with patch.object(B, "pack_dir", side_effect=B.BuildError("no pack")), \
                    patch.object(siderdir, "PREFERRED", selected), patch.object(B, "REGION_LAST", B.M.REGION_MAX):
                self.assertEqual(B.use_regions(str(game)), B.M.REGION_WIDE)
                (modules / "fl26caps.lua").write_text("-- narrow", encoding="utf-8")
                self.assertEqual(B.use_regions(str(game)), B.M.REGION_MAX)

            # A packaged run uses the shipped FL27 caps, even if the selected
            # Sider has a narrower installation at the time of planning.
            caps.write_text(wide, encoding="utf-8")
            args = (recipe, [source], excluded, str(base), str(game), selected, None, "en")
            with patch.object(B, "REGION_LAST", B.M.REGION_MAX), \
                    patch.object(B, "FL27", False), \
                    patch.dict(os.environ, {"FL26_LEDGER_STORE": str(root / "ledgers")}), \
                    patch.object(sys, "argv", [str(root / "modstudio_main.py")]):
                result = apart.uefa_preflight(*args)
                self.assertTrue(result["complete"], result["overflow"])
                self.assertTrue(any(name == source.name for name, *_ in result["routes"]))
                self.assertEqual((B.FL27, B.REGION_LAST), (False, B.M.REGION_MAX))
                self.assertEqual(recipe, before)
                installed = modules / "fl26caps.lua"
                installed.write_text("Caps: teams=900 players=61905", encoding="utf-8")
                with self.assertRaisesRegex(RuntimeError, "1000 new clubs.*room for 899 more"):
                    apart.uefa_preflight(*args)
                installed.write_text("-- narrow", encoding="utf-8")

                built = modules.parent / "livecpk" / recipe["world"]
                built.mkdir(parents=True)
                last_plan = built / "leaguebuilder-plan.json"
                last_plan.write_text(json.dumps({"leagues": [{"name": source.name, "rid": 920}]}),
                                     encoding="utf-8")
                with self.assertRaisesRegex(RuntimeError, "on regulation ids 920..1022"):
                    apart.uefa_preflight(*args)
                context = args[3:]
                overview = apart.uefa_plan_summary(recipe, *context)
                self.assertIn("on regulation ids 920..1022", overview["error"])

                # An exported world's explicit ledger takes precedence over
                # that incompatible local plan for both read-only checks.
                ledger_path = root / "export.fl26ids"
                ledger = idledger.make({"leagues": [{"name": source.name, "rid": 321}]}, {},
                                       recipe["world"], "fixture")
                idledger.save(ledger, str(ledger_path))
                pinned = dict(recipe, id_ledger=ledger_path.name)
                pinned_context = (*context[:3], str(root / "world.fl26"), context[-1])
                ranking = apart.uefa_preflight(pinned, [source], excluded, *pinned_context)
                self.assertTrue(ranking["complete"], ranking["overflow"])
                fitted = Q.preview(pinned, ranking["changes"])
                overview = apart.uefa_plan_summary(fitted, *pinned_context)
                self.assertNotIn("error", overview)
                self.assertEqual(overview["uefa_rounds"], sorted(ranking["rounds"]))
                domestic = Counter((cup, stage is None) for _, _pos, _target, cup, stage in ranking["routes"])
                holders = Counter(row[2] for row in W.HOLDERS)
                self.assertEqual(overview["uefa_routes"], {
                    cup: (domestic[cup, True] + holders[cup], domestic[cup, False], 0)
                    for cup in (0, 1, 2)
                })
                self.assertEqual(pinned, dict(before, id_ledger=ledger_path.name))
                self.assertEqual(json.loads(ledger_path.read_text(encoding="utf-8")), ledger)
                self.assertFalse((root / "ledgers").exists())
                last_plan.write_text("{}", encoding="utf-8")

                caps.write_text("-- narrow", encoding="utf-8")
                with self.assertRaisesRegex(RuntimeError, "no free region left for Curaçao"):
                    apart.uefa_preflight(*args)

    def test_representative_worlds_are_deterministic_and_no_generated_rows_overflow(self):
        for fl27 in (False, True):
            for size in (8, 31, 53, 54, 55):
                with self.subTest(size=size, fl27=fl27):
                    recipe, on, off = world(size)
                    original = deepcopy(recipe)
                    result = fit(recipe, on, off, fl27)
                    self.assertTrue(result["complete"], result["overflow"])
                    self.assertEqual(result, fit(recipe, on, off, fl27))
                    self.assertEqual(recipe, original)
                    self.assertEqual(sum(result["after"].values()), len(result["routes"]))
                    self.assertEqual(sum(result["before"].values()) - len(result["reduced"]), len(result["routes"]))
                    self.assertGreaterEqual(sum(p == 1 for _, p, *_ in result["routes"]), min(size, 55 if fl27 else 31))
                    if fl27 and size >= 53:
                        self.assertTrue(W.cw_world(result["rounds"]))
                        self.assertEqual(result["phase_room"][2], 0)
                        self.assertTrue(any(target == W.UECLQ and cup == 1 for _, _, target, cup, _ in result["routes"]))
                    if fl27:
                        print(f"FL27 {size}: {dict(sorted(result['before'].items()))} -> {dict(sorted(result['after'].items()))}")
                    if not fl27 and size == 31:
                        print(f"FL26 {size}: {dict(sorted(result['before'].items()))} -> {dict(sorted(result['after'].items()))}")

    def test_explicit_exclusion_keeps_holder_and_old_empty_overrides_keep_native_access(self):
        recipe, on, off = world(14)
        native = next(s for s in on if s.key == str(W._ENG))
        custom = next(s for s in on if s.kind == "league")
        on = [s for s in on if s not in (native, custom)]
        off += [native, custom]
        custom_row = next(L for L in recipe["leagues"] if L["name"] == custom.key)
        custom_row["europe"] = [[1, 0], [2, 6]]
        old = {"leagues": [], "game_europe": {str(W._ENG): []}}
        self.assertEqual(Q.effective(native, old), [list(row) for row in native.native])
        result = fit(recipe, on, off)
        self.assertTrue(result["complete"])
        saved = Q.preview(recipe, result["changes"])
        self.assertEqual(set(saved["uefa_suppressed"]), {Q.ranking_id(native), custom.key})
        self.assertEqual(Q.effective(native, saved), [])
        self.assertEqual(Q.effective(custom, saved), [[2, 6]])
        plan = normalized_plan(saved, "fixture")
        entries, _ = W.uefa_places(B.all_places(plan), **B.uefa_access_options(plan))
        self.assertTrue(all(row in entries for row in W.HOLDERS))
        self.assertFalse(any(W.place_league(e) == W._ENG and e not in W.HOLDERS for e in entries))
        countries = {i + 1: ("Czech Republic" if L["name"] == custom.key else "Africa", set())
                     for i, L in enumerate(saved["leagues"])}
        self.assertFalse(B.q1_tail(plan, "fixture", entries, countries))

    def test_titleholder_room_manual_first_season_and_insufficient_eligible_clubs(self):
        slots, lost = U.capacity_routes([(W._ENG, 1, 0, 0)] * 36 + [(W._ENG, 2, 0, 0)], [], True)
        self.assertEqual((len(slots), len(lost)), (36, 1))
        slots, lost = U.capacity_routes([W.HOLDERS[0]] + [(850, i, 0, 0) for i in range(1, 37)], [], True)
        self.assertEqual(slots[0][0], W.HOLDERS[0])
        self.assertEqual(lost[0][0][1], 36)
        source = Q.Source("league", "Small", "Small", "Wales", 2, 2)
        recipe = {"world": "_FL26Small", "leagues": [dict(name="Small", clubs=2, europe=[[2, 6]])],
                  "europe_first": {"ucl": [101, 102]}}
        result = fit(recipe, [source], [])
        self.assertTrue(result["complete"])
        self.assertEqual(result["first"], [(0, 2, 2, 0, 0)])
        self.assertEqual(Q.preview(recipe, result["changes"])["europe_first"], recipe["europe_first"])
        self.assertIn([2, 6], Q.preview(recipe, result["changes"])["leagues"][0]["europe"])
        self.assertTrue(result["notes"])

    def test_inactive_conference_places_and_seed_survive(self):
        recipe, on, off = world(14)
        league = next(s for s in on if s.kind == "league")
        fixture = next(L for L in recipe["leagues"] if L["name"] == league.key)
        fixture["europe"] = [[0, 2], [3, 12], [2, 6]]
        recipe["uecl"] = False
        recipe["uefa_seed"] = [[league.key, 3, 12]]
        result = fit(recipe, on, off)
        self.assertTrue(result["complete"])
        self.assertFalse(any(cup == 2 for _, _, _, cup, _ in result["routes"]))
        saved = Q.preview(recipe, result["changes"])
        stored = next(L for L in saved["leagues"] if L["name"] == league.key)["europe"]
        self.assertTrue(all(row in stored for row in [[0, 2], [3, 12], [2, 6]]))
        self.assertIn([league.key, 3, 12], saved["uefa_seed"])

    def test_domestic_cup_routes_and_no_cup_fallback(self):
        cup = Q.Source("league", "Cup League", "Cup League", "Wales", 2, 12, True)
        no_cup = Q.Source("league", "League Only", "League Only", "France", 2, 12, False)
        recipe = {"world": "_FL26DomesticCup", "leagues": [dict(name=cup.key, clubs=12, cup=True),
                                                        dict(name=no_cup.key, clubs=12)]}
        result = fit(recipe, [cup, no_cup], world(0)[2])
        self.assertTrue(result["complete"])
        self.assertTrue(any(name == cup.key and pos == 0 for name, pos, *_ in result["routes"]))
        self.assertFalse(any(name == no_cup.key and pos == 0 for name, pos, *_ in result["routes"]))
        with_cup = Q.Source("league", no_cup.key, no_cup.name, no_cup.country, 2, 12, True)
        _, raw_no_cup, _ = Q.prepare_uefa_ranking(recipe, [cup, no_cup], [], True)
        _, raw_with_cup, _ = Q.prepare_uefa_ranking(recipe, [cup, with_cup], [], True)
        cup_target = raw_with_cup[no_cup.key, 0]
        self.assertEqual(sum(key == no_cup.key and c == cup_target for (key, _), c in raw_no_cup.items()),
                         sum(key == no_cup.key and c == cup_target for (key, _), c in raw_with_cup.items()))
        self.assertNotIn((no_cup.key, 0), raw_no_cup)
        self.assertTrue(any(name == no_cup.key and pos > 0 and target == cup_target
                            for name, pos, target, _cup, _stage in result["routes"]))
        saved = Q.preview(recipe, result["changes"])
        plan = normalized_plan(saved, "fixture")
        entry = next(e for e in B.own_places(plan) if e[1] == 0)
        self.assertEqual(entry[0], plan["leagues"][0]["own_cup"]["reg"])
        self.assertEqual(entry[3], plan["leagues"][0]["rid"])
        self.assertEqual(W.place_league(entry), entry[3])

        rows = {(900, 3): W.UCLQ, (901, 0): W.UCLQ, (902, 1): W.UCLQ}
        def compose(active):
            entries = [((r, p, c, 0) if p else (123, 0, c, r), (0, 0))
                       for (r, p), c in active.items()]
            return {"accepted": entries[:2],
                    "overflow": [(e, (0, "qualifying")) for e, _ in entries[2:]]}
        fitted, routes = U.fit_capacity(rows, [900, 901, 902], compose)
        self.assertEqual(set(fitted), {(901, 0), (902, 1)})
        self.assertFalse(routes["overflow"])

    def test_capacity_fit_prefers_champion_to_nonchampion_and_reports_fixed_overflow(self):
        rows = {(900, 2): W.UCLQ, (901, 1): W.UCLQ}
        def compose(active):
            accepted = [((r, p, c, 0), (0, 0)) for (r, p), c in active.items()]
            overflow = [(e, (0, "qualifying")) for e, _ in accepted[1:]]
            return {"accepted": accepted[:1], "overflow": overflow}
        out, routes = U.fit_capacity(rows, [900, 901], compose)
        self.assertEqual(out, {(901, 1): W.UCLQ})
        self.assertFalse(routes["overflow"])
        def fixed(_active):
            return {"accepted": [], "overflow": [((999, 1, W.UECLQ, 0), (2, "qualifying"))]}
        self.assertTrue(U.fit_capacity({}, [], fixed)[1]["overflow"])


if __name__ == "__main__":
    unittest.main()
