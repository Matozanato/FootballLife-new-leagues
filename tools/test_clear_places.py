"""python tools/test_clear_places.py <tables folder>

antonimus_ 26.11.2026 (closed beta bug-forum 1575291914000015370): to set a confederation's
continental places again from nothing, every league had to be emptied by hand. Cups > Continental >
Qualification has "Clear all places..." now:
  - the leagues of this world in that confederation get no places (europe []), also the one that
    had no "europe" in the recipe yet;
  - the leagues of other confederations, and the game's leagues' own places elsewhere, stay;
  - it asks first (No = nothing changes), it is a draft (Apply writes it, Discard changes forgets
    it), and with nothing left to clear the button is off.
The editor in this process (QT_QPA_PLATFORM=offscreen), no game.
"""
import os, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
sys.stdout.reconfigure(encoding="utf-8", errors="replace")
from PySide6.QtWidgets import QApplication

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
    p = Project(None)
    p.load_tables(tables)
    assert p.base and p.countries, "the tables in %s: %s" % (tables, p.tables_error)
    p.confeds = B.country_confederations(p.base)
    caf = sorted(c for c in p.countries if p.confeds.get(c) == 5)
    uefa = sorted(c for c in p.countries if p.confeds.get(c) == 2 and c not in ("England", "Spain", "Italy"))
    ok("the tables have African and European countries (%d, %d)" % (len(caf), len(uefa)), len(caf) >= 2 and uefa)

    def league(name, country, europe=None):
        L = {"name": name, "country": country, "clubs": 10, "legs": 2, "format": "league",
             "club_names": ["%s %d" % (name, k) for k in range(10)]}
        if europe is not None:
            L["europe"] = europe
        return L
    p.recipe["leagues"] = [league("Afro One", caf[0], [[6, 1], [7, 2]]),
                           league("Afro Two", caf[1]),                   # no "europe" yet
                           league("Euro One", uefa[0], [[0, 1], [1, 2]])]
    ed = CP.ContinentalEditor(None, p)
    ed.resize(1400, 900)
    ed.show()
    ed.confederation.setCurrentIndex(ed.confederation.findData(5))
    ed.tabs.setCurrentIndex(1)
    ok("the Qualification tab opens", wait(lambda: ed.qualification is not None))
    qe = ed.qualification
    ok("its sources load", wait(lambda: not qe._loading and any(s.kind == "league" for s in qe.sources)))
    ok("the button is there and on", qe.clear_button.isVisible() and qe.clear_button.isEnabled())

    asked = []
    QP.ask = lambda *a: (asked.append(a[2]), False)[1]
    qe.clear_all()
    ok("it asks first, and No changes nothing", len(asked) == 1 and not ed.dirty_keys())
    ok("the question names the confederation and the count", "CAF" in asked[0] and "1 leagues" in asked[0])
    # PR #177 (UI-12, 04.12.2026): a league with no "europe" changes nothing -- the Build reads no
    # "europe" as [] (leaguebuilder: L.get("europe") or []) -- so it is not counted nor drafted

    QP.ask = lambda *a: True
    qe.clear_all()
    ok("Yes: the African league with places in the draft", {k[2] for k in ed.dirty_keys()} == {"Afro One"})
    ok("the recipe is not written before Apply", p.recipe["leagues"][0]["europe"] == [[6, 1], [7, 2]])
    ok("nothing left to clear: the button is off", wait(lambda: not qe.clear_button.isEnabled(), 10))
    changed = ed.apply(p.recipe)
    by = {L["name"]: L for L in p.recipe["leagues"]}
    ok("Apply: Afro One has no places (%r)" % by["Afro One"].get("europe"), changed and by["Afro One"].get("europe") == [])
    ok("Apply: Afro Two still no places (%r)" % by["Afro Two"].get("europe"), not by["Afro Two"].get("europe"))
    ok("the European league keeps its places", by["Euro One"]["europe"] == [[0, 1], [1, 2]])
    ed.close()
    print("%d passed" % N)


if __name__ == "__main__":
    main(sys.argv[1])
