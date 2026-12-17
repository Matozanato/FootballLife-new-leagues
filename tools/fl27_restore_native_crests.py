# -*- coding: utf-8 -*-
"""Give the game's own clubs their crests back.

    python tools/fl27_restore_native_crests.py <game dir> <team ids .json> <backup dir> [--apply]

On 27/11 a batch wrote the country's flag over the crest of clubs the game already has a crest
for (Data/dt15_x64.cpk). For every club in the list, this moves the files of that batch out of
livecpk/_FL26Fusion into the backup, so the game's own crest shows again. National teams must
not be in the list. Without --apply it only counts.
"""
import datetime
import json
import shutil
import sys
from pathlib import Path

BATCH = "2026-11-27 20:27"


def main():
    game, ids, backup = Path(sys.argv[1]), json.loads(Path(sys.argv[2]).read_text()), Path(sys.argv[3])
    flags = game / "SiderAddons/livecpk/_FL26Fusion/common/render/symbol/flag"
    wanted = set(ids)
    files, clubs = [], set()
    for path in flags.glob("e_*"):
        number = path.name[2:8]
        if not number.isdigit() or int(number) not in wanted:
            continue
        stamp = datetime.datetime.fromtimestamp(path.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
        if stamp == BATCH:
            files.append(path)
            clubs.add(int(number))
    print("clubes:", len(clubs), "archivos:", len(files), "sin tanda:", len(wanted - clubs))
    if "--apply" in sys.argv:
        backup.mkdir(parents=True, exist_ok=True)
        for path in files:
            shutil.move(str(path), str(backup / path.name))
        print("movidos a", backup)


if __name__ == "__main__":
    main()
