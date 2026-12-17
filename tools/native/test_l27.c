/* fl26l27.h (lab 02/12/2026): the Liga Profesional 2027 format, season after season, without the game.

     zig cc -O2 -fno-sanitize=undefined -w test_l27.c -o test_l27.exe && test_l27.exe

   Twenty seasons from the 2026 pairs: each one drawn (a new seed a year), built, checked (thirty clubs, fifteen
   matches a matchday, every pair once and the clasico pairs twice -- on Apertura date k and Clausura date k, sides
   swapped --, 15 home matches each, 7 or 8 a half, never three home or three away in a row), played with random
   scores, its annual table counted, two relegated (the last, and the worst of the rest over three seasons, as the
   promedio does) and two promoted (from a pool, relegated clubs coming back later), the list handed back in a shuffled
   order. Then the lists the game must never give: 29 clubs, a club twice -- resolve refuses them.
   Exit code 1 on any failure. */
#include "fl26l27.h"
#include <stdio.h>
#include <stdlib.h>

static int fails = 0;
static void check(int ok, const char* what) { if (!ok) { printf("FAIL: %s\n", what); fails++; } }

/* the world file's pairs (sline fl26_swiss_l27 30 ...) */
static const uint32_t PAIRS0[30] = { 2722, 2717, 4995, 2719, 5366, 5657, 1243, 1922, 1238, 1239, 2538, 2730, 1241, 1242,
                                     2727, 5659, 1244, 1926, 5046, 2536, 5454, 1236, 1240, 1237, 1929, 1927, 139, 138, 4997, 2726 };
static uint32_t rnd_s = 12345;
static uint32_t rnd(void) { return l27_rand(&rnd_s); }

int main(void)
{
  l27_pairs_t P;
  uint16_t reg;
  uint32_t line[31]; line[0] = 30; memcpy(line + 1, PAIRS0, sizeof PAIRS0);
  check(l27_parse(line, 31, &reg, &P) && reg == 30, "the world file's line reads");
  /* the second division's pool: new team ids */
  uint32_t pool[64]; int npool = 0;
  for (int i = 0; i < 20; i++) pool[npool++] = 9000 + i;
  int prom_pts[L27_CLUBS * 4][2]; (void)prom_pts;
  /* a club's points of the last seasons (promedio) */
  uint32_t hist_club[256]; int hist_pts[256][3]; int nh = 0;
  int ks[L27_HALF] = { 0 }, worst_run = 0;
  for (int season = 0; season < 20; season++) {
    uint32_t list[L27_CLUBS];
    for (int p = 0; p < L27_PAIRS; p++) { list[2 * p] = P.a[p]; list[2 * p + 1] = P.b[p]; }
    l27_draw_t d; l27_draw(0x1234567u * (uint32_t)(season + 1) ^ 2026u, &d);
    l27_season_t S;
    check(l27_season(&P, &d, &S), "the season builds");
    int c = l27_check(&P, &S);
    char w[96]; snprintf(w, sizeof w, "season %d: its checks (code %d)", 2026 + season, c);
    check(c == 0, w);
    if (S.maxrun > worst_run) worst_run = S.maxrun;
    ks[S.k]++;
    /* played: random scores; the annual table */
    int pts[L27_CLUBS] = { 0 }, gd[L27_CLUBS] = { 0 }, gf[L27_CLUBS] = { 0 }, played[L27_CLUBS] = { 0 }, n = 0;
    for (int md = 0; md < L27_MDS; md++)
      for (int m = 0; m < L27_PAIRS; m++) {
        int h = -1, a = -1;
        for (int i = 0; i < L27_CLUBS; i++) { if (list[i] == S.home[md][m]) h = i; if (list[i] == S.away[md][m]) a = i; }
        if (h < 0 || a < 0) { check(0, "a match of a club not in the league"); continue; }
        int gh = (int)(rnd() % 4), ga = (int)(rnd() % 3);
        pts[h] += gh > ga ? 3 : gh == ga; pts[a] += ga > gh ? 3 : gh == ga;
        gd[h] += gh - ga; gd[a] += ga - gh; gf[h] += gh; gf[a] += ga; played[h]++; played[a]++; n++;
      }
    check(n == 450, "450 matches");
    for (int i = 0; i < L27_CLUBS; i++) check(played[i] == 30, "every club 30 matches");
    int ord[L27_CLUBS];
    for (int i = 0; i < L27_CLUBS; i++) ord[i] = i;
    for (int i = 1; i < L27_CLUBS; i++)
      for (int j = i; j > 0; j--) {
        int x = ord[j - 1], y = ord[j];
        if (pts[y] < pts[x] || (pts[y] == pts[x] && (gd[y] < gd[x] || (gd[y] == gd[x] && gf[y] <= gf[x])))) break;
        ord[j - 1] = y; ord[j] = x;
      }
    /* the promedio: the last three seasons' points of the club in the league */
    for (int i = 0; i < L27_CLUBS; i++) {
      int h = -1;
      for (int k = 0; k < nh; k++) if (hist_club[k] == list[i]) h = k;
      if (h < 0) { h = nh++; hist_club[h] = list[i]; hist_pts[h][0] = hist_pts[h][1] = hist_pts[h][2] = -1; }
      hist_pts[h][2] = hist_pts[h][1]; hist_pts[h][1] = hist_pts[h][0]; hist_pts[h][0] = pts[i];
    }
    int last = ord[L27_CLUBS - 1], worst = -1; double wavg = 1e9;
    for (int i = 0; i < L27_CLUBS; i++) {
      if (i == last) continue;
      int h = -1; for (int k = 0; k < nh; k++) if (hist_club[k] == list[i]) h = k;
      int s = 0, m2 = 0; for (int y = 0; y < 3; y++) if (hist_pts[h][y] >= 0) { s += hist_pts[h][y]; m2++; }
      double avg = (double)s / m2;
      if (avg < wavg) { wavg = avg; worst = i; }
    }
    uint32_t down[2] = { list[last], list[worst] };
    uint32_t up[2] = { pool[0], pool[1] };
    memmove(pool, pool + 2, (size_t)(npool - 2) * sizeof pool[0]); npool -= 2;
    pool[npool++] = down[0]; pool[npool++] = down[1];         /* they come back some seasons later */
    /* the next season's list, as the game hands it: shuffled */
    uint32_t next[L27_CLUBS]; int nn = 0;
    for (int i = 0; i < L27_CLUBS; i++) if (list[i] != down[0] && list[i] != down[1]) next[nn++] = list[i];
    next[nn++] = up[0]; next[nn++] = up[1];
    for (int i = nn - 1; i > 0; i--) { int j = (int)(rnd() % (uint32_t)(i + 1)); uint32_t t = next[i]; next[i] = next[j]; next[j] = t; }
    l27_pairs_t Q; l27_info_t inf;
    check(l27_resolve(&P, next, nn, &Q, &inf), "the next season's pairs resolve");
    check(inf.departed == 2 && inf.promoted == 2, "two down, two up");
    for (int i = 0; i < nn; i++) {
      int found = 0;
      for (int p = 0; p < L27_PAIRS; p++) found += Q.a[p] == next[i] || Q.b[p] == next[i];
      check(found == 1, "every club of the new list in exactly one pair");
    }
    int kept = 0;
    for (int p = 0; p < L27_PAIRS; p++)
      for (int q = 0; q < L27_PAIRS; q++)
        kept += (P.a[p] == Q.a[q] && P.b[p] == Q.b[q]);
    printf("season %d: clasicos on date %d (Apertura) and %d (Clausura), longest run %d, champion %u, down %u (last) and "
           "%u (promedio), up %u and %u (orphans %d), %d pair(s) unchanged\n",
           2026 + season, S.k + 1, L27_HALF + S.k + 1, S.maxrun, list[ord[0]], down[0], down[1], up[0], up[1], inf.orphans, kept);
    P = Q;
  }
  check(worst_run <= 2, "nobody three home or three away in a row, any season");
  printf("clasicos dates drawn:"); for (int k = 0; k < L27_HALF; k++) if (ks[k]) printf(" %d x%d", k + 1, ks[k]); printf("\n");
  /* the lists that broke the 2026 career: refused */
  {
    uint32_t bad[L27_CLUBS];
    for (int p = 0; p < L27_PAIRS; p++) { bad[2 * p] = P.a[p]; bad[2 * p + 1] = P.b[p]; }
    l27_pairs_t Q; l27_info_t inf;
    bad[5] = bad[6];
    check(!l27_resolve(&P, bad, L27_CLUBS, &Q, &inf), "a list with a club twice is refused");
    check(!l27_resolve(&P, bad, L27_CLUBS - 1, &Q, &inf), "a list of 29 is refused");
  }
  /* a pair both of whose clubs went down: the two promoted clubs make the pair */
  {
    uint32_t nx[L27_CLUBS]; int nn = 0;
    for (int p = 0; p < L27_PAIRS; p++) if (p != 3) { nx[nn++] = P.a[p]; nx[nn++] = P.b[p]; }
    nx[nn++] = 7777; nx[nn++] = 7778;
    l27_pairs_t Q; l27_info_t inf;
    check(l27_resolve(&P, nx, nn, &Q, &inf) && inf.orphans == 0 &&
          ((Q.a[3] == 7777 && Q.b[3] == 7778) || (Q.a[3] == 7778 && Q.b[3] == 7777)), "a whole pair down: the two promoted play each other");
  }
  /* every clasicos date and many draws: the checks hold */
  {
    int bad = 0, runs3 = 0;
    for (uint32_t s = 1; s <= 3000; s++) {
      l27_draw_t d; l27_draw(s * 2654435761u, &d);
      l27_season_t S;
      l27_season(&P, &d, &S);
      if (l27_check(&P, &S)) bad++;
      if (S.maxrun > 2) runs3++;
    }
    char w[96]; snprintf(w, sizeof w, "3000 draws: %d failing a check, %d with three in a row", bad, runs3);
    check(!bad && !runs3, w);
    printf("%s\n", w);
  }
  printf(fails ? "%d FAILURE(S)\n" : "all checks passed\n", fails);
  return fails ? 1 : 0;
}
