r"""python tools/test_mkleague_held.py [<pesdb folder>] -- B-perf 30.11.2026: a Build makes each national cup
with one mkcup run, and each run unpacked the three competition tables and packed them again. With
mkleague.held() the runs read and write them in memory, and the files are written once at the end: they must
be the files the runs one by one leave, byte for byte (and nothing is written before the end).
The tables: the argument, else FL26_PESDB, else Mod Studio's FL 2027 copy (%APPDATA%\FL26ModStudio\tables27)."""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B
import mkcup
import mkleague as M

N = [0]
TABLES = ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin")


def ok(name, cond):
    N[0] += 1
    print("%s %d - %s" % ("ok" if cond else "not ok", N[0], name))
    if not cond:
        sys.exit(1)


src = (sys.argv[1] if len(sys.argv) > 1 else os.environ.get("FL26_PESDB")
       or os.path.join(os.environ.get("APPDATA", ""), "FL26ModStudio", "tables27", "common", "etc", "pesdb"))
if not all(os.path.isfile(os.path.join(src, t)) for t in TABLES):
    print("SKIP: no competition tables in %s" % src)
    sys.exit(0)

tmp = tempfile.mkdtemp(prefix="held-")
try:
    def world(tag):
        root = os.path.join(tmp, tag)
        db = os.path.join(root, "common", "etc", "pesdb")
        os.makedirs(db)
        for t in TABLES:
            shutil.copy2(os.path.join(src, t), db)
        return root, db
    ents = M.load(src, "CompetitionEntry.bin")
    tids = sorted({int.from_bytes(ents[i + M.E_TEAM:i + M.E_TEAM + 4], "little") for i in range(0, len(ents), M.ENT)})
    tids = [t for t in tids if t][:400]

    def cups(root, db):
        """twelve cups, each one's ids the first free ones after the cups before it (as national_cups:
        pinned_ids reads the tables the run before wrote)"""
        said = []
        for k in range(12):
            cids, regs = B.free_comp_ids(db)
            said.append(B.call(mkcup, ["--base", db, "--out", root, "--teams",
                                       ",".join(map(str, tids[k * 20:k * 20 + 16 + k % 3])), "--cid", cids[0],
                                       "--reg", regs[0], "--region", 2 + k % 4, "--name", "Cup %d" % k,
                                       "--code", "FL_%03d_CUP" % (500 + k), "--like", "BELGIUM_CUP" if k % 2 else
                                       "ENGLAND_D1_CUP", "--bracket", 16]))
        return said
    ra, da = world("one-by-one")
    said_a = cups(ra, da)
    rb, db = world("held")
    before = {t: open(os.path.join(db, t), "rb").read() for t in TABLES}
    with M.held():
        said_b = cups(rb, db)
        ok("held: nothing written to the files before the end",
           all(open(os.path.join(db, t), "rb").read() == before[t] for t in TABLES))
    ok("held: every run says the same (ids, clubs)", said_a == said_b)
    for t in TABLES:
        a, b = open(os.path.join(da, t), "rb").read(), open(os.path.join(db, t), "rb").read()
        ok("held: %s the same, byte for byte (%d bytes), and changed by the cups" % (t, len(a)),
           a == b and a != before[t])
    ok("held: over, load reads the files again", M.HELD is None)
    rc, dc = world("error")
    try:
        with M.held():
            cups(rc, dc)
            raise RuntimeError("stop")
    except RuntimeError:
        pass
    ok("held: an error inside it -- the files as the runs one by one left them",
       all(open(os.path.join(dc, t), "rb").read() == open(os.path.join(da, t), "rb").read() for t in TABLES))
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("%d cases passed" % N[0])
