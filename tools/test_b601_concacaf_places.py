"""python test_b601_concacaf_places.py -- B601 (07.12.2026): places of the CONCACAF Champions Cup that do
not fit the cups switched on stop the Build, with the counts, instead of a world without the cup.

FL Testovi, D3 on k050w: "Include Leagues Cup" on the editable GigaPack 1.0 put its 29 generic places in
Round One (integration_draft); with the Leagues Cup on the format needs 20 + 4 in the Round of 16. The plan
noted "omitting", the Build finished with every tick, the world had no Champions Cup.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leaguebuilder as B
import concacaf

fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


def pl(configured, ready=False, errors=()):
    req = concacaf.domestic_slots({"leagues_cup": True})
    return {"concacaf_integration": {"access": {"champions_cup": {
        "ready": ready, "configured": configured, "required": req, "errors": list(errors)}}}}


def stops(p):
    try:
        B.check_concacaf_champions(p)
    except B.BuildError as e:
        return str(e)
    return None


req = concacaf.domestic_slots({"leagues_cup": True})
ok(req == {"round_of_16": 4, "round_one": 20}, "with the Leagues Cup the cup needs 20 in Round One and 4 in the Round of 16 (%s)" % req)
msg = stops(pl({"round_one": 29, "round_of_16": 0}))
ok(msg is not None, "D3's recipe: 29 in Round One, none in the Round of 16 -> the Build stops")
ok(msg and "29 in Round One, 0 in the Round of 16" in msg and "20 in Round One, 4 in the Round of 16" in msg
   and "Nothing was built" in msg and "Qualification" in msg, "the message gives both counts and where to set them")
print("  " + (msg or ""))
ok(stops(pl({"round_one": 20, "round_of_16": 4}, ready=True)) is None, "places that fit: the Build goes on")
ok(stops(pl({"round_one": 0, "round_of_16": 0})) is None, "no place at all: the Build goes on without the cup, as before")
ok(stops({}) is None, "a recipe without CONCACAF settings (GigaPack 1.0 as shipped): nothing checked")
m2 = stops(pl({"round_one": 20, "round_of_16": 4}, errors=["A CONCACAF source position is assigned to more than one competition"]))
ok(m2 is not None and "more than one competition" in m2, "right counts but a bad source: stops and says why")
print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
