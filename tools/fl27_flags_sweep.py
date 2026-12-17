"""Barrido y mejora de las banderas de pais del mundo FL27.

    python tools/fl27_flags_sweep.py --root <livecpk world> [--apply]

- escribe flag_100 (Saint-Martin) con la bandera ficticia de Wikimedia Commons
  Flag_of_Saint-Martin_(fictional).svg (asset local tools/fl27_assets/flags/100.png);
- sustituye las banderas sinteticas de CONIFA/No-FIFA (fid 321-361) por
  banderas reales de Wikimedia Commons cuando existe una (se guardan en
  tools/fl27_assets/flags/<fid>.png para no depender de la red);
- para las entidades sin bandera oficial descarga dibuja una bandera sobria con
  su simbolo/monograma (Irish Travellers, Rouet-Provence, Mariya, Girl Power FA,
  Ni-Wakati y SNBM);
- escribe siempre los tres tamanos 128/256/512 con el marco gris del juego
  (lbassets.country_flag).  Respalda las banderas que sustituye en
  D:/FL27-backups/flags-sweep-<stamp>.
"""

import argparse
import io
import math
import re
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import lbassets

REQUIRED_FLAG = 100
ASSETS = HERE / "fl27_assets" / "flags"
STABLE_FLAG = Path(r"D:/Fusion/stable1806/common/render/symbol/flag")

# Wikimedia Commons file name (Special:FilePath sirve PNG a 1024 px)
WIKI = {
    100: "Flag_of_Saint-Martin_(fictional).svg",
    317: "Flag_of_Saint-Pierre_and_Miquelon.svg",
    319: "Flag_of_Crimea.svg",
    320: "Flag_of_Saba.svg",
    321: "Flag_of_Saint_Helena.svg",
    324: "BandieraCarniaProposta.svg",
    326: "Flag_of_Azad_Kashmir.svg",
    328: "Hmong_flag.svg",
    329: "Flag_of_Khalistan.svg",
    330: "Flag_of_Palestine.svg",
    331: "Flag_of_Punjab,_India.svg",
    332: "Flag_of_Rojava.svg",
    333: "Flag_of_East_Turkestan.svg",
    334: "Unification_flag_of_Korea.svg",
    335: "Flag_of_the_Karen_National_Union.svg",
    336: "Flag_of_Lazistan.svg",
    337: "Flag_of_Pakistan.svg",
    338: "Flag_of_the_Syriac-Aramaic_People.svg",
    339: "Lezgian_flag.svg",
    340: "Rohingya_flag.svg",
    341: "Berber_flag.svg",
    343: "Flag_of_Barotseland.svg",
    344: "Flag_of_Somalia.svg",
    345: "Flag_of_Biafra.svg",
    346: "Flag_of_Darfur.svg",
    347: "Flag_of_Katanga.svg",
    348: "Flag_of_Somaliland.svg",
    349: "Flag_of_Lesotho.svg",
    350: "Flag_of_the_Yoruba_people.svg",
    351: "Flag_of_Alberta.svg",
    353: "Flag_of_Guna_Yala.svg",
    354: "Wiphala.svg",
    355: "Bandeira_do_estado_de_São_Paulo.svg",
    356: "Flag_of_Armenia.svg",
    357: "Flag_of_Chile.svg",
    358: "Flag_of_Surrey.svg",
    359: "Flag_of_Hong_Kong.svg",
    360: "Flag_of_California.svg",
    361: "Flag_of_El_Salvador.svg",
}

CUSTOM = {322, 323, 325, 327, 342, 352}


def norm_source_image(im):
    """recorta margen transparente y lo aplana sobre blanco (el juego pinta la bandera opaca)"""
    im = im.convert("RGBA")
    bbox = im.getchannel("A").getbbox()
    if bbox:
        im = im.crop(bbox)
    bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
    bg.alpha_composite(im)
    return bg.convert("RGB")


def download_flag(fid, name, dest):
    if dest.exists():
        return dest
    url = (
        "https://commons.wikimedia.org/wiki/Special:FilePath/"
        + urllib.parse.quote(name)
        + "?width=1024"
    )
    req = urllib.request.Request(
        url, headers={"User-Agent": "FL27ModTool/1.0 (local offline mod)"}
    )
    data = urllib.request.urlopen(req, timeout=30).read()
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        raise RuntimeError("respuesta no PNG para %s" % name)
    im = Image.open(io.BytesIO(data))
    out = norm_source_image(im)
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.save(dest)
    return dest


def wheel(d, cx, cy, r, col, w):
    d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=w)
    d.ellipse(
        (cx - r * 0.22, cy - r * 0.22, cx + r * 0.22, cy + r * 0.22),
        outline=col,
        width=w,
    )
    for k in range(8):
        a = k * math.pi / 4
        d.line(
            (
                cx + math.cos(a) * r * 0.24,
                cy + math.sin(a) * r * 0.24,
                cx + math.cos(a) * r,
                cy + math.sin(a) * r,
            ),
            fill=col,
            width=w,
        )


def star(d, cx, cy, r, col):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.42
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=col)


def font(px):
    try:
        return ImageFont.truetype(r"C:/Windows/Fonts/arialbd.ttf", px)
    except OSError:
        return ImageFont.load_default()


def custom_flag(fid):
    ss = 2
    W, H = 960 * ss, 640 * ss
    im = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(im)
    if fid == 322:  # Irish Travellers: tricolor + wagon wheel
        for i, col in enumerate(((22, 155, 98), (255, 255, 255), (255, 136, 62))):
            d.rectangle((i * W // 3, 0, (i + 1) * W // 3, H), fill=col)
        wheel(d, W // 2, H // 2, H * 0.22, (196, 153, 41), 12 * ss)
    elif fid == 323:  # Rouet-Provence: deep blue with gold cross and star
        d.rectangle((0, 0, W, H), fill=(28, 68, 122))
        d.rectangle((0, 0, W, H * 0.075), fill=(242, 202, 80))
        d.rectangle((0, H * 0.925, W, H), fill=(242, 202, 80))
        d.rectangle((W * 0.45, 0, W * 0.55, H), fill=(242, 202, 80))
        d.rectangle((0, H * 0.43, W, H * 0.57), fill=(242, 202, 80))
        star(d, W * 0.5, H * 0.5, H * 0.17, (255, 255, 255))
    elif fid == 325:  # Mariya: maroon / sand / teal with white chevron
        d.rectangle((0, 0, W, H), fill=(112, 28, 45))
        d.polygon([(0, H * 0.55), (W, H * 0.35), (W, H), (0, H)], fill=(26, 118, 126))
        d.polygon(
            [(0, H * 0.22), (W, 0), (W, H * 0.16), (0, H * 0.38)], fill=(239, 213, 160)
        )
        d.polygon(
            [(0, H * 0.00), (W, 0), (W, H * 0.06), (0, H * 0.12)], fill=(255, 255, 255)
        )
    elif fid == 327:  # Girl Power FA: violet with venus symbol and stars
        d.rectangle((0, 0, W, H), fill=(104, 42, 148))
        d.rectangle((0, H * 0.42, W, H * 0.58), fill=(224, 64, 160))
        cx, cy, r = W * 0.5, H * 0.5, H * 0.19
        col = (255, 255, 255)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), outline=col, width=16 * ss)
        d.line((cx, cy + r, cx, cy + r * 1.65), fill=col, width=16 * ss)
        d.line(
            (cx - r * 0.45, cy + r * 1.25, cx + r * 0.45, cy + r * 1.25),
            fill=col,
            width=16 * ss,
        )
        for sx, sy in (
            (W * 0.15, H * 0.22),
            (W * 0.85, H * 0.22),
            (W * 0.18, H * 0.78),
            (W * 0.82, H * 0.78),
        ):
            star(d, sx, sy, H * 0.055, (255, 214, 102))
    elif fid == 342:  # Ni-Wakati Sports FC: green/black/gold
        d.rectangle((0, 0, W, H), fill=(11, 88, 54))
        d.polygon([(0, 0), (W * 0.42, 0), (W * 0.22, H), (0, H)], fill=(18, 18, 20))
        d.polygon([(W * 0.58, 0), (W, 0), (W, H), (W * 0.78, H)], fill=(242, 190, 42))
        cx, cy, r = W * 0.5, H * 0.5, H * 0.2
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(255, 255, 255))
        f = font(int(H * 0.17))
        txt = "NW"
        tb = d.textbbox((0, 0), txt, font=f)
        d.text(
            (cx - (tb[2] - tb[0]) / 2 - tb[0], cy - (tb[3] - tb[1]) / 2 - tb[1]),
            txt,
            font=f,
            fill=(11, 88, 54),
        )
    elif fid == 352:  # SNBM: Mexican tricolor + SNBM ball badge
        for i, col in enumerate(((0, 104, 71), (255, 255, 255), (206, 17, 38))):
            d.rectangle((i * W // 3, 0, (i + 1) * W // 3, H), fill=col)
        cx, cy, r = W * 0.5, H * 0.5, H * 0.19
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(20, 20, 24))
        d.ellipse(
            (cx - r * 0.76, cy - r * 0.76, cx + r * 0.76, cy + r * 0.76),
            outline=(255, 255, 255),
            width=8 * ss,
        )
        f = font(int(H * 0.1))
        txt = "SNBM"
        tb = d.textbbox((0, 0), txt, font=f)
        d.text(
            (cx - (tb[2] - tb[0]) / 2 - tb[0], cy - (tb[3] - tb[1]) / 2 - tb[1]),
            txt,
            font=f,
            fill=(255, 255, 255),
        )
    else:
        raise ValueError(fid)
    return im.resize((960, 640), Image.LANCZOS)


def used_flag_ids(root):
    sys.path.insert(0, str(HERE))
    import pesdb

    db = root / "common/etc/pesdb"
    raw = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    ids = set()
    for o in range(0, len(raw), 1532):
        if o + 1532 > len(raw):
            break
        ids.add((int.from_bytes(raw[o + 0x46 : o + 0x48], "little") >> 2) & 0x1FF)
    for l in (root / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines():
        if l.startswith("league "):
            m = re.search(r"\bcountry=(\d+)", l)
            if m:
                ids.add(int(m.group(1)))
    return ids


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
    flagdir = root / "common/render/symbol/flag"
    # descargar/actualizar los PNG fuente en tools/fl27_assets/flags
    ASSETS.mkdir(parents=True, exist_ok=True)
    jobs = {}
    for fid, name in WIKI.items():
        dest = ASSETS / ("%d.png" % fid)
        if not dest.exists():
            if not a.apply:
                print("faltaria descargar", fid, name)
            else:
                download_flag(fid, name, dest)
        if dest.exists():
            jobs[fid] = dest
    for fid in sorted(CUSTOM):
        jobs[fid] = ("custom", fid)
    print(
        "banderas Wikimedia:",
        len(WIKI),
        "| propias:",
        len(CUSTOM),
        "| flag_100:",
        (STABLE_FLAG / "flag_100.png").exists(),
    )
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return 0
    tmpdir = Path(r"C:/Users/viarm/AppData/Local/Temp/opencode/flags_sources")
    tmpdir.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:/FL27-backups") / ("flags-sweep-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    manifest = []
    # flag_100 desde stable1806 (todas sus variantes)
    for suf in ("", "_l", "_ll"):
        src = STABLE_FLAG / ("flag_100%s.png" % suf)
        dst = flagdir / ("flag_100%s.png" % suf)
        if src.exists() and not dst.exists():
            shutil.copy2(src, dst)
            b = dst.read_bytes()[:26]
            if b[24] != 8 or b[25] != 6:
                Image.open(dst).convert("RGBA").save(dst)
            manifest.append("copy 100 %s <- stable1806" % src.name)
    # banderas 321-361
    for fid, target in sorted(jobs.items()):
        for suf in ("", "_l", "_ll"):
            p = flagdir / ("flag_%03d%s.png" % (fid, suf))
            if p.exists():
                shutil.copy2(p, bak / p.name)
        if isinstance(target, tuple):
            src = tmpdir / ("custom_%d.png" % fid)
            custom_flag(fid).save(src)
            how = "custom"
        else:
            src = tmpdir / ("src_%d.png" % fid)
            norm_source_image(Image.open(target)).save(src)
            how = "wiki:" + src.name
        lbassets.country_flag(str(root), fid, str(src))
        manifest.append("%d %s" % (fid, how))
    (bak / "manifest.txt").write_text("\n".join(manifest) + "\n", encoding="utf-8")
    missing = sorted(
        f
        for f in used_flag_ids(root)
        if not all(
            (flagdir / ("flag_%03d%s.png" % (f, s))).exists() for s in ("", "_l", "_ll")
        )
    )
    print("escrito; respaldo:", bak, "| banderas usadas que faltan:", missing)
    if missing:
        raise SystemExit("faltan banderas: %s" % missing)
    return 0


if __name__ == "__main__":
    sys.exit(main())
