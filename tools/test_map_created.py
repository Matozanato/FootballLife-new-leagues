r"""python tools/test_map_created.py

coutinholovecatss 22.11.2026 (FL27, GigaPack): his content\kits\map.txt had only our lines left,
his own were gone. When a world zip went in where no map.txt was yet, Install copied the zip's
map whole and filed it under the record's "created" files; Remove the mod, and the Update of the
same world (replace_world), deleted every "created" file -- the whole map, with the lines he had
written into it since.

Now the zip's lines go into a missing map as into any other: under our marker, in map_added, and
only they come out again. A record made before (the map in "created") is undone carefully: the map
is deleted only when it is still byte for byte what that install put there; otherwise it stays,
less the lines that point into the record's world, and a copy goes to the restore points.

Offline: temporary Sider folders, no game, no window.
"""
import json, os, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modstudio import installer as I
from modstudio import backups as BK
from modstudio.siderini import SiderIni
import test_world_share as T

WORLD = T.WORLD
N = 0
MINE = '73000, "Mine\\My Club"'


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def lines(p):
    with open(p, encoding="utf-8-sig") as f:
        return [l for l in f.read().splitlines() if l.strip()]


def world_zip(a, out, clubs):
    mp = os.path.join(a, "content", "kit-server", "map.txt")
    T.put(mp, "".join('%d, "%s\\L One\\%s"   %s L One/%d made\n' % (tid, WORLD, name, I.OUR_LINE, i)
                      for i, (tid, name) in enumerate(clubs)))
    for tid, name in clubs:
        T.put(os.path.join(a, "content", "kit-server", WORLD, "L One", name, "p1", "u0001p1.ftex"), "kit")
    I.export_world(a, WORLD, out)


def ours(p):
    return [l for l in lines(p) if WORLD in l]


def snapshots(sd, rel):
    return [r for r in BK.load(sd) if os.path.normcase(r.get("file", "")) == os.path.normcase(rel)]


def main():
    tmp = tempfile.mkdtemp(prefix="fl26_mapcreated_")
    try:
        a = T.sider(os.path.join(tmp, "a"))
        T.put(os.path.join(a, "livecpk", WORLD, I.WORLD_FILE), T.TEXT)
        T.put(os.path.join(a, "livecpk", WORLD, ".modstudio"), "x")
        z1, z2 = os.path.join(tmp, "v1.zip"), os.path.join(tmp, "v2.zip")
        world_zip(a, z1, [(72001, "Club A"), (72002, "Club B")])
        world_zip(a, z2, [(72001, "Club A"), (72002, "Club B"), (72003, "Club C")])

        # 1. no map.txt yet: the zip's lines go in under our marker, the file is not "created"
        b = T.sider(os.path.join(tmp, "b"))
        g = T.Game(b)
        mp = os.path.join(b, "content", "kit-server", "map.txt")
        rel = os.path.relpath(mp, b)
        ok("no map.txt before the install", not os.path.exists(mp))
        rec, ini = T.install(b, z1)
        ok("the install made the map with the world's lines", len(ours(mp)) == 2)
        ok("the map is not one of the record's created files",
           os.path.normcase(rel) not in {os.path.normcase(r) for r in rec["created"]})
        ok("its lines are the record's map lines", len([l for l in rec["map_added"].get(rel, []) if WORLD in l]) == 2)
        ok("under our marker", any(l.startswith("# ---- added by FL26 Mod Studio:") for l in lines(mp)))

        # the player writes a line of his own into it, then the Update
        with open(mp, "a", encoding="utf-8") as f:
            f.write(MINE + "\n")
        ini = SiderIni.load(os.path.join(b, "sider.ini"))
        relinked, log = {}, []
        notes = I.replace_world(g, ini, WORLD, log=log.append, relinked=relinked)
        ok("the Update took the older version out without a problem", not notes)
        ok("the map is still there after the older version went out, with the player's line",
           os.path.exists(mp) and MINE in lines(mp))
        ok("and none of the older version's lines", not ours(mp))
        work = tempfile.mkdtemp(prefix="mc_", dir=tmp)
        parts = I.detect(I.unpack(z2, work), "mod")
        rec2 = I.Installer(g, ini, "v2", log=log.append, replace_lines=True, keep_lines=relinked).run(parts)
        ini.save(backup=False)
        ok("after the Update: the new version's lines and the player's", len(ours(mp)) == 3 and MINE in lines(mp))
        I.uninstall(g, ini, rec2)
        ok("Remove the mod: the player's line stays, ours go", lines(mp) == [MINE])

        # 2. a record of before (the map filed under "created"), the player wrote into the map
        c = T.sider(os.path.join(tmp, "c"))
        gc = T.Game(c)
        mc = os.path.join(c, "content", "kit-server", "map.txt")
        relc = os.path.relpath(mc, c)
        rec, ini = T.install(c, z1)
        rec["created"].append(relc)
        rec["map_added"].pop(relc, None)
        rec.pop("stamps", None)                       # an install before 16.11. had none
        with open(mc, "a", encoding="utf-8") as f:
            f.write(MINE + "\n")
        log = []
        I.uninstall(gc, ini, rec, log=log.append)
        ok("old record, map changed since: the map is kept", os.path.exists(mc))
        ok("... with the player's line, without the world's", MINE in lines(mc) and not ours(mc))
        ok("... a copy of it went to the restore points first", snapshots(c, relc))
        ok("... and the log says so", any("changed since it went in, kept" in l for l in log))

        # 3. a record of before, the map still what the install put there: deleted, as before
        d = T.sider(os.path.join(tmp, "d"))
        gd = T.Game(d)
        md = os.path.join(d, "content", "kit-server", "map.txt")
        reld = os.path.relpath(md, d)
        rec, ini = T.install(d, z1)
        rec["map_added"].pop(reld, None)
        rec["created"].append(reld)
        st = os.stat(md)
        stamps = [""] * (len(rec["created"]) - 1) + ["%d %d -" % (st.st_size, st.st_mtime_ns)]
        sp = os.path.join(BK.home(d), I.STAMPS, "legacy.json")
        os.makedirs(os.path.dirname(sp), exist_ok=True)
        with open(sp, "w", encoding="utf-8") as f:
            json.dump(stamps, f)
        rec["stamps"] = "legacy.json"
        I.uninstall(gd, ini, rec)
        ok("old record, map untouched since: it goes, as the install made it", not os.path.exists(md))
        ok("... and a copy of it is in the restore points", snapshots(d, reld))

        ok("shared_map: the kit map", I.shared_map(r"content\kits\map.txt"))
        ok("shared_map: the scoreboards' map", I.shared_map(r"content\scoreboard-server\map_competitions.txt"))
        ok("shared_map: not a map inside a world's folder", not I.shared_map(r"livecpk\%s\map.txt" % WORLD))
        ok("shared_map: not another file", not I.shared_map(r"content\kits\Club\p1.ftex"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("all %d passed" % N)


if __name__ == "__main__":
    main()
