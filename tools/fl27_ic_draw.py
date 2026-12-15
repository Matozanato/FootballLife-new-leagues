"""Generate the five-tie Intercontinental bracket used by the draw screen."""

import argparse
import hashlib
import struct
import tempfile
from pathlib import Path

import cpkread
import mkmpcol
from fl27_cup_draw import move, places


# Group-box reading order (rows top to bottom, boxes left to right):
# p_team_0, p_team_1 on the top row; p_team_2, p_team_3, p_team_4 below.
SPOTS = ((-12810, -6900), (4350, -6900), (-12810, -4000), (-4230, -1100), (-4230, 1800))
FEEDS = ((0, 2, 1), (1, 3, 1), (2, 3, 0), (3, 4, 0))
LINK_FLAGS = 0x652E
LINK_COLOUR = bytes([0xFF, 0, 0, 0, 0, 0xE6, 0xE6, 0xE6])


def paths(spots=SPOTS, feeds=FEEDS):
    for source, target, _row in feeds:
        sx, sy = spots[source]
        tx, ty = spots[target]
        x0, y0 = sx + 4220, sy + 2700
        x1, y1 = tx + 4220, ty + 900
        mid = (y0 + y1) // 2
        yield x0 - 40, y0 - 40, 80, mid - y0 + 80
        yield min(x0, x1) - 40, mid - 40, abs(x1 - x0) + 80, 80
        yield x1 - 40, mid - 40, 80, y1 - mid + 80


def connectors(movie, spots=SPOTS, feeds=FEEDS):
    tag, sub = movie.sprite(22)
    frames = movie.frames(sub)
    insertion = next(p for p, c in places(movie, 22) if c.get("name") == "rect")
    symbol = struct.unpack_from("<H", movie.D, insertion + 12)[0]
    block, swaps = bytearray(), []
    segments = list(paths(spots, feeds))
    for i, (x, y, width, height) in enumerate(segments):
        swaps.extend((len(block) + off, n) for off, n in movie.swaps_in(insertion, 32))
        name = movie.name_offset(f"icline_{i}")
        block.extend(
            struct.pack(
                "<IIHHHHiiii",
                0x1FC00024,
                LINK_FLAGS,
                765 + i,
                21,
                symbol,
                name,
                width // 2,
                height // 2,
                x,
                y,
            )
        )
        block.extend(LINK_COLOUR)
        swaps.extend((len(block) - 8 + off, 4) for off in (0, 4))
    struct.pack_into("<H", movie.D, insertion + 8, 765 + len(segments))
    movie.insert(insertion, block, swaps)
    for offset, extra in [(tag, len(block)), (sub + 8, len(segments))]:
        struct.pack_into(
            "<I", movie.D, offset, struct.unpack_from("<I", movie.D, offset)[0] + extra
        )
    for i, (pos, value) in enumerate(frames):
        struct.pack_into(
            "<I", movie.D, pos, value + (len(segments) if i else len(segments) << 20)
        )


def boxes(movie, spots, feeds):
    compact = {}
    for _, cell in places(movie, 16):
        ref = compact.setdefault(cell["depth"], cell)
        for key in ("a", "tx"):
            if key in cell and key in ref:
                movie.D[cell[key] : cell[key] + 8] = movie.D[ref[key] : ref[key] + 8]
    for _, cell in places(movie, 17):
        d = cell["depth"]
        if d in (5, 15, 25, 35):
            move(movie, cell, 0, 900 * (1 + (d - 5) // 10) if d < 25 else 50000)
        elif d == 3:
            move(movie, cell, 720, 180)
        if d in (1, 3, 45) and "a" in cell:
            size = {1: (4332, 461), 3: (3604, 658), 45: (4239, 1350)}
            struct.pack_into("<ii", movie.D, cell["a"], *size[d])
    for _, cell in places(movie, 22):
        d = cell["depth"]
        if 5 <= d < 741:
            index = (d - 5) // 46
            move(movie, cell, *(spots[index] if index < len(spots) else (50000, 0)))
        elif d in (741, 748):
            move(movie, cell, 50000, 0)
        elif d == 755:
            move(movie, cell, -17092, 4400)
    connectors(movie, spots, feeds)


def five_ties(movie):
    boxes(movie, SPOTS, FEEDS)


def verify(movie):
    for sprite in (16, 17, 22):
        _, sub = movie.sprite(sprite)
        count = 0
        for _, frame in movie.frames(sub):
            if frame & 0xFFFFF != count:
                raise mkmpcol.Unknown("frame offset")
            count += frame >> 20
        if count != len(movie.tags_of(sub)):
            raise mkmpcol.Unknown("frame count")
    rows = [c for _, c in places(movie, 17) if c.get("name", "").startswith("c_team_")]
    if [(c["name"], c["depth"]) for c in rows] != [
        ("c_team_0", 5),
        ("c_team_1", 15),
        ("c_team_2", 25),
        ("c_team_3", 35),
    ]:
        raise mkmpcol.Unknown("rows")
    panels = [
        c for _, c in places(movie, 22) if c.get("name", "").startswith("p_team_")
    ]
    links = []
    for _, cell in places(movie, 22):
        if 765 <= cell["depth"] < 765 + len(list(paths())):
            if cell["flags"] != LINK_FLAGS:
                raise mkmpcol.Unknown("connector without colour")
            a, b, x, y = struct.unpack_from("<iiii", movie.D, cell["a"])
            links.append((x, y, a * 2, b * 2))
    if links != list(paths()) or len(links) != 12:
        raise mkmpcol.Unknown("connectors")
    if [struct.unpack_from("<ii", movie.D, p["tx"]) for p in panels[:5]] != list(SPOTS):
        raise mkmpcol.Unknown("bracket positions")
    positions = []
    for panel in panels[:5]:
        x, y = struct.unpack_from("<ii", movie.D, panel["tx"])
        for row in rows[:2]:
            dx, dy = struct.unpack_from("<ii", movie.D, row["tx"])
            left, top = x + dx, y + dy
            if not (-18000 <= left <= 18000 - 8460 and -6000 <= top <= 5200 - 900):
                raise mkmpcol.Unknown("outside draw area")
            if any(abs(left - a) < 8460 and abs(top - b) < 900 for a, b in positions):
                raise mkmpcol.Unknown("overlapping clubs")
            positions.append((left, top))


def build(game, out):
    resource = "common/menu/general/groupLeagueTable.bin"
    with tempfile.TemporaryDirectory() as tmp:
        cpkread.extract(game / "Data/dt11_x64.cpk", tmp, [resource])
        raw = (Path(tmp) / resource).read_bytes()
    if (
        hashlib.sha256(raw).hexdigest()
        != "59972b6eb8f48e3ba2534dc762ec6e9a2c373c317723cfc3a93d89d9df2b55c4"
    ):
        raise mkmpcol.Unknown(resource)
    result = mkmpcol.rebuild(raw, five_ties)
    mkmpcol.rebuild(result, verify)
    out.mkdir(exist_ok=True, parents=True)
    (out / "fl27ic.bin").write_bytes(result)
    import pesdb

    modules = game / "SiderAddons/modules"
    teams = pesdb.team_rows(
        pesdb.load("Team", game / "SiderAddons/livecpk/_FL26Fusion/common/etc/pesdb")
    )
    ids = {
        int(line.split()[0])
        for line in (modules / "fl26icclubs.txt").read_text().splitlines()
        if line.strip()
    }
    seeds = next(
        line.split()[2:]
        for line in (modules / "fl26cupnations.txt").read_text().splitlines()
        if line.startswith("nations 1 ")
    )
    if len(set(seeds)) != 6 or not set(map(int, seeds)) <= ids & teams.keys():
        raise ValueError("Missing continental champions")
    labels = "".join(f"{i} {teams[i]['name']}\n" for i in sorted(ids & teams.keys()))
    (out.parent / "fl27icteams.txt").write_text(labels, encoding="utf8")
    print("Intercontinental: five ties, four feeds, six seeds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.game, args.out)
