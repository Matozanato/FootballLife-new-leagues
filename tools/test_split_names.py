r"""python tools/test_split_names.py

xlgyo 22.11.2026 (FL27, GigaPack 1.0): 21 competitions loaded with no name -- Cambodia, Kuwait,
Lebanon, Egypt, El Salvador, Austria, Cyprus, Gibraltar, Malta. Every one was a phase of a split
league whose name "<league> <phase>" (mksplit) ran past the 38 characters the game draws (#101:
39 and more are blank); every phase of 38 or less had its name. mksplit.phase_name now keeps a
phase's name to 38 as the play-offs' are kept (B489). Offline, no game.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mksplit as S

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


# GigaPack 1.0's split leagues with a phase over 38 (the 21), and two that fit already
LONG = {
    "Cambodian Premier League": ["Regular Season", "Championship Round", "Relegation Round"],
    "Kuwaiti Premier League": ["Regular Season", "Championship Round", "Relegation Round"],
    "Lebanese Premier League": ["Regular Season", "Championship Round", "Relegation Round"],
    "Egyptian Premier League": ["Regular Season", "Championship Round", "Relegation Round"],
    "Primera División de El Salvador": ["Apertura", "Clausura"],
    "Österreichische Bundesliga": ["Regular Season", "Championship Round", "Relegation Round"],
    "Cypriot First Division": ["Regular Season", "Championship Round", "Relegation Round"],
    "Gibraltar Football League": ["Regular Season", "Championship Round", "Relegation Round"],
    "Maltese Premier League": ["Regular Season", "Championship Round", "Relegation Round"],
}
FIT = {"SuperLiga Srbije": ["Regular Season", "Championship Round", "Relegation Round"],
       "SuperLiga României": ["Regular Season", "Championship Round", "Relegation Round"]}


def main():
    import leaguebuilder as B
    ok("the limit is Build's (38)", S.LONGEST_NAME == B.LONGEST_NAME == 38)
    was = sum(1 for l, ps in LONG.items() for p in ps if len("%s %s" % (l, p)) > 38)
    ok("the report's 21 phases were over 38", was == 21)
    for league, phases in sorted({**LONG, **FIT}.items()):
        names = [S.phase_name(league, p) for p in phases]
        ok("%s: every phase within 38 (%s)" % (league, ", ".join("%d" % len(n) for n in names)),
           all(len(n) <= 38 for n in names))
        ok("%s: the phases' names differ" % league, len({n.lower() for n in names}) == len(names))
        for p, n in zip(phases, names):
            full = "%s %s" % (league, p)
            if len(full) <= 38:
                ok("%s: a name that fits stays as it was" % full, n == full)
    ok("El Salvador keeps the country, not 'de El Salvador'",
       S.phase_name("Primera División de El Salvador", "Apertura") == "El Salvador Apertura")
    ok("the short phase words first: Cambodian Premier League Champ. Round",
       S.phase_name("Cambodian Premier League", "Championship Round") == "Cambodian Premier League Champ. Round")
    ok("one word longer than all is cut", len(S.phase_name("X" * 60, "Championship Round")) <= 38)
    print("all %d passed" % N)


if __name__ == "__main__":
    main()
