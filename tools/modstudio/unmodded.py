r"""Play the original game, and Take a world out of the game (0.5.0, mato 24.11.2026: "moramo
ljudima omoguciti unmodded igranje kak god znamo"; Cam, NoobPilot, oioi221, 8i3k on #general:
how do I play without the world / without the modules?).

Until 0.4.1 the only way was GAME > "Start the game without mods (safe mode)", which switched to
the profile "As found": sider.ini as it was the first time Mod Studio saw the game. When Mod
Studio first saw a game that had its modules or a world already (a reinstall, an old APPDATA,
Mod Studio started after Install), those stayed on, and the game ran half modded (NoobPilot
24.11.: "some modules still apply and the game becomes bugged").

Both switches here change sider.ini and nothing else. Nothing is deleted, no file of a world,
a module or the game is touched: a line goes off with "; " in front of it, and comes back on as
it was, byte for byte (siderini.SiderIni.set_enabled). The one exception: with "each world its own
careers" off in Settings the Edit data is renamed aside and back (edit_off / edit_back), since the
save folder does not move with the switch then.

    take_out      every line of Mod Studio's off: the world's cpk.root (its tables, pesdb, are in
                  that folder, so the game reads its own again), Mod Studio's lua modules (fl26*,
                  fl27playoff; their DLLs are loaded by those modules only) and the content
                  folders Mod Studio installs (FL26 Regen Faces, FL27 Playoff Indicators). Other
                  people's mods stay as they are.
    original      the same, and the other people's mods too, but those the player ticks to keep.
    back          the lines one of them switched off, on again; nothing else.

What is the game's own and what is another person's mod: FL 2027's own setup is the lines its
setup puts in sider.ini (FL27_OWN, read off a fresh FL 2027 1.2 install); every other line that is
not Mod Studio's is another person's mod, also one that was there before Mod Studio first saw the
game (mato 30.11.2026: those go off by default too; the player ticks the ones to keep). FL26 has no
such list here (no fresh FL26 install to read it off), so for FL26 the lines "As found"
(profiles.FIRST) had on stay the game's own setup, unless Install mods put them in. A line of the
setup as found that is Mod Studio's is Mod Studio's all the same -- that is the case safe mode
missed.

Before a switch the setup is saved as a profile of its own (PROFILE), so the Profiles page has it
too, and SiderAddons\ModStudio\unmodded.json says which lines went off: back puts exactly those on.
The careers go with the world as at every world switch (saves.Switch): the pages make the switch.

No Qt here: pages/myworld.py and the GAME menu (app.py) ask.
"""
import json, os, re, shutil, time

from . import backups, profiles as PR
from .i18n import _
from .siderini import norm, root_path

ORIGINAL, TAKE_OUT = "original", "takeout"
PROFILE = {ORIGINAL: "Before the original game", TAKE_OUT: "Before taking the world out"}
STATE = "unmodded.json"
OUR_ROOTS = ("fl26 regen faces", "fl27 playoff indicators")    # lbpack.FACE_ROOT, mkplayoffbitmap.ROOT
OUR_MODULES = ("fl27playoff",)                                  # mkplayoffbitmap.MODULE; fl26* are all ours
# the lines a fresh FL 2027 1.2 install has on in sider.ini (its clean copy, 30.11.2026)
FL27_OWN = [("cpk.root", r".\livecpk\root")] + [("lua.module", m) for m in (
    r"lib\CommonLib.lua", r"lib\nesalib.lua", r"switcher\SPcolor.lua", r"switcher\SPclassics.lua",
    r"common\stadiums.lua", r"common\scoreboards.lua", r"common\cinematics.lua", r"common\cinematicsB.lua",
    r"common\referee.lua", r"common\audio.lua", r"common\omb.lua", r"common\kits.lua",
    r"common\SleeveBadge.lua", r"common\movieintro.lua", r"common\weather.lua", "camera.lua",
    "matchset.lua", "nets.lua")]


# ---- what is whose ---------------------------------------------------------------------------
def _base(value):
    v = value.replace("/", "\\").strip().strip('"')
    b = v.rstrip("\\").split("\\")[-1].lower()
    return b[:-4] if b.endswith(".lua") else b


def _pack_roots():
    """the content folders the pack next to the program installs (livecpk\\<name>), lower case"""
    out = set(OUR_ROOTS)
    try:
        import leaguebuilder as B
        d = os.path.join(B.pack_dir(), "livecpk")
        out |= {n.lower() for n in os.listdir(d)} if os.path.isdir(d) else set()
    except Exception:
        pass
    return out


def is_ours(game, key, value, roots=None):
    """a sider.ini line Mod Studio put there: a world (livecpk\\_FL26...), a content folder of
    its pack, one of its lua modules (by the file's name, wherever the line points, as
    rigcheck.py counts them)"""
    if key == "lua.module":
        b = _base(value)
        return b.startswith("fl26") or b in OUR_MODULES
    if key != "cpk.root":
        return False
    p = root_path(game.sider_dir, value)
    name = os.path.basename(p).lower()
    if os.path.normcase(os.path.dirname(p)) != os.path.normcase(os.path.normpath(game.livecpk_dir)):
        return False
    return name.startswith("_fl26") or name in (roots if roots is not None else _pack_roots())


def _own(game, sd, ini):
    """{(key, norm value)} of the game's own setup: FL 2027's fresh install, else As found"""
    from .game import is_fl27
    if is_fl27(game.folder):
        return {(k, norm(v)) for k, v in FL27_OWN}
    return _found(sd, ini)


def _found(sd, ini):
    """{(key, norm value)} of the lines "As found" had on (saved now when there is none yet)"""
    PR.ensure_first(sd, ini)
    first = next((p for p in PR.listing(sd) if p["name"] == PR.FIRST), None) or {}
    return {(k, norm(v)) for k in PR.KEYS for v, en in first.get(k, []) if en}


def _installed(sd):
    """{(key, norm value)} of the lines Install mods put in for a mod"""
    from . import installer as I
    out = set()
    for rec in I.records(sd):
        for kv in rec.get("ini") or []:
            if isinstance(kv, (list, tuple)) and len(kv) == 2:
                out.add((kv[0], norm(kv[1])))
    return out


def classify(game, ini):
    """the switched-on lines of sider.ini, in file order, as {"ours": [...], "others": [...],
    "game": [...]} of siderini Entries: Mod Studio's, other people's mods (in FL 2027 every line
    its fresh install does not have; in FL26 the ones put in after Mod Studio first saw the game,
    or by Install mods), the game's own setup"""
    sd = game.sider_dir
    found, inst, roots = _own(game, sd, ini), _installed(sd), _pack_roots()
    out = {"ours": [], "others": [], "game": []}
    for e in ini.entries():
        if not e.enabled:
            continue
        k = (e.key, norm(e.value))
        if is_ours(game, e.key, e.value, roots):
            out["ours"].append(e)
        elif k not in found or k in inst:
            out["others"].append(e)
        else:
            out["game"].append(e)
    return out


def worlds_in(game, entries):
    """the worlds (livecpk\\_FL26...) among `entries`"""
    out = []
    for e in entries:
        if e.key == "cpk.root":
            p = root_path(game.sider_dir, e.value)
            n = os.path.basename(p)
            if n.lower().startswith("_fl26") and n not in out and \
                    os.path.normcase(os.path.dirname(p)) == os.path.normcase(os.path.normpath(game.livecpk_dir)):
                out.append(n)
    return out


def label(value):
    """a line as a person reads it: the folder or module's own name"""
    v = value.replace("/", "\\").rstrip("\\")
    return v.rsplit("\\", 1)[-1]


# ---- the state file ----------------------------------------------------------------------------
def state_path(sd):
    return os.path.join(backups.home(sd), STATE)


def load_state(sd):
    try:
        with open(os.path.join(sd, backups.HOME, STATE), encoding="utf-8") as f:
            st = json.load(f)
        return st if isinstance(st, dict) and isinstance(st.get("off"), list) else None
    except (OSError, ValueError):
        return None


def save_state(sd, st):
    p = state_path(sd)
    with open(p + ".tmp", "w", encoding="utf-8") as f:
        json.dump(st, f, indent=1, ensure_ascii=False)
    os.replace(p + ".tmp", p)


def drop_state(sd):
    """back is done: the note goes, and the maps' copies with it (the profile stays on the Profiles
    page)"""
    try:
        os.remove(os.path.join(sd, backups.HOME, STATE))
    except OSError:
        pass
    shutil.rmtree(os.path.join(sd, backups.HOME, MAPS), ignore_errors=True)


def _find_off(ini, key, value, index=None):
    """the switched-off line of key = value to switch on again: the one at `index` when it still
    is, else the first"""
    same = [e for e in ini.find(key, value) if not e.enabled]
    at = [e for e in same if e.index == index]
    return (at or same or [None])[0]


def pending(game, ini):
    """the lines the last switch put off that are off still (back would put them on), or []"""
    st = load_state(game.sider_dir)
    if not st or ini is None:
        return []
    return [r for r in st["off"] if _find_off(ini, r[0], r[1], r[3] if len(r) > 3 else None) is not None]


def active(game, ini):
    """the state file's mode ("original", "takeout") while it holds: no line of Mod Studio's is on
    and some it put off is off still; None otherwise (a world was switched on since, Install the
    modules ...)"""
    st = load_state(game.sider_dir)
    if not st or ini is None or not pending(game, ini):
        return None
    roots = _pack_roots()
    if any(e.enabled and is_ours(game, e.key, e.value, roots) for e in ini.entries()):
        return None
    return st.get("mode")


# ---- the switches -------------------------------------------------------------------------------
def plan(game, ini, mode, keep=()):
    """the Entries the switch puts off: every switched-on line of Mod Studio's, and for ORIGINAL
    the other people's mods except those in `keep` (values, as sider.ini spells them)"""
    c = classify(game, ini)
    out = list(c["ours"])
    if mode == ORIGINAL:
        kept = {norm(v) for v in keep}
        out += [e for e in c["others"] if norm(e.value) not in kept]
    return sorted(out, key=lambda e: e.index)


def switch_off(game, ini, mode, keep=()):
    """put the lines of plan() off in `ini` (not saved). Returns the state to write once sider.ini
    is saved (save_state), with the profile of the setup before it, saved now"""
    sd = game.sider_dir
    c = classify(game, ini)
    ours = {e.index for e in c["ours"]}
    worlds = worlds_in(game, c["ours"])
    prof = PR.capture(ini, PROFILE[mode], "the setup before %s" % (
        "Play the original game" if mode == ORIGINAL else "Take out of the game"))
    off, gone = [], set()
    for e in plan(game, ini, mode, keep):
        off.append([e.key, e.value, "ours" if e.index in ours else "other", e.index])
        gone.add(e.index)
        ini.set_enabled(e, False)
    # Play the original game after Take out of the game: the lines Take out put off stay in the note,
    # so Back to my mods puts the world back too (else the second note took the place of the first)
    before = load_state(sd) if active(game, ini) else None
    if before:
        off = before["off"] + off
        worlds = before.get("worlds", []) + [x for x in worlds if x not in before.get("worlds", [])]
    else:
        PR.save(sd, prof)
    return {"mode": mode, "time": time.strftime("%Y%m%d-%H%M%S"), "profile": before["profile"] if before else prof["name"],
            "worlds": worlds, "off": off, "kept": [e.value for e in c["others"] if e.index not in gone],
            "maps": before.get("maps", []) if before else [], "edit": before.get("edit", []) if before else []}


def switch_back(game, ini, only=None):
    """the lines the last switch put off, on again in `ini` (not saved): all of them, or only=
    "other" for other people's mods (another world was put in the game meanwhile, with Mod
    Studio's modules). A world stays off when another world is on now. Returns (lines switched
    on, notes about lines that could not come back)"""
    st = load_state(game.sider_dir)
    if not st:
        return [], []
    from . import saves
    now = saves.worlds_on(game, ini)
    on, notes = [], []
    for r in st["off"]:
        key, value, kind = r[0], r[1], r[2] if len(r) > 2 else "ours"
        if only and kind != only:
            continue
        if now and key == "cpk.root" and worlds_in(game, [_Line(key, value)]):
            notes.append(_("%s stays off: %s is in the game now.") % (label(value), ", ".join(now)))
            continue
        if any(x.enabled for x in ini.find(key, value)):
            continue                    # on again already (Switch on, Install the modules): not twice
        e = _find_off(ini, key, value, r[3] if len(r) > 3 else None)
        if e is None:
            if not any(x.enabled for x in ini.find(key, value)):
                notes.append(_("%s is no longer in sider.ini.") % label(value))
            continue
        ini.set_enabled(e, True)
        on.append(value)
    return on, notes


def forget_world(game, world):
    """`world` was deleted while a switch held it off (Delete of the world in the game, or of one
    Deactivated before): the note forgets its sider.ini line and the maps' copies (they hold its
    lines), so Back to my mods and Activate do not look for it. Mod Studio's modules stay in the note:
    Activate of another world puts them on again (ours_back). True when the note changed"""
    sd = game.sider_dir
    st = load_state(sd)
    if not st or world not in (st.get("worlds") or []):
        return False
    gone = os.path.normcase(os.path.normpath(os.path.join(game.livecpk_dir, world)))
    st["off"] = [r for r in st["off"] if not (
        r[0] == "cpk.root" and os.path.normcase(os.path.normpath(root_path(sd, r[1]))) == gone)]
    st["worlds"] = [x for x in st["worlds"] if x != world]
    st["maps"] = []
    shutil.rmtree(os.path.join(sd, backups.HOME, MAPS), ignore_errors=True)
    save_state(sd, st)
    return True


def ours_back(game, ini):
    """Activate of a world while a switch holds Mod Studio's lines off (Deactivate, Delete of the world
    in the game, Play the original game): Switch on puts the world's line and its own modules on, and
    the rest of Mod Studio's lines it switched off (fl26caps, fl26match ..., the face pack) come back
    here, in `ini` (not saved). Other people's mods stay as the switch left them. mato 09.12.2026:
    after Take out and Activate of another world those stayed off. Returns the lines switched on"""
    if not load_state(game.sider_dir) or not pending(game, ini):
        return []
    on, _notes = switch_back(game, ini, only="ours")
    return on


# ---- the content servers' maps -------------------------------------------------------------------
# FL 2027's own common\kits.lua and common\scoreboards.lua (and stadiums, SleeveBadge ...) read
# SiderAddons\content\<server>\map*.txt whatever sider.ini says of the world: with the world's
# lines in them the original game wore the world's kits and scoreboards (k050a 30.11.2026: 4494 kit
# lines, 408 scoreboard lines of _FL26Megapack, keyed by the game's own competition ids). So a switch
# also takes Mod Studio's map lines out -- the lines Build wrote (they end with the tag) and the lines
# a world zip brought (a folder under a world of ours) -- and puts the lines of yours we switched off
# for them on again. Each map is kept as it was, byte for byte, and back puts it back.
MAPS = "unmodded-maps"


def _maps_home(sd):
    return os.path.join(backups.home(sd), MAPS)


def _md5(path):
    import hashlib
    with open(path, "rb") as f:
        return hashlib.md5(f.read()).hexdigest()


def _map_without_ours(lines, refs):
    """the map's lines without Mod Studio's, and with the lines of yours it switched off on again"""
    from . import worlds as W
    out, changed = [], False
    for l in lines:
        b = W._body(l)
        s = b.lstrip()
        ours = (W.TAG in b and not s.startswith("#")) or \
            (not s.startswith("#") and any(r.search(b.split(W.TAG)[0]) for r in refs))
        if ours:
            changed = True
            continue
        if b.endswith(W.OFF):
            out.append(re.sub(r"^(\s*)#\s*", r"\1", b[:-len(W.OFF)], count=1) + l[len(b):])
            changed = True
            continue
        out.append(l)
    return out, changed


def maps_off(game, st, log=lambda t: None):
    """take Mod Studio's lines out of the content servers' maps; each map changed is copied first
    (byte for byte) and noted in st["maps"] ([path relative to SiderAddons, md5 of what was written])
    for maps_back. A map a switch before took out already keeps its first copy"""
    from . import worlds as W
    import lbservers
    sd = game.sider_dir
    names = set(W.worlds(game)) | set(st.get("worlds") or [])
    refs = [W._ref(n) for n in sorted(names | {lbservers.safe(n) for n in names})]
    done = {r[0].lower(): r for r in st.get("maps") or []}
    for rel in W._maps(game):
        path = os.path.join(sd, rel)
        try:
            lines, enc, bom = W._read(path)
        except OSError:
            continue
        new, changed = _map_without_ours(lines, refs)
        if not changed:
            continue
        keep = os.path.join(_maps_home(sd), rel)
        if rel.lower() not in done:
            os.makedirs(os.path.dirname(keep), exist_ok=True)
            shutil.copyfile(path, keep)
        W._write(path, new, enc, bom)
        done[rel.lower()] = [rel, _md5(path)]
        log("  %s: %d line(s) of Mod Studio's out" % (rel, len(lines) - len(new)))
    st["maps"] = sorted(done.values())
    return st["maps"]


def maps_back(game, st, only=None):
    """the maps maps_off changed, back as they were, byte for byte: those no one changed since.
    With only= (another world went in meanwhile, its Switch on wrote its own lines) they stay as they
    are. Returns notes about the maps that could not come back"""
    sd = game.sider_dir
    notes = []
    for rel, md5 in st.get("maps") or []:
        path, keep = os.path.join(sd, rel), os.path.join(_maps_home(sd), rel)
        if only or not os.path.isfile(keep):
            continue
        try:
            now = _md5(path) if os.path.isfile(path) else None
        except OSError:
            now = None
        if now != md5:
            notes.append(_("%s was changed meanwhile, so it stays as it is now.") % rel)
            continue
        shutil.copyfile(keep, path + ".tmp")
        os.replace(path + ".tmp", path)
    return notes


# ---- the Edit data ----------------------------------------------------------------------------
# xxx_sovamarlboro_xxx (30.11.): with the world off the game's clubs still had the world's squads.
# The Edit data (EDIT00000000, and our EDIT00000000.fl26x next to it) holds every club's squad as it
# was at its save, and the game loads it over its own. A switch takes it along with the careers
# (saves.Switch) -- but not when the player turned "each world its own careers" off in Settings.
# Then the Edit data goes aside here, renamed, and Back puts it back; nothing is deleted.
EDIT = "EDIT00000000"
EDIT_ASIDE = ".unmodded"


def _save_dir(r=None):
    from . import saves
    return os.path.join(r or saves.root(), saves.ACTIVE)


def edit_off(st, moved, r=None):
    """the Edit data aside when the save folder did not move with the switch (`moved`: saves.Switch
    went); st["edit"] gets [name, name aside] for each file. A second switch (Play the original
    game after Take out) leaves what the first did. Returns the names put aside"""
    if moved or st.get("edit"):
        return []
    d = _save_dir(r)
    try:
        names = sorted(n for n in os.listdir(d)
                       if n.upper().startswith(EDIT) and ".before-" not in n and not n.endswith(EDIT_ASIDE))
    except OSError:
        return []
    done = []
    for n in names:
        aside = n + EDIT_ASIDE
        if os.path.exists(os.path.join(d, aside)):
            aside = "%s%s-%s" % (n, EDIT_ASIDE, time.strftime("%Y%m%d-%H%M%S"))
        os.rename(os.path.join(d, n), os.path.join(d, aside))
        done.append([n, aside])
    st["edit"] = done
    return [n for n, _a in done]


def edit_back(st, r=None):
    """the Edit data edit_off put aside, back under its name. An Edit data saved meanwhile (in the
    original game) is kept as <name>.before-back-<date>. Returns notes"""
    d = _save_dir(r)
    notes = []
    for n, aside in st.get("edit") or []:
        src, dst = os.path.join(d, aside), os.path.join(d, n)
        if not os.path.isfile(src):
            notes.append(_("%s was not in the save folder any more, so it could not come back.") % aside)
            continue
        if os.path.exists(dst):
            keep = "%s.before-back-%s" % (n, time.strftime("%Y%m%d-%H%M%S"))
            os.rename(dst, os.path.join(d, keep))
            notes.append(_("The Edit data saved meanwhile is kept as %s.") % keep)
        os.rename(src, dst)
    return notes


class _Line:
    """a key = value pair where worlds_in wants an Entry"""
    def __init__(self, key, value):
        self.key, self.value = key, value
