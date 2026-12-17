"""Argentina's own emblems, drawn here in the game's look (flat, a dark outline, a gradient, a short word -- as the LPF's and the generic league shields):
the Torneo Argentino del Interior, the Torneo Regional Amateur (the eight regions) and the Recopa de Campeones.  python -I make_emblems.py
-> data/logos/interior_gv.png, regional_gv.png, recopa_gv.png (1024 px, transparent)."""
import math, os
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "logos")
S = 2048          # the drawing size, shrunk to 1024
NAVY, DEEP = (16, 33, 82), (8, 17, 52)
CEL1, CEL2 = (126, 212, 244), (60, 160, 226)
GOLD1, GOLD2 = (255, 226, 120), (240, 168, 40)
WHITE = (255, 255, 255)
FONT = r"C:\Windows\Fonts\bahnschrift.ttf"


def font(px, var=b"Bold SemiCondensed"):
    f = ImageFont.truetype(FONT, px)
    try:
        f.set_variation_by_name(var)
    except Exception:
        pass
    return f


def canvas():
    return Image.new("RGBA", (S, S), (0, 0, 0, 0))


def mask(fn):
    m = Image.new("L", (S, S), 0)
    fn(ImageDraw.Draw(m))
    return m


def fill(img, m, top, bottom=None, y0=0, y1=S):
    """paint the mask m with a vertical gradient top->bottom between y0 and y1"""
    bottom = bottom or top
    g = Image.new("RGBA", (S, S))
    gd = ImageDraw.Draw(g)
    for y in range(S):
        t = min(1, max(0, (y - y0) / max(1, y1 - y0)))
        gd.line([(0, y), (S, y)], fill=tuple(int(top[i] + (bottom[i] - top[i]) * t) for i in range(3)) + (255,))
    g.putalpha(ImageChops.multiply(g.split()[3], m))
    img.alpha_composite(g)


def shield_pts(cx, top, bottom, half, shoulder=0.30, n=40):
    """a heater shield: straight top, straight sides down to `shoulder`, then a curve to the point"""
    h = bottom - top
    ys = top + h * shoulder
    pts = [(cx - half, top), (cx + half, top), (cx + half, ys)]
    for i in range(1, n + 1):          # right side: quadratic bezier to the point
        t = i / n
        x = (1 - t) ** 2 * (cx + half) + 2 * (1 - t) * t * (cx + half * 0.95) + t * t * cx
        y = (1 - t) ** 2 * ys + 2 * (1 - t) * t * (ys + (bottom - ys) * 0.78) + t * t * bottom
        pts.append((x, y))
    for i in range(n - 1, -1, -1):     # left side mirrored
        pts.append((2 * cx - pts[3 + i][0], pts[3 + i][1]))
    return pts


def inset(pts, cx, cy, k):
    return [(cx + (x - cx) * k, cy + (y - cy) * k) for x, y in pts]


def text_c(draw, xy, s, f, fillc, stroke=0, strokec=None):
    draw.text(xy, s, font=f, fill=fillc, anchor="mm", stroke_width=stroke, stroke_fill=strokec)


def sun(img, cx, cy, r, rays=16, ray_len=1.0):
    m = mask(lambda d: [d.polygon([(cx + math.cos(a - 0.11) * r * 1.02, cy + math.sin(a - 0.11) * r * 1.02),
                                   (cx + math.cos(a) * r * (1.0 + 0.62 * ray_len), cy + math.sin(a) * r * (1.0 + 0.62 * ray_len)),
                                   (cx + math.cos(a + 0.11) * r * 1.02, cy + math.sin(a + 0.11) * r * 1.02)], fill=255)
                        for a in (i * 2 * math.pi / rays for i in range(rays))] + [d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=255)])
    fill(img, m, GOLD1, GOLD2, cy - r * 1.6, cy + r * 1.6)


def star(d, cx, cy, r, fillc=255):
    pts = []
    for i in range(10):
        a = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.42
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    d.polygon(pts, fill=fillc)


def gloss(img, outline_m, k=0.5):
    """a soft light on the upper half of the whole emblem, inside its outline"""
    g = Image.new("L", (S, S), 0)
    gd = ImageDraw.Draw(g)
    for y in range(S // 2):
        gd.line([(0, y), (S, y)], fill=int(46 * (1 - y / (S / 2)) * k))
    g = ImageChops.multiply(g, outline_m)
    w = Image.new("RGBA", (S, S), (255, 255, 255, 0))
    w.putalpha(g)
    img.alpha_composite(w)


def finish(img, name):
    bb = img.getbbox()
    img = img.crop(bb)
    side = int(max(img.size) * 1.06)
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.paste(img, ((side - img.size[0]) // 2, (side - img.size[1]) // 2), img)
    sq = sq.resize((1024, 1024), Image.LANCZOS)
    sq.save(os.path.join(HERE, name))
    print(name, sq.size)


# ---- the Torneo Argentino del Interior: celeste-white-celeste with the sun, a deep-blue shield, the word on a band
def interior():
    img = canvas()
    cx, top, bot, half = S // 2, 250, 1850, 700
    outer = shield_pts(cx, top, bot, half)
    cy = (top + bot) / 2
    om = mask(lambda d: d.polygon(outer, fill=255))
    fill(img, om, NAVY, DEEP, top, bot)
    mid = inset(outer, cx, cy, 0.90)
    mm = mask(lambda d: d.polygon(mid, fill=255))
    fill(img, mm, CEL1, CEL2, top, bot)                    # the light rim
    inner = inset(outer, cx, cy, 0.82)
    im_ = mask(lambda d: d.polygon(inner, fill=255))
    stripes = mask(lambda d: (d.rectangle([0, 0, S, S], fill=0), d.rectangle([cx - 250, 0, cx + 250, S], fill=0)))
    fill(img, im_, CEL1, CEL2, top, bot)                   # the two celeste sides
    white = mask(lambda d: d.rectangle([cx - 250, 0, cx + 250, S], fill=255))
    fill(img, ImageChops.multiply(im_, white), WHITE, (225, 240, 250), top, bot)   # the white band
    sun(img, cx, 900, 190, 16, 1.0)
    # the word on a deep band across the lower shield
    band = mask(lambda d: d.polygon([(cx - half * 0.82, 1320), (cx + half * 0.82, 1320), (cx + half * 0.82, 1560), (cx, 1700), (cx - half * 0.82, 1560)], fill=255))
    band = ImageChops.multiply(band, im_)
    fill(img, band, NAVY, DEEP, 1320, 1700)
    d = ImageDraw.Draw(img)
    text_c(d, (cx, 1440), "INTERIOR", font(190), WHITE)
    # a ball under the band's point
    bm = mask(lambda dd: dd.ellipse([cx - 120, 1530, cx + 120, 1770], fill=255))
    bm = ImageChops.multiply(bm, om)
    fill(img, bm, WHITE, (210, 220, 235), 1530, 1770)
    star(d, cx, 1650, 56, (16, 33, 82, 255))
    # the title word on the top band
    tm = mask(lambda dd: dd.polygon([(cx - half * 0.9, top + 60), (cx + half * 0.9, top + 60), (cx + half * 0.9, 560), (cx - half * 0.9, 560)], fill=255))
    tm = ImageChops.multiply(tm, mask(lambda dd: dd.polygon(inset(outer, cx, cy, 0.95), fill=255)))
    fill(img, tm, NAVY, DEEP, top, 560)
    text_c(d, (cx, 420), "TORNEO", font(210), WHITE)
    gloss(img, om)
    finish(img, "interior_gv.png")


# ---- the Torneo Regional Amateur (v2, 27/11/2026): a chamfered shield with a gold rim, the diagonal celeste/white field, a sunburst behind its top,
#      the word in bold on a navy diagonal, a gold tag, three stars
def chamfer(cx, top, bot, half, cut=150, shoulder=0.62):
    ys = top + (bot - top) * shoulder
    return [(cx - half + cut, top), (cx + half - cut, top), (cx + half, top + cut), (cx + half, ys), (cx, bot), (cx - half, ys), (cx - half, top + cut)]


def regional():
    img = canvas()
    cx, top, bot, half = S // 2, 640, 1800, 640
    cy = (top + bot) / 2
    outer = chamfer(cx, top, bot, half)
    # the sunburst behind the top
    burst = mask(lambda d: [d.polygon([(cx, top + 120), (cx + math.cos(math.radians(a - 3.2)) * 540, top + 120 + math.sin(math.radians(a - 3.2)) * 540),
                                       (cx + math.cos(math.radians(a + 3.2)) * 540, top + 120 + math.sin(math.radians(a + 3.2)) * 540)], fill=255)
                            for a in range(196, 345, 9)])
    fill(img, burst, GOLD1, GOLD2, top - 420, top + 120)
    sunm = mask(lambda d: d.ellipse([cx - 230, top - 110, cx + 230, top + 350], fill=255))
    fill(img, sunm, GOLD1, GOLD2, top - 130, top + 370)
    om = mask(lambda d: d.polygon(outer, fill=255))
    fill(img, om, GOLD1, GOLD2, top, bot)                           # the gold rim
    nv = mask(lambda d: d.polygon(inset(outer, cx, cy, 0.955), fill=255))
    fill(img, nv, NAVY, DEEP, top, bot)
    fld = inset(outer, cx, cy, 0.885)
    im_ = mask(lambda d: d.polygon(fld, fill=255))
    cel = mask(lambda d: d.polygon([(0, 0), (S, 0), (0, S)], fill=255))
    fill(img, ImageChops.multiply(im_, cel), CEL1, CEL2, top, bot)
    wh = mask(lambda d: d.polygon([(S, 0), (S, S), (0, S)], fill=255))
    fill(img, ImageChops.multiply(im_, wh), WHITE, (205, 226, 244), top, bot)
    # the navy diagonal with gold edge lines, and the word on it
    def diag(off, h):
        return [(cx - 760, cy + off + h / 2 + 120), (cx - 760, cy + off - h / 2 + 120), (cx + 760, cy + off - h / 2 - 330), (cx + 760, cy + off + h / 2 - 330)]
    gb = ImageChops.multiply(mask(lambda d: d.polygon(diag(0, 330), fill=255)), im_)
    fill(img, gb, GOLD1, GOLD2, cy - 400, cy + 300)
    nb = ImageChops.multiply(mask(lambda d: d.polygon(diag(0, 270), fill=255)), im_)
    fill(img, nb, NAVY, DEEP, cy - 400, cy + 300)
    ang = math.degrees(math.atan2(450, 1520))
    word = Image.new("RGBA", (1700, 330), (0, 0, 0, 0))
    wd = ImageDraw.Draw(word)
    text_c(wd, (850, 165), "REGIONAL", font(240), WHITE)
    word = word.rotate(ang, expand=True, resample=Image.BICUBIC)
    img.alpha_composite(word, (cx - word.size[0] // 2, int(cy - 105 - word.size[1] // 2)))
    # a gold tag with AMATEUR in the lower field
    tag = mask(lambda d: d.polygon([(cx - 290, cy + 190), (cx + 290, cy + 190), (cx + 250, cy + 330), (cx - 250, cy + 330)], fill=255))
    tag = ImageChops.multiply(tag, im_)
    fill(img, tag, NAVY, DEEP, cy + 190, cy + 330)
    d = ImageDraw.Draw(img)
    text_c(d, (cx, cy + 262), "AMATEUR", font(112), GOLD1)
    # the three stars on the celeste corner
    sm = mask(lambda dd: [star(dd, cx - 330 + dx, cy - 330 + dy, 64) for dx, dy in ((-60, 40), (60, -20), (180, -80))])
    fill(img, sm, GOLD1, GOLD2, cy - 440, cy - 220)
    gloss(img, om, 0.7)
    finish(img, "regional_gv.png")


# ---- the Recopa de Campeones: a gold trophy on a deep roundel, a celeste ribbon with the word
def recopa():
    img = canvas()
    cx, cy, R = S // 2, 930, 760
    disc = mask(lambda d: d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=255))
    fill(img, disc, (30, 56, 130), DEEP, cy - R, cy + R)
    ring = mask(lambda d: (d.ellipse([cx - R, cy - R, cx + R, cy + R], fill=255), d.ellipse([cx - R + 54, cy - R + 54, cx + R - 54, cy + R - 54], fill=0)))
    fill(img, ring, GOLD1, GOLD2, cy - R, cy + R)
    ray = mask(lambda d: [d.polygon([(cx, cy + 40), (cx + math.cos(a - 0.07) * (R - 60), cy + 40 + math.sin(a - 0.07) * (R - 60)),
                                     (cx + math.cos(a + 0.07) * (R - 60), cy + 40 + math.sin(a + 0.07) * (R - 60))], fill=255)
                          for a in (math.radians(x) for x in range(190, 351, 20))])
    ray = ImageChops.multiply(ray, mask(lambda d: d.ellipse([cx - R + 70, cy - R + 70, cx + R - 70, cy + R - 70], fill=255)))
    r2 = Image.new("RGBA", (S, S), (126, 212, 244, 0))
    r2.putalpha(ray.point(lambda v: int(v * 0.22)))
    img.alpha_composite(r2)
    # the trophy: bowl, two handles, stem, base
    bowl = mask(lambda d: d.polygon([(cx - 270, 560), (cx + 270, 560), (cx + 230, 860), (cx + 120, 1010), (cx - 120, 1010), (cx - 230, 860)], fill=255))
    bowl = bowl.filter(ImageFilter.GaussianBlur(10)).point(lambda v: 255 if v > 128 else 0)
    handles = mask(lambda d: (d.ellipse([cx - 400, 580, cx - 190, 840], outline=255, width=48), d.ellipse([cx + 190, 580, cx + 400, 840], outline=255, width=48)))
    stem = mask(lambda d: (d.rectangle([cx - 56, 990, cx + 56, 1170], fill=255), d.polygon([(cx - 210, 1260), (cx + 210, 1260), (cx + 150, 1160), (cx - 150, 1160)], fill=255),
                           d.rectangle([cx - 240, 1260, cx + 240, 1320], fill=255)))
    cup = ImageChops.lighter(ImageChops.lighter(bowl, handles), stem)
    fill(img, cup, GOLD1, GOLD2, 560, 1320)
    shine = mask(lambda d: d.polygon([(cx - 190, 600), (cx - 120, 600), (cx - 90, 880), (cx - 150, 900)], fill=255))
    sh = Image.new("RGBA", (S, S), (255, 255, 255, 0)); sh.putalpha(ImageChops.multiply(shine, cup).point(lambda v: int(v * 0.55))); img.alpha_composite(sh)
    # the ribbon
    rib = mask(lambda d: d.polygon([(cx - 640, 1380), (cx + 640, 1380), (cx + 640, 1640), (cx - 640, 1640)], fill=255))
    tails = mask(lambda d: (d.polygon([(cx - 820, 1440), (cx - 600, 1440), (cx - 600, 1700), (cx - 820, 1700), (cx - 740, 1570)], fill=255),
                            d.polygon([(cx + 820, 1440), (cx + 600, 1440), (cx + 600, 1700), (cx + 820, 1700), (cx + 740, 1570)], fill=255)))
    fill(img, tails, CEL2, (30, 100, 180), 1440, 1700)
    fill(img, rib, CEL1, CEL2, 1380, 1640)
    edge = mask(lambda d: (d.rectangle([cx - 640, 1380, cx + 640, 1640], fill=255), d.rectangle([cx - 640, 1396, cx + 640, 1624], fill=0)))
    fill(img, edge, NAVY, DEEP, 1380, 1640)
    d = ImageDraw.Draw(img)
    text_c(d, (cx, 1514), "RECOPA", font(210), NAVY)
    pill = mask(lambda dd: dd.rounded_rectangle([cx - 470, 1690, cx + 470, 1830], radius=70, fill=255))
    fill(img, pill, NAVY, DEEP, 1690, 1830)
    text_c(d, (cx, 1762), "DE CAMPEONES", font(100, b"Bold"), WHITE)
    fill(img, mask(lambda dd: [star(dd, cx + dx, 520, 46) for dx in (-120, 0, 120)]), GOLD1, GOLD2, 470, 570)
    gloss(img, disc, 0.6)
    finish(img, "recopa_gv.png")


if __name__ == "__main__":
    interior()
    regional()
    recopa()
