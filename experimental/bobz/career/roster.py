"""Assemble the optional career duplicate check outside the checkout."""
import hashlib
from pathlib import Path
import struct
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
STUB_SHA = "f19fb4a4b3308768bace0961d83ad45b603facbf3f98dcf18cd6c00e3d391cfa"


def assemble(zig, folder):
    if subprocess.check_output([zig, "version"], text=True).strip() != "0.15.2":
        raise ValueError("Use Zig 0.15.2")
    subprocess.run([zig, "cc", "-target", "x86_64-windows-gnu", "-c", "-x", "assembler",
                    ROOT/"fl27_roster_keys.s.in", "-o", "guard.obj"], cwd=folder, check=True)
    obj = (folder/"guard.obj").read_bytes()
    machine, count = struct.unpack_from("<HH", obj)
    if machine != 0x8664:
        raise ValueError("Expected x64 COFF")
    for i in range(count):
        off = 20 + i*40
        if obj[off:off+8].rstrip(b"\0") == b".text":
            size, pos = struct.unpack_from("<II", obj, off+16)
            code = obj[pos:pos+size]
            if hashlib.sha256(code).hexdigest() == STUB_SHA:
                return code
    raise ValueError("Unexpected assembly output")


def build(game, zig, out):
    import pefile
    if out.exists() or any(out.is_relative_to(d) for d in (ROOT.parent, game.parent, zig.parent)):
        raise ValueError("Use a new external directory")
    data = game.read_bytes()
    if hashlib.sha256(data).hexdigest() != "b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b":
        raise ValueError("Unexpected executable")
    out.mkdir()
    source = (ROOT/"fl27_roster_keys.lua.in").read_text(encoding="utf8")
    with pefile.PE(data=data, fast_load=True) as pe:
        for key, offset, length in [("SINGLETON", 0x14b6a60, 8), ("APPEND", 0x1571f16, 15),
                                    ("ROSTER_PROLOGUE", 0x1571ec0, 29), ("CAREER_CALL", 0xf140be, 12),
                                    ("SKIP_RESUME", 0x1571f54, 9)]:
            buf = pe.get_data(offset, length)
            value = 'bytes("' + buf.hex() + '")'
            if key == "SINGLETON":
                value = '"' + "".join("\\x%02x" % b for b in buf) + '"'
            source = source.replace("@"+key+"@", value)
    source = source.replace("@STUB@", 'bytes("' + assemble(zig, out).hex() + '")')
    if hashlib.sha256(source.encode()).hexdigest() != "a8755c35ad5c46c3adbb31f65744ea4790dbba1b80d85abe8cdd65e1ab1a0137":
        raise ValueError("Unexpected Lua output")
    (out/"fl27_roster_keys.lua").write_text(source, encoding="utf8", newline="\n")
    print("Verified private Lua output")


if __name__ == "__main__":
    if len(sys.argv) != 4:
        sys.exit("roster.py detached-executable zig new-private-folder")
    build(*(Path(a).resolve() for a in sys.argv[1:]))
