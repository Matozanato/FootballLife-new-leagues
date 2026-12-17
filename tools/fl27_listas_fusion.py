"""Put the real clubs of the requested lists into the leagues the FL27 world already has.

    python tools/fl27_listas_fusion.py --root <livecpk world> --newlife <NewLife> --plan plan.json [--apply]

plan.json comes from fl27_listas_reales.py --plan. Per league:

  GENERICA   each "Club <country> NN" team takes the name of a listed club the world lacks (crest from
             NewLife when it has the club, else drawn with its initials); listed clubs past the generic
             teams join as new teams; generic teams left over leave the league
  REAL, DISTINTOS
             the league keeps its clubs and gains the listed clubs the world lacks (merge)

A new team is a copy of a team of the league with the NewLife club's players, or invented ones from
NewLife's players of the country (fl27_ligas_newlife). A team of that name the world has outside every
league joins instead. A league split in groups on the list takes the name of its first group. Without
--apply nothing is written; with it the tables, both world files and the overwritten crests are backed up.
"""

import argparse
import collections
import json
import re
import shutil
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mkleague as M
import pesdb
import playeredit as E
import fl27_ligas_newlife as N

M.CID_WIDE = True
MAX_LEAGUE = 30
GENERIC = re.compile(r"^Club .* \d+$")
NAMES = ("Team", "Player", "PlayerAssignment", "Competition", "CompetitionRegulation", "CompetitionEntry")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--newlife", required=True)
    ap.add_argument("--plan", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    flags = root / "common/render/symbol/flag"
    wf = root / "fl26world.txt"
    module_wf = root.parent.parent / "modules/fl26world.txt"
    plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))

    packed = {n: (db / (n + ".bin")).read_bytes() for n in NAMES}
    raw = {n: bytearray(pesdb.wesys_unpack(packed[n])) for n in NAMES}
    team, player, assign = raw["Team"], raw["Player"], raw["PlayerAssignment"]
    regs, ents = raw["CompetitionRegulation"], raw["CompetitionEntry"]
    before = wf.read_bytes()
    bom = before[:3] == b"\xef\xbb\xbf"
    eol = "\r\n" if b"\r\n" in before else "\n"
    lines = before.decode("utf-8-sig").splitlines()
    clubs, squads, crests = N.read_newlife(a.newlife)

    team_at = {N.u32(team, o + N.T_ID): o for o in range(0, len(team), E.T_REC)}

    def tname(t):
        o = team_at[t]
        return pesdb.cstr(bytes(team[o + N.T_EN:o + N.T_EN + N.NAME_LEN]))

    abbrs = {bytes(team[o + N.T_ABBR:o + N.T_ABBR + 3]).decode("ascii", "replace") for o in team_at.values()}
    player_at = {N.u32(player, o + E.P_ID): o for o in range(0, len(player), E.P_REC)}
    club_squad = collections.defaultdict(list)
    for o in range(0, len(assign), E.A_REC):
        club_squad[N.u32(assign, o + E.A_TID)].append(o)
    entry_rows = collections.defaultdict(list)
    for o in range(0, len(ents), M.ENT):
        row = pesdb.entry_rows(bytes(ents[o:o + M.ENT]))[0]
        entry_rows[row["comp"]].append((o, row["team"]))
    in_any = {t for rows in entry_rows.values() for _o, t in rows}
    by_name = collections.defaultdict(list)
    for t in team_at:
        by_name[N.norm(tname(t))].append(t)
    reg_of = collections.defaultdict(list)
    for o in range(0, len(regs), M.REG):
        reg_of[M.reg_cid(regs, o)].append(o)

    pools = collections.defaultdict(list)
    for i, c in clubs.items():
        pools[int(c["country"] or 0)] += squads.get(i, [])
    everyone = [r for rows in squads.values() for r in rows]

    next_tid = max(team_at) + 1
    next_coach = max(N.u32(team, o + N.T_COACH) for o in team_at.values()) + 1
    next_staff = max(N.u32(team, o + N.T_STAFF) for o in team_at.values()) + 1
    next_pid = max(player_at) + 1
    next_peid = max(N.u32(assign, o + E.A_EID) for o in range(0, len(assign), E.A_REC)) + 1
    next_eid = max(N.u32(ents, o + M.E_EID) for o in range(0, len(ents), M.ENT)) + 1

    def name_fields(rec):
        names = {bytes(rec[f:f + N.NAME_LEN]).split(b"\0")[0] for f in (N.T_EN, N.T_ES)} - {b""}
        return sorted({m.start() for n in names for m in re.finditer(re.escape(n + b"\0"), rec)
                       if (m.start() == 0 or rec[m.start() - 1] == 0) and m.start() + N.NAME_LEN <= N.T_ABBR}
                      | {N.T_ES, N.T_EN})

    def abbr_of(name):
        letters = re.sub(r"[^A-Z]", "", N.norm(name).upper()) + "XXX"
        short = next((s for s in [letters[:3]] + [letters[:2] + c for c in letters[3:]] if s not in abbrs),
                     letters[:3])
        abbrs.add(short)
        return short

    def set_name(rec, name):
        name = N.fit(name, N.NAME_LEN)
        enc = name.encode("utf-8")
        for f in name_fields(rec):
            rec[f:f + N.NAME_LEN] = enc + bytes(N.NAME_LEN - len(enc))
        short = abbr_of(name)
        rec[N.T_ABBR:N.T_ABBR + 4] = short.encode("ascii") + b"\0"
        return short

    cache = {}

    def invented(country, seed, n=22):
        if country not in cache:
            pool = pools[country] if len(pools[country]) >= 60 else everyone[country * 97 % 5000::37]
            weak = sorted(pool, key=N.level)[:max(60, len(pool) // 2)]
            cache[country] = ([p for p in weak if p.get("Registered Position") == "GK"] or weak,
                              [p for p in weak if p.get("Registered Position") != "GK"] or weak,
                              [p["name"].split()[0] for p in pool if " " in p["name"]],
                              [p["name"].split()[-1] for p in pool if " " in p["name"]])
        keepers, others, firsts, lasts = cache[country]
        out = []
        for k in range(n):
            h = seed * 131 + k * 7919
            src = keepers if k < 3 else others
            p = dict(src[h % len(src)])
            p["name"] = "%s %s" % (firsts[h % len(firsts)], lasts[(h // 7 + k) % len(lasts)])
            if 0 < country < 512:
                p["Nationality"] = str(country)
            out.append(p)
        return out

    def add_team(donor, name, rows, country):
        nonlocal next_tid, next_coach, next_staff, next_pid, next_peid
        rec = bytearray(team[team_at[donor]:team_at[donor] + E.T_REC])
        tid = next_tid
        next_tid += 1
        N.p32(rec, N.T_COACH, next_coach)
        N.p32(rec, N.T_ID, tid)
        N.p32(rec, N.T_STAFF, next_staff)
        next_coach += 1
        next_staff += 1
        short = set_name(rec, name)
        team_at[tid] = len(team)
        team.extend(rec)
        donor_assign = sorted(club_squad[donor], key=lambda o: N.u32(assign, o + E.A_PACK) & E.ORDER_MASK)
        donor_players = [N.u32(assign, o + E.A_PID) for o in donor_assign]
        gk = next((p for p in donor_players
                   if E.getf(player[player_at[p]:player_at[p] + E.P_REC], "Registered Position") == 0),
                  donor_players[0])
        fieldp = next(p for p in donor_players if p != gk)
        squad = N.lineup(N.stand_ins(N.lineup(rows)[:N.SQUAD_MAX], rows + invented(country, tid), tid))
        for k, r in enumerate(squad):
            proto = gk if r["Registered Position"] == "GK" else fieldp
            prec = bytearray(player[player_at[proto]:player_at[proto] + E.P_REC])
            N.p32(prec, E.P_ID, next_pid)
            slots = E.name_slots(r["name"])
            prec[E.P_NAME:E.P_NAME + len(slots)] = slots
            for f in E.FIELDS:
                if r.get(f, "") != "":
                    E.setf(prec, f, N.field(f, r[f]))
            player_at[next_pid] = len(player)
            player.extend(prec)
            like = donor_assign[min(k, len(donor_assign) - 1)]
            arec = bytearray(assign[like:like + E.A_REC])
            N.p32(arec, E.A_EID, next_peid)
            N.p32(arec, E.A_PID, next_pid)
            N.p32(arec, E.A_TID, tid)
            pack = N.u32(arec, E.A_PACK)
            if k >= len(donor_assign):
                pack &= 0xffff
            pack = pack & ~(E.ORDER_MASK | E.SHIRT_MASK) | (k << E.ORDER_SHIFT) | k
            N.p32(arec, E.A_PACK, pack)
            club_squad[tid].append(len(assign))
            assign.extend(arec)
            next_pid += 1
            next_peid += 1
        return tid, short, len(squad)

    def newlife_of(item, club):
        i = item["newlife"].get(club)
        return i if i and squads.get(i) else None

    league_line = {}
    for j, l in enumerate(lines):
        if l.startswith("league "):
            m = re.search(r"\bcid=(\d+)", l)
            league_line[int(m.group(1))] = j

    crest_jobs, drop, renamed_leagues, totals, notes = [], set(), [], collections.Counter(), []
    added_entries = collections.defaultdict(list)
    for item in plan:
        cid = item["cid"]
        rows = entry_rows[cid]
        members = [t for _o, t in rows]
        generic = [t for t in members if t in team_at and GENERIC.match(tname(t))]
        real = [t for t in members if t not in generic]
        donor = next((t for t in members if t in team_at and len(club_squad[t]) >= 11), None)
        if donor is None:
            notes.append("%s: sin equipo con plantilla para copiar" % item["league"])
            continue
        todo = [c for c in item["missing"] if not by_name.get(N.norm(N.fit(c, N.NAME_LEN))) or
                all(t not in in_any for t in by_name[N.norm(N.fit(c, N.NAME_LEN))])]
        room = MAX_LEAGUE - len(real) - (len(generic) if item["state"] != "GENERICA" else 0)
        if len(todo) > room:
            notes.append("%s: %d clubes no caben (tope %d): %s" % (item["league"], len(todo) - room, MAX_LEAGUE,
                                                                 ", ".join(todo[room:])))
            todo = todo[:max(0, room)]
        country = item["country"]
        for club in todo:
            nid = newlife_of(item, club)
            orphan = [t for t in by_name.get(N.norm(N.fit(club, N.NAME_LEN)), []) if t not in in_any]
            if item["state"] == "GENERICA" and generic:
                t = generic.pop(0)
                rec = bytearray(team[team_at[t]:team_at[t] + E.T_REC])
                short = set_name(rec, club)
                team[team_at[t]:team_at[t] + E.T_REC] = rec
                crest_jobs.append((t, crests.get(nid) if nid else None, short))
                totals["genéricos renombrados"] += 1
                continue
            if orphan:
                t = orphan[0]
                totals["equipos sueltos que entran"] += 1
            else:
                squad_rows = squads[nid] if nid else invented(country, next_tid)
                t, short, n = add_team(donor, club, squad_rows, country)
                crest_jobs.append((t, crests.get(nid) if nid else None, short))
                totals["equipos nuevos"] += 1
                totals["jugadores nuevos"] += n
                totals["con plantilla de NewLife"] += bool(nid)
            in_any.add(t)
            added_entries[cid].append(t)
        if item["state"] == "GENERICA" and generic:
            leftover = set(generic)
            drop.update(o for o, t in rows if t in leftover)
            totals["genéricos que salen"] += len(leftover)
        n_after = len(members) - (len(generic) if item["state"] == "GENERICA" else 0) + len(added_entries[cid])
        if item.get("rename"):
            renamed_leagues.append((cid, item["rename"]))
        item["after"] = n_after

    # entries: drop leftovers, add the new ones, renumber each touched league
    touched = {item["cid"] for item in plan if "after" in item}
    keep = bytearray()
    for o in range(0, len(ents), M.ENT):
        if o not in drop:
            keep += ents[o:o + M.ENT]
    for cid, ts in added_entries.items():
        for t in ts:
            keep += pesdb.entry_pack(t, next_eid, cid, 0)
            next_eid += 1
    order = collections.Counter()
    for o in range(0, len(keep), M.ENT):
        row = pesdb.entry_rows(bytes(keep[o:o + M.ENT]))[0]
        if row["comp"] in touched:
            order[row["comp"]] += 1
            keep[o:o + M.ENT] = pesdb.entry_pack(row["team"], row["rowid"], row["comp"], order[row["comp"]])
    ents[:] = keep
    raw["CompetitionEntry"] = ents
    for item in plan:
        if "after" not in item:
            continue
        cid, n = item["cid"], order[item["cid"]]
        if n > 63:
            raise SystemExit("%s: %d clubes" % (item["league"], n))
        for o in reg_of[cid]:
            regs[o + M.R_TEAMS] = (regs[o + M.R_TEAMS] & 0xc0) | n
        j = league_line[cid]
        lines[j] = re.sub(r"\bclubs=\d+", "clubs=%d" % n, lines[j])
    for cid, title in renamed_leagues:
        j = league_line[cid]
        lines[j] = lines[j].split(" name=", 1)[0] + " name=" + title
        for o in reg_of[cid]:
            M.put_names(regs, o, title)
    for item in plan:
        if "after" in item and (item["missing"] or item.get("rename")):
            print("%-9s %-44s -> %2d clubes%s" % (item["state"], item["league"][:44], order[item["cid"]],
                                                (" (ahora %s)" % item["rename"]) if item.get("rename") else ""))
    for n in notes:
        print("nota:", n)
    print(dict(totals), "| equipos %d, jugadores %d" % (len(team) // E.T_REC, len(player) // E.P_REC))
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return

    bak = Path("D:/FL27-backups/listas-fusion-" + time.strftime("%Y%m%d-%H%M%S"))
    (bak / "flag").mkdir(parents=True)
    for n in NAMES:
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    shutil.copy2(wf, bak / "fl26world.txt")
    if module_wf.exists():
        shutil.copy2(module_wf, bak / "modules-fl26world.txt")
    out = {}
    for n in NAMES:
        out[n] = pesdb.wesys_pack(bytes(raw[n]), packed[n][:3])
        if pesdb.wesys_unpack(out[n]) != bytes(raw[n]):
            raise SystemExit("%s no sobrevive el empaquetado" % n)
    added, zips = [], {}
    for tid, src, short in crest_jobs:
        blob = None
        if src:
            if src[0] not in zips:
                zips[src[0]] = zipfile.ZipFile(src[0])
            blob = zips[src[0]].read(src[1])
        im = N.draw_crest(blob, short)
        for suffix, size in (("_r", 128), ("_r_l", 256), ("_r_ll", 512)):
            p = flags / ("e_%06d%s.png" % (tid, suffix))
            if p.exists():
                shutil.copy2(p, bak / "flag" / p.name)
            im.resize((size, size)).save(p)
            added.append(p)
    (bak / "escudos.txt").write_text("\n".join(map(str, added)), encoding="utf-8")
    for n in NAMES:
        (db / (n + ".bin")).write_bytes(out[n])
    data = (eol.join(lines) + eol).encode("utf-8-sig" if bom else "utf-8")
    wf.write_bytes(data)
    if module_wf.exists():
        module_wf.write_bytes(data)
    print("escrito. respaldo:", bak)


if __name__ == "__main__":
    main()
