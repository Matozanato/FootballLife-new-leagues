# Build the competition DLL privately

Powered by FL ModStudio · [Offline example](README.md) · [Export reference](EXPORTS.md) · [Host lifecycle](../native/HOST.md)

This build produces fl26brasil.dll from the published C sources. It also builds the six [runtime dependencies](../runtime/README.md) and a Lua bridge. Generated files stay outside the checkout. The driver has no installation step. The sample world uses fictional participant keys and cannot be dropped into an existing career.

## 1. Prepare independent inputs

Use Windows x64, 64-bit Python 3.11 or newer, Git, Zig 0.15.2 and 0.16.0. Set up the Python packages and pinned Studio clone in the [runtime guide](../runtime/README.md). Keep a separate copy of your supported game executable and the original 0.4.1b pack modules. The pack must contain the untouched Swiss and match DLLs. Do not point output into the game, pack, compiler, Studio or repository directories.

| Input | SHA-256 |
|---|---|
| Local FL27 executable | `b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b` |
| Swiss after the [venue correction](../runtime/SWISS.md) | `0171d2df40a3f4193653f0857b11317533d6e69226aecec45950385db5a133c1` |

The executable is only read. The Swiss input to the host step is generated in the build directory. A different digest stops the build. Do not edit the digest to accommodate a new game version.

## 2. Map a participant across two modules

Create a private file named slots.json beside the checkout. The example below uses three fictional keys. It is deliberately separate from the repository's [list of available slots](slots.json).

~~~json
{"140000":94001,"140001":94002,"198001":94003}
~~~

A mapping replaces a synthetic key with a numeric key from your own test world. For example, 198001 is shared between the [Colombian opening field](src/col_c2_dados.h) and [registration list](../join/src/col_amador_dados.h). The same 94003 must appear in both generated headers. This is why the combined build passes one mapping to both modules. An omitted key retains its synthetic value. A partial mapping is useful for a unit test. It does not establish a playable world.

The [translator](slots.py) handles decimal ID literals and packed handles, where the key occupies the upper 18 bits. It leaves strings and comments untouched. It rejects unknown keys, repeated JSON keys, zero, reserved high values and collisions with retained slots. Several rules index by subtracting a base or test an interval. Remap those blocks in order, including their boundary constants.

| First slot | Last required slot | Purpose |
|---:|---:|---|
| 150000 | 150084 | OFI department and venue indices |
| 150500 | 150537 | Lower-tier range including its exclusive end |
| 152000 | 152021 | Regional selection block |
| 183527 | 183543 | Division eligibility interval |
| 187725 | 187726 | Paired eligibility interval |
| 189600 | 189612 | National B lookup by relative offset |
| 190200 | 190267 | Regional teams including the end marker |

These keys do not define a database. You still supply your own affiliations, ranking inputs and world registration. The mapping does not rewrite regulation keys, sporting rules, coordinates or historical scores. Change league rules in a separate source branch and retest their dependencies. The native builder checks the pinned source revision before reconstruction.

## 3. Compile and verify

Run from the root. Choose new output folders each time. The optional `--team-map` argument can be omitted for an all-synthetic build. Without `--with-host` the existing six-module workflow remains available.

~~~powershell
python -B host/test_slots.py
python -B runtime/build.py ../game/FL_2027.exe ../pack/modules ../studio ../zig-0.15.2/zig.exe ../zig-0.16.0/zig.exe ../trial --with-host --team-map ../slots.json
python -B host/verify_native.py ../trial/host
python -B runtime/verify_bridge.py ../trial/modules ../trial/host/fl26brasil.dll
~~~

The output contains six dependency DLLs and eight Lua files under modules. The host stays separately under host with the reconstructed source and build.json. The last two commands load locally built DLLs into separate Python processes. Only use trusted inputs and builds. They exercise registration and scheduling. Neither command calls the installation functions, starts Sider or opens the game.

If you have already built the corrected Swiss DLL, the following command builds the host alone. Supply exactly the same mapping as Join if you use one.

~~~powershell
python -B host/native_build.py ../game/FL_2027.exe ../trial/modules/fl26swiss.dll ../zig-0.15.2/zig.exe ../host-only --team-map ../slots.json
~~~

### Check the two modules as a pair

Keep the generated directory structure intact. The builder and the Lua bridge verifier read join/build.json beside the modules directory and host/build.json beside the host DLL. Each build records the SHA-256 of its own DLL and a digest of the ordered input and destination pairs. Reordering JSON properties is harmless. Swapping two destinations changes the digest even when the count stays the same.

If either receipt is missing, rebuild both components from the same revision in a new private folder. A map mismatch means the inputs changed between builds or the two folders belong to different builds. A DLL mismatch means the file differs from the recorded output. Do not edit receipts to silence either failure. The checks establish consistency of local outputs. They cannot authenticate untrusted files or confirm that a destination exists in the world database.

## 4. Understand the source boundary

The [source manifest](host_fields.json) pins 194 normalized source files. Its sites specify offsets in those UTF-8 source texts, with line endings normalized to LF. They are not game addresses. The field list refers to local dependency slices or named [project routines](host_fields.py). Across 200 regions, 191 are recovered from verified inputs and nine are assembled from project logic. The additional scalar sites reuse values from the same verified set. The builder checks the combined digest before substituting anything.

The default source remains offline. Only the generated private copy restores native entry points after source, input, field and placeholder checks. Compile flags are `-shared -target x86_64-windows-gnu -O2 -s` and the kernel32 import library. An unsupported version, mismatched source, truncated field or changed placeholder is a build error. On failure use a fresh checkout at the matching revision. Never mix generated and tracked sources.

## 5. Interpret the evidence

| Experiment | Observed SHA-256 of fl26brasil.dll |
|---|---|
| Private reference rebuilt with the original private inputs and reconstructed fields | `82ff365ce55b4f3f73498bfc6003d34cac216af07f0746fb87f094984632ea24` |
| Public source using synthetic inputs, no remap | `cb4a109b2ce7866eb4b689160c19bd2a1cceb1fcb2ec980c91e01e50eabe3253` |
| Public source with the three example remaps above | `946e3c0e655a27375c764d4d006818f780e1d560029e635ec4ea44bf99fa0964` |

The first control reproduced the private reference byte for byte. Its tables are excluded. The other two builds intentionally contain different participant constants and metadata. Their hashes identify the tested outputs. Compare your own receipt for the same toolchain and inputs. Equal export names alone cannot prove that every competition behaves identically.

The DLL verifier compares all 194 names and makes six calls covering grid acceptance, replay, missing return-leg permission, fixture dates, duplicates and day 365 rejection. The Lua test sends a registration request to Join and a fixture request to the host. Run [the season checks](../calendar/SEASON.md) separately. Native gameplay, career reloads, Sider startup, visual presentation and multi-season behavior remain unverified in this distribution.
