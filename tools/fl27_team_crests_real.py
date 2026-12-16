"""Pone escudos reales a equipos con escudo genérico (o heredado de su club).

    python tools/fl27_team_crests_real.py --root <livecpk world> [--apply]

Lee tools/fl27_assets/team_crests_real/crests.json: cada id de equipo apunta a
un master 512 RGBA (FootyLogos u otra fuente)

    {"kind": "master", "master": "<slug>.png", "source": "...", "source_url": "..."}

o a otro equipo del mundo cuyo escudo real copia (padre de un Sub-17, gemelo)

    {"kind": "copy", "source_team": <id>, "note": "..."}.

Escribe e_<id>_r.png (128), _r_l (256) y _r_ll (512) en
common/render/symbol/flag, respaldando los tres anteriores en
D:/FL27-backups/team-crests-real-<stamp>/ y verificando que queden en PNG RGBA
de 8 bits con el tamano correcto.
"""

import argparse
import json
import shutil
import sys
import time
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ASSETS = HERE / "fl27_assets" / "team_crests_real"
MANIFEST = ASSETS / "crests.json"
MASTERS = ASSETS / "masters"
SUFS = (("_r", 128), ("_r_l", 256), ("_r_ll", 512))


def load_manifest():
    if not MANIFEST.exists():
        raise SystemExit("falta %s" % MANIFEST)
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def png_rgba8(path):
    b = Path(path).read_bytes()[:26]
    return len(b) >= 26 and b[:8] == b"\x89PNG\r\n\x1a\n" and b[24] == 8 and b[25] == 6


def verify(root, manifest=None):
    manifest = manifest or load_manifest()
    flag = root / "common/render/symbol/flag"
    for tid_s, e in manifest.items():
        tid = int(tid_s)
        if e["kind"] == "master":
            master = Image.open(MASTERS / e["master"]).convert("RGBA")
        else:
            src = int(e["source_team"])
            if src in (tid,):
                raise AssertionError("equipo copiado de si mismo: %d" % tid)
        for suf, px in SUFS:
            p = flag / ("e_%06d%s.png" % (tid, suf))
            if not p.exists():
                raise AssertionError("falta %s" % p)
            if not png_rgba8(p):
                raise AssertionError("no RGBA8: %s" % p)
            im = Image.open(p)
            if im.size != (px, px):
                raise AssertionError("tamano %r: %s" % (im.size, p))
            if e["kind"] == "master" and suf == "_r_ll":
                if im.convert("RGBA").tobytes() != master.tobytes():
                    raise AssertionError("_r_ll no coincide con master: %s" % p)
            if e["kind"] == "copy":
                srcp = flag / ("e_%06d%s.png" % (int(e["source_team"]), suf))
                if not srcp.exists() or not png_rgba8(srcp):
                    raise AssertionError("escudo origen malo: %s" % srcp)
                if p.read_bytes() != srcp.read_bytes():
                    raise AssertionError("copia distinta del origen: %s" % p)
    return len(manifest)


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
    manifest = load_manifest()
    flag = root / "common/render/symbol/flag"
    print("equipos con escudo real en plan: %d" % len(manifest))
    masters = {e["master"] for e in manifest.values() if e["kind"] == "master"}
    for m in sorted(masters):
        p = MASTERS / m
        if not p.exists():
            raise SystemExit("falta master %s" % p)
        im = Image.open(p).convert("RGBA")
        if im.size != (512, 512):
            raise SystemExit("master no 512: %s" % p)
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return 0
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path("D:/FL27-backups") / ("team-crests-real-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    written = []
    cache = {}
    try:
        for tid_s, e in manifest.items():
            tid = int(tid_s)
            if e["kind"] == "master":
                mfn = e["master"]
                if mfn not in cache:
                    im = Image.open(MASTERS / mfn).convert("RGBA")
                    cache[mfn] = {
                        suf: (im if px == 512 else im.resize((px, px), Image.LANCZOS))
                        for suf, px in SUFS
                    }
                variants = cache[mfn]
                for suf, _px in SUFS:
                    dst = flag / ("e_%06d%s.png" % (tid, suf))
                    if dst.exists():
                        shutil.copy2(dst, bak / dst.name)
                    variants[suf].save(dst)
                    written.append(dst)
            elif e["kind"] == "copy":
                src = int(e["source_team"])
                for suf, _px in SUFS:
                    sp = flag / ("e_%06d%s.png" % (src, suf))
                    if not sp.exists() or not png_rgba8(sp):
                        raise SystemExit("escudo origen malo: %s" % sp)
                    dst = flag / ("e_%06d%s.png" % (tid, suf))
                    if dst.exists():
                        shutil.copy2(dst, bak / dst.name)
                    shutil.copyfile(sp, dst)
                    written.append(dst)
            else:
                raise SystemExit("kind desconocido: %r" % e.get("kind"))
        n = verify(root, manifest)
        (bak / "manifest.json").write_text(
            json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8"
        )
        print("escrito y verificado: %d equipos. respaldo: %s" % (n, bak))
        return 0
    except Exception:
        for p in written:
            old = bak / p.name
            if old.exists():
                shutil.copy2(old, p)
        raise


if __name__ == "__main__":
    sys.exit(main())
