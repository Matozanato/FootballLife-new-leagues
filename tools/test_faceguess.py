"""faceguess.py: the face of the pool by a player's miniface (mato 05.12.2026: skin band + hair
colour), and Build's "poolface <id>:<k>" lines for portrait-only players (lbplayers.new_face_lines).

Synthetic pictures and the pool built from the repository (facepool.pool_pack), no game assets.
Run: python tools/test_faceguess.py
"""
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
from PIL import Image, ImageDraw

import faceguess as FG
import faceguess_model
import facepool
import lbplayers

N = 0


def check(name, ok, detail=""):
    global N
    assert ok, "%s %s" % (name, detail)
    N += 1
    print("PASS: %s %s" % (name, detail))


def figure(skin, hair=(30, 20, 15)):
    """a portrait-like figure: hair cap, head, neck and shoulders on a clear background"""
    im = Image.new("RGBA", (128, 128), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle((20, 100, 108, 127), fill=(60, 60, 90, 255))          # shirt
    d.rectangle((54, 80, 74, 104), fill=skin + (255,))                  # neck
    d.ellipse((38, 18, 90, 90), fill=skin + (255,))                     # head
    d.chord((36, 12, 92, 60), 180, 360, fill=hair + (255,))             # hair
    return im


def main():
    sw, sb, hw, hb = FG.model()
    check("model shapes", sw.shape == (3, faceguess_model.FEATURES) and hw.shape == (3, faceguess_model.FEATURES)
          and sb.shape == (3,) and hb.shape == (3,))
    import facemini
    import glob
    rs = np.random.RandomState(3)
    for m in [np.asarray(figure((200, 160, 130)))[..., 3] > 127] + [rs.rand(128, 128) > q for q in (0.3, 0.9, 0.999)]:
        assert FG.frame(m) == facemini.frame(m), (FG.frame(m), facemini.frame(m))
    check("frame is facemini.frame", FG.frame(np.zeros((128, 128), bool)) is None)
    import re
    src = open(FG.__file__.replace(".pyc", ".py"), encoding="utf-8").read()
    check("no facemini or scipy import (the exe has no scipy)",
          not re.search(r"^\s*(import|from)\s+(facemini|scipy)", src, re.M))
    v = FG.features(figure((200, 160, 130)))
    check("features of a figure", v is not None and v.shape == (faceguess_model.FEATURES,))
    check("empty picture has no figure", FG.guess(Image.new("RGBA", (128, 128), (0, 0, 0, 0))) is None)

    light = FG.guess(figure((235, 200, 175)))[0]
    dark = FG.guess(figure((80, 52, 36)))[0]
    check("darker skin, higher chance of the dark band", dark[2] > light[2] and light[0] > dark[0],
          "light %s dark %s" % (np.round(light, 2), np.round(dark, 2)))
    blond = FG.guess(figure((220, 185, 160), hair=(220, 190, 120)))[1]
    black = FG.guess(figure((220, 185, 160), hair=(15, 12, 10)))[1]
    check("lighter hair, lighter hair colour", blond.sum() > black.sum(),
          "%s vs %s" % (np.round(blond, 2), np.round(black, 2)))

    data = facepool.pool_pack()
    pool = FG.Pool(data)
    check("pool read", pool.n > 30000 and len(pool.share) > 3, "%d faces" % pool.n)
    nat = next(n for n in range(len(pool.natmap)) if pool.natmap[n] != 0xFF)
    g = pool.natmap[nat]
    ch = {b: np.eye(3)[b] * 0.98 + 0.01 for b in range(3)}
    hair = np.sqrt(np.array([20, 14, 9]) / 63.0)
    for b in range(3):
        k, got = pool.pick(200001, nat, ch[b], hair)
        has = ((pool.group == g) & (pool.band == b)).any()
        check("band %s face" % FG.BANDS[b], got == b and pool.band[k] == b and (pool.group[k] == g or not has),
              "k %d group %d" % (k, pool.group[k]))
    k1 = pool.pick(200001, nat, ch[2], hair)[0]
    check("same id, same face", k1 == pool.pick(200001, nat, ch[2], hair)[0])
    gbig = max(pool.share, key=lambda x: int(((pool.group == x) & (pool.band == 0)).sum()))
    nbig = next(n for n in range(len(pool.natmap)) if pool.natmap[n] == gbig)
    ks = {pool.pick(200001 + i, nbig, ch[0], hair)[0] for i in range(40)}
    check("alike players of a big group spread over faces", len(ks) > 30, "%d faces for 40 players" % len(ks))
    d1 = np.sqrt(((pool.hair[k1] - hair) ** 2).sum())  # within NEAR, or among the FEWEST nearest
    same = np.where((pool.group == g) & (pool.band == 2))[0]
    ds = np.sort(np.sqrt(((pool.hair[same] - hair) ** 2).sum(1)))
    check("hair colour near the nearest", d1 <= ds[0] + FG.FAR + 1e-9,
          "%.3f vs nearest %.3f" % (d1, ds[0]))
    for gg in sorted(pool.share):
        for bb in range(3):
            sel = np.where((pool.group == gg) & (pool.band == bb))[0]
            if not len(sel):
                continue
            gn = next(n for n in range(len(pool.natmap)) if pool.natmap[n] == gg)
            for hc in (np.sqrt(np.array(c) / 63.0) for c in ((5, 4, 3), (40, 30, 15), (55, 50, 35))):
                ds = np.sqrt(((pool.hair[sel] - hc) ** 2).sum(1))
                worst = max(np.sqrt(((pool.hair[pool.pick(300000 + i, gn, ch[bb], hc)[0]] - hc) ** 2).sum())
                            for i in range(30))
                assert worst <= ds.min() + FG.FAR + 1e-9, (gg, bb, worst, ds.min())
    check("every group, band and hair: never farther than FAR from the nearest hair colour", True)
    k_out = pool.pick(200001, 511 if pool.natmap[511] == 0xFF else nat, ch[2], hair)
    check("nationality the pool does not place: any face of the band", pool.band[k_out[0]] == 2)
    check("lines split", FG.pool_lines([(1, 2), (3, 4), (5, 6)], per=2) == ["poolface 1:2 3:4", "poolface 5:6"])

    with tempfile.TemporaryDirectory(prefix="fl26-faceguess-") as tmp:
        root = Path(tmp)
        import pesdb

        def table(directory, ids):
            directory.mkdir(parents=True, exist_ok=True)
            raw = bytearray()
            for pid in ids:
                r = bytearray(lbplayers.P_REC)
                r[lbplayers.P_ID:lbplayers.P_ID + 4] = pid.to_bytes(4, "little")
                x = int.from_bytes(r, "little") | (nat << 233)
                raw.extend(x.to_bytes(lbplayers.P_REC, "little"))
            (directory / "Player.bin").write_bytes(pesdb.wesys_pack(bytes(raw)))

        table(root / "base", [100])
        table(root / "world", [100, 200001, 200002, 200003])
        check("nationality read back", FG.nationalities(pesdb.load("Player", str(root / "world")))[200002] == nat)
        pdark = root / "dark.png"
        figure((80, 52, 36)).save(pdark)
        empty = root / "empty.png"
        Image.new("RGBA", (128, 128), (0, 0, 0, 0)).save(empty)
        logs = []
        lines = lbplayers.new_face_lines(str(root / "base"), str(root / "world"),
                                         portraits=[(200002, str(pdark)), (200003, str(empty))],
                                         pool=lambda: data, log=logs.append)
        pf = [l for l in lines if l.startswith("poolface")]
        check("world lines keep newfaces", lines[:2] == ["newfaces 200001", "newfaces3d 200002-200003"], repr(lines[:2]))
        check("poolface only for the readable portrait", len(pf) == 1 and pf[0].startswith("poolface 200002:"), repr(pf))
        k = int(pf[0].split(":")[1])
        want = pool.pick(200002, nat, *FG.guess(figure((80, 52, 36))))
        check("its face is the pick of its guess", (k, pool.band[k]) == want, "k %d band %d" % (k, pool.band[k]))
        check("log says the count", any("1 players" in m and "1 pictures not read" in m for m in logs), repr(logs))
        check("no pool, no poolface", not any(l.startswith("poolface") for l in lbplayers.new_face_lines(
            str(root / "base"), str(root / "world"), portraits=[(200002, str(pdark))])))
        dds = root / "dark.dds"
        figure((80, 52, 36)).save(dds, pixel_format="DXT5")
        check("a DXT5 .dds reads like the png", FG.guess(FG.picture(str(dds))) is not None
              and int(FG.guess(FG.picture(str(dds)))[0].argmax()) == int(FG.guess(figure((80, 52, 36)))[0].argmax()))

    print("All %d faceguess tests passed." % N)


if __name__ == "__main__":
    main()
