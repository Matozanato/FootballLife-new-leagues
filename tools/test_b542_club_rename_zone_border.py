r"""python tools/test_b542_club_rename_zone_border.py

B542 (28.11.2026, rosev0121_80828, FL27 1.2, editable GigaPack): a club of Serie C Girone A renamed
(Carpi), the group's zone_border still named it "Carpi" and Build stopped on "zone_border names
'Carpi', not a club of this group" (leaguebuilder.zone_border_problems). The club's edit window
and Paste names / Load names from file (pages.builder) now call project.follow_club_renames, which
gives the zone_border entries the club's new name.
"""
import copy, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B
from modstudio.project import follow_club_renames

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def group():
    return {"name": "Serie C Girone A", "group": 1, "club_names": ["Carpi", "Pro Patria", "Lecco"],
            "zone_border": [{"club": "Carpi", "to": "Serie C Girone B"},
                            {"club": "Lecco", "to": "Serie C Girone B"},
                            {"club": "pro patria ", "to": "Serie C Girone B"}]}


def problems(L):
    mate = {"name": "Serie C Girone B", "group": 1, "club_names": ["Ternana"]}
    return B.zone_border_problems([dict(L, club_ids=[]), mate])


L = group()
ok("as it was before the fix: a renamed club makes the Build problem of B542",
   problems(dict(L, club_names=["Carpi FC", "Pro Patria", "Lecco"]))
   == ["Serie C Girone A: zone_border names 'Carpi', not a club of this group"])

before = list(L["club_names"])
L["club_names"][0] = "Carpi FC"
n = follow_club_renames(L, before, L["club_names"])
ok("the renamed club's entry follows it", n == 1 and L["zone_border"][0]["club"] == "Carpi FC")
ok("the other entries stay as they were", L["zone_border"][1:] == group()["zone_border"][1:])
ok("Build has no zone_border problem after the rename", problems(L) == [])

L = group()
before = list(L["club_names"])
L["club_names"][2] = "Calcio Lecco 1912"
L["club_names"][1] = "Aurora Pro Patria"
follow_club_renames(L, before, L["club_names"])
ok("several clubs renamed at once (Paste names): each entry follows, case and spaces of the old name ignored",
   [e["club"] for e in L["zone_border"]] == ["Carpi", "Calcio Lecco 1912", "Aurora Pro Patria"]
   and problems(L) == [])

L = group()
before = list(L["club_names"])
L["club_names"][0] = ""
ok("a name cleared: the entry is not changed (Build says so, as before)",
   follow_club_renames(L, before, L["club_names"]) == 0 and L["zone_border"] == group()["zone_border"])

L = group()
L["club_names"].append("Carpi")
before = list(L["club_names"])
L["club_names"][0] = "Carpi FC"
ok("the old name is still another club's of the group: the entry stays on that club",
   follow_club_renames(L, before, L["club_names"]) == 0 and L["zone_border"][0]["club"] == "Carpi")

L = group()
before = list(L["club_names"])
L["club_names"][0] = "CARPI"
ok("only the case changed: nothing to do", follow_club_renames(L, before, L["club_names"]) == 0)

L = {"name": "Serie A", "club_names": ["Inter"]}
ok("a league with no zone_border is left alone",
   follow_club_renames(L, ["Inter"], ["FC Internazionale"]) == 0 and "zone_border" not in L)

L = group()
L["zone_border"].insert(0, {"club": "7", "to": "Serie C Girone B"})
L["zone_border"].append("bad entry")
before = list(L["club_names"])
L["club_names"][0] = "Carpi FC"
follow_club_renames(L, before, L["club_names"])
ok("a team id entry and a malformed entry are not touched",
   L["zone_border"][0] == {"club": "7", "to": "Serie C Girone B"} and L["zone_border"][-1] == "bad entry")
print("all %d ok" % N)
