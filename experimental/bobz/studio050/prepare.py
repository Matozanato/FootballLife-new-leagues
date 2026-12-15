"""Stage Studio 0.5.0 in a new private directory and run synthetic checks."""
import argparse
import io
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
PIN = "c0b8844463ea6c64b86bb08c20e335d2a6db030b"


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("studio", "output"):
        cli.add_argument(arg, type=lambda s: Path(s).resolve())
    cli.add_argument("--zig16", type=lambda s: Path(s).resolve())
    args = cli.parse_args()
    out = args.output
    if out.exists() or any(out.is_relative_to(p) for p in (ROOT, args.studio)):
        cli.error("Use a new output folder outside both repositories")
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith("FL26_")}
    env.update(FL26_DIR=str(out/"empty"), FL26_EXE=str(out/"empty/missing.exe"),
               FL26_PESDB="", FL26_SIDER=str(out/"empty"), FL26_OUT=str(out/"results"))

    def run(*cmd):
        subprocess.run(cmd, cwd=out, env=env, check=True)

    patches = [HERE/(name+".patch") for name in
               ("capacity", "fl26clubs", "fl26comptab", "fl26confgroups", "fl26regen", "fl26swiss")]
    patches.append(ROOT/"runtime/fl26match.patch")
    lua = ["sider/experimental/fl26"+n+".lua" for n in ("clubs", "comptab", "confgroups", "swiss")]
    files = lua + ["sider/fl26match.lua", "sider/fl26regen.lua",
                   "tools/native/fl26chain.c", "tools/native/fl26layout.h"]
    archive = subprocess.check_output(["git", "-C", args.studio, "archive", "--format=tar",
                                       PIN, "tools/*.py", *files])
    out.mkdir()
    (out/".gitignore").write_text("*\n", encoding="ascii")
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for item in tar:
            if not item.isfile():
                continue
            if item.name not in files and not (item.name.startswith("tools/") and item.name.endswith(".py")):
                continue
            target = (out/item.name).resolve()
            if not target.is_relative_to(out):
                raise ValueError(item.name)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(tar.extractfile(item).read().replace(b"\r\n", b"\n"))
    # Running outside either checkout keeps the input trees read-only.
    run("git", "init", "--quiet")
    for patch in patches + [HERE/"chain.patch"]:
        extra = ["--directory=tools/native"] if patch.name == "chain.patch" else []
        apply = ["git", "-c", "core.autocrlf=false", "apply", "--unidiff-zero", *extra]
        run(*apply, "--check", patch)
        run(*apply, patch)
        run(*apply, "--reverse", "--check", patch)
        print("Applied and reverse-checked", patch.name, flush=True)
    shutil.copyfile(ROOT/"capacity/growthprof.py", out/"tools/growthprof.py")
    for name in ("ascenso_chain.h", "ascenso_chain_movimentos.h"):
        shutil.copyfile(ROOT/"chain"/name, out/"tools/native"/name)
    run(sys.executable, "-B", HERE/"check_lua.py")
    run(sys.executable, "-B", HERE/"probe_cids.py", out, "--limit", "4096")
    run(sys.executable, "-B", "tools/test_cidwide.py")
    run(sys.executable, "-B", ROOT/"capacity/test_pyramid.py")
    if args.zig16:
        run(sys.executable, "-B", ROOT/"chain/build.py", args.studio, args.zig16,
            out/"chain-test", "--studio050")
    else:
        print("Native build skipped. Supply --zig16 to compile the promotion chain.")


if __name__ == "__main__":
    main()
