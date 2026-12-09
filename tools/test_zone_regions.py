"""python test_zone_regions.py -- regions of a country for groups of a division (recipe keys
"zones" at the top, "zones" and "club_zones" on a league).

A country gets a list of regions (Hungary's counties). A group of a division (several leagues under
one league) covers some of them; every club has a region, its own (club_zones) or its league's when
the league covers one region only. Build makes each group the home of the clubs of the country whose
region it covers (leaguebuilder.zone_homes), so a club relegated into the groups goes to its own
region's group -- the same ghome lines zone_clubs writes, fl26chain unchanged. zone_problems says
what is wrong in plain words. No game tables needed."""
import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


HU = "Hungary"
ZONES = {HU: ["Budapest", "Pest", "Vas", "Zala", "Győr-Moson-Sopron", "Hajdú-Bihar"]}


def lg(rid, name, teams, zones=(), club_zones=(), club_names=None, zone_clubs=None, country=HU):
    p = {"rid": rid, "name": name, "teams": list(teams), "zones": list(zones), "club_zones": list(club_zones),
         "club_names": club_names or ["%s %d" % (name, k + 1) for k in range(len(teams))], "zone_country": country}
    if zone_clubs:
        p["zone_clubs"] = list(zone_clubs)
    return p


def pyramid():
    """NB II over three NB III groups over three Megye I groups (groups under groups)"""
    return {"leagues": [
        lg(80, "NB II", [800, 801, 802], club_zones=["Pest", "Vas", ""]),
        lg(300, "NB III Nyugat", [3000, 3001], zones=["Vas", "Zala", "Győr-Moson-Sopron"], club_zones=["", "Zala"]),
        lg(301, "NB III Kozep", [3100], zones=["Pest", "Budapest"]),
        lg(302, "NB III Kelet", [3200], zones=["Hajdú-Bihar"]),
        lg(310, "Megye I Vas", [4000, 4001], zones=["Vas"]),
        lg(311, "Megye I Pest", [4100], zones=["pest"]),          # case does not matter
        lg(312, "Megye I Zala", [4200], zones=["Zala"]),
    ]}


SETS = [{"ups": [(80, 3)], "lows": [(300, 1, 80), (301, 1, 80), (302, 1, 80)]},
        {"ups": [(300, 2), (301, 1)], "lows": [(310, 1, 300), (311, 1, 301), (312, 1, 300)]}]
SET_OF = {r: i for i, g in enumerate(SETS) for r, _n, _a in g["lows"]}


def homes_of(pl):
    return {p["rid"]: list(p["teams"]) for p in pl["leagues"] if p["rid"] in SET_OF}


def main():
    import leaguebuilder as B

    # club_zone: own first, else the league's single region
    p = lg(1, "X", [1, 2, 3], zones=["Vas"], club_zones=["Zala", ""])
    ok("club_zone: a club's own region", B.club_zone(p, 0) == "Zala")
    ok("club_zone: blank = the league's, when it covers one region", B.club_zone(p, 1) == "Vas" and B.club_zone(p, 2) == "Vas")
    ok("club_zone: a league of several regions gives none", B.club_zone(lg(2, "Y", [1], zones=["Vas", "Zala"]), 0) == "")
    ok("club_zone: a national league gives none", B.club_zone(lg(3, "Z", [1]), 0) == "")

    pl = pyramid()
    hm = homes_of(pl)
    B.zone_homes(pl, hm, SET_OF)
    ok("NB III Nyugat: its own clubs, NB II's Vas club, the Megye clubs of Vas and Zala (%s)" % hm[300],
       hm[300] == [3000, 3001, 801, 4000, 4001, 4200])
    ok("NB III Kozep: NB II's Pest club and Megye I Pest's club (%s)" % hm[301], hm[301] == [3100, 800, 4100])
    ok("NB III Kelet: nobody of another region (%s)" % hm[302], hm[302] == [3200])
    ok("Megye I Vas: NB II's Vas club; NB III Nyugat's club without a region of its own stays out (%s)" % hm[310],
       hm[310] == [4000, 4001, 801])
    ok("Megye I Pest: NB II's Pest club (%s)" % hm[311], hm[311] == [4100, 800])
    ok("Megye I Zala: NB III Nyugat's Zala club drops home (%s)" % hm[312], hm[312] == [4200, 3001])

    # the region wins over zone_clubs (kb4 D3 09.12.2026, mato "Regija pobjeduje": the GigaPack's
    # NB III groups name clubs by an older list); zone_clubs still places a club without a region
    pl = pyramid()
    pl["leagues"][2]["zone_clubs"] = [801, 802]
    hm = homes_of(pl)
    said = []
    B.zone_homes(pl, hm, SET_OF, said)
    ok("region wins: NB II's Vas club named in Kozep's zone_clubs is Nyugat's, not Kozep's (%s / %s)"
       % (hm[300], hm[301]), 801 in hm[300] and 801 not in hm[301] and 801 in hm[310])
    ok("zone_clubs still places NB II's club without a region in Kozep (%s)" % hm[301],
       802 in hm[301] and 802 not in hm[300] and 802 not in hm[302])
    ok("said: the club zone_clubs named, the group that named it, its region's group (%s)" % said,
       said == [(801, "NB III Kozep", "NB III Nyugat")])
    ok("each club once per set (%s)" % hm,
       all(sum(t in hm[r] for r in hm if SET_OF[r] == s) <= 1 for s in (0, 1) for t in (800, 801, 802)))
    # a group naming a club of its own region: no note, no double entry
    pl = pyramid()
    pl["leagues"][1]["zone_clubs"] = [801]
    hm, said = homes_of(pl), []
    B.zone_homes(pl, hm, SET_OF, said)
    ok("zone_clubs and region agree: once in Nyugat, nothing said (%s, %s)" % (hm[300], said),
       hm[300].count(801) == 1 and said == [])
    # group_world_lines says it in the Build log
    pl = pyramid()
    pl["leagues"][2]["zone_clubs"] = [801]
    pl["gsets"] = SETS
    logged = []
    B.group_world_lines(pl, logged.append)
    ok("group_world_lines logs the clubs their region took (%s)" % logged,
       any("1 club(s) named in a group's zone_clubs" in l and "801 NB III Kozep -> NB III Nyugat" in l for l in logged))

    # a world without regions: nothing changes
    pl = pyramid()
    for q in pl["leagues"]:
        q["zones"], q["club_zones"] = [], []
    hm = homes_of(pl)
    B.zone_homes(pl, hm, SET_OF)
    ok("no regions: the homes are the groups' own clubs, as before", hm == homes_of(pyramid()))

    # another country's clubs never come in
    pl = pyramid()
    pl["leagues"].append(lg(90, "Austria 2", [900], club_zones=["Vas"], country="Austria"))
    hm = homes_of(pl)
    B.zone_homes(pl, hm, SET_OF)
    ok("a club of another country with a region of the same name stays out", 900 not in hm[300] and 900 not in hm[310])

    # the world file carries them as ghome lines (group_world_lines)
    pl = pyramid()
    pl["gsets"] = SETS
    import fl26world
    lines = B.group_world_lines(pl)
    ok("group_world_lines: ghome lines with the region homes (%s)" % [l for l in lines if l.startswith("ghome 312")],
       "ghome 312 4200,3001" in lines and "ghome 300 3000,3001,801,4000,4001,4200" in lines)

    # zone_problems
    def problems(out, zones=ZONES, sets=SETS):
        return B.zone_problems(out, zones, sets)
    out = pyramid()["leagues"]
    ok("zone_problems: the pyramid is fine (%s)" % problems(out), problems(out) == [])
    ok("zone_problems: no regions at all is fine", B.zone_problems([lg(80, "A", [1])], None, []) == [])
    bad = copy.deepcopy(out)
    bad[3]["zones"] = ["Hajdu"]
    ok("zone_problems: a region the country does not have",
       any("'Hajdu' is not one of Hungary's regions" in t for t in problems(bad)))
    bad = copy.deepcopy(out)
    bad[3]["zones"] = ["Hajdú-Bihar", "Pest"]
    ok("zone_problems: two groups of one division with one region",
       any("NB III Kozep and NB III Kelet are groups of one division and both cover Pest" in t for t in problems(bad)))
    bad = copy.deepcopy(out)
    bad[0]["zones"] = ["Pest"]
    ok("zone_problems: regions on a league that is no group",
       any(t.startswith("NB II: regions are for a group of a division") for t in problems(bad)))
    bad = copy.deepcopy(out)
    bad[0]["club_zones"] = ["Pesth", "", ""]
    ok("zone_problems: a club's region the country does not have (names the club)",
       any("NB II: club 1 (NB II 1) has the region 'Pesth'" in t for t in problems(bad)))
    ok("zone_problems: regions in a country without a list",
       any("Hungary has no regions" in t for t in problems(out, zones={})))
    ok("zone_problems: a region twice in a country's list",
       any("the region Pest is in the list twice" in t for t in problems(out, zones={HU: ZONES[HU] + ["pest"]})))
    ok("zone_problems: zones that are not lists", problems(out, zones={HU: "Pest"}) != [])

    # zone_notes: clubs still without a region, in a country with regional groups
    notes = B.zone_notes(pyramid()["leagues"])
    ok("zone_notes: NB II's club without a region and NB III Nyugat's are named, single-region groups not (%s)" % notes,
       any(t.startswith("NB II: 1 of its clubs") for t in notes) and any(t.startswith("NB III Nyugat: 1 of") for t in notes)
       and not any(t.startswith("Megye") for t in notes))
    kozep = [t for t in notes if t.startswith("NB III Kozep")]
    ok("zone_notes: a group of two regions with a club of neither named (%s)" % kozep, kozep and "1 of its clubs" in kozep[0])
    ok("zone_notes: a country without regional groups says nothing", B.zone_notes([lg(1, "A", [1, 2])]) == [])

    # a recipe keeps them through recipe_from_plan
    ok("the recipe's zones is kept for recipe_from_plan (RECIPE_SETTINGS)", "zones" in B.RECIPE_SETTINGS)
    print("all passed (%d)" % N)


if __name__ == "__main__":
    main()
