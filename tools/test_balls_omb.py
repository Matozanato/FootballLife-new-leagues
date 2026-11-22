r"""python tools/test_balls_omb.py

rappelz96 22.11.2026 (FL27): balls given to leagues, cups and friendlies on Mod Studio 0.4.0's Balls
page never showed in the game. FL27's own ball server is common\omb.lua (SP Football Life Ball
server, a BallServer fork) and it reads content\omb; the page wrote into content\ball-server, which
nothing in FL27 reads. Now the Balls server has omb as its alias: where sider.ini runs omb.lua the
page, the Install of a ball zip and the world's map lines all use content\omb; FL26 (BallServer.lua,
content\ball-server) is as before.

Offline: temporary Sider folders, no game, no window.
"""
import os, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modstudio import servers as S
from modstudio import installer as I

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def put(path, text=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def sider(root, modules, folders):
    put(os.path.join(root, "sider.ini"), "".join('lua.module = "%s"\n' % m for m in modules))
    for m in modules:
        put(os.path.join(root, "modules", m), 'local ballroot = ".\\content\\%s\\\\"\n'
            % ("omb" if "omb" in m.lower() else "ball-server"))
    for d in folders:
        put(os.path.join(root, "content", d, "map_competitions.txt"), "# map\n")
        put(os.path.join(root, "content", d, "map_teams.txt"), "# map\n")
    return os.path.join(root, "content")


def main():
    balls = S.BY_KEY["balls"]
    tmp = tempfile.mkdtemp(prefix="fl26_omb_")
    try:
        # FL27 as installed: omb.lua runs, content\omb is there, no ball-server
        c = sider(os.path.join(tmp, "fl27"), ["common\\omb.lua"], ["omb"])
        ok("FL27: the Balls page uses content\\omb", balls.folder_in(c) == "omb")
        ok("FL27: and knows its module is omb.lua", balls.module_in(c).lower() == "omb.lua")
        ok("FL27: the path is the omb folder", os.path.normcase(balls.path(c)) ==
           os.path.normcase(os.path.join(c, "omb")))

        # rappelz96: a ball-server folder too (0.4.0 made it), the game still runs only omb.lua
        c = sider(os.path.join(tmp, "both"), ["common\\omb.lua"], ["omb", "ball-server"])
        ok("FL27 with a stray ball-server folder: still content\\omb", balls.folder_in(c) == "omb")

        # FL26 / BallServer: as before
        c = sider(os.path.join(tmp, "fl26"), ["BallServer.lua"], ["ball-server"])
        ok("BallServer.lua: content\\ball-server", balls.folder_in(c) == "ball-server")
        ok("BallServer.lua: its module", balls.module_in(c) == "BallServer.lua")
        c = sider(os.path.join(tmp, "fl26b"), ["BallServer.lua"], ["ball-server", "omb"])
        ok("BallServer.lua with an omb folder lying about: content\\ball-server",
           balls.folder_in(c) == "ball-server")
        c = sider(os.path.join(tmp, "none"), [], [])
        ok("no ball server at all: ball-server, as before", balls.folder_in(c) == "ball-server")

        # a ball zip (content\ball-server or an FL27 content\omb) goes where the game reads
        z = os.path.join(tmp, "zip", "content", "omb")
        put(os.path.join(z, "map_competitions.txt"), "17, 951, ITA\\Coppa, , , ,\\n")
        put(os.path.join(z, "map_teams.txt"), "")
        put(os.path.join(z, "map_winter_weeks.txt"), "")
        ok("an FL27 omb folder in a zip is seen as the ball server's",
           I.server_by_maps(z) is balls)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("all %d passed" % N)


if __name__ == "__main__":
    main()
