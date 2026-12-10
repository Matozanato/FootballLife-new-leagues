"""Put the game's own crest back where a numbered placeholder covers it.

    python tools/fl27_placeholder_crests.py <game dir> [--base <Team.bin>] [--backup <dir>] [--apply]
                                            [--twin <tid>=<tid> ...]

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
CREST = re.compile(r"symbol/flag/(e_(\d{6})_r(?:_[lwb][^/]*)?\.png)$")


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


def is_generated(img, tid):
    """a placeholder of any kind: mkcrests' ring (this id's or another's) or shieldcrest's shield"""
    return is_placeholder(img, tid) or is_any_placeholder(img) or is_shield(img)


def plan(entries, flags, world, base):
    """[(file name, tid)] of the cpk crest entries to write over a placeholder; entries are the
    cpk paths, flags the livecpk crest folder, world/base {tid: name}"""
    from PIL import Image
    out = []
    for e in entries:
        m = CREST.search(e)
        if not m:
            continue
        fn, tid = m.group(1), int(m.group(2))
        if tid >= NATIVE_END or tid not in world or tid not in base or norm(world[tid]) != norm(base[tid]):
            continue
        p = flags / fn
        if p.exists() and is_generated(Image.open(p), tid):
            out.append((fn, tid))
    return out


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
    base = team_names(opt("--base", BASE_TEAM_BIN))
    todo = plan(cpkread.names(str(cpk)), flags, world, base)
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


if __name__ == "__main__":
    sys.exit(main())
