r"""python tools/test_mainask.py

B533 (27.11.2026): Build's Retire question is asked while the build process waits -- the worker thread
that reads the build process's pipe calls builder.MainAsk, which runs the question on the window's
thread and gives the answer back to the worker. Here: a worker thread asks twice, the answers come back
in order, the question ran on the window's thread, and the window's thread kept turning meanwhile."""
import os, sys, threading
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

N = [0]


def ok(name, cond):
    N[0] += 1
    print("%s %d - %s" % ("ok" if cond else "not ok", N[0], name))
    if not cond:
        sys.exit(1)


def main():
    app = QApplication.instance() or QApplication([])
    from modstudio.pages.builder import MainAsk
    main_thread = threading.current_thread()
    ran_on, ticks, got = [], [0], []
    asker = MainAsk(lambda x: (ran_on.append(threading.current_thread()), {"players": {str(x): "r"}})[1])

    def worker():
        got.append(asker(5))
        got.append(asker(7))
        QTimer.singleShot(0, app.quit)
    clock = QTimer()
    clock.timeout.connect(lambda: ticks.__setitem__(0, ticks[0] + 1))
    clock.start(1)
    t = threading.Thread(target=worker)
    QTimer.singleShot(0, t.start)
    QTimer.singleShot(10000, app.quit)
    app.exec()
    t.join(5)
    ok("the worker gets each answer, in order", got == [{"players": {"5": "r"}}, {"players": {"7": "r"}}])
    ok("the question runs on the window's thread", ran_on == [main_thread, main_thread])
    ok("the window's thread kept turning", ticks[0] > 0)
    print("%d cases passed" % N[0])


if __name__ == "__main__":
    main()
