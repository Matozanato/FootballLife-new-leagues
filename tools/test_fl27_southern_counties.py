"""fl27_southern_counties.py: 20 distinct clubs, renamed records and distinct abbreviations."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import fl27_southern_counties as S  # noqa: E402

assert len(S.CLUBS) == len(set(S.CLUBS)) == len(S.RECORDS) == len(set(S.RECORDS)) == 20
assert len(set(S.ABBRS)) == 20 and all(len(x) == 3 for x in S.ABBRS)
rec = bytearray(S.E.T_REC)
for f in (S.L.T_ES, S.L.T_EN):
    rec[f:f + 14] = b"Liga 3 Peru 01"
rec[8:12] = (66663).to_bytes(4, "little")
new = S.rename(rec, "Croydon", "CRO")
assert new[S.L.T_EN:S.L.T_EN + 70] == new[S.L.T_ES:S.L.T_ES + 70] == b"Croydon".ljust(70, b"\0")
assert new[S.L.T_ABBR:S.L.T_ABBR + 4] == b"CRO\0" and new[8:12] == rec[8:12] and b"Peru" not in new
assert S.PLACEHOLDER.match("Copa Peru 08") and not S.PLACEHOLDER.match("Copa Peru A")
print("ok")
