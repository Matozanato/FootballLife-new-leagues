"""Stage FL27 Cup mode's FIFA competitions and the two-legged Superliga."""
import argparse
import re
import struct
from pathlib import Path

import mkleague as M
import pesdb

WORLD, FINAL, SUPER = 33790, 748, 33791
BETPLAY = 1184
IC_NAME = "Copa Intercontinental FIFA"
WORLD_NAME = "Mundial de Clubes FIFA"
GROUPS = [
    (137, 192, 9029, 5738),
    (114, 172, 1246, 4163),
    (127, 73255, 139, 191),
    (1248, 9033, 102, 5741),
    (138, 147, 1778, 119),
    (1249, 126, 69710, 77335),
    (173, 9030, 66871, 120),
    (109, 1489, 77557, 1586),
]
FIELDS = {
    1: (77109, 73255, 1349, 1248, 1265, 114),   # CAF, OFC, AFC, CONMEBOL, CONCACAF, UEFA
    3161: tuple(team for group in GROUPS for team in group),
    BETPLAY: (2285, 2657),
    2361: (1349, 73255),
    2418: (77109, 1349),
    2419: (1248, 1265),
    2420: (77109, 1248),
    2421: (1248, 114),
}
CIDS = {1: 1, 3161: 3161, BETPLAY: BETPLAY, 2361: 6, 2418: 7, 2419: 48, 2420: 53, 2421: 54}
REGS = {1: 1, 3161: WORLD, BETPLAY: SUPER, 2361: 2361, 2418: 2418, 2419: 2419, 2420: 2420, 2421: 2421}


def rows(raw, size):
    if len(raw) % size:
        raise ValueError("partial pesdb record")
    return [bytearray(raw[i:i + size]) for i in range(0, len(raw), size)]


def rid(r):
    return int.from_bytes(r[2:4], "little")


def rename(r, name):
    M.put_names(r, 0, name, skip=(9,))


def ic_index(game, out):
    sider = game / "SiderAddons"
    world = (sider / "modules/fl26world.txt").read_text(encoding="utf8")
    line = next(line for line in world.splitlines() if line.startswith("confed "))
    conf = {int(f): int(c) for f, c in re.findall(r"(\d+):(\d+)", line)}
    path = sider / "livecpk/_FL26Fusion/common/etc/pesdb/Team.bin"
    teams = pesdb.team_rows(pesdb.wesys_unpack(path.read_bytes()))
    index = {}
    for team, row in teams.items():
        raw = row["raw"]
        if not 0 < team < 0x3ffff or raw[0x53] & 0x80:
            continue
        country = (int.from_bytes(raw[0x46:0x48], "little") >> 2) & 511
        if conf.get(country) in range(2, 8):
            index[team] = conf[country]
    if [index.get(team) for team in FIELDS[1]] != [5, 7, 3, 4, 6, 2]:
        raise ValueError("Intercontinental seed confederations disagree with Team.bin")
    out.mkdir(parents=True, exist_ok=True)
    (out / "fl26icclubs.txt").write_text(
        "".join(f"{team} {code}\n" for team, code in sorted(index.items())), encoding="ascii"
    )
    print(f"Intercontinental: {len(index)} clubs indexed")


def build(game, out):
    M.CID_WIDE = True
    M.CID_LIMIT = 65536
    sider = game / "SiderAddons"
    db = sider / "livecpk/_FL26Fusion/common/etc/pesdb"
    mods = sider / "modules"
    out.mkdir(parents=True, exist_ok=True)
    packed = {}

    def read(name):
        packed[name] = (db / (name + ".bin")).read_bytes()
        return rows(pesdb.wesys_unpack(packed[name]), pesdb.REC[name])

    comps, regs, entries = map(read, ("Competition", "CompetitionRegulation", "CompetitionEntry"))
    teams = {int.from_bytes(t[8:12], "little") for t in read("Team")}
    comp = {M.comp_cid(c): c for c in comps}
    reg = {rid(r): r for r in regs}
    if any(key not in comp for key in CIDS.values() if key != BETPLAY):
        raise ValueError("missing competition")
    if BETPLAY in comp or any(M.reg_cid(r) == BETPLAY for r in regs):
        raise ValueError("reserved Superliga competition already occupied")
    if M.reg_cid(reg[FINAL]) != 3161 or M.reg_cid(reg[1]) != 1 or M.reg_cid(reg[131]) != 124:
        raise ValueError("unexpected FIFA or Colombia database")
    for key in [SUPER] + [WORLD + 1024 * g for g in range(9)]:
        if key in reg:
            raise ValueError(f"occupied regulation {key}")
    bet = bytearray(comp[124])
    M.set_comp_cid(bet, BETPLAY)
    M.put(bet, 8, "FL_SUPERLIGA_BETPLAY", 28)
    comps.append(bet)
    supercup = bytearray(reg[7])
    M.set_reg_cid(supercup, BETPLAY)
    struct.pack_into("<H", supercup, 2, SUPER)
    flags = int.from_bytes(supercup[16:20], "little")
    struct.pack_into("<I", supercup, 16, (flags & ~((7 << 9) | (1 << 29))) | (2 << 9))
    rename(supercup, "Superliga BetPlay")
    M.put(supercup, M.name_at(9), "FL_SUPERLIGA_BETPLAY", M.NAME_SLOT)
    regs.append(supercup)
    rename(reg[1076], "Superliga BetPlay Sub-17")
    rename(reg[1116], "Superliga BetPlay Sub-20")
    M.put(comp[1], 8, "FIFA_INTERCONTINENTAL", 28)
    M.put(reg[1], M.name_at(9), "FIFA_INTERCONTINENTAL", M.NAME_SLOT)
    rename(reg[1], IC_NAME)
    reg[1][11] = (reg[1][11] & 0xc0) | 6
    rename(reg[2421], "Final Intercontinental FIFA")
    old = reg[FINAL]
    master = bytearray(old)
    struct.pack_into("<H", master, 2, WORLD)
    flags = int.from_bytes(master[16:20], "little")
    struct.pack_into("<I", master, 16, (flags & ~((7 << 12) | 31)) | (1 << 12) | 8)
    master[11] = (master[11] & 0xc0) | 32
    rename(master, WORLD_NAME)
    new = [master]
    for g in range(8):
        group = bytearray(master)
        struct.pack_into("<H", group, 2, WORLD + 1024 * (g + 1))
        struct.pack_into("<H", group, 6, WORLD)
        group[10] = g
        new.append(group)
    knockout = bytearray(reg[42])
    struct.pack_into("<H", knockout, 2, FINAL)
    M.set_reg_cid(knockout, 3161)
    knockout[15] = (knockout[15] & 0xc0) | (old[15] & 63)
    rename(knockout, WORLD_NAME)
    M.put(knockout, M.name_at(9), "FIFA_CLUB_WORLD_CUP", M.NAME_SLOT)
    idx = regs.index(old)
    regs[idx:idx + 1] = new + [knockout]
    ids = {int.from_bytes(row[4:8], "little") for row in entries}
    eid = max(ids)
    for key, field in FIELDS.items():
        cid = CIDS[key]
        if len(set(field)) != len(field) or not set(field) <= teams:
            raise ValueError(f"invalid field for {cid}")
        if any(M.ent_cid(row) == cid for row in entries):
            raise ValueError(f"unexpected entries for {cid}")
        for pos, team in enumerate(field, 1):
            eid += 1
            row = bytearray(struct.pack("<IIBBBB", team, eid, 0, pos, 0, 0))
            M.set_ent_cid(row, cid)
            entries.append(row)
    if len(entries) > 32000 or len(regs) > 5200:
        raise ValueError("installed limits exceeded")
    for name, records in (("Competition", comps), ("CompetitionEntry", entries), ("CompetitionRegulation", regs)):
        raw = b"".join(records)
        blob = pesdb.wesys_pack(raw, packed[name][:3])
        if pesdb.wesys_unpack(blob) != raw:
            raise ValueError(name)
        (out / (name + ".bin")).write_bytes(blob)

    def lines(name):
        return (mods / (name + ".txt")).read_text(encoding="utf-8").splitlines()

    def save(name, text):
        (out / (name + ".txt")).write_text("\n".join(text) + "\n", encoding="utf-8", newline="\n")

    catalog = lines("fl26cups")
    top = [f"cup 3161 {WORLD} name={WORLD_NAME}", f"cup 1 1 name={IC_NAME}"]
    rest = []
    for line in catalog:
        if line.startswith(("cup 3161 ", "cup 1 ")):
            continue
        if line.startswith("cup 124 "):
            line = f"cup {BETPLAY} {SUPER} name=Superliga BetPlay"
        if line.startswith("cup 1060 "):
            line = "cup 1060 1076 name=Superliga BetPlay Sub-17"
        if line.startswith("cup 1400 "):
            line = "cup 1400 1116 name=Superliga BetPlay Sub-20"
        if line.startswith("cup 54 "):
            line = "cup 54 2421 name=Final Intercontinental FIFA"
        rest.append(line)
    save("fl26cups", top + rest)
    mode = lines("fl26cupmode")
    mode[mode.index("cup 748 3161 9 10 8 3161")] = f"cup {WORLD} {FINAL} 9 10 8 3161"
    mode[mode.index("cup 131 131 46 46 0 124")] = f"cup {SUPER} {SUPER} 7 7 0 {BETPLAY}"
    save("fl26cupmode", mode)
    conf = lines("fl26cupconf")
    slots = next(line.split()[2] for line in conf if line.startswith("124 "))
    conf = [line for line in conf if not line.startswith(("1 ", "124 "))]
    conf.append("1 1 " + next(line.split()[2] for line in conf if line.startswith("3161 ")))
    conf.append(f"{BETPLAY} 1 {slots}")
    save("fl26cupconf", conf)
    nations = lines("fl26cupnations")
    for key, field in FIELDS.items():
        nations.append(f"nations {REGS[key]} " + " ".join(map(str, field)))
    save("fl26cupnations", nations)
    world = lines("fl26world")
    idx = next(i for i, line in enumerate(world) if line.startswith("ccup 748 ko=3161 groups=8 "))
    world[idx] = world[idx].split(" name=")[0].replace("ccup 748 ko=3161", f"ccup {WORLD} ko={FINAL}") + (
        f" gdays=153,157,161 days=165,169,173,177 fill=145 national=1 name={WORLD_NAME}"
    )
    world.insert(idx + 1, f"ccup {SUPER} ko={SUPER} groups=0 entry=160:0,161:0 first=2285,2657 "
                          "fill=10 national=1 kolike=7 days=16,22 name=Superliga BetPlay")
    for j, line in enumerate(world):
        for reg_id, day in zip((2361, 2418, 2419, 2420, 2421), (329, 337, 337, 345, 353)):
            if line.startswith(f"ccup {reg_id} ko={reg_id} "):
                prefix, name = line.split(" name=", 1)
                if reg_id == 2421:
                    name = "Final Intercontinental FIFA"
                world[j] = prefix.split(" days=")[0] + f" kolike=7 days={day} name={name}"
    save("fl26world", world)
    ic_index(game, out)
    print(f"{len(comps)} competitions, {len(regs)} regulations, {len(entries)} entries")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--ic-only", action="store_true")
    args = parser.parse_args()
    (ic_index if args.ic_only else build)(args.game, args.out)
