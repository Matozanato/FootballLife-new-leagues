"""Comprueba que las tres fases del Brasileirao Serie C (slot 123) tienen slot real.

python tools/test_slot123_visible.py
"""

import re
import sys
from pathlib import Path

GAME = Path(r"D:/SP Football Life 2027 - copia (2)")
WORLDS = [
    GAME / "SiderAddons/modules/fl26world.txt",
    GAME / "SiderAddons/livecpk/_FL26Fusion/fl26world.txt",
]
WANT = {1352: 4985, 1361: 4986, 1362: 4987}


def main():
    for p in WORLDS:
        txt = p.read_text(encoding="utf-8-sig")
        for rid, slot in WANT.items():
            m = re.search(
                r"^league %d cid=\d+ .*?slot=(\d+) .*?name=(.*)$" % rid, txt, re.M
            )
            assert m, (p, rid)
            assert int(m.group(1)) == slot, (p, rid, m.group(1))
        cg = next(l for l in txt.splitlines() if l.startswith("confgroups "))
        slots = re.search(r"\bslots=(\S*)", cg).group(1)
        countries = re.search(r"\bcountries=(\S*)", cg).group(1)
        for rid, slot in WANT.items():
            assert ",%d:1" % slot in "," + slots, (p, slot)
            assert ",%d:146" % slot in "," + countries, (p, slot)
        assert " slot=123 " not in re.sub(
            r"^league (1352|1361|1362) .*$", "", txt, flags=re.M
        ).replace(" league ", " league ")
    # capacity of the new slots in the installed slots module
    mod = (GAME / "SiderAddons/modules/fl26slots250.lua").read_text(encoding="utf-8")
    mt = re.search(r'va=0x163406700[^}]*new="([0-9a-fA-F]*)"', mod)
    raw = bytes.fromhex(mt.group(1))
    caps = [int.from_bytes(raw[i : i + 4], "little") for i in range(0, len(raw), 4)]
    for slot in WANT.values():
        assert caps[slot] >= 7, (slot, caps[slot])
    print(
        "Serie C visible: OK -- regs 1352/1361/1362 en slots 4985/4986/4987 (grupo 1, pais 146)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
