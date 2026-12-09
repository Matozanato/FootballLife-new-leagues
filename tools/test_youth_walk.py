r"""python tools/test_youth_walk.py

kb4 D4 (09.12.2026, beta 4 candidate on the GigaPack): at the New Year the youth pass of fl26regen
logged "0 players at 10 youth clubs" and the U19 club kept its 19-year-olds. The pass walked the
first 30001 player records only (the game's own bound), and fl26caps widens the array and the
retirement pass to 180017: the clubs Build made have their players past 30001.

The DLL built with -DFL26REGEN_TEST; a block of the test's own with 40,000 players, a youth club
whose players lie past 30001 and one before it. Skipped (exit 0, says so) without zig.
"""
import ctypes, os, shutil, struct, subprocess, tempfile

import test_regen_faces_pass as P

OWNER_RVA, STRIDE = 0x3705E10, 0x17C
R_AGE, R_ID, R_STATUS, R_TEAM = 0x1C, 0x30, 0x13C, 0x164
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def main():
    zig = P.find_zig()
    if not zig:
        print("test_youth_walk: SKIPPED (no zig)")
        return
    T = tempfile.mkdtemp(prefix="ywalk-")
    try:
        dll = os.path.join(T, "fl26regen.dll")
        subprocess.run([zig, "cc", "-shared", "-target", "x86_64-windows-gnu", "-O2", "-s", "-DFL26REGEN_TEST", "-o",
                        dll, P.SRC, "-lkernel32"], check=True, capture_output=True)
        D = ctypes.CDLL(dll)
        D.fl26_regen_test_block.argtypes = [ctypes.c_uint64, ctypes.c_uint32]
        D.fl26_regen_youth_club.argtypes = [ctypes.c_uint32, ctypes.c_int]
        D.fl26_regen_youth_ids.argtypes = [ctypes.c_uint32, ctypes.c_uint32]
        D.fl26_regen_youth_stats.argtypes = [ctypes.c_void_p]

        n = 40000
        far, near, other = 71806, 1234, 5000            # youth club past 30001, youth club before it, a senior club
        blk = ctypes.create_string_buffer(n * STRIDE + 8)
        team = {}
        for i in range(n):
            pid = 100000 + i
            if 35000 <= i < 35030:
                t, age = far, (19 if i < 35008 else 17)   # eight 19-year-olds, as kb4 D4's Albania U19
            elif 100 <= i < 110:
                t, age = near, (19 if i < 102 else 16)
            else:
                t, age = other, 25
            team[pid] = t
            struct.pack_into("<I", blk, i * STRIDE + R_ID, pid)
            struct.pack_into("<I", blk, i * STRIDE + R_TEAM, (t << 14) | 7)
            blk[i * STRIDE + R_AGE] = age
        struct.pack_into("<I", blk, n * STRIDE, n)
        owner = ctypes.create_string_buffer(0x68)
        struct.pack_into("<Q", owner, 0x48, ctypes.addressof(blk))
        cell = ctypes.c_uint64(ctypes.addressof(owner))
        D.fl26_regen_test_block((ctypes.addressof(cell) - OWNER_RVA) % (1 << 64), n * STRIDE)
        D.fl26_regen_youth_club(far, 18)
        D.fl26_regen_youth_club(near, 18)
        D.fl26_regen_youth_ids(100000 + 35000, 100000 + 35029)
        D.fl26_regen_youth_ids(100000 + 100, 100000 + 109)

        D.fl26_regen_test_youth()
        st = (ctypes.c_uint32 * 6)()
        D.fl26_regen_youth_stats(st)
        buf = ctypes.create_string_buffer(1 << 16)
        D.fl26_regen_log(buf, len(buf))
        said = buf.value.decode("latin-1")

        def status(i):
            return struct.unpack_from("<I", blk, i * STRIDE + R_STATUS)[0] & 0xF

        ok("every player of both youth clubs is seen, the ones past 30001 too (%d)" % st[5], st[5] == 40)
        ok("the 8 + 2 too old ones are marked retiring (%d)" % st[1], st[1] == 10)
        ok("the club past 30001: its eight 19-year-olds marked, its 17-year-olds not",
           all(status(i) == 4 for i in range(35000, 35008)) and not any(status(i) for i in range(35008, 35030)))
        ok("the club before it: the same", status(100) == 4 and status(101) == 4 and not any(status(i) for i in range(102, 110)))
        ok("nobody of a senior club is touched", not any(status(i) for i in (0, 50, 20000, 39999)))
        ok("the log says how many records were walked (%s)" % [l for l in said.splitlines() if "New Year" in l],
           "40 players at 2 youth clubs (40000 walked); too old: 10 replaced" in said)
        print("all passed (%d)" % N)
    finally:
        shutil.rmtree(T, ignore_errors=True)


if __name__ == "__main__":
    main()
