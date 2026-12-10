"""Select Team of the fused FL27 world laid out like the stable PR's menus.

    python tools/fl27_menu_regroup.py --world <livecpk world> --stable <stable world> [--apply]

What it does to fl26world.txt (the tables are not touched):

  * Selecciones Sub: the four youth leagues of a country (Sub-15/17/20/23) share one slot, named
    after the country (`slotname`), and every such slot hangs from a menu country of its
    confederation: Selecciones Sub > continent > country > its four teams. fl26comptab lists the
    clubs of every league of one country on a shared slot.
  * The leagues the fusion left on slot 123 (no row in Select Team: Brazil's state leagues,
    Argentina's regionals, Peru, Spain's Federación ...) get the slots freed above, in their
    confederation and country, ordered by tier.
  * The two confsub/confsubnames pairs (folder ids 1.. in both) become one pair with distinct ids;
    entries on slot 123 go, and each league that had none is filed by its stable-world folder or
    by a folder of its country whose name it carries.
  * CONIFA, WUFA and No-FIFA continent folders become menu countries of their group (a folder only
    lives inside a country); WUFA is group 13 (fl26confgroups.dll NG 14), Classics stay in 12.
  * Names: all-caps selection names take the stable world's spelling; confnames is rebuilt from
    the stable one where the country is the same; `nationals` lines (senior teams per
    confederation) are the stable ones with the fused world's ids.
  * Every country of a group has a name (fl27_country_names): a territory added with its leagues
    only takes its selection's name or the TERRITORY one, never an empty "+ (1)" row.
"""

import argparse
import collections
import re
import shutil
import struct
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import pesdb
from fl27_country_names import name_countries

NO_SLOT = 123
SLOT_FIRST, SLOT_END = 362, 2048
SERVED_FIXED = {850, 851, 852}
SUB, CLASSICS, WUFA = 10, 12, 13
NFOLD = 1024
MENU_BASE = 480
SUB_CONT = {
    2: "Europa Sub",
    3: "Asia Sub",
    4: "Sudamérica Sub",
    5: "África Sub",
    6: "Norte y Centroamérica Sub",
    7: "Oceanía Sub",
}
SUB_CONT_EN = {
    2: "Europe U",
    3: "Asia U",
    4: "South America U",
    5: "Africa U",
    6: "North and Central America U",
    7: "Oceania U",
}
FIXED_FIRST, FIXED_LAST = 6, 12
CONIFA = 8
# CONIFA selections the world files in no continent folder: their CONIFA zone (conifa_expand.PRESENT_CL
# where it has them, geography otherwise)
CONIFA_CONT = {
    "cataluna": "Europa",
    "pais vasco": "Europa",
    "galicia": "Europa",
    "bretana": "Europa",
    "corcega": "Europa",
    "provenza": "Europa",
    "guernsey": "Europa",
    "abjasia": "Europa",
    "chipre del norte": "Europa",
    "groenlandia": "Europa",
    "somaliland": "África",
    "kabylie": "África",
    "cabilia": "África",
    "aymara": "Sudamérica",
    "turkestan oriental": "Asia",
}
FOLDER_GROUP = {"CONIFA": 8, "NOFIFA": 7, "WUFA": WUFA}
SUB_NAME = re.compile(r"Sub-?\d+|U-?\d\d")
CONT_FOLDER = re.compile(r"^(CONIFA|WUFA|NOFIFA) ")
STOP = {"de", "del", "la", "el", "y", "the", "of"}


ES = {
    "Chinese Taipei": "China Taipéi",
    "South Sudan": "Sudán del Sur",
    "Irish Travellers": "Nómadas Irlandeses",
    "Kashmir": "Cachemira",
    "Khalistan FA": "Jalistán",
    "Palestine Refugees Football Initiative": "Refugiados Palestinos",
    "Punjab": "Panyab",
    "East Turkestan": "Turkestán del Este",
    "Koreans in Japan": "Coreanos en Japón",
    "Lazistan": "Lazistán",
    "Pakistan All Stars": "Pakistán All Stars",
    "Aramean People": "Pueblo Arameo",
    "Lezgian People": "Pueblo Lezguino",
    "Rohingya People": "Pueblo Rohinyá",
    "Kabylia": "Cabilia",
    "Barotseland": "Barotselandia",
    "Alberta Indigenous Sports Council": "Consejo Indígena de Alberta",
    "Guna People": "Pueblo Guna",
    "Argentinian Armenian Community": "Comunidad Armenia de Argentina",
    "Kurdistan": "Kurdistán",
    "Tibet": "Tíbet",
    "Romani": "Romaní",
    "REGIONALES Europa": "Regionales Europa",
    "NOFIFA Europa": "No-FIFA Europa",
    "NOFIFA Oceanía": "No-FIFA Oceanía",
}
ES_PREFIX = (
    ("Classic Clubs ", "Clubes Clásicos "),
    ("Classic Country ", "Selecciones Clásicas "),
    ("Classic Brands ", "Marcas Clásicas "),
)


def spanish(name):
    """the Spanish name the menus show: the ES table, then the Classics' prefixes"""
    name = ES.get(name, name)
    for en, es in ES_PREFIX:
        if name.startswith(en):
            return es + name[len(en) :]
    return name


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", s)


def words(s):
    return set(norm(s).split()) - STOP


def pairs(s):
    return [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", s)]


def is_caps(s):
    letters = [c for c in s if c.isalpha()]
    return len(letters) > 3 and all(c.isupper() for c in letters)


def is_classic(s):
    n = norm(s)
    return "classic" in n or "clasico" in n or "clasica" in n


def title(s):
    small = {"and", "of", "the", "de", "del", "y", "la"}
    out = []
    for k, w in enumerate(s.lower().split(" ")):
        out.append(w if k and w in small else w[:1].upper() + w[1:])
    return " ".join(out)


def parse(path):
    lines = path.read_text(encoding="utf-8-sig").splitlines()
    leagues = []
    for i, l in enumerate(lines):
        if l.startswith("league ") and " name=" in l:
            head, name = l.split(" name=", 1)
            d = {k: int(v) for k, v in re.findall(r"\b(\w+)=(-?\d+)", head)}
            d.update(id=int(l.split()[1]), name=name, i=i)
            leagues.append(d)
    return lines, leagues


def subs(lines):
    out = []
    cs = [l for l in lines if l.startswith("confsub ")]
    cn = [l for l in lines if l.startswith("confsubnames ")]
    for a, b in zip(cs, cn):
        names = {}
        for part in b.split(" ", 1)[1].split("|"):
            m = re.match(r"(\d+):(\d+):(\d+):(.*)", part)
            if m:
                names[int(m[1])] = [int(m[2]), int(m[3]), m[4].strip()]
        out.append((pairs(a.split("slots=", 1)[1]), names))
    return out


def team_table(db):
    raw = pesdb.wesys_unpack((db / "Team.bin").read_bytes())
    out = {}
    for o in range(0, len(raw), 1532):
        r = raw[o : o + 1532]
        tid = struct.unpack_from("<I", r, 8)[0]
        out[tid] = dict(
            nat=r[0x53],
            fid=(struct.unpack_from("<H", r, 0x46)[0] >> 2) & 0x1FF,
            en=pesdb.cstr(r[0x170 : 0x170 + 70]),
            es=pesdb.cstr(r[0x9E : 0x9E + 70]),
        )
    return out


def senior(t):
    return (
        t["nat"] & 0x80
        and t["es"]
        and "sub-" not in t["en"].lower()
        and "classic" not in t["en"].lower()
    )


def build(world, stable):
    wf = world / "fl26world.txt"
    lines, lg = parse(wf)
    slines, slg = parse(stable / "fl26world.txt")
    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    keys = dict(re.findall(r"(\w+)=(\S+)", lines[ci]))
    grp = dict(pairs(keys["slots"]))
    ctry = dict(pairs(keys.get("countries", "")))
    report = []

    # folders: one universe, distinct ids, no slot-123 entries
    universe, member = {}, {}
    taken = set()
    for k, (pr, names) in enumerate(subs(lines)):
        remap = {}
        for f in sorted(names):
            nf = f
            while nf in taken:
                nf = next(x for x in range(1, NFOLD) if x not in taken)
            remap[f] = nf
            taken.add(nf)
        for f, (par, cid, nm) in names.items():
            universe[remap[f]] = [remap.get(par, 0) if par else 0, cid, nm]
        for s, f in pr:
            if s != NO_SLOT:
                member[s] = remap[f]
    byslot = {}
    for d in lg:
        byslot.setdefault(d["slot"], []).append(d)

    # mandatory: a league the stable world had in groups 6..12 goes to that group -- Oceania the
    # FIFA members of the OFC, No-FIFA the selections of a confederation outside FIFA, CONIFA,
    # Regionales, Clubes No-FIFA the club leagues of those territories (Monaco), Classics
    s_keys = dict(
        re.findall(
            r"(\w+)=(\S+)", next(l for l in slines if l.startswith("confgroups "))
        )
    )
    s_grp = dict(pairs(s_keys["slots"]))
    s_by_ctry, s_by_name = {}, {}
    for d in slg:
        g = s_grp.get(d["slot"])
        if g is not None and FIXED_FIRST <= g <= FIXED_LAST and g != SUB:
            s_by_name.setdefault(norm(d["name"]).replace(" ", ""), g)
            if d.get("clubs") == 1:
                s_by_ctry.setdefault(d["country"], (g, d["name"]))
    forced = {}
    for d in lg:
        if grp.get(d["slot"]) == SUB or SUB_NAME.search(d["name"]):
            continue
        key = norm(d["name"]).replace(" ", "")
        if d.get("clubs") == 1 and d["country"] in s_by_ctry:
            g, d["name"] = s_by_ctry[d["country"]]
        elif key in s_by_name:
            g = s_by_name[key]
        else:
            continue
        forced[d["id"]] = g
        if d["slot"] != NO_SLOT:
            grp[d["slot"]] = g
    report.append(
        "mandatory groups from the stable world: %s"
        % dict(sorted(collections.Counter(forced.values()).items()))
    )

    # WUFA: group 13 (Classics stay in 12)
    wufa_folders = {f for f, v in universe.items() if v[2].startswith("WUFA ")}
    moved = 0
    for d in lg:
        s = d["slot"]
        if d["id"] in forced:
            continue
        if (grp.get(s) == CLASSICS and not is_classic(d["name"])) or member.get(
            s
        ) in wufa_folders:
            if grp.get(s) != WUFA:
                grp[s] = WUFA
                moved += 1
    report.append("WUFA: %d slot(s) to group 13" % moved)

    # menu countries
    used_c = {d["country"] for d in lg if "country" in d} | set(ctry.values())
    cn_i = next(i for i, l in enumerate(lines) if l.startswith("confnames "))
    cnames = collections.OrderedDict(
        (int(c), v.strip())
        for c, v in re.findall(r"(\d+):([^|]+)", lines[cn_i].split(" ", 1)[1])
    )
    used_c |= set(cnames)
    menu_next = [MENU_BASE]

    def menu_country(es, en):
        while menu_next[0] in used_c:
            menu_next[0] += 1
        c = menu_next[0]
        used_c.add(c)
        cnames[c] = "%s/%s" % (es, en)
        return c

    # continent folders -> menu countries of their group
    cont_menu = {}
    for f, (par, cid, nm) in sorted(universe.items()):
        if CONT_FOLDER.match(nm):
            cont_menu[f] = menu_country(spanish(nm), nm)
    conv = 0
    for s, f in list(member.items()):
        if f in cont_menu:
            if grp.get(s) == FOLDER_GROUP[universe[f][2].split()[0]]:
                ctry[s] = cont_menu[f]
                conv += 1
            del member[s]
    for f in cont_menu:
        del universe[f]
    report.append(
        "CONIFA/WUFA/NOFIFA: %d continent folder(s) -> menu countries, %d slot(s)"
        % (len(cont_menu), conv)
    )
    conifa_menu = {
        cnames[c].split("/")[0][len("CONIFA ") :]: c
        for c in cont_menu.values()
        if cnames[c].startswith("CONIFA ")
    }
    menu_ids = set(cont_menu.values())
    placed = 0
    for d in lg:
        if grp.get(d["slot"]) == CONIFA and ctry.get(d["slot"]) not in menu_ids:
            cont = CONIFA_CONT.get(norm(d["name"]).strip())
            if cont in conifa_menu:
                ctry[d["slot"]] = conifa_menu[cont]
                member.pop(d["slot"], None)
                placed += 1
    report.append(
        "CONIFA: %d selection(s) placed in their continent by the CONIFA zone table"
        % placed
    )

    # Selecciones Sub: one slot per country, continent -> country -> its four teams
    cont_id = {2: 307, 3: 310, 4: 308, 5: 309, 6: 314, 7: 315}
    cont_es = {2: "UEFA", 3: "AFC", 4: "CONMEBOL", 5: "CAF", 6: "CONCACAF", 7: "OFC"}
    sub_menu = set(cont_id.values())
    for c, cid in cont_id.items():
        cnames[cid] = "%s/%s" % (cont_es[c], cont_es[c])
    sub_leagues = [
        d for d in lg if grp.get(d["slot"]) == SUB or SUB_NAME.search(d["name"])
    ]
    country_conf = {}
    for d in sub_leagues:
        if d.get("conf") in cont_id:
            country_conf.setdefault(d["country"], d["conf"])
    for d in lg:
        if d["country"] not in country_conf and d.get("conf") in cont_id:
            country_conf[d["country"]] = d["conf"]
    by_country = collections.defaultdict(list)
    for d in sub_leagues:
        by_country[d["country"]].append(d)
    slotname, freed = {}, set()
    for c, ds in by_country.items():
        ds.sort(key=lambda d: d["cid"])
        target = min((d["slot"] for d in ds), key=lambda s: (s in SERVED_FIXED, s))
        conf = country_conf.get(c)
        if conf not in cont_id:
            conf = next((d.get("conf") for d in ds if d.get("conf") in cont_id), None)
        if conf is None:
            raise SystemExit("Sub league without confederation: %s" % ds[0]["name"])
        base = re.sub(r"\s+Sub-?\d+\s*$", "", ds[0]["name"]).strip()
        if is_caps(base):
            base = title(base)
        for d in ds:
            if d["slot"] != target:
                freed.add(d["slot"])
                d["slot"] = target
        grp[target] = SUB
        ctry[target] = cont_id[conf]
        member.pop(target, None)
        slotname[target] = base
    for s in freed:
        grp.pop(s, None)
        ctry.pop(s, None)
        member.pop(s, None)
    report.append(
        "Sub: %d countries, %d slot(s) freed" % (len(by_country), len(freed))
    )

    # slots for the leagues on 123
    used = {d["slot"] for d in lg}
    pool = [
        s
        for s in range(SLOT_FIRST, SLOT_END)
        if s not in used and s not in SERVED_FIXED
    ]
    conf_group = collections.defaultdict(collections.Counter)
    for d in lg:
        if (
            d["slot"] != NO_SLOT
            and d.get("clubs", 0) > 1
            and grp.get(d["slot"]) is not None
            and grp[d["slot"]] <= 5
        ):
            conf_group[d.get("conf")][grp[d["slot"]]] += 1
    conf_group = {c: v.most_common(1)[0][0] for c, v in conf_group.items()}
    report.append("conf -> group: %s" % dict(sorted(conf_group.items())))
    todo = sorted(
        (d for d in lg if d["slot"] == NO_SLOT),
        key=lambda d: (
            forced.get(d["id"], conf_group.get(d.get("conf"), 99)),
            d["country"],
            d.get("tier", 9),
            d["cid"],
        ),
    )
    if len(todo) > len(pool):
        raise SystemExit(
            "not enough slots: %d leagues, %d free" % (len(todo), len(pool))
        )
    for d, s in zip(todo, pool):
        d["slot"] = s
        g = forced.get(d["id"], conf_group.get(d.get("conf")))
        if g is not None:
            grp[s] = g
        ctry[s] = d["country"]
    report.append(
        "slot 123: %d league(s) given slots %d..%d"
        % (len(todo), pool[0], pool[len(todo) - 1])
    )

    # file the newly slotted leagues in folders
    fco = collections.defaultdict(collections.Counter)
    slot_country = {d["slot"]: d["country"] for d in lg}
    for s, f in member.items():
        if s in slot_country:
            fco[f][slot_country[s]] += 1

    def chain(names, f):
        out, seen = [], set()
        while f and f in names and f not in seen:
            seen.add(f)
            out.append(names[f][2])
            f = names[f][0]
        return out

    def fcountry(f):
        return fco[f].most_common(1)[0][0] if fco[f] else None

    s_pr, s_names = subs(slines)[0]
    s_slot = {d["slot"]: d for d in slg}
    s_folder = {}
    for s, f in s_pr:
        d = s_slot.get(s)
        if d and not s_names[f][2].startswith("Sub-"):
            s_folder[(d["country"], d["name"])] = f
    s_fcountry = {}
    for s_, f in s_pr:
        d_ = s_slot.get(s_)
        if d_:
            s_fcountry.setdefault(f, d_["country"])
    by_stable, by_name, created = 0, 0, 0
    for d in todo:
        f_s = s_folder.get((d["country"], d["name"]))
        f_new = None
        if f_s:
            want = chain(s_names, f_s)
            for f in universe:
                if chain(universe, f) == want and fcountry(f) in (None, d["country"]):
                    f_new = f
                    break
            if f_new is None:
                parent = 0
                for k in range(len(want) - 1, -1, -1):
                    hit = next(
                        (
                            f
                            for f in universe
                            if universe[f][0] == parent
                            and universe[f][2] == want[k]
                            and fcountry(f) in (None, d["country"])
                        ),
                        None,
                    )
                    if hit is None:
                        hit = next(x for x in range(1, NFOLD) if x not in universe)
                        universe[hit] = [parent, 0, want[k]]
                        created += 1
                    parent = hit
                f_new = parent
            by_stable += 1
        else:
            nw = words(d["name"])
            best, bs = None, (0, 0)
            for f in universe:
                fc = fcountry(f)
                if fc not in (None, d["country"]):
                    continue
                fw = words(" ".join(chain(universe, f)))
                if fw and fw <= nw and (len(fw), 1 if fc else 0) > bs:
                    best, bs = f, (len(fw), 1 if fc else 0)
            if best is None:
                for f, v in s_names.items():
                    fw = words(" ".join(chain(s_names, f)))
                    if (
                        s_fcountry.get(f) == d["country"]
                        and fw
                        and fw <= nw
                        and (len(fw), 0) > bs
                    ):
                        best, bs = -f, (len(fw), 0)
                if best is not None:
                    want = chain(s_names, -best)
                    parent = 0
                    for k in range(len(want) - 1, -1, -1):
                        hit = next(
                            (
                                g
                                for g in universe
                                if universe[g][0] == parent
                                and universe[g][2] == want[k]
                                and fcountry(g) in (None, d["country"])
                            ),
                            None,
                        )
                        if hit is None:
                            hit = next(x for x in range(1, NFOLD) if x not in universe)
                            universe[hit] = [parent, 0, want[k]]
                            created += 1
                        parent = hit
                    best = parent
            if best is not None:
                f_new = best
                by_name += 1
        if f_new:
            member[d["slot"]] = f_new
            fco[f_new][d["country"]] += 1
    report.append(
        "folders: %d by the stable world, %d by name, %d folder(s) created, %d left at country level"
        % (by_stable, by_name, created, len(todo) - by_stable - by_name)
    )
    live = set(member.values())
    for f in list(live):
        p = universe.get(f, [0])[0]
        while p and p not in live:
            live.add(p)
            p = universe.get(p, [0])[0]
    universe = {f: v for f, v in universe.items() if f in live}

    # names: all-caps selections take the stable spelling
    s_by_country = collections.defaultdict(list)
    for d in slg:
        s_by_country[d["country"]].append(d["name"])
    renamed = 0
    for d in lg:
        if is_caps(d["name"]) and grp.get(d["slot"], -1) >= 6:
            alt = [
                n
                for n in s_by_country.get(d["country"], [])
                if norm(n) == norm(d["name"])
            ]
            d["name"] = alt[0] if alt else title(d["name"])
            renamed += 1
    report.append("names: %d all-caps selection name(s) respelled" % renamed)

    # confnames from the stable world where the country is the same
    sci = next(l for l in slines if l.startswith("confnames "))
    s_cn = {
        int(c): v.strip() for c, v in re.findall(r"(\d+):([^|]+)", sci.split(" ", 1)[1])
    }
    fixed = 0
    for c, v in list(cnames.items()):
        if c not in s_cn or c in sub_menu:
            continue
        en = v.split("/")[-1]
        s_en = s_cn[c].split("/")[-1]
        if norm(en) == norm(s_en) or " Sub-" in v or "/" not in v:
            if cnames[c] != s_cn[c]:
                cnames[c] = s_cn[c]
                fixed += 1
    for c, v in list(cnames.items()):
        if c in sub_menu:
            continue
        if is_caps(v.split("/")[0]):
            cnames[c] = "/".join(title(x) for x in v.split("/"))
            fixed += 1
    report.append(
        "confnames: %d name(s) fixed, %d menu countries added"
        % (fixed, len(cont_menu) + len(sub_menu))
    )

    # nationals: stable lines, fused ids
    teams_s = team_table(stable / "common/etc/pesdb")
    teams_f = team_table(world / "common/etc/pesdb")
    fid_senior = {}
    for tid, t in sorted(teams_f.items()):
        if senior(t):
            fid_senior.setdefault(t["fid"], tid)
    nat_lines = []
    for l in slines:
        m = re.match(r"nationals slot=(\d+) teams=([\d,]+) name=(.*)$", l)
        if not m:
            continue
        ids, swapped, lost = [], 0, 0
        for x in m[2].split(","):
            t = int(x)
            if t in teams_f:
                ids.append(t)
            elif t in teams_s and teams_s[t]["fid"] in fid_senior:
                ids.append(fid_senior[teams_s[t]["fid"]])
                swapped += 1
            else:
                lost += 1
        nat_lines.append(
            "nationals slot=%s teams=%s name=%s" % (m[1], ",".join(map(str, ids)), m[3])
        )
        report.append(
            "nationals %s: %d teams (%d by country, %d not found)"
            % (m[3], len(ids), swapped, lost)
        )

    # everything the menus show in Spanish
    es_n = 0
    for d in lg:
        nm = spanish(d["name"])
        if nm != d["name"]:
            d["name"] = nm
            es_n += 1
    for c, v in list(cnames.items()):
        parts = v.split("/")
        es = spanish(parts[0])
        cnames[c] = "/".join([es] + (parts[1:] or [parts[0]]))
    for f, v in universe.items():
        v[2] = spanish(v[2])
    slotname.update({k: spanish(v) for k, v in slotname.items()})
    report.append("Spanish: %d league name(s) translated" % es_n)

    # a FIFA member's senior team is in its continent's nationals list: its one-team row leaves
    # No-FIFA / CONIFA / Regionales / Oceania / WUFA (China Taipéi -> Asia, Sudán del Sur -> África)
    in_nationals = {
        int(x) for l in nat_lines for x in l.split("teams=")[1].split()[0].split(",")
    }
    first_team = {}
    for row in pesdb.entry_rows(
        pesdb.wesys_unpack(
            (world / "common/etc/pesdb/CompetitionEntry.bin").read_bytes()
        )
    ):
        if row["team"] != 0xFFFFFFFF:
            first_team.setdefault(row["comp"], row["team"])
    fifa_rows = set()
    shared = collections.Counter(d["slot"] for d in lg)
    for d in lg:
        g = grp.get(d["slot"])
        if (
            d.get("clubs") == 1
            and (g in (6, 7, 8, 9, WUFA) or d["slot"] == NO_SLOT)
            and first_team.get(d["cid"]) in in_nationals
            and (d["slot"] == NO_SLOT or shared[d["slot"]] == 1)
        ):
            grp.pop(d["slot"], None)
            ctry.pop(d["slot"], None)
            member.pop(d["slot"], None)
            d["slot"] = NO_SLOT
            fifa_rows.add(d["id"])
            report.append(
                "FIFA member %s: its row leaves group %d (in its continent's nationals)"
                % (d["name"], g)
            )

    # check: mandatory groups held, selections and clubs where they belong
    bad = []
    for d in lg:
        g = grp.get(d["slot"])
        if d["id"] in forced and g != forced[d["id"]] and d["id"] not in fifa_rows:
            bad.append("%s: group %s, must be %s" % (d["name"], g, forced[d["id"]]))
        if g in (6, 7, 8, 9, SUB, WUFA) and d.get("clubs", 1) > 1:
            bad.append("%s: club league in selection group %d" % (d["name"], g))
        if g == CONIFA and not cnames.get(ctry.get(d["slot"]), "").startswith(
            "CONIFA "
        ):
            bad.append("%s: CONIFA selection without a continent" % d["name"])
        if d["slot"] == NO_SLOT and d["id"] not in fifa_rows:
            bad.append("%s: no slot" % d["name"])
    if bad:
        raise SystemExit("mandatory layout broken:\n  " + "\n  ".join(bad[:40]))
    count = collections.Counter(grp.get(d["slot"]) for d in lg)
    report.append(
        "leagues per group: %s"
        % dict(sorted(count.items(), key=lambda kv: (kv[0] is None, kv[0] or 0)))
    )

    # write
    for d in lg:
        l = lines[d["i"]]
        head, _ = l.split(" name=", 1)
        head = re.sub(r"\bslot=\d+", "slot=%d" % d["slot"], head)
        lines[d["i"]] = head + " name=" + d["name"]
    keys["slots"] = ",".join("%d:%d" % kv for kv in sorted(grp.items()))
    keys["countries"] = ",".join("%d:%d" % kv for kv in sorted(ctry.items()))
    order = ["slots", "regions", "countries"] + [
        k for k in keys if k not in ("slots", "regions", "countries")
    ]
    lines[ci] = "confgroups " + " ".join(
        "%s=%s" % (k, keys[k]) for k in order if k in keys
    )
    lines[cn_i] = "confnames " + "|".join("%d:%s" % kv for kv in cnames.items())
    ki = next((i for i, l in enumerate(lines) if l.startswith("kickorder ")), None)
    if ki is not None:
        kept = [(s, v) for s, v in pairs(lines[ki].split(" ", 1)[1]) if s not in freed]
        lines[ki] = "kickorder " + ",".join("%d:%d" % kv for kv in kept)
    drop = ("confsub ", "confsubnames ", "nationals ", "slotname ")
    first = next(i for i, l in enumerate(lines) if l.startswith("confsub "))
    lines = [l for i, l in enumerate(lines) if not l.startswith(drop)]
    first = min(first, len(lines))
    block = [
        "confsub slots=" + ",".join("%d:%d" % kv for kv in sorted(member.items())),
        "confsubnames "
        + "|".join(
            "%d:%d:%d:%s" % (f, v[0], v[1], v[2]) for f, v in sorted(universe.items())
        ),
    ]
    lines[first:first] = block + nat_lines
    lines += ["slotname %d %s" % kv for kv in sorted(slotname.items())]
    lines, named, unnamed = name_countries(lines)
    report += named
    if unnamed:
        raise SystemExit(
            "countries of Select Team without a name:\n  "
            + "\n  ".join("%d %s" % u for u in unnamed)
        )
    return lines, report


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--stable", required=True)
    ap.add_argument("--apply", action="store_true")
    args = ap.parse_args()
    world, stable = Path(args.world), Path(args.stable)
    lines, report = build(world, stable)
    for r in report:
        print(r)
    if not args.apply:
        print("dry run: no file written")
        return
    wf = world / "fl26world.txt"
    bak = Path(r"D:\FL27-backups") / ("menu-regroup-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    shutil.copy2(wf, bak / "fl26world.txt")
    text = wf.read_text(encoding="utf-8-sig")
    nl = "\r\n" if "\r\n" in text else "\n"
    wf.write_text(nl.join(lines) + nl, encoding="utf-8")
    mod = world.parent.parent / "modules" / "fl26world.txt"
    if mod.exists():
        shutil.copy2(mod, bak / "modules-fl26world.txt")
        shutil.copy2(wf, mod)
    print("written; backup", bak)


if __name__ == "__main__":
    main()
