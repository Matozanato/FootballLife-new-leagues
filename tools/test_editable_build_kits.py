"""python tools/test_editable_build_kits.py

Bug 21.11.2026 (FL 2027, GigaPack 1.0 from Install mods, Mod Studio 0.4.0): My world > Make it
editable, a league added, Build and install -- the clubs with real Kit Server kits wore the kits
Build lends (Leicester City in Real Sociedad's), the clubs with drawn kits were right, and a
reinstall of the GigaPack made it right again.

A real kit of a world from a zip has its source on the PC that built the world (the plan says
"source/d066/Leicester City"), so its only copy is the one under <world> in the kit library.
lbservers.write skipped every such club whose copy was not at <world>\\<league>\\<club>
("no folder, skipped"), its line went out of map.txt, and the Build's prune (B452) took out the
copy left under another name: the kit was gone till the zip went in again. Now the copy is looked
for first -- a folder of the club's name under <world> that no club of the plan has, then the
world's backups (Make it editable keeps one) -- and put at its place.

Offline: a temporary game folder, no game. The world goes in as Install mods leaves it (folders
and lines in content\\kits, the install's header line, the .modstudio mark), Make it editable is
modstudio.worlds.make_editable, the Build's Switch on is lbservers.write(redraw=True).
"""
import json, os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lbservers as S

N = 0
W = "_FL26EditKits"
HEADER = "# ---- added by FL26 Mod Studio: GigaPack-1.0 ----"
REAL = {"EFL League One": ["Leicester City", "Bolton Wanderers", "Wigan Athletic"],
        "Serie B": ["Palermo", "Sampdoria"]}
DRAWN = {"A-League Men": ["Adelaide United", "Brisbane Roar"]}


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def put(path, text=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def plan():
    """the world's plan as the zip has it: real kits' folders on the PC that built it"""
    pl, tid = {"world": W, "leagues": []}, 71000
    for i, (lg, names) in enumerate(sorted(REAL.items()) + sorted(DRAWN.items())):
        real = lg in REAL
        pl["leagues"].append({"name": lg, "rid": 300 + i, "teams": list(range(tid, tid + len(names))),
                              "club_names": list(names),
                              "kit_folders": ["source/d%03d/%s" % (i, n) for n in names] if real else [],
                              "club_kits": [] if real else ["red and white stripes"] * len(names)})
        tid += 100
    return pl


def installed(tmp):
    """a FL 2027-like game with the world in it as Install mods leaves it"""
    g = os.path.join(tmp, "game")
    sd = os.path.join(g, "SiderAddons")
    put(os.path.join(sd, "sider.ini"), '[sider]\ncpk.root = ".\\livecpk\\%s"\n\tlua.module = "common\\kits.lua"\n' % W)
    put(os.path.join(sd, "modules", "common", "kits.lua"), 'local kroot = ".\\\\content\\\\kits\\\\"\n')
    lib = os.path.join(sd, S.SPFL_KITS)
    put(os.path.join(lib, "map_comp.txt"))
    pl = plan()
    root = os.path.join(sd, "livecpk", W)
    put(os.path.join(root, ".modstudio"), "GigaPack-1.0")
    put(os.path.join(root, "fl26world.txt"), "world\n")
    lines = ["# SP Football life", "# teams map", "", HEADER]
    for p in pl["leagues"]:
        for k, (tid, n) in enumerate(zip(p["teams"], p["club_names"])):
            rel = "%s\\%s\\%s" % (W, S.safe(p["name"]), S.safe(n))
            put(os.path.join(lib, rel, "p1", "config.txt"), "ShirtColor1=#FF0000\n")
            put(os.path.join(lib, rel, "p1", "u0p1.ftex"), "the kit of " + n)
            if p["kit_folders"]:
                put(os.path.join(lib, rel, S.COPIED), "p1/config.txt\t21\t1\np1/u0p1.ftex\t%d\t1\n" % len("the kit of " + n))
                lines.append('%d, "%s"   %s %s/%d' % (tid, rel, S.TAG, p["name"], k))
            else:
                put(os.path.join(lib, rel, "kitmaker.txt"), "zip stamp")
                lines.append('%d, "%s"   %s %s/%d made' % (tid, rel, S.TAG, p["name"], k))
            put(os.path.join(root, "common", "render", "symbol", "flag", "e_%06d_r_ll.png" % tid))
    put(os.path.join(lib, "map.txt"), "\n".join(lines) + "\n")
    with open(os.path.join(root, "leaguebuilder-plan.json"), "w", encoding="utf-8") as f:
        json.dump(pl, f)
    return g, sd, lib, root, pl


def with_league(pl):
    """the plan of the Build after Make it editable: the same clubs and ids, a league added"""
    new = json.loads(json.dumps(pl))
    new["leagues"].append({"name": "Premijer liga BiH", "rid": 399, "teams": [71900, 71901],
                           "club_names": ["Zeljeznicar", "Sarajevo"], "kit_folders": [],
                           "club_kits": ["blue", "maroon"]})
    return new


def real_lines(lib):
    return {l.split(",")[0]: l for l in read(os.path.join(lib, "map.txt")).splitlines()
            if S.TAG in l and not l.rstrip().endswith(" made") and not l.lstrip().startswith("#")}


def check_all_real(lib, pl, what):
    want = {str(t): "%s\\%s\\%s" % (W, S.safe(p["name"]), S.safe(n))
            for p in pl["leagues"] if p["kit_folders"] for t, n in zip(p["teams"], p["club_names"])}
    have = real_lines(lib)
    ok("%s: every real kit keeps its line (%d)" % (what, len(want)),
       set(have) == set(want) and all('"%s"' % want[t] in have[t] for t in want))
    ok("%s: every real kit's folder is there, the club's own kit" % what,
       all(read(os.path.join(lib, r, "p1", "u0p1.ftex")) == "the kit of " + r.rsplit("\\", 1)[1]
           for r in want.values()))


def no_stray(sd, lib):
    """nothing outside <world>, no world folder inside a world folder, nothing in kit-server"""
    top = sorted(n for n in os.listdir(lib) if os.path.isdir(os.path.join(lib, n)))
    nested = [dp for dp, dn, fn in os.walk(os.path.join(lib, W)) if W.lower() in [d.lower() for d in dn]]
    ok("no stray folder: content\\kits holds the world's folder only, nothing nested, no kit-server",
       top == [W] and not nested and not os.path.isdir(os.path.join(sd, S.KITS)))


def main():
    from modstudio import worlds as WL
    from modstudio.game import Game
    tmp = tempfile.mkdtemp(prefix="fl26_editkits_")
    os.environ["APPDATA"] = os.path.join(tmp, "appdata")
    try:
        # ---- the plain way: installed, made editable, a league added, Build ----
        g, sd, lib, root, pl = installed(os.path.join(tmp, "a"))
        ok("the game reads content\\kits", S.libs(sd)[0] == S.SPFL_KITS)
        S.write(pl, sd, log=lambda *_: None, root=root)                  # Install's Switch on
        check_all_real(lib, pl, "after Install")
        WL.make_editable(Game(g), W)
        ok("Make it editable: the world is editable and has its backup",
           WL.edited_world(Game(g), W) and os.path.isdir(os.path.join(WL.worlds_home(sd), W)))
        new = with_league(pl)
        put(os.path.join(root, "common", "render", "symbol", "flag", "e_071900_r_ll.png"))
        put(os.path.join(root, "common", "render", "symbol", "flag", "e_071901_r_ll.png"))
        said = []
        S.write(new, sd, log=said.append, root=root, redraw=True)        # the Build's Switch on
        S.write(new, sd, log=said.append, root=root)                     # and the window's after it
        check_all_real(lib, new, "editable Build with a league added")
        ok("the added league's clubs get kits drawn", all(S.is_kit_folder(os.path.join(lib, W, "Premijer liga BiH", n))
                                                         for n in ("Zeljeznicar", "Sarajevo")))
        ok("nothing skipped", not any("skipped" in l for l in said))
        ok("the install's header line stays", HEADER in read(os.path.join(lib, "map.txt")))
        no_stray(sd, lib)

        # ---- a real kit's copy gone from the library (an earlier Build took it out) ----
        g, sd, lib, root, pl = installed(os.path.join(tmp, "b"))
        S.write(pl, sd, log=lambda *_: None, root=root)
        WL.make_editable(Game(g), W)
        gone = "%s\\EFL League One\\Leicester City" % W
        shutil.rmtree(os.path.join(lib, gone))
        said = []
        S.write(with_league(pl), sd, log=said.append, root=root, redraw=True)
        check_all_real(lib, pl, "copy gone, Make it editable's backup there")
        ok("the log says where it came from", any(gone in l and "copied from" in l for l in said)
           and not any("skipped" in l for l in said))
        no_stray(sd, lib)

        # ---- the map's lines gone (a kit pack's update put its own map.txt back) and a league
        # renamed in the editable world: the copies sit under the old name ----
        g, sd, lib, root, pl = installed(os.path.join(tmp, "c"))
        S.write(pl, sd, log=lambda *_: None, root=root)
        WL.make_editable(Game(g), W)
        shutil.rmtree(WL.worlds_home(sd))               # no backup to fall back on
        put(os.path.join(lib, "map.txt"), "# SP Football life\n# teams map\n\n")
        new = with_league(pl)
        for p in new["leagues"]:
            if p["name"] == "Serie B":
                p["name"] = "Serie BKT"
        said = []
        S.write(new, sd, log=said.append, root=root, redraw=True)
        check_all_real(lib, new, "lines gone, league renamed")
        ok("the copies under the old league's name are moved, not left for prune",
           not os.path.exists(os.path.join(lib, W, "Serie B")) and any("moved from" in l for l in said))
        no_stray(sd, lib)

        # ---- two clubs of one name under the world: neither is taken for the other ----
        g, sd, lib, root, pl = installed(os.path.join(tmp, "d"))
        S.write(pl, sd, log=lambda *_: None, root=root)
        shutil.copytree(os.path.join(lib, W, "Serie B", "Palermo"), os.path.join(lib, W, "Old A", "Palermo"))
        shutil.copytree(os.path.join(lib, W, "Serie B", "Palermo"), os.path.join(lib, W, "Old B", "Palermo"))
        shutil.rmtree(os.path.join(lib, W, "Serie B", "Palermo"))
        said = []
        S.write(pl, sd, log=said.append, root=root)
        ok("a club whose name two folders have is skipped, as before (which one is its own is not known)",
           any("Serie B/0" in l and "skipped" in l for l in said))
        ok("and the folder of a club of the plan is never taken for another club",
           read(os.path.join(lib, W, "Serie B", "Sampdoria", "p1", "u0p1.ftex")) == "the kit of Sampdoria")
        ok("lbservers looks for the backups where modstudio.worlds keeps them",
           os.path.normcase(os.path.join(sd, getattr(S, "WORLD_BACKUPS", "?"))) == os.path.normcase(WL.worlds_home(sd)))

        # ---- cicciopoli 29.11.2026 (GigaPack 1.0 made editable, 0.4.1): all 600 real kits gone
        # after a Build. The copies were gone from content\kits and every backup that had them was
        # pruned by the Builds' own "built" backups (3 kept). Make it editable's backup stays now ----
        g, sd, lib, root, pl = installed(os.path.join(tmp, "e"))
        S.write(pl, sd, log=lambda *_: None, root=root)
        WL.make_editable(Game(g), W)
        for lg, names in REAL.items():                 # an earlier Build took the copies out
            for n in names:
                shutil.rmtree(os.path.join(lib, W, lg, n))
        for _i in range(3):                            # three Builds, each with its backup
            WL.backup(Game(g), W, "built")
        home = os.path.join(WL.worlds_home(sd), W)
        kinds = sorted(json.load(open(os.path.join(home, d, "world.json"), encoding="utf-8"))["kind"]
                       for d in os.listdir(home))
        ok("three Builds' backups later Make it editable's is still there (%s)" % ", ".join(kinds),
           kinds == ["built", "built", "built", "edited"])
        new = with_league(pl)
        for t in (71900, 71901):
            put(os.path.join(root, "common", "render", "symbol", "flag", "e_%06d_r_ll.png" % t))
        said = []
        S.write(new, sd, log=said.append, root=root, redraw=True)
        check_all_real(lib, new, "copies gone, three Builds since Make it editable")
        ok("no warning when every real kit was found", not any(l.startswith("WARNING:") for l in said))
        WL.backup(Game(g), W, "built")
        WL.backup(Game(g), W, "edited")                # made editable again: the newer one stays
        WL.backup(Game(g), W, "built")
        kinds = sorted(json.load(open(os.path.join(home, d, "world.json"), encoding="utf-8"))["kind"]
                       for d in os.listdir(home))
        ok("of two Make it editable backups the newer stays, three others beside it (%s)" % ", ".join(kinds),
           kinds == ["built", "built", "built", "edited"])

        # ---- a real kit found nowhere: a WARNING at the end, with the count and the clubs ----
        g, sd, lib, root, pl = installed(os.path.join(tmp, "f"))
        S.write(pl, sd, log=lambda *_: None, root=root)
        WL.make_editable(Game(g), W)
        shutil.rmtree(WL.worlds_home(sd))
        for lg, names in REAL.items():
            for n in names:
                shutil.rmtree(os.path.join(lib, W, lg, n))
        said = []
        S.write(pl, sd, log=said.append, root=root, redraw=True)
        ok("the last line is a WARNING with the count and the first clubs",
           said and said[-1].startswith("WARNING: 5 real kit(s) were not found and were left out: ")
           and "EFL League One/Leicester City" in said[-1] and " ..." not in said[-1]
           and os.path.join(lib, W) in said[-1])
        from modstudio import i18n
        for code in ("hr", "es", "fr", "pt"):
            i18n.set_language(code)
            t = i18n.tr(said[-1]) if hasattr(i18n, "tr") else said[-1]
            ok("the WARNING is translated (%s)" % code, t != said[-1] and "5" in t and os.path.join(lib, W) in t)
        i18n.set_language("en")

        # ---- the Build's prune never takes out the copy of a club with a real kit of the plan,
        # even in a Build that leaves its line out (here: the club has no team id this time) ----
        g, sd, lib, root, pl = installed(os.path.join(tmp, "g"))
        S.write(pl, sd, log=lambda *_: None, root=root)
        new = json.loads(json.dumps(pl))
        lg1 = [p for p in new["leagues"] if p["name"] == "Serie B"][0]
        lg1["teams"][0] = None                         # Palermo: no line this Build
        S.write(new, sd, log=lambda *_: None, root=root, redraw=True)
        ok("prune keeps the copy of a club with kit_folders that got no line",
           S.is_kit_folder(os.path.join(lib, W, "Serie B", "Palermo"))
           and not any('"%s\\Serie B\\Palermo"' % W in l for l in read(os.path.join(lib, "map.txt")).splitlines()))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d cases passed" % N)


if __name__ == "__main__":
    main()
