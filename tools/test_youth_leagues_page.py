"""python test_youth_leagues_page.py -- the Mod Studio side of youth leagues: a club's parent club
typed or pasted (parent_value), kept by place (Project.PLACE_LISTS, NewLife's KEEP_LISTS) and
offered from the other leagues (senior_clubs). No window is opened."""
import os
import sys
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def main():
    from modstudio.pages import builder as P
    from modstudio import newlife as NL
    from modstudio.project import Project

    ok("parent_clubs is kept by place, in Mod Studio and NewLife alike",
       ("parent_clubs", "") in Project.PLACE_LISTS and ("parent_clubs", "") in NL.PLACE_LISTS
       and ("parent_clubs", "") in NL.KEEP_LISTS)
    recipe = {"leagues": [
        {"name": "Baranya Megyei I", "country": "Hungary", "clubs": 10, "club_names": ["Harkány", "Komló"]},
        {"name": "Other U19", "country": "Hungary", "clubs": 10, "age_limit": [15, 18], "club_names": ["Pécs U19"]},
        {"name": "Baranya U19", "country": "Hungary", "clubs": 8, "age_limit": [15, 18],
         "club_names": ["Harkány U19", "Komló U19"]}]}
    pr = SimpleNamespace(recipe=recipe, touch=lambda: None)
    L = recipe["leagues"][2]
    ok("senior_clubs: the clubs of the other leagues, not of youth leagues",
       P.senior_clubs(pr, L) == {"harkány": "Harkány", "komló": "Komló"})
    ok("parent_value: a name in any case is the club's own name", P.parent_value(pr, L, " harkány ") == ("Harkány", ""))
    ok("parent_value: a team id of a club of the game", P.parent_value(pr, L, "1234") == ("1234", ""))
    ok("parent_value: empty = none", P.parent_value(pr, L, "") == ("", ""))
    v, why = P.parent_value(pr, L, "Pécs U19")
    ok("parent_value: a club of a youth league is no parent (%s)" % why, v is None and why)
    P.set_parent_club(L, 1, "Komló")
    ok("set_parent_club: by place (%s)" % L.get("parent_clubs"), P.parent_of(L, 1) == "Komló" and len(L["parent_clubs"]) == 8)
    P.set_parent_club(L, 1, "")
    ok("set_parent_club: none again leaves no empty list", "parent_clubs" not in L)
    print("all passed (%d)" % N)


if __name__ == "__main__":
    main()
