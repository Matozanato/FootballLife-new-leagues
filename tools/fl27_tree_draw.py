"""Build the bracket page of the big cups' draw screen (fl27tree.bin): 8 clubs, three rounds.

Four ties, two, one and the winner's box, joined by lines. L/R pages through the blocks.
"""

import argparse
import hashlib
import struct
import tempfile
from pathlib import Path

import cpkread
import fl27_ic_draw as ic
import mkmpcol
from fl27_cup_draw import places

# Group-box order: p_team_0..3 across the top row, then p_team_4/5, p_team_6, p_team_7 below.
SPOTS = (
    (-17100, -6900),
    (-8520, -6900),
    (60, -6900),
    (8640, -6900),
    (-12810, -4000),
    (4350, -4000),
    (-4230, -1100),
    (-4230, 1800),
)
FEEDS = ((0, 4, 0), (1, 4, 1), (2, 5, 0), (3, 5, 1), (4, 6, 0), (5, 6, 1), (6, 7, 0))
SOURCE = "59972b6eb8f48e3ba2534dc762ec6e9a2c373c317723cfc3a93d89d9df2b55c4"


def tree(movie):
    ic.boxes(movie, SPOTS, FEEDS)


def verify(movie):
    panels = [
        c for _, c in places(movie, 22) if c.get("name", "").startswith("p_team_")
    ]
    if [struct.unpack_from("<ii", movie.D, p["tx"]) for p in panels[:8]] != list(SPOTS):
        raise mkmpcol.Unknown("bracket positions")
    links = []
    for _, cell in places(movie, 22):
        if 765 <= cell["depth"] < 765 + len(list(ic.paths(SPOTS, FEEDS))):
            a, b, x, y = struct.unpack_from("<iiii", movie.D, cell["a"])
            links.append((x, y, a * 2, b * 2))
    if links != list(ic.paths(SPOTS, FEEDS)):
        raise mkmpcol.Unknown("connectors")


def build(game, out):
    resource = "common/menu/general/groupLeagueTable.bin"
    with tempfile.TemporaryDirectory() as tmp:
        cpkread.extract(game / "Data/dt11_x64.cpk", tmp, [resource])
        raw = (Path(tmp) / resource).read_bytes()
    if hashlib.sha256(raw).hexdigest() != SOURCE:
        raise mkmpcol.Unknown(resource)
    result = mkmpcol.rebuild(raw, tree)
    mkmpcol.rebuild(result, verify)
    out.mkdir(exist_ok=True, parents=True)
    (out / "fl27tree.bin").write_bytes(result)
    print("Tree: eight boxes, seven feeds")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.game, args.out)
