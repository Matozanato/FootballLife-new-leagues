"""Offline catalog regressions. Pass an unpacked FL27 Team.bin directory."""
import csv
import io
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile

import leaguebuilder as B
import newlife_catalog as C
import newlife_runtime as Runtime
from modstudio import newlife as N

BOUNDARIES = [98304, 114687, 114688, 131072, 199999]
SWAPS = {5181: 103240, 5300: 107118, 9003: 98396, 9005: 108546,
         9006: 108540, 9008: 109901, 9019: 99043}


def raises(error, fn):
    try:
        fn()
    except error:
        return
    raise AssertionError(f"Expected {error.__name__}")


def part(folder, rows, name="a", legacy=False, metadata=None):
    folder.mkdir(exist_ok=True)
    csvfile = io.StringIO()
    writer = csv.writer(csvfile)
    writer.writerow(("newlife_id", "in_game", "name", "country", "league", "game_id", "game_names"))
    writer.writerows(rows)
    manifest = {"version": "test", "format": 1} if legacy else {
        "version": "test", "format": 2, "min_reader": Runtime.MIN_READER, "runtime_safety": Runtime.VERSION, "min_game": C.MIN_GAME,
        "blocks": {"teams": list(C.CLUBS)}}
    manifest.update(metadata or {})
    with ZipFile(folder / ("NewLife-test-" + name + (".zip" if legacy else ".newlife")), "w") as archive:
        archive.writestr("newlife.json" if legacy else C.V2_MANIFEST, json.dumps(manifest))
        archive.writestr("clubs.csv", csvfile.getvalue())
        archive.writestr("players.csv", "newlife_id,game_id,name,birth_date,club_id\n")
        for cid, flag, *_ in rows:
            if flag == 1:
                archive.writestr(f"crests/{cid}.png", str(cid))


def row(cid, in_game=0, name=None, game=""):
    name = name or f"Club {cid}"
    return cid, in_game, name, 200, "League", game, name


def fixture(ids):
    return {"leagues": [{"name": "League", "clubs": len(ids), "newlife": {"clubs": ids}}]}


def main(base, official=None):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        game = root / "game"
        game.mkdir()
        version = game / "version.ini"
        version.write_text("27.1.2", encoding="ascii")
        legacy = root / "legacy"
        part(legacy, [row(i) for i in BOUNDARIES[:2]], legacy=True)
        assert len(N.Release(legacy).clubs) == 2
        expanded = root / "expanded"
        part(expanded, [row(i) for i in BOUNDARIES])
        catalog = N.Release(expanded, game)
        assert set(map(int,catalog.clubs)) == set(BOUNDARIES)
        version.write_text("27.1.1", encoding="ascii")
        raises(N.Error, lambda: N.Release(expanded, game))
        version.write_text("26.2.2", encoding="ascii")
        raises(N.Error, lambda: N.Release(expanded, game))

        for i, cid in enumerate((81920, 200000, C.SWAP_KEY+5181, 400000)):
            invalid = root / f"invalid-{i}"
            part(invalid, [row(cid)])
            raises(N.Error, lambda: N.Release(invalid))
        bad_legacy = root / "legacy_high"
        part(bad_legacy, [row(114688)], legacy=True)
        raises(N.Error, lambda: N.Release(bad_legacy))
        future = root / "future"
        part(future,[row(199999)],metadata={"min_reader":"99.0.0"})
        raises(N.Error,lambda: N.Release(future))
        duplicated = root / "duplicates"
        part(duplicated,[row(131072)])
        part(duplicated,[row("0131072")],name="b")
        raises(N.Error,lambda: N.Release(duplicated))
        wrongly_native = root / "wrong_native"
        part(wrongly_native,[row(131072,1)])
        raises(N.Error,lambda: N.Release(wrongly_native))

        historical = root / "historical"
        part(historical, [row(5181, 0, "Original club 5181"),
                          row(131072, 0, "Replacement club 5181", 5181)],
             metadata={"legacy_club_ids": [5181]})
        formerly_native = N.Release(historical)
        formerly_native.use_tables({"clubs": {5181: ("Replacement club 5181",)}})
        assert formerly_native.clubs["5181"]["twin"] == "131072"
        former_key = str(C.SWAP_KEY + 5181)
        assert formerly_native.clubs[former_key]["newlife_id"] == "5181"
        h = fixture([5181])
        mapping, _ = B.newlife_tids(h["leagues"],base)
        assert mapping[5181] != 5181
        h["leagues"][0]["game_clubs"] = [{"at": 0, "id": 5181}]
        assert not B.newlife_tids(h["leagues"],base)[0]

        old = fixture(BOUNDARIES[:2])
        assert B.pin_newlife(old,base)
        legacy_pins = dict(old["newlife_ids"])
        recipe = fixture(BOUNDARIES)
        recipe["newlife_ids"] = legacy_pins.copy()
        assert B.pin_newlife(recipe,base)
        pins = dict(recipe["newlife_ids"])
        for k,v in legacy_pins.items():
            assert pins[k] == v
        back = json.loads(json.dumps(recipe))
        back["leagues"] = fixture(list(reversed(BOUNDARIES[:-1])))["leagues"]
        recovered = B.newlife_tids(back["leagues"],base,back["newlife_ids"])[0]
        assert all(recovered[k] == pins[str(k)] for k in BOUNDARIES[:-1])
        back["leagues"] = fixture([199999]+BOUNDARIES[:-1])["leagues"]
        assert B.newlife_tids(back["leagues"],base,back["newlife_ids"])[0][199999] == pins["199999"]
        for ids in ([98304,98304],[114687,200000],[400000],[81920],[True]):
            raises(B.BuildError, lambda: B.newlife_tids(fixture(ids)["leagues"],base))
        # B576 (_jibibi01): the error names both leagues and both clubs
        two = [{"name": "Liga Uno", "clubs": 2, "club_names": ["Alfa", "Beta"], "newlife": {"clubs": [98305, 98306]}},
               {"name": "Liga Dos", "clubs": 2, "club_names": ["Gamma", "Beta B"], "newlife": {"clubs": [98307, 98306]}}]
        try:
            B.newlife_tids(two, base)
            raise AssertionError("a catalog club in two leagues built")
        except B.BuildError as e:
            assert "Beta in Liga Uno and Beta B in Liga Dos" in str(e), str(e)

        swapped = root / "swapped"
        rows = [r for gid,cid in SWAPS.items() for r in (
            row(gid,1,f"Original club {gid}"), row(cid,0,f"Replacement club {gid}",gid))]
        part(swapped, rows, legacy=True)
        rel = N.Release(swapped)
        rel.use_tables({"clubs":{gid:(f"Original club {gid}",) for gid in SWAPS}})
        assert all(rel.clubs[str(gid)]["in_game"] == "1" and str(cid) in rel.clubs for gid,cid in SWAPS.items())
        rel.use_tables({"clubs":{gid:(f"Replacement club {gid}",) for gid in SWAPS}})
        old_slots = [C.SWAP_KEY + gid for gid in SWAPS]
        ids = [v for v in range(71600,71620)][:len(old_slots)]
        for gid,cid in SWAPS.items():
            assert rel.clubs[str(gid)]["twin"] == str(cid)
            key = str(C.SWAP_KEY+gid)
            assert rel.clubs[key]["name"] == f"Original club {gid}"
        previous = fixture(old_slots)
        previous["leagues"][0]["teams"] = ids
        migrated = B.previous_newlife_pins(previous)
        assert migrated == dict(zip(map(str,old_slots),ids))
        reordered = fixture(list(reversed(old_slots)))
        got,_ = B.newlife_tids(reordered["leagues"],base,migrated)
        assert got == dict(zip(old_slots,ids))

    if official:
        rel = N.Release(official)
        rel.use_tables(B.game_info(base))
        assert all(rel.clubs[str(gid)]["twin"] == str(cid) and str(C.SWAP_KEY+gid) in rel.clubs
                   for gid,cid in SWAPS.items())
    print("NewLife catalog regressions passed")


if __name__ == "__main__":
    main(*sys.argv[1:])

