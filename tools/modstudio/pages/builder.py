"""League Builder: new leagues, their clubs, the game's own leagues and clubs, and the build.

Every page edits app.project.recipe (modstudio/project.py); leaguebuilder.py does the work.
"""
import contextlib, csv, html, io, json, os, re
from collections import Counter, defaultdict
from shiboken6 import isValid

from PySide6.QtCore import Qt, QEvent, QEventLoop, QObject, QSignalBlocker, QSize, QTimer, Signal
from PySide6.QtGui import QPixmap, QImage, QIcon, QColor, QBrush, QKeySequence, QShortcut, QPainter, QPainterPath
from PySide6.QtWidgets import (QBoxLayout, QCheckBox, QComboBox, QDialog, QDialogButtonBox, QFormLayout, QFrame,
                               QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                               QPlainTextEdit, QPushButton, QRadioButton, QSpinBox, QSplitter,
                               QTableWidget, QTableWidgetItem, QTreeWidget, QTreeWidgetItem, QVBoxLayout, QWidget,
                               QFileDialog, QButtonGroup, QHeaderView, QAbstractItemView,
                               QMessageBox, QScrollArea, QApplication, QCompleter, QToolButton, QMenu,
                               QColorDialog, QGridLayout, QSizePolicy, QStackedWidget)

import leaguebuilder as B
import lbplayers
import lbstadiums
import fl26world
import uefakey
from .. import theme
from .. import servers as S
from .. import newlife as N
from .. import access
from .. import apart
from .. import filecache, gamecrest, league_artwork
from ..country_picker import CountryChoice, CountryPicker
from ..i18n import _, tr
from ..pickers import LeaguePicker, recipe_league_choices, search_text
from ..competition_catalog import CONFEDERATIONS, set_modern_mode, MODERN_WARNING
from .. import qualification_data as Q
from .division_exchange import DivisionExchange
from ..backups import snapshot
from ..ui import Fold, Page, section, hint, row, ask, error, info, run_job, helpmark, helped, can_write, denied_box, denied, copy_id
from ..ui import FlowLayout, save_switch, save_note, in_steps, next_turn, shown_world, old_set_ok, suppress_cell_highlight
from ..project import is_27, follow_club_renames

EURO_WORLD = "_FL26Euro"


def database_note(project):
    """a warning for the build log when a database mod's tables are switched on but the world is
    built from the game's plain ones (#36): the world's copy of the tables would hide the mod's"""
    mods = project.other_databases()
    if not mods:
        return ""
    return _("CAREFUL: %s has its own database tables, but this world is built from the game's plain ones "
             "(Settings). The world carries a copy of the tables and sits above it in sider.ini, so the "
             "leagues and clubs of %s would go back to the plain game's. To keep them, point Settings > "
             "game tables to its common\\etc\\pesdb folder and build again.") % (", ".join(mods), ", ".join(mods))


def kits_note(project, game):
    """B218: a warning when the world's new clubs get no kit: no kits file beside the tables, none
    unpacked from the game and no mod that has one"""
    if not any(B.new_club_count(L) for L in project.recipe["leagues"]) or B.kits_for(project.base, game):
        return ""
    return _("CAREFUL: no kits file (UniformParameter.bin) was found beside your tables, unpacked from the game "
             "or in another mod, so the new clubs have no kit and the game calls them unlicensed. Unpack the "
             "game's tables (Settings) and build again.")


# the game's groups of clubs in no league (leaguebuilder.OTHERS), as Select Team names them
def others_labels():
    return {"europe": _("Other European teams"), "latam": _("Other Latin American teams"),
            "asia": _("Other Asia-Oceania teams"), "africa": _("Other Africa teams"), "classic": _("Classic Teams")}


def exhibition_note(pl):
    """a warning for the build log when the world has exhibition leagues: the game's team list
    for a new Master League career is the one Kick Off uses, so their clubs are in it"""
    ex = [p["name"] for p in pl["leagues"] if p.get("exhibition")]
    if not ex:
        return ""
    return _("CAREFUL: %s is for exhibition matches only, but its clubs still show in the team list when you "
             "start a Master League career (the game has one list for both). Do not pick one of them: their "
             "league never plays a season.") % ", ".join(ex)           # the world "Only the new European cups" builds (#36)
PICTURES = "Pictures (*.png *.jpg *.jpeg *.bmp *.gif *.webp);;All files (*.*)"
ALL_CLUBS = -1
# the European competitions a league place can lead to (fl26world.COMPETITIONS), short names for
# the league list
SHORT = {0: "UCL", 1: "UEL", 2: "UECL", 3: "LIB", 4: "LIB-Q", 5: "AFC", 6: "CAF CL", 7: "CAF CC",
         8: "AFC CL2", 9: "SUD", 10: "UCL-Q", 11: "UEL-Q", 12: "UECL-Q", 13: "CONCACAF", 14: "OFC CL", 15: "AFC CHL",
         16: "LIB-F1", 17: "LIB-F2", 18: "LIB-F3", 19: "SUD-1"}
TOP_FLIGHT = [[1, 10], [2, 1], [3, 2]]     # the preset: 1st UCL qualifying, 2nd UEL, 3rd UECL
# the preset by the country's confederation (Country.bin): Asia to the AFC Champions League and
# Champions League Two, South America to the Libertadores and the Sudamericana, Africa to the CAF
# Champions League and Confederation Cup, North and Central America to the CONCACAF Champions Cup,
# Oceania to the OFC Champions League; everyone else keeps the European one
PRESETS = {
    3: ("Top flight: 1st and 2nd AFC Champions League, 3rd AFC CL Two",
        "1st and 2nd to the AFC Champions League, 3rd to the AFC Champions League Two",
        [[1, 5], [2, 5], [3, 8]]),
    # the qualifying round has no pool club: a place of ours there takes a shipped club's
    # (fl26swiss cont_standins, issue #33)
    4: ("Top flight: 1st-3rd Libertadores, 4th qualifying, 5th-6th Sudamericana",
        "1st to 3rd to the Copa Libertadores, 4th to its qualifying rounds, 5th and 6th to the Copa Sudamericana",
        [[1, 3], [2, 3], [3, 3], [4, 4], [5, 9], [6, 9]]),
    5: ("Top flight: 1st and 2nd CAF Champions League, 3rd Confederation Cup",
        "1st and 2nd to the CAF Champions League, 3rd to the CAF Confederation Cup",
        [[1, 6], [2, 6], [3, 7]]),
    6: ("Top flight: 1st-4th CONCACAF Champions Cup",
        "1st to 4th to the CONCACAF Champions Cup (a knockout; MLS fills the rest of it)",
        [[1, 13], [2, 13], [3, 13], [4, 13]]),
    7: ("Top flight: 1st and 2nd OFC Champions League",
        "1st and 2nd to the OFC Champions League",
        [[1, 14], [2, 14]]),
}
UEFA_PRESET = ("Top flight: 1st UCL qualifying, 2nd UEL, 3rd UECL",
               "1st to the Champions League qualifying, its August play-off (the winner plays the Champions "
               "League, the loser the Europa League), 2nd to the Europa League, 3rd to the Conference League",
               TOP_FLIGHT)


_PIXMAPS = {}
_MADE = set()       # the keys of _PIXMAPS with a picture: what warm() looks at (no QPixmap off this thread)


def pixmap(path, size, kit=None):
    """a small picture of `path`; with no path, the shield a NewLife club's shirt (`kit`) gives.
    0.2.4: kept while the file stays the same (the Leagues page made 114 crests again on every
    visit: 1.6 s of the 4.5 s it took to open on the Modpack)"""
    if not path and not kit:
        return None
    # (a stamp seen in the last seconds: warm() asks for the same ones just before, in a worker; on
    # the window's thread the 317 logos of a fill were 317 questions to a busy disk, B480 17.11.)
    key = (path, filecache.recent_stamp(path), size) if path else (repr(kit), size)
    if key in _PIXMAPS:
        return _PIXMAPS[key]
    pm = _pixmap(path, size, kit, key[1] if path else None)
    if len(_PIXMAPS) > 4000:
        _MADE.clear()
        _PIXMAPS.clear()
    _PIXMAPS[key] = pm
    if pm is not None:
        _MADE.add(key)
    return pm


_PNG = {}           # (path, stamp, size): the small picture as PNG, made ahead by warm()


def warm(paths, sizes):
    """make the small pictures of `paths` ahead, off the window's thread (PIL only; the QPixmap is
    made on the window's thread from the PNG): the Modpack's 86 league logos took 1.5 s of a
    switch with the window standing still (coldstart, 17.10.)"""
    import lbassets
    for path in paths:
        if not path or not os.path.isfile(path):
            continue
        for size in sizes:
            key = (path, filecache.stamp(path), size)
            # B480 (16.11.2026): _MADE, not _PIXMAPS[key]: the QPixmap that line held for a moment
            # was the last one left when the window's thread cleared _PIXMAPS meanwhile (over 4000
            # pictures: the GigaPack's crests on the Clubs page), and a QPixmap freed on this thread
            # closed Mod Studio (access violation, the stall probe at the end of a zip install)
            if key in _PNG or key in _MADE:
                continue
            try:
                buf = io.BytesIO()
                lbassets.preview(path, size).save(buf, "PNG")
                _PNG[key] = buf.getvalue()
            except Exception:
                pass


def _pixmap(path, size, kit, st=None):
    try:
        ready = _PNG.pop((path, st if st is not None else filecache.stamp(path), size), None) if path else None
        if ready:
            pm = QPixmap()
            pm.loadFromData(ready, "PNG")
            return pm
        if path:
            import lbassets
            im = lbassets.preview(path, size)
        else:
            import shieldcrest
            im = shieldcrest.shield(kit, "", size * 2)
            if im is None:
                return None
            im = im.resize((size, size))
        buf = io.BytesIO()
        im.save(buf, "PNG")
        pm = QPixmap()
        pm.loadFromData(buf.getvalue(), "PNG")
        return pm
    except Exception:
        return None


def division_groups(leagues):
    """Leagues whose parent divisions lead to the same root at the same depth."""
    parents = {L["name"].strip().lower(): str(L.get("above") or "").strip().lower() for L in leagues}
    divisions = defaultdict(list)
    for name, above in parents.items():
        if not above:
            continue
        root, depth, seen = above, 1, {name}
        while parents.get(root) and root not in seen and not root.isdigit():
            seen.add(root)
            root = parents[root]
            depth += 1
        if root not in seen:
            divisions[root, depth].append(name)
    groups = {}
    for members in divisions.values():
        group = frozenset(members)
        groups.update((name, group) for name in group)
    return groups


def drop_zone_borders(leagues, gone, groups, before):
    """Clean border targets that disappeared or left the survivor's division."""
    for L in leagues:
        borders = L.get("zone_border")
        if not borders:
            continue
        name = L["name"].strip().lower()
        group = groups.get(name, frozenset())
        old_group = before.get(name, frozenset())
        if len(group) < 2 and group != old_group:
            L.pop("zone_border")
        elif isinstance(borders, list):
            separated = old_group - group

            def lost(entry):
                if not isinstance(entry, dict):
                    return False
                target = str(entry.get("to", "")).strip().lower()
                return target in gone or target in separated

            keep = [entry for entry in borders if not lost(entry)]
            if len(keep) != len(borders):
                if keep:
                    L["zone_border"] = keep
                else:
                    L.pop("zone_border")


# the competitions leaguebuilder.validate_modern_conmebol_access counts, with its own labels
CONMEBOL_PLACES = ((3, "Libertadores groups"), (fl26world.LIB_F1, "Libertadores Fase 1"),
                   (fl26world.LIB_F2, "Libertadores Fase 2"), (fl26world.LIB_F3, "Libertadores Fase 3 direct"),
                   (9, "Copa Sudamericana groups"), (fl26world.SUD_FIRST, "Copa Sudamericana Fase 1"))


def conmebol_lost_text():
    """the heading of conmebol_places_lost's lines, in Remove's review and the page's log"""
    return _("Modern CONMEBOL places go with these leagues: Build will not start until other South American "
             "leagues or countries get them (Cups > Continental > CONMEBOL > Qualification).")


def conmebol_places_lost(recipe, removed):
    """B537 (28.11.2026, rc0411c D3b on k9): 169 leagues of the editable GigaPack removed, the
    first leagues of Bolivia, Ecuador, Peru, Uruguay and Venezuela among them, and Build and
    install stopped at once on "modern CONMEBOL setup is incomplete: Libertadores groups ..."
    (leaguebuilder.validate_modern_conmebol_access needs the whole field); Remove had said nothing
    of it. With the modern CONMEBOL competitions on, the removed leagues' places in them, one line
    a league ("<league>: Libertadores groups 2, ..."), for Remove's review; [] otherwise"""
    try:
        if not B.recipe_has_modern_conmebol(recipe):
            return []
    except B.BuildError:            # a "conmebol" Build itself refuses: Build says so
        return []
    out = []
    for L in removed:
        got = Counter()
        for e in L.get("europe") or []:
            try:
                got[int(e[1])] += 1
            except (TypeError, ValueError, IndexError):
                continue
        parts = ["%s %d" % (label, got[comp]) for comp, label in CONMEBOL_PLACES if got[comp]]
        if parts:
            out.append("%s: %s" % (L["name"], ", ".join(parts)))
    return out


def plan_league_removal(project, names):
    """Prepare the shared removal path for the Leagues page and its legacy Remove action."""
    leagues = project.recipe["leagues"]
    names = set(names)
    removed = [L for L in leagues if L["name"] in names]
    if not removed:
        return removed, {}, {}
    names = {L["name"] for L in removed}
    gone = {name.strip().lower() for name in names}
    remaining = [dict(L) for L in leagues if L["name"] not in names]
    detached = set()
    for L in remaining:
        above = L.get("above")
        if isinstance(above, str) and not above.isdigit() and above.strip().lower() in gone:
            L.pop("above")
            detached.add(L["name"])

    before, after = division_groups(leagues), division_groups(remaining)
    drop_zone_borders(remaining, gone, after, before)
    changes, effects = project.league_removal_cleanup(removed, remaining)
    originals = {L["name"]: L for L in leagues}
    changed_children = set()
    effects.update(divisions=[], playoffs=[], borders=[], relegation=[], trophies=[])
    game_names = dict(project.parents)
    for L in leagues:
        name, above = L["name"], L.get("above")
        if above in (None, ""):
            continue
        key = name.strip().lower()
        if name in names and isinstance(L.get("playoff"), dict) and L["playoff"].get("with"):
            effects["playoffs"].append(name)
        if name in names or name in detached:
            label = game_names.get(int(above), above) if str(above).isdigit() else above
            effects["divisions"].append(f"{name} -> {label}")
        if before.get(key) != after.get(key):
            changed_children.add(str(above).strip().lower())

    for L in remaining:
        name = L["name"]
        key = name.strip().lower()
        playoff = L.get("playoff")
        if isinstance(playoff, dict) and playoff:
            partners = {str(p).strip().lower() for p in playoff.get("with") or []}
            separated = before.get(key, frozenset()) - after.get(key, frozenset())
            if name in detached or partners & gone or partners & separated:
                L.pop("playoff")
                L.pop("playoff_name", None)
                # Apertura/Clausura uses the same logo field for its own playoffs.
                if not L.get("apertura"):
                    L.pop("playoff_logo", None)
                effects["playoffs"].append(name)
        if name in detached and L.get("trophy"):
            effects["trophies"].append(L.get("trophy_name") or name)
            # A trophy is attached to a lower tier and cannot move with it to the top tier.
            L.pop("trophy")
        if L.get("zone_border") != originals[name].get("zone_border"):
            effects["borders"].append(name)
        if key in changed_children and "relegate" in L:
            L.pop("relegate")
            effects["relegation"].append(name)

    effects["qualification"].extend(L["name"] for L in removed if L.get("europe") or L.get("europe_pre"))
    effects["conmebol"] = conmebol_places_lost(project.recipe, removed)      # B537
    changes["leagues"] = [originals[L["name"]] if L == originals[L["name"]] else L for L in remaining]
    return removed, changes, effects


def apply_league_removal(project, changes):
    if not changes:
        return
    for key, replacement in changes.items():
        current = project.recipe.get(key)
        if isinstance(current, dict) and isinstance(replacement, dict):
            current.clear()
            current.update(replacement)
        elif isinstance(current, list) and isinstance(replacement, list):
            current[:] = replacement
        else:
            project.recipe[key] = replacement
    project.touch(separate_undo=True)


def europe_text(L, fl27=False, *, rows=None):
    marks = Q.preliminary_index(L.get("europe_pre")) if fl27 else {}
    parts = []
    if rows is None:
        rows = L.get("europe") or []
    for pos, comp in sorted(rows, key=lambda e: (int(e[0]) == B.CUP_WINNER, e[0])):
        destination = Q.qualify_destination(int(pos), int(comp), marks)
        label = _(Q.QUALIFYING_NAMES[destination[0]]) if isinstance(destination, tuple) else SHORT.get(comp, comp)
        parts.append("%s %s" % (_("cup winner") if int(pos) == B.CUP_WINNER else pos, label))
    return ", ".join(parts)


def world_dir(g, world):
    """the world's folder in livecpk; "" without a game or a world"""
    return os.path.join(g.livecpk_dir, world) if world and g.ok() else ""


def world_crest(wdir, tid):
    """the crest the build wrote for team `tid` in the world folder, or None (B89: a world from a
    zip has no source pictures, only these)"""
    if not wdir or tid is None:
        return None
    p = os.path.join(wdir, "common", "render", "symbol", "flag", "e_%06d_r.png" % int(tid))
    return p if os.path.isfile(p) else None


# B591/B597 (07.12.2026): a Build of the editable GigaPack took 19 minutes on our test PC and 110 on
# sunde's, and the log said where only on the window, with no time beside it -- gone when the window
# closed. Each background run (Build, Switch on, Export ...) now also writes its lines, each with the
# minutes and seconds since it started, to %APPDATA%\FL26ModStudio\last-run.log; the run before it is
# kept as last-run.prev.log. A file Mod Studio cannot write changes nothing else.
RUN_LOG = "last-run.log"


def run_log_path():
    from ..app import APPDIR
    return os.path.join(APPDIR, RUN_LOG)


def run_log_open(what):
    """the file of this run's log, its first line the date, the version and what runs; None when
    it cannot be written"""
    import time
    from .. import VERSION
    path = run_log_path()
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if os.path.exists(path):
            os.replace(path, path[:-len(".log")] + ".prev.log")
        f = open(path, "w", encoding="utf-8", errors="replace")
        f.write("%s  Mod Studio %s  %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), VERSION, what))
        f.flush()
        return f
    except (OSError, ValueError):
        return None


def run_log_write(f, t0, text):
    """text's lines, each after the time since t0 (m:ss)"""
    if f is None:
        return
    import time
    m, s = divmod(int(time.monotonic() - t0), 60)
    try:
        for line in tr(str(text)).splitlines() or [""]:
            f.write("%3d:%02d  %s\n" % (m, s, line))
        f.flush()
    except (OSError, ValueError):
        pass


def run_log_close(f, t0, err=None):
    if f is None:
        return
    import time
    if err:
        run_log_write(f, t0, err)
    run_log_write(f, t0, "-- %s after %d s" % ("stopped" if err else "finished", int(time.monotonic() - t0)))
    try:
        f.close()
    except OSError:
        pass


def world_logo(wdir, cid):
    """the league logo the build wrote for competition `cid`, or None"""
    if not wdir or cid is None:
        return None
    p = os.path.join(wdir, "common", "render", "symbol", "emblemLc", "emb_%04d_l.png" % int(cid))
    return p if os.path.isfile(p) else None


_PLAN_READS = {}    # plan path: [then, ...] waiting for a worker that reads it (built_plan then=)
_PLAN_BAD = {}      # plan path: its stamp when a worker could not read it (built_plan then=)


def built_plan(g, world, then=None):
    """the world folder's leaguebuilder-plan.json, what the last Build made; None before the first.

    then: for the window's thread. A plan not read yet (or changed since) is read by a worker, and
    None comes back now; then() runs on the window's thread when it is read (the page fills again).
    B480 (17.11.2026): the GigaPack's plan is 286 MB, and the first opening of Leagues after a start
    read it here -- 9 s of a stopped window in the exe test of beta4p"""
    if not world or not g.ok():
        return None
    path = os.path.join(g.livecpk_dir, world, "leaguebuilder-plan.json")
    import threading
    if then is not None and threading.current_thread() is threading.main_thread():
        have = filecache.json_kept(path)
        if have is not None:
            return have[0]
        if not os.path.isfile(path):
            return None
        if path in _PLAN_BAD and _PLAN_BAD[path] == filecache.stamp(path):
            return None                   # it did not read, and it is as it was: not read again
        if path in _PLAN_READS:
            if then not in _PLAN_READS[path]:
                _PLAN_READS[path].append(then)
            return None
        _PLAN_READS[path] = [then]

        def read(_progress):
            # beta4s 18.11.2026: a plan that does not read (cut short, not JSON) is noted with its
            # stamp -- then() fills the page again, the fill asks again, and the window went on reading
            # it in a worker and filling the page, turn after turn, for as long as the page was open
            st = filecache.stamp(path)
            try:
                filecache.json_file(path)
                _PLAN_BAD.pop(path, None)
            except (OSError, ValueError):
                _PLAN_BAD[path] = st

        def over(*_a):
            for fn in _PLAN_READS.pop(path, []):
                try:
                    fn()
                except Exception:
                    pass
        run_job(read, over, over)
        return None
    try:
        return filecache.json_file(path)
    except (OSError, ValueError):
        return None


class LineageAsk(B.BuildError):
    """plan_of: idledger.LedgerAsk -- the author says which world it is (BuildPage.ask_lineage)"""
    def __init__(self, text, ask):
        super().__init__(text)
        self.ask = ask


class MainAsk(QObject):
    """fn(x) on the window's thread, called from a worker that waits for its answer (B533: Build's
    Retire question while the build process waits). Made on the window's thread; called from a
    worker only (from the window's own thread a blocking queued call would wait for itself)"""
    asked = Signal(object)

    def __init__(self, fn):
        super().__init__()
        self.fn, self.answer = fn, None
        self.asked.connect(self._run, Qt.BlockingQueuedConnection)

    def _run(self, x):
        self.answer = self.fn(x)

    def __call__(self, x):
        self.answer = None
        self.asked.emit(x)
        return self.answer


def plan_of(r, base, game, src=None, warn=False):
    """leaguebuilder.plan of the recipe r; the leagues of the last Build keep their ids (a career, Kit
    Server and scoreboard maps hold them). No window work: it runs in a worker (BuildPage.plan_bg).
    17.11.2026: a world shared before (an id ledger, idledger.find; src: the recipe's file) keeps the
    ids of the version shared last instead, and Build checks that none of them went (pl["id_ledger"])"""
    import idledger
    notes = []
    try:
        path, led = idledger.find(r, src, game.livecpk_dir if game.ok() else None, notes)
    except idledger.LedgerAsk as e:
        raise LineageAsk(str(e), e)
    except idledger.LedgerError as e:
        raise B.BuildError(str(e))
    idledger.keep_found(path, led, game.livecpk_dir if game.ok() else None, notes)   # 21.11.: the zip's, for the next Build
    if led is None:
        pl = B.plan(r, base, built_plan(game, r["world"]))
    else:
        pl = B.plan(idledger.pinned_recipe(idledger.absolute_ledger(r, src), led), base, led["plan"])
        pl["id_ledger"] = path
        if warn:                          # Check the plan (ledger_note): the ledger is read once, here
            pl["id_check"] = {"version": led.get("version"),
                              "probs": idledger.plan_warnings(pl, led, (pl.get("settings") or {}).get(idledger.RETIRE_KEY))}
    if notes:                             # Check the plan and Build say them (ledger_note, build)
        pl["id_notes"] = notes
    return pl


def wrapped(label):
    label.setWordWrap(True)
    return label


def datetime_today():
    import datetime
    return datetime.date.today().strftime("%d.%m.%Y")


def ledger_note(pl, log):
    """Check the plan: which version's ids the Build keeps, and what of it the plan will most
    likely drop (idledger.plan_warnings; Build's own check at the end is the one that counts)"""
    for t in pl.get("id_notes") or []:    # which ledgers were left out, a ledger taken from a zip (find)
        log("\n" + tr(t))
    if not pl.get("id_ledger"):
        return
    import idledger
    got = pl.pop("id_check", None)
    if got is None:
        try:
            led = idledger.load(pl["id_ledger"], pl.get("world"))
        except idledger.LedgerError as e:
            log("\n" + tr(str(e)))
            return
        if led is None:
            return
        got = {"version": led.get("version"),
               "probs": idledger.plan_warnings(pl, led, (pl.get("settings") or {}).get(idledger.RETIRE_KEY))}
        del led
    probs, version = got["probs"], got["version"]
    if not probs:
        log("\n" + _("Ids: kept as in %s, the version you shared last -- its careers go on with this "
                     "Build (the players are checked at the Build).") % version)
        return
    log("\n" + _("Warning: this plan drops ids of %s, the version you shared last (%s). Build will stop and "
                 "ask you to retire them, or put them back:") % (version, idledger.summary(probs)))
    for line in idledger.problem_lines(probs, 12):
        log("  " + tr(line))


def built_league(g, world, name, built=None):
    """what the last Build gave a league: its ids (cid, rid) and its clubs' team ids (teams);
    {} before the first Build, and for a league added since. `name` may be the league itself: one
    renamed since is found under a name it had (built_as, as leaguebuilder.plan finds it)"""
    built = built if built is not None else built_plan(g, world)
    return find_built_league(built_league_index(built), name)


def built_league_index(plan):
    return {row.get("name"): row for row in (plan or {}).get("leagues") or [] if isinstance(row, dict)}


def find_built_league(index, league):
    if isinstance(league, dict):
        names = [league.get("name"), *reversed(league.get("built_as") or [])]
    else:
        names = [league]
    return next((index[name] for name in names if name in index), {})


def league_logo_preview(league, size, directory, index):
    preview = pixmap(league.get("logo"), size)
    if preview is not None:
        return preview
    return pixmap(world_logo(directory, find_built_league(index, league).get("cid")), size)


def built_logo(project, L):
    """the logo the last Build wrote for the recipe's league L in the world folder, when L's own
    logo picture is not on this PC (a world from a zip: Leagues shows the same, B89); else None"""
    if not L or not L.get("logo") or os.path.exists(L["logo"]):
        return None
    g = getattr(getattr(project, "app", None), "game", None)
    world = project.recipe.get("world")
    try:
        return world_logo(world_dir(g, world), built_league(g, world, L).get("cid")) if g else None
    except (OSError, ValueError, AttributeError, TypeError):
        return None


_COPIES = {}        # plan path: (its stamp, {picture path: [world-folder files]}) (world_copy)
_COPIES_WAIT = {}   # plan path: [then, ...] waiting for the worker that makes it


def world_copies(g, world, base, then=None):
    """{picture path: [the world-folder files the last Build made of it]} of every picture of the
    last Build's plan that is not on this PC (leaguebuilder.picture_jobs missing=), or None while
    the plan is read or this is made: then() runs on the window's thread when it is there"""
    import threading
    if not world or not g or not g.ok():
        return None
    path = os.path.join(g.livecpk_dir, world, "leaguebuilder-plan.json")
    st = filecache.stamp(path)
    have = _COPIES.get(path)
    if have is not None and have[0] == st:
        return have[1]
    if st is None:
        return None
    if threading.current_thread() is not threading.main_thread():
        then = None
    if then is not None:
        if path in _COPIES_WAIT:
            if then not in _COPIES_WAIT[path]:
                _COPIES_WAIT[path].append(then)
            return None
        pl = built_plan(g, world, then=lambda: world_copies(g, world, base, then))
        if pl is None:
            return None
        _COPIES_WAIT[path] = [then]

        def make(_progress):
            _COPIES[path] = (st, _copies_of(pl, base))

        def over(*_a):
            for fn in _COPIES_WAIT.pop(path, []):
                try:
                    fn()
                except Exception:
                    pass
        run_job(make, over, over)
        return None
    pl = built_plan(g, world)
    if pl is None:
        return None
    _COPIES[path] = (st, _copies_of(pl, base))
    return _COPIES[path][1]


def _copies_of(pl, base):
    missing = {}
    try:
        B.picture_jobs(pl, base, lambda *a: None, None, missing)
    except Exception:                    # an old plan without a key it now reads: nothing shown
        pass
    return missing


def world_copy(project, path, then=None):
    """the world folder's own copy of picture `path` when the file is not on this PC (a world from
    a zip names its maker's files, "source/d004/...", installer.no_local_paths), else None. Build
    keeps that copy (leaguebuilder.have_picture), so Mod Studio shows it in the picture's place
    (antonimus 26.11.: AFC Challenge League's logo on Cups said "(file moved or deleted)").
    then: as world_copies, for a plan not read yet"""
    if not path or os.path.exists(path) or project is None:
        return None
    g = getattr(getattr(project, "app", None), "game", None)
    world = (getattr(project, "recipe", None) or {}).get("world")
    try:
        copies = world_copies(g, world, getattr(project, "base", None), then)
        wdir = world_dir(g, world)
    except (OSError, ValueError, AttributeError, TypeError):
        return None
    for rel in (copies or {}).get(path) or ():
        p = os.path.join(wdir, *rel.split("/"))
        if os.path.isfile(p):
            return p
    return None


def select_team_text(L, b, plan):
    """where the last Build put a league in Select Team: its own place, one of the game's groups
    it took over (#73), or none (#39, it plays but no career starts in it)"""
    if L.get("exhibition"):
        return _("exhibition only")
    if not b:
        return _("not built yet") if plan else ""
    slot = b.get("slot")
    if slot is None:
        return ""
    if slot == fl26world.NO_SLOT:
        return _("no place (it plays)")
    if slot in fl26world.POOL_SLOTS:
        return _("in place of %s") % _(fl26world.POOL_SLOTS[slot])
    return _("yes")


class PlaceBox(QComboBox):
    """a combo in a table row: the mouse wheel scrolls the table, it does not change the pick"""

    def wheelEvent(self, e):
        e.ignore()


def place_box(page, L, seen, b):
    """the Select Team cell of a league (New leagues, the Leagues page's places table): where the
    last Build put it, or the place of one of the game's "other" groups it takes (recipe
    select_team; vmican 02.11.: with a South American world the Other Latin American Teams are
    of no use)"""
    box = PlaceBox()
    # a table row gives its widget ~20 px: with the inputs' 4 px padding the text was cut at the bottom
    # (the rule is the theme's, QComboBox#rowbox: a style sheet of its own cost 1.7 ms a row)
    box.setObjectName("rowbox")
    box.setFocusPolicy(Qt.StrongFocus)
    box.addItem(_("Automatic: %s") % seen if seen else _("Automatic"), "")
    for key, slot in fl26world.POOL_PICK.items():
        box.addItem(_("in place of %s") % _(fl26world.POOL_SLOTS[slot]), key)
    box.setCurrentIndex(max(0, box.findData(L.get("select_team") or "")))
    tip = _("Automatic: the order (#) decides, and the game's Other ... groups give their place last. Pick "
            "a group to give its place in Select Team to this league; that group's own clubs are then "
            "not in Select Team. Build puts it there.")
    want = fl26world.POOL_PICK.get(L.get("select_team"))
    if want is not None and b and b.get("slot") != want:
        tip += "\n" + _("Not built like this yet: press Build.")
    box.setToolTip(tip)
    box.currentIndexChanged.connect(lambda _n, box=box: pick_place(page, L, box.currentData()))
    return box


def pick_place(page, L, key):
    leagues = page.project.recipe["leagues"]
    if (L.get("select_team") or "") == (key or "") or not any(M is L for M in leagues):
        return
    other = next((M.get("name") for M in leagues if M is not L and key and M.get("select_team") == key), None)
    if other:
        page.say(_("%s has that place already: set it back to Automatic first.") % other, "warn")
        QTimer.singleShot(0, page.refresh)
        return
    if key:
        L["select_team"] = key
    else:
        L.pop("select_team", None)
    # not from inside the combo's own signal: touch() rebuilds the table and the combo with it
    QTimer.singleShot(0, page.project.touch)


def fmt_text(L):
    if L.get("apertura"):
        return _("Apertura + Clausura")
    if L.get("split"):
        s = L["split"]
        gl = s.get("group_legs", 1)
        if isinstance(gl, list):
            return _("%dx, then %s") % (s.get("legs", 2), " / ".join("%d %dx" % x for x in zip(s["groups"], gl)))
        return _("%dx, then %s %dx") % (s.get("legs", 2), "/".join(map(str, s["groups"])), gl)
    return _("everyone %dx") % L.get("legs", 2)


class FitCard(QFrame):
    """a card that keeps the height its wrapped text needs at the width it has: a layout's minimum
    height does not ask heightForWidth, so a short window squeezed the card and cut its hints off
    (LaraCroft, 06.10.; the page scrolls instead now)"""

    def resizeEvent(self, e):
        super().resizeEvent(e)
        lay = self.layout()
        if lay is not None and lay.hasHeightForWidth():
            h = lay.heightForWidth(self.width())
            if h > 0 and h != self.minimumHeight():
                self.setMinimumHeight(h)


def noted(*widgets):
    """a row of controls with its hint under it, not beside it: a wrapped label beside a control
    gets a height for a width it does not end up with, and with Windows scaling up the text was
    cut off (LaraCroft, 06.10.)"""
    *top, note = widgets
    w = QWidget()
    v = QVBoxLayout(w)
    v.setContentsMargins(0, 0, 0, 0)
    v.setSpacing(2)
    v.addWidget(row(*top))
    v.addWidget(note)
    return w


_BUTTON_W = {}


class PictureField(QWidget):
    """a picture file: a preview, Pick and Clear. compact: one line for a table cell -- the buttons
    side by side and an empty preview that says what it means in its tooltip"""

    preview_changed = Signal()

    def __init__(self, value=None, size=72, empty="(made for you)", compact=False, kept=None, project=None,
                 asset_sources=False, buttons=("Pick picture...", "Clear"), inline_status=False):
        super().__init__()
        self.path, self.size, self.empty, self.compact = value or None, size, empty, compact
        # project: the world's copy is found by itself (world_copy), on every page with a picture
        # of a world from a zip, not on Leagues alone (antonimus 26.11., mato: "intuitivnije")
        self.project = project
        self.asset_sources = asset_sources
        self.default_preview = None
        self.asset_active = True
        if kept is None and project is not None:
            kept = world_copy(project, self.path, then=self._found)
        # the copy the built world has of the picture (world_logo): a world from a zip names its
        # maker's files ("source/d004/...", installer.no_local_paths), which are on no other PC;
        # Build keeps the world's own copy then (leaguebuilder.have_picture), so it is shown in
        # their place while the path is the one the field was opened with
        self.kept, self.was = kept, self.path
        self.changed = None                   # called after Pick or Clear
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        self.view = QLabel()
        self.view.setFixedSize(size + 8, size + 8)
        self.view.setAlignment(Qt.AlignCenter)
        # (the border is the theme's, QLabel#picview: a style sheet of its own and two size hints
        # made a table of 190 cups cost 0.6 s in these cells alone, 11.11.)
        self.view.setObjectName("picview")
        if not QApplication.instance().styleSheet():           # a dialog of a test, no theme
            self.view.setStyleSheet("border: 1px solid %s; background: %s;" % (theme.BORDER, theme.PANEL))
        self.note = None
        if asset_sources:
            h.addWidget(self.view, 0, Qt.AlignTop)
            actions = QVBoxLayout()
            actions.setSpacing(4)
            self.note = hint("")
            self.note.setTextFormat(Qt.PlainText)
            if not inline_status:
                actions.addWidget(self.note)
            h.addLayout(actions, 1)
        elif compact:
            h.addWidget(self.view)
        else:                                # under the preview: whose picture it shows
            pv = QVBoxLayout()
            pv.setSpacing(2)
            pv.addWidget(self.view)
            self.note = QLabel()
            self.note.setObjectName("hint")
            self.note.setWordWrap(True)
            self.note.setFixedWidth(max(size + 8, 96))
            self.note.hide()
            pv.addWidget(self.note)
            pv.addStretch(1)
            h.addLayout(pv)
        v = QHBoxLayout() if compact or asset_sources else QVBoxLayout()
        b1 = QPushButton(_(buttons[0]))
        b1.clicked.connect(self.pick)
        b2 = QPushButton(_(buttons[1]))
        b2.clicked.connect(self.clear)
        for b in (b1, b2):
            if compact:
                key = (b.text(), b.font().key(), QApplication.instance().styleSheet().__hash__())
                if key not in _BUTTON_W:
                    _BUTTON_W[key] = b.sizeHint().width() + 8
                b.setMinimumWidth(_BUTTON_W[key])
            v.addWidget(b)
        if asset_sources and inline_status:
            v.addWidget(self.note, 0, Qt.AlignVCenter)
        if not compact:
            v.addStretch(1)
        if asset_sources:
            actions.insertLayout(0, v)
        else:
            h.addLayout(v)
            h.addStretch(1)
        self.show_it()

    def pick(self):
        p, _f = QFileDialog.getOpenFileName(self, _("Pick picture..."), os.path.dirname(self.path or ""), _(PICTURES))
        if p:
            self.path = os.path.normpath(p)
            self.show_it()
            if self.changed:
                self.changed()

    def clear(self):
        self.path = None
        self.show_it()
        if self.changed:
            self.changed()

    def open_path(self, path, project=None):
        """the field opened anew on `path` (a row of a list chosen): the world's own copy of it as
        well, when the file is not on this PC (Cups > Continental, antonimus 26.11.)"""
        self.path = self.was = path or None
        if project is not None:
            self.project = project
        self.kept = world_copy(self.project, self.path, then=self._found) if self.project is not None else None
        self.show_it()

    def _found(self):
        """the plan is read: the world's copy now, if the field still shows the picture it opened with"""
        try:
            if self.kept is None and self.path and self.path == self.was:
                self.kept = world_copy(self.project, self.path)
                if self.kept:
                    self.show_it()
        except RuntimeError:                 # the dialog is closed already
            pass

    def say(self, text, tip):
        if self.note is not None:
            self.note.setText(text)
            self.note.setVisible(bool(text))
        self.view.setToolTip(tip)

    def show_it(self, notify=True):
        pm = pixmap(self.path, self.size)
        if self.asset_sources:
            status, tip = _(self.empty), ""
            if self.path and pm:
                status, tip = _("Custom picture"), self.path
            elif self.path:
                tip = _("Picture file not available on this PC: %s") % self.path
                if self.kept and self.path == self.was and not os.path.exists(self.path):
                    pm = pixmap(self.kept, self.size)
                status = _("Picture from the installed world") if pm else _("Picture file unavailable")
            else:
                pm = self.default_preview
            if not self.asset_active:
                status += " / " + _("Inactive with the current settings")
            self.view.setPixmap(pm or QPixmap())
            self.say(status, tip or status)
            if notify:
                self.preview_changed.emit()
            return
        if not pm and self.kept and self.path and self.path == self.was and not os.path.exists(self.path):
            pm = pixmap(self.kept, self.size)
            if pm:
                self.view.setPixmap(pm)
                self.say(_("the world's own"),
                         _("The world's own picture. Its original file (%s) is not on this PC; Build keeps "
                           "this picture. Pick picture... to use another one.") % self.path)
                self.preview_changed.emit()
                return
        if not pm and self.default_preview:
            self.view.setPixmap(self.default_preview)
            tip = (_("Picture file not available on this PC: %s") % self.path if self.path else _(self.empty))
            self.say("", tip)
            if notify:
                self.preview_changed.emit()
            return
        self.say("", "")
        if pm:
            self.view.setPixmap(pm)
            self.view.setToolTip(self.path or "")
        else:
            self.view.setPixmap(QPixmap())
            gone = bool(self.path) and not os.path.exists(self.path)
            say = (_(self.empty) if not self.path else
                   _("(not readable)") if not gone else _("(not on this PC)"))
            tip = (_("The picture's file (%s) is not on this PC. Build keeps the world's own picture if it "
                     "has one, else it draws one. Pick picture... to use another one.") % self.path
                   if gone else self.path or "")
            self.view.setText("" if self.compact else say)
            self.view.setToolTip((tip or say) if self.compact else tip)
            self.view.setWordWrap(True)
        self.preview_changed.emit()


class CompetitionLogoVariant(PictureField):
    """Compact shared selector with a visible empty state, not an empty square."""

    def __init__(self, mode):
        super().__init__(None, 48, "Default", compact=True)
        self.setToolTip(_("Emblem for dark backgrounds. Empty uses the existing logo.") if mode == "dark" else
                        _("Emblem for light backgrounds. Empty uses the existing logo."))

    def show_it(self):
        super().show_it()
        preview = self.view.pixmap()
        if preview is None or preview.isNull():
            self.view.setText(_("Default") if not self.path else
                              _("Not on this PC") if not os.path.exists(self.path) else _("Unavailable"))


OWN_CUP_KEYS = ("cup", "supercup", "league_cup")
OWN_CUP_FIELDS = tuple(key + suffix for key in OWN_CUP_KEYS for suffix in ("", "_name", "_logo"))


def own_cup_values(cups, top=True):
    """Existing league cup fields, shared by Edit League and the domestic cups table.

    Each cup is (checked, name, logo). Empty names/logos omit their recipe fields;
    a super cup requires the national cup, and cup flags require a top division.
    """
    result = {}
    national = top and cups[0][0]
    for key, (checked, name, logo) in zip(OWN_CUP_KEYS, cups):
        if top and checked and (key != "supercup" or national):
            result[key] = True
        if name.strip():
            result[key + "_name"] = name.strip()
        if logo:
            result[key + "_logo"] = logo
    return result


def modern_conmebol(project):
    """whether the project's world has modern CONMEBOL competitions (Cups > Continental >
    CONMEBOL, leaguebuilder.recipe_has_modern_conmebol)"""
    try:
        return B.recipe_has_modern_conmebol(project.recipe)
    except B.BuildError:
        return False


def continental_place_choices(items, modern=False):
    """the competitions a place can lead to, in the order the list shows them. Classic (a world
    without the modern CONMEBOL competitions, every world before 0.2.5): fl26world.COMPETITIONS
    as they were, Libertadores qualifying and the classic Copa Sudamericana included (mato 08.11.:
    a classic world keeps its Sudamericana, #154 had retired it). Modern (PR #146): phase 2 and phase 1 under
    the Libertadores, the first stage under the Sudamericana; Libertadores qualifying and phase 3
    are left out, phase 3 takes the eight phase-2 winners and no league's place"""
    items = [(int(c), name) for c, name in items]
    if not modern:
        return [(c, name) for c, name in items if c not in fl26world.CONMEBOL_STAGE_IDS]
    by_id = {c: (c, name) for c, name in items}
    hidden = {4, fl26world.LIB_F3}
    child = {fl26world.LIB_F1, fl26world.LIB_F2, fl26world.SUD_FIRST}
    labels = {
        fl26world.LIB_F2: "Libertadores phase 2",
        fl26world.LIB_F1: "Libertadores phase 1",
        fl26world.SUD_FIRST: "Copa Sudamericana first stage",
    }
    out, seen = [], set()

    def add(c, name=None):
        if c in seen or c in hidden or c not in by_id:
            return
        out.append((c, labels.get(c, name if name is not None else by_id[c][1])))
        seen.add(c)

    for c, name in items:
        if c in hidden or c in child:
            continue
        add(c, name)
        if c == 3:
            add(fl26world.LIB_F2)
            add(fl26world.LIB_F1)
        elif c == 9:
            add(fl26world.SUD_FIRST)

    # Filtered lists used by the CONMEBOL association editor may omit the parent rows.
    for c in (fl26world.LIB_F2, fl26world.LIB_F1, fl26world.SUD_FIRST):
        add(c)
    return out


class EuropeTable(QWidget):
    """a league's European places: league position -> competition, one row each, with a button
    that removes the row. tall: the table takes the height it is given (a dialog of its own)"""

    def __init__(self, places, clubs, tall=False, competitions=None, cup_winner=True,
                 position_label="League position", modern=False, preserve_legacy=False,
                 preliminary=(), qualifying=(), saved_preliminary=()):
        super().__init__()
        self.clubs = clubs
        self.modern = modern
        self.preserve_legacy = preserve_legacy
        self.qualifying = set(qualifying)
        self.saved_seeds = Q.preliminary_index(saved_preliminary or preliminary)
        self.changed = None             # called when a place changes (the European places counter)
        items = fl26world.COMPETITIONS if competitions is None else competitions
        self.competitions = continental_place_choices(items, modern)
        self.cup_winner = bool(cup_winner)
        self.position_label = position_label
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels([_(self.position_label), _("Competition"), ""])
        hh = self.table.horizontalHeader()
        hh.setSectionResizeMode(0, QHeaderView.Fixed)
        hh.setSectionResizeMode(1, QHeaderView.Stretch)
        hh.setSectionResizeMode(2, QHeaderView.Fixed)
        self.table.setColumnWidth(0, 170)
        self.table.setColumnWidth(2, 44)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(40)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.setShowGrid(False)
        if tall:
            self.table.setMinimumHeight(240)
        else:
            self.table.setMinimumHeight(170)
            self.table.setMaximumHeight(250)
        v.addWidget(self.table, 1)
        self.preset = QPushButton()
        self.preset_places = TOP_FLIGHT
        self.set_confed(None)
        self.preset.clicked.connect(lambda: self.set_places(self.preset_places))
        self.add_button = QPushButton(_("Add place"))
        self.add_button.setEnabled(bool(self.competitions))
        self.add_button.clicked.connect(self.add)
        clr = QPushButton(_("Clear"))
        clr.clicked.connect(lambda: self.set_places([]))
        v.addWidget(row(self.add_button, self.preset, "stretch", clr, stretch=False))
        self.set_places(places or [], preliminary)
        self.allocation_changed = False

    def _row(self, pos, comp, marks=None):
        r = self.table.rowCount()
        self.table.insertRow(r)
        sp = QSpinBox()
        low = B.CUP_WINNER if self.cup_winner else 1
        sp.setRange(min(low, int(pos)) if self.preserve_legacy else low,
                    max(self.clubs, int(pos), 1) if self.preserve_legacy else max(self.clubs, 1))
        if sp.minimum() == B.CUP_WINNER:
            sp.setSpecialValueText(_("Cup winner"))
        if self.cup_winner or int(pos) == B.CUP_WINNER:
            sp.setToolTip(_("The league position, or Cup winner (below 1): the winner of the country's cup. "
                            "When the winner already has a continental place, the place cascades to the "
                            "next eligible club of the same domestic source."))
        else:
            sp.setToolTip(_("The association rank used as a dynamic domestic source; it is not a team ID.")
                          if self.position_label == "Association rank" else _("League position"))
        sp.setValue(int(pos) if self.preserve_legacy else min(max(int(pos), low), max(self.clubs, 1)))
        cb = QComboBox()
        marks = marks or {}
        pos = int(pos)
        mark = marks.get((pos, comp), self.saved_seeds.get((pos, comp)))
        cb.preliminary_seeds = {comp: mark[2:]} if mark is not None else {}
        cb.legacy_preliminary = (comp, mark[2:]) if mark is not None and (pos, comp) in marks and comp not in Q.QUALIFYING_NAMES else None
        self.fill_destinations(cb, Q.qualify_destination(pos, comp, marks))
        x = QPushButton("✕")
        x.setToolTip(_("Remove this place"))
        x.setFixedWidth(34)
        x.clicked.connect(lambda _c=False, b=x: self.remove_row(b))
        self.table.setCellWidget(r, 0, sp)
        self.table.setCellWidget(r, 1, cb)
        self.table.setCellWidget(r, 2, x)
        cb.currentIndexChanged.connect(lambda *_a: self._changed())
        sp.valueChanged.connect(lambda *_a: self._changed())
    def fill_destinations(self, combo, destination):
        combo.clear()
        combo.setToolTip("")
        for cup, name in self.competitions:
            combo.addItem(_(name), cup)
            if cup in self.qualifying:
                combo.addItem(_(Q.QUALIFYING_NAMES[cup]), (cup, True))
        index = next((i for i in range(combo.count()) if combo.itemData(i) == destination), -1)
        if index < 0:
            # Keep stored legacy choices visible even when unavailable for new assignments.
            preliminary = isinstance(destination, tuple)
            cup = destination[0] if preliminary else destination
            name = Q.QUALIFYING_NAMES[cup] if preliminary else (B.concacaf.CUP_NAMES.get(cup)
                                                                or dict(fl26world.COMPETITIONS).get(cup))
            combo.addItem(_(name) if name else _("Competition %d") % cup, destination)
            index = combo.count() - 1
            if self.preserve_legacy or preliminary:
                combo.model().item(index).setEnabled(False)
                combo.setToolTip(_("Stored destination is retained, but unavailable for new assignments in this mode."))
        combo.setCurrentIndex(index)

    def set_destinations(self, competitions, qualifying):
        choices = continental_place_choices(competitions, self.modern)
        if self.competitions == choices and self.qualifying == qualifying:
            return
        self.competitions, self.qualifying = choices, set(qualifying)
        self.add_button.setEnabled(bool(choices))
        for r in range(self.table.rowCount()):
            combo = self.table.cellWidget(r, 1)
            with QSignalBlocker(combo):
                self.fill_destinations(combo, combo.currentData())

    def _changed(self):
        self.allocation_changed = True
        if self.changed:
            self.changed()

    def remove_row(self, button):
        for r in range(self.table.rowCount()):
            if self.table.cellWidget(r, 2) is button:
                self.table.removeRow(r)
                self._changed()
                return

    def set_places(self, places, preliminary=None):
        marks = Q.preliminary_index(self.preliminary_marks() + self.legacy_preliminary_marks()
                                    if preliminary is None else preliminary)
        self.table.setRowCount(0)
        # by position, the cup winner's place last
        for pos, comp in sorted(places, key=lambda e: (int(e[0]) == B.CUP_WINNER, int(e[0]))):
            self._row(pos, int(comp), marks)
        self._changed()

    def add(self):
        taken = {p for p, _c in self.places()}
        if self.preserve_legacy:
            available = [p for p in range(1, self.clubs + 1) if p not in taken]
            if self.cup_winner and 0 not in taken:
                available.append(0)
            if available and self.competitions:
                self._row(available[0], self.competitions[0][0])
                self._changed()
            return
        pos = next((k for k in range(1, self.clubs + 1) if k not in taken), 1)
        self._row(pos, 1 if pos > 1 else 0)
        self._changed()

    def remove(self):
        rows = sorted({i.row() for i in self.table.selectionModel().selectedRows()}, reverse=True)
        if not rows and self.table.rowCount():
            rows = [self.table.currentRow() if self.table.currentRow() >= 0 else self.table.rowCount() - 1]
        for r in rows:
            self.table.removeRow(r)

    def set_cup_winner(self, enabled):
        self.cup_winner = enabled
        for r in range(self.table.rowCount()):
            spin = self.table.cellWidget(r, 0)
            keeps_cup = self.preserve_legacy and spin.value() == B.CUP_WINNER
            spin.setMinimum(B.CUP_WINNER if enabled or keeps_cup else 1)
            if not spin.minimum():
                spin.setSpecialValueText(_("Cup winner"))

    def set_clubs(self, n):
        """the league's club count changed: positions go up to it"""
        self.clubs = n
        for r in range(self.table.rowCount()):
            spin = self.table.cellWidget(r, 0)
            spin.setMaximum(max(n, spin.value(), 1) if self.preserve_legacy else max(n, 1))

    def set_confed(self, conf):
        """the country changed: the preset follows its confederation. The modern CONMEBOL
        competitions are set place by place: a South American league then has no preset (the
        classic one sends 4th to Libertadores qualifying, which they do not have)"""
        label, tip, self.preset_places = PRESETS.get(conf, UEFA_PRESET)
        self.preset.setText(_(label))
        self.preset.setToolTip(_(tip))
        self.preset.setVisible(not (self.modern and conf == 4))

    def set_top(self, top):
        self.preset.setEnabled(top)

    def place_rows(self):
        for r in range(self.table.rowCount()):
            yield self.table.cellWidget(r, 0).value(), self.table.cellWidget(r, 1)

    def places(self):
        result = []
        for pos, combo in self.place_rows():
            destination = combo.currentData()
            result.append([pos, destination[0] if isinstance(destination, tuple) else destination])
        return result

    def preliminary_marks(self):
        marks = []
        for pos, combo in self.place_rows():
            destination = combo.currentData()
            if isinstance(destination, tuple):
                cup = destination[0]
                marks.append([pos, cup, *combo.preliminary_seeds.get(cup, ())])
        return marks

    def legacy_preliminary_marks(self):
        marks = []
        for pos, combo in self.place_rows():
            mark = combo.legacy_preliminary
            if mark is not None and combo.currentData() == mark[0]:
                marks.append([pos, mark[0], *mark[1]])
        return marks



class Dialog(QDialog):
    help = ""          # English; a "?" left of the OK button says what the dialog is for

    def __init__(self, parent, title):
        super().__init__(parent)
        self.title_en = title
        self.setWindowTitle(_(title))
        # The form scrolls: the League dialog is taller than a 768-line screen, or a 1080 one at
        # 125 % scaling, and a dialog Qt cannot fit is placed with its top above the screen --
        # Name and Country out of reach, no scroll wheel (Alikhaled_727, 0.1.3).
        self.body = QWidget()
        self.form = QFormLayout(self.body)
        self.form.setLabelAlignment(Qt.AlignRight)
        self.form.setContentsMargins(0, 0, 0, 0)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QScrollArea.NoFrame)
        self.scroll.setWidget(self.body)
        self.v = QVBoxLayout(self)
        self.v.addWidget(self.scroll, 1)

    def fit(self):
        """size the dialog to its form, but never taller or wider than the screen it opens on"""
        if self.form.rowCount() == 0:
            self.scroll.hide()
            return
        screen = self.screen() or QApplication.primaryScreen()
        room = screen.availableGeometry()
        want = self.body.sizeHint()
        bar = self.scroll.verticalScrollBar().sizeHint().width()
        other = self.sizeHint().height() - self.scroll.sizeHint().height()
        h = min(want.height() + other + 4, int(room.height() * 0.9))
        w = min(max(self.sizeHint().width(), want.width() + bar + 24), int(room.width() * 0.95))
        self.resize(w, h)
        if self.parentWidget():
            c = self.parentWidget().window().frameGeometry().center()
        else:
            c = room.center()
        x = max(room.left(), min(c.x() - w // 2, room.right() - w))
        y = max(room.top() + 30, min(c.y() - h // 2, room.bottom() - h))
        QWidget.move(self, x, y)       # not self.move: UefaRankDialog and LeagueOrderDialog have a move(d) of their own

    def finish(self):
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(_("OK"))
        bb.button(QDialogButtonBox.Cancel).setText(_("Cancel"))
        bb.accepted.connect(self.ok)
        bb.rejected.connect(self.reject)
        self.add_buttons(bb)
        self.fit()
        # B478 (15.11.2026): no theme.dark_title_bar(self) here. Asked before the dialog is shown,
        # winId() made the page under it and all its parents native windows, the glow of a
        # button (anim._Glow) became a window of its own over the button and took its clicks:
        # after a club was opened, BUILD AND INSTALL did nothing until the program was started
        # again. The dark bar comes when the dialog is shown (theme: the Show of every QDialog)
        return self.exec() == QDialog.Accepted

    def add_buttons(self, bb):
        if self.help:
            self.v.addWidget(row(helpmark(self.help, self.title_en), "stretch", bb, stretch=False))
        else:
            self.v.addWidget(bb)

    def ok(self):
        self.accept()


class LongBox(Dialog):
    """a message with a list too long for a QMessageBox: the text scrolls, the buttons stay on the
    screen. antonimus_ 27.11.2026 (0.4.1c): GigaPack 1.0 with ~160 leagues taken out -- the Build's
    "would break the careers" box listed leagues, cups, clubs and players, grew taller than the
    screen, and "Retire these and go on" sat under its bottom edge. yes: the accept button's text
    (with Cancel), or None for a box with OK only. Enter presses yes (or OK), Esc is Cancel."""

    def __init__(self, parent, title, text, yes=None):
        super().__init__(parent, title)
        self.yes = yes
        label = QLabel(text)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        label.setMinimumWidth(560)
        self.form.addRow(label)

    def ask(self):
        bb = QDialogButtonBox()
        if self.yes:
            go = bb.addButton(self.yes, QDialogButtonBox.AcceptRole)
            bb.addButton(QDialogButtonBox.Cancel).setText(_("Cancel"))
        else:
            go = bb.addButton(QDialogButtonBox.Ok)
            go.setText(_("OK"))
        go.setDefault(True)
        QTimer.singleShot(0, go.setFocus)   # once shown: before, the scroll area takes the focus
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        self.add_buttons(bb)
        self.fit()
        return self.exec() == QDialog.Accepted


def changed_players(c, newlife):
    """the players of a club changed by hand, for the Players changed column. A club from the
    NewLife Database (its league's, or a club of the game that took its squad) has every player
    of its squad among its edits; there only an edit with something the release does not set
    counts, as on Update my leagues. Risto 05.11.: "40 players changed" on a club nobody touched,
    the whole squad of a Worldpack club."""
    ed = (c or {}).get("edits") or {}
    if newlife or (c or {}).get("newlife_game"):
        # (issuperset: no set made per player; 135,000 players in the big world, on every refresh)
        release = _RELEASE.issuperset
        return sum(1 for ch in ed.values() if isinstance(ch, dict) and not release(ch))
    return len(ed)


_RELEASE = frozenset(N.RELEASE_FIELDS)


def tier_of(project, up, seen=()):
    """The division immediately below `up`, or None for an unresolved hierarchy."""
    if up in (None, ""):
        return 1
    if len(seen) >= 7 or isinstance(up, bool):
        return None
    if isinstance(up, str) and up.isdecimal():
        up = int(up)
    if isinstance(up, int):
        if project.parents and not any(rid == up for rid, _name in project.parents):
            return None
        tier = project.parent_tiers.get(up)
        return tier + 1 if tier is not None and 1 <= tier < 7 else None
    if not isinstance(up, str):
        return None
    name = up.strip().lower()
    if not name or name in seen:
        return None
    matches = [L for L in project.recipe["leagues"] if L["name"].strip().lower() == name]
    if len(matches) != 1 or matches[0].get("others") or matches[0].get("exhibition"):
        return None
    tier = tier_of(project, matches[0].get("above"), seen + (name,))
    return tier + 1 if tier is not None and tier < 7 else None


class LeagueAboveSelector(QComboBox):
    """Keep the selected regulation/name while offering a bounded, searchable picker."""

    def __init__(self, project, country, league, above):
        super().__init__()
        self.project, self.country = project, country
        self.candidates = {}
        self.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.setMinimumContentsLength(16)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.addItem(_("(top division)"), None)
        origin = (league or {}).get("name", "").strip().lower()
        seen = (origin,) if origin else ()
        for source in project.recipe["leagues"]:
            key = source["name"]
            tier = tier_of(project, key, seen)
            if source is not league and tier is not None:
                country_name = source.get("country", "")
                country_name = B.country_of(country_name, project.countries) or country_name
                self.add_candidate(key, key, country_name, tier - 1)
        for rid, name in project.parents:
            tier = tier_of(project, rid)
            if tier is not None:
                self.add_candidate(rid, name, "", tier - 1)
        current = int(above) if isinstance(above, str) and above.isdigit() else above
        index = self.findData(current)
        if index < 0 and above not in (None, ""):
            self.addItem(_("Unavailable league: %s") % above, above)
            index = self.count() - 1
        self.setCurrentIndex(max(0, index))

    def add_candidate(self, key, name, country, tier):
        self.candidates[key] = (name, country, tier)
        self.addItem(name, key)

    def showPopup(self):
        self.open_picker()

    def open_picker(self, query=""):
        dialog = LeagueAboveDialog(self, query)
        if dialog.exec() == QDialog.Accepted:
            self.setCurrentIndex(self.findData(dialog.choice))
        dialog.deleteLater()

    def wheelEvent(self, event):
        event.ignore()

    def keyPressEvent(self, event):
        key = event.key()
        if key in (Qt.Key_Space, Qt.Key_F4, Qt.Key_Up, Qt.Key_Down, Qt.Key_Home, Qt.Key_End,
                   Qt.Key_PageUp, Qt.Key_PageDown):
            self.open_picker()
        elif event.text().isprintable() and event.text().strip() and not event.modifiers() & (Qt.ControlModifier | Qt.AltModifier):
            self.open_picker(event.text())
        else:
            super().keyPressEvent(event)


class LeagueAboveDialog(QDialog):
    """Choose a valid parent without changing the editor until confirmation."""

    def __init__(self, selector, query=""):
        super().__init__(selector)
        self.project = selector.project
        self.candidates = selector.candidates
        self.country = selector.country()
        self.current = selector.currentData()
        self.choice = None
        self.setObjectName("adddialog")
        self.setWindowTitle(_("Choose league above"))
        room = self.screen().availableGeometry()
        self.resize(min(650, int(room.width() * .90)), min(460, int(room.height() * .84)))

        layout = QVBoxLayout(self)
        self.top = QPushButton(_("Set as top division"))
        self.top.clicked.connect(self.choose_top)
        self.top.setAutoDefault(False)
        layout.addWidget(self.top, 0, Qt.AlignLeft)
        self.search = QLineEdit(query)
        self.search.setPlaceholderText(_("Find a country or league..."))
        self.search.setAccessibleName(self.search.placeholderText())
        self.search.setClearButtonEnabled(True)
        layout.addWidget(self.search)
        self.other = QCheckBox(_("Show leagues from other countries"))
        layout.addWidget(self.other)
        self.table = QTreeWidget()
        self.table.setHeaderLabels([_("Country flag"), _("League"), _("Country"), _("Division")])
        self.table.header().setSectionResizeMode(0, QHeaderView.Fixed)
        self.table.header().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.header().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.header().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.header().resizeSection(0, 36)
        self.table.headerItem().setText(0, "")
        self.table.headerItem().setToolTip(0, _("Country flag"))
        self.table.setRootIsDecorated(False)
        self.table.setUniformRowHeights(True)
        self.table.setIconSize(QSize(25, 16))
        self.table.setMinimumHeight(75)
        layout.addWidget(self.table, 1)
        self.status = hint("")
        layout.addWidget(self.status)
        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.buttons.button(QDialogButtonBox.Ok).setText(_("Select league"))
        self.buttons.button(QDialogButtonBox.Cancel).setText(_("Cancel"))
        self.buttons.accepted.connect(self.choose)
        self.buttons.rejected.connect(self.reject)
        layout.addWidget(self.buttons)

        self.original_countries = {}
        self.flags = {}
        self.flags_requested = set()
        self.loading = bool(self.project.base and any(isinstance(k, int) for k in self.candidates))
        self.search.textChanged.connect(self.filter_rows)
        self.other.toggled.connect(self.other_countries_changed)
        self.table.currentItemChanged.connect(self.selection_changed)
        self.table.itemDoubleClicked.connect(self.choose)
        self.populate()
        self.search.setFocus()
        if self.loading:
            self.load_original_countries()
        else:
            self.load_flags()

    def choose_top(self):
        self.choice = None
        self.accept()

    def choose(self, *_args):
        current = self.table.currentItem()
        if current is not None and not current.isHidden():
            self.choice = current.data(0, Qt.UserRole)
            self.accept()

    def selection_changed(self, *_args):
        item = self.table.currentItem()
        self.buttons.button(QDialogButtonBox.Ok).setEnabled(item is not None and not item.isHidden())

    def load_original_countries(self):
        base, leagues = self.project.base, self.project.game_lgs
        paths = [os.path.join(base, name + ".bin") for name in
                 ("Country", "Team", "Competition", "CompetitionRegulation", "CompetitionEntry")]

        def read(_progress):
            return filecache.by_files("league-parent-countries", paths, lambda: B.game_league_countries(base, leagues))

        def ready(countries):
            if isValid(self):
                self.original_countries = countries
                self.loading = False
                self.populate()
                self.load_flags()

        run_job(read, ready, lambda _trace: ready({}))

    def populate(self):
        from .leagues import fold
        current = self.table.currentItem()
        selected = current.data(0, Qt.UserRole) if current else self.current
        self.table.clear()
        native = self.original_countries
        rows = [(key, name, (native.get(self.project.split_of.get(key, key)) or native.get(key, "")) if
                 isinstance(key, int) else country, tier) for key, (name, country, tier) in self.candidates.items()]
        self.rows = []
        for key, name, country, tier in sorted(rows, key=lambda r: (fold(r[2]), r[3], fold(r[1]))):
            item = QTreeWidgetItem(["", name, country, "D%d" % tier])
            item.setData(0, Qt.UserRole, key)
            item.setToolTip(1, name)
            item.setToolTip(2, country)
            if country in self.flags:
                item.setIcon(0, self.flags[country])
            self.table.addTopLevelItem(item)
            self.rows.append((item, country, fold(name + " " + country)))
            if key == selected:
                self.table.setCurrentItem(item)
        self.filter_rows()

    def filter_rows(self, *_args):
        from .leagues import fold
        tokens = fold(self.search.text()).split()
        include_others = self.other.isChecked()
        first = None
        for item, country, searchable in self.rows:
            inside = include_others or (bool(self.country) and country == self.country) or item.data(0, Qt.UserRole) == self.current
            visible = inside and all(token in searchable for token in tokens)
            item.setHidden(not visible)
            if visible and first is None:
                first = item
        current = self.table.currentItem()
        if current is None or current.isHidden():
            self.table.setCurrentItem(first)
        self.selection_changed()
        self.status.setText(_("Loading original league countries...") if self.loading else
                            _("No matching leagues.") if first is None else "")
        self.status.setVisible(bool(self.status.text()))

    def other_countries_changed(self):
        self.filter_rows()
        self.load_flags()

    def load_flags(self):
        project = self.project
        game = getattr(getattr(project, "app", None), "game", None)
        if not project.base or not getattr(game, "folder", None):
            return
        include_others = self.other.isChecked()
        countries = {country for item, country, _match in self.rows if country and
                     (include_others or country == self.country or item.data(0, Qt.UserRole) == self.current)}
        countries -= self.flags_requested
        if not countries:
            return
        self.flags_requested.update(countries)
        custom = {L["country"]: L["flag"] for L in project.recipe["leagues"]
                  if L.get("flag") and L.get("country") in countries}
        base, world = project.base, project.recipe.get("world", "")

        def ready(images):
            if not isValid(self):
                return
            for country, data in images.items():
                picture = QPixmap()
                if picture.loadFromData(data):
                    self.flags[country] = QIcon(picture)
            for item, country, _match in self.rows:
                if country in self.flags:
                    item.setIcon(0, self.flags[country])

        run_job(lambda _progress: gamecrest.country_flags(game, base, dict.fromkeys(countries, 0), world, custom),
                ready, lambda _trace: None)


def _settings_of(app):
    """the app's settings dict (an empty one kept as it is); {} for an app without settings"""
    settings = getattr(app, "settings", None)
    return {} if settings is None else settings


def cine_folders(parent):
    """the folders of the game's SiderAddons\\content\\cinematics (the cinematics packs), sorted; []
    without a game folder"""
    game = getattr(getattr(parent, "app", None), "game", None)
    try:
        sd = getattr(game, "sider_dir", None) if game and game.folder else None
        d = os.path.join(sd, "content", "cinematics") if sd else None
        return sorted((f for f in os.listdir(d) if os.path.isdir(os.path.join(d, f))), key=str.lower) if d else []
    except OSError:
        return []


class LeagueLogoField(PictureField):
    """A view of a league logo path shared by two sections."""

    def __init__(self, paths, key, project, kept=None):
        self.paths, self.key = paths, key
        super().__init__(paths[key], 52, "Generated at build time", kept=kept, project=project, asset_sources=True)

    @property
    def path(self):
        return self.paths[self.key]

    @path.setter
    def path(self, value):
        self.paths[self.key] = value


class EditorSummaryValue(QLabel):
    """Display a single line and keep the full text available for tooltips."""

    def __init__(self, text="", colour=theme.SUBTLE):
        super().__init__(text)
        self.colour = QColor(colour)
        self.setTextFormat(Qt.PlainText)

    def minimumSizeHint(self):
        return QSize(0, max(super().minimumSizeHint().height(), self.fontMetrics().height() + 2))

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setFont(self.font())
        painter.setPen(self.colour)
        text = self.fontMetrics().elidedText(self.text(), Qt.ElideRight, self.width())
        metrics = painter.fontMetrics()
        baseline = (self.height() - metrics.height()) // 2 + metrics.ascent()
        painter.drawText(0, baseline, text)


class LeagueSummaryRow(QPushButton):
    def sizeHint(self):
        hint = super().sizeHint()
        if self.layout() is not None:
            hint.setHeight(max(hint.height(), self.layout().minimumSize().height()))
        return hint

    def minimumSizeHint(self):
        return self.sizeHint()


class DivisionBand(QWidget):
    """One level of the diagram. Wrap groups without shrinking their text."""
    def __init__(self, cards):
        super().__init__()
        self.cards = cards
        self.columns = 0
        grid = QGridLayout(self)
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(4)
        self.arrange(0)

    def arrange(self, width):
        columns = min(len(self.cards), max(1, (width + 4) // 174))
        if columns == self.columns:
            return
        grid = self.layout()
        while grid.count():
            grid.takeAt(0)
        for column in range(max(columns, self.columns)):
            grid.setColumnStretch(column, int(column < columns))
        self.columns = columns
        for index, card in enumerate(self.cards):
            grid.addWidget(card, index // columns, index % columns)
        self.updateGeometry()
        if self.parentWidget() is not None:
            self.parentWidget().update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.arrange(event.size().width())


class DivisionConnector(QWidget):
    """Join levels as a whole, without assigning relegated clubs to specific groups."""
    def __init__(self, upper, lower):
        super().__init__()
        self.upper, self.lower = upper, lower
        self.setFixedHeight(12)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(QColor(theme.DIM))
        middle = self.width() // 2
        split = self.height() // 2
        for band, y in ((self.upper, 0), (self.lower, self.height())):
            points = [card.geometry().center().x() for card in band.cards[:band.columns]]
            points = points if len(points) > 1 else [middle]
            if len(points) > 1:
                painter.drawLine(points[0], split, points[-1], split)
            for x in points:
                painter.drawLine(x, split, x, y)
        if self.upper.columns > 1 or self.lower.columns > 1:
            painter.fillRect(middle - 1, split - 1, 3, 3, QColor(theme.DIM))


class LeagueDialog(Dialog):
    """Edit one league in a form whose sections share the same unsaved values."""

    SECTIONS = ("General", "League format", "Promotion & relegation", "Domestic cups",
                "Appearance", "Formation", "Continental qualification")
    GENERAL, FORMAT, PYRAMID, CUPS, APPEARANCE, FORMATION, QUALIFICATION = range(len(SECTIONS))
    SECTION_SETTING = "league_editor_section"
    league_steps = (None, None)
    next_league = None

    def __init__(self, parent, project, league=None, title="League", new=None):
        QDialog.__init__(self, parent)
        self.setObjectName("adddialog")
        self.title_en = title
        self.setWindowTitle(_(title))
        self.project = project
        self.app = getattr(project, "app", None) or getattr(parent, "app", None)
        L = dict(league or new or {"clubs": 12, "legs": 2})
        self.league, self.orig = L, league
        self.fl27 = is_27(getattr(getattr(project, "app", None), "game", None))
        self.initial_country = L.get("country", "")
        self.own_season = str(L.get("season") or "august")

        self.v = QVBoxLayout(self)
        self.summary_logo = QLabel()
        self.summary_logo.setObjectName("picview")
        self.summary_logo.setFixedSize(56, 56)
        self.summary_logo.setAlignment(Qt.AlignCenter)
        self.summary_name = QLabel()
        self.summary_name.setTextFormat(Qt.PlainText)
        font = self.summary_name.font()
        font.setBold(True)
        font.setPointSize(font.pointSize() + 3)
        self.summary_name.setFont(font)
        self.summary_name.setWordWrap(True)
        self.summary_name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.summary_details = hint("")
        self.summary_details.setTextFormat(Qt.PlainText)
        identity = QVBoxLayout()
        identity.addWidget(self.summary_name)
        self.summary_flag = QLabel()
        self.summary_flag.setFixedSize(30, 18)
        self.summary_flag.hide()
        identity.addWidget(row(self.summary_flag, self.summary_details, stretch=False))
        header = QHBoxLayout()
        header.addWidget(self.summary_logo, 0, Qt.AlignTop)
        header.addLayout(identity, 1)
        self.v.addLayout(header)

        self.navigation = QListWidget()
        self.navigation.setAccessibleName(_("League settings sections"))
        self.navigation.setWordWrap(True)
        self.navigation.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.navigation.setMinimumWidth(145)
        self.navigation.setMaximumWidth(195)
        self.stack = QStackedWidget()
        self.forms = []
        for index, section in enumerate(self.SECTIONS):
            self.navigation.addItem(_(section))
            page = QWidget()
            layout = QVBoxLayout(page) if index in (self.PYRAMID, self.CUPS) else QFormLayout(page)
            layout.setContentsMargins(14, 10, 14, 12)
            if isinstance(layout, QFormLayout):
                layout.setRowWrapPolicy(QFormLayout.WrapLongRows)
                layout.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
                layout.setHorizontalSpacing(12)
                layout.setVerticalSpacing(8)
            else:
                layout.setSpacing(8)
                layout.setAlignment(Qt.AlignTop)
            scroll = QScrollArea()
            scroll.setAccessibleName(_(section))
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.NoFrame)
            scroll.setWidget(page)
            self.stack.addWidget(scroll)
            self.forms.append(layout)
        self.navigation.setFixedWidth(min(195, max(145, self.navigation.sizeHintForColumn(0) + 22)))
        self.navigation.setCurrentRow(self.GENERAL)
        self.v.addWidget(row(self.navigation, self.stack, stretch=False), 1)
        self.validation_message = hint("")
        self.validation_message.setProperty("state", "err")
        self.validation_message.hide()
        self.v.addWidget(self.validation_message)

        general, fmt, pyramid, cups, appearance, formation, qualification = self.forms
        self.heading(general, "League identity")
        general.addRow(hint(_("The name and country identify the league across Mod Studio and in the game.")))
        self.name = QLineEdit(L.get("name", ""))
        general.addRow(_("Name"), self.name)
        self.name_length = hint("")
        general.addRow("", self.name_length)
        self.country = CountryPicker("Country", project)
        self.country.set_countries([CountryChoice(label, label, country)
                                    for label, country in B.country_choices(project.countries)])
        self.country.setCurrentText(L.get("country", ""))
        general.addRow(_("Country"), self.country)
        self.clubs = QSpinBox()
        self.clubs.setRange(1 if L.get("others") else B.clubs_min(L), B.OTHERS_MAX if L.get("others") else B.CLUBS_MAX)
        self.clubs.setValue(L.get("clubs", 12))
        general.addRow(_("Clubs"), self.clubs)
        self.heading(general, "How this league is used")
        self.competition_type = QComboBox()
        self.competition_type.addItem(_("Playable domestic league"), "league")
        self.competition_type.addItem(_("Exhibition-only league"), "exhibition")
        self.competition_type.addItem(_("Clubs in no league"), "others")
        general.addRow(_("Competition type"), self.competition_type)
        self.type_note = hint("")
        general.addRow(self.type_note)
        self.others = QComboBox()
        self.others.addItem(_("(no -- a league)"), None)
        for k, t in others_labels().items():
            self.others.addItem(t, k)
        self.others.setCurrentIndex(max(0, self.others.findData(L.get("others"))))
        general.addRow(_("Select Team group"), self.others)
        self.others.model().item(0).setEnabled(False)
        self.others_cupmode = hint(_("Cup mode can fill its Champions League field with clubs from Other European teams."))
        general.addRow(self.others_cupmode)
        self.competition_type.setCurrentIndex(2 if L.get("others") else 1 if L.get("exhibition") else 0)

        sp = L.get("split") or {}
        self.format_heading = self.heading(fmt, "Competition format")
        self.rr = QRadioButton(_("Round-robin"))
        self.split = QRadioButton(_("Split league"))
        self.ap = QRadioButton(_("Apertura & Clausura").replace("&", "&&"))
        formats = QButtonGroup(self)
        self.format_descriptions = {
            self.rr: _("Every club plays every other club in one league table."),
            self.split: _("Clubs play a regular season, then play extra matches within their split group."),
            self.ap: _("Two tournaments with separate standings. The combined table decides promotion and relegation."),
        }
        for button, description in self.format_descriptions.items():
            formats.addButton(button)
            button.setToolTip(description)
            fmt.addRow(button)
        self.format_description = hint("")
        fmt.addRow(self.format_description)
        (self.ap if L.get("apertura") else self.split if sp else self.rr).setChecked(True)
        self.legs = QSpinBox()
        self.legs.setRange(1, B.LEGS_MAX)
        self.legs.setValue(L.get("legs", 2))
        self.slegs = QSpinBox()
        self.slegs.setRange(1, B.LEGS_MAX)
        self.slegs.setValue(sp.get("legs", 2))
        self.regular_fields = self.format_fields((_("Meetings per opponent"), self.legs),
                                                  (_("Meetings before the split"), self.slegs))
        self.regular_panel = self.format_panel(
            self.special_title(_("Regular season")),
            self.apertura_help(_("Choose how many times each club plays every opponent in the regular season.")),
            self.regular_fields)
        fmt.addRow(self.regular_panel)
        self.group_count = QComboBox()
        for count in (2, 3):
            self.group_count.addItem(str(count), count)
        try:
            saved_groups = [int(size) for size in sp.get("groups", [])]
        except (TypeError, ValueError):
            saved_groups = []
        self.split_group_drafts = {}
        if len(saved_groups) in (2, 3):
            self.split_group_drafts[len(saved_groups)] = saved_groups
            self.group_count.setCurrentIndex(self.group_count.findData(len(saved_groups)))
        elif sp:
            self.group_count.addItem(_("Choose two or three groups"), None)
            self.group_count.setCurrentIndex(2)
            self.group_count.model().item(2).setEnabled(False)
        self.group_sizes = []
        for _index in range(3):
            self.group_sizes.append(QSpinBox())
        self.split_feedback = self.apertura_help("")
        self.glegs = QSpinBox()
        self.glegs.setRange(1, B.LEGS_MAX)
        gl = sp.get("group_legs", 2)
        self.glegs_list = gl if isinstance(gl, list) else None
        self.glegs.setValue(max(gl) if isinstance(gl, list) else gl)
        self.split_fields = self.format_fields(
            (_("Number of groups"), self.group_count),
            *((_("Group %d clubs") % (i + 1), size) for i, size in enumerate(self.group_sizes)),
            (_("Meetings after the split"), self.glegs))
        self.split_panel = self.format_panel(
            self.special_title(_("Split stage")),
            self.apertura_help(_("Clubs are placed in groups by their regular-season standings. The highest finishers go into the top group, then the next clubs fill the following group.")),
            self.split_fields, self.split_feedback)
        fmt.addRow(self.split_panel)
        self.po = QComboBox()
        for n, t in ((8, _("8 clubs")), (4, _("4 clubs")), (0, _("No play-off"))):
            self.po.addItem(t, n)
        ap = L.get("apertura") or {}
        self.po.setCurrentIndex(max(0, self.po.findData(int(ap.get("playoff", 8)) if isinstance(ap, dict) else 8)))
        # #155 (Liga FUTVE): the play-off's format, its names and logos, and a grand final
        ap = ap if isinstance(ap, dict) else {}
        self.ap_keep = ap
        self.po_fmt = QComboBox()
        self.po_fmt.addItem(_("a knockout"), "knockout")
        self.po_fmt.addItem(_("two groups of four"), "groups")
        self.po_fmt.setCurrentIndex(max(0, self.po_fmt.findData(ap.get("playoff_format") or "knockout")))
        self.po_fmt.setToolTip(_(
            "The playoffs of 8 clubs: a knockout (two legs a round, a one-match final), or two groups of "
            "four (1st, 4th, 5th and 8th of the tournament, and 2nd, 3rd, 6th and 7th) playing each other "
            "home and away, and the two group winners in a one-match final. That final is a competition "
            "of its own: its winner gets its own title in the Palmares, with the final's name and logo."))
        names = ap.get("names") or {}
        self.po_names = {k: QLineEdit(names.get(k, "")) for k in B.PLAYOFF_NAME_KEYS}
        for k, t in (("playoff_apertura", _("(the league's name + Apertura Playoffs)")),
                     ("playoff_clausura", _("(the league's name + Clausura Playoffs)")),
                     ("final_apertura", _("(the league's name + Apertura Final)")),
                     ("final_clausura", _("(the league's name + Clausura Final)"))):
            self.po_names[k].setPlaceholderText(t)
        logos = ap.get("logos") or {}
        self.fa_logo = self.format_logo(logos.get("final_apertura"), _("Apertura final logo"))
        self.fc_logo = self.format_logo(logos.get("final_clausura"), _("Clausura final logo"))
        self.gf = QComboBox()
        for k, t in ((None, _("no grand final")), ("two_legs", _("two legs")), ("single", _("one match"))):
            self.gf.addItem(t, k)
        g0 = ap.get("grand_final")
        self.gf.setCurrentIndex(max(0, self.gf.findData("two_legs" if g0 is True else g0 or None)))
        self.po_names["grand_final"].setPlaceholderText(_("(the league's name + Grand Final)"))
        self.gf_logo = self.format_logo(logos.get("grand_final"), _("Logo for the grand final"))
        self.alegs = QSpinBox()
        self.alegs.setRange(1, 2 if self.fl27 or isinstance(ap, dict) and ap.get("legs") == 2 else 1)
        self.alegs.setValue(ap.get("legs", 1) if isinstance(ap, dict) else 1)
        self.ap_regular_note = self.apertura_help("")
        self.ap_regular_panel = self.format_panel(
            self.special_title(_("Regular season")),
            self.apertura_help(_("Apertura and Clausura each start with a league table. These meetings take place before either tournament's play-offs.")),
            self.format_fields((_("Meetings per opponent in each tournament"), self.alegs)), self.ap_regular_note)
        self.ap_playoff_note = self.apertura_help("")
        self.ap_playoff_format = self.format_fields((_("Play-off format"), self.po_fmt))
        self.ap_playoff_panel = self.format_panel(
            self.special_title(_("Tournament play-offs")),
            self.apertura_help(_("Choose how many clubs advance from each tournament's standings to its own play-offs.")),
            self.format_fields((_("Play-off"), self.po), (None, self.ap_playoff_format)), self.ap_playoff_note)
        self.ap_tournament_panels = []
        self.ap_tournament_finals = []
        for key, title, logo in (("apertura", _("Apertura"), self.fa_logo),
                                 ("clausura", _("Clausura"), self.fc_logo)):
            final = self.format_fields((_("Final name"), self.po_names[f"final_{key}"]),
                                       (None, self.apertura_help(logo.accessibleName())), (None, logo))
            self.ap_tournament_finals.append(final)
            panel = self.format_panel(
                self.special_title(title),
                self.format_fields((_("Play-off competition name"), self.po_names[f"playoff_{key}"])),
                final)
            self.ap_tournament_panels.append(panel)
        self.ap_grand_fields = self.format_fields(
            (_("Grand final name"), self.po_names["grand_final"]),
            (None, self.apertura_help(self.gf_logo.accessibleName())), (None, self.gf_logo))
        self.ap_grand_requirement = self.apertura_help(_("The grand final requires eight play-off clubs in two groups of four."))
        self.ap_grand_panel = self.format_panel(
            self.special_title(_("Grand final")),
            self.apertura_help(_("The Apertura and Clausura winners meet to decide the league champion. A club that wins both tournaments is champion without a grand final.")),
            self.ap_grand_requirement, self.gf, self.ap_grand_fields)
        self.ap_panels = (self.ap_regular_panel, self.ap_playoff_panel, *self.ap_tournament_panels, self.ap_grand_panel)
        for panel in self.ap_panels:
            fmt.addRow(panel)
        self.gf.currentIndexChanged.connect(lambda _i: self.playoff_state())
        self.po.currentIndexChanged.connect(lambda _i: self.playoff_state())
        self.po_fmt.currentIndexChanged.connect(lambda _i: self.playoff_state())
        self.playoff_state()
        self.season_heading = self.heading(fmt, "Season summary")
        self.format_note = hint("")
        fmt.addRow(self.format_note)
        self.format_warning = hint(_("Split leagues and Apertura & Clausura are experimental."))
        self.format_warning.setStyleSheet("color: %s" % theme.WARN)
        fmt.addRow(self.format_warning)
        self.season = QComboBox()
        for k, t in (("august", _("August to May")), ("calendar", _("February to December"))):
            self.season.addItem(t, k)
        self.season.setCurrentIndex(max(0, self.season.findData(self.own_season)))
        self.calendar_note = self.apertura_help("")
        self.season_fields = self.format_fields((_("Season"), self.season))
        self.calendar_panel = self.format_panel(
            self.special_title(_("Season calendar")),
            self.apertura_help(_("Choose when the league starts and ends its season.")),
            self.season_fields, self.calendar_note)
        fmt.addRow(self.calendar_panel)
        from .calendar_overrides import CalendarOverrides
        overrides = dict(L.get("calendar_days") or {})
        self.calendar_editor = CalendarOverrides(overrides, self.suggest_calendar_dates)
        self.cup_calendar = CalendarOverrides(overrides, self.suggest_calendar_dates, cup_phase="cup")
        self.supercup_calendar = CalendarOverrides(overrides, self.suggest_calendar_dates, cup_phase="supercup")
        self.calendar_editors = (self.calendar_editor, self.cup_calendar, self.supercup_calendar)
        for editor in self.calendar_editors:
            editor.changed.connect(self.apertura_calendar_state)
        self.caldays_row = self.format_panel(self.special_title(_("Season scheduling")), self.calendar_editor)
        fmt.addRow(self.caldays_row)
        self.gf.currentIndexChanged.connect(self.apertura_calendar_state)
        self.po_fmt.currentIndexChanged.connect(self.apertura_calendar_state)

        self.above = LeagueAboveSelector(project, self.country_name, league, L.get("above"))
        self.pyramid_link = self.pyramid_field("League above", self.above)
        self.division_overview = QWidget()
        overview = QVBoxLayout(self.division_overview)
        overview.setContentsMargins(0, 0, 0, 0)
        overview.setSpacing(3)
        self.pyramid_rows = {}
        self.pyramid_structure = ()
        self.pyramid_art_key = None
        self.pyramid_art_plan, self.pyramid_art_index = None, {}
        self.pyramid_warning = self.pyramid_note(warning=True)
        pyramid.addWidget(self.format_panel(self.special_title(_("Division overview")), self.pyramid_link,
                                           self.division_overview, self.pyramid_warning))

        self.exchange = QSpinBox()
        self.exchange.setRange(0, 6)
        self.exchange.setValue(3 if L.get("exchange") is None else int(L["exchange"]))
        self.exchange_note = self.pyramid_note()
        self.promotion_controls = self.format_panel(self.special_title(_("Promotion")),
            self.pyramid_field("Promotion places", self.exchange), self.exchange_note)
        pyramid.addWidget(self.promotion_controls)

        self.relegation_mode = QComboBox()
        self.relegation_mode.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.relegation_mode.addItem(_("Automatic"), False)
        self.relegation_mode.addItem(_("Fixed"), True)
        mode_label = QLabel(_("Relegation mode"))
        mode_label.setBuddy(self.relegation_mode)
        self.relegation_mode.setAccessibleName(mode_label.text())
        fixed = int(L.get("relegate") or 0)
        self.relegation_mode.setCurrentIndex(int(bool(fixed)))
        self.relegate = QSpinBox()
        self.relegate.setRange(1, 12)
        self.relegate.setValue(fixed or 1)
        self.relegate.setAccessibleName(_("Relegation places"))
        self.relegate.setToolTip(self.relegate.accessibleName())
        self.relegation_note = self.pyramid_note()
        relegation_fields = QWidget()
        relegation_row = FlowLayout(relegation_fields)
        relegation_row.addWidget(row(mode_label, self.relegation_mode, stretch=False))
        relegation_row.addWidget(self.relegate)
        self.relegation_controls = self.format_panel(self.special_title(_("Relegation to lower divisions")),
                                                    relegation_fields, self.relegation_note)
        pyramid.addWidget(self.relegation_controls)

        # regions (recipe "zones", Dolokhov 08.12.): the regions of its country a group of a division covers
        self.zones = ZoneList(country_zones(project, L.get("country", "")), L.get("zones") or [])
        self.zones.setAccessibleName(_("Regions"))
        self.zones_panel = self.format_panel(
            self.special_title(_("Regions")),
            self.pyramid_note(_("for a group of a division: the regions it covers; none ticked = a national "
                                "league. A club relegated into the groups, or promoted from a regional league "
                                "below them, goes to the group of its region; the clubs of a league covering "
                                "one region have it already. The list: Regions of a country on the Leagues "
                                "page")),
            self.zones)
        pyramid.addWidget(self.zones_panel)

        # youth league (recipe "age_limit", Dolokhov 08.12.): the ages its players may have; fl26regen
        # replaces the players who are too old at New Year
        lim = B.age_limit_of(L.get("age_limit"))
        self.youth = QCheckBox(_("Youth league, players aged"))
        self.youth.setChecked(bool(lim))
        self.age_lo, self.age_hi = QSpinBox(), QSpinBox()
        for w, v in ((self.age_lo, lim[0] if lim else 15), (self.age_hi, lim[1] if lim else 18)):
            w.setRange(B.AGE_MIN, B.AGE_MAX)
            w.setValue(v)
        self.age_lo.setAccessibleName(_("Ages"))
        self.age_hi.setAccessibleName(_("to"))
        youth_fields = QWidget()
        youth_row = FlowLayout(youth_fields)
        youth_row.addWidget(row(self.youth, self.age_lo, QLabel(_("to")), self.age_hi, stretch=False))
        self.youth_panel = self.format_panel(
            self.special_title(_("Ages")),
            youth_fields,
            self.pyramid_note(_("an U19 league: 15 to 18. Build makes its squads that young, and at each New "
                                "Year a player of the squad who is now too old is replaced in his place by a "
                                "new young player. The parent club is not used yet: the old player leaves "
                                "the game, he does not move to it.")))
        self.youth.toggled.connect(lambda on: (self.age_lo.setEnabled(on), self.age_hi.setEnabled(on)))
        self.age_lo.setEnabled(self.youth.isChecked())
        self.age_hi.setEnabled(self.youth.isChecked())
        pyramid.addWidget(self.youth_panel)

        po = L.get("playoff") if isinstance(L.get("playoff"), dict) else {}
        self.promo_kind = QComboBox()
        for k, t in (("", _("No play-off")), ("places", _("Knockout for the last promotion place")),
                     ("tie", _("Two-club tie against the upper league"))):
            self.promo_kind.addItem(t, k)
        self.promo_kind.setSizeAdjustPolicy(QComboBox.AdjustToContents)
        self.promo_kind.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.promo_kind.setCurrentIndex(max(0, self.promo_kind.findData(
            "tie" if po.get("tie") else "places" if po.get("places") else "")))
        self.promo_from, self.promo_to = QSpinBox(), QSpinBox()
        places = po.get("places") or [3, 6]
        for w, v in ((self.promo_from, places[0]), (self.promo_to, places[-1])):
            w.setRange(1, B.CLUBS_MAX)
            w.setValue(int(v))
        self.promo_with = QLineEdit(", ".join(str(x) for x in po.get("with") or []))
        self.promo_with.setToolTip(_("Enter the league names of groups sharing this play-off, separated by commas."))
        self.promo_positions = row(self.pyramid_field("First eligible position", self.promo_from),
                                   self.pyramid_field("Last eligible position", self.promo_to), stretch=False)
        self.promo_groups = self.pyramid_field("Additional groups", self.promo_with)
        self.playoff_note = self.pyramid_note()
        self.playoff_warning = self.pyramid_note(warning=True)
        self.playoff_preview = QWidget()
        preview_layout = QVBoxLayout(self.playoff_preview)
        preview_layout.setContentsMargins(0, 0, 0, 0)
        preview_layout.setSpacing(0)
        self.playoff_spans = None
        self.playoff_heading = self.special_title(_("Promotion play-off"))
        self.playoff_mode_field = self.format_fields((_("Play-off mode"), self.promo_kind))
        self.promo_kind.setAccessibleName(_("Play-off mode"))
        self.playoff_controls = self.format_panel(self.playoff_heading, self.playoff_mode_field, self.playoff_note,
            self.promo_positions, self.promo_groups, self.playoff_warning, self.playoff_preview)
        pyramid.addWidget(self.playoff_controls)

        # Place dynamic schedulers directly in the vertical section stack.
        # Each form only aligns the labels and fields within its own cup.
        self.cup_forms = []
        national = self.add_cup_form(cups)
        self.national_heading = self.heading(national, "National cup")
        self.national_admin = hint(_("The top division manages the national cup. Original game cups are managed by the game."))
        national.addRow(self.national_admin)
        self.cup = QCheckBox(_("Enable national cup"))
        self.cup.setChecked(bool(L.get("cup")))
        self.cup_name = QLineEdit(L.get("cup_name", ""))
        self.cup_name.setPlaceholderText(_("(the league's name + Cup)"))
        self.national_note = hint(_("Knockout cup for the top division and eligible lower divisions."))
        national.addRow(self.national_note)
        national.addRow(self.cup)
        national.addRow(_("Name"), self.cup_name)
        cups.addWidget(self.cup_calendar)
        self.cup_join = QCheckBox(_("Send the best clubs to the national cup"))
        self.cup_join.setChecked(bool(L.get("cup_join")))
        self.cup_join.setToolTip(_("Eligible third divisions can send clubs to the national cup, up to 44 in the field."))
        cups.addWidget(self.cup_join)
        super_cup = self.add_cup_form(cups)
        self.supercup_heading = self.heading(super_cup, "Super cup")
        self.supercup = QCheckBox(_("Enable super cup"))
        self.supercup.setChecked(bool(L.get("supercup")))
        self.supercup_name = QLineEdit(L.get("supercup_name", ""))
        self.supercup_name.setPlaceholderText(_("(the league's name + Super Cup)"))
        self.supercup_note = hint(_("One match before the season between the league champion and national cup winner."))
        super_cup.addRow(self.supercup_note)
        self.supercup_dependency = hint(_("Enable the national cup to use the super cup."))
        super_cup.addRow(self.supercup_dependency)
        super_cup.addRow(self.supercup)
        super_cup.addRow(_("Name"), self.supercup_name)
        cups.addWidget(self.supercup_calendar)
        league_cup = self.add_cup_form(cups)
        self.lcup_heading = self.heading(league_cup, "League cup")
        self.lcup = QCheckBox(_("Enable league cup"))
        self.lcup.setChecked(bool(L.get("league_cup")))
        self.lcup_name = QLineEdit(L.get("league_cup_name", ""))
        self.lcup_name.setPlaceholderText(_("(the league's name + League Cup)"))
        self.lcup_note = hint(_("Single-match knockout for this division and the one below, up to 44 clubs.")
                              + " " + _("Default cup dates follow the domestic season."))
        from .calendar_overrides import CupRoundDates
        self.lcup_days = CupRoundDates(L.get("league_cup_days"), B.LEAGUE_KO_DAYS, _("League cup"),
                                       lambda days: self.validate_cup_dates(days, _("League cup")))
        league_cup.addRow(self.lcup_note)
        league_cup.addRow(self.lcup)
        league_cup.addRow(_("Name"), self.lcup_name)
        cups.addWidget(self.lcup_days)
        third_cup = self.add_cup_form(cups)
        self.trophy_heading = self.heading(third_cup, "Third cup")
        self.trophy = QCheckBox(_("Enable third cup"))
        self.trophy.setChecked(bool(L.get("trophy")))
        self.trophy_name = QLineEdit(L.get("trophy_name", ""))
        self.trophy_name.setPlaceholderText(_("(the league's name + Trophy)"))
        self.trophy_note = hint(_("August-season knockout for this lower division and the one below, up to 44 clubs."))
        self.trophy_days = CupRoundDates(L.get("trophy_days"), B.TROPHY_DAYS, _("Third cup"),
                                         lambda days: self.validate_cup_dates(days, _("Third cup")))
        third_cup.addRow(self.trophy_note)
        third_cup.addRow(self.trophy)
        third_cup.addRow(_("Name"), self.trophy_name)
        cups.addWidget(self.trophy_days)
        self.fl27_note = hint(_("Custom cup dates and the third cup require FL 2027."))
        finals = self.add_cup_form(cups)
        finals.addRow("", self.fl27_note)
        divider = QFrame()
        divider.setFrameShape(QFrame.HLine)
        divider.setFixedHeight(1)
        divider.setStyleSheet("background: %s; border: none;" % theme.BORDER)
        finals.addRow(divider)
        self.finals_presentation_heading = self.heading(finals, "Finals presentation")
        # #155: the league's finals in the trophy ceremony, with the cinematics they are given
        self.cer = QCheckBox(_("the finals end in the trophy ceremony"))
        self.cer.setChecked(bool(L.get("ceremony")))
        finals.addRow(_("Trophy ceremony"), row(self.cer, helpmark(
            "The league's finals end like a big final of the game, with the trophy and the celebration: the "
            "national cup's and the super cup's, the playoffs' finals (two groups of four) and the grand "
            "final, after its second leg. The game knows no final of a new league; this one borrows a final "
            "of the base game no world uses (the old Copa Sudamericana's). Every final of a world has a ceremony "
            "without it now; with it the super cup takes the cup final's.")))
        cine = L.get("cinematics") or {}
        folders = cine_folders(parent)
        self.cine = {}
        for k in [k for k, _w in B.CINE_FINALS]:
            c = QComboBox()
            c.setEditable(True)
            c.setInsertPolicy(QComboBox.NoInsert)
            c.addItem(_("(the game's)"), "")
            for f in folders:
                c.addItem(f, f)
            v = cine.get(k) or ""
            if v and c.findData(v) < 0:
                c.addItem(v, v)                       # a folder this game has not got: kept
            c.setCurrentIndex(max(0, c.findData(v)))
            self.cine[k] = c
        # one final a row: #174's sections are as wide as the dialog, no sideways scroll
        finals.addRow(hint(_("Cinematics")))
        finals.addRow(_("Cup"), row(self.cine["cup"], helpmark(
            "The scenes of the league's finals -- the entrance, the stadium dressing, the trophy ceremony -- "
            "from a folder of the game's cinematics packs (SiderAddons\\content\\cinematics: LIB, UEFA Champions "
            "League F ...). The cup: its final; the super cup, the playoffs' finals and the grand final: every "
            "match. (the game's): the scenes the game gives it.")))
        for k, label in (("super_cup", "Super cup"), ("final_apertura", "Apertura final"),
                         ("final_clausura", "Clausura final"), ("grand_final", "Grand final")):
            finals.addRow(_(label), row(self.cine[k]))
        self.cups_note = hint(_("Domestic cups require an eligible playable division."))
        finals.addRow(self.cups_note)

        self.heading(appearance, "League identity")
        league_logo_path = {"logo": L.get("logo")}
        self.logo = LeagueLogoField(league_logo_path, "logo", project, kept=built_logo(project, league))
        appearance.addRow(_("Logo"), self.logo)
        self.identity_logo = LeagueLogoField(league_logo_path, "logo", None, kept=self.logo.kept)
        general.insertRow(general.getWidgetPosition(self.clubs)[0] + 1, _("Logo"), self.identity_logo)
        self.logo.preview_changed.connect(self.refresh_identity_logo)
        self.identity_logo.preview_changed.connect(self.logo.show_it)
        self.flag = PictureField(L.get("flag"), 52, "Default game flag", project=project, asset_sources=True)
        self.flag.setToolTip(_("A custom picture replaces the game's flag for this country while the world is active."))
        appearance.addRow(_("Country flag"), self.flag)
        self.heading(appearance, "Competition graphics")
        self.competition_logos = {}
        self.competition_logo_forms = {}
        self.logo_paths = {}
        for attr, key, label, form, after in (
            ("cup_logo", "cup_logo", "National cup", national, self.cup_name),
            ("supercup_logo", "supercup_logo", "Super cup", super_cup, self.supercup_name),
            ("lcup_logo", "league_cup_logo", "League cup", league_cup, self.lcup_name),
            ("trophy_logo", "trophy_logo", "Third cup", third_cup, self.trophy_name),
            ("po_logo", "playoff_logo", "Play-offs", None, None),
        ):
            self.logo_paths[key] = L.get(key)
            field = LeagueLogoField(self.logo_paths, key, project)
            duplicate = LeagueLogoField(self.logo_paths, key, project)
            appearance.addRow(_(label), field)
            if attr == "po_logo":
                duplicate.empty = "Default"
                duplicate.show_it(notify=False)
                self.promotion_logo_title = self.special_title("")
                self.promotion_logo_note = self.pyramid_note()
                self.promotion_logo_panel = QWidget()
                artwork = QVBoxLayout(self.promotion_logo_panel)
                artwork.setContentsMargins(0, 3, 0, 0)
                artwork.setSpacing(4)
                for widget in (self.promotion_logo_title, duplicate, self.promotion_logo_note):
                    artwork.addWidget(widget)
                self.playoff_controls.layout().addWidget(self.promotion_logo_panel)
            else:
                form.insertRow(form.getWidgetPosition(after)[0] + 1, _("Logo"), duplicate)
            field.preview_changed.connect(lambda other=duplicate: other.show_it(notify=False))
            duplicate.preview_changed.connect(lambda other=field: other.show_it(notify=False))
            self.competition_logos[field] = duplicate
            if form is not None:
                self.competition_logo_forms[duplicate] = form
            setattr(self, attr, field)

        from ..pitch import FormationPick
        self.heading(formation, "League default")
        formation.addRow(hint(_("Individual clubs can override the league default.")))
        self.formation = FormationPick(project.formations(), L.get("formation", ""),
                                       first=_("Automatic from each club's squad"),
                                       resolve=getattr(project, "formation_reference", None),
                                       league_preview=True)
        self.formation.layout().setAlignment(self.formation.pitch, Qt.AlignHCenter)
        formation.addRow(self.formation)
        self.formation_note = self.formation.note
        self.formation.combo.currentIndexChanged.connect(self.formation_state)

        self.heading(qualification, "Domestic access")
        self.confederation_note = hint("")
        self.confederation_note.setTextFormat(Qt.PlainText)
        qualification.addRow(self.confederation_note)
        self.qualification_note = hint("")
        qualification.addRow(self.qualification_note)
        self.qualification_warning = hint("")
        self.qualification_warning.setStyleSheet("color: %s" % theme.WARN)
        qualification.addRow(self.qualification_warning)
        self.keep_legacy_places = QCheckBox(_("Keep saved places"))
        self.keep_legacy_places.setToolTip(_("Keep the existing unavailable destinations"))
        qualification.addRow(self.keep_legacy_places)
        self.europe = EuropeTable(L.get("europe"), self.clubs.value(), modern=Q.modern(project.recipe),
                                  competitions=(), preserve_legacy=True, cup_winner=self.cup.isChecked(),
                                  preliminary=L.get("europe_pre") or [])
        self.europe.table.setColumnWidth(0, 108)
        qualification.addRow(self.europe)
        self.heading(qualification, "Configured allocations")
        self.qualification_totals = hint("")
        self.qualification_totals.setTextFormat(Qt.PlainText)
        qualification.addRow(self.qualification_totals)
        qualification.addRow(hint(_("The competition plan can route clubs to a different stage from their configured destination.")))
        self.special_heading = self.heading(qualification, "Special qualification rules")
        qualification.addRow(hint(_("Optional rules for special league formats, such as Venezuela\u2019s Liga FUTVE.")
                                  + " " + _("Neither option is required to create or build a league.")))
        self.porder = QCheckBox(_("Use finals results"))
        self.porder.setChecked(str(L.get("places_order") or "").strip().lower() == "finals")
        self.finals_note = hint(_("Normally, league places follow the overall standings. With this rule, finals results take priority for some places."))
        self.finals_requirements = hint("")
        self.first_season_requirements = hint("")
        self.finals_preview = QWidget()
        priority = QVBoxLayout(self.finals_preview)
        priority.setContentsMargins(0, 0, 0, 0)
        priority.setSpacing(5)
        self.priority_groups = {}
        for number, title in ((3, _("Copa Libertadores")), (9, _("Copa Sudamericana"))):
            logo, entries = QLabel(), hint("")
            # Keep the wrapped list at its content height so the section scrolls instead.
            entries.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
            logo.hide()
            heading = row(logo, self.special_title(title))
            self.priority_groups[number] = logo, entries
            priority.addWidget(self.special_panel(heading, entries))
        priority.addWidget(hint(_(
            "If a finalist is unavailable, the next eligible club in the standings takes the place.")))
        self.priority_artwork_started = False
        self.noabroad = QCheckBox(_("Skip first season"))
        self.noabroad.setChecked(L.get("first_season_abroad") is False)
        self.first_season_preview = hint("")
        self.first_season_status = QLabel()
        first_title = row(self.first_season_status, self.special_title(_("First season")))
        following_title = row(QLabel(self.special_status_markup(True)), self.special_title(_("Following seasons")))
        self.season_preview = row(self.special_panel(first_title, self.first_season_preview),
                                  self.special_panel(following_title, hint(_("Normal qualification rules apply."))),
                                  stretch=False)
        for index in range(2):
            self.season_preview.layout().setStretch(index, 1)
        self.reassignment_note = hint(_("Vacant qualifying-round places go to the next eligible clubs from other leagues in that round."))
        self.incompatible_special = hint(_("Some saved qualification rules are unavailable with these settings."))
        self.incompatible_special.setStyleSheet("color: %s" % theme.WARN)
        self.clear_special = QPushButton(_("Clear incompatible rules"))
        self.clear_special.setAutoDefault(False)
        qualification.addRow(self.special_panel(self.special_title(_("Continental places in finals order")),
                                                self.finals_note, self.finals_requirements, self.porder,
                                                self.finals_preview))
        qualification.addRow(self.special_panel(self.special_title(_("First-season continental participation")),
                                                hint(_("The league skips continental cups in the first season of a new career. Normal qualification resumes in the second season.")),
                                                self.first_season_requirements, self.noabroad, self.season_preview,
                                                self.reassignment_note))
        qualification.addRow(self.incompatible_special)
        qualification.addRow(self.clear_special)
        self.clear_special.clicked.connect(self.clear_incompatible_qualification)
        for signal in (self.porder.toggled, self.noabroad.toggled, self.season.currentIndexChanged,
                       self.po_fmt.currentIndexChanged, self.gf.currentIndexChanged):
            signal.connect(self.special_qualification_state)
        self.europe.changed = self.qualification_warning_state

        self.heading(general, "Configuration summary")
        self.configuration = {}
        self.configuration_rows = {}
        summary = QWidget()
        rows = QVBoxLayout(summary)
        rows.setContentsMargins(0, 0, 0, 0)
        rows.setSpacing(0)
        general.addRow(summary)
        for index in range(self.FORMAT, len(self.SECTIONS)):
            title = _(self.SECTIONS[index])
            shortcut = LeagueSummaryRow()
            shortcut.setObjectName("configurationRow")
            shortcut.setAutoDefault(False)
            shortcut.setCursor(Qt.PointingHandCursor)
            shortcut.setAccessibleName(title)
            shortcut.clicked.connect(lambda checked=False, i=index: self.navigation.setCurrentRow(i))
            shortcut.setStyleSheet("""
                QPushButton#configurationRow { background: transparent; border: 0;
                    border-bottom: 1px solid %s; padding: 0; }
                QPushButton#configurationRow:hover, QPushButton#configurationRow:focus {
                    background: %s; }
                QPushButton#configurationRow:focus { border-bottom-color: %s; }
            """ % (theme.BORDER, theme.PANEL2, theme.ACCENT))
            heading = EditorSummaryValue(title, theme.TEXT)
            value = EditorSummaryValue()
            value.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
            chevron = EditorSummaryValue("\u203a")
            chevron.setMinimumWidth(chevron.sizeHint().width())
            cells = QHBoxLayout(shortcut)
            cells.setContentsMargins(7, 5, 8, 5)
            cells.setSpacing(12)
            for cell in (heading, value, chevron):
                cell.setAttribute(Qt.WA_TransparentForMouseEvents)
            cells.addWidget(heading)
            cells.addWidget(value, 1)
            cells.addWidget(chevron)
            rows.addWidget(shortcut)
            self.configuration[index] = value
            self.configuration_rows[index] = (shortcut, heading)
        title_width = max(heading.sizeHint().width() for _button, heading in self.configuration_rows.values())
        for _button, heading in self.configuration_rows.values():
            heading.setMinimumWidth(title_width)
        for field in (self.cup_name, self.supercup_name, self.lcup_name, self.trophy_name):
            field.textChanged.connect(self.update_configuration)
        for field in (self.logo, self.flag, *self.competition_logos, *self.competition_logos.values()):
            field.preview_changed.connect(self.update_configuration)
        self.cup_join.toggled.connect(self.update_configuration)
        self.formation_state()

        self.name.textChanged.connect(self.name_length_state)
        self.name.textChanged.connect(self.pyramid_state)
        self.country.currentTextChanged.connect(self.country_changed)
        self.logo.preview_changed.connect(self.update_header)
        self.logo.preview_changed.connect(self.refresh_pyramid_artwork)
        self.flag_timer = QTimer(self)
        self.flag_timer.setSingleShot(True)
        self.flag_timer.setInterval(250)
        self.flag_timer.timeout.connect(self.load_country_flag)
        self.flag.preview_changed.connect(self.refresh_country_flag)
        self.clubs.valueChanged.connect(self.europe.set_clubs)
        for widget in (self.legs, self.slegs, self.glegs, self.alegs):
            widget.valueChanged.connect(self.format_state)
        self.clubs.valueChanged.connect(self.refresh_split_groups)
        self.group_count.currentIndexChanged.connect(self.refresh_split_groups)
        for size in self.group_sizes:
            size.valueChanged.connect(self.split_group_edited)
        self.po.currentIndexChanged.connect(self.format_state)
        self.po.currentIndexChanged.connect(self.appearance_state)
        for button in (self.rr, self.split, self.ap):
            button.toggled.connect(self.format_state)
        self.ap.toggled.connect(self.appearance_state)
        self.above.currentIndexChanged.connect(self.context_state)
        self.competition_type.currentIndexChanged.connect(self.type_changed)
        self.others.currentIndexChanged.connect(self.other_group_changed)
        self.season.currentIndexChanged.connect(self.season_changed)
        self.promo_kind.currentIndexChanged.connect(self.pyramid_state)
        self.relegation_mode.currentIndexChanged.connect(self.pyramid_state)
        formats.buttonToggled.connect(lambda _button, checked: self.pyramid_state() if checked else None)
        self.cup_join.toggled.connect(self.pyramid_state)
        self.promo_kind.currentIndexChanged.connect(self.appearance_state)
        for widget in (self.exchange, self.relegate, self.promo_from, self.promo_to, self.clubs):
            widget.valueChanged.connect(self.pyramid_state)
        self.promo_with.textChanged.connect(self.pyramid_state)
        for button in (self.cup, self.supercup, self.lcup, self.trophy):
            button.toggled.connect(self.cup_state)
        self.refresh_split_groups()
        self.context_state()
        self.zones_state()
        self.initial_values = self.editor_values()
        settings = _settings_of(self.app)
        remembered = settings.get(self.SECTION_SETTING) if league is not None else None
        index = self.SECTIONS.index(remembered) if remembered in self.SECTIONS else self.GENERAL
        if self.navigation.item(index).isHidden():
            index = self.GENERAL
        self.stack.setCurrentIndex(index)
        if index == self.PYRAMID:
            self.refresh_pyramid_artwork()
        self.navigation.setCurrentRow(index)
        self.navigation.currentRowChanged.connect(self.section_changed)
        (self.name if index == self.GENERAL else self.navigation).setFocus()

    def section_changed(self, index):
        if index < 0:
            return
        self.stack.setCurrentIndex(index)
        if index == self.PYRAMID:
            self.refresh_pyramid_artwork()
        settings = _settings_of(self.app)
        section = self.SECTIONS[index]
        if settings.get(self.SECTION_SETTING) != section:
            settings[self.SECTION_SETTING] = section
            save = getattr(self.app, "save_settings", None)
            if save is not None:
                save()

    def add_buttons(self, bb):
        if self.orig is None:
            super().add_buttons(bb)
            return
        previous, following = self.league_steps
        self.previous_button = QPushButton(_("Previous"))
        self.next_button = QPushButton(_("Next"))
        for button, target, tip in (
            (self.previous_button, previous, "Save changes before opening the previous league."),
            (self.next_button, following, "Save changes before opening the next league."),
        ):
            button.setAutoDefault(False)
            button.setEnabled(target is not None)
            button.setToolTip(_(tip))
            button.clicked.connect(lambda checked=False, i=target: self.ok(i))
        bb.button(QDialogButtonBox.Ok).setDefault(True)
        self.v.addWidget(row(self.previous_button, self.next_button, "stretch", bb, stretch=False))

    def update_configuration(self, *_args):
        dot = "  \u00b7  "
        playable = self.playable()
        lower = playable and self.above.currentData() is not None
        split = playable and self.split.isChecked()
        apertura = playable and self.ap.isChecked()
        selected = self.ap if apertura else self.split if split else self.rr
        format_parts = [selected.text().replace("&&", "&") if playable or self.is_exhibition()
                        else self.competition_type.currentText()]
        if not self.is_others():
            clubs = self.clubs.value()
            if split:
                spec = self.split_format()
                days = (spec["legs"] * B.rounds_of(clubs) + B.group_rounds(spec)
                        if self.split_groups_valid(spec["groups"]) else None)
                format_parts.append(_("%(regular)d regular / %(split)s split rounds") % {
                    "regular": spec["legs"], "split": "/".join(map(str, dict.fromkeys(B.group_legs_of(spec))))})
            else:
                rounds = self.alegs.value() if apertura else self.legs.value()
                days = rounds * B.rounds_of(clubs) * (2 if apertura else 1)
                format_parts.append((_("%d rounds per tournament") if apertura else _("%d rounds")) % rounds)
            if days is not None:
                format_parts.append(_("%d matchdays") % days)
        if playable:
            format_parts.append(self.season.currentText())

        movement = []
        if lower:
            movement.append(_("Promotion: %(places)d to %(league)s") % {
                "places": self.exchange.value(), "league": self.above.currentText()})
        if playable and not self.relegation_controls.isHidden():
            value = self.fixed_relegation()
            movement.append(_("Relegation: %s") % (str(value) if value else _("Automatic")))
        if lower and self.promo_kind.currentData():
            movement.append(self.promo_kind.currentText())
            if self.promo_kind.currentData() == "places":
                movement.append(_("Positions %(first)d–%(last)d") % {
                    "first": self.promo_from.value(), "last": self.promo_to.value()})
        if apertura and self.po.currentData():
            movement.append(_("Tournament play-offs: %s") % self.po.currentText())

        cups = [field.text().strip() or _(label) for label, check, field in (
            ("National cup", self.cup, self.cup_name), ("Super cup", self.supercup, self.supercup_name),
            ("League cup", self.lcup, self.lcup_name), ("Third cup", self.trophy, self.trophy_name),
        ) if check.isEnabled() and check.isChecked()]
        if self.cup_join.isEnabled() and self.cup_join.isChecked():
            cups.append(self.cup_join.text())
        artwork = [_(label) for label, path in (
            ("League logo", self.logo.path), ("Country flag", self.flag.path),
            ("National cup", self.cup_logo.path), ("Super cup", self.supercup_logo.path),
            ("League cup", self.lcup_logo.path), ("Third cup", self.trophy_logo.path),
            ("Play-offs", self.po_logo.path),
        ) if path]
        competition_names = dict(fl26world.COMPETITIONS)
        places = Counter()
        country = self.country_name()
        source = dict(name=(self.orig or {}).get("name", ""),
                      country=country, clubs=self.clubs.value(), cup=self.cup.isChecked(),
                      above=self.above.currentData(), exhibition=not playable)
        rows, concacaf, qualification_details = Q.league_concacaf_summary(
            self.project.recipe, source, self.project.confeds.get(country), self.europe.places())
        for _position, destination in rows:
            competition = fl26world.PLAYOFFS[destination][0] if destination in fl26world.PLAYOFFS else destination
            if competition == 4:
                competition = 3
            if destination in fl26world.CONMEBOL_STAGE_IDS:
                competition = 9 if destination == fl26world.SUD_FIRST else 3
            places[_(competition_names[competition]) if competition in competition_names
                   else _("Unavailable destination")] += 1
        qualification = ["%s (%d)" % (name, count) for name, count in places.items()]
        if concacaf:
            qualification.append(", ".join(concacaf))
        values = (
            dot.join(format_parts), dot.join(movement) or _("None"), dot.join(cups) or _("None"),
            dot.join(artwork) or _("Default"), self.formation.display_name() if self.formation.value() else _("Automatic"),
            dot.join(qualification) or _("None"),
        )
        for index, value in zip(self.configuration, values):
            self.configuration[index].setText(value)
            shortcut, _heading = self.configuration_rows[index]
            detail = "\n".join(qualification_details) if index == self.QUALIFICATION else ""
            shortcut.setToolTip(detail or value)
            shortcut.setAccessibleDescription(detail or value)

    def editor_values(self):
        """Compare draft values so unchanged legacy recipes keep their original representation."""
        return (
            self.name.text().strip(), self.country_name(), self.clubs.value(), self.competition_type.currentData(),
            self.others.currentData(), self.split.isChecked(), self.ap.isChecked(), self.legs.value(),
            self.split_format(), self.po.currentData(), self.alegs.value(), self.own_season,
            self.above.currentData(), self.exchange.value(), self.fixed_relegation(), self.promo_kind.currentData(),
            self.promo_from.value(), self.promo_to.value(), self.promo_with.text().strip(),
            self.cup.isChecked(), self.supercup.isChecked(), self.lcup.isChecked(), self.trophy.isChecked(),
            self.cup_join.isChecked(), self.cup_name.text().strip(), self.supercup_name.text().strip(),
            self.lcup_name.text().strip(), self.trophy_name.text().strip(),
            self.lcup_days.value(), self.trophy_days.value(),
            self.logo.path, self.flag.path, tuple(self.logo_paths.values()), self.formation.value(),
            self.europe.places(), self.europe.preliminary_marks(), self.europe.legacy_preliminary_marks(),
            # rel-050 (#155, #168, afac362f..9bb7cb0c): the finals, cinematics, ceremony, days by hand and
            # the Apertura/Clausura options; without them a change made only there was dropped on OK
            self.cer.isChecked(), tuple(sorted(self.cine_value().items())), self.po_fmt.currentData(),
            tuple((k, e.text().strip()) for k, e in sorted(self.po_names.items())), self.gf.currentData(),
            self.fa_logo.path, self.fc_logo.path, self.gf_logo.path, self.calendar_days_value(),
            self.porder.isChecked(), self.noabroad.isChecked(), tuple(self.zones.ticked()),
            self.youth.isChecked(), self.age_lo.value(), self.age_hi.value(),
        )

    @staticmethod
    def heading(form, text):
        label = QLabel(_(text))
        label.setObjectName("section")
        label.setWordWrap(True)
        label.setContentsMargins(0, 8, 0, 2)
        form.addRow(label)
        return label

    def fit(self):
        room = self.screen().availableGeometry()
        w, h = min(850, int(room.width() * .94)), min(640, int(room.height() * .88))
        self.resize(w, h)
        parent = self.parentWidget()
        center = parent.window().frameGeometry().center() if parent else room.center()
        self.move(max(room.left(), min(center.x() - w // 2, room.right() - w)),
                  max(room.top() + 30, min(center.y() - h // 2, room.bottom() - h)))

    def update_header(self, *_args):
        preview = self.logo.view.pixmap()
        if preview is not None and not preview.isNull():
            self.summary_logo.setPixmap(preview.scaled(48, 48, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        else:
            self.summary_logo.setText(_("Logo"))
        self.summary_name.setText(self.name.text().strip() or _("League"))
        details = [self.country_name() or self.country.currentText().strip()]
        if self.is_others() or self.is_exhibition():
            details.append(self.competition_type.currentText())
        else:
            tier = self.division()
            details.append(_("Division %d") % tier if tier else _("Unresolved division"))
        details.append(_("%d clubs") % self.clubs.value())
        self.summary_details.setText("  \u00b7  ".join(t for t in details if t))

    def type_changed(self, *_args):
        if self.is_others():
            with QSignalBlocker(self.others):
                self.others.setCurrentIndex(max(1, self.others.currentIndex()))
        self.context_state()

    def other_group_changed(self, *_args):
        if self.is_others() and self.others.currentData() is None:
            self.competition_type.setCurrentIndex(0)
        elif not self.is_others() and self.others.currentData() is not None:
            self.competition_type.setCurrentIndex(2)
        else:
            self.context_state()

    def is_others(self):
        return self.competition_type.currentData() == "others"

    def is_exhibition(self):
        return self.competition_type.currentData() == "exhibition"

    def playable(self):
        return not (self.is_others() or self.is_exhibition())

    def division(self):
        name = (self.orig or {}).get("name", "").strip().lower()
        return tier_of(self.project, self.above.currentData(), (name,) if name else ())

    def context_state(self, *_args):
        loose = self.is_others()
        general = self.forms[self.GENERAL]
        general.setRowVisible(self.others, loose)
        general.setRowVisible(self.others_cupmode, loose and self.others.currentData() == "europe")
        kind = self.competition_type.currentData()
        self.type_note.setText({
            "league": _("Plays a domestic season and can enter cups and the league pyramid."),
            "exhibition": _("For Kick Off only. These clubs still appear in Master League's team picker. Choose a playable club for a career."),
            "others": _("Clubs appear in a Select Team group and do not play a domestic league season."),
        }[kind])
        self.clubs.setRange(1 if loose else B.clubs_min(self.league), B.OTHERS_MAX if loose else B.CLUBS_MAX)
        self.name_length_state()
        self.season_follows()
        self.format_state()
        self.pyramid_state()
        self.cup_state()

    def showEvent(self, event):
        super().showEvent(event)
        self.refresh_country_flag()

    def refresh_country_flag(self):
        self.summary_flag.hide()
        if self.flag.default_preview is not None:
            self.flag.default_preview = None
            self.flag.show_it(notify=False)
        if self.isVisible():
            self.flag_timer.start()

    def load_country_flag(self):
        game = getattr(getattr(self.project, "app", None), "game", None)
        country, base = self.country_name(), self.project.base
        if not self.isVisible() or not base or not country or not getattr(game, "folder", None):
            return
        world = self.project.recipe.get("world", "")
        path = self.flag.path
        custom = (path if path and os.path.isfile(path) else self.flag.kept
                  if path and path == self.flag.was else None)

        def ready(images):
            if not isValid(self) or not self.isVisible() or self.country_name() != country or self.flag.path != path:
                return
            icon = QPixmap()
            if country in images and icon.loadFromData(images[country]):
                self.summary_flag.setPixmap(icon.scaled(30, 18, Qt.KeepAspectRatio, Qt.SmoothTransformation))
                self.summary_flag.setToolTip(country)
                self.summary_flag.show()
                if not path:
                    self.flag.default_preview = icon.scaled(self.flag.size, self.flag.size, Qt.KeepAspectRatio,
                                                            Qt.SmoothTransformation)
                    self.flag.show_it(notify=False)

        run_job(lambda _progress: gamecrest.country_flags(game, base, {country: 0}, world, {country: custom},
                                                         include_world=bool(path)),
                ready, lambda _trace: None)

    def country_changed(self, *_args):
        self.keep_legacy_places.setChecked(False)
        self.zones_state()
        self.update_header()
        self.qualification_options()
        self.refresh_country_flag()

    def zones_state(self):
        """the Regions list shows the regions of the country picked; hidden for a country without
        regions (unless the league still has some ticked: they can be taken off)"""
        if not hasattr(self, "zones"):
            return
        c = self.country_name() or ""
        same = c == getattr(self, "zones_country", self.league.get("country", ""))
        self.zones_country = c
        # the same country keeps what is ticked (a region the list lost too, so it can be taken off);
        # another country starts with none ticked
        self.zones.set_zones(country_zones(self.project, c), self.zones.ticked() if same else [])
        self.zones_panel.setVisible(self.zones.count() > 0)

    def qualification_options(self):
        conf = self.project.confeds.get(self.country_name())
        name = dict(CONFEDERATIONS).get(conf)
        self.confederation_note.setText(_("Confederation: %s") % name if name else _("Confederation unavailable"))
        eligible = self.playable() and self.above.currentData() is None
        choices = Q.destinations(conf, self.project.recipe) if eligible and conf in Q.TARGETS else []
        # #172 (as its league dialog): Round One is filled by the CONCACAF access (Qualification page)
        choices = [(c, n) for c, n in choices if c != B.concacaf.TARGET]
        self.europe.set_destinations(choices, Q.qualifying_cups(conf, self.fl27 and eligible))
        self.europe.set_confed(conf)
        self.europe.preset.setText(_("Preset"))
        allowed = dict(self.europe.competitions)
        self.europe.preset_places = [p for p in self.europe.preset_places if p[1] in allowed and p[0] <= self.clubs.value()]
        self.europe.preset.setEnabled(bool(self.europe.preset_places and allowed))
        self.europe.set_cup_winner(eligible and self.cup.isChecked())
        self.qualification_note.setText(
            _("Choose the destinations for league positions or the national cup winner.") if choices else
            _("Continental places are available to playable top divisions with a recognized confederation."))
        self.qualification_warning_state()

    def incompatible_places(self):
        return [combo.currentText() for _pos, combo in self.europe.place_rows()
                if not combo.model().item(combo.currentIndex()).isEnabled()]

    def qualification_warning_state(self):
        incompatible = self.incompatible_places()
        self.qualification_warning.setText(
            _("Unavailable destinations are kept: %s") % ", ".join(dict.fromkeys(incompatible)) if incompatible else "")
        self.qualification_warning.setVisible(bool(incompatible))
        labels = Counter(combo.currentText() for _pos, combo in self.europe.place_rows())
        self.qualification_totals.setText("\n".join("%s: %d" % (label, count) for label, count in labels.items())
                                          if labels else _("No continental places configured."))
        changed_country = self.country_name() != B.country_of(self.initial_country, self.project.countries)
        self.keep_legacy_places.setVisible(bool(incompatible) and changed_country and self.playable()
                                          and self.above.currentData() is None)
        self.special_qualification_state()
        self.update_configuration()

    @staticmethod
    def special_title(text):
        label = QLabel(text)
        label.setWordWrap(True)
        font = label.font()
        font.setBold(True)
        label.setFont(font)
        return label

    @staticmethod
    def special_panel(*widgets):
        panel = QFrame()
        panel.setObjectName("specialQualificationPanel")
        panel.setStyleSheet("QFrame#specialQualificationPanel { background: %s; border: 1px solid %s; "
                            "border-radius: 5px; }" % (theme.PANEL, theme.BORDER))
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(4)
        for widget in widgets:
            layout.addWidget(widget)
        return panel

    @staticmethod
    def special_status_markup(met):
        color, mark = (theme.GOOD, "&#10003;") if met else (theme.WARN, "&#9675;")
        return f'<b style="color: {color}">{mark}</b>'

    def special_qualification_requirements(self):
        return (
            (_("Playable top division"), self.playable() and self.above.currentData() is None),
            (_("February to December"), self.season.currentData() == "calendar"),
            (_("Apertura & Clausura with one round per tournament"), self.ap.isChecked() and self.alegs.value() == 1),
            (_("Two playoff groups of four and a grand final"),
             self.po.currentData() == 8 and self.po_fmt.currentData() == "groups" and self.gf.currentData() is not None),
        )

    def special_qualification_eligibility(self):
        calendar = all(met for _label, met in self.special_qualification_requirements())
        return calendar and Q.modern(self.project.recipe), calendar

    def show_special_requirements(self, widget, requirements):
        missing = [section for _label, met, section in requirements if not met]
        widget.setVisible(bool(missing))
        if missing:
            count = _("Unavailable \u2014 %d of %d requirements met") % (len(requirements) - len(missing), len(requirements))
            checklist = "<br>".join(f"{self.special_status_markup(met)} {html.escape(label)}"
                                    for label, met, _section in requirements)
            locations = _("Change settings in %s.") % ", ".join(dict.fromkeys(missing))
            unlock = _("Meet all the requirements below to unlock this option.")
            widget.setText(f"<b>{html.escape(count)}</b><br>{html.escape(unlock)}<br>"
                           f"{checklist}<br>{html.escape(locations)}")

    def clear_incompatible_qualification(self):
        finals, first_season = self.special_qualification_eligibility()
        if not finals:
            self.porder.setChecked(False)
        if not first_season:
            self.noabroad.setChecked(False)

    def special_qualification_state(self, *_args):
        finals, first_season = self.special_qualification_eligibility()
        preview_finals = finals and self.porder.isChecked()
        skip = self.noabroad.isChecked()
        unavailable = (self.porder.isChecked() and not finals) or (skip and not first_season)
        common = self.special_qualification_requirements()
        format_section = _("League format")
        division_section = _("General") if not self.playable() else _("Promotion & relegation")
        requirements = [(label, met, division_section if index == 0 else format_section)
                        for index, (label, met) in enumerate(common)]
        modern = (_("Modern CONMEBOL competitions"), Q.modern(self.project.recipe),
                  _("Cups") + " \u2192 " + _("Continental"))
        self.show_special_requirements(self.finals_requirements, [*requirements, modern])
        self.show_special_requirements(self.first_season_requirements, requirements)
        self.porder.setEnabled(finals)
        self.noabroad.setEnabled(first_season)
        for widget, visible in ((self.finals_preview, preview_finals),
                                (self.season_preview, first_season), (self.reassignment_note, first_season and skip),
                                (self.incompatible_special, unavailable), (self.clear_special, unavailable)):
            widget.setVisible(visible)
        if first_season:
            self.first_season_status.setText(self.special_status_markup(not skip))
            self.first_season_preview.setText(_("No clubs enter continental cups.") if skip
                                              else _("Normal qualification rules apply."))
        if preview_finals:
            for number, entries in self.finals_priority_preview().items():
                self.priority_groups[number][1].setText("<br>".join(
                    f'<b>{html.escape(_("Position %d") % rank)}</b> &nbsp;{html.escape(role)}'
                    f'<br><span style="color: {theme.SUBTLE}">{html.escape(destination)}</span>'
                    for rank, role, destination in entries) if entries else _("No continental places configured."))
            if not self.priority_artwork_started:
                self.priority_artwork_started = True
                self.refresh_priority_artwork()

    def refresh_priority_artwork(self):
        if not isValid(self):
            return
        game = getattr(self.app, "game", None)
        recipe = self.project.recipe
        world = recipe.get("world")
        directory = world_dir(game, world) if game else ""
        plan = built_plan(game, world, then=self.refresh_priority_artwork) if directory else None
        cids = {cup["number"]: cup.get("cid") for cup in (plan or {}).get("ccups", [])
                if "number" in cup}
        stock = league_artwork.for_game(game)
        for number, (logo, _entries) in self.priority_groups.items():
            custom = (recipe.get("ccup_logos") or {}).get(str(number))
            preview = pixmap(custom, 22) or pixmap(world_logo(directory, cids.get(number)), 22)
            if not preview and number == 3 and stock:
                preview = stock.preview(B.GAME_LIBERTADORES, 22)
                if not preview:
                    stock.request(game, [B.GAME_LIBERTADORES], self, self.refresh_priority_artwork)
            logo.setPixmap(preview or QPixmap())
            logo.setVisible(bool(preview))

    def finals_priority_preview(self):
        # fl26swiss.c:futve_cont_club remaps ranks 1 through 8, independently of the configured destination.
        next_club = _("Next eligible club in the overall standings")
        priorities = (_("National champion"), _("Best eligible club in the overall standings"),
                      _("National runner-up"), next_club, _("Apertura final loser"), _("Clausura final loser"),
                      next_club, next_club)
        groups = {3: {3, fl26world.LIB_F1, fl26world.LIB_F2, fl26world.LIB_F3},
                  9: {9, fl26world.SUD_FIRST}}
        preview = {}
        places = sorted(self.europe.place_rows(), key=lambda row: row[0])
        for number, destinations in groups.items():
            entries = []
            for rank, combo in places:
                destination = combo.currentData()
                if isinstance(destination, tuple):
                    destination = destination[0]
                if rank > 0 and destination in destinations and combo.model().item(combo.currentIndex()).isEnabled():
                    role = priorities[rank - 1] if rank <= len(priorities) else _("Overall standings")
                    entries.append((rank, role, combo.currentText()))
            preview[number] = entries
        return preview

    def refresh_split_groups(self, *_args):
        count = self.group_count.currentData()
        if count:
            clubs, extra = divmod(max(count, self.clubs.value()), count)
            sizes = self.split_group_drafts.get(count, [clubs + (i < extra) for i in range(count)])
            for field, size in zip(self.group_sizes, sizes):
                with QSignalBlocker(field):
                    # Show saved out-of-range values so the user can correct them.
                    field.setRange(min(1, size), max(B.CLUBS_MAX, size))
                    field.setValue(size)
        self.format_state()

    def split_group_edited(self, *_args):
        count = self.group_count.currentData()
        if count:
            self.split_group_drafts[count] = self.split_sizes()
        self.format_state()

    def split_sizes(self):
        count = self.group_count.currentData() or 0
        return [size.value() for size in self.group_sizes[:count]]

    def split_format(self):
        groups = self.split_sizes()
        legs = self.glegs.value()
        if self.glegs_list and len(self.glegs_list) == len(groups) and max(self.glegs_list) == legs:
            legs = list(self.glegs_list)
        return {"legs": self.slegs.value(), "groups": groups, "group_legs": legs}

    def split_groups_valid(self, groups):
        return len(groups) in (2, 3) and min(groups) >= 1 and sum(groups) == self.clubs.value()

    def split_problem(self, spec):
        groups = spec["groups"]
        if not groups:
            return _("Choose two or three groups.")
        if min(groups) < 1:
            return _("Each group needs at least one club.")
        if not self.split_groups_valid(groups):
            return _("All clubs must be assigned before saving.")
        rounds = spec["legs"] * B.rounds_of(self.clubs.value()) + B.group_rounds(spec)
        if rounds > B.SPLIT_MAX_ROUNDS:
            return _("The split needs %d matchdays. This format supports at most %d.") % (rounds, B.SPLIT_MAX_ROUNDS)
        if isinstance(spec["group_legs"], list) and not self.fl27:
            return _("Different meetings per split group require FL 2027.")
        return ""

    def update_split_feedback(self, spec):
        assigned = sum(spec["groups"])
        clubs = self.clubs.value()
        lines = [_("%(assigned)d of %(clubs)d clubs assigned") % dict(assigned=assigned, clubs=clubs)]
        difference = clubs - assigned
        if difference > 0:
            remaining = _("One club remaining") if difference == 1 else _("%d clubs remaining") % difference
            lines[0] += "  /  " + remaining
        elif difference < 0:
            excess = _("One excess club") if difference == -1 else _("%d excess clubs") % -difference
            lines[0] += "  /  " + excess
        problem = self.split_problem(spec)
        if problem:
            lines.append(problem)
        self.split_feedback.setText("\n".join(lines))
        self.split_feedback.setStyleSheet("color: %s" % theme.WARN if problem else "")

    def format_state(self, *_args):
        form = self.forms[self.FORMAT]
        loose = self.is_others()
        split = self.playable() and self.split.isChecked()
        apertura = self.playable() and self.ap.isChecked()
        self.split.setEnabled(self.playable())
        self.ap.setEnabled(self.playable())
        spec = self.split_format() if split else None
        for i, size in enumerate(self.group_sizes):
            self.split_fields.layout().setRowVisible(size, split and i < len(spec["groups"]))
        for widget in (self.format_heading, self.rr, self.split, self.ap, self.format_description, self.season_heading):
            form.setRowVisible(widget, not loose)
        form.setRowVisible(self.regular_panel, not loose and not apertura)
        self.regular_fields.layout().setRowVisible(self.legs, not split)
        self.regular_fields.layout().setRowVisible(self.slegs, split)
        form.setRowVisible(self.split_panel, split)
        form.setRowVisible(self.format_warning, split or apertura)
        self.season_fields.setVisible(self.playable())
        for panel in (self.ap_regular_panel, self.ap_playoff_panel, self.ap_grand_panel):
            form.setRowVisible(panel, apertura)
        self.playoff_state()
        self.apertura_calendar_state()
        selected = self.ap if apertura else self.split if split else self.rr
        self.format_description.setText(self.format_descriptions[selected])
        n = self.clubs.value()
        if loose:
            lines = [_("This group has no league fixtures.")]
        elif split:
            self.update_split_feedback(spec)
            lines = []
            groups = spec["groups"]
            if self.split_groups_valid(groups):
                regular = spec["legs"] * (n - 1)
                regular_days = spec["legs"] * B.rounds_of(n)
                additional = [(g - 1) * legs for g, legs in zip(groups, B.group_legs_of(spec))]
                split_days = B.group_rounds(spec)
                lines = [
                    _("Regular season: %(matches)d matches per club, %(days)d matchdays") % {
                        "matches": regular, "days": regular_days},
                    _("Split stage: %(matches)s extra matches per club, up to %(days)d matchdays") % {
                        "matches": " / ".join(map(str, additional)), "days": split_days},
                    _("Total: %(matches)s matches per club, %(days)d matchdays") % {
                        "matches": " / ".join(str(regular + matches) for matches in additional),
                        "days": regular_days + split_days},
                ]
        elif apertura:
            legs = self.alegs.value()
            matches, days = legs * (n - 1), legs * B.rounds_of(n)
            lines = [
                _("Each tournament: %(matches)d matches per club, %(days)d matchdays") % {
                    "matches": matches, "days": days},
                _("Total: %(matches)s matches per club, %(days)d matchdays") % {
                    "matches": str(2 * matches), "days": 2 * days},
            ]
            if self.po.currentData():
                lines.append(_("Play-offs add matches for clubs that qualify."))
        else:
            legs = self.legs.value()
            lines = [_("%(matches)d matches per club, %(days)d matchdays") % {
                "matches": legs * (n - 1), "days": legs * B.rounds_of(n)}]
        self.format_note.setText("\n".join(lines))
        form.setRowVisible(self.season_heading, not loose and bool(lines))
        form.setRowVisible(self.format_note, bool(lines))
        self.update_header()
        self.qualification_options()

    @staticmethod
    def pyramid_note(text="", warning=False):
        label = hint(text)
        label.setTextFormat(Qt.PlainText)
        label.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        if warning:
            label.setStyleSheet("color: %s;" % theme.WARN)
        return label

    @staticmethod
    def pyramid_field(title, control):
        caption = QLabel(_(title))
        caption.setWordWrap(True)
        caption.setBuddy(control)
        control.setAccessibleName(_(title))
        field = row(caption, control, stretch=False)
        if isinstance(control, QLineEdit):
            field.layout().setStretch(1, 2)
        else:
            field.layout().addStretch(1)
            field.layout().setAlignment(control, Qt.AlignLeft | Qt.AlignVCenter)
        return field

    def fixed_relegation(self):
        return self.relegate.value() if self.relegation_mode.currentData() else None

    def pyramid_state(self, *_args):
        playable = self.playable()
        above = self.above.currentData()
        lower = playable and above is not None
        mode = self.promo_kind.currentData() if lower else ""
        exchange = self.exchange.value()
        fixed = self.fixed_relegation()
        playoff = None
        if mode == "places":
            playoff = {"places": [self.promo_from.value(), self.promo_to.value()],
                       "with": [name.strip() for name in self.promo_with.text().split(",") if name.strip()]}
        elif mode == "tie":
            playoff = {"tie": True}
        draft = dict(self.league, name=self.name.text().strip() or _("League"), above=above,
                     clubs=self.clubs.value(), exchange=exchange, relegate=fixed, playoff=playoff,
                     split=self.split.isChecked(), apertura=self.ap.isChecked(),
                     season=self.season.currentData(), cup_join=self.cup_join.isChecked())
        self.pyramid_link.setVisible(playable)
        self.promotion_controls.setVisible(lower)
        for widget in (self.playoff_heading, self.playoff_mode_field, self.playoff_note):
            widget.setVisible(lower)
        self.promo_positions.setVisible(mode == "places")
        self.promo_groups.setVisible(mode == "places")
        self.above.setToolTip(self.above.currentText())
        self.promo_kind.setToolTip(self.promo_kind.currentText())
        preview = DivisionExchange(self.project, self.orig, draft, self.fl27) if playable else None
        self.division_exchange = preview
        groups = preview.groups_below(preview.current) if preview else []
        self.relegation_controls.setVisible(playable and (bool(groups) or fixed is not None or bool(self.league.get("relegate"))))
        self.relegate.setVisible(fixed is not None)
        note = (
            _("Set how many clubs this league sends down in a parallel exchange. Total relegations must match total promotions.")
            if fixed is not None else
            _("Follow the linked groups' promotion counts. The planner may share remaining places evenly to balance fixed counts."))
        if len(groups) == 1:
            note += " " + _("With a single league-to-league link, the lower league's promotion count sets the exchange in both modes.")
        self.relegation_note.setText(note)
        direct = exchange - int(bool(mode) and exchange > 0)
        self.exchange_note.setText(self.promotion_counts(direct, exchange - direct))
        self.refresh_division_overview(preview, fixed)
        warning = preview.promotion_warning(self.fl27) if preview else ""
        tie_position = None
        if mode == "tie" and preview.up is not None:
            upper = preview.rows[preview.up]
            relegated = preview.effective_down(preview.up)
            if relegated and relegated < upper["clubs"] and not upper.get("split"):
                tie_position = upper["clubs"] - relegated + 1
        self.show_playoff_preview(mode, exchange, warning, tie_position)
        self.update_configuration()

    @staticmethod
    def promotion_counts(direct, conditional):
        return (_("%(direct)d direct + %(playoff)d play-off") % {"direct": direct, "playoff": conditional}
                if conditional else _("Direct promotion places: %d") % direct)

    @staticmethod
    def exchange_colour(text, colour):
        return f'<span style="color:{colour}">{html.escape(text)}</span>'

    def diagram_promotion(self, direct, conditional):
        parts = []
        if direct or not conditional:
            parts.append(self.exchange_colour(_("%d direct") % direct, theme.GOOD))
        if conditional:
            parts.append(self.exchange_colour(_("%d via play-off") % conditional, theme.ACCENT))
        return "↑ " + " + ".join(parts)

    def diagram_relegation(self, count):
        if count is None:
            return html.escape(_("Exchange unavailable"))
        return self.exchange_colour("↓ " + _("Effective relegation: %d") % count, theme.DANGER)

    def refresh_division_overview(self, preview, fixed):
        self.division_overview.setVisible(preview is not None)
        if preview is None:
            self.pyramid_warning.setText(_("Only playable domestic leagues participate in the league pyramid."))
            self.pyramid_warning.show()
            return
        own = preview.current
        upper, current, lower = [], [], []
        warnings = []
        groups = preview.groups_below(own)
        if preview.unresolved:
            warnings.append(_("The upper division link could not be resolved."))
        peers = preview.groups_below(preview.up) if preview.up is not None else []
        peers = [rid for rid in peers if rid != own]
        if preview.up is not None:
            parents = dict.fromkeys([preview.up, *(preview.rows[rid]["above"] for rid in peers)])
            for rid in parents:
                down = preview.effective_down(rid)
                upper.append((rid, _("Upper division"), self.diagram_relegation(down)))
                if down is None and not warnings:
                    warnings.append(_("The upper exchange cannot be resolved. Check group formats, seasons and the balance of promotion and relegation places."))
        own_notes = []
        if preview.up is not None:
            own_notes.append(self.diagram_promotion(*preview.places(own)))
        if groups or fixed is not None:
            own_notes.append(self.diagram_relegation(preview.down))
        current.append((own, _("This league"), "<br>".join(own_notes)))
        for rid in peers:
            details = self.diagram_promotion(*preview.places(rid))
            above = preview.rows[rid]["above"]
            if above != preview.up:
                details += "<br>" + html.escape(_("Linked to %s") % preview.rows[above]["name"])
            current.append((rid, _("Parallel group"), details))
        for rid in groups:
            details = self.diagram_promotion(*preview.places(rid))
            above = preview.rows[rid]["above"]
            if above != own:
                details += "<br>" + html.escape(_("Linked to %s") % preview.rows[above]["name"])
            source = preview.data[rid]
            if source.get("zone_clubs") or source.get("zone_border"):
                details += "<br>" + html.escape(_("Regional assignments configured"))
            lower.append((rid, _("Lower division"), details))
        if preview.down is None and groups:
            configured = sum(preview.rows[rid]["exchange"] for rid in groups)
            if fixed is not None and fixed != configured and all(preview.rows[rid]["above"] == own for rid in groups):
                warnings.append(_("Fixed relegation is %(fixed)d, but the linked groups send %(promotion)d clubs up. These totals must match.") %
                                {"fixed": fixed, "promotion": configured})
            else:
                warnings.append(_("The lower exchange cannot be resolved. Check group formats, seasons and the balance of promotion and relegation places."))
        if fixed is not None and preview.down is not None and fixed != preview.down:
            warnings.append(_("Fixed: %(fixed)d. Effective: %(effective)d. A fixed count only applies to a parallel exchange.") %
                            {"fixed": fixed, "effective": preview.down})
        self.pyramid_warning.setText("\n".join(warnings))
        self.pyramid_warning.setVisible(bool(warnings))

        tiers = [tier for tier in (upper, current, lower) if tier]
        structure = tuple(tuple(rid for rid, _role, _details in tier) for tier in tiers)
        if structure != self.pyramid_structure:
            self.pyramid_structure = structure
            layout = self.division_overview.layout()
            while layout.count():
                widget = layout.takeAt(0).widget()
                widget.hide()
                widget.deleteLater()
            self.pyramid_rows.clear()
            self.pyramid_totals = {}
            previous_band = None
            for ids in structure:
                cards = []
                for rid in ids:
                    frame = QFrame()
                    frame.setObjectName("divisionNode")
                    frame.setStyleSheet("QFrame#divisionNode { background: %s; border-left: 2px solid %s; }"
                                        % (theme.PANEL2, theme.ACCENT if rid == own else theme.LINE2))
                    cells = QHBoxLayout(frame)
                    cells.setContentsMargins(6, 4, 5, 4)
                    cells.setSpacing(5)
                    logo = QLabel()
                    logo.setFixedSize(24, 24)
                    logo.setAlignment(Qt.AlignCenter)
                    logo.hide()
                    name = self.pyramid_note()
                    details = self.pyramid_note()
                    details.setTextFormat(Qt.RichText)
                    if rid == own:
                        name.setStyleSheet("color: %s; font-weight: bold;" % theme.ACCENT)
                    identity = QVBoxLayout()
                    identity.setSpacing(2)
                    identity.addWidget(name)
                    identity.addWidget(details)
                    cells.addWidget(logo, 0, Qt.AlignTop)
                    cells.addLayout(identity, 1)
                    cards.append(frame)
                    self.pyramid_rows[rid] = logo, name, details
                band = DivisionBand(cards)
                if previous_band is not None:
                    total = self.pyramid_note()
                    total.setTextFormat(Qt.RichText)
                    self.pyramid_totals[ids] = total
                    layout.addWidget(total)
                    layout.addWidget(DivisionConnector(previous_band, band))
                layout.addWidget(band)
                previous_band = band
            self.pyramid_regions = self.pyramid_note(_("The groups exchange clubs together. Where regional assignments are configured, they guide which groups receive relegated clubs."))
            layout.addWidget(self.pyramid_regions)
            self.pyramid_art_key = None

        for tier in tiers:
            ids = tuple(rid for rid, _role, _details in tier)
            total = self.pyramid_totals.get(ids)
            if total is not None:
                counts = [preview.places(rid) for rid in ids]
                direct, conditional = map(sum, zip(*counts))
                total.setText(html.escape(_("Combined: %s")) % self.diagram_promotion(direct, conditional))
                total.setVisible(len(ids) > 1)
            for rid, role, details in tier:
                _logo, caption, text = self.pyramid_rows[rid]
                league = preview.rows[rid]
                indicator = "D%d" % league["tier"] if league["tier"] else _("Unresolved division")
                selected = " ·\u00a0" + role.replace(" ", "\u00a0") if rid == own else ""
                caption.setText(" · ".join((indicator, league["name"])) + selected)
                caption.setAccessibleName(" · ".join((indicator, league["name"], role)))
                text.setText(details)
                text.setVisible(bool(details))
        self.pyramid_regions.setVisible(len(groups) > 1 or len(peers) > 0)
        key = tuple((rid, preview.rows[rid].get("cid"), preview.data.get(rid, {}).get("logo"))
                    for rid in self.pyramid_rows)
        if key != self.pyramid_art_key:
            self.pyramid_art_key = key
            self.refresh_pyramid_artwork()

    def refresh_pyramid_artwork(self, *_args):
        if not isValid(self) or self.stack.currentIndex() != self.PYRAMID or self.division_exchange is None:
            return
        preview = self.division_exchange
        game = getattr(self.app, "game", None)
        recipe = self.project.recipe
        world = recipe.get("world")
        directory = world_dir(game, world) if game else ""
        plan = built_plan(game, world, then=self.refresh_pyramid_artwork) if directory else None
        if plan is not self.pyramid_art_plan:
            self.pyramid_art_plan, self.pyramid_art_index = plan, built_league_index(plan)
        stock = league_artwork.for_game(game)
        game_edits = (recipe.get("edits") or {}).get("leagues") or {}
        missing = []
        for rid, (label, _caption, _details) in self.pyramid_rows.items():
            if rid not in preview.rows:
                continue
            league = preview.rows[rid]
            if rid == preview.current:
                source = dict(self.league, logo=self.logo.path)
                pm = league_logo_preview(source, 22, directory, self.pyramid_art_index)
                if not pm and self.logo.kept and self.logo.path == self.logo.was:
                    pm = pixmap(self.logo.kept, 22)
            elif rid in preview.shipped:
                cid = league["cid"]
                edit_rid = self.project.split_of.get(rid, rid)
                pm = (pixmap(game_edits.get(str(edit_rid), {}).get("logo"), 22) or
                      pixmap(world_logo(directory, cid), 22))
                if not pm and stock and cid is not None:
                    pm = stock.preview(cid, 22)
                    if not pm:
                        missing.append(cid)
            else:
                pm = league_logo_preview(preview.data[rid], 22, directory, self.pyramid_art_index)
            label.setPixmap(pm or QPixmap())
            label.setVisible(bool(pm))
        if missing:
            stock.request(game, missing, self, self.refresh_pyramid_artwork)

    def show_playoff_preview(self, mode, exchange, warning, tie_position):
        notes = {
            "": _("The standings decide all promotion places."),
            "places": _("Clubs in the selected positions play a knockout for the last promotion place. Additional groups can enter clubs from the same positions."),
            "tie": _("Two clubs play for the upper-division place: the club in this league's last promotion position and the first club due to go down. The winner plays in the upper division."),
        }
        self.playoff_note.setText(notes[mode])
        self.playoff_warning.setText(warning)
        self.playoff_warning.setVisible(bool(warning))
        first = self.promo_from.value() if mode == "places" else exchange
        last = self.promo_to.value() if mode == "places" else exchange
        valid = bool(mode) and 1 <= first <= exchange <= last <= self.clubs.value() and exchange < self.clubs.value()
        self.playoff_preview.setVisible(valid)
        if not valid:
            return
        spans = []
        for pos in range(1, last + 1):
            status = (pos < exchange, first <= pos <= last)
            if spans and spans[-1][2] == status:
                spans[-1][1] = pos
            else:
                spans.append([pos, pos, status])
        if (spans, tie_position) == self.playoff_spans:
            return
        self.playoff_spans = spans, tie_position
        outcomes = {(True, False): _("Direct promotion"), (False, True): _("Play-off"),
                    (True, True): _("Direct promotion and play-off eligibility"),
                    (False, False): _("Outside the play-off range")}
        layout = self.playoff_preview.layout()
        while layout.count():
            widget = layout.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        lines = [(_("Position"), _("Outcome"), (False, False))]
        lines.extend((str(a) if a == b else "%d–%d" % (a, b), outcomes[status], status)
                     for a, b, status in spans)
        if tie_position is not None:
            lines.append((str(tie_position), _("Upper division opponent"), (False, True)))
        for i, (position, outcome, (direct, conditional)) in enumerate(lines):
            rank, result = self.pyramid_note(position), self.pyramid_note(outcome)
            rank.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
            line = row(rank, result, stretch=False)
            line.setObjectName("playoffOutcome")
            line.layout().setContentsMargins(5, 3, 5, 3)
            line.layout().setStretch(0, 1)
            line.layout().setStretch(1, 4)
            if i % 2 == 0:
                line.setStyleSheet("QWidget#playoffOutcome { background: %s; }" % theme.PANEL2)
            if direct or conditional:
                result.setStyleSheet("color: %s;" % (theme.ACCENT if conditional else theme.GOOD))
            layout.addWidget(line)

    def add_cup_form(self, column):
        form = QFormLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        form.setHorizontalSpacing(12)
        form.setVerticalSpacing(8)
        column.addLayout(form)
        self.cup_forms.append(form)
        return form

    def cup_form(self, widget):
        return next(form for form in self.cup_forms if form.getWidgetPosition(widget)[0] >= 0)

    def cup_state(self, *_args):
        top = self.playable() and self.above.currentData() is None
        joins = self.playable() and self.joins_cup()
        third = self.playable() and self.fl27 and not top
        self.cup.setEnabled(top)
        self.supercup.setEnabled(top and self.cup.isChecked())
        self.lcup.setEnabled(top)
        self.cup_join.setEnabled(joins)
        self.trophy.setEnabled(third)
        for widgets, visible in (
            ((self.national_heading,), self.playable()),
            ((self.national_admin,), self.playable() and not top),
            ((self.cup, self.national_note, self.supercup_heading, self.supercup, self.supercup_note,
              self.lcup_heading, self.lcup, self.lcup_note), top),
            ((self.supercup_dependency,), top and not self.cup.isChecked()),
            ((self.trophy_heading, self.trophy, self.trophy_note), third),
            ((self.fl27_note,), self.playable() and not self.fl27),
            ((self.cups_note,), not self.playable()),
        ):
            for widget in widgets:
                self.cup_form(widget).setRowVisible(widget, visible)
        for button, field in ((self.cup, self.cup_name), (self.supercup, self.supercup_name),
                              (self.lcup, self.lcup_name), (self.trophy, self.trophy_name)):
            self.cup_form(field).setRowVisible(field, button.isEnabled() and button.isChecked())
        self.cup_join.setVisible(joins)
        self.lcup_days.setVisible(top and self.fl27 and self.lcup.isChecked())
        self.trophy_days.setVisible(third and self.trophy.isChecked())
        self.apertura_calendar_state()
        self.appearance_state()
        self.qualification_options()

    def refresh_identity_logo(self):
        self.identity_logo.kept = self.logo.kept
        self.identity_logo.asset_active = self.logo.asset_active
        self.identity_logo.setEnabled(self.logo.isEnabled())
        self.identity_logo.show_it(notify=False)

    def appearance_state(self, *_args):
        top = self.cup.isEnabled()
        lower = self.playable() and self.above.currentData() is not None
        tournaments = self.playable() and self.ap.isChecked()
        availability = (
            (self.logo, not self.is_others(), False),
            (self.cup_logo, top and self.cup.isChecked(), top),
            (self.supercup_logo, self.supercup.isEnabled() and self.supercup.isChecked(), top),
            (self.lcup_logo, top and self.lcup.isChecked(), top),
            (self.trophy_logo, self.trophy.isEnabled() and self.trophy.isChecked(), self.trophy.isEnabled()),
            (self.po_logo, (tournaments and bool(self.po.currentData())) or
                           (lower and bool(self.promo_kind.currentData())), lower or tournaments),
        )
        for w in (self.cer, *self.cine.values()):
            w.setEnabled(not self.is_others())
        for field, active, contextual in availability:
            field.setEnabled(not self.is_others())
            field.view.setEnabled(active)
            if field.asset_active != active:
                field.asset_active = active
                field.show_it(notify=False)
                if field is self.logo:
                    self.refresh_identity_logo()
            duplicate = self.competition_logos.get(field)
            if duplicate is not None:
                duplicate.view.setEnabled(active)
                if duplicate.asset_active != active:
                    duplicate.asset_active = active
                    duplicate.show_it(notify=False)
                if field is self.po_logo:
                    promotion = lower and self.promo_kind.currentData()
                    key = ("Relegation play-off logo" if promotion == "tie" else "Promotion play-off logo"
                           if promotion else "Tournament play-off logo")
                    self.promotion_logo_title.setText(_(key))
                    duplicate.setAccessibleName(_(key))
                    note = ("Appears on the play-off competition. Build uses the league logo if available, or generates one."
                            if promotion else "Appears on the tournament play-offs. Build generates a logo if none is supplied.")
                    self.promotion_logo_note.setText(_(note))
                    self.promotion_logo_panel.setVisible(bool(active))
                    self.playoff_controls.setVisible(lower or bool(active))
                else:
                    self.competition_logo_forms[duplicate].setRowVisible(duplicate, contextual)
        self.update_configuration()

    def formation_state(self, *_args):
        self.update_configuration()

    def season_changed(self, *_args):
        if self.playable() and self.above.currentData() is None:
            self.own_season = self.season.currentData()
        self.apertura_calendar_state()
        self.pyramid_state()

    def season_follows(self):
        up = self.above.currentData()
        self.season.setEnabled(self.playable() and up is None)
        reason = ""
        if self.is_others():
            reason = _("Groups without a league have no season calendar.")
        elif self.is_exhibition():
            reason = _("Exhibition leagues do not play a season.")
        elif up is not None:
            reason = _("Lower divisions follow the calendar of the league above.")
        self.season.setToolTip(reason)
        self.calendar_note.setText(reason)
        self.calendar_note.setVisible(bool(reason))
        value = self.own_season if up is None else "calendar" if self.follows_calendar(up, set()) else "august"
        with QSignalBlocker(self.season):
            self.season.setCurrentIndex(max(0, self.season.findData(value)))

    def follows_calendar(self, up, seen):
        if isinstance(up, str) and up.isdigit():
            up = int(up)
        if isinstance(up, int):
            return up in getattr(self.project, "calendar_parents", set()) and up not in B.august_leagues(self.project.recipe)
        x = next((x for x in self.project.recipe["leagues"] if x["name"] == up), None)
        if x is None or up in seen:
            return False
        seen.add(up)
        if x.get("above") in (None, ""):
            return str(x.get("season") or "") == "calendar"
        return self.follows_calendar(x["above"], seen)

    def country_name(self):
        return B.country_of(self.country.currentText(), self.project.countries)

    def name_length_state(self, *_args):
        n = len(self.name.text().strip())
        long = n > B.LONGEST_NAME
        self.name_length.setText((_("%d characters: Kick Off shows at most %d, a longer name is blank there")
                                  if long else _("%d of %d characters")) % (n, B.LONGEST_NAME))
        self.name_length.setProperty("state", "err" if long else "")
        self.name_length.style().unpolish(self.name_length)
        self.name_length.style().polish(self.name_length)
        self.forms[self.GENERAL].setRowVisible(self.name_length, not self.is_others())
        self.update_header()

    def invalid(self, section, text, field=None):
        self.navigation.setCurrentRow(section)
        self.validation_message.setText(text)
        self.validation_message.show()
        if field is not None:
            field.setFocus()
            self.stack.currentWidget().ensureWidgetVisible(field)

    def format_panel(self, *widgets):
        panel = self.special_panel(*widgets)
        # Let the panel grow to its width-dependent height, but pack its contents at the top.
        panel.layout().setAlignment(Qt.AlignTop)
        return panel

    def format_fields(self, *rows):
        fields = QWidget()
        form = QFormLayout(fields)
        form.setContentsMargins(0, 0, 0, 0)
        form.setSpacing(4)
        form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        for title, field in rows:
            if title is None:
                form.addRow(field)
            else:
                label = self.apertura_help(title)
                label.setBuddy(field)
                form.addRow(label, field)
        return fields

    @staticmethod
    def format_logo(path, title):
        field = PictureField(path, 40, "No custom logo. Build generates one.", asset_sources=True)
        field.setAccessibleName(title)
        field.note.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        return field

    @staticmethod
    def apertura_help(text):
        label = hint(text)
        label.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Minimum)
        return label

    def calendar_configuration(self):
        return (self.clubs.value(), len(B.CALENDAR_CUP_DATE_DAYS) if self.cup.isChecked() else 0,
                B.GRAND_FINAL_LEGS.get(self.gf.currentData(), 0), self.cup.isChecked() and self.supercup.isChecked())

    def suggest_calendar_dates(self):
        name = self.name.text().strip()
        modern = B.modern_busy(self.project.recipe) if Q.modern(self.project.recipe) else ()
        configuration = self.calendar_configuration()
        try:
            return B.cal_layout(name, *configuration, modern, self.calendar_days_value())
        except B.BuildError:
            try:
                return B.cal_layout(name, *configuration, modern)
            except B.BuildError:
                return {}

    def apertura_calendar_state(self, *_args):
        calendar = self.season.currentData() == "calendar"
        apertura = self.playable() and self.ap.isChecked()
        applicable = apertura and calendar and self.above.currentData() is None
        supported = (applicable and self.alegs.value() == 1 and self.po.currentData() == 8
                     and self.po_fmt.currentData() == "groups" and self.gf.currentData() is not None
                     and not self.lcup.isChecked())
        phases = B.calendar_phase_counts(*self.calendar_configuration()) if supported else {}
        reason = ""
        if not supported:
            reason = (_("Disable League Cup to use custom dates on the February to December calendar.")
                      if applicable and self.lcup.isChecked() else
                      _("Custom dates require a February to December Apertura & Clausura league with two play-off groups of four, a grand final and one meeting per opponent."))
        self.calendar_editor.set_phases(phases, reason)
        self.forms[self.FORMAT].setRowVisible(self.caldays_row,
                                             applicable or bool(self.calendar_editor.saved_overrides()))
        top = self.playable() and self.above.currentData() is None
        for editor, enabled, cup_note in (
            (self.cup_calendar, self.cup.isChecked(),
             _("Enable the national cup to set its dates.")),
            (self.supercup_calendar, self.cup.isChecked() and self.supercup.isChecked(),
             _("Enable both the national cup and super cup to set super cup dates.")),
        ):
            editor.set_phases(phases, reason if enabled else cup_note)
            editor.setVisible(top or bool(editor.saved_overrides()))
        self.ap_regular_note.setText(
            _("February to December requires one meeting per opponent, two play-off groups of four and a grand final.")
            if calendar else _("FL26 supports one meeting per opponent in each tournament.") if not self.fl27 else "")
        self.ap_regular_note.setVisible(calendar or not self.fl27)

    def playoff_state(self):
        """Show the controls for the selected play-off and final formats."""
        active = bool(self.po.currentData())
        eight = self.po.currentData() == B.PLAYOFF_SIZES[0]
        groups = eight and self.po_fmt.currentData() == "groups"
        self.po_fmt.setEnabled(eight)
        self.ap_playoff_format.setVisible(eight)
        self.ap_playoff_note.setText(
            _("The two group winners meet in a separate tournament final.") if groups else
            _("Clubs advance by winning knockout ties.") if active else
            _("Each tournament ends after its regular matches."))
        for panel in self.ap_tournament_panels:
            self.forms[self.FORMAT].setRowVisible(panel, self.playable() and self.ap.isChecked() and active)
        for panel in self.ap_tournament_finals:
            panel.setVisible(groups)
        for field in (self.po_names["final_apertura"], self.po_names["final_clausura"], self.fa_logo, self.fc_logo, self.gf):
            field.setEnabled(groups)
        for field in (self.po_names["playoff_apertura"], self.po_names["playoff_clausura"]):
            field.setEnabled(active)
        has_grand_final = groups and self.gf.currentData() is not None
        self.ap_grand_requirement.setVisible(not groups)
        self.ap_grand_fields.setVisible(has_grand_final)
        self.po_names["grand_final"].setEnabled(has_grand_final)
        self.gf_logo.setEnabled(has_grand_final)

    def validate_cup_dates(self, days, title):
        B.cup_days(days, self.name.text().strip(), title, self.season.currentData() == "calendar")

    def calendar_days_value(self):
        return {key: days for editor in self.calendar_editors for key, days in editor.value().items()}

    def cine_value(self):
        """the recipe's "cinematics": each final's folder chosen (typed, or the game's: left out)"""
        out = {}
        for k, c in self.cine.items():
            i = c.findText(c.currentText())
            v = (c.itemData(i) if i >= 0 else c.currentText()) or ""
            if v.strip():
                out[k] = v.strip()
        return out

    def apertura_value(self):
        """the recipe's "apertura": the playoff, its format, names and the finals' logos; the
        playoffs' own logos of a recipe written by hand (the dialog has one for both) kept"""
        po = self.po.currentData()
        out = {"playoff": po}
        if po == B.PLAYOFF_SIZES[0] and self.po_fmt.currentData() == "groups":
            out["playoff_format"] = "groups"
            if self.gf.currentData():
                out["grand_final"] = self.gf.currentData()
        names = {k: e.text().strip() for k, e in self.po_names.items() if e.text().strip()}
        if names:
            out["names"] = names
        logos = {k: v for k, v in (self.ap_keep.get("logos") or {}).items() if k.startswith("playoff_")}
        for k, f in (("final_apertura", self.fa_logo), ("final_clausura", self.fc_logo), ("grand_final", self.gf_logo)):
            if f.path:
                logos[k] = f.path
        if logos:
            out["logos"] = logos
        return out

    def ok(self, next_league=None):
        self.validation_message.hide()
        L = dict(self.league)
        L["name"] = self.name.text().strip()
        L["country"] = self.country_name()
        L["clubs"] = self.clubs.value()
        if not L["name"] or not L["country"]:
            self.invalid(self.GENERAL, _("A league needs a name and a country."), self.name if not L["name"] else self.country)
            return
        if L["country"] not in self.project.countries:
            self.invalid(self.GENERAL, _("Pick the country from the list."), self.country)
            return
        if any(x is not self.orig and x["name"].lower() == L["name"].lower() for x in self.project.recipe["leagues"]):
            self.invalid(self.GENERAL, _("There is already a league called %s.") % L["name"], self.name)
            return
        above = self.above.currentData() if self.playable() else None
        if above is not None and self.division() is None:
            self.invalid(self.PYRAMID, _("Choose a valid league above this division."), self.above)
            return
        old_ap = L.pop("apertura", None)
        if self.playable() and self.ap.isChecked():
            L.pop("split", None)
            spec = dict(old_ap) if isinstance(old_ap, dict) else {}
            for k in ("playoff_format", "grand_final", "names", "logos"):    # #155: the dialog's now
                spec.pop(k, None)
            spec.update(self.apertura_value())
            legs = self.alegs.value()
            if legs != 1 or "legs" in spec:
                spec["legs"] = legs
            rounds = 2 * legs * B.rounds_of(L["clubs"])
            if rounds > B.SPLIT_MAX_ROUNDS or legs > 1 and not self.fl27:
                self.invalid(self.FORMAT, _("Apertura & Clausura needs at most %d matchdays; FL26 supports one meeting per opponent in each tournament.")
                             % B.SPLIT_MAX_ROUNDS, self.alegs)
                return
            L["apertura"] = spec
            L["legs"] = self.legs.value()
        elif self.playable() and self.split.isChecked():
            split = self.split_format()
            if self.split_problem(split):
                self.navigation.setCurrentRow(self.FORMAT)
                self.update_split_feedback(split)
                self.stack.currentWidget().ensureWidgetVisible(self.split_feedback)
                return
            L["split"] = dict(L.get("split") or {}, **split)
            L["legs"] = self.slegs.value()
        else:
            L.pop("split", None)
            L["legs"] = self.legs.value()
        if not self.is_others() and not L.get("split") and not L.get("apertura") and L["legs"] > B.max_legs(L["clubs"], B.clubs_min(L)):
            # #7 (06.11.): the round list holds 54 rounds the game was seen to play (B.ROUNDS_MAX)
            self.invalid(self.FORMAT, _("%d clubs meet %d times at most: a league plays %d rounds at most.")
                  % (L["clubs"], B.max_legs(L["clubs"], B.clubs_min(L)), B.ROUNDS_MAX))
            return
        L["exchange"] = self.exchange.value()
        same = [x for x in self.project.recipe["leagues"] if x is not self.orig and x.get("above") is not None
                and str(x["above"]) == str(above)]
        if above is not None and not L["exchange"] and not same:
            self.invalid(self.PYRAMID, _("Only a group of a division can send no club up: set Up / down to 1 or more."))
            return
        if above is not None and L["exchange"] >= L["clubs"]:
            self.invalid(self.PYRAMID, _("Promotion must leave at least one club in this division."), self.exchange)
            return
        if self.fixed_relegation():
            L["relegate"] = self.fixed_relegation()
        else:
            L.pop("relegate", None)
        k = self.promo_kind.currentData()
        if k and above is not None:
            if k == "tie":
                if not L["exchange"]:
                    self.invalid(self.PYRAMID, _("A tie play-off needs at least one promotion place."), self.exchange)
                    return
                L["playoff"] = {"tie": True}
            else:
                if self.promo_from.value() > self.promo_to.value():
                    self.invalid(self.PYRAMID, _("Play-off: the first place is after the last."))
                    return
                first, last = self.promo_from.value(), self.promo_to.value()
                if last > L["clubs"] or not first <= L["exchange"] <= last:
                    self.invalid(self.PYRAMID, _("Play-off positions must exist and include the last promotion place."), self.promo_from)
                    return
                w = [x.strip() for x in self.promo_with.text().split(",") if x.strip()]
                if (last - first + 1) * (1 + len(w)) not in B.PROMO_SIZES:
                    self.invalid(self.PYRAMID, _("A play-off needs 2, 4, 8, 16 or 32 clubs."), self.promo_from)
                    return
                L["playoff"] = {"places": [first, last]}
                if w:
                    L["playoff"]["with"] = w
        else:
            L.pop("playoff", None)
        cups = own_cup_values([
            (self.cup.isChecked(), self.cup_name.text(), self.cup_logo.path),
            (self.supercup.isChecked(), self.supercup_name.text(), self.supercup_logo.path),
            (self.lcup.isChecked(), self.lcup_name.text(), self.lcup_logo.path),
        ], top=self.playable() and above is None)
        for key in OWN_CUP_FIELDS:
            L.pop(key, None)
        L.update(cups)
        if self.cer.isChecked():
            L["ceremony"] = True
        else:
            L.pop("ceremony", None)
        cine = self.cine_value()
        if cine:
            L["cinematics"] = cine
        else:
            L.pop("cinematics", None)
        if self.cup_join.isChecked() and self.cup_join.isEnabled():
            L["cup_join"] = True
        else:
            L.pop("cup_join", None)
        if self.fl27:
            if self.trophy.isChecked() and self.trophy.isEnabled():
                L["trophy"] = True
            else:
                L.pop("trophy", None)
        if self.trophy_name.text().strip():
            L["trophy_name"] = self.trophy_name.text().strip()
        else:
            L.pop("trophy_name", None)
        for key, w, on, what in (("league_cup_days", self.lcup_days, L.get("league_cup"), _("League cup")),
                                 ("trophy_days", self.trophy_days, L.get("trophy"), _("Third cup"))):
            if not self.fl27:
                continue
            if on and w.mode.currentData() and w.editing is not None:
                self.invalid(self.CUPS, _("Apply or cancel the date edits before saving."), w)
                return
            try:
                days = w.value() if on else []
                if days:
                    self.validate_cup_dates(days, what)
            except B.BuildError as exc:
                self.invalid(self.CUPS, tr(str(exc)), w)
                return
            if days:
                L[key] = days
            else:
                L.pop(key, None)
        if above is not None and (L.get("split") or L.get("apertura")) and self.follows_calendar(above, set()):
            # a division under a February-December league plays that season (Discord, aaron 07.10.)
            self.invalid(self.FORMAT, _("This division plays February to December with the league above it, and "
                                        "only the top division of such a country can be Apertura/Clausura, and none split."))
            return
        if self.fl27 and L.get("trophy") and self.season.currentData() == "calendar":
            self.invalid(self.CUPS, _("The third cup requires an August to May season."), self.trophy)
            return
        if self.playable() and above is None and self.season.currentData() == "calendar":
            if L.get("split") or L.get("league_cup"):
                self.invalid(self.FORMAT, _("A league playing February to December has no split or league cup yet."))
                return
            ap = L.get("apertura") or {}
            if ap and (ap.get("playoff_format") != "groups" or not ap.get("grand_final")):
                self.invalid(self.FORMAT, _("Apertura and Clausura from February to December: playoffs of two groups of "
                                            "four and a grand final."))
                return
            L["season"] = "calendar"
        else:
            L.pop("season", None)
        for editor in self.calendar_editors:
            if editor.mode.currentData() and editor.editing is not None:
                section = self.FORMAT if editor is self.calendar_editor else self.CUPS
                self.invalid(section, _("Apply or cancel the date edits before saving."), editor)
                return
        cd = self.calendar_days_value()
        if cd and not (L.get("season") == "calendar" and L.get("apertura")):
            error(self, "League", _("Days by hand are for Apertura and Clausura from February to December."))
            return
        if cd:
            L["calendar_days"] = cd
        else:
            L.pop("calendar_days", None)
        if self.porder.isChecked():
            if not (L.get("season") == "calendar" and L.get("apertura")):
                error(self, "League", _("Continental places in the order of the finals are for Apertura and Clausura "
                                        "from February to December."))
                return
            L["places_order"] = "finals"
        elif L.get("places_order") != "table":
            L.pop("places_order", None)
        if self.noabroad.isChecked():
            if not (L.get("season") == "calendar" and L.get("apertura")):
                error(self, "League", _("Nobody abroad in the first season is for Apertura and Clausura from "
                                        "February to December."))
                return
            L["first_season_abroad"] = False
        elif L.get("first_season_abroad") is not True:
            L.pop("first_season_abroad", None)
        if self.formation.value():
            L["formation"] = self.formation.value()
        else:
            L.pop("formation", None)
        if above is None:
            L.pop("above", None)
        elif str(above) != str(L.get("above")):
            L["above"] = above
        if self.zones.ticked():
            L["zones"] = self.zones.ticked()
        else:
            L.pop("zones", None)
        if self.youth.isChecked():
            if self.age_lo.value() > self.age_hi.value():
                error(self, "League", _("Ages: the youngest cannot be older than the oldest."))
                return
            L["age_limit"] = [self.age_lo.value(), self.age_hi.value()]
        else:
            L.pop("age_limit", None)
        for key, f in (("logo", self.logo), ("trophy_logo", self.trophy_logo), ("playoff_logo", self.po_logo)):
            if f.path:
                L[key] = f.path
            else:
                L.pop(key, None)
        if self.flag.path:
            L["flag"] = self.flag.path
        else:
            L.pop("flag", None)
        if L.get("game_clubs"):
            L["game_clubs"] = [e for e in L["game_clubs"] if int(e.get("at", 0)) < L["clubs"]]
            if not L["game_clubs"]:
                L.pop("game_clubs")
        places = self.europe.places()
        if places and (above is not None or not self.playable()):
            self.invalid(self.QUALIFICATION, _("Remove the continental places before saving a league that is no longer a playable top division."))
            return
        initial_country = B.country_of(self.initial_country, self.project.countries)
        if (places and L["country"] != initial_country and self.incompatible_places()
                and not self.keep_legacy_places.isChecked()):
            self.invalid(self.QUALIFICATION, _("Review unavailable destinations. Replace or remove them, or choose to keep them."))
            return
        bad = B.europe_problems(L["clubs"], places, bool(L.get("cup")))
        if bad:
            self.invalid(self.QUALIFICATION, _("Continental places: %s") % "; ".join(tr(b) for b in bad))
            return
        if places:
            old = L.get("europe") or []
            # Keep the original recipe order: it can affect access-list priority.
            L["europe"] = L["europe"] if sorted(pair for row in old if (pair := Q.place_key(row)) is not None) == sorted(map(tuple, places)) else sorted(places)
        else:
            L.pop("europe", None)
        below = [x["name"] for x in self.project.recipe["leagues"]
                 if x is not self.orig and self.orig is not None and x.get("above") == self.orig.get("name")]
        if self.is_others():
            if below:
                self.invalid(self.PYRAMID, _("%s is below this league; clubs in no league have none.") % below[0])
                return
            if L.get("game_clubs"):
                self.invalid(self.GENERAL, _("Clubs in no league are all new clubs: take the clubs of the game "
                                        "out first (Edit club)."))
                return
            for k in ("above", "cup", "supercup", "league_cup", "split", "apertura", "europe", "season",
                      "exhibition", "legs", "exchange", "logo", "cup_name", "supercup_name", "league_cup_name", "cup_logo",
                      "supercup_logo", "league_cup_logo", "playoff_logo", "trophy", "trophy_name", "trophy_logo",
                      "trophy_days", "league_cup_days", "relegate", "zone_clubs", "zone_border", "zones", "club_zones",
                      "age_limit", "parent_clubs", "playoff", "ceremony", "cinematics", "calendar_days",
                      "places_order", "first_season_abroad"):
                L.pop(k, None)
            L["others"] = self.others.currentData()
        elif self.is_exhibition():
            if below:
                self.invalid(self.PYRAMID, _("%s is below this league; an exhibition league has none.") % below[0])
                return
            for k in ("above", "cup", "supercup", "league_cup", "split", "apertura", "europe", "season", "select_team",
                      "trophy", "trophy_days", "league_cup_days", "relegate", "zone_clubs", "zone_border", "zones", "club_zones",
                      "age_limit", "parent_clubs", "playoff", "ceremony", "cinematics", "calendar_days", "places_order",
                      "first_season_abroad"):
                L.pop(k, None)
            L["exhibition"] = True
            L.pop("others", None)
        else:
            L.pop("exhibition", None)
            L.pop("others", None)
        if self.europe.allocation_changed:
            previous = self.league.get("europe_pre") or []
            old_pairs = {Q.place_key(row) for row in self.league.get("europe") or []}
            marks = self.europe.preliminary_marks() + self.europe.legacy_preliminary_marks()
            # Keep unrelated legacy records, but remove a mark when its allocation
            # was removed or moved. Keep the existing CONCACAF destinations.
            marks += [m for m in previous if Q.place_key(m) not in old_pairs]
            cups = {pair[1] for mark in previous + marks if (pair := Q.place_key(mark)) is not None}
            marks = Q.merge_preliminary(previous, marks, cups)
            if marks:
                L["europe_pre"] = marks
            else:
                L.pop("europe_pre", None)
        self.league = self.orig if self.orig is not None and self.editor_values() == self.initial_values else L
        self.next_league = next_league
        self.accept()


    def joins_cup(self):
        """B228: division 3 right under one of the game's leagues, whose cup it can join; in FL 2027
        also a third division of a new country, under a second division of the recipe (#4)"""
        a = self.above.currentData()
        if isinstance(a, int):
            return self.division() == 3
        return self.fl27 and a is not None and self.division() == 3


def stadium_lib(app):
    """Stadium Server's folder (its library of stadiums), else SPFL26's own content\\stadiums
    (common\\stadiums.lua reads the same files), None for neither"""
    try:
        return lbstadiums.library(os.path.dirname(app.game.content_dir))
    except Exception:
        return None


def coach_portrait(project, key):
    """the picture of a club's manager (the recipe's players[key]["coach_portrait"]), '' for none"""
    return (project.players().get(key) or {}).get("coach_portrait") or ""


def set_coach_portrait(project, key, path):
    pl = project.players()
    if path:
        pl.setdefault(key, {})["coach_portrait"] = path
    elif key in pl:
        pl[key].pop("coach_portrait", None)
        if not pl[key]:
            pl.pop(key)


def club_stadium(project, key):
    """a club's home stadium (the recipe's players[key]["stadium"]), {} for none"""
    return dict((project.players().get(key) or {}).get("stadium") or {})


def set_club_stadium(project, key, st):
    pl = project.players()
    if st:
        pl.setdefault(key, {})["stadium"] = st
    elif key in pl:
        pl[key].pop("stadium", None)
        if not pl[key]:
            pl.pop(key)


def club_game_stadium(project, key):
    """a new club's game stadium picked by hand (players[key]["game_stadium"]), 0 for automatic"""
    return int((project.players().get(key) or {}).get("game_stadium") or 0)


def set_club_game_stadium(project, key, sid):
    pl = project.players()
    if sid:
        pl.setdefault(key, {})["game_stadium"] = int(sid)
    elif key in pl:
        pl[key].pop("game_stadium", None)
        if not pl[key]:
            pl.pop(key)


def game_stadium_box(sid):
    """Automatic, then the game's stadiums by name (fictional first, then the real ones)"""
    import lbgamestadiums as G
    box = QComboBox()
    box.addItem(_("Automatic (Build picks one of the game's)"), 0)
    for i in sorted(G.FICTIONAL, key=lambda i: G.FICTIONAL[i][0]):
        box.addItem("%s (%s)" % (G.FICTIONAL[i][0], "{:,}".format(G.FICTIONAL[i][1]).replace(",", ".")), i)
    for i in sorted(G.REAL, key=lambda i: G.REAL[i][0]):
        box.addItem("%s (%s) - %s" % (G.REAL[i][0], "{:,}".format(G.REAL[i][1]).replace(",", "."),
                                      _("a real club's")), i)
    at = box.findData(int(sid or 0))
    box.setCurrentIndex(at if at >= 0 else 0)
    return box


def pack_stadium_of(lib, tid):
    """(name, folder) the stadium pack's map_teams.txt gives team tid now, None when none"""
    if not lib or tid is None:
        return None
    lines, *_r = lbstadiums.read(os.path.join(lib, lbstadiums.FILE))
    for line in lines:
        m = lbstadiums.LINE.match(line)
        if m and not m.group(1) and int(m.group(2)) == int(tid):
            parts = [x.strip() for x in line.split("#")[0].split(",")]
            if len(parts) >= 4:
                return parts[2], parts[3]
    return None


class StadiumPicker(QDialog):
    """every stadium of the stadium pack, by country, with a search: pick one"""

    def __init__(self, parent, lib, current=""):
        super().__init__(parent)
        self.setWindowTitle(_("Choose a home stadium"))
        self.resize(560, 640)
        self.choice = None
        v = QVBoxLayout(self)
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Find a stadium or a country..."))
        self.search.textChanged.connect(self.fill)
        v.addWidget(self.search)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.itemDoubleClicked.connect(lambda it, c: self.take())
        v.addWidget(self.tree, 1)
        self.count = hint("")
        v.addWidget(self.count)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(self.take)
        bb.rejected.connect(self.reject)
        v.addWidget(bb)
        self.items = sorted(S.library(lib, "folder"), key=str.lower)
        self.current = current.replace("/", "\\")
        self.fill()
        self.search.setFocus()

    def fill(self):
        q = self.search.text().strip().lower()
        self.tree.clear()
        groups, n, pick = {}, 0, None
        for rel in self.items:
            country, _s, name = rel.rpartition("\\")
            if q and q not in rel.lower():
                continue
            g = groups.get(country)
            if g is None:
                g = groups[country] = QTreeWidgetItem([country or _("(no country)")])
                g.setFlags(Qt.ItemIsEnabled)
                f = g.font(0)
                f.setBold(True)
                g.setFont(0, f)
                self.tree.addTopLevelItem(g)
            it = QTreeWidgetItem([name])
            it.setData(0, Qt.UserRole, rel)
            g.addChild(it)
            n += 1
            if rel.lower() == self.current.lower():
                pick = it
        if q or len(groups) == 1:
            self.tree.expandAll()
        if pick:
            pick.parent().setExpanded(True)
            self.tree.setCurrentItem(pick)
            self.tree.scrollToItem(pick)
        self.count.setText(_("%d stadiums") % n)

    def take(self):
        it = self.tree.currentItem()
        rel = it.data(0, Qt.UserRole) if it else None
        if not rel:
            return
        self.choice = rel
        self.accept()


class StadiumField(QWidget):
    """Home stadium: picked from the stadium pack's list (Stadium Server); the name the game shows
    can be changed, the slot is read from the stadium's folder"""

    def __init__(self, lib, st, tid=None):
        super().__init__()
        self.lib = lib                     # the stadium-server folder, None when not installed
        self.folder = st.get("folder") or ""
        self.slot_v = st.get("slot") or ""
        self.given = self.folder.strip().strip("\\/")   # the world's own, as the dialog opened
        self.now = pack_stadium_of(lib, tid)
        v = QVBoxLayout(self)
        v.setContentsMargins(0, 0, 0, 0)
        h = QHBoxLayout()
        self.shown = QLabel("")
        self.shown.setWordWrap(True)
        self.shown.setMinimumWidth(260)
        h.addWidget(self.shown, 1)
        self.b_pick = QPushButton(_("Choose stadium..."))
        self.b_pick.setObjectName("primary")
        self.b_pick.clicked.connect(self.pick)
        self.b_clear = QPushButton(_("Game's own"))
        self.b_clear.setToolTip(_("No stadium of ours: the club keeps the stadium it has now"))
        self.b_clear.clicked.connect(self.clear)
        h.addWidget(self.b_pick)
        h.addWidget(self.b_clear)
        v.addLayout(h)
        h2 = QHBoxLayout()
        self.name_lab = QLabel(_("Name in the game"))
        h2.addWidget(self.name_lab)
        self.name = QLineEdit(st.get("name") or "")
        self.name.setPlaceholderText(_("the folder's name"))
        self.name.setMaxLength(60)
        h2.addWidget(self.name, 1)
        v.addLayout(h2)
        if not lib:
            self.b_pick.setEnabled(False)
            self.name.setEnabled(False)
        self.update_shown()

    def update_shown(self):
        if self.folder:
            country, _s, n = self.folder.replace("/", "\\").rpartition("\\")
            text = "<b>%s</b>  <span style='color:%s'>%s</span>" % (n, theme.SUBTLE, country)
            if self.lib and not lbstadiums.find(self.lib, self.folder):
                text += "<br><span style='color:%s'>%s</span>" % (theme.WARN, _(
                    "Not in your stadium pack: the world keeps it, and the club plays at the game's "
                    "stadium until you have it."))
            self.shown.setText(text)
        elif self.now:
            self.shown.setText(_("now: %s (from the stadium pack)") % self.now[0])
        else:
            self.shown.setText("<span style='color:%s'>%s</span>" % (theme.SUBTLE, _("the game's own stadium")))
        self.name.setVisible(bool(self.folder))
        self.name_lab.setVisible(bool(self.folder))
        self.b_clear.setEnabled(bool(self.folder))

    def pick(self):
        d = StadiumPicker(self, self.lib, self.folder or (self.now[1] if self.now else ""))
        if d.exec() and d.choice:
            self.folder = d.choice
            self.slot_v = S.stadium_id(os.path.join(self.lib, d.choice)) or ""
            self.name.setText(d.choice.rpartition("\\")[2])
            self.update_shown()

    def clear(self):
        self.folder, self.slot_v = "", ""
        self.name.setText("")
        self.update_shown()

    def value(self):
        """the recipe's entry, {} for none; raises ValueError with what is wrong"""
        folder = self.folder.strip().strip("\\/")
        if not folder:
            return {}
        st = {"folder": folder, "name": self.name.text().strip() or folder.rpartition("\\")[2],
              "slot": str(self.slot_v).strip()}
        bad = lbstadiums.problem(st)
        if bad:
            raise ValueError(bad)
        # UI test 15.11.2026 (GigaPack beta 2): a club whose stadium from the world is not in this
        # PC's stadium pack could not be saved at all (name, crest, kits ...). Build skips such a
        # stadium and the club plays at the game's one (lbstadiums.find, 0.2.4), so the world's
        # entry is kept as it was; only a stadium picked now must be in the library
        if self.lib and folder != self.given and not lbstadiums.find(self.lib, folder):
            raise ValueError(_("No folder %s in the stadium-server library.") % folder)
        if st["slot"]:
            st["slot"] = "%03d" % int(st["slot"])
        return {k: v for k, v in st.items() if v}


class ShirtColours(QWidget):
    """a shirt's two colours, as the recipe writes them ("plain #body #second #trim", the NewLife
    way): Build lends the shipped kit nearest them and gives the kit these colours, which the
    menus and scoreboards show (JamesNotLike); empty = the kit Build picks by itself"""

    def __init__(self, words):
        super().__init__()
        parts = (words or "").split()
        self.pattern = parts[0] if parts else "plain"
        self.cols = [c for c in parts[1:3] if QColor(c).isValid()]
        self.words, self.first = words or "", list(self.cols)
        h = QHBoxLayout(self)
        h.setContentsMargins(0, 0, 0, 0)
        self.preview = QLabel()
        self.preview.setFixedSize(63, 53)
        self.preview.setToolTip(_("Preview of configured shirt colours"))
        h.addWidget(self.preview)
        self.btn = []
        for i, tip in enumerate((_("shirt"), _("second colour"))):
            b = QPushButton()
            b.setFixedSize(32, 24)
            b.setToolTip(tip)
            b.clicked.connect(lambda _c=False, i=i: self.pick(i))
            h.addWidget(b)
            self.btn.append(b)
        self.clear = QPushButton(_("None"))
        self.clear.clicked.connect(lambda: self.set([]))
        h.addWidget(self.clear)
        h.addStretch(1)
        self.set(self.cols)

    def set(self, cols):
        self.cols = list(cols)
        for i, b in enumerate(self.btn):
            c = self.cols[i] if i < len(self.cols) else None
            b.setStyleSheet("background:%s; border:1px solid #888;" % c if c else "")
            b.setText("" if c else "?")
        self.clear.setEnabled(bool(self.cols))
        self.draw_preview()

    def draw_preview(self):
        picture = QPixmap(self.preview.size())
        picture.fill(Qt.transparent)
        shirt = QPainterPath()
        shirt.moveTo(5, 13)
        for x, y in ((16, 5), (21, 5), (25, 10), (29, 10), (33, 5), (36, 5), (46, 13),
                     (41, 23), (35, 20), (35, 39), (16, 39), (16, 20), (10, 23)):
            shirt.lineTo(x, y)
        shirt.closeSubpath()
        body = QColor(self.cols[0] if self.cols else theme.PANEL2)
        second = QColor(self.cols[1]) if len(self.cols) > 1 else body
        words = self.value().split()
        trim = QColor(words[3]) if len(words) > 3 and QColor(words[3]).isValid() else second
        painter = QPainter(picture)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.scale(self.preview.width() / 51, self.preview.height() / 43)
        painter.fillPath(shirt, body)
        painter.setClipPath(shirt)
        painter.fillRect(1, 4, 15, 21, second)
        painter.fillRect(35, 4, 15, 21, second)
        painter.fillRect(16, 36, 20, 3, trim)
        painter.setClipping(False)
        painter.setPen(QColor(theme.SUBTLE))
        painter.drawPath(shirt)
        painter.end()
        self.preview.setPixmap(picture)

    def pick(self, i):
        start = QColor(self.cols[i] if i < len(self.cols) else (self.cols[0] if self.cols else "#ffffff"))
        c = QColorDialog.getColor(start, self, _("Kit colour"))
        if not c.isValid():
            return
        cols = (self.cols + [c.name()] * 2)[:2] if self.cols else [c.name(), c.name()]
        cols[i] = c.name()
        self.set(cols)

    def value(self):
        """the recipe's words; the colours not touched, the words as they were: 27.11.2026, OK in
        Edit club wrote the second colour over a GigaPack club's third (its trim), and the next
        Build made all 26,062 kit files again for a stadium given"""
        if self.cols == self.first and len(self.cols) >= 2:
            return self.words
        if len(self.cols) < 2:
            return ""
        return "%s %s %s %s" % (self.pattern, self.cols[0], self.cols[1], self.cols[1])


# ---- regions of a country (recipe "zones"; leaguebuilder.zone_problems, zone_homes) ----
# A country gets a list of regions (Hungary's counties). A group of a division covers some of them
# (the league's "zones"), every club has one (the league's "club_zones" by place, or its league's
# when the league covers one region only), and Build makes each group the home of the clubs of its
# regions: a club relegated into the groups goes to its own region's group.
ZONE_PRESETS = {
    "Hungary": ["Bács-Kiskun", "Baranya", "Békés", "Borsod-Abaúj-Zemplén", "Budapest", "Csongrád-Csanád",
                "Fejér", "Győr-Moson-Sopron", "Hajdú-Bihar", "Heves", "Jász-Nagykun-Szolnok",
                "Komárom-Esztergom", "Nógrád", "Pest", "Somogy", "Szabolcs-Szatmár-Bereg", "Tolna", "Vas",
                "Veszprém", "Zala"],
}


def country_zones(project, country):
    """the regions of a country (the recipe's "zones"), [] when it has none"""
    z = (project.recipe.get("zones") or {}).get(country) if country else None
    return [str(x) for x in z if str(x or "").strip()] if isinstance(z, list) else []


def club_zone_shown(L, k):
    """(the region of the club at place k, whether it is its league's and not its own)"""
    own = (list(L.get("club_zones") or []) + [""] * (k + 1))[k]
    if own:
        return str(own), False
    return B.club_zone(L, k), True


def set_club_zone(L, k, value):
    """the club at place k gets region `value`; "" = its league's again"""
    n = int(L.get("clubs") or 0)
    lst = [str(x or "") for x in (list(L.get("club_zones") or []) + [""] * n)[:n]]
    if 0 <= k < n:
        lst[k] = value or ""
    if any(lst):
        L["club_zones"] = lst
    else:
        L.pop("club_zones", None)


def zone_box(zones, current, league_zone):
    """a club's region: the league's (data ""), then each region of its country"""
    box = QComboBox()
    box.addItem(_("As its league (%s)") % league_zone if league_zone else _("(none)"), "")
    for z in zones:
        box.addItem(z, z)
    if current and box.findData(current) < 0:          # a region the country lost: shown, Check says so
        box.addItem(current, current)
    box.setCurrentIndex(max(0, box.findData(current or "")))
    return box


class ZoneList(QListWidget):
    """the regions a league covers: the country's regions, ticked"""

    def __init__(self, zones=(), ticked=()):
        super().__init__()
        self.setMaximumHeight(150)
        self.set_zones(zones, ticked)

    def set_zones(self, zones, ticked=None):
        keep = {z.lower() for z in (self.ticked() if ticked is None else ticked)}
        extra = [z for z in (ticked or []) if z.lower() not in {x.lower() for x in zones}]
        self.clear()
        for z in list(zones) + extra:       # a ticked region the country lost stays, Check says so
            it = QListWidgetItem(z)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if z.lower() in keep else Qt.Unchecked)
            self.addItem(it)

    def ticked(self):
        return [self.item(i).text() for i in range(self.count()) if self.item(i).checkState() == Qt.Checked]


class ZonesDialog(Dialog):
    """the regions of one country (the recipe's "zones")"""
    help = ("The regions of a country: counties, states, districts ... one per line. A group of a division "
            "(several leagues under one league, like three NB III groups under NB II) then covers some of "
            "them (Edit league, Regions), and every club has one (New clubs, Region). A club relegated into "
            "the groups goes to the group of its region, and a club promoted from a regional league below "
            "goes to its region's group too.\n\n"
            "A club of a league that covers one region only has that region without being given it.\n\n"
            "Renaming a region here takes it off the leagues and clubs that had the old name: tick it again.")

    def __init__(self, parent, project, country=""):
        super().__init__(parent, "Regions of a country")
        self.project = project
        self.country = QComboBox()
        self.country.setEditable(True)
        for label, _n in B.country_choices(project.countries):
            self.country.addItem(label)
        self.country.setInsertPolicy(QComboBox.NoInsert)
        self.country.completer().setFilterMode(Qt.MatchContains)
        self.form.addRow(_("Country"), self.country)
        self.text = QPlainTextEdit()
        self.text.setMinimumSize(320, 320)
        self.form.addRow(_("Regions"), self.text)
        self.preset = QPushButton()
        self.preset.clicked.connect(self.fill_preset)
        self.form.addRow("", self.preset)
        self.form.addRow("", hint(_("one region per line; a country with no lines has no regions")))
        self.shown_for = None
        self.country.currentTextChanged.connect(lambda _t: self.show_country())
        self.country.setCurrentText(country or "")
        self.show_country()
        self.result = None

    def name(self):
        return B.country_of(self.country.currentText(), self.project.countries) or ""

    def show_country(self):
        c = self.name()
        if c == self.shown_for:
            return
        self.shown_for = c
        self.text.setPlainText("\n".join(country_zones(self.project, c)))
        self.preset.setText(_("Fill in %s's %d counties / regions") % (c, len(ZONE_PRESETS[c])) if c in ZONE_PRESETS else "")
        self.form.setRowVisible(self.preset, c in ZONE_PRESETS)

    def fill_preset(self):
        c = self.name()
        if c in ZONE_PRESETS:
            self.text.setPlainText("\n".join(ZONE_PRESETS[c]))

    def ok(self):
        c = self.name()
        if not c or c not in self.project.countries:
            error(self, "Regions of a country", _("Pick the country from the list."))
            return
        zones = []
        for line in self.text.toPlainText().splitlines():
            z = line.strip()
            if not z:
                continue
            if "," in z or "/" in z:
                error(self, "Regions of a country", _("%s: a region's name takes no comma or slash.") % z)
                return
            if z.lower() in {x.lower() for x in zones}:
                error(self, "Regions of a country", _("%s is in the list twice.") % z)
                return
            zones.append(z)
        self.result = (c, zones)
        self.accept()


def apply_zones(project, country, zones):
    """the country's regions become `zones`; leagues and clubs of the country lose the regions that
    are gone. Returns how many leagues and clubs lost one"""
    keep = {z.lower() for z in zones}
    allz = dict(project.recipe.get("zones") or {})
    if zones:
        allz[country] = list(zones)
    else:
        allz.pop(country, None)
    if allz:
        project.recipe["zones"] = allz
    else:
        project.recipe.pop("zones", None)
    lost = 0
    for L in project.recipe.get("leagues") or []:
        if L.get("country") != country:
            continue
        if L.get("zones"):
            z = [x for x in L["zones"] if str(x).lower() in keep]
            if len(z) != len(L["zones"]):
                lost += 1
            if z:
                L["zones"] = z
            else:
                L.pop("zones")
        if L.get("club_zones"):
            cz = [x if str(x or "").lower() in keep else "" for x in L["club_zones"]]
            lost += sum(1 for a, b in zip(L["club_zones"], cz) if a != b)
            if any(cz):
                L["club_zones"] = cz
            else:
                L.pop("club_zones")
    project.touch()
    return lost


class ZoneDialog(Dialog):
    """the region of one club"""
    help = ("The club's region, for regional groups: relegated into the groups (or promoted from a regional "
            "league below them), it goes to the group of its region. As its league: the region of its league, "
            "when the league covers one region only.")

    def __init__(self, parent, club, zones, current, league_zone):
        super().__init__(parent, "Region")
        self.form.addRow(_("Club"), QLabel(club))
        self.box = zone_box(zones, current, league_zone)
        self.form.addRow(_("Region"), self.box)
        self.result = None

    def ok(self):
        self.result = self.box.currentData() or ""
        self.accept()


# ---- youth leagues: a club's senior club (recipe "parent_clubs", leaguebuilder.youth_lines) ----
def parent_of(L, k):
    return str((list(L.get("parent_clubs") or []) + [""] * (k + 1))[k] or "")


def set_parent_club(L, k, value):
    """the club at place k of youth league L gets senior club `value` ("" = none)"""
    n = int(L.get("clubs") or 0)
    lst = [str(x or "") for x in (list(L.get("parent_clubs") or []) + [""] * n)[:n]]
    if 0 <= k < n:
        lst[k] = value or ""
    if any(lst):
        L["parent_clubs"] = lst
    else:
        L.pop("parent_clubs", None)


def senior_clubs(project, L):
    """{name in lower case: name} of the clubs of the recipe's other leagues, a parent club's choices"""
    out = {}
    for x in project.recipe.get("leagues") or []:
        if x is L or x.get("age_limit"):
            continue
        for nm in x.get("club_names") or []:
            nm = str(nm or "").strip()
            if nm:
                out.setdefault(nm.lower(), nm)
    return out


def parent_value(project, L, text):
    """(the parent club as the recipe keeps it, or None, why not) for what was typed: a name of a
    club of the other leagues (any case), a team id of a club of the game, or "" for none"""
    t = str(text or "").strip()
    if not t or t.isdigit():
        return t, ""
    hit = senior_clubs(project, L).get(t.lower())
    if hit:
        return hit, ""
    return None, _("%s is no club of your other leagues (a club of the game: its team id).") % t


class ParentDialog(Dialog):
    """the senior club of one club of a youth league"""
    help = ("The club's senior club, kept for later: today a player too old for the youth league is replaced "
            "by a new young player at New Year, not moved here. A club of your other leagues by name, or a club "
            "of the game by its team id; empty = none.")

    def __init__(self, parent, project, L, club, current):
        super().__init__(parent, "Parent club")
        self.project, self.L = project, L
        self.form.addRow(_("Club"), QLabel(club))
        self.box = QComboBox()
        self.box.setEditable(True)
        self.box.setInsertPolicy(QComboBox.NoInsert)
        self.box.addItem("")
        self.box.addItems(sorted(senior_clubs(project, L).values(), key=str.lower))
        self.box.completer().setFilterMode(Qt.MatchContains)
        self.box.setCurrentText(current or "")
        self.box.setMinimumWidth(300)
        self.form.addRow(_("Parent club"), self.box)
        self.form.addRow("", hint(_("a club of your other leagues, or a club of the game by its team id; "
                                    "empty = none")))
        self.result = None

    def ok(self):
        v, why = parent_value(self.project, self.L, self.box.currentText())
        if v is None:
            error(self, "Parent club", why)
            return
        self.result = v
        self.accept()


class ClubDialog(Dialog):
    """one club: name, short name, crest -- a new club, or one of the game's"""
    help = ("The name, short name and crest of one club, and its home stadium when Stadium Server is "
            "installed. A new club also gets its manager, the manager's picture and its formation; a club of "
            "the game keeps its own.\n\n"
            "Changes reach the game after Build and install.")

    def __init__(self, parent, name, short, crest, was=None, coach=None, formation=None, formations=(),
                 league_formation="", portrait=None, stadium=None, stadium_lib=None, tid=None, kits=None,
                 game_stadium=None, context=None, zone=None):
        super().__init__(parent, "Club")
        self.setObjectName("adddialog")
        self.context = context or {}
        self.club_steps = (None, None)
        self.next_club = None
        self.crest_fallback = pixmap(None, 54, self.context.get("crest_kit"))
        self.original_id = tid if was else None
        self.crest_requested = False
        self.crest = PictureField(crest, 54, "(the game's own)" if was else "(made for you)",
                                  project=getattr(parent, "project", None), asset_sources=True,
                                  inline_status=True)
        self.crest.default_preview = self.crest_fallback
        self.crest.show_it(notify=False)
        self.header_crest = self.crest.view
        self.crest.layout().removeWidget(self.header_crest)
        self.header_name = QLabel()
        self.header_name.setTextFormat(Qt.PlainText)
        self.header_name.setObjectName("bigtitle")
        self.header_name.setWordWrap(True)
        self.header_name.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.header_details = EditorSummaryValue(self.context_text())
        self.header_details.setTextFormat(Qt.PlainText)
        self.header_details.setToolTip(self.header_details.text())
        identity = QVBoxLayout()
        identity.addWidget(self.header_name)
        team_id = str(self.context.get("team_id") or tid or "")
        self.copy_team_id = QPushButton(_("Team ID: %s") % team_id)
        self.copy_team_id.setObjectName("rowbtn")
        self.copy_team_id.setSizePolicy(QSizePolicy.Fixed, QSizePolicy.Fixed)
        self.copy_team_id.setToolTip(_("Copy Team ID"))
        self.copy_team_id.setAccessibleName(_("Copy Team ID"))
        self.copy_team_id.setAutoDefault(False)
        has_team_id = team_id.isdecimal() and int(team_id) > 0
        self.copy_team_id.setVisible(has_team_id)
        self.copy_team_id.clicked.connect(lambda: copy_id(team_id, self.copy_team_id))
        self.id_copy_hint = hint(_("(Click to copy ID)"))
        self.id_copy_hint.setVisible(has_team_id)
        identity.setSpacing(3)
        identity.addWidget(row(self.header_details, self.copy_team_id, self.id_copy_hint))
        header = QHBoxLayout()
        header.addWidget(self.header_crest, 0, Qt.AlignTop)
        header.addLayout(identity, 1)
        header.addWidget(helpmark(self.help, self.title_en), 0, Qt.AlignTop)
        self.v.insertLayout(0, header)

        self.form.setLabelAlignment(Qt.AlignLeft)
        self.form.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
        self.form.setRowWrapPolicy(QFormLayout.WrapLongRows)
        self.form.setVerticalSpacing(5)
        self.club_heading(self.form, "General")
        self.name = QLineEdit(name or "")
        self.name.setMaximumWidth(420)
        self.short = QLineEdit(short or "")
        self.short.setMaxLength(3)
        self.short.setFixedWidth(92)
        short_label = QLabel(_("Short name"))
        short_label.setBuddy(self.short)
        self.short.setToolTip(_("three letters or digits; Č, Ž, Đ ... become C, Z, D (the game's short "
                                "names have no marks); empty = made from the name"))
        names = row(self.name, short_label, self.short, stretch=False)
        names.layout().setStretch(0, 1)
        names.setMaximumWidth(620)
        self.name.setCursorPosition(0)
        self.form.addRow(_("Name"), names)
        self.form.addRow(_("Crest"), self.crest)
        if was:
            self.name.setToolTip(_("In the game: %s (%s)") % was)
        self.zone, self.zone_value = None, None
        if zone is not None:               # its region (club_zones, Dolokhov 08.12.)
            self.zone = zone_box(*zone)
            self.zone.setToolTip(_("for regional groups: relegated into them, or promoted from a regional "
                                   "league below them, the club goes to the group of its region"))
            self.form.addRow(_("Region"), self.zone)

        self.stadium, self.stadium_value = None, stadium
        self.game_stadium, self.game_stadium_value = None, game_stadium
        self.coach = self.portrait = self.formation = None
        self.coach_name, self.portrait_path, self.formation_value = coach, portrait, formation
        self.manager_layout = None
        if coach is not None or portrait is not None or formation is not None:
            self.club_heading(self.form, "Manager & formation")
            panel = QWidget()
            self.manager_layout = QBoxLayout(QBoxLayout.LeftToRight, panel)
            self.manager_layout.setContentsMargins(0, 0, 0, 0)
            self.manager_layout.setSpacing(14)
            self.form.addRow(panel)
            fields = QWidget()
            manager = QFormLayout(fields)
            manager.setContentsMargins(0, 0, 0, 0)
            manager.setRowWrapPolicy(QFormLayout.WrapLongRows)
            manager.setFieldGrowthPolicy(QFormLayout.ExpandingFieldsGrow)
            manager.setVerticalSpacing(5)
            self.manager_layout.addWidget(fields, 3, Qt.AlignTop)
        if coach is not None:
            self.coach = QLineEdit(coach)
            self.coach.setMaxLength(45)
            self.coach.setPlaceholderText(_("(the game's own)" if was else "(made up from players of the club's country)"))
            self.coach.setToolTip(_("empty = the game's original manager name" if was else
                                    "the manager's name in the game; empty = a numbered one"))
            manager.addRow(_("Manager"), self.coach)
        if portrait is not None:
            self.portrait = PictureField(portrait, 46, "(the game's own)" if was else "(none)", asset_sources=True)
            self.portrait.setToolTip(_("PNG or JPG, made 256 x 256 at Build; the game shows it in Edit mode "
                                       "and the Master League"))
            manager.addRow(_("Manager picture"), self.portrait)
        if formation is not None:
            from ..pitch import FormationPick, formation_entry
            resolve = getattr(getattr(parent, "project", None), "formation_reference", None)
            inherited = formation_entry(formations, league_formation, resolve)
            inherited_name = inherited["label"] if inherited else league_formation
            first = (_("As the league (%s)") % inherited_name if league_formation
                     else _("As the league (picked from the club's squad)"))
            self.formation = FormationPick(formations, formation, first, resolve=resolve, inherited=league_formation,
                                           show_automatic_note=False)
            self.formation.pitch.setFixedHeight(200)
            caption = QLabel(_("Formation"))
            caption.setBuddy(self.formation.combo)
            self.formation.layout().insertWidget(0, caption)
            self.manager_layout.addWidget(self.formation, 2, Qt.AlignTop)

        self.kits, self.kits_value = None, kits
        self.kit_layout = None
        if kits is not None:
            kit_form = manager if self.manager_layout is not None else self.form
            self.club_heading(kit_form, "Kit colours")
            self.kits = (ShirtColours(kits[0]), ShirtColours(kits[1]))
            panel = QWidget()
            self.kit_layout = QBoxLayout(QBoxLayout.LeftToRight, panel)
            self.kit_layout.setContentsMargins(0, 0, 0, 0)
            self.kit_layout.setSpacing(10)
            kit_form.addRow(panel)
            panel.installEventFilter(self)
            for label, shirt in zip(("Home kit colours", "Away kit colours"), self.kits):
                card = QVBoxLayout()
                card.setSpacing(2)
                caption = QLabel(_(label))
                caption.setWordWrap(True)
                caption.setStyleSheet("font-weight: 600")
                card.addWidget(caption)
                card.addWidget(shirt)
                self.kit_layout.addLayout(card, 1)
                shirt.setToolTip(_("Build gives the club the game's kit nearest these colours, and the colours "
                                    "themselves to the menus and scoreboards; None = Build picks a kit by itself"))

        if stadium is not None or game_stadium is not None:
            self.club_heading(self.form, "Stadium")
        if stadium is not None:
            self.stadium = StadiumField(stadium_lib, stadium, tid)
            self.stadium.shown.setMinimumWidth(0)
            self.stadium.setToolTip(_("%d stadiums in your stadium pack; the choice is written to its "
                                      "map_teams.txt at Build") % len(S.library(stadium_lib, "folder")) if stadium_lib else
                                    _("install Stadium Server (Stadiums page) to give the club a home stadium"))
            self.form.addRow(_("Home stadium"), self.stadium)
        if game_stadium is not None:
            self.game_stadium = game_stadium_box(game_stadium)
            self.game_stadium.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
            self.game_stadium.setMinimumContentsLength(17)
            self.game_stadium.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
            self.game_stadium.setMaximumWidth(475)
            detail = _("the stadium of the game the club plays at; a home stadium of your "
                       "stadium pack above, when it has one, is shown in its place")
            self.game_stadium.setToolTip(self.game_stadium.currentText() + "\n\n" + detail)
            self.game_stadium.currentTextChanged.connect(
                lambda selection: self.game_stadium.setToolTip(selection + "\n\n" + detail))
            self.form.addRow(_("Game stadium"), self.game_stadium)

        self.validation_message = hint("")
        self.validation_message.setProperty("state", "err")
        self.validation_message.setTextFormat(Qt.PlainText)
        self.validation_message.hide()
        self.v.addWidget(self.validation_message)
        self.scroll.viewport().installEventFilter(self)
        self.name.textChanged.connect(self.update_header)
        self.crest.preview_changed.connect(self.update_header)
        self.update_header()
        self.initial_values = self.editor_values()
        self.result = None

    def context_text(self):
        c = self.context
        bits = [c.get("country"), c.get("league")]
        if c.get("division"):
            bits.append(_("Division %d") % c["division"])
        if c.get("position"):
            bits.append(_("Club %d of %d") % c["position"])
        return "  ·  ".join(bit for bit in bits if bit)

    def update_header(self, *_args):
        self.header_name.setText(self.name.text().strip() or self.context.get("fallback_name") or _("Club"))
        preview = self.header_crest.pixmap()
        if preview is None or preview.isNull():
            self.header_crest.setText(_("Crest"))

    @staticmethod
    def club_heading(form, title):
        label = LeagueDialog.heading(form, title)
        label.setObjectName("section_o")
        label.setContentsMargins(0, 5, 0, 2)
        label.setStyleSheet("border-bottom: 1px solid " + theme.BORDER)

    def showEvent(self, event):
        super().showEvent(event)
        game = getattr(getattr(self.parentWidget(), "app", None), "game", None)
        if self.crest_requested or self.original_id is None or not getattr(game, "folder", None):
            return
        self.crest_requested = True
        tid = self.original_id

        def ready(path):
            if isValid(self) and self.crest_fallback is None:
                self.crest_fallback = pixmap(path, 54)
                self.crest.default_preview = self.crest_fallback
                self.crest.show_it()

        run_job(lambda _progress: gamecrest.crest(game, tid), ready, lambda _trace: None)

    def fit(self):
        room = self.screen().availableGeometry()
        full = self.formation is not None or self.kits is not None
        w = min(880 if full else 760, int(room.width() * .94))
        h = min(670 if full else 510, int(room.height() * .90))
        self.resize(w, h)
        parent = self.parentWidget()
        center = parent.window().frameGeometry().center() if parent else room.center()
        self.move(max(room.left(), min(center.x() - w // 2, room.right() - w)),
                  max(room.top(), min(center.y() - h // 2, room.bottom() - h)))

    def eventFilter(self, watched, event):
        if event.type() == QEvent.Resize:
            layout = None
            width = event.size().width()
            if watched is self.scroll.viewport():
                layout = self.manager_layout
            elif self.kit_layout is not None and watched is self.kit_layout.parentWidget():
                layout = self.kit_layout
            if layout is not None:
                needed = sum(layout.itemAt(i).minimumSize().width() for i in range(layout.count()))
                needed += layout.spacing() * (layout.count() - 1)
                layout.setDirection(QBoxLayout.LeftToRight if width >= needed else QBoxLayout.TopToBottom)
        return super().eventFilter(watched, event)

    def add_buttons(self, bb):
        previous, following = self.club_steps
        self.previous_button = QPushButton(_("Previous"))
        self.next_button = QPushButton(_("Next"))
        for button, target, tip in (
            (self.previous_button, previous, "Save changes before opening the previous club."),
            (self.next_button, following, "Save changes before opening the next club."),
        ):
            button.setAutoDefault(False)
            button.setEnabled(target is not None)
            button.setToolTip(_(tip))
            button.clicked.connect(lambda checked=False, key=target: self.ok(key))
        bb.button(QDialogButtonBox.Ok).setDefault(True)
        self.v.addWidget(row(self.previous_button, self.next_button, "stretch", bb, stretch=False))

    def editor_values(self):
        return {
            "name": self.name.text().strip(), "abbr": self.short.text().strip(), "crest": self.crest.path,
            "coach": self.coach.text().strip() if self.coach is not None else None,
            "portrait": self.portrait.path if self.portrait is not None else None,
            "formation": self.formation.value() if self.formation is not None else None,
            "stadium": (self.stadium.folder, self.stadium.slot_v, self.stadium.name.text().strip())
            if self.stadium is not None else None,
            "game_stadium": self.game_stadium.currentData() if self.game_stadium is not None else None,
            "kits": tuple(shirt.value() for shirt in self.kits) if self.kits is not None else None,
            "zone": self.zone.currentData() or "" if self.zone is not None else None,
        }

    def invalid(self, message, field):
        self.validation_message.setText(message)
        self.validation_message.show()
        self.scroll.ensureWidgetVisible(field)
        field.setFocus()

    def ok(self, next_club=None):
        self.validation_message.hide()
        values = self.editor_values()
        short = self.short.text().strip()
        if short and (not all(c.isalnum() for c in short) or not B.short_name(short)):
            self.invalid(_("The short name takes letters and digits only."), self.short)
            return
        if self.coach is not None:
            problem = B.mkcoaches.name_problem(self.coach.text().strip())
            if problem:
                self.invalid(_(problem), self.coach)
                return
        if self.stadium is not None:
            try:
                self.stadium_value = self.stadium.value()
            except ValueError as e:
                self.invalid(str(e), self.stadium.name if self.stadium.name.isVisible() else self.stadium)
                return
        if values["portrait"] and (problem := lbplayers.portrait_problem(values["portrait"])):
            self.invalid(problem, self.portrait)
            return
        self.result = (self.name.text().strip(), B.short_name(short), self.crest.path)
        if self.game_stadium is not None:
            self.game_stadium_value = self.game_stadium.currentData() or 0
        if self.coach is not None:
            self.coach_name = self.coach.text().strip()
        if self.portrait is not None:
            self.portrait_path = self.portrait.path or ""
        if self.formation is not None:
            self.formation_value = self.formation.value()
        if self.kits is not None:
            self.kits_value = values["kits"]
        if self.zone is not None:
            self.zone_value = values["zone"]
        self.changed_fields = {key for key, value in values.items() if value != self.initial_values[key]}
        self.next_club = next_club
        self.accept()


class GameClubDialog(Dialog):
    """a club the game already has for one place of a new league (the league's "game_clubs",
    leaguebuilder.game_club_checks): the club and, when it plays somewhere in the game, the club
    that takes its place there -- one of the game's that plays in nothing, or a new one"""
    help = ("Use a club the game already has (Al Kuwait, say) in this place of your new league, instead of a "
            "new club. It keeps its name, crest, kits, manager and players.\n\n"
            "A club plays in one league only. When it already plays somewhere in the game (a league, a cup, a "
            "continental competition), it leaves all of that, and its old place must not stay empty, or that "
            "league would be one club short. So under the list you pick who takes its old place:\n"
            "- a club of the game that plays in nothing, or\n"
            "- a new club with a name you type; Build makes it for you.\n\n"
            "A club that plays in nothing just moves: there is no old place to fill.")

    def __init__(self, parent, project, taken, cur=None, movable=None):
        super().__init__(parent, "Club of the game")
        self.info = B.game_info(project.base)
        cur = cur or {}
        # B95 (vmican 17.10.): a club of the game in another place of the world (Envigado in the
        # NewLife Colombian Second Division) is picked too and moves here: {team id: (league,
        # place, its entry)}. Greyed out with "take it out first" it looked as if it did not exist
        self.movable = dict(movable or {})
        # a club the recipe already uses is listed greyed with where (astyleUZ 04.10.: Sparta
        # Prague, already in his league, just did not turn up and looked impossible to pick)
        self.taken = dict(taken) if isinstance(taken, dict) else {t: "" for t in taken}
        self.clubs = sorted(((t, n, s) for t, (n, s) in self.info["clubs"].items()
                             if t not in self.taken and B.game_club_problem(self.info, t) is None),
                            key=lambda c: (c[1] or "").lower())
        self.used = sorted(((t, n, s) for t, (n, s) in self.info["clubs"].items() if t in self.taken),
                           key=lambda c: (c[1] or "").lower())
        self.form.addRow(hint(_("The club keeps its name, crest, kits, manager and players. It leaves every "
                                "competition it plays in the game and plays in this league instead.")))
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Name, short name or team ID"))
        self.search.textChanged.connect(lambda *_a: self.fill())
        self.form.addRow(_("Search"), self.search)
        self.no_league = QCheckBox(_("Only clubs in no league"))
        self.no_league.toggled.connect(lambda *_a: self.fill())
        self.form.addRow("", helped(self.no_league, "Shows only the clubs that play in no league of the game. "
                                    "They just move into your league and leave no empty place behind, so "
                                    "there is no one to pick for their old place."))
        self.tree = QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setHeaderLabels([_("Name"), _("Short name"), _("Team ID"), _("Plays in")])
        for c, w in enumerate((260, 80, 70)):
            self.tree.setColumnWidth(c, w)
        self.tree.setMinimumSize(680, 300)
        self.tree.currentItemChanged.connect(lambda *_a: self.show_swap())
        self.form.addRow(self.tree)
        self.where = hint("")
        self.form.addRow(self.where)
        self.keep = QCheckBox(_("It keeps its places in continental competitions"))
        self.keep.setChecked(bool(cur.get("keep")))
        self.keep.toggled.connect(lambda *_a: self.show_swap())
        self.form.addRow(helped(self.keep, "The club plays in your league and still plays the Champions League, "
                                "Libertadores or other continental competition it is in, so nobody has to take "
                                "its place there. From the second season on, your league's places decide who "
                                "goes."))
        self.rb_game = QRadioButton(_("Its place goes to a club of the game that plays in nothing:"))
        self.swap_club = QComboBox()
        self.swap_club.setMinimumWidth(320)
        for t, n, s in self.clubs:
            if B.plays_in_nothing(self.info, t):
                self.swap_club.addItem("%s (%s, %d)" % (n, s, t), t)
        self.rb_new = QRadioButton(_("Its place goes to a new club, named:"))
        self.rb_new.setToolTip(_("Build makes a club of that name for the competitions the club leaves, with a "
                                 "placeholder squad and a numbered badge"))
        self.swap_name = QLineEdit()
        self.swap_name.setMaxLength(45)
        grp = QButtonGroup(self)
        grp.addButton(self.rb_game)
        grp.addButton(self.rb_new)
        self.m_game = helpmark("The club you pick here takes the moved club's old place: its league, its cups "
                               "and its continental competitions. Only clubs of the game that play in nothing "
                               "are in the list, so no other place is left empty.")
        self.m_new = helpmark("Build makes a brand new club with this name for the moved club's old place (its "
                              "league, cups and continental competitions), with a placeholder squad and a "
                              "numbered badge.")
        self.form.addRow(row(self.rb_game, self.m_game))
        self.form.addRow("", self.swap_club)
        self.form.addRow(row(self.rb_new, self.m_new))
        self.form.addRow("", self.swap_name)
        sw = cur.get("swap")
        if isinstance(sw, dict):
            self.rb_new.setChecked(True)
            self.swap_name.setText(sw.get("name") or "")
        else:
            self.rb_game.setChecked(True)
            i = self.swap_club.findData(sw) if sw is not None else -1
            if i >= 0:
                self.swap_club.setCurrentIndex(i)
        self.cur_id = cur.get("id")
        self.result = None
        self.fill()

    def fill(self):
        want = self.search.text().strip().lower()
        free = self.no_league.isChecked()
        keep = self.chosen() if self.tree.topLevelItemCount() else self.cur_id
        self.tree.blockSignals(True)
        self.tree.clear()
        pick = None
        for t, n, s in self.clubs:
            if free and t in self.info["league_of"]:
                continue
            if want and want not in (n or "").lower() and want not in (s or "").lower() and want != str(t):
                continue
            where = B.game_club_where(self.info, t)
            it = QTreeWidgetItem([n, s, str(t), ", ".join(where) or _("nothing")])
            it.setData(0, Qt.UserRole, t)
            self.tree.addTopLevelItem(it)
            if t == keep:
                pick = it
        for t, n, s in self.used if want else []:
            if want not in (n or "").lower() and want not in (s or "").lower() and want != str(t):
                continue
            if t in self.movable:
                it = QTreeWidgetItem([n, s, str(t), _("in your world: %s -- it moves here") % self.taken[t]])
                it.setData(0, Qt.UserRole, t)
                if t == keep:
                    pick = it
            else:
                it = QTreeWidgetItem([n, s, str(t), _("already in your world: %s") % self.taken[t]])
                it.setFlags(it.flags() & ~(Qt.ItemIsSelectable | Qt.ItemIsEnabled))
                it.setToolTip(3, _("Take it out of that place first (Clubs: New club here), then pick it here."))
            self.tree.addTopLevelItem(it)
        if pick:
            self.tree.setCurrentItem(pick)
        self.tree.blockSignals(False)
        self.show_swap()

    def chosen(self):
        it = self.tree.currentItem()
        return it.data(0, Qt.UserRole) if it else None

    def show_swap(self):
        t = self.chosen()
        if t in self.movable:
            ML, at, _e = self.movable[t]
            self.keep.setVisible(False)
            self.where.setText(_("%s moves here from %s, club %d. That place becomes a new club (give it a club "
                                 "there again), and who takes its places in the game's competitions stays as "
                                 "it was.") % (self.info["clubs"][t][0], ML["name"], at + 1))
            for w in (self.rb_game, self.m_game, self.swap_club, self.rb_new, self.m_new, self.swap_name):
                w.setVisible(False)
            return
        cont = t is not None and bool(set(self.info["entries"].get(t) or []) & B.CONTINENTAL_CIDS)
        self.keep.setVisible(cont)
        where = B.game_club_where(self.info, t, cont and self.keep.isChecked()) if t is not None else []
        if t is None:
            self.where.setText(_("Pick a club above."))
        elif where:
            self.where.setText(_("%s plays in %s. Every one of those competitions keeps its number of clubs: "
                                 "pick who takes its place there.") % (self.info["clubs"][t][0], ", ".join(where)))
        elif cont and self.keep.isChecked():
            self.where.setText(_("%s keeps its continental places and leaves nothing else: it just moves.")
                               % self.info["clubs"][t][0])
        else:
            self.where.setText(_("%s plays in nothing: it just moves.") % self.info["clubs"][t][0])
        for w in (self.rb_game, self.m_game, self.swap_club, self.rb_new, self.m_new, self.swap_name):
            w.setVisible(bool(where))          # a club that plays in nothing leaves no place to fill

    def ok(self):
        t = self.chosen()
        if t is None:
            error(self, "Club of the game", _("Pick a club."))
            return
        if t in self.movable:                  # B95: it takes its old entry's swap and keep along
            _ML, _at, e = self.movable[t]
            self.result = {"id": t, "swap": e.get("swap"), "keep": bool(e.get("keep")), "move": self.movable[t]}
            self.accept()
            return
        swap = None
        keep = self.keep.isVisible() and self.keep.isChecked()
        if B.game_club_where(self.info, t, keep):
            if self.rb_new.isChecked():
                if not self.swap_name.text().strip():
                    error(self, "Club of the game", _("Give the new club a name."))
                    return
                swap = {"name": self.swap_name.text().strip()}
            else:
                swap = self.swap_club.currentData()
                if swap is None:
                    error(self, "Club of the game", _("Pick the club that takes its place."))
                    return
                if swap == t:
                    error(self, "Club of the game", _("A club cannot take its own place."))
                    return
        self.result = {"id": t, "swap": swap, "keep": keep}
        self.accept()


class PreseasonDialog(Dialog):
    """the recipe's pre-season cups (preseason_cups): a name and 4 or 8 invited clubs each, a club
    of a new league ("<league>/<k>") or a club id of the game typed in"""
    SLOTS = 8

    def __init__(self, parent, project):
        super().__init__(parent, "Pre-season cups")
        self.project = project
        self.cups = [{"name": c.get("name", ""), "clubs": list(c.get("clubs") or []), "logo": c.get("logo")}
                     for c in project.recipe.get("preseason_cups") or []]
        self.new_clubs = [("%s/%d" % (L["name"], k), B.club_name(
            {"name": L["name"], "club_names": list(L.get("club_names") or [])}, k))
            for L in project.recipe["leagues"] if not L.get("others") for k in range(int(L.get("clubs", 0)))]
        self.v.addWidget(hint(_("A knockout of 4 or 8 clubs in July, before the season: first v second, "
                                "third v fourth ... At least one club of a new league, whose country hosts "
                                "it. A club of the game (type its id) must play in a league that season.")))
        body = QHBoxLayout()
        left = QVBoxLayout()
        self.list = QListWidget()
        self.list.setFixedWidth(220)
        left.addWidget(self.list, 1)
        add, rem = QPushButton(_("Add cup")), QPushButton(_("Remove"))
        add.clicked.connect(self.add)
        rem.clicked.connect(self.remove)
        left.addWidget(row(add, rem, stretch=False))
        body.addLayout(left)
        right = QFormLayout()
        self.name = QLineEdit()
        self.name.textEdited.connect(self.store)
        right.addRow(_("Name"), self.name)
        self.logo = PictureField(None, 48)
        self.logo.changed = self.store
        right.addRow(_("Logo"), self.logo)
        self.slots = []
        for i in range(self.SLOTS):
            c = QComboBox()
            c.setEditable(True)
            c.setMinimumWidth(280)
            c.addItem("", None)
            for ref, label in self.new_clubs:
                c.addItem(label, ref)
            c.currentTextChanged.connect(lambda _t: self.store())
            self.slots.append(c)
            right.addRow(_("Club %d") % (i + 1), c)
        body.addLayout(right, 1)
        self.v.insertLayout(0, body)
        self.list.currentRowChanged.connect(self.show_cup)
        self._loading = False
        self.fill_list()

    def fill_list(self, at=0):
        self.list.clear()
        for c in self.cups:
            self.list.addItem(c["name"] or _("(no name)"))
        on = bool(self.cups)
        self.name.setEnabled(on)
        self.logo.setEnabled(on)
        for s in self.slots:
            s.setEnabled(on)
        if on:
            self.list.setCurrentRow(min(at, len(self.cups) - 1))
        else:
            self.show_cup(-1)

    def show_cup(self, i):
        self._loading = True
        c = self.cups[i] if 0 <= i < len(self.cups) else {"name": "", "clubs": []}
        self.name.setText(c["name"])
        self.logo.open_path(c.get("logo"), self.project)
        for k, s in enumerate(self.slots):
            ref = c["clubs"][k] if k < len(c["clubs"]) else None
            j = s.findData(ref) if isinstance(ref, str) else -1
            if j >= 0:
                s.setCurrentIndex(j)
            else:
                s.setCurrentIndex(0)
                s.setEditText("" if ref is None else str(ref))
        self._loading = False

    def slot_value(self, s):
        t = s.currentText().strip()
        if not t:
            return None
        j = s.findText(t)
        if j > 0:
            return s.itemData(j)
        return int(t) if t.isdigit() else t

    def store(self):
        i = self.list.currentRow()
        if self._loading or not 0 <= i < len(self.cups):
            return
        self.cups[i] = {"name": self.name.text().strip(),
                        "clubs": [v for v in (self.slot_value(s) for s in self.slots) if v is not None]}
        if self.logo.path:
            self.cups[i]["logo"] = self.logo.path
        self.list.item(i).setText(self.cups[i]["name"] or _("(no name)"))

    def add(self):
        self.cups.append({"name": _("Pre-season Cup %d") % (len(self.cups) + 1), "clubs": []})
        self.fill_list(len(self.cups) - 1)

    def remove(self):
        i = self.list.currentRow()
        if 0 <= i < len(self.cups):
            del self.cups[i]
            self.fill_list(i)

    def ok(self):
        self.store()
        refs = {ref for ref, _l in self.new_clubs}
        for c in self.cups:
            name = c["name"] or _("(no name)")
            bad = [x for x in c["clubs"] if not isinstance(x, int) and x not in refs]
            if bad:
                error(self, "Pre-season cups", _("%s: %s is neither a club of a new league nor a club id "
                                                  "of the game.") % (name, bad[0]))
                return
            if len(c["clubs"]) not in (4, 8):
                error(self, "Pre-season cups", _("%s: %d clubs -- a pre-season cup has 4 or 8.")
                      % (name, len(c["clubs"])))
                return
            if len(set(map(str, c["clubs"]))) != len(c["clubs"]):
                error(self, "Pre-season cups", _("%s: a club is invited twice.") % name)
                return
            if not any(isinstance(x, str) for x in c["clubs"]):
                error(self, "Pre-season cups", _("%s: at least one club of a new league (its country "
                                                  "hosts the cup).") % name)
                return
        self.accept()


class _IdItem(QTreeWidgetItem):
    """a row that sorts its id column as a number"""

    def __lt__(self, other):
        c = self.treeWidget().sortColumn() if self.treeWidget() else 0
        if c == 2:
            return int(self.text(2)) < int(other.text(2))
        return self.text(c).casefold() < other.text(c).casefold()


class CompetitionIdsDialog(Dialog):
    """every competition with its ids, read only: of the world switched on, else of the game's
    tables (the poll, 11.10.: "a page with all the ids instead of digging in the files")"""

    def __init__(self, parent, project):
        super().__init__(parent, "Competition IDs")
        worlds = project.world_tables()
        db = worlds[0] if worlds else project.base
        self.rows = B.competition_ids(db, project.base)
        where = ((_("the world in the game (%s)") % shown_world(getattr(parent, "app", None), project.live_worlds()[0]))
                 if worlds else _("the game's tables"))
        self.v.insertWidget(0, hint(_("Every league and cup in %s. Regulation IDs are what scoreboards, kits and "
                                      "the competition maps of Sider ask for (sider.log calls them tournament_id), "
                                      "one for each stage; Competition ID is the game's own number for the "
                                      "competition. New = made by this world.") % where))
        self.find = QLineEdit()
        self.find.setPlaceholderText(_("Find..."))
        self.find.textChanged.connect(self.fill)
        self.v.insertWidget(1, self.find)
        self.table = QTreeWidget()
        self.table.setHeaderLabels([_("Name"), _("Kind"), _("Competition ID"), _("Regulation IDs"), _("New")])
        suppress_cell_highlight(self.table)
        self.table.setRootIsDecorated(False)
        self.table.setSortingEnabled(True)
        self.v.insertWidget(2, self.table, 1)
        self.scroll.hide()
        self.fill()
        self.table.sortByColumn(2, Qt.AscendingOrder)
        for c in range(5):
            self.table.resizeColumnToContents(c)
        self.setMinimumSize(760, 520)

    def fill(self):
        want = self.find.text().strip().casefold()
        self.table.clear()
        for cid, regs, name, kind, new in self.rows:
            line = [name, _(kind), str(cid), ", ".join(map(str, regs)), _("yes") if new else ""]
            if want and want not in " ".join(line).casefold():
                continue
            self.table.addTopLevelItem(_IdItem(line))

    def add_buttons(self, bb):
        bb.button(QDialogButtonBox.Cancel).hide()
        copy = QPushButton(_("Copy the list"))
        copy.clicked.connect(lambda: QApplication.clipboard().setText("\n".join(
            "\t".join((str(c), ",".join(map(str, r)), n, k, "new" if nw else "")) for c, r, n, k, nw in self.rows)))
        self.v.addWidget(row(copy, "stretch", bb, stretch=False))


class CompetitionNamesDialog(Dialog):
    """new names and logos for the game's competitions that are not leagues (edits.competitions)
    and for the continental cups the world builds (ccup_names, ccup_logos)"""

    OURS = [("6", "CAF Champions League"), ("7", "CAF Confederation Cup"), ("8", "AFC Champions League Two"),
            ("9", "Copa Sudamericana"), ("-1", "Recopa Sudamericana"),
            ("13", "CONCACAF Champions Cup"), ("14", "OFC Champions League"),
            ("15", "AFC Challenge League"), ("0", "CAF Super Cup")]

    def __init__(self, parent, project):
        super().__init__(parent, "Competition names")
        from .. import competition_catalog as C
        from copy import deepcopy
        self._catalog_module = C
        r = project.recipe
        self._world_recipe = r
        self._project = project
        self.rows = [("game", str(c), n) for c, n, _r in B.game_competitions(project.base)] \
            + [("ours", k, n) for k, n in self.OURS] + [("uecl", "", B.mkuecl.NAME)]
        catalog = C.catalog(project.base)
        self._eligible = {(c.storage, str(c.number) if c.number is not None else ""): c for c in catalog}
        self._entries = []
        for kind, k, n in self.rows:
            storage = "generated" if kind == "ours" else kind
            self._entries.append(self._eligible.get((storage, k)) or
                                 C.Competition("game:" + k, 0, n, "game", int(k), "native"))
        self._baseline = deepcopy({k: r[k] for k in ("ccup_names", "ccup_logos",
                                   "uecl_name", "uecl_logo", C.E.ROOT,
                                   "caf_super_cup_logo", "samerica_super_cup_logo") if k in r})
        self._baseline["edits"] = {"competitions": deepcopy((r.get("edits") or {}).get("competitions") or {})}
        self.emblems = deepcopy(r.get(C.E.ROOT) or {})
        self.uecl_name, self.uecl_logo = r.get("uecl_name", ""), r.get("uecl_logo")
        self.game = {k: dict(v) for k, v in ((r.get("edits") or {}).get("competitions") or {}).items()}
        self.names = dict(r.get("ccup_names") or {})
        self.logos = dict(r.get("ccup_logos") or {})
        if r.get("caf_super_cup_logo") and "0" not in self.logos:
            self.logos["0"] = r["caf_super_cup_logo"]
        if r.get("samerica_super_cup_logo") and "-1" not in self.logos:
            self.logos["-1"] = r["samerica_super_cup_logo"]
        self.v.insertWidget(0, hint(_("Cups, super cups and the continental competitions of the game, and the "
                                      "continental cups Mod Studio makes. Leagues are renamed on Game's "
                                      "leagues and clubs. Empty name: the game's own.")))
        body = QHBoxLayout()
        self.list = QListWidget()
        self.list.setFixedWidth(300)
        body.addWidget(self.list)
        right = QVBoxLayout()
        self.was = QLabel()
        right.addWidget(self.was)
        self.name = QLineEdit()
        self.name.setMaxLength(60)
        right.addWidget(QLabel(_("Name")))
        right.addWidget(self.name)
        right.addWidget(QLabel(_("Logo")))
        self.logo_box = QVBoxLayout()
        right.addLayout(self.logo_box)
        self.logo = None
        self.variant_form = QFormLayout()
        self.variant_logos = {}
        for mode, label in (("dark", "Dark Mode Logo"), ("light", "Light Mode Logo")):
            picture = CompetitionLogoVariant(mode)
            self.variant_form.addRow(_(label), picture)
            self.variant_logos[mode] = picture
        right.addLayout(self.variant_form)
        right.addStretch(1)
        body.addLayout(right, 1)
        self.v.insertLayout(1, body, 1)
        self.scroll.hide()
        self.cur = -1
        self.fill()
        self.list.currentRowChanged.connect(self.show_row)
        self.list.setCurrentRow(0)
        self.setMinimumSize(680, 420)

    def value(self, i):
        kind, k, n = self.rows[i]
        if kind == "uecl":
            return self.uecl_name, self.uecl_logo
        if kind == "game":
            e = self.game.get(k, {})
            return e.get("name", ""), e.get("logo")
        return self.names.get(k, ""), self.logos.get(k)

    def fill(self):
        self.list.blockSignals(True)
        cur = self.list.currentRow()
        self.list.clear()
        for i, (kind, k, n) in enumerate(self.rows):
            name, logo = self.value(i)
            c = self._entries[i]
            variants = any(self._catalog_module.identity({self._catalog_module.E.ROOT: self.emblems}, c, mode)
                           for mode in self._catalog_module.E.MODES) if c.confederation else False
            self.list.addItem((name or n) + ("  *" if name or logo or variants else ""))
        self.list.setCurrentRow(cur)
        self.list.blockSignals(False)

    def keep(self):
        if not 0 <= self.cur < len(self.rows):
            return
        kind, k, n = self.rows[self.cur]
        name = self.name.text().strip()
        name = "" if name == n else name
        logo = self.logo.path if self.logo else None
        if kind == "game":
            e = dict(self.game.get(k) or {})
            e.pop("name", None)
            e.pop("logo", None)
            if name:
                e["name"] = name
            if logo:
                e["logo"] = logo
            if e:
                self.game[k] = e
            else:
                self.game.pop(k, None)
        elif kind == "uecl":
            self.uecl_name, self.uecl_logo = name, logo
        else:
            for d, v in ((self.names, name), (self.logos, logo)):
                if v:
                    d[k] = v
                else:
                    d.pop(k, None)
        c = self._entries[self.cur]
        if c.confederation:
            C = self._catalog_module
            for mode, picture in self.variant_logos.items():
                C.put({C.E.ROOT: self.emblems}, c.path(mode), picture.path)

    def show_row(self, i):
        self.keep()
        self.fill()
        self.cur = i
        if not 0 <= i < len(self.rows):
            return
        kind, k, n = self.rows[i]
        name, logo = self.value(i)
        self.was.setText(_("In the game: %s") % n if kind == "game" else _("Built with the world: %s") % n)
        self.name.setPlaceholderText(n)
        self.name.setText(name)
        if self.logo:
            self.logo.setParent(None)
        self.logo = PictureField(logo, 64, "(the game's own)" if kind == "game" else "(made for you)",
                                 project=self._project)
        self.logo_box.addWidget(self.logo)
        c = self._entries[i]
        for mode, picture in self.variant_logos.items():
            self.variant_form.setRowVisible(picture, bool(c.confederation))
            picture.open_path(self._catalog_module.identity(
                {self._catalog_module.E.ROOT: self.emblems}, c, mode) if c.confederation else None,
                self._project)                                             # the world's copy, as Logo

    def apply_to(self, recipe, commit=True):
        """Only changed fields; reject concurrent edits atomically, just like CUPS."""
        from .cup_editors import CupConflict
        C = self._catalog_module
        if recipe is not self._world_recipe:
            raise CupConflict(_("The active world changed. No competition changes were applied."))
        self.keep()
        proposed = {"edits": {"competitions": self.game}, "ccup_names": self.names,
                    "ccup_logos": self.logos, "uecl_name": self.uecl_name,
                    "uecl_logo": self.uecl_logo, C.E.ROOT: self.emblems}
        patches = []
        for c in self._entries:
            for field in ("name", "logo", *C.E.MODES) if c.confederation else ("name", "logo"):
                before = C.identity(self._baseline, c, field)
                value = C.identity(proposed, c, field)
                if before == value:
                    continue
                current = C.identity(recipe, c, field)
                if current != value and C.fingerprint(recipe, c, field) != C.fingerprint(self._baseline, c, field):
                    raise CupConflict(_("Competition settings changed elsewhere. Your changes are kept; reopen the editor to review them."))
                patches.append((c, field, value))
        if commit:
            for c, field, value in patches:
                C.write_identity(recipe, c, field, value)
        return bool(patches)

    def ok(self):
        from .cup_editors import CupConflict
        try:
            self.apply_to(self._project.recipe, commit=False)
        except CupConflict as exc:
            error(self, "Competition names", str(exc))
            return
        self.accept()


class TrophiesDialog(Dialog):
    """Compatibility wrapper around the shared embedded trophy controls."""

    def __init__(self, parent, project, world_db=None):
        super().__init__(parent, "Trophies")
        from .trophies import TrophyEditor, competition_rows, mapping
        db = world_db if world_db and os.path.exists(os.path.join(world_db, "CompetitionRegulation.bin")) else project.base
        self.editor = TrophyEditor(mapping(project.recipe), competition_rows(db, project.base), long_help=True)
        self.editor.note.setText(_("The world's new cups are listed after its first Build.") if db == project.base else "")
        self.v.insertWidget(0, self.editor, 1)
        self.scroll.hide()
        self.table, self.find = self.editor.table, self.editor.find
        self.b_pick, self.b_clear = self.editor.b_pick, self.editor.b_clear
        self.setMinimumSize(860, 540)

    @property
    def trophies(self):
        return self.editor.trophies

    def fill(self):
        self.editor.fill()

    def current(self):
        return self.editor.current()

    def pick(self):
        self.editor.pick()

    def clear(self):
        self.editor.clear()


class GameEuropeDialog(Dialog):
    """the recipe's game_europe: the European places of the game's own top divisions, in place of
    the shipped ones"""

    def __init__(self, parent, project):
        super().__init__(parent, "European places of the game's leagues")
        self.tops = B.game_europe_tops(project.base)
        try:
            self.wholes = B.game_season_halves(project.base)   # Colombia, the MLS: the whole season
        except (OSError, ValueError):
            self.wholes = {}
        self.modern = modern_conmebol(project)
        self.places = {}
        for k, v in (project.recipe.get("game_europe") or {}).items():
            if str(k).isdigit():
                self.places[int(k)] = [list(e) for e in v]
        self.v.insertWidget(0, hint(_("Tick a league to give it its own places; the others keep the game's. "
                                      "Places past a competition's room go to nobody (the Plan step says so).")))
        body = QHBoxLayout()
        self.list = QListWidget()
        self.list.setFixedWidth(280)
        for rid, name, _n, _s in self.tops:
            self.list.addItem(name)
        body.addWidget(self.list)
        right = QVBoxLayout()
        right.setSpacing(8)
        self.l_name = QLabel("")
        self.l_name.setObjectName("cardtitle")
        right.addWidget(self.l_name)
        self.own = QCheckBox(_("Own places for this league"))
        self.own.toggled.connect(self.toggle)
        right.addWidget(self.own)
        self.l_whose = hint("")
        right.addWidget(self.l_whose)
        self.table = EuropeTable([], 20, tall=True, modern=self.modern)
        self.table.preset.hide()
        right.addWidget(self.table, 1)
        body.addLayout(right, 1)
        self.v.insertLayout(1, body, 1)
        # the counter (pepponeee 29.10.): every place of the world against what each league phase takes
        self.recipe = project.recipe
        self.l_count = hint("")
        self.l_count.setToolTip(_("Places listed for each league phase (yours, the game's leagues', the title "
                                  "holders') / the clubs it takes straight in. The game fills a gap with the next "
                                  "clubs of England, Spain, Italy, Germany and France; places over go to the "
                                  "competition's qualifying, or get none."))
        self.v.insertWidget(2, self.l_count)
        self.cur = -1
        self.table.changed = self.count
        self.scroll.hide()
        self.list.currentRowChanged.connect(self.show_league)
        self.list.setCurrentRow(0)
        self.marks()
        self.count()
        self.setMinimumSize(980, 640)

    def marks(self):
        """a league with places of its own carries a dot in the list"""
        for n, (rid, name, _c, _s) in enumerate(self.tops):
            it = self.list.item(n)
            it.setText(("●  " if rid in self.places else "    ") + name)
            it.setForeground(QBrush(QColor(theme.ACCENT if rid in self.places else theme.TEXT)))

    def whose(self, mine, rid=None, shipped=None):
        if rid in self.wholes:
            # leaguebuilder.game_season_totals, fl26swiss ssum_keep (Vicentico 04.11.2026)
            self.l_whose.setText(_("The whole season: its places go by the tables of %s added together, "
                                   "counted when the last one ends (until then, by the first). Give places "
                                   "here or to one of the tournaments, not both.")
                                 % " + ".join(self.wholes[rid]))
            return
        if mine:
            self.l_whose.setText(_("Your places: they replace the game's for this league."))
            return
        sam = {r: (lib, libq) for r, lib, libq in fl26world.SAM_GAME}
        if not shipped and rid in sam and self.modern:
            # the modern CONMEBOL competitions take the game's Libertadores places away
            # (leaguebuilder.modern_libertadores_recipe)
            self.l_whose.setText(_("With the modern CONMEBOL competitions on, this league has no Libertadores "
                                   "places of the game's. Tick the box above to give it its places."))
        elif not shipped and rid in sam:
            # The game keeps a South American league's vanilla Libertadores places in the exe,
            # not in the access list shown here. They stay untouched until the user opts in.
            self.l_whose.setText(_("The game gives this league its Libertadores places itself: group stage %s, "
                                   "qualifying round %s. They are not in this table. Tick the box above to set "
                                   "your own.") % sam[rid])
        elif not shipped:
            self.l_whose.setText(_("The game gives this league no places in this table. Tick the box above to "
                                   "give it some."))
        else:
            self.l_whose.setText(_("The game's own places, shown for reference. Tick the box above to change them."))

    def keep(self):
        if 0 <= self.cur < len(self.tops) and self.own.isChecked():
            self.places[self.tops[self.cur][0]] = self.table.places()

    def count(self):
        """the counter's line: the game's leagues (their own places or the game's), the new leagues'
        places and the title holders'"""
        if not hasattr(self, "l_count"):
            return
        places = dict(self.places)
        if 0 <= self.cur < len(self.tops) and self.own.isChecked():
            places[self.tops[self.cur][0]] = self.table.places()
        comps = [e[2] for e in fl26world.HOLDERS]
        for rid, _name, _clubs, shipped in self.tops:
            comps += [int(c) for _p, c in (places[rid] if rid in places else shipped)]
        for L in self.recipe.get("leagues") or []:
            comps += [int(c) for _p, c in L.get("europe") or []]
        counts = fl26world.europe_count([c for c in comps if c in fl26world.UEFA_LINE],
                                        bool(self.recipe.get("uecl", True)))
        self.l_count.setText(_("European places: %s") % fl26world.europe_count_text(counts))

    def show_league(self, i):
        self.keep()
        self.cur = i
        if not 0 <= i < len(self.tops):
            return
        rid, name, clubs, shipped = self.tops[i]
        self.l_name.setText(name)
        self.whose(rid in self.places, rid, shipped)
        self.table.set_clubs(clubs)
        mine = rid in self.places
        self.own.blockSignals(True)
        self.own.setChecked(mine)
        self.own.blockSignals(False)
        self.table.set_places(self.places[rid] if mine else shipped)
        self.table.setEnabled(mine)
        self.count()

    def toggle(self, on):
        if not 0 <= self.cur < len(self.tops):
            return
        rid, _name, _clubs, shipped = self.tops[self.cur]
        if on:
            self.places[rid] = self.table.places()
        else:
            self.places.pop(rid, None)
            self.table.set_places(shipped)
        self.table.setEnabled(on)
        self.whose(on, rid, shipped)
        self.marks()
        self.count()

    def ok(self):
        self.keep()
        self.result = {str(r): p for r, p in sorted(self.places.items())}
        self.accept()


class EuropeFirstDialog(Dialog):
    """the recipe's europe_first: clubs picked by hand for the Champions, Europa and Conference
    League phases of a new career's first season (AlexRufolo), and for its AFC Champions League
    (mato 05.11.); a club of a new league ("<league>/<k>") or of the game (its team id)"""
    help = ("Pick the clubs that play the league phase of the Champions League, Europa League and Conference "
            "League in the first season of a new career.\n\n"
            "Your clubs go in first; the game fills the rest of the 36 places as it always does. "
            "With the summer qualifying on, part of the 36 are its winners: clubs past the direct places (28 in the Champions League, 20 in the other two) play the qualifying, from the play-off down. Leave a "
            "competition empty and it is filled the usual way. From the second season on, the European places "
            "of the leagues decide who goes.\n\n"
            "The AFC Champions League column: in the first season the clubs of your Asian leagues have no "
            "places yet, so the game puts its own Asian clubs in. The clubs you pick here take the places "
            "of the game's extra Asian clubs (up to 32); the clubs of the game's own Asian leagues stay.\n\n"
            "A club of the game must play in a league that season. Only a career started after Build gets "
            "these clubs; a career you already play keeps its own.")

    def __init__(self, parent, project):
        super().__init__(parent, "First-season European clubs")
        self.labels, _aliases = Q.club_choices(project.recipe, project.base)
        got = project.recipe.get("europe_first") or {}
        self.picked = [[int(x) if str(x).isdigit() else x for x in got.get(key) or []]
                       for key, _t in B.EUROPE_FIRST]
        self.v.insertWidget(0, hint(_("Clubs for the league phases of a new career's first season. Your clubs "
                                      "go in first, the game fills the rest; from the second season the "
                                      "leagues' European places decide.")))
        body = QHBoxLayout()
        left = QVBoxLayout()
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Club, league or team ID"))
        self.search.textChanged.connect(lambda *_a: self.fill())
        left.addWidget(self.search)
        self.pool = QListWidget()
        self.pool.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.pool.setMinimumWidth(340)
        left.addWidget(self.pool, 1)
        adds = []
        for c, (_key, title) in enumerate(B.EUROPE_FIRST):
            b = QPushButton(_("Add to the %s") % _(title))
            b.clicked.connect(lambda _c=False, c=c: self.add(c))
            adds.append(b)
        for b in adds:
            left.addWidget(b)
        body.addLayout(left, 1)
        self.lists = []
        for c, (_key, title) in enumerate(B.EUROPE_FIRST):
            col = QVBoxLayout()
            col.addWidget(QLabel(_(title)))
            lw = QListWidget()
            lw.setSelectionMode(QAbstractItemView.ExtendedSelection)
            lw.setMinimumWidth(190)
            col.addWidget(lw, 1)
            rem = QPushButton(_("Remove"))
            rem.clicked.connect(lambda _c=False, c=c: self.remove(c))
            col.addWidget(rem)
            self.lists.append(lw)
            body.addLayout(col, 1)
        self.v.insertLayout(1, body, 1)
        self.scroll.hide()
        self.fill()
        self.show_picked()
        self.setMinimumSize(1300, 600)

    def label(self, ref):
        return self.labels.get(ref, str(ref))

    def fill(self):
        q = self.search.text().strip().lower()
        taken = {x for p in self.picked for x in p}
        self.pool.clear()
        for ref, text in sorted(self.labels.items(), key=lambda x: x[1].lower()):
            if ref in taken or (q and q not in text.lower()):
                continue
            it = QListWidgetItem(text)
            it.setData(Qt.UserRole, ref)
            self.pool.addItem(it)

    def show_picked(self):
        for c, lw in enumerate(self.lists):
            lw.clear()
            for ref in self.picked[c]:
                it = QListWidgetItem(self.label(ref))
                it.setData(Qt.UserRole, ref)
                lw.addItem(it)

    def add(self, c):
        refs = [it.data(Qt.UserRole) for it in self.pool.selectedItems()]
        most = B.first_max(B.EUROPE_FIRST[c][0])
        room = most - len(self.picked[c])
        if len(refs) > room:
            error(self, "First-season European clubs", _("It takes %d clubs; %d more fit.") % (most, room))
            refs = refs[:room]
        self.picked[c] += refs
        self.fill()
        self.show_picked()

    def remove(self, c):
        drop = {it.data(Qt.UserRole) for it in self.lists[c].selectedItems()}
        self.picked[c] = [x for x in self.picked[c] if x not in drop]
        self.fill()
        self.show_picked()

    def ok(self):
        self.result = {key: list(p) for (key, _t), p in zip(B.EUROPE_FIRST, self.picked) if p}
        self.accept()


class UefaRankDialog(Dialog):
    """the UEFA key (tools/uefakey.py): the world's European top divisions in order, strongest
    first, and the places the key gives each; OK writes them into the leagues' European places"""

    def __init__(self, parent, project):
        super().__init__(parent, "UEFA ranking")
        self.project = project
        self.fl27 = is_27(getattr(getattr(project, "app", None), "game", None))
        on, off = uefakey.ranked(project.recipe, project.base)
        self.v.insertWidget(0, hint(_("Put the countries in order, strongest first (drag, or Up / Down); untick a "
                                      "league to give it no European place. OK gives every league its places by "
                                      "UEFA's key, like UEFA's access list for 2024-27: the first 30 get places, "
                                      "and the places of missing ranks go to the next clubs of the strongest leagues "
                                      "in turn, so every competition stays full. You can still change any league's "
                                      "places by hand afterwards.")))
        body = QHBoxLayout()
        left = QVBoxLayout()
        self.list = QListWidget()
        self.list.setDragDropMode(QAbstractItemView.InternalMove)
        self.list.setMinimumWidth(300)
        for c, ticked in [(c, True) for c in on] + [(c, False) for c in off]:
            it = QListWidgetItem("%s (%s)" % (c["name"], c["country"]))
            it.setData(Qt.UserRole, c)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if ticked else Qt.Unchecked)
            self.list.addItem(it)
        left.addWidget(self.list, 1)
        up, down, reset = QPushButton(_("Up")), QPushButton(_("Down")), QPushButton(_("UEFA's order"))
        up.clicked.connect(lambda: self.move(-1))
        down.clicked.connect(lambda: self.move(1))
        reset.setToolTip(_("UEFA's association ranking for 2026-27"))
        reset.clicked.connect(self.reset)
        left.addWidget(row(up, down, reset))
        body.addLayout(left)
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        body.addWidget(self.view, 1)
        self.v.insertLayout(1, body, 1)
        self.scroll.hide()
        self.list.model().rowsMoved.connect(self.refresh)
        self.list.itemChanged.connect(self.refresh)
        self.refresh()
        self.setMinimumSize(900, 520)

    def leagues(self):
        items = [self.list.item(i) for i in range(self.list.count())]
        on = [it.data(Qt.UserRole) for it in items if it.checkState() == Qt.Checked]
        off = [it.data(Qt.UserRole) for it in items if it.checkState() != Qt.Checked]
        return on, off

    def move(self, d):
        i = self.list.currentRow()
        j = i + d
        if i < 0 or not 0 <= j < self.list.count():
            return
        it = self.list.takeItem(i)
        self.list.insertItem(j, it)
        self.list.setCurrentRow(j)
        self.refresh()

    def reset(self):
        items = [self.list.takeItem(0) for _i in range(self.list.count())]
        items.sort(key=lambda it: (uefakey.default_rank(it.data(Qt.UserRole)["country"]),
                                   not it.data(Qt.UserRole)["game"], it.data(Qt.UserRole)["name"]))
        for it in items:
            self.list.addItem(it)
        self.refresh()

    def refresh(self, *_a):
        on, off = self.leagues()
        tiers = {}
        _places, _seed, notes = uefakey.assign(on, tiers, fl27=self.fl27)
        lines = [tr(l) for l in uefakey.table(on, tiers)]          # English in uefakey: "log" rules
        lines += ["", _("Not ranked, no European place: %s") % ", ".join(c["name"] for c in off)] if off else []
        lines += [""] + [tr(n) for n in notes] if notes else []
        self.view.setPlainText("\n".join(lines))

    def ok(self):
        on, off = self.leagues()
        self.notes = uefakey.apply(self.project.recipe, on, off, fl27=self.fl27)
        self.accept()


class LeagueOrderDialog(Dialog):
    """the order of the countries in Select Team and the Kick Off list (the recipe's
    country_order, leaguebuilder.country_rank): by continent as the game has it, A-Z, or the
    user's own"""

    MODES = [("continent", "By continent (the game's order)"), ("az", "Every country A-Z"),
             ("custom", "My own order")]

    def __init__(self, parent, project):
        super().__init__(parent, "League order")
        self.project = project
        r = project.recipe
        self.every = [nm for nm, _c in B.order_countries(r, project.base, B.confederations(project.base))]
        want = r.get("country_order")
        mode = "az" if want == "az" else "custom" if isinstance(want, list) and want else "continent"
        self.v.insertWidget(0, hint(_("The order of the countries in Master League's Select Team and in the "
                                      "Kick Off / Edit team list. A country's leagues stay together, top division "
                                      "first. The club competitions, the \"Other\" groups and Classic Teams come "
                                      "after the countries. Germany, the USA and Japan are in the "
                                      "\"Other\" groups of Select Team, so they move only in Kick Off. Build the "
                                      "world again to use the new order.")))
        self.mode = QComboBox()
        for k, text in self.MODES:
            self.mode.addItem(_(text), k)
        self.mode.setCurrentIndex([k for k, _t in self.MODES].index(mode))
        self.list = QListWidget()
        self.list.setDragDropMode(QAbstractItemView.InternalMove)
        self.list.setMinimumWidth(300)
        start = [nm for nm in want if nm in self.every] if mode == "custom" else []
        self.custom = start + [nm for nm in self.every if nm not in start]
        self.up, self.down = QPushButton(_("Up")), QPushButton(_("Down"))
        self.up.clicked.connect(lambda: self.move(-1))
        self.down.clicked.connect(lambda: self.move(1))
        box = QVBoxLayout()
        box.addWidget(row(QLabel(_("Order")), self.mode, "stretch"))
        box.addWidget(self.list, 1)
        box.addWidget(row(self.up, self.down, "stretch"))
        self.v.insertLayout(1, box, 1)
        self.scroll.hide()
        self.mode.currentIndexChanged.connect(self.show_mode)
        self.list.model().rowsMoved.connect(self.keep)
        self.show_mode()
        self.setMinimumSize(420, 560)

    def names(self):
        return [self.list.item(i).text() for i in range(self.list.count())]

    def keep(self, *_a):
        if self.mode.currentData() == "custom":
            self.custom = self.names()

    def show_mode(self, *_a):
        m = self.mode.currentData()
        seq = sorted(self.every, key=str.lower) if m == "az" else self.custom if m == "custom" else self.every
        self.list.clear()
        self.list.addItems(seq)
        own = m == "custom"
        self.list.setDragEnabled(own)
        self.up.setEnabled(own)
        self.down.setEnabled(own)

    def move(self, d):
        i = self.list.currentRow()
        j = i + d
        if i < 0 or not 0 <= j < self.list.count():
            return
        it = self.list.takeItem(i)
        self.list.insertItem(j, it)
        self.list.setCurrentRow(j)
        self.keep()

    def ok(self):
        m = self.mode.currentData()
        self.result = None if m == "continent" else "az" if m == "az" else self.names()
        self.accept()


class GameSeasonsDialog(Dialog):
    """the game's February-December countries that play August-May instead (the recipe's
    game_seasons, leaguebuilder.GAME_SEASONS; Gu 2026-10-07, the J.League from 2026/27)"""

    def __init__(self, parent, project):
        super().__init__(parent, "Seasons of the game's leagues")
        self.project = project
        have = set(B.august_countries(project.recipe))
        self.v.insertWidget(0, hint(_("These countries of the game play February to December. Tick one to "
                                      "make its leagues play August to May, like Europe: the season starts in "
                                      "August, promotion and relegation in summer, its cups on August-May "
                                      "dates, and continental places from the table that ended in May. A "
                                      "division of yours below one of these leagues follows it. Experimental. "
                                      "Build the world again and start a new career to use it.")))
        self.boxes = {}
        box = QVBoxLayout()
        for c in sorted(B.GAME_SEASONS):
            cb = QCheckBox(c)
            cb.setChecked(c in have)
            self.boxes[c] = cb
            box.addWidget(cb)
        box.addStretch(1)
        self.v.insertLayout(1, box, 1)
        self.scroll.hide()
        self.setMinimumSize(420, 340)

    def ok(self):
        self.result = [c for c, cb in self.boxes.items() if cb.isChecked()]
        self.accept()


class ConmebolAssociationsDialog(Dialog):
    """Dynamic CONMEBOL sources for countries that have no playable top division in this world.

    The recipe remains {country: [[rank, competition], ...]}; a rank is resolved to a real club
    at runtime, never to a team id stored by Mod Studio.
    """

    def __init__(self, parent, project):
        super().__init__(parent, "CONMEBOL countries without a league")
        ids = B.country_ids(project.base)
        conf = B.confederations(project.base)
        game = B.game_top_division_countries(project.base)
        ours = {L.get("country") for L in project.recipe.get("leagues") or []
                if L.get("above") in (None, "") and not L.get("others") and not L.get("exhibition")}
        self.names = {i: n for n, i in ids}
        self.assocs = []
        for name, country in ids:
            if conf.get(country) != 4 or country in game or name in ours:
                continue
            try:
                capacity = B.association_club_capacity(project.base, country)
            except (OSError, ValueError):
                capacity = 0
            self.assocs.append((country, name, capacity))
        self.assocs.sort(key=lambda x: x[1].lower())

        by_name = {n.lower(): i for n, i in ids}
        self.places = {}
        for key, rows in (project.recipe.get("conmebol_associations") or {}).items():
            country = int(key) if str(key).strip().isdigit() else by_name.get(str(key).strip().lower())
            if country in {a[0] for a in self.assocs}:
                self.places[country] = [list(e) for e in (rows or [])]

        self.v.insertWidget(0, hint(_(
            "Places for South American countries that have no league in this world: the country's clubs of "
            "Other Latin American teams, ranked when the season starts. They count with the leagues' places "
            "towards the field the modern CONMEBOL competitions need; no country has to have any. A rank the "
            "country has no club for stays empty, it is not given to another country.")))
        body = QHBoxLayout()
        self.list = QListWidget()
        self.list.setFixedWidth(320)
        for _country, name, capacity in self.assocs:
            self.list.addItem("%s  (%s)" % (name, _("%d clubs") % capacity))
        body.addWidget(self.list)
        right = QVBoxLayout()
        self.l_name = QLabel("")
        self.l_name.setObjectName("cardtitle")
        right.addWidget(self.l_name)
        self.own = QCheckBox(_("Own places for this association"))
        self.own.toggled.connect(self.toggle)
        right.addWidget(self.own)
        self.l_whose = hint("")
        right.addWidget(self.l_whose)
        allowed_ids = {3, 9} | set(fl26world.CONMEBOL_STAGE_IDS)
        allowed = [(c, n) for c, n in fl26world.COMPETITIONS if c in allowed_ids]
        self.table = EuropeTable([], B.FINAL_ASSOC_RANK, tall=True, competitions=allowed,
                                 cup_winner=False, position_label="Association rank", modern=True)
        self.table.preset.hide()
        right.addWidget(self.table, 1)
        body.addLayout(right, 1)
        self.v.insertLayout(1, body, 1)
        self.scroll.hide()
        self.cur = -1
        self.list.currentRowChanged.connect(self.show_assoc)
        if self.assocs:
            self.list.setCurrentRow(0)
        else:
            self.own.setEnabled(False)
            self.table.setEnabled(False)
            self.l_whose.setText(_("Every South American country has a league in this world."))
        self.marks()
        self.setMinimumSize(980, 640)

    def marks(self):
        for n, (country, name, capacity) in enumerate(self.assocs):
            it = self.list.item(n)
            it.setText(("●  " if country in self.places else "    ") +
                       "%s  (%s)" % (name, _("%d clubs") % capacity))
            it.setForeground(QBrush(QColor(theme.ACCENT if country in self.places else theme.TEXT)))

    def keep(self):
        if 0 <= self.cur < len(self.assocs) and self.own.isChecked():
            self.places[self.assocs[self.cur][0]] = self.table.places()

    def show_assoc(self, i):
        self.keep()
        self.cur = i
        if not 0 <= i < len(self.assocs):
            return
        country, name, capacity = self.assocs[i]
        self.l_name.setText(name)
        mine = country in self.places
        self.own.blockSignals(True)
        self.own.setChecked(mine)
        self.own.blockSignals(False)
        self.table.set_places(self.places[country] if mine else [])
        self.table.setEnabled(mine)
        self.l_whose.setText(_("This country has %d clubs of the game that can play. A rank past them stays "
                               "empty.") % capacity)

    def toggle(self, on):
        if not 0 <= self.cur < len(self.assocs):
            return
        country, _name, _capacity = self.assocs[self.cur]
        if on:
            self.places[country] = self.table.places()
        else:
            self.places.pop(country, None)
            self.table.set_places([])
        self.table.setEnabled(on)
        self.marks()

    def ok(self):
        self.keep()
        self.result = {self.names[c]: p for c, p in sorted(self.places.items(), key=lambda kv: self.names[kv[0]].lower())
                       if p}
        self.accept()


class SouthAmericaDialog(Dialog):
    """GitHub #71: every South American league's Libertadores, qualifying and Copa Sudamericana
    places, the game's leagues and the world's own, as Check the plan lists them; and the switch
    for the modern CONMEBOL competitions (PR #146, vmardonesdev): Libertadores qualifying in three
    phases, a Copa Sudamericana with a first stage and a play-off, the Recopa Sudamericana. Off, a
    world builds the classic competitions exactly as before 0.2.5 (review of #146: a world with
    Libertadores places became a modern one Build refused). A place only the modern ones have
    keeps them on; switching them off takes such places out, after asking"""
    help = ("Modern CONMEBOL competitions off (every world before 0.2.5): the game's Copa Libertadores "
            "with its qualifying round, and a Copa Sudamericana of 32 clubs in eight groups when leagues have "
            "places in it. The list shows who goes where.\n\n"
            "On: Libertadores qualifying in three phases (phase 1: 6 clubs, phase 2: 13 clubs and the three "
            "phase-1 winners, phase 3: the eight phase-2 winners), a Copa Sudamericana with a first stage of "
            "32 clubs and a play-off after the groups, and the Recopa Sudamericana in February. The game's "
            "South American leagues then have no Libertadores places of their own: give them theirs in "
            "European places of the game's leagues. Build wants the whole field: 26 Libertadores group places, "
            "13 in phase 2, 6 in phase 1, 12 Sudamericana group places and 32 in its first stage, from any "
            "South American leagues you like.\n\n"
            "Switching them off takes out the places only they have; Libertadores, qualifying and Sudamericana "
            "places stay.")

    def __init__(self, parent, project):
        super().__init__(parent, "South American places")
        self.project = project
        self.v.insertWidget(0, hint(_("Which positions go to the Copa Libertadores, its qualifying round and the "
                                      "Copa Sudamericana, for the game's South American leagues and yours. The "
                                      "game's Libertadores places are its own; the Copa Sudamericana is built by "
                                      "Mod Studio, your leagues' places first, then the game's leagues in turn.")))
        self.modern = QCheckBox(_("Modern CONMEBOL competitions"))
        self.modern.setToolTip(_("Libertadores qualifying in three phases, a Copa Sudamericana with a first stage "
                                 "and a play-off, and the Recopa Sudamericana. Off: the classic competitions, "
                                 "as every world before 0.2.5 has them"))
        self.modern.setChecked(modern_conmebol(project))
        self.modern.toggled.connect(self.show_places)
        self.v.insertWidget(1, self.modern)
        self.mdays = QLineEdit("; ".join("%s=%s" % (k, ",".join(str(d) for d in v))
                                         for k, v in (project.recipe.get("conmebol_days") or {}).items()))
        self.mdays.setPlaceholderText("sudamericana_playoff=144,161")
        self.v.insertWidget(2, row(QLabel(_("Days by hand")), self.mdays, helpmark(
            "The modern competitions' days, any of them: libertadores_1 (phase 1, two legs, default 6,13), "
            "libertadores_2 (phase 2, two legs, default 18,25), sudamericana_first (the first stage, one match, "
            "default 40), sudamericana_playoff (the play-off after the groups, two legs, default 146,153). A league "
            "playing February to December with Apertura and Clausura is laid clear of them; Build notes a day of "
            "one of them that comes a day or less from a day of such a league.")))
        self.view = QPlainTextEdit()
        self.view.setReadOnly(True)
        self.v.insertWidget(3, self.view, 1)
        self.scroll.hide()
        self.show_places()
        self.setMinimumSize(900, 500)

    def show_places(self, _on=None):
        self.view.setPlainText("\n".join(self.modern_lines() if self.modern.isChecked() else self.classic_lines()))

    def classic_lines(self):
        own, names, clubs = [], {}, {}
        for L in self.project.recipe["leagues"]:
            n = L.get("name") or "?"
            names[n], clubs[n] = n, L.get("clubs") or 0
            for pos, comp in L.get("europe") or []:
                own.append(("", 0, comp, n) if pos == B.CUP_WINNER else (n, pos, comp, 0))
        cups, _notes = B.ccup_plan(own, clubs)
        # the builder's lines are English (the command line prints them); the language file's
        # "log" rules put them in the user's language, as the Build log's
        return [tr(l)[4:] for l in B.samerica_lines(own, names, cups)[1:]]

    def modern_lines(self):
        """the places of the modern competitions, counted against the field Build wants"""
        project = self.project
        recipe = dict(project.recipe, conmebol=B.CONMEBOL_MODERN)
        try:
            effective = B.modern_libertadores_recipe(recipe, project.base)
            gtops = {rid: name for rid, name, _clubs, _shipped in B.game_europe_tops(project.base)}
        except (OSError, ValueError, B.BuildError):
            effective, gtops = recipe, {}
        names = dict(continental_place_choices(fl26world.COMPETITIONS, True))
        modern_ids = {3, 9, fl26world.LIB_F1, fl26world.LIB_F2, fl26world.LIB_F3, fl26world.SUD_FIRST}
        rows = []

        def add(source, pos, comp, kind="position"):
            try:
                pos, comp = int(pos), int(comp)
            except (TypeError, ValueError):
                return
            if comp in modern_ids or comp == 4:
                rows.append((source, pos, comp, kind))

        for L in recipe.get("leagues") or []:
            if project.confeds.get(L.get("country")) != 4:
                continue
            for pos, comp in L.get("europe") or []:
                add(L.get("name") or "?", pos, comp)
        for key, places in (effective.get("game_europe") or {}).items():
            if not str(key).isdigit():
                continue
            source = gtops.get(int(key), _("regulation %d") % int(key))
            for pos, comp in places or []:
                add(source, pos, comp)
        for country, places in (effective.get("conmebol_associations") or {}).items():
            for pos, comp in places or []:
                add(_("%s (country without a league)") % country, pos, comp, "rank")

        counts = {c: 0 for c in (3, fl26world.LIB_F1, fl26world.LIB_F2, fl26world.LIB_F3, 9, fl26world.SUD_FIRST)}
        legacy = 0
        for _source, _pos, comp, _kind in rows:
            if comp in counts:
                counts[comp] += 1
            elif comp == 4:
                legacy += 1
        expected = (
            (3, 26, _("Libertadores groups")),
            (fl26world.LIB_F2, 13, _("Libertadores phase 2")),
            (fl26world.LIB_F1, 6, _("Libertadores phase 1")),
            (fl26world.LIB_F3, 0, _("Libertadores phase 3 (only the phase-2 winners)")),
            (9, 12, _("Copa Sudamericana groups")),
            (fl26world.SUD_FIRST, 32, _("Copa Sudamericana first stage")),
        )
        complete = not legacy and all(counts[c] == want for c, want, _label in expected)
        lines = [_("The field is complete: Build can make the modern competitions.") if complete
                 else _("The field is not complete yet: Build refuses the world until it is."), "",
                 _("Places, of the ones the modern competitions need:")]
        for comp, want, label in expected:
            got = counts[comp]
            lines.append("  %s: %d / %d  %s" % (label, got, want, _("OK") if got == want else _("CHECK")))
        if legacy:
            lines += ["", _("Places in Libertadores qualifying: %d  CHECK") % legacy,
                      _("The modern competitions have no such round: use phase 1 or phase 2 instead.")]
        lines += ["", _("Filled by the competitions themselves, not by places:"),
                  "  " + _("Libertadores phase 2 winners -> phase 3"),
                  "  " + _("Libertadores phase 3 winners -> Libertadores groups"),
                  "  " + _("Libertadores phase 3 losers -> Sudamericana groups"),
                  "  " + _("Libertadores and Sudamericana winners -> the Recopa Sudamericana")]
        if rows:
            lines += ["", _("Places:")]
            by_source = {}
            for source, pos, comp, kind in rows:
                by_source.setdefault(source, []).append((pos, comp, kind))
            for source in sorted(by_source, key=str.lower):
                lines.append(source + ":")
                for pos, comp, kind in sorted(by_source[source], key=lambda e: (e[0] == B.CUP_WINNER, e[0], e[1])):
                    where = (_("cup winner") if pos == B.CUP_WINNER and kind == "position" else
                             _("rank %d") % pos if kind == "rank" else _("position %d") % pos)
                    label = _(names.get(comp) or dict(fl26world.COMPETITIONS).get(comp) or str(comp))
                    lines.append("  %s -> %s" % (where, label))
        return lines

    def days_value(self):
        """the recipe's "conmebol_days" from the field: "piece=day,day; ..." (ValueError otherwise)"""
        out = {}
        for part in self.mdays.text().replace("\n", ";").split(";"):
            if not part.strip():
                continue
            k, eq, v = part.partition("=")
            k = k.strip().lower()
            if not eq or k not in B.CONMEBOL_DAYS:
                raise ValueError(part)
            out[k] = [int(x) for x in v.replace(" ", "").split(",") if x]
        return out

    def ok(self):
        r = self.project.recipe
        on = self.modern.isChecked()
        try:
            days = self.days_value()
            if days:
                if not on:
                    raise B.BuildError("modern")
                B.conmebol_days({"conmebol_days": days})
        except (ValueError, B.BuildError) as e:
            error(self, "South American places", _("Days by hand: %s") % (
                _("they are the days of the modern CONMEBOL competitions") if str(e) == "modern" else str(e)))
            return
        changed = set_modern_mode(r, on, lambda n: ask(self, "South American places", _(MODERN_WARNING) % n))
        if changed is None:
            return
        if days != (r.get("conmebol_days") or {}):
            if days:
                r["conmebol_days"] = days
            else:
                r.pop("conmebol_days", None)
            changed = True
        if changed:
            self.project.touch()
        self.accept()


class GameCupsDialog(Dialog):
    """Compatibility wrapper; the page and dialog use the same editor and serialization."""
    def __init__(self, parent, project):
        super().__init__(parent, "Cups of the game's countries")
        from .cup_editors import GameCupsEditor
        self.editor = GameCupsEditor(self, project)
        self.v.insertWidget(0, self.editor, 1)
        self.scroll.hide()
        self.cups = []
        self.resize(1050, 580)

    def ok(self):
        self.cups = self.editor.value()
        self.accept()


class OurCupsDialog(Dialog):
    def __init__(self, parent, project):
        super().__init__(parent, "Cups of our countries")
        from .cup_editors import OurCupsEditor
        self.editor = OurCupsEditor(self, project)
        self.v.insertWidget(0, self.editor, 1)
        self.scroll.hide()
        self.resize(1050, 580)

    def ok(self):
        self.editor.apply(self.editor.project.recipe)
        self.accept()


class PasteDialog(Dialog):
    def __init__(self, parent, lines, title="Paste club names", instruction="One club per line, in order."):
        super().__init__(parent, title)
        self.v.insertWidget(0, QLabel(_(instruction)))
        self.text = QPlainTextEdit("\n".join(lines))
        self.text.setMinimumSize(360, 380)
        self.v.insertWidget(1, self.text)
        self.result = None

    def ok(self):
        r = [x.strip() for x in self.text.toPlainText().splitlines()]
        while r and not r[-1]:
            r.pop()
        self.result = r
        self.accept()


class PasteClubFieldDialog(PasteDialog):
    """An exact list: blank rows keep their place and clear the corresponding override."""

    def __init__(self, parent, lines, manager=False, original_count=0):
        self.manager = manager
        self.count = len(lines)
        self.title = "Paste manager names" if manager else "Paste short names"
        super().__init__(parent, [], self.title, "One value per line, in displayed club order. Blank = default.")
        self.include_original = None
        if original_count:
            self.include_original = QCheckBox(_("Include original game clubs"))
            self.v.insertWidget(1, self.include_original)
            self.expected = QLabel()
            self.v.insertWidget(2, self.expected)

            def update_count():
                self.count = len(lines) if self.include_original.isChecked() else len(lines) - original_count
                self.expected.setText(_("Expected manager names: %d" if manager else
                                        "Expected short names: %d") % self.count)

            self.include_original.toggled.connect(update_count)
            update_count()

    def ok(self):
        text = self.text.toPlainText()
        rows = [x.strip() for x in text.split("\n")] if text else []
        # Accept a final line ending from the clipboard, without dropping blank club rows.
        if len(rows) == self.count + 1 and not rows[-1]:
            rows.pop()
        if len(rows) != self.count:
            error(self, self.title, _("%d values for %d clubs: enter exactly one value per club.")
                  % (len(rows), self.count))
            return
        for i, value in enumerate(rows):
            if self.manager:
                problem = B.mkcoaches.name_problem(value)
                valid = problem is None
                problem = _(problem) if problem else ""
            else:
                valid = (not value or (len(value) <= 3 and all(c.isalnum() for c in value)
                                       and bool(B.short_name(value)) and len(B.ascii_letters(value)) <= 3))
                problem = _("Short names take up to three letters or digits only.")
            if not valid:
                error(self, self.title, _("Line %d: %s") % (i + 1, problem))
                return
        self.result = rows if self.manager else [B.short_name(x) for x in rows]
        self.accept()


class BuilderPage(Page):
    """a League Builder page: a banner and a button when the game's tables are not there"""

    def __init__(self, app):
        super().__init__(app)
        self.project = app.project
        self.project.tables_changed.connect(self._tables)

    def need_tables(self, offer=False):
        """True when there are no game tables; offer: also ask to open Settings (an action that needs them)"""
        if self.project.base is None:
            self.say(_("The game's tables are not unpacked yet. Mod Studio does it by itself when it starts; "
                       "you can also do it in Settings > Unpack the game's tables."), "warn")
            if offer and ask(self, "Game tables", _(
                    "Mod Studio has no game tables on this PC yet (the game's list of clubs, leagues and "
                    "players). It needs them once on every PC, and again after a game update.\n\n"
                    "Open Settings and click \"Unpack the game's tables\" now?")):
                self.app.open_page("Settings")
            return True
        return False

    def _tables(self):
        if self.project.base is not None:
            self.say("")
        self.refresh()


class NewLeagues(BuilderPage):
    title = "New leagues"
    hint = ("Leagues to add to the game. Each gets its clubs at once, with full squads and a manager; "
            "name them on the Clubs page, change their players on the Players page, then Build.")
    help = ("What the buttons do:\n"
            "- Add league: a new league; its clubs are made for you.\n"
            "- Add lower tier: a league one division below the selected one, with promotion and relegation "
            "between the two.\n"
            "- Edit / Remove: change or delete the selected league. Ctrl+click, Shift+click or Ctrl+A picks "
            "several leagues, and Remove (or the Delete key) deletes them together.\n"
            "- Pre-season cups: small friendly tournaments of 4 or 8 clubs in July.\n"
            "- Cups of the game's countries: a league cup (like the Carabao Cup) for the game's own leagues, "
            "and a super cup where the game has none.\n"
            "- European places of the game's leagues: which positions of the Premier League, LaLiga ... go to "
            "which European competition.\n"
            "- First-season European clubs: pick by hand who plays the Champions, Europa and Conference "
            "League in a new career's first season.\n"
            "- UEFA ranking: put the European countries in order and every league gets its European places by "
            "UEFA's rules.\n"
            "- South American places: shows who goes to the Libertadores and the Copa Sudamericana, and "
            "switches the modern CONMEBOL competitions on or off (Libertadores phases, Sudamericana first "
            "stage, Recopa).\n"
            "- CONMEBOL countries without a league: with the modern competitions, places for South American "
            "countries that have no league in the world.\n"
            "- Competition names: new names and logos for cups and continental competitions.\n"
            "- League order: the order of the countries in Select Team and Kick Off -- by continent, A-Z "
            "or your own.\n"
            "- Seasons of the game's leagues: Japan, China, Brazil, Chile or Saudi Arabia August to May "
            "(experimental).\n"
            "- Regions of a country: counties or regions for regional groups; each group covers some, each "
            "club has one, and a relegated club goes to the group of its region.\n"
            "- World name: the folder the world is built into.")

    zip_notice = True       # B487c: Make it editable... does not carry these changes (ui.Page)

    def __init__(self, app):
        super().__init__(app)
        self.action("Add league", self.add, "primary")
        self.action("Add lower tier", self.add_lower, tip="A new league one division below the selected one: "
                    "same country, clubs and format, with promotion and relegation between the two")
        self.action("Edit", lambda: self.edit())     # clicked() hands in a bool (D2 09.12.: "'bool' object is not callable")
        self.action("Remove", self.remove, "danger", tip="Several leagues at once: Ctrl+click or Shift+click "
                    "them (Ctrl+A for all), then Remove or the Delete key")
        self.action("Pre-season cups", self.preseason, tip="Friendly knockouts of 4 or 8 invited clubs in "
                    "July, before the season")
        self.action("Cups of the game's countries", self.game_cups, tip="A league cup (the Carabao Cup) for "
                    "leagues of the game, and a super cup where the game has none")
        self.action("European places of the game's leagues", self.game_europe, tip="Which positions of the "
                    "Premier League, LaLiga ... go to which European competition, in place of the game's list")
        self.action("First-season European clubs", self.europe_first, tip="Pick by hand the clubs of the "
                    "Champions, Europa and Conference League in a new career's first season")
        self.action("UEFA ranking", self.uefa_rank, tip="Put the European countries in order and every league "
                    "gets its European places by UEFA's key")
        self.action("South American places", self.samerica, tip="Which positions of every South American "
                    "league, the game's and yours, go to the Libertadores, its qualifying and the Sudamericana; "
                    "and the modern CONMEBOL competitions on or off")
        self.action("CONMEBOL countries without a league", self.conmebol_associations,
                    tip="With the modern CONMEBOL competitions: places for South American countries that have no "
                    "league in this world")
        self.action("Club World Cup", self.club_world_cup, tip="The Club World Cup with 32 clubs every few "
                    "years, and the old one kept as the Intercontinental Cup")
        self.action("Competition names", self.competition_names, tip="New names and logos for the cups and "
                    "continental competitions of the game, and for the continental cups the world builds")
        self.action("Trophies", self.trophies, tip="A trophy folder of your own for a competition: FL26's "
                    "Entrance.lua shows it in the game")
        self.action("League order", self.league_order, tip="The order of the countries in Select Team and the "
                    "Kick Off list: by continent as the game has it, A-Z, or your own")
        self.action("Regions of a country", self.edit_zones, tip="The regions of a country (Hungary's counties): "
                    "a group of a division covers some, every club has one, and relegated clubs go to the group "
                    "of their region")
        self.action("Seasons of the game's leagues", self.game_seasons, tip="Experimental: the game's "
                    "February-December leagues (Japan, China, Brazil, Chile, Saudi Arabia) August to May")
        # 0.2.4: thirteen buttons do not fit next to the title; they go under it and wrap
        from ..ui import FlowLayout
        flow_w = QWidget()
        flow = FlowLayout(flow_w)
        buttons = [self.actions.itemAt(i).widget() for i in range(self.actions.count())]
        for w in buttons:
            if isinstance(w, QPushButton):
                self.actions.removeWidget(w)
                flow.addWidget(w)
        self.outer.insertWidget(1, flow_w)
        top = QHBoxLayout()
        top.addWidget(QLabel(_("World name")))
        self.world = QLineEdit()
        self.world.setFixedWidth(240)
        self.world.editingFinished.connect(self.set_world)
        top.addWidget(self.world)
        top.addWidget(hint(_("the folder your leagues are built into; it must start with _FL26")))
        top.addStretch(1)
        for text, d in (("Move up", -1), ("Move down", 1)):
            b = QPushButton(_(text))
            b.clicked.connect(lambda _c=False, d=d: self.move(d))
            top.addWidget(b)
        self.outer.addLayout(top)
        self.tree = QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setIconSize(QSize(28, 28))
        # the order and where each league shows in Select Team (GitHub #101, victormican: "to test the
        # limits and the order")
        self.tree.setHeaderLabels([_("League"), _("League ID"), _("Country"), _("Clubs"), _("Format"),
                                   _("Division"), _("Up / down"), _("Europe"), _("Players changed"), "#",
                                   _("Select Team")])
        self.tree.headerItem().setToolTip(1, _("The league's competition id in the game (the one its logo "
                                               "file uses), given at Build"))
        self.tree.headerItem().setToolTip(9, _("The league's place in the order (Move up / Move down): the first "
                                               "ones get a place in Select Team"))
        self.tree.headerItem().setToolTip(10, _("Where the last Build put the league in Select Team. Pick a group "
                                                "of the game's here and the league takes its place"))
        for c, w in enumerate((240, 80, 150, 60, 170, 230, 80, 150, 110, 40)):
            self.tree.setColumnWidth(c, w)
        self.tree.header().moveSection(9, 0)        # "#" shown first, as asked
        self.tree.itemDoubleClicked.connect(lambda *a: self.edit())
        # several leagues at once: Ctrl+click, Shift+click, Ctrl+A, then Remove or Delete
        # (I know?, 2026-10-04: "can u do ctrl+a so i dont have to delete all of them one by one")
        self.tree.setSelectionMode(QAbstractItemView.ExtendedSelection)
        QShortcut(QKeySequence.Delete, self.tree, self.remove, context=Qt.WidgetShortcut)
        self.outer.addWidget(self.tree, 1)
        self.foot = hint("")
        self.outer.addWidget(self.foot)
        # (the world's name at once: Build reads it from here, set_world)
        self.project.changed.connect(self.on_change(
            self.refresh, now=lambda: self.world.setText(self.project.recipe.get("world", ""))))

    def shown(self):
        self.need_tables()
        self.refresh()

    def plan_read(self):
        """the world's plan came in (built_plan then=, B480): its ids and places shown"""
        if self.isVisible():
            self.refresh()

    def set_world(self):
        w = self.world.text().strip()
        if w != self.project.recipe.get("world"):
            # B295 (pepponeee98 30.10.): this field took "_FL26MyWorld 1.4B", which Rename world
            # refuses -- the same rules for a name here
            from .. import worlds as WL
            why = WL.name_form(w)
            if not why and self.project.copy_taken(w):
                # B399: the next autosave would go into that other world's recipe copy
                why = _("Mod Studio keeps the recipe of another world called %s. Pick another name.") % w
            if why:
                self.say(why, "err")
                self.world.setText(self.project.recipe.get("world", ""))
                return
            self.project.recipe["world"] = w
            self.project.touch()

    def refresh(self):
        r = self.project.recipe
        self.world.setText(r.get("world", ""))
        cur = self.selected()
        # antonimus_ 25.11.2026: after Remove the list jumped back to its top -- it stays where it was
        top = self.tree.verticalScrollBar().value()
        self.tree.clear()
        items, boxes = [], []
        names = dict(self.project.parents)
        pl = self.project.players()
        plan = built_plan(self.app.game, r.get("world"), then=self.plan_read)
        order = [L["name"] for L in r["leagues"] if not L.get("others")]
        was = [p.get("name") for p in (plan or {}).get("leagues") or []]
        for i, L in enumerate(r["leagues"]):
            up = L.get("above")
            div = _("top") if up in (None, "") else _("below %s") % (names.get(up, up) if isinstance(up, int) else up)
            t = tier_of(self.project, up)
            if t:
                div = "%d  (%s)" % (t, div)
            n = sum(changed_players(pl.get("%s/%d" % (L["name"], k)), L.get("newlife")) for k in range(L.get("clubs", 0)))
            b = built_league(self.app.game, r.get("world"), L, plan or {})
            # A league the last Build did not make has no id yet, and is not in the game either
            # (Amir, 2026-09-28: a second division added after the build, blank id, "the game
            # reads only the first league"). Say so rather than leave the cell empty.
            cid = str(b["cid"]) if b.get("cid") is not None else (_("not built yet") if plan else "")
            fmt = fmt_text(L)
            if L.get("others"):              # clubs in no league: no competition, no id, no division
                cid, div, fmt = "", _("no league"), others_labels().get(L["others"], L["others"])
            num, seen = ("", others_labels().get(L["others"], L["others"])) if L.get("others") else                 (str(order.index(L["name"]) + 1), select_team_text(L, b, plan))
            # B161 (vmican 19.10.): a league renamed since the last Build is found under the name it
            # was built as (b), not under its new one -- was.index(new name) raised here, and with it
            # Remove, Edit and Add lower tier on the Leagues page did nothing for every league
            if seen and b and b.get("name") in was and was.index(b["name"]) != order.index(L["name"]):
                seen += "  *"                 # the order changed since: the next Build may move it
            it = QTreeWidgetItem([L["name"], cid,
                                  L.get("country", ""), str(L.get("clubs", "")), fmt, div,
                                  str(L.get("exchange", 3)) if up not in (None, "") else "", europe_text(L, is_27(self.app.game)),
                                  str(n) if n else "", num, seen])
            if seen.endswith("*"):
                it.setToolTip(10, _("The order changed since the last Build: Build again to see where it goes."))
            if b.get("rid") is not None:
                it.setToolTip(1, _("competition %s, regulation %s") % (b.get("cid"), b["rid"]))
            elif plan and not L.get("others"):
                it.setToolTip(1, _("Added or renamed since the last Build: press Build to put it in the game."))
            pm = pixmap(L.get("logo"), 28)
            if pm:
                it.setIcon(0, pm)
            it.setData(0, Qt.UserRole, i)
            items.append(it)
            if not L.get("others") and not L.get("exhibition"):
                def box(it=it, L=L, seen=seen, b=b):
                    self.tree.setItemWidget(it, 10, place_box(self, L, seen, b))
                    it.setText(10, "")
                boxes.append(box)
        # all the rows at once (one by one a row cost 12 ms: 3.7 s for 317 leagues), then the
        # combos: the rows on screen now, the rest while the window goes on answering
        self.tree.addTopLevelItems(items)
        in_steps(self, "places", boxes)
        n = self.tree.topLevelItemCount()
        if cur is not None and n:
            # the row a removed league was on: the next league, or the last one
            self.tree.setCurrentItem(self.tree.topLevelItem(min(cur, n - 1)))
        self.tree.verticalScrollBar().setValue(top)
        clubs = sum(B.new_club_count(L) for L in r["leagues"])
        self.foot.setText(_("%d new leagues, %d new clubs.") % (len(r["leagues"]), clubs)
                          + ("   " + _("Saved in: %s") % self.project.path if self.project.path else ""))

    _pick = None            # the league (recipe index) a button of the Leagues page is for (on_ours)

    def selected(self):
        if self._pick is not None:
            return self._pick
        it = self.tree.currentItem()
        return it.data(0, Qt.UserRole) if it else None

    def add(self):
        if self.need_tables(True):
            return
        d = LeagueDialog(self, self.project)
        if d.finish():
            self.project.recipe["leagues"].append(d.league)
            self.project.touch()

    def add_lower(self):
        """a league under the selected one, filled in from it: only the name is left to give"""
        if self.need_tables(True):
            return
        i = self.selected()
        if i is None:
            self.say(_("Select the league the new one goes under, then Add lower tier. To go under one of "
                       "the game's own leagues, use Add league and pick it at Division."), "warn")
            return
        up = self.project.recipe["leagues"][i]
        if up.get("others"):
            self.say(_("%s is clubs in no league: nothing goes under it.") % up["name"], "warn")
            return
        new = {"country": up.get("country", ""), "clubs": up.get("clubs", 12), "legs": up.get("legs", 2),
               "above": up["name"], "exchange": up.get("exchange", 3)}
        if up.get("split"):
            new["split"] = dict(up["split"])
        d = LeagueDialog(self, self.project, new=new, title=_("League below %s") % up["name"])
        d.name.setFocus()
        if d.finish():
            leagues = self.project.recipe["leagues"]
            at = i + 1                       # after the league above and the ones already under it
            while at < len(leagues) and self._under(leagues[at], up["name"]):
                at += 1
            leagues.insert(at, d.league)
            self.project.touch()
            self.tree.setCurrentItem(self.tree.topLevelItem(at))

    def _under(self, L, name, seen=()):
        up = L.get("above")
        if up == name:
            return True
        for x in self.project.recipe["leagues"]:
            if x["name"] == up and up not in seen:
                return self._under(x, name, seen + (up,))
        return False

    def edit(self, visible_order=None, select=None):
        if not callable(visible_order):     # a signal's bool, never an order
            visible_order = select = None
        i = self.selected()
        section = None
        while i is not None:
            leagues = self.project.recipe["leagues"]
            original = leagues[i]
            dialog = LeagueDialog(self, self.project, original)
            if visible_order is not None:
                order = visible_order()
            elif isinstance(getattr(self, "tree", None), QTreeWidget):
                order = [item.data(0, Qt.UserRole) for n in range(self.tree.topLevelItemCount())
                         if not (item := self.tree.topLevelItem(n)).isHidden()]
            else:
                order = []
            dialog.league_steps = (None, None)
            if i in order:
                pos = order.index(i)
                dialog.league_steps = (order[pos - 1] if pos else None,
                                       order[pos + 1] if pos + 1 < len(order) else None)
            if section is not None and not dialog.navigation.item(section).isHidden():
                dialog.navigation.setCurrentRow(section)
            accepted = dialog.finish()
            target = getattr(dialog, "next_league", None)
            if target is not None:
                section = dialog.navigation.currentRow()
            if isinstance(dialog, QDialog):
                dialog.deleteLater()
            if not accepted or self.project.recipe["leagues"] is not leagues or i >= len(leagues) or leagues[i] is not original:
                return
            updated = dialog.league
            if updated != original:
                old, n_old = original["name"], original.get("clubs", 0)
                places = N.emptied(self.project.recipe, dict(updated, name=old), n_old)
                release = self.newlife_release() if places else None
                if self.project.recipe["leagues"] is not leagues or i >= len(leagues) or leagues[i] is not original:
                    return
                leagues[i] = updated
                self.project.rename_league(old, updated["name"])
                if updated["clubs"] < n_old:
                    self.project.drop_league(updated["name"], updated["clubs"])
                if places:
                    self.refill_newlife(updated, places, release)
                self.project.touch(separate_undo=True)
            i = target
            if i is not None and select is not None:
                if i not in visible_order():
                    return
                select(i)
            elif i is not None and isinstance(getattr(self, "tree", None), QTreeWidget):
                for n in range(self.tree.topLevelItemCount()):
                    item = self.tree.topLevelItem(n)
                    if item.data(0, Qt.UserRole) == i:
                        self.tree.setCurrentItem(item)
                        self.tree.scrollToItem(item)
                        break

    def newlife_release(self):
        rel = getattr(self.app.pages.get("NewLife"), "rel", None) or getattr(self, "nl_rel", None)
        folder = self.app.settings.get("newlife")
        if rel is None and folder and os.path.isdir(folder) and self.project.base is not None:
            # Load before changing the recipe so the resized league and restored squads share one Undo step.
            loop = QEventLoop()
            self.app.busy(True)

            def done(r):
                nonlocal rel
                self.nl_rel = rel = r
                loop.quit()

            try:
                run_job(lambda progress: N.Release(folder, self.app.game.folder if self.app.game else None), done=done,
                        failed=lambda _tb: loop.quit())
                loop.exec(QEventLoop.ExcludeUserInputEvents)
            finally:
                self.app.busy(False)
        return rel

    def refill_newlife(self, L, places, rel):
        """Restore squads for NewLife clubs brought back by increasing the league size."""
        name = L["name"]
        if rel is None or self.project.base is None:
            self.nl_missing(name, places)
            return
        try:
            info = B.game_info(self.project.base)
        except OSError:
            info = None
        got = N.refill(self.project.recipe, rel, L, places, info)
        if got:
            self.say(_("%d clubs of %s have their NewLife squads again: %s.") % (len(got), name, ", ".join(got)), "ok")
        if len(got) < len(places):
            self.nl_missing(name, N.emptied(self.project.recipe, L, min(places)))

    def nl_missing(self, name, places):
        if places:
            self.say(_("Clubs %s of %s have no squad, so Build gives them numbered players. To get them back, "
                       "remove the league and add it again on the NewLife page.")
                     % (", ".join(str(k + 1) for k in places), name), "warn")

    def remove(self):
        rows = [] if self._pick is not None else sorted({it.data(0, Qt.UserRole) for it in self.tree.selectedItems()})
        if not rows and self.selected() is not None:
            rows = [self.selected()]
        if not rows:
            return
        leagues = self.project.recipe["leagues"]
        names = [leagues[i]["name"] for i in rows]
        q = (_("Remove %s, with its clubs and their player changes?") % names[0] if len(names) == 1 else
             _("Remove these %d leagues, with their clubs and their player changes?") % len(names)
             + "\n\n" + "\n".join(names[:12])
             # 86 names made the box 1594 px tall, Yes and No below the screen (test_dialogs_fit, 17.10.)
             + ("\n" + _("... and %d more") % (len(names) - 12) if len(names) > 12 else ""))
        if ask(self, "Remove", q):
            _removed, changes, effects = plan_league_removal(self.project, names)
            apply_league_removal(self.project, changes)
            if effects.get("conmebol"):                     # B537
                self.say(conmebol_lost_text() + "\n" + "\n".join(effects["conmebol"]), "warn")

    def preseason(self):
        if not self.project.recipe["leagues"]:
            self.say(_("Add a league first: a pre-season cup is hosted by a new league's country."), "warn")
            return
        d = PreseasonDialog(self, self.project)
        if d.finish():
            if d.cups:
                self.project.recipe["preseason_cups"] = d.cups
            else:
                self.project.recipe.pop("preseason_cups", None)
            self.project.touch()

    def competition_ids(self):
        if self.need_tables(True):
            return
        CompetitionIdsDialog(self, self.project).finish()

    def club_world_cup(self):
        # the Club World Cup of 32 and the Intercontinental are in Cups > International now
        self.app.open_page("Cups")
        self.app.page("Cups").show_international()

    def competition_names(self):
        if self.need_tables(True):
            return
        d = CompetitionNamesDialog(self, self.project)
        if d.finish():
            from .cup_editors import CupConflict
            try:
                if d.apply_to(self.project.recipe):
                    self.project.touch()
            except CupConflict as exc:
                error(self, "Competition names", str(exc))

    def trophies(self):
        # Legacy callers share the same embedded editing session.
        self.app.open_page("Trophies")

    def open_qualification(self, conf=2, tool=None):
        """Legacy menu entries now use the same unsaved CUPS editing session."""
        self.app.open_page("Cups")
        cups = self.app.page("Cups")
        if cups.continental_section["editor"] is None:
            cups.shown()
        cups.tabs.setCurrentIndex(2)
        editor = cups.continental_section["editor"]
        editor.confederation.setCurrentIndex(editor.confederation.findData(conf))
        editor.tabs.setCurrentIndex(1)
        editor.qualification_tab(1)
        if tool:
            editor.qualification.open_tool(tool)

    def game_europe(self):
        self.open_qualification()

    def europe_first(self):
        self.open_qualification(2, "first")

    def uefa_rank(self):
        self.open_qualification(2, "preset")

    def conmebol_associations(self):
        self.open_qualification(4)

    def samerica(self):
        self.open_qualification(4)

    def league_order(self):
        if self.need_tables(True):
            return
        d = LeagueOrderDialog(self, self.project)
        if d.finish():
            if d.result:
                self.project.recipe["country_order"] = d.result
            else:
                self.project.recipe.pop("country_order", None)
            self.project.touch()

    def edit_zones(self):
        if self.need_tables(True):
            return
        L = self.project.league(self.selected()) if self.selected() else None
        d = ZonesDialog(self, self.project, (L or {}).get("country", ""))
        if d.finish() and d.result:
            c, zones = d.result
            lost = apply_zones(self.project, c, zones)
            if lost:
                self.say(_("%s's regions are saved; %d leagues or clubs had a region that is no longer in the "
                           "list and lost it.") % (c, lost), "warn")
            else:
                self.say(_("%s has %d regions. Tick a group's regions with Edit, and give clubs theirs on the "
                           "Clubs page (Region).") % (c, len(zones)) if zones else
                         _("%s has no regions now.") % c, "ok")

    def game_seasons(self):
        if self.need_tables(True):
            return
        d = GameSeasonsDialog(self, self.project)
        if d.finish():
            self.project.recipe.pop("saudi_august", None)
            if d.result:
                self.project.recipe["game_seasons"] = d.result
            else:
                self.project.recipe.pop("game_seasons", None)
            self.project.touch()

    def game_cups(self):
        self.app.open_page("Cups")
        self.app.page("Cups").tabs.setCurrentIndex(0)

    def our_cups(self):
        self.app.open_page("Cups")
        self.app.page("Cups").tabs.setCurrentIndex(1)

    def move(self, d):
        i = self.selected()
        L = self.project.recipe["leagues"]
        if i is None or not 0 <= i + d < len(L):
            return
        L[i], L[i + d] = L[i + d], L[i]
        self.project.touch()
        self.tree.setCurrentItem(self.tree.topLevelItem(i + d))

    # ---- recipe files (File menu) ----
    def recipes_dir(self):
        """where Open a world and Save as start: the folder used last, else the open world's own,
        else Documents (0.3.1: with nothing kept yet they started in Mod Studio's own folder, among
        its DLLs -- beta 0.3.1b1)"""
        from PySide6.QtCore import QStandardPaths
        for d in (self.app.settings.get("recipes", ""), os.path.dirname(self.project.path or "")):
            if d and os.path.isdir(d):
                return d
        return QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation) or ""

    def open_recipe(self):
        if self.project.dirty and not ask(self, "Open a world...", _("Unsaved changes are lost. Open anyway?")):
            return
        p, _f = QFileDialog.getOpenFileName(self, _("Open a world..."), self.recipes_dir(),
                                            _("Mod Studio world") + " (*.json)")
        if not p:
            return
        try:
            self.project.open(p)
        except (B.BuildError, ValueError, OSError) as e:
            error(self, "Open a world...", str(e))
            return
        self.app.settings["recipes"] = os.path.dirname(p)
        self.app.settings["last_recipe"] = p
        # 0.2.4: an opened world is usually built next -- the Build tab, not its name and file
        # (exe test 14.10.: Open a world landed on Edit your world, and Build was two clicks away)
        self.app.open_page("Build")

    def save_recipe(self, ask_name=False):
        self.set_world()
        p = self.project.path
        if ask_name or not p:
            p, _f = QFileDialog.getSaveFileName(
                self, _("Save your world as..."),
                os.path.join(self.recipes_dir(), self.project.recipe["world"] + ".json"),
                _("Mod Studio world") + " (*.json)")
            if not p:
                return
        self.project.save(p)
        self.app.settings["recipes"] = os.path.dirname(p)
        self.app.settings["last_recipe"] = p
        self.app.status(_("Your world is saved in %s") % p)

    def new_recipe(self):
        if self.project.dirty and not ask(self, "New world", _("Start a new world? Unsaved changes are lost.")):
            return
        self.project.new()


class NewClubs(BuilderPage):
    title = "New clubs"
    hint = ("The clubs of one of your leagues. Double-click a club to give it a name, crest, stadium and "
            "manager; More has the rest.")
    help = ("The clubs of the league picked at the top. Double-click a club (or Edit club) for its name, short "
            "name, crest, manager, stadium and formation.\n"
            "- Players: change the club's squad.\n"
            "- Club of the game...: put a club the game already has (Al Kuwait, say) in this place instead of a "
            "new club. If it plays somewhere in the game, you pick who takes its old place there.\n"
            "- NewLife club...: put clubs of the NewLife Database, with their squads, in this place and the "
            "places after it (open the NewLife Database on the NewLife page first).\n"
            "- New club here: undo Club of the game; the place gets a new club again. Only on a place a club "
            "of the game took (a new club's place is one already).\n"
            "- Insert club / Remove club: a new club before the selected one, or the selected one out. The "
            "league gets one club more or one less.\n"
            "- Move to another league...: the club goes to another of your new leagues, with its name, crest, "
            "manager and players.\n"
            "- Paste names... / Load names from file...: name every club at once, one name per line, in order.\n"
            "- Order in Select Team...: the order the league's clubs are listed in Select Team (A-Z without it). "
            "FL 2027 only.")

    zip_notice = True       # B487c: Make it editable... does not carry these changes (ui.Page)
    LEAGUE_SETTING = "clubs_last_league"

    def __init__(self, app):
        super().__init__(app)
        self.edit_button = self.action("Edit club", self.edit, "primary")
        self.players_button = self.action("Players", self.players, tip="Change this club's squad")
        self.edit_button.setEnabled(False)
        self.players_button.setEnabled(False)
        self.more_btn = self.more([("Club of the game...", self.game_club,
                    "Put a club the game already has in this place, instead of a new club"),
                   ("NewLife club...", self.newlife_club,
                    "Put clubs of the NewLife Database in this place and the ones after it"), None,
                   ("New club here", self.new_here,
                    "Undo Club of the game: the place a club of the game took gets a new club again"),
                   ("Insert club", lambda: self.shift(1)),
                   ("Remove club", lambda: self.shift(-1)), ("Move to another league...", self.move_club), None,
                   ("Paste names...", self.paste),
                   ("Paste manager names", lambda: self.paste_field(manager=True)),
                   ("Paste short names", self.paste_field),
                   ("Region...", self.set_zone, "The club's region, for regional groups: relegated into them, it "
                    "goes to the group of its region"),
                   ("Paste regions", self.paste_zones, "Every club's region at once, one per line, in the order "
                    "shown; blank = as its league"),
                   ("Parent club...", self.set_parent, "A youth league's club: its senior club, kept for later "
                    "(not used yet)"),
                   ("Paste parent clubs", self.paste_parents, "Every club's parent club at once, one per line, in "
                    "the order shown; blank = none"),
                   ("Load names from file...", self.load_file),
                   ("Import crests...", lambda: import_crests(self)), None,
                   ("Order in Select Team...", self.select_order,
                    "The order of this league's clubs in Select Team (A-Z without it); FL 2027 only")])
        top = QHBoxLayout()
        top.addWidget(QLabel(_("League")))
        self.combo = LeaguePicker()
        self.combo.setMinimumWidth(260)
        self.combo.currentIndexChanged.connect(self.league_changed)
        top.addLayout(self.combo.navigation_layout())
        self.club_search = QLineEdit()
        self.club_search.setPlaceholderText(_("Find a club..."))
        self.club_search.setAccessibleName(_("Find a club..."))
        self.club_search.setClearButtonEnabled(True)
        self.club_search.textChanged.connect(self.filter_table)
        top.addWidget(self.club_search, 1)
        top.addStretch(1)
        self.outer.addLayout(top)
        self.tree = QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setIconSize(QSize(28, 28))
        self.tree.setHeaderLabels(["#", _("Name"), _("Short name"), _("Team ID"), _("Crest"),
                                   _("Players changed"), _("Manager"), _("Region"), _("Parent club")])
        self.tree.headerItem().setToolTip(3, _("The club's id in the game, from the last Build"))
        self.tree.headerItem().setToolTip(7, _("The club's region, for regional groups; grey = its league's"))
        for c, w in enumerate((40, 265, 90, 85, 190, 125, 175, 160, 200)):
            self.tree.setColumnWidth(c, w)
        self.tree.header().moveSection(6, 5)
        # the crest's file name is for modders (in the name's tooltip); the Team ID stays in sight,
        # people map kits and edits by it (0.2.4 hid it too, testers asked where the ids went)
        self.tree.setColumnHidden(4, True)
        self.tree.itemDoubleClicked.connect(lambda *a: self.edit())
        self.tree.currentItemChanged.connect(lambda *a: self.can_new_here())
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(lambda point: copy_team_id_menu(self.tree, point, 3))
        self.outer.addWidget(self.tree, 1)
        self.project.changed.connect(self.on_change(self.refresh))

    def shown(self):
        self.need_tables()
        self.refresh()

    def refresh(self):
        leagues = recipe_league_choices(self.project, lambda name: name)
        settings = _settings_of(self.app)
        previous = self.combo.currentData()
        requested = previous or settings.get(self.LEAGUE_SETTING)
        self.combo.set_choices(leagues, requested)
        self.combo.set_flag_source(self.app.game, self.project, leagues)
        selected = self.combo.currentData()
        match = next((choice for choice in leagues if choice.key == selected), None)
        if selected is not None and (requested is None or (match and requested in match.former_keys)):
            self.remember_league()
        self.show_clubs()
        if not leagues:
            self.say(_("No new leagues yet: add one on the Leagues page."), "warn")
        elif self.project.base is not None:
            self.say("")

    def league(self):
        return self.project.league(self.combo.currentText())

    def remember_league(self):
        settings = getattr(self.app, "settings", None)
        name = self.combo.currentData()
        if settings is not None and name is not None and settings.get(self.LEAGUE_SETTING) != name:
            settings[self.LEAGUE_SETTING] = name
            if save := getattr(self.app, "save_settings", None):
                save()

    def league_changed(self, *_args):
        self.remember_league()
        self.show_clubs()

    def filter_table(self, *_args):
        filter_clubs(self.tree, self.club_search.text(), (1, 2, 3))
        self.can_new_here()

    @staticmethod
    def lists(L, *, prepare=True):
        n = L.get("clubs", 0)
        result = []
        for k in ("club_names", "club_abbrs", "club_crests"):
            v = list(L.get(k) or [])[:n]
            v += [None if k == "club_crests" else ""] * (n - len(v))
            if prepare:
                L[k] = v
            result.append(v)
        return tuple(result)

    def built_ids(self, L, got):
        """the team ids a build gave this league's clubs, or []: ids are handed out at Build,
        after the game's own clubs"""
        if got and all(got):
            return got
        planned = self.plan_ids(L)
        return [(got[k] if k < len(got) else None) or tid for k, tid in enumerate(planned)]

    def plan_ids(self, L):
        """the ids plan() would give this league's clubs (a NewLife club's world id is fixed
        before a build, so a Kit Server's map.txt can be made for it), or []"""
        ids = list(L.get("club_ids") or [])
        nl = list((L.get("newlife") or {}).get("clubs") or [])
        pins = self.project.recipe.get("newlife_ids") or {}
        m = {}
        if self.project.base and any(nl):
            try:
                m, _free = B.newlife_tids(self.project.recipe.get("leagues") or [], self.project.base, pins)
            except (OSError, ValueError, B.BuildError):
                pass
        out = []
        for k in range(int(L.get("clubs") or 0)):
            tid = ids[k] if k < len(ids) and ids[k] else None
            if tid is None and k < len(nl) and str(nl[k]).isdigit():
                tid = m.get(int(nl[k])) or pins.get(str(nl[k]))
            out.append(tid)
        return out

    def club_artwork_ready(self):
        if isValid(self) and self.isVisible():
            self.show_clubs()

    def show_clubs(self):
        cur = self.tree.currentItem()
        cur = cur.data(0, Qt.UserRole) if cur else None
        self.tree.clear()
        self.can_new_here()
        L = self.league()
        if not L:
            return
        names, abbrs, crests = self.lists(L, prepare=False)
        coaches = L.get("club_coaches") or []
        pl = self.project.players()
        world = self.project.recipe.get("world")
        plan = built_plan(self.app.game, world, then=self.club_artwork_ready)
        built = built_league(self.app.game, world, L, plan or {})
        from ..project import built_team_ids
        built_ids = built_team_ids(built, names, L["clubs"])
        ids = self.built_ids(L, built_ids)
        game = self.game_places(L)
        managers = club_managers(self.project) if game else {}
        # the crests wait while the page is behind another one: a world opened meanwhile (Put in the
        # game) read 15 pictures of its first league here, 0.2-0.5 s of a window standing still
        # (11.11.). shown() fills the page again when it is opened
        pictures = self.isVisible() or not self.window().isVisible()
        directory = world_dir(self.app.game, world) if pictures else ""
        kits = L.get("club_kits") or []
        self.tree.setColumnHidden(7, not (country_zones(self.project, L.get("country")) or L.get("zones")
                                          or any(L.get("club_zones") or [])))
        self.tree.setColumnHidden(8, not (L.get("age_limit") or any(L.get("parent_clubs") or [])))
        for k in range(L["clubs"]):
            if k in game:
                it = self.game_row(k, game[k], pl, managers, directory=directory, pictures=pictures)
                self.zone_cell(it, L, k)
                self.tree.addTopLevelItem(it)
                if k == cur:
                    self.tree.setCurrentItem(it)
                continue
            n = changed_players(pl.get("%s/%d" % (L["name"], k)), L.get("newlife"))
            it = QTreeWidgetItem([str(k + 1), names[k] or "%s %02d" % (L["name"], k + 1), abbrs[k] or "",
                                  # an id is handed out at Build; until then there is none to show
                                  str(ids[k]) if k < len(ids) and ids[k] is not None else _("at Build"),
                                  os.path.basename(crests[k]) if crests[k] else "", str(n) if n else "",
                                  (coaches[k] or "") if k < len(coaches) else ""])
            self.zone_cell(it, L, k)
            if not names[k]:
                it.setForeground(1, QBrush(QColor(theme.SUBTLE)))
            it.setToolTip(1, _("Team ID: %s") % it.text(3) + ("   " + _("Crest: %s") % it.text(4) if it.text(4) else ""))
            pm = pixmap(crests[k], 28, kits[k] if k < len(kits) else None) if pictures else None
            if pm is None and k < len(built_ids):
                pm = pixmap(world_crest(directory, built_ids[k]), 28)
            if pm:
                it.setIcon(1, pm)
            it.setData(0, Qt.UserRole, k)
            self.tree.addTopLevelItem(it)
            if k == cur:
                self.tree.setCurrentItem(it)
        self.filter_table()

    @staticmethod
    def game_places(L):
        """{place: {"at", "id", "swap"}} of the league's clubs of the game"""
        return {int(e.get("at", -1)): e for e in L.get("game_clubs") or []}

    @staticmethod
    def zone_cell(it, L, k):
        """the Region column: the club's own region, or its league's in grey; and the Parent club column"""
        it.setText(8, parent_of(L, k))
        z, inherited = club_zone_shown(L, k)
        it.setText(7, z)
        if inherited:
            it.setForeground(7, QBrush(QColor(theme.SUBTLE)))
            if z:
                it.setToolTip(7, _("%s: the region of its league") % z)

    def game_row(self, k, e, pl, managers=None, *, directory="", pictures=True):
        tid = int(e["id"])
        name, short = self.project.game_cl.get(tid, (str(tid), ""))
        ed = (self.project.recipe.get("edits", {}).get("clubs") or {}).get(str(tid), {})
        managers = {} if managers is None else managers
        n = changed_players(pl.get(str(tid)), False)
        it = QTreeWidgetItem([str(k + 1), ed.get("name") or name, ed.get("abbr") or short, str(tid),
                              _("(new crest)") if ed.get("crest") or "kit" in ed else _("(the game's)"),
                              str(n) if n else "", ed.get("coach") or managers.get(tid, "")])
        sw = e.get("swap")
        if isinstance(sw, dict):
            tip = _("A club of the game. A new club, %s, takes its place in the game.") % sw.get("name", "")
        elif sw is not None:
            tip = _("A club of the game. %s takes its place in the game.") \
                % self.project.game_cl.get(int(sw), (str(sw), ""))[0]
        else:
            tip = _("A club of the game that played in no competition.")
        tip += "  " + _("Edit club changes its name, crest, manager's portrait and stadium.")
        if self.project.game_cl and tid not in self.project.game_cl:
            # B324 (Risto 05.11.: "Wisla as 1695???"): a world made with FL26 on FL27, which has
            # 60 clubs of FL26 no more; Build stops on it
            it.setText(1, ed.get("name") or _("%d: this game has no such club") % tid)
            it.setForeground(1, QBrush(QColor(theme.DANGER)))
            tip = _("This game has no club %d (FL27 dropped 60 clubs of FL26). In a league from the NewLife "
                    "Database, NewLife Database > Update my leagues makes it a new club. Otherwise put another "
                    "club here.") % tid
        for c in range(self.tree.columnCount()):
            it.setToolTip(c, tip)
        it.setForeground(4, QBrush(QColor(theme.SUBTLE)))
        pm = (pixmap(ed.get("crest"), 28, ed.get("kit") or None)
              or pixmap(world_crest(directory, tid), 28)) if pictures else None
        if pm:
            it.setIcon(1, pm)
        it.setData(0, Qt.UserRole, k)
        return it

    def current(self):
        it = self.tree.currentItem()
        return it.data(0, Qt.UserRole) if it and not it.isHidden() else None

    def select_place(self, k):
        """the club at place k of the league shown (Build's Go there)"""
        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i)
            if it.data(0, Qt.UserRole) == k:
                if it.isHidden():
                    self.club_search.clear()
                self.tree.setCurrentItem(it)
                self.tree.scrollToItem(it)
                return True
        return False

    def taken(self, skip):
        """{team id: where the recipe already uses it} for the clubs of the game in a place or
        taking one, but the one at place `skip` of the league shown"""
        out = {}
        cur = self.league()
        names = (self.project.names()[0] or {}) if self.project.base else {}
        for L in self.project.recipe["leagues"]:
            for e in L.get("game_clubs") or []:
                if L is cur and int(e.get("at", -1)) == skip:
                    continue
                out[int(e["id"])] = _("%s, club %d") % (L["name"], int(e.get("at", 0)) + 1)
                if e.get("swap") is not None and not isinstance(e["swap"], dict):
                    out[int(e["swap"])] = _("takes %s's place") % names.get(int(e["id"]), e["id"])
        return out

    def movable(self, skip):
        """B95: {team id: (league, place, entry)} for the clubs of the game in a place of the world
        (not the one at place `skip` of the league shown), which Club of the game moves here; a club
        that only takes another's place (swap) is not one of them"""
        cur = self.league()
        return {int(e["id"]): (L, int(e.get("at", 0)), e) for L in self.project.recipe["leagues"]
                for e in L.get("game_clubs") or [] if not (L is cur and int(e.get("at", -1)) == skip)}

    def game_club(self):
        L, k = self.league(), self.current()
        if not L or k is None:
            return
        if L.get("others"):
            QMessageBox.information(self, _("New clubs"), _("%s is clubs in no league: every club in it is a new "
                                                           "club, not one of the game's.") % L["name"])
            return
        if self.project.base is None:
            self.need_tables()
            return
        d = GameClubDialog(self, self.project, self.taken(k), self.game_places(L).get(k), self.movable(k))
        if d.finish() and d.result:
            mv = d.result.get("move")
            if mv:                              # B95: out of its old place first
                ML, _at, old = mv
                ML["game_clubs"] = [x for x in ML.get("game_clubs") or [] if x is not old]
                if not ML["game_clubs"]:
                    ML.pop("game_clubs")
            e = {"at": k, "id": d.result["id"]}
            if d.result["swap"] is not None:
                e["swap"] = d.result["swap"]
            if d.result.get("keep"):
                e["keep"] = True
            gc = [x for x in L.get("game_clubs") or [] if int(x.get("at", -1)) != k]
            L["game_clubs"] = sorted(gc + [e], key=lambda x: int(x["at"]))
            self.project.touch()
            if mv:
                self.say(_("%s moved here from %s, club %d: that place is a new club now. Give it a club "
                           "there (NewLife club..., Club of the game...), then Build again and start a new "
                           "career.") % (self.project.game_cl.get(e["id"], (str(e["id"]),))[0], mv[0]["name"],
                                         mv[1] + 1), "ok")

    def newlife_club(self):
        """NewLife Database clubs into this place and the ones after it (#83): a league made by
        hand gets real clubs with their squads, one tick per place"""
        from .newlife import ClubPickDialog
        L, k = self.league(), self.current()
        if not L or k is None:
            return
        if self.project.base is None:
            self.need_tables()
            return
        rel = getattr(self.app.pages.get("NewLife"), "rel", None) or getattr(self, "nl_rel", None)
        if rel is None:
            folder = self.app.settings.get("newlife")
            if not folder or not os.path.isdir(folder):
                QMessageBox.information(self, _("New clubs"), _("Open the NewLife Database on the NewLife page first."))
                return
            self.app.busy(True)

            def done(r):
                self.app.busy(False)
                self.nl_rel = r
                self.newlife_club()

            run_job(lambda progress: N.Release(folder, self.app.game.folder if self.app.game else None), done=done,
                    failed=lambda tb: (self.app.busy(False), error(self, "NewLife club", tb.strip().splitlines()[-1])))
            return
        used = {str(int(i)) for x in self.project.recipe["leagues"] for i in (x.get("newlife") or {}).get("clubs") or []
                if str(i).isdigit()}
        try:
            game = B.game_info(self.project.base)
        except OSError:
            game = None
        rel.use_tables(game)              # "in the game" by the tables in use, a database mod's too
        rel.use_recipe(self.project.recipe)   # B56: a NewLife club that is the game's is a club of the game
        # B252: the clubs of the game get their own name -- game stays the tables' info, which
        # put_club reads (a set there made every pick end in 'set' object has no attribute 'get')
        in_game = {cid for cid, c in rel.clubs.items() if c.get("in_game") == "1"}
        d = ClubPickDialog(self, rel, used | in_game, in_game)
        if not d.finish() or not d.picked:
            return
        room = int(L["clubs"]) - k
        if len(d.picked) > room:
            error(self, "NewLife club", _("%d clubs picked, but %s has only %d places from club %d on. Insert "
                                          "clubs first (More > Insert club).") % (len(d.picked), L["name"], room, k + 1))
            return
        put = elsewhere = 0
        try:
            rel.require_runtime(d.picked)
            for j, cid in enumerate(d.picked):
                elsewhere += N.put_club(self.project.recipe, rel, L, k + j, cid, game)[1]
                put += 1
        except N.Error as e:
            error(self, "NewLife club", str(e))
        if not put:
            return
        self.project.touch()
        text = _("%d NewLife clubs put in %s.") % (put, L["name"])
        if elsewhere:
            text += " " + _("%d of their players stay out: another of your leagues has them.") % elsewhere
        skipped = N.Runtime.notices(self.project.recipe)
        self.say(text + " " + _("Build again and start a new career.")
                 + ("\n" + "\n".join(skipped) if skipped else ""), "ok")

    def can_new_here(self):
        """New club here only on a place a club of the game holds (B58: on a new club's place it did
        nothing, without a word)"""
        L, k = self.league(), self.current()
        places = self.game_places(L) if L and k is not None else {}
        original = places.get(k)
        valid = L is not None and k is not None and (original is None or int(original["id"]) in self.project.game_cl)
        self.edit_button.setEnabled(valid)
        self.players_button.setEnabled(valid)
        act = next((a for a in getattr(self.more_btn, "acts", []) if a.text() == _("New club here")), None)
        if act is not None:
            act.setEnabled(k in places)

    def new_here(self):
        L, k = self.league(), self.current()
        if not L or k is None:
            self.say(_("Select a club first."), "warn")
            return
        if k not in self.game_places(L):
            self.say(_("Club %d of %s is a new club already. New club here only undoes Club of the game: it "
                       "gives a place a club of the game took back to a new club.") % (k + 1, L["name"]), "warn")
            return
        L["game_clubs"] = [e for e in L["game_clubs"] if int(e.get("at", -1)) != k]
        if not L["game_clubs"]:
            L.pop("game_clubs")
        self.project.touch()

    def shift(self, delta):
        L, k = self.league(), self.current()
        if not L:
            return
        if k is None:
            if delta < 0:
                return
            k = L["clubs"]                  # nothing selected: the new club goes last
        if delta < 0 and not ask(self, "Remove club", _("Take club %d out of %s? Its name, crest, manager and "
                                                           "player changes go with it.") % (k + 1, L["name"])):
            return
        if not self.project.shift_places(L["name"], k, delta):
            QMessageBox.warning(self, _("New clubs"), _("A league has %d to %d clubs.") % (B.CLUBS_MIN, B.CLUBS_MAX))
            return
        self.say(_("%s now has %d clubs: check its European places on the Leagues page, then Build again "
                   "and start a new career.") % (L["name"], L["clubs"]), "ok")

    def select_order(self):
        """request #6 (FL 2027): the league's clubs in Select Team in an order of yours, the
        recipe's club_order (places); A-Z is no club_order at all"""
        L = self.league()
        if not L:
            return
        if not is_27(getattr(self.app, "game", None)):
            QMessageBox.information(self, _("Order in Select Team"), _(
                "An own order of the clubs in Select Team is new in FL 2027; FL26 lists them A-Z."))
            return
        names = self.lists(L)[0]
        game = self.game_places(L)

        def label(k):
            if k in game:
                return self.game_row(k, game[k], {}).text(1)
            return names[k] or "%s %02d" % (L["name"], k + 1)
        az = sorted(range(L["clubs"]), key=lambda k: B.club_sort_key(label(k)))
        mine = [k for k in L.get("club_order") or [] if 0 <= k < L["clubs"]]
        d = Dialog(self, "Order in Select Team")
        d.v.insertWidget(0, hint(_("Drag the clubs (or Up / Down) into the order Select Team lists them in. "
                                   "A-Z puts them back in the game's order. Build again and start a new career "
                                   "to see it. FL 2027 only.")))
        lw = QListWidget()
        lw.setDragDropMode(QAbstractItemView.InternalMove)
        lw.setMinimumSize(360, 420)
        for k in mine + [k for k in az if k not in mine]:
            it = QListWidgetItem(label(k))
            it.setData(Qt.UserRole, k)
            lw.addItem(it)

        def move(dk):
            i = lw.currentRow()
            j = i + dk
            if i < 0 or not 0 <= j < lw.count():
                return
            lw.insertItem(j, lw.takeItem(i))
            lw.setCurrentRow(j)

        def to_az():
            items = [lw.takeItem(0) for _i in range(lw.count())]
            items.sort(key=lambda it: az.index(it.data(Qt.UserRole)))
            for it in items:
                lw.addItem(it)
        up, down, reset = QPushButton(_("Up")), QPushButton(_("Down")), QPushButton(_("A-Z"))
        up.clicked.connect(lambda: move(-1))
        down.clicked.connect(lambda: move(1))
        reset.clicked.connect(to_az)
        d.v.insertWidget(1, lw, 1)
        d.v.insertWidget(2, row(up, down, reset))
        d.scroll.hide()
        if not d.finish():
            return
        order = [lw.item(i).data(Qt.UserRole) for i in range(lw.count())]
        if order == az:
            L.pop("club_order", None)
        else:
            L["club_order"] = order
        self.project.touch()
        self.say(_("Build again and start a new career: Select Team lists %s's clubs in the new order.") % L["name"],
                 "ok")

    def move_club(self):
        L, k = self.league(), self.current()
        if not L or k is None:
            return
        others = [x["name"] for x in self.project.recipe["leagues"] if x is not L]
        if not others:
            QMessageBox.information(self, _("New clubs"), _("Your world has no other new league."))
            return
        d = Dialog(self, "Move to another league")
        to = QComboBox()
        to.addItems(others)
        d.form.addRow(_("League"), to)
        d.form.addRow("", hint(_("%s goes to the end of that league, with its name, crest, manager, formation, kits "
                                 "and player changes. %s keeps one club less.") % (self.lists(L)[0][k] or
                                                                                    "%s %02d" % (L["name"], k + 1), L["name"])))
        if not d.finish():
            return
        dst = to.currentText()
        bad = self.project.move_club(L["name"], k, dst)
        if bad:
            QMessageBox.warning(self, _("New clubs"), _(bad))
            return
        self.say(_("The club is now the last of %s: check both leagues' European places on the Leagues page, "
                   "then Build again and start a new career.") % dst, "ok")

    def edit(self):
        L, k = self.league(), self.current()
        if not L or k is None:
            return
        original = {place: int(entry["id"]) for place, entry in self.game_places(L).items()}
        managers = club_managers(self.project) if original else {}

        def editor(place):
            context = self.club_context(L, place)
            if place in original:
                return game_club_editor(self, original[place], context, managers)
            return self.new_club_editor(L, place, context)

        club_edit_session(self, k, editor, self.select_place, self.league,
                          lambda place: place not in original or original[place] in self.project.game_cl)

    def club_context(self, L, k):
        item = self.tree.currentItem()
        if item is None or item.data(0, Qt.UserRole) != k:
            item = next((row for i in range(self.tree.topLevelItemCount())
                         if (row := self.tree.topLevelItem(i)).data(0, Qt.UserRole) == k), None)
        tid = item.text(3) if item is not None else ""
        return {"country": L.get("country"), "league": L["name"],
                "division": None if L.get("others") else tier_of(self.project, L.get("above")),
                "team_id": tid if tid.isdigit() else None, "position": (k + 1, L["clubs"]),
                "fallback_name": "%s %02d" % (L["name"], k + 1)}

    def new_club_editor(self, L, k, context):
        names, abbrs, crests = self.lists(L, prepare=False)
        n = L["clubs"]
        coaches = (list(L.get("club_coaches") or []) + [""] * n)[:n]
        forms = (list(L.get("club_formations") or []) + [""] * n)[:n]
        key = "%s/%d" % (L["name"], k)
        portrait = coach_portrait(self.project, key)
        stadium = club_stadium(self.project, key)
        game_stadium = club_game_stadium(self.project, key)
        kits = self.kit_words(L, k)
        context = dict(context, crest_kit=kits[0])
        d = ClubDialog(self, names[k], abbrs[k], crests[k], coach=coaches[k], formation=forms[k],
                       formations=self.project.formations(), league_formation=L.get("formation", ""),
                       portrait=portrait, stadium=stadium, stadium_lib=stadium_lib(self.app), kits=kits,
                       game_stadium=game_stadium, context=context, zone=self.zone_choice(L, k))

        def save():
            name, abbr, crest = d.result
            columns = (("name", "club_names", names, name), ("abbr", "club_abbrs", abbrs, abbr),
                       ("crest", "club_crests", crests, crest),
                       ("coach", "club_coaches", coaches, d.coach_name or ""),
                       ("formation", "club_formations", forms, d.formation_value or ""))
            details = (("portrait", portrait, d.portrait_path, set_coach_portrait),
                       ("stadium", stadium, d.stadium_value, set_club_stadium),
                       ("game_stadium", game_stadium, d.game_stadium_value, set_club_game_stadium))
            changed = False
            before = list(names)
            for field, column, values, value in columns:
                if field in d.changed_fields and values[k] != value:
                    values[k] = value
                    if field in ("coach", "formation") and not any(values):
                        L.pop(column, None)
                    else:
                        L[column] = values
                    changed = True
            if names != before:
                follow_club_renames(L, before, names)       # B542
            for field, old, value, setter in details:
                if field in d.changed_fields and old != value:
                    setter(self.project, key, value)
                    changed = True
            if "kits" in d.changed_fields and kits != d.kits_value:
                self.set_kit_words(L, k, d.kits_value)
                changed = True
            if "zone" in d.changed_fields and d.zone_value is not None:
                set_club_zone(L, k, d.zone_value)
                changed = True
            return changed

        return d, save

    def zone_choice(self, L, k):
        """what the Club window's Region offers: (the country's regions, the club's own, its league's),
        or None when the country has no regions and the club none"""
        zones = country_zones(self.project, L.get("country"))
        own, inherited = club_zone_shown(L, k)
        own = "" if inherited else own
        if not zones and not own:
            return None
        return zones, own, B.club_zone({"zones": L.get("zones") or []}, 0)

    def club_label(self, L, k):
        g = self.game_places(L).get(k)
        if g:
            tid = int(g["id"])
            return ((self.project.recipe.get("edits", {}).get("clubs") or {}).get(str(tid), {}).get("name")
                    or self.project.game_cl.get(tid, (str(tid), ""))[0])
        return self.lists(L, prepare=False)[0][k] or "%s %02d" % (L["name"], k + 1)

    def set_zone(self):
        L, k = self.league(), self.current()
        if not L or k is None:
            return
        z = self.zone_choice(L, k)
        if z is None:
            QMessageBox.information(self, _("Region"), _("%s has no regions yet: give them with Regions of a "
                                                         "country on the Leagues page.") % L.get("country", ""))
            return
        d = ZoneDialog(self, self.club_label(L, k), *z)
        if d.finish() and d.result is not None:
            set_club_zone(L, k, d.result)
            self.project.touch()
            self.show_clubs()

    def paste_zones(self):
        L = self.league()
        if not L:
            return
        zones = country_zones(self.project, L.get("country"))
        if not zones:
            QMessageBox.information(self, _("Paste regions"), _("%s has no regions yet: give them with Regions of a "
                                                                "country on the Leagues page.") % L.get("country", ""))
            return
        order = [self.tree.topLevelItem(i).data(0, Qt.UserRole) for i in range(self.tree.topLevelItemCount())]
        own = (list(L.get("club_zones") or []) + [""] * L["clubs"])[:L["clubs"]]
        d = PasteDialog(self, [own[k] or "" for k in order], "Paste regions",
                        "One region per line, in the order shown. Blank = as its league.")
        if not d.finish() or d.result is None:
            return
        canon = {z.lower(): z for z in zones}
        rows = list(d.result)
        if len(rows) > len(order):
            QMessageBox.warning(self, _("Paste regions"), _("%d lines for %d clubs: the rest are left out.")
                                % (len(rows), len(order)))
        rows = rows[:len(order)] + [""] * max(0, len(order) - len(rows))
        bad = [r for r in rows if r and r.lower() not in canon]
        if bad:
            error(self, "Paste regions", _("%s is not one of %s's regions.") % (bad[0], L.get("country", "")))
            return
        for k, r in zip(order, rows):
            set_club_zone(L, k, canon.get(r.lower(), "") if r else "")
        self.project.touch()
        self.show_clubs()

    def set_parent(self):
        L, k = self.league(), self.current()
        if not L or k is None:
            return
        if not L.get("age_limit"):
            QMessageBox.information(self, _("Parent club"), _("Parent clubs are for a youth league: give %s an age "
                                                              "limit first (Edit league, Ages).") % L["name"])
            return
        d = ParentDialog(self, self.project, L, self.club_label(L, k), parent_of(L, k))
        if d.finish() and d.result is not None:
            set_parent_club(L, k, d.result)
            self.project.touch()
            self.show_clubs()

    def paste_parents(self):
        L = self.league()
        if not L:
            return
        if not L.get("age_limit"):
            QMessageBox.information(self, _("Paste parent clubs"), _("Parent clubs are for a youth league: give %s "
                                                                     "an age limit first (Edit league, Ages).") % L["name"])
            return
        order = [self.tree.topLevelItem(i).data(0, Qt.UserRole) for i in range(self.tree.topLevelItemCount())]
        d = PasteDialog(self, [parent_of(L, k) for k in order], "Paste parent clubs",
                        "One parent club per line, in the order shown. Blank = none.")
        if not d.finish() or d.result is None:
            return
        rows = list(d.result) + [""] * max(0, len(order) - len(d.result))
        if len(rows) > len(order):
            QMessageBox.warning(self, _("Paste parent clubs"), _("%d lines for %d clubs: the rest are left out.")
                                % (len(rows), len(order)))
        vals = []
        for r in rows[:len(order)]:
            v, why = parent_value(self.project, L, r)
            if v is None:
                error(self, "Paste parent clubs", why)
                return
            vals.append(v)
        for k, v in zip(order, vals):
            set_parent_club(L, k, v)
        self.project.touch()
        self.show_clubs()

    @staticmethod
    def kit_words(L, k):
        return tuple((list(L.get(key) or []) + [""] * (k + 1))[k] or "" for key in ("club_kits", "club_away_kits"))

    @staticmethod
    def set_kit_words(L, k, words):
        n = int(L.get("clubs") or 0)
        for key, w in zip(("club_kits", "club_away_kits"), words or ("", "")):
            lst = (list(L.get(key) or []) + [""] * n)[:n]
            lst[k] = w or ""
            if any(lst):
                L[key] = lst
            else:
                L.pop(key, None)

    def players(self):
        L, k = self.league(), self.current()
        if L and k is not None:
            g = self.game_places(L).get(k)
            self.app.page("Players").show_club(str(int(g["id"])) if g else "%s/%d" % (L["name"], k))
            self.app.open_page("Players")

    def set_names(self, rows):
        L = self.league()
        if not L:
            return
        names = self.lists(L)[0]
        given = [r for r in rows if r]
        if len(given) > L["clubs"]:
            QMessageBox.warning(self, _("New clubs"), _("%d names for %d clubs: the rest are left out.")
                                % (len(given), L["clubs"]))
        before = list(names)
        for k in range(L["clubs"]):
            names[k] = rows[k] if k < len(rows) else ""
        follow_club_renames(L, before, names)               # B542
        self.project.touch()

    def paste(self):
        L = self.league()
        if L:
            d = PasteDialog(self, list(self.lists(L)[0]))
            if d.finish() and d.result is not None:
                self.set_names(d.result)

    def load_file(self):
        p, _f = QFileDialog.getOpenFileName(self, _("Load names from file..."), "",
                                            _("Club list") + " (*.txt *.csv);;" + _("All files") + " (*.*)")
        if p:
            with open(p, encoding="utf-8-sig", errors="replace") as fh:
                self.set_names([r[0].strip() for r in csv.reader(fh) if r and r[0].strip()])

    def paste_field(self, manager=False):
        L = self.league()
        if not L:
            return
        game = self.game_places(L)
        original = B.mkcoaches.club_names(self.project.base) if manager and game else {}
        key = "club_coaches" if manager else "club_abbrs"
        values = list(L.get(key) or [])
        order = [self.tree.topLevelItem(i).data(0, Qt.UserRole)
                 for i in range(self.tree.topLevelItemCount())]
        lines = []
        for k in order:
            if k in game:
                tid = int(game[k]["id"])
                field = "coach" if manager else "abbr"
                default = original.get(tid, "") if manager else self.project.game_cl.get(tid, ("", ""))[1]
                lines.append((self.project.recipe.get("edits", {}).get("clubs") or {}).get(str(tid), {}).get(field)
                             or default)
            else:
                lines.append(values[k] if k < len(values) else "")
        d = PasteClubFieldDialog(self, lines, manager, sum(k in game for k in order))
        if not d.finish() or d.result is None:
            return
        if d.include_original is not None and not d.include_original.isChecked():
            order = [k for k in order if k not in game]
        if not order:
            return
        values = (values + [""] * L["clubs"])[:L["clubs"]]
        for k, value in zip(order, d.result):
            if k in game:
                tid = int(game[k]["id"])
                edits = self.project.edits("clubs")
                e = dict(edits.get(str(tid), {}))
                field = "coach" if manager else "abbr"
                default = original.get(tid, "") if manager else self.project.game_cl.get(tid, ("", ""))[1]
                if value and value != default:
                    e[field] = value
                else:
                    e.pop(field, None)
                if e:
                    edits[str(tid)] = e
                else:
                    edits.pop(str(tid), None)
            else:
                values[k] = value
        if manager and not any(values):
            L.pop(key, None)
        else:
            L[key] = values
        self.project.touch()


class SwapDialog(Dialog):
    """a club of another league of the game, to trade places with club tid"""
    help = ("Two clubs of the game trade places: each takes the other's league, cups and European places. "
            "Use it when a club went up or down in real life and the game still has it in its old league: "
            "swap it with a club of the league it belongs in now.\n\n"
            "Both leagues keep their number of clubs. For your new leagues use Club of the game on the New "
            "clubs page instead.")

    def __init__(self, parent, project, tid, skip):
        super().__init__(parent, "Swap leagues")
        info = B.game_info(project.base)
        mine = info["league_of"].get(tid)
        n = project.game_cl.get(tid, (str(tid),))[0]
        self.v.insertWidget(0, hint(_("%s (%s) takes the other club's places -- its league, cups and European "
                                      "competitions -- and the other club takes its places. Both leagues keep "
                                      "their number of clubs.") % (n, mine)))
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Find a league or club..."))
        self.search.textChanged.connect(self.fill)
        self.v.insertWidget(1, self.search)
        self.list = QListWidget()
        self.v.insertWidget(2, self.list, 1)
        self.scroll.hide()
        self.all = sorted(((project.game_cl[t][0], lg, t) for t, lg in info["league_of"].items()
                           if lg != mine and t not in skip and t in project.game_cl),
                          key=lambda x: (x[0].lower(), x[1]))
        self.picked = None
        self.fill()
        self.setMinimumSize(520, 480)

    def fill(self):
        q = self.search.text().strip().lower()
        self.list.clear()
        for name, league, t in self.all:
            if q and q not in name.lower() and q not in league.lower():
                continue
            it = QListWidgetItem("%s  (%s)" % (name, league))
            it.setData(Qt.UserRole, t)
            self.list.addItem(it)

    def ok(self):
        it = self.list.currentItem()
        if it is None:
            error(self, "Swap leagues", _("Pick a club."))
            return
        self.picked = it.data(Qt.UserRole)
        self.accept()


def squad_size(project, tid):
    """B69: the players club `tid` of the game has after the recipe's player changes -- its squad
    in the tables, less the ones removed or signed by another club, plus the ones added and the
    ones it signs (as the Players page shows it); None when the tables' squads are not read"""
    sq = project.squads()
    if sq is None:
        return None
    pl = project.players()
    c = pl.get(str(tid)) or {}
    nat = set(project.game_nat)
    out = {str(x) for x in c.get("remove") or []}
    have = [str(pid) for _o, pid, _s, _x in sq.by_club.get(int(tid), []) if pid in sq.index]
    if int(tid) not in nat:               # a call-up does not take a player from his club
        signed = _SIGNED[0][1] if _SIGNED[0] is not None and _SIGNED[0][0] is pl else signed_by(pl, nat)
        me = str(tid)
        out |= {p for p in have if any(club != me for club in signed.get(p, ()))}
    return sum(1 for p in have if p not in out) + len(c.get("add") or []) + len(c.get("join") or [])


_SIGNED = [None]
_SIGNED_KEPT = {}   # "v": (the recipe's state, signed_by of it)


def signed_by(pl, nat):
    """{player: the clubs that sign him} over the recipe's player changes, the national teams left
    out (a call-up does not take a player from his club)"""
    signed = {}
    for club, o in pl.items():
        if not (club.isdigit() and int(club) in nat):
            for r in o.get("join") or []:
                signed.setdefault(str(r), set()).add(club)
    return signed


class signed_once:
    """with signed_once(project): squad_size() of many clubs in a row reads who signs whom once.
    Each call went over the player changes of every club of the recipe: 138 clubs of one league
    with the 4,500 of a big world were 0.5 s of the Leagues page's first opening (11.11.)"""

    def __init__(self, project):
        self.project = project

    def __enter__(self):
        self.was = _SIGNED[0]
        try:
            pl = self.project.players()
            # worked out once per state of the recipe (B480, 17.11.2026: each league shown went over
            # the 220,000 players of the GigaPack again, 0.3-0.6 s of a stopped window a click)
            key = (id(pl), getattr(self.project, "_gen", 0), len(pl), id(self.project.recipe),
                   id(self.project.game_nat), len(self.project.game_nat))
            have = _SIGNED_KEPT.get("v")
            if have is None or have[0] != key:
                have = _SIGNED_KEPT["v"] = (key, signed_by(pl, set(self.project.game_nat)))
            _SIGNED[0] = (pl, have[1])
        except Exception:
            _SIGNED[0] = None
        return self

    def __exit__(self, *exc):
        _SIGNED[0] = self.was
        return False


def swap_of(project, tid):
    """the club tid trades leagues with, or None"""
    for a, b in (project.recipe.get("edits") or {}).get("swaps") or []:
        if int(a) == tid:
            return int(b)
        if int(b) == tid:
            return int(a)
    return None


def club_managers(project):
    if not project.base:
        return B.mkcoaches.club_names(None)
    paths = [os.path.join(project.base, table) for table in ("Coach.bin", "Team.bin")]
    try:
        return filecache.by_files("club-managers", paths, lambda: B.mkcoaches.club_names(project.base))
    except (OSError, ValueError):
        return {}


def original_club_country(project, tid):
    if not project.base:
        return ""
    paths = [os.path.join(project.base, table) for table in ("Team.bin", "Country.bin")]

    def read():
        countries = {fid: name for name, fid in B.country_ids(project.base)}
        return {team: countries.get(fid, "") for team, fid in B.club_countries(project.base).items()}

    try:
        return filecache.by_files("club-countries", paths, read).get(tid, "")
    except (OSError, ValueError, SystemExit):
        return ""


def visible_clubs(tree):
    if tree is None:
        return []
    return [item.data(0, Qt.UserRole) for i in range(tree.topLevelItemCount())
            if not (item := tree.topLevelItem(i)).isHidden()]


def filter_clubs(tree, text, columns):
    query = search_text(text).lstrip("#")
    tree.setUpdatesEnabled(False)
    try:
        for i in range(tree.topLevelItemCount()):
            item = tree.topLevelItem(i)
            hidden = bool(query) and not any(query in search_text(item.text(c)) for c in columns
                                             if c != columns[-1] or item.text(c).isdigit())
            if item.isHidden() != hidden:
                item.setHidden(hidden)
        selected = tree.currentItem()
        if selected is not None and selected.isHidden():
            tree.setCurrentItem(None)
    finally:
        tree.setUpdatesEnabled(True)


def copy_team_id_menu(tree, point, column):
    item = tree.itemAt(point)
    if item is None or not item.text(column).isdigit():
        return
    tid = item.text(column)
    menu = QMenu(tree)
    copy = menu.addAction(_("Copy Team ID"))
    copy.triggered.connect(lambda: copy_id(tid, tree.viewport(), point))
    menu.aboutToHide.connect(menu.deleteLater)
    menu.popup(tree.viewport().mapToGlobal(point))


def club_edit_session(page, key, editor, select, list_key, eligible=lambda _key: True):
    scope = list_key()
    recipe = page.project.recipe
    tree = getattr(page, "tree", None)
    changed = False
    while key is not None and eligible(key):
        order = [item for item in visible_clubs(tree) if eligible(item)]
        dialog, save = editor(key)
        if key in order:
            at = order.index(key)
            dialog.club_steps = (order[at - 1] if at else None,
                                 order[at + 1] if at + 1 < len(order) else None)
        accepted = dialog.finish()
        target = getattr(dialog, "next_club", None)
        if accepted and dialog.result and page.project.recipe is recipe and list_key() == scope:
            if save():
                changed = True
                page.project.touch(separate_undo=True)
                refresh = getattr(page, "refresh", None)
                if refresh is not None and not page.isVisible():
                    refresh()
        else:
            target = None
        if isinstance(dialog, QDialog):
            dialog.deleteLater()
        visible = visible_clubs(tree)
        if target is None or list_key() != scope or target not in visible:
            if list_key() == scope and key in visible:
                select(key)
            break
        select(target)
        key = target
    return changed


def game_club_editor(page, tid, context=None, managers=None):
    """Use the same original-club fields for Clubs and the game's leagues."""
    project = page.project
    n, a = project.game_cl[tid]
    original_coach = (club_managers(project) if managers is None else managers).get(tid, "")
    key = str(tid)
    old = (project.recipe.get("edits", {}).get("clubs") or {}).get(key, {})
    portrait, stadium = coach_portrait(project, key), club_stadium(project, key)
    context = dict(context or {}, team_id=tid, fallback_name=n, crest_kit=old.get("kit"))
    context["country"] = original_club_country(project, tid) or context.get("country")
    d = ClubDialog(page, old.get("name") or n, old.get("abbr") or a, old.get("crest"), was=(n, a),
                   coach=old.get("coach") or original_coach, portrait=portrait, stadium=stadium,
                   stadium_lib=stadium_lib(page.app), tid=tid, context=context)

    def save():
        name, short, crest = d.result
        fields = (("name", name, n), ("abbr", short, a), ("crest", crest, None),
                  ("coach", d.coach_name, original_coach))
        dirty = getattr(d, "changed_fields", {"name", "abbr", "crest", "coach", "portrait", "stadium"})
        edits = dict(old)
        for field, value, default in fields:
            if field in dirty:
                if value and value != default:
                    edits[field] = value
                else:
                    edits.pop(field, None)
        if edits != old:
            if edits:
                project.edits("clubs")[key] = edits
            else:
                project.edits("clubs").pop(key, None)
        changed_portrait = "portrait" in dirty and d.portrait_path != portrait
        changed_stadium = "stadium" in dirty and d.stadium_value != stadium
        if changed_portrait:
            set_coach_portrait(project, key, d.portrait_path)
        if changed_stadium:
            set_club_stadium(project, key, d.stadium_value)
        return edits != old or changed_portrait or changed_stadium

    return d, save


def edit_game_club(page, tid):
    managers = club_managers(page.project)
    context = getattr(page, "club_context", lambda _key: None)
    select = getattr(page, "select_club", lambda _key: None)

    def scope():
        current = getattr(page, "current_league", lambda: None)()
        return current[0] if current else None

    return club_edit_session(page, tid, lambda key: game_club_editor(page, key, context(key), managers), select, scope)


PICTURE_EXT = (".png", ".jpg", ".jpeg", ".bmp", ".gif", ".webp")


class CrestImportDialog(Dialog):
    """crests for many clubs at once (0.1.8): every picture of a folder matched to a club by its
    file name -- a club's name ("Alianza Lima.png", "alianza_lima_r_l.png") or its team id
    ("2287.png", the crest packs' "e_2287_r.png"). A match goes where Edit club puts a crest: a
    club of the game's in edits.clubs, a new club's in its league's club_crests. Matching by
    name is tools/crestmatch.py, an idea from Xxspedd's escudos.py."""
    help = ("Gives many clubs a crest at once. Pick a folder of pictures: each picture is matched to a club by "
            "its file name, either the club's name (\"Alianza Lima.png\") or its team ID (\"2287.png\", "
            "\"e_2287_r.png\").\n\n"
            "Untick a wrong match before OK. A club that already has a crest keeps it unless \"Replace crests "
            "already set\" is ticked. The pictures stay where they are: Build reads them from that folder, "
            "so do not move or delete it.")

    def __init__(self, parent, project):
        super().__init__(parent, "Import crests")
        import crestmatch
        self.cm = crestmatch
        self.project = project
        self.clubs = []                 # (name, key): key ("game", tid) or ("new", league, place)
        # a national team takes a picture by its team ID only: by name "poland_1-liga.png" went to
        # Poland (Vicentico, 18.10.)
        try:
            self.national = B.national_teams(project.base) if project.base else set()
        except (OSError, ValueError):
            self.national = set()
        # B139: every club's country, and the countries and leagues a folder may be named after,
        # so a picture goes to a club of its folder's country first: "United Sport FC" (UAE) took
        # nine African "X United" crests
        key = crestmatch.key
        self.country = {}                 # club key -> country
        self.lands = {key(n): n for n in project.countries}
        self.lands.update({key(a): n for a, n in B.COUNTRY_ALIASES.items() if n in project.countries})
        self.leagues = {}                 # key(league name) -> country, None when two countries share it

        def league(name, country):
            k = key(name)
            self.leagues[k] = country if self.leagues.get(k, country) == country else None
        try:
            if project.base:
                names = dict((fid, n) for n, fid in B.country_ids(project.base))
                self.country = {("game", t): names.get(c) for t, c in B.club_countries(project.base).items()}
                lc = B.game_league_countries(project.base, project.game_lgs)
                for rid, _cid, n, _t in project.game_lgs:
                    league(n, lc.get(rid))
        except (OSError, ValueError, SystemExit):
            pass
        for tid, (n, _s) in sorted(project.game_cl.items()):
            self.clubs.append((n, ("game", tid)))
        for L in project.recipe["leagues"]:
            league(L["name"], L.get("country"))
            gp = {int(e.get("at", -1)) for e in L.get("game_clubs") or []}
            names = {"name": L["name"], "club_names": list(L.get("club_names") or [])}
            for k in range(int(L.get("clubs", 0))):
                if k not in gp:
                    self.clubs.append((B.club_name(names, k), ("new", L["name"], k)))
                    self.country[("new", L["name"], k)] = L.get("country")
        self.form.addRow(hint(_("Each picture of the folder is matched to a club by its file name: the club's "
                                "name or its team ID. Untick a wrong match.")))
        self.folder = QLineEdit()
        self.folder.setReadOnly(True)
        pick = QPushButton(_("Pick folder..."))
        pick.clicked.connect(self.pick)
        self.form.addRow(_("Folder"), row(self.folder, pick, stretch=False))
        self.only = QComboBox()
        self.only.addItem(_("All clubs"), None)
        self.only.addItem(_("The new leagues' clubs"), "new")
        self.only.addItem(_("The game's clubs"), "game")
        # B144: the clubs of one league only, so "Leones FC.png" of a Colombian folder does not go to
        # the Leones FC of Ecuador; picked by itself when the folder has the league's name
        for L in project.recipe["leagues"]:
            self.only.addItem(L["name"], ("league", L["name"]))
        self.only.currentIndexChanged.connect(lambda *_a: self.fill())
        self.form.addRow(_("Match to"), self.only)
        self.replace = QCheckBox(_("Replace crests already set"))
        self.form.addRow("", self.replace)
        self.tree = QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setIconSize(QSize(24, 24))
        self.tree.setHeaderLabels([_("Picture"), _("Club"), _("Team ID"), _("Match")])
        for c, w in enumerate((260, 260, 80)):
            self.tree.setColumnWidth(c, w)
        self.tree.setMinimumSize(720, 340)
        self.form.addRow(self.tree)
        self.said = hint("")
        self.form.addRow(self.said)
        self.files = []
        self.result = None

    def pick(self):
        d = QFileDialog.getExistingDirectory(self, _("Pick folder..."), self.folder.text())
        if not d:
            return
        self.folder.setText(os.path.normpath(d))
        self.files = sorted(f for f in os.listdir(d) if f.lower().endswith(PICTURE_EXT))
        i = self.folder_league(d)
        if i is not None and i != self.only.currentIndex():
            self.only.setCurrentIndex(i)          # fills
        else:
            self.fill()

    def folder_league(self, path):
        """the Match to row of the league a folder is named after (its own name or one of the two
        above it, as for the folder's country), None when none is"""
        key = self.cm.key
        parts = [p for p in re.split(r"[\\/]+", path or "") if p][-self.cm.FOLDER_DEPTH:]
        parts = [key(p[:-4] if p.lower().endswith(".zip") else p) for p in reversed(parts)]
        rows = {}
        for i in range(self.only.count()):
            d = self.only.itemData(i)
            if isinstance(d, tuple) and d[0] == "league":
                rows.setdefault(key(d[1]), i)
        for p in parts:
            if p in rows:
                return rows[p]
        return None

    def has_crest(self, key):
        if key[0] == "game":
            return bool(self.project.edits("clubs").get(str(key[1]), {}).get("crest"))
        L = self.project.league(key[1])
        crests = list((L or {}).get("club_crests") or [])
        return key[2] < len(crests) and bool(crests[key[2]])

    def matches(self):
        """{file: ((club name, key), score)} for the clubs the Match to box allows"""
        want = self.only.currentData()
        if isinstance(want, tuple):
            L = self.project.league(want[1]) or {}
            gc = L.get("game_clubs") or []
            ids = {int(e["id"]) for e in (gc.values() if isinstance(gc, dict) else gc) if "id" in e}
            clubs = [c for c in self.clubs if (c[1][0] == "new" and c[1][1] == want[1])
                     or (c[1][0] == "game" and c[1][1] in ids)]
        else:
            clubs = [c for c in self.clubs if want is None or c[1][0] == want]
        by_id = {c[1][1]: c for c in clubs if c[1][0] == "game"}
        found, rest = {}, []
        for f in self.files:
            t = self.cm.file_id(f)
            if t in by_id:
                found[f] = (by_id[t], 1.0)
            else:
                rest.append(f)
        taken = {found[f][0][1] for f in found}
        left = [c for c in clubs if c[1] not in taken and not (c[1][0] == "game" and c[1][1] in self.national)]
        # B139: a club of the folder's (or the file name's) country first, none of another ticked
        where = self.cm.folder_country(self.folder.text(), self.lands, self.leagues)
        for f, j, sc in self.cm.match(rest, [(n, i, self.country.get(k), k[0] == "game")
                                             for i, (n, k) in enumerate(left)],
                                      where, self.lands):
            if j is not None:
                found[f] = (left[j], sc)
        return found

    def fill(self):
        found = self.matches()
        self.tree.clear()
        for f in self.files:
            it = QTreeWidgetItem([f, "", "", ""])
            pm = pixmap(os.path.join(self.folder.text(), f), 24)
            if pm:
                it.setIcon(0, pm)
            if f in found:
                (n, key), sc = found[f]
                it.setText(1, n if key[0] == "game" else "%s (%s)" % (n, key[1]))
                it.setText(2, str(key[1]) if key[0] == "game" else "")
                it.setText(3, "%d %%" % round(sc * 100))
                it.setData(0, Qt.UserRole, list(key))
                it.setCheckState(0, Qt.Checked if sc >= self.cm.TICK else Qt.Unchecked)
            else:
                it.setText(1, _("no club found"))
                it.setForeground(1, QBrush(QColor(theme.SUBTLE)))
            self.tree.addTopLevelItem(it)
        self.said.setText(_("%d pictures, %d matched to a club.") % (len(self.files), len(found)))

    def ok(self):
        n = kept = 0
        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i)
            key = it.data(0, Qt.UserRole)
            if not key or it.checkState(0) != Qt.Checked:
                continue
            if self.has_crest(key) and not self.replace.isChecked():
                kept += 1
                continue
            path = os.path.join(self.folder.text(), it.text(0))
            if key[0] == "game":
                self.project.edits("clubs").setdefault(str(key[1]), {})["crest"] = path
            else:
                L = self.project.league(key[1])
                crests = list(L.get("club_crests") or [])
                crests += [None] * (int(L.get("clubs", 0)) - len(crests))
                crests[key[2]] = path
                L["club_crests"] = crests
            n += 1
        if n:
            self.project.touch()
        self.result = (n, kept)
        self.accept()


def import_crests(page):
    """the Import crests dialog from a page; says what it did"""
    if page.project.base is None:
        page.need_tables()
        return
    d = CrestImportDialog(page, page.project)
    if d.finish() and d.result:
        n, kept = d.result
        page.say(_("%d crests imported.") % n
                 + ("  " + _("%d clubs kept the crest they had.") % kept if kept else ""), "ok")


class GameLeagues(BuilderPage):
    title = "Game's leagues and clubs"
    hint = ("The leagues and clubs the game already has: new names, logos and crests. Changes are written "
            "into your world, so they show while the world is in the game. A saved Edit file (EDIT00000000) "
            "in the game's save folder overrides club names: move it away to see them.")
    help = ("Pick a league of the game on the left. Then:\n"
            "- give the league a new name or logo and press Keep league changes;\n"
            "- Edit club: a new name, short name or crest for the selected club;\n"
            "- Players: change its squad;\n"
            "- Swap leagues with a club...: two clubs of the game trade leagues (a promoted club for a "
            "relegated one);\n"
            "- Undo club changes: back to the game's own.\n\n"
            "Nothing is changed in the game's files: it all goes into your world after Build.")

    def __init__(self, app):
        super().__init__(app)
        split = QSplitter(Qt.Horizontal)
        left = QWidget()
        lv = QVBoxLayout(left)
        lv.setContentsMargins(0, 0, 8, 0)
        self.search = QLineEdit()
        self.search.setPlaceholderText(_("Find a league or club..."))
        self.search.textChanged.connect(self.fill)
        lv.addWidget(self.search)
        self.list = QListWidget()
        self.list.currentRowChanged.connect(lambda *_a: self.show_league())
        lv.addWidget(self.list, 1)
        split.addWidget(left)

        right = QWidget()
        rv = QVBoxLayout(right)
        rv.setContentsMargins(8, 0, 0, 0)
        rv.addWidget(section("League"))
        f = QFormLayout()
        self.lname = QLineEdit()
        f.addRow(_("Name"), self.lname)
        self.lwas = hint("")
        f.addRow("", self.lwas)
        self.logo_box = QHBoxLayout()
        self.logo = None
        f.addRow(_("Logo"), self.logo_box)
        rv.addLayout(f)
        self.b_keep = QPushButton(_("Keep league changes"))
        self.b_keep.setObjectName("primary")
        self.b_keep.clicked.connect(self.keep_league)
        self.b_undo = QPushButton(_("Undo league changes"))
        self.b_undo.clicked.connect(self.undo_league)
        rv.addWidget(row(self.b_keep, self.b_undo))
        rv.addSpacing(6)
        self.club_search = QLineEdit()
        self.club_search.setPlaceholderText(_("Find a club..."))
        self.club_search.setAccessibleName(_("Find a club..."))
        self.club_search.setClearButtonEnabled(True)
        self.club_search.textChanged.connect(self.filter_table)
        rv.addWidget(row(section("Clubs"), self.club_search, stretch=False))
        self.tree = QTreeWidget()
        self.tree.setRootIsDecorated(False)
        self.tree.setAlternatingRowColors(True)
        self.tree.setIconSize(QSize(24, 24))
        self.tree.setHeaderLabels([_("Club id"), _("Name"), _("Short name"), _("Crest"), _("Changed"), _("Manager")])
        for c, w in enumerate((70, 245, 80, 180, 145, 170)):
            self.tree.setColumnWidth(c, w)
        self.tree.header().moveSection(5, 4)
        # the crest's file name in the name's tooltip; the club id stays in sight (as on New clubs)
        self.tree.setColumnHidden(3, True)
        self.tree.itemDoubleClicked.connect(lambda *a: self.edit_club())
        self.tree.setContextMenuPolicy(Qt.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(lambda point: copy_team_id_menu(self.tree, point, 0))
        rv.addWidget(self.tree, 1)
        b1 = self.edit_button = QPushButton(_("Edit club"))
        b1.clicked.connect(self.edit_club)
        b2 = self.players_button = QPushButton(_("Players"))
        b2.clicked.connect(self.players)
        self.tree.currentItemChanged.connect(self.update_club_actions)
        self.update_club_actions()
        b3 = QPushButton(_("Undo club changes"))
        b3.clicked.connect(self.undo_club)
        b4 = QPushButton(_("Swap leagues with a club..."))
        b4.setToolTip(_("Two clubs of the game's leagues trade places: a promoted club for a relegated one, say"))
        b4.clicked.connect(self.swap_club)
        b5 = QPushButton(_("Import crests..."))
        b5.setToolTip(_("Crests for many clubs at once, from a folder of pictures named after the clubs"))
        b5.clicked.connect(lambda: import_crests(self))
        # 0.2.4: Edit club and Players in sight, the rest in More
        more = QToolButton()
        more.setText(_("More") + "  ▾")
        more.setPopupMode(QToolButton.InstantPopup)
        m = QMenu(more)
        m.setToolTipsVisible(True)
        for b in (b4, b3, b5):
            act = m.addAction(b.text())
            act.setToolTip(b.toolTip())
            act.triggered.connect(lambda _c=False, b=b: b.click())
        more.setMenu(m)
        rv.addWidget(row(b1, b2, more))
        split.addWidget(right)
        split.setSizes([300, 900])
        self.outer.addWidget(split, 1)
        self.shown_rows = []
        self.club_scope = None
        self.project.changed.connect(self.on_change(self.fill))

    def shown(self):
        self.need_tables()
        self.fill()

    def refresh(self):
        self.fill()

    def fill(self):
        q = self.search.text().strip().lower()
        previous = self.current_league()
        self.list.blockSignals(True)
        self.list.clear()
        P = self.project
        self.shown_rows = [(ALL_CLUBS, None, _("(all clubs)"), sorted(P.game_cl))] + list(P.game_lgs) \
            + [(g, None, name, teams) for g, name, teams in P.game_groups()]
        if q:                        # (all clubs) and the groups stay: the search picks their clubs
            self.shown_rows = [x for x in self.shown_rows if x[0] < 0 or q in x[2].lower()]
        changed = P.recipe.get("edits", {}).get("leagues") or {}
        for rid, cid, name, teams in self.shown_rows:
            e = changed.get(str(rid), {})
            label = name if rid == ALL_CLUBS else "%s  (%d)" % (e.get("name", name), len(teams))
            if 0 > rid != ALL_CLUBS:
                label = "%s  (%d)" % (name, sum(1 for t in teams if not q or q in P.game_cl.get(t, ("",))[0].lower()))
            it = QListWidgetItem(label + ("  *" if e else ""))
            self.list.addItem(it)
        # the row picked with the signals still blocked: shown once, below (B480, 17.11.2026: shown
        # twice, 0.04 s each with a big world -- who signs whom read over 220,000 players)
        cur = next((i for i, row in enumerate(self.shown_rows) if previous and row[0] == previous[0]), 0)
        self.list.setCurrentRow(cur)
        self.list.blockSignals(False)
        self.show_league()

    def current_league(self):
        i = self.list.currentRow()
        return self.shown_rows[i] if 0 <= i < len(self.shown_rows) else None

    def show_league(self):
        g = self.current_league()
        item = self.tree.currentItem()
        keep = item.data(0, Qt.UserRole) if item and g and g[0] == self.club_scope else None
        self.club_scope = g[0] if g else None
        self.tree.clear()
        if self.logo:
            self.logo.setParent(None)
            self.logo = None
        if not g:
            return
        rid, cid, name, teams = g
        league = rid >= 0                    # (all clubs) and the "Others" groups are no league
        e = (self.project.recipe.get("edits", {}).get("leagues") or {}).get(str(rid), {})
        self.lname.setText(e.get("name", name) if league else "")
        self.lname.setEnabled(league)
        self.b_keep.setEnabled(league)
        self.b_undo.setEnabled(league)
        self.lwas.setText((_("In the game: %s") % name) if league else "")
        if league:
            self.show_league_logo(cid, e.get("logo"))
        q = self.search.text().strip().lower()
        cl = self.project.game_cl
        managers = club_managers(self.project)
        with signed_once(self.project):
            for tid in teams:
                if tid not in cl:
                    continue
                if not league and q and q not in cl[tid][0].lower():
                    continue
                it = QTreeWidgetItem()
                it.setData(0, Qt.UserRole, tid)
                it.setData(0, Qt.UserRole + 1, self.tree.topLevelItemCount() + 1)
                self.club_row(it, tid, managers)
                self.tree.addTopLevelItem(it)
                if tid == keep:
                    self.tree.setCurrentItem(it)
        self.filter_table()

    def show_league_logo(self, cid, path):
        game = getattr(self.app, "game", None)
        directory = world_dir(game, self.project.recipe.get("world")) if game else ""
        built = world_logo(directory, cid)
        field = self.logo = PictureField(path, 64, "(the game's own)", kept=built if path else None,
                                         project=self.project)
        self.logo_box.addWidget(field)
        if not path and built:
            field.default_preview = pixmap(built, field.size)
            field.show_it(notify=False)
        stock = league_artwork.for_game(game)
        if not stock:
            return

        def show_preview():
            if not isValid(self) or self.logo is not field:
                return
            preview = stock.preview(cid, field.size)
            if preview:
                field.default_preview = preview
                field.show_it(notify=False)

        def load_preview():
            shown = field.view.pixmap()
            if shown is None or shown.isNull():
                show_preview()
                if field.default_preview is None:
                    stock.request(game, [cid], self, show_preview)

        field.changed = load_preview
        load_preview()

    def filter_table(self, *_args):
        filter_clubs(self.tree, self.club_search.text(), (1, 2, 0))
        self.update_club_actions()

    def update_club_actions(self, *_args):
        item = self.tree.currentItem()
        valid = item is not None and not item.isHidden() and item.data(0, Qt.UserRole) in self.project.game_cl
        self.edit_button.setEnabled(valid)
        self.players_button.setEnabled(valid)

    def club_row(self, it, tid, managers=None):
        n, a = self.project.game_cl[tid]
        e = (self.project.recipe.get("edits", {}).get("clubs") or {}).get(str(tid), {})
        np = self.project.players().get(str(tid)) or {}
        # B69: the squad as it will be, not the number of changes (a signed player was counted
        # twice, in join and in edits: Kortrijk "51 players" with 30 in the world)
        k = any(np.get(x) for x in ("edits", "add", "remove", "join"))
        size = squad_size(self.project, tid) if k else None
        marks = ([_("name/crest")] if e else []) + ([_("%d players") % size if size is not None
                                                     else _("squad changed")] if k else [])
        sw = swap_of(self.project, tid)
        if sw is not None:
            marks.append(_("swaps with %s") % self.project.game_cl.get(sw, (str(sw),))[0])
        vals = [str(tid), e.get("name") or n, e.get("abbr") or a,
                os.path.basename(e["crest"]) if e.get("crest") else "", ", ".join(marks),
                e.get("coach") or (managers if managers is not None else club_managers(self.project)).get(tid, "")]
        for c, v in enumerate(vals):
            it.setText(c, v)
        it.setToolTip(1, _("Team ID: %s") % tid + ("   " + _("Crest: %s") % vals[3] if vals[3] else ""))
        pm = pixmap(e.get("crest"), 24, e.get("kit") or None)
        it.setIcon(1, pm if pm else QPixmap())

    def keep_league(self):
        g = self.current_league()
        if not g or g[0] < 0:
            return
        rid, cid, name, teams = g
        e = {}
        if self.lname.text().strip() and self.lname.text().strip() != name:
            e["name"] = self.lname.text().strip()
        if self.logo and self.logo.path:
            e["logo"] = self.logo.path
        if e:
            self.project.edits("leagues")[str(rid)] = e
        else:
            self.project.edits("leagues").pop(str(rid), None)
        self.project.touch()

    def undo_league(self):
        g = self.current_league()
        if g and g[0] >= 0:
            self.project.edits("leagues").pop(str(g[0]), None)
            self.project.touch()

    def selected_tid(self):
        it = self.tree.currentItem()
        if not it or it.isHidden():
            info(self, "Clubs", _("Pick a club in the list first: click its row, then the button."))
            return None, None
        return (it.data(0, Qt.UserRole), it) if it else (None, None)

    def edit_club(self):
        tid, it = self.selected_tid()
        if tid is None:
            return
        edit_game_club(self, tid)

    def club_context(self, tid):
        group = self.current_league()
        league = group if group and group[0] >= 0 else next(
            (row for row in self.project.game_lgs if tid in row[3]), None)
        context = {}
        if league is not None:
            edits = self.project.recipe.get("edits", {}).get("leagues") or {}
            context["league"] = edits.get(str(league[0]), {}).get("name", league[2])
            context["division"] = self.project.parent_tiers.get(league[0])
        elif group is not None and group[0] != ALL_CLUBS:
            context["league"] = group[2]
        item = self.tree.currentItem()
        if item is not None and item.data(0, Qt.UserRole) == tid:
            context["position"] = (item.data(0, Qt.UserRole + 1), self.tree.topLevelItemCount())
        return context

    def undo_club(self):
        tids = [it.data(0, Qt.UserRole) for it in self.tree.selectedItems()]
        for tid in tids:
            self.project.edits("clubs").pop(str(tid), None)
            self.drop_swap(tid)
        if tids:
            self.project.touch()                 # kept in the world's file (#140), the rows again
            self.select_club(tids[0])

    def select_club(self, tid):
        for i in range(self.tree.topLevelItemCount()):
            it = self.tree.topLevelItem(i)
            if it.data(0, Qt.UserRole) == tid:
                if it.isHidden():
                    self.club_search.clear()
                self.tree.setCurrentItem(it)
                self.tree.scrollToItem(it)
                return

    def drop_swap(self, tid):
        e = self.project.recipe.setdefault("edits", {})
        left = [p for p in e.get("swaps") or [] if tid not in (int(p[0]), int(p[1]))]
        if left:
            e["swaps"] = left
        else:
            e.pop("swaps", None)

    def swap_club(self):
        tid, it = self.selected_tid()
        if tid is None:
            return
        info = B.game_info(self.project.base)
        if tid not in info["league_of"]:
            error(self, "Swap leagues", _("This club plays in no league of the game."))
            return
        e = self.project.recipe.setdefault("edits", {})
        busy = {int(x) for p in e.get("swaps") or [] for x in p if tid not in (int(p[0]), int(p[1]))}
        for L in self.project.recipe["leagues"]:
            for g in L.get("game_clubs") or []:
                busy.add(int(g["id"]))
                if g.get("swap") not in (None, "") and not isinstance(g["swap"], dict):
                    busy.add(int(g["swap"]))
        if tid in busy:
            error(self, "Swap leagues", _("This club already plays in a new league of your world."))
            return
        d = SwapDialog(self, self.project, tid, busy)
        if not (d.finish() and d.picked is not None):
            return
        self.drop_swap(tid)
        e.setdefault("swaps", []).append([tid, d.picked])
        self.project.touch()

    def players(self):
        tid, it = self.selected_tid()
        if tid is not None:
            self.app.page("Players").show_club(str(tid))
            self.app.open_page("Players")


def names_only_said(line):
    """the build process's "only names ... changed since the last Build": the quick way, which always
    ends that Build (leaguebuilder.pictures_only), the world's ids as they were"""
    return isinstance(line, str) and line.startswith("only names")


def careers_said(line):
    """the build process's verdict on careers of the version before (leaguebuilder.keep_rows): True for
    "careers of it go on", False for "careers of ... do not go on", None for any other line"""
    if not isinstance(line, str) or not line.lstrip().startswith(("rows:", "warning: rows:")):
        return None
    if "do not go on" in line:
        return False
    return True if line.lstrip().startswith("rows: every competition") and "careers of it go on" in line else None


def career_note(info):
    """Before you play's first line. 08.12.2026 (FL Testovi, k050ac D1): after a Build of names only,
    a career saved before loaded with the new club, league and player names -- the ids stay, so it
    goes on; "keeps the old world" was wrong there. 08.12.2026 (FL Testovi, k050ag D1): the same after
    a whole Build whose tables the version before's rows kept (the log's "careers of it go on"): the
    GigaPack 1.0 career loaded, saved and loaded again after a restart"""
    if info.get("names_only"):
        return _("Only names changed: a career saved before goes on, with the new names.")
    if info.get("careers") is True:
        return _("A career saved before goes on: this Build kept the competitions of the world where they were.")
    return _("Start a new Master League career: a career saved before keeps the old world.")


class AfterBuild(QDialog):
    """what Build and install did, step by step, and what is left to do"""

    def __init__(self, parent, info):
        super().__init__(parent)
        from ..game import Game
        from .. import VERSION
        self.setWindowTitle(_("Build finished"))
        self.setMinimumWidth(620)
        v = QVBoxLayout(self)
        v.setContentsMargins(24, 20, 24, 18)
        v.setSpacing(12)
        top = QLabel(_("BUILD FINISHED · %d s") % info.get("secs", 0))
        top.setObjectName("eyebrow")
        v.addWidget(top)
        # 26.11.2026 (the exe test of 242959dd): the last place still saying "_FL26Megapack is installed."
        shown = shown_world(getattr(parent, "app", None), info["world"])
        t = QLabel(_("%s is installed.") % shown)
        t.setObjectName("bigtitle")
        t.setWordWrap(True)
        v.addWidget(t)
        running = info["running"] if "running" in info else Game.running()[0]   # (Build's worker asked)
        steps = [("ok", _("World built"), shown),
                 ("ok", _("Leagues and clubs"), _("%d leagues · %d new clubs") % (info["leagues"], info["clubs"])),
                 ("ok", _("Modules installed and switched on"), _("version %s") % VERSION),
                 ("ok", _("In the game"), _("switched on in sider.ini"))]
        steps.append(("warn", _("The game is running with the old world: restart it to play the new one"), "")
                     if running else ("ok", _("Start the game to play it"), ""))
        import time
        from .. import game as G
        self.world = info["world"]
        self.edit = info["edit"] if "edit" in info else G.old_edit(time.time() - info.get("secs", 0) - 5)
        # EDIT7 (01.12.2026): an Edit save made without the world's clubs, whatever its age (Build
        # worked it out off the window's thread: game.edit_without_world)
        no_world = info.get("edit_no_world")
        if no_world and not info.get("edit_old"):
            self.edit = no_world
            warns = [_("An Edit save made without this world's clubs is in the game's save folder (no "
                       "EDIT00000000.fl26x next to it). In Edit mode a change to a club the world added is "
                       "not saved: Save goes back to the menu. Move it aside: the game then makes a new Edit "
                       "save with every club of the world.")]
        elif self.edit:
            # B348 (07.11.): an Edit save of the world's older build lists players the new build no
            # longer has -- a new Master League crashed at its first match (0x141333485, an empty
            # line-up), not only showed old names
            # in Before you play, not in the steps: a step row is one line and cut the warning off
            warns = [_("An Edit save from before this Build can crash a new Master League: its squads "
                       "can list players this world no longer has. Move it aside before you start a career."),
                     _("An Edit save from before this Build is in the game's save folder. It hides "
                       "the new squads and names in Exhibition and Edit mode, and clubs added since "
                       "are missing from Other European: move it aside. A new Edit save, made after "
                       "this Build, has them all.")]
        else:
            warns = []
        box = QFrame()
        box.setObjectName("card")
        bv = QVBoxLayout(box)
        bv.setContentsMargins(18, 6, 18, 6)
        for n, (kind, text, right) in enumerate(steps):
            h = QHBoxLayout()
            h.setContentsMargins(0, 8, 0, 8)
            mark = QLabel("✓" if kind == "ok" else "!")
            mark.setObjectName("tick_" + kind)
            mark.setFixedWidth(22)
            h.addWidget(mark)
            lab = QLabel(text)
            lab.setWordWrap(True)
            h.addWidget(lab, 1)
            r = QLabel(right)
            r.setObjectName("subtle")
            h.addWidget(r)
            bv.addLayout(h)
            if n < len(steps) - 1:
                line = QFrame()
                line.setObjectName("rowline")
                bv.addWidget(line)
        v.addWidget(box)
        note = QFrame()
        note.setObjectName("bluecard")
        nv = QVBoxLayout(note)
        nv.setContentsMargins(18, 12, 18, 12)
        h2 = QLabel(_("Before you play"))
        h2.setObjectName("cardtitle")
        nv.addWidget(h2)
        for text in warns:
            l = QLabel("! " + text)
            l.setObjectName("tick_warn")
            l.setWordWrap(True)
            nv.addWidget(l)
        for text in [career_note(info)] + info.get("notes", []):
            l = QLabel(text)
            l.setWordWrap(True)
            nv.addWidget(l)
        v.addWidget(note)
        bb = QHBoxLayout()
        bb.addStretch(1)
        if self.edit:
            self.b_edit = QPushButton(_("Move the Edit save aside"))
            self.b_edit.clicked.connect(self.edit_aside)
            bb.addWidget(self.b_edit)
        if running:
            b = QPushButton(_("Close the game"))
            b.clicked.connect(self.close_game)
            bb.addWidget(b)
        ok = QPushButton(_("Done"))
        ok.setObjectName("primary")
        ok.clicked.connect(self.accept)
        bb.addWidget(ok)
        v.addLayout(bb)

    def edit_aside(self):
        from .. import game as G
        try:
            name = G.edit_aside(self.world)
        except OSError as e:
            if not denied(self, e):                   # a game under Program Files (B43)
                error(self, "Move the Edit save aside", str(e))
            return
        self.b_edit.setEnabled(False)
        info(self, "Move the Edit save aside",
             _("The Edit save is now %s, in the same folder. The game makes a new one; to get the old one "
               "back, rename it to EDIT00000000.") % name)

    def close_game(self):
        from ..game import EXE_NAMES
        import subprocess
        if ask(self, "Close the game", _("Close the game now? Anything not saved in it is lost.")):
            for n in EXE_NAMES:
                subprocess.run(["taskkill", "/im", n], capture_output=True, creationflags=0x08000000)
            self.accept()


FOR_MODDERS = ("For modders. Build and install makes a world of your own from your leagues, clubs and players. "
               "To play a ready modpack you do not need it: My world > + Add... its zip, then Start the game.")


class Build(BuilderPage):
    title = "Build"
    hint = ("Make a world of your own from your leagues and put it in the game. Build and install does all "
            "of it in one go; the steps one at a time and Export the world are under Step by step.")
    help = ("The steps, in order:\n"
            "0. Install the modules: puts Mod Studio's modules into sider. Once, and again after every new "
            "version of Mod Studio.\n"
            "1. Check the plan: reads your leagues and says what will be built and what is wrong. It changes "
            "nothing.\n"
            "2. Build the world: writes your leagues, clubs, players, cups and pictures into a folder in "
            "SiderAddons\\livecpk.\n"
            "3. Switch it on: adds the world to sider.ini, so the game loads it.\n"
            "4. After a start: start the game, then press this. It reads sider.log and says whether every "
            "module worked.\n\n"
            "After building again, start a new Master League career: a career saved before keeps the old world.")

    zip_notice = True       # B487c: Make it editable... does not carry these changes (ui.Page)

    def __init__(self, app):
        super().__init__(app)
        # 0.2.4: Build is for modders; a player with a ready modpack never needs it (beta testers
        # pressed Build and install on an installed Modpack, 14.10.)
        note = QLabel(_(FOR_MODDERS))
        note.setWordWrap(True)
        note.setObjectName("banner_warn")
        self.outer.addWidget(note)
        self.steps = []
        # 0.2.4: three to a row, so no button is cut off at the window's usual 1080 width (exe test)
        bar = QGridLayout()
        for text, fn, kind in (("0. Install the modules", self.do_install, None),
                               ("1. Check the plan", self.do_plan, None),
                               ("2. Build the world", self.do_build, None),
                               ("3. Switch it on", self.do_on, None),
                               ("4. After a start: check", self.do_check, None)):
            b = QPushButton(_(text))
            if kind:
                b.setObjectName(kind)
            b.clicked.connect(fn)
            bar.addWidget(b, len(self.steps) // 3, len(self.steps) % 3)
            self.steps.append(b)
        b = QPushButton(_("Export the world..."))
        b.setToolTip(_("One .zip of the built world for another PC: the world folder, its world file with the "
                       "players who get a generated face, and a read-me. The other PC installs it on Import "
                       "your world and needs Mod Studio's modules (the face pack)."))
        b.clicked.connect(self.do_export)
        bar.addWidget(b, 1, 2)
        self.steps.append(b)
        # 0.2.4: which world Build and install makes, right above the button (exe test 14.10.: the
        # page did not say which world was open, only a small "World ...: built" under the steps)
        self.what = QLabel()
        self.what.setWordWrap(True)
        self.what.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.what.setStyleSheet("font-size: 11pt;")
        self.outer.addWidget(self.what)
        # 0.2.4: where a world of your own starts (exe test 14.10.: the page built the open world
        # and said nothing of how to make one)
        start = QHBoxLayout()
        for text, fn in (("New world", self.new_world), ("Open a world...", lambda: self.app.page("NewLeagues").open_recipe()),
                         ("Add leagues", lambda: self.app.open_page("Leagues"))):
            b = QPushButton(_(text))
            b.clicked.connect(fn)
            start.addWidget(b)
            self.steps.append(b)
        start.addWidget(hint(_("A world of your own: New world, then add its leagues on the Leagues tab. "
                               "Build and install puts it in the game.")), 1)
        self.outer.addLayout(start)
        one = QHBoxLayout()
        self.b_all = QPushButton(_("Build and install"))
        self.b_all.setObjectName("primary")
        self.b_all.setStyleSheet("font-size: 10pt; font-weight: bold; padding: 9px 24px;")
        self.b_all.setToolTip(_("Installs the modules, builds the world, switches it on and says what is left"))
        self.b_all.clicked.connect(self.build_all)
        self.steps.append(self.b_all)
        one.addWidget(self.b_all)
        one.addWidget(hint(_("Puts Mod Studio's modules in, builds your world and switches it on in the game.")), 1)
        self.outer.addLayout(one)
        cards = QHBoxLayout()
        cards.setSpacing(14)
        clc = FitCard()
        clc.setObjectName("card")
        cl = QVBoxLayout(clc)
        cl.setContentsMargins(18, 14, 18, 14)
        cl.setSpacing(8)
        t2 = QLabel(_("New clubs"))
        t2.setObjectName("cardtitle")
        cl.addWidget(t2)
        cards.addWidget(clc)
        # the cards scroll on their own: on a short window (Windows scaling up) they kept their
        # height and ran over the log under them (LaraCroft, 06.10.)
        holder = QWidget()
        holder.setLayout(cards)
        cards.setContentsMargins(0, 0, 0, 0)
        sa = QScrollArea()
        sa.setWidgetResizable(True)
        sa.setFrameShape(QScrollArea.NoFrame)
        sa.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        sa.setWidget(holder)
        sa.setStyleSheet("QScrollArea, QScrollArea > QWidget > QWidget { background: transparent; }")
        self.cards_area, self.cards_holder = sa, holder
        # 0.2.4: the one button in sight; the world's options and the single steps one click away
        self.opts = Fold("World options: country cups, kits and faces of the new clubs",
                         app, "build_opts")
        self.opts.body.addWidget(sa, 10)
        self.outer.addWidget(self.opts)
        self.stepfold = Fold("Step by step, and Export the world", app, "build_steps")
        # a wrapped hint above the buttons made the layout cut off their second row: it is the tooltip
        self.stepfold.head.setToolTip(_("What Build and install does, one step at a time (the ? next to "
                                        "the title says what each step does). Export the world makes one "
                                        ".zip of your world for other people."))
        barw = QWidget()
        bar.setContentsMargins(0, 0, 0, 0)
        barw.setLayout(bar)
        barw.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)   # the second row is not squeezed
        self.stepfold.body.addWidget(barw)
        self.outer.addWidget(self.stepfold)
        self.cupdraw = QComboBox()
        for v, t in (("seeded", _("Seeded: top division clubs meet the lower leagues first")),
                     ("random", _("Random: a blind draw")),
                     ("off", _("Off: as the game fills it (list order)"))):
            self.cupdraw.addItem(t, v)
        self.cupdraw.currentIndexChanged.connect(self.set_cupdraw)
        draw_label = QLabel(_("Country cup draw"))
        draw_label.setBuddy(self.cupdraw)
        self.cupdraw.setAccessibleName(_("Country cup draw"))
        self.cupdraw_row = noted(draw_label, self.cupdraw,
                                hint(_("the national cups of your leagues; seeded also spreads the top "
                                       "clubs over both halves of the bracket")))
        self.opts.body.insertWidget(0, self.cupdraw_row)
        from .world_presentation import LeagueNavigation
        self.league_navigation = LeagueNavigation(self.project)
        self.opts.body.insertWidget(1, self.league_navigation)
        self.mkits = QCheckBox(_("Kits made in the clubs' colours"))
        tip = ("On (with Kit Server installed): every new club without kits of its own gets home, away, third and "
               "goalkeeper kits made in its shirt colours (or its crest's), with its crest on the chest, when the "
               "world is switched on. A crest you change later goes on the kits at the next switch-on.")
        self.mkits.setToolTip(_(tip))
        self.mkits.toggled.connect(self.set_mkits)
        cl.addWidget(noted(self.mkits, helpmark(tip), hint(_("a whole league's kits at once, with the crest on the "
                                                             "chest; off = the new clubs keep the kit borrowed "
                                                             "from the game"))))
        self.rkits = QCheckBox(_("Kits made for clubs in a game club's place"))
        tip = ("On: a club that took the place of a club of the game (NewLife's Bring the game's leagues to this "
               "season) gets kits made in its own colours, as a new club does. Off: it keeps the kit of the game "
               "or of your kit pack for that place, which can be the kit of the club that left.")
        self.rkits.setToolTip(_(tip))
        self.rkits.toggled.connect(self.set_rkits)
        cl.addWidget(noted(self.rkits, helpmark(tip), hint(_("off = the kit of the club that left stays; "
                                                             "takes effect when the world is switched on"))))
        self.ekits = QCheckBox(_("Plain kits to change in Edit mode"))
        self.ekits.setToolTip(_("On: the new clubs get no kit borrowed from a club of the game. A borrowed kit is "
                                "a licensed one, and the game's Edit mode refuses it (\"You cannot edit this "
                                "strip\"). Without one each new club wears a plain kit that Edit > Teams > Strip "
                                "changes like any other, Paste Image included. Build again after changing this."))
        self.ekits.toggled.connect(self.set_ekits)
        cl.addWidget(noted(self.ekits, helpmark(
            "On: the new clubs get no kit borrowed from a club of the game. A borrowed kit is "
            "a licensed one, and the game's Edit mode refuses it (\"You cannot edit this "
            "strip\"). Without one each new club wears a plain kit that Edit > Teams > Strip "
            "changes like any other, Paste Image included. Build again after changing this."),
            hint(_("instead of the kits above: with this on, Kit Server does not dress the new "
                   "clubs, so the made kits are switched off"))))
        self.ekits.toggled.connect(lambda on: self.mkits.setEnabled(not on))
        self.ekits.toggled.connect(lambda on: self.rkits.setEnabled(not on and self.mkits.isChecked()))
        self.mkits.toggled.connect(lambda on: self.rkits.setEnabled(on and not self.ekits.isChecked()))
        self.pfaces = QCheckBox(_("Faces from the regen face pack for new players"))
        tip = ("On: every new player without a face of his own gets a face of the regen face pack by his "
               "nationality. Off: new players keep the look the game gives them, or the one you set in the "
               "game's Edit mode (it was covered by a pack face in Master League).")
        self.pfaces.setToolTip(_(tip))
        self.pfaces.toggled.connect(self.set_pfaces)
        cl.addWidget(noted(self.pfaces, helpmark(tip), hint(_("off = the looks from Edit mode stay; "
                                                               "takes effect at the next Build"))))
        # 0.2.5 (mato 27.10.): more than 30 players at a new club, up to 35 (40 is the game's wall for
        # one club, and a club at it can sign nobody)
        self.squad = QSpinBox()
        self.squad.setRange(B.SQUAD_BASE, B.SQUAD_MAX)
        tip = ("How many players each new club has: 30, or more up to 35. A NewLife league you added before "
               "keeps the squads it was added with until NewLife Database > More > Update my leagues takes "
               "them again at the new size. Build again and start a new career after changing this.")
        self.squad.setToolTip(_(tip))
        self.squad.valueChanged.connect(self.set_squad)
        cl.addWidget(noted(QLabel(_("Players per new club")), self.squad, helpmark(tip),
                           hint(_("30 to 35; takes effect at the next Build"))))
        self.b_euro = QPushButton(_("Build only the European cups..."))
        self.b_euro.setToolTip(_("A world with nothing but the new Champions League and Europa League (league "
                                 "phase of 36 and play-off) and, when enabled in Cups > Continental > UEFA, the Conference League: "
                                 "no new leagues, the game's clubs and leagues as they are. Your own world is "
                                 "not changed."))
        self.b_euro.clicked.connect(self.do_europe_only)
        self.stepfold.body.addWidget(noted(self.b_euro, helpmark(
            "A world with nothing but the new Champions League and Europa League (league "
            "phase of 36 and play-off) and, when enabled in Cups > Continental > UEFA, the Conference League: "
            "no new leagues, the game's clubs and leagues as they are. Your own world is "
            "not changed."), hint(_("a world with just the new European format and the game's own leagues and "
                                         "clubs: no new leagues"))))
        cl.addStretch(1)
        self.state = hint("")
        self.outer.addWidget(self.state)
        # Build simplifications (jibibi, vmican 19.10.): every problem of the plan in one list, each
        # with where it is and Go there, instead of the first one in the log and the next after it
        self.prob_box = QWidget()
        pv = QVBoxLayout(self.prob_box)
        pv.setContentsMargins(0, 0, 0, 0)
        ph = QHBoxLayout()
        self.prob_title = QLabel("")
        self.prob_title.setWordWrap(True)
        self.prob_title.setObjectName("banner_warn")
        self.b_go = QPushButton(_("Go there"))
        self.b_go.setToolTip(_("Opens the page of the problem picked, at its league, club or players"))
        self.b_go.clicked.connect(self.go_there)
        ph.addWidget(self.prob_title, 1)
        ph.addWidget(self.b_go)
        pv.addLayout(ph)
        self.problems = QTreeWidget()
        self.problems.setRootIsDecorated(False)
        self.problems.setAlternatingRowColors(True)
        self.problems.setHeaderLabels([_("Where"), _("Problem")])
        self.problems.setColumnWidth(0, 260)
        self.problems.setMaximumHeight(180)
        self.problems.itemDoubleClicked.connect(lambda *_a: self.go_there())
        self.problems.currentItemChanged.connect(
            lambda it, _o: self.b_go.setEnabled(bool(it and it.data(0, Qt.UserRole))))
        pv.addWidget(self.problems)
        self.prob_box.hide()
        self.outer.addWidget(self.prob_box)
        self.out = QPlainTextEdit()
        self.out.setObjectName("log")
        self.out.setReadOnly(True)
        self.out.setMinimumHeight(140)
        self.outer.addWidget(self.out, 1)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        # all the cards need when the window has room for them, so no scroll bar and no gap
        need = self.cards_holder.heightForWidth(self.cards_area.viewport().width())
        if need > 0:
            self.cards_area.setMaximumHeight(need + 2)

    def shown(self):
        self.need_tables()
        self.refresh()

    def set_cupdraw(self, i):
        v = self.cupdraw.itemData(i)
        if (self.project.recipe.get("cup_draw") or "seeded") != v:
            if v == "seeded":
                self.project.recipe.pop("cup_draw", None)
            else:
                self.project.recipe["cup_draw"] = v
            self.project.touch()

    def set_squad(self, n):
        if B.squad_of(self.project.recipe) != n:
            if n == B.SQUAD_BASE:
                self.project.recipe.pop("squad", None)
            else:
                self.project.recipe["squad"] = n
            self.project.touch()

    def set_ekits(self, on):
        if bool(self.project.recipe.get("editable_kits")) != on:
            if on:
                self.project.recipe["editable_kits"] = True
            else:
                self.project.recipe.pop("editable_kits", None)
            self.project.touch()

    def set_pfaces(self, on):
        if (self.project.recipe.get("pack_faces") is not False) != on:
            if on:
                self.project.recipe.pop("pack_faces", None)
            else:
                self.project.recipe["pack_faces"] = False
            self.project.touch()

    def set_mkits(self, on):
        if (self.project.recipe.get("make_kits") is not False) != on:
            if on:
                self.project.recipe.pop("make_kits", None)
            else:
                self.project.recipe["make_kits"] = False
            self.project.touch()

    def set_rkits(self, on):
        if (self.project.recipe.get("replaced_kits") is not False) != on:
            if on:
                self.project.recipe.pop("replaced_kits", None)
            else:
                self.project.recipe["replaced_kits"] = False
            self.project.touch()

    def ready_live(self):
        """the switched-on worlds that came ready from Install mods (a zip): Build only switches
        such a world off, or builds the open recipe over it"""
        from .. import installer as I
        g = self.app.game
        if not g.ok():
            return []
        try:
            return [w for w in self.project.live_worlds() if I.ready_world(g, w)]
        except Exception:
            return []

    def ready_blocks(self, asks=True):
        """Build is not for a ready world: say what to do instead (beta testers pressed Build after
        installing the Modpack and lost it); True when the step must not run.
        B60: only the ready world itself is blocked. Another world (NewLife, a new world) may be
        built while a ready world is on: that switches the ready one off, and Put in the game on its
        card brings it back with its careers (each world keeps its own save folder), so the user is
        asked instead of sent round through another world first. asks=False: the step switches
        nothing (the plan), so it just runs."""
        ready = self.ready_live()
        if not ready:
            return False
        w = ", ".join(shown_world(self.app, x) for x in ready)
        mine = self.project.recipe.get("world", "").strip()
        if mine not in ready:
            if not asks:
                return False
            return not ask(self, "Build", _(
                "%s is in the game now: a ready world, installed from a zip.\n\nBuilding %s puts %s in "
                "the game instead and switches %s off. Nothing of it is deleted: it stays in My world, "
                "and Activate on its card brings it back, with its own Master League careers.\n\n"
                "Build %s?") % (w, mine, mine, w, mine))
        info(self, "Build", _("%s is on: a ready world, installed from a zip. It is built already: press "
                              "Start the game and start a new Master League.\n\nBuild makes the world of your own "
                              "leagues and would switch %s off. To build your own leagues, put your own "
                              "world in the game first (My world > Activate), or remove the ready one "
                              "(My world > More > Import a world zip > Remove).") % ((shown_world(self.app, w),) * 2)
             + "\n\n" + _("To change %s itself: My world > Make it editable...") % shown_world(self.app, w))
        return True

    def refresh(self):
        g = self.app.game
        w = self.project.recipe.get("world", "")
        self.cupdraw.blockSignals(True)
        self.cupdraw.setCurrentIndex(max(0, self.cupdraw.findData(self.project.recipe.get("cup_draw") or "seeded")))
        self.cupdraw.blockSignals(False)
        self.league_navigation.refresh()
        self.ekits.blockSignals(True)
        self.ekits.setChecked(bool(self.project.recipe.get("editable_kits")))
        self.ekits.blockSignals(False)
        self.squad.blockSignals(True)
        self.squad.setValue(B.squad_of(self.project.recipe))
        self.squad.blockSignals(False)
        self.mkits.blockSignals(True)
        self.mkits.setChecked(self.project.recipe.get("make_kits") is not False)
        self.mkits.blockSignals(False)
        self.mkits.setEnabled(not self.ekits.isChecked())
        self.rkits.blockSignals(True)
        self.rkits.setChecked(self.project.recipe.get("replaced_kits") is not False)
        self.rkits.blockSignals(False)
        self.rkits.setEnabled(self.mkits.isChecked() and not self.ekits.isChecked())
        self.pfaces.blockSignals(True)
        self.pfaces.setChecked(self.project.recipe.get("pack_faces") is not False)
        self.pfaces.blockSignals(False)
        built = os.path.exists(os.path.join(g.livecpk_dir, w)) if g.ok() else False
        missing = B.modules_missing(g.folder) if g.ok() else []
        bits = [_("World %s: %s") % (shown_world(self.app, w), _("built") if built else _("not built yet"))]
        if g.ok():
            # (the same answer as the box at the top: this line said "installed" beside "3 older"
            # there, it only looked at sider.ini; UI tour 11.11.)
            from .. import checks
            state = checks.modules_state(g) if not missing else None
            if missing:
                say = _("%d missing: Home > Install now") % len(missing)
            elif state and state["missing"]:
                say = _("%d missing: Home > Install now") % len(state["missing"])
            elif state and state["changed"]:
                say = _("%d older") % len(state["changed"])
            elif state and state["off"]:
                say = _("%d off") % len(state["off"])
            else:
                say = _("installed")
            bits.append(_("Mod Studio's modules: %s") % say)
        r = self.project.recipe
        # the world's name and size are on its card in My world, above the tabs
        self.what.setText(html.escape(self.file_text(w), quote=False))
        mine = r.get("world", "").strip()
        ready = [x for x in self.ready_live() if x == mine]      # B60: only the ready world itself
        seen = [shown_world(self.app, x) for x in ready]          # "GigaPack 1.0", not _FL26Megapack (26.11.)
        for b in self.steps[1:4] + [self.b_all]:          # plan, build, switch on, Build and install
            b.setEnabled(not ready)
            b.setToolTip(_("Off: %s is a ready world from Import your world. It is built already.") % ", ".join(seen)
                         if ready else "")
        if ready:
            bits.insert(0, _("%s came from a zip and is built already: no Build needed. To play it, press Activate "
                             "on its card, then Start the game. Changes made on the tabs do not reach a zip world "
                             "yet.") % ", ".join(seen))
        self.state.setText("   ·   ".join(bits))
        self.app.update_world_bar()

    def new_world(self):
        """an empty world, then the Leagues page to add its leagues"""
        was = self.project.recipe
        self.app.page("NewLeagues").new_recipe()
        if self.project.recipe is not was:
            self.app.open_page("Leagues")

    def file_text(self, w):
        """where the open world is kept: its own file, or the copy the last Build kept"""
        if self.project.path:
            return _("File: %s") % self.project.path
        kept = os.path.join(self.project.copies_dir(), w + ".json")
        if os.path.exists(kept):
            return _("File: Mod Studio's copy from the last Build (%s)") % kept
        return _("File: not saved yet")

    def say(self, text, kind=None):
        if kind is not None:
            return super().say(text, kind)
        self.out.appendPlainText(tr(str(text)))

    def plan(self):
        return plan_of(*self.plan_args(), src=getattr(self.project, "path", None))

    def plan_args(self):
        """what plan() works from, after the checks that read the window (the page's own state):
        (recipe, the game's tables, the game)"""
        self.app.page("NewLeagues").set_world()
        r = self.project.recipe
        if self.project.base is None:
            raise B.BuildError(_("no game tables -- Settings > Unpack the game's tables"))
        if not self.app.game.ok():
            raise B.BuildError(_("no game folder -- Game > Choose the game folder"))
        if not r["world"].startswith("_FL26"):
            raise B.BuildError(_("the world name must start with _FL26"))
        if not r["leagues"] and not B.has_edits(r):
            raise B.BuildError(_("nothing to build: add a league or change one of the game's -- or, for "
                                 "the new European cups alone, press \"Only the new European cups...\""))
        # mato 07.11.: a recipe made for FL 2027 (the Megapack's says "game": "fl27") is not built in FL26
        want = str(r.get("game") or "").lower()
        have = "fl27" if B.is_fl27(self.app.game.folder) else "fl26"
        if want in ("fl26", "fl27") and want != have:
            raise B.BuildError((_("%s is a recipe for FL 2027: choose FL 2027's folder (Game ▾) and Build there.")
                                if want == "fl27" else
                                _("%s is a recipe for FL26: choose FL26's folder (Game ▾) and Build there."))
                               % r["world"])
        return r, self.project.base, self.app.game

    def plan_bg(self, then, busy, installing=False):
        """plan() and the NewLife clubs' ids pinned (pin_newlife) in a worker, then(pl) on the window's
        thread. B480 (16.11.2026): on the window's thread the GigaPack's plan stood it still 2.4 s
        after the Build click (lbplayers.check and newlife_tids under leaguebuilder.plan; the stall
        recorder). The Build buttons are off meanwhile; a BuildError is said as before. installing: Build
        and install, which puts the pack's modules in first -- the plan counts on their caps set (B613)"""
        def said(e):
            self.out.clear()
            self.say(_("error: %s") % tr(str(e)))
            self.show_problems(e)
            if not getattr(e, "problems", None):
                # B533 (27.11.2026, rc0411c D3b: a league taken out of the GigaPack, then Build and install
                # "did nothing" -- the plan's error was only in the log, under the page's fold): a box
                error(self, "Build", _("Build did not start:") + "\n\n" + tr(str(e)))
        try:
            args = self.plan_args()
        except B.BuildError as e:
            said(e)
            return
        back = self._hold(busy)
        gen = [getattr(self.project, "_gen", 0)]
        src = getattr(self.project, "path", None)

        def moved():
            """the recipe changed while the worker read it (the other pages stay usable): plan again"""
            if getattr(self.project, "_gen", 0) == gen[0] and self.project.recipe is args[0]:
                return False
            back()
            self.plan_bg(then, busy, installing)
            return True

        def job(_progress):
            try:
                with (B.planning_install(args[2].folder) if installing else contextlib.nullcontext()):
                    pl = plan_of(*args, src=src)
                return pl, B.pin_newlife(args[0], args[1], pl)
            except B.BuildError as e:
                return e

        def done(r):
            if not isinstance(r, B.BuildError) and r[1]:
                same = getattr(self.project, "_gen", 0) == gen[0]
                self.project.touch()       # NewLife clubs keep these world ids from now on
                if same:
                    gen[0] = getattr(self.project, "_gen", 0)
            if moved():
                return
            back()
            if isinstance(r, LineageAsk):
                said(r)
                if self.ask_lineage(r.ask, self.project.recipe):
                    self.plan_bg(then, busy, installing)
                return
            if isinstance(r, B.BuildError):
                said(r)
                return
            then(r[0])

        def failed(tb):
            if moved():
                return
            back()
            self.out.clear()
            self.say(_("unexpected error:") + "\n" + tb)
        run_job(job, done, failed)

    def ask_lineage(self, e, recipe, root=None):
        """review 18.11.2026: find met a ledger of the world's name with half of this recipe's leagues and
        clubs (idledger.LedgerAsk). Two buttons: "It is that world" puts its lineage in the recipe
        (id_lineage), "A different world" puts it in id_not_lineages; root: a built world that is not
        the open recipe -- its plan gets it (idledger.stamp_plan). True when one was pressed"""
        import idledger
        box = QMessageBox(self)
        box.setWindowTitle(_("Ids of the world"))
        box.setText(tr(str(e)) + "\n\n" + _("It is that world: this Build and export follow version %s and keep "
                                            "its ids (Install offers an Update where they are kept). A different "
                                            "world: its ids are left out and this one starts its own.") % e.version)
        same = box.addButton(_("It is that world"), QMessageBox.AcceptRole)
        other = box.addButton(_("A different world"), QMessageBox.DestructiveRole)
        box.addButton(QMessageBox.Cancel)
        box.exec()
        if box.clickedButton() is same:
            put = {idledger.LINEAGE_KEY: e.lineage}
        elif box.clickedButton() is other:
            put = {idledger.NOT_LINEAGES_KEY: sorted(set(recipe.get(idledger.NOT_LINEAGES_KEY) or []) | {e.lineage})}
        else:
            return False
        if root:
            idledger.stamp_plan(root, put)
        else:
            recipe.update(put)
            self.project.touch()
        return True

    def _hold(self, busy):
        """the Build buttons off and the bottom bar busy while a worker gets a Build ready; returns
        what puts them back"""
        was = [(b, b.isEnabled()) for b in self.steps]
        for b in self.steps:
            b.setEnabled(False)
        self.app.busy(True, busy)

        def back():
            self.app.busy(False)
            for b, on in was:
                b.setEnabled(on)
        return back

    def keep_copy_bg(self, then, busy):
        """Project.keep_copy with the recipe's text made by a worker (B480: 2.1-2.4 s of a stopped
        window after "Build and install?" with the GigaPack, json.dumps under keep_copy); then(path
        or None) on the window's thread"""
        back = self._hold(busy)

        def got(path):
            back()
            then(path)
        self.project.keep_copy_bg(got)

    def do_europe_only(self):
        """#36: the new European format with the game's own leagues and clubs, and nothing else.
        An empty recipe builds just that (leaguebuilder.build always reshapes the European cups),
        so this builds one into a world of its own and leaves the recipe being edited alone."""
        if self.ready_blocks():
            return
        from PySide6.QtWidgets import QInputDialog
        title = _("Only the new European cups...")
        if self.project.base is None:
            error(self, title, _("no game tables -- Settings > Unpack the game's tables"))
            return
        if not self.app.game.ok():
            error(self, title, _("no game folder -- Game > Choose the game folder"))
            return
        uecl = bool(self.project.recipe.get("uecl", True))
        name, ok = QInputDialog.getText(
            self, title, _("A world with the new Champions League and Europa League%s and the game's own "
                           "leagues and clubs. Only one world can be in the game, so this is instead of "
                           "a world with new leagues.\n\nName of the world:")
            % (_(" and the Conference League") if uecl else ""), text=EURO_WORLD)
        name = (name or "").strip()
        if not ok or not name:
            return
        if not name.startswith("_FL26"):
            error(self, title, _("the world name must start with _FL26"))
            return
        if name == self.project.recipe.get("world"):
            error(self, title, _("%s is the world you are editing: pick another name.") % name)
            return
        if not can_write(self, self.app.game):
            return
        out = os.path.join(self.app.game.livecpk_dir, name)
        replace = os.path.exists(out)
        if replace and not ask(self, title, _("%s exists. Build it again?") % name):
            return
        try:
            pl = B.plan({"world": name, "leagues": [], "edits": {}, "players": {}, "uecl": uecl,
                         "uecl_logo": self.project.recipe.get("uecl_logo"),
                         "uecl_name": self.project.recipe.get("uecl_name"),
                         "game_cups": self.project.recipe.get("game_cups") or [],
                         "game_europe": self.project.recipe.get("game_europe") or {}}, self.project.base)
        except B.BuildError as e:
            self.out.clear()
            self.say(_("error: %s") % tr(str(e)))
            self.show_problems(e)
            return
        game, base = self.app.game.folder, self.project.base

        def go(log):
            log(B.describe(pl, base, game))
            note = database_note(self.project)
            if note:
                log("\n" + note + "\n")
            log(_("building ..."))
            apart.build(pl, base, game, replace, log)
            self.project.drop_names()
            log("\n" + _("Next: switch %s on (it takes the place of any other world), then start the game "
                          "and start a new Master League career.") % name)

        def switch():
            # the save folder goes with the world (mato 15.10.): refused here, before the question,
            # when it cannot (the game running, a save_<world> name taken)
            sw = save_switch(self, self.app, name, title=title)
            if sw is None:
                return
            text = _("Put %s in the game (switch it on in sider.ini)?") % name
            if sw.ask_text():
                text += "\n\n" + sw.ask_text()
            if ask(self, title, text):
                def on(log):
                    snapshot(self.app.game.ini_path, "Your world: switch on " + name, self.app.game.sider_dir)
                    self.switch_with_saves(sw, name, log, redraw=True)     # right after a Build (B213)
                    self.project.drop_names()
                    log("\n" + _("Start the game, then 4. check."))
                self.run(on)
                self.app.bus.ini_changed.emit()
                save_note(self, sw)
        self.run(go, background=True, done=switch)

    def where_text(self, w):
        """a problem's place as the list shows it: the league and club, the club of the game by name
        and team id, both (mato 21.10.: the ids stay visible)"""
        game = self.project.game_cl or {}
        label = lambda t: "%s (%d)" % (game[t][0], t) if t in game else str(t)
        if "players" in w:
            k = str(w["players"])
            if k.isdigit():
                return _("players of %s") % label(int(k))
            lg, _s, n = k.rpartition("/")
            return _("players of %s") % (_("%s, club %d") % (lg, int(n) + 1) if n.isdigit() else k)
        if "place" in w:
            return _("%s, club %d") % (w["league"], w["place"] + 1)
        if "league" in w:
            return w["league"]
        if "club" in w:
            return label(w["club"])
        return ""

    def show_problems(self, err=None):
        """the plan's problems (leaguebuilder.PlanProblems) in the list above the log; None or
        another error: the list goes"""
        self.problems.clear()
        probs = getattr(err, "problems", None)
        if (not probs and isinstance(err, B.BuildError) and str(err)
                and not isinstance(err, (B.LedgerProblems, LineageAsk))):
            # k050x E2 (07.12.2026, B601): a Build that stopped on one error said it only as the last
            # line of the log, under the window's edge at its first size, with "Ready" below it. Now
            # it is the list's one row (B601 tells which page to open in its own words). The Retire
            # and the world questions keep their own boxes
            probs = [(str(err), {})]
        if not probs:
            self.prob_box.hide()
            return
        for text, w in probs:
            it = QTreeWidgetItem([self.where_text(w), tr(text)])
            it.setData(0, Qt.UserRole, w or None)
            it.setToolTip(1, tr(text))
            self.problems.addTopLevelItem(it)
        self.prob_title.setText(_("%d problems to put right before Build. Go there (or a double-click) opens the "
                                  "page of the one picked; then Check the plan again.") % len(probs)
                                if len(probs) > 1 else
                                _("1 problem to put right before Build. Go there (or a double-click) opens its "
                                  "page; then Check the plan again."))
        self.problems.setCurrentItem(self.problems.topLevelItem(0))
        self.b_go.setEnabled(bool(probs[0][1]))
        self.prob_box.show()

    def go_there(self):
        it = self.problems.currentItem()
        w = it.data(0, Qt.UserRole) if it else None
        if not w:
            return
        if "players" in w:
            self.app.open_page("Players")
            self.app.page("Players").show_club(str(w["players"]))
        elif "league" in w:
            if "place" in w:
                self.app.open_page("NewClubs")
                nc = self.app.page("NewClubs")
                nc.combo.setCurrentText(w["league"])
                nc.show_clubs()
                nc.select_place(w["place"])
            else:
                self.app.open_page("Leagues")
                self.app.page("Leagues").show_key("o" + w["league"])
        elif "club" in w:
            self.app.open_page("Leagues")
            if not self.app.page("Leagues").show_game_club(int(w["club"])):
                self.app.open_page("Players")
                self.app.page("Players").show_club(str(w["club"]))

    def run(self, what, background=False, done=None, after=None, busy=None):
        """what(log) on the GUI thread, or with background in a worker with the clock; done() when it
        went through, after(ok) at the end either way (in the background); busy: what the bottom bar
        says meanwhile (B134: a switch on and an Export said "Building..." too)"""
        self.out.clear()
        self.show_problems(None)
        if not background:
            try:
                what(self.say)
            except Exception as e:
                path = access.denied_path(e)
                if path is not None:                  # a game under Program Files (B14)
                    self.say(_("stopped: Windows does not let Mod Studio write in %s")
                             % (path or self.app.game.folder))
                    denied_box(self, path)
                elif isinstance(e, B.BuildError):
                    self.say(_("error: %s") % tr(str(e)))
                    self.show_problems(e)
                    if isinstance(e, B.LedgerProblems):
                        self.ask_retire(e)
                    if isinstance(e, LineageAsk) and self.ask_lineage(e.ask, self.project.recipe):
                        self.say(_("Saved in the recipe: press the button again."))
                else:
                    import traceback
                    self.say(_("unexpected error:") + "\n" + traceback.format_exc())
            self.refresh()
            return
        for b in self.steps:
            b.setEnabled(False)
        busy = busy or _("Building...")
        self.app.busy(True, busy)
        # 0.2.4: the time so far and the step it is at, in the bottom bar and above the log (exe
        # test 15.10.: a big world builds for 20 minutes with only "Building..." blinking)
        import time
        t0, last = time.monotonic(), [""]
        clock = QTimer(self)

        def tick():
            m, sec = divmod(int(time.monotonic() - t0), 60)
            text = "%s %d:%02d" % (busy, m, sec) + ("   ·   " + last[0] if last[0] else "")
            self.app.status_busy.setText("● " + text)
            self.state.setText(text)
            self.app.update_world_bar(text)
        clock.timeout.connect(tick)
        clock.start(1000)
        rlog = run_log_open(busy)

        def said(t):
            self.say(t)
            line = tr(str(t)).strip().splitlines()
            if line:
                last[0] = line[-1][:90]
            run_log_write(rlog, t0, t)

        ledger = [None]                   # a Build that would break the careers of the last shared version

        def finish(result=None, err=None):
            clock.stop()
            run_log_close(rlog, t0, err)
            self.app.update_world_bar("")
            self.app.busy(False)
            for b in self.steps:
                b.setEnabled(True)
            if err:
                self.say(err)
            self.refresh()
            if probs[0] is not None:
                # beta4s 18.11.2026: Check the plan runs here now (B480 review), and its problems never
                # reached the list above the log -- the list stayed empty, only the log said them
                self.show_problems(probs[0])
            self.app.bus.content_changed.emit()
            if done and not err:
                done()
            if after:
                after(not err)
            if ledger[0] is not None:
                self.ask_retire(ledger[0])
            if lineage[0] is not None and self.ask_lineage(lineage[0].ask, self.project.recipe):
                self.say(_("Saved in the recipe: press the button again."))

        lineage = [None]                  # idledger.LedgerAsk: which world it is (ask_lineage)
        probs = [None]                    # a BuildError: its problems in the list (show_problems)

        def job(progress):
            try:
                what(lambda t: progress(t))
            except B.BuildError as e:
                if access.is_denied(e):
                    raise                         # to failed: the box that says what to do
                probs[0] = e
                if isinstance(e, B.LedgerProblems):
                    ledger[0] = e
                if isinstance(e, LineageAsk):
                    lineage[0] = e
                return _("error: %s") % tr(str(e))
            return None

        def failed(tb):
            path = access.denied_path(tb)
            if path is None:
                finish(err=_("unexpected error:") + "\n" + tb)
                return
            finish(err=_("stopped: Windows does not let Mod Studio write in %s") % (path or self.app.game.folder))
            denied_box(self, path)
        run_job(job, done=lambda r: finish(err=r), failed=failed, progress=said)

    def ask_retire(self, e):
        """the Retire question after a Build stopped on the ids (retire_box), and Build again"""
        if getattr(self, "_ledger_asked", False):
            self._ledger_asked = False    # asked while the Build ran (retire_now): not twice
            return
        entries = self.retire_box(e, _("Retire these and Build again"))
        if entries is None:
            return
        import idledger
        added = idledger.add_retire(self.project.recipe, entries)
        self.project.touch()
        self.say(_("%d ids retired in the recipe (id_retire).") % added)
        self.do_build()

    def retire_now(self, e):
        """B533 (27.11.2026): the Retire question while the build process waits (apart.build
        ask_ledger, on the window's thread through MainAsk). Retire: the ids go into the recipe and
        the same Build goes on -- the recipe's id_retire back to it; else None (the Build stops)"""
        import copy, idledger
        self._ledger_asked = True
        entries = self.retire_box(e, _("Retire these and go on"))
        if entries is None:
            return None
        added = idledger.add_retire(self.project.recipe, entries)
        self.project.touch()
        self.say(_("%d ids retired in the recipe (id_retire).") % added)
        return copy.deepcopy(self.project.recipe.get(idledger.RETIRE_KEY) or {})

    def ledger_asker(self):
        """the ask_ledger of apart.build for one Build (made here, on the window's thread)"""
        self._ledger_asked = False
        self._asker = MainAsk(self.retire_now)
        return self._asker

    def retire_box(self, e, button):
        """the entries to retire, or None: a Build stopped because it would drop ids the careers of the world's last shared version
        hold (leaguebuilder.LedgerProblems, idledger.py): which ones, and a button that writes them
        into the recipe's id_retire list -- those careers lose them (the game shows an empty place
        for a player who went) -- so the next Build goes through"""
        import idledger
        gone = e.gone or {}
        n = sum(len(v) for k, v in gone.items() if k != "reused")
        lines = tr("\n".join(idledger.problem_lines(gone, 12)))
        version = e.version or _("the version you shared last")
        entries = idledger.retire_entries(gone, _("retired at the Build of %s") % datetime_today())
        # only the ids that cannot be retired: listed alone, not among the hundreds that are just gone
        # (21.11.2026: GigaPack 1.0 with leagues taken out listed 181 cups, 178 of them gone)
        fixed = {k: [x for x in v if not idledger.retirable(k, x[2])] for k, v in gone.items()}
        fixed = {k: v for k, v in fixed.items() if v}
        if not entries or fixed:
            LongBox(self, "Build", _("This Build would change ids the careers of %s hold, and that cannot be "
                                     "retired:\n\n%s\n\nPut them back as they were, then Build again.")
                    % (version, tr("\n".join(idledger.problem_lines(fixed or gone, 12))))).ask()
            return None
        big = [k for k in ("leagues", "cups", "clubs") if entries.get(k)]
        text = (_("This Build would break the careers of %s: %d of its ids are gone and the recipe does not "
                  "retire them.\n\n%s") % (version, n, lines))
        if entries.get("players"):
            text += "\n\n" + _("Players: if they went on purpose (taken out, two copies of one player made one), "
                               "retire them -- careers of %s go on, and may show a stand-in player where one who "
                               "went was.") % version
        if big:
            text += "\n\n" + _("Clubs, leagues or cups: retired, they are no longer in this version, so a career of "
                               "%s that has them cannot go on in it -- Install offers those players Replace (a new "
                               "Master League), not Update.") % version
        mass = getattr(e, "mass", None) or []
        if mass:
            text += "\n\n" + _("WARNING: %d club(s) still in the world lost most of their players' ids (%s). That is "
                               "most likely a squad Build did not follow, not players taken out: retiring them "
                               "gives the whole squad new ids.") % (
                len(mass), "; ".join("%s (%d/%d)" % (nm, k, had) for _t, nm, k, had in mass[:6]))
        text += "\n\n" + _("Otherwise put them back and Build again.")
        if not LongBox(self, "Build", text, button).ask():
            return None
        if mass and not ask(self, "Build", _("Retire the players of %s anyway? Their careers lose them.")
                            % ", ".join(nm for _t, nm, _k, _h in mass[:6])):
            return None
        return entries

    def do_plan(self):
        if self.ready_blocks(asks=False):
            return
        # review 18.11.2026: the plan and the ledger part in a worker (the GigaPack's ledger is 8.5 MB);
        # what plan() reads of the window is read here first
        try:
            args = self.plan_args()
        except B.BuildError as e:
            self.out.clear()
            self.say(_("error: %s") % tr(str(e)))
            return
        src = getattr(self.project, "path", None)
        folder = self.app.game.folder

        def go(log):
            pl = plan_of(*args, src=src, warn=True)
            log(B.describe(pl, args[1], folder))
            note = exhibition_note(pl)
            if note:
                log("\n" + note)
            ledger_note(pl, log)
        self.run(go, background=True, busy=_("Checking the plan..."))

    def stale_tables(self, again):
        """True when the game's tables Mod Studio unpacked are older than the game and the
        person chose to unpack them first; `again` runs once they are (GitHub #63: tables
        without the update's data_extra changed the starting elevens of the game's clubs)"""
        if self.project.own_tables():
            return False                      # a folder of tables picked by hand: left as it is
        why = B.tables_stale(self.app.game.folder, self.project.tables_dir())
        if not why or not ask(self, "Build", _("The game's tables Mod Studio uses are older than the game: %s. "
                                               "Unpack them again first? It takes about a minute.") % tr(why)):
            return False
        self.app.busy(True, _("Unpacking the game's tables"))

        def done(_r):
            self.app.busy(False)
            self.project.load_tables()
            again()

        def failed(tb):
            self.app.busy(False)
            error(self, "Build", tb.strip().splitlines()[-1])
        run_job(lambda progress: self.project.unpack(log=progress), done, failed)
        return True

    def do_build(self):
        if self.ready_blocks():
            return
        if self.stale_tables(self.do_build):
            return
        if not self.cup_drafts_ready():
            return
        self.plan_bg(self._build_planned, _("Getting the Build ready"))

    def cup_drafts_ready(self):
        cups = getattr(self.app, "pages", {}).get("Cups")
        return cups is None or cups.confirm_build_drafts(self)

    def kits_away_ok(self, pl, title):
        """B600: the world's kits are not in the game (a reinstalled game, a deleted kits folder):
        say so before a Build draws them all again, and point to the world's zip, which brings them
        back in seconds. True: build (nothing missing, or the person chose to draw them)."""
        import lbservers
        try:
            draw, real = lbservers.kits_away(pl, self.app.game.sider_dir)
        except (OSError, ValueError, KeyError, IndexError, TypeError):
            return True                  # the count is only advice: the Build finds out itself
        if draw < lbservers.KITS_AWAY_DRAW and real < lbservers.KITS_AWAY_REAL:
            return True
        w = shown_world(self.app, pl["world"])
        text = _("The kits of %s are not in the game: a reinstalled game, or a deleted kits folder?") % w
        if draw >= lbservers.KITS_AWAY_DRAW:
            text += "\n\n" + _("Build would draw %d kits again, about %d minutes.") % (
                draw, max(1, round(draw * lbservers.KIT_SECONDS / 60)))
        if real:
            text += "\n\n" + _("%d real kits are not on this PC either: Build leaves them out.") % real
        text += "\n\n" + _("If %s came from a zip, install the zip again first (My world > More > Import a world zip): its kits "
                             "come back in seconds, the real ones too. Then My world > Make it editable, and Build.") % w
        text += "\n\n" + _("Build now and draw them?")
        return ask(self, title, text)

    def _build_planned(self, pl):
        if not can_write(self, self.app.game):       # a game under Program Files (B14)
            return
        if not self.kits_away_ok(pl, "Build"):
            return
        game = self.app.game.folder
        out = os.path.join(self.app.game.livecpk_dir, pl["world"])
        replace = False
        if os.path.exists(out):
            if not ask(self, "Build", _("%s exists. Build it again?") % pl["world"]):
                return
            replace = True
        base = self.project.base

        asker = [None]

        def kept_then(kept):
            # a copy of what is built, opened again at the next start (Project.keep_copy)
            if kept:
                self.app.settings["last_recipe"] = kept
                self.app.status(_("Your world is saved in %s") % kept)
            asker[0] = self.ledger_asker()
            self.run(go, background=True)

        def go(log):
            log(B.describe(pl, base, game))
            log(_("building ..."))
            apart.build(pl, base, game, replace, log, ask_ledger=asker[0])
            self.project.drop_names()
            log("\n" + _("Next: 3. Switch it on, then start the game."))
            note = database_note(self.project)
            if note:
                log("\n" + note)
            note = exhibition_note(pl)
            if note:
                log("\n" + note)
        self.keep_copy_bg(kept_then, _("Saving your world"))

    def build_all(self):
        """0.1.8: one button -- install the modules, build the world, switch it on, then a page
        that says what was done and what is left (restart the game, a new career)"""
        if self.ready_blocks():
            return
        if self.stale_tables(self.build_all):
            return
        if not self.cup_drafts_ready():
            return
        self.plan_bg(self._build_all_planned, _("Getting the Build ready"), installing=True)

    def _build_all_planned(self, pl):
        if not can_write(self, self.app.game):
            return
        if not old_set_ok(self, self.app.game.folder, "Build and install"):
            return
        if not self.kits_away_ok(pl, "Build and install"):
            return
        game = self.app.game.folder
        w = pl["world"]
        replace = os.path.exists(os.path.join(self.app.game.livecpk_dir, w))
        sw = save_switch(self, self.app, w, title="Build and install")
        if sw is None:
            return
        text = _("Build %s and put it in the game? Mod Studio's modules are installed too; sider.ini is "
                 "backed up first.") % shown_world(self.app, w)
        if sw.ask_text():
            text += "\n\n" + sw.ask_text()
        if not ask(self, "Build and install", text):
            return
        base = self.project.base
        import time
        info = {"world": w,
                "leagues": len(self.project.recipe["leagues"]),
                "clubs": sum(B.new_club_count(L) for L in self.project.recipe["leagues"])}

        def go(log):
            snapshot(self.app.game.ini_path, "Build and install " + w, self.app.game.sider_dir)
            log(_("installing the modules ..."))
            B.install_modules(game, log=log)
            log(B.describe(pl, base, game))
            log(_("building ..."))
            said = []

            verdict = []

            def told(line):
                said.append(names_only_said(line))
                v = careers_said(line)
                if v is not None:
                    verdict.append(v)
                log(line)
            apart.build(pl, base, game, replace, told, ask_ledger=asker[0])
            info["names_only"] = any(said)
            info["careers"] = bool(verdict) and all(verdict)
            self.switch_with_saves(sw, w, log)
            self.project.drop_names()
            info["secs"] = int(time.time() - info["t0"])
            info["notes"] = [n for n in (sw.note(), database_note(self.project), exhibition_note(pl),
                                                kits_note(self.project, game)) if n]
            # B480 (17.11.2026): what the window asks for right after, here: the box's look at the
            # running game and the Edit save, the header's at the modules, and the world's new plan
            # (opened after Build, Leagues read the GigaPack's 286 MB plan on the window's thread:
            # 9 s of a stopped window in the exe test of beta4p)
            from .. import checks, game as G
            info["running"] = G.Game.running()[0]
            info["edit"] = info["edit_old"] = G.old_edit(time.time() - info["secs"] - 5)
            info["edit_no_world"] = None if info["edit_old"] else G.edit_without_world(
                os.path.join(self.app.game.livecpk_dir, w))
            checks.warm_modules(self.app.game)
            built_plan(self.app.game, w)

        def done():
            # the header, the pages and the box on turns of their own (B480: one turn of 1.22 s at
            # the end of Build in the exe test of beta4p)
            next_turn(self.app.bus.ini_changed.emit)
            next_turn(lambda: AfterBuild(self, info).exec())

        asker = [None]

        def kept_then(kept):
            if kept:
                self.app.settings["last_recipe"] = kept
            info["t0"] = time.time()
            asker[0] = self.ledger_asker()
            self.run(go, background=True, done=done)
        self.keep_copy_bg(kept_then, _("Saving your world"))

    def do_on(self, world=None, done=None):
        """3. Switch it on: the open world; world, a world on disk (My world's Put in the game), may
        be another one -- a ready world from a zip too, so the ready world in the game does not
        stop it. True when it started; done(ok) when it is over. B104 (David, 17.10.): in a worker
        with the clock -- on the GUI thread a switch that drew a world's kits froze the window for a
        minute, and the clicks made meanwhile landed after it on the cards in their new order"""
        world = world if isinstance(world, str) else None       # clicked() hands in a bool
        if not world and self.ready_blocks():
            return
        w = world or self.project.recipe.get("world", "").strip()
        if not can_write(self, self.app.game):
            return
        sw = save_switch(self, self.app, w)
        if sw is None:
            return
        text = _("Put %s in the game (switch it on in sider.ini)?") % shown_world(self.app, w)
        out = [x for x in self.project.live_worlds() if x != w] if world else []
        if out:
            text += "\n\n" + _("%s goes out of the game; it stays on disk and in My world.") % ", ".join(
                shown_world(self.app, x) for x in out)
        if sw.ask_text():
            text += "\n\n" + sw.ask_text()
        if ask(self, "Switch on", text):
            def go(log):
                snapshot(self.app.game.ini_path, "Your world: switch on " + w, self.app.game.sider_dir)
                self.switch_with_saves(sw, w, log)
                self.project.drop_names()
                log("\n" + _("Start the game, then 4. check."))

            def over(ok):
                self.app.bus.ini_changed.emit()
                if ok:
                    save_note(self, sw)
                if done:
                    done(ok)
            self.run(go, background=True, after=over, busy=_("Switching %s on") % shown_world(self.app, w))
            return True

    def switch_with_saves(self, sw, w, log, redraw=False):
        """Switch on `w`, its save folder first (saves.Switch: the careers of the world going out
        aside, its own in, mato 15.10.); when the switch stops, the save folders go back as they were"""
        from .. import saves, installer as I
        # mato 07.11.: a world for the other game is not switched on (an FL 2027 world breaks FL26)
        bad = I.wrong_game(self.app.game.folder, os.path.join(self.app.game.livecpk_dir, w), world=w)
        if bad:
            raise B.BuildError(bad)
        try:
            sw.go(log)
        except saves.SaveError as e:
            raise B.BuildError(str(e))
        try:
            B.switch_on(w, self.app.game.folder, log=log, redraw=redraw)
        except BaseException:
            try:
                sw.undo(log)
            except Exception as e:                    # said; the switch's own error goes on up
                log(_("the save folder could not be put back: %s") % e)
            raise

    def do_install(self):
        if not can_write(self, self.app.game):
            return
        if not old_set_ok(self, self.app.game.folder):
            return
        if ask(self, "Install the modules",
               _("Copy Mod Studio's modules into %s and load them from sider.ini? "
                 "Files it replaces are kept in Restore points.") % self.app.game.modules_dir):
            def go(log):
                snapshot(self.app.game.ini_path, "Install the modules", self.app.game.sider_dir)
                B.install_modules(self.app.game.folder, log=log)
                log("\n" + _("Done. This is needed once, and again after a new version of the program."))
            self.run(go)
            self.app.bus.ini_changed.emit()

    def do_check(self):
        self.run(lambda log: B.check(self.app.game.folder, log=log))

    def do_export(self, world=None):
        """the built world as one zip for another PC (installer.export_world): its folder, its
        world file (the newfaces / faceapp lines of the players who get a generated face) and a
        read-me that says Mod Studio's modules with the face pack are needed. world: a world on
        disk (a card of My world), else the open one"""
        from .. import installer as I
        world = world if isinstance(world, str) else None       # clicked() hands in a bool
        w = world or self.project.recipe.get("world", "").strip()
        sd = self.app.game.sider_dir
        if not w or not os.path.isfile(os.path.join(sd, "livecpk", w, I.WORLD_FILE)):
            error(self, "Export the world", _("%s is not built yet: 2. Build the world first.") % (w or "?"))
            return
        start = os.path.join(self.app.settings.get("export_dir", os.path.expanduser("~")), w + ".zip")
        out, _f = QFileDialog.getSaveFileName(self, _("Export the world..."), start, "Zip (*.zip)")
        if not out:
            return
        self.app.settings["export_dir"] = os.path.dirname(out)
        # 17.11.2026 (idledger.py): the version this zip is, and the ids of the version shared before
        # (this PC's copy of its ledger): the next Build keeps them, and an Install of this zip over
        # that version is an Update when it keeps them too
        import idledger
        mine = self.project.recipe.get("world", "").strip() == w
        own = self.project.recipe if mine else {"world": w}
        rpath = getattr(self.project, "path", None) if mine else None
        found = {}

        def look(_progress=None):
            # B480: a ledger is megabytes (the GigaPack's 8.5 MB): read in a worker, not the window's thread
            notes = []
            # a world that is not the recipe open now: told by its built plan's leagues and clubs
            like = own if mine else idledger.recipe_of_world(os.path.join(sd, "livecpk"), w)
            found["own"] = like
            try:
                found["prev"] = idledger.find(dict(like, world=w), rpath, os.path.join(sd, "livecpk"), notes)[1]
            except idledger.LedgerAsk as e:
                found["ask"] = e
            found["notes"] = notes

        def looked(_r=None):
            for t in found.get("notes") or []:
                self.say(tr(t))
            if found.get("ask") is not None:
                # review 18.11.2026: half of its leagues and clubs: the author says which world it is
                if self.ask_lineage(found["ask"], self.project.recipe if mine else {},
                                    None if mine else os.path.join(sd, "livecpk", w)):
                    found.clear()
                    run_job(look, looked, not_found)
                return
            self.export_as(w, out, found.get("own") or own, found.get("prev"), mine)

        def not_found(tb):
            # review 17.11.2026: a ledger that cannot be read stops the export -- taken as a first
            # version, the zip would start a new lineage and no Install could update the old one;
            # 18.11.: so does a recipe whose lineage has no ledger on this PC (idledger.find says where)
            why = tb.strip().splitlines()[-1].partition(": ")[2] or tb.strip().splitlines()[-1]
            error(self, "Export the world", _("The export stopped: the ids of the version shared before "
                                              "cannot be read.") + "\n\n" + tr(why))
        run_job(look, looked, not_found)

    def export_as(self, w, out, own, prev, mine):
        """do_export, once the ledger of the version shared before is read: the version, a test zip
        or not, the export, and the ledger kept in this PC's history (idledger.store_save)"""
        from .. import installer as I
        import idledger
        sd = self.app.game.sider_dir
        # 18.11.2026 (FL Testovi, beta4t): the recipe's file, as do_export read it (it was do_export's
        # local only, so every GUI export stopped with NameError here)
        rpath = getattr(self.project, "path", None) if mine else None
        dlg = QDialog(self)
        dlg.setWindowTitle(_("Export the world..."))
        form = QFormLayout(dlg)
        form.addRow(wrapped(QLabel(
            (_("The version of this zip (players see it when they install it; the version you shared last "
               "was %s):") % prev.get("version")) if prev else
            _("The version of this zip (players see it when they install it). This is the first version that keeps "
              "track of the world's ids: the next one you share can then update it without breaking careers."))))
        edit = QLineEdit(idledger.default_version(own if own.get("world") == w else {}, prev))
        form.addRow(edit)
        test = QCheckBox(_("A test zip: do not keep its ids as the version I shared last. It still takes a number "
                           "of the world's versions, and a tester who has it gets Replace, not Update, for the next "
                           "real version unless that version has exactly the same ids"))
        form.addRow(test)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.accepted.connect(dlg.accept)
        bb.rejected.connect(dlg.reject)
        form.addRow(bb)
        if dlg.exec() != QDialog.Accepted:
            return
        version = edit.text().strip() or idledger.default_version({}, prev)
        trial = test.isChecked()
        got = {}

        def go(log):
            # review 18.11.2026: export_world keeps the ledger in this PC's history itself, with the zip
            # (as release.py's export does); a zip that breaks careers is asked about below
            try:
                got.update(I.export_world(sd, w, out, log=log, version=version, prev_ledger=prev, test=trial,
                                          recipe=own, recipe_path=rpath))
            except (OSError, ValueError, idledger.LedgerError) as e:
                raise B.BuildError(str(e))

        def keep():
            """the lineage into the recipe once the ledger is kept (only its ledgers pin a Build of it);
            a zip whose careers of the version before do not go on: asked whether to keep it as the
            version shared last (its number is spent either way)"""
            led = got.pop("ledger_data", None)
            if led is None or trial:
                return

            def stored(_r=None):
                if mine and self.project.recipe.get(idledger.LINEAGE_KEY) != led.get("lineage"):
                    self.project.recipe[idledger.LINEAGE_KEY] = led.get("lineage")   # only its ledgers pin it
                    self.project.touch()
                self.say(_("The ids of %s are kept for the next Build and export.") % version)
            if got.get("stored"):
                stored()
                return
            c = got.get("careers") or {}
            if not ask(self, "Export the world",
                       _("Careers of %s do not go on in %s. Keep %s as the version you shared last anyway? The next "
                         "Build then keeps its ids instead of those of %s.") % (c.get("after"), version, version,
                                                                               c.get("after"))):
                return

            def store(_progress=None):
                idledger.store_save(led)
                idledger.stamp_plan(os.path.join(sd, "livecpk", w), {idledger.LINEAGE_KEY: led["lineage"]})

            def not_stored(tb):
                error(self, "Export the world", _("The ids of %s were not kept:") % version + "\n\n" +
                      tb.strip().splitlines()[-1])
            run_job(store, stored, not_stored)

        def careers_text():
            c = got.get("careers")
            if not c:
                return ""
            if c.get("first"):
                return "\n\n" + _("Version %s. It is the first that keeps track of the world's ids: an Install of it "
                                  "over an older version is an Update only where the ids are the same.") % version
            if c.get("continue_from"):
                return "\n\n" + _("Version %s. Careers of %s go on in it: Install offers those players an Update.") \
                    % (version, c["continue_from"])
            lost = dict(c.get("breaks") or {}, **(c.get("retired") or {}))
            if not lost and (c.get("rows") or {}).get("ok") is False:
                # 18.11.2026 evening (rowkeep.py): every id kept, but a competition row of it moved or changed
                return "\n\n" + _("Version %s. Careers of %s do NOT go on in it (leagues or cups of it are not as "
                                  "they were in the competition tables: see the export's rows lines): Install tells "
                                  "those players to start a new Master League.") % (version, c.get("after"))
            return "\n\n" + _("Version %s. Careers of %s do NOT go on in it (ids gone or retired: %s): Install tells "
                              "those players to start a new Master League.") % (
                version, c.get("after"), ", ".join("%d %s" % (n, k) for k, n in sorted(
                    dict(c.get("breaks") or {}, **(c.get("retired") or {})).items())))

        def done():
            info(self, "Export the world",
                 _("Saved %s\n\n%d new players get a generated face (the newfaces / faceapp lines of the world "
                   "file in the zip). Whoever installs it needs Mod Studio's modules with the face pack "
                   "(Home > Install now); without them every new player looks "
                   "the same. The zip has a read-me that says so.") % (out, got.get("face_players", 0))
                 + _("\n\nIn the same zip: the kits of %d clubs (Kit Server) and the scoreboards of %d leagues "
                     "(Scoreboard Server).") % (got.get("kits", 0), got.get("scoreboards", 0)) + careers_text()
                 + ("\n\n" + _("A test zip: its ids are not kept as the version you shared last, and its number "
                               "is not given to another zip.") if trial else ""))
            keep()
        self.run(go, background=True, done=done, busy=_("Exporting %s...") % shown_world(self.app, w))
