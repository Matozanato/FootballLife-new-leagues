"""Check the private host build in a fresh Python process. Never installs it."""
from pathlib import Path
import argparse
import ctypes
import hashlib
import json
import pefile
import re
import sys


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("build", type=Path)
    args = cli.parse_args()
    folder = args.build.resolve()
    path = folder/"fl26brasil.dll"
    report = json.loads((folder/"build.json").read_text(encoding="utf8"))
    if not report.get("sha256") or hashlib.sha256(path.read_bytes()).hexdigest() != report["sha256"]:
        sys.exit("DLL differs from the local build")
    guide = Path(__file__).with_name("EXPORTS.md").read_text(encoding="utf8")
    expected = set(re.findall(r"\b((?:fl26|qa)_\w+)\(", guide))
    with pefile.PE(str(path)) as image:
        exports = {symbol.name.decode("ascii") for symbol in image.DIRECTORY_ENTRY_EXPORT.symbols}
    if len(expected) != 194 or expected != exports:
        sys.exit("Unexpected DLL export set")
    # Only run this on a trusted local build. Do not call the installation exports.
    dll = ctypes.CDLL(str(path))

    def check(name, words, result):
        fn = getattr(dll, name)
        fn.argtypes = [ctypes.POINTER(ctypes.c_uint32), ctypes.c_int]
        fn.restype = ctypes.c_int
        actual = fn((ctypes.c_uint32 * len(words))(*words), len(words))
        if actual != result:
            sys.exit(f"{name}: expected {result}, got {actual}")

    grid = [991, 514, 2, 2, 1, 99001, 99003, 2, 99003, 99001]
    check("fl26_swiss_brgrid", grid, 2)
    check("fl26_swiss_brgrid", grid, 2)
    grid[1] = 2
    check("fl26_swiss_brgrid", grid, 0)
    days = [2042, 2048, 99001, 99002, 12, 17]
    check("fl26_swiss_br_fixture_days", days, 1)
    check("fl26_swiss_br_fixture_days", days + days[1:], 0)
    days[-1] = 365
    check("fl26_swiss_br_fixture_days", days, 0)
    print("194 export names and six grid and calendar calls passed")


if __name__ == "__main__":
    main()
