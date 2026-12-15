import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from slots import check_pair, fingerprint, unique, validate, translate


class Slots(unittest.TestCase):
    def test_build_pair(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            for sub in ("join", "host", "modules"):
                (root/sub).mkdir()
            modules = root/"modules"
            host = root/"host/fl26brasil.dll"
            join = modules/"fl26join.dll"
            host.write_bytes(b"host")
            join.write_bytes(b"join")

            def receipt(path, data, mapping):
                path.write_text(json.dumps(dict(team_map=fingerprint(mapping),
                                               sha256=hashlib.sha256(data).hexdigest())))

            receipt(root/"join/build.json", b"join", {140000: 1, 140001: 2})
            receipt(root/"host/build.json", b"host", {140001: 2, 140000: 1})
            check_pair(modules, host)
            receipt(root/"host/build.json", b"host", {140001: 1, 140000: 2})
            with self.assertRaisesRegex(ValueError, "different team maps"):
                check_pair(modules, host)
            receipt(root/"host/build.json", b"host", {140000: 1, 140001: 2})
            for file in (join, host):
                original = file.read_bytes()
                file.write_bytes(b"wrong")
                with self.assertRaisesRegex(ValueError, "receipt mismatch"):
                    check_pair(modules, host)
                file.write_bytes(original)

    def test_handles(self):
        mapping = validate({"140000": 94001, "140001": 94002})
        source = '140000u, 140001, 2293760000, 1400000, "140000" /* 140000 */'
        self.assertEqual(translate(source, mapping),
                         f'94001u, 94002, {94001 << 14}, 1400000, "140000" /* 140000 */')

    def test_blocks(self):
        keys = {str(150500+i): 90100+i for i in range(38)}
        self.assertEqual(translate("id<150537", validate(keys)), "id<90137")
        del keys["150537"]
        with self.assertRaises(ValueError):
            validate(keys)

    def test_rejections(self):
        for data in ({}, {"140000": 140001}, {"140000": 0}, {"140000": 262139},
                     {"140000": True}, {"999999": 1}, {"140000": 7, "140001": 7}):
            with self.assertRaises(ValueError):
                validate(data)
        with self.assertRaises(ValueError):
            json.loads('{"140000":7,"140000":8}', object_pairs_hook=unique)


if __name__ == "__main__":
    unittest.main()
