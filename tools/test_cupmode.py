# -*- coding: utf-8 -*-
"""Run the game's own phase lookup (0x1414fdbc0) before and after fl26cupmode patches it.

    python tools/test_cupmode.py <FL_2027.exe> <fl26cupmode.dll>

The pieces of the exe the module touches are copied into this process: the lookup code, the
phase table (rebuilt by tools/fl27_cup_phase_table.py) and the group table. Nothing runs the game.
"""

import ctypes
import os
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
exe, dll = sys.argv[1], str(Path(sys.argv[2]).resolve())
tmp = Path(tempfile.mkdtemp())
subprocess.run(
    [
        sys.executable,
        str(HERE / "fl27_cup_phase_table.py"),
        exe,
        "--out",
        str(tmp / "t.bin"),
    ],
    check=True,
    capture_output=True,
)

data = open(exe, "rb")
hdr = data.read(4096)
pe = struct.unpack_from("<I", hdr, 0x3C)[0]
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
k32.VirtualAlloc.argtypes = [
    ctypes.c_void_p,
    ctypes.c_size_t,
    ctypes.c_uint32,
    ctypes.c_uint32,
]
base = k32.VirtualAlloc(None, 0x3800000, 0x3000, 0x40)
assert base


def put(rva, b):
    ctypes.memmove(base + rva, b, len(b))


put(0x14FDBC0, read(0x14FDBC0, 0x700))
put(0x157E760, read(0x157E760, 0x100))
put(0x26D2490, read(0x26D2490, 251 * 0x14))
put(0x34FDF00, (tmp / "t.bin").read_bytes())
groups = bytearray(read(0x297D800, 28 * 0x18))
for k in range(28):
    ptr, n = struct.unpack_from("<QI", groups, k * 0x18 + 8)
    rva = ptr - 0x140000000
    put(rva, read(rva, 4 * n))
    struct.pack_into("<Q", groups, k * 0x18 + 8, base + rva)
put(0x297D800, bytes(groups))

lookup = ctypes.CFUNCTYPE(ctypes.c_uint8, ctypes.c_uint16, ctypes.c_void_p)(
    base + 0x14FDBC0
)


def find(reg, raw=False):
    out = ctypes.create_string_buffer(0x200)
    ok = lookup(reg, out)
    if raw:
        return out.raw[:0x108] if ok & 1 else None
    return (struct.unpack_from("<H", out.raw)[0], out.raw[0x28]) if ok & 1 else None


def comptab():
    """What fl26comptab does first in the game: a longer copy of the phase table elsewhere, the
    three leas pointed at it and the four row counts raised."""
    rows = bytearray((tmp / "t.bin").read_bytes()[: 165 * 0x108])
    for reg in (3001, 3002, 3003):
        row = bytearray(0x108)
        struct.pack_into("<H", row, 0, reg)
        rows += row
    put(0x3600000, bytes(rows))
    for rva in (0x14FDBDA, 0x14FDD71, 0x14FDE07):
        put(rva + 3, struct.pack("<i", 0x3600000 - (rva + 7)))
    for rva, at in ((0x14FDC4A, 2), (0x14FDD60, 2), (0x14FDE1B, 2), (0x14FE1E0, 1)):
        put(rva + at, struct.pack("<I", 168))


if "--sin-comptab" not in sys.argv:
    comptab()
extra = [] if "--sin-comptab" in sys.argv else [3001, 3003]
native = [9, 10, 41, 42, 1033, 8201, 6185, 177] + extra
ours = [
    2287,
    2288,
    3311,
    10479,
    2283,
    2284,
    3307,
    6379,
    7403,
    3243,
    3244,
    4267,
    5291,
    6315,
    3259,
    3262,
    3258,
    3295,
    3296,
    4319,
    5343,
    3267,
    3268,
    4291,
    5315,
    6339,
    7363,
]
before = {r: find(r) for r in native + ours}
(tmp / "fl26cupmode.txt").write_text(
    "screen 4000\ncup 2287 2288 9 10 8\ncup 2281 2282 41 42 8\ncup 7 7 46 46 0\ncup 23 23 46 46 0\n"
    "cup 272 272 23 23 0\ncup 2283 2284 9 10 4 1805\n"
    "cup 3243 3244 44 45 2 191\ncup 3259 3262 9 10 2 200\ncup 3258 3258 46 46 0 199\n"
    "cup 3295 3296 3 4 1 217\ncup 3267 3268 44 45 3 203\n",
    encoding="ascii",
)
mod = ctypes.CDLL(dll)
mod.fl26_cupmode_install_at.argtypes = [ctypes.c_uint64, ctypes.c_char_p]
status = mod.fl26_cupmode_install_at(base, (str(tmp) + "\\").encode())
after = {r: find(r) for r in native + ours}
print((tmp / "fl26cupmode.log").read_text())
for r in native + ours:
    print("reg %5d  antes %-12s despues %s" % (r, before[r], after[r]))
assert status == 0
assert all(before[r] == after[r] and after[r] for r in native), (
    "las copas nativas cambiaron"
)
assert all(before[r] is None for r in ours)
assert after[2287] == (2287, 1) and after[2288] == (2288, 1)
assert after[3311] and after[10479], "los grupos de la copa nueva no resuelven"
assert find(2281) is None, "la plantilla con otra forma tenia que rechazarse"
assert after[2283] and after[2284] and after[3307] and after[6379], (
    "la CAF de 4 grupos no se instalo"
)
assert after[7403] is None, "la CAF de 4 grupos no tiene quinto grupo"
print("CAF OK: Confederation Cup con 4 grupos sobre la plantilla de 8")
assert after[3243] and after[3244] and after[4267] and after[5291], (
    "la SAFF de 2 grupos no se instalo"
)
assert after[6315] is None, "la SAFF no tiene tercer grupo"
assert after[3259] and after[3262] and after[3258], (
    "la Silk Way o la SAFF de clubes no se instalaron"
)
print("Asia OK: SAFF y Silk Way con 2 grupos, SAFF de clubes eliminatoria")
assert after[3295] and after[3296] and after[4319] and after[5343] is None, (
    "la UNAF de un grupo no se instalo"
)
assert (
    after[3267]
    and after[3268]
    and after[4291]
    and after[5315]
    and after[6339]
    and after[7363] is None
), "la ASEAN Sub-23 de 3 grupos no se instalo"
print("regionales OK: UNAF con un grupo (3/4), ASEAN Sub-23 con 3 grupos (44/45)")

P, U = ctypes.POINTER(ctypes.c_ubyte), ctypes.c_uint32


def tables(mode):
    put(
        0x149A470,
        bytes.fromhex("48b8") + struct.pack("<Q", base + 0x100) + bytes.fromhex("c3"),
    )
    put(0x149F4F0, bytes.fromhex("b8") + struct.pack("<I", mode) + bytes.fromhex("c3"))
    c, g, w = P(), P(), P()
    nc, ng, nw = U(), U(), U()
    assert mod.fl26_cupmode_event_tables(
        ctypes.byref(c),
        ctypes.byref(nc),
        ctypes.byref(g),
        ctypes.byref(ng),
        ctypes.byref(w),
        ctypes.byref(nw),
    )

    def rows(p, n):
        raw = ctypes.string_at(p, n * 0x14)
        return {
            struct.unpack_from("<H", raw, k * 0x14)[0]: raw[
                k * 0x14 + 2 : (k + 1) * 0x14
            ]
            for k in range(n)
        }

    return (
        (nc.value, rows(c, nc.value)),
        (ng.value, rows(g, ng.value)),
        ctypes.addressof(w.contents),
        ctypes.addressof(c.contents),
        ctypes.addressof(g.contents),
    )


for reg, like in ((2287, 9), (2288, 10)):
    mine, tmpl = find(reg, True), find(like, True)
    assert mine[0x38:0x40] == b"\xff" * 8 and mine[0x44:0x4C] == b"\xff" * 8, reg
    assert mine[2:0x38] == tmpl[2:0x38] and mine[0x4C:] == tmpl[0x4C:], reg
print("fichas OK: sin nombre ni textos de la plantilla, el resto igual")
mine, tmpl = find(272, True), find(23, True)
assert mine and mine[0x28] == 1 and mine[0x38:0x40] == b"\xff" * 8, (
    "the Carabao Cup must copy the FA Cup's rounds"
)
assert mine[2:0x38] == tmpl[2:0x38] and mine[0x4C:] == tmpl[0x4C:]
print("ficha OK: la Carabao (272) con las rondas de la FA Cup y la marca del Modo Copa")
(n, ev), (n0, ev0), now, cup_at, game_at = tables(7)
assert n == 251 + 11 + 6 + 9 + 8, n
assert all(ev[r] for r in (2283, 2284, 3307, 6379)) and 7403 not in ev
assert all(ev[r] for r in (3243, 3244, 4267, 5291, 3259, 3262, 3258)) and 6315 not in ev
for reg, like in [(2287, 9), (2288, 10)] + [
    (2287 + 1024 * k, 1033) for k in range(1, 9)
]:
    assert ev[reg] == ev[like], (reg, ev.get(reg))
assert struct.unpack_from("<I", ev[2287], 14)[0] == 2
print(
    "calendario OK: 10 filas nuevas con el evento",
    struct.unpack_from("<I", ev[2287], 14)[0],
)
assert ev[7] == ev[10] and ev0[7] != ev[7], (
    "the Super Cup must start on the Libertadores knockout's event in Cup mode"
)
assert ev[23] == ev[10] and ev[272] == ev[10], (
    "the FA Cup and the Carabao Cup must start on event 2 in Cup mode"
)
print(
    "calendario OK: la Supercopa (7) con el evento 2 en el Modo Copa; en la LM, su evento",
    struct.unpack_from("<I", ev0[7], 14)[0],
)
assert ctypes.string_at(base + 0x157E77D, 1) == b"\xe9", (
    "the event read is not switched"
)
assert (
    n0 == 251
    and 2287 not in ev0
    and all(ev0[r] == ev[r] for r in ev0 if r < 176 and r not in (7, 23))
), "the game's table changed"
assert now == cup_at, "Cup mode must read the extended table"
assert tables(2)[2] == game_at, "another mode must read the game's own table"
print(
    "eventos OK: tabla ampliada en el Modo Copa, la del juego (251 filas) en cualquier otro modo"
)

# run the switch itself: a wrapper keeps rdi/rbp (the stub sets them) and calls the site with the
# stack as the game has it there; the code after the pair is replaced by "store ebp, return rdi"
cell = base + 0x200
put(
    0x157E789,
    bytes.fromhex("48b9")
    + struct.pack("<Q", cell)
    + bytes.fromhex("892948 89f8c3".replace(" ", "")),
)
put(
    0x300,
    bytes.fromhex("57554889cae8")
    + struct.pack("<i", 0x157E77D - (0x300 + 10))
    + bytes.fromhex("5d5fc3"),
)
run = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64)(base + 0x300)
for mode, want, rows, reg in (
    (7, cup_at, n, 46),
    (2, game_at, n0, 46),
    (2, cup_at, n, 33800),
):
    tables(mode)
    got = run(reg)
    assert got == want and struct.unpack("<I", ctypes.string_at(cell, 4))[0] == rows, (
        mode,
        hex(got),
        hex(want),
    )
print("salto OK: el stub de 0x14157e77d deja la tabla y las filas de cada modo")
# a knockout's clubs: slot k is id << 14 | k (its place in the team table), the user's club forced in
mod.fl26_cupmode_ko_fill.restype = ctypes.c_int
mod.fl26_cupmode_ko_fill.argtypes = [
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_int,
    ctypes.c_uint32,
    ctypes.c_uint32,
]
E = 5 << 14
out = (ctypes.c_uint32 * 48)()
row = (ctypes.c_uint32 * 48)(*([E | 0] * 48))
row[0], row[1] = 79025 << 14, 2717 << 14
assert mod.fl26_cupmode_ko_fill(out, row, 48, E, 2717 << 14 | 9) == 2
assert list(out[:2]) == [79025 << 14 | 0, 2717 << 14 | 1], [hex(v) for v in out[:2]]
assert mod.fl26_cupmode_ko_fill(out, row, 48, E, 101 << 14 | 3) == 2
assert list(out[:2]) == [79025 << 14 | 0, 101 << 14 | 1]
assert mod.fl26_cupmode_ko_fill(out, row, 48, E, 0xFFFFFFFF) == 2
print("eliminatoria OK: incluir al usuario no aumenta el numero de participantes")

# the dates of a shipped knockout cup: the case of the date switch (0x14157f810) for the Super Cup and the
# FA Cup jumps to a stub; in Cup mode the records the cup's function adds are laid from day 62
put(0x157F810, read(0x157F810, 0xA00))
put(0x15801EC, read(0x15801EC, 0x200))
(tmp / "fl26cupmode.txt").write_text(
    "cup 2287 2288 9 10 8\ncup 7 7 46 46 0 4\ncup 23 23 46 46 0 15\ncup 31 31 46 46 0 24\n"
    "cup 272 272 23 23 0 4074\ncup 33800 46 41 42 6 36\ncup 44 45 41 42 6 35\n"
    "cup 15 16 15 16 2 8\ncup 33790 748 9 10 8 3161\ncup 33791 33791 7 7 0 1184\ncup 1 1 46 46 0 1\ncup 126 126 46 46 0 123\ncup 533 533 46 46 0 1961\n"
    + "".join(
        f"cup {3831 + i} {764 + i} 9 10 {n} {3172 + i}\n"
        for i, n in enumerate((8, 8, 8, 5, 3))
    ),
    encoding="ascii",
)
put(0x126F976, read(0x126F976, 5))
put(0x126F770, read(0x126F770, 5))

# Run the actual reset and registration loop, stopping before the players are processed.
# Stand in for the team database: record which handles the game submits, and give each a
# different season handle. The native loop itself must write those handles into the draw.
for rva, length in (
    (0xB33558, 5),
    (0x1350C80, 5),
    (0x13AC269, 5),
    (0x126F000, 6),
    (0x1586640, 0xBE),
    (0x126BE60, 0x21E),
    (0x126C5F6, 0x44),
    (0x1266AB0, 0x34C),
    (0xADF660, 0x55),
    (0x14CA040, 0x57),
):
    put(rva, read(rva, length))
put(0x126C079, b"\xe9" + struct.pack("<i", 0x126C5F6 - 0x126C07E))
put(0x159F3E0, b"\xc3")
put(0x14BCA80, bytes.fromhex("31c0c3"))
setup_offset = 0x1787A48
world = ctypes.create_string_buffer(setup_offset + 0x1A00)
owner = ctypes.create_string_buffer(0x50)
struct.pack_into("<Q", owner, 0x48, ctypes.addressof(world))
put(0x3705E10, struct.pack("<Q", ctypes.addressof(owner)))
put(0x14B6A60, b"\x48\xb8" + struct.pack("<Q", ctypes.addressof(owner)) + b"\xc3")
put(0x351AE44, b"\xff" * 4)
submitted = []


@ctypes.CFUNCTYPE(
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.POINTER(U),
    ctypes.POINTER(U),
    ctypes.c_void_p,
    ctypes.c_void_p,
)
def register_team(session, result, team, flags, empty):
    result[0] = team[0] & 0xFFFFC000 | (12 + len(submitted))
    submitted.append(team[0])
    return ctypes.addressof(result.contents)


put(
    0x1266490,
    b"\x48\xb8"
    + struct.pack("<Q", ctypes.cast(register_team, ctypes.c_void_p).value)
    + b"\xff\xe0",
)
elbasani, rival = (77932 << 14) | 21, (78729 << 14) | 37


def assign_final(reg=7, slots=2, mode=7, picks=(rival, elbasani), user=elbasani):
    tables(mode)
    session, record = (
        ctypes.create_string_buffer(0x200),
        ctypes.create_string_buffer(0x314),
    )
    struct.pack_into(
        "<QQ",
        session,
        0x48,
        ctypes.addressof(record),
        ctypes.addressof(record) + len(record),
    )
    struct.pack_into("<I", session, 0x78, 7)
    struct.pack_into("<H", record, 0, reg)
    struct.pack_into("<H", record, 0x76, 0xFFFF)
    struct.pack_into("<I", record, 0x84, 1 if reg in (126, 533, 272, 31) else 3)
    struct.pack_into("<H", record, 0x30A, 0xC000 | slots)
    struct.pack_into("<48I", record, 0x170, rival, elbasani, *([0xFFFFFFFF] * 46))
    ctypes.memset(ctypes.addressof(world) + setup_offset, 0xFF, 0x1A00)
    struct.pack_into("<I", world, setup_offset + 0x8C, user)
    struct.pack_into("<H", world, setup_offset + 0x120, reg)
    struct.pack_into("<%dI" % len(picks), world, setup_offset + 0x124, *picks)
    guard = bytes((i * 13 + 17) % 256 for i in range(0xC4))
    if reg in (31, 272):
        record[0x230:0x2F4] = guard
    submitted.clear()
    ctypes.CFUNCTYPE(None, ctypes.c_void_p)(base + 0x126BE60)(ctypes.addressof(session))
    if reg in (31, 272):
        assert record.raw[0x230:0x2F4] == guard
    if mode == 7 and reg in (31, 272) and submitted:
        put(0x126F006, bytes.fromhex("5dc3"))
        ctypes.CFUNCTYPE(None, ctypes.c_void_p)(base + 0x126F000)(
            ctypes.addressof(session)
        )
        out = (U * 256)()
        assert mod.fl26_cupmode_big_on(reg) == len(submitted)
        assert mod.fl26_cupmode_big_clubs(reg, 0xFFFF, out, 256) == len(submitted)
        assert list(out[: len(submitted)]) == [
            (x & 0xFFFFC000) | (12 + i) for i, x in enumerate(submitted)
        ]
        assert mod.fl26_cupmode_big_user(reg) & 0xFFFFFFFF == out[0]
        records = ctypes.create_string_buffer(0x690 * len(submitted))
        first = ctypes.addressof(records)
        struct.pack_into("<QQ", session, 0, first, first + len(records))
        for i, h in enumerate(out[: len(submitted)]):
            struct.pack_into("<I", records, i * 0x690, h)
            records[i * 0x690 + 0x41D] = b"\xff"

        @ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, U)
        def team_record(block, handle):
            index = (handle & 0x3FFF) - 12
            return first + 0x690 * index if 0 <= index < len(submitted) else None

        put(
            0x14BCA80,
            bytes.fromhex("48b8")
            + struct.pack("<Q", ctypes.cast(team_record, ctypes.c_void_p).value)
            + bytes.fromhex("ffe0"),
        )
        put(0x1269090, bytes.fromhex("c3"))
        site = base + 0x126F770
        stub = site + 5 + ctypes.c_int32.from_address(site + 1).value
        before = record.raw
        ctypes.CFUNCTYPE(None, ctypes.c_void_p)(stub)(ctypes.addressof(session))
        put(0x14BCA80, bytes.fromhex("31c0c3"))
        assert struct.unpack_from("<H", record, 0x30A)[0] == 0xC000
        assert records.raw[0x41D::0x690] == bytes([0] + [255] * (len(submitted) - 1))
        assert (
            f"{len(submitted)} of {len(submitted)} club(s) found"
            in (tmp / "fl26cupmode.log").read_text()
        )
        record.raw = before
        print(f"START {reg}: {len(submitted)} season handles, team records and user OK")
    return (
        struct.unpack_from("<H", record, 0x30A)[0],
        list(submitted),
        struct.unpack_from("<2I", record, 0x170),
    )


assert assign_final()[:2] == (0xC000, [])
(tmp / "fl26cupbig.txt").write_text(
    "# test\nbig 272 17 10 11 12\nbig 272 79 20 11 21\n", encoding="ascii"
)
(tmp / "fl26cupnations.txt").write_text(
    "".join(
        f"nations {reg} " + " ".join(map(str, range(1000, 1024))) + "\n"
        for reg in (33800, 44)
    )
    + "".join(
        f"nations {3831 + i} "
        + " ".join(map(str, range(82000 + lo, 82000 + hi)))
        + "\n"
        for i, (lo, hi) in enumerate(
            ((0, 48), (48, 96), (96, 144), (144, 174), (174, 189))
        )
    )
    + "acle 1040 4\nscreen 4000\nnations 4000 "
    + " ".join(map(str, range(2000, 2032)))
    + "\nnations 15 "
    + " ".join(map(str, range(1000, 1032)))
    + "\n"
    + "nations 33790 "
    + " ".join(map(str, range(1000, 1032)))
    + "\n"
    + "nations 1 77109 73255 1349 1248 1265 114\nnations 33791 2285 2657\n"
    + "".join(
        f"nations {reg} " + " ".join(str(3000 + i) for i in range(n)) + "\n"
        for reg, n in [(126, 36), (533, 8)]
    ),
    encoding="ascii",
)
(tmp / "fl26world.txt").write_text(
    "".join(
        f"nationals slot={slot} teams=" + ",".join(map(str, range(1000, 1041))) + "\n"
        for slot in (1, 4)
    ),
    encoding="ascii",
)
(tmp / "fl26icclubs.txt").write_text(
    "".join(f"{77990 + code} {code}\n" for code in range(2, 8)), encoding="ascii"
)
big_fixture = (tmp / "fl26cupbig.txt").read_text()
test_kcup = "--swiss" in sys.argv
if test_kcup:
    swiss = ctypes.CDLL(str(Path(sys.argv[sys.argv.index("--swiss") + 1]).resolve()))
    args = [
        272,
        17,
        32,
        27,
        3,
        79,
        365,
        366,
        213,
        220,
        231,
        258,
        293,
        349,
        6,
        66,
        216,
        223,
        238,
        265,
        300,
        356,
        13,
        73,
    ]
    assert swiss.fl26_swiss_kcup((ctypes.c_uint16 * len(args))(*args), len(args)) == 1
extra_big = (
    "".join(
        "big 272 %d %s\n" % (lg, " ".join(map(str, range(start, start + 24))))
        for lg, start in [(365, 45), (366, 69)]
    )
    if test_kcup
    else ""
)
(tmp / "fl26cupbig.txt").write_text(
    "big 272 17 "
    + " ".join(map(str, range(1, 21)))
    + "\nbig 272 79 "
    + " ".join(map(str, range(21, 45)))
    + "\n"
    + extra_big
    + (
        (
            "big 31 29 "
            + " ".join(map(str, range(101, 165)))
            + "\nbig 31 735 "
            + " ".join(map(str, range(165, 229)))
            + "\n"
        )
        if test_kcup
        else ""
    ),
    encoding="ascii",
)
for site in (
    0xB30485,
    0xB307B0,
    0xB30937,
    0xB3097A,
    0xB30A04,
    0xB308D7,
    0xB30A57,
    0xB30AB0,
    0xB30B1A,
    0xB308E4,
    0xB30A64,
    0xB30AA2,
    0xB30B2D,
    0xB303D5,
    0xB305AE,
    0xB311A4,
):
    put(site, read(site, 5))
put(0xCA521F, read(0xCA521F, 6))
put(0x2722888, struct.pack("<Q", base + 0x26DA5C0))
(tmp / "fl27acleteams.txt").write_text(
    "".join(f"{i}\tClub de prueba {i}\n" for i in range(1000, 1041)), encoding="utf8"
)
mod.fl26_cupmode_draw_at.argtypes = [ctypes.c_uint64, ctypes.c_char_p]
mod.fl26_cupmode_draw_at(base, (str(tmp) + "\\").encode())
log = (tmp / "fl26cupmode.log").read_text()
assert "two-table screen" in log, log[-400:]

put(0x157F810, b"\xc3")
rel = ctypes.c_int32.from_address(base + 0x1350C81).value
place_dates = ctypes.CFUNCTYPE(None, ctypes.c_ushort, ctypes.c_void_p)(
    base + 0x1350C85 + rel
)


def group_dates(reg):
    entries = (U * 24)()
    addr = ctypes.addressof(entries)
    vec = (ctypes.c_uint64 * 3)(addr, addr, addr + ctypes.sizeof(entries))
    place_dates(reg, vec)
    return list(entries)[: (vec[1] - addr) // 4]


tables(7)
if test_kcup:
    assert group_dates(1) == [62, 46, 2, 69, 51, 2, 76, 52, 2, 83, 53, 2]
for master in (33800, 44):
    for group in range(1, 7):
        assert group_dates(master + 1024 * group) == [184, 0, 2, 187, 1, 2, 190, 2, 2]
for reg in (15, 1039, 2063):
    assert group_dates(reg) == [v for j in range(8) for v in (62 + 4 * j, j, 2)]
assert group_dates(16) == [95, 49, 0, 102, 49, 1, 109, 51, 2, 114, 52, 2, 119, 53, 2]
assert group_dates(33791) == [62, 53, 0, 69, 53, 1]
for g in range(9):
    assert group_dates(33790 + g * 1024) == [184, 0, 2, 187, 1, 2, 190, 2, 2]
assert group_dates(748)[-9:] == [198, 51, 2, 202, 52, 2, 206, 53, 2]
for reg in (41, 44, 45, 46, 1065, 3113, 33800, 35948, 40968):
    assert not group_dates(reg)
tables(9)
assert not group_dates(34824) and not group_dates(1068)
assert not group_dates(33790) and not group_dates(41982)
assert "seeded knockout dispatch status=0" in log
put(0x13F49F0, bytes.fromhex("8bc2c3"))
rel = ctypes.c_int32.from_address(base + 0x13AC26A).value
knockout = ctypes.CFUNCTYPE(ctypes.c_ubyte, ctypes.c_void_p, ctypes.c_ushort)(
    base + 0x13AC26E + rel
)
assert knockout(None, 23) == 23 and knockout(None, 1) == 1
put(0x157F810, read(0x157F810, 1))
print(
    "Fechas AFCON/AFC: 12 grupos, tres jornadas a una vuelta; otras copas y LM intactas"
)
assert assign_final(33791, picks=(), user=2285 << 14)[:2] == (
    0xC002,
    [2285 << 14, 2657 << 14],
)
for reg, n in [(126, 36), (533, 8)]:
    field = [(3000 + i) << 14 for i in range(n)]
    assert assign_final(reg, 0, picks=(), user=field[-1])[:2] == (0xC000 + n, field), (
        reg,
        submitted,
    )
print("BetPlay: 36 and 8 clubs from empty type 1 rows OK")
if test_kcup:
    slots, clubs, handles = assign_final(272, 0, picks=(), user=elbasani)
    assert (
        slots == 0xC030 and len(clubs) == 92 and len({x >> 14 for x in clubs}) == 92
    ), (slots, len(clubs))
    assert clubs[0] >> 14 == elbasani >> 14 and handles[0] & 0x3FFF == 12
    print("Carabao: ASSIGN 92 clubs from empty type 1 OK")
    slots, field, handles = assign_final(31, 0, picks=(), user=elbasani)
    assert slots == 0xC030 and len(field) == 128, (slots, len(field))
    assert [x >> 14 for x in field] == [elbasani >> 14] + list(range(101, 228))
    assert handles[0] & 0x3FFF == 12
    assert assign_final(31, 0, mode=9, picks=(), user=elbasani)[1] == []
    print("Brasil: 128 distinct registrations, 96 in ASSIGN and 32 extra, LM untouched")
    big_file = tmp / "fl26cupbig.txt"
    old_big = big_file.read_text()
    reload_big = mod.fl26_cupmode_big_list_at
    reload_big.argtypes = [
        ctypes.c_char_p,
        U,
        ctypes.c_void_p,
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_void_p,
        ctypes.c_int,
        U,
        U,
    ]
    for limit in (48, 49, 64, 65, 96, 97, 128, 256, 257):
        big_file.write_text(
            f"capacity 272 {limit}\n"
            + "big 272 17 "
            + " ".join(map(str, range(1, 258)))
            + "\n"
        )
        reload_big(
            (str(tmp) + "\\").encode(),
            272,
            (U * 1)(),
            (ctypes.c_ushort * 1)(),
            1,
            None,
            0,
            0xFFFFFFFF,
            0xFFFFFFFF,
        )
        slots, field, _ = assign_final(272, 0, picks=(), user=elbasani)
        if limit in (48, 257):
            assert not field
        else:
            assert slots == 0xC030 and len(field) == limit
            assert [x >> 14 for x in field] == [elbasani >> 14] + list(range(1, limit))
    big_file.write_text(old_big)
    reload_big(
        (str(tmp) + "\\").encode(),
        272,
        (U * 1)(),
        (ctypes.c_ushort * 1)(),
        1,
        None,
        0,
        0xFFFFFFFF,
        0xFFFFFFFF,
    )
    print(
        "Wide: 49/64/65/96/97/128/256 registered, 48/257 refused, adjacent data intact"
    )
six = [i << 14 for i in (77109, 73255, 1349, 1248, 1265, 114)]
assert assign_final(1, 6, picks=six[::-1], user=six[4])[:2] == (0xC006, six)
mod.fl26_cupmode_ic_place.restype = ctypes.c_int
mod.fl26_cupmode_ic_place.argtypes = [
    ctypes.POINTER(ctypes.c_uint32),
    ctypes.c_int,
    ctypes.c_uint32,
    ctypes.c_int,
]
outside = 77999 << 14
for conf, slot in ((5, 0), (7, 1), (3, 2), (4, 3), (6, 4), (2, 5)):
    field = (ctypes.c_uint32 * 6)(*six)
    got = mod.fl26_cupmode_ic_place(field, 6, outside, conf)
    want = six.copy()
    want[slot] = outside
    assert got == slot and list(field) == want, (conf, got, list(field), want)
    want[slot] = (77990 + conf) << 14
    assert assign_final(1, 6, picks=six[::-1], user=want[slot])[:2] == (0xC006, want)
field = (ctypes.c_uint32 * 6)(*six)
assert mod.fl26_cupmode_ic_place(field, 6, six[5], 0) == 5 and list(field) == six
print(
    "Intercontinental OK: AFC/OFC abren, CAF entra en la segunda fase, el Derby va a CONMEBOL/CONCACAF y UEFA a la final"
)
assert assign_final() == (
    0xC002,
    [rival, elbasani],
    (rival & ~0x3FFF | 12, elbasani & ~0x3FFF | 13),
)
replacement = (4326 << 14) | 48
assert assign_final(user=replacement)[1] == [rival, replacement]
assert assign_final(picks=(0xFFFFFFFF, rival, elbasani))[1] == [rival, elbasani]
assert assign_final(picks=(rival, elbasani, replacement))[:2] == (0xC000, [])
assert assign_final(reg=23, slots=44)[:2] == (0xC000, [])
tables(7)
ctypes.memset(ctypes.addressof(world) + setup_offset, 0xFF, 0x1A00)
struct.pack_into("<I", world, setup_offset + 0x8C, replacement)
pick_rel = ctypes.c_int32.from_address(base + 0xB33559).value
bracket_pick = ctypes.CFUNCTYPE(*([ctypes.c_void_p] * 5))(base + 0xB3355D + pick_rel)
shown = []
for pos in range(44):
    result = U()
    bracket_pick(
        ctypes.addressof(world) + setup_offset,
        ctypes.byref(result),
        ctypes.byref(ctypes.c_ushort(23)),
        ctypes.byref(U(pos)),
    )
    shown.append(result.value)
assert len(set(shown)) == 44 and shown.count(replacement) == 1
assert assign_final(reg=23, slots=44, picks=shown, user=replacement)[:2] == (
    0xC02C,
    shown,
)
assert assign_final(reg=23, slots=44, picks=shown, user=replacement, mode=9)[:2] == (
    0xC000,
    [],
)
(tmp / "fl26cupbig.txt").write_text(big_fixture, encoding="ascii")
print("FA Cup: los 44 clubes del cuadro llegan en orden al alta nativa")
assert assign_final(reg=999)[:2] == (0xC000, [])
assert assign_final(mode=9)[:2] == (0xC000, [])


def call_target(site):
    return base + site + 5 + ctypes.c_int32.from_address(base + site + 1).value


def elite_preview(
    user, festival=False, domestic=None, intercontinental=False, pair=False, tree=None
):
    screen = ctypes.create_string_buffer(0x120)
    views = ctypes.create_string_buffer(8 * 32)
    ids = (ctypes.c_uint16 * 8)(*(15 + 1024 * i for i in range(1, 9)))
    teams = (U * 32)()
    start = ctypes.addressof(ids)
    page = (ctypes.c_uint64 * 3)(start, start + 16, start + 16)
    for offset, data in ((0x90, views), (0xA8, page)):
        addr = ctypes.addressof(data)
        end = addr + ctypes.sizeof(data)
        struct.pack_into("<QQQ", screen, offset, addr, end, end)
    struct.pack_into("<I", screen, 0xC4, 8)
    for i in range(8):
        addr = ctypes.addressof(teams) + i * 16
        struct.pack_into("<H6xQQQ", views, i * 32, ids[i], addr, addr + 16, addr + 16)
    lookup = ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, U)(
        call_target(0xB311A4)
    )
    rendered = []
    sizes = []

    @ctypes.CFUNCTYPE(None, ctypes.c_void_p)
    def draw(ptr):
        vec = (ctypes.c_uint64 * 3).from_address(ptr + 0x90)
        for k in range((vec[1] - vec[0]) // 32):
            view = vec[0] + 32 * k
            b = ctypes.c_uint64.from_address(view + 8).value
            e = ctypes.c_uint64.from_address(view + 16).value
            sizes.append((e - b) // 4)
            for i in range((e - b) // 4):
                row = lookup(None, U.from_address(b + 4 * i).value)
                if row:
                    rendered.append(
                        (
                            U.from_address(row).value,
                            ctypes.string_at(row + 4),
                            ctypes.c_ubyte.from_address(row + 0x41D).value,
                        )
                    )

    put(
        0xB31330,
        b"\x48\xb8"
        + struct.pack("<Q", ctypes.cast(draw, ctypes.c_void_p).value)
        + b"\xff\xe0",
    )
    put(0xE3DC90, b"\x31\xc0\xc3")
    redraw = ctypes.CFUNCTYPE(None, ctypes.c_void_p)(call_target(0xB30485))
    turn = mod.fl26_cupmode_draw_turn
    turn.argtypes = [ctypes.c_void_p, ctypes.c_int]
    if pair:
        struct.pack_into("<I", screen, 0xC4, 4)
        struct.pack_into("<QQQ", screen, 0x90, 0, 0, 0)
        original = screen.raw
        (tmp / "fl27pairs.txt").write_text("7 114 107\n", encoding="ascii")
        (tmp / "fl27icteams.txt").write_text(
            "114 Team 114\n107 Team 107\n77992 Team 77992\n", encoding="ascii"
        )
        assert mod.fl26_cupmode_type_cid(4) == 5
        assert mod.fl26_cupmode_acle_layout() == 0
        (tmp / "fl27pairs.txt").rename(tmp / "pairs.off")
        assert mod.fl26_cupmode_type_cid(4) != 5
        (tmp / "pairs.off").rename(tmp / "fl27pairs.txt")
        redraw(screen)
        assert screen.raw == original
        assert sizes == [2], sizes
        field = [114, 107 if user >> 14 == 114 else user >> 14]
        assert [name.decode() for _, name, _ in rendered] == [
            f"Team {x}" for x in field
        ], rendered
        assert [mark for _, _, mark in rendered] == [
            0 if x == user >> 14 else 0xFF for x in field
        ]
        print("Super Cup: empty groups, two clubs, user in second place OK")
        return
    if intercontinental:
        assert mod.fl26_cupmode_type_cid(1) == 5
        assert mod.fl26_cupmode_acle_layout() == 3174
        struct.pack_into("<I", screen, 0xC4, 1)
        struct.pack_into("<QQQ", screen, 0x90, 0, 0, 0)
        struct.pack_into("<QQQ", page, 0, 0, 0, 0)
        original = screen.raw
        (tmp / "fl27icteams.txt").write_text(
            "".join(
                f"{id} Team {id}\n"
                for id in [77109, 73255, 1349, 1248, 1265, 114, 77992]
            ),
            encoding="ascii",
        )
        redraw(screen)
        assert screen.raw == original
        assert sizes == [2] * 5, sizes
        seed = user >> 14
        expected = [
            1349,
            73255,
            1248,
            1265,
            77109,
            "Ganador 1",
            "Ganador 2",
            "Ganador 3",
            "Ganador 4",
            seed,
        ]
        assert [name.decode() for _, name, _ in rendered] == [
            f"Team {x}" if isinstance(x, int) else x for x in expected
        ], rendered
        assert [i for i, (_, _, mark) in enumerate(rendered) if mark == 0] == [9]
        assert [
            h >> 14 for h, _, _ in rendered if not (0x3FF0 <= h >> 14 < 0x3FF4)
        ] == [x for x in expected if isinstance(x, int)]
        print("Intercontinental: empty groups, 10 rows, final seed", seed, "OK")
        return
    if tree:
        cid, reg, n, pages = tree
        (tmp / "fl27tree.txt").write_text(f"{reg}\n", encoding="ascii")
        assert mod.fl26_cupmode_type_cid(cid) == 5
        assert mod.fl26_cupmode_acle_layout() == 3175
        struct.pack_into("<I", screen, 0xC4, cid)
        original = screen.raw
        redraw(screen)
        assert screen.raw == original
        seen = {}
        for _ in range(pages):
            assert turn(screen, 1) and screen.raw == original
        rendered.clear()
        for _ in range(pages):
            start = len(rendered)
            assert turn(screen, 1)
            for _, name, mark in rendered[start:]:
                seen[name.decode()] = mark
        clubs = [name for name in seen if name.startswith("Club ")]
        assert len(clubs) == n and sum(not seen[name] for name in clubs) == 1, (
            len(clubs),
            pages,
        )
        assert "Ganador B 1" in seen and ("Ganador P 28" in seen) == (n == 92)
        (tmp / "fl27tree.txt").unlink()
        print(f"Tree {reg}: {n} teams on {pages} pages OK")
        return
    if domestic:
        cid, reg, n, pages = domestic
        assert mod.fl26_cupmode_type_cid(cid) == 5
        struct.pack_into("<I", screen, 0xC4, cid)
        original = screen.raw
        redraw(screen)
        initial = rendered.copy()
        assert any(not mark for _, _, mark in initial)
        if reg == 126:
            grouped = (user >> 14) in set(range(3008, 3020)) | set(range(3028, 3036))
            assert len(initial) == (20 if grouped else 16), (user >> 14, len(initial))
            print(
                f"BetPlay opens on the {'groups' if grouped else '1B ties'} for club {user >> 14} OK"
            )
        for page in range(1, pages):
            assert turn(screen, 1)
            assert screen.raw == original
        assert len(rendered) == n and len({x >> 14 for x, _, _ in rendered}) == n
        ordered = [
            team >> 14
            for team, _, _ in sorted(rendered, key=lambda row: row[0] & 0x3FFF)
        ]
        assert mod.fl26_cupmode_acle_layout() == (3177 if reg in (126, 539) else 3173)
        if reg == 272:
            assert len(sizes) == 12 and sizes.count(8) == 11 and sizes.count(4) == 1, (
                sizes
            )
            assert ordered.index(user >> 14) < 56
        elif reg == 31:
            assert sizes == [8] * 16, sizes
        else:
            assert sizes.count(5) == 4 and sizes.count(4) == 4, sizes
            assert set(ordered[:20]) == set(range(3008, 3020)) | set(range(3028, 3036))
        rendered.clear()
        assert turn(screen, 1) and rendered == initial
        assert turn(screen, -1)
        registered = (U * n)(
            *((x << 14) | (42 + i) for i, x in enumerate(reversed(ordered)))
        )
        order = mod.fl26_cupmode_draw_order
        order.argtypes = [ctypes.c_int, ctypes.POINTER(U), ctypes.c_int]
        assert order(reg, registered, n)
        assert [team >> 14 for team in registered] == ordered
        assert [team & 0x3FFF for team in registered] == list(
            reversed(range(42, 42 + n))
        )
        registered[0] = 0
        assert not order(reg, registered, n)
        print(f"Domestic {reg}: {n} teams, {pages} pages, order, user and byes OK")
        return
    if festival:
        assert mod.fl26_cupmode_type_cid(3172) == 5
        assert mod.fl26_cupmode_acle_layout() == 3172
        struct.pack_into("<I", screen, 0xC4, 3172)
        (tmp / "fl27u15.txt").write_text(
            "".join(f"{i} Team {i}\n" for i in range(82000, 82189)), encoding="ascii"
        )
        widget = ctypes.create_string_buffer(0x110)
        hidden = []
        headers = []

        @ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p)
        def panel(_, name):
            if name.startswith(b"p_team_") or name in (b"groupName", b"c_team_5"):
                return ctypes.addressof(widget)

        @ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_int, ctypes.c_int)
        def visible(ptr, flag, mode):
            if ptr <= 6 and not flag:
                hidden.append(ptr)

        @ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_void_p, U, U)
        def title(_, text, *args):
            headers.append(ctypes.string_at(text).decode())

        vt = (ctypes.c_uint64 * 2)(0, ctypes.cast(panel, ctypes.c_void_p).value)
        struct.pack_into("<Q", widget, 0x98, ctypes.addressof(vt))
        put(
            0xE3DC90,
            b"\x48\xb8" + struct.pack("<Q", ctypes.addressof(widget)) + b"\xc3",
        )
        put(0xE5A790, bytes.fromhex("8d4201c3"))
        for addr, callback in ((0xE4C240, visible), (0xE48BF0, title)):
            put(
                addr,
                b"\x48\xb8"
                + struct.pack("<Q", ctypes.cast(callback, ctypes.c_void_p).value)
                + b"\xff\xe0",
            )
        original = screen.raw
        for page_index in range(8):
            if page_index:
                assert turn(screen, -1)
            else:
                redraw(screen)
            assert screen.raw == original
        assert len(rendered) == 189, len(rendered)
        assert sorted(team >> 14 for team, _, _ in rendered) == list(
            range(82000, 82189)
        )
        assert [team >> 14 for team, _, m in rendered if m == 0] == [user >> 14]
        assert sizes.count(6) == 29 and sizes.count(5) == 3
        assert all(name == f"Team {team >> 14}".encode() for team, name, _ in rendered)
        assert hidden == [6, 6, 6]
        assert len(headers) == 32
        labels = [title.split()[1] for title in headers]
        assert set(labels) == set("ABCDEFGHIJKLMNOPQRSTUVWXYZ") | {
            "A" + c for c in "ABCDEF"
        }
        assert {label for label, n in zip(labels, sizes) if n == 5} == {"I", "V", "AA"}
        before = [team >> 14 for team, _, _ in rendered]
        again = ctypes.CFUNCTYPE(None, ctypes.c_void_p)(call_target(0xB30A04))
        again(screen)
        assert headers[32:36] == headers[24:28]
        assert turn(screen, -1) and headers[36:40] == headers[28:32]
        put(0xE3DC90, b"\\x31\\xc0\\xc3")
        return before
    redraw(ctypes.addressof(screen))
    assert sizes == [4] * 8
    sizes.clear()
    widget = ctypes.create_string_buffer(0x110)

    @ctypes.CFUNCTYPE(ctypes.c_void_p, ctypes.c_void_p, ctypes.c_char_p)
    def child(_, name):
        if name in (b"p_team_0", b"p_team_1", b"c_team_15"):
            return ctypes.addressof(widget)

    vt = (ctypes.c_uint64 * 2)(0, ctypes.cast(child, ctypes.c_void_p).value)
    struct.pack_into("<Q", widget, 0x98, ctypes.addressof(vt))
    put(0xE3DC90, b"\x48\xb8" + struct.pack("<Q", ctypes.addressof(widget)) + b"\xc3")
    redraw(ctypes.addressof(screen))
    assert mod.fl26_cupmode_type_cid(8) == 8
    assert mod.fl26_cupmode_acle_layout() == 1
    mod.fl26_cupmode_type_cid(15)
    assert mod.fl26_cupmode_acle_layout() == 0
    focus = []

    @ctypes.CFUNCTYPE(None, ctypes.c_void_p, ctypes.c_int, ctypes.c_int)
    def capture(_, box, row):
        focus.append((box, row))

    put(
        0xE411F0,
        b"\x48\xb8"
        + struct.pack("<Q", ctypes.cast(capture, ctypes.c_void_p).value)
        + b"\xff\xe0",
    )
    get = ctypes.CFUNCTYPE(U, ctypes.c_void_p)
    group_at, row_at = get(call_target(0xB308D7)), get(call_target(0xB308E4))
    set_at = ctypes.CFUNCTYPE(
        None,
        ctypes.c_void_p,
        ctypes.c_int,
        ctypes.c_int,
        ctypes.c_byte,
        ctypes.c_float,
        ctypes.c_float,
    )(call_target(0xB303D5))
    for groups in (8, 2):
        per = 32 // groups
        page[1] = page[2] = start + groups * 2
        end = ctypes.addressof(views) + groups * 32
        struct.pack_into("<QQ", screen, 0x98, end, end)
        for i in range(groups):
            addr = ctypes.addressof(teams) + i * per * 4
            struct.pack_into(
                "<H6xQQQ", views, i * 32, ids[i], addr, addr + 4 * per, addr + 4 * per
            )
        for i in range(32):
            zone, row = divmod(i, 16)
            for address, value in ((0xE3D130, zone), (0xE3D120, row)):
                put(address, b"\xb8" + struct.pack("<I", value) + b"\xc3")
            assert group_at(screen) == ids[i // per]
            assert row_at(screen) == i % per
            set_at(screen, i // per, i % per, 1, 0, 0)
            assert focus[-1] == (zone, row)
    put(0xE3DC90, b"\x31\xc0\xc3")
    assert sizes == [16, 16], sizes
    assert len(rendered) == 64 and rendered[:32] == rendered[32:], (
        len(rendered),
        rendered[:1],
        rendered[32:33],
    )
    assert not lookup(None, teams[0])
    for i, (team, name, marker) in enumerate(rendered[:32]):
        assert team & 0x3FFF == i
        assert name == f"Club de prueba {team >> 14}".encode()
        assert marker == (0 if team >> 14 == user >> 14 else 255)
    drawn = [team >> 14 for team, _, _ in rendered[:32]]
    assert len(set(drawn)) == 32
    return drawn


def assign_groups(master, position, broken=False):
    count = 32 if master in (15, 33790, 4000) else 24
    per = 16 if master in (15, 4000) else 4
    rows = count // per + 1
    tables(7)
    session = ctypes.create_string_buffer(0x200)
    records = ctypes.create_string_buffer(rows * 0x314)
    start = ctypes.addressof(records)
    struct.pack_into("<QQ", session, 0x48, start, start + len(records))
    struct.pack_into("<I", session, 0x78, 7)
    ctypes.memset(ctypes.addressof(world) + setup_offset, 0xFF, 0x1A00)
    teams = [i << 14 for i in range(1000, 1000 + count)]
    user = (1040 << 14) | 8
    draw = teams[::-1]
    if not broken and count == 24:
        draw[(position + 1) % 24] = 1039 << 14
    draw[position] = user
    struct.pack_into("<I", world, setup_offset + 0x8C, user)
    struct.pack_into(f"<{count}I", records, 0x170, *teams)
    for g in range(rows):
        off = g * 0x314
        struct.pack_into("<H", records, off, master + 1024 * g)
        struct.pack_into("<H", records, off + 0x76, master if g else 0xFFFF)
        struct.pack_into("<H", records, off + 0x30A, per if g else count)
        if g:
            row = setup_offset + 0x120 + (g - 1) * 0xC4
            picks = draw[g * 4 - 4 : g * 4]
            if broken and g == 1:
                picks = [0, user, user, 68075 << 14]
            struct.pack_into(
                "<H2x4I", world, row, (9 if count == 32 else 41) + 1024 * g, *picks
            )
    if master in (15, 4000):
        preview = elite_preview(user)
    submitted.clear()
    ctypes.CFUNCTYPE(None, ctypes.c_void_p)(base + 0x126BE60)(ctypes.addressof(session))
    if count == 32:
        put(0x126F006, bytes.fromhex("5dc3"))
        start_cup = ctypes.CFUNCTYPE(None, ctypes.c_void_p)(base + 0x126F000)
        flags = [g * 0x314 + 0x305 for g in range(1, rows)]
        for off in flags:
            records[off] = b"\x80"
        last = (rows - 1) * 0x314 + 0x170
        saved = records[last : last + 4]
        records[last : last + 4] = records[0x314 + 0x170 : 0x314 + 0x174]
        start_cup(ctypes.addressof(session))
        assert all(records[off] == b"\x80" for off in flags)
        records[last : last + 4] = saved
        start_cup(ctypes.addressof(session))
        assert all(records[off] == b"\x81" for off in flags)
    assert len(submitted) == len(set(t >> 14 for t in submitted)) == count, submitted
    assert submitted.count(user) == 1 and set(submitted) <= set(
        teams + [user, 1039 << 14]
    )
    if master == 15:
        assert [t >> 14 for t in submitted] == preview
        print(
            "ACLE: 32 native records, user marker, repeat redraw and identical registration OK"
        )
        assert len(submitted) == 32
        assert set(submitted[:16]) == set(teams[:4] + [user] + teams[5:16])
        assert set(submitted[16:]) == set(teams[16:])
    elif not broken:
        assert submitted == draw
    for j, team in enumerate(submitted):
        off = (1 + j // per) * 0x314 + 0x170 + 4 * (j % per)
        assert struct.unpack_from("<I", records, off)[0] == (team & ~0x3FFF | (12 + j))


assign_groups(15, 3)


def assign_festival():
    tables(7)
    session = ctypes.create_string_buffer(0x200)
    ids = [
        3831 + b + 1024 * j
        for b, groups in enumerate((8, 8, 8, 5, 3))
        for j in range(groups + 1)
    ]
    if table := os.getenv("FL27_U15_REGULATIONS"):
        import mkleague
        import pesdb

        raw = pesdb.wesys_unpack(Path(table).read_bytes())
        selected = [
            row
            for row in pesdb.rows(raw, mkleague.REG)
            if mkleague.reg_cid(row) == 3172
        ]
        filtered = [struct.unpack_from("<H", row, 2)[0] for row in selected]
        assert sorted(filtered) == sorted(ids), (
            "U15 session",
            len(filtered),
            "expected 37",
        )
        ids = filtered
    records = ctypes.create_string_buffer(len(ids) * 0x314)
    start = ctypes.addressof(records)
    struct.pack_into("<QQ", session, 0x48, start, start + len(records))
    struct.pack_into("<I", session, 0x78, 7)
    for i, reg in enumerate(ids):
        assert group_dates(reg) == [v for j in range(5) for v in (62 + 3 * j, j, 2)]
        struct.pack_into("<H", records, i * 0x314, reg)
        parent = (
            struct.unpack_from("<H", selected[i], 6)[0]
            if table
            else 3831 + (reg - 3831) % 1024
        )
        struct.pack_into("<H", records, i * 0x314 + 0x76, parent)
    for index in (0, 48, 96, 144, 174, 188):
        ctypes.memset(ctypes.addressof(world) + setup_offset, 0xFF, 0x1A00)
        user = ((82000 + index) << 14) | 8
        struct.pack_into("<I", world, setup_offset + 0x8C, user)
        shown = elite_preview(user, festival=True)
        submitted.clear()
        ctypes.CFUNCTYPE(None, ctypes.c_void_p)(base + 0x126BE60)(
            ctypes.addressof(session)
        )
        assert len(submitted) == 189 and submitted.count(user) == 1, (
            index,
            len(submitted),
        )
        assert {t >> 14 for t in submitted} == set(shown)
        ctypes.CFUNCTYPE(None, ctypes.c_void_p)(base + 0x126F000)(
            ctypes.addressof(session)
        )
        assert (
            sum(bool(records.raw[i * 0x314 + 0x305] & 1) for i in range(len(ids))) == 32
        )
    print(
        "U15: 189 registered, 32 active groups, user from each block and last slot OK"
    )


assign_festival()
if test_kcup:
    for spec, team in [
        ((4074, 272, 92, 3), 75),
        ((24, 31, 128, 4), 215),
        ((123, 126, 36, 2), 3015),
        ((123, 126, 36, 2), 3000),
        ((123, 126, 36, 2), 3027),
    ]:
        user = team << 14
        struct.pack_into("<I", world, setup_offset + 0x8C, user)
        elite_preview(user, domestic=spec)
        if spec[1] in (31, 272):
            elite_preview(
                user, tree=(spec[0], spec[1], spec[2], 19 if spec[1] == 31 else 16)
            )
    big_file = tmp / "fl26cupbig.txt"
    big_file.write_text("capacity 272 64\n" + old_big, encoding="ascii")
    reload_big(
        (str(tmp) + "\\").encode(),
        272,
        (U * 1)(),
        (ctypes.c_ushort * 1)(),
        1,
        None,
        0,
        0xFFFFFFFF,
        0xFFFFFFFF,
    )
    elite_preview(75 << 14, tree=(4074, 272, 64, 9))
    big256 = "capacity 272 256\n" + "".join(
        "big 272 %d %s\n" % (lg, " ".join(str(5000 + 1000 * i + j) for j in range(40)))
        for i, lg in enumerate((17, 79, 365, 366, 367, 368, 951, 1629))
    )
    big_file.write_text(big256, encoding="ascii")
    reload_big(
        (str(tmp) + "\\").encode(),
        272,
        (U * 1)(),
        (ctypes.c_ushort * 1)(),
        1,
        None,
        0,
        0xFFFFFFFF,
        0xFFFFFFFF,
    )
    elite_preview(5000 << 14, tree=(4074, 272, 256, 37))
    big_file.write_text(big_fixture, encoding="ascii")
    reload_big(
        (str(tmp) + "\\").encode(),
        272,
        (U * 1)(),
        (ctypes.c_ushort * 1)(),
        1,
        None,
        0,
        0xFFFFFFFF,
        0xFFFFFFFF,
    )
    for seed in (114, 77992):
        user = seed << 14
        struct.pack_into("<I", world, setup_offset + 0x8C, user)
        elite_preview(user, intercontinental=True)
        elite_preview(user, pair=True)
for position in range(32):
    assign_groups(33790, position)

for master in (33800, 44):
    for position in range(24):
        assign_groups(master, position)
    assign_groups(master, 1, True)
print("AFCON/AFC: 24 altas distintas en los seis grupos; 50 sorteos OK")
print(
    "alta nativa OK: antes 0, ahora los dos finalistas, con los handles devueltos por el registro"
)
assert "dates: 3 case(s) of the date switch, 3 function(s)" in log, log[-600:]
assert "dates: 2 knockout cup(s) of ours dated as the shipped cup they copy" in log, (
    log[-600:]
)
mod.fl26_cupmode_type_cid.restype = ctypes.c_uint
assert (
    mod.fl26_cupmode_type_cid(4074),
    mod.fl26_cupmode_type_cid(15),
    mod.fl26_cupmode_type_cid(999),
) == (5, 36, 999)
print("sorteo OK: la Carabao (cid 4074) abre el sorteo paginado (cid 5)")

# a cup of more than 48 clubs: START's call of 0x141269090 goes through a stub, and the cup's list is the
# user's club, the picked ones and the fl26cupbig.txt clubs, each once, in place k, with its league line
assert (
    f"big: {2 if test_kcup else 1} cup(s) of fl26cupbig.txt can hold up to 256 clubs"
    in log
), log[-800:]
stubs = []
for site in (0x126F770, 0x126F976):
    assert ctypes.string_at(base + site, 1) == b"\xe8"
    stubs.append(
        base + site + 5 + struct.unpack("<i", ctypes.string_at(base + site + 1, 4))[0]
    )
stub = stubs[0]
assert stubs[0] == stubs[1] and stub != base + 0x1269090, [hex(v) for v in stubs]
assert ctypes.string_at(stub, 7) == bytes.fromhex("514883ec3048b8")
assert struct.unpack("<Q", ctypes.string_at(stub + 7, 8))[0] == base + 0x1269090
print(
    "lista de equipos OK: las llamadas de 0x14126f770 (Modo Copa) y 0x14126f976 pasan por un stub que llama a 0x141269090 y luego al modulo"
)
mod.fl26_cupmode_big_list_at.restype = ctypes.c_int
mod.fl26_cupmode_big_list_at.argtypes = [
    ctypes.c_char_p,
    ctypes.c_uint,
    ctypes.c_void_p,
    ctypes.c_void_p,
    ctypes.c_int,
    ctypes.c_void_p,
    ctypes.c_int,
    ctypes.c_uint32,
    ctypes.c_uint32,
]
bo, bl = (ctypes.c_uint32 * 256)(), (ctypes.c_uint16 * 256)()
pk = (ctypes.c_uint32 * 48)(*([E] * 48))
pk[0], pk[1] = 12 << 14, 900 << 14
d = (str(tmp) + "\\").encode()
n = mod.fl26_cupmode_big_list_at(d, 272, bo, bl, 102, pk, 48, E, 21 << 14 | 7)
assert n == 6, n
assert list(bo[:n]) == [
    21 << 14 | 0,
    12 << 14 | 1,
    900 << 14 | 2,
    10 << 14 | 3,
    11 << 14 | 4,
    20 << 14 | 5,
], [hex(v) for v in bo[:n]]
assert list(bl[:n]) == [79, 17, 0, 17, 17, 79], list(bl[:n])
assert mod.fl26_cupmode_big_list_at(d, 272, bo, bl, 4, pk, 48, E, 0xFFFFFFFF) == 4
assert [v >> 14 for v in bo[:4]] == [12, 900, 10, 11]
assert mod.fl26_cupmode_big_list_at(d, 31, bo, bl, 102, pk, 48, E, 0xFFFFFFFF) == -1
big = "".join(
    "big 272 %d %s\n" % (lg, " ".join(str(100 * lg + j) for j in range(30)))
    for lg in (17, 79, 365, 366)
)
(tmp / "fl26cupbig.txt").write_text(big, encoding="ascii")
assert mod.fl26_cupmode_big_list_at(d, 272, bo, bl, 102, pk, 48, E, 0xFFFFFFFF) == 102
assert len({v >> 14 for v in bo[:102]}) == 102 and [
    v & 0x3FFF for v in bo[:102]
] == list(range(102))
print(
    "copa grande OK: el usuario primero, los elegidos, los de cada liga una vez, sitio k, tope de 256"
)
mod.fl26_cupmode_big_on.restype = ctypes.c_int
mod.fl26_cupmode_big_on.argtypes = [ctypes.c_uint16]
assert mod.fl26_cupmode_big_on(272) == 0
mod.fl26_cupmode_big_reg.restype = ctypes.c_int
mod.fl26_cupmode_big_clubs.restype = ctypes.c_int
mod.fl26_cupmode_big_clubs.argtypes = [
    ctypes.c_uint16,
    ctypes.c_uint16,
    ctypes.c_void_p,
    ctypes.c_int,
]
assert (
    mod.fl26_cupmode_big_reg() == 0
    and mod.fl26_cupmode_big_clubs(272, 17, bo, 102) == 0
)
mod.fl26_cupmode_big_user.restype = ctypes.c_uint32
mod.fl26_cupmode_big_user.argtypes = [ctypes.c_uint16]
assert mod.fl26_cupmode_big_user(272) == 0
print(
    "kcup OK: fuera de una temporada del Modo Copa con copa grande, big_on, big_reg, big_clubs y big_user dan 0"
)


def case_of(reg):
    k = ctypes.string_at(base + 0x15802E8 + reg - 1, 1)[0]
    return base + struct.unpack("<i", ctypes.string_at(base + 0x15801EC + 4 * k, 4))[0]


stubs = {}
for reg, fn in ((7, 0x1585860), (23, 0x1582B30), (24, 0x1582B30), (31, 0x1584E00)):
    t = case_of(reg)
    to = t + 22 + struct.unpack("<i", ctypes.string_at(t + 18, 4))[0]
    assert to != base + fn, "reg %d still jumps to its function" % reg
    assert struct.unpack("<Q", ctypes.string_at(to + 21, 8))[0] == base + fn, (
        "the stub of %d calls another function" % reg
    )
    stubs[reg] = to
assert stubs[23] == stubs[24]
assert (
    case_of(9)
    == base + struct.unpack("<i", read(0x15801EC + 4 * read(0x15802E8 + 8, 1)[0], 4))[0]
)
print(
    "casos OK: Supercopa, FA Cup (y las que comparten su funcion) y Copa do Brasil van a su stub"
)

fa = read(0x298E950, 14 * 12)
put(
    0x1582B30, bytes.fromhex("488b0248 05 a800000048894208c3".replace(" ", ""))
)  # end = begin + 14 records
buf = ctypes.create_string_buffer(14 * 12)
vec = (ctypes.c_uint64 * 3)()
stub = ctypes.CFUNCTYPE(
    ctypes.c_uint64, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_void_p
)(stubs[23])
scratch = ctypes.create_string_buffer(64)


def run_fa(mode, reg=23):
    put(
        0x149A470,
        bytes.fromhex("48b8") + struct.pack("<Q", base + 0x100) + bytes.fromhex("c3"),
    )
    put(0x149F4F0, bytes.fromhex("b8") + struct.pack("<I", mode) + bytes.fromhex("c3"))
    ctypes.memmove(buf, fa, len(fa))
    vec[0] = vec[1] = ctypes.addressof(buf)
    vec[2] = ctypes.addressof(buf) + len(fa)
    stub(reg, ctypes.addressof(vec), ctypes.addressof(scratch))
    assert vec[1] == vec[0] + len(fa)
    return [struct.unpack_from("<3I", buf.raw, 12 * i) for i in range(14)]


lm = run_fa(9)
assert [r[0] for r in lm] == [
    struct.unpack_from("<I", fa, 12 * i)[0] for i in range(14)
], "another mode must keep the days"
cup = run_fa(7)
assert [r[0] for r in cup] == [
    62,
    65,
    72,
    75,
    82,
    85,
    92,
    95,
    102,
    105,
    112,
    115,
    112,
    115,
], [r[0] for r in cup]
assert [r[1:] for r in cup] == [r[1:] for r in lm], "kinds and legs must stay"
assert [r[0] for r in run_fa(7, reg=40)] == [r[0] for r in lm], (
    "a cup not in the list keeps its days"
)
print(
    "fechas OK: FA Cup en el Modo Copa del dia 62 al 115 (4 mar - 26 abr), en la LM las del juego"
)

# the whole switch (0x14157f810) for the Carabao Cup (272, above its last case): the default's jump goes to
# the FA Cup's stub in Cup mode only
put(0x14B6A60, bytes.fromhex("31c0c3"))
switch = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64, ctypes.c_void_p)(
    base + 0x157F810
)


def run_switch(mode, reg):
    run_fa(mode)
    ctypes.memmove(buf, fa, len(fa))
    vec[1] = vec[0]
    switch(reg, ctypes.addressof(vec))
    n = (vec[1] - vec[0]) // 12
    return [struct.unpack_from("<3I", buf.raw, 12 * i) for i in range(n)]


assert ctypes.string_at(base + 0x157F84B, 2) == b"\x0f\x87"
assert [r[0] for r in run_switch(7, 272)] == [r[0] for r in cup], (
    "the Carabao Cup must be dated as the FA Cup in Cup mode"
)
assert [r[1:] for r in run_switch(7, 272)] == [r[1:] for r in lm]
assert run_switch(9, 272) == [], (
    "the Master League's Carabao Cup is the kcup's: no record from the switch"
)
assert run_switch(7, 300) == [], "a cup not in the list stays undated"
assert [r[0] for r in run_switch(7, 23)] == [r[0] for r in cup], (
    "the FA Cup's own case through the whole switch"
)
print(
    "carabao OK: la 272 en el Modo Copa con las fechas de la FA Cup desde el dia 62; en la LM, nada del switch"
)
print((tmp / "fl26cupmode.log").read_text().splitlines()[-1])

(tmp / "fl26cupmode.txt").write_text(
    "cup 7 7 46 46 0 4\ncup 23 23 46 46 0 15\n", encoding="ascii"
)
print("OK")

if "--acle-emit" in sys.argv:
    harness = ctypes.CDLL(
        str(Path(sys.argv[sys.argv.index("--acle-emit") + 1]).resolve())
    )
    put(0x13F38C9, read(0x13F38C9, 5))
    put(0x13F4430, read(0x13F4430, 0x447))
    for site in (0x1579EE0, 0x1579DB0):
        put(site, b"\x31\xc0\xc3")
    harness.test_acle_emit.argtypes = [ctypes.c_uint64]
    status = harness.test_acle_emit(base)
    assert status == 0, status
    print("ACLE: patched call, 64+64 fixtures over eight dates, mock emitter OK")
