/* Offline check of the Liga Profesional's zones (fl26lzones.h), no game needed.
 *
 *   zig cc -O2 -o test_lzones.exe test_lzones.c && test_lzones.exe [chains] [seed]
 *
 * 1. The world file's line of 2026 (the LPF's draw of 10/12/2025) reads, and its year is the real one: 32
 *    matchdays of 15, every club once a matchday, 14 zone rivals + its clasico + its interzonal a half, the
 *    clasicos on the Apertura 2026's dates, the interzonal day the 6th, the Clausura the Apertura with the
 *    venues swapped, 7 zone matches at home and never two zone home matches in a row.
 * 2. `chains` careers (default 1000) of ten seasons each, two to four clubs down and up every year, chosen at
 *    random: every layout valid, every year's fixture as above, the clubs that stayed in their zones, a
 *    promoted club in the zone of a relegated one, an intact clasico pair kept, the orphans paired with each
 *    other first (as many pairs as the two zones' orphans allow), and the same clubs in another order give
 *    the same layout. Exit code 1 at the first failure. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "fl26lzones.h"

/* the line the world file carries (tools/argentina/lpf.py writes it) */
static const uint32_t LINE2026[LZ_LINE] = { 30, 5,
  2722, 2717, 1,  4995, 2719, 1,  5366, 5657, 1,  1243, 1922, 1,  1238, 1239, 1,  2538, 2730, 1,  1241, 1242, 0,
  2727, 5659, 1,  1244, 1926, 1,  5046, 2536, 1,  5454, 1236, 1,  1240, 1237, 0,  1929, 1927, 0,  139, 138, 1,
  4997, 2726, 1,
  9, 0,  8, 0,  3, 0,  7, 0,  5, 0,  0, 0,  12, 1,  1, 0,  13, 0,  6, 1,  2, 0,  14, 1,  10, 1,  11, 0,  4, 0 };

typedef struct { int md; uint32_t h, a; } m_t;
typedef struct { m_t m[LZ_MDS * LZ_N + 8]; int n; } fx_t;
static void put(void* c, int md, uint32_t h, uint32_t a) { fx_t* f = c; if (f->n < LZ_MDS * LZ_N + 8) f->m[f->n++] = (m_t){ md, h, a }; }

static int fails = 0;
#define FAIL(...) do { printf("FAIL: " __VA_ARGS__); printf("\n"); fails++; return 0; } while (0)

static int check_year(const lz_lay_t* L, int imd, int real)
{
  fx_t f; f.n = 0;
  lz_fixture(L, imd, put, &f);
  if (f.n != LZ_MDS * LZ_N) FAIL("%d matches, not %d", f.n, LZ_MDS * LZ_N);
  uint32_t all[LZ_CLUBS];
  for (int k = 0; k < LZ_N; k++) { all[k] = L->a[k]; all[LZ_N + k] = L->b[k]; }
  for (int md = 0; md < LZ_MDS; md++) {
    int cnt[LZ_CLUBS] = { 0 }, nm = 0;
    for (int i = 0; i < f.n; i++) {
      if (f.m[i].md != md) continue;
      nm++;
      for (int c = 0; c < LZ_CLUBS; c++) cnt[c] += (all[c] == f.m[i].h) + (all[c] == f.m[i].a);
    }
    if (nm != LZ_N) FAIL("matchday %d has %d matches", md, nm);
    for (int c = 0; c < LZ_CLUBS; c++) if (cnt[c] != 1) FAIL("matchday %d: club %u plays %d times", md, all[c], cnt[c]);
  }
  for (int c = 0; c < LZ_CLUBS; c++) {
    uint32_t me = all[c];
    int zA = c < LZ_N, slot = c % LZ_N;
    uint32_t clas = zA ? L->b[slot] : L->a[slot], inter = 0;
    for (int k = 0; k < LZ_N; k++) {
      if (zA && k == slot) inter = L->b[L->iz[k]];
      if (!zA && L->iz[k] == slot) inter = L->a[k];
    }
    for (int h = 0; h < 2; h++) {
      uint32_t opp[LZ_HALF]; int no = 0, zone = 0, home = 0, run = 0, maxrun = 0, last = -1, clas_md = -1, inter_md = -1;
      for (int md = h * LZ_HALF; md < (h + 1) * LZ_HALF; md++)
        for (int i = 0; i < f.n; i++) {
          if (f.m[i].md != md || (f.m[i].h != me && f.m[i].a != me)) continue;
          uint32_t o = f.m[i].h == me ? f.m[i].a : f.m[i].h;
          if (lz_has(opp, no, o)) FAIL("club %u meets %u twice in half %d", me, o, h);
          opp[no++] = o;
          int ish = f.m[i].h == me;
          if (lz_zone(L, o) == lz_zone(L, me)) {
            zone++; home += ish;
            run = ish == last ? run + 1 : 1; last = ish; if (run > maxrun) maxrun = run;
          } else if (o == clas) clas_md = md;
          else if (o == inter) inter_md = md;
          else FAIL("club %u meets %u of the other zone, neither its clasico nor its interzonal", me, o);
        }
      if (no != LZ_HALF || zone != LZ_N - 1) FAIL("club %u: %d matches, %d in its zone, half %d", me, no, zone, h);
      if (home != (LZ_N - 1) / 2 || maxrun > 1) FAIL("club %u: %d zone home matches, %d in a row, half %d", me, home, maxrun, h);
      if (clas_md != lz_md(h, slot, imd)) FAIL("club %u: clasico on matchday %d, not on its free round", me, clas_md);
      if (inter_md != h * LZ_HALF + imd) FAIL("club %u: interzonal on matchday %d", me, inter_md);
    }
  }
  for (int i = 0; i < f.n; i++) {                  /* the Clausura: every Apertura match the other way round */
    if (f.m[i].md >= LZ_HALF) continue;
    int found = 0;
    for (int j = 0; j < f.n; j++)
      if (f.m[j].md == f.m[i].md + LZ_HALF && f.m[j].h == f.m[i].a && f.m[j].a == f.m[i].h) found = 1;
    if (!found) FAIL("%u v %u (matchday %d) has no return the other way round in the Clausura", f.m[i].h, f.m[i].a, f.m[i].md);
  }
  if (real) {                                      /* the Apertura 2026 as it was played (ESPN's fixture) */
    static const struct { int fecha; uint32_t h, a; } R[] = {
      { 1, 2717, 2722 }, { 2, 2719, 4995 }, { 3, 5657, 5366 }, { 4, 1922, 1243 }, { 5, 1239, 1238 }, { 7, 2730, 2538 },
      { 8, 1241, 1242 }, { 9, 5659, 2727 }, { 10, 1926, 1244 }, { 11, 2536, 5046 }, { 12, 1236, 5454 }, { 13, 1240, 1237 },
      { 14, 1929, 1927 }, { 15, 138, 139 }, { 16, 2726, 4997 },
      { 6, 2722, 2536 }, { 6, 1238, 2730 }, { 6, 139, 1237 }, { 6, 2727, 2719 }, { 6, 4997, 1239 }, { 6, 1242, 5046 },
      { 6, 5454, 5657 }, { 6, 2726, 1240 }, { 6, 1927, 1241 }, { 6, 5366, 1922 }, { 6, 4995, 1926 }, { 6, 1243, 5659 },
      { 6, 1244, 138 }, { 6, 2538, 2717 }, { 6, 1236, 1929 } };
    for (size_t r = 0; r < sizeof R / sizeof R[0]; r++) {
      int found = 0;
      for (int i = 0; i < f.n; i++) if (f.m[i].md == R[r].fecha - 1 && f.m[i].h == R[r].h && f.m[i].a == R[r].a) found = 1;
      if (!found) FAIL("fecha %d: %u v %u is not in the Apertura", R[r].fecha, R[r].h, R[r].a);
    }
  }
  return 1;
}

static uint64_t rs;
static uint32_t rnd(void) { rs = rs * 6364136223846793005ull + 1442695040888963407ull; return (uint32_t)(rs >> 33); }

int main(int argc, char** argv)
{
  int chains = argc > 1 ? atoi(argv[1]) : 1000;
  rs = argc > 2 ? strtoull(argv[2], 0, 10) : 2026;
  lz_lay_t base; uint16_t reg; int imd;
  if (!lz_parse(LINE2026, LZ_LINE, &reg, &imd, &base)) { printf("FAIL: the 2026 line does not read\n"); return 1; }
  if (!check_year(&base, imd, 1)) return 1;
  {   /* the first season: the same clubs, in another order, give the draw itself */
    uint32_t now[LZ_CLUBS]; lz_lay_t L; lz_info_t inf;
    for (int k = 0; k < LZ_N; k++) { now[2 * k] = base.b[LZ_N - 1 - k]; now[2 * k + 1] = base.a[k]; }
    if (!lz_resolve(&base, now, LZ_CLUBS, &L, &inf) || memcmp(&L, &base, sizeof L) || inf.departed)
      { printf("FAIL: the 2026 clubs do not give the 2026 draw\n"); return 1; }
  }
  printf("2026: reg %u, interzonal on date %d, 32 matchdays of 15, the Apertura as played -- ok\n", reg, imd + 1);
  long seasons = 0, orphan_pairs = 0, repaired = 0;
  uint32_t next_id = 100000;
  for (int ch = 0; ch < chains; ch++) {
    lz_lay_t L = base;
    for (int y = 0; y < 10; y++) {
      uint32_t now[LZ_CLUBS]; int n = 0, down = 2 + (int)(rnd() % 3);
      uint32_t all[LZ_CLUBS];
      for (int k = 0; k < LZ_N; k++) { all[k] = L.a[k]; all[LZ_N + k] = L.b[k]; }
      int gone[LZ_CLUBS] = { 0 };
      for (int d = 0; d < down; ) { int s = (int)(rnd() % LZ_CLUBS); if (!gone[s]) { gone[s] = 1; d++; } }
      for (int s = 0; s < LZ_CLUBS; s++) if (!gone[s]) now[n++] = all[s];
      for (int d = 0; d < down; d++) now[n++] = next_id++;
      for (int i = n - 1; i > 0; i--) { int j = (int)(rnd() % (i + 1)); uint32_t t = now[i]; now[i] = now[j]; now[j] = t; }
      lz_lay_t N, N2; lz_info_t inf;
      if (!lz_resolve(&L, now, n, &N, &inf)) { printf("FAIL: chain %d year %d does not resolve\n", ch, y); return 1; }
      for (int i = n - 1; i > 0; i--) { int j = (int)(rnd() % (i + 1)); uint32_t t = now[i]; now[i] = now[j]; now[j] = t; }
      if (!lz_resolve(&L, now, n, &N2, 0) || memcmp(&N, &N2, sizeof N)) { printf("FAIL: chain %d year %d: order matters\n", ch, y); return 1; }
      int dA = 0, upA = 0, oA = 0, oB = 0, oo = 0;
      for (int s = 0; s < LZ_CLUBS; s++) {
        int z = s < LZ_N ? 1 : 2;
        if (gone[s]) { dA += z == 1; continue; }
        if (lz_zone(&N, all[s]) != z) { printf("FAIL: chain %d year %d: club %u changed zone\n", ch, y, all[s]); return 1; }
      }
      for (int k = 0; k < LZ_N; k++) {
        upA += N.a[k] >= 100000 && !lz_has(all, LZ_CLUBS, N.a[k]);
        if (!gone[k] && !gone[LZ_N + k]) {
          int ok = 0;
          for (int j = 0; j < LZ_N; j++) if (N.a[j] == L.a[k] && N.b[j] == L.b[k]) ok = 1;
          if (!ok) { printf("FAIL: chain %d year %d: the intact pair %u-%u was split\n", ch, y, L.a[k], L.b[k]); return 1; }
        }
        oA += !gone[k] && gone[LZ_N + k]; oB += gone[k] && !gone[LZ_N + k];
      }
      for (int k = 0; k < LZ_N; k++)               /* new pairs of two orphans */
        for (int i = 0; i < LZ_N; i++) if (L.a[i] == N.a[k] && gone[LZ_N + i])
          for (int j = 0; j < LZ_N; j++) if (L.b[j] == N.b[k] && gone[j]) oo++;
      if (upA != dA) { printf("FAIL: chain %d year %d: %d relegated from zone A, %d promoted into it\n", ch, y, dA, upA); return 1; }
      if (oo != (oA < oB ? oA : oB)) { printf("FAIL: chain %d year %d: %d orphan pair(s), %d possible\n", ch, y, oo, oA < oB ? oA : oB); return 1; }
      if (!check_year(&N, imd, 0)) { printf("  (chain %d year %d)\n", ch, y); return 1; }
      orphan_pairs += oo; repaired += inf.repaired; seasons++;
      L = N;
    }
  }
  printf("%d chains, %ld seasons: every year valid, %ld orphan pair(s) formed, %ld B side(s) moved -- ok\n",
         chains, seasons, orphan_pairs, repaired);
  return fails ? 1 : 0;
}
