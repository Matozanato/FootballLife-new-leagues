"""python test_zone_regions_page.py -- the Mod Studio side of regions (recipe "zones"): a club's
region shown and set, a country's list changed (apply_zones), and a club's region going with it
when clubs are inserted, removed or moved (Project.PLACE_LISTS). No window is opened."""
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


def project(recipe):
    from modstudio.project import Project
    pr = SimpleNamespace(recipe=recipe, touch=lambda: None, PLACE_LISTS=Project.PLACE_LISTS)
    pr.league = lambda n: Project.league(pr, n)
    pr.players = lambda: Project.players(pr)
    pr.club_keyed = lambda: Project.club_keyed(pr)
    pr.shift_places = lambda *a: Project.shift_places(pr, *a)
    return pr, Project


def main():
    from modstudio.pages import builder as P
    from modstudio import newlife as NL

    ok("Hungary's 19 counties and Budapest", len(P.ZONE_PRESETS["Hungary"]) == 20
       and len(set(P.ZONE_PRESETS["Hungary"])) == 20 and "Budapest" in P.ZONE_PRESETS["Hungary"])
    ok("club_zones is a list kept by place, in Mod Studio and NewLife alike",
       ("club_zones", "") in NL.PLACE_LISTS and ("club_zones", "") in NL.KEEP_LISTS)

    L = {"name": "Megye I Vas", "country": "Hungary", "clubs": 12, "zones": ["Vas"]}
    ok("club_zone_shown: a club of a one-region league has it, shown as the league's",
       P.club_zone_shown(L, 3) == ("Vas", True))
    P.set_club_zone(L, 3, "Zala")
    ok("set_club_zone: its own region (%s)" % L.get("club_zones"),
       P.club_zone_shown(L, 3) == ("Zala", False) and len(L["club_zones"]) == 12)
    P.set_club_zone(L, 3, "")
    ok("set_club_zone: blank = as its league again, and no empty list is left", "club_zones" not in L)

    recipe = {"zones": {"Hungary": ["Vas", "Zala", "Pest"]}, "leagues": [
        {"name": "NB III Nyugat", "country": "Hungary", "clubs": 12, "zones": ["Vas", "Zala"],
         "club_zones": ["Vas", "Zala", "Pest"] + [""] * 9},
        {"name": "Megye I Pest", "country": "Hungary", "clubs": 12, "zones": ["Pest"]},
        {"name": "Austria", "country": "Austria", "clubs": 12, "zones": ["Pest"]}]}
    pr, Project = project(recipe)
    ok("country_zones", P.country_zones(pr, "Hungary") == ["Vas", "Zala", "Pest"] and P.country_zones(pr, "Austria") == [])
    lost = P.apply_zones(pr, "Hungary", ["Vas", "Zala"])
    ok("apply_zones: Pest gone -- the league that had it and the club that had it lose it (%d)" % lost,
       lost == 2 and "zones" not in recipe["leagues"][1] and recipe["leagues"][0]["club_zones"][:3] == ["Vas", "Zala", ""])
    ok("apply_zones: another country's league is not touched", recipe["leagues"][2]["zones"] == ["Pest"])
    P.apply_zones(pr, "Hungary", [])
    ok("apply_zones: no lines = no regions, and no empty 'zones' is left in the recipe",
       "zones" not in recipe and "club_zones" not in recipe["leagues"][0] and "zones" not in recipe["leagues"][0])

    # a club's region goes with it (insert, remove, move to another league)
    recipe = {"zones": {"Hungary": ["Vas", "Zala"]}, "leagues": [
        {"name": "A", "country": "Hungary", "clubs": 12, "club_names": ["A%d" % k for k in range(12)],
         "club_zones": ["Vas", "Zala"] + [""] * 10},
        {"name": "B", "country": "Hungary", "clubs": 12, "club_names": ["B%d" % k for k in range(12)]}]}
    pr, Project = project(recipe)
    Project.shift_places(pr, "A", 0, 1)
    recipe["leagues"][0]["clubs"] = 13
    ok("Insert club: the regions move down with their clubs (%s)" % recipe["leagues"][0]["club_zones"][:3],
       recipe["leagues"][0]["club_zones"][:3] == ["", "Vas", "Zala"])
    Project.shift_places(pr, "A", 1, -1)
    recipe["leagues"][0]["clubs"] = 12
    ok("Remove club: the removed club's region goes with it", recipe["leagues"][0]["club_zones"][:2] == ["", "Zala"])
    bad = Project.move_club(pr, "A", 1, "B")
    ok("Move to another league: the club takes its region along (%s)" % (bad or recipe["leagues"][1].get("club_zones")),
       not bad and (recipe["leagues"][1].get("club_zones") or [""] * 13)[12] == "Zala")
    print("all passed (%d)" % N)


if __name__ == "__main__":
    main()
