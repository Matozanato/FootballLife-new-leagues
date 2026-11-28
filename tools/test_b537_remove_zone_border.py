"""python tools/test_b537_remove_zone_border.py -- B537 (28.11.2026, rc0411c D3b on k9): Remove of
160 leagues of the editable GigaPack, NB II and 2. NL among them, took "above" off their groups
(NB III Eszakkelet..., 3. NL Srediste...) but left each group's zone_border, and Build stopped on
"9 problems": "zone_border is for a group of a division". pages.builder.drop_zone_borders, called by
Remove, now takes a zone_border off where it can no longer be one, and the entries that send a club
to a removed league; a zone_border that still fits stays as it was.
"""
import copy, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modstudio.pages import builder as P

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def grp(name, above, zb=None):
    L = {"name": name, "country": "Hungary", "above": above, "exchange": 1}
    if zb is not None:
        L["zone_border"] = zb
    return L


ZB = lambda *to: [{"club": "Club %d" % i, "to": t} for i, t in enumerate(to, 1)]


def removed(leagues, names):
    """what Remove does to the leagues that stay (pages/builder.py LeaguesPage.remove)"""
    out = [L for L in leagues if L["name"] not in names]
    for L in out:
        if L.get("above") in names:
            L.pop("above")
    P.drop_zone_borders(out, names)
    return out


nb3 = [{"name": "NB II", "country": "Hungary", "above": 26}] + [
    grp("NB III %s" % s, "NB II", ZB(*["NB III %s" % t for t in others]))
    for s, others in (("Eszakkelet", ("Eszaknyugat", "Delkelet")), ("Eszaknyugat", ("Eszakkelet",)),
                      ("Delkelet", ("Delnyugat", "Eszakkelet")), ("Delnyugat", ("Delkelet",)))]

out = removed(copy.deepcopy(nb3), ["NB II"])
ok("the league above is gone: no group keeps its above", all("above" not in L for L in out))
ok("the league above is gone: no group keeps its zone_border (the 9 problems of D3b)",
   all("zone_border" not in L for L in out))

out = removed(copy.deepcopy(nb3), ["NB III Eszakkelet"])
by = {L["name"]: L for L in out}
ok("a group removed: the entries that send to it go", by["NB III Delkelet"]["zone_border"] == ZB("NB III Delnyugat")[:1])
ok("a group removed: a zone_border with only that entry goes", "zone_border" not in by["NB III Eszaknyugat"])
ok("a group removed: a zone_border that does not name it stays as it was",
   by["NB III Delnyugat"]["zone_border"] == ZB("NB III Delkelet"))

two = [grp("Grp A", 163, ZB("Grp B")), grp("Grp B", 163, ZB("Grp A"))]
out = removed(copy.deepcopy(two), ["Grp B"])
ok("the last other group removed: the one left is no group, its zone_border goes", "zone_border" not in out[0])
ok("the last other group removed: it keeps its above (a game league)", out[0].get("above") == 163)

keep = [grp("Grp A", 163, ZB("Grp B")), grp("Grp B", 163, ZB("Grp A")), {"name": "Other", "country": "Italy"}]
out = removed(copy.deepcopy(keep), ["Other"])
ok("a Remove that touches no group leaves every zone_border alone", out == keep[:2])

src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "modstudio", "pages", "builder.py"),
           encoding="utf-8").read()
body = src[src.index("    def remove(self):"):src.index("    def preseason(self):")]
ok("Remove calls drop_zone_borders after it takes the above off",
   body.index('L.pop("above")') < body.index("drop_zone_borders(leagues, names)"))
print("all %d ok" % N)
