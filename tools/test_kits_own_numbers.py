"""python tools/test_kits_own_numbers.py -- a kit of the player's own for a club of the world lends no numbers.

FL Testovi 23.11.2026 (hotfix candidate d9fd5ff4, GigaPack 1.0 made editable): a kit of the
player's own for FK Loznica (74809, content\\kits\\_MyKits\\FK Loznica, with its back, leg and
name textures, linked in map.txt) became numbers_kits' first kit. Each of the 3893 made kits had
another stamp, and Build and install drew them all again: 70 minutes instead of 18.

Checked here (a made-up kit library, no game):
  - numbers_kits finds the player's kit, as before, when nothing is skipped;
  - yours_folders reads its folder from the player's map.txt line, and not a line of ours (TAG);
  - numbers_kits with skip= that folder lends none, and a kit of another pack still lends.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lbservers as S

fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


def kit(lib, rel, tid):
    p1 = os.path.join(lib, rel, "p1")
    os.makedirs(p1)
    for suf in ("", "_back", "_leg", "_name"):
        open(os.path.join(p1, "u%dp1%s.ftex" % (tid, suf)), "wb").close()
    open(os.path.join(p1, "config.txt"), "w").close()


t = tempfile.mkdtemp(prefix="ownnum_")
try:
    sider = t
    klib = "content\\kits"
    lib = os.path.join(sider, klib)
    os.makedirs(os.path.join(lib, "_FL26Megapack", "SuperLiga", "FK Bor 1919"))
    kit(lib, os.path.join("_MyKits", "FK Loznica"), 74809)
    with open(os.path.join(lib, "map.txt"), "w", encoding="utf-8") as f:
        f.write('74809, "_MyKits\\FK Loznica"\n')
        f.write('74000, "_FL26Megapack\\SuperLiga\\FK Bor 1919"   %s SuperLiga/3 made\n' % S.TAG)

    before = S.numbers_kits(lib, "_FL26Megapack")
    ok(len(before) == 1 and before[0].endswith(os.path.join("_MyKits", "FK Loznica")),
       "without skip: the player's kit lends its numbers (as in 0.4.0)")
    mine = S.yours_folders(sider, klib, {74809, 74000})
    ok(mine == {"_MyKits\\FK Loznica"}, "yours_folders: the player's line, not ours (%s)" % sorted(mine))
    ok(S.numbers_kits(lib, "_FL26Megapack", skip=mine) == [], "with skip: the player's kit lends none")
    ok(S.yours_folders(sider, klib, set()) == set(), "no clubs of your own: nothing skipped")

    kit(lib, os.path.join("Other pack", "Some Club"), 5001)
    ok(S.numbers_kits(lib, "_FL26Megapack", skip=mine) == [],
       "a kit added after a pick of none changes nothing (bjama82, 29.11.)")
    os.remove(os.path.join(lib, "_FL26Megapack", S.NUMBERS_KEPT))
    got = S.numbers_kits(lib, "_FL26Megapack", skip=mine)
    ok(len(got) == 1 and got[0].endswith(os.path.join("Other pack", "Some Club")),
       "a kit of another pack still lends numbers")
finally:
    shutil.rmtree(t, ignore_errors=True)

print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
