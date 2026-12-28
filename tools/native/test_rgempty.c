/* test_rgempty (lab 03/12/2026, in-game log of test 19): a Regional zone emptied at the 2027 New Year (rzfit) must stay empty.
   In the game the 36 zones left with no clubs kept their 2026 clubs: fl26chain's guard refuses an empty club list for a
   league of ours that holds clubs ("guard: refused an empty club list for 171 (it holds 4 clubs)", 108 times), so they
   were let in on day 41 and played those clubs again (Litoral Norte: zones of 3 and 4 next to the new 4-5-5-5).

     zig cc -O2 -fno-sanitize=undefined -w test_rgempty.c -o test_rgempty.exe -lkernel32
     test_rgempty.exe <fl26world.txt>

   The real fl26join.c over an image with the regulation records (+0x170 list, +0x308 count, +0x304 flag, +0x234 second
   list, +0x30c sizes) and set_clubs answered here as the game's (0x141522b50, measured: clear both lists and the two
   counts, add every non-null handle, the flag) with fl26chain's guard before it (an empty list for a league of ours
   that holds clubs: refused, nothing written, success reported). Every set of jline fl26_join_rzfit, its zones with
   the league lines' 2026 sizes:
     1. the New Year pass's write (rg_set_list, as regional_exchange's last loop): zones 1..K their new clubs, the
        others an empty list -- emptied as set_clubs would, though the guard refused;
     2. the game's season end writing the old clubs back (the mover), then the New Year door (rg_reapply): empty again;
     3. day 41's door: nothing left to write; the empty zones refused at the door (rzf_empty) and asleep for fl26swiss
        (fl26_join_asleep), the zones in use not;
   and a league of the game's given an empty list: the game's own write, nothing of ours.
   Exit code 1 on any failure. */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
static HMODULE sim_gmh(LPCSTR name) { (void)name; return 0; }
static FARPROC sim_gpa(HMODULE h, LPCSTR name) { (void)h; (void)name; return 0; }
#define GetModuleHandleA sim_gmh
#define GetProcAddress sim_gpa
#define DllMain DllMain_fl26join
#include "fl26join.c"
#undef GetModuleHandleA
#undef GetProcAddress

#define IMG_SIZE   0x3800000u
#define BLK_SIZE   0x400000u
#define REC_OFF    0x100000u
static unsigned char *IMG, *BLK, *OWNER;
static int fails = 0;
#define FAIL(...) do { printf("FAIL: " __VA_ARGS__); printf("\n"); fails++; } while (0)

static uint32_t W_REG[8192], W_RZ[4096], W_FT[64]; static int N_REG, N_RZ, N_FT;
static int CLUBS[2048];   /* the league lines' clubs= */
static int read_world(const char* path)
{
  FILE* f = fopen(path, "r");
  if (!f) return 0;
  static char line[65536];
  while (fgets(line, sizeof line, f)) {
    char name[64]; int off = 0; uint32_t* dst = 0; int* nd = 0; int cap = 0;
    unsigned lreg; char* cp;
    if (sscanf(line, "league %u", &lreg) == 1 && lreg < 2048 && (cp = strstr(line, " clubs=")) != 0) { CLUBS[lreg] = atoi(cp + 7); continue; }
    if (sscanf(line, "jline %63s %n", name, &off) != 1) continue;
    if (!strcmp(name, "fl26_join_regional")) { dst = W_REG; nd = &N_REG; cap = 8192; }
    else if (!strcmp(name, "fl26_join_rzones")) { dst = W_RZ; nd = &N_RZ; cap = 4096; }
    else if (!strcmp(name, "fl26_join_rzfit")) { dst = W_FT; nd = &N_FT; cap = 64; }
    if (!dst) continue;
    char* p = line + off; *nd = 0;
    while (*p && *nd < cap) { char* e; unsigned long v = strtoul(p, &e, 10); if (e == p) break; dst[(*nd)++] = (uint32_t)v; p = e; }
  }
  fclose(f);
  return N_REG > 0 && N_RZ > 0 && N_FT > 0;
}

/* ---- the game ---- */
static unsigned char* rec_of(uint16_t id)
{
  for (uint32_t i = 0; i < 600; i++) { unsigned char* r = BLK + REC_OFF + i * REG_STRIDE; if (*(uint16_t*)r == id) return r; }
  return 0;
}
static unsigned char* rec_new(uint16_t id)
{
  for (uint32_t i = 0; i < 600; i++) {
    unsigned char* r = BLK + REC_OFF + i * REG_STRIDE;
    if (!*(uint16_t*)r) {
      *(uint16_t*)r = id;
      for (int k = 0; k < 48; k++) { *(uint32_t*)(r + 0x170 + 4 * k) = 0xffffffffu; *(uint32_t*)(r + 0x234 + 4 * k) = 0xffffffffu; }
      return r;
    }
  }
  return 0;
}
static int rec_listed_n(const unsigned char* r) { int n = 0; while (n < 48 && *(const uint32_t*)(r + 0x170 + 4 * n) != 0xffffffffu) n++; return n; }
/* the game's write, as the original lays it down */
static void game_write(unsigned char* r, const uint32_t* h, int n, int flag)
{
  for (int k = 0; k < 48; k++) *(uint32_t*)(r + 0x170 + 4 * k) = 0xffffffffu;
  *(uint32_t*)(r + 0x308) &= 0xff80ffffu;
  int m = 0;
  for (int i = 0; i < n && m < 48; i++) {
    if (h[i] == 0xffffffffu) continue;
    *(uint32_t*)(r + 0x170 + 4 * m++) = h[i];
  }
  *(uint32_t*)(r + 0x308) = (*(uint32_t*)(r + 0x308) & 0xff80ffffu) | ((uint32_t)m << 16);
  *(uint32_t*)(r + 0x304) = (*(uint32_t*)(r + 0x304) & ~0x100u) | ((uint32_t)(flag & 1) << 8);
  for (int k = 0; k < 48; k++) *(uint32_t*)(r + 0x234 + 4 * k) = 0xffffffffu;
  *(uint32_t*)(r + 0x30c) &= 0xe03fffffu;
}
static int g_refused = 0, g_written = 0;
/* set_clubs 0x141522b50 with fl26chain's guard before it (the loader protects every league of ours) */
static char f_setclubs(uint64_t id, vec32_t* v, uint64_t flag)
{
  unsigned char* r = rec_of((uint16_t)id);
  int n = (int)(v->e - v->b);
  if (n == 0 && ours((uint16_t)id) && r && rec_listed_n(r) > 0) { g_refused++; return 1; }   /* guard: refused */
  if (!r) return 0;
  game_write(r, v->b, n, (int)flag);
  g_written++;
  return 1;
}
static void stub(uint32_t rva, void* fn) { unsigned char* p = IMG + rva; p[0] = 0xFF; p[1] = 0x25; *(uint32_t*)(p + 2) = 0; *(uint64_t*)(p + 6) = (uint64_t)(uintptr_t)fn; }
static void site(uint32_t rva, const char* bytes, int nb, uint32_t val) { memcpy(IMG + rva, bytes, (size_t)nb); *(uint32_t*)(IMG + rva + nb) = val; }
static int log_has(const char* what) { g_log[g_log_len < (int)sizeof g_log ? g_log_len : (int)sizeof g_log - 1] = 0; return strstr(g_log, what) != 0; }
static void log_flush(FILE* f) { if (g_log_len) fwrite(g_log, 1, (size_t)g_log_len, f); g_log_len = 0; }

/* the record's state: its list (n, handles) and the counts the game keeps */
static int rec_empty(const unsigned char* r)
{
  for (int k = 0; k < 48; k++) if (*(const uint32_t*)(r + 0x170 + 4 * k) != 0xffffffffu || *(const uint32_t*)(r + 0x234 + 4 * k) != 0xffffffffu) return 0;
  return ((*(const uint32_t*)(r + 0x308) >> 16) & 0x7f) == 0 && ((*(const uint32_t*)(r + 0x30c) >> 22) & 0x7f) == 0
         && ((*(const uint32_t*)(r + 0x304) >> 8) & 1) == 1;
}
static int rec_holds(const unsigned char* r, const uint32_t* h, int n)
{
  if (rec_listed_n(r) != n || (int)((*(const uint32_t*)(r + 0x308) >> 16) & 0x7f) != n) return 0;
  for (int i = 0; i < n; i++) if (*(const uint32_t*)(r + 0x170 + 4 * i) != h[i]) return 0;
  return 1;
}
static int find_g(uint16_t reg) { for (int g = 0; g < g_nrg; g++) if (g_rg[g].reg == reg) return g; return -1; }

int main(int argc, char** argv)
{
  if (argc < 2) { printf("usage: test_rgempty.exe <fl26world.txt>\n"); return 2; }
  if (!read_world(argv[1])) { printf("FAIL: %s has no fl26_join_regional / rzones / rzfit lines\n", argv[1]); return 1; }
  FILE* lf = fopen("test_rgempty.log", "w");
  IMG = (unsigned char*)VirtualAlloc(0, IMG_SIZE, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  BLK = (unsigned char*)VirtualAlloc(0, BLK_SIZE, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
  OWNER = (unsigned char*)calloc(1, 0x100);
  if (!IMG || !BLK || !OWNER) { printf("FAIL: memory\n"); return 1; }
  *(unsigned char**)(OWNER + 0x48) = BLK;
  *(unsigned char**)(IMG + OWNER_RVA) = OWNER;
  stub(SETCLUBS_RVA, (void*)f_setclubs);
  site(0x15435a9, "\x66\x42\x39\x9c\x2a", 5, REC_OFF);
  g_base = (uint64_t)(uintptr_t)IMG;
  fl26_join_regional(W_REG, N_REG);
  fl26_join_rzones(W_RZ, N_RZ);
  fl26_join_rzfit(W_FT, N_FT);
  log_flush(lf);
  if (g_nrzf != (int)W_FT[3]) FAIL("%d fit set(s) read, the line names %u", g_nrzf, W_FT[3]);

  /* every league of the pyramid ours (the loader's list), a record each */
  for (int g = 0; g < g_nrg && g_nids < MAX_IDS; g++) if (!(g_rg[g].flags & RGF_EXT)) g_ids[g_nids++] = g_rg[g].reg;
  uint32_t team = 1000;
  static uint32_t old[RG_MAX][48]; static int nold[RG_MAX];
  int zones = 0, used = 0, emptied = 0;
  static uint16_t zreg[RG_MAX]; static int zuse[RG_MAX]; int nz = 0;
  for (int f = 0; f < g_nrzf; f++) {
    int s = rzf_set_of(g_rzf_host[f]);
    if (s < 0) { FAIL("set of %u: not a fit set", g_rzf_host[f]); continue; }
    uint16_t zr[40]; int z = 0, N = 0;
    for (int q = 0; q < g_nrz && z < 40; q++) if (g_rz_set[q] == s) zr[z++] = g_rz_reg[q];
    uint32_t all[400];
    for (int j = 0; j < z; j++) {
      int g = find_g(zr[j]);
      unsigned char* r = rec_new(zr[j]);
      if (g < 0 || !r) { FAIL("zone %u: no league line / record", zr[j]); continue; }
      int c = CLUBS[zr[j]] > 0 && CLUBS[zr[j]] <= 48 ? CLUBS[zr[j]] : 3;
      nold[g] = c;
      for (int i = 0; i < c; i++) { old[g][i] = ((team++) << 14) | (uint32_t)(i + 1); all[N++] = old[g][i]; }
      game_write(r, old[g], c, 1);
      *(uint32_t*)(r + 0x30c) = (uint32_t)c | (3u << 22);
    }
    /* the 2027 split: K zones of 4-6, the rest none (rz_fit's counts; who goes where is test_rzgeo's) */
    int K = (N + g_rzf_max - 1) / g_rzf_max; if (K > z) K = z;
    while (K > 1 && N / K < g_rzf_min) K--;
    int at = 0;
    for (int j = 0; j < z; j++) {
      int g = find_g(zr[j]);
      if (g < 0) continue;
      int m = j < K ? N / K + (j < N % K) : 0;
      g_rgl_n[g] = m; memcpy(g_rgl_cl[g], all + at, sizeof(uint32_t) * (size_t)m); at += m;
      zreg[nz] = zr[j]; zuse[nz++] = m > 0; zones++; used += m > 0;
    }
  }
  printf("  %d fit set(s), %d zone(s): %d in use in 2027, %d empty\n", g_nrzf, zones, used, zones - used);

  /* 1. the New Year pass's write */
  g_refused = 0;
  for (int k = 0; k < nz; k++) {
    int g = find_g(zreg[k]);
    uint32_t lst[CAL_MAXCLUBS]; memcpy(lst, g_rgl_cl[g], sizeof(uint32_t) * (size_t)g_rgl_n[g]);
    rg_set_list(zreg[k], lst, g_rgl_n[g], "new year");
  }
  g_rgl_on = 1; g_rgl_pend = 1; g_rgl_season = 2026;
  int said = log_has("its empty list refused");
  log_flush(lf);
  for (int k = 0; k < nz; k++) {
    int g = find_g(zreg[k]); unsigned char* r = rec_of(zreg[k]);
    if (zuse[k] && !rec_holds(r, g_rgl_cl[g], g_rgl_n[g])) FAIL("New Year: zone %u does not hold its %d new club(s) (%d listed)", zreg[k], g_rgl_n[g], rec_listed_n(r));
    if (!zuse[k]) { if (!rec_empty(r)) FAIL("New Year: zone %u kept %d club(s) of 2026 after its empty list", zreg[k], rec_listed_n(r)); else emptied++; }
  }
  if (g_refused != zones - used) FAIL("the guard refused %d empty list(s), %d expected", g_refused, zones - used);
  if (zones > used && !said) FAIL("no log line for the refused empty lists");
  printf("  1. New Year: %d zone(s) given their clubs, %d empty list(s) refused by the guard, %d emptied in their record\n",
         used, g_refused, emptied);

  /* 2. the game's season end: its mover writes the old clubs back; then the New Year door */
  int back = 0;
  for (int k = 0; k < nz; k++) if (!zuse[k]) { int g = find_g(zreg[k]); game_write(rec_of(zreg[k]), old[g], nold[g], 1); back++; }
  g_refused = 0; emptied = 0;
  for (int k = 0; k < nz; k++) rg_reapply(zreg[k]);
  log_flush(lf);
  for (int k = 0; k < nz; k++) {
    int g = find_g(zreg[k]); unsigned char* r = rec_of(zreg[k]);
    if (zuse[k] && !rec_holds(r, g_rgl_cl[g], g_rgl_n[g])) FAIL("New Year door: zone %u lost its clubs", zreg[k]);
    if (!zuse[k]) { if (!rec_empty(r)) FAIL("New Year door: zone %u holds %d club(s) after the mover wrote 2026 back", zreg[k], rec_listed_n(r)); else emptied++; }
  }
  printf("  2. the mover wrote 2026 back in %d zone(s); the New Year door: %d emptied again (%d refused by the guard)\n", back, emptied, g_refused);

  /* 3. day 41's door */
  g_refused = 0; g_written = 0;
  for (int k = 0; k < nz; k++) rg_reapply(zreg[k]);
  int again = log_has("written again");
  log_flush(lf);
  if (again || g_written || g_refused) FAIL("day 41: the door wrote a list again (%d written, %d refused)", g_written, g_refused);
  int out = 0, in = 0;
  for (int k = 0; k < nz; k++) {
    int e = rzf_empty(zreg[k]), a = fl26_join_asleep(zreg[k]);
    if (zuse[k] && (e || a)) FAIL("day 41: zone %u is in use but refused at the door (%d) / asleep (%d)", zreg[k], e, a);
    if (!zuse[k] && !(e && a)) FAIL("day 41: zone %u has no clubs but is let in (rzf_empty %d, asleep %d)", zreg[k], e, a);
    out += !zuse[k] && e && a; in += zuse[k] && !e && !a;
  }
  printf("  3. day 41: nothing written again; %d empty zone(s) refused at the door and asleep, %d in use let in\n", out, in);

  /* a league of the game's (not ours) given an empty list: the game's own write, nothing of ours */
  {
    unsigned char* r = rec_new(1999);
    uint32_t h[3] = { (7001u << 14) | 1, (7002u << 14) | 2, (7003u << 14) | 3 };
    game_write(r, h, 3, 1);
    uint32_t none[1];
    g_refused = 0;
    rg_set_list(1999, none, 0, "new year");
    int ourline = log_has("its empty list refused");
    log_flush(lf);
    if (g_refused || !rec_empty(r) || ourline) FAIL("a league of the game's: refused %d, empty %d, our line %d", g_refused, rec_empty(r), ourline);
    else printf("  a league of the game's given an empty list: emptied by the game's own write, nothing of ours\n");
  }
  fclose(lf);
  printf(fails ? "%d FAILURE(S) -- see test_rgempty.log\n" : "all checks passed (fl26join's log in test_rgempty.log)\n", fails);
  return fails ? 1 : 0;
}
