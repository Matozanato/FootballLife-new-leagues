"""Convierte los equipos del grupo 12 (Classics) en listas nativas con carpetas.

    python tools/fl27_classic_lists.py [--world <livecpk world>] [--apply]

El grupo 12 tenia 14 ligas de exhibicion con 293 equipos en 293 entradas de
Competicion: 7 Clubes Clasicos (143), 4 Selecciones Clasicas (102), 2 Marcas
Clasicas (40) y Country Classics Siglo XX (8).  Este script:

- escribe cuatro lineas confsubteams 12:0:<carpeta>:<ids> (una por carpeta) con
  Clubes Clasicos, Country Clasicas (las 102 selecciones), Marcas Clasicas y
  Classics Siglo XX (los 8 equipos del siglo XX), en el orden de sus antiguas
  ligas 1/N..N/N y de sus entradas;
- anade sus nombres y emblemas a confsubnames;
- quita las 14 lineas league, sus slots y paises de confgroups, sus pares de
  confsub y kickorder, y las regiones que queden sin ligas de confgroups/order;
- pone a cero las 14 filas Competition y CompetitionRegulation y borra sus 293
  filas CompetitionEntry;
- conserva los 293 equipos, sus plantillas, jugadores, escudos y el resto del
  mundo (selecciones mayores, Sub, Clubes No-FIFA y copas).

El DLL fl26confgroups (fl26_confgroups_team_at) pinta el grupo 12 con sus cuatro
carpetas directamente bajo "+ Classics (293)"; Confirm en una carpeta abre su
lista de equipos con entradas nativas, sin ligas ni competiciones.  Para anadir
mas equipos a una carpeta se agregan sus ids a la linea confsubteams de 12:0.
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
BACKUP_ROOT = S.BACKUP_ROOT
GROUP = 12
EXPECTED_LEAGUES = 14
EXPECTED_TEAMS = 293
MAX_PER_FOLDER = 255
OLD_CIDS = (
    3342,
    3352,
    3353,
    3354,
    3355,
    3356,
    3357,
    3358,
    3359,
    3360,
    3361,
    3362,
    4260,
    4261,
)

# key, folder id (confsubnames), emblem cid, world line label, old league pattern, count
FOLDERS = [
    {
        "key": "clubes",
        "fold": 766,
        "cid": 3342,
        "label": "Clubes Clásicos",
        "prefix": "Clubes Clásicos ",
        "leagues": 7,
        "teams": 143,
    },
    {
        "key": "country",
        "fold": 767,
        "cid": 3355,
        "label": "Country Clásicas",
        "prefix": "Selecciones Clásicas ",
        "leagues": 4,
        "teams": 102,
    },
    {
        "key": "marcas",
        "fold": 768,
        "cid": 3359,
        "label": "Marcas Clásicas",
        "prefix": "Marcas Clásicas ",
        "leagues": 2,
        "teams": 40,
    },
    {
        "key": "siglo",
        "fold": 769,
        "cid": 3358,
        "label": "Classics Siglo XX",
        "exact": "Country Classics Siglo XX",
        "leagues": 1,
        "teams": 8,
    },
]


def parse_subnames(lines):
    line = next(l for l in lines if l.startswith("confsubnames "))
    out = {}
    for fo, pa, cid, nm in re.findall(
        r"(\d+):(\d+):(\d+):([^|]+)", line.split(" ", 1)[1]
    ):
        out[int(fo)] = (int(pa), int(cid), nm.strip())
    return out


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


def folder_of_league(name):
    for spec in FOLDERS:
        if "exact" in spec:
            if name.strip() == spec["exact"]:
                return spec, (0,)
            continue
        if not name.startswith(spec["prefix"]):
            continue
        m = re.match(re.escape(spec["prefix"]) + r"(\d+)/(\d+)$", name)
        if not m:
            raise SystemExit("nombre de liga classic inesperado: %r" % name)
        num, den = int(m.group(1)), int(m.group(2))
        if den != spec["leagues"]:
            raise SystemExit(
                "liga %r: denominador %d, se esperaba %d" % (name, den, spec["leagues"])
            )
        return spec, (num, den)
    raise SystemExit("liga del grupo 12 sin carpeta conocida: %r" % name)


def existing_group12_lines(lines):
    return [seg for seg in parse_confsubteams(lines) if seg[0] == GROUP]


def check_state(lines):
    ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
    cg, _order = S.parse_confgroups(lines[ci])
    g12_slots = sorted(s for s, g in cg["slots"].items() if g == GROUP)
    g12_lists = existing_group12_lines(lines)
    if not g12_slots and len(g12_lists) == len(FOLDERS):
        return "already", ci, cg
    if g12_slots and not g12_lists:
        return "apply", ci, cg
    raise SystemExit(
        "estado mixto: slots del grupo 12=%d, listas confsubteams del grupo 12=%d"
        % (len(g12_slots), len(g12_lists))
    )


def plan_world(world):
    lines, bom, eol = S.read_world(world / "fl26world.txt")
    state, ci, cg = check_state(lines)
    if state == "already":
        return {"state": "already"}
    db = world / "common/etc/pesdb"
    raw, headers = S.load_tables(db)
    ents = raw["CompetitionEntry"]
    entries = pesdb.entry_rows(ents)
    teams = pesdb.team_rows(pesdb.load("Team", db))
    M.CID_WIDE = True

    slots = cg["slots"]
    g12_slots = {s for s, g in slots.items() if g == GROUP}
    leagues = []
    for i, l in enumerate(lines):
        if not l.startswith("league "):
            continue
        slot = int(S.field(l, "slot") or -1)
        if slot not in g12_slots:
            continue
        nm = l.rsplit("name=", 1)[1]
        spec, order = folder_of_league(nm)
        leagues.append(
            {
                "i": i,
                "slot": slot,
                "rid": int(l.split()[1]),
                "cid": int(S.field(l, "cid")),
                "region": int(S.field(l, "region")),
                "clubs": int(S.field(l, "clubs")),
                "name": nm,
                "line": l,
                "spec": spec,
                "order": order,
            }
        )
    found_slots = {d["slot"] for d in leagues}
    if found_slots != g12_slots:
        raise SystemExit(
            "slots del grupo 12 sin league: %s" % sorted(g12_slots - found_slots)
        )
    if len(leagues) != EXPECTED_LEAGUES:
        raise SystemExit(
            "ligas del grupo 12: %d (esperadas %d)" % (len(leagues), EXPECTED_LEAGUES)
        )

    subnames = parse_subnames(lines)
    for spec in FOLDERS:
        if spec["fold"] in subnames:
            raise SystemExit(
                "la carpeta %d ya existe en confsubnames: %s"
                % (spec["fold"], subnames[spec["fold"]])
            )

    removed_cids = {d["cid"] for d in leagues}
    removed_rids = {d["rid"] for d in leagues}
    if len(removed_cids) != EXPECTED_LEAGUES or len(removed_rids) != EXPECTED_LEAGUES:
        raise SystemExit(
            "cids/regulaciones repetidos: %d/%d"
            % (len(removed_cids), len(removed_rids))
        )
    comp = raw["Competition"]
    found_comp = {
        M.comp_cid(comp, o)
        for o in range(0, len(comp), M.COMP)
        if M.comp_cid(comp, o) in removed_cids
    }
    if found_comp != removed_cids:
        raise SystemExit(
            "competiciones del grupo 12 no encontradas: %s"
            % sorted(removed_cids - found_comp)
        )
    regs = raw["CompetitionRegulation"]
    found_reg = {
        M.reg_cid(regs, o)
        for o in range(0, len(regs), M.REG)
        if M.reg_cid(regs, o) in removed_cids
    }
    if found_reg != removed_cids:
        raise SystemExit(
            "regulaciones del grupo 12 no encontradas: %s"
            % sorted(removed_cids - found_reg)
        )

    lists = {spec["key"]: [] for spec in FOLDERS}
    seen_teams = set()
    league_counts = {spec["key"]: 0 for spec in FOLDERS}
    for spec in FOLDERS:
        ls = [d for d in leagues if d["spec"]["key"] == spec["key"]]
        ls.sort(key=lambda d: d["order"])
        if len(ls) != spec["leagues"]:
            raise SystemExit(
                "carpeta %s: %d ligas (esperadas %d)"
                % (spec["label"], len(ls), spec["leagues"])
            )
        league_counts[spec["key"]] = len(ls)
        for d in ls:
            rows = [
                r for r in entries if r["comp"] == d["cid"] and r["team"] != 0xFFFFFFFF
            ]
            rows.sort(key=lambda r: (r["slot"], r["rowid"]))
            if len(rows) != d["clubs"]:
                raise SystemExit(
                    "%s (cid %d): %d entradas, clubs=%d"
                    % (d["name"], d["cid"], len(rows), d["clubs"])
                )
            for r in rows:
                tid = r["team"]
                if tid in seen_teams:
                    raise SystemExit("equipo %d repetido en Classics" % tid)
                seen_teams.add(tid)
                if tid not in teams:
                    raise SystemExit("equipo %d no esta en Team.bin" % tid)
                if not teams[tid]["name"].strip():
                    raise SystemExit("equipo %d sin nombre en Team.bin" % tid)
                lists[spec["key"]].append(tid)
    for spec in FOLDERS:
        got = len(lists[spec["key"]])
        if got != spec["teams"]:
            raise SystemExit(
                "carpeta %s: %d equipos (esperados %d)"
                % (spec["label"], got, spec["teams"])
            )
        if got > MAX_PER_FOLDER:
            raise SystemExit(
                "carpeta %s: %d equipos (maximo %d por lista)"
                % (spec["label"], got, MAX_PER_FOLDER)
            )
    if len(seen_teams) != EXPECTED_TEAMS:
        raise SystemExit(
            "equipos del grupo 12: %d (esperados %d)"
            % (len(seen_teams), EXPECTED_TEAMS)
        )

    # no other competition may keep one of these teams, nor another native list duplicate it
    for spec, ids in S.parse_confteams(lines).items():
        dup = seen_teams & set(ids)
        if dup:
            raise SystemExit(
                "equipos de Classics repetidos en confteams: %s" % sorted(dup)[:8]
            )
    for g, _c, _f, ids in parse_confsubteams(lines):
        if g == GROUP:
            continue
        dup = seen_teams & set(ids)
        if dup:
            raise SystemExit(
                "equipos de Classics repetidos en confsubteams %d: %s"
                % (g, sorted(dup)[:8])
            )
    other_comps = {
        r["comp"]
        for r in entries
        if r["team"] in seen_teams and r["comp"] not in removed_cids
    }
    if other_comps:
        raise SystemExit(
            "equipos de Classics en otras competiciones: %s" % sorted(other_comps)
        )
    ent_removed = sum(1 for r in entries if r["comp"] in removed_cids)
    if ent_removed != EXPECTED_TEAMS:
        raise SystemExit(
            "entradas de las ligas del grupo 12: %d (esperadas %d)"
            % (ent_removed, EXPECTED_TEAMS)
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
        "removed_slots": g12_slots,
        "removed_cids": removed_cids,
        "removed_rids": removed_rids,
        "lists": lists,
        "league_counts": league_counts,
        "subnames": subnames,
        "entries_removed": ent_removed,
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

    sn_i = next(i for i, l in enumerate(kept) if l.startswith("confsubnames "))
    add_names = "|".join(
        "%d:0:%d:%s" % (spec["fold"], spec["cid"], spec["label"]) for spec in FOLDERS
    )
    kept[sn_i] = kept[sn_i].rstrip() + "|" + add_names

    sub_lines = [
        "confsubteams %d:0:%d:%s"
        % (
            GROUP,
            spec["fold"],
            ",".join(map(str, plan["lists"][spec["key"]])),
        )
        for spec in FOLDERS
    ]
    prev = [i for i, l in enumerate(kept) if l.startswith("confsubteams ")]
    at = (prev[-1] + 1) if prev else (sn_i + 1)
    kept[at:at] = sub_lines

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
        or removed_ent != EXPECTED_TEAMS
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
    bak = BACKUP_ROOT / ("classic-lists-" + stamp)
    bak.mkdir(parents=True, exist_ok=True)
    for n in S.TABLES:
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    for wf in S.world_files(world):
        tag = "modules" if wf.parent.name == "modules" else "fusion"
        shutil.copy2(wf, bak / (tag + "-fl26world.txt"))
    mod = world.parent.parent / "modules"
    if mod.is_dir():
        md = bak / "modules"
        for name in ("fl26confgroups.dll", "fl26confgroups.lua"):
            src = mod / name
            if src.exists():
                md.mkdir(parents=True, exist_ok=True)
                shutil.copy2(src, md / name)
    for wf in S.world_files(world):
        S.write_world(wf, lines, plan["bom"], plan["eol"])
    for n in S.TABLES:
        (db / (n + ".bin")).write_bytes(packed[n])
    print("escrito; respaldo:", bak)
    print(
        "  ligas quitadas: %d | competiciones a cero: %d | regulaciones: %d | entradas: %d"
        % (len(plan["leagues"]), zero_comp, zero_reg, removed_ent)
    )
    for spec in FOLDERS:
        print(
            "  carpeta %d %-20s %3d equipos"
            % (spec["fold"], spec["label"], len(plan["lists"][spec["key"]]))
        )
    print("  regiones sin ligas quitadas:", sorted(dead_regions))
    return bak


def verify(world, removed_cids=None):
    S.verify(world)
    files = S.world_files(world)
    if len(files) == 2:
        assert files[0].read_bytes() == files[1].read_bytes(), (
            "las dos copias del mundo difieren"
        )
    lines, _bom, _eol = S.read_world(files[0])
    segs = [s for s in parse_confsubteams(lines) if s[0] == GROUP]
    assert len(segs) == len(FOLDERS), len(segs)
    subnames = parse_subnames(lines)
    by_fold = {}
    all_ids = []
    for g, c, f, ids in segs:
        assert g == GROUP and c == 0, (g, c, f)
        assert f in {spec["fold"]: spec for spec in FOLDERS}, f
        assert ids
        by_fold[f] = ids
        all_ids.extend(ids)
    assert len(all_ids) == EXPECTED_TEAMS and len(set(all_ids)) == EXPECTED_TEAMS
    for spec in FOLDERS:
        ids = by_fold.get(spec["fold"])
        assert ids, spec
        assert len(ids) == spec["teams"], (spec["label"], len(ids))
        assert spec["fold"] in subnames, spec["fold"]
        parent, cid_emb, label = subnames[spec["fold"]]
        assert parent == 0 and cid_emb == spec["cid"] and label == spec["label"], (
            spec["fold"],
            subnames[spec["fold"]],
            spec,
        )
    flat = set(all_ids)
    for g, ids in S.parse_confteams(lines).items():
        assert not (flat & set(ids)), ("equipo repetido entre confteams y Classics", g)
    for g, _c, _f, ids in parse_confsubteams(lines):
        if g != GROUP:
            assert not (flat & set(ids)), (
                "equipo repetido entre confsubteams y Classics",
                g,
            )
    ci = next(l for l in lines if l.startswith("confgroups "))
    cg, _order = S.parse_confgroups(ci)
    assert GROUP not in cg["slots"].values(), "quedan slots del grupo 12 en confgroups"
    if "countries" in cg:
        assert set(cg["countries"]) <= set(cg["slots"]), (
            "countries con slot inexistente"
        )
    # confsub folders are league folders, not these list folders
    subline = next((l for l in lines if l.startswith("confsub ")), "")
    sub_folds = {
        int(b) for a, b in re.findall(r"(\d+):(\d+)", subline.partition("=")[2])
    }
    new_folds = {spec["fold"] for spec in FOLDERS}
    assert not (sub_folds & new_folds), "confsub apunta a carpetas de Classics"
    # no old Classics league remains
    old_names = re.compile(
        r"^Clubes Clásicos \d+/\d+$|^Selecciones Clásicas \d+/\d+$|^Marcas Clásicas \d+/\d+$|^Country Classics Siglo XX$"
    )
    for l in lines:
        if l.startswith("league "):
            nm = l.rsplit("name=", 1)[1]
            assert not old_names.match(nm), "queda una liga de Classics: %r" % nm
            if removed_cids:
                assert int(S.field(l, "cid")) not in removed_cids, l[:120]
    db = world / "common/etc/pesdb"
    teams = pesdb.team_rows(pesdb.load("Team", db))
    for tid in all_ids:
        assert tid in teams and teams[tid]["name"].strip(), tid
    comp = pesdb.wesys_unpack((db / "Competition.bin").read_bytes())
    regs = pesdb.wesys_unpack((db / "CompetitionRegulation.bin").read_bytes())
    ents = pesdb.wesys_unpack((db / "CompetitionEntry.bin").read_bytes())
    if removed_cids:
        assert not any(
            M.comp_cid(comp, o) in removed_cids for o in range(0, len(comp), M.COMP)
        ), "competicion de Classics quitada sigue en Competition.bin"
        assert not any(
            M.reg_cid(regs, o) in removed_cids for o in range(0, len(regs), M.REG)
        ), "competicion de Classics quitada sigue en CompetitionRegulation.bin"
        assert not any(r["comp"] in removed_cids for r in pesdb.entry_rows(ents)), (
            "competicion de Classics quitada sigue en CompetitionEntry.bin"
        )
    return True


def main():
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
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
        "plan: %d ligas del grupo 12 -> %d listas nativas con carpetas (%d equipos)"
        % (len(plan["leagues"]), len(FOLDERS), EXPECTED_TEAMS)
    )
    for spec in FOLDERS:
        print(
            "  carpeta %d %-20s %3d equipos (%d ligas)"
            % (
                spec["fold"],
                spec["label"],
                len(plan["lists"][spec["key"]]),
                plan["league_counts"][spec["key"]],
            )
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
