"""Put back the native crests that fl27_restore_native_crests.py moved out.

    python tools/fl27_restore_dt15_crests.py <game dir> <backup dir> [--apply]

The 2026-11-27 batch files moved to the backup were country flags over native
crests. Removing them left those clubs with no loose crest in livecpk, and the
game does not show the dt15_x64.cpk entry instead (blank shield). This extracts
the exact e_<tid>_r.png / _r_l.png / _r_ll.png entries from Data/dt15_x64.cpk
for every restored club still missing its loose file and, with --apply, copies
them into livecpk. Without --apply it only extracts to the staging folder and
reports.
"""

import json, shutil, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cpkread


def main():
    game, backup = Path(sys.argv[1]), Path(sys.argv[2])
    apply_ = "--apply" in sys.argv
    flags = game / "SiderAddons/livecpk/_FL26Fusion/common/render/symbol/flag"
    ids = json.loads((backup / "clubes.json").read_text())
    missing = [t for t in ids if not (flags / ("e_%06d_r.png" % t)).exists()]
    print("sin escudo en livecpk:", len(missing), "de", len(ids))
    staging = backup / "dt15-extract"
    staging.mkdir(parents=True, exist_ok=True)
    parts = ["e_%06d_r" % t for t in missing]
    n = cpkread.extract(str(game / "Data/dt15_x64.cpk"), str(staging), parts)
    print("extraidos del dt15:", n)
    found = {}
    for p in staging.rglob("e_*.png"):
        found[p.name] = p
    copied = bad = 0
    for name, src in sorted(found.items()):
        num = name[2:8]
        if not num.isdigit() or int(num) not in set(missing):
            continue
        data = src.read_bytes()[:8]
        if data[:4] != b"\x89PNG":
            bad += 1
            print("no PNG, omitido:", name, data)
            continue
        if apply_:
            shutil.copyfile(src, flags / name)
            copied += 1
    print(
        "copiados a livecpk:",
        copied,
        "no-PNG omitidos:",
        bad,
        "(--apply)" if apply_ else "(sin aplicar)",
    )
    if apply_:
        for tid in (
            261,
            359,
            363,
            364,
            1765,
            2187,
            2523,
            4146,
            4147,
            4247,
            4260,
            4272,
            4302,
            5644,
            5895,
            5973,
        ):
            f = flags / ("e_%06d_r.png" % tid)
            print("ES", tid, f.exists(), f.stat().st_size if f.exists() else 0)


if __name__ == "__main__":
    main()
