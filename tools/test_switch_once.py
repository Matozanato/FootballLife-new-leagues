r"""python tools/test_switch_once.py -- B-perf 30.11.2026: Build and install switched the world on twice, the
Build's own Switch on (redraw: it draws the kits) and the window's right after it, which read the 286 MB plan
again to write the same kit, scoreboard and stadium maps (~10 s for the GigaPack). The Build's Switch on
leaves a record (leaguebuilder.SWITCHED) of what it left; the next Switch on without redraw does not write
the maps again only when

  - the record is there, of this code (B244: code_stamp), at most SWITCHED_FOR seconds old,
  - nothing it reads or writes changed since: the plan (size, time), the stadium picks, sider.ini, every map
    file of the content libraries, whether the world came ready (.modstudio);

and it is taken once: a third Switch on does all its work. The record and the kit files' record
(leaguebuilder-kits.json, mkkits.KITS_MANIFEST) are this PC's, never carried into the next world (keep_added) or a zip (Export).
That the maps the Build leaves are the ones a full second Switch on writes is shown on the GigaPack made
editable by the Build page's runs, the game folder hashed after each (see the commit).
No game: a fake Sider folder in a temp folder."""
import json, os, shutil, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B
import siderdir
from modstudio import installer as I

N = [0]


def ok(name, cond):
    N[0] += 1
    print("%s %d - %s" % ("ok" if cond else "not ok", N[0], name))
    if not cond:
        sys.exit(1)


def put(p, text):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8") as f:
        f.write(text)


tmp = tempfile.mkdtemp(prefix="switchonce-")
try:
    game = os.path.join(tmp, "Game")
    sider = os.path.join(game, siderdir.DEFAULT)
    root = os.path.join(sider, "livecpk", "_FL26W")
    put(os.path.join(sider, "sider.ini"), "lua.module = \"kserv.lua\"\n")
    put(os.path.join(sider, "content", "kit-server", "map.txt"), '101, "_FL26W\\L\\A"\n')
    put(os.path.join(sider, "content", "scoreboard-server", "map_competitions.txt"), "17, _FL26W\\L\n")
    put(os.path.join(root, "leaguebuilder-plan.json"), json.dumps({"world": "_FL26W"}))
    put(os.path.join(root, "fl26stadiums.json"), "{}")
    ok("the fake game's Sider folder is the one switch_on uses", siderdir.find(game) == sider)

    def noted():
        B._note_switched(root, game)
        return os.path.exists(os.path.join(root, B.SWITCHED))

    ok("no record: the maps are written", not B._just_switched(root, game))
    ok("the Build's Switch on leaves its record", noted())
    ok("the window's Switch on right after it: the maps stand", B._just_switched(root, game))
    ok("  ... and the record is taken", not os.path.exists(os.path.join(root, B.SWITCHED)))
    ok("a third Switch on writes them again", not B._just_switched(root, game))

    def changed(what, edit, undo=None):
        noted()
        edit()
        ok("%s since the Build's Switch on: the maps are written again" % what, not B._just_switched(root, game))
        ok("  ... and the record is gone", not os.path.exists(os.path.join(root, B.SWITCHED)))
        if undo:
            undo()

    kmap = os.path.join(sider, "content", "kit-server", "map.txt")
    changed("a kit map line", lambda: put(kmap, '101, "_FL26W\\L\\B"\n'))
    changed("a scoreboard map line", lambda: put(os.path.join(sider, "content", "scoreboard-server",
                                                              "map_competitions.txt"), "18, _FL26W\\L\n"))
    changed("a new map file of a library", lambda: put(os.path.join(sider, "content", "kit-server", "map_comp.txt"), ""))
    changed("a new library", lambda: put(os.path.join(sider, "content", "stadium-server", "map.txt"), "1, x\n"))
    changed("sider.ini", lambda: put(os.path.join(sider, "sider.ini"), "lua.module = \"kits.lua\"\n"))
    changed("the stadium picks", lambda: put(os.path.join(root, "fl26stadiums.json"), '{"101": 4}'))
    plan = os.path.join(root, "leaguebuilder-plan.json")
    changed("the plan (written again, the same size)", lambda: os.utime(plan, ns=(10 ** 18, 10 ** 18)))
    changed("the world now ready (.modstudio)", lambda: put(os.path.join(root, ".modstudio"), "x"),
            lambda: os.remove(os.path.join(root, ".modstudio")))
    real = B.code_stamp
    changed("other code (B244)", lambda: setattr(B, "code_stamp", lambda: "another"),
            lambda: setattr(B, "code_stamp", real))

    noted()
    p = os.path.join(root, B.SWITCHED)
    rec = json.load(open(p, encoding="utf-8"))
    rec["t"] = time.time() - B.SWITCHED_FOR - 5
    json.dump(rec, open(p, "w", encoding="utf-8"))
    ok("a record older than %d s: the maps are written" % B.SWITCHED_FOR, not B._just_switched(root, game))
    put(p, "not json")
    ok("a record that cannot be read: the maps are written", not B._just_switched(root, game))
    noted()
    rec = json.load(open(p, encoding="utf-8"))
    rec["t"] = time.time() + 3600
    json.dump(rec, open(p, "w", encoding="utf-8"))
    ok("a record of a time to come (the clock set back): the maps are written", not B._just_switched(root, game))

    other = os.path.join(sider, "livecpk", "_FL26Other")
    put(os.path.join(other, "leaguebuilder-plan.json"), json.dumps({"world": "_FL26Other"}))
    noted()
    shutil.copy2(p, os.path.join(other, B.SWITCHED))
    ok("another world's folder with this world's record: not its own key", not B._just_switched(other, game))

    # never carried on: the next world (keep_added) and a world's zip (Export)
    new = os.path.join(tmp, "new")
    put(os.path.join(new, B.MARK), "x")
    noted()
    put(os.path.join(root, B.MANIFEST), "%s\t1\t-\n" % B.MARK)
    kept = B.keep_added(root, new, log=lambda t: None)
    ok("keep_added: the record stays out of the next world (%s)" % kept,
       B.SWITCHED not in kept and not os.path.exists(os.path.join(new, B.SWITCHED)))
    ok("Export leaves this PC's records out: %s" % (I.THIS_PC_ONLY,),
       B.SWITCHED in I.THIS_PC_ONLY and "leaguebuilder-kits.json" in I.THIS_PC_ONLY)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("%d cases passed" % N[0])
