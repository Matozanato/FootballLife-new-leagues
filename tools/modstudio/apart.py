"""Build in a process of its own (0.2.4, exe test 15.10.: on the Modpack the window went "Not
Responding" for minutes when a tab was opened during Build -- the build ran in a thread of the
window's process and the two took turns at Python, the window waiting up to 5 ms after every file
it looked at). The window's process now only waits on a pipe, which costs it nothing."""
import multiprocessing
import sys
import traceback


def _low():
    # B480 round 3: a child's memory and the files it reads are what Windows takes back first when
    # the PC is short of memory, not Mod Studio's window (Build's 19 minutes in beta4r's exe test put
    # all but 50-300 MB of its 3.2 GB out to the disk)
    try:
        from . import procstat
        procstat.low_memory_priority()
    except Exception:
        pass


def _child(conn, preferred, args, edited=None, lang=None, asks=False):
    _low()
    import leaguebuilder as B
    import siderdir
    siderdir.PREFERRED = preferred
    import threading
    said = threading.Lock()               # the backup's copy says its megabytes from its own thread

    def log(t):
        with said:
            conn.send(("log", str(t)))

    def on_ledger(err):
        """B533: the Retire question goes to the window; its answer (the recipe's id_retire, or None) back"""
        with said:
            conn.send(("ask_ledger", err))
        return conn.recv()
    held = []                             # the pending backup of the edited world (_copy_first)
    copying = {}                          # its copy, in a thread of its own (_copy_first, _copied)
    try:
        B.build(*args, log=log, before_full=(lambda: _copy_first(args, edited, lang, log, held, copying)) if edited else None,
                on_ledger=on_ledger if asks else None,
                keep_old=(lambda old: _move_in(args, held, old, log)) if edited else None,
                before_swap=(lambda: _copied(copying)) if edited else None)
    except BaseException as e:
        _stop(copying)
        _drop(held)
        tb = traceback.format_exc()
        try:
            conn.send(("raise", e, tb))
        except Exception:                 # an exception that does not pickle
            conn.send(("raise", RuntimeError(str(e)), tb))
    else:
        _stop(copying)                    # joined before the swap already; never a copy left running
        _drop(held)                       # a Build that left no old world to move in (none was there)
        conn.send(("done", None))
    conn.close()


def _move_in(args, held, old, log):
    """B534: the world as it was before the Build into the backup _copy_first began (a rename)"""
    if not held:
        return
    from . import worlds
    from .game import Game
    if worlds.world_moved_in(Game(args[2]), held[0], old, log):
        held.pop()


def _copied(copying):
    """the backup's copy done before the world changes (leaguebuilder.build's before_swap); its error
    stops the Build there, the world as it was"""
    t = copying.get("thread")
    if t is not None:
        t.join()
        if copying.get("error") is not None:
            raise copying["error"]


def _stop(copying):
    """a Build that stopped: the backup's copy ends too (worlds.backup deletes half a copy)"""
    t = copying.get("thread")
    if t is not None:
        copying["stop"].set()
        t.join()


def _drop(held):
    if held:
        from . import worlds
        worlds.drop_pending(held.pop())


def _copy_first(args, world, lang, log, held=None, copying=None):
    """the copy of an edited world before its full Build (worlds.backup "built"), in the build
    process. 26.11.2026 (scaleconvos: 3.5 hours of a slow disk on "building ...", nothing said, and
    Mod Studio closed as stuck; jibibi, mato: no whole Build for a few logos or kits): the megabytes
    copied are told as they go, and a Build that only draws pictures or makes kits again
    (leaguebuilder.pictures_only) makes no copy of all of the world -- build() calls this only
    before a full Build"""
    from . import worlds
    from .game import Game
    if lang:
        try:
            from . import i18n
            i18n.set_language(lang)
        except Exception:
            pass
    # B534 (27.11.2026): the world's own folder (8.7 GB of the GigaPack, ~270 s) is not copied any more:
    # the Build moves it into this backup once the new one is in (_move_in); its other folders now
    log("a backup of %s before this Build (Restore points > Put this copy back) ..." % world)
    if copying is None:
        folder = worlds.backup(Game(args[2]), world, "built", log=log, world_later=held is not None)
        if held is not None:
            held.append(folder)
        log("a backup of %s before this Build: %s" % (world, folder))
        return
    # 27.11.2026 (rc0411c D3, "Ubrzaj buildove!!"): the copy of its content folders (5.7 GB of the
    # GigaPack's kits and scoreboards, 200-380 s on the test PC, the disk's time and not the threads')
    # was the Build's first minutes. Nothing of a Build writes the content folders before the new world
    # is in (switch_on, after swap_in), so the copy goes on in a thread while the Build works, and the
    # Build waits for it before the swap (_copied); a Build that stops stops it (_stop)
    import threading
    copying["stop"] = threading.Event()

    def run():
        try:
            folder = worlds.backup(Game(args[2]), world, "built", log=log, world_later=held is not None,
                                   stop=copying["stop"])
            if held is not None:
                held.append(folder)
            log("a backup of %s before this Build: %s" % (world, folder))
        except BaseException as e:
            copying["error"] = e
    copying["thread"] = threading.Thread(target=run, name="world backup", daemon=True)
    copying["thread"].start()


class ChildError(Exception):
    """the build process's own traceback, chained under the exception it raised"""


def build(pl, base, game, replace, log, ask_ledger=None):
    """leaguebuilder.build(pl, base, game, replace, log=log) in a new process; log lines and the
    exception (BuildError, a refused write ...) come back as if it ran here.
    ask_ledger(LedgerProblems) -> the recipe's id_retire or None: B533 (27.11.2026), the Retire
    question while the build process waits, and Retire goes on with the same Build.
    A world from a zip made editable on this PC (worlds.make_editable) goes into a world backup
    first, all of it (Restore points > Put this copy back): it is someone else's world, and a
    Build changes it in place -- in the build process, and not for a Build of pictures or kits
    alone (_copy_first)"""
    import siderdir
    from . import worlds
    from .game import Game
    g = Game(game)
    edited = pl["world"] if replace and worlds.edited_world(g, pl.get("world")) else None
    try:
        from . import i18n
        lang = getattr(i18n, "CODE", None)
    except Exception:
        lang = None
    ctx = multiprocessing.get_context("spawn")
    here, there = ctx.Pipe(duplex=True)
    p = ctx.Process(target=_child, args=(there, siderdir.PREFERRED, (pl, base, game, replace), edited, lang,
                                         ask_ledger is not None), daemon=True)
    p.start()
    there.close()
    try:
        while True:
            try:
                what = here.recv()
            except EOFError:
                p.join()
                raise RuntimeError("the build process stopped (exit code %s) without saying why" % p.exitcode)
            if what[0] == "log":
                log(what[1])
            elif what[0] == "ask_ledger":
                try:
                    answer = ask_ledger(what[1]) if ask_ledger else None
                except Exception:
                    answer = None             # the build stops on the ids, as without the question
                here.send(answer)
            elif what[0] == "done":
                return
            else:
                raise what[1] from ChildError(what[2])
    finally:
        here.close()
        p.join(10)
        if p.is_alive():
            p.kill()
        # B480 round 3: what Windows put out of this process while the build ran comes back here,
        # in Build's worker with Python's lock let go, not page by page under the lock in the steps
        # after it (the end of Build 3.9 s, Leagues' first opening 1.2 s, Edit league > OK 6.6 s)
        try:
            from . import procstat
            procstat.bring_back()
        except Exception:
            pass


def plan_numbers(pl):
    """leagues, new clubs and new countries of a built world's plan (My world's cards)"""
    import leaguebuilder as B
    leagues = pl.get("leagues") or []
    # the plan keeps a league's clubs of the game by place; new_club_count reads them as a list
    clubs = sum(B.new_club_count(dict(p, game_clubs=list(B.game_places(p).values())))
                for p in leagues + (pl.get("others") or []))
    regions = {p.get("region") for p in leagues
               if isinstance(p.get("region"), int) and p["region"] >= B.REGION_FIRST}
    pack = str((pl.get("settings") or {}).get("pack_version") or "").strip()
    return {"leagues": len(leagues), "clubs": clubs, "regions": len(regions), "pack": pack}


def _numbers_of(path):
    import json
    try:
        with open(path, encoding="utf-8") as f:
            return plan_numbers(json.load(f))
    except (OSError, ValueError):
        return None


def _numbers_child(conn, paths):
    _low()
    try:
        conn.send(("done", [_numbers_of(p) for p in paths]))
    except BaseException:
        conn.send(("raise", None, traceback.format_exc()))
    conn.close()


def numbers(paths):
    """plan_numbers of each plan file (None where it cannot be read), read in a process of its own.
    10.11. (mato: the program froze for a moment while it started): My world read every built
    world's plan in a thread, and json.load of a big one (the GigaPack's, 128 MB) holds all of
    Python, the window's thread too, for seconds"""
    ctx = multiprocessing.get_context("spawn")
    here, there = ctx.Pipe(duplex=False)
    p = ctx.Process(target=_numbers_child, args=(there, list(paths)), daemon=True)
    p.start()
    there.close()
    try:
        what = here.recv()
    except EOFError:
        p.join()
        raise RuntimeError("the plan process stopped (exit code %s) without saying why" % p.exitcode)
    finally:
        here.close()
        p.join(10)
        if p.is_alive():
            p.kill()
    if what[0] != "done":
        raise ChildError(what[2])
    return what[1]


def planning_context(project):
    """Capture the selected game and recipe before starting a read-only check."""
    import siderdir
    from . import i18n
    game = getattr(getattr(project, "app", None), "game", None)
    return (getattr(game, "folder", None), siderdir.PREFERRED, getattr(project, "path", None), i18n.CODE)


def _uefa_plan_child(conn, recipe, base, context, ranking):
    """Read-only planner with the game-specific globals of this process."""
    _low()
    try:
        import os
        import flpaths
        import idledger
        import leaguebuilder as B
        import siderdir
        from . import filecache, i18n
        folder, preferred, recipe_path, lang = context
        i18n.set_language(lang)
        siderdir.PREFERRED = preferred
        sider = siderdir.find(folder)
        flpaths.use_game(folder, sider)
        B.use_game(folder)
        livecpk = os.path.join(sider, "livecpk") if folder else None

        # Use the same ID pins as Build's plan. In particular, do not copy a
        # discovered ledger into local history during this read-only check.
        _path, ledger = idledger.find(recipe, recipe_path, livecpk)
        previous = ledger["plan"] if ledger is not None else None
        if ledger is None and livecpk and recipe.get("world"):
            path = os.path.join(livecpk, recipe["world"], "leaguebuilder-plan.json")
            try:
                previous = filecache.json_file(path)
            except (OSError, ValueError):
                pass

        def plan_recipe(draft):
            if ledger is not None:
                draft = idledger.pinned_recipe(idledger.absolute_ledger(draft, recipe_path), ledger)
            return B.plan(draft, base, previous)

        if ranking is None:
            from . import competition_catalog as C
            result = C.plan_summary(recipe, base, B.FL27, plan_recipe=plan_recipe)
        else:
            from . import qualification_data as Q
            ranked, excluded = ranking
            result = Q.preflight_uefa(recipe, ranked, excluded, base, B.FL27, plan_recipe)
        conn.send(("done", result))
    except (Exception, SystemExit) as exc:
        conn.send(("raise", str(exc) or type(exc).__name__, traceback.format_exc()))
    finally:
        conn.close()


def _read_only_uefa_plan(recipe, base, context, ranking=None):
    """Run planning outside the GUI process and its shared builder state."""
    ctx = multiprocessing.get_context("spawn")
    here, there = ctx.Pipe(duplex=False)
    process = ctx.Process(target=_uefa_plan_child,
                          args=(there, recipe, base, context, ranking),
                          daemon=True)
    try:
        process.start()
    except Exception:
        here.close()
        there.close()
        raise
    there.close()
    try:
        try:
            result = here.recv()
        except EOFError:
            process.join()
            raise RuntimeError("the planner process stopped (exit code %s)" % process.exitcode)
        if result[0] == "raise":
            raise RuntimeError(result[1]) from ChildError(result[2])
        return result[1]
    finally:
        here.close()
        process.join(10)
        if process.is_alive():
            process.kill()
            process.join()


def uefa_preflight(recipe, ranked, excluded, base, folder, preferred, recipe_path, lang):
    context = (folder, preferred, recipe_path, lang)
    return _read_only_uefa_plan(recipe, base, context, ranking=(ranked, excluded))


def uefa_plan_summary(recipe, base, *context):
    return _read_only_uefa_plan(recipe, base, context)
