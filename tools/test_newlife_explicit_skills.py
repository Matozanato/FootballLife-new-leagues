"""Offline regression for format-gated skill edits through the Build player pass."""
import copy
import csv
import io
import json
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from zipfile import ZipFile

import lbplayers as P
import newlife_catalog as C
import newlife_runtime as Runtime
import pesdb
from modstudio import newlife as N

FLAGS = N.SKILLS
PLAYER_FLAG, COM_FLAG = FLAGS[0], FLAGS[-1]
NATIVE_CLUB, NEW_CLUB = 100, 71000
CASES = ("zeros", "blank", "mixed", "partial_zero", "partial_mixed", "missing")
NATIVE = {case: 1000 + i for i, case in enumerate(CASES)}
TEMPLATE = {key: int(key in (PLAYER_FLAG, COM_FLAG)) for key in FLAGS}


def values(case):
    if case == "missing":
        return {}
    if case == "blank":
        return {key: " " if key == PLAYER_FLAG else "" for key in FLAGS}
    if case.startswith("partial"):
        result = {PLAYER_FLAG: "0"}
        if case == "partial_mixed":
            result[FLAGS[1]] = "1"
        return result
    result = dict.fromkeys(FLAGS, "0")
    if case == "mixed":
        result[FLAGS[1]] = "1"
    return result


def expected(case, format):
    v = values(case)
    if format == 1 and "1" not in v.values():
        return TEMPLATE
    return {key: int(value) if (value := v.get(key, "").strip()) else TEMPLATE[key] for key in FLAGS}


def part(path, format):
    path.mkdir()
    players = io.StringIO(newline="")
    cols = ["newlife_id", "game_id", "name", "birth_date", "club_id", "Registered Position", "Nationality", *FLAGS]
    rows = csv.DictWriter(players, cols)
    rows.writeheader()
    for i, case in enumerate(CASES):
        pid = NATIVE[case]
        native = dict(newlife_id=pid, game_id=pid, name=f"Native {case}", birth_date="2000-01-01",
                      club_id=NATIVE_CLUB, **{"Registered Position": "CF"})
        rows.writerow({**native, "Nationality": "200", **values(case)})
        for j, (club, name) in enumerate(((NATIVE_CLUB, "Added"), (98304, "Template"))):
            new = dict(newlife_id=400000 + 2 * i + j, name=f"{name} {case}", birth_date="2000-01-01",
                       club_id=club, **{"Registered Position": "CF"})
            rows.writerow({**new, "Nationality": "200", **values(case)})
    manifest = {"version": f"synthetic-{format}", "name": "Skills Test", "scale": "game", "format": format}
    marker, extension = "newlife.json", "zip"
    if format == 2:
        manifest.update(min_reader=Runtime.MIN_READER, runtime_safety=Runtime.VERSION, min_game=C.MIN_GAME, blocks={"teams": list(C.CLUBS)})
        marker, extension = C.V2_MANIFEST, "newlife"
    with ZipFile(path / f"NewLife-Skill-Test.{extension}", "w") as z:
        z.writestr(marker, json.dumps(manifest))
        z.writestr("clubs.csv", "newlife_id,in_game,name,country,league\n100,1,Native Club,200,Skill League\n"
                   "98304,0,Template Club,200,Skill League\n")
        z.writestr("players.csv", players.getvalue())
    return N.Release(str(path))


def player(pid, name):
    e = P.E
    rec = bytearray(e.P_REC)
    struct.pack_into("<I", rec, e.P_ID, pid)
    rec[e.P_NAME:e.P_NAME + e.P_NAME_LEN * e.P_NAME_SLOTS] = e.name_slots(name)
    for k, v in {"Registered Position": 12, "CF": 2, "Age": 25,
                 "Height (cm)": 180, "Weight (kg)": 75, **TEMPLATE}.items():
        e.setf(rec, k, v)
    return rec


def tables(path, templates):
    path.mkdir()
    ps = bytearray()
    ass = bytearray()
    team_data = bytearray()
    clubs = [(NATIVE_CLUB, 1000)]
    if templates:
        clubs.append((NEW_CLUB, 2000))
    for club, start in clubs:
        team = bytearray(P.E.T_REC)
        struct.pack_into("<I", team, P.E.T_ID, club)
        name = b"Native Club" if club == NATIVE_CLUB else b"Template Club"
        team[P.E.T_NAME:P.E.T_NAME + len(name)] = name
        team_data += team
        for i in range(18):
            pid = start + i
            name = f"Native {CASES[i]}" if start == 1000 and i < len(CASES) else f"Donor {pid}"
            ps += player(pid, name)
            ass += struct.pack("<IIII", pid, pid, club, P.E.with_shirt(i << P.E.ORDER_SHIFT, i + 1))
    for name, data in (("Player.bin", ps), ("PlayerAssignment.bin", ass), ("Team.bin", team_data)):
        (path / name).write_bytes(pesdb.wesys_pack(bytes(data)))


def binary_skills(db):
    raw = pesdb.wesys_unpack((db / "Player.bin").read_bytes())
    e = P.E
    out = {}
    for i in range(0, len(raw), e.P_REC):
        rec = raw[i:i + e.P_REC]
        name = e.cstr(rec[e.P_NAME:e.P_NAME + e.P_NAME_LEN])
        pid = struct.unpack_from("<I", rec, e.P_ID)[0]
        out[name] = (pid, {key: e.getf(rec, key) for key in FLAGS})
    return out


class ExplicitSkills(TestCase):
    def test_absent_columns_none_and_blanks(self):
        self.assertEqual(N.release_fields({}, explicit_skills=True), {})
        self.assertEqual(N.release_fields({PLAYER_FLAG: None, COM_FLAG: "  "}, explicit_skills=True), {})
        self.assertEqual(N.release_fields({PLAYER_FLAG: "0", COM_FLAG: None}, explicit_skills=True),
                         {PLAYER_FLAG: "0"})

    def test_reader_and_binary_player_build_and_rebuild(self):
        with TemporaryDirectory(prefix="newlife-skills-") as d:
            root = Path(d)
            base = root / "base"
            tables(base, templates=False)
            for fmt in (1, 2):
                with self.subTest(format=fmt):
                    rel = part(root / str(fmt), fmt)
                    self.assertEqual(rel.requirements is not None, fmt == 2)
                    plan = {"leagues": [{"name": "Skill League", "teams": [NEW_CLUB]}]}
                    N._game_squads(plan, rel, {"base": str(base)}, {NATIVE_CLUB: str(NATIVE_CLUB)})
                    custom, _, _ = N._club_players(rel, "98304", lambda r: ("new", None, False), [], None)
                    plan["players"][P.new_key("Skill League", 0)] = custom
                    # Serialize the same string edit values a recipe and Build plan carry.
                    plan = json.loads(json.dumps(plan))
                    pinned = {}
                    first = None
                    for attempt in range(2):
                        db = root / f"world-{fmt}-{attempt}"
                        # Seed the new club with skilled prototype players, as mkplayers does.
                        tables(db, templates=True)
                        ids = {}
                        P.apply(copy.deepcopy(plan), str(base), str(db), 100, log=lambda _: None,
                                ids=ids, prev=pinned)
                        got = binary_skills(db)
                        for role in ("Native", "Added", "Template"):
                            for case in CASES:
                                actual = got[f"{role} {case}"]
                                self.assertEqual(actual[1], expected(case, fmt), (fmt, role, case))
                                if role == "Native":
                                    self.assertEqual(actual[0], NATIVE[case])
                        relevant = {k: v for k, v in got.items() if k.split()[0] in ("Native", "Added", "Template")}
                        if first is not None:
                            self.assertEqual(relevant, first)
                        first, pinned = relevant, ids




def test_full_build(reference):
    """Run the full world builder from saved tables. The sandbox has no executable."""
    import os
    import shutil
    from unittest.mock import patch

    import leaguebuilder as B
    import test_newlife_catalog_world as fixture

    with TemporaryDirectory(prefix="newlife-skills-full-build-") as d:
        root = Path(d)
        game, base = root / "game", root / "base"
        sider = game / "SiderAddons"
        sider.mkdir(parents=True)
        (sider / "sider.ini").write_text("[sider]\n", encoding="ascii")
        (game / "version.ini").write_text("27.1.2\n", encoding="ascii")
        (root / "appdata").mkdir()
        shutil.copytree(reference, base)
        player_path = base / "Player.bin"
        raw = bytearray(pesdb.wesys_unpack(player_path.read_bytes()))
        for i in range(0, len(raw), P.E.P_REC):
            for name, bit in P.E.SKILLS:
                offset, mask = i + bit // 8, 1 << (bit % 8)
                raw[offset] = (raw[offset] & ~mask) | (mask if TEMPLATE[name] else 0)
        player_path.write_bytes(pesdb.wesys_pack(bytes(raw)))

        folder = root / "release"
        fixture.release(folder, [98304, 114687, 114688, 131072, 199999, *range(98305, 98312)], "skill-world", with_crest=False)
        path = next(folder.glob("*.newlife"))
        with ZipFile(path) as archive:
            files = {name: archive.read(name) for name in archive.namelist()}
        reader = csv.DictReader(io.StringIO(files["players.csv"].decode()))
        rows = list(reader)
        for row, case in zip(rows, CASES):
            row["name"] = f"Fixture {case}"
            row.update({f: values(case).get(f, "") for f in FLAGS})
        rows[len(CASES)]["name"] = "Held Countryless Player"
        rows[len(CASES)]["Nationality"] = ""
        stream = io.StringIO(newline="")
        writer = csv.DictWriter(stream, reader.fieldnames)
        writer.writeheader()
        writer.writerows(rows)
        files["players.csv"] = stream.getvalue().encode()
        with ZipFile(path, "w") as archive:
            for name, contents in files.items():
                archive.writestr(name, contents)

        with patch.dict(os.environ, APPDATA=str(root / "appdata")), patch.object(B, "is_fl27", return_value=True):
            B.use_game(str(game))
            rel = N.Release(str(folder), str(game))
            info = B.game_info(str(base))
            recipe = {"world": "ExplicitSkillBinaryTest", "leagues": []}
            N.add_league(recipe, rel, rel.leagues(lambda _: "Andorra", info)[0], info=info)
            B.pin_newlife(recipe, str(base))
            plan = B.plan(recipe, str(base))
            held_id = rows[len(CASES)]["newlife_id"]
            unsafe = copy.deepcopy(recipe)
            unsafe_entry = next(c for c in unsafe["players"].values() if c.get("newlife_skipped"))
            next(row for row in unsafe_entry["edits"].values() if row.get("newlife_id"))["newlife_id"] = held_id
            with TestCase().assertRaisesRegex(B.BuildError, "Held NewLife player"):
                B.plan(unsafe, str(base))
            unsafe_plan = copy.deepcopy(plan)
            unsafe_entry = next(c for c in unsafe_plan["players"].values() if c.get("newlife_skipped"))
            next(row for row in unsafe_entry["edits"].values() if row.get("newlife_id"))["newlife_id"] = held_id
            with TestCase().assertRaisesRegex(B.BuildError, "Held NewLife player"):
                B.build(unsafe_plan, str(base), str(game), log=lambda _: None)
            snapshot_pins = dict(recipe["newlife_ids"])
            assert all(str(i) in snapshot_pins for i in (98304, 114687, 114688, 131072, 199999))
            for attempt in range(2):
                if attempt:
                    recipe = json.loads(json.dumps(B.recipe_from_plan(plan, str(base))))
                    assert recipe["newlife_ids"] == snapshot_pins
                    recipe["leagues"][0]["club_names"][1] = "Rebuild changed club name"
                    plan = B.plan(recipe, str(base), prev=plan)
                log = []
                built = Path(B.build(plan, str(base), str(game), replace=bool(attempt), log=log.append))
                assert "Skipped Held Countryless Player: unverified nationality" in log
                got = binary_skills(built / "common/etc/pesdb")
                assert "Held Countryless Player" not in got
                cases = {case: got[f"Fixture {case}"] for case in CASES}
                assert all(fields == expected(case, 2) for case, (_, fields) in cases.items()), cases
                if attempt:
                    assert first == cases
                first = cases
                print(f"Full synthetic FL27 world {'rebuild' if attempt else 'Build'} passed binary readback.")

if __name__ == "__main__":
    import os

    reference = os.environ.get("NEWLIFE_SKILL_TEST_BASE")
    if reference:
        test_full_build(reference)
    main()
