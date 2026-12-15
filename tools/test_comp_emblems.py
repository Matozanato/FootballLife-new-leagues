"""Comprueba los emblemas reales de competiciones y copas instalados.

    python tools/test_comp_emblems.py [--root <livecpk world>]

Verifica que los 106 cid con logo real de tools/fl27_assets/competition_emblems/
emblems.json tienen sus 6 variantes en emblemLc, en PNG RGBA de 8 bits, con el
tamano correcto y que _ll coincide con el master 512.
"""

import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_comp_emblems as Comp

DEFAULT = Path(r"D:/SP Football Life 2027 - copia (2)/SiderAddons/livecpk/_FL26Fusion")


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(DEFAULT))
    a = ap.parse_args()
    n = Comp.verify(Path(a.root))
    print("Comp emblems: OK -- %d cid con 6 variantes RGBA y _ll == master" % n)
    return 0


if __name__ == "__main__":
    sys.exit(main())
