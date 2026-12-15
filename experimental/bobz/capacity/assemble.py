"""Build a private, append-only world from complete replacement tables."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile

from audit import REC, audit, require
from formato import read_world
from records import cid, index

DATABASE = Path("common/etc/pesdb")
RECIPE = Path("fl26world.txt")


def sha256(path):
    with path.open("rb") as file:
        digest = hashlib.sha256()
        for chunk in iter(lambda: file.read(1048576), b""):
            digest.update(chunk)
        return digest.digest()


def validate_recipe(root):
    _, leagues, _ = read_world(root / RECIPE)
    db = root / DATABASE
    regs = index(db / "CompetitionRegulation.bin", "CompetitionRegulation")
    entries = index(db / "CompetitionEntry.bin", "CompetitionEntry")
    fields = {}
    for row in entries.values():
        fields.setdefault(cid(row, 8, 11), set()).add(row[:4])
    require(leagues, "Expected at least one league")
    for rid, league in leagues.items():
        require(rid in regs, "Missing league regulation")
        comp = cid(regs[rid], 8, 2320)
        require(league.get("cid") == comp, "Wrong league competition")
        require(league.get("clubs", 0) > 0 and league["clubs"] == len(fields.get(comp, ())),
                "Wrong participant count")
        seen = set()
        while rid is not None:
            require(rid in leagues and rid not in seen, "Invalid division chain")
            seen.add(rid)
            rid = leagues[rid].get("above")


def assemble(base, edits, out):
    require(not out.is_symlink(), "Destination is a link")
    out = out.resolve()
    for origin in (base, edits):
        require(not out.is_relative_to(origin.resolve()) and not origin.resolve().is_relative_to(out),
                "Overlapping paths")
    require(not out.exists(), "Destination exists")
    files = [RECIPE, *(DATABASE / (name + ".bin") for name in REC)]
    sources = {rel: (edits if (edits / rel).exists() else base) / rel for rel in files}
    expected = {rel: sha256(source) for rel, source in sources.items()}
    audit(base / DATABASE, edits / DATABASE)
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        stage = Path(temp) / "world"
        (stage / DATABASE).mkdir(parents=True)
        for rel, source in sources.items():
            shutil.copyfile(source, stage / rel)
            require(sha256(stage / rel) == expected[rel], "Source changed during assembly")
        result = audit(base / DATABASE, stage / DATABASE)
        validate_recipe(stage)
        require(not out.exists() and not out.is_symlink(), "Destination appeared")
        stage.rename(out)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("base", "edits", "out"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(assemble(args.base, args.edits, args.out))
