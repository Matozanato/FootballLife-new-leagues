"""python tools/test_league_name_length.py <tables folder>

_jibibi01 26.11.2026 (#beta-chat): a league named with 48 characters was blank in Kick Off's league
list, and only Check's NOTE said so. The league window counts the name as it is typed now:
  - "N of 38 characters" while it fits (B.LONGEST_NAME, the longest name Kick Off shows);
  - past 38, in red: "N characters: Kick Off shows at most 38, a longer name is blank there";
  - clubs in no league have no league list of their own: no count for them.
The window in this process (QT_QPA_PLATFORM=offscreen), no game.
"""
import os, sys, types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PySide6.QtWidgets import QApplication

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def main(tables):
    QApplication.instance() or QApplication([])
    import leaguebuilder as B
    from modstudio.project import Project
    from modstudio.pages import builder as PB
    p = Project(None)
    p.load_tables(tables)
    assert p.base and p.countries, "the tables in %s: %s" % (tables, p.tables_error)
    ok("the limit is 38", B.LONGEST_NAME == 38)
    d = PB.LeagueDialog(None, p)
    d.show()
    lab = d.name_length
    d.name.setText("Prva Liga")
    ok("a short name: 9 of 38 (%s)" % lab.text(), lab.text() == "9 of 38 characters" and lab.property("state") == "")
    d.name.setText("x" * 38)
    ok("38 still fits", lab.text() == "38 of 38 characters" and lab.property("state") == "")
    d.name.setText("Liga Profesional de Futbol de la Republica Argent")     # 49
    ok("49: red, says Kick Off leaves it blank (%s)" % lab.text(),
       lab.property("state") == "err" and lab.text().startswith("49 characters: Kick Off shows at most 38"))
    ok("the count is on screen", lab.isVisible())
    d.others.setCurrentIndex(d.others.findData("europe"))
    ok("clubs in no league: no count", not lab.isVisible())
    d.others.setCurrentIndex(0)
    ok("a league again: the count is back", lab.isVisible())
    d.close()
    e = PB.LeagueDialog(None, p, {"name": "x" * 40, "country": sorted(p.countries)[0], "clubs": 10, "legs": 2})
    ok("an open league with a long name says so at once (%s)" % e.name_length.text(),
       e.name_length.property("state") == "err")
    e.close()
    print("%d passed" % N)


if __name__ == "__main__":
    main(sys.argv[1])
