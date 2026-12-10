"""Give clubs with a placeholder crest the real one from a world pack or from their own twin.

    python tools/fl27_pack_crests.py <game dir> [--pack <zip> ...] [--backup <dir>] [--apply]

Of the world's 18784 clubs, 3126 show a mkcrests placeholder (a ring with the club's number or
abbreviation): most of Uruguay, Peru, Ecuador and Paraguay. The world packs the clubs came from
(D:\\Fusion\\OFCGigapack.zip, D:\\GigaPack-1.0.zip: a _FL26Megapack root with its own Team.bin and
crests keyed by its own team ids) and the world itself hold real crests for part of them. Three
sources, first one that has a crest wins, never over a crest of the club's own:

  same id    the pack has the club's id, in the same country, with a name that shares a word
             (73479 "Universidad Catolica" <- the OFC pack's 73479 "U. Catolica del Ecuador")
  same name  the pack has one club of that country with the same name (key(): accents, case,
             FC/SC/Club and the like left out; "Deportivo" kept, so "Cuenca Futbol Club" is not
             "Deportivo Cuenca")
  twin       the world holds the club twice and the other id has a crest (70135 Barcelona SC
             <- 2658 Barcelona SC)

Packs are tried in the order given (--pack, default: OFC then GigaPack). A pack crest that is a
placeholder itself is passed over. Every size and variant of the source (e_<id>_r, _r_l, _r_ll,
_r_w*, _r_b*) is written under the club's id; with --apply the placeholders replaced go to the
backup folder first. Without --apply it only reports.

--variants: a club of the game also has a light and a dark crest (e_<id>_r_w*, _r_b*, which
mkcrests writes as copies of the main one). Where the main crest is real and a light or dark one
is still a placeholder (FC Barcelona's after its main crest came back from dt15), the variant
becomes the real crest of the same size.
"""

import io
import re
import shutil
import struct
import sys
import time
import unicodedata
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_placeholder_crests as P
import lbplayers
import mkcrests
import pesdb

PACKS = [r"D:\Fusion\OFCGigapack.zip", r"D:\GigaPack-1.0.zip"]
DROP = {"fc", "sc", "cf", "ac", "afc", "club", "clube", "cd", "ca", "sd", "cs", "the", "de", "del", "da", "do",
        "la", "el", "los", "las"}
GENERIC = {"deportivo", "atletico", "sporting", "union", "real", "universidad", "universitario", "juventud",
           "independiente", "nacional", "social", "cultural", "sociedad", "asociacion", "futbol", "football",
           "united", "city", "sport", "sports", "athletic", "racing", "estrella", "ecuador", "peru", "uruguay"}
CREST = re.compile(r"symbol/flag/e_(\d{6})(_r(?:_[lwb][^/]*)?)\.png$")


def clubs_of(raw):
    """{tid: (name, country)} of the clubs (national teams left out) of a Team.bin's bytes"""
    out = {}
    for o in range(0, len(raw) - mkcrests.REC + 1, mkcrests.REC):
        r = raw[o:o + mkcrests.REC]
        if r[lbplayers.T_NATIONAL] & 0x80:
            continue
        tid = struct.unpack_from("<I", r, mkcrests.ID_OFF)[0]
        out[tid] = (r[mkcrests.NAME_OFF:mkcrests.NAME_OFF + mkcrests.NAME_LEN].split(b"\0")[0].decode("utf-8", "replace"),
                    (struct.unpack_from("<I", r, lbplayers.T_COUNTRY)[0] >> 2) & 0x1ff)
    return out


def words(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\b(futbol|football|futebol)\s+club[e]?\b", " fc ", s)
    return [w for w in re.findall(r"[a-z0-9]+", s) if w not in DROP]


def key(name):
    return "".join(words(name))


def tag(name):
    """the bracketed part a name tells a namesake apart by: Provincial (EL) is not Provincial"""
    m = re.search(r"\(([^)]*)\)", name)
    if not m:
        return ""
    s = unicodedata.normalize("NFKD", m.group(1)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]", "", s)


def alike(a, b):
    """the same club's two names: the same key, or a shared word of 4+ letters that says more than
    "Deportivo" or "Universidad" does"""
    if key(a) == key(b):
        return True
    wa = {w for w in words(a) if len(w) >= 4 and w not in GENERIC}
    return bool(wa & {w for w in words(b) if len(w) >= 4 and w not in GENERIC})


class Source:
    """crest files by team id, from a pack zip or from the livecpk folder"""

    def __init__(self, name, files, read):
        self.name, self.files, self.read = name, files, read

    def variants(self, tid):
        return self.files.get(tid, {})

    def real(self, tid):
        v = self.variants(tid)
        if "_r" not in v:
            return False
        from PIL import Image
        try:
            im = Image.open(io.BytesIO(self.read(v["_r"])))
            return not (P.is_placeholder(im, tid) or P.is_any_placeholder(im))
        except Exception:
            return False


def pack_source(path):
    zf = zipfile.ZipFile(path)
    files, team = {}, None
    for n in zf.namelist():
        m = CREST.search(n)
        if m:
            files.setdefault(int(m.group(1)), {})[m.group(2)] = n
        elif n.endswith("/pesdb/Team.bin") and "_FL26Megapack" in n:
            team = n
    src = Source(Path(path).name, files, zf.read)
    src.clubs = clubs_of(pesdb.wesys_unpack(zf.read(team))) if team else {}
    return src


def folder_source(flags):
    files = {}
    for p in flags.iterdir():
        m = CREST.search("symbol/flag/" + p.name)
        if m:
            files.setdefault(int(m.group(1)), {})[m.group(2)] = p
    return Source("livecpk", files, lambda p: Path(p).read_bytes())


def plan(world, here, packs):
    """[(tid, source, source tid, how)] for every club of world whose _r crest in here is a
    placeholder or missing"""
    out = []
    by_key = {}
    for t, (n, c) in world.items():
        if here.real(t):
            by_key.setdefault((c, key(n)), []).append(t)
    pack_keys = []
    for pk in packs:
        d = {}
        for t, (n, c) in pk.clubs.items():
            d.setdefault((c, key(n)), []).append(t)
        pack_keys.append(d)
    for t, (n, c) in sorted(world.items()):
        if here.real(t) or ("_r_w" in here.variants(t) and "_r" not in here.variants(t)):
            continue
        got = None
        for pk, keys in zip(packs, pack_keys):
            pc = pk.clubs.get(t)
            if pc and pc[1] == c and alike(pc[0], n) and pk.real(t):
                got = (t, pk, t, "same id")
                break
            cand = [x for x in keys.get((c, key(n)), []) if pk.real(x) and tag(pk.clubs[x][0]) == tag(n)]
            if key(n) and len(cand) == 1 and not (cand[0] in world and cand[0] != t and here.real(cand[0])):
                got = (t, pk, cand[0], "same name")
                break
        if not got:
            tw = [x for x in by_key.get((c, key(n)), []) if x != t and tag(world[x][0]) == tag(n)]
            if key(n) and len(tw) == 1:
                got = (t, here, tw[0], "twin")
        if got:
            out.append(got)
    return out


def variant_plan(flags):
    """[(variant file, main file)]: each light/dark crest that is a placeholder while the main
    crest of its size is real"""
    from PIL import Image
    out = []
    here = folder_source(flags)
    for t, v in sorted(here.files.items()):
        if "_r" not in v:
            continue
        mains = {}
        for var, path in v.items():
            m = re.fullmatch(r"_r_([wb])(_l|_ll)?", var)
            if not m:
                continue
            main = v.get("_r" + (m.group(2) or ""))
            if not main:
                continue
            if main not in mains:
                im = Image.open(main)
                mains[main] = not (P.is_placeholder(im, t) or P.is_any_placeholder(im))
            if not mains[main]:
                continue
            im = Image.open(path)
            if P.is_placeholder(im, t) or P.is_any_placeholder(im):
                out.append((path, main))
    return out


def write(todo, flags, backup):
    from PIL import Image
    n = 0
    for t, src, st, _how in todo:
        for var, ref in src.variants(st).items():
            dst = flags / ("e_%06d%s.png" % (t, var))
            if dst.exists():
                try:
                    im = Image.open(dst)
                    if not (P.is_placeholder(im, t) or P.is_any_placeholder(im)):
                        continue
                except Exception:
                    continue
                shutil.copy2(dst, backup / dst.name)
            dst.write_bytes(src.read(ref))
            n += 1
    return n


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("--"):
        print(__doc__)
        return 1
    game = Path(a[0])
    flags = game / P.FLAG_DIR
    packs = [a[i + 1] for i, v in enumerate(a) if v == "--pack"] or [p for p in PACKS if Path(p).exists()]
    world = clubs_of(pesdb.wesys_unpack((game / P.TEAM_BIN).read_bytes()))
    here = folder_source(flags)
    srcs = [pack_source(p) for p in packs]
    if "--variants" in a:
        vt = variant_plan(flags)
        print("light/dark crests that are placeholders under a real crest: %d file(s), %d club(s)"
              % (len(vt), len({Path(d).name[2:8] for d, _m in vt})))
        if "--apply" in a and vt:
            backup = Path(a[a.index("--backup") + 1]) if "--backup" in a else \
                Path(r"D:\FL27-backups\escudos-variantes-%s" % time.strftime("%Y%m%d-%H%M%S"))
            backup.mkdir(parents=True, exist_ok=True)
            for d, m in vt:
                shutil.copy2(d, backup / Path(d).name)
                shutil.copyfile(m, d)
            print("written %d; the placeholders are in %s" % (len(vt), backup))
        return 0
    todo = plan(world, here, srcs)
    kinds = {}
    for t, src, st, how in todo:
        kinds[(src.name, how)] = kinds.get((src.name, how), 0) + 1
    print("clubs given a real crest: %d" % len(todo))
    for (s, how), v in sorted(kinds.items()):
        print("  %-22s %-9s %d" % (s, how, v))
    for t, src, st, how in todo:
        sn = (src.clubs.get(st) or world.get(st) or ("?", 0))[0] if src is not here else world[st][0]
        print("  %6d %-30s <- %-15s %6d %-30s (%s)" % (t, world[t][0][:30], src.name[:15], st, sn[:30], how))
    if "--apply" not in a or not todo:
        print("(sin aplicar)" if "--apply" not in a else "nothing to do")
        return 0
    backup = Path(a[a.index("--backup") + 1]) if "--backup" in a else \
        Path(r"D:\FL27-backups\escudos-paquetes-%s" % time.strftime("%Y%m%d-%H%M%S"))
    backup.mkdir(parents=True, exist_ok=True)
    print("written %d crest file(s); the placeholders are in %s" % (write(todo, flags, backup), backup))
    return 0


if __name__ == "__main__":
    sys.exit(main())
