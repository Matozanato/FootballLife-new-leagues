"""Run synthetic developer checks. No game, DLL inputs or network required."""
from pathlib import Path
import argparse
import os
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
PYTHON = ("test_tools.py", "capacity/test_audit.py", "countries/test_clubes.py",
          "runtime/test_swiss.py", "calendar/test_audit_calendar.py", "national/test_mundial.py",
          "national/test_routes.py",
          "capacity/test_assemble.py", "host/test_slots.py", "utilities/test_matching.py")
NATIVE = ("check.c", "native/season.c", "native/test_verde.c", "countries/routes_test.c",
          "calendar/test_calendar.c", "calendar/test_group_fixture.c", "persistence/test_store.c",
          "career/test_records.c", "calendar/test_grid_capacity.c", "loading/test_loading.c",
          "pk32/test_pk32.c")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--python-only", action="store_true")
    args = parser.parse_args()
    for script in PYTHON:
        print(script, flush=True)
        subprocess.run([sys.executable, "-B", script], cwd=ROOT, check=True)
    if args.python_only:
        return
    env = dict(os.environ)
    for key in ("CL", "_CL_"):
        env.pop(key, None)
    with TemporaryDirectory() as temp:
        for source in NATIVE:
            path = ROOT / source
            subprocess.run(["cl", "/nologo", "/std:c11", "/utf-8", "/UNDEBUG", str(path)],
                           cwd=temp, env=env, check=True)
            subprocess.run([Path(temp) / (path.stem + ".exe")], cwd=temp, check=True)
    print(f"{len(PYTHON)} Python suites and {len(NATIVE)} C programs passed offline.")


if __name__ == "__main__":
    main()
