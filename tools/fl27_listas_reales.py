"""The UEFA and AFC lists of requested leagues, with their real clubs, against the FL27 world.

    python tools/fl27_listas_reales.py --root <livecpk world> --newlife <NewLife> LIST... --report out.md
    python tools/fl27_listas_reales.py ... --specs <folder>

A list is `# conf`, then a country line, then `- Name (3rd)` and one club a line, a blank line between
competitions (Downloads/AFC.txt, Downloads/UEFA teams.txt). Each competition is looked for among the
leagues of its country: by its name (Spanish or English), else by its clubs at the same level. Its state:

    FALTA      no such league: --specs writes one spec a country for
               `fl27_ligas_newlife.py --custom` (NewLife's club with its players when NewLife has it,
               nl:<id>, else the name with invented players)
    GENERICA   the league is there with "Club <country> NN" teams
    DISTINTOS  the league is there with real clubs, half or more of the list missing from it
    REAL       the league is there with half or more of the list

--plan writes the GENERICA and DISTINTOS/REAL work for fl27_listas_fusion.py: per league, the generic
teams to rename and the listed clubs the league lacks (not in any league of the world).
"""

import argparse
import collections
import csv
import difflib
import io
import json
import re
import sys
import unicodedata
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mkleague as M
import pesdb
import fl27_ligas_genericas as G

M.CID_WIDE, M.CID_LIMIT = True, 4096
T_ID, T_EN, NAME_LEN, T_REC = 0x08, 0x170, 70, 1532
GENERIC = re.compile(r"^Club .* \d+$")
ALIAS = {"south korea": "korea republic", "iran": "ir iran", "brunei": "brunei darussalam",
         "east timor": "timor leste", "ireland": "republic of ireland", "chinese taipei": "china taipei",
         "northern mariana islands": "islas marianas del norte", "turkey": "turkiye", "czech republic": "czechia",
         "kyrgyzstan": "kyrgyz republic", "china": "china pr"}
TR = {"liga": "league", "ligue": "league", "lliga": "league", "primera": "1", "first": "1", "1st": "1", "one": "1",
      "i": "1", "segunda": "2", "second": "2", "two": "2", "ii": "2", "tercera": "3", "third": "3", "three": "3",
      "iii": "3", "cuarta": "4", "fourth": "4", "iv": "4", "division": "div", "nueva gales del sur": "nsw",
      "norte": "north", "sur": "south", "este": "east", "oeste": "west", "campeones": "champions",
      "superliga": "super league", "grupo": "group", "zona": "zone", "nacional": "national", "serie": "group",
      "series": "group", "estatal": "state"}
STOP = {"de", "del", "la", "el", "los", "las", "the", "of", "football", "futbol", "soccer", "fc"}
CLUB_WORDS = re.compile(r"\b(fc|fk|kf|sc|cf|ac|sk|nk|ks|club|cd|bk|if|ik|afc|as|us|sv|fsv|tsv|football|futbol|"
                        r"calcio|de|the|of|and|y)\b")


def plain(s):
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()


def club_key(s):
    s = re.sub(r"[^a-z0-9 ]", " ", plain(s))
    return " ".join(CLUB_WORDS.sub(" ", s).split())


def name_key(s):
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", plain(s)).split())


def toks(s):
    s = name_key(s)
    for a, b in TR.items():
        s = re.sub(r"\b%s\b" % a, b, s)
    return {t for t in s.split() if t not in STOP}


def same_club(a, b):
    return a == b or difflib.SequenceMatcher(None, a, b).ratio() >= 0.75 or (len(a) > 4 and (a in b or b in a))


def parse(path):
    comps, cur, country = [], None, None
    for l in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if l.startswith(("#", "http", "<", "Note")):
            continue
        if l.startswith("- "):
            m = re.match(r"- (.*) \((\d+)\w*\)$", l)
            cur = dict(country=country, name=m.group(1) if m else l[2:], tier=int(m.group(2)) if m else 0, clubs=[])
            comps.append(cur)
        elif not l.strip():
            cur = None
        elif cur is None:
            country = l.strip()
        else:
            cur["clubs"].append(l.strip())
    return comps


class World:
    def __init__(self, root):
        root = Path(root)
        text = (root / "fl26world.txt").read_text(encoding="utf-8-sig")
        self.lines = text.splitlines()
        self.cn = {}
        cn = next(l for l in self.lines if l.startswith("confnames "))
        for c, v in re.findall(r"(\d+):([^|]+)", cn.split(" ", 1)[1]):
            for n in v.split("/"):
                self.cn.setdefault(name_key(n), int(c))
        self.spanish = {}
        for c, v in re.findall(r"(\d+):([^|]+)", cn.split(" ", 1)[1]):
            self.spanish.setdefault(int(c), v.split("/")[0])
        db = root / "common/etc/pesdb"
        team = M.load(str(db), "Team.bin")
        self.names = {}
        for o in range(0, len(team), T_REC):
            self.names[int.from_bytes(team[o + T_ID:o + T_ID + 4], "little")] = pesdb.cstr(bytes(team[o + T_EN:o + T_EN + NAME_LEN]))
        ents = M.load(str(db), "CompetitionEntry.bin")
        self.entries = collections.defaultdict(list)
        for o in range(0, len(ents), M.ENT):
            row = pesdb.entry_rows(bytes(ents[o:o + M.ENT]))[0]
            self.entries[row["comp"]].append(row["team"])
        self.leagues = collections.defaultdict(list)
        self.in_league = {}
        for l in self.lines:
            if not l.startswith("league "):
                continue
            d = dict(re.findall(r"(\w+)=(\S+)", l.split(" name=", 1)[0]))
            if int(d.get("clubs", 0)) <= 1:
                continue
            cid = int(d["cid"])
            ts = self.entries.get(cid, [])
            lg = dict(reg=int(l.split()[1]), cid=cid, tier=int(d.get("tier", 0)), name=l.split(" name=", 1)[1],
                      teams=ts, keys=[club_key(self.names.get(t, "")) for t in ts],
                      generic=[t for t in ts if GENERIC.match(self.names.get(t, ""))])
            self.leagues[int(d["country"])].append(lg)
            for t in ts:
                self.in_league.setdefault(club_key(self.names.get(t, "")), (t, lg["name"]))

    def country(self, name):
        k = name_key(name)
        return self.cn.get(k) or self.cn.get(ALIAS.get(k, k))


MANUAL = {("Faroe Islands", "1. deild"): "1. division men", ("Faroe Islands", "2. deild"): "2. division men",
          ("Latvia", "Latvia 1.liga"): "LVBET Līga"}
GROUP = re.compile(r" grupo \w+")


def classify(world, comp, claimed):
    """(country, state, league, overlap, new name): a list split in groups the world has as one league
    takes that league for its first group, renamed; the other groups are missing"""
    cid = world.country(comp["country"])
    keys = [club_key(c) for c in comp["clubs"]]
    title = title_of(world, comp, cid, set())
    held = [(sum(1 for k in keys if any(same_club(k, y) for y in lg["keys"] if y)), lg)
            for lg in world.leagues.get(cid, []) if len(lg["generic"]) < len(lg["teams"]) / 2
            and lg["cid"] not in claimed and abs(lg["tier"] - comp["tier"]) <= 1]
    held = [h for h in held if h[0] >= max(3, len(keys) * 0.5)]
    if held:
        ov, lg = max(held, key=lambda h: h[0])
        claimed.add(lg["cid"])
        return cid, "REAL", lg, ov, None
    by_title = None
    for lg in world.leagues.get(cid, []):
        if lg["name"] in (title, MANUAL.get((comp["country"], comp["name"]))):
            by_title = (lg, None)
    if by_title is None and GROUP.search(title):
        base = GROUP.sub("", title)
        for lg in world.leagues.get(cid, []):
            if lg["name"] == base and lg["tier"] == comp["tier"] and lg["cid"] not in claimed:
                by_title = (lg, title)
    if by_title:
        lg, rename = by_title
        claimed.add(lg["cid"])
        ov = sum(1 for k in keys if any(same_club(k, y) for y in lg["keys"] if y))
        if len(lg["generic"]) >= len(lg["teams"]) / 2:
            return cid, "GENERICA", lg, ov, rename
        return cid, ("REAL" if ov >= len(keys) * 0.5 else "DISTINTOS"), lg, ov, rename

    def overlap(lg):
        return sum(1 for k in keys if any(same_club(k, y) for y in lg["keys"] if y))

    best = None
    for lg in world.leagues.get(cid, []):
        a, b = toks(comp["name"]), toks(lg["name"])
        sim = len(a & b) / max(1, len(a | b)) + (0.15 if lg["tier"] == comp["tier"] else 0)
        if name_key(lg["name"]) == name_key(comp["name"]):
            sim = 2
        if sim >= 0.7 and (best is None or sim > best[0]):
            best = (sim, lg)
    lg = best[1] if best else None
    if lg is None:
        cands = [(overlap(x), x) for x in world.leagues.get(cid, [])
                 if x["tier"] == comp["tier"] and len(x["generic"]) < len(x["teams"]) / 2]
        cands = [c for c in cands if c[0] >= max(3, len(keys) * 0.4)]
        if cands:
            lg = max(cands, key=lambda c: c[0])[1]
    if lg is None or lg["cid"] in claimed:
        return cid, "FALTA", None, 0, None
    ov = overlap(lg)
    if ov == 0 and len(lg["generic"]) < len(lg["teams"]) / 2:
        return cid, "FALTA", None, 0, None
    claimed.add(lg["cid"])
    if len(lg["generic"]) >= len(lg["teams"]) / 2:
        return cid, "GENERICA", lg, ov, None
    return cid, ("REAL" if ov >= len(keys) * 0.5 else "DISTINTOS"), lg, ov, None


def newlife_index(folder):
    out = collections.defaultdict(dict)
    for z in sorted(Path(folder).glob("NewLife-*.zip")):
        with zipfile.ZipFile(z) as f:
            if "clubs.csv" not in f.namelist():
                continue
            for r in csv.DictReader(io.TextIOWrapper(f.open("clubs.csv"), "utf-8-sig")):
                out[int(r["country"] or 0)][club_key(r["name"])] = r["newlife_id"]
    return out


def newlife_club(nl, country, key):
    """NewLife's club of that country with this name, or one close to it (0.85)"""
    pool = nl.get(country, {})
    if key in pool:
        return pool[key]
    best = max(((difflib.SequenceMatcher(None, key, k).ratio(), i) for k, i in pool.items()), default=(0, None))
    return best[1] if best[0] >= 0.85 else None


def title_of(world, comp, cid, used):
    name = comp["name"]
    title = G.spanish(G.ADJECTIVE.sub("", name))
    if G.ADJECTIVE.match(name):
        title = "%s de %s" % (title, world.spanish.get(cid, comp["country"]))
    if title in used:
        title = "%s (%s)" % (title, world.spanish.get(cid, comp["country"]))
    return title


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--newlife", required=True)
    ap.add_argument("lists", nargs="+")
    ap.add_argument("--report")
    ap.add_argument("--specs")
    ap.add_argument("--plan")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    world = World(a.root)
    nl = newlife_index(a.newlife)
    used = {l.split(" name=", 1)[1] for l in world.lines if l.startswith("league ")}
    specs = collections.defaultdict(list)
    plan, rows, claimed = [], [], set()
    for path in a.lists:
        for comp in parse(path):
            cid, state, lg, ov, rename = classify(world, comp, claimed)
            rows.append((Path(path).name, comp, cid, state, lg, ov))
            if cid is None:
                print("país sin identificar:", comp["country"], comp["name"])
                continue
            if state == "FALTA":
                title = title_of(world, comp, cid, used)
                used.add(title)
                clubs = []
                for c in comp["clubs"]:
                    k = club_key(c)
                    if k in world.in_league:
                        continue
                    i = newlife_club(nl, cid, k)
                    clubs.append("nl:%s" % i if i else c)
                specs[cid].append(dict(title=title, tier=min(comp["tier"], 5), age=[18, 34], clubs=clubs,
                                       listed=comp["name"]))
            else:
                if state == "REAL":
                    twin = [x for x in world.leagues.get(cid, []) if x["cid"] != lg["cid"] and x["generic"]
                            and len(x["generic"]) >= len(x["teams"]) / 2 and x["name"] == title_of(world, comp, cid, set())]
                    for x in twin:
                        print("duplicada genérica: %s (cid %d) = %s" % (x["name"], x["cid"], lg["name"]))
                missing = []
                for c in comp["clubs"]:
                    k = club_key(c)
                    if any(same_club(k, y) for y in lg["keys"] if y):
                        continue
                    if k in world.in_league:
                        continue
                    missing.append(c)
                plan.append(dict(list=comp["name"], country=cid, state=state, cid=lg["cid"], league=lg["name"],
                                 rename=rename, clubs=comp["clubs"], tier=comp["tier"],
                                 generic=lg["generic"], missing=missing,
                                 newlife={c: newlife_club(nl, cid, club_key(c)) for c in missing}))
    if a.specs and specs:
        out = Path(a.specs)
        out.mkdir(parents=True, exist_ok=True)
        for cid, leagues in specs.items():
            (out / ("%d.json" % cid)).write_text(json.dumps(dict(country=cid, leagues=leagues), ensure_ascii=False,
                                                            indent=1), encoding="utf-8")
        every = [dict(lg, country=cid, invented=True) for cid, leagues in specs.items() for lg in leagues]
        (out / "todas.json").write_text(json.dumps(dict(country=every[0]["country"], leagues=every), ensure_ascii=False,
                                                   indent=1), encoding="utf-8")
        print("%d especificaciones, %d ligas (todas.json las reúne)" % (len(specs), len(every)))
    if a.plan:
        Path(a.plan).write_text(json.dumps(plan, ensure_ascii=False, indent=1), encoding="utf-8")
        print("plan: %d ligas existentes" % len(plan))
    states = collections.Counter(r[3] for r in rows)
    print(dict(states))


if __name__ == "__main__":
    main()
