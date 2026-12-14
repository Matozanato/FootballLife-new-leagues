"""The regional championships of Asia (EAFF, AFF, SAFF, CAFA, WAFF, Gulf, Arab), Africa (CHAN, COSAFA,
CECAFA, WAFU, UNAF, Kagame), Oceania (Pacific Games, MSG, Polynesia) and Central America and the
Caribbean (UNCAF, Caribbean Cup, CONCACAF U-15) as cups of the world.

Reads the installed game and writes the changed files to OUT, in the same places under SiderAddons;
nothing in the game is touched.

    python tools/fl27_asia_regional.py GAME OUT [--dry]

Each cup is a competition row (a copy of the Libertadores'), a group master with one replica a group
(the Libertadores group stage, cut to the cup's size), a knockout (the Europa League's, or the super
cup's one-match row for a final) and its entries. The Master League plays the groups once
(legs=1, fl26swiss.dll) on the cup's own days, in the order the entries are written (group A
first); Cup mode gets every cup, on a template of its shape. Cups a world already has (by name) are
kept as they are, so the script adds what is missing. The Shopee Cup and the ASEAN Hyundai Cup lines
are replaced: their knockouts were rows of other competitions. The Intercontinental's Oceania place
goes to the OFC Pro League's champion.
"""
import argparse
import re
import shutil
from pathlib import Path

import mkleague as M

STEP, R_BACK, R_GROUP, R_GROUPS, NO_GROUP = 1024, 0x06, 0x0a, 0x10, 255
LIB_CID, LIB_GROUPS, UEL_KO, SUPER = 5, 9, 6, 7
CONF = {"AFC": 3, "CAF": 5, "CONCACAF": 6, "OFC": 7}  # the competition row's low three flag bits
DB = "livecpk/_FL26Fusion/common/etc/pesdb"
TABLES = ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin")
WORLDS = ("modules/fl26world.txt", "livecpk/_FL26Fusion/fl26world.txt")
CUPS_TXT, FOLDERS, CUPMODE, NATIONS = ("modules/fl26cups.txt", "modules/fl26cupfolders.txt",
                                        "modules/fl26cupmode.txt", "modules/fl26cupnations.txt")
TEAM = DB + "/Team.bin"
REPLACED = (33757, 33758)
CUPCONF = "modules/fl26cupconf.txt"
# the Intercontinental's Oceania place: the OFC Pro League's champion (league 1797, slot 1582), not the
# OFC Champions League's winner, plays the African-Asian-Pacific play-off
IC_OFC_OLD, IC_OFC_NEW, OFC_PRO_SLOT = " entry=16:0,2291:0 ", " entry=16:0,1797:1 ", 1582
IC_CIDS = (1, 6)  # the Intercontinental and its African-Asian-Pacific play-off, in Cup mode

# name, code, cid, groups, clubs a group, knockout clubs (2: the final), group days, knockout days,
# fill day, folder (Selecciones|... or Clubes|...), Cup mode, field. A field is national teams by
# name ("Japan", "Irán SUB-20") or league places (<league>:<position>), group A first.
CUPS = [
    ("Campeonato EAFF E-1", "FL_EAFFE1", 188, 1, 4, 2, (193, 196, 199), (203,), 186, "Selecciones|AFC|Mayores", True,
     ["Japan", "Korea Republic", "China PR", "Hong Kong"]),
    ("Campeonato Sub-15 de la EAFF", "FL_EAFFU15", 189, 2, 4, 4, (212, 215, 218), (219, 220, 221, 222, 224, 227, 231),
     205, "Selecciones|AFC|Sub 15", True,
     ["Japón SUB-15", "China Taipéi SUB-15", "Hong Kong SUB-15", "Mongolia SUB-15",
      "Corea DEL SUR SUB-15", "China SUB-15", "Corea DEL Norte SUB-15", "Macao SUB-15"]),
    ("Campeonato de la AFF", "FL_AFF", 190, 2, 5, 4, (342, 345, 348, 351, 354), (355, 356, 357, 358, 361, 364, 4),
     330, "Selecciones|AFC|Mayores", True,
     ["Thailand", "Malaysia", "Singapore", "Cambodia", "Timor-Leste",
      "Vietnam", "Indonesia", "Philippines", "Myanmar", "Laos"]),
    ("Campeonato de la SAFF", "FL_SAFF", 191, 2, 4, 4, (278, 281, 284), (285, 286, 287, 288, 290, 293, 297),
     268, "Selecciones|AFC|Mayores", True,
     ["India", "Kuwait", "Nepal", "Pakistan", "Lebanon", "Bangladesh", "Maldives", "Bhutan"]),
    ("Copa de Naciones de la CAFA", "FL_CAFANC", 192, 2, 4, 2, (241, 244, 247), (251,), 228, "Selecciones|AFC|Mayores",
     True, ["Uzbekistan", "Kyrgyzstan", "Turkmenistan", "Oman", "Iran", "Tajikistan", "Afghanistan", "India"]),
    ("Campeonato de la WAFF", "FL_WAFF", 193, 2, 4, 4, (318, 321, 324), (325, 326, 327, 328, 330, 333, 337),
     305, "Selecciones|AFC|Mayores", True,
     ["Jordan", "Iraq", "Syria", "Bahrain", "Saudi Arabia", "Lebanon", "Palestine", "Kuwait"]),
    ("Campeonato Sub-23 de la WAFF", "FL_WAFFU23", 194, 3, 3, 4, (262, 265, 268), (269, 270, 271, 272, 274, 277, 281),
     255, "Selecciones|AFC|Sub 23", True,
     ["Jordania SUB-23", "Siria SUB-23", "Yemen SUB-23", "Irak SUB-23", "Líbano SUB-23", "Omán SUB-23",
      "Arabia Saudita SUB-23", "Palestina SUB-23", "Kuwait SUB-23"]),
    ("Campeonato Sub-20 de la WAFF", "FL_WAFFU20", 195, 3, 4, 4, (40, 43, 46), (47, 48, 49, 50, 52, 55, 59),
     30, "Selecciones|AFC|Sub 20", True,
     ["Jordania SUB-20", "Siria SUB-20", "Yemen SUB-20", "Bahréin SUB-20",
      "Irak SUB-20", "Líbano SUB-20", "Omán SUB-20", "Qatar SUB-20",
      "Arabia Saudita SUB-20", "Palestina SUB-20", "Kuwait SUB-20", "Emiratos Árabes Unidos SUB-20"]),
    ("Campeonato Sub-17 de la WAFF", "FL_WAFFU17", 196, 2, 4, 4, (72, 75, 78), (79, 80, 81, 82, 84, 87, 91),
     60, "Selecciones|AFC|Sub 17", True,
     ["Jordania SUB-17", "Irak SUB-17", "Siria SUB-17", "Yemen SUB-17",
      "Arabia Saudita SUB-17", "Líbano SUB-17", "Palestina SUB-17", "Omán SUB-17"]),
    ("Campeonato Sub-20 de la CAFA", "FL_CAFAU20", 197, 2, 3, 2, (130, 133, 136), (140,), 120,
     "Selecciones|AFC|Sub 20", True,
     ["Uzbekistán SUB-20", "Tayikistán SUB-20", "Afganistán SUB-20",
      "Irán SUB-20", "Kirguistán SUB-20", "Turkmenistán SUB-20"]),
    ("Campeonato de Clubes del Mekong", "FL_MEKONG", 198, 0, 0, 4, (), (305, 306, 307, 308, 311, 315, 322), 300,
     "Clubes|AFC|Mayores", True, ["113:1", "146:1", "61:1", "460:1"]),
    ("Campeonato de Clubes de la SAFF", "FL_SAFFCC", 199, 0, 0, 8, (), (255, 256, 262, 269, 283, 290, 304), 248,
     "Clubes|AFC|Mayores", True, ["94:1", "485:1", "60:1", "461:1", "483:1", "1738:1", "457:1", "94:2"]),
    ("Copa Silk Way de la CAFA", "FL_SILKWAY", 200, 2, 4, 4, (207, 210, 213), (214, 215, 216, 217, 219, 222, 226),
     200, "Clubes|AFC|Mayores", True, ["74:1", "93:1", "110:1", "1737:1", "100:1", "171:1", "74:2", "93:2"]),
    ("Copa Shopee", "FL_SHOPEE", 201, 2, 6, 4, (268, 296, 324, 345, 30), (60, 61, 62, 63, 72, 79, 107), 250,
     "Clubes|AFC|Mayores", True,
     ["113:1", "146:2", "139:1", "181:1", "61:1", "462:1", "146:1", "113:2", "96:1", "456:1", "140:1", "139:2"]),
]

ASEAN = ["Indonesia", "Malasia", "Filipinas", "Brunéi", "Vietnam", "Laos", "Camboya", "Singapur",
         "Tailandia", "Birmania", "Timor Oriental", "Australia"]
SAFF_A, SAFF_B = ["India", "Bangladesh", "Nepal"], ["Pakistán", "Maldivas", "Bután"]
CAFA_A, CAFA_B = ["Uzbekistán", "Tayikistán", "Afganistán"], ["Irán", "Kirguistán", "Turkmenistán"]
COSAFA20 = ["Sudáfrica", "Zimbabue", "Mauricio", "Esuatini", "Angola", "Malaui", "Namibia", "Lesoto",
            "Zambia", "Mozambique", "Botsuana", "Comoras"]
CECAFA = ["Uganda", "Kenia", "Tanzania", "Ruanda", "Burundi", "Etiopía", "Sudán", "Sudán DEL SUR", "Yibuti"]
WAFUB = ["Ghana", "Nigeria", "Benín", "Togo", "Costa DE Marfil", "Burkina Faso", "Níger", "Senegal"]
UNAF = ["Argelia", "Marruecos", "Túnez", "Libia", "Egipto"]


def sub(names, cat):
    return ["%s %s" % (n, cat) for n in names]


KO7 = lambda d: tuple(d + k for k in (0, 1, 2, 3, 5, 8, 12))
CUPS += [
    ("Copa de Naciones del Golfo", "FL_GULFCUP", 202, 2, 4, 4, (355, 358, 361), (362, 363, 364, 365, 2, 5, 8), 345,
     "Selecciones|AFC|Mayores", True,
     ["Kuwait", "Qatar", "United Arab Emirates", "Oman", "Iraq", "Saudi Arabia", "Bahrain", "Yemen"]),
    ("Campeonato Sub-23 de la ASEAN", "FL_ASEANU23", 203, 3, 4, 4, (198, 201, 204), KO7(205), 190,
     "Selecciones|AFC|Sub 23", True, sub(ASEAN, "SUB-23")),
    ("Campeonato Sub-19 de la ASEAN", "FL_ASEANU19", 204, 3, 4, 4, (230, 233, 236), KO7(237), 222,
     "Selecciones|AFC|Sub 20", True, sub(ASEAN, "SUB-20")),
    ("Campeonato Sub-17 de la ASEAN", "FL_ASEANU17", 205, 3, 4, 4, (148, 151, 154), KO7(155), 140,
     "Selecciones|AFC|Sub 17", True, sub(ASEAN, "SUB-17")),
    ("Campeonato Sub-16 de la ASEAN", "FL_ASEANU16", 206, 3, 4, 4, (110, 113, 116), KO7(117), 100,
     "Selecciones|AFC|Sub 15", True, sub(ASEAN, "SUB-15")),
    ("Campeonato Sub-20 de la SAFF", "FL_SAFFU20", 207, 2, 3, 4, (300, 303, 306), KO7(307), 290,
     "Selecciones|AFC|Sub 20", True, sub(SAFF_A + SAFF_B, "SUB-20")),
    ("Campeonato Sub-17 de la SAFF", "FL_SAFFU17", 208, 2, 3, 4, (258, 261, 264), KO7(265), 250,
     "Selecciones|AFC|Sub 17", True, sub(SAFF_A + SAFF_B, "SUB-17")),
    ("Campeonato Sub-17 de la CAFA", "FL_CAFAU17", 209, 2, 3, 2, (156, 159, 162), (166,), 150,
     "Selecciones|AFC|Sub 17", True, sub(CAFA_A + CAFA_B, "SUB-17")),
    ("Campeonato Sub-23 de la CAFA", "FL_CAFAU23", 210, 2, 3, 2, (90, 93, 96), (100,), 85,
     "Selecciones|AFC|Sub 23", True, sub(CAFA_A + CAFA_B, "SUB-23")),
    ("Liga de Campeones de Clubes del Golfo", "FL_GULFCL", 211, 3, 4, 4, (255, 269, 283), (290, 291, 292, 293, 318, 332, 346),
     240, "Clubes|AFC|Mayores", True,
     ["162:1", "190:1", "121:1", "49:2", "178:1", "109:1", "144:1", "162:2", "190:2", "178:2", "49:1", "484:1"]),
    ("Copa de Campeones Árabe", "FL_ARABCC", 212, 4, 4, 8, (197, 200, 203), (204, 205, 208, 211, 215, 218, 222), 190,
     "Clubes|AFC|Mayores", True,
     ["162:1", "199:2", "212:1", "121:1", "199:1", "162:2", "143:1", "144:1",
      "205:1", "190:1", "204:1", "114:1", "178:1", "205:2", "109:1", "443:1"]),
    ("Campeonato Africano de Naciones", "FL_CHAN", 213, 4, 4, 8, (213, 216, 219), (220, 221, 223, 226, 229, 232, 236), 205,
     "Selecciones|CAF|Mayores", True,
     ["Kenya", "Morocco", "Angola", "Congo DR", "Tanzania", "Madagascar", "Mauritania", "Burkina Faso",
      "Uganda", "Algeria", "South Africa", "Niger", "Senegal", "Congo", "Sudan", "Nigeria"]),
    ("Copa COSAFA", "FL_COSAFA", 214, 4, 3, 4, (155, 158, 161), (162, 163, 164, 165, 166, 169, 172), 150,
     "Selecciones|CAF|Mayores", True,
     ["South Africa", "Zimbabwe", "Mauritius", "Angola", "Malawi", "Namibia",
      "Madagascar", "Mozambique", "Lesotho", "Comoros", "Botswana", "Zambia"]),
    ("Copa CECAFA", "FL_CECAFA", 215, 3, 3, 4, (330, 333, 336), KO7(337), 320, "Selecciones|CAF|Mayores", True,
     ["Uganda", "Kenya", "Tanzania", "Rwanda", "Burundi", "Ethiopia", "Sudan", "South Sudan", "Djibouti"]),
    ("Copa de Naciones WAFU-UFOA", "FL_WAFU", 216, 2, 4, 4, (33, 36, 39), KO7(40), 25, "Selecciones|CAF|Mayores", True,
     ["Ghana", "Nigeria", "Benin", "Niger", "Côte D'Ivoire", "Burkina Faso", "Togo", "Senegal"]),
    ("Torneo de la UNAF", "FL_UNAF", 217, 1, 5, 2, (70, 73, 76, 79, 82), (86,), 60, "Selecciones|CAF|Mayores", True,
     ["Algeria", "Egypt", "Libya", "Morocco", "Tunisia"]),
    ("Copa COSAFA Sub-20", "FL_COSAFAU20", 218, 3, 4, 4, (287, 290, 293), KO7(294), 280, "Selecciones|CAF|Sub 20", True,
     sub(COSAFA20, "SUB-20")),
    ("Copa COSAFA Sub-17", "FL_COSAFAU17", 219, 2, 4, 4, (218, 221, 224), KO7(225), 210, "Selecciones|CAF|Sub 17", True,
     sub(["Sudáfrica", "Zambia", "Malaui", "Comoras", "Angola", "Zimbabue", "Mozambique", "Botsuana"], "SUB-17")),
    ("Copa CECAFA Sub-20", "FL_CECAFAU20", 220, 3, 3, 4, (308, 311, 314), KO7(315), 300, "Selecciones|CAF|Sub 20", True,
     sub(CECAFA, "SUB-20")),
    ("Copa CECAFA Sub-17", "FL_CECAFAU17", 221, 2, 4, 4, (22, 25, 28), KO7(29), 15, "Selecciones|CAF|Sub 17", True,
     sub(["Uganda", "Kenia", "Etiopía", "Yibuti", "Tanzania", "Ruanda", "Burundi", "Sudán"], "SUB-17")),
    ("Copa WAFU-UFOA B Sub-20", "FL_WAFUU20", 222, 2, 4, 4, (197, 200, 203), KO7(204), 190, "Selecciones|CAF|Sub 20", True,
     sub(WAFUB, "SUB-20")),
    ("Copa WAFU-UFOA B Sub-17", "FL_WAFUU17", 223, 2, 4, 4, (118, 121, 124), KO7(125), 110, "Selecciones|CAF|Sub 17", True,
     sub(WAFUB, "SUB-17")),
    ("Torneo de la UNAF Sub-20", "FL_UNAFU20", 224, 1, 5, 2, (335, 338, 341, 344, 347), (351,), 330,
     "Selecciones|CAF|Sub 20", True, sub(UNAF, "SUB-20")),
    ("Torneo de la UNAF Sub-17", "FL_UNAFU17", 225, 1, 5, 2, (45, 48, 51, 54, 57), (61,), 40,
     "Selecciones|CAF|Sub 17", True, sub(UNAF, "SUB-17")),
    ("Copa Kagame de la CECAFA", "FL_KAGAME", 226, 3, 4, 4, (245, 248, 251), KO7(252), 230, "Clubes|CAF|Mayores", True,
     ["203:1", "211:2", "1739:1", "201:1", "208:1", "213:1", "451:1", "1917:1", "443:1", "211:1", "203:2", "449:1"]),
    ("Juegos del Pacífico", "FL_PACGAMES", 227, 2, 4, 4, (327, 330, 333), KO7(334), 320, "Selecciones|OFC|Mayores", True,
     ["Fiyi", "Islas Salomón", "Tahití", "Tonga", "Papúa Nueva Guinea", "Vanuatu", "Nueva Caledonia", "Samoa"]),
    ("Copa MSG de Melanesia", "FL_MSG", 228, 1, 5, 2, (82, 85, 88, 91, 94), (98,), 75, "Selecciones|OFC|Mayores", True,
     ["Fiyi", "Papúa Nueva Guinea", "Islas Salomón", "Vanuatu", "Nueva Caledonia"]),
    ("Copa de Polinesia", "FL_POLY", 229, 1, 4, 2, (155, 158, 161), (165,), 148, "Selecciones|OFC|Mayores", True,
     ["Tahití", "Samoa", "Tonga", "Samoa Americana"]),
    ("Copa Centroamericana", "FL_UNCAF", 230, 1, 6, 2, (20, 23, 26, 29, 32), (36,), 12, "Selecciones|CONCACAF|Mayores", True,
     ["Costa Rica", "Panama", "Honduras", "Guatemala", "El Salvador", "Nicaragua"]),
    ("Copa del Caribe", "FL_CARIBCUP", 231, 2, 4, 4, (155, 158, 161), (162, 163, 164, 165, 167, 170, 173), 148,
     "Selecciones|CONCACAF|Mayores", True,
     ["Jamaica", "Haiti", "Suriname", "Cuba", "Trinidad and Tobago", "Curacao", "Dominican Republic", "Guyana"]),
    ("Campeonato Sub-15 de CONCACAF", "FL_CONCU15", 232, 2, 4, 4, (205, 208, 211), KO7(212), 200,
     "Selecciones|CONCACAF|Sub 15", True,
     sub(["México", "Estados Unidos", "Costa Rica", "Jamaica", "Canadá", "Panamá", "Honduras", "EL Salvador"], "SUB-15")),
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


def installed(text):
    """{name: (master, ko, teams)} of the cups of this list a world file already has"""
    out = {}
    names = {cup[0] for cup in CUPS}
    for m in re.finditer(r"^ccup (\d+) ko=(\d+) (.*) name=(.+?)\r?$", text, re.M):
        if m.group(4) in names:
            clubs = re.search(r"(?:^| )clubs=(\S+)", m.group(3))
            out[m.group(4)] = (int(m.group(1)), int(m.group(2)),
                               [int(t) for t in clubs.group(1).split(",")] if clubs else [])
    return out


def plan(regs_used, todo):
    """a master with a free replica for each group and a knockout id, both free"""
    free = (r for r in range(3237, 63000) if r not in regs_used)
    out = []
    for cup in todo:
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


def build(src, out_root, dry, have):
    comp, regs, ents = (M.load(str(src / DB), n) for n in TABLES)
    C, R, E = split(comp, M.COMP), split(regs, M.REG), split(ents, M.ENT)
    used_cid = {M.comp_cid(c) for c in C}
    used = {rid(r) for r in R}
    todo = [cup for cup in CUPS if cup[0] not in have]
    taken = [cup[2] for cup in todo if cup[2] in used_cid]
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
    ids = plan(used, todo)
    made = []
    for cup in CUPS:
        if cup[0] in have:
            master, ko, teams = have[cup[0]]
            made.append(dict(name=cup[0], cid=cup[2], master=master, ko=ko, groups=cup[3], folder=cup[9],
                             cupmode=cup[10], national=cup[9].startswith("Selecciones"), teams=teams, line=None))
    for cup, (master, ko) in zip(todo, ids):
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
        c[M.FLAG_OFF] = (c[M.FLAG_OFF] & ~7) | CONF[folder.split("|")[1]]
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
            line += " adv=1" if groups > 1 and nko == groups else ""
            line += " kolike=%d" % SUPER if nko == 2 else ""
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
    new = [m["line"] for m in made if m["line"]]
    gone = [i for i, l in enumerate(lines) if any(l.startswith("ccup %d " % r) for r in REPLACED)]
    ours = [i for i, l in enumerate(lines) if any(m["line"] is None and l.startswith("ccup %d " % m["master"])
                                                   for m in made)]
    at = (ours[-1] + 1) if ours else gone[0] if gone else max(i for i, l in enumerate(lines) if l.startswith("ccup ")) + 1
    keep = lines[:at] + new + lines[at:]
    shift = len(new)
    drop = {i if i < at else i + shift for i in gone}
    out = nl.join(l for i, l in enumerate(keep) if i not in drop)
    if IC_OFC_OLD in out:
        out = out.replace(IC_OFC_OLD, IC_OFC_NEW)
    elif IC_OFC_NEW not in out:
        raise SystemExit("world file: no African-Asian-Pacific play-off line to send the OFC Pro League's champion")
    return out


def edit_list(text, old, new):
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = [l for l in text.split(nl) if not any(re.search(p, l) for p in old)]
    new = [l for l in new if l not in lines]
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
    rels = [f"{DB}/{n}" for n in TABLES] + list(WORLDS) + [CUPS_TXT, FOLDERS, CUPMODE, NATIONS, CUPCONF]
    if not a.dry:
        for rel in rels:
            (a.out / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src / rel, a.out / rel)
    M.CID_WIDE, M.CID_LIMIT = True, 4096
    have = installed((src / WORLDS[0]).read_bytes().decode("utf-8"))
    made = build(src, a.out, a.dry, have)
    if a.dry:
        for m in made:
            if m["line"]:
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
    rewrite(CUPMODE, ["cup %d %d %s %d %d" % (m["master"], m["ko"], template(m), m["groups"], m["cid"])
                      for m in made if m["cupmode"]], [r"^cup %d %d " % (m["master"], m["ko"]) for m in made])
    nations = [m for m in made if m["cupmode"] and m["national"]]
    empty = [m["name"] for m in nations if not m["teams"]]
    if empty:
        raise SystemExit("no national teams for %s" % empty)
    rewrite(NATIONS, ["nations %d %s" % (m["master"], " ".join(map(str, m["teams"]))) for m in nations],
            [r"^nations %d( |$)" % m["master"] for m in nations])
    path = a.out / CUPCONF
    text = path.read_bytes().decode("utf-8")
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    for cid in IC_CIDS:
        at = [i for i, l in enumerate(lines) if l.split(" ", 1)[0] == str(cid) and not l.startswith("#")]
        if len(at) != 1:
            raise SystemExit("%s: no line for the Intercontinental's cup %d" % (CUPCONF, cid))
        head, conf, slots = lines[at[0]].split(" ", 2)
        slots = slots.split(",")
        if str(OFC_PRO_SLOT) not in slots:
            lines[at[0]] = " ".join((head, conf, ",".join(slots + [str(OFC_PRO_SLOT)])))
    path.write_bytes(nl.join(lines).encode("utf-8"))
    print("%d cups written to %s" % (len(made), a.out))


def template(m):
    """the Cup mode cup whose phases it is cloned from: one group (3/4), the Asian Cup for nations
    (44/45), the Libertadores for clubs (9/10), a knockout (46/46)"""
    if not m["groups"]:
        return "46 46"
    if m["groups"] == 1:
        return "3 4"
    return "44 45" if m["national"] else "9 10"


if __name__ == "__main__":
    main()
