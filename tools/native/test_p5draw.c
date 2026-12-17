/* test_p5draw (prueba 5, 09/12/2026): the Copa Argentina's draw from 2027 (tcdraw) and the draw by pairs of the
   quadrangulares (tcswap), through the real fl26swiss.c with the career's seed given.

     zig cc -O2 -fno-sanitize=undefined -w test_p5draw.c -o test_p5draw.exe
     test_p5draw.exe [careers]

   Over many careers: 1 and 2 in opposite halves, 1-4 in four quarters, 5-8 in four quarters, every seed in another tie of
   the round of 32, no two of the first pot in one tie, the 64 clubs all there once, no clasico in one half; the same
   career draws the same twice; the careers draw differently (the seeds' places, the ascenso's rivals, the two ascenso
   ties); 2026 (a given draw) is not drawn. The pairs: each one heads in about half the careers, the same career the same.
   Exit code 1 on any failure. */
#define FL26_TEST_CSEED
#include "fl26swiss.c"

static uint32_t g_t_cs;
static uint32_t t_hook(int year) { (void)year; return g_t_cs; }
static int fails = 0;
#define FAIL(...) do { fails++; if (fails < 20) { printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); } } while (0)

static const int SEEDS16[16] = { 1, 16, 8, 9, 4, 13, 5, 12, 2, 15, 7, 10, 3, 14, 6, 11 };
/* clubs: 100 + rank for the seeds, 200 + k the first pot's others, 300 + k the second pot */
#define SEED(r) (100 + (r))
#define LPF(k) (200 + (k))
#define ASC(k) (300 + (k))

int main(int argc, char** argv)
{
  int careers = argc > 1 ? atoi(argv[1]) : 3000;
  g_cseed_hook = t_hook;
  /* the clasicos: two seeds of one band, seeds of two bands, a seed and one of the others, two others, one of the
     others and one of the second pot (Union, relegated, v Colon) */
  uint32_t der[] = { 13, SEED(1), SEED(3), SEED(5), SEED(6), SEED(9), SEED(10), SEED(12), LPF(0), LPF(1), LPF(2),
                     LPF(3), LPF(4), LPF(5), LPF(6), LPF(7), LPF(8), LPF(9), LPF(10), ASC(0), LPF(11), SEED(2), SEED(16),
                     SEED(4), SEED(7), SEED(8), SEED(11) };
  uint32_t dl[64] = { 59 }; for (int i = 0; i < 27; i++) dl[1 + i] = der[i];
  fl26_swiss_tcderby(dl, 28);
  uint32_t rl[3 + 32] = { 59, 2027, 32 };
  for (int p = 0; p < 16; p++) { rl[3 + 2 * p] = (uint32_t)SEEDS16[p]; rl[4 + 2 * p] = SEEDS16[p] <= 2 ? 0x80 : 0x40; }
  fl26_swiss_tcdraw(rl, 35);
  tcup_t c; memset(&c, 0, sizeof c); c.reg = 59; c.y1 = 2026; c.n1 = 32;
  uint32_t A0[32], B0[32]; int a = 0, l = 0;
  for (int p = 0; p < 16; p++) {
    A0[2 * p] = (uint32_t)SEED(SEEDS16[p]) << 14; B0[2 * p] = (uint32_t)ASC(a++) << 14;
    if (SEEDS16[p] <= 2) { A0[2 * p + 1] = (uint32_t)ASC(a++) << 14; B0[2 * p + 1] = (uint32_t)ASC(a++) << 14; }
    else { A0[2 * p + 1] = (uint32_t)LPF(l++) << 14; B0[2 * p + 1] = (uint32_t)ASC(a++) << 14; }
  }
  if (a != 34 || l != 14) FAIL("the field: %d of the second pot, %d others", a, l);
  { uint32_t A[32], B[32]; memcpy(A, A0, sizeof A); memcpy(B, B0, sizeof B);
    if (tc_rdraw(&c, 0, 2026, A, B, 32) || memcmp(A, A0, sizeof A)) FAIL("2026, a given draw, was drawn"); }
  int seen1[32] = { 0 }, opp1[400] = { 0 }, asc2pos[32] = { 0 }, nopp1 = 0;
  uint64_t prevh = 0; int same_as_prev = 0;
  for (int k = 0; k < careers; k++) {
    g_t_cs = 0x1000193u * (uint32_t)(k + 1) | 1u;
    uint32_t A[32], B[32]; memcpy(A, A0, sizeof A); memcpy(B, B0, sizeof B);
    if (!tc_rdraw(&c, 0, 2027, A, B, 32)) { FAIL("career %d: not drawn", k); continue; }
    int where[400]; for (int i = 0; i < 400; i++) where[i] = -1;
    int cnt = 0;
    for (int i = 0; i < 32; i++) {
      uint32_t x = A[i] >> 14, y = B[i] >> 14;
      if (x >= 400 || y >= 400 || where[x] >= 0 || where[y] >= 0) { FAIL("career %d: tie %d: %u v %u twice or unknown", k, i, x, y); continue; }
      where[x] = i; where[y] = i; cnt += 2;
      if (x < 300 && y < 300) FAIL("career %d: tie %d: two of the first pot (%u v %u)", k, i, x, y);
      if (y < 300) FAIL("career %d: tie %d: the first pot's club on side B", k, i);
      if (x >= 300) asc2pos[i]++;
    }
    if (cnt != 64) FAIL("career %d: %d clubs", k, cnt);
    int s[17]; for (int r = 1; r <= 16; r++) s[r] = where[SEED(r)];
    if ((s[1] < 16) == (s[2] < 16)) FAIL("career %d: 1 and 2 in one half (%d, %d)", k, s[1], s[2]);
    int q[4] = { 0 }; for (int r = 1; r <= 4; r++) q[s[r] / 8]++;
    for (int i = 0; i < 4; i++) if (q[i] != 1) FAIL("career %d: 1-4 not in four quarters", k);
    int q2[4] = { 0 }; for (int r = 5; r <= 8; r++) q2[s[r] / 8]++;
    for (int i = 0; i < 4; i++) if (q2[i] != 1) FAIL("career %d: 5-8 not in four quarters", k);
    int pr[16] = { 0 }; for (int r = 1; r <= 16; r++) pr[s[r] / 2]++;
    for (int i = 0; i < 16; i++) if (pr[i] != 1) FAIL("career %d: two seeds in one tie of the round of 32 (pair %d)", k, i);
    for (int i = 0; i < 13; i++) { int x = where[der[1 + 2 * i]], y = where[der[2 + 2 * i]]; if ((x < 16) == (y < 16)) FAIL("career %d: clasico %u v %u in one half", k, der[1 + 2 * i], der[2 + 2 * i]); }
    seen1[s[1]]++;
    uint32_t o = B[s[1]] >> 14; if (!opp1[o]++) nopp1++;
    uint64_t h = 1469598103934665603ull; for (int i = 0; i < 32; i++) { h = (h ^ A[i]) * 1099511628211ull; h = (h ^ B[i]) * 1099511628211ull; }
    if (h == prevh) same_as_prev++;
    prevh = h;
    uint32_t A2[32], B2[32]; memcpy(A2, A0, sizeof A2); memcpy(B2, B0, sizeof B2);
    tc_rdraw(&c, 0, 2027, A2, B2, 32);
    if (memcmp(A, A2, sizeof A) || memcmp(B, B2, sizeof B)) FAIL("career %d: drawn twice, not the same", k);
  }
  if (!seen1[0] || !seen1[16]) FAIL("seed 1 always in one place (%d at 0, %d at 16)", seen1[0], seen1[16]);
  if (nopp1 < 25) FAIL("seed 1's rival: only %d different of 34", nopp1);
  int asc2 = 0; for (int i = 0; i < 32; i++) if (asc2pos[i]) asc2++;
  if (asc2 < 12) FAIL("the two ascenso ties in only %d places", asc2);
  if (same_as_prev > careers / 100) FAIL("%d careers drew the one before's draw", same_as_prev);
  printf("copa: %d careers; seed 1 at tie 0 %d, at tie 16 %d; %d rivals of seed 1; the ascenso ties in %d places\n",
         careers, seen1[0], seen1[16], nopp1, asc2);

  /* tcswap: the 3rd-4th, 5th-6th, 7th-8th */
  uint32_t sl[] = { 160, 2026, 3, 0x81000003, 0x81000004, 0x81000005, 0x81000006, 0x81000007, 0x81000008 };
  fl26_swiss_tcswap(sl, 9);
  tcup_t q; memset(&q, 0, sizeof q); q.reg = 160;
  int heads[3] = { 0 };
  for (int k = 0; k < careers; k++) {
    g_t_cs = 0x9e3779b1u * (uint32_t)(k + 7) | 1u;
    for (int p = 0; p < 3; p++) {
      uint32_t x = 0x81000003u + 2u * (uint32_t)p, y = x + 1, gx = tc_swapsrc(&q, x, 2027), gy = tc_swapsrc(&q, y, 2027);
      if (!((gx == x && gy == y) || (gx == y && gy == x))) FAIL("tcswap career %d pair %d: %08x %08x", k, p, gx, gy);
      if (gx == y) heads[p]++;
      if (tc_swapsrc(&q, x, 2027) != gx) FAIL("tcswap career %d: not the same twice", k);
    }
    if (tc_swapsrc(&q, 0x81000001u, 2027) != 0x81000001u || tc_swapsrc(&q, 0x81000002u, 2027) != 0x81000002u) FAIL("tcswap: the 1st or 2nd moved");
    if (tc_swapsrc(&q, 0x81000003u, 2025) != 0x81000003u) FAIL("tcswap: a year before the first drawn");
  }
  for (int p = 0; p < 3; p++) if (heads[p] < careers * 4 / 10 || heads[p] > careers * 6 / 10) FAIL("tcswap pair %d heads %d of %d", p, heads[p], careers);
  printf("tcswap: heads %d %d %d of %d\n", heads[0], heads[1], heads[2], careers);
  printf(fails ? "%d FAILURE(S)\n" : "all checks passed\n", fails);
  return fails ? 1 : 0;
}
