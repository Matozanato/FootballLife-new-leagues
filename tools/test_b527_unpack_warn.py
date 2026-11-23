"""python tools/test_b527_unpack_warn.py -- Unpack says when the game's kit archive is missing.

B527 (rin_10, 23.11.2026): his Unpack gave "7 kit textures" and no "the kits file" line, and Build
stopped in mkkits (min() of nothing). FL27's kit textures (2471) and its UniformParameter.bin are
all in Data\\dt34_g4.cpk; data_s26271.cpk holds 7. unpack_tables skipped a Data archive it could
not read without a word. Now it names the archive, and warns when fewer than KIT_TEXTURES_FEW
kit textures were found.

Checked here, on a made-up game folder with cpkread stubbed (no game needed):
  - an unreadable Data archive is named in the log ("cannot be read ... skipped");
  - 7 kit textures give the WARNING naming Data\\dt34_g4.cpk;
  - 2471 kit textures give no warning.
"""
import os, sys, tempfile, types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
fails = 0


def ok(cond, what):
    global fails
    print(("ok   " if cond else "FAIL ") + what)
    fails += not cond


def run(ntex, bad):
    """unpack a made-up FL27 folder whose season cpk lists ntex kit textures; bad = a Data cpk that
    cannot be read. Returns the log lines."""
    import leaguebuilder as lb
    game = tempfile.mkdtemp(prefix="b527_")
    out = os.path.join(game, "out")
    os.makedirs(os.path.join(game, "Data"))
    os.makedirs(os.path.join(game, "download"))
    for p in (("Data", "dt00_x64.cpk"), ("download", "data_s2627.cpk")) + ((("Data", "dt34_g4.cpk"),) if bad else ()):
        open(os.path.join(game, *p), "wb").close()

    def names(c):
        b = os.path.basename(c)
        if b == "dt34_g4.cpk":
            raise ValueError("not a CPK")
        if b == "data_s2627.cpk":
            return ["common/etc/pesdb/Team.bin"] + ["x/u%04dp%d.ftex" % (1000 + i // 4, i % 4) for i in range(ntex)]
        return ["common/etc/something.bin"]

    def extract(c, dest, what):
        if os.path.basename(c) == "data_s2627.cpk":
            d = os.path.join(dest, "common", "etc", "pesdb")
            os.makedirs(d, exist_ok=True)
            open(os.path.join(d, "Team.bin"), "wb").close()
            return 1
        return 0

    sys.modules["cpkread"] = types.SimpleNamespace(names=names, extract=extract)
    log = []
    lb.unpack_tables(game, out, log=log.append)
    return log


log = run(7, bad=True)
ok(any("dt34_g4.cpk" in l and "cannot be read" in l for l in log), "an unreadable Data archive is named")
ok(any(l.strip() == "7 kit textures" for l in log), "7 kit textures counted")
ok(any("WARNING" in l and "dt34_g4.cpk" in l for l in log), "7 kit textures: the warning names Data\\dt34_g4.cpk")

log = run(2471, bad=False)
ok(any(l.strip() == "2471 kit textures" for l in log), "2471 kit textures counted")
ok(not any("WARNING" in l or "cannot be read" in l for l in log), "a whole game: no warning")

print("all checks passed" if not fails else "%d check(s) FAILED" % fails)
sys.exit(1 if fails else 0)
