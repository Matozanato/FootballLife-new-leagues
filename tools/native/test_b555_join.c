/* B555/B546 (04.12.2026): register_all's B318 loop holds a calendar cup back when the save already
   has this year's edition of it -- table_year_count, the part that touches no game memory.

     zig cc -O2 -fno-sanitize=undefined test_b555_join.c -o test_b555_join.exe && test_b555_join.exe

   (tools/test_b555_join.py builds and runs it.) Exit code 1 on any failure. The cases, from
   dingodrum's save (reg 538, Copa Paraguay): the New Year build's edition is dated this year, last
   year's final is not, free slots (0xffff) and other competitions are not counted. */
#define FL26_JOIN_TEST
#include "fl26join.c"
#include <stdio.h>

static int fails = 0;
static void expect(int ok, const char* what)
{
  printf("  %s  %s\n", ok ? "ok  " : "FAIL", what);
  if (!ok) fails++;
}

#define CAP 12
static unsigned char tbl[CAP][MATCH_STRIDE];
static void put(int i, uint16_t slot, uint16_t reg, uint16_t year)
{
  memset(tbl[i], 0, MATCH_STRIDE);
  *(uint16_t*)tbl[i] = slot;
  *(uint16_t*)(tbl[i] + 4) = reg;
  *(uint16_t*)(tbl[i] + 8) = year;
}

int main(void)
{
  printf("B555: a calendar cup with this year's edition in the save\n");
  for (int i = 0; i < CAP; i++) put(i, 0xffff, 0, 0);
  put(0, 1, 538, 2027); put(1, 2, 538, 2027); put(2, 3, 538, 2027);   /* the New Year build's rounds */
  put(3, 4, 538, 2026);                                               /* last year's final */
  put(4, 0xffff, 538, 2027);                                          /* a free slot, old bytes */
  put(5, 6, 539, 2027);                                               /* another cup */
  put(6, 7, 283, 2026);                                               /* a cup with last year's only */
  const unsigned char* t = &tbl[0][0];
  expect(table_year_count(t, CAP, 538, 2027) == 3, "538: the three matches of this year, not last year's, not the free slot");
  expect(table_year_count(t, CAP, 538, 2026) == 1, "538 last year: its final alone");
  expect(table_year_count(t, CAP, 539, 2027) == 1, "539: its own match only");
  expect(table_year_count(t, CAP, 283, 2027) == 0, "283: last year's edition only -- not in this year, it goes in");
  expect(table_year_count(t, CAP, 777, 2027) == 0, "a cup with no match at all: 0");
  expect(table_year_count(t, 0, 538, 2027) == 0, "an empty table: 0");
  printf(fails ? "FAILED: %d\n" : "all passed\n", fails);
  return fails ? 1 : 0;
}
