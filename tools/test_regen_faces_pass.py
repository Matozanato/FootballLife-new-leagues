r"""python tools/test_regen_faces_pass.py

MS-GAMEPLAN-LAG (vlad_c5 29.11.2026; ticket 1573478092771434706, 21.11.): with GigaPack in Master
League, Game Plan and picking players stall -- on the rig one frame of 159-236 ms every time the
cursor lands on a player without a real face (notes/test-gp2/rc3/lag/report.md), none with
fl26regen off. The suspect in our code was fl26regen's faces pass (fl26_regen_faces, started by the
loader every 32 file requests, at most every 250 ms): it looks every regen and each of the world's
new players (GigaPack: 108,699) up in the appearance table, a binary search each, and the "new
players" scan of the whole database again when the database block moves.

This measures that pass without the game, on a database block and an appearance table of the
test's own with the GigaPack's shape (the DLL built with -DFL26REGEN_TEST, as
tools/test_face_pool.py does):
  * a pass on the table as the game keeps it (30,024 records; 65,000 with fl26appcap, filled);
  * a pass right after the database block moved (the new-player scan of all 135,000 players and
    the rebuild of their records again).
A pass must stay under the loader's own "slow" line (SLOW_MS, 20 ms in sider/fl26regen.lua), one after
the block moved under 80 ms, half the shortest stall; on the test PC (30.11.2026) they take 2-7 ms
and 11-18 ms. So the pass is not the stall: the time is to be found in the game (the in-game
measurement of MS-GAMEPLAN-LAG in the table of functions). It also checks that a pass writes the faces it should
(the records of regens and new players the table holds), so the timing is of a pass doing its work.

Skipped (exit 0, says so) without zig.
"""
import ctypes, glob, os, random, shutil, struct, subprocess, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "native", "fl26regen.c")
N = 0
SLOW_MS = 20.0                               # sider/fl26regen.lua: a call this long is logged as slow
MOVED_MS = 80.0                              # half the shortest stall measured on the rig (159 ms)

OWNER_RVA, STRIDE, R_ID, R_NAT = 0x3705E10, 0x17C, 0x30, 0x144   # fl26regen.c
APP_STRIDE, APP_DATA, APP_LEN = 0x48, 0x0C, 56
TAB_DISP = 0x100


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def find_zig():
    z = os.environ.get("ZIG")
    if z and os.path.exists(z):
        return z
    z = shutil.which("zig")
    if z:
        return z
    found = sorted(glob.glob("D:/dev/tools/zig-*/zig.exe"))
    return found[-1] if found else None


def pack(nfaces, rng):
    """a version 2 pack: nationality n -> group n % 4, faces with portraits 0..99"""
    natmap = bytes(n % 4 for n in range(512))
    faces = b"".join(struct.pack("<BBH", k % 4, 0, k % 100) + bytes(rng.randrange(256) for _ in range(APP_LEN))
                     for k in range(nfaces))
    return b"FL26RF02" + natmap + struct.pack("<I", nfaces) + faces


class World:
    """a database block and an appearance table the DLL reads at [[base + OWNER_RVA] + 0x48 / 0x60]"""

    def __init__(self, D, packfile, cap, table_ids, block_ids, ranges, regens, copies, wrapped, seed):
        rng = random.Random(seed)
        self.D, self.cap = D, cap
        self.cnt_disp = TAB_DISP + cap * APP_STRIDE + 2
        self.obj = ctypes.create_string_buffer(self.cnt_disp + 8)
        for i, pid in enumerate(table_ids):
            off = TAB_DISP + i * APP_STRIDE
            struct.pack_into("<I", self.obj, off, pid)
            self.obj[off + APP_DATA:off + APP_DATA + APP_LEN] = bytes(rng.randrange(256) for _ in range(APP_LEN))
        struct.pack_into("<H", self.obj, self.cnt_disp, len(table_ids))
        self.blk = ctypes.create_string_buffer(len(block_ids) * STRIDE + 8)
        for i, pid in enumerate(block_ids):
            struct.pack_into("<I", self.blk, i * STRIDE + R_ID, pid)
            struct.pack_into("<H", self.blk, i * STRIDE + R_NAT, (237, 80, 13, 146, 200, 7)[pid % 6])
        struct.pack_into("<I", self.blk, len(block_ids) * STRIDE, len(block_ids))
        self.owner = ctypes.create_string_buffer(0x68)
        struct.pack_into("<Q", self.owner, 0x48, ctypes.addressof(self.blk))
        struct.pack_into("<Q", self.owner, 0x60, ctypes.addressof(self.obj))
        self.cell = ctypes.c_uint64(ctypes.addressof(self.owner))
        D.fl26_regen_test_app.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_uint32, ctypes.c_int]
        D.fl26_regen_test_block.argtypes = [ctypes.c_uint64, ctypes.c_uint32]
        D.fl26_regen_faces_load.argtypes = [ctypes.c_char_p]
        D.fl26_regen_new.argtypes = [ctypes.c_uint32, ctypes.c_uint32, ctypes.c_int]
        D.fl26_regen_copy.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
        D.fl26_regen_face.argtypes = [ctypes.c_uint32]
        D.fl26_regen_test_note.argtypes = [ctypes.c_void_p]
        D.fl26_regen_test_app(self.cnt_disp, cap, TAB_DISP, 1 if wrapped else 0)
        D.fl26_regen_test_block((ctypes.addressof(self.cell) - OWNER_RVA) % (1 << 64), len(block_ids) * STRIDE)
        self.nfaces = D.fl26_regen_faces_load(packfile.encode("mbcs"))
        for lo, hi, keep in ranges:
            D.fl26_regen_new(lo, hi, keep)
        for dst, src in copies:
            D.fl26_regen_copy(dst, src)
        self.game = self.table()                  # the game's own records, before any face of ours
        rec = ctypes.create_string_buffer(STRIDE)
        for pid in regens:
            struct.pack_into("<I", rec, R_ID, pid)
            struct.pack_into("<H", rec, R_NAT, (237, 80, 13, 146, 200, 7)[pid % 6])
            D.fl26_regen_test_note(ctypes.addressof(rec))
        self.base = self.table()

    def table(self):
        n = struct.unpack_from("<H", self.obj, self.cnt_disp)[0]
        return n, bytes(self.obj[TAB_DISP:TAB_DISP + n * APP_STRIDE])

    def restore(self, snap):
        """the game builds its table again: the records as they were before the pass"""
        n, raw = snap
        self.obj[TAB_DISP:TAB_DISP + len(raw)] = raw
        struct.pack_into("<H", self.obj, self.cnt_disp, n)

    def pass_(self):
        time.sleep(0.27)                          # FACES_EVERY: one pass in 250 ms
        t0 = time.perf_counter()
        r = self.D.fl26_regen_faces()
        return r, (time.perf_counter() - t0) * 1000.0



def gigapack(cap, rng, in_new):
    """the shape of a GigaPack world: the game's 26,395 ids, 108,699 new players up to the id bound in
    ranges of 30 (one listed twice, one keeps his portrait), 3,000 regens, 50 face copies; the
    table holds the game's players and in_new of the new ones (the face pack's records)"""
    game = list(range(1, 26396))
    new = list(range(262144 - 108699, 262144))
    ranges = [(new[k], new[min(k + 29, len(new) - 1)], 1 if k == 30 else 0) for k in range(0, len(new), 30)]
    ranges.append((new[0], new[29], 0))
    room = cap - 64 - 20 - 3                                # the spare records, the copies' inserts, 3 empty
    in_table_game = sorted(rng.sample(game, min(len(game), room - in_new)))
    table = in_table_game + sorted(rng.sample(new, in_new)) + [0, 0, 0]
    regens = rng.sample(game, 2900) + rng.sample(new, 100)
    rng.shuffle(regens)
    have = set(in_table_game)
    copies = [(rng.choice(in_table_game), rng.choice(in_table_game)) for _ in range(40)]
    copies += [(g, rng.choice(in_table_game)) for g in rng.sample([g for g in game if g not in have] or game, 10)]
    return table, game + new, ranges, regens, copies


def median(xs):
    return sorted(xs)[len(xs) // 2]


def main():
    zig = find_zig()
    if not zig:
        print("test_regen_faces_pass: SKIPPED (no zig)")
        return
    T = tempfile.mkdtemp(prefix="regenpass-")
    dlls = []
    try:
        dll = os.path.join(T, "fl26regen.dll")
        subprocess.run([zig, "cc", "-shared", "-target", "x86_64-windows-gnu", "-O2", "-s", "-DFL26REGEN_TEST", "-o",
                        dll, SRC, "-lkernel32"], check=True, capture_output=True)
        pk = os.path.join(T, "pack.bin")
        open(pk, "wb").write(pack(3000, random.Random(29)))
        for tag, cap, in_new in (("FL27 table 30,024", 30024, 1500), ("fl26appcap table 65,000, full", 65000, 38000)):
            copy = os.path.join(T, "r%d.dll" % len(dlls))       # a fresh DLL: its lists are process-wide
            shutil.copy(dll, copy)
            D = ctypes.CDLL(copy)
            dlls.append(D)
            w = World(D, pk, cap, *gigapack(cap, random.Random(cap), in_new), wrapped=True, seed=5)
            ok("%s: the world is in (%d faces, %d records)" % (tag, w.nfaces, w.game[0]), w.nfaces == 3000)
            steady, found = [], []
            for _ in range(5):
                w.restore(w.game)                 # the game's own appearance back: the pass writes again
                r, ms = w.pass_()
                steady.append(ms)
                found.append(r)
            ok("%s: a pass finds the records of regens and new players and writes their faces (%d found)"
               % (tag, found[-1]), found[-1] > in_new and len(set(found[1:])) == 1 and w.table() != w.game)
            moved = []
            for _ in range(5):
                nb = ctypes.create_string_buffer(w.blk.raw, len(w.blk.raw))   # the block moved (a load)
                w.keep = getattr(w, "keep", []) + [nb]
                struct.pack_into("<Q", w.owner, 0x48, ctypes.addressof(nb))
                t0 = time.perf_counter()
                D.fl26_regen_faces()
                moved.append((time.perf_counter() - t0) * 1000.0)
            ms, mm = median(steady), median(moved)
            print("   %s: a pass %.2f ms, right after the block moved %.2f ms (median of 5; slowest %.2f / %.2f)"
                  % (tag, ms, mm, max(steady[1:]), max(moved)))
            ok("%s: a pass stays under the loader's slow line of %.0f ms (%.2f ms)" % (tag, SLOW_MS, ms), ms < SLOW_MS)
            ok("%s: so does a pass after the block moved (%.2f ms), far from the stall's 159-236 ms" % (tag, mm),
               mm < MOVED_MS)
    finally:
        del dlls[:]
        shutil.rmtree(T, ignore_errors=True)
    print("test_regen_faces_pass: ok (%d)" % N)


if __name__ == "__main__":
    main()
