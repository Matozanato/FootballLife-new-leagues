"""python test_b585_cwc_boards.py -- B585 (antonimus_ 06.12.2026, beta 0.5.0): the Club World Cup of
32's matches wore the generic scoreboard. Its groups are regulation 1's replicas (1025 ... 8193) and
its knockout a regulation of its own with a tournament id per tie; the game's map has "1, CWC" only.
Switch on now gives them (and the Intercontinental, the old cup kept) the board of regulation 1."""
import os, shutil, sys, tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lbservers as S

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


KO, IC = 700, 701
CWC = {"every": 4, "first": 2029, "keep_old": True, "old_name": "Intercontinental Cup", "replace": None, "logo": None}
PL = {"world": "_FL26Cwc", "leagues": [], "club_world_cup": CWC,
      "cup_ids": {S.CWC_KEY_KO: {"reg": KO}, S.CWC_KEY_IC: {"cid": 160, "reg": IC}}}
GROUPS = [1 + 1024 * g for g in range(1, 9)]
KOS = [KO + 1024 * k for k in range(64)]
ICS = [IC + 1024 * k for k in range(64)]


def put(path, lines):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "w", encoding="utf-8").write("\n".join(lines) + "\n")


def keyed(path):
    out = {}
    for l in open(path, encoding="utf-8-sig").read().splitlines():
        m = S.REST.match(l)
        if m:
            out.setdefault(int(m.group(1)), []).append(l)
    return out


def main():
    tmp = tempfile.mkdtemp()
    try:
        sider = os.path.join(tmp, "SiderAddons")
        c = os.path.join(sider, "content")
        spfl = os.path.join(c, "scoreboards", "map_competitions.txt")
        put(spfl, ["1, CWC", "# 1, CWC old", "2, UCL"])

        got = S.cwc_boards(PL, spfl)
        keys = sorted(k for k, _t in got)
        ok("groups, knockout ties and the Intercontinental's ties, one line each",
           keys == sorted(GROUPS + KOS + ICS))
        ok("each line is the board of regulation 1, tagged ours",
           all(t.startswith("%d, CWC   %s " % (k, S.TAG)) for k, t in got))
        ok("a switched-off line of regulation 1 is not copied", not any("old" in t for _k, t in got))
        ok("ids fit the game's u16", max(keys) <= 0xffff)

        ok("no cup of 32 in the recipe: nothing",
           S.cwc_boards(dict(PL, club_world_cup=None), spfl) == [])
        no_ic = S.cwc_boards(dict(PL, club_world_cup=dict(CWC, keep_old=False)), spfl)
        ok("old cup not kept: no Intercontinental lines",
           sorted(k for k, _t in no_ic) == sorted(GROUPS + KOS))
        put(spfl + ".none", ["2, UCL"])
        ok("map without a line for regulation 1: nothing", S.cwc_boards(PL, spfl + ".none") == [])

        mine = os.path.join(tmp, "mine.txt")
        put(mine, ["1, CWC", "1025, MyGroupBoard"])
        g = dict(S.cwc_boards(PL, mine))
        ok("a key the player's own line has is left to it", 1025 not in g and 2049 in g)

        S.write(PL, sider, log=lambda *a: None)
        km = keyed(spfl)
        ok("Switch on: the map common\\scoreboards.lua reads has every key, one line each",
           all(len(km.get(k, [])) == 1 for k in GROUPS + KOS + ICS))
        ok("the map's own lines stay", km.get(1) == ["1, CWC"] and km.get(2) == ["2, UCL"])
        S.write(PL, sider, log=lambda *a: None)
        ok("a second Switch on writes them once, not twice",
           all(len(keyed(spfl).get(k, [])) == 1 for k in GROUPS + KOS + ICS))
        sb = os.path.join(sider, S.SLEEVES, "map.txt")
        put(sb, ['\t1, "FCWC"', '\t2, "UCL"', "# end of map"])
        S.write(PL, sider, log=lambda *a: None)
        S.write(PL, sider, log=lambda *a: None)
        ks = keyed(sb)
        ok("SleeveBadge map (k050t: SleeveBadge.lua:367 at tournament 6145): every key, once, quoted FCWC",
           all(len(ks.get(k, [])) == 1 and ks[k][0].startswith('%d, "FCWC"   %s ' % (k, S.TAG))
               for k in GROUPS + KOS + ICS))
        ok("SmokePatch's own sleeve lines stay", ks.get(1) == ['\t1, "FCWC"'] and ks.get(2) == ['\t2, "UCL"'])
        S.write({"world": "_FL26Other", "leagues": []}, sider, log=lambda *a: None)
        ok("another world switched on: our lines are gone", not any(k in keyed(spfl) for k in GROUPS + KOS))
        ok("... from the SleeveBadge map too", not any(k in keyed(sb) for k in GROUPS + KOS + ICS))
        print("1..%d" % N)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
