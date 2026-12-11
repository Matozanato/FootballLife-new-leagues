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
put(0x157e760, read(0x157e760, 0x100))
put(0x26d2490, read(0x26d2490, 251 * 0x14))
put(0x34fdf00, (tmp / "t.bin").read_bytes())
groups = bytearray(read(0x297d800, 28 * 0x18))
for k in range(28):
    ptr, n = struct.unpack_from("<QI", groups, k * 0x18 + 8)
    rva = ptr - 0x140000000
    put(rva, read(rva, 4 * n))
    struct.pack_into("<Q", groups, k * 0x18 + 8, base + rva)
put(0x297d800, bytes(groups))

lookup = ctypes.CFUNCTYPE(ctypes.c_uint8, ctypes.c_uint16, ctypes.c_void_p)(base + 0x14fdbc0)


def find(reg, raw=False):
    out = ctypes.create_string_buffer(0x200)
    ok = lookup(reg, out)
    if raw:
        return out.raw[:0x108] if ok & 1 else None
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
(tmp / "fl26cupmode.txt").write_text("cup 2287 2288 9 10 8\ncup 2281 2282 41 42 8\ncup 7 7 46 46 0\ncup 23 23 46 46 0\n"
                                     "cup 272 272 23 23 0\n", encoding="ascii")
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

P, U = ctypes.POINTER(ctypes.c_ubyte), ctypes.c_uint32


def tables(mode):
    put(0x149a470, bytes.fromhex("48b8") + struct.pack("<Q", base + 0x100) + bytes.fromhex("c3"))
    put(0x149f4f0, bytes.fromhex("b8") + struct.pack("<I", mode) + bytes.fromhex("c3"))
    c, g, w = P(), P(), P()
    nc, ng, nw = U(), U(), U()
    assert mod.fl26_cupmode_event_tables(ctypes.byref(c), ctypes.byref(nc), ctypes.byref(g), ctypes.byref(ng),
                                         ctypes.byref(w), ctypes.byref(nw))
    def rows(p, n):
        raw = ctypes.string_at(p, n * 0x14)
        return {struct.unpack_from("<H", raw, k * 0x14)[0]: raw[k * 0x14 + 2:(k + 1) * 0x14] for k in range(n)}
    return (nc.value, rows(c, nc.value)), (ng.value, rows(g, ng.value)), ctypes.addressof(w.contents), \
        ctypes.addressof(c.contents), ctypes.addressof(g.contents)


for reg, like in ((2287, 9), (2288, 10)):
    mine, tmpl = find(reg, True), find(like, True)
    assert mine[0x38:0x40] == b"\xff" * 8 and mine[0x44:0x4c] == b"\xff" * 8, reg
    assert mine[2:0x38] == tmpl[2:0x38] and mine[0x4c:] == tmpl[0x4c:], reg
print("fichas OK: sin nombre ni textos de la plantilla, el resto igual")
mine, tmpl = find(272, True), find(23, True)
assert mine and mine[0x28] == 1 and mine[0x38:0x40] == b"\xff" * 8, "the Carabao Cup must copy the FA Cup's rounds"
assert mine[2:0x38] == tmpl[2:0x38] and mine[0x4c:] == tmpl[0x4c:]
print("ficha OK: la Carabao (272) con las rondas de la FA Cup y la marca del Modo Copa")
(n, ev), (n0, ev0), now, cup_at, game_at = tables(7)
assert n == 251 + 11, n
for reg, like in [(2287, 9), (2288, 10)] + [(2287 + 1024 * k, 1033) for k in range(1, 9)]:
    assert ev[reg] == ev[like], (reg, ev.get(reg))
assert struct.unpack_from("<I", ev[2287], 14)[0] == 2
print("calendario OK: 10 filas nuevas con el evento", struct.unpack_from("<I", ev[2287], 14)[0])
assert ev[7] == ev[10] and ev0[7] != ev[7], "the Super Cup must start on the Libertadores knockout's event in Cup mode"
assert ev[23] == ev[10] and ev[272] == ev[10], "the FA Cup and the Carabao Cup must start on event 2 in Cup mode"
print("calendario OK: la Supercopa (7) con el evento 2 en el Modo Copa; en la LM, su evento", struct.unpack_from("<I", ev0[7], 14)[0])
assert ctypes.string_at(base + 0x157e77d, 1) == b"\xe9", "the event read is not switched"
assert n0 == 251 and 2287 not in ev0 and all(ev0[r] == ev[r] for r in ev0 if r < 176 and r not in (7, 23)), "the game's table changed"
assert now == cup_at, "Cup mode must read the extended table"
assert tables(2)[2] == game_at, "another mode must read the game's own table"
print("eventos OK: tabla ampliada en el Modo Copa, la del juego (251 filas) en cualquier otro modo")

# run the switch itself: a wrapper keeps rdi/rbp (the stub sets them) and calls the site with the
# stack as the game has it there; the code after the pair is replaced by "store ebp, return rdi"
cell = base + 0x200
put(0x157e789, bytes.fromhex("48b9") + struct.pack("<Q", cell) + bytes.fromhex("892948 89f8c3".replace(" ", "")))
put(0x300, bytes.fromhex("5755e8") + struct.pack("<i", 0x157e77d - (0x300 + 7)) + bytes.fromhex("5d5fc3"))
run = ctypes.CFUNCTYPE(ctypes.c_uint64)(base + 0x300)
for mode, want, rows in ((7, cup_at, n), (2, game_at, n0)):
    tables(mode)
    got = run()
    assert got == want and struct.unpack("<I", ctypes.string_at(cell, 4))[0] == rows, (mode, hex(got), hex(want))
print("salto OK: el stub de 0x14157e77d deja la tabla y las filas de cada modo")
# a knockout's clubs: slot k is id << 14 | k (its place in the team table), the user's club forced in
mod.fl26_cupmode_ko_fill.restype = ctypes.c_int
mod.fl26_cupmode_ko_fill.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32, ctypes.c_uint32]
E = 5 << 14
out = (ctypes.c_uint32 * 48)()
row = (ctypes.c_uint32 * 48)(*([E | 0] * 48))
row[0], row[1] = 79025 << 14, 2717 << 14
assert mod.fl26_cupmode_ko_fill(out, row, 48, E, 2717 << 14 | 9) == 2
assert list(out[:2]) == [79025 << 14 | 0, 2717 << 14 | 1], [hex(v) for v in out[:2]]
assert mod.fl26_cupmode_ko_fill(out, row, 48, E, 101 << 14 | 3) == 3
assert list(out[:3]) == [79025 << 14 | 0, 2717 << 14 | 1, 101 << 14 | 2]
assert mod.fl26_cupmode_ko_fill(out, row, 48, E, 0xffffffff) == 2
print("eliminatoria OK: el club k en el sitio k de la tabla (79025@0, 2717@1), el del usuario metido al final")

# the dates of a shipped knockout cup: the case of the date switch (0x14157f810) for the Super Cup and the
# FA Cup jumps to a stub; in Cup mode the records the cup's function adds are laid from day 62
put(0x157f810, read(0x157f810, 0xa00))
put(0x15801ec, read(0x15801ec, 0x200))
(tmp / "fl26cupmode.txt").write_text("cup 2287 2288 9 10 8\ncup 7 7 46 46 0\ncup 23 23 46 46 0 15\ncup 31 31 46 46 0\n"
                                     "cup 272 272 23 23 0 4074\n", encoding="ascii")
put(0x126f976, read(0x126f976, 5))
put(0x126f770, read(0x126f770, 5))
(tmp / "fl26cupbig.txt").write_text("# test\nbig 272 17 10 11 12\nbig 272 79 20 11 21\n", encoding="ascii")
mod.fl26_cupmode_draw_at.argtypes = [ctypes.c_uint64, ctypes.c_char_p]
mod.fl26_cupmode_draw_at(base, (str(tmp) + "\\").encode())
log = (tmp / "fl26cupmode.log").read_text()
assert "dates: 3 case(s) of the date switch, 3 function(s)" in log, log[-600:]
assert "dates: 1 knockout cup(s) of ours dated as the shipped cup they copy" in log, log[-600:]
mod.fl26_cupmode_type_cid.restype = ctypes.c_uint
assert (mod.fl26_cupmode_type_cid(4074), mod.fl26_cupmode_type_cid(15), mod.fl26_cupmode_type_cid(999)) == (36, 36, 999)
print("sorteo OK: la Carabao (cid 4074) abre la pantalla de la FA Cup (cid 36)")

# a cup of more than 48 clubs: START's call of 0x141269090 goes through a stub, and the cup's list is the
# user's club, the picked ones and the fl26cupbig.txt clubs, each once, in place k, with its league line
assert "big: 1 cup(s) of fl26cupbig.txt can hold up to 102 clubs" in log, log[-800:]
stubs = []
for site in (0x126f770, 0x126f976):
    assert ctypes.string_at(base + site, 1) == b"\xe8"
    stubs.append(base + site + 5 + struct.unpack("<i", ctypes.string_at(base + site + 1, 4))[0])
stub = stubs[0]
assert stubs[0] == stubs[1] and stub != base + 0x1269090, [hex(v) for v in stubs]
assert ctypes.string_at(stub, 7) == bytes.fromhex("514883ec3048b8")
assert struct.unpack("<Q", ctypes.string_at(stub + 7, 8))[0] == base + 0x1269090
print("lista de equipos OK: las llamadas de 0x14126f770 (Modo Copa) y 0x14126f976 pasan por un stub que llama a 0x141269090 y luego al modulo")
mod.fl26_cupmode_big_list_at.restype = ctypes.c_int
mod.fl26_cupmode_big_list_at.argtypes = [ctypes.c_char_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_void_p, ctypes.c_int,
                                         ctypes.c_void_p, ctypes.c_int, ctypes.c_uint32, ctypes.c_uint32]
bo, bl = (ctypes.c_uint32 * 102)(), (ctypes.c_uint16 * 102)()
pk = (ctypes.c_uint32 * 48)(*([E] * 48))
pk[0], pk[1] = 12 << 14, 900 << 14
d = (str(tmp) + "\\").encode()
n = mod.fl26_cupmode_big_list_at(d, 272, bo, bl, 102, pk, 48, E, 21 << 14 | 7)
assert n == 6, n
assert list(bo[:n]) == [21 << 14 | 0, 12 << 14 | 1, 900 << 14 | 2, 10 << 14 | 3, 11 << 14 | 4, 20 << 14 | 5], [hex(v) for v in bo[:n]]
assert list(bl[:n]) == [79, 17, 0, 17, 17, 79], list(bl[:n])
assert mod.fl26_cupmode_big_list_at(d, 272, bo, bl, 4, pk, 48, E, 0xffffffff) == 4
assert [v >> 14 for v in bo[:4]] == [12, 900, 10, 11]
assert mod.fl26_cupmode_big_list_at(d, 31, bo, bl, 102, pk, 48, E, 0xffffffff) == -1
big = "".join("big 272 %d %s\n" % (lg, " ".join(str(100 * lg + j) for j in range(30))) for lg in (17, 79, 365, 366))
(tmp / "fl26cupbig.txt").write_text(big, encoding="ascii")
assert mod.fl26_cupmode_big_list_at(d, 272, bo, bl, 102, pk, 48, E, 0xffffffff) == 102
assert len({v >> 14 for v in bo[:102]}) == 102 and [v & 0x3fff for v in bo[:102]] == list(range(102))
print("copa grande OK: el usuario primero, los elegidos, los de cada liga una vez, sitio k, tope de 102")
mod.fl26_cupmode_big_on.restype = ctypes.c_int
mod.fl26_cupmode_big_on.argtypes = [ctypes.c_uint16]
assert mod.fl26_cupmode_big_on(272) == 0
mod.fl26_cupmode_big_reg.restype = ctypes.c_int
mod.fl26_cupmode_big_clubs.restype = ctypes.c_int
mod.fl26_cupmode_big_clubs.argtypes = [ctypes.c_uint16, ctypes.c_uint16, ctypes.c_void_p, ctypes.c_int]
assert mod.fl26_cupmode_big_reg() == 0 and mod.fl26_cupmode_big_clubs(272, 17, bo, 102) == 0
mod.fl26_cupmode_big_user.restype = ctypes.c_uint32
mod.fl26_cupmode_big_user.argtypes = [ctypes.c_uint16]
assert mod.fl26_cupmode_big_user(272) == 0
print("kcup OK: fuera de una temporada del Modo Copa con copa grande, big_on, big_reg, big_clubs y big_user dan 0")


def case_of(reg):
    k = ctypes.string_at(base + 0x15802e8 + reg - 1, 1)[0]
    return base + struct.unpack("<i", ctypes.string_at(base + 0x15801ec + 4 * k, 4))[0]


stubs = {}
for reg, fn in ((7, 0x1585860), (23, 0x1582b30), (24, 0x1582b30), (31, 0x1584e00)):
    t = case_of(reg)
    to = t + 22 + struct.unpack("<i", ctypes.string_at(t + 18, 4))[0]
    assert to != base + fn, "reg %d still jumps to its function" % reg
    assert struct.unpack("<Q", ctypes.string_at(to + 21, 8))[0] == base + fn, "the stub of %d calls another function" % reg
    stubs[reg] = to
assert stubs[23] == stubs[24]
assert case_of(9) == base + struct.unpack("<i", read(0x15801ec + 4 * read(0x15802e8 + 8, 1)[0], 4))[0]
print("casos OK: Supercopa, FA Cup (y las que comparten su funcion) y Copa do Brasil van a su stub")

fa = read(0x298e950, 14 * 12)
put(0x1582b30, bytes.fromhex("488b02" "48 05 a8000000" "48894208" "c3".replace(" ", "")))   # end = begin + 14 records
buf = ctypes.create_string_buffer(14 * 12)
vec = (ctypes.c_uint64 * 3)()
stub = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64, ctypes.c_void_p, ctypes.c_void_p)(stubs[23])
scratch = ctypes.create_string_buffer(64)


def run_fa(mode, reg=23):
    put(0x149a470, bytes.fromhex("48b8") + struct.pack("<Q", base + 0x100) + bytes.fromhex("c3"))
    put(0x149f4f0, bytes.fromhex("b8") + struct.pack("<I", mode) + bytes.fromhex("c3"))
    ctypes.memmove(buf, fa, len(fa))
    vec[0] = vec[1] = ctypes.addressof(buf)
    vec[2] = ctypes.addressof(buf) + len(fa)
    stub(reg, ctypes.addressof(vec), ctypes.addressof(scratch))
    assert vec[1] == vec[0] + len(fa)
    return [struct.unpack_from("<3I", buf.raw, 12 * i) for i in range(14)]


lm = run_fa(9)
assert [r[0] for r in lm] == [struct.unpack_from("<I", fa, 12 * i)[0] for i in range(14)], "another mode must keep the days"
cup = run_fa(7)
assert [r[0] for r in cup] == [62, 65, 72, 75, 82, 85, 92, 95, 102, 105, 112, 115, 112, 115], [r[0] for r in cup]
assert [r[1:] for r in cup] == [r[1:] for r in lm], "kinds and legs must stay"
assert [r[0] for r in run_fa(7, reg=40)] == [r[0] for r in lm], "a cup not in the list keeps its days"
print("fechas OK: FA Cup en el Modo Copa del dia 62 al 115 (4 mar - 26 abr), en la LM las del juego")

# the whole switch (0x14157f810) for the Carabao Cup (272, above its last case): the default's jump goes to
# the FA Cup's stub in Cup mode only
put(0x14b6a60, bytes.fromhex("31c0c3"))
switch = ctypes.CFUNCTYPE(ctypes.c_uint64, ctypes.c_uint64, ctypes.c_void_p)(base + 0x157f810)


def run_switch(mode, reg):
    run_fa(mode)
    ctypes.memmove(buf, fa, len(fa))
    vec[1] = vec[0]
    switch(reg, ctypes.addressof(vec))
    n = (vec[1] - vec[0]) // 12
    return [struct.unpack_from("<3I", buf.raw, 12 * i) for i in range(n)]


assert ctypes.string_at(base + 0x157f84b, 2) == b"\x0f\x87"
assert [r[0] for r in run_switch(7, 272)] == [r[0] for r in cup], "the Carabao Cup must be dated as the FA Cup in Cup mode"
assert [r[1:] for r in run_switch(7, 272)] == [r[1:] for r in lm]
assert run_switch(9, 272) == [], "the Master League's Carabao Cup is the kcup's: no record from the switch"
assert run_switch(7, 300) == [], "a cup not in the list stays undated"
assert [r[0] for r in run_switch(7, 23)] == [r[0] for r in cup], "the FA Cup's own case through the whole switch"
print("carabao OK: la 272 en el Modo Copa con las fechas de la FA Cup desde el dia 62; en la LM, nada del switch")
print((tmp / "fl26cupmode.log").read_text().splitlines()[-1])

(tmp / "fl26cupmode.txt").write_text("cup 7 7 46 46 0 4\ncup 23 23 46 46 0 15\n", encoding="ascii")
print("OK")
