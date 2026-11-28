"""B513 (FL Testovi, GigaPack 1.0, Become a Legend, Copa Chile, 22./23.11.2026): the winner of the
user's club's first-round tie never reached round 2, and in September the game simulated a tie with
an empty side (0x141333485). fl26swiss.c built natively with the FL26_STATE_TEST harness
(tools/native/test_b513_cupwinner.c) and run without the game: the rule ko_heal_played uses to put
such a winner through (the week after the last leg, the side its source names, the next tie not
played nor past, a sibling already through), on the slots and records of the tester's save.

    python tools/test_b513_cupwinner.py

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
exe = os.path.join(tmp, "test_b513_cupwinner.exe")
subprocess.run([zig, "cc", "-O2", "-fno-sanitize=undefined", "-w", os.path.join(NATIVE, "test_b513_cupwinner.c"),
                "-o", exe], check=True, cwd=NATIVE)
r = subprocess.run([exe], capture_output=True, text=True, timeout=120)
sys.stdout.write(r.stdout)
shutil.rmtree(tmp, ignore_errors=True)
sys.exit(r.returncode)
