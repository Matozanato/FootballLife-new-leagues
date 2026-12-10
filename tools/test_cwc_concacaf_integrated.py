"""python test_cwc_concacaf_integrated.py -- the Club World Cup of 32 sees the integrated CONCACAF
Champions Cup (B612, antonimus_ 10.12.2026, beta 4).

What went wrong: a world with the integrated CONCACAF Champions Cup (format concacaf27, #172) has
it in concacaf_integration, not among the plan's ccups (ccup_plan is called without it and the
CONCACAF places are taken out of the continental places). cwc_short_confeds() and
cwc_points_lines() read only the ccups, so
  - Cups > International > Club World Cup showed CONCACAF 0 / 4 (its places to the Global
    ranking), for the checked configuration and for the last Build;
  - the world file's cwcpts line had no CONCACAF regulation, so no Champions Cup match gave
    ranking points and Data > Ranking CWC > CONCACAF stayed empty.
Now both also take the integrated cup when its access is ready: its knockout (ccup:FL_CONCACAF)
and its Round One (concacaf:FL_CCC_R1, a regulation per tie) as the generic cup's ko and pre_reg.
A world without it keeps the same line. No tables, no game.
"""
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import leaguebuilder as B
import concacaf
import mkconcacaf
from modstudio import competition_catalog as CC
from modstudio.pages import international as I

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def integrated_plan(ready=True):
    """the shape of a built plan with the integrated cup (leaguebuilder.plan + build_concacaf)"""
    return {
        "club_world_cup": {"every": 4, "first": 2029},
        "leagues": [],
        "ccups": [{"number": 6, "groups": 4, "reg": 300, "ko": 301},
                  {"number": 14, "groups": 0, "ko": 302}],
        "concacaf": None,
        "concacaf_integration": {"access": {"champions_cup": {"ready": ready, "errors": []},
                                            "caribbean_cup": {"ready": True, "errors": []}}},
        "cup_ids": {"ccup:" + concacaf.CODE: {"cid": 120, "reg": 410},
                    "concacaf:" + mkconcacaf.HELPER_CODE: {"cid": 121, "reg": 411},
                    "ccup:FL_CARIBBEAN_CUP": {"cid": 122, "reg": 412, "reg2": 413}},
    }


def main():
    pl = integrated_plan()
    ok("Build's check: the integrated cup gives CONCACAF its places",
       dict(B.cwc_short_confeds(pl)) == {})
    ok("and Build's warning does not name CONCACAF", "CONCACAF" not in B.cwc_short_text(B.cwc_short_confeds(pl)))
    off = integrated_plan(ready=False)
    ok("an integrated cup that is not ready (omitted) is still missing",
       dict(B.cwc_short_confeds(off)) == {"CONCACAF": 4})

    line = B.cwc_points_lines(pl, [])
    ok("cwcpts has the Champions Cup's knockout and Round One",
       line == ["cwcpts 300=gr 301=- 302=- 410=- 411=qr"])
    ok("the Caribbean Cup (a feeder) gives no points, as with the generic cup",
       "412" not in line[0] and "413" not in line[0])
    ok("an omitted integrated cup gives no points", "410" not in B.cwc_points_lines(off, [])[0])

    # a world without the integration: the line is as before (the generic cup in ccups)
    legacy = {"club_world_cup": {"every": 4, "first": 2029},
              "ccups": [{"number": 13, "groups": 0, "reg": 410, "ko": 410, "pre_reg": 411,
                         "format": concacaf.FORMAT}]}
    ok("a world with the generic CONCACAF cup keeps its line",
       B.cwc_points_lines(legacy, []) == ["cwcpts 410=- 411=qr"]
       and dict(B.cwc_short_confeds(legacy)) == {"CAF": 4, "OFC": 1})
    ok("and the integrated cup gives the same line as the generic one",
       B.cwc_points_lines(dict(pl, ccups=[]), []) == B.cwc_points_lines(legacy, []))

    # Mod Studio: Cups > International, the checked configuration and the last Build
    summary = CC.plan_summary({}, None, plan_recipe=lambda _r: integrated_plan())
    ok("Check Competition Plan's summary has the CONCACAF access", summary["concacaf_access"]["champions_cup"]["ready"])
    effective, transfers = I.allocation_projection(I.checked_source(summary))
    ok("the checked configuration shows CONCACAF 4 / 4", effective["CONCACAF"] == 4 and not
       any(conf == "CONCACAF" for conf, _d, _n in transfers))
    effective, transfers = I.allocation_projection(integrated_plan())
    ok("the last Build shows CONCACAF 4 / 4", effective["CONCACAF"] == 4 and sum(effective.values()) == 32)
    effective, _t = I.allocation_projection(I.checked_source({"cups": {6: {}, 14: {}}}))
    ok("a world without any CONCACAF cup still gives its places to the Global ranking", effective["CONCACAF"] == 0)

    print("1..%d" % N)


if __name__ == "__main__":
    main()
