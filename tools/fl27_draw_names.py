"""Build the domestic draw's private club labels from the installed team table."""
import argparse
from pathlib import Path

import pesdb


def build(sider, stage):
    mods = sider / "modules"
    teams = pesdb.team_rows(pesdb.load("Team", sider / "livecpk/_FL26Fusion/common/etc/pesdb"))
    ids = set()
    for name, marker, regs, start in (("big", "big", {"31", "272"}, 3),
                                      ("nations", "nations", {"126", "539"}, 2)):
        for line in (mods / f"fl26cup{name}.txt").read_text(encoding="utf8").splitlines():
            tokens = line.split()
            if len(tokens) > start and tokens[0] == marker and tokens[1] in regs:
                ids.update(map(int, tokens[start:]))
    if not ids or ids - teams.keys():
        raise ValueError("Missing draw teams")
    output = stage / "modules/fl27drawteams.txt"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text("".join(f"{i} {teams[i]['name']}\n" for i in sorted(ids)), encoding="utf8")
    for catalog, key in (("fl26cups.txt", "cup 24 31 name="),
                         ("fl26cupfolders.txt", "folder Nacional|Brasil|Mayores|Copa|24|31|")):
        data = (mods / catalog).read_bytes()
        old = (key + "Copa de Brasil").encode()
        new = (key + "Copa do Brasil (128)").encode()
        if data.count(old) + data.count(new) != 1:
            raise ValueError(f"Unexpected Brazil entry: {catalog}")
        (output.parent / catalog).write_bytes(data.replace(old, new))
    print(f"{len(ids)} club labels")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("sider", type=Path)
    parser.add_argument("stage", type=Path)
    args = parser.parse_args()
    build(args.sider, args.stage)
