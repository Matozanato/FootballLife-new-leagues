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
"""
import os
from concurrent.futures import ThreadPoolExecutor

WORKERS = 8
SMALL = 16            # fewer files than this: one by one (a pool costs more than it saves)
SAME = "same"


def _equal(path, data):
    try:
        if os.path.getsize(path) != len(data):
            return False
        with open(path, "rb") as f:
            return f.read() == data
    except OSError:
        return False


def _write(dst, data, same):
    if same is not None:
        w = same(dst)
        if w and _equal(w, data):
            return SAME
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(dst, "wb") as f:
        f.write(data)
    return None


def _one(src, dst, keep, same=None):
    with open(src, "rb") as f:
        data = f.read()
    if _write(dst, data, same) == SAME:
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


def copy_files(pairs, keep=False, workers=WORKERS, same=None):
    return _run(_one, [(dst, (src, dst, keep, same)) for src, dst in pairs], workers)


def write_files(items, workers=WORKERS, same=None):
    return _run(_write, [(dst, (dst, data, same)) for dst, data in items], workers)
