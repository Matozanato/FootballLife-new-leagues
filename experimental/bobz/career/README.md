# Career menus, squad ratings and ceremonies

Powered by FL ModStudio. BobZ96 extensions for Sider 7 with LuaJIT FFI. Use [the project license](../LICENSE) and preserve [credits](../NOTICE.md).

## Reproduce privately

From the repository root on Windows x64 use Python 3.11 and a detached reference executable. Extract the original modules/fl26guards.lua from your own FL26 Mod Studio 0.4.1b package. The builder verifies both inputs and fills 33 local fields. A mismatch means the revision is wrong. Use a fresh output directory and keep it private.

~~~powershell
python -m pip install lupa==2.8
python -B career/build.py ../reference/FL_2027.exe ../reference/fl26guards.lua ../career-out
python -B career/test_career.py ../career-out
~~~

The test compiles all four scripts and exercises synthetic phase and ceremony decisions. It does not install hooks. For separate native QA enable luajit.ext.enabled = 1 in a disposable Sider profile. Register only the generated modules needed with one lua.module entry per filename. Never load two providers for the same operation.

| Script | Decision | Native acceptance check |
|---|---|---|
| fl26menuliga.lua | MENU_LIGA filters OCULTAR (example 851 and 852). ZONAS (853 and 854) stays visible with ESCONDER_ZONAS false. | Compare the league menu before and after enabling it. Check that the competition still runs. This filter is independent of lphase and lpoculta. |
| fl26bal_fix.lua | Guards the camera against a PK32 sentinel and, with BL_LIGA active, maps child phases to the parent in the Become a Legend selector. | Open the selector and enter a fixture. Check the camera and the parent listing separately. |
| fl26guards.lua | Adds part_squad40 to the original guards. The rating calculation considers at most the first 40 entries. | Compare 39, 40 and 41 entries. Changing entry 41 must leave the rating unchanged. This is a calculation bound, not squad capacity. |
| fl26trofeus.lua | Routes a competition to a ceremony token. | Check a single final and both legs of a two-leg cup. Do not combine with another trophy router such as Studio tmap. |

## Synthetic configuration

In modules/fl26world.txt use the following record. The child 901 maps to 902. The first mapping wins, IDs must be below 65535 and the table holds up to 900 mappings.

~~~text
lphase 901 902 2
~~~

A separate example for modules/fl26trofeus.txt follows.

~~~text
901 1 liga
902 2 copa
~~~

Use unique RIDs from 1 through 65534. Token 217 suppresses the ceremony. Tokens 0 through 216 select a route. A cup skips the first leg and forwards the second or a single final. Create modules/fl26trofeus.off to disable routing. No trophy assets or cinematic packages are included. Visual results remain unverified.

## Prevent duplicate registrations during a career move

BobZ96's [roster guard](fl27_roster_keys.s.in) compares the upper 32 bits of the incoming key with the active entries of the destination. This matters when the same player has two different low words. A collision on the low word alone must still allow a different player through. The check is limited to the career caller. It does not change the transfer decision, database or an existing save.

Run these commands from the repository root. The first test needs only Python, Unicorn and Zig 0.15.2. The second uses a detached FL27 reference executable to reconstruct five private signature fields for the [Lua module](fl27_roster_keys.lua.in).

~~~powershell
python -m pip install unicorn==2.1.4 pefile==2024.8.26
python -B career/test_roster.py ../zig/zig.exe
python -B career/roster.py ../reference/FL_2027.exe ../zig/zig.exe ../private-roster
~~~

The [test](test_roster.py) emulates the actual assembled routine. It checks exact and alternate keys, a different player, another caller, an empty field, two sentinel cases and a near-full field. Three attempts must take the duplicate path. A duplicate leaves the team buffer unchanged. A permitted append must alter only the target key and recover the original length word. The caller still owns the remaining bookkeeping.

The builder verifies both the assembled code and the resulting Lua against the reference. Keep the output private. For a future isolated Sider session load fl27_roster_keys.lua after fl26match.lua. The Lua initializer checks the target revision and recognizes an existing installation by its marker. A mismatch leaves the guard inactive. A successful offline test cannot prove that the game settled the transfer, updated the shirt number or preserved the move after reload.
