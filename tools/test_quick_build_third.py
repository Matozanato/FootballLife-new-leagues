"""python tools/test_quick_build_third.py

A Build after the kit folders changed makes the kits again (leaguebuilder.pictures_only,
third_state), tkkenny 30.11.2026 (Europack, ModStudio 0.4.1): kit lines of his own with p1 and p2
for the Albanian clubs, the world's folders of them deleted, then a Build. The recipe was as before,
so the Build took "only pictures changed": the kit definitions were not made again, mkkits got no
--no-third for those clubs, and the home club still offered Granada's kit as its third.

Which clubs are lent no third (no_third) hangs on the kit folders (and map.txt), not on the recipe
the Build's key is made of. Now:
- write_input keeps it ("nothird"), the full Build's and the quick one's;
- pictures_only makes the kits again (not a full Build) when it is not the last Build's, and says so;
- with the folders as the last Build left them, it does not;
- a world built before (no "nothird" in its record) with no such club: no kits made again.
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


def kit(d, slots):
    for v in slots:
        os.makedirs(os.path.join(d, v), exist_ok=True)
        with open(os.path.join(d, v, "config.txt"), "w") as f:
            f.write("ShirtColor1 = \"#ff0000\"\n")


def main():
    tmp = tempfile.mkdtemp()
    real_build_kits = B.build_kits
    try:
        base = os.path.join(tmp, "base")
        os.makedirs(base)
        out = os.path.join(tmp, "livecpk", "_FL26Test")
        os.makedirs(out)
        with open(os.path.join(out, "fl26world.txt"), "w") as f:
            f.write("world _FL26Test\n")
        made = {"n": 0}

        def fake_kits(pl, root, base_, game=None, log=print, team_bin=None, same=None):
            made["n"] += 1
            made["nothird"] = B.third_state(pl, game)
            os.makedirs(os.path.join(root, mkkits.TEAM_DIR), exist_ok=True)
            return True
        B.build_kits = fake_kits

        elb = os.path.join(tmp, "kits", "Albania", "AF Elbasani")
        din = os.path.join(tmp, "kits", "Albania", "FC Dinamo City")
        kit(elb, ("p1", "p2", "p3", "g1"))
        kit(din, ("p1", "p2", "g1"))
        pl = {"world": "_FL26Test", "leagues": [{
            "name": "Abissnet Superiore", "cid": 3001, "country": "Albania",
            "teams": [71599, 71600], "abbrs": ["ELB", "DIN"],
            "club_names": ["AF Elbasani", "FC Dinamo City"],
            "club_crests": [None, None], "club_kits": ["", ""], "kit_folders": [elb, din]}]}

        ok("third_state: the club none of whose kits has a third is lent none, the other not",
           B.third_state(pl) == [71600])
        ok("... none with plain kits (nothing is lent then)",
           B.third_state(dict(pl, editable_kits=True)) == [])

        B.pictures(pl, out, base, log=lambda t: None, gone=set())
        with open(os.path.join(out, "leaguebuilder-plan.json"), "w", encoding="utf-8") as f:
            json.dump(pl, f)
        B.write_manifest(out)

        def given(p):
            q = json.loads(json.dumps(p))
            for L in q["leagues"]:
                L["clubs"] = len(L.pop("teams"))
            return q
        key = B.input_key(given(pl), base, None)
        nokits = B.input_key(given(pl), base, None, kits=False)
        B.write_input(out, key, pl, base, nokits, None, B.third_state(pl))
        rec = json.load(open(os.path.join(out, B.INPUT), encoding="utf-8"))
        ok("write_input keeps the clubs lent no third", rec.get("nothird") == [71600])

        def quick():
            log = []
            n0 = made["n"]
            got = B.pictures_only(given(pl), base, None, out, key, log.append, nokits)
            return got, made["n"] - n0, log

        got, n, log = quick()
        ok("nothing changed: no full Build, no kits made again (%s)" % log[-1:], got and n == 0)

        # the player's Elbasani folder loses its p3 (or the world's copy of it is deleted)
        shutil.rmtree(os.path.join(elb, "p3"))
        got, n, log = quick()
        ok("a third kit gone from a club's folder: the kits made again, no full Build (%s)" % log[-1:], got and n == 1)
        ok("... with both clubs lent no third now", made["nothird"] == [71599, 71600])
        ok("... and the log says why",
           any("kits: made again" in l and "no third kit of their own" in l for l in log))
        rec = json.load(open(os.path.join(out, B.INPUT), encoding="utf-8"))
        ok("... and the record has the new state", rec.get("nothird") == [71599, 71600])

        got, n, log = quick()
        ok("the next Build with the folders as they are: no kits made again", got and n == 0)

        # a p3 of its own given back to Dinamo City: made again the other way too
        kit(din, ("p3",))
        got, n, log = quick()
        ok("a third kit put in a folder: the kits made again (%s)" % log[-1:], got and n == 1 and made["nothird"] == [71599])

        # a world built before this (its record has no "nothird")
        rec = json.load(open(os.path.join(out, B.INPUT), encoding="utf-8"))
        rec.pop("nothird")
        json.dump(rec, open(os.path.join(out, B.INPUT), "w", encoding="utf-8"))
        got, n, log = quick()
        ok("a record without the field and a club lent no third: the kits made again", got and n == 1)
        kit(elb, ("p3",))
        rec = json.load(open(os.path.join(out, B.INPUT), encoding="utf-8"))
        rec.pop("nothird")
        json.dump(rec, open(os.path.join(out, B.INPUT), "w", encoding="utf-8"))
        got, n, log = quick()
        ok("a record without the field and no such club: no kits made again", got and n == 0)

        src = open(os.path.join(HERE, "leaguebuilder.py"), encoding="utf-8").read()
        ok("the full Build keeps the state too (write_input ... third_state(pl, game))",
           "write_input(tmp, key, pl, base, key_nk, key_ns, third_state(pl, game), key_nn)" in src)
        bk = src[src.index("def build_kits("):src.index("def third_state(")]
        ok("build_kits lends no third to the clubs third_state names (the same no_third, the same real)",
           "real = {t_: d for t_, d in real_kit_folders(pl, game).items() if t_ in set(ours)}\n"
           "    nothird = no_third(pl, ours, real, game)" in bk)
        print("all passed")
    finally:
        B.build_kits = real_build_kits
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    main()
