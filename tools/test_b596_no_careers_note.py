r"""python tools/test_b596_no_careers_note.py

B596 (07.12.2026, our "new player" test of beta 2 k050u): a new player installs the world; READY TO
PLAY and, at the same moment, the "Master League careers" note of the first save switch ("Your
careers of ... are kept in ..."), about careers nobody has: the save folder held settings files only.

Now the first switch says nothing when neither world has a career (saves.Switch.note): the old
save folder had only settings files, or there was none, and the new world starts empty. With a
career or an Edit save in the old folder the note is as before. A fake KONAMI folder
(FL26_SAVE_ROOT), QT_QPA_PLATFORM=offscreen; the real save folder is never looked at.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.pop("FL26_DIR", None)
T = tempfile.mkdtemp(prefix="b596-")
KONAMI = os.path.join(T, "KONAMI", "2027")
os.environ["FL26_SAVE_ROOT"] = KONAMI

from modstudio import saves as SV
from test_world_manage import make_game

N = 0
sys.stdout.reconfigure(encoding="utf-8", errors="replace")


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def save_with(names):
    shutil.rmtree(KONAMI, ignore_errors=True)
    d = os.path.join(KONAMI, "save")
    if names is not None:
        os.makedirs(d)
        for n in names:
            with open(os.path.join(d, n), "wb") as f:
                f.write(n.encode())


def first_note(game, names, new="_FL26Megapack"):
    save_with(names)
    sw = SV.Switch({}, game, new, old=None)
    assert sw.needed(), "a switch"
    sw.go()
    return sw.note(), sw


def main():
    try:
        game = make_game(T)
        SV.game_running = lambda: False
        note, sw = first_note(game, ["SYSTEM00000000", "OPTION00000000"])
        ok("a new player: settings files only -> no 'Master League careers' note", note == "")
        ok("... the switch itself is still done (the settings come along)",
           os.path.isfile(os.path.join(KONAMI, "save", "SYSTEM00000000")) and sw.result.get("careers") == 0)
        note, _sw = first_note(game, [])
        ok("an empty save folder: no note", note == "")
        note, _sw = first_note(game, None)
        ok("no save folder at all: no note", note == "")
        note, _sw = first_note(game, ["SYSTEM00000000", "ML00000001"])
        ok("a career in the old folder: the note as before", "Your careers of" in note and "Settings" in note)
        note, _sw = first_note(game, ["SYSTEM00000000", "EDIT00000000"])
        ok("only an Edit save: the note (it says where the Edit data stays)",
           "Edit data (EDIT00000000) goes with the careers too" in note)
        print("1..%d" % N)
    finally:
        shutil.rmtree(T, ignore_errors=True)


if __name__ == "__main__":
    main()
