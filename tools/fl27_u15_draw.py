"""Generate the four-column U15 draw using the installed FL27 menu archive."""
import argparse
import hashlib
import struct
import tempfile
from pathlib import Path

import cpkread
import mkmpcol
from fl27_cup_draw import extend, move, places


def six_rows(movie):
    extend(movie, 17, "c_team_", 4, 10, 5, lambda i: (0, 900 * (1+i)), target=6)
    compact = {}
    for _, cell in places(movie, 16):
        ref = compact.setdefault(cell["depth"], cell)
        for key in ("a", "tx"):
            if key in cell and key in ref:
                movie.D[cell[key]:cell[key]+8] = movie.D[ref[key]:ref[key]+8]
    for _, cell in places(movie, 17):
        depth = cell["depth"]
        if depth == 1 and "a" in cell:
            struct.pack_into("<ii", movie.D, cell["a"], 4332, 461)
        elif depth == 3:
            move(movie, cell, 720, 180)
            if "a" in cell:
                struct.pack_into("<ii", movie.D, cell["a"], 3604, 658)
        elif depth == 65 and "a" in cell:
            struct.pack_into("<ii", movie.D, cell["a"], 4239, 3195)
    for pos, cell in places(movie, 22):
        d = cell["depth"]
        if d in (1, 3) and "tx" in cell:
            x, = struct.unpack_from("<i", movie.D, cell["tx"])
            move(movie, cell, x, -6820)
        elif 5 <= d < 741:
            index = (d-5)//46
            move(movie, cell, -17100+8580*index if index < 4 else 50000, -5080)
            d += 20*index
        elif d >= 741:
            if d in (741, 748):
                move(movie, cell, 50000, 0)
            elif d == 755:
                move(movie, cell, -17092, 1220)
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
    for sprite, prefix, n, stride in ((17, "c_team_", 6, 10), (22, "p_team_", 16, 66)):
        cells = [c for _, c in places(movie, sprite) if c.get("name", "").startswith(prefix)]
        if [(c["name"], c["depth"]) for c in cells] != [(prefix+str(i), 5+stride*i) for i in range(n)]:
            raise mkmpcol.Unknown(prefix)
        for i, c in enumerate(cells):
            expected = (0, 900*(i+1)) if sprite == 17 else (-17100+8580*i if i < 4 else 50000, -5080)
            if struct.unpack_from("<ii", movie.D, c["tx"]) != expected:
                raise mkmpcol.Unknown(c["name"])


def build(game, out):
    resource = "common/menu/general/groupLeagueTable.bin"
    with tempfile.TemporaryDirectory() as tmp:
        cpkread.extract(game / "Data/dt11_x64.cpk", tmp, [resource])
        raw = (Path(tmp) / resource).read_bytes()
    if hashlib.sha256(raw).hexdigest() != "59972b6eb8f48e3ba2534dc762ec6e9a2c373c317723cfc3a93d89d9df2b55c4":
        raise mkmpcol.Unknown(resource)
    result = mkmpcol.rebuild(raw, six_rows)
    mkmpcol.rebuild(result, verify)
    out.mkdir(exist_ok=True, parents=True)
    (out / "fl27u15.bin").write_bytes(result)
    print("U15: four columns, six contiguous rows per group")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.game, args.out)
