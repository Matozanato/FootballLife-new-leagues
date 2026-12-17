"""Put the game's own crest back where a numbered placeholder covers it.

    python tools/fl27_placeholder_crests.py <game dir> [--base <Team.bin>] [--backup <dir>] [--apply]
                                            [--twin <tid>=<tid> ...] [--from-variants] [--classics]

A crest pass of 2026-12-01 wrote mkcrests placeholders (a ring with the club's number or
abbreviation) as loose e_<tid>_r[_l|_ll].png files in livecpk for clubs that already have a
crest in Data/dt15_x64.cpk: FC Barcelona showed "108", Atletico Madrid "172", and the rest of
LaLiga likewise. The loose file wins over the cpk, so the real crest never shows.

This takes every crest entry of dt15_x64.cpk whose loose file in livecpk is a placeholder and,
with --apply, writes the cpk's bytes over it, after copying the placeholder to the backup
folder. Only the game's own ids (below 65536) whose name in the world's Team.bin is the same as
in the base Team.bin: dt15 also holds crests for ids the world gave to other clubs (68103 is
Al-Duhail SC in dt15 and Gladiator 1924 in the world), and those keep their placeholder.
Without --apply it only reports.

--twin <dst>=<src> (repeatable) is for a club the world holds twice, once with a crest and once
with a placeholder and no crest in the cpk: the three sizes of src's crest go over dst's
placeholder (68226 C. Leonesa takes 81752 Cultural Leonesa's). Only over a placeholder, and only
from a crest that is not one.

--from-variants is for a club of the game whose crest dt15 holds only as its light and dark
versions (_r_w, _r_b: Juventus, Sporting CP, Sao Paulo...) while livecpk has a placeholder (a
country's flag) as its main crest _r: the version that reads best on both a light and a dark
background goes over the main crest's three sizes. The game reads the light and dark versions for
such a club, so the flag may never have shown; the main crest is put right for whatever reads it.

--classics is for the classic teams the world adds ("1956 Real Madrid", "2006 Colo Colo"): each
takes the crest of today's club from CLASSICS, over whatever it showed (a flag, or another club's
crest: 2002 Real Madrid wore Suwon's). Only a club of ours (id 71578 or more) named "<year> <club>",
and only from a crest that is not a placeholder.

A national team's flag is its crest, not a placeholder: national teams are left out.
"""

import re
import shutil
import struct
import sys
import time
import unicodedata
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cpkread
import mkcrests
import pesdb

FLAG_DIR = "SiderAddons/livecpk/_FL26Fusion/common/render/symbol/flag"
TEAM_BIN = "SiderAddons/livecpk/_FL26Fusion/common/etc/pesdb/Team.bin"
BASE_TEAM_BIN = r"C:\Users\viarm\test-carpeta\pesdb\_base\Team.bin"
NATIVE_END = 0x10000
T_NATIONAL = 0x53
VARIANTS = ("_r_w", "_r_b")
CREST = re.compile(r"symbol/flag/(e_(\d{6})_r(?:_[lwb][^/]*)?\.png)$")


def national_ids(path):
    """the ids of the national teams of a Team.bin"""
    raw = pesdb.wesys_unpack(Path(path).read_bytes())
    return {struct.unpack_from("<I", raw, o + mkcrests.ID_OFF)[0]
            for o in range(0, len(raw) - mkcrests.REC + 1, mkcrests.REC) if raw[o + T_NATIONAL] & 0x80}


def team_names(path):
    raw = pesdb.wesys_unpack(Path(path).read_bytes())
    out = {}
    for o in range(0, len(raw) - mkcrests.REC + 1, mkcrests.REC):
        r = raw[o:o + mkcrests.REC]
        out[struct.unpack_from("<I", r, mkcrests.ID_OFF)[0]] = \
            r[mkcrests.NAME_OFF:mkcrests.NAME_OFF + mkcrests.NAME_LEN].split(b"\0")[0].decode("utf-8", "replace")
    return out


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def samples(im):
    """(ring, fill) pixels of a mkcrests placeholder's layout, away from its label: the ring (from
    4% to 12% of the size in) at the top, the bottom and the four diagonals, the fill above and
    below the label"""
    w = im.size[0]
    px = im.load()
    mid, d = w * 0.42, w * 0.42 * 0.7071
    c = w / 2
    ring = [(c, c - mid), (c, c + mid), (c - d, c - d), (c + d, c - d), (c - d, c + d), (c + d, c + d)]
    fill = [(c, w * 0.2), (c, w * 0.8)]
    def at(pts):
        return [px[min(w - 1, int(x)), min(w - 1, int(y))] for x, y in pts]
    return at(ring), at(fill)


def is_placeholder(img, tid, tol=14):
    """True when img is mkcrests.crest(tid, ...): transparent corners, the ring and the fill in
    the colours mkcrests gives that id"""
    im = img.convert("RGBA")
    w = im.size[0]
    px = im.load()
    if px[1, 1][3] > 10 or px[w - 2, w - 2][3] > 10:
        return False
    ring, fill, _ = mkcrests.colours(tid)
    ring_at, fill_at = samples(im)
    def close(p, c):
        return all(abs(a - b) <= tol for a, b in zip(p[:3], c))
    return all(close(p, ring) for p in ring_at) and all(close(p, fill) for p in fill_at)


def is_any_placeholder(img, tol=0.06):
    """True when img is a mkcrests placeholder of any id: transparent corners, a ring and a fill of
    one hue, the ring at mkcrests' saturation 0.62 / value 0.55, the fill at 0.42 / 0.93 (a crest
    copied from another club's placeholder passes is_placeholder(img, its own id) but not this)"""
    import colorsys
    im = img.convert("RGBA")
    w = im.size[0]
    px = im.load()
    if px[1, 1][3] > 10 or px[w - 2, w - 2][3] > 10:
        return False
    ring, fill = samples(im)
    if any(p[3] < 250 for p in ring + fill):
        return False
    hsv = [colorsys.rgb_to_hsv(*(c / 255 for c in p[:3])) for p in ring + fill]
    hues = [h for h, _s, _v in hsv]
    if max(hues) - min(hues) > tol and not (max(hues) > 1 - tol and min(hues) < tol):
        return False
    ok_ring = all(abs(sv[1] - 0.62) <= tol and abs(sv[2] - 0.55) <= tol for sv in hsv[:len(ring)])
    ok_fill = all(abs(sv[1] - 0.42) <= tol and abs(sv[2] - 0.93) <= tol for sv in hsv[len(ring):])
    return ok_ring and ok_fill


def is_shield(img, tol=24):
    """True when img is a shieldcrest.shield() (a shield in the shirt's colours with the short name
    on a scroll): the scroll sticks out past both sides of the shield (5% to 12% and 88% to 95%
    across, 47% to 66% down) with nothing above or below it there"""
    im = img.convert("RGBA")
    w = im.size[0]
    px = im.load()
    def at(x, y):
        return px[min(w - 1, int(w * x)), min(w - 1, int(w * y))]
    clear = [at(0.02, 0.02), at(0.98, 0.02), at(0.02, 0.56), at(0.98, 0.56),
             at(0.08, 0.30), at(0.92, 0.30), at(0.08, 0.80), at(0.92, 0.80),
             at(0.10, 0.44), at(0.90, 0.44), at(0.10, 0.69), at(0.90, 0.69)]
    if any(p[3] > 10 for p in clear):
        return False
    bar = [at(0.065, 0.50), at(0.065, 0.63), at(0.935, 0.50), at(0.935, 0.63)]
    if any(p[3] < 245 for p in bar):
        return False
    return all(sum(abs(a - b) for a, b in zip(p[:3], bar[0][:3])) <= tol for p in bar)


def is_flag(img, tol=12):
    """True when img is a country's flag standing in for a crest: a 3:2 box (1% to 99% across, 16% to
    84% down) with a light grey frame all round (222,222,222 at w/32 thick), which no crest has"""
    im = img.convert("RGBA")
    w = im.size[0]
    bb = im.getchannel("A").getbbox()
    if not bb:
        return False
    want = (w / 128.0, 20 * w / 128.0, 127 * w / 128.0, 108 * w / 128.0)
    if any(abs(a - b) > max(2, w / 64.0) for a, b in zip(bb, want)):
        return False
    x0, y0, x1, y1 = bb[0], bb[1], bb[2] - 1, bb[3] - 1
    px = im.load()
    pts = []
    for d in (0, max(1, w // 128)):
        for k in range(1, 16):
            x = x0 + (x1 - x0) * k // 16
            y = y0 + (y1 - y0) * k // 16
            pts += [px[x, y0 + d], px[x, y1 - d], px[x0 + d, y], px[x1 - d, y]]
    if any(p[3] < 250 for p in pts):
        return False
    ref = pts[0]
    return min(ref[:3]) >= 180 and all(abs(p[c] - ref[c]) <= tol for p in pts for c in range(3))


def is_generated(img, tid):
    """a placeholder of any kind: mkcrests' ring (this id's or another's), shieldcrest's shield or a
    country's flag in place of the crest"""
    return is_placeholder(img, tid) or is_any_placeholder(img) or is_shield(img) or is_flag(img)


def plan(entries, flags, world, base, nationals=frozenset()):
    """[(file name, tid)] of the cpk crest entries to write over a placeholder; entries are the
    cpk paths, flags the livecpk crest folder, world/base {tid: name}"""
    from PIL import Image
    out = []
    for e in entries:
        m = CREST.search(e)
        if not m:
            continue
        fn, tid = m.group(1), int(m.group(2))
        if tid >= NATIVE_END or tid in nationals or tid not in world or tid not in base \
                or norm(world[tid]) != norm(base[tid]):
            continue
        p = flags / fn
        if p.exists() and is_generated(Image.open(p), tid):
            out.append((fn, tid))
    return out


def variant_plan(entries, flags, world, base, nationals=frozenset()):
    """{tid: [(main file, light file, dark file)]} for --from-variants: a club of the game (same
    name in the world and the base) whose main crest in livecpk is a placeholder, with no main crest
    in the cpk but its light and dark versions there"""
    from PIL import Image
    have = {m.group(1) for m in (CREST.search(e) for e in entries) if m}
    out = {}
    for tid in sorted(world):
        if tid >= NATIVE_END or tid in nationals or tid not in base or norm(world[tid]) != norm(base[tid]):
            continue
        rows = []
        for suf, _px in mkcrests.FLAG_SIZES:
            main = "e_%06d%s.png" % (tid, suf)
            size = suf[2:]
            w, b = ("e_%06d%s%s.png" % (tid, v, size) for v in VARIANTS)
            p = flags / main
            if main in have or not (w in have or b in have) or not p.exists():
                continue
            if is_generated(Image.open(p), tid):
                rows.append((main, w if w in have else None, b if b in have else None))
        if rows:
            out[tid] = rows
    return out


CLASSIC = re.compile(r"^(?:19|20)\d\d (.+)$")
CLASSICS = {
    "Real Madrid": 109, "FC Barcelona": 108, "Atlético de Madrid": 172, "Valencia": 110, "Sevilla FC": 265,
    "Villarreal": 267, "Deportivo La Coruña": 111, "Manchester United": 100, "Manchester City": 173,
    "Arsenal": 101, "Chelsea": 102, "Liverpool": 103, "AC Milan": 121, "Inter de Milán": 119, "Juventus": 120,
    "Napoli": 327, "AS Roma": 125, "SS Lazio": 122, "Parma": 123, "Bayern Múnich": 127, "Borussia Dortmund": 126,
    "Borussia Mönchengladbach": 225, "Hamburgo": 129, "Bayer Leverkusen": 128, "Schalke 04": 184,
    "Wolfsburgo": 67571, "Ajax": 116, "PSV Eindhoven": 118, "Benfica": 191, "Porto": 192, "Paris Saint-Germain": 114,
    "Olympique de Marsella": 113, "Olympique de Lyon": 181, "Mónaco": 112, "Galatasaray": 130,
    "Estrella Roja de Belgrado": 1223, "Peñarol": 1263, "Nacional": 1262, "Boca Juniors": 139, "River Plate": 138,
    "Independiente": 1240, "Estudiantes": 1238, "San Lorenzo": 1243, "Vélez Sarsfield": 1244, "Santos": 1254,
    "São Paulo": 1255, "Palmeiras": 137, "Corinthians": 1247, "Cruzeiro": 274, "Grêmio": 1250,
    "Internacional": 1252, "Atlético Mineiro": 1245, "Vasco da Gama": 136, "Atlético Nacional": 2193,
    "Millonarios": 1258, "América de Cali": 1257, "Once Caldas": 2284, "Colo Colo": 1256,
    "Universidad de Chile": 2209, "Universidad Católica": 2191, "Olimpia": 1261, "Bolívar": 2283, "LDU Quito": 1907,
    "Sporting Cristal": 2216, "América de México": 1264, "Deportivo Guadalajara": 82906, "Tigres": 1782,
    "Al Ahly": 9029, "Al Hilal": 1489, "Urawa Red Diamonds": 147,
}


def classic_plan(world, flags):
    """([(dst file, src file)], [unmatched "<year> <club>" names]) for --classics: each size where a
    classic team's crest is not already today's club's, from a crest that is not a placeholder"""
    from PIL import Image
    out, unmatched = [], []
    for tid in sorted(world):
        m = CLASSIC.match(world[tid])
        if tid < mkcrests.FIRST_OURS or not m:
            continue
        src = CLASSICS.get(m.group(1))
        if src is None:
            unmatched.append((tid, world[tid]))
            continue
        for suf, _px in mkcrests.FLAG_SIZES:
            d, s = flags / ("e_%06d%s.png" % (tid, suf)), flags / ("e_%06d%s.png" % (src, suf))
            if not s.exists() or is_generated(Image.open(s), src):
                continue
            if d.exists() and d.read_bytes() == s.read_bytes():
                continue
            out.append((d.name, s.name))
    return out, unmatched


def legibility(img):
    """how well a crest reads on both a white and a black background: the smaller of the two mean
    brightness gaps between its pixels and the background, weighed by their opacity"""
    im = img.convert("RGBA").resize((64, 64))
    tot = on_w = on_b = 0.0
    for r, g, b, a in im.getdata():
        if a < 16:
            continue
        luma = 0.299 * r + 0.587 * g + 0.114 * b
        tot += a
        on_w += a * (255 - luma)
        on_b += a * luma
    return min(on_w, on_b) / tot if tot else 0.0


def pick_variant(light, dark):
    """"light" or "dark": the version of a crest that reads best as the main crest"""
    if light is None or dark is None:
        return "light" if dark is None else "dark"
    return "light" if legibility(light) >= legibility(dark) else "dark"


def twin_plan(pairs, flags):
    """[(dst file, src file)] for --twin: each size where dst's file is a placeholder and src's
    file is a crest of its own"""
    from PIL import Image
    out = []
    for dst, src in pairs:
        for suf, _px in mkcrests.FLAG_SIZES:
            d, s = flags / ("e_%06d%s.png" % (dst, suf)), flags / ("e_%06d%s.png" % (src, suf))
            if d.exists() and s.exists() and is_generated(Image.open(d), dst) \
                    and not is_generated(Image.open(s), src):
                out.append((d.name, s.name))
    return out


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("--"):
        print(__doc__)
        return 1
    game = Path(a[0])
    def opt(name, default):
        return a[a.index(name) + 1] if name in a else default
    apply_ = "--apply" in a
    flags = game / FLAG_DIR
    cpk = game / "Data/dt15_x64.cpk"
    world = team_names(game / TEAM_BIN)
    nationals = national_ids(game / TEAM_BIN)
    base = team_names(opt("--base", BASE_TEAM_BIN))
    entries = cpkread.names(str(cpk))
    if "--from-variants" in a:
        return from_variants(game, cpk, flags, entries, world, base, nationals, apply_, opt)
    if "--classics" in a:
        return classics(flags, world, apply_, opt)
    todo = plan(entries, flags, world, base, nationals)
    pairs = [tuple(int(x) for x in a[i + 1].split("=")) for i, v in enumerate(a) if v == "--twin"]
    twins = twin_plan(pairs, flags)
    for dst, src in pairs:
        print("  twin %6d %s <- %6d %s" % (dst, world.get(dst, "?"), src, world.get(src, "?")))
    print("twin crests over a placeholder: %d file(s)" % len(twins))
    clubs = sorted({t for _f, t in todo})
    print("placeholders over a dt15 crest: %d file(s), %d club(s)" % (len(todo), len(clubs)))
    for t in clubs:
        print("  %6d %s" % (t, world[t]))
    if not apply_ or not (todo or twins):
        print("(sin aplicar)" if not apply_ else "nothing to do")
        return 0
    backup = Path(opt("--backup", r"D:\FL27-backups\escudos-provisionales-%s" % time.strftime("%Y%m%d-%H%M%S")))
    backup.mkdir(parents=True, exist_ok=True)
    for dst, src in twins:
        shutil.copy2(flags / dst, backup / dst)
        shutil.copyfile(flags / src, flags / dst)
    if twins:
        print("written %d twin crest file(s)" % len(twins))
    if not todo:
        return 0
    staging = backup / "dt15"
    n = cpkread.extract(str(cpk), str(staging), [fn[:-4] for fn, _t in todo])
    got = {p.name: p for p in staging.rglob("e_*.png")}
    written = 0
    for fn, _t in todo:
        src = got.get(fn)
        if not src or src.read_bytes()[:4] != b"\x89PNG":
            print("not in the cpk as a PNG, kept:", fn)
            continue
        shutil.copy2(flags / fn, backup / fn)
        shutil.copyfile(src, flags / fn)
        written += 1
    print("extracted %d, written %d over placeholders; the placeholders are in %s" % (n, written, backup))
    return 0


def classics(flags, world, apply_, opt):
    todo, unmatched = classic_plan(world, flags)
    teams = sorted({int(d[2:8]) for d, _s in todo})
    print("classic teams given today's club's crest: %d file(s), %d team(s)" % (len(todo), len(teams)))
    for t in teams:
        src = int(next(s for d, s in todo if int(d[2:8]) == t)[2:8])
        print("  %6d %-28s <- %6d %s" % (t, world[t], src, world.get(src, "?")))
    for t, n in unmatched:
        print("  no club for %6d %s" % (t, n))
    if not apply_ or not todo:
        print("(sin aplicar)" if not apply_ else "nothing to do")
        return 0
    backup = Path(opt("--backup", r"D:\FL27-backups\escudos-clasicos-%s" % time.strftime("%Y%m%d-%H%M%S")))
    backup.mkdir(parents=True, exist_ok=True)
    for dst, src in todo:
        if (flags / dst).exists():
            shutil.copy2(flags / dst, backup / dst)
        shutil.copyfile(flags / src, flags / dst)
    print("written %d crest file(s); what they showed before is in %s" % (len(todo), backup))
    return 0


def from_variants(game, cpk, flags, entries, world, base, nationals, apply_, opt):
    from PIL import Image
    todo = variant_plan(entries, flags, world, base, nationals)
    print("main crests that are a placeholder over a light/dark crest of the cpk: %d file(s), %d club(s)"
          % (sum(len(r) for r in todo.values()), len(todo)))
    for t in todo:
        print("  %6d %s" % (t, world[t]))
    if not apply_ or not todo:
        print("(sin aplicar)" if not apply_ else "nothing to do")
        return 0
    backup = Path(opt("--backup", r"D:\FL27-backups\escudos-variantes-dt15-%s" % time.strftime("%Y%m%d-%H%M%S")))
    backup.mkdir(parents=True, exist_ok=True)
    staging = backup / "dt15"
    want = sorted({f[:-4] for rows in todo.values() for _m, w, b in rows for f in (w, b) if f})
    cpkread.extract(str(cpk), str(staging), want)
    got = {p.name: p for p in staging.rglob("e_*.png")}
    written = 0
    for t, rows in todo.items():
        ref = rows[-1]
        pick = pick_variant(Image.open(got[ref[1]]) if ref[1] in got else None,
                            Image.open(got[ref[2]]) if ref[2] in got else None)
        for main, w, b in rows:
            src = got.get(w if pick == "light" else b) or got.get(b if pick == "light" else w)
            if not src or src.read_bytes()[:4] != b"\x89PNG":
                print("not in the cpk as a PNG, kept:", main)
                continue
            shutil.copy2(flags / main, backup / main)
            shutil.copyfile(src, flags / main)
            written += 1
        print("  %6d %s: %s" % (t, world[t], "clara" if pick == "light" else "oscura"))
    print("written %d main crest file(s) from the light/dark crests; the placeholders are in %s" % (written, backup))
    return 0


if __name__ == "__main__":
    sys.exit(main())
