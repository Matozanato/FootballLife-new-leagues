r"""21.11.2026 (mcattom8115): a ledger put in recipes\ledgers as <world>.fl26ids.json (Windows hid the
extension, the browser added .json) is found like <world>.fl26ids; other files are not."""
import json, os, sys, tempfile
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import idledger

fails = 0
def check(ok, what):
    global fails
    print(("ok   " if ok else "FAIL ") + what)
    fails += not ok

with tempfile.TemporaryDirectory() as app:
    os.environ["APPDATA"] = app
    d = idledger.store_dir(); os.makedirs(d)
    def put(name, body):
        with open(os.path.join(d, name), "w", encoding="utf-8") as f:
            f.write(body)
    put("_FL26Megapack.fl26ids.json", json.dumps({"format": "fl26ids-ledger", "world": "_FL26Megapack", "lineage": "abcdef123456", "number": 3}))
    put("_FL26Other.fl26ids.json", json.dumps({"format": "fl26ids-ledger", "world": "_FL26Other", "lineage": "x", "number": 1}))
    put("notes.json", json.dumps({"format": "fl26ids-ledger", "world": "_FL26Megapack", "number": 9}))
    got = idledger.store_files("_FL26Megapack")
    check(len(got) == 1 and got[0][0] == 3 and got[0][2].endswith(".fl26ids.json"),
          "_FL26Megapack.fl26ids.json counts as the world's ledger (number 3): %r" % (got,))
    check(all("_FL26Other" not in g[2] for g in got), "another world's .fl26ids.json is not taken")
    check(all(not g[2].endswith("notes.json") for g in got), "a .json without .fl26ids in its name is not taken")
    put("_FL26Megapack.abcdef123456.4.fl26ids", json.dumps({"format": "fl26ids-ledger", "world": "_FL26Megapack", "lineage": "abcdef123456", "number": 4}))
    got = idledger.store_files("_FL26Megapack")
    check([g[0] for g in got] == [3, 4], "with the history's own file both count, in order: %r" % ([g[0] for g in got],))

print("test_ledger_extra_ext: %s" % ("ok" if not fails else "%d FAILED" % fails))
sys.exit(1 if fails else 0)
