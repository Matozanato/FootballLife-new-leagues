"""python test_emblem_only_cid.py <folder with the game's tables> -- #178 (nissindiaz): competition id 145 has no row
in Competition.bin, but the game ships the UEFA Nations League's emblem for it, so a new world never hands it out
(mkworld.EMBLEM_ONLY_CIDS). A world that has a league or a cup on it already (the GigaPack's Azadegan League) keeps
it: its careers hold that id, and the id ledger would stop a Build that moved it.
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leaguebuilder as B

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def league(name, country, clubs):
    return {"name": name, "country": country, "clubs": clubs, "legs": 2}


def cids(pl):
    return {p["name"]: p["cid"] for p in pl["leagues"]}


def main(base):
    ok("145 is out of a new world's pool", 145 not in B.W.cid_pool(B.CID_FROM) and 144 in B.W.cid_pool(B.CID_FROM))
    ok("and back in it for a world that holds it", 145 in B.W.cid_pool(B.CID_FROM, keep={145}))
    ok("the last Build's ids are held", B.held_cids({"leagues": [{"cid": 145}], "others": [{"cid": 150}],
                                                      "cup_ids": {"x": {"cid": 160}}}) == {145, 150, 160})
    recipe = {"world": "_FL26EmblemOnly", "leagues": [league("Emb Albania", "Albania", 10),
                                                      league("Emb Andorra", "Andorra", 10)]}
    pl1 = B.plan(recipe, base)
    ok("a new world: no league on 145 (%s)" % cids(pl1), 145 not in cids(pl1).values())
    for p in pl1["leagues"]:                 # a world built before EMBLEM_ONLY_CIDS: its first league on 145
        if p["name"] == "Emb Albania":
            p["cid"] = 145
    pl2 = B.plan(recipe, base, pl1)
    ok("a plan that had 145 keeps it (%s)" % cids(pl2), cids(pl2)["Emb Albania"] == 145)
    ok("and the other league its own id", cids(pl2)["Emb Andorra"] == cids(pl1)["Emb Andorra"])
    pl3 = B.plan(recipe, base, pl2)
    ok("and again on the next Build", cids(pl3) == cids(pl2))
    print("1..%d" % N)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
