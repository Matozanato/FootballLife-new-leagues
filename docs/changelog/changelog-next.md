# What's new in the next Mod Studio update (not released yet)

The fixes of what you reported since 0.4.0. The version number and the date come when it is
released; until then this page only collects what is done and tested.

## Fixed

- **Build no longer stops with "no Player.bin" in a world of the game's clubs only** (#159, FL 2027 and FL26). When every club of the new leagues was a club of the game and the recipe changed no player, the world keeps the game's players and has no player table of its own, and Build stopped at *players: writing them into the tables* with `no Player.bin in ...\<world>.building\common\etc\pesdb`. Build now reads those clubs' squads from the game's tables to set their money. Build the world again.
- **The Conference League league phase gets its 36 clubs in a career's first season** (#152, FL 2027). At the late-August draw a club of the Conference League play-off could also be given one of the direct places by its league position: in the first season that order is the squads' strength, worked out again at the draw, so the club came back under another position. When it won the play-off it was in the list twice, and the league phase had 35 clubs (102 matches, some clubs with 5 opponents). A club of a play-off or a qualifying round now gets into a league phase only by winning its tie. Install the modules again; a career that already had its draw keeps its 35 clubs that season.

## New
