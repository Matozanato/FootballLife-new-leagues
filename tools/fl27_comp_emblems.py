"""Sustituye los emblemas placeholder de competiciones y copas por logos reales.

    python tools/fl27_comp_emblems.py --root <livecpk world> [--apply]

Lee tools/fl27_assets/competition_emblems/emblems.json (cid -> master 512 RGBA
en tools/fl27_assets/competition_emblems/) y escribe las seis variantes
emb_<cid>_{l,ll,b_l,b_ll,w_l,w_ll}.png en common/render/symbol/emblemLc,
respaldando antes las anteriores en D:/FL27-backups/comp-emblems-<stamp>/.

_l/_ll son el logo a color 256/512; _b_l/_b_ll y _w_l/_w_ll son sus versiones
de alto contraste oscura/clara para fondos claros/oscuros.  Comprueba que todo
queda en PNG RGBA de 8 bits y que _ll coincide con el master.
"""

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "fl27_assets" / "competition_emblems"
MANIFEST = ASSETS / "emblems.json"
SUFS = (
    ("_l", 256, "color"),
    ("_ll", 512, "color"),
    ("_b_l", 256, "b"),
    ("_b_ll", 512, "b"),
    ("_w_l", 256, "w"),
    ("_w_ll", 512, "w"),
)


def load_manifest():
    if not MANIFEST.exists():
        raise SystemExit("falta %s" % MANIFEST)
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def png_rgba8(path):
    b = Path(path).read_bytes()[:26]
    return len(b) >= 26 and b[:8] == b"\x89PNG\r\n\x1a\n" and b[24] == 8 and b[25] == 6


def is_line_art(im):
    al = im.getchannel("A")
    bb = al.point(lambda v: 255 if v > 8 else 0).getbbox()
    if not bb:
        return True
    w = bb[2] - bb[0]
    h = bb[3] - bb[1]
    hist = al.histogram()
    opq = sum(hist[201:])
    return (opq / (w * h)) < 0.55


def mono(im, mode, line_art):
    im = im.convert("RGBA")
    w, h = im.size
    px = im.load()
    dark = (18, 18, 22)
    light = (248, 248, 252)
    if line_art:
        col = dark if mode == "b" else light
        for y in range(h):
            for x in range(w):
                r, g, b, a = px[x, y]
                if a:
                    px[x, y] = col + (a,)
        return im
    lo, hi = 0.45, 0.75
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if not a:
                continue
            lum = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
            t = max(0.0, min(1.0, (lum - lo) / (hi - lo)))
            if mode == "b":
                c = tuple(round(dark[i] + (light[i] - dark[i]) * t) for i in range(3))
            else:
                c = tuple(round(light[i] + (dark[i] - light[i]) * t) for i in range(3))
            px[x, y] = c + (a,)
    return im


def make_variants(master):
    im = master.convert("RGBA")
    if im.size != (512, 512):
        raise SystemExit("el master debe ser 512x512: %r" % (im.size,))
    line = is_line_art(im)
    b = mono(im, "b", line)
    w = mono(im, "w", line)
    out = {}
    for suf, px, mode in SUFS:
        base = {"color": im, "b": b, "w": w}[mode]
        out[suf] = base if px == 512 else base.resize((px, px), Image.LANCZOS)
    return out


def verify(root, manifest=None):
    manifest = manifest or load_manifest()
    d = root / "common/render/symbol/emblemLc"
    for cid, e in manifest.items():
        master = Image.open(ASSETS / e["master"]).convert("RGBA")
        for suf, px, _mode in SUFS:
            p = d / ("emb_%04d%s.png" % (int(cid), suf))
            if not p.exists():
                raise AssertionError("falta %s" % p)
            if not png_rgba8(p):
                raise AssertionError("no RGBA8: %s" % p)
            im = Image.open(p)
            if im.size != (px, px):
                raise AssertionError("tamano %r: %s" % (im.size, p))
            if suf == "_ll" and im.convert("RGBA").tobytes() != master.tobytes():
                raise AssertionError("_ll no coincide con master: %s" % p)
    return len(manifest)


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
    manifest = load_manifest()
    d = root / "common/render/symbol/emblemLc"
    print("competiciones/copas con logo real: %d cid" % len(manifest))
    for e in manifest.values():
        mp = ASSETS / e["master"]
        if not mp.exists():
            raise SystemExit("falta master %s" % mp)
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return 0
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path("D:/FL27-backups") / ("comp-emblems-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    cache = {}
    written = []
    try:
        for cid_s, e in manifest.items():
            cid = int(cid_s)
            mfn = e["master"]
            if mfn not in cache:
                cache[mfn] = make_variants(Image.open(ASSETS / mfn))
            variants = cache[mfn]
            for suf, px, _mode in SUFS:
                dst = d / ("emb_%04d%s.png" % (cid, suf))
                if dst.exists():
                    shutil.copy2(dst, bak / dst.name)
                variants[suf].save(dst)
                written.append(dst)
        n = verify(root, manifest)
        (bak / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        print(
            "escrito y verificado: %d cid (%d archivos). respaldo: %s"
            % (n, len(written), bak)
        )
        return 0
    except Exception:
        for p in written:
            old = bak / p.name
            if old.exists():
                shutil.copy2(old, p)
        raise


if __name__ == "__main__":
    sys.exit(main())
