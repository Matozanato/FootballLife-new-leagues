r"""python tools/test_update_keeps_kit_links.py

B497 (b2y6421, 19.11.2026, "Kits links lost after each gaga pack"): the player linked kits of his
own to clubs of GigaPack (content\kits\map.txt: Adnoc UAE, the Saudi leagues), and the next version
of the pack, installed over it, took every one of those links out. merge_map with "use the mod's"
(a world zip always has it) takes out every line of a club the zip has a line for, the player's
own too, and keeps it only in the new install record (back only at Remove the mod).

Now an Update (replace_world, then Install) keeps the player's own line for a club the older
version mapped too: he made it after that version went in, for a club of that world, so it is his
choice of kit, and the new version's line for that club does not go in. A line that was there
before the world (another kit pack's, B176: the club that left the id) is still replaced, as it
was, and comes back with Remove the mod. A club new in this version gets the version's line.

Offline: temporary Sider folders, no game, no window.
"""
import os, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modstudio import installer as I
from modstudio.siderini import SiderIni
import test_world_share as T

WORLD = T.WORLD
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def lines(p):
    with open(p, encoding="utf-8-sig") as f:
        return [l for l in f.read().splitlines() if l.strip()]


def on(p, key):
    """the lines of team `key` that are switched on"""
    return [l for l in lines(p) if not l.lstrip().startswith("#") and l.split(",")[0].strip() == str(key)]


def world_zip(a, out, clubs, text):
    mp = os.path.join(a, "content", "kit-server", "map.txt")
    T.put(mp, "".join('%d, "%s\\L One\\%s"   %s L One/%d made\n' % (tid, WORLD, name, I.OUR_LINE, i)
                      for i, (tid, name) in enumerate(clubs)))
    for tid, name in clubs:
        T.put(os.path.join(a, "content", "kit-server", WORLD, "L One", name, "p1", "u0001p1.ftex"), text)
    I.export_world(a, WORLD, out)


def main():
    tmp = tempfile.mkdtemp(prefix="fl26_b497_")
    try:
        a = T.sider(os.path.join(tmp, "a"))
        T.put(os.path.join(a, "livecpk", WORLD, I.WORLD_FILE), T.TEXT)
        T.put(os.path.join(a, "livecpk", WORLD, ".modstudio"), "x")
        z1, z2 = os.path.join(tmp, "v1.zip"), os.path.join(tmp, "v2.zip")
        world_zip(a, z1, [(72001, "Club A"), (72002, "Club B"), (72003, "Club C")], "kit v1")
        world_zip(a, z2, [(72001, "Club A"), (72002, "Club B"), (72003, "Club C"), (72004, "Club D")], "kit v2")

        b = T.sider(os.path.join(tmp, "b"))
        g = T.Game(b)
        mp = os.path.join(b, "content", "kit-server", "map.txt")
        # before the world: another kit pack's line for 72002 (B176) and one for 72004
        T.put(mp, '72002, "OtherPack\\Left Club"\n72004, "OtherPack\\Other Club"\n')
        for d in ("OtherPack\\Left Club", "OtherPack\\Other Club", "Mine\\Club A", "Mine\\Club D"):
            T.put(os.path.join(b, "content", "kit-server", d, "p1", "u0001p1.ftex"), "x")
        T.install(b, z1)
        ok("v1 replaced the other pack's line of 72002 (as before)",
           on(mp, 72002) == ['72002, "%s\\L One\\Club B"   %s L One/1 made' % (WORLD, I.OUR_LINE)])

        # the player links his own kits: 72001's line edited (the Kits page writes it over the old
        # one), 72003's line switched off and his own after it
        text = open(mp, encoding="utf-8").read()
        text = text.replace('72001, "%s\\L One\\Club A"   %s L One/0 made' % (WORLD, I.OUR_LINE), '72001, "Mine\\Club A"')
        text = text.replace('72003, "%s\\L One\\Club C"' % WORLD, '#72003, "%s\\L One\\Club C"' % WORLD)
        text += '72003, "Mine\\Club A"\n'
        open(mp, "w", encoding="utf-8").write(text)

        # the Update, as the Install page does it
        relinked, log = {}, []
        ini = SiderIni.load(os.path.join(b, "sider.ini"))
        notes = I.replace_world(g, ini, WORLD, log=log.append, relinked=relinked)
        ok("the older version went out without a problem", not notes)
        ok("replace_world says which clubs the player linked himself", relinked and
           sorted(k for ks in relinked.values() for k in ks) == [72001, 72003])
        work = tempfile.mkdtemp(prefix="b497_", dir=tmp)
        parts = I.detect(I.unpack(z2, work), "mod")
        inst = I.Installer(g, ini, "v2", log=log.append, replace_lines=True, keep_lines=relinked)
        rec2 = inst.run(parts)
        ini.save(backup=False)

        ok("B497: the player's own line of 72001 is there after the Update", on(mp, 72001) == ['72001, "Mine\\Club A"'])
        ok("and of 72003", on(mp, 72003) == ['72003, "Mine\\Club A"'])
        ok("the version's line for 72002 went in (the club's kit is the pack's)",
           on(mp, 72002) == ['72002, "%s\\L One\\Club B"   %s L One/1 made' % (WORLD, I.OUR_LINE)])
        ok("a club new in v2 gets v2's line over the other pack's (as before)",
           on(mp, 72004) == ['72004, "%s\\L One\\Club D"   %s L One/3 made' % (WORLD, I.OUR_LINE)])
        ok("the log says the player's links were kept", any("kept" in l and "2" in l and "map.txt" in l for l in log))
        rel = os.path.relpath(mp, b)
        ok("the player's lines are not in the record's replaced lines (Remove leaves them as they are)",
           not any("Mine" in l for l in rec2["map_removed"].get(rel, [])))

        # Remove the mod: the other pack's lines come back, the player's lines stay
        I.uninstall(g, ini, rec2)
        ok("Remove: the player's lines are still there", on(mp, 72001) == ['72001, "Mine\\Club A"']
           and on(mp, 72003) == ['72003, "Mine\\Club A"'])
        ok("Remove: the other pack's line of 72004 is back", on(mp, 72004) == ['72004, "OtherPack\\Other Club"'])

        # without relinked (an install that is not an Update): as before, the mod's line wins
        c = T.sider(os.path.join(tmp, "c"))
        mc = os.path.join(c, "content", "kit-server", "map.txt")
        T.put(mc, '72001, "Mine\\Club A"\n')
        T.install(c, z2)
        ok("a first install still uses the mod's line (the option says so)",
           on(mc, 72001) == ['72001, "%s\\L One\\Club A"   %s L One/0 made' % (WORLD, I.OUR_LINE)])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("all %d passed" % N)


if __name__ == "__main__":
    main()
