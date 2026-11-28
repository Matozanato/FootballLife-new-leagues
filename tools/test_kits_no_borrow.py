"""python tools/test_kits_no_borrow.py -- no club of the world wears another club's kit as its third.

conventinho 23.11.2026 (#general): a club of the world with Kit Server kits of his own, p1 and p2 in
order.ini, showed another club's kit as its third in the game: the third Build lent it (mkkits
with_third). mato: "moramo imati onda te nase dresove u svijetu ... nema posudivanja".

Checked here (made-up folders, no game):
  - lbservers.fill_kit puts the world's p3 and g1 beside the player's p1/p2, in order.ini and
    gk_order.ini, keeps what the player has, and does nothing for the same folder;
  - lbservers.yours_by_tid reads the player's last line of a club, not a line of ours or one off;
  - leaguebuilder.no_third names a club whose kits have no p3, not one whose kit has;
  - mkkits.write --no-third writes no third definition for that club, and one for the others.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lbservers as S
import leaguebuilder as B
import mkkits as K

fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


def kit(d, tid, slots):
    for v in slots:
        os.makedirs(os.path.join(d, v))
        open(os.path.join(d, v, "u%d%s.ftex" % (tid, v)), "wb").close()
        open(os.path.join(d, v, "config.txt"), "w").write("KitFile = u%d%s\n" % (tid, v))


t = tempfile.mkdtemp(prefix="noborrow_")
try:
    lib = os.path.join(t, "content", "kits")
    mine, world = os.path.join(lib, "_MyKits", "Club A"), os.path.join(lib, "_W", "L", "Club A")
    kit(mine, 7001, ("p1", "p2"))
    open(os.path.join(mine, "order.ini"), "w").write("p2\np1\n")
    kit(world, 7001, ("p1", "p2", "p3", "g1"))
    added = S.fill_kit(mine, world)
    ok(added == ["g1", "p3"], "the world's p3 and g1 put in (%s)" % added)
    ok(open(os.path.join(mine, "order.ini")).read().split() == ["p2", "p1", "p3"],
       "order.ini keeps the player's order, p3 after it")
    ok(open(os.path.join(mine, "gk_order.ini")).read().split() == ["g1"], "gk_order.ini has g1")
    ok(open(os.path.join(mine, "p1", "config.txt")).read() == "KitFile = u7001p1\n", "the player's p1 stays")
    ok(S.fill_kit(mine, world) == [], "a second time: nothing more")
    ok(S.fill_kit(world, world) == [], "the same folder: nothing")
    other = os.path.join(lib, "_MyKits", "Club B")
    kit(other, 7002, ("p1", "p2"))
    ok(S.fill_kit(other, os.path.join(lib, "nothere")) == [], "no world folder: nothing")

    with open(os.path.join(lib, "map.txt"), "w", encoding="utf-8") as f:
        f.write('7001, "_W\\L\\Club A"   %s L/0 made\n' % S.TAG)
        f.write('7001, "_MyKits\\Club A"\n')
        f.write('#7002, "_MyKits\\Club B"\n')
    got = S.yours_by_tid(t, "content\\kits", {7001, 7002})
    ok(got == {7001: "_MyKits\\Club A"}, "yours_by_tid: the player's line on, not ours or one off (%s)" % got)

    pl = {"world": "_W", "leagues": [{"name": "L", "teams": [7001, 7002]}]}
    real = {7001: world, 7002: other}
    ok(B.no_third(pl, [7001, 7002], real) == {7002}, "no_third: the club without a p3 anywhere")
    ok(B.no_third(pl, [7001, 7002], {}) == set(), "no kit folder: Build's kits as before")

    blob = bytes(120)
    kinds = {"1st_realUni": blob, "2nd_realUni": blob, K.THIRD: blob, "GK1st_realUni": blob}
    pairs = [((7001, "A"), (1, dict(kinds))), ((7002, "B"), (1, dict(kinds)))]
    root = os.path.join(t, "root")
    K.write(["--no-third", "7002"], root, False, b"", [], None, pairs, [])
    files = sorted(f for _d, _s, fs in os.walk(root) for f in fs)
    ok(any(f.endswith(K.THIRD + ".bin") and "7001" in f for f in files), "club A: its third definition")
    ok(not any(f.endswith(K.THIRD + ".bin") and "7002" in f for f in files),
       "club B: no third lent (%s)" % [f for f in files if "7002" in f])
finally:
    shutil.rmtree(t, ignore_errors=True)

print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
