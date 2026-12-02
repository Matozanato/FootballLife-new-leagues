r"""python tools/test_ledger_cup_case.py [<world zip with an id ledger> [<recipe json>]]

02.12.2026, hugo (Discord, MS 0.4.1, FL 2027): GigaPack 1.0 made editable, a Slovak league pack
(Rappelz96, "Slovakia NIKE LIGA and MONACObet Liga" 0.40) put on the GigaPack's Slovak league. Build
stopped: "This Build would change ids the careers of Giga1.0 hold, and that cannot be retired: cup
cup:Niké liga -- ids 503/[605] -> 771/[709]". Unticking the pack's Slovnaft Cup let it through.

The GigaPack's league is "Niké liga", the pack's "Niké Liga": the same league for the league pins
(leaguebuilder.plan looks them up by name.lower(), so the league kept regulation id 246) and for
idledger.compare (_same_league: lower case), but the national cup's ids of the last Build are keyed
"cup:<league name>" as spelled, and pinned_ids looked "cup:Niké Liga" up exactly: no ids of its own,
and 503/605 held for "another" cup, so it took the first free ones. compare then found the cup under
the league's old name (renamed) with other ids: "ids changed", which retiring does not fix.

Now kept_cups keys a cup of the last Build by the recipe's spelling of its league, so the cup takes
its ids back (and an unticked cup frees them, ticked_cups). Offline: no game, no tables.
"""
import json, os, sys, zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import idledger as D
import leaguebuilder as LB

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def fake_free(db, reserved=(), low=False, keep=(), keep_c=()):
    """free_comp_ids of a game whose every competition and regulation id is free"""
    return list(range(1, 1024)), list(range(1, 1024))


def cups_now(prev_ids, leagues, names):
    """what leaguebuilder.plan and national_cups do with the cups' ids of the last Build for leagues
    renamed only in case (plan's `renamed` stays empty: name.lower() is in the pins already)"""
    pins = {n.lower(): {"rid": 200 + k} for k, n in enumerate(names)}
    prev = LB.kept_cups(LB.renamed_cups(prev_ids, {}), names)
    prev = LB.ticked_cups(prev, leagues, names, pins)
    pl = {"prev_cup_ids": LB.kept_cups(prev, names)}
    got = {}
    for L, nm in zip(leagues, names):
        if L.get("cup"):
            cids, regs = LB.pinned_ids(pl, None, "cup:" + nm)
            got["cup:" + nm] = {"cid": cids[0], "reg": regs[0]}
    return pl["prev_cup_ids"], got


def main(zpath, rpath):
    LB.free_comp_ids = fake_free
    prev = {"cup:Niké liga": {"cid": 503, "reg": 605}, "cup:Ekstraklasa": {"cid": 501, "reg": 601}}
    names = ["Niké Liga", "Ekstraklasa"]
    leagues = [{"cup": True}, {"cup": True}]
    held, got = cups_now(prev, leagues, names)
    ok("the league's cup of the last Build is found under the recipe's spelling (%s)" % sorted(held),
       held.get("cup:Niké Liga") == {"cid": 503, "reg": 605})
    ok("... and takes its ids back: 503/605 (%s)" % got["cup:Niké Liga"],
       got["cup:Niké Liga"] == {"cid": 503, "reg": 605} and got["cup:Ekstraklasa"] == {"cid": 501, "reg": 601})
    old = D.ids_of({"leagues": [{"name": "Niké liga", "rid": 246, "cid": 240, "region": 136}],
                    "cup_ids": prev}, {})
    new = D.ids_of({"leagues": [{"name": "Niké Liga", "rid": 246, "cid": 240, "region": 136,
                                 "built_as": ["Slovak First Division"]}], "cup_ids": got}, {})
    ok("idledger.compare: nothing stops the Build (%s)" % D.compare(old, new), D.compare(old, new) == {})
    held, got = cups_now(prev, [{"cup": False}, {"cup": True}], names)
    ok("unticked, the cup's ids are free again (ticked_cups; %s)" % sorted(held),
       not any(k.lower() == "cup:niké liga" for k in held))
    held, _got = cups_now(prev, leagues, ["Nike liga", "Ekstraklasa"])
    ok("a league of another name does not take it", "cup:Niké liga" not in held and "cup:Nike liga" not in held)

    if not (zpath and os.path.isfile(zpath)):
        print("skip - the real ledger: no world zip (%s)" % zpath)
        return
    with zipfile.ZipFile(zpath) as z:
        n = next((m for m in z.namelist() if m.endswith("/" + D.LEDGER)), None)
        real = json.loads(z.read(n)) if n else None
    if real is None:
        print("skip - %s has no id ledger" % zpath)
        return
    ids = real["plan"]["cup_ids"]
    ok("%s: cup:Niké liga is 503/605" % real.get("version"), ids.get("cup:Niké liga") == {"cid": 503, "reg": 605})
    if not (rpath and os.path.isfile(rpath)):
        print("skip - the player's recipe: none given (%s)" % rpath)
        return
    recipe = json.load(open(rpath, encoding="utf-8"))
    rl = [L for L in recipe["leagues"] if not L.get("others")]
    names = [L.get("name", "").strip() for L in rl]
    case = sorted(nm for nm in names if ("cup:" + nm) not in ids
                  and any(k.lower() == ("cup:" + nm).lower() for k in ids))
    ok("the recipe: leagues whose cup is in the ledger under another case (%s)" % case, case == ["Niké Liga"])
    held, got = cups_now(ids, rl, names)
    want = {("cup:" + nm): ids[k] for nm in names for k in ids if k.lower() == ("cup:" + nm).lower()}
    moved = sorted(k for k, w in got.items() if k in want and w != {f: want[k][f] for f in ("cid", "reg")})
    ok("every national cup of the recipe the ledger has keeps its ids, Niké Liga's 503/605 too (moved: %s)"
       % moved, not moved and got.get("cup:Niké Liga") == {"cid": 503, "reg": 605})


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else r"E:\FL\gigapack\GigaPack-1.0.zip",
         sys.argv[2] if len(sys.argv) > 2 else None)
    print("%d cases passed" % N)
