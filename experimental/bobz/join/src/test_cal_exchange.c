#define FL26_JOIN_TEST
#include "fl26join.c"
#include <stdio.h>
#include <assert.h>

static int brazil_lower_finished;

static int brazil_state_table(uint16_t reg, uint16_t year, unsigned games, uint32_t* clubs)
{
  if (year != 2027) return 0;
  static const uint32_t upper[] = {1,2,3,4,5,6,7,8};
  static const uint32_t lower[] = {9,10,11,12,13,14,15,16};
  static const uint32_t qualifying[] = {2,4,1,3,5,6,7,8};
  static const uint32_t lower_final[] = {10,11,13,12,9,14,15,16};
  const uint32_t* source = 0;
  if (reg == 1007 && (!games || games == 7)) source = upper;
  if (reg == 811 && !games) source = lower;
  if (reg == 812 && games == 5 && brazil_lower_finished) source = lower_final;
  if (reg == 813 && games == 6) source = qualifying;
  if (!source) return 0;
  memcpy(clubs, source, sizeof upper);
  return 8;
}

static void check_brazil_state_feed(void)
{
  uint32_t route[2 + 2 * BRD_STATES] = {29, 163, 1007, 4};
  for (int i = 1; i < BRD_STATES; i++) {
    route[2 + 2 * i] = 700 + i;
    route[3 + 2 * i] = i < 9 ? 3 : 2;
  }
  assert(fl26_join_br_career(route, sizeof route / sizeof *route) == BRD_STATES);
  const uint32_t spec[] = {2027, 1007, 811, 1007, 7, 812, 5, 813, 6, 10, 1, 3, 8, 1, 2, 3};
  assert(fl26_join_br_state_rule(spec, sizeof spec / sizeof *spec) == 1);
  assert(br_state_feed_rule(&br_state_rules[0], brazil_state_table) == 1);
  assert(!br_state_moves[0].year);
  assert(br_fed_order[0].year == 2027 && br_fed_order[0].ids[0] == 2);
  brazil_lower_finished = 1;
  assert(br_state_feed_rule(&br_state_rules[0], brazil_state_table) == 3);
  const uint32_t new_upper[] = {1,2,3,4,5,6,7,10,11,13};
  const uint32_t new_lower[] = {9,12,14,15,16,8};
  assert(br_state_moves[0].after_count[0] == 10 && br_state_moves[0].after_count[1] == 6);
  assert(!memcmp(br_state_moves[0].after[0], new_upper, sizeof new_upper));
  assert(!memcmp(br_state_moves[0].after[1], new_lower, sizeof new_lower));
  /* The host fills each four-team list before opening its gate.
     Test the Join half only. Closed gates require a native club list. */
  const uint32_t late[] = {901, 1, 140000, 902, 1, 140001};
  assert(fl26_join_rlate(late, 6) == 2);
  assert(g_rlate_cl[0][0] == ((uint32_t)140000 << 14));
  assert(g_rlate_cl[1][0] == ((uint32_t)140001 << 14));
  assert(!fl26_join_late_open(903));
  for (int i = 0; i < 2; ++i) {
    assert(fl26_join_late_open(901 + i) == 1);
    assert(g_rlate_open[i] == 1);
    assert(rlate_door(901 + i) == 0);
    assert(g_rlate_open[i] == 0);
  }
  assert(!memcmp(br_state_moves[0].after[0], new_upper, sizeof new_upper));
  assert(!memcmp(br_state_moves[0].after[1], new_lower, sizeof new_lower));
  assert(fl26_join_rlate(NULL, 0) == 0);
  puts("Join: two late entries consumed once, promotion lists unchanged.");
  assert(br_state_feed_rule(&br_state_rules[0], brazil_state_table) == 3);
  puts("Brasil: classificação estadual e acessos da divisão inferior publicados pelo leitor.");
}

static int forro_finished;

static int pernambuco_table(uint16_t reg, uint16_t year, unsigned games, uint32_t* clubs)
{
  if (year != 2028) return 0;
  const uint32_t frevo[] = {21,22,23,24,25,26,27,28,29,30};
  const uint32_t forro[] = {29,31,32,33};
  if (reg == 995 && (games == 191 || games == 0)) {
    memcpy(clubs, frevo, sizeof frevo);
    return 10;
  }
  if (reg == 795 && games == 192 && forro_finished) {
    memcpy(clubs, forro, sizeof forro);
    return 4;
  }
  return 0;
}

static void check_pernambuco_rollover(void)
{
  const uint32_t regs[] = {995, 795};
  assert(fl26_join_br_frevo(regs, 2) == 1);
  assert(!br_frevo_feed(2028, pernambuco_table));
  assert(!br_state_moves[1].year);
  forro_finished = 1;
  assert(br_frevo_feed(2028, pernambuco_table));
  assert(br_state_moves[1].year == 2028 && br_state_moves[1].after_count[0] == 10);
  const uint32_t field[] = {21,22,23,24,25,26,27,29,31,32};
  assert(!memcmp(br_state_moves[1].after[0], field, sizeof field));
  assert(!br_frevo_feed(2027, pernambuco_table));
  puts("Pernambuco: três vagas do Forró aplicadas ao Frevo seguinte.");
}

static void check_three_division_rollover(void)
{
  const uint32_t route[] = {2027,811,814,811,7,814,4,0,0,8,2,2,7,8,1,2};
  assert(fl26_join_br_state_rule(route, sizeof route / sizeof *route) == 1);
  uint32_t result[] = {2027,811,814,8,5,2,2,8,9,10,11,12,13,14,15,16,17,18,19,20,21,15,16,20,21};
  assert(fl26_join_br_state_result(result, sizeof result / sizeof *result) == 1);
  const br_state_move_t* above = &br_state_moves[0];
  const br_state_move_t* below = &br_state_moves[2];
  br_state_field_t field = {0};
  assert(br_state_merge(above, below, &field));
  const uint32_t expected[] = {9,12,14,8,20,21};
  assert(field.reg == 811 && field.count == 6);
  assert(!memcmp(field.ids, expected, sizeof expected));
  br_state_move_t broken = *below;
  broken.after[0][4] = 15;
  assert(!br_state_merge(above, &broken, &field));
  assert(!memcmp(field.ids, expected, sizeof expected));
  puts("Brasil: os dois movimentos da segunda divisão foram combinados em um só campo.");
}

static int fails = 0;
static void expect(int ok, const char* what)
{
  printf("  %s  %s\n", ok ? "ok  " : "FAIL", what);
  if (!ok) fails++;
}

#define CLUB(league, rank) ((uint32_t)((league) * 100 + (rank)) << 14)
static const uint16_t LG[4] = { 11, 49, 60, 61 };
static const int NCLUBS[4] = { 12, 10, 12, 18 }, XCH[3] = { 2, 2, 3 };
static uint32_t g_tab[4][CAL_MAXCLUBS], g_lst[4][CAL_MAXCLUBS];
static uint8_t g_pld[4][CAL_MAXCLUBS];
static int g_n[4];
static uint32_t g_blocked = 0, g_blocked2 = 0;
static int test_eligible(uint32_t h) { return h != g_blocked && h != g_blocked2; }

static void setup(void)
{
  for (int l = 0; l < 4; l++) {
    g_n[l] = NCLUBS[l];
    for (int r = 0; r < NCLUBS[l]; r++) {
      g_tab[l][r] = CLUB(LG[l], r + 1);
      g_lst[l][r] = CLUB(LG[l], r + 1);
      g_pld[l][r] = (uint8_t)(l == 0 || l == 1 ? 33 : 34);
    }
    for (int r = 0; r < NCLUBS[l] / 2; r++) {
      uint32_t t = g_lst[l][r]; g_lst[l][r] = g_lst[l][NCLUBS[l] - 1 - r]; g_lst[l][NCLUBS[l] - 1 - r] = t;
    }
  }
}

static int pair(int l)
{
  uint32_t down[CAL_MAXCLUBS], up[CAL_MAXCLUBS];
  return cal_swap(g_tab[l], g_pld[l], NCLUBS[l], g_lst[l], &g_n[l],
                  g_tab[l + 1], g_pld[l + 1], NCLUBS[l + 1], g_lst[l + 1], &g_n[l + 1],
                  XCH[l], test_eligible, down, up);
}

static int in(int l, uint32_t c) { for (int i = 0; i < g_n[l]; i++) if (g_lst[l][i] == c) return 1; return 0; }
static int once_each(void)
{
  int total = 0;
  for (int l = 0; l < 4; l++) {
    total += g_n[l];
    for (int i = 0; i < g_n[l]; i++)
      for (int m = 0; m < 4; m++)
        for (int j = 0; j < g_n[m]; j++)
          if ((m != l || j != i) && g_lst[m][j] == g_lst[l][i]) return 0;
  }
  return total == 12 + 10 + 12 + 18;
}

int main(void)
{
  assert(calendar_closing_year(-1) == -1);
  assert(calendar_closing_year(2026 * 365 + 183) == 2026);
  assert(calendar_closing_year(2026 * 365 + 364) == 2027);
  assert(calendar_closing_year(2027 * 365) == 2027);
  setvbuf(stdout, NULL, _IONBF, 0);

  printf("\nFour tiers, every season played\n");
  setup();
  expect(pair(0) == 2, "11<->49: two each way");
  expect(pair(1) == 2, "49<->60: two each way");
  expect(pair(2) == 3, "60<->61: three each way");
  expect(in(0, CLUB(49, 1)) && in(0, CLUB(49, 2)) && !in(0, CLUB(11, 11)) && !in(0, CLUB(11, 12)), "49's top two in 11, 11's last two gone");
  expect(in(1, CLUB(11, 11)) && in(1, CLUB(11, 12)), "11's last two in 49");
  expect(!in(1, CLUB(49, 9)) && !in(1, CLUB(49, 10)) && in(2, CLUB(49, 9)) && in(2, CLUB(49, 10)), "49's last two in 60");
  expect(in(1, CLUB(60, 1)) && in(1, CLUB(60, 2)) && !in(2, CLUB(60, 1)), "60's top two in 49");
  expect(in(2, CLUB(61, 1)) && in(2, CLUB(61, 2)) && in(2, CLUB(61, 3)) && !in(2, CLUB(61, 4)), "61's top three in 60");
  expect(in(3, CLUB(60, 10)) && in(3, CLUB(60, 11)) && in(3, CLUB(60, 12)) && !in(3, CLUB(60, 9)), "60's last three in 61");
  expect(in(1, CLUB(49, 3)) && in(1, CLUB(49, 8)), "49's middle stays");
  expect(g_n[0] == 12 && g_n[1] == 10 && g_n[2] == 12 && g_n[3] == 18, "every league keeps its size");
  expect(once_each(), "every club in one league");

  printf("\n49's second may not go up\n");
  setup(); g_blocked = CLUB(49, 2);
  expect(pair(0) == 2, "11<->49: two each way");
  expect(in(0, CLUB(49, 1)) && in(0, CLUB(49, 3)) && !in(0, CLUB(49, 2)), "the first and the third go up, the second stays");
  expect(once_each(), "every club in one league");
  g_blocked = 0;

  printf("\nToo few that may go up\n");
  setup();
  { uint32_t down[4], up[4]; int na = 2, nb = 2; uint32_t ta[2] = { 1u << 14, 2u << 14 }, la[2] = { 1u << 14, 2u << 14 };
    uint32_t tb[2] = { 3u << 14, 4u << 14 }, lb[2] = { 3u << 14, 4u << 14 }; uint8_t p[2] = { 2, 2 };
    g_blocked = 3u << 14;
    expect(cal_swap(ta, p, 2, la, &na, tb, p, 2, lb, &nb, 1, test_eligible, down, up) == 1, "one of two eligible: one moves");
    g_blocked = 0; }
  { uint32_t down[4], up[4]; int na = 3, nb = 3; uint32_t ta[3] = { 1u << 14, 2u << 14, 5u << 14 }, la[3] = { 1u << 14, 2u << 14, 5u << 14 };
    uint32_t tb[3] = { 3u << 14, 4u << 14, 6u << 14 }, lb[3] = { 3u << 14, 4u << 14, 6u << 14 }; uint8_t p[3] = { 4, 4, 4 };
    g_blocked = 3u << 14; g_blocked2 = 6u << 14;
    expect(cal_swap(ta, p, 3, la, &na, tb, p, 3, lb, &nb, 2, test_eligible, down, up) == 0, "two to go up, one eligible: nobody moves");
    expect(la[0] == (1u << 14) && la[1] == (2u << 14) && la[2] == (5u << 14) && lb[0] == (3u << 14), "both lists as they were");
    g_blocked = g_blocked2 = 0; }
  setup(); g_blocked = CLUB(49, 1);
  { uint32_t down[4], up[4];
    int r = cal_swap(g_tab[0], g_pld[0], 12, g_lst[0], &g_n[0], g_tab[1], g_pld[1], 1, g_lst[1], &g_n[1], 1, test_eligible, down, up);
    expect(r == -1 || r == 0, "a lower league of one row moves nobody"); }
  g_blocked = 0;

  printf("\nA season not played in full\n");
  setup(); g_pld[3][2] = 32; g_pld[3][15] = 32; g_pld[3][5] = 33;
  pair(0); pair(1);
  expect(pair(2) == 3, "60<->61: three clubs of 61 a match or two short (postponed), still three each way");
  setup(); g_pld[1][4] = 16;
  expect(pair(0) == -1, "11<->49: a club of 49 at half the season, nobody moves");
  expect(in(0, CLUB(11, 12)) && in(1, CLUB(49, 1)), "both lists as they were");
  setup(); g_pld[0][0] = 0;
  expect(pair(0) == -1, "a club with no match: nobody moves");

  printf("\nA list that no longer matches its table\n");
  setup(); g_lst[1][0] = CLUB(99, 1); g_lst[1][1] = CLUB(99, 2);
  for (int i = 0; i < g_n[1]; i++) if (g_lst[1][i] == CLUB(49, 1)) g_lst[1][i] = CLUB(99, 3);
  expect(pair(0) == -2, "49's champion not in 49's list: nobody moves");
  expect(in(0, CLUB(11, 12)), "11's list as it was");

  check_brazil_state_feed();
  check_pernambuco_rollover();
  check_three_division_rollover();
  if (fails) { printf("\n%d check(s) FAILED\n", fails); return 1; }
  printf("\nall checks passed\n");
  return 0;
}

// Offline test build has no active career clock or live competition table.
int g_sc128_test_ad;
static int cal_real(uint16_t id) { (void)id; return 0; }
