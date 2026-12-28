/* test_rg27 (lab 03/12/2026): the Regional's knockout of 8 from 2027 (the user, item 5: "mata-mata de 8 por región")
   through the real fl26swiss.c, over the world file's own lines (sline fl26_swiss_tcup / fl26_swiss_tcupl of the eight
   regions, lphase for the zones).

     zig cc -O2 -fno-sanitize=undefined -w test_rg27.c test_rg27_sw.c -o test_rg27.exe
     test_rg27.exe <fl26world.txt> [trials] [seed]

   For each region, trial after trial: the zones in use (4 to 6 clubs each, the first K of the region or any K of them),
   their final tables (random results, rows in the game's order); the zones not in use with no clubs listed and last
   season's table still there (clubs of the region now in other zones, and clubs gone). Checked:
     - 2026 plays every round, 2027 begins at the quarter-finals (tcupl), and the rounds after them are the 2026 ones:
       the semi-finals the winners of quarter-finals 1-2 and 3-4, the final theirs;
     - the quarter-finals as tc_make picks them (tc_pick): the 8 by an own reckoning -- the leaders of the zones in use,
       then the 2nds, then the 3rds (4ths) when short, each place by points per match, goal difference, goals -- paired
       1v8, 4v5, 2v7, 3v6, the better placed as A (at home in the second leg); a club of an empty zone's old table never;
     - no tie when the zones in use are one (too few clubs), and the flag of the late format off after;
     - the zones' pages (zn_set): the zones in use only, the host first.
   Exit code 1 on any failure. */
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

void sw_init(uint64_t base); void sw_log(FILE* f, int echo); int sw_log_has(const char* what);
int sw_first(uint16_t reg, int year); int sw_shape(uint16_t reg, int* nr, int* nt);
int sw_tie(uint16_t reg, int k, int year, uint32_t* a, uint32_t* b);
int sw_pick(uint16_t reg, int r, int year, uint32_t* A, uint32_t* B, int* slots); int sw_late_flag(void);
int sw_zones(uint16_t host, uint16_t* out, int cap); int sw_zn_used(uint16_t reg);
int fl26_swiss_tcup(const uint32_t* v, int n); int fl26_swiss_tcupl(const uint32_t* v, int n);
int fl26_swiss_lphase(const uint32_t* v, int n);

#define IMG_SIZE   0x1800000u
#define BLK_SIZE   0x2000000u   /* 08/12/2026: the block up to the calendar's today (0x19115e4, fl26layout's 0.3.0 value): nissin's
                                  tg_key (Peru's group tables) reads the year first, whatever the cup */
#define REC_OFF    0x100000u
#define REC_STRIDE 0x314u
#define NREC       600

static unsigned char *IMG, *BLK, *OWNER;
static int g_day = 300;
int rg_sim_day(void) { return g_day; }
static uint32_t rs = 20261203u;
static uint32_t rnd(void) { rs ^= rs << 13; rs ^= rs >> 17; rs ^= rs << 5; return rs; }
static int fails = 0;
static FILE* g_logf;
#define FAIL(...) do { printf("FAIL: "); printf(__VA_ARGS__); printf("\n"); fails++; } while (0)

/* ---- the world file ---- */
#define MAXV 4096
static uint32_t W_TC[8][MAXV], W_TL[8][64], W_LP[MAXV * 2]; static int N_TC[8], N_TL[8], N_LP;
static char NAME[2048][64];
#include <stdlib.h>
#include <string.h>
/* 08/12/2026 (the CONMEBOL world, nissin's #178 + the lab's Argentina): the ids of the world file under test, by name from the
   environment (FL_IDS="key=id key=id ..."), else the 1.0 world's */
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
static int RG0 = 310;   /* the first of the eight regs (FL_IDS rg0) */
/* 22/12/2026: the eight regs need not follow each other -- a world built on another's free ids
   has them apart (735, 736, 739, ...): FL_IDS rg1..rg7, else rg0 + 1..7 as before */
static int RG[8];
static int read_world(const char* path)
{
  FILE* f = fopen(path, "rb");
  if (!f) return 0;
  static char line[65536];
  while (fgets(line, sizeof line, f)) {
    char name[64]; int off = 0;
    unsigned reg; char nm[256];
    if (sscanf(line, "league %u %*s", &reg) == 1 && reg < 2048) {
      char* p = strstr(line, "name=");
      if (p) { snprintf(nm, sizeof nm, "%s", p + 5); nm[strcspn(nm, "\r\n")] = 0; snprintf(NAME[reg], 64, "%s", nm); }
      continue;
    }
    if (!strncmp(line, "lphase ", 7)) {
      unsigned a, b, t;
      if (sscanf(line + 7, "%u %u %u", &a, &b, &t) == 3 && N_LP + 3 <= MAXV * 2) { W_LP[N_LP++] = a; W_LP[N_LP++] = b; W_LP[N_LP++] = t; }
      continue;
    }
    if (sscanf(line, "sline %63s %n", name, &off) != 1) continue;
    int tl = !strcmp(name, "fl26_swiss_tcupl");
    if (strcmp(name, "fl26_swiss_tcup") && !tl) continue;
    char* p = line + off; uint32_t v[MAXV]; int n = 0;
    while (*p && n < MAXV) { char* e; unsigned long x = strtoul(p, &e, 10); if (e == p) break; v[n++] = (uint32_t)x; p = e; }
    int k = 0;
    while (n >= 1 && k < 8 && RG[k] != (int)v[0]) k++;
    if (n < 1 || k == 8) continue;
    if (tl) { memcpy(W_TL[k], v, sizeof(uint32_t) * (size_t)n); N_TL[k] = n; }
    else { memcpy(W_TC[k], v, sizeof(uint32_t) * (size_t)n); N_TC[k] = n; }
  }
  fclose(f);
  for (int k = 0; k < 8; k++) if (!N_TC[k]) return 0;
  return 1;
}

/* ---- the game's memory: the regulations' records (their lists) and the live tables ---- */
static unsigned char* rec_of(uint16_t id)
{
  for (uint32_t i = 0; i < NREC; i++) { unsigned char* r = BLK + REC_OFF + i * REC_STRIDE; if (*(uint16_t*)r == id) return r; }
  for (uint32_t i = 0; i < NREC; i++) { unsigned char* r = BLK + REC_OFF + i * REC_STRIDE; if (!*(uint16_t*)r) { *(uint16_t*)r = id; ((uint32_t*)(r + 0x170))[0] = 0xffffffffu; return r; } }
  return 0;
}
static void rec_set_list(unsigned char* r, const uint32_t* c, int n)
{
  for (int k = 0; k < n; k++) ((uint32_t*)(r + 0x170))[k] = c[k];
  ((uint32_t*)(r + 0x170))[n] = 0xffffffffu;
  *(uint32_t*)(r + 0x308) = (*(uint32_t*)(r + 0x308) & ~(0x7fu << 16)) | ((uint32_t)n << 16);
  *(uint32_t*)(r + 0x30c) = (*(uint32_t*)(r + 0x30c) & ~0x7fu) | (uint32_t)n;
  *(uint32_t*)(r + 0x308) = (*(uint32_t*)(r + 0x308) & ~(7u << 29)) | (2u << 29);   /* two meetings */
}
#define NTAB 256
static unsigned char TAB[NTAB][0x400]; static uint16_t TABREG[NTAB]; static int NT;
static unsigned char* tab_of(uint16_t id)
{
  for (int i = 0; i < NT; i++) if (TABREG[i] == id) return TAB[i];
  if (NT >= NTAB) return 0;
  TABREG[NT] = id; memset(TAB[NT], 0, 0x400); return TAB[NT++];
}
static void* f_owner(void) { return OWNER; }
static void* f_findrec(void* blk, uint64_t id) { (void)blk; return rec_of((uint16_t)id); }
static unsigned char* f_table(uint64_t id) { return tab_of((uint16_t)id); }
static void stub(uint32_t rva, void* fn) { unsigned char* p = IMG + rva; p[0] = 0xFF; p[1] = 0x25; *(uint32_t*)(p + 2) = 0; *(uint64_t*)(p + 6) = (uint64_t)(uintptr_t)fn; }

/* a club's season, as a table row holds it */
typedef struct { uint32_t club; int pts, pj, gf, ga, w, d, l; } row_t;
static void row_put(unsigned char* t, int j, const row_t* r)
{
  unsigned char* x = t + j * 20;
  memset(x, 0, 20);
  *(uint32_t*)x = r->club; x[8] = (unsigned char)r->pts;
  uint64_t v = (uint64_t)(r->w & 63) | (uint64_t)(r->l & 63) << 6 | (uint64_t)(r->d & 63) << 12
             | (uint64_t)(r->gf & 0xfff) << 24 | (uint64_t)(r->ga & 0xfff) << 36;
  for (int b = 0; b < 6; b++) x[9 + b] = (unsigned char)(v >> (8 * b));
  x[0x0f] = (unsigned char)r->pj;
}
static int row_better(const row_t* a, const row_t* b)   /* the game's own order of a table */
{
  if (a->pts != b->pts) return a->pts > b->pts;
  if (a->gf - a->ga != b->gf - b->ga) return a->gf - a->ga > b->gf - b->ga;
  return a->gf > b->gf;
}
static uint32_t g_next = 1;
static uint32_t new_club(void) { uint32_t t = 70000u + g_next; uint32_t h = t << 14 | (g_next & 0x3fff); g_next++; return h; }
static int g_gf_seq = 0;
/* a zone's season: n clubs, 2(n-1) matches each; goals scored all different (no full tie, the order is the rule's) */
static void zone_season(const uint32_t* cl, int n, row_t* out)
{
  int pj = 2 * (n - 1);
  for (int i = 0; i < n; i++) {
    row_t r = { cl[i], 0, pj, 0, 0, 0, 0, 0 };
    for (int m = 0; m < pj; m++) { int x = (int)(rnd() % 3); if (x == 0) r.w++; else if (x == 1) r.d++; else r.l++; }
    r.pts = 3 * r.w + r.d;
    r.gf = 10 + (++g_gf_seq % 97) + (int)(rnd() % 3) * 100; r.ga = 5 + (int)(rnd() % 40);
    out[i] = r;
  }
  for (int i = 1; i < n; i++) for (int j = i; j > 0 && row_better(&out[j], &out[j - 1]); j--) { row_t t = out[j]; out[j] = out[j - 1]; out[j - 1] = t; }
}
/* the rule written again: place first, then points per match, goal difference, goals */
typedef struct { uint32_t club; int place, pts, pj, gd, gf; } cand_t;
static int cand_better(const cand_t* a, const cand_t* b)
{
  if (a->place != b->place) return a->place < b->place;
  long x = (long)a->pts * b->pj, y = (long)b->pts * a->pj;
  if (x != y) return x > y;
  if (a->gd != b->gd) return a->gd > b->gd;
  return a->gf > b->gf;
}

static const char* nm(uint16_t r) { return r < 2048 && NAME[r][0] ? NAME[r] : "?"; }

static void region(int k, int trials)
{
  uint16_t reg = (uint16_t)RG[k];
  int nr = 0, nt = 0;
  if (!sw_shape(reg, &nr, &nt)) { FAIL("reg %u: no cup", reg); return; }
  int qf = sw_first(reg, 2027), f26 = sw_first(reg, 2026);
  if (f26 != 0) FAIL("reg %u: 2026 begins at round %d, not 1", reg, f26 + 1);
  if (qf != nr - 3) { FAIL("reg %u: 2027 begins at round %d of %d, not the quarter-finals", reg, qf + 1, nr); return; }
  /* the ties of the quarter-finals, the semi-finals and the final, that year */
  int qix[4], nq = 0, six[2], nsf = 0, fix = -1;
  for (int t = 0; t < nt; t++) {
    uint32_t a, b; int r = sw_tie(reg, t, 2027, &a, &b);
    if (r == qf && nq < 4) qix[nq++] = t;
    else if (r == qf + 1 && nsf < 2) six[nsf++] = t;
    else if (r == qf + 2) fix = t;
  }
  if (nq != 4 || nsf != 2 || fix < 0) { FAIL("reg %u: %d quarter-finals, %d semi-finals, final %d", reg, nq, nsf, fix); return; }
  {
    uint32_t a, b;
    for (int s = 0; s < 2; s++) {
      sw_tie(reg, six[s], 2027, &a, &b);
      if (a != (0x20000000u | (uint32_t)qix[2 * s]) || b != (0x20000000u | (uint32_t)qix[2 * s + 1]))
        FAIL("reg %u: semi-final %d is %08x v %08x, not the winners of quarter-finals %d and %d", reg, s + 1, a, b, 2 * s + 1, 2 * s + 2);
    }
    sw_tie(reg, fix, 2027, &a, &b);
    if (a != (0x20000000u | (uint32_t)six[0]) || b != (0x20000000u | (uint32_t)six[1])) FAIL("reg %u: the final is %08x v %08x", reg, a, b);
    sw_tie(reg, qix[0], 2026, &a, &b);
    uint32_t a7, b7; sw_tie(reg, qix[0], 2027, &a7, &b7);
    if ((a & 0xf0000000u) == 0x40000000u && (b & 0xf0000000u) == 0x40000000u && a == a7) FAIL("reg %u: 2026's quarter-final 1 takes the 2027 sources", reg);
    if ((a7 & 0xf0000000u) != 0x40000000u || (b7 & 0xf0000000u) != 0x40000000u) FAIL("reg %u: 2027's quarter-final 1 is %08x v %08x, not the ranked group", reg, a7, b7);
  }
  /* the zones: the group's members (1st and 2nd of every zone of the region) */
  uint32_t g = 0; { uint32_t a, b; sw_tie(reg, qix[0], 2027, &a, &b); g = (a >> 8) & 0xff; }
  uint16_t Z[32]; int nz = 0;
  {
    const uint32_t* v = W_TC[k]; int n = N_TC[k], p = 4;
    p += 3 * (int)v[3]; int ntie = (int)v[p++]; p += 3 * ntie;
    int ng = p < n ? (int)v[p++] : 0;
    for (int q = 0; q < ng; q++) {
      int m = (int)v[p++];
      for (int j = 0; j < m; j++, p++) {
        if ((uint32_t)q != g || (v[p] & 0xf0000000u) != 0x10000000u) continue;
        uint16_t lg = (uint16_t)((v[p] >> 8) & 0xffff); int dup = 0;
        for (int y = 0; y < nz; y++) dup |= Z[y] == lg;
        if (!dup && nz < 32) Z[nz++] = lg;
      }
    }
  }
  if (nz < 3) { FAIL("reg %u: its group %u names %d zone(s)", reg, g, nz); return; }
  int seen_widen = 0, seen_ppm = 0, checked = 0;
  for (int tr = 0; tr < trials; tr++) {
    /* K zones in use: the first K (rzfit), or any K one time in four; K = 1 now and then */
    int K = tr % 17 == 16 ? 1 : 2 + (int)(rnd() % (uint32_t)(nz < 7 ? nz - 1 : 6));
    int use[32] = { 0 };
    if (rnd() % 4) for (int j = 0; j < K; j++) use[j] = 1;
    else for (int j = 0; j < K; ) { int x = (int)(rnd() % (uint32_t)nz); if (!use[x]) { use[x] = 1; j++; } }
    uint32_t cl[32][8]; int n[32] = { 0 }; row_t rows[32][8];
    uint32_t all[256]; int na = 0;
    for (int j = 0; j < nz; j++) {
      if (!use[j]) continue;
      n[j] = 4 + (int)(rnd() % 3);
      for (int i = 0; i < n[j]; i++) { cl[j][i] = new_club(); all[na++] = cl[j][i]; }
      zone_season(cl[j], n[j], rows[j]);
    }
    /* a tie on points per match now and then: a leader of 6 (20 in 10) and of 5 (16 in 8), the goal difference decides */
    if (rnd() % 3 == 0) for (int j = 0, a = -1; j < nz; j++) {
      if (!use[j]) continue;
      if (a < 0 && n[j] == 6) { rows[j][0].pts = 20; rows[j][0].w = 6; rows[j][0].d = 2; rows[j][0].l = 2; a = j; }
      else if (n[j] == 5) { rows[j][0].pts = 16; rows[j][0].w = 5; rows[j][0].d = 1; rows[j][0].l = 2; }
    }
    for (int j = 0; j < nz; j++) {                     /* the tables in the game's order again (the leaders changed) */
      if (!use[j]) continue;
      for (int i = 1; i < n[j]; i++) for (int q = i; q > 0 && row_better(&rows[j][q], &rows[j][q - 1]); q--) { row_t t = rows[j][q]; rows[j][q] = rows[j][q - 1]; rows[j][q - 1] = t; }
    }
    for (int j = 0; j < nz; j++) {
      unsigned char* r = rec_of(Z[j]); unsigned char* t = tab_of(Z[j]);
      if (!r || !t) { FAIL("out of records / tables"); return; }
      memset(t, 0, 0x400);
      if (use[j]) {
        uint32_t lst[8]; for (int i = 0; i < n[j]; i++) lst[i] = cl[j][(i + 3) % n[j]];   /* the list in its own order */
        rec_set_list(r, lst, n[j]);
        for (int i = 0; i < n[j]; i++) row_put(t, i, &rows[j][i]);
        *(uint32_t*)(t + 0x3c0) = (uint32_t)n[j];
      } else {                                         /* no clubs; last season's table: clubs now elsewhere, clubs gone */
        rec_set_list(r, 0, 0);
        int m = 3 + (int)(rnd() % 3);
        for (int i = 0; i < m; i++) {
          row_t x = { i % 2 && na ? all[rnd() % (uint32_t)na] : new_club(), 30 - i, 6, 40 + i, 2, 9, 3, 0 };
          row_put(t, i, &x);
        }
        *(uint32_t*)(t + 0x3c0) = (uint32_t)m;
      }
    }
    /* the 8 by the rule */
    cand_t c[64]; int m = 0;
    int ninuse = 0; for (int j = 0; j < nz; j++) ninuse += use[j];
    for (int pl = 1; pl <= 4; pl++) {
      if (pl == 3 && m >= 8) break;
      if (pl == 4 && m >= 8) break;
      for (int j = 0; j < nz; j++)
        if (use[j] && pl <= n[j]) {
          const row_t* x = &rows[j][pl - 1];
          c[m].club = x->club; c[m].place = pl; c[m].pts = x->pts; c[m].pj = x->pj; c[m].gd = x->gf - x->ga; c[m].gf = x->gf; m++;
        }
      if (pl >= 2 && m < 8) seen_widen |= pl >= 2 && ninuse * 2 < 8;
    }
    for (int i = 1; i < m; i++) for (int j = i; j > 0 && cand_better(&c[j], &c[j - 1]); j--) { cand_t t = c[j]; c[j] = c[j - 1]; c[j - 1] = t; }
    for (int i = 0; i + 1 < m; i++)
      if (c[i].place == c[i + 1].place && c[i].pts != c[i + 1].pts && (long)c[i].pts * c[i + 1].pj == (long)c[i + 1].pts * c[i].pj) seen_ppm = 1;
    uint32_t A[16], B[16]; int sl[16];
    int got = sw_pick(reg, qf, 2027, A, B, sl);
    sw_log(g_logf, 1);
    if (sw_late_flag()) FAIL("reg %u: the late format's flag left on", reg);
    if (ninuse == 1) {
      if (got != 0) FAIL("reg %u, one zone in use: %d tie(s) made", reg, got);
      continue;
    }
    if (m < 8) { FAIL("reg %u: the rule found %d clubs (%d zones in use)", reg, m, ninuse); continue; }
    static const int PAIR[4][2] = { { 1, 8 }, { 4, 5 }, { 2, 7 }, { 3, 6 } };
    if (got != 4) { FAIL("reg %u trial %d (%d zones in use): %d quarter-final(s)", reg, tr, ninuse, got); continue; }
    for (int q = 0; q < 4; q++) {
      uint32_t wa = c[PAIR[q][0] - 1].club, wb = c[PAIR[q][1] - 1].club;
      int ok = (A[q] >> 14) == (wa >> 14) && (B[q] >> 14) == (wb >> 14);
      if (!ok) {
        FAIL("reg %u trial %d (%d zones in use, %s): quarter-final %d is %08x v %08x, the rule says %d v %d = %08x v %08x", reg, tr,
             ninuse, ninuse < 4 ? "widened" : "1st/2nd", q + 1, A[q], B[q], PAIR[q][0], PAIR[q][1], wa, wb);
        for (int i = 0; i < m && i < 10; i++) printf("    %d: %08x place %d %d/%d gd %d gf %d\n", i + 1, c[i].club, c[i].place, c[i].pts, c[i].pj, c[i].gd, c[i].gf);
      }
    }
    for (int q = 0; q < 4; q++)
      for (int j = 0; j < nz; j++) {
        if (use[j]) continue;
        unsigned char* t = tab_of(Z[j]);
        for (uint32_t i = 0; i < *(uint32_t*)(t + 0x3c0); i++) {
          uint32_t x = *(uint32_t*)(t + i * 20);
          int listed = 0; for (int y = 0; y < nz; y++) for (int z = 0; use[y] && z < n[y]; z++) listed |= cl[y][z] == x;
          if (!listed && ((A[q] >> 14) == (x >> 14) || (B[q] >> 14) == (x >> 14))) FAIL("reg %u: %08x of the empty zone %u's old table drawn", reg, x, Z[j]);
        }
      }
    /* the pages: the zones in use only */
    uint16_t pg[64]; int np = sw_zones(Z[0], pg, 64), want = 1;
    for (int j = 1; j < nz; j++) want += use[j];
    if (np != want || pg[0] != Z[0]) FAIL("reg %u: %d page(s) (host %u), %d zone(s) in use besides the host", reg, np, pg[0], want - 1);
    for (int i = 1; i < np; i++) { int j = 0; while (j < nz && Z[j] != pg[i]) j++; if (j == nz || !use[j]) FAIL("reg %u: page %u has no clubs", reg, pg[i]); }
    checked++;
  }
  printf("reg %u (%s, %d zones, %d rounds; 2027 from round %d): %d trial(s) checked%s%s\n", reg, nm(Z[0]), nz, nr, qf + 1, checked,
         seen_widen ? ", the 3rds' widening seen" : "", seen_ppm ? ", a points-per-match tie seen" : "");
}

int main(int argc, char** argv)
{
  setvbuf(stdout, NULL, _IONBF, 0);
  RG0 = fl_id("rg0", 310);
  for (int k = 0; k < 8; k++) { char key[4] = { 'r', 'g', (char)('0' + k), 0 }; RG[k] = k ? fl_id(key, RG0 + k) : RG0; }
  if (argc < 2 || !read_world(argv[1])) { printf("FAIL: usage test_rg27 <fl26world.txt> [trials] [seed] (the eight tcup lines 310-317, or FL_IDS rg0..rg7)\n"); return 1; }
  int trials = argc > 2 ? atoi(argv[2]) : 200;
  if (argc > 3) rs = (uint32_t)strtoul(argv[3], 0, 10);
  g_logf = fopen("test_rg27.log", "w");
  IMG = (unsigned char*)VirtualAlloc(0, IMG_SIZE, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  BLK = (unsigned char*)VirtualAlloc(0, BLK_SIZE, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
  OWNER = (unsigned char*)calloc(1, 0x100);
  if (!IMG || !BLK || !OWNER) { printf("FAIL: memory\n"); return 1; }
  *(uint16_t*)(BLK + 0x19115e4u + 8) = 2027;      /* rc_cal_year: the edit block's today, its year */
  *(unsigned char**)(OWNER + 0x48) = BLK;
  stub(0x14b6a60, (void*)f_owner);
  stub(0x14bc860, (void*)f_findrec);
  stub(0x14bb000, (void*)f_findrec);                  /* get_rec */
  stub(0x1579b90, (void*)f_table);
  sw_init((uint64_t)(uintptr_t)IMG);
  if (fl26_swiss_lphase(W_LP, N_LP) <= 0) FAIL("fl26swiss refused the world's lphase lines");
  for (int k = 0; k < 8; k++) {
    if (fl26_swiss_tcup(W_TC[k], N_TC[k]) != k + 1) FAIL("fl26swiss refused the tcup line of reg %d", RG[k]);
    if (!N_TL[k]) FAIL("reg %d has no tcupl line", RG[k]);
    else if (fl26_swiss_tcupl(W_TL[k], N_TL[k]) != 4) FAIL("fl26swiss refused the tcupl line of reg %d", RG[k]);
  }
  {   /* a bad tcupl: not the round's ties */
    uint32_t bad[] = { (uint32_t)RG[0], 2027, 1, 3, 1, 2, 3, 4, 5, 6 };
    if (fl26_swiss_tcupl(bad, 10) != 0) FAIL("a tcupl line with 3 ties for a round of 4 was taken");
  }
  sw_log(g_logf, 1);
  for (int k = 0; k < 8 && !fails; k++) region(k, trials);
  printf(fails ? "%d FAILURE(S)\n" : "all checks passed\n", fails);
  return fails ? 1 : 0;
}
