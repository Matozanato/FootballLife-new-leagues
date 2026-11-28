"""python tools/test_remove_background.py

26.11.2026, Champion (#support, FL27 + GigaPack, 0.4.0): Install > In the game now > GigaPack >
Remove "keeps freezing": Remove ran in the window's own thread, with no word of progress, over some
200 000 files (and a world made editable is copied to Restore points first). Windows said "Not
responding" for minutes; he took it for hung. mato: "Ovo isto popraviti".

Now Remove runs in a worker (run_job, as Install does): the window stays live, the status line
counts the time and the files ("Removing X 0:12 · 4000 / 5000 files"), sider.ini is saved in the
worker, and a Remove that stops says so and that pressing Remove again takes out the rest.

Checked, without a game (a fake Sider folder in a temp folder, QT offscreen):
  - installer.uninstall(progress=): (0, N) first, every 2000 files, (N, N) at the end; the files
    are gone; without progress= it works as before;
  - Install.uninstall: returns before the files are gone, I.uninstall runs in another thread,
    the window's event loop keeps turning while it works, then: the files gone, the record gone,
    "is removed" said, sider.ini saved by the worker (save_ini saved=True), busy back to 0, the
    progress lines counted the files; the clock stopped;
  - the Remove button is off while it works, and a second Remove meanwhile does nothing;
  - a Remove that stops: busy back to 0, an error box "Removing stopped:" with "Press Remove again".
"""
import os, shutil, sys, tempfile, threading, time
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
qa = QApplication.instance() or QApplication(sys.argv)

from modstudio import installer as I
from modstudio.siderini import SiderIni
from modstudio.pages import install as PI

FILES = 5000


class Game:
    def __init__(self, folder):
        self.folder = folder
        self.sider_dir = os.path.join(folder, "SiderAddons")
        self.livecpk_dir = os.path.join(self.sider_dir, "livecpk")
        self.modules_dir = os.path.join(self.sider_dir, "modules")
        self.content_dir = os.path.join(self.sider_dir, "content")
        self.ini_path = os.path.join(self.sider_dir, "sider.ini")

    def ok(self):
        return True


def a_mod(tmp, name):
    """a game with sider.ini and a mod of FILES files installed; (game, ini, rec, its folder)"""
    g = Game(os.path.join(tmp, name))
    os.makedirs(g.modules_dir)
    with open(g.ini_path, "w", encoding="utf-8") as f:
        f.write("[sider]\ncpk.root = .\\livecpk\\Something\n")
    src = os.path.join(tmp, name + "_src", "SiderAddons", "content", "Pack")
    for i in range(FILES):
        d = os.path.join(src, "f%02d" % (i % 50))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "x%05d.bin" % i), "wb") as f:
            f.write(b"x")
    ini = SiderIni.load(g.ini_path)
    parts = I.detect(os.path.join(tmp, name + "_src"))
    rec = I.Installer(g, ini, "Pack.zip", replace_lines=True).run(parts)
    ini.save()
    return g, ini, rec, os.path.join(g.content_dir, "Pack")


def count(d):
    return sum(len(fs) for _r, _d, fs in os.walk(d))


def settle(until, secs=60.0):
    end = time.time() + secs
    turns = 0
    while time.time() < end and not until():
        qa.processEvents()
        turns += 1
        time.sleep(0.005)
    return turns


tmp = tempfile.mkdtemp(prefix="fl26-rmbg-")
try:
    # 1. installer.uninstall with progress=
    g, ini, rec, there = a_mod(tmp, "a")
    ok("the mod is in: %d files" % count(there), count(there) == FILES and len(rec["created"]) >= FILES)
    seen = []
    notes = I.uninstall(g, ini, rec, progress=lambda d, n: seen.append((d, n)))
    total = len(rec["created"]) + len(rec.get("replaced", []))
    ok("progress: (0, N) first, (N, N) last (%s ... %s)" % (seen[:1], seen[-1:]),
       seen[0] == (0, total) and seen[-1] == (total, total))
    ok("progress: now and then, every 2000 files (%s)" % seen,
       [d for d, _n in seen[1:-1]] == list(range(2000, len(rec["created"]), 2000)))
    ok("the files are gone, no notes (%s)" % notes[:2], not notes and count(there) == 0)
    g2, ini2, rec2, there2 = a_mod(tmp, "b")
    ok("without progress= as before", I.uninstall(g2, ini2, rec2) == [] and count(there2) == 0)

    # 2. the Install page's Remove: in a worker
    g, ini, rec, there = a_mod(tmp, "c")
    calls = SimpleNamespace(busy=[], saved=[], said=[], errors=[], infos=[], steps=[], stopped=0,
                            thread=None, refreshed=0, emitted=0)

    class Clock:
        def step(self, s):
            calls.steps.append(s)

        def stop(self):
            calls.stopped += 1

    app = SimpleNamespace(
        game=g, ini=lambda: ini,
        busy=lambda on, text=None: calls.busy.append((on, text)),
        save_ini=lambda ini_, reason, saved=False, running=None: calls.saved.append((reason, saved)),
        bus=SimpleNamespace(content_changed=SimpleNamespace(emit=lambda: setattr(calls, "emitted", calls.emitted + 1))),
        project=SimpleNamespace(recipe={}))
    item = SimpleNamespace(data=lambda col, role: 0)
    fake = SimpleNamespace(app=app, done=SimpleNamespace(currentItem=lambda: item), _done_rows=[rec],
                           ticking=lambda what: (calls.steps.append(what), Clock())[1],
                           what=SimpleNamespace(setText=lambda t: None),
                           say=lambda t, lv="": calls.said.append((lv, t)),
                           refresh=lambda: setattr(calls, "refreshed", calls.refreshed + 1),
                           rm_btn=SimpleNamespace(setEnabled=lambda on: btn_states.append(on)))
    btn_states = []
    real = (PI.ask, PI.can_write, PI.info, PI.error, I.uninstall, PI.warm_modules_state)
    PI.ask = lambda *a, **k: True
    PI.can_write = lambda *a, **k: True
    PI.info = lambda parent, title, text: calls.infos.append(text)
    PI.error = lambda parent, title, text: calls.errors.append(text)
    PI.warm_modules_state = lambda game: None

    def watched(*a, **k):
        calls.thread = threading.current_thread()
        time.sleep(0.3)                       # a slow disk: the window must turn meanwhile
        return real[4](*a, **k)
    I.uninstall = watched
    try:
        t0 = time.time()
        PI.Install.uninstall(fake)
        back = time.time() - t0
        ok("Remove returns at once (%.2f s), the files still there" % back, back < 0.25 and count(there) == FILES)
        ok("busy on with 'Removing Pack.zip'", calls.busy[:1] == [(True, "Removing Pack.zip")])
        turns = settle(lambda: calls.stopped)
        ok("the window's loop kept turning while it worked (%d turns)" % turns, turns > 20)
        ok("I.uninstall ran in another thread (%s)" % calls.thread,
           calls.thread is not None and calls.thread is not threading.main_thread())
        ok("the files are gone", count(there) == 0)
        ok("sider.ini saved by the worker, then told (%s)" % calls.saved,
           calls.saved == [("removed Pack.zip", True)])
        ok("busy back to 0 (%s)" % calls.busy, [on for on, _t in calls.busy] == [True, False])
        ok("'Pack.zip is removed.' said (%s)" % calls.said[-1:],
           calls.said[-1:] == [("ok", "Pack.zip is removed.")] and not calls.errors)
        files = [s for s in calls.steps if s.endswith(" files")]
        ok("the status line counted the files (%s ... %s)" % (files[:1], files[-1:]),
           files and files[0].startswith("0 / ") and files[-1] == "%d / %d files" % (
               len(rec["created"]) + len(rec.get("replaced", [])), len(rec["created"]) + len(rec.get("replaced", []))))
        ok("the page refreshed and content_changed told", calls.refreshed >= 1 and calls.emitted == 1)
        ok("the Remove button is off while it works, on again after (%s)" % btn_states,
           btn_states == [False, True] and not fake._removing)
        fake._removing = True
        n_busy = len(calls.busy)
        PI.Install.uninstall(fake)
        ok("a second Remove while one runs does nothing", len(calls.busy) == n_busy)
        fake._removing = False

        # 3. a Remove that stops
        calls.busy[:], calls.errors[:], calls.stopped = [], [], 0

        def broken(*a, **k):
            raise OSError("the disk went away")
        I.uninstall = broken
        PI.Install.uninstall(fake)
        settle(lambda: calls.stopped)
        ok("a Remove that stops: busy back to 0 (%s)" % calls.busy, [on for on, _t in calls.busy] == [True, False])
        ok("... an error box that says so and to press Remove again (%s)" % calls.errors,
           len(calls.errors) == 1 and calls.errors[0].startswith("Removing stopped:")
           and "the disk went away" in calls.errors[0] and "Press Remove again" in calls.errors[0])
    finally:
        PI.ask, PI.can_write, PI.info, PI.error, I.uninstall, PI.warm_modules_state = real
finally:
    shutil.rmtree(tmp, ignore_errors=True)

print("1..%d" % N)
print("ALL OK")
