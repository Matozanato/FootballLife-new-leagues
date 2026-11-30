r"""python tools/test_rating_mark.py

laracroft7826, 26.11.2026 (#beta-chat: "Whenever we edit a players rating in the editor, it hangs
slightly and is unresponsive"). Players > a player > Rating moves every ability by the same
amount (set_rating), and each ability was a change of its own: 27 Undo steps' worth of compares of
the whole recipe -- with the GigaPack's 5,047 clubs 0.155 s each, 4.2 s of a stopped window for
one click on the Rating arrows. Now:
  - a change on Players compares only its club (Project.mark(("players", club))), not the recipe;
  - Rating marks once after all the abilities;
  - Undo and Redo still give back exactly each state, also when the recipe had no players yet.
No game, no tables, no window (offscreen).
"""
import copy, json, os, sys, time, types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def main():
    QApplication.instance() or QApplication([])
    from modstudio.project import Project
    from modstudio.pages import players as PP
    import playeredit as E

    p = Project(types.SimpleNamespace(settings=None))
    p.recipe["leagues"] = [{"name": "L%d" % i, "clubs": 16} for i in range(300)]
    p.recipe["players"] = {"L%d/%d" % (i // 16, i % 16): {"edits": {str(1000 * i + k): {
        "name": "P %d %d" % (i, k), "Offensive Awareness": str(50 + k)} for k in range(25)}} for i in range(5000)}
    p._forget()
    start = copy.deepcopy(p.recipe)
    club = "L7/3"
    ed = p.players()[club]["edits"]

    def timed(where):
        t = time.perf_counter()
        for n in range(27):
            ed.setdefault("77", {})["Ball Control"] = str(60 + n)
            p.mark(where)
        return time.perf_counter() - t
    whole = timed(None)
    after_whole = copy.deepcopy(p.recipe)
    p._snap_at = -10.0              # a while later: a step of its own (marks within 0.3 s are one)
    one = timed(("players", club))
    after_one = copy.deepcopy(p.recipe)
    ok("27 marks of one club: %.3f s, the whole recipe compared: %.3f s" % (one, whole), one * 10 < whole)
    p.undo()
    ok("Undo after the club's marks: the state before them", p.recipe == after_whole)
    p.undo()
    ok("Undo again: the recipe as it started", p.recipe == start)
    p.redo()
    p.redo()
    ok("Redo twice: the last state", p.recipe == after_one)

    # a recipe with no players when the copy was kept: the place is new, the whole compare finds it
    q = Project(types.SimpleNamespace(settings=None))
    q.recipe["leagues"] = [{"name": "L", "clubs": 2}]
    q._forget()
    q.players().setdefault("L/0", {})["edits"] = {"5": {"name": "X"}}
    q.mark(("players", "L/0"))
    ok("no players before: the change is an Undo step", q.can_undo())
    q.undo()
    ok("and Undo takes it back", not (q.recipe.get("players") or {}).get("L/0"))

    # the page: Rating marks once, for its club, after every ability
    import inspect
    src = inspect.getsource(PP.Players.edited)
    ok("a field changed on Players marks its club only", 'self.project.mark(("players", self.club))' in src)
    calls, marks = [], []

    class Page:
        set_rating = PP.Players.set_rating
    page = Page()
    page._filling, page.club, page.cur = False, "L7/3", "77"
    m = {n: "60" for n, _b in E.ABILITIES}
    page.current_view = lambda: ("77", m, {}, False)
    page.view = lambda: [("76", {}, {}, False), ("77", m, {}, False)]     # PR #175: the row of page.cur
    page._set = lambda n, v: None
    page.edited = lambda n, quiet=False: calls.append((n, quiet))
    page.update_row = lambda: calls.append(("row", None))
    page.project = types.SimpleNamespace(mark=lambda where=None: marks.append(where))
    page.set_rating(70)
    ok("Rating: every ability taken quietly (%d), then one mark for the club and one row update" % len(E.ABILITIES),
       [c for c in calls if c[0] != "row"] == [(n, True) for n, _b in E.ABILITIES]
       and marks == [("players", "L7/3")] and calls[-1] == ("row", None))
    print("%d passed" % N)


if __name__ == "__main__":
    main()
