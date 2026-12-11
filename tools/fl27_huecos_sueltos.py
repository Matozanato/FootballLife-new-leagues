"""Drop from the menu lines the league slots that no longer have a league.

    python tools/fl27_huecos_sueltos.py --root <livecpk world> --slots 817,819,... [--apply]

A league taken out of the world (fl27_fusion_ligas.py, fl27_supercopa_juvenil.py) leaves its slot in
confgroups (slots=, countries=, slotemb=) and confsub: the country's menu then shows a row with no title,
or the league that slot had before. Only the slots given are touched, and only if no league line uses them.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

KEYS = ("slots", "countries", "slotemb")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--slots", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    wf = Path(a.root) / "fl26world.txt"
    module_wf = Path(a.root).parent.parent / "modules/fl26world.txt"
    before = wf.read_bytes()
    bom = before[:3] == b"\xef\xbb\xbf"
    eol = "\r\n" if b"\r\n" in before else "\n"
    lines = before.decode("utf-8-sig").splitlines()
    used = {s for l in lines if l.startswith("league ") for s in re.findall(r"\bslot=(\d+)", l)}
    drop = {s for s in a.slots.split(",") if s and s not in used}
    print("huecos a quitar:", ",".join(sorted(drop, key=int)), "| en uso (se dejan):",
          ",".join(s for s in a.slots.split(",") if s in used) or "-")
    gone = 0
    for i, l in enumerate(lines):
        kind = l.split(" ", 1)[0]
        if kind not in ("confgroups", "confsub", "confctryemb"):
            continue
        parts = l.split(" ")
        for j, part in enumerate(parts):
            key, eq, items = part.partition("=")
            if eq and key in KEYS:
                keep = [x for x in items.split(",") if x and x.split(":")[0] not in drop]
                gone += len([x for x in items.split(",") if x]) - len(keep)
                parts[j] = key + "=" + ",".join(keep)
        lines[i] = " ".join(parts)
    print("entradas quitadas:", gone)
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return
    bak = Path("D:/FL27-backups/huecos-sueltos-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    shutil.copy2(wf, bak / "fl26world.txt")
    text = (eol.join(lines) + eol).encode("utf-8-sig" if bom else "utf-8")
    wf.write_bytes(text)
    if module_wf.exists():
        shutil.copy2(module_wf, bak / "modules-fl26world.txt")
        module_wf.write_bytes(text)
    print("escrito. respaldo:", bak)


if __name__ == "__main__":
    main()
