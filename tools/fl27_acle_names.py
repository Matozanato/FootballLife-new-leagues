import sys
from pathlib import Path

import pesdb
from fl27_cupmode_big import PESDB


def export_names(game, output):
    teams = pesdb.team_rows(pesdb.wesys_unpack((game / PESDB / "Team.bin").read_bytes()))
    with output.open("w", encoding="utf-8") as stream:
        for team, row in sorted(teams.items()):
            name = " ".join(row["name"].split())
            if name:
                stream.write(f"{team}\t{name}\n")


if __name__ == "__main__":
    export_names(Path(sys.argv[1]), Path(sys.argv[2]))