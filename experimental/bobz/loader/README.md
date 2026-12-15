# Sider bridge for the competition layer

Powered by FL ModStudio. Original expansion work by BobZ96 on the Matozanato FL Mod Studio and GigaPack foundation. Retain the project licenses and third-party credits.

## Build a private loader

Use Windows x64, Python 3.10+ and your own supported FL_2027.exe. The accepted SHA-256 is b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b. From this folder run:

~~~powershell
python -B build_loader.py "PATH/FL_2027.exe" _Example "$env:TEMP/example-loader"
luajit test_loader.lua "$env:TEMP/example-loader/brasil_config.lua"
~~~

The output folder must be new and outside the repository. Keep the result private. The build restores signature comparisons locally from the verified executable. The generated Lua file runs on Sider 7 with LuaJIT FFI. The separate test uses LuaJIT 2.1 with default synthetic bindings. It checks field packing, unknown exports, invalid values, missing groups and two-leg knockout policy.

## Connect a world

Use the [season registration build](../join/README.md) in a disposable Mod Studio 0.4.1b profile. The existing world needs regulation and competition records before it can accept schedules. In the generated modules/fl26world.txt, the world name must exactly match the second build argument. This example adds two directives to a fictional world that already owns the indicated records:

~~~text
world _Example
jline fl26_join_chain_fields 851 852
xline fl26_swiss_brgrid 853 514 2 2 1 99001 99002 2 99002 99001
~~~

1. jline selects a whitelisted fl26join export. Here two regulations under 1024 are marked for chain field handling. xline selects a whitelisted Swiss or second-layer export. The grid uses two entrants and flag 512, two days and two reversed fixtures. Numbers must be unsigned decimal integers. See [native rules](../native/README.md) for array layouts.
2. Use fieldblock with six numbers in order for a sliced registration list. They are competition ID, year, regulation ID, first position, block size and total. The loader validates your local CompetitionEntry.bin and CompetitionRegulation.bin in the world's LiveCPK Database directory. Never commit those files.
3. Copy the generated brasil_config.lua to the isolated modules directory. Keep one entry for it in sider.ini after the matching fl26swiss and fl26joindll loaders. Retain the required fl26clubs loader for division selection. The bridge looks for fl26brasil.dll alongside the other DLLs and otherwise routes Swiss calls to the first instance. The selected instance must export every requested function. The native test library is not a replacement for the full second layer.
4. Check the Sider log before creating a test career. Missing or rejected exports indicate a mismatched layer, incompatible records or incorrect vector lengths. Stop and restore the profile on failure. Inspect both fixtures, compare manual and simulated knockout endings and repeat after advancing a season and reloading. Test both career modes independently.

## Configure country-specific policies

The public loader replaces 51 tournament bindings with aliases. Pass a JSON file via --cups to remap them. For example, {"50000":901,"50001":902} applies a two-legged phase 53 to 901 and single games for phases 52 and 53 to 902. Values must be unique from 1 through 65534. Unmapped aliases keep their sample values. Avoid collisions with existing tournaments. Keep simulated native rules and played-match settings aligned.

| Aliases | Match policy |
|---|---|
| 50000 through 50009 | PIRAMIDE_KO maps a phase to one or two legs. Penalties occur only in the deciding game. |
| 50010 through 50032 | G25_SEM_ET suppresses extra time. Two special early phases use prior merit. |
| 50033 through 50044 | G06_SEM_ET suppresses extra time and respects the supplied penalty flag. |
| 50045 through 50050 | Individual regional and state exceptions, including phase-specific final rules. |

Edit PAIS_FIRST, PAIS_LAST, PB_TURNO and both ACCESS constants at the top of the template to match your own bindings before rebuilding. Specialized route checks still follow the original native conventions for Peru, regional tournaments and career creation. The legacy Grao-Para migration remains disabled to match the public join build. The brcatalog path applies version-specific career fixes. Omit it for a minimal registration experiment. Leave version guards intact.

## Verification

The source derives from the installed loader with SHA-256 033a3b0606f15bb8c953b092e4b12703337adad335160b8882ab2a0464c130ef. LuaJIT matched 1683 combinations of tournament, phase and leg against its original knockout policy. An offline process preloaded the locally built fl26join.dll and competition.dll, then ran test_loader.lua with native as its second argument. The actual FFI dispatcher accepted both example calls and rejected an invalid chain key. These checks exclude the Sider startup sequence, game memory changes and career persistence.

The [private host workflow](../host/NATIVE.md) can run the same FFI check against the reconstructed fl26brasil.dll. It does not call the installer.
