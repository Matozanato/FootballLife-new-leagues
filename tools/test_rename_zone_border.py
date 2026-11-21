r"""python tools/test_rename_zone_border.py

21.11.2026 (Dolokhov, #beta-chat): GigaPack made editable on a friend's PC, Check plan showed 28
problems like "NB III Dél-Nyugat: zone_border sends Budafoki MTE to 'NB III Északnyugat', not
another group of its division". The NB III groups had been renamed; project.rename_in moved every
reference to a renamed league (above, club-keyed sections, pre-season cups, packs) but not the
"to" of the other groups' zone_border lines. Now it does.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from modstudio.project import rename_in

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def recipe():
    return {"leagues": [
        {"name": "NB III Északnyugat", "zone_border": [{"club": "Dunaharaszti MTK", "to": "NB III Délkelet"}]},
        {"name": "NB III Délkelet", "zone_border": [{"club": "Csepel", "to": "NB III Északnyugat"}]},
        {"name": "NB III Délnyugat", "zone_border": [{"club": "Budafoki MTE", "to": "NB III Északnyugat"},
                                                     {"club": "Budafoki MTE", "to": "NB III Délkelet"}]},
        {"name": "Other", "zone_border": None}]}


r = recipe()
r["leagues"][0]["name"] = "NB III Észak-Nyugat"          # what Edit league... does before rename_league
rename_in(r, "NB III Északnyugat", "NB III Észak-Nyugat")
L = {x["name"]: x for x in r["leagues"]}
ok("the other groups send their clubs to the new name",
   L["NB III Délkelet"]["zone_border"][0]["to"] == "NB III Észak-Nyugat"
   and L["NB III Délnyugat"]["zone_border"][0]["to"] == "NB III Észak-Nyugat")
ok("lines to another group are left alone", L["NB III Délnyugat"]["zone_border"][1]["to"] == "NB III Délkelet"
   and L["NB III Észak-Nyugat"]["zone_border"][0]["to"] == "NB III Délkelet")
ok("a league with no zone_border is fine", L["Other"]["zone_border"] is None)
ok("no zone_border line names the old group",
   all(e["to"] != "NB III Északnyugat" for x in r["leagues"] for e in x.get("zone_border") or []))
print("all %d passed" % N)
