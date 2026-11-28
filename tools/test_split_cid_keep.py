r"""python test_split_cid_keep.py [<tables> <FL 2027 game folder>]

khienglovefutbol 23.11.2026: two split leagues added to an editable GigaPack took competition ids
235 and 236 from Liga FUTVE and the Segunda Division of Uruguay (a split takes an id under 255,
else it swapped with a league under 255), and the id ledger stopped the Build ("This Build would
change ids the careers of GigaPack 1.0 hold"). A league that keeps its id of the last Build is
never moved or swapped now; a new split with no id under 255 left stays past 255 on a low byte of
its own. Without the tables and an FL 2027 game folder it skips (the ids under 255 must run out).
"""
import contextlib
import copy
import io
import os
import sys

N = 0


def ok(name, cond):
    global N
    N += 1
    print("%s %d - %s" % ("ok" if cond else "NOT OK", N, name))
    if not cond:
        sys.exit(1)


def main():
    if len(sys.argv) < 3:
        print("skip - give the folder with the game's tables and an FL 2027 game folder")
        print("all passed (0)")
        return
    import leaguebuilder as B
    B.use_game(sys.argv[2])
    if not B.FL27:
        print("skip - %s is no FL 2027 folder" % sys.argv[2])
        print("all passed (0)")
        return
    deep = os.path.join(sys.argv[1], "common", "etc", "pesdb")
    base = B.base_dir(deep if os.path.isdir(deep) else sys.argv[1])

    def lg(n, **k):
        return dict({"name": n, "country": "Italy", "clubs": 10, "legs": 2}, **k)

    def plan(r, prev=None):
        with contextlib.redirect_stdout(io.StringIO()):
            return B.plan(copy.deepcopy(r), base, prev)

    r1 = {"world": "_W", "leagues": [lg("L%03d" % k) for k in range(200)]}
    p1 = plan(r1)
    # a world pinned to an id ledger (an editable GigaPack): pinned_recipe gives its recipe the
    # spent ids. Without one, a world of the player's own moves and swaps as test_split_cid says
    r1["_id_spent"] = {"rids": [], "cids": sorted(p["cid"] for p in p1["leagues"])}
    c1 = {p["name"]: p["cid"] for p in p1["leagues"]}
    ok("200 leagues: the ids under 255 run out (%d under, %d past)"
       % (sum(c < 0xff for c in c1.values()), sum(c > 0xff for c in c1.values())),
       sum(c > 0xff for c in c1.values()) > 0)
    r2 = copy.deepcopy(r1)
    r2["leagues"] += [lg("S1", split={"groups": [5, 5]}), lg("S2", split={"groups": [5, 5]})]
    p2 = plan(r2, p1)
    c2 = {p["name"]: p["cid"] for p in p2["leagues"]}
    moved = {n: (c1[n], c2[n]) for n in c1 if c1[n] != c2[n]}
    ok("two new splits: no league of the last Build changes its id (%s)" % moved, not moved)
    new = [c2["S1"], c2["S2"]]
    others = {c for n, c in c2.items() if n not in ("S1", "S2")}
    ok("the new splits are past 255 on low bytes no league has (%s)" % new,
       all(c > 0xff and not B.split_alias(c, others | (set(new) - {c})) for c in new))
    p3 = plan(r2, p2)
    ok("a Build after it keeps every id", {p["name"]: p["cid"] for p in p3["leagues"]} == c2)
    print("all passed (%d)" % N)


if __name__ == "__main__":
    main()
