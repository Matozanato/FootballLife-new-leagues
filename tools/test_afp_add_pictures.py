"""python tools/test_afp_add_pictures.py [game folder]

prs172 in-game test 25.11.2026: Build stopped in mkcatflags with "ValueError: No packer found from
RGBA to ARGB" (afp.add_pictures, cbda359b of PR #166) -- Pillow reads ARGB but cannot write it, so
every world with a flag heading to add (GigaPack, Liga FUTVE) failed to build.

Checked here:
  - argb_bytes gives A, R, G, B for every pixel, and Pillow's own ARGB reader gives the image back
  - with the game's compeCategorySelect.bin (FL26_DIR, the argument, or fl26world.base_dir; the
    CPK is only read): add_pictures adds two pictures, the package packs, and the new cells read
    back with the colours drawn
"""
import os, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import afp
from PIL import Image

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def main():
    im = Image.new("RGBA", (2, 1))
    im.putpixel((0, 0), (10, 20, 30, 40))
    im.putpixel((1, 0), (200, 100, 50, 255))
    raw = afp.argb_bytes(im)
    ok("argb_bytes: A, R, G, B per pixel", raw == bytes([40, 10, 20, 30, 255, 200, 100, 50]))
    ok("Pillow's ARGB reader gives the image back",
       Image.frombytes("RGBA", (2, 1), raw, "raw", "ARGB").tobytes() == im.tobytes())
    ok("an RGB picture comes out opaque", afp.argb_bytes(Image.new("RGB", (1, 1), (1, 2, 3))) == bytes([255, 1, 2, 3]))

    game = (sys.argv[1] if len(sys.argv) > 1 else None) or os.environ.get("FL26_DIR")
    if not game:
        try:
            import fl26world
            game = fl26world.base_dir(None)
        except (SystemExit, Exception):
            game = None
    if not game or not os.path.isdir(game):
        print("# no game folder: the package part is skipped")
        print("1..%d" % N)
        return
    import mkcatflags
    src = mkcatflags.Source(game, os.path.join(tempfile.gettempdir(), "no-world-root"))
    try:
        base = src.find(mkcatflags.PACKAGE, lambda p: True)
        if not base:
            print("# %s has no %s: the package part is skipped" % (game, mkcatflags.PACKAGE))
            print("1..%d" % N)
            return
        pkg = afp.Package(open(base, "rb").read())
        before = {nm for nm, _, _ in pkg.pictures()}
        red, green = Image.new("RGB", (64, 64), (220, 0, 0)), Image.new("RGB", (64, 64), (0, 200, 0))
        pkg.add_pictures([("fl26test-red", red), ("fl26test-green", green)])
        after = {nm: r for nm, _i, r in pkg.pictures()}
        ok("add_pictures: both added, the old ones kept", {"fl26test-red", "fl26test-green"} | before == set(after))
        again = afp.Package(pkg.pack())
        ok("the package packs and reads again", {nm for nm, _, _ in again.pictures()} == set(after))
        img = again.image(0)
        cell = pkg.picture_cell_size()
        for nm, want in (("fl26test-red", (220, 0, 0)), ("fl26test-green", (0, 200, 0))):
            r = dict((n, rr) for n, _i, rr in again.pictures())[nm]
            x, y = (r[1] + r[3]) // 4, (r[2] + r[4]) // 4     # the middle of its cell (half-pixel units)
            px = img.getpixel((x, y))
            ok("%s reads back as drawn at (%d, %d): %s" % (nm, x, y, px), px[:3] == want and px[3] == 255)
    finally:
        src.close()
    print("1..%d" % N)


if __name__ == "__main__":
    main()
