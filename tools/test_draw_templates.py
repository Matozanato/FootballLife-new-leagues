"""The template creator writes the lines fl26cupmode.txt needs, and refuses a used master."""

import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).parent
TOOL = HERE / "fl27_draw_template_add.py"
PRESETS = ["ko36", "groups8", "groups6", "groups4", "world12", "league", "two16"]
GAME = r"D:/SP Football Life 2027 - copia (2)"
EXPECT = {
    "ko36": (46, 46, 0, 36),
    "groups8": (9, 10, 8, 5),
    "groups6": (41, 42, 6, 33),
    "groups4": (44, 45, 4, 35),
    "world12": (879, 3292, 12, 27),
    "league": (1027, 6, 1, 2),
    "two16": (15, 16, 2, 8),
}

for i, preset in enumerate(PRESETS):
    out = Path(tempfile.mkdtemp())
    subprocess.run(
        [sys.executable, str(TOOL), "add", str(5000 + i), preset, "--out", str(out)],
        check=True,
        capture_output=True,
        cwd=HERE,
    )
    text = (out / "fl26cupmode.add.txt").read_text()
    like, like_ko, groups, cid = EXPECT[preset]
    assert text.startswith(
        f"cup {5000 + i} {5000 + i} {like} {like_ko} {groups} {cid}\n"
    ), text
    assert ("screen 500%d\n" % i in text) == (preset == "two16"), text
    assert text.count("\n") == (2 if preset == "two16" else 1), text
refused = subprocess.run(
    [sys.executable, str(TOOL), "add", "2287", "ko36", "--out", tempfile.mkdtemp()],
    capture_output=True,
    text=True,
    cwd=HERE,
)
assert refused.returncode != 0 and "ya esta" in (refused.stdout + refused.stderr)
print(
    "plantillas: 7 presets escriben su linea, two16 anade screen, master usado rechazado OK"
)
