"""Comprueba que fl26slots250.lua da capacidad a todos los slots de liga del mundo.

    python tools/test_slots_capacity.py

Lee la tabla de capacidades del modulo instalado (parche 0x163406700) y comprueba
que cada liga del mundo cabe en su slot (n clubs <= capacidad) y que el centinela
123 sigue a 0.  No escribe nada.
"""

import re
import sys
from pathlib import Path

GAME = Path(r"D:/SP Football Life 2027 - copia (2)")
WORLD = GAME / "SiderAddons/livecpk/_FL26Fusion/fl26world.txt"
MODULE = GAME / "SiderAddons/modules/fl26slots250.lua"


def main():
    s = MODULE.read_text(encoding="utf-8")
    mt = re.search(r'va=0x163406700[^}]*new="([0-9a-fA-F]*)"', s)
    assert mt, "tabla de capacidades no encontrada"
    raw = bytes.fromhex(mt.group(1))
    caps = [int.from_bytes(raw[i : i + 4], "little") for i in range(0, len(raw), 4)]
    assert len(caps) == 6400, len(caps)
    assert caps[123] == 0, caps[123]
    bad = []
    n = 0
    for line in WORLD.read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith("league "):
            continue
        m = re.search(r"\bslot=(\d+)\b.*?\bclubs=(\d+)\b", line)
        if not m:
            continue
        slot, clubs = int(m.group(1)), int(m.group(2))
        if slot == 123:
            continue
        n += 1
        if caps[slot] < clubs:
            bad.append((slot, clubs, caps[slot]))
    assert not bad, bad[:10]
    for slot in range(123):
        assert caps[slot] >= 40, (slot, caps[slot])
    print(
        "Slots: OK -- %d ligas con capacidad, 762=%d, 1475=%d"
        % (n, caps[762], caps[1475])
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
