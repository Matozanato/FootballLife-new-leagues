"""Build the newgen module in a fresh private directory."""
import hashlib
from pathlib import Path
import re
import struct
import subprocess
import sys

if len(sys.argv) != 4:
    sys.exit("build.py FL_2027.exe zig.exe NEW_PRIVATE_DIR")
game, zig, out = [Path(a).resolve() for a in sys.argv[1:]]
image = game.read_bytes()
if hashlib.sha256(image).hexdigest() != "b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b":
    sys.exit("Unsupported executable")


def csv(values):
    if not all(0 <= x <= 255 for x in values):
        raise ValueError("Unexpected table width")
    return ",".join(map(str, values))


def field(m):
    kind, offset, count = m.groups()
    return csv(struct.unpack_from("<" + count + kind, image, int(offset)))


def matrix(rows):
    return ",\n".join("{" + csv(row) + "}" for row in rows)


# Game columns are indexed by ability, while the native evaluator indexes by position.
columns = (0, 1, 2, 3, 4, 5, 6, 9, 7, 8, 14, 15, 13, 18, 16, 17, 21, 10, 11, 12)
weights = [struct.unpack_from("<13I", image, 45377904 + 52*i) for i in columns]
ages = [struct.unpack_from("<6I", image, 43519396 + 108*i) for i in range(13)]
text = Path(__file__).with_name("fl26regen.c.in").read_text(encoding="utf8")
text = re.sub(r"@([BI])_(\d+)_(\d+)@", field, text)
text = text.replace("@WEIGHTS@", matrix(zip(*weights))).replace("@AGE@", matrix(ages))
out.mkdir()
(out/"fl26regen.c").write_text(text, encoding="utf8")
subprocess.run([zig, "cc", "-shared", "-target", "x86_64-windows-gnu", "-O2", "-s",
                "fl26regen.c", "-lkernel32", "-o", "fl26regen.dll"], cwd=out, check=True)
print(hashlib.sha256((out/"fl26regen.dll").read_bytes()).hexdigest())
