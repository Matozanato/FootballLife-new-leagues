"""Which of the requested competitions the FL27 world already has, and which it lacks.

    python tools/fl27_match_requested.py --world <livecpk world> [--out report.md]

Inputs: docs/research/data/fl27-competiciones-solicitadas.txt (first list: `country|name|tier`, OFC,
CONCACAF and CONMEBOL kept) and fl27-competiciones-solicitadas-2.txt (second list, `- Name (3rd)` under a
country line, replaces UEFA/AFC/CAF of the first). A competition is PRESENTE when a league of its country
and its level has every distinctive word of its name, PARECIDA when the words or the level differ a little,
FALTA otherwise.
"""

import argparse
import collections
import re
import sys
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_menu_regroup as R

DATA = HERE.parent / "docs" / "research" / "data"
STOP = {"league", "liga", "ligue", "the", "de", "del", "la", "of", "football", "soccer", "futbol", "men", "-",
        "group", "flemish", "belgian", "walloon"}
SYN = {"i": "1", "ii": "2", "iii": "3", "iv": "4", "v": "5", "vi": "6", "vii": "7", "viii": "8", "one": "1",
       "two": "2", "three": "3", "first": "1", "second": "2", "third": "3", "3rd": "3", "poule": "group",
       "groupe": "group", "grupo": "group", "zone": "group", "series": "group", "serie": "group", "region": "group"}
COUNTRY_ID = {"bonaire": 102, "french guiana": 99, "guadeloupe": 97, "martinique": 96, "saint martin": 100,
              "sint maarten": 101, "united states": 135, "us virgin islands": 137, "chinese taipei": 298, "congo dr": 55, "czech republic": 202}
ALIAS = {"south korea": "korea republic", "china": "china pr", "iran": "ir iran", "ireland": "republic of ireland",
         "northern mariana islands": "islas marianas del norte", "ivory coast": "cote d ivoire",
         "cote d ivoire": "cote d ivoire", "congo dr": "congo dr", "czech republic": "czech republic"}


def words(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9 ]", " ", s).split()


def toks(s):
    return {SYN.get(t, t) for t in words(s)} - STOP


def requested():
    out = []
    conf = None
    for line in (DATA / "fl27-competiciones-solicitadas.txt").read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            conf = line[1:].strip()
        elif "|" in line and conf in ("OFC", "CONCACAF", "CONMEBOL"):
            c, n, t = line.split("|")
            out.append((conf, c, n, int(t)))
    country = None
    for line in (DATA / "fl27-competiciones-solicitadas-2.txt").read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line.startswith("#"):
            conf = line[1:].strip()
        elif line.startswith("- "):
            m = re.match(r"- (.*?)\s*\((\d+)\s*(?:st|nd|rd|th)\)$", line)
            out.append((conf, country, m[1], int(m[2])))
        elif line:
            country = line
    seen, uniq = set(), []
    for r in out:
        if (r[1], r[2]) not in seen:
            seen.add((r[1], r[2]))
            uniq.append(r)
    return uniq


def match(world):
    lines, lg = R.parse(world / "fl26world.txt")
    names = {}
    cn = next(l for l in lines if l.startswith("confnames "))
    for c, v in re.findall(r"(\d+):([^|]+)", cn.split(" ", 1)[1]):
        for part in v.split("/"):
            names.setdefault(" ".join(words(part)), int(c))
    by_country = collections.defaultdict(list)
    for d in lg:
        by_country[d["country"]].append(d)
    rows = []
    for conf, country, name, tier in requested():
        key = " ".join(words(country))
        cid = COUNTRY_ID.get(key, names.get(ALIAS.get(key, key), names.get(key)))
        cand = by_country.get(cid, [])
        w = toks(name)
        best, bs = None, -1.0
        for d in cand:
            h = toks(d["name"])
            sc = len(w & h) / max(1, len(w | h)) + (0.5 if d.get("tier") == tier else 0) + (1 if w <= h else 0)
            if sc > bs:
                best, bs = d, sc
        if cid is None:
            st = "FALTA (país no resuelto)"
        elif best is None:
            st = "FALTA"
        elif w <= toks(best["name"]) and best.get("tier") == tier:
            st = "PRESENTE"
        elif bs >= 1.2:
            st = "PARECIDA"
        else:
            st = "FALTA"
        same = [d["name"] for d in cand if d.get("tier") == tier]
        rows.append(dict(same=same, conf=conf, country=country, name=name, tier=tier, cid=cid, n=len(cand), status=st,
                         got=best["name"] if best and st != "FALTA" and not st.startswith("FALTA (") else "",
                         got_tier=best.get("tier") if best and st in ("PRESENTE", "PARECIDA") else "",
                         clubs=best.get("clubs") if best and st in ("PRESENTE", "PARECIDA") else ""))
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", required=True)
    ap.add_argument("--out")
    args = ap.parse_args()
    rows = match(Path(args.world))
    total = collections.Counter(r["status"].split()[0] for r in rows)
    by_conf = collections.defaultdict(collections.Counter)
    for r in rows:
        by_conf[r["conf"]][r["status"].split()[0]] += 1
    out = ["# Competiciones solicitadas frente al mundo FL27", "",
           "Total %d: %d presentes, %d parecidas, %d faltan." % (len(rows), total["PRESENTE"], total["PARECIDA"],
                                                               total["FALTA"]), "",
           "| Confederación | Presentes | Parecidas | Faltan |", "|---|---|---|---|"]
    for conf in ("UEFA", "CONMEBOL", "CONCACAF", "AFC", "CAF", "OFC"):
        c = by_conf[conf]
        out.append("| %s | %d | %d | %d |" % (conf, c["PRESENTE"], c["PARECIDA"], c["FALTA"]))
    for st in ("PRESENTE", "PARECIDA", "FALTA"):
        out += ["", "## " + st.capitalize(), "",
                "| Conf. | País | Competición | Nivel | En el mundo | Nivel | Clubes | Ese nivel ya tiene |",
                "|---|---|---|---|---|---|---|---|"]
        for r in rows:
            if r["status"].split()[0] == st:
                out.append("| %s | %s | %s | %d | %s | %s | %s | %s |" % (
                    r["conf"], r["country"], r["name"], r["tier"], r["got"] or r["status"], r["got_tier"], r["clubs"],
                    ", ".join(r["same"][:4]) + (" ..." if len(r["same"]) > 4 else "")))
    text = "\n".join(out) + "\n"
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
    sys.stdout.buffer.write(("Total %d: %s\n" % (len(rows), dict(total))).encode("utf-8"))
    for conf, c in by_conf.items():
        sys.stdout.buffer.write(("  %s %s\n" % (conf, dict(c))).encode("utf-8"))


if __name__ == "__main__":
    main()
