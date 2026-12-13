"""python tools/test_membership_integration.py [pesdb folder]

Phase 2B: domestic cups, continental rules and NewLife Update with effective membership.
"""

import copy
import csv
import json
import os
import shutil
import sys
import tempfile
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B
import membership as M
import lbplayers as P
import mkleague as MK
import fl26world
import test_membership as T
from modstudio import newlife as NL


N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def cup_teams(db, cid):
    ents = MK.load(db, "CompetitionEntry.bin")
    return {int.from_bytes(ents[o:o + 4], "little")
            for o in range(0, len(ents), MK.ENT) if MK.ent_cid(ents, o) == cid}


def first_line(root):
    with open(os.path.join(root, "fl26world.txt"), encoding="utf-8", errors="replace") as f:
        return next((line.strip() for line in f if line.strip().startswith("first 0 ")), None)


def release(folder, version, base, *, reorder=False, kit=None, crest=None,
            squad_change=False, omit=None):
    clubs = [99001 + i for i in range(10) if 99001 + i != omit]
    if reorder:
        clubs = list(reversed(clubs))
    os.makedirs(folder)
    with open(os.path.join(folder, "clubs.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["newlife_id", "in_game", "name", "country", "league",
                    "home_kit", "away_kit", "game_id"])
        for cid in clubs:
            name = "NL Germany %02d" % (cid - 99000)
            if reorder and cid == 99001:
                name = "NL Zebra"
            elif reorder and cid == 99002:
                name = "NL Alpha"
            home = kit if cid == 99001 and kit else "plain #%06x #ffffff #111111" % (0x204060 + cid % 100)
            w.writerow([cid, 0, name, "210", "NL Germany Lower", home, "", ""])
    sq = P.Squads(base)
    donor = next(t for t, rows in sorted(sq.by_club.items())
                 if len(rows) >= 22 and all(pid in sq.index for _o, pid, _s, _x in rows))
    rows = sorted(sq.by_club[donor])[:22]
    with open(os.path.join(folder, "players.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["newlife_id", "game_id", "name", "birth_date", "club_id"] + list(P.FIELDS))
        for club in clubs:
            for i, (_order, pid, _shirt, _off) in enumerate(rows):
                if squad_change and club == 99001 and i == 21:
                    continue
                row = sq.row(pid)
                w.writerow([984000 + (club - 99001) * 100 + i, "", "NL %d Player %02d" % (club, i),
                            "", club] + [row[k] for k in P.FIELDS])
            if squad_change and club == 99001:
                row = sq.row(rows[0][1])
                w.writerow([985000, "", "NL 99001 New Player", "", club] + [row[k] for k in P.FIELDS])
    with open(os.path.join(folder, "newlife.json"), "w", encoding="utf-8") as f:
        json.dump({"name": "Membership Integration NL", "version": version, "format": 1}, f)
    if crest:
        from PIL import Image
        os.makedirs(os.path.join(folder, "crests"))
        Image.new("RGBA", (32, 32), crest).save(os.path.join(folder, "crests", "99001.png"))
    return NL.Release(folder)


def main(base):
    global N
    N = 0
    T.BASE = base
    tmp = tempfile.mkdtemp(prefix="membership-p2b-")
    NL.CACHE = os.path.join(tmp, "newlife-cache")
    game = T.game_root(tmp, "_FL27MembershipP2B")
    B.use_game(game)
    info = B.game_info(base)
    try:
        root = os.path.join(tmp, "newlife")
        rel1 = release(os.path.join(root, "v1"), "p2b1", base)
        rel2 = release(os.path.join(root, "v2"), "p2b2", base, reorder=True,
                       kit="stripes #d4af37 #111111 #ffffff", crest=(212, 175, 55, 255),
                       squad_change=True)
        rel3 = release(os.path.join(root, "v3"), "p2b3", base, reorder=True,
                       kit="plain #000000 #ffffff #ffffff", omit=99001)
        country_name = lambda c: "Germany" if str(c) == "210" else "Country %s" % c
        rows1, rows2 = rel1.leagues(country_name), rel2.leagues(country_name)
        L1 = next(L for L in rows1 if L["name"] == "NL Germany Lower")
        L2 = next(L for L in rows2 if L["name"] == "NL Germany Lower")

        world = "_MembershipIntegration"
        recipe = {"world": world, "uecl": True, "leagues": [], "edits": {}, "players": {}}
        name, _a, _b = NL.add_league(recipe, rel1, L1, info=info)
        lower = next(L for L in recipe["leagues"] if L["name"] == name)
        lower.update({"above": 50, "cup_top_only": True})
        recipe["europe_first"] = {"ucl": ["%s/0" % name]}
        initial = B.plan(recipe, base)
        B.build(initial, base, game, False, log=lambda *a: None)
        initial_plan = T.load_plan(game, world)
        initial_db = T.db_of(game, world)
        lower_plan = next(p for p in initial_plan["leagues"] if p["name"] == name)
        initial_nl_tids = {int(k): int(v) for k, v in lower_plan["newlife_tid"].items()}
        ok("initial NewLife lower division is active before any movement",
           len(lower_plan["teams"]) == 10 and all(n in initial_nl_tids for n in (99001, 99002)))
        base_cup = cup_teams(base, 42)
        ok("the shipped game cup starts as its membership-derived top-division field",
           cup_teams(initial_db, 42) == base_cup and len(base_cup) == 18
           and 4124 in base_cup and 127 in base_cup)
        initial_first = first_line(T.world_of(game, world))
        ok("explicit first-season participant is stored by identity before Update",
           initial_first == "first 0 %d" % initial_nl_tids[99001])
        initial_players = {n: T.player_ids(initial_db, initial_nl_tids[n]) for n in (99001, 99002)}
        initial_assets = {n: T.club_asset_hashes(T.world_of(game, world), initial_nl_tids[n])
                          for n in (99001, 99002)}

        ours = {"kind": "ours", "league": name}
        game50 = {"kind": "game", "competition": 39, "regulation": 50}
        moves = [
            {"club": {"kind": "newlife", "id": 99001}, "from": ours, "to": game50},
            {"club": {"kind": "newlife", "id": 99002}, "from": ours, "to": game50},
            {"club": {"kind": "game", "id": 4124}, "from": game50, "to": ours},
            {"club": {"kind": "game", "id": 127}, "from": game50, "to": ours},
        ]
        recipe[M.FIELD] = {"version": 1, "movements": copy.deepcopy(moves)}
        before_update = copy.deepcopy(recipe)
        current = next(L for L in recipe["leagues"] if L["name"] == name)
        NL.update_league(recipe, rel2, current, rows2, info=info)
        updated = next(L for L in recipe["leagues"] if L["name"] == name)
        ok("NewLife Update reorders clubs without changing movement identities",
           recipe[M.FIELD]["movements"] == moves
           and [m["club"].get("id") for m in recipe[M.FIELD]["movements"][:2]] == [99001, 99002])
        n1 = updated["newlife"]["clubs"].index(99001)
        ok("Update moves NewLife club, kit and first-season identity together",
           updated["club_kits"][n1] == "stripes #d4af37 #111111 #ffffff"
           and recipe["europe_first"]["ucl"] == ["%s/%d" % (name, n1)])
        squad_entry = recipe.get("players", {}).get("%s/%d" % (name, n1), {})
        refreshed = any(p.get("name") == "NL 99001 New Player"
                        for p in (squad_entry.get("add") or []) + list((squad_entry.get("edits") or {}).values()))
        ok("Update refreshes the NewLife squad",
           refreshed)

        moved = B.plan(copy.deepcopy(recipe), base, initial_plan)
        B.build(moved, base, game, True, log=lambda *a: None)
        built = T.load_plan(game, world)
        db = T.db_of(game, world)
        after_lower = next(p for p in built["leagues"] if p["name"] == name)
        after_nl_tids = {int(k): int(v) for k, v in after_lower["newlife_tid"].items()}
        ok("four-club movement preserves NewLife Team IDs across Update",
           all(after_nl_tids[n] == initial_nl_tids[n] for n in (99001, 99002)))
        promoted = {after_nl_tids[99001], after_nl_tids[99002]}
        members = T.memberships(db)
        ok("two original D1 clubs relegate and two NewLife D2 clubs promote",
           4124 in members[after_lower["cid"]] and 127 in members[after_lower["cid"]]
           and promoted <= set(members[39]))
        ok("original and NewLife league sizes remain balanced",
           len(members[39]) == 18 and len(members[after_lower["cid"]]) == 10)

        top = list(members[39])
        cup = cup_teams(db, 42)
        ok("top-only game cup follows effective D1 membership",
           cup == set(top) and promoted <= cup and 4124 not in cup and 127 not in cup)
        ok("game cup keeps exactly its original field size", len(cup) == 18)
        print("evidence four-club: NewLife ids %s -> teams %s; promoted %s; relegated 4124/127; "
              "D1/D2 sizes %d/%d; DFB-Pokal %d clubs"
              % ({99001: "99001", 99002: "99002"},
                 {n: after_nl_tids[n] for n in (99001, 99002)}, sorted(promoted),
                 len(members[39]), len(members[after_lower["cid"]]), len(cup)))
        access = [e for e in fl26world.SHIPPED_ACCESS if e[0] == 50]
        qualified = {M.effective_position(built, 39, pos) for _r, pos, _c, _alt in access}
        ok("continental positions resolve from the destination D1 table",
           qualified <= set(top) and 4124 not in qualified and 127 not in qualified
           and M.effective_position(built, 39, 1) == top[0])
        ok("custom lower division has no continental place rule",
           not after_lower.get("europe")
           and not any(e[0] == after_lower["rid"] for e in B.own_places(built)))
        built_first = first_line(T.world_of(game, world))
        ok("explicit first-season participant stays on the same NewLife identity",
           built_first == "first 0 %d" % after_nl_tids[99001])
        after_assets = {n: T.club_asset_hashes(T.world_of(game, world), after_nl_tids[n])
                        for n in (99001, 99002)}
        ok("Update changes the promoted NewLife kit and adds its crest without reassignment",
           after_assets[99001] != initial_assets[99001]
           and bool(T.crest_hashes(T.world_of(game, world), after_nl_tids[99001]))
           and after_assets[99002] == initial_assets[99002])
        after_players = {n: T.player_ids(db, after_nl_tids[n]) for n in (99001, 99002)}
        kept_players = set(initial_players[99001]) & set(after_players[99001])
        ok("squad update keeps surviving player IDs and replaces only the changed player",
           len(after_players[99001]) >= 18 and len(kept_players) >= 20
           and set(after_players[99001]) - set(initial_players[99001])
           and after_players[99002] == initial_players[99002])

        first_team_ids = {p["name"]: list(p["teams"]) for p in built["leagues"]}
        first_player_ids = B.last_build_ids(game, world).get("clubs") or {}
        second = B.plan(copy.deepcopy(recipe), base, built)
        B.build(second, base, game, True, log=lambda *a: None)
        stable = T.load_plan(game, world)
        ok("repeated Build after NewLife Update preserves team identities",
           {p["name"]: list(p["teams"]) for p in stable["leagues"]} == first_team_ids)
        ok("repeated Build after NewLife Update preserves player identities",
           (B.last_build_ids(game, world).get("clubs") or {}) == first_player_ids)

        current = next(L for L in recipe["leagues"] if L["name"] == name)
        rows3 = rel3.leagues(country_name)
        before_bad = copy.deepcopy(recipe)
        try:
            NL.update_league(recipe, rel3, current, rows3, info=info)
            ok("Update rejects a removed movement endpoint", False)
        except NL.Error as e:
            ok("Update rejects a removed movement endpoint", "99001" in str(e) and "repoint" in str(e))
        ok("failed NewLife endpoint validation leaves the recipe unchanged", recipe == before_bad)

        replace_plan = [{"swaps": [], "replace": [(4124, "99005")], "clubs": []}]
        replace_conflicts = NL._refresh_membership_conflicts(recipe, replace_plan, rel2)
        ok("game-club replacement conflicts with a game-ID movement",
           any("4124" in t and "repoint" in t for t in replace_conflicts))
        # The page sends a copy of BRING_KEYS to the backend worker.
        bring = {key: copy.deepcopy(recipe[key]) for key in ("leagues", *NL.BRING_KEYS) if key in recipe}
        before_bring = copy.deepcopy(bring)
        candidate = dict(replace_plan[0], cid=100)
        with patch.object(NL, "game_league_plan", return_value=[candidate]):
            try:
                NL.refresh_game_leagues(bring, rel2, info, [100])
                ok("Bring rejects a replacement of a referenced club", False)
            except NL.Error as e:
                ok("Bring rejects a replacement of a referenced club", "4124" in str(e))
        ok("failed Bring leaves the copied recipe unchanged", bring == before_bring)
        legacy = copy.deepcopy(recipe)
        legacy.setdefault("edits", {})["swaps"] = [[4124, 127]]
        try:
            B.plan(legacy, base, stable)
            ok("legacy swaps still conflict explicitly with production membership", False)
        except B.PlanProblems as e:
            ok("legacy swaps still conflict explicitly with production membership",
               any("cannot be combined" in str(t) for t in e.problems))

        # Preserve explicit extra rows in a two-division game cup while classifying only the
        # league-derived rows. France's Coupe de France has 36 rows for 18 + 18 and two extras.
        fr_top = next((r, c, t) for r, c, n, t in B.game_leagues(base) if r == 20)
        fr_regs = MK.load(base, "CompetitionRegulation.bin")
        fr_row = next(fr_regs[o:o + MK.REG] for o in range(0, len(fr_regs), MK.REG)
                      if int.from_bytes(fr_regs[o + MK.R_ID:o + MK.R_ID + 2], "little") == 20)
        fr_below = int.from_bytes(fr_row[MK.R_BELOW:MK.R_BELOW + 2], "little")
        fr_low = next((r, c, t) for r, c, n, t in B.game_leagues(base) if r == fr_below)
        france = {"world": "_MembershipExplicitCup", "uecl": True, "leagues": [],
                  M.FIELD: {"version": 1, "movements": [
                      {"club": {"kind": "game", "id": fr_top[2][0]}, "from":
                       {"kind": "game", "competition": fr_top[1], "regulation": 20},
                       "to": {"kind": "game", "competition": fr_low[1],
                              "regulation": fr_below}},
                      {"club": {"kind": "game", "id": fr_top[2][1]}, "from":
                       {"kind": "game", "competition": fr_top[1], "regulation": 20},
                       "to": {"kind": "game", "competition": fr_low[1],
                              "regulation": fr_below}},
                      {"club": {"kind": "game", "id": fr_low[2][0]}, "from":
                       {"kind": "game", "competition": fr_low[1],
                        "regulation": fr_below},
                       "to": {"kind": "game", "competition": fr_top[1], "regulation": 20}},
                      {"club": {"kind": "game", "id": fr_low[2][1]}, "from":
                       {"kind": "game", "competition": fr_low[1],
                        "regulation": fr_below},
                       "to": {"kind": "game", "competition": fr_top[1], "regulation": 20}},
                  ]}}
        fr = B.plan(france, base)
        rule = next(x for x in fr[M.FIELD]["domestic_cup_rules"] if x["competition"] == 18)
        top, low = set(fr_top[2]), set(fr_low[2])
        ok("GAME/GAME movement uses domestic rules without frozen cup snapshots",
           rule["sources"] == [
               {"kind": "game", "competition": fr_top[1], "mode": "all"},
               {"kind": "game", "competition": fr_low[1], "mode": "all"}])
        ok("explicit non-league cup rows are classified, not rewritten as league members",
           set(rule["explicit"]) == cup_teams(base, 18) - top - low
           and len(rule["explicit"]) == 2)
        fr_ents = bytearray(MK.load(base, "CompetitionEntry.bin"))
        explicit_before = {int.from_bytes(fr_ents[o + MK.E_EID:o + MK.E_EID + 4], "little"):
                           bytes(fr_ents[o:o + MK.ENT])
                           for o in range(0, len(fr_ents), MK.ENT)
                           if MK.ent_cid(fr_ents, o) == 18
                           and int.from_bytes(fr_ents[o:o + 4], "little") in set(rule["explicit"])}
        M.apply_entries(M.bind(fr[M.FIELD], fr), fr_ents)
        explicit_after = {int.from_bytes(fr_ents[o + MK.E_EID:o + MK.E_EID + 4], "little"):
                          bytes(fr_ents[o:o + MK.ENT])
                          for o in range(0, len(fr_ents), MK.ENT)
                          if MK.ent_cid(fr_ents, o) == 18
                          and int.from_bytes(fr_ents[o:o + 4], "little") in set(rule["explicit"])}
        ok("explicit cup rows remain byte-identical after GAME/GAME reconciliation",
           explicit_after == explicit_before)

        # OURS/OURS: all domestic cup fields remain regulation/position rules and resolve from
        # effective membership at Build; no movement team IDs are frozen into them.
        upper = {"name": "Rule Upper", "country": "San Marino", "clubs": 10, "legs": 1,
                 "cup": True, "supercup": True, "league_cup": True}
        lower = {"name": "Rule Lower", "country": "San Marino", "clubs": 10, "legs": 1,
                 "above": "Rule Upper", "trophy": True}
        uo = {"kind": "ours", "league": "Rule Upper"}
        lo = {"kind": "ours", "league": "Rule Lower"}
        oursours = {"world": "_MembershipRuleCups", "uecl": False, "leagues": [upper, lower],
                    M.FIELD: {"version": 1, "movements": [
                        {"club": {"kind": "ours", "league": "Rule Lower", "place": 0},
                         "from": lo, "to": uo},
                        {"club": {"kind": "ours", "league": "Rule Lower", "place": 1},
                         "from": lo, "to": uo},
                        {"club": {"kind": "ours", "league": "Rule Upper", "place": 0},
                         "from": uo, "to": lo},
                        {"club": {"kind": "ours", "league": "Rule Upper", "place": 1},
                         "from": uo, "to": lo},
                    ]}}
        rule_plan = B.plan(oursours, base)
        domestic = {c["code"]: c for c in rule_plan["home_cups"]
                    if c["code"].endswith(("_LCUP", "_TCUP"))}
        ok("OURS/OURS league and third cups stay position/rule based",
           set(domestic) == {c["code"] for c in rule_plan["home_cups"]
                             if c["code"].endswith(("_LCUP", "_TCUP"))}
           and all(isinstance(e, (list, tuple)) and len(e) == 2
                   and all(isinstance(x, int) for x in e)
                   for c in domestic.values() for e in c["entry"]))
        own = next(p for p in rule_plan["leagues"] if p["name"] == "Rule Upper")["own_cup"]
        ok("national and super cups remain derived from effective division rules",
           own["name"] and own.get("super") and own.get("below") ==
           next(p["rid"] for p in rule_plan["leagues"] if p["name"] == "Rule Lower"))

        print("test_membership_integration: %d checks passed" % N)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    default = os.path.join(os.environ.get("APPDATA", ""), "FL26ModStudio", "tables27",
                           "common", "etc", "pesdb")
    main(sys.argv[1] if len(sys.argv) > 1 else default)
