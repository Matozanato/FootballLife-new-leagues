r"""python tools/test_b550_leagues_cup_field.py

B550 (antonimus_, 07.12.2026, beta 2 k050u, #beta-reports 1579376381710565427): with the GigaPack's
Liga MX (NewLife's clubs) the plan said "Leagues Cup requires the validated inaugural MLS and Liga MX
memberships" and left the Leagues Cup out, and the Champions Cup, which takes 3 places from it, with
it. The first edition's Liga MX side had to be the game's own 18 clubs (leagues_probe.MX).

Now it is the world's Liga MX membership, any 18 distinct clubs (leaguebuilder.leagues_cup_mexico);
the game's field keeps its order, so a world that has it plays the same first edition as before.
Offline: no game, no tables.
"""
import inspect, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leaguebuilder as B
import leagues_probe as LC

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def main():
    ok("the game's own Liga MX: the game's field, in its order",
       B.leagues_cup_mexico(list(reversed(LC.MX))) == list(LC.MX))
    nl = list(range(74001, 74019))
    ok("a Liga MX of 18 other clubs (NewLife, new clubs): those clubs, in the membership's order",
       B.leagues_cup_mexico(nl) == nl)
    mixed = list(LC.MX[:10]) + list(range(74001, 74009))
    ok("part game, part new clubs: allowed", B.leagues_cup_mexico(mixed) == mixed)
    ok("17 clubs: no Leagues Cup", B.leagues_cup_mexico(nl[:17]) is None)
    ok("19 clubs: no Leagues Cup", B.leagues_cup_mexico(nl + [74100]) is None)
    ok("a club twice: no Leagues Cup", B.leagues_cup_mexico(nl[:17] + [nl[0]]) is None)
    ok("an id the game cannot hold: no Leagues Cup", B.leagues_cup_mexico(nl[:17] + [0x3ffff]) is None)
    ok("an unknown id (None) is not a club", B.leagues_cup_mexico(nl[:17] + [None]) is None)
    ok("the world file's 36 clubs are distinct with the MLS side",
       not set(B.leagues_cup_mexico(nl)) & set(LC.MLS) and len(LC.MLS) == B.LC_SIDE)
    ok("the native side size matches (fl26leagues_phase.h LC_SIDE=18)",
       "LC_SIDE=18" in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "native",
                                         "fl26leagues_phase.h"), encoding="utf-8").read())
    src = inspect.getsource(B)
    ok("the old fixed-field message is gone", "validated inaugural" not in src
       and "differs from the inaugural field" not in src)
    ok("the plan no longer stops on a Liga MX whose new clubs have no ids yet",
       "retained_membership_incomplete\")\n" not in src.split("def leagues_cup_mexico")[0].split("Leagues Cup requires the native MLS")[1][:900])
    print("1..%d" % N)


if __name__ == "__main__":
    main()
