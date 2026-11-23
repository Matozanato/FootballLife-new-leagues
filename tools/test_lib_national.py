"""python tools/test_lib_national.py [dump ...] -- no national team as a Libertadores stand-in.

FL Testovi 23.11.2026 (c90a candidate, GigaPack 1.0, new ML): fl26swiss's conmebol_fallback --
since 621b09e2 the strongest CONMEBOL squad outside the lists -- put five national teams in the
Libertadores as "spare CONMEBOL filler": 000b5439 000c9437 000b143b 000c543f 000cd43c, which
are Brasil, Argentina, Colombia, Uruguay and Ecuador. fl26swiss now skips a team whose record
has bit 2 of byte +0x423 (national_team).

Checked here:
  - the source: national_team reads TEAM_NATIONAL_OFF/BIT, and conmebol_fallback calls it;
  - against full-memory dumps of GigaPack saves (the arguments, else E:\\FL\\FL27\\dumps\\*.dmp):
    the team array (found by Brasil's record, 0x690 bytes a row) -- the bit is set on every
    national team (the five above and every team of Master League slot 1, Africa's) and clear
    on every club of the shipped league slots; the five keys of the bug read as national teams.
A missing dump is skipped; none readable = the dump part SKIPPED.
"""
import glob, mmap, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "native", "fl26swiss.c")
S = 0x690
BUG = {0x000b5439: "Brasil", 0x000c9437: "Argentina", 0x000b143b: "Colombia",
       0x000c543f: "Uruguay", 0x000cd43c: "Ecuador"}
fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


src = open(SRC, encoding="utf-8").read()
off = re.search(r"#define TEAM_NATIONAL_OFF (0x[0-9a-f]+)", src)
bit = re.search(r"#define TEAM_NATIONAL_BIT (0x[0-9a-f]+)", src)
ok(bool(off and bit), "national_team's offset and bit are defined")
OFF, BIT = (int(off.group(1), 16), int(bit.group(1), 16)) if off and bit else (0x423, 4)
fb = re.search(r"static uint32_t conmebol_fallback\([^;{]*\)\s*\{.*?\n}\n", src, re.S)
ok(bool(fb) and "national_team(blk, c)" in fb.group(0), "conmebol_fallback skips national teams")

dumps = sys.argv[1:] or sorted(glob.glob(r"E:\FL\FL27\dumps\*.dmp"))
seen = 0
for p in dumps:
    if not os.path.exists(p):
        print("skip (missing) %s" % p)
        continue
    with open(p, "rb") as f:
        d = mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ)
        i = d.find(((45 << 14) | 0x1439).to_bytes(4, "little") + b"Brasil")
        if i < 0:
            print("skip (no team array of a GigaPack world) %s" % os.path.basename(p))
            continue
        seen += 1
        base = i - 0x1439 * S
        recs = []
        for ix in range(0x4000):
            r = d[base + ix * S: base + ix * S + S]
            if len(r) < S:
                break
            k = struct.unpack_from("<I", r)[0]
            if k != 0xffffffff and (k & 0x3fff) == ix:
                recs.append((k, r))
        print(os.path.basename(p), "--", len(recs), "teams")
        slot = lambda r: r[0x41c] | (r[0x41b] << 8 & 0x100)
        nat = lambda r: bool(r[OFF] & BIT)
        for k, name in BUG.items():
            r = next((r for kk, r in recs if kk == k), None)
            ok(r is not None and r[4:4 + len(name)] == name.encode() and nat(r),
               "  %08x %s: a national team" % (k, name))
        africa = [r for k, r in recs if slot(r) == 1]
        ok(len(africa) >= 20 and all(nat(r) for r in africa), "  slot 1 (%d teams): all national" % len(africa))
        clubs = [r for k, r in recs if slot(r) >= 5 and (k & 0x3fff) < 0x1400]
        ok(len(clubs) > 1000 and not any(nat(r) for r in clubs), "  %d clubs of slots 5+: none national" % len(clubs))
        both = sum(nat(r) for k, r in recs)
        ok(100 <= both <= 250 and all(slot(r) <= 4 for k, r in recs if nat(r)),
           "  %d national teams, all in slots 0-4" % both)

if not seen:
    print("SKIPPED the dump checks: no dump of a GigaPack world")
print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
