"""python tools/test_boots_merge.py

A boots pack under a world (t2_ecom 21.11., BARRA NIK 25.11. with GigaPack): the world's own
BootsList.bin / GloveList.bin sits in the first content folder, so the pack's list was never read
and its boots never worn; Checks could only say "move it above the world", and then the world's
new players wore the plain black ones. mato 25.11.: Build lays the pack's list into the world's.

Checked here:
  - lbboots.laid_over: a pack's line takes the game's place, a new one is added, the higher of
    two packs wins, and the ids a pack dressed are named
  - lbboots.merged with keep: a game player keeps the pack's boots, a new player the pack dressed
    keeps them, the other new players get a model of the game's as before
  - the old call (no packs, no keep) gives the same list as before
  - leaguebuilder.other_uniforms(game, BootsList) finds the pack below the world, not the world
  - checks.boots_problems: a pack whose lines the world's list holds says nothing; one it does
    not hold (an older Build) still gets the warning

Offline: made-up lists in a temporary folder.
"""
import os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lbboots
import leaguebuilder
import siderdir
from modstudio import checks
from modstudio.siderini import SiderIni

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


class Game:
    def __init__(self, root):
        self.sider_dir = os.path.join(root, "SiderAddons")


def put_list(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(lbboots.write(lines))


def main():
    game = [(1, 62), (2, 70), (3, 71), (4, 72)]              # players 1-4 of the game
    pack_low = [(2, 500), (9, 501)]                           # 9: a new player of the world
    pack_high = [(2, 600)]
    laid, theirs = lbboots.laid_over(game, [pack_low, pack_high])
    d = dict(laid)
    ok("a pack's line takes the game's place (the higher pack wins)", d[2] == 600)
    ok("a line only a pack has is added", d[9] == 501)
    ok("the game's other lines stay", d[1] == 62 and d[3] == 71 and d[4] == 72)
    ok("the ids the packs dressed are named", theirs == {2, 9})

    game_ids, new = {1, 2, 3, 4}, [9, 10, 11]
    known = {62, 70, 71, 72}
    lines, n = lbboots.merged(laid, game_ids, new, known, "boots", theirs)
    m = dict(lines)
    ok("a game player keeps the pack's boots", m[2] == 600)
    ok("a new player the pack dressed keeps them", m[9] == 501)
    ok("the other new players get a model the game has a row for", m[10] in known and m[11] in known)
    ok("every new player is counted", n == 3)
    old, n0 = lbboots.merged(game, game_ids, new, known, "boots")
    same, n1 = lbboots.merged(*lbboots.laid_over(game, [])[:1], game_ids, new, known, "boots")
    ok("no pack: the same list as before", old == same and n0 == n1 == 3)
    nok, _n = lbboots.merged(laid, game_ids, list(range(10, 60)), None, "boots", theirs)
    ok("a pack's own model is never drawn for a new player, even with no table of models",
       all(dict(nok)[p] not in (500, 501, 600) for p in range(10, 60)))

    with tempfile.TemporaryDirectory() as tmp:
        gdir = os.path.join(tmp, "boots game")
        sider = siderdir.find(gdir)
        world = os.path.join(sider, "livecpk", "_FL26Megapack")
        pack = os.path.join(sider, "livecpk", "Boots October")
        rel = lbboots.BOOTS.replace("/", os.sep)
        put_list(os.path.join(world, rel), lines)
        open(os.path.join(world, "fl26world.txt"), "w").write("world\n")
        open(os.path.join(world, "leaguebuilder-plan.json"), "w").write("{}")
        put_list(os.path.join(pack, rel), pack_low)
        open(os.path.join(sider, "sider.ini"), "w", encoding="utf-8").write(
            '[sider]\ncpk.root = ".\\livecpk\\_FL26Megapack"\ncpk.root = ".\\livecpk\\Boots October"\n')
        found = leaguebuilder.other_uniforms(gdir, lbboots.BOOTS)
        ok("other_uniforms(game, BootsList): the pack below the world, not the world (%s)" % found,
           len(found) == 1 and "Boots October" in found[0])

        g = Game(tmp)
        g.sider_dir = sider
        ini = SiderIni(['[sider]', 'cpk.root = ".\\livecpk\\_FL26Megapack"', 'cpk.root = ".\\livecpk\\Boots October"'])
        put_list(os.path.join(pack, rel), [(9, 501)])           # every line of it is in the world's
        ok("a pack the world's list already holds: no warning", checks.boots_problems(g, ini) == [])
        put_list(os.path.join(pack, rel), [(2, 500), (9, 501)])  # (2, 500) lost to the higher pack
        out = checks.boots_problems(g, ini)
        ok("a pack with a line the world's list does not hold: the warning as before",
           len(out) == 1 and out[0][0] == "warn" and "Boots October" in out[0][2])
    print("1..%d" % N)


if __name__ == "__main__":
    main()
