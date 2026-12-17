"""Añade un club clásico "AAAA Club" a la carpeta 766 (Clubes Clásicos) del grupo 12.

    python tools/fl27_add_classic_club.py --root <livecpk world> [--apply]

Para "2015 Santa Fe": clona el Independiente Santa Fe actual (id 2657) con
nuevos ids de equipo, entrenador/staff, jugadores y asignaciones; pone el nombre
"2015 Santa Fe" en los 10 huecos de idioma, T_POOL=0x07 (ficha de clásico), la
abreviatura SFE y copia los tres escudos (el club mantiene el mismo escudo
desde 1963).  Añade el id al final de la línea confsubteams 12:0:766:... en los
dos fl26world.txt (livecpk y modules).

Respalda Team/Player/PlayerAssignment y ambos mundos en
D:/FL27-backups/add-classic-santafe-<stamp>, y restaura todo si falla.
"""

import argparse
import collections
import json
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import playeredit as E
import pesdb

GROUP = 12
FOLDER = 766
YEAR = 2015
LABEL = "Santa Fe"
NAME = "2015 Santa Fe"
SOURCE = 2657
ABBR = "SFE"
T_COACH, T_ID, T_STAFF, T_ES, T_EN, T_ABBR, T_POOL = (
    0x00,
    0x08,
    0x0C,
    0x9E,
    0x170,
    0x372,
    0x4F,
)
NAME_LEN = 70
TABLES = ("Team", "Player", "PlayerAssignment")
SUFS = (("_r", 128), ("_r_l", 256), ("_r_ll", 512))


def u32(b, o):
    return int.from_bytes(b[o : o + 4], "little")


def p32(b, o, v):
    b[o : o + 4] = v.to_bytes(4, "little")


def put_text(b, o, s, n):
    enc = s.encode("utf-8")
    if len(enc) >= n:
        raise SystemExit("texto demasiado largo: %r" % s)
    b[o : o + n] = enc + bytes(n - len(enc))


def put_names_all(rec, label):
    for k in range(10):
        put_text(rec, T_ES + k * NAME_LEN, label, NAME_LEN)


def world_paths(root):
    module_wf = root.parent.parent / "modules/fl26world.txt"
    return [root / "fl26world.txt"] + ([module_wf] if module_wf.exists() else [])


def read_worlds(paths):
    out = []
    for p in paths:
        data = p.read_bytes()
        bom = data[:3] == b"\xef\xbb\xbf"
        eol = "\r\n" if b"\r\n" in data else "\n"
        out.append((p, bom, eol, data.decode("utf-8-sig").splitlines()))
    return out


def folder_ids(lines):
    for l in lines:
        if not l.startswith("confsubteams "):
            continue
        for g, c, f, ids in re.findall(
            r"(\d+):(\d+):(\d+):([\d,]+)", l.split(None, 1)[1]
        ):
            if int(g) == GROUP and int(f) == FOLDER:
                return [int(x) for x in ids.split(",") if x]
    raise SystemExit("no esta la lista confsubteams 12:0:%d" % FOLDER)


def patch_world(lines, tid):
    out = list(lines)
    hit = 0
    for i, l in enumerate(out):
        if not l.startswith("confsubteams "):
            continue
        new = re.sub(
            r"(?<!\d)12:0:766:([\d,]+)",
            lambda m: "12:0:766:" + m.group(1) + "," + str(tid),
            l,
            count=1,
        )
        if new != l:
            out[i] = new
            hit += 1
    if hit != 1:
        raise SystemExit("confsubteams 12:0:766 encontrado %d veces" % hit)
    return out


def png_rgba8(path):
    b = Path(path).read_bytes()[:26]
    return len(b) >= 26 and b[:8] == b"\x89PNG\r\n\x1a\n" and b[24] == 8 and b[25] == 6


def verify(root, raw_old, worlds_old, tid, next_pid, next_peid, squad):
    db = root / "common/etc/pesdb"
    flag = root / "common/render/symbol/flag"
    team = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    player = pesdb.wesys_unpack((db / "Player.bin").read_bytes())
    assign = pesdb.wesys_unpack((db / "PlayerAssignment.bin").read_bytes())
    if team[: len(raw_old["Team"])] != bytes(raw_old["Team"]):
        raise AssertionError("Team.bin modifico filas existentes")
    if player[: len(raw_old["Player"])] != bytes(raw_old["Player"]):
        raise AssertionError("Player.bin modifico filas existentes")
    if assign[: len(raw_old["PlayerAssignment"])] != bytes(raw_old["PlayerAssignment"]):
        raise AssertionError("PlayerAssignment.bin modifico filas existentes")
    if len(team) != len(raw_old["Team"]) + E.T_REC:
        raise AssertionError("Team.bin: tamano inesperado")
    if len(player) != len(raw_old["Player"]) + squad * E.P_REC:
        raise AssertionError("Player.bin: tamano inesperado")
    if len(assign) != len(raw_old["PlayerAssignment"]) + squad * E.A_REC:
        raise AssertionError("PlayerAssignment.bin: tamano inesperado")

    team_at = {u32(team, o + T_ID): o for o in range(0, len(team), E.T_REC)}
    if tid not in team_at:
        raise AssertionError("no esta el equipo %d" % tid)
    rec = team[team_at[tid] : team_at[tid] + E.T_REC]
    if rec[T_POOL] != 0x07:
        raise AssertionError("T_POOL no es clasico: 0x%02x" % rec[T_POOL])
    if pesdb.cstr(rec[T_ES : T_ES + NAME_LEN]) != NAME:
        raise AssertionError("nombre ES: %r" % pesdb.cstr(rec[T_ES : T_ES + NAME_LEN]))
    if pesdb.cstr(rec[T_EN : T_EN + NAME_LEN]) != NAME:
        raise AssertionError("nombre EN: %r" % pesdb.cstr(rec[T_EN : T_EN + NAME_LEN]))
    if bytes(rec[T_ABBR : T_ABBR + 3]) != ABBR.encode("ascii"):
        raise AssertionError("abreviatura inesperada")

    player_at = {u32(player, o + E.P_ID): o for o in range(0, len(player), E.P_REC)}
    arows = [
        o for o in range(0, len(assign), E.A_REC) if u32(assign, o + E.A_TID) == tid
    ]
    if len(arows) != squad:
        raise AssertionError("plantilla nueva %d != %d" % (len(arows), squad))
    pids = [u32(assign, o + E.A_PID) for o in arows]
    eids = [u32(assign, o + E.A_EID) for o in arows]
    if sorted(pids) != list(range(next_pid, next_pid + squad)):
        raise AssertionError("ids de jugador nuevos inesperados")
    if sorted(eids) != list(range(next_peid, next_peid + squad)):
        raise AssertionError("ids de asignacion nuevos inesperados")
    if any(p not in player_at for p in pids):
        raise AssertionError("falta algun Player.bin nuevo")

    for suf, px in SUFS:
        p = flag / ("e_%06d%s.png" % (tid, suf))
        if not p.exists():
            raise AssertionError("falta escudo %s" % p)
        if not png_rgba8(p):
            raise AssertionError("escudo no RGBA8: %s" % p)
        with open(p, "rb") as f:
            hdr = f.read(24)
        if int.from_bytes(hdr[16:20], "big") != px:
            raise AssertionError("tamano de escudo inesperado: %s" % p)

    worlds_new = read_worlds(world_paths(root))
    if len(worlds_new) == 2 and worlds_new[0][3] != worlds_new[1][3]:
        raise AssertionError("las dos copias del mundo difieren")
    for (p, _bom, _eol, lines), (_op, _obom, _oeol, old_lines) in zip(
        worlds_new, worlds_old
    ):
        changed = [
            (i, a, b) for i, (a, b) in enumerate(zip(old_lines, lines)) if a != b
        ]
        if len(changed) != 1 or len(old_lines) != len(lines):
            raise AssertionError("world cambio en %d lineas" % len(changed))
        ids = folder_ids(lines)
        if len(ids) != len(folder_ids(old_lines)) + 1:
            raise AssertionError("tamano de carpeta 766 inesperado: %d" % len(ids))
        if ids[-1] != tid or len(ids) != len(set(ids)):
            raise AssertionError("id nuevo mal colocado en la carpeta 766")
        for fold, want in ((767, 102), (768, 40), (769, 8)):
            found = None
            for l in lines:
                if l.startswith("confsubteams "):
                    for g, c, f, seg_ids in re.findall(
                        r"(\d+):(\d+):(\d+):([\d,]+)", l.split(None, 1)[1]
                    ):
                        if int(g) == GROUP and int(f) == fold:
                            found = len([x for x in seg_ids.split(",") if x])
            if found != want:
                raise AssertionError("carpeta %d con %s equipos" % (fold, found))
    return len(folder_ids(worlds_new[0][3]))


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    flag = root / "common/render/symbol/flag"

    packed = {n: (db / (n + ".bin")).read_bytes() for n in TABLES}
    raw = {n: bytearray(pesdb.wesys_unpack(packed[n])) for n in TABLES}
    team, player, assign = raw["Team"], raw["Player"], raw["PlayerAssignment"]
    team_at = {u32(team, o + T_ID): o for o in range(0, len(team), E.T_REC)}
    teams = pesdb.team_rows(bytes(team))
    worlds = read_worlds(world_paths(root))
    if len(worlds) != 2:
        raise SystemExit("se esperaban los dos fl26world.txt (livecpk y modules)")

    ids = folder_ids(worlds[0][3])
    if len(ids) != len(folder_ids(worlds[1][3])):
        raise SystemExit("las dos copias del mundo difieren en la carpeta 766")
    existing = [t for t in ids if teams.get(t, {}).get("name", "").strip() == NAME]
    if existing:
        raise SystemExit("%r ya existe en la carpeta 766: id %d" % (NAME, existing[0]))
    if SOURCE not in team_at:
        raise SystemExit("equipo fuente %d no existe" % SOURCE)
    src_name = teams[SOURCE]["name"].strip()
    if "Santa Fe" not in src_name or "Independiente" not in src_name:
        raise SystemExit(
            "el equipo fuente %d no es Independiente Santa Fe: %r" % (SOURCE, src_name)
        )

    next_tid = max(team_at) + 1
    next_coach = max(u32(team, o + T_COACH) for o in team_at.values()) + 1
    next_staff = max(u32(team, o + T_STAFF) for o in team_at.values()) + 1
    player_at = {u32(player, o + E.P_ID): o for o in range(0, len(player), E.P_REC)}
    next_pid = max(player_at) + 1
    next_peid = (
        max(u32(assign, o + E.A_EID) for o in range(0, len(assign), E.A_REC)) + 1
    )
    squads = collections.defaultdict(list)
    for o in range(0, len(assign), E.A_REC):
        squads[u32(assign, o + E.A_TID)].append(o)
    squad_at = squads[SOURCE]
    squad = len(squad_at)
    if squad < 18:
        raise SystemExit("plantilla fuente demasiado corta: %d" % squad)
    for suf, px in SUFS:
        src = flag / ("e_%06d%s.png" % (SOURCE, suf))
        if not src.exists() or not png_rgba8(src):
            raise SystemExit("falta escudo de origen RGBA8: %s" % src)

    print("equipo fuente: %d %r (%d jugadores)" % (SOURCE, src_name, squad))
    print("nuevo equipo: %d %r abbr %s (pool 0x07)" % (next_tid, NAME, ABBR))
    print("carpeta %d: %d -> %d equipos" % (FOLDER, len(ids), len(ids) + 1))
    print("escudos: copia de e_%06d_r*.png" % SOURCE)
    print("mundos: %s" % ", ".join(str(p) for p, *_ in worlds))

    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return 0

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path("D:/FL27-backups") / ("add-classic-santafe-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    for n in TABLES:
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    for p, *_ in worlds:
        tag = "modules" if p.parent.name == "modules" else "fusion"
        shutil.copy2(p, bak / (tag + "-fl26world.txt"))
    made_crests = []
    try:
        old_raw = {n: bytearray(raw[n]) for n in TABLES}
        old_worlds = [(p, bom, eol, list(lines)) for p, bom, eol, lines in worlds]
        old_team = bytearray(raw["Team"])
        old_player = bytearray(raw["Player"])
        old_assign = bytearray(raw["PlayerAssignment"])

        rec = bytearray(team[team_at[SOURCE] : team_at[SOURCE] + E.T_REC])
        p32(rec, T_ID, next_tid)
        p32(rec, T_COACH, next_coach)
        p32(rec, T_STAFF, next_staff)
        rec[T_POOL] = 0x07
        put_names_all(rec, NAME)
        rec[T_ABBR : T_ABBR + 3] = ABBR.encode("ascii")
        team_at[next_tid] = len(team)
        team += rec

        pid = next_pid
        peid = next_peid
        for ao in squad_at:
            old_pid = u32(assign, ao + E.A_PID)
            prec = bytearray(player[player_at[old_pid] : player_at[old_pid] + E.P_REC])
            p32(prec, E.P_ID, pid)
            player_at[pid] = len(player)
            player += prec
            arec = bytearray(assign[ao : ao + E.A_REC])
            p32(arec, E.A_EID, peid)
            p32(arec, E.A_PID, pid)
            p32(arec, E.A_TID, next_tid)
            assign += arec
            pid += 1
            peid += 1

        for suf, _px in SUFS:
            src = flag / ("e_%06d%s.png" % (SOURCE, suf))
            dst = flag / ("e_%06d%s.png" % (next_tid, suf))
            if dst.exists():
                raise SystemExit("ya existe %s" % dst)
            shutil.copy2(src, dst)
            made_crests.append(dst)

        for p, bom, eol, lines in worlds:
            new_lines = patch_world(lines, next_tid)
            data = (eol.join(new_lines) + eol).encode("utf-8-sig" if bom else "utf-8")
            p.write_bytes(data)

        for n in TABLES:
            out = pesdb.wesys_pack(bytes(raw[n]), packed[n][:3])
            if pesdb.wesys_unpack(out) != bytes(raw[n]):
                raise SystemExit("%s no sobrevive el empaquetado" % n)
            (db / (n + ".bin")).write_bytes(out)

        total = verify(root, old_raw, old_worlds, next_tid, next_pid, next_peid, squad)
        manifest = {
            "team_id": next_tid,
            "name": NAME,
            "source": SOURCE,
            "squad": squad,
            "next_player_id": next_pid,
            "next_assignment_id": next_peid,
            "folder_766_count": total,
            "crests": [str(p) for p in made_crests],
        }
        (bak / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        print("escrito y verificado. respaldo:", bak)
        print("carpeta 766:", total, "equipos")
        return 0
    except Exception:
        for n in TABLES:
            shutil.copy2(bak / (n + ".bin"), db / (n + ".bin"))
        for p, *_ in worlds:
            tag = "modules" if p.parent.name == "modules" else "fusion"
            shutil.copy2(bak / (tag + "-fl26world.txt"), p)
        for p in made_crests:
            try:
                p.unlink()
            except OSError:
                pass
        raise


if __name__ == "__main__":
    sys.exit(main())
