"""fl27_cup_parents.py --root <livecpk/_FL26Fusion> [--apply]

A cup's group regulations name their master at +0x06. When the master is renumbered or removed and
the groups are not, the game looks up a regulation that is not there and closes while it reads the
tables (FL_2027.exe+0x14f8027). This finds those groups and hangs them from the master their own
competition has now, with the game's ids for a group: master + 1024 * (group + 1). Backs up before
writing; a second run finds nothing to do.
"""
import argparse
import datetime
import shutil
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import mkleague as M  # noqa: E402
import pesdb  # noqa: E402

M.CID_WIDE = True


def read_rows(regs):
    out = []
    for o in range(0, len(regs), M.REG):
        if any(regs[o:o + M.REG]):
            _, own, _, parent = struct.unpack_from("<4H", regs, o)
            out.append({"at": o, "id": own, "parent": parent, "cid": M.reg_cid(regs, o),
                        "kind": regs[o + 9], "group": regs[o + 10]})
    return out


def find_orphans(regs):
    rows = read_rows(regs)
    ids = {r["id"] for r in rows}
    return [r for r in rows if r["parent"] and r["parent"] not in ids]


def repair(regs):
    regs, rows, done = bytearray(regs), read_rows(regs), []
    used = {r["id"] for r in rows}
    for r in find_orphans(regs):
        masters = [m["id"] for m in rows if m["cid"] == r["cid"] and m["kind"] == r["kind"]
                   and not m["parent"] and m["group"] == 255]
        if len(masters) != 1:
            raise SystemExit("la regulación %d no tiene una madre clara: %s" % (r["id"], masters))
        new = masters[0] + 1024 * (r["group"] + 1)
        if new > 0xFFFE or new in used:
            raise SystemExit("el id %d para la regulación %d no está libre" % (new, r["id"]))
        if any(r["id"] in struct.unpack_from("<4H", regs, m["at"])[::2] + (m["parent"],) for m in rows):
            raise SystemExit("otra regulación usa la %d" % r["id"])
        used.add(new)
        struct.pack_into("<H", regs, r["at"] + 2, new)
        struct.pack_into("<H", regs, r["at"] + 6, masters[0])
        done.append((r["id"], r["parent"], new, masters[0]))
    return bytes(regs), done


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    path = Path(a.root) / "common/etc/pesdb/CompetitionRegulation.bin"
    packed = path.read_bytes()
    regs = pesdb.wesys_unpack(packed)
    new, done = repair(regs)
    for old, parent, own, master in done:
        print("%d (madre %d, no existe) -> %d (madre %d)" % (old, parent, own, master))
    if not done:
        print("nada que hacer: todos los grupos tienen madre")
        return
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return
    out = pesdb.wesys_pack(new, packed[:3])
    if pesdb.wesys_unpack(out) != new or find_orphans(new):
        raise SystemExit("la tabla reparada no pasa la comprobación")
    bak = Path("D:/FL27-backups/cup-parents-" + datetime.datetime.now().strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    shutil.copy2(path, bak / path.name)
    path.write_bytes(out)
    print("escrito. respaldo: %s" % bak)


if __name__ == "__main__":
    main()
