"""Comprueba el barrido grafico de FL27 (emblemas, banderas, escudos y Classics).

    python tools/test_graphics_sweep.py [--root <livecpk world>]

No escribe nada.  Verifica:
- todos los cid de competicion/liga/copa/carpeta tienen sus 6 variantes de emblema;
- todas las banderas usadas por equipos y ligas tienen 128/256/512 y existe flag_100;
- todos los equipos activos tienen escudo _r/_l/_ll; las 40 Marcas Clasicas tienen
  40 escudos distintos; los 144 Clubes Clasicos tienen escudo y los 100 con historial
  (38 de FootyLogos + 61 de Logopedia/Wikimedia/WorldSoccerPins/SeekLogo/Wikipedia)
  llevan el master historico del ano;
- las 110 selecciones clasicas tienen bandera dorada y golden() no tinta los colores
  reales de la bandera (solo anade el borde).
"""

import argparse
import concurrent.futures
import hashlib
import re
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_brand_crests as Brand
import fl27_classic_flags as Gold
import fl27_classic_year_crests as Year
import fl27_emblem_sweep as Emb
import pesdb

DEFAULT = Path(r"D:/SP Football Life 2027 - copia (2)/SiderAddons/livecpk/_FL26Fusion")
STD_VARIANTS = ("_l", "_ll", "_b_l", "_b_ll", "_w_l", "_w_ll")
SUFS = ("_r", "_r_l", "_r_ll")


def md5(path):
    return hashlib.md5(Path(path).read_bytes()).hexdigest()


def png_rgba8(path):
    try:
        with open(path, "rb") as f:
            b = f.read(26)
    except OSError:
        return False
    return len(b) >= 26 and b[:8] == b"\x89PNG\r\n\x1a\n" and b[24] == 8 and b[25] == 6


def same_pixels(a, b):
    return (
        Image.open(a).convert("RGBA").tobytes()
        == Image.open(b).convert("RGBA").tobytes()
    )


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(DEFAULT))
    a = ap.parse_args()
    root = Path(a.root)
    emb = root / "common/render/symbol/emblemLc"
    flag = root / "common/render/symbol/flag"
    db = root / "common/etc/pesdb"

    # 1. emblemas
    refs, missing = Emb.plan(root)
    assert not missing, missing[:20]
    have_emb = {}
    for p in emb.iterdir():
        mm = re.match(r"emb_(\d+)(_.*)\.png$", p.name)
        if mm:
            have_emb.setdefault(int(mm.group(1)), set()).add(mm.group(2))
    partial = []
    for cid in refs:
        have = have_emb.get(cid, set())
        if any(s not in have for s in STD_VARIANTS):
            partial.append((cid, sorted(have)))
    assert not partial, partial[:10]
    em_files = [
        emb / ("emb_%04d%s.png" % (cid, s)) for cid in refs for s in STD_VARIANTS
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as ex:
        bad_mode = [
            str(f) for f, ok in zip(em_files, ex.map(png_rgba8, em_files)) if not ok
        ]
    assert not bad_mode, bad_mode[:20]
    print(
        "emblemas: %d referenciados, 0 faltan, 6 variantes en todos, todos PNG RGBA 8 bits"
        % len(refs)
    )

    # 2. banderas
    used_flags = __import__("fl27_flags_sweep").used_flag_ids(root)
    miss_flags = [
        f
        for f in used_flags
        if not all(
            (flag / ("flag_%03d%s.png" % (f, s))).exists() for s in ("", "_l", "_ll")
        )
    ]
    assert not miss_flags, miss_flags[:20]
    fl_files = [
        flag / ("flag_%03d%s.png" % (f, s))
        for f in used_flags
        for s in ("", "_l", "_ll")
    ]
    with concurrent.futures.ThreadPoolExecutor(max_workers=24) as ex:
        bad_fl = [
            str(f) for f, ok in zip(fl_files, ex.map(png_rgba8, fl_files)) if not ok
        ]
    assert not bad_fl, bad_fl[:20]
    assert (flag / "flag_100.png").exists()
    for fid in range(321, 362):
        assert all(
            (flag / ("flag_%03d%s.png" % (fid, s))).exists() for s in ("", "_l", "_ll")
        ), fid
    print(
        "banderas: %d usadas completas, flag_100 y 321-361 presentes" % len(used_flags)
    )

    # 3. escudos de equipos activos
    ents = pesdb.entry_rows(
        pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    )
    lines = (root / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()
    active = {r["team"] for r in ents if r["team"] != 0xFFFFFFFF}
    lists = {}
    for l in lines:
        if l.startswith("confteams "):
            for body in l.split(None, 1)[1].split("|"):
                g, _, ids = body.partition(":")
                active.update(int(x) for x in ids.split(",") if x)
        elif l.startswith("confsubteams "):
            for g, c, f, ids in re.findall(
                r"(\d+):(\d+):(\d+):([\d,]+)", l.split(None, 1)[1]
            ):
                tile = [int(x) for x in ids.split(",") if x]
                active.update(tile)
                if int(g) == 12:
                    lists[int(f)] = tile
        elif l.startswith("nationals "):
            m = re.match(r"nationals slot=(\d+) teams=([\d,]+) name=(.*)", l)
            if m:
                active.update(int(x) for x in m.group(2).split(",") if x)
    no = [
        t
        for t in sorted(active)
        if not all((flag / ("e_%06d%s.png" % (t, s))).exists() for s in SUFS)
    ]
    assert not no, no[:20]
    names_flag = {p.name for p in flag.iterdir()}
    all_teams = pesdb.team_rows(pesdb.load("Team", db))
    no_all = [
        t
        for t in sorted(all_teams)
        if not all(("e_%06d%s.png" % (t, s)) in names_flag for s in SUFS)
    ]
    assert not no_all, no_all[:20]
    for t in range(900, 911):
        assert all(png_rgba8(flag / ("e_%06d%s.png" % (t, s))) for s in SUFS), t
    print(
        "escudos: %d equipos activos y %d de Team.bin con _r/_l/_ll; 11 Classic Teams nativos (900-910) RGBA"
        % (len(active), len(all_teams))
    )

    # 4. Marcas Clasicas: 40 escudos distintos
    brands = Brand.team_ids(root)
    assert len(brands) == 40, len(brands)
    hashes = [md5(flag / ("e_%06d_r_ll.png" % t)) for t, _n in brands]
    assert len(set(hashes)) == 40, (
        len(set(hashes)),
        "Marcas Clasicas con escudos repetidos",
    )
    print("Marcas Clasicas: 40 escudos distintos")

    # 5. Clubes Clasicos: 144 con escudo, 99 historicos por ano
    assert len(lists.get(766, [])) == 144
    year_plan, skipped = Year.build_plan(root)
    assert len(year_plan) == 100, len(year_plan)
    for tid, e in year_plan.items():
        master = Year.master_path(e)
        assert master.exists(), master
        assert same_pixels(flag / ("e_%06d_r_ll.png" % tid), master), (tid, e["name"])

    # casos emblematicos: escudos de anos distintos no son iguales
    def crest_hash(tid):
        return md5(flag / ("e_%06d_r_ll.png" % tid))

    assert crest_hash(83555) != crest_hash(83559), "1969 y 2007 AC Milan iguales"
    assert crest_hash(83535) != crest_hash(83541), "1956 y 2022 Real Madrid iguales"
    assert crest_hash(83569) != crest_hash(83573), "1974 y 2020 Bayern iguales"
    assert crest_hash(83592) != crest_hash(83593), "1973 y 1995 Ajax iguales"
    print(
        "Clubes Clasicos: 144 escudos, 100 historicos por ano (AC Milan, Real Madrid, Bayern, Ajax... distintos)"
    )

    # 6. selecciones clasicas: 110 banderas doradas y colores intactos
    sels = lists.get(767, []) + lists.get(769, [])
    assert len(sels) == 110, len(sels)
    for tid in sels:
        assert all(
            (flag / ("e_%06d_r%s.png" % (tid, s))).exists() for s in ("", "_l", "_ll")
        ), tid
    solid = Image.new("RGBA", (300, 200), (0, 128, 255, 255))
    gold = Gold.golden(solid, 512)
    r, g, b, alpha = gold.getpixel((256, 256))
    assert (r, g, b, alpha) == (0, 128, 255, 255), (r, g, b, alpha)
    # el borde de 128 mide ~3 px por lado: hay alpha en el borde exterior y el centro es la bandera
    g128 = Gold.golden(solid, 128)
    px = g128.load()
    n = sum(1 for x in range(128) if px[x, 64][3] > 0)
    assert 105 <= n <= 124, n
    print(
        "Selecciones Clasicas: 110 banderas doradas; colores de la bandera intactos; borde fino (%d px utiles a 128)"
        % n
    )
    print("Graphics sweep: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
