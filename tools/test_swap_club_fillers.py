r"""python tools/test_swap_club_fillers.py [folder with the game's tables]

toro_04 (04.12.2026): a club of the game moved into a league of the world can leave its place to
a new club ("Its place goes to a new club, named: ..."). That club's placeholder squad kept
mkplayers' "FL P00001" names, while every other new club's fillers get names from the filler
pool (fillernames, mato 24.11.: no "FL P" names). Now lbplayers.apply counts the swap club's
squad among the fillers (swap_clubs).

Without tables: swap_clubs on a made-up plan. With the tables (default Mod Studio's tables27):
an offline build in a temporary game folder (nothing of the real game is touched) and the swap
club's players read back from the built Player.bin.
"""
import os, re, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

N = 0
FAILS = 0
FL_P = re.compile(r"^FL P\d+$")


def ok(name, cond):
    global N, FAILS
    N += 1
    print(("ok %d - %s" if cond else "FAIL %d - %s") % (N, name))
    FAILS += 0 if cond else 1


def offline(P):
    pl = {"leagues": [{"name": "A", "game_clubs": {"0": {"id": 5, "swap": {"name": "New FC"}, "swap_id": 900},
                                                   "1": {"id": 6, "swap": 77, "swap_id": 77},
                                                   "2": {"id": 7, "swap": {"name": "Not built yet"}}}}],
          "others": [{"name": "B", "game_clubs": {"3": {"id": 8, "swap": {"name": "Other FC"}, "swap_id": 901}}}]}
    ok("swap_clubs: the new clubs with an id, in leagues and others; not a club of the game, not one without an id",
       P.swap_clubs(pl) == {"A/swap0": 900, "B/swap3": 901})
    ok("swap_clubs of a plan without game clubs", P.swap_clubs({"leagues": [{"name": "x"}]}) == {})


def tables(B, P, base):
    import pesdb
    info = B.game_info(base)
    lg = [t for t in sorted(info["league_of"]) if B.game_club_problem(info, t) is None and t not in info["national"]]
    tiers = P.game_club_tiers(base)
    moved = next((t for t in lg if tiers.get(t, 0) >= 3), None) or next((t for t in lg if tiers.get(t, 0) >= 2), lg[0])
    recipe = {"world": "_FL26SwapFill", "leagues": [
        {"name": "Zel Top", "country": "San Marino", "clubs": 18, "legs": 2, "exchange": 0,
         "game_clubs": [{"at": 0, "id": moved, "swap": {"name": "Swapfield Town"}}]}]}
    game, fl27 = tempfile.mkdtemp(prefix="fl26-swapfill-"), B.FL27
    try:
        for d in ("livecpk", "modules", "content"):
            os.makedirs(os.path.join(game, "SiderAddons", d))
        with open(os.path.join(game, "SiderAddons", "sider.ini"), "w") as f:
            f.write("[sider]\n")
        try:
            pl = B.plan(recipe, base)
            B.build(pl, base, game, False, log=lambda t: None)
        except B.BuildError as e:
            ok("plan and build with a swap club: %s" % e, False)
            return
        sid = P.swap_clubs(pl)
        ok("Build gave the swap club an id (%s)" % sid, len(sid) == 1)
        if len(sid) != 1:
            return
        sid = list(sid.values())[0]
        db = None
        for root, _d, files in os.walk(game):
            if "Player.bin" in files and "PlayerAssignment.bin" in files:
                db = root
                break
        ok("the world has its Player.bin", db is not None)
        if db is None:
            return
        players = pesdb.wesys_unpack(open(os.path.join(db, "Player.bin"), "rb").read())
        assigns = pesdb.wesys_unpack(open(os.path.join(db, "PlayerAssignment.bin"), "rb").read())
        name = {int.from_bytes(players[o + P.P_ID:o + P.P_ID + 4], "little"):
                bytes(players[o + 0x44:o + 0x44 + 0x3d]).split(b"\0")[0].decode("utf-8", "replace")
                for o in range(0, len(players), P.P_REC)}
        squad = [int.from_bytes(assigns[o + 4:o + 8], "little") for o in range(0, len(assigns), 16)
                 if int.from_bytes(assigns[o + 8:o + 12], "little") == sid]
        names = [name.get(pid, "") for pid in squad]
        print("# Swapfield Town (%d): %d players, e.g. %s" % (sid, len(squad), names[:4]))
        ok("the swap club has a squad (%d)" % len(squad), len(squad) >= 18)
        ok("no 'FL P' name in it (%s)" % [n for n in names if FL_P.match(n)][:3],
           names and not any(FL_P.match(n) or not n.strip() for n in names))
        tier = P.game_club_tiers(base).get(moved) or 1
        want = P.TIER_LEVEL[min(tier, len(P.TIER_LEVEL)) - 1]
        rows = P.Squads(db).squad(sid)
        lv = sorted(P.level(r) for r in rows)
        avg = sum(lv) / len(lv) if lv else 0
        print("# %s (division %d of the game): squad level %.1f, want %d, best %s" % (info["clubs"][moved][0], tier, avg, want, lv[-3:]))
        ok("the swap club's squad is at the level of the division the moved club left (%.1f ~ %d)" % (avg, want),
           lv and abs(avg - want) <= 3)
        # a second Build after a change elsewhere (the league gets its cup; the last Build's plan
        # given, as Mod Studio does): the swap club's players keep their ids and names (a career
        # goes on with the same people)
        import copy, json
        planfile = os.path.join(game, "SiderAddons", "livecpk", recipe["world"], "leaguebuilder-plan.json")
        with open(planfile, encoding="utf-8") as f:
            prev = json.load(f)
        recipe2 = copy.deepcopy(recipe)
        recipe2["leagues"][0]["cup"] = True
        try:
            pl2 = B.plan(recipe2, base, prev)
            B.build(pl2, base, game, True, log=lambda t: None)
            with open(planfile, encoding="utf-8") as f:
                pl2 = json.load(f)
        except B.BuildError as e:
            ok("second Build: %s" % e, False)
            return
        players2 = pesdb.wesys_unpack(open(os.path.join(db, "Player.bin"), "rb").read())
        assigns2 = pesdb.wesys_unpack(open(os.path.join(db, "PlayerAssignment.bin"), "rb").read())
        name2 = {int.from_bytes(players2[o + P.P_ID:o + P.P_ID + 4], "little"):
                 bytes(players2[o + 0x44:o + 0x44 + 0x3d]).split(b"\0")[0].decode("utf-8", "replace")
                 for o in range(0, len(players2), P.P_REC)}
        sid2 = list(P.swap_clubs(pl2).values())
        squad2 = [int.from_bytes(assigns2[o + 4:o + 8], "little") for o in range(0, len(assigns2), 16)
                  if sid2 and int.from_bytes(assigns2[o + 8:o + 12], "little") == sid2[0]]
        ok("second Build: the swap club keeps its id (%s)" % sid2, sid2 == [sid])
        ok("second Build: the same player ids", sorted(squad2) == sorted(squad))
        ok("second Build: the same names", [name2.get(p) for p in squad] == names)
        league_club = next(t for t in pl["leagues"][0]["teams"][1:] if t)
        other = [name.get(int.from_bytes(assigns[o + 4:o + 8], "little"), "") for o in range(0, len(assigns), 16)
                 if int.from_bytes(assigns[o + 8:o + 12], "little") == league_club]
        ok("a new club of the league: no 'FL P' name either", other and not any(FL_P.match(n) for n in other))
    finally:
        B.FL27 = fl27
        shutil.rmtree(game, ignore_errors=True)


def main():
    import leaguebuilder as B
    import lbplayers as P
    offline(P)
    base = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.environ.get("APPDATA", ""), "FL26ModStudio", "tables27", "common", "etc", "pesdb")
    deep = os.path.join(base, "common", "etc", "pesdb")
    base = deep if os.path.isdir(deep) else base
    if os.path.isfile(os.path.join(base, "Player.bin")):
        tables(B, P, base)
    else:
        print("# no game tables at %s: the build check is skipped" % base)
    print("FAILED %d" % FAILS if FAILS else "all passed (%d)" % N)
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
