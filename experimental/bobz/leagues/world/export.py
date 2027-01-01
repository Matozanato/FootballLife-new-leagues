"""Exports leagues.csv and clubs.csv from a world: fl26world.txt + its pesdb tables."""
import csv, os, sys
tools, world, db, out = sys.argv[1:5]
sys.path.insert(0, tools)
import pesdb
L = lambda n: pesdb.load(n, db)
teams = pesdb.team_rows(L("Team"))
comps = {c["id"]: c for c in pesdb.comp_rows(L("Competition"))}
ents = {}
for e in pesdb.entry_rows(L("CompetitionEntry")):
    ents.setdefault(e["comp"], []).append(e)
leagues = []
for ln in open(world, encoding="utf-8"):
    if not ln.startswith("league "): continue
    head, _, name = ln.rstrip("\n").partition(" name=")
    p = head.split()
    kv = dict(x.split("=", 1) for x in p[2:] if "=" in x)
    leagues.append((int(p[1]), kv, name))
assert leagues, "no league lines"
lw = csv.writer(open(os.path.join(out, "leagues.csv"), "w", newline="", encoding="utf-8"))
cw = csv.writer(open(os.path.join(out, "clubs.csv"), "w", newline="", encoding="utf-8"))
lw.writerow("reg cid code region country conf tier clubs_world clubs_db promote demote legs name".split())
cw.writerow("cid league order team_id team".split())
miss = 0
for reg, kv, name in sorted(leagues, key=lambda x: (int(x[1].get("country", 0)), int(x[1].get("tier", 0)), x[0])):
    cid = int(kv["cid"]); es = sorted(ents.get(cid, []), key=lambda e: e["slot"])
    lw.writerow([reg, cid, comps[cid]["code"] if cid in comps else "", kv.get("region"), kv.get("country"), kv.get("conf"),
                 kv.get("tier"), kv.get("clubs"), len(es), kv.get("promote"), kv.get("demote"), kv.get("legs"), name])
    for e in es:
        t = teams.get(e["team"]); miss += t is None
        cw.writerow([cid, name, e["slot"], e["team"], t["name"] if t else ""])
print(len(leagues), "leagues,", sum(len(ents.get(int(k["cid"]), [])) for _, k, _ in leagues), "entries,", miss, "without team row")
