"""Exercise the actual Lua parsers on disposable synthetic data without Sider."""
from pathlib import Path
import os
import sys
from tempfile import TemporaryDirectory
from lupa.luajit21 import LuaRuntime

out = Path(sys.argv[1]).resolve()
lua = LuaRuntime()
for name in ("fl26guards", "fl26bal_fix", "fl26trofeus", "fl26menuliga"):
    lua.compile((out/(name+".lua")).read_text(encoding="utf8"))

with TemporaryDirectory() as tmp:
    previous = Path.cwd()
    try:
        os.chdir(tmp)
        Path("modules").mkdir()
        Path("modules/fl26world.txt").write_text(
            "lphase 901 902 2\nlphase 903 902 2\nlphase 901 65535 2\n", encoding="ascii")
        bal = (out/"fl26bal_fix.lua").read_text(encoding="utf8")
        phases = lua.execute(bal.rsplit("return m", 1)[0] + "return liga_phases")
        data = phases(lua.table_from(dict(sider_dir=".")))
        assert len(data) == 1
        trophy = (out/"fl26trofeus.lua").read_text(encoding="utf8")
        parse, module, cups = lua.execute(trophy.rsplit("return m", 1)[0] + "return read_map,m,COPA")
        for text, valid in [("901 1 liga\n902 2 copa", True), ("901 1 liga\n901 2 copa", False),
                            ("65535 1 liga", False), ("902 218 copa", False), ("", False)]:
            Path("routes.txt").write_text(text, encoding="ascii")
            table, message = parse("routes.txt")
            assert (table is not None) == valid, message
        lua.globals().log = lambda msg: None
        slot = lua.table_from({0:2})
        cups[902] = lua.table_from([2, slot])
        for leg, expected in [(1,217), (2,2), (1,217), (0,2)]:
            module.set_match_settings(lua.table_from(dict(tournament_id=902, match_leg=leg)))
            assert slot[0] == expected
    finally:
        os.chdir(previous)
print("Four Lua modules compiled. Phase deduplication and ceremony routing passed.")
