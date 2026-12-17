"""Country Classics Siglo XX: eight national teams of legends in one more
Classics league (group 12).

    python tools/fl27_country_xx.py --root <livecpk world> [--apply]

The teams are made from the real classic players already in the world (the
legend sides 900-910), selected by country and position, plus the current
national team keeper where a country has only one legend keeper.  Colombia has
only four 20th-century legends in those sides (Higuita, Cordoba, Valderrama and
Falcao), so its other places come from the current Colombia squad; the seven
other countries are filled with legends.  This is a selection of legends, not
an exact historical XI.

The league is exhibition=1 (like the native classic teams, it does not enter a
Master League season) and every team gets T_POOL=0x07.  The crest is the golden
flag of the existing country Classics team (83635..83648).  The six old club
leagues keep their names; this adds one row, "Country Classics Siglo XX", after
Clubes Clasicos 7/7.

Backs up the tables and both world files under D:/FL27-backups/country-xx-<stamp>
and restores them if verification fails.
"""

import argparse
import collections
import shutil
import struct
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_classic_clubs7 as C
import mkleague as M
import pesdb
import playeredit as E

DEFAULT = Path(r"D:/SP Football Life 2027 - copia (2)/SiderAddons/livecpk/_FL26Fusion")
NEW_CID = 0
NEW_CODE = "FL_COUNTRY_XX"
LEAGUE_NAME = "Country Classics Siglo XX"
SOURCE_CID = 3358
GROUP = 12
T_POOL = C.T_POOL
T_NATIONAL = C.T_NATIONAL

ABBR = {
    "Colombia Siglo XX": "COL",
    "Argentina Siglo XX": "ARG",
    "Brazil Siglo XX": "BRA",
    "España Siglo XX": "ESP",
    "Inglaterra Siglo XX": "ENG",
    "Italia Siglo XX": "ITA",
    "Francia Siglo XX": "FRA",
    "Alemania Siglo XX": "GER",
}

# country: (legend nationality id, current national team id, crest source team,
#           [(group, [exact player names])])
COUNTRIES = {
    "Colombia Siglo XX": (
        148,
        44,
        83638,
        [
            ("GK", ["René Higuita", "Camilo Vargas", "Álvaro Montero"]),
            (
                "DF",
                [
                    "Iván Córdoba",
                    "Davinson Sánchez",
                    "Yerry Mina",
                    "Johan Mojica",
                    "Daniel Muñoz",
                    "Jhon Lucumí",
                    "Willer Ditta",
                ],
            ),
            (
                "MF",
                [
                    "Valderrama",
                    "James Rodríguez",
                    "Jefferson Lerma",
                    "Richard Ríos",
                    "Kevin Castaño",
                    "Jorge Carrascal",
                    "Fernando Quintero",
                ],
            ),
            (
                "FW",
                [
                    "Radamel Falcao",
                    "Luis Díaz",
                    "Jhon Cordoba",
                    "Luis Suárez",
                    "Jhon Arias",
                    "Cucho Hernández",
                ],
            ),
        ],
    ),
    "Argentina Siglo XX": (
        144,
        50,
        83635,
        [
            ("GK", ["Ubaldo Fillol", "Sergio Romero"]),
            (
                "DF",
                [
                    "Roberto Ayala",
                    "Daniel Passarella",
                    "Javier Zanetti",
                    "Walter Samuel",
                    "Gabriel Heinze",
                    "Martín Demichelis",
                    "Fabricio Coloccini",
                ],
            ),
            (
                "MF",
                [
                    "Javier Mascherano",
                    "Redondo",
                    "Juan Sebastián Verón",
                    "Diego Simeone",
                    "Juan Román Riquelme",
                    "Pablo Aimar",
                ],
            ),
            (
                "FW",
                [
                    "Diego Maradona",
                    "Gabriel Batistuta",
                    "Hernán Crespo",
                    "Carlos Tévez",
                    "Claudio Caniggia",
                    "Ariel Ortega",
                    "Gonzalo Higuaín",
                    "Sergio Agüero",
                ],
            ),
        ],
    ),
    "Brazil Siglo XX": (
        146,
        45,
        83636,
        [
            ("GK", ["Dida", "Cláudio Taffarel", "Júlio César"]),
            (
                "DF",
                [
                    "Cafu",
                    "Roberto Carlos",
                    "Aldair",
                    "Lucio",
                    "João Miranda",
                    "Maicon",
                    "Ricardo Rocha",
                ],
            ),
            (
                "MF",
                [
                    "Zico",
                    "Socrates",
                    "Rivaldo",
                    "Ronaldinho G.",
                    "Kaka",
                    "Juninho P.",
                    "Dunga",
                    "Ze Roberto",
                ],
            ),
            ("FW", ["Pele", "Mané Garrincha", "Ronaldo", "Romário", "Bebeto"]),
        ],
    ),
    "España Siglo XX": (
        236,
        7,
        83644,
        [
            ("GK", ["Iker Casillas", "Canizares", "Victor Valdes"]),
            (
                "DF",
                [
                    "Fernando Hierro",
                    "Carles Puyol",
                    "Gerard Piqué",
                    "Sergio Ramos",
                    "Jordi Alba",
                    "Sergi Barjuan",
                    "César Azpilicueta",
                ],
            ),
            (
                "MF",
                [
                    "Xavi Hernández",
                    "Xabi Alonso",
                    "Pep Guardiola",
                    "Luis Enrique",
                    "Cesc Fàbregas",
                    "David Silva",
                    "Santi Cazorla",
                    "Andres Iniesta",
                ],
            ),
            (
                "FW",
                [
                    "Raul González",
                    "David Villa",
                    "Fernando Torres",
                    "Alfredo Di Stefano",
                    "Fernando Morientes",
                ],
            ),
        ],
    ),
    "Inglaterra Siglo XX": (
        204,
        5,
        83647,
        [
            ("GK", ["David Seaman", "Joe Hart"]),
            (
                "DF",
                [
                    "Rio Ferdinand",
                    "John Terry",
                    "Sol Campbell",
                    "Glen Johnson",
                    "Jamie Carragher",
                    "Gary Neville",
                    "Ashley Cole",
                    "Joleon Lescott",
                ],
            ),
            (
                "MF",
                [
                    "Frank Lampard",
                    "Steven Gerrard",
                    "Paul Scholes",
                    "Bobby Charlton",
                    "Paul Gascoigne",
                    "David Beckham",
                    "Bryan Robson",
                    "John Barnes",
                    "James Milner",
                ],
            ),
            ("FW", ["Alan Shearer", "Gary Lineker", "Wayne Rooney", "Michael Owen"]),
        ],
    ),
    "Italia Siglo XX": (
        215,
        12,
        83648,
        [
            ("GK", ["Dino Zoff", "Gianluigi Buffon", "Walter Zenga"]),
            (
                "DF",
                [
                    "Paolo Maldini",
                    "Fabio Cannavaro",
                    "Franco Baresi",
                    "Giuseppe Bergomi",
                    "Alessandro Nesta",
                    "Giacinto Facchetti",
                    "Leonardo Bonucci",
                    "Giorgio Chiellini",
                ],
            ),
            (
                "MF",
                [
                    "Andrea Pirlo",
                    "Demetrio Albertini",
                    "Daniele De Rossi",
                    "Gennaro Gattuso",
                    "Claudio Marchisio",
                    "Dino Baggio",
                ],
            ),
            (
                "FW",
                [
                    "Roberto Baggio",
                    "Alessandro Del Piero",
                    "Francesco Totti",
                    "Giuseppe Meazza",
                    "Christian Vieri",
                    "Filippo Inzaghi",
                ],
            ),
        ],
    ),
    "Francia Siglo XX": (
        208,
        8,
        83645,
        [
            ("GK", ["Fabien Barthez", "Mike Maignan"]),
            (
                "DF",
                [
                    "Lilian Thuram",
                    "Laurent Blanc",
                    "Marcel Desailly",
                    "Bixente Lizarazu",
                    "Philippe Mexès",
                    "Eric Abidal",
                    "Patrice Evra",
                    "Raphaël Varane",
                ],
            ),
            (
                "MF",
                [
                    "Zinédine Zidane",
                    "Michel Platini",
                    "Patrick Vieira",
                    "Claude Makelele",
                    "Didier Deschamps",
                    "Emmanuel Petit",
                    "Youri Djorkaeff",
                    "Robert Pirès",
                ],
            ),
            (
                "FW",
                [
                    "Thierry Henry",
                    "Eric Cantona",
                    "David Trézéguet",
                    "Nicolas Anelka",
                    "Franck Ribéry",
                ],
            ),
        ],
    ),
    "Alemania Siglo XX": (
        210,
        14,
        83642,
        [
            ("GK", ["Oliver Kahn", "Manuel Neuer"]),
            (
                "DF",
                [
                    "Franz Beckenbauer",
                    "Jürgen Kohler",
                    "Philipp Lahm",
                    "Andreas Brehme",
                    "Berti Vogts",
                    "Paul Breitner",
                    "Per Mertesacker",
                    "Mats Hummels",
                ],
            ),
            (
                "MF",
                [
                    "Lothar Matthäus",
                    "Michael Ballack",
                    "Bastian Schweinsteiger",
                    "Bernd Schuster",
                    "Mesut Özil",
                    "Toni Kroos",
                    "Michael Zorc",
                ],
            ),
            (
                "FW",
                [
                    "Gerd Muller",
                    "Miroslav Klose",
                    "Jürgen Klinsmann",
                    "K. Heinz Rummenigge",
                    "Oliver Bierhoff",
                    "Lukas Podolski",
                ],
            ),
        ],
    ),
}


def pname(rec):
    return pesdb.cstr(rec[E.P_NAME : E.P_NAME + E.P_NAME_LEN])


def field(rec, name):
    v = int.from_bytes(rec, "little")
    bit, width, add = E.FIELDS[name]
    return (v >> bit) & ((1 << width) - 1) + add


def group_of(pos):
    if pos == 0:
        return "GK"
    if pos in (1, 2, 3):
        return "DF"
    if pos in (4, 5, 6, 7, 8):
        return "MF"
    return "FW"


def main():
    global NEW_CID
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(DEFAULT))
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    flags = root / "common/render/symbol/flag"

    names, packed, raw = C.load_tables(db)
    team, assign = raw["Team"], raw["PlayerAssignment"]
    comp, regs, ents = (
        raw["Competition"],
        raw["CompetitionRegulation"],
        raw["CompetitionEntry"],
    )
    team_at = {C.u32(team, o + C.T_ID): o for o in range(0, len(team), E.T_REC)}
    if any(
        pesdb.cstr(comp[o + M.CODE_OFF : o + M.COMP]) == NEW_CODE
        for o in range(0, len(comp), M.COMP)
    ):
        raise SystemExit("Country Classics Siglo XX ya existe")

    worlds = C.read_worlds(C.world_files(root))
    if any(
        any(
            line.startswith("league ") and "name=" + LEAGUE_NAME in line
            for line in lines
        )
        for _p, _b, _bom, _eol, lines in worlds
    ):
        raise SystemExit("la liga ya esta en el mundo")

    player_at = {
        C.u32(raw["Player"], o + E.P_ID): o
        for o in range(0, len(raw["Player"]), E.P_REC)
    }
    players = {pid: raw["Player"][o : o + E.P_REC] for pid, o in player_at.items()}
    squad_of = collections.defaultdict(list)
    for o in range(0, len(assign), E.A_REC):
        squad_of[C.u32(assign, o + E.A_TID)].append(C.u32(assign, o + E.A_PID))

    legends = collections.defaultdict(dict)
    for tid in range(900, 911):
        for pid in squad_of.get(tid, []):
            rec = players[pid]
            legends[field(rec, "Nationality")].setdefault(pname(rec), pid)

    chosen = {}
    for country, (fid, nat_tid, crest_src, groups) in COUNTRIES.items():
        seen = set()
        out = []
        for group, list_names in groups:
            for name in list_names:
                pid = next(
                    (p for p in squad_of.get(nat_tid, []) if pname(players[p]) == name),
                    None,
                )
                if pid is None:
                    pid = legends[fid].get(name)
                if pid is None:
                    raise SystemExit("%s: no encuentro a %r" % (country, name))
                if pid in seen:
                    raise SystemExit("%s: repetido %r" % (country, name))
                if pid in {p for _c, _g, p in out}:
                    raise SystemExit("%s: repetido %r" % (country, name))
                rec = players[pid]
                pos = field(rec, "Registered Position")
                if group_of(pos) != group:
                    print(
                        "  aviso: %s %s juega de %s (%d)"
                        % (country, name, group_of(pos), pos)
                    )
                seen.add(pid)
                out.append((group, name, pid))
        if len(out) != 23:
            raise SystemExit("%s: %d jugadores, no 23" % (country, len(out)))
        chosen[country] = (fid, nat_tid, crest_src, out)
        print("%s: 23 jugadores" % country)

    if (
        len({pid for _f, _n, _c, out in chosen.values() for _g, _x, pid in out})
        != 8 * 23
    ):
        raise SystemExit("un jugador esta en dos selecciones")

    worlds = C.read_worlds(C.world_files(root))
    used_slots, used_rids = C.used_resources(worlds)
    classic_slots = []
    for _p, _b, _bom, _eol, lines in worlds:
        for line in lines:
            if line.startswith("league ") and any(
                (" cid=%d " % cid) in line for cid in C.OLD_CIDS
            ):
                m = __import__("re").search(r"\bslot=(\d+)", line)
                if m:
                    classic_slots.append(int(m.group(1)))
    slot_from = max(classic_slots) + 1 if classic_slots else 362
    new_slot = next(s for s in range(slot_from, 6400) if s not in used_slots)
    used_cids = {M.comp_cid(comp, o) for o in range(0, len(comp), M.COMP)} | {
        r["comp"] for r in pesdb.entry_rows(bytes(ents))
    }
    new_cid = next(c for c in range(max(used_cids) + 1, 0xFFFF) if c not in used_cids)
    NEW_CID = new_cid
    used_rids |= {r["id"] for r in pesdb.reg_rows(regs)}
    new_rid = next(r for r in range(max(used_rids) + 1, 65535) if r not in used_rids)

    print("liga: cid %d, reg %d, slot %d" % (new_cid, new_rid, new_slot))
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path("D:/FL27-backups/country-xx-" + stamp)
    bak.mkdir(parents=True)
    for n in names:
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    for p in [x[0] for x in worlds]:
        shutil.copy2(p, bak / (p.parent.name + "-" + p.name))

    new_ids = []
    made = []
    try:
        next_tid = max(team_at) + 1
        next_coach = max(C.u32(team, o + C.T_COACH) for o in team_at.values()) + 1
        next_staff = max(C.u32(team, o + C.T_STAFF) for o in team_at.values()) + 1
        next_eid = (
            max(C.u32(assign, o + E.A_EID) for o in range(0, len(assign), E.A_REC)) + 1
        )

        for k, (country, (fid, nat_tid, crest_src, out)) in enumerate(chosen.items()):
            tid = next_tid + k
            src = team_at[nat_tid]
            rec = bytearray(team[src : src + E.T_REC])
            C.p32(rec, C.T_ID, tid)
            C.p32(rec, C.T_COACH, next_coach + k)
            C.p32(rec, C.T_STAFF, next_staff + k)
            rec[T_POOL] = 0x07
            C.put_names_all(rec, country)
            rec[C.T_ABBR : C.T_ABBR + 3] = ABBR[country].encode("ascii")
            team_at[tid] = len(team)
            team += rec
            for number, (_group, _name, pid) in enumerate(out, 1):
                pack = E.with_shirt((number - 1) << E.ORDER_SHIFT, number)
                assign += struct.pack("<IIII", next_eid, pid, tid, pack)
                next_eid += 1
            for suf in ("_r", "_r_l", "_r_ll"):
                srcf = flags / ("e_%06d%s.png" % (crest_src, suf))
                dst = flags / ("e_%06d%s.png" % (tid, suf))
                if not srcf.exists():
                    raise SystemExit("falta el escudo %s" % srcf)
                shutil.copy2(srcf, dst)
                made.append(dst)
            new_ids.append(tid)

        comp_o = next(
            o for o in range(0, len(comp), M.COMP) if M.comp_cid(comp, o) == SOURCE_CID
        )
        crec = bytearray(comp[comp_o : comp_o + M.COMP])
        crec[M.CID_OFF], crec[M.CID_HI] = new_cid & 0xFF, new_cid >> 8
        C.put_text(crec, M.CODE_OFF, NEW_CODE, M.COMP - M.CODE_OFF)
        comp += crec

        reg_o = next(
            o for o in range(0, len(regs), M.REG) if M.reg_cid(regs, o) == SOURCE_CID
        )
        grec = bytearray(regs[reg_o : reg_o + M.REG])
        grec[M.R_ID : M.R_ID + 2] = new_rid.to_bytes(2, "little")
        grec[M.R_CID], grec[M.R_CID_HI] = new_cid & 0xFF, new_cid >> 8
        grec[M.R_TEAMS] = (grec[M.R_TEAMS] & 0xC0) | (len(new_ids) & 0x3F)
        M.put_names(grec, 0, LEAGUE_NAME)
        regs += grec

        next_ent = max(C.u32(ents, o + M.E_EID) for o in range(0, len(ents), M.ENT)) + 1
        for slot, tid in enumerate(new_ids, 1):
            ents += pesdb.entry_pack(tid, next_ent, new_cid, slot)
            next_ent += 1
        raw["CompetitionEntry"] = ents

        new_line = (
            "league %d cid=%d region=222 country=0 conf=0 slot=%d tier=0 promote=0 "
            "demote=0 clubs=%d legs=1 exhibition=1 kickoff=166 name=%s"
            % (new_rid, new_cid, new_slot, len(new_ids), LEAGUE_NAME)
        )
        for p, data, bom, eol, lines in worlds:
            C.write_world(p, bom, eol, C.patch_world(lines, None, new_line, new_slot))

        for n in names:
            out = pesdb.wesys_pack(bytes(raw[n]), packed[n][:3])
            if pesdb.wesys_unpack(out) != bytes(raw[n]):
                raise SystemExit("%s no sobrevive el empaquetado" % n)
            (db / (n + ".bin")).write_bytes(out)

        verify(root, C.read_worlds(C.world_files(root)), new_ids, chosen)
        print("escrito y verificado. respaldo:", bak)
    except Exception:
        for n in names:
            shutil.copy2(bak / (n + ".bin"), db / (n + ".bin"))
        for p in [x[0] for x in worlds]:
            shutil.copy2(bak / (p.parent.name + "-" + p.name), p)
        for p in made:
            try:
                p.unlink()
            except OSError:
                pass
        raise


def verify(root, worlds, new_ids, chosen):
    db = root / "common/etc/pesdb"
    team = pesdb.load("Team", db)
    comp = pesdb.load("Competition", db)
    regs = pesdb.load("CompetitionRegulation", db)
    ents = pesdb.load("CompetitionEntry", db)
    assign = pesdb.load("PlayerAssignment", db)
    teams = pesdb.team_rows(team)
    rows = [r for r in pesdb.entry_rows(ents) if r["comp"] == NEW_CID]
    if len(rows) != 8 or sorted(r["slot"] for r in rows) != list(range(1, 9)):
        raise AssertionError("entradas de Country Classics Siglo XX")
    if {teams[r["team"]]["name"] for r in rows} != set(chosen):
        raise AssertionError("nombres de los equipos")
    for tid in new_ids:
        t = teams[tid]
        if t["raw"][T_POOL] != 0x07 or not t["raw"][T_NATIONAL] & 0x80:
            raise AssertionError("%d no es clasico nacional" % tid)
        n = sum(
            1
            for o in range(0, len(assign), E.A_REC)
            if C.u32(assign, o + E.A_TID) == tid
        )
        if n != 23:
            raise AssertionError("%d tiene %d jugadores" % (tid, n))
        for suf in ("_r", "_r_l", "_r_ll"):
            if not (
                root / "common/render/symbol/flag" / ("e_%06d%s.png" % (tid, suf))
            ).exists():
                raise AssertionError("escudo %d%s" % (tid, suf))
    if not any(
        "exhibition=1" in l and (" cid=%d " % NEW_CID) in l
        for _p, _b, _bom, _eol, ls in worlds
        for l in ls
    ):
        raise AssertionError("la liga no es exhibition")


if __name__ == "__main__":
    main()
