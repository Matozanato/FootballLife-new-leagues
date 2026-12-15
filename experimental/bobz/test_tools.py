import json
from pathlib import Path
import subprocess
import sys
import unittest
from profile_plan import plan


class Integration(unittest.TestCase):
    def test_policy(self):
        cache = "fl26compcache.lua"
        for name in ["FL26Perf.lua", "fl26perf_boot.lua", "LoadingFix.lua", "fl26caps_fast.lua"]:
            result = plan("0.5.0", [name, cache])
            self.assertEqual(result, [cache])
            self.assertEqual(plan("0.5.0", result), result)
        for version, names in [("0.4.1", [cache]), ("0.5.0", []),
                               ("0.5.0", [cache, cache.upper()]), ("0.5.0", ["../a.lua", cache])]:
            self.assertRaises(ValueError, plan, version, names)

    def test_adapter(self):
        cfg = json.loads(Path("rules/example.json").read_text())
        def run():
            return subprocess.run([sys.executable, "-IB", "rules/rules.py"],
                                  input=json.dumps(cfg), capture_output=True, text=True)
        result = json.loads(run().stdout)
        self.assertEqual(result["expected"], [2, 2, 99001, 99003, 99004, 99002])
        self.assertEqual(result["schedule"][3], 2)
        cfg["grid"]["flags"] = 0
        self.assertNotEqual(run().returncode, 0)
        cfg["grid"]["flags"] = 512
        cfg["move"]["up"] = [99001]
        self.assertNotEqual(run().returncode, 0)


if __name__ == "__main__":
    unittest.main()
