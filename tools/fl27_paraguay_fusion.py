"""fl27_paraguay_fusion.py --root <livecpk/_FL26Fusion> [--apply]

Paraguay had its pyramid twice. The leagues the cups and the averages use (427, 342, 1351 and the
B Nacional zones) held clubs with filler squads; the copies (1349, 1350, 880) held the real ones.
Each real club takes the place of its filler copy, with its own squad, coach, stadium and kits and
the better crest, name and abbreviation of the two. Then the copies go: 1349, 1350, 880, 1605, 1607
and the cup 1041. The two clubs only 1607 had join the Pre Copa of their department. The links go
427 - 342 - 1351 - 960. Backs up before writing; a second run finds nothing to do.
"""
import argparse
import datetime
import re
import shutil
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fl27_native_swap as N  # noqa: E402
import mkleague as M  # noqa: E402
import pesdb  # noqa: E402
import playeredit as E  # noqa: E402

M.CID_WIDE = True

LEAGUE_CID = {427: 449, 342: 848, 1351: 345}
REAL = {  # real club: the filler copy whose place it takes
    1261: 69466, 66485: 69467, 66487: 69468, 66488: 73503, 66489: 73508, 66490: 73506, 66491: 73510,
    66492: 73502, 66493: 73505, 66494: 73504, 66495: 73507, 83359: 73509,
    66496: 73521, 66497: 73525, 66498: 73513, 66499: 73517, 66500: 73515, 66501: 73516, 66502: 73520,
    66503: 73522, 66504: 73518, 66505: 73524, 77791: 73511, 77792: 73512, 77794: 73514, 77799: 73519,
    77803: 73523, 77806: 73526,
    83364: 66508, 83365: 66516, 83366: 66515, 83367: 66514, 83368: 66507, 83369: 66517, 83370: 66509,
    83371: 66513, 83372: 66511, 83373: 66510, 83374: 66520, 83375: 66521, 83376: 66518,
}
KEEP_NAME = {1261} | set(range(83364, 83377))
COPY_CREST = (66489, 66491, 66495, 66497, 66498, 66502, 66503, 66504, 66505)
SHARED = 83359   # plays in another country's league: the filler copy takes its place there
MOVED = {66573: (1462, 459), 66574: (1460, 457)}   # club: (league, cid)
DROP = {1349: 343, 1350: 344, 880: 3293, 1605: 1068, 1607: 1070}
DROP_CUP = (1041, 511)
DROP_GSETS = ("2", "24", "29")
LINKS = {427: (342, 0), 342: (1351, 427), 1351: (960, 342), 960: (0, 1351)}   # below, above
ABOVE = {342: 427, 1351: 342, 1453: 342, 1454: 342, 1455: 342, 1456: 342, 1457: 342}
OWN = {"league", "rcal", "ghome", "cupdays", "lphase", "lpname", "dates", "july", "gborder"}
T_EN, T_ABBR, NAME_LEN = 0x170, 0x372, 70
SIZES = (("_r", 128), ("_r_l", 256), ("_r_ll", 512))


def u32(b, o):
    return int.from_bytes(b[o:o + 4], "little")


def drop_items(line, slots, cup_cid):
    parts = line.split(" ")
    for j, part in enumerate(parts):
        key, eq, items = part.partition("=")
        if eq and key in ("slots", "countries", "slotemb"):
            parts[j] = key + "=" + ",".join(x for x in items.split(",") if x.split(":")[0] not in slots)
        elif eq and key == "cups":
            parts[j] = key + "=" + ",".join(x for x in items.split(",") if x.split(":")[0] != str(cup_cid))
    return " ".join(parts)


def grow_jline(line):
    """the two moved clubs get their department in the regional homes and in rcapout"""
    head, vals = line.split(" ")[:2], [int(x) for x in line.split()[2:]]
    pairs = [x for t, (reg, _) in MOVED.items() for x in (t, reg)]
    at = 1 + 6 * vals[0] if head[1] == "fl26_join_regional" else 0
    n = vals[at]
    vals[at + 1 + 2 * n:at + 1 + 2 * n] = pairs
    vals[at] = n + len(MOVED)
    return " ".join(head + [str(v) for v in vals])


def edit_world(lines):
    by_copy = {str(c): str(r) for r, c in REAL.items()}
    pat = re.compile(r"(?<!\d)(%s)(?!\d)" % "|".join(by_copy))
    slots = {re.search(r" slot=(\d+)", x).group(1) for x in lines
             if x.startswith("league ") and int(x.split()[1]) in DROP}
    out, hits = [], 0
    for line in lines:
        p = line.split(" ")
        kind, rid = p[0], int(p[1]) if len(p) > 1 and p[1].isdigit() else None
        if kind in OWN and (rid in DROP or (kind == "dates" and rid == DROP_CUP[0])):
            continue
        if kind == "gset" and p[1] in DROP_GSETS:
            continue
        if kind in ("confgroups", "confsub"):
            line = drop_items(line, slots, DROP_CUP[1])
        elif kind in ("jline", "ghome"):
            line, k = pat.subn(lambda m: by_copy[m.group(1)], line)
            hits += k
            if kind == "jline" and p[1] in ("fl26_join_regional", "fl26_join_rcapout"):
                line = grow_jline(line)
            for t, (reg, _) in MOVED.items():
                if kind == "ghome" and rid == reg:
                    line += ",%d" % t
        elif kind == "league":
            if rid in ABOVE:
                line = re.sub(r" above=\d+", " above=%d" % ABOVE[rid], line)
            if rid in ABOVE or " above=1453 " in line:
                line = re.sub(r" group=\d+", "", line)
            if rid == 1351:
                line = re.sub(r" promote=\d+", " promote=0", line)
            for reg, _ in MOVED.values():
                if rid == reg:
                    line = re.sub(r" clubs=(\d+)", lambda m: " clubs=%d" % (int(m.group(1)) + 1), line)
        out.append(line)
    bad = [x[:80] for x in out if re.search(r"\b(above|cuptop|cuplow|cup)=(%s|%d)\b"
                                           % ("|".join(map(str, DROP)), DROP_CUP[0]), x)]
    if bad:
        raise SystemExit("quedan enlaces a ligas quitadas: %s" % bad)
    return out, hits, slots


def edit_cup_files(mods, slots, cup=DROP_CUP):
    """the menu files without the dropped cup and without the dropped slots in the draws' lists"""
    rid, cid = str(cup[0]), str(cup[1])
    out = {}
    for name in ("fl26cupfolders.txt", "fl26cups.txt", "fl26cupmode.txt", "fl26cupconf.txt"):
        data = (mods / name).read_bytes()
        keep = []
        for raw in data.decode("utf-8-sig").splitlines(keepends=True):
            p = raw.strip().split(" ")
            if name == "fl26cupfolders.txt" and raw.startswith("folder ") and raw.split("|")[-3:-1] == [cid, rid]:
                continue
            if name == "fl26cups.txt" and p[:3] == ["cup", cid, rid]:
                continue
            if name == "fl26cupmode.txt" and p[:2] == ["cup", rid] and p[-1] == cid:
                continue
            if name == "fl26cupconf.txt" and p[0] == cid:
                continue
            if name == "fl26cupconf.txt" and len(p) == 3 and p[0].isdigit() and p[1] in "012345":
                items = [x for x in p[2].split(",") if x not in slots]
                raw = raw.replace(p[2], ",".join(items)) if items else raw
            keep.append(raw)
        new = "".join(keep).encode("utf-8-sig" if data[:3] == b"\xef\xbb\xbf" else "utf-8")
        if new != data:
            out[mods / name] = new
    return out


def edit_labels(mods, names):
    """the draw screens' club labels (id, separator, name) with the clubs' new names"""
    out = {}
    for name in ("fl27icteams.txt", "fl27acleteams.txt"):
        data = (mods / name).read_bytes()
        new = re.sub(r"(?m)^(\d+)([ \t])([^\r\n]*)",
                     lambda m: m.group(1) + m.group(2) + names.get(int(m.group(1)), m.group(3)),
                     data.decode("utf-8")).encode("utf-8")
        if new != data:
            out[mods / name] = new
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    root = Path(a.root)
    db, flags = root / "common/etc/pesdb", root / "common/render/symbol/flag"
    addons = root.parent.parent
    mods, kitmap = addons / "modules", addons / "content/kits/map.txt"
    wf, mwf = root / "fl26world.txt", mods / "fl26world.txt"
    before = wf.read_bytes()
    if mwf.read_bytes() != before:
        raise SystemExit("los dos fl26world.txt difieren")
    bom, eol = before[:3] == b"\xef\xbb\xbf", "\r\n" if b"\r\n" in before else "\n"
    lines = before.decode("utf-8-sig").splitlines()
    have = {int(x.split()[1]) for x in lines if x.startswith("league ")}
    if not have & set(DROP):
        print("nada que hacer")
        return
    if not set(DROP) <= have:
        raise SystemExit("solo quedan algunas de las ligas duplicadas")

    names = ("Team", "Competition", "CompetitionRegulation", "CompetitionEntry")
    packed = {n: (db / (n + ".bin")).read_bytes() for n in names}
    raw = {n: bytearray(pesdb.wesys_unpack(packed[n])) for n in names}
    team, comp, regs, ents = (raw[n] for n in names)
    player, assign = (pesdb.wesys_unpack((db / (n + ".bin")).read_bytes()) for n in ("Player", "PlayerAssignment"))
    team_at = {u32(team, o + 8): o for o in range(0, len(team), E.T_REC)}

    def tname(t):
        return pesdb.cstr(bytes(team[team_at[t] + T_EN:team_at[t] + T_EN + NAME_LEN]))

    squad = {}
    wanted = set(REAL) | set(REAL.values())
    for o in range(0, len(assign), E.A_REC):
        t = u32(assign, o + E.A_TID)
        if t in wanted:
            squad.setdefault(t, []).append(u32(assign, o + E.A_PID))
    pids = {p for s in squad.values() for p in s}
    pname = {}
    for o in range(0, len(player), E.P_REC):
        p = u32(player, o + E.P_ID)
        if p in pids:
            pname[p] = E.cstr(player[o + E.P_NAME:o + E.P_NAME + E.P_NAME_LEN]).strip()
    N.check_filler(REAL, {t: [pname.get(p, "") for p in s] for t, s in squad.items()})

    rows = [pesdb.entry_rows(bytes(ents[o:o + M.ENT]))[0] for o in range(0, len(ents), M.ENT)]
    real_of = {c: r for r, c in REAL.items()}
    gone = set(DROP.values()) | {DROP_CUP[1]}
    new_rows = []
    for e in rows:
        if e["comp"] in gone:
            continue
        t = real_of.get(e["team"])
        if t is None and e["team"] == SHARED:
            t = REAL[SHARED]
        new_rows.append((t or e["team"], e["rowid"], e["comp"], e["slot"]))
    rid = max(e["rowid"] for e in rows)
    for k, (t, (reg, cid)) in enumerate(sorted(MOVED.items()), 1):
        new_rows.append((t, rid + k, cid, max(s for _, _, c, s in new_rows if c == cid) + 1))
    if len({(t, c) for t, _, c, _ in new_rows}) < len(new_rows) - (len(rows) - len({(e["team"], e["comp"]) for e in rows})):
        raise SystemExit("un club quedaría dos veces en una competición")
    new_ents = b"".join(pesdb.entry_pack(*r) for r in new_rows)
    size = {c: len({t for t, _, cc, _ in new_rows if cc == c}) for c in list(LEAGUE_CID.values()) + [c for _, c in MOVED.values()]}
    if [size[c] for c in LEAGUE_CID.values()] != [12, 16, 17]:
        raise SystemExit("tamaños inesperados: %s" % size)

    new_comp = b"".join(bytes(comp[o:o + M.COMP]) for o in range(0, len(comp), M.COMP) if M.comp_cid(comp, o) not in gone)
    new_regs = bytearray()
    dead = set(DROP) | {DROP_CUP[0]}
    for o in range(0, len(regs), M.REG):
        g = bytearray(regs[o:o + M.REG])
        cid, own = M.reg_cid(g, 0), int.from_bytes(g[2:4], "little")
        if cid in gone:
            continue
        if own in LINKS:
            struct.pack_into("<HHH", g, 0, LINKS[own][0], own, LINKS[own][1])
        for _, c in MOVED.values():
            if cid == c:
                g[M.R_TEAMS] = (g[M.R_TEAMS] & 0xc0) | size[c]
        if own not in dead and set(struct.unpack_from("<HHH", g, 0)) & dead:
            raise SystemExit("la regulación %d apunta a una liga quitada" % own)
        new_regs += g

    for r, c in REAL.items():
        old = tname(r)
        if r not in KEEP_NAME:
            o, k = team_at[r], team_at[c]
            for f, n in ((T_EN, NAME_LEN), (T_ABBR, 4)):
                team[o + f:o + f + n] = team[k + f:k + f + n]
        print("%5d %-32s <- %5d  %s%s" % (r, tname(r), c, "(era %s) " % old if old != tname(r) else "",
                                          "escudo de la copia" if r in COPY_CREST else ""))

    world, hits, slots = edit_world(lines)
    cup_files = edit_cup_files(mods, slots)
    cup_files.update(edit_labels(mods, {r: tname(r) for r in REAL}))
    text = kitmap.read_bytes().decode("utf-8")
    line_of = {int(m.group(1)): m.group(2) for m in re.finditer(r'(?m)^ *(\d+) *, *("[^"]+")', text)}
    add = [(r, line_of[c]) for r, c in sorted(REAL.items()) if r not in line_of and c in line_of]
    new_map = text + ("" if text.endswith("\n") else "\r\n") + "".join("%d, %s   # %s\r\n" % (r, f, tname(r)) for r, f in add)
    print("kits añadidos:", ", ".join(tname(r) for r, _ in add))
    print("sin kit en los paquetes:", ", ".join(tname(r) for r, c in REAL.items() if r not in line_of and c not in line_of))
    print("ids cambiados en el mundo: %d; líneas %d -> %d; inscripciones %d -> %d; competiciones -%d; regulaciones -%d"
          % (hits, len(lines), len(world), len(rows), len(new_rows), (len(comp) - len(new_comp)) // M.COMP,
             (len(regs) - len(new_regs)) // M.REG))
    print("otros ficheros:", ", ".join(p.name for p in cup_files))
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return

    out = {}
    for n, b in (("Team", bytes(team)), ("Competition", new_comp), ("CompetitionRegulation", bytes(new_regs)),
                 ("CompetitionEntry", new_ents)):
        out[db / (n + ".bin")] = pesdb.wesys_pack(b, packed[n][:3])
        if pesdb.wesys_unpack(out[db / (n + ".bin")]) != b:
            raise SystemExit("%s no sobrevive el empaquetado" % n)
    body = (eol.join(world) + eol).encode("utf-8-sig" if bom else "utf-8")
    out.update({wf: body, mwf: body, kitmap: new_map.encode("utf-8")})
    out.update(cup_files)
    for r in COPY_CREST:
        for suffix, _ in SIZES:
            src = (flags / ("e_%06d%s.png" % (REAL[r], suffix))).read_bytes()
            for variant in ("_r", "_r_b", "_r_w"):
                p = flags / ("e_%06d%s.png" % (r, suffix.replace("_r", variant, 1)))
                if variant == "_r" or p.exists():
                    out[p] = src
    bak = Path("D:/FL27-backups/paraguay-fusion-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    for p in out:
        if p.exists():
            q = bak / p.relative_to(addons)
            q.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(p, q)
    for p, b in out.items():
        p.write_bytes(b)
    print("escrito: %d ficheros. respaldo: %s" % (len(out), bak))


if __name__ == "__main__":
    main()
