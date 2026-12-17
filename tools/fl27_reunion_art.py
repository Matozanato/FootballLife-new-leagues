"""Réunion's folder emblem, league logo and club crests for the installed FL27 world."""

import argparse
import re
import shutil
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FLAG = HERE / "fl27_assets" / "reunion_lo_maveli.png"
GOLD = (205, 166, 62, 255)
DARK = (20, 25, 42, 255)
WHITE = (255, 255, 255, 255)


def font(size, bold=True):
    for name in ("arialbd.ttf", "arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            pass
    return ImageFont.load_default()


def shield(size, label=None, sub=None):
    s = 512
    canvas = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(canvas)
    pts = [
        (60, 42),
        (452, 42),
        (452, 292),
        (430, 350),
        (256, 474),
        (82, 350),
        (60, 292),
    ]
    d.polygon(pts, fill=DARK)
    inner = [
        (78, 60),
        (434, 60),
        (434, 286),
        (414, 340),
        (256, 446),
        (98, 340),
        (78, 286),
    ]
    mask = Image.new("L", (s, s), 0)
    ImageDraw.Draw(mask).polygon(inner, fill=255)
    flag = flag_image(s)
    canvas.paste(flag, (0, 0), mask)
    d.line(pts + [pts[0]], fill=GOLD, width=12, joint="curve")
    if label:
        f = font(58 if len(label) <= 4 else 42)
        w = d.textlength(label, font=f)
        x, y = (s - w) / 2, 356
        for dx, dy in ((-3, 0), (3, 0), (0, -3), (0, 3)):
            d.text((x + dx, y + dy), label, font=f, fill=DARK)
        d.text((x, y), label, font=f, fill=WHITE)
    if sub:
        f = font(24)
        w = d.textlength(sub, font=f)
        d.text(((s - w) / 2, 414), sub, font=f, fill=WHITE)
    return canvas.resize((size, size), Image.Resampling.LANCZOS)


def flag_image(size):
    return (
        Image.open(FLAG).convert("RGBA").resize((size, size), Image.Resampling.LANCZOS)
    )


def save_variants(out, make):
    for suffix, size in (
        ("_l", 256),
        ("_ll", 512),
        ("_b_l", 256),
        ("_b_ll", 512),
        ("_w_l", 256),
        ("_w_ll", 512),
    ):
        make(size).save(out / ("emb" + suffix + ".png"))


def build(game):
    root = game / "SiderAddons/livecpk/_FL26Fusion/common/render/symbol"
    emb = root / "emblemLc"
    flagdir = root / "flag"
    teams = game / "SiderAddons/modules/fl27icteams.txt"
    if not FLAG.exists() or not teams.exists():
        raise FileNotFoundError("Réunion source or team list missing")

    # country row emblem: competition 9919 (confctryemb 302:9919)
    for suffix, size in (
        ("_l", 256),
        ("_ll", 512),
        ("_b_l", 256),
        ("_b_ll", 512),
        ("_w_l", 256),
        ("_w_ll", 512),
    ):
        shield(size, "RÉUNION").save(emb / ("emb_9919" + suffix + ".png"))
    # league logo (Championnat de La Réunion, cid 1395)
    for suffix, size in (
        ("_l", 256),
        ("_ll", 512),
        ("_b_l", 256),
        ("_b_ll", 512),
        ("_w_l", 256),
        ("_w_ll", 512),
    ):
        shield(size, "LIGUE", "RÉUNION").save(emb / ("emb_1395" + suffix + ".png"))

    ids = []
    for line in teams.read_text(encoding="utf8").splitlines():
        m = re.match(r"(\d+) (.*)", line)
        if (
            not m
            or "réunion" not in m.group(2).lower()
            and "reunión" not in m.group(2).lower()
        ):
            continue
        tid = int(m.group(1))
        number = re.search(r"(\d+)$", m.group(2))
        ids.append((tid, number.group(1) if number else ""))
    for tid, number in ids:
        label = number or "REU"
        img = shield(512, label)
        for suffix, size in (("", 128), ("_l", 256), ("_ll", 512)):
            img.resize((size, size), Image.Resampling.LANCZOS).save(
                flagdir / f"e_{tid:06d}_r{suffix}.png"
            )

    # National team in No-FIFA (Reunión, team 81924, competition 2087): its crests
    # and competition emblem were the French flag card; use Réunion's flag card.
    cards = {
        128: (flagdir / "flag_302.png").read_bytes(),
        256: (flagdir / "flag_302_l.png").read_bytes(),
        512: (flagdir / "flag_302_ll.png").read_bytes(),
    }
    for suffix, size in (("", 128), ("_l", 256), ("_ll", 512)):
        (flagdir / f"e_081924_r{suffix}.png").write_bytes(cards[size])
    for suffix, size in (
        ("_l", 256),
        ("_ll", 512),
        ("_b_l", 256),
        ("_b_ll", 512),
        ("_w_l", 256),
        ("_w_ll", 512),
    ):
        (emb / f"emb_2087{suffix}.png").write_bytes(cards[size])

    # Make the country row use the Réunion shield instead of the flag of its
    # first league (the folder icon reads confctryemb).
    worlds = (
        game / "SiderAddons/modules/fl26world.txt",
        game / "SiderAddons/livecpk/_FL26Fusion/fl26world.txt",
    )
    for path in worlds:
        if not path.exists():
            continue
        lines = path.read_text(encoding="utf8").splitlines()
        changed = False
        for i, line in enumerate(lines):
            if not line.startswith("confctryemb "):
                continue
            values = line.split(" ", 1)[1].split("|")
            if not any(v.startswith("302:") for v in values):
                lines[i] = line + "|302:9919"
                changed = True
        if changed:
            path.write_text("\n".join(lines) + "\n", encoding="utf8")
    print(f"Réunion: emblemas 9919/1395 y {len(ids)} escudos de club")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path)
    args = parser.parse_args()
    build(args.game)
