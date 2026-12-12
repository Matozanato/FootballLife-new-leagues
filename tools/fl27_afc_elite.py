"""Restore native AFC clubs, seed cid 8 from domestic leagues and merge CupSelect entries."""

import argparse
import re
import shutil
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

import mkleague as M
import pesdb
from fl27_juveniles_aclelite import ACL_EAST, ACL_NAME, ACL_WEST, league_phase

COPIES = {
    81629: 67114,
    81632: 71574,
    81633: 70481,
    81634: 67112,
    81635: 70487,
    81636: 66877,
    81637: 68138,
    81638: 69706,
    81639: 71576,
    81640: 70490,
    81641: 69707,
    81646: 70484,
    81647: 71577,
    81649: 67024,
    81650: 66882,
    81651: 69709,
    81652: 71448,
    81653: 71450,
    81654: 65815,
    81655: 69710,
    81656: 71134,
    81657: 69651,
    81658: 71135,
    81659: 70477,
    81660: 70930,
    81661: 67029,
    81662: 70937,
    81663: 66871,
    81664: 71212,
    81665: 69714,
    81666: 66895,
    81667: 71580,
}
LEAGUES = dict(
    KSA=139,
    UAE=790,
    QAT=781,
    IRN=531,
    UZB=791,
    IRQ=770,
    JPN=41,
    KOR=782,
    THA=788,
    CHN=125,
    AUS=522,
    MAS=778,
    VIE=793,
)


def require(ok, message):
    if not ok:
        raise ValueError(message)


def qualify(tables, opening=False):
    zones = []
    for zone in (ACL_WEST, ACL_EAST):
        used = Counter()
        clubs = []
        for country, seed in zone:
            table = tables[LEAGUES[country]]
            club = seed if opening else table[used[country]]
            require(club in table, f"{country}: missing {club}")
            clubs.append((country, club))
            used[country] += 1
        zones.append(clubs)
    require(len({t for zone in zones for _, t in zone}) == 32, "duplicate entrant")
    return zones


def migrate(raw, leagues):
    rows = pesdb.entry_rows(raw)
    pool = [r for r in rows if r["comp"] == 8]
    require(
        {r["slot"] for r in pool} == set(range(1, 33)) and len(pool) == 32, "AFC slots"
    )
    require({r["team"] for r in pool} == set(COPIES.values()), "unexpected AFC pool")
    tables = defaultdict(list)
    moved = Counter()
    for i, row in enumerate(rows):
        cid, team = row["comp"], row["team"]
        if cid == 8:
            continue
        if team in COPIES:
            moved[team] += cid in leagues
            team = COPIES[team]
            raw[i * 12 : i * 12 + 4] = team.to_bytes(4, "little")
        tables[cid].append(team)
    require(
        set(moved) == set(COPIES) and all(n == 1 for n in moved.values()),
        "domestic memberships",
    )
    for cid, teams in tables.items():
        if set(teams) & set(COPIES.values()):
            require(len(teams) == len(set(teams)), f"duplicate in {cid}")
    zones = qualify(tables, True)
    field = [t for zone in zones for _, t in zone]
    for i, row in enumerate(rows):
        if row["comp"] == 8:
            raw[i * 12 : i * 12 + 4] = field[row["slot"] - 1].to_bytes(4, "little")
    for draw in (zones, qualify(tables)):
        for seed, zone in enumerate(draw, 1):
            games = [pair for day in league_phase(zone, seed) for pair in day]
            require(len(set(map(frozenset, games))) == 64, "repeated fixture")
            countries = {t: c for c, t in zone}
            require(
                all(countries[a] != countries[b] for a, b in games), "association clash"
            )
            for side in (0, 1):
                require(
                    Counter(p[side] for p in games) == Counter({t: 4 for _, t in zone}),
                    "home/away",
                )
    print(
        "32 native clubs;",
        len({c for c in leagues if set(tables[c]) & set(COPIES.values())}),
        "domestic leagues; 2 x 64 fixtures validated",
    )


    replacements = {LEAGUES[c]: i for i, (c, _) in enumerate(ACL_WEST + ACL_EAST)}
    return "".join(f"acle {club} {slot}\n" for cid, slot in replacements.items() for club in tables[cid])


def catalog(name, text):
    lines = text.splitlines(keepends=True)
    key = None
    if name == "fl26cups":
        drop = r"cup (4075|4076) "
        key, replacement = "cup 8 ", "cup 8 2063 name=" + ACL_NAME
    elif name == "fl26cupfolders":
        drop = r"folder [^|]+\|[^|]+\|[^|]+\|[^|]+\|(4075|4076)\|"
        key = "folder Clubes|AFC|Mayores|Copa|8|"
        replacement = key + "2063|" + ACL_NAME
    elif name == "fl26cupmode":
        drop = r"cup (271 271 46 46 0 4075|270 270 46 46 0 4076)\s*$"
    else:
        drop = r"(4075|4076) "
    kept = [line for line in lines if not re.match(drop, line)]
    require(len(kept) == len(lines) - 2, name)
    if key:
        require(sum(line.startswith(key) for line in kept) == 1, name)
        kept = [
            replacement + line[len(line.rstrip("\r\n")) :]
            if line.startswith(key)
            else line
            for line in kept
        ]
    if name == "fl26cupconf":
        require(
            not any(line.startswith("8 ") for line in kept), "cid 8 already filtered"
        )
        kept.append("\n# fl27-acle-slot70-off\n8 3\n")
    if name == "fl26cupmode":
        kept.append("\ncup 15 16 15 16 2 8\n")
    return "".join(kept)


def access(text):
    regs = {139: 162, 41: 52, 125: 120}
    for reg, cid in re.findall(r"^league (\d+) cid=(\d+) ", text, re.M):
        regs[int(cid)] = int(reg)
    ranks = Counter()
    lines = []
    for country, _ in ACL_WEST + ACL_EAST:
        reg = regs[LEAGUES[country]]
        ranks[reg] += 1
        lines.append(f"uefa {reg} {ranks[reg]} 5 0")
    pattern = r"^uefa \d+ \d+ 5 \d+\r?\n"
    require(len(re.findall(pattern, text, re.M)) == 22, "AFC access")
    newline = "\r\n" if "\r\n" in text else "\n"
    first = re.search(pattern, text, re.M).start()
    return text[:first] + newline.join(lines) + newline + re.sub(pattern, "", text[first:], flags=re.M)


def plan(root, dll):
    M.CID_WIDE = True
    mods = root.parent.parent / "modules"
    db = root / "common/etc/pesdb"
    changes = {}
    for folder in (root, mods):
        path = folder / "fl26world.txt"
        text = path.read_bytes().decode("utf8")
        leagues = {int(x) for x in re.findall(r"^league \d+ cid=(\d+) ", text, re.M)}
        require(not re.search(r"^league .* slot=70 ", text, re.M), "slot 70 occupied")
        text = access(text)
        pat = r"\b(" + "|".join(map(str, COPIES)) + r")\b"
        changes[path] = re.sub(
            r"^fans .*",
            lambda line: re.sub(pat, lambda m: str(COPIES[int(m[0])]), line[0]),
            text,
            flags=re.M,
        ).encode()
    for name in ("CompetitionEntry", "CompetitionRegulation"):
        path = db / (name + ".bin")
        packed = path.read_bytes()
        raw = bytearray(pesdb.wesys_unpack(packed))
        if name == "CompetitionEntry":
            replacements = migrate(raw, leagues)
        else:
            offsets = [i for i in range(0, len(raw), M.REG) if M.reg_cid(raw, i) == 8]
            require(len(offsets) == 10, "AFC regulations")
            for i in offsets:
                M.put_names(raw, i, ACL_NAME)
                rid = int.from_bytes(raw[i+2:i+4], "little")
                if rid in (15, 1039, 2063):
                    raw[i+16] = (raw[i+16] & 0xe0) | 2
                    raw[i+17] = (raw[i+17] & 15) | 16
                    if rid != 15:
                        raw[i+11] = (raw[i+11] & 192) | 16
                elif rid == 16:
                    raw[i+17] &= ~14
        changes[path] = pesdb.wesys_pack(bytes(raw), packed[:3])
    for name in ("fl26cups", "fl26cupfolders", "fl26cupmode", "fl26cupconf"):
        path = mods / (name + ".txt")
        changes[path] = catalog(name, path.read_bytes().decode("utf8")).encode()
    path = mods / "fl26cupnations.txt"
    nations = path.read_bytes()
    require(not re.search(rb"^nations 15 ", nations, re.M), "duplicate AFC seeds")
    field = " ".join(str(t) for _, t in ACL_WEST + ACL_EAST)
    changes[path] = nations + f"\nnations 15 {field}\n{replacements}".encode()
    changes[mods / "fl26cupmode.dll"] = dll.with_name("fl26cupmode.dll").read_bytes()
    data = dll.read_bytes()
    require(data.startswith(b"MZ") and b"fl26_confgroups" in data, "DLL")
    changes[mods / "fl26confgroups.dll"] = data
    swiss = dll.with_name("fl26swiss.dll").read_bytes()
    require(b"ACLE:" in swiss, "Swiss DLL")
    changes[mods / "fl26swiss.dll"] = swiss
    return changes


def install(changes, backup):
    backup.mkdir(parents=True, exist_ok=False)
    saved = {}
    for path in changes:
        saved[path] = backup / (path.parent.name + "-" + path.name)
        shutil.copy2(path, saved[path])
    print("Backup:", backup)
    done = []
    try:
        for path, data in sorted(changes.items(), key=lambda item: item[0].suffix != ".dll"):
            tmp = path.with_name(path.name + ".acle-new")
            with tmp.open("xb") as f:
                f.write(data)
            try:
                try:
                    tmp.replace(path)
                except PermissionError:
                    if path.suffix != ".dll":
                        raise
                    old = path.with_name(path.name + "." + backup.name + ".old")
                    path.rename(old)
                    try:
                        tmp.rename(path)
                    except Exception:
                        old.rename(path)
                        raise
            finally:
                tmp.unlink(missing_ok=True)
            done.append(path)
            require(path.read_bytes() == data, str(path))
    except Exception:
        for path in reversed(done):
            shutil.copy2(saved[path], path)
        raise


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--dll", required=True, type=Path)
    parser.add_argument("--backup", type=Path, default=Path("D:/FL27-backups"))
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()
    changes = plan(args.root, args.dll)
    if args.apply:
        install(changes, args.backup / datetime.now().strftime("acle-%Y%m%d-%H%M%S"))
