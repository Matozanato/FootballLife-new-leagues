r"""python tools/test_longbox.py

antonimus_ 27.11.2026 (0.4.1c, #beta-chat): a GigaPack 1.0 copy with ~160 leagues taken out. Build
stopped with "This Build would break the careers of GigaPack 1.0: 56024 of its ids are gone ..."
in a QMessageBox listing leagues, cups, clubs and players; the box was taller than the screen and
"Retire these and go on" sat under its bottom edge, with no scroll ("How im supposed to reach the
bottom of the box if the box is unscrollable and massive???").

Now builder.LongBox: the text scrolls, the dialog is never taller than the screen, the buttons are
inside it. Checked here offscreen with the text of that box (12 lines per kind, as
idledger.problem_lines gives, plus the notes): the dialog fits the screen's available height, the
accept button lies inside the dialog and has the focus, Enter presses it (ask() is True), Esc is
Cancel (False), and the box with OK only accepts on Enter. No game.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QGuiApplication
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication, QDialogButtonBox

app = QApplication.instance() or QApplication(sys.argv)
from modstudio.pages import builder

lines = []
for kind, n in (("league", 163), ("cup", 124), ("club", 2318), ("player", 53419)):
    lines += ["%s %d: Some long name of a %s (Some League) -- gone" % (kind, 70000 + i, kind) for i in range(12)]
    lines.append("... and %d more %ss" % (n - 12, kind))
TEXT = ("This Build would break the careers of GigaPack 1.0: 56024 of its ids are gone and the recipe "
        "does not retire them.\n\n" + "\n".join(lines) + "\n\n" + "Players: if they went on purpose ... " * 6 +
        "\n\n" + "Clubs, leagues or cups: retired, they are no longer in this version ... " * 6 +
        "\n\nOtherwise put them back and Build again.")
fails = []


def check(box, key, want, label):
    seen = {}

    def look():
        room = (box.screen() or QGuiApplication.primaryScreen()).availableGeometry()
        bb = box.findChild(QDialogButtonBox)
        go = [b for b in bb.buttons() if bb.buttonRole(b) in (QDialogButtonBox.AcceptRole,)][0]
        bottom = go.mapTo(box, go.rect().bottomLeft()).y()
        seen.update(h=box.height(), room=room.height(), top=box.y() >= room.top(),
                    inside=0 <= bottom <= box.height(), focus=QApplication.focusWidget() is go,
                    text=go.text())
        QTest.keyClick(box, key)
    QTimer.singleShot(200, look)
    got = box.ask()
    print("%-22s dialog %4d px, screen %4d px, top on screen %s, button inside %s, focus %s, %r -> %s"
          % (label, seen.get("h", -1), seen.get("room", -1), seen.get("top"), seen.get("inside"),
             seen.get("focus"), seen.get("text"), got))
    if not (seen and seen["h"] <= seen["room"] and seen["top"] and seen["inside"] and seen["focus"]):
        fails.append(label + ": does not fit or the button is out of reach")
    if got is not want:
        fails.append("%s: ask() %s, wanted %s" % (label, got, want))


check(builder.LongBox(None, "Build", TEXT, "Retire these and go on"), Qt.Key_Return, True, "retire, Enter")
check(builder.LongBox(None, "Build", TEXT, "Retire these and go on"), Qt.Key_Escape, False, "retire, Esc")
check(builder.LongBox(None, "Build", TEXT), Qt.Key_Return, True, "OK only, Enter")
print("FAIL\n" + "\n".join(fails) if fails else "test_longbox: OK")
sys.exit(1 if fails else 0)
