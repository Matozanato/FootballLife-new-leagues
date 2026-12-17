"""rgsim_prep.py <leaguebuilder-plan.json> <out.txt> [recipe.json: the countries' names] -- the input of test_rgworld.exe (prueba 5, 09/12/2026): every league of
the plan with its clubs, one line each:
    L <regulation id> <region> <clubs> <team ids...> | <country> | <name>
The world file (fl26world.txt) gives test_rgworld the rest (the New Year's lines, the cups' ties, the mid-year phases)."""
import json, sys

pl = json.load(open(sys.argv[1], encoding="utf-8"))
cname = {}
if len(sys.argv) > 3:
    cname = {L["name"]: L.get("country") for L in json.load(open(sys.argv[3], encoding="utf-8"))["leagues"]}
out = []
for L in pl["leagues"]:
    teams = [t for t in L.get("teams") or [] if isinstance(t, int)]
    if not isinstance(L.get("rid"), int):
        continue
    cty = str(cname.get(L["name"]) or L.get("country") or "")
    out.append("L %d %d %d %s | %s | %s" % (L["rid"], int(L.get("region") or 0), len(teams), " ".join(str(t) for t in teams),
                                            cty, L["name"]))
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(out) + "\n")
print("%d leagues, %d clubs" % (len(out), sum(int(l.split()[3]) for l in out)))
