r"""python tools/test_clubs_mldef.py [<fl26clubs.dll> [<FL_2027.exe>]]

B531 (01.12.2026): a new Master League with "ML Players" on the GigaPack crashed at
FL_2027.exe+0x132a8fe. The user's club got no player: 0x141264f70 looks for the game's ML Default
clubs (140, 1416, 2469, 2696) in slot 72 (0x48), and fl26clubs answered slot 72 with a league of
ours served there (sider.log "72<-178"), so no default club was found and no default player was
copied to the user's club. For those three calls (count at 0x141264f95 and 0x141265050, get at
0x141264fc0) fl26clubs now answers with the game's stored list of slot 72.

Here, on a slot region in memory (the shipped layout: 123 slots of 750, counts at +0x5a168):
  - slot 72 served with two clubs of ours, the game's stored list 2696, 140, 2469;
  - the collector's count and get calls get the stored list, every other caller our clubs;
  - another slot asked from the collector's return address keeps its own answer.
With the exe (2nd argument, else FL27_EXE): the three return addresses follow `call count/get`
with slot 0x48, and 0x141264f70 compares the ids 140, 1416, 2469 and 2696.
Windows only (loads the DLL); nothing is installed in any game.
"""
import ctypes, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DLL = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "native", "fl26clubs.dll")
EXE = sys.argv[2] if len(sys.argv) > 2 else os.environ.get("FL27_EXE", "")
N = 0

COUNT1, GET, COUNT2 = 0x1264f9a, 0x1264fc5, 0x1265055
OTHER = 0x1263bfe            # a reader call of 0x141263b40, any caller but the collector
SLOT, STRIDE, COUNT_OFF = 72, 750, 0x5a168
STORED = [2696, 140, 2469]
OURS = [73450, 73451]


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
d.fl26_clubs_test_serve.argtypes = [ctypes.c_uint, ctypes.POINTER(ctypes.c_uint32), ctypes.c_int]

region = (ctypes.c_uint8 * (COUNT_OFF + 2 * 123))()
lists = ctypes.cast(region, ctypes.POINTER(ctypes.c_uint32))
counts = ctypes.cast(ctypes.byref(region, COUNT_OFF), ctypes.POINTER(ctypes.c_uint16))
for k, v in enumerate(STORED):
    lists[SLOT * STRIDE + k] = v
counts[SLOT] = len(STORED)
lists[71 * STRIDE] = 4242
counts[71] = 1
ours = (ctypes.c_uint32 * len(OURS))(*OURS)
d.fl26_clubs_test_serve(SLOT, ours, len(OURS))
self = ctypes.addressof(region)


def get(slot, i, ra):
    return d.fl26_clubs_test_answer(self, slot, i, ra, 1)


def count(slot, ra):
    return d.fl26_clubs_test_answer(self, slot, 0, ra, 0)


ok("any other caller: slot 72 is our league's clubs", [get(SLOT, i, OTHER) for i in range(3)] == OURS + [0xffffffff])
ok("the collector's get: the game's ML Default clubs", [get(SLOT, i, GET) for i in range(4)] == STORED + [0xffffffff])
ok("the collector's first count: 3", count(SLOT, COUNT1) == 3)
ok("the collector's loop count: 3", count(SLOT, COUNT2) == 3)
ok("other callers still get our clubs after the collector ran", get(SLOT, 0, OTHER) == OURS[0])
ok("another slot from the collector's address: its own list", count(71, COUNT1) == 1 and get(71, 0, GET) == 4242)

if EXE and os.path.exists(EXE):
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
    b = open(EXE, "rb").read()
    pe = struct.unpack_from("<I", b, 0x3c)[0]
    osz = struct.unpack_from("<H", b, pe + 20)[0]
    base = struct.unpack_from("<Q", b, pe + 24 + 24)[0]
    secs = []
    for i in range(struct.unpack_from("<H", b, pe + 6)[0]):
        s = pe + 24 + osz + 40 * i
        vs, va, rs, ro = struct.unpack_from("<IIII", b, s + 8)
        secs.append((va, max(vs, rs), ro))

    def rd(rva, k):
        for va, sz, ro in secs:
            if va <= rva < va + sz:
                return b[ro + rva - va: ro + rva - va + k]
        return b""
    for ra, target in ((COUNT1, 0x14d62c0), (GET, 0x14d6290), (COUNT2, 0x14d62c0)):
        c = rd(ra - 5, 5)
        ok("exe: call at +0x%x goes to +0x%x" % (ra - 5, target),
           c[0] == 0xe8 and ra + struct.unpack("<i", c[1:])[0] == target)
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    code = list(md.disasm(rd(0x1264f70, 0x110), base + 0x1264f70))
    text = ["%s %s" % (x.mnemonic, x.op_str) for x in code]
    ok("exe: the slot is 0x48 at every call", "lea edx, [rsi + 0x48]" in text and text.count("mov edx, 0x48") == 2)
    ok("exe: the ids compared are 140, 1416, 2469, 2696",
       all("cmp ebx, %s" % h in text for h in ("0x8c", "0x588", "0x9a5", "0xa88")))
else:
    print("skip - the exe checks (no exe: 2nd argument or FL27_EXE)")
print("all %d checks passed" % N)
