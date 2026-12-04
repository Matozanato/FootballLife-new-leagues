# UI/UX Polish for Mod Studio 0.5.0

Existing sporting rules are preserved. CONMEBOL scheduling is outside the scope of this overhaul.

## Leagues

- **Continental places in league summaries (B552).** The Leagues detail panel and League Editor
  show CONCACAF direct entries, qualifying rounds, regional cups and cup winners. The compact
  labels match the other confederations. The shared summary is now called Continental
  qualification.
- **Special qualification rules.** League Editor explains finals-order allocation and skipping
  continental participation in the first season. Each option shows its requirements and a preview
  when available.
- **Apertura and Clausura.** Regular-season, play-off and grand final settings are grouped
  together, with clearer artwork controls and the same Season summary. Optional date overrides use
  month and day pickers. National Cup and Super Cup dates are in Domestic cups, alongside the
  supported FL27 League Cup and Third Cup dates. Each competition can return to automatic
  scheduling independently. Round Robin and Split use the same compact settings panels. The
  Formation pitch scales with the available space.
- **Bulk removal.** Find leagues by country or name, select whole countries or individual leagues,
  and see division levels, flags, logos and selection totals before reviewing removal.
- **League ordering and navigation.** The Leagues page and League Pickers follow the same division
  order and respect manual ordering. Previous and Next follow the visible order. The pre-season
  friendly cup stays out of domestic league navigation.
- **Promotion and relegation.** Automatic and Fixed relegation have clearer explanations. A
  division diagram shows effective exchanges, individual lower-division group contributions and
  play-off places.

## Players and artwork

- **Bulk Player Editor.** Basics, Positions, Skills and Abilities follow the individual editor.
  Activate each field before editing it. Numeric spinboxes start blank and support keyboard entry,
  arrow buttons and the mouse wheel. Preview the actual changes to each selected player, then undo
  the batch in one step if needed.
- **Country and nationality search.** League Editor, Player Editor, Bulk Player Editor, Sign
  Players and Call Up Players share a searchable picker with country flags.
- **League logos and club crests.** The Leagues sidebar and detail panel, League and Club Pickers,
  and Clubs table reuse game and imported-world artwork. Selected-player minifaces appear in the
  player detail header while squad rows remain text-based. Reloading game data refreshes cached
  league artwork.

## Cups

- **Domestic cups search.** Find a league or country in both Game Countries and Our Countries.
  Read-only summaries and non-selectable cup cells keep their normal row colors while interactive
  controls retain focus feedback.
- **Continental workspace.** Competitions and Qualification have separate views, format diagrams,
  league artwork and a dedicated Allocation Overview on wider screens. Custom Qualification column
  widths persist through Apply and Discard. The overview groups allocations into competition cards
  with direct and preliminary counts where applicable, plus progress bars where a required total
  exists. The plan check distinguishes warnings from blocking errors and skips omission warnings
  for intentionally unconfigured optional competitions. Its diagnostics can be copied. In
  CONCACAF, Clear All Places clears editable assignments across the confederation.
- **Smoother qualification editing (B548).** Qualification edits reuse unchanged player checks for
  allocation previews, reducing repeated work in large worlds. Build and explicit plan checks
  retain their validation.
- **International workspace.** The Intercontinental Cup and 32-team Club World Cup have format
  guides, name controls and main, dark and light artwork. The Club World Cup shows upcoming
  editions and projected qualification places, distinguishes checked settings from the last Build,
  and explains how unavailable places can be redistributed. Competition ID and replacement
  controls appear when relevant. Artwork follows each competition when the Intercontinental Cup
  moves to a different ID.
- **Pending drafts when building.** Continental and International show pending-change indicators
  and keep Apply and Discard visible. Build and Build and Install ask what to do with unapplied
  Continental and International drafts. Applying them together stops if an International
  replacement would invalidate a cup-winner qualification source.
