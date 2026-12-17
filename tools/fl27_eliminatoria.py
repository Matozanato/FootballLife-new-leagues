"""Crea una copa de eliminación directa de FL27 con el número de equipos que se quiera.

De 2 a 161 equipos (64avos de final = 128, 32avos = 64). Si no son potencia de dos, juegan una
ronda previa los últimos de la lista y los primeros pasan directos.

Equipos (--equipos, en orden de cabeza de serie, separados por comas):
    17:1-20     puestos 1 a 20 de la tabla de la liga 17
    367:1       puesto 1 de la liga 367
    t:146       el equipo 146

    python tools/fl27_eliminatoria.py --root <mundo livecpk> --modules <modules> ^
        --nombre "Copa de prueba" --liga 17 --equipos 17:1-20,79:1-24,365:1-20 ^
        --inicio 223 --cada 14 [--ida-vuelta semifinales] [--apply]

Sin --apply solo muestra el cuadro. --liga es la liga en cuyo menú aparece. Los días son días
del año (0-364); con --dias se dan uno por ronda, y una ronda de ida y vuelta como 12/33.
"""
import argparse
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mkleague as M
import pesdb
from fl27_copas_pendientes import World, build_catalogue, write_catalogue
from fl27_juveniles_aclelite import KNOCKOUT_TEMPLATE, Builder, fixed, winner

MAX_TIES, MAX_ROUNDS, MAX_CUPS = 160, 8, 256
MAX_TEAMS = MAX_TIES + 1
ROUND_NAMES = {64: "64avos de final", 32: "32avos de final", 16: "Dieciseisavos de final",
               8: "Octavos de final", 4: "Cuartos de final", 2: "Semifinales", 1: "Final"}
TWO_LEGGED = {"64avos": 64, "32avos": 32, "dieciseisavos": 16, "octavos": 8, "cuartos": 4,
              "semifinales": 2, "final": 1}
PRELIMINARY = "Ronda previa"


def parse_entrants(text):
    sources = []
    for part in text.split(","):
        key, _, value = part.strip().partition(":")
        if key == "t":
            sources.append(fixed(int(value)))
            continue
        first, _, last = value.partition("-")
        for position in range(int(first), int(last or first) + 1):
            sources.append(0x10000000 | int(key) << 8 | position)
    if len(set(sources)) != len(sources):
        raise SystemExit("hay equipos repetidos en la lista")
    return sources


def seed_order(size):
    """positions of the seeds in a bracket of `size`, so that 1 and 2 only meet in the final"""
    order = [0]
    while len(order) < size:
        total = 2 * len(order) - 1
        order = [x for seed in order for x in (seed, total - seed)]
    return order


def bracket(sources):
    """(ties, round names, ties of each round)"""
    count = len(sources)
    if not 2 <= count <= MAX_TEAMS:
        raise SystemExit("se admiten de 2 a %d equipos; hay %d" % (MAX_TEAMS, count))
    size = 1
    while size * 2 <= count:
        size *= 2
    extra = count - size
    ties, names, sizes = [], [], []
    field = list(sources)
    if extra:
        playing = field[count - 2 * extra:]
        survivors = []
        for i in range(extra):
            survivors.append(winner(len(ties)))
            ties.append((0, playing[i], playing[-1 - i]))
        field = field[:count - 2 * extra] + survivors
        names.append(PRELIMINARY)
        sizes.append(extra)
    alive = [field[i] for i in seed_order(size)]
    while len(alive) > 1:
        level = len(names)
        following = []
        for i in range(0, len(alive), 2):
            following.append(winner(len(ties)))
            ties.append((level, alive[i], alive[i + 1]))
        names.append(ROUND_NAMES[len(following)])
        sizes.append(len(following))
        alive = following
    assert len(ties) == count - 1
    if len(names) > MAX_ROUNDS:
        raise SystemExit("salen %d rondas; el motor admite %d" % (len(names), MAX_ROUNDS))
    return ties, names, sizes


def schedule(names, sizes, days, start, every, two_legged):
    legs = set()
    for word in filter(None, (w.strip().lower() for w in two_legged.split(","))):
        if word not in TWO_LEGGED:
            raise SystemExit("ronda desconocida en --ida-vuelta: %s" % word)
        legs.add(TWO_LEGGED[word])
    if days:
        rounds = [[int(d) for d in item.split("/")] for item in days.split(",")]
        if len(rounds) != len(names):
            raise SystemExit("--dias necesita %d valores, uno por ronda" % len(names))
        return rounds
    rounds, day = [], start
    for name, size in zip(names, sizes):
        count = 2 if size in legs and name != PRELIMINARY else 1
        rounds.append([(day + k * every) % 365 for k in range(count)])
        day += count * every
    return rounds


def create(w, name, host, sources, rounds, ties, names):
    if host not in w.reg_offsets():
        raise SystemExit("no existe la liga %d" % host)
    regs = w.reg_offsets()
    if any(w.reg_name(r).casefold() == name.casefold() for r in regs):
        raise SystemExit("ya hay una competición que se llama %s" % name)
    cups = sum(l.startswith("sline fl26_swiss_tcup ") for l in w.lines)
    if cups >= MAX_CUPS:
        raise SystemExit("no quedan copas libres (%d)" % MAX_CUPS)
    b = Builder(w)
    rid = b.free_regulation()
    cid = b.new_competition("FL_KO%d_CUP" % rid, host)
    b.put_regulation(rid, cid, KNOCKOUT_TEMPLATE, name)
    fill = (rounds[0][0] - 7) % 365
    b.add_cup(rid, name, host, fill, rounds, ties, names)
    return cid, rid, cups + 1


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True)
    ap.add_argument("--modules", required=True)
    ap.add_argument("--nombre", required=True)
    ap.add_argument("--liga", type=int, required=True)
    ap.add_argument("--equipos", required=True)
    ap.add_argument("--inicio", type=int, default=223)
    ap.add_argument("--cada", type=int, default=14)
    ap.add_argument("--dias", default="")
    ap.add_argument("--ida-vuelta", default="")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--backups", default="D:/FL27-backups")
    a = ap.parse_args()

    sources = parse_entrants(a.equipos)
    ties, names, sizes = bracket(sources)
    rounds = schedule(names, sizes, a.dias, a.inicio, a.cada, a.ida_vuelta)
    print("%s: %d equipos, %d cruces, %d rondas" % (a.nombre, len(sources), len(ties), len(names)))
    for name, size, days in zip(names, sizes, rounds):
        print("  %-22s %3d cruces  día %s" % (name, size, " y ".join(map(str, days))))

    w = World(a.root)
    cid, rid, cups = create(w, a.nombre, a.liga, sources, rounds, ties, names)
    modules = Path(a.modules)
    catalogue = modules / "fl26cups.txt"
    rows = build_catalogue(w, catalogue.read_text(encoding="utf-8"))
    print("competición %d, regulación %d; copas usadas %d de %d" % (cid, rid, cups, MAX_CUPS))
    if not a.apply:
        print("simulación: no se ha escrito nada (añade --apply)")
        return
    backup = Path(a.backups) / ("eliminatoria-" + time.strftime("%Y%m%d-%H%M%S"))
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
    print("creada. respaldo:", backup)


if __name__ == "__main__":
    main()
