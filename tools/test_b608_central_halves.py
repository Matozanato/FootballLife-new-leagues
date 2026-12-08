"""B608 (beta 3, antonimus_): Apertura + Clausura of one league is two halves, not a split by
division. Written as tier 1, fl26swiss rejected the Central American Cup contract and the module
stayed off for the whole career (no continental cups at all)."""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leaguebuilder as LB

ok = 0


def check(cond, what):
    global ok
    if not cond:
        raise SystemExit("FAIL: " + what)
    ok += 1


# the player's world: Costa Rica 194 (Apertura) + 195 (Clausura), 10 clubs each, two legs
halves = {194: (10, 2), 195: (10, 2)}
check(LB.central_phase_kind([194, 195], halves) is False, "Apertura + Clausura of 10 + 10 are halves (tier 0)")
check(LB.central_phase_kind([194], halves) is False, "one phase is not tiered")
# a real split by division: the whole league and two groups of it (the runtime needs tier 2)
split = {1: (12, 2), 2: (6, 2), 3: (6, 2)}
check(LB.central_phase_kind([1, 2, 3], split) is True, "12 = 6 + 6 is a split by division")
# two phases of different sizes that are no split stay unsupported
check(LB.central_phase_kind([1, 2], split) is None, "12 then 6 is neither halves nor a split")
check(LB.central_phase_kind([1, 2], {1: (10, 2), 2: (10, 2), 3: (0, 0)}) is False, "equal halves")
print("test_b608_central_halves: %d OK" % ok)
