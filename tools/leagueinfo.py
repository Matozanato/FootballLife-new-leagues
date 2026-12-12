"""Build-time eligibility for the FL27 grouped League Info panel."""

from collections import defaultdict

import concacaf
import fl26world as W
import mkleague as M


def reachable(start, edges):
    seen = {start}
    pending = [start]
    while pending:
        for target in edges.get(pending.pop(), ()):
            if target not in seen:
                seen.add(target)
                pending.append(target)
    return seen - {start}


def resolve(identities, edges, international, domestic, families):
    """Keep the established order of the canonical families, including empty rows."""
    order = list(dict.fromkeys([*international, *domestic]))
    result = {}
    for cid, rid, slot in sorted(identities):
        eligible = {families.get(c, c) for c in reachable(cid, edges)}
        result[cid, rid, slot] = [c for c in order if c in eligible][:6]
    return result


def build_lines(db, leagues, shipped_slots, order, cup_lines, supers, access, integrated,
                generated, home_cups, pins, cwc_lines, points, uecl_cid):
    def rows(name, width):
        raw = M.load(db, name + ".bin")
        return [raw[i:i + width] for i in range(0, len(raw), width)]

    regulations = {int.from_bytes(r[M.R_ID:M.R_ID + 2], "little"): r
                   for r in rows("CompetitionRegulation", M.REG)}
    owner = {rid: M.reg_cid(r) for rid, r in regulations.items()}
    comps = {M.comp_cid(r): r for r in rows("Competition", M.COMP)}
    regions = {cid: M.dec_region(r[M.REGION_OFF]) for cid, r in comps.items()}
    active = set(owner.values()) & comps.keys()
    rosters = defaultdict(set)
    for row in rows("CompetitionEntry", M.ENT):
        team = int.from_bytes(row[M.E_TEAM:M.E_TEAM + 4], "little")
        if team:
            rosters[M.ent_cid(row)].add(team)

    # The explicit builder slot takes precedence over a shipped assignment for that RID.
    identities = {}
    candidates = [(rid, slot, owner.get(rid)) for rid, slot in shipped_slots.items()]
    candidates += [(l["id"], l.get("slot"), l.get("cid")) for l in leagues]
    for rid, slot, cid in candidates:
        reg = regulations.get(rid)
        if (slot is not None and 6 < slot < 1024 and slot not in (W.NO_SLOT, W.OTHER_SLOT)
                and cid in active and cid == owner.get(rid) and rosters.get(cid)
                and reg[M.R_TYPE] in (4, W.SEASON_TOTAL, W.SPLIT_TOTAL) and regions[cid] not in (0, 1, 25, 26)):
            identities[cid, slot] = (cid, rid, slot)
    totals = {owner[rid]: rid for rid, r in regulations.items() if r[M.R_TYPE] == W.SEASON_TOTAL}
    for key, (cid, rid, slot) in identities.items():
        identities[key] = cid, totals.get(cid, rid), slot
    league_cids = {cid for cid, _ in identities}
    teams = defaultdict(set)
    for cid in league_cids:
        for team in rosters[cid]:
            teams[team].add(cid)

    edges = defaultdict(set)

    def link(source, target):
        if source in active and target in active and target not in league_cids and source != target:
            edges[source].add(target)

    def reg_edge(rid, target):
        link(owner.get(rid), target)

    def team_edge(team, target):
        for source in teams.get(team, ()):
            link(source, target)

    def fields(line):
        return dict(word.split("=", 1) for word in line.partition(" name=")[0].split()[2:] if "=" in word)

    cwc = next((line for line in cwc_lines if line.startswith("cwc32 ")), "")
    ic = int(next((p[6:] for p in cwc.split() if p.startswith("iccid=")), "0"))
    ic_rid = int(next((p[3:] for p in cwc.split() if p.startswith("ic=")), "0"))
    international = [cid for cid in order if cid in active and
                     (cid != ic or owner.get(ic_rid) == ic)]
    # A retained Intercontinental pin alone is not a world directive.
    international = [cid for cid in international if M.code_of(comps[cid]) != "FL_INTERCONTINENTAL" or cid == ic]
    families = {}
    regional = {}
    for number, module, key in ((13, "champions_cup", "ccup:FL_CONCACAF"),
                                (-14, "leagues_cup", "concacaf:FL_LC_PHASE1_1"),
                                (-15, "central_american_cup", "concacaf:FL_CAC_PROBE"),
                                (-13, "caribbean_cup", "ccup:FL_CARIBBEAN_CUP")):
        family = generated.get(str(number), ())
        cid = pins.get(key, {}).get("cid")
        if cid in family and cid in international:
            regional[module] = cid
            families.update((c, cid) for c in family if c in active)

    # Domestic games use the installed participant lists unless the world supplies a field.
    hidden = {c.get("cid") for c in home_cups if c.get("kind") in ("promo", "playoff", "grand_final")}
    rules = list(W.chain_cups(leagues))[:W.MAX_CHAIN_CUPS]
    thirds = dict(W.cup_thirds(leagues))
    managed = {owner.get(rid) for rid, *_ in rules}
    managed.update(owner.get(l.get("scup")) for l in leagues)
    managed.update(owner.get(int(line.split()[1])) for line in supers)
    managed.update(owner.get(int(line.split()[1])) for line in cup_lines if line.startswith("ccup "))
    domestic = list(dict.fromkeys(owner[rid] for rid, r in regulations.items()
                                 if r[M.R_TYPE] == 3 and rid < 1024 and owner[rid] in active
                                 and regions[owner[rid]] > 1 and owner[rid] not in hidden))
    national = {}
    for rid, reg in sorted(regulations.items()):
        cid = owner[rid]
        if cid in domestic and rid < 1024 and reg[M.R_TYPE] == 3 and reg[M.R_TEAMS] & 63 > 2:
            national.setdefault(regions[cid], cid)
    for cid in domestic:
        if cid not in managed:
            for team in rosters[cid]:
                team_edge(team, cid)
            region = regions[cid]
            if not rosters[cid] and national.get(region) == cid and not M.code_of(comps[cid]).startswith("FL_"):
                # Empty shipped national-cup rows are filled by the game from its first
                # league and that league's linked cup field (leaguebuilder.home_cup).
                # A lower league participates in this cup directly; this is not a promotion edge.
                top = min((rid for lc, rid, _ in identities.values() if regions[lc] == region), default=None)
                if top is not None:
                    reg_edge(top, cid)
                    below = int.from_bytes(regulations[top][M.R_BELOW:M.R_BELOW + 2], "little")
                    low = owner.get(below)
                    if low in league_cids and regions[low] == region:
                        reg_edge(below, cid)
    for rid, top, low, both, cap in rules:
        sources = (top, low, thirds.get(rid)) if both else (top,)
        sizes = [len(rosters.get(owner.get(source), ())) for source in sources]
        remaining = min(sum(sizes), cap or 65535)
        # fl26chain's bracket_fit truncates fields that the knockout UI cannot draw.
        if 16 < remaining < 44:
            remaining = next(n for n in (40, 36, 32, 30, 28, 24, 20, 18, 16) if n <= remaining)
        for source, member_count in zip(sources, sizes):
            if member_count and remaining > 0:
                reg_edge(source, owner.get(rid))
                remaining -= member_count
    for league in leagues:
        if league.get("scup"):
            target = owner.get(league["scup"])
            reg_edge(league["id"], target)
            reg_edge(league.get("cup"), target)
    for line in supers:
        target = owner.get(int(line.split()[1]))
        options = fields(line)
        for key in ("league", "cup"):
            reg_edge(int(options.get(key, 0)), target)

    for line in cup_lines:
        tag, _, tail = line.partition(" ")
        if tag not in ("ccup", "lpre"):
            continue
        rid = int(tail.split()[0])
        target = owner.get(rid)
        if target not in active or target in regional.values():
            continue
        options = fields(line)
        for word in filter(None, options.get("entry", "").split(",")):
            reg, _ = map(int, word.split(":"))
            if reg:
                reg_edge(reg, target)
        for word in filter(None, options.get("alt", "").split(",")):
            _, reg, _ = map(int, word.split(":"))
            reg_edge(reg, target)
        for word in filter(None, options.get("clubs", "").split(",")):
            team_edge(int(word), target)
        for word in filter(None, options.get("src", "").split(",")):
            reg_edge(int(word), target)
        if tag == "lpre":
            for key in ("cup", "feed"):
                link(target, owner.get(int(options.get(key, 0))))

    targets = {0: (2,), 1: (3,), 2: (uecl_cid,), 3: (5,), 4: (5,), 5: (8,),
               W.UCLQ: (2, 3), W.UELQ: (3, uecl_cid), W.UECLQ: (uecl_cid,)}
    for rid, _, target, fallback in access or W.shipped_access():
        for cid in targets.get(target, ()):
            if cid in international:
                reg_edge(rid, cid)
                reg_edge(fallback, cid)
    for source in (2, 3):
        if 4 in international:
            link(source, 4)

    # Integrated allocations are authoritative. The ccup carrier rows use placeholder entrants.
    sources = {str(s["id"]): s for s in integrated.get("sources", ())}
    cup_regs = {"cup:" + str(l["id"]): l["cup"] for l in leagues if l.get("cup")}
    for module, target in regional.items():
        rows = integrated["access"][module]["sources"]
        keys = (rows if module == "leagues_cup" else
                [r["source"] for stage in rows.values() for r in stage] if module == "champions_cup" else
                [r["source"] for r in rows])
        for key in keys:
            source = sources.get(str(key), {})
            if source.get("kind") == "cup" or str(key).startswith("cup:"):
                reg_edge(cup_regs.get(str(key)) or source.get("runtime_reg"), target)
            elif str(key).isdigit():
                reg_edge(source.get("membership_reg", int(key)), target)
    for module in concacaf.MODULES:
        link(regional.get(module), regional.get("champions_cup"))

    # Continental champions feed the annual FIFA competition. The 32-club CWC also uses ranking points.
    primary = {2, 5, 8} | {cid for cid in international if M.code_of(comps[cid]) in ("FL_CAFCL", "FL_OFCCL")}
    if "champions_cup" in regional:
        primary.add(regional["champions_cup"])
    elif not integrated:
        primary.update(cid for cid in international if M.code_of(comps[cid]) == concacaf.CODE)
    primary &= set(international)
    for cid in primary:
        link(cid, ic or 1)
    if cwc:
        ranked = primary | {2, 3, 5, 8, uecl_cid}
        for line in points:
            ranked.update(owner.get(int(word.split("=")[0])) for word in line.split()[1:])
        for cid in ranked & (set(international) | set(families)):
            link(cid, 1)

    return ["leagueinfo %d %d %d icons=%s" % (*identity, ",".join(map(str, icons)) or "-")
            for identity, icons in resolve(identities.values(), edges, international, domestic, families).items()]
