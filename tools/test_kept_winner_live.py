"""python test_kept_winner_live.py -- a play-off's winner kept for the season end is the one its
played matches name, not another career's (k050i season test, 30.11.2026).

What went wrong: fl26swiss keeps a national cup's winner when its last match is played (the
promotion play-offs, 13-19 June) and fl26chain asks for it at the season end, when the matches are
gone. What is kept is written to fl26swiss-state.bin in the save folder and read back after a load,
by club and date. A career of the same club started again in that folder writes records with the
same dates; after the load on 25 June the read gave the earlier career's winners, the daily look
(season_end_keep) saw a winner kept less than 60 days ago and left it, and at the season end
fl26chain found 28 of the 42 winners among neither entrant ("no winner (0 of its 1 ties played)":
the play-off's winner went down, the club it beat came up) and 6 among the entrants but on the
losing side (sent up the club that had lost).

Now: season_end_keep keeps a winner it has only while the cup's played matches name the same club
(ccup_ko_winner); one they do not name is replaced, with a log line. Each winner kept is written
to the save folder at once (state_store), so a save made days later carries the play-offs of this
career. fl26chain says so when the winner fl26swiss kept is none of the play-off's entrants,
instead of a plain "no winner". What the game does with it is the season test's: two careers of
one club in one save folder, save on 25 June, restart, load, past the season end; every
"won by X as fl26swiss kept it" names the X of that run's "cup N won by X".
"""
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
SWISS_C = os.path.join(HERE, "native", "fl26swiss.c")
CHAIN_C = os.path.join(HERE, "native", "fl26chain.c")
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
    chain = open(CHAIN_C, encoding="utf-8").read()

    sek = body(swiss, "static void season_end_keep(int after)")
    keep = sek[sek.index("cupwin_t* cw = cupwin_of((uint16_t)r);"):]
    ok("season_end_keep no longer skips a recently kept winner on its date alone",
       "if (cw && ad >= cw->day && ad - cw->day < 60) continue;" not in sek)
    ok("... it asks the played matches for the winner (ccup_ko_winner) when one is kept",
       re.search(r"if \(cw && ad >= cw->day && ad - cw->day < 60\) \{\s*uint32_t live = ccup_ko_winner\(\(uint16_t\)r\);", keep))
    ok("... and leaves the kept one only when they name the same club",
       "if (!live || same_club(live, cw->club)) continue;" in keep)
    ok("... a different one is logged and replaced through ccup_keep_national_winner",
       "is not the one its played matches name" in keep
       and keep.index("is not the one its played matches name") < keep.index("ccup_keep_national_winner((uint16_t)r);"))

    ck = body(swiss, "static void ccup_keep_national_winner(uint16_t r)")
    ok("ccup_keep_national_winner writes what it kept to the save folder at once",
       re.search(r"kept for the season end\", \(unsigned\)r, w, today\(\)\);.*?state_store\(\);\s*return;", ck, re.S))
    ok("... only after the cup's matches are all there and played",
       ck.index("ccup_unplayed(r) != 0) return;") < ck.index("state_store();"))

    ok("... but season_end_keep's daily look (up to 90 cups on a load day) writes once, after it",
       "if (g_keep_batch) g_keep_batch = 2;" in ck
       and sek.index("g_keep_batch = 1;") < sek.index("for (int r = 1; r < 4096; r++)")
       and sek.index("if (g_keep_batch == 2) state_store();") > sek.index("ccup_keep_national_winner((uint16_t)r);")
       and "g_keep_batch = 0;" in sek[sek.index("if (g_keep_batch == 2) state_store();"):])

    gp = body(chain, "static void groups_pre(void* ctx)")
    ok("fl26chain says when fl26swiss's kept winner is none of the entrants",
       "is none of its entrants" in gp
       and gp.index("as fl26swiss kept it") < gp.index("is none of its entrants") < gp.index("no winner (%s)"))
    ok("... and still only takes a kept winner that is an entrant",
       "if (same_club(ent[e], k)) { w = ent[e]; break; }" in gp)
    print("all passed")


if __name__ == "__main__":
    main()
