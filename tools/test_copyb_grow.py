r"""python tools/test_copyb_grow.py -- copy B (the League Mode save) holds the block's tables.

_kcvxdl and luka 22.11.2026 (FL27 + GigaPack): a League save loaded and the game died
(0xc0000409) on the first day.  Copy B kept its shipped capacities -- 750 teams, 750
coaches, 180 regulations, 1750 fixture records, 12360 matches -- so a GigaPack League
carried only part of its schedule through the save, the user's match of the day was not in
it, and 0x140adcc40 built a vector from an empty day.  The FL27 set grows B to the block's
caps (copyb_grow_patches); this checks the result independently of the generator:

  - B's tables are laid end to end at the new capacities, and every field above them moved
    by exactly the growth of the tables below it;
  - the object size, the record counts of the constructor, the loads and the saves, and the
    clamps of block -> B agree with those capacities;
  - the pre-biased B -> block leas land on the block's moved tables;
  - with an exe (FL26_EXE / FL26_DIR): the patched code of B's three functions decodes and
    holds none of the shipped field offsets any more, and every field operand is where this
    test computes it.
A League save written before this layout does not load (decided 22.11.).
"""
import os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ROOT = os.path.dirname(HERE)

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %2d - %s" % (N, name))


def patched(lua):
    out = {}
    for m in re.finditer(r'\{va=(0x[0-9a-f]+), old="([0-9a-f]+)", new="([0-9a-f]+)", why="([^"]*)"', lua):
        out[int(m.group(1), 16)] = (bytes.fromhex(m.group(2)), bytes.fromhex(m.group(3)), m.group(4))
    return out


# B's shipped layout (0x140afd660): (table, offset, stride, records, the block's cap in the set)
TABLES = [
    ("teams", 0x50, 0x690, 750, 8000),
    ("coaches", 0x133A30, 0x258, 750, 10000),
    ("regulations", 0x1A1800, 0x314, 180, 2000),
    ("fixtures", 0x1C4210, 0x208, 1750, 30000),
    ("matches", 0x2A24C0, 0x254, 12360, 131000),
]
SINGLETONS = 0x9A8C60
B_TEAMS = 8250  # 750 * 11: the constructor counts teams as imul edi, ebp, 11
FUNCS = {"ctor": (0x140AFD660, 0x140AFDB30), "B -> block": (0x1413FEA10, 0x1413FEDA0),
         "block -> B": (0x1413FEDA0, 0x1413FF190)}
OUTSIDE = [0x140AF3774, 0x140AF3CD0, 0x140AF3E92, 0x140AF23B3, 0x140AF23BA, 0x140AF23D4, 0x1412E67F9]
# every B field the three functions and the outside sites use (copy-pointer walk + scan, 22.11.)
FIELDS = [0x133A30, 0x1A1800, 0x1C4210, 0x2A24C0, 0x9A8C60, 0x9BB2A0, 0x9E42E8, 0xA51DD0,
          0xA60298, 0xABA4F8, 0xB45EC0, 0xB45EC8, 0xB48DA0, 0xB48DA4, 0xB48DAC, 0xB4A6A4,
          0xB4A6A8, 0xB4AAD0]
CAL_OLD = 0x9E50CC  # the old calendar slot, relocated to +0xee53c0 by the calendar step
PLAYER = [0xEE53C0, 0xEE53C4, 0xEE53C8, 0xEE53D0]  # the player part, moved up by the unit


def layout():
    new, growth = {}, []
    at = 0x50
    for name, off, stride, n, cap in TABLES:
        m = B_TEAMS if name == "teams" else cap
        new[name] = (at, m)
        growth.append((off, (m - n) * stride))
        at += m * stride
    return new, at, growth


def shift(v, growth):
    return sum(g for off, g in growth if off < v)


def main():
    lua = open(os.path.join(ROOT, "sider", "fl26caps.fl27.lua"), encoding="utf-8").read()
    p = patched(lua)
    new, end, growth = layout()
    total = sum(g for _, g in growth)
    ok("B's tables end where the singletons begin, moved by the growth (0x%x)" % total,
       end == SINGLETONS + total)
    for name, off, stride, n, cap in TABLES:
        ok("B %s: %d -> %d records at +0x%x" % (name, n, new[name][1], new[name][0]),
           new[name][0] == off + shift(off, growth) and new[name][1] >= cap)
    ok("the team count is the constructor's 750 * 11 and covers the block's 8000",
       B_TEAMS == 750 * 11 and B_TEAMS >= 8000)

    grown = {va: x for va, x in p.items() if "copy B grown" in x[2]}
    ok("the set carries the copy B growth (%d patches)" % len(grown), len(grown) >= 70)
    unit = int(re.search(r"player part up by (0x[0-9a-f]+)", lua).group(1), 16)
    size = struct.unpack("<I", p[0x1413FEA01][1][:4])[0]
    players = int(re.search(r"B: object size: 0x135bd10 -> (0x[0-9a-f]+)", lua).group(1), 16)
    ok("object size: with the player part 0x%x + calendar unit + growth = 0x%x" % (players, size),
       size == players + unit + total)

    def imm(va):
        return struct.unpack("<I", p[va][1][-4:])[0]

    counts = {0x140AFD6CC: 2000, 0x140AFD6ED: 30000, 0x140AFD70E: 131000,          # ctor
              0x1413FEA8F: 8000, 0x1413FEACC: 10000, 0x1413FEAE0: 2000, 0x1413FEB0C: 2000,
              0x1413FEB4C: 30000, 0x1413FEB8C: 131000,                             # B -> block
              0x1413FEF0C: 30000, 0x1413FEF4C: 131000,                             # block -> B
              0x1413FEE1F: 8000, 0x1413FEE6F: 10000, 0x1413FEEBF: 2000,            # clamps
              0x140AF36D0: 2000, 0x140AF3E99: 2000}                                # accessor
    bad = [hex(va) for va, n in counts.items() if va not in p or imm(va) != n]
    ok("record counts of ctor, load, save, clamps and accessor%s" % (" -- wrong at " + ", ".join(bad) if bad else ""),
       not bad)
    ok("ctor teams: imul edi, ebp, 11 (ebp keeps 750 for the side table)", p[0x140AFD68D][1] == bytes.fromhex("6bfd0b"))
    ok("ctor coaches: mov di, 10000", p[0x140AFD6AC][1] == bytes.fromhex("66bf1027"))

    coach_block = int(re.search(r"coaches biased: 0xb18fdc -> (0x[0-9a-f]+)", lua).group(1), 16) + 0x133A30
    reg_block = int(re.search(r"regulations edit: 0xc12e9c -> (0x[0-9a-f]+)", lua).group(1), 16)
    xc = struct.unpack("<I", p[0x1413FEAB1][1][3:7])[0]
    xr = struct.unpack("<I", p[0x1413FEAF4][1][:4])[0]
    ok("B -> block coaches land on the block's coach table 0x%x" % coach_block, xc + new["coaches"][0] == coach_block)
    ok("B -> block regulations land on the block's regulation table 0x%x" % reg_block, xr + new["regulations"][0] == reg_block)

    import flpaths
    if not os.path.isfile(flpaths.EXE):
        print("skip - no exe (set FL26_EXE): the patched code of B's functions")
        print("1..%d" % N)
        return
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
    from capstone.x86 import X86_OP_IMM, X86_OP_MEM, X86_REG_RIP
    import callindex

    d, _, sva, ro, rsz = callindex.code_section()
    off_of = lambda va: ro + (va - sva)
    img = bytearray(d)
    wrong = []
    for va, (old, nw, _) in p.items():
        if not sva <= va < sva + rsz:  # the code section only (caves and .impdata are elsewhere)
            continue
        if bytes(d[off_of(va) : off_of(va) + len(old)]) != old:
            wrong.append(hex(va))
        img[off_of(va) : off_of(va) + len(nw)] = nw
    ok("every patch's old bytes are the exe's%s" % (" -- not at " + ", ".join(wrong[:5]) if wrong else ""), not wrong)

    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True

    def want(v):
        if v == CAL_OLD:
            return PLAYER[0] + total
        if v in PLAYER:
            return v + unit + total
        return v + shift(v, growth)

    def fields(ins):
        for o in ins.operands:
            if o.type == X86_OP_MEM and o.mem.base != X86_REG_RIP:
                yield o.mem.disp
            elif o.type == X86_OP_IMM:
                yield o.imm

    known = set(FIELDS + PLAYER + [CAL_OLD])
    ranges = list(FUNCS.items()) + [("outside 0x%x" % va, (va, va + 15)) for va in OUTSIDE]
    for name, (s, e) in ranges:
        a = list(md.disasm(bytes(d[off_of(s) : off_of(e)]), s))
        b = list(md.disasm(bytes(img[off_of(s) : off_of(e)]), s))
        if name.startswith("outside"):
            a, b = a[:1], b[:1]
        # the constructor's two count rewrites join two instructions into one (mov + nop)
        rewr = [(0x140AFD68D, 3), (0x140AFD6AC, 4)]
        inside = lambda i: any(r <= i.address < r + n for r, n in rewr)
        ok("%s: the patched code decodes instruction for instruction (%d)" % (name, len(a)),
           [(i.address, i.size) for i in a if not inside(i)] == [(i.address, i.size) for i in b if not inside(i)])
        a = [i for i in a if not inside(i)]
        b = [i for i in b if not inside(i)]
        moved, left, miss = 0, [], []
        for x, y in zip(a, b):
            fx, fy = list(fields(x)), list(fields(y))
            for v, w in zip(fx, fy):
                if v in known:
                    moved += 1
                    if w != want(v):
                        miss.append("0x%x: 0x%x not 0x%x" % (x.address, w, want(v)))
            left += ["0x%x" % y.address for w in fy if w in known]
        ok("%s: %d field operands at their grown place%s" % (name, moved, (" -- " + "; ".join(miss[:4])) if miss else ""),
           moved and not miss)
        ok("%s: no shipped B offset left%s" % (name, (" -- at " + ", ".join(left[:4])) if left else ""), not left)
    print("1..%d" % N)


if __name__ == "__main__":
    main()
