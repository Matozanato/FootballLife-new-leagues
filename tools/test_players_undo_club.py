"""python tools/test_players_undo_club.py

PR #175 review (30.11.2026): "Undo all changes of this club" on the Players page forgets the
whole club entry of the recipe again, as 0.4.1 did -- its manager's picture (coach_portrait) and
its stadium too, not only edits/add/remove/join. And a game club placed in a new league without
an "at" does not stop the transfer check (valid_transfer_reference).

The page's own methods on a stand-in with no window (offscreen).
"""
import os, sys, types
from unittest.mock import patch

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

    class Page:
        undo_club = PP.Players.undo_club
        changes = PP.Players.changes
        valid_transfer_reference = PP.Players.valid_transfer_reference
    p = Project(types.SimpleNamespace(settings={}, save_settings=lambda: None))
    p.recipe["leagues"] = [{"name": "L", "clubs": 4, "club_names": ["A"], "game_clubs": [{"id": 77}]}]
    p.players()["L/0"] = {"edits": {"3": {"name": "X"}}, "add": [{"like": "1", "name": ""}],
                          "coach_portrait": "C:/pics/coach.png", "stadium": {"folder": "S", "slot": 1}}
    p.players()["L/1"] = {"coach_portrait": "C:/pics/other.png"}
    page = Page()
    page.project, page.club, page.selected_refs = p, "L/0", {"L/0/3"}
    filled = []
    page.fill_squad = lambda: filled.append(1)
    with patch.object(PP, "ask", return_value=True):
        page.undo_club()
    ok("Undo all changes of this club: the whole entry goes, manager's picture and stadium too",
       "L/0" not in p.players())
    ok("another club's entry stays", p.players().get("L/1") == {"coach_portrait": "C:/pics/other.png"})
    ok("the selection is cleared and the squad filled again", not page.selected_refs and filled)
    page.club = "L/1"
    with patch.object(PP, "ask", return_value=True):
        page.undo_club()
    ok("a club with only a manager's picture: Undo takes it too", "L/1" not in p.players())

    # a game_clubs entry with no "at": no KeyError, the slot counts as a new club's
    squads = types.SimpleNamespace(index={}, proto=lambda: [0] * 40)
    p.squads = lambda: squads
    try:
        valid = page.valid_transfer_reference("L/1/2")
    except KeyError as e:
        valid = "KeyError %s" % e
    ok("a game club with no \"at\": the transfer check still answers (%r)" % (valid,), valid is True)
    print("%d passed" % N)


if __name__ == "__main__":
    main()
