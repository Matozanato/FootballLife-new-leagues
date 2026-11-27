"""python tools/test_shirt_colours.py -- Edit club's kit colours keep the recipe's words when they are
not touched (27.11.2026: OK in Edit club wrote the second colour over a GigaPack club's third, its
trim, and the next Build made all 26,062 kit files again for a stadium given)."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QWidget
APP = QApplication.instance() or QApplication([])
from modstudio.pages import builder as B

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %2d - %s" % (N, name))


def main():
    gp = "plain #8b2029 #9c1829 #18184a"            # Adelaide United in GigaPack 1.0
    s = B.ShirtColours(gp)
    ok("not touched: the words as they were, the trim kept", s.value() == gp)
    s = B.ShirtColours("stripes #00319c #080808 #080808")
    ok("not touched, a pattern of its own: the same", s.value() == "stripes #00319c #080808 #080808")
    s = B.ShirtColours(gp)
    s.set(["#112233", "#9c1829"])
    ok("a colour changed: written as before (trim = the second colour)", s.value() == "plain #112233 #9c1829 #9c1829")
    s = B.ShirtColours(gp)
    s.set([])
    ok("None: no colours", s.value() == "")
    ok("no colours given: none written", B.ShirtColours("").value() == "")
    s = B.ShirtColours("")
    s.set(["#ff0000", "#00ff00"])
    ok("colours picked for a club with none: plain, trim = second", s.value() == "plain #ff0000 #00ff00 #00ff00")
    s = B.ShirtColours("plain #8b2029")                # only one colour: not a kit Build can use
    ok("one colour only, not touched: empty as before", s.value() == "")

    parent = QWidget()
    d = B.ClubDialog(parent, "Adelaide United", "ADL", None, kits=(gp, "plain #ffffff #8b2029 #18184a"))
    d.ok()                                         # OK pressed, nothing changed
    ok("Edit club: both kits' words come back as they went in",
       d.kits_value == (gp, "plain #ffffff #8b2029 #18184a"))
    print("test_shirt_colours: all %d passed" % N)


if __name__ == "__main__":
    main()
