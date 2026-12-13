# League Membership Overhaul

## Why Exchange Clubs

Legacy Swaps pair clubs in the existing competition-entry workflow. They were useful for quick one-for-one changes, but the stored pairs do not describe a whole roster transaction with explicit source, destination and stable identity references. They cannot represent all authored and NewLife exchanges or provide a validated preview of their effective rosters. Existing recipes keep their original behavior.

In **Leagues**, select a GAME or OURS league and choose **Exchange clubs…**. Pick another division in the same country and select the same nonzero number of clubs on both sides. Supported divisions need not be adjacent. Review the movements and resulting league sizes before applying. The dialog shows GAME clubs, authored OURS clubs and NewLife clubs by their stable references, even when their effective division has changed.

## Recipe and Build contract

The optional [recipe key](recipe-keys.md) is a versioned object. For example, a balanced batch can be represented as follows:

```json
{
  "membership": {
    "version": 1,
    "movements": [
      {
        "club": {"kind": "game", "id": 2450},
        "from": {"kind": "game", "competition": 90, "regulation": 163},
        "to": {"kind": "ours", "league": "Example Lower"}
      },
      {
        "club": {"kind": "ours", "league": "Example Lower", "place": 0},
        "from": {"kind": "ours", "league": "Example Lower"},
        "to": {"kind": "game", "competition": 90, "regulation": 163}
      }
    ]
  }
}
```

GAME clubs use their game IDs. Authored clubs use the origin league and a zero-based club place. NewLife clubs use the NewLife ID with `{"kind":"newlife","id":98305}`. GAME leagues use competition and regulation IDs. OURS league references use recipe names.

The planner resolves the entire batch and validates identity, placement, country, league capacity and endpoint compatibility before publishing Build output. The roster shown in the UI projects the recipe movements on top of the original rosters. Build binds them to stable TeamIDs, reassigns entries deterministically, clears other-team pool markers for affected clubs and reconciles supported membership-derived domestic cup and qualification inputs. It retains identity-bound squads and assets. This is an initial placement change. The existing seasonal promotion and relegation system remains responsible for later seasons.

Apply records one Project Undo/Redo operation. It does not trigger Build. Use **Build & Install** and start a new Master League to play the changed world. Adding, changing or removing movements uses the full Build. An order-preserving club rename can use the fast path when the previous output, identities, roster order and related data pass the existing checks. Other renames fall back to full Build.

## Legacy recipes and release boundaries

Active Legacy Swaps and membership batches are mutually exclusive. Exchange Clubs shows the stored pairs and offers an explicit Revert Legacy Swaps action. Reversal validates the recipe first and records one undoable change. A subsequent Build restores the original placements while preserving unrelated edits and squads. There is no migration.

| Configuration | First release behavior |
| --- | --- |
| Active Country Rules | Membership is blocked world-wide. |
| Split seasons or multiple seasonal tournaments | Affected endpoints are blocked. |
| Regional or grouped promotion structures | Affected endpoints are blocked. |
| Youth leagues | Affected endpoints are blocked. |
| Other Teams or individually ineligible clubs | Unavailable as exchange endpoints or selections. |

Independent compatible leagues remain usable in worlds containing unsupported league formats. Research on Country Rules identified direct ownership and shared continental dependencies, especially shared CONMEBOL processing. Split research identified the need to reconcile derived phase rosters and qualification links. Regional and youth support would need explicit group assignment and age-eligibility validation respectively. These extensions require separate approval and validation. They are outside this contribution.

## Validation and remaining coverage

- **Offline.** Equivalent UI and direct-recipe Builds matched all game-facing output for Brazil/Germany and a mixed GAME/OURS/NewLife fixture. The released `buildcheck.py` passed. Regression suites cover failed-batch atomicity, legacy restoration, effective rosters, stable IDs, recipe reload, Undo/Redo, cache invalidation and names-only parity.
- **Runtime.** The Brazil/Germany fixture passed R1–R5 on FL27 27.1.2 with the released 0.5.0 module pack. The Sider trace independently confirms one promotion and one relegation in the Brazilian 2027–2028 transition and retained 20/10 league sizes. German rollover and successful save/reload were operator-confirmed. The final fixture reproduces the tested game-facing files byte-for-byte.
- **Untested in runtime.** Promotion or relegation of the user-controlled club, exhaustive kit inspection and a complete Other Teams audit. Mixed GAME/OURS/NewLife coverage is offline. The duplicate Germany heading in Competition Info is an upstream presentation issue reproduced by the no-movement control.

## Reproduce the focused checks

Use Python with PySide6, the unpacked FL27 PES database directory, and a readable FL27 executable. The executable is read as fixture input. The tests never launch it.

```powershell
$env:FL27_TEST_EXE = 'X:\Football Life 2027\FL_2027.exe'
$env:QT_QPA_PLATFORM = 'offscreen'
$tables = 'X:\unpacked-fl27\common\etc\pesdb'

python -B tools/test_membership.py $tables
python -B tools/test_membership_integration.py $tables
python -B tools/test_membership_names.py $tables
python -B tools/test_legacy_swap_revert.py $tables
python -B tools/test_exchange_clubs.py $tables
```

`FL27_TEST_EXE` is required by these fixtures. `QT_QPA_PLATFORM=offscreen` is optional for headless Qt checks. Supply the unpacked database as the positional argument.
