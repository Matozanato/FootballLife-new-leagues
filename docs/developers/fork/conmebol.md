# CONMEBOL countries (FL 2027)

Mod Studio builds each country's pyramid and cups inside **Build**. Each country is a set of rules in `tools/<country>/` and runs when a recipe lists it in `"country_rules"`. They work the same way as Argentina's rules (see `argentina.md`).

The rules run in the order the recipe lists them. Lists that two countries share are merged, never replaced:

```json
"country_rules": ["uruguai", "paraguai", "venezuela", "bolivia", "colombia", "peru", "equador", "chile", "argentina", "conmebol"]
```

| Rules | What they add |
|---|---|
| `uruguai` | Primera with Apertura/Intermedio/Clausura and the definition; Segunda with its Competencia and play-off; Divisional C (Inicial, Final) and D; OFI (departmental leagues) and the Copa Nacional de Selecciones; Copa AUF, Copa de la Liga, Supercopa |
| `paraguai` | Primera (Apertura/Clausura, accumulated table); Intermedia; B Metropolitana (promotes 2 in even years, 1 in odd years); B Nacional (groups, 2nd phase, final); 17 departmental Pre Copa leagues behind one entry; Interligas; Copa Paraguay, Supercopa; promedio over 3 seasons |
| `venezuela` | Liga FUTVE (two halves, quadrangulares, Gran Final); Liga FUTVE 2; Tercera; Copa Venezuela, Supercopa |
| `bolivia` | División Profesional; Copa Bolivia; Copa Simón Bolívar (9 associations, the departmental leagues); relegation play-off |
| `colombia` | Liga BetPlay, the game's own league (Liga I knockout, Liga II quadrangulares and final, Reclasificación, promedio); Torneo BetPlay; Primera C; Copa BetPlay; Superliga |
| `peru` | Liga 1 (Apertura/Clausura, play-offs); Liga 2 and 3; Copa Perú with the departmental leagues; Copa de la Liga, Tradición Copera, Recopa |
| `equador` | LigaPro Serie A (2026 format, then the 2027 reform with the Copa de la Liga and play-offs); Serie B; Ascenso Nacional; the 22 provincial leagues; Copa Ecuador, Supercopa |
| `chile` | Liga de Primera, the game's own league; Primera B; Segunda; Tercera A and B; ANFA associations (a holding league that plays no matches); Copa Chile, Copa de la Liga, Supercopa; play-off for a Libertadores place |
| `argentina` | Everything from #171, plus the 19 regional leagues of Santa Fe (zones, places in the Regional, the Santa Fe cups) |
| `conmebol` | Real 2026 dates for the Libertadores and Sudamericana (`libcal`); the list and popup order; menus; competition emblems; club crests (where a crest source is found) |

## The game's own competitions

When the game already ships a competition, the rules reuse it in place and do not add a second copy. `own=(cid, rid)` turns the game's regulation into a cup of ours (`tcup`) and drops its entries. Today that covers:

- the Copa Argentina and the Supercopa Argentina;
- the Copa BetPlay (126);
- the Superliga BetPlay (131);
- the Copa Chile (68).

`andeskit.RESERVED_R/C` keeps the ids that such a cup leaves unused out of the next country's range.

The Liga BetPlay's own play-offs (160, 161) are barred with `jline fl26_join_rblock 160 161`. `fl26join` then answers `enter_season` false for them, so they play no matches. Ours decide each half instead.

## Engine changes (fl26swiss / fl26join)

- **`fl26swiss`**
  - A new season for our own cups: `ic_register_reg` resets a stale `+0x2fc` before `register_all`. Without this, cups that never go through the July teardown stayed in 2026.
  - Leagues of 2–3 clubs get their real calendar (`league_dates`). They used to keep the game's August dates.
- **`fl26join`**
  - `fl26_join_rblock`: competitions barred from every season.
  - `rcap` / `rcapout`: a cap on a set of leagues, and where a club that is left out goes back to.
  - `rmap`, `rkept`, `rparity`, `rprom2`, `rshape`, `rsleep`.

To build the DLLs: `native/build-swiss.sh` and `native/build-join.sh` (zig cc).

## Known open points

- **Awards:** "Títulos individuais" and "Time do torneio" stay empty in our own cups. The game does not write awards for them, so the DLL will have to.
- **Sudamericana and Recopa:** the Sudamericana groups (ccup 256) and the Recopa Sudamericana (258) do not start in some seasons. The July-based year guard in `ccup_fill_one` is the suspect.
- **Shrinking leagues:** a departmental league that sends a club up every year can shrink. Primera B Pando (Bolivia) is down to one club.
- **Liga BetPlay play-offs:** after the block on 160/161, the Liga BetPlay popup and the champion in the game's history still have to be checked in game.

Needs FL 2027 and the NewLife Database 1.6b4. Start a **new** Master League: ids moved since the last test build, so earlier saves do not carry over.
