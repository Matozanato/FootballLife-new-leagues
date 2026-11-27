"""python tools/test_backup_copy.py -- the backup of an edited world before a full Build (27.11.2026,
rc0411c D3: the GigaPack's 5.7 GB of content folders took a full Build 200-380 s before it began).
Copied a few files at a time it was no faster (the disk's time), so apart._copy_first copies it in a
thread while the Build works. A fake game with a world of 600 files in livecpk and two content libraries:
  1. the backup has every file, byte for byte, with its time (copy2), the folders empty ones too
  2. the megabytes copied are told, the count never going back, the last one the whole of it
  3. world_later (B534): livecpk is not copied, the content folders are
  4. a file that cannot be read: the error comes out and no half backup is left
  5. apart._copy_first: back at once, the copy goes on in its thread; _copied waits for it, the
     backup whole and pending, its lines said
  6. a Build that stops mid copy (_stop): the copy ends, no half backup, nothing held
  7. an error of the copy: _copied raises it (the Build stops before the swap)
Nothing outside a temp folder is written."""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from modstudio import worlds as WL, apart
import threading, time
from modstudio.game import Game
os.environ["FL26_LEDGER_STORE"] = tempfile.mkdtemp(prefix="fl26ledgers-")

W = "_FL26TestPar"
fails = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def write(p, data):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data)


def tree(top):
    out = {}
    for d, dirs, files in os.walk(top):
        for n in dirs:
            out[os.path.relpath(os.path.join(d, n), top)] = None
        for n in files:
            p = os.path.join(d, n)
            with open(p, "rb") as f:
                out[os.path.relpath(p, top)] = (f.read(), int(os.path.getmtime(p)))
    return out


tmp = tempfile.mkdtemp(prefix="fl26-backuppar-")
try:
    game = os.path.join(tmp, "game")
    sd = os.path.join(game, "SiderAddons")
    write(os.path.join(game, "FL_2026.exe"), b"")
    write(os.path.join(sd, "sider.ini"), ("[cpk]\ncpk.root = .\\livecpk\\%s\n" % W).encode())
    rels = [os.path.join("livecpk", W), os.path.join("content", "kit-server", W), os.path.join("content", "scoreboard-server", W)]
    for k, rel in enumerate(rels):
        for i in range(200):
            write(os.path.join(sd, rel, "l%d" % (i % 9), "c%03d" % i, "f.bin"), os.urandom(1000 + 7919 * i % 300000))
        os.makedirs(os.path.join(sd, rel, "empty%d" % k))
    write(os.path.join(sd, "content", "kit-server", "map.txt"), b"1,\"x\"\n")
    g = Game(game)
    WL.TELL_EVERY = 1 << 20
    said = []
    folder = WL.backup(g, W, "built", log=said.append)
    check(all(tree(os.path.join(sd, r)) == tree(os.path.join(folder, "files", r)) for r in rels),
          "1. every file byte for byte with its time, the empty folders too (%d files)"
          % sum(len(tree(os.path.join(sd, r))) for r in rels))
    mb = [l for l in said if l.startswith("copying ")]
    check(len(mb) >= 10, "2. the megabytes copied are told (%d lines)" % len(mb))
    nums = [float(l.split(": ")[1].split(" ")[0]) for l in mb]
    check(nums == sorted(nums), "2. ... the count never goes back")
    check(all(("copied into the backup: %s" % r) in said for r in rels), "2. ... each folder said done")
    shutil.rmtree(folder)

    later = WL.backup(g, W, "built", log=lambda t: None, world_later=True)
    check(not os.path.exists(os.path.join(later, "files", rels[0])) and
          all(tree(os.path.join(sd, r)) == tree(os.path.join(later, "files", r)) for r in rels[1:]),
          "3. world_later: livecpk not copied, the content folders are")
    check(WL._load_info(later).get("pending") == rels[0], "3. ... the backup is pending")
    WL.drop_pending(later)

    keep = shutil.copy2

    def broken(a, b, **k):
        if a.endswith(os.path.join("c150", "f.bin")):
            raise PermissionError(13, "in use", a)
        return keep(a, b, **k)
    WL.shutil.copy2 = broken
    before = set(os.listdir(WL.worlds_home(sd))) if os.path.isdir(WL.worlds_home(sd)) else set()
    try:
        WL.backup(g, W, "built", log=lambda t: None)
        check(False, "4. a file that cannot be read: an error")
    except OSError as e:
        check(True, "4. a file that cannot be read: an error (%s)" % type(e).__name__)
    finally:
        WL.shutil.copy2 = keep
    home = os.path.join(WL.worlds_home(sd), W)
    left = [d for d in (os.listdir(home) if os.path.isdir(home) else [])]
    check(not left, "4. ... no half backup left (%s)" % left)

    slow = threading.Event()

    def slowly(a, b, **k):
        if not slow.is_set():
            time.sleep(0.003)
        return keep(a, b, **k)
    WL.shutil.copy2 = slowly
    try:
        said, held, copying = [], [], {}
        t0 = time.time()
        apart._copy_first(("pl", "base", game), W, None, said.append, held, copying)
        back = time.time() - t0
        check(back < 0.5 and copying["thread"].is_alive() and not held,
              "5. _copy_first is back at once (%.2f s), the copy goes on" % back)
        apart._copied(copying)
        check(len(held) == 1 and WL._load_info(held[0]).get("pending") == rels[0], "5. ... _copied waits: the backup pending")
        check(all(tree(os.path.join(sd, r)) == tree(os.path.join(held[0], "files", r)) for r in rels[1:]),
              "5. ... the content folders whole")
        check(any(l.startswith("a backup of %s before this Build: " % W) for l in said), "5. ... and said")
        WL.drop_pending(held.pop())

        held, copying = [], {}
        apart._copy_first(("pl", "base", game), W, None, lambda t: None, held, copying)
        time.sleep(0.3)
        apart._stop(copying)
        check(not copying["thread"].is_alive() and not held, "6. a Build that stops: the copy ends, nothing held")
        left = os.listdir(home) if os.path.isdir(home) else []
        check(not left, "6. ... no half backup (%s)" % left)
    finally:
        WL.shutil.copy2 = keep

    WL.shutil.copy2 = broken
    try:
        held, copying = [], {}
        apart._copy_first(("pl", "base", game), W, None, lambda t: None, held, copying)
        try:
            apart._copied(copying)
            check(False, "7. an error of the copy: _copied raises it")
        except OSError as e:
            check(True, "7. an error of the copy: _copied raises it (%s)" % type(e).__name__)
        check(not held, "7. ... nothing held")
    finally:
        WL.shutil.copy2 = keep
finally:
    shutil.rmtree(tmp, ignore_errors=True)
print("%d failed" % len(fails) if fails else "all passed")
sys.exit(1 if fails else 0)
