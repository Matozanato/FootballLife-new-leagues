"""python tools/test_pictures_own.py

27.11.2026 (the profile of a full Build of the GigaPack made editable, 23 minutes): a picture whose
source is not on this PC (gone) was drawn as a badge or emblem, 4354 shields in 5 minutes, and
keep_added then put the world's own file in its place. leaguebuilder.pictures now takes the world's
own file in the job's turn: nothing is drawn for it, the file is byte for byte the world's, the
manifest knows it without reading it again, and keep_added still leaves the world as before. A gone
picture the world has no file of is drawn as before; a picture that is on this PC is drawn.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B
import lbassets

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def read(p):
    with open(p, "rb") as f:
        return f.read()


def main():
    from PIL import Image
    tmp = tempfile.mkdtemp()
    try:
        pic = os.path.join(tmp, "crest.png")
        Image.new("RGBA", (40, 60), (10, 20, 200, 255)).save(pic)
        gone = os.path.join(tmp, "not here", "crest.png")
        base = os.path.join(tmp, "base")
        os.makedirs(base)                                      # no UniformParameter.bin: no kits
        plan = {"world": "Test", "leagues": [{
            "name": "Liga", "cid": 3001, "country": "Croatia", "logo": gone,
            "teams": [901, 902, 903], "abbrs": ["REA", "GON", "NEW"],
            "club_names": ["Real crest", "Gone crest", "Gone, none in the world"],
            "club_crests": [pic, gone, gone], "club_kits": ["", "", ""]}]}

        # the world as it came from a zip: its own crest of 902 and its own logo of the league
        old = os.path.join(tmp, "old")
        g0 = set()
        B.pictures(plan, old, base, log=lambda *a: None, gone=g0)
        theirs = {}
        for rel in sorted(g0):
            if "903" in rel:
                os.remove(os.path.join(old, rel))              # the world has no file of 903
                continue
            p = os.path.join(old, rel)
            Image.new("RGBA", (8, 8), (200, 0, 0, 255)).save(p)   # not a drawn badge: the zip's own
            theirs[rel] = read(p)
        ok("the world has its own pictures of the gone ones", theirs)

        drawn = []
        real = {fn: getattr(lbassets, fn) for fn in ("club_crest", "league_logo")}

        def spy(fn):
            def f(root, *a, **k):
                drawn.append((fn, a[0]))
                return real[fn](root, *a, **k)
            return f
        for fn in real:
            setattr(lbassets, fn, spy(fn))
        try:
            new = os.path.join(tmp, "new")
            gone_now, known, log = set(), {}, []
            B.pictures(plan, new, base, log=log.append, gone=gone_now, old=old, known=known)
        finally:
            for fn, f in real.items():
                setattr(lbassets, fn, f)
        ok("the club whose crest is here is drawn", ("club_crest", 901) in drawn)
        ok("nothing is drawn for the gone crest the world has", ("club_crest", 902) not in drawn)
        ok("nor for the league's gone logo the world has", not [d for d in drawn if d[0] == "league_logo"])
        ok("the gone crest the world has no file of is drawn as before", ("club_crest", 903) in drawn)
        ok("the files are the world's own, byte for byte",
           all(read(os.path.join(new, rel)) == data for rel, data in theirs.items()))
        ok("the log counts them", any("the world's own" in l for l in log))
        ok("the manifest knows them without reading them (known)", set(theirs) <= set(known))
        hashes = B.write_manifest(new, known)
        import hashlib
        ok("... with the hash of the world's own file",
           all(hashes[rel] == hashlib.sha1(data).hexdigest() for rel, data in theirs.items()))

        # keep_added leaves the world's own in place, as before
        B.write_manifest(old)
        B.keep_added(old, new, lambda *a: None, gone_now, hashes, known)
        ok("after keep_added still the world's own",
           all(read(os.path.join(new, rel)) == data for rel, data in theirs.items()))

        # the same plan with no old world: everything drawn, as before
        drawn.clear()
        for fn in real:
            setattr(lbassets, fn, spy(fn))
        try:
            B.pictures(plan, os.path.join(tmp, "fresh"), base, log=lambda *a: None, gone=set())
        finally:
            for fn, f in real.items():
                setattr(lbassets, fn, f)
        ok("with no world built before every picture is drawn",
           {("club_crest", 901), ("club_crest", 902), ("club_crest", 903)} <= set(drawn))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("test_pictures_own: ok (%d)" % N)


if __name__ == "__main__":
    main()
