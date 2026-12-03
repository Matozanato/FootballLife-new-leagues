r"""python tools/test_old_set_careers.py -- leaguebuilder.old_set_careers (magronegro_, 03.12.2026).

An FL 2027 career saved under Mod Studio 0.3.x's modules (FL26's caps set in the game) does not
load once Install modules puts FL 2027's set in. old_set_careers names the save folders that hold
such careers, so Mod Studio can ask before it installs the modules (ui.old_set_ok). Here, in a
temporary folder: a fake game (FL_2027.exe or FL_2026.exe, SiderAddons\modules\fl26caps.lua with a
Set: line), a fake pack (modules\fl26caps.lua + fl26caps.fl27.lua) and a fake save root.
No game is started; nothing outside the temporary folder is written.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B

N = 0
FAIL = []


def ok(name, cond):
    global N
    if not cond:
        FAIL.append(name)
        print("not ok - %s" % name)
        return
    N += 1
    print("ok %d - %s" % (N, name))


FL26_SET = "teams-coaches-regs-players-dates-matches-upper-mlcopy-fixtures-calendar"
FL27_SET = FL26_SET + "-pk32-standings.t3600.h1024-cidwide-regions.fl27.elem4.teams8000"


def write(path, text=""):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def caps(path, name):
    write(path, "--[[\nSet:     %s\n--]]\nreturn {}\n" % name)


def main():
    # the shipped sets themselves: FL26's (all 0.3.0 had, in every game) has no .fl27 in its name,
    # FL 2027's does -- the mark old_set_careers tells them by
    sider = os.path.join(os.path.dirname(HERE), "sider")
    s26, s27 = B.caps_set(os.path.join(sider, "fl26caps.lua")), B.caps_set(os.path.join(sider, "fl26caps.fl27.lua"))
    ok("the shipped FL26 set has no .fl27 mark (%s)" % s26, bool(s26) and ".fl27" not in s26)
    ok("the shipped FL 2027 set has it", bool(s27) and ".fl27" in s27)
    tmp = tempfile.mkdtemp(prefix="oldset_")
    try:
        game = os.path.join(tmp, "Football Life 2027")
        write(os.path.join(game, "FL_2027.exe"))
        sider = os.path.join(game, "SiderAddons")
        write(os.path.join(sider, "sider.ini"), "[sider]\n")
        mods = os.path.join(sider, "modules")
        pack = os.path.join(tmp, "pack")
        caps(os.path.join(pack, "modules", "fl26caps.lua"), FL26_SET)
        caps(os.path.join(pack, "modules", "fl26caps.fl27.lua"), FL27_SET)
        write(os.path.join(pack, "modules.txt"), "fl26caps\n")
        B.pack_dir = lambda: pack
        root = os.path.join(tmp, "saves", "2027")
        save = os.path.join(root, "save")
        aside = os.path.join(root, "save_GigaPack")
        write(os.path.join(save, "SYSTEM00000000"))
        write(os.path.join(save, "EDIT00000000"))

        ok("no caps module in the game: nothing to say", B.old_set_careers(game, root) == [])
        caps(os.path.join(mods, "fl26caps.lua"), FL26_SET)
        ok("FL26 set in an FL27 game, but no career saved: nothing to say", B.old_set_careers(game, root) == [])
        write(os.path.join(save, "ML00000001"))
        ok("FL26 set in an FL27 game with a career in save: save is named",
           B.old_set_careers(game, root) == [save])
        write(os.path.join(aside, "ML00000002"))
        write(os.path.join(root, "backup", "ML00000003"))
        ok("a career kept aside in save_<world> is named too, other folders are not",
           B.old_set_careers(game, root) == [save, aside])
        ok("no save root: nothing to say", B.old_set_careers(game, os.path.join(tmp, "none")) == [])

        caps(os.path.join(mods, "fl26caps.lua"), FL27_SET)
        ok("FL27 set already in the game: nothing to say", B.old_set_careers(game, root) == [])

        caps(os.path.join(mods, "fl26caps.lua"), FL26_SET)
        os.remove(os.path.join(pack, "modules", "fl26caps.fl27.lua"))
        ok("a pack without FL 2027's set: nothing to say", B.old_set_careers(game, root) == [])
        caps(os.path.join(pack, "modules", "fl26caps.fl27.lua"), FL27_SET)

        def gone():
            raise B.BuildError("the module pack is missing")
        B.pack_dir = gone
        ok("no module pack: nothing to say, no error", B.old_set_careers(game, root) == [])
        B.pack_dir = lambda: pack

        os.remove(os.path.join(game, "FL_2027.exe"))
        write(os.path.join(game, "FL_2026.exe"))
        ok("an FL26 game keeps its set: nothing to say", B.old_set_careers(game, root) == [])
        ok("no game folder: nothing to say", B.old_set_careers("", root) == [])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    ask_part()
    print("%d ok, %d failed" % (N, len(FAIL)))
    return 1 if FAIL else 0


def ask_part():
    """ui.old_set_ok: no question without such careers; with them a question whose default is No,
    that names the folders, and the answer decides"""
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtWidgets import QApplication, QMessageBox
    app = QApplication.instance() or QApplication([])
    from modstudio import ui
    asked = []
    answer = [QMessageBox.No]

    def question(parent, title, text, buttons, default):
        asked.append((title, text, default))
        return answer[0]
    real_q, real_f = QMessageBox.question, B.old_set_careers
    QMessageBox.question = staticmethod(question)
    try:
        B.old_set_careers = lambda game, root: []
        ok("no such careers: install goes on, nothing asked", ui.old_set_ok(None, "G") and not asked)
        B.old_set_careers = lambda game, root: [r"C:\saves\2027\save", r"C:\saves\2027\save_GigaPack"]
        ok("such careers and No: install stops", ui.old_set_ok(None, "G") is False)
        ok("the question names both folders and defaults to No",
           len(asked) == 1 and r"C:\saves\2027\save_GigaPack" in asked[0][1] and "0.3.x" in asked[0][1]
           and asked[0][2] == QMessageBox.No)
        answer[0] = QMessageBox.Yes
        ok("such careers and Yes: install goes on", ui.old_set_ok(None, "G", "Build and install") is True)

        def boom(game, root):
            raise OSError("no")
        B.old_set_careers = boom
        ok("the look fails: install goes on (as before this check)", ui.old_set_ok(None, "G") is True)
    finally:
        QMessageBox.question, B.old_set_careers = real_q, real_f
    del app


if __name__ == "__main__":
    sys.exit(main())
