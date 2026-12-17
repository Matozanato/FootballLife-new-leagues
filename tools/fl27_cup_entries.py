"""python tools/fl27_cup_entries.py <pesdb dir> <cid> <team id> [<team id> ...] [--dry]

Replaces the clubs entered in a cup (CompetitionEntry.bin rows of that competition id) by the
given ones, in that order (the order is the seeding the Cup mode draw uses: the first quarter
is pot 1). The rows stay where the cup's rows were; rows that are added get new entry ids
(max + 1, as mkleague.add_league numbers them). Every team id must exist in Team.bin.
"""
import os
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import mkleague as M

T_REC, T_ID = 1532, 0x08


def main(argv):
    dry = "--dry" in argv
    args = [a for a in argv if a != "--dry"]
    if len(args) < 3:
        print(__doc__)
        return 1
    d, cid, teams = args[0], int(args[1]), [int(t) for t in args[2:]]
    if len(set(teams)) != len(teams) or not 0 < len(teams) < M.ORDER_LIMIT:
        print("the clubs must be distinct and fewer than %d" % M.ORDER_LIMIT)
        return 1
    tbl = M.load(d, "Team.bin")
    known = {struct.unpack_from("<I", tbl, o + T_ID)[0] for o in range(0, len(tbl) - T_REC + 1, T_REC)}
    missing = [t for t in teams if t not in known]
    if missing:
        print("not in Team.bin: %s" % missing)
        return 1
    ents = M.load(d, "CompetitionEntry.bin")
    rows = [bytes(ents[o:o + M.ENT]) for o in range(0, len(ents) - M.ENT + 1, M.ENT)]
    mine = [i for i, r in enumerate(rows) if M.ent_cid(r) == cid]
    if not mine:
        print("cid %d has no entries to replace" % cid)
        return 1
    top = max(struct.unpack_from("<I", r, M.E_EID)[0] for r in rows)
    model = rows[mine[0]]
    new = []
    for k, team in enumerate(teams):
        r = bytearray(rows[mine[k]] if k < len(mine) else model)
        if k >= len(mine):
            top += 1
            struct.pack_into("<I", r, M.E_EID, top)
        struct.pack_into("<I", r, M.E_TEAM, team)
        r[M.E_ORDER] = k + 1
        new.append(bytes(r))
    out = rows[:mine[0]] + new + [r for i, r in enumerate(rows[mine[0]:], mine[0]) if i not in set(mine)]
    print("cid %d: %d -> %d clubs, table %d -> %d rows" % (cid, len(mine), len(new), len(rows), len(out)))
    if dry:
        return 0
    path = os.path.join(d, "CompetitionEntry.bin")
    with open(path, "wb") as f:
        f.write(M.pesdb.wesys_pack(b"".join(out)))
    print("wrote %s" % path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
