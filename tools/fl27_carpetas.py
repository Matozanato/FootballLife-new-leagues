"""Folders in Select Team for leagues that come in groups.

    python tools/fl27_carpetas.py --root <livecpk world> [--apply]

A country's leagues that are groups of one competition go in one folder (confsub / confsubnames,
read by fl26confgroups): names ending in a group letter (A-F), "grupo/serie/zona/región X", a number or a Roman
numeral, when the leagues share a tier (LigaPro Serie A and Serie B are two divisions); and every league named Departamental, Preferente,
Interligas... of a country. Spain and Colombia get their own layout: Primera, Segunda and Tercera
Federación each a folder; "Regionales" with a folder per level (Preferente, Primera, Segunda, Tercera,
Cuarta); Colombia's Supercopa Juvenil FCF Sub-20, Torneo sub-20 B and Torneo promesas sub-23.
Leagues already in a folder keep it, except those of the layouts above (rebuilt every run) and those
that inherited the folder of the league they were built beside. Backs up before writing.
"""

import argparse
import collections
import re
import shutil
import sys
import time
from pathlib import Path

LETTER = re.compile(r"(?i)^(.*?)\s+(?:-\s+)?(?:(?:grupo|group|groupe|gr\.|zona|zone|serie|girone|poule|región)\s+)?([A-F])$")
GROUPED = re.compile(r"(?i)^(.*?)\s+(?:-\s+)?(?:grupo|group|groupe|gr\.|zona|zone|serie|girone|poule|región)\s+(\w{1,3})$")
NUMBER = re.compile(r"^(.*?)\s+(\d{1,2}|[IVX]+)$")
KEYWORD = re.compile(r"(?i)^(departamental|preferente|interligas?|estatal(?:es)?|regional(?:es)?|nacional(?:es)?)\b")
SPAIN, COLOMBIA = 236, 148
SPAIN_RULES = [
    (r"^Primera Federación [AB]$", None, "Primera Federación"),
    (r"^Segunda Federación \d+$", None, "Segunda Federación"),
    (r"^Tercera Federación \d+$", None, "Tercera Federación"),
    (r"^Preferente ", "Regionales", "Preferente"),
    (r"^Primera (?!Federación|División)", "Regionales", "Primera regional"),
    (r"^Segunda (?!Federación|División)", "Regionales", "Segunda regional"),
    (r"^Tercera (?!Federación|División)", "Regionales", "Tercera regional"),
    (r"^Cuarta ", "Regionales", "Cuarta regional"),
]
COLOMBIA_RULES = [
    (r"^Supercopa Juvenil FCF Sub-20 grupo", None, "Supercopa Juvenil FCF Sub-20"),
    (r"^Torneo sub-20 B grupo", None, "Torneo sub-20 B"),
    (r"^Torneo promesas sub-23 [AB]$", None, "Torneo promesas sub-23"),
]


def family(name, tier, tiers):
    m = KEYWORD.match(name)
    if m and name.lower() != m[1].lower():
        word = m[1]
        return word[:1].upper() + word[1:].lower(), None
    for rx in (LETTER, GROUPED):
        m = rx.match(name)
        if m and m[1]:
            return m[1], tier
    m = NUMBER.match(name)
    if m and m[1]:
        return m[1], tier
    return None, None


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    wf = Path(a.root) / "fl26world.txt"
    module_wf = Path(a.root).parent.parent / "modules/fl26world.txt"
    before = wf.read_bytes()
    bom = before[:3] == b"\xef\xbb\xbf"
    eol = "\r\n" if b"\r\n" in before else "\n"
    lines = before.decode("utf-8-sig").splitlines()
    i_sub = next(i for i, l in enumerate(lines) if l.startswith("confsub "))
    i_names = next(i for i, l in enumerate(lines) if l.startswith("confsubnames "))
    member = {int(s): int(f) for s, f in re.findall(r"(\d+):(\d+)", lines[i_sub].split("=", 1)[1])}
    folders = {int(f): [int(p), int(c), n] for f, p, c, n in
               re.findall(r"(\d+):(\d+):(\d+):([^|]+)", lines[i_names].split(" ", 1)[1])}
    leagues = []
    for l in lines:
        m = re.match(r"league (\d+) .*?\bcountry=(\d+) .*?\bslot=(\d+) .*?\btier=(\d+).*? name=(.*)$", l)
        if m and m[4] != "0":
            leagues.append((int(m[2]), int(m[3]), int(m[4]), m[5].strip()))
    next_id = max(folders) + 1

    def folder(name, parent=0):
        nonlocal next_id
        for f, (p, _c, n) in folders.items():
            if n == name and p == parent and f in mine:
                return f
        f, next_id = next_id, next_id + 1
        folders[f] = [parent, 0, name]
        mine.add(f)
        return f

    mine = set()
    managed = {}
    for country, rules in ((SPAIN, SPAIN_RULES), (COLOMBIA, COLOMBIA_RULES)):
        for c, slot, tier, name in leagues:
            if c != country:
                continue
            for rx, parent, label in rules:
                if re.search(rx, name):
                    managed[slot] = (country, parent, label)
                    break
    for slot, (country, parent, label) in managed.items():
        p = folder(parent) if parent else 0
        member[slot] = folder(label, p)

    fam = collections.defaultdict(list)
    tiers = collections.defaultdict(set)
    for c, slot, tier, name in leagues:
        if slot in managed:
            continue
        key, t = family(name, tier, tiers)
        if key:
            fam[c, key, t].append((slot, name))
    added = 0
    for (c, key, _t), v in sorted(fam.items(), key=lambda kv: (kv[0][0], kv[0][1], kv[0][2] or 0)):
        if len(v) < 2:
            continue
        free = [s for s, _n in v if s not in member]
        if not free:
            continue
        f = folder(key.strip(" -"))
        for s in free:
            member[s] = f
            added += 1
        print("%3d %-40s %2d ligas  %s" % (c, key, len(v), ", ".join(n for _s, n in v[:4])))
    while True:
        used = set(member.values()) | {p for p, _c, _n in folders.values()}
        empty = [f for f in folders if f not in used]
        if not empty:
            break
        for f in empty:
            print("carpeta vacía fuera: %s" % folders.pop(f)[2])
    print("carpetas nuevas o rehechas: %d; ligas de España/Colombia ordenadas: %d; otras ligas en carpeta: %d"
          % (len(mine), len(managed), added))
    lines[i_sub] = "confsub slots=" + ",".join("%d:%d" % kv for kv in sorted(member.items()))
    lines[i_names] = "confsubnames " + "|".join("%d:%d:%d:%s" % (f, p, c, n)
                                                for f, (p, c, n) in sorted(folders.items()))
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return
    bak = Path("D:/FL27-backups/carpetas-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    shutil.copy2(wf, bak / "fl26world.txt")
    text = (eol.join(lines) + eol).encode("utf-8-sig" if bom else "utf-8")
    wf.write_bytes(text)
    if module_wf.exists():
        shutil.copy2(module_wf, bak / "modules-fl26world.txt")
        module_wf.write_bytes(text)
    print("escrito. respaldo:", bak)


if __name__ == "__main__":
    main()
