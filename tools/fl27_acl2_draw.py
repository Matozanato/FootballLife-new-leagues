"""Build the AFC Champions League Two draw layout from the AFC Elite one."""
import argparse
import struct
from pathlib import Path

import mkmpcol
from fl27_cup_draw import move, places

TARGET = [(-17300, -5200), (-8740, -5200), (200, -5200), (8760, -5200),
          (-17300, -1360), (-8740, -1360), (200, -1360), (8760, -1360)]


def edit(movie):
    for _, cell in places(movie, 22):
        name = cell.get("name", "")
        if name.startswith("p_team_"):
            try:
                k = int(name[7:])
            except ValueError:
                continue
            move(movie, cell, *(TARGET[k] if k < len(TARGET) else (50000, -5200)))


def verify(movie):
    found = {}
    for _, cell in places(movie, 22):
        name = cell.get("name", "")
        if name.startswith("p_team_"):
            found[int(name[7:])] = struct.unpack_from("<ii", movie.D, cell["tx"])
    if [found.get(i) for i in range(8)] != TARGET:
        raise mkmpcol.Unknown("p_team positions")
    if any(found.get(i, (50000, 0)) != (50000, -5200) for i in range(8, 16)):
        raise mkmpcol.Unknown("hidden panels")


def build(source, out):
    raw = Path(source).read_bytes()
    result = mkmpcol.rebuild(raw, edit)
    mkmpcol.rebuild(result, verify)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(result)
    print("AFC Two: eight groups of four in two rows of four")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    args = parser.parse_args()
    build(args.source, args.out)
