"""Superliga BetPlay U19 into the Supercopa Juvenil FCF Sub-20 groups.

    python tools/fl27_supercopa_juvenil.py --root <livecpk world> [--apply]

The Supercopa groups (built by fl27_ligas_newlife --custom) have invented youth sides; the U19 league
of the Gigapack has the real ones. In every group the U19 side of the same club takes the invented
side's place; the U19 league goes, its cup links move to group A, its emblem goes to every group,
and the groups are named Supercopa Juvenil FCF Sub-20 grupo A..F. Backs up before writing.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_fusion_ligas as F
import mkleague as M
import pesdb

M.CID_WIDE = True
U19 = 1834
GROUPS = re.compile(r"^Supercopa juvenil grupo ([A-F])$|^Supercopa Juvenil FCF Sub-20 grupo ([A-F])$")
TITLE = "Supercopa Juvenil FCF Sub-20 grupo %s"
TAG = re.compile(r"\s*\b(U19|U-19|Sub-20)\b\s*")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    wf = root / "fl26world.txt"
    module_wf = root.parent.parent / "modules/fl26world.txt"
    names = ("Team", "Competition", "CompetitionRegulation", "CompetitionEntry")
    packed = {n: (db / (n + ".bin")).read_bytes() for n in names}
    raw = {n: bytearray(pesdb.wesys_unpack(packed[n])) for n in names}
    team, comp, regs, ents = raw["Team"], raw["Competition"], raw["CompetitionRegulation"], raw["CompetitionEntry"]
    before = wf.read_bytes()
    bom = before[:3] == b"\xef\xbb\xbf"
    eol = "\r\n" if b"\r\n" in before else "\n"
    lines = before.decode("utf-8-sig").splitlines()
    team_at = {F.u32(team, o + 8): o for o in range(0, len(team), 1532)}

    def name(t):
        o = team_at.get(t)
        return pesdb.cstr(bytes(team[o + F.T_EN:o + F.T_EN + 70])) if o is not None else ""

    u19 = next((l for l in lines if l.startswith("league %d " % U19)), None)
    if u19 is None:
        print("ya hecha: no queda la liga %d" % U19)
        return
    ucid = int(re.search(r"\bcid=(\d+)", u19)[1])
    groups = {}
    for l in lines:
        if l.startswith("league "):
            m = GROUPS.match(l.split(" name=", 1)[1])
            if m:
                groups[int(re.search(r"\bcid=(\d+)", l)[1])] = (int(l.split()[1]), m[1] or m[2])
    rows = [pesdb.entry_rows(bytes(ents[o:o + M.ENT]))[0] for o in range(0, len(ents), M.ENT)]
    real = [r["team"] for r in rows if r["comp"] == ucid]
    invented = [r["team"] for r in rows if r["comp"] in groups]
    tw = F.twins(real, invented, lambda t: TAG.sub(" ", name(t)).strip())
    print("%d de %d clubes U19 con sitio en un grupo" % (len(tw), len(real)))
    for t in real:
        print("   %-34s -> %s" % (name(t), name(tw[t]) if t in tw else "(sin grupo)"))
    put = {v: k for k, v in tw.items()}
    out = []
    for r in rows:
        if r["comp"] == ucid:
            continue
        t = put.get(r["team"], r["team"]) if r["comp"] in groups else r["team"]
        out.append(pesdb.entry_pack(t, r["rowid"], r["comp"], r["slot"]))
    new_comp = b"".join(bytes(comp[o:o + M.COMP]) for o in range(0, len(comp), M.COMP) if M.comp_cid(comp, o) != ucid)
    g = bytearray(b"".join(bytes(regs[o:o + M.REG]) for o in range(0, len(regs), M.REG) if M.reg_cid(regs, o) != ucid))
    for o in range(0, len(g), M.REG):
        c = M.reg_cid(g, o)
        if c in groups:
            M.put_names(g, o, TITLE % groups[c][1])

    head = u19.split(" name=", 1)[0]
    uslot = re.search(r"\bslot=(\d+)", head)[1]
    links = " ".join(re.findall(r"\b(?:cup|scup|cupall|cuplow|cupn)=\S+", head))
    first = min(groups, key=lambda c: groups[c][1])
    new_lines = []
    for l in lines:
        kind = l.split(" ", 1)[0]
        if kind in F.OWN_LINES and l.split(" ")[1:2] == [str(U19)]:
            continue
        if kind in ("confgroups", "confsub", "confctryemb"):
            parts = l.split(" ")
            for j, part in enumerate(parts):
                key, eq, items = part.partition("=")
                if eq and key in ("slots", "countries", "slotemb"):
                    parts[j] = key + "=" + ",".join(x for x in items.split(",") if x and x.split(":")[0] != uslot)
            l = " ".join(parts)
        if l.startswith("league "):
            c = int(re.search(r"\bcid=(\d+)", l)[1])
            if c in groups:
                hd = l.split(" name=", 1)[0]
                if c == first and "cup=" not in hd:
                    hd += " %s cuptop=%d" % (links, groups[c][0])
                l = hd + " name=" + TITLE % groups[c][1]
        new_lines.append(l)
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return
    bak = Path("D:/FL27-backups/supercopa-juvenil-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    for n in names:
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    shutil.copy2(wf, bak / "fl26world.txt")
    if module_wf.exists():
        shutil.copy2(module_wf, bak / "modules-fl26world.txt")
    for n, b in (("Competition", new_comp), ("CompetitionRegulation", bytes(g)), ("CompetitionEntry", b"".join(out))):
        p = pesdb.wesys_pack(b, packed[n][:3])
        if pesdb.wesys_unpack(p) != b:
            raise SystemExit("%s no sobrevive el empaquetado" % n)
        (db / (n + ".bin")).write_bytes(p)
    symbol = root / "common/render/symbol"
    for p in symbol.glob("*/emb_%04d_*" % ucid):
        for c in groups:
            q = p.with_name(p.name.replace("emb_%04d_" % ucid, "emb_%04d_" % c, 1))
            if q.exists():
                shutil.copy2(q, bak / q.name)
            shutil.copy2(p, q)
    text = (eol.join(new_lines) + eol).encode("utf-8-sig" if bom else "utf-8")
    wf.write_bytes(text)
    if module_wf.exists():
        module_wf.write_bytes(text)
    print("escrito. respaldo:", bak)


if __name__ == "__main__":
    main()
