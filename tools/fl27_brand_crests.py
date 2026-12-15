"""Escudos propios para los 40 equipos de Marcas Clasicas (grupo 12, carpeta 768).

    python tools/fl27_brand_crests.py --root <livecpk world> [--apply]

Antes los 40 equipos compartian el mismo archivo (la bandera de Francia: un
pase de banderas los dejo asi).  Ahora cada marca tiene su escudo:
- si FootyLogos tiene el logo de la marca se usa ese (PNG en
  tools/fl27_assets/brands/<slug>.png), dentro de un roundel con anillo y
  disco de contraste;
- si no, se dibuja un roundel con el nombre/iniciales y una estrella de color
  propio por marca.

Escribe e_<teamid>_r[_l|_ll].png (128/256/512) y respalda los anteriores en
D:/FL27-backups/brand-crests-<stamp>/flag.
"""

import argparse
import colorsys
import io
import math
import re
import shutil
import sys
import time
import unicodedata
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb

ASSETS = HERE / "fl27_assets" / "brands"
PES_UNITED = ASSETS / "pes-united.png"
BRAND_SLUGS = {
    "Nike": "nike",
    "Adidas": "adidas",
    "Puma": "puma",
    "New Balance": "new-balance",
    "Umbro": "umbro",
    "Kappa": "kappa",
    "Joma": "joma",
    "Macron": "macron",
    "Castore": "castore",
    "Hummel": "hummel",
    "Le Coq Sportif": "le-coq-sportif",
    "Under Armour": "under-armour",
    "Mizuno": "mizuno",
    "Errea": "errea",
    "Lotto": "lotto",
    "Diadora": "diadora",
    "Kelme": "kelme",
    "Uhlsport": "uhlsport",
    "Mitre": "mitre",
    "Penalty": "penalty",
    "Topper": "topper",
    "Givova": "givova",
    "Jako": "jako",
    "Capelli": "capelli-sport",
}
PALETTE = [
    (24, 78, 148),
    (173, 32, 46),
    (15, 112, 74),
    (116, 48, 138),
    (201, 120, 18),
    (22, 102, 118),
    (92, 55, 36),
    (40, 44, 52),
]


def nz(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def brand_name(team_name):
    nm = re.sub(r"\s+Stars$", "", team_name.strip())
    return nm


def team_ids(root):
    teams = pesdb.team_rows(pesdb.load("Team", root / "common/etc/pesdb"))
    ids = []
    for l in (root / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines():
        if l.startswith("confsubteams "):
            for g, c, f, tids in re.findall(
                r"(\d+):(\d+):(\d+):([\d,]+)", l.split(None, 1)[1]
            ):
                if int(g) == 12 and int(f) == 768:
                    ids.extend(int(x) for x in tids.split(",") if x)
    return [(t, teams[t]["name"].strip()) for t in sorted(set(ids))]


def ensure_logo(slug, apply):
    dest = ASSETS / (slug + ".png")
    if dest.exists():
        return dest
    if not apply:
        return None
    ASSETS.mkdir(parents=True, exist_ok=True)
    url = "https://www.footylogos.com/brands/assets/%s-logo-footylogos.png" % slug
    req = urllib.request.Request(
        url, headers={"User-Agent": "FL27ModTool/1.0 (local offline mod)"}
    )
    data = urllib.request.urlopen(req, timeout=30).read()
    Image.open(io.BytesIO(data)).convert("RGBA").save(dest)
    return dest


def logo_class(path):
    im = Image.open(path).convert("RGBA")
    im.thumbnail((96, 96), Image.LANCZOS)
    px = list(im.getdata())
    vis = [p for p in px if p[3] > 100]
    if not vis:
        return "dark", (30, 30, 34)
    n = len(vis)
    r = sum(p[0] for p in vis) / n
    g = sum(p[1] for p in vis) / n
    b = sum(p[2] for p in vis) / n
    mx, mn = max(r, g, b), min(r, g, b)
    sat = 0 if mx == 0 else (mx - mn) / mx
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if sat > 0.25:
        h, s, v = colorsys.rgb_to_hsv(r / 255, g / 255, b / 255)
        col = tuple(int(c * 255) for c in colorsys.hsv_to_rgb(h, 0.72, 0.62))
        return "colour", col
    if lum > 185:
        return "light", (24, 24, 28)
    return "dark", (24, 24, 28)


def star(d, cx, cy, r, fill):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.42
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def fit_font(d, text, max_w, max_h, start):
    px = start
    while px > 10:
        f = ImageFont.truetype(r"C:/Windows/Fonts/arialbd.ttf", px)
        tb = d.textbbox((0, 0), text, font=f)
        if tb[2] - tb[0] <= max_w and tb[3] - tb[1] <= max_h:
            return f, tb
        px -= 2
    f = ImageFont.load_default()
    return f, d.textbbox((0, 0), text, font=f)


def make_badge(name, logo_path, idx):
    S = 1024
    im = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    accent = PALETTE[idx % len(PALETTE)]
    kind = None
    if logo_path is not None:
        kind, accent = logo_class(logo_path)
    inner_dark = kind == "light"
    # outer disc / ring
    d.ellipse((28, 28, S - 28, S - 28), fill=(22, 24, 30, 255))
    d.ellipse((42, 42, S - 42, S - 42), fill=accent + (255,))
    # inner disc
    inner_col = (22, 24, 30) if inner_dark else (247, 246, 240)
    d.ellipse((122, 122, S - 122, S - 122), fill=inner_col)
    d.ellipse((122, 122, S - 122, S - 122), outline=(255, 255, 255, 190), width=10)
    d.ellipse((122, 122, S - 122, S - 122), outline=accent + (255,), width=5)
    if logo_path is not None:
        logo = Image.open(logo_path).convert("RGBA")
        bbox = logo.getchannel("A").getbbox()
        if bbox:
            logo = logo.crop(bbox)
        max_w = 520 if kind == "colour" else 500
        max_h = 360
        k = min(max_w / logo.width, max_h / logo.height)
        logo = logo.resize(
            (max(1, round(logo.width * k)), max(1, round(logo.height * k))),
            Image.LANCZOS,
        )
        x = (S - logo.width) // 2
        y = (S - logo.height) // 2
        im.alpha_composite(logo, (x, y))
        # small star on top of the ring
        star(d, S // 2, 86, 30, (255, 215, 90, 255))
    else:
        txt = name.upper()
        if len(txt) > 13:
            parts = txt.split()
            if len(parts) > 1:
                txt = parts[0] + "\n" + " ".join(parts[1:])
        ink = (245, 245, 245) if inner_dark else accent
        lines = txt.split("\n")
        max_w = 560
        line_h = 150 if len(lines) > 1 else 230
        px = 150 if len(lines) == 1 else 110
        f = None
        while px > 16:
            f = ImageFont.truetype(r"C:/Windows/Fonts/arialbd.ttf", px)
            ws = [
                d.textbbox((0, 0), ln, font=f)[2] - d.textbbox((0, 0), ln, font=f)[0]
                for ln in lines
            ]
            hs = [
                d.textbbox((0, 0), ln, font=f)[3] - d.textbbox((0, 0), ln, font=f)[1]
                for ln in lines
            ]
            if max(ws) <= max_w and sum(hs) + 18 * (len(lines) - 1) <= 360:
                break
            px -= 4
        total_h = 0
        boxes = []
        for ln in lines:
            tb = d.textbbox((0, 0), ln, font=f)
            w_, h_ = tb[2] - tb[0], tb[3] - tb[1]
            boxes.append((ln, tb, w_, h_))
            total_h += h_
        total_h += 18 * (len(lines) - 1)
        y = (S - total_h) // 2
        for ln, tb, w_, h_ in boxes:
            d.text(((S - w_) // 2 - tb[0], y - tb[1]), ln, font=f, fill=ink + (255,))
            y += h_ + 18
        star(d, S // 2, 86, 30, (255, 215, 90, 255))
    return im.resize((512, 512), Image.LANCZOS)


def square_im(im, size):
    im = im.convert("RGBA")
    bbox = im.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox()
    if bbox:
        im = im.crop(bbox)
    k = size * 0.96 / max(im.width, im.height)
    im = im.resize((max(1, round(im.width * k)), max(1, round(im.height * k))), Image.LANCZOS)
    out = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    out.paste(im, ((size - im.width) // 2, (size - im.height) // 2), im)
    return out


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    teams = team_ids(root)
    jobs = []
    for idx, (tid, team_name) in enumerate(teams):
        brand = brand_name(team_name)
        if brand == "PES United":
            logo = PES_UNITED if PES_UNITED.exists() else None
            jobs.append((idx, tid, team_name, brand, logo, True))
            continue
        slug = BRAND_SLUGS.get(brand)
        logo = ensure_logo(slug, a.apply) if slug else None
        jobs.append((idx, tid, team_name, brand, logo, False))
    print(
        "Marcas Clasicas:",
        len(jobs),
        "| logos FootyLogos:",
        sum(1 for j in jobs if j[4]),
    )
    for j in jobs[:8] + [x for x in jobs if x[3] == "PES United"]:
        print(" ", j[0], j[1], j[2], "<-", Path(j[4]).name if j[4] else "dibujo propio")
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return 0
    flagdir = root / "common/render/symbol/flag"
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:/FL27-backups") / ("brand-crests-" + stamp)
    (bak / "flag").mkdir(parents=True, exist_ok=True)
    manifest = []
    for idx, tid, team_name, brand, logo, logo_only in jobs:
        for suf in ("_r", "_r_l", "_r_ll"):
            p = flagdir / ("e_%06d%s.png" % (tid, suf))
            if p.exists():
                shutil.copy2(p, bak / "flag" / p.name)
        master = square_im(Image.open(logo), 512) if logo_only else make_badge(brand, logo, idx)
        for suf, px in (("_r", 128), ("_r_l", 256), ("_r_ll", 512)):
            out = master if px == 512 else master.resize((px, px), Image.LANCZOS)
            out.save(flagdir / ("e_%06d%s.png" % (tid, suf)))
        manifest.append(
            "%d\t%s\t%s" % (tid, team_name, Path(logo).name if logo else "generated")
        )
    (bak / "manifest.tsv").write_text("\n".join(manifest) + "\n", encoding="utf-8")
    print("escrito; respaldo:", bak)
    return 0


if __name__ == "__main__":
    sys.exit(main())
