"""python tools/_free.py [--game DIR] -> espacio libre de los topes instalados.

Lee los modulos de Sider (fl26caps, fl26slots250) y las tablas del mundo. No abre el juego.
"""
import argparse, re
from pathlib import Path

import fl26world
import pesdb
from fl27_cupmode_big import PESDB, WORLD


def header(path):
    with path.open(encoding="utf8", errors="replace") as f:
        return f.read(4096)


def caps(game):
    h = header(game / "SiderAddons/modules/fl26caps.lua")
    m = re.search(r"Caps:\s+teams=(\d+) coaches=(\d+) regulations=(\d+) players=(\d+)", h)
    if not m:
        raise SystemExit("fl26caps.lua: no Caps line")
    return dict(zip(("teams", "coaches", "regulations", "players"), map(int, m.groups())))


def slots(game):
    h = header(game / "SiderAddons/modules/fl26slots250.lua")
    m = re.search(r"competition slots 123 -> (\d+)", h)
    if not m:
        raise SystemExit("fl26slots250.lua: no slot count")
    return int(m[1])


def records(game, table):
    raw = pesdb.wesys_unpack((game / PESDB / (table + ".bin")).read_bytes())
    n, rem = divmod(len(raw), pesdb.REC[table])
    if rem:
        raise SystemExit(f"{table}: {rem} bytes sobrantes")
    return n


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--game", type=Path, default=Path(r"D:/SP Football Life 2027 - copia (2)"))
    g = ap.parse_args().game
    c = caps(g)
    _, leagues = fl26world.read_world(g / WORLD)
    total = slots(g)
    text = (g / WORLD).read_text(encoding="utf8")
    used_slots = {league["slot"] for league in leagues if "slot" in league} - {123}
    mapped = {int(pair.split(":")[0])
              for line in text.splitlines() if line.startswith("confgroups ")
              for field in line.split() if field.startswith("slots=")
              for pair in field[6:].split(",") if pair} - {123}
    served = {int(s) for s in re.findall(r"(?m)^serveslot\s+(\d+)", text)}
    occupied = used_slots | mapped | served
    if occupied & {5, 6}:
        raise SystemExit("Classic Teams: conflicto con los slots nativos 5/6")
    first = max(occupied | {123, 257}) + 1
    if first > total:
        raise SystemExit("Slot fuera de la capacidad instalada")
    rows = [
        ("Equipos", records(g, "Team"), c["teams"]),
        ("Regulaciones", records(g, "CompetitionRegulation"), c["regulations"]),
        ("Jugadores", records(g, "Player"), c["players"]),
    ]
    print(f"{'Recurso':24}{'Uso':>9}{'Tope':>9}{'Libre':>9}{'Uso %':>8}")
    for name, used, cap in rows:
        print(f"{name:24}{used:9}{cap:9}{cap-used:9}{100*used/cap:7.1f}%")
    print(f"Slots: {len(used_slots)} distintos en ligas, {len(mapped)} mapeados, 123 reservado")
    if first < total:
        print(f"Tramo libre continuo: {first}..{total-1} ({total-first} slots); no incluye huecos anteriores")
    print("Solo capacidad. Partidos, rondas y tablas de fase no se miden sin una temporada.")


if __name__ == "__main__":
    main()
