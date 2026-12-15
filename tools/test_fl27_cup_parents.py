import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_cup_parents as C


def make_row(own, cid, kind, group, parent=0):
    r = bytearray(C.M.REG)
    struct.pack_into("<4H", r, 0, 0, own, 0, parent)
    r[8], r[0x910], r[9], r[10] = cid & 255, cid >> 8, kind, group
    return bytes(r)


def check(name, good):
    if not good:
        raise SystemExit("FALLA: " + name)
    print("ok  " + name)


def refuses(regs):
    try:
        C.repair(regs)
    except SystemExit:
        return True
    return False


master = make_row(33748, 1812, 2, 255)
final = make_row(2296, 1812, 3, 255)
groups = b"".join(make_row(3319 + 1024 * g, 1812, 2, g, 2295) for g in range(2))
new, done = C.repair(master + final + groups + bytes(C.M.REG))
rows = {r["id"]: r for r in C.read_rows(new)}
check("los grupos cuelgan de la madre actual", [rows[33748 + 1024 * k]["parent"] for k in (1, 2)] == [33748] * 2)
check("sin grupos sueltos y segunda pasada vacía", not C.find_orphans(new) and not C.repair(new)[1])
check("madre y final no cambian", new[:2 * C.M.REG] == master + final)
check("sin madre de la misma copa, se niega", refuses(final + groups))
check("id ocupado, se niega", refuses(master + groups + make_row(34772, 9, 2, 255)))
