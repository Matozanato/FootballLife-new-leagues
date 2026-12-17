/* test_p7relcopa (prueba 7, 10/12/2026, the user: "armá el caso en el simulador del campeón de la Copa Argentina que
   desciende, para confirmar que entra igual a la Libertadores"): the real rule -- the Copa Argentina's champion plays the
   next Libertadores even when it went down (Patronato: Copa 2022, relegated, Libertadores 2023).

     zig cc -O2 -fno-sanitize=undefined -w test_p7relcopa.c -o test_p7relcopa.exe
     test_p7relcopa.exe <fl26world.txt>

   fl26swiss.c without the game (FL26_RCAL_TEST, FL26_STATE_TEST). From the world file: its Argentine Libertadores places
   (the `uefa` lines of the Apertura 637, the Clausura 638, the Copa 59 and the annual table 30) and the Paraguayan
   relegation line (`sline fl26_swiss_parnext`, the only place cont_build leaves out a club that goes down). The Copa's
   final on day 280, the tables kept on day 360 (27/12), cont_build on New Year's day 0, as the game does. Cases:
     A. the Copa's champion is the annual table's 30th (down): it takes the Copa's place;
     B. the Copa's champion is a Primera Nacional club (not in the LPF table at all): it takes the place as well;
     C. the Copa's champion is also the Apertura's: the Copa's place goes down the annual table (alt 30).
   Each: the five Argentine places, every club once, the Copa's place by reg 59 (A, B) or by the table (C).
   Exit code 1 on any failure. */
#define FL26_RCAL_TEST
#define FL26_STATE_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>
static int g_today_test = 280, g_year_now = 2027;
static char g_path_test[MAX_PATH + 64];
int rcal_test_today(void) { return g_today_test; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }
int state_test_date(void) { return g_year_now * 365 + g_today_test; }
uint32_t state_test_user(void) { return 0; }
const char* state_test_path(void) { return g_path_test; }
static int fails = 0;
static void expect(int ok, const char* what)
{
  printf("  %s  %s\n", ok ? "ok  " : "FAIL", what);
  if (!ok) fails++;
}
static int read_vals(const char* p, uint32_t* v, int cap)
{
  int n = 0;
  while (*p && n < cap) {
    while (*p == ' ' || *p == '\t') p++;
    if (*p < '0' || *p > '9') break;
    v[n++] = (uint32_t)strtoul(p, (char**)&p, 10);
  }
  return n;
}
#define CLUB(i) ((uint32_t)(i) << 14 | 0x1000)
#define LPF 30
#define PN 490
static uint32_t lpf(int rank) { return CLUB(3000 + rank); }      /* the LPF 2027 annual table's rank */
static uint32_t pn(int rank) { return CLUB(4900 + rank); }       /* the Primera Nacional 2027's */
static void keep_table(uint16_t reg, uint32_t (*club)(int), int n)
{
  final_t* f = &g_final[g_nfinal++];
  f->reg = reg; f->n = (uint16_t)n; f->day = abs_day();
  for (int k = 0; k < n; k++) f->club[k] = club(k + 1);
}
static void cup_won(uint16_t reg, uint32_t club, int day)
{
  cupwin_t* w = &g_cupwin[g_ncupwin++];
  w->reg = reg; w->day = day; w->club = club;
}
static int lib_count(uint32_t c)                    /* how many times c is in the Libertadores' places */
{
  int n = 0;
  for (unsigned i = 0; i < g_ncont[0]; i++) n += g_cont[0][i] == c;
  return n;
}
static int lib_how(uint32_t c)                      /* the reg c's place came from, -1 when it has none */
{
  for (unsigned i = 0; i < g_ncont[0]; i++) if (g_cont[0][i] == c) return g_chow[0][i].reg;
  return -1;
}
static int lpf_places(void)                         /* the places of the Argentine sources (the only ones loaded) */
{
  return (int)g_ncont[0] + (int)g_ncont[1];
}
static int each_once(void)
{
  for (int k = 0; k < 2; k++)
    for (unsigned i = 0; i < g_ncont[k]; i++)
      for (int k2 = 0; k2 < 2; k2++)
        for (unsigned j = 0; j < g_ncont[k2]; j++)
          if ((k2 != k || j != i) && g_cont[k][i] == g_cont[k2][j]) return 0;
  return 1;
}
/* one season's end: the Copa's final on day 280, the tables kept on 27/12, cont_build on 1/1 */
static void season(uint32_t ap, uint32_t cp, uint32_t copa)
{
  memset(g_final, 0, sizeof g_final); g_nfinal = 0;
  memset(g_cupwin, 0, sizeof g_cupwin); g_ncupwin = 0;
  g_log_len = 0; g_log[0] = 0;
  g_today_test = 140; abs_day();                    /* the days go by: half a year forward at once is a save loaded
                                                       (abs_day, another timeline), so the season does not jump 0 -> 280 */
  g_today_test = 280; int fday = abs_day();
  cup_won(59, copa, fday);
  g_today_test = 360; int kday = abs_day();
  cup_won(637, ap, kday - 170);
  cup_won(638, cp, kday);
  keep_table(LPF, lpf, 30);
  keep_table(PN, pn, 36);
  g_year_now++; g_today_test = 0; abs_day();        /* New Year: the game's date a year on too (state_sync reads it) */
  cont_build();
}
int main(int argc, char** argv)
{
  if (argc < 2) { printf("test_p7relcopa.exe <fl26world.txt>\n"); return 2; }
  snprintf(g_path_test, sizeof g_path_test, "%s", "test_p7relcopa-no-state.bin");
  setvbuf(stdout, NULL, _IONBF, 0);
  FILE* f = fopen(argv[1], "rb");
  if (!f) { printf("no %s\n", argv[1]); return 2; }
  static char line[1 << 16]; static uint32_t v[1 << 14];
  static uint16_t acc[4 * 32]; int nacc = 0, npar = 0, copa_line = 0;
  while (fgets(line, sizeof line, f)) {
    if (!strncmp(line, "uefa ", 5)) {
      int n = read_vals(line + 5, v, 8);
      if (n < 4 || (v[2] != LIB && v[2] != LIBQ)) continue;
      if (v[0] != 637 && v[0] != 638 && v[0] != 59 && v[0] != LPF) continue;   /* the Argentine places only */
      if (nacc >= 32) continue;
      for (int i = 0; i < 4; i++) acc[4 * nacc + i] = (uint16_t)v[i];
      if (v[0] == 59) copa_line = v[1] == 0 && v[2] == LIB && v[3] == LPF;
      nacc++;
    } else if (!strncmp(line, "sline fl26_swiss_parnext ", 25)) {
      int n = read_vals(line + 25, v, 8);
      if (fl26_swiss_parnext(v, n) >= 0) npar++;
    }
  }
  fclose(f);
  printf("\nThe world: %d Argentine Libertadores place(s), %d parnext line(s), Paraguay's Primera reg %u\n", nacc, npar,
         (unsigned)g_par_p);
  if (nacc != 5 || !copa_line) { printf("FAIL: the world should have the five Argentine places, the Copa's `uefa 59 0 3 30`\n"); return 1; }
  if (fl26_swiss_access(acc, nacc) != nacc) { printf("FAIL: fl26_swiss_access took fewer places\n"); return 1; }
  g_day_ticked = 1;                                  /* not a new career: no first-season list */
  abs_day();

  printf("\nA. The Copa's champion went down (the annual table's 30th), as Patronato 2022\n");
  season(lpf(3), lpf(5), lpf(30));
  expect(lpf_places() == 5, "five Argentine places");
  expect(lib_count(lpf(30)) == 1 && lib_how(lpf(30)) == 59, "the relegated champion takes the Copa's place (reg 59)");
  expect(lib_how(lpf(3)) == 637 && lib_how(lpf(5)) == 638, "the Apertura's and the Clausura's champions");
  expect(lib_count(lpf(1)) == 1 && lib_count(lpf(2)) == 1, "the annual table's 1st and 2nd");
  expect(lib_count(lpf(4)) == 0 && lib_count(lpf(29)) == 0, "nobody else (the 4th, the 29th)");
  expect(each_once(), "every club once");
  expect(strstr(g_log, "no club") == 0, "no place without a club");

  printf("\nB. The Copa's champion is a Primera Nacional club\n");
  season(lpf(3), lpf(5), pn(7));
  expect(lpf_places() == 5, "five Argentine places");
  expect(lib_count(pn(7)) == 1 && lib_how(pn(7)) == 59, "the Primera Nacional club takes the Copa's place (reg 59)");
  expect(lib_count(lpf(1)) == 1 && lib_count(lpf(2)) == 1 && lib_count(lpf(4)) == 0, "the annual table's 1st and 2nd, not the 4th");
  expect(each_once(), "every club once");

  printf("\nC. The Copa's champion is also the Apertura's: the Copa's place goes down the annual table\n");
  season(lpf(3), lpf(5), lpf(3));
  expect(lpf_places() == 5, "five Argentine places");
  expect(lib_count(lpf(3)) == 1 && lib_how(lpf(3)) == 637, "the double champion once, by the Apertura");
  expect(lib_count(lpf(1)) == 1 && lib_count(lpf(2)) == 1 && lib_count(lpf(4)) == 1, "the annual table's 1st, 2nd and 4th");
  expect(lib_how(lpf(1)) == 59, "the Copa's place to the table's first without one (the 1st)");
  expect(each_once(), "every club once");

  if (fails) { printf("\n--- log ---\n%s\n%d check(s) FAILED\n", g_log, fails); return 1; }
  printf("\nall checks passed\n");
  return 0;
}
