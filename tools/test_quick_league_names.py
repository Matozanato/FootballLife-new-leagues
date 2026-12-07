r"""python tools/test_quick_league_names.py <folder with the game's tables>

08.12.2026 (mato: "Pa ne treba za nista puni build jebote"): a league renamed in Mod Studio (its name
set, then project.rename_in: the old name into built_as, "<league>/<n>" keys and the leagues below it
follow) is a Build of names only -- no full Build (leaguebuilder.carry_league_names, put_league_names):
the competitions' names in CompetitionRegulation.bin (the league's, its cup's and super cup's, the
play-off's "<league> Relegation Play-off"), the world file's league line, the plan's and the ids
file's "<league>/<n>". The world is then what a full Build of the same recipe makes, file by file,
and the plan the same. A club and a player renamed with it go the quick way too.

Two temporary game folders, as test_quick_names. No game.
"""
import copy, hashlib, json, os, shutil, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leaguebuilder as B
from modstudio.project import rename_in
import test_quick_names as Q

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def files(game):
    root, out = Q.world(game), {}
    for d, _s, fs in os.walk(root):
        for f in fs:
            rel = os.path.relpath(os.path.join(d, f), root).replace("\\", "/")
            if rel in (B.INPUT, "leaguebuilder-plan.json", B.PLAYER_IDS) or rel.endswith(".log"):
                continue
            data = open(os.path.join(d, f), "rb").read()
            if rel == "leaguebuilder-kits.json":       # each file's time beside its hash
                k = json.loads(data)
                data = json.dumps({n: (v[:1] + v[2:] if isinstance(v, list) else v)
                                   for n, v in (k.get("files") or {}).items()}, sort_keys=True).encode()
            out[rel] = hashlib.sha1(data).hexdigest()
    return out


def plan_of(game):
    with open(os.path.join(Q.world(game), "leaguebuilder-plan.json"), encoding="utf-8") as f:
        return json.load(f)


def diff(a, b, path="", out=None):
    out = [] if out is None else out
    if isinstance(a, dict) and isinstance(b, dict):
        for k in sorted(set(a) | set(b), key=str):
            if k not in a or k not in b:
                out.append("%s/%s only in %s" % (path, k, "quick" if k in a else "full"))
            else:
                diff(a[k], b[k], "%s/%s" % (path, k), out)
    elif isinstance(a, list) and isinstance(b, list) and len(a) == len(b):
        for i, (x, y) in enumerate(zip(a, b)):
            diff(x, y, "%s/%d" % (path, i), out)
    elif a != b:
        out.append("%s: %r != %r" % (path, str(a)[:60], str(b)[:60]))
    return out


def rename(recipe, old, new):
    """as Mod Studio's Leagues page renames one (Project.rename_league)"""
    next(L for L in recipe["leagues"] if L["name"] == old)["name"] = new
    rename_in(recipe, old, new)


def main(base):
    r1 = {"world": Q.WORLD,
          "leagues": [{"name": "Quick Liga", "country": "Albania", "clubs": 10, "legs": 2, "cup": True,
                       "supercup": True, "club_names": ["Quick FC %02d" % (k + 1) for k in range(10)]},
                      {"name": "Quick Liga Dva", "country": "Albania", "clubs": 10, "legs": 2, "exchange": 1,
                       "above": "Quick Liga", "playoff": {"tie": True},
                       "club_names": ["Druga FC %02d" % (k + 1) for k in range(10)]}],
          "players": {"Quick Liga/0": {"edits": {"0": {"name": "Ante Prvi"}}},
                      "Quick Liga Dva/3": {"edits": {"2": {"name": "Bruno Treci", "newlife_id": "990003"}}}},
          "club_money": {"Quick Liga/1": {"budget": 5000000}, "Quick Liga Dva/2": {"budget": 900000}}}
    r2 = copy.deepcopy(r1)
    rename(r2, "Quick Liga", "Super Liga Q")
    rename(r2, "Quick Liga Dva", "Druga Liga Q")
    r2["leagues"][0]["club_names"][3] = "Renamed With It"          # a club renamed in the same Build
    ok("the recipe renamed as Mod Studio does: keys and built_as follow",
       "Super Liga Q/0" in r2["players"] and "Druga Liga Q/2" in r2["club_money"]
       and r2["leagues"][1]["above"] == "Super Liga Q" and r2["leagues"][0]["built_as"] == ["Quick Liga"])

    quick, full = Q.new_game(), Q.new_game()
    try:
        Q.build(quick, base, r1)
        Q.build(full, base, r1)
        old_reg = Q.table(quick, "CompetitionRegulation.bin")
        ok("the first Build names the play-off after the league",
           b"Quick Liga Dva Relegation Play-off" in old_reg or b"Quick Liga Dva Rel. Play-off" in old_reg)
        log, secs_q = Q.build(quick, base, r2)
        text = "\n".join(log)
        ok("leagues renamed: no full Build (%.1f s; %s)" % (secs_q, [t for t in log if "full Build" in t]), "only names" in text and "a full Build" not in text)
        ok("the log counts the leagues: %s" % [t for t in log if "only names" in t],
           "2 league(s) renamed" in text)
        os.remove(os.path.join(Q.world(full), B.INPUT))
        logf, secs_f = Q.build(full, base, r2)
        ok("the other world: a full Build (%.1f s)" % secs_f, "only names" not in "\n".join(logf))
        reg = Q.table(quick, "CompetitionRegulation.bin")
        ok("the regulations hold the new names", b"Super Liga Q" in reg and b"Druga Liga Q" in reg)
        ok("no regulation of ours holds an old name", b"Quick Liga" not in reg)
        with open(os.path.join(Q.world(quick), B.MARK), encoding="utf-8") as f:
            wf = f.read()
        ok("the world file's league lines: the new names", "name=Super Liga Q" in wf and "name=Druga Liga Q" in wf
           and "Quick Liga" not in wf)
        fq, ff = files(quick), files(full)
        bad = sorted(r for r in set(fq) | set(ff) if fq.get(r) != ff.get(r))
        ok("every file of the world as a full Build's (%d files; differ: %s)" % (len(fq), bad[:8]), not bad)
        ok("the ids file as a full Build's", Q.ids(quick) == Q.ids(full))
        d = diff(plan_of(quick), plan_of(full))
        ok("the plan as a full Build's (%d differ: %s)" % (len(d), d[:6]), not d)
        print("   quick %.1f s, full %.1f s" % (secs_q, secs_f))
        # once more: a league's cup given a name of its own, and the league renamed back
        r3 = copy.deepcopy(r2)
        r3["leagues"][0]["cup_name"] = "Kupa e Shqiperise Q"
        rename(r3, "Druga Liga Q", "Quick Liga Dva")
        log, _s = Q.build(quick, base, r3)
        ok("a cup's own name and a league renamed back: quick too", "only names" in "\n".join(log))
        reg = Q.table(quick, "CompetitionRegulation.bin")
        ok("the cup's own name in the regulations", b"Kupa e Shqiperise Q" in reg and b"Super Liga Q Cup" not in reg)
        os.remove(os.path.join(Q.world(full), B.INPUT))
        Q.build(full, base, r3)
        fq, ff = files(quick), files(full)
        bad = sorted(r for r in set(fq) | set(ff) if fq.get(r) != ff.get(r))
        ok("again every file as a full Build's (differ: %s)" % bad[:8], not bad)
        d = diff(plan_of(quick), plan_of(full))
        ok("again the plan as a full Build's (%d differ: %s)" % (len(d), d[:6]), not d)
        # a league added is not a rename: a full Build
        r4 = copy.deepcopy(r3)
        r4["leagues"].append({"name": "Treca Liga Q", "country": "Albania", "clubs": 10, "legs": 2,
                              "above": "Quick Liga Dva", "exchange": 1})
        log, _s = Q.build(quick, base, r4)
        ok("a league added: a full Build", any(t.startswith("a full Build:") for t in log)
           or "only names" not in "\n".join(log))
    finally:
        shutil.rmtree(quick, ignore_errors=True)
        shutil.rmtree(full, ignore_errors=True)
    print("1..%d" % N)
    print("all passed")


if __name__ == "__main__":
    main(sys.argv[1])
