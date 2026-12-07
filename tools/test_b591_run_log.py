r"""python tools/test_b591_run_log.py

B591/B597 (07.12.2026): a Build of the editable GigaPack took 19 minutes on our test PC and 110 on a
player's, and its log was on the window only, with no times -- gone when the window closed. Each
background run of the Build page now writes its lines with the time since it started to
%APPDATA%\FL26ModStudio\last-run.log (the run before as last-run.prev.log).

Offline: APPDATA a temporary folder, QT_QPA_PLATFORM=offscreen; the helpers alone, no window.
"""
import os, shutil, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
T = tempfile.mkdtemp(prefix="b591log-")
os.environ["APPDATA"] = T

from modstudio.pages import builder as PB
from modstudio import VERSION

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def main():
    try:
        path = PB.run_log_path()
        ok("the file is in Mod Studio's settings folder", path == os.path.join(T, "FL26ModStudio", "last-run.log"))
        t0 = time.monotonic() - 125
        f = PB.run_log_open("Building...")
        PB.run_log_write(f, t0, "building ...")
        PB.run_log_write(f, t0, "two\nlines")
        PB.run_log_close(f, t0)
        text = open(path, encoding="utf-8").read().splitlines()
        ok("first line: the version and what ran", ("Mod Studio %s  Building..." % VERSION) in text[0])
        ok("each line after its time (2:05)", text[1] == "  2:05  building ..." and text[2].endswith("two")
           and text[3].endswith("lines"))
        ok("the last line says it finished and how long", text[-1].strip().startswith("2:05  -- finished after 125 s"))

        f = PB.run_log_open("Switching on...")
        PB.run_log_close(f, time.monotonic(), "error: something")
        ok("the run before is kept as last-run.prev.log",
           "building ..." in open(path[:-4] + ".prev.log", encoding="utf-8").read())
        text = open(path, encoding="utf-8").read()
        ok("a run that stopped: its error and 'stopped'", "error: something" in text and "-- stopped after" in text)

        ok("no file (cannot be written): nothing breaks",
           PB.run_log_write(None, 0, "x") is None and PB.run_log_close(None, 0) is None)
        import modstudio.app as A
        blocker = os.path.join(T, "a file")
        open(blocker, "w").close()
        A.APPDIR = os.path.join(blocker, "FL26ModStudio")      # a folder under a file
        ok("a folder that cannot be made: None, the run goes on", PB.run_log_open("x") is None)
        print("1..%d" % N)
    finally:
        shutil.rmtree(T, ignore_errors=True)


if __name__ == "__main__":
    main()
