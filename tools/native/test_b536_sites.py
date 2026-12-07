"""python tools/native/test_b536_sites.py [exe ...] -- B536 (Competition Info of a split league) sites, offline.

fl26swiss hooks two lists of a competition's regulations for our split leagues:
  - 0x1415428a0 (COMPLIST_RVA): the Competition Info menu (return address 0x14151f676) gets the
    phase in play last, so Standings / Goal / Assist stand for it;
  - 0x14150b860 (PHLIST_RVA): the Standings page's maker (return address 0x140aed3f1) takes the
    last of the list when no regulation answers its kind -- the phase in play goes last there too
    (without it the page waited on the empty last group for good: FL Testovi diag5, 07.12.2026).
Checks, against each exe: the hooked prologues match the signatures in fl26swiss.c, and each
return address follows a call of its hooked function. Also the constants in fl26swiss.c.
Exes: the arguments, else FL 2027's of the test rigs. None found = SKIPPED.
"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = open(os.path.join(HERE, "fl26swiss.c"), encoding="utf-8").read()
DEFAULT_EXES = [r"E:\FL\FL27\clean\Football Life 2027\FL_2027.exe",
                r"E:\FL\FL27\clean-master\Football Life 2027\FL_2027.exe"]
fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


def const(name):
    m = re.search(r"#define\s+%s\s+(0x[0-9a-fA-F]+)" % name, SRC)
    return int(m.group(1), 16) if m else None


def sig(name):
    m = re.search(r"%s\[\d+\]\s*=\s*\{([^}]*)\}" % name, SRC)
    return bytes(int(x, 16) for x in re.findall(r"0x([0-9a-fA-F]{2})", m.group(1))) if m else None


B = 0x140000000
COMPLIST, PHLIST = const("COMPLIST_RVA"), const("PHLIST_RVA")
MENU_RA, PAGE_RA = const("CIMENU_LIST_RA"), const("STANDINGS_PHLIST_RA")
ok(COMPLIST == 0x15428a0 and PHLIST == 0x150b860, "hooked functions 0x1415428a0 and 0x14150b860")
ok(MENU_RA == 0x151f676 and PAGE_RA == 0x0aed3f1, "return addresses 0x14151f676 and 0x140aed3f1")
SC, SP = sig("SIG_COMPLIST"), sig("SIG_PHLIST")
ok(SC is not None and len(SC) == 14 and SP is not None and len(SP) == 15, "signatures of 14 and 15 bytes")
ok("phlist_handler, &g_tramp_phlist" in SRC and "complist_handler, &g_tramp_complist" in SRC, "both hooks installed")

seen = 0
for path in sys.argv[1:] or DEFAULT_EXES:
    if not os.path.exists(path):
        print("skip (missing) %s" % path)
        continue
    seen += 1
    d = open(path, "rb").read()
    pe = struct.unpack_from("<I", d, 0x3c)[0]
    n = struct.unpack_from("<H", d, pe + 6)[0]
    osz = struct.unpack_from("<H", d, pe + 20)[0]
    secs = []
    for i in range(n):
        sh = pe + 24 + osz + 40 * i
        vs, va, rs, ro = struct.unpack_from("<IIII", d, sh + 8)
        secs.append((B + va, max(vs, rs), ro))

    def rd(a, k):
        for va, sz, ro in secs:
            if va <= a < va + sz:
                return d[ro + a - va: ro + a - va + k]
        return b""
    print(path)
    ok(rd(B + COMPLIST, len(SC)) == SC, "  0x1415428a0: prologue = SIG_COMPLIST")
    ok(rd(B + PHLIST, len(SP)) == SP, "  0x14150b860: prologue = SIG_PHLIST")
    for ra, fn in ((MENU_RA, COMPLIST), (PAGE_RA, PHLIST)):
        c = rd(B + ra - 5, 5)
        tgt = B + ra + struct.unpack_from("<i", c, 1)[0] if len(c) == 5 and c[0] == 0xe8 else None
        ok(tgt == B + fn, "  %#x follows a call of %#x" % (B + ra, B + fn))
if not seen:
    print("SKIPPED the exe checks: no exe found")
print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
