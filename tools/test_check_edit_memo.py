"""python tools/test_check_edit_memo.py

08.12.2026: lbplayers.check_edit keeps the answer for a rating field and a value (_FIELD_ERR): the
GigaPack's plan() checked its 121,713 player edits, 9.4 million playeredit.parse calls, at every Build.
Its sentences are the ones of the check without the memo (the function as it was, kept here), edit for
edit and in order, on random edits of every field kind with good, bad, empty, spaced, int and other
values, checked twice (the second time from the memo). No game.
"""
import os, random, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lbplayers as L
import playeredit as E

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def old_check_edit(ch, *, asset_check=L.check_player_asset):
    """check_edit as it was before 08.12.2026"""
    err = []
    for k, v in ch.items():
        v = str(v).strip()
        if v == "":
            continue
        if k in E.FIELDS:
            try:
                E.parse(k, v)
            except ValueError as e:
                err.append(str(e))
        elif k == "name":
            if len(v.encode("utf-8")) > E.P_NAME_LEN - 1:
                err.append("name %r is longer than %d bytes" % (v, E.P_NAME_LEN - 1))
        elif k in ("shirt", "order"):
            lo, hi = (1, 99) if k == "shirt" else (0, 63)
            if not (v.isdigit() and lo <= int(v) <= hi):
                err.append("%s %r is not %d-%d" % (k, v, lo, hi))
        elif k in ("face", "portrait"):
            err += asset_check(k, v)
        elif k == "id":
            if not (v.isdigit() and 1 <= int(v) <= L.PID_MAX):
                err.append("player id %r is not 1-%d" % (v, L.PID_MAX))
        elif k in ("newlife_runtime", "newlife_native", "newlife_identity_name"):
            continue
        elif k in ("newlife_id", "birth_date"):
            if len(v) > 32:
                err.append("%s %r is too long" % (k, v))
        elif k == "keep_id":
            if not (v.isdigit() and 1 <= int(v) <= L.PID_MAX):
                err.append("player id %r is not 1-%d" % (v, L.PID_MAX))
        elif k != "like":
            err.append("unknown field %r" % k)
    return err


def value(rng, k):
    lo, hi = E.LIMITS.get(k, (0, 99))
    r = rng.random()
    if r < 0.3:
        return rng.randint(lo - 3, hi + 3)
    if r < 0.5:
        return str(rng.randint(lo - 3, hi + 3))
    if r < 0.55:
        return " %d " % rng.randint(lo, hi)
    if r < 0.6:
        return ""
    if r < 0.65:
        return "  "
    if r < 0.7:
        return rng.choice(["abc", "1.5", "-", "7x", "Left", "right", "L", "cf", "GK", "xx"])
    if r < 0.75:
        return rng.choice([True, False, None, 1.0, 72.5, [1], {"a": 1}])
    if r < 0.8:
        return rng.choice(E.POSITIONS).lower()
    return rng.randint(lo, hi)


def main():
    rng = random.Random(8122026)
    fields = sorted(E.FIELDS) + ["name", "shirt", "order", "id", "newlife_id", "keep_id", "like", "bogus",
                                 "newlife_runtime", "birth_date"]
    edits = []
    for _ in range(20000):
        ch = {}
        for k in rng.sample(fields, rng.randint(1, 8)):
            ch[k] = value(rng, k) if k in E.FIELDS else rng.choice(["", "Ivan", "x" * 80, 5, "12", "0", "100",
                                                                     "abc", " 7 ", "9" * 40])
        edits.append(ch)
    no_asset = lambda k, v: ["asset %s" % v]
    L._FIELD_ERR.clear()
    first = [L.check_edit(ch, asset_check=no_asset) for ch in edits]
    want = [old_check_edit(ch, asset_check=no_asset) for ch in edits]
    ok("the sentences of the check without the memo, edit for edit (%d edits, %d with problems)"
       % (len(edits), sum(1 for w in want if w)), first == want)
    n = len(L._FIELD_ERR)
    again = [L.check_edit(ch, asset_check=no_asset) for ch in edits]
    ok("checked again from the memo (%d values kept): the same" % n, again == want and n > 100)
    ok("a bool is not taken for 1 (True and 1 of a field differ in the check: %r / %r)"
       % (L.check_edit({"Stronger Foot": True}), L.check_edit({"Stronger Foot": 1})),
       L.check_edit({"Stronger Foot": True}) == old_check_edit({"Stronger Foot": True})
       and L.check_edit({"Stronger Foot": 1}) == old_check_edit({"Stronger Foot": 1}))
    print("1..%d" % N)
    print("all passed")


if __name__ == "__main__":
    main()
