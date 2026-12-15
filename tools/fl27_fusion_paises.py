"""fl27_fusion_paises.py --root <livecpk/_FL26Fusion> --pais uruguay|chile|peru|bolivia|ecuador|venezuela [--apply]

The duplicated leagues of six CONMEBOL countries go, and the ones the cups and fl26join use stay.
Where a club plays a kept league with a filler squad and its real version is elsewhere (a
duplicated league or an English league filled with other countries' clubs), the two swap places:
every entry and every id in the world's fans, jline and ghome lines. The real one keeps its own
squad, coach, kit and crest. A dropped league's rows go with it, so a copy that was there is left
in no league. Promotion is left to fl26join alone. Backs up before writing; a second run finds
nothing to do.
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
import fl27_cup_parents as C  # noqa: E402
import fl27_native_swap as N  # noqa: E402
import fl27_paraguay_fusion as P  # noqa: E402
import mkleague as M  # noqa: E402
import pesdb  # noqa: E402
import playeredit as E  # noqa: E402

M.CID_WIDE = True
BO_A = (1325, 1326, 1328, 1330, 1332, 1334, 1336, 1338, 1340, 1342)
PAISES = {
    "uruguay": {"drop": (881,), "cup": None, "gsets": (), "real": {}, "attrs": {}, "above": {}, "below": {}},
    "ecuador": {"drop": tuple(range(883, 891)), "cup": None, "gsets": (), "real": {}, "attrs": {}, "above": {}, "below": {}},
    "venezuela": {"drop": (891,), "cup": None, "gsets": (), "real": {}, "attrs": {}, "above": {}, "below": {}},
    "chile": {
        "drop": (1348,), "cup": None, "gsets": ("23",),
        "real": {83347: 66406, 82897: 66473, 82898: 66480, 82899: 66482},
        "attrs": {1347: {"demote": 0}, 1602: {"above": 1943, "promote": 0},
                  **{r: {"group": None} for r in (1943, 1944, 1945, 1946)}},
        "above": {1348: 1943}, "below": {1348: 1943},
    },
    "peru": {
        "drop": (1353, 1609, 1610, 1611, 1612), "cup": (1042, 767), "gsets": ("33", "34"),
        "real": {83378: 73553, 83380: 73558, 83381: 73559, 83382: 73561, 83383: 73562, 83384: 73564, 83385: 73570},
        "attrs": {1345: {"demote": 0, "cup": None, "cupall": None, "cuptop": None, "cuplow": None, "cupn": None}},
        "above": {}, "below": {},
    },
    "bolivia": {
        "drop": (882, 1324, 1344), "cup": None, "gsets": ("20", "21"),
        "real": {82905: 65920, 83425: 65854, 83426: 65977, 83427: 65993, 83428: 66010, 83429: 66008,
                 83430: 65849, 83431: 65912, 83432: 66028},
        "attrs": {223: {"demote": 0}, **{r: {"above": 223, "promote": 0, "group": None} for r in BO_A}},
        "above": {1344: 223, 1324: 223}, "below": {1324: 1326},
    },
}


def edit_world(lines, conf):
    """(lines, ids swapped, slots of the dropped leagues)"""
    drop, cup = set(conf["drop"]), conf["cup"]
    swap = {}
    for r, c in conf["real"].items():
        swap[str(r)], swap[str(c)] = str(c), str(r)
    pat = re.compile(r"(?<!\d)(%s)(?!\d)" % "|".join(swap)) if swap else None
    slots = {re.search(r" slot=(\d+)", x).group(1) for x in lines
             if x.startswith("league ") and int(x.split()[1]) in drop}
    out, hits = [], 0
    for line in lines:
        p = line.split(" ")
        kind, rid = p[0], int(p[1]) if len(p) > 1 and p[1].isdigit() else None
        if kind in P.OWN and (rid in drop or (cup and kind == "dates" and rid == cup[0])):
            continue
        if kind == "gset" and p[1] in conf["gsets"]:
            continue
        if kind in ("confgroups", "confsub"):
            line = P.drop_items(line, slots, cup[1] if cup else None)
        elif pat and kind in ("jline", "ghome", "fans"):
            line, k = pat.subn(lambda m: swap[m.group(1)], line)
            hits += k
        elif kind == "league":
            for key, val in conf["attrs"].get(rid, {}).items():
                if not re.search(r" %s=\S+" % key, line):
                    raise SystemExit("la liga %d no tiene %s" % (rid, key))
                line = re.sub(r" %s=\S+" % key, "" if val is None else " %s=%s" % (key, val), line, count=1)
        out.append(line)
    dead = "|".join(map(str, sorted(drop | ({cup[0]} if cup else set()))))
    bad = [x[:90] for x in out if x.startswith(("league ", "gset "))
           and re.search(r"(?:\b(?:above|cuptop|cuplow|cup)=|[=,:](?=\d+:\d+))(%s)\b" % dead, x.split(" name=")[0])]
    if bad:
        raise SystemExit("quedan enlaces a ligas quitadas: %s" % bad)
    return out, hits, slots


def swap_rows(rows, conf, gone):
    """entry rows without the dropped competitions and with each pair's clubs swapped"""
    swap = {**conf["real"], **{c: r for r, c in conf["real"].items()}}
    return [(swap.get(e["team"], e["team"]), e["rowid"], e["comp"], e["slot"]) for e in rows if e["comp"] not in gone]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--pais", required=True, choices=sorted(PAISES))
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    conf, root = PAISES[a.pais], Path(a.root)
    db, addons = root / "common/etc/pesdb", root.parent.parent
    mods = addons / "modules"
    wf, mwf = root / "fl26world.txt", mods / "fl26world.txt"
    before = wf.read_bytes()
    if mwf.read_bytes() != before:
        raise SystemExit("los dos fl26world.txt difieren")
    bom, eol = before[:3] == b"\xef\xbb\xbf", "\r\n" if b"\r\n" in before else "\n"
    lines = before.decode("utf-8-sig").splitlines()
    cid_of = {int(x.split()[1]): int(re.search(r" cid=(\d+)", x).group(1)) for x in lines if x.startswith("league ")}
    drop = set(conf["drop"])
    if not drop & set(cid_of):
        print(a.pais + ": nada que hacer")
        return
    if not drop <= set(cid_of):
        raise SystemExit("solo quedan algunas de las ligas duplicadas")

    names = ("Competition", "CompetitionRegulation", "CompetitionEntry")
    packed = {n: (db / (n + ".bin")).read_bytes() for n in names}
    comp, regs, ents = (pesdb.wesys_unpack(packed[n]) for n in names)
    team, player, assign = (pesdb.wesys_unpack((db / (n + ".bin")).read_bytes())
                            for n in ("Team", "Player", "PlayerAssignment"))
    tname = {N.u32(team, o + E.T_ID): pesdb.cstr(bytes(team[o + E.T_NAME:o + E.T_NAME + E.T_NAME_LEN]))
             for o in range(0, len(team), E.T_REC)}
    wanted, squad = set(conf["real"]) | set(conf["real"].values()), {}
    for o in range(0, len(assign), E.A_REC):
        t = N.u32(assign, o + E.A_TID)
        if t in wanted:
            squad.setdefault(t, []).append(N.u32(assign, o + E.A_PID))
    pids = {p for s in squad.values() for p in s}
    pname = {}
    for o in range(0, len(player), E.P_REC):
        p = N.u32(player, o + E.P_ID)
        if p in pids:
            pname[p] = E.cstr(player[o + E.P_NAME:o + E.P_NAME + E.P_NAME_LEN]).strip()
    N.check_filler(conf["real"], {t: [pname.get(p, "") for p in s] for t, s in squad.items()})
    if any(len(squad[r]) < N.MIN_SQUAD for r in conf["real"]):
        raise SystemExit("una plantilla real es demasiado corta")

    rows = [pesdb.entry_rows(bytes(ents[o:o + M.ENT]))[0] for o in range(0, len(ents), M.ENT)]
    gone = {cid_of[r] for r in drop} | ({conf["cup"][1]} if conf["cup"] else set())
    new_rows = swap_rows(rows, conf, gone)
    kept_cids = {c for r, c in cid_of.items() if r not in drop}
    plays = {t for t, _, c, _ in new_rows if c in kept_cids}
    for r, c in conf["real"].items():
        print("%5d %-28s <-> %5d %-28s %d jugadores" % (r, tname[r], c, tname[c], len(squad[r])))
        if r not in plays:
            raise SystemExit("%d se queda sin liga" % r)
    sizes = {}
    for _, _, c, _ in new_rows:
        sizes[c] = sizes.get(c, 0) + 1
    old = {}
    for e in rows:
        old[e["comp"]] = old.get(e["comp"], 0) + 1
    if any(sizes.get(c) != n for c, n in old.items() if c not in gone):
        raise SystemExit("cambia el tamaño de otra competición")
    new_ents = b"".join(pesdb.entry_pack(*r) for r in new_rows)
    new_comp = b"".join(bytes(comp[o:o + M.COMP]) for o in range(0, len(comp), M.COMP)
                        if M.comp_cid(comp, o) not in gone)
    new_regs, dead = bytearray(), drop | ({conf["cup"][0]} if conf["cup"] else set())
    for o in range(0, len(regs), M.REG):
        g = bytearray(regs[o:o + M.REG])
        if M.reg_cid(g, 0) in gone:
            continue
        below, own, above = struct.unpack_from("<HHH", g, 0)
        link = (conf["below"].get(below, below), own, conf["above"].get(above, above))
        if set(link) & dead:
            raise SystemExit("la regulación %d apunta a una liga quitada" % own)
        struct.pack_into("<HHH", g, 0, *link)
        new_regs += g
    if C.find_orphans(new_regs):
        raise SystemExit("quedarían grupos de copa sin madre: tools/fl27_cup_parents.py")
    world, hits, slots = edit_world(lines, conf)
    cup_files = P.edit_cup_files(mods, slots, conf["cup"] or (None, None))
    lost = sorted({e["team"] for e in rows if e["comp"] in gone} - {t for t, _, _, _ in new_rows})
    print("quedan sin liga:", "; ".join("%d %s" % (t, tname.get(t, "?")) for t in lost))
    print("ids cambiados en el mundo: %d; líneas %d -> %d; inscripciones %d -> %d; competiciones -%d; regulaciones -%d"
          % (hits, len(lines), len(world), len(rows), len(new_rows), (len(comp) - len(new_comp)) // M.COMP,
             (len(regs) - len(new_regs)) // M.REG))
    print("otros ficheros:", ", ".join(p.name for p in cup_files))
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return
    out = {}
    for n, b in zip(names, (new_comp, bytes(new_regs), new_ents)):
        out[db / (n + ".bin")] = pesdb.wesys_pack(b, packed[n][:3])
        if pesdb.wesys_unpack(out[db / (n + ".bin")]) != b:
            raise SystemExit("%s no sobrevive el empaquetado" % n)
    body = (eol.join(world) + eol).encode("utf-8-sig" if bom else "utf-8")
    out.update({wf: body, mwf: body})
    out.update(cup_files)
    bak = Path("D:/FL27-backups/%s-fusion-%s" % (a.pais, datetime.datetime.now().strftime("%Y%m%d-%H%M%S")))
    for p in out:
        q = bak / p.relative_to(addons)
        q.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p, q)
    for p, b in out.items():
        p.write_bytes(b)
    print("escrito: %d ficheros. respaldo: %s" % (len(out), bak))


if __name__ == "__main__":
    main()
