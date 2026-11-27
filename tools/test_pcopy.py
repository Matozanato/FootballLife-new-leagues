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
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("%d cases passed" % N[0])
