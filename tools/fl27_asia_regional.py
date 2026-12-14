"""Asia's regional championships (EAFF, AFF, SAFF, CAFA, WAFF, Mekong, Shopee) as cups of the world.

Reads the installed game and writes the changed files to OUT, in the same places under SiderAddons;
nothing in the game is touched.

    python tools/fl27_asia_regional.py GAME OUT [--dry]

Each cup is a competition row (a copy of the Libertadores'), a group master with one replica a group
(the Libertadores group stage, cut to the cup's size), a knockout (the Europa League's, or the super
cup's one-match row for a final) and its entries. The Master League plays the groups once
(legs=1, fl26swiss.dll) on the cup's own days, in the order the entries are written (group A
first); Cup mode gets the cups whose shape it already plays (groups of four, or a knockout only).
The Shopee Cup and the ASEAN Hyundai Cup lines are replaced: their knockouts were rows of other
competitions.
"""
import argparse
import re
import shutil
from pathlib import Path

import mkleague as M

STEP, R_BACK, R_GROUP, R_GROUPS, NO_GROUP = 1024, 0x06, 0x0a, 0x10, 255
LIB_CID, LIB_GROUPS, UEL_KO, SUPER = 5, 9, 6, 7
AFC = 3
DB = "livecpk/_FL26Fusion/common/etc/pesdb"
TABLES = ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin")
WORLDS = ("modules/fl26world.txt", "livecpk/_FL26Fusion/fl26world.txt")
CUPS_TXT, FOLDERS, CUPMODE, NATIONS = ("modules/fl26cups.txt", "modules/fl26cupfolders.txt",
                                        "modules/fl26cupmode.txt", "modules/fl26cupnations.txt")
TEAM = DB + "/Team.bin"
REPLACED = (33757, 33758)

# name, code, cid, groups, clubs a group, knockout clubs (2: the final), group days, knockout days,
# fill day, folder (Selecciones|... or Clubes|...), Cup mode, field. A field is national teams by
# name ("Japan", "Irán SUB-20") or league places (<league>:<position>), group A first.
CUPS = [
    ("Campeonato EAFF E-1", "FL_EAFFE1", 188, 1, 4, 2, (193, 196, 199), (203,), 186, "Selecciones|AFC|Mayores", False,
     ["Japan", "Korea Republic", "China PR", "Hong Kong"]),
    ("Campeonato Sub-15 de la EAFF", "FL_EAFFU15", 189, 2, 4, 4, (212, 215, 218), (219, 220, 221, 222, 224, 227, 231),
     205, "Selecciones|AFC|Sub 15", True,
     ["Japón SUB-15", "China Taipéi SUB-15", "Hong Kong SUB-15", "Mongolia SUB-15",
      "Corea DEL SUR SUB-15", "China SUB-15", "Corea DEL Norte SUB-15", "Macao SUB-15"]),
    ("Campeonato de la AFF", "FL_AFF", 190, 2, 5, 4, (342, 345, 348, 351, 354), (355, 356, 357, 358, 361, 364, 4),
     330, "Selecciones|AFC|Mayores", False,
     ["Thailand", "Malaysia", "Singapore", "Cambodia", "Timor-Leste",
      "Vietnam", "Indonesia", "Philippines", "Myanmar", "Laos"]),
    ("Campeonato de la SAFF", "FL_SAFF", 191, 2, 4, 4, (278, 281, 284), (285, 286, 287, 288, 290, 293, 297),
     268, "Selecciones|AFC|Mayores", True,
     ["India", "Kuwait", "Nepal", "Pakistan", "Lebanon", "Bangladesh", "Maldives", "Bhutan"]),
    ("Copa de Naciones de la CAFA", "FL_CAFANC", 192, 2, 4, 2, (241, 244, 247), (251,), 228, "Selecciones|AFC|Mayores",
     False, ["Uzbekistan", "Kyrgyzstan", "Turkmenistan", "Oman", "Iran", "Tajikistan", "Afghanistan", "India"]),
    ("Campeonato de la WAFF", "FL_WAFF", 193, 2, 4, 4, (318, 321, 324), (325, 326, 327, 328, 330, 333, 337),
     305, "Selecciones|AFC|Mayores", True,
     ["Jordan", "Iraq", "Syria", "Bahrain", "Saudi Arabia", "Lebanon", "Palestine", "Kuwait"]),
    ("Campeonato Sub-23 de la WAFF", "FL_WAFFU23", 194, 3, 3, 4, (262, 265, 268), (269, 270, 271, 272, 274, 277, 281),
     255, "Selecciones|AFC|Sub 23", False,
     ["Jordania SUB-23", "Siria SUB-23", "Yemen SUB-23", "Irak SUB-23", "Líbano SUB-23", "Omán SUB-23",
      "Arabia Saudita SUB-23", "Palestina SUB-23", "Kuwait SUB-23"]),
    ("Campeonato Sub-20 de la WAFF", "FL_WAFFU20", 195, 3, 4, 4, (40, 43, 46), (47, 48, 49, 50, 52, 55, 59),
     30, "Selecciones|AFC|Sub 20", False,
     ["Jordania SUB-20", "Siria SUB-20", "Yemen SUB-20", "Bahréin SUB-20",
      "Irak SUB-20", "Líbano SUB-20", "Omán SUB-20", "Qatar SUB-20",
      "Arabia Saudita SUB-20", "Palestina SUB-20", "Kuwait SUB-20", "Emiratos Árabes Unidos SUB-20"]),
    ("Campeonato Sub-17 de la WAFF", "FL_WAFFU17", 196, 2, 4, 4, (72, 75, 78), (79, 80, 81, 82, 84, 87, 91),
     60, "Selecciones|AFC|Sub 17", True,
     ["Jordania SUB-17", "Irak SUB-17", "Siria SUB-17", "Yemen SUB-17",
      "Arabia Saudita SUB-17", "Líbano SUB-17", "Palestina SUB-17", "Omán SUB-17"]),
    ("Campeonato Sub-20 de la CAFA", "FL_CAFAU20", 197, 2, 3, 2, (130, 133, 136), (140,), 120,
     "Selecciones|AFC|Sub 20", False,
     ["Uzbekistán SUB-20", "Tayikistán SUB-20", "Afganistán SUB-20",
      "Irán SUB-20", "Kirguistán SUB-20", "Turkmenistán SUB-20"]),
    ("Campeonato de Clubes del Mekong", "FL_MEKONG", 198, 0, 0, 4, (), (305, 306, 307, 308, 311, 315, 322), 300,
     "Clubes|AFC|Mayores", True, ["113:1", "146:1", "61:1", "460:1"]),
    ("Campeonato de Clubes de la SAFF", "FL_SAFFCC", 199, 0, 0, 8, (), (255, 256, 262, 269, 283, 290, 304), 248,
     "Clubes|AFC|Mayores", True, ["94:1", "485:1", "60:1", "461:1", "483:1", "1738:1", "457:1", "94:2"]),
    ("Copa Silk Way de la CAFA", "FL_SILKWAY", 200, 2, 4, 4, (207, 210, 213), (214, 215, 216, 217, 219, 222, 226),
     200, "Clubes|AFC|Mayores", True, ["74:1", "93:1", "110:1", "1737:1", "100:1", "171:1", "74:2", "93:2"]),
    ("Copa Shopee", "FL_SHOPEE", 201, 2, 6, 4, (268, 296, 324, 345, 30), (60, 61, 62, 63, 72, 79, 107), 250,
     "Clubes|AFC|Mayores", False,
     ["113:1", "146:2", "139:1", "181:1", "61:1", "462:1", "146:1", "113:2", "96:1", "456:1", "140:1", "139:2"]),
]


def rid(row):
    return int.from_bytes(row[M.R_ID:M.R_ID + 2], "little")


def split(blob, size):
    return [bytearray(blob[i:i + size]) for i in range(0, len(blob), size)]


def team_ids(path):
    import worldgame
    names = worldgame.team_names(str(path))
    by = {}
    for tid, raw in names.items():
        by.setdefault(raw.decode("utf-8", "replace").strip().casefold(), []).append(tid)
    return by


def nation(by, name):
    ids = by.get(name.casefold(), [])
    if len(ids) != 1:
        raise SystemExit("team %r: %d ids in Team.bin" % (name, len(ids)))
    return ids[0]


def plan(regs_used):
    """a master with a free replica for each group and a knockout id, both free"""
    free = (r for r in range(3237, 63000) if r not in regs_used)
    out = []
    for cup in CUPS:
        groups = cup[3]
        if groups:
            master = next(r for r in free if all(r + STEP * k not in regs_used for k in range(groups + 1)))
            ko = next(r for r in free if r != master)
            regs_used.update([master, ko] + [master + STEP * (g + 1) for g in range(groups)])
        else:
            master = ko = next(free)
            regs_used.add(ko)
        out.append((master, ko))
    return out


def build(src, out_root, dry):
    comp, regs, ents = (M.load(str(src / DB), n) for n in TABLES)
    C, R, E = split(comp, M.COMP), split(regs, M.REG), split(ents, M.ENT)
    used_cid = {M.comp_cid(c) for c in C}
    used = {rid(r) for r in R}
    taken = [cup[2] for cup in CUPS if cup[2] in used_cid]
    if taken:
        raise SystemExit("competition id(s) %s are taken in this world" % taken)
    lib = [r for r in R if M.reg_cid(r) == LIB_CID and rid(r) & 0x3ff == LIB_GROUPS]
    master_row = [r for r in lib if r[R_GROUP] == NO_GROUP]
    reps = sorted((r for r in lib if r[R_GROUP] != NO_GROUP), key=lambda r: r[R_GROUP])
    uel = [r for r in R if rid(r) == UEL_KO]
    sup = [r for r in R if rid(r) == SUPER]
    lib_comp = [c for c in C if M.comp_cid(c) == LIB_CID]
    if len(master_row) != 1 or len(reps) < 3 or len(uel) != 1 or len(sup) != 1 or len(lib_comp) != 1:
        raise SystemExit("this world has no Libertadores group stage, Europa League knockout or super cup row")
    cid_of_reg = {rid(r): M.reg_cid(r) for r in R}
    listed = {}
    for e in E:
        listed.setdefault(M.ent_cid(e), []).append((e[M.E_ORDER], int.from_bytes(e[M.E_TEAM:M.E_TEAM + 4], "little")))
    eid = max(int.from_bytes(e[M.E_EID:M.E_EID + 4], "little") for e in E)
    by = team_ids(src / TEAM)
    ids = plan(used)
    made = []
    for cup, (master, ko) in zip(CUPS, ids):
        name, code, cid, groups, per, nko, gdays, days, fill, folder, cupmode, field = cup
        national = folder.startswith("Selecciones")
        n = groups * per if groups else nko
        if len(field) != n:
            raise SystemExit("%s: %d places for %d clubs" % (name, len(field), n))
        if national:
            teams = [nation(by, t) for t in field]
            places = None
        else:
            places = [tuple(map(int, p.split(":"))) for p in field]
            teams = []
            for reg, pos in places:
                lst = [t for _o, t in sorted(listed.get(cid_of_reg.get(reg), []))]
                if len(lst) < pos:
                    raise SystemExit("%s: league %d has %d clubs, place %d asked" % (name, reg, len(lst), pos))
                teams.append(next(t for t in lst[pos - 1:] + lst if t not in teams))
        if len(set(teams)) != len(teams):
            raise SystemExit("%s: a team twice" % name)
        c = bytearray(lib_comp[0])
        M.set_comp_cid(c, cid)
        M.put(c, M.CODE_OFF, code, M.COMP - M.CODE_OFF)
        c[M.FLAG_OFF] = (c[M.FLAG_OFF] & ~7) | AFC
        C.append(c)
        new = []
        for r in (master_row + reps[:groups] if groups else []):
            g = bytearray(r)
            g[M.R_BELOW:M.R_BELOW + 2] = bytes(2)
            M.set_reg_cid(g, cid)
            grp = g[R_GROUP]
            g[M.R_ID:M.R_ID + 2] = (master if grp == NO_GROUP else master + (grp + 1) * STEP).to_bytes(2, "little")
            if grp == NO_GROUP:
                g[M.R_TEAMS] = (g[M.R_TEAMS] & ~0x3f) | n
                g[R_GROUPS] = (g[R_GROUPS] & ~0x1f) | groups
            else:
                g[R_BACK:R_BACK + 2] = master.to_bytes(2, "little")
                g[M.R_TEAMS] = (g[M.R_TEAMS] & ~0x3f) | per
            new.append(g)
        k = bytearray((sup if nko == 2 else uel)[0])
        k[M.R_BELOW:M.R_BELOW + 2] = bytes(2)
        k[M.R_ID:M.R_ID + 2] = ko.to_bytes(2, "little")
        M.set_reg_cid(k, cid)
        k[M.R_TEAMS] = (k[M.R_TEAMS] & ~0x3f) | nko
        new.append(k)
        for g in new:
            M.put_names(g, 0, name)
        R.extend(new)
        for i, t in enumerate(teams):
            e = bytearray(M.ENT)
            e[M.E_TEAM:M.E_TEAM + 4] = t.to_bytes(4, "little")
            eid += 1
            e[M.E_EID:M.E_EID + 4] = eid.to_bytes(4, "little")
            M.set_ent_cid(e, cid)
            e[M.E_ORDER] = i + 1
            E.append(e)
        if groups:
            line = "ccup %d ko=%d groups=%d entry=%s" % (master, ko, groups, ",".join(
                "0:0" for _ in teams) if national else ",".join("%d:%d" % p for p in places))
            if national:
                line += " clubs=" + ",".join(map(str, teams))
            line += " fill=%d national=1 gdays=%s legs=1" % (fill, ",".join(map(str, gdays)))
            line += " adv=1 kolike=%d" % SUPER if nko == 2 and groups > 1 else ""
            line += " kolike=%d" % SUPER if nko == 2 and groups == 1 else ""
        else:
            line = "ccup %d ko=%d groups=0 entry=%s fill=%d national=1" % (
                ko, ko, ",".join("%d:%d" % p for p in places), fill)
        line += " days=%s name=%s" % (",".join(map(str, days)), name)
        made.append(dict(name=name, cid=cid, master=master, ko=ko, groups=groups, folder=folder, cupmode=cupmode,
                         national=national, teams=teams, line=line))
        print("%-32s cid %d  %s  %s" % (name, cid, "groups %d (%d x %d) ko %d (%d)" % (master, groups, per, ko, nko)
                                         if groups else "knockout %d (%d)" % (ko, nko), " ".join(map(str, teams))))
    if not dry:
        M.write_tables(str(out_root / "livecpk/_FL26Fusion"), b"".join(C), b"".join(R), b"".join(E))
    return made


def edit_world(text, made):
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    gone = [i for i, l in enumerate(lines) if any(l.startswith("ccup %d " % r) for r in REPLACED)]
    if len(gone) != len(REPLACED):
        raise SystemExit("world file: %d of the replaced cup lines found" % len(gone))
    for m in made:
        if any(l.startswith("ccup %d " % m["master"]) for l in lines):
            raise SystemExit("world file: cup %d is there already" % m["master"])
    at = gone[0]
    keep = [l for i, l in enumerate(lines) if i not in gone]
    keep[at:at] = [m["line"] for m in made]
    return nl.join(keep)


def edit_list(text, old, new):
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = [l for l in text.split(nl) if not any(re.search(p, l) for p in old)]
    end = len(lines) - (1 if lines and lines[-1] == "" else 0)
    lines[end:end] = new
    return nl.join(lines)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("game", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--dry", action="store_true")
    a = p.parse_args()
    src = a.game / "SiderAddons"
    rels = [f"{DB}/{n}" for n in TABLES] + list(WORLDS) + [CUPS_TXT, FOLDERS, CUPMODE, NATIONS]
    if not a.dry:
        for rel in rels:
            (a.out / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / rel, a.out / rel)
    M.CID_WIDE, M.CID_LIMIT = True, 4096
    made = build(src, a.out, a.dry)
    if a.dry:
        for m in made:
            print(m["line"])
        return
    for rel in WORLDS:
        path = a.out / rel
        path.write_bytes(edit_world(path.read_bytes().decode("utf-8"), made).encode("utf-8"))
    gone = [r"^cup 306[56] 3375[78] ", r"\|306[56]\|3375[78]\|"]
    def rewrite(rel, new, old=()):
        path = a.out / rel
        path.write_bytes(edit_list(path.read_bytes().decode("utf-8"), old, new).encode("utf-8"))
    rewrite(CUPS_TXT, ["cup %d %d name=%s" % (m["cid"], m["master"], m["name"]) for m in made], gone)
    rewrite(FOLDERS, ["folder %s|Copa|%d|%d|%s" % (m["folder"], m["cid"], m["master"], m["name"]) for m in made], gone)
    rewrite(CUPMODE, ["cup %d %d %s %d %d" % (m["master"], m["ko"],
                                               ("44 45" if m["national"] else "9 10") if m["groups"] else "46 46",
                                               m["groups"], m["cid"]) for m in made if m["cupmode"]])
    rewrite(NATIONS, ["nations %d %s" % (m["master"], " ".join(map(str, m["teams"])))
                      for m in made if m["cupmode"] and m["national"]])
    print("%d cups written to %s" % (len(made), a.out))


if __name__ == "__main__":
    main()
