"""Files copied a few at a time (27.11.2026, rc0411c "Ubrzaj buildove!!").

The profile of a full Build of the GigaPack: 80,520 files opened took 167 s -- 2 to 5 ms each, the time
Windows (its virus scan) takes to open a file and to let a new one be written, not the bytes. Copied one by
one, a Build waited out every one of them: the world's own crests and logos taken from the last Build
(leaguebuilder.pictures, ~17,000 files, 95 s) and the clubs' real kit textures (mkkits.dressed_real,
~8,000 files, 50 s). Opening and writing a file lets go of Python's lock, so threads wait on Windows
together.

copy_files(pairs, keep=False, workers=WORKERS) -> {dst: bytes or None}
    each (src, dst) copied (its folder made); keep: the bytes copied come back (a hash is made of them).
    The first error stops it and is raised, as the loop it replaces did.
"""
import os
from concurrent.futures import ThreadPoolExecutor

WORKERS = 8
SMALL = 16            # fewer files than this: one by one (a pool costs more than it saves)


def _one(src, dst, keep):
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    with open(src, "rb") as f:
        data = f.read()
    with open(dst, "wb") as f:
        f.write(data)
    return data if keep else None


def copy_files(pairs, keep=False, workers=WORKERS):
    pairs = list(pairs)
    if len(pairs) < SMALL or workers <= 1:
        return {dst: _one(src, dst, keep) for src, dst in pairs}
    out = {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [(dst, ex.submit(_one, src, dst, keep)) for src, dst in pairs]
        for dst, fu in futs:
            out[dst] = fu.result()            # the first error is raised here; the pool finishes the rest
    return out
