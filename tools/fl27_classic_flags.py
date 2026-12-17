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
    "paisesbajos": "netherlands",
    "bosniayherzegovina": "bosniaandherzegovina",
    "bruneiclassics": "bruneidarussalam",
    "yugoslavia": None,
    "urss": None,
    "birmaniamyanmar": "myanmar",
    "birmania": "myanmar",
    "republicademocraticadelcongo": "congodr",
    "brunei": "bruneidarussalam",
    "timororiental": "timorleste",
    "costademarfil": "cotedivoire",
    "caboverde": "caboverde",
    "emiratosarabesunidos": "unitedarabemirates",
    "arabiasaudita": "saudiarabia",
    "estadosunidos": "unitedstates",
    "nuevazelanda": "newzealand",
    "coreadelsur": "southkorea",
    "republicachecas": "czechrepublic",
    "republicachecaclassics": "czechrepublic",
    "republicacheca": "czechrepublic",
    "bangladeses": "bangladesh",
    "banglades": "bangladesh",
    "catar": "qatar",
    "guineabisau": "guineabissau",
    "republicacentroafricana": "centralafricanrepublic",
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
        out[tid] = dict(
            o=o,
            en=cs(raw[o + 0x170 : o + 0x170 + 70]),
            es=cs(raw[o + 0x09E : o + 0x09E + 70]),
            fid=(struct.unpack_from("<H", raw, o + 0x46)[0] >> 2) & 0x1FF,
            nat=bool(raw[o + 0x53] & 0x80),
        )
    return out


def senior_index(T):
    idx = collections.defaultdict(list)
    for t, d in T.items():
        if (
            not d["nat"]
            or not d["en"]
            or re.search(r"classics|sub-?\d\d|\bu\d\d\b", d["en"], re.I)
        ):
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


GOLD = [
    (0.0, (255, 246, 190)),
    (0.28, (236, 190, 52)),
    (0.55, (168, 116, 12)),
    (0.78, (240, 206, 96)),
    (1.0, (176, 124, 16)),
]


def game_flag(root, fid, px):
    suf = {128: "", 256: "_l", 512: "_ll"}[px]
    im = Image.open(
        root / "common/render/symbol/flag" / ("flag_%03d%s.png" % (fid, suf))
    ).convert("RGBA")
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
        d.line(
            (cx - r * 0.7, cy + r * 0.9, cx + r * 0.8, cy - r * 0.8),
            fill=gold,
            width=int(r * 0.1),
        )
        d.polygon(
            [
                (cx + r * 0.35, cy - r * 0.55),
                (cx + r * 0.95, cy - r * 0.95),
                (cx + r * 1.05, cy - r * 0.75),
                (cx + r * 0.55, cy - r * 0.38),
            ],
            fill=gold,
        )
    return im.resize((w, h), Image.LANCZOS)


GOLD_THIN = [
    (0.00, (126, 88, 16)),
    (0.10, (248, 220, 142)),
    (0.30, (194, 143, 32)),
    (0.48, (252, 234, 170)),
    (0.68, (188, 134, 24)),
    (0.88, (240, 204, 110)),
    (1.00, (112, 78, 12)),
]


def gold_gradient(w, h):
    """vertical metallic gold gradient, fast (1 px wide stretched)"""
    n = 256
    grad = Image.new("RGB", (1, n))
    px = grad.load()
    for y in range(n):
        t = y / (n - 1)
        for i in range(len(GOLD_THIN) - 1):
            t0, c0 = GOLD_THIN[i]
            t1, c1 = GOLD_THIN[i + 1]
            if t <= t1:
                u = (t - t0) / (t1 - t0) if t1 > t0 else 0.0
                px[0, y] = tuple(int(c0[k] + (c1[k] - c0[k]) * u) for k in range(3))
                break
    return grad.resize((w, h), Image.BILINEAR)


def rounded_mask(w, h, radius):
    m = Image.new("L", (w, h), 0)
    ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=radius, fill=255)
    return m


def golden(flag, size=512):
    """flag inside a fine metallic gold border (a thick thin border: ~2% per side, not a wide frame)"""
    scale = 4
    S = size * scale
    border_f = max(2, round(size * 0.022))
    outer_w_f = round(size * 0.92)
    flag_w_f = outer_w_f - 2 * border_f
    flag_h_f = round(flag.height * flag_w_f / flag.width)
    max_h_f = round(size * 0.68)
    if flag_h_f > max_h_f:
        flag_h_f = max_h_f
        flag_w_f = round(flag.width * flag_h_f / flag.height)
        outer_w_f = flag_w_f + 2 * border_f
    outer_h_f = flag_h_f + 2 * border_f
    ox = (size - outer_w_f) // 2
    oy = (size - outer_h_f) // 2
    border = border_f * scale
    fw, fh = flag_w_f * scale, flag_h_f * scale
    ow, oh = outer_w_f * scale, outer_h_f * scale
    ox *= scale
    oy *= scale
    radius = max(2, round(size * 0.026)) * scale
    inner_r = max(1, radius - border)
    canvas = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    gold = gold_gradient(ow, oh).convert("RGBA")
    gold.putalpha(rounded_mask(ow, oh, radius))
    canvas.alpha_composite(gold, (ox, oy))
    d = ImageDraw.Draw(canvas)
    # finite outer hairline and inner hairline (1 px at 128, scaled), no heavy gloss or wide frame
    edge = max(1, round(size * 0.0035)) * scale
    d.rounded_rectangle(
        (ox, oy, ox + ow - 1, oy + oh - 1),
        radius=radius,
        outline=(88, 60, 8, 255),
        width=edge,
    )
    fx, fy = ox + border, oy + border
    d.rounded_rectangle(
        (fx - edge, fy - edge, fx + fw + edge - 1, fy + fh + edge - 1),
        radius=inner_r,
        outline=(96, 66, 10, 255),
        width=edge,
    )
    fmask = rounded_mask(fw, fh, inner_r)
    fimg = flag.resize((fw, fh), Image.LANCZOS).convert("RGBA")
    a = ImageChops.multiply(fimg.getchannel("A"), fmask)
    fimg.putalpha(a)
    canvas.alpha_composite(fimg, (fx, fy))
    return canvas.resize((size, size), Image.LANCZOS)


def classic_team_ids(root, ents):
    ids = []
    wf = root / "fl26world.txt"
    if wf.exists():
        for l in wf.read_text(encoding="utf-8-sig").splitlines():
            if l.startswith("confsubteams "):
                for gg, c, f, tids in re.findall(
                    r"(\d+):(\d+):(\d+):([\d,]+)", l.split(None, 1)[1]
                ):
                    if int(gg) == 12 and int(f) in (767, 769):
                        ids.extend(int(x) for x in tids.split(",") if x)
    if not ids:
        for cid in COMPS:
            ids.extend(ents[cid])
    return sorted(set(ids))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    raw = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    assert pesdb.wesys_pack(raw) == (db / "Team.bin").read_bytes(), (
        "Team.bin does not round-trip"
    )
    T = teams_of(raw)
    idx = senior_index(T)
    er = pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    )
    ents = collections.defaultdict(list)
    for e in er:
        ents[e["comp"]].append(e["team"])
    fl = root / "common/render/symbol/flag"
    plan, miss = {}, []
    for t in classic_team_ids(root, ents):
        if t not in T:
            miss.append((t, "<no Team.bin>"))
            continue
        base = re.sub(r"\s*(?:Classics|Siglo XX)$", "", T[t]["en"]).strip()
        k = nz(base)
        k2 = nz(re.sub(r"\(.*?\)", "", base))
        if k2 in DRAWN or k in DRAWN:
            kd = DRAWN.get(k2) or DRAWN[k]
            plan[t] = (kd, base, {"yugoslavia": 303, "ussr": 230}[kd])
            continue
        fid = T[t]["fid"]
        if not (fl / ("flag_%03d.png" % fid)).exists():
            c = (
                idx.get(k)
                or idx.get(k2)
                or idx.get(ALT.get(k, "~"))
                or idx.get(ALT.get(k2, "~"))
            )
            if c:
                fid = T[c[0]]["fid"]
            else:
                miss.append((t, base))
                continue
        plan[t] = (None, base, fid)
    print("equipos:", len(plan), "sin senior:", miss)
    if miss:
        sys.exit("hay selecciones sin pais: nada escrito")
    for t, (kind, base, fid) in sorted(plan.items()):
        print(t, base, "->", kind or fid, "(antes %d)" % T[t]["fid"])
    if not a.apply:
        return
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path("D:/FL27-backups/classic-flags-" + stamp)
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
    changed = False
    for t, (kind, base, fid) in plan.items():
        if fid is not None and fid != T[t]["fid"]:
            o = T[t]["o"]
            v = struct.unpack_from("<H", buf, o + 0x46)[0]
            struct.pack_into("<H", buf, o + 0x46, (v & ~(0x1FF << 2)) | (fid << 2))
            changed = True
    if changed:
        (db / "Team.bin").write_bytes(pesdb.wesys_pack(bytes(buf)))
    for t, (kind, base, fid) in plan.items():
        src512 = drawn_flag(kind) if kind else game_flag(root, fid, 512)
        for px, s in ((128, ""), (256, "_l"), (512, "_ll")):
            golden(src512, px).save(fl / ("e_%06d_r%s.png" % (t, s)))
    for px, s in ((128, ""), (256, "_l"), (512, "_ll")):
        shutil.copy2(
            fl / ("flag_%03d%s.png" % (TAIPEI_FID, s)),
            fl / ("e_%06d_r%s.png" % (TAIPEI_TEAM, s)),
        )
    lbassets.league_logo(
        str(root),
        TAIPEI_CID,
        "China Taip\u00e9i",
        str(fl / ("flag_%03d_ll.png" % TAIPEI_FID)),
    )
    print("hecho. respaldo:", bak)


if __name__ == "__main__":
    main()
