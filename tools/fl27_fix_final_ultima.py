"""Pone la final como último cruce en las copas FL27 que la tenían antes del tercer puesto.

fl26swiss guarda como campeón al ganador del último cruce de la copa. Se intercambian los dos
últimos cruces y se corrigen todas las referencias a ellos (`sline` tcup y keep). Se puede
ejecutar varias veces. Sin --apply no escribe nada.

    python tools/fl27_fix_final_ultima.py --root <mundo livecpk> --modules <modules> [--apply]
"""
import argparse
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from fl27_copas_pendientes import World

TCUP, KEEP = "sline fl26_swiss_tcup ", "sline fl26_swiss_keep "
WINNER, LOSER = 2, 3


def read_cup(values):
    """(index of the first tie value, ties)"""
    rounds = values[3]
    count_at = 4 + 3 * rounds
    first = count_at + 1
    return first, [values[first + 3 * i:first + 3 * i + 3] for i in range(values[count_at])]


def swapped_cups(lines):
    """{regulation: ties} of the cups whose last tie is the third place and the one before it the final"""
    found = {}
    for line in lines:
        if line.startswith(TCUP):
            values = [int(v) for v in line.split()[2:]]
            _, ties = read_cup(values)
            last_round = values[3] - 1
            if (len(ties) > 1 and ties[-1][0] == ties[-2][0] == last_round
                    and all(s >> 28 == LOSER for s in ties[-1][1:])
                    and all(s >> 28 == WINNER for s in ties[-2][1:])):
                found[values[0]] = len(ties)
    return found


def remap(source, owner, cups):
    if source >> 28 not in (WINNER, LOSER):
        return source
    cup = (source >> 8) & 0xffff
    target = cup or owner
    if target not in cups:
        return source
    tie, count = source & 0xff, cups[target]
    if tie == count - 1:
        return source - 1
    if tie == count - 2:
        return source + 1
    return source


def fix(lines):
    cups = swapped_cups(lines)
    out, references = [], 0
    for line in lines:
        if not line.startswith((TCUP, KEEP)):
            out.append(line)
            continue
        words = line.split()
        values = [int(v) for v in words[2:]]
        owner = values[0]
        if line.startswith(TCUP):
            first, ties = read_cup(values)
            positions = [first + 3 * i + side for i in range(len(ties)) for side in (1, 2)]
            positions += range(first + 3 * len(ties), len(values))
        else:
            positions = range(2, len(values))
        new = list(values)
        for p in positions:
            new[p] = remap(values[p], owner, cups)
            references += new[p] != values[p]
        if line.startswith(TCUP) and owner in cups:
            a = first + 3 * (cups[owner] - 2)
            new[a:a + 3], new[a + 3:a + 6] = new[a + 3:a + 6], new[a:a + 3]
        out.append(" ".join(words[:2] + [str(v) for v in new]))
    return out, cups, references


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--modules", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--backups", default="D:/FL27-backups")
    a = ap.parse_args()
    w = World(a.root)
    lines, cups, references = fix(w.lines)
    for rid in cups:
        print("  %4d %s" % (rid, w.reg_name(rid)))
    print("copas corregidas: %d; referencias actualizadas: %d" % (len(cups), references))
    if not cups:
        return
    assert not swapped_cups(lines)
    if not a.apply:
        print("simulación: no se ha escrito nada")
        return
    modules = Path(a.modules)
    backup = Path(a.backups) / ("final-ultima-" + time.strftime("%Y%m%d-%H%M%S"))
    backup.mkdir(parents=True)
    shutil.copy2(w.root / "fl26world.txt", backup / "fl26world.txt")
    if (modules / "fl26world.txt").exists():
        shutil.copy2(modules / "fl26world.txt", backup / "modules-fl26world.txt")
    text = (w.eol.join(lines) + w.eol).encode("utf-8")
    (w.root / "fl26world.txt").write_bytes(text)
    if (modules / "fl26world.txt").exists():
        (modules / "fl26world.txt").write_bytes(text)
    print("guardado. respaldo:", backup)


if __name__ == "__main__":
    main()
