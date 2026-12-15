"""Offline policy for generating a fresh Sider module list."""
from pathlib import Path
import re
import sys


def plan(version, lines):
    if version != "0.5.0":
        raise ValueError("Unverified version. No profile generated.")
    result = []
    for line in lines:
        name = line.strip()
        if not name:
            continue
        if not re.fullmatch(r"[A-Za-z0-9_-]+[.]lua", name, re.I | re.ASCII):
            raise ValueError("Expected one Lua basename per line.")
        if name.lower() in {"fl26perf.lua", "fl26perf_boot.lua", "loadingfix.lua", "fl26caps_fast.lua"}:
            print("Excluded conflicting module", name, file=sys.stderr)
            continue
        if name.lower() in {x.lower() for x in result}:
            raise ValueError("Duplicate module")
        result.append(name)
    if "fl26compcache.lua" not in [x.lower() for x in result]:
        raise ValueError("Missing upstream cache module")
    return result


if __name__ == "__main__":
    try:
        print(*plan(sys.argv[1], sys.stdin), sep="\n")
    except (IndexError, ValueError) as exc:
        sys.exit(str(exc))
