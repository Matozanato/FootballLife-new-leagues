"""Carabao Cup (92 clubs) and Copa do Brasil (126 clubs) of FL27 as tcups.

Carabao Cup, the format of nissindiaz's PR #156: round 1 for the 72 clubs below the Premier
League, round 2 adds the 12 Premier League clubs outside Europe (9th-20th), round 3 the 8 in
Europe, two-legged semi-finals. His one-regulation engine (kcup) is not in the installed DLL,
so it runs on the tcup engine, like his Copa Argentina.

Copa do Brasil: the world's 12 regional cups pointed at regulations that do not exist, so
fl26swiss left them out. The same 106 state-league places now play a preliminary cup down to
12, who join the 20 clubs of Serie A in a field of 32 on the game's own regulation 31.

    python tools/fl27_carabao_copa_brasil.py --root <livecpk world> --modules <modules> [--apply]
"""
import argparse
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mkleague as M
import pesdb
from fl27_copas_pendientes import World, build_catalogue, write_catalogue
from fl27_juveniles_aclelite import KNOCKOUT_TEMPLATE, Builder, winner

PREMIER, CHAMPIONSHIP, LEAGUE_ONE, LEAGUE_TWO, NATIONAL = 17, 79, 365, 366, 367
CARABAO_NAME, CARABAO_CODE = "Carabao Cup", "FL_EFLCUP"
CARABAO_DAYS = [[223], [237], [265], [300], [349], [12, 33], [80]]

SERIE_A, BRAZIL_REG, PRELIM_REG = 29, 31, 735
REGIONALS = range(735, 747)
BRAZIL_NAME = "Copa do Brasil"
PRELIM_NAME = "Copa do Brasil - Fase previa"
PRELIM_DAYS = [[63], [70], [77], [84]]
BRAZIL_DAYS = [[154], [160], [166], [172], [178]]


def table(league, position):
    return 0x10000000 | league << 8 | position


def winner_or_loser(tie, cup):
    """the loser takes the place when the winner is already in the round"""
    return winner(tie, cup) | 0x04000000


def halve(level, entrants, ties, count):
    """pairs the first 2*count entrants; returns those still alive after the round"""
    alive = []
    for i in range(count):
        alive.append(winner(len(ties)))
        ties.append((level, entrants[2 * i], entrants[2 * i + 1]))
    return alive + entrants[2 * count:]


def seeded(level, seeds, others, ties):
    """each seed against one of the others, the rest of the others among themselves"""
    alive = []
    for seed, rival in zip(seeds, others):
        alive.append(winner(len(ties)))
        ties.append((level, seed, rival))
    rest = others[len(seeds):]
    return alive + halve(level, rest, ties, len(rest) // 2)


def carabao_ties():
    lower = ([table(CHAMPIONSHIP, p) for p in range(1, 25)] + [table(LEAGUE_ONE, p) for p in range(1, 22)]
             + [table(LEAGUE_TWO, p) for p in range(1, 25)] + [table(NATIONAL, p) for p in range(1, 4)])
    assert len(lower) == 72
    ties = []
    alive = halve(0, [lower[i] for pair in zip(range(36), range(71, 35, -1)) for i in pair], ties, 36)
    alive = seeded(1, [table(PREMIER, p) for p in range(9, 21)], alive, ties)
    alive = seeded(2, [table(PREMIER, p) for p in range(1, 9)], alive, ties)
    for level in range(3, 7):
        alive = halve(level, alive, ties, len(alive) // 2)
    assert len(alive) == 1 and len(ties) == 91
    return ties


def state_places(w):
    places = []
    for rid in REGIONALS:
        line = next((l for l in w.lines if l.startswith("ccup %d " % rid)), None)
        if line is None:
            raise SystemExit("regional cup %d not found" % rid)
        places += [table(int(lg), int(p)) for lg, p in re.findall(r"(\d+):(\d+)", re.search(r" entry=(\S+)", line).group(1))]
    assert len(places) == 106, len(places)
    return places


def prelim_ties(places):
    """106 -> 12 in four rounds"""
    ties = []
    alive = halve(0, places, ties, 53)
    alive = halve(1, alive, ties, 26)
    alive = halve(2, alive, ties, 13)
    alive = halve(3, alive, ties, 2)
    assert len(alive) == 12 and len(ties) == 94
    return ties, alive


def brazil_ties(survivors):
    ties = []
    for i, source in enumerate(survivors):
        ties.append((0, winner_or_loser(source & 0xff, PRELIM_REG), table(SERIE_A, i + 1)))
    for high, low in ((13, 20), (14, 19), (15, 18), (16, 17)):
        ties.append((0, table(SERIE_A, high), table(SERIE_A, low)))
    alive = [winner(i) for i in range(16)]
    for level in range(1, 5):
        alive = halve(level, alive, ties, len(alive) // 2)
    assert len(alive) == 1 and len(ties) == 31
    return ties


def retire(w, rid, code):
    """the old final of 32 stays in the tables but its code no longer reads as a cup of the catalogue"""
    comps = w.comp_offsets()
    offset = comps[M.reg_cid(w.regs, w.reg_offsets()[rid])]
    row = bytearray(w.comp[offset:offset + M.COMP])
    M.put(row, M.CODE_OFF, code, M.COMP - M.CODE_OFF)
    w.comp[offset:offset + M.COMP] = row


def build(w):
    if w.find_code(CARABAO_CODE) is not None:
        raise SystemExit("ya aplicado: %s existe" % CARABAO_CODE)
    b = Builder(w)

    prelim, alive = prelim_ties(state_places(w))
    prelim_cid = M.reg_cid(w.regs, w.reg_offsets()[PRELIM_REG])
    brazil_cid = M.reg_cid(w.regs, w.reg_offsets()[BRAZIL_REG])
    for rid in list(REGIONALS) + [747, BRAZIL_REG]:
        b.drop_lines(rid)
    retire(w, 747, "FL_CBR_OLD")
    b.put_regulation(PRELIM_REG, prelim_cid, KNOCKOUT_TEMPLATE, PRELIM_NAME)
    b.add_cup(PRELIM_REG, PRELIM_NAME, SERIE_A, 60, PRELIM_DAYS, prelim,
              ["Primera ronda", "Segunda ronda", "Tercera ronda", "Cuarta ronda"])
    b.put_regulation(BRAZIL_REG, brazil_cid, KNOCKOUT_TEMPLATE, BRAZIL_NAME)
    b.add_cup(BRAZIL_REG, BRAZIL_NAME, SERIE_A, 150, BRAZIL_DAYS, brazil_ties(alive),
              ["Dieciseisavos de final", "Octavos de final", "Cuartos de final", "Semifinales", "Final"])

    rid = b.free_regulation()
    cid = b.new_competition(CARABAO_CODE, PREMIER)
    b.put_regulation(rid, cid, KNOCKOUT_TEMPLATE, CARABAO_NAME)
    b.add_cup(rid, CARABAO_NAME, PREMIER, 215, CARABAO_DAYS, carabao_ties(),
              ["Primera ronda", "Segunda ronda", "Tercera ronda", "Octavos de final",
               "Cuartos de final", "Semifinales", "Final"])
    return cid, rid


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--modules", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--backups", default="D:/FL27-backups")
    a = ap.parse_args()
    w = World(a.root)
    modules = Path(a.modules)
    catalogue = modules / "fl26cups.txt"
    cid, rid = build(w)
    rows = build_catalogue(w, catalogue.read_text(encoding="utf-8"))
    cups = sum(l.startswith("sline fl26_swiss_tcup ") for l in w.lines)
    assert cups <= 256
    print("Carabao Cup cid=%d reg=%d; tcups %d (max 256); regulaciones %d; catalogo %d filas"
          % (cid, rid, cups, len(w.regs) // M.REG, len(rows)))
    if not a.apply:
        print("simulacion: no se ha escrito nada")
        return
    backup = Path(a.backups) / ("carabao-copa-brasil-" + time.strftime("%Y%m%d-%H%M%S"))
    backup.mkdir(parents=True)
    for path, label in ((w.db / "Competition.bin", "Competition.bin"),
                        (w.db / "CompetitionRegulation.bin", "CompetitionRegulation.bin"),
                        (w.root / "fl26world.txt", "fl26world.txt"),
                        (modules / "fl26world.txt", "modules-fl26world.txt"),
                        (catalogue, "fl26cups.txt")):
        if path.exists():
            shutil.copy2(path, backup / label)
    (w.db / "Competition.bin").write_bytes(pesdb.wesys_pack(bytes(w.comp)))
    (w.db / "CompetitionRegulation.bin").write_bytes(pesdb.wesys_pack(bytes(w.regs)))
    text = (w.eol.join(w.lines) + w.eol).encode("utf-8")
    (w.root / "fl26world.txt").write_bytes(text)
    if (modules / "fl26world.txt").exists():
        (modules / "fl26world.txt").write_bytes(text)
    write_catalogue(catalogue, rows)
    check = World(a.root)
    assert check.comp == w.comp and check.regs == w.regs and check.lines == w.lines, "round-trip"
    print("round-trip correcto. respaldo:", backup)


if __name__ == "__main__":
    main()
