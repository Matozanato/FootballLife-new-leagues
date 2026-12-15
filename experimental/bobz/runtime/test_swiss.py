"""Check the public position grid without loading any DLL."""
import unittest
from montar_swiss import tabela


def verify(grid):
    if len(grid) != 324:
        raise ValueError("Expected 108 triples")
    games = list(zip(*[iter(grid)] * 3))
    pairs = set()
    for day, home, away in games:
        pair = frozenset((home, away))
        if day >= 12 or max(pair) >= 36 or len(pair) != 2 or pair in pairs:
            raise ValueError("Invalid pairing")
        pairs.add(pair)
    for club in range(36):
        matches = [(day // 2, away if club == home else home, club == home)
                   for day, home, away in games if club in (home, away)]
        if sorted(x[0] for x in matches) != list(range(6)):
            raise ValueError("Matchday conflict")
        if sorted(x[1] // 6 for x in matches) != list(range(6)):
            raise ValueError("Missing pot")
        if sorted((opponent // 12, host) for _, opponent, host in matches) != [
                (pair, side) for pair in range(3) for side in (False, True)]:
            raise ValueError("Home/away imbalance")


class Grid(unittest.TestCase):
    def test_positions(self):
        grid = tabela()
        verify(grid)
        with self.assertRaisesRegex(ValueError, "imbalance"):
            verify(grid[:1] + grid[1:3][::-1] + grid[3:])
        with self.assertRaisesRegex(ValueError, "pairing"):
            verify(grid[:3] + grid[:3] + grid[6:])


if __name__ == "__main__":
    unittest.main()
