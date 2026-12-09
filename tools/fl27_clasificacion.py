"""Cambia cómo se clasifica a una copa continental de FL27. Sin --apply no escribe nada.

Vías (VIA):
    puesto:17:4          4.º de la tabla de la liga 17
    campeon:272          ganador de la copa 272 (Carabao Cup, copa de liga, play-off...)
    subcampeon:272       finalista perdedor de la copa 272
Una plaza de campeón o subcampeón necesita --respaldo LIGA: si ese club ya está clasificado,
pasa el siguiente de esa tabla (normalmente la anual).

Ver:
    --listar                          copas continentales y su número
    --copa 2287 --ver                 plazas de esa copa
    --europa --ver --liga 17          plazas europeas de una liga

Cambiar:
    --copa 2287 --poner 3=campeon:272 --respaldo 30
    --europa --cambiar 17:9=campeon:272 --respaldo 17      (Carabao a la Conference)

Apertura y Clausura (campeón y subcampeón de cada una; el resto, tabla anual):
    --copa 2287 --apertura A --clausura C --anual T --plazas 1,2,3,4,5,6 [--playoffs]
Con --playoffs, A y C son las copas de play-off (pasan sus dos finalistas); sin él, son las
tablas de Apertura y Clausura (pasan los dos primeros).

Siempre hacen falta --root <mundo livecpk> y --modules <modules>.
"""
import argparse
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import mkleague as M
from fl27_copas_pendientes import World

EUROPE = {0: "Champions League", 1: "Europa League", 2: "Conference League", 3: "Libertadores",
          4: "Libertadores, fase previa", 5: "Champions de la AFC"}
RUNNER_UP = 250


def tcup_values(w, rid):
    for line in w.lines:
        if line.startswith("sline fl26_swiss_tcup %d " % rid):
            return [int(v) for v in line.split()[2:]]
    return None


def check_cup(w, rid, runner_up):
    regs = w.reg_offsets()
    if rid not in regs:
        raise SystemExit("no existe la copa %d" % rid)
    values = tcup_values(w, rid)
    if values is None:
        if runner_up:
            raise SystemExit("el juego solo guarda el subcampeón de las copas tcup; %d no lo es" % rid)
        if w.regs[regs[rid] + M.R_TYPE] != 3:
            raise SystemExit("%d (%s) no es una copa" % (rid, w.reg_name(rid)))
        return
    rounds = values[3]
    first = 4 + 3 * rounds
    ties = [values[first + 1 + 3 * i:first + 4 + 3 * i] for i in range(values[first])]
    if ties[-1][0] != rounds - 1 or any(side >> 28 == 3 for side in ties[-1][1:]):
        raise SystemExit("en %s el último cruce no es la final; el juego guardaría otro ganador" % w.reg_name(rid))


def parse_route(w, text):
    """(regulation, place) of a world-file entry: place 0 winner, 250 runner-up, else table position"""
    kind, _, rest = text.partition(":")
    parts = rest.split(":")
    if kind == "puesto" and len(parts) == 2:
        rid, position = int(parts[0]), int(parts[1])
        if rid not in w.reg_offsets() or not 0 < position < 200:
            raise SystemExit("puesto no válido: %s" % text)
        return rid, position
    if kind in ("campeon", "subcampeon") and len(parts) == 1:
        rid = int(parts[0])
        check_cup(w, rid, kind == "subcampeon")
        return rid, 0 if kind == "campeon" else RUNNER_UP
    raise SystemExit("vía desconocida: %s" % text)


def describe(w, rid, place):
    regs = w.reg_offsets()
    name = w.reg_name(rid) if rid in regs else "regulación %d" % rid
    if place == 0:
        return "ganador de %s [%d]" % (name, rid)
    if place == RUNNER_UP:
        return "subcampeón de %s [%d]" % (name, rid)
    if place > 200:
        return "plaza especial %d de %s [%d]" % (place, name, rid)
    return "%d.º de %s [%d]" % (place, name, rid)


def check_fallback(w, league):
    if league is None:
        raise SystemExit("esa plaza necesita --respaldo LIGA")
    if league not in w.reg_offsets() or not 0 < league < 1024:
        raise SystemExit("liga de respaldo no válida: %d (debe ser menor de 1024)" % league)
    return league


class Cup:
    def __init__(self, w, number):
        self.w = w
        self.index = next((i for i, l in enumerate(w.lines) if l.startswith("ccup %d " % number)), None)
        if self.index is None:
            raise SystemExit("no hay copa continental %d (usa --listar)" % number)
        head, mark, self.name = w.lines[self.index].partition(" name=")
        self.mark = mark
        self.tokens = head.split()
        self.entries = [tuple(map(int, e.split(":"))) for e in self.value("entry").split(",")]
        self.alt = {}
        for item in filter(None, self.value("alt").split(",")):
            place, _, rest = item.partition(":")
            self.alt[int(place)] = rest

    def value(self, key):
        return next((t[len(key) + 1:] for t in self.tokens if t.startswith(key + "=")), "")

    def put(self, key, value):
        for i, token in enumerate(self.tokens):
            if token.startswith(key + "="):
                self.tokens[i] = "%s=%s" % (key, value)
                return
        self.tokens.append("%s=%s" % (key, value))

    def set_place(self, number, route, fallback):
        """number counts from 1"""
        if not 1 <= number <= len(self.entries):
            raise SystemExit("la copa tiene las plazas 1 a %d" % len(self.entries))
        i = number - 1
        old = describe(self.w, *self.entries[i])
        self.entries[i] = route
        self.alt.pop(i, None)
        if route[1] in (0, RUNNER_UP):
            self.alt[i] = str(check_fallback(self.w, fallback))
        print("  plaza %d: %s  ->  %s" % (number, old, describe(self.w, *route)))

    def save(self):
        self.put("entry", ",".join("%d:%d" % e for e in self.entries))
        if self.alt or self.value("alt"):
            self.put("alt", ",".join("%d:%s" % (i, self.alt[i]) for i in sorted(self.alt)))
        self.w.lines[self.index] = " ".join(self.tokens) + self.mark + self.name


def half_routes(w, first, second, playoffs):
    routes = []
    for rid in (first, second):
        if playoffs:
            routes += [parse_route(w, "campeon:%d" % rid), parse_route(w, "subcampeon:%d" % rid)]
        else:
            routes += [parse_route(w, "puesto:%d:1" % rid), parse_route(w, "puesto:%d:2" % rid)]
    return routes


def europe_lines(w):
    for i, line in enumerate(w.lines):
        if line.startswith("uefa "):
            yield i, [int(v) for v in line.split()[1:5]]


def change_europe(w, text, fallback):
    old, _, via = text.partition("=")
    league, position = (int(v) for v in old.split(":"))
    found = [(i, v) for i, v in europe_lines(w) if v[0] == league and v[1] == position]
    if not found:
        raise SystemExit("no hay plaza europea %d:%d (usa --europa --ver --liga %d)" % (league, position, league))
    rid, place = parse_route(w, via)
    alt = check_fallback(w, fallback) if place in (0, RUNNER_UP) else 0
    index, values = found[0]
    w.lines[index] = "uefa %d %d %d %d" % (rid, place, values[2], alt)
    print("  %s: %s  ->  %s" % (EUROPE.get(values[2], "competición %d" % values[2]),
                              describe(w, league, position), describe(w, rid, place)))


def save(w, modules, backups):
    backup = Path(backups) / ("clasificacion-" + time.strftime("%Y%m%d-%H%M%S"))
    backup.mkdir(parents=True)
    shutil.copy2(w.root / "fl26world.txt", backup / "fl26world.txt")
    if (modules / "fl26world.txt").exists():
        shutil.copy2(modules / "fl26world.txt", backup / "modules-fl26world.txt")
    text = (w.eol.join(w.lines) + w.eol).encode("utf-8")
    (w.root / "fl26world.txt").write_bytes(text)
    if (modules / "fl26world.txt").exists():
        (modules / "fl26world.txt").write_bytes(text)
    print("guardado. respaldo:", backup)


def main():
    sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", required=True)
    ap.add_argument("--modules", required=True)
    ap.add_argument("--listar", action="store_true")
    ap.add_argument("--ver", action="store_true")
    ap.add_argument("--copa", type=int)
    ap.add_argument("--poner", action="append", default=[])
    ap.add_argument("--europa", action="store_true")
    ap.add_argument("--liga", type=int)
    ap.add_argument("--cambiar", action="append", default=[])
    ap.add_argument("--respaldo", type=int)
    ap.add_argument("--apertura", type=int)
    ap.add_argument("--clausura", type=int)
    ap.add_argument("--anual", type=int)
    ap.add_argument("--plazas", default="")
    ap.add_argument("--playoffs", action="store_true")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--backups", default="D:/FL27-backups")
    a = ap.parse_args()
    w = World(a.root)

    if a.listar:
        for line in w.lines:
            found = re.match(r"ccup (\d+) .*? name=(.*)$", line)
            if found and " comp=" in line:
                places = len(re.search(r" entry=(\S+)", line).group(1).split(","))
                print("%6s  %-34s %d plazas" % (found.group(1), found.group(2), places))
        return
    if a.europa and a.ver:
        for _, (rid, place, comp, alt) in europe_lines(w):
            if a.liga is None or a.liga in (rid, alt):
                print("%-26s %s" % (EUROPE.get(comp, "competición %d" % comp), describe(w, rid, place)))
        return
    if a.copa is not None and a.ver:
        cup = Cup(w, a.copa)
        print(cup.name)
        for i, entry in enumerate(cup.entries):
            extra = "  (respaldo: %s)" % cup.alt[i] if i in cup.alt else ""
            print("  plaza %2d: %s%s" % (i + 1, describe(w, *entry), extra))
        return

    if a.europa:
        if not a.cambiar:
            raise SystemExit("con --europa usa --ver o --cambiar")
        for text in a.cambiar:
            change_europe(w, text, a.respaldo)
    elif a.copa is not None:
        cup = Cup(w, a.copa)
        print(cup.name)
        if a.apertura or a.clausura:
            if not (a.apertura and a.clausura and a.anual and a.plazas):
                raise SystemExit("hacen falta --apertura, --clausura, --anual y --plazas")
            numbers = [int(v) for v in a.plazas.split(",")]
            routes = half_routes(w, a.apertura, a.clausura, a.playoffs)
            routes += [parse_route(w, "puesto:%d:%d" % (a.anual, k)) for k in range(1, len(numbers) + 1)]
            for number, route in zip(numbers, routes):
                cup.set_place(number, route, a.anual)
        elif a.poner:
            for text in a.poner:
                number, _, via = text.partition("=")
                cup.set_place(int(number), parse_route(w, via), a.respaldo)
        else:
            raise SystemExit("usa --ver, --poner o --apertura/--clausura")
        cup.save()
    else:
        raise SystemExit("usa --listar, --copa o --europa")

    if a.apply:
        save(w, Path(a.modules), a.backups)
    else:
        print("simulación: no se ha escrito nada (añade --apply)")


if __name__ == "__main__":
    main()
