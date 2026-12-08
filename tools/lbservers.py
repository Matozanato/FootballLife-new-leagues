r"""Kits (Kit Server) and scoreboards (Scoreboard Server) of the recipe's new leagues.

A league can carry its clubs' Kit Server folders and its own Scoreboard Server folder:

    league["kit_folders"] = ["...\\Club A", "", ...]   one per club: a folder with p1, p2, g1 ...
    league["scoreboard"]  = "...\\HNL"                  a scoreboard folder

They come with a league package (lbpackage, parts "kitfiles" and "scoreboards") or from the
world as it is in the game (collect()).  A new club's team id and a league's regulation id are
known only once the world is built, so the folders are copied and the map lines written when a
world is switched on, the way lbstadiums does the home stadiums:

    content\kit-server\<world>\<league>\<club>\...      map.txt:  <team id>, "<world>\<league>\<club>"
    content\scoreboard-server\<world>\<league>\...      map_competitions.txt:  <regulation id>, <world>\<league>

  - every line written before (it ends with "# FL26 Mod Studio: ...") goes, whatever world it
    was for, so only the live world has lines of ours;
  - a club with a kit line of your own (switched on, or switched off by us) to a folder that is
    in the library gets no kit of ours, neither a package's nor a made one, and that line is on;
  - any other line of your own for a club or league that now gets one of ours is switched off (a
    # in front and OFF at its end), and back on when it no longer gets ours.

The scoreboard line is keyed by the league's regulation id, as the FL26 Modpack's are.
Without Kit Server or Scoreboard Server nothing is written for it.

Kit Server and Scoreboard Server come in two kinds each: kserv.lua reads content\kit-server and
ScoreboardServer.lua content\scoreboard-server, SPFL26's own ones (common\kits.lua and
common\scoreboards.lua, the ones a clean install loads) read content\kits and content\scoreboards,
the same files.  Ours go where the module sider.ini loads reads them (GitHub #129: the made kits
went to kit-server, which that game never read).
"""
import os, re, shutil

import lbstadiums

KITS = os.path.join("content", "kit-server")
SPFL_KITS = os.path.join("content", "kits")       # SPFL26's own Kit Server, common\kits.lua
BOARDS = os.path.join("content", "scoreboard-server")
SPFL_BOARDS = os.path.join("content", "scoreboards")   # and its common\scoreboards.lua
MENUS = os.path.join("content", "menu-server")       # Menu Server: no Build writes it, world zips bring lines
SLEEVES = os.path.join("content", "SleeveBadge")     # SmokePatch's common\SleeveBadge.lua (FL 2026 and 2027)
TAG = lbstadiums.TAG
OFF = lbstadiums.OFF
LINE = re.compile(r"^\s*(#\s*)?(\d+)\s*,\s*\"?([^\"#]*)")


def _live_modules(sider):
    """the modules the live lua.module lines of sider.ini load: names without folder and .lua"""
    mods = set()
    try:
        with open(os.path.join(sider, "sider.ini"), encoding="utf-8-sig", errors="replace") as f:
            for l in f:
                s = l.strip()
                if s.startswith("lua.module") and "=" in s:
                    n = os.path.basename(s.split("=", 1)[1].split(";")[0].strip().strip('"').replace("\\", "/")).lower()
                    mods.add(n[:-4] if n.endswith(".lua") else n)
    except OSError:
        pass
    return mods


ROOT_LINE = re.compile(r'^\s*local\s+\w*root\s*=\s*"\.?[\\/]*content[\\/]+([^"\\/]+)', re.M)


def _reads(sider, base):
    r"""the content folder (lower case) the live module base reads, from its own root line
    (local kroot = ".\\content\\kit-server\\"), or None (modstudio.servers.module_reads)"""
    try:
        with open(os.path.join(sider, "sider.ini"), encoding="utf-8-sig", errors="replace") as f:
            for l in f:
                s = l.strip()
                if s.startswith("lua.module") and "=" in s:
                    rel = s.split("=", 1)[1].split(";")[0].strip().strip('"')
                    n = os.path.basename(rel.replace("\\", "/")).lower()
                    if (n[:-4] if n.endswith(".lua") else n) == base:
                        with open(disk_path(sider, "modules", rel), encoding="utf-8", errors="replace") as m:
                            hit = ROOT_LINE.search(m.read())
                        return hit.group(1).lower() if hit else None
    except OSError:
        pass
    return None


def _pick(sider, mods, ours, theirs, our_mod, their_mod, files):
    """ours or SPFL26's folder, as Install mods picks it (modstudio.servers.Server.pick): first
    the one the module sider.ini loads says it reads (B165, NedimMM 19.10.: a common\\kits.lua
    that reads content\\kit-server; the kits written into content\\kits never reached the game)"""
    live = [m for m in (their_mod, our_mod) if m in mods]
    reads = _reads(sider, live[0]) if len(live) == 1 else None
    for d in (theirs, ours):
        if reads == os.path.basename(d).lower() and os.path.isdir(os.path.join(sider, d)):
            return d
    there = os.path.join(sider, theirs)
    if os.path.isdir(there) and their_mod in mods and our_mod not in mods:
        return theirs
    if not os.path.isdir(os.path.join(sider, ours)) and any(
            os.path.isfile(os.path.join(there, f)) for f in files):
        return theirs
    return ours


def libs(sider):
    r"""(kits folder, scoreboards folder) the game reads: SPFL26's own when sider.ini loads its
    module and not ours and the folder is there, else content\kit-server and
    content\scoreboard-server -- the folders Install mods merges a world zip's lines into.  B158
    (jibibi 19.10.): common\kits.lua on, no content\kits: Install put eu4's 1138 kit lines into
    kit-server\map.txt, and its Switch on took them all out again, writing for content\kits"""
    mods = _live_modules(sider)
    return (_pick(sider, mods, KITS, SPFL_KITS, "kserv", "kits", ("map.txt", "config.txt")),
            _pick(sider, mods, BOARDS, SPFL_BOARDS, "scoreboardserver", "scoreboards",
                  ("map_competitions.txt", "config.ini")))


def safe(name):
    """a folder name Sider can read back from a map line (no quote, comma, # or path signs)"""
    return re.sub(r'[\\/:*?"<>|,#]+', "_", str(name)).strip(" .") or "x"


def is_kit_folder(d):
    return os.path.isdir(d) and any(re.fullmatch(r"[pg]\d", n, re.I) and os.path.isdir(os.path.join(d, n))
                                    for n in os.listdir(d))


def disk_path(*parts):
    r"""os.path.join for a folder of a map line: the lines hold Windows paths ("<world>\<league>\<club>",
    as Sider reads them, also in CrossOver), and on a system whose separator is "/" a backslash is part
    of a file name. 29.11.2026 (cicciopoli, Mod Studio 0.4.1 run from source on a Mac, FL 2027 in
    CrossOver, GigaPack 1.0): every Switch on and Build looked for <lib>/"_FL26Megapack\Liga\Club" --
    one name, never there -- so all 600 real kits were "no folder, skipped", their lines went, the
    Build's prune took their folders out ("1396 kit folder(s) ... taken out"), every scoreboard was
    skipped, and each made kit was drawn into a folder of that one long name. On Windows nothing changes"""
    if os.sep == "\\":
        return os.path.join(*parts)
    return os.path.join(*[str(p).replace("\\", os.sep) for p in parts])


def wanted(pl):
    """([(team id, club key, folder)], [(regulation id, league name, folder)]) of the plan: the
    kits of its leagues and of its clubs in no league (pl["others"], 21.11.2026: Honduras Others'
    Kit Server folders were never copied nor mapped, only kits drawn from colours)"""
    kits, boards = [], []
    for p in (pl.get("leagues") or []) + (pl.get("others") or []):
        teams = p.get("teams") or []
        for k, f in enumerate(p.get("kit_folders") or []):
            if f and k < len(teams) and teams[k] is not None:
                kits.append((int(teams[k]), "%s/%d" % (p["name"], k), f))
        if p.get("scoreboard") and p.get("rid") is not None and not p.get("others"):
            boards.append((int(p["rid"]), p["name"], p["scoreboard"]))
    return kits, boards


GAME = "Clubs of the game"          # the made kits of game clubs whose place went to another club


def replaced_clubs(pl):
    """{team id: (name, home words, own crest)} of the clubs of the game whose place the world gave
    another club (NewLife's "Bring the game's leagues to this season": edits.clubs with "kit",
    newlife.refresh_game_leagues, B57). The id stays the game's, so the game's kit for it -- and a
    kit pack's Kit Server line for it (5009, "Bundesliga\\Heidenheim") -- is the kit of the club
    that left: B176 (quicksite, NedimMM 20.10.), Europack eu4's Schalke 04 (5009), SC Paderborn
    (4139) and SV Elversberg (232) in the Bundesliga wore Heidenheim's, St. Pauli's and
    Wolfsburg's kits. Such a club gets a kit made from its colours and crest, as a new club does.
    "replaced_kits": false (Vicentico12 23.10.) leaves them none: the game's kit, or the kit pack's
    line for the id, stays"""
    out = {}
    if pl.get("replaced_kits") is False:
        return out
    for tid, v in ((pl.get("edits") or {}).get("clubs") or {}).items():
        if isinstance(v, dict) and "kit" in v and str(tid).isdigit():
            out[int(tid)] = (v.get("name") or "", v.get("kit") or "", bool(v.get("crest")))
    return out


# 08.12.2026 (a club of the GigaPack renamed: every Switch on worked out the colours of the 134 clubs
# with a crest and no colours from their crest pictures again, 1.9 s here): {normcase(crest): [size,
# mtime_ns, words]}, kept beside kitmaker-index.json (CRESTS); a picture of another size or time is
# read again
CREST_WORDS = {}
CRESTS = "kitmaker-crests.json"


def crest_words(crest):
    """kitmaker.crest_kit(crest), through CREST_WORDS"""
    import kitmaker
    try:
        st = os.stat(crest)
    except OSError:
        return kitmaker.crest_kit(crest)
    k = os.path.normcase(os.path.abspath(crest))
    c = CREST_WORDS.get(k)
    if isinstance(c, list) and len(c) == 3 and c[0] == st.st_size and c[1] == st.st_mtime_ns:
        return c[2]
    w = kitmaker.crest_kit(crest)
    CREST_WORDS[k] = [st.st_size, st.st_mtime_ns, w]
    return w


def _crests_file(sider, klib, world):
    return os.path.join(disk_path(sider, klib, world), CRESTS)


def _load_crests(path):
    import json
    try:
        with open(path, encoding="utf-8") as f:
            got = json.load(f)
        if isinstance(got, dict):
            CREST_WORDS.update(got)
    except (OSError, ValueError):
        pass


def _save_crests(path, before):
    import json
    if CREST_WORDS == before or not os.path.isdir(os.path.dirname(path)):
        return
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(CREST_WORDS, f)
    except OSError:
        pass


def to_make(pl, root):
    """[(team id, league, place, home words, away words, crest picture, seed)] of the new clubs that
    get a kit made (kitmaker): no Kit Server folder of their own, and a crest drawn by the Build.
    Their shirt in words, or their crest picture's colours; a club with neither (a numbered badge)
    gets colours picked by its name (kitpatterns.generated_home) and no crest on the kit. seed:
    the club's name, which picks its patterns and the colours of its other kits. A club of the game
    keeps its kits -- unless the world gave its place to another club (replaced_clubs): that
    club's kit is made under GAME, its place the team id. "make_kits": false makes none."""
    import kitmaker, kitpatterns
    if pl.get("make_kits") is False:
        return []
    out = []
    for p in (pl.get("leagues") or []) + (pl.get("others") or []):
        teams, folders = p.get("teams") or [], p.get("kit_folders") or []
        game = {int(k) for k in (p.get("game_clubs") or {})}
        home, away = p.get("club_kits") or [], p.get("club_away_kits") or []
        third = p.get("club_third_kits") or []
        crests = p.get("club_crests") or []
        names = p.get("club_names") or []
        league = p.get("name") or "Other clubs"
        for k, tid in enumerate(teams):
            if tid is None or k in game or (k < len(folders) and folders[k]):
                continue
            crest = os.path.join(root, "common", "render", "symbol", "flag", "e_%06d_r_ll.png" % int(tid))
            if not os.path.isfile(crest):
                continue                      # no crest drawn: not a club of this Build's
            seed = (names[k] if k < len(names) and names[k] else "%s/%d" % (league, k)).strip()
            words = kitmaker.words(home[k] if k < len(home) else "")
            own = k < len(crests) and crests[k]
            if not words and own:
                words = crest_words(crest)
            if not words:
                # a numbered placeholder badge (every new club gets its kits, asked for 06.11.):
                # colours picked by its name, and the badge is not put on the shirt
                words, crest = kitpatterns.generated_home(seed), None
            out.append((int(tid), league, k, words,
                        kitmaker.words(away[k] if k < len(away) else ""), crest, seed,
                        kitmaker.words(third[k] if k < len(third) else "")))
    have = {x[0] for x in out}
    for tid, (name, kit, own) in sorted(replaced_clubs(pl).items()):
        crest = os.path.join(root, "common", "render", "symbol", "flag", "e_%06d_r_ll.png" % tid)
        words = kitmaker.words(kit)
        if tid in have or not os.path.isfile(crest) or not (words or own):
            continue                          # no colours and a badge of initials: the game's kit stays
        if not words:
            words = crest_words(crest)
            if not words:
                continue
        out.append((tid, GAME, tid, words, None, crest, (name or "club %d" % tid).strip(), None))
    return out


def numbers_kit(lib, ours):
    """a kit of the library to lend back numbers, leg numbers and a name font: the first, by name,
    whose p1 has all three, outside the folders we write"""
    for d, subs, files in sorted(os.walk(lib)):
        rel = os.path.relpath(d, lib)
        if rel.split(os.sep)[0] == ours:
            subs[:] = []
            continue
        if os.path.basename(d).lower() == "p1":
            names = [f.lower() for f in files]
            if all(any(n.endswith(s + ".ftex") for n in names) for s in ("_back", "_leg", "_name")):
                return os.path.dirname(d)
    return None


LIGHT, DARK, LOOK = 0.6, 0.05, 40      # B214: numbers this light / this dark; kits looked at at most


def _inside(rel, folder):
    """rel (a path inside the kit library) is folder or under it"""
    a = os.path.normcase(os.path.normpath(disk_path(rel)))
    b = os.path.normcase(os.path.normpath(disk_path(folder)))
    return a == b or a.startswith(b + os.sep)


def numbers_kits(lib, ours, made=False, skip=()):
    """B214: the kits of the library to lend numbers from, [] when none has them: numbers_kit's
    first, then the first by name whose numbers are light and the first whose are dark (when the
    first's are not already), so every drawn kit finds numbers that stand out from its shirt.
    One walk of the library, as numbers_kit's (a Switch on is timed, B104).
    A kit Mod Studio drew (kitmaker.txt) lends none, its numbers are lent ones: another world's
    made kits sort before ours at times, and the lending kits changed with every world built or
    installed after ours (our test 06.11.: _FL26Comb150 built, then the Switch on of _FL26Lim120k
    drew its 779 made kits again, 597 s). made: those too, as before (the stamps written so).
    skip: folders (inside lib) of kits the player linked to clubs of this world (yours_folders):
    they are this world's kits as much as its own folder, and lend none either -- FL Testovi
    23.11.2026: a kit of the player's own for FK Loznica (_MyKits) became the numbers kit, each
    of the 3893 made kits of the editable GigaPack had another stamp, and the Build drew them all
    again (70 minutes instead of 18).
    bjama82 (25.11., 0.4.0): kits added to the library through Mod Studio sorted before the ones
    that lent numbers, the stamp of every made kit changed, and the Build drew them all again (without
    the added kits it was 10 minutes once more). So the kits a world's made kits took their numbers from are kept in its
    folder (NUMBERS_KEPT) and lend them again while they are all still in the library as kits
    that can lend: a kit added to the library changes nothing, a lending kit taken out of it
    (or changed so it lends no more) has them picked anew. made: the walk alone, as before.
    A pick of none is kept too (NUMBERS_NONE): FL Testovi 29.11.2026, GigaPack 1.0 on a clean PC
    lends none, and one kit copied into the library after Make it editable changed the stamp of all
    3894 made kits (bjama82 again, 0.4.1: the Build drew them all, 18 minutes and more)."""
    if not made:
        kept = _kept_numbers(lib, ours, skip)
        if kept is not None:
            return kept
    out = _walk_numbers(lib, ours, made, skip)
    if not made:
        _keep_numbers(lib, ours, out)
    return out


# the kits a world's made kits took their numbers from (numbers_kits), in the world's folder of the
# kit library: one path inside the library a line, "/" between folders
NUMBERS_KEPT = "numbers-kits.txt"
NUMBERS_NONE = "# none"                     # its only line when the world's made kits lend from no kit


def _lends(lib, ours, k, skip=()):
    """whether the kit folder k (inside lib) can lend numbers, as numbers_kits' walk takes one:
    outside our world's folder and the player's linked kits, a p1 with its back, leg and name
    pictures, not a kit Mod Studio drew"""
    try:
        rel = os.path.relpath(k, lib)
    except ValueError:                        # on another drive
        return False
    if rel.startswith("..") or rel.split(os.sep)[0] == ours or any(_inside(rel, x) for x in skip):
        return False
    p1 = os.path.join(k, "p1")
    if not os.path.isdir(p1) or os.path.isfile(os.path.join(k, "kitmaker.txt")):
        return False
    try:
        names = [f.lower() for f in os.listdir(p1)]
    except OSError:
        return False
    return all(any(n.endswith(x + ".ftex") for n in names) for x in ("_back", "_leg", "_name"))


def _kept_numbers(lib, ours, skip=()):
    """the kits NUMBERS_KEPT names, when every one of them can still lend (_lends); [] when it
    keeps a pick of none (NUMBERS_NONE); else None"""
    try:
        with open(os.path.join(lib, ours, NUMBERS_KEPT), encoding="utf-8") as f:
            lines = [l.strip() for l in f if l.strip()]
    except (OSError, UnicodeDecodeError):
        return None
    rels = [l for l in lines if not l.startswith("#")]
    if not rels and NUMBERS_NONE in lines:
        return []
    out = [os.path.join(lib, *r.split("/")) for r in rels]
    if not out or not all(_lends(lib, ours, k, skip) for k in out):
        return None
    return out


def _keep_numbers(lib, ours, kits):
    """NUMBERS_KEPT written with kits (numbers_kits' pick; NUMBERS_NONE for a pick of none), when
    the world has its folder in lib"""
    folder = os.path.join(lib, ours)
    if not os.path.isdir(folder):
        return
    text = "".join(os.path.relpath(k, lib).replace(os.sep, "/") + "\n" for k in kits) or NUMBERS_NONE + "\n"
    path = os.path.join(folder, NUMBERS_KEPT)
    try:
        if os.path.isfile(path) and open(path, encoding="utf-8").read() == text:
            return
        with open(path, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
    except (OSError, UnicodeDecodeError):
        pass


def _walk_numbers(lib, ours, made=False, skip=()):
    """numbers_kits' walk of the library"""
    import kitpics
    out, want, seen = [], {"light", "dark"}, 0
    for d, subs, files in sorted(os.walk(lib)):
        rel = os.path.relpath(d, lib)
        if rel.split(os.sep)[0] == ours or any(_inside(rel, k) for k in skip):
            subs[:] = []
            continue
        if os.path.basename(d).lower() != "p1":
            continue
        if not made and os.path.isfile(os.path.join(os.path.dirname(d), "kitmaker.txt")):
            continue
        names = [f.lower() for f in files]
        if not all(any(n.endswith(s + ".ftex") for n in names) for s in ("_back", "_leg", "_name")):
            continue
        if not out:
            out.append(os.path.dirname(d))
        if not want or seen >= LOOK:
            break
        seen += 1
        c = kitpics.ink(d)
        lum = kitpics._lum(c) if c else None
        kind = None if lum is None else "light" if lum >= LIGHT else "dark" if lum <= DARK else None
        if kind in want:
            want.discard(kind)
            if os.path.dirname(d) not in out:
                out.append(os.path.dirname(d))
    return out


# B213 (Dolokhov, 23.10.): how the kits are drawn. 0.2.4 turned the shorts crest a quarter (B138),
# but a kit is drawn again only when its stamp changes, and the stamp held the colours and the
# crest alone: every kit drawn before kept its crest lying on its side. The drawing is in the
# stamp now; a Build draws a kit of an older drawing again, a Switch on keeps it (B104: every kit
# of a world drawn at a Switch on is minutes with the window not answering).
# 3 (B214): the numbers picked for each kit from a few numbers kits (numbers_kits)
# 4: the kits of the pattern library (kitpatterns): what is drawn -- the four kits in words -- is in
#    the stamp, so a club whose kits the library picks differently is drawn again
DRAWING = 4


def _stamps(words, away, crest, numbers, lib=None, drawing=DRAWING, seed=None, third=None, own=None):
    """the kitmaker.txt stamps that count as "made from these": the first is the one written now,
    with the numbers kit by its folder inside the kit library. B104: the stamp had the numbers
    kit's whole path, so on every other PC (and on this one with the other slash) every made kit
    of a world was drawn again at its first Switch on -- 728 for the Modpack, many minutes with
    the window not answering. The others are the stamps written before, with this PC's path.
    drawing 1: the stamps of the drawing before B213, which did not name it. numbers: a folder,
    or numbers_kits' list -- drawing 3 names them all, the drawings before it the first (B214).
    own: another name of our own numbers (kitnumbers.NAME) for a kit no library kit lends numbers to:
    the stamps it had with that set (_renumber)."""
    import hashlib
    names, drawn = _drawing(words, away, numbers, lib, drawing, seed, third)
    if own:
        import kitnumbers
        names = [own if n == kitnumbers.NAME else n for n in names]
    pic = open(crest, "rb").read() if crest else b""
    if drawing >= 4:
        drawn += (("crest",) if crest else ("no crest",))
    out = []
    for n in names:
        h = hashlib.md5()
        for x in (words, away or "", n or "", _mask_size()) + \
                 (("drawing %d" % drawing,) if drawing > 1 else ()) + drawn + \
                 (("third %s" % third,) if third else ()):         # only a recipe's own third kit
            h.update(str(x).encode("utf-8") + b"\0")
        h.update(pic)
        if h.hexdigest() not in out:
            out.append(h.hexdigest())
    return out


_MASK_SIZE = []
DRAWN_NOW = set()                         # the team ids whose kits the last write() drew (leaguebuilder.menu_kits_drawn)
_DRAWN = {}                               # _drawing's answers, made again at each write() (B-perf 30.11.2026)


def _mask_size():
    """the size of kitmaker.MASK, a file of the program: asked once (B-perf 30.11.2026: asked for each of
    the GigaPack's 4345 kits, twice, at every Build and Switch on)"""
    if not _MASK_SIZE:
        import kitmaker
        _MASK_SIZE.append(os.path.getsize(kitmaker.MASK))
    return _MASK_SIZE[0]


def _drawing(words, away, numbers, lib=None, drawing=DRAWING, seed=None, third=None):
    """(the numbers kit's names, the kits planned in words) of _stamps. B-perf 30.11.2026: _made asked it
    twice for each kit (_env, then _stamps), kitmaker.plan worked out each time; the same question
    is answered once while one write() goes on (_DRAWN; the answer depends on nothing else)"""
    try:
        key = (words, away, tuple(numbers) if isinstance(numbers, list) else numbers, lib, drawing, seed, third)
        hash(key)
    except TypeError:
        return _drawing_now(words, away, numbers, lib, drawing, seed, third)
    if key not in _DRAWN:
        _DRAWN[key] = _drawing_now(words, away, numbers, lib, drawing, seed, third)
    names, drawn = _DRAWN[key]
    return list(names), drawn


def _drawing_now(words, away, numbers, lib=None, drawing=DRAWING, seed=None, third=None):
    import kitmaker

    def inside(k):
        if k and lib:
            try:
                return os.path.relpath(k, lib).replace(os.sep, "/")
            except ValueError:                # on another drive: the path as it is
                pass
        return k or ""
    if isinstance(numbers, (list, tuple)) and drawing >= 3:
        names = ["|".join(inside(k) for k in numbers)]
    else:
        if isinstance(numbers, (list, tuple)):
            numbers = numbers[0] if numbers else None
        names = [inside(numbers)] + ([numbers, numbers.replace("/", os.sep), numbers.replace(os.sep, "/")]
                                     if numbers else [""])
    if not numbers:
        # no kit lends numbers: the kit gets our own (kitnumbers), and a kit stamped before them,
        # which has none, is drawn again at the next Build
        import kitnumbers
        names = [kitnumbers.NAME]
    drawn = ()
    if drawing >= 4:
        try:
            kits = kitmaker.plan(words, away, seed, third)
        except Exception:                    # a shirt the library cannot read: the words alone
            kits = {}
        drawn = tuple("%s=%s" % (v, kits[v]) for v in sorted(kits))
    return names, drawn


def _env(words, away, numbers, lib=None, seed=None, third=None):
    """the fourth line of kitmaker.txt: what the stamp is made of besides what the second line
    says (the numbers kit, the mask, the drawing, the kits planned). With both lines as they
    were when the kit was drawn, its stamp is the same: the crest is not read again for it"""
    import hashlib
    names, drawn = _drawing(words, away, numbers, lib, DRAWING, seed, third)
    h = hashlib.md5()
    for x in (names[0] or "", _mask_size(), "drawing %d" % DRAWING) + drawn:
        h.update(str(x).encode("utf-8") + b"\0")
    return h.hexdigest()


def _made(tid, words, away, crest, dst, numbers, log, lib=None, ready=False, redraw=False,
          seed=None, third=None):
    """the kit folder dst made from words and crest, unless it was made from the same ones.
    ready: the world came ready from a zip (Install mods) with its made kits in it -- a kit
    folder with a stamp is kept as it came, whatever PC drew it (B104). redraw (a Build): a kit
    whose stamp is not that of these colours, crest, numbers and drawing is drawn again; at a
    Switch on any kit Mod Studio drew is kept (B213, B374).
    seed: the club's name (kitpatterns.plan); crest None: no crest on the kit. numbers: a folder,
    numbers_kits' list, or a function giving it (write: the library is walked only when a kit
    needs it)"""
    import kitmaker, kitpics, tempfile
    stamp = os.path.join(dst, "kitmaker.txt")
    had, had_given, had_crest, had_env = _read_stamp(stamp, ready)
    # B374: a Switch on draws a kit Mod Studio drew again only when what it is drawn from
    # changed (a crest put in the world's folder) -- not for another drawing (B213; B360 drew
    # the third kits anew on 09.11.: _FL26MegaNP's first Switch on drew one kit in three
    # again, minutes with the window busy) or other kits lending numbers (06.11.: a world built
    # since, 779 kits, 597 s); those are drawn at the next Build. A stamp from before 09.11.
    # does not say what the kit was drawn from: kept too. B376: asked before the stamps are
    # worked out (their drawing plan was 66 s of the 75 s Switch on of _FL26Megapack's 4345
    # kits) and the crest is read only when its file changed (its 4345 crests are 683 MB)
    if had and (ready or (not redraw and not had_given)):
        return False
    if not had and _hand_kit(dst):
        # bjama82 (21.11.): a kit put in the club's folder by hand, in place of the drawn one
        log("  kit of %s: a kit of your own is in its folder, kept (delete the folder to have one "
            "drawn)" % dst)
        return False
    crest_md5, crest_line = _crest_md5(crest, had_crest)
    given = _given(words, away, crest, third, crest_md5)
    if had and not redraw and had_given == given:
        return False
    if callable(numbers):
        numbers = numbers()
    # mato 09.11. (jibibi: 27 minutes for a Build): a Build worked out every kit's stamp, reading
    # each crest whole -- 4345 just written ones for _FL26Megapack, a minute -- while the kit had
    # been drawn from the same of everything; the fourth line says so without the crest
    env = _env(words, away, numbers, lib, seed=seed, third=third)
    if had and had_given == given and had_env == env:
        _restamp(stamp, [had, given, crest_line, env], [had, had_given, had_crest, had_env])
        return False
    stamps = _stamps(words, away, crest, numbers, lib, seed=seed, third=third)
    if had in stamps:
        _restamp(stamp, [had, given, crest_line, env], [had, had_given, had_crest, had_env])
        return False
    # B166: a made kit whose files were changed after it was drawn (a kit put in its folder by
    # hand) is the player's: never drawn over
    if had and _drawn_changed(dst):
        log("  kit of %s: its files were changed by you, kept (delete the folder to have it drawn "
            "again)" % dst)
        return False
    if had and not numbers and _renumber(dst, had, _stamps(words, away, crest, numbers, lib, seed=seed,
                                                          third=third, own=OWN_BEFORE)):
        # 0.5.0 (mato 30.11.: every change within 10 minutes): a kit drawn with our numbers of before,
        # from the same of everything, has only the new places of the name and the number
        # written into it -- the GigaPack's 3894 kits were drawn again, over 50 minutes
        with open(stamp, "w", encoding="utf-8") as f:
            f.write(stamps[0] + "\n" + given + "\n" + crest_line + "\n" + env + "\n")
        _note_stamp(stamp, [stamps[0], given, crest_line, env])
        RENUMBERED[0] += 1
        return False
    tmp = tempfile.mkdtemp(prefix="fl26kit")
    try:
        pics = kitmaker.pictures(tmp, words, away, crest, seed=seed, **({"third": third} if third else {}))
        if os.path.isdir(dst):
            shutil.rmtree(dst)
        kitpics.make_kit(pics, tid, dst, numbers)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    with open(stamp, "w", encoding="utf-8") as f:
        f.write(stamps[0] + "\n" + given + "\n" + crest_line + "\n" + env + "\n")
    _note_stamp(stamp, [stamps[0], given, crest_line, env])
    return True


# kitnumbers.NAME of 0.4.0 / 0.4.1. fl-numbers-2 (0.5.0) changed only where the name and the number
# stand on the back (kitnumbers.CONFIG: NameY, BackNumberY); the number pictures are the same
OWN_BEFORE = "fl-numbers-1"
RENUMBERED = [0]             # kits _renumber brought up to date in this write()


def _renumber(dst, had, before):
    """True when the kit in dst was drawn with our own numbers of OWN_BEFORE (its stamp had is one of
    before, the stamps it would have had then): kitnumbers.CONFIG's places are written into the
    config.txt of each of its kits that wears our numbers, and nothing is drawn again"""
    if had not in before:
        return False
    import kitnumbers, kitpics, re
    done = False
    for var in sorted(os.listdir(dst)):
        cfg = os.path.join(dst, var, "config.txt")
        if not os.path.isfile(cfg):
            continue
        try:
            raw = open(cfg, "rb").read()
        except OSError:
            return False
        text = raw.decode("utf-8-sig", errors="replace")
        out = []
        for line in text.splitlines():
            m = re.match(kitpics.CONFIG_LINE, line)
            if m and m.group(2) in kitnumbers.CONFIG:
                line = "%s%s%s%s%s" % (m.group(1), m.group(2), m.group(3), kitnumbers.CONFIG[m.group(2)], m.group(5) or "")
            out.append(line)
        new = ("\r\n".join(out) + "\r\n").encode("utf-8")
        if new != raw:
            with open(cfg, "wb") as f:
                f.write(new)
        done = True
    return done


# mato 09.11.: a Build opened all 4345 kitmaker.txt of _FL26Megapack, each one read by the virus
# scan (6 ms an open, 29 s): what they hold is kept in one file of the world's kits,
# kitmaker-index.json, and a stamp's lines are used while its file has the size and time they
# were read at
STAMPS = {}                  # {normcase(path): [mtime_ns, size, lines]}
INDEX = "kitmaker-index.json"


def _read_stamp(stamp, ready=False):
    """the four lines of a kitmaker.txt ("" for those it has not), through STAMPS.
    ready: the world came from a zip -- its kitmaker-index.json came in the same zip as the stamps,
    with the times of the PC that built it, and the install gives every file the time it was
    written here: an entry of the same size is the stamp (k050v D1, FL Testovi 07.12.2026: all
    3894 stamps of the GigaPack opened at its first Switch on, ~46 s of 67 s on the old PC). The
    entry takes this file's time, so the next Switch on matches it as before"""
    try:
        st = os.stat(stamp)
    except OSError:
        return [""] * 4
    k = os.path.normcase(stamp)
    c = STAMPS.get(k)
    if c and c[1] == st.st_size and (c[0] == st.st_mtime_ns or ready):
        c[0] = st.st_mtime_ns
        return list(c[2])
    try:
        lines = (open(stamp, encoding="utf-8").read().split() + [""] * 4)[:4]
    except OSError:
        return [""] * 4
    STAMPS[k] = [st.st_mtime_ns, st.st_size, lines]
    return list(lines)


def _note_stamp(stamp, lines):
    """STAMPS after a kitmaker.txt was written"""
    try:
        st = os.stat(stamp)
        STAMPS[os.path.normcase(stamp)] = [st.st_mtime_ns, st.st_size, (list(lines) + [""] * 4)[:4]]
    except OSError:
        STAMPS.pop(os.path.normcase(stamp), None)


def _load_index(path):
    import json
    STAMPS.clear()
    try:
        with open(path, encoding="utf-8") as f:
            for k, v in json.load(f).items():
                if isinstance(v, list) and len(v) == 3 and isinstance(v[2], list):
                    STAMPS[os.path.normcase(os.path.join(os.path.dirname(path), k))] = v
    except (OSError, ValueError, AttributeError):
        pass


def _save_index(path):
    import json
    base = os.path.normcase(os.path.dirname(path)) + os.sep
    out = {k[len(base):]: v for k, v in STAMPS.items() if k.startswith(base)}
    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(out, f)
    except OSError:
        pass


def _restamp(stamp, lines, had):
    """kitmaker.txt of a kit kept, brought up to date (the crest's file times, the fourth line)
    with its time left as it was: B166 and coldstart tell by it when the kit was drawn"""
    if lines == had:
        return
    try:
        st = os.stat(stamp)
        with open(stamp, "w", encoding="utf-8") as f:
            f.write("\n".join(lines) + "\n")
        os.utime(stamp, ns=(st.st_atime_ns, st.st_mtime_ns))
    except OSError:
        pass
    _note_stamp(stamp, lines)


def _given(words, away, crest, third=None, crest_md5=None):
    """the second line of kitmaker.txt (B374): what the kit is drawn from -- the colours, the
    crest picture, a third kit of the recipe's own -- without the drawing and the numbers kit"""
    import hashlib
    h = hashlib.md5()
    for x in (words, away or "", third or ""):
        h.update(str(x).encode("utf-8") + b"\0")
    h.update((crest_md5 if crest_md5 is not None else _crest_md5(crest)[0]).encode("ascii"))
    return h.hexdigest()


# {crest path: (size, mtime_ns, md5)} of the crests a Build just wrote (leaguebuilder.write_manifest
# hashed them), so the kits' check after it does not read 4345 new files again
CREST_MD5 = {}


def _crest_md5(crest, had=""):
    """(the crest picture's md5, the third line of kitmaker.txt): the line holds the picture's
    size and times with its md5, so a Switch on reads a crest only when its file changed (B376).
    had: that line as the kit's stamp has it"""
    if not crest:
        return "", "-"
    import hashlib
    st = os.stat(crest)
    sig = "%d.%d.%d" % (st.st_size, st.st_mtime_ns, getattr(st, "st_birthtime_ns", 0) or 0)
    old_sig, _c, old = had.partition(":")
    if old_sig == sig and len(old) == 32:
        return old, had
    known = CREST_MD5.get(os.path.normcase(os.path.abspath(crest)))
    if known and known[:2] == (st.st_size, st.st_mtime_ns):
        return known[2], sig + ":" + known[2]
    md5 = hashlib.md5(open(crest, "rb").read()).hexdigest()
    return md5, sig + ":" + md5


COPIED = "modstudio-copy.txt"       # in a copied kit folder: what Mod Studio put there, file by file
SLACK = 30                          # seconds: a file this much newer than ours was changed after


def _files(d):
    """{path inside d: (size, whole seconds of its time)} of d's files, our own notes left out"""
    out = {}
    for x, _s, files in os.walk(d):
        for f in files:
            p = os.path.join(x, f)
            r = os.path.relpath(p, d).replace(os.sep, "/")
            if r not in (COPIED, "kitmaker.txt"):
                st = os.stat(p)
                out[r] = (st.st_size, int(st.st_mtime))
    return out


def _changed(have, was):
    """True when the files have differ from the files was (what Mod Studio put there): one more,
    one gone, another size or a time more than SLACK apart"""
    return set(have) != set(was) or any(
        have[r][0] != was[r][0] or abs(have[r][1] - was[r][1]) > SLACK for r in have)


def _drawn_changed(d, have=None):
    """True when a kit Mod Studio drew in d (kitmaker.txt) had a file put in or changed after it
    was drawn: the drawing writes the stamp after the kit's files, so a file newer than the stamp
    came later -- the player's kit (B166; bjama82 21.11.2026: real kits copied by hand into the
    GigaPack's folders went back to the drawn ones at the next Build)"""
    try:
        made = int(os.path.getmtime(os.path.join(d, "kitmaker.txt")))
    except OSError:
        return False
    have = _files(d) if have is None else have
    return any(t > made + SLACK for _s, t in have.values())


def _hand_kit(d):
    """True when the club folder d holds a kit Mod Studio did not put there: kit files and neither
    of our notes (no kitmaker.txt, no modstudio-copy.txt). The same rule as prune's: a folder with
    neither note stays (bjama82 21.11.2026: a club's folder emptied and filled with the real kit
    by hand was drawn over at the next Build, the stamp being gone with the old files)"""
    if not os.path.isdir(d) or any(os.path.isfile(os.path.join(d, n)) for n in ("kitmaker.txt", COPIED)):
        return False
    return bool(_files(d))


def _unpacked(d, have, was):
    """True when the files have of d are what Mod Studio copied there (was, COPIED), only with
    other times: a world zip brings COPIED along with the times of the PC that built it, and
    Install gives its files the time they came out of the zip (GigaPack beta 4, 18.11.2026: HNL's
    scoreboard of Thunder105 never went in, its copy from beta 1's zip 29 days "newer" than its
    note). Untouched: the same files, each of the note's size and none newer than the note itself,
    which came out of the zip with them. A file changed by hand after that is newer than the note"""
    try:
        noted = int(os.path.getmtime(os.path.join(d, COPIED)))
    except OSError:
        return False
    return set(have) == set(was) and all(
        have[r][0] == was[r][0] and have[r][1] <= noted + SLACK for r in have)


def _copy(src, dst, log=None):
    """src's files into dst: dst made again only when they differ (a size), and only when dst is
    still what Mod Studio copied there. B166 (LaraCroft 19.10.): SV Ried's kit, changed by hand in
    its folder of the world, was put back to the package's at the next Build / Switch on (a size
    differed: rmtree + copytree). Now a copy leaves COPIED in dst, and a folder whose files are no
    longer those is the player's and stays; a copy from before COPIED counts as changed when one
    of its files is newer than the package's (a copy keeps the package's times).
    Returns "same", "copied" or "kept"."""
    if os.path.isdir(dst):
        want, have = _files(src), _files(dst)
        if all(r in have and have[r][0] == want[r][0] for r in want):
            return "same"
        was = None
        try:
            with open(os.path.join(dst, COPIED), encoding="utf-8") as f:
                was = {}
                for l in f:
                    r, _t, rest = l.rstrip("\n").partition("\t")
                    size, _t, t = rest.partition("\t")
                    if r and size.isdigit() and t.lstrip("-").isdigit():
                        was[r] = (int(size), int(t))
        except OSError:
            pass
        if was is not None:
            # GigaPack 1.1 (21.11.2026): the 1.0 zip's note on Serie C's boards named _chk.png and
            # _tmp_score.bin, scoreboard maker's leftovers the zip no longer carried, so the folder
            # read as "changed by you, kept" and Thunder105's new board never went in. A file the note
            # names that is gone and that the package does not bring either is no work of the player's
            was = {r: v for r, v in was.items() if r in have or r in want}
            mine = _changed(have, was) and not _unpacked(dst, have, was)
        elif os.path.isfile(os.path.join(dst, "kitmaker.txt")):
            # B367 (09.11.): a kit Mod Studio drew there, the club's stand-in until a package
            # brings its kit, was kept as the player's (its files newer than the package's).
            # bjama82 (21.11.): but a kit put in that folder by hand after it was drawn is the
            # player's (B166's rule for a drawn kit: a file newer than its stamp), not the package's
            mine = _drawn_changed(dst, have)
            if log and not mine:
                log("  kit folder %s: the kit drawn from colours gives way to the package's" % dst)
        else:
            mine = any(r not in want or have[r][1] > want[r][1] + SLACK for r in have)
        if mine:
            if log:
                log("  kit folder %s: changed by you, kept (the package's kit is not copied over it; "
                    "delete the folder to have it again)" % dst)
            return "kept"
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    try:
        with open(os.path.join(dst, COPIED), "w", encoding="utf-8") as f:
            for r, (size, t) in sorted(_files(dst).items()):
                f.write("%s\t%d\t%d\n" % (r, size, t))
    except OSError:
        pass
    return "copied"


def prune(root, world, file="map.txt", log=print, keep=()):
    """B452 (13.11.2026): a club renamed in the recipe got a kit folder under its new name at the
    next Build, and the one under its old name stayed -- 209 renamed clubs of the GigaPack left
    342 MB of kits no map line names, and Export packed them into the zip. A Build now takes out
    the club folders under <world> that no line of the map names (on or off), and only those
    Mod Studio put there itself: a copy whose files are still the ones it copied (COPIED), or a
    kit it drew (kitmaker.txt). A folder changed by hand, or one with neither note, stays.
    keep: the world's folders (<world>\\<league>\\<club>) of clubs whose kit line is the player's
    own. No map line names them, so they went too, before fill_kit could take the world's p3 from
    them, and the world lost them for good (FL Testovi 24.11., rccfa9: FK IMT Novi Beograd and
    FK Zemun of GigaPack 1.0 with p1+p2 of the player's own got no p3) -- they stay.
    -> the folders taken out"""
    keep = {k.replace("/", "\\").rstrip("\\").lower() for k in keep}
    base = os.path.join(root, world)
    if not os.path.isdir(base):
        return 0
    named = set()
    for l in lbstadiums.read(os.path.join(root, file))[0]:
        m = LINE.match(l)
        if m:
            named.add(m.group(3).strip().replace("/", "\\").rstrip("\\").lower())
    if not any(n.startswith(world.lower() + "\\") for n in named):
        return 0                                   # a map with no line of this world: nothing is judged
    out = 0
    for league in sorted(os.listdir(base)):
        ld = os.path.join(base, league)
        if not os.path.isdir(ld):
            continue
        for club in sorted(os.listdir(ld)):
            d = os.path.join(ld, club)
            rel = ("%s\\%s\\%s" % (world, league, club)).lower()
            if not os.path.isdir(d) or rel in named or rel in keep or \
                    any(n.startswith(rel + "\\") for n in named):
                continue
            ours = os.path.isfile(os.path.join(d, "kitmaker.txt"))
            if not ours:
                try:
                    was = {}
                    with open(os.path.join(d, COPIED), encoding="utf-8") as f:
                        for x in f:
                            r, _t, rest = x.rstrip("\n").partition("\t")
                            size, _t, t = rest.partition("\t")
                            if r and size.isdigit() and t.lstrip("-").isdigit():
                                was[r] = (int(size), int(t))
                    # a world zip brings the note along with the times of the PC that built it, and
                    # Install gives the files today's (_unpacked)
                    have = _files(d)
                    ours = not _changed(have, was) or _unpacked(d, have, was)
                except OSError:
                    ours = False
            if ours:
                shutil.rmtree(d, ignore_errors=True)
                out += not os.path.isdir(d)
        try:
            if not os.listdir(ld):
                os.rmdir(ld)
        except OSError:
            pass
    if out:
        log("kits: %d kit folder(s) of %s that no map line names any more taken out (renamed or removed clubs)" % (out, world))
    return out


def carried(l, world):
    """a line Install mods put in from the world's own zip: a kit or a scoreboard of another pack
    the world carries under <world>\\_kits or <world>\\_packs (installer.export_world).  It ends
    in our tag like a line Build wrote, but Build did not write it and must not take it out:
    Switch on, run at the end of Install mods, wiped every modpack scoreboard that way (Vran,
    14.10.: "no scoreboards with the modpack")"""
    m = LINE.match(l[:-len(OFF)] if l.endswith(OFF) else l)
    if not m:
        return False
    f = m.group(3).strip().lower().replace("/", "\\")
    w = safe(world).lower() + "\\"
    return f.startswith((w + "_kits\\", w + "_packs\\"))


def carrier(l):
    """the world (lower case) whose zip put this line in (carried), or None: switching another
    world on took such a line out for good, and switching the modpack back on did not bring its
    86 scoreboards back (night test 15.10.) -- now it stays, switched off, until its world is on"""
    if TAG not in l:
        return None
    m = LINE.match(l[:-len(OFF)] if l.endswith(OFF) else l)
    if not m:
        return None
    parts = m.group(3).strip().lower().replace("/", "\\").split("\\")
    return parts[0] if len(parts) > 2 and parts[1] in ("_kits", "_packs") else None


def _key(l):
    """the team or competition id a map line is keyed by, or None"""
    m = LINE.match(l[:-len(OFF)] if l.endswith(OFF) else l)
    return int(m.group(2)) if m else None


def world_ids(pl, root=None):
    """(team ids, competition ids) of the world as built: the clubs of its leagues and its clubs in
    no league (the plan's teams), and every id its world file in root names for a competition --
    a league's own, its cid=, cup= and scup=, a ccup line's and its ko= -- the ids a line the world
    carries from another pack is keyed by (installer.borrowed_kits / world_competitions).  (None,
    None) when there is no built world (root and its world file) to read: then nothing is taken"""
    teams = {int(t) for p in (pl.get("leagues") or []) + (pl.get("others") or [])
             for t in p.get("teams") or [] if str(t).isdigit()}
    comps = None
    if root:
        try:
            with open(os.path.join(root, "fl26world.txt"), encoding="utf-8", errors="replace") as f:
                comps = set()
                for line in f:
                    w = line.split()
                    if w[:1] in (["league"], ["ccup"]) and len(w) > 1 and w[1].isdigit():
                        comps.add(int(w[1]))
                        for t in w[2:]:
                            k, _s, v = t.partition("=")
                            if k in ("cid", "cup", "scup", "ko") and v.isdigit():
                                comps.add(int(v))
        except OSError:
            comps = None
    return (None, None) if comps is None else (teams, comps)


def _map(path, mine, log, what, world="", sider=None, keep=None):
    """our lines (key, text) into a map file: earlier ones of ours out, clashing ones of yours
    off; a line a world zip carries from another pack (carrier) stays: on while its world is on,
    switched off (#) while another one is.  While its own world goes on, such a line stays only
    while its key is still one of the world's (keep: None = every one): a league or club taken
    out of the world takes its carried line with it, else it would give its scoreboard or kit to
    whatever league or club a later Build hands that free id (editing a ready world)"""
    lines, nl, bom, enc = lbstadiums.read(path)
    if not mine and not any(TAG in l or l.endswith(OFF) for l in lines):
        return 0
    rows = []
    for l in lines:
        w0 = carrier(l)
        if w0 is not None:                     # another pack's line a world zip brought: on with its world
            mine_w = bool(world) and w0 == safe(world).lower()
            if mine_w and keep is not None and _key(l) not in keep:
                continue                       # its league or club is no longer in the world
            l = re.sub(r"^(\s*)#\s*", r"\1", l[:-len(OFF)] if l.endswith(OFF) else l, count=1)
            rows.append(l if mine_w else "#" + l)
            continue
        if TAG in l:
            continue
        if l.endswith(OFF):
            # switched off below as "#" + the line: only that "#" goes, the line's own lead (a tab
            # in SmokePatch's SleeveBadge map, B574) stays
            l = l[:-len(OFF)]
            l = l[1:] if l.startswith("#") else re.sub(r"^(\s*)#\s*", r"\1", l, count=1)
        rows.append(l)
    taken = {key for key, _t in mine}
    out, off = [], 0
    for l in rows:
        m = LINE.match(l)
        if m and not m.group(1) and int(m.group(2)) in taken:
            l = "#" + l + OFF
            off += 1
        out.append(l)
    while out and not out[-1].strip():
        out.pop()
    out += [t for _k, t in mine]
    # a restore point in SiderAddons\ModStudio\backups, no map.txt.before-builder / .prev next to
    # the map any more (mato 15.10.)
    lbstadiums.keep_before(path, "Switch on: %s map" % what, sider)
    data = (nl.join(out) + nl).encode(enc, "replace")
    with open(path + ".tmp", "wb") as f:
        f.write((b"\xef\xbb\xbf" if bom else b"") + data)
    os.replace(path + ".tmp", path)
    log("%s: %d -> %s%s" % (what, len(mine), path, ", %d line(s) of your own switched off for them" % off if off else ""))
    return len(mine)


# words of a club's name that do not tell which club it is
GENERIC = set("""fc sc sv cf ac as afc cd ud sd fk nk hnk kf ks fks sk bk ik if ff vfl vfb tsg bsc rb
    club clube clubul klub kulubu calcio football futbol futebol fussball sport sports sporting
    sportif spor esporte esportes sportverein verein borussia united city town county athletic
    athletico atletico atletica atletico real deportivo deportiva deportes union olympique
    olympic racing inter dynamo dinamo lokomotiv spartak rapid stade wanderers rovers albion
    universidad universitario estudiantes independiente nacional academica associacao
    asociacion sociedad san santa saint the and de del la des der los las""".split())


def name_words(name):
    """the words of a club's (or a kit folder's) name that tell the club: lower case, no accents"""
    import unicodedata
    s = unicodedata.normalize("NFKD", str(name)).encode("ascii", "ignore").decode().lower()
    return {w for w in re.split(r"[^a-z0-9]+", s) if len(w) > 2 and not w.isdigit() and w not in GENERIC}


def _yours(sider, klib, world="", names=None):
    """team ids that have a kit line of your own in map.txt (one Build did not write), switched on
    or switched off by us, whose folder is in the library: a line to a kit that is not installed
    gives the club nothing, so ours goes in for it (22 clubs of the modpack world, 13.10.).  A
    kit the world carries from another pack (carried) counts as one of yours: no kit is made
    over it.  names {team id: name}: the clubs of the game whose place the world gave another
    club (replaced_clubs) -- a line for one of them counts only when its folder names that club.
    A kit pack's line for the id is the kit of the club that left (B176: 5009,
    "Bundesliga\\Heidenheim" under Schalke 04), and is switched off for ours while the world is on"""
    out = set()
    names = names or {}
    for l in lbstadiums.read(os.path.join(sider, klib, "map.txt"))[0]:
        if TAG in l and not (world and carried(l, world)):
            continue
        m = LINE.match(l[:-len(OFF)] if l.endswith(OFF) else l)
        if m and (not m.group(1) or l.endswith(OFF)) and m.group(3).strip() \
                and os.path.isdir(disk_path(sider, klib, m.group(3).strip())):
            tid = int(m.group(2))
            folder = m.group(3).strip().replace("/", "\\").rstrip("\\").rsplit("\\", 1)[-1]
            if tid in names and not name_words(names[tid]) & name_words(folder):
                continue
            out.add(tid)
    return out


def yours_folders(sider, klib, tids):
    """the library folders of the kit lines of your own for the team ids tids (_yours' clubs):
    numbers_kits takes no numbers from them"""
    out = set()
    if not tids:
        return out
    for l in lbstadiums.read(os.path.join(sider, klib, "map.txt"))[0]:
        if TAG in l:
            continue
        m = LINE.match(l[:-len(OFF)] if l.endswith(OFF) else l)
        if m and int(m.group(2)) in tids and m.group(3).strip():
            out.add(m.group(3).strip().replace("/", "\\").rstrip("\\"))
    return out


def yours_by_tid(sider, klib, tids):
    """{team id: library folder} of the kit lines of your own for tids, the last line of a club
    (Kit Server dresses a club from its last line, B203)"""
    out = {}
    if not tids:
        return out
    for l in lbstadiums.read(os.path.join(sider, klib, "map.txt"))[0]:
        if TAG in l or l.lstrip().startswith("#"):
            continue
        m = LINE.match(l)
        if m and int(m.group(2)) in tids and m.group(3).strip():
            out[int(m.group(2))] = m.group(3).strip().replace("/", "\\").rstrip("\\")
    return out


SLOT = re.compile(r"[pg]\d+$", re.I)


def fill_kit(dst, src):
    """the kits (p3, g1 ...) the club's kit folder dst has not, copied from its kit folder src
    (the world's), each with its order.ini / gk_order.ini line; -> the slots added.
    conventinho 23.11.2026 (mato: "nema posudivanja"): a club of the world dressed in a kit of the
    player's own with p1 and p2 only showed, as its third kit, the one Build lent it -- another
    club's. The world's own third kit (the made p3, GigaPack's p3) is the club's: it goes in."""
    if not (os.path.isdir(dst) and os.path.isdir(src)) or \
            os.path.normcase(os.path.abspath(dst)) == os.path.normcase(os.path.abspath(src)):
        return []
    have = {n.lower() for n in os.listdir(dst)}
    added = []
    for n in sorted(os.listdir(src), key=lambda s: (s[0].lower(), int(s[1:]) if s[1:].isdigit() else 0)):
        if SLOT.match(n) and n.lower() not in have and os.path.isfile(os.path.join(src, n, "config.txt")):
            shutil.copytree(os.path.join(src, n), os.path.join(dst, n.lower()))
            added.append(n.lower())
    for kind, ini in (("p", "order.ini"), ("g", "gk_order.ini")):
        new = [a for a in added if a[0] == kind]
        if not new:
            continue
        path = os.path.join(dst, ini)
        if os.path.isfile(path):
            with open(path, encoding="utf-8-sig", errors="replace") as f:
                order = [l.strip() for l in f if l.strip()]
        else:                                # the kits it had, in number order, as Kit Server took them
            order = sorted((n.lower() for n in os.listdir(dst) if re.fullmatch(kind + r"\d+", n, re.I)
                            and n.lower() not in new), key=lambda s: int(s[1:]))
        order += [a for a in new if a not in {o.lower() for o in order}]
        with open(path, "w", encoding="utf-8") as f:
            f.write("\n".join(order) + "\n")
    return added


OTHER_LIBS ={"kits": (KITS, SPFL_KITS), "scoreboards": (BOARDS, SPFL_BOARDS)}


def _adopt(sider, lib, rel, what, log=None):
    r"""21.11.2026 (a GigaPack 1.0 player, FL 2027, sider.log: kits.lua mapped 3894 of the zip's 4494
    kit lines -- every one of the 600 real kits gone, every drawn one there; his content\kits\map.txt
    had no "added by FL26 Mod Studio" line of an install): the world's folder rel is not in the
    library the game reads (lib) but in the other one -- the zip's SiderAddons unpacked into the
    game by hand puts content\kit-server next to SPFL's content\kits, which common\kits.lua reads.
    Switch on then skipped every package kit ("no folder, skipped"), drew every made kit again
    from colours, and took the zip's lines out of the other map (B129). The folder is moved into
    lib instead (the same disk: a rename), so its line stays and nothing is drawn again. Only a
    folder of the world (rel is <world>\...) is moved, and only when lib has none. -> True: moved"""
    dst = disk_path(sider, lib, rel)
    if os.path.isdir(dst):
        return False
    for o in OTHER_LIBS.get(what, ()):
        if os.path.normcase(o) == os.path.normcase(lib):
            continue
        src = disk_path(sider, o, rel)
        if not (is_kit_folder(src) if what == "kits" else os.path.isdir(src)):
            continue
        try:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.move(src, dst)
        except OSError as e:
            if log:
                log("  %s folder %s: could not be moved into %s (%s)" % (what, src, lib, e))
            return False
        return True
    return False


# modstudio.worlds.worlds_home(sider): <SiderAddons>\ModStudio\backups\worlds\<world>\<backup>\files\...
WORLD_BACKUPS = os.path.join("ModStudio", "backups", "worlds")


def _backups_newest(sider, world):
    """the world backups of `world` (Make it editable's, a Build's ...), newest first"""
    import json
    base = os.path.join(sider, WORLD_BACKUPS, world)
    out = []
    try:
        names = os.listdir(base)
    except OSError:
        return out
    for n in names:
        try:
            with open(os.path.join(base, n, "world.json"), encoding="utf-8") as f:
                i = json.load(f)
        except (OSError, ValueError):
            continue
        out.append(((str(i.get("time", "")), float(i.get("t") or 0)), os.path.join(base, n, "files")))
    return [d for _k, d in sorted(out, reverse=True)]


def _lost_kit(sider, lib, world, rel, cname, taken, memo, log=None):
    r"""21.11.2026 (GigaPack 1.0 made editable, a league added, Build and install: the clubs with
    real Kit Server kits wore the kits Build lends, the drawn ones were fine; a reinstall made it
    right). A package kit whose source is on the PC that built the world has its copy under
    <world> in the library, and only there: when that copy is not at rel, write() skipped the
    club ("no folder, skipped") and the Build's prune then took out the copy that was left under
    another name -- the kit was gone till the zip went in again. The copy is looked for, in this
    order: a kit folder of the club's name under <world> in either library that no club of the
    plan has (its league renamed or the club moved, with the map's lines gone), then the world's
    backups (Make it editable keeps one of all its folders), newest first. It goes to rel: moved
    out of a library, copied out of a backup. taken: the library folders (lower case) that clubs
    of the plan have; memo: {} kept for one write(). -> True when the kit is at rel now"""
    dst = disk_path(sider, lib, rel)
    club = safe(cname).lower() if cname else ""
    if "clubs" not in memo:               # club name -> its kit folders under <world>, walked once
        memo["clubs"] = {}
        for o in dict.fromkeys((lib,) + OTHER_LIBS["kits"]):
            base = os.path.join(sider, o, world)
            try:
                leagues = sorted(os.listdir(base))
            except OSError:
                continue
            for lg in leagues:
                try:
                    clubs = os.listdir(os.path.join(base, lg))
                except OSError:
                    continue
                for c in clubs:
                    memo["clubs"].setdefault(c.lower(), []).append((o, "%s\\%s\\%s" % (world, lg, c)))
    found = [disk_path(sider, o, r) for o, r in memo["clubs"].get(club, [])
             if club and r.lower() not in taken and is_kit_folder(disk_path(sider, o, r))]
    how = None
    if len(found) == 1:                   # two of that name: which one was this club's is not known
        src, how = found[0], "moved"
    else:
        src = None
        if "backups" not in memo:
            memo["backups"] = _backups_newest(sider, world)
        for b in memo["backups"]:
            for o in dict.fromkeys((lib,) + OTHER_LIBS["kits"]):
                if is_kit_folder(disk_path(b, o, rel)):
                    src, how = disk_path(b, o, rel), "copied"
                    break
            if src:
                break
    if not src:
        return False
    try:
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if how == "moved":
            shutil.move(src, dst)
        else:
            shutil.copytree(src, dst)
    except OSError as e:
        if log:
            log("  kit folder %s: could not be put back from %s (%s)" % (dst, src, e))
        return False
    if log:
        log("  kit folder %s was not there: %s from %s" % (rel, how, src))
    return True


# B600 (07.12.2026, FL Testovi): a Build of the editable GigaPack ran 7929 s -- the game's
# content\kits\_FL26Megapack had gone (the test rig's clean game; a player's reinstalled game or a
# deleted kits folder is the same), so all 4055 of its made kits were drawn again, about 2 s each,
# and 600 real kits were left out ("not found"). The world's zip brings both back in seconds. Above
# these counts the Build asks first (builder.kits_away_ok).
KITS_AWAY_DRAW = 300                 # made kits not in the game: about 10 minutes of drawing
KITS_AWAY_REAL = 20                  # real kits not in the game and not on this PC either
KIT_SECONDS = 2.2                    # one made kit, measured on that Build (1600 in 59 min)


def kits_away(pl, sider):
    """(made kits to draw again, real kits lost) of the plan's world, counted before a Build: the
    clubs to_make would draw whose folder is not in the game's kit library, and the real kits
    (wanted) with neither a source folder on this PC nor a folder in the game. A club counts even
    when the Build would find its crest missing, so the first is at most what is drawn. (0, 0)
    with no kit library (nothing is drawn then either)."""
    if not sider:
        return 0, 0
    root = os.path.join(sider, libs(sider)[0])
    if not os.path.isdir(root):
        return 0, 0
    world = safe(pl.get("world") or "FL26 world")
    draw = 0
    mi = made_index(pl)
    if pl.get("make_kits") is not False:
        for p in (pl.get("leagues") or []) + (pl.get("others") or []):
            teams, folders = p.get("teams") or [], p.get("kit_folders") or []
            game = {int(k) for k in (p.get("game_clubs") or {})}
            league = p.get("name") or "Other clubs"
            for k, tid in enumerate(teams):
                if tid is None or k in game or (k < len(folders) and folders[k]):
                    continue
                if not os.path.isdir(disk_path(root, made_rel(pl, world, league, k, mi))):
                    draw += 1
    real = 0
    for _key, name, src in wanted(pl)[0]:
        league, _s, k = name.rpartition("/")
        club = [p for p in (pl.get("leagues") or []) + (pl.get("others") or []) if p["name"] == league][0]
        cname = (club.get("club_names") or [])[int(k)] if int(k) < len(club.get("club_names") or []) else ""
        rel = "%s\\%s\\%s" % (world, safe(league), safe(cname or "club %s" % k))
        if not os.path.isdir(src) and not os.path.isdir(disk_path(root, rel)):
            real += 1
    return draw, real


def made_index(pl):
    """{league name: its club_names}, the first league of each name, as made_rel finds it: for a loop of
    made_rel over the plan's clubs (08.12.2026: each call looked through the 400 leagues of the GigaPack,
    7788 calls at a Switch on, ~1 s)"""
    out = {}
    for p in (pl.get("leagues") or []) + (pl.get("others") or []):
        out.setdefault(p.get("name") or "Other clubs", p.get("club_names") or [])
    return out


def made_rel(pl, world, league, k, index=None):
    """the kit library folder (world\\league\\club) of the kit made for place k of league; for
    GAME, k is the club's team id. index: made_index(pl), when pl has not changed since"""
    if league == GAME:
        name = (replaced_clubs(pl).get(k) or ("",))[0]
        return "%s\\%s\\%s" % (world, safe(GAME), safe(name or "club %d" % k))
    if index is not None:
        if league not in index:
            raise IndexError("no league %r" % league)
        cn = index[league]
    else:
        cn = [p for p in (pl.get("leagues") or []) + (pl.get("others") or [])
              if (p.get("name") or "Other clubs") == league][0].get("club_names") or []
    return "%s\\%s\\%s" % (world, safe(league), safe(cn[k] if k < len(cn) and cn[k] else "club %d" % k))


def restamp(pl, sider, root, log=print):
    """a ready world from a zip made editable on this PC (installer.make_editable): its made kits
    were drawn on the PC that built it, and their kitmaker.txt holds that PC's stamp. Each made
    kit folder with a stamp gets the stamp of this PC for the colours and crest of the world as it
    came, so the Switch on after a Build keeps it (as it did while the world was ready, B104) and a
    club whose colours or crest are changed since gets its kit drawn again. Returns how many
    stamps were written."""
    klib, _blib = libs(sider)
    lib = os.path.join(sider, klib)
    if not os.path.isdir(lib):
        return 0
    world = safe(pl.get("world") or "FL26 world")
    yours = _yours(sider, klib, world, {t: v[0] for t, v in replaced_clubs(pl).items()})
    numbers = numbers_kits(lib, world, skip=yours_folders(sider, klib, yours))
    n = renumbered = 0
    mi = made_index(pl)
    for tid, league, k, words, away, crest, seed, third in to_make(pl, root):
        stamp = disk_path(lib, made_rel(pl, world, league, k, mi), "kitmaker.txt")
        try:
            had = open(stamp, encoding="utf-8").read().strip()
        except OSError:
            continue
        mine = _stamps(words, away, crest, numbers, lib, seed=seed, third=third)[0]
        if had and had != mine:
            # 0.5.0: a kit drawn with our own numbers of Mod Studio 0.4 gets the new places of the
            # name and the number (_renumber): stamped as made with the new ones, it kept the old
            # places for good (the GigaPack 1.0 made editable, 30.11.2026)
            first = had.splitlines()[0]
            if not numbers and _renumber(os.path.dirname(stamp), first, _stamps(
                    words, away, crest, numbers, lib, seed=seed, third=third, own=OWN_BEFORE)):
                renumbered += 1
            with open(stamp, "w", encoding="utf-8") as f:
                f.write(mine + "\n")
            n += 1
    log("kits made from colours and crests: %d stamped as made on this PC" % n)
    if renumbered:
        log("kits: %d drawn by Mod Studio 0.4 got the new places of the name and the number (name above "
            "the number), not drawn again" % renumbered)
    return n


# B227 (antonimus, 24.10.): the Libertadores' phases 1 and 2 of a modern CONMEBOL world are a
# competition of their own (leaguebuilder.libq, "Pre-Libertadores"), so the Scoreboard Server,
# keyed by regulation id, gave their matches no board where the game's qualifying round has one.
# They wear the board your map gives that round (regulation 8): a phase's regulation and its ties'
# (reg + 1024 * k, mkeuropo.prerounds_single), each a line of ours, gone with the next Switch on.
LIBQ_KEY, LIBQ_PARENT = "conmebol:FL_LIBQ", 8
LIBQ_TIES = (("reg", 3), ("reg2", 8))          # leaguebuilder.libq: [(m1, 3), (m2, 8)]


def helper_boards(pl, path, taken=()):
    """[(regulation id, map line)] giving the Pre-Libertadores' regulations the folders the map at
    path gives the game's Libertadores qualifying round -- every one of them, the server picks one
    of a competition's boards at random -- or [] when the world has no such phases or the map no
    line for that round; a regulation a line of yours (or taken) keys already is left out"""
    ids = (pl.get("cup_ids") or {}).get(LIBQ_KEY) or {}
    if not ids or not os.path.isfile(path):
        return []
    boards, have = [], set()                       # the round's folders; keys of your own lines
    for l in lbstadiums.read(path)[0]:
        m = LINE.match(l)
        if not m or m.group(1) or TAG in l:
            continue
        have.add(int(m.group(2)))
        f = m.group(3).strip()
        if int(m.group(2)) == LIBQ_PARENT and f and f not in boards:
            boards.append(f)
    out = []
    for field, ties in LIBQ_TIES if boards else ():
        reg = ids.get(field)
        if not isinstance(reg, int):
            continue
        for k in range(ties + 1):
            key = reg + 1024 * k
            if key not in taken and key not in have:
                out += [(key, "%d, %s   %s Pre-Libertadores (as %d)" % (key, f, TAG, LIBQ_PARENT))
                        for f in boards]
    return out


# B585 (antonimus_ 06.12.2026, beta 0.5.0): the Club World Cup of 32 (leaguebuilder.club_world_cup)
# plays its groups on regulation 1's replicas, 1025 ... 8193 (mkcwc: master + (group + 1) * 1024),
# and its knockout on a regulation of its own (cup_ids "cwc:club_world_cup" reg) with a tournament id
# per tie (reg + 1024 * k, see SLEEVE_STEP). The game's map has a line for regulation 1 only
# ("1, CWC"), so every match of the cup of 32 wore the generic board. They wear the board your map
# gives regulation 1, as the Pre-Libertadores wears the Libertadores' (helper_boards); so does the
# old four-club cup kept as the Intercontinental (its own competition and regulation now).
CWC_KEY_KO, CWC_KEY_IC, CWC_PARENT = "cwc:club_world_cup", "cwc:intercontinental", 1
CWC_GROUPS = 8


def cwc_keys(pl):
    """[(tournament id, what)] of the Club World Cup of 32's matches and the Intercontinental's,
    [] for a world without the cup of 32"""
    ids = pl.get("cup_ids") or {}
    ko = (ids.get(CWC_KEY_KO) or {}).get("reg")
    if not pl.get("club_world_cup") or not isinstance(ko, int):
        return []
    out = [(CWC_PARENT + SLEEVE_STEP * g, "Club World Cup of 32, group %d" % g) for g in range(1, CWC_GROUPS + 1)]
    out += [(ko + SLEEVE_STEP * k, "Club World Cup of 32, knockout") for k in range(SLEEVE_STEPS + 1)]
    ic = (ids.get(CWC_KEY_IC) or {}).get("reg")
    if pl["club_world_cup"].get("keep_old") and isinstance(ic, int) and ic != CWC_PARENT:
        out += [(ic + SLEEVE_STEP * k, "Intercontinental") for k in range(SLEEVE_STEPS + 1)]
    return out


def cwc_boards(pl, path, taken=(), quote=False):
    """[(regulation id, map line)] giving the Club World Cup of 32's matches (and the Intercontinental's)
    the folders the map at path gives the game's Club World Cup, regulation 1 -- every one of them,
    the server picks one at random -- or [] when the world has no cup of 32 or the map no line for
    regulation 1; a key a line of yours (or taken) has already is left out. quote: the folder in
    quotes, as SmokePatch's SleeveBadge map has it (its load_map reads only <id>, "<folder>")"""
    keys = cwc_keys(pl)
    if not keys or not os.path.isfile(path):
        return []
    boards, have = [], set()
    for l in lbstadiums.read(path)[0]:
        m = LINE.match(l)
        if not m or m.group(1) or TAG in l:
            continue
        have.add(int(m.group(2)))
        f = m.group(3).strip()
        if int(m.group(2)) == CWC_PARENT and f and f not in boards:
            boards.append(f)
    taken = set(taken)
    out = []
    for key, what in keys if boards else ():
        if key in taken or key in have:
            continue
        taken.add(key)
        line = '%d, "%s"   %s %s (as %d)' if quote else "%d, %s   %s %s (as %d)"
        out += [(key, line % (key, f, TAG, what, CWC_PARENT)) for f in boards]
    return out


def split_phases(root):
    """{league regulation id: [regulation ids of its phases]} of the split leagues the world file in
    root names ("split <total> regular=<r> groups=<g1>,<g2>"), {} without one"""
    out = {}
    try:
        with open(os.path.join(root, "fl26world.txt"), encoding="utf-8", errors="replace") as f:
            for line in f:
                w = line.split()
                if len(w) < 2 or w[0] != "split" or not w[1].isdigit():
                    continue
                for t in w[2:]:
                    k, _s, v = t.partition("=")
                    if k in ("regular", "groups"):
                        out.setdefault(int(w[1]), []).extend(int(x) for x in v.split(",") if x.isdigit())
    except (OSError, TypeError):
        pass
    return out


def split_boards(mine, root):
    """[(regulation id, map line)] giving a split league's phases the board of the league (anto_n1o
    22.11.2026: in a Master League the SuperLiga Srbije, Parva Liga and SuperLiga Romaniei matches
    wore the default board while Kategoria Superiore and the HNL, leagues of one phase, wore theirs:
    a split league's matches are played under the regulation of its regular season or of its
    groups, and the map had a line for the league's own regulation only -- as SleeveBadge's map
    did, sleeve_ids). mine: the scoreboard lines written for the world's leagues"""
    phases = split_phases(root) if root else {}
    if not phases:
        return []
    taken = {k for k, _t in mine}
    out = []
    for key, text in list(mine):
        m = LINE.match(text)
        if key not in phases or not m:
            continue
        rel = m.group(3).strip()
        name = text.partition(TAG)[2].strip() or rel
        for reg in phases[key]:
            if reg not in taken:
                taken.add(reg)
                out.append((reg, "%d, %s   %s %s (split, as %d)" % (reg, rel, TAG, name, key)))
    return out


def libq_keys(pl):
    """the Pre-Libertadores' regulation ids: each phase's and its ties' (reg + 1024 * k)"""
    ids = (pl.get("cup_ids") or {}).get(LIBQ_KEY) or {}
    return [ids[f] + 1024 * k for f, ties in LIBQ_TIES if isinstance(ids.get(f), int)
            for k in range(ties + 1)]


# B230 (antonimus 25.10.): the scoreboard alone was not enough -- Menu Server's themes, balls,
# referees, referee kits, commentary and goal songs go by the competition id too, so the
# Pre-Libertadores' matches got the generic menu where the game's qualifying round has the
# Libertadores one. Every content\<server>\map_competitions.txt but the scoreboards' (helper_boards)
# gives the phases what it gives regulation 8; Soundtrack Server's music, kept in folders named
# by the id, gets a folder of the round's tracks for each (hard links, no copies of the music).
HELPER_SKIP = {BOARDS.lower(), SPFL_BOARDS.lower()}
SOUNDTRACK = os.path.join("content", "soundtrack-server")
SOUND_SPECIFIC = ("4_Competitions_Specific", "6_Results_Specific", "8_Highlights_Specific")
SOUND_PARENT = "CCL"                 # SoundtrackServer.lua: regulation 8 and its ties play the "CCL" folder
SOUND_MARK = "made by FL26 Mod Studio.txt"
REST = re.compile(r"^\s*(\d+)\s*,(.*?)\s*(#.*)?$")


def helper_lines(pl, path, taken=()):
    """[(regulation id, map line)] giving the Pre-Libertadores' regulations what the map at path
    (any server's map_competitions.txt) gives the game's Libertadores qualifying round, every line
    of it, or [] when the world has no such phases or the map no line for that round; a key a line
    of yours (or taken) has already is left out"""
    keys = libq_keys(pl)
    if not keys or not os.path.isfile(path):
        return []
    rests, have = [], set()
    for l in lbstadiums.read(path)[0]:
        m = REST.match(l)
        if not m or TAG in l:
            continue
        have.add(int(m.group(1)))
        if int(m.group(1)) == LIBQ_PARENT and m.group(2).strip() and m.group(2) not in rests:
            rests.append(m.group(2))
    return [(key, "%d,%s   %s Pre-Libertadores (as %d)" % (key, r, TAG, LIBQ_PARENT))
            for key in keys if key not in taken and key not in have for r in rests]


HELPER_MARK = "Pre-Libertadores (as %d)" % LIBQ_PARENT


def _helper_map(path, mine, log, what, sider=None):
    """our Pre-Libertadores lines (helper_lines) into a server's map: the earlier ones out, the
    rest of the file as it was -- other lines of ours (a world zip's menu themes) are menus()' and
    the stadiums', and no line of yours is switched off (helper_lines leaves out a key you have)"""
    lines, nl, bom, enc = lbstadiums.read(path)
    rows = [l for l in lines if not (TAG in l and HELPER_MARK in l)]
    if not mine and len(rows) == len(lines):
        return 0
    while rows and not rows[-1].strip():
        rows.pop()
    rows += [t for _k, t in mine]
    lbstadiums.keep_before(path, "Switch on: %s map" % what, sider)
    data = (nl.join(rows) + nl).encode(enc, "replace")
    with open(path + ".tmp", "wb") as f:
        f.write((b"\xef\xbb\xbf" if bom else b"") + data)
    os.replace(path + ".tmp", path)
    log("Pre-Libertadores (%s): %d line(s) as regulation %d" % (what, len(mine), LIBQ_PARENT))
    return len(mine)


def helper_servers(pl, sider, world, log=print):
    """the Pre-Libertadores' lines into every other server's map_competitions.txt and their
    music folders into Soundtrack Server's (helper_lines, B230); a world without the phases takes
    ours out again. Returns the lines written"""
    content = os.path.join(sider, "content")
    n = 0
    try:
        dirs = sorted(os.listdir(content))
    except OSError:
        dirs = []
    for d in dirs:
        rel = os.path.join("content", d)
        path = os.path.join(sider, rel, "map_competitions.txt")
        if rel.lower() in HELPER_SKIP or not os.path.isfile(path):
            continue
        n += _helper_map(path, helper_lines(pl, path), log, d, sider)
    keys = libq_keys(pl)
    for sub in SOUND_SPECIFIC:
        top = os.path.join(sider, SOUNDTRACK, sub)
        if not os.path.isdir(top):
            continue
        src = os.path.join(top, SOUND_PARENT)
        tracks = [f for f in os.listdir(src) if f.lower().endswith(".mp3")] if os.path.isdir(src) else []
        made = 0
        for name in os.listdir(top):
            dst = os.path.join(top, name)
            if os.path.isfile(os.path.join(dst, SOUND_MARK)) and (not tracks or not name.isdigit()
                                                                  or int(name) not in keys):
                shutil.rmtree(dst, ignore_errors=True)
        for key in keys if tracks else ():
            dst = os.path.join(top, str(key))
            if os.path.isdir(dst) and not os.path.isfile(os.path.join(dst, SOUND_MARK)):
                continue                        # a folder of your own for the id
            os.makedirs(dst, exist_ok=True)
            for f in tracks:
                if not os.path.exists(os.path.join(dst, f)):
                    try:
                        os.link(os.path.join(src, f), os.path.join(dst, f))
                    except OSError:
                        shutil.copy2(os.path.join(src, f), os.path.join(dst, f))
            with open(os.path.join(dst, SOUND_MARK), "w") as f:
                f.write("Pre-Libertadores: the tracks of %s (regulation %d), for regulation %d\n"
                        % (SOUND_PARENT, LIBQ_PARENT, key))
            made += 1
        if made:
            log("Pre-Libertadores (soundtrack %s): %d folder(s) with the %s tracks" % (sub, made, SOUND_PARENT))
    return n


def write(pl, sider, log=print, root=None, redraw=False):
    """the plan's kits and scoreboards into Kit Server and Scoreboard Server, and a kit made for
    every other new club with colours or a crest (root: the world's folder, for the crests);
    (kits, scoreboards) written. redraw: a Build's, kits of an older drawing drawn again (B213)"""
    _DRAWN.clear()                       # the kits planned are worked out again for this write
    DRAWN_NOW.clear()
    kits, boards = wanted(pl)
    world = safe(pl.get("world") or "FL26 world")
    wroot = root                         # the loop below takes the name `root` for a library's folder
    teams, comps = world_ids(pl, root)
    klib, blib = libs(sider)
    # B130: kserv.lua, when sider.ini loads it, stops at its start when content\kit-server has no
    # map_comp.txt, and the game then shows no kit of Kit Server at all (laracroft7826, 18.10.: his
    # kit-server folder held map.txt alone) -- an empty one is put there, as Kit Server's own
    # download has it. B265 (NedimMM 28.10.): SPFL26's common\kits.lua stops the same way in the
    # folder it reads (his read content\kit-server, B165), so the check is made in the folder the
    # live module reads, for either module
    comp = os.path.join(sider, klib, "map_comp.txt")
    if {"kserv", "kits"} & _live_modules(sider) and os.path.isdir(os.path.dirname(comp)) and not os.path.exists(comp):
        try:
            open(comp, "w").close()
            log("kits: %s had no map_comp.txt, which Kit Server needs -- an empty one made" % klib)
        except OSError:
            pass
    crests_at = _crests_file(sider, klib, world)
    _load_crests(crests_at)
    crests_had = dict(CREST_WORDS)
    make = to_make(pl, root) if root and os.path.isdir(os.path.join(sider, klib)) else []
    _save_crests(crests_at, crests_had)
    # B104: a world that came ready from a zip brought its made kits along, drawn on the PC it was
    # built on -- they are kept, not drawn again
    ready = bool(root) and os.path.exists(os.path.join(root, ".modstudio"))
    # a club with a kit line of your own keeps that kit: no kit made for it, and none of a league
    # package either (pepponeee98, 14.10.: his Serie C lines were switched off at every Build for
    # the package's kits, which went into a folder of the world again each time)
    yours = _yours(sider, klib, world, {t: v[0] for t, v in replaced_clubs(pl).items()}) \
        if (make or kits) else set()
    kept = sorted({x[0] for x in kits if x[0] in yours} | {x[0] for x in make if x[0] in yours})
    # the world's own folder of each club whose kit line is yours: the kits yours has not (p3,
    # g1 ...) come from it, not from the kit Build lent (fill_kit)
    own = {}
    own_world = set()                    # the world's folders of those clubs: Build's prune keeps them
    for key, name, _src in kits:
        if key in yours:
            league, _s, k = name.rpartition("/")
            club = [p for p in (pl.get("leagues") or []) + (pl.get("others") or []) if p["name"] == league]
            cn = (club[0].get("club_names") or []) if club else []
            cname = cn[int(k)] if k.isdigit() and int(k) < len(cn) else ""
            # the recipe's folder on this PC, else the world's copy of it (a zip's, B482)
            at = "%s\\%s\\%s" % (world, safe(league), safe(cname or "club %s" % k))
            own[key] = _src if _src and os.path.isdir(_src) else at
            own_world.add(at)
    mi = made_index(pl)
    for x in make:
        if x[0] in yours:
            own.setdefault(x[0], made_rel(pl, world, x[1], x[2], mi))
            own_world.add(made_rel(pl, world, x[1], x[2], mi))
    kits = [x for x in kits if x[0] not in yours]
    make = [x for x in make if x[0] not in yours]
    if kept:
        log("kits: %d club(s) keep a kit line of your own (%s)" % (len(kept), ", ".join(map(str, kept))))
    mine_folders = yours_folders(sider, klib, set(kept))
    done = []
    # the library folders the plan's clubs have (_lost_kit takes none of them for another club)
    made = {made_rel(pl, world, x[1], x[2], mi).lower() for x in make}
    taken = set(made)
    for p in (pl.get("leagues") or []) + (pl.get("others") or []):
        cn = p.get("club_names") or []
        for k, f in enumerate(p.get("kit_folders") or []):
            if f:
                taken.add(("%s\\%s\\%s" % (world, safe(p["name"]), safe(cn[k] if k < len(cn) and cn[k]
                                                                         else "club %s" % k))).lower())
    # cicciopoli 29.11.2026 (GigaPack 1.0 made editable, 0.4.1): the folders of the clubs with a real
    # kit of the plan (kit_folders) are never taken out by the Build's prune -- a Build that could
    # not use one this time must not lose the only copy of it for good
    # the made folders worked out once: the set built again for each taken folder made a Build
    # of the editable GigaPack hang 20+ min here (B-perf 30.11.2026)
    real_world = taken - made
    missing = []                         # the real kits not found anywhere: said at the end
    lost = {}                            # _lost_kit's walk of the libraries and backups, once
    for lib, file, items, what in ((klib, "map.txt", kits, "kits"),
                                   (blib, "map_competitions.txt", boards, "scoreboards")):
        root = os.path.join(sider, lib)
        if not os.path.isdir(root):
            if items:
                log("NOTE: %d %s come with the world, but %s is not installed -- not written" % (len(items), what, lib))
            done.append(0)
            continue
        mine = []
        adopted = 0                          # _adopt: folders of the world moved in from the other library
        # B259: the folder each id has under this world now, switched on or off (gianito9, 27.10.:
        # the r12 Modpack made editable, its European leagues renamed -- Bulgarian First League to
        # Efbet League -- and a Build left Bulgaria in the lent kits of Other Latin American teams:
        # the source folders are on the PC that built the pack, and the zip's copies sit under the
        # league's old name)
        before = {}
        for l in lbstadiums.read(os.path.join(root, file))[0]:
            m = LINE.match(l)
            f = m.group(3).strip() if m else ""
            if f.lower().startswith(world.lower() + "\\") and os.path.isdir(disk_path(root, f)):
                before.setdefault(int(m.group(2)), f)
        for key, name, src in items:
            if what == "kits":
                league, _s, k = name.rpartition("/")
                club = [p for p in (pl.get("leagues") or []) + (pl.get("others") or [])
                        if p["name"] == league][0]
                cname = (club.get("club_names") or [])[int(k)] if int(k) < len(club.get("club_names") or []) else ""
                rel = "%s\\%s\\%s" % (world, safe(league), safe(cname or "club %s" % k))
                text = '%d, "%s"   %s %s' % (key, rel, TAG, name)
            else:
                rel = "%s\\%s" % (world, safe(name))
                text = "%d, %s   %s %s" % (key, rel, TAG, name)
            if not os.path.isdir(disk_path(root, rel)) and _adopt(sider, lib, rel, what, log):
                adopted += 1
            if os.path.isdir(src):
                _copy(src, disk_path(root, rel), log)
            elif not os.path.isdir(disk_path(root, rel)) and before.get(key) \
                    and before[key].lower() != rel.lower():
                _copy(disk_path(root, before[key]), disk_path(root, rel), log)   # renamed: B259
            elif not os.path.isdir(disk_path(root, rel)) and not (
                    what == "kits" and _lost_kit(sider, lib, world, rel, cname, taken, lost, log)):
                log("  %s of %s: no folder %s, skipped" % (what, name, src))
                if what == "kits":
                    missing.append("%s/%s" % (league, cname or "club %s" % k))
                continue
            # else: the source is on the PC the world was built on, and the world's zip brought
            # the copy under <world>: the line stays (Install mods, whose Switch on dropped it)
            mine.append((key, text))
        if what == "kits" and make:
            # walked once, and only when a kit is worked out: a Switch on that keeps every kit
            # does not walk the library (9 s of _FL26Megapack's, B374)
            walked = []

            def numbers(lib=root):
                if not walked:
                    walked.append(numbers_kits(lib, world, skip=mine_folders))
                return walked[0]
            new = later = 0
            RENUMBERED[0] = 0
            index = os.path.join(root, world, INDEX)
            _load_index(index)
            for tid, league, k, words, away, crest, seed, third in make:
                rel = made_rel(pl, world, league, k, mi)
                if not os.path.isdir(disk_path(root, rel)) and _adopt(sider, lib, rel, what, log):
                    adopted += 1             # the kit the zip brought, not one drawn again
                if crest is None and not redraw and not os.path.isdir(disk_path(root, rel)):
                    # a club with no colours of its own, its kit never drawn (a world from before
                    # the pattern library, or a zip's): drawn at the next Build, not at a Switch on,
                    # which must stay quick (B104); till then it wears the kit Build lent it
                    later += 1
                    continue
                try:
                    drawn = _made(tid, words, away, crest, disk_path(root, rel), numbers, log,
                                  lib=root, ready=ready, redraw=redraw, seed=seed, third=third)
                except Exception as e:               # one bad crest picture must not stop the Build
                    log("  kit of %s: not made (%s)" % (rel, e))
                    continue
                new += drawn
                if drawn:
                    DRAWN_NOW.add(int(tid))
                if drawn and new % 50 == 0:          # B104: a long drawing says how far it is
                    log("kits drawn from colours and crests: %d so far (of at most %d)" % (new, len(make)))
                mine.append((tid, '%d, "%s"   %s %s/%d made' % (tid, rel, TAG, league, k)))
            if os.path.isdir(os.path.dirname(index)):
                _save_index(index)
            log("kits made from colours and crests: %d (%d new or changed)%s" % (
                len(make) - later, new, "" if not walked or walked[0] else "; no kit in the library lends back numbers, so Mod Studio's own are on them"))
            if RENUMBERED[0]:
                log("kits: %d drawn by Mod Studio 0.4 got the new places of the name and the number "
                    "(name above the number), not drawn again" % RENUMBERED[0])
            if later:
                log("kits: %d club(s) without colours of their own get kits at the next Build" % later)
        if adopted:
            log("%s: %d folder(s) of %s were in %s, which the game does not read -- moved into %s"
                % (what, adopted, world, " / ".join(o for o in OTHER_LIBS[what]
                                                    if os.path.normcase(o) != os.path.normcase(lib)), lib))
        if what == "scoreboards":
            mine += helper_boards(pl, os.path.join(root, file), {k for k, _t in mine})
            mine += cwc_boards(pl, os.path.join(root, file), {k for k, _t in mine})
            mine += split_boards(mine, wroot)
        done.append(_map(os.path.join(root, file), mine, log, what, world, sider,
                         teams if what == "kits" else comps))
        if what == "kits" and redraw:              # a Build's, not a Switch on's (which stays quick)
            prune(root, world, file, log, keep=own_world | real_world)
    # after the map: a line of yours that a Switch on put on again counts, and the world's folders
    # the loop above copied or drew are there
    if own and os.path.isdir(os.path.join(sider, klib)):
        for tid, rel in sorted(yours_by_tid(sider, klib, set(own)).items()):
            try:
                added = fill_kit(disk_path(sider, klib, rel), disk_path(sider, klib, own[tid]))
            except OSError as e:
                log("kits: %s: the world's kits not added (%s)" % (rel, e))
                continue
            if added:
                log("kits: %s: your kit had no %s -- the world's put in with it (no other club's kit as %s)"
                    % (rel, "/".join(added), "its" if len(added) == 1 else "their"))
    # B129: the other folder's map too (content\kits or content\kit-server, the one not picked
    # above): Install mods may have merged a world zip's lines there (servers.Server.pick decides
    # its folder its own way), and those lines of ours stayed on for the next world's clubs
    for lib, other, file, what in ((klib, (KITS, SPFL_KITS), "map.txt", "kits"),
                                   (blib, (BOARDS, SPFL_BOARDS), "map_competitions.txt", "scoreboards")):
        for o in other:
            path = os.path.join(sider, o, file)
            if o != lib and os.path.isfile(path):
                # B230: with both scoreboard modules on, the Libertadores line may be in this one
                # (antonimus: content\scoreboards), so the Pre-Libertadores goes by it here too
                _map(path, helper_boards(pl, path) + cwc_boards(pl, path) if what == "scoreboards" else [], log,
                     what + " (" + o + ")", world, sider, teams if what == "kits" else comps)
    menus(sider, world, log)
    helper_servers(pl, sider, world, log)
    sleeves(pl, sider, world, wroot, log)
    if missing:
        # last, so it is the line the player reads (cicciopoli 29.11.2026: 600 real kits gone, the
        # only word of it 600 "skipped" lines in the middle of the Build's log)
        log("WARNING: %d real kit(s) were not found and were left out: %s%s -- those clubs wear a kit "
            "Build lends. Install the world's zip again, or put the kit folders back into %s, then Build again"
            % (len(missing), ", ".join(missing[:5]), " ..." if len(missing) > 5 else "",
               os.path.join(sider, klib, world)))
    return tuple(done)


# A knockout's or a group stage's match carries its regulation id plus 1024 for each tie, round or
# group after the first (SmokePatch's own map: Champions League 2 with 1026, 2050, 3074, 4098; the
# Libertadores groups up to 9 + 8 x 1024). 11.11.2026, Build 4 of the GigaPack: the first match of
# a career at AF Elbasani, the Conference League's first qualifying round (qround ... 536), came
# as tournament id 2584 = 536 + 2 x 1024 -- no line, SleeveBadge.lua's error again.
# 11.11., Build 5: the same match came as 24088 = 536 + 23 x 1024 -- the number is the tie's, not
# the round's, and a u16 id leaves six bits for it: every one of the 63 gets a line.
SLEEVE_STEP, SLEEVE_STEPS = 1024, 63
SLEEVE_KINDS = {"poff": "promotion play-off", "lpre": "preliminary round", "gsuper": "super cup"}


def sleeve_ids(pl, root=None):
    """[(tournament id, name)] of the world's own competitions a match is played in: its leagues
    (the regulation id, as the scoreboards' lines), and with the built world in root the cups, super
    cups, continental cups, European qualifying rounds, play-offs, preliminary rounds and split
    groups its world file names. A cup's id comes with the ids of its later ties, rounds and groups
    too (SLEEVE_STEP)"""
    out, seen = [], set()

    def add(i, name, rounds=False):
        if i not in seen:
            seen.add(i)
            out.append((i, name))
        for k in range(1, SLEEVE_STEPS + 1) if rounds else ():
            j = i + SLEEVE_STEP * k
            if j not in seen and j <= 65535:
                seen.add(j)
                out.append((j, "%s, +%d" % (name, k)))
    for q in pl.get("leagues") or []:
        if q.get("rid") is not None:
            add(int(q["rid"]), q.get("name") or "league")
    if root:
        try:
            with open(os.path.join(root, "fl26world.txt"), encoding="utf-8", errors="replace") as f:
                for line in f:
                    w = line.split()
                    kind = w[0] if w else ""
                    if kind == "qround" and len(w) == 4 and w[3].isdigit():
                        add(int(w[3]), "European qualifying round", True)
                        continue
                    if kind == "split" and len(w) > 1 and w[1].isdigit():
                        for t in w[2:]:
                            k, _s, v = t.partition("=")
                            for x in v.split(",") if k in ("regular", "groups") else ():
                                if x.isdigit():
                                    add(int(x), "league %s (split)" % w[1])
                        continue
                    if kind in SLEEVE_KINDS and len(w) > 1 and w[1].isdigit():
                        add(int(w[1]), SLEEVE_KINDS[kind], True)
                        continue
                    if kind not in ("league", "ccup") or len(w) < 2 or not w[1].isdigit():
                        continue
                    name = line.partition(" name=")[2].strip() or "competition %s" % w[1]
                    add(int(w[1]), name, kind == "ccup")
                    for t in w[2:]:
                        k, _s, v = t.partition("=")
                        if k == "name":
                            break
                        if k in ("cup", "scup", "ko") and v.isdigit():
                            add(int(v), "%s (%s)" % (name, {"cup": "cup", "scup": "super cup", "ko": "knockout"}[k]), True)
        except OSError:
            pass
    return out


def sleeves(pl, sider, world, root=None, log=print):
    """B396 (10.11.2026): SmokePatch's common\\SleeveBadge.lua stops with a Lua error ("attempt to
    concatenate local 'folder' (a nil value)", line 367) at every match of a competition its
    content\\SleeveBadge\\map.txt has no line for -- every league and cup a world adds. Each of the
    world's competitions with no line there gets one of ours, to the folder <world> (no badge in
    it: the match is played with no sleeve badge, as before, and with no error; a badge put in
    content\\SleeveBadge\\<world>\\badge is worn). A line of SmokePatch's or of yours is never
    switched off for one of ours -- but a stock line on the id of a league of the world (B574,
    below). Returns how many lines were written."""
    path = os.path.join(sider, SLEEVES, "map.txt")
    if not os.path.isfile(path):
        return 0
    theirs, stock, ended = set(), set(), False
    for l in lbstadiums.read(path)[0]:
        if re.match(r"\s*#\s*end of map\b", l, re.I):
            ended = True
        m = LINE.match(l[:-len(OFF)] if l.endswith(OFF) else l)
        if not m or TAG in l:
            continue
        if l.endswith(OFF):
            stock.add(int(m.group(2)))         # SmokePatch's, off for a league of ours (below)
        elif not m.group(1):
            theirs.add(int(m.group(2)))
            if not ended:
                stock.add(int(m.group(2)))
    if not ended:
        stock = set()
    # B574 (laracroft7826, beta 0.5.0, 02.12.2026): Swedish clubs wore the 2. Bundesliga's sleeve badge.
    # SmokePatch's stock map (the lines above "# end of map") names FL26's leagues: 138 "ger2", which
    # FL 2027 has no league on, so the Build gave 138 to a league of the world. A league of the world
    # only ever takes an id the game has no league on (leaguebuilder: the free ids), so a stock line
    # on it badges another country's league: it is switched off while the world is on (_map, and back
    # on with the next world). A cup can be the game's own (a league joining its country's cup), and
    # a line of your own (below "# end of map") is kept as before
    leagues = {int(q["rid"]) for q in pl.get("leagues") or [] if q.get("rid") is not None}
    leagues |= {i for i, name in sleeve_ids(pl, root) if name.endswith("(split)")}
    mine = [(i, '%d, "%s"   %s %s' % (i, world, TAG, name)) for i, name in sleeve_ids(pl, root)
            if i not in theirs or (i in stock and i in leagues)]
    # B585 (k050t 06.12.2026): the Club World Cup of 32's groups (1025 ...), knockout and
    # Intercontinental ties had no line either: SleeveBadge.lua:367 at City-PSV (tournament 6145).
    # They wear the folder of the game's Club World Cup, regulation 1 ("FCWC" in SmokePatch's map)
    mine += cwc_boards(pl, path, {k for k, _t in mine}, quote=True)
    return _map(path, mine, log, "sleeve badges", world, sider)


def menus(sider, world, log=print):
    r"""the menu themes world zips brought (content\menu-server\map_competitions.txt, lines
    "<world>\..." with our tag): on while their world is in the game, switched off (#) while
    another one is. Switch on handled kits and scoreboards only, so the Modpack's menus stayed on
    under every other world (B72, our test 16.10.: 88 eu1 and the r7 lines live under
    _FL26MyWorld). Lines of your own are not touched; returns the lines changed"""
    path = os.path.join(sider, MENUS, "map_competitions.txt")
    # B112 (David.BDJ, 17.10.): MenuServer.lua, when sider.ini loads it, stops at its start when
    # content\menu-server has no map_competitions.txt (a world zip with no menus, a clean install
    # with the line switched on by hand) -- an empty one is put there, as for kserv.lua (B130)
    if "menuserver" in _live_modules(sider) and not os.path.exists(path):
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "w").close()
            log("menus: content\\menu-server had no map_competitions.txt, which MenuServer.lua needs -- "
                "an empty one made")
        except OSError:
            pass
    lines, nl, bom, enc = lbstadiums.read(path)
    live = os.path.join(sider, "livecpk")
    want = safe(world).lower() if world else ""
    out, changed = [], 0
    for l in lines:
        body = l[:-len(OFF)] if l.endswith(OFF) else l
        m = LINE.match(body) if TAG in l else None
        w0 = m.group(3).strip().replace("/", "\\").split("\\")[0] if m else ""
        if not w0 or not w0.lower().startswith("_fl26") or not os.path.isdir(os.path.join(live, w0)):
            out.append(l)
            continue
        body = re.sub(r"^(\s*)#\s*", r"\1", body, count=1)
        new = body if w0.lower() == want else "#" + body
        changed += new != l
        out.append(new)
    if changed:
        lbstadiums.keep_before(path, "Switch on: menus map", sider)
        data = (nl.join(out) + nl).encode(enc, "replace")
        with open(path + ".tmp", "wb") as f:
            f.write((b"\xef\xbb\xbf" if bom else b"") + data)
        os.replace(path + ".tmp", path)
        log("menus: %d line(s) of world zips switched %s" % (changed, "with %s" % world if world else "off"))
    return changed


def _read_map(path):
    """{key: folder} of the lines in effect in a map file"""
    lines, _nl, _b, _e = lbstadiums.read(path)
    out = {}
    for l in lines:
        m = LINE.match(l)
        if m and not m.group(1) and m.group(3).strip():
            out.setdefault(int(m.group(2)), m.group(3).strip())
    return out


def collect(recipe, pl, sider, names=None):
    """fill recipe leagues' kit_folders / scoreboard from the world in the game: the folders the
    Kit Server and Scoreboard Server maps give the built plan's team and regulation ids.  A
    league that has them already keeps its own.  Returns (kit folders, scoreboards) found."""
    built = {p["name"]: p for p in ((pl or {}).get("leagues") or []) + ((pl or {}).get("others") or [])}
    klib, blib = libs(sider)
    kmap = _read_map(os.path.join(sider, klib, "map.txt"))
    bmap = _read_map(os.path.join(sider, blib, "map_competitions.txt"))
    nk = nb = 0
    for L in recipe.get("leagues") or []:
        p = built.get(L["name"])
        if not p or (names is not None and L["name"] not in names):
            continue
        teams = p.get("teams") or []
        own = list(L.get("kit_folders") or [])
        # B148: a world from a zip has the folders of the PC that built it; one not on this PC
        # counts as none
        if teams and (not any(own) or not all(os.path.isdir(f) for f in own if f)):
            fs = []
            for k, tid in enumerate(teams):
                if k < len(own) and own[k] and os.path.isdir(own[k]):
                    fs.append(own[k])
                    continue
                rel = kmap.get(int(tid)) if tid is not None else None
                d = disk_path(sider, klib, rel) if rel else ""
                fs.append(d if d and is_kit_folder(d) else "")
                nk += 1 if fs[-1] else 0
            L["kit_folders"] = fs
        if not (L.get("scoreboard") and os.path.isdir(L["scoreboard"])) and p.get("rid") is not None:
            rel = bmap.get(int(p["rid"]))
            d = disk_path(sider, blib, rel) if rel else ""
            if d and os.path.isdir(d):
                L["scoreboard"] = d
                nb += 1
    return nk, nb
