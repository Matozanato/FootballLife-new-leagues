import argparse
import re
import struct
from pathlib import Path

from fl27_cupmode_big import PESDB, WORLD, comp_clubs, pesdb, reg_cids


def one(lines, prefix):
    rows = [line for line in lines if line.startswith(prefix)]
    if len(rows) != 1:
        raise ValueError(f"{prefix}: expected one row, found {len(rows)}")
    return rows[0]


def sections(lines):
    data = list(map(int, one(lines, "jline fl26_join_regional ").split()[2:]))
    pos = 0
    blocks = []
    for width in (6, 2, 3, 4, 2):
        end = pos + 1 + data[pos] * width
        if end > len(data):
            raise ValueError("Incomplete regional map")
        blocks.append([data[i:i+width] for i in range(pos+1, end, width)])
        pos = end
    if pos != len(data):
        raise ValueError("Unparsed regional data")
    return blocks


def regional(lines, donor, db):
    groups, homes, maps, ties, reserves = sections(donor)
    if list(map(len, (groups, homes, maps, ties, reserves))) != [307, 2375, 125, 55, 14]:
        raise ValueError("Expected the Nissin CONMEBOL plan for Fusion")
    league = {int(row.split()[1]): {k: int(v) for k, v in re.findall(r"(\w+)=(\d+)", row)}
              for row in lines if row.startswith("league ")}
    countries = {168: 148, 30: 144, 67: 147}
    ids = {row[0] for row in groups}
    if len(ids) != len(groups):
        raise ValueError("Duplicate regulation")
    raw = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    teams = {struct.unpack_from("<I", raw, i+8)[0] for i in range(0, len(raw), 1532)}
    cids = reg_cids(pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes()))
    clubs = comp_clubs(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes()))
    origin = {}
    for group in groups:
        reg = group[0]
        if reg not in countries:
            info = league[reg]
            if info["cid"] != cids[reg] or info["clubs"] != len(clubs[cids[reg]]):
                raise ValueError(f"League mismatch: {reg}")
            countries[reg] = info["country"]
            group[5] = info["slot"]
        for team in clubs[cids[reg]]:
            if origin.setdefault(team, countries[reg]) != countries[reg]:
                raise ValueError(f"Multiple countries: {team}")
    if len({t for t, _ in homes}) != len(homes):
        raise ValueError("Duplicate home")
    for team, reg in homes:
        if team not in teams or origin.get(team, countries[reg]) != countries[reg]:
            raise ValueError(f"Wrong home: {team} -> {reg}")
    for row in maps:
        if len({countries[reg] for reg in row}) != 1:
            raise ValueError(f"Cross-country mapping: {row}")
    for row in reserves:
        if not set(row) <= teams:
            raise ValueError(f"Unknown reserve: {row}")
    # The beta already moves BetPlay through fl26chain.
    keep = {reg for reg in ids if countries[reg] != 148}
    blocks = [[g for g in groups if g[0] in keep], [h for h in homes if h[1] in keep],
              [m for m in maps if set(m) <= keep], [t for t in ties if t[0] not in (537, 538)], reserves]
    for reg, *_ in blocks[3]:
        key = f"sline fl26_swiss_tcup {reg} "
        if one(lines, key) != one(donor, key):
            raise ValueError(f"Incompatible playoff: {reg}")
    data = []
    for block in blocks:
        data.append(len(block))
        for row in block:
            data.extend(row)
    flags = list(map(int, one(donor, "jline fl26_join_rflags ").split()[2:]))
    values = [f"{r} {f}" for r, f in zip(flags[::2], flags[1::2]) if r in keep]
    return ["jline fl26_join_regional " + " ".join(map(str, data)),
            "jline fl26_join_rcountry " + " ".join(f"{r} {countries[r]}" for r in sorted(keep)),
            "jline fl26_join_rflags " + " ".join(values)]


def separate_halves(lines):
    for old, new, cup, title in ((1, 11, 637, "Apertura"), (2, 12, 638, "Clausura")):
        prefix = "sline fl26_swiss_lhalf "
        one(lines, f"{prefix}{old} 429 ")
        original = f"{prefix}{old} 30 "
        target = f"{prefix}{new} 30 "
        if any(row.startswith(original) for row in lines):
            row = one(lines, original)
            lines[lines.index(row)] = row.replace(original, target, 1)
            lines[lines.index(f"lphase 30 {old} 4")] = f"lphase 30 {new} 4"
        one(lines, target)
        label = f"lpname {0xBF00 + new} {title}"
        if label not in lines:
            lines.insert(lines.index(f"lphase 30 {new} 4") + 1, label)
        row = one(lines, f"sline fl26_swiss_tcup {cup} ")
        words = row.split()
        for i, word in enumerate(words):
            if word.isdigit() and int(word) >> 8 == 0x700000 + old:
                words[i] = str(int(word) + ((new - old) << 8))
        sources = [int(w) for w in words[2:] if int(w) >> 28 == 7]
        if sorted(sources) != [(0x70000000 | new << 8 | pos) for pos in range(1, 17)]:
            raise ValueError(f"Invalid LPF playoff: {cup}")
        lines[lines.index(row)] = " ".join(words)
    ids = [row.split()[2] for row in lines if row.startswith(("sline fl26_swiss_lhalf ", "sline fl26_swiss_lzone "))]
    if len(set(ids)) != len(ids):
        raise ValueError("Duplicate half or zone")


def stage(path, donor, db):
    raw = path.read_bytes()
    lines = raw.decode("utf-8").splitlines()
    if not one(lines, "jline fl26_join_regional ").startswith("jline fl26_join_regional 884 202 "):
        raise ValueError("Not the affected Fusion world")
    for prefix in ("sline fl26_swiss_tcup 501 ", "sline fl26_swiss_tcup 505 ", "sline fl26_swiss_cat 25 "):
        old = one(lines, prefix)
        new = one(donor, prefix)
        if prefix.startswith("sline fl26_swiss_tcup"):
            fixed = [str(int(x)+(1351-966)*256) if x.isdigit() and int(x) >> 8 == 0x100000+966 else x
                     for x in old.split()]
            if fixed != new.split():
                raise ValueError(f"Unexpected change in {prefix}")
        elif old.replace(" 966 2 960 ", " 1351 2 960 ") != new:
            raise ValueError("Unexpected Paraguay category mapping")
        lines[lines.index(old)] = new
    replacements = {"lphase 966 505 1": "lphase 1351 505 1", "lphase 960 971 3": "lphase 970 971 3",
                    "lpname 960 Zona A": "lpname 970 Zona A", "jline fl26_join_rparity 1 966 2 1": "jline fl26_join_rparity 1 1351 2 1"}
    for old, new in replacements.items():
        lines[lines.index(old)] = new
    old = one(lines, "jline fl26_join_rprom2 966 ")
    lines[lines.index(old)] = one(donor, "jline fl26_join_rprom2 1351 ")
    old = one(lines, "league 960 ")
    lines[lines.index(old)] = old.replace("region=17 ", "region=95 ").replace("above=966 promote=2", "above=1351 promote=0").replace(" group=19 ", " ")
    old = one(lines, "gset 19 ")
    lines[lines.index(old)] = old.replace("960:2:966,", "").replace("up=966:2,", "up=966:0,")
    separate_halves(lines)
    config = regional(lines, donor, db)
    lines.remove(one(lines, "jline fl26_join_rflags "))
    i = lines.index(one(lines, "jline fl26_join_regional "))
    lines[i:i+1] = config
    print(path, list(map(len, sections(lines))))
    sep = "\r\n" if b"\r\n" in raw else "\n"
    return (sep.join(lines) + (sep if raw.endswith(b"\n") else "")).encode("utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for name in ("game", "donor", "out"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    db = args.game / PESDB
    donor = args.donor.read_text(encoding="utf8").splitlines()
    staged = {name: stage(path, donor, db) for name, path in
              (("modules", args.game / WORLD), ("fusion", db.parents[2] / "fl26world.txt"))}
    for name, content in staged.items():
        folder = args.out / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "fl26world.txt").write_bytes(content)
