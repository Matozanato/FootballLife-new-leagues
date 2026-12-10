"""python test_conmebol_real_days.py -- #178 (nissindiaz): the real 2026 CONMEBOL calendar (Libertadores F1/F2 in February,
the Sudamericana's first stage in March, its play-off in July) is a world's choice: a recipe with "conmebol" in its
country_rules (tools/conmebol, which also writes `sline fl26_swiss_libcal` for fl26swiss). Every other modern CONMEBOL
world -- the GigaPack's -- keeps beta 4's days and fills (F1 6/13, F2 18/25, F3 on 34, first stage 40, play-off 146/153).
"""
import os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import leaguebuilder as B

N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def main():
    beta4 = {"libertadores_1": (6, 13), "libertadores_2": (18, 25), "sudamericana_first": (40,),
             "sudamericana_playoff": (146, 153)}
    ok("a modern world without the rules: beta 4's days", B.conmebol_days({"conmebol": "modern"}) == beta4)
    ok("and its fills", B.conmebol_fills({"conmebol": "modern"}) == {"libq_1": 2, "libq_2": 14, "sam_first": 36,
                                                                        "sam_group": 49, "spo": 140})
    ok("other country rules alone change nothing", B.conmebol_days({"country_rules": ["argentina", "peru"]}) == beta4
       and not B.conmebol_real({"country_rules": ["argentina"]}))
    real = {"conmebol": "modern", "country_rules": ["argentina", "conmebol"]}
    ok("with tools/conmebol: the real days", B.conmebol_days(real) == {
        "libertadores_1": (34, 41), "libertadores_2": (48, 55), "sudamericana_first": (61,), "sudamericana_playoff": (202, 209)})
    ok("and the real fills", B.conmebol_fills(real) == {"libq_1": 2, "libq_2": 42, "sam_first": 45, "sam_group": 70, "spo": 148})
    ok("days by hand checked against the real rooms", B.conmebol_days(dict(real, conmebol_days={"libertadores_2": [50, 57]}))
       ["libertadores_2"] == (50, 57))
    try:
        B.conmebol_days(dict(real, conmebol_days={"libertadores_2": [20, 25]}))
        ok("a real-calendar day before its fill refused", False)
    except B.BuildError:
        ok("a real-calendar day before its fill refused", True)
    print("1..%d" % N)


if __name__ == "__main__":
    main()
