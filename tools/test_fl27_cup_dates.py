import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fl27_cup_dates import add_dates, cup_regs, wanted

CUPS = ["cup 2287 2288 9 10 8 1807"]
WORLD = [
    "league 11 cid=522 slot=28 name=A-League Men",
    "ccup 2287 ko=2288 groups=8 cal=1 comp=9 name=Copa Sudamericana",
    "dates 1041 like=23",
    "dates 2287 like=9",
    "dates 2288 like=10",
    "fans 0 100 1 2",
]


def check():
    w = wanted(CUPS, WORLD)
    groups = [2287 + 1024 * k for k in range(1, 9)]
    assert sorted(w) == sorted(groups + [8201]), sorted(w)
    assert all(v == 9 for v in w.values())
    assert 2287 not in w and 2288 not in w

    bare = wanted(CUPS)
    assert bare[2287] == 9 and bare[2288] == 10

    out, added, removed = add_dates(WORLD, w, cup_regs(CUPS))
    assert removed == ["dates 2287 like=9", "dates 2288 like=10"], removed
    assert len(added) == 9 and "dates 3311 like=9" in added and "dates 8201 like=9" in added
    assert out[:3] == WORLD[:3] and out[3:12] == added and out[-1] == "fans 0 100 1 2", out

    again, a2, r2 = add_dates(out, w, cup_regs(CUPS))
    assert again == out and not a2 and not r2

    ko_cups = CUPS + ["cup 1041 1041 46 46 0 900", "cup 23 23 46 46 0 15"]
    ko_world = WORLD + ["dates 1041 like=23"]
    kw = wanted(ko_cups, ko_world)
    assert 1041 not in kw and 23 not in kw, kw
    kout, _, krem = add_dates(ko_world, kw, cup_regs(ko_cups))
    assert "dates 1041 like=23" in kout and "dates 1041 like=23" not in krem, krem
    print("test_fl27_cup_dates: ok")


if __name__ == "__main__":
    check()
