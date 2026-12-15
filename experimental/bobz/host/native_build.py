"""Build a private Windows DLL from the pinned host sources and local inputs."""
import argparse
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
GAME = "b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b"
SWISS = "0171d2df40a3f4193653f0857b11317533d6e69226aecec45950385db5a133c1"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def read_input(path, expected):
    data = path.read_bytes()
    if digest(data) != expected:
        raise ValueError(f"Wrong input digest for {path.name}")
    return data


def reconstruct(manifest, assets):
    from host_fields import project_fields
    custom = project_fields()
    fields = []
    for source, start, size in manifest["fields"]:
        if not 1 <= size <= 128:
            raise ValueError("Invalid field length")
        if source == "project":
            data = custom[start]
        else:
            data = assets[source][start:start + size]
        if len(data) != size:
            raise ValueError("Truncated field")
        fields.append(data)
    if len(fields) != 200 or digest(b"".join(fields)) != manifest["digest"]:
        raise ValueError("The reconstructed fields differ from the reference")
    return fields


def bind(text, sites, fields):
    end = len(text)
    parts = []
    for offset, kind, index, size in reversed(sites):
        data = fields[index]
        if kind == "scalar":
            replacement = str(data[size])
            old = "0 /* offline */"
        elif kind == "string":
            replacement = '"' + "".join("\\x%02x" % v for v in data) + '"'
            old = '"' + "\\000" * len(data) + '"'
        elif kind == "array":
            old = text[offset:offset+size]
            if not re.fullmatch(r"0(?:\s*,\s*0)*", old) or old.count("0") != len(data):
                raise ValueError("Unexpected array shape")
            replacement = ",".join(map(str, data))
        else:
            raise ValueError("Unknown binding type")
        if not 0 <= offset <= end - len(old) or not text.startswith(old, offset):
            raise ValueError("Host binding site mismatch")
        parts.extend((text[offset+len(old):end], replacement))
        end = offset
    return text[:end] + "".join(reversed(parts))


def generate(manifest, fields):
    sources = {}
    for name, expected in manifest["sources"].items():
        if Path(name).name != name or not name.endswith((".h", ".c")):
            raise ValueError("Unexpected source filename")
        text = (ROOT/"src"/name).read_text(encoding="utf8")
        if digest(text.encode()) != expected:
            raise ValueError(f"Source differs from binding revision: {name}")
        if name in manifest["files"]:
            text = bind(text, manifest["files"][name]["sites"], fields)
        sources[name] = text
    if len(sources) != 194 or set(manifest["files"]) - sources.keys():
        raise ValueError("Incomplete source set")
    main = sources["fl26swiss.c"]
    # Only the generated private translation unit accepts native initialization.
    guard = "#if !defined(BOBZ_HOST_OFFLINE)\n#error Offline host only. Runtime signatures are absent.\n#endif"
    stop = "  return 9; /* Offline source distribution. Native installation unavailable. */"
    entry = "(void)reason;(void)r; return FALSE; }"
    if main.count(guard) != 1 or main.count(stop) != 2 or main.count(entry) != 1:
        raise ValueError("Unexpected host entry point revision")
    sources["fl26swiss.c"] = main.replace(guard, "").replace(stop, "").replace(
        entry, entry.replace("FALSE", "TRUE"))
    if any("/* offline */" in text for text in sources.values()):
        raise ValueError("Unresolved scalar")
    return sources


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("game", "swiss", "zig", "output"):
        parser.add_argument(key, type=lambda x: Path(x).resolve())
    parser.add_argument("--team-map", type=Path)
    args = parser.parse_args()
    from slots import fingerprint, load_mapping, translate
    mapping = load_mapping(args.team_map) if args.team_map else {}
    out = args.output
    if out.exists() or any(out.is_relative_to(p) for p in (
            ROOT.parent, args.game.parent, args.swiss.parent, args.zig.parent)):
        parser.error("Use a fresh directory outside the checkout and input trees")
    if sys.platform != "win32" or subprocess.check_output([args.zig, "version"], text=True).strip() != "0.15.2":
        parser.error("Use Windows x64 with Zig 0.15.2")
    manifest = json.loads((ROOT/"host_fields.json").read_text(encoding="utf8"))
    fields = reconstruct(manifest, {
        "game": read_input(args.game, GAME),
        "swiss": read_input(args.swiss, SWISS),
    })
    sources = generate(manifest, fields)
    out.mkdir()
    src = out/"src"
    src.mkdir()
    for name, text in sources.items():
        (src/name).write_text(translate(text, mapping), encoding="utf8", newline="\n")
    dll = out/"fl26brasil.dll"
    subprocess.run([args.zig, "cc", "-shared", "-target", "x86_64-windows-gnu",
                    "-O2", "-s", "-o", dll, "fl26swiss.c", "-lkernel32"], cwd=src, check=True)
    receipt = dict(sha256=digest(dll.read_bytes()), game=GAME, swiss=SWISS,
                   zig="0.15.2", fields=manifest["digest"], mapped_slots=len(mapping),
                   team_map=fingerprint(mapping))
    (out/"build.json").write_text(json.dumps(receipt, indent=2), encoding="utf8")
    print("Private host DLL SHA-256", receipt["sha256"])
    print("No installation performed. A compatible world and runtime validation are required.")


if __name__ == "__main__":
    main()
