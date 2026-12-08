"""python tools/test_kits_cache.py

08.12.2026 (FL Testovi D1a on k050ab: one club of the GigaPack renamed, a Build of 178 s; mato: "Pa ne
treba za nista puni build jebote"): a Build of names only makes the kits again, and most of it went on
mkkits.matched (8,497 clubs, 7 million colour sums) and on reading 17,000 Kit Server config.txt files --
the same answers as the Build before. mkkits.CACHE keeps them in the kit record (KITS_MANIFEST) and the
next Build of the same code takes them:
  - matched with the record gives the very pairs it gives without one (no sum made), and works them out
    again when a club's colours, the clubs or the donors are not the ones of the record;
  - kit_sources reads a config.txt again when its size or time is not the recorded one, and asks
    whether each texture is there every time;
  - the record (write_manifest) carries them, read_manifest/old_cache give them back for the same code only.
No game.
"""
import json, os, random, shutil, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mkkits as K
import pcopy

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def blob(rng):
    b = bytearray(rng.randrange(256) for _ in range(120))
    return bytes(b)


def pool_of(rng, n):
    return [(1000 + i, {k: blob(rng) for k in K.KINDS}) for i in range(n)]


def words(rng):
    return "plain #%06x #%06x #ffffff" % (rng.randrange(1 << 24), rng.randrange(1 << 24))


def run(clubs, pool, colours, tag="clubs"):
    return K.matched(clubs, pool, colours, tag)


def main():
    rng = random.Random(8122026)
    pool = pool_of(rng, 40)
    clubs = [(71578 + i, "Club %d" % i) for i in range(300)]
    colours = {}
    for t, _n in clubs:
        r = rng.random()
        if r < 0.5:
            colours[t] = [words(rng), words(rng)]
        elif r < 0.7:
            colours[t] = [words(rng), "", "kit server"]
        elif r < 0.8:
            colours[t] = [words(rng)]
    K.CACHE["old"], K.CACHE["now"] = {}, {}
    fresh = run(clubs, pool, colours)
    rec = json.loads(json.dumps(K.CACHE["now"]))           # as the record keeps it
    ok("the picks are recorded, one a club", len(rec["matched"]["clubs"]["picks"]) == len(clubs))

    real = K.closest
    K.closest = lambda *a, **k: (_ for _ in ()).throw(AssertionError("a sum made"))
    try:
        K.CACHE["old"], K.CACHE["now"] = rec, {}
        again = run(clubs, pool, colours)
    finally:
        K.closest = real
    ok("with the record: the same pairs, byte for byte, and no colour sum made", again == fresh)

    # a club's colours changed: worked out again, and the answer is what no record gives
    c2 = dict(colours)
    t0 = clubs[17][0]
    c2[t0] = [words(rng), words(rng)]
    K.CACHE["old"], K.CACHE["now"] = rec, {}
    a = run(clubs, pool, c2)
    K.CACHE["old"], K.CACHE["now"] = {}, {}
    b = run(clubs, pool, c2)
    ok("a club's colours changed: worked out again, as without a record", a == b)
    # a donor less: the same
    K.CACHE["old"], K.CACHE["now"] = rec, {}
    a = run(clubs, pool[:-1], colours)
    K.CACHE["old"], K.CACHE["now"] = {}, {}
    b = run(clubs, pool[:-1], colours)
    ok("a donor less: worked out again, as without a record", a == b)
    # a club more
    more = clubs + [(72500, "New")]
    c3 = dict(colours)
    c3[72500] = [words(rng), words(rng)]
    K.CACHE["old"], K.CACHE["now"] = rec, {}
    a = run(more, pool, c3)
    K.CACHE["old"], K.CACHE["now"] = {}, {}
    b = run(more, pool, c3)
    ok("a club more: worked out again, as without a record", a == b)
    # the record of the clubs is not taken for the fill (its own tag)
    K.CACHE["old"], K.CACHE["now"] = rec, {}
    a = run(clubs, pool, {}, "fill")
    K.CACHE["old"], K.CACHE["now"] = {}, {}
    b = run(clubs, pool, {}, "fill")
    ok("the fill: its own record", a == b)

    tmp = tempfile.mkdtemp(prefix="kitcache")
    try:
        v = os.path.join(tmp, "kit", "p1")
        os.makedirs(v)
        with open(os.path.join(v, "config.txt"), "w", encoding="utf-8") as f:
            f.write('KitFile="u1p1"\nShirtColor1=#112233\n')
        open(os.path.join(v, "u1p1.ftex"), "wb").write(b"x")
        K.CACHE["old"], K.CACHE["now"] = {}, {"sources": {}}
        first = K.kit_sources(v)
        rec2 = json.loads(json.dumps(K.CACHE["now"]))
        ok("a kit folder's config is recorded", v in rec2["sources"])
        real_cfg = K.kit_config
        K.kit_config = lambda d: (_ for _ in ()).throw(AssertionError("config read"))
        try:
            K.CACHE["old"], K.CACHE["now"] = rec2, {"sources": {}}
            second = K.kit_sources(v)
            ok("the same config.txt: not read again, the same answer", second == first)
            os.remove(os.path.join(v, "u1p1.ftex"))
            third = K.kit_sources(v)
            ok("a texture gone: asked every time (%s)" % (third[1],), third[1] == set())
        finally:
            K.kit_config = real_cfg
        time.sleep(0.05)
        with open(os.path.join(v, "config.txt"), "w", encoding="utf-8") as f:
            f.write('KitFile="u1p1"\nShirtColor1=#445566\n')
        K.CACHE["old"], K.CACHE["now"] = rec2, {"sources": {}}
        fourth = K.kit_sources(v)
        ok("a config.txt changed: read again (%s)" % fourth[0].get("ShirtColor1"),
           fourth[0].get("ShirtColor1") == "#445566")

        # the record: written with the kits, given back for the same code only
        root = os.path.join(tmp, "world")
        os.makedirs(root)
        K.CACHE["now"] = {"matched": rec["matched"], "sources": rec2["sources"]}
        K.write_manifest(root, "code1", pcopy.Manifest())
        ok("the record carries the cache", set(K.old_cache(root, "code1")) == {"matched", "sources"})
        ok("another code: no cache", K.old_cache(root, "code2") == {})
        ok("no --same: no cache", K.old_cache(None, "code1") == {})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        K.CACHE["old"], K.CACHE["now"] = {}, {}
    print("1..%d" % N)
    print("all passed")


if __name__ == "__main__":
    main()
