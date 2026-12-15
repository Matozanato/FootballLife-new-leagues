"""Build the offline host and exercise its tournament logic. Windows x64 only."""
from pathlib import Path
import argparse
import json
import subprocess
import sys

root = Path(__file__).resolve().parent
cli = argparse.ArgumentParser(description=__doc__)
cli.add_argument("zig", type=Path)
cli.add_argument("output", type=Path)
args = cli.parse_args()
zig, output = args.zig.resolve(), args.output.resolve()
if sys.platform != "win32" or subprocess.check_output([zig, "version"], text=True).strip() != "0.15.2":
    sys.exit("Use Windows x64 and Zig 0.15.2")
if output.is_relative_to(root.parent):
    sys.exit("Use a new output folder outside this repository")
output.mkdir()
cmd = [zig, "cc", "-DBOBZ_HOST_OFFLINE", "-target", "x86_64-windows-gnu", "-O0",
       "-UNDEBUG", "-I", root/"src", root/"test_host.c", "-lkernel32", "-o", "host_test.exe"]
subprocess.run(cmd, cwd=output, check=True)
subprocess.run([output/"host_test.exe"], cwd=output, check=True)
adapter = root.parent / "rules" / "rules.py"
example = adapter.with_name("example.json")
plan = json.loads(subprocess.check_output([sys.executable, "-IB", adapter], input=example.read_bytes()))
grid = [output/"host_test.exe", "--grid"]
words = plan["schedule"]
result = subprocess.check_output(grid, input=" ".join(map(str, words)), text=True, cwd=output)
if result.splitlines()[1:] != ["991,1,99001,99003,1", "991,2,99003,99001,2"]:
    sys.exit("Native schedule differs from the example")
words[1] &= ~512
if subprocess.run(grid, input=" ".join(map(str, words)), text=True, cwd=output).returncode != 3:
    sys.exit("Return leg was accepted without its flag")
print(result)
