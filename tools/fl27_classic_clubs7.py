"""Clubes Clasicos 7/7: the 31 Club World Cup winners the six existing
"Clubes Clasicos" leagues do not have, in one more slot of group 12.

    python tools/fl27_classic_clubs7.py --root <livecpk world> [--apply]

The requested list is docs/research/data/fl27-clasicos-pedidos-7.txt (the
34 teams of the user's list).  A requested team already present as a classic
team (same year and club) is skipped and reported; 2006 Al Ahly, 2007 Urawa
Red Diamonds and 2013 Atletico Mineiro are already in 1/6, 2/6 and 1/6.

Every missing team is cloned from the game's current club with the same name
(or, when that club is only a filler copy, from another real squad of its
country), with new team, coach, staff, player and assignment ids.  The club's
crest is copied; Guangzhou Evergrande's is made from the picture in
tools/fl27_assets.  The team record keeps the source colours, kits and country,
its T_POOL byte is set to 0x07 (the game's classic-team filing: no Other group
and the classic kind) and its name is written as "AAAA Club" in every language
slot.

The league is exhibition=1: like the game's native classic teams it is for
Kick Off / exhibition and never enters a Master League season, so its players
do not age or move in a career.  The six existing leagues are renamed 1/7..6/7
and keep their current behaviour.

Backs up every table, both world files and any crest it overwrites under
D:/FL27-backups/classic-clubs7-<stamp>, and restores them if verification fails.
"""

import argparse
import collections
import re
import shutil
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mkleague as M
import pesdb
import playeredit as E
from PIL import Image

M.CID_WIDE = True

REQUESTED = HERE.parent / "docs/research/data/fl27-clasicos-pedidos-7.txt"
GUANGZHOU = HERE / "fl27_assets/guangzhou_evergrande.png"
OLD_CIDS = (3342, 3352, 3353, 3354, 3361, 3362)
NEW_CID = 0
NEW_CODE = "FL_CLASSIC_CLUBS_7"
LEAGUES = 7
LEAGUE_NAME = "Clubes Clásicos %d/%d"
GROUP = 12
SLOT_FIRST, SLOT_END = 362, 6400
SERVED_FIXED = {850, 851, 852}
T_COACH, T_ID, T_STAFF, T_ES, T_EN, T_ABBR = 0x00, 0x08, 0x0C, 0x9E, 0x170, 0x372
NAME_LEN = 70
T_POOL = 0x4F
T_NATIONAL = 0x53

# (year, canonical club, name shown, abbreviation, source team, crest team/None)
NEW = [
    (2007, "millonarios", "Millonarios", "MIL", 1258, None),
    (2017, "millonarios", "Millonarios", "MIL", 1258, None),
    (2012, "millonarios", "Millonarios", "MIL", 1258, None),
    (2010, "tp mazembe", "TP Mazembe", "TPM", 77097, None),
    (2013, "raja casablanca", "Raja Casablanca", "RCA", 77219, None),
    (2011, "esperance de tunis", "Espérance de Tunis", "EST", 9033, None),
    (2007, "etoile du sahel", "Étoile du Sahel", "ESS", 77383, None),
    (2014, "es setif", "ES Sétif", "SET", 76996, None),
    (2014, "moghreb tetouan", "Moghreb Tétouan", "MAT", 77216, None),
    (2016, "mamelodi sundowns", "Mamelodi Sundowns", "SUN", 77335, None),
    (2017, "wydad casablanca", "Wydad Casablanca", "WAC", 9030, None),
    (2016, "kashima antlers", "Kashima Antlers", "KAS", 146, None),
    (2018, "al ain", "Al-Ain", "AIN", 66871, None),
    (2000, "al nassr", "Al-Nassr", "NAS", 2577, None),
    (2005, "al ittihad", "Al-Ittihad", "ITT", 1350, None),
    (2006, "jeonbuk", "Jeonbuk Hyundai Motors", "JEO", 65815, None),
    (2008, "gamba osaka", "Gamba Osaka", "GAM", 157, None),
    (2009, "pohang steelers", "Pohang Steelers", "POH", 71627, None),
    (2011, "al sadd", "Al-Sadd", "SAD", 69709, None),
    (2012, "ulsan hyundai", "Ulsan Hyundai", "ULS", 69710, None),
    (2013, "guangzhou evergrande", "Guangzhou Evergrande", "GZE", 4094, "custom"),
    (2012, "sanfrecce hiroshima", "Sanfrecce Hiroshima", "SFR", 159, None),
    (2012, "monterrey", "Monterrey", "MTY", 1778, None),
    (2016, "america", "América", "AME", 1264, None),
    (2000, "necaxa", "Necaxa", "NEC", 1264, 77549),
    (2005, "saprissa", "Deportivo Saprissa", "SAP", 77465, None),
    (2017, "pachuca", "Pachuca", "PAC", 1265, 77557),
    (2014, "cruz azul", "Cruz Azul", "CAZ", 1265, None),
    (2018, "guadalajara", "Guadalajara", "GUA", 83311, None),
    (2006, "internacional", "Internacional", "SCI", 1252, None),
    (2014, "auckland city", "Auckland City", "AUC", 73317, None),
]

ALIASES = {
    "tout puissant mazembe": "tp mazembe",
    "raja": "raja casablanca",
    "raja club athletic": "raja casablanca",
    "esperance": "esperance de tunis",
    "esperance tunis": "esperance de tunis",
    "esperance sportive de tunis": "esperance de tunis",
    "etoile sportive du sahel": "etoile du sahel",
    "ma tetouan": "moghreb tetouan",
    "moghreb athletic tetouan": "moghreb tetouan",
    "sundowns": "mamelodi sundowns",
    "wydad": "wydad casablanca",
    "wydad athletic club": "wydad casablanca",
    "al ain fc": "al ain",
    "al nassr fc": "al nassr",
    "al ittihad club": "al ittihad",
    "al ittihad jeddah": "al ittihad",
    "jeonbuk": "jeonbuk",
    "jeonbuk hyundai motors": "jeonbuk",
    "gamba": "gamba osaka",
    "fc pohang steelers": "pohang steelers",
    "al sadd sc": "al sadd",
    "ulsan hd fc": "ulsan hyundai",
    "ulsan": "ulsan hyundai",
    "guangzhou evergrande taobao": "guangzhou evergrande",
    "cf monterrey": "monterrey",
    "club america": "america",
    "america de mexico": "america",
    "cd necaxa": "necaxa",
    "deportivo saprissa": "saprissa",
    "pachuca cf": "pachuca",
    "cd cruz azul": "cruz azul",
    "deportivo guadalajara": "guadalajara",
    "c d guadalajara": "guadalajara",
    "chivas": "guadalajara",
    "sc internacional": "internacional",
    "internacional de porto alegre": "internacional",
    "auckland city fc": "auckland city",
    "millonarios fc": "millonarios",
    "el ahly cairo": "al ahly",
    "al ahly sc": "al ahly",
    "urawa reds": "urawa red diamonds",
}

STOP = {
    "fc",
    "sc",
    "cd",
    "cf",
    "club",
    "de",
    "del",
    "the",
    "athletic",
    "sportive",
    "sports",
    "football",
}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    return " ".join(w for w in s.split() if w not in STOP)


def canon(s):
    n = norm(s)
    return ALIASES.get(n, n)


def split_year(name):
    m = re.match(r"^(\d{4})\s*-?\s*(.+)$", name.strip())
    return (int(m.group(1)), m.group(2)) if m else None


def u32(b, o):
    return int.from_bytes(b[o : o + 4], "little")


def p32(b, o, v):
    b[o : o + 4] = v.to_bytes(4, "little")


def put_text(b, o, s, n):
    enc = s.encode("utf-8")
    if len(enc) >= n:
        raise SystemExit("texto demasiado largo: %r" % s)
    b[o : o + n] = enc + bytes(n - len(enc))


def read_requested():
    out = []
    for line in REQUESTED.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.endswith("*"):
            continue
        got = split_year(line)
        if not got:
            raise SystemExit("linea sin ano: %r" % line)
        out.append((got[0], canon(got[1])))
    if len(set(out)) != len(out):
        raise SystemExit("la lista pedida tiene repetidos")
    return out


def load_tables(db):
    names = (
        "Team",
        "Player",
        "PlayerAssignment",
        "Competition",
        "CompetitionRegulation",
        "CompetitionEntry",
    )
    packed = {n: (db / (n + ".bin")).read_bytes() for n in names}
    raw = {n: bytearray(pesdb.wesys_unpack(packed[n])) for n in names}
    return names, packed, raw


def world_files(root):
    module_wf = root.parent.parent / "modules/fl26world.txt"
    return [root / "fl26world.txt"] + ([module_wf] if module_wf.exists() else [])


def read_worlds(paths):
    out = []
    for p in paths:
        data = p.read_bytes()
        bom = data[:3] == b"\xef\xbb\xbf"
        eol = "\r\n" if b"\r\n" in data else "\n"
        out.append((p, data, bom, eol, data.decode("utf-8-sig").splitlines()))
    return out


def used_resources(worlds):
    slots = set(SERVED_FIXED)
    rids = set()
    for _p, _b, _bom, _eol, lines in worlds:
        for line in lines:
            kind = line.split(" ", 1)[0]
            if kind in ("confgroups", "confsub", "confctryemb", "confnames"):
                for found in re.findall(r"\bslots=(\S*)", line):
                    slots |= {int(x.split(":")[0]) for x in found.split(",") if x}
            if kind == "league":
                rids.add(int(line.split()[1]))
                m = re.search(r"\bslot=(\d+)", line)
                if m:
                    slots.add(int(m.group(1)))
            elif kind == "rcal":
                m = re.match(r"\s*rcal\s+(\d+)", line)
                if m:
                    rids.add(int(m.group(1)))
            elif kind == "cup":
                m = re.match(r"\s*cup\s+\d+\s+(\d+)", line)
                if m:
                    rids.add(int(m.group(1)))
            elif kind == "ccup":
                m = re.match(r"\s*ccup\s+(\d+)\s+ko=(\d+)", line)
                if m:
                    rids.add(int(m.group(1)))
                    rids.add(int(m.group(2)))
            elif kind == "kcup":
                for found in re.findall(r"\breg=(\d+)", line):
                    rids.add(int(found))
            elif kind == "sline":
                parts = line.split()
                if (
                    len(parts) > 2
                    and parts[1] == "fl26_swiss_tcup"
                    and parts[2].isdigit()
                ):
                    rids.add(int(parts[2]))
    if worlds:
        modules = worlds[0][0].parents[2] / "modules"
        cup_files = (
            "fl26cups.txt",
            "fl26cupfolders.txt",
            "fl26cupconf.txt",
            "fl26cupmode.txt",
        )
        for name in cup_files:
            path = modules / name
            if not path.exists():
                continue
            for line in path.read_text(
                encoding="utf-8-sig", errors="replace"
            ).splitlines():
                if name == "fl26cupfolders.txt":
                    parts = line.split("|")
                    if len(parts) > 4 and parts[-3].isdigit():
                        slots.add(int(parts[-3]))
                    continue
                m = re.match(r"\s*(?:cup\s+)?(\d+)(?:\s+(\d+))?", line)
                if m:
                    a = int(m.group(1))
                    b = int(m.group(2)) if m.group(2) else None
                    slots.add(a)
                    rids.add(a)
                    if b is not None:
                        slots.add(b)
                        rids.add(b)
    return slots, rids


def crest_from_asset(src):
    im = Image.open(src).convert("RGBA")
    bbox = im.getchannel("A").getbbox() or im.getbbox()
    im = im.crop(bbox)
    side = max(im.size)
    pad = max(1, int(side * 0.04))
    canvas = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    canvas.paste(im, ((side - im.width) // 2, (side - im.height) // 2), im)
    inner = canvas.resize((side - 2 * pad, side - 2 * pad), Image.LANCZOS)
    out = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    out.paste(inner, (pad, pad), inner)
    return out


def write_crest(dst_dir, tid, source, source_override):
    for suf, px in (("_r", 128), ("_r_l", 256), ("_r_ll", 512)):
        dst = dst_dir / ("e_%06d%s.png" % (tid, suf))
        if source_override == "custom":
            master = crest_from_asset(GUANGZHOU)
            im = master if px == 512 else master.resize((px, px), Image.LANCZOS)
            im.save(dst)
        else:
            crest_source = source if source_override is None else int(source_override)
            src = dst_dir / ("e_%06d%s.png" % (crest_source, suf))
            if not src.exists():
                raise SystemExit("falta el escudo de origen %s" % src)
            shutil.copy2(src, dst)


def put_names_all(rec, label):
    for k in range(10):
        put_text(rec, T_ES + k * NAME_LEN, label, NAME_LEN)


def patch_world(lines, cid_names, new_line, new_slot):
    lines = list(lines)
    for i, cid in enumerate(OLD_CIDS):
        for j, line in enumerate(lines):
            if line.startswith("league ") and (" cid=%d " % cid) in line:
                old = "name=Clubes Clásicos %d/6" % (i + 1)
                new = "name=Clubes Clásicos %d/7" % (i + 1)
                if old in line:
                    lines[j] = line.replace(old, new)
                break
    last = max(j for j, line in enumerate(lines) if line.startswith("league "))
    lines.insert(last + 1, new_line)
    conf_i = next(i for i, line in enumerate(lines) if line.startswith("confgroups "))
    m = re.search(r"\bslots=(\S*)", lines[conf_i])
    if not m:
        raise SystemExit("confgroups sin slots=")
    lines[conf_i] = (
        lines[conf_i][: m.end(1)]
        + ",%d:%d" % (new_slot, GROUP)
        + lines[conf_i][m.end(1) :]
    )
    return lines


def write_world(path, bom, eol, lines):
    data = (eol.join(lines) + eol).encode("utf-8-sig" if bom else "utf-8")
    path.write_bytes(data)


def verify(root, worlds, new_ids, source_by_tid, expected_new):
    db = root / "common/etc/pesdb"
    team = pesdb.load("Team", db)
    comp = pesdb.load("Competition", db)
    regs = pesdb.load("CompetitionRegulation", db)
    ents = pesdb.load("CompetitionEntry", db)
    assignment = pesdb.load("PlayerAssignment", db)
    teams = pesdb.team_rows(team)
    entries = pesdb.entry_rows(ents)
    cids = {r["comp"] for r in entries}
    if NEW_CID not in cids:
        raise AssertionError("la liga %d no tiene entradas" % NEW_CID)
    rows = [r for r in entries if r["comp"] == NEW_CID]
    if len(rows) != len(expected_new):
        raise AssertionError("entradas %d != %d" % (len(rows), len(expected_new)))
    if sorted(r["slot"] for r in rows) != list(range(1, len(rows) + 1)):
        raise AssertionError("puestos de la liga nuevos")
    comp_rows = [r for r in pesdb.comp_rows(comp) if r["id"] == NEW_CID]
    if len(comp_rows) != 1 or comp_rows[0]["code"] != NEW_CODE:
        raise AssertionError("competition nueva")
    reg_rows = [r for r in pesdb.reg_rows(regs) if r["comp"] == NEW_CID]
    if len(reg_rows) != 1:
        raise AssertionError("regulacion nueva")
    reg = reg_rows[0]
    if (
        reg["type"] != 4
        or reg["teams"] != len(rows)
        or reg["name"] != "Clubes Clásicos 7/7"
    ):
        raise AssertionError("regulacion nueva: %r" % reg)
    names = {teams[r["team"]]["name"] for r in rows}
    wanted_names = {"%d %s" % (e[0], e[2]) for e in expected_new}
    if names != wanted_names:
        raise AssertionError(
            "nombres de la liga nueva: %r" % sorted(names ^ wanted_names)
        )
    for tid in new_ids:
        t = teams[tid]
        if t["raw"][T_POOL] != 0x07:
            raise AssertionError(
                "T_POOL de %d no es clasico (0x%02x)" % (tid, t["raw"][T_POOL])
            )
        if t["raw"][T_NATIONAL] & 0x80:
            raise AssertionError("%d marcado como seleccion" % tid)
        squad = sum(
            1
            for o in range(0, len(assignment), E.A_REC)
            if u32(assignment, o + E.A_TID) == tid
        )
        if squad < 18:
            raise AssertionError("%d tiene %d jugadores" % (tid, squad))
    flag = root / "common/render/symbol/flag"
    for tid in new_ids:
        for suf in ("_r", "_r_l", "_r_ll"):
            p = flag / ("e_%06d%s.png" % (tid, suf))
            if not p.exists() or p.stat().st_size < 500:
                raise AssertionError("escudo %s" % p)
    for _p, _b, _bom, _eol, lines in worlds:
        if not any(
            line.startswith("league ")
            and (" cid=%d " % NEW_CID) in line
            and "exhibition=1" in line
            and "name=Clubes Clásicos 7/7" in line
            for line in lines
        ):
            raise AssertionError("league 7/7 en %s" % _p)
        if not any(
            line.startswith("confgroups ") and (":%d" % GROUP) in line for line in lines
        ):
            raise AssertionError("confgroups en %s" % _p)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    flags = root / "common/render/symbol/flag"

    names, packed, raw = load_tables(db)
    team, player, assign = raw["Team"], raw["Player"], raw["PlayerAssignment"]
    comp, regs, ents = (
        raw["Competition"],
        raw["CompetitionRegulation"],
        raw["CompetitionEntry"],
    )
    global NEW_CID
    team_at = {u32(team, o + T_ID): o for o in range(0, len(team), E.T_REC)}
    if any(
        pesdb.cstr(comp[o + M.CODE_OFF : o + M.COMP]) == NEW_CODE
        for o in range(0, len(comp), M.COMP)
    ):
        raise SystemExit("la liga %s ya existe: esto ya esta aplicado" % NEW_CODE)

    entries = pesdb.entry_rows(bytes(ents))
    classic = {r["team"] for r in entries if r["comp"] in OLD_CIDS}
    existing = {}
    for tid in classic:
        got = split_year(pesdb.team_rows(bytes(team))[tid]["name"])
        if got:
            existing[(got[0], canon(got[1]))] = tid
    requested = read_requested()
    missing_keys = [k for k in requested if k not in existing]
    skipped = [(y, c, existing[(y, c)]) for (y, c) in requested if (y, c) in existing]
    want = {(y, c) for y, c, *_ in NEW}
    if set(missing_keys) != want:
        raise SystemExit(
            "la tabla NEW y la lista pedida no coinciden: %r"
            % (set(missing_keys) ^ want)
        )
    if len(NEW) != len(missing_keys):
        raise SystemExit("NEW tiene %d, faltan %d" % (len(NEW), len(missing_keys)))

    worlds = read_worlds(world_files(root))
    if any(
        any(
            line.startswith("league ") and "name=Clubes Clásicos 7/7" in line
            for line in lines
        )
        for _p, _b, _bom, _eol, lines in worlds
    ):
        raise SystemExit("la liga 7/7 ya esta en el mundo: esto ya esta aplicado")
    used_cids = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)} | {
        r["comp"] for r in entries
    }
    for _p, _b, _bom, _eol, lines in worlds:
        for line in lines:
            m = re.search(r"\bcid=(\d+)", line)
            if m:
                used_cids.add(int(m.group(1)))
    NEW_CID = next(c for c in range(max(used_cids) + 1, 0xFFFF) if c not in used_cids)
    used_slots, used_rids = used_resources(worlds)
    classic_slots = []
    for _p, _b, _bom, _eol, lines in worlds:
        for line in lines:
            if line.startswith("league ") and any(
                (" cid=%d " % cid) in line for cid in OLD_CIDS
            ):
                m = re.search(r"\bslot=(\d+)", line)
                if m:
                    classic_slots.append(int(m.group(1)))
    slot_from = max(classic_slots) + 1 if classic_slots else SLOT_FIRST
    new_slot = next(
        (s for s in range(slot_from, SLOT_END) if s not in used_slots), None
    )
    if new_slot is None:
        new_slot = next(
            (s for s in range(SLOT_FIRST, SLOT_END) if s not in used_slots), None
        )
    if new_slot is None:
        raise SystemExit("no queda slot libre en %d..%d" % (SLOT_FIRST, SLOT_END))
    used_rids |= {r["id"] for r in pesdb.reg_rows(regs)}
    new_rid = next(r for r in range(max(used_rids) + 1, 65535) if r not in used_rids)

    print(
        "pedidos %d | ya existian %d | nuevos %d"
        % (len(requested), len(skipped), len(missing_keys))
    )
    for y, c, tid in skipped:
        print("  ya estaba: %d %s -> %d" % (y, c, tid))
    print("liga nueva: cid %d, regulacion %d, slot %d" % (NEW_CID, new_rid, new_slot))
    print("equipos nuevos:")
    for e in NEW:
        print(
            "  %d %-28s fuente %6d%s"
            % (e[0], e[2], e[4], " (escudo propio)" if e[5] == "custom" else "")
        )

    if not a.apply:
        print("\nensayo: no se ha escrito nada")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path("D:/FL27-backups/classic-clubs7-" + stamp)
    bak.mkdir(parents=True)
    for n in names:
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    for p in [x[0] for x in worlds]:
        shutil.copy2(p, bak / (p.parent.name + "-" + p.name))

    new_ids = []
    made_crests = []
    try:
        next_tid = max(team_at) + 1
        next_coach = max(u32(team, o + T_COACH) for o in team_at.values()) + 1
        next_staff = max(u32(team, o + T_STAFF) for o in team_at.values()) + 1
        player_at = {u32(player, o + E.P_ID): o for o in range(0, len(player), E.P_REC)}
        next_pid = max(player_at) + 1
        next_peid = (
            max(u32(assign, o + E.A_EID) for o in range(0, len(assign), E.A_REC)) + 1
        )
        squads = collections.defaultdict(list)
        for o in range(0, len(assign), E.A_REC):
            squads[u32(assign, o + E.A_TID)].append(o)

        for k, (year, ckey, label, abbr, source, crest_source) in enumerate(NEW):
            tid = next_tid + k
            if source not in team_at:
                raise SystemExit("equipo fuente %d no existe" % source)
            rec = bytearray(team[team_at[source] : team_at[source] + E.T_REC])
            p32(rec, T_ID, tid)
            p32(rec, T_COACH, next_coach + k)
            p32(rec, T_STAFF, next_staff + k)
            rec[T_POOL] = 0x07
            put_names_all(rec, "%d %s" % (year, label))
            rec[T_ABBR : T_ABBR + 3] = abbr.encode("ascii")
            team_at[tid] = len(team)
            team += rec
            for ao in squads[source]:
                old_pid = u32(assign, ao + E.A_PID)
                prec = bytearray(
                    player[player_at[old_pid] : player_at[old_pid] + E.P_REC]
                )
                p32(prec, E.P_ID, next_pid)
                player_at[next_pid] = len(player)
                player += prec
                arec = bytearray(assign[ao : ao + E.A_REC])
                p32(arec, E.A_EID, next_peid)
                p32(arec, E.A_PID, next_pid)
                p32(arec, E.A_TID, tid)
                assign += arec
                next_pid += 1
                next_peid += 1
            write_crest(flags, tid, source, crest_source)
            made_crests.extend(
                flags / ("e_%06d%s.png" % (tid, s)) for s in ("_r", "_r_l", "_r_ll")
            )
            new_ids.append(tid)

        comp_o = next(
            o for o in range(0, len(comp), M.COMP) if M.comp_cid(comp, o) == 3362
        )
        crec = bytearray(comp[comp_o : comp_o + M.COMP])
        crec[M.CID_OFF], crec[M.CID_HI] = NEW_CID & 0xFF, NEW_CID >> 8
        put_text(crec, M.CODE_OFF, NEW_CODE, M.COMP - M.CODE_OFF)
        comp += crec

        reg_o = next(
            o for o in range(0, len(regs), M.REG) if M.reg_cid(regs, o) == 3362
        )
        grec = bytearray(regs[reg_o : reg_o + M.REG])
        grec[M.R_ID : M.R_ID + 2] = new_rid.to_bytes(2, "little")
        grec[M.R_CID], grec[M.R_CID_HI] = NEW_CID & 0xFF, NEW_CID >> 8
        grec[M.R_TEAMS] = (grec[M.R_TEAMS] & 0xC0) | (len(new_ids) & 0x3F)
        M.put_names(grec, 0, LEAGUE_NAME % (LEAGUES, LEAGUES))
        regs += grec

        for i, cid in enumerate(OLD_CIDS):
            o = next(o for o in range(0, len(regs), M.REG) if M.reg_cid(regs, o) == cid)
            g = bytearray(regs[o : o + M.REG])
            M.put_names(g, 0, LEAGUE_NAME % (i + 1, LEAGUES))
            regs[o : o + M.REG] = g

        next_eid = max(u32(ents, o + M.E_EID) for o in range(0, len(ents), M.ENT)) + 1
        old = bytearray()
        for o in range(0, len(ents), M.ENT):
            r = pesdb.entry_rows(bytes(ents[o : o + M.ENT]))[0]
            if r["comp"] != NEW_CID:
                old += ents[o : o + M.ENT]
        ents = old
        for k, tid in enumerate(new_ids):
            ents += pesdb.entry_pack(tid, next_eid, NEW_CID, k + 1)
            next_eid += 1
        raw["CompetitionEntry"] = ents

        new_line = (
            "league %d cid=%d region=222 country=0 conf=0 slot=%d tier=0 promote=0 "
            "demote=0 clubs=%d legs=1 exhibition=1 kickoff=166 name=Clubes Clásicos 7/7"
            % (new_rid, NEW_CID, new_slot, len(new_ids))
        )
        for p, data, bom, eol, lines in worlds:
            write_world(p, bom, eol, patch_world(lines, None, new_line, new_slot))

        for n in names:
            out = pesdb.wesys_pack(bytes(raw[n]), packed[n][:3])
            if pesdb.wesys_unpack(out) != bytes(raw[n]):
                raise SystemExit("%s no sobrevive el empaquetado" % n)
            (db / (n + ".bin")).write_bytes(out)

        verify(root, read_worlds(world_files(root)), new_ids, {e[4] for e in NEW}, NEW)
        print("\nescrito y verificado. respaldo:", bak)
    except Exception:
        for n in names:
            shutil.copy2(bak / (n + ".bin"), db / (n + ".bin"))
        for p in [x[0] for x in worlds]:
            shutil.copy2(bak / p.name, p)
        for p in made_crests:
            try:
                p.unlink()
            except OSError:
                pass
        raise


if __name__ == "__main__":
    main()
