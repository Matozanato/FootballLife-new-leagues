"""Fija el escudo principal de un equipo desde un master 512 RGBA.

    python tools/fl27_set_team_crest.py --root <livecpk world> --team <id> --master <png> [--apply]

Escribe e_<id>_r.png (128), e_<id>_r_l.png (256) y e_<id>_r_ll.png (512) en
common/render/symbol/flag desde un master 512x512 RGBA, respaldando los tres
archivos anteriores en D:/FL27-backups/team-crest-<stamp>/ y verificando que
queden en PNG RGBA de 8 bits.
"""

import argparse
import shutil
import sys
import time
from pathlib import Path

from PIL import Image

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
    ap.add_argument("--root", required=True)
    ap.add_argument("--team", type=int, required=True)
    ap.add_argument("--master", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    flagdir = root / "common/render/symbol/flag"
    master_path = Path(a.master)
    master = Image.open(master_path).convert("RGBA")
    if master.size != (512, 512):
        raise SystemExit("el master debe ser 512x512: %r" % (master.size,))
    print("equipo %d <- %s (512 RGBA)" % (a.team, master_path))
    for suf, px in SUFS:
        p = flagdir / ("e_%06d%s.png" % (a.team, suf))
        print("  %s (%d px)%s" % (p.name, px, "" if p.exists() else " [nuevo]"))
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return 0
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path("D:/FL27-backups") / ("team-crest-%d-%s" % (a.team, stamp))
    bak.mkdir(parents=True, exist_ok=True)
    written = []
    try:
        for suf, px in SUFS:
            p = flagdir / ("e_%06d%s.png" % (a.team, suf))
            if p.exists():
                shutil.copy2(p, bak / p.name)
            out = master if px == 512 else master.resize((px, px), Image.LANCZOS)
            out.save(p)
            written.append(p)
        for suf, px in SUFS:
            p = flagdir / ("e_%06d%s.png" % (a.team, suf))
            if not png_rgba8(p):
                raise AssertionError("no es PNG RGBA8: %s" % p)
            with open(p, "rb") as f:
                hdr = f.read(24)
            if int.from_bytes(hdr[16:20], "big") != px:
                raise AssertionError("tamano inesperado: %s" % p)
        print("escrito y verificado. respaldo:", bak)
        return 0
    except Exception:
        for p in written:
            old = bak / p.name
            if old.exists():
                shutil.copy2(old, p)
            else:
                try:
                    p.unlink()
                except OSError:
                    pass
        raise


if __name__ == "__main__":
    sys.exit(main())
