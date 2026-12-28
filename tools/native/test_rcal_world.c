/* test_rcal_world (prueba 5, 09/12/2026, the user: "los días de la semana de las ligas, incluido el ascenso argentino"):
   every league of a world file on a real calendar (its `rcal` lines, its `league` lines' clubs and legs) dated one after
   the other by fl26swiss.c's own rcal_dates, the day's load counted as the game's calendar would (B329), and the result
   told by country: the rounds on the league's own weekdays (days | also), on a weekend day, on another day; the busiest
   day against the game's 792 ids a day. No cup of the world is dated here (their days are not in the load), so it is
   the leagues' side only.

     zig cc -O2 -fno-sanitize=undefined -w test_rcal_world.c -o test_rcal_world.exe
     test_rcal_world.exe <fl26world.txt> [min %% on own days or weekend]

   Exit code 1 when a league finds no calendar, a day is over the game's ids, or (with the second argument) the share of
   rounds on their own days or a weekend is under it. */
#define FL26_RCAL_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>

static int g_today_test = 1;
int rcal_test_today(void) { return g_today_test; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }      /* the leagues dated before: g_plan (plan_add) */
static int g_per[0x10000];
int rcal_test_round(uint16_t id) { return g_per[id]; }

static const char* CN(int c)
{
  switch (c) { case 144: return "Argentina"; case 145: return "Bolivia"; case 147: return "Chile"; case 148: return "Colombia";
               case 149: return "Ecuador"; case 150: return "Paraguay"; case 151: return "Peru"; case 152: return "Uruguay";
               case 153: return "Venezuela"; default: return "otro"; }
}

int main(int argc, char** argv)
{
  if (argc < 2) { printf("test_rcal_world.exe <fl26world.txt> [min %%]\n"); return 2; }
  int minpct = argc > 2 ? atoi(argv[2]) : 0;
  FILE* f = fopen(argv[1], "rb");
  if (!f) { printf("no %s\n", argv[1]); return 2; }
  static uint16_t rv[8 * MAX_RCAL]; int nr = 0;
  static int clubs[0x10000], legs[0x10000], country[0x10000];
  static char line[65536];
  while (fgets(line, sizeof line, f)) {
    /* prueba 6: the interzonal cups (tcup + izone), whose days the zone leagues keep clear (BZ_IZ) */
    if (!strncmp(line, "sline fl26_swiss_tcup ", 22) || !strncmp(line, "sline fl26_swiss_izone ", 23)) {
      static uint32_t v[4096]; int n = 0; char* p = line + 6; while (*p && *p != ' ') p++;
      for (char* e; n < 4096; p = e) { unsigned long x = strtoul(p, &e, 10); if (e == p) break; v[n++] = (uint32_t)x; }
      if (line[17] == 't') fl26_swiss_tcup(v, n); else fl26_swiss_izone(v, n);
      continue;
    }
    if (!strncmp(line, "rcal ", 5) && nr < MAX_RCAL) {
      unsigned a[8] = { 0 };
      int k = sscanf(line + 5, "%u %u %u %u %u %u %u %u", &a[0], &a[1], &a[2], &a[3], &a[4], &a[5], &a[6], &a[7]);
      if (k >= 7) { for (int i = 0; i < 8; i++) rv[8 * nr + i] = (uint16_t)a[i]; nr++; }
    } else if (!strncmp(line, "league ", 7)) {
      unsigned id = (unsigned)atoi(line + 7);
      const char* p;
      if (id < 0x10000) {
        if ((p = strstr(line, " clubs="))) clubs[id] = atoi(p + 7);
        if ((p = strstr(line, " legs="))) legs[id] = atoi(p + 6);
        if ((p = strstr(line, " country="))) country[id] = atoi(p + 9);
      }
    }
  }
  fclose(f);
  if (getenv("RW_V")) { fprintf(stderr, "%d rcal lines\n", nr); fflush(stderr); }
  g_rmemo_on = 0; g_test_year = 2026;                  /* as test_rcal_days; the load: plan_add below */
  fl26_swiss_rcal(rv, nr);
  if (getenv("RW_V")) { fprintf(stderr, "loaded\n"); fflush(stderr); }
  int fails = 0, nolist = 0, iznear = 0;
  long own[16] = { 0 }, wkend[16] = { 0 }, other[16] = { 0 }, tot[16] = { 0 }, nleag[16] = { 0 };
  long hist[7] = { 0 }, mhist[7] = { 0 };
  const char* names[16]; int ncn = 0; int cidx[1024] = { 0 };
  for (int i = 0; i < g_nrcal; i++) {
    const rcal_t* c = &g_rcal[i];
    int id = c->reg, cl = clubs[id], lg = legs[id] ? legs[id] : 2;
    if (cl < 2) continue;
    int n = (cl % 2 ? cl : cl - 1) * lg;
    if (n < 2 || n > 64) continue;
    g_per[id] = cl / 2;
    date_t r[64]; memset(r, 0, sizeof r);
    if (getenv("RW_V")) { fprintf(stderr, "dating %d (%d rounds)\n", id, n); fflush(stderr); }
    int m = rcal_dates((uint16_t)id, c, r, (uint32_t)n, 1);
    if (m >= 0) plan_add((uint16_t)id, r, (uint32_t)n);
    if (m < 0) { nolist++; printf("  reg %d (%s): no real calendar fits %d rounds\n", id, CN(country[id]), n); continue; }
    for (int z = 0; z < g_niz; z++)                    /* prueba 6: its interzonal dates, two free days either side */
      for (int j = 0; j < g_iz[z].n; j++) {
        const tcup_t* t = g_iz[z].lg[j] == id ? tc_of(g_iz[z].reg) : 0;
        for (int q = 0; t && q < t->nr; q++) {
          int d = t->day[q][0], best = 999, at = -1;
          for (int k = 0; k < n; k++) { int a = abs((int)r[k].day - d); if (a < best) { best = a; at = (int)r[k].day; } }
          printf("  interzonal: reg %d (%s), fecha interzonal dia %d, la fecha de zona mas cercana dia %d: %d dia(s)%s\n",
                 id, CN(country[id]), d, at, best, best < 3 ? "  <-- FALLA" : "");
          if (best < 3) iznear++;
        }
      }
    g_org = c->first < c->last ? 0 : 182;               /* rcal_pick_days's frame: wday is the season's then */
    const char* cn = CN(country[id]);
    int x = 0; while (x < ncn && strcmp(names[x], cn)) x++;
    if (x == ncn) names[ncn++] = cn;
    cidx[i] = x; nleag[x]++;
    if (getenv("RW_L")) {
      int h[7] = { 0 }; for (int k = 0; k < n; k++) h[wday(r[k].day)]++;
      printf("  L reg %d %s days %02x also %02x first %u last %u n %d: lun %d mar %d mie %d jue %d vie %d sab %d dom %d | %u %u %u %u %u %u\n", id, CN(country[id]),
             c->days, c->also, c->first, c->last, n, h[0], h[1], h[2], h[3], h[4], h[5], h[6], r[0].day, r[1].day, r[2].day, r[3].day, r[4].day, r[5].day);
    }
    for (int k = 0; k < n; k++) {
      int w = wday(r[k].day);
      hist[w]++; mhist[w] += cl / 2; tot[x]++;
      if ((c->days >> w & 1) || (c->also >> w & 1)) own[x]++;
      else if (w >= 5) wkend[x]++;
      else other[x]++;
    }
  }
  g_org = 182;
  long O = 0, W = 0, T = 0;
  printf("%-10s %5s %6s %16s %16s %16s\n", "pais", "ligas", "fechas", "en sus dias", "otro fin de sem.", "otro dia");
  for (int x = 0; x < ncn; x++) {
    printf("%-10s %5ld %6ld %8ld (%3ld%%) %9ld (%3ld%%) %9ld (%3ld%%)\n", names[x], nleag[x], tot[x], own[x], 100 * own[x] / tot[x],
           wkend[x], 100 * wkend[x] / tot[x], other[x], 100 * other[x] / tot[x]);
    O += own[x]; W += wkend[x]; T += tot[x];
  }
  printf("%-10s %5s %6ld %8ld (%3ld%%) %9ld (%3ld%%) %9ld (%3ld%%)\n", "TOTAL", "", T, O, 100 * O / T, W, 100 * W / T, T - O - W, 100 * (T - O - W) / T);
  static const char* WD[7] = { "lun", "mar", "mie", "jue", "vie", "sab", "dom" };
  printf("fechas por dia:   "); for (int w = 0; w < 7; w++) printf(" %s %ld", WD[w], hist[w]); printf("\n");
  printf("partidos por dia: "); for (int w = 0; w < 7; w++) printf(" %s %ld", WD[w], mhist[w]); printf("\n");
  int mx = 0, md = 0, over = 0;
  for (int d = 0; d < 365; d++) { if (g_plan[d] > mx) { mx = g_plan[d]; md = d; } if (g_plan[d] > 792) over++; }
  printf("el dia mas cargado: %d (%s) con %d partidos de 792; %d dia(s) por encima\n", md, WD[wday(md)], mx, over);
  if (nolist) { printf("FAIL: %d liga(s) sin calendario\n", nolist); fails++; }
  if (over) { printf("FAIL: %d dia(s) por encima de los ids del juego\n", over); fails++; }
  if (iznear) { printf("FAIL: %d fecha(s) interzonal(es) a menos de 3 dias de una fecha de zona\n", iznear); fails++; }
  if (minpct && 100 * (O + W) / T < minpct) { printf("FAIL: %ld%% en sus dias o fin de semana, menos de %d%%\n", 100 * (O + W) / T, minpct); fails++; }
  printf(fails ? "%d FAILURE(S)\n" : "all checks passed\n", fails);
  return fails ? 1 : 0;
}
