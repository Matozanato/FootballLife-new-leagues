r"""python tools/test_map_teams_broken.py -- tzd9 (30.11.2026): a Stadium Server map_teams.txt with
lines broken in two or joined into one (names machine-translated, "Estádio") stopped Stadium
Server at stadiums.lua:392 and no club had its stadium; Mod Studio said nothing. Now
lbstadiums.broken_lines finds the lines that are not "team id, slot, stadium name, Region\Stadium",
Switch on (Build and install, Put in the game: lbstadiums.write) says them in the log, line by
line, and the Stadiums page says how many there are under its table. The player's lines are
never changed: the map is written back byte for byte as it was, but for our own lines.
"""
import os, sys, tempfile
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lbstadiums as S

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


MAP = [
    "# Stadium Server map: team id, slot, stadium name, folder",
    "",
    "101, 009, Emirates Stadium, England\\Emirates Stadium   # Arsenal",
    "#102, 009, Old line, England\\Old",
    "1184, 009, Estádio Paxtakor",                                     # 3: folder on the next line
    "Uzbekistan\\Paxtakor Central Stadium",                           # 4: no id
    "200, 009, Estádio do Dragão, Portugal\\Dragao 201, 009, Estádio da Luz, Portugal\\Luz",   # 5: joined
    "300, OO9, Stadio, Italy\\Stadio",                                 # 6: letters in the slot
    "301, 009, Stadio, ",                                              # 7: no folder
    "302, 009, Stadio Olimpico, Italy\\Olimpico",
]

got = S.broken_lines(MAP)
ok("the broken lines are found, by line number", [n for n, _w in got] == [5, 6, 7, 8, 9])
why = dict(got)
ok("a line broken in two: the start", why[5].startswith("3 parts, not 4") and "broken in two" in why[5])
ok("a line broken in two: the end, with no team id", why[6].startswith("no team id"))
ok("two lines joined", why[7].startswith("7 parts, not 4") and "two lines joined" in why[7])
ok("a slot that is not a number", why[8] == "the slot 'OO9' is not a number")
ok("no folder", why[9] == "no stadium folder")
ok("comments, blank lines, lines switched off and good lines are not broken",
   S.broken_lines(MAP[:4] + MAP[-1:]) == [])
ok("our own line is not broken",
   S.broken_lines(["72291, 009, Anfield, England\\Anfield   %s A-League Men/2" % S.TAG,
                   "#101, 009, Emirates, England\\Emirates" + S.OFF]) == [])
logged = []
n = S.say_broken("x\\map_teams.txt", ["Paxtakor %d" % i for i in range(25)], logged.append)
ok("many broken lines: %d said, then the count of the rest and the advice" % S.BROKEN_SHOWN,
   n == 25 and len(logged) == S.BROKEN_SHOWN + 2 and logged[-2] == "  ... and 5 more broken line(s)"
   and "does not change your lines" in logged[-1] and "x\\map_teams.txt" in logged[-1])


def stadium(lib, rel, slot="009"):
    os.makedirs(os.path.join(lib, rel, "AddOn", "fog", slot))
    os.makedirs(os.path.join(lib, rel, "common"))


with tempfile.TemporaryDirectory() as t:
    sider = os.path.join(t, "SiderAddons")
    lib = os.path.join(sider, "content", "stadium-server")
    stadium(lib, "Croatia\\Maksimir")
    path = os.path.join(lib, S.FILE)
    raw = ("\r\n".join(MAP) + "\r\n").encode("utf-8")
    with open(path, "wb") as f:
        f.write(raw)

    logged = []
    S.write({"leagues": [], "players": {}}, sider, logged.append)
    warn = [l for l in logged if l.startswith("WARNING: map_teams.txt line")]
    ok("Switch on with no home stadium of ours: the 5 broken lines are said", len(warn) == 5)
    ok("  with the line's number, why and its text",
       warn[0] == "WARNING: map_teams.txt line 5 is broken -- 3 parts, not 4 (team id, slot, stadium name, "
                  "folder) -- a line broken in two?: 1184, 009, Estádio Paxtakor")
    ok("  and the map is not touched", open(path, "rb").read() == raw)

    pl = {"leagues": [{"name": "HNL", "teams": [71670]}],
          "players": {"HNL/0": {"stadium": {"folder": "Croatia\\Maksimir", "slot": "009", "name": "Maksimir"}}}}
    logged = []
    S.write(pl, sider, logged.append)
    after = open(path, "rb").read().decode("utf-8").split("\r\n")
    ok("Switch on with a home stadium of ours: the broken lines are said too",
       len([l for l in logged if l.startswith("WARNING: map_teams.txt line")]) == 5)
    ok("  the player's lines stay as they were, ours at the end",
       after[:len(MAP)] == MAP and after[len(MAP)].startswith("71670, 009, Maksimir, Croatia\\Maksimir"))

    # the Stadiums page (Your world's clubs) reads the same map for its note under the table
    from modstudio.pages.stadiums import WorldClubs
    page = SimpleNamespace(lib=lib)
    own = WorldClubs.own_lines(page)
    ok("the Stadiums page sees the broken lines", [n for n, _w in page.broken] == [5, 6, 7, 8, 9])
    ok("  and still reads the good ones", own.get(101) == "Emirates Stadium" and own.get(302) == "Stadio Olimpico")
    page = SimpleNamespace(lib=None)
    WorldClubs.own_lines(page)
    ok("  no stadium library: nothing to say", page.broken == [])

# the log lines in the four languages: no English left, the line's text kept as it was
from modstudio import i18n
lines = []
S.say_broken("C:\\Game\\map_teams.txt", MAP, lines.append)
lines.append("  ... and 7 more broken line(s)")
for code in ("hr", "es", "fr", "pt"):
    i18n.set_language(code)
    out = [i18n.tr(l) for l in lines]
    ok("%s: every line translated" % code,
       all("is broken" not in o and "more broken" not in o and "Stadium Server can stop" not in o for o in out))
    ok("%s: the line's own text and the path stay" % code,
       out[0].endswith(": 1184, 009, Estádio Paxtakor") and out[-2].endswith("(C:\\Game\\map_teams.txt)")
       and "OO9" in out[3])
i18n.set_language("en")
print("all %d ok" % N)
