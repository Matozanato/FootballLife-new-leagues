"""Compare membership club renames through the normal and forced-full dispatchers."""

import copy
import hashlib
from pathlib import Path
import shutil
import sys
import tempfile
import time
from unittest.mock import patch

import leaguebuilder as B
import test_membership as T


WORLD = "_FL26MembershipNamesParity"
# These describe caches and paths to the outputs, whose content is checked separately.
CACHES = {B.INPUT, "leaguebuilder-kits.json", "leaguebuilder-plan.json"}


def fixture(root, base):
    upper = {"kind": "ours", "league": "Membership Upper"}
    lower = {"kind": "ours", "league": "Membership Lower"}
    german = {"kind": "ours", "league": "Membership German Lower"}
    bundesliga = {"kind": "game", "regulation": 50, "competition": 39}
    recipe = T.mixed_recipe(WORLD, [
        T.ours_move(lower["league"], 0, lower, T.BR_B),
        T.game_move(2450, T.BR_B, lower),
        T.ours_move(upper["league"], 0, upper, lower),
        T.nl_move(98305, lower, upper),
        T.game_move(4124, bundesliga, german),
        T.ours_move(german["league"], 0, german, bundesliga),
    ])
    recipe["uecl"] = True
    recipe["europe_first"] = {"ucl": [f"{german['league']}/0"]}
    recipe["leagues"].append({"name": german["league"], "country": "Germany", "clubs": 10,
                              "legs": 1, "above": 50, "cup_top_only": True})
    for prefix, league in zip(("Upper", "Lower"), recipe["leagues"]):
        league["club_names"] = [f"{prefix} Parity {i:02d}" for i in range(10)]
        league["club_abbrs"] = [f"{prefix[0]}{i:02d}" for i in range(10)]
        league["club_kits"] = ["plain #103c8f #ffffff #111111"] + [""] * 9
    release = T.make_newlife(str(root / "newlife"), base)
    T.NL.put_club(recipe, release, recipe["leagues"][1], 3, "98305", B.game_info(base))
    recipe.setdefault("edits", {}).setdefault("clubs", {})["2450"] = {"name": "Membership Game Name"}
    return recipe


def build(game, base, recipe, *, first=False, force=False):
    previous = None if first else T.load_plan(game, WORLD)
    full, log = [], []
    B.use_game(game)
    start = time.perf_counter()
    planned = B.plan(copy.deepcopy(recipe), base, previous)
    if force:
        with patch.object(B, "pictures_only", return_value=False):
            B.build(planned, base, game, True, log=log.append)
    else:
        B.build(planned, base, game, not first, log=log.append,
                before_full=lambda: full.append(True))
    elapsed = time.perf_counter() - start
    return T.load_plan(game, WORLD), elapsed, bool(full), log


def files(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in root.rglob("*") if p.is_file() and p.name not in CACHES}


def main(base):
    with tempfile.TemporaryDirectory(prefix="membership-names-") as folder:
        root = Path(folder)
        quick, full = (T.game_root(folder, tag) for tag in ("quick", "full"))
        B.use_game(quick)
        project = T.Project(None)
        project.recipe.clear()
        project.recipe.update(fixture(root, base))
        recipe_path = str(root / "recipe.json")
        project.save(recipe_path)
        project.open(recipe_path)
        recipe = project.recipe
        initial, *_ = build(quick, base, recipe, first=True)
        quick_root, full_root = (Path(T.world_of(game, WORLD)) for game in (quick, full))
        shutil.copytree(quick_root, full_root)
        state = initial[T.M.FIELD]
        assert state["domestic_cup_rules"] and state["evidence"]["domestic_cups"]
        moves = state["movements"]
        assert {m["club"]["kind"] for m in moves} == {"game", "ours", "newlife"}
        game_db = T.db_of(quick, WORLD)
        club_ids = [m["team_id"] for m in moves]
        squads = {t: T.player_ids(game_db, t) for t in club_ids}
        first_rosters = state["effective_membership"]
        assert {len(teams) for teams in first_rosters.values()} == {10, 18, 20}
        assert f"first 0 {moves[-1]['team_id']}" in (quick_root / B.MARK).read_text(encoding="utf-8")
        assert T.crest_hashes(str(quick_root), moves[0]["team_id"])
        assert T.club_asset_hashes(str(quick_root), moves[0]["team_id"])

        def compare(label, *, reason=None, order_changed=False):
            project.save(recipe_path)
            saved = T.Project(None)
            saved.open(recipe_path)
            draft = saved.recipe
            qp, qt, did_full, log = build(quick, base, draft)
            fp, ft, *_ = build(full, base, draft, force=True)
            assert did_full == bool(reason), (label, log)
            assert any((reason or "only names") in line for line in log), (label, log)
            differing = {k for k in qp.keys() | fp.keys() if qp.get(k) != fp.get(k)}
            assert not differing, (label, differing)
            a, b = files(quick_root), files(full_root)
            assert a == b, (label, sorted(k for k in a.keys() | b.keys() if a.get(k) != b.get(k)))
            recovered = B.recipe_from_plan(qp, base)
            assert recovered[T.M.FIELD] == draft[T.M.FIELD], label
            assert recovered["leagues"][1]["club_names"] == draft["leagues"][1]["club_names"], label
            assert [m["team_id"] for m in qp[T.M.FIELD]["movements"]] == club_ids
            assert {t: T.player_ids(game_db, t) for t in club_ids} == squads
            from_tables = {"effective_membership": {}, "movements": qp[T.M.FIELD]["movements"]}
            T.M.capture_effective(from_tables, B.M.load(game_db, "CompetitionEntry.bin"))
            assert qp[T.M.FIELD]["effective_membership"] == from_tables["effective_membership"]
            assert (qp[T.M.FIELD]["effective_membership"] != first_rosters) == order_changed
            print(f"{label}: {'full fallback' if did_full else 'names-only'} "
                  f"{qt:.2f}s, forced full {ft:.2f}s, {len(a)} files match")

        project.recipe["edits"]["clubs"]["2450"]["name"] = "Membership Game Name Renewed"
        project._remember(separate=True)
        compare("GAME rename")
        project.recipe["leagues"][1]["club_names"][0] = "Lower Parity 00 Renewed"
        project._remember(separate=True)
        compare("OURS rename")
        project.recipe["leagues"][1]["club_names"][3] = "Production NL Renewed"
        project._remember(separate=True)
        compare("NewLife rename")
        assert project.undo()
        compare("Undo NewLife rename")
        assert project.redo()
        compare("Redo NewLife rename")
        project.recipe["leagues"][1]["club_names"][0] = "Zebra Parity"
        project._remember(separate=True)
        compare("Order-changing rename", reason="changes league order", order_changed=True)
        project.recipe["leagues"][1]["club_abbrs"][3] = ""
        project._remember(separate=True)
        compare("Generated abbreviation fallback", reason="cannot preserve club abbreviations", order_changed=True)


if __name__ == "__main__":
    main(sys.argv[1])
