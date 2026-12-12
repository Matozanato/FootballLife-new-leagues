"""Stage the Colombian BetPlay calendar and Cup mode fields from the installed world."""
import argparse
import re
import shutil
from datetime import datetime
from pathlib import Path

import mkleague as m
import pesdb

NAMES = {
    126: "Copa Colombia - BetPlay",
    530: "Liga BetPlay I - Fase final",
    531: "Liga BetPlay II - Cuadrangulares",
    532: "Liga BetPlay II - Final",
    533: "Torneo BetPlay I - Cuadrangulares",
    534: "Torneo BetPlay I - Final",
    535: "Torneo BetPlay II - Cuadrangulares",
    536: "Torneo BetPlay II - Final",
    537: "Torneo BetPlay - Gran Final",
    538: "Torneo BetPlay - Repechaje",
    539: "Copa Colombia - Grupos",
}
CLASSICS = [(1258,2657),(2193,2210),(1257,2650),(5370,2284),(5208,2194),
            (2285,5210),(2361,2651),(2195,5373),(5371,2654),(5207,2653)]


def stage(game):
    mods = game / "SiderAddons/modules"
    root = game / "SiderAddons/livecpk/_FL26Fusion"
    raw = pesdb.wesys_unpack((root / "common/etc/pesdb/CompetitionEntry.bin").read_bytes())
    size = pesdb.REC["CompetitionEntry"]
    m.CID_WIDE = True
    teams = {122: [], 853: []}
    for i in range(0,len(raw),size):
        row = raw[i:i+size]
        cid = m.ent_cid(row)
        if cid in teams:
            teams[cid].append(int.from_bytes(row[:4],"little"))
    a,b = teams.values()
    if len(a)!=20 or len(b)!=16 or len(set(a+b))!=36 or 0 in a+b:
        raise ValueError("Expected 20 + 16 distinct clubs")
    fields = {126:a+b,530:a[:8],531:a[:8],532:a[:2],533:b[:8],534:b[:2],
              535:b[:8],536:b[:2],537:b[:2],538:b[:2],539:a[8:]+b[8:]}
    changes = {}
    for folder in (mods,root):
        path = folder / "fl26world.txt"
        text = path.read_bytes().decode("utf8")
        text,n = re.subn(r"(?m)^(league 2011 cid=853 .*? cup=126 .*?cupn=)(?:32|36) ",r"\g<1>36 ",text)
        if n!=1 or re.search(r"(?m)^\s*classic\s+(168|169)\b",text):
            raise ValueError(path)
        days = [25+7*i for i in range(15)] + [199+7*i for i in range(15)]
        days[14],days[-1] = 120,297
        line = "sline fl26_swiss_ldates 2011 30 " + " ".join(map(str,days))
        if "sline fl26_swiss_ldates 2011 " not in text:
            text = text.rstrip()+"\n"+line+"\n"
        if set(a)=={i for pair in CLASSICS for i in pair} and "# classic 168 " not in text:
            for reg in (168,169):
                pairs = CLASSICS if reg==168 else [pair[::-1] for pair in CLASSICS]
                text += f"# classic {reg} " + " ".join(str(x) for pair in pairs for x in pair)+"\n"
        changes[path] = text.encode()
    for file in ("fl26cups.txt","fl26cupfolders.txt","fl26cupnations.txt"):
        path = mods / file
        text = path.read_bytes().decode("utf8")
        for reg,name in NAMES.items():
            cid = 123 if reg==126 else reg+1428
            if file=="fl26cups.txt":
                prefix = f"cup {cid} {reg} name="
                pattern,line = prefix+".*",prefix+name
            elif file=="fl26cupfolders.txt":
                pattern = rf"folder .*\|{cid}\|{reg}\|.*"
                line = f"folder Nacional|Colombia|Mayores|Copa|{cid}|{reg}|{name}"
            else:
                pattern = f"nations {reg} .*"
                line = f"nations {reg} " + " ".join(map(str,fields[reg]))
                if not re.search("(?m)^"+pattern,text):
                    text = text.rstrip()+"\n"+line+"\n"
            text,n = re.subn("(?m)^"+pattern,line,text)
            if n!=1:
                raise ValueError((path,reg,n))
        changes[path] = text.encode()
    return changes


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("game",type=Path)
    parser.add_argument("--apply",type=Path,metavar="BACKUP_ROOT")
    args = parser.parse_args()
    changes = {p:b for p,b in stage(args.game).items() if p.read_bytes()!=b}
    print("BetPlay:",len(changes),"changes")
    if not args.apply or not changes:
        return
    dest = args.apply / datetime.now().strftime("betplay-%Y%m%d-%H%M%S")
    dest.mkdir(parents=True)
    for p in changes:
        backup = dest / p.relative_to(args.game)
        backup.parent.mkdir(exist_ok=True,parents=True)
        shutil.copy2(p,backup)
    print(dest)
    for p,b in changes.items():
        p.write_bytes(b)


if __name__=="__main__":
    main()
