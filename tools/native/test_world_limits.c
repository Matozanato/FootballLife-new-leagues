/* The lists fl26swiss.c takes from the world file hold the whole FL27 world (15/12/2026: 3,851
   leagues, 639 cup draws, some 1,700 leagues in group sets), past the 512 each stopped at. Run
   without the game: tools/test_world_limits.py builds it. */
#define FL26_RCAL_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>

int rcal_test_today(void) { return 216; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }

static int fails = 0;
static void expect(int ok, const char* what)
{
  printf("  %s  %s\n", ok ? "ok  " : "FAIL", what);
  if (!ok) fails++;
}

int main(void)
{
  static uint16_t v[65536];
  for (int i = 0; i < 3851; i++) { v[2 * i] = (uint16_t)(1000 + i); v[2 * i + 1] = i % 4 ? 2 : 1; }
  expect(fl26_swiss_tiers(v, 3851) == 2888 && g_lowreg[2887] == 4850, "every league below a top division");

  for (int i = 0; i < 4000; i++) { v[3 * i] = (uint16_t)(i < 2000 ? 33000 + i : 33000 + i - 2000); v[3 * i + 1] = i < 2000 ? 2 : 0; v[3 * i + 2] = i < 2000 ? 0 : 3; }
  expect(fl26_swiss_gzone(v, 4000) == 2000, "2,000 leagues of the group sets, each named twice, taken once");
  expect(zone_group(34999, 1, 18, 0, 0) == ZONE_UP && zone_group(34999, 2, 18, 0, 0) == -1
         && zone_group(34999, 15, 18, 0, 0) == ZONE_DOWN, "the last one has its places up and down");
  expect(zone_group(34999, 0, 18, 1, 0) == -1 && zone_group(35000, 0, 18, 0, 0) == -1,
         "a side the game links is left to it, a league of no set has none");
  expect(fl26_swiss_gzone(v, 1) == 1 && zone_group(34999, 0, 18, 0, 0) == -1, "a new list forgets the old one");

  int q = 0;
  for (int i = 0; i < 700; i++) { v[q++] = (uint16_t)(5000 + i); v[q++] = 1; v[q++] = 1; v[q++] = (uint16_t)(9000 + i); }
  expect(fl26_swiss_cupdraw(v, 700) == 700 && cupdraw_has(5699, 9699) && !cupdraw_has(5699, 9698), "700 cup draws, the last one too");

  memset(v, 0, sizeof v);
  for (int i = 0; i < 1300; i++) { v[50 * i] = (uint16_t)(1000 + i); v[50 * i + 1] = 1; v[50 * i + 2] = 40; }
  expect(fl26_swiss_cupdays(v, 1300) == 1300 && cupd_of(2299), "1,300 leagues with their country's cup days");
  for (int i = 0; i < 900; i++) { v[2 * i] = (uint16_t)(1000 + i); v[2 * i + 1] = 200; }
  expect(fl26_swiss_july(v, 900) == 900, "900 July starts");

  static clubset_t set; static uint32_t list[20000];
  srand(7);
  for (int i = 0; i < 20000; i++) {
    list[i] = (uint32_t)(rand() * 32768u + rand()) % 120000u << 14 | (uint32_t)rand() % 16384u;
    if (i % 4000 == 0) list[i] &= 0x3fff;               /* a value with no id: by its row */
    clubset_add(&set, list[i]);
  }
  int same = 1, hit = 0;
  for (uint32_t k = 1; k < 120000; k += 7) {
    uint32_t c = k << 14 | (k * 31 & 0x3fff);
    int a = has_club(list, 20000, c);
    hit += a;
    if (a != clubset_has(&set, c)) same = 0;
  }
  expect(same && hit > 100, "the set of lower-division clubs answers as the walk through the list did");

  printf(fails ? "\n%d check(s) FAILED\n" : "\nall checks passed\n", fails);
  return fails ? 1 : 0;
}
