r"""python tools/test_pen_two_leagues.py [<fl26clubs.dll>]

PEN-TWO-LEAGUES (GigaPack, k050k 01.12. and public 0.4.1 02.12.2026): a new Master League with
CA Penarol (1263, a club of the game Build moved into Liga AUF, reg 227) put it into the league
below (345) too. 0x141263b40, the Master League club slot, found Penarol on the game's
continental lists (slots 16, 17, 26, 27, 30, 67), which the slot switch sends into an "other
clubs" pool; the career's start then wrote the user's club into the league below. For that
function's three calls fl26clubs now answers those lists without the clubs of the game that play
in a league of ours (the world file's nopool line); every other caller keeps the game's list.

Here, on a slot region in memory (the shipped layout: 123 slots of 750, counts at +0x5a168).
Windows only (loads the DLL); nothing is installed in any game.
"""
import ctypes, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DLL = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "native", "fl26clubs.dll")
N = 0

COUNT1, GET, COUNT2 = 0x1263bdb, 0x1263bfe, 0x12640cf      # 0x141263b40's reader calls
OTHER = 0x1000000                                          # any other caller
STRIDE, COUNT_OFF = 750, 0x5a168
PEN, NACIONAL, FLAMENGO, RIVER = 1263, 1262, 1600, 1700


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


if os.name != "nt":
    print("skip - Windows only")
    sys.exit(0)

d = ctypes.CDLL(os.path.abspath(DLL))
d.fl26_clubs_test_answer.restype = ctypes.c_uint
d.fl26_clubs_test_answer.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_uint, ctypes.c_uint, ctypes.c_int]
d.fl26_clubs_keep_out.argtypes = [ctypes.POINTER(ctypes.c_uint32), ctypes.c_int]

region = (ctypes.c_uint8 * (COUNT_OFF + 2 * 123))()
lists = ctypes.cast(region, ctypes.POINTER(ctypes.c_uint32))
counts = ctypes.cast(ctypes.byref(region, COUNT_OFF), ctypes.POINTER(ctypes.c_uint16))
self = ctypes.addressof(region)


def put(slot, ids):
    for k, v in enumerate(ids):
        lists[slot * STRIDE + k] = v
    counts[slot] = len(ids)


def get(slot, i, ra):
    return d.fl26_clubs_test_answer(self, slot, i, ra, 1)


def count(slot, ra):
    return d.fl26_clubs_test_answer(self, slot, 0, ra, 0)


def seen(slot, ra_count, ra_get):
    return [get(slot, i, ra_get) for i in range(count(slot, ra_count))]


put(26, [FLAMENGO, PEN, RIVER])
put(67, [PEN])
put(100, [PEN, NACIONAL])          # Liga AUF's own slot, a stored list of the game
put(40, [PEN, FLAMENGO])           # a list the switch does not send into a pool

ok("no nopool line: the slot function gets the game's list", seen(26, COUNT1, GET) == [FLAMENGO, PEN, RIVER])

keep = (ctypes.c_uint32 * 2)(PEN, NACIONAL)
d.fl26_clubs_keep_out(keep, 2)
ok("slot function, continental list 26: Penarol left out", seen(26, COUNT1, GET) == [FLAMENGO, RIVER])
ok("its loop count agrees", count(26, COUNT2) == 2)
ok("a get past the end is the end mark", get(26, 2, GET) == 0xffffffff)
ok("list 67 with only Penarol: empty for the slot function", count(67, COUNT1) == 0 and get(67, 0, GET) == 0xffffffff)
ok("any other caller: list 26 as the game stored it", seen(26, OTHER, OTHER) == [FLAMENGO, PEN, RIVER])
ok("the league's own list (100) keeps Penarol, for the slot function too", seen(100, COUNT1, GET) == [PEN, NACIONAL])
ok("a list the switch keeps (40) is left as it is", seen(40, COUNT1, GET) == [PEN, FLAMENGO])
ok("a club not moved (Flamengo) stays on the continental list", FLAMENGO in seen(26, COUNT1, GET))
put(26, [PEN, RIVER, FLAMENGO, 1800])
ok("a changed list is read again at the next first count", seen(26, COUNT1, GET) == [RIVER, FLAMENGO, 1800])
ok("a get before any count builds the list", (put(17, [PEN, 1900]), get(17, 0, GET))[1] == 1900)
print("1..%d" % N)
