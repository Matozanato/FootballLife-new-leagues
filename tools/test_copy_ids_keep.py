"""python tools/test_copy_ids_keep.py

Copies added to a club ("add", "+0", "+1" ... in the ids file) keep the ids the last Build gave
them when a copy before them is taken out (PR #175 review, 30.11.2026; the hard rule: a pack's
ids never change on an update). The ids file has an added player by his place, so taking +0 out
moved +1 onto +0's id and +2 onto +1's -- faces, portraits and careers on the wrong players. The
multi-select Remove of the Players page made it one click.

Mod Studio's Remove (squad_operations.draft_removal) writes "keep_id" on each copy that moves up a
place; Build (lbplayers._keep_ids) gives it that id wherever he stands. A recipe with no "keep_id"
builds as before.
"""
import copy, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lbplayers as L
import test_keep_ids_people as H

N = 0
CLUB = str(H.GAME_CLUB)


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def plan(adds):
    pl = H.plan([("Player %02d" % n, {}) for n in range(24)])
    pl["players"][CLUB] = {"add": copy.deepcopy(adds)}
    return pl


def remove(pl, ids, places):
    """the Players page's Remove on these added players (multi-select), with the ids of the last Build"""
    from modstudio.pages.squad_operations import RosterPlayer, draft_removal
    sel = [RosterPlayer("+%d" % k, "+%d" % k, "copy", "", False) for k in places]
    updates, _effects, _reset, problem = draft_removal(pl["players"], CLUB, sel, 30,
                                                       built=ids["clubs"][CLUB])
    assert not problem, problem
    out = copy.deepcopy(pl)
    out["players"].update(updates)
    return out


def main():
    for label, adds in (
            ("unnamed copies", [{"like": "1000", "name": ""} for _k in range(3)]),
            ("copies of one name", [{"like": "1000", "name": "Copy"} for _k in range(3)]),
            ("five copies", [{"like": "1000", "name": ""} for _k in range(5)])):
        pl = plan(adds)
        _db, ids_a, _log = H.build(pl, retired=set())
        a = ids_a["clubs"][CLUB]
        n = len(adds)
        ok("%s: Build A gives each its id" % label, all("+%d" % k in a for k in range(n)))
        # the same recipe again, nothing removed: every id as it was, the recipe has no keep_id
        _db, ids_same, _log = H.build(pl, ids_a, retired=set(ids_a["retired"]))
        ok("%s: nothing removed, Build again: the same ids" % label, ids_same["clubs"][CLUB] == a)
        for gone in ([0], [0, 2] if n > 3 else [1]):
            pl_b = remove(pl, ids_a, gone)
            left = [k for k in range(n) if k not in gone]
            adds_b = pl_b["players"][CLUB].get("add") or []
            ok("%s, %s out: %d copies left" % (label, gone, len(left)), len(adds_b) == len(left))
            ok("%s, %s out: only the copies that moved up get keep_id" % (label, gone),
               all(("keep_id" in e) == (now != was) for now, (was, e) in enumerate(zip(left, adds_b))))
            _db, ids_b, log_b = H.build(pl_b, ids_a, retired=set(ids_a["retired"]))
            b = ids_b["clubs"][CLUB]
            ok("%s, %s out, Build again: every copy left keeps his id (%s -> %s)" % (label, gone, a, b),
               all(b["+%d" % now] == a["+%d" % was] for now, was in enumerate(left)))
            ok("%s, %s out: the ids of the copies taken out go to nobody" % (label, gone),
               not {a["+%d" % k] for k in gone} & set(b.values())
               and {a["+%d" % k] for k in gone} <= set(ids_b["retired"]))
            # and a Build after that one (the ids file now has them at their new places)
            _db, ids_c, _log = H.build(pl_b, ids_b, retired=set(ids_b["retired"]))
            ok("%s, %s out: a third Build keeps them too" % (label, gone), ids_c["clubs"][CLUB] == b)
            # a second removal after that Build: +0 of now out again
            pl_c = remove(pl_b, ids_b, [0])
            _db, ids_d, _log = H.build(pl_c, ids_b, retired=set(ids_b["retired"]))
            d = ids_d["clubs"][CLUB]
            ok("%s, %s out, then +0 again: the rest still keep theirs" % (label, gone),
               all(d["+%d" % now] == b["+%d" % (now + 1)] for now in range(len(left) - 1)))

    # a recipe with no keep_id: _keep_ids hands the added players their places' ids as before
    players, assigns, index = H_tables()
    prev = {CLUB: {"+0": 2007, "+1": 2008}}
    changes = {CLUB: {"add": [{"name": ""}, {"name": ""}]}}
    later = L._keep_ids(prev, {}, changes, {}, players, assigns, index, 2000)
    ok("no keep_id: the places' ids, as before", later == {(CLUB, "+0"): 2007, (CLUB, "+1"): 2008})
    # a keep_id the last Build did not give an added player of this club: ignored
    changes = {CLUB: {"add": [{"name": "", "keep_id": "1234"}, {"name": ""}]}}
    later = L._keep_ids(prev, {}, changes, {}, players, assigns, index, 2000)
    ok("a keep_id that is nobody's of the last Build changes nothing",
       later == {(CLUB, "+0"): 2007, (CLUB, "+1"): 2008})
    ok("keep_id is a field the recipe check takes", not L.check_edit({"keep_id": "2008"})
       and L.check_edit({"keep_id": "x"}))
    print("%d passed" % N)


def H_tables():
    import test_keep_ids as K
    return K.tables({})


if __name__ == "__main__":
    main()
