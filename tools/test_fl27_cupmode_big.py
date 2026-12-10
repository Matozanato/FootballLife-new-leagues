"""tools/fl27_cupmode_big.py: the kcup line's leagues, top first; each league's clubs in entry order;
a club in two leagues counted once; the line format fl26cupmode reads."""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_cupmode_big as B

assert B.kcup_lines("x\nkcup reg=272 top=17 low=79,365,366 size=32 sf2=27 fill=1 days=2\n") == [(272, [17, 79, 365, 366])]
assert B.kcup_lines("lpname 272 Carabao Cup\n") == []


def reg(rid, cid):
    r = bytearray(B.REC)
    struct.pack_into("<H", r, 2, rid)
    r[8], r[0x910] = cid & 0xff, cid >> 8
    return bytes(r)


assert B.reg_cids(reg(17, 4) + reg(79, 300) + reg(17, 999)) == {17: 4, 79: 300}


def entry(team, comp, slot):
    return struct.pack("<III", team, 0, (comp & 0xff) | (slot & 0xffff) << 8 | (comp >> 8) << 24)


clubs = B.comp_clubs(entry(11, 4, 1) + entry(10, 4, 0) + entry(20, 300, 0) + entry(11, 300, 1) + entry(0, 300, 2))
assert clubs == {4: [10, 11], 300: [20, 11, 0]}, clubs
lines, said = B.big_lines([(272, [17, 79, 365])], {17: 4, 79: 300}, clubs)
assert lines == ["big 272 17 10 11", "big 272 79 20"], lines
assert said == [(272, 3, [(17, 2), (79, 1), (365, 0)])], said
print("OK: liga de arriba primero, orden de inscripción, un club una vez, ligas vacías sin línea")
