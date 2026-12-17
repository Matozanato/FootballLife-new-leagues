"""fl26chain's final tables: a split's total from its groups, and a league's places from the season
table when the pass has no INPUT standings. Runs tools/native/test_chain_splittable.c on a fake image.

    python tools/test_chain_splittable.py

Needs zig (ZIG or PATH); without it the test says so and is skipped.
"""
import os
import shutil
import subprocess
import sys
import tempfile

NATIVE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "native")

zig = os.environ.get("ZIG") or shutil.which("zig")
if not zig:
    print("SKIPPED: no zig (set ZIG to zig.exe)")
    sys.exit(0)
with tempfile.TemporaryDirectory() as tmp:
    out = os.path.join(tmp, "test_chain_splittable.exe")
    subprocess.run([zig, "cc", "-O2", "-fno-sanitize=undefined", "-w",
                    os.path.join(NATIVE, "test_chain_splittable.c"), "-o", out], check=True, cwd=NATIVE)
    result = subprocess.run([out], capture_output=True, text=True, timeout=120)
sys.stdout.write(result.stdout)
sys.exit(result.returncode)
