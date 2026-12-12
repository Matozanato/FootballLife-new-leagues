"""The Libertadores' and the Sudamericana's days as data of the world (27/11/2026): `sline fl26_swiss_libcal` -- the real 2026 calendar of the modern CONMEBOL
competitions (CONMEBOL's base dates, nissindiaz's commit e46e1f3), which fl26swiss moves to the same weekday of each calendar year (cday).  The days are in the
DLL's frame (the day of 2026's year, 0-based): the Libertadores on Wednesdays, the Sudamericana on Thursdays.  Without the line the DLL keeps the same defaults.
  F3 (Libertadores phase 3)    4 and 11 Mar            62, 69
  groups                       8, 15, 29 Apr, 6, 20, 27 May: Libertadores 97 104 118 125 139 146, Sudamericana a day later
  round of 16                  12 and 19 Aug (Lib), 13 and 20 Aug (Sud)
  quarter-finals               9 and 16 Sep (Lib), 10 and 17 Sep (Sud)
  semi-finals                  21 and 28 Oct (Lib), 15 and 22 Oct (Sud)
  final                        Saturday 28 Nov (Lib, 331), Saturday 21 Nov (Sud, 324): one match
The phases 1 and 2 and the Sudamericana's first stage and play-off are the lpre lines' own days (leaguebuilder LIBQ_P1/P2, SAM_FIRST_DAY, SPO_DAYS)."""
import os
import leaguebuilder as B

F3 = (62, 69)
GROUPS = ((97, 104, 118, 125, 139, 146), (98, 105, 119, 126, 140, 147))
KO = (((223, 230), (251, 258), (293, 300), (331, 331)), ((224, 231), (252, 259), (287, 294), (324, 324)))


def apply(pl, root, base, log=print):
    path = os.path.join(root, B.MARK)
    lines = [l for l in open(path, encoding="utf-8").read().splitlines() if not l.startswith("sline fl26_swiss_libcal ")]
    v = list(F3) + [d for s in GROUPS for d in s] + [d for s in KO for r in s for d in r]
    assert len(v) == 30
    lines.append("sline fl26_swiss_libcal " + " ".join(str(x) for x in v))
    open(path, "w", encoding="utf-8").write(chr(10).join(lines) + chr(10))
    log("conmebol: the Libertadores' and the Sudamericana's days written to the world file (libcal)")
    try:                                  # the AUF's and the OFI's emblems (tools/uruguai/emblems), after every country has its records
        from uruguai import emblems as uy_emblems
        uy_emblems.apply(pl, root, base, log)
    except ImportError as e:
        log("conmebol: the Uruguayan emblems not written (%s)" % e)
    try:                                  # 01/12/2026: the APF's emblems (tools/paraguai/emblems), the same size each
        from paraguai import emblems as py_emblems
        py_emblems.apply(pl, root, base, log)
    except ImportError as e:
        log("conmebol: the Paraguayan emblems not written (%s)" % e)
    try:                                  # 01/12/2026: Bolivia's, Colombia's, Peru's and Venezuela's emblems (the 8 approved logos)
        from . import emblems as cm_emblems
        cm_emblems.apply(pl, root, base, log)
        cm_emblems.inherit(root, log)      # 04/12/2026: a phase still on the drawn badge takes its main competition's emblem
    except ImportError as e:
        log("conmebol: the emblems of BOL/COL/PER/VEN not written (%s)" % e)
    try:   # 28/11/2026: the clubs' crests the collector downloaded (tools/conmebol/crests.py); what is not found goes to faltam-escudos.csv
        from . import crests
        crests.apply(pl, root, base, log)
    except ImportError as e:
        log("conmebol: the clubs' crests not written (%s)" % e)
    try:   # 28/11/2026: the Interligas' 36 selections call up players (type 1 + fl26sellist.txt), as the OFI's 35 do
        from paraguai import interligas as py_interligas
        py_interligas.post(pl, root, log)
    except ImportError as e:
        log("conmebol: the Interligas call-ups not written (%s)" % e)
