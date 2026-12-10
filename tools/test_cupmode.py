# -*- coding: utf-8 -*-
"""Run the game's own phase lookup (0x1414fdbc0) before and after fl26cupmode patches it.

    python tools/test_cupmode.py <FL_2027.exe> <fl26cupmode.dll>

The pieces of the exe the module touches are copied into this process: the lookup code, the
phase table (rebuilt by tools/fl27_cup_phase_table.py) and the group table. Nothing runs the game.
"""
import ctypes
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
exe, dll = sys.argv[1], str(Path(sys.argv[2]).resolve())
tmp = Path(tempfile.mkdtemp())
subprocess.run([sys.executable, str(HERE / "fl27_cup_phase_table.py"), exe, "--out", str(tmp / "t.bin")],
               check=True, capture_output=True)

data = open(exe, "rb")
hdr = data.read(4096)
pe = struct.unpack_from("<I", hdr, 0x3c)[0]
SEC = []
for k in range(struct.unpack_from("<H", hdr, pe + 6)[0]):
    o = pe + 24 + struct.unpack_from("<H", hdr, pe + 20)[0] + 40 * k
    vs, va, rs, ro = struct.unpack_from("<4I", hdr, o + 8)
    SEC.append((va, vs, ro, rs))


def read(rva, n):
    for va, vs, ro, rs in SEC:
        if va <= rva < va + max(vs, rs):
            data.seek(ro + rva - va)
            return data.read(n)
    raise ValueError(hex(rva))


k32 = ctypes.WinDLL("kernel32", use_last_error=True)
k32.VirtualAlloc.restype = ctypes.c_void_p
k32.VirtualAlloc.argtypes = [ctypes.c_void_p, ctypes.c_size_t, ctypes.c_uint32, ctypes.c_uint32]
base = k32.VirtualAlloc(None, 0x3800000, 0x3000, 0x40)
assert base


def put(rva, b):
    ctypes.memmove(base + rva, b, len(b))


put(0x14fdbc0, read(0x14fdbc0, 0x700))
put(0x34fdf00, (tmp / "t.bin").read_bytes())
groups = bytearray(read(0x297d800, 28 * 0x18))
for k in range(28):
    ptr, n = struct.unpack_from("<QI", groups, k * 0x18 + 8)
    rva = ptr - 0x140000000
    put(rva, read(rva, 4 * n))
    struct.pack_into("<Q", groups, k * 0x18 + 8, base + rva)
put(0x297d800, bytes(groups))

lookup = ctypes.CFUNCTYPE(ctypes.c_uint8, ctypes.c_uint16, ctypes.c_void_p)(base + 0x14fdbc0)


def find(reg):
    out = ctypes.create_string_buffer(0x200)
    ok = lookup(reg, out)
    return (struct.unpack_from("<H", out.raw)[0], out.raw[0x28]) if ok & 1 else None



def comptab():
    """What fl26comptab does first in the game: a longer copy of the phase table elsewhere, the
    three leas pointed at it and the four row counts raised."""
    rows = bytearray((tmp / "t.bin").read_bytes()[:165 * 0x108])
    for reg in (3001, 3002, 3003):
        row = bytearray(0x108)
        struct.pack_into("<H", row, 0, reg)
        rows += row
    put(0x3600000, bytes(rows))
    for rva in (0x14fdbda, 0x14fdd71, 0x14fde07):
        put(rva + 3, struct.pack("<i", 0x3600000 - (rva + 7)))
    for rva, at in ((0x14fdc4a, 2), (0x14fdd60, 2), (0x14fde1b, 2), (0x14fe1e0, 1)):
        put(rva + at, struct.pack("<I", 168))


if "--sin-comptab" not in sys.argv:
    comptab()
extra = [] if "--sin-comptab" in sys.argv else [3001, 3003]
native = [9, 10, 41, 42, 1033, 8201, 6185, 177] + extra
ours = [2287, 2288, 3311, 10479]
before = {r: find(r) for r in native + ours}
(tmp / "fl26cupmode.txt").write_text("cup 2287 2288 9 10 8\ncup 2281 2282 41 42 8\n", encoding="ascii")
mod = ctypes.CDLL(dll)
mod.fl26_cupmode_install_at.argtypes = [ctypes.c_uint64, ctypes.c_char_p]
status = mod.fl26_cupmode_install_at(base, (str(tmp) + "\\").encode())
after = {r: find(r) for r in native + ours}
print((tmp / "fl26cupmode.log").read_text())
for r in native + ours:
    print("reg %5d  antes %-12s despues %s" % (r, before[r], after[r]))
assert status == 0
assert all(before[r] == after[r] and after[r] for r in native), "las copas nativas cambiaron"
assert all(before[r] is None for r in ours)
assert after[2287] == (2287, 1) and after[2288] == (2288, 1)
assert after[3311] and after[10479], "los grupos de la copa nueva no resuelven"
assert find(2281) is None, "la plantilla con otra forma tenia que rechazarse"
print("OK")
