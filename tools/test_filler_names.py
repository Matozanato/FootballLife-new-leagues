"""python test_filler_names.py -- a filler player gets a real-looking name at Build, one that fits
his nationality, the same one for the same id, and never a name another player of the world has.

The tables are built here from empty 312-byte records and a made-up Country.bin, so the test
needs no game files.
"""
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import checktwins as T
import fillernames as F
import lbplayers as P
import pesdb
import playeredit as E

PLACEHOLDER = re.compile(r"^FL P\d+$")
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def rec(pid, name, nat=0, pos="CMF", age=25, cm=180):
    """one Player.bin record: an id, its four name slots and the fields checktwins looks at"""
    r = bytearray(E.P_REC)
    r[E.P_ID:E.P_ID + 4] = int(pid).to_bytes(4, "little")
    if name:
        r[E.P_NAME:E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(name)
    E.setf(r, "Nationality", nat)
    E.setf(r, "Registered Position", E.POSITIONS.index(pos))
    E.setf(r, "Age", age)
    E.setf(r, "Height (cm)", cm)
    return r


def table(records):
    return bytearray(b"".join(bytes(r) for r in records))


def record_of(players, pid):
    for o in range(0, len(players), E.P_REC):
        if E.u32(players, o + E.P_ID) == pid:
            return bytes(players[o:o + E.P_REC])
    raise AssertionError("no player %d" % pid)


def name_of(players, pid):
    return E.cstr(record_of(players, pid)[E.P_NAME:E.P_NAME + E.P_NAME_LEN])


def slots_of(players, pid):
    r = record_of(players, pid)
    return [E.cstr(r[E.P_NAME + k * E.P_NAME_LEN:E.P_NAME + (k + 1) * E.P_NAME_LEN])
            for k in range(E.P_NAME_SLOTS)]


def run(players, ids, regions=None):
    lines = []
    got = P.name_fillers(bytearray(players), ids, regions or {}, lines.append)
    return got, lines


def counts(line):
    m = re.match(r"filler names: (\d+) given, (\d+) moved on a clash, 0 duplicates$", line)
    assert m, line
    return int(m.group(1)), int(m.group(2))


COUNTRY_REC = 1420
COUNTRY_EN = 288


def country_bin(pairs):
    """a made-up Country.bin: (flag id, English name) pairs, as mkflags reads them"""
    raw = bytearray()
    for fid, en in pairs:
        r = bytearray(COUNTRY_REC)
        r[0:4] = (fid << 10).to_bytes(4, "little")
        b = en.encode("utf-8")[:69]
        r[COUNTRY_EN:COUNTRY_EN + len(b)] = b
        raw += r
    return bytes(raw)


def countries_dir(root, pairs):
    d = os.path.join(root, "tables")
    os.makedirs(d, exist_ok=True)
    with open(os.path.join(d, "Country.bin"), "wb") as f:
        f.write(pesdb.wesys_pack(country_bin(pairs)))
    return d


def test_pools():
    for region in F.REGIONS:
        pool = F.POOLS[region]
        keys = {F.key(n) for n in pool}
        ok("%s: %d distinct full names (at least 1000)" % (region, len(pool)), len(pool) >= 1000)
        ok("%s: no two names compare equal" % region, len(keys) == len(pool))
        bad = [n for n in pool if len(pesdb.game_text(n)) > 30
               or not all(pesdb.font_has(c) for c in pesdb.game_text(n)) or F.key(n) in F.FAMOUS]
        ok("%s: every name is drawable, at most 30 characters and no famous footballer" % region, not bad)
    ok("every region has a first candidate", all(F.name_for(12345, r) in F.POOLS[r] for r in F.REGIONS))


def test_country_regions(tmp):
    d = countries_dir(tmp, [(1, "Japan"), (2, "Brazil"), (3, "Croatia"), (4, "Atlantis"),
                            (5, "Nigeria"), (6, "Germany"), (7, "South Korea")])
    got = F.country_regions(d)
    ok("Country.bin id -> region", got.get(1) == "japanese" and got.get(2) == "portuguese"
       and got.get(3) == "exyu" and got.get(5) == "westafrican" and got.get(6) == "german")
    ok("a country no table names: the world pool", got.get(4) == "world")
    ok("a country named another way still finds its region", got.get(7) == "korean")
    ok("no Country.bin: no map, so every filler falls back to the world pool",
       F.country_regions(os.path.join(tmp, "nothing")) == {})


def test_deterministic_and_regions():
    jp = table([rec(1001, "FL P01001", nat=1)])
    a, _ = run(jp, [1001], {1: "japanese"})
    b, _ = run(jp, [1001], {1: "japanese"})
    ok("same id, same nationality: the same name on two builds",
       name_of(a, 1001) == name_of(b, 1001) == F.name_for(1001, "japanese"))
    ok("a Japanese filler gets a Japanese name", name_of(a, 1001) in F.POOLS["japanese"])
    unknown = table([rec(1002, "", nat=499)])
    u, _ = run(unknown, [1002], {1: "japanese"})
    ok("an unknown country code gets a name from the world pool", name_of(u, 1002) in F.POOLS["world"])


def test_clash_moves_only_the_filler():
    pid, taken = 5000, F.name_for(5000, "exyu")
    players = table([rec(1, taken, nat=3), rec(2, "Drugi Igrac", nat=3), rec(pid, "FL P05000", nat=3)])
    real = record_of(players, 1)
    got, lines = run(players, [pid], {3: "exyu"})
    ok("a filler whose name a real player has is moved", F.key(name_of(got, pid)) != F.key(taken))
    ok("the real player's record is byte-identical", record_of(got, 1) == real)
    ok("the log says one name given, one moved", counts(lines[-1]) == (1, 1))


def test_ids_not_names():
    players = table([rec(1, "Test Person"), rec(800, "Test Person"), rec(801, "Marco Polo"),
                     rec(2, "FL P00001")])
    got, lines = run(players, [800, 801])
    ok("a filler with an ordinary name is still a filler and is moved off a clash",
       name_of(got, 800) != "Test Person")
    ok("a filler already named well is left alone", name_of(got, 801) == "Marco Polo")
    ok("a player called FL P00001 who is not in the id list is somebody else and stays",
       name_of(got, 2) == "FL P00001")
    ok("the log counts only the moved filler", counts(lines[-1]) == (1, 1))


def test_old_placeholder_is_renamed():
    players = table([rec(7, "FL P00012")])
    got, _ = run(players, [7])
    ok("an old world's FL P00012 filler is renamed", not PLACEHOLDER.match(name_of(got, 7))
       and not F.is_placeholder(name_of(got, 7)))


def test_name_slots():
    got, _ = run(table([rec(900, "FL P00900")]), [900])
    name = name_of(got, 900)
    shirt = name.split(" ", 1)[1].upper() if " " in name else name.upper()
    ok("the four slots are full name, shirt name, shirt name, full name",
       slots_of(got, 900) == [name, shirt, shirt, name])


def test_no_duplicates_at_scale():
    pids = list(range(100000, 105000))
    reals = [(i + 1, "Real Player %04d" % i) for i in range(3000)]
    rows = [rec(pid, name, nat=(i % 4) + 1) for i, (pid, name) in enumerate(reals)]
    rows += [rec(pid, "FL P%05d" % (n + 1), nat=(n % 4) + 1) for n, pid in enumerate(pids)]
    got, lines = run(table(rows), pids, {1: "japanese", 2: "portuguese", 3: "exyu", 4: "world"})
    real_keys = {F.key(name) for _pid, name in reals}
    filler_keys = [F.key(name_of(got, pid)) for pid in pids]
    all_keys = real_keys | set(filler_keys)
    ok("5000 fillers with 3000 real players: no two fillers share a name", len(set(filler_keys)) == len(pids))
    ok("5000 fillers with 3000 real players: no filler still has a real player's name",
       not (set(filler_keys) & real_keys))
    ok("5000 fillers with 3000 real players: every player's name is distinct", len(all_keys) == len(reals) + len(pids))
    ok("the log ends with 0 duplicates and names every given filler",
       lines[-1].endswith(", 0 duplicates") and counts(lines[-1])[0] == len(pids))


def write_table(dbdir, players, assigns=(), teams=()):
    os.makedirs(dbdir, exist_ok=True)
    with open(os.path.join(dbdir, "Player.bin"), "wb") as f:
        f.write(pesdb.wesys_pack(b"".join(bytes(r) for r in players)))
    a = bytearray()
    for eid, (pid, tid) in enumerate(assigns):
        r = bytearray(E.A_REC)
        for off, v in ((E.A_EID, eid), (E.A_PID, pid), (E.A_TID, tid)):
            r[off:off + 4] = v.to_bytes(4, "little")
        a += r
    with open(os.path.join(dbdir, "PlayerAssignment.bin"), "wb") as f:
        f.write(pesdb.wesys_pack(bytes(a)))
    t = bytearray()
    for tid, tname in teams:
        r = bytearray(E.T_REC)
        r[E.T_ID:E.T_ID + 4] = tid.to_bytes(4, "little")
        r[E.T_NAME:E.T_NAME + len(tname)] = tname.encode("utf-8")
        t += r
    with open(os.path.join(dbdir, "Team.bin"), "wb") as f:
        f.write(pesdb.wesys_pack(bytes(t)))


def test_checktwins_reads_the_id_list(tmp):
    root = os.path.join(tmp, "twins")
    game = os.path.join(root, "game")
    world = os.path.join(root, "world")
    one = rec(1, "Ivan Horvat", nat=3, age=28, cm=185)
    filler = rec(200001, "Ivan Horvat", nat=3, age=28, cm=185)
    write_table(os.path.join(game, "common", "etc", "pesdb"), [one], teams=[(100, "Game FC")])
    write_table(os.path.join(world, "common", "etc", "pesdb"), [one, filler],
                assigns=[(200001, 200)], teams=[(100, "Game FC"), (200, "New FC")])
    with open(os.path.join(world, "leaguebuilder-plan.json"), "w", encoding="utf-8") as f:
        f.write("{}")
    with open(os.path.join(world, "fl26playerids.json"), "w", encoding="utf-8") as f:
        f.write('{"fillers": [200001]}')
    passed, fails = T.check(world, game, out=lambda *_a: None)
    ok("checktwins skips the filler named in fl26playerids.json, not by his name", passed and not fails)
    os.remove(os.path.join(world, "fl26playerids.json"))
    passed, fails = T.check(world, game, out=lambda *_a: None)
    ok("an old world with no id list finds the same filler by the name it keeps (a note of the pair)",
       not passed and (1, 200001) in {(p, a) for p, a in fails})


def main():
    tmp = tempfile.mkdtemp(prefix="fillernames_")
    try:
        test_pools()
        test_country_regions(tmp)
        test_deterministic_and_regions()
        test_clash_moves_only_the_filler()
        test_ids_not_names()
        test_old_placeholder_is_renamed()
        test_name_slots()
        test_no_duplicates_at_scale()
        test_checktwins_reads_the_id_list(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("all %d checks passed" % N)


if __name__ == "__main__":
    main()
