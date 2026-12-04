r"""python -X utf8 tools/test_stale_game_europe.py

A game_europe key whose league the game's tables do not have is left out with a note instead
of stopping Build (Denmark's regulation 141 in a database with its league removed).
"""
import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B

N = 0


def ok(name, cond):
    global N
    if not cond:
        print("FAIL - " + name)
        raise SystemExit(1)
    N += 1
    print("ok %d - %s" % (N, name))


def main():
    ge = {"141": [[1, 2]], "142": [[2, 3]], 143: [[3, 4]]}
    before = copy.deepcopy(ge)
    kept, dropped = B.stale_game_europe(ge, {142, 143})
    ok("stale key dropped, valid keys kept", kept == {"142": [[2, 3]], 143: [[3, 4]]})
    ok("dropped ids sorted as ints", dropped == [141])
    ok("the input dict is not mutated", ge == before)
    ok("a numeric int key is dropped too", B.stale_game_europe({141: [[1, 2]]}, set()) == ({}, [141]))
    kept, dropped = B.stale_game_europe({"CUP": [[1, 2]]}, set())
    ok("a non-numeric key is kept for game_europe's own error", kept == {"CUP": [[1, 2]]} and not dropped)
    ok("None is an empty dict", B.stale_game_europe(None, {141}) == ({}, []))
    ok("an empty dict is an empty dict", B.stale_game_europe({}, {141}) == ({}, []))
    src = open(os.path.join(HERE, "leaguebuilder.py"), encoding="utf-8").read()
    call = 'stale_game_europe(recipe.get("game_europe"), tops)'
    access = "access_recipe = modern_libertadores_recipe(recipe, base)"
    ok("plan() calls stale_game_europe before modern_libertadores_recipe", src.index(call) < src.index(access))
    print("all passed")


if __name__ == "__main__":
    main()
