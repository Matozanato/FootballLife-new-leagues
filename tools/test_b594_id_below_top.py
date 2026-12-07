r"""python tools/test_b594_id_below_top.py

B594 (xmbzz_4619, 06.12.2026, MS 0.4.1): Build and install stopped, "player id 186935: a new
player's id has to be above the game's own (187738)". His recipe was made on FL27 1.1 and gave a
new player (Samy, Liga Portugal 2) the id 186935, above the game's ids then; FL27 1.2 ships players
up to 187738. Nothing in the recipe was wrong, the game moved.

Now such a player takes the next free id, and the log says which and that a face or portrait made
for the old id no longer finds him (lbplayers.new_id / below_top). An id above the game's still
stops the Build when it is taken, and is kept as before when free.
Runs on tables made here, in a temporary folder.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lbplayers as L
import leaguebuilder as B
import mkplayers
import pesdb
from test_short_squads import write, team_bin, tables

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def ids_in(db):
    raw = pesdb.wesys_unpack(open(os.path.join(db, "Player.bin"), "rb").read())
    return [L.u32(raw, i * L.P_REC + L.P_ID) for i in range(len(raw) // L.P_REC)]


def main():
    tmp = tempfile.mkdtemp(prefix="fl26-b594-")
    try:
        top = 1000                                     # the game updated: its players up to 1000
        game_ids = [10 * k for k in range(1, 22)] + [top]
        players, assigns = tables({100: game_ids})
        base = os.path.join(tmp, "base")
        write(base, "Player.bin", players)
        write(base, "PlayerAssignment.bin", assigns)
        write(base, "Team.bin", team_bin([100]))

        def build(recipe_players):
            out = os.path.join(tmp, "world")
            db = os.path.join(out, "common", "etc", "pesdb")
            shutil.rmtree(out, ignore_errors=True)
            write(db, "Team.bin", team_bin([100, 201]))
            said = B.call(mkplayers, ["--base", base, "--out", out, "--per", 22, "--cap", 10 ** 4])
            assert B.squads_cut(said) is None, said
            pl = {"world": "_FL26B594", "leagues": [{"name": "Liga", "teams": [201]}],
                  "players": recipe_players}
            ids, lines = {}, []
            L.apply(pl, base, db, 10 ** 6, lines.append, [], ids=ids, retired=set())
            return db, ids, "\n".join(map(str, lines))

        db, ids, log = build({"Liga/0": {
            "add": [{"name": "Samy", "id": "950"},           # a gap below the new top (B594)
                    {"name": "Twin", "id": "20"},            # an id a player of the game has now
                    {"name": "Fine", "id": "1500"}],         # above the top: kept
            "edits": {"3": {"name": "Moved", "id": "990"}}}})
        got = ids_in(db)
        samy, twin, fine = ids["Liga/0"]["+0"], ids["Liga/0"]["+1"], ids["Liga/0"]["+2"]
        ok("the Build goes on (it stopped on 'has to be above the game's own')", len(got) == len(set(got)))
        ok("a new player whose id is in the game's range now gets a free one above the top",
           samy > top and samy != 950 and twin > top and twin != 20)
        ok("... no id of the game's is given to the world", not ({samy, twin} & set(game_ids)))
        ok("an id above the game's top is kept as before", fine == 1500)
        ok("a new club's player with such an id keeps the id the Build gave him",
           ids["Liga/0"]["3"] > top and ids["Liga/0"]["3"] != 990)
        ok("the log names each of them, his old and new id",
           "Samy: id 950 is in the game's own range now" in log and "he has id %d" % samy in log
           and "Twin: id 20" in log and "player Moved: id 990" in log)
        ok("... and says a face made for the old id no longer finds him", "no longer finds him" in log)
        ok("Player.bin stays in id order", got == sorted(got))

        try:
            build({"Liga/0": {"add": [{"name": "A", "id": "1500"}, {"name": "B", "id": "1500"}]}})
            twice = False
        except L.Error:
            twice = True
        except Exception:
            twice = True
        ok("one id above the top for two players still stops the Build", twice)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("1..%d" % N)


if __name__ == "__main__":
    main()
