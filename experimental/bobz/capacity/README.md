# Build the BobZ capacity changes

For Studio 0.5.0 follow the [separate source port](../studio050/README.md). The commands below retain the earlier baseline.

[Validate ten database tables and an expansion export](AUDIT.md)

[Build a pyramid](../WORLD.md) · [Engine notes](../ENGINE.md) · [National examples](../countries/README.md)

The upstream checkout supplies the rest of the generator. Use Git, Windows x64, Python 3.10+ and an isolated folder. Keep game files and generated patches outside your source repository. The patch uses zero context to avoid copying executable signatures from surrounding lines. Only apply to the exact revision below.

## 1. Reproduce the checkout

Start beside a clone named BobZ-Expansion. Run in PowerShell.

~~~powershell
git -c core.autocrlf=false clone --config core.longpaths=true https://github.com/Matozanato/FootballLife-new-leagues.git studio
Set-Location studio
git config core.autocrlf false
git switch --detach 1da8ac5a5afe6b4e8514bfa8ef13d61715163bb3
if ((git rev-parse HEAD) -ne '1da8ac5a5afe6b4e8514bfa8ef13d61715163bb3' -or (git status --porcelain)) { throw 'Use a clean pinned checkout' }
git apply --check --unidiff-zero ../BobZ-Expansion/capacity/capacity.patch
if ($LASTEXITCODE) { throw 'Wrong source revision or changed files' }
git apply --unidiff-zero ../BobZ-Expansion/capacity/capacity.patch
Copy-Item ../BobZ-Expansion/capacity/growthprof.py tools/
~~~

For the [synthetic world exercise](../WORLD.md) stop here. Run the remaining steps only for executable capacity checks. On Windows a long checkout path can otherwise omit generated files. The clone option above enables long paths only in this repository.

~~~powershell
python -m venv ../builder
& ../builder/Scripts/Activate.ps1
python -m pip install capstone keystone-engine unicorn
$env:FL26_EXE = (Resolve-Path ../private-game/FL_2027.exe).Path
if ((Get-FileHash $env:FL26_EXE).Hash -ne 'B95B754394CC03E81C43038FD5DC6A47CA0F00F524694C89859D32FFAC2BE57B') { throw 'Unsupported executable' }
python -B tools/test_cidwide.py
~~~

Despite the variable name this build targets FL27. Look for 39 passing checks including the executable check. The test can skip that part if the executable is missing.

## 2. Generate one coordinated set

The following command uses the research build sizes and three fictitious scheduling keys. A real build must enumerate every dated competition. A league left out can have registrations but no match dates.

~~~powershell
python -B tools/patchset.py teams-coaches-regs-players-dates-matches-upper-mlcopy-fixtures-calendar-pk32-standings-cidwide-regions --fl27 --calendar-elem4 --calendar-ids 4140 --caps teams=16000,coaches=16384,regulations=2000 --match-cap 131000 --fixture-cap 30000 --standings-tables 3600 --standings-header 1024 --player-cap 300017 --date-keys 801,802 --cup-keys 803 --date-offsets 801:1,802:4 --growth-profiles
~~~

The isolated generation produced 8130 changes including 92 CID changes and 40 growth changes. This count depends on the keys. Inspect the newly named JSON under patches and Lua under sider containing gp262144. The calendar experiment leaves the default install copy unchanged. Keep both generated outputs private.

| Change | Owner and behavior | Check before activation |
|---|---|---|
| Competition width | BobZ CID-WIDE2 widens the entry key and 58 sort accesses. The selector saturates the ordinal at 63. The builder accepts up to 4095 in wide mode. | Compare identical ordinals at CIDs 1 and 1025. Reject 4096. Check dependent native readers before exceeding their limits. |
| Career profiles | BobZ growthprof.py redirects 15 accesses to PID-based growth and familiarity arrays. Storage increases by 3145728 bytes in the block and career copy. | Start a new career. Check distinct profiles across the original 25001 boundary, reload and compare. A PID at or above 262144 uses the fallback even if the player array is larger. |
| Player and team counts | Upstream pk32 and table relocation provide index handling and storage. This profile requests 300017 player records and 16000 team records. | Distinguish record capacity, assigned IDs and playable entities. Team index guard is 0x3ffc. Count career copies and check the last registered team. |
| Lower tail | The recovered lowertail change recognizes an additional scaled address pattern in the revenue table. | Inspect club finances after relocation. A generated file alone cannot establish correct accounting. |
| Calendar and fixtures | Upstream calendar and standings steps work alongside the expanded tables. Two leagues have separate offset buckets and the cup has a dedicated key. | Never list a RID as both cup and league. Check rest, playoff order and row aliases across seasons. |

## 3. Integration boundary

Use an independent QA profile with matching Mod Studio modules. Identify the active caps loader, archive its old file outside the loaded directory and use the newly generated Lua as its sole input under the name the profile expects. Do not stack it with caps_fast, a cached set or another loader. A larger match table requires the corresponding wide match allocator. The complete allocator and every dependent native consumer are not bundled here. Keep the generated profile offline until your host supports the widths. Do not import a save made with the old layout.

The production sources were adapted for distribution. Old bytes for the 58 sort changes come from the local executable and are checked by digest. Growth checks compare digests of decoded instructions. The replacement logic remains in the source. The builder limit and boundary tests were aligned with the new key width. On signature, overlap or layout failure stop and compare the exact checkout, dependencies and executable.

## 4. Exercise the generated set in memory

Use the exact detached executable from step 1 and the paired outputs of step 2. Use a fresh Studio clone so each pattern selects one file. Only use a set you generated yourself. Keep Python assertions enabled.

~~~powershell
python -m pip install pefile unicorn==2.1.4
$sets = @(Get-ChildItem patches/*gp262144*.json)
$profiles = @(Get-ChildItem sider/*gp262144*.lua)
if ($sets.Count -ne 1 -or $profiles.Count -ne 1) { throw 'Select one matching pair' }
python -B ../BobZ-Expansion/capacity/test_growthprof.py $sets[0].FullName
python -B ../BobZ-Expansion/capacity/test_lookup.py $env:FL26_EXE $profiles[0].FullName
~~~

The [growth test](test_growthprof.py) checks the guard sites with synthetic handles, copies the region back after clearing it and tests the two constructors and reset. Require zero failures and a growth section in the JSON. A control run without that section exercises only the original guards. The [regulation test](test_lookup.py) checks 31 and 2,000 records, including high keys. It samples mode 2 and checks every supplied key in mode 0. Missing keys must resolve to the empty record. These tests execute selected routines in Unicorn. They cannot establish save compatibility or season stability.

Next, [assemble an append-only export](ASSEMBLE.md) and [measure calendar conflicts](../calendar/AUDIT.md) before native QA.
