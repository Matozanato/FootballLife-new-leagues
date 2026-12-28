r"""python tools/test_argentina_no_uruguay.py [<built fl26world.txt>]

22/12/2026: tools/argentina in a world without the earlier countries' rules. Uruguay's
(#178) write `jline fl26_join_regional` and `jline fl26_join_rflags` first and Argentina merged its lists into them;
a world without them (no country_rules but "argentina") stopped the Build with
"Uruguay's rules first". Now the Argentine lists go on lines of their own (argentina.own_regional_lines).

Without an argument: the lines on made-up lists, and none when the earlier lines are there. With a built world: one
regional line and one rflags line, the regional line well-formed (its five parts end where the line ends).
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import argentina as A
import andeskit as K

fails = 0


def check(ok, what):
    global fails
    print(("ok   " if ok else "FAIL ") + what)
    fails += not ok


def parts(v):
    """the five parts of a regional line's values (groups x6, homes x2, maps x3, ties x4, reserves x2), or None"""
    p, out = 0, []
    for w in (6, 2, 3, 4, 2):
        if p >= len(v):
            return None
        k = v[p]
        out.append(v[p + 1:p + 1 + k * w])
        p += 1 + k * w
    return out if p == len(v) else None


# made-up Argentine lists: two groups, one home, one map row, one tie, no reserves
reg = [2, 333, 2, 18, 1, 1, 195, 433, 3, 22, 1, 2, 296, 1, 74001, 433, 1, 433, 333, 296, 1, 640, 1, 1, 2, 0]
flags = [333, 16, 433, 16]
lines = A.own_regional_lines(set(), {"regional": reg, "rflags": flags}, K.Kit.merge_regional)
check(len(lines) == 2, "no earlier lines: a regional line and an rflags line (%d)" % len(lines))
head = "jline fl26_join_regional "
check(lines and lines[0].startswith(head) and K.Kit.ints(lines[0], head) == reg,
      "the regional line is the Argentine lists themselves")
check(parts(K.Kit.ints(lines[0], head)) is not None, "the regional line's five parts end where the line ends")
check(len(lines) > 1 and lines[1] == "jline fl26_join_rflags 333 16 433 16", "the rflags line is the Argentine flags")
check(A.own_regional_lines({"regional", "rflags"}, {"regional": reg, "rflags": flags}, K.Kit.merge_regional) == [],
      "with Uruguay's lines there: nothing of its own (merged as before)")
check(A.own_regional_lines({"regional"}, {"regional": reg, "rflags": []}, K.Kit.merge_regional) == [],
      "no flags: no rflags line")
# merged into an earlier country's line gives the same Argentine rows after that country's
uru = [1, 245, 1, 16, 0, 0, 100, 0, 0, 0, 0]
m = K.Kit.merge_regional(uru, reg)
pm = parts(m)
check(pm is not None and pm[0] == [245, 1, 16, 0, 0, 100] + reg[1:13], "merged: the earlier country's groups, then ours")

if len(sys.argv) > 1:
    text = open(sys.argv[1], encoding="utf-8").read().splitlines()
    rl = [l for l in text if l.startswith(head)]
    fl = [l for l in text if l.startswith("jline fl26_join_rflags ")]
    check(len(rl) == 1, "the built world has one regional line (%d)" % len(rl))
    check(len(fl) == 1, "the built world has one rflags line (%d)" % len(fl))
    if rl:
        v = K.Kit.ints(rl[0], head)
        p = parts(v)
        check(p is not None, "its regional line is well-formed")
        if p:
            print("     groups %d, homes %d, maps %d, ties %d, reserves %d" % tuple(len(x) // w for x, w in zip(p, (6, 2, 3, 4, 2))))

print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
