"""python tools/test_cal_group_pairs.py

huliaanos (#support 26.11.2026, FL27 1.1, MS 0.4.0): his own Finland, January-December
(`season 29 1`, no league of the game's in the region): Veikkausliiga 12, Ykkosliiga 10,
Ykkonen 12, and under Ykkonen three Kakkonen groups of 10 (one group set, 1 up each, Ykkonen
3 down). At New Year 11<->49 and 49<->60 moved, Ykkonen and the groups never did: fl26joindll
gave fl26join.dll pairs only ("groups ... are fl26chain's and never January-December"), and
fl26chain waits for the game's season end, which no league of the game's brings to that region.

Now each group is a pair with its league above, the third word's high byte saying how many of
the upper's last clubs the groups before it took (cal_swap's skip, tools/native/test_cal_exchange.c).

Checked here, without the game: fl26joindll.lua's own pair code (cut from the file between
`local incal, byid` and `table.sort(PAIRS`) run in lupa on huliaanos's world file:
  - 11<->49 2 and 49<->60 2 as before;
  - 60<->61 1 (skip 0), 60<->62 1 (skip 1), 60<->74 1 (skip 2);
  - a set whose groups send up more than the league above sends down: the last group gets only
    what is left, none past it;
  - a group set in an August-May region (not in CAL) gets no pair: fl26chain has it there.
Needs lupa (pip install lupa); without it the test says so and is skipped.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
LUA = os.path.join(os.path.dirname(HERE), "sider", "fl26joindll.lua")
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


try:
    from lupa import luajit21 as lj
except ImportError:
    try:
        from lupa import lua54 as lj
    except ImportError:
        print("SKIPPED: no lupa")
        sys.exit(0)

WORLD = """\
league 11 cid=130 region=29 country=207 conf=2 slot=28 tier=1 promote=0 demote=2 clubs=12 legs=3 cup=255 name=Veikkausliiga
league 49 cid=131 region=29 country=207 conf=2 slot=49 tier=2 above=11 promote=2 demote=2 clubs=10 legs=3 name=Ykkosliiga
league 60 cid=132 region=29 country=207 conf=2 slot=40 tier=3 above=49 promote=2 demote=3 clubs=12 legs=2 name=Ykkonen
league 61 cid=133 region=29 country=207 conf=2 slot=41 tier=4 above=60 promote=1 demote=0 clubs=10 legs=2 group=0 name=Kakkonen Lohko A
league 62 cid=134 region=29 country=207 conf=2 slot=42 tier=4 above=60 promote=1 demote=0 clubs=10 legs=2 group=0 name=Kakkonen Lohko B
league 74 cid=135 region=29 country=207 conf=2 slot=74 tier=4 above=60 promote=1 demote=0 clubs=10 legs=2 group=0 name=Kakkonen Lohko C
"""

src = open(LUA, encoding="utf-8").read()
i = src.index("      local incal, byid = {}, {}")
j = src.index("      table.sort(PAIRS, function(a, b) return a[4] < b[4] end)")
snippet = src[i:j]
ok("the pair code cut from fl26joindll.lua", "PAIRS[#PAIRS + 1]" in snippet and "L.group" in snippet)


def pairs(world_text, cal):
    rt = lj.LuaRuntime(unpack_returned_tuples=True)
    parse = rt.eval("""function(text)
      local leagues = {}
      for line in text:gmatch("[^\\n]+") do
        local id, rest = line:match("^%s*league%s+(%d+)(.*)$")
        if id then
          local L = { id = tonumber(id) }
          rest = rest:gsub("%sname=.*$", "")
          for k, v in rest:gmatch("(%a+)=(%-?%d+)") do L[k] = tonumber(v) end
          leagues[#leagues + 1] = L
        end
      end
      return leagues
    end""")
    world = parse(world_text)
    CAL = rt.table_from(cal)
    f = rt.execute("return function(world, CAL, regular)\n" + snippet +
                   "\n      table.sort(PAIRS, function(a, b) if a[4] ~= b[4] then return a[4] < b[4] end return a[2] < b[2] end)"
                   "\n      return PAIRS\n    end")
    got = f(world, CAL, rt.table())
    out = []
    for k in sorted(got.keys()):
        e = got[k]
        out.append((int(e[1]), int(e[2]), int(e[3]) % 256, int(e[3]) // 256))
    return out


p = pairs(WORLD, [11, 49, 60, 61, 62, 74])
ok("11<->49 2 and 49<->60 2 as before (%s)" % p, p[:2] == [(11, 49, 2, 0), (49, 60, 2, 0)])
ok("each Kakkonen group a pair with Ykkonen, one each, after 0/1/2 (%s)" % p[2:],
   p[2:] == [(60, 61, 1, 0), (60, 62, 1, 1), (60, 74, 1, 2)])

more = WORLD.replace("above=60 promote=1 demote=0 clubs=10 legs=2 group=0 name=Kakkonen Lohko C",
                     "above=60 promote=2 demote=0 clubs=10 legs=2 group=0 name=Kakkonen Lohko C")
p = pairs(more, [11, 49, 60, 61, 62, 74])
ok("groups sending up more than the league above sends down: the last gets what is left (%s)" % p[2:],
   p[2:] == [(60, 61, 1, 0), (60, 62, 1, 1), (60, 74, 1, 2)])

p = pairs(WORLD, [])
ok("August-May (not in CAL): no pair, fl26chain has the set (%s)" % p, p == [])

print("1..%d" % N)
print("ALL OK")
