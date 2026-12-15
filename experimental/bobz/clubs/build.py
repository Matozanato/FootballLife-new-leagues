"""Rebuild two Windows club selectors in a new, private directory."""
from pathlib import Path
import hashlib
import re
import subprocess
import sys


def digest(data):
    return hashlib.sha256(data).hexdigest()


if len(sys.argv) != 6:
    sys.exit("build.py FL_2027.exe upstream_clone zig015.exe zig016.exe new_private_directory")
game, upstream, zig15, zig16, target = (Path(x).resolve() for x in sys.argv[1:])
data = game.read_bytes()
if digest(data) != "b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b":
    sys.exit("Unsupported game build")
rev = "7189e862338248c8d3a18011d640317cb21ca581"
header = subprocess.check_output(["git", "-C", upstream, "show", rev + ":tools/native/fl26layout.h"])
target.mkdir()
(target / "fl26layout.h").write_bytes(header)


def replace(m):
    kind, start, size = m.groups()
    start, size = int(start), int(size)
    raw = data[start:start+size]
    if len(raw) != size or not 1 <= size <= 128:
        raise ValueError("Invalid validation field")
    if kind == "DONE":
        # Upstream number display compares against the adjusted value on reload.
        return (raw[:17] + bytes([raw[17] - 8]) + raw[18:]).hex()
    if kind == "HEX":
        return raw.hex()
    if kind == "ESC":
        return "".join("\\x%02x" % b for b in raw)
    return ",".join(map(str, raw))


for stem in ("fl26clubs", "fl26confgroups"):
    zig = zig15 if stem == "fl26clubs" else zig16
    src = Path(__file__).with_name(stem + ".c")
    text = re.sub(r"@(ARRAY|ESC|HEX|DONE)_(\d+)_(\d+)@", replace, src.read_text(encoding="utf8"))
    (target / src.name).write_text(text, encoding="utf8")
    dll = stem + ".dll"
    subprocess.run([zig, "cc", "-shared", "-target", "x86_64-windows-gnu", "-O2", "-s",
                    src.name, "-lkernel32", "-o", dll], cwd=target, check=True)
    print(dll, digest((target / dll).read_bytes()))

    test = Path(__file__).with_name("test_selector.c")
    (target / test.name).write_bytes(test.read_bytes())
    flags = ["-DTEST_CLUBS"] if stem == "fl26clubs" else []
    runner = "test_" + stem + ".exe"
    subprocess.run([zig, "cc", "-O2", *flags, test.name, "-o", runner], cwd=target, check=True)
    subprocess.run([target / runner], cwd=target, check=True)
