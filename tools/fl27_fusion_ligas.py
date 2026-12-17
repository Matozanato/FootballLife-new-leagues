"""Merge two copies of the same league: the kept one stays, the dropped one goes.

    python tools/fl27_fusion_ligas.py --root <livecpk world> [--apply]

The fused FL27 world has some leagues twice, built from two packs with a copy of every club in each.
For every pair in MERGES the kept league (the Gigapack's, whose clubs have the pack's crests and kits)
stays. Each club of the dropped league is matched by name to its twin in the kept one; wherever the
copy plays elsewhere (cups, other competitions) the twin takes its place. Then the dropped league's
Competition, CompetitionRegulation and CompetitionEntry rows go, with its own world lines; above=,
cuptop=, cuplow= and entry= references move to the kept league, and its cup= link too when the kept
one has none. Its menu slot is freed. Backs up before writing; a second run finds nothing to do.
"""

import argparse
import collections
import re
import shutil
import sys
import time
import unicodedata
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mkleague as M
import pesdb

M.CID_WIDE = True

# kept regulation id: (dropped regulation id, new name of the kept one or None)
MERGES = {
    1345: (1352, "Liga 1 Peru"),
    389: (1361, None),
    390: (1362, None),
    391: (1363, None),
    417: (1365, None),
    418: (1366, None),
}
OWN_LINES = {"league", "rcal", "cupdays", "ghome", "lphase", "uefa", "gborder", "lpname", "dates", "july"}
CUP_KEYS = ("cup", "cupall", "cuptop", "cuplow", "cupn")
NOISE = {"club", "fc", "cf", "cd", "c", "d", "sc", "ac", "as", "ss", "us", "ssd", "asd", "sa", "s", "a",
         "fbc", "football", "futbol", "calcio", "deportivo", "sport", "sporting", "atletico", "de", "del",
         "la", "el", "1913", "1919", "1909", "srl", "spa"}
T_EN = 0x170


def u32(b, o):
    return int.from_bytes(b[o:o + 4], "little")


def words(name):
    s = unicodedata.normalize("NFKD", name.lower())
    s = "".join(ch for ch in s if not unicodedata.combining(ch))
    return {w for w in re.findall(r"[a-z0-9]+", s) if w not in NOISE} or set(re.findall(r"[a-z0-9]+", s))


def twins(drop, keep, name):
    """one-to-one by the share of name words in common, best pairs first"""
    scored = []
    for d in drop:
        for k in keep:
            a, b = words(name(d)), words(name(k))
            score = len(a & b) / max(1, min(len(a), len(b)))
            if score >= 0.5:
                scored.append((-score, -len(a & b) / len(a | b), d, k))
    out, used = {}, set()
    for _s, _j, d, k in sorted(scored):
        if d not in out and k not in used:
            out[d] = k
            used.add(k)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", required=True)
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--pairs", help="keep:drop,... instead of MERGES (regulation ids of league lines)")
    a = ap.parse_args()
    merges = MERGES
    if a.pairs:
        merges = {int(k): (int(d), None) for k, d in (p.split(":") for p in a.pairs.split(","))}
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

    team_at = {u32(team, o + 8): o for o in range(0, len(team), 1532)}

    def name(t):
        o = team_at.get(t)
        return pesdb.cstr(bytes(team[o + T_EN:o + T_EN + 70])) if o is not None else ""

    league = {}
    for l in lines:
        if l.startswith("league "):
            league[int(l.split()[1])] = dict(re.findall(r"(\w+)=(\S+)", l.split(" name=", 1)[0]))
    rows = [bytes(ents[o:o + M.ENT]) for o in range(0, len(ents), M.ENT)]
    parsed = [pesdb.entry_rows(r)[0] for r in rows]
    members = collections.defaultdict(list)
    for r in parsed:
        members[r["comp"]].append(r["team"])

    drop_cids, drop_slots, swaps, todo = set(), set(), {}, []
    for keep, (drop, rename) in merges.items():
        if drop not in league or keep not in league:
            print("ya hecha o sin liga: %d <- %d" % (keep, drop))
            continue
        kc, dc = int(league[keep]["cid"]), int(league[drop]["cid"])
        tw = twins(members[dc], members[kc], name)
        print("%s (%d) <- %s (%d): %d de %d clubes con gemelo"
              % (rename or "rid %d" % keep, kc, "rid %d" % drop, dc, len(tw), len(members[dc])))
        for d in members[dc]:
            print("   %-34s -> %s" % (name(d), name(tw[d]) if d in tw else "(sin gemelo: deja la liga)"))
        drop_cids.add(dc)
        drop_slots.add(league[drop]["slot"])
        swaps.update(tw)
        todo.append((keep, drop, rename))
    if not todo:
        return

    out_rows, moved = [], 0
    for r, p in zip(rows, parsed):
        if p["comp"] in drop_cids:
            continue
        t = swaps.get(p["team"])
        if t is not None and t not in members[p["comp"]]:
            r = pesdb.entry_pack(t, p["rowid"], p["comp"], p["slot"])
            members[p["comp"]].append(t)
            moved += 1
        out_rows.append(r)
    new_ents = b"".join(out_rows)
    new_comp = b"".join(bytes(comp[o:o + M.COMP]) for o in range(0, len(comp), M.COMP)
                        if M.comp_cid(comp, o) not in drop_cids)
    new_regs = b"".join(bytes(regs[o:o + M.REG]) for o in range(0, len(regs), M.REG)
                        if M.reg_cid(regs, o) not in drop_cids)
    print("inscripciones pasadas al gemelo: %d; filas quitadas: entradas %d, competiciones %d, regulaciones %d"
          % (moved, len(rows) - len(out_rows), (len(comp) - len(new_comp)) // M.COMP, (len(regs) - len(new_regs)) // M.REG))

    drop_of = {d: k for k, d, _r in todo}
    out = []
    for l in lines:
        parts = l.split(" ")
        kind = parts[0]
        if kind in OWN_LINES and len(parts) > 1 and parts[1].isdigit() and int(parts[1]) in drop_of:
            continue
        if kind == "sline" and len(parts) > 2 and parts[2].isdigit() and int(parts[2]) in drop_of:
            continue
        if kind in ("confgroups", "confsub", "confctryemb"):
            for j, part in enumerate(parts):
                key, eq, items = part.partition("=")
                if eq and key in ("slots", "countries", "slotemb"):
                    parts[j] = key + "=" + ",".join(x for x in items.split(",") if x and x.split(":")[0] not in drop_slots)
            l = " ".join(parts)
        for d, k in drop_of.items():
            l = re.sub(r"\b(above|cuptop|cuplow)=%d\b" % d, r"\g<1>=%d" % k, l)
            if kind in ("ccup", "lpre", "poff", "split", "gset"):
                l = re.sub(r"(?<=[=,])%d:(\d+)" % d, r"%d:\1" % k, l)
        out.append(l)
    lines = out
    for keep, drop, rename in todo:
        i = next(j for j, l in enumerate(lines) if l.startswith("league %d " % keep))
        head, nm = lines[i].split(" name=", 1)
        kd = dict(re.findall(r"(\w+)=(\S+)", head))
        old = next((l for l in before.decode("utf-8-sig").splitlines() if l.startswith("league %d " % drop)), "")
        dd = dict(re.findall(r"(\w+)=(\S+)", old.split(" name=", 1)[0]))
        if "cup" not in kd and "cup" in dd:
            for key in CUP_KEYS:
                if key in dd:
                    v = str(keep) if dd[key] == str(drop) else dd[key]
                    head += " %s=%s" % (key, v)
            head = re.sub(r"\bdemote=\d+", "demote=%s" % dd.get("demote", kd.get("demote", "0")), head)
        lines[i] = head + " name=" + (rename or nm)
        if rename:
            o = next(o for o in range(0, len(new_regs), M.REG) if M.reg_cid(new_regs, o) == int(kd["cid"]))
            g = bytearray(new_regs[o:o + M.REG])
            M.put_names(g, 0, rename)
            new_regs = new_regs[:o] + bytes(g) + new_regs[o + M.REG:]

    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return
    bak = Path("D:/FL27-backups/fusion-ligas-" + time.strftime("%Y%m%d-%H%M%S"))
    bak.mkdir(parents=True)
    for n in names:
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    shutil.copy2(wf, bak / "fl26world.txt")
    if module_wf.exists():
        shutil.copy2(module_wf, bak / "modules-fl26world.txt")
    data = {"Competition": new_comp, "CompetitionRegulation": new_regs, "CompetitionEntry": new_ents}
    for n, b in data.items():
        p = pesdb.wesys_pack(b, packed[n][:3])
        if pesdb.wesys_unpack(p) != b:
            raise SystemExit("%s no sobrevive el empaquetado" % n)
        (db / (n + ".bin")).write_bytes(p)
    text = (eol.join(lines) + eol).encode("utf-8-sig" if bom else "utf-8")
    wf.write_bytes(text)
    if module_wf.exists():
        module_wf.write_bytes(text)
    print("escrito. respaldo:", bak)


if __name__ == "__main__":
    main()
