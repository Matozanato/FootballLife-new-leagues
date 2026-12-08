"""python tools/test_ccup_hold.py

08.12.2026 (FL Testovi k050ac D1, mato "stara mjesta"): a whole Build of GigaPack 1.0 made editable
said "3 entry ids of GigaPack 1.0 hold another club now (405356253 405356255 405356298)" and Install
offered its careers Replace. The 3 entries are places of the world's AFC cups that clubs of the game
filled: B567 (ada7b8eb, 04.12.) takes the ACL Two from J1's 4th, not its 5th (148 -> 157), the
same for another Asian league (9005 -> 1902), and no J1 club in the Challenge League (161 -> the
world's 71582). A Build that follows a version shared before now keeps such a place's club of the
game (rowkeep.keep's hold, leaguebuilder.ccup_hold): its careers go on. A club of the world in such
a place, a club of the game moved to another league, a league's place: other_club as before.
No game, no Build.
"""
import os, sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rowkeep as R                     # noqa: E402

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


J1, CSL, ACL2, CHL, OWN = 41, 139, 515, 519, 132


def ents(rows):
    return b"".join(R.ent_row(f) for f in rows)


def prev_of(rows):
    return {"format": R.FORMAT, "competitions": [], "regulations": [], "entries": [list(f) for f in rows]}


# GigaPack 1.0's entries (entry id, club, competition, position, flag), as the zip has them
V1 = [[1, 157, J1, 4, 0], [2, 148, J1, 5, 0], [3, 161, J1, 11, 0],
      [4, 1902, CSL, 4, 0], [5, 9005, CSL, 5, 0],
      [6, 71582, OWN, 2, 0], [7, 71600, OWN, 1, 0],
      [8, 71600, ACL2, 1, 0], [9, 148, ACL2, 2, 0], [10, 9005, ACL2, 3, 0],
      [11, 71600, CHL, 1, 0], [12, 161, CHL, 2, 0]]
# this Build's (B567's fill): the cups' places of the game's clubs went to others, entry ids by row
NOW = [[101, 157, J1, 4, 0], [102, 148, J1, 5, 0], [103, 161, J1, 11, 0],
       [104, 1902, CSL, 4, 0], [105, 9005, CSL, 5, 0],
       [106, 71582, OWN, 2, 0], [107, 71600, OWN, 1, 0],
       [108, 71600, ACL2, 1, 0], [109, 157, ACL2, 2, 0], [110, 1902, ACL2, 3, 0],
       [111, 71600, CHL, 1, 0], [112, 71582, CHL, 2, 0]]
GAME = {148, 157, 161, 1902, 9005}
HOLD = ({ACL2, CHL}, GAME)


def laid(rows, hold, prev=V1, teams=None):
    _c, _r, e, rep = R.keep(prev_of(prev), b"", b"", ents(rows), teams or (GAME | {71582, 71600}), hold)
    return [R.ent_fields(x) for x in R._split(e, R.ENT)], rep


def main():
    got, rep = laid(NOW, None)
    ok("without hold: the 3 places are other_club, careers do not go on (as on k050ac D1)",
       sorted(rep["other_club"]) == [9, 10, 12] and not rep["ok"])
    got, rep = laid(NOW, HOLD)
    by = {f[0]: f for f in got}
    ok("with hold: entry 9 keeps 148, 10 keeps 9005, 12 keeps 161",
       (by[9][1], by[10][1], by[12][1]) == (148, 9005, 161))
    ok("... at their positions in their cups", (by[9][2:4], by[10][2:4], by[12][2:4]) == ([ACL2, 2], [ACL2, 3], [CHL, 2]))
    ok("held lists them with the clubs this Build had", sorted(rep["held"]) == [(9, 148, 157), (10, 9005, 1902), (12, 161, 71582)])
    ok("no other club, careers go on", rep["other_club"] == [] and rep["ok"])
    ok("no club twice in a cup", all(len({f[1] for f in got if f[2] == c}) == len([f for f in got if f[2] == c])
                                     for c in (ACL2, CHL)))
    ok("the leagues as they were", [f[1] for f in got if f[2] == J1] == [157, 148, 161])
    rep2 = R.check(prev_of(V1), b"", b"", ents(got), GAME | {71582, 71600})
    ok("check of the laid tables: careers go on, nothing moved", rep2["ok"] and not any(rep2["moved"].values()))
    lines = R.lines(rep, "GigaPack 1.0")
    ok("the log says which places kept their club",
       any(l.startswith("3 places of continental cups keep the club of the game GigaPack 1.0 had there (entry ids 9 10 12")
           for l in lines) and not any("hold another club" in l for l in lines))
    ok("summary counts them", R.summary(rep)["held"] == 3 and R.summary(rep)["other_club"] == 0)

    # a club of the world in such a place: not held (the world's own choice)
    v1 = [f for f in V1 if f[0] != 12] + [[12, 71600, CHL, 2, 0], [13, 161, CHL, 3, 0]]
    v1 = [f for f in v1 if f[0] != 11] + [[11, 71582, CHL, 1, 0]]
    now = [f for f in NOW if f[2] != CHL] + [[111, 161, CHL, 1, 0], [112, 71600, CHL, 2, 0], [113, 9005, CHL, 3, 0]]
    got, rep = laid(now, HOLD, v1)
    ok("a club of the world that left a cup's place: other_club, not held", 11 in rep["other_club"]
       and all(h[0] != 11 for h in rep["held"]))
    # a club of the game moved to another league: gives its cup place up
    now = [f if f[0] != 102 else [102, 148, OWN, 3, 0] for f in NOW]
    got, rep = laid(now, HOLD)
    ok("a club of the game moved to another league: other_club, not held", 9 in rep["other_club"]
       and all(h[0] != 9 for h in rep["held"]))
    # a league's place is never held
    now = [f if f[0] != 103 else [103, 9005, J1, 11, 0] for f in NOW]
    got, rep = laid(now, HOLD)
    ok("a league's place: other_club as before", 3 in rep["other_club"] and all(h[0] != 3 for h in rep["held"]))

    import leaguebuilder as B
    plan = {"cup_ids": {"ccup:FL_AFCCL2": {"cid": ACL2, "reg": 9}, "ccup:FL_AFCCHL": {"cid": CHL},
                        "ccuppre:FL_PRE13": {"cid": 600}, "cup:J1 League": {"reg": 5}, "super:x": {"cid": 77}}}
    h = B.ccup_hold(plan, GAME)
    ok("ccup_hold: the plan's continental cups and their preliminary helpers, not national cups",
       h == ({ACL2, CHL, 600}, GAME))
    ok("ccup_hold: no continental cup or no game clubs -> None",
       B.ccup_hold({"cup_ids": {"cup:x": {"cid": 3}}}, GAME) is None and B.ccup_hold(plan, ()) is None)
    src = open(os.path.join(HERE, "leaguebuilder.py"), encoding="utf-8").read()
    ok("the whole Build passes it", "ccup_hold(pl, game_row)" in src)
    ok("the quick Build of names passes it, with the game's clubs of base",
       "ccup_hold(built, game)" in src and "keep_ledger_rows(built, ledger, layout, out, log, base)" in src)
    print("1..%d" % N)
    print("all passed")


if __name__ == "__main__":
    main()
