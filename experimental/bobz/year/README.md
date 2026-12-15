# Display-year offset for Football Life 2027

Powered by FL ModStudio. BobZ96 developed this optional presentation module for the Windows x64 research build. Sider 7 with LuaJIT extensions is an external dependency. The renderer can show 2027 when the career engine still uses 2026. This does not advance contracts, competition dates, age calculations or save years.

## Build and test privately

Use a separate directory, Python 3.11+, pefile 2024.8.26 and Zig 0.15.2. From the repository root run the following with an independent copy of the supported input and a new output path outside the source and input trees.

~~~powershell
python -m pip install pefile==2024.8.26
python -B year/build.py ../input/FL_2027.exe ../zig-0.15.2/zig.exe ../year-trial
~~~

The builder validates the full input digest and three expected blocks. It reconstructs the missing declarations in the private build directory. Keep generated sources, binaries and any logs out of Git. The test executable uses synthetic text settings to exercise the real conversion function with boundary values, no table and disabled settings. The game is never launched. No live display, reload or compatibility claim follows from this test.

## Configure a disposable profile

For independent native testing only, put the generated fl27anotela.dll, fl27anotela.lua and fl27anotela.txt together in the isolated Sider modules directory. Enable luajit.ext.enabled = 1 and register lua.module = "fl27anotela.lua" once. Leave this module out of an existing career. The example is disabled by default. A disabled configuration still loads the module but skips initial activation.

| Setting | Meaning |
|---|---|
| ativo=0 | Keep internal years. Use 1 for an isolated display trial. |
| deslocamento=1 | Add one to eligible years. Keep offsets small. |
| faixa=2020-2100 | Apply the offset to input years in this inclusive range. |

The table includes a limited selection of seven technical mappings. Each line identifies a return address, a format identifier or num, and comma-separated zero-based year argument positions from 0 to 15 or a dash for num. Text rendering modifies a copy of the argument list. Numeric rendering changes only the display value. The table is scoped to the supported build. Do not extrapolate to other screens or treat identifiers alone as a match.

## Diagnose a mismatch

Look for the module status in the Sider log. Code 0 indicates activation, 1 disabled settings, 2 a build mismatch, 3 a memory or protection failure and 4 a missing table. A reload failure can leave previous settings active. Start a fresh disposable session after a failure. F10 reports counters. A counter increase alone cannot establish the right year appeared.

Compare the same screen with the module disabled and enabled, including a season spanning two years and a calendar-year league. Check that real-world timestamps remain unchanged. Some screens use other callers and remain outside the published mappings. For a separate overlay, the DLL exposes fl27_anotela_ano and fl27_anotela_deslocamento. Apply the offset only once.
