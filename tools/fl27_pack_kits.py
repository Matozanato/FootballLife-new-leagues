"""Install the kits of a world pack for the world's clubs that are the pack's clubs.

    python tools/fl27_pack_kits.py <game dir> [--pack <zip> ...] [--backup <dir>] [--apply]

The world packs (D:\\Fusion\\OFCGigapack.zip: 5298 clubs) carry their kits for Kit Server under
SiderAddons/content/kit-server/<path>, with a map.txt keyed by the pack's own team ids. The game's
common\\kits.lua reads SiderAddons\\content\\kits (its map.txt held no team), so no club of the
world had a kit of its own.

A world club takes a pack club's kits as fl27_pack_crests.py takes its crest: the same id in the
same country with a name that shares a word, or the one pack club of that country with the same
name. Packs are tried in the order given (default OFC, then GigaPack); the folder of a later pack
goes under its own first segment (<segment>-<pack>) so two packs never share a folder. Folder names
are written in plain ASCII ("Atletico Ottawa"): the pack's file names already are, and Lua's io on
Windows opens paths in the ANSI code page.

With --apply the matched clubs' folders are copied into content\\kits (a file already there with
the same size is left alone) and map.txt gets one line per club inside its own block:

    # fl27_pack_kits: begin
    73481, "_FL26Megapack\\LigaPro\\Delfin SC"   # Delfin <- OFCGigapack.zip 73481
    # fl27_pack_kits: end

A club that already has a line of its own outside the block keeps it. map.txt is copied to the
backup folder first. Without --apply it only reports.
"""

import re
import shutil
import sys
import time
import unicodedata
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_pack_crests as K
import pesdb

PACKS = [r"D:\Fusion\OFCGigapack.zip", r"D:\GigaPack-1.0.zip"]
KIT_SERVER = "SiderAddons/content/kit-server/"
KITS = "SiderAddons/content/kits"
TEAM_BIN = "SiderAddons/livecpk/_FL26Fusion/common/etc/pesdb/Team.bin"
BEGIN, END = "# fl27_pack_kits: begin", "# fl27_pack_kits: end"
LINE = re.compile(r"^\s*(\d+)\s*,\s*\"?([^\"#]*)")


def read_map(text):
    """{tid: path} of a kits map.txt's lines"""
    out = {}
    for line in text.splitlines():
        m = LINE.match(line.split("#", 1)[0])
        if m:
            out[int(m.group(1))] = m.group(2).strip()
    return out


class Pack:
    def __init__(self, name, clubs, kits, read=None, names=()):
        self.name, self.clubs, self.kits, self.read, self.names = name, clubs, kits, read, names
        self._files = None

    def files(self, path):
        """the pack's file names under one kit folder of its map"""
        if self._files is None:
            want = {KIT_SERVER + norm(p) + "/" for p in self.kits.values()}
            self._files = {}
            for n in self.names:
                if not n.startswith(KIT_SERVER) or n.endswith("/"):
                    continue
                d = n
                while "/" in d[len(KIT_SERVER):]:
                    d = d[:d.rindex("/", 0, len(d) - 1) + 1]
                    if d in want:
                        self._files.setdefault(d, []).append(n)
                        break
        return self._files.get(KIT_SERVER + norm(path) + "/", [])


def norm(path):
    return "/".join(x for x in re.split(r"[\\/]+", path) if x)


def open_pack(path):
    zf = zipfile.ZipFile(path)
    names = zf.namelist()
    team = next(n for n in names if n.endswith("/pesdb/Team.bin") and "_FL26Megapack" in n)
    kits = read_map(zf.read(KIT_SERVER + "map.txt").decode("utf-8", "replace")) \
        if KIT_SERVER + "map.txt" in names else {}
    return Pack(Path(path).name, K.clubs_of(pesdb.wesys_unpack(zf.read(team))), kits, zf.read, names)


def plan(world, packs):
    """{world tid: (pack index, pack tid, pack path)}"""
    out = {}
    for i, pk in enumerate(packs):
        keys = {}
        for t in pk.kits:
            if t in pk.clubs:
                n, c = pk.clubs[t]
                keys.setdefault((c, K.key(n)), []).append(t)
        for t, (n, c) in world.items():
            if t in out:
                continue
            pc = pk.clubs.get(t)
            if t in pk.kits and pc and pc[1] == c and K.alike(pc[0], n):
                out[t] = (i, t, pk.kits[t])
                continue
            cand = keys.get((c, K.key(n)), [])
            if K.key(n) and len(cand) == 1 and K.tag(pk.clubs[cand[0]][0]) == K.tag(n):
                out[t] = (i, cand[0], pk.kits[cand[0]])
    return out


FOLD = str.maketrans({"ø": "o", "Ø": "O", "ł": "l", "Ł": "L", "ß": "ss", "æ": "ae", "Æ": "AE", "đ": "d",
                      "Đ": "D", "ı": "i", "þ": "th", "Þ": "Th", "ð": "d", "œ": "oe", "Œ": "OE"})


def plain(part):
    """a folder name in plain ASCII (Lua's io on Windows opens paths in the ANSI code page, so
    "Atlético Ottawa" becomes "Atletico Ottawa"); "" when nothing of it is Latin"""
    s = unicodedata.normalize("NFKD", part.translate(FOLD)).encode("ascii", "ignore").decode()
    s = re.sub(r'[<>:"|?*#\x00-\x1f]', "_", s)
    return re.sub(r"\s+", " ", s).strip(" .")


def dests(folders, packs):
    """{(pack index, pack path): folder under content\\kits}, plain ASCII and one folder each; a
    later pack's folders go under its own first segment"""
    out, taken = {}, set()
    for i, p in sorted(folders):
        parts = [plain(x) for x in norm(p).split("/")]
        parts = [x or "club%d" % k for k, x in enumerate(parts)]
        if i:
            parts[0] = "%s-%s" % (parts[0], re.sub(r"[^A-Za-z0-9]+", "", Path(packs[i].name).stem))
        d, n = "\\".join(parts), 2
        while d.lower() in taken:
            d, n = "\\".join(parts) + " %d" % n, n + 1
        taken.add(d.lower())
        out[(i, p)] = d
    return out


def merge_map(text, lines):
    """map.txt's text with its fl27_pack_kits block replaced by lines (before "# end of map" when
    the file has that line)"""
    rows = text.splitlines()
    if BEGIN in rows and END in rows:
        a, b = rows.index(BEGIN), rows.index(END)
        rows = rows[:a] + rows[b + 1:]
    block = [BEGIN] + lines + [END]
    end = next((k for k, r in enumerate(rows) if r.strip().lower() == "# end of map"), len(rows))
    return "\n".join(rows[:end] + block + rows[end:]) + "\n"


def pending(text, world, packs):
    """(the plan without the clubs map.txt already gives a line of their own outside the block,
    those clubs' lines)"""
    rows = text.splitlines()
    outside = text
    if BEGIN in rows and END in rows:
        outside = "\n".join(rows[:rows.index(BEGIN)] + rows[rows.index(END) + 1:])
    own = read_map(outside)
    return {t: v for t, v in plan(world, packs).items() if t not in own}, own


def copy_kits(pack, path, to):
    """the files of one pack kit folder into the folder `to`; (written, kept)"""
    pre = KIT_SERVER + norm(path) + "/"
    w = kept = 0
    for n in pack.files(path):
        out = to / n[len(pre):]
        data = pack.read(n)
        if out.exists() and out.stat().st_size == len(data):
            kept += 1
            continue
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
        w += 1
    return w, kept


def main():
    a = sys.argv[1:]
    if not a or a[0].startswith("--"):
        print(__doc__)
        return 1
    game = Path(a[0])
    paths = [a[i + 1] for i, v in enumerate(a) if v == "--pack"] or [p for p in PACKS if Path(p).exists()]
    world = K.clubs_of(pesdb.wesys_unpack((game / TEAM_BIN).read_bytes()))
    kits = game / KITS
    mapf = kits / "map.txt"
    text = mapf.read_text(encoding="utf-8", errors="replace") if mapf.exists() else "# end of map\n"
    packs = [open_pack(p) for p in paths]
    todo, own = pending(text, world, packs)
    folders = {(i, p) for i, _pt, p in todo.values()}
    by = {}
    for i, _pt, _p in todo.values():
        by[packs[i].name] = by.get(packs[i].name, 0) + 1
    print("world clubs given a pack's kits: %d (%s), %d kit folder(s); %d club(s) keep their own line"
          % (len(todo), ", ".join("%s %d" % kv for kv in by.items()), len(folders), len(own)))
    if "--apply" not in a or not todo:
        print("(sin aplicar)" if "--apply" not in a else "nothing to do")
        return 0
    backup = Path(a[a.index("--backup") + 1]) if "--backup" in a else \
        Path(r"D:\FL27-backups\equipaciones-%s" % time.strftime("%Y%m%d-%H%M%S"))
    backup.mkdir(parents=True, exist_ok=True)
    if mapf.exists():
        shutil.copy2(mapf, backup / "map.txt")
    where = dests(folders, packs)
    w = kept = 0
    for k, (i, p) in enumerate(sorted(folders)):
        dw, dk = copy_kits(packs[i], p, kits / where[(i, p)])
        w, kept = w + dw, kept + dk
        if k % 500 == 499:
            print("  %d of %d folders" % (k + 1, len(folders)), flush=True)
    lines = ['%d, "%s"   # %s <- %s %d' % (t, where[(i, p)], world[t][0].replace("#", ""), packs[i].name, pt)
             for t, (i, pt, p) in sorted(todo.items())]
    mapf.write_text(merge_map(text, lines), encoding="utf-8")
    print("written %d file(s), %d already there; map.txt has %d line(s) in its block; backup %s"
          % (w, kept, len(lines), backup))
    return 0


if __name__ == "__main__":
    sys.exit(main())
