/* B546/B555 (04.12.2026): orphans_day, today's list: every match with a side still to be decided
   (both, or one: they cannot be played) taken off the day; nothing else on the list touched.
   Without the game:

     zig cc -O2 -fno-sanitize=undefined test_b555_orphans.c -o test_b555_orphans.exe && test_b555_orphans.exe

   (tools/test_b555_orphans.py builds and runs it.) Exit code 1 on any failure. The cases, from the
   R0L probe of dingodrum's save (reg 538, Copa Paraguay, its quarter-finals on 4 July):
     - 4 matches with clubs and 4 with none of reg 538 round 51, a league match with clubs between:
       the 4 empty ones go, the order of the rest is kept, the count drops by 4;
     - k050r, dingodrum's 4 July still standing: a match with one side known (reg 670 round 51,
       TBD v 72003) and a round with no match drawn (reg 283) go too;
     - matches with both clubs, and an id the record lookup does not give back (no record): kept;
     - a day of one match with a side to be decided: it goes. */
#define FL26_RCAL_TEST
#define FL26_STATE_TEST
#include "fl26swiss.c"
#include <stdio.h>

int rcal_test_today(void) { return 184; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return -1; }
int state_test_date(void) { return 2027 * 365 + 184; }
uint32_t state_test_user(void) { return 0x45ed8006u; }
const char* state_test_path(void) { return "fl26swiss-test-b555-none.bin"; }

static int fails = 0;
static void expect(int ok, const char* what)
{
  printf("  %s  %s\n", ok ? "ok  " : "FAIL", what);
  if (!ok) fails++;
}

#define NREC 64
static unsigned char recs[NREC][0x254];
static uint16_t ids_of[NREC];
static int nrec;
#define TBD 0xffffffffu
static void add(uint16_t id, uint16_t reg, uint8_t stage, uint32_t h, uint32_t a)
{
  unsigned char* m = recs[nrec];
  memset(m, 0, 0x254);
  *(uint16_t*)m = id;
  *(uint16_t*)(m + MREC_REG) = reg;
  m[MREC_STAGE] = stage;
  *(uint32_t*)(m + MREC_HOME) = h;
  *(uint32_t*)(m + MREC_AWAY) = a;
  ids_of[nrec++] = id;
}
static unsigned char* lookup(void* ctx, uint32_t id)
{
  (void)ctx;
  for (int i = 0; i < nrec; i++) if (ids_of[i] == id) return recs[i];
  return 0;
}

#define CAP 40
static uint16_t day[CAP];
static uint16_t cnt;
static void list(const uint16_t* v, int n)
{
  for (int i = 0; i < CAP; i++) day[i] = 0xffff;
  for (int i = 0; i < n; i++) day[i] = v[i];
  cnt = (uint16_t)n;
}
static int same(const uint16_t* v, int n)
{
  for (int i = 0; i < CAP; i++) if (day[i] != (i < n ? v[i] : 0xffff)) return 0;
  return cnt == n;
}
static int run(void)
{
  char ex[160];
  return orphans_day((unsigned char*)day, CAP, &cnt, lookup, 0, ex, sizeof ex);
}

int main(void)
{
  uint32_t c = 73392u << 14;
  printf("B555: a cup registered twice\n");
  nrec = 0;
  add(1, 538, 51, c, c + 1); add(2, 538, 51, c + 2, c + 3); add(3, 538, 51, c + 4, c + 5); add(4, 538, 51, c + 6, c + 7);
  add(129279 & 0xffff, 538, 51, TBD, TBD); add(129280 & 0xffff, 538, 51, TBD, TBD);
  add(129281 & 0xffff, 538, 51, TBD, TBD); add(129282 & 0xffff, 538, 51, TBD, TBD);
  add(900, 12, 30, c + 8, c + 9);
  {
    uint16_t v[] = { 1, 129279 & 0xffff, 2, 900, 129280 & 0xffff, 3, 129281 & 0xffff, 4, 129282 & 0xffff };
    uint16_t after[] = { 1, 2, 900, 3, 4 };
    list(v, 9);
    int r = run();
    expect(r == 4, "the four empty matches of reg 538 round 51 are taken off");
    expect(same(after, 5), "the rest keep their order, the count is 5, the slots after them empty");
    expect(run() == 0, "a second pass finds nothing");
  }
  printf("k050r: one side known, a round not drawn\n");
  nrec = 0;
  add(10, 283, 51, TBD, TBD); add(11, 283, 51, TBD, TBD);           /* a round with no match drawn */
  add(12, 670, 51, c, c + 1);                                       /* a match with its clubs */
  add(13, 539, 52, c + 2, c + 3);                                   /* another competition with clubs */
  add(14, 670, 51, TBD, c + 4);                                     /* one side known (TBD v 72003) */
  add(15, 670, 51, c + 6, TBD);                                     /* the other side known */
  {
    uint16_t v[] = { 10, 12, 11, 13, 14, 777, 15 };                 /* 777: no record */
    uint16_t after[] = { 12, 13, 777 };
    list(v, 7);
    expect(run() == 4, "both empty matches and both half-known ones are taken off");
    expect(same(after, 3), "the matches with clubs and the id with no record stay, in order");
    expect(run() == 0, "a second pass finds nothing");
  }
  printf("kept\n");
  {
    uint16_t v[] = { 12, 13, 777 };
    list(v, 3);
    expect(run() == 0 && same(v, 3), "a day with every match's clubs known is left alone");
  }
  {
    uint16_t v[] = { 10 };
    list(v, 1);
    expect(run() == 1 && cnt == 0 && day[0] == 0xffff, "a day of one match with no clubs: it goes");
  }
  printf(fails ? "FAILED: %d\n" : "all passed\n", fails);
  return fails ? 1 : 0;
}
