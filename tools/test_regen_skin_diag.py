r"""python tools/test_regen_skin_diag.py

f57 (david83, 01.12.2026): a skin colour set in Edit for a new GigaPack player (Coda 97565,
Vallocchia 97568, Liguori 97580) was gone in a new Master League. fl26regen's faces pass writes the
pack face's 56 appearance bytes (the skin is bits 0-2 of byte 33) over every new player's record
the appearance table holds, at every pass. fl26regen.dll says what it finds (since f57 a record
Edit changed is kept -- tools/test_regen_edit_keep.py; this test checks the lines):

  * at the first faces pass after the database block moved (a load, a new career) one line
    "faces: new players with a table record of their own: K of N (first ids ...; lookups ...)";
  * at a pass that writes a new player's face over a record of his that was not the pack face,
    "faces: pass P: K record(s) differed from the pack face before written again
    (<id> skin a->b, ...)" -- at most 8 ids, the first 20 such passes and every 200th after,
    and every first pass after the block moved.

This builds the DLL (-DFL26REGEN_TEST, as tools/test_regen_faces_pass.py) on a table and a
database of the test's own and checks both lines, that a pass with nothing to say says nothing,
and that the faces written are the same as before (the pack face over the record).

Skipped (exit 0, says so) without zig.
"""
import ctypes, os, random, shutil, struct, subprocess, tempfile

import test_regen_faces_pass as tp

N = 0
SKIN = 33                                       # fl26regen.c APP_SKIN: byte 33 of the 56, bits 0-2
NATS = (237, 80, 13, 146, 200, 7)               # tp.World: the nationality of id pid is NATS[pid % 6]


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def drain(D):
    buf = ctypes.create_string_buffer(4096)
    out = []
    while D.fl26_regen_log(buf, 4096) > 0:
        out.append(buf.value.decode("latin-1"))
    return [l for l in "".join(out).splitlines() if l]


def rec_off(w, pid):
    n, raw = w.table()
    for i in range(n):
        if struct.unpack_from("<I", raw, i * tp.APP_STRIDE)[0] == pid:
            return tp.TAB_DISP + i * tp.APP_STRIDE
    return None


def main():
    zig = tp.find_zig()
    if not zig:
        print("test_regen_skin_diag: SKIPPED (no zig)")
        return
    T = tempfile.mkdtemp(prefix="regenskin-")
    dlls = []
    try:
        dll = os.path.join(T, "fl26regen.dll")
        r = subprocess.run([zig, "cc", "-shared", "-target", "x86_64-windows-gnu", "-O2", "-s", "-DFL26REGEN_TEST",
                            "-o", dll, tp.SRC, "-lkernel32"], capture_output=True, text=True)
        ok("fl26regen.dll builds with the diagnostics (zig cc)", r.returncode == 0 and os.path.exists(dll))
        packbytes = tp.pack(200, random.Random(57))
        pk = os.path.join(T, "pack.bin")
        open(pk, "wb").write(packbytes)

        def face_data(k):
            off = 8 + 512 + 4 + k * 60 + 4
            return packbytes[off:off + tp.APP_LEN]

        game = list(range(1, 2001))
        new = list(range(97500, 97700))
        own = [97565, 97568, 97580]                 # new players with a record in the table
        for wrapped in (True, False):
            tag = "lookups wrapped" if wrapped else "lookups not wrapped"
            copy = os.path.join(T, "r%d.dll" % len(dlls))
            shutil.copy(dll, copy)
            D = ctypes.CDLL(copy)
            dlls.append(D)
            D.fl26_regen_log.argtypes = [ctypes.c_char_p, ctypes.c_int]
            D.fl26_regen_face_pick.argtypes = [ctypes.c_uint32, ctypes.c_uint]
            w = tp.World(D, pk, 4000, sorted(game[:1500] + own), game + new, [(new[0], new[-1], 0)], [], [],
                         wrapped=wrapped, seed=11)
            drain(D)
            pick = {pid: D.fl26_regen_face_pick(pid, NATS[pid % 6]) for pid in own}
            # the records as the game holds them: 97565 light (1), the others what the test drew
            o = rec_off(w, 97565)
            w.obj[o + tp.APP_DATA + SKIN] = (w.obj[o + tp.APP_DATA + SKIN][0] & ~7) | 1
            before = {pid: w.obj[rec_off(w, pid) + tp.APP_DATA + SKIN][0] & 7 for pid in own}
            differs = [pid for pid in own
                       if bytes(w.obj[rec_off(w, pid) + tp.APP_DATA:rec_off(w, pid) + tp.APP_DATA + tp.APP_LEN])
                       != face_data(pick[pid])]
            w.pass_()
            lines = drain(D)
            ownl = [l for l in lines if l.startswith("faces: new players with a table record of their own:")]
            exp_own = len(own)            # not wrapped, the records the pass puts in are not counted as theirs
            ok("%s: the first pass says how many new players have a record (%s)" % (tag, ownl),
               len(ownl) == 1 and (" %d of %d " % (exp_own, len(new))) in ownl[0])
            ok("%s: ... with the first ids and how the lookups stand" % tag,
               "first ids 97565 97568 97580;" in ownl[0]
               and ("lookups wrapped" if wrapped else "lookups not wrapped, the records are ours") in ownl[0])
            difl = [l for l in lines if "differed from the pack face before written again" in l]
            want = ", ".join("%d skin %d->%d" % (pid, before[pid], face_data(pick[pid])[SKIN] & 7) for pid in differs)
            ok("%s: the records that were not the pack face, with the skin before and after (%s)" % (tag, difl),
               len(difl) == 1 and ("%d record(s)" % len(differs)) in difl[0] and want in difl[0] and differs)
            ok("%s: the faces written are the pack faces, as before" % tag,
               all(bytes(w.obj[rec_off(w, pid) + tp.APP_DATA:rec_off(w, pid) + tp.APP_DATA + tp.APP_LEN])
                   == face_data(pick[pid]) for pid in own))
            w.pass_()
            ok("%s: a pass with nothing to say says nothing" % tag,
               not [l for l in drain(D) if l.startswith("faces: new players") or "differed from" in l])
            # Edit (or the game) puts another skin in 97568's record: since f57 that is kept, said in
            # its own line (tools/test_regen_edit_keep.py), not as a record written again
            o = rec_off(w, 97568)
            new_skin = face_data(pick[97568])[SKIN] & 7
            set_to = 1 if new_skin != 1 else 2
            w.obj[o + tp.APP_DATA + SKIN] = (w.obj[o + tp.APP_DATA + SKIN][0] & ~7) | set_to
            w.pass_()
            lines = drain(D)
            ok("%s: one changed record later: no 'differed' line, the change kept (%s)" % (tag, lines),
               not [l for l in lines if "differed from" in l]
               and [l for l in lines if "player 97568 was changed in Edit" in l]
               and w.obj[o + tp.APP_DATA + SKIN][0] & 7 == set_to)
            # many records changed at once (more than 64, not wrapped: every new player has a record):
            # the pack faces written again, at most 8 ids in the 'differed' line
            for pid in new:
                o = rec_off(w, pid)
                if o is not None:
                    w.obj[o + tp.APP_DATA + SKIN] = (w.obj[o + tp.APP_DATA + SKIN][0] & ~7) | (1 if
                        (face_data(D.fl26_regen_face_pick(pid, NATS[pid % 6]))[SKIN] & 7) != 1 else 2)
            w.pass_()
            lines = drain(D)
            difl = [l for l in lines if "differed from" in l]
            if wrapped:
                ok("%s: 3 changed records: kept, no 'differed' line" % tag,
                   not difl and len([l for l in lines if "was changed in Edit" in l]) == 2)
            else:
                ok("%s: %d changed records: not Edit, one 'differed' line with 8 ids and '...'" % (tag, len(new)),
                   len(difl) == 1 and difl[0].count(" skin ") == 8 and difl[0].endswith(", ...)")
                   and any("records changed at once -- not Edit" in l for l in lines))
            # the database block moved (a load, a new career): the record line again, once
            nb = ctypes.create_string_buffer(w.blk.raw, len(w.blk.raw))
            struct.pack_into("<Q", w.owner, 0x48, ctypes.addressof(nb))
            D.fl26_regen_faces()
            lines = drain(D)
            w.pass_()
            lines += drain(D)
            ownl = [l for l in lines if l.startswith("faces: new players with a table record of their own:")]
            ok("%s: after the block moved the first pass says it again, the next does not (%s)" % (tag, ownl),
               len(ownl) == 1 and " of %d " % len(new) in ownl[0])
    finally:
        del dlls[:]
        shutil.rmtree(T, ignore_errors=True)
    print("test_regen_skin_diag: ok (%d)" % N)


if __name__ == "__main__":
    main()
