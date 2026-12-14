"""Build the single CupSelect entry from the repaired Fusion group tables."""
import argparse
import re
from pathlib import Path

import mkleague
import pesdb
from fl27_fix_u15 import CATALOG, FUSION, MASTERS, TABLE, WORLDS, groups, require, word


def session_table(blob):
    rows = [bytearray(r) for r in pesdb.rows(pesdb.wesys_unpack(blob), mkleague.REG)]
    parents = {master: 0 for master in MASTERS}
    parents.update({rid: master for _, _, rid, master, *_ in groups()})
    found = set()
    for row in rows:
        reg = word(row, 2)
        cid = mkleague.reg_cid(row)
        if reg not in parents:
            require(cid != 3172, f"Foreign phase in U15: {reg}")
            continue
        master = parents[reg] or reg
        require(reg not in found and word(row, 6) == parents[reg], reg)
        require(cid in (3172, 3172 + master - 3831), f"Incorrect competition: {reg}")
        row[mkleague.R_CID] = 3172 & 255
        found.add(reg)
    require(found == set(parents), "Missing U15 session phases")
    return pesdb.wesys_pack(b"".join(rows), blob[:3])

def build(sider, stage):
    world = (sider / WORLDS[0]).read_text(encoding="utf8")
    db = sider / FUSION / "common/etc/pesdb"
    slots = {int(c): int(s) for c, s in re.findall(
        r"^league \d+ cid=(\d+) .*?slot=(\d+) .*?name=[^\n]*Sub-15$", world, re.M)}
    entries = pesdb.load("CompetitionEntry", db)
    by_team = {int.from_bytes(row[:4], "little"): slots[mkleague.ent_cid(row)]
               for row in pesdb.rows(entries, 12) if mkleague.ent_cid(row) in slots}
    teams = pesdb.team_rows(pesdb.load("Team", db))
    pools = []
    for reg, n in zip(MASTERS, (48, 48, 48, 30, 15)):
        match = re.search(rf"^ccup {reg} ko={reg} .*? clubs=([\d,]+) ", world, re.M)
        require(match, reg)
        pool = list(map(int, match[1].split(",")))
        require(len(pool) == n, reg)
        pools.append(pool)
    field = sum(pools, [])
    require(len({by_team[t] for t in field}) == 189, "Invalid U15 select slots")
    internal = {int(line.split()[1]) for line in world.splitlines()
                if line.startswith("ccup ") and "Mundial Sub-15" in line}
    require(len(internal) == 101, "Unexpected U15 program")
    (stage / TABLE).parent.mkdir(parents=True, exist_ok=True)
    (stage / TABLE).write_bytes(session_table((sider / TABLE).read_bytes()))
    files = {}
    for path in CATALOG:
        rows = (sider / path).read_text(encoding="utf8").splitlines()
        result = []
        for row in rows:
            if "Mundial Sub-15" not in row:
                result.append(row)
            elif re.search(r"3172[| ]3831[| ]", row):
                result.append(row.split("Mundial Sub-15")[0] + "Mundial Sub-15")
        require(sum("Mundial Sub-15" in x for x in result) == 1, path)
        files[path] = result
    for name, pattern, extra in (
        ("fl26cupmode", r"cup (\d+) ", [
            f"cup {reg} {764+i} 9 10 {count} {3172+i}"
            for i, (reg, count) in enumerate(zip(MASTERS, (8, 8, 8, 5, 3)))] + [
            f"cup {reg} {reg} 46 46 0 {reg+2413}"
            for reg in sorted(internal - set(MASTERS)) if reg >= 769]),
        ("fl26cupnations", r"nations (\d+) ", [
            f"nations {reg} " + " ".join(map(str, pool)) for reg, pool in zip(MASTERS, pools)]),
        ("fl26cupconf", r"(\d+) ", ["3172 10 " + ",".join(str(by_team[t]) for t in field)]),
    ):
        path = Path(f"modules/{name}.txt")
        rows = (sider / path).read_text(encoding="utf8").splitlines()
        remove = {3172} if name == "fl26cupconf" else internal
        files[path] = [x for x in rows if not (m := re.match(pattern, x)) or int(m[1]) not in remove] + extra
    files[Path("modules/fl27u15.txt")] = [
        f"{tid} " + re.sub("(?i) sub-15$", "", teams[tid]["name"]) for tid in field]
    for path in WORLDS:
        rows = (sider / path).read_text(encoding="utf8").splitlines()
        for i, line in enumerate(rows):
            if line.startswith("ccup ") and "Mundial Sub-15" in line:
                reg = int(line.split()[1])
                if reg not in MASTERS:
                    rows[i] = re.sub(r" ko=\d+", f" ko={reg}", line)
        files[path] = rows
    for path, rows in files.items():
        (stage / path).parent.mkdir(exist_ok=True, parents=True)
        (stage / path).write_text("\n".join(rows)+"\n", encoding="utf8", newline="\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("sider", type=Path)
    parser.add_argument("stage", type=Path)
    args = parser.parse_args()
    require(args.sider.resolve() != args.stage.resolve(), "Stage separately")
    build(args.sider, args.stage)