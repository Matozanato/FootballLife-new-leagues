"""Build, rebuild and update a synthetic catalog world in a caller-provided isolated FL27 game."""
import csv
import io
import json
from pathlib import Path
import re
import struct
import sys
import zipfile

import leaguebuilder as B
import newlife_catalog as Catalog
import newlife_runtime as Runtime
import lbplayers as P
import mkworld as W
import pesdb
from modstudio import newlife as N

IDS = [98304, 114687, 114688, 115001, 120000, 130000, 131071, 131072, 163840, 190001, 199998, 199999]


def release(folder, ids, version, roster=18, with_crest=True):
    folder.mkdir(exist_ok=True)
    clubs, players = io.StringIO(), io.StringIO()
    cw, pw = csv.writer(clubs), csv.writer(players)
    cw.writerow(["newlife_id","in_game","name","country","league","home_kit","away_kit","game_id","game_names"])
    pw.writerow(["newlife_id","game_id","name","birth_date","club_id",*P.FIELDS])
    for i,cid in enumerate(ids):
        league = "Capacity League" if len(ids)<50 else f"Catalog Division {i//20}"
        cw.writerow([cid,0,f"Capacity Club {cid:06d}",200,league,"plain #e01838 #f0f0f0 #141414","", "", ""])
        for j in range(roster if isinstance(roster,int) else roster(i)):
            row = {k: add + min(55, (1 << width) - 1) if add else min(2, (1 << width) - 1) for k, (_, width, add) in P.E.FIELDS.items()}
            row.update({"Registered Position":"GK" if j<2 else "CF","Height (cm)":180,"Weight (kg)":75,
                        "Age":25,"Nationality":200,"Stronger Foot":"R"})
            pw.writerow([400000+(i*(roster if isinstance(roster,int) else 30)+j),"",f"Synthetic Player {i}-{j}","2001-01-01",cid,*[row[k] for k in P.FIELDS]])
    with zipfile.ZipFile(folder/f"NewLife-{version}-Synthetic.newlife","w",zipfile.ZIP_DEFLATED) as z:
        z.writestr(Catalog.V2_MANIFEST,json.dumps({"name":"NewLife Database","version":version,"format":2,
                   "min_reader":Runtime.MIN_READER,"runtime_safety":Runtime.VERSION,"min_game":Catalog.MIN_GAME,
                   "blocks":{"players":[400000,999999],"teams":[98304,199999]}}))
        z.writestr("clubs.csv",clubs.getvalue())
        z.writestr("players.csv",players.getvalue())
        if with_crest:
            # Use a standard library-generated RGB PNG with verified CRCs.
            import zlib
            def chunk(name,data):
                return struct.pack(">I",len(data))+name+data+struct.pack(">I",zlib.crc32(name+data))
            png=b"\x89PNG\r\n\x1a\n"+chunk(b"IHDR",struct.pack(">IIBBBBB",16,16,8,2,0,0,0))
            png+=chunk(b"IDAT",zlib.compress((b"\0"+b"\xaf\x20\x34"*16)*16))+chunk(b"IEND",b"")
            z.writestr("crests/131072.png",png)


def fixture(ids, version):
    folder=ROOT/f"release-{version}"
    release(folder,ids,version)
    return N.Release(str(folder), GAME)


def runtime_ids(world):
    raw=pesdb.wesys_unpack((Path(world)/"common/etc/pesdb/Team.bin").read_bytes())
    return {struct.unpack_from("<I",raw,k+W.T_ID)[0] for k in range(0,len(raw),W.T_REC)}


def world_build():
    B.use_game(GAME)
    info=B.game_info(BASE)
    first=fixture(IDS,"1.7t1")
    assert str(131072) in first.clubs and len(first.squad(str(199999)))==18
    assert first.crest("131072") and Path(first.crest("131072")).is_file()
    rec={"world":"CatalogCapacityTest","leagues":[]}
    rows=first.leagues(lambda _: "Andorra", info)
    N.add_league(rec,first,rows[0],info=info)
    assert set(rec["leagues"][0]["newlife"]["clubs"])==set(IDS)
    # A standalone selection uses the same catalog key and creates a squad.
    hand={"leagues":[{"name":"Hand Test","country":"Andorra","clubs":12,"legs":2}]}
    N.put_club(hand,first,hand["leagues"][0],3,"131072",info)
    assert hand["leagues"][0]["newlife"]["clubs"][3]==131072
    assert hand["players"][P.new_key("Hand Test",3)]
    pins,_=B.newlife_tids(rec["leagues"],BASE)
    print("SELECTED",len(first.clubs),"ALLOCATED",len(pins),sorted(pins.items()),flush=True)
    assert set(pins) == set(IDS)
    assert B.pin_newlife(rec,BASE)
    pristine=json.loads(json.dumps(rec))
    pl=B.plan(pristine,BASE)
    wd=B.build(pl,BASE,GAME,replace=True)
    have=runtime_ids(wd)
    assert set(pins.values())<=have and not set(IDS)&have
    assert max(pins.values())<=B.CLUB_ID_MAX
    print("BUILD OK",wd,flush=True)
    back=B.recipe_from_plan(json.loads(json.dumps(pl)),BASE)
    np,_=B.newlife_tids(back["leagues"],BASE,back["newlife_ids"])
    assert np==pins
    assert back["newlife_requirements"]["min_game"]==Catalog.MIN_GAME
    back["world"]=pristine["world"]
    back["leagues"][0]["club_names"][0]="Capacity Club Renamed"
    pl2=B.plan(back,BASE,prev=pl)
    wd2=B.build(pl2,BASE,GAME,replace=True)
    assert runtime_ids(wd2)==have
    print("REBUILD OK",flush=True)
    updated_ids=IDS[:-1]+[199997]
    second=fixture(updated_ids,"1.7t2")
    rr=second.leagues(lambda _: "Andorra",info)
    N.update_league(back,second,back["leagues"][0],rr,info=info,keep=False)
    newpins,_=B.newlife_tids(back["leagues"],BASE,back["newlife_ids"],new_avoid=set(pins.values()))
    assert set(newpins)==set(updated_ids)
    assert all(newpins[i]==pins[i] for i in set(updated_ids)&set(IDS))
    assert newpins[199997]!=pins[199999]
    B.pin_newlife(back,BASE)
    pl3=B.plan(back,BASE,prev=pl2)
    wd3=B.build(pl3,BASE,GAME,replace=True)
    assert set(newpins.values())<=runtime_ids(wd3) and not set(updated_ids)&runtime_ids(wd3)
    assert back["newlife_ids"]["199999"]==pins[199999]
    print("UPDATE OK",newpins,flush=True)
    verify_assets(wd3, newpins)


def verify_assets(world, mapping):
    import mkkits
    root = Path(world)
    squads = P.Squads(str(root / "common/etc/pesdb"))
    assert all(len(squads.by_club[tid]) >= 18 for tid in mapping.values())
    assert not set(mapping) & set(squads.by_club)
    marker = (root / "fl26world.txt").read_text(encoding="utf-8")
    assert not any(re.search(rf"(?<!\d){cid}(?!\d)", marker) for cid in mapping)
    tid = mapping[131072]
    assert (root / f"common/render/symbol/flag/e_{tid:06d}_r.png").is_file()
    folder, tag = mkkits.kit_key(tid)
    uniforms = root / "common/character0/model/character/uniform/team" / str(folder)
    assert any(uniforms.glob(tag + "*.bin"))
    print("Runtime squad, crest, kit and world file ownership verified", flush=True)



if __name__ == "__main__":
    BASE, GAME, scratch = map(lambda value: str(Path(value).resolve()), sys.argv[1:])
    if not (Path(GAME) / ".newlife-catalog-test").is_file():
        raise SystemExit("Use a disposable FL27 installation marked .newlife-catalog-test")
    ROOT = Path(scratch)
    ROOT.mkdir(parents=True, exist_ok=True)
    world_build()
