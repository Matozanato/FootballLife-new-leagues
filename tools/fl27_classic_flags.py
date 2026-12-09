# -*- coding: utf-8 -*-
"""Golden flags for the Classic Country teams and the Chinese Taipei flag as emblem and crest.

    python tools/fl27_classic_flags.py --root <livecpk world> [--apply]

For each team of the Classic Country leagues (comps 3355-3358) it finds the senior national team of
the same country by name (the fused world numbers countries differently from the Classic teams'
stored fid, so Argentina Classics carried Puerto Rico's fid), puts the right fid in Team.bin, and
writes e_<team>_r[_l|_ll].png: the game's own flag (flag_<fid>[_l|_ll].png) inside a gold frame.
Yugoslavia and USSR have no flag in the game and are drawn. China Taipei (team 81920, league 2083)
gets Taiwan's flag as crest (e_081920) and as emblem (emb_2083).
Backs up everything it touches under D:\\FL27-backups\\classic-flags-<stamp>.
"""

import argparse
import collections
import math
import re
import shutil
import struct
import sys
import time
import unicodedata
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import lbassets
import pesdb

COMPS = (3355, 3356, 3357, 3358)
TAIPEI_TEAM, TAIPEI_CID, TAIPEI_FID = 81920, 2083, 298
ALT = {
    "paisesbajos": "netherlands", "bosniayherzegovina": "bosniaandherzegovina", "bruneiclassics": "bruneidarussalam",
    "yugoslavia": None, "urss": None, "birmaniamyanmar": "myanmar", "birmania": "myanmar",
    "republicademocraticadelcongo": "congodr", "brunei": "bruneidarussalam", "timororiental": "timorleste",
    "costademarfil": "cotedivoire", "caboverde": "caboverde", "emiratosarabesunidos": "unitedarabemirates",
    "arabiasaudita": "saudiarabia", "estadosunidos": "unitedstates", "nuevazelanda": "newzealand",
    "coreadelsur": "southkorea", "republicachecas": "czechrepublic", "republicachecaclassics": "czechrepublic",
    "republicacheca": "czechrepublic", "bangladeses": "bangladesh", "banglades": "bangladesh", "catar": "qatar", "guineabisau": "guineabissau", "republicacentroafricana": "centralafricanrepublic",
}
DRAWN = {"yugoslavia": "yugoslavia", "urss": "ussr"}
SS = 2


def nz(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def cs(b):
    return b.split(b"\0")[0].decode("utf-8", "replace")


def teams_of(raw):
    out = {}
    for o in range(0, len(raw), 1532):
        tid = struct.unpack_from("<I", raw, o + 8)[0]
        out[tid] = dict(o=o, en=cs(raw[o + 0x170:o + 0x170 + 70]), es=cs(raw[o + 0x09E:o + 0x09E + 70]),
                        fid=(struct.unpack_from("<H", raw, o + 0x46)[0] >> 2) & 0x1FF, nat=bool(raw[o + 0x53] & 0x80))
    return out


def senior_index(T):
    idx = collections.defaultdict(list)
    for t, d in T.items():
        if not d["nat"] or not d["en"] or re.search(r"classics|sub-?\d\d|\bu\d\d\b", d["en"], re.I):
            continue
        for k in (d["es"], d["en"]):
            if k:
                idx[nz(k)].append(t)
    return idx


def fit_gradient(w, h, stops, angle=135):
    a = math.radians(angle)
    dx, dy = math.cos(a), math.sin(a)
    img = Image.new("RGB", (w, h))
    px = img.load()
    span = abs(dx) * w + abs(dy) * h
    for y in range(h):
        for x in range(w):
            t = ((x - w / 2) * dx + (y - h / 2) * dy) / span + 0.5
            t = min(1.0, max(0.0, t))
            for i in range(len(stops) - 1):
                t0, c0 = stops[i]
                t1, c1 = stops[i + 1]
                if t <= t1:
                    u = (t - t0) / (t1 - t0) if t1 > t0 else 0
                    px[x, y] = tuple(int(c0[k] + (c1[k] - c0[k]) * u) for k in range(3))
                    break
    return img


GOLD = [(0.0, (255, 246, 190)), (0.28, (236, 190, 52)), (0.55, (168, 116, 12)), (0.78, (240, 206, 96)), (1.0, (176, 124, 16))]


def game_flag(root, fid, px):
    suf = {128: "", 256: "_l", 512: "_ll"}[px]
    im = Image.open(root / "common/render/symbol/flag" / ("flag_%03d%s.png" % (fid, suf))).convert("RGBA")
    box = im.split()[3].getbbox()
    im = im.crop(box)
    k = max(2, round(im.width * 16 / 504))
    return im.crop((k, k, im.width - k, im.height - k))


def star(draw, cx, cy, r, fill, outline=None, w=0):
    pts = []
    for i in range(10):
        rr = r if i % 2 == 0 else r * 0.42
        a = -math.pi / 2 + i * math.pi / 5
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    draw.polygon(pts, fill=fill, outline=outline, width=w)


def drawn_flag(kind, w=472, h=320):
    s = 2
    im = Image.new("RGBA", (w * s, h * s))
    d = ImageDraw.Draw(im)
    if kind == "yugoslavia":
        b = h * s // 3
        d.rectangle((0, 0, w * s, b), fill=(12, 64, 118))
        d.rectangle((0, b, w * s, 2 * b), fill=(255, 255, 255))
        d.rectangle((0, 2 * b, w * s, h * s), fill=(198, 54, 60))
        star(d, w * s / 2, h * s / 2, h * s * 0.2, (198, 54, 60), (255, 215, 0), 5 * s)
    else:
        d.rectangle((0, 0, w * s, h * s), fill=(204, 0, 0))
        gold = (255, 215, 0)
        star(d, w * s * 0.14, h * s * 0.2, h * s * 0.09, gold)
        cx, cy, r = w * s * 0.3, h * s * 0.5, h * s * 0.27
        d.arc((cx - r, cy - r, cx + r, cy + r), 200, 20, fill=gold, width=int(r * 0.2))
        d.line((cx - r * 0.7, cy + r * 0.9, cx + r * 0.8, cy - r * 0.8), fill=gold, width=int(r * 0.1))
        d.polygon([(cx + r * 0.35, cy - r * 0.55), (cx + r * 0.95, cy - r * 0.95), (cx + r * 1.05, cy - r * 0.75),
                   (cx + r * 0.55, cy - r * 0.38)], fill=gold)
    return im.resize((w, h), Image.LANCZOS)


def golden(flag, size=512):
    c = size * SS
    fw = int(c * 0.86)
    fh = round(flag.height * fw / flag.width)
    fh = min(fh, int(c * 0.66))
    fw = round(flag.width * fh / flag.height) if fh == int(c * 0.66) else fw
    flag = flag.resize((fw, fh), Image.LANCZOS)
    pad = int(c * 0.045)
    ow, oh = fw + 2 * pad, fh + 2 * pad
    ox, oy = (c - ow) // 2, (c - oh) // 2
    canvas = Image.new("RGBA", (c, c), (0, 0, 0, 0))
    shadow = Image.new("RGBA", (c, c), (0, 0, 0, 0))
    ImageDraw.Draw(shadow).rounded_rectangle((ox + 6 * SS, oy + 8 * SS, ox + ow + 6 * SS, oy + oh + 8 * SS),
                                             radius=int(c * 0.05), fill=(0, 0, 0, 110))
    canvas.alpha_composite(shadow.filter(ImageFilter.GaussianBlur(7 * SS)))
    mask = Image.new("L", (c, c), 0)
    ImageDraw.Draw(mask).rounded_rectangle((ox, oy, ox + ow, oy + oh), radius=int(c * 0.05), fill=255)
    gold = fit_gradient(ow, oh, GOLD)
    layer = Image.new("RGBA", (c, c), (0, 0, 0, 0))
    layer.paste(gold, (ox, oy))
    layer.putalpha(mask)
    canvas.alpha_composite(layer)
    d = ImageDraw.Draw(canvas)
    d.rounded_rectangle((ox, oy, ox + ow, oy + oh), radius=int(c * 0.05), outline=(120, 78, 6, 255), width=2 * SS)
    ix, iy = ox + pad - 2 * SS, oy + pad - 2 * SS
    d.rectangle((ix, iy, ix + fw + 4 * SS, iy + fh + 4 * SS), fill=(110, 72, 6, 255))
    canvas.alpha_composite(Image.new("RGBA", (fw, fh), (255, 255, 255, 255)), (ox + pad, oy + pad))
    canvas.alpha_composite(flag, (ox + pad, oy + pad))
    gloss = Image.new("RGBA", (fw, fh), (0, 0, 0, 0))
    gp = gloss.load()
    for y in range(fh):
        for x in range(fw):
            t = (x / fw + y / fh) / 2
            a = int(70 * max(0.0, 1 - abs(t - 0.28) / 0.22))
            if a:
                gp[x, y] = (255, 244, 200, a)
    canvas.alpha_composite(gloss, (ox + pad, oy + pad))
    return canvas.resize((size, size), Image.LANCZOS)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    raw = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    assert pesdb.wesys_pack(raw) == (db / "Team.bin").read_bytes(), "Team.bin does not round-trip"
    T = teams_of(raw)
    idx = senior_index(T)
    er = pesdb.entry_rows(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes()))
    ents = collections.defaultdict(list)
    for e in er:
        ents[e["comp"]].append(e["team"])
    plan, miss = {}, []
    for cid in COMPS:
        for t in ents[cid]:
            base = re.sub(r"\s*Classics$", "", T[t]["en"]).strip()
            k = nz(base)
            k2 = nz(re.sub(r"\(.*?\)", "", base))
            if k2 in DRAWN or k in DRAWN:
                kd = DRAWN.get(k2) or DRAWN[k]
                plan[t] = (kd, base, {"yugoslavia": 303, "ussr": 230}[kd])
                continue
            c = idx.get(k) or idx.get(k2) or idx.get(ALT.get(k, "~")) or idx.get(ALT.get(k2, "~"))
            if c:
                plan[t] = (None, base, T[c[0]]["fid"])
            else:
                miss.append((t, base))
    print("equipos:", len(plan), "sin senior:", miss)
    if miss:
        sys.exit("hay selecciones sin pais: nada escrito")
    for t, (kind, base, fid) in sorted(plan.items())[:200]:
        print(t, base, "->", kind or fid, "(antes %d)" % T[t]["fid"])
    if not a.apply:
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path("D:/FL27-backups/classic-flags-" + stamp)
    fl = root / "common/render/symbol/flag"
    (bak / "flag").mkdir(parents=True, exist_ok=True)
    (bak / "emblemLc").mkdir(parents=True, exist_ok=True)
    shutil.copy2(db / "Team.bin", bak / "Team.bin")
    for t in list(plan) + [TAIPEI_TEAM]:
        for s in ("", "_l", "_ll"):
            p = fl / ("e_%06d_r%s.png" % (t, s))
            if p.exists():
                shutil.copy2(p, bak / "flag" / p.name)
    for p in (root / "common/render/symbol/emblemLc").glob("emb_%04d*" % TAIPEI_CID):
        shutil.copy2(p, bak / "emblemLc" / p.name)
    buf = bytearray(raw)
    for t, (kind, base, fid) in plan.items():
        if fid is not None and fid != T[t]["fid"]:
            o = T[t]["o"]
            v = struct.unpack_from("<H", buf, o + 0x46)[0]
            struct.pack_into("<H", buf, o + 0x46, (v & ~(0x1FF << 2)) | (fid << 2))
    (db / "Team.bin").write_bytes(pesdb.wesys_pack(bytes(buf)))
    for t, (kind, base, fid) in plan.items():
        for px, s in ((128, ""), (256, "_l"), (512, "_ll")):
            if kind:
                src = drawn_flag(kind)
            else:
                src = game_flag(root, fid, 512)
            golden(src, px).save(fl / ("e_%06d_r%s.png" % (t, s)))
    for px, s in ((128, ""), (256, "_l"), (512, "_ll")):
        shutil.copy2(fl / ("flag_%03d%s.png" % (TAIPEI_FID, s)), fl / ("e_%06d_r%s.png" % (TAIPEI_TEAM, s)))
    lbassets.league_logo(str(root), TAIPEI_CID, "China Taipéi", str(fl / ("flag_%03d_ll.png" % TAIPEI_FID)))
    print("hecho. respaldo:", bak)


if __name__ == "__main__":
    main()
