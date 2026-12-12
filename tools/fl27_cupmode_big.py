# -*- coding: utf-8 -*-
"""The clubs of a big Cup mode cup, league by league (fl26cupbig.txt).

    python tools/fl27_cupmode_big.py <game dir> [--apply]

Cup mode picks at most 48 clubs (the picked rows of 0x140adf660: k < 0x30) and the game's knockout
builder makes at most 16 ties a round record, so a cup of 64, 92 or 128 clubs is made by the staged
engine of fl26swiss (kcup), which in the Master League reads the clubs of its leagues from their
tables. Cup mode has no league tables: this writes, for each kcup line of the world, the clubs its
leagues hold in the database (CompetitionEntry, in their order), one line a league:

    big <cup reg> <league reg> <team id> <team id> ...

the top division first. fl26cupmode puts them into the cup's regulation at the start of a Cup mode
season (so the season's team table has a record for each) and the kcup reads them from there.
Backs up the old file under D:\\FL27-backups\\cupbig-<stamp>.
"""

import re
import shutil
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb

REC = 2352
PESDB = "SiderAddons/livecpk/_FL26Fusion/common/etc/pesdb"
WORLD = "SiderAddons/modules/fl26world.txt"
OUT = "SiderAddons/modules/fl26cupbig.txt"
REG_MAX = 102


def kcup_lines(text):
    """[(cup reg, [league reg, ...])] of the world's kcup lines, the top division first"""
    out = []
    for m in re.finditer(r"^kcup\s+(.*)$", text, re.M):
        kv = dict(re.findall(r"(\w+)=(\S+)", m.group(1)))
        if "reg" in kv and "top" in kv:
            low = [int(x) for x in kv.get("low", "").split(",") if x.strip().isdigit()]
            out.append((int(kv["reg"]), [int(kv["top"])] + low))
    return out


def reg_cids(raw):
    """{regulation id: competition id}"""
    out = {}
    for o in range(0, len(raw) - REC + 1, REC):
        rid = struct.unpack_from("<H", raw, o + 2)[0]
        out.setdefault(rid, raw[o + 8] | raw[o + 0x910] << 8)
    return out


def comp_clubs(raw):
    """{competition id: [team id, ...]} in entry order"""
    rows = {}
    for o in range(0, len(raw) - 11, 12):
        team, _rowid, cs = struct.unpack_from("<III", raw, o)
        comp = (cs & 0xff) | (cs >> 24) << 8
        rows.setdefault(comp, []).append(((cs >> 8) & 0xffff, team))
    return {c: [t for _s, t in sorted(v)] for c, v in rows.items()}


def big_lines(cups, cids, clubs):
    """the fl26cupbig.txt lines and, per cup, (its club count, [(league, clubs)])"""
    lines, said = [], []
    for cup, leagues in cups:
        seen, per = set(), []
        for lg in leagues:
            ids = [t for t in clubs.get(cids.get(lg, -1), []) if t and t not in seen]
            seen.update(ids)
            per.append((lg, len(ids)))
            if ids:
                lines.append("big %d %d %s" % (cup, lg, " ".join(str(t) for t in ids)))
        said.append((cup, len(seen), per))
    return lines, said


def brazil_lines(world, cids, clubs):
    prefix = "sline fl26_swiss_tcup 735 "
    line = next((row for row in world.splitlines() if row.startswith(prefix)), None)
    if not line or not re.search(r"^sline fl26_swiss_tcup 31 ", world, re.M):
        return []
    values = list(map(int, line[len(prefix):].split()))
    start = 4 + 3 * values[2]
    ties = values[start:start + 3 * values[start - 1]]
    qualifiers = []
    for i, seat in enumerate(ties):
        if i % 3 and seat >> 28 == 1:
            league, place = (seat >> 8) & 0xffff, seat & 255
            field = clubs[cids[league]]
            if not 1 <= place <= len(field):
                raise ValueError("invalid state league place: %d:%d" % (league, place))
            qualifiers.append(field[place - 1])
    direct = clubs[cids[29]]
    field = direct + qualifiers
    if len(direct) != 20 or len(qualifiers) != 106 or len(set(field)) != 126:
        raise ValueError("Copa do Brasil requires 20 direct and 106 distinct state places")
    extra = [team for team in clubs[cids[163]] if team not in field][:2]
    if len(set(extra)) != 2:
        raise ValueError("missing Serie B wild cards")
    return ["big 31 %d %s" % (league, " ".join(map(str, teams))) for league, teams in
            [(29, direct), (735, qualifiers[:53]), (735, qualifiers[53:]), (163, extra)]]


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("--"):
        print(__doc__)
        return 1
    game = Path(a[0])
    world = (game / WORLD).read_text(encoding="utf-8")
    cups = kcup_lines(world)
    if not cups:
        import fl27_carabao_kcup
        cups = kcup_lines(fl27_carabao_kcup.LINE)
        print("no kcup line in the world: the Carabao's of fl27_carabao_kcup.py")
    cids = reg_cids(pesdb.wesys_unpack((game / PESDB / "CompetitionRegulation.bin").read_bytes()))
    clubs = comp_clubs(pesdb.wesys_unpack((game / PESDB / "CompetitionEntry.bin").read_bytes()))
    lines, said = big_lines(cups, cids, clubs)
    brazil = brazil_lines(world, cids, clubs)
    if brazil:
        lines.extend(brazil)
        print("Copa do Brasil: 128 (20 + 106 + 2)")
    for cup, n, per in said:
        print("cup reg %d: %d club(s) (%s)%s" % (cup, n, ", ".join("league %d: %d" % p for p in per),
                                                  "; over %d, the rest go to a second regulation" % REG_MAX if n > REG_MAX else ""))
    text = "# fl27_cupmode_big.py: big <cup reg> <league reg> <team id> ... (Cup mode clubs of the kcup cups)\n" + "\n".join(lines) + "\n"
    if "--apply" not in a:
        print("(sin aplicar) %d line(s)" % len(lines))
        return 0
    out = game / OUT
    if out.exists():
        backup = Path(r"D:\FL27-backups\cupbig-%s" % time.strftime("%Y%m%d-%H%M%S"))
        backup.mkdir(parents=True)
        shutil.copy2(out, backup / out.name)
    out.write_bytes(text.encode("utf-8"))
    print("written %s: %d line(s)" % (out, len(lines)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
