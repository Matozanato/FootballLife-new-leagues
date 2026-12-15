import ctypes
import os
import sys
from pathlib import Path
from lupa.luajit21 import LuaRuntime

root = Path(__file__).resolve().parents[1]
modules = Path(sys.argv[1]).resolve()
lib = Path(sys.argv[2]).resolve()
if lib.name.lower() not in ("competition.dll", "fl26brasil.dll"):
    sys.exit("Expected a local competition.dll or fl26brasil.dll build")
if lib.name.lower() == "fl26brasil.dll":
    sys.path.insert(0, str(root/"host"))
    from slots import check_pair
    check_pair(modules, lib)
lua = LuaRuntime()
for path in sorted(modules.glob("*.lua")):
    lua.compile(path.read_text(encoding="utf-8-sig"))
join = ctypes.CDLL(str(modules/"fl26join.dll"))
native = ctypes.CDLL(str(lib))
os.chdir(modules)
lua.globals().arg = lua.table_from(["brasil_config.lua", "native", lib.name])
lua.execute((root/"loader/test_loader.lua").read_text(encoding="utf8"))
