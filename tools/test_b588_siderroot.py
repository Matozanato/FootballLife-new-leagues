"""B588 (zeklock 06.12.2026, ticket 1579023920022167572): a world switched off on Content folders
("; cpk.root = ...", siderini.py) and put in the game again from My World got a second line, then a
third: siderroot.py took only "#" off. Now a line switched off with any mark is the world's own,
and a root listed more than once keeps one line.

python tools/test_b588_siderroot.py
"""
import os, sys, tempfile
from contextlib import redirect_stdout
from io import StringIO

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import siderroot

FAILS = []


def ok(what, cond):
    print(("ok   " if cond else "FAIL ") + what)
    if not cond:
        FAILS.append(what)


def run(text, want):
    with tempfile.TemporaryDirectory() as d:
        ini = os.path.join(d, "sider.ini")
        with open(ini, "w", encoding="utf-8") as f:
            f.write(text)
        old_ini, old_argv = siderroot.INI, sys.argv
        siderroot.INI, sys.argv = ini, ["siderroot", want]
        try:
            with redirect_stdout(StringIO()):
                rc = siderroot.main()
        finally:
            siderroot.INI, sys.argv = old_ini, old_argv
        with open(ini, encoding="utf-8") as f:
            return rc, f.read().splitlines()


def roots(lines, name):
    return [l for l in lines if "cpk.root" in l and l.rstrip('"').endswith(name)]


def on(lines, name):
    return [l for l in roots(lines, name) if not l.lstrip().startswith((";", "#"))]


HEAD = "[sider]\nlivecpk.enabled = 1\n"
MEGA = 'cpk.root = ".\\livecpk\\_FL26Megapack"'
ASIA = 'cpk.root = ".\\livecpk\\_FL26AsiaWorld"'
FACES = 'cpk.root = ".\\livecpk\\FL26 Regen Faces"'

# 1. Content folders switched the world off with "; ": put in again -> that line, no new one
rc, out = run(HEAD + FACES + "\n; " + MEGA + "\n" + ASIA + "\n", "_FL26Megapack")
ok("'; ' line switched back on, no second line", rc == 0 and len(roots(out, "_FL26Megapack")) == 1
   and len(on(out, "_FL26Megapack")) == 1)
ok("the other world goes off", len(on(out, "_FL26AsiaWorld")) == 0 and len(roots(out, "_FL26AsiaWorld")) == 1)
ok("a root not ours is left as it is", FACES in out)

# 2. ";OFF-ctl" and "# off for ... -- " marks (siderini.py) are the same root
for mark in (";OFF-ctl ", "# off for a test -- ", "#", ";"):
    rc, out = run(HEAD + mark + MEGA + "\n", "_FL26Megapack")
    ok("mark %r: one line, on" % mark, rc == 0 and len(roots(out, "_FL26Megapack")) == 1
       and len(on(out, "_FL26Megapack")) == 1)

# 3. zeklock's sider.ini: Megapack three times (two off, one on), AsiaWorld twice off
z = HEAD + "; " + MEGA + "\n; " + ASIA + "\n; " + ASIA + "\n; " + MEGA + "\n" + MEGA + "\n"
rc, out = run(z, "_FL26Megapack")
ok("three Megapack lines -> one, on (no 'lists more than once' stop)", rc == 0
   and len(roots(out, "_FL26Megapack")) == 1 and len(on(out, "_FL26Megapack")) == 1)
ok("two AsiaWorld lines -> one, off", len(roots(out, "_FL26AsiaWorld")) == 1 and not on(out, "_FL26AsiaWorld"))
ok("Megapack keeps its first place", out.index(on(out, "_FL26Megapack")[0]) < out.index(roots(out, "_FL26AsiaWorld")[0]))

# 4. switching to the other world and back: still one line each
rc, out = run(z, "_FL26AsiaWorld")
text = "\n".join(out) + "\n"
rc2, out2 = run(text, "_FL26Megapack")
ok("Asia then Megapack: one line each, Megapack on", rc == 0 and rc2 == 0
   and len(roots(out2, "_FL26Megapack")) == 1 and len(roots(out2, "_FL26AsiaWorld")) == 1
   and len(on(out2, "_FL26Megapack")) == 1 and not on(out2, "_FL26AsiaWorld"))

# 5. a world not listed at all still goes in above the first root (as before)
rc, out = run(HEAD + FACES + "\n", "_FL26New")
ok("new world inserted above the first root", rc == 0 and out.index(on(out, "_FL26New")[0]) < out.index(FACES))

# 6. a name that is a prefix of another is not mixed up (_FL26Reg3 / _FL26Reg39)
rc, out = run(HEAD + '; cpk.root = ".\\livecpk\\_FL26Reg39"\n', "_FL26Reg3")
ok("_FL26Reg3 is not _FL26Reg39", rc == 0 and len(on(out, "_FL26Reg3")) == 1 and not on(out, "_FL26Reg39"))

print("\n%d failed" % len(FAILS))
sys.exit(1 if FAILS else 0)
