/* knock_timeline (lab 02/12/2026): a second career of one game session must not inherit the knockouts' "made this
   year" memory of the first (the Argentina test: Aldosivi's Copa Argentina of 2026 kept Boca's from ever starting),
   and a New Year must not clear it.

     zig cc -O2 -fno-sanitize=undefined -w test_knock_tl.c -o test_knock_tl.exe && test_knock_tl.exe

   Exit code 1 on any failure. */
#define FL26_RCAL_TEST
#include "fl26swiss.c"
#include <stdio.h>

static int g_today_test = 0;
int rcal_test_today(void) { return g_today_test; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }

static int fails = 0;
static void check(int ok, const char* what) { printf("%s: %s\n", ok ? "ok" : "FAIL", what); fails += !ok; }
static void walk(int from, int to) { for (int d = from; d <= to; d++) { g_today_test = d; knock_timeline(); } }
static void mark(void)
{
  g_ntc = 1; g_tc[0].reg = 59; g_tc[0].made[0] = 2026; g_tc[0].made[3] = 2026; g_tc[0].madeok[0] = 1;
  g_tc[0].reg_year = 2026; g_tc[0].champ_year = 2026;
  g_nmp = 1; g_mp[0].made = 2026;
  g_rc.made[0] = 2026; g_ic.made[1] = 2026; g_ic.champ_year = 2026;
}
static int marked(void)
{
  return g_tc[0].made[0] == 2026 && g_tc[0].made[3] == 2026 && g_tc[0].reg_year == 2026 && g_tc[0].champ_year == 2026
      && g_mp[0].made == 2026 && g_rc.made[0] == 2026 && g_ic.made[1] == 2026 && g_ic.champ_year == 2026;
}
static int cleared(void)
{
  return g_tc[0].made[0] < 0 && g_tc[0].made[3] < 0 && g_tc[0].reg_year < 0 && g_tc[0].champ_year < 0
      && g_mp[0].made < 0 && g_rc.made[0] < 0 && g_ic.made[1] < 0 && g_ic.champ_year < 0;
}

int main(void)
{
  walk(0, 4); mark();
  walk(5, 206);
  check(marked(), "the first career's days: this year's memory kept");
  walk(0, 0);
  check(cleared(), "a second career built on day 0 of the same session (the day went back from 206): cleared");
  walk(1, 120); mark();
  walk(121, 364);
  walk(0, 3);
  check(marked(), "a New Year (364 -> 0): kept");
  walk(4, 250);
  walk(100, 100);
  check(cleared(), "an older save loaded (250 -> 100): cleared");
  return fails ? 1 : 0;
}
