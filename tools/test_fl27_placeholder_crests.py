"""python tools/test_fl27_placeholder_crests.py -- which loose crests fl27_placeholder_crests.py replaces"""

import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_placeholder_crests as P
import mkcrests


def real_crest(size=256):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(size * 0.1, size * 0.05), (size * 0.9, size * 0.05), (size * 0.9, size * 0.6),
               (size * 0.5, size * 0.95), (size * 0.1, size * 0.6)], fill=(165, 0, 68, 255))
    d.rectangle([size * 0.45, size * 0.05, size * 0.55, size * 0.6], fill=(0, 77, 152, 255))
    return im


with tempfile.TemporaryDirectory() as tmp:
    flags = Path(tmp)
    for tid in (108, 172, 68103, 9003, 120):
        for suf, px in mkcrests.FLAG_SIZES:
            mkcrests.crest(tid, str(tid), px).save(flags / ("e_%06d%s.png" % (tid, suf)))
    for suf, px in mkcrests.FLAG_SIZES:
        real_crest(px).save(flags / ("e_000265%s.png" % suf))
    mkcrests.crest(110, "110", 256).save(flags / "e_000172_r_l.png")
    world = {108: "FC Barcelona", 172: "Atlético Madrid", 265: "Sevilla FC", 68103: "Gladiator 1924",
             9003: "Al Diriyah FC", 120: "Juventus FC"}
    base = {108: "FC Barcelona", 172: "Atletico Madrid", 265: "Sevilla FC", 68103: "Gladiator 1924",
            9003: "Damac FC", 120: "Juventus FC"}
    entries = ["common/render/symbol/flag/e_%06d%s.png" % (t, s) for t in (108, 172, 265, 68103, 9003, 110)
               for s, _px in mkcrests.FLAG_SIZES]
    entries += ["common/render/symbol/flag/e_000120_r_w.png", "common/etc/pesdb/Team.bin"]
    got = P.plan(entries, flags, world, base)
    files = sorted(fn for fn, _t in got)
    want = sorted(["e_000108_r.png", "e_000108_r_l.png", "e_000108_r_ll.png", "e_000172_r.png", "e_000172_r_l.png",
                   "e_000172_r_ll.png"])
    assert files == want, files
    print("plan OK: the placeholders of 108 and 172 go (another club's on 172_r_l too); Sevilla's own crest, "
          "68103 (not the game's id) and 9003 (renamed) stay")
    assert P.is_placeholder(mkcrests.crest(4145, "ALA", 512), 4145)
    assert not P.is_placeholder(mkcrests.crest(4145, "ALA", 512), 4146)
    assert not P.is_placeholder(real_crest(512), 108)
    print("is_placeholder OK in the three sizes' master")
    for tid in (108, 4145, 66528, 69471, 73718, 71578, 90000):
        for px in (128, 256, 512):
            assert P.is_any_placeholder(mkcrests.crest(tid, str(tid), px)), (tid, px)
    assert not P.is_any_placeholder(real_crest(512))
    assert not P.is_any_placeholder(Image.new("RGBA", (128, 128), (200, 30, 30, 255)))
    print("is_any_placeholder OK: any id's placeholder, never a crest")
    import shieldcrest
    for kit, label in (("plain #ffd700 #ffd700 #000000", "WAS"), ("stripes #ffffff #0052d5 #ffffff", "OLY"),
                       ("hoops #ffffff #39ac52 #207b31", "CEL"), ("halves #000000 #ff0000 #ffffff", "1OM")):
        for px in (128, 256, 512):
            im = shieldcrest.shield(kit, label, px)
            assert P.is_shield(im) and P.is_generated(im, 99999), (kit, px)
    assert not P.is_shield(real_crest(512)) and not P.is_shield(mkcrests.crest(108, "108", 256))
    print("is_shield OK: shieldcrest's shields in the three sizes, not a crest nor a ring")
    for suf, px in mkcrests.FLAG_SIZES:
        mkcrests.crest(68226, "CLB", px).save(flags / ("e_068226%s.png" % suf))
        real_crest(px).save(flags / ("e_081752%s.png" % suf))
    mkcrests.crest(81753, "X", 256).save(flags / "e_081753_r_l.png")
    tw = P.twin_plan([(68226, 81752), (172, 81753), (265, 81752)], flags)
    assert tw == [("e_068226_r.png", "e_081752_r.png"), ("e_068226_r_l.png", "e_081752_r_l.png"),
                  ("e_068226_r_ll.png", "e_081752_r_ll.png")], tw
    print("twin OK: a crest over its twin's placeholder; never from a placeholder, never over a crest")
print("OK")
