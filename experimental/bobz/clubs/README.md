# Club lists and career league selection

Powered by FL ModStudio. These are full C source templates derived from FL Mod Studio by Matozanato and contributors. The upstream history credits vmican for the pool slot selection request. BobZ96 extended club assignment, seasonal fields, ranking inputs, country labels and the Become a Legend league menu. Retain the repository LICENSE, LICENSE-MIT and upstream notices. Internal comments and local examples were removed. Signature constants are resolved privately during the build.

## Build on Windows x64

Use Git, 64-bit Python 3.10+, Zig 0.15.2 for fl26clubs and Zig 0.16.0 for fl26confgroups. Provide your own FL_2027.exe with SHA-256 b95b754394cc03e81c43038fd5dc6a47ca0f00f524694c89859d32ffac2be57b. The build reads it without launching or writing it. From this directory in PowerShell, adapt the paths in the following commands. The output directory must not exist yet.

    git clone https://github.com/Matozanato/FootballLife-new-leagues.git ../studio
    python -IB build.py ../game/FL_2027.exe ../studio ../zig015/zig.exe ../zig016/zig.exe ../private-selectors

The script reads tools/native/fl26layout.h from upstream revision 7189e862338248c8d3a18011d640317cb21ca581. Use a full clone. The C files contain placeholders until build time. Do not distribute the generated sources or binaries.

| Output | SHA-256 reproduced from the public template against the reference installation |
|---|---|
| fl26clubs.dll | 7e83d258162471c0a90ceebf56cc7da117a74591f75a044804939be0fff2b5be |
| fl26confgroups.dll | 6fea5f1260c55a3d17fc0a36110ceb6031eab8e7408f71006703aed0258db012 |

Both hashes matched the installed files byte for byte under the toolchains above. Check compiler versions first if the hashes differ. No native career session was launched for this verification.

## Configure your world

The synthetic examples in test_selector.c call actual functions in the generated sources. They run automatically after compilation. The tests avoid the game installation entry points.

1. Pass flat pairs of list slot and competition ID to fl26_clubs_divisions. The count is in pairs. The custom range is 81 through 511 excluding the unassigned slot 123. Competition 701 on slot 81 and 703 on 82 are accepted in the example. The call resets the previous mappings.
2. When later phases would hide part of a division, supply the season's complete permanent IDs with fl26_clubs_field. The example publishes three participants for 2042 and two for 2043, checks reuse of allocated space and clears the list with zero length. Validate uniqueness yourself. The shared pool has 4096 ID cells. Clearing a field does not release its reservation.
3. Supply pairs of permanent team ID and tier to fl26_clubs_ftier. Valid tiers are 1 through 9. The last valid value for a repeated team wins. These calls use consecutive buffers, not live career handles.
4. Register a fallback country name with fl26_confgroups_cname and translated labels with fl26_confgroups_cname_lang. A language key must be one to three bytes. Test the fallback before switching the game language. Connect the slot to its country and confederation using fl26_confgroups_country and fl26_confgroups_slot.
5. For a synthetic selection view call fl26_confgroups_raeview with slot, team ID array, count and UTF-8 label. The DLL copies the list. The loader must pass those views. Country labels alone cannot create missing league records.

## Native integration checklist

Close the game and use an isolated Football Life 2027 profile with its own saves and backups. Keep the compatible FL Mod Studio modules, including capacity and competition table support. Replace the two matching DLLs in that profile's SiderAddons/modules folder, using the corresponding Lua loaders and your own world recipe. Never load two copies of either selector. Check sider.log for mismatched signatures and missing exports. Stop and restore the profile on a partial installation.

Compare Select Team and Master League club lists with your complete division field. Verify a club without a league is not silently assigned to a neighboring division. Start a new Become a Legend career and browse confederation, country and league. A view needs a regulation containing a strict majority of its clubs. A pool without a league record may remain unavailable. Verify the chosen league actually determines the starting club. Repeat after language change and season rollover. The offline assertions test the input contracts and copied data only.
