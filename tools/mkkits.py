r"""mkkits.py -- give OUR added clubs a kit, by lending them a shipped one.

Our clubs (the Build passes their ids with --clubs; without it, team id >= 71578) have crests
but no kit definition at all, so on the pitch they
wear whatever the engine falls back to. A kit definition is a named 120-byte blob:

    common/character0/model/character/uniform/team/<number>/<number><TAG><kind>_realUni.bin

where <number> and <TAG> come from the team id, not the id itself (see kit_key below): ids up
to 16383 are `<id>/<id>_DEF_...`, and ids 65536..81919 -- ours -- are `<id-65536>/
<id-65536>_ACL_...`, the same form the shipped archive uses for its own AFC clubs. Club 72163
is looked up as `6627/6627_ACL_1st_realUni.bin`. A file named `72163_DEF_...` is never asked
for, which is what "the kit does not show" was until 2026-09-27.

The blob holds five colour triples, a parameter block, and five 16-byte texture names
(`u<id>p<kit>` and four variants) -- see docs/kits-by-team-id.md.

Making new textures is a separate job. This tool does the cheap half: it copies a shipped
club's blob verbatim, under our club's name. The texture names inside still point at the
donor's textures, which exist, so our club turns out in that club's colours -- a real kit
rather than a fallback, and a different one per club, because 891 shipped clubs have a full
set to lend. Donors are handed out by position in our roster, so a club keeps its kit across
re-runs.

Purely additive: every file written is for an id no shipped file uses, and no shipped file is
read back out or modified.

  # look first: which donor each club would get
  python mkkits.py --team-bin <Team.bin> --unipar <UniformParameter.bin> --list

  # write the kit tree into a cpk root
  python mkkits.py --team-bin <Team.bin> --unipar <UniformParameter.bin> --root <livecpk-root>

  # --colours <json> {team id: [home shirt, away shirt]} in NewLife's words ("stripes #ffffff
  # #0052d5 #ffffff"): such a club gets the shipped kit nearest its own colours instead of the
  # one its place in the roster gives; a third word ("kit server") counts its donors apart

`--unipar` is the shipped archive. Take the newest copy: the game reads the download cpks after
Data, and data_s2526c.cpk carries the last one (dt34_g4.cpk has an older one):

    python cpkx.py <game>\download\data_s2526c.cpk <dir> uniform/team/UniformParameter.bin

`--textures` is the list of kit textures the game ships, from the cpk listings:

    for %f in (<game>\Data\*.cpk <game>\download\*.cpk) do python cpk.py %f >> cpklist.txt

Pass it. A definition is only a pointer to a texture (`u0001p1.ftex` ...), and many shipped
definitions point at textures the game does not have: about 900 clubs have a full set of
definitions, about 700 have the textures. A club lent a definition without its texture wears
the engine's plain fallback kit (seen in game 2026-09-27: donor 2655, no u2655p1.ftex).

Seen in game 2026-09-27: club 72163 with the files named 6627_ACL_* wears its donor's first
and second kit in the pre-match screen and the Strip screen.

--unicolor <the game's UniColor.bin> also writes UniColor.bin with a record per club of ours: the
kit menus offer as many kits as it says, home and away for a team without one.

This writes the per-club files and, with --archive, a repacked UniformParameter.bin with our
entries appended under the same names. Sider looks the entry up by that name
(`find_kit_info:: name: {6627_ACL_1st_realUni.bin}` in sider.log); pass --archive.
"""
import json, os, re, struct, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pesdb

REC, ID_OFF, NAME_OFF, NAME_LEN = 1532, 0x08, 0x170, 0x46
T_NATIONAL = 0x53          # top bit set on the 144 national teams (leaguebuilder.T_NATIONAL)
FIRST_OURS = 71578
KINDS = ("1st_realUni", "2nd_realUni", "GK1st_realUni")
# a third kit, lent when there is one: 511 of the 932 shipped clubs have a 3rd_realUni (6 a 4th).
# A donor without one lends the next donor's, so every club of ours gets three (0.1.8, asked for
# on Discord).
THIRD = "3rd_realUni"
# --plain (editable_kits, GitHub #112): the unlicensed kind of definition instead.  A suffix-less
# <id>_DEF_<kind>.bin is 96 bytes of design parameters and colours, no texture names -- what
# the clubs Edit mode lets you paint carry (199 Zalgiris, 200, 899, 1386 have only those), and
# what team 0 holds as the engine's fallback.  A club with none of its own wears team 0's
# fallback without a slot of its own, and Paste Image did not stick on it; with these it has
# its own 1st/2nd/GK like those clubs.
PLAIN_KINDS = ("1st", "2nd", "GK1st")
PLAIN_SIZE = 96
TEAM_DIR = "common/character0/model/character/uniform/team"
# --fill leaves these alone: the three Master League default teams have no kit in the shipped game
# either, and are never on a pitch
ML_DEFAULTS = (140, 2469, 2696)


# The engine does not use a team id as it stands in a kit name.  Bits 14-16 of the id are a
# range tag and only the rest is the number: 0x1414bdb20 keeps id & 0x23fff, 0x1414bda30
# returns (id >> 14) & 7, and the path builder 0x141ea2400 writes
#     team/<number>/<number><TAG[tag]><kind>_realUni.bin
# with TAG read from the exe's table at 0x14351e460.  Ids 65536..81919 carry tag 4, "_ACL_"
# -- the same names the shipped archive uses for its own 46 AFC clubs -- so club 72163 is
# looked up as team/6627/6627_ACL_1st_realUni.bin.  A tag of 7 or more falls back to _DEF_.
TAGS = ("_DEF_", "_LB_", "_LBN_", "_JL_", "_ACL_", "_SDA_", "_SDN_", "_DEF_")


def kit_key(tid):
    """(folder number, name prefix) the engine asks for, for team id tid"""
    num = tid & 0x23fff
    return num, "%d%s" % (num, TAGS[(tid >> 14) & 7])


def roster(team_bin, only=None):
    """[(team id, name)] of our clubs: the ids in only, or every id from FIRST_OURS. The first
    free id depends on the database under the world (a custom one may leave 71213 free, #54),
    so the Build names its clubs."""
    raw = pesdb.wesys_unpack(open(team_bin, "rb").read())
    out = []
    for i in range(len(raw) // REC):
        r = raw[i * REC:(i + 1) * REC]
        tid = struct.unpack_from("<I", r, ID_OFF)[0]
        if (tid in only) if only is not None else tid >= FIRST_OURS:
            name = r[NAME_OFF:NAME_OFF + NAME_LEN].split(b"\0")[0].decode("utf-8", "replace")
            out.append((tid, name))
    out.sort()
    return out


def national_teams(team_bin):
    """the ids of the game's national teams: never a kit donor, or a new club turns out in
    Belgium's or Wales's shirt (GitHub #57)"""
    raw = pesdb.wesys_unpack(open(team_bin, "rb").read())
    return {struct.unpack_from("<I", raw, i * REC + ID_OFF)[0] for i in range(len(raw) // REC)
            if raw[i * REC + T_NATIONAL] & 0x80}


def archive(path):
    """-> (raw, [(name, offset, size)], the file's own 3-byte wesys prefix or None)"""
    raw, hdr = open(path, "rb").read(), None
    if raw[3:8] == b"WESYS":
        hdr, raw = raw[:3], pesdb.wesys_unpack(raw)
    count = struct.unpack_from("<I", raw, 0)[0]
    es = []
    for i in range(count):
        off, size, noff = struct.unpack_from("<III", raw, 8 + i * 12)
        es.append((raw[noff:raw.index(b"\0", noff)].decode(), off, size))
    return raw, es, hdr


def texture_names(blob):
    """The main texture a kit definition points at, e.g. 'u0001p1' (the other four are variants)."""
    m = re.search(rb"u\d{4,5}[a-z]\d", blob[0x13:])
    return m.group(0).decode() if m else None


def donors(raw, es, textures=None, skip=()):
    """Shipped clubs with a complete set of the three kinds we hand out -- and, when the list of
    shipped textures is given, whose three kits actually have their texture in the game. `skip`:
    ids that lend nothing (the national teams)."""
    blobs = {}
    for name, off, size in es:
        m = re.match(r"(\d+)_DEF_(.+)\.bin$", name)
        if m and size == 120 and int(m.group(1)) not in skip:
            blobs.setdefault(int(m.group(1)), {})[m.group(2)] = raw[off:off + size]
    full = [(tid, b) for tid, b in sorted(blobs.items()) if all(k in b for k in KINDS)]
    if textures is not None:
        full = [(tid, b) for tid, b in full
                if all(texture_names(b[k]) in textures for k in KINDS)]
        for _tid, b in full:
            if THIRD in b and texture_names(b[THIRD]) not in textures:
                del b[THIRD]
    return full


def kinds_of(blobs):
    """the kinds a club of ours is given: the three, and the third kit when it has one (the
    realUni ones), or the three plain ones -- in the shipped archive's order, the player kits
    before the goalkeeper's (1st, 2nd, 3rd, GK1st). Mato 07.11.: with the third written after
    GK1st only two kits could be picked in FL27."""
    return tuple(k for k in KINDS[:2] + (THIRD,) + KINDS[2:] + PLAIN_KINDS if k in blobs)


def plain_donors(raw, es, skip=()):
    """[(id, {kind: blob})] of the shipped teams whose 1st/2nd/GK are only plain definitions
    (no _realUni of any kind), team 0 first"""
    plain, licensed = {}, set()
    for name, off, size in es:
        m = re.match(r"(\d+)_DEF_(.+)\.bin$", name)
        if not m:
            continue
        tid, kind = int(m.group(1)), m.group(2)
        if kind.endswith("_realUni"):
            licensed.add(tid)
        elif kind in PLAIN_KINDS and size == PLAIN_SIZE and tid not in skip:
            plain.setdefault(tid, {})[kind] = raw[off:off + size]
    return [(tid, b) for tid, b in sorted(plain.items())
            if tid not in licensed and all(k in b for k in PLAIN_KINDS)]


def with_third(pairs, pool):
    """pairs with a third kit for every club whose donor has none: the next donor's in pool order
    that has one, so a club keeps it across re-runs"""
    thirds = [(i, b[THIRD]) for i, (_tid, b) in enumerate(pool) if THIRD in b]
    if not thirds:
        return pairs
    at = {tid: i for i, (tid, _b) in enumerate(pool)}
    out = []
    for c, (dtid, blobs) in pairs:
        if THIRD not in blobs:
            i = at.get(dtid, 0)
            blobs = dict(blobs)
            blobs[THIRD] = next((b for j, b in thirds if j > i), thirds[0][1])
        out.append((c, (dtid, blobs)))
    return out


def colours_of(blob):
    """the five RGB triples of a kit definition; [0] is the shirt, [1] its second colour
    (Arsenal a71a2f/d7d7d7, Celtic d7d7d7/189163, Hajduk d7d7d7/103e7f)"""
    return [tuple(blob[4 + 3 * k:7 + 3 * k]) for k in range(5)]


def shirt(words):
    """(body, second) RGB of a shirt described the NewLife way: pattern #body #second #trim"""
    try:
        cols = words.split()[1:3]
        return tuple(tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) for c in cols) if len(cols) == 2 else None
    except (AttributeError, ValueError):
        return None


def cdist(a, b):
    """colour distance weighted the way the eye sees it ("redmean")"""
    r = (a[0] + b[0]) / 2.0
    dr, dg, db = a[0] - b[0], a[1] - b[1], a[2] - b[2]
    return ((2 + r / 256) * dr * dr + 4 * dg * dg + (2 + (255 - r) / 256) * db * db) ** 0.5


def closest(cands, want, used, cols=None):
    """the (donor id, blob) of cands whose shirt is nearest `want` (body, second); a donor lent
    often costs a little more, so clubs of one colour still get different kits.
    cols: {id(blob): colours_of(blob)} made once for all the clubs (27.11.2026: the GigaPack's 8,425
    choices read the colours of the same candidates 7 million times); the same sums, the same answer"""
    def cost(c):
        col = cols[id(c[1])] if cols is not None else colours_of(c[1])
        return 2 * cdist(want[0], col[0]) + cdist(want[1], col[1]) + 25 * used.get(c[0], 0)
    return min(cands, key=cost)


def painted(blob, want):
    """blob with its first two colours (shirt, second) set to want (body, second): the menus
    and scoreboards take a club's colours from its kit definition, the textures stay the
    donor's (JamesNotLike: colours picked in Mod Studio)"""
    if not want:
        return blob
    b = bytearray(blob)
    for k, rgb in enumerate(want[:2]):
        b[4 + 3 * k:7 + 3 * k] = bytes(rgb)
    return bytes(b)


# 08.12.2026 (FL Testovi D1a on k050ab: one club renamed in the GigaPack, 178 s, mato: "Pa ne treba za
# nista puni build jebote"): a Build of names only makes the kits again (a new club's drawn kit folder goes
# by its name), and 24 of its 45 s here went on matched -- 8,497 clubs, 7 million colour sums, the same
# answer as the Build before, since no name is in them. CACHE: what the last Build's KITS_MANIFEST
# ("matched", "sources") says it worked out, for the inputs it gives; a Build reads it with --same and
# --stamp (the same code), and puts what it worked out in its own record (CACHE["now"])
CACHE = {"old": {}, "now": {}}


def _match_key(tag, clubs, pool, colours, cols):
    import hashlib
    firsts = [b["1st_realUni"] for _t, b in pool]
    seconds = [b["2nd_realUni"] for _t, b in pool]
    src = json.dumps([tag, [c[0] for c in clubs], [colours.get(c[0]) for c in clubs],
                      [[t for t, _b in pool], [cols[id(b)] for b in firsts], [cols[id(b)] for b in seconds]]])
    return hashlib.sha1(src.encode("utf-8")).hexdigest()


def matched(clubs, pool, colours, tag="clubs"):
    """[(club, (home donor id, {kind: blob}))]: the home kit and goalkeeper kit of the donor whose
    first kit is nearest the club's home shirt, the second kit from whichever shipped first or
    second kit is nearest its away shirt; a club with no colours keeps the donor its place gives.
    The donors picked (home id, the away kit's place in both) for the same clubs, colours and donors are the last
    Build's (CACHE): the same sums, the same answer"""
    firsts = [(tid, b["1st_realUni"]) for tid, b in pool]
    both = firsts + [(tid, b["2nd_realUni"]) for tid, b in pool]
    by_id = dict(pool)
    cols = {id(b): colours_of(b) for _t, b in both}     # the blobs live as long as `pool`: ids stay theirs
    pos = {id(x): j for j, x in enumerate(both)}       # an away kit: its place in both
    key = _match_key(tag, clubs, pool, colours, cols)
    was = (CACHE["old"].get("matched") or {}).get(tag) or {}
    picks = was.get("picks") if was.get("key") == key and len(was.get("picks") or []) == len(clubs) else None
    now = []
    used, apart, out = {}, {}, []
    for i, c in enumerate(clubs):
        want = list(colours.get(c[0]) or [])
        home, away = [shirt(w) for w in (want + [None, None])[:2]]
        if not home:
            dtid, blobs = pool[i % len(pool)]
            out.append((c, (dtid, blobs)))
            now.append(None)
            continue
        if picks is not None and picks[i]:
            dtid, aj = picks[i]
        else:
            # a third word ("kit server", B444): colours of a Kit Server kit, its donors counted apart
            # so the NewLife clubs get the kits they got before
            u = apart if len(want) > 2 else used
            dtid = closest(firsts, home, u, cols)[0]
            u[dtid] = u.get(dtid, 0) + 1
            aj = None
            if away:
                # rin_10 23.11.: with one shipped club able to lend a kit there was no other donor and
                # Build stopped (min() of nothing); the away kit then comes from that one club too
                x = closest([x for x in both if x[0] != dtid] or both, away, u, cols)
                u[x[0]] = u.get(x[0], 0) + 1
                aj = pos[id(x)]
        blobs = dict(by_id[dtid])
        blobs["1st_realUni"] = painted(blobs["1st_realUni"], home)
        if away:
            blobs["2nd_realUni"] = painted(both[aj][1], away)
        out.append((c, (dtid, blobs)))
        now.append([dtid, aj])
    CACHE["now"].setdefault("matched", {})[tag] = {"key": key, "picks": now}
    return out


def read_textures(path):
    """Texture names out of any text that mentions them -- e.g. `python cpk.py <cpk>` listings."""
    return set(re.findall(r"(u\d{4,5}[a-z]\d)\.ftex", open(path, encoding="utf-8", errors="replace").read()))


TEAM_ENTRY = re.compile(r"(\d+_[A-Z]+_)")    # "6042_ACL_" of 6042_ACL_4th_realUni.bin: a club's entry


def team_stems(team_bin):
    """the name prefixes (kit_key) of every team in the database: the clubs an entry can be for"""
    raw = pesdb.wesys_unpack(open(team_bin, "rb").read())
    return {kit_key(struct.unpack_from("<I", raw, i * REC + ID_OFF)[0])[1] for i in range(len(raw) // REC)}


def overlay(raw, es, paths, stems=None):
    """[(name, blob)] of the archive the game would read without ours: the shipped entries with
    every other mod's UniformParameter.bin laid over them, lowest priority first (an entry a mod
    changes takes its blob, a new one is added).  Our file goes in the first cpk root and hides
    theirs, so without this a club another tool dressed (Kit Studio) lost its entry and Kit
    Server found no kit info for it (Discord 12.10., team 9702).

    B529 (25.11., pepponeee98): a slot-kits pack ("Slotkits Modified for FL26 Mod Studio") has
    six empty kits, 4th to 9th, for every id of ours, 6042_ACL_ to 16383_ACL_ -- 62,052 entries.
    Laid over the game's they made a file of 75,256 entries, Sider's dummify grew it to 17 MB, and
    Kick Off and Edit mode crashed in the engine's reader of that list (0x14a98e5); the same world
    with the old 13,204-entry file played.  With stems (team_stems of the world's Team.bin) a new
    entry for a club the database does not have is left out: the clubs that are there keep every
    kit the pack gives them."""
    items = {name: raw[off:off + size] for name, off, size in es}
    for path in paths:
        try:
            r, e, _h = archive(path)
        except (OSError, ValueError, struct.error) as x:
            print("warning: %s not read (%s)" % (path, x))
            continue
        new = left = 0
        for name, off, size in e:
            if name not in items:
                m = TEAM_ENTRY.match(name)
                if stems is not None and m and m.group(1) not in stems:
                    left += 1
                    continue
                new += 1
            items[name] = r[off:off + size]
        print("%s: %d entries, %d not in the game's" % (path, len(e), new)
              + (", %d left out: for clubs the database does not have (B529)" % left if left else ""))
    return list(items.items())


def unclothed(team_bin, names, skip=()):
    """[(team id, name)] of the clubs in the database with no kit definition of their own at all
    -- clubs another editor added (Discord 12.10.): Kit Server has no kit info to hook for them,
    and on the pitch they wear the engine's fallback"""
    nat = national_teams(team_bin)
    raw = pesdb.wesys_unpack(open(team_bin, "rb").read())
    out = []
    for i in range(len(raw) // REC):
        r = raw[i * REC:(i + 1) * REC]
        tid = struct.unpack_from("<I", r, ID_OFF)[0]
        if tid in nat or tid in skip or tid in ML_DEFAULTS:
            continue
        stem = kit_key(tid)[1]
        if stem + "1st_realUni.bin" not in names and stem + "1st.bin" not in names:
            out.append((tid, r[NAME_OFF:NAME_OFF + NAME_LEN].split(b"\0")[0].decode("utf-8", "replace")))
    out.sort()
    return out


def build(argv):
    def opt(flag, default=None):
        return argv[argv.index(flag) + 1] if flag in argv else default

    team_bin, unipar = opt("--team-bin"), opt("--unipar")
    if not team_bin or not unipar:
        print(__doc__)
        return 2
    root, do_list = opt("--root"), "--list" in argv
    CACHE["old"], CACHE["now"] = old_cache(opt("--same"), opt("--stamp")), {"sources": {}}

    ids = opt("--clubs")
    clubs = roster(team_bin, {int(x) for x in ids.split(",") if x.strip()} if ids is not None else None)
    raw, es, hdr = archive(unipar)
    # --over a;b: the other UniformParameter.bin files the game reads, lowest priority first
    over = [x for x in (opt("--over") or "").split(";") if x]
    items = overlay(raw, es, over, team_stems(team_bin)) if over else None
    names = {n for n, _b in items} if items else {n for n, _o, _s in es}
    fill = unclothed(team_bin, names, {t for t, _ in clubs}) if "--fill" in argv else []
    if fill:
        print("%d clubs of the database have no kit of their own, they get one too: %s" % (
            len(fill), ", ".join("%d %s" % c for c in fill[:20]) + (" ..." if len(fill) > 20 else "")))
    tex = opt("--textures")
    textures = read_textures(tex) if tex else None
    if textures is not None:
        print("%d kit textures listed in %s" % (len(textures), tex))
    else:
        print("warning: no --textures list; a donor whose textures are missing lends a blank kit")
    if "--plain" in argv:
        pool = plain_donors(raw, es, national_teams(team_bin))
        if not pool:
            print("no shipped team has plain %s definitions -- is that the right archive?" % (PLAIN_KINDS,))
            return 1
        print("%d clubs of ours, plain kits from shipped teams %s" % (len(clubs), [t for t, _ in pool]))
        pairs = [(c, pool[i % len(pool)]) for i, c in enumerate(clubs)]
        pairs += [(c, pool[i % len(pool)]) for i, c in enumerate(fill)]
        return write(argv, root, do_list, raw, es, hdr, pairs, items)
    pool = donors(raw, es, textures, national_teams(team_bin))
    if not pool:
        print("no shipped club has all of %s -- is that the right archive?" % (KINDS,))
        return 1
    print("%d clubs of ours, %d shipped clubs able to lend a kit" % (len(clubs), len(pool)))

    col = opt("--colours")
    colours = {int(k): v for k, v in json.load(open(col, encoding="utf-8")).items()} if col else {}
    pairs = with_third(matched(clubs, pool, colours), pool)
    # after ours, and numbered on their own: the clubs of ours keep their donors across re-runs
    pairs += with_third(matched(fill, pool, {}, "fill"), pool)
    if colours:
        print("%d clubs dressed by their own colours" % sum(1 for (tid, _), _p in pairs if shirt((colours.get(tid) or [""])[0])))
    return write(argv, root, do_list, raw, es, hdr, pairs, items)


# B506 (Discord 20.11., GigaPack 1.0): a club with real Kit Server kits wore the lent kit in every
# menu (ML Team info, Player info) until the first match of the session: Kit Server puts its kit
# on a team only at set_kits, the menus read the definition here.  --real <json> {team id: Kit
# Server folder}: such a club's definitions point at its own kit's textures instead, copied under
# TEXTURE_DIR as u<id><var>... (where the game keeps its own, Asset/.../#windx11/u0001p1.ftex in
# dt34_g4.cpk), and carry its shirt colours.  A definition is five 16-byte texture names at 40:
# the kit, then _back, _chest, _leg, _name (1_DEF_1st_realUni.bin: u0001p1, u0001p1_back ...).
TEXTURE_DIR = "Asset/model/character/uniform/texture/#windx11"
SAME_LIST = "kits-same.txt"           # --same: the files the world already has, not written (27.11.2026)
# --stamp <code>: B-perf 30.11.2026, the record of every kit file this run left (written, or the world's
# own the same): its size, time and md5, and the texture it was copied from. The next kits-only Build
# (--same) compares by it instead of reading 26,000 files (pcopy.Manifest); only a record of the same
# code (leaguebuilder.code_stamp, B244) is taken
KITS_MANIFEST = "leaguebuilder-kits.json"


_READ = {}                                # the KITS_MANIFEST read last: (path, size, time) -> its JSON


def read_manifest(same_dir, stamp):
    """the world's KITS_MANIFEST when the same code made it, else {} -- read once for old_manifest and old_cache"""
    if not same_dir or not stamp:
        return {}
    p = os.path.join(same_dir, KITS_MANIFEST)
    try:
        st = os.stat(p)
        k = (os.path.normcase(os.path.abspath(p)), st.st_size, st.st_mtime_ns)
        if k not in _READ:
            with open(p, encoding="utf-8") as f:
                m = json.load(f)
            _READ.clear()
            _READ[k] = m
        m = _READ[k]
    except (OSError, ValueError):
        return {}
    return m if isinstance(m, dict) and m.get("code") == stamp else {}


def old_manifest(same_dir, stamp):
    """{absolute path: (size, mtime_ns, md5, source)} of the world's KITS_MANIFEST, made by the same code"""
    m = read_manifest(same_dir, stamp)
    if not isinstance(m.get("files"), dict):
        return {}
    out = {}
    for rel, v in m["files"].items():
        if isinstance(v, list) and len(v) == 4:
            out[os.path.join(same_dir, rel.replace("/", os.sep))] = v
    return out


def old_cache(same_dir, stamp):
    """{"matched": ..., "sources": ...} of the world's KITS_MANIFEST made by the same code ({} else): CACHE"""
    m = read_manifest(same_dir, stamp)
    return {k: m[k] for k in ("matched", "sources") if isinstance(m.get(k), dict)}


def write_manifest(root, stamp, manifest):
    rows = {os.path.relpath(dst, root).replace(os.sep, "/"): list(v) for dst, v in manifest.now.items()}
    # dumps, then one write: json.dump goes through the encoder written in Python (9 s for the GigaPack's)
    text = json.dumps(dict({"code": stamp, "files": rows}, **{k: v for k, v in CACHE["now"].items() if v}),
                      sort_keys=True)
    with open(os.path.join(root, KITS_MANIFEST), "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
REAL_VAR = {"1st_realUni": "p1", "2nd_realUni": "p2", THIRD: "p3", "GK1st_realUni": "g1"}
REAL_SLOTS = (("KitFile", ""), ("BackNumbersFile", "_back"), ("ChestNumbersFile", "_chest"),
              ("LegNumbersFile", "_leg"), ("NameFontFile", "_name"))
NAMES_AT = 40


def kit_config(vdir):
    """{key: value} of the Kit Server config.txt in vdir ({} without one)"""
    import kitpics
    try:
        txt = open(os.path.join(vdir, "config.txt"), encoding="utf-8-sig", errors="replace").read()
    except OSError:
        return {}
    val = {}
    for line in txt.splitlines():
        m = re.match(kitpics.CONFIG_LINE, line)
        if m:
            val[m.group(2)] = m.group(4).strip().strip('"')
    return val


def rgb(c):
    return tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)) if re.fullmatch(r"#[0-9A-Fa-f]{6}", c or "") else None


def _sig(path):
    try:
        st = os.stat(path)
        return [st.st_size, st.st_mtime_ns]
    except OSError:
        return None


def kit_sources(vdir):
    """(kit_config(vdir), the set of its REAL_SLOTS textures that are there). 08.12.2026: a config.txt of
    the same size and time as the last Build's (CACHE "sources") is not read again -- opening the
    GigaPack's 17,000 of them was most of the 9 s; whether each texture is there is asked as before"""
    old = (CACHE["old"].get("sources") or {}).get(vdir)
    sig = _sig(os.path.join(vdir, "config.txt"))
    if old and sig and old[0] == sig and isinstance(old[1], dict):
        cfg = old[1]
    else:
        cfg = kit_config(vdir)
    if sig:
        CACHE["now"].setdefault("sources", {})[vdir] = [sig, cfg]
    there = set()
    for key, _s in REAL_SLOTS:
        if cfg.get(key):
            p = os.path.join(vdir, cfg[key] + ".ftex")
            if os.path.isfile(p):
                there.add(p)
    return cfg, there


def read_kit_sources(vdirs, workers=8):
    """{vdir: kit_sources(vdir)} read a few at a time (B-perf 30.11.2026: the GigaPack's 17,000 kit
    config.txt files and their textures asked one by one, 15 s of a kits-only Build)"""
    vdirs = sorted(set(vdirs))
    if len(vdirs) < 16:
        return {v: kit_sources(v) for v in vdirs}
    from concurrent.futures import ThreadPoolExecutor
    with ThreadPoolExecutor(max_workers=workers) as ex:
        return dict(zip(vdirs, ex.map(kit_sources, vdirs)))


def real_blob(blob, tid, kind, folder, pre=None):
    """(blob, [(source ftex, texture name)]): kind's definition pointing at the textures of the
    Kit Server kit folder\\<p1|p2|p3|g1>, with its shirt colours; the blob as it was when that kit
    or its KitFile texture is not there.  A number or name texture the kit has no file for stays
    the lent one (it exists)."""
    var = REAL_VAR.get(kind)
    if not var or len(blob) < NAMES_AT + 16 * len(REAL_SLOTS):
        return blob, []
    vdir = os.path.join(folder, var)
    # pre: read_kit_sources' answers, read before (dressed_real); else asked here
    cfg, there = pre[vdir] if pre is not None and vdir in pre else kit_sources(vdir)
    src = [os.path.join(vdir, cfg.get(key, "") + ".ftex") if cfg.get(key) else None for key, _s in REAL_SLOTS]
    if not src[0] or src[0] not in there:
        return blob, []
    b, files = bytearray(blob), []
    for k, (_key, suf) in enumerate(REAL_SLOTS):
        if src[k] and src[k] in there:
            name = "u%d%s%s" % (tid, var, suf)
            b[NAMES_AT + 16 * k:NAMES_AT + 16 * (k + 1)] = name.encode().ljust(16, b"\0")
            files.append((src[k], name))
    c1 = rgb(cfg.get("ShirtColor1") or cfg.get("UniColor_Color1"))
    c2 = rgb(cfg.get("ShirtColor2") or cfg.get("UniColor_Color2")) or c1
    if c1:
        b = bytearray(painted(bytes(b), (c1, c2)))
    return bytes(b), files


def dressed_real(pairs, real, texroot=None, same=None, kept=None, manifest=None):
    """(pairs, clubs dressed, textures copied): the clubs of `real` {id: Kit Server folder} given
    definitions of their own kits (real_blob); with texroot their textures are copied there.
    same, kept: a texture the same byte for byte as same(dst) is not copied; its dst goes in kept"""
    out, clubs, copied = [], 0, 0
    todo = {}                             # dst: src -- copied a few at a time at the end (pcopy, 27.11.2026)
    d = os.path.join(texroot, TEXTURE_DIR.replace("/", os.sep)) if texroot else None
    pre = read_kit_sources(os.path.join(real[tid], REAL_VAR[kind]) for (tid, _nm), (_d, dblobs) in pairs
                           if real.get(tid) for kind in dblobs if kind in REAL_VAR)
    for (tid, nm), (dtid, dblobs) in pairs:
        folder = real.get(tid)
        if folder and os.path.isdir(folder):
            nb, any_ = {}, False
            for kind, blob in dblobs.items():
                nb[kind], files = real_blob(blob, tid, kind, folder, pre)
                any_ = any_ or bool(files)
                for s, name in files:
                    if d:
                        todo[os.path.join(d, name + ".ftex")] = s     # one name twice: the last one, as before
                    copied += 1
            clubs += any_
            dblobs = nb
        out.append(((tid, nm), (dtid, dblobs)))
    if todo:
        import pcopy
        got = pcopy.copy_files([(s, dst) for dst, s in todo.items()], same=same, manifest=manifest)
        if kept is not None:
            kept += [dst for dst, v in got.items() if v == pcopy.SAME]
    return out, clubs, copied


# B175/B506 for the kits Mod Studio draws (Michele, GigaPack 1.0, 30.11.2026; mato: "OBAVEZNO TO
# POPRAVITI"): a new club with a kit drawn from its colours and crest (lbservers, kitpics: the folder
# <world>\<league>\<club> in the kit library, its files u<id><var><suffix>.ftex) wore the lent club's kit
# in every menu until the first match, as the clubs with real kits did before B506. Copied into the
# world as B506's are, the GigaPack's 3,894 drawn kits would be 1.7 GB more; so the definition names
# the drawn kit's own files, and fl26menukits (in fl26lateguards) serves them from the kit library
# when the game asks: --drawn <json> {team id: [folder, folder within the kit library]}. MENU_KITS,
# beside the definitions, says the module where each club's folder is. A club is dressed only when
# every texture its kit names is a file of that folder under the very name the definition gives it.
MENU_KITS = "fl26menukits.txt"


def drawn_blob(blob, tid, kind, folder, pre=None):
    """(blob, file id): kind's definition naming the drawn kit's own files in folder\\<var>, as
    real_blob dresses it, and the id the files carry (tid, or the one they were drawn under);
    (the blob as it was, 0) unless every file is there under the name it gets, the id aside.
    B-Brisbane (k050k 01.12.2026): 645 of the GigaPack's drawn kits have files of the id the club had
    when they were drawn (Brisbane Roar 72291: u71734p1 ...); left out, the club wore the lent kit
    (Shandong's) in the ML menus. The definition still names u<tid>..., fl26menukits finds the file
    under the id MENU_KITS gives it"""
    nb, files = real_blob(blob, tid, kind, folder, pre)
    if not files:
        return blob, 0
    fid, stem = None, "u%d" % tid
    for s, n in files:
        b = os.path.basename(s).lower()
        m = re.match(r"u(\d+)", b)
        if not m or (fid is not None and int(m.group(1)) != fid):
            return blob, 0
        fid = int(m.group(1))
        if b != ("u%d%s.ftex" % (fid, n[len(stem):])).lower():
            return blob, 0
    return nb, fid


def menu_entry(rel, tid, fid):
    """a MENU_KITS line's tail: the folder, and the id its files carry when it is not tid"""
    return rel if not fid or fid == tid else "%s\t%d" % (rel, fid)


def dressed_drawn(pairs, drawn):
    """(pairs, {team id: folder within the kit library}): the clubs of drawn {id: (folder, rel)}
    given definitions of their drawn kits (drawn_blob); nothing is copied"""
    out, dressed = [], {}
    pre = read_kit_sources(os.path.join(drawn[tid][0], REAL_VAR[kind]) for (tid, _nm), (_d, dblobs) in pairs
                           if tid in drawn for kind in dblobs if kind in REAL_VAR)
    for (tid, nm), (dtid, dblobs) in pairs:
        if tid in drawn and os.path.isdir(drawn[tid][0]):
            nb, any_ = {}, 0
            for kind, blob in dblobs.items():
                nb[kind], did = drawn_blob(blob, tid, kind, drawn[tid][0], pre)
                any_ = any_ or did
            if any_:
                dressed[tid] = menu_entry(drawn[tid][1], tid, any_)
            dblobs = nb
        out.append(((tid, nm), (dtid, dblobs)))
    return out, dressed


def menu_kits_text(dressed):
    """MENU_KITS: '<team id>\\t<folder within the kit library>[\\t<id its files carry>]' a line,
    CRLF-free UTF-8 (the third column only when the files carry another id, menu_entry)"""
    return ("# fl26menukits 1: the clubs whose kit definitions name their drawn kit's files (mkkits --drawn)\n"
            + "".join("%d\t%s\n" % (t, dressed[t].replace("/", "\\")) for t in sorted(dressed))).encode("utf-8")


def read_menu_kits(path):
    """{team id: folder} of a MENU_KITS file ({} without one)"""
    out = {}
    try:
        with open(path, encoding="utf-8") as f:
            for line in f:
                t, _s, rel = line.rstrip("\r\n").partition("\t")
                if t.isdigit() and rel:
                    out[int(t)] = rel
    except OSError:
        pass
    return out


def serve_in_world(world, drawn):
    """the clubs of drawn {id: (folder, rel)} dressed in the definitions world already has (its
    UniformParameter.bin and its team\\<n>\\ files): a Switch on that drew their kits just now, after
    the Build that wrote the definitions (a new world's first Build). -> the clubs dressed"""
    tdir = os.path.join(world, TEAM_DIR.replace("/", os.sep))
    p = os.path.join(tdir, "UniformParameter.bin")
    if not drawn or not os.path.isfile(p):
        return {}
    raw, es, hdr = archive(p)
    items = [(name, raw[off:off + size]) for name, off, size in es]
    want = {}                                         # definition name -> (team id, kind)
    for tid in drawn:
        stem = kit_key(tid)[1]
        for kind in REAL_VAR:
            want["%s%s.bin" % (stem, kind)] = (tid, kind)
    pre = read_kit_sources(os.path.join(drawn[tid][0], REAL_VAR[kind]) for n, _b in items if n in want
                           for tid, kind in [want[n]])
    dressed, new, files = {}, [], {}
    for name, blob in items:
        if name in want:
            tid, kind = want[name]
            nb, did = drawn_blob(blob, tid, kind, drawn[tid][0], pre)
            if did:
                dressed[tid] = menu_entry(drawn[tid][1], tid, did)
                blob = nb
                one = os.path.join(tdir, str(kit_key(tid)[0]), name)
                if os.path.isfile(one):
                    files[one] = nb
        new.append((name, blob))
    if not dressed:
        return {}
    out = repack(new, [])
    open(p, "wb").write(pesdb.wesys_pack(out, hdr) if hdr is not None else out)
    for f, b in files.items():
        open(f, "wb").write(b)
    mk = os.path.join(tdir, MENU_KITS)
    allk = read_menu_kits(mk)
    allk.update(dressed)
    open(mk, "wb").write(menu_kits_text(allk))
    return dressed


def opt_of(argv, flag):
    return argv[argv.index(flag) + 1] if flag in argv and argv.index(flag) + 1 < len(argv) else None


def write(argv, root, do_list, raw, es, hdr, pairs, items=None):
    real = argv[argv.index("--real") + 1] if "--real" in argv else None
    if real and not do_list:
        real = {int(k): v for k, v in json.load(open(real, encoding="utf-8")).items()}
    if do_list:
        for (tid, name), (dtid, _) in pairs:
            print("  %6d  %-30s <- shipped club %d" % (tid, name, dtid))
        return 0
    if not root:
        print("nothing written: pass --root <livecpk-root> or --list")
        return 0

    if items is None:
        items = [(name, raw[off:off + size]) for name, off, size in es]
    have = {n for n, _b in items}
    # a kit another mod already gave the club stays: ours would only hide it
    pairs = [((tid, nm), (d, {k: b for k, b in dblobs.items() if "%s%s.bin" % (kit_key(tid)[1], k) not in have}))
             for (tid, nm), (d, dblobs) in pairs]
    # conventinho 23.11.2026 (mato: "nema posudivanja"): a club whose Kit Server kits have no third
    # kit, here or in the world, is not lent another club's: its kit menu offers its own kits only
    nothird = {int(x) for x in (opt_of(argv, "--no-third") or "").split(",") if x.strip().isdigit()}
    if nothird:
        pairs = [((tid, nm), (d, {k: b for k, b in dblobs.items() if not (tid in nothird and k == THIRD)}))
                 for (tid, nm), (d, dblobs) in pairs]
        print("%d clubs without a third kit of their own: none lent" % len({t for (t, _), _p in pairs} & nothird))
    # --same <world>: the kits-only Build (leaguebuilder.pictures_only, 27.11.2026) makes the kits in a
    # folder of their own; a file the world already has byte for byte is not written there, but named
    # in SAME_LIST, and stays in the world as it is (one shirt colour wrote 26,062 files again, 136 s)
    same_dir = opt_of(argv, "--same")
    same = (lambda dst: os.path.join(same_dir, os.path.relpath(dst, root))) if same_dir else None
    kept = []
    stamp = opt_of(argv, "--stamp")
    import pcopy
    manifest = pcopy.Manifest(old_manifest(same_dir, stamp)) if stamp else None
    if real:
        pairs, n, copied = dressed_real(pairs, real, root, same, kept, manifest)
        print("%d clubs wear their Kit Server kits in the menus too (%d textures under %s)" % (
            n, copied, os.path.join(root, TEXTURE_DIR)))
    drawn = opt_of(argv, "--drawn")
    dressed = {}
    if drawn:
        drawn = {int(k): tuple(v) for k, v in json.load(open(drawn, encoding="utf-8")).items()}
        pairs, dressed = dressed_drawn(pairs, drawn)
        print("%d clubs wear their drawn kits in the menus too (fl26menukits serves them from the kit library)"
              % len(dressed))
    written, defs = 0, {}
    for (tid, _), (_, dblobs) in pairs:
        num, stem = kit_key(tid)
        d = os.path.join(root, TEAM_DIR.replace("/", os.sep), str(num))
        for kind in kinds_of(dblobs):
            defs[os.path.join(d, "%s%s.bin" % (stem, kind))] = dblobs[kind]   # one name twice: the last one
            written += 1
    if dressed:
        defs[os.path.join(root, TEAM_DIR.replace("/", os.sep), MENU_KITS)] = menu_kits_text(dressed)
    got = pcopy.write_files(list(defs.items()), same=same, manifest=manifest)   # a few at a time (17,786 for the GigaPack)
    kept += [dst for dst, v in got.items() if v == pcopy.SAME]
    if manifest is not None:
        write_manifest(root, stamp, manifest)
    print("wrote %d kit definitions under %s" % (written, os.path.join(root, TEAM_DIR)))
    if same_dir:
        with open(os.path.join(root, SAME_LIST), "w", encoding="utf-8", newline="\n") as f:
            f.write("".join(os.path.relpath(k, root).replace(os.sep, "/") + "\n" for k in sorted(kept)))
        print("%d kit files the same as in %s: not written again" % (len(kept), same_dir))

    if "--archive" in argv:
        out = repack(items, pairs)
        if hdr is not None:                       # keep the file's own wesys prefix
            out = pesdb.wesys_pack(out, hdr)
        p = os.path.join(root, TEAM_DIR.replace("/", os.sep), "UniformParameter.bin")
        os.makedirs(os.path.dirname(p), exist_ok=True)     # no club written: no folder yet (#54)
        open(p, "wb").write(out)
        print("wrote %s (%d bytes, shipped entries plus ours)" % (p, len(out)))
    uc = argv[argv.index("--unicolor") + 1] if "--unicolor" in argv else None
    if uc:
        over = [x for x in (opt_of(argv, "--unicolor-over") or "").split(";") if x]
        out, added = unicolor(uc, pairs, over)
        p = os.path.join(root, TEAM_DIR.replace("/", os.sep), "UniColor.bin")
        os.makedirs(os.path.dirname(p), exist_ok=True)
        open(p, "wb").write(out)
        print("wrote %s (%d clubs of ours added: the kit menus offer each its kits)" % (p, added))
    return 0


# UniColor.bin (same folder): a record of 85 bytes per team, sorted by team id -- u32 id, u8 the
# number of kits, then 10 slots of u16 kind and two RGB triples (shirt, second colour).  The kit
# select menus offer as many kits as this count says; a team without a record gets home and away
# only, which is what every club of ours had (mato 08.11.: "jos uvijek vidim samo dva dresa od
# svake ekipe"), the third kit made, in UniformParameter and in Kit Server, but never offered.
UC_REC, UC_SLOTS = 85, 10
UC_KIND = {"1st": 0, "2nd": 1, "3rd": 2, "GK1st": 16}


def unicolor_records(raw):
    """{team id: record} of a UniColor.bin, unpacked"""
    if len(raw) % UC_REC:
        raise ValueError("UniColor.bin: %d bytes, not records of %d" % (len(raw), UC_REC))
    return {struct.unpack_from("<I", raw, i)[0]: raw[i:i + UC_REC] for i in range(0, len(raw), UC_REC)}


def unicolor_record(tid, dblobs):
    """the record of a club of ours: one slot per kit it is given (kinds_of order), the colours
    of each definition"""
    kinds = kinds_of(dblobs)[:UC_SLOTS]
    out = bytearray(struct.pack("<IB", tid, len(kinds)))
    for k in range(UC_SLOTS):
        if k < len(kinds):
            c = colours_of(dblobs[kinds[k]])
            out += struct.pack("<H", UC_KIND[kinds[k].replace("_realUni", "")]) + bytes(c[0]) + bytes(c[1])
        else:
            out += bytes(2) + bytes([255]) * 6
    return bytes(out)


def unicolor(path, pairs, over=()):
    """the game's UniColor.bin with a record for every club of ours that has kits, sorted by
    team id; the game's records stay byte for byte, a club the game has keeps its own.  over:
    other mods' UniColor.bin, lowest priority first, their records laid over the game's as
    overlay lays their kits (alessandroo 23.11.2026: Slotkits_V3's kit counts were hidden)"""
    data, hdr = open(path, "rb").read(), None
    if data[3:8] == b"WESYS":
        hdr, data = data[:3], pesdb.wesys_unpack(data)
    recs = unicolor_records(data)
    for o in over:
        try:
            od = open(o, "rb").read()
            if od[3:8] == b"WESYS":
                od = pesdb.wesys_unpack(od)
            theirs = unicolor_records(od)
        except (OSError, ValueError, struct.error) as x:
            print("warning: %s not read (%s)" % (o, x))
            continue
        print("UniColor.bin of %s laid over the game's: %d records, %d changed" % (
            o, len(theirs), sum(1 for t, r in theirs.items() if recs.get(t) != r)))
        recs.update(theirs)
    added = 0
    for (tid, _), (_, dblobs) in pairs:
        if tid not in recs and kinds_of(dblobs):
            recs[tid] = unicolor_record(tid, dblobs)
            added += 1
    out = b"".join(recs[t] for t in sorted(recs))
    return (pesdb.wesys_pack(out, hdr) if hdr is not None else out), added


def repack(items, pairs):
    """[(name, blob)] entries byte for byte (the shipped ones and other mods'), then ours -- same
    header/index/names/blobs shape."""
    items = list(items)
    for (tid, _), (_, dblobs) in pairs:
        for kind in kinds_of(dblobs):
            items.append(("%s%s.bin" % (kit_key(tid)[1], kind), dblobs[kind]))
    index_end = 8 + len(items) * 12
    names, name_at = bytearray(), {}
    for name, _ in items:
        if name not in name_at:
            name_at[name] = index_end + len(names)
            names += name.encode() + b"\0"
    while len(names) % 16:
        names += b"\0"
    blob_start = index_end + len(names)
    out = bytearray(struct.pack("<II", len(items), 8))
    blobs, at = bytearray(), blob_start
    for name, b in items:
        out += struct.pack("<III", at, len(b), name_at[name])
        blobs += b
        at += len(b)
    return bytes(out + names + blobs)


if __name__ == "__main__":
    sys.exit(build(sys.argv))
