/* B579 (naiveoctopus 04.12.2026, GigaPack, Rangers; mato 04.12.: "klubovi u Europi bye"): a
   single-match league cup's first round (27 August, leaguebuilder LEAGUE_KO_DAYS 238) was on FL27's
   European play-off day, and the club played the cup while its Europa League match was simulated.

     zig cc -O2 -fno-sanitize=undefined -w test_b579_likecup.c -o test_b579_likecup.exe && test_b579_likecup.exe

   (tools/test_b579_likecup.py builds and runs it.) Exit code 1 on any failure.

   fl26swiss.c without the game (FL26_RCAL_TEST, FL26_STATE_TEST), a Scottish League Cup of 12 (4
   byes) on LEAGUE_KO_DAYS and the world file's qround lines, for every season 2026..2060 of FL27:
     - with more European places among its clubs than byes (5 > 4) no round but the final is on or
       next to a European day (euro_near, FL27's own league phases), every moved round on a
       Tuesday .. Thursday, the rounds in order three days apart at least, the final unmoved;
       2026: the first round on Tuesday 6 October (22 September is the national cups' first round,
       natcup_day), the second on 27 October, the third on 10 November;
     - with no more places than byes (4) the days are the world file's (the clubs in Europe take
       the byes in the draw instead);
     - asked again in the season (ccup_day for the leagues' busy days, the records) the same days;
     - FL26: the days as before (FL27 only; no FL26 rig since 21.11.). */
#define FL26_RCAL_TEST
#define FL26_STATE_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>

static int g_today_test = 220, g_year_now = 2026;
static char g_path_test[MAX_PATH + 64];
int rcal_test_today(void) { return g_today_test; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return -1; }
int state_test_date(void) { return g_year_now * 365 + g_today_test; }
uint32_t state_test_user(void) { return 0; }
const char* state_test_path(void) { return g_path_test; }

static int fails = 0;
static void expectf(int ok, const char* what, int y)
{
  if (!ok) { printf("  FAIL  %d: %s\n", y, what); fails++; }
}

static int qrounds(void)
{
  uint16_t v[3 * 11]; int n = 0;
  for (int c = 0; c < 3; c++) {
    uint16_t* e = v + 3 * n++; e[0] = (uint16_t)(10 + c); e[1] = 3; e[2] = (uint16_t)(500 + c);
    e = v + 3 * n++; e[0] = (uint16_t)(10 + c); e[1] = 2; e[2] = (uint16_t)(510 + c);
  }
  uint16_t* e = v + 3 * n++; e[0] = 10; e[1] = 1; e[2] = 520;
  e = v + 3 * n++; e[0] = 12; e[1] = 1; e[2] = 522;
  return fl26_swiss_qrounds(v, n);
}

static const uint32_t KO_DAYS_WORLD[6] = { 238, 265, 300, 356, 13, 73 };   /* leaguebuilder LEAGUE_KO_DAYS */

static void cup(int n)
{
  ccup_t* c = &g_ccup[0];
  memset(c, 0, sizeof *c);
  c->reg = c->ko = 655; c->like = 23; c->groups = 0; c->n = (uint16_t)n; c->nd = 6;
  for (int e = 0; e < n; e++) { c->ereg[e] = 133; c->erank[e] = (uint8_t)(e + 1); }
  for (int j = 0; j < 6; j++) c->days[j] = (uint16_t)KO_DAYS_WORLD[j];
  g_nccup = 1; g_ccup_gen++;
}

/* places of reg 133: 1-2 Champions League, 3 Europa League, 4-5 Conference League (+ the cup winner) */
static void places(int n)
{
  uint16_t v[4 * 8]; int k = 0;
  static const uint8_t comp[5] = { UCLQ, UCLQ, UELQ, UECLQ, UECLQ };
  for (int i = 0; i < n && i < 5; i++) { uint16_t* e = v + 4 * k++; e[0] = 133; e[1] = (uint16_t)(i + 1); e[2] = comp[i]; e[3] = 0; }
  uint16_t* e = v + 4 * k++; e[0] = 900; e[1] = 1; e[2] = UCLQ; e[3] = 0;     /* another country */
  fl26_swiss_access(v, k);
}

static int on_euro(uint32_t d)
{
  if (euro_near(d)) return 1;
  for (size_t i = 0; i < sizeof FL27_LP_DAYS / sizeof *FL27_LP_DAYS; i++) if (FL27_LP_DAYS[i] == d) return 1;
  return 0;
}

int main(void)
{
  setvbuf(stdout, 0, _IONBF, 0);
  snprintf(g_path_test, sizeof g_path_test, "%s", "test_b579_state.bin");
  g_native_uefa = 1; g_test_year = 2026; g_qr_sy = -1;
  if (qrounds() != 8) { printf("FAIL: qround lines not taken\n"); return 1; }

  printf("FL27, a cup of 12 (4 byes), 5 European places among its clubs\n");
  cup(12); places(5);
  for (int y = 2026; y <= 2060; y++) {
    g_test_year = y; g_qr_sy = -1;
    uint32_t d[CCUP_MAX_DAYS]; int eu, byes;
    int mv = like_days(&g_ccup[0], d, &eu, &byes);
    expectf(eu == 5 && byes == 4, "5 places, 4 byes", y);
    expectf(mv >= 0, "moved where it must (never 'no room')", y);
    if (y == 2026) expectf(mv > 0, "2026: the first round was on the play-off's first leg (238): moved", y);
    int ok_euro = 1, ok_mid = 1, ok_ord = 1;
    for (int j = 0; j < 5; j++) {
      if (on_euro(d[j])) ok_euro = 0;
      if (d[j] != KO_DAYS_WORLD[j] && (wday_in(d[j], y) < 1 || wday_in(d[j], y) > 3)) ok_mid = 0;
      if (like_pos(d[j + 1]) < like_pos(d[j]) + 3) ok_ord = 0;
    }
    expectf(ok_euro, "no round on or next to a European day", y);
    expectf(ok_mid, "a moved round on a Tuesday .. Thursday", y);
    expectf(ok_ord, "in order, three days apart at least", y);
    expectf(d[5] == KO_DAYS_WORLD[5], "the final unmoved", y);
    uint32_t d2[CCUP_MAX_DAYS]; int eu2, byes2, same = like_days(&g_ccup[0], d2, &eu2, &byes2) == mv;
    for (int j = 0; j < 6; j++) same &= d2[j] == d[j];
    expectf(same, "asked again (ccup_day, the records): the same days", y);
    if (y <= 2028 || mv <= 0) {
      char b[6][24];
      printf("  %d (%d moved):", y, mv);
      for (int j = 0; j < 6; j++) printf(" %s", dstr(d[j], b[j], sizeof b[j]));
      printf("\n");
    }
    if (y == 2026) expectf(d[0] == 278 && d[1] == 299 && d[2] == 313 && d[3] == 356,
                           "2026: 6 October, 27 October, 10 November, the quarter-final 23 December as before", y);
  }

  printf("FL27, the same cup with 4 places: the world file's days (the byes are theirs)\n");
  places(4);
  for (int y = 2026; y <= 2060; y++) {
    g_test_year = y; g_qr_sy = -1;
    uint32_t d[CCUP_MAX_DAYS]; int eu, byes;
    int mv = like_days(&g_ccup[0], d, &eu, &byes), same = 1;
    for (int j = 0; j < 6; j++) same &= d[j] == KO_DAYS_WORLD[j];
    expectf(eu == 4 && mv == 0 && same, "not moved", y);
  }

  printf("FL27, a cup of 16 (no byes), 1 place: off the European days\n");
  cup(16); places(1);
  for (int y = 2026; y <= 2060; y++) {
    g_test_year = y; g_qr_sy = -1;
    uint32_t d[CCUP_MAX_DAYS]; int eu, byes;
    int mv = like_days(&g_ccup[0], d, &eu, &byes), clear = 1;
    for (int j = 0; j < 5; j++) clear &= !on_euro(d[j]);
    expectf(byes == 0 && mv >= 0 && clear, "no round on or next to a European day", y);
    if (y == 2026) expectf(mv > 0, "2026: moved", y);
  }

  printf("FL26: the days as before\n");
  g_native_uefa = 0; cup(12); places(5);
  for (int y = 2026; y <= 2040; y++) {
    g_test_year = y; g_qr_sy = -1;
    uint32_t d[CCUP_MAX_DAYS]; int eu, byes;
    int mv = like_days(&g_ccup[0], d, &eu, &byes), same = 1;
    for (int j = 0; j < 6; j++) same &= d[j] == KO_DAYS_WORLD[j];
    expectf(mv == 0 && same, "FL26 unchanged", y);
  }

  remove(g_path_test);
  printf(fails ? "FAILED: %d\n" : "all passed\n", fails);
  return fails ? 1 : 0;
}
