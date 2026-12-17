"""Barrido de emblemas de competiciones, copas y carpetas del mundo FL27.

    python tools/fl27_emblem_sweep.py --root <livecpk world> [--apply]

Busca todos los cid de competicion, liga, copa, carpeta de copa y carpeta de
Selecciones a los que les falte su emblema en common/render/symbol/emblemLc y
los rellena, en este orden:
  1. los emblemas nativos del juego en Data/dt15_x64.cpk (id exacto, todas sus
     variantes, incluidas _s1/_s2 si existen);
  2. los emblemas de los mundos fuente locales (stable1806, ArgentinaPack...) por
     id exacto;
  3. copias de un emblema hermano (fases de un mismo torneo, misma Copa);
  4. placeholder propio de tools/mkemblems.py (6 variantes: _l/_ll y _b/_w).

Siempre completa las seis variantes 256/512 (_l,_ll,_b_l,_b_ll,_w_l,_w_ll) para
que Select Team, los sorteos, las tablas y los fondos claros/oscuros tengan logo.
No pisa archivos que ya existan. Deja un manifiesto en D:/FL27-backups.
"""

import argparse
import glob
import re
import shutil
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import cpkread
import lbassets
import mkemblems
import mkleague as M
import pesdb

VARIANTS = mkemblems.VARIANTS

# fases/copias que no tienen logo propio y toman el de su torneo madre
RELATED = {
    54: 1,
    3278: 35,
    3279: 35,
    3280: 33,
    3281: 35,
    3282: 33,
    3283: 35,
    3284: 36,
    3288: 36,
    3292: 27,
    4073: 3163,
    4075: 8,
    4076: 8,
    4077: 3199,
    4078: 3198,
    4082: 36,
    4083: 35,
    4084: 33,
    4088: 36,
    4089: 35,
    4090: 33,
}


def emblem_dir(root):
    return root / "common/render/symbol/emblemLc"


def world_lines(root):
    return (root / "fl26world.txt").read_text(encoding="utf-8-sig").splitlines()


def referenced_ids(root):
    """{cid: set(referencias)} de todo lo que puede pedir un emblema."""
    lines = world_lines(root)
    refs = {}

    def add(cid, why):
        if cid and cid > 0:
            refs.setdefault(int(cid), set()).add(why)

    for l in lines:
        if l.startswith("league "):
            m = re.search(r"\bcid=(\d+)", l)
            if m:
                add(int(m.group(1)), "league")
        elif l.startswith("confgroups "):
            m = re.search(r"\bemblems=(\S*)", l)
            if m:
                for a, b in re.findall(r"(\d+):(\d+)", m.group(1)):
                    add(int(b), "group_emblem")
        elif l.startswith("confsubnames "):
            for fo, pa, cid, nm in re.findall(
                r"(\d+):(\d+):(\d+):([^|]+)", l.split(" ", 1)[1]
            ):
                if int(cid) > 0:
                    add(int(cid), "folder")
        elif l.startswith("confctryemb "):
            for a, b in re.findall(r"(\d+):(\d+)", l.split(" ", 1)[1]):
                if int(b) > 0:
                    add(int(b), "country_folder")
    db = root / "common/etc/pesdb"
    comp = pesdb.wesys_unpack((db / "Competition.bin").read_bytes())
    for o in range(0, len(comp), M.COMP):
        if any(comp[o : o + M.COMP]):
            add(M.comp_cid(comp, o), "competition")
    mods = root.parent.parent / "modules"
    for name in ("fl26cups.txt", "fl26cupfolders.txt"):
        p = mods / name
        if not p.exists():
            continue
        for l in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if name == "fl26cups.txt" and l.startswith("cup "):
                parts = l.split()
                if len(parts) > 1:
                    add(int(parts[1]), "cup")
            elif name == "fl26cupfolders.txt" and l.startswith("folder "):
                fields = l[7:].split("|")
                if len(fields) >= 4:
                    add(int(fields[-3]), "cup_folder")
    return refs


def existing_variants(d, cid):
    stem = "emb_%04d" % cid
    out = {}
    for p in d.glob(stem + "*.png"):
        suf = p.name[len(stem) : -4]
        out[suf] = p
    return out


def complete_variants(d, cid):
    """crea las variantes que falten a partir de las que haya del mismo cid"""
    made = []
    cur = existing_variants(d, cid)
    for suf, px in VARIANTS:
        if suf in cur:
            continue
        base = "_ll" if px == 512 else "_l"
        b = "_b" + base[:2]
        w = "_w" + base[:2]
        for cand in (base, b, w):
            if cand in cur:
                from PIL import Image

                im = Image.open(cur[cand]).convert("RGBA")
                if im.size != (px, px):
                    im = im.resize((px, px), Image.LANCZOS)
                out = d / ("emb_%04d%s.png" % (cid, suf))
                im.save(out)
                cur[suf] = out
                made.append(out.name)
                break
    return made


def as_rgba8(path):
    """el livecpk del juego solo pinta PNG RGBA de 8 bits (colortype 6): los nativos de dt15 vienen paletizados (colortype 3)"""
    try:
        b = Path(path).read_bytes()[:26]
    except Exception:
        return
    if b[:8] == b"\x89PNG\r\n\x1a\n" and b[24] == 8 and b[25] == 6:
        return
    from PIL import Image
    im = Image.open(path).convert("RGBA")
    im.save(path)


def copy_from_dir(src_dir, cid, d):
    srcs = existing_variants(src_dir, cid)
    copied = []
    for suf, src in srcs.items():
        if not src.is_file():
            continue
        dst = d / src.name
        if dst.exists():
            continue
        if not src.name.startswith("emb_%04d" % cid):
            continue
        shutil.copy2(src, dst)
        as_rgba8(dst)
        copied.append(dst.name)
    # si el nombre venía con sufijo raro .png.png u otro, se conserva; se completa lo estándar
    copied += complete_variants(d, cid)
    return copied


def source_dirs(root):
    dirs = []
    for p in (
        Path(r"D:/Fusion/stable1806/common/render/symbol/emblemLc"),
        Path(r"D:/Fusion/world/common/render/symbol/emblemLc"),
        Path(
            r"D:/SP Football Life 2027 - pruebas/SiderAddons/livecpk/_FL26ArgentinaPack.old/common/render/symbol/emblemLc"
        ),
    ):
        if p.is_dir():
            dirs.append(p)
    return dirs


def extract_dt15(root):
    cpk = root.parents[2] / "Data" / "dt15_x64.cpk"
    if not cpk.exists():
        return None, None
    tmp = Path(tempfile.mkdtemp(prefix="fl27-dt15-emb-"))
    cpkread.extract(str(cpk), str(tmp), ["emblemLc/"])
    return tmp, tmp / "common/render/symbol/emblemLc"


def comp_names(root, cids):
    """nombre legible de cada cid para generar placeholders"""
    db = root / "common/etc/pesdb"
    names = {}
    try:
        for cid, code, nm in mkemblems.competitions(str(db)):
            if nm:
                names.setdefault(cid, nm)
    except Exception:
        pass
    for l in world_lines(root):
        if l.startswith("league "):
            m = re.search(r"\bcid=(\d+)", l)
            if m:
                names[int(m.group(1))] = l.rsplit(" name=", 1)[1]
    mods = root.parent.parent / "modules"
    for fn in ("fl26cups.txt", "fl26cupfolders.txt"):
        p = mods / fn
        if not p.exists():
            continue
        for l in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if l.startswith("cup "):
                parts = l.split()
                cid = int(parts[1])
                nm = l.split("name=", 1)[1] if " name=" in l else ""
                if nm:
                    names[cid] = nm
            elif l.startswith("folder "):
                fs = l[7:].split("|")
                if len(fs) >= 4:
                    names[int(fs[-3])] = fs[-1]
    return names


def plan(root):
    d = emblem_dir(root)
    present = {
        int(m.group(1)) for p in d.iterdir() if (m := re.match(r"emb_(\d+)_", p.name))
    }
    refs = referenced_ids(root)
    missing = sorted(cid for cid in refs if cid not in present)
    return refs, missing


def apply(root):
    d = emblem_dir(root)
    d.mkdir(parents=True, exist_ok=True)
    refs, missing = plan(root)
    if not missing:
        return [], []
    tmp = None
    try:
        tmp, dt15 = extract_dt15(root)
        sources = ([dt15] if dt15 and dt15.is_dir() else []) + source_dirs(root)
        actions = []
        # 1 y 2: fuentes reales, por id exacto
        for cid in missing:
            done = False
            for si, srcdir in enumerate(sources):
                if not existing_variants(srcdir, cid):
                    continue
                files = copy_from_dir(srcdir, cid, d)
                if files:
                    tag = (
                        "dt15"
                        if si == 0 and dt15 and srcdir == dt15
                        else srcdir.parts[-5]
                        if len(srcdir.parts) >= 5
                        else str(srcdir)
                    )
                    actions.append((cid, "source:" + srcdir.as_posix(), files))
                    done = True
                    break
            if done:
                continue

        # refrescar ids ya presentes
        def have():
            return {
                int(m.group(1))
                for p in d.iterdir()
                if (m := re.match(r"emb_(\d+)_", p.name))
            }

        # 3: copias de torneo madre
        for cid in missing:
            if cid in have():
                continue
            src = RELATED.get(cid)
            if src is None and 3202 <= cid <= 3277:
                name = comp_names(root, [cid]).get(cid, "")
                m = re.search(r"Categor[ií]a ([A-F])", name)
                src = 3177 + (ord(m.group(1)) - 65) if m else 3172
                if src not in have():
                    src = 3172
            if src is None and 4079 <= cid <= 4090:
                # los grupos de los continentales juveniles toman su mismo torneo si existe
                pairs = {
                    4079: 3291,
                    4080: 3290,
                    4081: 3289,
                    4085: 3287,
                    4086: 3286,
                    4087: 3285,
                }
                src = pairs.get(cid)
            if src is None:
                continue
            if not existing_variants(d, src):
                # el madre puede estar aún por generar/copiar: se intenta más tarde
                continue
            files = copy_from_dir(d, src, d)
            # copy_from_dir busca stem del propio cid; para madre hay que renombrar
            files = []
            for suf, p in existing_variants(d, src).items():
                dst = d / ("emb_%04d%s.png" % (cid, suf))
                if not dst.exists():
                    shutil.copy2(p, dst)
                    as_rgba8(dst)
                    files.append(dst.name)
            files += complete_variants(d, cid)
            if files:
                actions.append((cid, "related:%d" % src, files))

        # 4: placeholders para el resto
        have_now = have()
        names = comp_names(root, [cid for cid in missing if cid not in have_now])
        for cid in missing:
            if cid in have_now:
                continue
            name = names.get(cid) or ("Competicion %d" % cid)
            lbassets.league_logo(str(root), cid, name, None)
            complete_variants(d, cid)
            actions.append(
                (
                    cid,
                    "placeholder",
                    sorted(p.name for p in d.glob("emb_%04d*.png" % cid)),
                )
            )
            have_now = have()
        return actions, missing
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    refs, missing = plan(root)
    print(
        "emblemas referenciados:",
        len(refs),
        "presentes:",
        len(refs) - len(missing),
        "faltan:",
        len(missing),
    )
    byref = {}
    for cid in missing:
        for r in refs[cid]:
            byref[r] = byref.get(r, 0) + 1
    print("faltan por tipo:", byref)
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return 0
    actions, missing_before = apply(root)
    files = []
    for cid, how, fs in actions:
        files.append("%d\t%s\t%s" % (cid, how, ",".join(fs)))
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path(r"D:/FL27-backups") / ("emblem-sweep-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    (bak / "manifest.tsv").write_text("\n".join(files) + "\n", encoding="utf-8")
    bykind = {}
    for cid, how, fs in actions:
        k = how.split(":", 1)[0]
        bykind[k] = bykind.get(k, 0) + 1
    print("creados:", bykind, "| manifiesto:", bak / "manifest.tsv")
    refs2, missing2 = plan(root)
    print("faltan tras aplicar:", len(missing2), missing2[:20])
    if missing2:
        raise SystemExit("faltan emblemas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
