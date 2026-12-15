# Assemble an append-only world

Powered by FL ModStudio. BobZ96 adapted the staging and digest checks from its expansion builder. This tool uses the same [table audit](AUDIT.md) and its MIT-derived reader. Keep the original project notices. Use Python 3.11 or later.

~~~powershell
python -B capacity/test_assemble.py
python -B capacity/assemble.py ../baseline ../changes ../assembled
~~~

The first command creates fictional rows in temporary storage. The second expects private offline exports. Use three separate sibling directories. The destination must be absent and its parent must exist. Run only one writer at a time and keep the inputs unchanged.

1. Place all ten tables under baseline/common/etc/pesdb. Place fl26world.txt directly under baseline, or provide its complete replacement under changes.
2. Put at least one full replacement table in changes/common/etc/pesdb. Preserve all existing rows and their order. For example, to add an entrant, append a fresh keyed entry with an unused position and update the league clubs count in the complete replacement recipe.
3. The tool hashes each selected input, audits the overlay and copies only the recipe and ten tables into a temporary directory. It checks every copied digest and reruns the audit. Each league needs a matching RID and CID, its stated number of distinct participants and a finite chain of parent leagues. Only then is the directory renamed. The printed pairs give final and added row counts.
4. On a missing link or incorrect count inspect the complete staged inputs. On a digest failure freeze the source export before retrying. Existing destinations are refused. Keep all outputs private.

Use this path for ordinary league fields with one complete registration list per competition. A shared competition across phases or a dynamic field may need a different counting rule. The tool does not reconstruct country-specific exceptions, migrate careers, validate every recipe directive or install a world. Follow the [league tutorial](../WORLD.md) for registration and scheduling.
