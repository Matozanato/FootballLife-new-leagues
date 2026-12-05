r"""faceguess.py -- the face of the regen face pool that looks most like a player's miniface
(mato 22.11.2026, "lice po minifaceu"; approved 05.12.2026: the skin and the hair colour first).

A world's own player with only a portrait (a miniface: lbplayers.new_face_lines' "newfaces3d")
wears a 3D face of the pool (fl26regen). Before, the face was his id's pick within his nationality's
group, any skin: a dark-skinned player of a "light" country got a light face as often as his
group has them. Build now reads his miniface with two small linear models and names the face
in fl26world.txt ("poolface <id>:<k>", fl26regen.c picked_face; k = the face's place in
fl26regen_faces.bin, which facepool.py keeps for every face).

  the picture   the head cut by its own frame (facemini.frame: top, neck, cx), 16 x 16 RGBA,
                colour times alpha, plus five numbers of the frame (FEATURES numbers)
  SKIN          the skin band, light (game skin 1-2), middle (3-4), dark (5-6): a logistic
                model, times the share of each band among the faces of his group to the
                power PRIOR -- right for 73.8 % of 18,062 portraits of the game in a five-fold
                test (dark-skinned players 79.7 %); the group alone, as the pool drew it
                before, 53.5 % (dark 41.5 %)
  HAIR          sqrt(hair r, g, b / 63): a ridge model, median error 0.083 (the mean 0.118)
  the face      the faces of his group in that band (none: every face of the pool in that
                band), the ones nearest his hair colour (the pool has 5-9 hair colours per
                group: every face within NEAR of the nearest, or the FEWEST nearest within FAR
                of it -- a face worn twice is better than black hair gone blond), one
                of those by his id -- the same face every Build, and alike players do not all
                wear one face

The weights are in faceguess_model.py, made by the training of 05.12.2026 (the game's portraits,
dt14_all.cpk, with the looks the game gives those players, PlayerAppearance.bin; scikit-learn,
not needed here: Build only multiplies). Beard and hair length are not read yet: the game's
own looks often do not match the photo there (05.12. findings, notes/lice-po-minifaceu-0512.md).

  python faceguess.py <picture.dds|png> ...     the band and the hair colour of each picture
"""
import base64
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

G = 16                  # the head's cut, G x G
PRIOR = 0.25            # the weight of the group's share of each skin band (0: the picture alone)
NEAR = 0.05             # faces this much farther than the nearest hair colour are as near
FEWEST = 24             # at least this many faces to spread alike players over ...
FAR = 0.12              # ... but none this much farther than the nearest (hair error: median 0.083)
BANDS = ("light", "middle", "dark")


def band_of(skin):
    """the game's skin colour 1-6 -> 0 light, 1 middle, 2 dark"""
    return 0 if skin <= 2 else 1 if skin <= 4 else 2


def _model():
    import numpy as np
    import faceguess_model as M
    dec = lambda s: np.frombuffer(base64.b64decode(s), "<f4").astype(np.float64)
    n = M.FEATURES
    return (dec(M.SKIN_W).reshape(3, n), dec(M.SKIN_B), dec(M.HAIR_W).reshape(3, n), dec(M.HAIR_B))


_M = None


def model():
    global _M
    if _M is None:
        _M = _model()
    return _M


_HEADERS = {}


def _dxt5_header(w, h):
    """the 128-byte DDS header Pillow writes itself for a w x h DXT5 picture (it wants a pitch it
    can read, facemini.read_picture), made once per size"""
    if (w, h) not in _HEADERS:
        import io
        from PIL import Image
        b = io.BytesIO()
        Image.new("RGBA", (w, h)).save(b, "DDS", pixel_format="DXT5")
        _HEADERS[w, h] = b.getvalue()[:128]
    return _HEADERS[w, h]


def frame(mask):
    """facemini.frame, the same numbers (test_faceguess checks it): facemini needs scipy, which
    Mod Studio's exe has not got -- the framing of a portrait's mask (bool, square), in pixels of
    a 128 picture: {top, headw, cx, neck, bottomw}; None with nothing in it"""
    import numpy as np
    n = mask.shape[0]
    s = 128 / float(n)
    rows = np.where(mask.any(axis=1))[0]
    if not len(rows):
        return None
    left = np.where(mask.any(axis=1), mask.argmax(axis=1), 0)
    right = np.where(mask.any(axis=1), n - 1 - mask[:, ::-1].argmax(axis=1), -1)
    w = right - left + 1
    top = rows[0]
    half = slice(top, min(n, top + int(0.47 * n)))
    hw_row = top + int(w[half].argmax())
    mid = slice(top + int(0.20 * n), min(n, top + int(0.35 * n)))
    cx = float(np.median((left[mid] + right[mid]) / 2.0)) if w[mid].max() > 0 else n / 2.0
    below = w[hw_row + int(0.08 * n):]
    neck = hw_row + int(0.08 * n) + int(below.argmin()) if len(below) else n
    return {"top": round(float(top) * s, 1), "headw": round(float(w[half].max()) * s, 1), "cx": round(cx * s, 1),
            "neck": round(float(neck) * s, 1), "bottomw": round(float(max(w[-1], 0)) * s, 1)}


def picture(path):
    """a portrait file (.dds, also WESYS-packed, or .png) -> RGBA image"""
    import facepool
    from PIL import Image
    import io
    if path.lower().endswith(".dds"):
        data = facepool._unwesys(open(path, "rb").read())
        if data[:4] != b"DDS ":
            raise ValueError("not a dds")
        h, w = struct.unpack_from("<II", data, 12)
        if data[84:88] == b"DXT5":
            data = _dxt5_header(w, h) + data[128:128 + w * h]
        return Image.open(io.BytesIO(data)).convert("RGBA")
    return Image.open(path).convert("RGBA")


def features(im):
    """the numbers the models read, or None when the picture has no figure"""
    import numpy as np
    from PIL import Image
    im = im.convert("RGBA").resize((128, 128), Image.BILINEAR)
    a = np.asarray(im, np.float32) / 255.0
    fr = frame(a[..., 3] > 0.5)
    if fr is None:
        return None
    top, neck, cx, hw = fr["top"], fr["neck"], fr["cx"], fr["headw"]
    H = max(neck - top, 30.0)
    S = H * 1.1
    crop = im.crop((int(round(cx - S / 2)), int(round(top)), int(round(cx + S / 2)),
                    int(round(top + S)))).resize((G, G), Image.BOX)
    c = np.asarray(crop, np.float32) / 255.0
    rgb = c[..., :3] * c[..., 3:4]
    return np.concatenate([rgb.reshape(-1), c[..., 3].reshape(-1),
                           np.array([top / 128, neck / 128, hw / 128, H / max(hw, 1), fr["bottomw"] / 128],
                                    np.float32)]).astype(np.float64)


def guess(im):
    """(the chances of the three skin bands, sqrt(hair r, g, b / 63)) of a picture; None
    without a figure"""
    import numpy as np
    v = features(im)
    if v is None:
        return None
    sw, sb, hw, hb = model()
    z = sw @ v + sb
    p = np.exp(z - z.max())
    return p / p.sum(), np.clip(hw @ v + hb, 0.0, 1.0)


def mix(x):
    """the DLL's spread of an id (fl26regen.c mix, splitmix64)"""
    x = (x + 0x9E3779B97F4A7C15) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 30)) * 0xBF58476D1CE4E5B9) & 0xFFFFFFFFFFFFFFFF
    x = ((x ^ (x >> 27)) * 0x94D049BB133111EB) & 0xFFFFFFFFFFFFFFFF
    return x ^ (x >> 31)


class Pool:
    """the faces of a pack (fl26regen_faces.bin), by group and skin band, with their hair colour"""

    def __init__(self, data):
        import numpy as np
        import facepool
        _v, self.natmap, faces = facepool.read_pack(data)
        self.n = len(faces)
        self.group = np.array([g for g, _k, _b in faces])
        looks = [facepool.decode(b) for _g, _k, b in faces]
        self.band = np.array([band_of(d["skin"]) for d in looks])
        self.hair = np.sqrt(np.array([[d["hair_r"], d["hair_g"], d["hair_b"]] for d in looks], np.float64) / 63.0)
        self.share, self.cell = {}, {}
        for g in set(self.group.tolist()):
            c = np.bincount(self.band[self.group == g], minlength=3) + 1.0
            self.share[g] = c / c.sum()
        for b in range(3):
            self.cell[None, b] = np.where(self.band == b)[0]
            for g in self.share:
                self.cell[g, b] = np.where((self.group == g) & (self.band == b))[0]

    def group_of(self, nat):
        return self.natmap[nat] if 0 <= nat < len(self.natmap) else 0xFF

    def pick(self, pid, nat, chances, hair):
        """(face k, band) for player pid of nationality nat with these guesses"""
        import numpy as np
        g = self.group_of(nat)
        share = self.share.get(g)
        post = chances * (share ** PRIOR if share is not None else 1.0)
        b = int(post.argmax())
        idx = self.cell.get((g, b), ())
        if not len(idx):
            idx = self.cell[None, b]
        if not len(idx):
            idx = np.arange(self.n)
        d = np.sqrt(((self.hair[idx] - hair) ** 2).sum(1))
        order = np.argsort(d, kind="stable")
        n = max(int((d <= d[order[0]] + NEAR).sum()), min(FEWEST, int((d <= d[order[0]] + FAR).sum())))
        return int(idx[order[mix(pid ^ 0xFACE) % n]]), b


def pool_faces(portraits, nat_of, pool_data, log=print):
    """[(player id, face k)] for the players of `portraits` [(id, picture path)] whose picture
    can be read; nat_of {id: nationality}; pool_data the bytes of fl26regen_faces.bin"""
    pool = Pool(pool_data)
    out, bad, counts = [], 0, [0, 0, 0]
    for pid, path in sorted(portraits):
        try:
            g = guess(picture(path))
        except Exception:                              # a broken picture: his id's own pick, Build goes on
            g = None
        if g is None or pid not in nat_of:
            bad += 1
            continue
        k, b = pool.pick(pid, nat_of[pid], *g)
        out.append((pid, k))
        counts[b] += 1
    log("  faces by miniface: %d players (%s), %d pictures not read"
        % (len(out), ", ".join("%d %s" % (c, n) for c, n in zip(counts, BANDS)), bad))
    return out


def pool_lines(pairs, per=64):
    """the world file's "poolface <id>:<k>" lines"""
    t = ["%d:%d" % p for p in pairs]
    return ["poolface " + " ".join(t[k:k + per]) for k in range(0, len(t), per)]


def nationalities(players, rec=312):
    """{player id: nationality} of a Player.bin's bytes"""
    return {struct.unpack_from("<I", players, i * rec + 8)[0]:
            (int.from_bytes(players[i * rec:(i + 1) * rec], "little") >> 233) & 511
            for i in range(len(players) // rec)}


def main(a):
    if not a:
        raise SystemExit(__doc__)
    for p in a:
        g = guess(picture(p))
        if g is None:
            print(p, "no figure")
            continue
        ch, hair = g
        print("%s  skin %s (%s)  hair rgb %s" % (p, BANDS[int(ch.argmax())],
                                                 " ".join("%.2f" % x for x in ch),
                                                 " ".join("%d" % round(x * x * 63) for x in hair)))


if __name__ == "__main__":
    main(sys.argv[1:])
