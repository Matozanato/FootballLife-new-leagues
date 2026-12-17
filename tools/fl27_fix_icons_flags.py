# -*- coding: utf-8 -*-
import sys, re, shutil, time, unicodedata, collections

sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
sys.path.insert(0, "tools")
import lbassets
from pathlib import Path


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", s).strip()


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
SROOT = Path(
    r"D:\SP Football Life 2027 - pruebas\SiderAddons\livecpk\_FL26SouthAmerica.stable1806-20261208-163427"
)
W = ROOT / "fl26world.txt"
M = Path(r"D:\SP Football Life 2027 - copia (2)\SiderAddons\modules\fl26world.txt")
EMB = ROOT / "common/render/symbol/emblemLc"
FLAG = ROOT / "common/render/symbol/flag"
SEMB = SROOT / "common/render/symbol/emblemLc"
SFLAG = SROOT / "common/render/symbol/flag"
stamp = time.strftime("%Y%m%d-%H%M%S")
bak = Path(r"D:\FL27-backups\icons-fix-" + stamp)
bak.mkdir(parents=True, exist_ok=True)
shutil.copy2(W, bak / "fl26world.txt")
if M.exists():
    shutil.copy2(M, bak / "modules-fl26world.txt")
manifest = []


def have_emb(cid):
    return any(EMB.glob("emb_%04d_*.png" % cid))


# 1) emblemas de liga por cid
CL = leagues(W)
SL = leagues(SROOT / "fl26world.txt")
s_by_name = {}
for d in SL:
    s_by_name.setdefault(norm(d["name"]), d.get("cid"))
seen = set()
copied = 0
placed = 0
fail = []
for d in CL:
    cid = d.get("cid")
    if cid is None or cid in seen:
        continue
    seen.add(cid)
    if have_emb(cid):
        continue
    scid = s_by_name.get(norm(d["name"]))
    done = False
    if scid is not None:
        files = sorted(SEMB.glob("emb_%04d_*.png" % scid))
        if files:
            for p in files:
                out = EMB / ("emb_%04d%s" % (cid, p.name[len("emb_%04d" % scid) :]))
                shutil.copy2(p, out)
            copied += 1
            manifest.append("emb_copied %d <- estable %d %s" % (cid, scid, d["name"]))
            done = True
    if not done:
        try:
            lbassets.league_logo(str(ROOT), cid, d["name"], None)
            placed += 1
            manifest.append("emb_placeholder %d %s" % (cid, d["name"]))
        except Exception as e:
            fail.append((cid, str(e)))
print(
    "emblemas liga: copiados=%d placeholders=%d fallos=%d" % (copied, placed, len(fail))
)
if fail:
    print(" fallos muestra:", fail[:5])
# 2) banderas de pais fid>=322 en uso
text = W.read_text(encoding="utf-8-sig")
cn = next(x for x in text.splitlines() if x.startswith("confnames "))
used = {int(a) for a, b in re.findall(r"(\d+):([^|]+)", cn.split(" ", 1)[1])}
used |= {d.get("country") for d in CL if d.get("country")}
cg = next(x for x in text.splitlines() if x.startswith("confgroups "))
m = re.search(r"\bcountries=(\S*)", cg)
if m:
    used |= {int(b) for a, b in re.findall(r"(\d+):(\d+)", m.group(1))}
newfids = sorted(f for f in used if f and f >= 322)
fcop = 0
fgen = 0
fmiss = []
for fid in newfids:
    if (FLAG / ("flag_%03d.png" % fid)).exists():
        continue
    srcs = [SFLAG / ("flag_%03d%s.png" % (fid, suf)) for suf in ("", "_l", "_ll")]
    if all(p.exists() for p in srcs):
        for p in srcs:
            shutil.copy2(p, FLAG / p.name)
        fcop += 1
        manifest.append("flag_copied %d" % fid)
    else:
        try:
            from PIL import Image, ImageDraw

            im = Image.new("RGB", (256, 170), (180, 180, 180))
            dr = ImageDraw.Draw(im)
            col = (
                (fid * 73) % 200 + 30,
                (fid * 151) % 200 + 30,
                (fid * 199) % 200 + 30,
            )
            dr.rectangle([0, 0, 255, 169], fill=col)
            dr.text((20, 120), str(fid), fill=(255, 255, 255))
            tmp = Path("out") / ("flagpic_%d.png" % fid)
            im.save(tmp)
            lbassets.country_flag(str(ROOT), fid, str(tmp))
            fgen += 1
            manifest.append("flag_generated %d" % fid)
        except Exception as e:
            fmiss.append((fid, str(e)))
print(
    "flags fid>=322: en uso=%d copiadas=%d generadas=%d fallos=%d"
    % (len(newfids), fcop, fgen, len(fmiss))
)
if fmiss:
    print(" fallos muestra:", fmiss[:5])
# 3) CONIFA / WUFA desde Downloads
DL = Path(r"C:\Users\viarm\Downloads\Logos")
lbassets.league_logo(str(ROOT), 9907, "CONIFA", str(DL / "CONIFA.jpeg"))
manifest.append("emb 9907 <- CONIFA.jpeg")
lbassets.league_logo(str(ROOT), 9918, "WUFA", str(DL / "wufa.jpeg"))
manifest.append("emb 9918 <- wufa.jpeg")
print("CONIFA/WUFA convertidos")
# 4) mundo: slotemb + emblems 13:9918 + confctryemb del estable
lines = text.splitlines()
slines = (
    (SROOT / "fl26world.txt").read_text(encoding="utf-8", errors="replace").splitlines()
)
s_ce = next((x for x in slines if x.startswith("confctryemb ")), None)
nl = "\r\n" if "\r\n" in text else "\n"
for i, L in enumerate(lines):
    if L.startswith("confgroups "):
        if "slotemb=" not in L:
            L = L + " slotemb=4:9911"
        if "13:9918" not in L:
            L = re.sub(
                r"\bemblems=(\S+)", lambda mm: "emblems=" + mm.group(1) + ",13:9918", L
            )
        lines[i] = L
if s_ce and not any(x.startswith("confctryemb ") for x in lines):
    cni = next(i for i, L in enumerate(lines) if L.startswith("confnames "))
    lines.insert(cni + 1, s_ce)
    print("confctryemb insertada del estable")
out = nl.join(lines) + nl
W.write_text(out, encoding="utf-8")
if M.exists():
    M.write_text(out, encoding="utf-8")
(bak / "manifest.txt").write_text("\n".join(manifest), encoding="utf-8")
# verificacion
have = {
    int(mm.group(1))
    for n in (p.name for p in EMB.glob("emb_*.png"))
    if (mm := re.match(r"emb_(\d+)", n))
}
totc = {d.get("cid") for d in CL if d.get("cid") is not None}
print("ligas con emblema ahora: %d/%d" % (len(totc & have), len(totc)))
print(
    "emb_9907:",
    len(list(EMB.glob("emb_9907_*.png"))),
    "emb_9918:",
    len(list(EMB.glob("emb_9918_*.png"))),
)
print("backup:", bak)
