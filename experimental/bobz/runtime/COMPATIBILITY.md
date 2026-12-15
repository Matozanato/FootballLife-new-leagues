# Studio 0.5.0 compatibility

**[All eight patches now have an offline-tested path for 0.5.0](../studio050/README.md).** Run python -B runtime/compare.py ../studio --studio050 for the reviewed set. Each input matches the pinned candidate and all eight checks pass. For a future revision add its commit after the clone path.

## Baseline before the port

The table below describes the earlier patch files applied directly to 0.5.0. It explains why a separate set was necessary.

Matozanato's [Studio 0.5.0](https://github.com/Matozanato/FootballLife-new-leagues/tree/c0b8844463ea6c64b86bb08c20e335d2a6db030b) changes seven of the eight input sets used here. Keep the [runtime builder](README.md), [capacity generator](../capacity/README.md) and [promotion chain](../chain/README.md) on their documented revisions. A newer checkout can still supply those Git objects.

## Reproduce the comparison

Use Python 3.10+, Git and a full Studio clone containing both pinned commits and the candidate. From the expansion root run

~~~powershell
python -B runtime/compare.py ../studio
python -B runtime/compare.py ../studio HEAD
~~~

The first command checks the release. The second checks the commit currently selected in your clone. Compare the printed commit before interpreting differences. [compare.py](compare.py) reads tracked Git objects into a temporary directory and uses git apply --check --unidiff-zero. Neither checkout is modified. A missing historical commit requires a complete clone. A failed control means stop and inspect the pinned source and patch first.

| Patch | Pinned check | 0.5.0 check | Input review |
|---|---|---|---|
| fl26match | Pass | Pass | Same Lua file. The native provider is a separate question. |
| fl26clubs | Pass | Pass | Changed Lua. Compare division selection. |
| fl26comptab | Pass | Pass | Changed Lua. Check table routing between stages. |
| fl26confgroups | Pass | Pass | Changed Lua. Verify group membership and labels. |
| fl26regen | Pass | Pass | Changed Lua. Compare the first intake. |
| chain | Pass | Pass | Changed fl26chain.c. Check promotion ownership and replay. |
| fl26swiss | Pass | Fail | Reconcile the changed Swiss Lua before testing draws. |
| capacity | Pass | Fail | Review test_cidwide.py and mkleague.py. Check ID widths and generation together. |

Zero-context insertions can land at an obsolete line even when Git accepts them. For every changed input compare the original and new enclosing functions, identify work already implemented upstream and reapply only the missing behavior in a disposable branch. Run the matching [component tests](../COMPONENTS.md) before considering a new pin. This check covers the file paths in the eight patches. It cannot certify headers, ABI, plugin order or gameplay.

## Separate decisions

- [PK32Fix](../pk32/README.md) has a separate experimental build for the 0.5.0 native match provider. It does not upgrade the six-module runtime.
- [LoadingFix](../loading/README.md) overlaps the Studio cache. Use the [profile planner](../ENGINE.md) to detect known loader names and review indirect loads manually.
- [Season replay](../calendar/REPLAY.md) gives a fixture and reload acceptance procedure. Repeat it after changing providers.
