"""Compara los datos de Fusion con los módulos en disco y los topes de fl26chain.c."""
import argparse
import re
from pathlib import Path

import fl26world
import pesdb
from fl27_cupmode_big import PESDB, WORLD


def audit(game):
    world = game / WORLD
    modules = world.parent
    _, leagues = fl26world.read_world(world)
    sets, homes, playoffs = fl26world.read_groups(world)
    slots = {league["slot"] for league in leagues if "slot" in league}
    grouped = {entry[0] for pair in sets for side in pair for entry in side}
    splits = {int(m[1]) for line in world.read_text(encoding="utf8").splitlines()
              if (m := re.match(r"^split\s+(\d+)", line))}
    totals = {lg["above"]: lg["splittotal"] for lg in leagues
              if "splittotal" in lg and "above" in lg and lg["above"] not in splits}
    for _, up, low, hold, entries in playoffs:
        grouped.update((up, low))
        grouped.update(totals.get(reg, reg) for reg, _ in entries)
        if hold:
            grouped.add(hold[0])
    source = (Path(__file__).parent / "native/fl26chain.c").read_text(encoding="utf8")
    limits = dict(re.findall(r"^#define (MAX_\w+)\s+(\d+)", source, re.M))
    with (modules / "fl26caps.lua").open(encoding="utf8") as f:
        header = f.read(2048)
    caps = dict(re.findall(r"(\w+)=(\d+)", header))
    with (modules / "fl26slots250.lua").open(encoding="utf8") as f:
        capacity = int(re.search(r"Set:\s+slots(\d+)", f.read(2048))[1])

    def records(name):
        raw = pesdb.wesys_unpack((game / PESDB / (name + ".bin")).read_bytes())
        count, remainder = divmod(len(raw), pesdb.REC[name])
        if remainder:
            raise ValueError(f"{name}: {remainder} bytes sobrantes")
        return count

    def row(name, used, cap):
        gap = 2 * used - int(cap)
        print(f"{name:27} {used:9} {2*used:9} {int(cap):9} {max(0, gap):9}")

    print(f"{'Recurso':27} {'Uso':>9} {'Uso x2':>9} {'Tope':>9} {'Faltan':>9}")
    for table, key in (("Team", "teams"), ("CompetitionRegulation", "regulations"), ("Player", "players")):
        row(table, records(table), caps[key])
    row("Slots distintos", len(slots), capacity)
    print(f"Competition: {records('Competition')} filas; slot máximo: {max(slots, default=-1)}")
    print("fl26chain (límites del código, no de una DLL ya cargada):")
    row("Ligas a proteger", len(leagues), limits["MAX_PROTECT"])
    row("Conjuntos", len(sets), limits["MAX_GSETS"])
    row("Ligas conjuntos/playoffs", len(grouped), limits["MAX_GL"])
    row("Playoffs", len(playoffs), limits["MAX_POFF"])
    row("Clubes de origen", sum(map(len, homes.values())), limits["MAX_HOMES"])
    row("Copas de cadena", len(fl26world.chain_cups(leagues)), limits["MAX_CUPS"])
    log = modules.parent / "sider.log"
    if log.exists():
        with log.open(encoding="utf8", errors="replace") as f:
            pairs = [int(m[1]) for line in f if (m := re.search(r"world file -- \d+ leagues, (\d+) chain pair", line))]
        if pairs:
            row("Pares (último log)", pairs[-1], limits["MAX_CHAINS"])
    print("Solo capacidad numérica. No valida ids, calendario, memoria, guardado ni navegación.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--game", type=Path, default=Path("D:/SP Football Life 2027 - copia (2)"))
    audit(parser.parse_args().game)
