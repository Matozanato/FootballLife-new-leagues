"""Read-only player and membership data for Sign and Call up."""

from dataclasses import dataclass

import lbplayers as P
import leaguebuilder as B

from ..i18n import _
from ..pickers import search_text


@dataclass(frozen=True, slots=True)
class PlayerChoice:
    ref: str
    name: str
    position: str
    age: int | None
    rating: int | None
    country_id: int | None
    nationality: str
    clubs: tuple
    where: str
    national_team: bool
    player_id: int | None
    search_name: str


def number(value):
    text = str(value)
    return int(text) if text.isdigit() else None


@dataclass
class PlayerSource:
    squads: object
    base: str | None
    prototype: tuple
    national: set
    clubs: dict
    added: tuple
    changes: dict
    game_folder: str
    world: str


def player_source(project):
    """Capture the current catalog inputs before the worker starts."""
    recipe = project.recipe
    edits = (recipe.get("edits") or {}).get("clubs") or {}
    national = {str(tid) for tid in project.game_nat}
    clubs = {str(tid): (edits.get(str(tid), {}).get("name") or name)
             for tid, (name, _abbr) in project.game_cl.items() if str(tid) not in national}
    added = []
    for league in recipe["leagues"]:
        name = league["name"]
        names = league.get("club_names") or []
        occupied = {number(entry.get("at")) for entry in league.get("game_clubs") or []}
        for place in range(league.get("clubs", 0)):
            if place in occupied:
                continue
            key = P.new_key(name, place)
            club = names[place] if place < len(names) and names[place] else "%s %02d" % (name, place + 1)
            clubs[key] = "%s (%s)" % (club, name)
            added.append(key)
    changes = {str(key): (frozenset(map(str, value.get("remove") or [])),
                          tuple(map(str, value.get("join") or [])),
                          dict(value.get("edits") or {}))
               for key, value in (recipe.get("players") or {}).items()}
    game = getattr(getattr(project, "app", None), "game", None)
    squads = project.squads()
    prototype = tuple(squads.proto()) if squads is not None and added else ()
    return PlayerSource(squads, project.base, prototype, national, clubs, tuple(added), changes,
                        getattr(game, "folder", ""), recipe.get("world", ""))


def player_catalog(source):
    """Overlay pending club moves, removals and call-ups without writing to the recipe."""
    try:
        countries = {fid: name for name, fid in B.country_ids(source.base)} if source.base else {}
    except (OSError, ValueError, SystemExit):
        countries = {}
    built_ids = B.player_ids(source.game_folder, source.world) if source.game_folder and source.world else {}
    removed, moves, callups = {}, {}, set()
    for club, (gone, joins, _edits) in source.changes.items():
        removed[club] = gone
        for ref in joins:
            if ref in gone:
                continue
            if club in source.national:
                callups.add(ref)
            elif club in source.clubs:
                # The same order as Players.moves() if a legacy recipe has competing joins.
                moves[ref] = club

    clubs = dict(source.clubs)
    rows = []

    def add(ref, values, memberships, pid, rating):
        present = [club for club in memberships if ref not in removed.get(club, ())]
        national = ref in callups or any(club in source.national for club in present)
        assigned = (moves[ref],) if ref in moves else tuple(dict.fromkeys(
            club for club in present if club not in source.national))
        where = ", ".join(clubs.setdefault(club, "#" + club) for club in assigned) or _("no club")
        country_id = number(values.get("Nationality"))
        if country_id is not None and country_id not in countries:
            countries[country_id] = "%s (%d)" % (_("unknown country"), country_id)
        nationality = countries.get(country_id, "")
        name = values.get("name") or _("(numbered name)")
        rows.append(PlayerChoice(ref, name, values.get("Registered Position") or "", number(values.get("Age")),
                                 number(rating), country_id, nationality, assigned, where, national, number(pid),
                                 search_text(name)))

    if source.squads is not None:
        for player in source.squads.summary():
            ref = str(player["player"])
            add(ref, player, map(str, player.get("clubs") or []), ref, player.get("rating"))
        for club in source.added:
            gone, _joins, edits = source.changes.get(club, ((), (), {}))
            ids = built_ids.get(club) or {}
            for player in source.prototype:
                place = str(player["player"])
                ref = "%s/%s" % (club, place)
                if place in gone and ref not in moves and ref not in callups:
                    continue
                values = dict(player, **edits.get(place, {}))
                memberships = () if place in gone else (club,)
                add(ref, values, memberships, values.get("id") or ids.get(place), P.rating(values))
    return rows, countries, clubs
