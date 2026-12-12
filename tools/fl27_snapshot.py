"""Capture or stage the FL27 Fusion overlay. Never writes to the game directory."""
import argparse
import hashlib
import json
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

FUSION = "livecpk/_FL26Fusion"
CONFIG = [
    f"modules/fl26{name}.txt"
    for name in ("world", "cupbig", "cupconf", "cupfolders", "cupmode", "cupnations",
                 "cups", "icclubs", "lang", "natrank")
] + [f"{FUSION}/fl26{name}.txt" for name in ("world", "selclubs", "sellist")]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def files(root, modules):
    yield root / "sider.ini"
    for name in modules:
        yield root / "modules" / name
    yield from sorted((root / "modules").glob("fl26*.dll"))
    for name in ("fl27acleboard.dll", "fl27acleteams.txt"):
        path = root / "modules" / name
        if path.is_file():
            yield path
    for path in sorted((root / FUSION).rglob("*")):
        if path.is_file() and ".bak" not in path.name and path.relative_to(root).as_posix() not in CONFIG:
            yield path


def capture(game, snapshot, archive):
    root = game / "SiderAddons"
    if snapshot.exists() or archive.exists():
        raise FileExistsError("Use new snapshot and ZIP paths")
    ini = (root / "sider.ini").read_bytes().decode("latin1")
    modules = re.findall(r'^\s*lua\.module\s*=\s*"(fl26[\w.]+\.lua)"', ini, re.M | re.I)
    if not modules or len(set(modules)) != len(modules):
        raise ValueError("Missing or duplicate modules")
    for path in (snapshot, archive):
        if path.resolve().is_relative_to(game.resolve()):
            raise ValueError("Keep output outside the game")
    info = {"modules": modules, "config": {}, "runtime": {}}
    for name in CONFIG:
        dest = snapshot / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        shutil.copyfile(root / name, dest)
        info["config"][name] = digest(dest)
    (snapshot / ".gitattributes").write_text("**/*.txt -text whitespace=cr-at-eol\n**/fl26world.txt -text whitespace=-blank-at-eol,cr-at-eol\n", encoding="ascii")
    archive.parent.mkdir(exist_ok=True, parents=True)
    with zipfile.ZipFile(archive, "x", allowZip64=True) as out:
        for path in files(root, modules):
            name = path.relative_to(root).as_posix()
            if not name.startswith(FUSION + "/common/render/"):
                info["runtime"][name] = digest(path)
            out.write(path, name)
        info["entries"] = len(out.infolist())
    info["archive_sha256"] = digest(archive)
    (snapshot / "manifest.json").write_text(
        json.dumps(info, indent=2, ensure_ascii=False) + "\n", encoding="utf8")
    print(archive, info["entries"], info["archive_sha256"])


def stage(snapshot, archive, dest, *, verify=False):
    if dest.exists():
        raise FileExistsError("Choose an empty, non-existent staging destination")
    info = json.loads((snapshot / "manifest.json").read_text(encoding="utf8"))
    if set(info["config"]) != set(CONFIG) or digest(archive) != info["archive_sha256"]:
        raise ValueError("Wrong archive or config list")
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        root = Path(tmp) / "SiderAddons"
        with zipfile.ZipFile(archive) as source:
            if len(source.infolist()) != info["entries"]:
                raise ValueError("Wrong file count")
            created = set()
            for item in source.infolist():
                name = item.filename
                if (not name.startswith(FUSION + "/common/render/") and name not in info["runtime"]
                        or "\\" in name or ":" in name or ".." in name.split("/") or name.startswith("/")):
                    raise ValueError(name)
                if verify and name.startswith(FUSION + "/common/render/"):
                    with source.open(item) as src:
                        while src.read(1024 * 1024):
                            pass
                    continue
                target = root / name
                if target.parent not in created:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    created.add(target.parent)
                with source.open(item) as src, target.open("xb") as dst:
                    shutil.copyfileobj(src, dst)
        for name in CONFIG:
            shutil.copyfile(snapshot / name, root / name)
        for name, expected in {**info["config"], **info["runtime"]}.items():
            if not (root / name).resolve().is_relative_to(root.resolve()) or digest(root / name) != expected:
                raise ValueError(name)
        if verify:
            print("Verified", info["entries"] + len(CONFIG), "files")
            return
        dest.mkdir()
        root.rename(dest / "SiderAddons")
    print("OK", dest, info["entries"] + len(CONFIG), "files")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("capture", "stage", "verify"))
    parser.add_argument("snapshot", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("directory", type=Path, help="Game for capture; new path for stage or temporary verification")
    args = parser.parse_args()
    if args.action == "capture":
        capture(args.directory, args.snapshot, args.archive)
    else:
        stage(args.snapshot, args.archive, args.directory, verify=args.action == "verify")


if __name__ == "__main__":
    main()