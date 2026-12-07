r"""python tools/test_b599_regen_other_career.py

B599 (antonimus_, 07.12.2026, beta 2, GigaPack 1.0): with Regen on, Arturo Vidal (39) and Marcelo Diaz
(40) wore a generated face; with Regen off their own, without a Build. Their names were their own.
fl26regen cleared its list of regens only when a save was loaded, so the regens of one career (old
players the game turned into 16-year-olds) stayed regens in a career started after it in the same run
of the game, and in Edit or Exhibition: real face hidden, a pack face written into their appearance
record.

Now each faces pass checks the list against the block the game holds: a regen who there is not
younger than the database says is dropped, and his record gets back what it held before. A real
regen (16 where the database has 39) stays one, also years later.

The DLL built with -DFL26REGEN_TEST (as tools/test_regen_faces_pass.py); a block and an appearance
table of the test's own. Skipped (exit 0, says so) without zig.
"""
import ctypes, os, random, shutil, struct, subprocess, tempfile

import test_regen_faces_pass as P

R_AGE = 0x1C
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def main():
    zig = P.find_zig()
    if not zig:
        print("test_b599_regen_other_career: SKIPPED (no zig)")
        return
    T = tempfile.mkdtemp(prefix="b599-")
    dlls = []
    try:
        dll = os.path.join(T, "fl26regen.dll")
        subprocess.run([zig, "cc", "-shared", "-target", "x86_64-windows-gnu", "-O2", "-s", "-DFL26REGEN_TEST", "-o",
                        dll, P.SRC, "-lkernel32"], check=True, capture_output=True)
        pk = os.path.join(T, "pack.bin")
        open(pk, "wb").write(P.pack(300, random.Random(7)))
        game = list(range(1, 3001))
        dbage = {pid: 20 + pid % 20 for pid in game}

        def world(with_db):
            copy = os.path.join(T, "r%d.dll" % len(dlls))       # a fresh DLL: its lists are process-wide
            shutil.copy(dll, copy)
            D = ctypes.CDLL(copy)
            dlls.append(D)
            w = P.World(D, pk, 30024, game + [0, 0], game, [], [], [], wrapped=True, seed=3)
            D.fl26_regen_is.argtypes = [ctypes.c_uint32]
            D.fl26_regen_test_dbages.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
            ages(w, 0)
            if with_db:
                D.fl26_regen_test_dbages(ctypes.addressof(w.blk), len(game))
            return D, w

        def ages(w, k, regens=()):
            """the block as a career k years on: every player k years older, the regens 16 + k"""
            for i, pid in enumerate(game):
                w.blk[i * P.STRIDE + R_AGE] = (16 + k) if pid in regens else dbage[pid] + k

        def note(D, pid):
            rec = ctypes.create_string_buffer(P.STRIDE)
            struct.pack_into("<I", rec, P.R_ID, pid)
            struct.pack_into("<H", rec, P.R_NAT, 237)
            D.fl26_regen_test_note(ctypes.addressof(rec))

        def look(w, pid):
            n, raw = w.table()
            for i in range(n):
                if struct.unpack_from("<I", raw, i * P.APP_STRIDE)[0] == pid:
                    off = P.TAB_DISP + i * P.APP_STRIDE + P.APP_DATA
                    return off, bytes(w.obj[off:off + P.APP_LEN])
            return None, None

        def own(w, pid):
            n, raw = w.game
            for i in range(n):
                if struct.unpack_from("<I", raw, i * P.APP_STRIDE)[0] == pid:
                    off = i * P.APP_STRIDE + P.APP_DATA
                    return raw[off:off + P.APP_LEN]

        def log(D):
            buf = ctypes.create_string_buffer(1 << 16)
            D.fl26_regen_log(buf, len(buf))
            return buf.value.decode("latin-1")

        D, w = world(True)
        old = (500, 501, 502)
        ages(w, 0, old)                                      # career A: three old players regenerated
        for pid in old:
            note(D, pid)
        w.pass_()
        ok("career A: a regen is one, his record wears a pack face",
           all(D.fl26_regen_is(p) for p in old) and look(w, 500)[1] != own(w, 500))
        ages(w, 1, old)                                      # a year on: all one older, the regens 17
        w.pass_()
        ok("career A a year on: the regens stay regens", all(D.fl26_regen_is(p) for p in old)
           and look(w, 501)[1] != own(w, 501))
        ages(w, 5, old)
        w.pass_()
        ok("... and five years on", all(D.fl26_regen_is(p) for p in old))

        ages(w, 0)                                           # career B: Vidal is 39 again, as in the database
        off, _ = look(w, 502)
        w.obj[off:off + P.APP_LEN] = b"\x55" * P.APP_LEN       # the game built 502's record again: its own bytes
        log(D)
        w.pass_()
        ok("career B (B599): the regens of career A are regens no more", not any(D.fl26_regen_is(p) for p in old))
        ok("... their records hold what they held before the pack face",
           look(w, 500)[1] == own(w, 500) and look(w, 501)[1] == own(w, 501))
        ok("... a record the game wrote again in between is left as the game wrote it",
           look(w, 502)[1] == b"\x55" * P.APP_LEN)
        said = log(D)
        ok("... the log says so, with the ids", "no longer younger than the database" in said and "500" in said)
        others = [p for p in game if p not in old]
        ok("... nobody else's record changed", all(look(w, p)[1] == own(w, p) for p in others[::97]))
        w.pass_()
        ok("career B, a pass later: nothing changes again", look(w, 500)[1] == own(w, 500))

        note(D, 700)                                         # career B regenerates a player of its own
        note(D, 5000)                                        # and one the block does not hold
        ages(w, 0, (700,))
        w.pass_()
        ok("career B's own regen is one, wears a pack face; one not in the block stays one",
           D.fl26_regen_is(700) and look(w, 700)[1] != own(w, 700) and D.fl26_regen_is(5000))

        D2, w2 = world(False)                                # no database seen (the start thread never ran)
        note(D2, 900)
        w2.pass_()
        ok("without the database's ages a regen stays one (as before)", D2.fl26_regen_is(900)
           and look(w2, 900)[1] != own(w2, 900))
    finally:
        del dlls[:]
        shutil.rmtree(T, ignore_errors=True)
    print("1..%d" % N)


if __name__ == "__main__":
    main()
