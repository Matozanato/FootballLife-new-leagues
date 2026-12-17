# -*- coding: utf-8 -*-
"""Fix the Brazilian state/regional cups 701-709 in the Fusion world and
fill the empty master entries of cups 713 and 724.

    python tools/fl27_brasil_cups.py <game dir> <stage dir>

The cups 701-709 (Nordeste, Paulista, Rio, Mineiro, Parana, Santa Catarina, Rio
Grande do Sul, Pernambuco, Fares Lopes) read their field from
`entry=675:1,...` - regulation 675 is the Euro groups master - or from
invited `clubs=` ids that belong to no league of this world (83xxx ids present
in Team.bin but in no CompetitionEntry, plus team 45 repeated), so their
fields can never be filled (fl26swiss ccup_fill_one: "team %u is not in any
league of this season"). This stage variant instead takes the field from the
state league table (entry=<state reg>:<place>), the same way the per-state
cups 710-733 already do, and drops the invitations.

Stage only: writes <stage>/modules/fl26world.txt, <stage>/fusion/fl26world.txt
and <stage>/pesdb/*.bin. Deploy with a backup; do not apply to a world already
staged by the same run (the lines are rebuilt from the installed ones, so a
second run is a no-op in practice). The masters of 713 (Copa Amazonas) and 724
(Copa Parana) had no CompetitionEntry rows at all; they receive the top eight
of their state league, like their sibling cups.
"""
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fl27_cupmode_big import PESDB, WORLD, comp_clubs, pesdb, reg_cids

NE = [1568, 1571, 1572, 1581, 1576, 1583, 1584, 1586, 1591]  # AL BA CE PB MA PE PI RN SE


def places(reg, upto=8):
    return ",".join("%d:%d" % (reg, p) for p in range(1, upto + 1))


FIELD = {
    701: ",".join(["%d:1" % r for r in NE] + ["%d:2" % r for r in NE[:7]]),
    702: places(1592),   # Paulista <- Campeonato Paulista
    703: places(1585),   # Rio      <- Carioca
    704: places(1579),   # Mineiro  <- Mineiro
    705: places(1582),   # Parana   <- Paranaense
    706: places(1590),   # Santa Catarina <- Catarinense
    707: places(1589),   # Rio Grande do Sul <- Gaucho
    708: places(1583),   # Pernambuco <- Pernambucano
    709: places(1572),   # Fares Lopes <- Cearense
}
MASTERS = {713: 1570, 724: 1582}   # empty master -> top eight of this state league


def fix_world(raw):
    lines = raw.decode("utf-8").splitlines()
    sizes = {}
    for line in lines:
        m = re.match(r"league (\d+) .* clubs=(\d+)", line)
        if m:
            sizes[int(m.group(1))] = int(m.group(2))
    for reg, entry in FIELD.items():
        prefix = "ccup %d " % reg
        rows = [l for l in lines if l.startswith(prefix)]
        if len(rows) != 1:
            raise ValueError("ccup %d: %d rows" % (reg, len(rows)))
        words = [w for w in rows[0].split(" ") if not w.startswith("clubs=")]
        words = ["entry=" + entry if w.startswith("entry=") else w for w in words]
        if not any(w.startswith("entry=") for w in words):
            raise ValueError("ccup %d has no entry=" % reg)
        lines[lines.index(rows[0])] = " ".join(words)
    for reg, entry in FIELD.items():
        for part in entry.split(","):
            lg, pos = map(int, part.split(":"))
            if sizes.get(lg, 0) < pos:
                raise ValueError("league %d has %d clubs, place %d asked" % (lg, sizes.get(lg, 0), pos))
    for reg in FIELD:
        row = next(l for l in lines if l.startswith("ccup %d " % reg))
        assert "clubs=" not in row and "675:" not in row.split("entry=")[1].split(" ")[0], reg
    sep = "\r\n" if b"\r\n" in raw else "\n"
    return (sep.join(lines) + sep).encode("utf-8")


def main(argv):
    game = Path(argv[1])
    stage = Path(argv[2])
    db = game / PESDB
    for name, src in (("modules", game / WORLD), ("fusion", db.parents[2] / "fl26world.txt")):
        out = stage / name
        out.mkdir(parents=True, exist_ok=True)
        (out / "fl26world.txt").write_bytes(fix_world(src.read_bytes()))
        print(name, "ok")
    out = stage / "pesdb"
    out.mkdir(parents=True, exist_ok=True)
    for name in ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"):
        (out / name).write_bytes((db / name).read_bytes())
    raw = bytearray(pesdb.wesys_unpack((out / "CompetitionEntry.bin").read_bytes()))
    regs = (db / "CompetitionRegulation.bin").read_bytes()
    cids = reg_cids(pesdb.wesys_unpack(regs))
    clubs = comp_clubs(bytes(raw))
    rows = list(struct.iter_unpack("<III", bytes(raw)))
    rowid = max(r[1] for r in rows) + 1
    for reg, src in MASTERS.items():
        cid = cids[reg]
        if clubs.get(cid):
            print("master %d already has %d clubs" % (reg, len(clubs[cid])))
            continue
        for slot, team in enumerate(clubs[cids[src]][:8], 1):
            raw += pesdb.entry_pack(team, rowid, cid, slot)
            rowid += 1
        print("master %d: 8 entries from league %d" % (reg, src))
    (out / "CompetitionEntry.bin").write_bytes(pesdb.wesys_pack(bytes(raw)))
    again = comp_clubs(pesdb.wesys_unpack((out / "CompetitionEntry.bin").read_bytes()))
    for reg, src in MASTERS.items():
        assert again[cids[reg]] == clubs[cids[src]][:8], reg
    print("pesdb ok")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))