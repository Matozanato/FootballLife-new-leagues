"""python tools/test_kits_other_lib.py

Bug 21.11.2026 (a GigaPack 1.0 player, FL 2027 in Program Files): sider.log's common\\kits.lua
mapped 3894 of the zip's 4494 kit lines -- the 600 real kits gone, every kit Mod Studio drew
there -- and his content\\kits\\map.txt was the game's header and the drawn kits' lines only, no
"added by FL26 Mod Studio" line of an install. That is the shape lbservers.write leaves when the
world's kit folders are in content\\kit-server (the zip's SiderAddons unpacked into the game) while
the game reads SPFL's content\\kits: a package kit with no folder in the library read was
skipped, a made kit drawn again, and the zip's lines in the other map taken out (B129).
Now Switch on moves the world's folders from the other library into the one read.

Bug 2 (21.11.2026): clubs in no league (recipe "others", Honduras Others) got no Kit Server kit
of their own: others_plan dropped kit_folders and lbservers.wanted read leagues only.

Offline: a temporary Sider folder, no game.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lbservers as S

N = 0
W = "_FL26KitTest"


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def put(path, text=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def lines(path):
    with open(path, encoding="utf-8-sig") as f:
        return f.read().splitlines()


def game(d):
    """a FL 2027-like SiderAddons: SPFL's common\\kits.lua live, reading content\\kits"""
    put(os.path.join(d, "sider.ini"), '[sider]\n\tlua.module = "common\\kits.lua"\n')
    put(os.path.join(d, "modules", "common", "kits.lua"), 'local kroot = ".\\\\content\\\\kits\\\\"\n')
    put(os.path.join(d, S.SPFL_KITS, "map.txt"), "# SP Football life\n# teams map\n\n# end of map\n")
    put(os.path.join(d, S.SPFL_KITS, "map_comp.txt"))
    return d


def kit(lib, rel, note):
    """a kit folder as the zip brings it: p1 with its config, and Mod Studio's note"""
    put(os.path.join(lib, rel, "p1", "config.txt"), "x")
    put(os.path.join(lib, rel, "p1", "u1p1.ftex"), "kit")
    put(os.path.join(lib, rel, note), "stamp" if note == "kitmaker.txt" else "p1/config.txt\t1\t1\n")


def world(d):
    """the world folder Install put in livecpk: its mark and a crest for each new club"""
    root = os.path.join(d, "livecpk", W)
    put(os.path.join(root, ".modstudio"), "GigaPack")
    for tid in (801, 802, 901, 902):
        put(os.path.join(root, "common", "render", "symbol", "flag", "e_%06d_r_ll.png" % tid))
    return root


def main():
    tmp = tempfile.mkdtemp(prefix="fl26_kitlib_")
    try:
        # ---- bug 1: the zip's kit-server unpacked by hand, SPFL's content\kits read ----
        g = game(os.path.join(tmp, "g1"))
        root = world(g)
        ks = os.path.join(g, S.KITS)
        real, made = W + "\\L\\Real", W + "\\L\\Made"
        kit(ks, real, S.COPIED)
        kit(ks, made, "kitmaker.txt")
        put(os.path.join(ks, "map.txt"),
            '801, "%s"   %s L/0\n802, "%s"   %s L/1 made\n' % (real, S.TAG, made, S.TAG))
        pl = {"world": W, "leagues": [{"name": "L", "teams": [801, 802], "club_names": ["Real", "Made"],
                                       "kit_folders": ["source/d999/Real", ""]}]}
        ok("the game reads content\\kits", S.libs(g)[0] == S.SPFL_KITS)
        said = []
        S.write(pl, g, log=said.append, root=root)
        km = lines(os.path.join(g, S.SPFL_KITS, "map.txt"))
        ok("the real kit's line is there (it was dropped: 'no folder, skipped')",
           any(l.startswith('801, "%s"' % real) for l in km) and not any("skipped" in l for l in said))
        ok("the made kit's line is there", any(l.startswith('802, "%s"' % made) for l in km))
        ok("both folders moved into content\\kits, out of kit-server",
           S.is_kit_folder(os.path.join(g, S.SPFL_KITS, real)) and S.is_kit_folder(os.path.join(g, S.SPFL_KITS, made))
           and not os.path.exists(os.path.join(ks, real)) and not os.path.exists(os.path.join(ks, made)))
        ok("the made kit is the zip's, not drawn again",
           open(os.path.join(g, S.SPFL_KITS, made, "kitmaker.txt")).read() == "stamp"
           and open(os.path.join(g, S.SPFL_KITS, made, "p1", "u1p1.ftex")).read() == "kit")
        ok("the log says what was moved", any("moved into" in l and "2 folder" in l for l in said))
        ok("the game's header stays", km[:2] == ["# SP Football life", "# teams map"])
        km2 = list(km)
        said = []
        S.write(pl, g, log=said.append, root=root)
        ok("a second Switch on changes nothing", lines(os.path.join(g, S.SPFL_KITS, "map.txt")) == km2
           and not any("moved into" in l for l in said))

        # a folder of the library read is never replaced by the other one's
        g = game(os.path.join(tmp, "g2"))
        root = world(g)
        kit(os.path.join(g, S.SPFL_KITS), real, S.COPIED)
        put(os.path.join(g, S.SPFL_KITS, real, "p1", "u1p1.ftex"), "the one the game reads")
        kit(os.path.join(g, S.KITS), real, S.COPIED)
        S.write(pl, g, log=lambda *_: None, root=root)
        ok("a folder already in the library read stays as it is, the other one is not moved",
           open(os.path.join(g, S.SPFL_KITS, real, "p1", "u1p1.ftex")).read() == "the one the game reads"
           and os.path.isdir(os.path.join(g, S.KITS, real)))
        ok("_adopt only moves into an empty place", S._adopt(g, S.SPFL_KITS, real, "kits") is False)
        ok("_adopt leaves a folder that is no kit", (put(os.path.join(g, S.KITS, W, "L", "Empty", "x.txt")) or True)
           and S._adopt(g, S.SPFL_KITS, W + "\\L\\Empty", "kits") is False)

        # ---- bug 2: Kit Server kits of clubs in no league ----
        g = game(os.path.join(tmp, "g3"))
        root = world(g)
        src = os.path.join(tmp, "package", "Olimpia")
        put(os.path.join(src, "p1", "config.txt"), "x")
        put(os.path.join(src, "p1", "u9p1.ftex"), "olimpia")
        po = {"world": W, "leagues": [],
              "others": [{"name": "Honduras Others", "others": 6, "teams": [901, 902],
                          "club_names": ["Olimpia", "Motagua"], "kit_folders": [src, ""]}]}
        kits, boards = S.wanted(po)
        ok("wanted: a club in no league with a kit folder", kits == [(901, "Honduras Others/0", src)] and boards == [])
        ok("to_make: no kit drawn for it, one for its club without a folder",
           [m[0] for m in S.to_make(po, root)] == [902])
        S.write(po, g, log=lambda *_: None, root=root)
        km = lines(os.path.join(g, S.SPFL_KITS, "map.txt"))
        rel = W + "\\Honduras Others\\Olimpia"
        ok("its folder is copied into the library and its line written",
           any(l.startswith('901, "%s"' % rel) and l.endswith("Honduras Others/0") for l in km)
           and open(os.path.join(g, S.SPFL_KITS, rel, "p1", "u9p1.ftex")).read() == "olimpia")
        recipe = {"leagues": [{"name": "Honduras Others", "others": "latam"}]}
        built = {"leagues": [], "others": [{"name": "Honduras Others", "teams": [901, 902]}]}
        nk, _nb = S.collect(recipe, built, g)
        ok("collect fills a group in no league from the map as a league",
           nk == 1 and recipe["leagues"][0]["kit_folders"] == [os.path.join(g, S.SPFL_KITS, rel), ""])

        import leaguebuilder as B
        cty = {501: ("", {"HONDURAS"})}
        p = B.others_plan([{"name": "Honduras Others", "others": "latam", "country": "Honduras", "clubs": 2,
                            "club_names": ["Olimpia", "Motagua"], "kit_folders": [src, ""]}], None, cty)[0]
        ok("others_plan keeps the group's kit folders", p["kit_folders"] == [src, ""])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d cases passed" % N)


if __name__ == "__main__":
    main()
