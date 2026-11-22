/* micarodvzla22 21.11. (FL27, GigaPack 1.0, MS 0.4.0): the Champions League's goal ranking starts
   again from nothing after the league phase. In FL27 the UCL and UEL league phase and knockout are
   the game's; the knockout of 24 (eight seeded clubs and the play-off round's sixteen) never passed
   the 16-club test of B114's lb_keep, so only the Conference League kept the league phase's scorers.
   Here: the pure rules -- which cups are FL27's own (lb_native), the knockout's club count
   (lb_count_ok) and its window (lb_ko_window) -- for FL27 and for FL26/our cups as before.

     zig cc -O2 -fno-sanitize=undefined -w test_lb_native.c -o test_lb_native.exe && test_lb_native.exe

   (tools/test_lb_native.py builds and runs it.) Exit code 1 on any failure. */
#define FL26_RCAL_TEST
#define FL26_STATE_TEST
#include "fl26swiss.c"
#include <stdio.h>

int rcal_test_today(void) { return 40; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return -1; }
int state_test_date(void) { return 2027 * 365 + 40; }
uint32_t state_test_user(void) { return 0; }
const char* state_test_path(void) { return ""; }

static int fails = 0;
static void expect(int ok, const char* what, int v)
{
  if (!ok) { printf("  FAIL  %s (%d)\n", what, v); fails++; }
  else printf("  ok    %s\n", what);
}

int main(void)
{
  expect(lb_native(1, 0), "FL27: the Champions League is the game's", 0);
  expect(lb_native(1, 1), "FL27: the Europa League is the game's", 1);
  expect(!lb_native(1, 2), "FL27: the Conference League is ours", 2);
  for (int i = 0; i < 3; i++) expect(!lb_native(0, i), "FL26: every cup is ours", i);
  expect(cup_index(&CUPS[0]) == 0 && cup_index(&CUPS[2]) == 2, "cup_index", 0);
  expect(CUPS[0].league == 3 && CUPS[0].ko == 4 && CUPS[1].league == 5 && CUPS[1].ko == 6,
         "the cups' league phase and knockout: 3/4 and 5/6", 0);

  expect(lb_count_ok(1, 24), "FL27 knockout of 24 counts", 24);
  expect(lb_count_ok(1, 16), "FL27 knockout of 16 counts", 16);
  expect(!lb_count_ok(1, 0), "FL27 empty knockout (August to January): no", 0);
  expect(!lb_count_ok(1, 36), "FL27: a league phase's 36 is no knockout", 36);
  expect(lb_count_ok(0, 16), "ours: 16 as before", 16);
  expect(!lb_count_ok(0, 24), "ours: 24 still not", 24);

  expect(lb_ko_window(1, 30, 48), "FL27: day 30 (the play-off round is in the knockout)", 30);
  expect(lb_ko_window(1, 180, 48), "FL27: day 180", 180);
  expect(!lb_ko_window(1, 181, 48), "FL27: day 181 (the season close)", 181);
  expect(!lb_ko_window(1, 340, 48), "FL27: December", 340);
  expect(!lb_ko_window(0, 40, 48), "ours: day 40, before the first leg, as before", 40);
  expect(lb_ko_window(0, 48, 48), "ours: the first leg", 48);

  printf(fails ? "%d check(s) FAILED\n" : "all checks passed\n", fails);
  return fails ? 1 : 0;
}
