"""Read Git objects, compare patch inputs and check applicability in scratch space."""
import argparse
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
BASE = "1da8ac5a5afe6b4e8514bfa8ef13d61715163bb3"
CHAIN = "7189e862338248c8d3a18011d640317cb21ca581"
TARGET = "c0b8844463ea6c64b86bb08c20e335d2a6db030b"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("studio", type=Path)
    parser.add_argument("revision", nargs="?", default=TARGET)
    parser.add_argument("--studio050", action="store_true",
                        help="Check the reviewed 0.5.0 patch set instead of the legacy set")
    args = parser.parse_args()

    def git(*cmd):
        return subprocess.check_output(["git", "-C", args.studio, *cmd])

    commit = git("rev-parse", "--verify", "--end-of-options",
                 args.revision + "^{commit}").decode().strip()
    print("Candidate", commit)
    patches = sorted((ROOT / "runtime").glob("*.patch"))
    patches += [ROOT / "capacity/capacity.patch", ROOT / "chain/chain.patch"]
    if args.studio050:
        patches = [p if p.stem == "fl26match" else ROOT/"studio050"/p.name for p in patches]
    for patch in patches:
        chain = patch.stem == "chain"
        base = TARGET if args.studio050 else (CHAIN if chain else BASE)
        paths = [line[6:] for line in patch.read_text(encoding="utf8").splitlines()
                 if line.startswith("--- a/")]
        if not paths or any(Path(p).is_absolute() or ".." in Path(p).parts for p in paths):
            raise ValueError("Unexpected patch paths")
        with TemporaryDirectory() as folder:
            subprocess.run(["git", "init", "--quiet"], cwd=folder, check=True)

            def check():
                return subprocess.run(["git", "-c", "core.autocrlf=false", "apply",
                                       "--check", "--unidiff-zero", patch],
                                      cwd=folder, capture_output=True).returncode == 0

            def inputs(rev):
                result = {}
                for name in paths:
                    path = "tools/native/" + name if chain else name
                    if git("ls-tree", rev, "--", path):
                        data = git("show", rev + ":" + path)
                        result[name] = data.replace(b"\r\n", b"\n") if chain else data
                return result

            def populate(files):
                for name, data in files.items():
                    dst = Path(folder) / name
                    dst.parent.mkdir(parents=True, exist_ok=True)
                    dst.write_bytes(data)

            baseline = inputs(base)
            if len(baseline) != len(paths):
                raise ValueError("Missing pinned source for " + patch.name)
            populate(baseline)
            if not check():
                raise ValueError("Failed pinned control for " + patch.name)
            candidate = inputs(commit)
            changed = [p for p in paths if candidate.get(p) != baseline[p]]
            populate(candidate)
            status = "missing" if len(candidate) < len(paths) else "pass" if check() else "fail"
            print(patch.name, "control=pass", "candidate=" + status,
                  "review=" + (",".join(changed) or "none"))


if __name__ == "__main__":
    main()
