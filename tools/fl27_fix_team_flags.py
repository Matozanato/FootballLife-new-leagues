# -*- coding: utf-8 -*-
import sys, re, unicodedata

sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
sys.path.insert(0, "tools")
import lbassets, pesdb
from pathlib import Path
from PIL import Image


def pairs(s):
    return dict((int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", s))


def leagues(p):
    out = []
    for x in Path(p).read_text(encoding="utf-8", errors="replace").splitlines():
        if x.startswith("league "):
            d = {
                "id": int(x.split()[1]),
                "name": x.split(" name=", 1)[1] if " name=" in x else "?",
            }
            for k, v in re.findall(r"\b(\w+)=(-?\d+)", x.split(" name=", 1)[0]):
                d[k] = int(v)
            out.append(d)
    return out


ROOT = Path(r"D:\SP Football Life 2027 - copia (2)\SiderAddons\livecpk\_FL26Fusion")
FLAG = ROOT / "common/render/symbol/flag"
EMB = ROOT / "common/render/symbol/emblemLc"
ren = 0
for p in FLAG.glob("*.png.png"):
    p.rename(p.with_name(p.name[:-4]))
    ren += 1
print("renombrados flag:", ren)
bad = list(EMB.glob("*.png.png"))
print("png.png en emblemLc:", len(bad))
W = ROOT / "fl26world.txt"
L = W.read_text(encoding="utf-8", errors="replace").splitlines()
cg = next(x for x in L if x.startswith("confgroups "))
slots = pairs(re.search(r"\bslots=(\S*)", cg).group(1))
CL = leagues(W)
SELG = {6, 7, 8, 9, 10, 12, 13}
sel = [d for d in CL if d.get("clubs") == 1 and slots.get(d["slot"]) in SELG]
entries = {}
for r in pesdb.entry_rows(
    pesdb.wesys_unpack((ROOT / "common/etc/pesdb/CompetitionEntry.bin").read_bytes())
):
    entries.setdefault(r["comp"], []).append(r["team"])
seen = {}
nteam = 0
nfile = 0
skip = []
for d in sel:
    fid = d.get("country")
    src = FLAG / ("flag_%03d.png" % fid)
    if not src.exists():
        skip.append((d["name"], fid))
        continue
    for tid in entries.get(d.get("cid"), []):
        if tid in seen:
            continue
        seen[tid] = fid
        files = sorted(FLAG.glob("e_%06d_*.png" % tid))
        if not files:
            continue
        master = lbassets.square(str(src), 512)
        for p in files:
            size = Image.open(p).size
            out = master if size == (512, 512) else master.resize(size, Image.LANCZOS)
            out.save(p)
            nfile += 1
        nteam += 1
print(
    "equipos escudo=bandera: %d (ficheros %d) sin fuente: %d"
    % (nteam, nfile, len(skip))
)
if skip:
    print(" skip:", skip[:8])
print(
    "flag_248 existe:",
    (FLAG / "flag_248.png").exists(),
    "flag_118:",
    (FLAG / "flag_118.png").exists(),
)
