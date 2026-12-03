"""Local promotion and relegation preview built from the current editor draft."""
from collections import defaultdict

import leaguebuilder as B

from ..i18n import _


def league_key(value):
    value = str(value or "").strip().lower()
    return int(value) if value.isdecimal() else value


class DivisionExchange:
    """Project just the connected divisions onto the planner's group_sets input."""

    def __init__(self, project, original, draft, fl27):
        game_rows = {rid: (cid, teams) for rid, cid, _name, teams in project.game_lgs}
        self.shipped = {}
        for rid, name in project.parents:
            split = project.split_of.get(rid)
            cid, teams = game_rows.get(split or rid, (None, ()))
            self.shipped[rid] = {"rid": rid, "name": name, "clubs": len(teams), "cid": cid,
                                 "split": bool(split), "tier": project.parent_tiers.get(rid)}
        self.current = -1
        # Negative preview IDs cannot collide with an original game's regulation.
        sources = {league_key(row["name"]): (-i, row) for i, row in enumerate(project.recipe["leagues"], 2)
                   if row is not original and not (row.get("others") or row.get("exhibition"))}
        key = league_key(original["name"]) if original else None
        sources[key] = self.current, draft
        children = defaultdict(list)
        for name, (_rid, row) in sources.items():
            children[league_key(row.get("above"))].append(name)

        lineage = [key]
        parent = league_key(draft.get("above"))
        while parent in sources and parent not in lineage and len(lineage) < 7:
            lineage.append(parent)
            parent = league_key(sources[parent][1].get("above"))
        root = self.shipped.get(parent)
        tier = root["tier"] if root else 0
        self.unresolved = bool(parent and (not root or not tier)) or len(lineage) + (tier or 0) > 7
        self.rows = dict(self.shipped)
        self.data = {self.current: draft}
        self.up = None
        self.down = None
        self.by_lower = {}
        self.by_upper = {}
        self.descendants = defaultdict(list)
        if self.unresolved:
            self.selected = self.rows[self.current] = {"rid": self.current, "name": draft["name"], "tier": None}
            return

        top = lineage[-1]
        august = set(B.august_leagues(project.recipe)) if root else set()
        season = (parent in project.calendar_parents and parent not in august if root else
                  sources[top][1].get("season") == "calendar")
        layer = children[parent] if root else [top]
        projected = []
        for level in range(tier + 1, min(7, tier + len(lineage) + 1) + 1):
            for name in layer:
                rid, row = sources[name]
                above = league_key(row.get("above"))
                above_rid = sources[above][0] if above in sources else above or 0
                entry = {"rid": rid, "name": row["name"], "above": above_rid, "tier": level,
                         "clubs": int(row.get("clubs") or 0), "exchange": int(3 if row.get("exchange") is None else row["exchange"]),
                         "relegate": int(row["relegate"]) if row.get("relegate") not in (None, "") else None,
                         "calendar": season, "split": row.get("split"), "apertura": row.get("apertura"),
                         "cup_join": level == 3 and above_rid in self.shipped and row.get("cup_join")}
                self.rows[rid] = entry
                self.data[rid] = row
                self.descendants[above_rid].append(rid)
                projected.append(entry)
            layer = [child for name in layer for child in children[name]]

        # Only the upper and lower exchanges of this division are shown. Ancestors
        # are included so group_sets can identify parallel groups under parallel parents.
        names = [row["name"] for row in projected]
        shipped = {rid: (row["name"], row["clubs"], row["split"]) for rid, row in self.shipped.items()}
        sets = B.group_sets(projected, {}, None, [], names, shipped=shipped, fl27=fl27)
        for group in sets:
            for rid, count in group["ups"]:
                self.by_upper[rid] = group, count
            for rid, _count, _up in group["lows"]:
                self.by_lower[rid] = group

        self.selected = self.rows[self.current]
        self.up = self.selected["above"] or None
        self.down = self.effective_down(self.current)

    def effective_down(self, rid):
        if rid in self.by_upper:
            return self.by_upper[rid][1]
        children = self.descendants[rid]
        if not children:
            return 0
        # All leagues at the same tier in this connected tree belong to the same
        # division. A missing group set with several groups means the planner refused it.
        parallel = self.groups_below(rid)
        if len(parallel) == 1:
            return self.rows[children[0]]["exchange"]
        return None

    def groups_below(self, rid):
        if rid in self.by_upper:
            return sorted((r for r, _count, _above in self.by_upper[rid][0]["lows"]), reverse=True)
        if not self.descendants[rid]:
            return []
        tier = self.rows[self.descendants[rid][0]]["tier"]
        return [r for r in self.data if self.rows[r]["tier"] == tier]

    def places(self, rid):
        """Configured slots. A shared knockout contests its host group's last slot."""
        count = self.rows[rid].get("exchange", 0)
        po = self.data[rid].get("playoff")
        conditional = int(count > 0 and isinstance(po, dict) and bool(po.get("tie") or po.get("places")))
        return count - conditional, conditional

    def promotion_warning(self, fl27):
        if self.up is None:
            return ""
        draft, league, up = self.data[self.current], self.selected, self.rows[self.up]
        count, n = league["exchange"], league["clubs"]
        peers = self.groups_below(self.up)
        if count >= n:
            return _("Promotion must leave at least one club in this division.")
        if not count and len(self.descendants[self.up]) == 1:
            return _("A single lower league must send at least one club up.")
        playoff = draft.get("playoff") or {}
        if not playoff:
            return ""
        if (league["split"] or league["apertura"] or up.get("apertura") or
                league["calendar"] and (not fl27 or self.up not in self.shipped and up.get("split"))):
            return _("This league format or season does not support the selected promotion play-off.")
        if playoff.get("tie"):
            return "" if count else _("A tie play-off needs at least one promotion place.")
        first, last = playoff["places"]
        if not 1 <= first <= count <= last <= n:
            return _("Play-off positions must exist and include the last promotion place.")
        extra = {league_key(self.data[r]["name"]): self.rows[r]["clubs"] for r in peers if r != self.current}
        others = playoff.get("with", [])
        if any(extra.get(league_key(name), 0) < last for name in others):
            return _("Additional groups must be in this division and have all the selected positions.")
        if (last - first + 1) * (1 + len(others)) not in B.PROMO_SIZES:
            return _("A play-off needs 2, 4, 8, 16 or 32 clubs.")
        return ""
