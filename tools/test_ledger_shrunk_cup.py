r"""python tools/test_ledger_shrunk_cup.py [<world zip with an id ledger>]

21.11.2026, two GigaPack 1.0 players: Make it editable, leagues taken out, Build.

  1. 85 leagues kept: Build said "would change ids the careers of GigaPack 1.0 hold, and that cannot
     be retired" and listed cups -- 178 of the 181 it listed were just gone (retirable), and it gave
     no Retire button. The three that were not: the CAF Champions League, the CAF Confederation Cup
     and the OFC Champions League. With the CAF and OFC leagues out they were left with 4 clubs, too
     few for a group stage, so each became a knockout on its own first regulation (513/[615, 616]
     -> 513/[615, 615]); idledger.compare called that "ids changed", which only putting the leagues
     back could fix. Reproduced with the real recipe and ledger of GigaPack-1.0.zip (82 leagues of
     whole countries, Build of leaguebuilder.build in a scratch game folder): exactly those three.
     Now such a cup ("shrunk": the same competition id, only some of its regulation ids left) is
     retirable like a cup that is gone; the Build dialog lists only what cannot be retired; the
     ledger of the next version keeps the cup retired and Install says careers of the version before
     do not go on with it (update_verdict "retired", not "broken").
  2. Oceania taken out, Retire these and Build again: 2099 ids retired, and a Build of 45+ minutes
     (a full Build of the GigaPack takes about 30 on the author's PC). The one step of it that grew
     with the retired ids: lbplayers.FreeIds, once no free player id is left below 262144, sorted
     every retired id again for each id it handed out. Sorted once now.

Plus the world's name: My world's card and Home show the pack's name ("GigaPack 1.0") also once the
world is made editable or built here (worlds.pack_name), not only while it is the zip's ready world.

Offline and fast: no game, no tables. With a world zip that has an id ledger (the GigaPack's, by
default E:\FL\gigapack\GigaPack-1.0.zip when it is there) its real cups go through compare too.
"""
import json, os, sys, tempfile, time, zipfile
from types import SimpleNamespace

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import idledger as D
import lbplayers as L

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def lg(name, rid, cid, teams):
    return {"name": name, "rid": rid, "cid": cid, "region": 40 + rid % 7, "teams": list(teams),
            "club_names": ["%s %d" % (name, k) for k in range(len(teams))]}


CUPS1 = {"cup:Gha": {"cid": 340, "reg": 636}, "super:Gha": {"cid": 341, "reg": 637},
         "cup:Nig": {"cid": 342, "reg": 638},
         "ccup:FL_CAFCL": {"cid": 513, "reg": 615, "ko": 616},       # groups 615, knockout 616
         "ccup:FL_CAFCC": {"cid": 514, "reg": 617, "ko": 618},
         "ccup:FL_150_LCUP": {"cid": 522, "reg": 629, "ko": 629}}


def world(leagues, cups):
    plan = {"world": "_FL26ShrunkUnit", "game": "fl27", "retired_tids": [], "cup_ids": cups,
            "leagues": leagues, "others": [], "away_leagues": []}
    pids = {"world": "_FL26ShrunkUnit", "clubs": {}}
    for q in leagues:
        for k in range(len(q["teams"])):
            pids["clubs"]["%s/%d" % (q["name"], k)] = {"0": q["teams"][k] * 10}
    return plan, pids


def main(zpath):
    gha, nig, eng = (lg("Gha", 150, 140, [3000, 3001]), lg("Nig", 151, 141, [3002, 3003]),
                     lg("Eng", 152, 142, [3004, 3005]))
    plan1, pids1 = world([gha, nig, eng], CUPS1)
    led1 = D.make(plan1, pids1, "_FL26ShrunkUnit", "Shrunk 1")
    # v2: Nigeria taken out with its cup; the CAF Champions League a knockout on 615 now (4 clubs);
    # the Confederation Cup's ids moved for no reason (a real problem: it must be put back)
    cups2 = {k: dict(v) for k, v in CUPS1.items() if k != "cup:Nig"}
    cups2["ccup:FL_CAFCL"] = {"cid": 513, "reg": 615, "ko": 615}
    cups2["ccup:FL_CAFCC"] = {"cid": 530, "reg": 617, "ko": 618}
    plan2, pids2 = world([gha, eng], cups2)
    old, new = D.of_ledger(led1), D.ids_of(plan2, pids2)
    probs = D.compare(old, new)
    why = {k: w for k, _x, w in probs.get("cups") or []}
    ok("compare: the cup that lost its group stage is 'shrunk' (%s)" % why.get("ccup:FL_CAFCL"),
       str(why.get("ccup:FL_CAFCL", "")).startswith(D.SHRUNK) and "513/[615, 616] -> 513/[615, 615]" in why["ccup:FL_CAFCL"])
    ok("... the cup whose competition id moved is not (%s)" % why.get("ccup:FL_CAFCC"),
       why.get("ccup:FL_CAFCC", "").startswith("ids ") and not D.retirable("cups", why["ccup:FL_CAFCC"]))
    ok("retirable: gone and shrunk yes; moved, another league's id, an id given again no",
       D.retirable("cups", "gone") and D.retirable("cups", why["ccup:FL_CAFCL"]) and D.retirable("players", "gone")
       and not D.retirable("leagues", "its regulation id is X's now") and not D.retirable("reused", "gone")
       and not D.retirable("leagues", D.SHRUNK + "x"))
    ent = D.retire_entries(probs, "taken out")
    ok("retire_entries: the gone league, its clubs, players and cup, and the shrunk cup; not the moved one (%s)"
       % sorted(ent.get("cups", {})),
       sorted(ent["cups"]) == ["ccup:FL_CAFCL", "cup:Nig"] and set(ent["leagues"]) == {"151"}
       and set(ent["clubs"]) == {"3002", "3003"} and set(ent["players"]) == {"30020", "30030"})
    # what the Build dialog lists when something cannot be retired (builder.ask_retire): only that
    fixed = {k: [x for x in v if not D.retirable(k, x[2])] for k, v in probs.items()}
    fixed = {k: v for k, v in fixed.items() if v}
    ok("the Build dialog's list of what cannot be retired: the moved cup alone (%s)" % fixed,
       list(fixed) == ["cups"] and [x[0] for x in fixed["cups"]] == ["ccup:FL_CAFCC"])
    src = open(os.path.join(HERE, "modstudio", "pages", "builder.py"), encoding="utf-8").read()
    ok("... builder.ask_retire filters the rows by idledger.retirable",
       "if not idledger.retirable(k, x[2])" in src and 'any(why != "gone"' not in src)

    # the moved cup put back: retired, the Build goes through
    cups2["ccup:FL_CAFCC"] = dict(CUPS1["ccup:FL_CAFCC"])
    plan2, pids2 = world([gha, eng], cups2)
    new = D.ids_of(plan2, pids2)
    retire = D.retire_of({}, ent)
    ok("retired: nothing of v1 stops the Build (%s)" % D.compare(old, new, retire), D.compare(old, new, retire) == {})
    ok("... the shrunk cup counts among the ids retired (leaguebuilder's log line)",
       D.retired_now(old, new, "cups", "ccup:FL_CAFCL") and not D.retired_now(old, new, "cups", "cup:Gha")
       and D.retired_now(old, new, "cups", "cup:Nig") and D.retired_now(old, new, "leagues", "151"))
    bad = {k: dict(v) for k, v in cups2.items()}
    bad["ccup:FL_CAFCL"] = {"cid": 599, "reg": 615, "ko": 615}
    ok("a retired cup whose competition id moved still stops it",
       [x[0] for x in D.compare(old, D.ids_of(world([gha, eng], bad)[0], pids2), retire).get("cups", [])]
       == ["ccup:FL_CAFCL"])
    led2 = D.make(plan2, pids2, "_FL26ShrunkUnit", "Shrunk 2", prev=led1, retire=ent)
    ok("the ledger of v2 keeps the shrunk cup retired, the gone ones too (%s)" % sorted(led2["retire"]["cups"]),
       sorted(led2["retire"]["cups"]) == ["ccup:FL_CAFCL", "cup:Nig"] and set(led2["retire"]["leagues"]) == {"151"})
    v = D.update_verdict(D.of_ledger(led1), led1, led2)
    ok("Install v1 -> v2: careers do not go on (a league and two cups retired), not 'broken' (%s, %s)"
       % (v["why"], v["retired"]),
       not v["ok"] and v["why"] == "retired" and v["retired"].get("cups") == 2 and v["retired"].get("leagues") == 1
       and v["gone"] == {})
    led3 = D.make(plan2, pids2, "_FL26ShrunkUnit", "Shrunk 3", prev=led2)
    ok("v3 with the same ids: the cup stays retired, v2 -> v3 an Update, v1 -> v3 not",
       "ccup:FL_CAFCL" in led3["retire"]["cups"] and D.update_verdict(D.of_ledger(led2), led2, led3)["ok"]
       and D.update_verdict(D.of_ledger(led1), led1, led3)["why"] == "retired")
    # a version before the fix kept no such retirement: the cup back with its old ids is not retired
    plan4, pids4 = world([gha, eng], {k: dict(v) for k, v in CUPS1.items() if k != "cup:Nig"})
    led4 = D.make(plan4, pids4, "_FL26ShrunkUnit", "Shrunk 4", prev=dict(led1, retire={}), retire={"cups": {"ccup:FL_CAFCL": "x"}})
    ok("a cup retired in the recipe but there as it was is not kept retired",
       "ccup:FL_CAFCL" not in led4["retire"]["cups"])

    # FreeIds: no free id left below the cap -- the retired ids, lowest first, sorted once
    retired = set(range(1000, 61000))
    busy = set(range(L.PID_MAX - 5, L.PID_MAX + 1)) | {1000, 1002}
    log = []
    free = L.FreeIds(L.PID_MAX - 5, busy, retired, log.append)
    t = time.time()
    got = [free.take() for _ in range(4000)]
    took = time.time() - t
    ok("FreeIds: the retired ids in order, busy ones skipped (%s ...)" % got[:4],
       got[:4] == [1001, 1003, 1004, 1005] and len(set(got)) == 4000 and not (set(got) & {1000, 1002})
       and got == sorted(got) and len(log) == 4000)
    ok("... 4000 ids from 60000 retired in %.2f s (it sorted them all again for each id: about 4 s)" % took, took < 2.0)
    retired.add(500)                      # an id retired after the first ones went out comes first
    ok("... an id retired since is given too", free.take() == 500)

    # the world's name: the pack's (worlds.pack_name, apart.plan_numbers)
    from modstudio import worlds as WL, apart
    tmp = tempfile.mkdtemp(prefix="fl26-packname-")
    sd = os.path.join(tmp, "SiderAddons")
    lc = os.path.join(sd, "livecpk")
    os.makedirs(os.path.join(lc, "_FL26Megapack"))
    os.makedirs(os.path.join(lc, "_FL26Mine"))
    g = SimpleNamespace(livecpk_dir=lc, sider_dir=sd)
    ok("pack_name: nothing names it -> ''", WL.pack_name(g, "_FL26Megapack") == "")
    led = dict(led1, world="_FL26Megapack", version="GigaPack 1.0", after={"version": "GigaPack beta 4"})
    D.save(led, os.path.join(lc, "_FL26Megapack", D.LEDGER))
    ok("pack_name: the version of the id ledger its zip brought (made editable: no .modstudio)",
       WL.pack_name(g, "_FL26Megapack") == "GigaPack 1.0")
    ok("... the open recipe's pack_version first", WL.pack_name(g, "_FL26Megapack", {"world": "_FL26Megapack",
                                                                                     "pack_version": "My GigaPack"})
       == "My GigaPack")
    ok("... another world's recipe says nothing of it", WL.pack_name(g, "_FL26Megapack", {"world": "_FL26Mine",
                                                                                           "pack_version": "X"})
       == "GigaPack 1.0")
    ok("version_of: a file that is no ledger, or none -> None",
       D.version_of(os.path.join(lc, "nothing.json")) is None and D.version_of(os.path.join(HERE, "idledger.py")) is None)
    ok("apart.plan_numbers: the plan's pack_version (the card's name for a world built here)",
       apart.plan_numbers({"leagues": [], "settings": {"pack_version": "GigaPack 1.0"}})["pack"] == "GigaPack 1.0"
       and apart.plan_numbers({"leagues": []})["pack"] == "")
    my = open(os.path.join(HERE, "modstudio", "pages", "myworld.py"), encoding="utf-8").read()
    ov = open(os.path.join(HERE, "modstudio", "pages", "overview.py"), encoding="utf-8").read()
    ok("My world's cards and Home take the name from worlds.pack_name",
       "WL.pack_name(g, w, P.recipe)" in my and 'summ.get("pack")' in my and "WL.pack_name(g, w, r)" in ov)

    # the real GigaPack ledger: its CAF and OFC cups as Build made them with the leagues out
    if zpath and os.path.isfile(zpath):
        with zipfile.ZipFile(zpath) as z:
            n = next((m for m in z.namelist() if m.endswith("/" + D.LEDGER)), None)
            real = json.loads(z.read(n)) if n else None
        if real is None:
            print("skip - %s has no id ledger" % zpath)
            return
        cups = real["plan"]["cup_ids"]
        gone = {k for k in list(cups)[::3]}
        newcups = {k: dict(v) for k, v in cups.items() if k not in gone}
        groups = [k for k, v in newcups.items() if k.startswith("ccup:") and v.get("ko") != v.get("reg")][:3]
        for k in groups:
            newcups[k]["ko"] = newcups[k]["reg"]
        o = D.ids_of({"cup_ids": cups}, {})
        nw = D.ids_of({"cup_ids": newcups}, {})
        p = D.compare(dict(o, clubs={}, players={}, leagues={}), dict(nw, clubs={}, players={}, leagues={}))
        e = D.retire_entries(p, "x")
        ok("%s (%s): %d cups gone and %d without their group stage (%s): every one retirable, and retired "
           "nothing stops the Build" % (os.path.basename(zpath), real.get("version"), len(gone), len(groups),
                                       ", ".join(groups)),
           len(p["cups"]) == len(gone) + len(groups) and all(D.retirable("cups", w) for _k, _x, w in p["cups"])
           and D.compare(dict(o, clubs={}, players={}, leagues={}), dict(nw, clubs={}, players={}, leagues={}),
                         D.retire_of(e)) == {})
    else:
        print("skip - the real ledger: no world zip given (%s)" % zpath)


if __name__ == "__main__":
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    main(sys.argv[1] if len(sys.argv) > 1 else r"E:\FL\gigapack\GigaPack-1.0.zip")
    print("%d cases passed" % N)
