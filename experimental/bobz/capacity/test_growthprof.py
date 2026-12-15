r"""test_growthprof.py <set.json> -- the growth-profile step run on the real exe code, offline

Maps FL_2027.exe's sections into unicorn, applies every patch of the generated set (the whole set,
so the lower-tail and mlcopy rewrites the stubs sit next to are the shipped ones), then:

  1. each of the 15 guards, entered at its site with a handle {word, ref_hi, pid} and its base
     register, must reach the shipped join point with the pointer the stub promises:
     profile'[pid] / familiarity'[pid] - 0x186a4, pid >= N -> entry 0;
  2. copy A round trip through the real copier 0x1413ff900: save (block -> copy) then load into a
     wiped block must give back the object's arrays and the whole region byte for byte;
  3. the two block constructor calls and the familiarity reset run the real 0x141400bc0 /
     0x1414b9140 and leave the region as the shipped code leaves its arrays.

Nothing touches the game.  Exit 0 = every check passed.
"""
import json, os, struct, sys

import pefile
from unicorn import Uc, UcError, UC_ARCH_X86, UC_MODE_64, UC_HOOK_MEM_UNMAPPED
from unicorn.x86_const import *

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import growthprof as G

import hashlib
from pathlib import Path
EXE = os.environ["FL26_EXE"]
if hashlib.sha256(Path(EXE).read_bytes()).hexdigest() != "b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b":
    raise SystemExit("Unsupported reference executable")

BLK = 0x2_0000_0000      # the edit block
CPY = 0x4_0000_0000      # copy A's object (any address: the copier only sees pointers)
STACK = 0x7_0000_0000
STACK_SZ = 0x100000
OWNER = 0x6_0000_0000    # a fake [getter()+0x48] holder for site 0x141532004
MEMSET = 0x1415A1720
fails = []


def ok(cond, msg):
    print(("ok    " if cond else "FAIL  ") + msg)
    if not cond:
        fails.append(msg)


def page(a):
    return a & ~0xFFF


def up(a):
    return (a + 0xFFF) & ~0xFFF


def build(meta):
    pe = pefile.PE(EXE, fast_load=True)
    raw = open(EXE, "rb").read()
    base = pe.OPTIONAL_HEADER.ImageBase
    uc = Uc(UC_ARCH_X86, UC_MODE_64)
    for s in pe.sections:
        name = s.Name.rstrip(b"\0").decode()
        if name in (".impdata", ".reloc", ".pdata"):
            continue
        va, size = base + s.VirtualAddress, max(s.Misc_VirtualSize, s.SizeOfRawData)
        uc.mem_map(page(va), up(va + size) - page(va))
        data = raw[s.PointerToRawData:s.PointerToRawData + min(s.SizeOfRawData, size)]
        uc.mem_write(va, data)
    uc.mem_map(G.CAVE, 0x1000)
    pages = {int(p["va"], 16) & ~0xFFF for p in meta["patches"] if int(p["va"], 16) >= 0x15C000000}
    for pg in pages - {G.CAVE}:
        uc.mem_map(pg, 0x1000)
    n = 0
    for p in meta["patches"]:
        va, old, new = int(p["va"], 16), bytes.fromhex(p["old"]), bytes.fromhex(p["new"])
        try:
            cur = bytes(uc.mem_read(va, len(old)))
        except UcError:
            continue  # a site in an unmapped section (.impdata): not ours
        if cur != old:
            raise SystemExit("patch 0x%x: memory holds %s, the set expects %s" % (va, cur.hex(), p["old"]))
        uc.mem_write(va, new)
        n += 1
    print("image mapped, %d patches applied" % n)
    uc.mem_map(STACK, STACK_SZ)
    uc.mem_map(OWNER, 0x1000)
    # emulator only: the CRT memset 0x1415a1720 dispatches through a pointer the loader fills
    # (unrebased in a raw map), so it gets a plain equivalent with the same contract
    uc.mem_write(MEMSET, G._asm("push rdi; mov r9, rcx; mov rdi, rcx; movzx eax, dl; mov rcx, r8; "
                                "rep stosb; mov rax, r9; pop rdi; ret", MEMSET))

    def unmapped(uc, access, addr, size, value, data):
        print("  unmapped access at 0x%x (rip 0x%x)" % (addr, uc.reg_read(UC_X86_REG_RIP)))
        return False
    uc.hook_add(UC_HOOK_MEM_UNMAPPED, unmapped)
    return uc


def regs(uc, **kw):
    for r in ("RAX", "RBX", "RCX", "RDX", "RSI", "RDI", "RBP", "R8", "R9", "R10", "R11", "R12",
              "R13", "R14", "R15"):
        uc.reg_write(globals()["UC_X86_REG_" + r], 0)
    uc.reg_write(UC_X86_REG_RSP, STACK + STACK_SZ // 2)
    uc.reg_write(UC_X86_REG_RBP, STACK + STACK_SZ // 2 + 0x400)
    for k, v in kw.items():
        uc.reg_write(globals()["UC_X86_REG_" + k.upper()], v)


def R(uc, r):
    return uc.reg_read(globals()["UC_X86_REG_" + r.upper()])


def handle(word, pid):
    return word | (0x0000 << 16) | (pid << 32)


# site -> (inputs, output register, extra check).  "H" in a register is the handle;
# THIS is the object in the block, BLKB the block itself.
GUARDS = {
    0x1412DC184: ("rcx", {"r13": "BLKB"}, "rdx"),
    0x1412DD846: ("rax", {"r15": "THIS", "rsi": 0x5151}, "r15"),
    0x1412DF09E: ("rax", {"r13": "THIS"}, "rax"),
    0x1412E05AD: ("rbx", {"rdi": "THIS"}, "rdi"),
    0x1412E109B: ("rax", {"rdx": "THIS"}, "rdx"),
    0x141531990: ("rax", {"rdi": "THIS"}, "rdi"),
    0x141532004: ("[rbx+0x2c]", {"rax": OWNER}, "r8"),
    0x14153225D: ("[rsp+0x1f0]", {"rdx": "THIS", "rdi": "BLKB"}, "rdx"),
    0x1415332DD: ("[rbp-0x54]", {"rcx": "THIS"}, "rcx"),
    0x1415334D1: ("[rbp-0x54]", {"rcx": "THIS"}, "rcx"),
    0x141534843: ("rax", {"rdi": "THIS", "rbp": 0x7777}, "rdi"),
    0x141534D28: ("rax", {"r13": "THIS"}, "r13"),
    0x1415355CA: ("rbx", {"rdi": "THIS"}, "rax"),
    0x14153577C: ("rbx", {"rdi": "THIS", "rbp": 0x6060, "rsi": 0x6868}, "rsi"),
    0x1415364B6: ("rax", {"rbx": "THIS"}, "rbx"),
}


def guards(uc, info, native=False):
    """native=True: the control run on a set without this step -- the shipped guards must index
    by the word and send every word >= 25001 (all saturated 0xffff players) to entry 0"""
    region = int(info["block_region"], 16)
    this = BLK + int(info["object_in_block"], 16)
    uc.mem_write(OWNER + 0x48, struct.pack("<Q", BLK))
    hb = STACK + 0x1000
    ok(set(GUARDS) == {va for va, *_ in G.SITES}, "the test covers every guard site (%d)" % len(G.SITES))
    for va, end, kind, _, _ in G.SITES:
        src, base, out = GUARDS[va]
        for word, pid in ((3, 5), (0xFFFF, 200000), (25000, 25000), (0x1234, G.N - 1), (7, G.N + 7), (0, 0)):
            h = handle(word, pid)
            kw = {k: (this if v == "THIS" else BLK if v == "BLKB" else v) for k, v in base.items()}
            if src == "[rbx+0x2c]":
                kw["rbx"] = hb
            elif not src.startswith("["):
                kw[src] = h
            regs(uc, **kw)
            rsp, rbp = R(uc, "rsp"), R(uc, "rbp")
            if src == "[rbx+0x2c]":
                uc.mem_write(hb + 0x2C, struct.pack("<Q", h))
            elif src == "[rsp+0x1f0]":
                uc.mem_write(rsp + 0x1F0, struct.pack("<Q", h))
            elif src == "[rbp-0x54]":
                uc.mem_write(rbp - 0x54, struct.pack("<Q", h))
            if va == 0x1412DC184:   # the composer keeps &profile[0] there (0x1412dbe4a): the shipped fallback
                uc.mem_write(rbp - 0x21, struct.pack("<Q", this))
            if va == 0x141534D28:   # 0x141534d20 stores the object there before the guard
                uc.mem_write(rbp + 0x77, struct.pack("<Q", this))
            try:
                uc.emu_start(va, end, count=200)
            except UcError as e:
                ok(False, "guard 0x%x pid %d: %s" % (va, pid, e))
                break
            k = pid if pid < G.N else 0
            want = (BLK + region + 4 * k) if kind == "P" else (BLK + region + G.P_BYTES + 8 * k - G.FAM_OFF)
            if native:
                k = word if word < G.LIMIT else 0
                want = this + 4 * k if kind == "P" else this + 8 * k
            got = R(uc, out)
            good = R(uc, "rip") == end and got == want
            if va == 0x1412DD846:
                good &= struct.unpack("<Q", uc.mem_read(rsp + 0x550, 8))[0] == 0x5151
            if va == 0x141534843:
                good &= struct.unpack("<Q", uc.mem_read(rsp + 0x58, 8))[0] == 0x7777
            if va == 0x14153577C:
                good &= struct.unpack("<QQ", uc.mem_read(rsp + 0x60, 16)) == (0x6060, 0x6868)
            if va == 0x141534D28:
                good &= struct.unpack("<Q", uc.mem_read(rbp + 0x77, 8))[0] == got
            if va == 0x141532004:
                good &= R(uc, "rax") == h  # the shipped code leaves the handle in rax
            if not good:
                ok(False, "guard 0x%x %s word 0x%x pid %d: %s = 0x%x, want 0x%x (rip 0x%x)"
                   % (va, kind, word, pid, out, got, want, R(uc, "rip")))
                break
        else:
            ok(True, ("guard 0x%x (%s) SHIPPED: indexes by the word, word >= 25001 -> entry 0" % (va, kind))
               if native else "guard 0x%x (%s): 6 handles -> %s'[pid], pid >= N -> 0, back at 0x%x"
               % (va, kind, "profile" if kind == "P" else "familiarity", end))


def call_site(uc, va, **kw):
    """run the 5-byte call at va (to its stub, through the shipped callee) and stop after it"""
    regs(uc, **kw)
    uc.emu_start(va, va + 5)
    return R(uc, "rax")


def copies(uc, info):
    region = int(info["block_region"], 16)
    obj = int(info["object_in_block"], 16)
    this = BLK + obj
    uc.mem_map(page(this), up(this + G.OBJ) - page(this))
    uc.mem_map(page(BLK + region), up(BLK + region + G.PROFILES) - page(BLK + region))
    uc.mem_map(CPY, up(G.OBJ + G.PROFILES))
    rnd = os.urandom(G.PROFILES)
    arrays = os.urandom(G.FAM_OFF + 25001 * 8)
    uc.mem_write(BLK + region, rnd)
    uc.mem_write(this, arrays)
    rax = call_site(uc, 0x141401FAE, rcx=CPY, rdx=this)   # save: block -> copy A
    got_region = bytes(uc.mem_read(CPY + G.COPY_EXT, G.PROFILES))
    got_arrays = bytes(uc.mem_read(CPY, len(arrays)))
    ok(rax == CPY, "save stub returns the copier's rax (dst)")
    ok(got_arrays == arrays, "save: the shipped copier still copies the 25,001-entry arrays")
    ok(got_region == rnd, "save: region block+0x%x -> copy A object+0x%x, 0x%x bytes"
       % (region, G.COPY_EXT, G.PROFILES))
    uc.mem_write(BLK + region, bytes(G.PROFILES))
    uc.mem_write(this, bytes(G.OBJ))
    call_site(uc, 0x141401A00, rcx=this, rdx=CPY)         # load: copy A -> block
    ok(bytes(uc.mem_read(BLK + region, G.PROFILES)) == rnd,
       "load into a wiped block: the region comes back byte for byte (round trip)")
    ok(bytes(uc.mem_read(this, len(arrays))) == arrays, "load: the shipped arrays come back too")


def inits(uc, info):
    region = int(info["block_region"], 16)
    this = BLK + int(info["object_in_block"], 16)
    fam = struct.pack("<Q", G.FAM_INIT) * G.N
    for va, tgt, what in G.INIT_CALLS:
        uc.mem_write(BLK + region, b"\xa5" * G.PROFILES)
        uc.mem_write(this, b"\x5a" * G.OBJ)
        try:
            call_site(uc, va, rcx=this)
        except UcError as e:
            ok(False, "%s call 0x%x: %s (rip 0x%x)" % (what, va, e, R(uc, "rip")))
            continue
        p = bytes(uc.mem_read(BLK + region, G.P_BYTES))
        f = bytes(uc.mem_read(BLK + region + G.P_BYTES, G.F_BYTES))
        native_f = bytes(uc.mem_read(this + G.FAM_OFF, 8))
        if what == "ctor":
            ok(p == bytes(G.P_BYTES) and f == fam and bytes(uc.mem_read(this, 4 * 25001)) == bytes(4 * 25001),
               "ctor call 0x%x: shipped arrays and the region initialised alike (profiles 0, "
               "familiarity 0x%x; shipped entry %s)" % (va, G.FAM_INIT, native_f[::-1].hex()))
        else:
            ok(p == b"\xa5" * G.P_BYTES and f == fam,
               "reset call 0x%x: familiarity' stamped 0x%x, profiles' untouched (as the shipped "
               "reset leaves profile[]); shipped entry %s" % (va, G.FAM_INIT, native_f[::-1].hex()))


def main(argv):
    meta = json.load(open(argv[1]))
    if "growth_profiles" not in meta:   # control run: the set without this step
        info = {"block_region": "0x0", "object_in_block": "0x6cbf7a4"}
        uc = build(meta)
        guards(uc, info, native=True)
        print("%d failure(s) (control: shipped guards)" % len(fails))
        return 1 if fails else 0
    info = meta["growth_profiles"]
    print("set %s: %r" % (meta["set"], info))
    uc = build(meta)
    guards(uc, info)
    copies(uc, info)
    inits(uc, info)
    print("%d failure(s)" % len(fails))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
