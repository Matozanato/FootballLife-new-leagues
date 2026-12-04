"""B579 (naiveoctopus 04.12.2026, GigaPack, Rangers; mato 04.12.: "klubovi u Europi bye"): a
single-match league cup's first round (27 August, LEAGUE_KO_DAYS 238) was on FL27's European
play-off day, the club played the cup and its European match was simulated. fl26swiss.c built
natively with the FL26_STATE_TEST harness (tools/native/test_b579_likecup.c) and run without the
game: for every FL27 season 2026..2060 a cup with more European places among its clubs than byes
has no round but the final on or next to a European day (2026: 6 October, 27 October, 10 November),
a cup with no more places than byes keeps the world file's days (the clubs in Europe take the byes
in the draw), FL26 as before.

    python tools/test_b579_likecup.py

Needs zig (ZIG, PATH, or D:/dev/tools/zig-*/zig.exe); without it the test says so and is skipped.
"""
import glob, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NATIVE = os.path.join(HERE, "native")


def find_zig():
    z = os.environ.get("ZIG")
    if z and os.path.exists(z):
        return z
    z = shutil.which("zig")
    if z:
        return z
    found = sorted(glob.glob("D:/dev/tools/zig-*/zig.exe"))
    return found[-1] if found else None


zig = find_zig()
if not zig:
    print("SKIPPED: no zig (set ZIG to zig.exe)")
    sys.exit(0)
tmp = tempfile.mkdtemp()
exe = os.path.join(tmp, "test_b579_likecup.exe")
subprocess.run([zig, "cc", "-O2", "-fno-sanitize=undefined", "-w", os.path.join(NATIVE, "test_b579_likecup.c"), "-o", exe],
               check=True, cwd=NATIVE)
r = subprocess.run([exe], capture_output=True, text=True, timeout=120)
sys.stdout.write("\n".join(l for l in r.stdout.splitlines() if not l.startswith("[")) + "\n")
shutil.rmtree(tmp, ignore_errors=True)
assert r.returncode == 0, "the B579 league cup days checks failed"
assert "all passed" in r.stdout
print("ok")
