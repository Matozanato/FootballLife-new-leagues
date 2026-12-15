# Master League player generation

Powered by FL ModStudio. BobZ96 extends the Studio regeneration module with new identities, ability targets and physical traits. Use the [combined build](../runtime/README.md) to pair the DLL with the matching Lua patch. For the DLL alone run from the repository root with a new output path.

~~~powershell
python regen/build.py ../game/FL_2027.exe ../zig-0.15.2/zig.exe ../newgen
~~~

The generator reads the supported executable locally to reconstruct matching signatures and rating weights. The resulting source and DLL stay private. A matching binary hash checks the build only.

| FLAGS bit in fl26regen.lua | Effect |
|---|---|
| 1 | Generate names |
| 2 | Change potential |
| 4 | Generate a new player with a country-specific identity and position-based abilities |
| 8 | Convert existing regenerated players when an older save loads |

The patch enables all four bits (15). Use 7 to exclude old-save conversion. Test only with a disposable career. Some physical fields must be reapplied on reload.

## Optional local inputs

Start with no libraries and inspect the four counters in the Sider log. Zero indicates the fallback path. For a synthetic test, put a tab-separated row in fl26newgen_alvos.tsv next to the DLL. The fields are fallback country code, mean, standard deviation, minimum and maximum overall at age 16.

~~~text
512	55	5	40	70
~~~

Reload in a fresh test session and check that the target counter increases. A successful import does not establish balance. Compare ratings across several seasons and confirm identities survive reload. See [the Lua changes](../runtime/fl26regen.patch) for optional name, physique and skin inputs. No calibration libraries are included.
