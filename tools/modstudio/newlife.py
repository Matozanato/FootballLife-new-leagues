"""a NewLife Database release as leagues to pick: every league of the release, its clubs and
players, and the recipe entries that put a whole league in the game in one go -- a new League
Builder league with the release's clubs, each club's squad its best players from the release.

A release comes whole (newlife-<version>/: players.csv, clubs.csv, newlife.json) or in parts
(NewLife-<version>-<part>.zip, one per continent or piece of one; split.py): the person
downloads the parts they want into one folder and Mod Studio reads all of them from there, as
they are. The release is downloaded separately (it is not on GitHub); nothing of it is copied
anywhere but the recipe the person builds -- and the crests and league logos a release may
carry (crests/<club id>.png, logos/*.png named in newlife.json's league_logos, 1.2 on), which
are unpacked to %APPDATA%\\FL26ModStudio\\newlife\\<version> for the recipe to point at.
"""
import collections, contextlib, copy, csv, glob, io, json, os, re, zipfile

import crestmatch
import newlife_catalog as Catalog
import newlife_runtime as Runtime
from modstudio import VERSION     # absolute: the tests import newlife from tools/modstudio, not as the package
import leaguebuilder as B
import lbplayers as P

FILES = ("players.csv", "clubs.csv", "newlife.json")
PART = "NewLife-*.zip"
# the key a club of the release goes by while a swapped twin has its id (Release._swap): the
# NewLife id plus this, above any NewLife id, and the same every time (a world keeps it)
SWAP_KEY = Catalog.SWAP_KEY
CACHE = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "FL26ModStudio", "newlife")


class Error(Exception):
    pass


def parts_in(folder):
    return sorted(path for pattern in (PART, "NewLife-*.newlife")
                  for path in glob.glob(os.path.join(folder, pattern)))


def manifest_name(names):
    found = [n for n in ("newlife.json", Catalog.V2_MANIFEST) if n in names]
    if len(found) != 1:
        raise Error("A NewLife part must have exactly one supported manifest.")
    return found[0]


def plain_release(folder):
    return (all(os.path.isfile(os.path.join(folder, f)) for f in FILES[:2])
            and any(os.path.isfile(os.path.join(folder, f)) for f in (FILES[2], Catalog.V2_MANIFEST)))


def find(folder):
    """the folder in or under `folder` (a download is often unpacked one level deeper) with a
    whole release or with parts"""
    ok = lambda d: plain_release(d) or parts_in(d)
    if ok(folder):
        return folder
    for d in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
        sub = os.path.join(folder, d)
        if os.path.isdir(sub) and ok(sub):
            return sub
    return None


def _sources(where):
    """[(label, open(name) -> text file, [picture names], read(name) -> bytes)] -- the whole
    release, or every part"""
    if plain_release(where):
        pics = ["%s/%s" % (d, f) for d in ("crests", "logos") if os.path.isdir(os.path.join(where, d))
                for f in sorted(os.listdir(os.path.join(where, d))) if f.lower().endswith(".png")]
        return [("", manifest_name(os.listdir(where)), lambda n: open(os.path.join(where, n), encoding="utf-8", newline=""), pics,
                 lambda n: open(os.path.join(where, n), "rb").read())]
    @contextlib.contextmanager
    def open_part(path, name):
        with zipfile.ZipFile(path) as archive, io.TextIOWrapper(
                archive.open(name), encoding="utf-8", newline="") as stream:
            yield stream

    def read_picture(path, name):
        with zipfile.ZipFile(path) as archive:
            return archive.read(name)

    out = []
    for zp in parts_in(where):
        try:
            with zipfile.ZipFile(zp) as archive:
                names = archive.namelist()
        except (zipfile.BadZipFile, OSError) as e:
            raise Error(f"{os.path.basename(zp)} is not a NewLife part: {e}") from e
        missing = [f for f in FILES[:2] if f not in names]
        if missing:
            raise Error(f"{os.path.basename(zp)} is not a NewLife part: no {', '.join(missing)}")
        pics = [n for n in names if n.split("/")[0] in ("crests", "logos") and n.lower().endswith(".png")]
        out.append((os.path.basename(zp), manifest_name(names),
                    lambda n, path=zp: open_part(path, n), pics, lambda n, path=zp: read_picture(path, n)))
    return out


class Release:
    def __init__(self, folder, game=None):
        where = find(folder)
        if not where:
            raise Error("no NewLife Database here: put the NewLife-....zip parts you downloaded in one folder "
                        "(no need to unpack them) and open that folder")
        self.folder = where
        self.tables = None                        # the tables folder in_game was checked against
        self.meta, self.parts = None, []
        self.clubs, self.squads = {}, {}
        self.crests, self.logos = {}, {}          # club id / (country, league) -> read() of the png
        # B56: a NewLife club that is a club of the game after all (clubs.csv game_id, 1.5b5 on):
        # NewLife id -> the game's team id. While it counts as the game's it is in clubs and squads
        # under the game's id, a club of the game like any other (see _settle)
        self.twins, self._twin_rows, self._renum = {}, {}, set()
        # a twin whose game id is the NewLife id of another club of the release (FL27 gave Meizhou
        # Hakka's 5181 to Liaoning Tieren): twin -> the key that club goes by while the twin is on
        self._swap = {}
        self._twin_off = set()                 # twins the tables in use have not got (use_tables)
        self.held = set()                         # twins the world has as new clubs already (use_recipe)
        self.gone = set()                         # game clubs whose place the world gave away (use_recipe)
        versions = set()
        self.requirements = None
        self.runtime_policy = None
        self.runtime_players = {}
        self.runtime_clubs = {}
        self.native_claims = {}
        self._runtime_ids = set()
        self._claimed_native = set()
        first = True
        for label, manifest, opener, pics, read in _sources(where):
            with opener(manifest) as f:
                m = json.load(f)
            try:
                required = Catalog.compatibility(m, manifest, VERSION)
                if required and game is not None:
                    Catalog.check_game(game, required["min_game"])
            except ValueError as e:
                raise Error(str(e)) from e
            if not first and self.requirements != required:
                raise Error("NewLife parts declare different compatibility requirements.")
            policy = m.get("runtime_safety")
            if policy is not None and (not required or type(policy) is not int or policy != Runtime.VERSION
                                       or Catalog.version(required["min_reader"]) < Catalog.version(Runtime.MIN_READER)):
                raise Error("Invalid NewLife runtime safeguard declaration.")
            if not first and self.runtime_policy != policy:
                raise Error("NewLife parts declare different runtime safeguard revisions.")
            self.runtime_policy = policy
            self.requirements, first = required, False
            legacy_ids = m.get("legacy_club_ids", [])
            if required and (not isinstance(legacy_ids, list)
                             or any(type(i) is not int or B.newlife_key_kind(i) != "legacy_game" for i in legacy_ids)
                             or len(set(legacy_ids)) != len(legacy_ids)):
                raise Error("Invalid historical native club IDs in the NewLife manifest.")
            legacy_ids = set(legacy_ids) if required else set()
            declared_legacy = set()
            versions.add(m.get("version", "?"))
            self.meta = self.meta or m
            if m.get("part"):
                self.parts.append(m["part"].get("name", label))
            for n in pics:
                cid = os.path.splitext(n.split("/")[-1])[0]
                if n.startswith("crests/") and cid.isdigit():
                    self.crests[cid] = lambda n=n, read=read: read(n)
            for e in m.get("league_logos") or []:
                if isinstance(e, dict) and e.get("file") in pics:
                    self.logos[(str(e.get("country", "")), e.get("league", ""))] = \
                        lambda n=e["file"], read=read: read(n)
            with opener("clubs.csv") as f:
                for r in csv.DictReader(f):
                    cid = Catalog.decimal(r["newlife_id"])
                    category = Catalog.kind(cid, B.CLUB_ID_MAX, Catalog.CLUBS if required else Catalog.LEGACY_CLUBS)
                    if category not in ("catalog", "legacy_game"):
                        raise Error(f"Unsupported NewLife catalog club ID {r['newlife_id']!r}.")
                    key = str(cid)
                    if key in self.clubs:
                        raise Error(f"Duplicate NewLife catalog club ID {key}.")
                    if required:
                        flag = r.get("in_game")
                        historical = category == "legacy_game" and flag == "0" and cid in legacy_ids
                        if flag not in ("0", "1") or ((flag == "1") != (category == "legacy_game") and not historical):
                            raise Error(f"NewLife club {key} is in the wrong ID namespace.")
                        if historical:
                            r["legacy_native_identity"] = "1"
                            declared_legacy.add(cid)
                    game_id = str(r.get("game_id") or "").strip()
                    if required and game_id and B.newlife_key_kind(game_id) != "legacy_game":
                        raise Error(f"NewLife club {key} has invalid native game ID {game_id!r}.")
                    r["newlife_id"] = key
                    if self.runtime_policy:
                        why = Runtime.hold(r, "country")
                        if why:
                            self.runtime_clubs[key] = why
                    self.clubs[key] = r
            if declared_legacy != legacy_ids:
                raise Error("Historical native club declarations do not match this part.")
            with opener("players.csv") as f:
                for r in csv.DictReader(f):
                    if self.runtime_policy:
                        why = Runtime.hold(r, "Nationality")
                        pid = str(r.get("newlife_id") or "").strip()
                        catalog_key = pid or str(r.get("catalog_hold_key") or "").strip()
                        if (not catalog_key or catalog_key in self._runtime_ids or
                            (pid and (Catalog.decimal(pid) is None or int(pid) <= 0 or str(int(pid)) != pid)) or
                            (not pid and not why)):
                            raise Error("Missing, invalid or duplicate NewLife player identity.")
                        self._runtime_ids.add(catalog_key)
                        if why:
                            self.runtime_players[catalog_key] = why
                        game_id = str(r.get("game_id") or "").strip()
                        if game_id:
                            if (why or not game_id.isdecimal() or int(game_id) <= 0
                                or str(int(game_id)) != game_id or game_id in self._claimed_native):
                                raise Error(f"Held, invalid or duplicate native claim for {r['name']}.")
                            self.native_claims[pid] = game_id
                            self._claimed_native.add(game_id)
                    if r.get("club_id"):
                        cid = Catalog.decimal(r["club_id"])
                        if Catalog.kind(cid, B.CLUB_ID_MAX, Catalog.CLUBS if required else Catalog.LEGACY_CLUBS) not in ("catalog", "legacy_game"):
                            raise Error(f"Unsupported NewLife player club ID {r['club_id']!r}.")
                        r["club_id"] = str(cid)
                        self.squads.setdefault(r["club_id"], []).append(r)
        del self._runtime_ids, self._claimed_native
        if len(versions) > 1:
            raise Error("the parts in this folder are of different versions (%s): keep one version's parts "
                        "only" % ", ".join(sorted(versions)))
        self._find_twins()
        self._settle()

    def require_runtime(self, clubs=(), league=""):
        if not self.requirements:
            return
        if not self.runtime_policy:
            raise Error("Open a Format 2 NewLife catalog with runtime admission data before importing.")
        blocked = {i for i in map(str, clubs) if Runtime.hold(self.clubs.get(i, {}), "country")
                   and i in self.clubs}
        if league:
            blocked.update(i for i, c in self.clubs.items()
                           if c.get("league", "").strip().casefold() == league.strip().casefold()
                           and Runtime.hold(c, "country") and not Runtime.country(c.get("country")))
        if blocked:
            details = "; ".join(f"{self.clubs[i]['name']} ({Runtime.hold(self.clubs[i], 'country')})"
                                for i in sorted(blocked))
            raise Error(f"{league or 'NewLife placement'}: held clubs prevent importing the complete line-up: {details}")

    def eligible(self, row):
        return not self.runtime_policy or not Runtime.hold(row, "Nationality")

    def skipped(self, cid):
        return [[r["name"], Runtime.hold(r, "Nationality")] for r in self.squads.get(cid, [])
                if not self.eligible(r)]

    def runtime_entry(self, entry, cid, skipped):
        if self.runtime_policy:
            entry["newlife_club"] = str(cid)
            entry["newlife_country"] = self.clubs[str(cid)]["country"]
            if skipped:
                entry["newlife_skipped"] = skipped

    def runtime_player(self, ch, row):
        if self.runtime_policy:
            ch["newlife_runtime"] = "1"
            ch["newlife_identity_name"] = row["name"]
            ch["newlife_native"] = str(row.get("game_id") or "").strip()

    def apply_requirements(self, recipe):
        if self.requirements:
            self.require_runtime()
            previous = recipe.get("newlife_requirements") or {}
            recipe["newlife_requirements"] = {key: max(value, previous.get(key, value), key=Catalog.version)
                                              for key, value in self.requirements.items()}
            safety = recipe.setdefault("newlife_safety", {"version": Runtime.VERSION, "players": {},
                                                           "clubs": {}, "native": {}})
            safety["players"].update(self.runtime_players)
            safety["clubs"].update(self.runtime_clubs)
            safety["clubs"].update({i: Runtime.hold(c, "country") for i, c in self.clubs.items()
                                    if Runtime.hold(c, "country")})
            safety["native"].update(self.native_claims)

    def _find_twins(self):
        """the clubs clubs.csv's game_id says are the game's (B56: 1.0 made Avai Futebol Clube a new
        club, 98493; the game has it, Avai FC 2452). A release without the column has none, and
        reads as it always did. Left out: a game id the release has as a club of its own, and one
        two clubs claim.
        A club of the game (in_game 1) with a game_id is one another game numbers differently
        (FL27 gave Tampines 4115 the id 69651): a twin that is off until tables that have its
        game_id, and not its own id, say it is that club (use_tables)"""
        cand, self._renum, swap = {}, set(), {}
        for cid, c in self.clubs.items():
            g = str(c.get("game_id") or "").strip()
            if g.isdigit() and str(int(g)) != cid and str(int(g)) not in self.clubs:
                if c.get("in_game") != "1":
                    cand[cid] = str(int(g))
                elif cid.isdigit():
                    cand[cid] = str(int(g))
                    self._renum.add(cid)
            elif g.isdigit() and str(int(g)) != cid and c.get("in_game") != "1" and _game_names(c)                     and (self.clubs[str(int(g))].get("in_game") == "1" or self.clubs[str(int(g))].get("legacy_native_identity")) and _game_names(self.clubs[str(int(g))]):
                # the game id is a club of the release too, and the names say which one the tables have
                k = str(SWAP_KEY + int(g))
                if k not in self.clubs:
                    cand[cid] = str(int(g))
                    swap[cid] = k
        claims = collections.Counter(cand.values())
        self.twins = {n: g for n, g in cand.items() if claims[g] == 1}
        self._renum &= set(self.twins)
        self._swap = {n: k for n, k in swap.items() if n in self.twins}
        self._twin_off = set(self._renum) | set(self._swap)
        self._twin_rows = {n: self.clubs[n] for n in self.twins}

    def _settle(self):
        """put every twin where it belongs now: under the game's id, a club of the game ("in_game"
        1, "twin" its NewLife id), unless the tables in use have not got that club (use_tables) or
        the world already has the twin as a new club (use_recipe) -- then under its NewLife id, a
        new club, as a release without game_id has it"""
        for n, g in self.twins.items():
            on = n not in self._twin_off and n not in self.held and g not in self.gone
            k = self._swap.get(n)                 # the release's own club at g goes to k meanwhile
            if on and n in self.clubs:
                del self.clubs[n]
                sq = self.squads.pop(n, None)
                if k and g in self.clubs:
                    self.clubs[k] = self.clubs.pop(g)
                    if g in self.squads:
                        self.squads[k] = self.squads.pop(g)
                self.clubs[g] = dict(self._twin_rows[n], in_game="1", twin=n)
                if sq is not None:
                    self.squads[g] = sq
            elif not on and (self.clubs.get(g) or {}).get("twin") == n:
                del self.clubs[g]
                sq = self.squads.pop(g, None)
                if k and k in self.clubs:
                    self.clubs[g] = self.clubs.pop(k)
                    if k in self.squads:
                        self.squads[g] = self.squads.pop(k)
                self.clubs[n] = self._twin_rows[n]
                if sq is not None:
                    self.squads[n] = sq

    def now(self, cid):
        """the id release club cid goes by now: a twin is in clubs under its NewLife id or under the
        game's (_settle), and a league picked before the world changed may hold the other one"""
        cid = str(cid)
        if cid in self.clubs:
            return cid
        for n, k in self._swap.items():           # the club a swapped twin's game id belongs to
            if cid == k and self.twins[n] in self.clubs and not self.clubs[self.twins[n]].get("twin"):
                return self.twins[n]
            if cid == self.twins[n] and k in self.clubs:
                return k
        if cid in self.twins and self.twins[cid] in self.clubs:
            return self.twins[cid]
        return next((n for n, g in self.twins.items() if g == cid and n in self.clubs), cid)

    def use_recipe(self, recipe):
        """a twin the world already has as a new club (its NewLife id in a league's newlife clubs:
        added from a release before 1.5b5, or put in by hand) stays a new club in that world, its id
        as it was, and the game's club does not come in beside it (B56). True when that changed a
        twin's id, so leagues() read before are out of date"""
        placed = {str(i) for x in (recipe or {}).get("leagues") or [] for i in (x.get("newlife") or {}).get("clubs") or []}
        held = {n for n in self.twins if n in placed}
        gone = {str(t) for t in (((recipe or {}).get("newlife_game") or {}).get("replaced") or {})}
        if held == self.held and gone == self.gone:
            return False
        self._unmark()
        self.held, self.gone = held, gone
        self._settle()
        self._mark()
        return True

    def _mark(self):
        """B79: a club of the game whose place in the game the world gave to another club (Bring
        the game's leagues to this season: newlife_game "replaced", Huesca's to Tenerife) is not
        in the game any more: a league of ours takes it as a new club. Before, Update my leagues
        left such clubs out (the Modpack's Primera Federacion went from 20 clubs to 17) or put
        them in as clubs of the game, at the place another club has now"""
        for cid in self.gone:
            c = self.clubs.get(cid)
            if c is not None and c.get("in_game") == "1" and not c.get("twin"):
                c["gone_in_game"] = "1"
                c["in_game"] = "0"

    def _unmark(self):
        for c in self.clubs.values():
            if "gone_in_game" in c:
                c["in_game"] = c.pop("gone_in_game")

    def _unpack(self, sub, name, read):
        d = os.path.join(CACHE, "".join(ch if ch.isalnum() or ch in "._-" else "_"
                                        for ch in str(self.meta.get("version", "0"))), sub)
        path = os.path.join(d, name)
        if not os.path.exists(path):
            os.makedirs(d, exist_ok=True)
            with open(path + ".part", "wb") as f:
                f.write(read())
            os.replace(path + ".part", path)
        return path

    def crest(self, cid):
        """the path of club cid's crest from the release, unpacked, or None"""
        cid = str(cid)
        cid = next((self.twins[n] for n, k in self._swap.items() if k == cid), cid)   # its crest is under its NewLife id
        read = self.crests.get(cid)
        return self._unpack("crests", "%s.png" % cid, read) if read else None

    def league_logo(self, L):
        """the path of league L's logo (from leagues()) from the release, unpacked, or None"""
        read = self.logos.get(tuple(L.get("key") or ()))
        if not read:
            return None
        k = "%s_%s" % L["key"]
        return self._unpack("logos", "".join(ch if ch.isalnum() or ch in "._-" else "_" for ch in k) + ".png", read)

    @property
    def version(self):
        return "%s %s" % (self.meta.get("name", "NewLife Database"), self.meta.get("version", "?"))

    def use_tables(self, info):
        """which clubs are in the game, by the tables in use (info = leaguebuilder.game_info):
        clubs.csv's in_game says the plain game has the club under its NewLife id, and with a
        database mod (UML 2026 v3, Yanis 14.10.) the tables may not have it -- left out, or its
        id given to another club. A club stays "in the game" when the tables have a club under
        its id that is the same one (same_club); the others are new clubs, as any NewLife club
        the game has not got. The release's own answer is kept in "release_in_game". Done once
        per tables folder; info None leaves the release's answer."""
        if info is None or "clubs" not in info:
            return
        tag = info.get("base") or id(info)
        if self.tables == tag:
            return
        self.tables = tag
        self._unmark()
        own = {n: self.clubs.get(self._swap[n]) or self.clubs.get(g) for n, g in self.twins.items() if n in self._swap}
        self._twin_off = {n for n, g in self.twins.items() if not same_club(info, int(g), self._twin_rows[n])
                          or n in self._renum and same_club(info, int(n), self._twin_rows[n])
                          or n in own and own[n] is not None and not own[n].get("twin") and same_club(info, int(g), own[n])}
        self._settle()
        for cid, c in self.clubs.items():
            if c.get("twin"):
                continue                          # a twin's answer is _settle's
            was = c.setdefault("release_in_game", c.get("in_game", ""))
            if was == "1":
                c["in_game"] = "1" if cid.isdigit() and same_club(info, int(cid), c) else "0"
        self._mark()

    def leagues(self, country_of, info=None):
        """[{name, country, clubs: [club id], in_game: [club id], players, strength}] --
        country_of(Country.bin id) gives the country's name; strongest first within a country.
        clubs are the ones a new league makes; in_game the league's clubs the game already has
        (they stay where the game has them) -- the tables info says, when given (use_tables)"""
        self.use_tables(info)
        by, have = {}, {}
        for cid, c in self.clubs.items():
            if c.get("league"):
                key = (c.get("country", ""), c["league"])
                by.setdefault(key, [])
                (have.setdefault(key, []) if c["in_game"] == "1" else by[key]).append(cid)
        out = []
        for (cty, name), ids in by.items():
            best = sorted((P.level(r) for i in ids for r in self.squads.get(i, [])), reverse=True)
            top = best[:11 * len(ids)]
            out.append({"name": name, "key": (cty, name),
                        "country": country_of(cty) if cty.isdigit() else "", "clubs": sorted(ids),
                        "in_game": sorted(have.get((cty, name), [])),
                        "players": sum(min(len(self.squads.get(i, [])), P.SQUAD) for i in ids),
                        "strength": round(sum(top) / float(len(top))) if top else 0})
        return sorted(out, key=lambda L: (L["country"], -L["strength"], L["name"]))

    def squad(self, cid, pick=None, *, runtime=False):
        """the club's best P.SQUAD players, best first: goalkeepers kept to three. pick: the
        newlife_ids of the players the person chose for it (NewLife > Choose the players, mato
        27.10.), those of them the release still has, best first; none of them left -> the best"""
        candidates = self.squads.get(cid, [])
        if runtime:
            candidates = [r for r in candidates if self.eligible(r)]
        if pick:
            want = {str(i).strip() for i in pick}
            mine = [r for r in candidates if str(r.get("newlife_id", "")).strip() in want]
            if mine or (runtime and any(str(r.get("newlife_id") or r.get("catalog_hold_key") or "") in want
                                       for r in self.squads.get(cid, []) if not self.eligible(r))):
                return sorted(mine, key=lambda r: -P.level(r))[:P.SQUAD]
        rows = sorted(candidates, key=lambda r: -P.level(r))
        gk = [r for r in rows if r.get("Registered Position") == "GK"][:3]
        out = gk + [r for r in rows if r.get("Registered Position") != "GK"]
        return sorted(out[:P.SQUAD], key=lambda r: -P.level(r))


def who(r):
    """who a player of the release is, for his change in the recipe: his NewLife id and birth
    date (players.csv). Build keeps a player's id by them when a squad changes (a doubled player
    taken out moved everybody after him a place up, and the ids went with the places: B52, 0.2.4)"""
    return {f: str(r[f]).strip() for f in P.IDENT if str(r.get(f) or "").strip()}


def _num(x):
    try:
        return int(str(x).strip())
    except ValueError:
        return None


def _full_name(a, b):
    """P.same_name, with a first name in full on both sides the same one: the global look-up
    below has no club to narrow it down: "Lucas Ribeiro" is not "Luan Ribeiro" there"""
    if not P.same_name(a, b):
        return False
    wa, wb = [P._letters(w) for w in P._words(a)], [P._letters(w) for w in P._words(b)]
    return not (len(wa) >= 2 and len(wb) >= 2 and min(len(wa[0]), len(wb[0])) > 1
                and wa[0] != wb[0] and sorted(wa) != sorted(wb))


_GAME_IDS = {}


_loose = P.loose_name                    # B421: the looser name of game_twin's second pass


def _close(r, row, cm=3):
    """a release row and a player of the game (lbplayers.Squads.row): one nationality, a year and cm
    centimetres apart at most, the same side of the goalkeeper line (B421)"""
    age, tall, a, t = (_num(x.get(f)) for x in (r, row) for f in ("Age", "Height (cm)"))
    return (None not in (age, tall, a, t) and abs(a - age) <= 1 and abs(t - tall) <= cm
            and str(r.get("Nationality") or "").strip() == str(row.get("Nationality") or "").strip() != ""
            and not P.keeper_side(r.get("Registered Position") or "", row.get("Registered Position") or ""))


def _him(r, g, db, twin):
    """whether player g of the game is the player of release row r: the names fit
    (P.same_player), or game_twin paired the two (B421: its second pass pairs names same_player
    alone does not take, by the club, the nationality, the age and the height)"""
    return P.same_player(r["name"], db.name(int(g))) or twin(r) == str(g)


def game_twin(rel, db, national=()):
    """twin(row) -> the game's id (text) of the player a release row is when the release gives
    none, or "". B102 (David 17.10., JamesNotLike 19.10., Cala79 24.10.): NewLife 1.5b8 names no
    game id for some 1100 players the game has -- Elliot Anderson at Manchester City, the game's
    at Nottingham Forest -- and each became a new player beside the game's, who lost his club and
    was a free agent: 447 such pairs in one world. The same player: the same full name, an age a
    year apart at most (the release's season and the game's), a height 3 cm apart at most, on
    the same side of the goalkeeper line; one player of the game and one row of the release so,
    and nobody the release names by his id. A name and nothing else is too little.

    B421 (11.11.2026, a Reddit report: "many duplicate players", "top players without clubs"):
    the release and the game spell some names apart -- "Marc-Andre ter Stegen" and the game's
    "M. ter Stegen", both at Ajax, "Everton Cebolinha" and "Everton" at Santos -- and each was a
    new player (a new id, a made face) beside the game's, who lost his club: NewLife 1.6b4 on
    FL 2027 had some 230 such pairs. A second pass takes who the first left, by a looser name
    (_loose) and more than the name: the same nationality, the age and the height as above, and
      - the release gives his id in the game, or
      - the game has him at the club the release has him at (one such player there), or
      - the height a centimetre apart at most, a name cut short or with a part left out (not a
        single word, not another first name), and the game's player at no club the release
        leaves alone (national: the national teams' ids -- without them only a player whose
        every team the release has);
    again one player of the game and one row of the release so."""
    if rel.requirements:
        return lambda row: ""  # Format 2 uses producer-corroborated explicit claims only.
    national = frozenset(national or ())
    key = (id(rel), hash(bytes(db.players)), national)   # one release and one set of tables: read once
    if key in _GAME_IDS and _GAME_IDS[key][0] is rel:
        return _GAME_IDS[key][1]
    rows = [r for v in rel.squads.values() for r in v]
    named = {str(_num(r.get("game_id"))) for r in rows if _num(r.get("game_id")) is not None}
    by_surname = collections.defaultdict(list)
    for pid in db.index:
        w = P._words(db.name(pid))
        if w and str(pid) not in named:
            by_surname[P._letters(w[-1])].append(pid)
    show = lambda pid, f: P.E.show(f, P.E.getf(db.players[db.index[pid]:db.index[pid] + P.P_REC], f))
    field = lambda pid, f: _num(show(pid, f))
    sizes = {}

    def size(pid):
        if pid not in sizes:
            sizes[pid] = (field(pid, "Age"), field(pid, "Height (cm)"))
        return sizes[pid]
    found = {}
    for r in rows:
        g = _num(r.get("game_id"))
        if g is not None and g in db.index and P.same_player(r["name"], db.name(g)):
            continue
        w = P._words(r.get("name") or "")
        age, cm = _num(r.get("Age")), _num(r.get("Height (cm)"))
        if not w or age is None or cm is None:
            continue
        # B303: age and height first, read once a player: the name test is the dear one, and on the
        # GUI thread it held the window ten seconds at the first Add to your world
        hit = [p for p in by_surname.get(P._letters(w[-1]), ())
               if size(p)[0] is not None and abs(size(p)[0] - age) <= 1
               and size(p)[1] is not None and abs(size(p)[1] - cm) <= 3
               and _full_name(r["name"], db.name(p))
               and not P.keeper_side(r.get("Registered Position") or "", show(p, "Registered Position"))]
        if len(hit) == 1:
            found[id(r)] = str(hit[0])
    twice = collections.Counter(found.values())
    found = {k: g for k, g in found.items() if twice[g] == 1}
    # B421: the second pass. First the ids the release gives: right when the names fit as before,
    # and also when they fit loosely and the rest says it is him ("Hans Nicolussi Caviglia" with
    # the id of the game's "Nicolussi Caviglia": the id was right and same_player threw it away).
    # An id that names somebody else (the release's ids are FL 2026's, and FL 2027 gave some
    # 1,800 of them to other players) leaves that player free to be found by his name.
    def close(r, p, cm=3):
        """the release row and the game's player: one nationality, a year and cm centimetres apart
        at most, the same side of the goalkeeper line"""
        age, tall = _num(r.get("Age")), _num(r.get("Height (cm)"))
        return (age is not None and tall is not None and size(p)[0] is not None and size(p)[1] is not None
                and abs(size(p)[0] - age) <= 1 and abs(size(p)[1] - tall) <= cm
                and str(r.get("Nationality") or "").strip() == show(p, "Nationality")
                and not P.keeper_side(r.get("Registered Position") or "", show(p, "Registered Position")))

    taken = set(found.values())
    right, by_id = set(), collections.defaultdict(list)
    for r in rows:
        g = _num(r.get("game_id"))
        if g is None or g not in db.index:
            continue
        if P.same_player(r["name"], db.name(g)):
            right.add(str(g))
        elif id(r) not in found and str(g) not in taken and _loose(r["name"], db.name(g)) and close(r, g):
            by_id[g].append(id(r))
    for g, ids in by_id.items():
        if len(ids) == 1 and str(g) not in right:
            found[ids[0]] = str(g)
    taken = set(found.values())
    home = {int(c) for c, row in rel.clubs.items() if str(c).isdigit() and row.get("in_game") == "1"}
    pool = collections.defaultdict(list)
    for pid in db.index:
        if str(pid) in right or str(pid) in taken:
            continue
        nat = show(pid, "Nationality")
        for w in {P._letters(x) for x in P._words(db.name(pid))}:
            if len(w) >= 3:
                pool[(nat, w)].append(pid)
    claims = collections.defaultdict(list)             # game player -> [(row, at his club)]
    for cid, v in rel.squads.items():
        here = int(cid) if str(cid).isdigit() and int(cid) in home else None
        for r in v:
            if id(r) in found:
                continue
            g = _num(r.get("game_id"))
            if g is not None and g in db.index and P.same_player(r["name"], db.name(g)):
                continue
            nat = str(r.get("Nationality") or "").strip()
            cm = _num(r.get("Height (cm)"))
            if not nat or cm is None:
                continue
            fit = []
            for p in {p for w in {P._letters(x) for x in P._words(r.get("name") or "")} for p in pool.get((nat, w), ())}:
                if not close(r, p):
                    continue
                kind = _loose(r["name"], db.name(p))
                if kind:
                    fit.append((p, kind))
            at = [p for p, _k in fit if here is not None and here in db.clubs_of.get(p, ())]
            if len(at) == 1:
                claims[at[0]].append((id(r), True))
            elif not at and len(fit) == 1:
                p, kind = fit[0]
                if (kind in ("same", "part", "initial") and abs(size(p)[1] - cm) <= 1
                        and all(t in home for t in db.clubs_of.get(p, ()) if t not in national)):
                    claims[p].append((id(r), False))
    for p, c in claims.items():
        c = [x for x in c if x[1]] if sum(1 for x in c if x[1]) == 1 else c
        if len(c) == 1:
            found[c[0][0]] = str(p)
    _GAME_IDS.clear()
    _GAME_IDS[key] = (rel, lambda r: found.get(id(r), ""))
    return _GAME_IDS[key][1]


def _game_names(c):
    """the names clubs.csv's game_names gives club row c in the games ("|" between them)"""
    return [n for n in str(c.get("game_names") or "").split("|") if n.strip()]


def same_club(info, tid, c):
    """whether team tid of the tables in use (info = leaguebuilder.game_info) is NewLife club c
    (a clubs.csv row): a club, not a national team, of the release's country, or failing that
    with the release's name (crestmatch's score; the release spells names its own way, R. Madrid
    for Real Madrid CF, and two clubs of the game's MLS are Canadian). With the game's own
    tables every club the release has in the game is the same one.
    A release with game_names (the names the club has in the games, "|" between them; 1.6b3 on)
    asks the name: FL27 gave five ids of FL26 to other clubs of the same country (5181 Meizhou
    Hakka is Liaoning Tieren there), and the country took them for the release's club."""
    if tid not in info["clubs"] or tid in (info.get("national") or ()):
        return False
    known = _game_names(c)
    if known:                                   # the name as it is first: crestmatch has no words in "Athletic Club"
        tn = (info["clubs"][tid][0] or "").strip()
        w = crestmatch.words(tn)
        return any(n.strip().casefold() == tn.casefold() or crestmatch.score(crestmatch.words(n), w) >= crestmatch.MIN_SCORE
                   for n in [c.get("name", "")] + known)
    have = (info.get("club_country") or {}).get(tid)
    if have is not None and str(have) == str(c.get("country", "")).strip():
        return True
    return crestmatch.score(crestmatch.words(c.get("name", "")),
                            crestmatch.words(info["clubs"][tid][0] or "")) >= crestmatch.MIN_SCORE


def regroup(rel, L):
    """league L (rel.leagues) with its clubs split again by rel's in_game (use_tables): a club
    the tables in use have not got goes with the new clubs. A club rel does not know stays
    where it is."""
    both = list(L.get("clubs") or []) + list(L.get("in_game") or [])
    if getattr(rel, "twins", None):                 # B56: a twin by the id it goes by now
        both = [rel.now(i) for i in both]
    game = lambda i: rel.clubs[i].get("in_game") == "1" if i in rel.clubs else i in (L.get("in_game") or [])
    return dict(L, clubs=sorted(i for i in both if not game(i)), in_game=sorted(i for i in both if game(i)))


def game_clubs(L, info=None):
    """the team ids of league L's clubs the game already has (a NewLife club the game has keeps
    the game's id) that can play in a league of ours: all of them without the game's tables
    (info = leaguebuilder.game_info)"""
    return [int(c) for c in L.get("in_game") or [] if info is None or B.game_club_problem(info, int(c)) is None]


def fits(L, info=None):
    """the league's new clubs and the game's own together make a league (GitHub #61: the Swiss
    Super League, 9 new clubs and Basel, Young Boys and Lugano, was refused for 9)"""
    return B.CLUBS_MIN <= len(L["clubs"]) + len(game_clubs(L, info)) <= B.CLUBS_MAX


def unique_name(recipe, name):
    have = {x["name"] for x in recipe["leagues"]}
    if name not in have:
        return name
    n = 2
    while "%s (%d)" % (name, n) in have:
        n += 1
    return "%s (%d)" % (name, n)


PREFIX = {"FC", "FK", "NK", "SK", "HNK", "GNK", "AC", "AS", "SC", "SV", "CD", "CF", "CA", "SD", "UD", "RC",
          "KF", "KS", "MFK", "FCM", "AFC", "CFC", "SSC", "TSV", "VFB", "VFL", "US", "RCD", "IF", "BK", "IK", "OFK", "FSV"}


def abbr(name, taken):
    """a three-letter short name the game takes (A-Z and 0-9), not one taken already: the
    initials when there are three words, else the start of the club's own word (Banik Ostrava
    -> BAN; FC Dukla Prague -> DUK)"""
    words = [B.ascii_letters(w) for w in name.split()]
    words = [w for w in words if w and not w.isdigit()]
    own = [w for w in words if w not in PREFIX] or words or ["CLB"]
    tries = []
    if len(own) >= 3:
        tries.append("".join(w[0] for w in own[:3]))
    tries.append(own[0][:3])
    if len(own) >= 2:
        tries += [own[0][:2] + own[1][0], own[0][0] + own[1][:2]]
    w = own[0]
    tries += [w[0] + w[k] + w[j] for k in range(1, len(w)) for j in range(k + 1, len(w))]
    for t in tries:
        if len(t) == 3 and t not in taken:
            return t
    for n in range(10):
        t = (w + "XX")[:2] + str(n)
        if t not in taken:
            return t
    return (w + "XX")[:2] + "0"


def add_league(recipe, rel, L, legs=2, info=None, custom=False, name=None, more=0, picks=None):
    """put league L (from rel.leagues) in the recipe: a new league with its clubs, every club's
    squad from the release. The whole squad is set: places the release has no player for leave
    the club, down to P.MIN_SQUAD. The league's clubs the game already has take the last places
    as clubs of the game ("game_clubs"): one that plays somewhere in the game still needs the
    club that takes its place there (New clubs, Club of the game). A player the game already
    has (the release's game_id, under the same name in these tables) moves to the club with a
    "join" -- a copy would leave him at his old club as well -- unless his club would drop
    below P.MIN_SQUAD or an earlier league already has him; he keeps his name, face and id and
    takes the release's other fields. A player whose move is refused is left out of the club
    rather than copied, and the prototype player of his place stays instead.
    A prototype player who stays (the release has fewer than P.MIN_SQUAD players for the club)
    is brought to the club's level, a little under its own players (lbplayers.fill_level): the prototype
    is a top club's squad, and a fourth-tier side with eleven of its own had seven of them
    (Risto 04.10.).
    name: the league's name (update_league keeps the one it has), else the release's; more: the
    clubs update_league puts in after (the person's own), counted for the league's size.
    custom: the person changed the league's line-up (clubs left out or brought from other
    leagues); update_league then keeps that line-up instead of the release's.
    picks: {club id: [newlife_id]} -- the players the person chose for a club (Choose the
    players); kept in the league's "newlife" so an update and Put the club in again keep them.
    Returns (the new league's name, players left at their game club for lack of players,
    players left out because another league has them)."""
    if info is not None:
        rel.use_tables(info)
        L = regroup(rel, L)
    elif rel.twins:
        L = regroup(rel, L)
    rel.require_runtime([*L["clubs"], *L.get("in_game", ())], L["name"])
    game = game_clubs(L, info)
    if not B.CLUBS_MIN <= len(L["clubs"]) + len(game) + more <= B.CLUBS_MAX:
        raise Error("%s has %d clubs; a league takes %d to %d" % (L["name"], len(L["clubs"]) + len(game) + more,
                                                                  B.CLUBS_MIN, B.CLUBS_MAX))
    rel.apply_requirements(recipe)
    name = name or unique_name(recipe, L["name"])
    clubs = sorted(L["clubs"], key=lambda i: rel.clubs[i]["name"].lower())
    taken = set()
    abbrs = []
    for i in clubs:
        a = abbr(rel.clubs[i]["name"], taken)
        taken.add(a)
        abbrs.append(a)
    recipe["leagues"].append({"name": name, "country": L["country"], "clubs": len(clubs) + len(game), "legs": legs,
                              "club_names": [rel.clubs[i]["name"] for i in clubs], "club_abbrs": abbrs,
                              "club_kits": [rel.clubs[i].get("home_kit", "") for i in clubs],
                              "club_away_kits": [rel.clubs[i].get("away_kit", "") for i in clubs],
                              "newlife": {"version": rel.meta.get("version", ""), "clubs": [int(i) for i in clubs]}})
    if L.get("key"):
        recipe["leagues"][-1]["newlife"]["key"] = list(L["key"])
    if custom:
        recipe["leagues"][-1]["newlife"]["custom"] = True
    picks = {str(int(i)): [str(p) for p in v] for i, v in (picks or {}).items()
             if v and str(i).isdigit() and str(int(i)) in {str(int(c)) for c in clubs}}
    if picks:
        recipe["leagues"][-1]["newlife"]["picks"] = picks
    crests = [rel.crest(i) for i in clubs]
    if any(crests):
        recipe["leagues"][-1]["club_crests"] = crests
    logo = rel.league_logo(L)
    if logo:
        recipe["leagues"][-1]["logo"] = logo
    if game:
        recipe["leagues"][-1]["game_clubs"] = [_game_entry(info, len(clubs) + j, t) for j, t in enumerate(game)]
    pl = recipe.setdefault("players", {})
    mover, db = _movers(recipe, info, rel)
    proto = db.proto() if db is not None else []
    league_ovr = [P.level(r) for i in clubs for r in rel.squad(i, picks.get(str(int(i))), runtime=True)]
    stayed = elsewhere = 0
    for k, i in enumerate(clubs):
        c, s, e = _club_players(rel, i, mover, proto, league_ovr, picks.get(str(int(i))))
        stayed, elsewhere = stayed + s, elsewhere + e
        pl[P.new_key(name, k)] = c
    # the league's clubs of the game get the release's squad too, as refresh_game_leagues
    # gives it to a league of the game: until 12.10. they kept the game's own (Iker Almena
    # stayed at Hajduk while the release, and the season, had him at Dinamo)
    squads = {t: str(t) for t in game if str(t) in rel.clubs and info and info.get("base")}
    if squads:
        stayed += _game_squads(recipe, rel, info, squads)["stayed"]
    return name, stayed, elsewhere


def link_below_game(recipe, added, parents, countries):
    """B314 (03.11.): a NewLife league went into the world as a top division of its own, so Greek
    Super League 2 had no promotion or relegation with the game's Greek league. added: [(league
    name, its strength)] just put in the recipe; parents: the game's leagues with no league of the
    game below them (shipped_parents); countries: {regulation: country} (game_league_countries).
    The strongest league added for a country goes under its game league, when the country has
    exactly one such league and no league of the recipe is under it already -- a second one there
    would make the two groups of one division (GitHub #98), which is the user's choice on the
    Leagues page, not this one's. The release's own leagues of the game are not added, so the
    league is below. Only under a league of the game: two leagues of the release may be groups of
    one division. Returns [(league name, regulation, game league name)]."""
    taken = set()
    for x in recipe["leagues"]:
        a = x.get("above")
        if a not in (None, ""):
            taken.add(int(a) if str(a).isdigit() else a)
    by_name = {x["name"]: x for x in recipe["leagues"]}
    out = []
    for name, _strength in sorted(added, key=lambda a: -a[1]):
        x = by_name.get(name)
        if not x or x.get("above") not in (None, "") or x.get("exhibition"):
            continue
        under = [(r, n) for r, n in parents if (countries.get(r) or "").split(" (")[0] == x.get("country")]
        if len(under) != 1 or under[0][0] in taken:
            continue
        x["above"] = under[0][0]
        taken.add(under[0][0])
        out.append((name, under[0][0], under[0][1]))
    return out


def _movers(recipe, info, rel=None):
    """(mover, the game's squads or None) for the players of NewLife clubs put in the recipe:
    mover(row) says what happens to the player of a release row (see add_league)"""
    pl = recipe.setdefault("players", {})
    db = P.Squads(info["base"]) if info and info.get("base") else None
    national = (info or {}).get("national") or set()
    twin = game_twin(rel, db, national) if rel is not None and db is not None else (lambda r: "")
    taken = {str(r) for c in pl.values() for r in c.get("join") or []}   # moved by an earlier league
    leaving = collections.Counter()

    def mover(r):
        """("move", the game's id of the player in release row r) when he can come to his NewLife
        club; ("keep", that id) when he is a player of these tables but must stay where he is --
        his game club would drop below P.MIN_SQUAD, or an earlier league already took him; and
        ("copy", None) when he is not a player of these tables and becomes a new player. A row
        that is kept is left out of the NewLife club: copying him would put the same man at two
        clubs, which is the thing the move exists to prevent. The third value says whether a
        kept player is somebody another league already has."""
        if rel is not None and not rel.eligible(r):
            return "keep", None, False
        g = str(r.get("game_id", "")).strip()
        if rel is not None and rel.runtime_policy and g and (
            db is None or not g.isdigit() or int(g) not in db.index or not P.same_player(r["name"], db.name(int(g)))
        ):
            return "skip", g, False
        if db is not None and not (g.isdigit() and int(g) in db.index and P.same_player(r["name"], db.name(int(g)))):
            g = twin(r)                       # B102: the release has no id for him, the game has him
        if db is None or not g.isdigit() or int(g) not in db.index:
            return "copy", None, False
        if not _him(r, g, db, twin):
            return "copy", None, False        # another database: that id is somebody else
        clubs = (info or {}).get("clubs") or {}
        if any(B.special_team((clubs.get(t) or ("",))[0]) for t in db.clubs_of.get(int(g), [])):
            # a legend of the Classic Teams (or an ML default player) is not the namesake playing
            # in a lower league today: Marcelo, Fernandinho and Nene left Monsters / Titans
            # Classics for Brazilian Serie C/D clubs in the Megapack (08.11.)
            return ("skip", g, False) if rel is not None and rel.runtime_policy else ("copy", None, False)
        if g in taken:
            return "keep", g, True            # an earlier league already has him
        old = [t for t in db.clubs_of.get(int(g), []) if t not in national]
        if old and len(db.by_club[old[0]]) - leaving[old[0]] - 1 < P.MIN_SQUAD:
            return "keep", g, False           # his club would have too few players left
        if old:
            leaving[old[0]] += 1
        taken.add(g)
        return "move", g, False

    return mover, db


_NAMES = {}


def stand_in_name(rel, i, n):
    """a name for prototype player n who stays at NewLife club i (the release has too few
    players for it): a first name and a surname of two other players of its league, always the
    same two for the same place, so no "FL P00151" plays in a real club's squad"""
    league = (rel.clubs.get(i) or {}).get("league") or ""
    key = (id(rel), league)
    if key not in _NAMES:
        names = [r.get("name", "").split() for j in sorted(rel.clubs, key=str)
                 if (rel.clubs[j].get("league") or "") == league for r in rel.squad(j, runtime=True)]
        _NAMES[key] = ([x[0] for x in names if len(x) >= 2], [x[-1] for x in names if len(x) >= 2],
                       {" ".join(x) for x in names})
    firsts, lasts, real = _NAMES[key]
    if not firsts:
        return None
    h = int(str(i)) * 131 + n * 7919 if str(i).isdigit() else n * 7919
    for t in range(8):                    # not the name of a real player of the league
        name = "%s %s" % (firsts[(h + t) % len(firsts)], lasts[(h // 7 + 3 + 5 * t) % len(lasts)])
        if name not in real:
            break
    return name


SKILLS = [n for n, _b in P.E.SKILLS]


def release_fields(r, *, explicit_skills=False):
    """Read player edits. Format 2 treats supplied skill zeroes as explicit edits."""
    ch = {f: r[f] for f in P.FIELDS if r.get(f, "") != ""}
    if explicit_skills:
        for s in SKILLS:
            value = ch.get(s)
            if value is None or not str(value).strip():
                ch.pop(s, None)
    elif all(str(ch.get(s, "0")).strip() in ("0", "") for s in SKILLS):
        # Some format 1 releases used all-zero vectors to mean no skill edits.
        for s in SKILLS:
            ch.pop(s, None)
    # Megapack (mato 06.11.): a release with a "shirt" column gives each player his club number
    # (Build keeps every number once in the squad: lbplayers.unique_shirts). A release without
    # one, every NewLife up to 1.6, reads as it did: the numbers come by position
    n = P.given_shirt(r)
    if n:
        ch["shirt"] = str(n)
    return ch


def _club_players(rel, i, mover, proto, league_ovr, pick=None):
    """(the recipe's players entry for NewLife club i, players kept at their game club, players
    left out because another league has them): its squad from the release (the players picked
    for it, when pick), see add_league"""
    rel.require_runtime([i])
    skipped = rel.skipped(i)
    sq = rel.squad(i, pick, runtime=True)
    ed, join = {}, []
    stayed = elsewhere = 0
    for r in sq:
        ch = {"name": r["name"]}              # no order: Build picks the best eleven
        ch.update(release_fields(r, explicit_skills=rel.requirements is not None))
        ch.update(who(r))
        rel.runtime_player(ch, r)
        how, g, other = mover(r)
        if how == "move":
            del ch["name"]                    # the game's spelling stays
            join.append(g)
            ed[g] = ch
        elif how == "skip":
            skipped.append([r["name"], "stale native claim in selected game tables"])
        elif how == "keep":
            # left out: he is somebody the game already has, at a club that cannot spare
            # him or at a NewLife club of an earlier league. The place stays with the
            # prototype player mkplayers made (keep below keeps enough of them: the club
            # never drops under P.MIN_SQUAD), so the club has one real player fewer and no
            # copy of him anywhere.
            if other:
                elsewhere += 1
            else:
                stayed += 1
        else:
            ed[str(len(ed) - len(join))] = ch
    keep = max(len(sq) - len(join), P.MIN_SQUAD - len(join))
    want = P.fill_level([P.level(r) for r in sq], league_ovr)
    for n in range(len(ed) - len(join), keep):              # prototype players who stay
        if n < len(proto) and want is not None and str(n) not in ed:
            ed[str(n)] = P.at_level(proto[n], want)
            name = None if skipped else stand_in_name(rel, i, n)
            if name:
                ed[str(n)]["name"] = name
    c = {"edits": ed}
    rel.runtime_entry(c, i, skipped)
    if join:
        c["join"] = join
    if keep < P.SQUAD:
        c["remove"] = [str(n) for n in range(keep, P.SQUAD)]
    if P.SQUAD != P.SQUAD_MADE:
        c["squad_places"] = P.SQUAD          # 0.2.5: the places this squad was made for (fit_places)
    return c, stayed, elsewhere


def put_club(recipe, rel, x, k, cid, info=None):
    """put NewLife club cid (one the game does not have) in place k of league x, a league of
    the recipe: its name, short name, kits, crest and squad, as add_league gives them, and its
    NewLife id, so Build gives it the world id it keeps (newlife_tids). Whatever was in that
    place goes: a club of the game there (game_clubs) and its player changes (victormican, #83:
    NewLife clubs into the empty places of a league made by hand). Returns (players kept at
    their game club, players left out because another league has them)."""
    rel.use_tables(info)
    rel.use_recipe(recipe)
    if cid not in rel.clubs and cid in rel.twins:
        raise Error("%s is a club of the game: use Club of the game for it" % rel._twin_rows[cid]["name"])
    c = rel.clubs[cid]
    rel.require_runtime([cid])
    n = int(x.get("clubs") or 0)
    if not 0 <= k < n:
        raise Error("%s has no club %d" % (x["name"], k + 1))
    if c.get("in_game") == "1":
        raise Error("%s is a club of the game: use Club of the game for it" % c["name"])

    rel.apply_requirements(recipe)

    def at(key, v, blank=""):
        lst = list(x.get(key) or [])[:n]
        lst += [blank] * (n - len(lst))
        lst[k] = v
        x[key] = lst

    taken = {a for j, a in enumerate(x.get("club_abbrs") or []) if j != k and a}
    at("club_names", c["name"])
    at("club_abbrs", abbr(c["name"], taken))
    at("club_kits", c.get("home_kit", ""))
    at("club_away_kits", c.get("away_kit", ""))
    crest = rel.crest(cid)
    if crest or x.get("club_crests"):
        at("club_crests", crest, None)
    nl = x.setdefault("newlife", {})
    at_nl = list(nl.get("clubs") or [])[:n]
    nl["clubs"] = at_nl + [0] * (n - len(at_nl))     # 0 = not a NewLife club, as project.py pads
    nl["clubs"][k] = int(cid)
    gc = [e for e in x.get("game_clubs") or [] if int(e.get("at", -1)) != k]
    if gc:
        x["game_clubs"] = gc
    else:
        x.pop("game_clubs", None)
    pl = recipe.setdefault("players", {})
    mover, db = _movers(recipe, info, rel)
    proto = db.proto() if db is not None else []
    mates = [j for j, y in rel.clubs.items() if y.get("league") and y.get("league") == c.get("league")]
    league_ovr = [P.level(r) for j in mates for r in rel.squad(j)]
    entry, stayed, elsewhere = _club_players(rel, cid, mover, proto, league_ovr, picks_of(x, cid))
    pl[P.new_key(x["name"], k)] = entry
    return stayed, elsewhere


def picks_of(x, cid):
    """the players chosen for NewLife club cid of league x of the recipe (newlife_ids), or None:
    the best ones"""
    v = ((x.get("newlife") or {}).get("picks") or {}).get(str(int(cid)) if str(cid).isdigit() else str(cid))
    return list(v) if v else None


def placed(recipe, rel, cid):
    """(league x of the recipe, place k) that has NewLife club cid, or (None, None)"""
    ids = {str(cid), str(rel.now(cid))} | ({rel.twins[str(cid)]} if str(cid) in rel.twins else set())
    for x in recipe.get("leagues") or []:
        for k, i in enumerate((x.get("newlife") or {}).get("clubs") or []):
            if i and str(i) in ids:
                return x, k
    return None, None


def repick(recipe, rel, x, k, pick, info=None):
    """give NewLife club in place k of league x the players pick (newlife_ids; None: the best
    ones again) and its squad from the release anew -- its name, kits, crest and the rest stay,
    and so does what the Players page set by hand for a player who stays (a linked face), the
    manager's portrait and the stadium. Returns (players kept at their game club, players left
    out because another league has them)."""
    rel.use_tables(info)
    rel.use_recipe(recipe)
    nl = x.setdefault("newlife", {})
    cid = rel.now(str(nl["clubs"][k]))
    if cid not in rel.clubs or rel.clubs[cid].get("in_game") == "1":
        raise Error("%s: only a new club's players can be chosen" % x["club_names"][k])
    rel.require_runtime([cid])
    rel.apply_requirements(recipe)
    own = str(int(nl["clubs"][k]))
    picks = dict(nl.get("picks") or {})
    if pick:
        picks[own] = [str(p) for p in pick]
    else:
        picks.pop(own, None)
    if picks:
        nl["picks"] = picks
    else:
        nl.pop("picks", None)
    pl = recipe.setdefault("players", {})
    key = P.new_key(x["name"], k)
    old = pl.pop(key, None) or {}
    mine = [(n, ch) for n, ch in (old.get("edits") or {}).items() if set(ch) - RELEASE_FIELDS]
    mover, db = _movers(recipe, info, rel)
    proto = db.proto() if db is not None else []
    c = rel.clubs[cid]
    mates = [j for j, y in rel.clubs.items() if y.get("league") and y.get("league") == c.get("league")]
    league_ovr = [P.level(r) for j in mates for r in rel.squad(j)]
    entry, stayed, elsewhere = _club_players(rel, cid, mover, proto, league_ovr, picks_of(x, own))
    entry.update({f: old[f] for f in ("coach_portrait", "stadium") if old.get(f)})
    _keep_by_hand(entry, mine)
    pl[key] = entry
    return stayed, elsewhere


def emptied(recipe, x, start=0):
    """places of league x from `start` on that hold a NewLife club but no squad -- what a league
    made smaller and then bigger again keeps (B249: the squads went with drop_league, the names
    and NewLife ids stayed, and Build gave those clubs numbered stand-in players)"""
    nl = list((x.get("newlife") or {}).get("clubs") or [])
    pl = recipe.get("players") or {}
    n = int(x.get("clubs") or 0)
    return [k for k in range(start, min(n, len(nl)))
            if str(nl[k]).isdigit() and int(nl[k]) and not pl.get(P.new_key(x["name"], k))]


def refill(recipe, rel, x, places, info=None):
    """put the NewLife clubs of these places of league x in again from rel, with their squads
    (B249); a club rel has not got, or one that is the game's now, is left as it is. Returns the
    names of the clubs refilled."""
    nl = list((x.get("newlife") or {}).get("clubs") or [])
    done = []
    for k in places:
        cid = str(nl[k])
        if cid not in rel.clubs:
            continue
        try:
            put_club(recipe, rel, x, k, cid, info)
        except Error:
            continue
        done.append(x["club_names"][k])
    return done


def _version_key(v):
    """"1.5b7" -> (1, 5, 0, 7); a final "1.5" -> (1, 5, 1, 0), so it sorts after its betas; None when it
    does not read as a version"""
    m = re.match(r"^\s*v?(\d+)(?:\.(\d+))?(?:\.(\d+))?\s*(?:(b|beta|rc)\s*(\d*))?\s*$", str(v), re.I)
    if not m:
        return None
    nums = tuple(int(g or 0) for g in m.group(1, 2, 3))
    return nums + ((0, int(m.group(5) or 0)) if m.group(4) else (1, 0))


def outdated(recipe, rel):
    """the recipe's leagues added from an older version of the NewLife Database than rel's (B251: a
    league from a newer one, e.g. a 1.5b8 pack with the public 1.5b7 loaded, is not offered a downgrade);
    a version that does not read as one counts as older when it differs, as before"""
    v = str(rel.meta.get("version", ""))
    cur = _version_key(v)

    def older(w):
        w = str(w)
        if w == v:
            return False
        k = _version_key(w)
        return k is None or cur is None or k < cur
    return [x for x in recipe["leagues"] if (x.get("newlife") or {}).get("version") and older(x["newlife"]["version"])]


def resized(recipe, rel):
    """the recipe's leagues of rel's NewLife version whose squads were made for another number of
    places than the world has now (World options > Players per new club, 0.2.5): Update my leagues
    takes them again at the new size. Build meanwhile keeps them at the size they were made
    (lbplayers.fit_places), never with prototype players in the places they did not know"""
    v = str(rel.meta.get("version", ""))
    pl = recipe.get("players") or {}
    out = []
    for x in recipe["leagues"]:
        nl = x.get("newlife") or {}
        if not nl.get("clubs") or str(nl.get("version", "")) != v:
            continue
        made = {int((pl.get(P.new_key(x["name"], k)) or {}).get("squad_places") or P.SQUAD_MADE)
                for k in range(len(nl["clubs"]))}
        if made != {P.SQUAD}:
            out.append(x)
    return out


def to_update(recipe, rel, info=None):
    """outdated, resized and lost together, in the recipe's order"""
    ids = {id(x) for x in outdated(recipe, rel) + resized(recipe, rel) + lost(recipe, rel, info)}
    return [x for x in recipe["leagues"] if id(x) in ids]


def _from_cache(path):
    """a crest or logo the release gave (unpacked to CACHE), not one the person picked"""
    try:
        return os.path.normcase(os.path.abspath(path)).startswith(os.path.normcase(os.path.abspath(CACHE)))
    except (TypeError, ValueError):
        return False


# every list a league keeps per place (modstudio.project.Project.PLACE_LISTS)
PLACE_LISTS = (("club_names", ""), ("club_abbrs", ""), ("club_crests", None), ("club_coaches", ""),
               ("club_coach_countries", ""),
               ("club_formations", ""), ("club_ids", ""), ("club_kits", ""), ("club_away_kits", ""),
               ("kit_folders", ""), ("club_zones", ""), ("parent_clubs", ""))
# per place of a league: what the person set, which an update keeps for the same club (and a
# league package's Kit Server folder, which belongs to its club, not to the place: 14.10.)
KEEP_LISTS = (("club_coaches", ""), ("club_coach_countries", ""), ("club_formations", ""), ("club_ids", ""),
              ("kit_folders", ""), ("club_zones", ""), ("parent_clubs", ""))
# what an update takes from the release (and KEEP_LISTS put back club by club)
FRESH = ("club_names", "club_abbrs", "club_crests", "club_kits", "club_away_kits", "game_clubs", "newlife",
         "clubs") + tuple(k for k, _e in KEEP_LISTS)


def keeps_lineup(x):
    """what an update does with league x's clubs unless told: keep the line-up the person made
    (custom), take the release's (a league added whole in 0.1.8 on), and keep it for a league
    added before 0.1.8 -- nothing says whether its clubs were picked by hand"""
    nl = x.get("newlife") or {}
    return bool(nl.get("custom")) or not nl.get("key")


def lineup(rel, x, rows, keep=None):
    """(the league of rel league x of the recipe is, the clubs it gets: E with "clubs" and
    "in_game") -- the release's line-up for it, or x's own clubs still in rel when keep
    (keeps_lineup(x) when None). Error when rel has no such league."""
    nl = x["newlife"]
    old_nl = [str(i) for i in nl.get("clubs") or []]
    gc_old = [str(e["id"]) for e in x.get("game_clubs") or []]
    by_key = {tuple(L["key"]): L for L in rows}
    k = tuple(nl.get("key") or ())
    if k not in by_key:              # added before 0.1.8: the league most of its clubs are in now
        votes = collections.Counter((rel.clubs[i].get("country", ""), rel.clubs[i].get("league", ""))
                                    for i in old_nl + gc_old if i in rel.clubs)
        k = next((v for v, _c in votes.most_common() if v in by_key), None)
    if k is None:
        raise Error("%s: NewLife %s has no league with its clubs" % (x["name"], rel.meta.get("version", "")))
    E = dict(by_key[k])
    if keeps_lineup(x) if keep is None else keep:
        # B324: a club of the game the tables in use have not got (FL27 has no Wisla Krakow,
        # 1695, nor 59 other clubs of FL26) is a new club of the release now (use_tables)
        gone = [g for g in gc_old if g in rel.clubs and rel.clubs[g].get("in_game") != "1"]
        E["clubs"] = sorted(i for i in old_nl + gone if i in rel.clubs and rel.clubs[i].get("in_game") != "1")
        E["in_game"] = sorted(g for g in gc_old if g not in gone)
    return by_key[k], E


def lost(recipe, rel, info):
    """the recipe's NewLife leagues with a club of the game the tables in use have not got and
    the release has as a club of its own (B324, Risto 05.11.: a world made with FL26 on FL27,
    which has no Wisla Krakow, 1695): Update my leagues makes it a new club"""
    if info is None or "clubs" not in info:
        return []
    rel.use_tables(info)
    return [x for x in recipe["leagues"] if x.get("newlife")
            and any(int(e["id"]) not in info["clubs"] and str(e["id"]) in rel.clubs
                    and rel.clubs[str(e["id"])].get("in_game") != "1" for e in x.get("game_clubs") or [])]


RELEASE_FIELDS = set(P.FIELDS) | {"name", "newlife_runtime", "newlife_native", "newlife_identity_name"} | set(P.IDENT)   # what a squad from the release sets: the rest is by hand


def _keep_by_hand(c, mine):
    """what the Players page set by hand (a linked face, a portrait...: fields the release does
    not give) back on the players who are still at the club after an update: a player of the
    game by his id, one the release adds by his name (#111, 07.10.: Update my leagues took the
    faces people had linked)"""
    ed = c.get("edits") or {}
    for k, ch in mine:
        hand = {f: v for f, v in ch.items() if f not in RELEASE_FIELDS}
        if k in ed and (k.isdigit() and int(k) >= P.SQUAD):
            ed[k].update(hand)                   # a player of the game: his id is the key
            continue
        if not ch.get("name"):
            continue
        m = next((x for x, e in ed.items() if P.same_name(e.get("name", ""), ch["name"])), None)
        if m is not None:
            ed[m].update(hand)


def _movement_update_conflicts(recipe, league, old_game, new_game, new_nl):
    """Movement endpoints removed by a NewLife update must be repointed, never retargeted."""
    import membership
    out = []
    for n, move in enumerate((recipe.get(membership.FIELD) or {}).get("movements") or [], 1):
        source = move.get("from") or {}
        if source.get("kind") != "ours" or source.get("league") != league:
            continue
        club = move.get("club") or {}
        if club.get("kind") == "game" and int(club.get("id", -1)) in old_game - new_game:
            out.append("membership movement %d: game club %s is no longer in %s after the NewLife "
                       "Update; repoint the movement before updating"
                       % (n, club.get("id"), league))
        elif club.get("kind") == "newlife" and str(club.get("id")) not in new_nl:
            out.append("membership movement %d: NewLife club %s is no longer in %s after the "
                       "NewLife Update; repoint the movement before updating"
                       % (n, club.get("id"), league))
    return out


def update_league(recipe, rel, x, rows, info=None, keep=None):
    if not (recipe.get("membership") or {}).get("movements"):
        return _update_league(recipe, rel, x, rows, info, keep)
    # Stage an active batch's update. Keep other league objects stable for the caller's update list.
    idx = recipe["leagues"].index(x)
    work = copy.deepcopy({k: v for k, v in recipe.items() if k != "leagues"})
    work["leagues"] = list(recipe["leagues"])
    work["leagues"][idx] = copy.deepcopy(x)
    try:
        result = _update_league(work, rel, work["leagues"][idx], rows, info, keep)
    except Exception:
        rel.use_recipe(recipe)
        raise
    recipe.clear()
    recipe.update(work)
    rel.use_recipe(recipe)
    return result


def _update_league(recipe, rel, x, rows, info, keep):
    """bring league x of the recipe (added from another NewLife version) to release rel, in its
    place: the release's clubs and squads for it -- the clubs the league has in rel, or x's own
    line-up when keep (see lineup) -- and everything else of the league as it was: its name,
    division, format, European places, cups and the rest. A club that stays keeps its manager,
    formation, id, a crest picked by hand, its manager's portrait and its stadium; a club of the
    game keeps what was set for it. rows = rel.leagues(...).
    Returns (the league's name, players left at their game club, players another league has,
    [notes])."""
    rel.use_tables(info)
    rel.use_recipe(recipe)
    nl = x["newlife"]
    name, idx = x["name"], recipe["leagues"].index(x)
    old_n = int(x.get("clubs") or 0)
    old_nl = [str(i) for i in nl.get("clubs") or []]
    gc_old = {str(e["id"]): e for e in x.get("game_clubs") or []}
    notes = []
    _L, E = lineup(rel, x, rows, keep)
    rel.require_runtime([*E["clubs"], *E.get("in_game", ())], _L["name"])
    active_membership = bool((recipe.get("membership") or {}).get("movements"))
    if not active_membership:
        rel.apply_requirements(recipe)
    keep = keeps_lineup(x) if keep is None else keep
    others = {str(i) for y in recipe["leagues"] if y is not x for i in (y.get("newlife") or {}).get("clubs") or []}
    others |= {str(e["id"]) for y in recipe["leagues"] if y is not x for e in y.get("game_clubs") or []}
    clash = [i for i in E["clubs"] + E["in_game"] if i in others]
    if clash:
        notes.append("%s: %s stay in the league they are in already" % (
            name, ", ".join(rel.clubs[i]["name"] if i in rel.clubs else i for i in clash)))
        E["clubs"] = [i for i in E["clubs"] if i not in clash]
        E["in_game"] = [i for i in E["in_game"] if i not in clash]

    incoming_game = game_clubs(E, info)
    conflicts = _movement_update_conflicts(
        recipe, name, {int(i) for i in gc_old}, set(incoming_game),
        {str(i) for i in E["clubs"]})
    if conflicts:
        raise Error("\n".join(conflicts))

    # by club: ("n", NewLife id), ("g", the game's id) or ("o", place) for a club of the
    # builder's own the person put in the league, which stays as it is
    who = {}
    for j in range(old_n):
        g = next((i for i, e in gc_old.items() if int(e.get("at", -1)) == j), None)
        i = old_nl[j] if j < len(old_nl) else ""
        is_nl = i in rel.clubs or B.newlife_key_kind(i) in ("catalog", "swap")
        who[j] = ("g", g) if g else ("n", i) if is_nl else ("o", j)
    own = [j for j in range(old_n) if who[j][0] == "o"]
    total = len(E["clubs"]) + len(incoming_game) + len(own)
    if not B.clubs_min(E) <= total <= B.CLUBS_MAX:
        raise Error("%s would have %d clubs with NewLife %s; a league takes %d to %d" % (
            name, total, rel.meta.get("version", ""), B.clubs_min(E), B.CLUBS_MAX))
    future = ({("n", str(i)) for i in E["clubs"]}
              | {("o", j) for j in own} | {("g", str(i)) for i in incoming_game})

    def club_ref(r):                 # "league/place" of this league -> who, else r as it is
        lg, _s, j = r.rpartition("/") if isinstance(r, str) else ("", "", "")
        return who.get(int(j)) if lg == name and j.isdigit() else r
    cups = [(c, [club_ref(r) for r in c.get("clubs") or []]) for c in recipe.get("preseason_cups") or []]
    first_refs = []
    explicit = recipe.get("europe_first") if active_membership else None
    for key, refs in (explicit or {}).items():
        mapped = []
        for ref in refs or []:
            w = club_ref(ref)
            if isinstance(w, tuple) and w not in future:
                raise Error("%s: first-season club %r is no longer available after NewLife %s; "
                            "repoint or remove it before updating"
                            % (name, ref, rel.meta.get("version", "")))
            mapped.append(w)
        first_refs.append((key, mapped))
    if active_membership:
        rel.apply_requirements(recipe)
    pl = recipe.setdefault("players", {})
    own_vals = {j: {key: (list(x.get(key) or []) + [e] * old_n)[j] for key, e in PLACE_LISTS} for j in own}
    own_pl = {j: pl.get(P.new_key(name, j)) for j in own}
    kept, by_hand = {}, {}
    for j, w in who.items():
        if w[0] == "o":
            continue
        d = {key: (list(x.get(key) or []) + [e] * old_n)[j] for key, e in KEEP_LISTS}
        crest = (list(x.get("club_crests") or []) + [None] * old_n)[j]
        if crest and not _from_cache(crest):
            d["club_crests"] = crest
        c = pl.get(P.new_key(name, j)) or {}
        d.update({f: c[f] for f in ("coach_portrait", "stadium") if c.get(f)})
        kept[w] = d
        mine = [(k, ch) for k, ch in (c.get("edits") or {}).items() if set(ch) - RELEASE_FIELDS]
        if mine:
            by_hand[w] = mine

    for key in [key for key in pl if key.rpartition("/")[0] == name]:
        del pl[key]
    for g in gc_old:                 # the release's squads of its clubs of the game: add_league gives them again
        if (pl.get(g) or {}).get("newlife_game"):
            del pl[g]
    for c in pl.values():            # players other clubs took from this league's old squads
        if c.get("join"):
            c["join"] = [r for r in c["join"] if str(r).rpartition("/")[0].rpartition("/")[0] != name]

    recipe["leagues"].pop(idx)
    try:
        got, stayed, elsewhere = add_league(recipe, rel, E, legs=x.get("legs", 2), info=info,
                                            custom=bool(keep), name=name, more=len(own), picks=nl.get("picks"))
    except Exception:
        recipe["leagues"].insert(idx, x)
        raise
    y = recipe["leagues"].pop()
    place = {}
    z = {f: v for f, v in x.items() if f not in FRESH}
    z.update({f: v for f, v in y.items() if f not in ("name", "legs", "logo", "country")})
    if y.get("logo") and not (x.get("logo") and not _from_cache(x["logo"])):
        z["logo"] = y["logo"]
    for e in z.get("game_clubs") or []:
        e.update({f: v for f, v in gc_old.get(str(e["id"]), {}).items() if f not in ("at", "id")})
    n = int(z["clubs"])
    pos = len(z["newlife"]["clubs"])     # the person's own clubs: after the NewLife ones, before the game's
    for j in own:
        for key, e in PLACE_LISTS:
            lst = list(z.get(key) or [])
            lst = lst[:n] + [e] * (n - len(lst))
            lst.insert(pos, own_vals[j][key])
            if any(v not in ("", None) for v in lst):
                z[key] = lst
            else:
                z.pop(key, None)
        for e in z.get("game_clubs") or []:
            if int(e["at"]) >= pos:
                e["at"] = int(e["at"]) + 1
        for m in range(n - 1, pos - 1, -1):
            if P.new_key(got, m) in pl:
                pl[P.new_key(got, m + 1)] = pl.pop(P.new_key(got, m))
        if own_pl[j]:
            pl[P.new_key(got, pos)] = own_pl[j]
        n += 1
        z["clubs"] = n
        place[("o", j)] = pos
        pos += 1
    place = dict(place)
    place.update({("n", str(i)): j for j, i in enumerate(z["newlife"]["clubs"])})
    place.update({("g", str(e["id"])): int(e["at"]) for e in z.get("game_clubs") or []})
    import membership
    for move in ((recipe.get(membership.FIELD) or {}).get("movements") or []):
        club = move.get("club")
        if not (isinstance(club, dict) and club.get("kind") == "ours" and club.get("league") == name):
            continue
        w = who.get(int(club.get("place", -1)))
        if w and w[0] == "o" and w in place:
            club["place"] = place[w]
        # A game or NewLife club referenced as "ours" is left unchanged so planning reports the
        # wrong identity; Update never silently changes it to another club.
    for w, d in kept.items():
        j = place.get(w)
        if j is None:
            continue
        for key, v in d.items():
            if key in ("coach_portrait", "stadium"):
                pl.setdefault(P.new_key(got, j), {})[key] = v
            elif v not in ("", None):
                lst = list(z.get(key) or [])
                z[key] = lst + [None if key == "club_crests" else ""] * (n - len(lst))
                z[key][j] = v
    for w, mine in by_hand.items():
        j = place.get(w)
        if j is not None:
            _keep_by_hand(pl.get(P.new_key(got, j)) or {}, mine)
    for c, refs in cups:
        c["clubs"] = [r if not isinstance(r, tuple) else "%s/%d" % (got, place[r])
                      for r in refs if r is not None and (not isinstance(r, tuple) or r in place)]
    if first_refs:
        first = dict(recipe.get("europe_first") or {})
        for key, refs in first_refs:
            first[key] = [r if not isinstance(r, tuple) else "%s/%d" % (got, place[r])
                          for r in refs if r is not None and (not isinstance(r, tuple) or r in place)]
        recipe["europe_first"] = first
    if n != old_n:
        sp = z.get("split")
        if sp and z.get("apertura"):
            sp["groups"] = [n]
        elif sp and sp.get("groups"):
            sp["groups"] = list(sp["groups"])
            sp["groups"][-1] = int(sp["groups"][-1]) + n - old_n
        notes.append("%s now has %d clubs (it had %d): check its European places and promotion" % (got, n, old_n))
    recipe["leagues"].insert(idx, z)
    return got, stayed, elsewhere, notes


# ---- the game's own leagues, brought to the release's season (0.1.8) ----
#
# The release lists the clubs of the game's leagues as they line up in its season: who went up,
# who went down, and every squad with the game's player ids. Bringing a game league to it takes
# three things, none of which changes how many clubs any competition of the game has:
#   - a club that went up or down between two leagues of the game swaps places with one going
#     the other way (edits.swaps, as Game's leagues and clubs > Swap does: every entry, the cup
#     and a continental place too);
#   - a club that went down out of the game's world (to League One, say) hands its place to a
#     club the release brings up that the game has not got: the game's club takes that club's
#     name, short name, crest and squad (edits.clubs and its players entry);
#   - every club of the league gets the release's squad: players of the game join it from their
#     old club ("join"), players the game has not got are added ("add"), the rest leave
#     ("remove"), and everyone's abilities come from the release ("edits").
# What it did is kept in recipe["newlife_game"], so doing it again (a newer release) or undoing
# it takes back exactly that and nothing a person set by hand.

MATCH = 0.5          # a release league is a game league when it holds this share of its clubs
MATCH_LOW = 0.25     # ... or this share, when the two are each other's best match: the game's
                     # Brasileirao Serie B keeps only 6 of its 20 clubs in the release's Serie B
                     # (the game's line-up is years old), and "Bring the game's leagues" left it
                     # out, as if the game had no Serie B (Vicentico, 14.10.)


def _game_entry(info, at, tid):
    """a club of the game in a NewLife league; one whose only places are continental keeps them,
    so nobody has to take its place (GitHub #82: Ludogorets in the Europa League stopped the Build)"""
    e = {"at": at, "id": tid}
    if info is not None and B.game_club_where(info, int(tid)) and not B.game_club_where(info, int(tid), True):
        e["keep"] = True
    return e


def _game_targets(rel, info):
    """({game league cid: release league}, {team id: cid of the game league the release puts it
    in}) for the game's leagues the release has -- by the clubs the tables in use have, not the
    plain game's (use_tables)"""
    rows = rel.leagues(str, info)
    match, target = {}, {}
    leagues = [(cid, set(ts)) for _r, cid, _n, ts in B.game_leagues(info["base"]) if cid not in info["friendly_cids"]]
    for cid, ts in leagues:
        best = max(rows, key=lambda L: len(ts & {int(x) for x in L["in_game"]}), default=None)
        if best is None:
            continue
        n = len(ts & {int(x) for x in best["in_game"]})
        if n >= MATCH * len(ts):
            match[cid] = best
        elif n >= max(MATCH_LOW * len(ts), 3):
            # the release league's clubs of the game sit in this game league more than in any
            # other, and no other game league holds more of them: the two are the same league
            have = {int(x) for x in best["in_game"]}
            if all(len(have & ts2) <= n for cid2, ts2 in leagues if cid2 != cid):
                match[cid] = best
    for cid, L in match.items():
        for t in L["in_game"]:
            target[int(t)] = cid
    return match, target


def _refresh_record(recipe):
    r = recipe.get("newlife_game") or {}
    return {"version": r.get("version", ""), "swaps": [[int(a) for a in p] for p in r.get("swaps") or []],
            "replaced": {int(k): v for k, v in (r.get("replaced") or {}).items()},
            "clubs": [int(t) for t in r.get("clubs") or []]}


def _hand_clubs(recipe):
    """team ids the recipe already changes by hand: clubs of a new league, swaps and renames of
    its own, and clubs whose players it changes"""
    mine = _refresh_record(recipe)
    used = set()
    for x in recipe.get("leagues") or []:
        for e in x.get("game_clubs") or []:
            used.add(int(e["id"]))
            if e.get("swap") not in (None, "") and not isinstance(e.get("swap"), dict):
                used.add(int(e["swap"]))
    for p in (recipe.get("edits") or {}).get("swaps") or []:
        if [int(a) for a in p] not in mine["swaps"]:
            used |= {int(a) for a in p}
    used |= {int(k) for k in ((recipe.get("edits") or {}).get("clubs") or {}) if int(k) not in mine["replaced"]}
    for k, c in (recipe.get("players") or {}).items():
        if k.isdigit() and not c.get("newlife_game") and any(c.get(f) for f in ("edits", "join", "add", "remove")):
            used.add(int(k))
    return used


def game_league_plan(recipe, rel, info):
    """[{cid, name, release, swaps: [(team id, team id it swaps with)], replace: [(team id,
    release club id)], clubs: [team id], notes: [...]}], one per game league the release has:
    what refresh_game_leagues does to it (clubs: the team ids that get the release's squad).
    A club of the game the release has under a NewLife id (clubs.csv game_id, B56) is that club of
    the game here: it stays in its place, gets its squad and is not taken for a club gone down"""
    # B79: made as refresh_game_leagues makes it, after what an earlier refresh did is undone (a
    # club whose place that refresh gave away counts as the game's again); rel then as it was
    rel.use_recipe(dict(recipe, newlife_game=None))
    try:
        return _game_league_plan(recipe, rel, info)
    finally:
        rel.use_recipe(recipe)


def _game_league_plan(recipe, rel, info):
    match, target = _game_targets(rel, info)
    league_of = {}
    for _r, c, _n, ts in B.game_leagues(info["base"]):
        for t in ts:
            league_of.setdefault(t, c)
    used = _hand_clubs(recipe)
    moving = collections.defaultdict(list)          # (from league, to league) -> clubs
    for t, c in sorted(target.items()):
        cur = league_of.get(t)
        if cur in match and cur != c and t not in used:
            moving[(cur, c)].append(t)
    swaps = {}
    for (a, b), ts in sorted(moving.items()):
        for x, y in zip(ts, moving.get((b, a), [])):
            if x not in swaps and y not in swaps:
                swaps[x], swaps[y] = y, x
    out = []
    for cid, L in sorted(match.items(), key=lambda kv: info["comp_names"].get(kv[0], "")):
        ts = next(tt for _r, c, _n, tt in B.game_leagues(info["base"]) if c == cid)
        p = {"cid": cid, "name": info["comp_names"].get(cid, str(cid)), "release": L["name"],
             "swaps": [], "replace": [], "clubs": [], "notes": []}
        p["swaps"] = [(t, swaps[t]) for t in ts if t in swaps]
        down = [t for t in ts if target.get(t) != cid and t not in swaps and t not in used]
        # a twin the world has as a new club already (use_recipe) does not take a place here too
        new = [c for c in L["clubs"] if c in rel.clubs and c not in rel.held]
        p["replace"] = list(zip(down, new))
        # B137: the clubs that stay for the places this season's league lacks (the game's Ligue 2
        # has 20, the real one 18), by name in the window: a NewLife league that has them too
        # stops Build with "plays in"
        p["stay"] = down[len(new):]
        if len(down) > len(new):
            p["notes"].append("%d club(s) the release has elsewhere stay: no club comes up in their place"
                              % (len(down) - len(new)))
        if len(new) > len(down):
            p["notes"].append("%d club(s) the release has in this league find no place: the league keeps "
                              "its %d clubs" % (len(new) - len(down), len(ts)))
        hand = [t for t in ts if t in used]
        if hand:
            p["notes"].append("%d club(s) your world already changes by hand are left as they are" % len(hand))
        p["clubs"] = [t for t in ts if target.get(t) == cid and t not in used] + [y for _x, y in p["swaps"]]
        out.append(p)
    return out


BRING_RESULT_KEYS = ("edits", "players", "newlife_game", "newlife_requirements", "newlife_safety")
BRING_KEYS = (*BRING_RESULT_KEYS, "membership")      # inputs to the background Bring copy


def bring_start(recipe):
    """what the recipe has when Bring the game's leagues starts (see take_bring)"""
    edits = recipe.get("edits") or {}
    return {"players": set(recipe.get("players") or {}),
            "edits": {(kind, key) for kind, d in edits.items() if isinstance(d, dict) for key in d}}


def take_bring(recipe, work, start):
    """put what Bring the game's leagues made of the recipe (work: its copy of BRING_KEYS) in the
    recipe. Bring works in the background (minutes on the Modpack), and the window stays open: a
    league added on the NewLife page meanwhile kept its place, but its squads went with the copy
    (B260, gianito9 27.10.: four NewLife leagues of a Modpack world with only FL P players). What
    was put in the recipe after bring_start (start) and that Bring did not set itself stays."""
    for k in BRING_RESULT_KEYS:
        cur, new = recipe.get(k), work.get(k)
        if k == "newlife_safety" and cur:
            new = cur if new is None else {
                "version": Runtime.VERSION,
                **{name: {**cur[name], **new[name]} for name in ("players", "clubs", "native")},
            }
        elif k == "newlife_requirements" and cur:
            new = {key: max(value, (new or {}).get(key, value), key=Catalog.version)
                   for key, value in cur.items()}
        elif k == "players" and cur:
            new = {} if new is None else new
            for key, v in cur.items():
                if key not in start["players"] and key not in new:
                    new[key] = v
        elif k == "edits" and cur:
            new = {} if new is None else new
            for kind, d in cur.items():
                if not isinstance(d, dict):
                    continue
                for key, v in d.items():
                    if (kind, key) not in start["edits"] and key not in (new.get(kind) or {}):
                        new.setdefault(kind, {})[key] = v
        if new is None:
            recipe.pop(k, None)
        else:
            recipe[k] = new


def undo_game_leagues(recipe):
    """take back what refresh_game_leagues did (recipe["newlife_game"]); True when there was any"""
    if not recipe.get("newlife_game"):
        return False
    r = _refresh_record(recipe)
    ed = recipe.get("edits") or {}
    if r["swaps"] and ed.get("swaps"):
        ed["swaps"] = [p for p in ed["swaps"] if [int(a) for a in p] not in r["swaps"]]
        if not ed["swaps"]:
            ed.pop("swaps")
    clubs = ed.get("clubs") or {}
    for t, was in r["replaced"].items():
        e = clubs.get(str(t))
        if e is None:
            continue
        for k, v in was.items():
            if e.get(k) == v:
                e.pop(k)
        if not e:
            clubs.pop(str(t))
    if "clubs" in ed and not ed["clubs"]:
        ed.pop("clubs")
    if "edits" in recipe and not recipe["edits"]:
        recipe.pop("edits")
    pl = recipe.get("players") or {}
    for t in r["clubs"]:
        c = pl.get(str(t))
        if c and c.pop("newlife_game", None):
            for k in ("edits", "join", "add", "remove", "newlife_left"):
                c.pop(k, None)
            if not c:
                pl.pop(str(t))
    recipe.pop("newlife_game", None)
    return True


def _refresh_membership_conflicts(recipe, plan, rel, previous=None):
    """Reject a game-league refresh that would invalidate identity-bound membership moves."""
    import membership
    moves = (recipe.get(membership.FIELD) or {}).get("movements") or []
    if not moves:
        return []
    out = []
    if any(p.get("swaps") for p in plan):
        out.append("NewLife Update would add legacy edits.swaps while membership movements are "
                   "active; resolve the membership/legacy-swap conflict before updating")
    wanted = {int(move.get("club", {}).get("id", -1)) for move in moves
              if move.get("club", {}).get("kind") == "game"}
    if previous is None:
        previous = _refresh_record(recipe)["replaced"]
    replacement_ids = {int(tid) for p in plan for tid, _club in p.get("replace") or []}
    for tid in sorted(wanted.intersection(previous) - replacement_ids):
        out.append("NewLife Bring would restore game club %d while a membership movement still "
                   "names its current identity; repoint the movement before updating" % tid)
    for p in plan:
        for tid, club in p.get("replace") or []:
            if int(tid) not in wanted:
                continue
            was = (previous.get(int(tid)) or {}).get("name")
            now = rel.clubs[club]["name"]
            if not was or not P.same_name(was, now):
                out.append("NewLife Update would replace game club %d with %s while a membership "
                           "movement still names that identity; repoint the movement before updating"
                           % (int(tid), now))
    return out


def refresh_game_leagues(recipe, rel, info, cids, new_players=True):
    if not (recipe.get("membership") or {}).get("movements"):
        return _refresh_game_leagues(recipe, rel, info, cids, new_players)
    work = dict(recipe)
    work.update({k: copy.deepcopy(recipe[k]) for k in BRING_RESULT_KEYS if k in recipe})
    try:
        result = _refresh_game_leagues(work, rel, info, cids, new_players)
    except Exception:
        rel.use_recipe(recipe)
        raise
    for key in BRING_RESULT_KEYS:
        if key in work:
            recipe[key] = work[key]
        else:
            recipe.pop(key, None)
    rel.use_recipe(recipe)
    return result


def _refresh_game_leagues(recipe, rel, info, cids, new_players):
    """bring the game's leagues cids (competition ids, from game_league_plan) to the release's
    season (see above); what an earlier refresh did goes first. Returns counts {"swaps",
    "replaced", "clubs", "join", "add", "remove", "stayed", "hand_lost"}.
    new_players=False (Aleperfe87 22.10.): a club of the game that keeps its place gets only the
    players the game has -- transfers between clubs and the release's ratings -- no new player
    and nobody let go, so a player the release names otherwise (Zambo Anguissa / Anguissa) is
    not made twice. A club that came up into a place still gets its whole squad.
    B196: what the person changed on a place an earlier refresh gave another club (a crest of
    their own) does not make that place theirs: undone, it was left with only that change, the
    plan then skipped the place as changed by hand, and the game's old club came back under the
    other club's crest (the Worldpack's 44 crests of B126). The change is kept aside, the place
    planned as the game's, and the change put back when the same club comes into it again."""
    selected = set(cids)
    membership_before = (recipe.get("membership") or {}).get("movements")
    previous = _refresh_record(recipe)["replaced"] if membership_before else None
    for cid, league in _game_targets(rel, info)[0].items():
        if cid in selected:
            rel.require_runtime([*league["clubs"], *league["in_game"]], league["name"])
    rel.apply_requirements(recipe)
    prev = _refresh_record(recipe)["replaced"]
    edc = (recipe.get("edits") or {}).get("clubs") or {}
    aside = {}                                    # team id -> (the club it held, what the person set)
    for t, was in prev.items():
        e = edc.get(str(t)) or {}
        own = {k: v for k, v in e.items() if was.get(k) != v}
        if own and was.get("name"):
            aside[t] = (was["name"], own)
    undo_game_leagues(recipe)
    edc = (recipe.get("edits") or {}).get("clubs") or {}
    for t, (_n, own) in aside.items():
        e = edc.get(str(t)) or {}
        for k, v in own.items():
            if e.get(k) == v:
                e.pop(k)
        if str(t) in edc and not e:
            edc.pop(str(t))
    if "clubs" in (recipe.get("edits") or {}) and not recipe["edits"]["clubs"]:
        recipe["edits"].pop("clubs")
    plan = [p for p in game_league_plan(recipe, rel, info) if p["cid"] in selected]
    if membership_before:
        conflicts = _refresh_membership_conflicts(recipe, plan, rel, previous)
        if conflicts:
            raise Error("\n".join(conflicts))
    ed = recipe.setdefault("edits", {})
    rec = {"version": str(rel.meta.get("version", "")), "swaps": [], "replaced": {}, "clubs": []}
    for p in plan:
        for a, b in p["swaps"]:
            if [b, a] not in rec["swaps"] and [a, b] not in rec["swaps"]:
                rec["swaps"].append([a, b])
    if rec["swaps"]:
        ed["swaps"] = list(ed.get("swaps") or []) + [list(s) for s in rec["swaps"]]
    clubs = ed.setdefault("clubs", {})
    squads = {}                                    # team id -> release club id whose squad it gets
    for p in plan:
        for t in p["clubs"]:
            squads[t] = str(t)
    for p in plan:
        for t, c in p["replace"]:
            taken = {x.get("abbr") for k, x in clubs.items() if k != str(t)} | \
                    {s for _n, s in info["clubs"].values()}
            was = {"name": rel.clubs[c]["name"], "abbr": abbr(rel.clubs[c]["name"], taken)}
            crest = rel.crest(c)
            if crest:
                was["crest"] = crest
            # B57: the club's shirt too, so the place gets the shield a new club gets when the
            # release has no crest picture for it (or the picture is not on this PC); without it
            # the place kept the crest of the game's club that went down. "" draws the badge
            # with the club's initials: the place is never left with the old club's crest
            was["kit"] = rel.clubs[c].get("home_kit") or ""
            clubs.setdefault(str(t), {}).update(was)
            rec["replaced"][str(t)] = was
            squads[t] = c
            held, own = aside.pop(t, (None, None))
            if own and held == was["name"]:
                clubs[str(t)].update(own)         # B196: the same club again, the person's change with it
            elif own:
                aside[t] = (held, own)
    # a change kept aside whose club does not come back into its place: it was that club's, not
    # the place's; it goes, and the count says so
    lost = len(aside)
    if not clubs:
        ed.pop("clubs")
    if not ed:
        recipe.pop("edits")
    # a squad of an earlier refresh whose record is lost (13.10.: a recipe kept 454 of them
    # without it, and their joins blocked the new squads: 3594 stayed): taken away first, for
    # the clubs this refresh gives a squad; a club of the game in a NewLife league keeps its
    # (add_league's), it is not among them
    pl = recipe.get("players") or {}
    for t in squads:
        c = pl.get(str(t))
        if c and c.get("newlife_game"):
            pl.pop(str(t))
    n = _game_squads(recipe, rel, info, squads, new_players)
    if not new_players:
        rec["game_players_only"] = True
    # only the clubs this refresh gave a squad: a club of the game in a NewLife league carries
    # newlife_game too (add_league), and belongs to its league, not to this record
    pl = recipe.get("players") or {}
    rec["clubs"] = sorted(int(t) for t in squads if (pl.get(str(t)) or {}).get("newlife_game"))
    recipe["newlife_game"] = rec
    rel.use_recipe(recipe)                         # B79: the clubs whose place went are new clubs now
    n.update(swaps=len(rec["swaps"]), replaced=len(rec["replaced"]), clubs=len(rec["clubs"]), hand_lost=lost)
    return n


def game_scale(rel, db, clubs):
    """overall rating -> the rating the game gives such a player, fitted on the players both the
    release and the game have in clubs, by rank: the player at the release's 90th percentile gets
    the game's 90th percentile; outside what was measured the nearest end's difference holds.
    Jabo9 07.10.: the release's top end ran 2 to 4 above the game's (Mbappe 96 to the game's 92),
    so a game league brought to the season had its stars rated above every other club's.
    By rank, not the game's mean at each rating of ours (08.10.): a mean pulls the best players
    towards the middle, and the Premier League came out a point under the game's own.
    A release whose newlife.json says "scale": "game" (NewLife 1.5b7 on) is rated on the game's
    scale already, the game's own players too, every league the same way: no remap then -- a
    second one bent only the leagues of the game and put them off the rest of the world again"""
    if (getattr(rel, "meta", None) or {}).get("scale") == "game":
        return lambda o: o
    ours, game = [], []
    for c in set(clubs):
        for r in rel.squad(c):
            g = str(r.get("game_id", "")).strip()
            if g.isdigit() and int(g) in db.index and P.same_player(r["name"], db.name(int(g))):
                a, b = P.level(r), P.level(db.row(int(g)))
                if a and b:
                    ours.append(a)
                    game.append(b)
    if len(ours) < 50:
        return lambda o: o
    ours.sort()
    game.sort()
    n = len(ours) - 1
    steps = []                                     # [(ours, the game's)], ours rising
    for q in [0.005, 0.01, 0.025] + [i / 20.0 for i in range(1, 20)] + [0.975, 0.99, 0.995]:
        a, m = ours[int(q * n)], game[int(q * n)]
        if steps and a <= steps[-1][0]:
            steps[-1] = (steps[-1][0], (steps[-1][1] + m) / 2.0)
        else:
            steps.append((a, m))
    if len(steps) < 2:
        return lambda o: o

    def level(o):
        if o <= steps[0][0]:
            return max(40, min(99, round(o + steps[0][1] - steps[0][0])))
        if o >= steps[-1][0]:
            return max(40, min(99, round(o + steps[-1][1] - steps[-1][0])))
        for (a, x), (b, y) in zip(steps, steps[1:]):
            if a <= o <= b:
                return round(x + (y - x) * (o - a) / (b - a)) if b > a else round(x)
    return level


def _game_squads(recipe, rel, info, squads, new_players=True):
    """the release's squad (rel.squad) for each game club, squads: {team id: release club id};
    new_players=False: see refresh_game_leagues"""
    rel.require_runtime(squads.values())
    rel.apply_requirements(recipe)
    db = P.Squads(info["base"])
    national = info.get("national") or set()
    pl = recipe.setdefault("players", {})
    taken = {str(r) for c in pl.values() for r in c.get("join") or []}
    size = {t: len(v) for t, v in db.by_club.items()}       # squads as joins and removals leave them
    n = collections.Counter()
    plan = {}
    level = game_scale(rel, db, squads.values())
    twin = game_twin(rel, db, national)
    # B67: a player of the game the release has at a club but left out of its squad (rel.squad
    # keeps the best P.SQUAD: Barcelona of NewLife 1.4 had 60, its B team in it, and Joao Cancelo
    # was 42nd) stays at the club he has: taken away from it, nobody took him and he was a free
    # agent while the world said Barcelona (antoniodias_pt 16.10.)
    mine = {pid for t in squads for _o, pid, _s, _x in db.by_club.get(t, []) if pid in db.index}
    cut = {}                                       # game id -> (rating in the release, release club)
    for c, rows in sorted(rel.squads.items()):
        ours = [(int(g), r) for g, r in ((str(r.get("game_id", "")).strip(), r) for r in rows)
                if g.isdigit() and int(g) in mine and rel.eligible(r)]
        top = {id(r) for r in rel.squad(c, runtime=True)} if ours else ()
        for g, r in ours:
            if id(r) not in top and P.same_player(r["name"], db.name(g)):
                cut[str(g)] = (P.level(r), c)
    for t, c in sorted(squads.items()):
        have = [pid for _o, pid, _s, _x in db.by_club.get(t, []) if pid in db.index]
        keep, join, add, ed = [], [], [], {}
        skipped = rel.skipped(c)
        for r in rel.squad(c, runtime=True):
            ch = release_fields(r, explicit_skills=rel.requirements is not None)
            ch.update(who(r))
            rel.runtime_player(ch, r)
            o = P.level(r)
            if o and level(o) != o:
                ch.update(P.at_level(r, level(o)))
            g = str(r.get("game_id", "")).strip()
            if rel.runtime_policy and g and (
                not g.isdigit() or int(g) not in db.index or not P.same_player(r["name"], db.name(int(g)))
            ):
                skipped.append([r["name"], "stale native claim in selected game tables"])
                continue
            if not rel.runtime_policy and not g.isdigit():                   # no id in the release: one of his club's by name
                g = next((str(p) for p in have if p not in keep and P.same_name(r["name"], db.name(p))), "")
            if not rel.runtime_policy and not g and len(r["name"].split()) == 1:  # "Gabriel": the one player of the club so called
                one = [p for p in have if p not in keep and P._letters(r["name"]) in map(P._letters, P._words(db.name(p)))]
                g = str(one[0]) if len(one) == 1 else ""
                if g:
                    r = dict(r, name=db.name(one[0]))
            if not rel.runtime_policy and not g:
                # B421: the one player of the club with a looser fit of the name ("Robson Fernandes"
                # and the game's "Robson", "Santiago Sosa Yung" and "Santiago Sosa") who is of his
                # nationality, age and height: him, under the game's name
                near = [p for p in have if p not in keep and _loose(r["name"], db.name(p)) and _close(r, db.row(p))]
                if len(near) == 1:
                    g, r = str(near[0]), dict(r, name=db.name(near[0]))
            if not (g.isdigit() and int(g) in db.index and P.same_player(r["name"], db.name(int(g)))):
                g = twin(r) or g                  # B102: at another club of the game, or at none
            if g.isdigit() and int(g) in db.index and _him(r, g, db, twin):
                if int(g) in have:
                    keep.append(int(g))
                    ed[g] = ch
                    continue
                old = [x for x in db.clubs_of.get(int(g), []) if x not in national]
                if g in taken or (old and old[0] not in squads and size[old[0]] - 1 < P.MIN_SQUAD):
                    n["stayed"] += 1              # another club has him and cannot spare him
                    continue
                if old:
                    size[old[0]] -= 1
                taken.add(g)
                join.append(g)
                ed[g] = ch
                continue
            ch["name"] = r["name"]
            add.append(ch)
        plan[t] = (have, keep, join, add, ed, skipped)
    joining = {g for x in plan.values() for g in x[2]}
    for t, (have, keep, join, add, ed, skipped) in plan.items():
        out = sum(1 for p in have if str(p) in joining)          # signed by another club
        left = [p for p in have if p not in keep and str(p) not in joining]
        if not new_players and squads[t] == str(t):
            # the game's players only: who the release does not name stays, the weakest of them
            # make room when the joins fill the squad past P.CLUB_MAX
            n["skipped"] += len(add)
            over = max(len(have) - out + len(join) - P.CLUB_MAX, 0)
            left.sort(key=lambda p: P.level(db.row(p)) or 0)
            add, gone, full = [], left[:over], {}
        else:
            spare = [p for p in left if str(p) in cut and str(p) not in taken]     # B67: they stay
            gone = [p for p in left if p not in spare]
            gone = gone[:max(len(have) - out + len(join) + len(add) - P.MIN_SQUAD, 0)]   # a short squad keeps some
            stays = len(have) - out - len(gone) - len(spare)
            add = add[:max(P.CLUB_MAX - stays - len(join), 0)]
            # the release's squad first; who it left out stays while the club has room (P.CLUB_MAX),
            # the best of them first, and the rest go as before -- named, so the Build log says it
            room = max(P.CLUB_MAX - stays - len(join) - len(add), 0)
            spare.sort(key=lambda p: -cut[str(p)][0])
            gone += spare[room:]
            full = {str(p): (rel.clubs.get(cut[str(p)][1]) or {}).get("name") or cut[str(p)][1]
                    for p in spare[room:]}
            n["kept"] += len(spare[:room])
            n["no_room"] += len(full)
        like = str(keep[0] if keep else have[0]) if have else ""
        c = pl.setdefault(str(t), {})
        rel.runtime_entry(c, squads[t], skipped)
        n["held"] += len(skipped)
        if ed:
            c["edits"] = ed
        if join:
            c["join"] = join
        if add:
            c["add"] = [dict(ch, like=like) if like else ch for ch in add]
        if gone:
            c["remove"] = [str(p) for p in gone]
        if full:
            c["newlife_left"] = full               # B67: Build's log names them (lbplayers.apply)
        if ed or join or add or gone:
            c["newlife_game"] = True
        elif not c:
            pl.pop(str(t))
        n["join"] += len(join)
        n["add"] += len(add)
        n["remove"] += len(gone)
    return n
