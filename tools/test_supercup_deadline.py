"""python test_supercup_deadline.py -- f1[0] (luiggilml, 29.11., FL27, a January-December Peru): the
super cup of a January-December league was on day 30 (31 January), the winter transfer deadline; a
negotiation put the player into the super cup and the match came again until the day ended. No
super cup of ours is dated on TRANSFER_DEADLINE_DAY any more, on each of its three ways:
a new league's (dates_lines, CALENDAR_SUPER_DATE_DAYS), an Apertura/Clausura league's (cal_layout,
also when a day by hand pushes it off its first day) and a game league's (calendar_super_day,
CALENDAR_SUPER_TRY, also when the exe cannot be read). No game tables needed."""
import os, sys, types

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leaguebuilder as B

DL = B.TRANSFER_DEADLINE_DAY


def clear(days, what):
    assert all(abs(d - DL) >= B.CAL_GAP for d in days), "%s on %s, the deadline is day %d" % (what, days, DL)


def main():
    assert DL == 30, DL                                               # 31 January
    clear(B.CALENDAR_SUPER_DATE_DAYS, "CALENDAR_SUPER_DATE_DAYS")
    clear(B.CALENDAR_SUPER_TRY, "CALENDAR_SUPER_TRY")
    assert B.CALENDAR_SUPER_DATE_DAYS == (27,) and B.CALENDAR_SUPER_DATE_DAYS[0] % 7 == B.CAL_WED
    assert B.CALENDAR_SUPER_DATE_DAYS[0] < 41, "before fl26join lets a January-December league in (41)"
    print("days: the super cup on %s (28 January), the game leagues' tries %s"
          % (B.CALENDAR_SUPER_DATE_DAYS, B.CALENDAR_SUPER_TRY))

    # an Apertura/Clausura league: laid on day 27, clear of the modern CONMEBOL days and the Libertadores
    for n, modern in ((14, True), (16, False), (10, True)):
        d = B.cal_layout("T", n, 7, 2, True, modern)
        assert d["supercup"] == [27], d["supercup"]
        busy = set(B.CAL_LIBERTADORES) | (set(B.CAL_MODERN_CONMEBOL) if modern else set())
        assert all(abs(27 - b) >= B.CAL_GAP for b in busy)
    # a cup round by hand on 28 takes day 27's room: the super cup goes on, but not over the deadline
    cup = [28, 65, 107, 149, 191, 233, 275]
    d = B.cal_layout("T", 14, 7, 2, True, True, {"cup": cup})
    assert d["cup"] == cup, d["cup"]
    clear(d["supercup"], "cal_layout with a cup day by hand on 28")
    assert 27 <= d["supercup"][0] <= 33, d["supercup"]
    print("cal_layout: day 27; pushed by a day by hand to %d, not 29-31" % d["supercup"][0])

    # a new league's national cup and super cup: the world file's dates line
    like = {B.CALENDAR_CUP_DATE_LIKE: 55, B.CALENDAR_SUPER_DATE_LIKE: 97}
    old_like = B.like_reg
    B.like_reg = lambda db, code: like.get(code)
    try:
        pl = {"leagues": [{"calendar": True, "own_cup": {"reg": 197, "like": "ENGLAND_D1_CUP",
                                                         "super": "Peru Super Cup", "super_reg": 198}}]}
        lines = B.dates_lines(pl, None)
        assert "dates 198 like=97 days=27" in lines, lines
    finally:
        B.like_reg = old_like
    print("dates_lines:", lines)

    # a game league's: the exe cannot be read -> the default day, not 30
    fake = types.ModuleType("caltab")

    def no_exe():
        raise SystemExit("no game here")
    fake.Image = no_exe
    old = sys.modules.get("caltab")
    sys.modules["caltab"] = fake
    try:
        said = []
        day = B.calendar_super_day(18, None, said.append)
    finally:
        if old is None:
            del sys.modules["caltab"]
        else:
            sys.modules["caltab"] = old
    assert day == 27 and said and "day 27" in said[0], (day, said)
    assert B.super_days({}) == (27,) and B.super_days({"day": 24}) == (24,)
    print("calendar_super_day without the exe: day %d" % day)
    print("all passed")


if __name__ == "__main__":
    main()
