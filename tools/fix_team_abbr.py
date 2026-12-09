r"""fix_team_abbr.py <world> [--apply]  -> every team abbreviation fits the game's 4-byte buffer

The exe copies a team's abbreviation (Team.bin +0x372, or +0x566 when the record's flags say so)
with strcpy_s into a 4-byte field (0x1414f5b09: dst +0x4a, size 4). A longer string -- four bytes
or more, an accented letter counts two in UTF-8 -- makes strcpy_s fail with FAST_FAIL_INVALID_ARG:
BEX64 in ucrtbase on entering Kick Off (dump of 09.12.2026). Injected selections took the last
letters of their name ("SUB-15", "NETSK"); this writes three ASCII letters instead: the senior
team's abbreviation for an age-group side, otherwise the initials of the name.

<world> is the folder holding common\etc\pesdb\Team.bin. Without --apply nothing is written.
"""
import os, re, struct, sys, unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pesdb

REC = 1532
NAME = 368
FIELDS = (0x372, 0x566)
WIDTH = 4
AGE = re.compile(r"\s+SUB-\d+$")
OVERRIDE = {81988: "DON", 81989: "LUH"}


def strlen(b):
    n = b.find(b"\0")
    return len(b) if n < 0 else n


def fold(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s) if c.isascii() and (c.isalnum() or c == " ")).upper()


def is_valid(raw):
    return raw.isascii() and len(raw) < WIDTH


def get_initials(name):
    words = fold(name).split()
    if len(words) >= 3:
        code = "".join(w[0] for w in words[:3])
    elif len(words) == 2:
        code = words[0][:2] + words[1][0]
    else:
        code = (words[0] if words else "XXX")[:3]
    return code.ljust(3, "X")


def plan_fixes(raw):
    rows = [raw[i:i + REC] for i in range(0, len(raw), REC)]
    senior = {}
    for r in rows:
        a = r[0x372:0x372 + strlen(r[0x372:0x372 + 64])]
        if len(a) == 3 and a.isascii():
            senior.setdefault(pesdb.cstr(r[NAME:NAME + 70]), a.decode("ascii"))
    fixes = []
    for k, r in enumerate(rows):
        tid = struct.unpack_from("<I", r, 8)[0]
        name = pesdb.cstr(r[NAME:NAME + 70])
        for off in FIELDS:
            cur = r[off:off + strlen(r[off:off + 64])]
            if not cur or is_valid(cur):
                continue
            base = AGE.sub("", name)
            code = OVERRIDE.get(tid) or (senior.get(base) if base != name else None) or get_initials(name)
            fixes.append((k, off, tid, name, cur, code, strlen(r[off:off + 64])))
    return fixes


def apply_fixes(raw, fixes):
    out = bytearray(raw)
    for k, off, _, _, _, code, n in fixes:
        p = k * REC + off
        out[p:p + max(n, WIDTH)] = code.encode("ascii").ljust(max(n, WIDTH), b"\0")
    return bytes(out)


def main(argv):
    args = [a for a in argv[1:] if not a.startswith("--")]
    if not args:
        print(__doc__)
        return 2
    path = os.path.join(args[0], "common", "etc", "pesdb", "Team.bin")
    packed = open(path, "rb").read()
    raw = pesdb.wesys_unpack(packed)
    fixes = plan_fixes(raw)
    for _, off, tid, name, cur, code, _ in fixes:
        print("%6d +0x%x %-8s -> %s  %s" % (tid, off, cur.decode("utf-8", "replace"), code, name))
    print("%d abbreviation(s) too long for the 4-byte field" % len(fixes))
    if "--apply" in argv and fixes:
        fixed = apply_fixes(raw, fixes)
        assert len(fixed) == len(raw) and not plan_fixes(fixed)
        open(path, "wb").write(pesdb.wesys_pack(fixed, packed[:3]))
        print("written:", path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
