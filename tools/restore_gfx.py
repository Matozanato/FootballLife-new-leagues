# -*- coding: utf-8 -*-
"""Restaura banderas y emblemas que faltan en _FL26Fusion desde D:\\Fusion (indexado)."""

import sys, re, argparse, collections, zipfile, unicodedata, shutil, time

sys.stdout.reconfigure(encoding="utf-8", errors="backslashreplace")
sys.path.insert(0, "tools")
import pesdb, playeredit as E
from pathlib import Path


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", s).strip()


def flags(d):
    return {
        int(m.group(1))
        for n in (f.name for f in d.glob("*.png"))
        if (m := re.match(r"e_(\d+)_", n))
    }


def embs(d):
    return {
        int(m.group(1))
        for n in (f.name for f in d.glob("*.png"))
        if (m := re.match(r"emb_(\d+)", n))
    }


def teams(db):
    raw = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    out = []
    for o in range(0, len(raw), E.T_REC):
        r = raw[o : o + E.T_REC]
        t = int.from_bytes(r[8:12], "little")
        if t:
            out.append(
                (
                    t,
                    r[0x53],
                    (int.from_bytes(r[0x46:0x48], "little") >> 2) & 0x1FF,
                    pesdb.cstr(r[0x9E : 0x9E + 70]),
                    pesdb.cstr(r[0x170 : 0x170 + 70]),
                )
            )
    return out


ap = argparse.ArgumentParser()
ap.add_argument("--apply", action="store_true")
a = ap.parse_args()
C = Path(r"D:\SP Football Life 2027 - copia (2)\SiderAddons\livecpk\_FL26Fusion")
S = Path(r"D:\Fusion\stable1806")
FD, ED = C / "common/render/symbol/flag", C / "common/render/symbol/emblemLc"
SFD, SED = S / "common/render/symbol/flag", S / "common/render/symbol/emblemLc"
fc, fs = flags(FD), flags(SFD)
ec, se = embs(ED), embs(SED)
tc, ts = teams(C / "common/etc/pesdb"), teams(S / "common/etc/pesdb")
fid_c = {}
fid_s = {}
name_c = {}
for t, nat, fid, es, en in tc:
    if t in fc:
        if fid:
            fid_c.setdefault(fid, t)
        name_c.setdefault(norm(en), t)
        name_c.setdefault(norm(es), t)
for t, nat, fid, es, en in ts:
    if t in fs and fid:
        fid_s.setdefault(fid, t)
stamp = time.strftime("%Y%m%d-%H%M%S")
man = Path(r"D:\FL27-backups\gfx-restore-" + stamp)
man.mkdir(parents=True, exist_ok=True)
lines = []
nflag = 0
for t, nat, fid, es, en in tc:
    if t in fc:
        continue
    donor = (
        t
        if t in fs
        else fid_c.get(fid)
        or fid_s.get(fid)
        or name_c.get(norm(en))
        or name_c.get(norm(es))
    )
    if not donor:
        continue
    src = FD if donor in fc else SFD
    for p in sorted(src.glob("e_%06d_*.png" % donor)):
        out = FD / ("e_%06d_" % t + p.name[len("e_%06d_" % donor) :])
        lines.append("flag %d <- %d %s" % (t, donor, p.name))
        if a.apply and not out.exists():
            shutil.copy2(p, out)
    nflag += 1
print("banderas: %d" % nflag)
nclub = 0
for t, nat, fid, es, en in tc:
    if t in ec or t not in se:
        continue
    for p in sorted(SED.glob("emb_%06d_*.png" % t)):
        out = ED / p.name
        lines.append("club %d %s" % (t, p.name))
        if a.apply and not out.exists():
            shutil.copy2(p, out)
    nclub += 1
print("emblemas club: %d" % nclub)
L = (C / "fl26world.txt").read_text(encoding="utf-8", errors="replace").splitlines()
cids = {int(x.split()[1]) for x in L if x.startswith("league ")}
missing = sorted(cids - ec)
index = collections.defaultdict(list)
for src in [SED] + [
    e for e in Path(r"D:\Fusion\CONMEBOL-FL27\world-pr").rglob("emblemLc")
]:
    for p in src.glob("emb_*.png"):
        m = re.match(r"emb_0*(\d+)_", p.name)
        if m:
            index[int(m.group(1))].append(("dir", src, p))
zindex = collections.defaultdict(list)
for z in sorted(Path(r"D:\Fusion").glob("*.zip")):
    try:
        with zipfile.ZipFile(z) as zf:
            for n in zf.namelist():
                m = re.search(r"/emblemLc/emb_0*(\d+)_", n)
                if m:
                    zindex[int(m.group(1))].append((z, n))
    except Exception as ex:
        print("zip", z.name, ex)
print("indice: dirs=%d zips=%d" % (len(index), len(zindex)))
ncomp = 0
nfiles = 0
for cid in missing:
    src = None
    if index.get(cid):
        src = ("dir", index[cid])
    elif zindex.get(cid):
        src = ("zip", zindex[cid])
    if not src:
        continue
    kind, items = src
    if kind == "dir":
        for _, d, p in items:
            out = ED / p.name
            lines.append("comp %d %s" % (cid, p.name))
            if a.apply and not out.exists():
                shutil.copy2(p, out)
                nfiles += 1
    else:
        for z, n in items:
            base = n.split("/")[-1]
            out = ED / base
            lines.append("comp %d %s" % (cid, base))
            if a.apply and not out.exists():
                with zipfile.ZipFile(z) as zf:
                    out.write_bytes(zf.read(n))
                nfiles += 1
    ncomp += 1
print("emblemas competicion: %d (%d ficheros)" % (ncomp, nfiles))
(man / "manifest.txt").write_text("\n".join(lines), encoding="utf-8")
print("manifiesto:", man)
if a.apply:
    print("verificacion: flags=%d emblemas=%d" % (len(flags(FD)), len(embs(ED))))
else:
    print("dry run: nada escrito")
