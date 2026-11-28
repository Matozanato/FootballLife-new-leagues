r"""python tools/test_copy_biased.py -- every mode copy's load writes its tables where they moved.

The three mode copies (A: Master League, B: League Mode, S: Cup save) each fill the edit
block back on load with pre-biased destinations, `lea rcx, [r15 + X]; add rcx, rsi`, with
X = block table base - the copy's own table offset.  When a set moves the team, coach or
regulation table, every one of those leas has to move with it, or the load writes the
saved records to the shipped base while the game reads the moved table:

  - 14.10.2026, copy S: the Cup save crash (Vicentico), COPYS_BIASED;
  - 22.11.2026, copy B: the League save crash (_kcvxdl, FL27 + GigaPack) -- the team and
    coach leas were moved, the regulation one at 0x1413feaf1 was not (COPYB_BIASED).

Checked two ways.  Without a game: the FL27 install set carries a patch on each of the nine
known sites.  With an exe (FL26_EXE / FL26_DIR, flpaths): every `lea rcx, [r14|r15 + imm32]`
followed by `add rcx, rsi|rdi` in the three load functions is patched in that set, so a
fourth such loop cannot be missed the same way.
"""
import os, re, sys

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
    """{va: (old, new, why)} of a generated fl26caps set"""
    out = {}
    for m in re.finditer(r'\{va=(0x[0-9a-f]+), old="([0-9a-f]+)", new="([0-9a-f]+)", why="([^"]*)"', lua):
        out[int(m.group(1), 16)] = (m.group(2), m.group(3), m.group(4))
    return out


def covers(p, ins_va, size=7):
    """a patch starting inside the instruction"""
    return any(ins_va <= va < ins_va + size for va in p)


LOADS = {  # copy -> (load function start, end)
    "A": (0x141401060, 0x141401d00),
    "B": (0x1413FEA10, 0x1413FED94),
    "S": (0x1413FC480, 0x1413FC800),
}
KNOWN = {  # the pre-biased leas, one per table and copy
    "A teams": 0x141401714,
    "A coaches": 0x14140177D,
    "A regulations": 0x1414017BA,
    "B teams": 0x1413FEA74,
    "B coaches": 0x1413FEAB1,
    "B regulations": 0x1413FEAF1,
    "S teams": 0x1413FC521,
    "S coaches": 0x1413FC561,
    "S regulations": 0x1413FC5A1,
}


def main():
    lua = open(os.path.join(ROOT, "sider", "fl26caps.fl27.lua"), encoding="utf-8").read()
    p = patched(lua)
    ok("the FL27 set parses (%d patches)" % len(p), len(p) > 7000)
    for name, va in KNOWN.items():
        ok("FL27 set moves %s's load destination (0x%x)" % (name, va), covers(p, va))
    why = next(w for va, (_, _, w) in p.items() if KNOWN["B regulations"] <= va < KNOWN["B regulations"] + 7)
    ok("the copy B regulation lea is the League save's", "copy B (League save) regulations biased" in why)
    _, new, _ = p[KNOWN["B regulations"] + 3]
    b_regs = int(re.search(r"copy B grown: B's regulations at \+(0x[0-9a-f]+)", why).group(1), 16)
    ok("and lands on the moved regulation table less B's own (grown) regulation offset 0x%x" % b_regs,
       int.from_bytes(bytes.fromhex(new), "little") + b_regs
       == int(re.search(r"regulations edit: 0xc12e9c -> (0x[0-9a-f]+)", lua).group(1), 16))

    import flpaths
    if not os.path.isfile(flpaths.EXE):
        print("skip - no exe (set FL26_EXE): the scan of the three load functions")
    else:
        from capstone import Cs, CS_ARCH_X86, CS_MODE_64
        d = open(flpaths.EXE, "rb").read()
        md = Cs(CS_ARCH_X86, CS_MODE_64)
        md.skipdata = True
        for copy, (s, e) in LOADS.items():
            ins = list(md.disasm(d[s - 0x140001000 + 0x600 : e - 0x140001000 + 0x600], s))
            leas = [
                a for a, b in zip(ins, ins[1:])
                if a.mnemonic == "lea" and re.fullmatch(r"rcx, \[r1[45] \+ 0x[0-9a-f]{5,}\]", a.op_str)
                and b.mnemonic == "add" and b.op_str in ("rcx, rsi", "rcx, rdi")
            ]
            ok("copy %s's load holds its three pre-biased leas (%d)" % (copy, len(leas)), len(leas) == 3)
            miss = [hex(a.address) for a in leas if not covers(p, a.address, a.size)]
            ok("copy %s: every one of them is patched%s" % (copy, (" -- missing " + ", ".join(miss)) if miss else ""),
               not miss)
    print("1..%d" % N)


if __name__ == "__main__":
    main()
