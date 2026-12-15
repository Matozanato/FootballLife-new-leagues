"""Assemble private dependencies from a verified local installation. Does not run Sider."""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
PIN = "1da8ac5a5afe6b4e8514bfa8ef13d61715163bb3"
cli = argparse.ArgumentParser(description=__doc__)
for key in ("game", "pack_modules", "studio_clone", "zig15", "zig16", "output"):
    cli.add_argument(key, type=lambda x: Path(x).resolve())
cli.add_argument("--world", default="_Example")
cli.add_argument("--with-host", action="store_true", help="Compile the private host in a separate directory")
cli.add_argument("--team-map", type=lambda x: Path(x).resolve())
args = cli.parse_args()
if args.team_map and not args.with_host:
    cli.error("--team-map requires --with-host so both modules use the same keys")
options = ["--team-map", args.team_map] if args.team_map else []
out = args.output


def run(*cmd, cwd=out):
    subprocess.run(cmd, cwd=cwd, check=True)


def check(path, digest):
    if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
        sys.exit("Unexpected SHA-256 for " + path.name)


def build(component, *params):
    run(sys.executable, "-B", ROOT/component/"build.py", *params, out/component, *(options if component=="join" else []))


check(args.game, "b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b")
match = args.pack_modules/"fl26match.dll"
swiss = args.pack_modules/"fl26swiss.dll"
check(match, "9324327262a50a5f10b96048ddfde9eae81914463bfd87cdf577179775856e8f")
check(swiss, "a2480e0857177cc184ed5a48a95a9cd5eb63a502efcc388821aa74e500015fc9")
for zig, version in [(args.zig15, "0.15.2"), (args.zig16, "0.16.0")]:
    if subprocess.check_output([zig, "version"], text=True).strip() != version:
        sys.exit("Expected Zig " + version)
if any(out.is_relative_to(p) for p in (ROOT, args.game.parent, args.pack_modules, args.studio_clone)):
    sys.exit("Place output outside input trees")
out.mkdir()
modules = out/"modules"
modules.mkdir()
runtime = ROOT/"runtime"
run(sys.executable, "-B", runtime/"fl26match_gemeos.py", match, out/"pass1.dll")
run(sys.executable, "-B", runtime/"fl26match_post.py", out/"pass1.dll", modules/"fl26match.dll")
check(modules/"fl26match.dll", "b7e8671a38a6b7d8e422a78e1a838981c788aa534fce763ead1f52765d541c8d")
run(sys.executable, "-B", runtime/"montar_swiss.py", swiss, modules/"fl26swiss.dll")
check(modules/"fl26swiss.dll", "0171d2df40a3f4193653f0857b11317533d6e69226aecec45950385db5a133c1")
build("join", args.game, modules/"fl26swiss.dll", args.zig15)
build("regen", args.game, args.zig15)
build("clubs", args.game, args.studio_clone, args.zig15, args.zig16)
run(sys.executable, "-B", ROOT/"loader/build_loader.py", args.game, args.world, out/"loader")
for name in ("join/fl26join.dll", "join/fl26joindll.lua", "regen/fl26regen.dll",
             "clubs/fl26clubs.dll", "clubs/fl26confgroups.dll", "loader/brasil_config.lua"):
    shutil.copyfile(out/name, modules/Path(name).name)
# Apply each delta against the exact upstream blob, independently of local checkout edits.
stage = out/"studio"
run("git", "init", "--quiet", stage)
for name in ("fl26match", "fl26swiss", "fl26clubs", "fl26confgroups", "fl26comptab", "fl26regen"):
    directory = "sider" if name in ("fl26match", "fl26regen") else "sider/experimental"
    rel = directory + "/" + name + ".lua"
    src = stage/rel
    src.parent.mkdir(parents=True, exist_ok=True)
    src.write_bytes(subprocess.check_output(["git", "-C", args.studio_clone, "show", PIN + ":" + rel]))
    run("git", "-c", "core.autocrlf=false", "apply", "--unidiff-zero", runtime/(name+".patch"), cwd=stage)
    shutil.copyfile(src, modules/src.name)
if args.with_host:
    run(sys.executable, "-B", ROOT/"host/native_build.py", args.game, modules/"fl26swiss.dll",
        args.zig15, out/"host", *options)
    sys.path.insert(0, str(ROOT/"host"))
    from slots import check_pair
    check_pair(modules, out/"host/fl26brasil.dll")
    print("Host built separately under host/. No installation performed.")
else:
    print("Private module subset built. Review the host and world prerequisites before use.")
