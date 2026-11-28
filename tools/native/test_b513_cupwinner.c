/* B513 (FL Testovi 22./23.11.2026, GigaPack 1.0, Become a Legend with Curico Unido): of the 16
   first-round ties of Copa Chile (reg 68, 18./25.2.2026) only the user's club's tie had its winner
   (2192, 02240126, after extra time) left out of round 0x2f: home 0xffffffff there, while the 15
   others went through. fl26swiss's ko_heal_played now puts such a winner through; this checks the
   rule it applies (ko_missing_due, ko_missing_side) and the winner it works out (ko_winner's leg
   arithmetic, here by hand as ko_goals) on the slots and records read from the tester's save
   (dump FL_2027.exe.21936.dmp: round 0x2e at 0x7ff4e5cd1d18, round 0x2f after it, records 68364,
   68365, 68396).

     zig cc -O2 -fno-sanitize=undefined -w test_b513_cupwinner.c -o test_b513_cupwinner.exe

   (tools/test_b513_cupwinner.py builds and runs it.) Exit code 1 on any failure. */
#define FL26_RCAL_TEST
#define FL26_STATE_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int rcal_test_today(void) { return 56; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return -1; }
int state_test_date(void) { return 2026 * 365 + 56; }
uint32_t state_test_user(void) { return 0; }
const char* state_test_path(void) { return ""; }

static int fails = 0;
static void expect(int ok, const char* what, int v)
{
  printf("  %s  %s (%d)\n", ok ? "ok  " : "FAIL", what, v);
  if (!ok) fails++;
}

static void rec(unsigned char* m, uint32_t id, uint32_t flags, int y, int mo, int d, uint32_t home, uint32_t away,
                const unsigned char score[6])
{
  memset(m, 0, 0x254);
  *(uint32_t*)m = id;
  *(uint32_t*)(m + 4) = flags;
  *(uint16_t*)(m + 8) = (uint16_t)y; m[10] = (unsigned char)mo; m[11] = (unsigned char)d;
  *(uint32_t*)(m + 0x14) = home;
  *(uint32_t*)(m + 0x18) = away;
  memcpy(m + 0x1c, score, 6);
}
static int day(int y, int mo, int d)
{
  unsigned char m[0x254];
  static const unsigned char z[6] = {0};
  rec(m, 0, 0, y, mo, d, 0, 0, z);
  return ko_mdate(m);
}

#define TBD 0xffffffffu
#define NONE 0x07f7ffffu
#define C2192 0x02240126u   /* through: 1-0 at home, 0-1 away, 2-0 in extra time */
#define CURICO 0x47b70842u  /* the user's club */
#define UESP 0x45fe084fu    /* Union Espanola, through from tie 1 */

int main(void)
{
  static unsigned char m68364[0x254], m68365[0x254], m68396[0x254];
  static const unsigned char s1[6] = {1, 0, 0, 0, 0, 0}, s2[6] = {1, 0, 0, 0, 2, 0}, z[6] = {0};
  rec(m68364, 68364, 0x402e0044u, 2026, 2, 18, C2192, CURICO, s1);
  rec(m68365, 68365, 0x502e0044u, 2026, 2, 25, CURICO, C2192, s2);
  rec(m68396, 68396, 0x002f0044u, 2026, 4, 22, TBD, UESP, z);

  /* round 0x2e tie 0 (slot as in the save) */
  uint32_t sl[8] = { C2192, CURICO, 2828u | 2829u << 16, 0x002e0044u, 0x002f0044u, NONE, NONE, NONE };
  /* round 0x2f, the save's 8 slots (only 0 and 1 matter here) */
  uint32_t r2[8 * 8] = {
    TBD,         UESP,        2860u | 2861u << 16, 0x002f0044u, 0x00330044u, NONE, 0x002e0044u, 0x006e0044u,
    0x013a0128u, 0x02a4c129u, 2862u | 2863u << 16, 0x006f0044u, 0x00330044u, NONE, 0x00ae0044u, 0x00ee0044u,
    0x0228012au, 0x47b9484bu, 2864u | 2865u << 16, 0x00af0044u, 0x00730044u, NONE, 0x012e0044u, 0x016e0044u,
    0x02a5412cu, 0x05d7012du, 2866u | 2867u << 16, 0x00ef0044u, 0x00730044u, NONE, 0x01ae0044u, 0x01ee0044u,
    0x027c012eu, 0x02a2c12fu, 2868u | 2869u << 16, 0x012f0044u, 0x00b30044u, NONE, 0x022e0044u, 0x026e0044u,
    0x027b4130u, 0x47b9884cu, 2870u | 2871u << 16, 0x016f0044u, 0x00b30044u, NONE, 0x02ae0044u, 0x02ee0044u,
    0x47b84848u, 0x027c8133u, 2872u | 2873u << 16, 0x01af0044u, 0x00f30044u, NONE, 0x032e0044u, 0x036e0044u,
    0x0223c134u, 0x02284135u, 2874u | 2875u << 16, 0x01ef0044u, 0x00f30044u, NONE, 0x03ae0044u, 0x03ee0044u,
  };
  int leg2 = ko_mdate(m68365);

  printf("the winner from the legs\n");
  {
    /* ko_winner's sums: leg 1 as it stands, leg 2 the other way round */
    int gh = ko_goals(m68364, 0) + ko_goals(m68365, 1), ga = ko_goals(m68364, 1) + ko_goals(m68365, 0);
    expect(gh == 3 && ga == 1, "2192 3-1 on aggregate (extra time counted)", gh * 10 + ga);
  }

  printf("when\n");
  expect(leg2 == day(2026, 2, 25), "the last leg's day is 25.2.", leg2);
  expect(!ko_missing_due(leg2, leg2), "the day of the last leg: the game's own", leg2);
  expect(ko_missing_due(leg2 + 1, leg2), "the day after: looked at", leg2 + 1);
  expect(ko_missing_due(leg2 + 7, leg2), "a week after: still", leg2 + 7);
  expect(!ko_missing_due(leg2 + 8, leg2), "after that: no (old ties are not walked)", leg2 + 8);
  expect(!ko_missing_due(-1, leg2) && !ko_missing_due(leg2 + 1, -1), "no date: no", -1);

  printf("where\n");
  int now = leg2 + 1;
  expect(ko_missing_side(68, 0x2e, now, sl, r2, 8, 0, m68396) == 0, "the save: home of round 0x2f tie 0", 0);
  {
    uint32_t sl1[8] = { 0x027e4127u, UESP, 2830u | 2831u << 16, 0x006e0044u, 0x002f0044u, NONE, NONE, NONE };
    expect(ko_missing_side(68, 0x2e, now, sl1, r2, 8, 0, m68396) < 0, "tie 1: its side (away) is filled already", 0);
  }
  expect(ko_missing_side(68, 0x2e, now, sl, r2, 8, 1, m68396) < 0, "a tie that does not name it", 1);
  expect(ko_missing_side(68, 0x2e, now, sl, r2, 8, 8, m68396) < 0, "a tie past the round", 8);
  expect(ko_missing_side(69, 0x2e, now, sl, r2, 8, 0, m68396) < 0, "another regulation's record", 69);
  expect(ko_missing_side(68, 0x2e, now, sl, r2, 8, 0, 0) < 0, "no first leg", 0);
  expect(ko_missing_side(68, 0x2e, day(2026, 4, 23), sl, r2, 8, 0, m68396) < 0, "its first leg's day is gone", 0);
  expect(ko_missing_side(68, 0x2e, day(2026, 4, 22), sl, r2, 8, 0, m68396) == 0, "its first leg is today: still", 0);
  {
    static unsigned char p[0x254];
    memcpy(p, m68396, sizeof p);
    p[7] |= 0x40;
    expect(ko_missing_side(68, 0x2e, now, sl, r2, 8, 0, p) < 0, "its first leg played", 0);
    memcpy(p, m68396, sizeof p);
    *(uint32_t*)(p + 0x14) = 0x013a0128u;
    expect(ko_missing_side(68, 0x2e, now, sl, r2, 8, 0, p) < 0, "a club in its first leg already", 0);
  }
  {
    uint32_t c[8 * 8];
    memcpy(c, r2, sizeof c);
    c[0] = C2192;
    expect(ko_missing_side(68, 0x2e, now, sl, c, 8, 0, m68396) < 0, "the game put it through: left alone", 0);
    /* a round drawn afresh after all are played (the Champions League): every place still empty */
    for (int k = 0; k < 8; k++) c[8 * k] = c[8 * k + 1] = TBD;
    expect(ko_missing_side(68, 0x2e, now, sl, c, 8, 0, m68396) < 0, "no sibling through yet: the draw's, left alone", 0);
    c[8 * 3 + 1] = 0x05d7012du;
    expect(ko_missing_side(68, 0x2e, now, sl, c, 8, 0, m68396) == 0, "one sibling through: put through", 0);
    c[8 * 3 + 1] = 0x0040003fu | 0x3fffffu;
    expect(ko_missing_side(68, 0x2e, now, sl, c, 8, 0, m68396) < 0, "a \"winner of\" placeholder is no sibling", 0);
    /* a sibling of another round (a club let through to round 2) does not count */
    memcpy(c, r2, sizeof c);
    for (int k = 0; k < 8; k++) c[8 * k] = c[8 * k + 1] = TBD;
    c[8 * 1 + 0] = 0x013a0128u; c[8 * 1 + 6] = NONE;
    expect(ko_missing_side(68, 0x2e, now, sl, c, 8, 0, m68396) < 0, "a club with no source of this round: not a sibling", 0);
    /* a round with no sources at all (drawn) */
    memcpy(c, r2, sizeof c);
    c[6] = c[7] = NONE;
    expect(ko_missing_side(68, 0x2e, now, sl, c, 8, 0, m68396) < 0, "a tie naming no source", 0);
  }

  printf(fails ? "%d check(s) FAILED\n" : "all checks passed\n", fails);
  return fails ? 1 : 0;
}
