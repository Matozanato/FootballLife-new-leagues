"""Generate the eight-row group draw panels used by the 92- and 128-club cups."""
import argparse
import hashlib
import struct
import tempfile
from pathlib import Path

import cpkread
import mkmpcol
from fl27_cup_draw import extend, move, places


def eight_rows(movie):
    extend(movie, 17, "c_team_", 4, 10, 5, lambda i: (0, 900 * (1+i)), target=8)
    for pos, cell in places(movie, 17):
        if cell["depth"] == 65 and "a" in cell:
            struct.pack_into("<ii", movie.D, cell["a"], 4239, 4073)
    for pos, cell in places(movie, 22):
        d = cell["depth"]
        if d in (1, 3) and "tx" in cell:
            x, = struct.unpack_from("<i", movie.D, cell["tx"])
            move(movie, cell, x, -6980)
        elif 5 <= d < 741:
            index = (d-5)//46
            move(movie, cell, -17100+8580*index if index < 4 else 50000, -5080)
            d += 20*index
        elif d >= 741:
            if d in (741, 748):
                move(movie, cell, 50000, 0)
            elif d == 755:
                move(movie, cell, -17092, 2520)
            d += 320
        struct.pack_into("<H", movie.D, pos+8, d)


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
    for sprite, prefix, n, stride in ((17, "c_team_", 8, 10), (22, "p_team_", 16, 66)):
        cells = [c for _, c in places(movie, sprite) if c.get("name", "").startswith(prefix)]
        if [(c["name"], c["depth"]) for c in cells] != [(prefix+str(i), 5+stride*i) for i in range(n)]:
            raise mkmpcol.Unknown(prefix)
    panels = [c for _, c in places(movie, 22) if c.get("name", "").startswith("p_team_")][:4]
    rows = [c for _, c in places(movie, 17) if c.get("name", "").startswith("c_team_")]
    positions = []
    for panel in panels:
        x, y = struct.unpack_from("<ii", movie.D, panel["tx"])
        for row in rows:
            dx, dy = struct.unpack_from("<ii", movie.D, row["tx"])
            left, top = x+dx, y+dy
            if not (-18000 <= left <= 18000-8480 and -6000 <= top <= 5200-900):
                raise mkmpcol.Unknown("outside draw area")
            if any(abs(left-a) < 8480 and abs(top-b) < 900 for a, b in positions):
                raise mkmpcol.Unknown("overlapping clubs")
            positions.append((left, top))


def build(game, out):
    resource = "common/menu/general/groupLeagueTable.bin"
    with tempfile.TemporaryDirectory() as tmp:
        cpkread.extract(game / "Data/dt11_x64.cpk", tmp, [resource])
        raw = (Path(tmp) / resource).read_bytes()
    if hashlib.sha256(raw).hexdigest() != "59972b6eb8f48e3ba2534dc762ec6e9a2c373c317723cfc3a93d89d9df2b55c4":
        raise mkmpcol.Unknown(resource)
    result = mkmpcol.rebuild(raw, eight_rows)
    mkmpcol.rebuild(result, verify)
    out.mkdir(exist_ok=True, parents=True)
    (out / "fl27cups.bin").write_bytes(result)
    print("Cups: four columns, eight contiguous rows")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.game, args.out)
