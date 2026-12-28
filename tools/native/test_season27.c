/* test_season27 (lab 02/12/2026): the Liga Profesional in the 2027 format, season after season, through the real code
   of fl26swiss.c and fl26join.c over a game simulated in memory.

     zig cc -O2 -fno-sanitize=undefined -w test_season27.c test_season27_sw.c test_season27_jn.c -o test_season27.exe
     test_season27.exe <fl26world.txt> [seasons] [seed]

   The game: an image with the addresses the two modules read (records of the regulations, the match table, the live
   table, the grid of the fixture builder, the club records, set_clubs) answered by this file. What the game itself does
   is modelled the hard way: the live table is updated match by match over whatever rows it has (a club with no row
   gets nothing), the fixture comes from the grid the way the emitter reads it, the LPF table is emptied at the New Year
   (every other season: before fl26join's pass, as games_tick's comment says; the others: left for it), our hook before
   the game's day runs on only 7 match days of 10, the daily tick sometimes after the matches.
   Every season:
     - the world file's lines (sline fl26_swiss_l27 / ldates / lhalf, jline fl26_join_rprom) are read and given;
     - the fixture is built by l27_build from the league's list, read back from the grid: 30 matchdays of 15, each club
       once a matchday, every pair once and the clasico pairs twice (Apertura date k, Clausura date k, sides swapped),
       15 home matches each, 7 or 8 a half, never three home or away in a row; pairs kept from last season, a promoted
       club with the rival of a relegated one;
     - every day the user may open the Apertura's or the Clausura's table from the menu, the hub's / post-match table,
       another league's table, or nothing; the screen must show what it should (the choice until a match is played, else
       the half being played, all 30 rows always), and the live table must be the year's table whenever no view is on;
     - twice a season the table is broken on purpose (cut to 15 rows as in the 2026 career; a club twice): the guard must
       count it again before the next match day it runs on;
     - the New Year (a view left on), the way the game runs it (lab 02/12/2026, in-game log of test 10): the Primera Nacional's
       finals played (tcup 300 in one match, 302 in two legs; level ties to extra time and penalties) and read by
       fl26swiss's own tcup code from the world file's lines; the New Year list's teardown (fl26join's teardown_pre and
       its regional pass); the game's season end after it -- fl26join's split (mover_pre), the no-movement path keeping
       a league's list, the game's mover writing the old clubs back for what it is given (as it did in the game) --; the
       zones' doors (rg_reapply). It must move two down (the worst promedio and the annual table's last, fl26join's
       rule) and the two finals' winners up, the LPF thirty different clubs, the Primera Nacional 36 with the relegated
       in it and the promoted out of it, no club in two leagues, the next fixture over "2 down, 2 up".
       With fl26join.c before the fix the LPF kept its old thirty, as in the game.
   Plus the penalties answer of the results screens (restype_handler). Exit code 1 on any failure. */
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* fl26swiss.c (test_season27_sw.c) */
void sw_init(uint64_t base); int sw_absday(void); int sw_l27_build(void* ctx, uint16_t id); void sw_game_day(void);
int sw_view_on(void); int sw_view_hid(void); int sw_current(uint16_t reg); void sw_screen(void* self);
void sw_menu_choice(int half, uint16_t host, uint32_t comp); void sw_restype_setup(void* tramp, uint16_t cupreg);
uint32_t sw_restype(uint32_t id); void sw_log(FILE* f, int echo); int sw_log_has(const char* what); void sw_lhv_check(void);
int fl26_swiss_l27(const uint32_t* v, int n); int fl26_swiss_l27fx(const uint32_t* v, int n); int fl26_swiss_ldates(const uint32_t* v, int n);
int fl26_swiss_lhalf(const uint32_t* v, int n); int fl26_swiss_season_year(void);
/* fl26join.c (test_season27_jn.c) */
void jn_init(uint64_t base); void jn_exchange(const uint16_t* closed, int n, unsigned char* blk); void jn_log(FILE* f, int echo);
int jn_log_has(const char* what);
int fl26_join_regional(const uint32_t* v, int n); int fl26_join_rflags(const uint32_t* v, int n);
int fl26_join_rprom(const uint32_t* v, int n); void fl26_join_ext_snap(void);
int fl26_join_rzones(const uint32_t* v, int n); int fl26_join_rzgeo(const uint32_t* v, int n);
void jn_teardown(const uint16_t* ids, int n); int jn_mover(const uint16_t* ids, int n, uint16_t* out); void jn_door(uint16_t id);
void jn_door_pre(uint16_t id); int jn_slot(uint32_t h); void jn_set_slot(uint32_t h, int s);
int sw_tc_round(uint16_t reg, int r, int* from, int* d0, int* d1, int* legs, uint32_t* kind);
int sw_tc_draw(uint16_t reg, int year, uint32_t* A, uint32_t* B, uint32_t* sa, uint32_t* sb, int cap);
int fl26_swiss_tcup(const uint32_t* v, int n);
#ifdef FL26_DIAG_CAL
void sw_cal_diag(void); const char* sw_log_text(void);
#endif
/* lab 03/12/2026: the promedios page */
void sw_tick(void); void sw_prom_init(void); int sw_prom_hid(void); int sw_prom_red(void); const char* sw_prom_txt(int k, int c);
const unsigned char* sw_view_save(void);
int fl26_swiss_tcup(const uint32_t* v, int n);
int fl26_swiss_tcup_result_y(uint32_t reg, uint32_t tie, uint32_t year, uint32_t* win, uint32_t* lose);

#define IMG_SIZE   0x3800000u
#ifdef FL26_DIAG_CAL
#define BLK_SIZE   0x1000000u  /* DIAG cal: the calendar's 365 day lists, right before today (lay_day_size) */
#define TODAY_SIM  0xe00000u
#define CAL_SIM    (TODAY_SIM - 365u * 0x4144u)
#define USER_SIM   0xf00000u   /* the user's club */
#else
#define BLK_SIZE   0x800000u
#endif
#define REC_OFF    0x100000u
#define MATCH_OFF  0x200000u
#define MATCH_CAP  4000u
#ifndef TODAY_SIM
#define TODAY_SIM  0x600000u   /* past the match table (0x200000 + 4000 x 0x254 = 0x445f80) */
#endif
#define REC_STRIDE 0x314u
#define MSTRIDE    0x254u
#define LPF        30
static int Z1 = 11, Z2 = 49;                  /* the Primera Nacional's zones (FL_IDS z1 z2) */
static int PN1 = 300, PN2 = 302;             /* its finals (pn1 pn2) */
static uint16_t PO_REG[2] = { 332, 333 };   /* the play-offs (FL_IDS poa poc) */
static int HA = 1, HC = 2;                   /* the LPF's halves (ha hc; 11 / 12 in the world of all the countries) */
/* 08/12/2026 (the CONMEBOL world, nissin's #178 + the lab's Argentina): the ids of the world file under test, by name from the
   environment -- FL_IDS="z1=490 z2=491 pn1=597 pn2=607 poa=637 poc=638 ha=11 hc=12" -- else the 1.0 world's */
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
#define LPF_COMP   0x0001001eu

static unsigned char *IMG, *BLK, *OWNER;
static int g_day = 0, g_year = 2026;
int sim_day_of_year(void) { return g_day; }
static uint32_t rs = 20261202u;
static uint32_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 17; rs ^= rs << 5; return rs; }
static int fails = 0;
static FILE* g_logf;
#define FAIL(...) do { printf("FAIL (%d, day %d): ", g_year, g_day); printf(__VA_ARGS__); printf("\n"); fails++; } while (0)
static const int MONTH0[13] = { 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334, 365 };

/* ---- the world file ---- */
static uint32_t W_FX[1024]; static int N_FX;   /* 22/12/2026: a season's fixture given (l27fx) */
static uint32_t W_L27[64], W_LD[64], W_LH[4][16], W_PROM[400]; static int N_L27, N_LD, N_LH, NLH[4], N_PROM;
static uint32_t W_TC[2][64]; static int N_TC[2];   /* the Primera Nacional's finals: tcup 300 and 302 */
static uint32_t W_RZ[4096], W_RG[8192]; static int N_RZ, N_RG;   /* lab 02/12/2026: the zones kept even, by distance */
static uint32_t W_PO[2][128]; static int N_PO[2];  /* lab 03/12/2026: the LPF's play-offs, tcup 332 (Apertura) and 333 (Clausura) */
static int read_world(const char* path)
{
  FILE* f = fopen(path, "r");
  if (!f) return 0;
  static char line[65536];
  while (fgets(line, sizeof line, f)) {
    char name[64]; int off = 0;
    uint32_t* dst = 0; int* nd = 0; int cap = 0;
    if (sscanf(line, "sline %63s %n", name, &off) == 1 || sscanf(line, "jline %63s %n", name, &off) == 1) {
      unsigned a0 = 0, a1 = 0; sscanf(line + off, "%u %u", &a0, &a1);   /* 08/12/2026: the world of all the countries has others' */
      if (!strcmp(name, "fl26_swiss_l27")) { dst = W_L27; nd = &N_L27; cap = 64; }
      else if (!strcmp(name, "fl26_swiss_l27fx")) { dst = W_FX; nd = &N_FX; cap = 1024; }
      else if (!strcmp(name, "fl26_swiss_ldates") && a0 == LPF) { dst = W_LD; nd = &N_LD; cap = 64; }
      else if (!strcmp(name, "fl26_swiss_lhalf") && a1 == LPF && N_LH < 4) { dst = W_LH[N_LH]; nd = &NLH[N_LH]; cap = 16; N_LH++; }
      else if (!strcmp(name, "fl26_join_rprom")) { dst = W_PROM; nd = &N_PROM; cap = 400; }
      else if (!strcmp(name, "fl26_join_rzones")) { dst = W_RZ; nd = &N_RZ; cap = 4096; }
      else if (!strcmp(name, "fl26_join_rzgeo")) { dst = W_RG; nd = &N_RG; cap = 8192; }
      else if (!strcmp(name, "fl26_swiss_tcup") && (int)a0 == PN1) { dst = W_TC[0]; nd = &N_TC[0]; cap = 64; }
      else if (!strcmp(name, "fl26_swiss_tcup") && (int)a0 == PN2) { dst = W_TC[1]; nd = &N_TC[1]; cap = 64; }
      else if (!strcmp(name, "fl26_swiss_tcup") && a0 == PO_REG[0]) { dst = W_PO[0]; nd = &N_PO[0]; cap = 128; }
      else if (!strcmp(name, "fl26_swiss_tcup") && a0 == PO_REG[1]) { dst = W_PO[1]; nd = &N_PO[1]; cap = 128; }
      else if (!strcmp(name, "fl26_swiss_lzones")) { printf("FAIL: the world file still has the zones line\n"); fails++; }
    }
    if (!dst) continue;
    char* p = line + off; *nd = 0;
    while (*p && *nd < cap) { char* e; unsigned long v = strtoul(p, &e, 10); if (e == p) break; dst[(*nd)++] = (uint32_t)v; p = e; }
  }
  fclose(f);
  return N_L27 == 31 && N_LD == 32 && N_LH == 2 && N_PROM > 3 && N_TC[0] > 5 && N_TC[1] > 5;
}

/* ---- the game's memory ---- */
static unsigned char* rec_of(uint16_t id)
{
  for (uint32_t i = 0; i < 600; i++) { unsigned char* r = BLK + REC_OFF + i * REC_STRIDE; if (*(uint16_t*)r == id) return r; }
  return 0;
}
static unsigned char* rec_add(uint16_t id)
{
  for (uint32_t i = 0; i < 600; i++) { unsigned char* r = BLK + REC_OFF + i * REC_STRIDE; if (!*(uint16_t*)r) { *(uint16_t*)r = id; return r; } }
  return 0;
}
static void rec_set_list(unsigned char* r, const uint32_t* c, int n)
{
  for (int k = 0; k < n; k++) ((uint32_t*)(r + 0x170))[k] = c[k];
  ((uint32_t*)(r + 0x170))[n] = 0xffffffffu;
  *(uint32_t*)(r + 0x308) = (*(uint32_t*)(r + 0x308) & ~(0x7fu << 16)) | ((uint32_t)n << 16);
  *(uint32_t*)(r + 0x30c) = (*(uint32_t*)(r + 0x30c) & ~0x7fu) | (uint32_t)n;
}
static int rec_list(unsigned char* r, uint32_t* out)
{
  int n = 0;
  while (n < 48 && ((uint32_t*)(r + 0x170))[n] != 0xffffffffu) { out[n] = ((uint32_t*)(r + 0x170))[n]; n++; }
  return n;
}
static unsigned char TAB[8][0x400]; static uint16_t TABREG[8]; static int NTAB;
static unsigned char* tab_of(uint16_t id)
{
  for (int i = 0; i < NTAB; i++) if (TABREG[i] == id) return TAB[i];
  if (NTAB >= 8) return 0;
  TABREG[NTAB] = id; memset(TAB[NTAB], 0, 0x400); return TAB[NTAB++];
}
static uint32_t* tcount(unsigned char* t) { return (uint32_t*)(t + 0x3c0); }
static unsigned char* match_at(uint32_t i) { return BLK + MATCH_OFF + i * MSTRIDE; }

typedef struct { unsigned char *b, *e, *c; } vec_t;
typedef struct { uint32_t md, side; } cell_t;
static void* f_owner(void) { return OWNER; }
static void* f_findrec(void* blk, uint64_t id) { (void)blk; return rec_of((uint16_t)id); }
static unsigned char* f_table(uint64_t id) { return tab_of((uint16_t)id); }
static void f_grid(void* ctx)
{
  unsigned char* c = (unsigned char*)ctx;
  uint32_t legs = *(uint32_t*)(c + 0x3c), n = *(uint32_t*)(c + 0x40);
  vec_t* outer = (vec_t*)(c + 0x08);
  vec_t* L = (vec_t*)calloc(legs, sizeof(vec_t));
  outer->b = (unsigned char*)L; outer->e = outer->c = (unsigned char*)(L + legs);
  for (uint32_t l = 0; l < legs; l++) {
    vec_t* R = (vec_t*)calloc(n, sizeof(vec_t));
    L[l].b = (unsigned char*)R; L[l].e = L[l].c = (unsigned char*)(R + n);
    for (uint32_t i = 0; i < n; i++) {
      cell_t* C = (cell_t*)malloc(n * sizeof(cell_t));
      for (uint32_t j = 0; j < n; j++) { C[j].md = 0x37; C[j].side = 0; }
      R[i].b = (unsigned char*)C; R[i].e = R[i].c = (unsigned char*)(C + n);
    }
  }
}
static unsigned char* f_mrec(void* blk, uint64_t id)
{
  (void)blk;
  for (uint32_t i = 0; i < MATCH_CAP; i++) if (*(uint32_t*)match_at(i) == (uint32_t)id) return match_at(i);
  return 0;
}
static void f_setclubs(uint64_t id, uint32_t** v, uint64_t flag)
{
  (void)flag;
  unsigned char* r = rec_of((uint16_t)id);
  if (r) rec_set_list(r, v[0], (int)(v[1] - v[0]));
}
static unsigned char CLUBREC[512][0x690]; static uint32_t CLUBREC_T[512]; static int NCR;
static unsigned char* f_clubrec(void* blk, uint64_t h)
{
  (void)blk;
  uint32_t t = (uint32_t)h >> 14;
  for (int i = 0; i < NCR; i++) if (CLUBREC_T[i] == t) return CLUBREC[i];
  if (NCR >= 512) return 0;
  CLUBREC_T[NCR] = t; return CLUBREC[NCR++];
}
static void f_noop(void* self) { (void)self; }
static uint32_t g_restype_game = 1;                 /* what the game answers for a match of a non-knockout regulation */
static uint32_t f_restype_orig(uint32_t id) { (void)id; return g_restype_game; }

static void stub(uint32_t rva, void* fn) { unsigned char* p = IMG + rva; p[0] = 0xFF; p[1] = 0x25; *(uint32_t*)(p + 2) = 0; *(uint64_t*)(p + 6) = (uint64_t)(uintptr_t)fn; }
static void site(uint32_t rva, const char* op, int n, uint32_t v) { memcpy(IMG + rva, op, (size_t)n); *(uint32_t*)(IMG + rva + n) = v; }

/* ---- the cups' finals, as the game holds them (lab 02/12/2026, the real path of the promotion): the knockout round
   that 0x141579ee0(&reg, &kind) finds -- slots of 32 bytes from +4 (the two clubs, the legs' match ids as words, the
   tie's slot in bits 22-26 of the fourth dword), their count at +0x204 -- and the matches in the match table. The
   winner is read by fl26swiss's own tcup code (fl26_swiss_tcup_result_y over the world file's tcup lines), as
   fl26join asks it at New Year; the simulation only works it out again to check. ---- */
static uint32_t g_up[2];
static unsigned char KRND[2][0x210]; static uint16_t KREG[2]; static int g_krnd_on = 0;
#ifdef FL26_DIAG_CAL
static unsigned char POR[2][0x210];                    /* the play-offs' round under way, Apertura and Clausura */
static int g_po_on[2]; static uint32_t g_po_kind[2];
#endif
static unsigned char* f_fixfind(const uint16_t* reg, const uint32_t* kind)
{
#ifdef FL26_DIAG_CAL
  for (int h = 0; h < 2; h++) if (g_po_on[h] && *reg == PO_REG[h] && *kind == g_po_kind[h]) return POR[h];
#endif
  if (!g_krnd_on || *kind != 0x35) return 0;           /* the kind of a cup's last (here only) round */
  for (int i = 0; i < 2; i++) if (KREG[i] == *reg) return KRND[i];
  return 0;
}
static void kmatch(unsigned char* m, uint32_t id, uint16_t reg, uint32_t h, uint32_t a, int gh, int ga, int eh, int ea, int ph, int pa)
{
  memset(m, 0, MSTRIDE);
  *(uint32_t*)m = id; *(uint16_t*)(m + 4) = reg; m[7] = 0x40; *(uint16_t*)(m + 8) = (uint16_t)g_year;
  *(uint32_t*)(m + 0x14) = h; *(uint32_t*)(m + 0x18) = a;
  m[0x1c] = (unsigned char)gh; m[0x1d] = (unsigned char)eh; m[0x1e] = (unsigned char)ph;
  m[0x1f] = (unsigned char)ga; m[0x20] = (unsigned char)ea; m[0x21] = (unsigned char)pa;
}
/* a final between A (the better placed: at home in the one match, in the second leg) and B, played here; the winner by
   the cups' rule (goals with extra time over the tie, then the last match's shoot-out, else A). Level ties on purpose */
static const char* g_kwhy[2];
static uint32_t cup_final(int i, uint16_t reg, uint32_t A, uint32_t B, int legs)
{
  unsigned char* r = KRND[i]; memset(r, 0, sizeof KRND[i]); KREG[i] = reg;
  uint32_t* sl = (uint32_t*)(r + 4);
  uint32_t id1 = 61000u + 4u * (uint32_t)i, id2 = id1 + 1;
  sl[0] = legs == 2 ? B : A; sl[1] = legs == 2 ? A : B;
  ((uint16_t*)(sl + 2))[0] = (uint16_t)id1; ((uint16_t*)(sl + 2))[1] = legs == 2 ? (uint16_t)id2 : 0xffff;
  sl[3] = 0u << 22;
  *(uint32_t*)(r + 0x204) = 1;
  int lvl = rnd() % 3 == 0;                               /* a level tie one time in three: extra time, penalties */
  int gA, gB, eA = 0, eB = 0, pA = 0, pB = 0;
  if (legs == 1) {
    int a = (int)(rnd() % 4), b = lvl ? a : (int)(rnd() % 4);
    if (a == b) { eA = (int)(rnd() % 2); eB = lvl ? eA : (int)(rnd() % 2); }
    if (a + eA == b + eB) { pA = 3 + (int)(rnd() % 3); pB = rnd() % 5 == 0 ? pA : 3 + (int)(rnd() % 3); }
    kmatch(match_at(MATCH_CAP - 10 + 3 * i), id1, reg, A, B, a, b, eA, eB, pA, pB);
    gA = a + eA; gB = b + eB;
  } else {
    int b1 = (int)(rnd() % 4), a1 = (int)(rnd() % 4), a2 = (int)(rnd() % 4), b2 = (int)(rnd() % 4);
    if (lvl) b2 = a1 + a2 - b1 < 0 ? 0 : a1 + a2 - b1;
    if (a1 + a2 == b1 + b2) { eA = (int)(rnd() % 2); eB = lvl ? eA : (int)(rnd() % 2); }
    if (a1 + a2 + eA == b1 + b2 + eB) { pA = 3 + (int)(rnd() % 3); pB = rnd() % 5 == 0 ? pA : 3 + (int)(rnd() % 3); }
    kmatch(match_at(MATCH_CAP - 10 + 3 * i), id1, reg, B, A, b1, a1, 0, 0, 0, 0);
    kmatch(match_at(MATCH_CAP - 9 + 3 * i), id2, reg, A, B, a2, b2, eA, eB, pA, pB);
    gA = a1 + a2 + eA; gB = b1 + b2 + eB;
  }
  g_krnd_on = 1;
  g_kwhy[i] = gA != gB ? "on goals" : pA != pB ? "on penalties" : "level after penalties, to the better placed";
  if (gA != gB) return gA > gB ? A : B;
  if (pA != pB) return pA > pB ? A : B;
  return A;
}
HMODULE sim_gmh(LPCSTR name) { return name && !strcmp(name, "fl26swiss.dll") ? (HMODULE)(uintptr_t)0x5000 : 0; }
FARPROC sim_gpa(HMODULE h, LPCSTR name)
{
  if (h != (HMODULE)(uintptr_t)0x5000) return 0;
  if (!strcmp(name, "fl26_swiss_season_year")) return (FARPROC)(void*)fl26_swiss_season_year;
  if (!strcmp(name, "fl26_swiss_tcup_result_y")) return (FARPROC)(void*)fl26_swiss_tcup_result_y;
  return 0;
}

/* ---- the game's season end after the New Year teardown, as the game did it (lab 02/12/2026) ----
   has_season_table 0x141590750: a final table (every match of the season played).
   The no-movement path 0x141365ed0 (it re-lists the league's own list, 0x1415194d0): a league of ours keeps the list it
   holds (league 100 in in-game log of test 10, 11 and 49 in in-game log of test 11), but the LPF -- the game's own league, its table
   final -- is not let into the new season at all (in-game log of test 11: no enter_season(30), its fixture "asked with 0
   clubs"): modelled as the next season's LPF fixture asked with no clubs.
   The game's mover 0x141365110, for what fl26join's split leaves it: the league's clubs of the season just ended written
   back (in-game log of test 10: the LPF's old 30, the 2027 fixture "pairs from last season: 0 down, 0 up"; the zones' old 18,
   door(11) "the league held 18 club(s)"), and -- the worst case, not seen but not ruled out -- the slot byte of every
   club of that list set to the league's.
   Then the doors: a zone's (ours: rg_reapply), the LPF's (door_pre itself, as the builder calls it). */
static int g_final_on = 0, g_lpf_out = 0;
static char f_hastab(uint64_t id) { (void)id; return (char)g_final_on; }
static uint16_t g_relisted[16]; static int g_nrel = 0;
static void f_degen(void* ctx, uint16_t** v)
{
  (void)ctx;
  for (uint16_t* p = v[0]; p < v[1] && g_nrel < 16; p++) {
    g_relisted[g_nrel++] = *p;
    if (*p == LPF && g_final_on) g_lpf_out = 1;       /* the game's own league: no new season */
  }
}
#define SLOT_LPF 7                                     /* the leagues' slot bytes in this simulation */
#define SLOT_Z1  28
#define SLOT_Z2  49
static int slot_of_league(uint16_t id) { return id == LPF ? SLOT_LPF : id == Z1 ? SLOT_Z1 : SLOT_Z2; }

/* ---- the season ---- */
static int ld(int md) { return (int)W_LD[2 + md]; }        /* matchday md's day of the year */
static void set_day(int d) { g_day = d; *(uint16_t*)(BLK + TODAY_SIM) = (uint16_t)d; *(uint16_t*)(BLK + TODAY_SIM + 8) = (uint16_t)g_year; sw_absday(); }
static uint32_t g_nm = 0;                                /* match slots used */
static uint32_t g_next_id = 1;
typedef struct { int pl, w, d, l, hw, gf, ga, pts; } st_t;
static int same(uint32_t a, uint32_t b) { return (a >> 14) == (b >> 14); }
static void count_year(int r0, int r1, const uint32_t* cl, int n, st_t* st)
{
  memset(st, 0, sizeof(st_t) * (size_t)n);
  for (uint32_t i = 0; i < g_nm; i++) {
    unsigned char* m = match_at(i);
    if (*(uint16_t*)(m + 4) != LPF || *(uint16_t*)(m + 8) != g_year || !(m[7] & 0x40) || m[6] < r0 || m[6] > r1) continue;
    for (int z = 0; z < 2; z++) {
      uint32_t c = *(uint32_t*)(m + 0x14 + 4 * z); int a = z ? m[0x1f] : m[0x1c], b = z ? m[0x1c] : m[0x1f];
      for (int k = 0; k < n; k++) if (same(cl[k], c)) {
        st[k].pl++; st[k].gf += a; st[k].ga += b;
        if (a > b) { st[k].w++; st[k].pts += 3; if (!z) st[k].hw++; } else if (a == b) { st[k].d++; st[k].pts++; } else st[k].l++;
      }
    }
  }
}
/* the game: a result into the live table, over the rows it has */
static void row_add(unsigned char* row, int me, int them, int home)
{
  uint64_t v = 0;
  for (int b = 0; b < 6; b++) v |= (uint64_t)row[9 + b] << (8 * b);
  unsigned won = v & 63, lost = (v >> 6) & 63, drawn = (v >> 12) & 63, hwon = (v >> 18) & 63, gf = (v >> 24) & 0xfff, ga = (v >> 36) & 0xfff;
  if (me > them) { won++; if (home) hwon++; row[8] = (unsigned char)(row[8] + 3); } else if (me == them) { drawn++; row[8]++; } else lost++;
  gf += (unsigned)me; ga += (unsigned)them;
  v = (uint64_t)won | (uint64_t)lost << 6 | (uint64_t)drawn << 12 | (uint64_t)hwon << 18 | (uint64_t)gf << 24 | (uint64_t)ga << 36;
  for (int b = 0; b < 6; b++) row[9 + b] = (unsigned char)(v >> (8 * b));
  row[0x0f]++;
}
static void row_goals(const unsigned char* row, int* gf, int* ga)
{
  uint64_t v = 0;
  for (int b = 0; b < 6; b++) v |= (uint64_t)row[9 + b] << (8 * b);
  *gf = (int)((v >> 24) & 0xfff); *ga = (int)((v >> 36) & 0xfff);
}
static void game_sort(unsigned char* t)
{
  uint32_t n = *tcount(t);
  unsigned char tmp[20];
  for (uint32_t i = 1; i < n; i++)
    for (uint32_t j = i; j > 0; j--) {
      unsigned char *a = t + (j - 1) * 20, *b = t + j * 20;
      int fa, aa, fb, ab; row_goals(a, &fa, &aa); row_goals(b, &fb, &ab);
      if (b[8] < a[8] || (b[8] == a[8] && (fb - ab < fa - aa || (fb - ab == fa - aa && fb <= fa)))) break;
      memcpy(tmp, a, 20); memcpy(a, b, 20); memcpy(b, tmp, 20);
    }
  for (uint32_t k = 0; k < n; k++) *(uint32_t*)(t + k * 20 + 4) = k + 1;
}
static int game_play_day(void)
{
  int mo = 1; while (mo < 12 && g_day >= MONTH0[mo]) mo++;
  int dd = g_day - MONTH0[mo - 1] + 1, n = 0;
  unsigned char* t = tab_of(LPF);
  for (uint32_t i = 0; i < g_nm; i++) {
    unsigned char* m = match_at(i);
    if (*(uint16_t*)(m + 4) != LPF || *(uint16_t*)(m + 8) != g_year || m[10] != mo || m[11] != dd || (m[7] & 0x40)) continue;
    m[0x1c] = (unsigned char)(rnd() % 4); m[0x1f] = (unsigned char)(rnd() % 3); m[7] |= 0x40; n++;
    for (int z = 0; z < 2; z++) {
      uint32_t c = *(uint32_t*)(m + 0x14 + 4 * z);
      for (uint32_t k = 0; k < *tcount(t); k++)
        if (same(*(uint32_t*)(t + k * 20), c)) { row_add(t + k * 20, z ? m[0x1f] : m[0x1c], z ? m[0x1c] : m[0x1f], !z); break; }
    }
  }
  if (n) game_sort(t);
  return n;
}
static int has_matches(int d) { for (int md = 0; md < 30; md++) if (ld(md) == d) return 1; return 0; }

/* ---- the play-offs' draw (lab 03/12/2026, prueba14: the Apertura 2027's drew the places 1, 17, 9, 11, 5, 18 ... for
   1v16, 8v9, 4v13 ... -- a half's table source gave the n-th club not yet in the round, the 12th was left out): on the
   tcup's fill day, the first round's clubs as fl26swiss's tc_source picks them, each source 0x70000000 | half << 8 | place
   against the simulation's own table of that half (the LPF's matches of rounds 0-14 / 15-29, points, goal difference,
   goals): the drawn club must be the one of that place (or one level with it on all three). ---- */
static int g_fill[2] = { -1, -1 };
static void rank_order(const st_t* st, int n, int* ord)
{
  for (int k = 0; k < n; k++) ord[k] = k;
  for (int i = 1; i < n; i++)
    for (int j = i; j > 0; j--) {
      int x = ord[j - 1], y = ord[j];
      if (st[y].pts < st[x].pts || (st[y].pts == st[x].pts && (st[y].gf - st[y].ga < st[x].gf - st[x].ga ||
          (st[y].gf - st[y].ga == st[x].gf - st[x].ga && st[y].gf <= st[x].gf)))) break;
      ord[j - 1] = y; ord[j] = x;
    }
}
static void check_draw(int h)
{
  uint16_t reg = PO_REG[h];
  uint32_t A[16], B[16], sa[16], sb[16];
  int n = sw_tc_draw(reg, g_year, A, B, sa, sb, 16);
  if (n <= 0) { FAIL("tcup %u: no first round to draw (%d)", reg, n); return; }
  uint32_t list[48]; int nl = rec_list(rec_of(LPF), list);
  st_t st[48]; count_year(h ? 15 : 0, h ? 29 : 14, list, nl, st);
  int ord[48]; rank_order(st, nl, ord);
  char asked[200], got[200]; int qa = 0, qg = 0, bad = 0, pairs = 0;
  for (int k = 0; k < n; k++)
    for (int z = 0; z < 2; z++) {
      uint32_t s = z ? sb[k] : sa[k], x = z ? B[k] : A[k];
      if ((s & 0xf0000000u) != 0x70000000u || (int)((s >> 8) & 0xff) != (h ? HC : HA)) continue;
      int pos = (int)(s & 0xff), at = -1;
      for (int i = 0; i < nl; i++) if (x && same(list[ord[i]], x)) at = i + 1;
      const st_t* w = pos >= 1 && pos <= nl ? &st[ord[pos - 1]] : 0;
      const st_t* g = at > 0 ? &st[ord[at - 1]] : 0;
      int ok = w && g && g->pts == w->pts && g->gf - g->ga == w->gf - w->ga && g->gf == w->gf;
      if (!ok) {
        bad++;
        FAIL("tcup %u tie %d: the %d%s of the %s drawn as %u, the club %s (%d pts) -- not the club of that place (%d pts)", reg, k + 1, pos,
             pos == 1 ? "st" : pos == 2 ? "nd" : pos == 3 ? "rd" : "th", h ? "Clausura" : "Apertura", x >> 14,
             at > 0 ? "placed" : "not in the table", g ? g->pts : -1, w ? w->pts : -1);
      }
      qa += snprintf(asked + qa, sizeof asked - (size_t)qa, "%s%d", qa ? "," : "", pos);
      qg += snprintf(got + qg, sizeof got - (size_t)qg, "%s%d", qg ? "," : "", at);
      pairs++;
    }
  if (pairs != 16) FAIL("tcup %u: %d half-table places in the first round, not 16", reg, pairs);
  printf("  play-off draw %d %s (tcup %u): places asked %s -> drawn %s%s\n", g_year, h ? "Clausura" : "Apertura", reg, asked, got,
         bad ? " -- WRONG" : " -- ok");
}

#ifdef FL26_DIAG_CAL
/* ---- DIAG cal (lab 03/12/2026): the LPF's play-offs for the user's club, as the game holds them -- tcup 332 (the
   Apertura's) and 333 (the Clausura's) from the world file's lines: each round drawn on its window's first day (a
   knockout round of 8 >> r ties that 0x141579ee0 finds, the user's tie in it), its matches in the match table, in the
   day lists of their day (the calendar, right before today) and the user's in the user's day schedule; played on their
   day, the user's club through to the next round six times in ten. The season's league matches are in the day lists
   too. fl26swiss's DIAG cal runs after every game day (daychk_handler's place) and must tell, on every day from a
   draw to the user's match, that match (its record, the day lists that hold it, the Calendario's two checks, the
   schedule's days) once, nothing of another club's match, nothing on any other day -- and change nothing of the game.
   Its own random numbers: the rest of the simulation runs as it does without it. ---- */
#define DAYSZ_SIM 0x4144u
static uint32_t prs = 20261203u;
static uint32_t prnd(void) { prs ^= prs << 13; prs ^= prs >> 17; prs ^= prs << 5; return prs; }
static uint32_t g_user;
static int g_po_r[2], g_po_alive[2], g_po_from[2], g_po_d1[2], g_po_us[2], g_po_out[2], g_po_days, g_po_lines, g_po_on_said;
static int same_h(uint32_t a, uint32_t b) { return (a >> 14) == (b >> 14); }
static unsigned char* cal_day(int d) { return BLK + CAL_SIM + (size_t)d * DAYSZ_SIM; }
static void cal_add(int d, uint32_t id) { unsigned char* day = cal_day(d); uint16_t* c = (uint16_t*)(day + 0x40b0); ((uint32_t*)day)[(*c)++] = id; }
static unsigned char* sched_at(int d) { return BLK + TODAY_SIM + 0x14 + (size_t)d * 16; }
static void sched_set(int d, uint32_t id, uint16_t reg, uint32_t kind)
{
  unsigned char* e = sched_at(d);
  *(uint16_t*)e = (uint16_t)id; *(uint16_t*)(e + 2) = reg; *(uint32_t*)(e + 4) = kind; *(uint32_t*)(e + 8) = 2; *(uint32_t*)(e + 12) = g_user;
}
static int doy(const unsigned char* m) { return MONTH0[m[10] - 1] + m[11] - 1; }
static unsigned char* po_rec(int h, int r, int s, int l) { return match_at(MATCH_CAP - 100 + 32 * h + (16 - (16 >> r) + s) * 2 + l); }
/* the New Year: the day lists and the schedule emptied, the season's league matches put in, a club for the user */
static void po_season(void)
{
  for (int d = 0; d < 365; d++) {
    unsigned char* day = cal_day(d);
    for (int i = 0; i < 0x102c; i++) ((uint32_t*)day)[i] = 0xffff;
    *(uint16_t*)(day + 0x40b0) = 0;
    memset(sched_at(d), 0, 16); *(uint16_t*)sched_at(d) = 0xffff;
  }
  uint32_t list[48]; int n = rec_list(rec_of(LPF), list);
  g_user = list[prnd() % (uint32_t)n];
  *(uint32_t*)(BLK + USER_SIM) = g_user; *(uint32_t*)(BLK + TODAY_SIM + 0x10) = g_user;   /* the schedule is the user's */
  for (uint32_t i = 0; i < g_nm; i++) {
    unsigned char* m = match_at(i);
    if (*(uint16_t*)(m + 4) != LPF || *(uint16_t*)(m + 8) != g_year) continue;
    cal_add(doy(m), *(uint32_t*)m);
    if (same_h(*(uint32_t*)(m + 0x14), g_user) || same_h(*(uint32_t*)(m + 0x18), g_user)) sched_set(doy(m), *(uint32_t*)m, LPF, m[6]);
  }
  for (int h = 0; h < 2; h++) { g_po_on[h] = 0; g_po_r[h] = -1; g_po_alive[h] = 1; g_po_out[h] = -1; }
  g_po_days = g_po_lines = 0;
}
static void po_draw(int h, int r)
{
  int from, d0, d1, legs; uint32_t kind;
  if (!sw_tc_round(PO_REG[h], r, &from, &d0, &d1, &legs, &kind)) return;
  uint32_t list[48], oth[48]; int n = rec_list(rec_of(LPF), list), no = 0;
  for (int k = 0; k < n; k++) if (!same_h(list[k], g_user)) oth[no++] = list[k];
  for (int k = no - 1; k > 0; k--) { int j = (int)(prnd() % (uint32_t)(k + 1)); uint32_t t = oth[k]; oth[k] = oth[j]; oth[j] = t; }
  int ks = 8 >> r, us = (int)(prnd() % (uint32_t)ks), o = 0;
  unsigned char* rnd = POR[h]; memset(rnd, 0, sizeof POR[h]);
  for (int s = 0; s < ks; s++) {
    uint32_t a = s == us ? g_user : oth[o++], b = oth[o++];
    if (s == us && prnd() % 2) { uint32_t t = a; a = b; b = t; }
    uint32_t* sl = (uint32_t*)(rnd + 4 + 32 * s);
    sl[0] = a; sl[1] = b; sl[3] = (uint32_t)s << 22;
    for (int l = 0; l < 2; l++) ((uint16_t*)(sl + 2))[l] = 0xffff;
    for (int l = 0; l < (legs == 2 ? 2 : 1); l++) {
      unsigned char* m = po_rec(h, r, s, l);
      uint32_t id = 50000u + 100u * (uint32_t)h + (uint32_t)((16 - (16 >> r) + s) * 2 + l);
      int dd = l ? d1 : d0, mo = 1; while (mo < 12 && dd >= MONTH0[mo]) mo++;
      memset(m, 0, MSTRIDE);
      *(uint32_t*)m = id; *(uint16_t*)(m + 4) = PO_REG[h]; m[6] = (unsigned char)kind; m[7] = 0x20;
      *(uint16_t*)(m + 8) = (uint16_t)g_year; m[10] = (unsigned char)mo; m[11] = (unsigned char)(dd - MONTH0[mo - 1] + 1);
      *(uint32_t*)(m + 0x14) = l ? b : a; *(uint32_t*)(m + 0x18) = l ? a : b;
      ((uint16_t*)(sl + 2))[l] = (uint16_t)id;
      cal_add(dd, id);
      if (s == us) sched_set(dd, id, PO_REG[h], kind);
    }
  }
  *(uint32_t*)(rnd + 0x204) = (uint32_t)ks;
  g_po_on[h] = 1; g_po_r[h] = r; g_po_kind[h] = kind; g_po_from[h] = from; g_po_d1[h] = d1; g_po_us[h] = us;
}
/* the user's matches still to come in the round under way (what DIAG cal must tell today) */
static int po_pending(unsigned char** out)
{
  int n = 0;
  for (int h = 0; h < 2; h++) {
    if (!g_po_on[h] || g_day < g_po_from[h] || g_day > g_po_d1[h]) continue;
    const uint16_t* w = (const uint16_t*)(POR[h] + 4 + 32 * g_po_us[h] + 8);
    for (int l = 0; l < 2; l++) {
      if (w[l] == 0xffff) continue;
      unsigned char* m = po_rec(h, g_po_r[h], g_po_us[h], l);
      if (*(uint32_t*)m == w[l] && !(m[7] & 0x40)) out[n++] = m;
    }
  }
  return n;
}
static int occurs(const char* t, const char* s) { int k = 0; for (const char* p = t; (p = strstr(p, s)); p++) k++; return k; }
static void po_day(int d)
{
  for (int h = 0; h < 2; h++) {
    int from, d0, d1, legs; uint32_t kind;
    if (g_po_alive[h] && sw_tc_round(PO_REG[h], g_po_r[h] + 1, &from, &d0, &d1, &legs, &kind) && d == from) po_draw(h, g_po_r[h] + 1);
    if (!g_po_on[h]) continue;
    for (int s = 0; s < (8 >> g_po_r[h]); s++)
      for (int l = 0; l < 2; l++) {
        unsigned char* m = po_rec(h, g_po_r[h], s, l);
        if (((uint16_t*)(POR[h] + 4 + 32 * s + 8))[l] != (uint16_t)*(uint32_t*)m || *(uint16_t*)(m + 4) != PO_REG[h]) continue;
        if (doy(m) != d || (m[7] & 0x40)) continue;
        m[7] |= 0x40; m[0x1c] = (unsigned char)(prnd() % 4); m[0x1f] = (unsigned char)(prnd() % 4);
      }
    if (d == g_po_d1[h] && g_po_alive[h]) {
      int nr = 0, f, a0, a1, lg; uint32_t k; while (sw_tc_round(PO_REG[h], nr, &f, &a0, &a1, &lg, &k)) nr++;
      if (prnd() % 10 >= 6) { g_po_alive[h] = 0; g_po_out[h] = g_po_r[h] + 1; }
      else if (g_po_r[h] == nr - 1) { g_po_alive[h] = 0; g_po_out[h] = 0; }
    }
  }
  unsigned char* pend[4]; int np = po_pending(pend);
  static unsigned char* snap; static unsigned char porb[2][0x210];
  if (!snap) snap = (unsigned char*)malloc(BLK_SIZE);
  if (np) { memcpy(snap, BLK, BLK_SIZE); memcpy(porb, POR, sizeof POR); }
  sw_log(g_logf, 1);                                   /* the day's lines so far, out: DIAG cal's alone after */
  sw_cal_diag();
  const char* L = sw_log_text();
  if (np && (memcmp(snap, BLK, BLK_SIZE) || memcmp(porb, POR, sizeof POR))) FAIL("DIAG cal changed the game's data");
  int on = occurs(L, "DIAG cal -- on: the Calendario's checks found/found, the team lookup found");
  if (on != !g_po_on_said) FAIL("DIAG cal's \"on\" line %d time(s) (%s)", on, g_po_on_said ? "after the first day" : "the first day");
  g_po_on_said = 1;
  int lines = occurs(L, "DIAG cal -- day ");
  if (!np) { if (lines) FAIL("DIAG cal told %d line(s) with no match of the user's to come in a play-off round", lines); return; }
  char want[400];
  for (int i = 0; i < np; i++) {
    unsigned char* m = pend[i]; int md = doy(m);
    snprintf(want, sizeof want, "fl26swiss: DIAG cal -- day %d: play-off match %u, reg %u kind %#x, %08x v %08x, dated %02d/%02d/%d (day %d), "
             "in the day lists of day(s) %d\n", d, *(uint32_t*)m, (unsigned)*(uint16_t*)(m + 4), (unsigned)m[6], *(uint32_t*)(m + 0x14),
             *(uint32_t*)(m + 0x18), m[11], m[10], g_year, md, md);
    if (!strstr(L, want)) FAIL("DIAG cal: no line \"%.*s\"", (int)strlen(want) - 1, want);
    snprintf(want, sizeof want, "fl26swiss: DIAG cal -- day %d: play-off match %u: the Calendario's checks: club 1, date 1; "
             "the user's schedule (owner the user): day(s) %d\n", d, *(uint32_t*)m, md);
    if (!strstr(L, want)) FAIL("DIAG cal: no line \"%.*s\"", (int)strlen(want) - 1, want);
  }
  int po = occurs(L, "play-off match "), ctl = occurs(L, ": control match ") + occurs(L, ": no control (");
  if (po != 2 * np) FAIL("DIAG cal told %d play-off line(s), not %d (the user's %d match(es) to come)", po, 2 * np, np);
  if (ctl < 1 || ctl > 2) FAIL("DIAG cal told %d control line(s)", ctl);
  g_po_days++; g_po_lines += lines;
}
#endif

/* the fixture: built by l27_build, read back from the grid as the emitter does, checked, written into the match table */
static uint32_t g_pa[15], g_pb[15]; static int g_have_pairs = 0;     /* last season's clasico pairs (handles) */
static int build_season(uint32_t* list, int n, const uint32_t* down, const uint32_t* up)
{
  static unsigned char ctx[0x100];
  memset(ctx, 0, sizeof ctx);
  vec_t* cv = (vec_t*)(ctx + 0x20);
  cv->b = (unsigned char*)list; cv->e = cv->c = (unsigned char*)(list + n);
  *(uint32_t*)(ctx + 0x40) = (uint32_t)n;
  int r = sw_l27_build(ctx, LPF);
  if (r != 1) { FAIL("l27_build answered %d", r); return 0; }
  if (*(uint32_t*)(ctx + 0x38) != 30 || *(uint32_t*)(ctx + 0x3c) != 2) { FAIL("matchdays %u legs %u", *(uint32_t*)(ctx + 0x38), *(uint32_t*)(ctx + 0x3c)); return 0; }
  vec_t* L = (vec_t*)*(unsigned char**)(ctx + 0x08);
  int home[30][15], away[30][15], cnt[30] = { 0 }, bad = 0;
  int both[30][30]; memset(both, 0, sizeof both);
  int legmd[2][30][30];
  for (int l = 0; l < 2; l++)
    for (int i = 0; i < n; i++)
      for (int j = 0; j < n; j++) {
        cell_t* x = (cell_t*)((vec_t*)L[l].b)[i].b + j; cell_t* y = (cell_t*)((vec_t*)L[l].b)[j].b + i;
        legmd[l][i][j] = (int)x->md;
        if (i >= j) continue;
        if (x->md == 0x37 && y->md == 0x37) continue;
        if (x->md != y->md || x->side == y->side || x->md >= 30) { bad++; continue; }
        if ((int)x->md / 15 != l) { bad++; continue; }
        int md = (int)x->md, h = x->side == 0 ? i : j, a = x->side == 0 ? j : i;
        if (cnt[md] >= 15) { bad++; continue; }
        home[md][cnt[md]] = h; away[md][cnt[md]] = a; cnt[md]++;
        both[i][j]++;
      }
  if (bad) FAIL("%d grid cell(s) not consistent", bad);
  int given = N_FX == 902 && (int)W_FX[1] == g_year;                 /* the season given: match by match as the file has it */
  int shape = N_FX == 902 && (int)W_FX[1] <= g_year;                 /* 25/12/2026: and the later ones in its shape, one clasico a date */
  if (given) {
    int hit = 0;
    for (int q = 0; q < 450; q++)
      for (int k = 0; k < cnt[q / 15]; k++) hit += list[home[q / 15][k]] >> 14 == W_FX[2 + 2 * q] && list[away[q / 15][k]] >> 14 == W_FX[3 + 2 * q];
    if (hit != 450) FAIL("%d of the 450 matches of the given fixture", hit);
    printf("  %d: the world file's fixture, %d of 450 matches on their date and ground\n", g_year, hit);
  }
  int total = 0;
  for (int md = 0; md < 30; md++) {
    total += cnt[md];
    int seen[30] = { 0 };
    for (int k = 0; k < cnt[md]; k++) { seen[home[md][k]]++; seen[away[md][k]]++; }
    for (int c = 0; c < n; c++) if (seen[c] != 1) { FAIL("matchday %d: club %u plays %d times", md + 1, list[c] >> 14, seen[c]); break; }
  }
  if (total != 450) FAIL("%d matches, not 450", total);
  /* pairs: every pair once, the clasico pairs twice (both legs) */
  int pa[15], pb[15], np = 0, k0 = -1;
  for (int i = 0; i < n; i++)
    for (int j = i + 1; j < n; j++) {
      if (both[i][j] == 0) FAIL("%u and %u never meet", list[i] >> 14, list[j] >> 14);
      if (both[i][j] == 2) {
        if (np < 15) { pa[np] = i; pb[np] = j; np++; }
        int m0 = legmd[0][i][j], m1 = legmd[1][i][j];
        if (k0 < 0) k0 = m0;
        if (shape ? m1 != 15 + m0 : m0 != k0 || m1 != 15 + k0) FAIL("clasico %u-%u on matchdays %d and %d (the others on %d and %d)", list[i] >> 14, list[j] >> 14, m0 + 1, m1 + 1, k0 + 1, k0 + 16);
        uint32_t s0 = ((cell_t*)((vec_t*)L[0].b)[i].b)[j].side, s1 = ((cell_t*)((vec_t*)L[1].b)[i].b)[j].side;
        if (s0 == s1) FAIL("clasico %u-%u: the same home club in both halves", list[i] >> 14, list[j] >> 14);
      }
      if (both[i][j] > 2) FAIL("%u and %u meet %d times", list[i] >> 14, list[j] >> 14, both[i][j]);
    }
  if (np != 15) FAIL("%d clasico pairs", np);
  if (shape) {
    int on[15] = { 0 };
    for (int p = 0; p < np; p++) on[legmd[0][pa[p]][pb[p]] % 15]++;
    for (int d = 0; d < 15; d++) if (on[d] != 1) FAIL("date %d of the Apertura: %d clasico(s), not one", d + 1, on[d]);
  }
  int deg[30] = { 0 };
  for (int p = 0; p < np; p++) { deg[pa[p]]++; deg[pb[p]]++; }
  for (int c = 0; c < n; c++) if (deg[c] != 1) { FAIL("club %u in %d clasico pairs", list[c] >> 14, deg[c]); break; }
  /* home and away */
  int worst = 0;
  for (int c = 0; c < n; c++) {
    int h = 0, hh[2] = { 0 }, run = 0, last = -1;
    for (int md = 0; md < 30; md++)
      for (int k = 0; k < cnt[md]; k++)
        if (home[md][k] == c || away[md][k] == c) {
          int ish = home[md][k] == c;
          h += ish; hh[md / 15] += ish;
          run = ish == last ? run + 1 : 1; last = ish; if (run > worst) worst = run;
        }
    if (h != 15 || hh[0] < 7 || hh[0] > 8 || hh[1] < 7 || hh[1] > 8) FAIL("club %u: %d home (%d + %d)", list[c] >> 14, h, hh[0], hh[1]);
  }
  if (worst > (shape ? 3 : 2)) FAIL("a club three home or three away in a row (%d)", worst);
  /* the pairs against last season's */
  int kept = 0, inherited = 0, newpair = 0;
  if (g_have_pairs) {
    for (int p = 0; p < np; p++) {
      uint32_t a = list[pa[p]], b = list[pb[p]];
      int was = 0, a_up = 0, b_up = 0;
      for (int q = 0; q < 15; q++) if ((same(g_pa[q], a) && same(g_pb[q], b)) || (same(g_pa[q], b) && same(g_pb[q], a))) was = 1;
      for (int u = 0; u < 2; u++) { a_up |= same(up[u], a); b_up |= same(up[u], b); }
      if (was) { kept++; continue; }
      if (a_up && b_up) { newpair++; continue; }
      if (a_up || b_up) {                         /* the other one's old rival went down */
        uint32_t stay = a_up ? b : a, rival = 0;
        for (int q = 0; q < 15; q++) { if (same(g_pa[q], stay)) rival = g_pb[q]; if (same(g_pb[q], stay)) rival = g_pa[q]; }
        if (same(rival, down[0]) || same(rival, down[1])) { inherited++; continue; }
      }
      FAIL("the pair %u-%u: neither last season's nor a promoted club with a relegated one's rival", a >> 14, b >> 14);
    }
  }
  for (int p = 0; p < 15; p++) { g_pa[p] = list[pa[p]]; g_pb[p] = list[pb[p]]; }
  g_have_pairs = 1;
  {   /* the seasons before last: gone from the match table (the slots used again, older matches never counted) */
    uint32_t w = 0;
    for (uint32_t i = 0; i < g_nm; i++)
      if (*(uint16_t*)(match_at(i) + 8) + 1 >= g_year) { if (w != i) memcpy(match_at(w), match_at(i), MSTRIDE); w++; }
    for (uint32_t i = w; i < g_nm; i++) *(uint32_t*)match_at(i) = 0xffffffffu;
    g_nm = w;
  }
  /* into the match table, dated by the world file's dates */
  for (int md = 0; md < 30; md++)
    for (int k = 0; k < cnt[md]; k++) {
      if (g_nm >= MATCH_CAP - 16) { FAIL("match table full"); return 0; }
      unsigned char* m = match_at(g_nm++);
      memset(m, 0, MSTRIDE);
      *(uint32_t*)m = g_next_id++; *(uint16_t*)(m + 4) = LPF; m[6] = (unsigned char)md; *(uint16_t*)(m + 8) = (uint16_t)g_year;
      int d = ld(md), mo = 1; while (mo < 12 && d >= MONTH0[mo]) mo++;
      m[10] = (unsigned char)mo; m[11] = (unsigned char)(d - MONTH0[mo - 1] + 1);
      *(uint32_t*)(m + 0x14) = list[home[md][k]]; *(uint32_t*)(m + 0x18) = list[away[md][k]];
    }
  if (shape) printf("  %d: fixture of %d matches on 30 matchdays, one clasico a date, longest home/away run %d", g_year, total, worst);
  else printf("  %d: fixture of %d matches on 30 matchdays, the clasicos on date %d of each half, longest home/away run %d",
         g_year, total, k0 + 1, worst);
  if (g_year > 2026) printf("; pairs: %d kept, %d inherited, %d new", kept, inherited, newpair);
  printf("\n");
  /* the game: the table's rows, every club at nil */
  unsigned char* t = tab_of(LPF);
  memset(t, 0, 0x400);
  for (int c = 0; c < n; c++) { *(uint32_t*)(t + c * 20) = list[c]; *(uint32_t*)(t + c * 20 + 4) = (uint32_t)c + 1; }
  *tcount(t) = (uint32_t)n;
  return 1;
}

/* the live table: every club once, never cut; the year's table when no view is on */
static int g_broken = 0, g_repaired = 0, g_settled = 0;
static void check_table(const char* when)
{
  unsigned char* t = tab_of(LPF);
  uint32_t list[48]; int n = rec_list(rec_of(LPF), list);
  uint32_t rows = *tcount(t);
  if (!rows || g_broken) return;
  if (rows != (uint32_t)n) { FAIL("%s: the live table has %u rows for %d clubs", when, rows, n); g_broken = 2; return; }
  for (int k = 0; k < n; k++) {
    int in = 0;
    for (uint32_t j = 0; j < rows; j++) in += same(*(uint32_t*)(t + j * 20), list[k]);
    if (in != 1) { FAIL("%s: club %u in %d rows", when, list[k] >> 14, in); g_broken = 2; return; }
  }
  if (sw_view_on()) return;
  st_t st[48]; count_year(0, 255, list, n, st);
  for (int k = 0; k < n; k++)
    for (uint32_t j = 0; j < rows; j++)
      if (same(*(uint32_t*)(t + j * 20), list[k])) {
        int gf, ga; row_goals(t + j * 20, &gf, &ga);
        if (t[j * 20 + 0x0f] != st[k].pl || t[j * 20 + 8] != st[k].pts || gf != st[k].gf || ga != st[k].ga) {
          FAIL("%s: club %u: the table says %d played %d points, the matches %d and %d", when, list[k] >> 14, t[j * 20 + 0x0f], t[j * 20 + 8], st[k].pl, st[k].pts);
          g_broken = 2; return;
        }
      }
}
static int current_half(int d)                     /* lh_current, worked out here: 1 Apertura, 2 Clausura, -1 none */
{
  int best = -1;
  if (d >= ld(0) && d <= ld(14) + 7) best = HA;
  if (d >= ld(15) && d <= ld(29) + 7) best = HC;
  return best;
}
static unsigned char SELF_LPF[0x100], SELF_OTHER[0x100];
static void screen(unsigned char* self, int expect, const char* what)
{
  sw_screen(self);
  int got = sw_view_hid();
  if (g_broken) return;
  if (got != expect) FAIL("%s: the screen shows %s, not %s", what, got == HA ? "the Apertura" : got == HC ? "the Clausura" : got == 60 ? "the promedios" : "the annual table",
                          expect == HA ? "the Apertura" : expect == HC ? "the Clausura" : expect == 60 ? "the promedios" : "the annual table");
}

/* ---- the promedios page (lab 03/12/2026, the user: "una pagina Promedios en la Informacion de competicion de la LPF")
   -- the seasons of the promedio as this file keeps them: the world's (2024, 2025) and every season played here, the
   points and matches of the year's table. The page must show the league's clubs (all, once) by promedio over this
   season and the two before -- exact fractions, level ones by the annual table (the better placed first), clubs with
   no match yet last --, its cells' texts so, and the strip on the worst only; at the year's end its marked club is
   the one fl26join sends down by promedio. ---- */
static uint32_t ph_t[600]; static int ph_y[600], ph_p[600], ph_j[600]; static int nph = 0;
static int g_proms = 0, g_prom_ties = 0;
static uint32_t g_page_red = 0; static int g_tie_made = 0;                    /* the club the page marked at the year's end */
static uint32_t g_final[48]; static int g_nfinal = 0;   /* the year's table at its end, its order */
/* the year's rows (the real ones under a view): sp/sj the three seasons' points and matches, ys/yh a season's points
   and whether the club was in the league then (this season: always), pos the page's place, from 0 */
static void prom_calc(const unsigned char* rows, int n, long long* sp, long long* sj, int (*ys)[3], int (*yh)[3], int* pos)
{
  for (int k = 0; k < n; k++) {
    uint32_t id = *(const uint32_t*)(rows + k * 20) >> 14;
    sp[k] = rows[k * 20 + 8]; sj[k] = rows[k * 20 + 0x0f];
    ys[k][0] = ys[k][1] = 0; yh[k][0] = yh[k][1] = 0; ys[k][2] = rows[k * 20 + 8]; yh[k][2] = 1;
    for (int q = 0; q < nph; q++)
      if (ph_t[q] == id && ph_y[q] >= g_year - 2 && ph_y[q] < g_year) {
        sp[k] += ph_p[q]; sj[k] += ph_j[q]; ys[k][ph_y[q] - (g_year - 2)] = ph_p[q]; yh[k][ph_y[q] - (g_year - 2)] = 1;
      }
  }
  for (int k = 0; k < n; k++) {                    /* a club's place: how many come before it */
    pos[k] = 0;
    for (int j = 0; j < n; j++) {
      if (j == k) continue;
      int before;
      if ((sj[j] > 0) != (sj[k] > 0)) before = sj[j] > 0;
      else if (sj[j] == 0 || sp[j] * sj[k] == sp[k] * sj[j]) before = j < k;
      else before = sp[j] * sj[k] > sp[k] * sj[j];
      pos[k] += before;
    }
  }
}
static void prom_text(long long p, long long j, char* out)   /* three decimals, half up, a comma */
{
  if (!j) { strcpy(out, "-"); return; }
  long long q = p * 1000 / j, r = p * 1000 % j;
  if (2 * r >= j) q++;
  sprintf(out, "%lld,%03lld", q / 1000, q % 1000);
}
static void prom_page(const char* what)
{
  sw_menu_choice(sw_prom_hid(), LPF, LPF_COMP);
  sw_screen(SELF_LPF);
  if (g_broken) return;
  if (sw_view_hid() != sw_prom_hid()) { FAIL("%s: the screen shows %d, not the promedios", what, sw_view_hid()); return; }
  const unsigned char* sv = sw_view_save();
  unsigned char* t = tab_of(LPF);
  int n = (int)*tcount(t);
  if (!sv || n < 2 || n > 48) { FAIL("%s: no saved rows (%d)", what, n); return; }
  static long long sp[48], sj[48]; static int ys[48][3], yh[48][3], pos[48];
  prom_calc(sv, n, sp, sj, ys, yh, pos);
  int red = -1, bad = 0;
  for (int k = 0; k < n; k++) {
    const unsigned char* row = t + pos[k] * 20;
    if (!same(*(const uint32_t*)row, *(const uint32_t*)(sv + k * 20))) { if (!bad++) FAIL("%s: place %d is club %u, not %u", what, pos[k] + 1, *(const uint32_t*)row >> 14, *(const uint32_t*)(sv + k * 20) >> 14); continue; }
    if (*(const uint32_t*)(row + 4) != (uint32_t)pos[k] + 1) { if (!bad++) FAIL("%s: row %d says place %u", what, pos[k], *(const uint32_t*)(row + 4)); }
    char want[6][16];
    prom_text(sp[k], sj[k], want[0]);
    sprintf(want[1], "%lld", sj[k]);
    for (int y = 0; y < 3; y++) { if (yh[k][y]) sprintf(want[2 + y], "%d", ys[k][y]); else want[2 + y][0] = 0; }
    sprintf(want[5], "%lld", sp[k]);
    for (int c = 0; c < 6; c++)
      if (strcmp(sw_prom_txt(pos[k], c), want[c])) { if (!bad++) FAIL("%s: club %u, cell %d says \"%s\", not \"%s\"", what, *(const uint32_t*)row >> 14, c, sw_prom_txt(pos[k], c), want[c]); }
    if (sj[k] && (red < 0 || pos[k] > pos[red])) red = k;
  }
  for (int k = 0; k < n; k++)                       /* level promedios side by side */
    for (int j = 0; j < n; j++)
      if (pos[j] == pos[k] + 1 && sj[k] && sj[j] && sp[k] * sj[j] == sp[j] * sj[k]) g_prom_ties++;
  int rp = red >= 0 ? pos[red] : -1;
  if (sw_prom_red() != rp) FAIL("%s: the strip marks place %d, not %d", what, sw_prom_red() + 1, rp + 1);
  g_page_red = red >= 0 ? *(const uint32_t*)(sv + red * 20) : 0;
  g_nfinal = n;
  for (int k = 0; k < n; k++) g_final[k] = *(const uint32_t*)(sv + k * 20);
  g_proms++;
}
/* lab 03/12/2026: a tie made on purpose (the first season, its last day) -- a club placed above the worst promedio is
   given, in its 2025 season (the world's line, given to fl26join again), the points and matches that put its promedio
   level with the worst's: the worse placed of the two must be the one marked and sent down (fl26join's rule before
   03/12/2026 sent the better placed). 0: no club could be made level */
static int prom_tie(char* said, size_t cap)
{
  const unsigned char* sv = sw_view_save();
  unsigned char* rows = sv ? (unsigned char*)sv : tab_of(LPF);
  int n = (int)*tcount(tab_of(LPF));
  static long long sp[48], sj[48]; static int ys[48][3], yh[48][3], pos[48];
  prom_calc(rows, n, sp, sj, ys, yh, pos);
  int w = -1;
  for (int k = 0; k < n; k++) if (sj[k] && (w < 0 || pos[k] > pos[w])) w = k;
  if (w < 1) return 0;
  long long a = sp[w], b = sj[w], g = a, h = b;
  while (h) { long long r = g % h; g = h; h = r; }
  if (g > 1) { a /= g; b /= g; }
  for (int x = w - 1; x >= 0; x--) {                /* the nearest above it with a 2025 season */
    uint32_t id = *(const uint32_t*)(rows + x * 20) >> 14;
    int q25 = -1, wq = -1;
    for (int q = 0; q < nph; q++) if (ph_t[q] == id && ph_y[q] == 2025) q25 = q;
    for (int i = 0; i < (int)W_PROM[2] && 3 + 4 * i + 3 < N_PROM; i++) if (W_PROM[3 + 4 * i] == id && W_PROM[4 + 4 * i] == 2025) wq = i;
    if (q25 < 0 || wq < 0) continue;
    long long op = sp[x] - ph_p[q25], oj = sj[x] - ph_j[q25];
    for (long long m = 1; m < 400; m++) {
      long long nj = m * b - oj, np = m * a - op;
      if (nj < 1 || nj > 60 || np < 0 || np > 3 * nj) continue;
      ph_p[q25] = (int)np; ph_j[q25] = (int)nj;
      W_PROM[5 + 4 * wq] = (uint32_t)np; W_PROM[6 + 4 * wq] = (uint32_t)nj;
      fl26_join_rprom(W_PROM, N_PROM);
      snprintf(said, cap, "club %u (place %d) given %lld points in %lld matches for 2025: %lld/%lld, level with club %u (place %d, %lld/%lld)",
               id, x + 1, np, nj, op + np, oj + nj, *(const uint32_t*)(rows + w * 20) >> 14, w + 1, sp[w], sj[w]);
      return 1;
    }
  }
  return 0;
}

int main(int argc, char** argv)
{
  setvbuf(stdout, NULL, _IONBF, 0);
  Z1 = fl_id("z1", Z1); Z2 = fl_id("z2", Z2); PN1 = fl_id("pn1", PN1); PN2 = fl_id("pn2", PN2);
  PO_REG[0] = (uint16_t)fl_id("poa", PO_REG[0]); PO_REG[1] = (uint16_t)fl_id("poc", PO_REG[1]); HA = fl_id("ha", HA); HC = fl_id("hc", HC);
  if (argc < 2 || !read_world(argv[1])) { printf("FAIL: usage test_season27 <fl26world.txt> [seasons] [seed] (l27 %d ldates %d lhalf %d rprom %d)\n", N_L27, N_LD, N_LH, N_PROM); return 1; }
  int seasons = argc > 2 ? atoi(argv[2]) : 4;
  if (argc > 3) rs = (uint32_t)strtoul(argv[3], 0, 10);
  g_logf = fopen("test_season27.log", "w");
  remove("fl26join-promedios.txt");
  IMG = (unsigned char*)VirtualAlloc(0, IMG_SIZE, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  BLK = (unsigned char*)VirtualAlloc(0, BLK_SIZE, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
  OWNER = (unsigned char*)calloc(1, 0x100);
  if (!IMG || !BLK || !OWNER) { printf("FAIL: memory\n"); return 1; }
  *(unsigned char**)(OWNER + 0x48) = BLK;
  *(unsigned char**)(IMG + 0x3705e10) = OWNER;                       /* fl26join: the owner pointer */
  stub(0x14b6a60, (void*)f_owner);                                   /* fl26swiss: the owner function */
  stub(0x14bc860, (void*)f_findrec);
  stub(0x1579b90, (void*)f_table);
  stub(0x13f30f0, (void*)f_grid);
  stub(0x14bb280, (void*)f_mrec);
  stub(0x1522b50, (void*)f_setclubs);
  stub(0x14bca80, (void*)f_clubrec);
  stub(0xaeda10, (void*)f_noop);                                     /* the league table screen's own setup */
  stub(0x1590750, (void*)f_hastab);                                  /* fl26join's split: has_season_table */
  stub(0x1365ed0, (void*)f_degen);                                   /* fl26join's split: the no-movement path */
  stub(0x1579ee0, (void*)f_fixfind);                                 /* fl26swiss's knockouts: a cup's round */
  stub(0x14bc560, (void*)f_mrec);                                    /* ... and their match lookup (MATCH_RVA) */
  site(0x13146e8, "\x48\x8d\x88", 3, MATCH_OFF);
  site(0x131471b, "\x81\xff", 2, MATCH_CAP);
  site(0x0aed7b0, "\x44\x0f\xb7\x89", 4, TODAY_SIM);
  site(0x15435a9, "\x66\x42\x39\x9c\x2a", 5, REC_OFF);
#ifdef FL26_DIAG_CAL
  site(0x0aed7b8, "\x48\x81\xc1", 3, CAL_SIM);                    /* the calendar's day lists */
  site(0x0ac8fe3, "\x48\x8d\x8e", 3, USER_SIM);                   /* the user's club */
  memcpy(IMG + 0x1350347, "\x44\x89\x24\x83", 4);                  /* ... of dword ids */
#endif
  for (uint32_t i = 0; i < MATCH_CAP; i++) *(uint32_t*)match_at(i) = 0xffffffffu;
  sw_init((uint64_t)(uintptr_t)IMG); jn_init((uint64_t)(uintptr_t)IMG);

  /* the world file's lines, as the loader hands them */
  if (fl26_swiss_l27(W_L27, N_L27) != 1) FAIL("fl26_swiss_l27 refused the world file's line");
  if (N_FX && fl26_swiss_l27fx(W_FX, N_FX) != 1) FAIL("fl26_swiss_l27fx refused the world file's line");
  if (fl26_swiss_ldates(W_LD, N_LD) != 1) FAIL("fl26_swiss_ldates refused the line");
  for (int h = 0; h < N_LH; h++) fl26_swiss_lhalf(W_LH[h], NLH[h]);
  if (W_LD[1] != 30 || ld(0) != 23 || ld(14) != 128 || ld(15) != 184 || ld(29) != 310) FAIL("the dates are not the 2027 calendar's");   /* prueba 3: the game's day from 0 (were 2 days late) */
  printf("world file: %d clasico pairs, %u dates (%d..%d, %d..%d), halves %u..%u and %u..%u, %d promedio rows\n", (N_L27 - 1) / 2,
         W_LD[1], ld(0), ld(14), ld(15), ld(29), W_LH[0][2], W_LH[0][3], W_LH[1][2], W_LH[1][3], (int)W_PROM[2]);
  {   /* the pyramid: the LPF (a league of the game's) and the Primera Nacional's two zones, the finals that send two up */
    uint32_t g[] = { 3, LPF, 1, 0, 0, 0, 255, Z1, 2, 0, 0, 0, 28, Z2, 2, 0, 0, 0, 49, 0, 0, 2, PN1, 0, 1, 0, PN2, 0, 1, 0, 0 };
    fl26_join_regional(g, (int)(sizeof g / sizeof g[0]));
    uint32_t fl[] = { LPF, 4, Z1, 16, Z2, 16 };
    fl26_join_rflags(fl, 6);
    fl26_join_rprom(W_PROM, N_PROM);
    sw_prom_init();                                /* the promedios page: its seasons from fl26join */
    for (int i = 0; i < (int)W_PROM[2] && 3 + 4 * i + 3 < N_PROM; i++) { ph_t[nph] = W_PROM[3 + 4 * i]; ph_y[nph] = (int)W_PROM[4 + 4 * i]; ph_p[nph] = (int)W_PROM[5 + 4 * i]; ph_j[nph] = (int)W_PROM[6 + 4 * i]; nph++; }
    if (N_RZ) fl26_join_rzones(W_RZ, N_RZ);       /* the world's sets: the Primera Nacional's (11, 49) is the one here */
    if (N_RG) fl26_join_rzgeo(W_RG, N_RG);
  }
  /* the clubs */
  uint32_t hrow = 1;
  uint32_t lpf[48]; int nl = 30;
  for (int k = 0; k < 30; k++) lpf[k] = W_L27[1 + k] << 14 | hrow++;
  for (int i = 29; i > 0; i--) { int j = (int)(rnd() % (uint32_t)(i + 1)); uint32_t t = lpf[i]; lpf[i] = lpf[j]; lpf[j] = t; }
  uint32_t z1[48], z2[48]; int n1 = 18, n2 = 18;
  for (int k = 0; k < 18; k++) { z1[k] = (6001u + k) << 14 | hrow++; z2[k] = (6101u + k) << 14 | hrow++; }
  unsigned char* rl = rec_add(LPF); rec_set_list(rl, lpf, nl); *(uint32_t*)(rl + 0x80) = LPF_COMP;
  rec_set_list(rec_add(Z1), z1, n1); rec_set_list(rec_add(Z2), z2, n2);
  *(uint16_t*)(rl + 0x7e) = 0xffff; *(uint16_t*)(rec_of(Z1) + 0x7e) = 0xffff; *(uint16_t*)(rec_of(Z2) + 0x7e) = 0xffff;   /* no league below */
  for (int k = 0; k < nl; k++) jn_set_slot(lpf[k], SLOT_LPF);                /* the clubs' league slot bytes */
  for (int k = 0; k < n1; k++) jn_set_slot(z1[k], SLOT_Z1);
  for (int k = 0; k < n2; k++) jn_set_slot(z2[k], SLOT_Z2);
  if (jn_slot(lpf[0]) != SLOT_LPF || jn_slot(z2[0]) != SLOT_Z2) FAIL("the slot bytes do not read back (%d, %d)", jn_slot(lpf[0]), jn_slot(z2[0]));
  *(uint16_t*)(SELF_LPF + 0xa8) = LPF; *(uint16_t*)(SELF_OTHER + 0xa8) = Z1;

  /* the penalties on the results screens: a level match of a tcup of ours decided on penalties */
  {
    sw_restype_setup((void*)f_restype_orig, 59);
    unsigned char* m;
    m = match_at(MATCH_CAP - 1); memset(m, 0, MSTRIDE); *(uint32_t*)m = 60001; *(uint16_t*)(m + 4) = 59; m[0x1c] = 2; m[0x1f] = 2; m[0x1e] = 5; m[0x21] = 4;
    m = match_at(MATCH_CAP - 2); memset(m, 0, MSTRIDE); *(uint32_t*)m = 60002; *(uint16_t*)(m + 4) = 59; m[0x1c] = 1; m[0x1f] = 1; m[0x1d] = 1;
    m = match_at(MATCH_CAP - 3); memset(m, 0, MSTRIDE); *(uint32_t*)m = 60003; *(uint16_t*)(m + 4) = 59; m[0x1c] = 3; m[0x1f] = 1;
    m = match_at(MATCH_CAP - 4); memset(m, 0, MSTRIDE); *(uint32_t*)m = 60004; *(uint16_t*)(m + 4) = LPF; m[0x1c] = 0; m[0x1f] = 0; m[0x1e] = 4; m[0x21] = 3;
    uint32_t a = sw_restype(60001), b = sw_restype(60002), c = sw_restype(60003), d = sw_restype(60004);
    g_restype_game = 0; uint32_t e = sw_restype(60001); g_restype_game = 5; uint32_t f = sw_restype(60004); g_restype_game = 1;
    if (a != 5 || b != 3 || c != 1 || d != 1 || e != 0 || f != 5)
      FAIL("penalties answer: cup 2-2 (5-4 pens) %u, cup 1-1 a.e.t. %u, cup 3-1 %u, league 0-0 with shoot-out bytes %u, not played %u, a knockout's own 5 %u", a, b, c, d, e, f);
    else printf("results screens: a Copa match decided on penalties reads 5 (penalties), after extra time 3, in 90 minutes 1; a league match, an unplayed one and the game's own answers untouched -- ok\n");
    sw_log(g_logf, 1);
  }
  /* the Primera Nacional's two finals, the world file's own lines (after the penalties check: it sets fl26swiss's
     knockouts to the Copa alone) */
  if (fl26_swiss_tcup(W_TC[0], N_TC[0]) != 2 || fl26_swiss_tcup(W_TC[1], N_TC[1]) != 3) FAIL("fl26swiss refused the world file's tcup 300/302 lines");
  if (N_PO[0] < 6 || N_PO[1] < 6) FAIL("the world file has no tcup 332/333 line (the LPF's play-offs)");
  else if (fl26_swiss_tcup(W_PO[0], N_PO[0]) != 4 || fl26_swiss_tcup(W_PO[1], N_PO[1]) != 5) FAIL("fl26swiss refused the world file's tcup 332/333 lines");
  else {
    int f0, a0, b0, l0, f1, a1, b1, l1; uint32_t k0, k1;
    sw_tc_round(PO_REG[0], 0, &f0, &a0, &b0, &l0, &k0); sw_tc_round(PO_REG[1], 0, &f1, &a1, &b1, &l1, &k1);
    printf("the play-offs of the world file: %u drawn on day %d, its first round on day %d (kind %#x); %u on day %d, day %d (kind %#x)\n",
           PO_REG[0], f0, a0, k0, PO_REG[1], f1, a1, k1);
    g_fill[0] = f0; g_fill[1] = f1;
  }
  sw_log(g_logf, 1);

  uint32_t down[2] = { 0, 0 }, up[2] = { 0, 0 };
  for (int s = 0; s < seasons; s++) {
    g_year = 2026 + s;
    *(uint16_t*)(rec_of(LPF) + 0x2fc) = 0xffff;       /* as in the game: in no season while its fixture is built (sider.log: "season 65535") */
    *(uint16_t*)(rec_of(Z1) + 0x2fc) = (uint16_t)g_year; *(uint16_t*)(rec_of(Z2) + 0x2fc) = (uint16_t)g_year;
    set_day(0);
    g_final_on = 0;                                   /* a new season: no final table yet */
    nl = rec_list(rec_of(LPF), lpf);
    if (g_lpf_out) { FAIL("the LPF was not let into the %d season (sent down the no-movement path with its table final): its fixture asked with no clubs", g_year); nl = 0; g_lpf_out = 0; }
    if (!build_season(lpf, nl, down, up)) break;
    *(uint16_t*)(rec_of(LPF) + 0x2fc) = (uint16_t)g_year;
    if (s > 0 && !sw_log_has("pairs from last season: 2 down, 2 up"))
      FAIL("the %d fixture was not built over two down and two up (fl26swiss's lpf27 line in test_season27.log)", g_year);
    sw_log(g_logf, 1); jn_log(g_logf, 1);
#ifdef FL26_DIAG_CAL
    po_season();
#endif
    int stops = 0, skipped = 0, views = 0, posts = 0, others = 0, prechoices = 0;
    int b1 = ld(4) + 1, b2 = ld(20) + 2;              /* the breakages: a cut to 15 rows, a club twice */
    for (int d = 0; d < 365; d++) {
      set_day(d);
      int has = has_matches(d), stop = has || rnd() % 4 == 0, tick_after = rnd() % 5 == 0;
      if (!tick_after && d >= 1) sw_tick();        /* games_tick: the view's time, fl26join's copy (lhv_snap) */
      int guard = 0;
      if (has && stop) {
        if (rnd() % 10 < 7) { sw_game_day(); guard = 1; } else skipped++;
        if (rnd() % 6 == 0) { sw_menu_choice(rnd() % 2 ? HA : HC, LPF, LPF_COMP); sw_screen(SELF_LPF); prechoices++; }
      }
      if (guard && g_broken == 1) {                   /* the guard (or the view's own check) has run since the breakage */
        g_broken = 0; check_table("after the guard");
        if (!g_broken) g_repaired++;
      }
      int played = has ? game_play_day() : 0;
      (void)played;
      if (d == g_fill[0] || d == g_fill[1]) check_draw(d == g_fill[1]);
#ifdef FL26_DIAG_CAL
      po_day(d);
#endif
      if (tick_after && d >= 1) sw_tick();
      if (d == b1 || d == b2) {
        unsigned char* t = tab_of(LPF);
        if (d == b1) *tcount(t) = 15;                 /* the 2026 career's table */
        else memcpy(t + 7 * 20, t + 3 * 20, 4);       /* a club twice, another missing */
        g_broken = 1;
      }
      if (stop) {
        stops++;
        uint32_t a = rnd() % 12;
        if (a <= 2) { sw_menu_choice(HA, LPF, LPF_COMP); screen(SELF_LPF, HA, "the menu's Apertura"); views++; }
        else if (a <= 4) { sw_menu_choice(HC, LPF, LPF_COMP); screen(SELF_LPF, HC, "the menu's Clausura"); views++; }
        else if (a == 5) { sw_menu_choice(-1, 0, LPF_COMP); screen(SELF_LPF, -1, "the menu's annual table"); views++; }
        else if (a <= 7) {                             /* the hub's / post-match table: the choice holds only until a match */
          posts++;
          sw_screen(SELF_LPF);
          int got = sw_view_hid(), cur = current_half(d);
          if (!g_broken && has && got != cur) FAIL("the post-match table shows half %d, not the one being played (%d)", got, cur);
        }
        else if (a == 8) { screen(SELF_OTHER, -1, "another league's table"); others++; }
        else if (a == 9) { prom_page("the menu's promedios"); views++; }
      }
      check_table(stop ? "after the user" : "the day's end");
      if (d == 364) {                                  /* the year's last day: the Clausura's view left on */
        g_page_red = 0; g_nfinal = 0;
        if (s == 0) {                                  /* a tie at the bottom of the promedios, made */
          prom_page("the promedios before the tie");
          char said[240] = "";
          if (prom_tie(said, sizeof said)) { printf("  tie made: %s\n", said); g_tie_made = 1; }
          else printf("  tie: no club could be made level with the worst promedio\n");
        }
        prom_page("the promedios on the year's last day");
        sw_menu_choice(HC, LPF, LPF_COMP); screen(SELF_LPF, HC, "the Clausura left on for the New Year");
      }
      sw_log(g_logf, 1); jn_log(g_logf, 1);
    }
    if (g_broken) { FAIL("a broken table was not repaired before the year's end"); g_broken = 0; }
    /* the year's table, as the matches give it */
    uint32_t list[48]; int n = rec_list(rec_of(LPF), list);
    st_t st[48]; count_year(0, 255, list, n, st);
    int ord[48]; for (int k = 0; k < n; k++) ord[k] = k;
    for (int i = 1; i < n; i++) for (int j = i; j > 0; j--) {
      int x = ord[j - 1], y = ord[j];
      if (st[y].pts < st[x].pts || (st[y].pts == st[x].pts && (st[y].gf - st[y].ga < st[x].gf - st[x].ga || (st[y].gf - st[y].ga == st[x].gf - st[x].ga && st[y].gf <= st[x].gf)))) break;
      ord[j - 1] = y; ord[j] = x;
    }
    int allpl = 1; for (int k = 0; k < n; k++) allpl &= st[k].pl == 30;
    if (!allpl) FAIL("not every club played 30 matches");
    printf("  %d: champion %u (%d pts), last %u (%d pts); %d stops, %d match days without our hook, %d menu views, %d post-match tables, "
           "%d other tables, %d choices before a match; breakages repaired by the guard: %d of 2\n", g_year, list[ord[0]] >> 14, st[ord[0]].pts,
           list[ord[n - 1]] >> 14, st[ord[n - 1]].pts, stops, skipped, views, posts, others, prechoices, g_repaired);
    if (g_repaired < 2) FAIL("only %d of the 2 breakages repaired by the guard", g_repaired);
#ifdef FL26_DIAG_CAL
    {
      char o[2][40];
      for (int h = 0; h < 2; h++) {
        if (g_po_out[h] == 0) snprintf(o[h], sizeof o[h], "champion");
        else if (g_po_out[h] > 0) snprintf(o[h], sizeof o[h], "out in round %d", g_po_out[h]);
        else snprintf(o[h], sizeof o[h], "still in (?)");
      }
      printf("  play-offs %d: the user's club %u -- Apertura %s, Clausura %s; DIAG cal told its match on %d days (%d lines), nothing on the others, the game's data unchanged\n",
             g_year, g_user >> 14, o[0], o[1], g_po_days, g_po_lines);
      if (g_po_out[0] < 0 || g_po_out[1] < 0) FAIL("the play-offs not over by the year's end");
      if (!g_po_days) FAIL("DIAG cal told nothing all season");
    }
#endif
    g_repaired = 0;
    if (s == seasons - 1) break;

    /* ---- the New Year ---- */
    if (!sw_view_on()) FAIL("the view was not on at the New Year (the test's own setting)");
    int emptied = s % 2 == 0;
    if (emptied) *tcount(tab_of(LPF)) = 0;            /* the game empties the table before the mover */
    /* the Primera Nacional's zones: whole tables, their first ones in the finals */
    {
      uint32_t zl[2][48]; int zn[2] = { rec_list(rec_of(Z1), zl[0]), rec_list(rec_of(Z2), zl[1]) };
      for (int z = 0; z < 2; z++) {
        for (int i = zn[z] - 1; i > 0; i--) { int j = (int)(rnd() % (uint32_t)(i + 1)); uint32_t t = zl[z][i]; zl[z][i] = zl[z][j]; zl[z][j] = t; }
        unsigned char* t = tab_of(z ? Z2 : Z1); memset(t, 0, 0x400);
        for (int k = 0; k < zn[z]; k++) { *(uint32_t*)(t + k * 20) = zl[z][k]; *(uint32_t*)(t + k * 20 + 4) = (uint32_t)k + 1; t[k * 20 + 8] = (unsigned char)(70 - 2 * k); t[k * 20 + 0x0f] = (unsigned char)(2 * (zn[z] - 1)); }
        *tcount(t) = (uint32_t)zn[z];
      }
      /* the finals, played: 300 the zones' first two (one match, Z1's at home), 302 the Reducido's last two (two legs);
         who goes up is what fl26swiss reads off these matches for fl26join */
      g_up[0] = cup_final(0, PN1, zl[0][0], zl[1][0], 1);
      g_up[1] = cup_final(1, PN2, zl[0][1 + rnd() % 4], zl[1][1 + rnd() % 4], 2);
    }
    /* who must go down: fl26join's rule worked out here -- the worst promedio (points over matches of the seasons
       season-2..season in the league, the world file's 2024/2025 and the seasons played here), then the annual table's
       last not already down; the table as the matches give it */
    for (int k = 0; k < n; k++) { ph_t[nph] = list[k] >> 14; ph_y[nph] = g_year; ph_p[nph] = st[k].pts; ph_j[nph] = st[k].pl; nph++; }
    /* 03/12/2026: over the table's own order as it ended (fl26join reads its rows), exact; level ones: the later */
    uint32_t fin[48]; int nf = 0;
    if (g_nfinal == n) { memcpy(fin, g_final, sizeof(uint32_t) * (size_t)n); nf = n; }
    else { FAIL("the promedios page was not read on the year's last day"); for (int r = 0; r < n; r++) fin[nf++] = list[ord[r]]; }
    uint32_t want[2] = { 0, 0 }; double wp = 1e9; long long wsp = 9, wsj = 1; int wset = 0;
    for (int r = 0; r < nf; r++) {
      long long sp = 0, sj = 0;
      for (int q = 0; q < nph; q++) if (ph_t[q] == fin[r] >> 14 && ph_y[q] + 2 >= g_year && ph_y[q] <= g_year) { sp += ph_p[q]; sj += ph_j[q]; }
      if (!sj) { sp = 9; sj = 1; }
      if (!wset || sp * wsj <= wsp * sj) { wsp = sp; wsj = sj; want[0] = fin[r]; wset = 1; }
    }
    wp = (double)wsp / (double)wsj;
    if (!same(g_page_red, want[0])) FAIL("the promedios page marked club %u on the year's last day, fl26join's rule sends %u down", g_page_red >> 14, want[0] >> 14);
    else printf("  promedios: the page marked %u on the year's last day, the one going down by promedio%s\n", g_page_red >> 14, s == 0 && g_tie_made ? " (the worse placed of the level two)" : "");
    for (int r = nf - 1; r >= 0; r--) if (!same(fin[r], want[0])) { want[1] = fin[r]; break; }
    /* the season just ended as its lists end it: what the game's mover writes back for a league it is given */
    const uint16_t pass_ids[3] = { LPF, Z1, Z2 };
    uint32_t old[3][48]; int nold[3];
    for (int q = 0; q < 3; q++) nold[q] = rec_list(rec_of(pass_ids[q]), old[q]);
    g_final_on = 1;                                   /* every match played: the three tables final */
    /* 1. the New Year list's teardown: fl26join's teardown_pre and its regional pass, the cups read by fl26swiss */
    jn_teardown((const uint16_t[]){ 8, LPF, Z1, Z2 }, 4);
    int restored = sw_log_has("New Year pass: a half was shown, the annual rows go back first");
    sw_log(g_logf, 1);
    int moved = jn_log_has("regional pyramid --") && !jn_log_has("nobody moves");
    int kept_used = jn_log_has("its kept table");
    jn_log(g_logf, 1);
    if (!restored) FAIL("fl26join's pass did not ask fl26swiss for the annual rows first");
    if (!moved) FAIL("fl26join moved nobody (see test_season27.log)");
    uint32_t ex[48]; int nex = rec_list(rec_of(LPF), ex), came_ex = 0;   /* the LPF as fl26join's pass wrote it */
    for (int u = 0; u < 2; u++) for (int i = 0; i < nex; i++) came_ex += same(ex[i], g_up[u]);
    if (came_ex != 2) FAIL("fl26join's pass put %d of the 2 cups' winners in the LPF (300: %u %s, 302: %u %s)", came_ex,
                           g_up[0] >> 14, g_kwhy[0], g_up[1] >> 14, g_kwhy[1]);
    /* 2. the game's season end: fl26join's split (mover_pre), the no-movement path for what it keeps, the game's mover
          (the old clubs back) for the rest */
    uint16_t mv[8]; g_nrel = 0;
    int nmv = jn_mover(pass_ids, 3, mv);
    char mvs[64] = "", rls[64] = "";
    for (int i = 0; i < nmv; i++) {
      snprintf(mvs + strlen(mvs), sizeof mvs - strlen(mvs), "%s%u", i ? " " : "", mv[i]);
      for (int q = 0; q < 3; q++) if (mv[i] == pass_ids[q]) {
        rec_set_list(rec_of(pass_ids[q]), old[q], nold[q]);
        for (int k = 0; k < nold[q]; k++) jn_set_slot(old[q][k], slot_of_league(pass_ids[q]));   /* the worst case */
      }
    }
    for (int i = 0; i < g_nrel; i++) snprintf(rls + strlen(rls), sizeof rls - strlen(rls), "%s%u", i ? " " : "", g_relisted[i]);
    /* 3. the doors, in the game's order: a zone of ours (rg_reapply), the LPF's own (door_pre), the other zone */
    jn_door(Z1); jn_door_pre(LPF); jn_door(Z2);
    int lpf_door = jn_log_has("door(30): a league of the game's");
    jn_log(g_logf, 1); sw_log(g_logf, 1);
    printf("  New Year %d->%d: finals 300 won by %u (%s), 302 by %u (%s); season end: the game's mover got [%s], kept as written [%s]%s\n",
           g_year, g_year + 1, g_up[0] >> 14, g_kwhy[0], g_up[1] >> 14, g_kwhy[1], mvs, rls,
           lpf_door ? "; the LPF's door: fl26join's list (see the log)" : "");
    {   /* the slot bytes of the four that moved: the league that lists them */
      uint32_t mov[4] = { want[0], want[1], g_up[0], g_up[1] };
      for (int u = 0; u < 4; u++) {
        int where = -1; uint32_t l3[48];
        for (int q = 0; q < 3 && where < 0; q++) { int k3 = rec_list(rec_of(pass_ids[q]), l3); for (int i = 0; i < k3; i++) if (same(l3[i], mov[u])) where = q; }
        if (where >= 0 && jn_slot(mov[u]) != slot_of_league(pass_ids[where]))
          FAIL("club %u is listed in %u but its slot byte is %d (that league's %d)", mov[u] >> 14, pass_ids[where], jn_slot(mov[u]), slot_of_league(pass_ids[where]));
      }
    }
    uint32_t nx[48]; int nn = rec_list(rec_of(LPF), nx);
    int distinct = 1;
    for (int i = 0; i < nn; i++) for (int j = i + 1; j < nn; j++) if (same(nx[i], nx[j])) distinct = 0;
    int gone = 0, gone_ok = 0, came = 0;
    for (int k = 0; k < n; k++) {
      int in = 0; for (int i = 0; i < nn; i++) in |= same(nx[i], list[k]);
      if (!in) { gone++; gone_ok += same(list[k], want[0]) || same(list[k], want[1]); }
    }
    for (int u = 0; u < 2; u++) for (int i = 0; i < nn; i++) came += same(nx[i], g_up[u]);
    printf("  New Year %d->%d (table %s): fl26join %s; down %u (promedio %.3f) and %u (annual table), up %u and %u; next list %d clubs%s\n",
           g_year, g_year + 1, emptied ? "emptied by the game, its kept copy used" : "left, the view put back first",
           moved ? "moved" : "MOVED NOBODY", want[0] >> 14, wp, want[1] >> 14, g_up[0] >> 14, g_up[1] >> 14, nn, distinct ? ", all different" : ", A CLUB TWICE");
    if (emptied && !kept_used) FAIL("the table emptied, but fl26join did not use its kept copy");
    if (nn != 30 || !distinct) FAIL("the next LPF list: %d clubs, %s", nn, distinct ? "different" : "a club twice");
    if (gone != 2 || gone_ok != 2) FAIL("%d club(s) left the LPF, %d of them the two expected", gone, gone_ok);
    if (came != 2) FAIL("%d of the 2 promoted clubs in the LPF", came);
    down[0] = want[0]; down[1] = want[1]; up[0] = g_up[0]; up[1] = g_up[1];
    {   /* the Primera Nacional: 36, the two relegated in it, the two promoted out of it, no club in two leagues */
      uint32_t pn[96]; int a = rec_list(rec_of(Z1), pn), b = rec_list(rec_of(Z2), pn + a);
      if (a + b != 36) FAIL("the Primera Nacional has %d + %d clubs", a, b);
      if (N_RZ && (a - b > 1 || b - a > 1)) FAIL("the Primera Nacional's zones are %d and %d (kept even: rzones)", a, b);
      int rel_in = 0, up_in = 0, both = 0;
      for (int i = 0; i < a + b; i++) {
        rel_in += same(pn[i], want[0]) || same(pn[i], want[1]);
        up_in += same(pn[i], g_up[0]) || same(pn[i], g_up[1]);
        for (int j = 0; j < nn; j++) both += same(pn[i], nx[j]);
      }
      if (rel_in != 2) FAIL("%d of the 2 relegated clubs in the Primera Nacional", rel_in);
      if (up_in) FAIL("%d of the 2 promoted clubs still in the Primera Nacional", up_in);
      if (both) FAIL("%d club(s) in the LPF and in the Primera Nacional at once", both);
    }
  }
  fclose(g_logf);
  printf(fails ? "%d FAILURE(S) -- test_season27.log has both modules' log\n" : "all checks passed (both modules' log in test_season27.log)\n", fails);
  return fails ? 1 : 0;
}
