r"""python test_menukits_drawn.py -- B175 for the kits Mod Studio draws (Michele, GigaPack 1.0, 30.11.2026;
mato: "OBAVEZNO TO POPRAVITI"): a new club with a drawn kit wore the lent club's kit in the Master
League menus until its first match.

- mkkits.dressed_drawn: the definitions name the drawn kit's own files (u<id><var><suffix>), with its
  shirt colours; nothing is copied; a kit whose file has another name keeps the lent definition.
- mkkits.serve_in_world: the same for a world's definitions already written (a Switch on that drew the
  kits after the Build), in UniformParameter.bin and the team\<n>\ files, and fl26menukits.txt.
- leaguebuilder.drawn_kit_folders / menu_kits_drawn: which clubs, from the kit library.
- sider/experimental/fl26menukits.lua in LuaJIT (lupa, skipped without it): the game's ask for such a
  texture is answered with the file in the kit library; nothing else is.
"""
import json, os, struct, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkkits as K

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def donor(var):
    b = bytearray(120)
    b[4:7], b[7:10] = bytes((0x10, 0x61, 0x3a)), bytes((0x10, 0x61, 0x3a))
    for k, suf in enumerate(("", "_back", "_chest", "_leg", "_name")):
        b[40 + 16 * k:56 + 16 * k] = ("u0001%s%s" % (var, suf)).encode().ljust(16, b"\0")
    return bytes(b)


def names(blob):
    return [blob[40 + 16 * k:56 + 16 * k].rstrip(b"\0").decode() for k in range(5)]


def put(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "wb").write(data if isinstance(data, bytes) else data.encode())


def drawn_kit(folder, tid):
    """a folder as kitpics.make_kit writes it: p1 with numbers, g1 without, p2 whose texture has another name"""
    n = "u%dp1" % tid
    for f in (n, n + "_back", n + "_leg", n + "_name"):
        put(os.path.join(folder, "p1", f + ".ftex"), "tex " + f)
    put(os.path.join(folder, "p1", "config.txt"),
        "KitFile=%s\nChestNumbersFile=\nBackNumbersFile=%s_back\nLegNumbersFile=%s_leg\nNameFontFile=%s_name\n"
        "ShirtColor1=#c00000\nShirtColor2=#ffffff\n" % (n, n, n, n))
    put(os.path.join(folder, "g1", "u%dg1.ftex" % tid), "tex g1")
    put(os.path.join(folder, "g1", "config.txt"), "KitFile=u%dg1\nShirtColor1=#00ff00\n" % tid)
    put(os.path.join(folder, "p2", "other.ftex"), "tex other")
    put(os.path.join(folder, "p2", "config.txt"), "KitFile=other\nShirtColor1=#0000ff\n")
    put(os.path.join(folder, "kitmaker.txt"), "stamp\n")


LENT = {k: donor(v) for k, v in (("1st_realUni", "p1"), ("2nd_realUni", "p2"), ("3rd_realUni", "p3"),
                                  ("GK1st_realUni", "g1"))}


def test_mkkits(tmp):
    club = os.path.join(tmp, "lib", "W", "L", "Svay Rieng")
    drawn_kit(club, 71763)
    other = {k: donor("p9") for k in LENT}
    pairs = [((71763, "Svay Rieng"), (17, dict(LENT))), ((71764, "Other"), (18, dict(other)))]
    out, dressed = K.dressed_drawn(pairs, {71763: (club, "W\\L\\Svay Rieng")})
    d = dict((t, b) for (t, _), (_, b) in out)
    p1 = d[71763]["1st_realUni"]
    ok("1st names the drawn kit's own files: %s" % names(p1),
       names(p1) == ["u71763p1", "u71763p1_back", "u0001p1_chest", "u71763p1_leg", "u71763p1_name"])
    ok("its shirt colours", K.colours_of(p1)[:2] == [(0xc0, 0, 0), (255, 255, 255)])
    ok("goalkeeper: g1, numbers the lent ones", names(d[71763]["GK1st_realUni"])[:2] == ["u71763g1", "u0001g1_back"])
    ok("p2 whose file has another name keeps the lent definition", d[71763]["2nd_realUni"] == LENT["2nd_realUni"])
    ok("p3 the folder does not have keeps the lent definition", d[71763]["3rd_realUni"] == LENT["3rd_realUni"])
    ok("a club not drawn is not touched", d[71764] == other)
    ok("dressed: the club with its folder in the library", dressed == {71763: "W\\L\\Svay Rieng"})
    ok("nothing copied anywhere", sorted(os.listdir(os.path.join(club, "p1"))) ==
       sorted(["u71763p1.ftex", "u71763p1_back.ftex", "u71763p1_leg.ftex", "u71763p1_name.ftex", "config.txt"]))
    t = K.menu_kits_text({71763: "W\\L\\Svay Rieng", 5: "W/L/x"})
    mk = os.path.join(tmp, "m.txt")
    open(mk, "wb").write(t)
    ok("fl26menukits.txt reads back, folders with backslashes", K.read_menu_kits(mk) == {5: "W\\L\\x", 71763: "W\\L\\Svay Rieng"})
    ok("no LF-less or CR lines", b"\r" not in t and t.endswith(b"\n"))
    ok("a club whose drawn folder is gone is left as it was",
       K.dressed_drawn(pairs, {71763: (os.path.join(tmp, "gone"), "x")})[1] == {})

    # k050k 01.12.2026: Brisbane Roar 72291's drawn kit has files of the id it was drawn under (u71734p1)
    bris = os.path.join(tmp, "lib", "W", "A-League Men", "Brisbane Roar")
    drawn_kit(bris, 71734)
    out, dressed = K.dressed_drawn([((72291, "Brisbane Roar"), (17, dict(LENT)))],
                                   {72291: (bris, "W\\A-League Men\\Brisbane Roar")})
    db = dict((t, b) for (t, _), (_, b) in out)[72291]
    ok("files of another id: 1st still names u72291p1 (the id the game asks by): %s" % names(db["1st_realUni"]),
       names(db["1st_realUni"]) == ["u72291p1", "u72291p1_back", "u0001p1_chest", "u72291p1_leg", "u72291p1_name"])
    ok("... GK too, not the lent one", names(db["GK1st_realUni"])[0] == "u72291g1")
    ok("... fl26menukits.txt line gets the files' id", dressed == {72291: "W\\A-League Men\\Brisbane Roar\t71734"})
    t2 = K.menu_kits_text(dressed)
    ok("... written with the third column", t2.endswith(b"72291\tW\\A-League Men\\Brisbane Roar\t71734\n"))
    mixed = os.path.join(tmp, "lib", "W", "L", "Mixed")
    drawn_kit(mixed, 71734)
    put(os.path.join(mixed, "p1", "config.txt"),
        "KitFile=u71734p1\nBackNumbersFile=u71999p1_back\nShirtColor1=#c00000\n")
    put(os.path.join(mixed, "p1", "u71999p1_back.ftex"), "tex")
    out, dressed = K.dressed_drawn([((72291, "Mixed"), (17, dict(LENT)))], {72291: (mixed, "W\\L\\Mixed")})
    ok("files of two different ids: 1st keeps the lent definition",
       dict((t, b) for (t, _), (_, b) in out)[72291]["1st_realUni"] == LENT["1st_realUni"])

    # serve_in_world: definitions the Build wrote, dressed after the Switch on drew the kit
    world = os.path.join(tmp, "world")
    tdir = os.path.join(world, K.TEAM_DIR.replace("/", os.sep))
    num, stem = K.kit_key(71763)
    items = [("1_DEF_1st_realUni.bin", donor("p1"))] + [("%s%s.bin" % (stem, k), b) for k, b in LENT.items()]
    put(os.path.join(tdir, "UniformParameter.bin"), K.repack(items, []))
    one = os.path.join(tdir, str(num), "%s1st_realUni.bin" % stem)
    put(one, LENT["1st_realUni"])
    put(os.path.join(tdir, K.MENU_KITS), K.menu_kits_text({5: "W\\L\\x"}))
    got = K.serve_in_world(world, {71763: (club, "W\\L\\Svay Rieng")})
    ok("serve_in_world dresses the club", got == {71763: "W\\L\\Svay Rieng"})
    raw, es, _h = K.archive(os.path.join(tdir, "UniformParameter.bin"))
    arc = {n: raw[o:o + s] for n, o, s in es}
    ok("UniformParameter.bin: its 1st names the drawn files, the game's entry as it was",
       names(arc["%s1st_realUni.bin" % stem])[0] == "u71763p1" and arc["1_DEF_1st_realUni.bin"] == donor("p1")
       and len(es) == len(items))
    ok("the team folder's own definition too", names(open(one, "rb").read())[0] == "u71763p1")
    ok("fl26menukits.txt keeps the clubs it had and gets the new one",
       K.read_menu_kits(os.path.join(tdir, K.MENU_KITS)) == {5: "W\\L\\x", 71763: "W\\L\\Svay Rieng"})
    ok("a world without kits file: nothing", K.serve_in_world(os.path.join(tmp, "none"), {71763: (club, "x")}) == {})
    return club


def test_leaguebuilder(tmp, club):
    import leaguebuilder as LB, lbservers
    sider = os.path.join(tmp, "SiderAddons")
    lib = os.path.join(sider, "content", "kits")
    rel = lbservers.made_rel({"leagues": [{"name": "L", "club_names": ["Svay Rieng", "B", "C"]}]}, "W", "L", 0)
    import shutil
    shutil.copytree(club, lbservers.disk_path(lib, rel))
    put(os.path.join(lib, "map.txt"), '71763, "%s"\n71765, "Mine\\C"\n' % rel)
    drawn_kit(os.path.join(lib, "Mine", "C"), 71765)
    drawn_kit(lbservers.disk_path(lib, lbservers.made_rel(
        {"leagues": [{"name": "L", "club_names": ["Svay Rieng", "B", "C"]}]}, "W", "L", 2)), 71765)
    pl = {"world": "W", "leagues": [{"name": "L", "teams": [71763, 71764, 71765], "club_names": ["Svay Rieng", "B", "C"]}]}
    find, libs = LB.siderdir.find, lbservers.libs
    LB.siderdir.find = lambda g: sider
    lbservers.libs = lambda s: (os.path.join("content", "kits"), os.path.join("content", "scoreboards"))
    try:
        got = LB.drawn_kit_folders(pl, "game", {71763, 71764, 71765})
        ok("drawn_kit_folders: the club with a drawn kit in the library (%s)" % sorted(got),
           sorted(got) == [71763] and got[71763][1] == rel and os.path.isdir(got[71763][0]))
        ok("a club with no drawn folder and one whose line names a kit of yours are left out",
           71764 not in got and 71765 not in got)
        ok("only the clubs asked", LB.drawn_kit_folders(pl, "game", {71764}) == {})
        # k050k 01.12.2026: a drawn folder whose files carry the id the kit was drawn under
        old = lbservers.disk_path(lib, lbservers.made_rel(pl, "W", "L", 1))
        drawn_kit(old, 71200)
        ok("a drawn kit whose files carry another id is found too",
           71764 in LB.drawn_kit_folders(pl, "game", {71764}))
        shutil.rmtree(old)
        pl2 =json.loads(json.dumps(pl))
        pl2["leagues"][0]["kit_folders"] = ["C:\\real kit", None, None]
        ok("a club with a real kit of the recipe is B506's, not this", LB.drawn_kit_folders(pl2, "game", {71763}) == {})
        # menu_kits_drawn: after a Switch on that drew 71763's kit
        world = os.path.join(tmp, "world2")
        tdir = os.path.join(world, K.TEAM_DIR.replace("/", os.sep))
        num, stem = K.kit_key(71763)
        put(os.path.join(tdir, "UniformParameter.bin"), K.repack([("%s%s.bin" % (stem, k), b) for k, b in LENT.items()], []))
        logs = []
        lbservers.DRAWN_NOW.clear()
        ok("nothing drawn just now: nothing done", LB.menu_kits_drawn(pl, world, "game", logs.append) == 0)
        lbservers.DRAWN_NOW.update({71763, 71764})
        n = LB.menu_kits_drawn(pl, world, "game", logs.append)
        ok("drawn just now: dressed in the world (%s)" % logs, n == 1 and
           K.read_menu_kits(os.path.join(tdir, K.MENU_KITS)) == {71763: rel})
        ok("again: the club is in fl26menukits.txt already, nothing done",
           LB.menu_kits_drawn(pl, world, "game", logs.append) == 0)
    finally:
        LB.siderdir.find, lbservers.libs = find, libs
        lbservers.DRAWN_NOW.clear()
    return sider, rel


SETUP = r"""
LOG = {}
REG = {}
function log(s) LOG[#LOG + 1] = s end
"""


def test_lua(tmp, sider, rel):
    try:
        import lupa.luajit21 as engine
    except ImportError:
        print("lua part SKIPPED (no lupa with LuaJIT 2.1)")
        return
    src = os.path.join(os.path.dirname(HERE), "sider", "experimental", "fl26menukits.lua")
    put(os.path.join(sider, "modules", "fl26world.txt"), "# fl26world 1\nworld W\ngame fl27\n")
    put(os.path.join(sider, "livecpk", "W", K.TEAM_DIR.replace("/", os.sep), K.MENU_KITS),
        K.menu_kits_text({71763: rel}))
    lua = engine.LuaRuntime()
    lua.execute(SETUP)
    m = lua.eval("function(src) local f, e = loadstring(src, 'fl26menukits.lua'); if not f then error(e) end; return f() end")(
        open(src, encoding="utf-8").read())
    ctx = lua.eval("function(dir) return { sider_dir = dir, register = function(ev, f) REG[ev] = f end } end")(sider + "\\")
    m.init(ctx)
    reg = lua.globals().REG
    ok("registers make_key and get_filepath", reg["livecpk_make_key"] is not None and reg["livecpk_get_filepath"] is not None)
    base = "Asset\\model\\character\\uniform\\texture\\#windx11\\"
    k = m.make_key(ctx, base + "u71763p1_back.ftex")
    want = os.path.join(sider, "content", "kits", rel, "p1", "u71763p1_back.ftex")
    ok("the drawn kit's texture is answered with its file in the kit library (%s)" % k,
       k is not None and os.path.normcase(os.path.abspath(k)) == os.path.normcase(os.path.abspath(want)))
    ok("get_filepath gives that file", m.get_filepath(ctx, base + "u71763p1_back.ftex", k) == k)
    ok("g1 too", m.make_key(ctx, base + "u71763g1.ftex") is not None)
    ok("a texture of a club not listed: not ours", m.make_key(ctx, base + "u0001p1.ftex") is None)
    ok("a texture the folder does not have: left to the game, logged",
       m.make_key(ctx, base + "u71763p1_srm.ftex") is None
       and any("u71763p1_srm.ftex" in str(x) for x in lua.globals().LOG.values()))
    ok("another file of the game: not ours", m.make_key(ctx, "common\\etc\\pesdb\\Team.bin") is None)
    ok("get_filepath without our key: nil", m.get_filepath(ctx, "x", None) is None
       and m.get_filepath(ctx, "x", "C:\\other") is None)
    # a club whose files carry the id its kit was drawn under (third column)
    brel = "W\\A-League Men\\Brisbane Roar"
    drawn_kit(os.path.join(sider, "content", "kits", brel), 71734)
    put(os.path.join(sider, "livecpk", "W", K.TEAM_DIR.replace("/", os.sep), K.MENU_KITS),
        K.menu_kits_text({71763: rel, 72291: brel + "\t71734"}))
    m.init(ctx)
    k = m.make_key(ctx, base + "u72291g1.ftex")
    want = os.path.join(sider, "content", "kits", brel, "g1", "u71734g1.ftex")
    ok("files of another id: u72291g1 is answered with u71734g1 (%s)" % k,
       k is not None and os.path.normcase(os.path.abspath(k)) == os.path.normcase(os.path.abspath(want)))
    ok("... and u72291p1_back with u71734p1_back", m.make_key(ctx, base + "u72291p1_back.ftex") is not None)
    ok("... the other club as before", m.make_key(ctx, base + "u71763p1.ftex") is not None)
    # a world that names no drawn kit: nothing registered
    os.remove(os.path.join(sider, "livecpk", "W", K.TEAM_DIR.replace("/", os.sep), K.MENU_KITS))
    lua.execute("REG = {}")
    m.init(ctx)
    ok("no fl26menukits.txt: nothing registered", lua.eval("next(REG) == nil"))


def main():
    with tempfile.TemporaryDirectory() as tmp:
        club = test_mkkits(tmp)
        sider, rel = test_leaguebuilder(tmp, club)
        test_lua(tmp, sider, rel)
    print("1..%d" % N)


if __name__ == "__main__":
    main()
