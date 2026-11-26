"""python tools/test_caf_pre_ui.py <tables folder>

antonimus_ 26.11.2026 (closed beta, for Vicentico12's African world): for the CAF Champions
League (6) and the Confederation Cup (7) -- and every cup of 6..15 but the Copa Sudamericana --
a place goes either straight into the cup or through its preliminary round. The Build had it
(leaguebuilder "europe_pre", FL 2027); Mod Studio had no way to set it. Cups > Continental >
Qualification, an own league of FL 2027: under its places, "Preliminary round" has a tick for
each place in such a cup:
  - ticked places are written to the league's "europe_pre" at Apply (a draft before), a mark's
    seed kept, unticked ones dropped, none ticked = no "europe_pre";
  - the ticks follow the places table (a new CAF place gets a tick, a UEFA one none);
  - FL 2026: no box. The Build's side (the marks -> the cup's preliminary round): test_ccup_pre.py.
The editor in this process (QT_QPA_PLATFORM=offscreen), no game.
"""
import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PySide6.QtWidgets import QApplication, QCheckBox

N = 0
qa = None


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def wait(cond, secs=120):
    end = time.time() + secs
    while time.time() < end:
        qa.processEvents()
        if cond():
            return True
        time.sleep(0.02)
    return False


def main(tables):
    global qa
    qa = QApplication.instance() or QApplication([])
    import leaguebuilder as B
    from modstudio.project import Project
    from modstudio.pages import continental as CP, qualification as QP

    import modstudio.project as MP
    MP.is_27 = lambda game: game == "FL 2027"      # the game's folder stands in (no game here)

    class App:
        game = "FL 2027"

    def editor(game):
        p = Project(None)
        p.load_tables(tables)
        assert p.base and p.countries, "the tables in %s: %s" % (tables, p.tables_error)
        p.app = App()
        App.game = game
        p.confeds = B.country_confederations(p.base)
        caf = sorted(c for c in p.countries if p.confeds.get(c) == 5)

        def league(name, country, europe, pre=None):
            L = {"name": name, "country": country, "clubs": 10, "legs": 2, "format": "league",
                 "club_names": ["%s %d" % (name, k) for k in range(10)], "europe": europe}
            if pre is not None:
                L["europe_pre"] = pre
            return L
        p.recipe["leagues"] = [league("Afro One", caf[0], [[1, 6], [2, 6], [0, 7], [3, 7]], [[2, 6, 4]]),
                               league("Afro Two", caf[1], [[1, 6]])]
        ed = CP.ContinentalEditor(None, p)
        ed.resize(1400, 900)
        ed.show()
        ed.confederation.setCurrentIndex(ed.confederation.findData(5))
        ed.tabs.setCurrentIndex(1)
        assert wait(lambda: ed.qualification is not None), "the Qualification tab"
        qe = ed.qualification
        assert wait(lambda: not qe._loading and any(s.kind == "league" for s in qe.sources)), "its sources"
        return p, ed, qe

    def pick(qe, name):
        qe._selected = ("qualification", "league", name)
        qe.mount_source()
        qa.processEvents()
        return [w for w in qe.pre_box.findChildren(QCheckBox) ]

    p, ed, qe = editor("FL 2027")
    boxes = pick(qe, "Afro One")
    ok("FL 2027: the box shows for an own CAF league", qe.pre_box.isVisibleTo(qe))
    ok("a tick for each of its 4 cup places (%s)" % [b.text() for b in boxes], len(boxes) == 4)
    ok("the marked place (2nd, Champions League) is ticked, the rest not",
       [b.isChecked() for b in boxes] == [False, True, False, False])
    boxes[2].setChecked(True)                      # 3rd -> Confederation Cup (the table's order)
    boxes[3].setChecked(True)                      # cup winner -> Confederation Cup
    boxes[1].setChecked(False)
    ok("a draft: the recipe is not written yet", p.recipe["leagues"][0]["europe_pre"] == [[2, 6, 4]])
    ok("the draft is dirty", ("qualification", "pre", "Afro One") in ed.dirty_keys())
    boxes[1].setChecked(True)
    ok("Apply", ed.apply(p.recipe))
    ok("written: the seed of the old mark kept, the new two added (%r)" % p.recipe["leagues"][0]["europe_pre"],
       p.recipe["leagues"][0]["europe_pre"] == [[2, 6, 4], [3, 7], [0, 7]])
    ok("its places as they were", p.recipe["leagues"][0]["europe"] == [[1, 6], [2, 6], [0, 7], [3, 7]])
    ed.close()

    p, ed, qe = editor("FL 2027")
    boxes = pick(qe, "Afro Two")
    ok("a league with no marks: one tick, off", [b.isChecked() for b in boxes] == [False])
    qe.table.add()
    qa.processEvents()
    boxes = [w for w in qe.pre_box.findChildren(QCheckBox) if not w.isHidden()]
    ok("a place added in the table: the ticks follow (%d)" % len(boxes), wait(lambda: len(
        [w for w in qe.pre_box.findChildren(QCheckBox) if not w.isHidden()]) == len(
        [r for r in qe.table.places() if r[1] in QP.PRE_CUPS])))
    pick(qe, "Afro One")
    boxes = pick(qe, "Afro One")
    for b in boxes:
        b.setChecked(False)
    ed.apply(p.recipe)
    ok("none ticked: no europe_pre left (%r)" % p.recipe["leagues"][0].get("europe_pre"),
       "europe_pre" not in p.recipe["leagues"][0])
    ed.close()

    p, ed, qe = editor("FL 2026")
    pick(qe, "Afro One")
    ok("FL 2026: no box", not qe.pre_box.isVisibleTo(qe))
    ed.close()

    ok("helpers: a UEFA place gets no tick, the Sudamericana none",
       QP.pre_places([[1, 0], [1, 9], [1, 6]], []) == [[1, 6, False]])

    print("%d passed" % N)


if __name__ == "__main__":
    main(sys.argv[1])
