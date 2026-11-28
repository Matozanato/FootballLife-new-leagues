"""python tools/test_uefa_key27.py

antonimus_ 25.11.2026 (beta bug forum 1575281483042660525, "UEFA Ranking still limited to 31
associations despite expanded FL27 qualifiers"): 53 ranked UEFA associations, only the first 31
got places. An FL 2027 world's key (uefakey.KEY27) goes on to rank 55 -- the champion in the
Champions League's first qualifying round, the cup winner and places 2 and 3 in the Conference
League's -- seeded after every place of the first 31; an FL 2026 world's stays as it was. The
notes count FL 2027's qualifying room (56 / 40 / 74); the UEFA ranking proposal gets fl27 through.
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
import uefakey as U

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def leagues(n, cup=True):
    return [{"id": "L%d" % i, "name": U.DEFAULT_ORDER[i], "clubs": 12, "cup": cup} for i in range(n)]


def main():
    Ls = leagues(53)
    t26, t27 = {}, {}
    p26, s26, n26 = U.assign(Ls, t26)
    p27, s27, n27 = U.assign(Ls, t27, fl27=True)
    ok("FL 2026: 31 leagues with places, as before", sum(1 for v in p26.values() if v) == 31)
    ok("FL 2026: rank 32 noted with no place", any("rank 32 -- the key has places for 31" in n for n in n26))
    ok("FL 2026: the places of the first 31 as before",
       collections.Counter(c for v in p26.values() for _p, c in v) == {10: 33, 0: 26, 12: 25, 2: 20, 1: 19, 11: 16})
    ok("FL 2027: all 53 leagues with places", sum(1 for v in p27.values() if v) == 53)
    ok("FL 2027: the first 31 get what FL 2026's do", all(p27[L["id"]] == p26[L["id"]] for L in Ls[:31]))
    ok("FL 2027: rank 32 (Iceland) champion in CL qualifying, cup, 2nd, 3rd in ECL qualifying (%r)" % p27["L31"],
       p27["L31"] == [[1, 10], [0, 12], [2, 12], [3, 12]])
    ok("its table line says the first qualifying rounds",
       U.table(Ls, t27)[31] == "32. Iceland: CL 1st qual. round 1; ECL 1st qual. round cup, 2, 3")
    first = max(k for k, (lid, _p, _c) in enumerate(s27) if int(lid[1:]) < 31)
    ok("the ranks past 31 are seeded after every place of the first 31",
       all(int(lid[1:]) >= 31 for lid, _p, _c in s27[first + 1:]) and len(s27) - first - 1 == 22 * 4)
    ok("no 'no European place' note in FL 2027", not any("so no European place" in n for n in n27))
    ok("the Conference League's qualifying over its room is noted (%s)" % n27,
       n27 == ["Conference League qualifying: 94 places for 74 clubs -- the last 20 listed (the lowest ranks) get none"])
    ok("FL 2027: the Champions League's qualifying fits (55 of 56)", not any(n.startswith("Champions League") for n in n27))

    no_cup = leagues(40, cup=False)
    pn, _s, _n = U.assign(no_cup, None, fl27=True)
    ok("no national cup: the next club instead (%r)" % pn["L35"], pn["L35"] == [[1, 10], [2, 12], [3, 12], [4, 12]])
    short = [dict(L, clubs=2) for L in leagues(40)]
    ps, _s, ns = U.assign(short, None, fl27=True)
    ok("a league of two clubs: no club for its 3rd place, noted", ps["L35"] == [[1, 10], [0, 12], [2, 12]] and
       any("no club left for a Conference League qualifying place" in n for n in ns))

    ok("55 ranks in FL 2027", U.RANKS27 == 55 and U.RANKS == 31)
    p55, _s, n55 = U.assign(leagues(54) + [{"id": "X", "name": "Russia", "clubs": 12, "cup": True},
                                           {"id": "Y", "name": "Extra", "clubs": 12, "cup": True}], None, fl27=True)
    ok("past 55: noted with no place", not p55.get("Y") and any("Extra: rank 56" in n for n in n55))

    # apply: an FL 2027 recipe's new league at rank 40 gets its places, its non-UEFA ones kept
    recipe = {"leagues": [{"name": "Liga 40", "country": "Malta", "clubs": 10, "europe": [[1, 6]]}]}
    cands = [{"id": "g%d" % i, "name": U.DEFAULT_ORDER[i], "country": U.DEFAULT_ORDER[i], "clubs": 12, "cup": True,
              "game": True} for i in range(39)]
    cands.append({"id": "Liga 40", "name": "Liga 40", "country": "Malta", "clubs": 10, "cup": True, "game": False})
    U.apply(recipe, cands, fl27=True)
    ok("apply, FL 2027: rank 40 written into the league's europe (%r)" % recipe["leagues"][0]["europe"],
       recipe["leagues"][0]["europe"] == [[1, 6], [1, 10], [0, 12], [2, 12], [3, 12]])
    r26 = {"leagues": [{"name": "Liga 40", "country": "Malta", "clubs": 10, "europe": [[1, 6]]}]}
    U.apply(r26, cands)
    ok("apply, FL 2026: rank 40 keeps only its non-UEFA places", r26["leagues"][0]["europe"] == [[1, 6]])

    # the UEFA ranking proposal (Cups > Continental > Qualification) passes fl27 to the key
    import modstudio.qualification_data as Q
    seen = []
    real = U.apply
    U.apply = lambda *a, **k: (seen.append(k.get("fl27")), [])[1]
    try:
        Q.generate({"leagues": []}, [], 2, [], [], fl27=True)
        Q.generate({"leagues": []}, [], 2, [], [])
    finally:
        U.apply = real
    ok("the proposal hands fl27 to the key (%r)" % seen, seen == [True, False])
    print("%d passed" % N)


if __name__ == "__main__":
    main()
