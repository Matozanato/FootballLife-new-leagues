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
    def flag(px, frame=(222, 222, 222), cols=((0, 102, 51), (255, 255, 255), (206, 43, 55))):
        im = Image.new("RGBA", (px, px), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        u = px / 128.0
        x0, y0, x1, y1 = round(u), round(20 * u), round(127 * u) - 1, round(108 * u) - 1
        d.rectangle([x0, y0, x1, y1], fill=frame + (255,))
        b = round(4 * u)
        w3 = (x1 - x0 - 2 * b) / 3.0
        for k, c in enumerate(cols):
            d.rectangle([x0 + b + k * w3, y0 + b, x0 + b + (k + 1) * w3, y1 - b], fill=c + (255,))
        return im
    for px in (128, 256, 512):
        assert P.is_flag(flag(px)) and P.is_generated(flag(px), 120), px
    assert not P.is_flag(flag(128, frame=(10, 10, 10)))
    wide = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    ImageDraw.Draw(wide).rounded_rectangle([1, 20, 126, 107], radius=14, fill=(255, 255, 255, 255), outline=(222, 222, 222, 255), width=4)
    assert not P.is_flag(wide), "rounded corners: a wide crest like AZ's"
    assert not P.is_flag(real_crest(256)) and not P.is_flag(mkcrests.crest(108, "108", 128))
    print("is_flag OK: a framed flag in the three sizes; not a dark frame, rounded corners, a crest or a ring")
    for tid in (120, 1, 193):
        for suf, px in mkcrests.FLAG_SIZES:
            flag(px).save(flags / ("e_%06d%s.png" % (tid, suf)))
    world.update({1: "Ireland", 193: "Sporting CP"})
    base.update({1: "Ireland", 193: "Sporting CP"})
    ve = ["common/render/symbol/flag/e_%06d%s%s.png" % (t, v, z) for t in (120, 1, 193) for v in P.VARIANTS
          for z in ("", "_l", "_ll")] + ["common/render/symbol/flag/e_000193_r.png", "common/render/symbol/flag/e_000001_r.png"]
    vp = P.variant_plan(ve, flags, world, base, {1})
    assert vp == {120: [("e_000120_r.png", "e_000120_r_w.png", "e_000120_r_b.png"),
                        ("e_000120_r_l.png", "e_000120_r_w_l.png", "e_000120_r_b_l.png"),
                        ("e_000120_r_ll.png", "e_000120_r_w_ll.png", "e_000120_r_b_ll.png")],
                  193: [("e_000193_r_l.png", "e_000193_r_w_l.png", "e_000193_r_b_l.png"),
                        ("e_000193_r_ll.png", "e_000193_r_w_ll.png", "e_000193_r_b_ll.png")]}, vp
    assert [fn for fn, _t in P.plan(ve, flags, world, base, {1})] == ["e_000193_r.png"]
    print("variant_plan OK: a club's flag over its light/dark crests, size by size; never a national team's flag")

    def badge(fill, line=None, px=256):
        im = Image.new("RGBA", (px, px), (0, 0, 0, 0))
        ImageDraw.Draw(im).ellipse([px * 0.15, px * 0.1, px * 0.85, px * 0.9], fill=fill + (255,),
                                   outline=(line or fill) + (255,), width=int(px * 0.06))
        return im
    outline_j, black_j = badge((255, 255, 255), (0, 0, 0)), badge((10, 10, 10))
    pale, red = badge((232, 232, 232)), badge((210, 30, 40))
    assert P.pick_variant(outline_j, black_j) == "light" and P.pick_variant(pale, red) == "dark"
    assert P.pick_variant(None, red) == "dark" and P.pick_variant(pale, None) == "light"
    print("pick_variant OK: the version that reads on white and on black (white with a black line over all "
          "black; red over pale grey), or the only one there is")
    for suf, px in mkcrests.FLAG_SIZES:
        mkcrests.crest(68226, "CLB", px).save(flags / ("e_068226%s.png" % suf))
        real_crest(px).save(flags / ("e_081752%s.png" % suf))
    mkcrests.crest(81753, "X", 256).save(flags / "e_081753_r_l.png")
    tw = P.twin_plan([(68226, 81752), (172, 81753), (265, 81752)], flags)
    assert tw == [("e_068226_r.png", "e_081752_r.png"), ("e_068226_r_l.png", "e_081752_r_l.png"),
                  ("e_068226_r_ll.png", "e_081752_r_ll.png")], tw
    print("twin OK: a crest over its twin's placeholder; never from a placeholder, never over a crest")
    for suf, px in mkcrests.FLAG_SIZES:
        real_crest(px).save(flags / ("e_000109%s.png" % suf))
        flag(px).save(flags / ("e_083535%s.png" % suf))
        real_crest(px).rotate(90).save(flags / ("e_083538%s.png" % suf))
        flag(px).save(flags / ("e_083563%s.png" % suf))
        flag(px).save(flags / ("e_072321%s.png" % suf))
    (flags / "e_083535_r_ll.png").write_bytes((flags / "e_000109_r_ll.png").read_bytes())
    cw = {109: "Real Madrid CF", 120: "Juventus FC", 83535: "1956 Real Madrid", 83538: "2002 Real Madrid",
          83563: "1985 Juventus", 72321: "1922 Akşehir Spor Kulübü", 1956: "1956 Real Madrid"}
    todo, unmatched = P.classic_plan(cw, flags)
    assert sorted(todo) == [("e_083535_r.png", "e_000109_r.png"), ("e_083535_r_l.png", "e_000109_r_l.png"),
                            ("e_083538_r.png", "e_000109_r.png"), ("e_083538_r_l.png", "e_000109_r_l.png"),
                            ("e_083538_r_ll.png", "e_000109_r_ll.png")], todo
    assert unmatched == [(72321, "1922 Akşehir Spor Kulübü")], unmatched
    print("classic_plan OK: a classic team takes today's club's crest over a flag or another club's crest, "
          "not where it already has it, not from a placeholder (Juventus's flag), not a game id")
print("OK")
