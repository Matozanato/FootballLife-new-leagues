"""python tools/test_crest_words.py

08.12.2026: every Switch on (and the one after each Build) worked out the shirt colours of the clubs with
a crest and no colours of their own from their crest pictures again (kitmaker.crest_kit, 134 clubs of the
GigaPack, 1.9 s here). lbservers.crest_words keeps them by the picture's size and time
(CREST_WORDS, kitmaker-crests.json beside the kit index):
  - the words are crest_kit's, picture by picture;
  - the same picture is not opened again; a picture changed (another size or time) is;
  - the record is written and read back; a record of another picture's time is not taken.
No game.
"""
import json, os, shutil, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kitmaker
import lbservers as S
from PIL import Image

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def crest(path, a, b):
    im = Image.new("RGBA", (64, 64), a + (255,))
    for x in range(20, 44):
        for y in range(20, 44):
            im.putpixel((x, y), b + (255,))
    im.save(path)


def main():
    tmp = tempfile.mkdtemp(prefix="crestwords")
    try:
        paths = []
        for i, (a, b) in enumerate([((200, 0, 0), (0, 0, 200)), ((0, 120, 0), (250, 250, 0)), ((10, 10, 10), (255, 128, 0))]):
            p = os.path.join(tmp, "e_%06d_r_ll.png" % (71000 + i))
            crest(p, a, b)
            paths.append(p)
        S.CREST_WORDS.clear()
        got = [S.crest_words(p) for p in paths]
        ok("the words are crest_kit's (%s)" % got[0], got == [kitmaker.crest_kit(p) for p in paths] and all(got))
        real = kitmaker.crest_kit
        kitmaker.crest_kit = lambda c: (_ for _ in ()).throw(AssertionError("opened again"))
        try:
            ok("the same pictures: not opened again", [S.crest_words(p) for p in paths] == got)
        finally:
            kitmaker.crest_kit = real
        time.sleep(0.05)
        crest(paths[1], (0, 0, 0), (255, 255, 255))
        again = S.crest_words(paths[1])
        ok("a picture changed: read again (%s)" % again, again == kitmaker.crest_kit(paths[1]) and again != got[1])
        at = os.path.join(tmp, "lib", "w", S.CRESTS)
        os.makedirs(os.path.dirname(at))
        before = {}
        S._save_crests(at, before)
        rec = json.load(open(at, encoding="utf-8"))
        S.CREST_WORDS.clear()
        S._load_crests(at)
        ok("the record written and read back (%d)" % len(rec), S.CREST_WORDS == rec and len(rec) == 3)
        kitmaker.crest_kit = lambda c: (_ for _ in ()).throw(AssertionError("opened again"))
        try:
            ok("from the record: not opened", S.crest_words(paths[0]) == got[0])
        finally:
            kitmaker.crest_kit = real
        os.utime(paths[0], ns=(os.stat(paths[0]).st_atime_ns, os.stat(paths[0]).st_mtime_ns + 10 ** 9))
        ok("a picture of another time than the record's: read", S.crest_words(paths[0]) == kitmaker.crest_kit(paths[0]))
        ok("a picture that is not there: crest_kit's answer", S.crest_words(os.path.join(tmp, "none.png")) is None)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        S.CREST_WORDS.clear()
    print("1..%d" % N)
    print("all passed")


if __name__ == "__main__":
    main()
