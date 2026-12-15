# What can I rebuild?

[Start a league](LAB.md) · [Host API](host/EXPORTS.md) · [Toolchain](runtime/README.md) · [Market](https://github.com/BobZ96/Realistic-Master-League-Market)

Powered by FL ModStudio. Matozanato's Studio supplies the editor, world builder and original runtime. The reference used Studio 0.4.1b. This branch keeps the fork relationship and publishes selected extensions separately. A change in 0.5.0 may already own the same operation. Do not layer both implementations or assume that a compatible filename guarantees the same interface.

[Studio 0.5.0](studio050/README.md) has a separate eight-patch offline build. The binary comparisons below refer to the earlier reference stack.

## Reading the evidence

A means independently reusable source or instructions. B means the public edition substitutes synthetic inputs or reads verified local files. C means the integration still depends on a specific world or requires native validation. A C entry can already have public source. H, M and L indicate high, medium and low complexity of the remaining work. Each linked guide describes the available build or test. None of these results certifies a playable career.

Studio derivatives follow [LICENSE](LICENSE), [LICENSE-MIT](LICENSE-MIT) where applicable and [NOTICE](NOTICE.md). Keep branding, attribution and free distribution. The [market terms](https://github.com/BobZ96/Realistic-Master-League-Market/blob/main/LICENSE) apply in that repository. External dependencies remain subject to their own terms. No permission to redistribute an external dependency is implied.

## Expansion and runtime

For the following DLLs, exact means the offline output matched the SHA-256 of the reference build. Different means the bytes differed, even if individual tests passed. All game-facing modules additionally require a matching private runtime and Sider for integration.

| Component and guide | BobZ96 work and inputs | Offline evidence | Remaining check or blocker | Track |
|---|---|---|---|---|
| [fl26brasil](host/NATIVE.md) | Extend Studio Swiss host with country rules, results and slots. Bind local fields and shared team map. | 194 exports. Synthetic build differs. Private reconstruction matched. | Compare a season and a reload under matching inputs. | C H |
| [fl26join](join/README.md) | Coordinate entries and exchanges with host keys. | Synthetic build differs. | Check late entries after promotion with the same mapping. | C H |
| [fl26chain](chain/README.md) | Reconcile split tables and promotions against Studio sources. | Exact, synthetic playoff and replay passed. | Confirm which module owns each movement at rollover. | B H |
| [fl26match](runtime/README.md) | Adapt the original allocator for colliding IDs. | Local transformation exact. | Compare ticket attribution after a fixture. | B M |
| [fl26swiss](runtime/SWISS.md) | Adjust draw constraints using Studio input. | Local transformation exact. | Compare actual fixtures and home balance. | B M |
| [fl26clubs](clubs/README.md) | Extend division selection. | Exact. | Check the career selection screen. | B M |
| [fl26confgroups](clubs/README.md) | Adapt grouping and labels. | Exact. | Check long labels and empty groups. | B M |
| [fl26regen](regen/README.md) | Separate generation flags from player data. | Exact. | Check the first intake in a disposable career. | B H |
| [fl26bodykit](body/README.md) | Route parts using local folders. | Exact, synthetic resolver passed. | Check rendering with licensed inputs. Keep outfit switching off. | B M |
| [fl27anotela](year/README.md) | Adjust displayed year at selected callers. | Display tests passed. Build ID differs. | Compare dates across screens without changing saved dates. | B M |

## Market

The [six native modules](https://github.com/BobZ96/Realistic-Master-League-Market) build privately with the supported executable and [Zig 0.15.2](https://github.com/BobZ96/Realistic-Master-League-Market/blob/main/docs/BUILD.md). MSVC is used for the separate policy test. The source edition uses generic inputs. The [offline lab](https://github.com/BobZ96/Realistic-Master-League-Market/blob/main/VALIDATION.md) covers selected policies. Previous RT-ML7 observations cover only loans, free agents, window timing and squad protection. They do not certify this build.

| Component | BobZ96 work | Build | Remaining check | Track |
|---|---|---|---|---|
| fl26economia | Club finances and budget logic | Different | Negative balances affected 26–42% in prior observations against a target below 15%. ECO-ORC disabled. Repeat across seasons. | C H |
| fl26mercado | Transfer decisions | Different | GANCHO_C disabled. Trace offers from decision to settlement. | C H |
| fl26jogador | Player-side transfer decisions | Different | Measure acceptance against synthetic offers. | C H |
| fl26renova | Contract renewal | Different | Compare expiry and renewal after reload. | C H |
| fl26tecnicos | AI coach policy | Exact | Check appointments over multiple seasons. | C M |
| fl26valor | Dynamic valuations | Different | Compare fee, salary and value separately. | C M |

## External dependencies and compatibility work

| Component | Attribution and scope | Missing evidence and next step | Track |
|---|---|---|---|
| fl26compcache, fl26edit, fl26squadlist, fl26walk, fl26wm | Original Studio dependencies for cache, editing, lists, presentation and world handling. No BobZ96 source change claimed. | Obtain the matching Studio pack separately. Compare interfaces before upgrading. | A L, reference only |
| anthem_jacket | No verified source or redistribution grant. | Identify the author and obtain permission before reuse. | C H, withheld |
| [FL26Perf](performance/README.md) | BobZ96. Native template and three Lua loaders. | Verify Sider startup and measure each optimization independently. | B H |
| [LoadingFix](loading/README.md) | BobZ96. Four portable routines and a runtime wait change in FL26Perf. | Avoid overlapping Studio cache providers. | A M |
| [FL26PK32Fix](pk32/README.md) | BobZ96 and Pedro Mendes. Duplicate ID lookup and a private 0.5.0 provider build tested on synthetic arrays. | Determine the active provider and check extended rosters in a disposable career. | A H |

## Scripts, tools and test coverage

| Reference | Contribution and dependency | What remains | Track |
|---|---|---|---|
| [Career](career/README.md) | fl26menuliga, fl26bal_fix, fl26guards and fl26trofeus. Four Lua scripts compile against local inputs. | Check menus, camera, rating and ceremony routing in isolation. | B M |
| [Loader](loader/README.md) | Bridge Studio and Sider to the local host. | Verify load order and one provider per hook. | C H |
| [Capacity](capacity/README.md) | Plan record growth and audit ID widths on local files. | Test allocation, saving and reopening at each boundary. | C H |
| [World](WORLD.md) and [countries](countries/README.md) | Map synthetic participants to regional rules, divisions and cups. | Compare actual entrants over consecutive seasons. | B H |
| [Calendar](calendar/README.md) and [persistence](persistence/README.md) | Test date allocation and sidecar state offline. | Compare fixture replay and recovery after an interrupted save. | C H |
| [Utilities](utilities/README.md) | Compare records on synthetic inputs. | Manually review ambiguous joins. Supply authorized files locally. | A L |
| [Offline lab](LAB.md) | Exercise rules and the profile planner without game inputs. | Run again when changing a rule. | A L |

### Compatibility checks for external optimizations

Keep the full identifier and its storage slot separate. For a synthetic regression, insert two entries with the same lookup key in slots 21 and 65536. Request the extended entry and require slot 65536. Reverse insertion order and repeat. A cache indexed only by the lookup key can return the low entry both times. Test slots 65532, 65533 and 65535 separately, including a missing entry. Check whether the caller reserves 65535 as a sentinel before treating it as a normal value.

For a generated capacity cache, change a source byte without changing length. Invalidate the cache when the source checksum changes. Then corrupt the payload alone and require the payload checksum to reject it. Fall back to the original reader in both cases. Checksums detect stale data and accidental corruption. They do not authenticate downloads.

LoadingFix and the newer Studio cache overlap. Start with a single provider. For fast-forward behavior see the Crow / KonEllin credit in [NOTICE](NOTICE.md). No fast-forward module, third-party cache, private world, installer or save is included.

### Additional offline tools

- [Assemble a world](capacity/ASSEMBLE.md) uses ten validated tables, preserves the baseline and checks input hashes before publishing to a new local folder. Track B, medium complexity.
- [Audit a calendar](calendar/AUDIT.md) checks private fixture exports for duplicate bookings and possible international conflicts. It cannot confirm call-ups. Track B, medium complexity.
- [National tournaments](national/README.md) separates a 48-team draw, ranking and knockout routing from private eligibility data. Track C, high complexity. No native season claim.
