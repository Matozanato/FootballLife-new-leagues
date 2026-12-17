"""Requested leagues that NewLife has real clubs for, added to the fused FL27 world.

    python tools/fl27_ligas_newlife.py --root <livecpk world> --newlife <folder with the zips> [--apply]

Each entry of LEAGUES becomes one competition: Competition + CompetitionRegulation + entries, one
team per NewLife club the world does not have yet (cloned from a club of the same country, with
NewLife's name, crest and players) and one `league` line in fl26world.txt, filed in the menu next
to the closest league of that country. Without --apply nothing is written. Backs up before writing.
"""

import argparse
import collections
import csv
import io
import re
import shutil
import sys
import time
import unicodedata
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mkleague as M
import pesdb
import playeredit as E

M.CID_WIDE = True

LEAGUES = [
    (146, 3, "Primera división amateur", "Uruguayan First Amateur Division"),
    (195, 2, "I Liqa", "Azeri First League"),
    (202, 3, "Tercera liga de Bohemia A", "Czech Third Division CFL A"),
    (202, 3, "Tercera liga de Bohemia B", "Czech Third Division CFL B"),
    (202, 3, "Liga de Moravia y Silesia", "Czech Third Division MSFL"),
    (None, 2, "Erovnuli Liga 2", "Georgian National League 2"),
    (None, 3, "Liga 3 de Georgia", "Georgian Liga 3"),
    (211, 3, "Gamma Ethniki grupo 1", "Greek National C Division Group 1"),
    (211, 3, "Gamma Ethniki grupo 2", "Greek National C Division Group 2"),
    (211, 3, "Gamma Ethniki grupo 3", "Greek National C Division Group 3"),
    (211, 3, "Gamma Ethniki grupo 4", "Greek National C Division Group 4"),
    (211, 3, "Gamma Ethniki grupo 5", "Greek National C Division Group 5"),
    (211, 3, "Gamma Ethniki grupo 6", "Greek National C Division Group 6"),
    (None, 3, "Liga Alef norte", "Israeli A League North Division"),
    (None, 3, "Liga Alef sur", "Israeli A League South Division"),
    (None, 2, "Segunda liga de Montenegro", "Montenegrin Second League"),
    (221, 2, "Segunda liga de Macedonia del Norte", "North Macedonian Second League"),
    (None, 4, "III liga grupo 1", "Polish Third Division Group 1"),
    (None, 4, "III liga grupo 2", "Polish Third Division Group 2"),
    (None, 4, "III liga grupo 3", "Polish Third Division Group 3"),
    (None, 4, "III liga grupo 4", "Polish Third Division Group 4"),
    (None, 3, "Liga III serie 1", "Romanian Third League Group 1"),
    (None, 3, "Liga III serie 2", "Romanian Third League Group 2"),
    (None, 3, "Liga III serie 3", "Romanian Third League Group 3"),
    (None, 3, "Liga III serie 4", "Romanian Third League Group 4"),
    (None, 3, "Liga III serie 5", "Romanian Third League Group 5"),
    (None, 3, "Liga III serie 6", "Romanian Third League Group 6"),
    (None, 3, "Liga III serie 7", "Romanian Third League Group 7"),
    (None, 3, "Liga III serie 8", "Romanian Third League Group 8"),
    (None, 3, "Segunda liga rusa división A", "Russian Second Division A Gold"),
    (None, 3, "Segunda liga rusa división B1", "Russian Second Division B - Group 1"),
    (None, 3, "Segunda liga rusa división B2", "Russian Second Division B - Group 2"),
    (235, 3, "3. SNL", "Slovenian Third League West"),
    (None, 3, "Ettan norte", "Swedish First Division North"),
    (162, 3, "NPL Nueva Gales del Sur", "National Premier Leagues - NSW"),
    (162, 3, "NPL Victoria", "National Premier Leagues - Victoria"),
    (162, 3, "NPL Queensland", "National Premier Leagues - Queensland"),
    (162, 4, "Liga 1 de Nueva Gales del Sur", "Football NSW League One"),
    (162, 4, "Liga 1 del Norte de Australia", "NNSW Northern League One"),
    (2, 2, "Segunda división de Baréin", "Bahrain First Division"),
    (None, 3, "Liga 2 de Irán grupo 1", "Iranian Second Division Group A"),
    (None, 3, "Liga 2 de Irán grupo 2", "Iranian Second Division Group B"),
    (13, 4, "Japan Football League", "Japan Football League"),
    (None, 2, "Primera división de Jordania", "Jordanian First Division League"),
    (26, 2, "Primera división de Omán", "Omani First Division Group A"),
    (None, 4, "Tercera división saudí grupo A", "Saudi Third Division Group A"),
    (None, 4, "Tercera división saudí grupo B", "Saudi Third Division Group B"),
    (None, 4, "Tercera división saudí grupo C", "Saudi Third Division Group C"),
    (None, 4, "Tercera división saudí grupo D", "Saudi Third Division Group D"),
    (None, 3, "K3 League", "Korean K3 League"),
    (None, 2, "Primera liga de Tayikistán", "Tajikistani First Division"),
    (None, 3, "Segunda división de Emiratos Árabes Unidos", "UAE Second Division"),
    (None, 4, "Tercera división de Emiratos Árabes Unidos", "UAE Third Division"),
    (None, 2, "Primera división de Ghana zona 3", "Ghana Division One - Zone 3"),
    (56, 2, "Ligue 2 de Costa de Marfil grupo B", "Ivorian Ligue 2 - Pool B"),
    (83, 2, "Ligue 2 de Senegal", "Senegalese Ligue 2"),
    (None, 3, "Segunda división de Gauteng", "SAFA Gauteng Division 2"),
    (None, 3, "Segunda división del Cabo Occidental", "SAFA Western Cape Division 2"),
    (None, 3, "Segunda división del Cabo Oriental", "SAFA Eastern Cape Division 2"),
    (None, 3, "Segunda división de Guatemala", "Segunda División de Guatemala"),
]
MIN_CLUBS, MAX_CLUBS = 8, 28
SQUAD_MIN, SQUAD_MAX = 20, 30
SLOT_FIRST, SLOT_END = 2225, 6400
CID_FIRST, CID_END = 256, 16000
RID_FIRST = 2423
T_COACH, T_ID, T_STAFF, T_ES, T_EN, T_ABBR = 0x00, 0x08, 0x0C, 0x9E, 0x170, 0x372
NAME_LEN = 70
YOUTH = re.compile(r"U\d\d|Sub-|Reserve|Women|Femen", re.I)


def u32(b, o):
    return int.from_bytes(b[o:o + 4], "little")


def p32(b, o, v):
    b[o:o + 4] = v.to_bytes(4, "little")


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s).split())


def fit(s, n):
    return pesdb.game_text(s).encode("utf-8")[:n - 1].decode("utf-8", "ignore")


def attrs(line):
    return dict(x.split("=", 1) for x in line.split(" name=")[0].split() if "=" in x)


def read_newlife(folder):
    clubs, squads, crests = {}, collections.defaultdict(list), {}
    for z in sorted(Path(folder).glob("NewLife-*.zip")):
        with zipfile.ZipFile(z) as f:
            names = f.namelist()
            if "clubs.csv" not in names:
                continue
            for r in csv.DictReader(io.TextIOWrapper(f.open("clubs.csv"), "utf-8-sig")):
                clubs[r["newlife_id"]] = r
            for r in csv.DictReader(io.TextIOWrapper(f.open("players.csv"), "utf-8-sig")):
                squads[r["club_id"]].append(r)
            for n in names:
                m = re.match(r"crests/(\d+)\.png$", n)
                if m:
                    crests[m[1]] = (z, n)
    return clubs, squads, crests


def field(name, text):
    if name == "Registered Position":
        v = E.POSITIONS.index(text) if text in E.POSITIONS else int(text)
    elif name == "Stronger Foot":
        v = 1 if text in ("Left", "1") else 0
    else:
        v = int(float(text))
    lo, hi = E.LIMITS[name]
    return max(lo, min(hi, v))


def level(r):
    keys = [n for n, _ in E.ABILITIES]
    keys = [k for k in keys if k.startswith("GK") == (r.get("Registered Position") == "GK")]
    vals = sorted((int(r[k]) for k in keys if r.get(k)), reverse=True)[:10 if len(keys) > 5 else 5]
    return sum(vals) / max(1, len(vals))


def lineup(rows):
    """goalkeeper, four defenders, four midfielders, two forwards by level, then the rest"""
    groups = {"GK": 1, "DF": 4, "MF": 4, "FW": 2}
    kind = {"GK": "GK", "CB": "DF", "LB": "DF", "RB": "DF", "DMF": "MF", "CMF": "MF", "LMF": "MF",
            "RMF": "MF", "AMF": "MF"}
    best = sorted(rows, key=level, reverse=True)
    first = []
    for g, n in groups.items():
        first += [r for r in best if kind.get(r.get("Registered Position"), "FW") == g][:n]
    first += [r for r in best if r not in first][:11 - len(first)]
    return first + [r for r in best if r not in first]


def stand_ins(rows, pool, seed):
    """fill a squad to SQUAD_MIN with players made from others of the league, three keepers"""
    firsts = [r["name"].split()[0] for r in pool if " " in r["name"]]
    lasts = [r["name"].split()[-1] for r in pool if " " in r["name"]]
    real = {r["name"] for r in pool}
    out = list(rows)
    k = seed
    keepers = sum(r["Registered Position"] == "GK" for r in out)
    gk_pool = [r for r in pool if r["Registered Position"] == "GK"]
    field_pool = [r for r in pool if r["Registered Position"] != "GK"]
    while len(out) < SQUAD_MIN or keepers < 2:
        k += 7919
        src = gk_pool if keepers < 2 and gk_pool else field_pool or pool
        r = dict(src[k % len(src)])
        name = "%s %s" % (firsts[k % len(firsts)], lasts[(k // 7) % len(lasts)])
        while name in real:
            k += 13
            name = "%s %s" % (firsts[k % len(firsts)], lasts[(k // 7) % len(lasts)])
        real.add(name)
        r["name"] = name
        keepers += r["Registered Position"] == "GK"
        out.append(r)
    return out


def mirror(lines, old, new):
    """give slot `new` the menu entries slot `old` has"""
    for i, line in enumerate(lines):
        kind = line.split(" ", 1)[0]
        keys = {"confgroups": ("slots", "countries"), "confsub": ("slots",)}.get(kind)
        if not keys:
            continue
        parts = line.split(" ")
        for j, part in enumerate(parts):
            key, eq, items = part.partition("=")
            if not eq or key not in keys:
                continue
            found = [x for x in items.split(",") if x.split(":")[0] == str(old)]
            if found:
                parts[j] = part + "," + "%d:%s" % (new, found[0].split(":", 1)[1])
        lines[i] = " ".join(parts)


def draw_crest(raw, text):
    from PIL import Image, ImageDraw
    if raw:
        return Image.open(io.BytesIO(raw)).convert("RGBA")
    im = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    h = sum(map(ord, text)) * 2654435761
    d.ellipse((24, 24, 488, 488), fill=(h % 160, (h >> 8) % 160, (h >> 16) % 160, 255), outline=(255, 255, 255, 255), width=16)
    d.text((256, 256), text, fill=(255, 255, 255, 255), anchor="mm", font_size=150)
    return im


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--newlife", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--generic", action="store_true",
                    help="instead of LEAGUES, every requested league still missing, with invented clubs")
    ap.add_argument("--youth", type=int, choices=(17, 20),
                    help="instead of LEAGUES, a youth league for every country that lacks one: the youth "
                         "sides of its top clubs, with the parent's crest and invented young players")
    ap.add_argument("--custom", help="a JSON spec of leagues with named clubs (fl27_ligas_genericas.build_custom)")
    ap.add_argument("--slice", default="", help="first:last of the jobs to apply, to bisect a problem")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    flags = root / "common/render/symbol/flag"
    wf = root / "fl26world.txt"
    module_wf = root.parent.parent / "modules/fl26world.txt"

    names = ("Team", "Player", "PlayerAssignment", "Competition", "CompetitionRegulation", "CompetitionEntry")
    packed = {n: (db / (n + ".bin")).read_bytes() for n in names}
    raw = {n: bytearray(pesdb.wesys_unpack(packed[n])) for n in names}
    team, player, assign = raw["Team"], raw["Player"], raw["PlayerAssignment"]
    comp, regs, ents = raw["Competition"], raw["CompetitionRegulation"], raw["CompetitionEntry"]
    before = wf.read_bytes()
    bom = before[:3] == b"\xef\xbb\xbf"
    eol = "\r\n" if b"\r\n" in before else "\n"
    lines = before.decode("utf-8-sig").splitlines()
    clubs, squads, crests = read_newlife(a.newlife)

    team_at = {u32(team, o + T_ID): o for o in range(0, len(team), E.T_REC)}
    abbrs = {bytes(team[o + T_ABBR:o + T_ABBR + 3]).decode("ascii", "replace") for o in team_at.values()}
    taken = {norm(pesdb.cstr(bytes(team[o + f:o + f + NAME_LEN]))) for o in team_at.values() for f in (T_EN, T_ES)}
    player_at = {u32(player, o + E.P_ID): o for o in range(0, len(player), E.P_REC)}
    club_squad = collections.defaultdict(list)
    for o in range(0, len(assign), E.A_REC):
        club_squad[u32(assign, o + E.A_TID)].append(o)
    comp_at = {M.comp_cid(comp, o): o for o in range(0, len(comp), M.COMP)}
    reg_at = collections.defaultdict(list)
    for o in range(0, len(regs), M.REG):
        reg_at[M.reg_cid(regs, o)].append(o)
    entries = collections.defaultdict(list)
    for o in range(0, len(ents), M.ENT):
        row = pesdb.entry_rows(bytes(ents[o:o + M.ENT]))[0]
        entries[row["comp"]].append(row["team"])

    world = [(l, attrs(l)) for l in lines if l.startswith("league ")]
    have = {l.split(" name=", 1)[1] for l, _ in world}
    plain = [(l, d) for l, d in world
             if d.get("promote") == "0" and d.get("demote") == "0" and d.get("legs") == "2"
             and not any(k in d for k in ("cup", "scup", "lcup", "above", "split"))
             and len(reg_at[int(d["cid"])]) == 1]
    used_rids = {int.from_bytes(regs[o + M.R_ID:o + M.R_ID + 2], "little") for o in range(0, len(regs), M.REG)}
    used_rids |= {int(l.split()[1]) for l, _ in world}
    used_slots = set()
    for line in lines:
        kind = line.split(" ", 1)[0]
        if kind in ("confgroups", "confsub", "confctryemb", "confnames"):
            for found in re.findall(r"\bslots=(\S*)", line):
                used_slots |= {int(p.split(":")[0]) for p in found.split(",") if p}
        if kind == "league":
            used_slots |= {int(s) for s in re.findall(r"\bslot=(\d+)", line)}
    free_slots = (s for s in range(SLOT_FIRST, SLOT_END) if s not in used_slots)
    named = {int(v) for l in lines for v in re.findall(r"\b(?:cid|scup|lcup|cup|lcuplow)=(\d+)", l)}
    free_cids = (c for c in range(CID_FIRST, CID_END)
                 if c not in comp_at and not reg_at.get(c) and not entries.get(c) and c not in named)
    free_rids = (r for r in range(RID_FIRST, 65535) if r not in used_rids)

    next_tid = max(team_at) + 1
    next_coach = max(u32(team, o + T_COACH) for o in team_at.values()) + 1
    next_staff = max(u32(team, o + T_STAFF) for o in team_at.values()) + 1
    next_pid = max(player_at) + 1
    next_peid = max(u32(assign, o + E.A_EID) for o in range(0, len(assign), E.A_REC)) + 1
    next_eid = max(u32(ents, o + M.E_EID) for o in range(0, len(ents), M.ENT)) + 1

    jobs = LEAGUES
    if a.generic:
        import fl27_ligas_genericas as G
        jobs = G.build(root, lines, clubs, squads, level)
    if a.youth:
        import fl27_ligas_genericas as G

        def parents(cid):
            out = []
            for t in entries[cid]:
                if t in team_at and len(club_squad[t]) >= 11:
                    o = team_at[t]
                    out.append((t, pesdb.cstr(bytes(team[o + T_EN:o + T_EN + NAME_LEN]))))
            return out

        def crest_of(t):
            f = flags / ("e_%06d_r_ll.png" % t)
            return ("file", f) if f.exists() else None

        clubs, squads, crests = {}, collections.defaultdict(list), {}
        pool_clubs, pool_squads, _c = read_newlife(a.newlife)
        nations = {E.getf(player[o:o + E.P_REC], "Nationality") for o in range(0, len(player), E.P_REC)}
        jobs = G.build_youth(lines, pool_clubs, pool_squads, level, a.youth, parents, crest_of,
                             clubs, squads, crests, nations)
    if a.custom:
        import json
        import fl27_ligas_genericas as G
        global MIN_CLUBS
        MIN_CLUBS = 4
        spec = json.loads(Path(a.custom).read_text(encoding="utf-8"))
        ctry = int(spec["country"])
        local = {t for l, d in world if int(d.get("country", -1)) == ctry for t in entries[int(d["cid"])]}
        for l, d in world:
            if int(d.get("country", -1)) == ctry:
                local |= set(entries[int(d["cid"])])
        for lg in spec["leagues"]:
            if "from_cid" in lg:
                local |= set(entries[int(lg["from_cid"])])
        import fl27_fusion_ligas as F

        def tname(t):
            o = team_at[t]
            return pesdb.cstr(bytes(team[o + T_EN:o + T_EN + NAME_LEN]))

        names_local = {t: tname(t) for t in local if t in team_at}

        def parent_of(name):
            best, score = None, 0.0
            a_ = F.words(name)
            for t, n in names_local.items():
                if re.search(r"\b(U\d\d|Sub-\d\d)\b", n):
                    continue
                b_ = F.words(n)
                sc = len(a_ & b_) / max(1, max(len(a_), len(b_)))
                if sc > score:
                    best, score = t, sc
            return best if score >= 0.5 else None

        def members_of(cid):
            return [(t, tname(t)) for t in entries[cid] if t in team_at]

        def crest_of(t):
            f = flags / ("e_%06d_r_ll.png" % t)
            return ("file", f) if f.exists() else None

        nations = {E.getf(player[o:o + E.P_REC], "Nationality") for o in range(0, len(player), E.P_REC)}
        clubs, squads, crests = {}, collections.defaultdict(list), {}
        pool_clubs, pool_squads, pool_crests = read_newlife(a.newlife)
        jobs = G.build_custom(spec, lines, pool_clubs, pool_squads, level, parent_of, members_of, crest_of,
                              clubs, squads, crests, nations, pool_crests)
    if a.slice:
        lo, hi = (int(x) if x else None for x in a.slice.split(":"))
        jobs = jobs[lo:hi]
    by_league = collections.defaultdict(list)
    for i, c in clubs.items():
        by_league[c["league"]].append(i)

    new_lines, crest_jobs, emblem_jobs, skipped = [], [], [], []
    totals = collections.Counter()
    for _country, tier, title, source in jobs:
        if source is None:
            skipped.append((title, "país sin identificar en el mundo"))
            continue
        tier = min(tier, 5)
        ids = [i for i in sorted(by_league.get(source, []), key=lambda i: norm(clubs[i]["name"]))
               if norm(clubs[i]["name"]) not in taken and squads.get(i)][:MAX_CLUBS]
        if title in have:
            skipped.append((title, "ya existe"))
            continue
        if len(ids) < MIN_CLUBS:
            skipped.append((title, "solo %d clubes nuevos con jugadores" % len(ids)))
            continue
        country = collections.Counter(int(clubs[i]["country"]) for i in ids).most_common(1)[0][0]
        near = [(l, d) for l, d in world
                if int(d.get("country", -1)) == country and int(d.get("clubs", 0)) > 1
                and d.get("tier", "0") != "0" and not YOUTH.search(l.split(" name=", 1)[1])
                and int(d["cid"]) in comp_at and any(t in team_at and len(club_squad[t]) >= 18
                                                    for t in entries[int(d["cid"])])]
        if not near:
            near = [(l, d) for l, d in world
                    if int(d.get("country", -1)) == country and int(d["cid"]) in comp_at]
        if not near:
            skipped.append((title, "el país %d no tiene liga de referencia" % country))
            continue
        sib_line, sib = min(near, key=lambda x: (abs(int(x[1]["tier"]) - tier), -int(x[1]["tier"])))
        donor = next((t for t in entries[int(sib["cid"])] if t in team_at and len(club_squad[t]) >= 18), None)
        if donor is None:
            donor = next(t for l, d in plain for t in entries[int(d["cid"])]
                         if t in team_at and len(club_squad[t]) >= 18)
        donor_rec = bytes(team[team_at[donor]:team_at[donor] + E.T_REC])
        donor_names = {donor_rec[f:f + NAME_LEN].split(b"\0")[0] for f in (T_EN, T_ES)} - {b""}
        name_fields = sorted({m.start() for n in donor_names
                              for m in re.finditer(re.escape(n + b"\0"), donor_rec)
                              if (m.start() == 0 or donor_rec[m.start() - 1] == 0)
                              and m.start() + NAME_LEN <= T_ABBR} | {T_ES, T_EN})
        donor_assign = sorted(club_squad[donor], key=lambda o: (u32(assign, o + E.A_PACK) & E.ORDER_MASK))
        donor_players = [u32(assign, o + E.A_PID) for o in donor_assign]
        gk_proto = next((p for p in donor_players
                         if E.getf(player[player_at[p]:player_at[p] + E.P_REC], "Registered Position") == 0),
                        donor_players[0])
        field_proto = next(p for p in donor_players if p != gk_proto)
        pool = [r for i in ids for r in squads[i]]

        tids = []
        for i in ids:
            club = clubs[i]
            name = fit(club["name"], NAME_LEN)
            taken.add(norm(club["name"]))
            tid, next_tid = next_tid, next_tid + 1
            rec = bytearray(donor_rec)
            p32(rec, T_COACH, next_coach)
            p32(rec, T_ID, tid)
            p32(rec, T_STAFF, next_staff)
            next_coach += 1
            next_staff += 1
            enc = name.encode("utf-8")
            for f in name_fields:
                rec[f:f + NAME_LEN] = enc + bytes(NAME_LEN - len(enc))
            letters = re.sub(r"[^A-Z]", "", norm(name).upper()) + "XXX"
            short = next((s for s in [letters[:3]] + [letters[:2] + c for c in letters[3:]]
                          if s not in abbrs), letters[:3])
            abbrs.add(short)
            rec[T_ABBR:T_ABBR + 4] = short.encode("ascii") + b"\0"
            team_at[tid] = len(team)
            team += rec
            tids.append(tid)

            squad = lineup(stand_ins(lineup(squads[i])[:SQUAD_MAX], pool, int(i)))
            totals["jugadores de relleno"] += max(0, len(squad) - len(squads[i]))
            for k, r in enumerate(squad):
                proto = gk_proto if r["Registered Position"] == "GK" else field_proto
                prec = bytearray(player[player_at[proto]:player_at[proto] + E.P_REC])
                p32(prec, E.P_ID, next_pid)
                slots = E.name_slots(r["name"])
                prec[E.P_NAME:E.P_NAME + len(slots)] = slots
                for f in E.FIELDS:
                    if r.get(f, "") != "":
                        E.setf(prec, f, field(f, r[f]))
                player += prec
                like = donor_assign[min(k, len(donor_assign) - 1)]
                arec = bytearray(assign[like:like + E.A_REC])
                p32(arec, E.A_EID, next_peid)
                p32(arec, E.A_PID, next_pid)
                p32(arec, E.A_TID, tid)
                pack = u32(arec, E.A_PACK)
                if k >= len(donor_assign):
                    pack &= 0xffff
                pack = pack & ~(E.ORDER_MASK | E.SHIRT_MASK) | (k << E.ORDER_SHIFT) | k
                p32(arec, E.A_PACK, pack)
                assign += arec
                next_pid += 1
                next_peid += 1
            totals["jugadores"] += len(squad)
            crest_jobs.append((tid, crests.get(i), short))

        cid, slot, rid = next(free_cids), next(free_slots), next(free_rids)
        tpl_line, tpl = min(plain, key=lambda x: abs(int(x[1]["clubs"]) - len(tids)))
        crec = bytearray(comp[comp_at[int(sib["cid"])]:comp_at[int(sib["cid"])] + M.COMP])
        crec[M.CID_OFF], crec[M.CID_HI] = cid & 0xFF, cid >> 8
        code = ("FL_NL_%d" % cid).encode("ascii")
        crec[M.CODE_OFF:M.COMP] = code + bytes(M.COMP - M.CODE_OFF - len(code))
        comp += crec
        o = reg_at[int(tpl["cid"])][0]
        g = bytearray(regs[o:o + M.REG])
        g[M.R_NAMEID:M.R_NAMEID + 2] = bytes(2)
        g[M.R_ID:M.R_ID + 2] = rid.to_bytes(2, "little")
        g[M.R_TEAMS] = (g[M.R_TEAMS] & 0xc0) | len(tids)
        M.set_tier(g, min(tier, 5))
        M.put_names(g, 0, title)
        g[M.R_CID], g[M.R_CID_HI] = cid & 0xFF, cid >> 8
        regs += g
        for k, tid in enumerate(tids):
            ents += pesdb.entry_pack(tid, next_eid, cid, k + 1)
            next_eid += 1

        kickoff = " kickoff=%s" % sib["kickoff"] if "kickoff" in sib else ""
        new_lines.append("league %d cid=%d region=%s country=%d conf=%s slot=%d tier=%d promote=0 demote=0 "
                         "clubs=%d legs=2%s name=%s"
                         % (rid, cid, sib["region"], country, sib["conf"], slot, tier, len(tids), kickoff, title))
        mirror(lines, int(sib["slot"]), slot)
        emblem_jobs.append((int(sib["cid"]), cid))
        totals["ligas"] += 1
        totals["clubes"] += len(tids)
        print("%-46s %2d clubes  cid %d reg %d slot %d  (junto a %s)"
              % (title, len(tids), cid, rid, slot, sib_line.split(" name=", 1)[1]))

    for title, why in skipped:
        print("omitida: %s (%s)" % (title, why))
    nreg = len(regs) // M.REG
    nteam = len(team) // E.T_REC
    print(dict(totals), "| regulaciones %d, equipos %d, jugadores totales %d" % (nreg, nteam, len(player) // E.P_REC))
    if nreg > 10400 or nteam > 64000:
        raise SystemExit("pasa de los topes instalados")
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return

    last = max(j for j, l in enumerate(lines) if l.startswith("league "))
    lines[last + 1:last + 1] = new_lines
    bak = Path("D:/FL27-backups/ligas-newlife-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    for n in names:
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    shutil.copy2(wf, bak / "fl26world.txt")
    if module_wf.exists():
        shutil.copy2(module_wf, bak / "modules-fl26world.txt")
    out = {}
    for n in names:
        out[n] = pesdb.wesys_pack(bytes(raw[n]), packed[n][:3])
        if pesdb.wesys_unpack(out[n]) != bytes(raw[n]):
            raise SystemExit("%s no sobrevive el empaquetado" % n)
    added = []
    zips = {}
    for tid, src, short in crest_jobs:
        blob = None
        if src and src[0] == "file":
            blob = Path(src[1]).read_bytes()
        elif src:
            if src[0] not in zips:
                zips[src[0]] = zipfile.ZipFile(src[0])
            blob = zips[src[0]].read(src[1])
        im = draw_crest(blob, short)
        for suffix, size in (("_r", 128), ("_r_l", 256), ("_r_ll", 512)):
            p = flags / ("e_%06d%s.png" % (tid, suffix))
            im.resize((size, size)).save(p)
            added.append(p)
    symbol = root / "common/render/symbol"
    for old, new in emblem_jobs:
        for p in symbol.glob("*/emb_%04d_*" % old):
            q = p.with_name(p.name.replace("emb_%04d_" % old, "emb_%04d_" % new, 1))
            if not q.exists():
                shutil.copy2(p, q)
                added.append(q)
    (bak / "ficheros-nuevos.txt").write_text("\n".join(map(str, added)), encoding="utf-8")
    for n in names:
        (db / (n + ".bin")).write_bytes(out[n])
    data = (eol.join(lines) + eol).encode("utf-8-sig" if bom else "utf-8")
    wf.write_bytes(data)
    if module_wf.exists():
        module_wf.write_bytes(data)
    print("escrito. respaldo:", bak)


if __name__ == "__main__":
    main()
