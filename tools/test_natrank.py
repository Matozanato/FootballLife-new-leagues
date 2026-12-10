# -*- coding: utf-8 -*-
"""Run fl26contrank and then fl26natrank against the exe's own bytes, in LuaJIT, and check what
they leave: menus, button tables and where every patched instruction goes. Nothing runs the game.

    python tools/test_natrank.py <FL_2027.exe> <SiderAddons dir>      (needs lupa, capstone)
"""
import ctypes
import struct
import sys
from pathlib import Path

import capstone
import lupa.luajit21 as lupa

HERE = Path(__file__).resolve().parent
exe, sider = sys.argv[1], sys.argv[2]
data = open(exe, "rb")
hdr = data.read(4096)
pe = struct.unpack_from("<I", hdr, 0x3c)[0]
SEC = []
for k in range(struct.unpack_from("<H", hdr, pe + 6)[0]):
    o = pe + 24 + struct.unpack_from("<H", hdr, pe + 20)[0] + 40 * k
    vs, va, rs, ro = struct.unpack_from("<4I", hdr, o + 8)
    SEC.append((va, vs, ro, rs))
written = {}


def in_exe(va):
    rva = va - 0x140000000
    return any(v <= rva < v + max(s, r) for v, s, _, r in SEC)


def read(va, n):
    va, n = int(va), int(n)
    if not in_exe(va):
        return ctypes.string_at(va, n)
    rva = va - 0x140000000
    for v, s, off, raw in SEC:
        if v <= rva < v + max(s, raw):
            data.seek(off + rva - v)
            out = bytearray(data.read(max(0, min(n, v + raw - rva))))
            out += bytes(n - len(out))
    for i in range(n):
        if va + i in written:
            out[i] = written[va + i]
    return bytes(out)


def write(va, b):
    assert in_exe(int(va)), hex(int(va))
    for i, x in enumerate(b):
        written[int(va) + i] = x


lines = []
lua = lupa.LuaRuntime(encoding=None, unpack_returned_tuples=True)
g = lua.globals()
g[b"log"] = lambda s: lines.append(s.decode("utf-8", "replace"))
g[b"memory"] = lua.table_from({b"read": read, b"write": write})
lua.execute(b'ffi = require("ffi")')
ctx = lua.table_from({b"sider_dir": (sider.rstrip("/\\") + "\\").encode()})
mods = {}
for name in ("fl26rankbest", "fl26contrank", "fl26natrank"):
    src = (HERE.parent / "sider/experimental" / (name + ".lua")).read_bytes()
    mods[name] = lua.execute(src)
    mods[name][b"init"](ctx)
print("\n".join(l[:200] for l in lines))


def u32(va):
    return struct.unpack("<I", read(va, 4))[0]


def lea(va):
    return va + 7 + struct.unpack("<i", read(va + 3, 4))[0]


md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)


def target(va):
    ins = next(md.disasm(read(va, 8), va))
    return ins.mnemonic, int(ins.op_str, 16)


def check_menu(label, button_lea, count_va, npages_va, page_lea, base_count):
    table, count = lea(button_lea), read(count_va, 3)[2]
    assert count == base_count + 13, (label, count)
    buttons = {}
    for k in range(count):
        ident, text, cat, name = struct.unpack("<IHHQ", read(table + 16 * k, 16))
        buttons[ident] = (text, cat, ctypes.string_at(name).decode() if name > 0x100000 and not in_exe(name) else "")
    for ident, event in zip((101, 102, 104, 107, 111, 112), ("eu", "sa", "na", "as", "af", "oc")):
        assert buttons[ident][2] == "natrank" + event, (label, ident, buttons[ident])
    assert 100 in buttons and 89 in buttons and 91 in buttons
    n, pages = u32(npages_va + 2), lea(page_lea)
    rows = [struct.unpack("<11I", read(pages + 0x2c * k, 0x2c)) for k in range(n)]
    assert n == 9, (label, n)
    assert rows[5][:8] == (7, 60, 61, 30, 90, 88, 100, 91), (label, rows[5])
    assert rows[8][:8] == (100, 89, 101, 102, 104, 107, 111, 112), (label, rows[8])
    assert rows[7][0] == 91
    print(label, "menu OK: Datos", rows[5][1:8], "| selecciones", rows[8][1:8])


check_menu("Liga Master", 0x140b86a30, 0x140b86a4a, 0x140b84f23, 0x140b84f3c, 52)
check_menu("Ser una Leyenda", 0x140bbe800, 0x140bbe81a, 0x140bbdd7a, 0x140bbdd80, 35)


def walk(start, size=0x90):
    out = []
    for i in md.disasm(ctypes.string_at(start, size), start):
        out.append((i.mnemonic, i.op_str))
        if i.mnemonic == "ret" or (i.mnemonic == "jmp" and "[rip]" in i.op_str.replace("rip + 0", "rip")):
            break
    return out


mnemonic, filt = target(0x140b109d1)
assert mnemonic == "call"
page = filt - 0x360
mnemonic, renum = target(0x140b10a0e)
assert (mnemonic, renum) == ("jmp", page + 0x3d0)
assert target(0x140b10a6c) == ("jmp", page + 0x420)
assert target(0x140b10a4a) == ("jbe", 0x140b10a5e)
assert target(0x140b1095a) == ("call", page + 0x500)
back = ctypes.string_at(renum, 0x50)
assert struct.pack("<Q", 0x140b10a13) in back and struct.pack("<Q", 0x140b10af5) not in back
assert struct.pack("<Q", 0x140b10b57) in ctypes.string_at(page + 0x420, 0x20)
title = list(md.disasm(ctypes.string_at(page + 0x500, 0x1a), page + 0x500))
assert title[0].mnemonic == "mov" and title[0].address + title[0].size + int(title[0].op_str.split("rip - ")[1][:-1], 16) * -1 == page
tab = [u32_ for u32_ in struct.unpack("<8I", ctypes.string_at(page + 0x540, 32))]
assert tab == [0, 0, 0x1a02ba, 0x1a02bd, 0x1a02bb, 0x1a02be, 0x1a02bc, 0x1a02bf], [hex(x) for x in tab]
reg = target(0x140a956c9)[1]
calls = [op for m_, op in walk(reg, 0x100) if m_ == "movabs"]
assert len(calls) == 13, len(calls)          # the previous registration + 6 x (entry, function)
confed = {}
for k in range(6):
    entry = page + 0x800 + 0x100 * k
    factory, cls, path = struct.unpack("<3Q", ctypes.string_at(entry, 24))
    first = next(md.disasm(ctypes.string_at(factory, 10), factory))
    assert first.mnemonic == "mov" and struct.unpack("<i", bytes(first.bytes[2:6]))[0] + factory + 10 == page
    confed[ctypes.string_at(path).decode()[-2:]] = struct.unpack("<I", bytes(first.bytes[6:10]))[0]
    assert ctypes.string_at(factory + 16, 8) == struct.pack("<Q", 0x140b10850)
assert confed == {"EU": 2, "SA": 4, "NA": 6, "AS": 3, "AF": 5, "OC": 7}, confed
countries = ctypes.string_at(page + 0x100, 512)
assert {c: countries.count(c) for c in range(2, 8)} == {2: 55, 3: 46, 4: 10, 5: 54, 6: 35, 7: 11}
print("pantallas OK:", confed, "| paises por confederacion:", {c: countries.count(c) for c in range(2, 8)})
for site, back, fill, skip in ((0x141324dfa, 0x141324e03, 0x141324e0f, 0x141324e66),
                               (0x141324f1e, 0x141324f27, 0x141324f33, 0x141324f8a)):
    mnemonic, stub_at = target(site)
    assert mnemonic == "jmp"
    code = ctypes.string_at(stub_at, 0x80)
    for addr in (back, fill, skip, 0x1413225d0):
        assert struct.pack("<Q", addr) in code, hex(addr)
extra = ctypes.string_at(target(0x140b10ac2)[1], 0x200)
assert bytes.fromhex("4d8d840c20d1ffff") in extra
print("rankings mejores OK y lista extra por pertenencia")
print("OK")
