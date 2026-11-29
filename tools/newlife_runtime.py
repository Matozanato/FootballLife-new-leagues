"""Format 2 admission rules shared by catalog import, recipe planning and Build."""
VERSION = 1
MIN_READER = "0.5.0"
COUNTRY_EXCLUSIONS = {"0", "118", "260"}


def country(value):
    token = str(value or "").strip()
    return token.isdecimal() and token == str(int(token)) and 0 < int(token) < 512 and token not in COUNTRY_EXCLUSIONS


def hold(row, field):
    reason = str(row.get("runtime_hold") or "").strip()
    if not reason and not country(row.get(field)):
        reason = "unverified nationality" if field == "Nationality" else "unverified country"
    return reason


def expected_policy(recipe):
    if recipe.get("newlife_requirements") or recipe.get("newlife_safety"):
        return True
    # Early Format 2 native refreshes could save only the release version.
    refresh = str((recipe.get("newlife_game") or {}).get("version") or "")
    if refresh.startswith("1.7"):
        return True
    for league in list(recipe.get("leagues") or []) + list(recipe.get("others") or []):
        legacy = league.get("newlife") or {}
        if str(legacy.get("version") or "").startswith("1.7"):
            return True
        ids = [*(legacy.get("clubs") or []), *(league.get("newlife_tid") or {})]
        if any(str(i).isdecimal() and 114687 < int(i) <= 199999 for i in ids):
            return True
    return False


def check_recipe(recipe, *, valid_countries=None, native_matches=None):
    """Validate persisted catalog admission data before the world is planned or written."""
    safety = recipe.get("newlife_safety")
    if not expected_policy(recipe):
        return
    if not isinstance(safety, dict) or safety.get("version") != VERSION or not all(
        isinstance(safety.get(key), dict) for key in ("players", "clubs", "native")
    ):
        raise ValueError("Refresh all Format 2 NewLife squads and leagues before Build. This recipe lacks runtime admission data.")
    held_players, held_clubs, native = (safety[k] for k in ("players", "clubs", "native"))
    for league in list(recipe.get("leagues") or []) + list(recipe.get("others") or []):
        ids = (league.get("newlife") or {}).get("clubs") or []
        ids = [*ids, *(league.get("newlife_tid") or {}), *(e["id"] for e in league.get("game_clubs") or [])]
        for cid in ids:
            if str(cid) in held_clubs:
                raise ValueError(f"{league['name']}: held NewLife club {cid}: {held_clubs[str(cid)]}")
    for squad_key, squad in (recipe.get("players") or {}).items():
        club = str(squad.get("newlife_club") or "")
        if club in held_clubs:
            raise ValueError(f"Held NewLife club {club}: {held_clubs[club]}")
        if club:
            cid = str(squad.get("newlife_country") or "")
            if not country(cid) or (valid_countries is not None and cid not in valid_countries):
                raise ValueError(f"NewLife club {club} has no valid runtime country.")
        if squad.get("newlife_game") and not club:
            raise ValueError("Refresh the saved NewLife native squad before Build.")
        joins = {str(g) for g in squad.get("join") or []}
        edits = squad.get("edits") or {}
        if club and not joins.issubset(edits):
            raise ValueError("A NewLife native join is missing its approved player edit.")
        for key, row in [*edits.items(), *((None, r) for r in squad.get("add") or [])]:
            native_slot = key is not None and (
                str(squad_key).isdecimal() or key in joins
                or (str(key).isdecimal() and int(key) >= int(squad.get("squad_places") or 30))
            )
            pid = str(row.get("newlife_id") or "")
            if not pid:
                if row.get("newlife_runtime") or (club and (native_slot or key is None)):
                    raise ValueError("A NewLife runtime entry has no catalog player ID.")
                continue
            if pid in held_players:
                raise ValueError(f"Held NewLife player {pid}: {held_players[pid]}")
            if not club or row.get("newlife_runtime") != "1":
                raise ValueError(f"Refresh the saved NewLife edit for player {pid} before Build.")
            nat = str(row.get("Nationality") or "")
            if not country(nat) or (valid_countries is not None and nat not in valid_countries):
                raise ValueError(f"NewLife player {pid} has no valid runtime nationality.")
            target = str(row.get("newlife_native") or "")
            expected = native.get(pid, "")
            if row.get("id") or (native_slot and not target):
                raise ValueError(f"Unapproved explicit runtime ID for NewLife player {pid}.")
            if (target != expected or (target and (key != target or
                (native_matches is not None and not native_matches(target, row.get("newlife_identity_name") or ""))))):
                raise ValueError(f"Unapproved or stale NewLife native claim for player {pid}.")


def notices(recipe):
    return [f"Skipped {name}: {reason}" for entry in (recipe.get("players") or {}).values()
            for name, reason in entry.get("newlife_skipped") or []]
