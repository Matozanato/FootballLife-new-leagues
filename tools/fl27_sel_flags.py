# -*- coding: utf-8 -*-
import sys, re, collections, time

sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
sys.path.insert(0, "tools")
import lbassets
from pathlib import Path


def pairs(s):
    return dict((int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", s))


ROOT = Path(r"D:\SP Football Life 2027 - copia (2)\SiderAddons\livecpk\_FL26Fusion")
SROOT = Path(
    r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica.stable1806-20261208-163427"
)
W = ROOT / "fl26world.txt"
L = W.read_text(encoding="utf-8", errors="replace").splitlines()
cg = next(x for x in L if x.startswith("confgroups "))
slots = pairs(re.search(r"\bslots=(\S*)", cg).group(1))
leagues = []
for x in L:
    if x.startswith("league "):
        d = {
            "id": int(x.split()[1]),
            "name": x.split(" name=", 1)[1] if " name=" in x else "?",
        }
        for k, v in re.findall(r"\b(\w+)=(-?\d+)", x.split(" name=", 1)[0]):
            d[k] = int(v)
        leagues.append(d)
SELG = {6, 7, 8, 9, 10, 12, 13}
targets = {}
for d in leagues:
    if d.get("clubs") == 1 and slots.get(d["slot"]) in SELG:
        targets.setdefault(d.get("cid"), d)
print("selecciones objetivo (cids):", len(targets))
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups\sel-flags-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
man = []
done = 0
skip = []
for cid, d in sorted(targets.items()):
    if cid is None:
        continue
    fid = d.get("country")
    src = ROOT / ("common/render/symbol/flag/flag_%03d.png" % fid)
    if not src.exists():
        s2 = SROOT / ("common/render/symbol/flag/flag_%03d.png" % fid)
        src = s2 if s2.exists() else None
    if src is None or fid is None:
        skip.append((cid, fid, d["name"]))
        continue
    lbassets.league_logo(str(ROOT), cid, d["name"], str(src))
    done += 1
    man.append("cid %d fid %s %s <- %s" % (cid, fid, d["name"], src.name))
print("banderas grandes aplicadas:", done, "sin fuente:", len(skip))
if skip:
    print(" sin fuente muestra:", skip[:10])
(bak / "manifest.txt").write_text("\n".join(man), encoding="utf-8")
print("manifiesto:", bak)
