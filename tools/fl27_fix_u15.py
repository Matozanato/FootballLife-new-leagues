"""Generate a private Fusion U15 patch from the 12 December snapshot."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import mkleague as mk
import pesdb
from fl27_festival import BLOCKS, LETTERS

FUSION = Path("livecpk/_FL26Fusion")
TABLE = FUSION / "common/etc/pesdb/CompetitionRegulation.bin"
WORLDS = (Path("modules/fl26world.txt"), FUSION / "fl26world.txt")
CATALOG = (Path("modules/fl26cups.txt"), Path("modules/fl26cupfolders.txt"))
SOURCE = (10111, 10112, 10116, 10117, 10118)
MASTERS = range(3831, 3836)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def word(row, offset):
    return int.from_bytes(row[offset:offset+2], "little")


def groups():
    for i, labels in enumerate(BLOCKS):
        for j, label in enumerate(labels):
            step = 1024 * (j + 1)
            yield label, SOURCE[i] + step, MASTERS[i] + step, MASTERS[i], j, 5 if i == 4 else 6


def patch_table(blob):
    raw = pesdb.wesys_unpack(blob)
    rows = [bytearray(row) for row in pesdb.rows(raw, mk.REG)]
    require(len(rows) == 4700, "Expected the Fusion 4700-row table")
    used = {word(row, 2) for row in rows}
    targets = set(MASTERS) | {rid for _, _, rid, *_ in groups()}
    require(len(targets) == 37 and not targets & used, "Regulation collision")
    masters = {}
    for i, master in enumerate(MASTERS):
        matches = [r for r in rows if word(r, 2) == 759+i]
        require(len(matches) == 1 and mk.reg_cid(matches[0]) == 3172+i, f"master {master}")
        row = matches[0]
        require(row[16] & 31 == len(BLOCKS[i]), "Incorrect group count")
        row[2:4] = master.to_bytes(2, "little")
        masters[master] = row
    for label, _, rid, master, index, size in groups():
        row = masters[master].copy()
        row[2:4] = rid.to_bytes(2, "little")
        row[6:8] = master.to_bytes(2, "little")
        row[10] = index
        row[11] = (row[11] & 192) | size
        for slot in range(mk.NAME_SLOTS):
            mk.put(row, mk.name_at(slot), f"Mundial Sub-15 - Grupo {label}", 80)
        require(mk.reg_cid(row) == mk.reg_cid(masters[master]), label)
        rows.append(row)
    return pesdb.wesys_pack(b"".join(rows), blob[:3])


def patch_world(text):
    by_source = {old: rid for _, old, rid, *_ in groups()}
    labels = {label: rid for label, _, rid, *_ in groups()}
    found, clubs = set(), []
    lines = text.splitlines(keepends=True)
    for pos, line in enumerate(lines):
        if not line.startswith("ccup ") or "Mundial Sub-15" not in line:
            continue
        reg = int(line.split()[1])
        if not 759 <= reg <= 769:
            continue
        require(reg not in found, "Repeated block")
        found.add(reg)
        if reg < 764:
            master = MASTERS[reg-759]
            require(line.startswith(f"ccup {reg} ko=0 "), reg)
            line = line.replace(f"ccup {reg} ko=0 ", f"ccup {master} ko={master} ")
            ids = list(map(int, re.search(r" clubs=([\d,]+)", line)[1].split(",")))
            require(len(ids) == len(BLOCKS[reg-759]) * (5 if reg == 763 else 6), reg)
            if reg == 760:
                require(ids[9] == 82403, "Unexpected K4")
                ids[9] = 82019
            if reg == 761:
                require(ids[29] == 82403, "Unexpected W6")
            clubs.extend(ids)
            line = re.sub(r" clubs=[\d,]+", " clubs=" + ",".join(map(str, ids)), line)
        else:
            rank = reg-763
            entries = re.search(r" entry=([\d:,]+)", line)[1].split(",")
            actual = [(by_source[int(r)], int(k)) for r, k in (e.split(":") for e in entries)]
            expected = [(labels[x], rank) for x in LETTERS if rank < 6 or x not in ("I", "V", "AA")]
            require(actual == expected, f"Unexpected category {rank}")
            require(f"ko={reg+2413} " in line, reg)
            line = line.replace(f"ko={reg+2413} ", f"ko={reg} ")
            line = re.sub(r" entry=[\d:,]+", " entry=" + ",".join(f"{r}:{k}" for r, k in actual), line)
        lines[pos] = line
    require(len(found) == 11 and len(set(clubs)) == len(clubs) == 189, "Incomplete field")
    return "".join(lines)


def patch_catalog(text):
    for i, master in enumerate(MASTERS):
        pattern = rf"({3172+i}([ |])){759+i}(?=[ |]Mundial Sub-15| name=Mundial Sub-15)"
        text, count = re.subn(pattern, lambda m: m[1]+str(master), text)
        require(count == 1, f"Catalog {master}")
    return text


def build(sider, output):
    require(output.resolve() != sider.resolve(), "Use a separate staging directory")
    files = {}
    for path in (*WORLDS, *CATALOG, TABLE):
        before = (sider/path).read_bytes()
        if path == TABLE:
            after = patch_table(before)
        else:
            transform = patch_world if path in WORLDS else patch_catalog
            after = transform(before.decode("utf8")).encode("utf8")
        files[path] = after
    for path, data in files.items():
        (output/path).parent.mkdir(parents=True, exist_ok=True)
        (output/path).write_bytes(data)
    hashes = {p.as_posix(): hashlib.sha256(data).hexdigest() for p, data in files.items()}
    print(json.dumps(hashes, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("sider", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    build(args.sider, args.output)