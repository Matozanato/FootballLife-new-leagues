"""python tools/test_quick_build.py

Build without a full Build (leaguebuilder.pictures_only), 26.11.2026 (jibibi, mato: "opcenito je
glupo za neke stvari raditi kompletni build, za dresove isto"):
- a club crest that was the world's own copy ("gone": a world from a zip, its picture on the PC the
  recipe was made on) given a picture of this PC: only that crest is drawn again
- a club with no crest given its first one: the same key, only that crest
- a kit's colours changed: the kits are made again on their own, the club's shield crest drawn
  in its new colours, the last Build's kit files that are not made any more go
- anything else changed, or a picture gone missing: a full Build, and the log says why
- 27.11.2026 (mato: two stadiums given, a Build of 40 minutes): a club's home stadium and game
  stadium (Edit club) changed: no full Build -- the world's plan gets them (Switch on writes
  map_teams.txt from it) and the club's Team.bin byte is the one a full Build gives
The plan pictures_only is given is the one Build gets, without "teams" (the full Build gives them
later): 26.11. the exe test on the GigaPack made a full Build of three changed kits ("the leagues are
not the last Build's") while this test, giving its plans with teams, passed.
"""
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import leaguebuilder as B
import mkkits

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def read(p):
    with open(p, "rb") as f:
        return f.read()


def strict(a, b):
    """a == b, and of the same types all through (a tuple is not a list, 1 is not 1.0 or True)"""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        return list(a) == list(b) and all(type(k) is str and strict(a[k], b[k]) for k in a)
    if isinstance(a, list):
        return len(a) == len(b) and all(strict(x, y) for x, y in zip(a, b))
    return a == b


KEPT = []                       # (plan kept for the Switch on, the plan read from the file) checked


def note_checked(path, plan):
    """08.12.2026: the plan pictures_only keeps for the Switch on right after it (written_plan) is
    the one a read of the file gives, type for type"""
    REAL_NOTE(path, plan)
    with open(path, encoding="utf-8") as f:
        KEPT.append(strict(B.written_plan(path), json.load(f)))


REAL_NOTE = B.note_written_plan


def main():
    from PIL import Image
    tmp = tempfile.mkdtemp()
    real_build_kits = B.build_kits
    B.note_written_plan = note_checked
    try:
        pic = os.path.join(tmp, "crest.png")
        Image.new("RGBA", (40, 60), (10, 20, 200, 255)).save(pic)
        pic2 = os.path.join(tmp, "crest2.png")
        Image.new("RGBA", (40, 60), (200, 20, 10, 255)).save(pic2)
        gone = os.path.join(tmp, "not here", "crest.png")      # what another PC's recipe carries
        base = os.path.join(tmp, "base")
        os.makedirs(base)
        out = os.path.join(tmp, "livecpk", "_FL26Test")
        os.makedirs(out)
        with open(os.path.join(out, "fl26world.txt"), "w") as f:     # a built world has its world file
            f.write("world _FL26Test\n")

        made = {"n": 0, "kits": None}

        def fake_kits(pl, root, base_, game=None, log=print, team_bin=None, same=None):
            """build_kits without the game's kits file: one definition per club, its colours inside;
            same: as mkkits --same, a kit the world has byte for byte is named in SAME_LIST, not written"""
            made["n"] += 1
            made["team_bin"] = team_bin
            made["same"] = same
            if same:
                import pcopy
                items = [(os.path.join(root, mkkits.TEAM_DIR, str(tid), "kit.bin"),
                          ((L.get("club_kits") or [""] * 9)[k] or "-").encode())
                         for L in pl["leagues"] for k, tid in enumerate(L["teams"])]
                got = pcopy.write_files(items, same=lambda d: os.path.join(same, os.path.relpath(d, root)))
                with open(os.path.join(root, mkkits.SAME_LIST), "w", encoding="utf-8") as f:
                    f.write("".join(os.path.relpath(d, root).replace(os.sep, "/") + "\n"
                                    for d, v in got.items() if v == pcopy.SAME))
                return True
            # the real one writes kit-colours.json.tmp straight into root (26.11.: a missing root
            # sent the GigaPack's quick Build to a full one)
            made["root_there"] = made.get("root_there", True) and os.path.isdir(root)
            for L in pl["leagues"]:
                for k, tid in enumerate(L["teams"]):
                    d = os.path.join(root, mkkits.TEAM_DIR, str(tid))
                    os.makedirs(d, exist_ok=True)
                    with open(os.path.join(d, "kit.bin"), "w") as f:
                        f.write((L.get("club_kits") or [""] * 9)[k] or "-")
            return True
        B.build_kits = fake_kits

        def plan(crests, kits, name="Liga"):
            return {"world": "_FL26Test", "leagues": [{
                "name": name, "cid": 3001, "country": "Croatia",
                "teams": [901, 902, 903], "abbrs": ["GON", "NON", "KIT"],
                "club_names": ["Gone crest", "No crest", "Kit club"],
                "club_crests": crests, "club_kits": kits}]}

        # the world as its last Build left it: 901's crest is the world's own (gone), 902 has none
        first = plan([gone, None, None], ["", "", "stripes #ff0000 #ffffff #ff0000"])
        g0 = set()
        B.pictures(first, out, base, log=lambda t: None, gone=g0)    # its kits too (build_kits)
        ok("Build's pictures make the kits through build_kits", made["n"] == 1)
        stale = os.path.join(out, mkkits.TEAM_DIR, "999", "kit.bin")    # a kit the next one does not make
        os.makedirs(os.path.dirname(stale))
        open(stale, "w").write("old")
        with open(os.path.join(out, "leaguebuilder-plan.json"), "w", encoding="utf-8") as f:
            json.dump(first, f)
        B.write_manifest(out)
        def given(p):
            """p as Build is given it: no teams yet, the clubs counted"""
            q = json.loads(json.dumps(p))
            for L in q["leagues"]:
                L["clubs"] = len(L.pop("teams"))
            return q
        key = lambda p: B.input_key(given(p), base, None)
        nokits = lambda p: B.input_key(given(p), base, None, kits=False)
        B.write_input(out, key(first), first, base, nokits(first))
        ok("the world's own crest is noted as gone", g0 and all(r in set(json.load(open(os.path.join(out, B.INPUT)))["gone"]) for r in g0))

        def quick(p):
            log = []
            got = B.pictures_only(given(p), base, None, out, key(p), log.append, nokits(p))
            return got, log
        crest901 = os.path.join(out, B.crest_files(901)[0])
        crest902 = os.path.join(out, B.crest_files(902)[0])
        crest903 = os.path.join(out, B.crest_files(903)[0])
        before901, before902, before903 = read(crest901), read(crest902), read(crest903)

        # 1. the gone crest gets a picture of this PC
        second = plan([pic, None, None], ["", "", "stripes #ff0000 #ffffff #ff0000"])
        ok("a crest given its picture keeps the key", key(second) == key(first))
        got, log = quick(second)
        ok("the world's own crest given a picture here: no full Build (%s)" % log[-1:], got)
        ok("its crest is drawn again", read(crest901) != before901)
        ok("the other crests stay", read(crest902) == before902 and read(crest903) == before903)
        ok("no kits made for pictures alone", made["n"] == 1)
        ok("the log says pictures", any("only pictures changed" in l for l in log))
        ok("901 is not gone any more", not set(json.load(open(os.path.join(out, B.INPUT)))["gone"]) & set(B.crest_files(901)))

        # 2. a club with no crest gets its first one
        third = plan([pic, pic2, None], ["", "", "stripes #ff0000 #ffffff #ff0000"])
        ok("a first crest keeps the key", key(third) == key(second))
        got, log = quick(third)
        ok("a club's first crest: no full Build (%s)" % log[-1:], got)
        ok("its crest is the picture now", read(crest902) != before902)

        # 3. a kit's colours change: the kits alone, and 903's shield in its new colours
        fourth = plan([pic, pic2, None], ["", "", "hoops #0000ff #ffff00 #0000ff"])
        ok("new kits change the key", key(fourth) != key(third))
        ok("but not the key without kits", nokits(fourth) == nokits(third))
        ino = lambda t: os.stat(os.path.join(out, mkkits.TEAM_DIR, str(t), "kit.bin")).st_ino
        ino901, ino902 = ino(901), ino(902)
        got, log = quick(fourth)
        ok("new kit colours: no full Build (%s)" % log[-1:], got)
        ok("the kits made against the world (same)", made.get("same") == out)
        ok("the kits that did not change are the world's own files, left as they were",
           (ino(901), ino(902)) == (ino901, ino902) and ino(903) != 0)
        ok("the log says 1 written, 2 the same", any("(1 files written, 2 the same as before" in l for l in log))
        ok("the kits were made on their own, from the world's Team.bin", made["n"] == 2 and
           made["team_bin"] == os.path.join(out, "common", "etc", "pesdb", "Team.bin"))
        ok("build_kits was given a folder that is there (it writes kit-colours.json.tmp in it)",
           made.get("root_there") is True)
        ok("the kit has its new colours", open(os.path.join(out, mkkits.TEAM_DIR, "903", "kit.bin")).read() == "hoops #0000ff #ffff00 #0000ff")
        ok("the shield crest drawn in the kit's colours changed", read(crest903) != before903)
        ok("a kit the last Build made and this one does not is gone", not os.path.exists(stale))
        man = open(os.path.join(out, B.MANIFEST), encoding="utf-8").read().split("\n")
        ok("the manifest has the kits, not the old one", mkkits.TEAM_DIR + "/903/kit.bin" in man and
           mkkits.TEAM_DIR + "/999/kit.bin" not in man)
        ok("the plan the world keeps has the new colours",
           json.load(open(os.path.join(out, "leaguebuilder-plan.json"), encoding="utf-8"))["leagues"][0]["club_kits"][2] == "hoops #0000ff #ffff00 #0000ff")
        ok("the log says pictures and kits", any("only pictures and kits changed" in l for l in log))

        # 4. nothing changed: no full Build, nothing made
        got, log = quick(fourth)
        ok("nothing changed: no full Build", got and made["n"] == 2)

        # 5. a league renamed: a full Build, and why
        fifth = plan([pic, pic2, None], ["", "", "hoops #0000ff #ffff00 #0000ff"], name="Liga 2")
        got, log = quick(fifth)
        ok("a renamed league: a full Build", not got)
        ok("the log says why", any(l.startswith("a full Build: more than pictures, kits, stadiums and names") for l in log))

        # 6. a picture of this PC gone missing: a full Build (keep_added decides)
        os.remove(pic2)
        got, log = quick(plan([pic, pic2, None], ["", "", "hoops #0000ff #ffff00 #0000ff"]))
        ok("a picture gone missing: a full Build", not got and any("went missing" in l for l in log))

        # 7. (D3 of the 617174ca chain, exe de58ef19: the GigaPack as a new player, Adelaide's kit
        # colours -> "a full Build: a changed picture is not on this PC") a club whose crest is the
        # world's own copy (gone) gets new kit colours: the kits alone, its crest stays as it is
        out = os.path.join(tmp, "livecpk", "_FL26Test2")
        os.makedirs(out)
        with open(os.path.join(out, "fl26world.txt"), "w") as f:
            f.write("world _FL26Test2\n")
        a = plan([gone, None, None], ["stripes #ff0000 #ffffff #ff0000", "", ""])
        B.pictures(a, out, base, log=lambda t: None, gone=set())
        own = os.path.join(out, B.crest_files(901)[0])
        with open(own, "wb") as f:                 # the author's crest, as the zip brought it
            f.write(b"the world's own crest")
        with open(os.path.join(out, "leaguebuilder-plan.json"), "w", encoding="utf-8") as f:
            json.dump(a, f)
        B.write_manifest(out)
        B.write_input(out, key(a), a, base, nokits(a))
        n0 = made["n"]
        b = plan([gone, None, None], ["hoops #0000ff #ffff00 #0000ff", "", ""])
        log = []
        got = B.pictures_only(given(b), base, None, out, key(b), log.append, nokits(b))
        ok("new kit colours of a club with the world's own crest: no full Build (%s)" % log[-1:], got)
        ok("its crest is the world's own still, byte for byte", read(own) == b"the world's own crest")
        ok("its kit was made again with the new colours", made["n"] == n0 + 1 and
           open(os.path.join(out, mkkits.TEAM_DIR, "901", "kit.bin")).read() == "hoops #0000ff #ffff00 #0000ff")
        ok("the crest is still noted as gone", set(B.crest_files(901)) <= set(json.load(open(os.path.join(out, B.INPUT)))["gone"]))
        # ... and with that copy not in the world any more: a full Build, as before
        for r in B.crest_files(901):
            if os.path.exists(os.path.join(out, r)):
                os.remove(os.path.join(out, r))
        c = plan([gone, None, None], ["stripes #00ff00 #000000 #00ff00", "", ""])
        log = []
        got = B.pictures_only(given(c), base, None, out, key(c), log.append, nokits(c))
        ok("the world's own crest missing from the world: a full Build (%s)" % log[-1:],
           not got and any("not on this PC" in l for l in log))

        # 8. (27.11.2026, mato: two stadiums given, a Build of 40 minutes) a club's home stadium
        # (Stadium Server) and another club's game stadium: no full Build
        import lbgamestadiums as G, mkworld as W, pesdb
        out = os.path.join(tmp, "livecpk", "_FL26Test3")
        os.makedirs(os.path.join(out, "common", "etc", "pesdb"))
        with open(os.path.join(out, "fl26world.txt"), "w") as f:
            f.write("world _FL26Test3\n")
        s0 = plan([None, None, None], ["", "", ""], name="Stadia")
        s0["leagues"][0]["tier"] = 1
        auto = G.league(3, 1, "Croatia", {}, {})
        raw = bytearray()
        for k, tid in enumerate((901, 902, 903)):
            r = bytearray(W.T_REC)
            r[W.T_ID:W.T_ID + 4] = tid.to_bytes(4, "little")
            r[G.T_STADIUM] = auto[k]
            raw += r
        team = os.path.join(out, "common", "etc", "pesdb", "Team.bin")
        with open(team, "wb") as f:
            f.write(pesdb.wesys_pack(bytes(raw)))
        B.pictures(s0, out, base, log=lambda t: None, gone=set())
        with open(os.path.join(out, "leaguebuilder-plan.json"), "w", encoding="utf-8") as f:
            json.dump(s0, f)
        B.write_manifest(out)
        nost = lambda p: B.input_key(given(p), base, None, kits=False, stadiums=False)
        B.write_input(out, key(s0), s0, base, nokits(s0), nost(s0))
        n0 = made["n"]
        s1 = json.loads(json.dumps(s0))
        st = {"folder": "Croatia\\Poljud", "slot": "009", "name": "Poljud"}
        hand = next(i for i in sorted(G.STADIUMS) if i != auto[2])
        s1["players"] = {"Stadia/0": {"stadium": st}, "Stadia/2": {"game_stadium": hand}}
        ok("stadiums change the key and the key without kits", key(s1) != key(s0) and nokits(s1) != nokits(s0))
        ok("but not the key without stadiums", nost(s1) == nost(s0))
        log = []
        got = B.pictures_only(given(s1), base, None, out, key(s1), log.append, nokits(s1), nost(s1))
        ok("two stadiums given: no full Build (%s)" % log[-1:], got)
        ok("no kits made for stadiums alone", made["n"] == n0)
        kept = json.load(open(os.path.join(out, "leaguebuilder-plan.json"), encoding="utf-8"))
        ok("the world's plan has the home stadium (Switch on writes map_teams.txt from it)",
           kept["players"]["Stadia/0"]["stadium"] == st)
        ok("... and the game stadium picked by hand", kept["players"]["Stadia/2"]["game_stadium"] == hand)
        import lbstadiums
        ok("lbstadiums.wanted reads the home stadium from the world's plan",
           lbstadiums.wanted(kept).get(901) == ("Stadia/0", st))
        now = G.read_team_bin(team)
        ok("Team.bin: the club picked by hand plays at %s, the others where a full Build puts them (%s)"
           % (G.name(hand), now), now == {901: auto[0], 902: auto[1], 903: hand})
        full_pick = G.league(3, 1, "Croatia", {}, G.fixed_of(kept, kept["leagues"][0]))
        ok("which is the full Build's pick for the league", [now[t] for t in (901, 902, 903)] == full_pick)
        ok("the log says stadiums", any(l.startswith("only stadiums changed") for l in log))
        ok("the record has the new key", json.load(open(os.path.join(out, B.INPUT)))["key"] == key(s1))
        # the hand pick taken back: the automatic one again, still no full Build
        s2 = json.loads(json.dumps(s1))
        del s2["players"]["Stadia/2"]
        log = []
        got = B.pictures_only(given(s2), base, None, out, key(s2), log.append, nokits(s2), nost(s2))
        ok("a game stadium back to automatic: no full Build, Team.bin as at first (%s)" % log[-1:],
           got and G.read_team_bin(team) == {901: auto[0], 902: auto[1], 903: auto[2]})
        ok("the plan has no hand pick any more",
           "game_stadium" not in json.load(open(os.path.join(out, "leaguebuilder-plan.json"), encoding="utf-8"))["players"].get("Stadia/2", {}))
        # a stadium and a league renamed: a full Build
        s3 = json.loads(json.dumps(s2))
        s3["players"]["Stadia/1"] = {"stadium": st}
        s3["leagues"][0]["club_names"][1] = "Renamed"
        log = []
        got = B.pictures_only(given(s3), base, None, out, key(s3), log.append, nokits(s3), nost(s3))
        ok("a stadium and a club renamed: a full Build", not got)
        ok("the plan kept for the Switch on is the file's, type for type (%d/%d)" % (sum(KEPT), len(KEPT)),
           KEPT and all(KEPT))
        path = os.path.join(out, "leaguebuilder-plan.json")
        REAL_NOTE(path, {"x": 1})
        os.utime(path, ns=(os.stat(path).st_atime_ns, os.stat(path).st_mtime_ns + 10 ** 9))
        ok("a plan file changed after it was written: read again", B.written_plan(path) is None)
        REAL_NOTE(path, {"x": 1})
        ok("taken once", B.written_plan(path) == {"x": 1} and B.written_plan(path) is None)
    finally:
        B.note_written_plan = REAL_NOTE
        B.build_kits = real_build_kits
        shutil.rmtree(tmp, ignore_errors=True)
    print("%d passed" % N)


if __name__ == "__main__":
    main()
