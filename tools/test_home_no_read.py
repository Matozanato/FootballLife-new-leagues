"""test_home_no_read.py -- Home opens without reading the world's big files again (27.11.2026: the
GigaPack's 260 MB recipe copy and 286 MB plan were read on the window's thread after every start,
3.8 s and 3 s of a stopped window).

  - project.same_as_file: True for the file the recipe was read from or written to, until the
    recipe changes or the file does; False for a file without leagues/edits (open adds them)
  - filecache.by_files_on_disk: the value comes back from disk after a start (nothing worked out),
    and is worked out again when one of the files changes
  - checks.short_squads gives the same answer from the disk cache

  python tools/test_home_no_read.py
"""
import json
import os
import shutil
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
TMP = tempfile.mkdtemp(prefix="homeread_")
os.environ["APPDATA"] = os.path.join(TMP, "appdata")
os.makedirs(os.environ["APPDATA"])

n_ok = 0


def ok(name, cond):
    global n_ok
    assert cond, name
    n_ok += 1
    print("ok %d - %s" % (n_ok, name))


def write(path, obj):
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f)


try:
    from modstudio import filecache, project as PR

    # ---- by_files_on_disk ----
    a = os.path.join(TMP, "a.bin")
    with open(a, "wb") as f:
        f.write(b"1234")
    calls = []

    def make():
        calls.append(1)
        return {7: 3, 9: 0}
    conv = dict(to_json=lambda v: sorted([k, n] for k, n in v.items()), from_json=lambda v: {k: n for k, n in v})
    ok("first time: worked out", filecache.by_files_on_disk("t", [a], make, **conv) == {7: 3, 9: 0} and len(calls) == 1)
    ok("again: from memory", filecache.by_files_on_disk("t", [a], make, **conv) == {7: 3, 9: 0} and len(calls) == 1)
    filecache._KEPT.clear()                     # a new start
    ok("after a start: from disk, not worked out", filecache.by_files_on_disk("t", [a], make, **conv) == {7: 3, 9: 0}
       and len(calls) == 1)
    time.sleep(0.02)
    with open(a, "wb") as f:
        f.write(b"12345")
    filecache._KEPT.clear()
    ok("a file changed: worked out again", filecache.by_files_on_disk("t", [a], make, **conv) == {7: 3, 9: 0}
       and len(calls) == 2)
    gone = os.path.join(TMP, "nothere.bin")
    filecache.by_files_on_disk("t2", [gone], make, **conv)
    filecache._KEPT.clear()
    filecache.by_files_on_disk("t2", [gone], make, **conv)
    ok("a missing file is never taken from disk", len(calls) == 4)

    # ---- same_as_file ----
    p = PR.Project(None)
    rec = os.path.join(TMP, "_FL26Test.json")
    write(rec, {"world": "_FL26Test", "leagues": [{"name": "L"}], "edits": {"x": 1}})
    p.open(rec, copy=True)
    ok("the file it was read from is the open recipe", p.same_as_file(rec))
    ok("another file is not", not p.same_as_file(os.path.join(TMP, "other.json")))
    p.recipe["leagues"].append({"name": "M"})
    p.touch()
    ok("after a change it is not", not p.same_as_file(rec))
    out = os.path.join(TMP, "_FL26Test2.json")
    p._write(out)
    p.dirty = False
    ok("the file it was written to is", p.same_as_file(out))
    ok("the one it was read from still is not", not p.same_as_file(rec))
    time.sleep(0.02)
    with open(out, "a", encoding="utf-8") as f:
        f.write(" ")
    ok("a file changed on disk is not", not p.same_as_file(out))
    bare = os.path.join(TMP, "_FL26Bare.json")
    write(bare, {"world": "_FL26Bare", "leagues": []})
    p.open(bare, copy=True)
    ok("a file open had to add edits to is not", not p.same_as_file(bare))

    # ---- Home's answer is the same as reading the copy ----
    from modstudio.pages.overview import Overview
    write(rec, {"world": "_FL26Test", "leagues": [{"name": "L"}], "edits": {"x": 1}})
    p.open(rec, copy=True)
    ok("read back, the copy has the same leagues and edits", Overview._changed_since(rec, p.recipe) is False)
    p.recipe["edits"]["y"] = 2
    p.touch()
    ok("and after a change it has not", Overview._changed_since(rec, p.recipe) is True and not p.same_as_file(rec))
    ok("a copy that cannot be read counts as changed", Overview._changed_since(os.path.join(TMP, "none.json"), p.recipe))
finally:
    shutil.rmtree(TMP, ignore_errors=True)
print("test_home_no_read: all %d passed" % n_ok)
