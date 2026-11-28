r"""python tools/test_update_took_ids.py

24.11.2026 (rc5153 step 8, FL27 1.2): GigaPack 1.0 was built on FL27 1.1, and with the ids above
the game's top used up its players went into the gaps between the game's ids (FreeIds). The 1.2
update added 608 players of the game's own, 207 of them on ids that were gaps in 1.1 and are
GigaPack's players' now. Make it editable + Build on 1.2 pinned the world to its id ledger, but
_keep_ids took an id the game ships as the game's, so the 207 got new ids and Build asked to
retire the old ones: a 1.0 career would show someone else on them.

What has to hold now (lbplayers.apply, took = the ids the pinned ledger gives the world's own
players): every one of the world's players keeps his id; the game's players on those ids are left
out of the world (Player.bin and every assignment of theirs, at a club of the game or a national
team), the squad they were in closes up its order, Player.bin stays in id order, and the log says
so. A player of the game on an id the ledger does not give anyone stays. Without took the old
behaviour shows (the test bites).
Runs on tables made here, in a temporary folder.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lbplayers as L
import leaguebuilder as B
import mkplayers
import pesdb
import playeredit as E
from test_short_squads import write, team_bin

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def tables(squads):
    """Player.bin (in id order, as the game ships it) and PlayerAssignment.bin for {team id: [ids]}"""
    recs, assigns = [], bytearray()
    for tid, pids in squads.items():
        for n, pid in enumerate(pids):
            r = bytearray(L.P_REC)
            r[L.P_ID:L.P_ID + 4] = pid.to_bytes(4, "little")
            recs.append(r)
            a = bytearray(L.A_REC)
            for off, v in ((E.A_PID, pid), (E.A_TID, tid), (E.A_PACK, n << E.ORDER_SHIFT)):
                a[off:off + 4] = v.to_bytes(4, "little")
            assigns += a
    return bytearray(b"".join(sorted(recs, key=lambda r: L.u32(r, L.P_ID)))), assigns


def read(db, n):
    return pesdb.wesys_unpack(open(os.path.join(db, n), "rb").read())


def ids_in(db):
    raw = read(db, "Player.bin")
    return [L.u32(raw, i * L.P_REC + L.P_ID) for i in range(len(raw) // L.P_REC)]


def squads(db):
    raw = read(db, "PlayerAssignment.bin")
    out = {}
    for i in range(len(raw) // L.A_REC):
        o = i * L.A_REC
        out.setdefault(L.u32(raw, o + E.A_TID), []).append(
            ((L.u32(raw, o + E.A_PACK) & E.ORDER_MASK) >> E.ORDER_SHIFT, L.u32(raw, o + E.A_PID)))
    return {t: sorted(v) for t, v in out.items()}


def main():
    tmp = tempfile.mkdtemp(prefix="fl26-took-")
    try:
        top = L.PID_MAX - 5                            # 5 ids above the top: the world goes into the gaps
        game11 = [10 * k for k in range(1, 22)] + [top]
        base = os.path.join(tmp, "base")

        def game(sq, teams):
            players, assigns = tables(sq)
            write(base, "Player.bin", players)
            write(base, "PlayerAssignment.bin", assigns)
            write(base, "Team.bin", team_bin(teams))

        def build(prev=None, took=None):
            out = os.path.join(tmp, "world")
            db = os.path.join(out, "common", "etc", "pesdb")
            shutil.rmtree(out, ignore_errors=True)
            write(db, "Team.bin", team_bin(teams_now + [201, 202]))
            have = len(read(base, "Player.bin")) // L.P_REC
            said = B.call(mkplayers, ["--base", base, "--out", out, "--per", 22, "--cap", have + 44])
            assert B.squads_cut(said) is None, said
            pl = {"world": "_FL26Took", "leagues": [{"name": "Liga", "teams": [201, 202]}], "players": {}}
            ids, said = {}, []
            L.apply(pl, base, db, 10 ** 6, lambda *a: said.append(a[0] % a[1:] if len(a) > 1 else a[0]),
                    [], ids=ids, prev=prev, retired=set(), took=took)
            return db, ids, said

        # "1.1": the game's club 100; the world's 44 players: 5 above the top, 39 in the gaps
        teams_now = [100]
        game({100: game11}, teams_now)
        db, ids, _ = build()
        world = sorted(p for c in ids.values() for p in c.values())
        ok("the world as 1.0 was: 44 players, 39 of them in the gaps below the game's top",
           len(world) == 44 and sum(p < top for p in world) == 39)

        # "1.2": the game adds players on three of those ids at a new club 300, one at club 100 in the
        # middle of its squad, and one on an id nobody of the world has; 300 is a national team too
        news = [p for p in world if p < top][:4]
        free = next(p for p in range(1, top) if p not in world and p not in game11)
        sq100 = game11[:5] + [news[3]] + game11[5:]
        teams_now = [100, 300, 900]
        sq = {100: sq100, 300: news[:3] + [free]}
        game(sq, teams_now)
        players, assigns = tables(sq)
        a = bytearray(L.A_REC)                         # news[0] called up by national team 900
        for off, v in ((E.A_PID, news[0]), (E.A_TID, 900), (E.A_PACK, 0)):
            a[off:off + 4] = v.to_bytes(4, "little")
        write(base, "PlayerAssignment.bin", assigns + a)

        took = {p for c in ids.values() for p in c.values()}
        db2, ids2, said = build(prev=ids, took=took)
        got = ids_in(db2)
        ok("rebuilt on the update, pinned: every one of the world's players keeps his id", ids2 == ids)
        ok("  ... the game's 4 players on those ids are out of Player.bin, each id is once",
           len(got) == len(set(got)) and got.count(news[0]) == 1
           and len(got) == len(game11) + 1 + 44)          # 1.1's game + the free one + the world
        sq2 = squads(db2)
        ok("  ... and out of every assignment: club 300 keeps only the one on a free id, 900 is empty",
           [p for _o, p in sq2.get(300, [])] == [free] and not sq2.get(900))
        ok("  ... club 100 is 1.1's squad, its order closed up 0..21",
           sq2[100] == list(enumerate(game11)))
        ok("  ... the world's ids are at the world's clubs", {p for _o, p in sq2[201] + sq2[202]} == set(world))
        ok("  ... Player.bin in id order", got == sorted(got))
        ok("  ... the log names them", any("left out of this world" in s and "4 players" in s for s in said))

        db3, ids3, _ = build(prev=ids)
        ok("without took (no pinned ledger): the game's ids win, as before -- the test bites",
           ids3 != ids and not set(news) & {p for c in ids3.values() for p in c.values()})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("all passed (%d)" % N)


if __name__ == "__main__":
    main()
