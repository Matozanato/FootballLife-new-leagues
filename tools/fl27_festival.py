import argparse
import json
import re
from pathlib import Path

import pesdb


BLOCKS = ("ABCDEFGH", "JKLMNOPQ", "RSTUWXYZ", ("AB", "AC", "AD", "AE", "AF"), ("AA", "I", "V"))
LETTERS = list("ABCDEFGHIJKLMNOPQRSTUVWXYZ") + ["AA", "AB", "AC", "AD", "AE", "AF"]


def calendar(teams):
    ring = teams + ([None] if len(teams) % 2 else [])
    rounds = []
    for _ in range(len(ring) - 1):
        rounds.append([[a, b] for a, b in zip(ring[:len(ring)//2], reversed(ring)) if a and b])
        ring = [ring[0], ring[-1], *ring[1:-1]]
    return rounds


def load(sider):
    mods = sider / "modules"
    teams = pesdb.team_rows(pesdb.load("Team", sider / "livecpk/_FL26Fusion/common/etc/pesdb"))
    cups = {}
    for line in (mods / "fl26world.txt").read_text(encoding="utf8").splitlines():
        if line.startswith("ccup ") and "Mundial Sub-15" in line:
            cups[int(line.split()[1])] = dict(re.findall(r"(\w+)=([^ ]+)", line))
    groups, seen, issues = {}, {}, []
    for reg, labels in enumerate(BLOCKS, 759):
        cup = cups[reg if reg in cups else reg + 3072]
        size = int(cup["group_size"])
        ids = list(map(int, cup["clubs"].split(",")))
        if len(ids) != len(labels)*size or int(cup["groups"]) != len(labels):
            raise ValueError(reg)
        for i, label in enumerate(labels):
            rows = []
            for tid in ids[i*size:(i+1)*size]:
                name = re.sub(r"(?i) sub-15$", "", teams[tid]["name"])
                if tid in seen:
                    issues.append(f"{name}: {seen[tid]} y {label}")
                    name = "Plaza por confirmar"
                else:
                    seen[tid] = label
                rows.append(name)
            groups[label] = rows
    paths = []
    for reg, cup in sorted(cups.items()):
        if "from" in cup:
            sources = [x.split(":") for x in cup["from"].split(",")]
            for parent, kind, index, outcome in sources:
                if int(parent) not in cups or outcome not in ("w", "l"):
                    raise ValueError(reg)
            paths.append([reg, int(sources[0][0]), sources[0][3], len(sources)])
    seeds = next(line for line in (mods / "fl26cupnations.txt").read_text().splitlines()
                 if line.startswith("nations 1 "))
    clubs = [teams[int(i)]["name"] for i in seeds.split()[2:]]
    return dict(groups={k: groups[k] for k in LETTERS}, issues=issues, clubs=clubs,
                rounds={k: calendar(groups[k]) for k in LETTERS}, paths=paths)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("sider", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = load(args.sider)
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    args.output.write_text(template.replace("__DATA__", json.dumps(data).replace("<", "\\u003c")), encoding="utf8")
    print(data["issues"], len(data["paths"]), "rutas de puestos")