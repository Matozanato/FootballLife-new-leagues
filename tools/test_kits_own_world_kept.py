"""python tools/test_kits_own_world_kept.py

FL Testovi 24.11.2026 (rccfa9, FL27 1.2, GigaPack 1.0 zip, through the exe): FK IMT Novi Beograd
and FK Zemun given a kit of the player's own (p1 + p2 on the Kits page), then Build: no p3 came
in ("your kit had no p3" never in the log), and "1 kit folder(s) ... that no map line names any
more taken out". The recipe's kit folders are not on a player's PC (a world zip), so fill_kit
takes the world's p3 from the world's copy <world>\\<league>\\<club> -- and Build's prune had
taken that copy out just before: no map line names it once the club's line is the player's.
The world lost the club's kits for good, and the club wore the kit Build lent as its third.

Checked here through lbservers.write(..., redraw=True), as Build calls it:
  - a club with p1+p2 of the player's own gets the world's p3 (and g1) beside them, the log says so;
  - the world's copy of that club stays (a later Build, Export, the line taken back all need it);
  - a club the player did not touch keeps its line and folder;
  - a renamed club's old folder still goes (B452 is not undone);
  - with the old prune (no keep) the world's copy goes and no p3 comes: the test bites.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lbservers as S

WORLD, LEAGUE = "_FL26KeepOwn", "SuperLiga Srbije"
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def kit(d, tid, slots):
    for v in slots:
        os.makedirs(os.path.join(d, v))
        open(os.path.join(d, v, "u%d%s.ftex" % (tid, v)), "wb").write(b"kit")
        with open(os.path.join(d, v, "config.txt"), "w") as f:
            f.write("KitFile = u%d%s\n" % (tid, v))


def run(old_prune=False):
    tmp = tempfile.mkdtemp(prefix="keepown-")
    real = S.prune
    try:
        sider = os.path.join(tmp, "SiderAddons")
        kits = os.path.join(sider, "content", "kit-server")
        os.makedirs(kits)
        open(os.path.join(kits, "map.txt"), "w").close()
        srcs = []
        for tid, name in ((74793, "IMT"), (74800, "Zemun"), (74801, "Old Name")):
            d = os.path.join(tmp, "pack", name)
            kit(d, tid, ("p1", "p2", "p3", "g1"))
            srcs.append(d)

        def plan(third):
            return {"world": WORLD, "leagues": [{"name": LEAGUE, "teams": [74793, 74800, 74801],
                                                 "club_names": ["FK IMT Novi Beograd", "FK Zemun", third],
                                                 "kit_folders": list(srcs)}]}
        lg = os.path.join(kits, WORLD, LEAGUE)
        S.write(plan("Old Name"), sider, log=lambda *_: None, redraw=True)
        ok("the world built: each club's folder copied into the world",
           all(os.path.isfile(os.path.join(lg, c, "p3", "config.txt"))
               for c in ("FK IMT Novi Beograd", "FK Zemun", "Old Name")))
        # the world on a player's PC: the recipe's kit folders are not there (the zip's copies are)
        shutil.rmtree(os.path.join(tmp, "pack"))
        mine = os.path.join(kits, "_MyKits", "IMT")
        kit(mine, 74793, ("p1", "p2"))
        with open(os.path.join(kits, "map.txt"), "a", encoding="utf-8") as f:
            f.write('74793, "_MyKits\\IMT"\n')
        if old_prune:
            S.prune = lambda root, world, file="map.txt", log=print, keep=(): real(root, world, file, log)
        log = []
        S.write(plan("New Name"), sider, log=log.append, redraw=True)
        kept = os.path.isfile(os.path.join(lg, "FK IMT Novi Beograd", "p3", "config.txt"))
        got = sorted(n for n in os.listdir(mine) if n[:1] in "pg" and n[1:].isdigit())
        if old_prune:
            ok("old prune: the world's copy of the club goes and no p3 comes (the test bites)",
               not kept and got == ["p1", "p2"])
            return
        ok("the world's copy of the club with the player's kit stays", kept)
        ok("the player's kit gets the world's p3 and g1 beside his p1 and p2 (%s)" % got,
           got == ["g1", "p1", "p2", "p3"])
        ok("  ... in order.ini after his", open(os.path.join(mine, "order.ini")).read().split() == ["p1", "p2", "p3"])
        ok("  ... the log says so", any("your kit had no" in l and "_MyKits\\IMT" in l for l in log))
        text = open(os.path.join(kits, "map.txt"), encoding="utf-8").read()
        ok("the player's line stays the club's, no line of ours for it",
           '74793, "_MyKits\\IMT"' in text.splitlines() and
           not any(l.startswith("74793,") and S.TAG in l for l in text.splitlines()))
        ok("a club the player did not touch keeps its line and folder",
           os.path.isfile(os.path.join(lg, "FK Zemun", "p3", "config.txt"))
           and any(l.startswith("74800,") and "FK Zemun" in l for l in text.splitlines()))
        ok("a renamed club's old folder still goes (B452)", not os.path.exists(os.path.join(lg, "Old Name")))
    finally:
        S.prune = real
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    run()
    run(old_prune=True)
    print("all %d passed" % N)
