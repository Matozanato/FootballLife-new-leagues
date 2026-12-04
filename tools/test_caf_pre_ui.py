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

0.5.0 (PR #172, 1abcf932 "unify continental qualification destinations"): for the cups with a
qualifying round of their own (CAF 6/7, AFC 8/15, OFC 14) the tick moved into the places table --
each place's destination is the cup or its qualifying round, and the tick box stays hidden. The
same "europe_pre" is written; checked here on the real tables (k050f test run 30.11.: the old
tick checks failed on the hidden box). The destinations' own round trips: test_qualification_destinations.py.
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

    class Game(str):
        """the game's name stands in for the game (is_27 above); no game folder (PR #177's icons ask ok())"""
        def ok(self):
            return False

    class App:
        game = Game("FL 2027")

    def editor(game):
        p = Project(None)
        p.load_tables(tables)
        assert p.base and p.countries, "the tables in %s: %s" % (tables, p.tables_error)
        p.app = App()
        App.game = Game(game) if isinstance(game, str) else game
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
        return qe.table

    def row(table, pos):
        for r in range(table.table.rowCount()):
            spin = table.table.cellWidget(r, 0)
            if spin.value() == pos:
                return table.table.cellWidget(r, 1)
        raise AssertionError("no place %d" % pos)

    def choose(combo, dest):
        i = next(i for i in range(combo.count()) if combo.itemData(i) == dest)
        combo.setCurrentIndex(i)
        qa.processEvents()

    def pre_of(p):
        return sorted(map(tuple, p.recipe["leagues"][0].get("europe_pre") or []))

    p, ed, qe = editor("FL 2027")
    table = pick(qe, "Afro One")
    ok("FL 2027: no tick box for a CAF league, its places choose the qualifying round instead",
       not qe.pre_box.isVisibleTo(qe))
    ok("each CAF cup offers straight in and its qualifying round (%r)"
       % [row(table, 1).itemData(i) for i in range(row(table, 1).count())],
       {6, (6, True), 7, (7, True)} <= {row(table, 1).itemData(i) for i in range(row(table, 1).count())})
    ok("the marked place (2nd, Champions League) shows its qualifying round, the rest straight in",
       [row(table, k).currentData() for k in (1, 2, 3, B.CUP_WINNER)] == [6, (6, True), 7, 7])
    choose(row(table, 3), (7, True))               # 3rd -> Confederation Cup qualifying
    choose(row(table, B.CUP_WINNER), (7, True))    # cup winner -> Confederation Cup qualifying
    choose(row(table, 2), 6)
    ok("a draft: the recipe is not written yet", p.recipe["leagues"][0]["europe_pre"] == [[2, 6, 4]])
    ok("the draft is dirty", ("qualification", "pre", "Afro One") in ed.dirty_keys())
    choose(row(table, 2), (6, True))
    ok("Apply", ed.apply(p.recipe))
    ok("written: the seed of the old mark kept, the new two added (%r)" % p.recipe["leagues"][0]["europe_pre"],
       pre_of(p) == sorted([(2, 6, 4), (3, 7), (B.CUP_WINNER, 7)]))
    ok("its places as they were (%r)" % p.recipe["leagues"][0]["europe"],
       sorted(map(tuple, p.recipe["leagues"][0]["europe"])) == sorted([(1, 6), (2, 6), (B.CUP_WINNER, 7), (3, 7)]))
    ed.close()

    p, ed, qe = editor("FL 2027")
    table = pick(qe, "Afro One")
    for k in (1, 2, 3, B.CUP_WINNER):
        d = row(table, k).currentData()
        choose(row(table, k), d[0] if isinstance(d, tuple) else d)
    ed.apply(p.recipe)
    ok("none in a qualifying round: no europe_pre left (%r)" % p.recipe["leagues"][0].get("europe_pre"),
       "europe_pre" not in p.recipe["leagues"][0])
    ed.close()

    p, ed, qe = editor("FL 2026")
    table = pick(qe, "Afro One")
    ok("FL 2026: no box and no qualifying round to choose",
       not qe.pre_box.isVisibleTo(qe) and not any(isinstance(row(table, 1).itemData(i), tuple)
                                                  for i in range(row(table, 1).count())))
    ed.close()

    ok("helpers: a UEFA place gets no tick, the Sudamericana none",
       QP.pre_places([[1, 0], [1, 9], [1, 6]], []) == [[1, 6, False]])

    print("%d passed" % N)


if __name__ == "__main__":
    main(sys.argv[1])
