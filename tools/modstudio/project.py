"""what the League Builder pages share: the recipe being edited and the game's tables.

The recipe is the same JSON leaguebuilder.py builds from.  The tables are the game's own
Team/Competition/Player tables, unpacked once from the person's game into
%APPDATA%\\FL26ModStudio\\tables (Settings > Unpack the game's tables), FL27's into tables27.
"""
import bigjson
import copy, json, os, pickle, shutil, struct, time, zlib

from PySide6.QtCore import QObject, Signal

import leaguebuilder as B

NATIONAL, OTHERS = -2, -3          # the two groups of teams in no league (game_groups)


def is_27(game):
    """the game Mod Studio uses is FL27 (a stand-in game of a test: FL26)"""
    from modstudio.game import is_fl27
    folder = getattr(game, "folder", None)
    return bool(folder) and is_fl27(folder)


def tables_key(game):
    """B307 (02.11.): the setting that holds the tables folder picked by hand, one per game -- with
    one for both, a switch from FL26 to FL27 built FL27's world from FL26's tables (its players,
    its ids) and back"""
    return "tables_fl27" if is_27(game) else "tables"


DEFAULT_WORLD = "_FL26MyWorld"


def rename_in(recipe, old, new):
    """Project.rename_league on any recipe: the league `old`, which has the name `new` already,
    keeps everything that names it by name pointing at it. B487 (pop1806 16.11.): a plain recipe
    too, the one Make it editable reads back from the plan, where a league renamed before it
    still had its old name (pages.myworld.carry_added)"""
    if old == new:
        return
    me = next((L for L in recipe["leagues"] if L["name"] == new), None)
    if me is not None:      # the last Build's ids follow it there (leaguebuilder.plan, built_as)
        me["built_as"] = [x for x in me.get("built_as") or [] if x not in (old, new)] + [old]
    for L in recipe["leagues"]:
        if L.get("above") == old:
            L["above"] = new
        # 21.11. (Dolokhov's friend, GigaPack made editable): a group renamed, the other groups'
        # zone_border lines still sent clubs "to" its old name -- 28 Check plan problems
        for e in L.get("zone_border") or []:
            if isinstance(e, dict) and str(e.get("to", "")).strip() == old:
                e["to"] = new
    concacaf = recipe.get("concacaf")
    if isinstance(concacaf, dict) and isinstance(concacaf.get("sources"), dict):
        for role, sources in concacaf["sources"].items():
            if isinstance(sources, list):
                concacaf["sources"][role] = [new if source == old else source for source in sources]
    if isinstance(concacaf, dict) and concacaf.get("version") in (2, 3):
        rename = {old: new, "cup:" + old: "cup:" + new}
        for branch in ("regional_access", "champions_access"):
            for rows in concacaf.get(branch, {}).values():
                for row in rows:
                    if row["source"] in rename:
                        row["source"] = rename[row["source"]]
    recipe.setdefault("players", {})
    # D17 (20.11.2026): every section keyed by a club of the league, "<league>/<n>" -- not only the
    # squads: club_money (FL 2027 budget, fame, fans) kept the old name, so after a Build the ten
    # clubs of a renamed league lost their money and got the estimate
    for sect in list(recipe):
        d = recipe[sect]
        if not isinstance(d, dict):
            continue
        for k in [k for k in d if isinstance(k, str) and k.rpartition("/")[0] == old]:
            d["%s/%s" % (new, k.rpartition("/")[2])] = d.pop(k)
    for c in recipe.get("preseason_cups") or []:
        c["clubs"] = ["%s/%s" % (new, x.rpartition("/")[2]) if isinstance(x, str) and x.rpartition("/")[0] == old
                      else x for x in c.get("clubs") or []]
    # antonimus_ / laracroft7826 26.11.2026: a league renamed went to the bottom of the Leagues
    # page's list -- its place in the dragged order is under its name ("o<name>")
    if recipe.get("league_order"):
        recipe["league_order"] = ["o" + new if k == "o" + old else k for k in recipe["league_order"]]
    if not (old.startswith("g") and old[1:].isdigit()):
        for field in ("uefa_rank", "uefa_off", "uefa_suppressed"):
            if field in recipe:
                recipe[field] = [new if key == old else key for key in recipe[field] or []]
        if "uefa_seed" in recipe:
            recipe["uefa_seed"] = [[new, *row[1:]] if isinstance(row, (list, tuple)) and row and row[0] == old else row
                                   for row in recipe["uefa_seed"] or []]
    for p in (recipe.get("packs") or {}).values():
        p["leagues"] = [new if n == old else n for n in p.get("leagues") or []]
        p["players"] = ["%s/%s" % (new, k.rpartition("/")[2]) if k.rpartition("/")[0] == old else k
                        for k in p.get("players") or []]

    import membership
    for move in ((recipe.get(membership.FIELD) or {}).get("movements") or []):
        refs = [move.get("from"), move.get("to")]
        club = move.get("club")
        if isinstance(club, dict) and club.get("kind") == "ours":
            refs.append(club)
        for ref in refs:
            if isinstance(ref, dict) and ref.get("kind") == "ours" and ref.get("league") == old:
                ref["league"] = new

def follow_club_renames(L, before, after):
    """B542 (28.11.2026, rosev0121_80828, editable GigaPack): a club of a group renamed (Serie C
    Girone A, Carpi), its group's zone_border still named it by the old name and Build stopped on
    "zone_border names 'Carpi', not a club of this group" (leaguebuilder.zone_border_problems).
    `before` and `after` are the league's club names by place, before and after the change: an
    entry that names a renamed club by its old name gets the new one. Not when the new name is
    empty (the club goes back to the place's own name) or the old name is still another club's
    of the league. Returns how many entries changed"""
    borders = L.get("zone_border")
    if not isinstance(borders, list) or not borders:
        return 0
    key = lambda x: str(x or "").strip().lower()
    still = {key(x) for x in after}
    renamed = {}
    for k, old in enumerate(before):
        new = after[k] if k < len(after) else ""
        if key(old) and key(new) and key(old) != key(new) and key(old) not in still:
            renamed[key(old)] = str(new).strip()
    n = 0
    for e in borders:
        if isinstance(e, dict) and key(e.get("club")) in renamed:
            e["club"] = renamed[key(e.get("club"))]
            n += 1
    return n


def built_team_ids(built, names, n):
    """the team ids the last Build gave a league's clubs, for the clubs as they stand NOW (B305,
    evannoteven 31.10.2026): by the club's name, as the next Build keeps them
    (leaguebuilder.pinned_tid), not by place -- after Insert club every club under the new one
    showed the id of the club above it, and the new one an id it will never get. `built` is the
    league in the last Build's plan (teams, club_names), `names` the recipe's club_names, `n` its
    clubs. None for a club the Build has not seen: its id is handed out at Build"""
    teams = list((built or {}).get("teams") or [])
    if not teams:
        return []
    then = [str(x or "").strip().lower() for x in ((built or {}).get("club_names") or [])]
    if not then:                           # a plan of before club_names was kept: by place, as it was
        return teams
    now = [str(x or "").strip().lower() for x in list(names)[:int(n or 0)]]
    out = []
    for k in range(int(n or 0)):
        nm = now[k] if k < len(now) else ""
        if nm:
            # by name; a club renamed where it stands (the name its place had is gone from the
            # league) keeps showing its place's id, as before
            j = then.index(nm) if nm in then else (k if (then[k:k + 1] or [""])[0] not in [""] + now else None)
        else:                              # a club with no name of its own keeps its place's id
            j = k if not (then[k:k + 1] or [""])[0] else None
        t = teams[j] if j is not None and j < len(teams) else None
        out.append(t if isinstance(t, int) and t not in out else None)
    return out


def blank(world=None):
    return {"world": world or DEFAULT_WORLD, "leagues": [], "edits": {}, "players": {}}


def _key(path):
    return os.path.normcase(os.path.abspath(path))


def _file_stamp(path):
    try:
        st = os.stat(path)
    except (OSError, TypeError, ValueError):
        return None
    return st.st_mtime_ns, st.st_size


def place_range(L):
    """(fewest, most) clubs of league L: 1..OTHERS_MAX for a group of clubs in no league"""
    return (1, B.OTHERS_MAX) if L.get("others") else (B.CLUBS_MIN, B.CLUBS_MAX)


class Project(QObject):
    changed = Signal()          # the recipe changed (any page)
    saved = Signal()            # it was saved by itself (autosave)
    _bg_done = Signal(int, str, bool)   # a big recipe written by the worker: change count, file, ok
    tables_changed = Signal()   # tables loaded or unloaded

    def __init__(self, app):
        super().__init__()
        self.app = app
        # B399: the recipe copies (recipes\<world>.json) that are this open world's own: the one it
        # was read from and the ones written for it. A copy of that name not in here is another
        # world's, and keep_copy never writes over it
        self._own = set()
        self.recipe = blank(self.free_world() if app is not None else None)
        self.path = None
        self.dirty = False
        # 0.2.5: Undo and Redo of the whole world (mato 16.10.): a copy of the recipe before each
        # change, up to 30 back; touches within a third of a second are one step
        self._undo, self._redo, self._snap, self._snap_at = [], [], self._split(self.recipe), 0.0
        self.base = None
        self.overlay = 0            # files of the chosen tables folder laid over the game's (0: a full set)
        self.tables_error = ""
        self.countries, self.parents, self.game_lgs, self.game_cl = [], [], [], {}
        self.calendar_parents = set()
        self.confeds = {}
        self.game_nat, self.game_other = [], []
        self.game_confeds = {}
        self.parent_tiers = {}
        self.split_of = {}          # a split league's regular phase (a parent) -> its total (game_lgs)
        self._squads = None
        self._names = None
        # 0.2.5: World options > Players per new club -- the world's squad is the one every page and
        # Build count new clubs' places with (connected first, so it is set before a page reads it)
        self.changed.connect(lambda: B.use_squad(self.recipe))

    # ---- tables ----
    def tables_dir(self):
        """the game's unpacked tables: FL26's in tables, FL27's in tables27 (B307: one folder for both
        kept the other game's tables after a switch, until Unpack was pressed again)"""
        from modstudio.app import APPDIR
        return os.path.join(APPDIR, "tables27" if is_27(getattr(self.app, "game", None)) else "tables")

    def own_tables(self):
        """the tables folder picked by hand in Settings for the game in use, or None"""
        return self.app.settings.get(tables_key(getattr(self.app, "game", None))) or None

    def _tables_of(self, where):
        """the tables folder to read for the chosen folder where. A mod's database (a pesdb folder
        in livecpk) usually holds only the tables it changes, Team.bin and Player.bin but no
        CompetitionRegulation.bin (jibibi 09.10.): its files then go over a copy of the game's
        unpacked tables, which give the rest"""
        d = where
        for sub in (("common", "etc", "pesdb"), ("etc", "pesdb"), ("pesdb",)):
            if os.path.isdir(os.path.join(where, *sub)):
                d = os.path.join(where, *sub)
                break
        if os.path.exists(os.path.join(d, "CompetitionRegulation.bin")):
            return d
        mine = [n for n in os.listdir(d) if n.lower().endswith(".bin") and os.path.isfile(os.path.join(d, n))]             if os.path.isdir(d) else []
        if not mine:
            raise B.BuildError("no tables in that folder")
        game = self._default_tables()
        if not os.path.exists(os.path.join(game, "CompetitionRegulation.bin")):
            raise B.BuildError("only part of the tables: unpack the game's tables first")
        out = os.path.join(self.tables_dir() + "-with-your-database", "pesdb")
        os.makedirs(out, exist_ok=True)
        for n in set(os.listdir(game)) | set(mine):
            src = os.path.join(d if n in mine else game, n)
            dst = os.path.join(out, n)
            if not os.path.isfile(src):
                continue
            a = os.stat(src)
            b = os.stat(dst) if os.path.exists(dst) else None
            if b is None or b.st_size != a.st_size or int(b.st_mtime) != int(a.st_mtime):
                shutil.copy2(src, dst)
        # the game's kits file beside them: Build draws the new clubs' kits from it (B143: with
        # your own tables it found none and drew no kit)
        rel = B.UNIPAR.replace("/", os.sep)
        src = B.kits_file(d) or os.path.join(self.tables_dir(), rel)
        dst = os.path.join(os.path.dirname(out), rel)
        if os.path.isfile(src):
            a = os.stat(src)
            b = os.stat(dst) if os.path.exists(dst) else None
            if b is None or b.st_size != a.st_size or int(b.st_mtime) != int(a.st_mtime):
                os.makedirs(os.path.dirname(dst), exist_ok=True)
                shutil.copy2(src, dst)
        self.overlay = len(mine)
        return out

    def load_tables(self, where=None):
        where = where or self.own_tables()
        # B218: a whole database mod as the tables has no kits file beside it; the game's unpacked one then
        B.KITS_FALLBACK[:] = [os.path.join(self.tables_dir(), B.UNIPAR.replace("/", os.sep))]
        self.overlay, self.tables_error = 0, ""
        try:
            self.base = B.base_dir(self._tables_of(where)) if where else B.base_dir(self._default_tables())
            self.countries = B.country_names(self.base)
            self.confeds = B.country_confederations(self.base)
            self.parents = B.shipped_parents(self.base)
            self.parent_tiers = B.shipped_tiers(self.base)
            self.split_of = B.split_regulars(self.base)
            self.calendar_parents = B.shipped_calendar(self.base)
            self.game_lgs = B.game_leagues(self.base)
            self.game_cl = B.game_clubs(self.base)
            self.game_nat, self.game_other = B.game_others(self.base, self.game_lgs)
            self.game_confeds = B.game_league_confeds(self.base, self.game_lgs)
        except (B.BuildError, OSError, ValueError, SystemExit, AssertionError, zlib.error) as e:
            # a .bin that is not one of the game's packed tables (a patch's files copied over them)
            self.tables_error = (str(e) if isinstance(e, (B.BuildError, OSError, ValueError, SystemExit))
                                 else "one of the .bin files in the tables folder is not a game table "
                                      "(a patch's files copied over it?) -- put the original tables back "
                                      "or choose another tables folder in Settings")
            self.base = None
            self.countries, self.parents, self.game_lgs, self.game_cl = [], [], [], {}
            self.confeds = {}
            self.game_nat, self.game_other = [], []
            self.game_confeds = {}
            self.parent_tiers = {}
            self.split_of = {}
            self.calendar_parents = set()
        self._squads = None
        self._names = None
        self._formation_reference_base = None
        self._formation_references = {}
        from . import league_artwork
        league_artwork.invalidate(getattr(self.app, "game", None))
        self.tables_changed.emit()
        return self.base

    def formations(self):
        """the formations a new club can take (leaguebuilder.formations), [] with no tables"""
        return B.formations(self.base) if self.base else []

    def formation_reference(self, value):
        """Describe a saved donor club ID using the first tactics copied by the builder."""
        import mktactics

        if not self.base or not str(value).isdecimal():
            return None
        if getattr(self, "_formation_reference_base", None) != self.base:
            references = {}
            try:
                rows, forms, _headers = mktactics.read(self.base)
                for key, club, _strategy in rows:
                    if club not in references:
                        references[club] = forms.get(key, (None,))[0]
            except (OSError, ValueError, AssertionError, IndexError, struct.error):
                pass
            self._formation_references = references
            self._formation_reference_base = self.base
        club = int(value)
        places = self._formation_references.get(club)
        if not places or len(places) != mktactics.PLACES or any(
                not 0 <= role < len(mktactics.ROLES) for _place, role, _depth, _width in places):
            return None
        name = mktactics.name_of(places)
        club_name = self.game_cl.get(club, ("#%d" % club,))[0]
        return {"label": "%s (%s)" % (name, club_name), "name": name, "places": places}

    def club_places(self, key):
        """the formation's places of a new club ("<league>/<k>"): its own, the league's, or
        None for the engine's fixed 4-2-3-1"""
        lg, _s, k = key.rpartition("/")
        L = self.league(lg)
        if not L or not k.isdigit():
            return None
        own = list(L.get("club_formations") or [])
        want = (own[int(k)] if int(k) < len(own) else "") or L.get("formation") or ""
        if str(want).isdecimal():
            entry = self.formation_reference(want)
            return entry["places"] if entry else None
        return next((e["places"] for e in self.formations() if want and e["label"] == want), None)

    def game_groups(self):
        """[(group id, name, [team ids])] of the teams in no league (the game's "Others"
        sections); group ids are negative so they never meet a regulation id"""
        from modstudio.i18n import _
        return [(g, name, t) for g, name, t in ((NATIONAL, _("National teams"), self.game_nat),
                                                  (OTHERS, _("Other clubs (no league)"), self.game_other)) if t]

    def _default_tables(self):
        d = os.path.join(self.tables_dir(), "common", "etc", "pesdb")
        return d if os.path.exists(os.path.join(d, "Team.bin")) else self.tables_dir()

    def unpack(self, log=lambda t: None):
        """unpack the tables from the game (slow: run it in a Job)"""
        return B.unpack_tables(self.app.game.folder, self.tables_dir(), log=log)

    def squads(self):
        if self._squads is None and self.base:
            import lbplayers
            self._squads = lbplayers.Squads(self.base)
        return self._squads

    def other_databases(self):
        """the database mods (UML ...) switched on in sider.ini whose own tables a world built from
        the game's plain tables would hide (#36): enabled roots, not ours, with a pesdb folder
        holding competition or team tables. Empty when the tables in Settings are a mod's own."""
        if self.own_tables():
            return []
        from modstudio.siderini import root_path
        ini = self.app.ini() if hasattr(self.app, "ini") else None
        out = []
        for e in (ini.entries("cpk.root") if ini else []):
            d = root_path(self.app.game.sider_dir, e.value)
            db = os.path.join(d, "common", "etc", "pesdb")
            if e.enabled and not os.path.basename(d).startswith("_FL26") and any(
                    os.path.exists(os.path.join(db, f)) for f in ("Competition.bin", "CompetitionRegulation.bin",
                                                                     "CompetitionEntry.bin", "Team.bin")):
                out.append(os.path.basename(d))
        return out

    # ---- names by id (for the content-server maps) ----
    def world_tables(self):
        """pesdb folders of the League Builder worlds switched on in sider.ini"""
        from modstudio.siderini import root_path
        out = []
        ini = self.app.ini() if hasattr(self.app, "ini") else None
        for e in (ini.entries("cpk.root") if ini else []):
            d = root_path(self.app.game.sider_dir, e.value)
            db = os.path.join(d, "common", "etc", "pesdb")
            if e.enabled and os.path.basename(d).startswith("_FL26") \
                    and os.path.exists(os.path.join(db, "Team.bin")):
                out.append(db)
        return out

    def live_worlds(self):
        """names of the League Builder worlds switched on in sider.ini, the way it lists them"""
        return [os.path.basename(os.path.dirname(os.path.dirname(os.path.dirname(db))))
                for db in self.world_tables()]

    def drop_names(self):
        """a world built or switched on in this session has clubs of its own: drop the cached
        club lists so the pickers (Kits > Add a line and every other club picker) read them
        again (GitHub #87)"""
        self._names = None

    def names(self):
        """({team id: name}, {tournament id: name}); tournament id = regulation id, and the
        later stages of a competition are id + 1024 * k"""
        if self._names is None:
            teams, comps, cid_of = {}, {65535: "Exhibition"}, {}
            for db in ([self.base] if self.base else []) + self.world_tables():
                try:
                    teams.update({k: v[0] for k, v in B.game_clubs(db).items()})
                    regs = B.M.load(db, "CompetitionRegulation.bin")
                    for i in range(len(regs) // B.M.REG):
                        g = regs[i * B.M.REG:(i + 1) * B.M.REG]
                        rid = B.u16(g, B.M.R_ID)
                        name = B.text(g[B.M.R_NAME:B.M.R_NAME + B.M.NAME_SLOT])
                        if name and rid not in comps:
                            comps[rid] = name
                        cid_of[rid] = B.M.reg_cid(g)          # a world's own wins over the game's
                except (OSError, ValueError, B.BuildError):
                    pass
            self._stages = {}
            for rid, cid in sorted(cid_of.items()):
                self._stages.setdefault(cid, []).append(rid)
            self._names = (teams, comps)
        return self._names

    def comp_stages(self, cid):
        """the tournament ids (regulations) of competition cid: the Conference League (174) is
        186, 1210, 187, 189 and its later rounds 1213 ... 8381. A content server is asked by
        tournament id, so a line keyed by the competition id itself is never used (mauro1977doni:
        "174" gave the Conference League no scoreboard)."""
        self.names()
        return list(self._stages.get(cid, []))

    def team_name(self, tid):
        return self.names()[0].get(tid, "")

    def comp_name(self, tid):
        comps = self.names()[1]
        if tid in comps:
            return comps[tid]
        if tid >= 1024 and tid % 1024 in comps:
            return "%s (stage %d)" % (comps[tid % 1024], tid // 1024 + 1)
        return ""

    # ---- recipe ----
    def touch(self, *, separate_undo=False, where=None):
        self._remember(where, separate=separate_undo)
        if separate_undo:
            self._snap_at = 0.0
        self.dirty = True
        self._gen = getattr(self, "_gen", 0) + 1
        self.changed.emit()
        self._autosave_soon()

    def mark(self, where=None):
        """a change the page shows by itself (Players): kept and saved like touch(), without the
        changed signal that fills the pages again. Players set dirty alone, so nothing saved it
        and closing asked about changes while the status bar said the world was saved.
        where: (key, subkey) -- the only place the change touched (Players: ("players", club)),
        so the Undo step compares that place, not the whole recipe. laracroft7826 26.11.2026 ("we
        edit a players rating in the editor, it hangs slightly and is unresponsive"): a rating
        moves every ability, 27 marks, each a compare of the GigaPack's 5,047 clubs -- 4.2 s"""
        self._remember(where)
        self.dirty = True
        self._gen = getattr(self, "_gen", 0) + 1
        self._autosave_soon()

    # ---- undo ----
    # B267 (JoJofiaz 29.10.): each step kept a full copy of the recipe, about 160 MB in memory for a
    # world of 1,300 new clubs (its players are most of it), so 30 steps took 5 GB and more.
    # B270 (JoJofiaz the same night): and copying the whole recipe on every change froze the window
    # 1.4 s and more for one Rating typed on Players ("Not responding" on his PC). A step now keeps
    # only what the change touched, one level down -- a club's players, one league's row -- as it
    # was, pickled and zlib-packed; finding it is a compare of the recipe with the copy kept of it
    # (0.1 s for that world), and only the touched entries are copied.
    _GONE = object()                            # a place not in the recipe (never packed)

    @staticmethod
    def _pack(state):
        return zlib.compress(pickle.dumps(state, protocol=pickle.HIGHEST_PROTOCOL), 3)

    @staticmethod
    def _unpack(blob):
        return pickle.loads(zlib.decompress(blob))

    @staticmethod
    def _clone(state):
        try:
            return pickle.loads(pickle.dumps(state, protocol=pickle.HIGHEST_PROTOCOL))
        except Exception:
            return copy.deepcopy(state)

    def _split(self, state):
        """the copy _remember compares with: a dict entry of the recipe as a dict of copies (each
        copied alone, so one changes without the rest), anything else as one copy"""
        return {k: ({k2: self._clone(v2) for k2, v2 in v.items()} if isinstance(v, dict) else self._clone(v), isinstance(v, dict))
                for k, v in state.items()}

    def _changes(self, where=None):
        """the places where the recipe is no longer its kept copy: (key, subkey or None, there,
        value as kept). where: (key, subkey) or (key, frozenset of subkeys) when the copy is split"""
        out, gone = [], self._GONE
        snap, cur = self._snap, self.recipe
        if where is not None:
            k, k2 = where
            v, (kept, split) = cur.get(k, gone), snap.get(k, (gone, False))
            if split and isinstance(v, dict):
                keys = sorted(k2) if isinstance(k2, frozenset) else (k2,)
                for subkey in keys:
                    o = kept.get(subkey, gone)
                    if v.get(subkey, gone) != o:
                        out.append((k, subkey, o is not gone, None if o is gone else o))
                return out
        for k in list(cur) + [k for k in snap if k not in cur]:
            v = cur.get(k, gone)
            kept, split = snap.get(k, (gone, False))
            if split and isinstance(v, dict):
                if v == kept:
                    continue
                for k2 in list(v) + [k2 for k2 in kept if k2 not in v]:
                    o = kept.get(k2, gone)
                    if v.get(k2, gone) != o:
                        out.append((k, k2, o is not gone, None if o is gone else o))
            elif split or kept is gone or v is gone or v != kept:
                o = gone if kept is gone else ({k2: v2 for k2, v2 in kept.items()} if split else kept)
                out.append((k, None, o is not gone, None if o is gone else o))
        return out

    def _now(self, places):
        """the same places as they are in the recipe now (for the other direction)"""
        out = []
        for k, k2, _there, _v in places:
            if k2 is None:
                there = k in self.recipe
                out.append((k, None, there, self.recipe[k] if there else None))
            else:
                d = self.recipe.get(k)
                there = isinstance(d, dict) and k2 in d
                out.append((k, k2, there, d[k2] if there else None))
        return out

    def _keep(self, places):
        """the kept copy takes the recipe's value at these places"""
        for k, k2, _there, _v in places:
            if k2 is None or not self._snap.get(k, (None, False))[1] or not isinstance(self.recipe.get(k), dict):
                if k in self.recipe:
                    v = self.recipe[k]
                    self._snap[k] = self._split({k: v})[k]
                else:
                    self._snap.pop(k, None)
            else:
                d, kept = self.recipe[k], self._snap[k][0]
                if k2 in d:
                    kept[k2] = self._clone(d[k2])
                else:
                    kept.pop(k2, None)

    def _remember(self, where=None, *, separate=False):
        """keep the recipe as it was before this change (one step for touches close together);
        where: the one place it touched (mark)"""
        places = self._changes(where)
        if not places:
            return
        now = time.monotonic()
        if separate or now - self._snap_at > 0.3 or not self._undo:
            self._undo.append(self._pack(places))
            del self._undo[:-30]
        else:                                   # the same step: what it holds stays the oldest
            step = self._unpack(self._undo[-1])
            have = {(k, k2) for k, k2, _t, _v in step}
            step += [p for p in places if (p[0], p[1]) not in have]
            self._undo[-1] = self._pack(step)
        self._redo.clear()
        self._keep(places)
        self._snap_at = now

    def _forget(self, snap=None):
        """snap: _split(the recipe) made already, off the window's thread"""
        self._undo, self._redo, self._snap, self._snap_at = [], [], snap or self._split(self.recipe), 0.0

    def can_undo(self):
        return bool(self._undo)

    def can_redo(self):
        return bool(self._redo)

    def _restore(self, blob):
        """the places of the packed step `blob` take the values it holds, in the recipe itself:
        the pages keep their references to the dict. Returns the step for the other direction"""
        places = self._unpack(blob)
        back = self._pack(self._now(places))
        for k, k2, there, v in places:
            if k2 is None:
                if there:
                    self.recipe[k] = v
                else:
                    self.recipe.pop(k, None)
            else:
                d = self.recipe.get(k)
                if not isinstance(d, dict):
                    d = self.recipe[k] = {}
                if there:
                    d[k2] = v
                else:
                    d.pop(k2, None)
        self._keep(places)
        self._snap_at = 0.0
        self.dirty = True
        self._gen = getattr(self, "_gen", 0) + 1
        self.changed.emit()
        self._autosave_soon()
        return back

    def undo(self):
        """back one change; True when there was one"""
        self._remember()                        # a change not yet kept is the latest one
        if not self._undo:
            return False
        self._redo.append(self._restore(self._undo.pop()))
        return True

    def redo(self):
        if not self._redo:
            return False
        self._undo.append(self._restore(self._redo.pop()))
        return True

    def _autosave_soon(self):
        """0.2.4: your world keeps itself (no Save recipe to remember): a change is saved a moment
        after the last one"""
        from PySide6.QtCore import QCoreApplication, QTimer
        if QCoreApplication.instance() is None or getattr(self.app, "settings", None) is None:
            return
        if getattr(self, "_timer", None) is None:
            self._timer = QTimer(self)
            self._timer.setSingleShot(True)
            self._timer.setInterval(1500)
            self._timer.timeout.connect(self._autosave_bg)
            self._bg_done.connect(self._autosave_landed)
        self._timer.start()

    BIG = 16 << 20      # a recipe whose text is this long is written by a worker (the GigaPack's: 260 MB)

    def _autosave_bg(self):
        """the save a moment after a change. A big world's recipe is 2.4 s of json.dumps: on the
        window's thread the window stopped that long after every change (B480, the stall recorder
        15.11.2026, project._write under autosave). So its text is made and written next to the
        file by a worker, in small steps, and the window only moves it into place -- when nothing
        was changed meanwhile; else it is thrown away and the next save does it again"""
        if not self.dirty:
            return
        if getattr(self, "_size", 0) < self.BIG:
            return self.autosave()
        if getattr(self, "_bg", None) is not None:
            self._timer.start()                 # one at a time: after the one under way
            return
        import threading
        try:
            if self.path:
                target = self.path
            else:
                os.makedirs(self.copies_dir(), exist_ok=True)
                target = os.path.join(self.copies_dir(), self.recipe["world"] + ".json")
        except (OSError, KeyError, TypeError, ImportError):
            return self.autosave()
        gen, recipe, tmp = getattr(self, "_gen", 0), self.recipe, target + ".bg.tmp"

        def work():
            ok = False
            try:
                text = self._text(recipe, steps=True)
                with open(tmp, "w", encoding="utf-8") as f:
                    for i in range(0, len(text), 1 << 22):
                        f.write(text[i:i + (1 << 22)])
                ok = True
            except Exception:           # changed under it (a dict that grew), or the disk
                pass
            try:
                self._bg_done.emit(gen, tmp, ok)
            except RuntimeError:        # the window is gone
                pass
        self._bg = (recipe, self.path, target)
        threading.Thread(target=work, name="autosave", daemon=True).start()

    def _autosave_landed(self, gen, tmp, ok):
        recipe, path, target = self._bg
        self._bg = None
        same = (ok and gen == getattr(self, "_gen", 0) and recipe is self.recipe and path == self.path
                and tmp == target + ".bg.tmp")
        try:
            if same and self.dirty:
                if self.path:
                    os.replace(tmp, self.path)
                    self._mark_synced(self.path)
                else:
                    self.app.settings["last_recipe"] = self.keep_copy(ready=tmp)
                    self.app.save_settings()
                self.dirty = False
                self.saved.emit()
                return
        except (OSError, KeyError, TypeError):
            pass
        try:
            os.remove(tmp)
        except OSError:
            pass
        if self.dirty:
            self._timer.start()

    def autosave(self):
        """into the world's own file when it has one, else into the copy the next start opens
        (recipes\\<world>.json, keep_copy); a write that fails leaves it marked not saved, and
        closing asks as before"""
        if not self.dirty:
            return
        try:
            if self.path:
                self._write(self.path)
            else:
                self.app.settings["last_recipe"] = self.keep_copy()
                self.app.save_settings()
        except (OSError, KeyError, TypeError):
            return
        self.dirty = False
        self.saved.emit()

    def edits(self, kind):
        return self.recipe.setdefault("edits", {}).setdefault(kind, {})

    def players(self):
        return self.recipe.setdefault("players", {})

    def league(self, name):
        return next((L for L in self.recipe["leagues"] if L["name"] == name), None)

    def rename_league(self, old, new):
        """keep everything that names a league by name pointing at it"""
        rename_in(self.recipe, old, new)
        if old != new:          # the Leagues page's list finds the league it had selected by it
            self.renamed = getattr(self, "renamed", {})
            self.renamed[old] = new

    def edit_membership(self, movements, version=1):
        """Replace the production membership batch as one Undoable project change.

        Callers supply explicit club and league identities. This method does not derive them
        from places or silently migrate legacy edits.swaps.
        """
        import membership
        before = copy.deepcopy(self.recipe.get(membership.FIELD))
        membership.set_movements(self.recipe, movements, version)
        after = self.recipe.get(membership.FIELD)
        if after != before:
            self.touch(separate_undo=True)
        return after

    def revert_legacy_swaps(self, validate):
        """Validate the recipe without the legacy entry swaps before recording one Undo step."""
        current = self.recipe.get("edits") or {}
        if not current.get("swaps"):
            return False
        edits = dict(current)
        edits.pop("swaps")
        draft = dict(self.recipe, edits=edits)
        validate(draft)
        self.recipe["edits"] = edits
        self.touch(separate_undo=True, where=("edits", "swaps"))
        return True

    def club_keyed(self):
        """D17 (20.11.2026): the recipe's sections other than the squads that are keyed by a club
        of a new league, "<league>/<n>" (club_money: FL 2027 budget, fame, fans). They stayed by
        place when a club was inserted, removed or moved, and under the old name of a renamed
        league, so a club got the money of another or the estimate"""
        return [d for s, d in self.recipe.items() if s != "players" and isinstance(d, dict)]

    @staticmethod
    def _league_club_ref(ref, limits):
        if not isinstance(ref, str):
            return False
        name, _, place = ref.strip().rpartition("/")
        keep = limits.get(name.strip().lower())
        return keep is not None and place.strip().isdigit() and int(place) >= keep

    def _league_club_keys(self, limits, leagues, retained_game_ids=()):
        """Find the recipe's club-keyed data and imported squads to drop in one pass."""
        drops = {}
        for section, entries in self.recipe.items():
            if isinstance(entries, dict):
                keys = {k for k in entries if self._league_club_ref(k, limits)}
                if keys:
                    drops[section] = keys
        players = self.recipe.get("players") or {}
        for L in leagues:
            keep = limits[L["name"].strip().lower()]
            for club in L.get("game_clubs") or []:
                tid = str(club["id"])
                if (int(club.get("at", 0)) >= keep and tid not in retained_game_ids
                        and (players.get(tid) or {}).get("newlife_game")):
                    drops.setdefault("players", set()).add(tid)
        return drops

    def drop_league(self, name, keep=0):
        """Forget club data from place `keep` on when editing the size of a league."""
        L = self.league(name)
        limits = {name.strip().lower(): keep}
        for section, keys in self._league_club_keys(limits, [L] if L else []).items():
            for key in keys:
                self.recipe[section].pop(key)
        for cup in self.recipe.get("preseason_cups") or []:
            cup["clubs"] = [ref for ref in cup.get("clubs") or [] if not self._league_club_ref(ref, limits)]
        if L and keep and L.get("game_clubs"):
            L["game_clubs"] = [e for e in L["game_clubs"] if int(e.get("at", 0)) < keep]
            if not L["game_clubs"]:
                L.pop("game_clubs")

    def league_removal_cleanup(self, removed, remaining):
        """Prepare replacements for the club data and references of removed leagues."""
        from .i18n import _

        recipe = self.recipe
        names = {L["name"] for L in removed}
        limits = {name.strip().lower(): 0 for name in names}
        retained_ids = {str(c["id"]) for L in remaining for c in L.get("game_clubs") or []}
        drops = self._league_club_keys(limits, removed, retained_ids)
        changes = {section: {k: v for k, v in recipe[section].items() if k not in keys}
                   for section, keys in drops.items()}
        effects = {"cups": [], "qualification": [], "player_links": []}

        def points_to_removed(ref):
            return self._league_club_ref(ref, limits)

        def lost_player(ref):
            club, slash, _ = str(ref).rpartition("/")
            return bool(slash) and points_to_removed(club)

        # Player references in surviving squads use "<league>/<club place>/<player place>".
        for key, squad in (changes.get("players", recipe.get("players")) or {}).items():
            updates = {}
            for field in ("join", "edits", "roles"):
                refs = squad.get(field)
                if isinstance(refs, dict):
                    keep = {k: v for k, v in refs.items() if not lost_player(v if field == "roles" else k)}
                elif refs:
                    keep = [ref for ref in refs if not lost_player(ref)]
                else:
                    continue
                if len(keep) != len(refs):
                    updates[field] = keep
            if updates:
                if "players" not in changes:
                    changes["players"] = dict(recipe["players"])
                players = changes["players"]
                players[key] = dict(squad, **updates)
                effects["player_links"].append(key)

        cups = recipe.get("preseason_cups") or []
        kept_cups = []
        for i, cup in enumerate(cups, 1):
            if any(points_to_removed(ref) for ref in cup.get("clubs") or []):
                # The field must have exactly 4 or 8 clubs, including a custom host. Retire the
                # affected cup rather than changing its format or substituting invitees.
                effects["cups"].append(cup.get("name") or _("Pre-season Cup %d") % i)
            else:
                kept_cups.append(cup)
        if len(kept_cups) != len(cups):
            changes["preseason_cups"] = kept_cups

        first = recipe.get("europe_first") or {}
        for key, refs in first.items():
            keep = [ref for ref in refs or [] if not points_to_removed(ref)]
            if len(keep) != len(refs or []):
                if "europe_first" not in changes:
                    changes["europe_first"] = dict(first)
                changes["europe_first"][key] = keep
                effects["qualification"].append(dict(B.EUROPE_FIRST).get(key, key))
        ranked_leagues = {name for name in names if not (name.startswith("g") and name[1:].isdigit())}
        for key in ("uefa_rank", "uefa_off", "uefa_suppressed", "uefa_seed"):
            rows = recipe.get(key) or []
            keep = []
            for entry in rows:
                source = entry[0] if key == "uefa_seed" and isinstance(entry, (list, tuple)) and entry else entry
                name = str(source)
                if name in ranked_leagues:
                    effects["qualification"].append(name)
                else:
                    keep.append(entry)
            if len(keep) != len(rows):
                changes[key] = keep

        order = recipe.get("league_order") or []
        order_keys = {"o" + name for name in names}
        keep = [key for key in order if key not in order_keys]
        if len(keep) != len(order):
            changes["league_order"] = keep
        for tag, pack in (recipe.get("packs") or {}).items():
            leagues, players = pack.get("leagues") or [], pack.get("players") or []
            keep_leagues = [name for name in leagues if name not in names]
            keep_players = [ref for ref in players if not points_to_removed(ref)]
            if len(keep_leagues) != len(leagues) or len(keep_players) != len(players):
                if "packs" not in changes:
                    changes["packs"] = dict(recipe["packs"])
                changes["packs"][tag] = dict(pack, leagues=keep_leagues, players=keep_players)
        return changes, effects

    # the lists that hold one value per club of a new league, and what an empty place holds
    # (a league package's Kit Server folders too: they stayed by place, so after Remove club the
    # clubs below wore the next club's kit -- pepponeee98's Serie C, 14.10.)
    PLACE_LISTS = (("club_names", ""), ("club_abbrs", ""), ("club_crests", None), ("club_coaches", ""),
                   ("club_coach_countries", ""),
                   ("club_formations", ""), ("club_ids", ""), ("club_kits", ""), ("club_away_kits", ""),
                   ("kit_folders", ""), ("club_zones", ""), ("parent_clubs", ""))

    def move_club(self, name, k, dst):
        """move the new club at place k of league `name` to the end of league `dst`, with its name,
        short name, crest, manager, formation, id, kits, NewLife id, player changes and every
        reference to it (pre-season cups, packs, players who join from it). None, or why not."""
        from modstudio.i18n import _
        A, D = self.league(name), self.league(dst)
        if not A or not D or A is D:
            return "Pick another league."
        if any(int(e.get("at", -1)) == k for e in A.get("game_clubs") or []):
            return "This is a club of the game: take it out with Club of the game and add it in the other league."
        nA, nD = int(A.get("clubs", 0)), int(D.get("clubs", 0))
        if not 0 <= k < nA:
            return "No such club."
        # foxsen_n 23.11.2026: a club moved to a group of clubs in no league (1 to OTHERS_MAX) was
        # refused by the 10..32 of a league -- after it had left its league, so it was gone. Both
        # ends are checked first, each against its own range
        for L, n in ((A, nA - 1), (D, nD + 1)):
            lo, hi = place_range(L)
            if not lo <= n <= hi:        # translated, then filled in (the page's _(bad) finds no key)
                return (_("A group of clubs in no league takes %d to %d clubs.") if L.get("others")
                        else _("A league takes %d to %d clubs.")) % (lo, hi)
        if self._membership_uses_place(A, k):
            return _("Resolve the club's membership movement before moving it to another league.")
        vals = {key: (list(A.get(key) or []) + [empty] * nA)[k] for key, empty in self.PLACE_LISTS}
        nl_a = list((A.get("newlife") or {}).get("clubs") or [])
        nl_id = nl_a.pop(k) if k < len(nl_a) else None
        src, to = "%s/%d" % (name, k), "%s/%d" % (dst, nD)
        pl = self.players()
        entry = pl.pop(src, None)
        others = [(d, d.pop(src)) for d in self.club_keyed() if src in d]
        MOVING = "<the club that moves>"

        def place(j):                  # a place of league `name` after the move: (league, place)
            return (name, j) if j < k else (dst, nD) if j == k else (name, j - 1)
        joins = []                     # player refs "league/place/n" of league `name`, fixed after
        for c in pl.values():
            for i, r in enumerate(c.get("join") or []):
                club, _s, n = str(r).rpartition("/")
                if club.rpartition("/")[0] == name and club.rpartition("/")[2].isdigit():
                    joins.append((c["join"], i, "%s/%d/%s" % (place(int(club.rpartition("/")[2])) + (n,))))
        for c in self.recipe.get("preseason_cups") or []:
            c["clubs"] = [MOVING if x == src else x for x in c.get("clubs") or []]
        for p in (self.recipe.get("packs") or {}).values():
            p["players"] = [MOVING if x == src else x for x in p.get("players") or []]
        if not self.shift_places(name, k, -1) or not self.shift_places(dst, nD, 1):
            return _("A league takes %d to %d clubs.") % place_range(A)
        for key, empty in self.PLACE_LISTS:
            if vals[key] != empty:
                lst = list(D.get(key) or [])
                D[key] = lst + [empty] * (nD + 1 - len(lst))
                D[key][nD] = vals[key]
        if nl_a or (A.get("newlife") or {}).get("clubs"):
            A.setdefault("newlife", {})["clubs"] = nl_a
        if nl_id:
            lst = list((D.get("newlife") or {}).get("clubs") or [])
            D.setdefault("newlife", {})["clubs"] = lst + [0] * (nD - len(lst)) + [nl_id]
        if entry is not None:
            pl[to] = entry
        for d, v in others:
            d[to] = v
        for lst, i, r in joins:
            lst[i] = r
        for c in self.recipe.get("preseason_cups") or []:
            c["clubs"] = [to if x == MOVING else x for x in c.get("clubs") or []]
        for p in (self.recipe.get("packs") or {}).values():
            p["players"] = [to if x == MOVING else x for x in p.get("players") or []]
        self.touch()
        return None

    def _membership_uses_place(self, league, place):
        moves = (self.recipe.get("membership") or {}).get("movements") or []
        if not moves:
            return False
        name = league["name"]
        game_id = next((e["id"] for e in league.get("game_clubs") or []
                        if int(e.get("at", 0)) == place), None)
        newlife = (league.get("newlife") or {}).get("clubs") or []
        newlife_id = newlife[place] if place < len(newlife) else None
        for move in moves:
            club = move.get("club") or {}
            if club.get("kind") == "ours" and club.get("league") == name and int(club["place"]) == place:
                return True
            if (club.get("kind") == "game" and game_id and str(club.get("id")) == str(game_id)
                    or club.get("kind") == "newlife" and newlife_id and str(club.get("id")) == str(newlife_id)):
                return True
        return False

    def shift_places(self, name, at, delta):
        """insert (delta 1) a new club before place `at` of league `name`, or remove (delta -1)
        the club at place `at`: every list kept per place, the clubs of the game, the player
        changes and the pre-season cups that name its clubs by place move with it. A split
        league's last group takes the difference. Returns False when the league would leave
        leaguebuilder's CLUBS_MIN..CLUBS_MAX clubs (1..OTHERS_MAX for clubs in no league)."""
        L = self.league(name)
        if not L or delta not in (1, -1):
            return False
        n = int(L.get("clubs", 0))
        lo, hi = place_range(L)
        if not lo <= n + delta <= hi or not 0 <= at <= n - (delta < 0):
            return False

        if delta < 0 and self._membership_uses_place(L, at):
            return False
        for move in (self.recipe.get("membership") or {}).get("movements") or []:
            club = move.get("club") or {}
            if club.get("kind") == "ours" and club.get("league") == name:
                place = int(club["place"])
                if place > at or (delta > 0 and place == at):
                    club["place"] = place + delta

        def moved(k):                  # a place's new number, None for the one removed
            if k < at:
                return k
            if delta < 0 and k == at:
                return None
            return k + delta

        for key, empty in self.PLACE_LISTS:
            lst = L.get(key)
            if not lst:
                continue
            lst = list(lst)[:n] + [empty] * max(0, n - len(lst))
            if delta > 0:
                lst.insert(at, empty)
            else:
                lst.pop(at)
            L[key] = lst
        # the NewLife ids by place too: a removed club kept its id, and NewLife's "would play in
        # two leagues" check still found Schalke in a Bundesliga 2 it had left (Discord, lub7628)
        nl = (L.get("newlife") or {}).get("clubs")
        if nl and at < len(nl):
            nl = list(nl)
            if delta > 0:
                nl.insert(at, 0)
            else:
                nl.pop(at)
            L["newlife"]["clubs"] = nl
        if L.get("club_order"):           # request #6: the Select Team order is by place too
            co = [moved(int(k)) for k in L["club_order"]]
            co = [k for k in co if k is not None]
            if co:
                L["club_order"] = co
            else:
                L.pop("club_order")
        gc = []
        for e in L.get("game_clubs") or []:
            k = moved(int(e.get("at", 0)))
            if k is not None:
                gc.append(dict(e, at=k))
        if gc:
            L["game_clubs"] = gc
        else:
            L.pop("game_clubs", None)
        for pl in [self.players()] + self.club_keyed():
            old = {k: pl.pop(k) for k in list(pl) if isinstance(k, str)
                   and k.rpartition("/")[0] == name and k.rpartition("/")[2].isdigit()}
            for k, v in old.items():
                m = moved(int(k.rpartition("/")[2]))
                if m is not None:
                    pl["%s/%d" % (name, m)] = v

        def ref(x):
            if isinstance(x, str) and x.rpartition("/")[0] == name and x.rpartition("/")[2].isdigit():
                m = moved(int(x.rpartition("/")[2]))
                return "" if m is None else "%s/%d" % (name, m)
            return x
        for c in self.recipe.get("preseason_cups") or []:
            c["clubs"] = [ref(x) for x in c.get("clubs") or []]
        for p in (self.recipe.get("packs") or {}).values():
            p["players"] = [r for r in (ref(k) for k in p.get("players") or []) if r]
        L["clubs"] = n + delta
        sp = L.get("split")
        if sp and not L.get("apertura") and sp.get("groups"):
            sp["groups"] = list(sp["groups"])
            sp["groups"][-1] = int(sp["groups"][-1]) + delta
        elif sp and L.get("apertura"):
            sp["groups"] = [n + delta]
        self.touch()
        return True

    def free_world(self, stem=DEFAULT_WORLD):
        """B399 (10.11.): a name for a new world that no world has yet -- _FL26MyWorld, else
        _FL26MyWorld2, 3, ... New world named every world _FL26MyWorld, and its first change was
        saved by itself into recipes\\_FL26MyWorld.json: over the recipe of the player's world of
        that name (55 leagues became one). Taken: a world in the game's livecpk or content folders
        (worlds.check_name), and a recipe copy Mod Studio keeps of a world (recipes\\*.json)"""
        try:
            kept = {n[:-5].lower() for n in os.listdir(self.copies_dir()) if n.lower().endswith(".json")}
        except (OSError, ImportError):
            kept = set()
        game = getattr(self.app, "game", None)
        from modstudio import worlds as WL
        for i in range(1, 10000):
            name = stem if i == 1 else "%s%d" % (stem, i)
            if name.lower() in kept:
                continue
            if game is not None and getattr(game, "livecpk_dir", None):
                try:
                    if WL.check_name(game, name):
                        continue
                except (OSError, TypeError, AttributeError):
                    pass
            return name
        return stem

    def copy_taken(self, world):
        """B399: recipes\\<world>.json is the recipe copy of another world than the open one (a
        name the open world must not take: its next autosave would go into that file)"""
        try:
            p = os.path.join(self.copies_dir(), world + ".json")
        except ImportError:
            return False
        return os.path.exists(p) and _key(p) not in self._own

    def untouched(self):
        """the open world is the empty one of New world or of a first start, and nothing was done
        with it yet (no file, no copy, no change)"""
        r = self.recipe
        return (not self.path and not self.dirty and not self._own and not r.get("leagues")
                and not any((r.get("edits") or {}).values()) and not r.get("players"))

    def claim(self, path):
        """the recipe copy at `path` is the open world's own (Rename world moved it with the world)"""
        if path:
            self._own.add(_key(path))

    def owns(self, path):
        return bool(path) and _key(path) in self._own

    def _let_go(self, new):
        """B480: the recipe open till now and its copy for Undo go to letgo's thread, freed there in
        small steps. Freed here, by `self.recipe = new`, the GigaPack's (220,000 players) kept
        Python's lock with the window's thread inside it: 7.2 s of a stopped window at the end of
        Make it editable (the exe test of beta4o, hangstacks: adopt -> PyObject_SetAttr -> Py_Dealloc)"""
        from . import letgo
        old = getattr(self, "recipe", None)
        letgo.drop(*[x for x in (old, getattr(self, "_snap", None), getattr(self, "_undo", None),
                                 getattr(self, "_redo", None)) if x is not None and x is not new])
        del old

    def new(self):
        self._let_go(None)
        self.recipe, self.path, self.dirty = blank(self.free_world()), None, False
        self._synced = {}
        self._own = set()
        self._forget()
        self._open_next(None)
        self.changed.emit()

    def _open_next(self, path):
        """B107: the next start opens the world open now. New world and Open left last_recipe on the
        world before, so a world deleted and replaced by a new, untouched one came back at the next
        start"""
        st = getattr(self.app, "settings", None)
        if not isinstance(st, dict) or st.get("last_recipe") == path:
            return
        st["last_recipe"] = path
        try:
            self.app.save_settings()
        except (AttributeError, OSError):
            pass

    def open(self, path, copy=False):
        """load a recipe; copy=True for the copy Build keeps (keep_copy): Save then asks for a name"""
        self.adopt(bigjson.load(open(path, encoding="utf-8")), path, copy)

    def adopt(self, r, path, copy=False, snap=None):
        """a recipe read already becomes the open one: open() without the reading, for a recipe read
        off the window's thread (the Modpack's is 132 MB, 1.4 s of json.load)"""
        if not str(r.get("world", "")).startswith("_FL26"):
            raise B.BuildError("the world name must start with _FL26")
        if B.is_plan(r):
            # B224: a world's leaguebuilder-plan.json opened as a world (a tester took the one in
            # a downloaded world's folder, and every start then crashed counting its clubs). The
            # recipe it was built from, read back as My world does; Save asks for a name, so the
            # world's own plan is never written over
            if not self.base:
                raise B.BuildError("this is the plan of a built world, not a world file: "
                                   "put the world in the game and open it in My world")
            r, copy, snap = B.recipe_from_plan(r, self.base), True, None
            whole = False
        else:
            whole = "leagues" in r and "edits" in r
        r.setdefault("leagues", [])
        r.setdefault("edits", {})
        r.setdefault("players", {})
        if (r.get("concacaf") or {}).get("version") in (2, 3):
            r["concacaf"] = B.concacaf.integration_configuration(r["concacaf"])
        self._let_go(r)
        self.recipe, self.path, self.dirty = r, None if copy else path, False
        self._synced = {}
        if whole:
            self._mark_synced(path)
        try:
            self._size = os.path.getsize(path)      # a big one is saved by a worker (_autosave_bg)
        except (OSError, TypeError):
            self._size = 0
        # B399: the file it was read from is its own; with copy, the copy under its name too (Build's
        # copy of it, or a world's plan read back: that world's recipe)
        self._own = set()
        self.claim(path)
        if copy:
            try:
                self.claim(os.path.join(self.copies_dir(), str(r.get("world", "")) + ".json"))
            except ImportError:
                pass
        self._forget(snap)
        self._open_next(path)
        self.changed.emit()

    def save(self, path=None):
        path = path or self.path
        self._write(path)
        self.path, self.dirty = path, False
        self.changed.emit()

    def copies_dir(self):
        from modstudio.app import APPDIR
        return os.path.join(APPDIR, "recipes")

    def keep_copy(self, ready=None):
        """write the recipe to %APPDATA%\\FL26ModStudio\\recipes\\<world>.json and return that path.
        Build keeps one there each time, and the next start opens the latest recipe again, so the
        leagues are not lost when Mod Studio is closed without Save recipe (GitHub #40). The
        recipe's own file, its name and the unsaved mark are not touched.

        B399: a copy of that name that is not the open world's own (another world's recipe) is never
        written over: it is moved aside first, to <world>.json.prev (.prev2, .prev3, ...: one kept
        aside before is not replaced either), and the status bar says where it is. For a world kept
        in a file of its own (Open a world..., Save as) Build's copy of the same name is that world's
        from an earlier session: one .prev of it, replaced the next time."""
        d = self.copies_dir()
        os.makedirs(d, exist_ok=True)
        p = os.path.join(d, self.recipe["world"] + ".json")
        aside = None
        if os.path.exists(p) and _key(p) not in self._own:
            aside = p + ".prev"
            n = 2
            while not self.path and os.path.exists(aside):
                aside, n = "%s.prev%d" % (p, n), n + 1
            os.replace(p, aside)
        if ready:                   # written already, next to it (_autosave_bg)
            os.replace(ready, p)
            self._mark_synced(p)
        else:
            self._write(p)
        self.claim(p)
        if aside and not self.path:
            try:
                from modstudio.i18n import _
                self.app.status(_("Another world's recipe had the name %s: it is kept in %s.")
                                % (self.recipe["world"], aside))
            except Exception:
                pass
        return p

    def keep_copy_bg(self, done):
        """keep_copy() with the recipe's text made and written by a worker, in small steps (bigjson),
        then put in place on the window's thread; done(path, or None when it could not be written).
        B480 (16.11.2026): Build's keep_copy on the window's thread stood it still 2.1-2.4 s with the
        GigaPack's 260 MB recipe (json.dumps). Same text as keep_copy writes. The caller keeps the
        recipe from changing meanwhile (Build's buttons off); a change made under it anyway (another
        page) writes the copy again; done(None) for a disk that refuses it"""
        from modstudio.ui import run_job
        try:
            d = self.copies_dir()
            os.makedirs(d, exist_ok=True)
            tmp = os.path.join(d, self.recipe["world"] + ".json.keep.tmp")
        except (OSError, KeyError, TypeError, ImportError):
            done(None)
            return
        recipe, gen = self.recipe, getattr(self, "_gen", 0)

        def job(_progress):
            text = self._text(recipe, steps=True)
            with open(tmp, "w", encoding="utf-8") as f:
                for i in range(0, len(text), 1 << 22):
                    f.write(text[i:i + (1 << 22)])
            return len(text)

        def moved():
            """changed while the worker wrote it (another page): a copy of what is open now"""
            if getattr(self, "_gen", 0) == gen and self.recipe is recipe:
                return False
            try:
                os.remove(tmp)
            except OSError:
                pass
            self.keep_copy_bg(done)
            return True

        def landed(n):
            if moved():
                return
            try:
                path = self.keep_copy(ready=tmp)
                self._size = n
            except (OSError, KeyError, TypeError):
                path = None
            done(path)

        def failed(_tb):
            if moved():
                return
            try:
                os.remove(tmp)
            except OSError:
                pass
            done(None)
        run_job(job, landed, failed)

    def _text(self, recipe, steps=False):
        """the recipe as its file's text. steps: in small steps (bigjson), for a worker thread:
        the same text, and the window keeps its turns"""
        clean = dict(recipe)
        clean["players"] = {k: v for k, v in (clean.get("players") or {}).items()
                            if v.get("edits") or v.get("add") or v.get("remove") or v.get("join")
                            or v.get("coach_portrait") or v.get("stadium")}
        if steps:
            return bigjson.dumps(clean, indent=1, ensure_ascii=False)
        # dumps, not dump: dump() streams through the pure-Python encoder, 2.6 s on the Modpack's
        # 132 MB recipe against 0.9 s (the window stood still on a switch, coldstart 17.10.)
        return json.dumps(clean, indent=1, ensure_ascii=False)

    def _write(self, path):
        text = self._text(self.recipe)
        self._size = len(text)
        with open(path + ".tmp", "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(path + ".tmp", path)
        self._mark_synced(path)

    def _mark_synced(self, path):
        """path holds the open recipe as it is now (read from it or written to it at this _gen)"""
        if not path:
            return
        if not hasattr(self, "_synced"):
            self._synced = {}
        self._synced[_key(path)] = (getattr(self, "_gen", 0), _file_stamp(path))

    def same_as_file(self, path):
        """True when the file at path is the open recipe as it is now: read from it or written to
        it since the last change, and the file not changed since. Home asks it before reading Build's
        copy back to compare (27.11.2026: the GigaPack's 260 MB copy, 3.8 s of a stopped window
        each time Home opened after a start)"""
        got = getattr(self, "_synced", {}).get(_key(path)) if path else None
        return bool(got) and not self.dirty and got[0] == getattr(self, "_gen", 0) \
            and got[1] is not None and got[1] == _file_stamp(path)
