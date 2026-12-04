r"""The crest the game shows for a club of the game (B108, David 17.10.: the Leagues page showed a
dash for the game's clubs in a league of yours -- Zamora, Deportivo Tachira in the Liga FUTVE --
as the world holds only the crests Build drew). Looked for as the game does: in the folders
sider.ini switches on (a crest pack first), then in the game's own .cpk files (download, then
Data, newest first). What comes out of a .cpk is kept in %APPDATA%\FL26ModStudio\cache\crests,
so it is read once. Country flags and league logos share the archive indexes and use separate image caches."""
import glob, hashlib, io, os, re, struct, threading, zlib

from . import filecache

FLAG = "common/render/symbol/flag/"
# licensed, its light version (a club with only light and dark ones: 1600 Spezia, B221), then the game's own
NAMES = ("e_%06d_r_l.png", "e_%06d_r.png", "e_%06d_r_w_l.png", "e_%06d_r_w.png", "e_%06d_f_l.png", "e_%06d_f.png")
CACHE = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "FL26ModStudio", "cache", "crests")
_toc, _lock = {}, threading.Lock()
_flag_lock = threading.Lock()
FLAG_CACHE = os.path.join(os.path.dirname(CACHE), "flags")
LEAGUE_LOGO_CACHE = os.path.join(os.path.dirname(CACHE), "league_logos")
_league_logo_lock = threading.Lock()
PORTRAIT_CACHE = os.path.join(os.path.dirname(CACHE), "portraits")
_portrait_lock = threading.Lock()


def _roots(sider_dir):
    ini = os.path.join(sider_dir, "sider.ini")
    out = []
    try:
        with open(ini, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = re.match(r'\s*cpk\.root\s*=\s*"([^"]+)"', line)
                if m:
                    out.append(os.path.normpath(os.path.join(sider_dir, m.group(1))))
    except OSError:
        pass
    return out


def _cpks(folder):
    return sorted(glob.glob(os.path.join(folder, "download", "*.cpk")), reverse=True) + \
        sorted(glob.glob(os.path.join(folder, "Data", "*.cpk")), reverse=True)


def _names(cpk):
    stamp = filecache.stamp(cpk)
    with _lock:
        if cpk not in _toc or _toc[cpk][0] != stamp:
            import cpkread
            try:
                _toc[cpk] = stamp, set(cpkread.names(cpk))
            except (OSError, ValueError, KeyError, IndexError):
                _toc[cpk] = stamp, set()
        return _toc[cpk][1]


def crest(game, tid, cache=CACHE):
    """the path of club `tid`'s crest picture as the game has it, or None. `game`: a Game (folder,
    sider_dir); no game folder -> None"""
    folder = getattr(game, "folder", "") or ""
    if tid is None or not folder or not os.path.isdir(folder):
        return None
    rels = [FLAG + n % int(tid) for n in NAMES]
    sider = getattr(game, "sider_dir", "") or ""
    for root in _roots(sider) if sider else []:
        for rel in rels:
            p = os.path.join(root, *rel.split("/"))
            if os.path.isfile(p):
                return p
    for rel in rels:
        p = os.path.join(cache, *rel.split("/"))
        if os.path.isfile(p):
            return p
    for c in _cpks(folder):
        names = _names(c)
        for rel in rels:
            if rel in names:
                import cpkread
                try:
                    cpkread.extract(c, cache, [rel])
                except OSError:
                    return None
                p = os.path.join(cache, *rel.split("/"))
                return p if os.path.isfile(p) else None
    return None


PLAYER_PORTRAIT = "common/render/symbol/player/"


def player_portrait(game, pid, cache=PORTRAIT_CACHE, *, read=None):
    """Find a player's loose or packed portrait. A reader can skip invalid images."""
    folder = getattr(game, "folder", "") or ""
    if not folder or not os.path.isdir(folder):
        return None
    read = read or (lambda path: path)
    entry = f"{PLAYER_PORTRAIT}{int(pid)}.dds"
    parts = entry.split("/")
    sider = getattr(game, "sider_dir", "") or ""
    for root in (_roots(sider) if sider else []) + [folder]:
        path = os.path.join(root, *parts)
        if os.path.isfile(path) and (image := read(path)):
            return image
    for archive in _cpks(folder):
        if entry not in _names(archive):
            continue
        identity = repr((os.path.normcase(os.path.abspath(archive)), filecache.stamp(archive)))
        destination = os.path.join(cache, hashlib.sha256(identity.encode()).hexdigest()[:20])
        path = os.path.join(destination, *parts)
        with _portrait_lock:
            if not os.path.isfile(path):
                import cpkread
                try:
                    index = filecache.by_files("player-portrait-index", [archive],
                                               lambda: cpkread.file_index(archive, PLAYER_PORTRAIT))
                    cpkread.extract(archive, destination, [entry], index=index)
                except (OSError, ValueError, KeyError, IndexError):
                    continue
        if os.path.isfile(path) and (image := read(path)):
            return image
    return None


def _flag_rels(fid):
    return [FLAG + "flag_%s%s.png" % (ident, size)
            for size in ("", "_l", "_ll") for ident in dict.fromkeys(("%03d" % fid, str(fid)))]


def _image_preview(path, size, cache_key, *, opener=None):
    """Small transparent PNG for a GUI icon. This can be decoded off the GUI thread."""
    from PIL import Image

    def read():
        with (opener or Image.open)(path) as source:
            image = source.convert("RGBA")
            bounds = image.getchannel("A").getbbox()
            if not bounds:
                return None
            image = image.crop(bounds)
            image.thumbnail(size, Image.Resampling.LANCZOS)
            data = io.BytesIO()
            image.save(data, "PNG")
            return data.getvalue()

    try:
        if not os.path.isfile(path):
            return None
        return filecache.by_files(cache_key, [path], read) if cache_key else read()
    except (OSError, ValueError, Image.DecompressionBombError):
        return None


def portrait_preview(path):
    """The original game's minifaces may wrap a DDS texture in WESYS compression."""
    from PIL import Image
    import pesdb

    def open_portrait(filename):
        with open(filename, "rb") as source:
            if source.read(8)[3:] == b"WESYS":
                source.seek(0)
                try:
                    return Image.open(io.BytesIO(pesdb.wesys_unpack(source.read())))
                except (AssertionError, struct.error, zlib.error) as exc:
                    raise ValueError("Invalid wrapped portrait") from exc
        return Image.open(filename)

    return _image_preview(path, (46, 46), None, opener=open_portrait) if path else None


def _flag_preview(path):
    return _image_preview(path, (48, 32), "game-flag-preview")


def _league_logo_preview(path):
    return _image_preview(path, (64, 64), "game-league-logo-preview")


def league_logos(game, cids, cache=LEAGUE_LOGO_CACHE):
    """Read a batch of original competition emblems off the GUI thread."""
    from mkemblems import VARIANTS

    folder = getattr(game, "folder", "")
    if not folder:
        return {}
    sider = getattr(game, "sider_dir", "")
    roots = [root for root in (_roots(sider) if sider else [])
             if not os.path.isfile(os.path.join(root, "leaguebuilder-plan.json"))]
    roots.append(folder)
    pictures, missing = {}, {}
    suffixes = [suffix for suffix, _size in VARIANTS] + ["", "_b", "_w"]
    for cid in cids:
        rels = [f"common/render/symbol/emblemLc/emb_{cid:04d}{suffix}.png" for suffix in suffixes]
        photo = next((image for root in roots for rel in rels
                      if (image := _league_logo_preview(os.path.join(root, rel)))), None)
        if photo:
            pictures[cid] = photo
        else:
            missing[cid] = rels
    pictures.update(_packed_previews(folder, missing, cache, _league_logo_lock, _league_logo_preview))
    return pictures


def country_flags(game, base, countries, world="", custom=None, cache=FLAG_CACHE, *, include_world=True):
    """Resolve country names to flag icons. Run in a worker. Empty results use the caller's fallback.

    `countries` maps names to known Country.bin IDs, or 0 when the name needs resolving.
    `custom` supplies source pictures from the current recipe, keyed by country name.
    With `include_world=False`, the named world's layer is excluded from the default lookup.
    """
    import mkflags

    def read_countries():
        try:
            return mkflags.countries(mkflags.table("Country", [base]))
        except (OSError, ValueError, SystemExit):
            return {}

    cty = filecache.by_files("flag-countries", [os.path.join(base, "Country.bin")], read_countries) if base else {}
    folder = getattr(game, "folder", "") or ""
    sider = getattr(game, "sider_dir", "") or ""
    livecpk = getattr(game, "livecpk_dir", "") or ""
    wdir = os.path.join(livecpk, world) if livecpk and world and world == os.path.basename(world) else ""
    roots = _roots(sider) if sider else []
    if wdir and include_world:
        roots.insert(0, wdir)
    elif wdir:
        world_path = os.path.normcase(os.path.abspath(wdir))
        roots = [root for root in roots if os.path.normcase(os.path.abspath(root)) != world_path]
    if folder:
        roots.append(folder)
    custom = custom or {}
    pictures, missing = {}, {}
    for name, known_id in countries.items():
        photo = _flag_preview(custom[name]) if custom.get(name) else None
        if photo:
            pictures[name] = photo
            continue
        fid = mkflags.by_name(cty, name) or known_id
        if not fid:
            continue
        rels = _flag_rels(fid)
        photo = next((image for root in roots for rel in rels
                      if (image := _flag_preview(os.path.join(root, *rel.split("/"))))), None)
        if photo:
            pictures[name] = photo
        else:
            missing[name] = rels
    pictures.update(_packed_previews(folder, missing, cache, _flag_lock, _flag_preview))
    return pictures


def _packed_previews(folder, missing, cache, lock, preview):
    """Read at most one batch per archive, sharing the cached TOCs with club crests."""
    pictures = {}
    if not missing or not folder or not os.path.isdir(folder):
        return pictures

    archives = _cpks(folder)
    identity = repr((os.path.normcase(os.path.abspath(folder)), archives, filecache.stamps(archives)))
    destination = os.path.join(cache, hashlib.sha256(identity.encode()).hexdigest()[:20])
    with lock:
        def read_missing():
            for name, rels in list(missing.items()):
                image = next((data for rel in rels
                              if (data := preview(os.path.join(destination, *rel.split("/"))))), None)
                if image:
                    pictures[name] = image
                    del missing[name]

        read_missing()
        for archive in archives:
            if not missing:
                break
            names = _names(archive)
            found = {rel for rels in missing.values()
                     if (rel := next((path for path in rels if path in names), None))}
            if found:
                import cpkread
                try:
                    cpkread.extract(archive, destination, sorted(found))
                except (OSError, ValueError, KeyError, IndexError):
                    continue
                read_missing()
    return pictures
