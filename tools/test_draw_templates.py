"""The template creator writes the lines fl26cupmode.txt needs, and refuses a used master."""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
TOOL = HERE / "fl27_draw_template_add.py"
PRESETS = ["ko36", "groups8", "groups6", "groups4", "world12", "league", "two16"]
NEW_PRESETS = [
    "groups2",
    "groups3",
    "groups5",
    "groups12",
    "groups16",
    "groups32",
    "league10",
    "league32",
    "league36",
    "league48",
]
EXPECT = {
    "ko36": (46, 46, 0, 36),
    "groups8": (9, 10, 8, 5),
    "groups6": (41, 42, 6, 33),
    "groups4": (44, 45, 4, 35),
    "world12": (879, 3292, 12, 27),
    "league": (1027, 6, 1, 2),
    "two16": (15, 16, 2, 8),
    "groups2": (9, 10, 2, 5),
    "groups3": (9, 10, 3, 5),
    "groups5": (9, 10, 5, 5),
    "groups12": (879, 3292, 12, 27),
    "groups16": (879, 3292, 16, 27),
    "groups32": (879, 3292, 32, 27),
    "league10": (1027, 6, 1, 2),
    "league32": (1027, 6, 1, 2),
    "league36": (1027, 6, 1, 2),
    "league48": (1027, 6, 1, 2),
}


def run(*args):
    return subprocess.run(
        [sys.executable, str(TOOL), *args], capture_output=True, text=True, cwd=HERE
    )


for i, preset in enumerate(PRESETS):
    out = Path(tempfile.mkdtemp())
    r = run("add", str(5000 + i), preset, "--out", str(out))
    assert r.returncode == 0, r.stderr
    text = (out / "fl26cupmode.add.txt").read_text()
    like, like_ko, groups, cid = EXPECT[preset]
    assert text.startswith(
        f"cup {5000 + i} {5000 + i} {like} {like_ko} {groups} {cid}\n"
    ), text
    assert ("screen 500%d\n" % i in text) == (preset == "two16"), text
    assert text.count("\n") == (2 if preset == "two16" else 1), text

for i, preset in enumerate(NEW_PRESETS):
    out = Path(tempfile.mkdtemp())
    master = 5200 + i
    r = run("add", str(master), preset, "--out", str(out))
    assert r.returncode == 0, r.stderr
    text = (out / "fl26cupmode.add.txt").read_text()
    like, like_ko, groups, cid = EXPECT[preset]
    assert text.startswith(
        f"cup {master} {master} {like} {like_ko} {groups} {cid}\n"
    ), text
    assert "screen " not in text, text

# custom calls fixed presets and can write the Cup Custom line (cid 37, regs 47/48)
out = Path(tempfile.mkdtemp())
r = run("custom", "groups16", "--out", str(out))
assert r.returncode == 0, r.stderr
assert (out / "fl26cupmode.add.txt").read_text() == "cup 47 48 879 3292 16 37\n"
out = Path(tempfile.mkdtemp())
r = run("custom", "league32", "--out", str(out))
assert r.returncode == 0, r.stderr
assert (out / "fl26cupmode.add.txt").read_text() == "cup 47 48 1027 6 1 37\n"
out = Path(tempfile.mkdtemp())
r = run("add", "5300", "custom", "--template", "groups5", "--out", str(out))
assert r.returncode == 0, r.stderr
assert (out / "fl26cupmode.add.txt").read_text() == "cup 5300 5300 9 10 5 5\n"
out = Path(tempfile.mkdtemp())
r = run(
    "add",
    "5301",
    "custom",
    "--league",
    "48",
    "--cid",
    "37",
    "--ko",
    "48",
    "--out",
    str(out),
)
assert r.returncode == 0, r.stderr
assert (out / "fl26cupmode.add.txt").read_text() == "cup 5301 48 1027 6 1 37\n"
r = run("list")
assert r.returncode == 0 and all(p in r.stdout for p in NEW_PRESETS + ["custom"])

refused = run("add", "2287", "ko36", "--out", tempfile.mkdtemp())
assert refused.returncode != 0 and "ya esta" in (refused.stdout + refused.stderr)
print(
    "plantillas: presets fijos (grupos 2/3/5/12/16/32 y ligas 10/32/36/48), custom/Cup Custom y master usado rechazado OK"
)
