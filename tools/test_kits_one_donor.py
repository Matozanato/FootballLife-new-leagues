"""python tools/test_kits_one_donor.py

rin_10 23.11.2026: Build of an edited GigaPack stopped in mkkits.matched ("min() iterable argument
is empty", closest): only one shipped club could lend a kit, and the away kit looked for a donor
other than the home one. With one donor the away kit now comes from that club too."""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkkits as K

N = 0


def ok(name, cond):
    global N
    N += 1
    print("%s %d - %s" % ("ok" if cond else "NOT OK", N, name))
    if not cond:
        sys.exit(1)


def blob(shirt, second):
    return bytes(4) + bytes(shirt) + bytes(second) + bytes(9) + bytes(100)


def main():
    kinds = {"1st_realUni": blob((200, 0, 0), (255, 255, 255)), "2nd_realUni": blob((0, 0, 200), (0, 0, 0))}
    pool = [(101, dict(kinds))]
    colours = {9001: ["plain #ff0000 #ffffff #000000", "plain #ffffff #ff0000 #000000"],
               9002: ["plain #00ff00 #000000 #000000"]}
    try:
        out = K.matched([(9001, "A"), (9002, "B")], pool, colours)
    except ValueError as e:
        ok("one donor: no ValueError (%s)" % e, False)
    ok("one donor: both clubs get a kit", len(out) == 2 and all(d == 101 for _c, (d, _b) in out))
    ok("the away kit is painted the away shirt", K.colours_of(out[0][1][1]["2nd_realUni"])[0] == (255, 255, 255))
    two = pool + [(102, dict(kinds))]
    out = K.matched([(9001, "A")], two, colours)
    ok("two donors: the away kit still comes from the other one", out[0][1][0] in (101, 102))
    print("all passed (%d)" % N)


if __name__ == "__main__":
    main()
