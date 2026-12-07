"""python test_b600_kits_away.py -- B600 (07.12.2026): the world's kits not in the game, counted before a Build.

FL Testovi: a Build of the editable GigaPack on a game whose content\\kits\\_FL26Megapack had gone ran
7929 s -- all 4055 made kits drawn again -- and left 600 real kits out. lbservers.kits_away counts,
before the Build, the made kits it would draw again and the real kits it would lose, and the
builder (kits_away_ok) asks above KITS_AWAY_DRAW / KITS_AWAY_REAL, pointing to the world's zip.

Offline: a temporary game folder and plan; the builder's method runs with ask() and the world's
shown name stubbed (no window).
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lbservers as S

fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


def plan(n, world="_Test World", real=(), game=(), folders=None):
    """one league of n new clubs (ids 90000+k); real: places whose kit is a Kit Server folder
    (the source given), game: places of clubs of the game"""
    names = ["Club %d" % k for k in range(n)]
    kf = [None] * n
    for k, src in real:
        kf[k] = src
    return {"world": world, "leagues": [{
        "name": "Test League", "teams": [90000 + k for k in range(n)], "club_names": names,
        "kit_folders": kf, "game_clubs": {str(k): 1 for k in game}}]}


tmp = tempfile.mkdtemp(prefix="b600-")
try:
    sider = os.path.join(tmp, "SiderAddons")
    os.makedirs(sider)
    ok(S.kits_away(plan(500), sider) == (0, 0), "no kit library in the game: nothing counted (nothing is drawn either)")
    ok(S.kits_away(plan(500), "") == (0, 0), "no game: nothing counted")
    lib = os.path.join(sider, S.libs(sider)[0])
    os.makedirs(lib)
    print("  kit library: " + S.libs(sider)[0])

    pl = plan(500)
    ok(S.kits_away(pl, sider) == (500, 0), "the world's kits folder gone: all 500 made kits counted")
    world = S.safe(pl["world"])
    for k in range(400):
        os.makedirs(S.disk_path(lib, S.made_rel(pl, world, "Test League", k)))
    ok(S.kits_away(pl, sider) == (100, 0), "400 of them in the game: the other 100 counted")
    for k in range(400, 500):
        os.makedirs(S.disk_path(lib, S.made_rel(pl, world, "Test League", k)))
    ok(S.kits_away(pl, sider) == (0, 0), "all in the game: nothing counted")

    src = os.path.join(tmp, "kits on this PC", "Club 1")
    os.makedirs(src)
    gone = os.path.join(tmp, "kits on the PC that built it", "Club 2")
    pl = plan(10, real=[(1, src), (2, gone), (3, gone)], game=[4, 5])
    shutil.rmtree(os.path.join(lib, world))
    ok(S.kits_away(pl, sider) == (5, 2),
       "10 places: 3 real kits (1 on this PC, 2 nowhere), 2 clubs of the game -> 5 to draw, 2 real lost")
    os.makedirs(S.disk_path(lib, "%s\\%s\\%s" % (world, S.safe("Test League"), S.safe("Club 2"))))
    ok(S.kits_away(pl, sider) == (5, 1), "a real kit whose folder the zip brought into the game: not lost")
    pl["make_kits"] = False
    ok(S.kits_away(pl, sider)[0] == 0, "\"make_kits\": false -- none drawn, none counted")

    # the builder's question
    try:
        import modstudio.pages.builder as BP
    except Exception as e:                      # no PySide6: the count above is the part that matters
        print("skip the builder's question: %s" % e)
        BP = None
    if BP is not None:
        asked = []

        class Game:
            sider_dir = sider

        class App:
            game = Game()

        class Fake:
            app = App()
        real_ask, real_shown = BP.ask, BP.shown_world
        BP.shown_world = lambda app, w: w
        try:
            for answer in (True, False):
                BP.ask = lambda parent, title, text, a=answer: asked.append((title, text)) or a
                shutil.rmtree(os.path.join(lib, world), ignore_errors=True)
                big = plan(1000, real=[(k, gone) for k in range(30)])
                got = BP.Build.kits_away_ok(Fake(), big, "Build and install")
                ok(got is answer, "1000 kits gone: asked, and the answer %s is what it returns" % answer)
            title, text = asked[-1]
            ok(title == "Build and install" and "970 kits" in text and "about 36 minutes" in text
               and "30 real kits" in text and "install the zip again" in text,
               "the question names the kits to draw, the minutes, the real kits and the zip")
            print("  " + text.replace("\n\n", " | "))
            n = len(asked)
            small = plan(S.KITS_AWAY_DRAW - 1)
            ok(BP.Build.kits_away_ok(Fake(), small, "Build") is True and len(asked) == n,
               "%d kits to draw, no real one lost: not asked, Build goes on" % (S.KITS_AWAY_DRAW - 1))
            Fake.app.game.sider_dir = None
            ok(BP.Build.kits_away_ok(Fake(), big, "Build") is True and len(asked) == n,
               "no game folder: not asked")
        finally:
            BP.ask, BP.shown_world = real_ask, real_shown
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
