"""Apply Réunion's own flag (Lo Mavéli) to the 128/256/512 flag slots of the installed world."""
import argparse
import shutil
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
SOURCE = HERE / "fl27_assets" / "reunion_lo_maveli.png"


def build(source, out):
    interior = Image.open(source).convert("RGBA").resize((120, 82), Image.Resampling.LANCZOS)
    out.mkdir(parents=True, exist_ok=True)
    for suffix, size in (("", 128), ("_l", 256), ("_ll", 512)):
        scale = size // 128
        canvas = Image.new("RGBA", (size, size), (0, 0, 0, 0))
        ImageDraw.Draw(canvas).rectangle(
            (scale, 20 * scale, 126 * scale - 1, 107 * scale - 1), fill=(222, 222, 222, 255)
        )
        canvas.paste(
            Image.new("RGBA", (120 * scale, 82 * scale), (255, 255, 255, 255)),
            (4 * scale, 23 * scale),
        )
        canvas.paste(interior.resize((120 * scale, 82 * scale), Image.Resampling.LANCZOS), (4 * scale, 23 * scale))
        canvas.convert("P", palette=Image.Palette.ADAPTIVE, colors=256).save(
            out / f"flag_302{suffix}.png", optimize=True
        )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    args = parser.parse_args()
    flag_dir = args.game / "SiderAddons/livecpk/_FL26Fusion/common/render/symbol/flag"
    if not (flag_dir / "flag_208.png").exists():
        raise FileNotFoundError(flag_dir)
    for suffix in ("", "_l", "_ll"):
        shutil.copy2(flag_dir / f"flag_208{suffix}.png", flag_dir / f"flag_302{suffix}.png")
    build(SOURCE, flag_dir)
    print("Réunion: flag_302.png, flag_302_l.png, flag_302_ll.png")


if __name__ == "__main__":
    main()
