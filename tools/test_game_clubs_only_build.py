r"""python tools/test_game_clubs_only_build.py [<the game's tables: the pesdb folder>]

#159 (0.3.0, FL 2027): a world whose new leagues hold only clubs of the game (no new club, no
player change) has no Player.bin of its own -- it keeps the game's players -- and Build stopped at
"players: writing them into the tables" with

    lbplayers.Error: no Player.bin in ...\_FL26MyWorld.building\common\etc\pesdb

from club_money, which read the squads of the world's tables only. Now it reads the game's (base)
when the world has none. Two parts: club_money on a folder with Team.bin and no Player.bin, and a
whole Build of a two-league world of the game's clubs into a temp game folder.

The tables default to Mod Studio's FL 2027 ones (%APPDATA%\FL26ModStudio\tables27\common\etc\pesdb),
then its FL26 ones; SKIPPED without them. Everything is written in temp folders.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B
import lbplayers, pesdb
import mkworld as W

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def tables():
    if len(sys.argv) > 1:
        return sys.argv[1]
    ms = os.path.join(os.environ.get("APPDATA", ""), "FL26ModStudio")
    for t in ("tables27", "tables"):
        d = os.path.join(ms, t, "common", "etc", "pesdb")
        if os.path.isfile(os.path.join(d, "Player.bin")):
            return d
    return None


def team_ids(base):
    raw = pesdb.wesys_unpack(open(os.path.join(base, "Team.bin"), "rb").read())
    return [int.from_bytes(raw[o + W.T_ID:o + W.T_ID + 4], "little") for o in range(0, len(raw) - W.T_REC + 1, W.T_REC)]


def clubs_with_squads(base, n):
    """n clubs of the game in none of its leagues that a league of ours takes
    (leaguebuilder.game_club_problem)"""
    info = B.game_info(base)
    out = [t for t in team_ids(base) if 0 < t < 65536 and t not in info["league_of"]
           and B.game_club_problem(info, t) is None]
    return out[:n]


def money_part(base, ids):
    db = tempfile.mkdtemp(prefix="gameonly-money-")
    try:
        shutil.copy(os.path.join(base, "Team.bin"), db)
        top = {"name": "Adria Top", "tier": 1, "teams": ids, "game_clubs": [{"at": k, "id": t} for k, t in enumerate(ids)]}
        pl = {"leagues": [top]}
        said = []
        try:
            B.club_money({}, pl, db, said.append, game_of={t: top for t in ids})
            raised = None
        except lbplayers.Error as e:
            raised = str(e)
        ok("without base: still the world's tables only (%s)" % raised, raised and "no Player.bin" in raised)
        lines = B.club_money({}, pl, db, said.append, game_of={t: top for t in ids}, base=base)
        ok("with base: no 'no Player.bin', the game's squads are read (%d fans lines)" % len(lines), isinstance(lines, list))
        ok("no Player.bin is written into the world by it", not os.path.exists(os.path.join(db, "Player.bin")))
    finally:
        shutil.rmtree(db, ignore_errors=True)


def build_part(base, ids, exe):
    """a Build into a temp game folder with no exe; exe names the game it is for (FL_2027.exe:
    the FL 2027 Build of the issue, with the recipe's club money), through is_fl27 -- the
    readers of the exe find none and keep their defaults"""
    game = tempfile.mkdtemp(prefix="gameonly-build-")
    B.is_fl27 = lambda _g: exe == "FL_2027.exe"
    for d in ("livecpk", "modules", "content"):
        os.makedirs(os.path.join(game, "SiderAddons", d))
    with open(os.path.join(game, "SiderAddons", "sider.ini"), "w") as f:
        f.write("[sider]\n")
    first, second = ids[:10], ids[10:20]
    recipe = {"world": "_FL26GameOnly", "leagues": [
        {"name": "Adria Top", "country": "Croatia", "clubs": 10, "legs": 2, "exchange": 1,
         "game_clubs": [{"at": k, "id": t, "keep": True} for k, t in enumerate(first)]},
        {"name": "Adria Two", "country": "Croatia", "clubs": 10, "legs": 2, "exchange": 1, "above": "Adria Top",
         "game_clubs": [{"at": k, "id": t, "keep": True} for k, t in enumerate(second)]}]}
    said = []
    try:
        pl = B.plan(recipe, base)
        try:
            B.build(pl, base, game, False, log=said.append)
            err = None
        except Exception as e:                      # the Error the issue reported, or any other
            err = "%s: %s" % (type(e).__name__, e)
        ok("%s: Build of a world of the game's clubs only goes through (%s)" % (exe, err), err is None)
        ok("%s: the game is the one the exe names" % exe, B.FL27 == (exe == "FL_2027.exe"))
        db = os.path.join(game, "SiderAddons", "livecpk", "_FL26GameOnly", "common", "etc", "pesdb")
        ok("the world keeps the game's players: no Player.bin of its own",
           os.path.isfile(os.path.join(db, "Team.bin")) and not os.path.exists(os.path.join(db, "Player.bin")))
        ok("the log says it wrote the players' step", any("players: writing them into the tables" in x for x in said))
    finally:
        shutil.rmtree(game, ignore_errors=True)


if __name__ == "__main__":
    base = tables()
    if not base:
        print("SKIPPED: no game tables with Player.bin (give the game's pesdb folder)")
        sys.exit(0)
    print("# tables: %s" % base)
    ids = clubs_with_squads(base, 20)
    ok("20 clubs of the game with squads in the tables", len(ids) == 20)
    money_part(base, ids)
    fl27, is_fl27 = B.FL27, B.is_fl27
    try:
        for exe in ("FL_2027.exe", "FL_2026.exe"):
            build_part(base, ids, exe)
    finally:
        B.FL27, B.is_fl27 = fl27, is_fl27
    print("test_game_clubs_only_build: ok (%d)" % N)
