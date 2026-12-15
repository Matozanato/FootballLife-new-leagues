"""Compile external rules to unsigned word arrays without loading a game."""
import json
import sys


def check(ok, message):
    if not ok:
        raise ValueError(message)


def club(x):
    check(type(x) is int and 1 <= x <= 262143, "invalid participant")
    return x


def move(upper, lower, down, up, target):
    for group in (upper, lower, down, up):
        check(type(group) is list, "expected an ordered list")
        for x in group:
            club(x)
        check(len(set(group)) == len(group), "duplicate participant")
    a, b, d, u = map(len, (upper, lower, down, up))
    check(2 <= a <= 48 and 2 <= b <= 48 and d < a and u < b, "invalid sizes")
    check(set(upper).isdisjoint(lower), "overlapping divisions")
    check(set(down) <= set(upper) and set(up) <= set(lower), "wrong origin")
    check(type(target) is int and a-d+u == target <= 48 and b-u+d <= 48, "invalid target")
    new_upper = [x for x in upper if x not in down] + up
    new_lower = [x for x in lower if x not in up] + down
    return ([a, b, d, u, target] + upper + lower + down + up,
            [target, len(new_lower)] + new_upper + new_lower)


def grid(regulation, participants, days, flags=0):
    check(type(regulation) is int and 1 <= regulation <= 1022, "invalid regulation")
    check(type(flags) is int and flags & ~0x700 == 0, "unsupported flags")
    check(type(days) is list and 1 <= len(days) <= 58, "invalid calendar")
    check(type(participants) is list and 2 <= len(participants) <= 32, "invalid field")
    field = set(map(club, participants))
    check(len(field) == len(participants), "duplicate participant")
    pairs, seen, words = set(), set(), []
    for day, games in enumerate(days, 1):
        check(type(games) is list and games, "empty matchday")
        used = set()
        for game in games:
            check(type(game) is list and len(game) == 2, "expected a fixture")
            h, a = map(club, game)
            check(h != a and used.isdisjoint(game), "matchday conflict")
            check((h, a) not in pairs, "duplicate fixture")
            check(flags & 512 or (a, h) not in pairs, "return leg disabled")
            pairs.add((h, a))
            used.update(game)
            words.extend([day, h, a])
        seen.update(used)
    check(field == seen and len(pairs) <= 256, "field mismatch or too many games")
    return [regulation, len(field) | flags, len(days), len(pairs)] + words


if __name__ == "__main__":
    try:
        cfg = json.load(sys.stdin)
        check(type(cfg) is dict and set(cfg) == {"move", "grid"}, "expected move and grid")
        request, expected = move(**cfg["move"])
        print(json.dumps(dict(exchange=request, expected=expected, schedule=grid(**cfg["grid"]))))
    except (TypeError, ValueError) as exc:
        sys.exit(str(exc))
