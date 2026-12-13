"""Reverting legacy recipe swaps restores original tables on the next full Build."""
import copy
import sys
import tempfile
from pathlib import Path

from PySide6.QtCore import QCoreApplication

import leaguebuilder as B
import test_membership as T
from modstudio.project import Project


def main(base):
    app = QCoreApplication.instance() or QCoreApplication([])
    T.BASE = base
    world = "_FL26ExchangeLegacyAudit"
    recipe = {"world": world, "uecl": False, "leagues": [
                  {"name": "Unaffected Germany", "country": "Germany", "clubs": 10, "legs": 2}],
              "edits": {"clubs": {"4124": {"name": "Preserved club name"}}}}
    active = copy.deepcopy(recipe)
    active["edits"]["swaps"] = [[2450, 1245]]
    with tempfile.TemporaryDirectory() as folder:
        baseline, trial = (T.game_root(folder, name) for name in ("baseline", "trial"))
        for game, draft in ((baseline, recipe), (trial, active)):
            B.use_game(game)
            B.build(B.plan(draft, base), base, game, log=lambda *args: None)
        standard, changed = (Path(T.db_of(g, world)) for g in (baseline, trial))
        assert T.membership_of(changed, 2450) != T.membership_of(standard, 2450)
        for tid in (2450, 1245, 4124):
            assert T.player_ids(standard, tid) == T.player_ids(changed, tid)
        previous = T.load_plan(trial, world)
        assert B.recipe_from_plan(previous, base)["edits"]["swaps"] == active["edits"]["swaps"]
        project = Project(None)
        project.recipe = copy.deepcopy(active)
        project._forget()

        def invalid(_):
            raise B.BuildError("unrelated invalid edit")

        try:
            project.revert_legacy_swaps(invalid)
        except B.BuildError:
            assert project.recipe == active and not project.can_undo()
        else:
            raise AssertionError("Failed validation should preserve the active swaps")
        assert project.revert_legacy_swaps(lambda draft: B.plan(draft, base, previous))
        assert project.recipe == recipe and project.undo() and project.recipe == active
        assert project.redo() and project.recipe == recipe and not project.can_redo()
        full = []
        B.build(B.plan(project.recipe, base, previous), base, trial, True,
                log=lambda *args: None, before_full=lambda: full.append(True))
        assert full
        for name in ("Competition.bin", "CompetitionEntry.bin", "CompetitionRegulation.bin", "Team.bin",
                     "Player.bin", "PlayerAssignment.bin"):
            assert (standard / name).read_bytes() == (changed / name).read_bytes(), name
        assert app is QCoreApplication.instance()
    print("Legacy swaps, full restoration, unchanged squads and edits, and one-step Undo/Redo passed.")


if __name__ == "__main__":
    main(sys.argv[1])
