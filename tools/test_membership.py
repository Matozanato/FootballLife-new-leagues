"""python tools/test_membership.py [pesdb folder]

Phase 2A production membership engine. Uses FL27 tables and temporary game roots only.
"""

import copy
import csv
import glob
import hashlib
import json
import os
import shutil
import sys
import tempfile
from unittest.mock import patch

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B
import lbplayers as P
import membership as M
import mkleague as MK
import lbgamestadiums as G
import mkkits
import mktactics
import lbservers
import pesdb
from modstudio import newlife as NL
from modstudio.project import Project


N = 0
BASE = None
FL27_EXE = os.environ.get(
    "POC1_FL27_EXE",
    r"C:\Users\vicen\Documents\ModStudio-DevKit\out\worktrees\domestic-cups-overhaul"
    r"\out\domestic-poc-lab\FL27\FL_2027.exe")
BR_A = {"kind": "game", "competition": 21, "regulation": 29}
BR_B = {"kind": "game", "competition": 90, "regulation": 163}


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def game_move(club, src, dst, reason=None):
    m = {"club": {"kind": "game", "id": int(club)}, "from": src, "to": dst}
    if reason:
        m["reason"] = reason
    return m


def ours_move(league, place, src, dst):
    return {"club": {"kind": "ours", "league": league, "place": int(place)},
            "from": src, "to": dst}


def nl_move(club, src, dst):
    return {"club": {"kind": "newlife", "id": int(club)}, "from": src, "to": dst}


def game_root(tmp, name="_FL27Membership"):
    root = os.path.join(tmp, name)
    for d in ("livecpk", "modules", "content"):
        os.makedirs(os.path.join(root, "SiderAddons", d), exist_ok=True)
    os.makedirs(os.path.join(root, "SiderAddons", "content", "kit-server"), exist_ok=True)
    with open(os.path.join(root, "SiderAddons", "sider.ini"), "w", encoding="utf-8") as f:
        f.write('[sider]\ncpk.root = ".\\livecpk\\Base"\n')
    exe = os.path.join(root, "FL_2027.exe")
    try:
        os.link(FL27_EXE, exe)
    except OSError:
        shutil.copyfile(FL27_EXE, exe)
    return root


def db_of(game, world):
    return os.path.join(game, "SiderAddons", "livecpk", world, "common", "etc", "pesdb")


def world_of(game, world):
    return os.path.join(game, "SiderAddons", "livecpk", world)


def load_plan(game, world):
    with open(os.path.join(world_of(game, world), "leaguebuilder-plan.json"), encoding="utf-8") as f:
        return json.load(f)


def memberships(db):
    return {cid: list(teams) for _rid, cid, _name, teams in B.game_leagues(db)}


def membership_of(db, tid):
    ents = MK.load(db, "CompetitionEntry.bin")
    return sorted((MK.ent_cid(ents, o), ents[o + MK.E_ORDER],
                   int.from_bytes(ents[o + MK.E_EID:o + MK.E_EID + 4], "little"))
                  for o in range(0, len(ents), MK.ENT)
                  if int.from_bytes(ents[o:o + 4], "little") == tid)


def player_ids(db, tid):
    sq = P.Squads(db if os.path.exists(os.path.join(db, "Player.bin")) else BASE)
    return sorted(pid for _order, pid, _shirt, _off in sq.by_club.get(tid, []))


def crest_hashes(root, tid):
    pat = os.path.join(root, "common", "render", "symbol", "flag", "e_%06d*.png" % tid)
    return {os.path.relpath(p, root).replace(os.sep, "/"): hashlib.sha256(open(p, "rb").read()).hexdigest()
            for p in sorted(glob.glob(pat))}


def tree_hashes(root):
    return {os.path.relpath(os.path.join(d, n), root):
            hashlib.sha256(open(os.path.join(d, n), "rb").read()).hexdigest()
            for d, _s, names in os.walk(root) for n in names}


def team_record(db, tid):
    raw = pesdb.wesys_unpack(open(os.path.join(db, "Team.bin"), "rb").read())
    for o in range(0, len(raw), B.W.T_REC):
        if int.from_bytes(raw[o + B.W.T_ID:o + B.W.T_ID + 4], "little") == tid:
            return raw[o:o + B.W.T_REC]
    return None


def club_owned_team_record(db, tid):
    """Team.bin bytes that belong to the club, excluding the Other Teams presentation nibble."""
    row = team_record(db, tid)
    if row is None:
        return None
    return row[:B.T_POOL] + row[B.T_POOL + 1:]


def coach_record(db, cid):
    raw = pesdb.wesys_unpack(open(os.path.join(db, "Coach.bin"), "rb").read())
    for o in range(0, len(raw) - 99, 100):
        if int.from_bytes(raw[o:o + 4], "little") == cid:
            return raw[o:o + 100]
    return None


def manager_snapshot(db, tid):
    row = team_record(db, tid)
    cid = int.from_bytes(row[:4], "little")
    return cid, coach_record(db, cid)


def tactics_snapshot(db, tid):
    rows, forms, _headers = mktactics.read(db)
    keys = [key for key, club, _strategy in rows if club == tid]
    return sorted((key, forms.get(key)) for key in keys)


def uniform_entries(path, tid):
    if not path or not os.path.isfile(path):
        return {}
    raw, entries, _header = mkkits.archive(path)
    stem = mkkits.kit_key(tid)[1]
    return {name: hashlib.sha256(raw[off:off + size]).hexdigest()
            for name, off, size in entries if name.startswith(stem)}


def club_asset_hashes(root, tid):
    num, stem = mkkits.kit_key(tid)
    d = os.path.join(root, *mkkits.TEAM_DIR.split("/"), str(num))
    return {name: hashlib.sha256(open(os.path.join(d, name), "rb").read()).hexdigest()
            for name in sorted(os.listdir(d))
            if name.startswith(stem) and os.path.isfile(os.path.join(d, name))} if os.path.isdir(d) else {}


def kit_map_lines(game, tids):
    path = os.path.join(game, "SiderAddons", "content", "kit-server", "map.txt")
    lines = []
    if os.path.isfile(path):
        with open(path, encoding="utf-8") as f:
            lines = f.read().splitlines()
    return {tid: [line for line in lines if line.startswith("%d," % tid)] for tid in tids}


def file_lines(path):
    if not os.path.isfile(path):
        return []
    with open(path, encoding="utf-8") as f:
        return f.read().splitlines()


def custom_kit_folder(root, name):
    p1 = os.path.join(root, name, "p1")
    os.makedirs(p1, exist_ok=True)
    with open(os.path.join(p1, "config.txt"), "w", encoding="utf-8") as f:
        f.write("custom kit for membership PoC\n")
    with open(os.path.join(p1, "u9999p1.ftex"), "wb") as f:
        f.write((name + " texture").encode())
    return os.path.join(root, name)


def make_newlife(folder, base):
    sq = P.Squads(base)
    donor = next(t for t, rows in sorted(sq.by_club.items())
                 if len(rows) >= 22 and all(pid in sq.index for _o, pid, _s, _x in rows))
    os.makedirs(folder)
    with open(os.path.join(folder, "clubs.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["newlife_id", "in_game", "name", "country", "league",
                    "home_kit", "away_kit", "game_id"])
        w.writerow([98305, 0, "Production NL", "Brazil", "Membership NL",
                    "plain #103c8f #ffffff #111111", "", ""])
    with open(os.path.join(folder, "players.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["newlife_id", "game_id", "name", "birth_date", "club_id"] + list(P.FIELDS))
        for i, (_order, pid, _shirt, _off) in enumerate(sorted(sq.by_club[donor])[:22]):
            row = sq.row(pid)
            w.writerow([984100 + i, "", "Production NL %02d" % i, "", 98305] +
                       [row[k] for k in P.FIELDS])
    with open(os.path.join(folder, "newlife.json"), "w", encoding="utf-8") as f:
        json.dump({"name": "Production Membership NL", "version": "p2a", "format": 1}, f)
    return NL.Release(folder)


def mixed_recipe(world, moves=None, formation=None):
    upper = {"name": "Membership Upper", "country": "Brazil", "clubs": 10, "legs": 1}
    lower = {"name": "Membership Lower", "country": "Brazil", "clubs": 10, "legs": 1, "above": 163}
    lower["club_formations"] = [formation or "", "", "", "", "", "", "", "", "", ""]
    lower["club_coaches"] = ["Custom Lower Manager"] + [""] * 9
    r = {"world": world, "uecl": False, "leagues": [upper, lower],
         "players": {"Membership Lower/0": {"game_stadium": 7}}}
    if moves is not None:
        r[M.FIELD] = {"version": 1, "movements": moves}
    return r


def plan_problems(recipe, base):
    try:
        B.plan(recipe, base)
        return []
    except B.PlanProblems as e:
        return [str(t) for t in e.problems]
    except B.BuildError as e:
        return [str(e)]


def main(base):
    global BASE
    BASE = base
    tmp = tempfile.mkdtemp(prefix="membership-p2a-")
    game = game_root(tmp)
    B.use_game(game)
    try:
        # Schema and Project transaction/Undo/Redo.
        r0 = {"world": "_Schema", "leagues": []}
        M.set_movements(r0, [game_move(1245, BR_A, BR_B)])
        ok("production schema is versioned and documented in the plan",
           r0[M.FIELD]["version"] == 1 and r0[M.FIELD]["movements"][0]["club"]["kind"] == "game")
        ok("a membership-only recipe is a real recipe change", B.has_edits(r0))
        M.set_movements(r0, [])
        ok("an empty membership batch removes the recipe key", M.FIELD not in r0)

        pr = Project(None)
        pr.recipe.clear()
        pr.recipe.update({"world": "_UndoMembership", "leagues": [],
                          M.FIELD: {"version": 1,
                                    "movements": [game_move(1245, BR_A, BR_B),
                                                  game_move(2450, BR_B, BR_A)]}})
        pr._forget()
        before = copy.deepcopy(pr.recipe)
        changed = copy.deepcopy(pr.recipe[M.FIELD]["movements"])
        changed[0], changed[1] = changed[1], changed[0]
        pr.edit_membership(changed)
        after = copy.deepcopy(pr.recipe)
        ok("Project.edit_membership creates one Undo step", pr.can_undo() and after == pr.recipe)
        ok("Undo restores the complete membership batch", pr.undo() and pr.recipe == before)
        ok("Redo restores the complete membership batch", pr.redo() and pr.recipe == after)
        steps = len(pr._undo)
        pr.edit_membership(changed)
        ok("an unchanged membership batch creates no step", len(pr._undo) == steps)

        pr2 = Project(None)
        pr2.recipe.clear()
        pr2.recipe.update({
            "world": "_ProjectMembership", "players": {},
            "leagues": [{"name": "Old Name", "country": "Brazil", "clubs": 10, "legs": 1},
                        {"name": "Other", "country": "Brazil", "clubs": 10, "legs": 1}],
            M.FIELD: {"version": 1, "movements": [{
                "club": {"kind": "ours", "league": "Old Name", "place": 5},
                "from": {"kind": "ours", "league": "Old Name"},
                "to": {"kind": "ours", "league": "Other"},
            }]},
        })
        pr2._forget()
        pr2.rename_league("Old Name", "New Name")
        pr2.touch()
        refs = pr2.recipe[M.FIELD]["movements"][0]
        ok("Project league rename follows membership identities",
           refs["club"]["league"] == "New Name" and refs["from"]["league"] == "New Name")
        ok("Undo restores membership league identities", pr2.undo() and
           pr2.recipe[M.FIELD]["movements"][0]["club"]["league"] == "Old Name")
        pr3 = Project(None)
        pr3.recipe.clear()
        pr3.recipe.update(copy.deepcopy({
            "world": "_ShiftMembership", "players": {},
            "leagues": [{"name": "Shift League", "country": "Brazil", "clubs": 10, "legs": 1}],
            M.FIELD: {"version": 1, "movements": [{
                "club": {"kind": "ours", "league": "Shift League", "place": 5},
                "from": {"kind": "ours", "league": "Shift League"},
                "to": {"kind": "game", "competition": 90, "regulation": 163},
            }]},
        }))
        ok("Project insert shifts a builder club's membership place",
           pr3.shift_places("Shift League", 2, 1)
           and pr3.recipe[M.FIELD]["movements"][0]["club"]["place"] == 6)

        before_delete = copy.deepcopy(pr3.recipe)
        undo_count = len(pr3._undo)
        ok("deleting a referenced non-final slot preserves the recipe and undo history",
           not pr3.shift_places("Shift League", 6, -1)
           and pr3.recipe == before_delete and len(pr3._undo) == undo_count)

        ok("deleting an unreferenced earlier slot keeps the movement on the same club",
           pr3.shift_places("Shift League", 2, -1)
           and pr3.recipe[M.FIELD]["movements"][0]["club"]["place"] == 5)

        pr4 = Project(None)
        pr4.recipe.clear()
        pr4.recipe.update({
            "world": "_KitUndoMembership", "players": {},
            "leagues": [
                {"name": "Kit A", "country": "Brazil", "clubs": 10, "legs": 1,
                 "club_kits": ["plain #111111 #ffffff #eeeeee"] + [""] * 9,
                 "club_away_kits": ["plain #ffffff #111111 #eeeeee"] + [""] * 9,
                 "club_third_kits": ["stripes #222222 #dddddd #ffffff"] + [""] * 9,
                 "kit_folders": ["custom/a"] + [""] * 9},
                {"name": "Kit B", "country": "Brazil", "clubs": 10, "legs": 1,
                 "club_kits": ["plain #333333 #cccccc #ffffff"] + [""] * 9,
                 "kit_folders": ["custom/b"] + [""] * 9},
            ],
            M.FIELD: {"version": 1, "movements": [
                ours_move("Kit A", 0, {"kind": "ours", "league": "Kit A"},
                          {"kind": "ours", "league": "Kit B"}),
                ours_move("Kit B", 0, {"kind": "ours", "league": "Kit B"},
                          {"kind": "ours", "league": "Kit A"}),
            ]},
        })
        pr4._forget()
        kit_lists_before = [
            {key: copy.deepcopy(pr4.recipe["leagues"][i].get(key))
             for key in ("club_kits", "club_away_kits", "club_third_kits", "kit_folders")
             if key in pr4.recipe["leagues"][i]}
            for i in range(2)
        ]
        pr4.edit_membership(list(reversed(copy.deepcopy(pr4.recipe[M.FIELD]["movements"]))))
        ok("membership Undo/Redo leaves recipe-position kit references untouched",
           pr4.undo() and all(pr4.recipe["leagues"][i].get(key) == value
                              for i, values in enumerate(kit_lists_before)
                              for key, value in values.items())
           and pr4.redo()
           and all(pr4.recipe["leagues"][i].get(key) == value
                   for i, values in enumerate(kit_lists_before)
                   for key, value in values.items()))

        # GAME/GAME: two up and two down, not one-to-one pairs.
        world = "_MembershipGameGame"
        moves = [game_move(2450, BR_B, BR_A), game_move(5143, BR_B, BR_A),
                 game_move(1245, BR_A, BR_B), game_move(1246, BR_A, BR_B)]
        rg = {"world": world, "uecl": False, "leagues": [],
              "edits": {"clubs": {"2450": {"name": "Original Membership Test"}}},
              M.FIELD: {"version": 1, "movements": moves}}
        pl = B.plan(rg, base)
        original_squads = {t: player_ids(base, t) for t in (2450, 5143, 1245, 1246)}
        ok("GAME/GAME plan has no frozen team-list snapshot",
           "teams" not in pl[M.FIELD]["movements"][0]["from"])
        B.build(pl, base, game, False, log=lambda *t: None)
        db = db_of(game, world)
        got = memberships(db)
        ok("GAME/GAME moves two clubs in each direction",
           2450 in got[21] and 5143 in got[21] and 1245 in got[90] and 1246 in got[90])
        ok("GAME/GAME preserves both league sizes", len(got[21]) == 20 and len(got[90]) == 20)
        ok("GAME/GAME preserves an explicit continental entry for 1246",
           5 in [c for c, _o, _e in membership_of(db, 1246)])
        ok("GAME/GAME preserves original club and player identities",
           all(player_ids(db, t) == rows for t, rows in original_squads.items()))

        # Drive the ordinary Build dispatcher with a genuine saved input record and prior plan.
        pr = Project(None)
        pr.recipe.clear()
        pr.recipe.update(copy.deepcopy(rg))
        pr._forget()

        def rebuild_game():
            full, log = [], []
            planned = B.plan(pr.recipe, base, load_plan(game, world))
            B.build(planned, base, game, True, log=log.append,
                    before_full=lambda: full.append(True))
            return bool(full), log

        full, log = rebuild_game()
        ok("an unchanged membership recipe takes the incremental path",
           not full and any("only pictures changed" in s for s in log))
        pr.recipe.setdefault("edits", {}).setdefault("clubs", {})["2450"] = {"name": "A Membership Test"}
        full, log = rebuild_game()
        ok("a rename with membership safely rebuilds ordered league and cup rows (%s)" %
           [s for s in log if "full Build" in s or "only names" in s],
           full and any("names changed in a world with membership" in s for s in log)
           and 2450 in memberships(db)[21])
        pr.edit_membership(moves[:1] + moves[2:3])
        full, _log = rebuild_game()
        ok("changing a batch forces a full Build with the new membership",
           full and 2450 in memberships(db)[21] and 5143 in memberships(db)[90])
        pr.edit_membership([])
        full, _log = rebuild_game()
        ok("removing a batch forces a full Build and clears the plan state",
           full and set(memberships(db)[21]) == set(memberships(base)[21])
           and M.FIELD not in load_plan(game, world))
        undone = pr.undo()
        full, _log = rebuild_game()
        ok("Undo restores the prior batch and invalidates the Build",
           undone and full and 2450 in memberships(db)[21])
        redone = pr.redo()
        full, _log = rebuild_game()
        ok("Redo removes the batch and invalidates the Build again",
           redone and full and set(memberships(db)[21]) == set(memberships(base)[21]))

        # Mixed batch: builder promotion, builder relegation, multiple movements, OURS/OURS and
        # NewLife identity, all in one batch.
        world = "_MembershipMixed"
        lower_ref = {"kind": "ours", "league": "Membership Lower"}
        upper_ref = {"kind": "ours", "league": "Membership Upper"}
        base_recipe = mixed_recipe(world, formation=B.formations(base)[0]["label"])
        lower_source = base_recipe["leagues"][1]
        upper_source = base_recipe["leagues"][0]
        lower_source["club_names"] = ["Lower Kit %02d" % i for i in range(10)]
        upper_source["club_names"] = ["Upper Kit %02d" % i for i in range(10)]
        lower_source["club_kits"] = ["stripes #104b9c #ffffff #f1c40f"] + [""] * 9
        lower_source["club_away_kits"] = ["plain #ffffff #104b9c #f1c40f"] + [""] * 9
        lower_source["club_third_kits"] = ["hoops #1b1b1b #e67e22 #ffffff"] + [""] * 9
        upper_source["club_kits"] = ["plain #7f1d1d #ffffff #111111"] + [""] * 9
        upper_source["club_away_kits"] = ["plain #ffffff #7f1d1d #111111"] + [""] * 9
        custom_folder = custom_kit_folder(os.path.join(tmp, "custom-kits"), "Lower Kit 00")
        lower_source["kit_folders"] = [custom_folder] + [""] * 9
        sleeve_map = os.path.join(game, "SiderAddons", "content", "SleeveBadge", "map.txt")
        os.makedirs(os.path.dirname(sleeve_map), exist_ok=True)
        with open(sleeve_map, "w", encoding="utf-8") as f:
            f.write('21, "Brasileirao sleeve badge"\n')
        rel = make_newlife(os.path.join(tmp, "newlife"), base)
        NL.put_club(base_recipe, rel, base_recipe["leagues"][1], 3, "98305", B.game_info(base))
        initial = B.plan(base_recipe, base)
        B.build(initial, base, game, False, log=lambda *t: None)
        initial_plan = load_plan(game, world)
        initial_db = db_of(game, world)
        lbservers.write(initial_plan, os.path.join(game, "SiderAddons"),
                        log=lambda *t: None, root=world_of(game, world))
        # Match Switch on: the release publishes freshly drawn menu kits after the map.
        B.menu_kits_drawn(initial_plan, world_of(game, world), game, log=lambda *t: None)
        lower_plan = next(p for p in initial_plan["leagues"] if p["name"] == "Membership Lower")
        upper_plan = next(p for p in initial_plan["leagues"] if p["name"] == "Membership Upper")
        tracked = {
            "lower0": lower_plan["teams"][0],
            "lower1": lower_plan["teams"][1],
            "lower2": lower_plan["teams"][2],
            "upper0": upper_plan["teams"][0],
            "upper1": upper_plan["teams"][1],
            "nl": lower_plan["newlife_tid"]["98305"],
        }
        game_ids = (1245, 5973, 2450, 5143)
        before_players = copy.deepcopy(B.last_build_ids(game, world).get("clubs") or {})
        before_assets = {k: crest_hashes(world_of(game, world), t) for k, t in tracked.items()}
        before_kit_assets = {k: club_asset_hashes(world_of(game, world), t)
                             for k, t in tracked.items()}
        base_uniform = B.kits_for(base, game)
        world_uniform = os.path.join(world_of(game, world), B.UNIPAR.replace("/", os.sep))
        before_uniform = {tid: uniform_entries(world_uniform, tid) for tid in game_ids}
        before_base_uniform = {tid: uniform_entries(base_uniform, tid) for tid in game_ids}
        before_game_records = {tid: club_owned_team_record(initial_db, tid) for tid in game_ids}
        before_managers = {tid: manager_snapshot(initial_db, tid) for tid in game_ids + (tracked["lower0"],)}
        before_tactics = {tid: tactics_snapshot(initial_db, tid)
                          for tid in game_ids + (tracked["lower0"],)}
        before_kit_lines = kit_map_lines(game, game_ids + tuple(tracked.values()))
        before_recipe_kits = {
            "lower": [copy.deepcopy(lower_plan.get(key) or []) for key in
                      ("club_kits", "club_away_kits", "club_third_kits", "kit_folders")],
            "upper": [copy.deepcopy(upper_plan.get(key) or []) for key in
                      ("club_kits", "club_away_kits", "club_third_kits", "kit_folders")],
        }
        derby_path = os.path.join(base, "Derby.bin")
        before_derby = hashlib.sha256(open(derby_path, "rb").read()).hexdigest()

        moves = [
            ours_move("Membership Lower", 0, lower_ref, BR_B),
            ours_move("Membership Lower", 1, lower_ref, BR_B),
            game_move(2450, BR_B, lower_ref),
            game_move(5143, BR_B, lower_ref),
            game_move(1245, BR_A, BR_B),
            game_move(5973, BR_B, BR_A),
            ours_move("Membership Upper", 0, upper_ref, lower_ref),
            ours_move("Membership Lower", 2, lower_ref, upper_ref),
            nl_move(98305, lower_ref, upper_ref),
            ours_move("Membership Upper", 1, upper_ref, lower_ref),
        ]
        moved_recipe = copy.deepcopy(base_recipe)
        moved_recipe[M.FIELD] = {"version": 1, "movements": moves}
        moved = B.plan(moved_recipe, base, initial_plan)
        B.build(moved, base, game, True, log=lambda *t: None)
        built = load_plan(game, world)
        lbservers.write(built, os.path.join(game, "SiderAddons"),
                        log=lambda *t: None, root=world_of(game, world))
        db = db_of(game, world)
        got = memberships(db)
        lower_cid = next(p for p in built["leagues"] if p["name"] == "Membership Lower")["cid"]
        upper_cid = next(p for p in built["leagues"] if p["name"] == "Membership Upper")["cid"]
        ok("mixed batch promotes two builder clubs into the game league",
           tracked["lower0"] in got[90] and tracked["lower1"] in got[90])
        ok("mixed batch relegates two game clubs into OURS",
           2450 in got[lower_cid] and 5143 in got[lower_cid])
        ok("mixed batch moves game clubs both ways between original leagues",
           1245 in got[90] and 5973 in got[21])
        ok("mixed batch moves multiple OURS/OURS clubs both ways",
           tracked["upper0"] in got[lower_cid] and tracked["lower2"] in got[upper_cid]
           and tracked["upper1"] in got[lower_cid])
        ok("mixed batch moves a NewLife identity into another OURS league",
           tracked["nl"] in got[upper_cid])
        ok("mixed batch preserves GAME, OURS and NewLife league sizes",
           len(got[90]) == 20 and len(got[lower_cid]) == 10 and len(got[upper_cid]) == 10)
        after_players = B.last_build_ids(game, world).get("clubs") or {}
        ok("builder and NewLife player-ID maps survive membership", after_players == before_players)
        ok("builder and NewLife crest assets survive membership",
           all(crest_hashes(world_of(game, world), tid) == before_assets[k]
               for k, tid in tracked.items()))
        ok("builder and NewLife team identities survive membership",
           all(tid in set(got[90]) | set(got[lower_cid]) | set(got[upper_cid])
               for tid in tracked.values()))
        after_uniform = os.path.join(world_of(game, world), B.UNIPAR.replace("/", os.sep))
        after_uniform_entries = {tid: uniform_entries(after_uniform, tid) for tid in game_ids}
        if any(after_uniform_entries[tid] != before_base_uniform[tid] or
               before_uniform[tid] != before_base_uniform[tid] for tid in game_ids):
            print("kit comparison:", {
                tid: (sorted(before_base_uniform[tid]), sorted(before_uniform[tid]),
                      sorted(after_uniform_entries[tid]))
                for tid in game_ids
                if after_uniform_entries[tid] != before_base_uniform[tid] or
                before_uniform[tid] != before_base_uniform[tid]
            })
        ok("GAME/GAME and GAME/OURS movements preserve every shipped kit mapping",
           all(after_uniform_entries[tid] == before_base_uniform[tid] == before_uniform[tid]
               for tid in game_ids))
        ok("builder and NewLife generated kit assets stay bound to their team ids",
           all(club_asset_hashes(world_of(game, world), tid) == before_kit_assets[k] and
               bool(before_kit_assets[k])
               for k, tid in tracked.items()))
        ok("club-owned game metadata is preserved across original-league movements",
           all(club_owned_team_record(db, tid) == before_game_records[tid]
               for tid in game_ids))
        ok("explicit stadium, formation and manager stay with the promoted builder club",
           G.read_team_bin(os.path.join(db, "Team.bin"))[tracked["lower0"]] == 7
           and tactics_snapshot(db, tracked["lower0"]) == before_tactics[tracked["lower0"]]
           and manager_snapshot(db, tracked["lower0"]) == before_managers[tracked["lower0"]]
           and bool(before_tactics[tracked["lower0"]]))
        ok("game-club manager and formation metadata stays bound to its team id",
           all(manager_snapshot(db, tid) == before_managers[tid]
               and tactics_snapshot(db, tid) == before_tactics[tid] for tid in game_ids))
        if not before_kit_lines[tracked["lower0"]]:
            print("kit map diagnostics:", {
                d: sorted(os.listdir(os.path.join(game, "SiderAddons", "content", d)))
                for d in os.listdir(os.path.join(game, "SiderAddons", "content"))
            })
        ok("Kit Server team-id lines do not move to another club",
           kit_map_lines(game, game_ids + tuple(tracked.values())) == before_kit_lines
           and bool(before_kit_lines[tracked["lower0"]]))
        ok("competition sleeve badge stays competition-bound, not club-bound",
           any(line.startswith("21,") and "Brasileirao sleeve badge" in line
               for line in file_lines(sleeve_map)))
        after_recipe = {
            "lower": [copy.deepcopy(next(p for p in built["leagues"]
                                         if p["name"] == "Membership Lower").get(key) or [])
                      for key in ("club_kits", "club_away_kits", "club_third_kits", "kit_folders")],
            "upper": [copy.deepcopy(next(p for p in built["leagues"]
                                         if p["name"] == "Membership Upper").get(key) or [])
                      for key in ("club_kits", "club_away_kits", "club_third_kits", "kit_folders")],
        }
        ok("recipe-position kit references remain aligned with the same clubs",
           after_recipe == before_recipe_kits
           and bool(after_recipe["lower"][0][0]) and bool(after_recipe["upper"][0][0]))
        ok("NewLife kit assignment remains on the NewLife club after OURS/OURS movement",
           any("103c8f" in str(x) for x in after_recipe["lower"][0]))
        ok("shipped Derby.bin is untouched and no world-specific rivalry table is invented",
           hashlib.sha256(open(derby_path, "rb").read()).hexdigest() == before_derby
           and not os.path.exists(os.path.join(db, "Derby.bin")))
        ok("production membership plan declares the Phase 2B classified entry policy",
           built[M.FIELD]["entry_policy"] == M.ENTRY_POLICY)
        ok("production membership state exposes effective memberships for Phase 2B",
           str(lower_cid) in built[M.FIELD]["effective_membership"])

        first_entries = MK.load(db, "CompetitionEntry.bin")
        first_ids = {p["name"]: list(p["teams"]) for p in built["leagues"]}
        first_players = copy.deepcopy(after_players)
        first_kit_assets = {tid: club_asset_hashes(world_of(game, world), tid)
                            for tid in tracked.values()}
        first_uniform = {tid: uniform_entries(after_uniform, tid) for tid in game_ids}
        first_kit_lines = kit_map_lines(game, game_ids + tuple(tracked.values()))
        second = B.plan(copy.deepcopy(moved_recipe), base, built)
        with patch.object(B, "pictures_only", return_value=False):
            B.build(second, base, game, True, log=lambda *t: None)
        stable = load_plan(game, world)
        lbservers.write(stable, os.path.join(game, "SiderAddons"),
                        log=lambda *t: None, root=world_of(game, world))
        ok("repeated membership Build preserves every team id",
           {p["name"]: list(p["teams"]) for p in stable["leagues"]} == first_ids)
        ok("repeated membership Build preserves every player id",
           (B.last_build_ids(game, world).get("clubs") or {}) == first_players)
        stable_uniform = os.path.join(world_of(game, world), B.UNIPAR.replace("/", os.sep))
        ok("repeated Build preserves GAME, builder and NewLife kit mappings and assets",
           {tid: uniform_entries(stable_uniform, tid) for tid in game_ids} == first_uniform
           and {tid: club_asset_hashes(world_of(game, world), tid) for tid in tracked.values()}
           == first_kit_assets
           and kit_map_lines(game, game_ids + tuple(tracked.values())) == first_kit_lines
           and any(line.startswith("21,") and "Brasileirao sleeve badge" in line
                   for line in file_lines(sleeve_map)))

        ok("repeated Build keeps the same effective membership and entry order",
           stable[M.FIELD]["effective_membership"] == built[M.FIELD]["effective_membership"]
           and memberships(db) == got
           and MK.load(db, "CompetitionEntry.bin") == first_entries)

        # Membership-derived national-cup participation uses effective membership. Explicitly
        # club-bound entries are covered by the continental identity assertion above.
        world = "_MembershipNationalCup"
        cup_recipe = {
            "world": world, "uecl": False,
            "leagues": [
                {"name": "Cup Upper", "country": "San Marino", "clubs": 10, "legs": 1,
                 "cup": True, "cup_top_only": True},
                {"name": "Cup Lower", "country": "San Marino", "clubs": 10, "legs": 1,
                 "above": "Cup Upper"},
            ],
            M.FIELD: {"version": 1, "movements": [
                ours_move("Cup Upper", 0, {"kind": "ours", "league": "Cup Upper"},
                          {"kind": "ours", "league": "Cup Lower"}),
                ours_move("Cup Upper", 1, {"kind": "ours", "league": "Cup Upper"},
                          {"kind": "ours", "league": "Cup Lower"}),
                ours_move("Cup Lower", 0, {"kind": "ours", "league": "Cup Lower"},
                          {"kind": "ours", "league": "Cup Upper"}),
                ours_move("Cup Lower", 1, {"kind": "ours", "league": "Cup Lower"},
                          {"kind": "ours", "league": "Cup Upper"}),
            ]},
        }
        youth_recipe = copy.deepcopy(cup_recipe)
        youth_recipe["leagues"][1]["age_limit"] = [16, 19]
        ok("youth movement endpoints fail at planning",
           any("unsupported split, regional or youth" in s for s in plan_problems(youth_recipe, base)))
        B.build(B.plan(cup_recipe, base), base, game, False, log=lambda *t: None)
        cup_plan = load_plan(game, world)
        cup_db = db_of(game, world)
        cup_upper = next(p for p in cup_plan["leagues"] if p["name"] == "Cup Upper")
        cup_cid = cup_upper["own_cup"]["cid"]
        ents = MK.load(cup_db, "CompetitionEntry.bin")
        cup_teams = {int.from_bytes(ents[o:o + 4], "little")
                     for o in range(0, len(ents), MK.ENT) if MK.ent_cid(ents, o) == cup_cid}
        cup_lower = next(p for p in cup_plan["leagues"] if p["name"] == "Cup Lower")
        cup_expected = (set(M.effective_teams(cup_plan, cup_upper))
                        | set(M.effective_teams(cup_plan, cup_lower)))
        ok("national cup is regenerated from effective membership",
           cup_teams == cup_expected)

        # Schema and batch validation.
        invalid = [
            ("wrong version", {M.FIELD: {"version": 2, "movements": [game_move(1245, BR_A, BR_B)]}}),
            ("unknown key", {M.FIELD: {"version": 1, "movements": [
                dict(game_move(1245, BR_A, BR_B), typo=True)]}}),
            ("invalid destination", {M.FIELD: {"version": 1, "movements": [
                game_move(1245, BR_A, {"kind": "ours", "league": "Missing"})]}}),
            ("duplicate club instruction", {M.FIELD: {"version": 1, "movements": [
                game_move(1245, BR_A, BR_B), game_move(1245, BR_A, BR_B)]}}),
            ("wrong source", {M.FIELD: {"version": 1, "movements": [
                game_move(1245, BR_B, BR_A)]}}),
            ("already in destination", {M.FIELD: {"version": 1, "movements": [
                game_move(2450, BR_B, BR_A)]}}),
        ]
        for name, extra in invalid:
            recipe = dict({"world": "_InvalidMembership", "uecl": False, "leagues": []}, **extra)
            errs = plan_problems(recipe, base)
            ok("%s is rejected" % name, bool(errs))

        unbalanced = {"world": "_InvalidMembership", "uecl": False, "leagues": [],
                      M.FIELD: {"version": 1, "movements": [game_move(2450, BR_B, BR_A)]}}
        errs = plan_problems(unbalanced, base)
        ok("unbalanced batch is rejected", any("preserve league size" in t for t in errs))

        cross = {"world": "_InvalidMembership", "uecl": False,
                 "leagues": [{"name": "Brazil Ours", "country": "Brazil", "clubs": 10, "legs": 1}],
                 M.FIELD: {"version": 1, "movements": [
                     ours_move("Brazil Ours", 0,
                               {"kind": "ours", "league": "Brazil Ours"},
                               {"kind": "game", "competition": 22, "regulation": 30})]}}
        errs = plan_problems(cross, base)
        ok("cross-country movement is rejected",
           any("different countries" in t for t in errs))
        both = {"world": "_MixedMechanisms", "uecl": False, "leagues": [],
                "edits": {"swaps": [[1245, 2450]]},
                M.FIELD: {"version": 1, "movements": [game_move(1245, BR_A, BR_B)]}}
        ok("legacy swaps and production membership are never silently combined",
           any("cannot be combined" in t for t in plan_problems(both, base)))

        # Legacy swaps stay separate and are not translated into membership.
        world = "_LegacyMembershipSwaps"
        legacy = {"world": world, "uecl": False, "leagues": [],
                  "edits": {"swaps": [[1245, 2450]]}}
        lp = B.plan(legacy, base)
        ok("legacy edits.swaps plans without production membership", M.FIELD not in lp)
        B.build(lp, base, game, False, log=lambda *t: None)
        got = memberships(db_of(game, world))
        ok("legacy swap still moves both game clubs", 1245 in got[90] and 2450 in got[21])

        # Publication safety: a failed production validation never swaps the world.
        before = tree_hashes(world_of(game, moved_recipe["world"]))
        real_apply = M.apply_entries

        def fail(_state, _ents):
            raise M.Error("intentional production membership failure")

        M.apply_entries = fail
        old_pictures = B.pictures_only
        B.pictures_only = lambda *a, **k: False
        try:
            bad = B.plan(copy.deepcopy(moved_recipe), base, stable)
            try:
                B.build(bad, base, game, True, log=lambda *t: None)
                ok("failed production membership stops Build", False)
            except B.BuildError as e:
                ok("failed production membership stops Build",
                   "intentional production membership failure" in str(e))
        finally:
            M.apply_entries = real_apply
            B.pictures_only = old_pictures
        ok("failed production membership leaves the published world unchanged",
           tree_hashes(world_of(game, moved_recipe["world"])) == before)

        # Round-trip from a plan keeps the public key and never invents the private one.
        rt = B.recipe_from_plan(stable, base)
        ok("recipe_from_plan preserves production membership",
           rt.get(M.FIELD) == moved_recipe[M.FIELD])
        ok("production plan contains no private _membership_poc state",
           "_membership_poc" not in stable)

        print("test_membership: %d checks passed" % N)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    default = os.path.join(os.environ.get("APPDATA", ""), "FL26ModStudio", "tables27",
                           "common", "etc", "pesdb")
    main(sys.argv[1] if len(sys.argv) > 1 else default)
