import re, sys, os, unicodedata, json, difflib
sys.path.insert(0, r"C:/Users/viarm/test-carpeta/footballlife-next/tools")
import mkleague as M
M.CID_WIDE, M.CID_LIMIT = True, 4096
G = r"D:/SP Football Life 2027 - copia (2)/SiderAddons"
W = open(G + "/modules/fl26world.txt", encoding="utf-8").read()
DB = G + "/livecpk/_FL26Fusion/common/etc/pesdb"

def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    s = re.sub(r"\b(fc|fk|kf|sc|cf|ac|sk|nk|ks|club|cd|fsv|bk|if|ik|afc|al|el|as|us|ca|sv|tsv|vfb|vfl|1|f c|futbol|football|calcio|de|the|of|and|y)\b", " ", s)
    return " ".join(s.split())

cn = {}
for item in re.search(r"^confnames (.*)$", W, re.M).group(1).split("|"):
    i, names = item.split(":", 1)
    for n in names.split("/"):
        cn.setdefault(norm(n), int(i))
ALIAS = {"korea republic": "korea republic", "south korea": "korea republic", "north korea": "korea dpr",
         "iran": "ir iran", "east timor": "timor leste", "ireland": "republic of ireland",
         "northern mariana islands": "islas marianas del norte", "chinese taipei": "china taipei", "brunei": "brunei darussalam",          "kyrgyzstan": "kyrgyz republic", "turkey": "turkiye", "czech republic": "czechia"}
leagues = {}
for m in re.finditer(r"^league (\d+) cid=(\d+) .*?country=(\d+) .*?tier=(\d+) .*?clubs=(\d+) .*?name=(.+?)\r?$", W, re.M):
    reg, cid, ctry, tier, clubs, name = m.groups()
    leagues.setdefault(int(ctry), []).append(dict(reg=int(reg), cid=int(cid), tier=int(tier), clubs=int(clubs), name=name))
names = {}
for l in open(os.environ["TEMP"] + "/teams.tsv", encoding="utf-8"):
    p = l.rstrip("\n").split("\t")
    if len(p) > 1: names[int(p[0])] = p[1].strip()
byname = {}
for t, n in names.items(): byname.setdefault(norm(n), []).append(t)
E = M.load(DB, "CompetitionEntry.bin")
ent = {}
for i in range(0, len(E), M.ENT):
    e = E[i:i + M.ENT]
    ent.setdefault(M.ent_cid(e), []).append(int.from_bytes(e[M.E_TEAM:M.E_TEAM + 4], "little"))
team_league = {}
for c, ls in leagues.items():
    for lg in ls:
        for t in ent.get(lg["cid"], []): team_league.setdefault(t, []).append((c, lg["name"]))
GENERIC = re.compile(r"^Club .* \d+$|Club \d+$")

def parse(f):
    comps, cur, country, note = [], None, None, ""
    for l in open(f, encoding="utf-8", errors="replace"):
        l = l.rstrip("\n")
        if l.startswith("#") or l.startswith("http") or l.startswith("<"): continue
        if l.startswith("Note"):
            note = l; continue
        if l.startswith("- "):
            m = re.match(r"- (.*) \((\d+)\w*\)$", l)
            cur = dict(country=country, name=m.group(1) if m else l[2:], tier=int(m.group(2)) if m else 0, clubs=[], note=note)
            note = ""
            comps.append(cur)
        elif not l.strip(): cur = None
        elif cur is None: country = l.strip()
        else: cur["clubs"].append(l.strip())
    return comps

out = {}
for f in sys.argv[1:]:
    rows = []
    for c in parse(f):
        k = norm(c["country"]); cid = cn.get(k) or cn.get(norm(ALIAS.get(k, k)))
        ls = leagues.get(cid, []) if cid else []
        same = [l for l in ls if norm(l["name"]) == norm(c["name"])]
        tier = [l for l in ls if l["tier"] == c["tier"]]
        lg = same[0] if same else None
        found = generic = 0; inctry = 0; missing = []
        lg_teams = ent.get(lg["cid"], []) if lg else []
        if lg:
            generic = sum(1 for t in lg_teams if GENERIC.search(names.get(t, "")))
        for club in c["clubs"]:
            ids = byname.get(norm(club), [])
            if ids:
                found += 1
                if any(cc == cid for t in ids for cc, _ in team_league.get(t, [])): inctry += 1
            else:
                missing.append(club)
        rows.append(dict(country=c["country"], ctry=cid, name=c["name"], tier=c["tier"], n=len(c["clubs"]),
                         league=lg and (lg["reg"], lg["name"], lg["clubs"], generic, len(lg_teams)),
                         same_tier=[(l["reg"], l["name"], l["clubs"]) for l in tier if l is not lg],
                         found=found, inctry=inctry, missing=missing, note=c["note"], clubs=c["clubs"]))
    out[os.path.basename(f)] = rows
json.dump(out, open(os.path.dirname(__file__) + "/cross.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
for f, rows in out.items():
    print("==", f, len(rows))
    nl = [r for r in rows if not r["league"]]
    print("  sin liga con ese nombre:", len(nl), " de ellas con liga del mismo nivel:", sum(1 for r in nl if r["same_tier"]), " pais desconocido:", sum(1 for r in rows if not r["ctry"]))
    ex = [r for r in rows if r["league"]]
    print("  ya existen:", len(ex), " con equipos genericos:", sum(1 for r in ex if r["league"][3]))
    print("  clubes listados:", sum(r["n"] for r in rows), " en Team.bin por nombre:", sum(r["found"] for r in rows), " y en una liga de su pais:", sum(r["inctry"] for r in rows))
    print("  paises desconocidos:", sorted({r["country"] for r in rows if not r["ctry"]}))

TR = {"liga": "league", "ligue": "league", "lliga": "league", "primera": "1", "first": "1", "1st": "1", "one": "1", "i": "1",
      "segunda": "2", "second": "2", "two": "2", "ii": "2", "tercera": "3", "third": "3", "three": "3", "iii": "3",
      "cuarta": "4", "fourth": "4", "iv": "4", "division": "div", "divisi": "div", "nueva gales del sur": "nsw",
      "norte": "north", "sur": "south", "este": "east", "oeste": "west", "campeones": "champions", "premier": "premier",
      "superliga": "super league", "grupo": "group", "zona": "zone", "nacional": "national", "provincial": "provincial"}
STOP = {"de", "del", "la", "el", "los", "las", "the", "of", "football", "futbol", "soccer", "fc"}
def toks(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    s = re.sub(r"[^a-z0-9 ]", " ", s)
    for a, b in TR.items():
        s = re.sub(r"\b%s\b" % a, b, s)
    return {t for t in s.split() if t not in STOP}

lg_names = {}
for c, ls in leagues.items():
    for lg in ls:
        ts = ent.get(lg["cid"], [])
        lg["teams"] = {norm(names.get(t, "")) for t in ts}
        lg["generic"] = sum(1 for t in ts if GENERIC.search(names.get(t, "")))
        lg["n"] = len(ts)
res = {}
for f in sys.argv[1:]:
    rows = []
    for c in parse(f):
        k = norm(c["country"]); cid = cn.get(k) or cn.get(norm(ALIAS.get(k, k)))
        clubs = [norm(x) for x in c["clubs"]]
        def fuzzy(lg):
            hits = 0
            for x in clubs:
                if x in lg["teams"] or any(difflib.SequenceMatcher(None, x, y).ratio() >= 0.75 or (len(x) > 4 and (x in y or y in x))
                                           for y in lg["teams"] if y):
                    hits += 1
            return hits
        byname_lg, byclub = None, None
        for lg in leagues.get(cid, []):
            a, b = toks(c["name"]), toks(lg["name"])
            sim = len(a & b) / max(1, len(a | b)) + (0.15 if lg["tier"] == c["tier"] else 0)
            if norm(lg["name"]) == norm(c["name"]): sim = 2
            if sim >= 0.7 and (byname_lg is None or sim > byname_lg[0]): byname_lg = (sim, lg)
        status, lg, ov = "FALTA", None, 0
        if byname_lg:
            lg = byname_lg[1]
        else:
            for cand in leagues.get(cid, []):
                if cand["generic"] >= cand["n"] / 2 or cand["tier"] != c["tier"]: continue
                o = fuzzy(cand)
                if o >= max(3, len(clubs) * 0.4) and (byclub is None or o > byclub[0]): byclub = (o, cand)
            if byclub: lg = byclub[1]
        if lg:
            ov = fuzzy(lg)
            if lg["generic"] >= lg["n"] / 2: status = "GENERICA"
            elif ov >= len(clubs) * 0.5: status = "REAL"
            else: status = "DISTINTOS"
        known = sum(1 for x in clubs if byname.get(x))
        rows.append(dict(country=c["country"], name=c["name"], tier=c["tier"], n=len(clubs), status=status,
                         ov=ov, clubs=c["clubs"], world=lg and dict(reg=lg["reg"], name=lg["name"], tier=lg["tier"], n=lg["n"], generic=lg["generic"]),
                         known=known, note=c["note"]))
    res[os.path.basename(f)] = rows
json.dump(res, open(os.path.dirname(os.path.abspath(__file__)) + "/cross2.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
for f, rows in res.items():
    print("==", f, len(rows), Counter(r["status"] for r in rows))
