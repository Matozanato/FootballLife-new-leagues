/* peio310 (22.11.2026): FL27, Prijedlog C, a career's first season with a first-season list of 36
   for each league phase. The list's clubs past the direct entrants (28 / 12 / 4) play the
   qualifying from the play-off down -- but the associations' direct places went on as before:
   their clubs (Real Madrid, Barcelona, City, PSG, Bayern ...) found the league phases full, went
   to the qualifying as well, won it and put the list's clubs out (29 of the Champions League's 36
   in it, 4 of the Conference League's).

     zig cc -O2 -fno-sanitize=undefined test_first_list.c -o test_first_list.exe && test_first_list.exe

   (tools/test_first_list_native.py builds and runs it.) Exit code 1 on any failure.

   Now: the list takes the places of the strongest direct entrants, whose clubs are out of Europe
   that summer (the top-up does not bring them back either); only the direct places a season
   without the list sends to the qualifying too still go there. Checked: every list club in its
   league phase or its competition's rounds, the rounds full, no club of the big five's Champions
   or Europa League places anywhere, every club once, and a second season unchanged. */
#define FL26_RCAL_TEST
#define FL26_STATE_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>

static int g_today_test = 150, g_year_now = 2027;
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
static void expect(int ok, const char* what)
{
  printf("  %s  %s\n", ok ? "ok  " : "FAIL", what);
  if (!ok) fails++;
}

#define CLUB(i) ((uint32_t)(i) << 14 | 0x1000)
#define NL 60
static uint16_t lreg(int li)
{
  static const uint16_t BIG[5] = { R_ENG, R_ESP, R_ITA, R_GER, R_FRA };
  return li < 5 ? BIG[li] : (uint16_t)(400 + li);
}
static uint32_t tid_at(int li, int rank) { return (uint32_t)(1000 * (li + 1) + rank); }
static uint32_t club_at(int li, int rank) { return CLUB(tid_at(li, rank)); }
static void keep_table(int li)
{
  final_t* f = &g_final[g_nfinal++];
  f->reg = lreg(li); f->n = FINAL_MAX; f->day = abs_day();
  for (int k = 0; k < FINAL_MAX; k++) f->club[k] = club_at(li, k + 1);
}
static void place(int li, int rank, int comp)
{
  access_t* a = &g_access_buf[g_naccess++];
  a->reg = lreg(li); a->rank = (uint8_t)rank; a->comp = (uint8_t)comp; a->alt = 0;
}
/* test_uefa_c.c's Prijedlog C uefa lines: direct 28 / 20 / 20, qualifying 56 / 32 / 4 */
static void setup(void)
{
  memset(g_final, 0, sizeof g_final); g_nfinal = 0;
  memset(g_cupwin, 0, sizeof g_cupwin); g_ncupwin = 0;
  g_naccess = 0; g_access = g_access_buf; g_access_on = 1;
  memset(g_nq, 0, sizeof g_nq);
  for (int li = 0; li < NL; li++) keep_table(li);
  for (int li = 0; li < 5; li++) for (int r = 1; r <= 4; r++) place(li, r, UCL);
  for (int li = 5; li < 13; li++) place(li, 1, UCL);
  for (int li = 5; li < 13; li++) place(li, 2, UCLQ);
  for (int li = 13; li < 55; li++) place(li, 1, UCLQ);
  for (int li = 13; li < 19; li++) place(li, 2, UCLQ);
  for (int li = 0; li < 5; li++) for (int r = 5; r <= 6; r++) place(li, r, UEL);
  for (int li = 5; li < 15; li++) place(li, 3, UEL);
  for (int li = 15; li < 47; li++) place(li, 3, UELQ);
  for (int li = 0; li < 5; li++) place(li, 7, UECL);
  for (int li = 5; li < 20; li++) place(li, 4, UECL);
  for (int li = 55; li < 59; li++) place(li, 1, UECLQ);
}
static const uint16_t C_LINES[10][3] = { { 10, 3, 500 }, { 10, 2, 510 }, { 10, 1, 520 },
                                         { 11, 0, 531 }, { 11, 3, 501 }, { 11, 2, 511 }, { 11, 1, 521 },
                                         { 12, 0, 532 }, { 12, 3, 502 }, { 12, 2, 512 } };
/* where club c is: 0-2 a league phase, 10 + i round i, -1 nowhere, -2 twice */
static int where(uint32_t c)
{
  int at = -1;
  for (int k = 0; k < 3; k++) for (unsigned i = 0; i < g_nacc[k]; i++) if (g_acc[k][i] == c) at = at == -1 ? k : -2;
  for (int i = 0; i < NQR; i++) for (unsigned j = 0; j < g_nq[i]; j++) if (g_q[i][j] == c) at = at == -1 ? 10 + i : -2;
  return at;
}
static int each_once(void)
{
  for (int k = 0; k < 3; k++) for (unsigned i = 0; i < g_nacc[k]; i++) if (where(g_acc[k][i]) == -2) return 0;
  for (int i = 0; i < NQR; i++) for (unsigned j = 0; j < g_nq[i]; j++) if (where(g_q[i][j]) == -2) return 0;
  return 1;
}
/* the list: Champions League rank 10, Europa League 11, Conference League 12 of leagues 20-55 */
static void lists(void)
{
  for (int k = 0; k < 3; k++) {
    g_nfirst[k] = 0;
    for (int li = 20; li < 56; li++) g_first[k][g_nfirst[k]++] = tid_at(li, 10 + k);
  }
  g_nfirst[3] = 0;
}

int main(void)
{
  snprintf(g_path_test, sizeof g_path_test, "%sfl26swiss-first-test-%lu.bin", getenv("TEMP") ? getenv("TEMP") : ".",
           GetCurrentProcessId());
  DeleteFileA(g_path_test);
  setvbuf(stdout, NULL, _IONBF, 0);
  g_day_ticked = 1;
  abs_day();
  g_native_uefa = 1; g_test_year = 2026; g_qr_sy = -1;
  uint16_t v[3 * 16];
  for (int i = 0; i < 10; i++) memcpy(v + 3 * i, C_LINES[i], sizeof C_LINES[i]);
  fl26_swiss_qrounds(v, 10);
  int m1 = (0x7ff & ~(1 << 11)) & ~(1 << 9 | 1 << 10);   /* a first season: no July first rounds */

  printf("\nFL27, Prijedlog C, a career's first season: a list of 36 for each league phase\n");
  setup(); lists();
  g_new_career = 1; g_st_read_back = 0; g_first_day = -1; g_built_gdate = state_test_date();
  g_log_len = 0; g_log[0] = 0;
  int ok = access_build(1, m1);
  printf("  %u / %u / %u direct; rooms / clubs:", g_nacc[0], g_nacc[1], g_nacc[2]);
  for (int i = 0; i < NQR; i++) if (m1 >> i & 1) printf(" %d=%u/%u", i, q_room(m1, i), g_nq[i]);
  printf("\n");
  expect(ok && g_nacc[0] == 28 && g_nacc[1] == 12 && g_nacc[2] == 4, "28 / 12 / 4 direct");
  int direct_listed = 1;
  for (int k = 0; k < 3; k++) for (unsigned i = 0; i < g_nacc[k]; i++) direct_listed &= g_how[k][i].reg == 0;
  expect(direct_listed, "every direct place a club of the list");
  int full = 1;
  for (int i = 0; i < NQR; i++) if (m1 >> i & 1) full &= g_nq[i] == q_room(m1, i);
  expect(full, "every round has its new clubs (none left out short)");
  int lost[3] = { 0, 0, 0 }, wrong = 0;
  for (int k = 0; k < 3; k++)
    for (int li = 20; li < 56; li++) {
      int w = where(club_at(li, 10 + k));
      if (w == -1) lost[k]++;
      else if (w != k && (w < 10 || (w - 10) % NQ != k)) wrong++;
    }
  printf("  list clubs with no place: %d / %d / %d\n", lost[0], lost[1], lost[2]);
  expect(!lost[0] && !lost[1], "the Champions and Europa League lists: every club in its league phase or its rounds");
  expect(!wrong, "no list club in another competition");
  int ucl_po = 0;
  for (int li = 20; li < 56; li++) ucl_po += where(club_at(li, 10)) == 10;
  expect(ucl_po == 8, "the Champions League list's last 8 in its play-off");
  int big = 0;
  for (int li = 0; li < 5; li++) for (int r = 1; r <= 7; r++) if (where(club_at(li, r)) != -1) { big++; printf("    in: league %d rank %d at %d\n", li, r, where(club_at(li, r))); }
  expect(!big, "no club of the big five's Champions, Europa or Conference League places in a league phase or a round");
  /* mato 23.11.: the Conference League's list too -- none of the big five anywhere, its rounds
     topped up from the next five associations (leagues 5-9 here) */
  int big_any = 0;
  for (int li = 0; li < 5; li++) for (int r = 1; r <= 20; r++) big_any += where(club_at(li, r)) != -1;
  expect(!big_any, "no club of the big five at all (not by the top-up either)");
  expect(strstr(g_log, "place(s) of the big five in a competition with a list") != 0, "the log says so (big five)");
  int out = 0;
  for (int li = 5; li < 13; li++) out += where(club_at(li, 1)) == -1;
  expect(out == 8, "the champions' direct places taken by the list: out too");
  expect(where(club_at(7, 3)) == 11 || where(club_at(7, 3)) == 14 || where(club_at(7, 3)) == 17,
         "a Europa League direct place past the 12 (league 7's 3rd): its rounds, as in any season");
  expect(where(club_at(20, 1)) >= 10, "an association's qualifying place still in the qualifying");
  expect(each_once(), "every club once");
  expect(strstr(g_log, "direct place(s) taken by the list") != 0, "the log says so");

  printf("\nA first season with a list for the Champions League only: the big five's other places as before\n");
  setup(); lists(); g_nfirst[1] = g_nfirst[2] = 0;
  g_new_career = 1; g_st_read_back = 0; g_first_day = -1; g_built_gdate = state_test_date();
  g_log_len = 0; memset(g_log, 0, sizeof g_log);
  ok = access_build(1, m1);
  printf("  %u / %u / %u direct\n", g_nacc[0], g_nacc[1], g_nacc[2]);
  int big_uecl = 0, big_uel = 0;
  for (int li = 0; li < 5; li++) {
    int w7 = where(club_at(li, 7));
    big_uecl += w7 == UECL || (w7 >= 10 && (w7 - 10) % NQ == UECL);
    for (int r = 5; r <= 6; r++) { int w = where(club_at(li, r)); big_uel += w == UEL || (w >= 10 && (w - 10) % NQ == UEL); }
  }
  expect(ok && g_nacc[0] == 28, "28 Champions League clubs from the list");
  expect(big_uecl == 5, "the big five's Conference League places: in the Conference League");
  expect(big_uel == 10, "the big five's Europa League places: in the Europa League");
  expect(strstr(g_log, "place(s) of the big five in a competition with a list") == 0, "no big five dropped");
  expect(each_once(), "every club once");

  printf("\nThe second season: no list, as before\n");
  setup(); lists();
  g_new_career = 0; g_st_read_back = 1;
  g_log_len = 0; memset(g_log, 0, sizeof g_log);
  int m = 0x7ff & ~(1 << 11);
  ok = access_build(1, m);
  printf("  %u / %u / %u direct\n", g_nacc[0], g_nacc[1], g_nacc[2]);
  expect(ok && g_nacc[0] == 28 && g_nacc[1] == 12 && g_nacc[2] == 4, "28 / 12 / 4 direct");
  expect(where(club_at(1, 1)) == UCL && where(club_at(20, 10)) == -1, "Spain's champion direct, the list's clubs nowhere");
  expect(strstr(g_log, "first-season list --") == 0, "no first-season list");
  expect(each_once(), "every club once");

  DeleteFileA(g_path_test);
  if (fails) { printf("\n--- log ---\n%s\n%d check(s) FAILED\n", g_log, fails); return 1; }
  printf("\nall checks passed\n");
  return 0;
}
