"""Prepare optional Lua modules in a private, fresh directory."""
from pathlib import Path
import argparse
import hashlib
import re
import sys

ROOT = Path(__file__).resolve().parent


def checked(path, sha):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != sha:
        raise ValueError("Unexpected input: " + path.name)
    return data


def build(game, guards, out):
    if out.exists() or any(out.is_relative_to(d) for d in (ROOT.parent, game.parent, guards.parent)):
        raise ValueError("Use a new output directory outside the repository and both input trees")
    data = checked(game, "b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b")
    original = checked(guards, "817d117e75cedc7f2687b7b2dc768e3ebe504e9bcb8dcd810a151bc8cddd1b52")
    original = original.decode("utf-8-sig").replace("\r\n", "\n")

    def read(m):
        kind, off, length = m[1], int(m[2]), int(m[3])
        buf = data[off:off+length]
        if len(buf) != length or not 1 <= length <= 41:
            raise ValueError("Invalid local binding")
        return buf.hex() if kind == "HEX" else "".join("\\x%02x" % b for b in buf)

    out.mkdir()
    for stem, expected in (("fl26guards", 2), ("fl26bal_fix", 22), ("fl26menuliga", 2), ("fl26trofeus", 7)):
        text = (ROOT / (stem + ".lua.in")).read_text(encoding="utf8")
        text, count = re.subn(r"@(ESC|HEX)_(\d+)_(\d+)@", read, text)
        if count != expected:
            sys.exit("Wrong number of fields in " + stem)
        if stem == "fl26guards":
            tail = '{ "fl26nullguard16", part13 }'
            if original.count(tail) != 1 or original.count("local PARTS =") != 1:
                raise ValueError("Unexpected guard revision")
            text = original.replace("local PARTS =", text + "\nlocal PARTS =").replace(
                tail, tail + ', { "fl26squad40", part_squad40 }')
        (out / (stem + ".lua")).write_text(text, encoding="utf8", newline="\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("game", "guards", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    build(args.game, args.guards, args.output)
