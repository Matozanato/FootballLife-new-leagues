/* B530 (25.11.2026, foxsen_n): what the door does with a competition the builder asks about at
   creation -- fl26join's door_rule, the part that touches no game memory.

     zig cc -O2 -fno-sanitize=undefined test_door_rule.c -o test_door_rule.exe && test_door_rule.exe

   (tools/test_door_rule.py builds and runs it.) Exit code 1 on any failure. */
#define FL26_JOIN_TEST
#include "fl26join.c"
#include <stdio.h>

static int fails = 0;
static void expect(int ok, const char* what)
{
  printf("  %s  %s\n", ok ? "ok  " : "FAIL", what);
  if (!ok) fails++;
}

int main(void)
{
  /*            ours at_builder calyr euro solo */
  printf("Master League, calendar-year world (the builder lists the game's leagues):\n");
  expect(door_rule(1, 1, 0, 0, 0) == DOOR_LATER, "ours, August-May: refused, enters via register_all (as before)");
  expect(door_rule(1, 1, 1, 0, 0) == DOOR_CALYR, "ours, January-December: refused, joins on day 41 (as before)");
  expect(door_rule(0, 1, 0, 0, 0) == DOOR_GAME, "the game's own league: the game's answer");
  printf("Master League, August world (England D1 on the list):\n");
  expect(door_rule(1, 1, 0, 1, 0) == DOOR_GAME, "ours, August-May: let in at creation (as before)");
  expect(door_rule(1, 1, 1, 1, 0) == DOOR_CALYR, "ours, January-December: still day 41 (as before)");
  printf("League / Cup mode (empty include list, no register_all after it):\n");
  expect(door_rule(1, 1, 0, 0, 1) == DOOR_GAME, "ours, August-May (Austrian Bundesliga 232): the game's answer");
  expect(door_rule(1, 1, 1, 0, 1) == DOOR_GAME, "ours, January-December: the game's answer, no day 41 to wait for");
  printf("not from the builder:\n");
  expect(door_rule(1, 0, 0, 0, 0) == DOOR_GAME, "ours, any other caller: the game's answer");
  if (fails) { printf("%d check(s) FAILED\n", fails); return 1; }
  printf("all checks passed\n");
  return 0;
}
