/* test_clpe (prueba 7, 10/12/2026, the user: "Perú: la Recopa es Cajamarca vs 'Albion' y la Copa de la Liga tiene
   TODOS los equipos 'Albion'"): the Copa de la Liga's lines of a world file (sline fl26_swiss_clgeo / clreal), read by
   fl26swiss.c's own parsers, must keep every team id whole. nissin's code kept them in 16 bits, and Peru's clubs have ids
   above 65535 in the CONMEBOL world: 74174 became 8638, a club that does not exist, shown by the game as "Albion".

     zig cc -O2 -fno-sanitize=undefined -w test_clpe.c -o test_clpe.exe
     test_clpe.exe <fl26world.txt>

   Checks: every clgeo club is found again by cl_geo_of with its own place on the line; every club of the real draw
   (clreal) is kept whole, sits where the line says, and is one of the clgeo clubs (a club of the Liga 1 / Liga 2).
   Exit code 1 on any failure. */
#define FL26_RCAL_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>

int rcal_test_today(void) { return 1; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }

static int read_vals(const char* p, uint32_t* v, int cap)
{
  int n = 0;
  for (char* e; n < cap; p = e) { unsigned long x = strtoul(p, &e, 10); if (e == p) break; v[n++] = (uint32_t)x; }
  return n;
}

int main(int argc, char** argv)
{
  if (argc < 2) { printf("test_clpe.exe <fl26world.txt>\n"); return 2; }
  FILE* f = fopen(argv[1], "rb");
  if (!f) { printf("no %s\n", argv[1]); return 2; }
  static char line[65536]; static uint32_t geo[4096], real[4096];
  int ngeo = 0, nreal = 0, fails = 0, big = 0;
  while (fgets(line, sizeof line, f)) {
    if (!strncmp(line, "sline fl26_swiss_clgeo ", 23)) {
      ngeo = read_vals(line + 23, geo, 4096);
      if (fl26_swiss_clgeo(geo, ngeo) <= 0) { printf("FAIL: clgeo refused\n"); fails++; }
    } else if (!strncmp(line, "sline fl26_swiss_clreal ", 24)) {
      nreal = read_vals(line + 24, real, 4096);
      if (fl26_swiss_clreal(real, nreal) <= 0) { printf("FAIL: clreal refused\n"); fails++; }
    }
  }
  fclose(f);
  if (!ngeo || !nreal) { printf("FAIL: the world has no clgeo / clreal line\n"); return 1; }
  for (int i = 0; i < (int)geo[0]; i++) {
    uint32_t tid = geo[1 + 2 * i], at = geo[2 + 2 * i];
    if (tid > 0xffff) big++;
    int got = cl_geo_of(tid << 14);
    if (got != (int)at) { printf("FAIL: clgeo club %u: place %d, the line says %u\n", tid, got, at); fails++; }
  }
  for (int i = 0; i < (int)real[1]; i++) {
    uint32_t tid = real[2 + 3 * i], g = real[3 + 3 * i], j = real[4 + 3 * i];
    if (tid > 0xffff) big++;
    if ((uint32_t)g_clreal.tid[i] != tid) { printf("FAIL: clreal club %u kept as %u\n", tid, (unsigned)g_clreal.tid[i]); fails++; }
    if (g_clreal.g[i] != g || g_clreal.j[i] != j) { printf("FAIL: clreal club %u in group %u seat %u, the line says %u %u\n", tid, g_clreal.g[i], g_clreal.j[i], g, j); fails++; }
    int in = 0;
    for (int k = 0; k < (int)geo[0]; k++) if (geo[1 + 2 * k] == tid) in = 1;
    if (!in) { printf("FAIL: clreal club %u is not a club of the Liga 1 / Liga 2 (clgeo)\n", tid); fails++; }
  }
  printf("clgeo %u club(s), clreal %u club(s) of the %u draw; %d id(s) above 65535\n", geo[0], real[1], real[0], big);
  if (fails) { printf("%d FAILURE(S)\n", fails); return 1; }
  printf("all checks passed\n");
  return 0;
}
