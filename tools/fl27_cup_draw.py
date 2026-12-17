"""Build private the AFC Elite Cup draw from the installed FL27 archive."""
import argparse
import hashlib
import struct
import tempfile
from pathlib import Path

import cpkread
import mkmpcol


def places(movie, sprite):
    _, sub = movie.sprite(sprite)
    for pos, kind, _ in movie.tags_of(sub):
        if kind == 127:
            yield pos, movie.place_info(pos)


def move(movie, cell, x, y):
    if "tx" in cell:
        struct.pack_into("<ii", movie.D, cell["tx"], x, y)


def extend(movie, sprite, prefix, count, step, origin, position, target=16):
    tag, sub = movie.sprite(sprite)
    frames = movie.frames(sub)
    cells = list(places(movie, sprite))
    source = next(p for p, c in cells if c.get("name") == prefix + "0")
    _, _, template = movie.tag(source)
    if len(template) != 24 or movie.place_info(source)["name_field"] != source + 14:
        raise mkmpcol.Unknown("unexpected row format")
    swaps = movie.swaps_in(source, len(template))
    delta = target - count
    end = origin + count * step
    for p, cell in cells:
        d = cell["depth"]
        if d >= end:
            struct.pack_into("<H", movie.D, p + 8, d + delta * step)
        elif d >= origin:
            move(movie, cell, *position((d - origin) // step))
    insertion = next(p for p, c in cells if c["depth"] == end)
    block, rel = bytearray(), []
    for i in range(count, target):
        row = template.copy()
        struct.pack_into("<H", row, 8, origin + i * step)
        struct.pack_into("<Hii", row, 14, movie.name_offset(prefix + str(i)), *position(i))
        rel.extend((len(block) + off, n) for off, n in swaps)
        block.extend(row)
    movie.insert(insertion, block, rel)
    for offset, extra in [(tag, len(block)), (sub + 8, delta)]:
        struct.pack_into("<I", movie.D, offset, struct.unpack_from("<I", movie.D, offset)[0] + extra)
    for i, (fp, value) in enumerate(frames):
        struct.pack_into("<I", movie.D, fp, value + (delta if i else delta << 20))


def draw(movie):
    extend(movie, 17, "c_team_", 4, 10, 5, lambda i: (8560 * (i // 8), 960 * (1 + i % 8)))
    compact = {}
    for _, cell in places(movie, 16):
        ref = compact.setdefault(cell["depth"], cell)
        for key in ("a", "tx"):
            if key in cell and key in ref:
                movie.D[cell[key]:cell[key]+8] = movie.D[ref[key]:ref[key]+8]
    for _, cell in places(movie, 17):
        depth = cell["depth"]
        if depth == 1 and "a" in cell:
            struct.pack_into("<ii", movie.D, cell["a"], 8620, 461)
        if depth == 3:
            move(movie, cell, 720, 180)
            if "a" in cell:
                struct.pack_into("<ii", movie.D, cell["a"], 7800, 658)
        if depth == 165 and "a" in cell:
            struct.pack_into("<ii", movie.D, cell["a"], 8510, 4400)
    for p, cell in places(movie, 22):
        d = cell["depth"]
        if 5 <= d < 741:
            index = (d - 5) // 46
            move(movie, cell, -17300 + index * 17500 if index < 2 else 50000, -5200)
            d += 120 * index
        elif d >= 741:
            if d in (741, 748):
                move(movie, cell, 50000, 0)
            if d == 755:
                move(movie, cell, -17100, 5200)
            d += 120 * 16
        struct.pack_into("<H", movie.D, p + 8, d)


def verify(movie):
    for sprite in (16, 17, 22):
        _, sub = movie.sprite(sprite)
        count = 0
        for _, frame in movie.frames(sub):
            if frame & 0xfffff != count:
                raise mkmpcol.Unknown("frame offset")
            count += frame >> 20
        if count != len(movie.tags_of(sub)):
            raise mkmpcol.Unknown("frame count")
    panels = [c for _, c in places(movie, 22) if c.get("name", "").startswith("p_team_")]
    rows = [c for _, c in places(movie, 17) if c.get("name", "").startswith("c_team_")]
    for cells, prefix, step in ((panels, "p_team_", 166), (rows, "c_team_", 10)):
        if [(c["name"], c["depth"]) for c in cells] != [(prefix + str(i), 5 + step*i) for i in range(16)]:
            raise mkmpcol.Unknown(prefix)
    positions = []
    for panel in panels[:2]:
        x, y = struct.unpack_from("<ii", movie.D, panel["tx"])
        for row in rows:
            dx, dy = struct.unpack_from("<ii", movie.D, row["tx"])
            left, top = x + dx, y + dy
            if not (-18000 <= left <= 18000 - 8480 and -6000 <= top <= 5200 - 900):
                raise mkmpcol.Unknown("outside draw area")
            if any(abs(left-a) < 8480 and abs(top-b) < 900 for a, b in positions):
                raise mkmpcol.Unknown("overlapping clubs")
            positions.append((left, top))


def build(game, out):
    name = "groupLeagueTable.bin"
    resource = "common/menu/general/" + name
    with tempfile.TemporaryDirectory() as tmp:
        cpkread.extract(game / "Data/dt11_x64.cpk", tmp, [resource])
        raw = (Path(tmp) / resource).read_bytes()
    if hashlib.sha256(raw).hexdigest() != "59972b6eb8f48e3ba2534dc762ec6e9a2c373c317723cfc3a93d89d9df2b55c4":
        raise mkmpcol.Unknown(name)
    result = mkmpcol.rebuild(raw, draw)
    mkmpcol.rebuild(result, verify)
    out.mkdir(exist_ok=True, parents=True)
    (out / name).write_bytes(result)
    print(name, "West + East, 32 non-overlapping clubs OK")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.game, args.out)
