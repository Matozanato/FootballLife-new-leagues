r"""python tools/test_keep_ledger.py

21.11.2026 (maxim_goldun6715, xandemelo6345 in #support): GigaPack made editable, a club renamed or
leagues taken out, Build -> "the recipe's id_lineage is 808dab14..., but this PC has no id ledger of
it". The zip brings the world's id ledger (livecpk\<world>\fl26ids-ledger.json) and Build finds it
there (idledger.find, livecpk), but keep_added leaves it out of the new world folder (review 10): when this PC's history did not
get it, the first Build worked and every Build after it stopped. Now Build keeps the ledger it
found there in the history (idledger.keep_found), as Make it editable does.
"""
import os, shutil, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import idledger
import leaguebuilder as LB

N = 0
WORLD = "_FL26Megapack"
LINEAGE = "808dab1461fb482db8f5da5a4d5a5264"
LEDGER = "fl26ids-ledger.json"


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def put(root, rel, data):
    p = os.path.join(root, rel)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f:
        f.write(data)


def ledger():
    return {"format": idledger.FORMAT, "format_version": idledger.FORMAT_VERSION, "world": WORLD,
            "version": "GigaPack 1.0", "number": 7, "lineage": LINEAGE, "made": "20261119-191947",
            "plan": {"leagues": [], "others": [], "away_leagues": [], "cup_ids": {}}, "players": {},
            "retire": {}, "chain": []}


def build(livecpk, files, logs):
    """a Build as build_world does it: the new world in <world>.building, keep_added, swap_in"""
    out = os.path.join(livecpk, WORLD)
    tmp = out + ".building"
    for rel, data in files.items():
        put(tmp, rel, data)
    hashes = LB.write_manifest(tmp)
    if os.path.exists(out):
        LB.keep_added(out, tmp, logs.append, (), hashes, ())
    LB.swap_in(tmp, out)
    return out


base = tempfile.mkdtemp(prefix="keepledger")
try:
    store = os.path.join(base, "store")
    os.environ["FL26_LEDGER_STORE"] = store                           # this PC shared nothing
    livecpk = os.path.join(base, "livecpk")
    world = os.path.join(livecpk, WORLD)
    put(world, "fl26world.txt", b"world from the zip\n")
    idledger.save(ledger(), os.path.join(world, LEDGER))               # what Install of the zip leaves
    put(world, LB.EDITED, b"")                                          # editable, the history empty
    recipe = {"world": WORLD, "id_lineage": LINEAGE, "leagues": []}

    def find():
        """what plan_of / leaguebuilder's main do before a Build"""
        notes = []
        p, led = idledger.find(recipe, None, livecpk, notes)
        idledger.keep_found(p, led, livecpk, notes)
        return p, led, notes

    p, led, notes = find()
    ok("the first Build finds the zip's ledger", led is not None and led["lineage"] == LINEAGE)
    kept = os.path.join(store, os.path.basename(idledger.store_file(led)))
    ok("and keeps it in this PC's history", os.path.isfile(kept) and idledger.load(kept, WORLD) == ledger())
    ok("the log says so", any("kept on this PC" in n for n in notes))

    build(livecpk, {"fl26world.txt": b"first build\n"}, [])
    ok("the Build's world folder has no ledger (review 10: not a file someone added)",
       not os.path.exists(os.path.join(world, LEDGER)))
    p, led, notes = find()
    ok("the second Build finds it in the history (it stopped with LedgerError before)",
       led is not None and led["version"] == "GigaPack 1.0" and os.path.normcase(p) == os.path.normcase(kept))
    ok("nothing is kept twice", not any("kept on this PC" in n for n in notes))
    build(livecpk, {"fl26world.txt": b"second build\n"}, [])
    ok("and the third", find()[1] is not None)

    # without keep_found: exactly the players' stop
    shutil.rmtree(store)
    try:
        idledger.find(recipe, None, livecpk, [])
        stopped = False
    except idledger.LedgerError as e:
        stopped = "has no id ledger of it" in str(e)
    ok("(the players' case: history empty, folder built again -> the stop)", stopped)

    # a test zip's ledger and a ledger outside livecpk are not kept
    put(world, LEDGER, b"")
    idledger.save(dict(ledger(), test=True), os.path.join(world, LEDGER))
    ok("a test zip's ledger is not kept", idledger.keep_found(os.path.join(world, LEDGER),
                                                              dict(ledger(), test=True), livecpk) is None)
    own = os.path.join(base, "recipes", "mine.fl26ids")
    idledger.save(ledger(), own)
    ok("the recipe's own id_ledger is not copied", idledger.keep_found(own, ledger(), livecpk) is None
       and not os.path.isdir(store))
    ok("no livecpk: nothing", idledger.keep_found(os.path.join(world, LEDGER), ledger(), None) is None)

    # a store that cannot be written does not stop the Build
    real = idledger.store_save
    idledger.store_save = lambda led: (_ for _ in ()).throw(OSError("read-only"))
    try:
        notes = []
        r = idledger.keep_found(os.path.join(world, LEDGER), ledger(), livecpk, notes)
    finally:
        idledger.store_save = real
    ok("a store that cannot be written: said, not raised", r is None and any("not kept" in n for n in notes))

    # 21.11. (xandemelo6345): a FOLDER "<world>.fl26ids" (the ledger put inside it) in the store made
    # find() fall over (AttributeError 'NoneType' ... 'get'): only files count
    os.makedirs(store, exist_ok=True)
    for name in ("_FL26Megapack_Redux.fl26ids", "_FL26Megapack_Redux.808dab1461fb.7.fl26ids"):
        d = os.path.join(store, name)
        os.makedirs(d)
        idledger.save(ledger(), os.path.join(d, LEDGER))
        try:
            idledger.find({"world": "_FL26Megapack_Redux", "id_lineage": LINEAGE}, None, None, [])
            res = "found"
        except idledger.LedgerError as e:
            res = "stop" if "has no id ledger of it" in str(e) else str(e)
        except AttributeError as e:
            res = "AttributeError %s" % e
        ok("a folder named %s in the store: no crash, the stop that says what to do" % name, res == "stop")
        ok("and store_files lists no folder", not idledger.store_files("_FL26Megapack_Redux"))
        shutil.rmtree(d)
finally:
    shutil.rmtree(base, ignore_errors=True)
print("all %d passed" % N)
