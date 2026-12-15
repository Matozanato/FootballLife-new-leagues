[English](LAB.md) · [Português do Brasil](LAB.pt-BR.md) · [Español](LAB.es.md)

# Promote one club and build a return fixture

Use Python 3.11+ in a fresh checkout of the engine branch. Run these commands at the root. They need no installation of Football Life, player data or saved career.

~~~powershell
python -B verify_offline.py --python-only
Get-Content -Raw rules/example.json | python -IB rules/rules.py
~~~

## Read the result

The [input](rules/example.json) starts with 99001 and 99002 in the upper division. Relegate 99002 and promote 99003. In `[2, 2, 99001, 99003, 99004, 99002]` the first two numbers are field sizes. The next two are the new upper division. The last two form the lower division. The first fixture hosts 99003 at 99001. The return fixture reverses home advantage.

Use a scratch copy of the input. Set flags to 0 and repeat the pipeline with the copy. The return game must fail. Restore 512 and change target to 3. The exchange must fail because a one-for-one swap leaves two clubs. See [field and schedule constraints](rules/README.md).

## Run the native rules

Open an x64 Visual Studio 2022 Developer PowerShell with the C++ build tools. Run `python -B verify_offline.py` at the root. The [runner](verify_offline.py) builds eleven C programs in a temporary directory and runs ten Python suites. If cl is unavailable, open the developer shell or stay with the Python checks.

## Build your own season

1. [Write a world and validate its ten tables](WORLD.md) → [capacity/AUDIT.md](capacity/AUDIT.md)
2. [Choose national formats and state qualification](countries/README.md) → [native/BRAZIL.md](native/BRAZIL.md)
3. [Draw regional cups and check the calendar](native/verde.h) → [calendar/SEASON.md](calendar/SEASON.md)
4. [Restore a cup and exchange divisions](persistence/README.md) → [join/README.md](join/README.md)
5. [Resolve continental places and play world tournaments](countries/routes_test.c) → [countries/WORLD_CUPS.md](countries/WORLD_CUPS.md)
6. [Rebuild the modules and inspect the host](runtime/README.md) → [native/HOST.md](native/HOST.md)

The examples demonstrate selection, scheduling and recovery offline. The game-specific host remains a separate dependency. Do not install the test DLL as a game module.

[Database comparison tests](utilities/README.md)

[Send the JSON schedule through the competition host](host/README.md)

[Write and reopen two divisions and a cup with the Studio tools](WORLD.md) · [test_pyramid.py](capacity/test_pyramid.py)
