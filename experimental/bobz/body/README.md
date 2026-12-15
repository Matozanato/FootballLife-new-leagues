# Per-player body part routing

BobZ96 wrote this separate FL27 loader to support the directory convention used by Gogosz body packs. It contains no parts, textures, player lists, third-party loader or Sider distribution. Sider 7 and LuaJIT FFI are external runtime dependencies. The optional entrance experiment references MLMyTeam. It is disabled because switching outfits can reset customized parts.

## Build outside the game

Use Windows x64, Python 3.11+, pefile 2024.8.26 and Zig 0.15.2. From this folder run the following with your own detached executable and a new private output directory.

~~~powershell
python -m pip install pefile==2024.8.26
python -B build.py ../../reference/FL_2027.exe ../../zig/zig.exe ../../body-output
python -B test_body.py ../../body-output/fl26bodykit.dll
~~~

The builder checks SHA-256 before reading local signatures. Keep the generated C and DLL private. Use only a trusted DLL. The synthetic test calls the resolver on a temporary directory using an empty placeholder. It never calls the installation routines.

## Configuration and decision path

In an isolated matching Sider profile, the Lua loader expects the DLL beside it in modules. The default root is livecpk/_Example/Bodykit/Asset/model/character/face/real. Match the root in the script to your private world. Only use your own authorized files.

| Input | Resolver result |
|---|---|
| No known numeric folder or no matching part | 0, preserve the normal request |
| Recognized uniform path and matching file under PID/nocloth/#Win | 1, redirect the uniform path |
| Known common part code and matching file under PID/#Win | 2, redirect the common part |

The module inventories folders at initialization. The path decision checks file presence. It cannot establish that a mesh fits the rest of a model. A successful path test says nothing about joints, animation, loading stability or rendering. A signature mismatch is a stop condition. Keep POLO at 0 for the normal resolver. Do not use this experimental module in a production career.
