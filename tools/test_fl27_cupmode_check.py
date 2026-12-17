import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fl27_cupmode_check import drawn_clubs, last_run, parse_conf, parse_cups, static_checks, world_facts

CUPS = ["# comment", "cup 2287 2288 9 10 8 1807", "cup 3000 3001 41 42 6"]
CONF = ["5 1 13,14", "1807 1 13,14,15"]
WORLD = ["ccup 2287 ko=2288 groups=8 cal=1"] + ["dates %d like=9" % (2287 + 1024 * k) for k in range(1, 9)]


def check():
    cups = parse_cups(CUPS)
    assert [c["cid"] for c in cups] == [1807, None]
    conf = parse_conf(CONF)
    assert conf[1807] == (1, [13, 14, 15])
    dates, ccup, _ = world_facts(WORLD)
    p = static_checks(cups, conf, dates, ccup)
    assert not [x for x in p if x.startswith("cup 2287")], p
    assert any("cup 3000: no cid" in x for x in p)
    assert sum("cup 3000: group" in x for x in p) == 6
    assert any("regulation 3000 is dated by no" in x for x in p)
    assert any("regulation 3001 is dated by no" in x for x in p)

    no_date = static_checks(cups[:1], conf, {k: v for k, v in dates.items() if k != 3311}, ccup)
    assert no_date == ["cup 2287: group 3311 has no `dates 3311 like=9` (tools/fl27_cup_dates.py)"], no_date

    log = ["draw: cup 2287 group 1 (drawn by the game): 1 2 3 4", "--- restart 08:00:00 ---",
           "draw: cup 2287 group 1 (drawn by the game): 5 6 7 8", "draw: cup 2287 group 2: 9 10 11 12"]
    assert drawn_clubs(last_run(log), 2287) == {1: [5, 6, 7, 8], 2: [9, 10, 11, 12]}
    print("test_fl27_cupmode_check: ok")


if __name__ == "__main__":
    check()
