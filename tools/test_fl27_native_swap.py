import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import fl27_native_swap as S
import mkleague as M
import pesdb


def entries_of(rows):
    return b"".join(pesdb.entry_pack(*r) for r in rows)


def check_plan_pairs():
    rows = [dict(team=900, rowid=1, comp=80, slot=1), dict(team=901, rowid=2, comp=80, slot=2),
            dict(team=5, rowid=3, comp=81, slot=1)]
    squads = {1: 28, 2: 25, 5: 30, 7: 3}
    todo, done = S.plan_pairs({1: 900, 2: 901}, rows, squads, set())
    assert todo == {1: 900, 2: 901} and done == []
    todo, done = S.plan_pairs({5: 902}, rows, squads, set())
    assert todo == {} and done == [5]
    for pairs, nationals in (({7: 900}, set()), ({1: 900}, {1}), ({70000: 900}, set()), ({1: 950}, set())):
        try:
            S.plan_pairs(pairs, rows, squads | {70000: 30}, nationals)
        except SystemExit:
            continue
        raise AssertionError(pairs)


def check_others():
    rows = [dict(team=66475, rowid=1, comp=1067, slot=9)]
    todo, done = S.plan_pairs({82900: 66475}, rows, {82900: 18}, set(), native=False)
    assert todo == {82900: 66475} and done == []
    filler = ["Liam Singh", "Callum Kerr", "Hamish Jackson", "Nicolas Leroux"]
    real = ["Luis Malagón", "Érick Sánchez", "Kamil Piątkowski", "Brunão"]
    assert S.filler_share(filler) >= S.FILLER and S.filler_share(real) < S.FILLER
    assert S.filler_share([]) == 0.0
    S.check_filler(todo, {82900: real, 66475: filler})
    for names in ({82900: filler, 66475: filler}, {82900: real, 66475: real}):
        try:
            S.check_filler(todo, names)
        except SystemExit:
            continue
        raise AssertionError(names)


def check_swap_entries():
    raw = entries_of([(900, 10, 80, 3), (55, 11, 80, 4), (900, 12, 1849, 1)])
    out, moved = S.swap_entries(bytearray(raw), {1: 900})
    got = [(e["team"], e["rowid"], e["comp"], e["slot"]) for e in pesdb.entry_rows(bytes(out))]
    assert moved == 2
    assert got == [(1, 10, 80, 3), (55, 11, 80, 4), (1, 12, 1849, 1)]


def check_adds():
    raw = entries_of([(10, 5, 265, 1), (11, 9, 265, 2), (12, 7, 266, 1)])
    rows = pesdb.entry_rows(raw)
    squads = {20: 30, 21: 30, 22: 2, 12: 30}
    assert S.plan_adds({265: (20, 21)}, rows, squads) == {265: [20, 21]}
    for add in ({265: (22,)}, {265: (12,)}):
        try:
            S.plan_adds(add, rows, squads)
        except SystemExit:
            continue
        raise AssertionError(add)
    out, sizes = S.add_entries(raw, {265: [20, 21]})
    got = [(e["team"], e["rowid"], e["comp"], e["slot"]) for e in pesdb.entry_rows(bytes(out))][3:]
    assert got == [(20, 10, 265, 3), (21, 11, 265, 4)] and sizes == {265: 4}
    assert S.plan_adds({265: (20, 21)}, pesdb.entry_rows(bytes(out)), squads) == {}


def check_regs():
    regs = bytearray(2 * M.REG)
    for o, (cid, kind) in zip((0, M.REG), ((265, 1), (265, 4))):
        regs[o + M.R_CID] = cid & 0xFF
        regs[o + M.R_CID_HI] = cid >> 8
        regs[o + M.R_TYPE] = kind
        regs[o + M.R_TEAMS] = 21
    out = S.set_reg_teams(regs, {265: 24})
    assert out[M.R_TEAMS] == 21 and out[M.REG + M.R_TEAMS] == 24


def check_world():
    lines = ["league 365 cid=265 region=2 country=204 slot=227 clubs=21 legs=2 name=EFL League One",
             "league 81763 cid=337 clubs=16 name=x",
             "fans 3 100 81693 81763 817630 181763",
             "sline fl26_swiss_clreal 2026 35 66808 0 0 66810 0 1",
             "ccup 687 entry=365:3,365:6"]
    out, hits = S.swap_world(lines, {134: 81763, 1264: 66808}, {265: 24})
    assert out[0].endswith("clubs=24 legs=2 name=EFL League One")
    assert out[1] == lines[1]
    assert out[2] == "fans 3 100 81693 134 817630 181763"
    assert out[3] == "sline fl26_swiss_clreal 2026 35 1264 0 0 66810 0 1"
    assert out[4] == lines[4] and hits == 2
    try:
        S.swap_world(lines, {}, {999: 3})
    except SystemExit:
        return
    raise AssertionError("missing league")


def check_tables():
    assert len(set(S.PAIRS.values())) == len(S.PAIRS)
    assert not set(S.PAIRS) & set(S.PAIRS.values())
    assert all(n < S.NATIVE_END <= c for n, c in S.PAIRS.items())
    both = list(S.PAIRS.items()) + list(S.OTHERS.items())
    assert len({t for pair in both for t in pair}) == 2 * len(both)


if __name__ == "__main__":
    check_plan_pairs()
    check_others()
    check_swap_entries()
    check_adds()
    check_regs()
    check_world()
    check_tables()
    print("OK")
