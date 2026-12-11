"""Native clubs that play nothing take the place of their copy, and leagues short of clubs are completed.

    python tools/fl27_native_swap.py --root <livecpk world> [--apply]

The fused FL27 world has game clubs (ids below 0x10000, real squads, kits and faces) that are in
no competition, while a copy of the same club built later plays their league, most of them with
a squad of filler names. Every pair in PAIRS hands all the copy's CompetitionEntry rows to the
native (same row id, competition and order) and its team id in the world's lines (fans, draws,
joins); the native keeps its own squad and the copy is left playing nothing. OTHERS does the
same for clubs built twice outside the game's own: the one in no competition has a real squad
and the one playing has filler names only (checked against fillernames' pools). ADD puts orphan
clubs with a real squad into a league that has fewer clubs than it should and updates the
league's regulation and its clubs= count. A pair already swapped, or a club already added, is
skipped, so a second run writes nothing. Backs up before writing.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fillernames
import mkleague as M
import pesdb
import playeredit as E

PAIRS = {
    134: 81763, 199: 81722, 1216: 81744, 1261: 66486, 1262: 68797, 1264: 66808, 1265: 66809,
    1706: 81758, 1733: 81711, 1756: 81738, 1778: 66810, 1782: 66811, 2092: 81721, 2216: 69668,
    2283: 77688, 2287: 69666, 2502: 65772, 2525: 81702, 2659: 70136, 4326: 81697, 4347: 81723,
    4965: 81759, 5242: 81734, 5288: 81739, 5325: 81755, 5458: 70134, 9030: 81669, 9033: 81670,
}
OTHERS = {
    82900: 66475, 82909: 80562, 83315: 66889, 83316: 66890, 83415: 68149,
    83421: 66449, 83422: 66455, 83423: 66448, 83424: 66453,
    83377: 73552, 83379: 73554, 83383: 66614, 83384: 66624, 83385: 66622,
}
ADD = {265: (82891, 82892, 82893)}
MIN_SQUAD = 16
FILLER = 0.95
FIRSTS = {fillernames.key(n).split()[0] for pool in fillernames.FIRSTS.values() for n in pool}
LASTS = {fillernames.key(n).split()[-1] for pool in fillernames.LASTS.values() for n in pool}
T_ID, T_NATIONAL = 0x08, 0x53
NATIVE_END = 0x10000
ORDER_LIMIT = 64


def u32(b, o):
    return int.from_bytes(b[o:o + 4], "little")


def filler_share(names):
    """the share of names a filler could have: first word and last word from fillernames' pools"""
    keys = [fillernames.key(n).split() for n in names]
    hits = [k for k in keys if len(k) >= 2 and k[0] in FIRSTS and k[-1] in LASTS]
    return len(hits) / len(keys) if keys else 0.0


def plan_pairs(pairs, entries, squads, nationals, native=True):
    """(todo, done): the pairs to swap, and the clubs whose swap is already in the entries.
    entries is [{team, rowid, comp, slot}], squads {tid: players}; raises on a pair that
    cannot be swapped safely (with native, on a club that is not the game's own)"""
    playing = {}
    for e in entries:
        playing.setdefault(e["team"], []).append(e)
    todo, done = {}, []
    for club, copy in sorted(pairs.items()):
        if native and club >= NATIVE_END:
            raise SystemExit("%d no es un club nativo" % club)
        if club in nationals:
            raise SystemExit("%d es una selección" % club)
        if squads.get(club, 0) < MIN_SQUAD:
            raise SystemExit("%d tiene %d jugadores: no puede jugar una liga" % (club, squads.get(club, 0)))
        if club in playing and copy not in playing:
            done.append(club)
            continue
        if club in playing:
            raise SystemExit("%d ya juega competiciones y la copia %d también" % (club, copy))
        if copy not in playing:
            raise SystemExit("la copia %d no juega nada" % copy)
        todo[club] = copy
    return todo, done


def check_filler(todo, names):
    """raises unless every club of todo has a real squad and its copy only filler names;
    names is {tid: [player names]}"""
    for club, copy in todo.items():
        mine, theirs = filler_share(names.get(club, [])), filler_share(names.get(copy, []))
        if mine >= FILLER or theirs < FILLER:
            raise SystemExit("%d (relleno %.2f) no tiene más plantilla real que su copia %d (relleno %.2f)"
                             % (club, mine, copy, theirs))


def swap_entries(raw, todo):
    """the CompetitionEntry bytes with every row of a copy given to its native; the rows moved"""
    by_copy = {c: n for n, c in todo.items()}
    out, moved = bytearray(), 0
    for o in range(0, len(raw), M.ENT):
        e = pesdb.entry_rows(bytes(raw[o:o + M.ENT]))[0]
        if e["team"] in by_copy:
            out += pesdb.entry_pack(by_copy[e["team"]], e["rowid"], e["comp"], e["slot"])
            moved += 1
        else:
            out += raw[o:o + M.ENT]
    return out, moved


def plan_adds(add, entries, squads):
    """{cid: [tids]} still to add; raises on a club that plays elsewhere or has no squad"""
    playing = {}
    for e in entries:
        playing.setdefault(e["team"], set()).add(e["comp"])
    out = {}
    for cid, tids in sorted(add.items()):
        for t in tids:
            if cid in playing.get(t, ()):
                continue
            if t in playing:
                raise SystemExit("%d ya juega otras competiciones" % t)
            if squads.get(t, 0) < MIN_SQUAD:
                raise SystemExit("%d tiene %d jugadores" % (t, squads.get(t, 0)))
            out.setdefault(cid, []).append(t)
    return out


def add_entries(raw, adds):
    """the CompetitionEntry bytes with the clubs appended after each league's last order;
    {cid: clubs now in it}"""
    raw = bytearray(raw)
    rows = pesdb.entry_rows(bytes(raw))
    next_eid = max((e["rowid"] for e in rows), default=0) + 1
    sizes = {}
    for cid, tids in sorted(adds.items()):
        mine = [e for e in rows if e["comp"] == cid]
        last = max((e["slot"] for e in mine), default=0)
        if last + len(tids) >= ORDER_LIMIT:
            raise SystemExit("la liga %d pasaría de %d puestos" % (cid, ORDER_LIMIT - 1))
        for k, t in enumerate(tids):
            raw += pesdb.entry_pack(t, next_eid, cid, last + k + 1)
            next_eid += 1
        sizes[cid] = len(mine) + len(tids)
    return raw, sizes


def set_reg_teams(regs, sizes):
    """the regulation bytes with the league row (type 4) of every cid set to its new size"""
    regs = bytearray(regs)
    for cid, n in sizes.items():
        found = [o for o in range(0, len(regs), M.REG) if M.reg_cid(regs, o) == cid and regs[o + M.R_TYPE] == 4]
        if len(found) != 1:
            raise SystemExit("la competición %d tiene %d regulaciones de liga" % (cid, len(found)))
        regs[found[0] + M.R_TEAMS] = n
    return regs


def swap_world(lines, todo, sizes):
    """the world lines with each copy's id given to its native (league lines carry no team ids)
    and clubs= of each grown league; (lines, tokens replaced)"""
    by_copy = {str(c): str(n) for n, c in todo.items()}
    pat = re.compile(r"(?<!\d)(%s)(?!\d)" % "|".join(sorted(by_copy, key=len, reverse=True))) if by_copy else None
    out, hits = [], 0
    for line in lines:
        if line.startswith("league "):
            for cid, n in sizes.items():
                if " cid=%d " % cid in line:
                    line = re.sub(r" clubs=\d+ ", " clubs=%d " % n, line)
        elif pat:
            line, k = pat.subn(lambda m: by_copy[m.group(1)], line)
            hits += k
        out.append(line)
    for cid in sizes:
        if not any(l.startswith("league ") and " cid=%d " % cid in l for l in out):
            raise SystemExit("la liga %d no está en el mundo" % cid)
    return out, hits


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--backup", default="D:/FL27-backups")
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    wf = root / "fl26world.txt"
    module_wf = root.parent.parent / "modules/fl26world.txt"

    names = ("Team", "Player", "PlayerAssignment", "CompetitionRegulation", "CompetitionEntry")
    packed = {n: (db / (n + ".bin")).read_bytes() for n in names}
    raw = {n: bytearray(pesdb.wesys_unpack(packed[n])) for n in names}
    team, assign = raw["Team"], raw["PlayerAssignment"]
    nationals = {u32(team, o + T_ID) for o in range(0, len(team), E.T_REC) if team[o + T_NATIONAL] & 0x80}
    tname = {u32(team, o + T_ID): pesdb.cstr(bytes(team[o + 0x170:o + 0x170 + 70])) for o in range(0, len(team), E.T_REC)}
    squads, members = {}, {}
    for o in range(0, len(assign), E.A_REC):
        t = u32(assign, o + E.A_TID)
        squads[t] = squads.get(t, 0) + 1
        members.setdefault(t, []).append(u32(assign, o + E.A_PID))

    data = wf.read_bytes()
    if module_wf.exists() and module_wf.read_bytes() != data:
        raise SystemExit("los dos fl26world.txt no son iguales: no se toca nada")
    bom = data[:3] == b"\xef\xbb\xbf"
    eol = "\r\n" if b"\r\n" in data else "\n"
    lines = data.decode("utf-8-sig").splitlines()

    entries = pesdb.entry_rows(bytes(raw["CompetitionEntry"]))
    todo, done = plan_pairs(PAIRS, entries, squads, nationals)
    others, others_done = plan_pairs(OTHERS, entries, squads, nationals, native=False)
    wanted = {t for pair in others.items() for t in pair}
    pids = {p for t in wanted for p in members.get(t, [])}
    player = raw["Player"]
    pname = {}
    for o in range(0, len(player), E.P_REC):
        pid = u32(player, o + E.P_ID)
        if pid in pids:
            pname[pid] = E.cstr(player[o + E.P_NAME:o + E.P_NAME + E.P_NAME_LEN]).strip()
    check_filler(others, {t: [pname.get(p, "") for p in members.get(t, [])] for t in wanted})
    if set(todo) & set(others) or set(todo.values()) & set(others.values()):
        raise SystemExit("PAIRS y OTHERS comparten clubes")
    todo.update(others)
    done += others_done
    adds = plan_adds(ADD, entries, squads)
    for native, copy in todo.items():
        comps = sorted({(e["comp"], e["slot"]) for e in entries if e["team"] == copy})
        print("%5d %-28s <- %5d %-28s %s" % (native, tname.get(native, "?")[:28], copy, tname.get(copy, "?")[:28], comps))
    for native in done:
        print("%5d %s: ya está en el sitio de su copia" % (native, tname.get(native, "?")))
    ents, moved = swap_entries(raw["CompetitionEntry"], todo)
    ents, sizes = add_entries(ents, adds)
    for cid, tids in adds.items():
        print("liga %d: + %s -> %d clubes" % (cid, ", ".join("%d %s" % (t, tname.get(t, "?")) for t in tids), sizes[cid]))
    regs = set_reg_teams(raw["CompetitionRegulation"], sizes)
    lines, hits = swap_world(lines, todo, sizes)
    print("\n%d pares | %d entradas pasadas al nativo | %d ids cambiadas en el mundo | %d clubes añadidos"
          % (len(todo), moved, hits, sum(len(t) for t in adds.values())))
    if not todo and not adds:
        print("nada que hacer")
        return
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return

    bak = Path(a.backup) / ("nativos-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    for n in ("CompetitionRegulation", "CompetitionEntry"):
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    shutil.copy2(wf, bak / "fl26world.txt")
    if module_wf.exists():
        shutil.copy2(module_wf, bak / "modules-fl26world.txt")
    for n, body in (("CompetitionEntry", ents), ("CompetitionRegulation", regs)):
        out = pesdb.wesys_pack(bytes(body), packed[n][:3])
        if pesdb.wesys_unpack(out) != bytes(body):
            raise SystemExit("%s no sobrevive el empaquetado" % n)
        (db / (n + ".bin")).write_bytes(out)
    text = (eol.join(lines) + eol).encode("utf-8-sig" if bom else "utf-8")
    wf.write_bytes(text)
    if module_wf.exists():
        module_wf.write_bytes(text)
    print("escrito. respaldo:", bak)


if __name__ == "__main__":
    main()
