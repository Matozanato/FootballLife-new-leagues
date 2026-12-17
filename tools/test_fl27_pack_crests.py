"""python tools/test_fl27_pack_crests.py -- the matching and the light/dark fix of fl27_pack_crests.py"""

import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_pack_crests as K
import mkcrests


def real_crest(size, colour=(165, 0, 68)):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(size * 0.1, size * 0.05), (size * 0.9, size * 0.05), (size * 0.9, size * 0.6),
               (size * 0.5, size * 0.95), (size * 0.1, size * 0.6)], fill=colour + (255,))
    return im


assert K.key("Cuenca Fútbol Club") != K.key("Deportivo Cuenca")
assert K.key("Encarnación Fútbol Club") == K.key("Encarnación FC")
assert K.key("SD Aucas") == K.key("Aucas") and K.key("CS Emelec") == K.key("Emelec")
assert K.alike("Universidad Católica", "U. Católica del Ecuador")
assert K.alike("Vinotinto del Ecuador", "Vinotinto FC")
assert not K.alike("Deportivo Lara", "Deportivo Miranda")
assert K.tag("Provincial (EL)") != K.tag("Provincial")
print("names OK")

with tempfile.TemporaryDirectory() as tmp:
    flags = Path(tmp)
    def put(tid, var, im):
        im.save(flags / ("e_%06d%s.png" % (tid, var)))
    for suf, px in mkcrests.FLAG_SIZES:
        put(73479, suf, mkcrests.crest(73479, "UCA", px))
        put(70135, suf, mkcrests.crest(70135, "BSC", px))
        put(2658, suf, real_crest(px, (250, 200, 0)))
        put(80000, suf, mkcrests.crest(80000, "X", px))
        put(80001, suf, mkcrests.crest(80000, "X", px))
        put(108, suf, real_crest(px, (0, 77, 152)))
        put(108, "_r_w" + suf[2:], mkcrests.crest(108, "108", px))
        put(108, "_r_b" + suf[2:], real_crest(px, (9, 9, 9)))
    world = {73479: ("Universidad Católica", 149), 70135: ("Barcelona SC", 149), 2658: ("Barcelona SC", 149),
             80000: ("Club Uno", 149), 80001: ("Club Uno", 149), 108: ("FC Barcelona", 236)}
    pack = K.Source("pack", {73479: {"_r": "a"}}, lambda ref: Image_bytes[ref])
    buf = __import__("io").BytesIO()
    real_crest(128, (0, 120, 60)).save(buf, "PNG")
    Image_bytes = {"a": buf.getvalue()}
    pack.clubs = {73479: ("U. Católica del Ecuador", 149)}
    here = K.folder_source(flags)
    todo = {t: (src.name, st, how) for t, src, st, how in K.plan(world, here, [pack])}
    assert todo == {73479: ("pack", 73479, "same id"), 70135: ("livecpk", 2658, "twin")}, todo
    print("plan OK: same id from the pack, the twin from the world, never from another club's placeholder")
    vt = sorted((Path(d).name, Path(m).name) for d, m in K.variant_plan(flags))
    assert vt == [("e_000108_r_w.png", "e_000108_r.png"), ("e_000108_r_w_l.png", "e_000108_r_l.png"),
                  ("e_000108_r_w_ll.png", "e_000108_r_ll.png")], vt
    print("variants OK: the placeholder light crest takes the real main one; a real dark crest stays")
print("OK")
