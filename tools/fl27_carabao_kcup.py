"""python tools/fl27_carabao_kcup.py <fl26world.txt> [...]

The Carabao Cup of the FL27 Master League on nissindiaz's one-regulation league cup (kcup,
PR #156): reg 272 (cid 4074, "Carabao Cup" in the Cup mode menu), the Premier League (17) on
top and the Championship (79), League One (365) and League Two (366) below. The engine makes
each round when its fill day comes: a preliminary round when the clubs below are too many,
rounds 1 and 2 (the Premier League clubs not in Europe join in round 2), round 3 (32 clubs,
the clubs in Europe join), round 4, the quarter-finals, two-legged semi-finals and the final.
The days are nissindiaz's (his lab line of 12/11/2026, day of the year, August-May season).

The world's tcup lines for reg 272 stay: the installed fl26swiss.dll has no fl26_swiss_tcup and
logs them as not used. In Cup mode fl26swiss leaves reg 272 to fl26cupmode.

Writes the line after `lpname 272 Carabao Cup` (or at the end), replacing an older kcup line;
a file that already has it is left as it is.
"""
import sys

LINE = ("kcup reg=272 top=17 low=79,365,366 size=32 sf2=27 "
        "fill=213,220,231,258,293,349,6,66 days=216,223,238,265,300,356,13,73")


def apply(path):
    with open(path, encoding="utf-8", newline="") as f:
        text = f.read()
    nl = "\r\n" if "\r\n" in text else "\n"
    lines = text.split(nl)
    if LINE in lines:
        return "ya estaba"
    lines = [l for l in lines if not l.lstrip().startswith("kcup ")]
    at = next((i + 1 for i, l in enumerate(lines) if l.strip() == "lpname 272 Carabao Cup"), None)
    if at is None:
        at = len(lines) - 1 if lines and lines[-1] == "" else len(lines)
    lines.insert(at, LINE)
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(nl.join(lines))
    return "linea %d" % (at + 1)


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    for p in sys.argv[1:]:
        print("%s: %s" % (p, apply(p)))


if __name__ == "__main__":
    main()
