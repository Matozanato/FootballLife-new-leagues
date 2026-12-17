# -*- coding: utf-8 -*-
"""Close the English promotion/relegation chain from tier 7 down to tier 11.

    python tools/fl27_england_chain.py <game dir> <stage dir>

Tiers 8-11 were created standalone (no `above`, no groups). This adds the
four group sets that link them, with counts that leave every league's size
untouched:

  set 41  tier 7 (4 leagues) -> tier 8 (8): each tier-7 sends 2 down,
          each tier-8 sends 1 up (8 = 8)
  set 42  tier 8 (8) -> tier 9 (16): each tier-8 sends 2 (16), each tier-9
          sends 1 up (16)
  set 43  tier 9 (16) -> tier 10 (15): 15 of tier 9 send 1 (15), all 15 of
          tier 10 send 1 up (15); the 16th tier-9 league takes no part
  set 44  tier 10 (15) -> tier 11 (46): each tier-10 sends 1 (15), 15 of
          the 46 feeder leagues send 1 up (15)

A league in a set must carry `group=<set>` (that is what stops fl26chain
from also making a plain pair for it), and the set totals must match or
fl26chain refuses the whole set. The script checks both before writing.

Stage only: <stage>/{modules,fusion}/fl26world.txt.
"""

import re
import sys
from pathlib import Path

WORLD = "SiderAddons/modules/fl26world.txt"
FUSION = "SiderAddons/livecpk/_FL26Fusion/fl26world.txt"
T7, T8 = [1629, 1630, 1631, 1632], list(range(36000, 36008))
T9, T10 = list(range(36008, 36024)), list(range(36024, 36039))
T11 = list(range(36039, 36085))


def league_info(lines):
    out = {}
    for line in lines:
        m = re.match(r"league (\d+) (.*)$", line)
        if m:
            d = {k: int(v) for k, v in re.findall(r"(\w+)=(-?\d+)", m.group(2))}
            out[int(m.group(1))] = d
    return out


def plan(info):
    """the four sets: (number, [(reg, down)], [(reg, up, pref index)])"""
    for r in T7 + T8 + T9 + T10 + T11:
        if r not in info:
            raise ValueError("league %d not in the world" % r)
    g41 = (59, [(r, 2) for r in T7], [(T8[i], 1, i // 2) for i in range(8)])
    g42 = (60, [(r, 2) for r in T8], [(T9[i], 1, i // 2) for i in range(16)])
    up43 = [(r, 1) for r in T9[:15]]
    low43 = [(T10[i], 1, i) for i in range(15)]
    g43 = (61, up43, low43)
    g44 = (62, [(r, 1) for r in T10], [(T11[i], 1, i) for i in range(15)])
    sets = [g41, g42, g43, g44]
    for num, ups, lows in sets:
        if sum(n for _r, n in ups) != sum(n for _r, n, _p in lows):
            raise ValueError(
                "set %d: %d down != %d up"
                % (num, sum(n for _r, n in ups), sum(n for _r, n, _p in lows))
            )
        if len({r for r, _n in ups} | {r for r, _n, _p in lows}) != len(ups) + len(
            lows
        ):
            raise ValueError("set %d: a league appears twice" % num)
        for _r, _n, p in lows:
            if p >= len(ups):
                raise ValueError("set %d: pref %d out of range" % (num, p))
    net = {}
    for _num, ups, lows in sets:
        for r, n in ups:
            net[r] = net.get(r, 0) - n  # it sends n down
        for r, n, p in lows:
            net[r] = net.get(r, 0) - n  # it sends n up
            net[ups[p][0]] = (
                net.get(ups[p][0], 0) + n
            )  # the upper league receives those
        for i2, (r, n) in enumerate(
            ups
        ):  # and its down clubs reach the lows that name it
            targets = [lr for lr, _ln, p in lows if p == i2]
            if targets:
                if n % len(targets):
                    raise ValueError(
                        "set %d: %d down not shared by %d leagues"
                        % (_num, n, len(targets))
                    )
                for lr in targets:
                    net[lr] = net.get(lr, 0) + n // len(targets)
    bad = {r: v for r, v in net.items() if v}
    if bad:
        raise ValueError("leagues whose size would change: %s" % bad)
    return sets


def main(argv):
    game, out = Path(argv[1]), Path(argv[2])
    results = {}
    for name, rel in (("modules", WORLD), ("fusion", FUSION)):
        raw = (game / rel).read_bytes()
        lines = raw.decode("utf-8").splitlines()
        info = league_info(lines)
        sets = plan(info)
        group_of = {}
        for num, ups, lows in sets:
            for r, _n in ups:
                group_of.setdefault(r, num)
            for r, _n, _p in lows:
                group_of.setdefault(r, num)
        above_of = {}
        for num, ups, lows in sets:
            for r, _n, p in lows:
                above_of[r] = ups[p][0]
        changed = 0
        for i, line in enumerate(lines):
            m = re.match(r"league (\d+) ", line)
            if not m:
                continue
            reg = int(m.group(1))
            if reg not in group_of:
                continue
            new = re.sub(r"\sgroup=\d+", "", line)
            if " promote=" in new:
                new = re.sub(r"promote=\d+", "promote=0", new)
                new = re.sub(r"demote=\d+", "demote=0", new)
            else:
                new = new.replace(" promote=0 demote=0", "")
            new = re.sub(r"^league (\d+) ", lambda mm: "league %s " % mm.group(1), new)
            insert = " group=%d" % group_of[reg]
            if reg in above_of:
                insert += " above=%d" % above_of[reg]
            else:  # tier 7: its above (tier 6) stays
                old_above = re.search(r"\sabove=(\d+)", line)
                insert = " group=%d" % group_of[reg] + (
                    " above=%s" % old_above.group(1) if old_above else ""
                )
            new = re.sub(r"(\s(?:group|above)=\d+)+", "", new)
            bits = new.split(" ")
            name_tail = ""
            for k, b in enumerate(bits):
                if b.startswith("name="):
                    name_tail = " ".join(bits[k:])
                    bits = bits[:k]
                    break
            head = " ".join(bits)
            if " tier=" not in head:
                head = re.sub(r"^(league \d+) ", r"\1 tier=8 ", head)
            new = head + insert + (" " + name_tail if name_tail else "")
            new = re.sub(r"\s+", " ", new).strip()
            lines[i] = new
            changed += 1
        for num, ups, lows in sets:
            if any(l.startswith("gset %d " % num) for l in lines):
                raise ValueError("gset %d already present" % num)
            up_txt = ",".join("%d:%d" % (r, n) for r, n in ups)
            low_txt = ",".join("%d:%d:%d" % (r, n, p) for r, n, p in lows)
            lines.append("gset %d up=%s low=%s" % (num, up_txt, low_txt))
        check = league_info(lines)
        for r, d in check.items():
            if r in group_of and d.get("group") != group_of[r]:
                raise ValueError("league %d lost its group" % r)
        sep = "\r\n" if b"\r\n" in raw else "\n"
        folder = out / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "fl26world.txt").write_bytes((sep.join(lines) + sep).encode("utf-8"))
        results[name] = changed
        print(name, "leagues edited:", changed, "sets:", [s[0] for s in sets])
    if len(set(results.values())) != 1:
        raise ValueError("the two worlds differ: %s" % results)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
