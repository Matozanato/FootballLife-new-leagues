"""python tools/test_names_speed.py

08.12.2026 (FL Testovi on k050ad's way: one club of the GigaPack renamed, the Build of names only still
two minutes on the old PC; mato: "Pa ne treba za nista puni build jebote"). Two parts of it did the
whole plan's work again for the one name:
  - input_keys stripped and hashed the 5,047 clubs' edits (8.3 s): a club's three hashes are now kept
    by the hash of its edits' pickle (_CLUB_KEYS, in the INPUT record, this code only). The keys with
    the record are the keys without one, byte for byte; a club changed (a player renamed, a stadium,
    any edit) is worked out again; another code's record is not taken;
  - carry_pictures walked all 10 million values (5.7 s): a part equal to the last Build's is not
    walked. The plan it leaves is the one the walk of every value left (the old function, kept here),
    on random plans with pictures changed, added, taken away and turned into other values.
No game.
"""
import copy, json, os, random, shutil, sys, tempfile
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leaguebuilder as B

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def old_carry(src, dst):
    """carry_pictures as it was before 08.12.2026: every value walked"""
    if isinstance(src, dict) and isinstance(dst, dict):
        for k, v in src.items():
            if k in dst:
                if B.is_picture(v) or B.is_picture(dst[k]):
                    dst[k] = v
                else:
                    old_carry(v, dst[k])
    elif isinstance(src, list) and isinstance(dst, list) and len(src) == len(dst):
        for i, v in enumerate(src):
            if B.is_picture(v) or B.is_picture(dst[i]):
                dst[i] = v
            else:
                old_carry(v, dst[i])


def tree(rng, depth):
    r = rng.random()
    if depth <= 0 or r < 0.3:
        return rng.choice([rng.randrange(100), "x%d" % rng.randrange(9), "c%d.png" % rng.randrange(5),
                           None, True, 1.5, "", "logo%d.DDS" % rng.randrange(3)])
    if r < 0.65:
        return {"k%d" % i: tree(rng, depth - 1) for i in range(rng.randrange(1, 5))}
    return [tree(rng, depth - 1) for _ in range(rng.randrange(1, 5))]


def mutate(rng, t):
    """t with some values changed: pictures swapped, numbers, a key gone, a list longer"""
    if isinstance(t, dict):
        out = {}
        for k, v in t.items():
            r = rng.random()
            if r < 0.05:
                continue
            out[k] = mutate(rng, v) if r > 0.15 else tree(rng, 2)
        if rng.random() < 0.1:
            out["new"] = tree(rng, 2)
        return out
    if isinstance(t, list):
        out = [mutate(rng, v) for v in t]
        if rng.random() < 0.1:
            out.append(tree(rng, 1))
        return out
    return t if rng.random() < 0.8 else tree(rng, 1)


def main():
    rng = random.Random(8122026)
    same = 0
    for i in range(400):
        built = tree(rng, 6)
        src = mutate(rng, built) if i % 4 else copy.deepcopy(built)
        a, b = copy.deepcopy(built), copy.deepcopy(built)
        old_carry(copy.deepcopy(src), a)
        B.carry_pictures(copy.deepcopy(src), b)
        same += json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True) and a == b
    ok("carry_pictures leaves the plan the walk of every value left (%d/400 random plans)" % same, same == 400)

    tmp = tempfile.mkdtemp(prefix="namespeed")
    try:
        base = os.path.join(tmp, "pesdb")
        game = os.path.join(tmp, "game")
        os.makedirs(base)
        os.makedirs(game)
        with open(os.path.join(base, "Team.bin"), "wb") as f:
            f.write(b"\x01" * 64)
        players = {}
        for c in range(60):
            club = "League %d/%d" % (c % 3, c) if c % 5 else str(100000 + c)
            e = {"players": {str(40000 + c * 30 + j): {"name": "P %d %d" % (c, j), "ovr": rng.randrange(50, 90),
                                                        "face": "f%d.png" % j}
                             for j in range(rng.randrange(0, 6))}}
            if c % 7 == 0:
                e["stadium"] = "Stadium %d" % c
            if c % 11 == 0:
                e = {}
            players[club] = e
        pl = {"world": "_FL26T", "leagues": [{"name": "League %d" % i, "club_names": ["A%d" % i, "B%d" % i]}
                                             for i in range(3)], "players": players, "settings": {}}
        with patch.object(B, "kits_for", return_value=None), patch.object(B, "other_uniforms", return_value=[]), \
                patch.object(B, "other_unicolors", return_value=[]), \
                patch.object(B.flpaths, "EXE", os.path.join(game, "FL_2027.exe")):
            B._CLUB_KEYS["old"] = {}
            fresh = B.input_keys(pl, base, game)
            rec = json.loads(json.dumps(B._CLUB_KEYS["now"]))
            ok("every club's hashes recorded (%d)" % len(rec), len(rec) == len({json.dumps(v, sort_keys=True)
                                                                                for v in players.values()}))
            real = B._club_keys
            B._club_keys = lambda *a: (_ for _ in ()).throw(AssertionError("worked out again"))
            try:
                B._CLUB_KEYS["old"] = rec
                again = B.input_keys(copy.deepcopy(pl), base, game)
            finally:
                B._club_keys = real
            ok("with the record: the very keys, no club worked out again", again == fresh)

            for what, change in (("a player renamed", lambda p: p["League 1/1"]["players"].update(
                                     {"40030": dict(p["League 1/1"]["players"].get("40030") or {}, name="New")})),
                                 ("a stadium", lambda p: p["League 1/1"].__setitem__("stadium", "Other")),
                                 ("a rating", lambda p: p["League 1/1"]["players"].__setitem__("40031", {"ovr": 99})),
                                 ("a club's edits gone", lambda p: p.pop("League 1/1"))):
                p2 = copy.deepcopy(pl)
                change(p2["players"])
                B._CLUB_KEYS["old"] = rec
                a = B.input_keys(p2, base, game)
                B._CLUB_KEYS["old"] = {}
                b = B.input_keys(p2, base, game)
                ok("%s: the keys of no record (%s)" % (what, ", ".join("same" if x == y else "new"
                                                                        for x, y in zip(a, fresh))), a == b)
            # a record whose hashes are not this code's: the INPUT record says which code wrote it
            out = os.path.join(tmp, "world")
            os.makedirs(out)
            with open(os.path.join(out, B.INPUT), "w", encoding="utf-8") as f:
                json.dump({"code": "another", "clubkeys": rec}, f)
            B.learn_club_keys(out)
            ok("another code's record: not taken", B._CLUB_KEYS["old"] == {})
            with open(os.path.join(out, B.INPUT), "w", encoding="utf-8") as f:
                json.dump({"code": B.code_stamp(), "clubkeys": rec}, f)
            B.learn_club_keys(out)
            ok("this code's record: taken", B._CLUB_KEYS["old"] == rec)
            # a wrong record (hashes not of these edits) under the right pickle hash is the one thing that
            # would give wrong keys: the record is only ever written from hashes worked out (write_input)
            os.remove(os.path.join(out, B.INPUT))
            B.learn_club_keys(out)
            ok("no record: none taken", B._CLUB_KEYS["old"] == {})
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
        B._CLUB_KEYS["old"], B._CLUB_KEYS["now"] = {}, {}
    print("1..%d" % N)
    print("all passed")


if __name__ == "__main__":
    main()
