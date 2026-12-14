"""Make the created senior national teams behave like the game's natives.

    python tools/fl27_native_nationals.py --root <livecpk world> [--apply]

Native national teams are not clubs: they are listed by the five nationals
lines (Europe, Africa, North/Central America, South America, Asia-Oceania),
one game row per slot, and they have no league.  The Fusion world put every
created senior national team in a one-team league, so it only showed as a
competition/cup entry.  This tool:

- puts the 155 senior one-team national teams and the 8 Country Classics Siglo
  XX teams into the nationals line of their continent (slot 0..4);
- fixes their Country.bin confederation (byte 5) so the game's own national
  row puts them in that continent (2 UEFA, 5 CAF, 6 CONCACAF, 4 CONMEBOL,
  3 AFC, 7 OFC; AFC and OFC share native slot 4);
- removes their one-team competitions from CompetitionEntry and their league
  lines / confgroups slots from both world files, so they have no league;
- marks every remaining classic league (group 12) exhibition=1, the closest
  native-classic behaviour (no Master League season, no aging/transfers).

Backs up the tables and both world files under D:/FL27-backups/native-nationals-<stamp>
and restores them if verification fails.
"""

import argparse
import collections
import re
import shutil
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import fl27_classic_clubs7 as C
import mkleague as M
import pesdb
import playeredit as E

DEFAULT = Path(r"D:/SP Football Life 2027 - copia (2)/SiderAddons/livecpk/_FL26Fusion")
COUNTRY_XX_CID = 4261

# team ids by native slot; 0 Europe, 1 Africa, 2 North/Central America,
# 3 South America, 4 Asia-Oceania
EU = (
    set(range(81929, 81949))
    | set(range(81968, 81982))
    | {
        81958,
        81982,
        81983,
        81984,
        81985,
        81986,
        81987,
        81988,
        81989,
        81990,
        81991,
        81992,
        81993,
        81994,
        81995,
        81996,
        82841,
        82842,
        82843,
        82844,
        82858,
        83506,
        83507,
        82007,
        82008,
        82012,
        83500,
        82877,
        93329,
        93330,
        93331,
        93332,
        93333,
    }
)
AF = {
    81924,
    81926,
    81928,
    82014,
    81949,
    81950,
    81951,
    81965,
    81966,
    81967,
    82860,
    82861,
    82862,
    82863,
    82864,
    82865,
    82866,
    82867,
    82868,
    82869,
    81921,
}
NA = {
    82009,
    82010,
    82011,
    82013,
    83501,
    83502,
    83504,
    83505,
    81962,
    81963,
    82870,
    82871,
    82872,
    83508,
    82879,
    82880,
}
SA = {81925, 83503, 81956, 81957, 82873, 82874, 82875, 82876, 93326, 93327, 93328}
AS = {
    81920,
    81952,
    81953,
    81954,
    81955,
    81959,
    81960,
    81961,
    82845,
    82846,
    82847,
    82848,
    82849,
    82850,
    82851,
    82852,
    82853,
    82854,
    82855,
    82856,
    82857,
    82859,
    82878,
}
OC = {
    81922,
    81923,
    81927,
    81997,
    81998,
    81999,
    82000,
    82001,
    82002,
    82003,
    82004,
    82005,
    82006,
    81964,
    82889,
} | set(range(83488, 83498))
SLOTS = ((0, EU, 2), (1, AF, 5), (2, NA, 6), (3, SA, 4), (4, AS, 3), (4, OC, 7))


def is_youth(name):
    return bool(re.search(r"sub-?\d|\bu-?\d|sub\s*\d|juvenil|u\d\d", name, re.I))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", default=str(DEFAULT))
    ap.add_argument("--apply", action="store_true")
    a = ap.parse_args()
    root = Path(a.root)
    db = root / "common/etc/pesdb"
    worlds_paths = C.world_files(root)
    worlds = C.read_worlds(worlds_paths)
    lines0 = worlds[0][4]

    team_raw = pesdb.load("Team", db)
    teams = pesdb.team_rows(team_raw)
    entries_raw = pesdb.load("CompetitionEntry", db)
    entries = pesdb.entry_rows(entries_raw)
    country_raw = bytearray(pesdb.load("Country", db))

    cnt = collections.Counter(r["comp"] for r in entries)
    one = {c for c, n in cnt.items() if n == 1}
    one_comps, one_tids = set(), set()
    for c in one:
        r = next(r for r in entries if r["comp"] == c)
        tid = r["team"]
        if (
            tid in teams
            and teams[tid]["raw"][0x53] & 0x80
            and not is_youth(teams[tid]["name"])
            and "classic" not in teams[tid]["name"].lower()
        ):
            one_comps.add(c)
            one_tids.add(tid)

    mapped = set()
    for _slot, ids, _conf in SLOTS:
        if mapped & ids:
            raise SystemExit("ids repetidos en el mapa")
        mapped |= ids
    countryxx = {93326, 93327, 93328, 93329, 93330, 93331, 93332, 93333}
    if mapped != one_tids | countryxx:
        raise SystemExit(
            "mapa no coincide: %r" % sorted(mapped ^ (one_tids | countryxx))
        )
    if len(one_comps) != 155:
        raise SystemExit("se esperaban 155 ligas de un equipo, hay %d" % len(one_comps))
    removed_comps = one_comps | {COUNTRY_XX_CID}

    fid_at = {}
    for o in range(0, len(country_raw), 1420):
        fid = (int.from_bytes(country_raw[o : o + 4], "little") >> 10) & 0x1FF
        fid_at[fid] = o

    print(
        "selecciones a nativos: %d (155 de ligas de un equipo + 8 Siglo XX)"
        % len(mapped)
    )
    for slot, ids, conf in SLOTS:
        print("  slot %d conf %d: %d equipos" % (slot, conf, len(ids)))
    print(
        "competiciones de un equipo a quitar:",
        len(one_comps),
        "+ Country Classics Siglo XX",
    )

    if not a.apply:
        print("ensayo: no se ha escrito nada")
        return

    stamp = time.strftime("%Y%m%d-%H%M%S")
    bak = Path("D:/FL27-backups/native-nationals-" + stamp)
    bak.mkdir(parents=True)
    for n in (
        "Team",
        "Country",
        "CompetitionEntry",
        "Competition",
        "CompetitionRegulation",
    ):
        shutil.copy2(db / (n + ".bin"), bak / (n + ".bin"))
    for p in worlds_paths:
        shutil.copy2(p, bak / (p.parent.name + "-" + p.name))

    try:
        for slot, ids, conf in SLOTS:
            for tid in ids:
                fid = (
                    int.from_bytes(teams[tid]["raw"][0x46:0x48], "little") >> 2
                ) & 0x1FF
                if fid not in fid_at:
                    raise SystemExit(
                        "pais %d de %d no esta en Country.bin" % (fid, tid)
                    )
                country_raw[fid_at[fid] + 5] = conf

        kept = bytearray()
        for o in range(0, len(entries_raw), M.ENT):
            r = pesdb.entry_rows(bytes(entries_raw[o : o + M.ENT]))[0]
            if r["comp"] not in removed_comps:
                kept += entries_raw[o : o + M.ENT]
        entries_raw = kept

        new_world_lines = []
        removed_slots_all = set()
        for _p, _b, _bom, _eol, lines in worlds:
            lines = list(lines)
            keep = []
            local_removed_slots = set()
            for l in lines:
                m = re.match(r"league (\d+) cid=(\d+) .*?slot=(\d+)", l)
                if m and int(m.group(2)) in removed_comps:
                    local_removed_slots.add(int(m.group(3)))
                    continue
                keep.append(l)
            removed_slots_all |= local_removed_slots
            lines = keep
            remaining_slots = set()
            for l in lines:
                m = re.match(r"league \d+ cid=\d+ .*?slot=(\d+)", l)
                if m:
                    remaining_slots.add(int(m.group(1)))
            dead_slots = local_removed_slots - remaining_slots
            ci = next(i for i, l in enumerate(lines) if l.startswith("confgroups "))
            m = re.search(r"\bslots=(\S*)", lines[ci])
            pairs = [x for x in m.group(1).split(",") if x]
            pairs = [x for x in pairs if int(x.split(":")[0]) not in dead_slots]
            lines[ci] = (
                lines[ci][: m.start(1)] + ",".join(pairs) + lines[ci][m.end(1) :]
            )
            new_world_lines.append(lines)

        add = {
            0: set(EU) - countryxx,
            1: set(AF) - countryxx,
            2: set(NA) - countryxx,
            3: set(SA) - countryxx,
            4: (set(AS) | set(OC)) - countryxx,
        }
        add[0] |= {93329, 93330, 93331, 93332, 93333}
        add[3] |= {93326, 93327, 93328}
        for lines in new_world_lines:
            for slot in range(5):
                i = next(
                    (
                        j
                        for j, l in enumerate(lines)
                        if l.startswith("nationals slot=%d " % slot)
                    ),
                    None,
                )
                if i is None:
                    raise SystemExit("falta nationals slot=%d" % slot)
                m = re.match(
                    r"(nationals slot=%d teams=)([\d,]*)( name=.*)$" % slot, lines[i]
                )
                ids = [int(x) for x in m.group(2).split(",") if x]
                seen = set(ids)
                for tid in sorted(add[slot]):
                    if tid not in seen:
                        ids.append(tid)
                        seen.add(tid)
                if len(ids) > 256:
                    raise SystemExit(
                        "slot %d tiene %d equipos (max 256)" % (slot, len(ids))
                    )
                lines[i] = m.group(1) + ",".join(map(str, ids)) + m.group(3)

            ci = next(j for j, l in enumerate(lines) if l.startswith("confgroups "))
            m = re.search(r"\bslots=(\S*)", lines[ci])
            g12 = {
                int(x.split(":")[0])
                for x in m.group(1).split(",")
                if x and int(x.split(":")[1]) == 12
            }
            for j, l in enumerate(lines):
                m2 = re.match(r"league \d+ cid=\d+ .*?slot=(\d+)", l)
                if m2 and int(m2.group(1)) in g12 and "exhibition=1" not in l:
                    lines[j] = re.sub(r" name=", " exhibition=1 name=", l, count=1)

        countries_out = pesdb.wesys_pack(
            country_raw, (db / "Country.bin").read_bytes()[:3]
        )
        entries_out = pesdb.wesys_pack(
            entries_raw, (db / "CompetitionEntry.bin").read_bytes()[:3]
        )
        if (
            pesdb.wesys_unpack(countries_out) != country_raw
            or pesdb.wesys_unpack(entries_out) != entries_raw
        ):
            raise SystemExit("tabla no sobrevive empaquetado")
        (db / "Country.bin").write_bytes(countries_out)
        (db / "CompetitionEntry.bin").write_bytes(entries_out)
        for (p, _b, bom, eol, _old), lines in zip(worlds, new_world_lines):
            C.write_world(p, bom, eol, lines)

        verify(root, worlds_paths, mapped, removed_comps)
        print("escrito y verificado. respaldo:", bak)
    except Exception:
        for n in (
            "Team",
            "Country",
            "CompetitionEntry",
            "Competition",
            "CompetitionRegulation",
        ):
            shutil.copy2(bak / (n + ".bin"), db / (n + ".bin"))
        for p in worlds_paths:
            shutil.copy2(bak / (p.parent.name + "-" + p.name), p)
        raise


def verify(root, worlds_paths, mapped, removed_comps):
    db = root / "common/etc/pesdb"
    entries = pesdb.entry_rows(pesdb.load("CompetitionEntry", db))
    for r in entries:
        if r["comp"] in removed_comps:
            raise AssertionError("competicion %d tiene entradas" % r["comp"])
    worlds = C.read_worlds(worlds_paths)
    for _p, _b, _bom, _eol, lines in worlds:
        if any(
            l.startswith("league ")
            and int(re.match(r"league \d+ cid=(\d+)", l).group(1)) in removed_comps
            for l in lines
        ):
            raise AssertionError("linea league de competicion quitada")
        nids = set()
        for l in lines:
            m = re.match(r"nationals slot=(\d+) teams=([\d,]+) name=", l)
            if m:
                ids = [int(x) for x in m.group(2).split(",") if x]
                if len(ids) > 256:
                    raise AssertionError("slot %s con %d" % (m.group(1), len(ids)))
                nids |= set(ids)
        if not mapped <= nids:
            raise AssertionError("faltan %r en nationals" % (mapped - nids))
        ci = next(l for l in lines if l.startswith("confgroups "))
        g12 = {
            int(x.split(":")[0])
            for x in re.search(r"\bslots=(\S*)", ci).group(1).split(",")
            if x and int(x.split(":")[1]) == 12
        }
        for l in lines:
            m = re.match(r"league \d+ cid=\d+ .*?slot=(\d+)", l)
            if m and int(m.group(1)) in g12:
                if "exhibition=1" not in l:
                    raise AssertionError("clasica sin exhibition: %s" % l[:90])
    teams = pesdb.team_rows(pesdb.load("Team", db))
    for tid in mapped:
        if not teams[tid]["raw"][0x53] & 0x80:
            raise AssertionError("%d no es seleccion" % tid)


if __name__ == "__main__":
    main()
