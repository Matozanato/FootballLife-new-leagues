"""fl27_england_lower_clubs.py --root <livecpk/_FL26Fusion> [--apply]

The English leagues of levels 9, 10 and 11 (36008-36084) held copies of foreign clubs, national
teams and empty "CLASSIC EXTRA" records. They get their clubs of 2026/27, as many as each league
really has (fl27_england_clubs.json, read from Wikipedia on 15.12.2026). Records that nobody else
uses are renamed first ("recycle" in the JSON) and the remaining clubs are created.

- The pyramid follows the real one: 16 leagues on level 9, 17 on level 10 (36046 moves up from
  level 11 and "Western Div 1" is created) and 45 on level 11. Each group set links leagues of
  the same area.
- The new clubs take the places the old ones had in the FA Vase and the National League System Cup.
- Players of levels 8-11 are copies of a level 7 squad, weaker on every level down.
- Real squads that were only here go back to the league of their own country, where a copy with
  invented players was playing for them (HOME).

Players are invented, with English names and nationality, and crests are letters. Backs up before
writing; a second run does nothing.
"""
import argparse
import datetime
import json
import re
import shutil
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fillernames  # noqa: E402
import fl27_cup_parents as C  # noqa: E402
import fl27_england_level8 as X  # noqa: E402
import fl27_ligas_newlife as L  # noqa: E402
import fl27_native_swap as N  # noqa: E402
import fl27_paraguay_fusion as P  # noqa: E402
import fl27_southern_counties as S  # noqa: E402
import mkleague as M  # noqa: E402
import pesdb  # noqa: E402
import playeredit as E  # noqa: E402

M.CID_WIDE = True
DATA = json.loads((HERE / "fl27_england_clubs.json").read_text(encoding="utf-8"))
CLUBS = {int(r): names for r, names in DATA["clubs"].items()}
RECYCLE = {t for a, b in DATA["recycle"] for t in range(a, b + 1)}
NEW, MOVED, KENT = 37000, 36046, 36033
CUPS = (1195, 1196)
TEMPLATE_LEAGUE, TEMPLATE_NEW = 1631, 36024
SQUAD, STEP, FLOOR = 24, 1.5, 40
RENAMED = {
    36016: "Western Premier", 36017: "Southern Combination", 36023: "Essex Senior",
    36025: "Eastern Counties Div 1 N", 36026: "Eastern Counties Div 1 S", 36037: "SW Peninsula East",
    36038: "SW Peninsula West", 36045: "Devon", 36046: "Southern Combination Div 1",
    36069: "Southern Combination Div 2", 36080: "West Midlands Regional", NEW: "Western Div 1",
}
LEVEL9 = {
    36008: 36000, 36009: 36000, 36010: 36001, 36023: 36001, 36018: 36002, 36017: 36002, 36014: 36003,
    36015: 36003, 36012: 36004, 36013: 36004, 36020: 36005, 36021: 36005, 36011: 36006, 36019: 36006,
    36016: 36007, 36022: 36007,
}
LEVEL10 = {
    36024: 36008, 36025: 36010, 36026: 36023, 36027: 36011, 36028: 36012, 36029: 36013, 36030: 36013,
    36031: 36014, 36032: 36015, 36033: 36018, 36034: 36019, 36035: 36020, 36036: 36022, 36037: 36016,
    36038: 36016, 36046: 36017, NEW: 36016,
}
LEVEL11 = {
    36059: 36024, 36075: 36024, 36076: 36024, 36039: 36025, 36041: 36025, 36066: 36025, 36074: 36025,
    36048: 36026, 36049: 36026, 36052: 36026, 36050: 36027, 36065: 36027, 36082: 36027, 36055: 36028,
    36060: 36028, 36080: 36028, 36057: 36029, 36058: 36029, 36079: 36029, 36044: 36030, 36073: 36030,
    36078: 36030, 36053: 36031, 36067: 36031, 36081: 36031, 36084: 36031, 36061: 36032, 36063: 36032,
    36077: 36032, 36083: 36032, 36054: 36033, 36040: 36034, 36062: 36034, 36070: 36034, 36042: 36035,
    36043: 36035, 36056: 36035, 36064: 36035, 36047: 36036, 36051: 36036, 36045: 36037, 36071: 36038,
    36072: 36038, 36069: 36046, 36068: NEW,
}
SETS = {60: LEVEL9, 61: LEVEL10, 62: LEVEL11}
HOME = {
    82896: 66471, 82901: 66481, 82926: 75077, 82903: 81553, 82910: 66111, 82911: 80565, 82912: 66063,
    83344: 66046, 83343: 66045, 83345: 66062, 83314: 66888, 83317: 66891, 82924: 68216, 82925: 68223,
    83311: 66812, 83416: 68150, 82895: 68148, 83417: 68214, 82923: 68213,
}


def level_of(league):
    return 8 if league < 36008 else 9 if league in LEVEL9 else 10 if league in LEVEL10 else 11


def gset_line(number, links):
    """a group set: every lower league sends one club up, every upper one that many down"""
    ups = sorted(set(links.values()))
    return "gset %d up=%s low=%s" % (
        number, ",".join("%d:%d" % (u, list(links.values()).count(u)) for u in ups),
        ",".join("%d:1:%d" % (w, ups.index(links[w])) for w in sorted(links)))


def edit_world(lines, sizes, swap, new_league):
    """the world with the leagues' sizes, names, tiers and links, the new league after the one it
    copies, the cup place of the league that moved up and the new clubs in the fans lines"""
    above = {w: u for links in SETS.values() for w, u in links.items()}
    group = {w: k for k, links in SETS.items() for w in links}
    pat = re.compile(r"(?<![\d.])(%s)(?![\d.])" % "|".join(map(str, swap))) if swap else None
    out = []
    for x in lines:
        p = x.split(" ", 2)
        if p[0] == "league" and int(p[1]) in above:
            r = int(p[1])
            head, name = x.split(" name=", 1)
            head = re.sub(r" (group|above)=\d+", "", head)
            head = re.sub(r" tier=\d+", " tier=%d" % level_of(r), head)
            if r in sizes:
                head = re.sub(r" clubs=\d+", " clubs=%d" % sizes[r], head)
            x = "%s group=%d above=%d name=%s" % (head, group[r], above[r], RENAMED.get(r, name))
        elif p[0] == "gset" and int(p[1]) in SETS:
            x = gset_line(int(p[1]), SETS[int(p[1])])
        elif p[0] == "ccup":
            x = re.sub(r"(?<=[=,])%d:1(?=[, ])" % MOVED, "36041:2", x)
        elif p[0] == "fans" and pat:
            x = pat.sub(lambda m: str(swap[int(m.group(1))]), x)
        out.append(x)
        if new_league and p[0] == "league" and int(p[1]) == TEMPLATE_NEW:
            q = re.sub(r"^league \d+ cid=\d+", "league %d cid=%d" % (NEW, new_league[0]), x)
            q = re.sub(r" slot=\d+", " slot=%d" % new_league[1], q)
            q = re.sub(r" clubs=\d+", " clubs=%d" % sizes[NEW], q)
            q = re.sub(r" above=\d+", " above=%d" % above[NEW], q)
            out.append(re.sub(r" name=.*", " name=" + RENAMED[NEW], q))
        if new_league and p[0] == "rcal" and int(p[1]) == TEMPLATE_NEW:
            out.append(x.replace("rcal %d " % TEMPLATE_NEW, "rcal %d " % NEW, 1))
    return out


def weaken(rec, names, level, pid):
    """a level 7 player's record with the abilities of a player of `level`"""
    cut = round(STEP * (level - 7)) + fillernames._mix(pid) % 7 - 3
    for n in names:
        E.setf(rec, n, max(FLOOR, min(99, E.getf(rec, n) - cut)))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    root = Path(a.root)
    db, symbol, addons = root / "common/etc/pesdb", root / "common/render/symbol", root.parent.parent
    flags, wf, mwf = symbol / "flag", root / "fl26world.txt", addons / "modules/fl26world.txt"
    before = wf.read_bytes()
    if mwf.read_bytes() != before:
        raise SystemExit("los dos fl26world.txt difieren")
    bom, eol = before[:3] == b"\xef\xbb\xbf", "\r\n" if b"\r\n" in before else "\n"
    lines = before.decode("utf-8-sig").splitlines()
    info = {int(x.split()[1]): L.attrs(x) for x in lines if x.startswith("league ")}
    if NEW in info:
        print("nada que hacer")
        return
    cid_of = {r: int(info[r]["cid"]) for r in [*range(36000, 36085), TEMPLATE_LEAGUE]}

    names = ("Team", "Player", "PlayerAssignment", "Competition", "CompetitionRegulation", "CompetitionEntry")
    packed = {n: (db / (n + ".bin")).read_bytes() for n in names}
    raw = {n: bytearray(pesdb.wesys_unpack(packed[n])) for n in names}
    team, player, assign, comp, regs, ents = (raw[n] for n in names)
    if C.find_orphans(regs):
        raise SystemExit("hay grupos de copa sin madre: tools/fl27_cup_parents.py")
    team_at = {N.u32(team, o + L.T_ID): o for o in range(0, len(team), E.T_REC)}
    player_at = {N.u32(player, o + E.P_ID): o for o in range(0, len(player), E.P_REC)}
    squad_of, clubs_of = defaultdict(list), defaultdict(set)
    for o in range(0, len(assign), E.A_REC):
        squad_of[N.u32(assign, o + E.A_TID)].append(o)
        clubs_of[N.u32(assign, o + E.A_PID)].add(N.u32(assign, o + E.A_TID))
    for rows in squad_of.values():
        rows.sort(key=lambda o: N.u32(assign, o + E.A_PACK) & E.ORDER_MASK)

    def tname(t):
        return pesdb.cstr(bytes(team[team_at[t] + L.T_EN:team_at[t] + L.T_EN + L.NAME_LEN]))

    def pids(t):
        return [N.u32(assign, o + E.A_PID) for o in squad_of[t]]

    def pname(p):
        o = player_at[p] + E.P_NAME
        return pesdb.cstr(bytes(player[o:o + E.P_NAME_LEN]))

    rows = pesdb.entry_rows(bytes(ents))
    field, plays = defaultdict(list), defaultdict(set)
    for e in rows:
        field[e["comp"]].append(e)
        plays[e["team"]].add(e["comp"])
    for es in field.values():
        es.sort(key=lambda e: e["slot"])
    lower = {cid_of[r] for r in CLUBS if r != NEW}
    for t in sorted(RECYCLE):
        if t not in team_at or plays[t] - lower - set(CUPS):
            raise SystemExit("%d juega algo más o no existe" % t)
        own = pids(t)
        if len(own) < 18 or any(clubs_of[p] != {t} for p in own):
            raise SystemExit("%d %s comparte jugadores o tiene menos de 18" % (t, tname(t)))
        text = [pname(p) for p in own]
        if not tname(t).startswith("CLASSIC EXTRA") and N.filler_share(text) < N.FILLER:
            raise SystemExit("%d %s tiene plantilla real" % (t, tname(t)))

    donor = next(e["team"] for e in field[cid_of[TEMPLATE_LEAGUE]]
                 if e["team"] >= N.NATIVE_END and len(squad_of[e["team"]]) == 30)
    donor_rec = bytes(team[team_at[donor]:team_at[donor] + E.T_REC])
    donor_rows = [bytes(assign[o:o + E.A_REC]) for o in squad_of[donor]]
    donor_players = [bytes(player[player_at[p]:player_at[p] + E.P_REC]) for p in pids(donor)]
    skills = [n for n, (_, bits, low) in E.FIELDS.items() if bits == 6 and low == 40]

    spare = iter(sorted(RECYCLE, key=lambda t: (not plays[t], t)))
    places = sorted(((r, k) for r, v in CLUBS.items() for k in range(len(v))), key=lambda x: (x[1] > 2, x))
    tid_at, created = {}, 0
    next_tid = max(team_at) + 1
    next_coach = max(N.u32(team, o + L.T_COACH) for o in team_at.values()) + 1
    next_staff = max(N.u32(team, o + L.T_STAFF) for o in team_at.values()) + 1
    next_pid = max(player_at) + 1
    next_peid = max(N.u32(assign, o + E.A_EID) for o in range(0, len(assign), E.A_REC)) + 1
    recycled = set()
    for place in places:
        t = next(spare, None)
        if t is None:
            t, next_tid = next_tid, next_tid + 1
            rec = bytearray(donor_rec)
            L.p32(rec, L.T_ID, t)
            L.p32(rec, L.T_COACH, next_coach)
            L.p32(rec, L.T_STAFF, next_staff)
            next_coach, next_staff, created = next_coach + 1, next_staff + 1, created + 1
            team_at[t] = len(team)
            team += rec
            for k in range(SQUAD):
                arec = bytearray(donor_rows[k])
                L.p32(arec, E.A_EID, next_peid)
                L.p32(arec, E.A_PID, next_pid)
                L.p32(arec, E.A_TID, t)
                squad_of[t].append(len(assign))
                assign += arec
                player_at[next_pid] = len(player)
                prec = bytearray(donor_players[k])
                L.p32(prec, E.P_ID, next_pid)
                player += prec
                next_pid, next_peid = next_pid + 1, next_peid + 1
        else:
            recycled.add(t)
        tid_at[place] = t

    new_names, level, abbrs = {}, {}, {}
    for r, clubs in sorted(CLUBS.items()):
        for k, (club, abbr) in enumerate(zip(clubs, X.make_abbrs(clubs))):
            t = tid_at[r, k]
            new_names[t], abbrs[t], level[t] = club, abbr, level_of(r)
    old_names = {t: tname(t) for t in recycled}
    for t, club in new_names.items():
        o = team_at[t]
        rec = bytearray(donor_rec)
        for f in (L.T_ID, L.T_COACH, L.T_STAFF):
            L.p32(rec, f, N.u32(team, o + f))
        team[o:o + E.T_REC] = S.rename(rec, club, abbrs[t])

    for r in [*range(36000, 36008), KENT]:
        for e in field[cid_of[r]]:
            level[e["team"]] = level_of(r)
    used = set()
    for t, lv in sorted(level.items()):
        for k, pid in enumerate(pids(t)):
            o = player_at[pid]
            if t in new_names:
                name = next(n for n in fillernames.candidates(pid, "anglo") if n not in used)
            else:
                name = pname(pid)
            used.add(name)
            rec = bytearray(donor_players[k if k < 30 else 12 + k % 18])
            L.p32(rec, E.P_ID, pid)
            rec[E.P_NAME:E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(name)
            E.setf(rec, "Nationality", X.ENGLAND)
            E.setf(rec, "Age", 18 + fillernames._mix(pid ^ 0x55) % 17)
            weaken(rec, skills, lv, pid)
            player[o:o + E.P_REC] = rec

    comp_at = {M.comp_cid(comp, o): o for o in range(0, len(comp), M.COMP)}
    reg_at = {M.reg_cid(regs, o): o for o in range(0, len(regs), M.REG) if regs[o + M.R_TYPE] == 4}
    new_cid = next(c for c in range(L.CID_FIRST, L.CID_END) if c not in comp_at and c not in reg_at
                   and not field.get(c) and not any(symbol.glob("emblemLc/emb_%04d_*" % c))
                   and not any(re.search(r"\b(cid|scup|lcup|cup)=%d\b" % c, x) for x in lines))
    used_slots = {int(s) for x in lines if x.startswith("league ") for s in re.findall(r" slot=(\d+)", x)}
    used_slots |= {int(q.split(":")[0]) for x in lines if x.startswith("conf")
                   for s in re.findall(r"\bslots=(\S+)", x) for q in s.split(",") if q}
    new_slot = next(s for s in range(L.SLOT_FIRST, L.SLOT_END) if s not in used_slots)
    ids = {int.from_bytes(regs[o + M.R_ID:o + M.R_ID + 2], "little") for o in range(0, len(regs), M.REG)}
    if NEW in ids:
        raise SystemExit("la regulación %d ya existe" % NEW)
    old_cid = cid_of[TEMPLATE_NEW]
    crec = bytearray(comp[comp_at[old_cid]:comp_at[old_cid] + M.COMP])
    crec[M.CID_OFF], crec[M.CID_HI] = new_cid & 0xFF, new_cid >> 8
    code = ("ENGL10_%d" % new_cid).encode("ascii")
    crec[M.CODE_OFF:M.COMP] = code + bytes(M.COMP - M.CODE_OFF - len(code))
    comp += crec
    grec = bytearray(regs[reg_at[old_cid]:reg_at[old_cid] + M.REG])
    grec[M.R_ID:M.R_ID + 2] = NEW.to_bytes(2, "little")
    grec[M.R_CID], grec[M.R_CID_HI] = new_cid & 0xFF, new_cid >> 8
    reg_at[new_cid], cid_of[NEW] = len(regs), new_cid
    regs += grec
    sizes = {r: len(v) for r, v in CLUBS.items()}
    for r, n in sizes.items():
        o = reg_at[cid_of[r]]
        regs[o + M.R_TEAMS] = regs[o + M.R_TEAMS] & 0xC0 | n
        if r in RENAMED:
            M.put_names(regs, o, RENAMED[r])

    cup_club = {}
    for r in CLUBS:
        if r != NEW:
            for k, e in enumerate(field[cid_of[r]]):
                if k < sizes[r]:
                    cup_club.setdefault(e["team"], tid_at[r, k])
    cup_club[field[cid_of[MOVED]][0]["team"]] = tid_at[36041, 1]
    keep, free_ids, moved = bytearray(), [], 0
    for e in rows:
        if e["comp"] in lower:
            free_ids.append(e["rowid"])
            continue
        t = e["team"]
        if e["comp"] in CUPS:
            t, moved = cup_club[t], moved + 1
        keep += pesdb.entry_pack(t, e["rowid"], e["comp"], e["slot"])
    next_eid = max(e["rowid"] for e in rows) + 1
    for (r, k), t in sorted(tid_at.items()):
        if free_ids:
            eid = free_ids.pop(0)
        else:
            eid, next_eid = next_eid, next_eid + 1
        keep += pesdb.entry_pack(t, eid, cid_of[r], k + 1)
    squads = {t: len(v) for t, v in squad_of.items()}
    todo, _ = N.plan_pairs(HOME, pesdb.entry_rows(bytes(keep)), squads, (), native=False)
    N.check_filler(todo, {t: [pname(p) for p in pids(t)] for pair in todo.items() for t in pair})
    back = {real: tname(copy) for real, copy in todo.items()}
    ents, homes = N.swap_entries(keep, todo)

    fans = {e["team"]: cup_club[e["team"]] for r in CLUBS if r != NEW for e in field[cid_of[r]]
            if e["team"] in RECYCLE and e["team"] in cup_club and e["team"] not in recycled}
    world = edit_world(lines, sizes, fans, (new_cid, new_slot))
    L.mirror(world, int(info[TEMPLATE_NEW]["slot"]), new_slot)
    world, hits = N.swap_world(world, todo, {})
    if len(set(tid_at.values())) != sum(sizes.values()) or moved != 96:
        raise SystemExit("no salen las cuentas: %d clubes, %d plazas de copa" % (len(tid_at), moved))
    for r, v in sorted(CLUBS.items()):
        print("%d nivel %d %-28s %d clubes" % (r, level_of(r), RENAMED.get(r, ""), len(v)))
    for real, copy in sorted(todo.items()):
        print("vuelve a casa: %s ocupa la plaza de %s" % (tname(real), back[real]))
    print("clubes %d (%d fichas recicladas, %d nuevas); jugadores con nivel nuevo %d; plazas de copa %d; plazas "
          "devueltas %d; líneas del mundo %d" % (len(tid_at), len(recycled), created, len(used), moved, homes,
                                                 sum(x not in set(lines) for x in world)))
    print("equipos %d, regulaciones %d, jugadores %d" % (len(team) // E.T_REC, len(regs) // M.REG,
                                                         len(player) // E.P_REC))
    if len(team) // E.T_REC > 64000 or len(regs) // M.REG > 10400:
        raise SystemExit("pasa de los topes instalados")
    labels = P.edit_labels(addons / "modules", {t: n for t, n in new_names.items() if t in recycled})
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return

    raw["CompetitionEntry"] = ents
    out = {}
    for n in names:
        out[db / (n + ".bin")] = pesdb.wesys_pack(bytes(raw[n]), packed[n][:3])
        if pesdb.wesys_unpack(out[db / (n + ".bin")]) != bytes(raw[n]):
            raise SystemExit("%s no sobrevive el empaquetado" % n)
    body = (eol.join(world) + eol).encode("utf-8-sig" if bom else "utf-8")
    out.update({wf: body, mwf: body})
    out.update(labels)
    draws = addons / "modules/fl26icclubs.txt"
    out[draws] = X.set_confederation(draws.read_bytes().decode("ascii"), set(new_names)).encode("ascii")
    images = {}
    for t, text in abbrs.items():
        for variant in ("_r", "_r_b", "_r_w"):
            for suffix, size in (("", 128), ("_l", 256), ("_ll", 512)):
                p = flags / ("e_%06d%s%s.png" % (t, variant, suffix))
                if variant == "_r" or p.exists():
                    images[p] = (text, size)
    bak = Path("D:/FL27-backups/england9-11-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    for p in [*out, *images]:
        if p.exists():
            q = bak / p.relative_to(addons)
            q.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, q)
    (bak / "ficheros-nuevos.txt").write_text(
        "\n".join(str(p) for p in images if not p.exists()), encoding="utf-8")
    (bak / "fichas-recicladas.json").write_text(json.dumps(old_names, ensure_ascii=False), encoding="utf-8")
    for p, b in out.items():
        p.write_bytes(b)
    drawn = {}
    for p, (text, size) in images.items():
        if text not in drawn:
            drawn[text] = L.draw_crest(None, text)
        drawn[text].resize((size, size)).save(p)
    print("escrito: %d tablas y textos, %d escudos. respaldo: %s" % (len(out), len(images), bak))


if __name__ == "__main__":
    main()
