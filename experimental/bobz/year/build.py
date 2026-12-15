"""Generate a private display-year DLL from the supported build. Never launch the game."""
from pathlib import Path
import argparse
import hashlib
import shutil
import subprocess
import pefile

ROOT = Path(__file__).resolve().parent
KEYS = [
    ("FUNIL", 0x1497E20, 15, "50831d485eefd1c799de6a49bdf07afbaeff3488d281db0fca518f7b92ac413c"),
    ("NUM", 0x1512540, 20, "db30fbb4a802d95936f6db4000cd30f2dd075bf552c83dd5032a6dc73dff0e3b"),
    ("FT", 0x1496CA0, 19, "f4a2e75b5d8ee7a8c249ddfc7da2c52e7cae178590000f4eb2d205607f4d17ee"),
]


def build(game, zig, out):
    if out.is_relative_to(ROOT) or out.is_relative_to(game.parent):
        raise ValueError("Choose a new directory outside the source and input folders")
    if subprocess.check_output([zig, "version"], text=True).strip() != "0.15.2":
        raise ValueError("Expected Zig 0.15.2")
    data = game.read_bytes()
    if hashlib.sha256(data).hexdigest() != "b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b":
        raise ValueError("Unsupported input")
    source = (ROOT / "fl27anotela.c.in").read_text(encoding="utf8")
    with pefile.PE(data=data, fast_load=True) as pe:
        for name, rva, length, digest in KEYS:
            block = pe.get_data(rva, length)
            token = "@" + name + "@"
            if source.count(token) != 1 or hashlib.sha256(block).hexdigest() != digest:
                raise ValueError(name)
            source = source.replace(token, ",".join(map(str, block)))
    out.mkdir()
    (out / "fl27anotela.c").write_text(source, encoding="utf8")
    for suffix in ("lua", "txt"):
        shutil.copyfile(ROOT / ("fl27anotela." + suffix), out / ("fl27anotela." + suffix))
    cc = [zig, "cc", "-target", "x86_64-windows-gnu", "-O2", "-s", "-fms-extensions"]
    subprocess.run([*cc, "-shared", "fl27anotela.c", "-lkernel32", "-o", "fl27anotela.dll"], cwd=out, check=True)
    shutil.copyfile(ROOT / "test_year.c", out / "test_year.c")
    subprocess.run([*cc, "test_year.c", "-lkernel32", "-o", "test_year.exe"], cwd=out, check=True)
    subprocess.run([out / "test_year.exe"], cwd=out, check=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("game", "zig", "output"):
        cli.add_argument(key, type=lambda x: Path(x).resolve())
    a = cli.parse_args()
    build(a.game, a.zig, a.output)
