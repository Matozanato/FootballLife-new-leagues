"""The world lists of fl26swiss.c past 512 entries: lower divisions, group sets, cup draws, cup days
and July starts (tools/native/test_world_limits.c, run without the game).

    python tools/test_world_limits.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nativetest

r = nativetest.run("test_world_limits.c")
assert r.returncode == 0 and "all checks passed" in r.stdout, "the world list checks failed"
print("ok")
