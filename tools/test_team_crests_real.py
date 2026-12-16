"""Comprueba los escudos reales nuevos y las dos selecciones No-FIFA de Saint-Martin/Sint Maarten.

    python tools/test_team_crests_real.py [--root <livecpk world>]

No escribe nada.  Verifica el manifiesto tools/fl27_assets/team_crests_real/crests.json
(masters y copias de padre aplicados como _r/_r_l/_r_ll RGBA8 de 128/256/512), que los
2.585 equipos corregidos ya no tengan plantilla genérica cuando el máster no es de plantilla,
y que Saint-Martin (país 100) y Sint Maarten (país 101) sean selecciones nacionales del
grupo 7 No-FIFA en las dos copias de fl26world.txt.
"""

import argparse
import concurrent.futures
import json
import re
import struct
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import fl27_selection_lists as S
import pesdb

DEFAULT = Path(r"D:/SP Football Life 2027 - copia (2)/SiderAddons/livecpk/_FL26Fusion")
MANIFEST = HERE / "fl27_assets/team_crests_real/crests.json"
MASTERS = HERE / "fl27_assets/team_crests_real/masters"
SUFS = (("_r", 128), ("_r_l", 256), ("_r_ll", 512))


def png_rgba8(path):
    b = Path(path).read_bytes()[:26]
    return len(b) >= 26 and b[:8] == b"\x89PNG\r\n\x1a\n" and b[24] == 8 and b[25] == 6


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(DEFAULT))
    a = ap.parse_args()
    root = Path(a.root)
    flag = root / "common/render/symbol/flag"
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    masters = {e["master"] for e in man.values() if e["kind"] == "master"}
    mbytes = {}
    for m in sorted(masters):
        p = MASTERS / m
        assert p.exists(), p
        im = Image.open(p).convert("RGBA")
        assert im.size == (512, 512), (m, im.size)
        mbytes[m] = im.tobytes()

    def chk(item):
        tid, e = item
        for suf, px in SUFS:
            p = flag / ("e_%06d%s.png" % (tid, suf))
            if not p.exists() or not png_rgba8(p):
                return (tid, "missing/rgba8", suf)
            im = Image.open(p)
            if im.size != (px, px):
                return (tid, "size", suf)
            if suf == "_r_ll":
                if e["kind"] == "master":
                    if im.convert("RGBA").tobytes() != mbytes[e["master"]]:
                        return (tid, "master mismatch", e["master"])
                else:
                    sp = flag / ("e_%06d%s.png" % (int(e["source_team"]), suf))
                    if not sp.exists() or p.read_bytes() != sp.read_bytes():
                        return (tid, "copy mismatch", e["source_team"])
        return None

    items = [(int(k), v) for k, v in man.items()]
    errs = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=32) as ex:
        for r in ex.map(chk, items, chunksize=30):
            if r:
                errs.append(r)
    assert not errs, errs[:10]

    lines, _bom, _eol = S.read_world(root / "fl26world.txt")
    files = S.world_files(root)
    if len(files) == 2:
        assert files[0].read_bytes() == files[1].read_bytes()
    ct = S.parse_confteams(lines)
    assert {g: len(v) for g, v in ct.items()} == S.EXPECTED
    assert len(ct[7]) == 32
    teams = pesdb.team_rows(pesdb.load("Team", root / "common/etc/pesdb"))
    byc = {}
    for tid in ct[7]:
        r = teams[tid]["raw"]
        assert r[0x53] & 0x80, tid
        cid = (struct.unpack_from("<H", r, 0x46)[0] >> 2) & 0x1FF
        if cid in (100, 101):
            byc[cid] = tid
    assert set(byc) == {100, 101}, byc
    tid = byc[100]
    assert teams[tid]["name"].strip() in ("San Martín", "Saint-Martin"), teams[tid][
        "name"
    ]
    for suf, px in (("", 128), ("_l", 256), ("_ll", 512)):
        for pref in ("flag_100", "e_%06d_r" % tid):
            # flag_100 usa sufijo de bandera; e_ usa _r/_r_l/_r_ll
            if pref == "flag_100":
                p = flag / ("flag_100%s.png" % suf)
            else:
                p = flag / ("e_%06d%s%s.png" % (tid, "_r", suf))
            assert p.exists() and png_rgba8(p), p
            assert Image.open(p).size == (px, px), p
    print(
        "Team crests real + Saint-Martin/Sint Maarten: OK -- %d equipos con escudos reales; No-FIFA con Saint-Martin (%d) y Sint Maarten (%d)"
        % (len(man), byc[100], byc[101])
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
