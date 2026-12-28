/* test_zpaint (prueba 6, 10/12/2026, the user: "colores en las tablas del ascenso según el formato real"): the strip of
   every place of every league with a `sline fl26_swiss_zpaint` line of a world file, as fl26swiss.c's own zpaint_at
   gives it, for the league's size in the world file (its `league` line's clubs=), in 2026 and in 2027.

     zig cc -O2 -fno-sanitize=undefined -w test_zpaint.c -o test_zpaint.exe
     test_zpaint.exe <fl26world.txt>

   One line a league and year: its places, each a letter (V green, A amber, R red, . blank). Exit code 1 when a line
   was refused or a league with a line has no size. */
#define FL26_RCAL_TEST
#include "fl26swiss.c"
#include <stdio.h>
#include <stdlib.h>

int rcal_test_today(void) { return 1; }
int rcal_test_invites(int k, uint16_t id) { (void)k; (void)id; return 0; }
int rcal_test_recday(uint16_t id) { (void)id; return -1; }
int rcal_test_dayload(int d) { (void)d; return 0; }
int rcal_test_round(uint16_t id) { (void)id; return 0; }

int main(int argc, char** argv)
{
  if (argc < 2) { printf("test_zpaint.exe <fl26world.txt>\n"); return 2; }
  FILE* f = fopen(argv[1], "rb");
  if (!f) { printf("no %s\n", argv[1]); return 2; }
  static int clubs[0x10000]; static char name[0x10000][64];
  static char line[65536];
  int lines = 0, fails = 0;
  while (fgets(line, sizeof line, f)) {
    if (!strncmp(line, "sline fl26_swiss_zpaint ", 24)) {
      static uint32_t v[256]; int n = 0; char* p = line + 24;
      for (char* e; n < 256; p = e) { unsigned long x = strtoul(p, &e, 10); if (e == p) break; v[n++] = (uint32_t)x; }
      int before = g_nzp;
      if (fl26_swiss_zpaint(v, n) == before) { printf("REFUSED: %s", line); fails++; }
      lines++;
    } else if (!strncmp(line, "league ", 7)) {
      unsigned id = (unsigned)atoi(line + 7);
      const char* p;
      if (id < 0x10000) {
        if ((p = strstr(line, " clubs="))) clubs[id] = atoi(p + 7);
        if ((p = strstr(line, " name="))) { snprintf(name[id], sizeof name[id], "%s", p + 6); name[id][strcspn(name[id], "\r\n")] = 0; }
      }
    }
  }
  fclose(f);
  static const char L[ZONE_N] = { 'B', 'N', 'T', 'V', 'A', 'R' };
  for (int k = 0; k < g_nzp; k++) {
    const zpaint_t* zp = &g_zp[k];
    int rows = clubs[zp->reg];
    if (rows < 1) { printf("reg %u: no size in the world file\n", (unsigned)zp->reg); fails++; continue; }
    for (int year = 2026; year <= 2027; year++) {
      if ((zp->y0 && year < zp->y0) || (zp->y1 && year > zp->y1)) continue;
      char s[80]; int z;
      for (int i = 0; i < rows && i < 79; i++) { s[i] = zpaint_at(zp->reg, (unsigned)i, (unsigned)rows, year, &z) && z >= 0 ? L[z] : '.'; s[i + 1] = 0; }
      printf("%4u %d %-45s %2d  %s\n", (unsigned)zp->reg, year, name[zp->reg], rows, s);
    }
  }
  printf("%d zpaint line(s); %s\n", lines, fails ? "FAILURES" : "all read");
  return fails ? 1 : 0;
}
