/* test_caldiag (lab 03/12/2026): fl26swiss's DIAG cal (-DFL26_DIAG_CAL) on a mock game: the Apertura's play-offs (the
   world file's tcup line of reg 332), a user's club with a play-off match and a cup match as the control, and the cases
   the diagnostic is there to tell apart, one game day each:
     day 125  all where the Calendario looks: in the day list of its day, in the user's schedule, both checks pass
     day 126  the match in no day list
     day 127  the match in the list of another day than its record's date
     day 128  not in the user's schedule, and the club check says no (the team bytes are then logged)
     day 129  the match played: nothing about it
     day 130  only another club's match in the round: nothing
     day 160  no round of ours under way: nothing
   plus the one "on" line. Log lines only: nothing in the mock game may change (the block is compared byte for byte).

     zig cc -O2 -fno-sanitize=undefined -w -DFL26_DIAG_CAL test_caldiag.c -o test_caldiag.exe -lkernel32
     test_caldiag.exe <fl26world.txt>

   Exit code 1 on any failure. */
#define FL26_RCAL_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
/* 08/12/2026 (the CONMEBOL world, nissin's #178 + the lab's Argentina): the ids of the world file under test, by name from the
   environment (FL_IDS="key=id key=id ..."), else the 1.0 world's */
static int fl_id(const char* key, int dflt)
{
  const char* p = getenv("FL_IDS"); size_t n = strlen(key);
  while (p && *p) {
    while (*p == ' ' || *p == ',') p++;
    if (!strncmp(p, key, n) && p[n] == '=') return atoi(p + n + 1);
    while (*p && *p != ' ' && *p != ',') p++;
  }
  return dflt;
}

static int g_day = 0;
int rcal_test_today(void) { return g_day; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }
static int g_club_ok = 1;
int rcal_test_cdcheck(int which, uint32_t id) { (void)id; return which == 0 ? g_club_ok : which == 1 ? 1 : 0xff; }

#define IMG_SIZE 0x3800000u
#define BLK_SIZE 0x800000u
#define CALO     0x100000u
#define DAYSZ    0x4144u
#define TODAYO   (CALO + 365u * DAYSZ)
#define USERO    0x7f0000u
static unsigned char *IMG, *BLK;
static unsigned char OWNER[0x100];
#define NREC 8
static unsigned char REC[NREC][0x254], BLANK[0x254];
static unsigned char RND[0x300];
static void* f_owner(void) { return OWNER; }
static unsigned char* f_mrec(void* blk, uint64_t id)
{
  (void)blk;
  for (int i = 0; i < NREC; i++) if (*(uint32_t*)REC[i] == (uint32_t)id && (uint32_t)id != 0xffffffffu) return REC[i];
  return BLANK;
}
static uint16_t g_rnd_reg; static uint32_t g_rnd_kind;
static unsigned char* f_fixfind(const uint16_t* reg, const uint32_t* kind)
{
  return *reg == g_rnd_reg && *kind == g_rnd_kind ? RND : 0;
}
static void stub(uint32_t rva, void* fn) { unsigned char* p = IMG + rva; p[0] = 0xFF; p[1] = 0x25; *(uint32_t*)(p + 2) = 0; *(uint64_t*)(p + 6) = (uint64_t)(uintptr_t)fn; }
static void site(uint32_t rva, const char* op, int n, uint32_t v) { memcpy(IMG + rva, op, (size_t)n); *(uint32_t*)(IMG + rva + n) = v; }

static void rec(int i, uint32_t id, uint16_t reg, uint8_t kind, int played, int y, int mo, int d, uint32_t h, uint32_t a)
{
  unsigned char* m = REC[i];
  memset(m, 0, 0x254);
  *(uint32_t*)m = id; *(uint16_t*)(m + 4) = reg; m[6] = kind; m[7] = (uint8_t)(played ? 0x60 : 0x20);
  *(uint16_t*)(m + 8) = (uint16_t)y; m[10] = (uint8_t)mo; m[11] = (uint8_t)d;
  *(uint32_t*)(m + 0x14) = h; *(uint32_t*)(m + 0x18) = a;
}
static unsigned char* day_at(int d) { return BLK + CALO + (size_t)d * DAYSZ; }
static void list_clear(void)
{
  for (int d = 0; d < 365; d++) {
    unsigned char* day = day_at(d);
    for (int i = 0; i < 0x102c; i++) ((uint32_t*)day)[i] = 0xffff;
    *(uint16_t*)(day + 0x40b0) = 0;
  }
}
static void list_add(int d, uint32_t id)
{
  unsigned char* day = day_at(d);
  uint16_t* c = (uint16_t*)(day + 0x40b0);
  ((uint32_t*)day)[*c] = id; (*c)++;
}
static void sched_clear(void) { for (int d = 0; d < 365; d++) { unsigned char* e = BLK + TODAYO + 0x14 + (size_t)d * 16; memset(e, 0, 16); *(uint16_t*)e = 0xffff; } }
static void sched_add(int d, uint32_t id, uint16_t reg, uint8_t kind, uint32_t team)
{
  unsigned char* e = BLK + TODAYO + 0x14 + (size_t)d * 16;
  *(uint16_t*)e = (uint16_t)id; *(uint16_t*)(e + 2) = reg; *(uint32_t*)(e + 4) = kind; *(uint32_t*)(e + 8) = 2; *(uint32_t*)(e + 12) = team;
}

static int fails = 0;
#define FAIL(...) do { printf("FAIL: " __VA_ARGS__); printf("\n"); fails++; } while (0)
static char LOG[1 << 16];
static void run_day(int d)
{
  g_day = d;
  *(uint16_t*)(BLK + TODAYO) = (uint16_t)d;
  g_log_len = 0;
  static unsigned char before[BLK_SIZE];
  memcpy(before, BLK, BLK_SIZE);
  unsigned char rb[NREC][0x254]; memcpy(rb, REC, sizeof REC);
  unsigned char nb[sizeof RND]; memcpy(nb, RND, sizeof RND);
  cal_diag();
  if (memcmp(before, BLK, BLK_SIZE) || memcmp(rb, REC, sizeof REC) || memcmp(nb, RND, sizeof RND)) FAIL("day %d: the game's data changed", d);
  int n = g_log_len < (int)sizeof LOG - 1 ? g_log_len : (int)sizeof LOG - 1;
  memcpy(LOG, g_log, (size_t)n); LOG[n] = 0;
  printf("---- day %d\n%s", d, LOG);
}
static int has(const char* s) { return strstr(LOG, s) != 0; }
static int count(const char* s) { int k = 0; for (const char* p = LOG; (p = strstr(p, s)); p++) k++; return k; }

int main(int argc, char** argv)
{
  if (argc < 2) { printf("usage: test_caldiag <fl26world.txt>\n"); return 2; }
  /* the Apertura's play-offs as the world file has them */
  FILE* f = fopen(argv[1], "r");
  if (!f) { printf("no %s\n", argv[1]); return 2; }
  static char line[65536]; static uint32_t v[4096]; int nv = 0;
  const int POA = fl_id("poa", 332); char head[48]; int hl = snprintf(head, sizeof head, "sline fl26_swiss_tcup %d ", POA);
  while (fgets(line, sizeof line, f)) {
    if (strncmp(line, head, (size_t)hl)) continue;
    char* p = line + 22;
    while (*p && nv < 4096) { char* e; unsigned long x = strtoul(p, &e, 10); if (e == p) break; v[nv++] = (uint32_t)x; p = e; }
    break;
  }
  fclose(f);
  if (!nv) { printf("no tcup line for %d in %s\n", POA, argv[1]); return 2; }
  IMG = (unsigned char*)VirtualAlloc(0, IMG_SIZE, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  BLK = (unsigned char*)VirtualAlloc(0, BLK_SIZE, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
  g_base = (uint64_t)(uintptr_t)IMG;
  *(unsigned char**)(OWNER + 0x48) = BLK;
  stub(0x14b6a60, (void*)f_owner);
  stub(0x14bb280, (void*)f_mrec);      /* MREC_RVA */
  stub(0x14bc560, (void*)f_mrec);      /* MATCH_RVA */
  stub(0x1579ee0, (void*)f_fixfind);   /* FIXFIND_RVA */
  site(0x0aed7b0, "\x44\x0f\xb7\x89", 4, TODAYO);
  site(0x0aed7b8, "\x48\x81\xc1", 3, CALO);
  site(0x0ac8fe3, "\x48\x8d\x8e", 3, USERO);
  memcpy(IMG + 0x1350347, "\x44\x89\x24\x83", 4);                    /* the day lists hold dwords */
  memset(BLANK, 0xff, 4);
  fl26_swiss_tcup(v, nv);
  g_log_len = 0;
  const tcup_t* c = tc_of((uint16_t)POA);
  if (!c) { printf("tcup %d not read\n", POA); return 1; }
  printf("tcup %d: fill %u, %d rounds, round 1 on day %u kind %#x\n", POA, (unsigned)c->fill, c->nr, (unsigned)c->day[0][0], (unsigned)c->kind[0][0]);
  int d1 = c->day[0][0];
  int mo = 1; while (mo < 12 && MONTH0[mo] <= d1) mo++;
  int dd = d1 - MONTH0[mo - 1] + 1;

  const uint32_t USER = 0x0022c09e, RIVAL = 0x01e080a6, A = 0x0586c0a2, B = 0x013700b5;
  *(uint32_t*)(BLK + USERO) = USER;
  *(uint16_t*)(BLK + TODAYO + 8) = 2027;
  *(uint32_t*)(BLK + TODAYO + 0x10) = USER;           /* the schedule's owner */
  /* round 1: two ties, the user's (70001) and another (70002); a cup match of the user's (70100) 10 days after */
  const uint32_t PO = 70001, OTHER = 70002, CUP = 70100;
  rec(0, PO, (uint16_t)POA, c->kind[0][0], 0, 2027, mo, dd, USER, RIVAL);
  rec(1, OTHER, (uint16_t)POA, c->kind[0][0], 0, 2027, mo, dd, A, B);
  int cd = d1 + 10, cmo = 1; while (cmo < 12 && MONTH0[cmo] <= cd) cmo++;
  rec(2, CUP, 5129, 3, 0, 2027, cmo, cd - MONTH0[cmo - 1] + 1, RIVAL, USER);
  g_rnd_reg = (uint16_t)POA; g_rnd_kind = c->kind[0][0];
  memset(RND, 0, sizeof RND);
  uint32_t* s0 = (uint32_t*)(RND + 4); s0[0] = USER; s0[1] = RIVAL; ((uint16_t*)(s0 + 2))[0] = (uint16_t)PO; ((uint16_t*)(s0 + 2))[1] = 0xffff;
  uint32_t* s1 = (uint32_t*)(RND + 4 + 32); s1[0] = A; s1[1] = B; ((uint16_t*)(s1 + 2))[0] = (uint16_t)OTHER; ((uint16_t*)(s1 + 2))[1] = 0xffff;
  *(uint32_t*)(RND + 0x204) = 2;
  list_clear(); sched_clear();
  list_add(d1, OTHER); list_add(d1, PO); list_add(cd, CUP);
  sched_add(d1, PO, (uint16_t)POA, c->kind[0][0], USER); sched_add(cd, CUP, 5129, 3, USER);
  char want[400];

  int t = c->fill + 1;                                   /* the draw made, the match to come */
  run_day(t);
  if (!has("DIAG cal -- on: the Calendario's checks found/found, the team lookup found")) FAIL("day %d: no \"on\" line", t);
  snprintf(want, sizeof want, "play-off match %u, reg %d", PO, POA);
  if (!has(want)) FAIL("day %d: the user's play-off match not logged", t);
  snprintf(want, sizeof want, "(day %d), in the day lists of day(s) %d\nfl26swiss: DIAG cal -- day %d: play-off match %u: "
           "the Calendario's checks: club 1, date 1; the user's schedule (owner the user): day(s) %d\n", d1, d1, t, PO, d1);
  if (!has(want)) FAIL("day %d: the play-off line is not \"%s\"", t, want);
  snprintf(want, sizeof want, "control match %u, reg 5129", CUP);
  if (!has(want)) FAIL("day %d: no control line", t);
  snprintf(want, sizeof want, "match %u", OTHER);
  if (has(want)) FAIL("day %d: another club's match logged", t);
  run_day(t);
  if (g_log_len) FAIL("day %d again: logged twice in one day", t);

  t++;                                                   /* in no day list */
  list_clear(); list_add(d1, OTHER); list_add(cd, CUP);
  run_day(t);
  if (!has("in the day lists of day(s) none")) FAIL("day %d: the missing day list not told", t);

  t++;                                                   /* in another day's list than its date's */
  list_add(d1 + 1, PO);
  run_day(t);
  snprintf(want, sizeof want, "(day %d), in the day lists of day(s) %d\n", d1, d1 + 1);
  if (!has(want)) FAIL("day %d: the wrong day not told (\"%s\")", t, want);

  t++;                                                   /* not in the user's schedule, the club check says no */
  sched_clear(); sched_add(cd, CUP, 5129, 3, USER); g_club_ok = 0;
  run_day(t);
  if (!has("club 0, date 1 (team bytes +0x41d: 255, 255); the user's schedule (owner the user): day(s) none")) FAIL("day %d: schedule/club not told", t);
  g_club_ok = 1;

  t++;                                                   /* played */
  REC[0][7] |= 0x40;
  run_day(t);
  if (count("play-off match")) FAIL("day %d: a played match logged", t);
  if (has("control")) FAIL("day %d: a control with no play-off match", t);
  REC[0][7] &= (uint8_t)~0x40;

  t++;                                                   /* only another club's tie */
  s0[0] = A; s0[1] = B; *(uint32_t*)(REC[0] + 0x14) = A; *(uint32_t*)(REC[0] + 0x18) = B;
  run_day(t);
  if (count("play-off match")) FAIL("day %d: another club's match logged", t);
  *(uint32_t*)(REC[0] + 0x14) = USER; *(uint32_t*)(REC[0] + 0x18) = RIVAL; s0[0] = USER; s0[1] = RIVAL;

  t = c->day[c->nr - 1][0] + 15;                         /* after the final: no round under way */
  run_day(t);
  if (g_log_len) FAIL("day %d: logged with no round under way", t);

  printf(fails ? "%d FAILURE(S)\n" : "all checks passed\n", fails);
  return fails ? 1 : 0;
}
