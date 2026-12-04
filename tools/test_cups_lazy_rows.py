"""python tools/test_cups_lazy_rows.py

MS-ODZIV-STRANICE (27.11.2026, exe 0.4.1c, FL26_STALLS): the first opening of Cups on a GigaPack
stood the window still 0.62 s -- the table of the world's cups made 9 widgets for each of its 174
top divisions at once. The cup tables now make the rows on screen (cup_editors.FIRST_ROWS) and the
rest a few per turn of the event loop; until a row is made its state is the recipe's, or what a
draft put aside for it. Checked here, offscreen, no game:
  - only the first rows are made at once, the rest come with the event loop;
  - state(), value() and dirty_keys() are the same before and after every row is made;
  - a draft that changes a row not made yet: state and dirty at once, the widget shows it later;
  - .rows (tests, old callers) makes every row first;
  - an editor deleted before its last rows: the steps left do nothing, no error;
  - the game cups table the same (tops from a draft: no game tables).
"""
import os
import sys
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication
from modstudio.project import Project
from modstudio.pages import cup_editors as C
from modstudio import theme

qa = QApplication.instance() or QApplication([])
theme.apply(qa)
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


class Bus(QObject):
    content_changed = Signal()
    game_changed = Signal()
    ini_changed = Signal()


class App:
    settings = None

    def __init__(self):
        self.bus = Bus()
        self.project = Project(self)
        self.project.base = "fake-tables"


def built(e):
    return sum(1 for r in e._rows if r is not None)


def drain(e):
    for _ in range(5000):
        if all(r is not None for r in e._rows):
            return True
        qa.processEvents()
    return False


def main():
    n = 60
    app = App()
    app.project.recipe = {"world": "_FL26LazyCups", "leagues": [
        dict({"name": "League %02d" % i, "country": "Test", "clubs": 12},
             **({"cup": True, "cup_name": "Cup %d" % i, "supercup": i % 3 == 0} if i % 2 else {}),
             **({"season": "calendar"} if i % 7 == 0 else {}),
             **({"league_cup": True, "league_cup_logo": "x/lc%d.png" % i} if i % 5 == 0 else {}))
        for i in range(n)]}

    e = C.OurCupsEditor(None, app.project)
    ok("only the first %d rows are made at once (%d)" % (C.FIRST_ROWS, built(e)), built(e) == C.FIRST_ROWS)
    s0, v0, d0 = e.state(), e.value(), e.dirty_keys()
    ok("a fresh table has no changes", d0 == set())
    ok("value() covers every league before the rows are made", len(v0) == n)
    ok("the rest come with the event loop", drain(e))
    ok("state the same once every row is made", e.state() == s0)
    ok("value the same once every row is made", e.value() == v0)
    ok("still no changes", e.dirty_keys() == set())
    e.deleteLater()
    qa.processEvents()

    # a draft with a change in a row not made yet
    e = C.OurCupsEditor(None, app.project)
    seen = []
    e.changed.connect(lambda: seen.append(1))
    key = "League %02d" % (n - 1)
    st = e.state()
    want = list(st[key])
    want[0], want[1] = True, "Late Cup"
    e.restore({key: tuple(want)})
    ok("the draft's row is not made yet", e._rows[n - 1] is None)
    ok("its state is the draft's at once", e.state()[key] == tuple(want))
    ok("it is a change at once", e.dirty_keys() == {key})
    ok("changed was said", bool(seen))
    ok("value() has the draft's cup", e.value()[key].get("cup") is True and e.value()[key].get("cup_name") == "Late Cup")
    drain(e)
    w = e.table.cellWidget(n - 1, 2)
    ok("once made, the row's widgets show the draft", e.table.cellWidget(n - 1, 1).isChecked() and w.text() == "Late Cup")
    ok("state after it is made: the draft's", e.state()[key] == tuple(want) and e.dirty_keys() == {key})
    w.setText("Later Cup")
    ok("an edit in a row made in a later step is a change too", e.state()[key][1] == "Later Cup")
    e.deleteLater()
    qa.processEvents()

    e = C.OurCupsEditor(None, app.project)
    rows = e.rows
    ok(".rows makes every row first", len(rows) == n and all(r is not None for r in rows))
    ok("... with the old shape (league, its widgets)", rows[3][0]["name"] == "League 03" and len(rows[3][1]) == 9)
    e.deleteLater()
    qa.processEvents()

    # deleted before its last rows
    e = C.OurCupsEditor(None, app.project)
    left = n - built(e)
    e.deleteLater()
    try:
        for _ in range(200):
            qa.processEvents()
        fine = True
    except RuntimeError:
        fine = False
    ok("an editor deleted with %d rows to come: no error" % left, fine and left > 0)

    # the game's cups
    tops = [(100 + i, "Game league %02d" % i, i % 4 == 0) for i in range(40)]
    app.project.recipe["game_cups"] = [{"league": 101, "name": "Old League Cup", "super_cup": True},
                                      {"league": 139, "league_cup": False, "super_cup": True, "super_logo": "x/s.png"}]
    g = C.GameCupsEditor(None, app.project, draft={"tops": tops})
    ok("game cups: only the first rows at once", built(g) == C.FIRST_ROWS)
    s0, v0 = g.state(), g.value()
    ok("game cups: an unmade row's cup is in value()", any(c["league"] == 139 and c.get("super_logo") == "x/s.png" for c in v0))
    ok("game cups: no changes", g.dirty_keys() == set())
    drain(g)
    ok("game cups: state and value the same once made", g.state() == s0 and g.value() == v0 and g.dirty_keys() == set())
    ok("game cups: a league whose game has a super cup cannot take one", not g.rows[0][4].isEnabled())
    g.deleteLater()
    qa.processEvents()
    print("all %d checks passed" % N)


if __name__ == "__main__":
    main()
