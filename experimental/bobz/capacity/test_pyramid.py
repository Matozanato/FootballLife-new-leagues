"""Exercise the real Studio table writer from a patched Studio checkout."""
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

sys.path.insert(0, str(Path.cwd() / "tools"))
import mkleague as m
import pesdb
from formato import read_world
from inventory import diagnostico, independent
from records import index, u32


def require(condition, message):
    if not condition:
        raise ValueError(message)


def run(root):
    m.CID_WIDE = True
    require(m.CID_LIMIT == 4096, "Apply capacity.patch first")
    base = root / "fiction"
    output = root / "Aurora"
    codes = ["FICTION_LEAGUE", "FICTION_CUP"]
    competitions = bytearray(2 * m.COMP)
    regulations = bytearray(2 * m.REG)
    for i, code in enumerate(codes):
        competitions[i*m.COMP + 5] = i + 1
        m.put(competitions, i*m.COMP + 8, code, 28)
        start = i*m.REG
        regulations[start+2] = regulations[start+8] = i + 1
        regulations[start+9] = 4 - i
        regulations[start+13] = (i + 1) * 16
        regulations[start+17] = 32
    base.mkdir()
    seed = bytearray(m.ENT)
    seed[:4] = (99001).to_bytes(4, "little")
    seed[8] = seed[9] = 1
    m.write_tables(base, competitions, regulations, seed)
    db = base / "common/etc/pesdb"
    teams = list(range(99001, 99017))
    rows = b"".join(bytes(8) + key.to_bytes(4, "little") + bytes(1520) for key in teams)
    (db / "Team.bin").write_bytes(pesdb.wesys_pack(rows))
    cmd = [sys.executable, "-B", str(Path(__file__).with_name("pyramid.py")), str(db)]

    def export(target, error=None):
        result = subprocess.run([*cmd, str(target), *codes], capture_output=True)
        if error:
            require(result.returncode and error in result.stderr, "Expected rejection " + repr(error))
        else:
            require(result.returncode == 0, repr(result.stderr))

    export(output)
    report = diagnostico(output)
    require(report["cids"][1203]["inscricoes"] == 16, "Wrong inventory")
    require(sum(independent(key) for key in range(65536)) == 574, "Wrong key count")
    recipe = output / "fl26world.txt"
    original = recipe.read_bytes()
    name, leagues, _ = read_world(recipe)
    require(name == "Aurora" and set(leagues) == {801, 802}, "Wrong recipe")
    for rid, tier in [(801, 1), (802, 2)]:
        row = leagues[rid]
        require((row["cid"], row["country"], row["region"], row["tier"], row["clubs"],
                 row["legs"]) == (1200+tier, 411, 60, tier, 8, 2), "Wrong division")
    require(leagues[802]["above"] == 801 and
            leagues[802]["promote"] == leagues[801]["demote"] == 3, "Wrong exchange")
    tables = output / "common/etc/pesdb"
    comps, regs, entries = [index(tables / (key + ".bin"), key)
                            for key in ("Competition", "CompetitionRegulation", "CompetitionEntry")]
    require(set(comps) == {1, 2, 1201, 1202, 1203} and set(regs) == {1, 2, 801, 802, 803}
            and len(entries) == 33, "Unexpected table keys or counts")
    for cid, expected in [(1201, teams[:8]), (1202, teams[8:]), (1203, teams)]:
        require(m.reg_cid(regs[cid-400]) == cid, "Wrong regulation link")
        actual = sorted(u32(row, 0) for row in entries.values() if m.ent_cid(row) == cid)
        require(actual == expected, "Wrong field for " + str(cid))
    export(output, b"Choose a new output directory")
    require(recipe.read_bytes() == original, "Recipe overwritten")
    (db / "Team.bin").write_bytes(pesdb.wesys_pack(rows[:-1532]))
    export(root / "incomplete", b"Unknown participant")
    require(not (root / "incomplete").exists(), "Partial output")
    (db / "Team.bin").write_bytes(pesdb.wesys_pack(rows))
    for table in ("Competition", "CompetitionRegulation"):
        source = db / (table + ".bin")
        backup = source.read_bytes()
        source.write_bytes((tables / source.name).read_bytes())
        export(root / table, ("Occupied " + table + " keys").encode())
        require(not (root / table).exists(), "Collision produced a partial export")
        source.write_bytes(backup)
    print("5 competitions, 5 regulations, 33 entries, exchange and four rejections passed")


if __name__ == "__main__":
    with TemporaryDirectory() as folder:
        run(Path(folder))
