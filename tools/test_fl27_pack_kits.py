"""fl27_pack_kits: which world club takes which pack club's kits, where they go, and map.txt.

    python tools/test_fl27_pack_kits.py
"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_pack_kits as P

KS = P.KIT_SERVER


def pack(name, clubs, kits, files=None):
    files = files or {}
    return P.Pack(name, clubs, kits, files.__getitem__, list(files))


def check_read_map():
    text = '# teams map\n100, "_FL26Megapack\\\\LigaPro\\\\Delfin SC"   # Delfin\n 7 ,Plain\\\\Path\n# 9, "off"\n\n'
    got = P.read_map(text)
    assert got == {100: "_FL26Megapack\\\\LigaPro\\\\Delfin SC", 7: "Plain\\\\Path"}, got
    print("read_map OK: quoted and plain paths, comments left out")


def check_plan():
    world = {100: ("Delfín SC", 149), 101: ("Barcelona SC", 149), 102: ("Atlético Ottawa", 38),
             103: ("Provincial (EL)", 149), 104: ("Nacional", 200), 105: ("Deportivo Cuenca", 149),
             106: ("Cartaginés", 52)}
    ofc = pack("OFCGigapack.zip",
               {100: ("Delfin Sporting Club", 149), 101: ("Barcelona SC", 236), 5000: ("Atletico Ottawa", 38),
                6000: ("Provincial", 149), 7000: ("Nacional", 200), 7001: ("Club Nacional", 200),
                8000: ("Deportivo Cuenca", 149)},
               {100: "M\\L\\Delfin", 101: "M\\S\\Barcelona", 5000: "M\\C\\Atlético Ottawa", 6000: "M\\L\\Provincial",
                7000: "M\\U\\Nacional", 7001: "M\\U\\Club Nacional", 8000: "M\\L\\Cuenca OFC"})
    giga = pack("GigaPack-1.0.zip", {8000: ("Deportivo Cuenca", 149), 9000: ("Cartaginés", 52)},
                {8000: "M\\L\\Cuenca Giga", 9000: "M\\F\\Cartagines"})
    got = P.plan(world, [ofc, giga])
    want = {100: (0, 100, "M\\L\\Delfin"), 102: (0, 5000, "M\\C\\Atlético Ottawa"),
            105: (0, 8000, "M\\L\\Cuenca OFC"), 106: (1, 9000, "M\\F\\Cartagines")}
    assert got == want, got
    print("plan OK: same id in the same country, one namesake; not another country's id, not "
          "Provincial for Provincial (EL), not two Nacionales; the first pack wins")


def check_dests():
    packs = [pack("OFCGigapack.zip", {}, {}), pack("GigaPack-1.0.zip", {}, {})]
    folders = {(0, "_FL26Megapack\\Canadian Premier League\\Atlético Ottawa"),
               (0, "_FL26Megapack\\Canadian Premier League\\Atletico Ottawa"),
               (0, "_FL26Megapack\\Liga\\Шахтёр"), (0, "_FL26Megapack\\Eliteserien\\Bodø/Glimt"),
               (1, "_FL26Megapack\\Liga FPD\\CS Cartaginés")}
    got = dests(folders, packs)
    assert got[(0, "_FL26Megapack\\Canadian Premier League\\Atletico Ottawa")] == \
        "_FL26Megapack\\Canadian Premier League\\Atletico Ottawa", got
    assert got[(0, "_FL26Megapack\\Canadian Premier League\\Atlético Ottawa")] == \
        "_FL26Megapack\\Canadian Premier League\\Atletico Ottawa 2", got
    assert got[(0, "_FL26Megapack\\Liga\\Шахтёр")] == "_FL26Megapack\\Liga\\club2", got
    assert got[(0, "_FL26Megapack\\Eliteserien\\Bodø/Glimt")] == "_FL26Megapack\\Eliteserien\\Bodo\\Glimt", got
    assert got[(1, "_FL26Megapack\\Liga FPD\\CS Cartaginés")] == "_FL26Megapack-GigaPack10\\Liga FPD\\CS Cartagines", got
    assert all(v.isascii() for v in got.values())
    print("dests OK: plain ASCII, one folder each (Atletico Ottawa 2), a non-Latin name, the second pack's prefix")


def dests(folders, packs):
    return P.dests(folders, packs)


def check_map():
    head = "# SP Football life\n# teams map\n100, \"Mine\\\\Delfin\"\n\n# end of map\n"
    once = P.merge_map(head, ['5, "A"   # a'])
    assert once.splitlines() == ["# SP Football life", "# teams map", '100, "Mine\\\\Delfin"', "",
                                 P.BEGIN, '5, "A"   # a', P.END, "# end of map"], once
    twice = P.merge_map(once, ['6, "B"', '7, "C"'])
    assert twice.count(P.BEGIN) == 1 and '5, "A"' not in twice and '7, "C"' in twice, twice
    assert twice.index(P.END) < twice.index("# end of map") and '100, "Mine' in twice
    assert P.merge_map("", ['1, "X"']).splitlines() == [P.BEGIN, '1, "X"', P.END]
    world = {100: ("Delfín SC", 149), 5: ("Emelec", 149)}
    ofc = pack("OFCGigapack.zip", {100: ("Delfin", 149), 5: ("Emelec", 149)}, {100: "M\\D", 5: "M\\E"})
    todo, own = P.pending(twice.replace('6, "B"', '5, "M\\\\E"'), world, [ofc])
    assert set(todo) == {5} and set(own) == {100}, (todo, own)
    print("merge_map and pending OK: the block goes before '# end of map' and is replaced, not added "
          "again; a club with its own line outside the block keeps it, the block's own lines do not count")


def check_copy():
    files = {KS + "M/L/Club/order.ini": b"p1\r\n", KS + "M/L/Club/p1/config.txt": b"KitFile=A\r\n",
             KS + "M/L/Club/p1/A.ftex": b"x" * 40, KS + "M/L/Club B/order.ini": b"other",
             KS + "M/L/Club/": b""}
    pk = pack("OFCGigapack.zip", {}, {1: "M\\L\\Club", 2: "M\\L\\Club B"}, files)
    assert sorted(pk.files("M\\L\\Club")) == sorted(n for n in files if "/Club/" in n and not n.endswith("/"))
    with tempfile.TemporaryDirectory() as tmp:
        to = Path(tmp) / "Club"
        assert P.copy_kits(pk, "M\\L\\Club", to) == (3, 0)
        assert (to / "p1" / "A.ftex").read_bytes() == b"x" * 40 and (to / "order.ini").read_bytes() == b"p1\r\n"
        assert P.copy_kits(pk, "M\\L\\Club", to) == (0, 3)
        assert not (Path(tmp) / "Club B").exists()
    print("copy_kits OK: one folder's files (not Club B's), and a second pass writes nothing")


if __name__ == "__main__":
    check_read_map()
    check_plan()
    check_dests()
    check_map()
    check_copy()
    print("OK")
