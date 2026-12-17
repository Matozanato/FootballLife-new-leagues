"""Convert palette crest PNGs copied from dt15 to RGBA in place.

    python tools/fl27_fix_crest_png_rgba.py <game dir> <clubes.json> [extra tids...]

The dt15_x64.cpk crest entries are 128x128 palette PNGs (colour type 3); the
loose livecpk emblems that render are RGBA (type 6). Palette copies show blank.
This converts every palette e_<tid>_r*.png of the given clubs to RGBA.
"""

import json, struct, sys
from pathlib import Path
from PIL import Image


def colortype(p):
    with open(p, "rb") as f:
        h = f.read(30)
    return h[25] if len(h) >= 26 and h[:8] == b"\x89PNG\r\n\x1a\n" else None


def main():
    game, ids_file = Path(sys.argv[1]), Path(sys.argv[2])
    extra = [int(x) for x in sys.argv[3:]]
    flags = game / "SiderAddons/livecpk/_FL26Fusion/common/render/symbol/flag"
    tids = sorted(set(json.loads(ids_file.read_text())) | set(extra))
    conv = skip = missing = 0
    for tid in tids:
        for suf in ("_r.png", "_r_l.png", "_r_ll.png"):
            p = flags / ("e_%06d%s" % (tid, suf))
            if not p.exists():
                missing += 1
                continue
            if colortype(p) == 3:
                Image.open(p).convert("RGBA").save(p)
                conv += 1
            else:
                skip += 1
    print("convertidos:", conv, "ya-RGBA/otros:", skip, "ausentes:", missing)
    for tid in (261, 5973, 4308):
        p = flags / ("e_%06d_r.png" % tid)
        print(tid, "colortype", colortype(p) if p.exists() else "ausente")


if __name__ == "__main__":
    main()
