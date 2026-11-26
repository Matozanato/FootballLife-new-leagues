"""python tools/test_leagues_remove_place.py <tables folder>

antonimus_ 25.11.2026 (closed beta bug-forum 1575267244374757507): on the Leagues page, removing
a league sent the list back to its top, and with many leagues one had to scroll down again for
the next one; and he did not know several leagues go at once. Now:
  - after Remove the list stays where it was scrolled to, and the row the removed league was on
    is selected (the next league; the last one when the last went);
  - several leagues selected together (Ctrl/Shift+click, Ctrl+A) go with one Remove, and the
    Remove button's tip says so.
The page in this process (QT_QPA_PLATFORM=offscreen), no game.
"""
import os, sys, types, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PySide6.QtWidgets import QApplication, QPushButton

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def settle(qa, secs=0.3):
    t0 = time.time()
    while time.time() - t0 < secs:
        qa.processEvents()
        time.sleep(0.02)


def main(tables):
    qa = QApplication.instance() or QApplication([])
    from modstudio.project import Project
    from modstudio.pages import builder as PB
    p = Project(None)
    p.load_tables(tables)
    assert p.base and p.countries, "the tables in %s: %s" % (tables, p.tables_error)
    country = "Albania" if "Albania" in p.countries else sorted(p.countries)[0]
    p.recipe["leagues"] = [{"name": "League %02d" % i, "country": country, "clubs": 10, "legs": 2,
                            "format": "league", "club_names": ["C%d-%d" % (i, k) for k in range(10)]}
                           for i in range(60)]
    app = types.SimpleNamespace(project=p, game=types.SimpleNamespace(ok=lambda: False, folder=""), settings={},
                                page=lambda n: None, pages={}, open_page=lambda n: None,
                                say=lambda *a, **k: None, busy=lambda *a: None)
    page = PB.NewLeagues(app)
    asked = []
    PB.ask = lambda *a, **k: (asked.append(a[2] if len(a) > 2 else ""), True)[1]
    page.resize(1200, 500)
    page.show()
    page.refresh()
    settle(qa)
    tree, bar = page.tree, page.tree.verticalScrollBar()
    ok("60 leagues listed, the list scrolls", tree.topLevelItemCount() == 60 and bar.maximum() > 0)

    tips = [b.toolTip() for b in page.findChildren(QPushButton) if b.text() == "Remove"]
    ok("Remove says several leagues go at once", tips and "Ctrl+A" in tips[0])

    # one league in the middle
    tree.setCurrentItem(tree.topLevelItem(30))
    bar.setValue(bar.maximum() // 2)
    top = bar.value()
    page.remove()
    page.refresh()
    settle(qa)
    names = [L["name"] for L in p.recipe["leagues"]]
    ok("League 30 removed", "League 30" not in names and len(names) == 59)
    ok("the list did not jump to its top (%d, was %d)" % (bar.value(), top), bar.value() == top and top > 0)
    cur = tree.currentItem()
    ok("the next league is selected (%s)" % (cur and cur.text(0)), cur is not None and cur.text(0) == "League 31")

    # three at once
    tree.clearSelection()
    for i in (10, 11, 12):
        tree.topLevelItem(i).setSelected(True)
    tree.setCurrentItem(tree.topLevelItem(12), 0, tree.selectionModel().SelectionFlag.NoUpdate)
    asked.clear()
    page.remove()
    page.refresh()
    settle(qa)
    names = [L["name"] for L in p.recipe["leagues"]]
    ok("three leagues with one Remove, one question", len(names) == 56 and len(asked) == 1 and
       not {"League 10", "League 11", "League 12"} & set(names))

    # the last league: the one before it is selected
    tree.clearSelection()
    tree.setCurrentItem(tree.topLevelItem(tree.topLevelItemCount() - 1))
    page.remove()
    page.refresh()
    settle(qa)
    cur = tree.currentItem()
    ok("the last league removed: now the last one is selected (%s)" % (cur and cur.text(0)),
       cur is not None and cur.text(0) == "League 58" and tree.topLevelItemCount() == 55)
    page.close()
    print("%d passed" % N)


if __name__ == "__main__":
    main(sys.argv[1])
