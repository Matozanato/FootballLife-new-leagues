# What's new in the next Mod Studio update (not released yet)

The fixes of what you reported since 0.4.1. The version number and the date come when it is
released; until then this page only collects what is done and tested.

## Fixed

- **Build of a world made editable no longer copies the whole world first when only pictures or
  kits changed.** The safety copy (Restore points) is made only before a full Build, and its
  progress is written in the Build log as it goes.

## New

- **Quick Build for logos and kits.** When you change only crests, logos, flags or kits since the
  last Build, Build redoes only those instead of the whole world. This works for a world made
  editable from a zip too, and for a club that gets its first crest. When a full Build is needed,
  the first line of the log says why.
