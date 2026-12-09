# -*- coding: utf-8 -*-
"""One writing standard: first letter capital, the rest lower case (no ALL CAPS), Spanish preferred.

    python tools/fl27_case_names.py --root <livecpk world> [--modules <SiderAddons/modules>] [--apply]

* Country.bin: every name field written in capitals (AFGANISTÁN, AFEGANISTÃO ...) -> Afganistán, Afeganistão.
* Team.bin, selection teams (one-team leagues of groups 6-13): every capitalised name field takes the
  team's Spanish name (+0x9E); the country field (+0xE4) is written normally (USA stays).
* fl26world.txt: league names and folder names in capitals (TOPLYGA -> Toplyga, MLS NEXT U17 -> MLS Next U17).
Acronyms stay as they are: up to three letters, no vowel (NPSL, HNL), a digit (U17) or in KEEP.
Backs up under D:\\FL27-backups\\case-names-<stamp>.
"""

import argparse
import collections
import re
import shutil
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_menu_regroup as R
import pesdb

SELG = {6, 7, 8, 9, 10, 12, 13}
SMALL = {"de", "del", "la", "las", "los", "el", "y", "e", "da", "do", "dos", "of", "and", "the", "d'", "en", "o"}
KEEP = {"UEFA", "AFC", "CAF", "OFC", "FIFA", "CONMEBOL", "CONCACAF", "CONIFA", "WUFA", "USA", "RDC", "MLS", "UAE", "RPC"}
LANG = (0x170, 0x1B6, 0x1FC, 0x242, 0x288, 0x2CE, 0x314, 0x35A, 0x3A0, 0x3E6, 0x42C)


def is_caps(s):
    letters = [c for c in s if c.isalpha()]
    return len(letters) >= 4 and all(c.isupper() for c in letters)


def keep_token(t):
    letters = "".join(c for c in t if c.isalpha())
    return (t in KEEP or any(c.isdigit() for c in t) or len(letters) <= 3
            or not re.search(r"[AEIOUÁÉÍÓÚÃÕÂÊÔÜÏ]", letters.upper()) and len(letters) > 0)


def smart(s):
    out = []
    for i, w in enumerate(s.split(" ")):
        parts = []
        for p in w.split("-"):
            if keep_token(p):
                parts.append(p)
            else:
                low = p.replace("İ", "i").lower()
                parts.append(low if (i > 0 and low in SMALL) else low[:1].upper() + low[1:])
        out.append("-".join(parts))
    return " ".join(out)


def cs(b):
    return b.split(b"\0")[0].decode("utf-8", "replace")


def put(buf, off, s, size=70):
    enc = s.encode("utf-8")[:size - 1]
    buf[off:off + size] = enc + b"\0" * (size - len(enc))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--modules")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    ex = collections.defaultdict(list)

    cb = bytearray(pesdb.wesys_unpack((db / "Country.bin").read_bytes()))
    assert pesdb.wesys_pack(bytes(cb)) == (db / "Country.bin").read_bytes()
    n_c = 0
    for i in range(0, len(cb), 1420):
        for off in range(148, 1420 - 70 + 1, 70):
            s = cs(cb[i + off:i + off + 70])
            if is_caps(s):
                new = smart(s)
                if new != s:
                    put(cb, i + off, new)
                    n_c += 1
                    if len(ex["country"]) < 6:
                        ex["country"].append((s, new))

    lines, lg = R.parse(root / "fl26world.txt")
    cg = next(l for l in lines if l.startswith("confgroups "))
    slots = {int(x): int(y) for x, y in re.findall(r"(\d+):(\d+)", re.search(r"\bslots=(\S*)", cg).group(1))}
    tb = bytearray(pesdb.wesys_unpack((db / "Team.bin").read_bytes()))
    assert pesdb.wesys_pack(bytes(tb)) == (db / "Team.bin").read_bytes()
    off = {struct.unpack_from("<I", tb, o + 8)[0]: o for o in range(0, len(tb), 1532)}
    ents = collections.defaultdict(list)
    for e in pesdb.entry_rows(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())):
        ents[e["comp"]].append(e["team"])
    n_t = 0
    for d in lg:
        if slots.get(d["slot"]) in SELG and d["clubs"] == 1:
            for t in ents[d["cid"]]:
                o = off[t]
                es = cs(tb[o + 0x9E:o + 0x9E + 70])
                if is_caps(es):
                    es = smart(es)
                    put(tb, o + 0x9E, es)
                for f in LANG:
                    s = cs(tb[o + f:o + f + 70])
                    if is_caps(s) and es:
                        put(tb, o + f, es)
                        n_t += 1
                        if len(ex["team"]) < 6:
                            ex["team"].append((s, es))
                s = cs(tb[o + 0xE4:o + 0xE4 + 70])
                if is_caps(s):
                    put(tb, o + 0xE4, smart(s))
                    n_t += 1

    n_w = 0
    new_lines = []
    for l in lines:
        if l.startswith("league ") and " name=" in l:
            head, name = l.split(" name=", 1)
            if is_caps(name):
                new = smart(name)
                ex["liga"].append((name, new))
                l = head + " name=" + new
                n_w += 1
        elif l.startswith("confsubnames "):
            def fix(m):
                nonlocal n_w
                if is_caps(m.group(2)):
                    n_w += 1
                    ex["carpeta"].append((m.group(2), smart(m.group(2))))
                    return m.group(1) + smart(m.group(2))
                return m.group(0)
            l = re.sub(r"(\d+:\d+:\d+:)([^|]*)", fix, l)
        new_lines.append(l)

    print("Country.bin campos:", n_c, "| Team.bin campos:", n_t, "| mundo (ligas y carpetas):", n_w)
    for k, v in ex.items():
        print(" ", k, v[:8])
    if a.apply:
        sys.exit("desactivado: escribe fuera del campo; usa fl27_fix_case_overflow.py")
    if not a.apply:
        return
    bak = Path("D:/FL27-backups/case-names-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    for p in (db / "Country.bin", db / "Team.bin", root / "fl26world.txt"):
        shutil.copy2(p, bak / p.name)
    (db / "Country.bin").write_bytes(pesdb.wesys_pack(bytes(cb)))
    (db / "Team.bin").write_bytes(pesdb.wesys_pack(bytes(tb)))
    text = "\n".join(new_lines)
    raw = (root / "fl26world.txt").read_bytes()
    nl = "\r\n" if b"\r\n" in raw else "\n"
    out = nl.join(new_lines) + (nl if raw.endswith(b"\n") else "")
    (root / "fl26world.txt").write_text(out, encoding="utf-8", newline="")
    if a.modules and (Path(a.modules) / "fl26world.txt").exists():
        shutil.copy2(bak / "fl26world.txt", bak / "modules-fl26world.txt")
        shutil.copy2(root / "fl26world.txt", Path(a.modules) / "fl26world.txt")
    print("hecho. respaldo:", bak)


if __name__ == "__main__":
    main()
