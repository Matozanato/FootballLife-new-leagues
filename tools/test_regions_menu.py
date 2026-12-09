r"""python tools/test_regions_menu.py

D2 (rig, 09.12.2026): "Regions of a country" was a button of the New leagues page only; My world >
Leagues > More did not have it, so a player never found the regional groups' regions. The More menu
of the Leagues page has it now, and it opens the New leagues page's dialog (edit_zones).

The page in this process (QT_QPA_PLATFORM=offscreen), a Project with no tables. No game.
"""
import os, shutil, sys, tempfile, types
from unittest.mock import Mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
from PySide6.QtWidgets import QApplication, QToolButton

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


class FakeGame:
    def __init__(self, folder):
        self.folder, self.exe = folder, "x"
        self.livecpk_dir = os.path.join(folder, "livecpk")

    def ok(self):
        return True


def main():
    qa = QApplication.instance() or QApplication([])
    from modstudio.project import Project
    from modstudio.pages import leagues as PL
    from modstudio.pages import builder as B
    tmp = tempfile.mkdtemp(prefix="regmenu_")
    try:
        p = Project(None)
        p.app = types.SimpleNamespace(settings={}, save_settings=lambda: None)
        p.path = os.path.join(tmp, "_FL26Pack.json")
        p.recipe["world"] = "_FL26Pack"
        nl = Mock()
        app = types.SimpleNamespace(project=p, game=FakeGame(tmp), page=lambda n: nl if n == "NewLeagues" else None,
                                    open_page=lambda n: None)
        page = PL.Leagues(app)
        mores = [w for w in page.findChildren(QToolButton) if w.menu()]
        texts = [a.text() for m in mores for a in m.menu().actions() if not a.isSeparator()]
        ok("the Leagues page has a More menu", bool(mores))
        ok("More has Regions of a country", "Regions of a country" in texts)
        ok("it sits after League order", texts.index("Regions of a country") == texts.index("League order") + 1)
        act = [a for m in mores for a in m.menu().actions() if a.text() == "Regions of a country"][0]
        act.trigger()
        ok("it opens the New leagues page's Regions dialog", nl.edit_zones.call_count == 1)
        ok("the New leagues page has edit_zones", callable(getattr(B.NewLeagues, "edit_zones", None)))
        print("1..%d" % N)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
