r"""python tools/test_mac_kits.py [--tools <tools folder>] [--stadiums] [-v]

29.11.2026 (cicciopoli, ticket 1576652369628897411): Mod Studio 0.4.1 run from source on a Mac, FL 2027
in CrossOver, GigaPack 1.0 imported, made editable, leagues added, Build and install -- every club
with a real Kit Server kit wore the kit Build lends, the drawn ones were right. His Build log:
"kits of Bangladesh Premier League/0: no folder source/d010/Abahani Limited Dhaka, skipped" for
all 600 real kits, "kits: 1396 kit folder(s) of _FL26Megapack that no map line names any more taken
out", every scoreboard "no folder ..., skipped", and all 4056 made kits drawn again.

The map lines hold Windows paths (<world>\<league>\<club>), and lbservers joined them to the
library's folder as they are: on a system whose separator is "/" that is one file name with
backslashes in it, never there. So every real kit was skipped, its line went, and the Build's prune
took out its folder (Leicester City was there before the Build and gone after it). Now a line's
folder goes through lbservers.disk_path(), which takes the system's separator.

Offline, on this PC: lbservers runs with a Mac's os.path (posixpath, "/") in which a path with a
backslash names nothing, as on the Mac's disk; the world is the one test_editable_build_kits
installs (content\kits, real kits as a zip brings them, the install's lines), plus a scoreboard.
Stadium Server too (lbstadiums.write: "no folder Serbia\Gradski Stadion Novi Pazar ..., skipped" in his
log). --tools: the lbservers/lbstadiums to test (default: next to this file); --stadiums: those alone.
"""
import os, posixpath, shutil, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = sys.argv[sys.argv.index("--tools") + 1] if "--tools" in sys.argv else HERE
sys.path.insert(0, HERE)
sys.path.insert(0, TOOLS)
import lbservers as S
import lbstadiums as ST
import test_editable_build_kits as E

N = 0
W = E.W


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def mac_path():
    """posixpath on this disk: "/" between folders, and a backslash is part of a name (no such
    file here: the Mac's disk has none either, unless one is made with that name)"""
    p = types.SimpleNamespace(**{k: getattr(posixpath, k) for k in dir(posixpath) if not k.startswith("__")})
    for f in ("isdir", "isfile", "exists", "lexists", "getsize", "getmtime"):
        real = getattr(os.path, f)
        if f in ("getsize", "getmtime"):
            def g(x, real=real):
                if "\\" in str(x):
                    raise FileNotFoundError(x)
                return real(x)
        else:
            def g(x, real=real):
                return "\\" not in str(x) and real(x)
        setattr(p, f, g)
    p.normcase = lambda x: x
    return p


class Mac:
    """lbservers and lbstadiums as on a Mac: their os with posix paths, their library names with "/" """
    NAMES = ("KITS", "SPFL_KITS", "BOARDS", "SPFL_BOARDS", "WORLD_BACKUPS")
    ST_NAMES = ("FOLDER", "OWN")

    def __enter__(self):
        self.os, self.names, self.other = S.os, {n: getattr(S, n) for n in self.NAMES if hasattr(S, n)}, S.OTHER_LIBS
        fake = types.SimpleNamespace(**{k: getattr(os, k) for k in dir(os) if not k.startswith("__")})
        fake.path, fake.sep = mac_path(), "/"
        S.os = fake
        self.st_os, self.st_names = ST.os, {n: getattr(ST, n) for n in self.ST_NAMES}
        ST.os = fake
        for n, v in self.st_names.items():
            setattr(ST, n, v.replace("\\", "/"))
        for n, v in self.names.items():
            setattr(S, n, v.replace("\\", "/"))
        S.OTHER_LIBS = {k: tuple(x.replace("\\", "/") for x in v) for k, v in self.other.items()}
        return self

    def __exit__(self, *_):
        S.os = self.os
        for n, v in self.names.items():
            setattr(S, n, v)
        S.OTHER_LIBS = self.other
        ST.os = self.st_os
        for n, v in self.st_names.items():
            setattr(ST, n, v)


def slashed(p):
    return p.replace("\\", "/")


def stadiums(tmp):
    """the same for Stadium Server (lbstadiums.write): his log had "home stadium of club 71928
    (NB III Délnyugat/11): no folder Serbia\\Gradski Stadion Novi Pazar in the stadium-server
    library, skipped". A stadium where the line says, and one its pack moved to another region"""
    sd = os.path.join(tmp, "SiderAddons")
    lib = os.path.join(sd, ST.FOLDER)
    for rel, slot in (("Serbia\\Gradski Stadion Novi Pazar", "042"), ("Europe\\Moved Arena", "117")):
        E.put(os.path.join(lib, *rel.split("\\"), "common", "render", "thumbnail", "stadium", "st%s.dds" % slot), "x")
    E.put(os.path.join(lib, ST.FILE), "1, 009, Mine, Mine\\Own\n")
    pl = {"world": W, "leagues": [{"name": "NB III", "teams": [71928, 71929], "club_names": ["A", "B"]}],
          "players": {"NB III/0": {"stadium": {"folder": "Serbia\\Gradski Stadion Novi Pazar", "name": "Gradski", "slot": "042"}},
                      "NB III/1": {"stadium": {"folder": "Old Region\\Moved Arena", "name": "Moved", "slot": "117"}}}}
    said = []
    with Mac():
        n = ST.write(pl, slashed(sd), log=lambda t: said.append(str(t)))
    text = E.read(os.path.join(lib, ST.FILE))
    if "-v" in sys.argv:
        print("".join("  # %s\n" % l for l in said), end="")
    ok("a Mac, stadiums: none skipped", not [l for l in said if "skipped" in l])
    ok("a Mac, stadiums: the line's folder, its slot from the folder",
       "71928, 042, Gradski, Serbia\\Gradski Stadion Novi Pazar" in text)
    ok("a Mac, stadiums: one moved to another region is found by its own name",
       n == 2 and "71929, 117, Moved, Europe\\Moved Arena" in text)
    ok("a Mac, stadiums: your own line stays", text.startswith("1, 009, Mine, Mine\\Own"))


def main():
    E.ok = ok                                     # one count for its checks and these
    tmp = tempfile.mkdtemp(prefix="fl26_mackits_")
    os.environ["APPDATA"] = os.path.join(tmp, "appdata")
    try:
        if "--stadiums" in sys.argv:              # the stadiums alone (a repro on an older lbstadiums)
            stadiums(os.path.join(tmp, "st"))
            return
        if hasattr(S, "disk_path"):
            with Mac():
                ok("disk_path(): a map line's folder takes a Mac's separator",
                   S.disk_path("/Users/x/SiderAddons/content/kits", W + "\\EFL League One\\Leicester City")
                   == "/Users/x/SiderAddons/content/kits/%s/EFL League One/Leicester City" % W)
            ok("disk_path(): on Windows as os.path.join", S.disk_path("C:\\g", "a\\b", "c") == os.path.join("C:\\g", "a\\b", "c"))
        g, sd, lib, root, pl = E.installed(os.path.join(tmp, "a"))
        # a scoreboard of the zip: its source on the PC that built it, its copy under <world>
        lg = pl["leagues"][0]
        lg["scoreboard"] = "source/d003/ENG"
        blib = S.libs(sd)[1]
        board = os.path.join(sd, blib, W, S.safe(lg["name"]))
        E.put(os.path.join(board, "scoreboard.png"), "board")
        E.put(os.path.join(sd, blib, "map_competitions.txt"),
              '%d, %s\\%s   %s %s\n' % (lg["rid"], W, S.safe(lg["name"]), S.TAG, lg["name"]))
        said = []
        with Mac():
            S.write(pl, slashed(sd), log=lambda t: said.append(str(t)), root=slashed(root))           # Install's Switch on
        ok("a Mac, Switch on: no real kit skipped", not [l for l in said if "kits of" in l and "skipped" in l])
        E.check_all_real(lib, pl, "a Mac, Switch on")
        new = E.with_league(pl)
        for t in (71900, 71901):                  # the added league's crests, as its Build draws them
            E.put(os.path.join(root, "common", "render", "symbol", "flag", "e_%06d_r_ll.png" % t))
        said = []
        with Mac():
            S.write(new, slashed(sd), log=lambda t: said.append(str(t)), root=slashed(root), redraw=True)   # Build's
        if "-v" in sys.argv:
            print("".join("  # %s\n" % l for l in said), end="")
        ok("a Mac, Build: no real kit skipped", not [l for l in said if "kits of" in l and "skipped" in l])
        E.check_all_real(lib, new, "a Mac, Build")
        ok("a Mac, Build: nothing taken out by the prune", not [l for l in said if "taken out" in l])
        ok("a Mac, Build: the scoreboard keeps its line and folder",
           not [l for l in said if "scoreboards of" in l and "skipped" in l] and os.path.isdir(board)
           and "%s\\%s" % (W, S.safe(lg["name"])) in E.read(os.path.join(sd, blib, "map_competitions.txt")))
        ok("a Mac, Build: no folder with a backslash in its name in the library",
           not [n for n in os.listdir(lib) if "\\" in n] and not [d for d, _s, _f in os.walk(lib) if "\\" in os.path.basename(d)])
        # B563: a kit line of your own ("Pack\Club") is found on a Mac too, or ours is made over it
        E.put(os.path.join(lib, "Own Pack", "Some Club", "kitmaker.txt"), "x")
        with open(os.path.join(lib, "map.txt"), "a", encoding="utf-8") as f:
            f.write('\n71999, "Own Pack\\Some Club"\n')
        with Mac():
            ok("a Mac: a kit line of your own counts (_yours)",
               71999 in S._yours(slashed(sd), S.libs(slashed(sd))[0]))
        # (the drawing itself is not run here: the kit maker reads its own pictures by this PC's
        # Windows paths, which the Mac's os.path above says are not there)
        stadiums(os.path.join(tmp, "st"))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d cases passed" % N)


if __name__ == "__main__":
    main()
