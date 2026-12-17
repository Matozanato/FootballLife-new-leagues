"""Clasifica las copas del catalogo en el arbol de carpetas (Nacional/Selecciones/Clubes ->
pais, Global o confederacion -> Mayores/Sub 23/20/17/15 -> copa) y escribe fl26cupfolders.txt.

Sin --apply solo informa. Con --apply escribe el archivo en <modules>.
"""

import argparse
import re
import struct
import unicodedata
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pesdb

T_COUNTRY = 0x46
CONF = {0: "UEFA", 1: "CONMEBOL", 2: "CONCACAF", 3: "AFC", 4: "CAF", 5: "OFC"}
CONF_OTHER = {
    6: "Oceania",
    7: "No-FIFA",
    8: "No-FIFA",
    9: "Regionales",
    10: "Selecciones Sub",
    11: "No-FIFA",
    12: "Classics",
    13: "No-FIFA",
}
NATIONAL = re.compile(
    r"\b(selecci|sele\u00e7|national team|world cup|copa mundial|eurocopa|euro |euro$|"
    r"copa am\u00e9rica|copa america|afcon|africa cup|asian cup|copa asi|gold cup|"
    r"nations league|confederations|olympic|ol\u00edmpic|arab cup|gulf cup|saff|aff cup|"
    r"eaff|waff|eliminatoria|qualif)",
    re.I,
)
WORLD = re.compile(
    r"\b(mundial|world cup|world club|club world|intercontinental|mundialito|fifa world)",
    re.I,
)
SUPER = re.compile(
    r"\b(super\s?copa|super\s?cup|supercup|super liga|superliga|super league|super lig|"
    r"charity shield|community shield|troph\u00e9e des champions|recopa)",
    re.I,
)
SUPERLIGA = re.compile(r"\b(super\s?liga|superliga|super league|super lig)\b", re.I)


def age_of(name):
    n = re.sub(r"\bu-", "u", name.lower())
    if re.search(r"\bu\s?15\b|sub-?15|sub 15", n):
        return 15
    if re.search(r"\bu\s?17\b|sub-?17|sub 17", n):
        return 17
    if re.search(
        r"\bu\s?19\b|sub-?19|sub 19|\bu\s?20\b|sub-?20|sub 20|juvenil|primavera|youth",
        n,
    ):
        return 20
    if re.search(r"\bu\s?21\b|sub-?21|sub 21|\bu\s?23\b|sub-?23|sub 23", n):
        return 23
    return 0


def kind_of(name):
    if SUPERLIGA.search(name):
        return "Superliga"
    if SUPER.search(name):
        return "Supercopa"
    return "Copa"


def norm(s):
    s = unicodedata.normalize("NFD", s)
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return re.sub(r"[^a-z0-9]+", " ", s.lower()).strip()


def route_cup(cid, name, root, sub):
    # Bloques de fases domésticas del catálogo FL27 sin filtro de liga.
    for lo, hi, country in (
        (1907, 1926, "Uruguay"), (1928, 1935, "Paraguay"),
        (1937, 1948, "Venezuela"), (1949, 1957, "Bolivia"),
        (1958, 1959, "Perú"), (1960, 1970, "Colombia"),
        (1971, 2016, "Perú"), (2017, 2023, "Ecuador"),
        (2025, 2025, "Argentina"), (2024, 2033, "Chile"),
        (2034, 2080, "Argentina"), (1184, 1184, "Colombia"),
        (4091, 4091, "Brasil"),
    ):
        if lo <= cid <= hi:
            return "Nacional", country
    if cid in (1, 6, 7, 48, 53, 54, 3161, 2082):
        return "Clubes", "Global"
    if cid in (3058, 3094, 3095, 3096, 4092):
        return "Clubes", "CONCACAF"
    if cid in (3057, 3113, 4073, 3163):
        return "Selecciones", "Global"
    if re.search(r"CONIFA|WUFA", name, re.I):
        return "Selecciones", "No-FIFA"
    if cid in (3066, 3067, 3068):
        return "Selecciones", "AFC"
    if cid in (3111, 3112):
        return "Selecciones", "OFC"
    if cid == 3086:
        return "Selecciones", "CAF"
    if re.search(r"preolímpico|sudamericano|copa africana|campeonato sub", name, re.I):
        for token, conf in (("ocean", "OFC"), ("sudamericano", "CONMEBOL"),
                            ("africana", "CAF"), ("concacaf", "CONCACAF")):
            if token in name.lower():
                return "Selecciones", conf
    for conf in CONF.values():
        if re.match(conf + r"\b", name, re.I):
            return root, conf
    return root, sub


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("game", type=Path)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    mods = a.game / "SiderAddons/modules"
    db = a.game / "SiderAddons/livecpk/_FL26Fusion/common/etc/pesdb"
    def rows(name):
        raw = pesdb.wesys_unpack((db / (name + ".bin")).read_bytes())
        return [
            raw[i : i + pesdb.REC[name]] for i in range(0, len(raw), pesdb.REC[name])
        ]

    teams = {
        int.from_bytes(r[8:12], "little"): (
            int.from_bytes(r[T_COUNTRY : T_COUNTRY + 2], "little") >> 2
        )
        & 0x1FF
        for r in rows("Team")
    }
    cnames = {}  # the world's own country ids -> names (its confnames line)
    entries = {}
    import mkleague as M

    M.CID_WIDE = True
    for r in rows("CompetitionEntry"):
        cid = M.ent_cid(r)
        entries.setdefault(cid, []).append(int.from_bytes(r[0:4], "little"))
    slot_country, slot_conf, league_country = {}, {}, {}
    for line in (
        (mods / "fl26world.txt")
        .read_text(encoding="utf8", errors="replace")
        .splitlines()
    ):
        if not line.startswith("league "):
            continue
        m = re.search(r"country=(\d+)", line)
        s = re.search(r"slot=(\d+)", line)
        c = re.search(r"conf=(\d+)", line)
        lc = re.search(r"cid=(\d+)", line)
        if s and m:
            slot_country[int(s.group(1))] = int(m.group(1))
            slot_conf[int(s.group(1))] = int(c.group(1)) if c else -1
        if lc and m:
            league_country[int(lc.group(1))] = int(m.group(1))
    team_country = {}
    for lcid, c in league_country.items():
        for t in entries.get(lcid, []):
            team_country[t] = c
    conf_lines = {}
    for line in (
        (mods / "fl26cupconf.txt")
        .read_text(encoding="utf8", errors="replace")
        .splitlines()
    ):
        p = line.split()
        if len(p) > 2 and p[0].isdigit():
            conf_lines[int(p[0])] = (
                int(p[1]),
                [int(x) for x in p[2].split(",") if x.isdigit()],
            )
    for line in (
        (mods / "fl26world.txt")
        .read_text(encoding="utf8", errors="replace")
        .splitlines()
    ):
        if line.startswith("confnames "):
            for item in line.split(" ", 1)[1].split("|"):
                cid, _, nm = item.partition(":")
                if cid.isdigit() and nm:
                    cnames[int(cid)] = nm.split("/")[0].strip()
    nat_regs = set()
    for line in (
        (mods / "fl26cupnations.txt")
        .read_text(encoding="utf8", errors="replace")
        .splitlines()
    ):
        if line.startswith("nations "):
            nat_regs.add(int(line.split()[1]))
    master = {}
    for line in (
        (mods / "fl26cupmode.txt")
        .read_text(encoding="utf8", errors="replace")
        .splitlines()
    ):
        p = line.split()
        if p[:1] == ["cup"] and len(p) > 6:
            try:
                master[int(p[6])] = int(p[1])
            except ValueError:
                pass
    catalog = []
    for line in (
        (mods / "fl26cups.txt")
        .read_text(encoding="utf8", errors="replace")
        .splitlines()
    ):
        if line.startswith("cup "):
            p = line.split()
            catalog.append((int(p[1]), int(p[2]), line.split("name=")[-1]))
    out, stats, left = [], {}, []
    for cid, reg, name in catalog:
        root = "Clubes"
        sub = ""
        why = ""
        club = bool(re.search(r"clu|intercontinental", name, re.I))
        nat = bool(NATIONAL.search(name)) or (
            not club
            and (
                (WORLD.search(name))
                or reg in nat_regs
                or str(master.get(cid, "")) in {str(x) for x in nat_regs}
            )
        )
        if nat:
            root = "Selecciones"
            if WORLD.search(name):
                sub = "Global"
            else:
                g = conf_lines.get(cid, (None,))[0]
                if g in CONF:
                    sub = CONF[g]
                elif g in CONF_OTHER:
                    sub = CONF_OTHER[g]
                else:
                    low = name.lower()
                    sub = (
                        "UEFA"
                        if re.search(r"euro|uefa|europe", low)
                        else "CONMEBOL"
                        if re.search(r"copa am|conmebol|sudamer", low)
                        else "CONCACAF"
                        if re.search(r"concacaf|gold cup|caribbean|unca|cfu", low)
                        else "AFC"
                        if re.search(r"asi|afc|asean|gulf|arab", low)
                        else "CAF"
                        if re.search(r"africa|caf|\bcaf\b", low)
                        else "OFC"
                        if re.search(r"oceania|ofc", low)
                        else ""
                    )
                    why = "conf del nombre"
        else:
            g, slots = conf_lines.get(cid, (None, []))
            byslot = {}
            for s in slots:
                c = slot_country.get(s)
                if c:
                    byslot[c] = byslot.get(c, 0) + 1
            vc = {}
            for t in entries.get(cid, []):
                c = team_country.get(t) or teams.get(t)
                if c:
                    vc[c] = vc.get(c, 0) + 1
            counts = vc or byslot
            top = max(counts, key=counts.get) if counts else 0
            total = sum(counts.values()) or 1
            share = counts.get(top, 0) / total
            if WORLD.search(name):
                root = "Clubes"
                sub = "Global"
            elif share >= 0.8 and top:
                root = "Nacional"
                sub = cnames.get(top, "Pais %d" % top)
            elif g in CONF:
                sub = CONF[g]
            elif g in CONF_OTHER:
                sub = CONF_OTHER[g]
            else:
                low = name.lower()
                sub = (
                    "UEFA"
                    if re.search(
                        r"uefa|europ|champions league|europa league|conference", low
                    )
                    else "CONMEBOL"
                    if re.search(r"libertadores|sudamericana|conmebol", low)
                    else "CONCACAF"
                    if re.search(r"concacaf|caribbean|central american|cfu", low)
                    else "AFC"
                    if re.search(r"afc|asia|asean|shopee", low)
                    else "CAF"
                    if re.search(r"\bcaf\b|africa", low)
                    else "OFC"
                    if re.search(r"ofc|oceania", low)
                    else ""
                )
                why = "conf del nombre"
        if (
            not sub
            and root == "Clubes"
            and re.search(
                r"copa (do |da |de )?(mineiro|parana|santa catarina|rio grande do sul|pernambuco|paulista|nordeste|"
                r"verde|do brasil|betano|riograndense|goias|baiano|cearense|gaucho|matogrossense|"
                r"paraense|potiguar|alagoano|sergipano|maranhense|paraibano|amazonense|acreano|"
                r"capixaba|piaui|roraimense|amapaense|tocantinense|brasiliense|mineira|"
                r"carioca|fluminense|paulistao|pernambucano|rio|amazonas|rondonia|fares lopes|"
                r"recopa|alagoinhas|sergipe|bahia|acre|amapa|goias|roraima)",
                norm(name),
                re.I,
            )
        ):
            root, sub = "Nacional", "Brasil"
        if not sub and re.search(r"eliminatoria|qualif", norm(name)):
            sub = "Global"
        if not sub:
            sub = "Otros"
            left.append((cid, name, root))
        low = norm(name)
        if sub.startswith("pais"):
            sub = cnames.get(int(sub.split()[1]), sub)
        root, sub = route_cup(cid, name, root, sub)
        age = 23 if cid == 3057 else 20 if cid in (4073, 3163) else age_of(name)
        agename = {
            0: "Mayores",
            15: "Sub 15",
            17: "Sub 17",
            20: "Sub 20",
            23: "Sub 23",
        }[age]
        stats[(root, sub)] = stats.get((root, sub), 0) + 1
        out.append(
            "folder %s|%s|%s|%s|%d|%d|%s"
            % (root, sub, agename, kind_of(name), cid, reg, name)
        )
    roots = {}
    ages = {}
    kinds = {}
    for line in out:
        p = line.split("|")
        roots[p[0].split()[1]] = roots.get(p[0].split()[1], 0) + 1
        ages[p[2]] = ages.get(p[2], 0) + 1
        kinds[p[3]] = kinds.get(p[3], 0) + 1
    fix = {
        "Brasile": "Brasil",
        "Cina Taipei": "China Taipéi",
        "TWO Sicilies": "Dos Sicilias",
    }
    out = [
        re.sub(
            r"\|(%s)\|" % "|".join(map(re.escape, fix)),
            lambda m: "|" + fix[m.group(1)] + "|",
            x,
        )
        for x in out
    ]
    if left or not catalog or len({c for c, _, _ in catalog}) != len(catalog):
        raise ValueError(f"Catálogo vacío, repetido o incompleto: {left}")
    print("copas %d" % len(out))
    print("raices:", roots)
    print("edades:", ages)
    print("tipos:", kinds)
    print("sin subcarpeta:", len(left), left[:8])
    bysub = {}
    for (r, s), n in stats.items():
        bysub.setdefault(r, []).append((n, s))
    for r in ("Nacional", "Selecciones", "Clubes"):
        top = sorted(bysub.get(r, []), reverse=True)[:12]
        print(r, "->", ", ".join("%s %d" % (s, n) for n, s in top))
    if a.apply:
        (mods / "fl26cupfolders.txt").write_text("\n".join(out) + "\n", encoding="utf8")
        print("escrito", mods / "fl26cupfolders.txt")


if __name__ == "__main__":
    main()
