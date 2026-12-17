"""Convierte las selecciones mayores de Oceania, No-FIFA, CONIFA, Regionales y WUFA en listas nativas.

    python tools/fl27_selection_lists.py [--world <livecpk world>] [--apply]

Grupos 6 Oceania, 7 No-FIFA, 8 CONIFA, 9 Regionales e históricas y 13 WUFA tenían una
competición de un equipo por selección (151 ligas de un equipo, una fila de competición por
selección en Select Team y en Competition Info).  Este script:

- escribe la línea nueva confteams <grupo>:<ids>|<grupo>:<ids>|... con los equipos de cada
  grupo, en el orden de sus slots;
- quita las 151 líneas league, sus 151 slots de confgroups slots/countries, del kickorder y
  del order/regions la región que queda sin ligas;
- borra (pone a cero) las filas Competition y CompetitionRegulation de esas 151 competiciones
  y elimina sus filas CompetitionEntry;
- deja intactos los equipos, Country.bin, nationals (las 200 selecciones FIFA nativas), las
  copas, Clubes No-FIFA, Sub y Classics.

El DLL fl26confgroups (fl26_confgroups_team) lee confteams y dibuja cada grupo como una fila
de lista de equipos al estilo de las selecciones nativas: al entrar salen directamente las
selecciones del grupo, sin filas de ligas de un equipo y sin competiciones en Competition Info.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_cup_parents as C
import mkleague as M
import pesdb

DEFAULT_WORLD = Path(
    r"D:/SP Football Life 2027 - copia (2)/SiderAddons/livecpk/_FL26Fusion"
)
BACKUP_ROOT = Path(r"D:/FL27-backups")
GROUPS = {
    6: "Oceania",
    7: "No-FIFA",
    8: "CONIFA",
    9: "Regionales e históricas",
    13: "WUFA",
}
EXPECTED = {6: 11, 7: 32, 8: 91, 9: 14, 13: 4}
TABLES = ("Competition", "CompetitionRegulation", "CompetitionEntry")


def world_files(world):
    files = [world / "fl26world.txt"]
    mod = world.parent.parent / "modules" / "fl26world.txt"
    if mod.exists() and mod.resolve() != files[0].resolve():
        files.append(mod)
    return files


def read_world(path):
    raw = path.read_bytes()
    bom = raw.startswith(b"\xef\xbb\xbf")
    text = raw.decode("utf-8-sig")
    eol = "\r\n" if "\r\n" in text else "\n"
    return text.splitlines(), bom, eol


def write_world(path, lines, bom, eol):
    data = ("\ufeff" if bom else "") + eol.join(lines) + eol
    path.write_bytes(data.encode("utf-8"))


def field(line, key):
    m = re.search(r"\b%s=(\S*)" % key, line)
    return m.group(1) if m else ""


def pairs(text):
    return {int(a): int(b) for a, b in re.findall(r"(\d+):(\d+)", text or "")}


def parse_confgroups(line):
    head, _, rest = line.partition(" ")
    assert head == "confgroups", line[:40]
    out, order = {}, []
    for tok in rest.split():
        k, _, v = tok.partition("=")
        order.append((k, v))
        if k in ("slots", "regions", "countries"):
            out[k] = pairs(v)
    return out, order


def render_confgroups(order, current):
    toks = []
    for k, v in order:
        if k in current:
            v = ",".join("%d:%d" % kv for kv in sorted(current[k].items()))
        toks.append(k + "=" + v)
    return "confgroups " + " ".join(toks)


def parse_confteams(lines):
    out = {}
    for l in lines:
        if not l.startswith("confteams "):
            continue
        for body in l.split(None, 1)[1].split("|"):
            if not body:
                continue
            g, _, ids = body.partition(":")
            out.setdefault(int(g), []).extend(int(x) for x in ids.split(",") if x)
    return out


def load_tables(db):
    raw, headers = {}, {}
    for name in TABLES:
        p = db / (name + ".bin")
        headers[name] = p.read_bytes()[:3]
        raw[name] = bytearray(pesdb.wesys_unpack(p.read_bytes()))
    return raw, headers


def check_not_yet_applied(lines):
    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    cg, _order = parse_confgroups(lines[ci])
    sel_slots = sorted(s for s, g in cg["slots"].items() if g in GROUPS)
    has_teams = any(l.startswith("confteams ") for l in lines)
    if has_teams and not sel_slots:
        return "already", ci, cg
    if has_teams or any(l.startswith("confteams ") for l in lines):
        raise SystemExit(
            "estado mixto: ya hay confteams pero quedan slots de selecciones o al revés"
        )
    if not sel_slots:
        raise SystemExit("no hay slots de los grupos %s en confgroups" % sorted(GROUPS))
    return "apply", ci, cg


def plan_world(world):
    lines, bom, eol = read_world(world / "fl26world.txt")
    state, ci, cg = check_not_yet_applied(lines)
    if state == "already":
        return {"state": "already"}
    db = world / "common/etc/pesdb"
    raw, headers = load_tables(db)
    comp, regs, ents = (
        raw["Competition"],
        raw["CompetitionRegulation"],
        raw["CompetitionEntry"],
    )
    entries = pesdb.entry_rows(ents)
    teams = pesdb.team_rows(pesdb.load("Team", db))
    M.CID_WIDE = True

    slots = cg["slots"]
    sel_slots = {s for s, g in slots.items() if g in GROUPS}
    leagues = []
    for i, l in enumerate(lines):
        if not l.startswith("league "):
            continue
        slot = int(field(l, "slot") or -1)
        if slot not in sel_slots:
            continue
        if "clubs=1 " not in l or "kickoff=166 " not in l or "tier=0 " not in l:
            raise SystemExit(
                "liga de selección inesperada en slot %d: %s" % (slot, l[:140])
            )
        if re.search(r"(?i) name=.* sub-\d+$", l):
            raise SystemExit("liga juvenil en slot de selección %d" % slot)
        leagues.append(
            {
                "i": i,
                "slot": slot,
                "group": slots[slot],
                "rid": int(l.split()[1]),
                "cid": int(field(l, "cid")),
                "region": int(field(l, "region")),
                "name": l.rsplit("name=", 1)[1],
                "line": l,
            }
        )
    leagues.sort(key=lambda d: d["slot"])
    found_slots = {d["slot"] for d in leagues}
    if found_slots != sel_slots:
        raise SystemExit("slots sin league: %s" % sorted(sel_slots - found_slots))
    counts = {}
    by_group = {}
    seen_teams = set()
    removed_cids = set()
    for d in leagues:
        rows = [r for r in entries if r["comp"] == d["cid"] and r["team"] != 0xFFFFFFFF]
        if len(rows) != 1:
            raise SystemExit(
                "competición %d (%s): %d entradas" % (d["cid"], d["name"], len(rows))
            )
        tid = rows[0]["team"]
        if tid in seen_teams:
            raise SystemExit("equipo %d repetido en dos grupos" % tid)
        seen_teams.add(tid)
        if tid not in teams:
            raise SystemExit("equipo %d no está en Team.bin" % tid)
        if not (teams[tid]["raw"][0x53] & 0x80):
            raise SystemExit(
                "equipo %d (%s) no es selección nacional" % (tid, teams[tid]["name"])
            )
        by_group.setdefault(d["group"], []).append(tid)
        counts[d["group"]] = counts.get(d["group"], 0) + 1
        removed_cids.add(d["cid"])
    native_ids = set()
    for l in lines:
        if l.startswith("nationals "):
            native_ids.update(int(x) for x in field(l, "teams").split(",") if x)
    dup = sorted(seen_teams & native_ids)
    if dup:
        raise SystemExit("selecciones duplicadas con nationals: %s" % dup[:10])
    if counts != EXPECTED or len(leagues) != sum(EXPECTED.values()):
        raise SystemExit("conteos inesperados: %s (%d ligas)" % (counts, len(leagues)))
    removed_rids = {d["rid"] for d in leagues}
    return {
        "state": "apply",
        "lines": lines,
        "bom": bom,
        "eol": eol,
        "db": db,
        "raw": raw,
        "headers": headers,
        "ci": ci,
        "cg": cg,
        "leagues": leagues,
        "removed_slots": sel_slots,
        "removed_cids": removed_cids,
        "removed_rids": removed_rids,
        "by_group": by_group,
        "counts": counts,
        "teams": teams,
        "entries_removed": sum(1 for r in entries if r["comp"] in removed_cids),
    }


def transform_lines(plan):
    lines = list(plan["lines"])
    removed_slots = plan["removed_slots"]
    removed_idx = {d["i"] for d in plan["leagues"]}
    removed_regions = {d["region"] for d in plan["leagues"]}
    kept = [l for i, l in enumerate(lines) if i not in removed_idx]
    remaining_regions = set()
    for l in kept:
        if l.startswith("league "):
            r = field(l, "region")
            if r:
                remaining_regions.add(int(r))
    dead_regions = removed_regions - remaining_regions

    ci = next(i for i, l in enumerate(kept) if l.startswith("confgroups "))
    cg, order = parse_confgroups(kept[ci])
    cg["slots"] = {s: g for s, g in cg["slots"].items() if s not in removed_slots}
    cg["countries"] = {
        s: c for s, c in cg.get("countries", {}).items() if s not in removed_slots
    }
    if "regions" in cg:
        cg["regions"] = {
            r: g for r, g in cg["regions"].items() if r not in dead_regions
        }
    kept[ci] = render_confgroups(order, cg)

    confteams = "confteams " + "|".join(
        "%d:%s" % (g, ",".join(map(str, plan["by_group"][g]))) for g in sorted(GROUPS)
    )
    kept = [l for l in kept if not l.startswith("confteams ")]
    cn = next((i for i, l in enumerate(kept) if l.startswith("confnames ")), ci)
    kept.insert(cn + 1, confteams)

    out = []
    for l in kept:
        if l.startswith("confsub "):
            head, _, body = l.partition(" ")
            prs = [
                (int(a), int(b))
                for a, b in re.findall(r"(\d+):(\d+)", body.partition("=")[2])
            ]
            prs = [p for p in prs if p[0] not in removed_slots]
            l = (
                head
                + " "
                + body.partition("=")[0]
                + "="
                + ",".join("%d:%d" % p for p in prs)
            )
        elif l.startswith("slotname "):
            if int(l.split()[1]) in removed_slots:
                continue
        elif l.startswith("kickorder "):
            head, _, body = l.partition(" ")
            prs = [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", body)]
            prs = [p for p in prs if p[0] not in removed_slots]
            l = head + " " + ",".join("%d:%d" % p for p in prs)
        elif l.startswith("order "):
            nums = [int(x) for x in l.split(None, 1)[1].split(",") if x]
            nums = [x for x in nums if x not in dead_regions]
            l = "order " + ",".join(map(str, nums))
        out.append(l)
    return out, dead_regions


def apply(world, plan):
    lines, dead_regions = transform_lines(plan)
    db = plan["db"]
    comp, regs, ents = (plan["raw"][n] for n in TABLES)
    removed_cids = plan["removed_cids"]
    zero_comp = zero_reg = 0
    for o in range(0, len(comp), M.COMP):
        if M.comp_cid(comp, o) in removed_cids:
            comp[o : o + M.COMP] = bytes(M.COMP)
            zero_comp += 1
    for o in range(0, len(regs), M.REG):
        if M.reg_cid(regs, o) in removed_cids:
            regs[o : o + M.REG] = bytes(M.REG)
            zero_reg += 1
    keep = bytearray()
    removed_ent = 0
    for o in range(0, len(ents), M.ENT):
        row = ents[o : o + M.ENT]
        r = pesdb.entry_rows(row)[0]
        if r["comp"] in removed_cids:
            removed_ent += 1
        else:
            keep += row
    if zero_comp != len(removed_cids) or zero_reg != len(removed_cids):
        raise SystemExit(
            "competiciones/regulaciones encontradas: %d/%d de %d"
            % (zero_comp, zero_reg, len(removed_cids))
        )
    if C.find_orphans(regs):
        raise SystemExit(
            "quedarían grupos de copa sin madre: tools/fl27_cup_parents.py"
        )
    ents[:] = keep
    packed = {
        n: pesdb.wesys_pack(bytes(plan["raw"][n]), plan["headers"][n]) for n in TABLES
    }
    for n in TABLES:
        if pesdb.wesys_unpack(packed[n]) != bytes(plan["raw"][n]):
            raise SystemExit("%s no sobrevive empaquetado" % n)

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = BACKUP_ROOT / ("selection-lists-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    for n in TABLES:
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    for wf in world_files(world):
        tag = "modules" if wf.parent.name == "modules" else "fusion"
        shutil.copy2(wf, bak / (tag + "-fl26world.txt"))
    for wf in world_files(world):
        write_world(wf, lines, plan["bom"], plan["eol"])
    for n in TABLES:
        (db / (n + ".bin")).write_bytes(packed[n])
    print("escrito; respaldo:", bak)
    print(
        "  ligas quitadas: %d | competiciones a cero: %d | regulaciones: %d | entradas: %d"
        % (len(plan["leagues"]), zero_comp, zero_reg, removed_ent)
    )
    for g in sorted(GROUPS):
        print("  grupo %2d %-24s %3d selecciones" % (g, GROUPS[g], plan["counts"][g]))
    print("  regiones sin ligas quitadas de confgroups/order:", sorted(dead_regions))
    return bak


def verify(world, removed_cids=None):
    files = world_files(world)
    for wf in files:
        lines, _bom, _eol = read_world(wf)
        ct = {}
        nlines = [l for l in lines if l.startswith("confteams ")]
        if len(nlines) != 1:
            raise AssertionError("%s: %d líneas confteams" % (wf, len(nlines)))
        for body in nlines[0].split(None, 1)[1].split("|"):
            g, _, ids = body.partition(":")
            ct[int(g)] = [int(x) for x in ids.split(",") if x]
        if sorted(ct) != sorted(GROUPS):
            raise AssertionError("confteams grupos %s" % sorted(ct))
        if {g: len(v) for g, v in ct.items()} != EXPECTED:
            raise AssertionError(
                "confteams conteos %s" % {g: len(v) for g, v in ct.items()}
            )
        flat = [x for v in ct.values() for x in v]
        if len(flat) != len(set(flat)):
            raise AssertionError("equipo repetido en confteams")
        native = set()
        for l in lines:
            if l.startswith("nationals "):
                native.update(int(x) for x in field(l, "teams").split(",") if x)
        if set(flat) & native:
            raise AssertionError("confteams se solapa con nationals")
        ci_line = next(l for l in lines if l.startswith("confgroups "))
        cg, _ = parse_confgroups(ci_line)
        bad = sorted(s for s, g in cg["slots"].items() if g in GROUPS)
        if bad:
            raise AssertionError(
                "quedan slots de selecciones en confgroups: %s" % bad[:10]
            )
        if "countries" in cg and any(s not in cg["slots"] for s in cg["countries"]):
            raise AssertionError("countries con slot que no está en slots")
        league_slots = set()
        senior = 0
        for l in lines:
            if not l.startswith("league "):
                continue
            slot = int(field(l, "slot"))
            league_slots.add(slot)
            if (
                "clubs=1 " in l
                and "kickoff=166 " in l
                and "tier=0 " in l
                and not re.search(r"(?i) name=.* sub-\d+$", l)
            ):
                senior += 1
        if senior:
            raise AssertionError("%d ligas de un equipo sénior quedan" % senior)
    db = world / "common/etc/pesdb"
    raw, _h = load_tables(db)
    comp, regs, ents = (
        raw["Competition"],
        raw["CompetitionRegulation"],
        raw["CompetitionEntry"],
    )
    zero_comp = sum(
        1 for o in range(0, len(comp), M.COMP) if not any(comp[o : o + M.COMP])
    )
    zero_reg = sum(
        1 for o in range(0, len(regs), M.REG) if not any(regs[o : o + M.REG])
    )
    if zero_comp < 4 + sum(EXPECTED.values()) or zero_reg < 4 + sum(EXPECTED.values()):
        raise AssertionError(
            "compañías/regulaciones a cero: %d/%d" % (zero_comp, zero_reg)
        )
    if removed_cids:
        teams = pesdb.team_rows(pesdb.load("Team", db))
        _ct = parse_confteams(read_world(files[0])[0])
        all_ids = {x for v in _ct.values() for x in v}
        for tid in all_ids:
            if tid not in teams:
                raise AssertionError("equipo %d sin fila Team.bin" % tid)
            if not (teams[tid]["raw"][0x53] & 0x80):
                raise AssertionError("equipo %d no nacional" % tid)
        if any(
            M.comp_cid(comp, o) in removed_cids for o in range(0, len(comp), M.COMP)
        ):
            raise AssertionError("competición quitada sigue en Competition.bin")
        if any(M.reg_cid(regs, o) in removed_cids for o in range(0, len(regs), M.REG)):
            raise AssertionError(
                "competición quitada sigue en CompetitionRegulation.bin"
            )
        if any(r["comp"] in removed_cids for r in pesdb.entry_rows(ents)):
            raise AssertionError("competición quitada sigue en CompetitionEntry.bin")
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--world", default=str(DEFAULT_WORLD))
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    world = Path(a.world)
    plan = plan_world(world)
    if plan["state"] == "already":
        print("ya aplicado; comprobando...")
        verify(world)
        print("OK")
        return 0
    print(
        "plan: %d ligas de un equipo -> %d listas de selecciones"
        % (len(plan["leagues"]), len(GROUPS))
    )
    for g in sorted(GROUPS):
        print("  grupo %2d %-24s %3d selecciones" % (g, GROUPS[g], plan["counts"][g]))
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return 0
    apply(world, plan)
    verify(world, plan["removed_cids"])
    print("verificado: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
