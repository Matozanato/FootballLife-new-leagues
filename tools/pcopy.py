"""Files copied a few at a time (27.11.2026, rc0411c "Ubrzaj buildove!!").

The profile of a full Build of the GigaPack: 80,520 files opened took 167 s -- 2 to 5 ms each, the time
Windows (its virus scan) takes to open a file and to let a new one be written, not the bytes. Copied one by
one, a Build waited out every one of them: the world's own crests and logos taken from the last Build
(leaguebuilder.pictures, ~17,000 files, 95 s) and the clubs' real kit textures (mkkits.dressed_real,
~8,000 files, 50 s). Opening and writing a file lets go of Python's lock, so threads wait on Windows
together.

copy_files(pairs, keep=False, workers=WORKERS, same=None) -> {dst: bytes, None or SAME}
    each (src, dst) copied (its folder made); keep: the bytes copied come back (a hash is made of them).
    The first error stops it and is raised, as the loop it replaces did.
write_files(items, workers=WORKERS, same=None) -> {dst: None or SAME}
    each (dst, bytes) written (its folder made), a few at a time.
same: a function dst -> the path of a file that may already have those bytes (or None). When it has
    them byte for byte, nothing is written and the dst's value is SAME (27.11.2026, rc0411c D3k7: one
    club's shirt colour made the kits-only Build write all 26,062 kit files, 1.3 GB, again: 136 s).
manifest: a Manifest -- B-perf 30.11.2026 (a kits-only Build of the GigaPack: 26,000 files, 1.3 GB, read
    and compared byte for byte, 76 s for one shirt colour): what the last Build recorded of each file
    (size, time, md5, and the file it was copied from with that one's size and time). A file of `same`
    still of the size and time recorded is compared by its md5, not read; a copy from the same source,
    of the same size and time as then, is not read at all. A file the record does not have, or whose
    size or time is not the recorded one, is compared byte for byte, as before. What this run wrote or
    found the same is noted in the manifest (its `now`), for the record of the next Build.
"""
import hashlib
import os
from concurrent.futures import ThreadPoolExecutor

WORKERS = 8
SMALL = 16            # fewer files than this: one by one (a pool costs more than it saves)
SAME = "same"


def _norm(path):
    return os.path.normcase(os.path.abspath(path))


def source_sig(path):
    """[path, size, mtime_ns] of a file copied (what a Manifest says it was copied from)"""
    st = os.stat(path)
    return [_norm(path), st.st_size, st.st_mtime_ns]


class Manifest:
    """old: {path: (size, mtime_ns, md5, source sig or None)} of the files `same` names, as the last
    Build left them. now: {dst: (size, mtime_ns, md5, source sig or None)} -- each dst written, or found
    the same (then the size and time of the file of `same`, which stays)"""

    def __init__(self, old=None):
        self.old = {_norm(k): tuple(v) for k, v in (old or {}).items()}
        self.now = {}

    def known(self, path):
        """the record of path when the file is still of its size and time, else None"""
        k = self.old.get(_norm(path))
        if not k:
            return None
        try:
            st = os.stat(path)
        except OSError:
            return None
        return k if (st.st_size, st.st_mtime_ns) == (k[0], k[1]) else None

    def note(self, dst, at, md5, src=None):
        st = os.stat(at)
        self.now[dst] = (st.st_size, st.st_mtime_ns, md5, list(src) if src else None)


def _equal(path, data):
    try:
        if os.path.getsize(path) != len(data):
            return False
        with open(path, "rb") as f:
            return f.read() == data
    except OSError:
        return False


def _folder(dst, made):
    """dst's folder made; made: the folders this run made already (B-perf 30.11.2026: a makedirs for
    each of 26,000 files asked Windows again for a folder that was there, 2-5 ms each)"""
    d = os.path.dirname(dst)
    if made is None or d not in made:
        os.makedirs(d, exist_ok=True)
        if made is not None:
            made.add(d)


def _write(dst, data, same, manifest=None, src=None, made=None):
    md5 = hashlib.md5(data).hexdigest() if manifest is not None else None
    if same is not None:
        w = same(dst)
        if w:
            k = manifest.known(w) if manifest is not None else None
            if k is not None:
                eq = k[2] == md5                  # still the file recorded: its md5 tells
            else:
                eq = _equal(w, data)
            if eq:
                if manifest is not None:
                    manifest.note(dst, w, md5, src)
                return SAME
    _folder(dst, made)
    with open(dst, "wb") as f:
        f.write(data)
    if manifest is not None:
        manifest.note(dst, dst, md5, src)
    return None


def _one(src, dst, keep, same=None, manifest=None, made=None):
    sig = None
    if manifest is not None:
        sig = source_sig(src)
        w = same(dst) if same is not None and not keep else None
        k = manifest.known(w) if w else None
        if k is not None and k[3] and list(k[3]) == sig:
            # copied from this very source, of the same size and time, and still as copied: not read
            manifest.note(dst, w, k[2], sig)
            return SAME
    with open(src, "rb") as f:
        data = f.read()
    if _write(dst, data, same, manifest, sig, made) == SAME:
        return SAME
    return data if keep else None


def _run(fn, jobs, workers):
    """{dst: fn(*args)} for jobs [(dst, args)], a few at a time"""
    if len(jobs) < SMALL or workers <= 1:
        return {dst: fn(*args) for dst, args in jobs}
    out = {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [(dst, ex.submit(fn, *args)) for dst, args in jobs]
        for dst, fu in futs:
            out[dst] = fu.result()            # the first error is raised here; the pool finishes the rest
    return out


def copy_files(pairs, keep=False, workers=WORKERS, same=None, manifest=None):
    made = set()
    return _run(_one, [(dst, (src, dst, keep, same, manifest, made)) for src, dst in pairs], workers)


def write_files(items, workers=WORKERS, same=None, manifest=None):
    made = set()
    return _run(_write, [(dst, (dst, data, same, manifest, None, made)) for dst, data in items], workers)


def make_dirs(dirs, workers=WORKERS):
    """every folder of dirs made (there already: left), a few at a time, a folder's parent before it
    (B-perf 30.11.2026: a backup of the GigaPack made its 90,000 kit folders one by one, ~500 s)"""
    by_depth = {}
    for d in dirs:
        by_depth.setdefault(d.rstrip("\\/").count(os.sep), []).append(d)
    mk = lambda d: os.makedirs(d, exist_ok=True)
    if len(dirs) < SMALL or workers <= 1:
        for k in sorted(by_depth):
            for d in by_depth[k]:
                mk(d)
        return
    with ThreadPoolExecutor(max_workers=workers) as ex:
        for k in sorted(by_depth):            # a level done before the next: every parent is there
            for _ in ex.map(mk, by_depth[k]):
                pass


def copy_tree(src, dst, ignore=None, workers=WORKERS):
    """copy_trees of one folder"""
    return copy_trees([(src, dst)], ignore, workers)


def copy_trees(trees, ignore=None, workers=WORKERS):
    """shutil.copytree(src, dst, ignore=ignore) for each (src, dst) of trees, all their files copied a few
    at a time in one pool (B-perf 30.11.2026: a Build of the GigaPack made editable copied 679 trophies,
    10,500 files, one by one: 31 s). Every folder made (an empty one too), every file copied with
    shutil.copy2 (its bytes and its time); the folders' own times are not copied. A dst must not be there
    yet, as for copytree. Returns the number of files."""
    import shutil
    pairs, dirs = [], []
    for src, dst in trees:
        if os.path.exists(dst):
            raise FileExistsError(dst)
        todo = [(src, dst)]
        while todo:
            a, b = todo.pop()
            names = sorted(os.listdir(a))
            skip = ignore(a, names) if ignore is not None else ()
            dirs.append(b)
            for n in names:
                if n in skip:
                    continue
                s, d = os.path.join(a, n), os.path.join(b, n)
                if os.path.isdir(s):
                    todo.append((s, d))
                else:
                    pairs.append((s, d))
    make_dirs(dirs, workers)
    _run(shutil.copy2, [(d, (s, d)) for s, d in pairs], workers)
    return len(pairs)
