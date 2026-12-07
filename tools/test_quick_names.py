r"""python tools/test_quick_names.py <folder with the game's tables>

07.12.2026 (mato: a club's new name took 428 s, a full Build of the GigaPack -- "the whole process must
be fast"): a Build after nothing but names changed -- a new club's name and short name, a club of the
game's name, a new club's player's name, an added player's name, a player of the game's club -- writes
them into the world's tables without a full Build (leaguebuilder.carry_names / put_names), and the
world is then what a full Build of the same recipe makes: Team.bin, Player.bin, PlayerAssignment.bin,
the ids file and the plan's names the same. A name another club had goes to a full Build.

Two temporary game folders: one Builds the first recipe and then the renamed one (the quick way), the
other the first recipe and then the renamed one with the record of the last Build taken away (a full
Build). No game.
"""
import copy, hashlib, json, os, shutil, sys, tempfile, time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leaguebuilder as B
import lbplayers
import pesdb
import playeredit as E

N = 0
WORLD = "_FL26QuickNames"


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def new_game():
    g = tempfile.mkdtemp(prefix="fl26-qnames-")
    for d in ("livecpk", "modules", "content"):
        os.makedirs(os.path.join(g, "SiderAddons", d))
    with open(os.path.join(g, "SiderAddons", "sider.ini"), "w") as f:
        f.write("[sider]\n")
    return g


def world(game):
    return os.path.join(game, "SiderAddons", "livecpk", WORLD)


def build(game, base, recipe):
    """the log of a Build of recipe on top of the world's last Build, and its seconds"""
    w = world(game)
    prev = None
    if os.path.exists(os.path.join(w, "leaguebuilder-plan.json")):
        with open(os.path.join(w, "leaguebuilder-plan.json"), encoding="utf-8") as f:
            prev = json.load(f)
    log = []
    t0 = time.time()
    B.build(B.plan(copy.deepcopy(recipe), base, prev), base, game, True, log=log.append)
    return log, time.time() - t0


def table(game, n):
    with open(os.path.join(world(game), "common", "etc", "pesdb", n), "rb") as f:
        return pesdb.wesys_unpack(f.read())


def ids(game):
    with open(os.path.join(world(game), B.PLAYER_IDS), encoding="utf-8") as f:
        return json.load(f)


def plan_names(game):
    with open(os.path.join(world(game), "leaguebuilder-plan.json"), encoding="utf-8") as f:
        pl = json.load(f)
    return ([(p["name"], p.get("club_names"), p.get("club_abbrs"), p.get("teams")) for p in pl["leagues"]],
            (pl.get("edits") or {}).get("clubs"),
            {c: [(k, (e or {}).get("name")) for k, e in sorted(((v or {}).get("edits") or {}).items())]
             + [("+", (e or {}).get("name")) for e in (v or {}).get("add") or []]
             for c, v in (pl.get("players") or {}).items()})


def team_rec(raw, tid):
    for o in range(0, len(raw) - B.W.T_REC + 1, B.W.T_REC):
        if int.from_bytes(raw[o + B.W.T_ID:o + B.W.T_ID + 4], "little") == tid:
            return (bytes(raw[o + B.W.T_NAME:o + B.W.T_NAME + B.W.T_NAME_LEN]).split(b"\0")[0].decode(),
                    bytes(raw[o + B.W.T_ABBR:o + B.W.T_ABBR + B.W.T_ABBR_LEN]).split(b"\0")[0].decode())


def player_name(raw, pid):
    for o in range(0, len(raw) - E.P_REC + 1, E.P_REC):
        if int.from_bytes(raw[o + E.P_ID:o + E.P_ID + 4], "little") == pid:
            return bytes(raw[o + E.P_NAME:o + E.P_NAME + E.P_NAME_LEN]).split(b"\0")[0].decode()


def main(base):
    info = B.game_info(base)
    gtid = sorted(info["league_of"])[5]               # a club of the game
    assigns = lbplayers.load(base, "PlayerAssignment.bin")
    gpid = next(int.from_bytes(assigns[o + E.A_PID:o + E.A_PID + 4], "little")
                for o in range(0, len(assigns) - lbplayers.A_REC + 1, lbplayers.A_REC)
                if int.from_bytes(assigns[o + E.A_TID:o + E.A_TID + 4], "little") == gtid)
    names = ["Quick FC %02d" % (k + 1) for k in range(10)]
    abbrs = ["Q%02d" % (k + 1) for k in range(10)]
    r1 = {"world": WORLD,
          "leagues": [{"name": "Quick Liga", "country": "Albania", "clubs": 10, "legs": 2,
                       "club_names": names, "club_abbrs": abbrs}],
          "edits": {"clubs": {str(gtid): {"name": "Game Club Renamed"}}},
          "players": {"Quick Liga/0": {"edits": {"0": {"name": "Ante Prvi"},
                                                 "1": {"name": "Bruno Drugi", "newlife_id": "990001"}}},
                      str(gtid): {"edits": {str(gpid): {"name": "Game Player One"}},
                                  "add": [{"name": "Dodani Igrac", "newlife_id": "990002"}]}}}
    r2 = copy.deepcopy(r1)
    L = r2["leagues"][0]
    L["club_names"][2] = "Brand New Name"             # a new club renamed, its short name its own
    L["club_abbrs"][4] = "ZZZ"                        # a short name alone
    r2["edits"]["clubs"][str(gtid)]["name"] = "Game Club Again"
    r2["edits"]["clubs"][str(gtid)]["abbr"] = "GCA"
    r2["players"]["Quick Liga/0"]["edits"]["1"]["name"] = "Bruno Preimenovan"   # known by his NewLife id
    r2["players"][str(gtid)]["add"][0]["name"] = "Dodani Drugacije"
    r2["players"][str(gtid)]["edits"][str(gpid)]["name"] = "Game Player Renamed"

    quick, full = new_game(), new_game()
    try:
        build(quick, base, r1)
        build(full, base, r1)
        log, secs_q = build(quick, base, r2)
        text = "\n".join(log)
        ok("names alone: no full Build (%.1f s; %s)" % (secs_q, [t for t in log if "full Build" in t]), "only names" in text and "a full Build" not in text)
        os.remove(os.path.join(world(full), B.INPUT))  # no record of the last Build: a full one
        logf, secs_f = build(full, base, r2)
        ok("the other world: a full Build (%.1f s)" % secs_f, "only names" not in "\n".join(logf))
        tq, tf = table(quick, "Team.bin"), table(full, "Team.bin")
        pl = json.load(open(os.path.join(world(quick), "leaguebuilder-plan.json"), encoding="utf-8"))
        tid2, tid4 = pl["leagues"][0]["teams"][2], pl["leagues"][0]["teams"][4]
        ok("a new club's new name in Team.bin: %s" % (team_rec(tq, tid2),), team_rec(tq, tid2)[0] == "Brand New Name")
        ok("a new short name: %s" % (team_rec(tq, tid4),), team_rec(tq, tid4)[1] == "ZZZ")
        ok("a club of the game's name and short name: %s" % (team_rec(tq, gtid),),
           team_rec(tq, gtid) == ("Game Club Again", "GCA"))
        diff = [i for i in range(0, len(tq), B.W.T_REC) if tq[i:i + B.W.T_REC] != tf[i:i + B.W.T_REC]]
        ok("Team.bin as a full Build writes it (%d records differ)" % len(diff), tq == tf)
        pq, pf = table(quick, "Player.bin"), table(full, "Player.bin")
        iq = ids(quick)
        ok("a new club's player renamed in Player.bin",
           player_name(pq, iq["clubs"]["Quick Liga/0"]["1"]) == "Bruno Preimenovan")
        ok("the game's player renamed", player_name(pq, gpid) == "Game Player Renamed")
        ok("an added player renamed", player_name(pq, iq["clubs"][str(gtid)]["+0"]) == "Dodani Drugacije")
        pd = [i for i in range(0, len(pq), E.P_REC) if pq[i:i + E.P_REC] != pf[i:i + E.P_REC]]
        ok("Player.bin as a full Build writes it (%d records differ)" % len(pd), len(pq) == len(pf) and not pd)
        ok("PlayerAssignment.bin the same", table(quick, "PlayerAssignment.bin") == table(full, "PlayerAssignment.bin"))
        f_ids = ids(full)
        for k in ("clubs", "names", "fillers", "people", "retired"):
            ok("the ids file's %s as a full Build's" % k, iq.get(k) == f_ids.get(k))
        ok("the plan's names as a full Build's", plan_names(quick) == plan_names(full))
        # every other file of the world (kits, crests, the competition tables...) as a full Build makes it;
        # the record of the Build and the plan (its names checked above) are the Build's own
        def files(game):
            root, out = world(game), {}
            for d, _s, fs in os.walk(root):
                for f in fs:
                    rel = os.path.relpath(os.path.join(d, f), root).replace("\\", "/")
                    if rel in (B.INPUT, "leaguebuilder-plan.json", "fl26playerids.json") or rel.endswith(".log"):
                        continue
                    data = open(os.path.join(d, f), "rb").read()
                    if rel == "leaguebuilder-kits.json":   # the kits' index: each file's time beside its hash
                        k = json.loads(data)
                        data = json.dumps({n: (v[:1] + v[2:] if isinstance(v, list) else v)
                                           for n, v in (k.get("files") or {}).items()}, sort_keys=True).encode()
                    out[rel] = hashlib.sha1(data).hexdigest()
            return out
        fq, ff = files(quick), files(full)
        bad = sorted(r for r in set(fq) | set(ff) if fq.get(r) != ff.get(r))
        ok("every other file of the world as a full Build's (%d files; differ: %s)" % (len(fq), bad[:8]), not bad)
        print("   quick %.1f s, full %.1f s" % (secs_q, secs_f))
        # once more, names only: the record of the quick Build keeps the next one quick
        r3 = copy.deepcopy(r2)
        r3["leagues"][0]["club_names"][7] = "Seventh Renamed"
        log, _s = build(quick, base, r3)
        ok("a second rename is quick too", "only names" in "\n".join(log))
        # what a full Build reads as another club or player: never the quick way
        for what, change, why in (
                ("two clubs swap names", lambda r: (r["leagues"][0]["club_names"].__setitem__(0, "Zero Renamed"),
                                                    r["leagues"][0]["club_names"].__setitem__(8, "Quick FC 01")),
                 "took a name another club had"),
                ("a player with no NewLife id renamed",
                 lambda r: r["players"]["Quick Liga/0"]["edits"]["0"].__setitem__("name", "Ante Drugi"),
                 "is known by his name"),
                ("a filler given a name", lambda r: r["players"].__setitem__("Quick Liga/3", {"edits": {"5": {
                    "name": "Novi Klub Igrac"}}}),
                 "renamed is known by his name|filler player")):
            r = copy.deepcopy(r3)
            change(r)
            log, _s = build(quick, base, r)
            hit = [t for t in log if t.startswith("a full Build:")]
            ok("%s: a full Build (%s)" % (what, hit), hit and any(w in hit[0] for w in why.split("|")))
            r3 = r
    finally:
        shutil.rmtree(quick, ignore_errors=True)
        shutil.rmtree(full, ignore_errors=True)
    print("1..%d" % N)
    print("all passed")


if __name__ == "__main__":
    main(sys.argv[1])
