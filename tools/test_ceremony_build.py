r"""python test_ceremony_build.py <folder with the game's tables> -- the trophy ceremony ("ceremony")
and the finals' cinematics ("cinematics"). The ceremony:
plan() takes it for a league with a national cup or playoffs of groups and refuses it for one with
no final; recipe_from_plan gives it back; a Build writes a `tmap <reg> 30` line for the national cup,
the super cup, both play-offs' finals and the grand final (noleg0: two legs) first; every other final
of the world after them (since 0.5.1: the league without the key, its cup 30 and its super cup 31;
the Conference League's knockout 187), then `tmapall`; Mod Studio's league window (offscreen, when
PySide6 loads) writes it.
Every final (finals_cases): world_finals on the lines of each kind -- a continental cup's knockout,
a super cup of two cups' winners, a league cup, a promotion play-off in and a relegation play-off
out, national cups and super cups of dates lines, a gsuper, the Conference League (uecl), the
CONCACAF modules' finals, the Club World Cup of 32 and its Intercontinental out, a regulation of
the game (under TMAP_FIRST) out --, tmap_lines' ids and noleg0 (two_legged_finals from the tables'
legs mode); fl26swiss.lua's world_tmap (lupa, skipped without it) finds the same for a world with
no `tmapall` line and only the tmap lines for one with it.
The cinematics: plan() refuses a final it does not know or a folder name with | or a slash; a Build
writes `cine <reg> <final|all> <folder>` for the cup (its final), the super cup, both play-offs'
finals and the grand final (every match), says when a folder is not in content\cinematics or a
final is not there, and recipe_from_plan gives them back; cine_place puts fl26cine's line before
common\cinematics.lua in sider.ini and group_ours leaves it there; the league window lists the
folders and writes the key. The Lua side: tools/test_fl26cine.py; the DLL side: tools/test_ceremony.py."""
import json, os, re, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leaguebuilder as B

WORLD = "_TestCeremony"


def recipe(*leagues):
    return {"world": WORLD, "leagues": list(leagues)}


def dialog():
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    try:
        from PySide6.QtWidgets import QApplication
    except ImportError as e:
        print("league window: skipped (%s)" % e)
        return
    app = QApplication.instance() or QApplication([])
    from modstudio.pages import builder as PB

    class Project:
        countries, recipe, game_lgs, parents, game_cl, base, confeds = ["Venezuela"], {"leagues": []}, [], [], {}, None, {}

        def formations(self):
            return []
    L = {"name": "X", "country": "Venezuela", "clubs": 12, "legs": 2, "cup": True, "ceremony": True,
         "cinematics": {"cup": "LIB", "grand_final": "Not Here"}}
    d = PB.LeagueDialog(None, Project(), dict(L))
    assert d.cine_value() == {"cup": "LIB", "grand_final": "Not Here"}, d.cine_value()
    d.cine["cup"].setCurrentIndex(0)
    assert d.cine_value() == {"grand_final": "Not Here"}, d.cine_value()
    assert d.cer.isChecked()
    d.cer.setChecked(False)
    d.ok()
    assert "ceremony" not in d.league, d.league
    d = PB.LeagueDialog(None, Project(), {"name": "Y", "country": "Venezuela", "clubs": 12, "legs": 2, "cup": True})
    assert not d.cer.isChecked()
    d.cer.setChecked(True)
    d.ok()
    assert d.league.get("ceremony") is True, d.league
    print("league window: the ceremony in and out")


def main(base):
    cine = {"cup": "ESPCF", "super_cup": "UEFA Super Cup", "final_apertura": "LIB", "final_clausura": "LIB",
            "grand_final": "UEFA Champions League F"}
    full = {"name": "Ceremony League", "country": "Venezuela", "clubs": 12, "legs": 2, "cup": True, "supercup": True,
            "ceremony": True, "apertura": {"playoff": 8, "playoff_format": "groups", "grand_final": True},
            "cinematics": cine}
    pl = B.plan(recipe(full), base)
    assert pl["leagues"][0]["ceremony"] is True
    assert B.recipe_from_plan(pl, base)["leagues"][0]["ceremony"] is True
    try:
        B.plan(recipe({"name": "Bare League", "country": "Venezuela", "clubs": 12, "legs": 2, "ceremony": True}), base)
        raise AssertionError("a league with no final took a ceremony")
    except B.BuildError as e:
        assert "trophy ceremony" in str(e), str(e)
    print("planned with finals, refused without; recipe_from_plan gives it back")
    assert B.recipe_from_plan(pl, base)["leagues"][0]["cinematics"] == cine
    for bad in ({"final": "LIB"}, {"cup": "a|b"}, {"cup": "a/b"}, {"cup": ""}, ["LIB"]):
        try:
            B.plan(recipe(dict(full, cinematics=bad)), base)
            raise AssertionError("cinematics %r taken" % (bad,))
        except B.BuildError as e:
            assert "cinematics" in str(e), str(e)
    print("cinematics: planned, refused for another final or a bad folder name, given back")

    game = tempfile.mkdtemp(prefix="fl26-ceremony-")
    try:
        os.makedirs(os.path.join(game, "SiderAddons", "livecpk"))
        for f in ("ESPCF", "LIB", "UEFA Champions League F"):          # "UEFA Super Cup" missing
            os.makedirs(os.path.join(game, "SiderAddons", "content", "cinematics", f))
        other = {"name": "Plain League", "country": "Colombia", "clubs": 12, "legs": 2, "cup": True, "supercup": True,
                 "cinematics": {"final_apertura": "LIB"}}
        pl = B.plan(recipe(full, other), base)
        log = []
        B.build(pl, base, game, False, log=log.append)
        assert any("no folder UEFA Super Cup" in l for l in log), "a missing folder is said"
        assert any("Plain League: cinematics for its final apertura, which it has not got" in l for l in log)
        world = os.path.join(B.siderdir.find(game), "livecpk", WORLD)
        text = open(os.path.join(world, "fl26world.txt"), encoding="utf-8").read()
        with open(os.path.join(world, "leaguebuilder-plan.json"), encoding="utf-8") as f:
            pl = json.load(f)
        tm = re.findall(r"^tmap (\d+) (\d+)( noleg0)?$", text, re.M)
        p, q = pl["leagues"]
        ids = pl["cup_ids"]
        want = [str(p["own_cup"]["reg"]), str(p["own_cup"]["super_reg"])]
        want += [str(ids["ccup:" + h["code"]]["ko"]) for h in pl["home_cups"]
                 if h.get("league") == p["rid"] and (h.get("final") or h.get("kind") == "grand_final")]
        assert [r for r, _t, _l in tm[:5]] == want and len(want) == 5, (tm, want)
        assert all(t == str(B.CEREMONY_TOURNAMENT) for _r, t, _l in tm[:5])
        assert [l for _r, _t, l in tm[:5]] == ["", "", "", "", " noleg0"], tm
        # since 0.5.1 every final: the league without the key's cup (30) and super cup (31) after them
        assert tm[5:] == [(str(q["own_cup"]["reg"]), str(B.CEREMONY_TOURNAMENT), ""),
                          (str(q["own_cup"]["super_reg"]), str(B.CEREMONY_SUPER), ""),
                          (str(B.mkuecl.KO), str(B.CEREMONY_TOURNAMENT), "")], tm    # the Conference League
        lines = text.splitlines()
        at = [i for i, l in enumerate(lines) if l.startswith("tmap")]
        assert lines[at[-1]] == "tmapall" and at == list(range(at[0], at[-1] + 1)), "tmapall after the tmap lines"
        print("built: tmap lines %s, tmapall" % ", ".join(r + l for r, _t, l in tm))
        cl = re.findall(r"^cine (\d+) (final|all) (.+)$", text, re.M)
        assert cl == [(want[0], "final", "ESPCF"), (want[1], "all", "UEFA Super Cup"), (want[2], "all", "LIB"),
                      (want[3], "all", "LIB"), (want[4], "all", "UEFA Champions League F")], cl
        print("built: cine lines, the cup's final only, every match of the others; a missing folder said")
    finally:
        shutil.rmtree(game, ignore_errors=True)
    finals_cases(base)
    place()
    dialog()
    print("all passed")


# a world's lines of every kind of final (and of what is not one), as a Build writes them
WORLD_LINES = """world _FL26X
league 300 cid=600 region=90 country=100 conf=4 slot=200 tier=1 clubs=12 legs=2 cup=500 scup=501 name=A
league 254 cid=147 region=24 country=13 conf=3 slot=124 tier=2 above=52 clubs=20 legs=2 cup=55 scup=97 name=J2
ccup 621 ko=622 groups=8 entry=29:7,29:8 name=Copa Sudamericana
ccup 627 ko=627 groups=0 entry=616:0,618:0 fill=183 national=1 days=187 name=CAF Super Cup
ccup 628 ko=628 groups=0 entry=10:0,622:0 fill=42 national=1 days=49 name=Recopa Sudamericana
ccup 629 ko=629 groups=0 entry=76:1,76:2,76:3,76:4 fill=226 national=1 days=238 name=League Cup
ccup 740 ko=740 groups=0 entry=850:1,850:4,850:2,850:3 fill=3 national=1 days=5 name=Apertura Playoffs
ccup 756 ko=756 groups=0 entry=252:2,955:2 fill=146 national=1 days=148 name=Promotion Play-off
ccup 717 ko=717 groups=0 entry=100:16,253:3 fill=145 national=1 days=147 name=Relegation Play-off
ccup 760 ko=760 groups=0 entry=433:1,435:1 fill=147 national=1 days=149 name=Group winners Play-off
ccup 230 ko=231 groups=2 comp=13 fill=1 entry=1:1 name=CONCACAF Caribbean Cup
lpre 614 cup=622 fill=36 days=40,40 entry=67:7,67:4
qround 190 1 2 3
dates 500 like=23
dates 501 like=97
dates 55 like=23
dates 612 like=97
gsuper 612 league=29 cup=31 region=16 conf=4
poff 756 up=96 low=252 hold=252:2 entry=252:2,955:2
poff 717 up=100 low=253 entry=100:16,253:3
poff 760 up=432 low=433 hold=433:1 entry=433:1,435:1
uecl 4180 4145
central_probe 4 data=640,641,642,1,2,3
leagues_probe 2 data=%s
cwc32 ko=314 every=4 first=2029 ic=315 iccid=600
ccup 314 ko=314 groups=0 entry=1:0,2:0 name=not a line a Build writes: the cwc32 knockout stays out
""" % ",".join(map(str, [650, 651, 652, 653, 654, 655] + [1] * 36 + [212, 242, 706, 707, 708, 300]))
WORLD_FINALS = [(622, 30), (627, 31), (628, 31), (629, 30), (740, 30), (756, 30), (760, 30), (231, 30),
                (500, 30), (501, 31), (612, 31), (187, 30), (641, 30), (708, 30)]


def finals_cases(base):
    lines = WORLD_LINES.splitlines()
    got = B.world_finals(lines)
    ids = [(r, B.CEREMONY_SUPER if k == "super" else B.CEREMONY_TOURNAMENT) for r, k in got]
    assert ids == WORLD_FINALS, ids
    print("world_finals: continental, super (two cups' winners, scup=, gsuper), league cup, title and "
          "promotion play-offs, national cups, the Conference League, the CONCACAF modules; the relegation "
          "play-off, the game's 55/97, the cwc32 knockout and helper lines left out")
    assert B.world_finals(["ccup 640 ko=641 groups=0 entry=1:1", "dates 642 like=23"], supers={642}) == \
        [(641, "cup"), (642, "super")], "a super cup the plan names"
    assert B.world_finals(["world x", "league 300 cid=1 cup=23 name=A"]) == [], "no final of ours"
    pl = {"leagues": [], "cup_ids": {"ccup:FL_FUT": {"ko": 740}},
          "home_cups": [{"code": "FL_FUT", "legs": 2, "kind": "grand_final", "league": 9}]}
    tm = B.tmap_lines(pl, base, lines)
    assert tm[-1] == "tmapall" and len(tm) == len(WORLD_FINALS) + 1, tm
    assert "tmap 740 30 noleg0" in tm and "tmap 622 30" in tm and "tmap 628 31" in tm, tm
    two = B.two_legged_finals({}, base)
    assert {16, 84} <= two and not {4, 6, 10, 23, 31} & two, sorted(two)[:20]
    tm = B.tmap_lines({"leagues": []}, base, ["ccup 16 ko=16 groups=0 entry=1:1", "ccup 300 ko=300 groups=0 entry=1:1"])
    assert tm == ["tmap 300 30", "tmapall"], "16 is the game's (under TMAP_FIRST): " + repr(tm)
    assert B.tmap_lines({"leagues": []}, base, ["world x"]) == [], "no final: no lines, no tmapall"
    print("tmap_lines: 30 a cup, 31 a super cup, noleg0 for a two-legged final (the tables' legs mode: "
          "the AFC Champions League's 16, the Spanish play-off's 84 two legs, the Libertadores' 10 not), tmapall")
    lua_cases(lines)


def lua_cases(lines):
    """fl26swiss.lua's world_tmap on the same world file, in LuaJIT (or Lua 5.4) when lupa is there"""
    try:
        from lupa import luajit21 as lj
    except ImportError:
        try:
            from lupa import lua54 as lj
        except ImportError:
            print("fl26swiss.lua world_tmap: skipped (no lupa: pip install lupa to run it)")
            return
    src = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "sider", "experimental",
                            "fl26swiss.lua"), encoding="utf-8").read()
    blk = re.search(r"^local TMAP_CUP.*?(?=^-- `contorder)", src, re.S | re.M).group(0)
    lua = lj.LuaRuntime(unpack_returned_tuples=True)
    run = lua.execute(blk + "\nreturn world_tmap")
    d = tempfile.mkdtemp(prefix="fl26-tmap-")
    try:
        os.makedirs(os.path.join(d, "modules"))

        def tmap(text):
            with open(os.path.join(d, "modules", "fl26world.txt"), "w", encoding="utf-8") as f:
                f.write(text)
            out, derived = run(lua.table_from({"sider_dir": d + "\\"}))
            return [tuple(out[i][k] for k in (1, 2, 3)) for i in range(1, len(out) + 1)], derived
        got, n = tmap("\n".join(lines) + "\n")
        assert got == [(r, t, 0) for r, t in WORLD_FINALS] and n == len(WORLD_FINALS), got
        print("fl26swiss.lua: an old world's finals found in its lines, the same as the Build's")
        got, n = tmap("tmap 263 30 noleg0\ntmap 622 31\n" + "\n".join(lines) + "\n")
        assert got[:2] == [(263, 30, 1), (622, 31, 0)] and (622, 30, 0) not in got and n == len(WORLD_FINALS) - 1, got
        print("fl26swiss.lua: its tmap lines first, a final they name not again")
        got, n = tmap("tmap 263 30 noleg0\ntmapall\n" + "\n".join(lines) + "\n")
        assert got == [(263, 30, 1)] and n == 0, got
        print("fl26swiss.lua: tmapall -- the tmap lines only")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def place():
    """fl26cine's line before common\\cinematics.lua, out of Mod Studio's block"""
    lines = ['lua.module = "common\\stadiums.lua"', 'lua.module = "common\\cinematics.lua"',
             'lua.module = "common\\cinematicsB.lua"', B.OURS_HEAD, 'lua.module = "fl26swiss.lua"',
             'lua.module = "fl26cine.lua"', B.OURS_END]
    assert B.cine_place(lines)
    assert lines[1] == 'lua.module = "fl26cine.lua"' and lines[2] == 'lua.module = "common\\cinematics.lua"', lines
    assert not B.group_ours(lines) and lines[1] == 'lua.module = "fl26cine.lua"', "the block leaves it there"
    assert not B.cine_place(lines), "in place: nothing to move"
    no = ['lua.module = "fl26swiss.lua"', 'lua.module = "fl26cine.lua"']
    assert not B.cine_place(no) and no[1] == 'lua.module = "fl26cine.lua"', "no cinematics module: it stays"
    print("sider.ini: fl26cine before common\\cinematics.lua, the block leaves it")


if __name__ == "__main__":
    main(sys.argv[1])
