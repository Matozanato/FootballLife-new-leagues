"""Build the FL27 module in a fresh, separate directory without opening the game."""
import hashlib, re, subprocess, sys
from pathlib import Path
import pefile

if len(sys.argv)!=4:
    raise SystemExit("build.py FL_2027.exe zig.exe NEW_OUTPUT")
game, zig, folder = [Path(s).resolve() for s in sys.argv[1:]]
root = Path(__file__).resolve().parent
if folder.is_relative_to(game.parent):
    raise SystemExit("Use a separate output folder")
if hashlib.sha256(game.read_bytes()).hexdigest() != "b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b":
    raise SystemExit("Unsupported executable")
if subprocess.check_output([zig,"version"]).strip()!=b"0.15.2":
    raise SystemExit("Expected Zig 0.15.2")
template = (root/"fl26bodykit.c.in").read_text(encoding="utf8")
rvas = dict(re.findall(r"#define +RVA_(\w+) +(0x[0-9a-fA-F]+)", template))
with pefile.PE(str(game),fast_load=True) as image:
    def unpack(m):
        key, offset, length, mode = m.groups()
        b=image.get_data(int(rvas[key],16)+int(offset),int(length))
        if len(b)!=int(length):
            raise ValueError(key)
        if mode:
            return "".join(f"\\x{x:02x}" for x in b)
        return ",".join(map(str,b))
    text=re.sub(r"@(\w+):(-?\d+):(\d+)(:str)?@",unpack,template)
folder.mkdir()
(folder/"fl26bodykit.c").write_text(text, encoding="utf8")
out=folder/"fl26bodykit.dll"
subprocess.run([str(zig), 'cc', '-shared', '-target', 'x86_64-windows-gnu', '-O2', '-s', '-o', str(out),
                str(folder / 'fl26bodykit.c'), '-lkernel32'], cwd=folder, check=True)
pe = pefile.PE(str(out))
pe.FILE_HEADER.TimeDateStamp = 0
if hasattr(pe, 'DIRECTORY_ENTRY_EXPORT'): pe.DIRECTORY_ENTRY_EXPORT.struct.TimeDateStamp = 0
for d in getattr(pe, 'DIRECTORY_ENTRY_DEBUG', []): d.struct.TimeDateStamp = 0
data = pe.write(); pe.close(); out.write_bytes(data)
import hashlib; print(out.name, hashlib.sha256(data).hexdigest())
