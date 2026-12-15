# How the competition host extends FL Mod Studio

[Compile the source edition offline](../host/README.md) · [Export reference](../host/EXPORTS.md)

Powered by FL ModStudio. Matozanato and the Studio contributors provide the underlying competition runtime. BobZ96 adds a second layer for competition ownership, calendars, participant handoff and career screens. See [credits](../NOTICE.md).

This is a source walkthrough of the development host. The default [six-module build](../runtime/README.md) stops before this layer. The [private host option](../host/NATIVE.md) compiles the additional DLL. The private host combines executable-specific checks and world-specific participant tables with the dispatch code. Emptying those tables changes behavior. The public [competition library](README.md) exercises selected rules in isolation and cannot serve as fl26brasil.dll.

## Startup and ownership

The host source retains the historical filename fl26swiss.c. Distinguish the two loaded modules by role. The first instance is the Studio Swiss runtime. The second, fl26brasil.dll, has its own registration state and delegates unclaimed work to the first. Its DllMain returns success without installing the layer.

~~~mermaid
flowchart TD
  A[Studio Swiss and Join loaded] --> B[Lua m.init]
  B --> C[Parse world configuration]
  C --> D[jline to Join]
  C --> E[xline to expansion when present]
  D --> F[Register selector and menu metadata]
  E --> F
  F --> G[Install expansion callbacks when present]
  G --> H[Generate competition]
  G --> I[Resolve calendar]
  G --> J[Advance career day]
~~~

Follow [m.init in the Lua template](../loader/brasil_config.lua.in) alongside the [loader guide](../loader/README.md).

1. The script exits early without LuaJIT FFI, a readable fl26world.txt or a matching world name. After parsing it needs both existing module handles. Opening the expansion changes the destination of Swiss registration calls. If the layer is absent, the script can still resolve the original Swiss handle. That alone gives no assurance that an expansion world is supported.
2. Join consumes the field and movement plan. The selected Swiss target consumes the competition plan and world tournament configuration. An accepted plan only establishes that the receiving module understood the rows.
3. A configured Brazilian state selector requires the expansion and all 27 federation entries. Each submitted team vector must return the exact submitted count. This condition applies when the selector is populated. Leave the selector out of a generic world instead of sending partial state lists.
4. Phase names, hidden phases, menu entries and order are separate from sporting logic. For example, a missing hide-list export can produce a warning and leave phases visible. Check qualification and presentation independently.
5. For a loaded expansion, Lua calls fl26_brasil_install_layer with the process image base and requires a zero return. The host expects existing callbacks from the first layer. Calling the original Swiss installer a second time is outside this contract.

## Diagnose startup by return code

| Code | Condition | What to check |
|---|---|---|
| 9 | No process image base | Host invocation context |
| 10 | A saved callback already exists | Duplicate initialization or script registration |
| 2 | Generation callback layout differs | First-layer initialization and build match |
| 12 | Calendar callback layout differs | Date provider and module order |
| 22 | Day-check callback layout differs | Career runtime and module order |
| 32 | Club assignment callback layout differs | Existing participant registration layer |
| 3 | Unable to reserve callback storage | Runtime allocation failure |
| 4 | Unable to prepare all three replacement sites | Runtime compatibility and environment |
| 0 | Primary callbacks installed | Check secondary diagnostics before accepting the build |

Four prerequisites are checked. Only generation, dates and day checking receive replacement handlers at this step. Club assignment retains the existing entry. The installer prepares saved callbacks before publishing any replacement. If preparation fails with code 4 it restores prior protections and releases temporary storage. This cleanup covers that preparation stage only.

The menu setup is conditional on a populated catalog. Fixture scheduling also depends on calendar or fixture entries. Table, results, ranking, awards, club strip and other extensions may report unavailable hooks separately. The main installer does not propagate every secondary failure. Drain fl26_swiss_log from the correct module and inspect warnings, including any report of lost lines. Restart a failed disposable session from a clean baseline instead of retrying the installer in place.

## One competition through a season

### Generation

The brazil_layer_gen dispatcher asks country and format handlers whether they own the current edition. Some custom competitions suppress the ordinary generator except while their own registration routine is active. This prevents an automatic second draw. A handled result can end dispatch immediately. An unclaimed request goes through the saved generation callback.

For a missing bracket, trace the competition owner, activation year and registration guard before changing team counts. For a duplicate bracket, verify that the custom owner suppresses automatic creation and that exactly one registration request passes its guard. The [country rules](../countries/README.md) describe the sporting routes. The [Join module](../join/README.md) handles field exchange across seasons.

### Dates

When a calendar is available, brazil_layer_dates selects the phase and prepares its shape. Custom grids and specialized date providers can return directly after the transfer-window adjustment. Other requests pass through the first layer, after which the expansion can adjust the returned dates. Preserve the distinction between choosing a round date and repairing a team conflict after a draw.

### Career day

| Sequence in brazil_layer_day | Reason for ordering |
|---|---|
| Resolve Join and Clubs restoration exports when available and restore assignments | An older save may still associate a league participant with a temporary pool. |
| With career state available, refresh instances, winners and cup inputs and repair pending state | The first layer can consume these values during the same day. |
| Call the previous day checker once and retain its return value | The original runtime processes the day. |
| Reacquire the career block and run brasil_tick when available | The first layer may have changed competitions and participant fields. |
| Repeat club restoration if a field was relisted | The first restoration predates those field changes. |
| Detect changed draws, mark the calendar dirty and reconcile rest | Newly drawn cup games can conflict with an existing league schedule. |
| Refresh winners after finals and update the continental ledger | Results from both layers are now available to qualification logic. |

The function returns the previous day checker's result. A successful day return does not prove every optional restoration export ran. Inspect actual participant membership and the next edition after reload.

## Verification boundary

Use the [bridge test](../runtime/README.md) for the Lua parser and native registration calls. Run [calendar tests](../calendar/README.md) for conflict resolution and [cup storage tests](../persistence/README.md) for persistence behavior. The public tests do not install the host or simulate the whole game.

For a future isolated acceptance run, use a synthetic world with a league and a cup sharing one participant. Record these checkpoints in a disposable career.

| Checkpoint | Acceptance criterion |
|---|---|
| Initial draw | One bracket per owner, eligible entrants only, correct visible phase order |
| Late cup draw | A conflicting league fixture is reconciled within the allowed window or explicitly reported unresolved |
| Save and reload before a final | No duplicate draw, original assignments restored, same pending fixture |
| Final and following day | One title result and the intended qualification handoff |
| Season rollover and second reload | Correct promoted and relegated fields, no repeated cup award or stale pool membership |

Compare a continuous run with one resumed at each checkpoint. A mismatch after reload warrants inspecting restoration and persisted state before modifying draw logic. These are acceptance criteria awaiting independent in-game validation.
