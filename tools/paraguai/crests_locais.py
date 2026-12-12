r"""Fictional crests for the local clubs of the Interligas leagues (28/11/2026), v2: the look of a football club crest -- a double-framed shield / round /
Iberian badge, the club's colours in stripes, halves or a band, a football and stars, the initials on a ribbon. Flat colours, no effect, nothing of a
real club. A name draws everything by itself (zlib.crc32): the same name, the same crest on every build.

    python crests_locais.py <sheet.png>      a contact sheet of samples
"""
import math, os, sys, zlib
from PIL import Image, ImageDraw, ImageFont

FONT = r"C:\Windows\Fonts\arialbd.ttf"
PAL = [("#ffffff", "#d52b1e", "#111111"), ("#d52b1e", "#ffffff", "#111111"), ("#0b3d91", "#ffffff", "#f2c500"), ("#ffffff", "#0b3d91", "#d52b1e"),
       ("#1f8a3b", "#ffffff", "#111111"), ("#ffffff", "#1f8a3b", "#f2c500"), ("#f2c500", "#0b3d91", "#ffffff"), ("#f2c500", "#111111", "#ffffff"),
       ("#111111", "#ffffff", "#d52b1e"), ("#6a1b3a", "#ffffff", "#f2c500"), ("#6a1b3a", "#f2c500", "#ffffff"), ("#e8731a", "#111111", "#ffffff"),
       ("#1aa6b7", "#ffffff", "#0b3d91"), ("#7fb3e6", "#ffffff", "#0b3d91"), ("#d52b1e", "#0b3d91", "#ffffff"), ("#1f8a3b", "#f2c500", "#ffffff"),
       ("#0b3d91", "#d52b1e", "#ffffff"), ("#111111", "#d52b1e", "#f2c500"), ("#5b2a86", "#ffffff", "#f2c500"), ("#ffffff", "#111111", "#d52b1e")]
PATS = ("stripes", "halves", "band", "hoops", "plain", "centre")
SHAPES = ("shield", "round", "iberian")


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


def luma(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


def ink(c):
    return (20, 20, 20) if luma(c) > 150 else (250, 250, 250)


def _h(name):
    return zlib.crc32(name.encode("utf-8"))


def kit(name):
    h = _h(name)
    body, second, trim = PAL[h % len(PAL)]
    return "%s %s %s %s" % (PATS[(h >> 8) % len(PATS)], body, second, trim)


def initials(name):
    w = [x for x in name.replace("-", " ").split() if x.lower() not in ("de", "del", "la", "el", "los", "las", "y", "club", "cd", "fc")]
    return ("".join(x[0] for x in w[:3]) or name[:3]).upper()


def _outline(shape, S, inset):
    l, r, t, b = S * 0.10 + inset, S * 0.90 - inset, S * 0.06 + inset, S * 0.95 - inset
    if shape == "round":
        cx = cy = S / 2
        R = S * 0.45 - inset
        return [(cx + R * math.cos(a * math.pi / 90), cy + R * math.sin(a * math.pi / 90)) for a in range(180)]
    if shape == "iberian":                      # straight top, straight sides, a round bottom
        side = S * 0.55
        cx = S / 2
        R = (r - l) / 2
        pts = [(l, t), (r, t), (r, side)]
        for k in range(1, 41):
            a = math.pi * k / 40
            pts.append((cx + R * math.cos(a), side + (b - side) * math.sin(a)))
        return pts
    side = S * 0.48                             # the classic point
    pts = [(l, t), (S / 2, t - S * 0.02), (r, t), (r, side)]
    for k in range(1, 33):
        u = k / 32.0
        pts.append((r - (r - S / 2) * u ** 2, side + (b - side) * u))
    for k in range(31, -1, -1):
        u = k / 32.0
        pts.append((l + (S / 2 - l) * u ** 2, side + (b - side) * u))
    return pts


def _field(d, pat, S, body, second):
    d.rectangle((0, 0, S, S), fill=body)
    if pat == "stripes":
        for k in range(0, 7, 2):
            x = S * (0.10 + k * 0.8 / 7)
            d.rectangle((x, 0, x + S * 0.8 / 7, S), fill=second)
    elif pat == "hoops":
        for k in range(1, 8, 2):
            y = S * (0.06 + k * 0.9 / 8)
            d.rectangle((0, y, S, y + S * 0.9 / 8), fill=second)
    elif pat == "halves":
        d.rectangle((S / 2, 0, S, S), fill=second)
    elif pat == "band":
        d.polygon([(0, S * 0.30), (S, S * 0.12), (S, S * 0.34), (0, S * 0.52)], fill=second)
    elif pat == "centre":
        d.rectangle((S * 0.40, 0, S * 0.60, S), fill=second)


def _ball(d, cx, cy, R, fg):
    d.ellipse((cx - R, cy - R, cx + R, cy + R), fill=(250, 250, 250), outline=fg, width=max(2, int(R / 9)))
    pts = [(cx + R * 0.38 * math.cos(math.radians(a)), cy + R * 0.38 * math.sin(math.radians(a))) for a in range(-90, 270, 72)]
    d.polygon(pts, fill=fg)
    for a in range(-90, 270, 72):
        x1, y1 = cx + R * 0.38 * math.cos(math.radians(a)), cy + R * 0.38 * math.sin(math.radians(a))
        x2, y2 = cx + R * 0.80 * math.cos(math.radians(a)), cy + R * 0.80 * math.sin(math.radians(a))
        d.line((x1, y1, x2, y2), fill=fg, width=max(2, int(R / 10)))
        px, py = cx + R * 0.95 * math.cos(math.radians(a + 36)), cy + R * 0.95 * math.sin(math.radians(a + 36))
        d.ellipse((px - R * 0.16, py - R * 0.16, px + R * 0.16, py + R * 0.16), fill=fg)


def _star(d, cx, cy, R, fill):
    pts = []
    for k in range(10):
        a = math.radians(-90 + k * 36)
        rr = R if k % 2 == 0 else R * 0.42
        pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
    d.polygon(pts, fill=fill)


def crest(name, size=512):
    S = 1024
    h = _h(name)
    pat, body, second, trim = kit(name).split()
    body, second, trim = rgb(body), rgb(second), rgb(trim)
    shape = SHAPES[(h >> 16) % 3]
    emblem = (h >> 20) % 3                        # 0 football, 1 football + stars, 2 football + stars
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    for inset, col in ((0, (250, 250, 250)), (S * 0.022, (20, 20, 20)), (S * 0.040, trim)):   # the frames
        m = Image.new("L", (S, S), 0)
        ImageDraw.Draw(m).polygon(_outline(shape, S, inset), fill=255)
        img.paste(Image.new("RGBA", (S, S), col + (255,)), (0, 0), m)
    m = Image.new("L", (S, S), 0)
    ImageDraw.Draw(m).polygon(_outline(shape, S, S * 0.075), fill=255)
    field = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    _field(ImageDraw.Draw(field), pat, S, body, second)
    img.paste(field, (0, 0), m)
    d = ImageDraw.Draw(img)
    ini = initials(name)
    f = ImageFont.truetype(FONT, int(S * (0.15 if len(ini) < 3 else 0.12)))
    ribbon = (S * 0.17, S * 0.545, S * 0.83, S * 0.705)
    rc = trim if luma(trim) < 200 or luma(body) > 200 else (20, 20, 20)
    d.rectangle(ribbon, fill=rc, outline=(250, 250, 250), width=int(S * 0.012))
    d.text(((ribbon[0] + ribbon[2]) / 2, (ribbon[1] + ribbon[3]) / 2 + S * 0.004), ini, font=f, fill=ink(rc), anchor="mm")
    _ball(d, S / 2, S * 0.33, S * 0.135, (20, 20, 20))
    if emblem in (1, 2):
        for k, x in enumerate((0.36, 0.50, 0.64)):
            _star(d, S * x, S * 0.78 + (S * 0.012 if k == 1 else 0) - (S * 0.02 if shape != "shield" else 0), S * 0.045, (242, 197, 0))
    return img.resize((size, size), Image.LANCZOS)


if __name__ == "__main__":
    names = ["Sportivo Yasy", "Deportivo Cañy", "Club Cerro Porteño PF", "Atlético Itá", "Juventud Caacupé", "Nacional Villeta", "Libertad Luque",
             "San Lorenzo CG", "Defensores del Chaco", "Unión Pilar", "Rubio Ñu", "Guaraní Ypané", "Tacuary Sur", "General Díaz", "12 de Octubre",
             "Sol de Mayo", "Independiente Coronel", "Mariscal López", "Fortín Boquerón", "Primero de Marzo", "Pioneros", "Cultural Loma", "Estrella Roja", "Brasilia FC"]
    W = 6
    cell = 160
    sheet = Image.new("RGBA", (W * cell, ((len(names) + W - 1) // W) * cell), (30, 30, 30, 255))
    for i, n in enumerate(names):
        sheet.alpha_composite(crest(n, cell - 10), ((i % W) * cell + 5, (i // W) * cell + 5))
    sheet.save(sys.argv[1] if len(sys.argv) > 1 else "sheet.png")
    print("ok", len(names))
