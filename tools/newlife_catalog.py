"""NewLife catalog identities and release compatibility."""
from pathlib import Path
import re

LEGACY_CLUBS = (98304, 114687)
CLUBS = (98304, 199999)
SWAP_KEY = 900000
MIN_READER = "0.4.1"
MIN_GAME = "27.1.2"
V2_MANIFEST = "newlife-v2.json"


_DECIMAL = re.compile(r"[0-9]{1,9}")


def decimal(value):
    # 08.12.2026: 2.4 million calls in the GigaPack's plan (previous_newlife_pins), the pattern looked up
    # each time: compiled once, and an int (str(int) is its digits) answered without the text
    t = type(value)
    if t is int:
        return value if 0 <= value <= 999999999 else None
    if t is bool or isinstance(value, bool):
        return None
    token = str(value).strip()
    return int(token) if _DECIMAL.fullmatch(token) else None


def kind(value, native_max, block=CLUBS):
    value = decimal(value)
    if value is None or value == 0:
        return None
    if block[0] <= value <= block[1]:
        return "catalog"
    if 1 <= value <= native_max:
        return "legacy_game"
    if SWAP_KEY < value <= SWAP_KEY + native_max:
        return "swap"
    return None


def version(value):
    if isinstance(value, str) and re.fullmatch(r"[0-9]{1,4}(?:\.[0-9]{1,4}){2}", value):
        return tuple(map(int, value.split(".")))
    raise ValueError(f"Invalid compatibility version {value!r}")


def check_game(folder, required):
    try:
        actual = version((Path(folder) / "version.ini").read_text(encoding="utf-8-sig").strip())
    except (OSError, ValueError, TypeError) as e:
        raise ValueError(f"NewLife requires Football Life 2027 {required} or later. Check the selected game's version.ini.") from e
    if actual[0] != 27 or actual < version(required):
        raise ValueError(f"NewLife requires Football Life 2027 {required} or later.")


def compatibility(meta, manifest_name, reader):
    if not isinstance(meta, dict):
        raise ValueError("Invalid NewLife manifest object.")
    fmt = meta.get("format", 1)
    if type(fmt) is not int or fmt not in (1, 2):
        raise ValueError(f"Unsupported NewLife release format {fmt!r}. Update Mod Studio.")
    if fmt == 1 and manifest_name == "newlife.json":
        if any(k in meta for k in ("min_reader", "min_game")):
            raise ValueError("Compatibility metadata requires NewLife format 2.")
        return None
    if fmt != 2 or manifest_name != V2_MANIFEST:
        raise ValueError(f"NewLife format 2 requires {V2_MANIFEST}.")
    minimum, game = meta.get("min_reader"), meta.get("min_game")
    if version(minimum) < version(MIN_READER) or version(game)[0] != 27 or version(game) < version(MIN_GAME):
        raise ValueError("NewLife format 2 compatibility declarations are below the supported minimum.")
    if version(reader) < version(minimum):
        raise ValueError(f"This NewLife release requires Mod Studio {minimum} or later.")
    blocks = meta.get("blocks")
    if not isinstance(blocks, dict) or blocks.get("teams") != list(CLUBS):
        raise ValueError("NewLife format 2 declares an unsupported catalog club block.")
    return {"min_reader": minimum, "min_game": game}

