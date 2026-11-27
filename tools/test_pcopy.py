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
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("%d cases passed" % N[0])
