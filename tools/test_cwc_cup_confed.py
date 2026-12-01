"""python test_cwc_cup_confed.py -- a champion's Club World Cup place is its cup's confederation,
not its country's (B539, teeje4920 28.11.2026, ticket 1574932746667819111).

What went wrong: an Israeli club (Israel is in UEFA) won our CAF Champions League. fl26swiss
gave each champion the confederation of the club's COUNTRY: in the game's own four-club Club
World Cup the CAF champion was not found (so Wydad was added as the African club) and the
Israeli club then took the place of a European entrant; in the Club World Cup of 32 it was
counted as a UEFA title holder, not as one of the CAF's.

Now: cwc_cup_confed() names the confederation of a champions' cup -- the game's Champions League
(4), Libertadores (10) and AFC Champions League (16) knockouts, and ours by their comp= (CAF 6,
CONCACAF 13, OFC 14) -- and both Club World Cups use it for a champion; the club's country
decides only when the cup's confederation is not known. The 32's titles are taken for every
confederation before any ranking place, so a ranking of the club's country cannot take a title
holder of another confederation first. Places won by the ranking stay by the club's country.
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SWISS_C = os.path.join(HERE, "native", "fl26swiss.c")
N = 0


def ok(name, cond):
    global N
    assert cond, name
    N += 1
    print("ok %d - %s" % (N, name))


def body(src, head):
    i = src.index(head + "\n{")
    j = src.index("\n}\n", i)
    return src[i:j]


def main():
    swiss = open(SWISS_C, encoding="utf-8").read()

    # the cup -> confederation map
    cc = body(swiss, "static int cwc_cup_confed(uint16_t cup)")
    m = dict((int(a), int(b)) for a, b in re.findall(r"case (\d+): return (\d+);", cc))
    ok("our CAF champions' cup (comp 6) is the CAF's (5)", m.get(6) == 5)
    ok("our CONCACAF cup (comp 13) is the CONCACAF's (6)", m.get(13) == 6)
    ok("our OFC cup (comp 14) is the OFC's (7)", m.get(14) == 7)
    ok("the comp numbers are the zone strip's (ZC_CAFCL 6, ZC_CONCACAF 13, ZC_OFC 14)",
       re.search(r"ZC_CAFCL = 6\b", swiss) and re.search(r"ZC_CONCACAF = 13\b", swiss) and re.search(r"ZC_OFC = 14\b", swiss))
    ok("... read through ccup_zcomp (the ccup lines' comp=)", "switch (ccup_zcomp(cup))" in cc)
    ok("the game's Champions League knockout is UEFA's", "if (cup == R_UCLKO) return 2;" in cc
       and re.search(r"#define R_UCLKO 4\b", swiss))
    ok("the Libertadores knockout (10) is CONMEBOL's", "if (cup == 10) return 4;" in cc
       and re.search(r"#define R_LIBKO\s+10\b", swiss))
    ok("the AFC Champions League knockout (16) is the AFC's", "if (cup == 16) return 3;" in cc)
    ok("... the same cups CWC_QUOTA names for UEFA, CONMEBOL and the AFC",
       '{ 2, 12, 4, "UEFA", 1 }' in swiss and '{ 4, 6, 10, "CONMEBOL", 1 }' in swiss
       and '{ CWC_AFC, 5, 16, "AFC", 1 }' in swiss)
    ok("a cup it does not know gives 0 (the country decides)", cc.rstrip().endswith("return 0;"))

    ch = body(swiss, "static int cwc_champ_confed(void* blk, uint16_t cup, uint32_t club)")
    ok("cwc_champ_confed: the cup's confederation first",
       ch.index("cwc_cup_confed(cup)") < ch.index("team_country(blk, club)"))
    ok("... else the country's, and without a confed line 5 as before",
       "return g_confed_n ? confed_of(team_country(blk, club)) : 5;" in ch)

    # the game's own four-club Club World Cup
    gc = body(swiss, "static u32vec* cwc_game_champions(u32vec* list)")
    ok("the game's cup: our CAF champion is found by its cup, not its country",
       "cwc_champ_confed(blk, cc[k], cw[k]) == 5" in gc
       and "(g_confed_n ? confed_of(team_country(blk, cw[k])) : 5) == 5" not in gc)
    ok("... and a champion replaces an entrant of its cup's confederation",
       "int want = cwc_champ_confed(blk, cc[k], cw[k]);" in gc
       and "int want = g_confed_n ? confed_of(team_country(blk, cw[k])) : 5;" not in gc)
    ok("... the entrant it replaces is still found by the entrant's country",
       "confed_of(team_country(blk, list->b[i])) == want" in gc)

    # the Club World Cup of 32
    qf = body(swiss, "static int cwc_quota_field(int play_year, u32vec* offered)")
    t = qf[qf.index("/* the titles, newest first */"):qf.index("/* the ranking */")]
    ok("the 32: a title counts for its cup's confederation",
       "int cf = cwc_cup_confed(creg[i]);" in t and "if (!cf) cf = cwc_confed_of(blk, c);" in t)
    ok("... the country's only when the cup's is unknown",
       t.index("cwc_cup_confed(creg[i])") < t.index("cwc_confed_of(blk, c)"))
    ok("the titles of every confederation come before any ranking (two passes)",
       "for (int qq = 0; qq < 2 * CWC_NQ; qq++)" in qf and "titles_only = qq < CWC_NQ" in qf
       and "if (titles_only) continue;" in qf
       and qf.index("if (titles_only) continue;") < qf.index("/* the ranking */"))
    r = qf[qf.index("/* the ranking */"):qf.index("places a confederation could not fill")]
    ok("the ranking places stay by the club's country",
       r.count("cwc_confed_of(blk, c) != conf") == 2 and "cwc_cup_confed" not in r)
    ok("the OFC's places still go to the AFC in the second pass",
       "if (conf == CWC_AFC && to_afc)" in qf and "to_afc = want - np[q];" in r)

    print("1..%d" % N)


if __name__ == "__main__":
    main()
