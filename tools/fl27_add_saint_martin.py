"""Añade la selección No-FIFA de Saint-Martin (parte francesa) junto a Sint Maarten.

    python tools/fl27_add_saint_martin.py --root <livecpk world> [--apply]

Crea en Team.bin una selección nacional para el país 100 (Saint-Martin) clonando
la fila de Sint Maarten (país 101), la añade al final del grupo 7 (No-FIFA) de
confteams en los dos fl26world.txt (livecpk y modules), sustituye flag_100 por
la bandera ficticia de Saint-Martin (tools/fl27_assets/flags/100.png) y escribe
sus tres escudos de selección e_<id>_r[_l|_ll].png.  Respaldar Team.bin, ambos
mundos y las banderas/escudos tocados en D:/FL27-backups/add-saint-martin-<stamp>.
"""

import argparse
import re
import shutil
import struct
import sys
import time
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import lbassets
import pesdb

SOURCE = 83504
COUNTRY = 100
SOURCE_COUNTRY = 101
T_ID, T_COUNTRY_OFF, T_POOL, T_ES, T_ABBR = 0x08, 0x46, 0x4F, 0x9E, 0x372
T_NATIONAL = 0x53
NAME_LEN = 70
GROUP = 7
NAME_ES = "San Martín"
NAME = "Saint-Martin"
ABBR = b"SMN"
ASSET = HERE / "fl27_assets" / "flags" / "100.png"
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


def world_paths(root):
    p = [root / "fl26world.txt"]
    mod = root.parent.parent / "modules" / "fl26world.txt"
    if mod.exists():
        p.append(mod)
    return p


def read_worlds(paths):
    out = []
    for p in paths:
        data = p.read_bytes()
        bom = data[:3] == b"\xef\xbb\xbf"
        eol = "\r\n" if b"\r\n" in data else "\n"
        out.append((p, bom, eol, data.decode("utf-8-sig").splitlines()))
    return out


def patch_confteams(lines, tid, remove=False):
    out = list(lines)
    hit = 0
    for i, l in enumerate(out):
        if not l.startswith("confteams "):
            continue
        segs = l.split()[1].split("|")
        for j, seg in enumerate(segs):
            if not seg.startswith("%d:" % GROUP):
                continue
            ids = [int(x) for x in seg.split(":", 1)[1].split(",") if x]
            if remove:
                ids = [x for x in ids if x != tid]
            elif tid not in ids:
                ids.append(tid)
            segs[j] = "%d:%s" % (GROUP, ",".join(str(x) for x in ids))
            out[i] = "confteams " + "|".join(segs)
            hit += 1
    if hit != 1:
        raise SystemExit("confteams grupo %d encontrado %d veces" % (GROUP, hit))
    return out


def crest_from_flag(asset, px):
    im = Image.open(asset).convert("RGBA")
    s = px / 512.0
    w, h = round(492 * s), round(343 * s)
    art = im.resize((w, h), Image.LANCZOS)
    out = Image.new("RGBA", (px, px), (0, 0, 0, 0))
    out.paste(art, ((px - w) // 2, (px - h) // 2), art)
    return out


def png_rgba8(path):
    b = Path(path).read_bytes()[:26]
    return len(b) >= 26 and b[:8] == b"\x89PNG\r\n\x1a\n" and b[24] == 8 and b[25] == 6


def verify(root, tid, old_groups):
    db = root / "common/etc/pesdb"
    flag = root / "common/render/symbol/flag"
    raw = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    teams = pesdb.team_rows(raw)
    if tid not in teams:
        raise AssertionError("no está el equipo %d" % tid)
    rec = teams[tid]["raw"]
    if not (rec[T_NATIONAL] & 0x80):
        raise AssertionError("no está marcado como selección nacional")
    cid = (struct.unpack_from("<H", rec, T_COUNTRY_OFF)[0] >> 2) & 0x1FF
    if cid != COUNTRY:
        raise AssertionError("país %d != %d" % (cid, COUNTRY))
    if pesdb.cstr(rec[T_ES : T_ES + NAME_LEN]) != NAME_ES:
        raise AssertionError("nombre ES inesperado")
    if pesdb.cstr(rec[T_ES + NAME_LEN : T_ES + 2 * NAME_LEN]) != NAME:
        raise AssertionError("nombre EN inesperado")
    for suf, px in SUFS:
        fsuf = {"_r": "", "_r_l": "_l", "_r_ll": "_ll"}[suf]
        for name in ("e_%06d%s.png" % (tid, suf), "flag_%d%s.png" % (COUNTRY, fsuf)):
            p = flag / name
            if not p.exists() or not png_rgba8(p):
                raise AssertionError("falta o no RGBA8: %s" % p)
            if Image.open(p).size != (px, px):
                raise AssertionError("tamaño inesperado: %s" % p)
    worlds = read_worlds(world_paths(root))
    for p, bom, eol, lines in worlds:
        seg = [
            s
            for l in lines
            if l.startswith("confteams ")
            for s in l.split("|")
            if s.startswith("%d:" % GROUP)
        ][0]
        ids = [int(x) for x in seg.split(":", 1)[1].split(",")]
        if tid not in ids or ids[-1] != tid:
            raise AssertionError("%s: id %d no está al final de No-FIFA" % (p, tid))
        counts = {}
        for l in lines:
            if l.startswith("confteams "):
                for s in l.split()[1].split("|"):
                    g, v = s.split(":", 1)
                    counts[int(g)] = len([x for x in v.split(",") if x])
        if counts == old_groups or counts.get(GROUP) != old_groups.get(GROUP, 0) + 1:
            raise AssertionError("conteos de confteams inesperados: %s" % counts)
    return tid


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
    packed = (db / "Team.bin").read_bytes()
    raw = bytearray(pesdb.wesys_unpack(packed))
    teams = pesdb.team_rows(bytes(raw))
    if SOURCE not in teams:
        raise SystemExit("no existe Sint Maarten %d" % SOURCE)
    src_rec = teams[SOURCE]["raw"]
    if not (src_rec[T_NATIONAL] & 0x80):
        raise SystemExit("la fila %d no es una selección" % SOURCE)
    existing = []
    for t, r in teams.items():
        rec = r["raw"]
        fid = (struct.unpack_from("<H", rec, T_COUNTRY_OFF)[0] >> 2) & 0x1FF
        if fid == COUNTRY and (rec[T_NATIONAL] & 0x80):
            existing.append(t)
    if not ASSET.exists():
        raise SystemExit("falta la bandera fuente %s" % ASSET)
    worlds = read_worlds(world_paths(root))
    if len(worlds) != 2:
        raise SystemExit("se esperaban los dos fl26world.txt")
    if worlds[0][3] != worlds[1][3]:
        raise SystemExit("las dos copias del mundo difieren")
    old_groups = {}
    for l in worlds[0][3]:
        if l.startswith("confteams "):
            for s in l.split()[1].split("|"):
                g, v = s.split(":", 1)
                old_groups[int(g)] = len([x for x in v.split(",") if x])
    if existing:
        tid = existing[0]
        if tid in [
            int(x)
            for l in worlds[0][3]
            if l.startswith("confteams ")
            for s in l.split("|")
            if s.startswith("%d:" % GROUP)
            for x in s.split(":", 1)[1].split(",")
        ]:
            print("Saint-Martin ya existe: equipo %d y está en No-FIFA" % tid)
            return 0
        print(
            "Saint-Martin ya existe como equipo %d; solo falta añadirlo a No-FIFA" % tid
        )
        new_id = False
    else:
        tid = max(teams) + 1
        new_id = True
        print("nuevo equipo Saint-Martin: %d (país %d)" % (tid, COUNTRY))
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return 0
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path("D:/FL27-backups") / ("add-saint-martin-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    shutil.copy2(db / "Team.bin", bak / "Team.bin")
    for p, *_ in worlds:
        tag = "modules" if p.parent.name == "modules" else "fusion"
        shutil.copy2(p, bak / (tag + "-fl26world.txt"))
    made = []
    try:
        if new_id:
            rec = bytearray(src_rec)
            p32(rec, T_ID, tid)
            v = struct.unpack_from("<H", rec, T_COUNTRY_OFF)[0]
            struct.pack_into(
                "<H", rec, T_COUNTRY_OFF, (v & ~(0x1FF << 2)) | (COUNTRY << 2)
            )
            rec[T_NATIONAL] |= 0x80
            put_text(rec, T_ES, NAME_ES, NAME_LEN)
            for k in range(1, 10):
                put_text(rec, T_ES + k * NAME_LEN, NAME, NAME_LEN)
            rec[T_ABBR : T_ABBR + 3] = ABBR[:3]
            raw += rec
            out = pesdb.wesys_pack(bytes(raw), packed[:3])
            if pesdb.wesys_unpack(out) != bytes(raw):
                raise SystemExit("Team.bin no sobrevive el empaquetado")
            (db / "Team.bin").write_bytes(out)
        # flags and national crests
        for suf, px in SUFS:
            for p in (
                flag / ("flag_%03d%s.png" % (COUNTRY, suf)),
                flag / ("e_%06d%s.png" % (tid, suf)),
            ):
                if p.exists():
                    shutil.copy2(p, bak / p.name)
        lbassets.country_flag(str(root), COUNTRY, str(ASSET))
        for suf, px in SUFS:
            crest_from_flag(ASSET, px).save(flag / ("e_%06d%s.png" % (tid, suf)))
        for p, bom, eol, lines in worlds:
            new_lines = patch_confteams(lines, tid)
            data = (eol.join(new_lines) + eol).encode("utf-8-sig" if bom else "utf-8")
            p.write_bytes(data)
        verify(root, tid, old_groups)
        print(
            "escrito y verificado: Saint-Martin equipo %d en No-FIFA (%d -> %d). respaldo: %s"
            % (tid, old_groups.get(GROUP, 0), old_groups.get(GROUP, 0) + 1, bak)
        )
        return 0
    except Exception:
        shutil.copy2(bak / "Team.bin", db / "Team.bin")
        for p, *_ in worlds:
            tag = "modules" if p.parent.name == "modules" else "fusion"
            shutil.copy2(bak / (tag + "-fl26world.txt"), p)
        for p in bak.glob("flag_*.png"):
            shutil.copy2(p, flag / p.name)
        for p in bak.glob("e_*.png"):
            shutil.copy2(p, flag / p.name)
        for suf, _px in SUFS:
            p = flag / ("e_%06d%s.png" % (tid, suf))
            if p.exists() and not (bak / p.name).exists():
                p.unlink()
        raise


if __name__ == "__main__":
    sys.exit(main())
