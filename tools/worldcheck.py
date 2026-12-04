"""A built world checked before it is shared (My world > Export): what would be cut short or lost
on the receiver's PC without a word. vmican's tools/verify_world_share.py (fork victormican,
fl27/share-2026-12), taken into Export on 04.12.2026:

  * a competition with more than 48 entries -- the regulation's club list holds 48, the rest are
    not in the competition;
  * an entry naming a club the world's Team.bin does not have;
  * a table bigger than the caps the world's modules give (fl26caps*.lua in the Sider modules).

    python tools/worldcheck.py <livecpk world folder> [<fl26caps lua>]

problems() returns the lines (empty: nothing found); a table the world does not carry is the
game's and is not checked.
"""
import collections, os, re, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import pesdb

MAX_ENTRIES = 48
CAP_KEYS = (("teams", "Team"), ("regulations", "CompetitionRegulation"), ("players", "Player"))


def caps_of(path):
    """the sizes a fl26caps lua names (teams=, regulations=, players=), {} when it cannot be read"""
    try:
        text = open(path, encoding="utf-8", errors="replace").read()
    except OSError:
        return {}
    out = {}
    for key, _table in CAP_KEYS:
        m = re.search(r"\b%s\s*=\s*(\d+)" % key, text)
        if m:
            out[key] = int(m.group(1))
    return out


def _table(db, name):
    p = os.path.join(db, name + ".bin")
    if not os.path.isfile(p):
        return None
    return pesdb.wesys_unpack(open(p, "rb").read())


def problems(world, caps=None):
    """world: SiderAddons\\livecpk\\<world>; caps: a fl26caps lua (None: not checked)"""
    db = os.path.join(world, "common", "etc", "pesdb")
    out = []
    team, entry = _table(db, "Team"), _table(db, "CompetitionEntry")
    if entry is not None:
        teams = None
        if team is not None:
            n = pesdb.REC["Team"]
            teams = {struct.unpack_from("<I", team, o + 8)[0] for o in range(0, len(team) - n + 1, n)}
        per, missing = collections.Counter(), set()
        n = pesdb.REC["CompetitionEntry"]
        for o in range(0, len(entry) - n + 1, n):
            tid, _row, cs = struct.unpack_from("<III", entry, o)
            per[(cs & 0xFF) | (cs >> 24) << 8] += 1
            if teams is not None and tid not in (0, 0xFFFFFFFF) and tid not in teams:
                missing.add(tid)
        over = sorted((c, k) for c, k in per.items() if k > MAX_ENTRIES)
        if over:
            out.append("%d competition(s) with more than %d clubs (the rest are left out in the game): %s"
                       % (len(over), MAX_ENTRIES, ", ".join("%d (%d)" % ck for ck in over[:8])))
        if missing:
            out.append("%d club(s) in competitions that are not in the world's Team.bin: %s"
                       % (len(missing), ", ".join(str(t) for t in sorted(missing)[:8])))
    if caps:
        limits = caps_of(caps)
        for key, name in CAP_KEYS:
            data = _table(db, name)
            if key in limits and data is not None:
                count = len(data) // pesdb.REC[name]
                if count > limits[key]:
                    out.append("%s has %d records, the modules' caps take %d (%s)"
                               % (name, count, limits[key], os.path.basename(caps)))
    return out


if __name__ == "__main__":
    found = problems(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
    for line in found:
        print(line)
    print("FAIL" if found else "ok: nothing would be cut short")
    sys.exit(1 if found else 0)
