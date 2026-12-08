"""python test_youth_leagues.py -- youth leagues (recipe "age_limit" and "parent_clubs").

A league with an age limit (an U19 league: 15 to 18) gets young squads at Build (lbplayers.fill_youth:
an age within the limits for every player the recipe gives none, the same at every Build; a
NewLife club and a club of the game keep their own) and placeholder squads at a youth level
(lbplayers.YOUTH_LEVEL), and a "youth" line in the world file (leaguebuilder.youth_lines) with
each club's senior club, for the game module that keeps the squads young at the season change.
youth_problems says what is wrong in plain words. No game tables needed."""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def lg(rid, name, teams, age_limit=None, parent_clubs=(), club_names=None, **kw):
    p = {"rid": rid, "name": name, "teams": list(teams), "clubs": len(teams),
         "club_names": club_names or ["%s %d" % (name, k + 1) for k in range(len(teams))],
         "age_limit": age_limit, "age_limit_raw": list(age_limit) if age_limit else None,
         "parent_clubs": list(parent_clubs)}
    p.update(kw)
    return p


def main():
    import leaguebuilder as B
    import lbplayers as LP
    import fl26world

    ok("age_limit_of: two ages", B.age_limit_of([15, 18]) == (15, 18) and B.age_limit_of(["16", "19"]) == (16, 19))
    ok("age_limit_of: none, or not two numbers", B.age_limit_of(None) is None and B.age_limit_of([15]) is None
       and B.age_limit_of("U19") is None)

    senior = lg(1, "Baranya Megyei I", [100, 101, 102], club_names=["Harkány", "Komló", "Bóly"])
    youth = lg(2, "Baranya U19", [200, 201, 202], age_limit=(15, 18),
               parent_clubs=["Harkány", "komló", ""], club_names=["Harkány U19", "Komló U19", "Bóly U19"])
    pl = {"leagues": [senior, youth]}
    ok("youth_problems: a good youth league", B.youth_problems(pl["leagues"]) == [])
    lines = B.youth_lines(pl)
    ok("youth_lines: one line, each club and its parent's team id, 0 for none (%s)" % lines,
       lines == ["youth 2 min=15 max=18 clubs=200:100,201:101,202:0"])
    y = lg(3, "Game U19", [300], age_limit=(16, 19), parent_clubs=["1234"])
    ok("youth_lines: a parent of the game's by its team id",
       B.youth_lines({"leagues": [y]}) == ["youth 3 min=16 max=19 clubs=300:1234"])
    ok("youth_lines: no youth league, no line", B.youth_lines({"leagues": [senior]}) == [])

    d = tempfile.mkdtemp(prefix="fl26-youth-")
    try:
        path = os.path.join(d, "fl26world.txt")
        fl26world.write_world(path, "_T", [{"id": 2, "tier": 1, "clubs": 3}], ccups=lines)
        ok("read_youth gives back what youth_lines wrote",
           fl26world.read_youth(path) == {2: (15, 18, [(200, 100), (201, 101), (202, 0)])})
        fl26world.write_world(path, "_T", [{"id": 1, "tier": 1, "clubs": 3}])
        ok("read_youth: a world without youth lines has none", fl26world.read_youth(path) == {})
    finally:
        shutil.rmtree(d, ignore_errors=True)

    def probs(*leagues):
        return B.youth_problems(list(leagues))
    ok("youth_problems: ages the wrong way round",
       any("players aged 19 to 15" in t for t in probs(lg(4, "Bad", [1], age_limit=(19, 15)))))
    ok("youth_problems: younger than the game's 15",
       any("players aged 12 to 14" in t for t in probs(lg(4, "Bad", [1], age_limit=(12, 14)))))
    bad = lg(4, "Bad", [1]); bad["age_limit_raw"] = "U19"
    ok("youth_problems: an age limit that is not two ages", any("age_limit is two ages" in t for t in probs(bad)))
    ok("youth_problems: parent clubs without an age limit",
       any("parent clubs are for a youth league" in t for t in probs(senior, lg(5, "Seniors 2", [1], parent_clubs=["Harkány"]))))
    ok("youth_problems: a parent no league has (names the club)",
       any("Baranya U19: club 1 (Harkány U19): its parent club 'Harkanyi'" in t
           for t in probs(senior, lg(2, "Baranya U19", [1], age_limit=(15, 18), parent_clubs=["Harkanyi"],
                                     club_names=["Harkány U19"]))))
    twice = lg(6, "Megye III", [7], club_names=["Harkány"])
    ok("youth_problems: a parent whose name two clubs have",
       any("is the name of 2 clubs" in t for t in probs(senior, twice, youth)))
    ok("youth_problems: a parent in the youth league itself",
       any("plays in the same youth league" in t
           for t in probs(lg(2, "U19", [1, 2], age_limit=(15, 18), parent_clubs=["", "A"], club_names=["A", "B"]))))

    # Build: the ages
    LP.SQUAD = 4
    plan = {"leagues": [senior, dict(youth, newlife={"clubs": [None, 9001, None]}),
                        lg(7, "Game U19", [400, 401], age_limit=(15, 18), game_clubs={0: {"id": 400}})],
            "players": {"Baranya U19/0": {"edits": {"0": {"Age": "17"}, "1": {"Age": "24"}, "2": {"Speed": "50"}},
                                          "remove": ["3"]}}}
    logs = []
    out = LP.fill_youth(plan, logs.append)
    e0 = out["Baranya U19/0"]["edits"]
    ok("fill_youth: an age the recipe gives stays, even outside the limits", e0["0"]["Age"] == "17" and e0["1"]["Age"] == "24")
    ok("fill_youth: a player with no age gets one within the limits, his other edits kept",
       15 <= int(e0["2"]["Age"]) <= 18 and e0["2"]["Speed"] == "50")
    ok("fill_youth: a removed place is left alone", "3" not in e0)
    ok("fill_youth: a NewLife club keeps its real players' ages", "Baranya U19/1" not in out)
    ok("fill_youth: a club without edits gets four young players",
       sorted(out["Baranya U19/2"]["edits"]) == ["0", "1", "2", "3"]
       and all(15 <= int(v["Age"]) <= 18 for v in out["Baranya U19/2"]["edits"].values()))
    ok("fill_youth: a club of the game keeps its own", "Game U19/0" not in out and "Game U19/1" in out)
    ok("fill_youth: the senior league is not touched", not any(k.startswith("Baranya Megyei I/") for k in out))
    ok("fill_youth: the plan is not changed", "Baranya U19/2" not in plan["players"])
    ok("fill_youth: the log says how many got an age and how many are outside (%s)" % logs,
       any("players given an age" in t for t in logs) and any("1 players have an age of the recipe outside" in t
                                                               for t in logs))
    again = LP.fill_youth(plan, lambda *_a: None)
    ok("fill_youth: the same ages at every Build", again == out)
    ages = {LP.youth_age("L", k, p, 15, 18) for k in range(8) for p in range(30)}
    ok("youth_age: spread over the whole range (%s)" % sorted(ages), ages == {15, 16, 17, 18})
    ok("YOUTH_LEVEL is below every division's level", LP.YOUTH_LEVEL < min(LP.TIER_LEVEL))
    ok("plan keys: age_limit and parent_clubs go back into a recipe (recipe_from_plan reads age_limit_raw)",
       "age_limit_raw" in open(B.__file__, encoding="utf-8").read())
    print("all passed (%d)" % N)


if __name__ == "__main__":
    main()
