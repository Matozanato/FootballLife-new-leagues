"""the lists test_primer_anio.exe reads, from a built world: python test_primer_anio.py <world folder> <out.txt>
   L <reg> <slot> <country> <team ids>: a league; F <team ids>: the shipped Libertadores list; T <id> <name>"""
import os, sys, zlib
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import mkworld as W, mkleague as M
un = lambda f: zlib.decompress(open(os.path.join(sys.argv[1], "common", "etc", "pesdb", f), "rb").read()[16:])
e, t, r = un("CompetitionEntry.bin"), un("Team.bin"), un("CompetitionRegulation.bin")
E = {}
for o in range(0, len(e), 12): E.setdefault(e[o + 8] | e[o + 11] << 8, []).append((e[o + 9], int.from_bytes(e[o:o + 4], "little")))
CID = {int.from_bytes(r[o + 2:o + 4], "little"): M.reg_cid(r[o:o + M.REG]) for o in range(0, len(r) - M.REG + 1, M.REG)}
N = {int.from_bytes(t[o + W.T_ID:o + W.T_ID + 4], "little"): t[o + W.T_NAME:o + W.T_NAME + W.T_NAME_LEN].split(b"\0")[0].decode("utf-8", "replace")
     for o in range(0, len(t) - W.T_REC + 1, W.T_REC)}
club = lambda reg: [x for _, x in sorted(E.get(CID.get(reg), []))]
SLOT = {29: 13, 30: 14, 67: 15, 119: 40, 223: 41, 224: 42, 225: 43, 226: 44, 227: 45, 228: 46}
out = ["L %d %d %d %s" % (g, s, i + 1, " ".join(map(str, club(g)))) for i, (g, s) in enumerate(SLOT.items())]
out.append("F " + " ".join(map(str, club(9))))
used = {x for g in SLOT for x in club(g)} | set(club(9))
out += ["T %d %s" % (x, N.get(x, "?")) for x in sorted(used)]
open(sys.argv[2], "w", encoding="utf-8").write("\n".join(out) + "\n")
print(len(used), "clubs")
