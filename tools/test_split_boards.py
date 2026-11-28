"""python test_split_boards.py -- a split league's matches wear the league's scoreboard.

anto_n1o 22.11.2026 (FL27, GigaPack 1.0): in a Master League the SuperLiga Srbije, the Parva Liga
and the SuperLiga Romaniei matches wore the default scoreboard, while the Kategoria Superiore and
the HNL (leagues of one phase) wore theirs. A split league's matches are played under the
regulation of its regular season or of one of its groups (fl26world.txt "split <total>
regular=<r> groups=<g1>,<g2>"), and Scoreboard Server's map had a line for the league's own
regulation only. Each phase now gets a line of ours to the league's board (split_boards).
"""
import os, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lbservers as S

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


WORLD = "_FL26Megapack"
PL = {"world": WORLD, "leagues": [
    {"name": "SuperLiga Srbije", "rid": 245, "scoreboard": r"C:\maker\boards\Serbia", "teams": []},
    {"name": "Kategoria Superiore", "rid": 347, "scoreboard": r"C:\maker\boards\Albania", "teams": []},
    {"name": "Parva Liga", "rid": 234, "scoreboard": r"C:\maker\boards\Bulgaria", "teams": []},
]}
FILE = ["world _FL26Megapack",
        "league 245 cid=242 clubs=14 name=SuperLiga Srbije",
        "league 347 cid=324 clubs=10 legs=4 name=Kategoria Superiore",
        "league 234 cid=254 clubs=14 name=Parva Liga",
        "split 245 regular=903 groups=904,905",
        "split 234 regular=867 groups=868,869,870",
        "split 61 regular=191 groups=192,193"]   # a league with no board: no lines for it


def keys(path):
    out = {}
    for l in open(path, encoding="utf-8-sig").read().splitlines():
        if l[:1].isdigit():
            out.setdefault(int(l.split(",")[0]), []).append(l)
    return out


def main():
    ok("split_phases: no world folder, no phases", S.split_phases(None) == {})
    tmp = tempfile.mkdtemp()
    try:
        root = os.path.join(tmp, "livecpk", WORLD)
        os.makedirs(root)
        open(os.path.join(root, "fl26world.txt"), "w", encoding="utf-8").write("\n".join(FILE) + "\n")
        ph = S.split_phases(root)
        ok("split_phases: each split league's regular season and groups",
           ph == {245: [903, 904, 905], 234: [867, 868, 869, 870], 61: [191, 192, 193]})

        mine = [(245, "245, %s\\SuperLiga Srbije   %s SuperLiga Srbije" % (WORLD, S.TAG)),
                (347, "347, %s\\Kategoria Superiore   %s Kategoria Superiore" % (WORLD, S.TAG))]
        got = dict(S.split_boards(mine, root))
        ok("the Serbian league's three phases get its board, the one-phase league nothing more",
           sorted(got) == [903, 904, 905]
           and all(("%s\\SuperLiga Srbije" % WORLD) in t and S.TAG in t for t in got.values()))
        ok("a split league without a board line gets none", not any(k in got for k in (191, 867)))
        ok("a phase that has a line of ours already is left alone",
           903 not in dict(S.split_boards(mine + [(903, "903, x   %s x" % S.TAG)], root)))
        ok("no world folder: nothing", S.split_boards(mine, None) == [])

        sider = os.path.join(tmp, "SiderAddons")
        lib = os.path.join(sider, S.BOARDS)
        for n in ("SuperLiga Srbije", "Kategoria Superiore", "Parva Liga"):
            os.makedirs(os.path.join(lib, WORLD, n))         # the folders the world's zip brought
        path = os.path.join(lib, "map_competitions.txt")
        own = ["17, EPL\\Default", "868, My boards\\Bulgaria groups"]
        open(path, "w", encoding="utf-8").write("\n".join(own) + "\n")
        said = []
        S.write(PL, sider, log=said.append, root=root)
        k = keys(path)
        ok("Switch on: the leagues' own lines", all(r in k for r in (245, 347, 234)))
        ok("Switch on: a line for every phase of the two split leagues",
           all(r in k for r in (903, 904, 905, 867, 868, 869, 870)))
        ok("each phase wears its league's board",
           all(("%s\\SuperLiga Srbije" % WORLD) in k[r][-1] for r in (903, 904, 905))
           and all(("%s\\Parva Liga" % WORLD) in k[r][-1] for r in (867, 869, 870)))
        ok("the one-phase league and the boardless split league get nothing more",
           not any(r in k for r in (191, 192, 193)))
        ok("a line of your own for a phase is switched off for ours, as for a league",
           any(l.startswith("#868, My boards") and l.endswith(S.OFF) for l in k.get(868, []) + open(path, encoding="utf-8-sig").read().splitlines()))
        before = open(path, encoding="utf-8-sig").read()
        S.write(PL, sider, log=said.append, root=root)
        ok("a second Switch on: the same map", open(path, encoding="utf-8-sig").read() == before)
        S.write({"world": "_FL26Other", "leagues": []}, sider, log=lambda *a: None)
        ok("another world on: the phase lines are gone with the league lines",
           not any(r in keys(path) for r in (245, 903, 904, 867)))
        ok("and your own line is on again", "868, My boards\\Bulgaria groups" in open(path, encoding="utf-8-sig").read().splitlines())
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("1..%d" % N)


if __name__ == "__main__":
    main()
