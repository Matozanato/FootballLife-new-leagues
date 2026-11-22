/* Europe's Best Player (evgeniy_73aj28 Qatar, #general 22.11.2026 Egypt's Wadi Degla): our leagues
   outside Europe stay coded UEFA in Competition.bin for the season end, so the award-day collector
   took them as Europe. fl26swiss answers its one confederation lookup (0x141541650 at 0x140fd32fb)
   by the clubs' countries. Here: the pure rules -- which confederation a competition gets from its
   clubs (aw_pick) and the file -> runtime codes (aw_runtime).

     zig cc -O2 -fno-sanitize=undefined -w test_aw_native.c -o test_aw_native.exe && test_aw_native.exe

   (tools/test_aw_native.py builds and runs it.) Exit code 1 on any failure. */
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
static int pick(unsigned uefa, unsigned afc, unsigned conmebol, unsigned caf, unsigned concacaf, unsigned ofc)
{
  unsigned c[8] = {0, 0, uefa, afc, conmebol, caf, concacaf, ofc};
  return aw_pick(c);
}

int main(void)
{
  printf("aw_pick: which confederation a competition coded UEFA gets from its clubs\n");
  expect(pick(0, 0, 0, 18, 0, 0) == 5, "Egyptian Premier League (18 Egyptian clubs) -> CAF", pick(0, 0, 0, 18, 0, 0));
  expect(pick(0, 12, 0, 0, 0, 0) == 3, "Qatar Stars League -> AFC", pick(0, 12, 0, 0, 0, 0));
  expect(pick(0, 0, 0, 0, 18, 0) == 6, "Liga MX -> CONCACAF", pick(0, 0, 0, 0, 18, 0));
  expect(pick(0, 0, 0, 0, 0, 8) == 7, "Ligue 1 Tahiti -> OFC", pick(0, 0, 0, 0, 0, 8));
  expect(pick(16, 0, 0, 0, 0, 0) == 0, "Czech First League stays Europe", pick(16, 0, 0, 0, 0, 0));
  expect(pick(36, 0, 0, 0, 0, 0) == 0, "Champions League stays Europe", pick(36, 0, 0, 0, 0, 0));
  expect(pick(1, 0, 0, 1, 0, 0) == 0, "half of UEFA's clubs: stays", pick(1, 0, 0, 1, 0, 0));
  expect(pick(1, 0, 0, 2, 0, 0) == 5, "most clubs African: CAF", pick(1, 0, 0, 2, 0, 0));
  expect(pick(0, 0, 0, 0, 0, 0) == 0, "no club known: stays", pick(0, 0, 0, 0, 0, 0));
  expect(pick(0, 2, 0, 2, 0, 0) == 3, "a tie: the lowest code", pick(0, 2, 0, 2, 0, 0));
  printf("aw_runtime: file code -> the code the award classes compare (1 UEFA, 2 AFC, 5 CONMEBOL)\n");
  expect(aw_runtime(2) == 1, "UEFA 2 -> 1", aw_runtime(2));
  expect(aw_runtime(3) == 2, "AFC 3 -> 2 (the Asian award)", aw_runtime(3));
  expect(aw_runtime(4) == 5, "CONMEBOL 4 -> 5 (the South American award)", aw_runtime(4));
  int other = aw_runtime(5) != 1 && aw_runtime(6) != 1 && aw_runtime(7) != 1
           && aw_runtime(5) != 2 && aw_runtime(6) != 2 && aw_runtime(7) != 2
           && aw_runtime(5) != 5 && aw_runtime(6) != 5 && aw_runtime(7) != 5;
  expect(other, "CAF, CONCACAF, OFC are in none of the three awards", 0);
  expect(aw_runtime(9) == -1, "an unknown code: left to the game", aw_runtime(9));
  if (fails) { printf("%d check(s) failed\n", fails); return 1; }
  printf("all checks passed\n");
  return 0;
}
