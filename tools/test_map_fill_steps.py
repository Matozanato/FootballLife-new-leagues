"""python tools/test_map_fill_steps.py -- a map table is filled in steps (27.11.2026: the GigaPack's
kit map, 17,783 lines, stood the window still 0.8-1 s on each opening of Kits and each change).

Checked offscreen with a real MapTab: the first step is there at once and no more than STEP rows,
the rest come with the turns of the event loop, the count says every line, the search and "Only
lines with problems" still filter all of them, and a fill asked again meanwhile drops the old one
(no row twice)."""
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication
APP = QApplication.instance() or QApplication([])
from modstudio import servers as S
from modstudio.pages import content as C

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %2d - %s" % (N, name))


class View:
    def __init__(self, folder):
        self.app, self._folder = None, folder

    def folder(self):
        return self._folder

    def library_set(self):
        return None

    def update_buttons(self):
        pass


def settle(t, s=10.0):
    end = time.time() + s
    while time.time() < end:
        APP.processEvents()
        if t.tree.topLevelItemCount() and "of" in t.count.text():
            n = t.tree.topLevelItemCount()
            APP.processEvents()
            if t.tree.topLevelItemCount() == n:
                time.sleep(0.01)
                APP.processEvents()
                if t.tree.topLevelItemCount() == n:
                    return


def main():
    kits = next(m for s in S.SERVERS if s.key == "kits" for m in s.maps if m.file == "map.txt")
    tmp = tempfile.mkdtemp()
    n = 2 * C.MapTab.STEP + 123
    with open(os.path.join(tmp, "map.txt"), "w", encoding="utf-8") as f:
        for i in range(n):
            f.write('%d, "Pack\\Club %d"\n' % (1000 + i, i))
        f.write('1000, "Pack\\Club again"\n')     # 1000 twice: its first line is not used
    t = C.MapTab(View(tmp), kits)
    t.load()
    ok("the first step is there at once, no more than STEP rows",
       0 < t.tree.topLevelItemCount() <= C.MapTab.STEP)
    settle(t)
    ok("every line after the turns of the window", t.tree.topLevelItemCount() == n + 1)
    ok("the count says every line and the problem", t.count.text().startswith("%d of %d" % (n + 1, n + 1))
       and "1" in t.count.text().split("·")[-1])
    rows = [t.tree.topLevelItem(i).data(0, C.ROW) for i in range(t.tree.topLevelItemCount())]
    ok("in the file's order, each once", rows == list(t.mf.rows()))
    t.only_bad.setChecked(True)
    settle(t)
    ok("Only lines with problems: the one line", t.tree.topLevelItemCount() == 1
       and t.tree.topLevelItem(0).data(0, C.ROW) is t.mf.rows()[0])
    t.only_bad.setChecked(False)
    settle(t)
    t.find.setText("Club %d" % (n - 1))
    t.fill()
    settle(t)
    ok("the search finds a line of the last step", t.tree.topLevelItemCount() == 1 and
       all(("Club %d" % (n - 1)) in t.tree.topLevelItem(i).text(2) for i in range(t.tree.topLevelItemCount())))
    t.find.setText("")
    t.fill()
    t.fill()                                     # asked again before the first one is done
    settle(t)
    ok("a fill asked again: no row twice", t.tree.topLevelItemCount() == n + 1)
    last = t.tree.topLevelItem(n)
    t.load()                                     # the file read again: new rows
    last.setSelected(True)
    ok("a row of the last fill not yet made again is not one selected() gives", t.selected() == [])
    settle(t)
    ok("after the fill every row is one of the file read again",
       [t.tree.topLevelItem(i).data(0, C.ROW) for i in range(t.tree.topLevelItemCount())] == list(t.mf.rows()))
    warn = C.QColor(C.theme.WARN)
    ok("the first line of the club twice is marked", t.tree.topLevelItem(0).foreground(1).color() == warn)
    t.find.setText("Club 5")
    t.fill()
    settle(t)
    ok("a row used again for a fine line loses the warning colour",
       t.tree.topLevelItem(0).data(0, C.ROW).fields[1].endswith("Club 5")
       and t.tree.topLevelItem(0).foreground(1).color() != warn and t.tree.topLevelItem(0).toolTip(1) == "")
    print("test_map_fill_steps: all %d passed" % N)


if __name__ == "__main__":
    main()
