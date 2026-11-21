# What's new in the next Mod Studio update (not released yet)

The fixes of what you reported since 0.4.0. The version number and the date come when it is
released; until then this page only collects what is done and tested.

## Fixed

- A world from a zip (GigaPack) made editable: the second Build no longer stops with "the recipe's id_lineage is ..., but this PC has no id ledger of it". The first Build now keeps the world's id file on your PC, as Make it editable does, so every Build after it finds it too (maxim_goldun6715, xandemelo6345).
- Build no longer crashes with "AttributeError: 'NoneType' object has no attribute 'get'" when the folder of id files (`%APPDATA%\FL26ModStudio\recipes\ledgers`) holds a folder named like an id file: only files count (xandemelo6345).

## New
