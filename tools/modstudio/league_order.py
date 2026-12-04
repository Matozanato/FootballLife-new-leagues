"""Display order shared by the Leagues page and league pickers."""
import unicodedata

import leaguebuilder as B

CONTINENTS = ((2, "Europe"), (3, "Asia"), (4, "South America"), (5, "Africa"),
              (6, "North and Central America"), (7, "Oceania"), (0, "Other"))
CONTINENT_RANK = {code: rank for rank, (code, _) in enumerate(CONTINENTS)}


def fold(text):
    text = (text or "").casefold()
    if text.isascii():
        return text
    return "".join(c for c in unicodedata.normalize("NFKD", text)
                   if not unicodedata.combining(c))


def continent_code(code):
    return code if code in CONTINENT_RANK else 0


def division_label(division, source):
    return f"D{division} \u00b7 {source}" if division else source


def added_division(project, league):
    from .pages.builder import tier_of

    if not (league.get("others") or league.get("exhibition")):
        return tier_of(project, league.get("above"))


class LeagueOrder:
    def __init__(self, project):
        self.manual = {key: rank for rank, key in enumerate(project.recipe.get("league_order") or [])}
        names = set(project.countries).union(B.COUNTRY_ALIASES.values())
        self.countries = {label.casefold(): name for label, name in B.country_choices(names)}
        self.countries.update({alias.casefold(): name for alias, name in B.COUNTRY_ALIASES.items()})

    def country(self, country):
        country = (country or "").strip()
        return self.countries.get(country.casefold(), country)

    def key(self, key, continent, country, division, name):
        return (CONTINENT_RANK[continent_code(continent)], self.manual.get(key, len(self.manual)),
                fold(country) or "\uffff", division or float("inf"), fold(name), key)
