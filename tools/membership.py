r"""Versioned production membership movements for League Builder recipes.

The recipe-level schema is:

    "membership": {
      "version": 1,
      "movements": [
        {
          "club": {"kind": "game", "id": 1245},
          "from": {"kind": "game", "competition": 21, "regulation": 29},
          "to":   {"kind": "game", "competition": 90, "regulation": 163}
        },
        {
          "club": {"kind": "ours", "league": "Lower", "place": 0},
          "from": {"kind": "ours", "league": "Lower"},
          "to":   {"kind": "game", "competition": 90, "regulation": 163}
        },
        {
          "club": {"kind": "newlife", "id": 98304},
          "from": {"kind": "ours", "league": "Lower"},
          "to":   {"kind": "ours", "league": "Upper"}
        }
      ]
    }

Club identities:

  * ``game`` uses the game's team id.
  * ``ours`` uses the recipe league and place of a club invented by the builder.
  * ``newlife`` uses the release's NewLife club id, not its changing recipe place.

League identities:

  * ``game`` names both the shipped competition and regulation ids.
  * ``ours`` names a league of the recipe.

The complete batch is resolved during planning. Game clubs are known then; OURS and NewLife
clubs are bound to allocated team ids by ``bind()`` immediately before the tables are written.
``apply_entries()`` then rewrites league rows and only the game domestic-cup rows classified as
membership-derived. Explicit cup rows, continental entries and other club-bound participation stay
attached to their team identities.
"""

import copy
import hashlib
import time

import mkleague as M
import pesdb


FIELD = "membership"
PLAN_FIELD = "membership"
VERSION = 1
ENTRY_POLICY = "phase2b_membership_and_domestic"
TIMINGS = {"resolve": 0.0, "bind": 0.0, "apply_entries": 0.0, "capture_effective": 0.0,
           "domestic_rules": 0.0, "domestic_apply": 0.0}


def reset_timings():
    for key in TIMINGS:
        TIMINGS[key] = 0.0


class Error(Exception):
    def __init__(self, problems):
        self.problems = [problems] if isinstance(problems, str) else list(problems)
        super().__init__("\n".join(self.problems))


def empty(version=VERSION):
    return {"version": int(version), "movements": []}


def set_movements(recipe, movements, version=VERSION):
    """Replace the production membership batch in recipe. No-op batches remove the key."""
    movements = copy.deepcopy(list(movements or []))
    if movements:
        recipe[FIELD] = {"version": int(version), "movements": movements}
    else:
        recipe.pop(FIELD, None)
    return recipe.get(FIELD)


def append_movement(recipe, movement, version=VERSION):
    cfg = config(recipe)
    movements = list((cfg or {}).get("movements") or [])
    movements.append(copy.deepcopy(movement))
    return set_movements(recipe, movements, version)


def config(recipe):
    cfg = (recipe or {}).get(FIELD)
    if cfg is None:
        return None
    if not isinstance(cfg, dict):
        raise Error("%s must be an object" % FIELD)
    unknown = set(cfg) - {"version", "movements"}
    if unknown:
        raise Error("%s: unknown key(s) %s" % (FIELD, ", ".join(sorted(unknown))))
    try:
        version = int(cfg.get("version"))
    except (TypeError, ValueError):
        raise Error("%s.version must be %d" % (FIELD, VERSION))
    if version != VERSION:
        raise Error("%s.version %d is not supported" % (FIELD, version))
    movements = cfg.get("movements")
    if not isinstance(movements, list) or not movements:
        raise Error("%s.movements must be a non-empty list" % FIELD)
    return cfg


def _game_leagues(base):
    regs, ents = M.load(base, "CompetitionRegulation.bin"), M.load(base, "CompetitionEntry.bin")
    by_cid = {}
    for o in range(0, len(ents) - M.ENT + 1, M.ENT):
        by_cid.setdefault(M.ent_cid(ents, o), []).append(
            (ents[o + M.E_ORDER], int.from_bytes(ents[o + M.E_TEAM:o + M.E_TEAM + 4], "little")))
    rows, seen = [], set()
    for o in range(0, len(regs) - M.REG + 1, M.REG):
        g = regs[o:o + M.REG]
        if g[M.R_TYPE] != 4:
            continue
        cid = M.reg_cid(g)
        if cid in seen:
            continue
        seen.add(cid)
        teams = [t for _n, t in sorted(by_cid.get(cid, []))]
        if not teams:
            continue
        rows.append({
            "kind": "game",
            "competition": cid,
            "regulation": int.from_bytes(g[M.R_ID:M.R_ID + 2], "little"),
            "name": pesdb.cstr(g[M.R_NAME:M.R_NAME + M.NAME_SLOT]),
            "tier": M.get_tier(g),
            "teams": teams,
        })
    return rows


def _league_node(ref, game_rows, recipe_rows, problems, where, game_index=None):
    if not isinstance(ref, dict):
        problems.append("%s must be a league identity object" % where)
        return None
    kind = ref.get("kind")
    if kind == "game":
        try:
            cid, rid = int(ref["competition"]), int(ref["regulation"])
        except (KeyError, TypeError, ValueError):
            problems.append("%s game league needs competition and regulation ids" % where)
            return None
        row = (game_index or {}).get((cid, rid))
        if row is None and game_index is None:
            row = next((r for r in game_rows
                        if r["competition"] == cid and r["regulation"] == rid), None)
        if row is None:
            problems.append("%s names no shipped league with competition %d / regulation %d"
                            % (where, cid, rid))
            return None
        node = copy.deepcopy(row)
        node.pop("teams", None)
        node["cid"] = node["competition"]
        return node
    if kind == "ours":
        name = str(ref.get("league") or "")
        row = recipe_rows.get(name)
        if row is None:
            problems.append("%s names no recipe league %r" % (where, name))
            return None
        return dict(row, kind="ours", league=name,
                    competition=int(row["cid"]), regulation=int(row["rid"]))
    problems.append("%s kind must be game or ours" % where)
    return None


def _club_ref(ref, recipe_rows, problems, where):
    if not isinstance(ref, dict):
        problems.append("%s must be a club identity object" % where)
        return None
    kind = ref.get("kind")
    if kind == "game":
        try:
            return "game", int(ref["id"])
        except (KeyError, TypeError, ValueError):
            problems.append("%s game club needs an integer id" % where)
            return None
    if kind == "ours":
        name = str(ref.get("league") or "")
        row = recipe_rows.get(name)
        try:
            place = int(ref["place"])
        except (KeyError, TypeError, ValueError):
            problems.append("%s ours club needs an integer place" % where)
            return None
        if row is None or not 0 <= place < int(row.get("clubs") or 0):
            problems.append("%s ours club %r/%d does not exist" % (where, name, place))
            return None
        if place in (row.get("game_clubs") or {}):
            problems.append("%s ours club %r/%d is a game club; use a game identity" % (where, name, place))
            return None
        return "ours", (name, place)
    if kind == "newlife":
        try:
            return "newlife", int(ref["id"])
        except (KeyError, TypeError, ValueError):
            problems.append("%s NewLife club needs an integer id" % where)
            return None
    problems.append("%s kind must be game, ours or newlife" % where)
    return None


def _token(club_kind, value, row, place=None):
    if club_kind == "game":
        return value
    if club_kind == "ours":
        return ("ours", row["name"], place)
    return ("newlife", value)


def _club_key(ref):
    kind = ref.get("kind")
    if kind == "game":
        return ("game", int(ref["id"]))
    if kind == "ours":
        return ("ours", str(ref.get("league") or ""), int(ref.get("place")))
    return ("newlife", int(ref.get("id")))


def _membership(game_rows, recipe_rows):
    out = {}
    for row in game_rows:
        out[("game", row["competition"])] = set(row["teams"])
    nl_at = {}
    for row in recipe_rows.values():
        values = set()
        game_clubs = row.get("game_clubs") or {}
        values.update(int(e["id"]) for e in game_clubs.values())
        nl = (row.get("newlife") or {}).get("clubs") or []
        for place in range(int(row.get("clubs") or 0)):
            nid = int(nl[place]) if place < len(nl) and nl[place] else None
            if nid:
                token = ("newlife", nid)
                if nid in nl_at:
                    raise Error("NewLife club %d is in both %s and %s"
                                % (nid, nl_at[nid], row["name"]))
                nl_at[nid] = row["name"]
            elif place in game_clubs:
                token = int(game_clubs[place]["id"])
            else:
                token = ("ours", row["name"], place)
            values.add(token)
        out[("ours", row["name"])] = values
    return out, nl_at


def _country(node, game_countries, recipe_rows):
    if node["kind"] == "game":
        return game_countries.get(int(node["regulation"]), 0)
    return int(node.get("country") or 0)


def _node_key(node):
    return (node["kind"], node["competition"] if node["kind"] == "game" else node["league"])


def _domestic_rules(base, game_rows, recipe_rows, movements):
    """Membership-derived game domestic cup rows touched by this batch.

    A game cup is a stored row list. Only rows belonging to its participating shipped
    divisions are classified as derived; other rows stay explicit. New dynamic cups with no
    stored rows need no reconciliation because their field is filled from league membership.
    """
    comp, regs, ents = (M.load(base, n) for n in
                        ("Competition.bin", "CompetitionRegulation.bin", "CompetitionEntry.bin"))
    regions = {M.comp_cid(comp, o): M.dec_region(comp[o + M.REGION_OFF])
               for o in range(0, len(comp) - M.COMP + 1, M.COMP)}
    regrows = {int.from_bytes(regs[o + M.R_ID:o + M.R_ID + 2], "little"):
               regs[o:o + M.REG]
               for o in range(0, len(regs) - M.REG + 1, M.REG)}
    game_by_comp = {row["competition"]: row for row in game_rows}
    top_by_region = {}
    for row in game_rows:
        reg = regrows.get(row["regulation"])
        if reg is not None and M.get_tier(reg) == 1:
            top_by_region.setdefault(regions.get(row["competition"]), row)
    cups = {}
    for region in set(regions.values()):
        found = sorted(rid for rid, reg in regrows.items()
                       if rid < 1024 and reg[M.R_TYPE] == 3
                       and reg[M.R_TEAMS] & 0x3f > 2 and regions.get(M.reg_cid(reg)) == region)
        if found:
            cups[region] = found[0]
    rows_by_cid = {}
    for o in range(0, len(ents) - M.ENT + 1, M.ENT):
        rows_by_cid.setdefault(M.ent_cid(ents, o), []).append(o)

    wanted = set()
    for move in movements:
        for side in ("from", "to"):
            node = move[side]
            if node["kind"] == "game":
                row = game_by_comp.get(node["competition"])
                if row:
                    cup = cups.get(regions.get(row["competition"]))
                    if cup is not None:
                        wanted.add(cup)
            else:
                p = recipe_rows.get(node["league"]) or {}
                if p.get("cup"):
                    wanted.add(int(p["cup"]))

    out = []
    for cup in sorted(wanted):
        cup_cid = M.reg_cid(regrows[cup])
        cup_rows = sorted(rows_by_cid.get(cup_cid, []),
                          key=lambda o: (ents[o + M.E_ORDER], _team(ents, o)))
        if not cup_rows:
            continue
        region = regions.get(cup_cid)
        top = top_by_region.get(region)
        if top is None:
            continue
        top_reg = regrows.get(top["regulation"])
        below = None
        if top_reg is not None:
            brid = int.from_bytes(top_reg[M.R_BELOW:M.R_BELOW + 2], "little")
            below = game_by_comp.get(next((r["competition"] for r in game_rows
                                           if r["regulation"] == brid), -1))
        participating = [top] + ([below] if below is not None else [])
        original = set()
        for row in participating:
            original.update(row["teams"])
        cup_teams = {_team(ents, o) for o in cup_rows}
        derived = cup_teams & original
        if not derived:
            continue
        explicit = cup_teams - derived
        sources = [{"kind": "game", "competition": top["competition"], "mode": "all"}]
        if below is not None and cup_teams & set(below["teams"]):
            sources.append({"kind": "game", "competition": below["competition"], "mode": "all"})
        for p in sorted(recipe_rows.values(), key=lambda q: q["name"]):
            if int(p.get("cup") or 0) != cup_cid:
                continue
            if p.get("cup_all"):
                sources.append({"kind": "ours", "league": p["name"], "mode": "all"})
            elif p.get("cup_join") and p.get("cup_two") is not None:
                count = max(0, int(p["cup_join"]) - int(p["cup_two"]))
                if count:
                    sources.append({"kind": "ours", "league": p["name"], "mode": "first",
                                    "count": count})
        out.append({
            "cup": int(cup),
            "competition": int(cup_cid),
            "region": region,
            "sources": sources,
            "explicit": sorted(explicit),
        })
    return out


def _resolve(recipe, leagues, base, game_countries=None):
    """Validate and resolve the complete membership batch during plan()."""
    cfg = config(recipe)
    if cfg is None:
        return None
    if (recipe.get("edits") or {}).get("swaps"):
        raise Error("%s cannot be combined with legacy edits.swaps; keep each mechanism separate"
                    % FIELD)
    game_countries = dict(game_countries or {})
    recipe_rows = {p["name"]: p for p in leagues}
    game_rows = _game_leagues(base)
    game_index = {(r["competition"], r["regulation"]): r for r in game_rows}
    try:
        state_map, nl_at = _membership(game_rows, recipe_rows)
    except Error:
        raise
    initial_counts = {k: len(v) for k, v in state_map.items()}
    problems, resolved, seen_clubs = [], [], {}

    for n, item in enumerate(cfg["movements"], 1):
        where = "membership movement %d" % n
        if not isinstance(item, dict):
            problems.append("%s must be an object" % where)
            continue
        unknown = set(item) - {"club", "from", "to", "reason"}
        if unknown:
            problems.append("%s: unknown key(s) %s" % (where, ", ".join(sorted(unknown))))
            continue
        club_ref = item.get("club")
        ck = _club_ref(club_ref, recipe_rows, problems, where + " club")
        if ck is None:
            continue
        key = _club_key(club_ref)
        if key in seen_clubs:
            problems.append("%s repeats club %s also moved by movement %d"
                            % (where, key, seen_clubs[key]))
            continue
        seen_clubs[key] = n
        source = _league_node(item.get("from"), game_rows, recipe_rows, problems,
                              where + " from", game_index)
        target = _league_node(item.get("to"), game_rows, recipe_rows, problems,
                              where + " to", game_index)
        if source is None or target is None:
            continue
        source_key, target_key = _node_key(source), _node_key(target)
        if source_key == target_key:
            problems.append("%s sends %s to the league it already plays in" % (where, key))
            continue
        club_kind, value = ck
        if club_kind == "game":
            token = value
        elif club_kind == "ours":
            token = _token(club_kind, value, recipe_rows[value[0]], value[1])
        else:
            if value not in nl_at:
                problems.append("%s NewLife club %d is not in the recipe; it may have been removed "
                                "or moved by a NewLife Update -- repoint or remove the movement"
                                % (where, value))
                continue
            token = ("newlife", value)
        if token not in state_map.get(source_key, set()):
            problems.append("%s says club %s is in %s, but that identity is not there; after a "
                            "NewLife Update, repoint or remove the movement"
                            % (where, key, source["name"]))
            continue
        if token in state_map.get(target_key, set()):
            problems.append("%s club %s is already in %s" % (where, key, target["name"]))
            continue
        country_a = _country(source, game_countries, recipe_rows)
        country_b = _country(target, game_countries, recipe_rows)
        if not country_a or not country_b:
            problems.append("%s cannot verify the clubs' countries (%s -> %s)"
                            % (where, source["name"], target["name"]))
            continue
        if country_a != country_b:
            problems.append("%s moves %s between different countries (%s -> %s)"
                            % (where, key, source["name"], target["name"]))
            continue
        resolved.append({
            "club": copy.deepcopy(club_ref),
            "from": source,
            "to": target,
            "country": country_a,
            **({"reason": str(item["reason"])} if item.get("reason") else {}),
            "_source_key": source_key,
            "_target_key": target_key,
            "_token": token,
        })

    if problems:
        raise Error(problems)
    for move in resolved:
        source_key, target_key, token = move.pop("_source_key"), move.pop("_target_key"), move.pop("_token")
        state_map[source_key].remove(token)
        state_map[target_key].add(token)

    affected = {_node_key(m["from"]) for m in resolved} | {_node_key(m["to"]) for m in resolved}
    for key in sorted(affected):
        before, after = initial_counts.get(key), state_map.get(key)
        if after is None:
            problems.append("membership destination %s does not exist" % (key,))
            continue
        if before != len(after):
            name = next((m[side]["name"] for m in resolved for side in ("from", "to")
                         if _node_key(m[side]) == key), key)
            problems.append("%s would have %d clubs, not %d; the batch must preserve league size"
                            % (name, len(after), before))
        if len(after) != len(set(after)):
            problems.append("%s would contain a club twice" % (key,))
    if problems:
        raise Error(problems)
    domestic_start = time.perf_counter()
    domestic = _domestic_rules(base, game_rows, recipe_rows, resolved)
    TIMINGS["domestic_rules"] = time.perf_counter() - domestic_start
    return {
        "version": VERSION,
        "entry_policy": ENTRY_POLICY,
        "movements": resolved,
        "domestic_cup_rules": domestic,
        "league_counts": {
            "%s:%s" % key: {"before": initial_counts[key], "after": len(state_map[key])}
            for key in sorted(affected)
        },
    }


def world_problem(recipe):
    if recipe.get("country_rules"):
        return "membership movements are unavailable in worlds with country-rule modules"
    return None


def endpoint_problem(node, blocked):
    """Explain the same endpoint restriction in planning and the exchange selector."""
    if node["regulation"] in blocked:
        return blocked[node["regulation"]]
    if node.get("age_limit") is not None:
        return "Choose a senior league. Youth leagues use age-limited squads."
    if node.get("split"):
        return "Choose a league with a single table. Split seasons are outside this release."
    if any(node.get(field) for field in ("mover", "zones", "club_zones", "zone_clubs", "zone_border")):
        return "Choose a league outside the regional promotion structure."
    return None


def check_endpoints(state, blocked, recipe):
    problem = world_problem(recipe)
    if problem:
        raise Error(problem)
    for move in state["movements"]:
        for side in ("from", "to"):
            node = move[side]
            problem = endpoint_problem(node, blocked)
            if problem:
                raise Error("membership league %s uses an unsupported split, regional or youth format: %s"
                            % (node["name"], problem))


def exchange_rosters(game, leagues, state):
    """A recipe-level projection of the clubs to list before real TeamIDs are allocated."""
    rosters = {}
    imports = {}
    for p in leagues:
        for entry in (p.get("game_clubs") or {}).values():
            imports[int(entry["id"])] = entry.get("swap")
    for p in game:
        ref = p["ref"]
        clubs = []
        for tid in p["teams"]:
            if tid not in imports:
                clubs.append({"ref": {"kind": "game", "id": tid}})
            elif isinstance(imports[tid], int):
                clubs.append({"ref": None, "replacement": imports[tid]})
            elif isinstance(imports[tid], dict):
                clubs.append({"ref": None, "replacement": imports[tid].get("name")})
        rosters[_node_key(ref)] = clubs
    for p in leagues:
        clubs = []
        places = p.get("game_clubs") or {}
        ids = (p.get("newlife") or {}).get("clubs") or []
        for place in range(p["clubs"]):
            nid = ids[place] if place < len(ids) else None
            if nid:
                ref = {"kind": "newlife", "id": int(nid)}
            elif place in places:
                ref = {"kind": "game", "id": int(places[place]["id"])}
            else:
                ref = {"kind": "ours", "league": p["name"], "place": place}
            clubs.append({"ref": ref, "league": p["name"], "place": place})
        rosters[("ours", p["name"])] = clubs
    pending = []
    for move in (state or {}).get("movements", []):
        source, target = (_node_key(move[side]) for side in ("from", "to"))
        if source not in rosters or target not in rosters:
            raise Error("A pending movement references a league unavailable in Exchange clubs.")
        club = next((c for c in rosters[source]
                     if c["ref"] and _club_key(c["ref"]) == _club_key(move["club"])), None)
        if club is None:
            raise Error("A pending movement conflicts with an existing game-club placement. Resolve that placement first.")
        rosters[source].remove(club)
        pending.append((target, club))
    for target, club in pending:
        rosters[target].append(club)
    return rosters


def combine_exchange(recipe, source, destination, outgoing, returning):
    """Compose an exchange against effective rosters as final movements from recipe origins."""
    if not outgoing or len(outgoing) != len(returning):
        raise Error("Select the same nonzero number of clubs in both leagues.")
    previous = (config(recipe) or {}).get("movements", [])
    movements = {_club_key(move["club"]): copy.deepcopy(move) for move in previous}
    for a, b, clubs in ((source, destination, outgoing), (destination, source, returning)):
        for club in clubs:
            key = _club_key(club)
            old = movements.get(key)
            if old and _node_key(old["to"]) != _node_key(a):
                raise Error("A selected club changed leagues. Reopen Exchange clubs and select it again.")
            origin = old["from"] if old else a
            if _node_key(origin) == _node_key(b):
                movements.pop(key, None)
            else:
                move = dict(old or {}, club=club, **{"from": origin, "to": b})
                movements[key] = move
    return list(movements.values())


def resolve(recipe, leagues, base, game_countries=None):
    start = time.perf_counter()
    try:
        return _resolve(recipe, leagues, base, game_countries)
    finally:
        TIMINGS["resolve"] = time.perf_counter() - start


def _recipe_team_ids(pl):
    ours, nl = {}, {}
    for p in pl.get("leagues") or []:
        for place, tid in enumerate(p.get("teams") or []):
            if not isinstance(tid, int):
                continue
            ours[(p["name"], place)] = tid
            nls = (p.get("newlife") or {}).get("clubs") or []
            if place < len(nls) and nls[place]:
                nl[int(nls[place])] = tid
    return ours, nl


def _bind(state, pl):
    if not state:
        return None
    out = dict(state)
    out["movements"] = [
        {
            **move,
            "club": dict(move["club"]),
            "from": dict(move["from"]),
            "to": dict(move["to"]),
        }
        for move in state["movements"]
    ]
    ours, nl = _recipe_team_ids(pl)
    league_cids, league_teams = {}, {}
    for p in pl.get("leagues") or []:
        if isinstance(p.get("cid"), int):
            league_cids[p["name"]] = int(p["cid"])
            league_teams[int(p["cid"])] = list(p.get("teams") or [])
    used = set()
    target_tiers = {}
    for move in out["movements"]:
        club = move["club"]
        kind = club["kind"]
        if kind == "game":
            tid = int(club["id"])
        elif kind == "ours":
            tid = ours.get((club["league"], int(club["place"])))
            if tid is None:
                raise Error("membership ours club %s/%s has no allocated team id"
                            % (club["league"], club["place"]))
        else:
            tid = nl.get(int(club["id"]))
            if tid is None:
                raise Error("membership NewLife club %d has no allocated team id" % int(club["id"]))
        if tid in used:
            raise Error("membership binds team id %d more than once" % tid)
        used.add(tid)
        move["team_id"] = tid
        if kind == "ours":
            target_tiers[(club["league"], int(club["place"]))] = int(move["to"].get("tier") or 1)
    out["_target_tiers"] = target_tiers
    out["_league_cids"] = league_cids
    out["_league_teams"] = league_teams
    return out


def bind(state, pl):
    if not state:
        TIMINGS["bind"] = 0.0
        return None
    start = time.perf_counter()
    try:
        return _bind(state, pl)
    finally:
        TIMINGS["bind"] = time.perf_counter() - start


def _rows(ents):
    return list(range(0, len(ents) - M.ENT + 1, M.ENT))


def _team(ents, o):
    return int.from_bytes(ents[o + M.E_TEAM:o + M.E_TEAM + 4], "little")


def _apply_entries(state, ents):
    """Apply a fully validated, team-id-bound batch to league rows."""
    if not state:
        return None
    affected = {m[side]["cid"] for m in state["movements"] for side in ("from", "to")}
    other_hash = hashlib.sha256()
    domestic_cids = {int(r["competition"]) for r in state.get("domestic_cup_rules") or []}
    by_cid, row_by_key, domestic_rows, max_eid = {}, {}, {}, 0
    for o in _rows(ents):
        cid = M.ent_cid(ents, o)
        max_eid = max(max_eid, int.from_bytes(ents[o + M.E_EID:o + M.E_EID + 4], "little"))
        if cid in affected:
            by_cid.setdefault(cid, []).append(o)
            row_by_key.setdefault((cid, _team(ents, o)), []).append(o)
        if cid in domestic_cids:
            domestic_rows.setdefault(cid, []).append(o)
        if cid not in affected and cid not in domestic_cids:
            other_hash.update(ents[o:o + M.ENT])
    other_before = other_hash.hexdigest()
    before = {}
    source_row = {}
    for move in state["movements"]:
        cid, tid = move["from"]["cid"], move["team_id"]
        rows = row_by_key.get((cid, tid), [])
        if len(rows) != 1:
            raise Error("membership club %r has %d source rows in %s, one expected"
                        % (move["club"], len(rows), move["from"]["name"]))
        source_row[id(move)] = rows[0]
        before[str(move["team_id"])] = {
            "competition": cid, "regulation": move["from"]["regulation"],
            "order": ents[rows[0] + M.E_ORDER],
        }

    incoming, leaving = {}, {}
    for move in state["movements"]:
        incoming.setdefault(move["to"]["cid"], []).append(move)
        leaving.setdefault(move["from"]["cid"], []).append(move)
    assignments = []
    for cid, moves_in in incoming.items():
        out_rows = sorted(source_row[id(m)] for m in leaving.get(cid, []))
        if len(out_rows) != len(moves_in):
            raise Error("membership target %d has %d incoming clubs and %d vacated rows"
                        % (cid, len(moves_in), len(out_rows)))
        moves_in = sorted(moves_in, key=lambda m: (
            str(m["club"].get("kind")), m["team_id"]))
        assignments += list(zip(out_rows, [m["team_id"] for m in moves_in]))

    expected = {
        cid: {_team(ents, o) for o in rows}
        for cid, rows in by_cid.items()
    }
    row_before = {o: bytes(ents[o:o + M.ENT]) for rows in by_cid.values() for o in rows}
    for move in state["movements"]:
        expected[move["from"]["cid"]].discard(move["team_id"])
        expected[move["to"]["cid"]].add(move["team_id"])
    for row, tid in assignments:
        ents[row + M.E_TEAM:row + M.E_TEAM + 4] = tid.to_bytes(4, "little")

    effective, after = {}, {}
    for cid in sorted(affected):
        rows = sorted((ents[o + M.E_ORDER], _team(ents, o), o)
                      for o in by_cid[cid])
        actual = {tid for _order, tid, _o in rows}
        if actual != expected[cid]:
            raise Error("membership result in competition %d does not match the requested batch" % cid)
        if len(rows) != len(expected[cid]):
            raise Error("membership changed the size of competition %d" % cid)
        effective[str(cid)] = [tid for _order, tid, _o in rows]
        after[str(cid)] = {"size": len(rows)}
    for o, saved in row_before.items():
        now = bytes(ents[o:o + M.ENT])
        if saved[:M.E_TEAM] != now[:M.E_TEAM] or saved[M.E_TEAM + 4:] != now[M.E_TEAM + 4:]:
            raise Error("membership changed a field outside the league-row club id")
    state["effective_membership"] = effective
    state["_entry_rows"] = {cid: list(rows) for cid, rows in by_cid.items()}
    state["_domestic_rows"] = domestic_rows
    state["_max_entry_id"] = max_eid
    state["evidence"] = {
        "before": before,
        "after": after,
        "unmodified_before_sha256": other_before,
        "entry_policy": ENTRY_POLICY,
    }
    return state["evidence"]


def _source_teams(state, source):
    cid = (int(source["competition"]) if source["kind"] == "game"
           else state.get("_league_cids", {}).get(source["league"]))
    if cid is None:
        raise Error("domestic cup source %r has no bound competition" % source)
    teams = state.get("effective_membership", {}).get(str(cid))
    if teams is None:
        teams = state.get("_league_teams", {}).get(cid) or []
    teams = list(teams)
    if source.get("mode") == "first":
        teams = teams[:int(source.get("count") or 0)]
    return teams


def _apply_domestic(state, ents):
    """Reconcile only membership-derived rows of game domestic cups in one indexed pass."""
    rules = state.get("domestic_cup_rules") or []
    if not rules:
        return []
    by_cid = state.pop("_domestic_rows", {})
    max_eid = int(state.pop("_max_entry_id", 0))
    evidence, remove = [], []
    for rule in rules:
        cid = int(rule["competition"])
        rows = by_cid.get(cid, [])
        explicit = set(rule.get("explicit") or [])
        explicit_rows = [o for o in rows if _team(ents, o) in explicit]
        explicit_offsets = set(explicit_rows)
        derived_rows = [o for o in rows if o not in explicit_offsets]
        before_explicit = {o: bytes(ents[o:o + M.ENT]) for o in explicit_rows}
        before = sorted(_team(ents, o) for o in derived_rows)

        source_teams = [_source_teams(state, source) for source in rule.get("sources") or []]
        desired, seen = [], set()
        depth = max((len(v) for v in source_teams), default=0)
        for i in range(depth):
            for teams in source_teams:
                if i < len(teams) and teams[i] not in seen and teams[i] not in explicit:
                    desired.append(int(teams[i]))
                    seen.add(int(teams[i]))

        existing = {_team(ents, o) for o in derived_rows}
        desired_set = set(desired)
        vacant = [o for o in derived_rows if _team(ents, o) not in desired_set]
        incoming = [tid for tid in desired if tid not in existing]
        max_order = max((ents[o + M.E_ORDER] for o in rows), default=0)
        for o, tid in zip(vacant, incoming):
            ents[o + M.E_TEAM:o + M.E_TEAM + 4] = tid.to_bytes(4, "little")
        for tid in incoming[len(vacant):]:
            row = bytearray(M.ENT)
            row[M.E_TEAM:M.E_TEAM + 4] = tid.to_bytes(4, "little")
            max_eid += 1
            max_order += 1
            row[M.E_EID:M.E_EID + 4] = max_eid.to_bytes(4, "little")
            row[M.E_CID] = cid & 0xff
            row[M.E_CID_HI] = (cid >> 8) & 0xff
            row[M.E_ORDER] = max_order & 0xff
            ents.extend(row)
            at = len(ents) - M.ENT
            derived_rows.append(at)
            by_cid.setdefault(cid, []).append(at)
        remove += vacant[len(incoming):]
        for o, saved in before_explicit.items():
            if bytes(ents[o:o + M.ENT]) != saved:
                raise Error("domestic cup reconciliation changed an explicit entry in %d" % cid)
        evidence.append({
            "competition": cid,
            "derived_before": before,
            "derived_after": desired,
            "explicit": sorted(explicit),
        })
    for o in sorted(remove, reverse=True):
        del ents[o:o + M.ENT]
    return evidence


def apply_entries(state, ents):
    if not state:
        TIMINGS["apply_entries"] = 0.0
        return None
    start = time.perf_counter()
    try:
        result = _apply_entries(state, ents)
        domestic_start = time.perf_counter()
        domestic = _apply_domestic(state, ents)
        TIMINGS["domestic_apply"] = time.perf_counter() - domestic_start
        if domestic:
            state["evidence"]["domestic_cups"] = domestic
        return result
    finally:
        TIMINGS["apply_entries"] = time.perf_counter() - start


def _capture_effective(state, ents):
    """Refresh the post-ordering effective membership used by membership-derived consumers."""
    if not state:
        return {}
    state.pop("_target_tiers", None)
    state.pop("_league_cids", None)
    state.pop("_league_teams", None)
    state.pop("_domestic_rows", None)
    state.pop("_max_entry_id", None)
    indexed = state.pop("_entry_rows", None)
    if indexed is None:
        affected = {m[side]["cid"] for m in state["movements"] for side in ("from", "to")}
        indexed = {}
        for o in _rows(ents):
            cid = M.ent_cid(ents, o)
            if cid in affected:
                indexed.setdefault(cid, []).append(o)
    effective = {}
    for cid in sorted(indexed):
        effective[str(cid)] = [
            _team(ents, o)
            for o in sorted(indexed[cid], key=lambda o: (ents[o + M.E_ORDER], _team(ents, o)))
        ]
    state["effective_membership"] = effective
    return effective


def capture_effective(state, ents):
    if not state:
        TIMINGS["capture_effective"] = 0.0
        return {}
    start = time.perf_counter()
    try:
        return _capture_effective(state, ents)
    finally:
        TIMINGS["capture_effective"] = time.perf_counter() - start


def effective_teams(pl, p):
    """Team ids in league p after membership; falls back to the recipe's own list."""
    state = (pl or {}).get(PLAN_FIELD)
    if state and str(p.get("cid")) in (state.get("effective_membership") or {}):
        return list(state["effective_membership"][str(p["cid"])])
    return list(p.get("teams") or [])


def effective_position(pl, competition, position):
    """One-based club at a competition position after membership, or None."""
    state = (pl or {}).get(PLAN_FIELD) or {}
    teams = state.get("effective_membership", {}).get(str(competition))
    if teams is None:
        teams = next((p.get("teams") for p in (pl or {}).get("leagues") or []
                      if int(p.get("cid") or -1) == int(competition)), None)
    try:
        position = int(position)
        return teams[position - 1] if teams and position > 0 else None
    except (TypeError, ValueError, IndexError):
        return None


def tier_overrides(state):
    if not state:
        return {}
    return {
        m["team_id"]: int(m["to"].get("tier") or 1)
        for m in state.get("movements") or []
        if m.get("team_id") is not None and m["from"]["kind"] == "ours"
    }


def target_tier(pl, p, k):
    state = (pl or {}).get(PLAN_FIELD)
    if not state:
        return None
    tiers = state.get("_target_tiers") or {}
    if tiers:
        return tiers.get((p["name"], int(k)))
    for move in state.get("movements") or []:
        club = move["club"]
        if club.get("kind") == "ours" and club.get("league") == p["name"] and int(club.get("place")) == k:
            return int(move["to"].get("tier") or 1)
    return None


def prepare_players(filled, pl, base, state):
    tiers = tier_overrides(state)
    if not tiers:
        return
    import lbplayers
    proto = None
    for p in pl.get("leagues") or []:
        newlife = (p.get("newlife") or {}).get("clubs") or []
        for place, tid in enumerate(p.get("teams") or []):
            tier = tiers.get(tid)
            if tier is None:
                continue
            if place < len(newlife) and newlife[place]:
                continue
            if proto is None:
                proto = lbplayers.Squads(base).proto()
            if not proto:
                return
            want = lbplayers.TIER_LEVEL[min(tier, len(lbplayers.TIER_LEVEL)) - 1]
            c = (filled.setdefault("players", {})
                 .setdefault(lbplayers.new_key(p["name"], place), {}))
            edits = c.setdefault("edits", {})
            gone = set(c.get("remove") or [])
            for n in range(min(lbplayers.SQUAD, len(proto))):
                key = str(n)
                if key not in edits and key not in gone:
                    edits[key] = lbplayers.at_level(proto[n], want)
