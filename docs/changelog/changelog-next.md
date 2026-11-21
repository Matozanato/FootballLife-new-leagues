# What's new in the next Mod Studio update (not released yet)

The fixes of what you reported since 0.4.0. The version number and the date come when it is
released; until then this page only collects what is done and tested.

## Fixed

- **Build no longer stops with "no Player.bin" in a world of the game's clubs only** (#159, FL 2027 and FL26). When every club of the new leagues was a club of the game and the recipe changed no player, the world keeps the game's players and has no player table of its own, and Build stopped at *players: writing them into the tables* with `no Player.bin in ...\<world>.building\common\etc\pesdb`. Build now reads those clubs' squads from the game's tables to set their money. Build the world again.

## New
