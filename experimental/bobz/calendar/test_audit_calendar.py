"""Synthetic integration checks for the calendar audit."""
from pathlib import Path
import struct
from tempfile import TemporaryDirectory
import unittest

from audit_calendar import medir


def team(key, national=False):
    row = bytearray(1532)
    struct.pack_into("<I", row, 8, key)
    row[83] = 128 if national else 0
    return row


def match(index, home, away, day="2044-02-29"):
    return dict(indice_no_calendario=index, mandante=home, visitante=away, data=day)


class CalendarTest(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name)
        self.catalog = self.db / "links.csv"
        self.catalog.write_text("codigo_fifa;team_ids\nXAA;4\nXBB;5\n", encoding="utf8")
        (self.db / "Team.bin").write_bytes(b"".join(team(i, i > 3) for i in range(1, 6)))
        (self.db / "PlayerAssignment.bin").write_bytes(
            b"".join(struct.pack("<IIII", i, 801, t, 0) for i, t in enumerate([1, 4])))
        self.fixtures = [["2044-02-29", "XAA", "XBB"]]

    def audit(self, rows):
        return medir({"901": {"2044": {"confrontos": rows}}}, self.db, self.catalog, self.fixtures)

    def test_collision(self):
        first = match(7, 1, 2)
        report = self.audit([first, first, match(65543, 3, 1), match(10, 99, 3), match(11, 2, 3, None)])
        self.assertEqual(report["partidas_unicas_com_times"], 2)
        self.assertEqual(report["linhas_sem_participantes_ou_data"], 2)
        self.assertEqual(report["pico_observado"], 2)
        self.assertEqual([r["team_id"] for r in report["colisoes_mesmo_time_e_data"]], [1])
        self.assertEqual(report["possiveis_conflitos_clube_selecao"], [("2044-02-29", "XAA", 801, 1)])

    def test_other_day(self):
        report = self.audit([match(7, 1, 2, "2044-03-01")])
        self.assertEqual(report["possiveis_conflitos_clube_selecao"], [])

    def test_bad_inputs(self):
        with self.assertRaisesRegex(ValueError, "Conflicting"):
            self.audit([match(8, 1, 2), match(8, 2, 3)])
        with self.assertRaises(ValueError):
            self.audit([match(8, 1, 2, "2043-02-29")])
        self.fixtures[0][1] = "XXX"
        with self.assertRaisesRegex(ValueError, "Unknown association"):
            self.audit([])


if __name__ == "__main__":
    unittest.main()
