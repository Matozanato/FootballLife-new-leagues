"""Clubs of the "Clubes Clásicos" leagues of the fused FL27 world.

    python tools/fl27_classic_clubs.py --root <livecpk world> [--apply]

Reads the requested list (docs/research/data/fl27-clasicos-pedidos.txt; lines with an asterisk
are skipped). Every classic club is named "AAAA Club" in Spanish. A requested club that has no
team yet takes one of the "Classics NN" placeholders (they carry their own 30 players); when
those run out a team is cloned with new ids, players and crest. The clubs are sorted by name,
then year, and shared out in that order over six leagues: the four existing ones, the duplicate
of 1/4 (cid 3361) turned into 5/6, and one new league. Backs up before writing.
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

M.CID_WIDE = True

REQUESTED = HERE.parent / "docs/research/data/fl27-clasicos-pedidos.txt"
OLD_CIDS = (3342, 3352, 3353, 3354, 3361)
NEW_CID, NEW_CODE = 3362, "FL_CLASSIC_CLUBS_6"
LEAGUES = 6
LEAGUE_NAME = "Clubes Clásicos %d/%d"
TEAM_IDS = range(83535, 83635)
GROUP = 12
SLOT_FIRST, SLOT_END = 362, 2048
SERVED_FIXED = {850, 851, 852}
T_COACH, T_ID, T_STAFF, T_ES, T_EN, T_ABBR = 0x00, 0x08, 0x0C, 0x9E, 0x170, 0x372
NAME_LEN = 70

CLUBS = {
    "Al Ahly": ("ALA",),
    "Al Hilal": ("ALH",),
    "AC Milan": ("ACM",),
    "América de Cali": ("AME",),
    "América de México": ("AME",),
    "Arsenal": ("ARS",),
    "AS Roma": ("ROM",),
    "Atlético de Madrid": ("ATM", "atletico madrid"),
    "Atlético Mineiro": ("CAM",),
    "Atlético Nacional": ("ATN",),
    "Ajax": ("AJA",),
    "Bayer Leverkusen": ("B04",),
    "Bayern Múnich": ("BAY", "bayern munich", "bayer munich"),
    "Benfica": ("BEN",),
    "Boca Juniors": ("BOC",),
    "Bolívar": ("BOL",),
    "Borussia Dortmund": ("BVB",),
    "Borussia Mönchengladbach": ("BMG",),
    "Chelsea": ("CHE",),
    "Colo Colo": ("CCO",),
    "Corinthians": ("COR",),
    "Cruzeiro": ("CRU",),
    "Deportivo Guadalajara": ("GUA",),
    "Deportivo La Coruña": ("DEP",),
    "Estrella Roja de Belgrado": ("CZV", "red star belgrade"),
    "Estudiantes": ("EST",),
    "FC Barcelona": ("BAR", "barcelona"),
    "Galatasaray": ("GAL",),
    "Grêmio": ("GRE",),
    "Hamburgo": ("HAM",),
    "Independiente": ("IND",),
    "Inter de Milán": ("INT", "inter milan"),
    "Internacional": ("SCI",),
    "Juventus": ("JUV",),
    "LDU Quito": ("LDU",),
    "Liverpool": ("LIV",),
    "Manchester City": ("MCI",),
    "Manchester United": ("MUN",),
    "Millonarios": ("MIL",),
    "Mónaco": ("MON",),
    "Nacional": ("NAC",),
    "Napoli": ("NAP",),
    "Olimpia": ("OLI",),
    "Olympique de Lyon": ("LYO",),
    "Olympique de Marsella": ("OLM",),
    "Once Caldas": ("ONC",),
    "Palmeiras": ("PAL",),
    "Paris Saint-Germain": ("PSG", "paris saint germain"),
    "Parma": ("PAR",),
    "Peñarol": ("PEN",),
    "Porto": ("POR",),
    "PSV Eindhoven": ("PSV",),
    "River Plate": ("RIV",),
    "Real Madrid": ("RMA",),
    "San Lorenzo": ("SLO",),
    "Santos": ("SAN",),
    "São Paulo": ("SAO",),
    "Schalke 04": ("S04",),
    "Sevilla FC": ("SEV",),
    "Sporting Cristal": ("CRI",),
    "SS Lazio": ("LAZ",),
    "Tigres": ("TIG",),
    "Universidad Católica": ("UCA",),
    "Universidad de Chile": ("UCH",),
    "Urawa Red Diamonds": ("URA",),
    "Valencia": ("VAL",),
    "Vasco da Gama": ("VAS",),
    "Vélez Sarsfield": ("VEL", "velez sarfield"),
    "Villarreal": ("VIL", "villareal"),
    "Wolfsburgo": ("WOB",),
}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s).split())


ALIASES = {}
for _name, _v in CLUBS.items():
    for _a in (_name,) + _v[1:]:
        ALIASES[norm(_a)] = _name


def club_of(text):
    try:
        return ALIASES[norm(text)]
    except KeyError:
        raise SystemExit("club sin nombre en la tabla CLUBS: %r" % text)


def parse_team(name):
    """(year, club) of a classic team's name, None for a "Classics NN" placeholder"""
    if re.match(r"^Classics \d+$", name):
        return None
    m = re.match(r"^(\d{4}) (.+)$", name)
    if m:
        return int(m[1]), club_of(m[2])
    m = re.match(r"^(.+) (\d{4}) Classics$", name)
    if m:
        return int(m[2]), club_of(m[1])
    raise SystemExit("nombre de equipo no reconocido: %r" % name)


def read_requested():
    out = []
    for line in REQUESTED.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.endswith("*"):
            continue
        year, club = line.split(" ", 1)
        out.append((int(year), club_of(club)))
    return out


def u32(b, o):
    return int.from_bytes(b[o:o + 4], "little")


def p32(b, o, v):
    b[o:o + 4] = v.to_bytes(4, "little")


def put_text(b, o, s, n):
    enc = s.encode("utf-8")
    if len(enc) >= n:
        raise SystemExit("texto demasiado largo: %r" % s)
    b[o:o + n] = enc + bytes(n - len(enc))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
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

    text = wf.read_text(encoding="utf-8-sig")
    bom = wf.read_bytes()[:3] == b"\xef\xbb\xbf"
    eol = "\r\n" if b"\r\n" in wf.read_bytes() else "\n"
    lines = text.splitlines()

    team_at = {u32(team, o + T_ID): o for o in range(0, len(team), E.T_REC)}
    if any(M.comp_cid(comp, o) == NEW_CID for o in range(0, len(comp), M.COMP)):
        raise SystemExit("la competición %d ya existe: este cambio ya está aplicado" % NEW_CID)

    existing, placeholders = {}, []
    for tid in TEAM_IDS:
        name = pesdb.cstr(bytes(team[team_at[tid] + T_EN:team_at[tid] + T_EN + NAME_LEN]))
        got = parse_team(name)
        if got is None:
            placeholders.append(tid)
        elif got in existing:
            raise SystemExit("equipo repetido: %r" % (got,))
        else:
            existing[got] = tid

    requested = read_requested()
    if len(set(requested)) != len(requested):
        raise SystemExit("la lista pedida tiene repetidos")
    missing = sorted((c for c in requested if c not in existing), key=lambda c: (norm(c[1]), c[0]))
    reused = dict(zip(missing, placeholders))
    to_clone = missing[len(reused):]
    spare = placeholders[len(reused):]
    if spare:
        raise SystemExit("sobran %d placeholders: no previsto" % len(spare))

    next_tid = max(team_at) + 1
    next_coach = max(u32(team, o + T_COACH) for o in team_at.values()) + 1
    next_staff = max(u32(team, o + T_STAFF) for o in team_at.values()) + 1
    player_at = {u32(player, o + E.P_ID): o for o in range(0, len(player), E.P_REC)}
    next_pid = max(player_at) + 1
    next_peid = max(u32(assign, o + E.A_EID) for o in range(0, len(assign), E.A_REC)) + 1
    squads = collections.defaultdict(list)
    for o in range(0, len(assign), E.A_REC):
        squads[u32(assign, o + E.A_TID)].append(o)

    cloned, crest_copies = {}, []
    for k, key in enumerate(to_clone):
        source = placeholders[k % len(placeholders)]
        tid = next_tid + k
        rec = bytearray(team[team_at[source]:team_at[source] + E.T_REC])
        p32(rec, T_COACH, next_coach + k)
        p32(rec, T_ID, tid)
        p32(rec, T_STAFF, next_staff + k)
        team_at[tid] = len(team)
        team += rec
        for ao in squads[source]:
            old_pid = u32(assign, ao + E.A_PID)
            prec = bytearray(player[player_at[old_pid]:player_at[old_pid] + E.P_REC])
            p32(prec, E.P_ID, next_pid)
            player_at[next_pid] = len(player)
            player += prec
            arec = bytearray(assign[ao:ao + E.A_REC])
            p32(arec, E.A_EID, next_peid)
            p32(arec, E.A_PID, next_pid)
            p32(arec, E.A_TID, tid)
            squads[tid].append(len(assign))
            assign += arec
            next_pid += 1
            next_peid += 1
        for suffix in ("_r", "_r_l", "_r_ll"):
            crest_copies.append((flags / ("e_%06d%s.png" % (source, suffix)),
                                 flags / ("e_%06d%s.png" % (tid, suffix))))
        cloned[key] = tid

    clubs = dict(existing)
    clubs.update(reused)
    clubs.update(cloned)
    for (year, club), tid in clubs.items():
        o = team_at[tid]
        label = "%d %s" % (year, club)
        put_text(team, o + T_ES, label, NAME_LEN)
        put_text(team, o + T_EN, label, NAME_LEN)
        team[o + T_ABBR:o + T_ABBR + 3] = CLUBS[club][0].encode("ascii")

    order = sorted(clubs, key=lambda c: (norm(c[1]), c[0]))
    pairs = len(order) // 2
    sizes = [2 * (pairs // LEAGUES + (1 if i < pairs % LEAGUES else 0)) for i in range(LEAGUES)]
    sizes[-1] += len(order) % 2
    chunks, at = [], 0
    for n in sizes:
        chunks.append([clubs[c] for c in order[at:at + n]])
        at += n
    cids = list(OLD_CIDS) + [NEW_CID]

    used_rids = {int.from_bytes(regs[o + M.R_ID:o + M.R_ID + 2], "little") for o in range(0, len(regs), M.REG)}
    used_rids |= {int(l.split()[1]) for l in lines if l.startswith("league ")}
    template_rid = max(int(l.split()[1]) for l in lines
                       if l.startswith("league ") and re.search(r" cid=3361 ", l))
    new_rid = next(r for r in range(template_rid + 1, 65535) if r not in used_rids)

    conf_i = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    m = re.search(r"\bslots=(\S*)", lines[conf_i])
    used_slots = set(SERVED_FIXED)
    for line in lines:
        kind = line.split(" ", 1)[0]
        if kind in ("confgroups", "confsub", "confctryemb", "confnames"):
            for found in re.findall(r"\bslots=(\S*)", line):
                used_slots |= {int(p.split(":")[0]) for p in found.split(",") if p}
        if kind == "league":
            used_slots |= {int(s) for s in re.findall(r"\bslot=(\d+)", line)}
    new_slot = next(s for s in range(SLOT_FIRST, SLOT_END) if s not in used_slots)

    comp_o = next(o for o in range(0, len(comp), M.COMP) if M.comp_cid(comp, o) == 3361)
    crec = bytearray(comp[comp_o:comp_o + M.COMP])
    crec[M.CID_OFF], crec[M.CID_HI] = NEW_CID & 0xFF, NEW_CID >> 8
    put_text(crec, M.CODE_OFF, NEW_CODE, M.COMP - M.CODE_OFF)
    comp += crec
    reg_o = next(o for o in range(0, len(regs), M.REG) if M.reg_cid(regs, o) == 3361)
    grec = bytearray(regs[reg_o:reg_o + M.REG])
    grec[M.R_ID:M.R_ID + 2] = new_rid.to_bytes(2, "little")
    grec[M.R_CID], grec[M.R_CID_HI] = NEW_CID & 0xFF, NEW_CID >> 8
    regs += grec

    for i, cid in enumerate(cids):
        o = next(o for o in range(0, len(regs), M.REG) if M.reg_cid(regs, o) == cid)
        g = bytearray(regs[o:o + M.REG])
        g[M.R_TEAMS] = len(chunks[i])
        M.put_names(g, 0, LEAGUE_NAME % (i + 1, LEAGUES))
        g[M.R_CID_HI] = cid >> 8
        regs[o:o + M.REG] = g

    kept = bytearray()
    next_eid = max(u32(ents, o + M.E_EID) for o in range(0, len(ents), M.ENT)) + 1
    for o in range(0, len(ents), M.ENT):
        if pesdb.entry_rows(bytes(ents[o:o + M.ENT]))[0]["comp"] not in cids:
            kept += ents[o:o + M.ENT]
    for cid, chunk in zip(cids, chunks):
        for k, tid in enumerate(chunk):
            kept += pesdb.entry_pack(tid, next_eid, cid, k + 1)
            next_eid += 1
    raw["CompetitionEntry"] = kept

    for i, cid in enumerate(cids[:-1]):
        j = next(j for j, l in enumerate(lines) if l.startswith("league ") and " cid=%d " % cid in l)
        lines[j] = re.sub(r" clubs=\d+ ", " clubs=%d " % len(chunks[i]), lines[j])
        lines[j] = re.sub(r" name=.*$", " name=" + LEAGUE_NAME % (i + 1, LEAGUES), lines[j])
    last = max(j for j, l in enumerate(lines) if l.startswith("league "))
    lines.insert(last + 1, "league %d cid=%d region=222 country=0 conf=0 slot=%d tier=0 promote=0 demote=0 "
                           "clubs=%d legs=1 kickoff=166 name=%s"
                 % (new_rid, NEW_CID, new_slot, len(chunks[-1]), LEAGUE_NAME % (LEAGUES, LEAGUES)))
    lines[conf_i] = lines[conf_i][:m.end(1)] + ",%d:%d" % (new_slot, GROUP) + lines[conf_i][m.end(1):]

    print("pedidos %d | ya existían %d | placeholders reutilizados %d | equipos clonados %d | total %d"
          % (len(requested), len(requested) - len(missing), len(reused), len(cloned), len(order)))
    print("liga nueva: cid %d, regulación %d, slot %d" % (NEW_CID, new_rid, new_slot))
    at = 0
    for i, n in enumerate(sizes):
        part = order[at:at + n]
        at += n
        print("\n%s (cid %d, %d equipos)" % (LEAGUE_NAME % (i + 1, LEAGUES), cids[i], n))
        print("  " + "; ".join("%d %s" % c for c in part))
    if not a.apply:
        print("\nensayo: no se ha escrito nada")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path("D:/FL27-backups/classic-clubs-" + stamp)
    bak.mkdir(parents=True)
    for n in names:
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    shutil.copy2(wf, bak / "fl26world.txt")
    if module_wf.exists():
        shutil.copy2(module_wf, bak / "modules-fl26world.txt")
    for n in names:
        out = pesdb.wesys_pack(bytes(raw[n]), packed[n][:3])
        if pesdb.wesys_unpack(out) != bytes(raw[n]):
            raise SystemExit("%s no sobrevive el empaquetado" % n)
        (db / (n + ".bin")).write_bytes(out)
    data = (eol.join(lines) + eol).encode("utf-8-sig" if bom else "utf-8")
    wf.write_bytes(data)
    if module_wf.exists():
        module_wf.write_bytes(data)
    for src, dst in crest_copies:
        if src.exists():
            shutil.copy2(src, dst)
    print("\nescrito. respaldo:", bak)


if __name__ == "__main__":
    main()
