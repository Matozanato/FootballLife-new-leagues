"""B567 (rin_10 04.12.2026, the GigaPack's J1: 5th in the AFC Champions League Two, 11th in the AFC
Challenge League; mato: "nek bude realno", then "nas klub umjesto J1"): the shipped Asian leagues
fill the ACL Two from their 4th (the place after the game's own AFC Champions League rows), and no
shipped league fills the Challenge League -- a world a few places short of a field takes the next
places of its own leagues instead.

    python tools/test_b567_afc_fill.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fl26world  # noqa: E402
import leaguebuilder as B  # noqa: E402

fails = 0


def ok(name, cond):
    global fails
    print("%s %s" % ("ok  " if cond else "FAIL", name))
    fails += 0 if cond else 1


ACL2, CHL = 8, 15
J1, CSL, SPL = 52, 120, 162

fill = {c: f for c, _n, _code, _conf, f in fl26world.CCUPS}
ok("ACL Two: J1, China and Saudi Arabia's 4th first", fill[ACL2][:3] == [(J1, 4), (CSL, 4), (SPL, 4)])
ok("ACL Two: no shipped place twice, none of the game's AFC Champions League rows (J1/China 1-3, Saudi 1)",
   len(set(fill[ACL2])) == len(fill[ACL2])
   and not any((r == SPL and p <= 1) or (r in (J1, CSL) and p <= 3) for r, p in fill[ACL2]))
ok("Challenge League: no shipped league fills it", fill[CHL] == [])


def cup(own, room, n):
    cups, notes = B.ccup_plan(own, room)
    return next((c for c in cups if c["number"] == n), None), notes


# the GigaPack's ACL Two: 29 own places -> the three 4ths make 32
own = [(400 + i, 1, ACL2, 0) for i in range(29)]
c, _ = cup(own, {r: 16 for r, *_ in own}, ACL2)
got = [tuple(e) for e in c["entry"]] if c else []
ok("ACL Two of 29 own places: 32 clubs, J1/China/Saudi 4th in", len(got) == 32
   and {(J1, 4), (CSL, 4), (SPL, 4)} <= set(got) and not any(r == J1 and p != 4 for r, p in got))

# the GigaPack's Challenge League: 31 own places -> the first league's next place makes 32
own = [(500 + i, 1, CHL, 0) for i in range(31)]
room = {r: 16 for r, *_ in own}
c, notes = cup(own, room, CHL)
got = [tuple(e) for e in c["entry"]] if c else []
ok("Challenge League of 31 own places: 32 clubs, the 32nd the first league's 2nd, no shipped league",
   len(got) == 32 and (500, 2) in got and not any(r in (J1, CSL, SPL) for r, p in got))
ok("... and the plan says so", any("brought up to 32" in n for n in notes))

# a place claimed by another competition is passed over
own2 = own + [(500, 2, ACL2, 0)]
c, _ = cup(own2, room, CHL)
got = [tuple(e) for e in c["entry"]] if c else []
ok("the first league's 2nd plays the ACL Two: its 3rd fills the Challenge League", (500, 3) in got and (500, 2) not in got)

# four short: four leagues' 2nd
own = [(600 + i, 1, CHL, 0) for i in range(28)]
c, _ = cup(own, {r: 16 for r, *_ in own}, CHL)
got = [tuple(e) for e in c["entry"]] if c else []
ok("28 own places: 32, with the 2nd of the first four leagues",
   len(got) == 32 and all((600 + i, 2) in got for i in range(4)) and (604, 2) not in got)

# five short: too many to bring up -- a field of 16, as any cup
own = [(700 + i, 1, CHL, 0) for i in range(27)]
c, notes = cup(own, {r: 16 for r, *_ in own}, CHL)
ok("27 own places: not brought up, a field of 16", c is not None and len(c["entry"]) == 16
   and not any("brought up" in n for n in notes))

# a league with no club past its 1st: nothing to take
own = [(800 + i, 1, CHL, 0) for i in range(31)]
c, _ = cup(own, {r: 1 for r, *_ in own}, CHL)
ok("no league has a 2nd club: not brought up (16)", c is not None and len(c["entry"]) == 16)

print("all passed" if not fails else "FAILED: %d" % fails)
sys.exit(1 if fails else 0)
