"""B546/B555: fl26swiss.c's orphans_day -- the empty second set of a national cup registered twice
in an old career taken off its day, nothing else -- built natively (tools/native/test_b555_orphans.c)
and run without the game.

    python tools/test_b555_orphans.py

Built by nativetest.py: zig on Windows, the system C compiler with tools/native/hosttest elsewhere;
without a compiler the test says so and is skipped.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nativetest


r = nativetest.run("test_b555_orphans.c")
assert r.returncode == 0, "the B555 day list checks failed"
assert "all passed" in r.stdout
print("ok")
