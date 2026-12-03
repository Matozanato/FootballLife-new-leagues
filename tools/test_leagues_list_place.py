"""python tools/test_leagues_list_place.py

antonimus_ 26.11.2026 (closed beta bug-forum 1575267244374757507: "editing a leagues name also makes
the list reset back to the top") and laracroft7826 in the same thread ("I edited a name and the
league moves to the bottom. And the cursor shoots all the way to the top."). My world > Leagues:
the list found its selected league by its name ("o<name>"), so after a rename it picked the first
league at the top, and in a dragged order (league_order -- the GigaPack's) the new name had no
place and went last. Now:
  - a league renamed keeps its place in the list (league_order follows the name), stays selected,
    and the list stays where it was scrolled to -- with a dragged order and without one;
  - a league removed: the list stays where it was, the league after it on screen is selected
    (the one before when it was the last);
  - a search or a filter chip changed still shows its list from the top.
The page in this process (QT_QPA_PLATFORM=offscreen), no game, no tables.
"""
import os, sys, tempfile, time, types, shutil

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


class FakeGame:
    def __init__(self, folder):
        self.folder, self.exe = folder, "x"
        self.livecpk_dir = os.path.join(folder, "livecpk")

    def ok(self):
        return True


def settle(qa, secs=0.3):
    t = time.time()
    while time.time() - t < secs:
        qa.processEvents()
        time.sleep(0.01)


def main():
    qa = QApplication.instance() or QApplication([])
    from modstudio.project import Project
    from modstudio.pages import leagues as PL, builder as PB
    tmp = tempfile.mkdtemp(prefix="lglist_")

    class Rename:                       # Edit league... with a new name, OK
        def __init__(self, parent, project, L, *a, **k):
            self.league = dict(L, name=L["name"] + " Renamed")

        def finish(self):
            return True
    PB.LeagueDialog = Rename
    PB.ask = lambda *a, **k: True
    try:
        for dragged in (True, False):
            p = Project(None)
            p.app = types.SimpleNamespace(settings={}, save_settings=lambda: None)
            p.path = os.path.join(tmp, "_FL26Pack.json")
            p.recipe["world"] = "_FL26Pack"
            p.recipe["leagues"] = [{"name": "League %02d" % i, "country": "Spain", "clubs": 2, "format": "league",
                                    "club_names": ["A%d" % i, "B%d" % i], "club_abbrs": ["AAA", "BBB"]}
                                   for i in range(80)]
            if dragged:              # a dragged order, the recipe's backwards
                p.recipe["league_order"] = ["oLeague %02d" % i for i in reversed(range(80))]
            pages = {}
            app = types.SimpleNamespace(project=p, game=FakeGame(tmp), page=lambda n: pages.get(n),
                                        open_page=lambda n: None, settings={}, pages=pages,
                                        say=lambda *a, **k: None, busy=lambda *a: None)
            page = PL.Leagues(app)
            pages["NewLeagues"] = PB.NewLeagues(app)
            page.resize(900, 500)
            page.show()
            page.fill()
            settle(qa)
            tree, bar = page.tree, page.tree.verticalScrollBar()
            how = "dragged order" if dragged else "by country"

            def rows():
                h = tree.topLevelItem(0)
                return [h.child(j).text(0).replace("⠿  ", "") for j in range(h.childCount())]
            ok("%s: 80 leagues, the list scrolls" % how, len(rows()) == 80 and bar.maximum() > 0)
            h = tree.topLevelItem(0)
            tree.setCurrentItem(h.child(40))
            bar.setValue(bar.maximum() // 2)
            top, name, before = bar.value(), rows()[40], rows()
            settle(qa)
            page.on_ours("edit")
            settle(qa)
            ok("%s: the renamed league in its place (row %d)" % (how, rows().index(name + " Renamed")),
               rows().index(name + " Renamed") == 40 and rows()[:40] == before[:40])
            cur = tree.currentItem()
            ok("%s: it stays selected (%s)" % (how, cur and cur.text(0)), cur is not None and cur.text(0).endswith(name + " Renamed"))
            ok("%s: the list did not jump to its top (%d, was %d)" % (how, bar.value(), top), bar.value() == top and top > 0)
            if dragged:
                ok("league_order follows the name", "o" + name + " Renamed" in p.recipe["league_order"]
                   and "o" + name not in p.recipe["league_order"])

            nxt = rows()[41]
            page.on_ours("remove")
            settle(qa)
            cur = tree.currentItem()
            ok("%s: removed -- the league after it on screen selected (%s)" % (how, cur and cur.text(0)),
               cur is not None and cur.text(0).endswith(nxt) and len(rows()) == 79)
            ok("%s: removed -- the list did not jump to its top (%d, was %d)" % (how, bar.value(), top), bar.value() == top)

            last = tree.topLevelItem(0).child(78)
            tree.setCurrentItem(last)
            prev = rows()[77]
            page.on_ours("remove")
            settle(qa)
            cur = tree.currentItem()
            ok("%s: the last one removed -- the one before selected (%s)" % (how, cur and cur.text(0)),
               cur is not None and cur.text(0).endswith(prev))

            page.search.setText("League 1")
            settle(qa)
            ok("%s: a search shows its list from the top" % how, bar.value() == 0)
            page.close()
            pages["NewLeagues"].close()
        print("%d passed" % N)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
