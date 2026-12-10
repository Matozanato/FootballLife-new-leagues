# -*- coding: utf-8 -*-
"""Rebuild the Cup mode phase table of FL_2027.exe from its static initializer and list it.

    python tools/fl27_cup_phase_table.py <FL_2027.exe> [--out phase_table.bin]

The table (165 entries of 0x108 bytes at 0x1434fdf00) is empty in the file and filled at start-up
by straight-line stores from 0x1401e7130; this interprets them, without running the game.
See docs/research/fl27-modo-copa.md. Needs capstone.
"""
import collections
import struct
import sys
from pathlib import Path

import capstone
from capstone import x86

IB = 0x140000000
data = open(sys.argv[1], "rb")
hdr = data.read(4096)
pe = struct.unpack_from("<I", hdr, 0x3c)[0]
nsec = struct.unpack_from("<H", hdr, pe + 6)[0]
opt = struct.unpack_from("<H", hdr, pe + 20)[0]
SEC = []
for k in range(nsec):
    o = pe + 24 + opt + 40 * k
    vs, va, rs, ro = struct.unpack_from("<4I", hdr, o + 8)
    SEC.append((va, vs, ro, rs))
md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)


def read(rva, n):
    for va, vs, ro, rs in SEC:
        if va <= rva < va + max(vs, rs):
            data.seek(ro + rva - va)
            return data.read(n if rva - va + n <= rs else max(0, rs - (rva - va))).ljust(n, b"\0")
    raise ValueError(hex(rva))


BASE, N, ST = IB + 0x34fdf00, 0xa5, 0x108
mem = bytearray(N * ST)
regs = {}
md.detail = True
PARENT = {}
for full, subs in (("rax", "eax ax al"), ("rcx", "ecx cx cl"), ("rdx", "edx dx dl"), ("rbx", "ebx bx bl"), ("rsi", "esi si sil"), ("rdi", "edi di dil"), ("rbp", "ebp bp bpl")):
    PARENT[full] = full
    for s in subs.split(): PARENT[s] = full
for n in range(8, 16):
    for s in ("r%d" % n, "r%dd" % n, "r%dw" % n, "r%db" % n): PARENT[s] = "r%d" % n
unknown = collections.Counter()
def addr(i, o):
    m = o.mem; a = m.disp
    if m.base:
        b = md.reg_name(m.base)
        if b == "rip": a += i.address + i.size
        else:
            v = regs.get(PARENT.get(b, b))
            if v is None: return None
            a += v
    if m.index:
        v = regs.get(PARENT.get(md.reg_name(m.index)))
        if v is None: return None
        a += v * m.scale
    return a
def load(a, n):
    if a is None: return None
    if BASE <= a < BASE + len(mem): return int.from_bytes(mem[a - BASE:a - BASE + n], "little")
    try: return int.from_bytes(read(a - IB, n), "little")
    except Exception: return None
def val(i, o, size):
    if o.type == x86.X86_OP_IMM: return o.imm & ((1 << (8 * size)) - 1)
    if o.type == x86.X86_OP_REG:
        n = md.reg_name(o.reg); v = regs.get(n if n.startswith("xmm") else PARENT.get(n))
        return None if v is None else v & ((1 << (8 * size)) - 1)
    return load(addr(i, o), size)
pos, steps, writes = 0x1e7130, 0, 0
while True:
    code = read(pos, 0x4000); last = pos
    done = False
    for i in md.disasm(code, IB + pos):
        steps += 1; last = i.address - IB + i.size
        m = i.mnemonic; ops = i.operands
        if m in ("ret", "jmp"): done = True; break
        if len(ops) == 2:
            d, s = ops; size = d.size
            if d.type == x86.X86_OP_REG:
                n = md.reg_name(d.reg); key = n if n.startswith("xmm") else PARENT.get(n)
                if m == "lea": regs[key] = addr(i, s)
                elif m in ("mov", "movups", "movaps", "movdqa", "movdqu", "movsd", "movd", "movq", "movzx"): regs[key] = val(i, s, s.size if m == "movzx" else size)
                elif m in ("xor", "xorps", "pxor") and s.type == x86.X86_OP_REG and s.reg == d.reg: regs[key] = 0
                elif m == "or" and s.type == x86.X86_OP_IMM and s.imm == -1: regs[key] = (1 << (8 * size)) - 1
                elif m in ("add", "sub", "or", "and", "xor") and regs.get(key) is not None and val(i, s, size) is not None:
                    a, b = regs[key], val(i, s, size)
                    regs[key] = {"add": a + b, "sub": a - b, "or": a | b, "and": a & b, "xor": a ^ b}[m] & (2 ** 64 - 1)
                else: regs[key] = None; unknown[m] += 1
            elif d.type == x86.X86_OP_MEM and m.startswith("mov"):
                a = addr(i, d); v = val(i, s, size)
                if a is not None and BASE <= a < BASE + len(mem):
                    if v is None: unknown["store?"] += 1; v = 0
                    mem[a - BASE:a - BASE + size] = v.to_bytes(size, "little"); writes += 1
        elif m == "call": unknown["call " + i.op_str] += 1
        if steps > 400000: done = True; break
    if done or last == pos: break
    pos = last
rows = [bytes(mem[k * ST:(k + 1) * ST]) for k in range(N)]
if "--out" in sys.argv:
    Path(sys.argv[sys.argv.index("--out") + 1]).write_bytes(bytes(mem))
ids = [struct.unpack_from("<H", e)[0] for e in rows]
play = [struct.unpack_from("<H", e)[0] for e in rows if e[0x28]]
print("instrucciones", steps, "escrituras", writes)
print("fases en la tabla (%d):" % len(ids), ids)
print("jugables en Modo Copa, byte +0x28 (%d):" % len(play), play)
