"""peio310 (22.11.2026): FL27, Prijedlog C, a career's first season with a first-season list for
each league phase: the associations' direct places the list took no longer go to the qualifying
(their clubs -- Real Madrid, PSG, Bayern ... -- won it and put the list's clubs out). fl26swiss.c
built natively with the FL26_STATE_TEST harness (tools/native/test_first_list.c), run without the game.

    python tools/test_first_list_native.py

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
out = os.path.join(tempfile.mkdtemp(), "test_first_list.exe")
subprocess.run([zig, "cc", "-O2", "-fno-sanitize=undefined", "-w",
                os.path.join(NATIVE, "test_first_list.c"), "-o", out], check=True, cwd=NATIVE)
r = subprocess.run([out], capture_output=True, text=True, timeout=120)
sys.stdout.write(r.stdout)
assert r.returncode == 0, "the first-season list checks failed"
assert "all checks passed" in r.stdout
print("ok")
