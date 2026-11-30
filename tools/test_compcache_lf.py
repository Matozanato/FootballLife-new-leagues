"""Loading speed-ups based on LoadingFix by BobZ96 (Megapack Brasil) in fl26compcache (0.5.0):
tools/native/test_compcache_lf.c maps FL_2027.exe at its own base, installs each part on that image
and, where a part replaces the game's code, runs the game's code and ours on the same made-up data
(no difference allowed); it also checks that each part refuses other bytes and writes nothing then.

    python tools/test_compcache_lf.py [FL_2027.exe ...]

The exe comes from the arguments, else FL27_EXE, else the test rig's copy (read only; the game is
not started). Needs zig (ZIG, PATH, or D:/dev/tools/zig-*/zig.exe); without an exe or zig the test
says so and is skipped.
"""
import glob, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
NATIVE = os.path.join(HERE, "native")
DEFAULT_EXE = "E:/FL/FL27/clean/Football Life 2027/FL_2027.exe"


def find_zig():
    z = os.environ.get("ZIG")
    if z and os.path.exists(z):
        return z
    z = shutil.which("zig")
    if z:
        return z
    found = sorted(glob.glob("D:/dev/tools/zig-*/zig.exe"))
    return found[-1] if found else None


exes = sys.argv[1:] or [os.environ.get("FL27_EXE") or DEFAULT_EXE]
exes = [e for e in exes if os.path.isfile(e)]
if not exes:
    print("SKIPPED: no FL_2027.exe (give its path, or set FL27_EXE)")
    sys.exit(0)
zig = find_zig()
if not zig:
    print("SKIPPED: no zig (set ZIG to zig.exe)")
    sys.exit(0)
out = os.path.join(tempfile.mkdtemp(), "test_compcache_lf.exe")
subprocess.run([zig, "cc", "-target", "x86_64-windows-gnu", "-O2", "-fno-sanitize=undefined", "-w",
                "-Wl,--image-base=0x7ff500000000",
                os.path.join(NATIVE, "test_compcache_lf.c"), "-o", out, "-lkernel32"], check=True, cwd=NATIVE)
for exe in exes:
    r = subprocess.run([out, exe], capture_output=True, text=True, timeout=900)
    sys.stdout.write(r.stdout)
    assert r.returncode == 0, "fl26compcache's LoadingFix parts differ from the game's code on %s" % exe
    assert ", 0 differences;" in r.stdout
print("ok")
