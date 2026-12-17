/* test_izdraw (prueba 7, 10/12/2026, the user: "el interzonal: 2026 con los cruces reales, desde 2027 clásicos reales fijos y
   el resto sorteado ... la Primera C con el mismo sistema"): the interzonal draw (sline fl26_swiss_izdraw), through the real
   fl26swiss.c over the world file's own lines (the tcups of the Primera Nacional's and the Primera C's interzonal and
   their izdraw lines), with the zones' clubs given by the test (FL26_RCAL_TEST: g_izd_zone_hook) and the career's seed
   (FL26_TEST_CSEED).

     zig cc -O2 -fno-sanitize=undefined -w test_izdraw.c -o test_izdraw.exe
     test_izdraw.exe <fl26world.txt> <zones.txt> [careers] [seasons]

   zones.txt: "rid tid tid ..." a zone (herramientas\zonas_mundo.py writes the 2026 zones from the plan). Every career
   starts from the 2026 zones; each later season some clubs leave and others come (the clasicos' clubs among them, so a
   clasico is now there and now not, in one zone or in two), some change zone, and now and then the zones are of unequal
   size. Every season, of every drawn cup, the tie sources of every round are asked as the game asks them. Checks:
     - 2026: the world's own ties (the real pairs), also asked after 2027;
     - every club of the two zones in one tie of every round (the larger zone's left-over clubs in none), with a club of
       the other zone; the k first-leg rounds give each club k different rivals; round k + j is round j the other way
       round (the same pairs, home and away swapped);
     - the clasicos, worked out here apart (by priority: both clubs in the league, one in each zone, neither with a
       clasico yet), each a pair of round 1;
     - the same draw when asked again with the zones' lists in another order (a save loaded), another with another
       career's seed; over the careers, a club's rivals and who is at home vary.
   Exit code 1 on any failure. */
#define FL26_RCAL_TEST
#define FL26_TEST_CSEED
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>

int rcal_test_today(void) { return 100; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }

static int fails = 0;
#define FAIL(...) do { fails++; if (fails <= 25) { printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)

#define NZ 8
static uint16_t ZR[NZ]; static uint32_t Z[NZ][IZD_N]; static int ZN[NZ], nz = 0;
static uint32_t Z0[NZ][IZD_N]; static int Z0N[NZ];
static int g_reverse = 0;                 /* the zone's list given the other way round (a save loaded) */
static int t_zone(uint16_t reg, uint32_t* out, int cap)
{
  for (int i = 0; i < nz; i++) if (ZR[i] == reg) {
    int n = ZN[i] < cap ? ZN[i] : cap;
    for (int k = 0; k < n; k++) out[k] = Z[i][g_reverse ? n - 1 - k : k];
    return n;
  }
  return 0;
}
static uint32_t g_cs = 1;
static uint32_t t_cseed(int year) { (void)year; return g_cs; }
static uint64_t g_rs = 0x9e3779b97f4a7c15ull;
static uint32_t rnd(uint32_t n) { g_rs ^= g_rs << 13; g_rs ^= g_rs >> 7; g_rs ^= g_rs << 17; return n ? (uint32_t)(g_rs % n) : 0; }
static int read_vals(const char* p, uint32_t* v, int cap)
{
  int n = 0;
  for (char* e; n < cap; p = e) { unsigned long x = strtoul(p, &e, 10); if (e == p) break; v[n++] = (uint32_t)x; }
  return n;
}
static int zix(uint16_t reg) { for (int i = 0; i < nz; i++) if (ZR[i] == reg) return i; return -1; }
static int in_zone(int z, uint32_t c) { for (int k = 0; k < ZN[z]; k++) if (same_club(Z[z][k], c)) return 1; return 0; }
static int anywhere(uint32_t c) { for (int z = 0; z < nz; z++) if (in_zone(z, c)) return 1; return 0; }

/* the clubs of tie k in year y (team ids; 0 none) */
static void tie_of(const tcup_t* c, int k, int y, uint32_t* a, uint32_t* b)
{
  uint32_t sa = tc_tie_src(c, k, 0, y), sb = tc_tie_src(c, k, 1, y);
  *a = (sa & 0xf0000000u) == 0x50000000u ? (sa & 0xffffffu) << 14 : 0xffffffffu;
  *b = (sb & 0xf0000000u) == 0x50000000u ? (sb & 0xffffffu) << 14 : 0xffffffffu;
}

int main(int argc, char** argv)
{
  if (argc < 3) { printf("test_izdraw.exe <fl26world.txt> <zones.txt> [careers] [seasons]\n"); return 2; }
  int careers = argc > 3 ? atoi(argv[3]) : 1000, seasons = argc > 4 ? atoi(argv[4]) : 10;
  g_cseed_hook = t_cseed; g_izd_zone_hook = t_zone;
  FILE* f = fopen(argv[1], "rb");
  if (!f) { printf("no %s\n", argv[1]); return 2; }
  static char line[1 << 16]; static uint32_t v[1 << 14];
  while (fgets(line, sizeof line, f)) {
    if (!strncmp(line, "sline fl26_swiss_tcup ", 22)) { int n = read_vals(line + 22, v, 1 << 14); fl26_swiss_tcup(v, n); }
    else if (!strncmp(line, "sline fl26_swiss_izdraw ", 24)) { int n = read_vals(line + 24, v, 1 << 14); fl26_swiss_izdraw(v, n); }
  }
  fclose(f);
  f = fopen(argv[2], "rb");
  if (!f) { printf("no %s\n", argv[2]); return 2; }
  while (fgets(line, sizeof line, f) && nz < NZ) {
    int n = read_vals(line, v, 1 << 14);
    if (n < 2) continue;
    ZR[nz] = (uint16_t)v[0]; Z0N[nz] = n - 1 > IZD_N ? IZD_N : n - 1;
    for (int k = 0; k < Z0N[nz]; k++) Z0[nz][k] = v[1 + k] << 14;
    nz++;
  }
  fclose(f);
  if (g_nizd != 2) { printf("FAIL: %d izdraw line(s) in the world, not 2 (the Primera Nacional's and the Primera C's)\n", g_nizd); return 1; }
  /* the pool a zone takes newcomers from: the clasicos' clubs and new clubs */
  static uint32_t pool[256]; int np = 0;
  for (int t = 0; t < g_nizd; t++) {
    const izd_t* zz = &g_izd[t];
    const tcup_t* c = tc_of(zz->reg);
    if (!c) { FAIL("no tcup %u for izdraw line %d", zz->reg, t); continue; }
    if (zix(zz->za) < 0 || zix(zz->zb) < 0) { FAIL("izdraw %u: its zones %u / %u not in zones.txt", zz->reg, zz->za, zz->zb); continue; }
    int nr = 0; for (int k = 0; k < c->nt; k++) if (c->t[k].round + 1 > nr) nr = c->t[k].round + 1;
    printf("izdraw reg %u: from %u, zones %u (%d) / %u (%d), %d rival(s), %d clasico(s); its tcup %d round(s), %d tie(s)\n", zz->reg, zz->y0,
           zz->za, Z0N[zix(zz->za)], zz->zb, Z0N[zix(zz->zb)], zz->k, zz->ncl, nr, c->nt);
    if (nr != 2 * zz->k) FAIL("izdraw %u: %d rival(s) and %d round(s) (not 2 a rival)", zz->reg, zz->k, nr);
    for (int i = 0; i < zz->ncl; i++) for (int s = 0; s < 2; s++) {
      int dup = 0; for (int q = 0; q < np; q++) dup |= pool[q] == zz->cl[i][s];
      if (!dup && np < 256) pool[np++] = zz->cl[i][s];
    }
  }
  int nextid = 200000;
  long tot_cl = 0, tot_pairs = 0, unequal = 0;
  /* the variety over careers: the first non-clasico club of each cup's zone A, its rivals and its home count */
  static uint32_t seen_riv[IZD_MAX][256]; int nseen[IZD_MAX] = { 0 }; long home_cnt[IZD_MAX] = { 0 }, home_tot[IZD_MAX] = { 0 };
  uint32_t watch[IZD_MAX] = { 0 }; int ncl27[IZD_MAX] = { 0 };
  for (int car = 0; car < careers; car++) {
    g_cs = cs_mix(0xC0FFEEull + (uint64_t)car * 7919u) | 1u;
    for (int z = 0; z < nz; z++) { ZN[z] = Z0N[z]; memcpy(Z[z], Z0[z], sizeof Z[z]); }
    for (int y = 2026; y < 2027 + seasons; y++) {
      if (y >= 2028) {                                   /* the New Year: clubs go, come and change zone */
        for (int z = 0; z < nz; z++) {
          int go_ = (int)rnd(4);
          for (int q = 0; q < go_ && ZN[z] > 4; q++) {
            uint32_t nw = 0;
            for (int tries = 0; tries < 8 && !nw; tries++) { uint32_t x = rnd(3) ? pool[rnd((uint32_t)np)] : (uint32_t)nextid++ << 14; if (!anywhere(x)) nw = x; }
            if (nw) Z[z][rnd((uint32_t)ZN[z])] = nw;
          }
        }
        for (int t = 0; t < g_nizd; t++) {
          int a = zix(g_izd[t].za), b = zix(g_izd[t].zb);
          for (int q = (int)rnd(3); q > 0; q--) { int i = (int)rnd((uint32_t)ZN[a]), j = (int)rnd((uint32_t)ZN[b]); uint32_t x = Z[a][i]; Z[a][i] = Z[b][j]; Z[b][j] = x; }
          if (!rnd(10) && ZN[a] > 6 && ZN[b] < IZD_N) { Z[b][ZN[b]++] = Z[a][--ZN[a]]; }          /* zones of unequal size */
          else if (ZN[a] != ZN[b] && !rnd(2)) {                                                   /* evened out again */
            while (ZN[a] < ZN[b] - 1 && ZN[a] < IZD_N) Z[a][ZN[a]++] = Z[b][--ZN[b]];
            while (ZN[b] < ZN[a] - 1 && ZN[b] < IZD_N) Z[b][ZN[b]++] = Z[a][--ZN[a]];
          }
        }
      }
      for (int t = 0; t < g_nizd; t++) {
        const izd_t* zz = &g_izd[t];
        const tcup_t* c = tc_of(zz->reg);
        if (!c) continue;
        int a = zix(zz->za), b = zix(zz->zb), K = zz->k;
        if (y < zz->y0) {                                /* 2026: the world's own ties */
          for (int k = 0; k < c->nt; k++)
            if (tc_tie_src(c, k, 0, y) != c->t[k].a || tc_tie_src(c, k, 1, y) != c->t[k].b) { FAIL("reg %u %d: tie %d not the world's", zz->reg, y, k); break; }
          continue;
        }
        int n = ZN[a] < ZN[b] ? ZN[a] : ZN[b], per = 0;
        for (int k = 0; k < c->nt; k++) per += c->t[k].round == 0;
        if (ZN[a] != ZN[b]) unequal++;
        /* the clasicos, worked out here */
        uint32_t want[IZD_CL][2]; int nw = 0; uint32_t took[2 * IZD_CL]; int ntk = 0;
        for (int i = 0; i < zz->ncl; i++) {
          uint32_t x = zz->cl[i][0], w = zz->cl[i][1];
          int xa = in_zone(a, x), xb = in_zone(b, x), wa = in_zone(a, w), wb = in_zone(b, w);
          if (!((xa && wb) || (xb && wa))) continue;
          int busy = 0; for (int q = 0; q < ntk; q++) busy |= same_club(took[q], x) || same_club(took[q], w);
          if (busy) continue;
          want[nw][0] = x; want[nw][1] = w; nw++; took[ntk++] = x; took[ntk++] = w;
        }
        /* every round's ties */
        static uint32_t A[8][64], B[8][64];
        for (int k = 0; k < c->nt; k++) {
          int r = c->t[k].round, i = 0;
          for (int q = 0; q < k; q++) i += c->t[q].round == r;
          if (r < 8 && i < 64) tie_of(c, k, y, &A[r][i], &B[r][i]);
        }
        /* asked again with the lists the other way round: the same */
        g_reverse = 1; g_izd[t].year = -1;
        for (int k = 0; k < c->nt; k++) {
          int r = c->t[k].round, i = 0; uint32_t x, w;
          for (int q = 0; q < k; q++) i += c->t[q].round == r;
          tie_of(c, k, y, &x, &w);
          if (r < 8 && i < 64 && (x != A[r][i] || w != B[r][i])) { FAIL("reg %u %d career %d: another draw with the zones listed in another order", zz->reg, y, car); break; }
        }
        g_reverse = 0;
        int pairs = n < per ? n : per;
        for (int r = 0; r < 2 * K; r++) {
          for (int i = 0; i < per; i++) {
            uint32_t x = A[r][i], w = B[r][i];
            if (i >= pairs) { if (x >> 14 || w >> 14) FAIL("reg %u %d round %d tie %d: clubs past the draw's %d pairs", zz->reg, y, r + 1, i, pairs); continue; }
            if (!(x >> 14) || !(w >> 14)) { FAIL("reg %u %d round %d tie %d: a club missing", zz->reg, y, r + 1, i); continue; }
            if (!((in_zone(a, x) && in_zone(b, w)) || (in_zone(b, x) && in_zone(a, w)))) FAIL("reg %u %d round %d tie %d: not one club of each zone", zz->reg, y, r + 1, i);
            for (int q = 0; q < i; q++) if (A[r][q] == x || B[r][q] == x || A[r][q] == w || B[r][q] == w) FAIL("reg %u %d round %d: a club twice", zz->reg, y, r + 1);
            if (r >= K) {                                /* the return leg: round r - K the other way round */
              int found = 0;
              for (int q = 0; q < pairs; q++) if (A[r - K][q] == w && B[r - K][q] == x) found = 1;
              if (!found) FAIL("reg %u %d round %d tie %d: not a first leg of round %d the other way round", zz->reg, y, r + 1, i, r - K + 1);
            }
          }
        }
        /* each club: k different rivals in the first legs; the clubs in the ties = 2 * pairs */
        for (int z2 = 0; z2 < 2; z2++) {
          int zz2 = z2 ? b : a, inties = 0;
          for (int q = 0; q < ZN[zz2]; q++) {
            uint32_t cl = Z[zz2][q], riv[IZD_K]; int nrv = 0;
            for (int r = 0; r < K; r++) for (int i = 0; i < pairs; i++) {
              if (A[r][i] == cl) riv[nrv < IZD_K ? nrv++ : 0] = B[r][i];
              else if (B[r][i] == cl) riv[nrv < IZD_K ? nrv++ : 0] = A[r][i];
            }
            if (!nrv) continue;
            inties++;
            if (nrv != K) FAIL("reg %u %d: club %08x has %d first-leg match(es), not %d", zz->reg, y, cl, nrv, K);
            for (int p = 0; p < nrv; p++) for (int p2 = p + 1; p2 < nrv; p2++) if (riv[p] == riv[p2]) FAIL("reg %u %d: club %08x meets %08x twice", zz->reg, y, cl, riv[p]);
          }
          if (inties != pairs) FAIL("reg %u %d: %d club(s) of a zone play, the draw has %d pair(s)", zz->reg, y, inties, pairs);
        }
        /* the clasicos: pairs of round 1 */
        for (int i = 0; i < nw; i++) {
          int found = 0;
          for (int q = 0; q < pairs; q++)
            found |= (same_club(A[0][q], want[i][0]) && same_club(B[0][q], want[i][1])) || (same_club(A[0][q], want[i][1]) && same_club(B[0][q], want[i][0]));
          if (!found && n <= per) FAIL("reg %u %d career %d: clasico %08x v %08x not in round 1", zz->reg, y, car, want[i][0], want[i][1]);
        }
        if (g_izd[t].nclas != nw) FAIL("reg %u %d: %d clasico(s) drawn, %d here", zz->reg, y, g_izd[t].nclas, nw);
        tot_cl += nw; tot_pairs += pairs;
        /* variety: in 2027 (the real zones), the first club of zone A that is in no clasico */
        if (y == 2027) {
          ncl27[t] = nw;                                 /* the same zones every career: the same clasicos */
          if (!watch[t]) for (int q = 0; q < ZN[a] && !watch[t]; q++) {
            int cls = 0; for (int i = 0; i < zz->ncl; i++) cls |= same_club(zz->cl[i][0], Z[a][q]) || same_club(zz->cl[i][1], Z[a][q]);
            if (!cls) watch[t] = Z[a][q];
          }
          for (int i = 0; i < pairs; i++) {
            uint32_t r2 = A[0][i] == watch[t] ? B[0][i] : B[0][i] == watch[t] ? A[0][i] : 0;
            if (!r2) continue;
            int dup = 0; for (int q = 0; q < nseen[t]; q++) dup |= seen_riv[t][q] == r2;
            if (!dup && nseen[t] < 256) seen_riv[t][nseen[t]++] = r2;
            home_tot[t]++; home_cnt[t] += A[0][i] == watch[t];
          }
        }
      }
    }
  }
  for (int t = 0; t < g_nizd; t++) {
    int other = Z0N[zix(g_izd[t].zb)] - ncl27[t];       /* the other zone's clubs with no clasico in round 1 */
    printf("reg %u: in 2027 club %08x met %d of the %d club(s) of the other zone free in round 1 (%d with their clasico) over %d careers, at home %ld of %ld\n",
           g_izd[t].reg, watch[t], nseen[t], other, ncl27[t], careers, home_cnt[t], home_tot[t]);
    if (nseen[t] != other) FAIL("reg %u: round 1's rival of a club over the careers: %d of the %d it can meet", g_izd[t].reg, nseen[t], other);
    if (home_tot[t] && (home_cnt[t] * 10 < home_tot[t] * 4 || home_cnt[t] * 10 > home_tot[t] * 6)) FAIL("reg %u: at home in %ld of %ld", g_izd[t].reg, home_cnt[t], home_tot[t]);
  }
  printf("%d career(s) x %d season(s) drawn: %ld pair(s), %ld clasico(s), %ld draw(s) with zones of unequal size\n", careers, seasons, tot_pairs, tot_cl, unequal);
  if (fails) { printf("%d FAILURE(S)\n", fails); return 1; }
  printf("all checks passed\n");
  return 0;
}
