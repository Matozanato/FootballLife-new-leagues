"""Recupera del cpk nativo los escudos que falten de equipos de Team.bin.

    python tools/fl27_native_crests.py --root <livecpk world> [--apply]

Busca los equipos de Team.bin sin e_<id>_r[_l|_ll].png en el livecpk, extrae sus
escudos nativos de Data/dt15_x64.cpk (por id exacto) y los copia en RGBA de 8
bits.  En el mundo actual eran los 11 Classic Teams nativos 900-910 (Rainmakers,
Fireblast..., Titans Classics), que tenían sus escudos solo dentro del cpk.
No pisa archivos existentes; deja manifiesto en D:/FL27-backups/native-crests-<stamp>.
"""

import argparse
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cpkread
import pesdb


def missing_teams(root):
    teams = pesdb.team_rows(pesdb.load("Team", root / "common/etc/pesdb"))
    flag = root / "common/render/symbol/flag"
    missing = []
    for tid in sorted(teams):
        if not all(
            (flag / ("e_%06d_r%s.png" % (tid, s))).exists() for s in ("", "_l", "_ll")
        ):
            missing.append((tid, teams[tid]["name"].strip()))
    return missing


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
    missing = missing_teams(root)
    print("equipos de Team.bin sin escudo:", len(missing), missing[:25])
    if not missing:
        return 0
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return 0
    cpk = root.parents[2] / "Data" / "dt15_x64.cpk"
    if not cpk.exists():
        raise SystemExit("falta %s" % cpk)
    flag = root / "common/render/symbol/flag"
    tmp = Path(tempfile.mkdtemp(prefix="fl27-native-crests-"))
    written = []
    try:
        parts = ["common/render/symbol/flag/e_%06d_r" % tid for tid, _n in missing]
        cpkread.extract(str(cpk), str(tmp), parts)
        for p in sorted(tmp.rglob("e_*_r*.png")):
            dst = flag / p.name
            if dst.exists():
                continue
            b = p.read_bytes()[:26]
            if p.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
                continue
            if b[24] == 8 and b[25] == 6:
                shutil.copy2(p, dst)
            else:
                Image.open(p).convert("RGBA").save(dst)
            written.append(p.name)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bak = Path(r"D:/FL27-backups") / ("native-crests-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True, exist_ok=True)
    (bak / "manifest.txt").write_text("\n".join(written) + "\n", encoding="utf-8")
    print("escritos:", len(written), "archivos; manifiesto:", bak / "manifest.txt")
    left = missing_teams(root)
    if left:
        raise SystemExit("siguen sin escudo: %s" % left[:20])
    return 0


if __name__ == "__main__":
    sys.exit(main())
