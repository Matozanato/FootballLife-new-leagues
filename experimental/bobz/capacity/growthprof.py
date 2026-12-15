r"""growthprof.py -> the patches that widen the Master League growth profiles past 25,001 players

The ML development subsystem lives in the edit block at +0x1676324 (the lower tail moves it; in
the FL27 sets it sits at block+0x6cbf7a4) and is copied whole, 0x768d0 bytes, by 0x1413ff900:

    +0x00000   u32 profile[25001]       growth x100 | decline x100 << 9 | potential << 17 | age shift << 24
    +0x186a4   u64 familiarity[25001]   14 tactical nibbles, initialised 0x0022222222222222
    +0x493ec   82 user-squad entries of 0x170, then +0x509cc, +0x72b24 (samples), +0x768a4.. misc

Every access to the two arrays is one of 15 guards `mov r32, 0x61a9; cmp <word>, r16; jae|jb`
that index by the low word of the player handle {u16 word, u16 ref_hi, u32 pid} and fall back to
entry 0 past 25,000.  With a 300,017-record player array the word is a record index that
saturates at 0xffff (pk32), so ~158k of the world's players share entry 0: one profile, one
growth multiplier, one potential (historical measurement).

This step keys both arrays by the pid instead (the handle's high dword, 18 bits in every record
the save can hold) and gives them N = 262,144 entries in a region of their own:

  * block: PROFILES bytes past the relocated arrays (patchset.plan_layout, bases["growth"]);
  * copy A (what a Master League save writes): the subsystem's slot +0xc07430..+0xc7dd00 grows
    by PROFILES (a region of mlcopy, like standings' slot), so the copy holds the two arrays right
    behind its own 0x768d0-byte object;
  * the 15 guards jump to stubs that compute &profile'[pid] / &familiarity'[pid] (pid >= N -> 0,
    the shipped fallback's shape) and return to the shipped join point;
  * the two copier calls (copy A load 0x141401a00, save 0x141401fae) go through stubs that run the
    copier and then move the region between block and copy;
  * the two block constructor calls (0x1414bbb21, 0x1414bbfc7) and the familiarity reset
    (0x1414b89dd) go through stubs that initialise the region as the shipped code does its arrays.

The shipped 25,001-entry arrays stay where they are and are no longer read or written by any of
the 15 guards.  A save written without this step does not carry the region: copy A is a flat
object and the slot growth moves every field above it, so such a save does not load (new career).

The stubs are assembled with keystone and read back with capstone; every shipped instruction is
checked against the exe, and no branch outside a replaced span may land inside it.
"""
import struct

N = 0x40000                       # pid is 18 bits in the packed record (ml_save_inspect, packer_map)
P_BYTES = N * 4
F_BYTES = N * 8
PROFILES = P_BYTES + F_BYTES      # 0x300000: one region, profiles first
SUBSYS_OLD = 0x1676324            # shipped block offset of the subsystem
OBJ = 0x768D0                     # its size (0x1413ff900 copies exactly this)
FAM_OFF = 0x186A4                 # familiarity inside the object
COPY_A = 0xC07430                 # copy A field holding the object (layout.json copy.mlcopy.fields)
COPY_A_NEXT = 0xC7DD00
COPY_EXT = OBJ                    # where the region sits in copy A: right behind the object
FAM_INIT = 0x0022222222222222     # 0x141400bc0 / 0x1414b9140 per entry
CAVE = 0x164C00000                # a page of its own (datecave 0x163000000, pk32 0x163a00000,
                                  # standings 0x163b00000, cidwide 0x163e00000)
COPIER = 0x1413FF900
CTOR = 0x141400BC0
FAM_RESET = 0x1414B9140
LIMIT = 0x61A9

# (site, join, kind, digest of decoded instructions, stub body)
#   kind P: the guard yields &profile[k]; F: it yields &familiarity[k] - 0x186a4 (the shipped
#   code adds 0x186a4 after the join).  In the stub bodies:
#     {N}   entries          {PD} profile' - this      {FD} familiarity' - this - 0x186a4
#     {PA}  profile' - block (sites whose base register is the block, not the object)
#     {L}   a label of the stub's own
import hashlib
SITES = [
    (0x1412dc184, 0x1412dc1a2, 'P', '3f3e979e0420ed3ae41e9a3dc50e62c716746eeeef76617c5f4c8c75ec060af6', 'mov rax, rcx; shr rax, 32; cmp eax, {N}; jb {L}; xor eax, eax; {L}: lea rdx, [r13 + rax*4 + {PA}]'),
    (0x1412dd846, 0x1412dd85f, 'F', '4f0737783e21ba734d22a214dc64b5769e49927f77e2feddc25fd51e3f88b962', 'mov qword ptr [rsp + 0x550], rsi; mov rcx, rax; shr rcx, 32; cmp ecx, {N}; jb {L}; xor ecx, ecx; {L}: lea r15, [r15 + rcx*8 + {FD}]'),
    (0x1412df09e, 0x1412df0bb, 'F', '5142e851d8adf26c8b68a7670687c71ee3d478a559d54ef4577a44a1f4c973ac', 'mov rcx, rax; shr rcx, 32; cmp ecx, {N}; jb {L}; xor ecx, ecx; {L}: lea rax, [r13 + rcx*8 + {FD}]'),
    (0x1412e05ad, 0x1412e05be, 'P', '26f240903fe40d67e2854a090ed39000d45a09967084a599286ad59fcab28d9b', 'mov rax, rbx; shr rax, 32; cmp eax, {N}; jb {L}; xor eax, eax; {L}: lea rdi, [rdi + rax*4 + {PD}]'),
    (0x1412e109b, 0x1412e10ac, 'P', '035c5186a81e1e64d6985c72df8124359580961437acfab85d4ae5406268d755', 'mov rcx, rax; shr rcx, 32; cmp ecx, {N}; jb {L}; xor ecx, ecx; {L}: lea rdx, [rdx + rcx*4 + {PD}]'),
    (0x141531990, 0x1415319a1, 'F', '840204a4bf72beda4702d15df956f3f98828fddd0117bcee63ccd1d672cedee4', 'mov rcx, rax; shr rcx, 32; cmp ecx, {N}; jb {L}; xor ecx, ecx; {L}: lea rdi, [rdi + rcx*8 + {FD}]'),
    (0x141532004, 0x141532024, 'P', '0f9af4acd5e734e25a279cbf62e1494d16bb79b88ef751808a7d9dd6dd0d31dc', 'mov r8, qword ptr [rax + 0x48]; mov rax, qword ptr [rbx + 0x2c]; mov rcx, rax; shr rcx, 32; cmp ecx, {N}; jb {L}; xor ecx, ecx; {L}: lea r8, [r8 + rcx*4 + {PA}]'),
    (0x14153225d, 0x141532276, 'P', 'd83a58ca6184f17b9a406b76abea0b35f0aa4f221187ef2ab6dffcc139870a47', 'mov rax, qword ptr [rsp + 0x1f0]; mov rcx, rax; shr rcx, 32; cmp ecx, {N}; jb {L}; xor ecx, ecx; {L}: lea rdx, [rdx + rcx*4 + {PD}]'),
    (0x1415332dd, 0x1415332f0, 'P', 'c4e807733f061edd407aa7f4162497e1eb6d5a66795875f3c61a7886b5691f05', 'mov eax, dword ptr [rbp - 0x50]; cmp eax, {N}; jb {L}; xor eax, eax; {L}: lea rcx, [rcx + rax*4 + {PD}]'),
    (0x1415334d1, 0x1415334e4, 'P', 'edbe7e643b03f4a35f1216df3d77cbd4b731280267f7407ed65337f700c00133', 'mov eax, dword ptr [rbp - 0x50]; cmp eax, {N}; jb {L}; xor eax, eax; {L}: lea rcx, [rcx + rax*4 + {PD}]'),
    (0x141534843, 0x141534859, 'F', '4246f4ebde7405b555e10af41930247d85fcca4c7dd378ad5b53255ac3693bae', 'mov qword ptr [rsp + 0x58], rbp; mov rcx, rax; shr rcx, 32; cmp ecx, {N}; jb {L}; xor ecx, ecx; {L}: lea rdi, [rdi + rcx*8 + {FD}]'),
    (0x141534d28, 0x141534d3e, 'P', '419a0f65feee4cedf161a2a683c2552dbf0169175b705b1257b46d4ec29f6aaa', 'mov rcx, rax; shr rcx, 32; cmp ecx, {N}; jb {L}; xor ecx, ecx; {L}: lea r13, [r13 + rcx*4 + {PD}]; mov qword ptr [rbp + 0x77], r13'),
    (0x1415355ca, 0x1415355e0, 'F', '542ff05306669f5427a33d3ac14971d539b3f367f1fb38a8f557853546af392d', 'mov rax, rbx; shr rax, 32; cmp eax, {N}; jb {L}; xor eax, eax; {L}: lea rax, [rdi + rax*8 + {FD}]'),
    (0x14153577c, 0x14153579c, 'F', '995f2921bec7a335df2b11111a63b6d642fe6084bcd0bcc44e383414b5c26602', 'mov qword ptr [rsp + 0x60], rbp; mov qword ptr [rsp + 0x68], rsi; mov rax, rbx; shr rax, 32; cmp eax, {N}; jb {L}; xor eax, eax; {L}: lea rsi, [rdi + rax*8 + {FD}]'),
    (0x1415364b6, 0x1415364c7, 'P', 'c64770c2cc4da81978ee3ffdeeb3931fd4a30c9eb87dc3307bb289ab6b2aaf40', 'mov rcx, rax; shr rcx, 32; cmp ecx, {N}; jb {L}; xor ecx, ecx; {L}: lea rbx, [rbx + rcx*4 + {PD}]'),
]

# the three 0x61a9 constants that are loop counts, not guards: covered by the call stubs below
LOOP_COUNTS = [(0x141400BDA, "mov edx, 0x61a9"),    # CTOR: zero profile[], stamp familiarity[]
               (0x1414B915E, "mov edx, 0x61a9"),    # FAM_RESET
               (0x1413FF91D, "mov r9d, 0x61a9")]    # COPIER

COPY_CALLS = [  # (site, direction): rcx = dst object, rdx = src object
    (0x141401A00, "load"),   # 0x1414016b0: copy A -> block
    (0x141401FAE, "save"),   # 0x141401c10: block -> copy A
]
INIT_CALLS = [  # (site, target, what): rcx = the block's object
    (0x1414BBB21, CTOR, "ctor"),       # 0x1414bb970
    (0x1414BBFC7, CTOR, "ctor"),       # 0x1414bbe60
    (0x1414B89DD, FAM_RESET, "reset"), # 0x1414b8750
]
CTOR_COPY_A = 0x141401323               # the copy A constructor's call: left alone (save fills it)


def _ks():
    import keystone
    return keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_64)


def _md():
    from capstone import Cs, CS_ARCH_X86, CS_MODE_64
    md = Cs(CS_ARCH_X86, CS_MODE_64)
    md.detail = True
    return md


def text(ins):
    return ("%s %s" % (ins.mnemonic, ins.op_str)).strip()


def disps(subsys_blk, region_blk):
    """the displacements the stubs carry, all checked to fit a disp32"""
    d = region_blk - subsys_blk
    v = {"PD": d, "FD": d + P_BYTES - FAM_OFF, "PA": region_blk, "N": N}
    for k, x in v.items():
        if not 0 <= x < 0x7FFFFFFF:
            raise SystemExit("growthprof: %s = 0x%x does not fit a disp32" % (k, x))
    return v


def _asm(src, at):
    code, _ = _ks().asm(src, at)
    return bytes(code)


def _readback(code, at):
    ins = list(_md().disasm(code, at))
    if sum(i.size for i in ins) != len(code):
        raise SystemExit("growthprof: the stub at 0x%x does not decode as built" % at)
    return ins


def guard_stub(body, at, join, v, k):
    src = body.format(L="g%d" % k, **{x: "%#x" % y for x, y in v.items()}) + "; jmp %#x" % join
    code = _asm(src.replace("; ", "\n"), at)
    ins = _readback(code, at)
    if ins[-1].mnemonic != "jmp" or ins[-1].operands[0].imm != join:
        raise SystemExit("growthprof: stub 0x%x does not return to 0x%x" % (at, join))
    lea = [i for i in ins if i.mnemonic == "lea" and i.operands[1].mem.scale in (4, 8)]
    if len(lea) != 1:
        raise SystemExit("growthprof: stub 0x%x has %d scaled lea" % (at, len(lea)))
    m = lea[0].operands[1].mem
    if m.disp not in (v["PD"], v["FD"], v["PA"]) or (m.scale == 4) == (m.disp == v["FD"]):
        raise SystemExit("growthprof: stub 0x%x indexes with disp 0x%x scale %d" % (at, m.disp, m.scale))
    caps = [i for i in ins if i.mnemonic == "cmp" and i.operands[1].type == 2]
    if len(caps) != 1 or caps[0].operands[1].imm != N:
        raise SystemExit("growthprof: stub 0x%x bound is not %d" % (at, N))
    return code


def copy_stub(at, direction, v):
    """run the copier, then move the region: load copies copy A -> block, save block -> copy A"""
    dst, src = (v["PD"], COPY_EXT) if direction == "load" else (COPY_EXT, v["PD"])
    body = """
        push rsi
        push rdi
        push rbx
        sub rsp, 0x20
        mov rdi, rcx
        mov rsi, rdx
        call %#x
        mov rbx, rax
        add rdi, %#x
        add rsi, %#x
        mov ecx, %#x
        rep movsq
        mov rax, rbx
        add rsp, 0x20
        pop rbx
        pop rdi
        pop rsi
        ret
    """ % (COPIER, dst, src, PROFILES // 8)
    code = _asm(body, at)
    ins = _readback(code, at)
    calls = [i for i in ins if i.mnemonic == "call"]
    if len(calls) != 1 or calls[0].operands[0].imm != COPIER:
        raise SystemExit("growthprof: copy stub 0x%x does not call the copier" % at)
    return code


def init_stub(at, target, what, v):
    """run the shipped initialiser, then do to the region what it does to the 25,001 entries"""
    prof = "" if what == "reset" else """
        lea rdi, [rbx + %#x]
        xor eax, eax
        mov ecx, %#x
        rep stosd
    """ % (v["PD"], N)
    body = """
        push rdi
        push rbx
        sub rsp, 0x28
        mov rbx, rcx
        call %#x
        mov qword ptr [rsp + 0x20], rax
        %s
        lea rdi, [rbx + %#x]
        mov rax, %#x
        mov ecx, %#x
        rep stosq
        mov rax, qword ptr [rsp + 0x20]
        add rsp, 0x28
        pop rbx
        pop rdi
        ret
    """ % (target, prof, v["PD"] + P_BYTES, FAM_INIT, N)
    code = _asm(body, at)
    _readback(code, at)
    return code


def branch_targets(read, start, end, starts):
    """every jump or call that lands strictly inside (start, end) from outside [start, end),
    found by decoding linearly from each .pdata function start (`starts`, sorted) whose code
    may reach the span with a rel8: the functions overlapping [start - 0x90, end + 0x90]"""
    import bisect
    lo, hi = start - 0x90, end + 0x90
    k = max(0, bisect.bisect_right(starts, lo) - 1)
    out = []
    md = _md()
    while k < len(starts) and starts[k] < hi:
        f0 = starts[k]
        f1 = starts[k + 1] if k + 1 < len(starts) else f0 + 0x1000
        for ins in md.disasm(read(f0, f1 - f0), f0):
            if ins.group(1) or ins.group(2) or ins.group(7):   # jump, call, relative
                for op in ins.operands:
                    if op.type == 2 and start < op.imm < end and not start <= ins.address < end:
                        out.append((ins.address, op.imm))
        k += 1
    return out


def patches(read, subsys_blk, region_blk, rel32_targets=None, starts=None):
    """-> patchset-style patches.  read(va, k) gives the shipped bytes of the code section.
    rel32_targets(start, end) -> [(va, target)] for rel32 branches from anywhere in the code."""
    md = _md()
    v = disps(subsys_blk, region_blk)
    out, jumps = [], []

    def shipped_seq(va, end, want):
        code = read(va, end - va)
        got = [text(i) for i in md.disasm(code, va)]
        size = sum(i.size for i in md.disasm(code, va))
        if hashlib.sha256("\n".join(got).encode()).hexdigest() != want or size != end - va:
            raise SystemExit("growthprof 0x%x: %r, not %r -- another exe?" % (va, got, want))
        return code

    for va, want in LOOP_COUNTS:
        if text(next(md.disasm(read(va, 16), va))) != want:
            raise SystemExit("growthprof 0x%x: not %r" % (va, want))
    for va, _ in COPY_CALLS:
        if text(next(md.disasm(read(va, 16), va))) != "call 0x%x" % COPIER:
            raise SystemExit("growthprof 0x%x: not the copier call" % va)
    for va, tgt, _ in INIT_CALLS:
        if text(next(md.disasm(read(va, 16), va))) != "call 0x%x" % tgt:
            raise SystemExit("growthprof 0x%x: not a call to 0x%x" % (va, tgt))

    at = CAVE
    for k, (va, end, kind, want, body) in enumerate(SITES):
        old = shipped_seq(va, end, want)
        bad = branch_targets(read, va, end, starts) if starts else []
        if rel32_targets:
            bad += rel32_targets(va, end)
        if bad:
            raise SystemExit("growthprof 0x%x: branches land inside the span: %s"
                             % (va, ", ".join("0x%x->0x%x" % b for b in bad)))
        code = guard_stub(body, at, end, v, k)
        out.append({"va": "0x%x" % at, "old": bytes(len(code)).hex(), "new": code.hex(),
                    "why": "growth profiles: guard 0x%x stub -- %s'[pid] for %d entries"
                           % (va, "profile" if kind == "P" else "familiarity", N),
                    "asm": "code cave"})
        new = b"\xe9" + struct.pack("<i", at - (va + 5)) + b"\xcc" * (len(old) - 5)
        jumps.append({"va": "0x%x" % va, "old": old.hex(), "new": new.hex(),
                      "why": "growth profiles: %s guard (cmp word, 0x61a9) -> stub 0x%x, back at 0x%x"
                             % ("profile" if kind == "P" else "familiarity", at, end),
                      "asm": "jmp 0x%x" % at})
        at = (at + len(code) + 15) & ~15
    for va, direction in COPY_CALLS:
        code = copy_stub(at, direction, v)
        out.append({"va": "0x%x" % at, "old": bytes(len(code)).hex(), "new": code.hex(),
                    "why": "growth profiles: copy A %s stub -- the copier, then 0x%x bytes %s"
                           % (direction, PROFILES, "copy+0x%x -> object+0x%x" % (COPY_EXT, v["PD"])
                              if direction == "load" else "object+0x%x -> copy+0x%x" % (v["PD"], COPY_EXT)),
                    "asm": "code cave"})
        jumps.append({"va": "0x%x" % va, "old": bytes(read(va, 5)).hex(),
                      "new": (b"\xe8" + struct.pack("<i", at - (va + 5))).hex(),
                      "why": "growth profiles: copy A %s -> stub 0x%x" % (direction, at),
                      "asm": "call 0x%x" % at})
        at = (at + len(code) + 15) & ~15
    for va, tgt, what in INIT_CALLS:
        code = init_stub(at, tgt, what, v)
        out.append({"va": "0x%x" % at, "old": bytes(len(code)).hex(), "new": code.hex(),
                    "why": "growth profiles: block %s stub -- 0x%x, then the region (%s)"
                           % (what, tgt, "profiles 0, familiarity 0x%x" % FAM_INIT if what == "ctor"
                              else "familiarity 0x%x" % FAM_INIT),
                    "asm": "code cave"})
        jumps.append({"va": "0x%x" % va, "old": bytes(read(va, 5)).hex(),
                      "new": (b"\xe8" + struct.pack("<i", at - (va + 5))).hex(),
                      "why": "growth profiles: block %s call -> stub 0x%x" % (what, at),
                      "asm": "call 0x%x" % at})
        at = (at + len(code) + 15) & ~15
    if at > CAVE + 0x1000:
        raise SystemExit("growthprof: the stubs run past the page (0x%x)" % at)
    # caves first: the applier writes in order, and a jump must not exist before its code
    return out + jumps


def spans():
    """the code spans this step replaces: a set patch inside one is superseded"""
    return [(va, end) for va, end, *_ in SITES]


def info(subsys_blk, region_blk):
    v = disps(subsys_blk, region_blk)
    return {"entries": N, "bytes": "0x%x" % PROFILES, "block_region": "0x%x" % region_blk,
            "object_in_block": "0x%x" % subsys_blk, "profile_disp": "0x%x" % v["PD"],
            "copy_a_slot": "0x%x" % COPY_A, "copy_a_growth": "0x%x" % PROFILES,
            "copy_a_region": "object+0x%x" % COPY_EXT, "cave": "0x%x" % CAVE,
            "guards": len(SITES)}
