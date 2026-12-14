"""Generate the five-tie Intercontinental bracket used by the draw screen."""

import argparse
import hashlib
import struct
import tempfile
from pathlib import Path

import cpkread
import mkmpcol
from fl27_cup_draw import extend, move, places


def five_ties(movie):
    extend(movie, 17, "c_team_", 4, 10, 5, lambda i: (0, 900 * (1 + i)), target=4)
    for pos, cell in places(movie, 22):
        d = cell["depth"]
        if 5 <= d < 300:
            index = (d - 5) // 46
            spots = [
                (-17100, -2600),
                (-8550, -5000),
                (-8550, -1000),
                (0, -2600),
                (8550, -2600),
            ]
            x, y = spots[index] if index < 5 else (50000, 0)
            move(movie, cell, x, y)
        elif d >= 741:
            if d in (741, 748):
                move(movie, cell, 50000, 0)
            elif d == 755:
                move(movie, cell, -17092, 2600)
            d += 320
        if d < 741 and d >= 5:
            struct.pack_into("<H", movie.D, pos + 8, d)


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
    positions = []
    for panel in panels[:5]:
        x, y = struct.unpack_from("<ii", movie.D, panel["tx"])
        for row in rows:
            dx, dy = struct.unpack_from("<ii", movie.D, row["tx"])
            left, top = x + dx, y + dy
            if not (-18000 <= left <= 18000 - 4332 and -6000 <= top <= 5200 - 900):
                raise mkmpcol.Unknown("outside draw area")
            if any(abs(left - a) < 4332 and abs(top - b) < 900 for a, b in positions):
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
    print("Intercontinental: five ties, two rows each")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.game, args.out)
