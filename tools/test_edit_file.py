r"""python tools/test_edit_file.py

The Edit save Mod Studio looks at (modstudio/game.py edit_file, old_edit, edit_aside) is the one in
the save folder in use: with FL26_SAVE_ROOT set (tests, the build test, coldstart's new player) it
is that folder's save\EDIT00000000, never the PC's real one in Documents\KONAMI. Coldstart 26.10.:
the real EDIT00000000 showed "Move the Edit save aside" on a "new player's" PC.

A fake save folder in a temp folder; the real save folder is never written.
"""
import os, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
T = tempfile.mkdtemp(prefix="editfile-")
os.environ["FL26_SAVE_ROOT"] = os.path.join(T, "2026")

from modstudio import game as G

N = 0
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


ef = os.path.join(T, "2026", "save", "EDIT00000000")
ok("with FL26_SAVE_ROOT the Edit save is that folder's", os.path.normcase(G.edit_file()) == os.path.normcase(ef))
REAL = os.path.join(G.save_root(), "save", "EDIT00000000")
ok("... and not the PC's real one", os.path.normcase(G.edit_file()) != os.path.normcase(REAL))
ok("no Edit save there: nothing old", G.old_edit(time.time() + 60) is None)
os.makedirs(os.path.dirname(ef))
with open(ef, "wb") as f:
    f.write(b"old edit")
old = time.time() - 3600
os.utime(ef, (old, old))
ok("an Edit save older than the Build: found", os.path.normcase(G.old_edit(time.time()) or "") == os.path.normcase(ef))
ok("... newer than `since`: not old", G.old_edit(old - 10) is None)
name = G.edit_aside("w1")
ok("moved aside next to it, nothing deleted", not os.path.exists(ef)
   and os.path.isfile(os.path.join(os.path.dirname(ef), name)) and name.startswith("EDIT00000000.before-w1-"))

# EDIT7 (01.12.2026): an Edit save made without the world's clubs, whatever its age
import mkworld as W
world = os.path.join(T, "livecpk", "_FL26Megapack")
db = os.path.join(world, "common", "etc", "pesdb")
ok("no Edit save: nothing to say", G.edit_without_world(world) is None)
with open(ef, "wb") as f:
    f.write(b"edit of the game's clubs")
ok("a world without a Team.bin: not said", G.edit_without_world(world) is None)
os.makedirs(db)
with open(os.path.join(db, "Team.bin"), "wb") as f:
    f.write(bytes(W.T_REC * 5239))
ok("a world of 5239 clubs counts 5239", G.world_clubs(world) == 5239)
ok("Edit save without .fl26x, world of more than 749 clubs: found",
   os.path.normcase(G.edit_without_world(world) or "") == os.path.normcase(ef))
side = ef + ".fl26x"
with open(side, "wb") as f:
    f.write(b"our clubs")
ok("with the .fl26x of the same save: fine", G.edit_without_world(world) is None)
t = os.path.getmtime(ef)
os.utime(side, (t - 3600, t - 3600))
ok("with a .fl26x an hour older than the Edit save (saved without the module): found",
   G.edit_without_world(world) is not None)
os.utime(side, (t - 60, t - 60))
ok("... a minute older (the same save): fine", G.edit_without_world(world) is None)
os.remove(side)
with open(os.path.join(db, "Team.bin"), "wb") as f:
    f.write(bytes(W.T_REC * 749))
ok("a world of 749 clubs fits the Edit save itself: no .fl26x needed", G.edit_without_world(world) is None)

# B586 (toro_04 06.12.2026): an Edit save older than the world's tables
tb = os.path.join(db, "Team.bin")
now = time.time()
os.utime(ef, (now - 7200, now - 7200))
os.utime(tb, (now - 60, now - 60))
ok("B586: an Edit save older than the world's Team.bin: found",
   os.path.normcase(G.edit_before_world(world) or "") == os.path.normcase(ef))
os.utime(ef, (now, now))
ok("B586: made after the world: not said", G.edit_before_world(world) is None)
ok("B586: a world without tables: not said", G.edit_before_world(os.path.join(T, "nowhere")) is None)
os.remove(ef)
ok("B586: no Edit save: not said", G.edit_before_world(world) is None)
import modstudio.checks as CK
src = open(CK.__file__, encoding="utf-8").read()
ok("B586: ready_check says it after the EDIT7 line (one of the two, not both)",
   "elif G.edit_before_world(d):" in src and src.index("G.edit_without_world(d)") < src.index("G.edit_before_world(d)"))
with open(ef, "wb") as f:
    f.write(b"x")
os.remove(ef)
del os.environ["FL26_SAVE_ROOT"]
ok("without FL26_SAVE_ROOT: the game's save folder", G.edit_file() == REAL)
print("all %d checks passed" % N)
