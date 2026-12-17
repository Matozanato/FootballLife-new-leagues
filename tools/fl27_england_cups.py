# -*- coding: utf-8 -*-
"""England's national cups below the League Cup: EFL Trophy, FA Trophy,
FA Vase and the FA National League System Cup, as ccups of 48 clubs.

    python tools/fl27_england_cups.py <game dir> <stage dir>

Each cup is a group stage of 8 groups of 6 (qual=2: the 16 group leaders
and runners-up into a straight knockout), the shape fl26swiss's ccup
engine plays and fl26cupmode can clone in Cup mode from the shipped
8-group club template (9/10, the Libertadores). Fields, by the standings
of this world: EFL Trophy, the 24 of League One and the 24 of League Two;
FA Trophy, the top six of each tier-8 division; FA Vase, the top three of
each tier-9 division; NLS Cup, the champions (and two runners-up) of the
tier-11 leagues.

Stage only: <stage>/{modules,fusion}/fl26world.txt, <stage>/pesdb/*.bin
and the three Cup-mode text files under <stage>/modules. The structure
copies the working regional cups of 701/3114 (Nordeste): master comp and
reg from a group template, knockout comp and reg from its knockout.
"""
import re
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import mkleague as M
from fl27_cupmode_big import PESDB, WORLD, comp_clubs, pesdb, reg_cids

GROUPS, SIZE, QUAL, KOCLUBS = 8, 6, 2, 16


def tiers(lines, tier):
    out = []
    for line in lines:
        m = re.match(r"league (\d+) .*country=204 .*tier=%d " % tier, line)
        if m:
            out.append(int(m.group(1)))
    return out


def slot_of(lines, reg):
    line = next(l for l in lines if l.startswith("league %d " % reg))
    return int(re.search(r"slot=(\d+)", line).group(1))


def main(argv):
    game = Path(argv[1])
    out = Path(argv[2])
    db = game / PESDB
    comp = bytearray(pesdb.wesys_unpack((db / "Competition.bin").read_bytes()))
    regs = bytearray(pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes()))
    ent = bytearray(pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes()))
    cids = reg_cids(bytes(regs))
    clubs = comp_clubs(bytes(ent))
    worlds = {}
    for name, path in (("modules", game / WORLD), ("fusion", db.parents[2] / "fl26world.txt")):
        raw = path.read_bytes()
        worlds[name] = [raw, raw.decode("utf-8").splitlines()]
    lines = worlds["modules"][1]
    t8, t9, t11 = tiers(lines, 8), tiers(lines, 9), tiers(lines, 11)
    if (len(t8), len(t9), len(t11)) != (8, 16, 46):
        raise ValueError("tier leagues: %d/%d/%d" % (len(t8), len(t9), len(t11)))
    cups = [
        ("EFL Trophy", "ENGL_EFLT", [e for p in range(1, 25) for e in ((365, p), (366, p))],
         [365, 366], 55, [58, 65, 72, 79, 86, 93, 100, 107, 114]),
        ("FA Trophy", "ENGL_FAT", [(r, p) for p in range(1, 7) for r in t8],
         t8, 105, [108, 115, 122, 129, 136, 143, 150, 157, 164]),
        ("FA Vase", "ENGL_VASE", [(r, p) for p in range(1, 4) for r in t9],
         t9, 150, [153, 160, 167, 174, 181, 188, 195, 202, 209]),
        ("FA National League System Cup", "ENGL_NLS",
         [(r, 1) for r in t11] + [(t11[0], 2), (t11[1], 2)],
         t11, 215, [218, 225, 232, 239, 246, 253, 260, 267, 274]),
    ]
    for _n, _c, entry, _r, _f, _d in cups:
        if len(entry) != GROUPS * SIZE:
            raise ValueError("field of %d" % len(entry))
    co = {M.comp_cid(comp, i): i for i in range(0, len(comp), M.COMP)}
    ro = {struct.unpack_from("<H", regs, i + 2)[0]: i for i in range(0, len(regs), M.REG)}
    used = set(cids)
    reserved = set()

    def free_reg():
        r = 36000
        while r in used or r in reserved:
            r += 1
        return r

    def master_reg():
        r = free_reg()
        for g in range(1, GROUPS + 1):
            reserved.add(r + 1024 * g)
        used.add(r)
        return r

    def ko_reg():
        r = free_reg()
        used.add(r)
        reserved.add(r)
        return r

    next_cid = max(cids.values()) + 1
    rowid = max(r[1] for r in struct.iter_unpack("<III", bytes(ent))) + 1
    tpl_mcomp = co[cids[1629]]
    tpl_mreg = ro[701]
    tpl_kocomp = co[cids[3114]]
    tpl_koreg = ro[3114]
    tpl_koteams = clubs[cids[3114]][:]
    cupmode, confmode, folders = [], [], []
    for name, code, entry, regs_, fill, days in cups:
        master, ko = master_reg(), ko_reg()
        mcid, kcid = next_cid, next_cid + 1
        next_cid += 2
        crow = comp[tpl_mcomp:tpl_mcomp + M.COMP]
        crow[M.CID_OFF], crow[M.CID_HI] = mcid & 255, mcid >> 8
        M.put(crow, M.CODE_OFF, code, M.COMP - M.CODE_OFF)
        comp += crow
        rrow = regs[tpl_mreg:tpl_mreg + M.REG]
        struct.pack_into("<HHH", rrow, 0, 0, master, 0)
        rrow[M.R_TEAMS] = (rrow[M.R_TEAMS] & ~0x3f) | (GROUPS * SIZE)
        rrow[0x10] = (rrow[0x10] & ~0x1f) | GROUPS
        M.put_names(rrow, 0, name)
        rrow[M.R_CID], rrow[M.R_CID_HI] = mcid & 255, mcid >> 8
        regs += rrow
        cids[master] = mcid
        crow = comp[tpl_kocomp:tpl_kocomp + M.COMP]
        crow[M.CID_OFF], crow[M.CID_HI] = kcid & 255, kcid >> 8
        M.put(crow, M.CODE_OFF, code + "_KO", M.COMP - M.CODE_OFF)
        comp += crow
        rrow = regs[tpl_koreg:tpl_koreg + M.REG]
        struct.pack_into("<HHH", rrow, 0, 0, ko, 0)
        rrow[M.R_TEAMS] = (rrow[M.R_TEAMS] & ~0x3f) | KOCLUBS
        M.put_names(rrow, 0, name)
        rrow[M.R_CID], rrow[M.R_CID_HI] = kcid & 255, kcid >> 8
        regs += rrow
        cids[ko] = kcid
        taken = set()
        field = []
        for reg, pos in entry:
            lst = clubs[cids[reg]]
            pick = next(t for t in lst[pos - 1:] + lst if t not in taken)
            taken.add(pick)
            field.append(pick)
            ent += pesdb.entry_pack(pick, rowid, mcid, len(field))
            rowid += 1
        clubs[mcid] = field
        for s, team in enumerate(tpl_koteams, 1):
            ent += pesdb.entry_pack(team, rowid, kcid, s)
            rowid += 1
        clubs[kcid] = tpl_koteams
        cline = ("ccup %d ko=%d groups=%d group_size=%d qual=%d entry=%s fill=%d national=1 days=%s name=%s"
                 % (master, ko, GROUPS, SIZE, QUAL,
                    ",".join("%d:%d" % e for e in entry), fill,
                    ",".join(map(str, days)), name))
        for _raw, wl in worlds.values():
            wl.append(cline)
        cupmode.append("cup %d %d 9 10 8 %d" % (master, ko, mcid))
        confmode.append("%d 0 %s" % (mcid, ",".join(str(slot_of(lines, r)) for r in regs_)))
        folders.append("folder Nacional|Inglaterra|Mayores|Copa|%d|%d|%s" % (ko, master, name))
        print(name, "master", master, "ko", ko, "cids", mcid, kcid, "field", len(field))
    if reg_cids(bytes(regs)) != cids or comp_clubs(bytes(ent)) != clubs:
        raise ValueError("round-trip failed")
    for name, (raw, wl) in worlds.items():
        sep = "\r\n" if b"\r\n" in raw else "\n"
        folder = out / name
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "fl26world.txt").write_bytes((sep.join(wl) + sep).encode("utf-8"))
    folder = out / "pesdb"
    folder.mkdir(parents=True, exist_ok=True)
    for name, data in (("Competition.bin", comp), ("CompetitionRegulation.bin", regs), ("CompetitionEntry.bin", ent)):
        (folder / name).write_bytes(pesdb.wesys_pack(bytes(data)))
    mods = out / "modules"
    for fname, extra in (("fl26cupmode.txt", cupmode), ("fl26cupconf.txt", confmode), ("fl26cupfolders.txt", folders)):
        raw = (game / WORLD).parent.joinpath(fname).read_bytes()
        sep = "\r\n" if b"\r\n" in raw else "\n"
        text = raw.decode("utf-8").rstrip("\r\n") + sep + sep.join(extra) + sep
        (mods / fname).write_bytes(text.encode("utf-8"))
    print("cups ok; comps", len(comp) // M.COMP, "regs", len(regs) // M.REG)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))