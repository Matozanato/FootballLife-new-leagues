r"""python tools/test_toro04_swap_preseason.py [folder with FL 2027's tables]

toro_04 (04.12.2026): a club of the game moved into a league of the world leaves its place to
"a club of the game that plays in nothing". The window's list took only clubs with no row in
CompetitionEntry at all, while its "Plays in" column leaves out pre-season tournaments: El Ahly
(FL 2027: only in a Pre-season friendly Cup) showed "Plays in" empty and was not in the list,
and Plan refused it ("already plays in ;"). Now a club that plays only pre-season tournaments
counts as playing in nothing (plays_in_nothing) in the window, in Plan and in Build; Build keeps
it in its own pre-season tournament once, and a moved club that plays that same tournament keeps
its place there, so no club is twice in one competition.

Without tables: plays_in_nothing on made-up data. With the tables (default Mod Studio's
tables27): the window's list, plan and an offline build (temporary game folder, nothing of the
real game is touched).
"""
import os, shutil, sys, tempfile, types, collections

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

N = 0
FAILS = 0


def ok(name, cond):
    global N, FAILS
    N += 1
    print(("ok %d - %s" if cond else "FAIL %d - %s") % (N, name))
    FAILS += 0 if cond else 1


def offline(B):
    info = {"entries": {1: [], 2: [102], 3: [102, 17], 4: [17]}, "friendly_cids": {100, 101, 102}}
    ok("no competition: plays in nothing", B.plays_in_nothing(info, 1) and B.plays_in_nothing(info, 9))
    ok("only a pre-season tournament: plays in nothing", B.plays_in_nothing(info, 2))
    ok("a pre-season tournament and a league: plays", not B.plays_in_nothing(info, 3))
    ok("a league: plays", not B.plays_in_nothing(info, 4))
    ok("info without friendly_cids: any entry plays", not B.plays_in_nothing({"entries": {2: [102]}}, 2))


def entries_of(game):
    import mkleague as M
    for root, _d, files in os.walk(game):
        if "CompetitionEntry.bin" in files:
            ents = M.load(root, "CompetitionEntry.bin")
            out = []
            for i in range(len(ents) // M.ENT):
                o = i * M.ENT
                out.append((M.ent_cid(ents, o), int.from_bytes(ents[o + M.E_TEAM:o + M.E_TEAM + 4], "little")))
            return out
    return None


def build(B, recipe, base):
    game, fl27 = tempfile.mkdtemp(prefix="fl26-toro04-"), B.FL27
    try:
        for d in ("livecpk", "modules", "content"):
            os.makedirs(os.path.join(game, "SiderAddons", d))
        with open(os.path.join(game, "SiderAddons", "sider.ini"), "w") as f:
            f.write("[sider]\n")
        pl = B.plan(recipe, base)
        B.build(pl, base, game, False, log=lambda t: None)
        return pl, entries_of(game)
    finally:
        B.FL27 = fl27
        shutil.rmtree(game, ignore_errors=True)


def league(name, moved, swap):
    return {"name": name, "country": "San Marino", "clubs": 18, "legs": 2, "exchange": 0,
            "game_clubs": [{"at": 0, "id": moved, "swap": swap}]}


def tables(B, base):
    info = B.game_info(base)
    fr = info["friendly_cids"]
    only = [t for t in sorted(info["clubs"]) if info["entries"].get(t) and not set(info["entries"][t]) - fr]
    print("# pre-season only: %s" % [(t, info["clubs"][t][0]) for t in only])
    if not only:
        print("# these tables have no club that plays only a pre-season tournament: nothing more to check")
        return
    ahly = only[0]
    cup = sorted(set(info["entries"][ahly]))[0]
    ok("%s plays in nothing (Plays in: %r)" % (info["clubs"][ahly][0], B.game_club_where(info, ahly)),
       B.plays_in_nothing(info, ahly) and B.game_club_where(info, ahly) == [])

    # the window's list
    from PySide6.QtWidgets import QApplication
    QApplication.instance() or QApplication([])
    from modstudio.project import Project
    from modstudio.pages import builder as PB
    p = Project(None)
    p.base = base
    p.game_cl = B.game_clubs(base)
    mine = {"name": "Mine", "country": "San Marino", "clubs": 4, "format": "league",
            "club_names": ["A", "B", "C", "D"], "club_abbrs": ["AAA", "BBB", "CCC", "DDD"]}
    p.recipe["leagues"] = [mine]
    app = types.SimpleNamespace(project=p, game=types.SimpleNamespace(ok=lambda: False, folder=""), settings={},
                                page=lambda n: None, pages={}, open_page=lambda n: None, say=lambda *a, **k: None)
    nc = PB.NewClubs(app)
    nc.say = lambda *a: None
    nc.league = lambda: mine
    nc.current = lambda: 0
    seen = {}

    def finish(d):
        seen["ahly"] = d.swap_club.findData(ahly) >= 0
        seen["n"] = d.swap_club.count()
        seen["all"] = all(B.plays_in_nothing(info, d.swap_club.itemData(i)) for i in range(d.swap_club.count()))
        return False
    real = PB.GameClubDialog.finish
    PB.GameClubDialog.finish = finish
    try:
        nc.game_club()
    finally:
        PB.GameClubDialog.finish = real
    ok("the window offers %s to take a moved club's place (%s clubs)" % (info["clubs"][ahly][0], seen.get("n")),
       seen.get("ahly"))
    ok("every club the window offers plays in nothing", seen.get("all"))

    # a league club that is not in that pre-season tournament, and one that is
    lg = [t for t in sorted(info["league_of"]) if B.game_club_problem(info, t) is None
          and t not in info["national"] and t != ahly]
    out_cup = next(t for t in lg if cup not in (info["entries"].get(t) or []))
    in_cup = next((t for t in lg if cup in (info["entries"].get(t) or [])), None)
    for moved, label in ((out_cup, "not in"), (in_cup, "in")):
        if moved is None:
            print("# no league club in competition %d: case skipped" % cup)
            continue
        r = {"world": "_FL26Toro04", "leagues": [league("Zel Top", moved, ahly)]}
        try:
            pl, ents = build(B, r, base)
        except B.BuildError as e:
            ok("moved club %s the pre-season tournament: plan and build: %s" % (label, e), False)
            continue
        ok("moved club %s the pre-season tournament: plan and build go through" % label, ents is not None)
        if not ents:
            continue
        pairs = collections.Counter(ents)
        ok("no club twice in one competition", not [k for k, v in pairs.items() if v > 1])
        got = {c for c, t in ents if t == ahly}
        old = set(info["entries"].get(moved) or []) - info["friendly_cids"]
        ok("%s takes %s's places %s" % (info["clubs"][ahly][0], info["clubs"][moved][0], sorted(old)), old <= got)
        ok("%s stays in its pre-season tournament %d once" % (info["clubs"][ahly][0], cup), pairs[(cup, ahly)] == 1)
        if label == "in":
            ok("the moved club keeps its place in %d" % cup, pairs[(cup, moved)] == 1)


def main():
    import leaguebuilder as B
    offline(B)
    base = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.environ.get("APPDATA", ""), "FL26ModStudio", "tables27", "common", "etc", "pesdb")
    deep = os.path.join(base, "common", "etc", "pesdb")
    base = deep if os.path.isdir(deep) else base
    if os.path.isfile(os.path.join(base, "CompetitionEntry.bin")):
        tables(B, base)
    else:
        print("# no game tables at %s: the table checks are skipped" % base)
    print("FAILED %d" % FAILS if FAILS else "all passed (%d)" % N)
    sys.exit(1 if FAILS else 0)


if __name__ == "__main__":
    main()
