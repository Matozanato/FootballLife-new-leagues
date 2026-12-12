import argparse
import re
import struct
from pathlib import Path

import mkleague as M
from fl27_conmebol_regional import one, sections
from fl27_cupmode_big import PESDB, comp_clubs, pesdb, reg_cids

D = list(range(1551, 1567))
SECOND, QA, QB, FINAL, KO = 1352, 1361, 1362, 1363, 1365
NEW = [(SECOND, 1185, "Grupo B"), (QA, 1186, "Quadrangular A"), (QB, 1187, "Quadrangular B"),
       (FINAL, 1188, "Final Série C"), (KO, 1189, "Mata-mata Série D")]


def numbers(values):
    return " ".join(map(str, values))


def tables(db, out):
    M.CID_WIDE = True
    names = ["Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"]
    comp, regs, ent = [bytearray(pesdb.wesys_unpack((db / name).read_bytes())) for name in names]
    cids = reg_cids(regs)
    clubs = comp_clubs(ent)
    co = {M.comp_cid(comp, i): i for i in range(0, len(comp), M.COMP)}
    ro = {struct.unpack_from("<H", regs, i+2)[0]: i for i in range(0, len(regs), M.REG)}
    if len(regs)//M.REG+5 > 5200 or len(comp)//M.COMP+5 > 4096:
        raise ValueError("Competition limits")
    field = {r: clubs[cids[r]] for r in [29, 163, 1346, *D]}
    occupied = {team for teams in field.values() for team in teams}
    if len(occupied) != 156 or len(field[1346]) != 20 or any(len(field[r]) != 6 for r in D):
        raise ValueError("Not the Fusion 20/20/20/96 format")
    states = [clubs[cids[r]] for r in range(1567, 1594)]
    candidates = list(dict.fromkeys(team for row in zip(*states) for team in row if team not in occupied))
    if len(candidates) < 19:
        raise ValueError("Insufficient reserves")
    field[1346] += candidates[:4]
    field[SECOND], field[QA], field[QB] = candidates[4:11], candidates[11:15], candidates[15:19]
    pool = candidates[4:11]
    rowid = max(i for _, i, _ in struct.iter_unpack("<III", ent))
    regs[ro[1346]+M.R_TEAMS] = 24
    for rid, cid, label in NEW:
        if rid in ro or cid in co or cid in clubs or cid in cids.values():
            raise ValueError(f"Occupied {rid}/{cid}")
        template = 1552 if rid in field else 662
        pos = co[cids[template]]
        row = comp[pos:pos+M.COMP]
        row[M.CID_OFF], row[M.CID_HI] = cid & 255, cid >> 8
        row[M.REGION_OFF] = 16
        row[M.FLAG_OFF] = (row[M.FLAG_OFF] & ~7) | (comp[co[cids[1346]]+M.FLAG_OFF] & 7)
        M.put(row, M.CODE_OFF, f"BR27_{rid}", M.COMP-M.CODE_OFF)
        comp += row
        row = regs[ro[template]:ro[template]+M.REG]
        struct.pack_into("<HHH", row, 0, 0, rid, 0)
        if rid in field:
            row[M.R_TEAMS] = len(field[rid])
        M.put_names(row, 0, label)
        row[M.R_CID], row[M.R_CID_HI] = cid & 255, cid >> 8
        regs += row
        cids[rid] = cid
    for reg in (1346, SECOND, QA, QB):
        cid = cids[reg]
        for pos, team in enumerate(field[reg], 1):
            if reg == 1346 and pos <= 20:
                continue
            rowid += 1
            ent += struct.pack("<III", team, rowid, (cid & 255) | (pos << 8) | ((cid >> 8) << 24))
    assigned = comp_clubs(ent)
    if reg_cids(regs) != cids or any(assigned[cids[r]] != teams for r, teams in field.items()):
        raise ValueError("Round-trip failed")
    out.mkdir(parents=True, exist_ok=True)
    for name, raw in zip(names, (comp, regs, ent)):
        (out/name).write_bytes(pesdb.wesys_pack(bytes(raw)))
    print("Brazil", len(regs)//M.REG, len(comp)//M.COMP, len(ent)//M.ENT, "reserves", pool)
    return field, pool


def world(path, field, pool):
    raw = path.read_bytes()
    lines = raw.decode("utf8").splitlines()
    blocks = sections(lines)
    groups, homes, maps = blocks[:3]
    br = [163, 1346, SECOND, *D]
    if set(br) & {g[0] for g in groups}:
        raise ValueError("Already configured")
    groups.extend([[163, 10, 20, 0, 4, 255], [1346, 11, 14, 255, 3, 1050], [SECOND, 11, 14, 255, 3, 123]])
    for i, reg in enumerate(D):
        line = one(lines, f"league {reg} ")
        slot = int(re.search(r"slot=(\d+)", line)[1])
        groups.append([reg, 12, 6, 255, 0, slot])
        homes.extend([[t, reg] for t in field[reg]])
        maps.append([reg, 1346 if i < 8 else SECOND, 163])
        lines[lines.index(line)] = line.replace("promote=1 ", "promote=0 ")
        if i:
            lines.append(f"lphase 1551 {reg} 3")
        lines.append(f"lpname {reg} Grupo A{i+1}")
    for key, suffix in (("rcountry", numbers(v for r in br for v in (r, 146))),
                        ("rflags", f"163 4 1346 1 {SECOND} 3"), ("rdown", "1346 2026 2"),
                        ("rshape", f"1346 2027 14 2 {SECOND} 2027 14 2")):
        old = one(lines, "jline fl26_join_" + key + " ")
        lines[lines.index(old)] = old.rstrip() + " " + suffix
    old = one(lines, "jline fl26_join_regional ")
    lines[lines.index(old)] = "jline fl26_join_regional " + " ".join(
        f"{len(block)} " + numbers(v for row in block for v in row) for block in blocks)
    old = one(lines, "league 1346 ")
    lines[lines.index(old)] = old.replace("promote=4 demote=6 clubs=20", "promote=0 demote=0 clubs=24")
    lines.remove(one(lines, "gset 31 "))
    for reg in (1346, *D):
        old = one(lines, f"rcal {reg} ")
        lines[lines.index(old)] = "rcal 1346 93 247 169 190 96 4" if reg == 1346 else f"rcal {reg} 94 164 0 0 96 4"
    for rid, cid, label in NEW[:3]:
        lines.append(f"league {rid} cid={cid} region=16 country=146 conf=4 slot=123 tier=3 promote=0 demote=0 clubs={len(field[rid])} legs=2 name=Brasileirao Serie C {label}")
        lines.append(f"rcal {rid} " + ("93 247 169 190 96 4" if rid == SECOND else "254 289 0 0 32 32"))
        lines.extend([f"lphase 1346 {rid} {3 if rid == SECOND else 2}", f"lpname {rid} {label}", f"lpname {32768+rid} {label}"])
    lines += [f"lphase 1346 {FINAL} 1", f"lphase 1551 {KO} 1", f"lpname {FINAL} Final", f"lpname {KO} Eliminatorias",
              f"lpname {49152+8*FINAL} Final", f"jline fl26_join_rpool 0 146 12 {numbers(pool)}",
              f"jline fl26_join_rlate {QA} 4 {numbers(field[QA])} {QB} 4 {numbers(field[QB])}",
              f"xline fl26_swiss_sdko {KO} 16 {numbers(D)} 165 180 194 208 222 222 236 169 176 183 190 197 204 211 218 225 232 225 232 239 246",
              f"xline fl26_swiss_cquad {QA} {FINAL} 2 1346 {SECOND} 251 256 263 270 277 284 291 298 305",
              f"xline fl26_swiss_cqleague {QA} {QB}", f"xline fl26_swiss_rshape 1346 2027 14 2 {SECOND} 2027 14 2"]
    for i, title in enumerate(["Segunda fase", "Dieciseisavos", "Octavos", "Cuartos", "Repechaje", "Semifinales", "Final"]):
        lines.append(f"lpname {49152+8*KO+i} {title}")
    for key in ("rlate", "rsleep", "rlast", "rinvite", "rzones"):
        prefix = f"jline fl26_join_{key} "
        rows = [l for l in lines if l.startswith(prefix)]
        if len(rows) < 2:
            continue
        values = [l.split()[2:] for l in rows]
        if key == "rzones":
            values = [[str(sum(int(v[0]) for v in values))]] + [v[1:] for v in values]
        lines = [l for l in lines if not l.startswith(prefix)]
        lines.append(prefix + numbers(x for v in values for x in v))
    print(path, list(map(len, sections(lines))))
    sep = "\r\n" if b"\r\n" in raw else "\n"
    return (sep.join(lines) + sep).encode("utf8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("game", "stage"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    field, pool = tables(args.game / PESDB, args.stage / "pesdb")
    for name in ("fusion", "modules"):
        path = args.stage / name / "fl26world.txt"
        path.write_bytes(world(path, field, pool))