"""Qualification only lists native whole-season sources for split seasons.

Run with the path to the game's unpacked pesdb directory.
"""
import json, os, sys, tempfile
from copy import deepcopy

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
base = sys.argv[1] if len(sys.argv) > 1 else ""
if not os.path.isfile(os.path.join(base, "CompetitionRegulation.bin")):
    print("SKIPPED: give the folder with the game's tables (common/etc/pesdb)")
    sys.exit(0)
from modstudio import concacaf_allocation as CA, qualification_data as Q
from modstudio.project import Project

N = 0


def ok(what, cond):
    global N
    if not cond:
        print("FAIL", what)
        sys.exit(1)
    N += 1
    print("ok  ", what)


B = Q.B
native = {int(s.key): s for s in Q.metadata(base)[0]}
domestic = {r: (name, clubs) for r, _cid, name, clubs in B.game_leagues(base)}
for whole, first, conf in ((119, 168, 4), (51, 166, 6)):
    source = native[whole]
    name, clubs = domestic[first]
    ok("only the whole season is eligible; the phase remains in the domestic catalogue",
       first not in native and source.season_halves[0] == first and
       all(h not in native for h in source.season_halves))
    ok("the whole season inherits its domestic club count and labels both tournaments",
       source.confederation == conf and source.clubs == len(clubs) > 0
       and source.whole[0] == name and all(label in Q.inherited_text(source, {}) for label in source.whole))

legacy = {
    "world": "_FL26QualificationCleanup",
    "leagues": [{"name": "Custom", "country": "Peru", "clubs": 16, "europe": [[1, 3]]}],
    "edits": {},
    "players": {},
    "uefa_seed": [["g0166", 1, 0], ["g17", 1, 0]],
    "uefa_off": ["g169", "g17"],
    "europe_first": {"3": [501]},
    "game_europe": {"0166": [[7, 13]], "167": [], "168": [[8, 3]], "0169": [[9, 9]],
                    "051": [[1, 13]], "119": [[2, 3]], "17": [[1, 0]]},
    "concacaf": {"version": 3, "modules": {"central_american_cup": True},
                "champions_access": {"round_one": [{"source": "0166", "rank": 7},
                                                  {"source": "cup:167", "rank": 1},
                                                  {"source": "51", "rank": 1}]},
                "regional_access": {"central_american_cup": [{"source": "166", "rank": 4},
                                                            {"source": "900", "rank": 2}]}},
}
expected = deepcopy(legacy)
for key in ("0166", "167", "168", "0169"):
    del expected["game_europe"][key]
expected["uefa_seed"].pop(0)
expected["uefa_off"].pop(0)
expected["concacaf"]["champions_access"]["round_one"] = [{"source": "51", "rank": 1}]
expected["concacaf"]["regional_access"]["central_american_cup"] = [{"source": "900", "rank": 2}]
before = deepcopy(legacy)
cleaned = B.clean_qualification_sources(legacy, base)
ok("cleanup keeps retained rows and settings exactly, without transferring any berth",
   cleaned == expected and legacy == before and B.clean_qualification_sources(cleaned, base) is cleaned)
regs = B.M.load(base, "CompetitionRegulation.bin")
rows = {B.u16(regs, i + B.M.R_ID): regs[i:i + B.M.REG] for i in range(0, len(regs), B.M.REG)}
relocated = {2800: rows[51]}
for old, new in ((166, 2801), (167, 2802)):
    phase = bytearray(rows[old])
    phase[6:8] = (2800).to_bytes(2, "little")
    relocated[new] = phase
ok("exclusion follows relocated metadata without matching stock IDs",
   B.clean_qualification_sources(
       {"game_europe": {"02801": [[1, 13]], "2802": [], "2800": [[2, 13]], "166": [[1, 13]]}},
       base, regrow=relocated) == {"game_europe": {"2800": [[2, 13]], "166": [[1, 13]]}})
sources = Q.sources(cleaned, base)
ok("allocation counts use only the whole-season override and unrelated league",
   Q.allocation_counts(sources, cleaned, 4)[0][3] == Q.allocation_counts(sources, legacy, 4)[0][3]
   and Q.effective(next(s for s in sources if s.key == "119"), cleaned) == [[2, 3]])
north = {"world": "_FL26NorthCleanup", "leagues": [], "concacaf": {},
         "game_europe": {"166": [[27, 13]], "51": [[1, 13]]}}
north_clean = B.clean_qualification_sources(north, base)
changes, access = CA.generate(north, base)
clean_changes, clean_access = CA.generate(north_clean, base)
ok("CONCACAF Auto-assign uses the cleaned annual source list",
   access == clean_access and changes.pop(("qualification", "game", "166")) == (False, None)
   and changes == clean_changes
   and all(row["source"].removeprefix("cup:") not in {"166", "167"}
           for row in B.concacaf.integration_draft(Q.preview(north_clean, changes))["champions_access"]["round_one"]))
with tempfile.TemporaryDirectory() as scratch:
    path = os.path.join(scratch, "legacy.json")
    with open(path, "w", encoding="utf-8") as stream:
        json.dump(legacy, stream)
    project = Project(None)
    project.base = base
    project.open(path)
    ok("opening a legacy world marks cleanup for Save", project.dirty and project.recipe["game_europe"] == expected["game_europe"])
    project.save(path)
    project.open(path)
    expected["concacaf"] = B.concacaf.integration_configuration(expected["concacaf"])
    ok("saved recipe round-trips without another migration", project.recipe == expected and not project.dirty)
print("all %d checks passed" % N)
