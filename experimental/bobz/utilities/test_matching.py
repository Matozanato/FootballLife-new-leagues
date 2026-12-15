import unittest
from matching import casar_clubes, casar_jogadores, norm


def record(key, label):
    return dict(id=key, n=norm(label), c="", nac=1, idade=20, alt=180, pos=2)


class Match(unittest.TestCase):
    def test_ambiguity(self):
        source = {1: record(1, "Qáron Nuvex")}
        self.assertFalse(casar_jogadores(source, {1: record(1, "Zilpo Kex")}, {}))
        targets = {i: record(i, "Qaron Nuvex") for i in (8, 9)}
        self.assertEqual(casar_jogadores(source, targets, {})[1][2], "I")
        self.assertEqual(casar_jogadores(source, targets, {1: [9]})[1], (9, 120, "C"))

    def test_clubs(self):
        a = {10: dict(nome="FC Zyxora", elenco=[])}
        b = {20: dict(nome="Zyxora", elenco=[])}
        self.assertEqual(casar_clubes(a, {}, b, {})[10], (20, "I", 0))
        roster = {i: record(i, "Qaron " + str(i)) for i in range(4)}
        a[10]["elenco"] = b[20]["elenco"] = [(i, 0) for i in roster]
        self.assertEqual(casar_clubes(a, roster, b, roster)[10], (20, "C", 4))


if __name__ == "__main__":
    unittest.main()
