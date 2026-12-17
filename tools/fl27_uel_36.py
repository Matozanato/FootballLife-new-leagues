"""Brings the Europa League (competition 3) to 36 clubs in CompetitionEntry.bin.

The Cup mode draw of its league phase needs 36 and never ends with fewer.

    python tools/fl27_uel_36.py <pesdb folder> [--apply] [--clubs 122,132]
"""
import struct
import sys

import mkleague as M
import pesdb

CID, WANT = 3, 36
EUROPE = (2, 3, 174)


def add_clubs(ents, clubs):
    rows = [ents[o:o + M.ENT] for o in range(0, len(ents), M.ENT)]
    mine = [r for r in rows if M.ent_cid(r) == CID]
    missing = WANT - len(mine)
    if missing <= 0:
        return bytes(ents), []
    taken = {struct.unpack_from("<I", r, M.E_TEAM)[0] for r in rows if M.ent_cid(r) in EUROPE}
    new = [c for c in clubs if c not in taken][:missing]
    if len(new) < missing:
        raise ValueError("%d club(s) missing, only %d of the given ones are free" % (missing, len(new)))
    eid = max(struct.unpack_from("<I", r, M.E_EID)[0] for r in rows)
    order = max(r[M.E_ORDER] for r in mine)
    out = bytearray(ents)
    for k, club in enumerate(new, 1):
        row = bytearray(M.ENT)
        struct.pack_into("<II", row, M.E_TEAM, club, eid + k)
        M.set_ent_cid(row, CID)
        row[M.E_ORDER] = order + k
        out += row
    return bytes(out), new


def main():
    args = sys.argv[1:]
    if not args:
        print(__doc__)
        return 1
    path = args[0] + "/CompetitionEntry.bin"
    clubs = [int(c) for c in (args[args.index("--clubs") + 1] if "--clubs" in args else "122,132").split(",")]
    out, new = add_clubs(M.load(args[0], "CompetitionEntry.bin"), clubs)
    print("adds %d club(s): %s" % (len(new), new))
    if new and "--apply" in args:
        with open(path, "wb") as f:
            f.write(pesdb.wesys_pack(out))
        print("wrote", path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
