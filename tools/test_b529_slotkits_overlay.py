"""python tools/test_b529_slotkits_overlay.py

B529 (25.11.2026, pepponeee98, FL26, Mod Studio 0.4.0): Kick Off and Edit mode crashed at
0x14a98e5 after a Build.  A slot-kits pack ("Slotkits Modified for FL26 Mod Studio") was in
sider.ini; it has six empty kits, 4th to 9th, for every id of ours (6042_ACL_ .. 16383_ACL_).
The Build lays other mods' UniformParameter.bin over the game's (mkkits.overlay), so the world's
file got 62,052 of those entries -- 75,256 in all instead of 13,204 -- and the game crashed reading
its list.  The old 13,204-entry file in the same world played.

Now a new entry of another mod goes in only for a club the world's Team.bin has.  Checked here:
  - the clubs that are in the database keep every kit the pack gives them (4th..9th)
  - entries for ids the database does not have are left out, and the count says so
  - entries that are not a club's (referee_*.bin) and changed entries of the game's go in as before
  - without stems (the old call) everything goes in: the shape that crashed

Offline: made-up files in a temporary folder.
"""
import os, struct, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkkits as K
import pesdb

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def team_bin(path, ids):
    raw = bytearray()
    for tid in ids:
        r = bytearray(K.REC)
        struct.pack_into("<I", r, K.ID_OFF, tid)
        r[K.NAME_OFF:K.NAME_OFF + 5] = b"Club\0"
        raw += r
    open(path, "wb").write(pesdb.wesys_pack(bytes(raw)))


def unipar(path, entries):
    open(path, "wb").write(K.repack([(n, b) for n, b in entries], []))


def main():
    d = tempfile.mkdtemp(prefix="b529_")
    ours = [65536 + 6042, 65536 + 6043]                       # two clubs of ours in the world
    tb = os.path.join(d, "Team.bin")
    team_bin(tb, [119, 120] + ours)
    stems = K.team_stems(tb)
    ok("team_stems gives the engine's prefix of a club of ours", "6042_ACL_" in stems and "119_DEF_" in stems)

    game = os.path.join(d, "game.bin")
    unipar(game, [("119_DEF_1st.bin", b"g" * 120), ("119_DEF_2nd.bin", b"g" * 120),
                  ("referee_EU_1.bin", b"r" * 96)])
    pack = os.path.join(d, "slotkits.bin")
    pe = [("%d_ACL_%s_realUni.bin" % (n, k), b"s" * 120)
          for n in range(6042, 6142) for k in ("4th", "5th", "6th", "7th", "8th", "9th")]
    pe += [("119_DEF_1st.bin", b"m" * 120), ("referee_EU_9.bin", b"r" * 96)]
    unipar(pack, pe)

    raw, es, _h = K.archive(game)
    old = dict(K.overlay(raw, es, [pack]))
    new = dict(K.overlay(raw, es, [pack], stems))

    ok("old call: every slot of the pack goes in (600 + game's 3 + 1)", len(old) == 3 + 600 + 1)
    ok("new: the two clubs of ours keep their 4th..9th kits",
       all("%d_ACL_%s_realUni.bin" % (n, k) in new for n in (6042, 6043)
           for k in ("4th", "5th", "6th", "7th", "8th", "9th")))
    ok("new: no entry for an id the database does not have",
       not any(n.startswith("6044_ACL_") or n.startswith("6141_ACL_") for n in new))
    ok("new: 3 game's + 12 of our clubs + 1 referee = 16", len(new) == 16)
    ok("new: a changed entry of the game's still takes the mod's blob", new["119_DEF_1st.bin"] == b"m" * 120)
    ok("new: an entry that is not a club's goes in", "referee_EU_9.bin" in new)
    ok("the game's own entries are all kept", all(n in new for n, _o, _s in es))
    print("1..%d" % N)


if __name__ == "__main__":
    main()
