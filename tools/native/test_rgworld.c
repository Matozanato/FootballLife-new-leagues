/* test_rgworld (prueba 5, 09/12/2026, the user: "controlá con los simuladores que no se achique nada en 10 temporadas"): the New
   Year of every regional pyramid of a world, season after season, through the real fl26join.c (regional_exchange, the pass the
   game runs) over a game simulated in memory.

     zig cc -O2 -fno-sanitize=undefined -w test_rgworld.c -o test_rgworld.exe -lkernel32
     python rgsim_prep.py <leaguebuilder-plan.json> rgsim.txt <recipe.json>
     test_rgworld.exe <fl26world.txt> rgsim.txt [seasons] [seed] [regions to judge, e.g. 29,30,31,33,34]

   The game: the regulation records (+0x170 the list, +0x2fc the season, +0x30c the count and the region), the league tables
   (rows of 20 bytes: the club, +8 the points, +0x0f the matches; the count at +0x3c0), set_clubs and the clubs' records (their
   league slot), answered here. Every season each league's table is drawn at random (every match played), the mid-year phases
   (sline fl26_swiss_mphase) are filled from their sources and drawn too, and fl26swiss's answers are worked out from the world
   file's lines: a cup's tie (sline fl26_swiss_tcup: the sides by their sources -- a table's place, a tie's winner or loser,
   a fixed club -- the winner at random), the campaign order of a cup (its winners first, from the last round back), the season.
   Then fl26join's New Year pass over every league of the world's fl26_join_regional, and the checks:
     - no club on two lists of the pyramids;
     - each region's clubs the same count every season;
     - in the regions judged (the last argument; all when none): every league the same count as in the plan, every season.
   A tie the sides of which this file cannot work out (a source of fl26swiss's own: a half's champion, a group's best, a
   draw's seat) is left undecided, as fl26join does with no result: listed, not a failure.
   Exit code 1 on any failure. */
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
static HMODULE sim_gmh(LPCSTR name);
static FARPROC sim_gpa(HMODULE h, LPCSTR name);
#define GetModuleHandleA sim_gmh
#define GetProcAddress sim_gpa
#define DllMain DllMain_fl26join
#include "fl26join.c"
#undef GetModuleHandleA
#undef GetProcAddress

#define IMG_SIZE   0x3800000u
#define BLK_SIZE   0x400000u
#define REC_OFF    0x100000u
#define REC_STRIDE 0x314u
#define NREC       600
static unsigned char *IMG, *BLK, *OWNER;
static int fails = 0, g_year = 2026;
#define FAIL(...) do { printf("FAIL (%d): ", g_year); printf(__VA_ARGS__); printf("\n"); fails++; } while (0)
static uint32_t rs = 20261209u;
static uint32_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 17; rs ^= rs << 5; return rs; }
static uint32_t rs0 = 20261209u;   /* the seed given: a league's table is drawn from (seed, league, season) alone, so a change in
                                      one country's leagues does not change another country's tables (compare two fl26join.c) */

/* ---- the records, the tables, the clubs ---- */
static unsigned char* rec_of(uint16_t id)
{
  for (uint32_t i = 0; i < NREC; i++) { unsigned char* r = BLK + REC_OFF + i * REC_STRIDE; if (*(uint16_t*)r == id) return r; }
  return 0;
}
static unsigned char* rec_add(uint16_t id)
{
  unsigned char* r = rec_of(id);
  if (r) return r;
  for (uint32_t i = 0; i < NREC; i++) { r = BLK + REC_OFF + i * REC_STRIDE; if (!*(uint16_t*)r) { *(uint16_t*)r = id; return r; } }
  return 0;
}
static void rec_set_list(unsigned char* r, const uint32_t* c, int n)
{
  for (int k = 0; k < n && k < 48; k++) ((uint32_t*)(r + 0x170))[k] = c[k];
  if (n < 48) ((uint32_t*)(r + 0x170))[n] = 0xffffffffu;
  *(uint32_t*)(r + 0x308) = (*(uint32_t*)(r + 0x308) & ~(0x7fu << 16)) | ((uint32_t)n << 16);
  *(uint32_t*)(r + 0x30c) = (*(uint32_t*)(r + 0x30c) & ~0x7fu) | (uint32_t)n;
}
static int rec_list(const unsigned char* r, uint32_t* out)
{
  int n = 0;
  while (n < 48 && ((const uint32_t*)(r + 0x170))[n] != 0xffffffffu) { out[n] = ((const uint32_t*)(r + 0x170))[n]; n++; }
  return n;
}
static unsigned char (*TAB)[0x400];           /* a table per record row */
static unsigned char* tab_of(uint16_t id)
{
  for (uint32_t i = 0; i < NREC; i++) if (*(uint16_t*)(BLK + REC_OFF + i * REC_STRIDE) == id) return TAB[i];
  return 0;
}
static unsigned char* CLUBREC;                 /* 8192 records of 0x690, given out by team id (CLUBIX) */
#define TID_CAP (1 << 18)                      /* a handle is the team id << 14: 18 bits */
static int32_t* CLUBIX; static int NCLUBIX;
static unsigned char* f_table(uint64_t id) { return tab_of((uint16_t)id); }
static void f_setclubs(uint64_t id, uint32_t** v, uint64_t flag)
{
  (void)flag;
  unsigned char* r = rec_of((uint16_t)id);
  if (r) rec_set_list(r, v[0], (int)(v[1] - v[0]));
}
static unsigned char* f_clubrec(void* blk, uint64_t h)
{
  (void)blk; uint32_t t = (uint32_t)h >> 14;
  if (t >= TID_CAP) return 0;
  if (!CLUBIX[t]) { if (NCLUBIX >= 8191) return 0; CLUBIX[t] = ++NCLUBIX; }
  return CLUBREC + (size_t)CLUBIX[t] * 0x690;
}
static void stub(uint32_t rva, void* fn) { unsigned char* p = IMG + rva; p[0] = 0xFF; p[1] = 0x25; *(uint32_t*)(p + 2) = 0; *(uint64_t*)(p + 6) = (uint64_t)(uintptr_t)fn; }
static void site(uint32_t rva, const char* op, int n, uint32_t v) { memcpy(IMG + rva, op, (size_t)n); *(uint32_t*)(IMG + rva + n) = v; }

/* a league's table drawn at random: every club played every match */
static void draw_table(uint16_t id)
{
  unsigned char* r = rec_of(id); unsigned char* t = tab_of(id);
  if (!r || !t) return;
  uint32_t l[48]; int n = rec_list(r, l);
  uint32_t keep = rs; rs = (rs0 * 2654435761u) ^ ((uint32_t)id * 40503u) ^ ((uint32_t)g_year * 2246822519u); if (!rs) rs = 1;
  for (int k = 0; k < 4; k++) rnd();
  for (int i = n - 1; i > 0; i--) { int j = (int)(rnd() % (uint32_t)(i + 1)); uint32_t x = l[i]; l[i] = l[j]; l[j] = x; }
  memset(t, 0, 0x400);
  for (int k = 0; k < n; k++) {
    *(uint32_t*)(t + k * 20) = l[k];
    t[k * 20 + 8] = (unsigned char)(3 * (n - k) + (int)(rnd() % 3));
    t[k * 20 + 0x0f] = (unsigned char)(n > 1 ? 2 * (n - 1) : 1);
  }
  *(uint32_t*)(t + 0x3c0) = (uint32_t)n;
  rs = keep;
  *(uint16_t*)(r + 0x2fc) = (uint16_t)g_year;
}
static uint32_t table_at(uint32_t rid, int pos)
{
  unsigned char* t = tab_of((uint16_t)rid);
  if (t && pos > 0x80 && pos < 0xc0) pos = (int)*(uint32_t*)(t + 0x3c0) - (pos & 0x7f) + 1;     /* 0x80 | n: the n-th from the bottom */
  if (!t || pos < 1 || (uint32_t)pos > *(uint32_t*)(t + 0x3c0)) return 0;
  return *(uint32_t*)(t + (pos - 1) * 20);
}

/* ---- the world file: the New Year's lines (given to fl26join as the loader does), the cups' ties, the phases ---- */
typedef struct { uint32_t ng, gn[8], gs[8][64]; } grp_t;                   /* the groups a line ends with (0x4: the n-th ranked of one) */
typedef struct { uint32_t rid, nt, tier, host, from, until; uint8_t rd[256]; uint32_t a[256], b[256]; grp_t g;
                 uint32_t ly, lr, ln, la[16], lb[16]; } cup_t;             /* its late format (sline fl26_swiss_tcupl) */
static cup_t CUP[400]; static int NCUP;
typedef struct { uint32_t rid, n, src[64]; grp_t g; } ph_t;
static uint32_t FIL[1024]; static int NFIL;      /* the clubs of direct filiation */
static ph_t PH[200]; static int NPH;
static uint32_t W[1 << 16];
static int parse_nums(const char* p, uint32_t* v, int cap)
{
  int n = 0;
  while (*p && n < cap) { char* e; unsigned long x = strtoul(p, &e, 10); if (e == p) break; v[n++] = (uint32_t)x; p = e; }
  return n;
}
static void parse_groups(const uint32_t* v, int n, int p, grp_t* g)
{
  memset(g, 0, sizeof *g);
  if (p >= n) return;
  g->ng = v[p] > 8 ? 8 : v[p]; p++;
  for (uint32_t k = 0; k < g->ng && p < n; k++) {
    uint32_t m = v[p++]; g->gn[k] = m > 64 ? 64 : m;
    for (uint32_t j = 0; j < m && p < n; j++, p++) if (j < 64) g->gs[k][j] = v[p];
  }
}
typedef int (*jfn)(const uint32_t*, int);
static const struct { const char* name; jfn fn; } JL[] = {
  { "fl26_join_regional", fl26_join_regional }, { "fl26_join_rflags", fl26_join_rflags }, { "fl26_join_rlast", fl26_join_rlast },
  { "fl26_join_rfirst", fl26_join_rfirst }, { "fl26_join_rfill", fl26_join_rfill }, { "fl26_join_rprom2", fl26_join_rprom2 },
  { "fl26_join_rprom", fl26_join_rprom }, { "fl26_join_rparity", fl26_join_rparity }, { "fl26_join_rzones", fl26_join_rzones },
  { "fl26_join_rzfit", fl26_join_rzfit }, { "fl26_join_rzgeo", fl26_join_rzgeo }, { "fl26_join_rshape", fl26_join_rshape },
  { "fl26_join_rdown", fl26_join_rdown }, { "fl26_join_rpool", fl26_join_rpool }, { "fl26_join_rrtop", fl26_join_rrtop },
  { "fl26_join_rlasth", fl26_join_rlasth }, { "fl26_join_rinvite", fl26_join_rinvite }, { "fl26_join_rkept", fl26_join_rkept },
  { "fl26_join_rmap", fl26_join_rmap }, { "fl26_join_rcap", fl26_join_rcap }, { "fl26_join_rcapout", fl26_join_rcapout },
  { "fl26_join_rtotal", fl26_join_rtotal }, { "fl26_join_rsleep", fl26_join_rsleep },
};
static int read_world(const char* path)
{
  FILE* f = fopen(path, "r");
  if (!f) return 0;
  static char line[1 << 20];
  int given = 0;
  while (fgets(line, sizeof line, f)) {
    char name[64]; int off = 0;
    if (sscanf(line, "jline %63s %n", name, &off) == 1) {
      for (size_t k = 0; k < sizeof JL / sizeof JL[0]; k++)
        if (!strcmp(name, JL[k].name)) { int n = parse_nums(line + off, W, 1 << 16); JL[k].fn(W, n); given++; }
      continue;
    }
    if (sscanf(line, "sline %63s %n", name, &off) != 1) continue;
    if (!strcmp(name, "fl26_swiss_tcup") && NCUP < 400) {
      int n = parse_nums(line + off, W, 1 << 16);
      if (n < 5) continue;
      cup_t* c = &CUP[NCUP]; c->rid = W[0]; c->tier = W[2] & 0xff; c->host = 0; c->until = (W[2] >> 16) & 0xfff; c->from = (W[4] >> 16) & 0xfff;
      int p = 4 + 3 * (int)W[3];
      if (p >= n) continue;
      c->nt = W[p++] > 256 ? 256 : W[p - 1];
      for (uint32_t k = 0; k < c->nt && p + 2 < n + 1; k++, p += 3) { c->rd[k] = (uint8_t)W[p]; c->a[k] = W[p + 1]; c->b[k] = W[p + 2]; }
      parse_groups(W, n, p, &c->g);
      NCUP++;
    } else if (!strcmp(name, "fl26_swiss_tcupl")) {   /* <reg> <year> <round> <n> <A B> x n: from that year on, that round first */
      int n = parse_nums(line + off, W, 1 << 16);
      for (int i = 0; i < NCUP; i++) {
        cup_t* c = &CUP[i];
        if (n < 4 || c->rid != W[0] || W[3] > 16 || n != 4 + 2 * (int)W[3]) continue;
        c->ly = W[1]; c->lr = W[2]; c->ln = W[3];
        for (uint32_t k = 0; k < c->ln; k++) { c->la[k] = W[4 + 2 * k]; c->lb[k] = W[5 + 2 * k]; }
      }
    } else if (!strcmp(name, "fl26_swiss_mphase") && NPH < 200) {
      int n = parse_nums(line + off, W, 1 << 16);
      if (n < 4) continue;
      ph_t* q = &PH[NPH]; q->rid = W[0]; q->n = W[3] > 64 ? 64 : W[3];
      for (uint32_t k = 0; k < q->n && 4 + k < (uint32_t)n; k++) q->src[k] = W[4 + k];
      parse_groups(W, n, 4 + (int)W[3], &q->g);
      NPH++;
    } else if (!strcmp(name, "fl26_swiss_filiation")) {
      NFIL = parse_nums(line + off, FIL, 1024);
    }
  }
  fclose(f);
  /* a cup's host league: the lphase line that shows it in a league's popup */
  f = fopen(path, "r");
  while (f && fgets(line, sizeof line, f)) {
    unsigned a, b, k;
    if (sscanf(line, "lphase %u %u %u", &a, &b, &k) == 3 && a != b)
      for (int i = 0; i < NCUP; i++) if (CUP[i].rid == b && !CUP[i].host) CUP[i].host = a;
  }
  if (f) fclose(f);
  printf("world file: %d New Year line(s) given, %d cup(s), %d phase(s)\n", given, NCUP, NPH);
  return given > 0;
}

/* ---- the leagues of the plan (rgsim_prep.py) ---- */
typedef struct { uint16_t rid; int region, n0; char country[48], name[64]; } lg_t;
static lg_t LG[600]; static int NLG;
static lg_t* lg_of(uint32_t rid) { for (int i = 0; i < NLG; i++) if (LG[i].rid == rid) return &LG[i]; return 0; }
static int read_lists(const char* path)
{
  FILE* f = fopen(path, "r");
  if (!f) return 0;
  static char line[1 << 16];
  while (fgets(line, sizeof line, f) && NLG < 600) {
    unsigned rid; int region, n, off = 0;
    if (sscanf(line, "L %u %d %d %n", &rid, &region, &n, &off) != 3) continue;
    uint32_t t[64]; int k = parse_nums(line + off, t, 64);
    lg_t* g = &LG[NLG++]; g->rid = (uint16_t)rid; g->region = region; g->n0 = n;
    char* a = strchr(line, '|'); char* b = a ? strchr(a + 1, '|') : 0;
    if (a && b) { snprintf(g->country, sizeof g->country, "%.*s", (int)(b - a - 2), a + 2); snprintf(g->name, sizeof g->name, "%s", b + 2); g->name[strcspn(g->name, "\r\n")] = 0; }
    unsigned char* r = rec_add((uint16_t)rid);
    if (!r) { printf("FAIL: more than %d records\n", NREC); return 0; }
    uint32_t h[48]; int m = 0;
    for (int i = 0; i < k && i < n && m < 48; i++) h[m++] = t[i] << 14;
    rec_set_list(r, h, m);
    *(uint32_t*)(r + 0x30c) = (*(uint32_t*)(r + 0x30c) & ~(63u << 7)) | ((uint32_t)(region & 63) << 7);
  }
  fclose(f);
  return NLG > 0;
}

/* ---- fl26swiss's answers ---- */
static int sw_season_year(void) { return g_year; }
typedef struct { uint32_t w, l; int done; } res_t;
static res_t RES[400][256];
static cup_t* cup_of(uint32_t rid) { for (int i = 0; i < NCUP; i++) if (CUP[i].rid == rid) return &CUP[i]; return 0; }
static int tie_play(cup_t* c, uint32_t k, int depth);
static uint32_t side(cup_t* c, uint32_t v, int depth);
/* a club's row in table rid: its place (0: not there), its points in *pts */
static int row_of(uint32_t rid, uint32_t x, int* pts)
{
  unsigned char* t = tab_of((uint16_t)rid);
  uint32_t n = t ? *(uint32_t*)(t + 0x3c0) : 0;
  for (uint32_t i = 0; i < n; i++) if (*(uint32_t*)(t + i * 20) == x) { *pts = t[i * 20 + 8]; return (int)i + 1; }
  return 0;
}
/* the n-th ranked of a group: by place, then points (0x4) */
static uint32_t ranked(cup_t* c, const grp_t* g, uint32_t v, int depth)
{
  uint32_t k = (v >> 8) & 0xff, cl[64]; int pl[64], pt[64], m = 0;
  if (k >= g->ng) return 0;
  for (uint32_t j = 0; j < g->gn[k]; j++) {
    uint32_t x = side(c, g->gs[k][j], depth + 1);
    if (!x) continue;
    if (c && c->ly && (uint32_t)g_year >= c->ly && (g->gs[k][j] >> 28) == 1) {   /* the late format: only a club its zone lists now, as fl26swiss's (an emptied zone keeps its last table) */
      unsigned char* z = rec_of((uint16_t)((g->gs[k][j] >> 8) & 0xfffff)); uint32_t l[48]; int n = z ? rec_list(z, l) : 0, in = 0;
      for (int i = 0; i < n; i++) in |= l[i] == x;
      if (!in) continue;
    }
    int p2 = 0, q = (g->gs[k][j] >> 28) == 1 ? row_of((g->gs[k][j] >> 8) & 0xfffff, x, &p2) : 0, i = m++;
    while (i > 0 && (q < pl[i - 1] || (q == pl[i - 1] && p2 > pt[i - 1]))) { cl[i] = cl[i - 1]; pl[i] = pl[i - 1]; pt[i] = pt[i - 1]; i--; }
    cl[i] = x; pl[i] = q; pt[i] = p2;
  }
  int want = (int)(v & 0xff);
  return want >= 1 && want <= m ? cl[want - 1] : 0;
}
/* fl26swiss's fil_rival: group 0 = [place 0, place 1, two rivals for a direct club, two for an indirect one] */
static int tie_play(cup_t* c, uint32_t k, int depth);
static uint32_t side(cup_t* c, uint32_t v, int depth);
static int sw_tcup_rank(uint32_t reg, uint32_t* lst, int cap);
static int g_promo_down;                       /* promotions given to a club the table sends down, or with a rival of another filiation's league */
static int is_direct(uint32_t x) { for (int q = 0; q < NFIL; q++) if (FIL[q] == x >> 14) return 1; return 0; }
static uint32_t rival(cup_t* c, uint32_t v, int depth)
{
  if (!(v & 0x1000) || !c->g.ng || c->g.gn[0] < 6) return 0;
  uint32_t p[2] = { side(c, c->g.gs[0][0], depth + 1), side(c, c->g.gs[0][1], depth + 1) };
  if (!p[0] || !p[1]) return 0;
  int seat = (int)(v & 1), d[2] = { is_direct(p[0]), is_direct(p[1]) };
  uint32_t x = side(c, c->g.gs[0][(d[seat] ? 2 : 4) + (seat && d[0] == d[1])], depth + 1);
  for (int z = 0; z < 2; z++) {
    unsigned char* t = tab_of((uint16_t)((c->g.gs[0][z] >> 8) & 0xffff)); int n = t ? (int)*(uint32_t*)(t + 0x3c0) : 0;
    for (int i = n - 2; i >= 0 && i < n; i++) g_promo_down += *(uint32_t*)(t + i * 20) == p[z];
  }
  if (x && x >> 14 < 200000 && is_direct(x) != d[seat]) {   /* the made-up LPF clubs have no home in the world file */ g_promo_down++; if (getenv("RW_DIAG")) printf("  %d: cup %u: %08x (%s) v %08x, of the other filiation\n", g_year, c->rid, p[seat], d[seat] ? "direct" : "indirect", x); }
  if (getenv("RW_DIAG")) printf("  %d: cup %u: %08x (%s) v %08x\n", g_year, c->rid, p[seat], d[seat] ? "direct" : "indirect", x);
  return x;
}
static uint32_t side(cup_t* c, uint32_t v, int depth)
{
  uint32_t kind = v >> 28;
  if (kind == 2 || kind == 3) v &= ~0x0f000000u;            /* its flags (TC_SRC_SEED ...): the tie of another cup was not found */
  if (kind == 0xA) v &= ~0x0f000000u;          /* prueba 7: fl26swiss's flags on a last-table source (TC_SRC_ANY) */
  if (kind == 1 || kind == 9 || kind == 0xA) return table_at((v >> 8) & 0xfffff, (int)(v & 0xff));   /* a place (this or last season, by strength) */
  if (kind == 5) return (v & 0x0fffffff) << 14;                                                     /* a fixed club */
  if (kind == 2 || kind == 3) {                                                                      /* a tie's winner / loser */
    uint32_t other = (v >> 8) & 0xfffff;
    cup_t* o = other ? cup_of(other) : c;
    if (!o || (v & 0xff) >= o->nt || !tie_play(o, v & 0xff, depth + 1)) return 0;
    res_t* r = &RES[o - CUP][v & 0xff];
    return kind == 2 ? r->w : r->l;
  }
  if (kind == 4 && c && depth < 40) return ranked(c, &c->g, v, depth);
  if (kind == 6 && c) return rival(c, v, depth);
  if (kind == 0xF) {                                                                                 /* a cup's clubs by campaign, the n-th */
    uint32_t l[64]; int n = sw_tcup_rank((v >> 8) & 0xffff, l, 64), w = (int)(v & 0xff);
    return w >= 1 && w <= n ? l[w - 1] : 0;
  }
  return 0;                                                                                          /* fl26swiss's own (halves, groups, draws) */
}
/* a side of fl26swiss's own (a half's champion, a group's best, a draw's seat): a club of the cup's tier in its country -- the
   country of its host league, else of a league its sources name. The game's tcup decides every tie; so does this.
   28/12/2026: of the leagues the cup's own sources name when it names any, and never a club already in the cup: the tier alone
   took clubs of the Promocional (tier 5, as the Regional) into the Regional's knockouts, and they went up to the Primera C */
static int g_fallback = 0;
static uint32_t cup_league(uint32_t v)          /* the league of a table source, or 0 */
{
  uint32_t kind = v >> 28;
  if (kind == 0xA) v &= ~0x0f000000u;
  return kind == 1 || kind == 9 || kind == 0xA ? (v >> 8) & 0xfffff : 0;
}
static int cup_names(const cup_t* c, uint32_t rid)   /* 1 the cup names the league, 0 it names others, -1 it names none */
{
  int any = 0;
  for (uint32_t k = 0; k < c->nt; k++)
    for (int s = 0; s < 2; s++) { uint32_t l = cup_league(s ? c->b[k] : c->a[k]); if (l && l == rid) return 1; any |= l != 0; }
  return any ? 0 : -1;
}
static int cup_has(cup_t* c, uint32_t x)
{
  for (uint32_t k = 0; k < c->nt; k++) {
    res_t* r = &RES[c - CUP][k];
    if (r->done > 0 && (r->w == x || r->l == x)) return 1;
    for (int s = 0; s < 2; s++) { uint32_t v = s ? c->b[k] : c->a[k]; if (cup_league(v) && side(c, v, 0) == x) return 1; }
  }
  for (uint32_t k = 0; c->ly && (uint32_t)g_year >= c->ly && k < c->ln; k++)   /* the late format's seats, from its general table */
    if (side(c, c->la[k], 0) == x || side(c, c->lb[k], 0) == x) return 1;
  return 0;
}
static uint32_t stand_in(cup_t* c, uint32_t not_this)
{
  int region = -1;
  lg_t* H = c->host ? lg_of(c->host) : 0;
  if (H) region = H->region;
  for (uint32_t k = 0; k < c->nt && region < 0; k++)
    for (int s = 0; s < 2 && region < 0; s++) {
      uint32_t v = s ? c->b[k] : c->a[k], kind = v >> 28;
      if (kind == 0xA) v &= ~0x0f000000u;
      if (kind == 1 || kind == 9 || kind == 0xA) { lg_t* L = lg_of((v >> 8) & 0xfffff); if (L) region = L->region; }
    }
  if (region < 0) return 0;
  static uint32_t pool[4096]; int m = 0;
  for (int g = 0; g < g_nrg; g++) {
    lg_t* L = lg_of(g_rg[g].reg);
    if (!L || L->region != region || g_rg[g].tier != c->tier || !cup_names(c, L->rid)) continue;
    unsigned char* r = rec_of(g_rg[g].reg); uint32_t l[48]; int n = r ? rec_list(r, l) : 0;
    for (int i = 0; i < n && m < 4096; i++) if (l[i] != not_this && !cup_has(c, l[i])) pool[m++] = l[i];
  }
  if (!m) return 0;
  g_fallback++;
  return pool[rnd() % (uint32_t)m];
}
static int tie_play(cup_t* c, uint32_t k, int depth)
{
  res_t* r = &RES[c - CUP][k];
  if (r->done) return r->done > 0;
  if (depth > 40) return 0;
  if ((c->until && (uint32_t)g_year > c->until) || (c->from && (uint32_t)g_year < c->from)) return 0;   /* not played this season */
  uint32_t va = c->a[k], vb = c->b[k];
  if (c->ly && (uint32_t)g_year >= c->ly) {   /* the late format: the rounds before its first are not played, that one has its own sources */
    if (c->rd[k] < c->lr) return 0;
    uint32_t at = 0;
    for (uint32_t q = 0; q < k; q++) at += c->rd[q] == c->lr;
    if (c->rd[k] == c->lr && at < c->ln) { va = c->la[at]; vb = c->lb[at]; }
  }
  uint32_t a = side(c, va, depth), b = side(c, vb, depth);
  uint32_t keep = rs; rs = (rs0 * 2654435761u) ^ (c->rid * 40503u) ^ (k * 374761393u) ^ ((uint32_t)g_year * 2246822519u); if (!rs) rs = 1;
  for (int q = 0; q < 4; q++) rnd();          /* a tie's draw from (seed, cup, tie, season) alone, as a table's */
  if (!a) a = stand_in(c, b);
  if (!b) b = stand_in(c, a);
  int aw = rnd() & 1;
  rs = keep;
  if (!a || !b) { r->done = -1; return 0; }
  r->w = aw ? a : b; r->l = aw ? b : a; r->done = 1;
  return 1;
}
static int sw_tcup_result_y(uint32_t reg, uint32_t tie, uint32_t year, uint32_t* w, uint32_t* l)
{
  (void)year;
  cup_t* c = cup_of(reg);
  if (!c || tie >= c->nt || !tie_play(c, tie, 0)) return 0;
  *w = RES[c - CUP][tie].w; *l = RES[c - CUP][tie].l;
  return 1;
}
static int sw_tcup_result(uint32_t reg, uint32_t tie, uint32_t* w, uint32_t* l) { return sw_tcup_result_y(reg, tie, (uint32_t)g_year, w, l); }
static int sw_tcup_rank(uint32_t reg, uint32_t* lst, int cap)
{
  cup_t* c = cup_of(reg);
  if (!c) return 0;
  int m = 0, deep[512];                        /* by the round each reached, one more for its winner, as fl26swiss's */
  for (uint32_t k = 0; k < c->nt; k++) {
    if (!tie_play(c, k, 0)) continue;
    uint32_t two[2] = { RES[c - CUP][k].w, RES[c - CUP][k].l };
    for (int s = 0; s < 2; s++) {
      int d = c->rd[k] + 1 + !s, i = 0;
      while (i < m && lst[i] != two[s]) i++;
      if (i == m) { if (m >= cap || m >= 512) continue; lst[m] = two[s]; deep[m++] = d; }
      else if (d > deep[i]) deep[i] = d;
    }
  }
  for (int i = 1; i < m; i++)
    for (int j = i; j > 0 && deep[j] > deep[j - 1]; j--) { int t = deep[j]; deep[j] = deep[j - 1]; deep[j - 1] = t; uint32_t u = lst[j]; lst[j] = lst[j - 1]; lst[j - 1] = u; }
  return m;
}
static int sw_zero(void) { return 0; }
static HMODULE sim_gmh(LPCSTR name) { return name && !strcmp(name, "fl26swiss.dll") ? (HMODULE)(uintptr_t)0x5000 : 0; }
static FARPROC sim_gpa(HMODULE h, LPCSTR name)
{
  if (h != (HMODULE)(uintptr_t)0x5000) return 0;
  if (!strcmp(name, "fl26_swiss_season_year")) return (FARPROC)(void*)sw_season_year;
  if (!strcmp(name, "fl26_swiss_tcup_result_y")) return (FARPROC)(void*)sw_tcup_result_y;
  if (!strcmp(name, "fl26_swiss_tcup_result")) return (FARPROC)(void*)sw_tcup_result;
  if (!strcmp(name, "fl26_swiss_tcup_rank")) return (FARPROC)(void*)sw_tcup_rank;
  if (!strcmp(name, "fl26_swiss_promoted") || !strcmp(name, "fl26_swiss_kept")) return (FARPROC)(void*)sw_zero;
  return 0;   /* fl26_swiss_promser: the promedio's tie-break series not played -- fl26join's own order */
}

/* ---- the season ---- */
static void fill_phases(void)
{
  for (int q = 0; q < NPH; q++) {
    unsigned char* r = rec_of((uint16_t)PH[q].rid);
    if (!r) r = rec_add((uint16_t)PH[q].rid);   /* a phase is not in the plan's leagues */
    if (!r) { FAIL("no record left for the phase %u", PH[q].rid); continue; }
    uint32_t h[48]; int m = 0;
    for (uint32_t k = 0; k < PH[q].n && m < 48; k++) {
      uint32_t v = PH[q].src[k], rest = v >> 28 == 1 && (v & 0x40);       /* the rest of a zone from place p */
      for (int p = rest ? (int)(v & 0x3f) : 0; ; p++) {
        uint32_t x = rest ? table_at((v >> 8) & 0xfffff, p) : v >> 28 == 4 ? ranked(0, &PH[q].g, v, 0) : side(0, v, 0);
        int had = 0; for (int i = 0; i < m; i++) had |= h[i] == x;
        if (x && !had && m < 48) h[m++] = x;
        if (!rest || !x) break;
      }
    }
    rec_set_list(r, h, m);
    draw_table((uint16_t)PH[q].rid);
  }
}
static int in_judged(int region, const int* jr, int njr) { if (!njr) return 1; for (int i = 0; i < njr; i++) if (jr[i] == region) return 1; return 0; }

int main(int argc, char** argv)
{
  if (argc < 3) { printf("usage: test_rgworld <fl26world.txt> <rgsim.txt> [seasons] [seed] [regions]\n"); return 1; }
  int seasons = argc > 3 ? atoi(argv[3]) : 10;
  if (argc > 4) rs = (uint32_t)strtoul(argv[4], 0, 10); rs0 = rs;
  int jr[32], njr = 0;
  if (argc > 5) for (char* p = argv[5]; *p && njr < 32; ) { jr[njr++] = (int)strtol(p, &p, 10); if (*p == ',') p++; else break; }
  remove("fl26join-promedios.txt"); remove("fl26join-promedios2.txt");   /* fl26join keeps the promedios there: a run before's */
  IMG = (unsigned char*)VirtualAlloc(0, IMG_SIZE, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  BLK = (unsigned char*)VirtualAlloc(0, BLK_SIZE, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
  OWNER = (unsigned char*)calloc(1, 0x100);
  TAB = calloc(NREC, sizeof *TAB);
  CLUBREC = (unsigned char*)calloc(8192, 0x690); CLUBIX = (int32_t*)calloc(TID_CAP, sizeof(int32_t));
  if (!IMG || !BLK || !OWNER || !TAB || !CLUBREC || !CLUBIX) { printf("FAIL: memory\n"); return 1; }
  *(unsigned char**)(OWNER + 0x48) = BLK;
  *(unsigned char**)(IMG + OWNER_RVA) = OWNER;
  stub(CTABLE_RVA, (void*)f_table);
  stub(SETCLUBS_RVA, (void*)f_setclubs);
  stub(CLUBREC_RVA, (void*)f_clubrec);
  site(0x15435a9, "\x66\x42\x39\x9c\x2a", 5, REC_OFF);
  g_base = (uint64_t)(uintptr_t)IMG;
  if (!read_lists(argv[2])) { printf("FAIL: no leagues in %s\n", argv[2]); return 1; }
  if (!read_world(argv[1])) { printf("FAIL: no New Year line in %s\n", argv[1]); return 1; }
  /* a league of the game's (no line in the plan: the LPF...): a record of its own, a country of its own (with no record fl26join
     takes it for one of every country's, and a club going up went into it), made-up clubs as many as its size */
  for (int g = 0, extra = 0; g < g_nrg; g++) {
    if (lg_of(g_rg[g].reg) || NLG >= 600) continue;
    lg_t* L = &LG[NLG++]; L->rid = g_rg[g].reg; L->region = 60 + (extra % 4); L->n0 = g_rg[g].size ? g_rg[g].size : 20;
    /* its country (RW_GAME="30:17,67:18,168:19": the LPF Argentina's, the Primera Chile's, the BetPlay Colombia's): else a country
       of its own, and that country's clubs going up to it would go to another country's league */
    for (const char* p = getenv("RW_GAME"); p && *p; ) {
      char* e; long reg = strtol(p, &e, 10);
      if (*e != ':') break;
      long rg = strtol(e + 1, &e, 10);
      if (reg == L->rid) L->region = (int)rg;
      p = *e == ',' ? e + 1 : e;
      if (!*e) break;
    }
    snprintf(L->country, sizeof L->country, "(game's league)"); snprintf(L->name, sizeof L->name, "league %u", L->rid);
    unsigned char* r = rec_add(L->rid);
    uint32_t h[48];
    for (int i = 0; i < L->n0 && i < 48; i++) {
      h[i] = (uint32_t)(200000 + 100 * extra + i) << 14;
      if (i % 3 && NFIL && NFIL < 1024) FIL[NFIL++] = h[i] >> 14;      /* two of three of direct filiation, about as the real LPF */
    }
    if (r) { rec_set_list(r, h, L->n0); *(uint32_t*)(r + 0x30c) = (*(uint32_t*)(r + 0x30c) & ~(63u << 7)) | ((uint32_t)L->region << 7); }
    printf("  league %u of the pyramid is not in the plan (a league of the game's): %d made-up clubs, region %d\n", L->rid, L->n0, L->region);
    extra++;
  }
  FILE* lg = fopen("test_rgworld.log", "w");
  uint16_t closed[RG_MAX]; int nclosed = 0;
  for (int g = 0; g < g_nrg; g++) closed[nclosed++] = g_rg[g].reg;
  printf("pyramids: %d league(s) of fl26_join_regional, %d of them in the plan\n", g_nrg, nclosed);
  int tot0[64] = { 0 }, judged_leagues = 0;
  for (int g = 0; g < g_nrg; g++) {
    lg_t* L = lg_of(g_rg[g].reg);
    if (!L) { printf("  league %u of the pyramid is not in the plan (a league of the game's): left out\n", g_rg[g].reg); continue; }
    tot0[L->region & 63] += L->n0;
    judged_leagues += in_judged(L->region, jr, njr);
  }
  int undecided_total = 0;
  for (int s = 0; s < seasons; s++, g_year++) {
    for (int i = 0; i < NLG; i++) draw_table(LG[i].rid);
    memset(RES, 0, sizeof RES);
    fill_phases();
    regional_exchange(closed, nclosed, BLK, 0);
    if (lg && g_log_len) fwrite(g_log, 1, (size_t)g_log_len, lg);
    { int und = 0; for (int c = 0; c < NCUP; c++) for (uint32_t k = 0; k < CUP[c].nt; k++) und += RES[c][k].done < 0;
      (void)und; }
    for (int k = 0; k < g_nrti; k++) {
      cup_t* c = cup_of(g_rti_reg[k]);
      if (g_rti_par[k] && g_rti_par[k] != ((g_year & 1) ? 2 : 1)) continue;
      if (!c || g_rti_tie[k] >= c->nt || RES[c - CUP][g_rti_tie[k]].done <= 0) {
        lg_t* L = 0;
        if (s == 0) printf("  undecided here: tie %u/%u (a side of fl26swiss's own)\n", g_rti_reg[k], g_rti_tie[k]);
        (void)L; undecided_total++;
      }
    }
    g_log_len = 0;
    /* the checks */
    static uint32_t seen[TID_CAP]; memset(seen, 0, sizeof seen);
    int tot[64] = { 0 }, changed = 0;
    for (int g = 0; g < g_nrg; g++) {
      unsigned char* r = rec_of(g_rg[g].reg); lg_t* L = lg_of(g_rg[g].reg);
      if (!r || !L) continue;
      uint32_t l[48]; int n = rec_list(r, l);
      tot[L->region & 63] += n;
      for (int i = 0; i < n; i++) {
        uint32_t t = l[i] >> 14;
        if (t < TID_CAP) { if (seen[t]) FAIL("team %u in league %u and league %u", t, seen[t], g_rg[g].reg); seen[t] = g_rg[g].reg; }
      }
      if (n != L->n0) {
        if (in_judged(L->region, jr, njr)) { FAIL("%s: %s (%u) has %d club(s), %d in the plan", L->country, L->name, L->rid, n, L->n0); changed++; }
        else if (s == seasons - 1) printf("  (not judged) %s: %s has %d club(s) after %d seasons, %d in the plan\n", L->country, L->name, n, seasons, L->n0);
      }
    }
    /* RW_SUM=<rid>+<rid>...=<clubs>~<how far>,... : the clubs of a division's zones together, every season */
    for (const char* q = getenv("RW_SUM"); q && *q; ) {
      int sum = 0, want, tol; char* e; const char* q0 = q;
      for (;;) { unsigned char* r = rec_of((uint16_t)strtoul(q, &e, 10)); uint32_t l[48]; if (r) sum += rec_list(r, l); q = e; if (*q != '+') break; q++; }
      want = *q == '=' ? (int)strtol(q + 1, &e, 10) : 0; tol = *e == '~' ? (int)strtol(e + 1, &e, 10) : 0;
      printf("  %.*s: %d club(s)\n", (int)(q - q0), q0, sum);
      if (sum < want - tol || sum > want + tol) FAIL("%.*s: %d clubs after season %d, %d wanted (%d either way)", (int)(q - q0), q0, sum, g_year, want, tol);
      q = *e == ',' ? e + 1 : 0;
    }
    for (int R = 0; R < 64; R++) if (tot[R] != tot0[R] && in_judged(R, jr, njr)) FAIL("region %d: %d clubs, %d at the start", R, tot[R], tot0[R]);
    {   /* the clubs of a judged region that are on no list now: where they were (RW_GONE=1) */
      static uint16_t was[TID_CAP]; static int first = 1;
      if (first) { first = 0; }
      for (int t = 0; t < TID_CAP; t++) if (was[t] && !seen[t] && getenv("RW_GONE")) {
        lg_t* L = lg_of(was[t]);
        if (L && in_judged(L->region, jr, njr)) printf("  gone: team %d (handle %08x), last in %s %s (%u)\n", t, (unsigned)t << 14, L->country, L->name, was[t]);
      }
      for (int t = 0; t < TID_CAP; t++) if (!first && !was[t] && seen[t] && getenv("RW_GONE") && s > 0) {
        lg_t* L = lg_of(seen[t]);
        if (L && in_judged(L->region, jr, njr)) printf("  new: team %d (handle %08x), now in %s %s (%u)\n", t, (unsigned)t << 14, L->country, L->name, seen[t]);
      }
      for (int t = 0; t < TID_CAP; t++) was[t] = (uint16_t)seen[t];
    }
    printf("season %d -> %d: %s;", g_year, g_year + 1, changed ? "leagues changed size" : "every judged league at its size");
    for (int R = 0; R < 64; R++) if (tot0[R] && in_judged(R, jr, njr)) printf(" r%d %d/%d", R, tot[R], tot0[R]);
    printf("\n");
  }
  /* the end: each judged league's clubs, by country */
  printf("\nafter %d New Years:\n", seasons);
  char last[48] = "";
  for (int i = 0; i < NLG; i++) {
    lg_t* L = &LG[i];
    if (!in_judged(L->region, jr, njr) || rg_of(L->rid) < 0) continue;
    unsigned char* r = rec_of(L->rid); uint32_t l[48]; int n = rec_list(r, l);
    if (strcmp(last, L->country)) { printf("  %s\n", L->country); snprintf(last, sizeof last, "%s", L->country); }
    printf("    %-36s %2d clubs (plan %2d)%s\n", L->name, n, L->n0, n == L->n0 ? "" : "  <-- CHANGED");
  }
  if (g_promo_down) FAIL("%d promotion(s) with a club the table had sent down or a rival of the other filiation", g_promo_down);
  if (lg) fclose(lg);
  printf("%d league(s) judged, %d undecided tie(s) in %d seasons; %d side(s) of fl26swiss's own stood in for by a club of the cup's tier\n",
         judged_leagues, undecided_total, seasons, g_fallback);
  printf(fails ? "\n%d FAILURE(S)\n" : "\nall checks passed\n", fails);
  return fails ? 1 : 0;
}
