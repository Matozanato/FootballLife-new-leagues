"""Offline checks for the production catalog, phase assets and display-only bindings."""

import argparse
import csv
import json
from pathlib import Path
import string
import tempfile
import unittest
from unittest.mock import patch
import struct
import zlib

import lbcwcmenu as M
import phase_texts as P


def block_map(raw):
    return {M._parse(block)[0]: block for block in M._string_blocks(raw)[2]}


def fixture():
    blocks = [M._block(0x1A, [(1, b"Existing ranking\0")]),
              M._block(P.CATEGORY, [(0x1D, b"Final\0"), (0x14, b"Knockout phase\0")])]
    plain = bytearray(32)
    struct.pack_into("<I", plain, 0, len(blocks))
    for index, block in enumerate(blocks):
        while len(plain) % 16:
            plain.append(0)
        struct.pack_into("<III", plain, 8 + index * 12, len(plain), len(block), index)
        plain.extend(block)
    compressed = zlib.compress(plain)
    return b"\xff\x10\x81WESYS" + struct.pack("<II", len(compressed), len(plain)) + compressed


class PhaseTextsTest(unittest.TestCase):
    def test_catalog(self):
        self.assertEqual(len(P.CATALOG), 82)
        for key, entry in P.CATALOG.items():
            for variant in ("translations", "compact_translations"):
                if variant not in entry:
                    continue
                self.assertEqual(set(entry[variant]), set(M.LANGS))
                for locale, value in entry[variant].items():
                    params = entry["parameters"]
                    self.assertEqual(sorted(field for _, field, _, _ in string.Formatter().parse(value)
                                            if field is not None), sorted(params))
                    sample = dict(zip(params, ("99B" if params == ["id"] else "Z" if params == ["letter"] else 99,)))
                    rendered = value.format(**sample)
                    cap = entry.get("compact_payload_limit_bytes" if variant.startswith("compact")
                                    else "full_known_payload_limit_bytes")
                    if cap is not None:
                        self.assertLessEqual(len(rendered.encode("utf-8")), cap, (key, locale))
        for locale in M.LANGS:
            self.assertLessEqual(len(P.texts(locale, {})[0x4602].encode("utf-8")), 15)
        with self.assertRaises(ValueError):
            P.label("phase.league", "gre", limit=15)
        with self.assertRaises(ValueError):
            P.label("round.qualifying_numbered", "eng", "1")
        self.assertEqual(P.label("round.qualifying_numbered", "eng", 3), "Qualifying Round 3")

    def test_asset_composition(self):
        raw = fixture()
        cwc, _, _ = M.add_texts(raw, M.texts("eng"))
        assets = dict.fromkeys(M.LANGS, cwc)
        built = M.phase_assets(assets)
        for lang, augmented in built.items():
            old, new = block_map(cwc), block_map(augmented)
            self.assertEqual(old[0x1A], new[0x1A])
            prior = dict(M._parse(old[P.CATEGORY])[1])
            current = dict(M._parse(new[P.CATEGORY])[1])
            self.assertEqual({key: current[key] for key in prior}, prior)
            self.assertEqual(current[P.MARKER_ID], P.MARKER.encode() + b"\0")
            self.assertEqual(current[0x460A], (P.texts(lang, {0x1D: "Final"})[0x460A] + "\0").encode())
        self.assertEqual(P.texts("eng", {0x14: "Knockout phase"})[0x460C], "Knockout phase")
        self.assertEqual(P.texts("eng", {0x14: "Qualifying Phase"})[0x460C], "Knockout Phase")

    def test_collision_or_missing_locale_leaves_legacy_assets(self):
        raw = fixture()
        collision, _, _ = M.add_texts(raw, {P.MARKER_ID: "Another mod"}, category=P.CATEGORY)
        for occupied in (collision, None):
            class Sources:
                def read(self, rel):
                    if not rel.endswith("/all.str"):
                        return None, None
                    return (occupied if rel.startswith("zha/") else raw), "test"
            with tempfile.TemporaryDirectory() as folder, patch.object(M, "Sources", return_value=Sources()):
                self.assertEqual(M.write(folder, "", "", lambda _: None, cwc=False, phases=True), 0)
                self.assertEqual(list(Path(folder).iterdir()), [])
                M.write(folder, "", "", lambda _: None, cwc=True, phases=True)
                english = block_map((Path(folder) / "eng/string/all.str").read_bytes())
                self.assertEqual(english[P.CATEGORY], block_map(raw)[P.CATEGORY])
                self.assertIn(0x2B6, dict(M._parse(english[0x1A])[1]))

    def test_binding_roles_and_names(self):
        world = """sline fl26_swiss_tcup 200 1 0 3
lpname 50752 Final
lpname 50753 Final do 2o semestre
lpname 50754 An explicit final name
lpname 200 Final
sline fl26_swiss_lhalf 1 400 0 14 0 0 0
lpname 48897 Apertura
sline fl26_swiss_gstage 4 500 2 1 55 1 56
lpname 48644 Fase de grupos
lpname 50752 Final
"""
        expected = P.bind_world(world)
        self.assertIn("50753", expected)
        self.assertIn("48897", expected)
        self.assertIn("48644", expected)
        self.assertNotIn("50752", expected)  # ambiguous duplicate role key
        self.assertNotIn("50754", expected)
        self.assertNotIn(" 200 ", expected)
        self.assertEqual(P.bind_world(world + expected), expected)
        self.assertEqual(P.bind_items([(9, 10, [11], "carry=0")],
                                     [{"kind": "promo", "code": "FL_009_RPO", "ko": 22, "name": "My explicit name"}]),
                         "sline fl26_swiss_phase_items 10 18180 11 18181 22 18188\n")


def verify_canonical(directory):
    canonical = json.loads((directory / "cls-04-general-phase-catalog.json").read_bytes())
    fields = ("parameters", "translations", "compact_translations",
              "full_known_payload_limit_bytes", "compact_payload_limit_bytes")
    assert P.CATALOG == {e["key"]: {k: e[k] for k in fields if k in e} for e in canonical["entries"]}
    with (directory / "cls-04-general-phase-catalog.tsv").open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.DictReader(file, delimiter="\t"))
    assert len(rows) == 91
    for row in rows:
        entry = P.CATALOG[row["key"]]
        variants = entry["compact_translations" if row["variant"] == "compact" else "translations"]
        assert all(row[locale] == variants[locale] for locale in M.LANGS)
    print("Canonical CLS-04 JSON and TSV match the vendored catalog")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--canonical", type=Path)
    args = cli.parse_args()
    if args.canonical:
        verify_canonical(args.canonical)
    unittest.main(argv=[__file__], verbosity=2)
