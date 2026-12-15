import shutil
import unittest
from unittest.mock import patch

import test_audit
from assemble import DATABASE, RECIPE, assemble


class World(unittest.TestCase):
    def setUp(self):
        test_audit.Audit.setUp(self)
        root = self.base
        self.base = root / "base"
        self.out = root / "result"
        for folder in (self.base, self.edits):
            (folder / DATABASE).mkdir(parents=True)
        for path in root.glob("*.bin"):
            path.rename(self.base / DATABASE / path.name)
        (self.edits / DATABASE / "CompetitionEntry.bin").write_bytes(
            self.tables["CompetitionEntry"] +
            test_audit.row("CompetitionEntry", I0=92, I4=2, B8=177, B9=2, B11=4))
        self.recipe = "# fl26world 1\nworld Fiction\nleague 801 cid=1201 clubs=2 name=Example\n"
        (self.edits / RECIPE).write_text(self.recipe, encoding="utf8")

    def build(self):
        return assemble(self.base, self.edits, self.out)

    def test_export(self):
        self.assertEqual(self.build()["CompetitionEntry"], (2, 1))
        self.assertEqual(len(list((self.out / DATABASE).glob("*.bin"))), 10)
        with self.assertRaisesRegex(ValueError, "Destination exists"):
            self.build()
        with self.assertRaisesRegex(ValueError, "Overlapping"):
            assemble(self.base, self.edits, self.base / "bad")

    def test_recipe(self):
        for replacement in ("cid=1202", "cid=1201 above=801", "cid=1201 above=802"):
            (self.edits / RECIPE).write_text(self.recipe.replace("cid=1201", replacement))
            with self.assertRaises(ValueError):
                self.build()
            self.assertFalse(self.out.exists())

    def test_corruption(self):
        original = shutil.copyfile
        def damaged(source, target):
            original(source, target)
            target.write_bytes(b"damaged")
        with patch("assemble.shutil.copyfile", damaged):
            with self.assertRaisesRegex(ValueError, "Source changed"):
                self.build()
        self.assertFalse(self.out.exists())


if __name__ == "__main__":
    unittest.main()
