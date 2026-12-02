r"""python tools/test_concacaf_legacy_fill.py <folder with the game's tables> [--keep]

The generic CONCACAF Champions Cup of a recipe without CONCACAF settings (fl26world
LEGACY_CONCACAF_FILL, the cup every world had before #172) in a February-December world.

Its ccup line had no fill day, so fl26swiss filled it only at the Champions League play-off's
progression (reg 2, late August) and dated it on CCUP_KO_DAYS (17 March on). A career in a
February-December league starts on 1 January: the cup's first March came with no clubs and it was
never played (a tester's NewLife world of CONMEBOL and CONCACAF leagues, Mod Studio 0.4.1).

 1. every league that sends a club to the cup plays February to December (new leagues with
    "season": "calendar", the MLS of the game): the cup is filled in January and played on the
    CONCACAF Champions Cup's own days, mkconcacaf.FILL and KO_DAYS; no cal=1;
 2. an August-May league among them, a preliminary round (GigaPack 1.0), a cup winner of another
    continental cup, the dedicated CONCACAF cup: nothing changes;
 3. built offline into a temporary game folder: an August-May world's fl26world.txt is the same
    byte for byte as with the fix switched off, and a February-December world's differs only by
    the options on the CONCACAF Champions Cup's line.
"""
import os
import shutil
import sys
import tempfile
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B
import concacaf
import mkconcacaf

N = 0
MLS = 51
OPTS = "fill=%d national=0 days=%s" % (mkconcacaf.FILL, ",".join(map(str, mkconcacaf.KO_DAYS)))


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def recipe(*seasons, world="_TestConcacafLegacy"):
    """new CONCACAF leagues with the cup's first two places each; the cup takes the MLS's places
    after them (LEGACY_CONCACAF_FILL)"""
    countries = ["Costa Rica", "Honduras", "Guatemala"]
    return {"world": world,
            "leagues": [{"name": "CC %s" % countries[i], "country": countries[i], "clubs": 12, "legs": 2,
                         "season": s, "europe": [[1, 13], [2, 13]]} for i, s in enumerate(seasons)]}


def cup13(pl):
    return next(c for c in pl["ccups"] if c["number"] == concacaf.TARGET)


def plans(base):
    pl = B.plan(recipe("calendar", "calendar"), base)
    c = cup13(pl)
    ok("February-December leagues and the MLS: the cup is filled on mkconcacaf.FILL, played on KO_DAYS",
       c.get("opts") == {"fill": mkconcacaf.FILL, "national": 0, "days": list(mkconcacaf.KO_DAYS)})
    ok("the fill is 2 January and the days are the dedicated cup's round of 16 to final",
       (mkconcacaf.FILL, mkconcacaf.KO_DAYS) == (1, (61, 68, 89, 96, 117, 124, 145)))
    ok("its field is the leagues' places and the MLS's, as before",
       any(e[0] == MLS for e in c["entry"]) and len(c["entry"]) == 16)
    line = "ccup 274 ko=274 groups=0 entry=1:1 name=CONCACAF Champions Cup"
    out = B.ccup_options(line, c)
    ok("the ccup line gets fill, national and days before its name, no cal=1",
       out == "ccup 274 ko=274 groups=0 entry=1:1 %s name=CONCACAF Champions Cup" % OPTS and "cal=" not in out)

    pl = B.plan(recipe("august", "august"), base)
    ok("August-May leagues: no options, the ccup line as before",
       cup13(pl).get("opts") is None and B.ccup_options(line, cup13(pl)) == line)
    pl = B.plan(recipe("calendar", "august"), base)
    ok("one August-May league among them: no options", cup13(pl).get("opts") is None)

    game = B.plan({"world": "_TestConcacafMls", "leagues": [], "game_europe": {str(MLS): [[1, 13], [2, 13], [3, 13], [4, 13]]}}, base)
    ok("the MLS alone (a league of the game, February-December): options",
       cup13(game).get("opts", {}).get("fill") == mkconcacaf.FILL)

    leagues = [{"rid": 300, "region": 200, "calendar": True}]
    regrow, region_of_cid = {}, {}
    pre = {"number": concacaf.TARGET, "entry": [("pre", 0), (300, 1)], "pre": {"ties": [[(300, 2), (300, 3)]]}}
    ok("a preliminary round (GigaPack 1.0): untouched",
       not B.legacy_concacaf_calendar([pre], leagues, regrow, region_of_cid, {}) and "opts" not in pre)
    pre.pop("pre")
    ok("a preliminary round's place without the round: untouched",
       not B.legacy_concacaf_calendar([pre], leagues, regrow, region_of_cid, {}) and "opts" not in pre)
    ko = {"number": concacaf.TARGET, "entry": [("ko", 9), (300, 1)]}
    ok("a place of another cup's winner: untouched",
       not B.legacy_concacaf_calendar([ko], leagues, regrow, region_of_cid, {}) and "opts" not in ko)
    mod = {"number": concacaf.TARGET, "entry": [(300, 1)], "format": concacaf.FORMAT}
    ok("the dedicated 27-club cup: untouched",
       not B.legacy_concacaf_calendar([mod], leagues, regrow, region_of_cid, {}) and "opts" not in mod)
    alt = {"number": concacaf.TARGET, "entry": [("cup", 300), (300, 1)], "alt": [(0, 301, 1)]}
    ok("a cup winner's fallback league that plays August-May: untouched",
       not B.legacy_concacaf_calendar([alt], leagues + [{"rid": 301, "region": 201}], regrow, region_of_cid, {})
       and "opts" not in alt)
    rows, regions = B_regrow(base), B_regions(base)
    ok("the Saudi Pro League plays February to December, and not once game_seasons moves it to August-May",
       B.plays_febdec(162, [], rows, regions, {})
       and not B.plays_febdec(162, [], rows, regions, {"game_seasons": ["Saudi Arabia"]}))


def B_regrow(base):
    regs = B.M.load(base, "CompetitionRegulation.bin")
    return {B.u16(regs, i * B.M.REG + B.M.R_ID): regs[i * B.M.REG:(i + 1) * B.M.REG] for i in range(len(regs) // B.M.REG)}


def B_regions(base):
    comp = B.M.load(base, "Competition.bin")
    return {B.M.comp_cid(comp, i * B.M.COMP): B.M.dec_region(comp[i * B.M.COMP + B.M.REGION_OFF])
            for i in range(len(comp) // B.M.COMP)}


def world_file(base, game, r, fixed):
    """the fl26world.txt of recipe r built into game; fixed=False switches the fix off"""
    log = []
    with mock.patch.object(B, "legacy_concacaf_calendar", B.legacy_concacaf_calendar if fixed else (lambda *a: False)):
        try:
            B.build(B.plan(r, base), base, game, False, log=log.append)
        except Exception:
            print("\n".join("# " + l for l in log[-30:]))
            raise
    with open(os.path.join(game, "SiderAddons", "livecpk", r["world"], "fl26world.txt"), "rb") as f:
        return f.read()


def builds(base, game):
    def both(r):
        old = world_file(base, os.path.join(game, "old"), r, False)
        new = world_file(base, os.path.join(game, "new"), r, True)
        return old, new

    old, new = both(recipe("august", "august", world="_TestCcAugust"))
    ok("August-May world: fl26world.txt the same byte for byte as without the fix", old == new)
    ok("... its CONCACAF Champions Cup line has no fill day",
       not any(b"fill=" in l for l in new.splitlines() if l.startswith(b"ccup ") and b"comp=13" in l))

    old, new = both(recipe("calendar", "calendar", world="_TestCcCalendar"))
    a, b = old.splitlines(), new.splitlines()
    diff = [(x, y) for x, y in zip(a, b) if x != y]
    ok("February-December world: one line differs, the CONCACAF Champions Cup's", len(a) == len(b) and len(diff) == 1
       and diff[0][1].startswith(b"ccup ") and b"comp=13" in diff[0][1])
    x, y = diff[0]
    ok("... and differs only by the options, written after the entries",
       y.replace((" " + OPTS).encode(), b"", 1) == x and (" " + OPTS + " ").encode() in y)


def main(base, keep=False):
    plans(base)
    game = tempfile.mkdtemp(prefix="fl26-ccc-legacy-")
    try:
        builds(base, game)
    finally:
        if keep:
            print("# kept %s" % game)
        else:
            shutil.rmtree(game, ignore_errors=True)
    print("1..%d" % N)


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0].startswith("-"):
        sys.exit(__doc__)
    main(a[0], "--keep" in a)
