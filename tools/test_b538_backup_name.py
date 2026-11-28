"""python tools/test_b538_backup_name.py -- B538 (coutinho, 28.11.2026, MS 0.4.0): Make it editable
pressed twice in the same minute stopped with FileExistsError on
SiderAddons\\ModStudio\\backups\\worlds\\<world>\\<YYYY-MM-DD HH-MM> edited. Both backups saw the
name free and the second os.makedirs failed. worlds._new_backup now takes the folder itself as the
test, so a second backup of the same minute is "<stamp> edited (2)", from one thread or from many.
"""
import os, shutil, sys, tempfile, threading

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from modstudio import worlds

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


tmp = tempfile.mkdtemp(prefix="b538-")
try:
    sd = os.path.join(tmp, "SiderAddons")
    os.makedirs(sd)
    real_strftime = worlds.time.strftime
    worlds.time.strftime = lambda fmt, *a: "2026-11-28 10-00" if fmt == "%Y-%m-%d %H-%M" else real_strftime(fmt, *a)
    try:
        a = worlds._new_backup(sd, "_FL26Megapack", "edited")
        ok("the first backup has the minute's name", os.path.basename(a) == "2026-11-28 10-00 edited")
        b = worlds._new_backup(sd, "_FL26Megapack", "edited")
        ok("a second one in the same minute is (2)", os.path.basename(b) == "2026-11-28 10-00 edited (2)")
        ok("both folders are there", os.path.isdir(a) and os.path.isdir(b))

        got, errs = [], []
        start = threading.Barrier(8)

        def one():
            start.wait()
            try:
                got.append(worlds._new_backup(sd, "_FL26MyWorld", "edited"))
            except Exception as e:      # the bug: FileExistsError from the slower thread
                errs.append(e)

        ts = [threading.Thread(target=one) for _ in range(8)]
        for t in ts:
            t.start()
        for t in ts:
            t.join()
        ok("8 backups at the same moment: none stops", not errs)
        ok("8 backups at the same moment: 8 different folders", len(set(got)) == 8)
    finally:
        worlds.time.strftime = real_strftime
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("all %d ok" % N)
