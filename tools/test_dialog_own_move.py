"""python tools/test_dialog_own_move.py

26.11.2026, UI test of 0.4.1c through the exe: every opening of Cups > Continental > Qualification >
UEFA ranking... wrote "That did not work (an unexpected error)" on the status line, errors.log:
    anim.py _rise -> pages/qualification.py move: '<' not supported between 'QPoint' and 'int'
(the same in 0.4.0). A dialog with a move() of its own -- Up/Down of its list: RankingPreviewDialog
(UEFA ranking), UefaRankDialog, LeagueOrderDialog -- had that one called where Qt's was meant: by the
rise of anim.dialog (d.move(QPoint)) and by builder.Dialog.fit (self.move(x, y)). The offscreen tests
never saw it: there the animations are off. Now both call QWidget.move.

Checked, in this process (QT_QPA_PLATFORM=offscreen, FL26_ANIM=1 so the animations run):
  - the QWidget subclasses of tools/modstudio that define a move() of their own (AST) are the known
    ones, so a new one is looked at here;
  - a dialog whose move() takes a direction rises (anim.dialog) with no error and its move() is not
    called, and it ends where it was put;
  - builder.Dialog.fit on a Dialog with a move(d) of its own: no error, own move() not called;
  - the real RankingPreviewDialog's Up/Down still move the selected row (its own move is its own).
"""
import ast, os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ["FL26_ANIM"] = "1"
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


errors = []
sys.excepthook = lambda t, v, tb: errors.append("%s: %s" % (t.__name__, v))

# 1. who has a move() of its own
OWN = set()
for root, _d, files in os.walk(os.path.join(HERE, "modstudio")):
    for f in files:
        if not f.endswith(".py"):
            continue
        tree = ast.parse(open(os.path.join(root, f), encoding="utf-8").read())
        for c in ast.walk(tree):
            if isinstance(c, ast.ClassDef) and any(isinstance(b, ast.FunctionDef) and b.name == "move"
                                                   for b in c.body):
                OWN.add(c.name)
KNOWN = {"RankingPreviewDialog", "UefaRankingDialog", "UefaRankDialog", "LeagueOrderDialog", "NewLeagues", "Soundtrack",
         "SiderIni"}
ok("the classes with a move() of their own are the known ones (%s)" % ", ".join(sorted(OWN)),
   OWN <= KNOWN)

from PySide6.QtCore import QPoint
from PySide6.QtWidgets import QApplication, QDialog, QListWidget, QListWidgetItem, QVBoxLayout

qa = QApplication.instance() or QApplication(sys.argv)
from modstudio import anim
anim.set_on(True)
ok("the animations are on in this test", anim.on())


def settle(secs=0.6):
    end = time.time() + secs
    while time.time() < end:
        qa.processEvents()
        time.sleep(0.01)


# 2. the rise of a dialog with move(direction)
class Own(QDialog):
    called = 0

    def move(self, direction):           # like RankingPreviewDialog.move
        Own.called += 1
        if direction < 0:
            pass


d = Own()
d.resize(300, 200)
QDialog.move(d, 100, 120)
d.show()
anim.dialog(d)
settle(anim.DIALOG_MS / 1000.0 + 0.6)
ok("the rise of a dialog with a move(direction): no error (%s)" % errors[:2], not errors)
ok("its own move() is not called by the rise", Own.called == 0)
ok("it ends where it was put (%s)" % d.pos(), d.pos() == QPoint(100, 120))
d.close()

# 3. builder.Dialog.fit on a Dialog with move(d)
from modstudio.pages import builder as B


class OwnDialog(B.Dialog):
    called = 0

    def move(self, d):                   # like UefaRankDialog / LeagueOrderDialog
        OwnDialog.called += 1


od = OwnDialog(None, "Test")
od.form.addRow("x", QListWidget())
try:
    od.fit()
    raised = None
except Exception as e:
    raised = e
ok("Dialog.fit on a dialog with a move(d): no error (%r)" % raised, raised is None and not errors)
ok("its own move() is not called by fit", OwnDialog.called == 0)

# 4. the real UEFA ranking dialog: its Up/Down still move a row
from modstudio.pages import qualification as Q


class Bare(Q.RankingPreviewDialog):
    def __init__(self):
        QDialog.__init__(self)
        self.list = QListWidget()
        QVBoxLayout(self).addWidget(self.list)
        for n in ("A", "B", "C"):
            self.list.addItem(QListWidgetItem(n))

    def refresh(self):
        pass


r = Bare()
r.list.item(2).setSelected(True)
r.move(-1)
ok("UEFA ranking Up still moves the selected row (%s)" % [r.list.item(i).text() for i in range(3)],
   [r.list.item(i).text() for i in range(3)] == ["A", "C", "B"])
r.show()
anim.dialog(r)
settle(anim.DIALOG_MS / 1000.0 + 0.6)
ok("the UEFA ranking dialog rises with no error (%s)" % errors[:2], not errors)
r.close()

print("1..%d" % N)
print("ALL OK")
