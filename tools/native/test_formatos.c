/* test_formatos (25/12/2026, the user: "que la promoción nunca la juegue un club que ya descendió"; "el color de la promoción
   en la tabla de la PN"; "que la Recopa se juegue también en la primera temporada"): the real fl26swiss.c over the world
   file's own lines, the game's tables made up here.

     zig cc -O2 -fno-sanitize=undefined -w test_formatos.c -o test_formatos.exe && test_formatos.exe <fl26world.txt> [tables]

   Promotions: every cup with a rival by filiation. Random tables: the place named is the 3rd from the bottom of its zone, its rival
   the one of its filiation's, the second one when both are of the same. The strip of the table: that row is the promotion's; the
   last places stay a descent's, whatever the filiation.
   Recopa: the cup of three ties with a given first season: its first round's clubs that season, the later ones' from its
   results; the season after, three different clubs from the winners kept.
   Exit code 1 on any failure. */
#define FL26_RCAL_TEST
#define FL26_STATE_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>
static int g_day = 300, g_yr = 2026;
int rcal_test_today(void) { return g_day; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }
int state_test_date(void) { return g_yr * 365 + g_day; }
uint32_t state_test_user(void) { return 0; }
const char* state_test_path(void) { return "test_formatos.bin"; }
static int fails = 0;
#define FAIL(...) do { fails++; if (fails <= 25) { printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)
static uint64_t g_rs = 88172645463325252ull;
static uint32_t rnd(uint32_t n) { g_rs ^= g_rs << 13; g_rs ^= g_rs >> 7; g_rs ^= g_rs << 17; return (uint32_t)(g_rs % n); }
static int read_vals(const char* p, uint32_t* v, int cap)
{
  int n = 0;
  for (char* e; n < cap; p = e) { unsigned long x = strtoul(p, &e, 10); if (e == p) break; v[n++] = (uint32_t)x; }
  return n;
}
/* the game: the owner, the records and the tables of up to 8 leagues */
static unsigned char OWN[0x100], *BLKT, REC[8][0x400], TAB[8][0x400]; static uint16_t RID[8]; static int nr = 0;
static int rix(uint16_t id) { for (int i = 0; i < nr; i++) if (RID[i] == id) return i; return -1; }
static void* f_owner(void) { return OWN; }
static unsigned char* f_rec(void* b, uint64_t id) { (void)b; int i = rix((uint16_t)id); return i < 0 ? 0 : REC[i]; }
static unsigned char* f_table(uint64_t id) { int i = rix((uint16_t)id); return i < 0 ? 0 : TAB[i]; }
static void stub(uint32_t rva, void* fn) { unsigned char* p = (unsigned char*)g_base + rva; p[0] = 0xFF; p[1] = 0x25; *(uint32_t*)(p + 2) = 0; *(uint64_t*)(p + 6) = (uint64_t)(uintptr_t)fn; }
static void league(uint16_t id, int n, uint32_t first)   /* n clubs in a random order, points falling, ties often */
{
  int i = rix(id); if (i < 0) { i = nr++; RID[i] = id; }
  uint32_t c[48]; for (int k = 0; k < n; k++) c[k] = first + (uint32_t)k;
  for (int k = n - 1; k > 0; k--) { int j = (int)rnd((uint32_t)k + 1); uint32_t t = c[k]; c[k] = c[j]; c[j] = t; }
  memset(REC[i], 0, sizeof REC[i]); memset(TAB[i], 0, sizeof TAB[i]);
  *(uint16_t*)REC[i] = id; *(uint16_t*)(REC[i] + 0x2fc) = (uint16_t)g_yr;
  for (int k = 0; k < 48; k++) ((uint32_t*)(REC[i] + 0x170))[k] = k < n ? c[k] << 14 : 0xffffffffu;
  *(uint32_t*)(REC[i] + 0x308) = (uint32_t)n << 16; *(uint32_t*)(REC[i] + 0x30c) = (uint32_t)n;
  int pts = 70;
  for (int k = 0; k < n; k++) {
    unsigned char* r = TAB[i] + k * 20;
    *(uint32_t*)r = c[k] << 14; r[8] = (unsigned char)pts; r[0x0f] = 36; pts -= (int)rnd(4);
    uint64_t gf = 20 + rnd(30), ga = 20 + rnd(30), v = (gf & 63) << 24 | (gf >> 6) << 30 | (ga & 63) << 36 | (ga >> 6) << 42;
    for (int b = 0; b < 6; b++) r[9 + b] = (unsigned char)(v >> (8 * b));
  }
  *(uint32_t*)(TAB[i] + 0x3c0) = (uint32_t)n;
}
static void keep_winner(uint16_t reg, uint32_t c) { cupwin_t* w = &g_cupwin[g_ncupwin++]; w->reg = reg; w->day = abs_day() - 200; w->club = c; }

static LONG WINAPI crash(EXCEPTION_POINTERS* e)
{
  uintptr_t ip = (uintptr_t)e->ContextRecord->Rip, sp = *(uintptr_t*)e->ContextRecord->Rsp;
  printf("FAIL: crash at %llx (the game's +0x%llx), called from %llx\n", (unsigned long long)(ip - (uintptr_t)GetModuleHandleA(0)), (unsigned long long)(ip - g_base), (unsigned long long)(sp - (uintptr_t)GetModuleHandleA(0)));
  fflush(stdout); ExitProcess(3);
}
int main(int argc, char** argv)
{
  SetUnhandledExceptionFilter(crash);
  if (argc < 2) { printf("test_formatos.exe <fl26world.txt> [tables]\n"); return 2; }
  int rounds = argc > 2 ? atoi(argv[2]) : 3000;
  g_base = (uintptr_t)VirtualAlloc(0, 0x3600000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  BLKT = (unsigned char*)VirtualAlloc(0, 0x8000000, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
  *(void**)(OWN + 0x48) = BLKT; *(uint16_t*)(BLKT + TODAY_OFF + 8) = (uint16_t)g_yr;
  stub(OWNER_RVA, f_owner); stub(GETREC_RVA, f_rec); stub(FINDREC_RVA, f_rec); stub(TABLE_RVA, f_table);
  FILE* f = fopen(argv[1], "rb");
  if (!f) { printf("no %s\n", argv[1]); return 2; }
  static char line[1 << 16]; static uint32_t v[1 << 14];
  while (fgets(line, sizeof line, f)) {
    if (!strncmp(line, "sline fl26_swiss_tcup ", 22)) fl26_swiss_tcup(v, read_vals(line + 22, v, 1 << 14));
    else if (!strncmp(line, "sline fl26_swiss_tcupy ", 23)) fl26_swiss_tcupy(v, read_vals(line + 23, v, 1 << 14));
    else if (!strncmp(line, "sline fl26_swiss_zpaint ", 24)) fl26_swiss_zpaint(v, read_vals(line + 24, v, 1 << 14));
    else if (!strncmp(line, "sline fl26_swiss_filiation ", 27)) fl26_swiss_filiation(v, read_vals(line + 27, v, 1 << 14));
  }
  fclose(f);
  /* ---- the promotions ---- */
  int promos = 0, seen[4] = { 0 };
  for (int t = 0; t < rounds; t++) {
    g_day = 347;
    uint32_t P[2] = { 0, 0 }; int dir[2] = { 0, 0 }, nz = 0; promos = 0;
    for (int q = 0; q < g_ntc; q++) {
      tcup_t* c = &g_tc[q]; if ((c->t[0].b & 0xf0001000u) != 0x60001000u) continue;
      int seat = c->t[0].b & 1; uint32_t want[4];
      if (!promos++) for (nz = 0; nz < 2; nz++) {                        /* the two zones, 16 to 20 clubs, a random share of them direct */
        uint16_t lg = (uint16_t)(c->gs[0][nz] >> 8); int n = 16 + (int)rnd(5);
        league(lg, n, 500000u + 100u * (uint32_t)nz);
        int i = rix(lg);
        for (int k = 0; k < n; k++) if (rnd(2)) {
          uint32_t d = g_fil[nz * 30 + k] & ~0x3fffu, was = *(uint32_t*)(TAB[i] + k * 20);
          *(uint32_t*)(TAB[i] + k * 20) = d;
          for (int z = 0; z < n; z++) if (((uint32_t*)(REC[i] + 0x170))[z] == was) ((uint32_t*)(REC[i] + 0x170))[z] = d;
        }
        P[nz] = *(uint32_t*)(TAB[i] + (n - 3) * 20); dir[nz] = fil_direct(P[nz]);
        for (int k = 0; k < n; k++) {
          int fam = 0, z = zone_of_f(lg, (unsigned)k, &fam), exp = k >= n - 2 ? ZONE_DOWN : k == n - 3 ? ZONE_PROMO : k == 0 ? ZONE_UP : k < 8 ? ZONE_PO : -1;
          if (z != exp) FAIL("table %d, league %u row %d of %d: zone %d, %d wanted", t, (unsigned)lg, k + 1, n, z, exp);
        }
      }
      if (c->gn[0] != 6) { FAIL("cup %u: %d source(s) in its group", (unsigned)c->reg, c->gn[0]); continue; }
      uint32_t was[4]; for (int j = 0; j < 4; j++) { was[j] = c->gs[0][2 + j]; want[j] = 200001u + (uint32_t)j; c->gs[0][2 + j] = 0x50000000u | want[j]; }   /* the four rivals: known clubs */
      uint32_t a = tc_source(c, c->t[0].a, g_yr, 0, 0), b = tc_source(c, c->t[0].b, g_yr, 0, 0), w = want[(dir[seat] ? 0 : 2) + (seat && dir[0] == dir[1])];
      for (int j = 0; j < 4; j++) c->gs[0][2 + j] = was[j];
      if (!same_club(a, P[seat])) FAIL("table %d, cup %u: %08x plays it, the 3rd from the bottom is %08x", t, (unsigned)c->reg, a, P[seat]);
      if (b >> 14 != w) FAIL("table %d, cup %u: rival %u, %u wanted (filiations %d %d)", t, (unsigned)c->reg, b >> 14, w, dir[0], dir[1]);
      if ((was[0] | was[2]) >> 28 != 3 || was[1] >> 28 != 15 || was[3] >> 28 != 15) FAIL("cup %u: the rivals' sources %08x %08x %08x %08x", (unsigned)c->reg, was[0], was[1], was[2], was[3]);
    }
    if (promos != 2) { FAIL("%d promotion(s) with a rival by filiation, 2 wanted", promos); break; }
    seen[dir[0] * 2 + dir[1]]++;
  }
  printf("promotions: %d tables, each zone's 3rd from the bottom; both indirect %d, one of each %d, both direct %d\n", rounds, seen[0], seen[1] + seen[2], seen[3]);
  /* ---- a table whose last round is still to play (the Federal A's 2nd phase of the save of 25/12/2026, day 284) ---- */
  {
    unsigned char* e = (unsigned char*)g_base; uint32_t base = 0x4000000, cap = 400;
    memcpy(e + MATCH_BASE_SITE, "\x48\x8d\x88", 3); memcpy(e + MATCH_BASE_SITE + 3, &base, 4); memcpy(e + MATCH_CAP_SITE, "\x81\xff", 2); memcpy(e + MATCH_CAP_SITE + 2, &cap, 4);
    int cups = 0;
    for (int q = 0; q < g_ntc; q++) {
      const tcup_t* c = &g_tc[q]; uint16_t lg = 0;
      for (int t = 0; t < c->nt && !lg; t++) if (!c->t[t].round && (c->t[t].a & 0xf0000000u) == TC_SRC_TAB) lg = (uint16_t)(c->t[t].a >> 8);
      if (!lg) continue;
      cups++; nr = 0; league(lg, 9, 600000u);
      for (int left = 0; left <= 60; left += left < 12 ? 1 : 24) for (int last = 0; last < 2; last++) {
        for (uint32_t i = 0; i < cap; i++) {
          unsigned char* m = BLKT + base + (size_t)i * MATCH_STRIDE; memset(m, 0, 16);
          *(uint16_t*)m = i < 80 ? (uint16_t)i : 0xffff; *(uint16_t*)(m + 4) = i < 72 ? lg : (uint16_t)(lg + 5000); *(uint16_t*)(m + 8) = (uint16_t)(g_yr - last);
          m[7] = i < 72 && (int)i >= left ? 0x40 : 0;
        }
        uint16_t w = 0; for (int t = 0; t < c->nt && !w; t++) if (!c->t[t].round) w = tc_waits_table(c, c->t[t].a, g_yr);
        int exp = !last && left >= 1 && left <= 9;
        if ((w == lg) != exp) FAIL("cup %u, league %u: %d match(es) left%s: waits %d, %d wanted", (unsigned)c->reg, (unsigned)lg, left, last ? " of last year" : "", w == lg, exp);
      }
    }
    if (!cups) FAIL("no cup from a table"); printf("last round to play: %d cup(s) that take places from a table wait for it, none for a season half way\n", cups);
  }
  /* ---- the Recopa ---- */
  const tcup_t* rc = 0;
  for (int q = 0; q < g_ntc; q++) if ((g_tc[q].flags & TC_F_TRI) && g_tc[q].y1 && g_tc[q].nt == 3) rc = &g_tc[q];
  if (!rc) FAIL("no three-club cup with a given first season");
  else {
    g_yr = rc->y1; g_day = rc->day[0][0] - 1;
    uint32_t A = tc_source(rc, rc->a1[0], g_yr, 0, 0), B = tc_source(rc, rc->b1[0], g_yr, 0, 0), C = tc_source(rc, rc->a1[1], g_yr, 0, 0);
    if (rc->from > rc->y1) FAIL("the cup starts in %u, after its given season %u", rc->from, rc->y1);
    if (rc->n1 != 3 || !A || !B || !C || same_club(A, B) || same_club(A, C) || same_club(B, C)) FAIL("the first season's clubs: %08x %08x %08x", A, B, C);
    if (rc->a1[2] != rc->a1[1] || (rc->b1[1] & 0xf00000ffu) != TC_SRC_LOSE || (rc->b1[2] & 0xf00000ffu) != TC_SRC_WIN) FAIL("the second and third ties are not the free club v the loser and the winner");
    printf("three-club cup %u: %u v %u, then %u v the loser and v the winner, days %u %u %u of %u\n", (unsigned)rc->reg, A >> 14, B >> 14, C >> 14,
           rc->day[0][0], rc->day[1][0], rc->day[2][0], rc->y1);
    /* the season after: the winners kept in the first one */
    for (int same = 0; same < 4; same++) {
      g_yr = rc->y1 + 1; g_day = rc->day[0][0] - 1; state_sync(); g_ncupwin = 0;
      uint32_t w[6] = { 900001, 900002, 900003, 900004, 900005, 900006 };
      if (same & 1) w[1] = w[0]; if (same & 2) w[3] = w[0];
      for (int j = 0; j < 6; j++) { uint32_t s = rc->gs[0][j]; keep_winner((uint16_t)((s & 1 ? 0xD000u : 0) | ((s >> 8) & 0xffff)), w[j] << 14); }
      uint32_t a = tc_source(rc, rc->t[0].a, g_yr, 0, 0), b = tc_source(rc, rc->t[0].b, g_yr, 0, 0), c = tc_source(rc, rc->t[1].a, g_yr, 0, 0);
      if (!a || !b || !c || same_club(a, b) || same_club(a, c) || same_club(b, c)) FAIL("the season after (case %d): %u %u %u", same, a >> 14, b >> 14, c >> 14);
    }
  }
  printf(fails ? "%d FAILURE(S)\n" : "all checks passed\n", fails);
  return fails ? 1 : 0;
}
