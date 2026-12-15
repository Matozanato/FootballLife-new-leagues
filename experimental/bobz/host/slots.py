"""Translate synthetic host and Join keys consistently in a private build."""
import hashlib
import json
from pathlib import Path
import re

# Includes exclusive upper bounds used in range comparisons.
BLOCKS = ((150000, 150085), (150500, 150538), (152000, 152022), (183527, 183544),
          (187725, 187727), (189600, 189613), (190200, 190268))
SLOTS = set(json.loads(Path(__file__).with_name("slots.json").read_text(encoding="utf8")))


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate input slot")
    return dict(pairs)


def validate(mapping):
    if not isinstance(mapping, dict) or not mapping:
        raise ValueError("Expected a nonempty object")
    result = {}
    for key, value in mapping.items():
        if not re.fullmatch("[1-9][0-9]{5}", key) or int(key) not in SLOTS:
            raise ValueError("Unknown synthetic slot")
        if type(value) is not int or not 0 < value < 262139:
            raise ValueError("Destination outside the supported range")
        result[int(key)] = value
    if len({result.get(i, i) for i in SLOTS}) != len(SLOTS):
        raise ValueError("Collision with another destination or retained slot")
    for start, stop in BLOCKS:
        base = result.get(start, start)
        if any(result.get(i, i) != base + i - start for i in range(start, stop)):
            raise ValueError(f"Keep slots {start} through {stop-1} contiguous")
    return result


def load_mapping(path):
    return validate(json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique))


TOKEN = re.compile(r'//[^\n]*|/\*.*?\*/|"(?:\\.|[^"\\])*"|\x27(?:\\.|[^\x27\\])*\x27|'
                   r'\b(\d{6,10})(?=[uUlL]*\b)', re.S)


def translate(text, mapping):
    if not mapping:
        return text
    keys = dict(mapping)
    keys.update({slot << 14: value << 14 for slot, value in mapping.items()})

    def replace(match):
        if match[1] is None:
            return match[0]
        return str(keys.get(int(match[1]), match[0]))

    return TOKEN.sub(replace, text)


def fingerprint(mapping):
    canonical = json.dumps(sorted(mapping.items()), separators=(",", ":"))
    return hashlib.sha256(canonical.encode("ascii")).hexdigest()


def check_pair(modules, host):
    """Check local build receipts before loading either DLL."""
    join = json.loads((modules.parent / "join/build.json").read_text(encoding="utf8"))
    report = json.loads((host.parent / "build.json").read_text(encoding="utf8"))
    if not join.get("team_map") or join["team_map"] != report.get("team_map"):
        raise ValueError("Join and host use different team maps. Rebuild the pair together.")
    for file, receipt in ((modules / "fl26join.dll", join), (host, report)):
        if hashlib.sha256(file.read_bytes()).hexdigest() != receipt.get("sha256"):
            raise ValueError("Build receipt mismatch for " + file.name)
