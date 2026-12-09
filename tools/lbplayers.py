r"""the squads of a recipe: read them, and write the recipe's player changes into a world.

A recipe keeps its player changes under "players", one entry per club:

    "players": {
      "72318":          {"edits": {"180590": {"name": "Ivan Example", "Speed": "88"}},
                         "add": [{"like": "180590", "name": "New Boy", "Registered Position": "CF"}],
                         "remove": ["180611"]},
      "Liga Example/3": {"edits": {"0": {"name": "Marko Primjer", "Registered Position": "GK"}}}
    }

A club of the game is keyed by its team id and its players by player id.  A new club of the
recipe has no id until the world is built, so it is keyed "<league name>/<k>" (k from 0, the
club's place in the league) and its players by their place in the squad (0 to SQUAD-1): every
new club starts with the same squad, a copy of the first shipped club with SQUAD players
(mkplayers.py), so the place says which player it is.

Every value is the text a cell of playeredit.py's CSV takes ("CF", "Right", "85"), checked with
playeredit.parse when the world is built; "name", "shirt" and "order" are the name (all four
name slots), the shirt number (his own in the squad: whoever else wore it takes a free one,
unique_shirts) and the squad order (the first eleven by order start); "face" is
a face folder, moved to the player's id when the world is built (lbfaces.py); "portrait" is a
picture, the player's portrait ("mini face") without a face of his own (player_portraits).

A club's "join" lists players who come to it and keep their record:

    "players": {
      "3":     {"join": ["180590", "Liga Example/3/7"]},     # Bosnia: two players called up
      "72318": {"join": ["41234"]}                            # a club signs player 41234
    }

A player is named by his id, or a new club's player by "<league name>/<k>/<place>". A national
team (Team.bin marks the 144 of them, T_NATIONAL) calls him up: he gets a second assignment and
stays at his club. A club signs him: his club assignment moves over (a transfer), or he gets one
if he had no club. Either way he goes to the end of the squad order with a shirt number nobody
there wears, and the squad he left closes its order up behind him.

"id" is the id a new player takes instead of the next free one -- a new club's player (by its
place) or one of "add" -- so a face, portrait or option file made for that id finds him. It has
to be above the game's own ids (Player.bin keeps them in id order) and free.

A club's "roles" names its captain and set-piece takers (the six flags of ROLES):

    "players": {
      "Liga Example/3": {"roles": {"captain": "4", "penalties": "9", "left corners": "+0"}},
      "72318":          {"roles": {"captain": "180590"}}
    }

A player is named the way "edits" keys him: a new club's player by his place in the squad, one of
its "add" list by "+n", a club of the game's by his id. The roles it names are the club's; the
ones it leaves out are picked as for a club with none (pick_roles). recipe_roles.

"coach_portrait" is a picture for the club's manager.  The game shows a manager's portrait from
common/render/symbol/coach/coach_<coach id>.png, 256 pixels square (1001 of them in dt15_x64.cpk,
940 of the 961 shipped coaches have one; the Master League's own managers are in coachML/<id>.png).
A club names its manager in Team.bin +0x00, so the picture goes under the id of the club's
manager in the world: the shipped one for a game club, the one mkcoaches added for a new club.
"""
import collections, csv, functools, os, re

import pesdb
import playeredit as E
from lbrating import FIELDS as RATING_FIELDS, move, rating, shift_to, shifted   # what Mod Studio shows (B53)

P_REC, P_ID = E.P_REC, E.P_ID
A_REC = E.A_REC
SQUAD = 30            # places of a new club: leaguebuilder.SQUAD, which Build sets here (run3: the Modpack's)
MIN_SQUAD = 18        # a new club may lose players down to this: eleven and seven on the bench
FIELDS = list(E.FIELDS)
# Players.row: (name, bit, mask, add, shown) of each field; shown: E.show writes it as a word, the
# others are str() of the number (09.12.2026: 61.8 million E.show calls, 25 s of the GigaPack's Build)
_ROW_FIELDS = [(n, E.FIELDS[n][0], (1 << E.FIELDS[n][1]) - 1, E.FIELDS[n][2],
                n in ("Registered Position", "Stronger Foot")) for n in FIELDS]


def plain_copy(x):
    """a deep copy of recipe data (dicts, lists, strings, numbers) through pickle: the same as
    copy.deepcopy for those, about ten times quicker (09.12.2026: 26 s of the GigaPack's Build);
    anything pickle does not take goes to copy.deepcopy"""
    import pickle
    try:
        return pickle.loads(pickle.dumps(x, pickle.HIGHEST_PROTOCOL))
    except Exception:
        import copy
        return copy.deepcopy(x)


CLUB_MAX = 40        # the most players a shipped club has
NATIONAL_MAX = 26     # the most a shipped national team has
# what to do when the ids run out (B161, vmican 19.10.: a world of 90 leagues stopped Build with
# only this, and the game kept the world of the last Build, so "Remove does nothing")
FULL = (" -- the world has too many players. Take out a league or two (Leagues > Remove), then Build "
        "again")
PID_MAX = 262143      # a player id Mod Studio hands out stays below this: the engine packs a
                      # player id into 18 bits (handle = id << 14 | n), and a world with a player
                      # id of 262144 or more crashes when a new Master League is created
                      # (FL_2026.exe+0xf325a4, the player lookup returns nothing; measured 14.10.2026)
STAND_IN = 1 << 30    # a player's id while _keep_ids moves him (B282): past any real one, never kept
T_NATIONAL = 0x53     # Team.bin: top bit set on the 144 national teams (leaguebuilder.T_NATIONAL)
T_COUNTRY = 0x46      # Team.bin: the country, 9 bits from bit 2 (144 of 144 national teams)
T_COACH = 0x00        # Team.bin: the id of the club's manager in Coach.bin (mkcoaches.T_COACH)
PORTRAIT = 256        # a manager's portrait is a PNG this many pixels square
PLAYER_PORTRAIT = 128  # a player's portrait (mini face) is a DDS this many pixels square: the game's
                      # own size; FL27 does not survive bigger ones (180 until 02.11., lbpack.PORTRAIT)
PICTURES = (".png", ".jpg", ".jpeg", ".bmp", ".webp", ".dds")
BASIC = ["Registered Position", "Age", "Height (cm)", "Weight (kg)", "Stronger Foot", "Nationality"]
KEYS = ["name", "shirt", "order"] + FIELDS


class Error(Exception):
    pass


def u32(b, o):
    return int.from_bytes(b[o:o + 4], "little")


def load(d, n):
    p = os.path.join(d, n)
    if not os.path.exists(p):
        raise Error("no %s in %s" % (n, d))
    return bytearray(pesdb.wesys_unpack(open(p, "rb").read()))


def new_key(league, k):
    return "%s/%d" % (league, k)


def new_ref(league, k, n):
    """a new club's player, for a "join" list: club k of the league, squad place n"""
    return "%s/%d/%d" % (league, k, n)


def split_ref(ref):
    """(club key, place) of a new club's player ref, or (None, pid) of a game player's"""
    ref = str(ref)
    if ref.isdigit():
        return None, int(ref)
    club, _s, n = ref.rpartition("/")
    return club, (int(n) if n.isdigit() else None)


def teams(base):
    """{team id: (national, country id)} from Team.bin"""
    import mkworld as W
    raw = load(base, "Team.bin")
    out = {}
    for o in range(0, len(raw) - W.T_REC + 1, W.T_REC):
        c = (u32(raw, o + T_COUNTRY) >> 2) & 0x1ff
        out[u32(raw, o + W.T_ID)] = (bool(raw[o + T_NATIONAL] & 0x80), c)
    return out


# the abilities the overall rating of each kind of position is the mean of
RATED = {"GK": ["GK Awareness", "GK Catching", "GK Clearing", "GK Reflexes", "GK Reach"],
         "CB": ["Defensive Awareness", "Ball Winning", "Speed", "Physical Contact", "Heading", "Jump"],
         "DMF": ["Low Pass", "Lofted Pass", "Ball Control", "Stamina", "Ball Winning", "Offensive Awareness"],
         "CF": ["Offensive Awareness", "Ball Control", "Dribbling", "Finishing", "Speed", "Acceleration"]}


def overall(row):
    """a rough overall rating, the mean of the abilities the position leans on: Build's own
    yardstick for squads.  The rating the game shows is rating() (lbrating.py, B53)"""
    pos = row.get("Registered Position", "CF")
    if pos == "GK":
        names = RATED["GK"]
    elif pos in ("CB", "LB", "RB"):
        names = RATED["CB"]
    elif pos in ("DMF", "CMF"):
        names = RATED["DMF"]
    else:
        names = RATED["CF"]
    vals = [int(row[n]) for n in names if str(row.get(n, "")).isdigit()]
    return round(sum(vals) / len(vals)) if vals else 0


# the letters NFKD leaves whole, that one database folds to plain Latin anyway
FOLD = str.maketrans({"\u0142": "l", "\u0141": "l", "\u00f8": "o", "\u00d8": "o",
                      "\u0111": "d", "\u0110": "d", "\u00e6": "ae", "\u00c6": "ae",
                      "\u0153": "oe", "\u0152": "oe",
                      # the Turkish dotless i: "Y\u0131ld\u0131z" is "Yildiz" in the game (B31); \u00df, \u00fe, \u00f0, \u0127, \u0140
                      "\u0131": "i", "\u00df": "ss", "\u00fe": "th", "\u00de": "th",
                      "\u00f0": "d", "\u00d0": "d", "\u0127": "h", "\u0126": "h",
                      "\u0140": "l", "\u013f": "l"})


@functools.lru_cache(maxsize=1 << 18)
def _letters(s):
    """B303: cached -- B102's look-up compares every release row with the game's players of his
    surname, three and a half million calls for one league, ten seconds of a frozen window"""
    import unicodedata
    s = unicodedata.normalize("NFKD", s.casefold()).translate(FOLD)
    return "".join(ch for ch in s if ch.isalnum())


def _words(s):
    """the words of a name; a full stop or a hyphen splits as a space does, so an initial
    without its space ("K.Swiderski") is still its own word"""
    import re
    return [w for w in re.split(r"[\s\-.\u2013\u2014]+", s.strip()) if w]


def same_name(a, b):
    """the same player's name as two databases write it: whole, or with the first name cut to
    its initial ("Florian Niederlechner" / "F. Niederlechner"), or with the surname first
    ("Niederlechner Florian"); accents, case, hyphens aside"""
    if _letters(a) == _letters(b):
        return True
    wa, wb = _words(a), _words(b)
    if len(wa) < 2 or len(wb) < 2:
        return False
    if sorted(map(_letters, wa)) == sorted(map(_letters, wb)):   # the surname first
        return True
    if (_letters(wa[0])[:1] == _letters(wb[0])[:1]
            and _letters("".join(wa[1:])) == _letters("".join(wb[1:]))):
        return True
    # a middle name one database leaves out ("Yann Aurel Bisseck" / "Yann Bisseck", B31): the
    # same first and last name, and every middle word of the shorter name in the longer one
    la, lb = list(map(_letters, wa)), list(map(_letters, wb))
    short, full = (la, lb) if len(la) < len(lb) else (lb, la)
    return (len(short) < len(full) and short[0] == full[0] and short[-1] == full[-1]
            and all(w in full[1:-1] for w in short[1:-1]))


def same_player(a, b):
    """the release names this game player by his id (NewLife's game_id) and the two names fit: as
    same_name, or a name of one word that is a word of the other ("Alisson" / "Alisson Becker",
    "Gabriel" / "Gabriel Magalhaes", B111), or the same surname with the same first letter
    ("Kostas Tsimikas" / "Konstantinos Tsimikas", "Ebere Eze" / "Eberechi Eze"). Only for an id
    the release gives: by the name alone a word in common proves nothing."""
    if same_name(a, b):
        return True
    wa, wb = [_letters(w) for w in _words(a)], [_letters(w) for w in _words(b)]
    wa, wb = [w for w in wa if w], [w for w in wb if w]
    if not wa or not wb:
        return False
    if len(wa) == 1 or len(wb) == 1:
        one, other = (wa, wb) if len(wa) == 1 else (wb, wa)
        return len(one[0]) >= 3 and one[0] in other
    return wa[-1] == wb[-1] and len(wa[-1]) >= 3 and wa[0][:1] == wb[0][:1]


def loose_name(a, b):
    """how the names of a release row and of a player of the game may be one man's (B421, the
    second pass of newlife.game_twin, and checktwins.py), or "": "same" the same letters or words; "one" a name of one word
    that is a word of the other ("Rafael" / "Rafael Monteiro"); "part" every word of the shorter
    name in the longer ("Gonzalez Pirez" / "Leandro Gonzalez Pirez"); "initial" the same surname
    and a first name cut short ("M. ter Stegen" / "Marc-Andre ter Stegen", "Leo" / "Leonardo");
    "first" the same surname and first letter only ("Giorgos" / "Georgios"). A name alone proves
    nothing: game_twin asks the club or the nationality, the age and the height with it."""
    wa = [w for w in map(_letters, _words(a)) if w]
    wb = [w for w in map(_letters, _words(b)) if w]
    if not wa or not wb:
        return ""
    if sorted(wa) == sorted(wb) or "".join(wa) == "".join(wb):
        return "same"
    short, full = (wa, wb) if len(wa) <= len(wb) else (wb, wa)
    if len(short) < len(full) and all(w in full for w in short) and max(map(len, short)) >= 4:
        return "one" if len(short) == 1 else "part"
    if wa[-1] == wb[-1] and len(wa[-1]) >= 3 and wa[0][:1] == wb[0][:1]:
        f, g = sorted((wa[0], wb[0]), key=len)
        if (len(f) <= 2 or g.startswith(f)) and all(w in full for w in short[1:]):
            return "initial"
        return "first"
    return ""


class Squads:
    """the players of a set of tables (the game's, or a built world's)"""

    def __init__(self, db):
        self.db = db
        self.players = load(db, "Player.bin")
        self.assigns = load(db, "PlayerAssignment.bin")
        self.index = {u32(self.players, i * P_REC + P_ID): i * P_REC for i in range(len(self.players) // P_REC)}
        self.by_club = collections.defaultdict(list)
        self.file_order = collections.defaultdict(list)
        for i in range(len(self.assigns) // A_REC):
            o = i * A_REC
            pack = u32(self.assigns, o + E.A_PACK)
            self.by_club[u32(self.assigns, o + E.A_TID)].append(
                ((pack & E.ORDER_MASK) >> E.ORDER_SHIFT, u32(self.assigns, o + E.A_PID), E.shirt_of(pack), o))
            self.file_order[u32(self.assigns, o + E.A_TID)].append(u32(self.assigns, o + E.A_PID))
        for v in self.by_club.values():
            v.sort()
        self.clubs_of = collections.defaultdict(list)     # player id -> [team id] (club and national)
        for tid, v in self.by_club.items():
            for _order, pid, _shirt, _o in v:
                self.clubs_of[pid].append(tid)

    def name(self, pid):
        o = self.index[pid]
        return E.cstr(self.players[o + E.P_NAME:o + E.P_NAME + E.P_NAME_LEN])

    def summary(self):
        """[{player, name, Nationality, Registered Position, Age, rating, clubs}] of every player,
        for finding one (the Players page's Sign / Call up list); read once, a few seconds"""
        if getattr(self, "_summary", None) is None:
            # rated like the Players page (rating(), the game's number): the mean of the five
            # GK abilities made Ter Stegen a 91 here and an 85 in the game (cwrti, 23.10.)
            need = {"Nationality", "Registered Position", "Age"}
            need |= set(RATING_FIELDS)
            out = []
            for pid, o in self.index.items():
                rec = self.players[o:o + P_REC]
                r = {n: E.show(n, E.getf(rec, n)) for n in need}
                r["player"] = str(pid)
                r["name"] = E.cstr(rec[E.P_NAME:E.P_NAME + E.P_NAME_LEN])
                r["rating"] = rating(r)
                r["clubs"] = list(self.clubs_of.get(pid, []))
                out.append(r)
            self._summary = out
        return self._summary

    def row(self, pid, shirt=None, order=None):
        o = self.index[pid]
        rec = self.players[o:o + P_REC]
        r = {"player": str(pid), "name": E.cstr(rec[E.P_NAME:E.P_NAME + E.P_NAME_LEN])}
        if shirt is not None:
            r["shirt"], r["order"] = str(shirt), str(order)
        v = int.from_bytes(rec, "little")     # once a row, not once a field (27.11.2026: 62 million reads)
        for n, b, m, add, shown in _ROW_FIELDS:
            r[n] = E.show(n, (v >> b & m) + add) if shown else str((v >> b & m) + add)
        return r

    def squad(self, tid):
        """[row] of a club, in squad order"""
        return [self.row(pid, shirt, order) for order, pid, shirt, _o in self.by_club.get(tid, [])
                if pid in self.index]

    def proto(self, per=None):
        """the squad every new club starts with (mkplayers.py picks it the same way)"""
        per = SQUAD if per is None else per        # the world's (leaguebuilder.use_squad), not 30 for good
        tid = next((c for c in sorted(self.by_club) if len(self.by_club[c]) >= per), None)
        if tid is None:
            return []
        keep = set(self.file_order[tid][:per])            # mkplayers copies the first `per` in the file
        rows = [r for r in self.squad(tid) if int(r["player"]) in keep]
        for k, r in enumerate(rows):
            r["player"] = str(k)
            r["name"] = ""                       # mkplayers names them FL Pnnnnn
        return rows


# FL 2027 (mato 07.11.2026: "ratinzi i budzeti su nam bitni, za realnost karijera"; FL27 only):
# Build measures squads and brings players to a level with the game's own rating (lbrating), so
# a placeholder player brought to 63 shows 63. FL26 keeps the rough overall it always had: its
# worlds' abilities do not change. use_game sets it.
EXACT = False


def level(row):
    """the rating Build measures a player with: the game's own in FL 2027, overall() in FL26"""
    if EXACT:
        import lbrating
        return lbrating.rating(row)
    return overall(row)


def fill_level(club, league):
    """the rating a prototype player who stays at a NewLife club is brought to: the club's own
    players' lower quarter, or the league's when the club has fewer than three; None: no ratings"""
    xs = sorted(club if len(club) >= 3 else league)
    return xs[len(xs) // 4] if xs else None


def at_level(row, want):
    """{ability: text} that move every ability of `row` by one amount, so its rating is `want`
    (as Mod Studio's Squad level does: abilities stop at 40 and 99)"""
    if EXACT:
        import lbrating
        return lbrating.shifted(row, lbrating.shift_to([row], want))
    d = want - overall(row)
    return {n: str(max(40, min(99, int(row.get(n) or 40) + d))) for n, _b in E.ABILITIES}


def keeper_side(a, b):
    """True when positions a and b are on either side of the goalkeeper line"""
    return (a == "GK") != (b == "GK")


def new_position(a, pos, rows, want):
    """a new player (a recipe "add" entry, a copy of the club's player a["like"]) given the
    registered position pos: rated 2 (natural) there, and 0 at every position over the keeper line
    from it.  When pos is over that line from the player he is a copy of, he becomes a copy of a
    player of that kind from rows (the club's players; pos itself first, the rating nearest
    `want` next) brought to the rating `want`, his own ability and position changes dropped.
    B201/B202 (JoJofiaz 22.10.): a new player copied from a midfielder and made a keeper kept
    the midfielder's natural positions; one copied from a keeper and made a CF kept the keeper's
    abilities, and the Rating box took them to 99.  Returns the row he is now a copy of, or None."""
    if pos not in E.POSITIONS:
        return None
    like = next((r for r in rows if r.get("player") == str(a.get("like"))), None)
    src = None
    if like is not None and keeper_side(like.get("Registered Position"), pos):
        kind = [r for r in rows if r.get("player") and not keeper_side(r.get("Registered Position"), pos)]
        if kind:
            src = min(kind, key=lambda r: (r.get("Registered Position") != pos,
                                           abs(rating(r) - want) if want else 0))
            for n, _b in E.ABILITIES:
                a.pop(n, None)
            for p in E.POSITIONS:
                a.pop(p, None)
            a["like"] = src["player"]
            if want:
                m = dict(src)
                m.update({k: v for k, v in a.items() if k != "like"})
                a.update(shifted(m, shift_to([m], want)))
    a[pos] = "2"
    for p in E.POSITIONS:
        if keeper_side(p, pos):
            a[p] = "0"
    return src


SQUAD_MADE = 30      # the places a NewLife squad of the recipe was made for when it does not say


def fit_places(c):
    """a NewLife club's players entry made for fewer places than the world has now (World options >
    Players per new club raised after the league was added, 0.2.5): the places it never knew
    leave the club, else they would stay the prototype players, "FL P" men at a real club. Its
    own squad comes from the NewLife Database again (Update) or by picking its players"""
    made = int(c.get("squad_places") or SQUAD_MADE)
    if made < SQUAD:
        gone = set(c.get("remove") or [])
        gone |= {str(n) for n in range(made, SQUAD)}
        c["remove"] = sorted(gone, key=lambda x: int(x) if x.isdigit() else 1 << 30)


def fill_newlife(pl, base, log=print):
    """pl's "players" with the prototype players who stay at a NewLife club brought to its level
    (fill_level), for recipes whose leagues were added before Mod Studio did it itself (Risto
    04.10.: a top club's clones at fourth-tier sides). A place the recipe edits is left alone.
    Returns a new players dict; pl is not changed.
    B299 (Risto 30.10.): a NewLife club with no rated player of its own in a league with none
    either -- or with no squad from the release at all -- kept the clones of a top club (70-81
    in a Polish fourth division). Those are brought to the division's level (TIER_LEVEL), as
    fill_tiers does for a new club with no squad."""
    out = plain_copy(pl.get("players") or {})
    mine = {p["rid"]: p for p in pl.get("leagues") or [] if "rid" in p}
    proto, n, nt = None, 0, 0
    for L in pl.get("leagues") or []:
        nl = (L.get("newlife") or {}).get("clubs") or []
        if not nl:
            continue
        for k in range(len(nl)):
            c = out.get(new_key(L["name"], k))
            if c is not None:
                fit_places(c)
        clubs = [out.get(new_key(L["name"], k)) or {} for k in range(len(nl))]
        own = [[level(ch) for ch in (c.get("edits") or {}).values() if "Registered Position" in ch] for c in clubs]
        league = [x for xs in own for x in xs]
        # B433 (Xxspedd's Build log, 12.11.2026): a club of the game that plays in this league has
        # its own squad and is no club Build makes. It got a squad of prototypes here all the same,
        # which the next step threw away with "players of <league>/<n>: the club was not built,
        # skipped" -- 89 such lines for a large world, each one read as a club gone wrong
        game = {int(k) for k in (L.get("game_clubs") or {})}
        for k, c in enumerate(clubs):
            if k in game and not c:
                continue                  # the game's own club: its squad is the game's
            if not c.get("edits") and c.get("join"):
                continue                  # the game's players take its places
            if proto is None:
                proto = Squads(base).proto()
                if not proto:
                    return out
            want = fill_level(own[k], league) if c.get("edits") else None
            d = None
            if want is None:
                d = round(TIER_LEVEL[min(tier_of(L, mine), len(TIER_LEVEL)) - 1]
                          - sum(level(r) for r in proto) / len(proto))
            edits = c.setdefault("edits", {})
            gone = set(c.get("remove") or [])
            for place in range(min(SQUAD, len(proto))):
                key = str(place)
                if key not in edits and key not in gone:
                    edits[key] = at_level(proto[place], want if d is None else level(proto[place]) + d)
                    n += 1
                    nt += d is not None
            if edits and new_key(L["name"], k) not in out:
                out[new_key(L["name"], k)] = c
    if n - nt:
        log("  %d prototype players at NewLife clubs brought to their club's level" % (n - nt))
    if nt:
        log("  %d prototype players at NewLife clubs with no rated player brought to their division's level"
            % nt)
    return out


# The average rating a placeholder squad is brought to by the division it plays in: the first
# division, the second ... and every one below the fifth as the fifth. Every new club used to
# start with the same clone of one shipped squad (77.6 on average, the 2025-26 tables), so a
# sixth-tier side was a 4.5-star team (Risto, Discord 03.10.).
TIER_LEVEL = (72, 67, 63, 60, 57)


def tier_of(p, mine):
    """the division a planned league plays in: 1 for a top flight, 2 under it ...; a league of
    the game above counts as a top flight"""
    t, up = 1, p.get("above")
    for _ in range(8):
        if not up:
            break
        t += 1
        q = mine.get(up)
        up = q.get("above") if q else None
    return t


def game_club_tiers(base):
    """{team id: division} of the clubs of the game's leagues (1 the top flight; a club in two,
    the higher); pre-season tournaments left out"""
    import leaguebuilder as LB
    import mkleague as M
    leagues = LB.game_leagues(base)
    friendly = LB.friendly_cids(leagues)
    regs = M.load(base, "CompetitionRegulation.bin")
    tier = {LB.u16(regs[i * M.REG:], M.R_ID): M.get_tier(regs[i * M.REG:(i + 1) * M.REG])
            for i in range(len(regs) // M.REG)}
    out = {}
    for rid, cid, _n, teams in leagues:
        t = tier.get(rid) or 0
        if cid in friendly or t < 1:
            continue
        for tid in teams:
            out[tid] = min(out.get(tid, t), t)
    return out


def fill_tiers(pl, base, log=print):
    """pl's "players" with the placeholder squads of the new clubs that have no squad of their
    own (no NewLife squad, not a club of the game) moved to their division's level
    (TIER_LEVEL): every player by the same amount, so the squad keeps its spread. A place the
    recipe edits or removes is left alone. Returns a new players dict; pl is not changed."""
    out = plain_copy(pl.get("players") or {})
    mine = {p["rid"]: p for p in pl.get("leagues") or [] if "rid" in p}
    proto, n, clubs = None, 0, 0
    for p in pl.get("leagues") or []:
        if (p.get("newlife") or {}).get("clubs"):
            continue                      # fill_newlife's: the release's squads
        game = {int(k) for k in (p.get("game_clubs") or {})}
        want = TIER_LEVEL[min(tier_of(p, mine), len(TIER_LEVEL)) - 1]
        if p.get("age_limit"):            # a youth league: its own level, not its division's
            want = YOUTH_LEVEL
        for k in range(len(p.get("teams") or [])):
            if k in game:
                continue
            c = out.setdefault(new_key(p["name"], k), {})
            edits, gone = c.setdefault("edits", {}), set(c.get("remove") or [])
            if proto is None:
                proto = Squads(base).proto()
                if not proto:
                    return out
            d = round(want - sum(level(r) for r in proto) / len(proto))
            moved = 0
            for place in range(min(SQUAD, len(proto))):
                key = str(place)
                if key not in edits and key not in gone:
                    edits[key] = at_level(proto[place], level(proto[place]) + d)
                    moved += 1
            if not edits:
                del c["edits"]
            if not c:
                del out[new_key(p["name"], k)]
            n += moved
            clubs += 1 if moved else 0
    swaps = swap_clubs(pl)
    if swaps:
        tier_of_club = game_club_tiers(base)
        for p in (pl.get("leagues") or []) + (pl.get("others") or []):
            for at, g in (p.get("game_clubs") or {}).items():
                key = swap_key(p["name"], at)
                if key not in swaps:
                    continue
                # toro_04: the division the moved club played in, which this club plays now
                t = tier_of_club.get(int(g.get("id") or 0)) or tier_of(p, mine)
                want = TIER_LEVEL[min(t, len(TIER_LEVEL)) - 1]
                if proto is None:
                    proto = Squads(base).proto()
                    if not proto:
                        return out
                c = out.setdefault(key, {})
                edits = c.setdefault("edits", {})
                d = round(want - sum(level(r) for r in proto) / len(proto))
                for place in range(min(SQUAD, len(proto))):
                    edits.setdefault(str(place), at_level(proto[place], level(proto[place]) + d))
                n += len(edits)
                clubs += 1
    if n:
        log("  placeholder squads of %d clubs brought to their division's level (%s)"
            % (clubs, ", ".join("%d. %d" % (i + 1, v) for i, v in enumerate(TIER_LEVEL))))
    return out


YOUTH_LEVEL = 45     # a youth league's placeholder squads (leaguebuilder.YOUTH_LEVEL, by level())


def youth_age(league, k, place, lo, hi):
    """the age Build gives a player of a youth league who has none of the recipe's: spread over lo..hi
    and the same at every Build (by league, club and place)"""
    import zlib
    return lo + zlib.crc32(("%s/%d/%d" % (league, k, place)).encode("utf-8")) % (hi - lo + 1)


def fill_youth(pl, log=print):
    """pl's "players" with an age for every player of a youth league (a league with "age_limit")
    who has none of the recipe's: youth_age, within its limits. A NewLife club keeps its real
    players' ages, a club of the game its own, and an age the recipe gives stays as it is (Build
    says how many are outside the limits: the game module moves them at the first season change).
    Returns a new players dict; pl is not changed."""
    import copy
    out = copy.deepcopy(pl.get("players") or {})
    given = outside = 0
    for p in pl.get("leagues") or []:
        lim = p.get("age_limit")
        if not lim:
            continue
        lo, hi = lim
        game = {int(k) for k in (p.get("game_clubs") or {})}
        nl = list((p.get("newlife") or {}).get("clubs") or [])
        for k in range(len(p.get("teams") or []) or int(p.get("clubs") or 0)):
            if k in game or (k < len(nl) and nl[k]):
                continue
            key = new_key(p["name"], k)
            c = out.setdefault(key, {})
            edits, gone = c.setdefault("edits", {}), {str(x) for x in c.get("remove") or []}
            for place in range(SQUAD):
                if str(place) in gone:
                    continue
                e = edits.setdefault(str(place), {})
                age = str(e.get("Age") or "").strip()
                if not age.isdigit():
                    e["Age"] = str(youth_age(p["name"], k, place, lo, hi))
                    given += 1
                elif not lo <= int(age) <= hi:
                    outside += 1
            if not edits:
                del c["edits"]
            if not c:
                del out[key]
    if given:
        log("  youth leagues: %d players given an age within their league's limits" % given)
    if outside:
        log("  youth leagues: %d players have an age of the recipe outside their league's limits; the "
            "game module moves them on at the first season change" % outside)
    return out


LINEUP = ["GK", "CB", "CB", "RB", "LB", "DMF", "DMF", "RMF", "LMF", "AMF", "CF"]   # 4-2-3-1


SECOND_POS = 6   # a player at a position he can also play (rating 1) counts with this much off

# ismael 22.10.: a new club kept the shirt numbers of the squad Build cloned for it, place by
# place, so a striker wore 1 and a keeper 10. Now the eleven wear the numbers of their places
# (the keeper 1, the full backs 2 and 3, the centre backs 4 and 5, the striker 9 ...), most
# particular place first, and the rest of the squad the usual numbers of their line
ROLE_SHIRTS = {"GK": (1,), "RB": (2,), "LB": (3,), "CF": (9, 10, 11, 7), "AMF": (10, 8, 7, 11),
               "DMF": (6, 8, 5, 4), "CB": (4, 5, 3, 2, 6), "CMF": (8, 6, 10, 14), "RWF": (7, 11, 10),
               "LWF": (11, 7, 10), "RMF": (7, 11, 8), "LMF": (11, 7, 10), "SS": (10, 9, 11, 7)}
ROLE_FIRST = ["GK", "RB", "LB", "CF", "AMF", "DMF", "CB", "CMF", "RWF", "LWF", "RMF", "LMF", "SS"]
LINE_OF = {"GK": "GK", "CB": "DEF", "LB": "DEF", "RB": "DEF", "DMF": "MID", "CMF": "MID", "LMF": "MID",
           "RMF": "MID", "AMF": "MID", "LWF": "FWD", "RWF": "FWD", "SS": "FWD", "CF": "FWD"}
LINE_SHIRTS = {"GK": (1, 13, 12, 25, 31, 99, 30, 40),
               "DEF": (2, 3, 4, 5, 15, 22, 23, 24, 26, 28, 32, 33, 34, 35, 36, 38),
               "MID": (6, 8, 10, 14, 16, 18, 20, 21, 27, 37, 39, 42, 44),
               "FWD": (9, 7, 11, 17, 19, 21, 27, 29, 39, 45, 47, 49)}


def position_shirts(squad, lineup=None):
    """{key: shirt number} for a squad [(key, squad order, registered position)]: the players at
    orders 0-10 take the numbers of their places in the formation (lineup, the role of each
    place; the 4-2-3-1 by default), the others the usual numbers of their position's line, in
    squad order; each number once, a keeper's numbers to outfield players only when nothing
    else is free"""
    places = list(lineup or LINEUP)
    taken, out = set(), {}

    def give(key, wants, keeper):
        n = next((x for x in wants if x not in taken), None)
        if n is None:
            free = [x for x in range(1, 100) if x not in taken]
            n = (free[0] if keeper else next((x for x in free if x not in E.KEEPER_SHIRTS), free[0]))
        taken.add(n)
        out[key] = n
    rows = sorted(squad, key=lambda r: r[1])
    eleven = [(k, places[n], pos) for n, (k, _o, pos) in enumerate(rows[:len(places)])]
    bench = rows[len(places):]
    for role in ROLE_FIRST:
        for k, place, pos in eleven:
            if place == role:
                # a keeper wears a keeper's number wherever a short squad puts him, an outfielder
                # in goal (a squad with no keeper) one of his line's
                if pos == "GK":
                    give(k, LINE_SHIRTS["GK"], True)
                else:
                    give(k, ROLE_SHIRTS[role] if role != "GK" else LINE_SHIRTS[LINE_OF.get(pos, "MID")], False)
    for k, place, pos in eleven:              # a place of no known role
        if k not in out:
            give(k, LINE_SHIRTS[LINE_OF.get(pos, "MID")], pos == "GK")
    for k, _o, pos in bench:
        give(k, LINE_SHIRTS[LINE_OF.get(pos, "MID")], pos == "GK")
    return out


def given_shirt(ch):
    """the shirt number a player's change gives (1-99), or None"""
    v = str((ch or {}).get("shirt", "") or "").strip()
    return int(v) if v.isdigit() and 1 <= int(v) <= 99 else None


def unique_shirts(squad, given):
    """{key: new shirt number} for the players of one squad who share a number: squad
    [(key, shirt, registered position)] in squad order, given the keys whose number the recipe
    (or a pack) gives. A given number stays with its player -- the first of the squad, should the
    recipe give one number twice -- and anybody else who wears it takes a free one of his line's
    usual numbers (LINE_SHIRTS), a keeper's number only for a keeper. Megapack (mato 06.11.): a
    pack names every player's number; the players it does not name (prototype stand-ins, the
    game's own players of a club it changes) kept theirs and two players wore the same one."""
    worn, clash = set(), []
    for k, s, pos in squad:
        if k in given:
            if s in worn:
                clash.append((k, pos))
            else:
                worn.add(s)
    for k, s, pos in squad:
        if k not in given:
            if s in worn:
                clash.append((k, pos))
            else:
                worn.add(s)
    out = {}
    for k, pos in clash:
        keeper = pos == "GK"
        n = next((x for x in LINE_SHIRTS[LINE_OF.get(pos, "MID")] if x not in worn
                  and (keeper or x not in E.KEEPER_SHIRTS)), None)
        if n is None:
            free = [x for x in range(1, 100) if x not in worn]
            n = next((x for x in free if (x in E.KEEPER_SHIRTS) == keeper), free[0])
        worn.add(n)
        out[k] = n
    return out


def best_eleven(rows, lineup=None):
    """{player: new order} that puts the strongest player for each place of the formation at
    orders 0-10 (the formation hands out places in that order) -- lineup, the role of each
    place, or the new clubs' default 4-2-3-1 -- and everyone else after them in the order
    they had. A player whose registered position the place is (or rated 2 there) competes at
    his overall; one who can also play there (rated 1) at his overall less SECOND_POS, so a
    Declan Rice (CMF, can play DMF) starts over a 62-rated youth DMF, but a real DMF close
    to him keeps the place; one who cannot play there comes after everyone who can, and one
    whose own position would be left short later stays for it."""
    left = list(rows)
    pick = []
    places = list(lineup or LINEUP)
    seen, ints = {}, {}                  # (row, place): its level there -- a formation has places twice

    def level_at(r, pos):
        k = (id(r), pos)
        if k not in seen:
            if EXACT:                    # the abilities read once a player, not once a place (27.11.2026)
                import lbrating
                if id(r) not in ints:
                    ints[id(r)] = lbrating._ints(r)
                seen[k] = lbrating.rating_of(ints[id(r)], pos)
            else:
                seen[k] = level(dict(r, **{"Registered Position": pos}))
        return seen[k]
    for i, pos in enumerate(places):
        later = places[i + 1:]
        # 09.12.2026 (the GigaPack's Build: 3.9 million sums over the squad, 36 s): the places
        # left and the players left by position, counted once a place; ids_n takes r himself out
        # (every copy of him, as `x is not r` did)
        later_n = collections.Counter(later)
        regs = collections.Counter(x.get("Registered Position") for x in left)
        ids_n = collections.Counter(id(x) for x in left)

        def needed(r):
            """taking r for this place would leave a later place of his own position short"""
            reg = r.get("Registered Position")
            return later_n[reg] > regs[reg] - ids_n[id(r)]

        def score(r):
            rating = int(r.get(pos, "0") or 0) if str(r.get(pos, "")).isdigit() else 0
            own = r.get("Registered Position") == pos or rating == 2
            # a goalkeeper in goal, and nobody else while there is one; no goalkeeper outfield
            # while an outfield player is left (Dinamo Zagreb's third keeper at centre back)
            keeper = (r.get("Registered Position") == "GK") == (pos == "GK")
            o = level_at(r, pos)
            return (keeper, own or not needed(r), own or rating == 1, o - (0 if own else SECOND_POS), own, o)
        if not left:
            break
        best = max(left, key=score)
        pick.append(best)
        left.remove(best)
    return {r["player"]: str(n) for n, r in enumerate(pick + bench_order(left))}


BENCH_LINES = ("DEF", "MID", "FWD")


def bench_order(rows):
    """the players past the eleven in the order the game fills the bench with (orders 11 on):
    the best keeper, then the best of each line (defence, midfield, attack), then the other
    outfield players by level, the other keepers last; equal levels keep their old order.
    dylan182007 23.11.: a new club kept its prototype's order (keepers, then the centre backs,
    the full backs ... the strikers last), so the game's bench was every keeper and defender and
    no striker"""
    rows = sorted(rows, key=lambda r: int(r.get("order", "0") or 0))
    lev = {id(r): level(r) for r in rows}

    def line(r):
        return LINE_OF.get(r.get("Registered Position"), "MID")

    def best(of):
        return max(of, key=lambda r: lev[id(r)]) if of else None   # max keeps the first of equals
    out, left = [], list(rows)
    for want in ("GK",) + BENCH_LINES:
        r = best([x for x in left if line(x) == want])
        if r is not None:
            out.append(r)
            left.remove(r)
    out += sorted((r for r in left if line(r) != "GK"), key=lambda r: -lev[id(r)])
    out += [r for r in left if line(r) == "GK"]
    return out


# 0.2.4: a new club with no formation of its own got the engine's fixed 4-2-3-1 whatever its
# squad (the Modpack: 1212 clubs, every one 4-2-3-1). Build now picks one of the game's
# formations (leaguebuilder.formations) for it from its squad: pick_formation.
PICK_FROM = 14      # the outfield players a formation is picked for: the best eleven and three more
PLAYABLE = 0.4      # a place filled by a player who can also play there (rated 1) counts this much
PICK_STRENGTH = 0.25  # the best of them counts this much more than the weakest
PICK_MARGIN = 0.5   # a formation this close to the best fit loses to a more common one
PICK_USED = 5       # only shapes this many clubs of the game play: one club's is its coach's idea
ROLES_OUT = ["CB", "LB", "RB", "DMF", "CMF", "LMF", "RMF", "AMF", "LWF", "RWF", "SS", "CF"]


def formation_fit(players, roles):
    """how well players [(weight, {role: 1 natural / PLAYABLE / 0})] fill the outfield places
    of roles (the role of each place): every place takes the player who adds most to it, best
    first, then a place left empty is filled by moving a player over when someone else takes
    his place (a CB who is also a DMF moves up when a free CB can take his). Returns the total."""
    left = collections.Counter(r for r in roles if r != "GK")
    pairs = sorted(((-w * f, i, r) for i, (w, fits) in enumerate(players) for r, f in fits.items() if f > 0))
    at = {}                                     # player -> role he plays
    for _v, i, r in pairs:
        if i not in at and left[r] > 0:
            at[i] = r
            left[r] -= 1

    def val(i, r):
        w, fits = players[i]
        return w * fits.get(r, 0)
    for _round in range(len(roles)):
        best = None
        for r in [r for r in left if left[r] > 0]:
            for i, q in at.items():              # i moves from q to r, someone free takes q
                if val(i, r) <= 0:
                    continue
                for j in range(len(players)):
                    if j in at:
                        continue
                    gain = val(i, r) + val(j, q) - val(i, q)
                    if gain > 1e-9 and (best is None or gain > best[0]):
                        best = (gain, i, j, q, r)
        if best is None:
            break
        _g, i, j, q, r = best
        at[i], at[j] = r, q
        left[r] -= 1
    return sum(val(i, r) for i, r in at.items())


def pick_formation(rows, formations):
    """the formation of `formations` ([{label, places}], most used first: leaguebuilder.
    formations) that the squad rows fit best: its best PICK_FROM outfield players, each counted
    by his strength (1 for the weakest of them to 1 + PICK_STRENGTH for the best, by overall
    at his registered position), where his registered position or a position he is rated 2 at
    is a natural place (counts whole) and one he is rated 1 at a place he can play (PLAYABLE).
    So the formation that gives most of them a natural place wins, the stronger ones first; a
    shape fewer than PICK_USED clubs of the game play is not taken, and one within PICK_MARGIN
    of the best total that more clubs of the game use wins over it. Returns the entry, or None
    with no formations or no outfield players."""
    formations = [e for e in formations or () if e.get("clubs", PICK_USED) >= PICK_USED]
    if not formations:
        return None
    out = []
    for n, r in enumerate(rows):
        reg = r.get("Registered Position")
        if reg and reg != "GK":
            out.append((-level(r), n, r))
    out = [r for _o, _n, r in sorted(out)[:PICK_FROM]]
    if not out:
        return None
    ovs = [level(r) for r in out]
    lo, hi = min(ovs), max(ovs)
    players = []
    for r, o in zip(out, ovs):
        fits = {}
        for role in ROLES_OUT:
            v = str(r.get(role, "") or "")
            if role == r.get("Registered Position"):
                fits[role] = 1.0
            elif v == "2":                      # as good, but his own position goes first
                fits[role] = 1.0 - 1e-6
            elif v == "1":
                fits[role] = PLAYABLE
        players.append((1 + PICK_STRENGTH * (o - lo) / max(1, hi - lo), fits))
    import mktactics
    scores = [formation_fit(players, mktactics.roles(e["places"])) for e in formations]
    top = max(scores)
    return next(e for e, s in zip(formations, scores) if s >= top - PICK_MARGIN)


def lineup_problems(rows, lineup=None):
    """what is wrong with a squad's first eleven (rows in squad order) for the formation
    lineup (the role of each place 0-10, or the default 4-2-3-1): ["gk"] for a goalkeeper
    outfield or an outfield player in goal, ["pos"] for a starter with no rating at all for
    his place; [] when it is fine"""
    out = []
    eleven = sorted(rows, key=lambda r: int(r.get("order", "0") or 0))[:11]
    for r, pos in zip(eleven, lineup or LINEUP):
        reg = r.get("Registered Position")
        if (reg == "GK") != (pos == "GK"):
            out.append("gk")
        elif reg != pos and str(r.get(pos, "0")) in ("", "0"):
            out.append("pos")
    return sorted(set(out))


def club_lineups(db, base):
    """{team id: the role of each place 0-10} from the first tactics of every club that has
    any (the world's Tactics.bin, or the game's when the world writes none)"""
    import mktactics
    src = db if os.path.exists(os.path.join(db, "Tactics.bin")) else base
    if not os.path.exists(os.path.join(src, "Tactics.bin")):
        return {}
    rows, forms, _h = mktactics.read(src)
    out = {}
    for k, club, _s in rows:
        if club not in out and k in forms and len(forms[k][0]) == mktactics.PLACES:
            out[club] = mktactics.roles(forms[k][0])
    return out


T_NATIONAL = 0x53                          # Team.bin: top bit set on the national teams
MIN_KEEPERS = 2
MIN_SQUAD = 18                             # eleven and a full bench; the game ships 19 at least
# the shape a short squad is filled towards: how many of each kind a squad of 18 has
SHAPE = [("GK", ("GK",), 2), ("CB", ("CB",), 4), ("FB", ("LB", "RB"), 3),
         ("MF", ("DMF", "CMF", "AMF", "LMF", "RMF"), 5), ("FW", ("CF", "SS", "LWF", "RWF"), 4)]


def sign_keepers(db, log=print):
    """gives every club of db with fewer than MIN_KEEPERS goalkeepers the ones it lacks, and
    one with fewer than MIN_SQUAD players the rest (the kinds of player it is shortest of, by
    SHAPE): free agents (players with no club, in the world's tables) at about the level of
    its first eleven, at the end of its squad order. A club whose keeper moved on in the
    NewLife data with nobody coming in (RB Salzburg), or a NewLife squad with one keeper, had
    none to start or one to cover. Returns {team id: [player id]}."""
    import mkworld as W
    sq = Squads(db)
    raw = load(db, "Team.bin")
    national, clubs = set(), set()
    for o in range(0, len(raw) - W.T_REC + 1, W.T_REC):
        t = u32(raw, o + W.T_ID)
        (national if raw[o + T_NATIONAL] & 0x80 else clubs).add(t)
    taken = {pid for t, v in sq.by_club.items() if t in clubs for _o, pid, _s, _a in v}
    # a free agent who shares a name (and so may be the same man) with a player at a club is
    # left alone: the NewLife data can give a real player an id of its own
    def key(name):
        w = [_letters(x) for x in _words(name)]
        return (w[0][:1], "".join(w[1:])) if len(w) > 1 else ("", "".join(w))
    names = {key(sq.name(pid)) for pid in taken if pid in sq.index}
    pool = []
    for pid in sorted(sq.index):
        if pid in taken:
            continue
        r = sq.row(pid)
        if r.get("name") and key(r["name"]) not in names:
            pool.append((pid, level(r), int(r.get("Age") or 0), r.get("Registered Position")))
    kind = {pos: k for k, poss, _n in SHAPE for pos in poss}
    assigns = sq.assigns
    eid = max(u32(assigns, i * A_REC + E.A_EID) for i in range(len(assigns) // A_REC)) + 1
    signed = {}
    for tid in sorted(clubs):
        v = sq.by_club.get(tid) or []
        if not v:
            continue
        rows = [sq.row(pid) for _o, pid, _s, _a in v if pid in sq.index]
        count = collections.Counter(kind.get(r.get("Registered Position"), "MF") for r in rows)
        need = []
        for _k in range(MIN_KEEPERS - count["GK"]):
            need.append("GK")
            count["GK"] += 1
        while len(rows) + len(need) < MIN_SQUAD:
            k = max(SHAPE[1:], key=lambda e: e[2] - count[e[0]])[0]
            need.append(k)
            count[k] += 1
        if not need:
            continue
        top = sorted((level(r) for r in rows), reverse=True)[:11]
        want = (sum(top) / len(top) if top else 65) - 3
        packs = [u32(assigns, a + E.A_PACK) for _o, _p, _s, a in v]
        order = max(o for o, _p, _s, _a in v) + 1
        for k in need:
            fit = [g for g in pool if kind.get(g[3], "MF") == k]
            if not fit or order > E.ORDER_MASK >> E.ORDER_SHIFT:
                break
            best = min(fit, key=lambda g: (abs(g[1] - want) + (0 if 19 <= g[2] <= 34 else 4), g[0]))
            pool.remove(best)
            shirt = E.free_shirt(packs, keeper=k == "GK")
            pack = E.with_shirt(order << E.ORDER_SHIFT, shirt)
            e = bytearray(A_REC)
            for off, x in ((E.A_EID, eid), (E.A_PID, best[0]), (E.A_TID, tid), (E.A_PACK, pack)):
                e[off:off + 4] = x.to_bytes(4, "little")
            assigns += e
            packs.append(pack)
            eid += 1
            order += 1
            signed.setdefault(tid, []).append(best[0])
    if signed:
        _check_orders(assigns)
        open(os.path.join(db, "PlayerAssignment.bin"), "wb").write(pesdb.wesys_pack(bytes(assigns)))
        log("  %d club(s) short of goalkeepers or players signed %d free agent(s)"
            % (len(signed), sum(len(x) for x in signed.values())))
    return signed


def squad_counts(db, tids):
    """{team id: players} of the clubs in `tids`, by db's PlayerAssignment.bin"""
    assigns = load(db, "PlayerAssignment.bin")
    count = collections.Counter(u32(assigns, i * A_REC + E.A_TID) for i in range(len(assigns) // A_REC))
    return {tid: count.get(tid, 0) for tid in tids}


# the six role flags of an assignment (bits 16-21 of its pack, playeredit.ORDER_MASK): the captain
# and the set-piece takers. Only a few of the game's clubs carry them; with none the game made the
# first in the squad order -- always the goalkeeper -- captain of every club Build wrote (mato 18.10.).
# The bit of each role as the game's Game Plan > Player Settings shows it (Al Kuwait test career,
# 18.10.: bit 0 right corners ... bit 5 captain); its "FK Taker 2" has no flag of its own
ROLE_SHIFT = 16
ROLES = ["right corners", "short free kicks", "left corners", "long free kicks", "penalties", "captain"]


def _num(r, n):
    v = r.get(n, "")
    return int(v) if str(v).isdigit() else 0


ROLE_KEYS = {
    "captain": lambda r: (_num(r, "Captaincy"), overall(r) + min(_num(r, "Age"), 33)),
    "penalties": lambda r: (_num(r, "Penalty Specialist"), _num(r, "Finishing") + _num(r, "Place Kicking")),
    "long free kicks": lambda r: (0, _num(r, "Place Kicking") * 2 + _num(r, "Kicking Power")),
    "short free kicks": lambda r: (0, _num(r, "Place Kicking") * 2 + _num(r, "Curl")),
    "left corners": lambda r: (0, _num(r, "Place Kicking") + _num(r, "Curl") + _num(r, "Lofted Pass")),
    "right corners": lambda r: (0, _num(r, "Place Kicking") + _num(r, "Curl") + _num(r, "Lofted Pass")),
}


def pick_roles(rows):
    """{role: the row that takes it} for a squad in order: from the first eleven, outfield players
    (a keeper only when there is no one else): the captain is the one with Captaincy, else the
    strongest and most experienced; the takers the best kickers for each set piece"""
    xi = [r for r in rows if _num(r, "order") < 11] or list(rows)
    out = [r for r in xi if r.get("Registered Position") != "GK"] or xi
    return {role: max(out, key=lambda r: (ROLE_KEYS[role](r), -_num(r, "order"))) for role in ROLES} if out else {}


def set_roles(db, tids=None, log=print):
    """gives every club of tids (None: every club and national team in db) whose squad carries no
    role flag at all a captain and set-piece takers (pick_roles); a club with any flag keeps its
    own. Returns {team id: {role: player id}}."""
    sq = Squads(db)
    if tids is None:
        tids = list(sq.by_club)
    assigns = sq.assigns
    done = {}
    for tid in sorted(tids):
        v = sq.by_club.get(tid) or []
        if not v or any(u32(assigns, o + E.A_PACK) >> ROLE_SHIFT for _ord, _p, _s, o in v):
            continue
        rows, at = [], {}
        for order, pid, shirt, o in v:
            if pid in sq.index:
                rows.append(sq.row(pid, shirt, order))
                at[pid] = o
        got = pick_roles(rows)
        for k, role in enumerate(ROLES):
            if role in got:
                o = at[int(got[role]["player"])]
                pack = u32(assigns, o + E.A_PACK) | 1 << (ROLE_SHIFT + k)
                assigns[o + E.A_PACK:o + E.A_PACK + 4] = pack.to_bytes(4, "little")
        done[tid] = {role: int(r["player"]) for role, r in got.items()}
    if done:
        open(os.path.join(db, "PlayerAssignment.bin"), "wb").write(pesdb.wesys_pack(bytes(assigns)))
        log("  a captain and set-piece takers for %d clubs that had none" % len(done))
    return done


def role_refs(changes, tids, ids):
    """{team id: {role: player id}} from the recipe's "roles" (see the top of this file), and the
    problems found: [text]. changes: the recipe's "players"; tids: {club key: team id} of the new
    clubs; ids: what apply returned ({club key: {"0": player id, "+0": ...}}). A role that is not
    one of ROLES, or a player the club does not have, is a problem and is left out."""
    out, bad = {}, []
    for club, c in sorted(changes.items()):
        want = c.get("roles") or {}
        if not want:
            continue
        tid = int(club) if str(club).isdigit() else tids.get(club)
        if tid is None:
            bad.append("roles of %s: no such club" % club)
            continue
        mine = ids.get(club) or {}
        got = {}
        for role, ref in sorted(want.items()):
            if role not in ROLES:
                bad.append("roles of %s: no role %r (%s)" % (club, role, ", ".join(ROLES)))
                continue
            ref = str(ref).strip()
            pid = mine.get(ref)
            if pid is None and ref.isdigit() and str(club).isdigit():
                pid = int(ref)                         # a club of the game keys its players by id
            if pid is None:
                bad.append("roles of %s: %s -- no player %s" % (club, role, ref))
                continue
            got[role] = int(pid)
        if got:
            out[tid] = got
    return out, bad


def recipe_roles(db, wanted, log=print):
    """writes the roles the recipe names: wanted {team id: {role: player id}}. Each club's own flags
    are cleared first, then every role it names goes to that player, the rest as pick_roles has them
    (so set_roles leaves the club alone afterwards). A player not in the club's squad is skipped with
    a word in the log. Returns {team id: {role: player id}} as written."""
    if not wanted:
        return {}
    sq = Squads(db)
    assigns = sq.assigns
    done = {}
    for tid in sorted(wanted):
        v = sq.by_club.get(tid) or []
        at = {pid: o for _ord, pid, _s, o in v}
        rows = [sq.row(pid, shirt, order) for order, pid, shirt, _o in v if pid in sq.index]
        if not rows:
            log("  roles of club %d: it has no squad, skipped" % tid)
            continue
        got = {role: int(r["player"]) for role, r in pick_roles(rows).items()}
        for role, pid in wanted[tid].items():
            if pid in at:
                got[role] = pid
            else:
                log("  roles of club %d: player %d (%s) is not in its squad, picked instead" % (tid, pid, role))
        for _ord, _pid, _s, o in v:
            pack = u32(assigns, o + E.A_PACK) & ~(((1 << len(ROLES)) - 1) << ROLE_SHIFT)
            assigns[o + E.A_PACK:o + E.A_PACK + 4] = pack.to_bytes(4, "little")
        for k, role in enumerate(ROLES):
            if role in got:
                o = at[got[role]]
                pack = u32(assigns, o + E.A_PACK) | 1 << (ROLE_SHIFT + k)
                assigns[o + E.A_PACK:o + E.A_PACK + 4] = pack.to_bytes(4, "little")
        done[tid] = got
    if done:
        open(os.path.join(db, "PlayerAssignment.bin"), "wb").write(pesdb.wesys_pack(bytes(assigns)))
        log("  the recipe's captain and set-piece takers for %d clubs" % len(done))
    return done


def short_squads(db, tids, least=MIN_SQUAD):
    """{team id: players} of the clubs in `tids` with fewer than `least` players in db's
    PlayerAssignment.bin -- a club with none crashes the game when it is picked, and Become
    a Legend does not start (B28: 65 clubs of a Modpack world the placeholder squads had not
    reached). sign_keepers leaves a club with no players alone, so this is the last word."""
    assigns = load(db, "PlayerAssignment.bin")
    count = collections.Counter(u32(assigns, i * A_REC + E.A_TID) for i in range(len(assigns) // A_REC))
    return {tid: count.get(tid, 0) for tid in tids if count.get(tid, 0) < least}


def line_up(db, base, ordered=(), log=print):
    """puts a best eleven at orders 0-10 of every team of db whose first eleven does not fit its
    formation: a goalkeeper outfield or an outfield player in goal, or a starter with no rating
    for his place. A squad sorted by position (goalkeepers first, then the centre backs: how the
    NewLife tables and placeholder squads come) started its second and third keepers at centre
    back. ordered: teams whose order the recipe sets -- only a goalkeeper out of place is
    mended there. Returns {team id: [problems]} of the teams it reordered."""
    sq = Squads(db)
    roles = club_lineups(db, base)
    assigns = sq.assigns
    fixed = {}
    for tid, v in sq.by_club.items():
        rows = []
        for order, pid, _shirt, o in v:
            if pid in sq.index:
                r = sq.row(pid)
                r["player"], r["order"] = str(o), str(order)
                rows.append(r)
        lu = roles.get(tid)
        bad = lineup_problems(rows, lu)
        if not bad or (tid in ordered and "gk" not in bad):
            continue
        for o, n in best_eleven(rows, lu).items():
            o = int(o)
            pack = u32(assigns, o + E.A_PACK) & ~E.ORDER_MASK | int(n) << E.ORDER_SHIFT
            assigns[o + E.A_PACK:o + E.A_PACK + 4] = pack.to_bytes(4, "little")
        fixed[tid] = bad
    if fixed:
        _check_orders(assigns)
        open(os.path.join(db, "PlayerAssignment.bin"), "wb").write(pesdb.wesys_pack(bytes(assigns)))
        log("  first eleven fitted to the formation for %d teams (%d had a goalkeeper out of place)"
            % (len(fixed), sum(1 for b in fixed.values() if "gk" in b)))
    return fixed


def merged(rows, edits):
    """the rows with a club's changes on top (a copy); edits keyed like rows' "player" """
    out = []
    for r in rows:
        r = dict(r)
        r.update(edits.get(r["player"], {}))
        out.append(r)
    return out


def check_player_asset(kind, value):
    if kind == "face":
        import lbfaces
        return lbfaces.check(value)
    problem = portrait_problem(value)
    return [problem] if problem else []


# 08.12.2026 (a club of the GigaPack renamed: plan() checked its 121,713 player edits again, 9.4 million
# playeredit.parse calls, ~2.5 s of the 4.9): the answer for one rating field and one value, kept --
# parse reads nothing but its two arguments and playeredit's constant tables. {(field, value): sentence
# or None}, for a value that is a str or an int (not a bool)
_FIELD_ERR = {}
_UNSEEN = object()


def _field_err(k, v):
    s = str(v).strip()
    if s == "":
        return None
    try:
        E.parse(k, s)
    except ValueError as e:
        return str(e)
    return None


def check_edit(ch, *, asset_check=check_player_asset):
    """problems with one player's changes, as sentences"""
    err = []
    for k, v in ch.items():
        t = type(v)
        if (t is str or t is int) and k in E.FIELDS:
            r = _FIELD_ERR.get((k, v), _UNSEEN)
            if r is _UNSEEN:
                if len(_FIELD_ERR) > 500000:
                    _FIELD_ERR.clear()
                r = _FIELD_ERR[(k, v)] = _field_err(k, v)
            if r:
                err.append(r)
            continue
        v = str(v).strip()
        if v == "":
            continue
        if k in E.FIELDS:
            try:
                E.parse(k, v)
            except ValueError as e:
                err.append(str(e))
        elif k == "name":
            if len(v.encode("utf-8")) > E.P_NAME_LEN - 1:
                err.append("name %r is longer than %d bytes" % (v, E.P_NAME_LEN - 1))
        elif k in ("shirt", "order"):
            lo, hi = (1, 99) if k == "shirt" else (0, 63)
            if not (v.isdigit() and lo <= int(v) <= hi):
                err.append("%s %r is not %d-%d" % (k, v, lo, hi))
        elif k in ("face", "portrait"):
            err += asset_check(k, v)
        elif k == "id":
            if not (v.isdigit() and 1 <= int(v) <= PID_MAX):
                err.append("player id %r is not 1-%d" % (v, PID_MAX))
        elif k in ("newlife_runtime", "newlife_native", "newlife_identity_name"):
            # Validated with the Format 2 recipe admission data before planning or Build.
            continue
        elif k in ("newlife_id", "birth_date"):        # who he is (IDENT): Build keeps his id by it
            if len(v) > 32:
                err.append("%s %r is too long" % (k, v))
        elif k == "keep_id":                           # the id the last Build gave an added player
            if not (v.isdigit() and 1 <= int(v) <= PID_MAX):
                err.append("player id %r is not 1-%d" % (v, PID_MAX))
        elif k != "like":
            err.append("unknown field %r" % k)
    return err


def check(recipe, *, asset_check=check_player_asset):
    """every problem in the recipe's player changes, as sentences (empty = fine)"""
    err = []
    names = {L["name"]: L for L in recipe.get("leagues", [])}
    for club, c in (recipe.get("players") or {}).items():
        if not club.isdigit():
            lg, _s, k = club.rpartition("/")
            if lg not in names or not k.isdigit() or int(k) >= names[lg].get("clubs", 0):
                err.append("players of %s: no such new club in the recipe" % club)
                continue
            if c.get("add"):
                err.append("players of %s: a new club cannot take extra players (change them instead)" % club)
            # a player who joins counts towards the eleven and seven on the bench
            if len(set(c.get("remove") or [])) - len(set(c.get("join") or [])) > SQUAD - MIN_SQUAD:
                err.append("players of %s: a new club keeps at least %d players" % (club, MIN_SQUAD))
        if str(c.get("coach_portrait") or "").strip():
            for bad in asset_check("portrait", c["coach_portrait"]):
                err.append("manager of %s: %s" % (club, bad))
        if c.get("stadium"):
            import lbstadiums
            bad = lbstadiums.problem(c["stadium"])
            if bad:
                err.append("home stadium of %s: %s" % (club, bad))
        for key, ch in (c.get("edits") or {}).items():
            err += ["players of %s, player %s: %s" % (club, key, e) for e in check_edit(ch, asset_check=asset_check)]
            if "id" in ch and (club.isdigit() or not key.isdigit()):
                err.append("players of %s, player %s: only a new player takes an id of your own" % (club, key))
        for ch in c.get("add") or []:
            err += ["players of %s, new player: %s" % (club, e) for e in check_edit(ch, asset_check=asset_check)]
        refs = [str(r) for r in c.get("join") or []]
        if len(set(refs)) != len(refs):
            err.append("players of %s: a player joins twice" % club)
        for ref in refs:
            src, n = split_ref(ref)
            if src is None:
                continue
            lg, _s, k = src.rpartition("/")
            if lg not in names or not k.isdigit() or int(k) >= names[lg].get("clubs", 0) or n is None or n >= SQUAD:
                err.append("players of %s: no player %s in the recipe" % (club, ref))
            elif src == club:
                err.append("players of %s: %s is already in this squad" % (club, ref))
    want = collections.Counter()
    for club, c in (recipe.get("players") or {}).items():
        for key, ch in (c.get("edits") or {}).items():
            if str(ch.get("id", "")).strip():
                want[str(ch["id"]).strip()] += 1
        for ch in c.get("add") or []:
            if str(ch.get("id", "")).strip():
                want[str(ch["id"]).strip()] += 1
    err += ["player id %s is given to %d new players" % (i, n) for i, n in sorted(want.items()) if n > 1]
    return err


def has_players(recipe):
    return any(c.get("edits") or c.get("add") or c.get("remove") or c.get("join") or c.get("coach_portrait")
               for c in (recipe.get("players") or {}).values())


def portrait_problem(path):
    """why a picture cannot be a manager's portrait, or None"""
    if not os.path.isfile(path):
        return "no file %s" % path
    if not path.lower().endswith(PICTURES):
        return "%s is not a picture (%s)" % (os.path.basename(path), " ".join(PICTURES))
    return None


def swap_key(league, at):
    """the key of the new club that takes the place of the club of the game at place `at` of
    league (game_clubs "swap" with a name): it has a squad like a new club, by place"""
    return "%s/swap%d" % (league, int(at))


def swap_clubs(pl):
    """{swap_key: team id} of the new clubs Build made to take a moved club of the game's place
    (game_clubs "swap" with a name; Build writes the id into swap_id)"""
    out = {}
    for p in (pl.get("leagues") or []) + (pl.get("others") or []):
        for at, g in (p.get("game_clubs") or {}).items():
            if isinstance(g, dict) and isinstance(g.get("swap"), dict) and isinstance(g.get("swap_id"), int):
                out[swap_key(p["name"], at)] = g["swap_id"]
    return out


def coach_portraits(pl, root, log=print):
    r"""the recipe's manager portraits, into the world folder root: each club's "coach_portrait"
    becomes common\render\symbol\coach\coach_<the id of its manager>.png, 256 pixels square
    (a picture that is not square is centred on a clear background).  Needs the world's Team.bin."""
    from PIL import Image
    import mkworld as W
    tids = {}
    for p in pl["leagues"]:
        for k, tid in enumerate(p.get("teams") or []):
            tids[new_key(p["name"], k)] = tid
    want = {(int(club) if club.isdigit() else tids.get(club)): c["coach_portrait"]
            for club, c in (pl.get("players") or {}).items() if str(c.get("coach_portrait") or "").strip()}
    want.pop(None, None)
    if not want:
        return 0
    raw = load(os.path.join(root, "common", "etc", "pesdb"), "Team.bin")
    coach = {u32(raw, o + W.T_ID): u32(raw, o + T_COACH) for o in range(0, len(raw) - W.T_REC + 1, W.T_REC)}
    out = os.path.join(root, "common", "render", "symbol", "coach")
    os.makedirs(out, exist_ok=True)
    done = 0
    for tid, path in sorted(want.items()):
        bad = portrait_problem(path)
        if bad or tid not in coach:
            log("  manager portrait of club %d: %s, skipped" % (tid, bad or "no such club"))
            continue
        try:
            im = Image.open(path).convert("RGBA")
        except (OSError, ValueError) as e:
            log("  manager portrait of club %d: %s, skipped" % (tid, e))
            continue
        im.thumbnail((PORTRAIT, PORTRAIT), Image.LANCZOS)
        sq = Image.new("RGBA", (PORTRAIT, PORTRAIT), (0, 0, 0, 0))
        sq.paste(im, ((PORTRAIT - im.width) // 2, (PORTRAIT - im.height) // 2))
        sq.save(os.path.join(out, "coach_%d.png" % coach[tid]))
        done += 1
    log("  %d manager portraits" % done)
    return done


def _media(faces, portraits, pid, ch):
    """a changed player's face folder and portrait picture, into the lists build() installs"""
    if faces is not None and str(ch.get("face", "")).strip():
        faces.append((pid, ch["face"]))
    if portraits is not None and str(ch.get("portrait", "")).strip():
        portraits.append((pid, ch["portrait"]))


def player_portraits(portraits, root, log=print):
    r"""each (player id, picture) as the player's portrait, common\render\symbol\player\<id>.dds:
    PLAYER_PORTRAIT pixels square, DXT5, the picture centred on a clear background -- the form of
    the game's own portraits and of the regen faces' (the game showed those in the Team Sheet, 30.09.). It goes after
    the faces, so it wins over a face folder's own portrait.dds."""
    from PIL import Image
    if not portraits:
        return 0
    out = os.path.join(root, "common", "render", "symbol", "player")
    os.makedirs(out, exist_ok=True)
    done = 0
    for pid, path in portraits:
        bad = portrait_problem(path)
        try:
            if bad:
                raise ValueError(bad)
            im = Image.open(path).convert("RGBA")
        except (OSError, ValueError) as e:
            log("  portrait of player %d: %s, skipped" % (pid, e))
            continue
        im.thumbnail((PLAYER_PORTRAIT, PLAYER_PORTRAIT), Image.LANCZOS)
        sq = Image.new("RGBA", (PLAYER_PORTRAIT, PLAYER_PORTRAIT), (0, 0, 0, 0))
        sq.paste(im, ((PLAYER_PORTRAIT - im.width) // 2, (PLAYER_PORTRAIT - im.height) // 2))
        sq.save(os.path.join(out, "%d.dds" % pid), pixel_format="DXT5")
        done += 1
    log("  %d player portraits" % done)
    return done


def shipped_ids(shipped):
    """the player ids of a Player.bin's bytes (the game's own: lbplayers' `shipped`)"""
    return {u32(shipped, i * P_REC + P_ID) for i in range(len(shipped) // P_REC)}


def _runs(ids):
    """sorted ids as "a-b" / "a" words"""
    out, ids = [], sorted(ids)
    i = 0
    while i < len(ids):
        j = i
        while j + 1 < len(ids) and ids[j + 1] == ids[j] + 1:
            j += 1
        out.append("%d-%d" % (ids[i], ids[j]) if j > i else "%d" % ids[i])
        i = j + 1
    return out


def new_face_lines(base, db, faces=(), portraits=(), per=64, pool=None, log=print):
    """the world file's "newfaces" lines: the world's own players (ids above the game's, in db's
    Player.bin) get a face of the regen face pack by nationality (fl26regen, GitHub #52). A player
    with his own face folder is left out; one with only his own portrait goes in "newfaces3d"
    lines (the 3D face, his picture kept). With `pool` (the bytes of fl26regen_faces.bin, or a
    function giving them), a "newfaces3d" player also gets "poolface <id>:<k>": the face of the
    pool most like his portrait, skin band and hair colour (faceguess.py, mato 05.12.2026)."""
    if not os.path.exists(os.path.join(db, "Player.bin")):
        return face_app_lines(faces, per)
    shipped, players = load(base, "Player.bin"), load(db, "Player.bin")
    game = shipped_ids(shipped)
    own = {u32(players, i * P_REC + P_ID) for i in range(len(players) // P_REC)}
    own -= game                                        # above the game's top, or in a gap below it
    own -= {pid for pid, _f in faces}
    keep = own & {pid for pid, _p in portraits}
    lines = []
    for word, ids in (("newfaces", own - keep), ("newfaces3d", keep)):
        runs = _runs(ids)
        lines += ["%s %s" % (word, " ".join(runs[k:k + per])) for k in range(0, len(runs), per)]
    if pool is not None and keep:
        import faceguess
        data = pool() if callable(pool) else pool
        if data:
            last = dict(portraits)                     # the picture player_portraits put in, the last one
            lines += faceguess.pool_lines(faceguess.pool_faces(
                [(pid, last[pid]) for pid in keep], faceguess.nationalities(players), data, log), per)
    return lines + face_app_lines(faces, per)


def face_app_lines(faces, per=64):
    """the world file's "faceapp <id>:<face id>" lines: a player given a face made for another
    player takes that player's appearance too (fl26regen), so the body and its skin colour go
    with the head (GitHub #102)"""
    import lbfaces
    pairs = []
    for pid, folder in faces:
        try:
            face = lbfaces.find(folder)
            old = lbfaces.old_id(face) if face else ""
        except (OSError, lbfaces.Error):
            continue
        if old.isdigit() and int(old) != pid:
            pairs.append("%d:%d" % (pid, int(old)))
    return ["faceapp " + " ".join(pairs[k:k + per]) for k in range(0, len(pairs), per)]


def name_fillers(players, ids, nation_region=None, log=print):
    """give every filler player in `ids` a real-looking name that fits his nationality, unique
    in the whole Player.bin.

    A filler is recognised by his player id, not by "FL P00001": the Build collected those ids
    from the squads mkplayers.py cloned, so a world whose fillers still carry the old numbered
    name is renamed too, while a player the recipe named is not in `ids` and is never touched.
    A filler that already has a name (an earlier Build of this code, or a name typed into the
    database) keeps it unless it collides with somebody else's.

    nation_region is {Country.bin id: region} (fillernames.country_regions); a nationality it
    does not know gets the world pool. The name is a function of the id and the region
    (fillernames.candidates), so the same id gets the same name on every Build and an Update
    renames nothing that was already fine. On a collision -- with the game's players, real
    players of the world, or another filler -- only the filler moves, first along his region's
    probe order and then the world pool; a real player is never renamed. Returns the players
    table (a bytearray) and, for the log, how many names were given and moved.
    """
    import fillernames
    if not isinstance(players, bytearray):
        players = bytearray(players)
    nation_region = nation_region or {}
    index = {u32(players, o + P_ID): o for o in range(0, len(players) - P_REC + 1, P_REC)}
    want = [pid for pid in sorted({int(i) for i in ids}) if pid in index]
    filler = set(want)
    used = set()                                       # folded names of every real player
    for pid, o in index.items():
        if pid in filler:
            continue
        k = fillernames.key(E.cstr(players[o + E.P_NAME:o + E.P_NAME + E.P_NAME_LEN]))
        if k:
            used.add(k)
    given = moved = 0
    for pid in want:
        o = index[pid]
        old = E.cstr(players[o + E.P_NAME:o + E.P_NAME + E.P_NAME_LEN])
        if not fillernames.is_placeholder(old):
            k = fillernames.key(old)
            if k and k not in used:
                used.add(k)                            # already fine: leave it alone
                continue
            if k:
                moved += 1                             # it collides: move the filler
        region = nation_region.get(E.getf(players[o:o + P_REC], "Nationality"), "world")
        name, first = None, True
        for cand in fillernames.candidates(pid, region):
            k = fillernames.key(cand)
            if k and k not in used:
                name = cand
                break
            if first and fillernames.is_placeholder(old):
                moved += 1                             # its own first choice is somebody else's
            first = False
        if name is None:
            # the pools are millions, so this cannot happen; a Build never stops over a name
            tag = int(pid)
            name = "Player %d" % tag
            while fillernames.key(name) in used:
                tag += 1
                name = "Player %d" % tag
        used.add(fillernames.key(name))
        players[o + E.P_NAME:o + E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(name)
        given += 1
    log("filler names: %d given, %d moved on a clash, 0 duplicates" % (given, moved))
    return players


IDENT = ("newlife_id", "birth_date")    # who a player of a NewLife squad is (players.csv of the
                                        # release): Build keeps his id by them, not by his place


def fields_set(ch):
    """how many fields a player's change sets: IDENT only says who he is"""
    return len([k for k in ch if k not in IDENT])


def _who(name, nl, born):
    """(NewLife id, name as letters, birth date, name as written) of a player, "" where unknown"""
    return (str(nl or "").strip(), _letters(str(name or "")), str(born or "").strip(), str(name or "").strip())


def _same_one(a, b):
    """two players' (_who) are not told apart: no NewLife id and no birth date that differ"""
    return not (a[0] and b[0] and a[0] != b[0]) and not (a[2] and b[2] and a[2] != b[2])


def _pair(old, new, how):
    """pairs a club's players of the last Build with its players now, by who they are: old
    {key: _who}, new {key: _who}; matched keys leave both dicts. Returns {new key: old key};
    how (a Counter) counts the pairs by what found them"""
    out = {}

    def by(field, need):
        o, n = collections.defaultdict(list), collections.defaultdict(list)
        for k, w in old.items():
            if need(w):
                o[field(w)].append(k)
        for k, w in new.items():
            if need(w):
                n[field(w)].append(k)
        return o, n

    stages = (("newlife id", lambda w: w[0], lambda w: w[0]),
              ("name and birth date", lambda w: (w[1], w[2]), lambda w: w[1] and w[2]),
              # the name as written before the name without accents: "Baher El Mohamady" and
              # "Baher Elmohamady", two players of one club in the Modpack, are one in letters
              ("name", lambda w: w[3], lambda w: w[3]),
              ("name", lambda w: w[1], lambda w: w[1]))
    for label, field, need in stages:
        o, n = by(field, need)
        for f, oks in o.items():
            nks = n.get(f) or []
            # one player of that name (id ...) on each side: a name twice in the club says
            # nothing about which is which, the place decides below
            if len(oks) == 1 and len(nks) == 1 and _same_one(old[oks[0]], new[nks[0]]):
                out[nks[0]] = oks[0]
                del old[oks[0]], new[nks[0]]
                how[label] += 1
    for k in [k for k in new if k in old]:             # the place, for whoever is still left
        a, b = old[k], new[k]
        named = a[1] or b[1]
        if (a[1] == b[1] or (not a[1] and k.startswith("+"))) and _same_one(a, b) and (named or not (a[0] or b[0])):
            # the same name (or none: a placeholder of a new club); an added player the last
            # Build named nothing is taken to be the same one, as before
            out[k] = k
            del old[k], new[k]
            how["place"] += 1
    return out


SIMILAR = 0.85     # (before 18.11.2026: a name this like the one before, difflib, was a respelling)


def _respelling(a, b):
    """two names as letters (_letters) that are one name spelt two ways: the same letters (marks only:
    Marić / Maric), two letters next to each other the other way round, or one letter more (Jon /
    John Smith, Mohamed / Mohammed) -- never one letter for another. review 18.11.2026: a share of like letters (SIMILAR) held Petrović and
    Petković, Marko and Mario Marić, Ivanović and Jovanović -- other players -- to be one"""
    if a == b:
        return True
    if len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        return len(d) == 2 and d[1] == d[0] + 1 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]]
    if abs(len(a) - len(b)) != 1:
        return False
    s, l = (a, b) if len(a) < len(b) else (b, a)
    i = next((k for k in range(len(s)) if s[k] != l[k]), len(s))
    return len(s) >= 4 and s[i:] == l[i + 1:]


def _weak_dates(*sides):
    """{(club, date)} of the birth dates that say nothing about who a player is: the 1st of January (a
    year the source knew, no day) and a date two players of one club have on one side. sides:
    {(club, key): _who}, every player of the last Build and of this one"""
    weak, seen = set(), set()
    for side in sides:
        count = collections.Counter((club, w[2]) for (club, _k), w in side.items() if w[2])
        weak |= {cd for cd, n in count.items() if n > 1}
        seen |= set(count)
    for (club, d) in seen:
        if re.search(r"(^|\D)0?1[-./]0?1([-./]|$)|-01-01$", d):
            weak.add((club, d))
    return weak


def _named_places(left_old, left_new, how, same=None, weak=None, merged=None):
    """17.11.2026 (the GigaPack's id ledger): what is left once every player was looked for by who he
    is, at his club and at the others ({(club, key): _who} both, matched ones leave them). A place
    the last Build had as a placeholder (no name, no NewLife id) that the recipe names now keeps the
    place's id -- 91 squad places named since GigaPack beta 3 would have taken new ids, and the
    careers of beta 3 lost those players. So does a player renamed where he stands whose birth date
    says he is the same one (a date of _weak_dates says nothing), or whose name is a respelling of
    the one before (_respelling) when no birth date tells them apart (the same date, also a weak one, or none). Returns [((club,
    key) now, (club, key) then)]. After the other clubs were looked at: a player who came from
    another club to a placeholder's place keeps his own id.
    same: the club keys whose team id is the one the last Build's key had (leaguebuilder.follow_tids);
    a place of any other club is not the same place (review 17.11.: a club taken out moved the next
    one onto its key, and its named players took the gone club's ids). None: every club.
    weak: _weak_dates of every player (of left_old and left_new when not given). merged: a list that
    gets (name then, name now) of every pair taken as one player by a respelling (_respelling)"""
    out = []
    weak = _weak_dates(left_old, left_new) if weak is None else weak
    for ck in [ck for ck in left_new if ck in left_old]:
        if same is not None and ck[0] not in same:
            continue
        a, b = left_old[ck], left_new[ck]
        if not b[1] or not _same_one(a, b):
            continue
        strong = a[2] and a[2] == b[2] and (ck[0], a[2]) not in weak
        # review 3, 18.11.2026: a respelling with the same weak date on both sides (1 January, a date
        # two of the club share -- common in the GigaPack's African and Asian leagues) is the same
        # player too; two different dates never get here (_same_one)
        respelt = a[1] and not (a[0] or b[0]) and _respelling(a[1], b[1])
        if respelt and not strong and a[1] != b[1] and merged is not None:
            merged.append((a[3], b[3]))
        if (not a[1] and not a[0]) or strong or respelt:
            out.append((ck, ck))
            del left_old[ck], left_new[ck]
            how["placeholder named, or renamed with his birth date or a respelling, in his place"] += 1
    return out


def _keep_ids(prev, prev_names, changes, first, players, assigns, index, game_top, prev_people=None,
              retired=None, log=None, shipped=None, same_clubs=None):
    """the ids the last Build gave the world's own players stay theirs (GitHub #126): a face linked
    to a new player by his id -- in the game's Edit mode or a face pack -- was lost when a change
    elsewhere handed the ids out in another order. prev: {club: {player key: id}} of the last
    Build, prev_names {club: {player key: name}}, prev_people {club: {player key: {"nl": NewLife
    id, "born": birth date}}}. A new club's squad (first) is renumbered here, in place; returns
    {(club, "+n"): id} for the players added with "add", taken when they are made.

    0.2.4: a player is found by who he is before his place -- his NewLife id, else his name and
    birth date, else his name when nobody else at the club has it -- and only the players left
    over by the place. A squad of NewLife 1.5b4 lost a doubled player (B52), everybody after him
    moved up one place, and the ids went with the places to other people: 1396 players of the
    Modpack r7 took another id, and 1826 ids of r6 were somebody else's (15.10.2026). An old
    career showed them as the wrong people.

    retired, a set: ids of players no longer in the world (the ids file keeps them). The ids of
    the last Build's players who are gone now go in; none of them is given to anyone else, as
    long as an id below PID_MAX is free -- when none is, one is, and the log says so.

    shipped, a set: the game's own player ids. Given, an id in a gap below game_top is the world's
    too (FreeIds hands those out once the ids above game_top are gone), and is kept as one above."""
    log = log or (lambda *_a: None)
    if retired is None:
        retired = set()
    if not isinstance(prev, dict) or not prev:
        return {}
    if not isinstance(prev_names, dict):
        prev_names = {}
    if not isinstance(prev_people, dict):
        prev_people = {}
    taken = set()                                      # ids a change sets itself: never handed out
    for c in changes.values():
        for ch in list((c.get("edits") or {}).values()) + list(c.get("add") or []):
            if str(ch.get("id", "")).strip().isdigit():
                taken.add(int(ch["id"]))

    def valid(want):
        try:
            want = int(want)
        except (TypeError, ValueError):
            return None
        if game_top < want <= PID_MAX:
            return want
        return want if shipped is not None and 0 < want < game_top and want not in shipped else None

    # who each player was at the last Build, and who each is now
    old_of, new_of, ids_of = {}, {}, {}
    for club, keys in prev.items():
        if not isinstance(keys, dict):
            continue
        names = prev_names.get(club)
        names = names if isinstance(names, dict) else {}
        people = prev_people.get(club)
        people = people if isinstance(people, dict) else {}
        o = {}
        for key, want in keys.items():
            want = valid(want)
            if want is None or want in taken:
                continue
            p = people.get(key)
            p = p if isinstance(p, dict) else {}
            o[key] = _who(names.get(key), p.get("nl"), p.get("born"))
            ids_of[(club, key)] = want
        old_of[club] = o
    held = []                                          # (club, "+k", id): added players kept by keep_id
    # 09.12.2026 (the profile of the GigaPack's Build, 1068 s): the "+" ids of each club are found
    # once here; a pass over every id of the world for every club took 43 s
    own_of = collections.defaultdict(dict)
    for (cl, key), want in ids_of.items():
        if key.startswith("+"):
            own_of[cl][want] = key
    for club, c in changes.items():
        n = {}
        gone = set(c.get("remove") or [])
        if club in first:
            for k in range(len(first[club])):
                key = str(k)
                ch = (c.get("edits") or {}).get(key) or {}
                if key in gone or str(ch.get("id", "")).strip():
                    continue
                n[key] = _who(ch.get("name"), ch.get("newlife_id"), ch.get("birth_date"))
        # PR #175 review (30.11.2026): an added player is "+<place>" in the ids file, and taking out a
        # copy before him moved him up one place, onto the id of the copy before him. Mod Studio
        # writes "keep_id" (the id the last Build gave him) on the copies that move: he keeps it
        # wherever he stands, as long as the last Build gave it to an added player of this club
        own = own_of.get(club, {})
        for k, ch in enumerate(c.get("add") or []):
            if not str(ch.get("id", "")).strip():
                keep = str(ch.get("keep_id", "")).strip()
                was = own.get(int(keep)) if keep.isdigit() else None
                if was is not None and was in old_of.get(club, {}):
                    held.append((club, "+%d" % k, ids_of[(club, was)]))
                    del old_of[club][was]
                    continue
                n["+%d" % k] = _who(ch.get("name"), ch.get("newlife_id"), ch.get("birth_date"))
        new_of[club] = n
    for club in first:                                 # a new club the recipe changes nothing of
        if club not in new_of:
            new_of[club] = {str(k): _who("", "", "") for k in range(len(first[club]))}

    how = collections.Counter()
    weak = _weak_dates({(c, k): w for c, o in old_of.items() for k, w in o.items()},
                       {(c, k): w for c, n in new_of.items() for k, w in n.items()})
    pairs = list(held)                                 # (club now, key now, the id he keeps)
    if held:
        how["keep_id, an added player who moved up"] += len(held)
    for club, o in old_of.items():
        if club in new_of:
            for nk, ok_ in _pair(o, new_of[club], how).items():
                pairs.append((club, nk, ids_of[(club, ok_)]))
    # a player who went to another club of the world: by his NewLife id, or his name and birth
    # date, both the only ones in the world
    left_old = {(club, k): w for club, o in old_of.items() for k, w in o.items()}
    left_new = {(club, k): w for club, n in new_of.items() for k, w in n.items()}
    for label, field, need in (("newlife id, at another club", lambda w: w[0], lambda w: w[0]),
                               ("name and birth date, at another club", lambda w: (w[1], w[2]),
                                lambda w: w[1] and w[2])):
        o, n = collections.defaultdict(list), collections.defaultdict(list)
        for k, w in left_old.items():
            if need(w):
                o[field(w)].append(k)
        for k, w in left_new.items():
            if need(w):
                n[field(w)].append(k)
        for f, oks in o.items():
            nks = n.get(f) or []
            if len(oks) == 1 and len(nks) == 1 and _same_one(left_old[oks[0]], left_new[nks[0]]):
                pairs.append((nks[0][0], nks[0][1], ids_of[oks[0]]))
                del left_old[oks[0]], left_new[nks[0]]
                how[label] += 1
    merged = []
    for (club, key), was in _named_places(left_old, left_new, how, same_clubs, weak, merged):
        pairs.append((club, key, ids_of[was]))
    if log and merged:                    # review 18.11.2026: which names were taken as one player
        log("  ids: %d players kept their id under a name spelt another way: %s%s" % (
            len(merged), "; ".join("%s -> %s" % m for m in merged[:20]), " ..." if len(merged) > 20 else ""))

    # pin: {player id now: the id he takes}. A player is pinned once: one team id under two club
    # keys (a NewLife club listed twice) lists the same players twice, and a second pin of a
    # player already moved stopped Build with a KeyError (Discord, maur0, 0.2.3)
    pin, later, wanted = {}, {}, set()
    for club, key, want in pairs:
        if want in wanted:
            continue
        if key.startswith("+"):
            later[(club, key)] = want
        else:
            pid = first[club][int(key)]
            if pid not in index or pid in pin:         # not in Player.bin, or pinned already
                continue
            pin[pid] = want
        wanted.add(want)
    # the ids of the players who are gone: nobody else gets them
    gone = {want for want in ids_of.values() if want not in wanted}
    retired |= gone
    retired -= wanted | taken
    if prev:
        kept = sum(how.values())
        log("  player ids: %d players keep the id of the last Build (%s); %d ids of players no longer "
            "in the world are not given to anyone else" % (
                kept, ", ".join("%d by %s" % (n, k) for k, n in how.most_common()) or "none", len(retired)))
    # every player in the way moves: those pinned to their ids, whoever holds an id someone is
    # pinned to, and whoever holds the id of a player who is gone, to a free id
    moving = set(pin) | {pid for pid in wanted if pid in index} | {pid for pid in retired if pid in index}
    if not moving:
        return later
    # the first free ids above the game's own, not max + 1: a player moved out of the way and
    # not pinned himself keeps this id, and the engine packs a player id into 18 bits (PID_MAX);
    # max + 1 left 500 players of the Modpack world at 279513..289512 (14.10.2026).
    # B282 (juanjose 29.10., 1174 new clubs): every mover took a spare id on the way and kept the
    # id he left taken too, so a world's second Build ran out of ids below PID_MAX that its first
    # had room for. The ids the movers leave are free again (not a gone player's: retired), and
    # each goes straight to the id he ends on, through a stand-in past PID_MAX that never stays.
    busy = (set(index) - moving) | wanted | taken
    free = FreeIds(game_top, busy, retired, log, shipped)
    final = dict(pin)
    for pid in sorted(moving - set(pin)):
        final[pid] = free.take()
    moved = {}                                         # player id before -> after
    # 0.2.4: where each player's assignments are, found once -- _renumber looked through every
    # assignment for every player it moved, and a rebuilt Modpack moves thousands (the Modpack's
    # Build in the exe took about 20 minutes, 15.10.)
    where = collections.defaultdict(list)
    for i in range(len(assigns) // A_REC):
        where[u32(assigns, i * A_REC + E.A_PID)].append(i * A_REC)
    stand_in = {}
    for n, pid in enumerate(sorted(moving)):
        stand_in[pid] = STAND_IN + n
        _renumber(players, assigns, index, pid, stand_in[pid], where)
    for pid in sorted(moving):
        _renumber(players, assigns, index, stand_in[pid], final[pid], where)
        moved[pid] = final[pid]
    # a player moved out of the way who is not pinned and gets dropped later frees his id again
    for club in first:                                 # every copy of a player follows him
        first[club] = [moved.get(pid, pid) for pid in first[club]]
    return later


class FreeIds:
    """the world's free player ids, lowest first above the game's own: not one in `busy` (it
    grows with every id handed out) nor one in `retired` (the ids of players no longer in the
    world). shipped (a set of the game's own ids) given, the gaps between them below the game's
    top come next, lowest first, once the ids above it are gone: FL27's players run to 186534,
    which leaves 75,609 ids above the top and 160,139 in the gaps (the limits branch: 120,000 new
    players). A world that fits above the top gets the ids it got before.
    Only when no other id below PID_MAX is left is a retired id given again, with a
    NOTE in the log: a career started on an earlier Build shows that player as somebody else."""

    def __init__(self, game_top, busy, retired, log=None, shipped=None):
        self.next, self.busy, self.retired = game_top + 1, busy, retired
        self.shipped = shipped
        self.hole_top = min(max(shipped), PID_MAX + 1) if shipped else 0
        self.hole = 1
        self.log = log or (lambda *_a: None)
        self.reused = []
        self._left, self._size = None, -1  # the retired ids, sorted once (take: a sort per id was
                                          # seconds for every thousand ids with a GigaPack's retired)

    def _hole(self):
        """the lowest free id in a gap below the game's own top, or None"""
        while self.hole < self.hole_top and (self.hole in self.shipped or self.hole in self.busy
                                             or self.hole in self.retired):
            self.hole += 1
        if self.hole >= self.hole_top:
            return None
        pid = self.hole
        self.hole += 1
        return pid

    def take(self):
        while self.next in self.busy or self.next in self.retired:
            self.next += 1
        hole = self._hole() if self.next > PID_MAX and self.shipped else None
        if self.next <= PID_MAX:
            pid = self.next
            self.next += 1
        elif hole is not None:
            pid = hole
        else:
            if self._left is None or self._size != len(self.retired):    # ids retired since: again
                self._left = sorted(self.retired, reverse=True)
            while self._left and (self._left[-1] in self.busy or self._left[-1] not in self.retired):
                self._left.pop()
            if not self._left:
                raise Error("no free player id left below %d (the game packs a player id into 18 bits)"
                            % (PID_MAX + 1) + FULL)
            pid = self._left.pop()
            self.retired.discard(pid)
            self._size = len(self.retired)
            self.reused.append(pid)
            self.log("  NOTE: no free player id left below %d: id %d, of a player no longer in the world, "
                     "is given to another player -- a career started before this Build shows him as "
                     "that player" % (PID_MAX + 1, pid))
        self.busy.add(pid)
        return pid


def _renumber(players, assigns, index, old, pid, where=None):
    """player `old` takes id `pid`, in Player.bin and every assignment of his; where:
    {player id: offsets of his assignments}, kept up to date (None: look through them all)"""
    o = index.pop(old)
    players[o + P_ID:o + P_ID + 4] = pid.to_bytes(4, "little")
    index[pid] = o
    if where is None:
        offs = [i * A_REC for i in range(len(assigns) // A_REC) if u32(assigns, i * A_REC + E.A_PID) == old]
    else:
        offs = where.pop(old, [])
        where[pid] = where.get(pid, []) + offs
    for ao in offs:
        assigns[ao + E.A_PID:ao + E.A_PID + 4] = pid.to_bytes(4, "little")


def apply(pl, base, db, cap, log=print, faces=None, lineups=None, ids=None, portraits=None,
          prev=None, prev_names=None, formations=None, picked=None, prev_people=None, retired=None,
          same_clubs=None, took=None, nation_region=None, fillers=None):
    r"""write the recipe's player changes into the world's tables in db (the world's
    common\etc\pesdb; Player.bin and PlayerAssignment.bin come from base when the world has
    none of its own yet).  pl is the plan: its leagues carry the team ids they were given.
    faces, a list, gets (player id, face folder) for every change with a "face", portraits
    (player id, picture) for every one with a "portrait". lineups:
    {new club id: the role of each place 0-10} for the clubs with a formation of their own.
    formations (leaguebuilder.formations): a new club without one gets the one its squad fits
    (pick_formation) and its best eleven for it; picked, a dict, gets {club id: that entry}.
    ids, a dict, gets {club: {player key: player id}} the way Mod Studio's Players page keys them:
    a new club's players by their place in its squad ("0", "1" ...), and a player added to any
    club as "+0", "+1" ... in the order of its "add" list. prev, prev_names, prev_people: the
    last Build's ids file (_keep_ids); retired, a set: the ids of players no longer in the world,
    in and out -- none is handed out while another id is free, and the ids of the last Build's
    players who are gone now go in. nation_region: {Country.bin id: region} for the filler
    names (fillernames), read from Country.bin when not given; fillers, a set, gets the ids of
    the players name_fillers named, for the Build's fl26playerids.json."""
    changes = pl.get("players") or {}
    if retired is None:
        retired = set()
    tids = {}
    for p in pl["leagues"]:
        game = {int(k) for k in (p.get("game_clubs") or {})}
        for k, tid in enumerate(p.get("teams") or []):
            if k not in game:                          # a club of the game goes by its team id
                tids[new_key(p["name"], k)] = tid
    # toro_04 (04.12.2026): the new club that takes a moved club of the game's place is in no
    # league's teams, so its placeholder squad kept mkplayers' "FL P00001" names and the level of
    # the squad it was copied from; it goes by its swap_key like any new club now
    tids.update(swap_clubs(pl))
    if not has_players(pl) and not tids:
        return 0
    src = db if os.path.exists(os.path.join(db, "Player.bin")) else base
    players, assigns = load(src, "Player.bin"), load(src, "PlayerAssignment.bin")
    index = {u32(players, i * P_REC + P_ID): i * P_REC for i in range(len(players) // P_REC)}
    shipped = load(base, "Player.bin")
    game = shipped_ids(shipped)                        # the game's own ids: a gap between them is free
    game_top = max(game)
    shipped_n = len(shipped)                           # records past these are the world's own
    # 24.11.2026 (rc5153 step 8, mato): FL27 1.2 added 608 players of its own, 207 of them on ids
    # GigaPack 1.0 (built on 1.1, in what were gaps then) gives its own players. Its id ledger
    # pins those ids, valid() refused them as the game's, the 207 got new ids and Build asked to
    # retire the old ones -- which would show a 1.0 career someone else. took: the ids the pinned
    # ledger gives the world's own players. A player the game now ships on one of them is left out
    # of this world, as he is out of the world installed from the 1.0 zip; nobody's id changes
    # (mato: a game player moved to another id would lose his face in a face pack).
    took = {int(x) for x in took or () if str(x).isdigit()} & game & set(index)
    if took:
        out_tids = collections.Counter()
        keep = bytearray()
        for i in range(len(assigns) // A_REC):
            o = i * A_REC
            if u32(assigns, o + E.A_PID) in took:
                out_tids[u32(assigns, o + E.A_TID)] += 1
            else:
                keep += assigns[o:o + A_REC]
        assigns = keep
        players = bytearray(b"".join(players[o:o + P_REC] for o in range(0, len(players), P_REC)
                                     if u32(players, o + P_ID) not in took))
        index = {u32(players, i * P_REC + P_ID): i * P_REC for i in range(len(players) // P_REC)}
        shipped_n -= len(took) * P_REC                 # they were in the game's part, in id order
        game -= took
        log("  NOTE: players: %d players the game added in an update are on ids the id ledger gives "
            "the world's own players -- they are left out of this world (as they are out of the "
            "world that version was), so every id stays whose it was (%s%s)"
            % (len(took), ", ".join(str(p) for p in sorted(took)[:8]), " ..." if len(took) > 8 else ""))
    else:
        out_tids = {}

    # mato 09.11.: squad_of looked at every assignment for each club -- 4433 clubs of
    # _FL26Megapack times ~160000 records, minutes per pass, and Build makes several passes. The
    # records of each club are indexed now, the index made again whenever the club column of
    # PlayerAssignment.bin is not the one it was made from (a player moved, a record added); placed
    # keeps it up to date where Build itself moves or adds one, as it does for most clubs
    by_tid = [None, None]

    def placed(ao, tid):
        """assignment ao (just written or added) is club tid's now"""
        if by_tid[0] is None:
            return
        col, at = by_tid
        i, now = ao // A_REC, tid.to_bytes(4, "little")
        if i == len(col) // 4:
            col += now
        elif i < len(col) // 4:
            at[int.from_bytes(col[i * 4:i * 4 + 4], "little")].remove(ao)
            col[i * 4:i * 4 + 4] = now
        else:
            by_tid[0] = None
            return
        at[tid].append(ao)

    def squad_of(tid):
        n = len(assigns) // A_REC
        with memoryview(assigns) as m, m[:n * A_REC] as whole, whole.cast("I") as words:
            col = words[E.A_TID // 4::A_REC // 4].tobytes()
        if by_tid[0] != col:
            at = collections.defaultdict(list)
            for i, t in enumerate(int.from_bytes(col[k:k + 4], "little") for k in range(0, len(col), 4)):
                at[t].append(i * A_REC)
            by_tid[:] = [bytearray(col), at]
        return sorted(((u32(assigns, o + E.A_PACK) & E.ORDER_MASK) >> E.ORDER_SHIFT, u32(assigns, o + E.A_PID), o)
                      for o in by_tid[1].get(tid, ()))

    # B331 (snellejelle_2 05.11.2026): each player's place in his club before the recipe, by (club,
    # player id): a squad whose orders clash closes up by it
    before = collections.defaultdict(list)
    for i in range(len(assigns) // A_REC):
        o = i * A_REC
        before[u32(assigns, o + E.A_TID)].append(((u32(assigns, o + E.A_PACK) & E.ORDER_MASK) >> E.ORDER_SHIFT,
                                                   u32(assigns, o + E.A_PID)))
    place_before = {(tid, pid): n for tid, v in before.items() for n, (_o, pid) in enumerate(sorted(v))}
    del before

    # a new club's squad as mkplayers left it: place n in it is the recipe's key "n"
    first = {key: [pid for _o, pid, _a in squad_of(tid)] for key, tid in tids.items()}
    added_ids = {}                                     # club -> [id of each "add" entry]
    reserved = _keep_ids(prev, prev_names, changes, first, players, assigns, index, game_top,
                         prev_people=prev_people, retired=retired, log=log, shipped=game,
                         same_clubs=same_clubs)
    # every clone mkplayers made is a filler until the recipe names him; name_fillers runs on
    # this set at the end, so a filler is known by his id and not by the "FL Pnnnnn" name.
    # _keep_ids may have moved a clone to keep his id from the last Build, so the set is made
    # from the ids it left in `first`.
    filler_ids = {pid for pids in first.values() for pid in pids}

    def named(pid, ch):
        """a filler the recipe gave a name of its own is a real player now"""
        if str(ch.get("name", "")).strip():
            filler_ids.discard(pid)

    # the recipe keys a new club by its league's name as Mod Studio wrote it, the plan by the
    # name Build uses (stripped): a stray space or a change of case left a whole NewLife club
    # on its placeholder squad ("FL P00151" ..., Discord 05.10.)
    loose = {}
    for key, tid in tids.items():
        lg, _s, k = key.rpartition("/")
        loose[(lg.strip().casefold(), k)] = tid

    def club_tid(club):
        if club.isdigit():
            return int(club)
        if club in tids:
            return tids[club]
        lg, _s, k = club.rpartition("/")
        return loose.get((lg.strip().casefold(), k.strip()))

    built = {club_tid(club) for club in changes}
    for p in pl["leagues"]:
        nl = (p.get("newlife") or {}).get("clubs") or []
        names = p.get("club_names") or []
        for k, tid in enumerate(p.get("teams") or []):
            if k < len(nl) and int(nl[k] or 0) and tid not in built:
                log("  NOTE: %s (%s, a NewLife club) has no squad in the recipe and plays with "
                    "placeholder players -- on the NewLife page, update or add %s again"
                    % (names[k] if k < len(names) and names[k] else "club %d" % (k + 1), p["name"], p["name"]))

    # the players named in "join" lists, found before anything moves: a new club's player by
    # his place in its squad as mkplayers left it
    refs = {}
    for club, c in changes.items():
        for ref in c.get("join") or []:
            srcclub, n = split_ref(ref)
            if srcclub is None:
                if n not in index:     # a player of another database (eduu: UML + a package): skip him
                    log("  NOTE: players of %s: no player %d in the game, his transfer is skipped" % (club, n))
                    continue
                refs[str(ref)] = n
            else:
                t = tids.get(srcclub)
                if t is None:
                    t = club_tid(srcclub)      # the league renamed since the transfer was made
                sq = squad_of(t) if t is not None else []
                if t is None:
                    raise Error("players of %s: no player %s (was the club built?)" % (club, ref))
                if n is None or n >= len(sq):
                    # a recipe of 0.2.1 (30-man squads) may move the 23rd..30th player of a new club;
                    # since 0.2.2 a new club has 22, so he is gone: say so and go on (diwwanmago, 14.10.)
                    log("  NOTE: players of %s: no player %s (the club has %d), his transfer is skipped"
                        % (club, ref, len(sq)))
                    continue
                refs[str(ref)] = sq[n][1]

    renamed = {}                                       # old player id -> the id of the recipe

    def new_id(want, old=None):
        """the id the recipe gives a new player; None when it is in the game's own range now. B594
        (xmbzz, 06.12.2026): a recipe made on FL27 1.1 gave a new player 186935, above the game's ids
        then; 1.2 ships players up to 187738, and the Build stopped on him. He takes the next free id
        instead, said in the log (below_top): a face or portrait made for the old id no longer finds
        him, but the Build goes on"""
        pid = int(want)
        if pid <= game_top:
            return None
        if pid > PID_MAX:
            raise Error("player id %d: above %d" % (pid, PID_MAX))
        if pid in index and pid != old:
            raise Error("player id %d is taken" % pid)
        return pid

    def below_top(club, who, want, pid):
        log("  NOTE: players of %s, %s: id %s is in the game's own range now (its players go up to %d; "
            "the game was updated after the recipe gave it) -- he has id %d, and a face or portrait made "
            "for %s no longer finds him" % (club, who, want, game_top, pid, want))

    def renumber(old, pid):
        o = index.pop(old)
        players[o + P_ID:o + P_ID + 4] = pid.to_bytes(4, "little")
        index[pid] = o
        for i in range(len(assigns) // A_REC):
            if u32(assigns, i * A_REC + E.A_PID) == old:
                assigns[i * A_REC + E.A_PID:i * A_REC + E.A_PID + 4] = pid.to_bytes(4, "little")
        renamed[old] = pid
        if old in filler_ids:
            filler_ids.discard(old)
            filler_ids.add(pid)

    changed = added = removed = joined = 0
    reserved_ids = set(reserved.values())         # ids kept for later adds, never handed out here
    holes = []                                    # the FreeIds of the gaps below game_top, made once
    next_pid = game_top + 1                      # fill the gaps above the game's own ids: from
                                                  # max(index) + 1 a rebuilt world drifts upwards
                                                  # with every Build (220246 -> 288301 in three
                                                  # builds, 12.-14.10.2026) until it crosses PID_MAX
    eid = max(u32(assigns, i * A_REC + E.A_EID) for i in range(len(assigns) // A_REC)) + 1
    drop = set()
    given = set()                                      # assignments whose shirt number the recipe gives
    came = {}                                          # (club, player id) -> n: the n-th to come in (B331)
    touched = set(out_tids)                            # clubs whose squad order may have gaps
    later = {}                                         # club -> {ref: changes} of players who join it
    tsrc = next((d for d in (db, base) if os.path.exists(os.path.join(d, "Team.bin"))), None)
    known = set(teams(tsrc)) if tsrc else None         # None: no Team.bin to tell by
    for club, c in changes.items():
        tid = club_tid(club)
        if tid is None:
            log("  players of %s: the club was not built, skipped" % club)
            continue
        if club.isdigit() and known is not None and tid not in known:
            # B311: a club of the other game -- FL26 and FL27 have clubs apart (FL26's SSC Bari,
            # 319, is not in FL27, which has SS Arezzo, 4377, instead): its added players had no one
            # to be copied from and the whole Build stopped
            log("  NOTE: players of %s: the game has no club %s (a club of the other game?), skipped" % (club, club))
            continue
        sq = squad_of(tid)
        where = {}                                     # recipe key -> (pid, assignment offset)
        for n, (order, pid, ao) in enumerate(sq):
            where[str(pid) if club.isdigit() else str(n)] = (pid, ao)
        for key in c.get("remove") or []:
            if key in where:
                drop.add(where[key][1])
                touched.add(tid)
                removed += 1
        # B67: a player NewLife has at a club, left out of that club's squad, whom this club had
        # no room to keep (newlife._game_squads): he leaves as a free agent, and the log says so
        for key, at in sorted((c.get("newlife_left") or {}).items()):
            if key in where:
                o = index.get(where[key][0])
                log("  NOTE: players of %s: %s (%s) leaves as a free agent -- NewLife has him at %s but not "
                    "among its best %d, and this club has no room to keep him (%d at most)"
                    % (club_label(pl, base, db, tid, club), key,
                       E.cstr(players[o + E.P_NAME:o + E.P_NAME + E.P_NAME_LEN]) if o is not None else "?",
                       at, SQUAD, CLUB_MAX))
        for ch in c.get("add") or []:
            like = str(ch.get("like", ""))
            srcpid = int(like) if like.isdigit() and int(like) in index else (sq[0][1] if sq else None)
            if srcpid is None:
                # B390: a club the game left empty (NewLife "Bring the game's leagues": join + add,
                # no "like") -- its own squad has no one yet, the first player who joins it does
                srcpid = next((refs[str(r)] for r in c.get("join") or [] if refs.get(str(r)) in index), None)
            if srcpid is None:
                raise Error("players of %s: nothing to copy a new player from" % club)
            if len(index) + 1 > cap:
                raise Error("the player table is full (%d)" % cap)
            rec = bytearray(players[index[srcpid]:index[srcpid] + P_REC])
            again = reserved.pop((club, "+%d" % len(added_ids.get(club, []))), None)
            chosen = new_id(ch["id"]) if str(ch.get("id", "")).strip() else None
            if chosen is not None:
                pid = chosen
            elif again is not None and again not in index:
                pid = again                            # the id the last Build gave him (#126)
            else:
                pid = next_pid
                while pid in index or pid in reserved_ids or pid in retired:   # not a gone player's id
                    pid += 1
                if pid > PID_MAX:
                    try:
                        # a gap below the game's top, then a gone player's id. Made once: its busy
                        # set grows with what it hands out, and every other id given from here on
                        # is above the top (next_pid, new_id) or reserved already
                        if not holes:
                            holes.append(FreeIds(PID_MAX, set(index) | reserved_ids, retired, log, game))
                        pid = holes[0].take()
                    except Error:
                        raise Error("players of %s: no free player id left below %d (the game packs a "
                                    "player id into 18 bits)" % (club, PID_MAX + 1) + FULL)
                else:
                    next_pid = pid + 1                 # only a handed-out id moves the cursor: a kept
                                                       # or chosen one near the top would skip every gap
            if str(ch.get("id", "")).strip() and chosen is None:
                below_top(club, "new player %s" % (ch.get("name") or "+%d" % len(added_ids.get(club, []))),
                          ch["id"], pid)
            added_ids.setdefault(club, []).append(pid)
            rec[P_ID:P_ID + 4] = pid.to_bytes(4, "little")
            index[pid] = len(players)
            players += rec
            pos = str(ch.get("Registered Position") or "").strip().upper()
            keeper = pos == "GK" if pos else E.getf(rec, "Registered Position") == 0
            shirt = E.free_shirt((u32(assigns, ao + E.A_PACK) for _o, _p, ao in sq if ao not in drop), keeper)
            order = max((o for o, _p, _a in sq), default=-1) + 1
            e = bytearray(A_REC)
            for off, v in ((E.A_EID, eid), (E.A_PID, pid), (E.A_TID, tid),
                           (E.A_PACK, E.with_shirt(order << E.ORDER_SHIFT, shirt))):
                e[off:off + 4] = v.to_bytes(4, "little")
            came[(tid, pid)] = len(came)
            eid += 1
            ao = len(assigns)
            assigns += e
            placed(ao, tid)
            sq.append((order, pid, ao))
            named(pid, ch)
            _write(players, assigns, index[pid], ao, ch)
            if given_shirt(ch):
                given.add(ao)
            _media(faces, portraits, pid, ch)
            added += 1
        beyond = []
        for key, ch in (c.get("edits") or {}).items():
            if key not in where:
                if key in (c.get("join") or []):
                    later.setdefault(club, {})[key] = ch   # a player who joins: once he is there
                    continue
                if not club.isdigit() and key.isdigit() and int(key) >= len(where):
                    beyond.append(int(key))          # a place past the squad Build made (squad_size, or 0.2.2/0.2.3's 22)
                    continue
                log("  players of %s: no player %s, skipped" % (club, key))
                continue
            pid, ao = where[key]
            if str(ch.get("id", "")).strip() and not club.isdigit() and int(ch["id"]) != pid:
                to = new_id(ch["id"], pid)
                if to is None:
                    below_top(club, "player %s" % (ch.get("name") or key), ch["id"], pid)
                else:
                    renumber(pid, to)
                    pid = to
            named(pid, ch)
            _write(players, assigns, index[pid], ao, ch)
            if given_shirt(ch):
                given.add(ao)
            _media(faces, portraits, pid, ch)
            changed += 1
        if beyond:
            log("  NOTE: players of %s: a new club takes %d players, %d more in the recipe (places %d-%d) "
                "left out" % (club, len(where), len(beyond), min(beyond) + 1, max(beyond) + 1))

    # the players who join a club or a national team
    kinds = teams(base)
    for p in pl["leagues"]:
        for tid in p.get("teams") or []:
            kinds.setdefault(tid, (False, p.get("country")))
    signed = {}                                        # player id -> the club that signed him
    by_pid = collections.defaultdict(list)             # player id -> his assignments, in file order
    for i in range(len(assigns) // A_REC):
        by_pid[u32(assigns, i * A_REC + E.A_PID)].append(i * A_REC)
    for club, c in changes.items():
        tid = club_tid(club)
        if tid is None or not c.get("join"):
            continue
        national = kinds.get(tid, (False, 0))[0]
        for ref in c["join"]:
            if str(ref) not in refs:                   # not in the game (NOTE above)
                continue
            pid = refs[str(ref)]
            pid = renamed.get(pid, pid)
            rows = [(ao, u32(assigns, ao + E.A_TID)) for ao in by_pid.get(pid, ()) if ao not in drop]
            if any(t == tid for _ao, t in rows):
                log("  players of %s: player %d is already there" % (club, pid))
                continue
            sq = squad_of(tid)
            keeper = pid in index and E.getf(players[index[pid]:index[pid] + P_REC], "Registered Position") == 0
            shirt = E.free_shirt((u32(assigns, ao + E.A_PACK) for _o, _p, ao in sq if ao not in drop), keeper)
            order = max((o for o, _p, ao in sq if ao not in drop), default=-1) + 1
            pack = E.with_shirt(order << E.ORDER_SHIFT, shirt)     # no role flags: a newcomer
            mine = [ao for ao, t in rows if kinds.get(t, (False, 0))[0] == national]
            if national and mine:                      # one national team at a time
                for ao in mine:
                    drop.add(ao)
                    touched.add(u32(assigns, ao + E.A_TID))
                mine = []
            if not national:
                if pid in signed:
                    # B274 (juanjose6124, 29.10.): leagues of two packs in one world, each moving the
                    # same player of the game -- Build stopped here after minutes of work. The first
                    # club of the recipe keeps him, as a transfer of a player not in the game is skipped
                    log("  NOTE: players of %s: player %d already joins %s in the recipe -- he stays there, "
                        "this transfer is skipped" % (club, pid, signed[pid]))
                    continue
                signed[pid] = club
            if mine:                                   # a transfer: his club assignment moves
                ao = mine[0]
                touched.add(u32(assigns, ao + E.A_TID))
                assigns[ao + E.A_TID:ao + E.A_TID + 4] = tid.to_bytes(4, "little")
                assigns[ao + E.A_PACK:ao + E.A_PACK + 4] = pack.to_bytes(4, "little")
                placed(ao, tid)
            else:
                e = bytearray(A_REC)
                for off, v in ((E.A_EID, eid), (E.A_PID, pid), (E.A_TID, tid), (E.A_PACK, pack)):
                    e[off:off + 4] = v.to_bytes(4, "little")
                eid += 1
                ao = len(assigns)
                assigns += e
                placed(ao, tid)
                by_pid[pid].append(ao)
            came[(tid, pid)] = len(came)
            ch = (later.get(club) or {}).get(str(ref))
            if ch:
                named(pid, ch)
                _write(players, assigns, index[pid], ao, ch)
                if given_shirt(ch):
                    given.add(ao)
                _media(faces, portraits, pid, ch)
                changed += 1
            joined += 1

    # a new club starts with the prototype's squad order, which is sorted by position and
    # plays centre backs out wide; unless the recipe orders it, give it its best eleven
    lined = 0
    lu_of = {}                                         # club id -> the roles its eleven play
    for key, tid in tids.items():
        eds = (changes.get(key) or {}).get("edits") or {}
        if any("order" in ch for ch in eds.values()):
            continue
        rows = []
        for order, pid, ao in squad_of(tid):
            if ao in drop:                             # leaving the club: no place in the order
                continue
            rec = players[index[pid]:index[pid] + P_REC]
            r = {"player": str(ao), "order": str(order)}
            for n in FIELDS:
                r[n] = E.show(n, E.getf(rec, n))
            rows.append(r)
        lu = (lineups or {}).get(tid)
        if lu is None and rows and formations:
            # 0.2.4: a club with no formation of its own plays the one its squad fits, not the
            # engine's 4-2-3-1 (Build writes its tactics: picked); one whose order the recipe
            # sets (above) keeps the 4-2-3-1 the order was made for
            e = pick_formation(rows, formations)
            if e is not None:
                import mktactics
                lu = mktactics.roles(e["places"])
                if picked is not None:
                    picked[tid] = e
        lu_of[tid] = lu
        for ao, o in best_eleven(rows, lu).items():
            ao = int(ao)
            pack = u32(assigns, ao + E.A_PACK) & ~E.ORDER_MASK | int(o) << E.ORDER_SHIFT
            assigns[ao + E.A_PACK:ao + E.A_PACK + 4] = pack.to_bytes(4, "little")
        lined += 1 if rows else 0
    # ismael 22.10.: a new club's numbers by position (position_shirts), unless its recipe gives
    # numbers of its own
    numbered = 0
    for key, tid in tids.items():
        eds = (changes.get(key) or {}).get("edits") or {}
        if any(str(ch.get("shirt", "") or "").strip() for ch in eds.values()):
            continue
        sq = [(ao, order, E.show("Registered Position",
                                 E.getf(players[index[pid]:index[pid] + P_REC], "Registered Position")))
              for order, pid, ao in squad_of(tid) if ao not in drop and pid in index]
        if not sq:
            continue
        lu = lu_of.get(tid) or (lineups or {}).get(tid)
        for ao, n in position_shirts(sq, lu).items():
            pack = E.with_shirt(u32(assigns, ao + E.A_PACK), n)
            assigns[ao + E.A_PACK:ao + E.A_PACK + 4] = pack.to_bytes(4, "little")
        numbered += 1
    if numbered:
        log("  players: %d new clubs numbered by position" % numbered)
    # B157 (jibibi 18.10.): a place keeps the shirt number of the squad Build cloned for the club,
    # whoever the recipe puts there, so a NewLife centre forward got the 1 at Bourg-en-Bresse.
    # The 1 goes to the club's first keeper, who swaps numbers with whoever wore it; a club whose
    # recipe gives its own numbers keeps them
    shirts = 0
    for club, c in changes.items():
        tid = club_tid(club)
        eds = c.get("edits") or {}
        if tid is None or not eds or any(str(ch.get("shirt", "") or "").strip() for ch in eds.values()):
            continue
        sq = [(pid, ao) for _o, pid, ao in squad_of(tid) if ao not in drop and pid in index]
        keepers = [ao for pid, ao in sq
                   if E.getf(players[index[pid]:index[pid] + P_REC], "Registered Position") == 0]
        if not keepers:
            continue
        gk = keepers[0]
        one = next((ao for _p, ao in sq if E.shirt_of(u32(assigns, ao + E.A_PACK)) == 1), None)
        if one == gk:
            continue
        mine = E.shirt_of(u32(assigns, gk + E.A_PACK))
        if one is not None:
            pack = E.with_shirt(u32(assigns, one + E.A_PACK), mine)
            assigns[one + E.A_PACK:one + E.A_PACK + 4] = pack.to_bytes(4, "little")
        pack = E.with_shirt(u32(assigns, gk + E.A_PACK), 1)
        assigns[gk + E.A_PACK:gk + E.A_PACK + 4] = pack.to_bytes(4, "little")
        shirts += 1
    if shirts:
        log("  players: %d clubs' first keeper given the 1" % shirts)
    # Megapack (mato 06.11.): the numbers a recipe or a pack gives are the club's own -- each one
    # once in its squad. Whoever else wore one (a stand-in, a player of the game it does not name)
    # takes a free one; a club whose recipe gives no number is not looked at
    given -= drop
    renumbered = 0
    for tid in sorted({u32(assigns, ao + E.A_TID) for ao in given}):
        sq = [(ao, E.shirt_of(u32(assigns, ao + E.A_PACK)),
               E.show("Registered Position", E.getf(players[index[pid]:index[pid] + P_REC], "Registered Position")))
              for _o, pid, ao in squad_of(tid) if ao not in drop and pid in index]
        for ao, n in unique_shirts(sq, given).items():
            pack = E.with_shirt(u32(assigns, ao + E.A_PACK), n)
            assigns[ao + E.A_PACK:ao + E.A_PACK + 4] = pack.to_bytes(4, "little")
            renumbered += 1
    if renumbered:
        log("  players: %d players took a free number, the recipe gives theirs to a teammate" % renumbered)
    if drop:
        keep = bytearray()
        for i in range(len(assigns) // A_REC):
            if i * A_REC not in drop:
                keep += assigns[i * A_REC:(i + 1) * A_REC]
        assigns = keep
    # a player left with no club and made in this build is the placeholder a NewLife squad
    # replaced: the game lists him as a free agent (#96). A game player with no club stays --
    # a recipe may drop one on purpose.
    assigned = {u32(assigns, i * A_REC + E.A_PID) for i in range(len(assigns) // A_REC)}
    base_ids = {u32(shipped, i * P_REC + P_ID) for i in range(len(shipped) // P_REC)}
    drop_ids = set(index) - assigned - base_ids
    if drop_ids:
        players = b"".join(players[o:o + P_REC] for _pid, o in sorted(index.items(), key=lambda kv: kv[1])
                           if _pid not in drop_ids)
        for pid in drop_ids:
            index.pop(pid, None)
        if faces is not None:
            faces[:] = [f for f in faces if f[0] not in drop_ids]
        if portraits is not None:
            portraits[:] = [f for f in portraits if f[0] not in drop_ids]
    # B331 (snellejelle_2 05.11.2026, FL27): "squad orders clash: club 71584: two players have squad
    # order 25" stopped the whole Build. A club ordered on the Players page over FL26's tables kept
    # an order only where it differed from the game's, and FL27's base squad numbers its places
    # otherwise (place 25: order 28 in FL26 1.3's, 27 in 2.2's, 25 in FL27's), so a player with no
    # order of his own landed on another's; a game club's order made over the other game's squad
    # (pepponeee 04.11., players FL27 does not have) the same. Such a squad closes up like one someone left, ties by the place
    # each had before the recipe (newcomers after, in the order they came), with a note naming it;
    # _check_orders below stays the last word
    seen, clashing = set(), {}
    for i in range(len(assigns) // A_REC):
        k = (u32(assigns, i * A_REC + E.A_TID), (u32(assigns, i * A_REC + E.A_PACK) & E.ORDER_MASK) >> E.ORDER_SHIFT)
        if k in seen:
            clashing.setdefault(k[0], set()).add(k[1])
        seen.add(k)
    key_of = {club_tid(club): club for club in changes}
    was = {pid: old for old, pid in renamed.items()}  # a placeholder who took an id of the recipe's
    # a squad someone left closes up -- orders 0, 1, 2 ... in the order they had -- so its
    # first eleven are still eleven
    for tid in touched | set(clashing):
        def tie(x, tid=tid):
            return (x[0], place_before.get((tid, was.get(x[1], x[1])), 1 << 30), came.get((tid, x[1]), 0), x[1])
        sq = sorted(squad_of(tid), key=tie)
        for n, (order, pid, ao) in enumerate(sq):
            if order != n:
                pack = u32(assigns, ao + E.A_PACK) & ~E.ORDER_MASK | n << E.ORDER_SHIFT
                assigns[ao + E.A_PACK:ao + E.A_PACK + 4] = pack.to_bytes(4, "little")
        if tid in clashing:
            log("  NOTE: players of %s: two players had one squad order (%s) -- the squad is closed up, orders "
                "0-%d in the order it had; set the order on the Players page again to change it"
                % (club_label(pl, base, db, tid, key_of.get(tid, str(tid))),
                   ", ".join(str(o) for o in sorted(clashing[tid])), len(sq) - 1))
    # a squad past what the game holds keeps its first ones: the last to come (joins, adds) are
    # left out with a note naming the club, not a stop. 0.2.4 beta stopped the Build on "players
    # of 130: 42 players -- a club has at most 40", and the club was the same one twice in the
    # world (B46, vmican 15.10.: "no se sabe ni cual es el club")
    cut = set()
    for club, c in changes.items():
        tid = club_tid(club)
        if tid is None or tid in cut or not (c.get("join") or c.get("add")):
            continue
        national = kinds.get(tid, (False, 0))[0]
        sq, most = squad_of(tid), NATIONAL_MAX if national else CLUB_MAX
        if len(sq) <= most:
            continue
        cut.add(tid)
        out = sq[most:]
        gone = {ao for _o, _p, ao in out}
        assigns = b"".join(assigns[i * A_REC:(i + 1) * A_REC] for i in range(len(assigns) // A_REC)
                           if i * A_REC not in gone)
        assigns = bytearray(assigns)
        for n, (order, pid, ao) in enumerate(squad_of(tid)):
            if order != n:
                pack = u32(assigns, ao + E.A_PACK) & ~E.ORDER_MASK | n << E.ORDER_SHIFT
                assigns[ao + E.A_PACK:ao + E.A_PACK + 4] = pack.to_bytes(4, "little")
        homes = club_homes(pl, tid)
        log("  NOTE: players of %s: %d players, a %s has at most %d -- the last %d to come are left "
            "out (%s)%s" % (club_label(pl, base, db, tid, club), len(sq), "national team" if national else "club",
                            most, len(out), ", ".join(str(pid) for _o, pid, _a in out),
                            "; the club is in your world %d times (%s): keep it in one league"
                            % (len(homes), ", ".join(homes)) if len(homes) > 1 else ""))
    if len(players) > shipped_n:
        # Player.bin is in id order, as the game ships it (outside a career the game finds a
        # player by a binary search by id, 0x1414b80f0); an id of the recipe's own can land
        # anywhere above the game's, so the world's part is put back in order -- and once one is
        # in a gap below the game's top (FreeIds, a world past the ids above it), the whole table
        recs = [players[o:o + P_REC] for o in range(shipped_n, len(players), P_REC)]
        if any(u32(rec, P_ID) < game_top for rec in recs):
            recs = [players[o:o + P_REC] for o in range(0, len(players), P_REC)]
            players = bytearray(b"".join(sorted(recs, key=lambda rec: u32(rec, P_ID))))
        else:
            players = players[:shipped_n] + b"".join(sorted(recs, key=lambda rec: u32(rec, P_ID)))
    filler_ids -= drop_ids
    # the last point before Player.bin is written: every import, NewLife squad and keep is in
    # the table, so a filler can be moved off any name a real player of the world has
    if filler_ids:
        if nation_region is None:
            import fillernames
            nation_region = fillernames.country_regions(base)
        players = name_fillers(players, filler_ids, nation_region, log)
    _check_orders(assigns)
    retired -= set(index)                              # an id in use again (the recipe's own) is nobody's old one
    if ids is not None:
        for key, pids in first.items():
            gone = set((changes.get(key) or {}).get("remove") or [])
            ids[key] = {str(n): renamed.get(pid, pid) for n, pid in enumerate(pids)
                        if str(n) not in gone and renamed.get(pid, pid) not in drop_ids}
        for club, pids in added_ids.items():
            ids.setdefault(club, {}).update({"+%d" % n: pid for n, pid in enumerate(pids)
                                             if pid not in drop_ids})
    if fillers is not None:
        fillers.clear()
        fillers.update(filler_ids)                     # the Build writes these ids for other tools
    for n, b in (("Player.bin", players), ("PlayerAssignment.bin", assigns)):
        open(os.path.join(db, n), "wb").write(pesdb.wesys_pack(bytes(b)))
    if has_players(pl):
        log("  players: %d changed, %d new, %d left their club%s%s%s" % (
            changed, added, removed, ", %d joined a club or a national team" % joined if joined else "",
            ", %d took an id of their own" % len(renamed) if renamed else "",
            ", %d placeholders deleted" % len(drop_ids) if drop_ids else ""))
    if lined:
        log("  best eleven picked for %d new clubs" % lined)
    return changed + added + removed + joined


def club_homes(pl, tid):
    """the leagues of the plan a team id plays in: more than one is the same club twice"""
    return [p["name"] for p in pl.get("leagues") or [] for t in p.get("teams") or [] if t == tid]


def club_label(pl, base, db, tid, club):
    """'<club name> (<league>, id <tid>)' for a note: the recipe's key alone ("130") said nothing"""
    name = None
    for p in pl.get("leagues") or []:
        teams = p.get("teams") or []
        if tid in teams:
            k = teams.index(tid)
            names = p.get("club_names") or []
            if k < len(names) and str(names[k]).strip():
                name = str(names[k]).strip()
            break
    if name is None:
        import mkworld as W
        for src in (db, base):
            try:
                raw = load(src, "Team.bin")
            except (Error, OSError, ValueError, AssertionError):    # the world has no Team.bin of its own yet
                continue
            for o in range(0, len(raw) - W.T_REC + 1, W.T_REC):
                if u32(raw, o + W.T_ID) == tid:
                    name = bytes(raw[o + W.T_NAME:o + W.T_NAME + W.T_NAME_LEN]).split(b"\0")[0].decode("utf-8", "replace")
                    break
            if name:
                break
    homes = club_homes(pl, tid)
    return "%s (%s, id %d)" % (name or club, homes[0] if homes else "a league of the game", tid)


def _write(players, assigns, po, ao, ch):
    rec = bytearray(players[po:po + P_REC])
    old = bytes(rec)
    # 09.12.2026: E.setf for each field turned the record into a number and back every time
    # (9.4 million times, 34 s of the GigaPack's Build); the same steps on one number
    x = None
    for n, v in ch.items():
        v = str(v).strip()
        if n in E.FIELDS and v != "":
            val = E.parse(n, v)
            if x is None:
                x = int.from_bytes(rec, "little")
            b, w, add = E.FIELDS[n]
            x = x & ~(((1 << w) - 1) << b) | ((val - add) << b)
    if x is not None:
        rec[:] = x.to_bytes(len(rec), "little")
    E.natural(rec, old, given={n for n, v in ch.items() if str(v).strip() != ""})
    name = str(ch.get("name", "")).strip()
    if name:
        rec[E.P_NAME:E.P_NAME + E.P_NAME_LEN * E.P_NAME_SLOTS] = E.name_slots(name)
    players[po:po + P_REC] = rec
    pack = u32(assigns, ao + E.A_PACK)
    if str(ch.get("shirt", "")).strip().isdigit():
        pack = E.with_shirt(pack, int(ch["shirt"]))
    if str(ch.get("order", "")).strip().isdigit():
        pack = pack & ~E.ORDER_MASK | int(ch["order"]) << E.ORDER_SHIFT
    assigns[ao + E.A_PACK:ao + E.A_PACK + 4] = pack.to_bytes(4, "little")


def _check_orders(assigns):
    seen, clash = {}, []
    for i in range(len(assigns) // A_REC):
        o = i * A_REC
        k = (u32(assigns, o + E.A_TID), (u32(assigns, o + E.A_PACK) & E.ORDER_MASK) >> E.ORDER_SHIFT)
        if k in seen:
            clash.append("club %d: two players have squad order %d" % k)
        seen[k] = 1
    if clash:
        raise Error("squad orders clash:\n  " + "\n  ".join(clash[:10]))


# ---- CSV: the same columns as playeredit.py, one club at a time ----

def export_csv(path, rows):
    cols = ["player", "player_id", "name", "shirt", "order"] + FIELDS
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(cols)
        for r in rows:
            w.writerow([r.get(c, "") for c in cols])


def import_csv(path, rows, elsewhere=None):
    """changes {key: {field: text}} from a CSV of one club: a line matches a player by its
    `player` cell, or when that is empty, by its place in the file; only cells that differ
    from the player as he is become changes. With `elsewhere` (key -> that player's row, or
    None), a `player` cell naming a game player of another club gives all his cells and his
    key in the third value returned, the players who join this club (JamesNotLike 04.10.: a
    Man Utd file with Tielemans of Villa put him on Bayindir's place, and the game had two).
    A `player` cell that names nobody is an error, not a place."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        lines = list(csv.reader(f))
    if not lines:
        return {}, []
    head = [c.strip() for c in lines[0]]
    unknown = [c for c in head if c and c not in KEYS and c not in ("player", "player_id", "club", "like")]
    if unknown:
        raise Error("unknown columns: %s" % ", ".join(unknown))
    by_key = {r["player"]: r for r in rows}
    out, err, joins = {}, [], []
    for n, line in enumerate(lines[1:]):
        cell = {h: (line[i].strip() if i < len(line) else "") for i, h in enumerate(head) if h}
        if not any(cell.values()):
            continue
        key = cell.get("player", "")
        r = by_key.get(key)
        if r is None and key and elsewhere is not None:
            r = elsewhere(key)
            if r is not None and key not in joins:
                joins.append(key)
        if r is None and key and elsewhere is not None:
            err.append("line %d: there is no player %s in the game or in this club" % (n + 2, key))
            continue
        if r is None:
            r = rows[n] if n < len(rows) else None
        if r is None:
            err.append("line %d: no player %s and no player in that place" % (n + 2, key or "?"))
            continue
        ch = {k: v for k, v in cell.items() if k in KEYS and v != "" and v != str(r.get(k, ""))}
        e = check_edit(ch)
        if e:
            err += ["line %d: %s" % (n + 2, x) for x in e]
        elif ch:
            out[r.get("player", key)] = ch
    if elsewhere is None:
        return out, err
    return out, err, joins


# ---- Import transfers: a CSV of the whole world, player -> new club (jibibi 23.10.) ----

TRANSFER_PLAYER = ("player", "player_id", "name", "player name")
TRANSFER_TO = ("to", "club", "to_club", "to club", "new club", "new_club")
TRANSFER_FROM = ("from", "from_club", "from club", "old club", "old_club")
# words a club's name has in one list and not in another (Paris Saint-Germain FC / Paris Saint-Germain)
CLUB_WORDS = {"fc", "cf", "ac", "afc", "sc", "sv", "fk", "sk", "cd", "ca", "cs", "club", "de", "the", "1"}


def _norm(text):
    """a name to compare: no accents, lower case, letters and digits in single spaces"""
    import unicodedata
    s = unicodedata.normalize("NFKD", str(text)).encode("ascii", "ignore").decode().lower()
    return " ".join(re.split(r"[^a-z0-9]+", s)).strip()


def _club_norm(text):
    return " ".join(w for w in _norm(text).split() if w not in CLUB_WORDS) or _norm(text)


def import_transfers(path, players, clubs):
    """([(player ref, club key, line)], [problem]) from a CSV of transfers: one line a player,
    columns player (his id, or his name), to (the club he joins: its name in the world or a game
    team id) and, to tell two players of one name apart, from (his club now). Names are compared
    without accents and case; a club's name also without FC, CF, SC and such. players:
    [{"player": ref, "name": ..., "home": [club keys]}] of the whole world; clubs: [(name, club
    key)]. A line that names no one, or two, is a problem, not a guess."""
    with open(path, newline="", encoding="utf-8-sig") as f:
        sample = f.read(4096)
        f.seek(0)
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
        except csv.Error:
            dialect = csv.excel
        lines = list(csv.reader(f, dialect))
    if not lines:
        return [], ["the file is empty"]
    head = [_norm(c).replace(" ", "_") for c in lines[0]]
    col = lambda names: next((i for i, h in enumerate(head) if h in {n.replace(" ", "_") for n in names}), None)
    cp, ct, cf = col(TRANSFER_PLAYER), col(TRANSFER_TO), col(TRANSFER_FROM)
    if cp is None or ct is None:
        raise Error("the first line needs a column player (or name) and a column to (or club); it has: %s"
                    % (", ".join(c for c in lines[0] if c) or "nothing"))
    by_ref = {str(p["player"]): p for p in players}
    by_name = collections.defaultdict(list)
    for p in players:
        by_name[_norm(p.get("name") or "")].append(p)
    by_short = collections.defaultdict(list)          # "k mbappe" for Kylian Mbappe and K. Mbappe
    for p in players:
        w = _norm(p.get("name") or "").split()
        if len(w) >= 2:
            by_short[w[0][0] + " " + w[-1]].append(p)
    club_key = {str(k) for _n, k in clubs}
    club_names = collections.defaultdict(set)
    for n, k in clubs:
        club_names[_norm(n)].add(k)
        club_names[_club_norm(n)].add(k)

    def club_of(text):
        t = text.strip()
        if t.isdigit():
            return ({t} if t in club_key else set())
        return club_names.get(_norm(t)) or club_names.get(_club_norm(t)) or set()

    moves, err, seen = [], [], {}
    for n, line in enumerate(lines[1:], 2):
        cell = lambda i: line[i].strip() if i is not None and i < len(line) else ""
        who, to, frm = cell(cp), cell(ct), cell(cf)
        if not who and not to:
            continue
        dest = club_of(to)
        if len(dest) != 1:
            err.append("line %d: %s -- %s" % (n, to or "?", "no club of that name in the world" if not dest
                                              else "%d clubs of that name" % len(dest)))
            continue
        if who.isdigit() and who in by_ref:
            found = [by_ref[who]]
        else:
            found = by_name.get(_norm(who)) or []
            if not found:
                w = _norm(who).split()
                found = by_short.get(w[0][0] + " " + w[-1], []) if len(w) >= 2 else []
            if len(found) > 1 and frm:
                home = club_of(frm)
                found = [p for p in found if home & set(p.get("home") or [])] or found
        if len(found) != 1:
            err.append("line %d: %s -- %s" % (n, who or "?", "no player of that name" if not found else
                                              "%d players of that name; a from column tells them apart" % len(found)))
            continue
        ref = str(found[0]["player"])
        if ref in seen:
            err.append("line %d: %s -- already on line %d; that line counts" % (n, who, seen[ref]))
            continue
        seen[ref] = n
        moves.append((ref, next(iter(dest)), n))
    return moves, err
