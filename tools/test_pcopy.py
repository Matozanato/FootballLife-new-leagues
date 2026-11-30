"""python tools/test_pcopy.py -- pcopy.copy_files (27.11.2026): files copied a few at a time are the same
bytes in the same places as one by one, the bytes come back when asked, and an error is raised."""
import os, shutil, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pcopy

N = [0]


def ok(name, cond):
    N[0] += 1
    print("%s %d - %s" % ("ok" if cond else "not ok", N[0], name))
    if not cond:
        sys.exit(1)


tmp = tempfile.mkdtemp(prefix="pcopy-")
try:
    src = os.path.join(tmp, "src")
    os.makedirs(src)
    pairs = []
    for i in range(300):
        p = os.path.join(src, "f%03d.bin" % i)
        with open(p, "wb") as f:
            f.write(os.urandom(i * 37 % 5000))
        pairs.append((p, os.path.join(tmp, "dst", "d%d" % (i % 7), "f%03d.bin" % i)))
    got = pcopy.copy_files(pairs, keep=True)
    ok("every file copied, byte for byte, its folder made",
       all(open(s, "rb").read() == open(d, "rb").read() for s, d in pairs))
    ok("keep: the bytes of each file come back", all(got[d] == open(s, "rb").read() for s, d in pairs))
    ok("without keep: no bytes held", set(pcopy.copy_files(pairs[:40]).values()) == {None})
    few = pcopy.copy_files(pairs[:3], keep=True)
    ok("a few files: one by one, the same answer", all(few[d] == open(s, "rb").read() for s, d in pairs[:3]))
    try:
        pcopy.copy_files(pairs[:30] + [(os.path.join(src, "missing"), os.path.join(tmp, "dst", "x"))])
        ok("a file that is not there: an error", False)
    except OSError:
        ok("a file that is not there: an error", True)

    # same (27.11.2026, rc0411c D3k7: a kits-only Build wrote all 26,062 kit files again for one shirt
    # colour): a file the world has byte for byte is not written, a changed or missing one is
    world = os.path.join(tmp, "world")
    new = os.path.join(tmp, "new")
    same = lambda dst: os.path.join(world, os.path.relpath(dst, new))
    items = []
    for i in range(60):
        rel = os.path.join("t%d" % (i % 5), "k%02d.bin" % i)
        data = bytes([i]) * (100 + i)
        os.makedirs(os.path.dirname(os.path.join(world, rel)), exist_ok=True)
        if i % 3 == 0:
            old = data                          # the same bytes
        elif i % 3 == 1:
            old = bytes([i + 1]) * (100 + i)    # same size, other bytes
        else:
            old = None                          # not in the world
        if old is not None:
            with open(os.path.join(world, rel), "wb") as f:
                f.write(old)
        items.append((os.path.join(new, rel), data))
    got = pcopy.write_files(items, same=same)
    ok("write_files: the same bytes in the world -> SAME, not written",
       all((got[d] == pcopy.SAME) == (k % 3 == 0) for k, (d, _b) in enumerate(items)) and
       all(os.path.exists(d) == (k % 3 != 0) for k, (d, _b) in enumerate(items)))
    ok("write_files: the others written byte for byte",
       all(open(d, "rb").read() == b for k, (d, b) in enumerate(items) if k % 3))
    got = pcopy.write_files(items[:4], same=same)
    ok("write_files: a few, one by one, the same answer", [got[d] for d, _b in items[:4]] == [pcopy.SAME, None, None, pcopy.SAME])
    got = pcopy.write_files(items, same=lambda d: None)
    ok("write_files: same gives no path -> all written", set(got.values()) == {None} and all(os.path.exists(d) for d, _b in items))
    srcs = os.path.join(tmp, "srcs")
    cp = []
    for k, (d, b) in enumerate(items):
        s = os.path.join(srcs, "s%02d" % k)
        os.makedirs(srcs, exist_ok=True)
        with open(s, "wb") as f:
            f.write(b)
        cp.append((s, os.path.join(tmp, "new2", os.path.relpath(d, new))))
    same2 = lambda dst: os.path.join(world, os.path.relpath(dst, os.path.join(tmp, "new2")))
    got = pcopy.copy_files(cp, same=same2)
    ok("copy_files: the same bytes in the world -> SAME, not copied; the others copied",
       all((got[d] == pcopy.SAME) == (k % 3 == 0) and os.path.exists(d) == (k % 3 != 0) for k, (_s, d) in enumerate(cp)))

    # manifest (B-perf 30.11.2026, a kits-only Build read 26,000 kit files, 1.3 GB, for one shirt colour):
    # the same answers as the byte for byte compare, with the world's files of the recorded size and
    # time not read; a file changed since the record (another time) is compared byte for byte
    def fresh(tag, fill):
        d = os.path.join(tmp, tag)
        for k, (dst, b) in enumerate(items):
            p = os.path.join(d, os.path.relpath(dst, new))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(fill(k, b))
        return d
    w2 = fresh("w2", lambda k, b: b if k % 3 == 0 else bytes([k + 1]) * len(b))
    same3 = lambda dst: os.path.join(w2, os.path.relpath(dst, os.path.join(tmp, "n3")))
    m1 = pcopy.Manifest()
    items3 = [(os.path.join(tmp, "n3", os.path.relpath(d, new)), b) for d, b in items]
    plain = pcopy.write_files([(d.replace("n3", "n3p"), b) for d, b in items3],
                              same=lambda dst: os.path.join(w2, os.path.relpath(dst, os.path.join(tmp, "n3p"))))
    got = pcopy.write_files(items3, same=same3, manifest=m1)
    ok("manifest, empty record: the same answers as without one",
       [got[d] for d, _b in items3] == [plain[d.replace("n3", "n3p")] for d, _b in items3])
    ok("manifest: every file noted, written or the same, with the md5 of its bytes",
       set(m1.now) == {d for d, _b in items3} and
       all(m1.now[d][2] == __import__("hashlib").md5(b).hexdigest() for d, b in items3))
    # the record of the world as the next Build sees it: w2's files with their size, time and md5
    rec = {}
    for d, b in items3:
        p = same3(d)
        st = os.stat(p)
        rec[p] = (st.st_size, st.st_mtime_ns, __import__("hashlib").md5(open(p, "rb").read()).hexdigest(), None)
    reads = []
    real_equal = pcopy._equal
    pcopy._equal = lambda path, data: reads.append(path) or real_equal(path, data)
    try:
        shutil.rmtree(os.path.join(tmp, "n3"))
        got = pcopy.write_files(items3, same=same3, manifest=pcopy.Manifest(rec))
        ok("manifest: the same answers, no world file read", [got[d] for d, _b in items3] == [plain[d.replace("n3", "n3p")] for d, _b in items3]
           and not reads)
        # a world file changed after the record, same size: its time is another, so it is read
        k0 = 0
        p0 = same3(items3[k0][0])
        with open(p0, "wb") as f:
            f.write(bytes([77]) * len(items3[k0][1]))
        os.utime(p0, ns=(rec[p0][1] + 10 ** 9, rec[p0][1] + 10 ** 9))
        shutil.rmtree(os.path.join(tmp, "n3"))
        got = pcopy.write_files(items3, same=same3, manifest=pcopy.Manifest(rec))
        ok("manifest: a world file changed since the record is compared byte for byte (and written)",
           got[items3[k0][0]] is None and reads == [p0] and open(items3[k0][0], "rb").read() == items3[k0][1])
        # a record that lies (same size and time, another md5): the file is written, not taken as the same
        with open(p0, "wb") as f:
            f.write(items3[k0][1])
        st = os.stat(p0)
        lie = dict(rec)
        lie[p0] = (st.st_size, st.st_mtime_ns, "0" * 32, None)
        reads[:] = []
        shutil.rmtree(os.path.join(tmp, "n3"))
        got = pcopy.write_files(items3[:20], same=same3, manifest=pcopy.Manifest(lie))
        ok("manifest: the md5 decides when the size and time match", got[items3[k0][0]] is None)
        # copies: a texture copied from the same source, of the same size and time, is not read at all
        srcs3 = os.path.join(tmp, "srcs3")
        cp3 = []
        for k, (d, b) in enumerate(items3):
            s = os.path.join(srcs3, "s%02d" % k)
            os.makedirs(srcs3, exist_ok=True)
            with open(s, "wb") as f:
                f.write(b)
            cp3.append((s, d.replace("n3", "c3")))
        same4 = lambda dst: os.path.join(w2, os.path.relpath(dst, os.path.join(tmp, "c3")))
        with open(p0, "wb") as f:
            f.write(items3[k0][1])         # the world has it again as the source
        m2 = pcopy.Manifest()
        got1 = pcopy.copy_files(cp3, same=same4, manifest=m2)
        want = [(k % 3 == 0) for k in range(len(cp3))]
        ok("copy_files with a manifest: the same answers", [got1[d] == pcopy.SAME for _s, d in cp3] == want)
        rec2 = {same4(d): tuple(m2.now[d]) if got1[d] == pcopy.SAME else None for _s, d in cp3}
        rec2 = {k: v for k, v in rec2.items() if v}
        opened = []
        real_open = open

        def spy(p, *a, **kw):
            opened.append(os.path.normcase(os.path.abspath(p)))
            return real_open(p, *a, **kw)
        import builtins
        builtins.open = spy
        try:
            shutil.rmtree(os.path.join(tmp, "c3"), ignore_errors=True)
            reads[:] = []
            got2 = pcopy.copy_files(cp3, same=same4, manifest=pcopy.Manifest(rec2))
        finally:
            builtins.open = real_open
        sources = {os.path.normcase(os.path.abspath(s)) for k, (s, _d) in enumerate(cp3) if k % 3 == 0}
        ok("copy_files: a copy of the recorded source, still as copied, read neither there nor here",
           [got2[d] == pcopy.SAME for _s, d in cp3] == want and not (sources & set(opened))
           and not ({os.path.normcase(os.path.abspath(r)) for r in reads} &
                    {os.path.normcase(os.path.abspath(same4(d))) for k, (_s, d) in enumerate(cp3) if k % 3 == 0}))
        # the source changed (another time): read and compared
        s0 = cp3[0][0]
        os.utime(s0, ns=(10 ** 18, 10 ** 18))
        shutil.rmtree(os.path.join(tmp, "c3"), ignore_errors=True)
        got3 = pcopy.copy_files(cp3, same=same4, manifest=pcopy.Manifest(rec2))
        ok("copy_files: a source of another time is read and its md5 compared (the same bytes: SAME)",
           got3[cp3[0][1]] == pcopy.SAME)
        with open(s0, "wb") as f:
            f.write(b"other")
        shutil.rmtree(os.path.join(tmp, "c3"), ignore_errors=True)
        got4 = pcopy.copy_files(cp3, same=same4, manifest=pcopy.Manifest(rec2))
        ok("copy_files: a source with other bytes is copied", got4[cp3[0][1]] is None
           and open(cp3[0][1], "rb").read() == b"other")
    finally:
        pcopy._equal = real_equal

    # copy_trees (B-perf 30.11.2026, the trophies of a Build: 679 copytrees one file at a time): the same
    # folders and files as shutil.copytree, bytes and times, empty folders too, ignore honoured
    def tree_of(top):
        out = {}
        for d, ds, fs in os.walk(top):
            rel = os.path.relpath(d, top)
            out[rel] = "dir"
            for f in fs:
                p = os.path.join(d, f)
                out[os.path.join(rel, f)] = (open(p, "rb").read(), os.stat(p).st_mtime_ns)
        return out
    srcs = []
    for t in range(30):
        top = os.path.join(tmp, "trophies", str(t))
        for i in range(t % 6):
            p = os.path.join(top, "sub%d" % (i % 2), "f%d.ftex" % i)
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(os.urandom(50 + i))
            os.utime(p, ns=(10 ** 18 + t * 1000 + i, 10 ** 18 + t * 1000 + i))
        os.makedirs(os.path.join(top, "empty", "deeper"), exist_ok=True)
        with open(os.path.join(top, "skip.me"), "wb") as f:
            f.write(b"x")
        srcs.append(top)
    ign = lambda folder, names: {n for n in names if n.endswith(".me")}
    for s in srcs:
        shutil.copytree(s, s.replace("trophies", "want"), ignore=ign)
    n = pcopy.copy_trees([(s, s.replace("trophies", "got")) for s in srcs], ignore=ign)
    ok("copy_trees: the files of every tree, in one pool (%d)" % n, n == sum(t % 6 for t in range(30)))
    ok("copy_trees: the same folders (empty ones too) and files, bytes and times, as shutil.copytree",
       all(tree_of(s.replace("trophies", "want")) == tree_of(s.replace("trophies", "got")) for s in srcs))
    one = os.path.join(tmp, "one")
    pcopy.copy_tree(srcs[5], one, ignore=ign)
    ok("copy_tree: one tree the same", tree_of(one) == tree_of(srcs[5].replace("trophies", "want")))
    try:
        pcopy.copy_tree(srcs[5], one)
        ok("copy_tree into a folder that is there: an error, as copytree", False)
    except FileExistsError:
        ok("copy_tree into a folder that is there: an error, as copytree", True)
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("%d cases passed" % N[0])
