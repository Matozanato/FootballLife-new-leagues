"""Convierte las selecciones Sub (grupo 10) en listas nativas jerárquicas.

    python tools/fl27_sub_selection_lists.py [--world <livecpk world>] [--apply]

El grupo 10 Selecciones Sub tenía 852 ligas de un equipo (213 países x 4 categorías:
Sub-15, Sub-17, Sub-20 y Sub-23), una competición por selección en 852 slots.  En Select
Team se mostraban como filas de liga de un equipo dentro de continente -> categoría.
Este script:

- escribe una línea nueva confsubteams 10:<continente>:<carpeta>:<ids> por cada una de
  las 24 listas (6 continentes x 4 categorías), en el orden de sus antiguos slots;
- quita las 852 líneas league, sus slots y países de confgroups, sus pares de confsub y
  kickorder; conserva confsubnames (nombres/emblemas de las categorías Sub-15..23);
- pone a cero las 852 filas Competition y CompetitionRegulation y borra sus 852 filas
  CompetitionEntry;
- no toca equipos, Country.bin, nationals (200 selecciones FIFA nativas), confteams
  (Oceania, No-FIFA, CONIFA, Regionales, WUFA), Clubes No-FIFA, Classics ni copas.

El DLL fl26confgroups (fl26_confgroups_team_at) lee confsubteams y dibuja cada
continente y cada categoría como filas de lista de equipos nativas: Confirm en una
categoría abre directamente sus selecciones, sin ligas de un equipo ni competiciones en
Competition Info.
"""

import argparse
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_selection_lists as S
import mkleague as M
import pesdb

DEFAULT_WORLD = S.DEFAULT_WORLD
BACKUP_ROOT = Path(r"D:/FL27-backups")
GROUP = 10
CATEGORIES = {"Sub-15", "Sub-17", "Sub-20", "Sub-23"}
EXPECTED_TEAMS = 852
EXPECTED_LISTS = 24


def check_state(lines):
    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    cg, _order = S.parse_confgroups(lines[ci])
    sub_slots = sorted(s for s, g in cg["slots"].items() if g == GROUP)
    has = any(l.startswith("confsubteams ") for l in lines)
    if has and not sub_slots:
        return "already", ci, cg
    if has or any(l.startswith("confsubteams ") for l in lines):
        raise SystemExit(
            "estado mixto: ya hay confsubteams pero quedan slots del grupo 10 o al revés"
        )
    if not sub_slots:
        raise SystemExit("no hay slots del grupo 10 en confgroups")
    return "apply", ci, cg


def parse_subnames(lines):
    line = next(l for l in lines if l.startswith("confsubnames "))
    out = {}
    for fo, pa, cid, nm in re.findall(
        r"(\d+):(\d+):(\d+):([^|]+)", line.split(" ", 1)[1]
    ):
        out[int(fo)] = (int(pa), int(cid), nm.strip())
    return out


def parse_submap(lines):
    line = next((l for l in lines if l.startswith("confsub ")), None)
    if not line:
        return {}
    body = line.split("slots=", 1)[1] if "slots=" in line else ""
    return {int(a): int(b) for a, b in re.findall(r"(\d+):(\d+)", body)}


def parse_confsubteams(lines):
    segs = []
    for l in lines:
        if not l.startswith("confsubteams "):
            continue
        for g, c, f, ids in re.findall(
            r"(\d+):(\d+):(\d+):([\d,]+)", l.split(None, 1)[1]
        ):
            segs.append((int(g), int(c), int(f), [int(x) for x in ids.split(",") if x]))
    return segs


def plan_world(world):
    lines, bom, eol = S.read_world(world / "fl26world.txt")
    state, ci, cg = check_state(lines)
    if state == "already":
        return {"state": "already"}
    db = world / "common/etc/pesdb"
    raw, headers = S.load_tables(db)
    comp, regs, ents = (
        raw["Competition"],
        raw["CompetitionRegulation"],
        raw["CompetitionEntry"],
    )
    entries = pesdb.entry_rows(ents)
    teams = pesdb.team_rows(pesdb.load("Team", db))
    subnames = parse_subnames(lines)
    submap = parse_submap(lines)
    M.CID_WIDE = True

    slots = cg["slots"]
    countries = cg.get("countries", {})
    sub_slots = sorted(s for s, g in slots.items() if g == GROUP)
    if len(sub_slots) != EXPECTED_TEAMS:
        raise SystemExit(
            "se esperaban %d slots del grupo 10, hay %d"
            % (EXPECTED_TEAMS, len(sub_slots))
        )
    sub_slots_set = set(sub_slots)
    leagues = []
    by_slot = {}
    for i, l in enumerate(lines):
        if not l.startswith("league "):
            continue
        m = re.search(r"\bslot=(\d+)\b", l)
        if not m or int(m.group(1)) not in sub_slots_set:
            continue
        slot = int(m.group(1))
        if "clubs=1 " not in l or "kickoff=166 " not in l or "tier=0 " not in l:
            raise SystemExit("liga Sub inesperada en slot %d: %s" % (slot, l[:140]))
        nm = l.rsplit("name=", 1)[1]
        if not re.search(r" Sub-(15|17|20|23)$", nm):
            raise SystemExit("nombre inesperado en slot %d: %s" % (slot, nm))
        d = {
            "i": i,
            "slot": slot,
            "rid": int(l.split()[1]),
            "cid": int(S.field(l, "cid")),
            "region": int(S.field(l, "region")),
            "name": nm,
        }
        leagues.append(d)
        by_slot[slot] = d
    if len(leagues) != EXPECTED_TEAMS or len(by_slot) != EXPECTED_TEAMS:
        raise SystemExit(
            "líneas league del grupo 10: %d (esperadas %d)"
            % (len(leagues), EXPECTED_TEAMS)
        )

    order_keys = []
    lists = {}
    seen_teams = set()
    removed_cids = set()
    removed_rids = set()
    counts_by_country = {}
    for slot in sub_slots:
        d = by_slot[slot]
        c = countries.get(slot)
        f = submap.get(slot)
        if c is None or f is None:
            raise SystemExit(
                "slot %d sin continente o carpeta (country=%s folder=%s)" % (slot, c, f)
            )
        if c not in (307, 308, 309, 310, 314, 315):
            raise SystemExit("slot %d con continente inesperado %s" % (slot, c))
        if f not in subnames:
            raise SystemExit(
                "slot %d: carpeta %d sin nombre en confsubnames" % (slot, f)
            )
        parent, cid_emb, cat = subnames[f]
        if parent != 0 or cat not in CATEGORIES:
            raise SystemExit(
                "carpeta Sub inesperada %d: parent=%d cid=%d nombre=%s"
                % (f, parent, cid_emb, cat)
            )
        rows = [r for r in entries if r["comp"] == d["cid"] and r["team"] != 0xFFFFFFFF]
        if len(rows) != 1:
            raise SystemExit(
                "competición %d (%s): %d entradas" % (d["cid"], d["name"], len(rows))
            )
        tid = rows[0]["team"]
        if tid in seen_teams:
            raise SystemExit("equipo %d repetido en Sub" % tid)
        seen_teams.add(tid)
        if tid not in teams:
            raise SystemExit("equipo %d no está en Team.bin" % tid)
        if not (teams[tid]["raw"][0x53] & 0x80):
            raise SystemExit(
                "equipo %d (%s) no es selección nacional" % (tid, teams[tid]["name"])
            )
        key = (c, f)
        if key not in lists:
            lists[key] = []
            order_keys.append(key)
        lists[key].append(tid)
        counts_by_country[c] = counts_by_country.get(c, 0) + 1
        removed_cids.add(d["cid"])
        removed_rids.add(d["rid"])

    if len(order_keys) != EXPECTED_LISTS or len(seen_teams) != EXPECTED_TEAMS:
        raise SystemExit(
            "listas Sub %d (esperadas %d), equipos %d (esperados %d)"
            % (len(order_keys), EXPECTED_LISTS, len(seen_teams), EXPECTED_TEAMS)
        )
    for c in counts_by_country:
        fs = [f for (cc, f) in order_keys if cc == c]
        if len(fs) != 4 or {subnames[f][2] for f in fs} != CATEGORIES:
            raise SystemExit(
                "continente %d: %d carpetas o categorías incompletas" % (c, len(fs))
            )
    max_list = max(len(v) for v in lists.values())
    if max_list > 255:
        raise SystemExit("lista Sub de %d equipos demasiado grande" % max_list)
    if any(l.startswith("confteams ") for l in lines):
        senior_line = next(l for l in lines if l.startswith("confteams "))
        senior = {
            int(x)
            for body in senior_line.split(None, 1)[1].split("|")
            for x in body.partition(":")[2].split(",")
            if x
        }
        if seen_teams & senior:
            raise SystemExit(
                "equipos Sub repetidos en confteams: %s"
                % sorted(seen_teams & senior)[:10]
            )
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
        "removed_slots": sub_slots_set,
        "removed_cids": removed_cids,
        "removed_rids": removed_rids,
        "order_keys": order_keys,
        "lists": lists,
        "subnames": subnames,
        "counts_by_country": counts_by_country,
        "teams": teams,
    }


def transform_lines(plan):
    lines = plan["lines"]
    removed_slots = plan["removed_slots"]
    removed_idx = {d["i"] for d in plan["leagues"]}
    removed_regions = {d["region"] for d in plan["leagues"]}
    kept = [l for i, l in enumerate(lines) if i not in removed_idx]
    remaining_regions = set()
    for l in kept:
        if l.startswith("league "):
            r = S.field(l, "region")
            if r:
                remaining_regions.add(int(r))
    dead_regions = removed_regions - remaining_regions

    ci = next(i for i, l in enumerate(kept) if l.startswith("confgroups "))
    cg, order = S.parse_confgroups(kept[ci])
    cg["slots"] = {s: g for s, g in cg["slots"].items() if s not in removed_slots}
    cg["countries"] = {
        s: c for s, c in cg.get("countries", {}).items() if s not in removed_slots
    }
    if "regions" in cg:
        cg["regions"] = {
            r: g for r, g in cg["regions"].items() if r not in dead_regions
        }
    kept[ci] = S.render_confgroups(order, cg)

    subs = [
        "confsubteams %d:%d:%d:%s"
        % (GROUP, c, f, ",".join(map(str, plan["lists"][(c, f)])))
        for (c, f) in plan["order_keys"]
    ]
    kept = [l for l in kept if not l.startswith("confsubteams ")]
    csi = next(i for i, l in enumerate(kept) if l.startswith("confsubnames "))
    kept[csi + 1 : csi + 1] = subs

    out = []
    for l in kept:
        if l.startswith("confsub "):
            head, _, body = l.partition(" ")
            prefix, _, val = body.partition("=")
            prs = [(int(a), int(b)) for a, b in re.findall(r"(\d+):(\d+)", val)]
            prs = [p for p in prs if p[0] not in removed_slots]
            l = head + " " + prefix + "=" + ",".join("%d:%d" % p for p in prs)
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
    comp, regs, ents = (plan["raw"][n] for n in S.TABLES)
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
    if (
        zero_comp != len(removed_cids)
        or zero_reg != len(removed_cids)
        or removed_ent != len(removed_cids)
    ):
        raise SystemExit(
            "encontrados comp/reg/ent %d/%d/%d de %d"
            % (zero_comp, zero_reg, removed_ent, len(removed_cids))
        )
    ents[:] = keep
    packed = {
        n: pesdb.wesys_pack(bytes(plan["raw"][n]), plan["headers"][n]) for n in S.TABLES
    }
    for n in S.TABLES:
        if pesdb.wesys_unpack(packed[n]) != bytes(plan["raw"][n]):
            raise SystemExit("%s no sobrevive empaquetado" % n)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = BACKUP_ROOT / ("sub-selection-lists-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    for n in S.TABLES:
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    for wf in S.world_files(world):
        tag = "modules" if wf.parent.name == "modules" else "fusion"
        shutil.copy2(wf, bak / (tag + "-fl26world.txt"))
    for wf in S.world_files(world):
        S.write_world(wf, lines, plan["bom"], plan["eol"])
    for n in S.TABLES:
        (db / (n + ".bin")).write_bytes(packed[n])
    print("escrito; respaldo:", bak)
    print(
        "  ligas quitadas: %d | competiciones a cero: %d | regulaciones: %d | entradas: %d"
        % (len(plan["leagues"]), zero_comp, zero_reg, removed_ent)
    )
    for c, f in plan["order_keys"]:
        print(
            "  continente %3d %-7s %-7s %2d selecciones"
            % (c, plan["subnames"][f][2], f, len(plan["lists"][(c, f)]))
        )
    print("  regiones sin ligas quitadas:", sorted(dead_regions))
    return bak


def verify(world, removed_cids=None):
    S.verify(world)
    files = S.world_files(world)
    lines, _bom, _eol = S.read_world(files[0])
    if len(files) == 2:
        assert files[0].read_bytes() == files[1].read_bytes(), (
            "las dos copias del mundo difieren"
        )
    assert sum(1 for l in lines if l.startswith("confsubteams ")) == EXPECTED_LISTS
    segs = parse_confsubteams(lines)
    assert len(segs) == EXPECTED_LISTS, len(segs)
    assert all(g == GROUP for g, _c, _f, _ids in segs), "confsubteams de otro grupo"
    assert sum(len(ids) for _g, _c, _f, ids in segs) == EXPECTED_TEAMS
    flat = [x for _g, _c, _f, ids in segs for x in ids]
    assert len(flat) == len(set(flat)), "equipo Sub repetido"
    subnames = parse_subnames(lines)
    byc = {}
    folders = set()
    for g, c, f, ids in segs:
        assert c in (307, 308, 309, 310, 314, 315), c
        assert f in subnames, f
        parent, cid_emb, cat = subnames[f]
        assert parent == 0 and cat in CATEGORIES and 9912 <= cid_emb <= 9915, (
            f,
            subnames[f],
        )
        assert ids
        byc.setdefault(c, []).append((f, ids))
        folders.add(f)
    assert len(byc) == 6 and all(len(v) == 4 for v in byc.values()), {
        c: len(v) for c, v in byc.items()
    }
    for c, v in byc.items():
        assert {subnames[f][2] for f, _ids in v} == CATEGORIES, c
    db = world / "common/etc/pesdb"
    teams = pesdb.team_rows(pesdb.load("Team", db))
    for tid in flat:
        assert tid in teams, tid
        assert teams[tid]["raw"][0x53] & 0x80, (tid, teams[tid]["name"])
    senior = S.parse_confteams(lines)
    senior_ids = {x for v in senior.values() for x in v}
    assert not (senior_ids & set(flat)), (
        "equipo repetido entre confteams y confsubteams"
    )
    ci = next(l for l in lines if l.startswith("confgroups "))
    cg, _order = S.parse_confgroups(ci)
    assert GROUP not in cg["slots"].values(), "quedan slots del grupo 10 en confgroups"
    if "countries" in cg:
        assert set(cg["countries"]) <= set(cg["slots"]), (
            "countries con slot inexistente"
        )
    submap = parse_submap(lines)
    assert not (set(submap.values()) & folders), "confsub todavía apunta a carpetas Sub"
    for l in lines:
        if l.startswith("league "):
            if (
                "clubs=1 " in l
                and "kickoff=166 " in l
                and "tier=0 " in l
                and re.search(r" Sub-(15|17|20|23)$", l.rsplit("name=", 1)[1])
            ):
                raise AssertionError("queda una liga de un equipo Sub: %s" % l[:120])
    comp = pesdb.wesys_unpack((db / "Competition.bin").read_bytes())
    regs = pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    ents = pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    zero_comp = sum(
        1 for o in range(0, len(comp), M.COMP) if not any(comp[o : o + M.COMP])
    )
    zero_reg = sum(
        1 for o in range(0, len(regs), M.REG) if not any(regs[o : o + M.REG])
    )
    assert zero_comp >= 155 + EXPECTED_TEAMS, zero_comp
    assert zero_reg >= 155 + EXPECTED_TEAMS, zero_reg
    if removed_cids:
        if any(
            M.comp_cid(comp, o) in removed_cids for o in range(0, len(comp), M.COMP)
        ):
            raise AssertionError("competición Sub quitada sigue en Competition.bin")
        if any(M.reg_cid(regs, o) in removed_cids for o in range(0, len(regs), M.REG)):
            raise AssertionError(
                "competición Sub quitada sigue en CompetitionRegulation.bin"
            )
        if any(r["comp"] in removed_cids for r in pesdb.entry_rows(ents)):
            raise AssertionError(
                "competición Sub quitada sigue en CompetitionEntry.bin"
            )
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
        "plan: %d ligas de un equipo Sub -> %d listas nativas (%d equipos)"
        % (
            len(plan["leagues"]),
            len(plan["order_keys"]),
            sum(len(v) for v in plan["lists"].values()),
        )
    )
    for c, f in plan["order_keys"]:
        print(
            "  continente %3d %-7s %2d selecciones"
            % (c, plan["subnames"][f][2], len(plan["lists"][(c, f)]))
        )
    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return 0
    apply(world, plan)
    verify(world, plan["removed_cids"])
    print("verificado: OK")
    return 0


if __name__ == "__main__":
    sys.exit(main())
