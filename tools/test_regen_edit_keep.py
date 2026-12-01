r"""python tools/test_regen_edit_keep.py

f57 (david83, 01.12.2026; FL Testovi SKIN 01.12., notes/test-gp2/k050j/SKIN/rezultati.md): Coda
97565's skin set in Edit was gone in a new Master League of the same session with fl26regen, and
stayed without it -- the faces pass wrote the pack face's 56 bytes over his record again.

Now (fl26regen.c apply_new_face / edits_settle / fl26_regen_edits_file):
  * a new player's record changed after the pass found it (not the pack face, not as found) is
    Edit's: left alone, one line "faces: player <id> was changed in Edit ...: his look is kept",
    and "<id> <hash>" in modules\fl26regen_edits.txt (FNV-1a 64 of the 56 bytes);
  * changed again: kept again, the file has the new hash;
  * a load (the block moves) whose record is as the file says: kept; one without the change (the
    record as the game had it): the pack face, as before;
  * a restart (a new DLL reading the file): the same;
  * a record of his own turning up for a player looked up past the table (wrapped lookups; Edit
    gives him one) and not the pack face: kept;
  * more than 64 records changed in one pass: no hand at work, every one gets the pack face back.

Builds the DLL (-DFL26REGEN_TEST) as tools/test_regen_faces_pass.py. Skipped (exit 0) without zig.
"""
import ctypes, os, random, shutil, struct, subprocess, tempfile

import test_regen_faces_pass as tp

N = 0
SKIN = 33
NATS = (237, 80, 13, 146, 200, 7)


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


def fnv(b):
    h = 0xcbf29ce484222325
    for c in b:
        h = ((h ^ c) * 0x100000001b3) & 0xffffffffffffffff
    return h or 1


def rec_off(w, pid):
    n, raw = w.table()
    for i in range(n):
        if struct.unpack_from("<I", raw, i * tp.APP_STRIDE)[0] == pid:
            return tp.TAB_DISP + i * tp.APP_STRIDE
    return None


def data(w, pid):
    o = rec_off(w, pid)
    return None if o is None else bytes(w.obj[o + tp.APP_DATA:o + tp.APP_DATA + tp.APP_LEN])


def set_skin(w, pid, skin):
    o = rec_off(w, pid) + tp.APP_DATA + SKIN
    w.obj[o] = (w.obj[o][0] & ~7) | skin


def put(w, pid, d):
    o = rec_off(w, pid)
    w.obj[o + tp.APP_DATA:o + tp.APP_DATA + tp.APP_LEN] = d


def insert(w, pid, d):
    """the game puts a record for pid in its table (sorted by id), as Edit does for a player it had none of"""
    n, raw = w.table()
    recs = [raw[i * tp.APP_STRIDE:(i + 1) * tp.APP_STRIDE] for i in range(n)]
    r = bytearray(tp.APP_STRIDE)
    struct.pack_into("<I", r, 0, pid)
    r[tp.APP_DATA:tp.APP_DATA + tp.APP_LEN] = d
    recs.append(bytes(r))
    recs.sort(key=lambda x: struct.unpack_from("<I", x, 0)[0])
    w.obj[tp.TAB_DISP:tp.TAB_DISP + len(recs) * tp.APP_STRIDE] = b"".join(recs)
    struct.pack_into("<H", w.obj, w.cnt_disp, len(recs))


def move_block(w):
    """a load / a new career: the database block at another address"""
    nb = ctypes.create_string_buffer(w.blk.raw, len(w.blk.raw))
    w.keep_alive = nb
    struct.pack_into("<Q", w.owner, 0x48, ctypes.addressof(nb))


def file_rows(path):
    """id -> (hash, pack face it was over or None, the 56 bytes or None)"""
    out = {}
    if os.path.exists(path):
        for l in open(path, encoding="latin-1"):
            if l.strip() and not l.startswith("#"):
                f = l.split()
                out[int(f[0])] = (int(f[1], 16), int(f[2]) if len(f) > 2 else None,
                                  bytes.fromhex(f[3]) if len(f) > 3 else None)
    return out


def file_ids(path):
    return {k: v[0] for k, v in file_rows(path).items()}


def syn(D, pid):
    D.fl26_regen_test_syn.restype = ctypes.c_void_p
    D.fl26_regen_test_syn.argtypes = [ctypes.c_uint32]
    return D.fl26_regen_test_syn(pid)


def syn_data(D, pid):
    a = syn(D, pid)
    return ctypes.string_at(a + tp.APP_DATA, tp.APP_LEN) if a else None


def syn_skin(D, pid, skin):
    b = ctypes.c_uint8.from_address(syn(D, pid) + tp.APP_DATA + SKIN)
    b.value = (b.value & ~7) | skin


def f57b(D, w, edits, P, pick, load):
    """SKIN2 01.12. (k050j/EDIT4/rezultati_skin2.md): wrapped, the GigaPack's new players have no
    table record at all ("faces pass (0 records)"); Edit writes the look into the record the
    lookups answer (g_syn), and the next list (a new Master League) made it from the pack face again"""
    pid = 97620
    ok("f57b: 97620 has no record of his own", rec_off(w, pid) is None)
    ok("f57b: the lookups answer his pack face", syn_data(D, pid) == P(pid))
    sk = 1 if (P(pid)[SKIN] & 7) != 1 else 2
    syn_skin(D, pid, sk)
    S1 = syn_data(D, pid)
    w.pass_()
    lines = drain(D)
    ok("f57b: Edit's look in that record: one line says it is kept (%s)" % lines,
       ["faces: player 97620 was changed in Edit (skin %d, the pack face's %d): his look is kept"
        % (sk, P(pid)[SKIN] & 7)] == [l for l in lines if "changed in Edit" in l])
    ok("f57b: ... the record still his", syn_data(D, pid) == S1)
    ok("f57b: ... the file has his hash, his pack face and the 56 bytes",
       file_rows(edits).get(pid) == (fnv(S1), pick[pid], S1))
    w.pass_()
    ok("f57b: the next pass: nothing said", not [l for l in drain(D) if "Edit" in l or "at once" in l])
    move_block(w)                                    # the new Master League: the list made again
    w.pass_()
    drain(D)
    ok("f57b: a new Master League (the list made again): his look, not the pack face", syn_data(D, pid) == S1)
    ok("f57b: ... the others past the table: the pack face",
       all(syn_data(D, p) == P(p) for p in (97621, 97650, 97699)))
    # a restart: the file read, the list made from it
    rows = file_rows(edits)
    D3, w3, nk = load(True, edits)
    ok("f57b: restart: every row of the file read (%d)" % nk, nk == len(rows) and pid in rows)
    w3.pass_()
    drain(D3)
    ok("f57b: restart: his look", syn_data(D3, pid) == S1)
    ok("f57b: restart: the others the pack face", all(syn_data(D3, p) == P(p) for p in (97621, 97650, 97699)))
    # changed back in Edit to the pack face: the file follows
    S2 = bytes(P(pid))
    ctypes.memmove(syn(D3, pid) + tp.APP_DATA, S2, tp.APP_LEN)
    w3.pass_()
    drain(D3)
    ok("f57b: set back to the pack face in Edit: kept as that", file_rows(edits)[pid] == (fnv(S2), pick[pid], S2))
    ctypes.memmove(syn(D3, pid) + tp.APP_DATA, S1, tp.APP_LEN)
    w3.pass_()
    drain(D3)
    ok("f57b: and again the changed one", file_rows(edits)[pid] == (fnv(S1), pick[pid], S1))
    # more than 64 at once: no hand at work -- made again (his kept look stays his)
    many = [p for p in range(97620, 97700)]
    for p in many:
        syn_skin(D3, p, 1 if (syn_data(D3, p)[SKIN] & 7) != 1 else 2)
    w3.pass_()
    lines = drain(D3)
    ok("f57b: %d changed at once: one line, not Edit (%s)" % (len(many), lines[:2]),
       any("%d new players' looks (past the table) changed at once -- not Edit" % len(many) in l for l in lines)
       and not [l for l in lines if "his look is kept" in l])
    ok("f57b: ... every one made again, his from the kept look",
       syn_data(D3, pid) == S1 and all(syn_data(D3, p) == P(p) for p in many if p != pid))
    # another world: his pack face is another -> the kept look is not his
    txt = open(edits, encoding="latin-1").read().splitlines()
    other = (pick[pid] + 1) % 200
    txt = [(" ".join([l.split()[0], l.split()[1], str(other), l.split()[3]]) if l.startswith("%d " % pid) else l)
           for l in txt]
    open(edits, "w", encoding="latin-1", newline="\n").write("\n".join(txt) + "\n")
    D4, w4, nk = load(True, edits)
    w4.pass_()
    drain(D4)
    ok("f57b: the file's look was over another pack face (another world): the pack face",
       syn_data(D4, pid) == P(pid))
    # an old file (id and hash only, as eb51326c wrote it): read, no look made from it
    open(edits, "w", encoding="latin-1", newline="\n").write("# old\n%d %016x\n" % (pid, fnv(S1)))
    D5, w5, nk = load(True, edits)
    w5.pass_()
    drain(D5)
    ok("f57b: an old file (no bytes): read (%d), the pack face" % nk, nk == 1 and syn_data(D5, pid) == P(pid))


def main():
    zig = tp.find_zig()
    if not zig:
        print("test_regen_edit_keep: SKIPPED (no zig)")
        return
    T = tempfile.mkdtemp(prefix="regenkeep-")
    dlls = []
    try:
        dll = os.path.join(T, "fl26regen.dll")
        r = subprocess.run([zig, "cc", "-shared", "-target", "x86_64-windows-gnu", "-O2", "-s", "-DFL26REGEN_TEST",
                            "-o", dll, tp.SRC, "-lkernel32"], capture_output=True, text=True)
        ok("fl26regen.dll builds (zig cc) %s" % r.stderr[-300:], r.returncode == 0 and os.path.exists(dll))
        packbytes = tp.pack(200, random.Random(57))
        pk = os.path.join(T, "pack.bin")
        open(pk, "wb").write(packbytes)

        def face_data(k):
            off = 8 + 512 + 4 + k * 60 + 4
            return packbytes[off:off + tp.APP_LEN]

        game = list(range(1, 2001))
        new = list(range(97500, 97700))
        own = [97565, 97568, 97580]

        def load(wrapped, edits):
            copy = os.path.join(T, "r%d.dll" % len(dlls))
            shutil.copy(dll, copy)
            D = ctypes.CDLL(copy)
            dlls.append(D)
            D.fl26_regen_log.argtypes = [ctypes.c_char_p, ctypes.c_int]
            D.fl26_regen_face_pick.argtypes = [ctypes.c_uint32, ctypes.c_uint]
            D.fl26_regen_edits_file.argtypes = [ctypes.c_char_p]
            nk = D.fl26_regen_edits_file(edits.encode("mbcs"))
            w = tp.World(D, pk, 4000, sorted(game[:1500] + own), game + new, [(new[0], new[-1], 0)], [], [],
                         wrapped=wrapped, seed=11)
            drain(D)
            return D, w, nk

        for wrapped in (True, False):
            tag = "wrapped" if wrapped else "not wrapped"
            edits = os.path.join(T, "edits-%s.txt" % ("w" if wrapped else "n"))
            D, w, nk = load(wrapped, edits)
            ok("%s: no edits file yet: none read" % tag, nk == 0)
            pick = {pid: D.fl26_regen_face_pick(pid, NATS[pid % 6]) for pid in new}
            P = lambda pid: face_data(pick[pid])
            w.pass_()
            drain(D)
            ok("%s: the first pass gives the pack faces" % tag, all(data(w, pid) == P(pid) for pid in own))
            ok("%s: ... and keeps nothing (no file)" % tag, not os.path.exists(edits))

            # Edit: Coda's skin
            skin = 1 if (P(97565)[SKIN] & 7) != 1 else 2
            set_skin(w, 97565, skin)
            E1 = data(w, 97565)
            w.pass_()
            lines = drain(D)
            ok("%s: Coda's skin changed in Edit stays (%s)" % (tag, lines), data(w, 97565) == E1)
            ok("%s: ... one line says so" % tag,
               ["faces: player 97565 was changed in Edit (skin %d, the pack face's %d): his look is kept"
                % (skin, P(97565)[SKIN] & 7)] == [l for l in lines if "changed in Edit" in l])
            ok("%s: ... no 'differed ... written again' line for him" % tag,
               not [l for l in lines if "differed from" in l])
            ok("%s: ... the file has his id and the record's hash" % tag, file_ids(edits) == {97565: fnv(E1)})
            ok("%s: ... the others keep the pack face" % tag, all(data(w, pid) == P(pid) for pid in own[1:]))
            w.pass_()
            ok("%s: the next pass: still his, nothing said" % tag,
               data(w, 97565) == E1 and not [l for l in drain(D) if "Edit" in l or "differed" in l])

            # changed again
            set_skin(w, 97565, 3 if skin != 3 else 4)
            E2 = data(w, 97565)
            w.pass_()
            drain(D)
            ok("%s: changed again in Edit: kept, the file has the new hash" % tag,
               data(w, 97565) == E2 and file_ids(edits) == {97565: fnv(E2)})

            # a load with the change (the edit data saved): kept
            move_block(w)
            w.pass_()
            drain(D)
            ok("%s: a load whose record is the changed one: kept" % tag, data(w, 97565) == E2)
            # a load without it (the edit data not saved): the record as the game had it -> the pack face
            D0 = w.game[1][(rec_off(w, 97565) - tp.TAB_DISP) + tp.APP_DATA:(rec_off(w, 97565) - tp.TAB_DISP) + tp.APP_DATA + tp.APP_LEN] \
                if wrapped else E1
            put(w, 97565, D0)
            move_block(w)
            w.pass_()
            drain(D)
            ok("%s: a load whose record is not the changed one: the pack face again" % tag, data(w, 97565) == P(97565))
            put(w, 97565, E2)
            w.pass_()
            drain(D)
            ok("%s: the changed record back (the edit data loaded): kept" % tag, data(w, 97565) == E2)

            # a restart: a new DLL reads the file
            del w
            D2, w2, nk = load(wrapped, edits)
            ok("%s: restart: the file read, one player (%d)" % (tag, nk), nk == 1)
            if wrapped:
                put(w2, 97565, E2)                  # the game loads his record from the edit data
            w2.pass_()
            drain(D2)
            if wrapped:
                ok("%s: restart: his record as Edit left it is kept" % tag, data(w2, 97565) == E2)
            ok("%s: restart: the others get the pack face" % tag, all(data(w2, pid) == P(pid) for pid in own[1:]))
            if not wrapped:
                put(w2, 97565, E2)                  # not wrapped the records are ours: Edit changes the pack face
                w2.pass_()
                drain(D2)
                ok("%s: restart: the record changed to the kept one: kept, nothing new in the file" % tag,
                   data(w2, 97565) == E2 and file_ids(edits) == {97565: fnv(E2)})

            if wrapped:
                # a player looked up past the table: Edit gives him a record of his own
                pid = 97600
                ok("wrapped: 97600 has no record of his own", rec_off(w2, pid) is None)
                d = bytearray(P(pid)); d[SKIN] = (d[SKIN] & ~7) | (1 if (P(pid)[SKIN] & 7) != 1 else 2)
                insert(w2, pid, bytes(d))
                w2.pass_()
                lines = drain(D2)
                ok("wrapped: a record of his own turned up, not the pack face: kept (%s)" % lines,
                   data(w2, pid) == bytes(d) and any("player 97600 was changed in Edit" in l for l in lines))
                insert(w2, 97601, P(97601))
                w2.pass_()
                ok("wrapped: one turned up that is the pack face: nothing said",
                   data(w2, 97601) == P(97601) and not [l for l in drain(D2) if "97601" in l])
                f57b(D2, w2, edits, P, pick, load)
            else:
                # more than 64 changed in one pass: not Edit -- every one gets the pack face back
                for pid in new:
                    if pid != 97565:
                        set_skin(w2, pid, 1 if (P(pid)[SKIN] & 7) != 1 else 2)
                w2.pass_()
                lines = drain(D2)
                ok("not wrapped: %d records changed at once: one line, not Edit (%s)" % (len(new) - 1, lines[:2]),
                   any("%d new players' records changed at once -- not Edit" % (len(new) - 1) in l for l in lines)
                   and not [l for l in lines if "his look is kept" in l])
                ok("not wrapped: ... every one has the pack face back, Coda's kept look too stays",
                   all(data(w2, pid) == P(pid) for pid in new if pid != 97565) and data(w2, 97565) == E2)
                ok("not wrapped: ... the file is as it was", file_ids(edits) == {97565: fnv(E2)})
    finally:
        del dlls[:]
        shutil.rmtree(T, ignore_errors=True)
    print("test_regen_edit_keep: ok (%d)" % N)


if __name__ == "__main__":
    main()
