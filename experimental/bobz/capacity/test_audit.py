import struct
import tempfile
import unittest
import zlib
from pathlib import Path
from audit import audit, REC


def row(name, **fields):
    buf = bytearray(REC[name])
    for field, value in fields.items():
        offset = int(field[1:])
        struct.pack_into("<" + field[0], buf, offset, value)
    return bytes(buf)


class Audit(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.edits = self.base / "overlay"
        self.edits.mkdir()
        self.tables = {
            "Team": row("Team", I0=7, I8=91) + row("Team", I0=7, I8=92),
            "Coach": row("Coach", I0=7),
            "Player": row("Player", I8=101) + row("Player", I8=102),
            "PlayerAssignment": row("PlayerAssignment", I0=1, I4=101, I8=91),
            "Tactics": row("Tactics", I0=5, I4=91),
            "TacticsFormation": row("TacticsFormation", I0=5),
            "Derby": row("Derby", I0=91, I4=92, I8=1),
            "Competition": row("Competition", B5=177, B7=4),
            "CompetitionEntry": row("CompetitionEntry", I0=91, I4=1, B8=177, B9=1, B11=4),
            "CompetitionRegulation": row("CompetitionRegulation", H2=801, B8=177, B2320=4)
        }
        for name, data in self.tables.items():
            (self.base / (name + ".bin")).write_bytes(data)

    def test_packed(self):
        self.assertEqual(len(audit(self.base)), 10)
        n = "CompetitionEntry"
        data = self.tables[n] + row(n, I0=92, I4=2, B8=177, B9=2, B11=4)
        payload = zlib.compress(data)
        packed = bytes(3) + b"WESYS" + struct.pack("<II", len(payload), len(data)) + payload
        target = self.edits / (n + ".bin")
        target.write_bytes(packed)
        self.assertEqual(audit(self.base, self.edits)[n], (2, 1))
        target.write_bytes(packed[:-1])
        with self.assertRaises(ValueError):
            audit(self.base, self.edits)

    def test_invalid(self):
        e, a = "CompetitionEntry", "PlayerAssignment"
        for n, data, message in [
            ("Team", self.tables["Team"][1532:], "missing row"),
            ("Team", self.tables["Team"][1532:] + self.tables["Team"][:1532], "changed order"),
            (e, self.tables[e] * 2, "duplicada"),
            (e, self.tables[e] + row(e, I0=92, I4=2, B8=177, B9=2), "missing Competition"),
            (e, self.tables[e] + row(e, I0=92, I4=2, B8=177, B9=1, B11=4), "position"),
            (e, row(e, I0=91, I4=2, B8=177, B9=2, B11=4) + self.tables[e], "entrant"),
            (a, self.tables[a] + row(a, I0=2, I4=102, I8=91), "shirt"),
            (a, self.tables[a] + row(a, I0=2, I4=103, I8=91), "missing Player"),
            (a, self.tables[a] + row(a, I0=2, I4=101, I8=91, I12=1), "assignment")
        ]:
            with self.subTest(message=message):
                target = self.edits / (n + ".bin")
                target.write_bytes(data)
                with self.assertRaisesRegex(ValueError, message):
                    audit(self.base, self.edits)
                target.unlink()


if __name__ == "__main__":
    unittest.main()
