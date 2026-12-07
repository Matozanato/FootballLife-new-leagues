r"""python tools/test_b598_cup_same_ids.py [<world zip with an id ledger>]

B598 (antonimus_, 07.12.2026, beta 2 k050u): GigaPack 1.0 made editable, the CONCACAF set up again,
Build stopped: "This Build would change ids the careers of GigaPack 1.0 hold, and that cannot be
retired: cup ccup:FL_CONCACAF: ccup:FL_CONCACAF -- ids 517/[623, 623] -> 517/[623]". The GigaPack's
ledger keeps that cup as {"cid": 517, "reg": 623, "ko": 623} (a knockout on its own first
regulation); his Build gave it {"cid": 517, "reg": 623}. A career holds the same ids either way, but
compare set the two lists [623, 623] and [623] against each other.

Now a cup is the same when its competition id and its SET of regulation ids are the same
(idledger.same_cup), in compare and in retired_now. A cup whose ids really moved still stops, a
shrunk cup is still retirable. Offline: no game, no tables.
"""
import json, os, sys, zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idledger as D

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def ids(cups):
    return {"clubs": {}, "leagues": {}, "cups": cups, "players": {}, "spent": {"rids": set(), "cids": set()}}


KEY = "ccup:FL_CONCACAF"


def main():
    old = ids({KEY: {"cid": 517, "reg": 623, "ko": 623}})

    ok("the same ids, the knockout's field gone: nothing to stop on (antonimus_'s Build)",
       D.compare(old, ids({KEY: {"cid": 517, "reg": 623}})) == {})
    ok("... and the other way round", D.compare(ids({KEY: {"cid": 517, "reg": 623}}), old) == {})
    ok("same_cup: same competition id and the same regulation ids",
       D.same_cup({"cid": 517, "reg": 623, "ko": 623}, {"cid": 517, "reg": 623}))

    moved = D.compare(old, ids({KEY: {"cid": 517, "reg": 624}}))
    ok("a regulation id that moved still stops, and cannot be retired",
       [k for k, _w, _y in moved.get("cups", [])] == [KEY]
       and not any(D.retirable("cups", y) for _k, _w, y in moved["cups"]))
    other_cid = D.compare(old, ids({KEY: {"cid": 518, "reg": 623, "ko": 623}}))
    ok("another competition id still stops", [k for k, _w, _y in other_cid.get("cups", [])] == [KEY])
    gone = D.compare(old, ids({}))
    ok("a cup that is gone is still 'gone'", gone.get("cups") == [(KEY, KEY, "gone")])

    grp = ids({KEY: {"cid": 517, "reg": 623, "ko": 625}})
    sh = D.compare(grp, ids({KEY: {"cid": 517, "reg": 623}}))
    ok("a shrunk cup (group stage gone) is still listed and retirable",
       len(sh.get("cups", [])) == 1 and D.retirable("cups", sh["cups"][0][2]))

    ok("retired_now: the same ids are not 'not in new as it was'",
       not D.retired_now(old, ids({KEY: {"cid": 517, "reg": 623}}), "cups", KEY))
    ok("retired_now: other ids are", D.retired_now(old, ids({KEY: {"cid": 517, "reg": 624}}), "cups", KEY))

    zp = sys.argv[1] if len(sys.argv) > 1 else r"E:\FL\gigapack\GigaPack-1.0.zip"
    if os.path.exists(zp):
        with zipfile.ZipFile(zp) as z:
            name = [n for n in z.namelist() if n.endswith("fl26ids-ledger.json")][0]
            led = json.loads(z.read(name).decode("utf-8"))
        real = D.of_ledger(led)
        ok("the GigaPack 1.0 ledger keeps the CONCACAF cup as reg 623 = ko 623",
           real["cups"].get(KEY) == {"cid": 517, "reg": 623, "ko": 623})
        new = json.loads(json.dumps(real["cups"]))
        new[KEY] = {"cid": 517, "reg": 623}
        mine = dict(real, cups=new)
        ok("the real ledger against itself with antonimus_'s CONCACAF row: nothing to stop on",
           "cups" not in D.compare(real, mine))
        twice = sorted(k for k, w in real["cups"].items()
                       if len(D._cup_regs(w)) != len(set(D._cup_regs(w))))
        print("# cups of the GigaPack with one regulation id twice: %d (%s)" % (len(twice), ", ".join(twice[:8])))
    else:
        print("# %s not here: the real ledger is not checked" % zp)
    print("1..%d" % N)


if __name__ == "__main__":
    main()
