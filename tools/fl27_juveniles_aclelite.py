"""Youth national tournaments of FL27 as playable cups, and the AFC Champions League Elite.

The youth cups of the world were `ccup` lines with ko=0, which fl26swiss never reads. Each one
becomes two tcups: the group stage (new regulation, draws allowed) and the knockout (the old
regulation, so competition id, emblem and catalogue row stay). The two World Cups take their
entrants from the confederation tournaments. The AFC Champions League Elite 2026-27 is two
leagues of 16 (8 matches each, no club of the same association), top 8 of each to a knockout.

    python tools/fl27_juveniles_aclelite.py --root <livecpk world> --modules <modules> [--apply]
"""
import argparse
import random
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mkleague as M
import pesdb
from fl27_copas_pendientes import TEMPLATE_CODE, World, build_catalogue, write_catalogue

GROUP_TEMPLATE, KNOCKOUT_TEMPLATE = 644, 662
HOSTS = {"UEFA": 1819, "AFC": 1831, "CAF": 1836, "CONCACAF": 1838, "CONMEBOL": 1832, "OFC": 964}

CONFEDERATIONS = [
    (867, "Eurocopa Sub-17", "UEFA", [130, 135, 140]),
    (868, "Copa Asiática Sub-17", "AFC", [130, 135, 140]),
    (871, "Copa Africana de Naciones Sub-17", "CAF", [130, 135, 140]),
    (872, "Campeonato Sub-17 de CONCACAF", "CONCACAF", [130, 135, 140]),
    (873, "Sudamericano Sub-17", "CONMEBOL", [130, 135, 140, 145, 150]),
    (874, "Campeonato Sub-17 de Oceanía", "OFC", [130, 135, 140]),
    (869, "Eurocopa Sub-19", "UEFA", [170, 175, 180]),
    (870, "Copa Asiática Sub-20", "AFC", [170, 175, 180]),
    (875, "Copa Africana de Naciones Sub-20", "CAF", [170, 175, 180]),
    (876, "Campeonato Sub-20 de CONCACAF", "CONCACAF", [170, 175, 180]),
    (877, "Sudamericano Sub-20", "CONMEBOL", [170, 175, 180, 185, 190]),
    (878, "Campeonato Sub-20 de Oceanía", "OFC", [170, 175, 180]),
]
WORLD_CUPS = [
    (785, "Mundial Sub-20", [260, 263, 266], 253, [270, 274, 278, 282]),
    (786, "Mundial Sub-17", [308, 311, 314], 301, [319, 323, 327, 331, 335]),
]

ACL_WEST = [("KSA", 1349), ("KSA", 1489), ("KSA", 2577), ("KSA", 9012), ("KSA", 1350),
            ("UAE", 66871), ("UAE", 76950), ("UAE", 71635),
            ("QAT", 69709), ("QAT", 67024), ("QAT", 76846),
            ("IRN", 67112), ("IRN", 68138), ("UZB", 76959), ("UZB", 66895), ("IRQ", 71598)]
ACL_EAST = [("JPN", 146), ("JPN", 149), ("JPN", 156), ("JPN", 158), ("JPN", 157),
            ("KOR", 65815), ("KOR", 71448), ("KOR", 71627),
            ("THA", 67029), ("THA", 70937), ("THA", 76927),
            ("CHN", 4094), ("CHN", 295), ("AUS", 76602), ("MAS", 70484), ("VIE", 76980)]
ACL_NAME = "AFC Champions League Elite"
ACL_DAYS = [256, 284, 298, 305, 326, 340, 38, 45]
ACL_CODE = "FL_ACLE"

ROUND_NAMES = {16: "Dieciseisavos de final", 8: "Octavos de final", 4: "Cuartos de final",
               2: "Semifinales", 1: "Final"}


def fixed(team):
    return 0x50000000 | team


def place(group, position):
    return 0xD0000000 | group << 8 | position


def winner(tie, cup=0):
    return 0x20000000 | cup << 8 | tie


def loser(tie, cup=0):
    return 0x30000000 | cup << 8 | tie


def best(position):
    return 0x40000000 | position


class Builder:
    def __init__(self, w):
        self.w = w
        self.group_id = 1 + max(int(l.split()[2]) for l in w.lines
                                if l.startswith("sline fl26_swiss_tgroup "))
        self.emblems = []

    def free_regulation(self):
        regs = self.w.reg_offsets()
        used = {int(n) for l in self.w.lines if l.startswith(("sline ", "lphase ", "ccup "))
                for n in l.split()[1:3] if n.isdigit()}
        return next(r for r in range(256, 1024) if r not in regs and r not in used)

    def new_competition(self, code, host):
        w = self.w
        comps = w.comp_offsets()
        template = w.find_code(TEMPLATE_CODE)
        cid = next(c for c in range(4094, 255, -1) if c not in comps)
        row = bytearray(w.comp[comps[template]:comps[template] + M.COMP])
        host_comp = comps[M.reg_cid(w.regs, w.reg_offsets()[host])]
        row[M.CID_OFF], row[M.CID_HI] = cid & 0xff, cid >> 8
        row[M.REGION_OFF] = w.comp[host_comp + M.REGION_OFF]
        row[M.FLAG_OFF] = (row[M.FLAG_OFF] & ~7) | (w.comp[host_comp + M.FLAG_OFF] & 7)
        M.put(row, M.CODE_OFF, code, M.COMP - M.CODE_OFF)
        w.comp += row
        return cid

    def put_regulation(self, rid, cid, template, name):
        w = self.w
        regs = w.reg_offsets()
        row = bytearray(w.regs[regs[template]:regs[template] + M.REG])
        row[M.R_ID:M.R_ID + 2] = rid.to_bytes(2, "little")
        row[M.R_CID], row[M.R_CID_HI] = cid & 0xff, cid >> 8
        M.put_names(row, 0, name)
        if rid in regs:
            w.regs[regs[rid]:regs[rid] + M.REG] = row
        else:
            if len(regs) >= 4096:
                raise SystemExit("no regulation rows left (4096)")
            w.regs += row

    def drop_lines(self, rid):
        pattern = re.compile(r"(ccup %d |lpname %d |lphase \d+ %d )" % (rid, rid, rid))
        self.w.lines = [l for l in self.w.lines if not pattern.match(l)]

    def add_cup(self, rid, name, host, fill, rounds, ties, round_names, ranked=()):
        assert len(rounds) <= 8 and len(ties) <= 160 and len(ranked) <= 24, name
        values = [rid, fill, 257, len(rounds)]
        for days in rounds:
            values += [len(days), days[0], days[1] if len(days) > 1 else 0]
        values.append(len(ties))
        for tie in ties:
            values += list(tie)
        if ranked:
            values += [1, len(ranked)] + list(ranked)
        w = self.w
        w.lines.append("sline fl26_swiss_tcup " + " ".join(str(v) for v in values))
        w.lines.append("lphase %d %d 1" % (host, rid))
        w.lines.append("lpname %d %s" % (rid, name))
        for k, label in enumerate(round_names):
            w.lines.append("lpname %d %s" % (0xC000 + rid * 8 + k, label))

    def add_group_stage(self, name, code, host, days, schedules, knockout):
        """schedules: one list per group of matchdays of (home, away); returns the table ids"""
        rid = self.free_regulation()
        cid = self.new_competition(code, host)
        self.put_regulation(rid, cid, GROUP_TEMPLATE, name)
        ties, members = [], [[] for _ in schedules]
        for day in range(len(days)):
            for g, schedule in enumerate(schedules):
                for home, away in schedule[day]:
                    members[g].append(len(ties))
                    ties.append((day, fixed(home) if home < 0x1000000 else home,
                                 fixed(away) if away < 0x1000000 else away))
        self.add_cup(rid, name, host, days[0] - 5, [[d] for d in days], ties,
                     ["Fecha %d" % (i + 1) for i in range(len(days))])
        tables = []
        for own in members:
            assert self.group_id < 256, "no group table id left"
            self.w.lines.append("sline fl26_swiss_tgroup %d %d 0 1 %d %d %s" %
                                (self.group_id, rid, knockout, len(own), " ".join(map(str, own))))
            tables.append(self.group_id)
            self.group_id += 1
        return cid, tables


def round_robin(teams):
    """matchdays of (home, away) source values; teams are already source values"""
    ring = list(teams) + ([None] if len(teams) % 2 else [])
    n = len(ring)
    days = []
    for d in range(n - 1):
        pairs = []
        for i in range(n // 2):
            a, b = ring[i], ring[n - 1 - i]
            if a is not None and b is not None:
                pairs.append((a, b) if (d + i) % 2 == 0 else (b, a))
        days.append(pairs)
        ring = [ring[0], ring[-1]] + ring[1:-1]
    return days


def knockout(first, third_place=True):
    """full bracket from the first round's pairs: (ties, round names)"""
    ties = [(0, a, b) for a, b in first]
    names = [ROUND_NAMES[len(first)]]
    previous = list(range(len(first)))
    level = 0
    while len(previous) > 1:
        level += 1
        if len(previous) == 2 and third_place:
            # before the final: fl26swiss keeps the winner of the cup's last tie as champion
            ties.append((level, loser(previous[0]), loser(previous[1])))
        current = []
        for i in range(0, len(previous), 2):
            current.append(len(ties))
            ties.append((level, winner(previous[i]), winner(previous[i + 1])))
        names.append(ROUND_NAMES[len(current)])
        previous = current
    return ties, names


def youth_clubs(w, rid):
    for line in w.lines:
        if line.startswith("ccup %d " % rid):
            return [int(x) for x in re.search(r" clubs=([\d,]+)", line).group(1).split(",")]
    raise SystemExit("youth cup %d not found" % rid)


def cup_code(prefix, rid):
    return "%s%d_G" % (prefix, rid)


def build_confederation(b, rid, name, confederation, days):
    w = b.w
    clubs = youth_clubs(w, rid)
    count = 4 if len(clubs) == 16 else 2
    groups = [[fixed(t) for t in clubs[i::count]] for i in range(count)]
    cid = M.reg_cid(w.regs, w.reg_offsets()[rid])
    host = HOSTS[confederation]
    b.drop_lines(rid)
    group_cid, tables = b.add_group_stage(name + " - Fase de grupos", cup_code("FL_YG", rid), host,
                                          days, [round_robin(g) for g in groups], rid)
    t = tables
    if count == 4:
        first = [(place(t[0], 1), place(t[1], 2)), (place(t[2], 1), place(t[3], 2)),
                 (place(t[1], 1), place(t[0], 2)), (place(t[3], 1), place(t[2], 2))]
    else:
        first = [(place(t[0], 1), place(t[1], 2)), (place(t[1], 1), place(t[0], 2))]
    ties, names = knockout(first)
    last = days[-1]
    rounds = [[last + 7 + 5 * i] for i in range(len(names))]
    b.put_regulation(rid, cid, KNOCKOUT_TEMPLATE, name)
    b.add_cup(rid, name, host, last + 2, rounds, ties, names)
    b.emblems.append((cid, group_cid))
    return t


def qualifiers(tables, rid, count):
    """the first `count` of the group tables, all winners first, then all runners-up ..."""
    out = [place(g, p) for p in range(1, 6) for g in tables]
    assert len(out) >= count, rid
    return out[:count]


def world_cup_entrants(w, rid, tables):
    hosts = [fixed(t) for t in youth_clubs(w, rid)]
    if rid == 785:
        return (hosts + qualifiers(tables[869], 869, 4) + qualifiers(tables[877], 877, 4)
                + [winner(i, 870) for i in range(4)] + [winner(i, 875) for i in range(4)]
                + [winner(i, 876) for i in range(4)] + [winner(3, 878), loser(3, 878)])
    return (hosts + qualifiers(tables[867], 867, 11) + qualifiers(tables[873], 873, 7)
            + qualifiers(tables[868], 868, 8) + qualifiers(tables[871], 871, 10)
            + qualifiers(tables[872], 872, 8) + qualifiers(tables[874], 874, 3))


def build_world_cup(b, rid, name, days, fill, knockout_days, tables):
    w = b.w
    entrants = world_cup_entrants(w, rid, tables)
    count = len(entrants) // 4
    assert len(entrants) in (24, 48), (name, len(entrants))
    groups = [entrants[i::count] for i in range(count)]
    cid = M.reg_cid(w.regs, w.reg_offsets()[rid])
    host = HOSTS["UEFA"]
    b.drop_lines(rid)
    group_cid, t = b.add_group_stage(name + " - Fase de grupos", cup_code("FL_YG", rid), host,
                                     days, [round_robin(g) for g in groups], rid)
    first_of = [place(g, 1) for g in t]
    second_of = [place(g, 2) for g in t]
    if count == 6:
        first = [(first_of[0], best(4)), (first_of[1], best(3)), (first_of[2], best(2)),
                 (first_of[3], best(1)), (first_of[4], second_of[3]), (first_of[5], second_of[4]),
                 (second_of[0], second_of[2]), (second_of[1], second_of[5])]
    else:
        first = ([(first_of[i], best(8 - i)) for i in range(8)]
                 + [(first_of[8 + i], second_of[i]) for i in range(4)]
                 + [(second_of[4 + i], second_of[11 - i]) for i in range(4)])
    ties, names = knockout(first)
    b.put_regulation(rid, cid, KNOCKOUT_TEMPLATE, name)
    b.add_cup(rid, name, host, fill, [[d] for d in knockout_days], ties, names,
              ranked=[place(g, 3) for g in t])
    b.emblems.append((cid, group_cid))


def league_phase(clubs, seed):
    """8 matchdays of 16 clubs, nobody against its own association, 4 home and 4 away each"""
    rng = random.Random(seed)
    teams = [t for _, t in clubs]
    country = {t: c for c, t in clubs}
    for _ in range(2000):
        played, days = set(), []
        while len(days) < 8:
            def match(rest):
                if not rest:
                    return []
                a = min(rest, key=lambda x: sum(country[x] != country[y] and frozenset((x, y)) not in played
                                                for y in rest))
                options = [y for y in rest if y != a and country[y] != country[a]
                           and frozenset((a, y)) not in played]
                rng.shuffle(options)
                for y in options:
                    tail = match([x for x in rest if x not in (a, y)])
                    if tail is not None:
                        return [(a, y)] + tail
                return None
            day = match(rng.sample(teams, len(teams)))
            if day is None:
                break
            days.append(day)
            played.update(frozenset(p) for p in day)
        if len(days) == 8:
            break
    else:
        raise SystemExit("no league phase found")
    left = {t: [] for t in teams}
    for d, day in enumerate(days):
        for k, (x, y) in enumerate(day):
            left[x].append((y, d, k))
            left[y].append((x, d, k))
    used, home = set(), {}
    for start in teams:
        stack = [start]
        while stack:
            x = stack[-1]
            while left[x] and left[x][-1][1:] in used:
                left[x].pop()
            if not left[x]:
                stack.pop()
                continue
            y, d, k = left[x].pop()
            used.add((d, k))
            home[(d, k)] = (x, y)
            stack.append(y)
    return [[home[(d, k)] for k in range(8)] for d in range(8)]


def build_acl(b):
    host = HOSTS["AFC"]
    rid_cup = b.free_regulation()
    cid = b.new_competition(ACL_CODE, host)
    b.put_regulation(rid_cup, cid, KNOCKOUT_TEMPLATE, ACL_NAME)
    schedules = [league_phase(ACL_WEST, 1), league_phase(ACL_EAST, 2)]
    league_cid, (west, east) = b.add_group_stage(ACL_NAME + " - Fase de liga", ACL_CODE + "_G", host,
                                                 ACL_DAYS, schedules, rid_cup)
    first = [(place(g, h), place(g, a)) for g in (west, east) for h, a in ((1, 8), (4, 5), (2, 7), (3, 6))]
    ties = [(0, a, c) for a, c in first]
    ties += [(1, winner(x), winner(y)) for x, y in ((0, 5), (4, 1), (2, 7), (6, 3))]
    ties += [(2, winner(8), winner(9)), (2, winner(10), winner(11)), (3, winner(12), winner(13))]
    b.add_cup(rid_cup, ACL_NAME, host, 50, [[59, 73], [112], [116], [120]], ties,
              ["Octavos de final", "Cuartos de final", "Semifinales", "Final"])
    b.emblems += [(8, cid), (8, league_cid)]


def build(w):
    if w.find_code(ACL_CODE) is not None:
        raise SystemExit("ya aplicado: %s existe" % ACL_CODE)
    b = Builder(w)
    tables = {}
    pending = [(r, n, d, f, k) for r, n, d, f, k in WORLD_CUPS]
    for rid, name, confederation, days in CONFEDERATIONS:
        tables[rid] = build_confederation(b, rid, name, confederation, days)
    for rid, name, days, fill, knockout_days in pending:
        build_world_cup(b, rid, name, days, fill, knockout_days, tables)
    build_acl(b)
    return b


def copy_emblems(w, pairs):
    folder = w.root / "common/render/symbol/emblemLc"
    done = 0
    for source, target in pairs:
        for variant in ("", "_w", "_b"):
            for size in ("_l", "_ll"):
                src = folder / ("emb_%04d%s%s.png" % (source, variant, size))
                dst = folder / ("emb_%04d%s%s.png" % (target, variant, size))
                if src.exists() and not dst.exists():
                    shutil.copy2(src, dst)
                    done += 1
    return done


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--modules", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--backups", default="D:/FL27-backups")
    a = ap.parse_args()
    w = World(a.root)
    modules = Path(a.modules)
    catalogue = modules / "fl26cups.txt"
    before = (len(w.comp) // M.COMP, len(w.regs) // M.REG)
    b = build(w)
    rows = build_catalogue(w, catalogue.read_text(encoding="utf-8"))
    after = (len(w.comp) // M.COMP, len(w.regs) // M.REG)
    cups = sum(l.startswith("sline fl26_swiss_tcup ") for l in w.lines)
    print("competiciones %d -> %d, regulaciones %d -> %d" % (before[0], after[0], before[1], after[1]))
    print("copas tcup: %d (max 256); tablas de grupo hasta %d (max 255); catalogo: %d filas"
          % (cups, b.group_id - 1, len(rows)))
    assert cups <= 256
    if not a.apply:
        print("simulacion: no se ha escrito nada")
        return
    backup = Path(a.backups) / ("juveniles-acle-" + time.strftime("%Y%m%d-%H%M%S"))
    backup.mkdir(parents=True)
    for path, label in ((w.db / "Competition.bin", "Competition.bin"),
                        (w.db / "CompetitionRegulation.bin", "CompetitionRegulation.bin"),
                        (w.root / "fl26world.txt", "fl26world.txt"),
                        (modules / "fl26world.txt", "modules-fl26world.txt"),
                        (catalogue, "fl26cups.txt")):
        if path.exists():
            shutil.copy2(path, backup / label)
    (w.db / "Competition.bin").write_bytes(pesdb.wesys_pack(bytes(w.comp)))
    (w.db / "CompetitionRegulation.bin").write_bytes(pesdb.wesys_pack(bytes(w.regs)))
    text = (w.eol.join(w.lines) + w.eol).encode("utf-8")
    (w.root / "fl26world.txt").write_bytes(text)
    if (modules / "fl26world.txt").exists():
        (modules / "fl26world.txt").write_bytes(text)
    write_catalogue(catalogue, rows)
    print("emblemas copiados:", copy_emblems(w, b.emblems))
    check = World(a.root)
    assert check.comp == w.comp and check.regs == w.regs and check.lines == w.lines, "round-trip"
    print("round-trip correcto. respaldo:", backup)


if __name__ == "__main__":
    main()
