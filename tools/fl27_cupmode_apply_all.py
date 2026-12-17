"""Generate fl26cupmode.txt / fl26cupconf.txt lines applying the Cup-mode pattern
(docs/research/fl27-modo-copa.md, "Receta") to every cup in the inventory that the
module can clone today. Dry-run by default; --write replaces both txt files in
--modules (back them up first).

Templates by the exe's real group counts (parent table at RVA 0x297d800):
  9/10 Libertadores (8 groups, clubs), 41/42 EURO (6, nations), 34/35 Mundial (12,
  nations), 44/45 Asia (4, nations), 104/43 Copa America (4, nations), 3/4 Champions
  (1 league phase), 46/46 Africa (knockout only).
Group cups whose group count has no template (2,3,5,9 and club 4s), ko=0 cups and
the multi-reg league cup are reported as skipped, not generated.
"""

import argparse, csv, re
from collections import Counter, defaultdict
from pathlib import Path

W2C = {2: 0, 4: 1, 6: 2, 3: 3, 5: 4, 7: 5}
NATIVE_CONF = {
    1: 0,
    4: 0,
    6: 4,
    7: 4,
    15: 0,
    16: 0,
    17: 0,
    18: 0,
    19: 0,
    20: 0,
    24: 1,
    42: 0,
    43: 2,
    44: 3,
    48: 1,
    49: 1,
    53: 1,
    54: 0,
    56: 1,
    73: 0,
    74: 0,
    75: 0,
    76: 0,
    77: 0,
    78: 0,
    79: 1,
    82: 0,
    84: 3,
}
NATIONS_CID = {56}
YOUTH = re.compile(
    r"U1[3-9]|U2[0-3]|Sub[- ]|Juvenil|Youth|Interligas|Estadual|Paraense|Mineiro|Gaúcho|Catarinense|Baiano|Pernambucano|Paraibano",
    re.I,
)


# a knockout cup of ours copied from a shipped knockout cup of the list instead of the Africana (46):
# fl26cupmode gives it that cup's rounds and dates it as that cup from the Cup mode hub (the Carabao Cup,
# cid 4074, from the FA Cup, reg 23)
KO_TEMPLATE = {4074: 23}


def parse_world(lines):
    leagues, by_reg, inv_cup, ccup = {}, {}, {}, {}
    for l in lines:
        m = re.match(
            r"league (\d+) cid=(\d+) region=(\d+) country=(\d+) conf=(\d+) slot=(\d+) tier=(\d+)",
            l,
        )
        if m:
            reg, cid, region, country, conf, slot, tier = map(int, m.groups())
            name = l.split("name=", 1)[-1].strip()
            lg = dict(
                reg=reg,
                cid=cid,
                country=country,
                conf=conf,
                slot=slot,
                tier=tier,
                name=name,
            )
            leagues[reg] = lg
            by_reg.setdefault(reg, lg)
            for key in ("cup=", "scup="):
                mm = re.search(key + r"(\d+)", l)
                if mm:
                    inv_cup.setdefault(int(mm.group(1)), []).append(lg)
            continue
        m = re.match(r"ccup (\d+) ko=(\d+) groups=(\d+) entry=([^ ]*)", l)
        if m:
            master, ko, n, entry = (
                int(m.group(1)),
                int(m.group(2)),
                int(m.group(3)),
                m.group(4),
            )
            regs = []
            for part in entry.split(","):
                if ":" in part:
                    k = part.split(":", 1)[0]
                    if k.isdigit() and int(k):
                        regs.append(int(k))
            ccup[master] = dict(ko=ko, n=n, entry=regs)
    return leagues, inv_cup, ccup


def name_conf(name):
    u = name.upper()
    if any(
        k in u
        for k in (
            "UEFA",
            "EURO",
            "EUROPA",
            "CHAMPIONS LEAGUE",
            "EFL",
            "CARABAO",
            "SCOTTISH",
        )
    ):
        return 0
    if any(k in u for k in ("CONMEBOL", "LIBERTADORES", "SUDAMERICANA", "COPA AM")):
        return 1
    if any(k in u for k in ("CONCACAF", "GOLD CUP", "LEAGUES CUP", "CARIBBEAN", "CFU")):
        return 2
    if any(k in u for k in ("AFC", "ASIAN", "ASIÁTICA", "ASIATICA", "SHOPEE", "ASEAN")):
        return 3
    if any(k in u for k in ("CAF", "AFRICA", "ÁFRICA", "ARAB CUP", "AFRICANA")):
        return 4
    if "OFC" in u or "OCEANIA" in u:
        return 5
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--modules", required=True)
    ap.add_argument(
        "--inventory", default="docs/research/fl27-modo-copa-inventario.csv"
    )
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    mod = Path(a.modules)
    rows = list(csv.DictReader(open(a.inventory, encoding="utf8")))
    wlines = (
        (mod / "fl26world.txt")
        .read_text(encoding="utf8", errors="replace")
        .splitlines()
    )
    leagues, inv_cup, ccup = parse_world(wlines)
    menu_order = []
    for l in (
        (mod / "fl26cups.txt").read_text(encoding="utf8", errors="replace").splitlines()
    ):
        m = re.match(r"cup (\d+) ", l)
        if m:
            menu_order.append(int(m.group(1)))

    def conf_of_cup(row):
        cid = int(row["cid"])
        reg = int(row["reg"])
        if cid in NATIVE_CONF:
            return NATIVE_CONF[cid], "native"
        m = re.match(r"ccup (\d+) ko=(\d+) groups=(\d+)", row["shape"])
        if m and int(m.group(1)) in ccup:
            votes = Counter()
            for r in ccup[int(m.group(1))]["entry"]:
                lg = leagues.get(r)
                if lg and lg["conf"] in W2C:
                    votes[W2C[lg["conf"]]] += 1
            if votes:
                return votes.most_common(1)[0][0], "entry"
        if reg in inv_cup:
            votes = Counter(W2C[lg["conf"]] for lg in inv_cup[reg] if lg["conf"] in W2C)
            if votes:
                return votes.most_common(1)[0][0], "inverse"
        nc = name_conf(row["name"])
        if nc is not None:
            return nc, "name"
        return None, "none"

    confs, countries = {}, {}
    for row in rows:
        cid = int(row["cid"])
        c, _src = conf_of_cup(row)
        if c is not None:
            confs[cid] = c
        m = re.match(r"ccup (\d+) ko=(\d+) groups=(\d+)", row["shape"])
        regs = ccup.get(int(m.group(1)), {}).get("entry", []) if m else []
        pool = [leagues[r] for r in regs if r in leagues] or inv_cup.get(
            int(row["reg"]), []
        )
        pool = [lg for lg in pool if lg["country"]]
        if pool:
            countries[cid] = Counter(lg["country"] for lg in pool).most_common(1)[0][0]
    # menu-order neighbour vote for the rest
    pos = {cid: i for i, cid in enumerate(menu_order)}
    for row in rows:
        cid = int(row["cid"])
        if cid in confs or cid not in pos:
            continue
        votes = Counter()
        for j in range(max(0, pos[cid] - 4), min(len(menu_order), pos[cid] + 5)):
            if menu_order[j] in confs and menu_order[j] != cid:
                votes[confs[menu_order[j]]] += 1
        if votes:
            confs[cid] = votes.most_common(1)[0][0]

    def tier1_mains(conf):
        by_country = {}
        for lg in leagues.values():
            if lg["tier"] != 1 or W2C.get(lg["conf"]) != conf:
                continue
            if YOUTH.search(lg["name"]):
                continue
            cur = by_country.get(lg["country"])
            if cur is None or lg["slot"] < cur["slot"]:
                by_country[lg["country"]] = lg
        slots = sorted(lg["slot"] for lg in by_country.values())
        if conf == 1:
            for s in (13, 14, 15, 99):
                if s not in slots:
                    slots.append(s)
            slots.sort()
        return slots

    def slots_for(row, conf, kind):
        cid = int(row["cid"])
        if kind == "domestic" and cid in countries:
            slots = sorted(
                lg["slot"] for lg in leagues.values() if lg["country"] == countries[cid]
            )
            if slots:
                return slots
        if cid == 3161:
            return sorted(set(tier1_mains(0)) | set(tier1_mains(1)))
        return tier1_mains(conf)

    cup_lines, conf_lines = ["cup 2287 2288 9 10 8 1807"], {}
    existing_conf = (
        (mod / "fl26cupconf.txt")
        .read_text(encoding="utf8", errors="replace")
        .splitlines()
    )
    for l in existing_conf:
        m = re.match(r"\s*(\d+)\s+(\d+)\s+([\d,]+)", l)
        if m:
            conf_lines[int(m.group(1))] = l.strip()
    skipped = []
    GROUP_TPL = {
        8: (9, 10, "club"),
        6: (41, 42, "nat"),
        12: (34, 35, "nat"),
        1: (3, 4, "club"),
    }
    for row in rows:
        cid = int(row["cid"])
        name = row["name"]
        if row["status"] == "playable":
            continue
        if cid == 174:
            cup_lines.append("cup 186 187 3 4 1 174")
            continue
        if row["shape"].startswith("ccup"):
            m = re.match(r"ccup (\d+) ko=(\d+) groups=(\d+)", row["shape"])
            master, ko, n = map(int, m.groups())
            if cid == 3084:
                skipped.append((cid, name, "dup master 671 (Conference)"))
                continue
            if n > 0:
                if ko == 0:
                    skipped.append((cid, name, "ko=0"))
                    continue
                if n == 8:
                    tpl, kind = (9, 10), "club"
                elif n == 6:
                    tpl, kind = (41, 42), "nat"
                elif n == 12:
                    tpl, kind = (34, 35), "nat"
                elif n == 1:
                    tpl, kind = (3, 4), "club"
                elif n == 4:
                    if cid in (1809, 1811, 1813, 3114, 3147):
                        skipped.append((cid, name, "no club template with 4 groups"))
                        continue
                    tpl, kind = ((104, 43) if confs.get(cid) == 1 else (44, 45)), "nat"
                else:
                    skipped.append((cid, name, "no template with %d groups" % n))
                    continue
                if master > 0xFFFE or master + 1024 * n > 0xFFFE or ko > 0xFFFE:
                    skipped.append((cid, name, "reg overflow"))
                    continue
                cup_lines.append(
                    "cup %d %d %d %d %d %d" % (master, ko, tpl[0], tpl[1], n, cid)
                )
                if kind == "club":
                    conf = confs.get(cid, 0)
                    conf_lines[cid] = "%d %d %s" % (
                        cid,
                        conf,
                        ",".join(map(str, slots_for(row, conf, "continental"))),
                    )
                continue
            # knockout ccup
            if master > 0xFFFE or ko > 0xFFFE:
                skipped.append((cid, name, "reg overflow"))
                continue
            tpl = KO_TEMPLATE.get(cid, 46)
            cup_lines.append("cup %d %d %d %d 0 %d" % (master, ko, tpl, tpl, cid))
            if cid not in NATIONS_CID:
                conf = confs.get(cid, 0)
                conf_lines[cid] = "%d %d %s" % (
                    cid,
                    conf,
                    ",".join(map(str, slots_for(row, conf, "domestic"))),
                )
            continue
        if row["status"] == "knockout" and row["shape"].startswith("regs"):
            reg = int(row["reg"])
            if "," in row["shape"].split("types")[0]:
                skipped.append((cid, name, "multi-reg shape"))
                continue
            if reg > 0xFFFE:
                skipped.append((cid, name, "reg overflow"))
                continue
            tpl = KO_TEMPLATE.get(cid, 46)
            cup_lines.append("cup %d %d %d %d 0 %d" % (reg, reg, tpl, tpl, cid))
            if cid not in NATIONS_CID:
                conf = confs.get(cid, 0)
                conf_lines[cid] = "%d %d %s" % (
                    cid,
                    conf,
                    ",".join(map(str, slots_for(row, conf, "domestic"))),
                )
            continue
        skipped.append((cid, name, "status " + row["status"]))
    print(
        "cup lines:",
        len(cup_lines),
        "conf lines:",
        len(conf_lines),
        "skipped:",
        len(skipped),
    )
    for s in skipped:
        print("SKIP", s)
    if a.write:
        cup_lines += [
            "cup 33800 46 41 42 6 36",
            "cup 44 45 41 42 6 35",
            "cup 41 42 41 42 6 33",
        ]  # AFCON/ASEAN: Euro structure, DB regs
        (mod / "fl26cupmode.txt").write_text(
            "# cup <grupos> <eliminatoria> <plantilla grupos> <plantilla elim.> <n grupos> [<cid>]\n"
            + "\n".join(cup_lines)
            + "\n",
            encoding="utf8",
        )
        hdr = "# copa (cid), confederacion (0 UEFA, 1 CONMEBOL, 2 CONCACAF, 3 AFC, 4 CAF, 5 OFC) y ligas (slots) del filtro/bombos\n"
        body = []
        for cid in sorted(conf_lines):
            body.append(conf_lines[cid])
        body.append(
            "27 0 44"
        )  # Mundial (cid 27, nativo): solo su pool de selecciones (slot 44)
        body.append("34 1 46")  # Copa America (cid 34, nativo): solo su pool (slot 46)
        # AFCON and AFC Asian Cup draw from their own 24 entries, as the Euro: no filter line
        (mod / "fl26cupconf.txt").write_text(
            hdr + "\n".join(body) + "\n", encoding="utf8"
        )
        print("written fl26cupmode.txt and fl26cupconf.txt in", mod)


if __name__ == "__main__":
    main()
