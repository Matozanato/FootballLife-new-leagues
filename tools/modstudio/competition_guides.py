"""Read-only system guides for the existing competition formats.

Sources: leaguebuilder.validate_modern_conmebol_access, libq_plan,
sudamericana_first_plan, prepare_sudamericana_first, sudamericana_playoffs,
samerica_super_cup and modern_conmebol_no_away_goals; fl26swiss.c's
lib9_titleholders, cont_build, lib9_holders and ccup_fill. These descriptions
do not assign places, change formats or supply fictional first-season winners.
"""
from .i18n import _


def conmebol(recipe, modern):
    if not modern:
        return (
            (_("Classic CONMEBOL"), (
                _("Libertadores keeps the game's qualifying, group and knockout stages. Original game qualification places remain unless explicitly overridden."),
                _("Modern mode off: the classic Copa Sudamericana is generated for the leagues that have Sudamericana places (groups of four, then a knockout). Custom Libertadores qualifying phases 1 and 2 and the Recopa are not generated."),
            )),
            (_("Classic Copa Sudamericana"), (
                _("Sudamericana places in the league editors fill the classic Copa Sudamericana. The setting sudamericana_calendar dates it like the Libertadores (February to December); off, it plays August to May."),
                _("Classic Sudamericana places are not converted into modern places when modern mode is turned on; modern mode needs its own complete allocation."),
            )),
            (_("Switching to modern mode"), (
                _("Modern mode is a complete package: three Libertadores qualifying phases, modern Sudamericana and Recopa. Build requires the full global allocation shown when the option is on; there are no fixed country quotas."),
                _("Names and logos are retained when a competition is hidden. Disabling modern mode removes modern-only places and association allocations only after Apply and the existing confirmation; classic Libertadores, qualifying and Sudamericana places remain."),
            )),
        )
    return (
        (_("Modern versus classic"), (
            _("Modern CONMEBOL replaces the game's default South American access with the explicitly configured package. Libertadores and Sudamericana use the February-December cycle; the classic Sudamericana calendar option does not override the modern calendar."),
            _("Places can be distributed among custom leagues, original game leagues and eligible associations without a playable league. Build checks global totals, not country quotas. Enabling the option does not create the missing qualification assignments automatically."),
        )),
        (_("Libertadores — qualifying phases 1, 2 and 3"), (
            _("Phase 1: 6 assigned clubs play 3 two-leg ties. The 3 winners enter phase 2; the losers are eliminated."),
            _("Phase 2: 13 assigned clubs plus the 3 phase-1 winners make 16 clubs. Eight two-leg ties send 8 winners to phase 3; the losers are eliminated."),
            _("Phase 3: only the 8 phase-2 winners participate, in 4 two-leg ties. The 4 winners enter Libertadores groups; the 4 losers transfer to Sudamericana groups. No league receives a direct phase-3 place."),
        )),
        (_("Libertadores — groups and knockout"), (
            _("The 32-club group field is 26 configured direct places, 4 phase-3 winners and 2 protected previous-season titleholder places. There are 8 groups of 4."),
            _("The first two in each group reach the round of 16, followed by quarter-finals, semi-finals and the final. The 8 group thirds enter the Sudamericana post-group play-off; group fourths are eliminated."),
        )),
        (_("Sudamericana — first stage and groups"), (
            _("First stage: 32 assigned clubs play 16 one-match ties; the 16 winners reach the groups. Pairings stay inside a domestic source where possible; odd leftovers are paired across sources."),
            _("The group field has 32 clubs: 12 configured direct places, 16 first-stage winners and the 4 Libertadores phase-3 losers. They play in 8 groups of 4."),
        )),
        (_("Sudamericana — transfers, play-off and knockout"), (
            _("The 8 Sudamericana group winners go straight to the round of 16. The 8 group runners-up face the 8 Libertadores group thirds in 8 two-leg play-off ties."),
            _("Those 8 play-off winners join the 8 Sudamericana group winners in the round of 16, then quarter-finals, semi-finals and the final. Sudamericana group thirds and fourths are eliminated."),
            _("Libertadores transfers happen only after phase 3 (4 losers to Sudamericana groups) and after its group stage (8 thirds to the Sudamericana play-off). Phase-1 and phase-2 losers do not transfer."),
        )),
        (_("Required qualification places"), (
            _("Libertadores: 26 direct group places, 13 direct phase-2 places and 6 phase-1 places. Phase 3 has zero direct assignments; its entrants come from phase 2."),
            _("Sudamericana: 12 direct group places and 32 first-stage places. The remaining group and knockout entrants come from the progression described above."),
            _("Titleholder places and Recopa participants are supplied by competition results, not extra league assignments. The classic Libertadores qualifying destination cannot be mixed with the modern phase-1/phase-2 allocation."),
        )),
        (_("Titleholders and the first season"), (
            _("The previous Libertadores and Sudamericana champions occupy the 2 protected Libertadores group places. The runtime retains those winners across the calendar-year rollover and protects them before assigning domestic access."),
            _("If a retained champion also qualifies domestically, that domestic allocation cascades to the next eligible club of the same source rather than duplicating the champion."),
            _("A new career has no retained previous-season champions to inject. Until eligible winners exist, those places keep the game's native/default filling. Do not add 2 extra domestic places: Build still requires 26."),
        )),
        (_("Recopa Sudamericana"), (
            _("Recopa is one match in late February between the previous Libertadores and Sudamericana champions. It requires modern Sudamericana and respects the existing Recopa enable/disable setting."),
            _("The first Recopa normally stays unplayed because a new career has no previous winners. Existing first-season participant overrides can supply the two clubs as fallbacks; retained winners take priority once available."),
        )),
        (_("Match rules and changing modes"), (
            _("Modern Libertadores and Sudamericana knockout ties have no away-goals rule or extra time; a level tie is decided on penalties. Recopa retains its existing one-match rules."),
            _("Names and logos are retained when a competition is hidden. Disabling modern mode removes modern-only places and association allocations only after Apply and the existing confirmation; classic Libertadores, qualifying and Sudamericana places remain."),
        )),
    )


def european(recipe, modern):
    return ((_('European competition format'), (
        _("Every world built here has the new Champions League and Europa League: a league phase of 36 clubs, then the play-off and the knockout rounds."),
        _("Conference League also has a 36-club league phase and a February play-off when included. Switching it off keeps its custom name and logo and leaves the Champions League and Europa League formats unchanged."),
        _("European places, UEFA Ranking and first-season European participants remain available through the existing league tools. This page edits competition identities and the Conference League option."),
    )),)


PROVIDERS = {2: european, 4: conmebol}


def sections(confederation, recipe, modern):
    provider = PROVIDERS.get(confederation)
    return provider(recipe, modern) if provider else ()


def progression(competition, modern, field=None):
    """Return stage labels with facts supported by the selected format."""
    import leaguebuilder as B
    import fl26world as W

    kind = competition.information
    n = competition.number
    knockout = (("Round of 16", 16), ("Quarter-finals", 8), ("Semi-finals", 4), ("Final", 2))
    legs = (_("One match"), _("Two legs"))
    if kind in ("uefa", "uecl"):
        rows = (("League phase", 36), ("Knockout play-off", 16, legs[1]),
                (knockout[0][0], 16, _("%d enter directly") % 8), *knockout[1:])
    elif kind == "libertadores" and modern:
        rows = (("Phase 1", 6, legs[1]),
                ("Phase 2", 16, _("%d enter directly") % 13, legs[1]),
                ("Phase 3", 8, legs[1]),
                ("Group stage", 32, _("%d enter directly") % 26, _("8 groups of 4")),
                *((label, count, legs[0 if label == "Final" else 1]) for label, count in knockout))
    elif kind == "sudamericana" and modern:
        rows = (("First stage", 32, legs[0]),
                ("Group stage", 32, _("%d enter directly") % 12, _("8 groups of 4")),
                ("Post-group play-off", 16, legs[1]),
                ("Round of 16", 16, _("8 group winners enter directly"), legs[1]),
                ("Quarter-finals", 8, legs[1]), ("Semi-finals", 4, legs[1]), ("Final", 2, legs[0]))
    elif kind == "libertadores":
        rows = (("Qualifying", None), ("Group stage", None), ("Knockout", None))
    elif kind == "sudamericana" and not field:
        rows = (("Group stage", None), ("Knockout", None))
    elif kind in ("native-super", "recopa", "caf-super"):
        rows = (("Final", 2, legs[0]),) if kind == "recopa" or not competition.native_stages else ()
    elif competition.confederation == 6 and competition.storage == "generated":
        play = (("Quarter-finals", 8, legs[1]), ("Semi-finals", 4, legs[1]), ("Final", 2, legs[0]))
        rows = {
            B.concacaf.TARGET: (("Round One", 22, legs[1]),
                               ("Round of 16", 16, _("%d enter directly") % 5, legs[1]), *play),
            -14: (("League phase", 36), *knockout[1:3], ("Final and third-place match", 4)),
            -15: (("Group stage", 20), *knockout[1:3], ("Final and play-ins", None)),
            -13: (("Group stage", 10), knockout[2], ("Final and third-place match", 4)),
        }.get(n, ())
    elif kind in ("generated", "sudamericana"):
        count = field["participants"] if field else None
        groups = field["groups"] if field else None
        if groups:
            rows = (("Group stage", count), ("Knockout", None))
        elif field or n in W.CCUP_KNOCKOUT:
            rows = (("Knockout", count),)
        else:
            rows = (("Group stage or knockout", None),)
    else:
        rows = ()
    if not rows and competition.native_stages:
        order = {1: "Qualifying", 2: "Group stage", 3: "Knockout"}
        rows = [(name, None, _("Up to %d clubs per table stage") % max(counts))
                for kind_id, name in order.items()
                if (counts := [count for _, stage, count in competition.native_stages if stage == kind_id and count])]
    if not rows:
        rows = (("Game format", None),)
    return tuple((_(name), " / ".join([*([_("%d clubs") % count] if count else []), *notes]))
                 for name, count, *notes in rows)
