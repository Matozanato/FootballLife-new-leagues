# What's new in the next Mod Studio update (not released yet)

The fixes of what you reported since 0.4.0. The version number and the date come when it is
released; until then this page only collects what is done and tested.

## Fixed

- **FL27/FL26: the game could crash when you quit it.** `fl26match.dll` wrote its stats every 5 s from a thread of its own that read the user's club from the game's memory; at exit the game had already freed it (Windows error report: `fl26match.dll` offset `0x4c0d`, `c0000005`). The thread now prints the club the game's own thread saw last and reads nothing of the game. Checked in the disassembly; not yet checked in the game.
## New
