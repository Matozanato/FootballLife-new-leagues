"""python tools/test_career_note.py

08.12.2026 (FL Testovi, k050ac D1): Build finished's "Before you play" said "a career saved before
keeps the old world" after a Build of names only too, and in the game the career saved before showed
the new club, league and player names (the ids stay). career_note says the career goes on when the
build process said "only names ... changed since the last Build" (leaguebuilder.pictures_only's
line, which ends that Build the quick way), the old words after any other Build. The line the build
process logs is the one names_only_said looks for, and Build and install reads it from the process's
log. No game.
"""
import os, re, sys

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from modstudio.pages import builder as PB

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def main():
    old = "Start a new Master League career: a career saved before keeps the old world."
    new = "Only names changed: a career saved before goes on, with the new names."
    ok("a full Build: a new career", PB.career_note({"world": "_W"}) == old)
    ok("a Build of names only: the career goes on", PB.career_note({"names_only": True}) == new)
    ok("names_only False: a new career", PB.career_note({"names_only": False}) == old)
    line = ("only names (and stadiums, pictures or kits) changed since the last Build: 1 club(s), "
            "0 player(s) and 0 league(s) renamed, 0 competition record(s) in the world's tables")
    ok("the quick way's line", PB.names_only_said(line))
    ok("with kits too", PB.names_only_said(line.replace(" (and stadiums, pictures or kits)", "")))
    ok("other lines are not", not any(PB.names_only_said(x) for x in (
        "building ...", "  only names", "only stadiums changed since the last Build: ...", None, 5)))
    src = open(os.path.join(HERE, "leaguebuilder.py"), encoding="utf-8").read()
    ok("leaguebuilder logs the line names_only_said looks for",
       re.search(r'\n        log\("only names%s changed since the last Build', src) is not None)
    bsrc = open(PB.__file__, encoding="utf-8").read()
    ok("Build and install reads the build process's log for it",
       "apart.build(pl, base, game, replace, told, ask_ledger=asker[0])" in bsrc
       and 'info["names_only"] = any(said)' in bsrc)
    # 08.12.2026 (FL Testovi, k050ag D1): a whole Build whose rows kept the version before's
    go = "A career saved before goes on: this Build kept the competitions of the world where they were."
    ok("a whole Build, careers of the version before go on: the career goes on",
       PB.career_note({"careers": True}) == go)
    ok("careers False: a new career", PB.career_note({"careers": False}) == old)
    ok("names only wins", PB.career_note({"names_only": True, "careers": True}) == new)
    v = "GigaPack 1.0"
    yes = ("  rows: every competition, regulation and entry of %s is where it was: careers of it go on (0 new "
           "competitions, only in a new Master League)" % v)
    held = ("  warning: rows: 3 places of continental cups keep the club of the game %s had there (entry ids "
            "405356253 405356255 405356298; this Build had entered 157 1902 71582 instead), so careers of it go on" % v)
    no = "  warning: rows: careers of %s do not go on in this world: Install offers its players Replace" % v
    oc = "  warning: rows: 3 entry ids of %s hold another club now (1 2 3): careers of it do not go on" % v
    ok("careers_said: the verdict line", PB.careers_said(yes) is True)
    ok("careers_said: the held places' line is no verdict", PB.careers_said(held) is None)
    ok("careers_said: do not go on", PB.careers_said(no) is False and PB.careers_said(oc) is False)
    ok("careers_said: other lines", all(PB.careers_said(x) is None for x in (
        "building ...", "only names changed since the last Build: ...", None, 5,
        "  note: rows: 31 regulations of x are not as they were (1): a season ... (not checked in the game)")))
    src2 = open(os.path.join(HERE, "leaguebuilder.py"), encoding="utf-8").read()
    ok("leaguebuilder logs the verdicts careers_said reads",
       'log("  rows: every competition, regulation and entry of %s is where it was: careers of it go on' in src2
       and 'log("  warning: rows: careers of %s do not go on in this world' in src2)
    import rowkeep
    rl = rowkeep.lines({"gone": {k: [] for k in rowkeep.KINDS}, "changed": {"competitions": [], "regulations": []},
                        "held": [(1, 148, 157)], "other_club": [], "new_places": [], "new_clubs_old": [],
                        "new_clubs_new": []}, v)
    ok("rowkeep's held line is no verdict either", rl and all(PB.careers_said("  warning: rows: " + l) is None for l in rl))
    ok("Build and install keeps the verdict", 'info["careers"] = bool(verdict) and all(verdict)' in bsrc)
    import json
    for lang in ("es", "fr", "hr", "pt"):
        d = json.load(open(os.path.join(HERE, "modstudio", "lang", lang + ".json"), encoding="utf-8"))["text"]
        ok("%s has the new words" % lang, bool(d.get(new)) and bool(d.get(go)))
    print("1..%d" % N)
    print("all passed")


if __name__ == "__main__":
    main()
