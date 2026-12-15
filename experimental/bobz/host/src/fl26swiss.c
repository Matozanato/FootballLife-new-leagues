/* Powered by FL ModStudio. Matozanato and contributors. See also nissindiaz, #147. BobZ96 extensions. */
#if !defined(BOBZ_HOST_OFFLINE)
#error Offline host only. Runtime signatures are absent.
#endif

#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <stdarg.h>

#include "fl26savedir.h"
#include "fl26_layout.h"
#define QA_CCC_KO 64284
#define QA_CCC_PRE 64285
#include "fl26swiss_table.h"
#include "fl26swiss_draw.h"

#define GEN_RVA   0x13f3e00
#define GRID_RVA  0x13f30f0
#define DATE_RVA  0x157f810
#define CASE5_RVA 0x1582550
#define GROUP_RVA 0x13f3c30

#define OFF_GRID      0x08
#define OFF_CLUBS     0x20
#define OFF_MATCHDAYS 0x38
#define OFF_LEGS      0x3c
#define OFF_PADDED    0x40

#define MAX_REGS 8
#define FL26_SWISS_MIN_CLUBS 28
#define FL26_SWISS_MAX_CLUBS 48

static const unsigned char SIG_GEN[16] = {
  0,0,0,0,0, 0, 0, 0, 0,0,0,0, 0,0,0,0 };

static const unsigned char SIG_DATE[17] = {
  0,0, 0, 0, 0,0,0, 0,0,0,0, 0,0,0, 0,0,0 };

static const unsigned char SIG_GROUP[14] = {
  0,0,0,0,0, 0, 0, 0,0, 0,0,0,0,0 };

typedef struct { unsigned char* b; unsigned char* e; unsigned char* c; } vec_t;
typedef struct { uint32_t md; uint32_t side; } cell_t;
typedef struct { uint32_t day; uint32_t round; uint32_t kind; } date_t;

#define FL26_DATE_KIND_LEAGUE 2
static const uint32_t SWISS_DAYS[FL26_SWISS36_MATCHDAYS] = {
  257, 258, 271, 272, 292, 293, 306, 307, 327, 328, 341, 342, 19, 20, 26, 27 };

static const uint32_t UECL_DAYS[FL26_SWISS6_MATCHDAYS] = {
  272, 273, 293, 294, 307, 308, 328, 329, 342, 343, 349, 350 };

typedef char (*gen_fn)(void* ctx, uint64_t reg, uint64_t flag);
typedef void (*grid_fn)(void* ctx);
typedef char (*group_fn)(void* ctx);
typedef uint64_t (*date_fn)(uint64_t reg, void* vec);

static uint64_t       g_base = 0;
unsigned char*        g_tramp_gen = 0;
unsigned char*        g_tramp_date = 0;
unsigned char*        g_tramp_group = 0;
static uint16_t       g_reg[MAX_REGS];
static int            g_nreg = 0;

static volatile uint32_t g_stat[5];

static char g_log[1 << 20]; static volatile int g_log_len = 0;
static volatile uint32_t g_log_lost = 0;
static void logf(const char* fmt, ...)
{
  char line[256]; va_list ap; va_start(ap, fmt);
  int n = vsnprintf(line, sizeof line, fmt, ap); va_end(ap);
  if (n <= 0) return; if (n >= (int)sizeof line) n = sizeof line - 1;
  if (g_log_len + n + 1 >= (int)sizeof g_log) { g_log_lost++; return; }
  memcpy(g_log + g_log_len, line, n); g_log_len += n; g_log[g_log_len++] = '\n';
}

static int ours(uint16_t reg)
{
  for (int i = 0; i < g_nreg; i++) if (g_reg[i] == reg) return 1;
  return 0;
}

static int g_native_uefa = 0;
static int cup_on(int ci) { return !(g_native_uefa && ci < 2); }

static uint32_t day_shift(uint16_t reg)
{
  (void)reg;
  return 0;
}

static volatile uint32_t g_playoff_said = 0;
static int is_playoff(uint16_t id)
{
  return (id & 0x3ff) == 2 && id <= 0x2002;
}

static unsigned char g_seen[2][64];

#define UECL_REG 186
#define UECL_KO  187
#define UECL_ROW 1210

#define UEL_PO   188
#define UECL_PO  189
static int new_po(uint16_t id)
{
  return ((id & 0x3ff) == UEL_PO || (id & 0x3ff) == UECL_PO) && id <= UECL_PO + 8 * 1024;
}

static uint16_t g_qreg[9];
static int q_added(uint16_t id)
{
  for (int i = 3; i < 9; i++) if (g_qreg[i] && (id & 0x3ff) == g_qreg[i] && (id >> 10) <= 8) return i;
  return -1;
}
static int european(uint16_t id)
{
  return ((id & 0x3ff) >= 2 && (id & 0x3ff) <= 7 && id < 0x3400) || id == UECL_REG || id == UECL_KO || id == UECL_ROW
      || new_po(id) || q_added(id) >= 0;
}
static void seen_once(int what, uint16_t id, size_t n)
{
  unsigned k = ((id >> 10) & 0x0f) * 8 + (id & 0x07);
  if (k >= 64 || g_seen[what][k]) return;
  g_seen[what][k] = 1;
  logf("fl26swiss: seen %s for reg %u (%u clubs)", what ? "dates" : "schedule", (unsigned)id, (unsigned)n);
}

static cell_t* cell_at(void* ctx, uint32_t leg, uint32_t i, uint32_t j)
{
  vec_t* outer = (vec_t*)((unsigned char*)ctx + OFF_GRID);
  if (!outer->b || outer->e < outer->b) return 0;
  if ((size_t)leg >= (size_t)(outer->e - outer->b) / sizeof(vec_t)) return 0;
  vec_t* legv = (vec_t*)(outer->b + (size_t)leg * sizeof(vec_t));
  if (!legv->b || legv->e < legv->b) return 0;
  if ((size_t)i >= (size_t)(legv->e - legv->b) / sizeof(vec_t)) return 0;
  vec_t* rowv = (vec_t*)(legv->b + (size_t)i * sizeof(vec_t));
  if (!rowv->b || rowv->e < rowv->b) return 0;
  if ((size_t)j >= (size_t)(rowv->e - rowv->b) / sizeof(cell_t)) return 0;
  return (cell_t*)(rowv->b + (size_t)j * sizeof(cell_t));
}

static int spread_leagues(const uint32_t* clubs, int n, const fl26_pair_t* table, int npairs, int pot,
                          uint8_t* perm, uint16_t id);
static void lb_clear_phase(uint16_t row);
static void br_managed_field(uint16_t reg, uint32_t* clubs, unsigned n);
static int brreg_defer_grid(uint16_t reg);
static int orc_cal_year(void);
static void br_porta_temporada(uint16_t reg);
#include "brasil_grid.h"
#include "liga_profesional_grade.h"
#include "paulista_a1_2027.h"
char gen_handler(void* ctx, uint64_t reg, uint64_t flag)
{
  g_stat[0]++;
  uint16_t id = (uint16_t)reg;
  if (ctx) {
    br_porta_temporada(id);
    if (id == 346) brgrid_edition = orc_cal_year();
    if (lpf_grade(id)) *(uint32_t*)((unsigned char*)ctx+OFF_LEGS)=2;
    if (id==1015) pa1_grade(id,orc_cal_year());
    int grid = brgrid_write(ctx, id);
    if (grid >= 0) return (char)grid;
  }
  if (ctx && european(id)) {
    vec_t* cl = (vec_t*)((unsigned char*)ctx + OFF_CLUBS);
    seen_once(0, id, (cl->b && cl->e >= cl->b) ? (size_t)(cl->e - cl->b) / 4 : 0);
  }
  if (!ctx || !ours(id))
    return ((gen_fn)(uintptr_t)g_tramp_gen)(ctx, reg, flag);

  vec_t*    clubs  = (vec_t*)((unsigned char*)ctx + OFF_CLUBS);
  uint32_t* legs   = (uint32_t*)((unsigned char*)ctx + OFF_LEGS);
  uint32_t* padded = (uint32_t*)((unsigned char*)ctx + OFF_PADDED);
  size_t nclubs = (clubs->b && clubs->e >= clubs->b) ? (size_t)(clubs->e - clubs->b) / 4 : 0;

  if (nclubs < 2) {
    g_stat[2]++;
    logf("fl26swiss: reg %u asked with %u clubs -- nothing to draw yet, nothing built",
         (unsigned)id, (unsigned)nclubs);
    return 0;
  }

  if (nclubs < FL26_SWISS_MIN_CLUBS || nclubs > FL26_SWISS_MAX_CLUBS ||
      *padded < nclubs || *legs < 1) {
    g_stat[2]++;
    logf("fl26swiss: reg %u has %u clubs (padded %u, legs %u) -- need %d..%d; left to the game",
         (unsigned)id, (unsigned)nclubs, (unsigned)*padded, (unsigned)*legs,
         FL26_SWISS_MIN_CLUBS, FL26_SWISS_MAX_CLUBS);
    return ((gen_fn)(uintptr_t)g_tramp_gen)(ctx, reg, flag);
  }
  if (nclubs > FL26_SWISS36_CLUBS)
    logf("fl26swiss: reg %u has %u clubs -- only the first %d are drawn, the rest play no "
         "league-phase match", (unsigned)id, (unsigned)nclubs, FL26_SWISS36_CLUBS);

  ((grid_fn)(uintptr_t)(g_base + GRID_RVA))(ctx);

  int six = id == UECL_ROW;
  const fl26_pair_t* table = six ? FL26_SWISS6 : FL26_SWISS36;
  int npairs = six ? FL26_SWISS6_PAIRS : FL26_SWISS36_PAIRS;
  int nmd = six ? FL26_SWISS6_MATCHDAYS : FL26_SWISS36_MATCHDAYS;
  int rejected = 0, skipped = 0;

  uint8_t perm[FL26_SWISS36_CLUBS];
  spread_leagues((const uint32_t*)clubs->b, nclubs < FL26_SWISS36_CLUBS ? (int)nclubs : FL26_SWISS36_CLUBS, table, npairs,
                 six ? 6 : 9, perm, id);
  for (int k = 0; k < npairs; k++) {
    const fl26_pair_t* p = &table[k];
    if (p->home >= nclubs || p->away >= nclubs) { skipped++; continue; }
    cell_t* h = cell_at(ctx, 0, perm[p->home], perm[p->away]);
    cell_t* a = cell_at(ctx, 0, perm[p->away], perm[p->home]);
    if (!h || !a) { rejected++; continue; }
    h->md = p->md; h->side = 0;
    a->md = p->md; a->side = 1;
  }
  if (rejected) { g_stat[3] += rejected; logf("fl26swiss: reg %u -- %d of %d pairs did not fit the grid",
                                              (unsigned)id, rejected, npairs); }

  *(uint32_t*)((unsigned char*)ctx + OFF_MATCHDAYS) = (uint32_t)nmd;
  g_stat[1]++;
  logf("fl26swiss: reg %u -- league phase written: %u clubs, %d matches, %d matchdays%s",
       (unsigned)id, (unsigned)nclubs, npairs - rejected - skipped, nmd,
       *legs > 1 ? " (regulation has more than one leg; only the first is used)" : "");
  lb_clear_phase(id);
  return 1;
}

char group_handler(void* ctx)
{
  vec_t* clubs = ctx ? (vec_t*)((unsigned char*)ctx + OFF_CLUBS) : 0;
  size_t nclubs = (clubs && clubs->b && clubs->e >= clubs->b) ? (size_t)(clubs->e - clubs->b) / 4 : 0;
  if (nclubs < FL26_SWISS_MIN_CLUBS)
    return ((group_fn)(uintptr_t)g_tramp_group)(ctx);
  logf("fl26swiss: group builder asked for %u clubs -- passed on to the league-phase draw",
       (unsigned)nclubs);
  return 0;
}

#define ADDCLUB_RVA  0x14c9a10
#define CLRCLUB_RVA  0x14c9740
#define SETCOUNT_RVA 0x14ca080
static const unsigned char SIG_ADDCLUB[17] = {
  0,0,0,0,0,0,0, 0,0,0, 0,0,0, 0,0,0,0 };
static const unsigned char SIG_CLRCLUB[16] = {
  0,0,0, 0,0,0,0,0,0,0, 0,0,0,0,0,0 };
static const unsigned char SIG_SETCOUNT[16] = {
  0,0,0,0,0,0,0,0,0,0, 0,0,0, 0,0,0 };
typedef void (*rec_fn)(void* rec, uint64_t a);
static uint16_t g_expect_group = 0xffff; static volatile int g_group_cleared = 0;
unsigned char* g_tramp_add = 0;
unsigned char* g_tramp_clr = 0;
unsigned char* g_tramp_set = 0;
static uint32_t rec_count(void* rec) { return (*(uint32_t*)((unsigned char*)rec + 0x308) >> 16) & 0x7f; }
static uint16_t rec_id(void* rec) { return *(uint16_t*)rec; }

static uint16_t g_run_id = 0xffff; static uintptr_t g_run_ra = 0; static uint32_t g_run_from = 0, g_run_n = 0;
static void run_flush(void)
{
  if (g_run_n)
    logf("fl26swiss: watch reg %u -- %u club(s) added by %llx, count %u -> %u",
         (unsigned)g_run_id, (unsigned)g_run_n, (unsigned long long)(g_run_ra - g_base + 0x140000000ull),
         (unsigned)g_run_from, (unsigned)(g_run_from + g_run_n));
  g_run_n = 0; g_run_id = 0xffff;
}

static uint32_t cont_add(void* rec, uint32_t club);
void addclub_handler(void* rec, uint64_t club)
{
  uintptr_t ra = (uintptr_t)__builtin_return_address(0);
  if (rec) { uint32_t to = cont_add(rec, (uint32_t)club); if (to) club = (club & ~0xffffffffull) | to; }
  if (rec && european(rec_id(rec))) {
    if (rec_id(rec) != g_run_id || ra != g_run_ra) { run_flush(); g_run_id = rec_id(rec); g_run_ra = ra; g_run_from = rec_count(rec); }
    if (rec_count(rec) >= 48) logf("fl26swiss: watch reg %u -- add refused, list full (48)", (unsigned)rec_id(rec));
    else g_run_n++;
  }
  ((rec_fn)(uintptr_t)g_tramp_add)(rec, club);
}

void clrclub_handler(void* rec, uint64_t unused)
{
  uintptr_t ra = (uintptr_t)__builtin_return_address(0);
  if (rec && rec_id(rec) == g_expect_group) g_group_cleared = 1;
  if (rec && european(rec_id(rec))) {
    run_flush();
    void* fr[8]; USHORT n = RtlCaptureStackBackTrace(1, 8, fr, NULL); char chain[160]; int o = 0;
    for (USHORT i = 0; i < n && o < (int)sizeof chain - 20; i++)
      o += snprintf(chain + o, sizeof chain - o, " %llx", (unsigned long long)((uintptr_t)fr[i] - g_base + 0x140000000ull));
    logf("fl26swiss: watch reg %u -- list cleared by %llx (had %u), stack%s", (unsigned)rec_id(rec),
         (unsigned long long)(ra - g_base + 0x140000000ull), (unsigned)rec_count(rec), chain);
  }
  ((rec_fn)(uintptr_t)g_tramp_clr)(rec, unused);
}

void setcount_handler(void* rec, uint64_t n)
{
  uintptr_t ra = (uintptr_t)__builtin_return_address(0);
  if (rec && european(rec_id(rec))) {
    run_flush();
    logf("fl26swiss: watch reg %u -- count set %u -> %u by %llx", (unsigned)rec_id(rec),
         (unsigned)rec_count(rec), (unsigned)(n & 0x7f), (unsigned long long)(ra - g_base + 0x140000000ull));
  }
  ((rec_fn)(uintptr_t)g_tramp_set)(rec, n);
}

#define SEED_RVA   0x155cd30
#define GDRAW_RVA  0x15485c0
#define SETCL_RVA  0x1522b50
#define SEASONPASS_SETCL_RET 0x135c083
static const unsigned char SIG_SEED[15] = {
  0,0,0, 0, 0,0,0,0, 0,0,0,0,0,0,0 };
static const unsigned char SIG_GDRAW[16] = {
  0,0,0, 0, 0,0,0,0, 0,0,0,0,0,0,0,0 };
typedef struct { uint32_t* b; uint32_t* e; uint32_t* c; } u32vec;
typedef char (*seed_fn)(uint64_t id, u32vec* list);
typedef void (*gdraw_fn)(uint64_t id, u32vec* list, uint64_t flag);
typedef void (*setcl_fn)(uint64_t id, u32vec* list, uint64_t flag);
unsigned char* g_tramp_seed = 0;
unsigned char* g_tramp_gdraw = 0;
static uint16_t phase_row(uint16_t id)
{
  if (g_native_uefa && (id == 3 || id == 5)) return 0xffff;
  return id == 3 ? 1027 : id == 5 ? 1029 : id == UECL_REG ? UECL_ROW : 0xffff;
}
#define OWNER_RVA  0x14b6a60
#define GETREC_RVA 0x14bb000
#define FIELD 36
typedef void* (*owner_fn)(void);
typedef void* (*getrec_fn)(void* blk, uint64_t id);

static unsigned char* get_rec(uint16_t id)
{
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  if (!o) return 0;
  void* blk = *(void**)(o + 0x48);
  unsigned char* r = blk ? (unsigned char*)((getrec_fn)(uintptr_t)(g_base + GETREC_RVA))(blk, id) : 0;
  return r && *(uint16_t*)r == id ? r : 0;
}
static uint32_t* rec_clubs(unsigned char* rec) { return (uint32_t*)(rec + 0x170); }

static int same_club(uint32_t a, uint32_t c)
{
  if ((a >> 14) && (c >> 14)) return (a >> 14) == (c >> 14);
  return (a & 0x3fff) == (c & 0x3fff);
}
static int has_club(const uint32_t* a, size_t n, uint32_t c)
{
  for (size_t i = 0; i < n; i++) if (same_club(a[i], c)) return 1;
  return 0;
}

static int table_of_clubs(const unsigned char* t, unsigned rows, const uint32_t* want, unsigned nwant)
{
  for (unsigned k = 0; k < rows; k++) if (!has_club(want, nwant, *(const uint32_t*)(t + k * 20))) return 0;
  return 1;
}

static uint32_t g_moved[FIELD]; static unsigned g_nmoved = 0;

static uint32_t g_spill[48]; static unsigned g_nspill = 0;

char seed_handler(uint64_t id, u32vec* list)
{
  uint16_t r = (uint16_t)id;
  if (phase_row(r) == 0xffff || !list || !list->b) return ((seed_fn)(uintptr_t)g_tramp_seed)(id, list);
  uint32_t keep[64]; size_t n = (size_t)(list->e - list->b); if (n > 64) n = 64;
  memcpy(keep, list->b, n * 4);
  char ok = ((seed_fn)(uintptr_t)g_tramp_seed)(id, list);
  size_t after = list->b ? (size_t)(list->e - list->b) : 0;
  if (after == 0 && n && list->b && (size_t)(list->c - list->b) >= n) {
    memcpy(list->b, keep, n * 4); list->e = list->b + n;
    logf("fl26swiss: reg %u -- seeding emptied the list of %u; put back in entry order", (unsigned)r, (unsigned)n);
  } else
    logf("fl26swiss: reg %u -- seeding %u -> %u clubs", (unsigned)r, (unsigned)n, (unsigned)after);

  if (r == 5 && list->b) {
    unsigned char* rec = get_rec(5);
    size_t m = (size_t)(list->e - list->b), direct = rec ? rec_count(rec) : m;
    if (direct > m) direct = m;
    size_t losers = m - direct, w = 0, dropped = 0, removed = 0;
    size_t keep_direct = losers < FIELD ? FIELD - losers : 0;
    uint32_t* a = list->b;
    g_nspill = 0;
    for (size_t i = 0; i < m; i++) {
      if (i < direct && has_club(g_moved, g_nmoved, a[i])) { removed++; continue; }
      if (i < direct && (w >= keep_direct)) { dropped++; if (g_nspill < 48) g_spill[g_nspill++] = a[i]; continue; }
      a[w++] = a[i];
    }
    list->e = list->b + w;
    logf("fl26swiss: reg 5 -- %u moved up to the Champions League taken out, %u direct entrants over the 36 left out; %u clubs",
         (unsigned)removed, (unsigned)dropped, (unsigned)w);
  }
  return ok;
}

static u32vec* access_list(uint16_t r, uint64_t flag);
static int assoc_source(uint16_t source);
static int g_confed_n;
static int confed_of(int f);
static int team_country(void* blk, uint32_t club);
static uint32_t conmebol_fallback(void* blk, const uint32_t* taken, unsigned nt);
static int lib_path_has(uint32_t c);
static int libq_f3_ready(void);
static uint32_t knockout_runner_now(uint16_t reg);
static uint32_t ccup_ko_winner(uint16_t reg);
static unsigned lib9_titleholders(uint32_t holder[2]);
static int modern_conmebol(void);
static void lib9_clean(u32vec* list);
static void lib9_holders(u32vec* list);
static int fe_lib9(u32vec* list);
static void cont_swap(uint16_t id, u32vec* list, const char* where);
static unsigned world_cup_clubs(uint32_t* out, unsigned cap);
static int cont_comp(uint16_t id);
static int today(void);
void gdraw_handler(uint64_t id, u32vec* list, uint64_t flag)
{
  uint16_t r = (uint16_t)id, row = phase_row(r);
  if (row == 0xffff) {
    if (g_native_uefa && (r == 3 || r == 5)) {
      u32vec* acc = access_list(r, flag);
      if (acc) list = acc;
      logf("fl26swiss: reg %u -- FL27's own group draw, %s (%u clubs)", (unsigned)r,
           acc ? "with the access list" : "with the game's list", (unsigned)(list && list->b ? list->e - list->b : 0));
      ((gdraw_fn)(uintptr_t)g_tramp_gdraw)(id, list, flag);
      return;
    }
    cont_swap(r, list, "group draw");
    if (r == 9) fe_lib9(list);
    ((gdraw_fn)(uintptr_t)g_tramp_gdraw)(id, list, flag);
    return;
  }
  u32vec* acc = access_list(r, flag);
  if (acc) list = acc;
  g_expect_group = row; g_group_cleared = 0;
  ((gdraw_fn)(uintptr_t)g_tramp_gdraw)(id, list, flag);
  g_expect_group = 0xffff;
  size_t n = list && list->b ? (size_t)(list->e - list->b) : 0;
  if (!g_group_cleared && n) {
    logf("fl26swiss: reg %u -- group draw left reg %u empty; giving it all %u clubs", (unsigned)r, (unsigned)row, (unsigned)n);
    ((setcl_fn)(uintptr_t)(g_base + SETCL_RVA))(row, list, flag & 0xff);
    run_flush();
  } else
    logf("fl26swiss: reg %u -- group draw %s reg %u (%u clubs in)", (unsigned)r, g_group_cleared ? "filled" : "skipped", (unsigned)row, (unsigned)n);

  if (r == 3) {
    unsigned char *uel = get_rec(5), *ucl = get_rec(3), *ph = get_rec(1027);
    g_nmoved = 0;
    if (uel && ucl && ph) {
      unsigned have = rec_count(ph), nu = rec_count(uel);
      for (unsigned i = 0; i < nu && have + g_nmoved < FIELD; i++) {
        uint32_t c = rec_clubs(uel)[i];
        if (has_club(rec_clubs(ph), rec_count(ph), c)) continue;
        g_moved[g_nmoved++] = c;
      }
      for (unsigned i = 0; i < g_nmoved; i++) {
        ((rec_fn)(uintptr_t)(g_base + 0x14c9a10))(ucl, g_moved[i]);
        ((rec_fn)(uintptr_t)(g_base + 0x14c9a10))(ph, g_moved[i]);
      }
      run_flush();
      logf("fl26swiss: reg 3 -- topped up with %u club(s) from the Europa League list: reg 1027 now %u",
           g_nmoved, rec_count(ph));
    }
  }
}

#define TABLE_RVA 0x1579b90
static const unsigned char SIG_SETCL[15] = {
  0,0,0,0,0, 0,0,0,0,0, 0,0,0,0,0 };
typedef char (*setclr_fn)(uint64_t id, u32vec* list, uint64_t flag);
typedef unsigned char* (*table_fn)(uint64_t id);
unsigned char* g_tramp_setcl = 0;
#define KO_N 16

static int table_of_clubs(const unsigned char* t, unsigned rows, const uint32_t* want, unsigned nwant);

static unsigned pool_tables(uint32_t arr)
{
  unsigned n = arr < 0x39a8f0 ? (0x39a8f0 - arr) / 0x187c : 0;
  return n > 600 ? 600 : n;
}

static unsigned char* season_table_x(uint16_t reg, unsigned lo, unsigned hi, const uint32_t* want, unsigned nwant,
                                     unsigned* year_out)
{
  unsigned char* lea = (unsigned char*)(uintptr_t)(g_base + 0x158df91);
  if (lea[0] != 0 /* offline */ || lea[1] != 0 /* offline */ || lea[2] != 0 /* offline */) return 0;
  uint32_t arr; memcpy(&arr, lea + 3, 4);
  unsigned nh, nt;
  if (!fl26_standings_dimensions(g_base, arr, &nh, &nt)) return 0;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* s = o ? *(unsigned char**)(o + 0x78) : 0;
  if (!s) return 0;
  unsigned char* best = 0; unsigned brows = 0, byear = 0;
  for (unsigned h = 0; h < nh; h++)
    for (int k = 0; k < 2; k++) {
      unsigned char* slot = s + h * 0xb4 + 4 + k * 0x58;
      if (*(uint32_t*)slot == 0xffffffffu || *(uint16_t*)(slot + 4) == 0xffff) continue;
      for (int i = 0; i < 20; i++) {
        int32_t ix = *(int32_t*)(slot + 8 + 4 * i);
        if (ix == -1) break;
        if (ix < 0 || (unsigned)ix >= nt) continue;
        unsigned char* e = s + arr + (size_t)ix * 0x187c;
        if (*(uint16_t*)e != reg) continue;
        unsigned rows = *(uint32_t*)(e + 0x318 + 0x3c0);
        unsigned yr = *(uint16_t*)(e + 2);

        if (rows >= lo && rows <= hi && (yr > byear || (yr == byear && rows > brows))
            && (!want || table_of_clubs(e + 0x318, rows, want, nwant))) {
          best = e + 0x318; brows = rows; byear = yr;
        }
      }
    }
  if (year_out) *year_out = byear;
  return best;
}
static unsigned char* season_table(uint16_t reg, unsigned* year_out)
{
  return season_table_x(reg, 24, 48, 0, 0, year_out);
}

static unsigned char* lp_table(uint16_t row)
{
  unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(row);
  uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
  if (rows >= 24 && rows <= 48) return t;
  unsigned yr = 0;
  unsigned char* t2 = season_table(row, &yr);
  if (!t2) return t;
  static uint16_t said[4]; int k = row == 1027 ? 0 : row == 1029 ? 1 : row == UECL_ROW ? 2 : 3;
  if (said[k] != (uint16_t)yr) {
    said[k] = (uint16_t)yr;
    logf("fl26swiss: reg %u -- the latest season's table has %u rows; season %u's table (%u rows) is used",
         (unsigned)row, rows, yr, *(uint32_t*)(t2 + 0x3c0));
  }
  return t2;
}

#define LB_GOALS   0xad8
#define LB_ASSISTS 0xe04
#define LB_ROWS    40

static unsigned char* stage_table(uint16_t reg, unsigned most, unsigned* year_out)
{
  unsigned char* lea = (unsigned char*)(uintptr_t)(g_base + 0x158df91);
  if (lea[0] != 0 /* offline */ || lea[1] != 0 /* offline */ || lea[2] != 0 /* offline */) return 0;
  uint32_t arr; memcpy(&arr, lea + 3, 4);
  unsigned nh, nt;
  if (!fl26_standings_dimensions(g_base, arr, &nh, &nt)) return 0;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* s = o ? *(unsigned char**)(o + 0x78) : 0;
  if (!s) return 0;
  unsigned char* best = 0; unsigned byear = 0;
  for (unsigned h = 0; h < nh; h++)
    for (int k = 0; k < 2; k++) {
      unsigned char* slot = s + h * 0xb4 + 4 + k * 0x58;
      if (*(uint32_t*)slot == 0xffffffffu || *(uint16_t*)(slot + 4) == 0xffff) continue;
      for (int i = 0; i < 20; i++) {
        int32_t ix = *(int32_t*)(slot + 8 + 4 * i);
        if (ix == -1) break;
        if (ix < 0 || (unsigned)ix >= nt) continue;
        unsigned char* e = s + arr + (size_t)ix * 0x187c;
        unsigned yr = *(uint16_t*)(e + 2);
        if (*(uint16_t*)e != reg || yr == 0xffff || (most && yr > most)) continue;
        if (!best || yr > byear) { best = e; byear = yr; }
      }
    }
  if (year_out) *year_out = byear;
  return best;
}
typedef struct { uint32_t a, player, club, rank, n; } lb_row_t;

static unsigned lb_add(unsigned char* dst, const unsigned char* src)
{
  lb_row_t all[2 * LB_ROWS];
  unsigned nd = *(uint32_t*)(dst + 0x320), ns = *(const uint32_t*)(src + 0x320), n = 0;
  if (nd > LB_ROWS) nd = LB_ROWS;
  if (ns > LB_ROWS) ns = LB_ROWS;
  memcpy(all, dst, nd * sizeof(lb_row_t));
  n = nd;
  for (unsigned i = 0; i < ns; i++) {
    lb_row_t r; memcpy(&r, src + i * sizeof(lb_row_t), sizeof r);
    unsigned j = 0;
    while (j < n && all[j].player != r.player) j++;
    if (j < n) all[j].n += r.n;
    else all[n++] = r;
  }
  for (unsigned i = 1; i < n; i++) {
    lb_row_t r = all[i]; unsigned j = i;
    while (j && all[j - 1].n < r.n) { all[j] = all[j - 1]; j--; }
    all[j] = r;
  }
  if (n > LB_ROWS) n = LB_ROWS;
  for (unsigned i = 0; i < n; i++) all[i].rank = i && all[i].n == all[i - 1].n ? all[i - 1].rank : i + 1;
  memcpy(dst, all, n * sizeof(lb_row_t));
  *(uint32_t*)(dst + 0x320) = n;
  return n;
}

static void lb_carry(const char* name, uint16_t from, uint16_t to)
{
  unsigned yt = 0, yf = 0;
  unsigned char* t = stage_table(to, 0, &yt);
  unsigned char* f = t ? stage_table(from, yt, &yf) : 0;
  if (!t || !f || yt - yf > 1) {
    logf("fl26swiss: %s scorers -- reg %u's table %s (season %u), reg %u's %s (season %u); nothing carried",
         name, (unsigned)to, t ? "found" : "not found", yt, (unsigned)from, f ? "found" : "not found", yf);
    return;
  }
  *(uint32_t*)(t + LB_GOALS + 0x320) = 0;
  *(uint32_t*)(t + LB_ASSISTS + 0x320) = 0;
  unsigned g = lb_add(t + LB_GOALS, f + LB_GOALS), a = lb_add(t + LB_ASSISTS, f + LB_ASSISTS);
  logf("fl26swiss: %s scorers carried from reg %u (season %u) into reg %u (season %u): %u goal rows, %u assist rows",
       name, (unsigned)from, yf, (unsigned)to, yt, g, a);
}
static uint16_t ko_row(uint16_t id)
{
  if (g_native_uefa && (id == 4 || id == 6)) return 0xffff;
  return id == 4 ? 1027 : id == 6 ? 1029 : id == UECL_KO ? UECL_ROW : 0xffff;
}

static const int KO_ORDER[KO_N] = { 0, 15, 7, 8, 3, 12, 4, 11, 1, 14, 6, 9, 2, 13, 5, 10 };

static int cwc_world(void);
static char cwc_setcl(uint64_t id, u32vec* list, uint64_t flag);
static u32vec* cwc_game_champions(u32vec* list);
static void cont_note(uint16_t id, void* vec);
static uint32_t canon_club(uint32_t h);
static const char* club_note(uint32_t h, char* buf, size_t cap);
typedef struct split_s split_t;
static int split_part(uint16_t id, const split_t** out);
static int q_setcl(uint16_t r, uint64_t id, uint64_t flag, char* ok);
static void split_regular_clubs(uint16_t r, const split_t* s, u32vec* list);
#define RIGHT_RVA 0x15799e0
#define NOCLUB_RVA 0x351ae44
typedef uint32_t* (*right_fn)(uint32_t* out, uint64_t source, uint32_t type);

#define MAX_CAL_SCUPS 32
typedef struct { uint16_t reg, league, cup; } cal_scup_t;
static cal_scup_t g_cal_scup[MAX_CAL_SCUPS];
static int g_ncal_scup = 0;

static const cal_scup_t* calendar_scup(uint16_t reg)
{
  for (int i = 0; i < g_ncal_scup; i++)
    if (g_cal_scup[i].reg == reg) return &g_cal_scup[i];
  return 0;
}

static uint32_t calendar_scup_right(uint16_t source, uint32_t type)
{
  uint32_t c = 0;
  ((right_fn)(uintptr_t)(g_base + RIGHT_RVA))(&c, source, type);
  if (c == *(uint32_t*)(g_base + NOCLUB_RVA) || !(c >> 14)) return 0;
  return c;
}

__declspec(dllexport) int fl26_swiss_calendar_supercups(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  int k = 0;
  for (int i = 0; i < n && k < MAX_CAL_SCUPS; i++) {
    uint16_t reg = v[3 * i], league = v[3 * i + 1], cup = v[3 * i + 2];
    if (!reg || !league || !cup) continue;
    int dup = 0;
    for (int j = 0; j < k; j++) if (g_cal_scup[j].reg == reg) dup = 1;
    if (dup) continue;
    g_cal_scup[k].reg = reg;
    g_cal_scup[k].league = league;
    g_cal_scup[k].cup = cup;
    k++;
  }
  g_ncal_scup = k;
  logf("fl26swiss: %d calendar-year Super Cup(s) configured", k);
  return k;
}

static cal_scup_t g_aug_scup[MAX_CAL_SCUPS];
static int g_naug_scup = 0;

__declspec(dllexport) int fl26_swiss_aug_supercups(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  int k = 0;
  for (int i = 0; i < n && k < MAX_CAL_SCUPS; i++) {
    uint16_t reg = v[3 * i], league = v[3 * i + 1], cup = v[3 * i + 2];
    if (!reg || !league) continue;
    int dup = 0;
    for (int j = 0; j < k; j++) if (g_aug_scup[j].reg == reg) dup = 1;
    if (dup) continue;
    g_aug_scup[k].reg = reg;
    g_aug_scup[k].league = league;
    g_aug_scup[k].cup = cup;
    k++;
  }
  g_naug_scup = k;
  logf("fl26swiss: %d August-May Super Cup(s) of added leagues configured", k);
  return k;
}

char setcl_handler(uint64_t id, u32vec* list, uint64_t flag)
{
  uint16_t r = (uint16_t)id, row = ko_row(r);
  const cal_scup_t* cs = calendar_scup(r);
  if (cs && list && list->b && list->e >= list->b && list->e - list->b == 2) {
    uint32_t champion = calendar_scup_right(cs->league, 13);
    uint32_t runner   = calendar_scup_right(cs->league, 14);
    uint32_t cupwin   = calendar_scup_right(cs->cup, 0);

    if (champion && cupwin) {
      uint32_t opponent =
        ((champion >> 14) == (cupwin >> 14)) ? runner : cupwin;

      if (opponent && (opponent >> 14) != (champion >> 14)) {
        uint32_t clubs[2] = { champion, opponent };
        u32vec fixed = { clubs, clubs + 2, clubs + 2 };
        logf("fl26swiss: calendar Super Cup %u -- league %u champion %u v %s %u",
             (unsigned)cs->reg, (unsigned)cs->league, champion >> 14,
             (champion >> 14) == (cupwin >> 14) ? "league runner-up" : "cup winner",
             opponent >> 14);
        return ((setclr_fn)(uintptr_t)g_tramp_setcl)(id, &fixed, flag);
      }
    }
  }

  if (r == 9 && list && list->b && list->e > list->b) lib9_clean(list);
  if (r == 1 && cwc_world()) return cwc_setcl(id, list, flag);
  if (r == 1 && list && list->b && list->e > list->b) list = cwc_game_champions(list);
  if (is_playoff(r)) { char ok; if (q_setcl(r, id, flag, &ok)) return ok; }

  const split_t* sp;
  if (r > 175 && list && list->b && list->e > list->b && split_part(r, &sp) == 2)
    split_regular_clubs(r, sp, list);
  if (r > 175 && list && list->b && list->e > list->b && split_part(r, &sp) >= 2) {
    int bad = 0; uint32_t was = 0, now = 0;
    for (uint32_t* p = list->b; p < list->e; p++) {
      uint32_t c = canon_club(*p);
      if (c == *p) continue;
      if (!bad++) { was = *p; now = c; }
      *p = c;
    }
    char note[48];
    if (bad)
      logf("fl26swiss: set_clubs reg %u -- %d of %u club(s) did not name their team record (%08x: %s -> %08x); rewritten",
           (unsigned)r, bad, (unsigned)(list->e - list->b), was, club_note(was, note, sizeof note), now);
    else
      logf("fl26swiss: set_clubs reg %u -- %u club(s) on day %d, all name their team record (%08x ...)",
           (unsigned)r, (unsigned)(list->e - list->b), today(), list->b[0]);
  }
  if (r == 10 || r == 16 || cont_comp(r) >= 0) {
    logf("fl26swiss: set_clubs reg %u -- %u club(s) on day %d, from %llx", (unsigned)r,
         (unsigned)(list && list->b ? list->e - list->b : 0), today(),
         (unsigned long long)((uintptr_t)__builtin_return_address(0) - g_base + 0x140000000ull));
    cont_swap(r, list, "set_clubs");
    if (r == 9 && list && list->b && list->e > list->b) lib9_holders(list);
    if (r == 9) fe_lib9(list);
  }
  size_t n = list && list->b ? (size_t)(list->e - list->b) : 0;
  if (r == 53 || r == 123)
    logf("fl26swiss: set_clubs cup reg %u -- %u club(s) on day %d, from %llx, first %08x last %08x", (unsigned)r,
         (unsigned)n, today(), (unsigned long long)((uintptr_t)__builtin_return_address(0) - g_base + 0x140000000ull),
         n ? list->b[0] : 0, n ? list->b[n - 1] : 0);
  if (row != 0xffff && n) {
    unsigned char* ph = get_rec(row);
    unsigned char* t = ph && rec_count(ph) >= FL26_SWISS_MIN_CLUBS ? lp_table(row) : 0;
    uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
    if (rows >= KO_N && rows <= 48) {
      static uint32_t buf[KO_N];
      for (int i = 0; i < KO_N; i++) buf[i] = *(uint32_t*)(t + KO_ORDER[i] * 20);
      u32vec v = { buf, buf + KO_N, buf + KO_N };
      logf("fl26swiss: reg %u -- the game offered %u club(s); giving it the top %d of reg %u's table of %u",
           (unsigned)r, (unsigned)n, KO_N, (unsigned)row, (unsigned)rows);
      for (int i = 0; i < 4; i++) {
        const uint32_t* a = (const uint32_t*)(t + i * 20);
        logf("fl26swiss:   rank %d row %08x %08x %08x %08x %08x", i + 1, a[0], a[1], a[2], a[3], a[4]);
      }
      const uint32_t* z = (const uint32_t*)(t + (KO_N - 1) * 20);
      logf("fl26swiss:   rank %d row %08x %08x %08x %08x %08x", KO_N, z[0], z[1], z[2], z[3], z[4]);
      char ok = ((setclr_fn)(uintptr_t)g_tramp_setcl)(id, &v, flag);
      run_flush();
      return ok;
    }
    logf("fl26swiss: reg %u -- %u club(s) offered, but reg %u has no table of %d (rows %u); left to the game",
         (unsigned)r, (unsigned)n, (unsigned)row, FIELD, (unsigned)rows);
  }
  return ((setclr_fn)(uintptr_t)g_tramp_setcl)(id, list, flag);
}

#define PROG_RVA   0x1345cc0
#define PUSH16_RVA 0x0cc7f20
#define START_RVA  0x1590420
static const unsigned char SIG_PROG[15] = {
  0,0,0, 0, 0,0, 0,0, 0,0,0, 0,0,0,0 };
typedef char (*prog_fn)(void* ctx, uint64_t id, void* started);
typedef void (*push16_fn)(void* vec, const uint16_t* v);
typedef char (*start_fn)(uint64_t id);
unsigned char* g_tramp_prog = 0;
static uint32_t g_uecl_list[48]; static unsigned g_uecl_n = 0;
static unsigned char g_prog_seen[1024];

static char start_stage(void* started, uint16_t id)
{
  if (started) ((push16_fn)(uintptr_t)(g_base + PUSH16_RVA))(started, &id);
  char ok = ((start_fn)(uintptr_t)(g_base + START_RVA))(id);
  logf("fl26swiss: reg %u started (0x141590420 -> %d)", (unsigned)id, (int)ok);
  return ok;
}

#define FINDREC_RVA 0x14bc860
typedef void* (*findrec_fn)(void* blk, uint64_t id);
static uint32_t club_of_id(uint32_t c);

static uint32_t full_club(uint32_t c)
{
  return club_of_id(c);
}

static uint32_t club_of_id(uint32_t c)
{
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  if (!blk) return 0;
  for (unsigned id = 1; id < 1023; id++) {
    unsigned char* r = (unsigned char*)((findrec_fn)(uintptr_t)(g_base + FINDREC_RVA))(blk, id);
    if (!r) continue;
    unsigned n = rec_count(r); if (n > 48) n = 48;
    for (unsigned i = 0; i < n; i++) {
      uint32_t v = rec_clubs(r)[i];
      if ((v >> 14) == c) return v;
    }
  }
  return 0;
}

#define TEAMLOOK_SITE 0x14bb5fa
#define TEAM_STRIDE   0x690
#define CTL_OFF       0x41d
static unsigned char* team_array(uint32_t* n)
{
#ifdef FL26_RCAL_TEST
  (void)n; return 0;
#endif
  const unsigned char* c = (const unsigned char*)(g_base + TEAMLOOK_SITE);
  static int said;
  if (c[0] != 0 /* offline */ || c[1] != 0 /* offline */ || c[6] != 0 /* offline */ || c[7] != 0 /* offline */ || c[8] != 0 /* offline */
      || c[13] != 0 /* offline */ || c[14] != 0 /* offline */ || c[15] != 0 /* offline */ || *(const uint32_t*)(c + 16) != TEAM_STRIDE) {
    if (!said++) logf("fl26swiss: the team lookup is not where it was (0x1414bb5fa); club values are not checked");
    return 0;
  }
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk) return 0;
  *n = *(const uint32_t*)(blk + *(const int32_t*)(c + 2));

  static uint32_t told_n = 0; static int told = 0;
  if (*n != told_n && *n && (told++ < 20 || *n > 0x3fff)) {
    if (*n > 0x3fff)
      logf("fl26swiss: ERROR -- team table has %u records, past the 14 bits of a club value (16383): club values are NOT checked (C-10)", *n);
    else
      logf("fl26swiss: team table -- %u records of 16000 (fl26caps) and 16383 (14 bits): %u%%%s (C-10)", *n,
           *n * 100u / 16000u, *n >= 14400u ? " -- WARNING: past 90%, room for few more clubs" : "");
    told_n = *n;
  }
  if (!*n || *n > 0x3fff) return 0;
  return blk + *(const int32_t*)(c + 9);
}
static uint32_t team_at(const unsigned char* a, uint32_t i) { return *(const uint32_t*)(a + (size_t)i * TEAM_STRIDE); }
static uint32_t canon_club(uint32_t h)
{
  uint32_t n, row = h & 0x3fff, got = 0, mine = 0;
  unsigned char* a;
  if (!(h >> 14) || !(a = team_array(&n))) return h;
  if (row < n && team_at(a, row) == h) return h;
  int hits = 0;
  for (uint32_t i = 0; i < n; i++) {
    uint32_t v = team_at(a, i);
    if ((v >> 14) == (h >> 14) && (v & 0x3fff) == i) {
      if (!hits++) got = v;
      if (!mine && a[(size_t)i * TEAM_STRIDE + CTL_OFF] == 0) mine = v;
    }
  }

  return mine ? mine : hits ? got : h;
}

static int canon_list(uint32_t* a, unsigned n, const char* what, unsigned reg)
{
  int fixed = 0;
  for (unsigned i = 0; i < n; i++) {
    uint32_t c = canon_club(a[i]);
    if (c == a[i]) continue;
    char buf[48];
    logf("fl26swiss: %s %u -- club %u: %08x -> %08x (%s)", what, reg, i, a[i], c, club_note(a[i], buf, sizeof buf));
    a[i] = c; fixed++;
  }
  return fixed;
}

static const char* club_note(uint32_t h, char* buf, size_t cap)
{
  uint32_t n, row = h & 0x3fff;
  unsigned char* a = team_array(&n);
  if (!a) snprintf(buf, cap, "?");
  else if (row >= n) snprintf(buf, cap, "row %u past %u", row, n);
  else if (team_at(a, row) == h) snprintf(buf, cap, "ok");
  else snprintf(buf, cap, "row %u holds %08x", row, team_at(a, row));
  return buf;
}

static int check_reg(uint16_t reg, const char* when)
{
  unsigned char* rec = get_rec(reg);
  if (!rec) return 0;
  uint32_t* l = rec_clubs(rec);
  unsigned n = rec_count(rec);
  if (!n) while (n < 48 && l[n] != 0xffffffffu) n++;
  if (n > 48) n = 48;
  int bad = 0, tbad = 0;
  uint32_t was = 0, now = 0;
  for (unsigned i = 0; i < n; i++) {
    uint32_t c = canon_club(l[i]);
    if (c == l[i]) continue;
    if (!bad++) { was = l[i]; now = c; }
  }
  unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(reg);
  uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
  if (rows > 48) rows = 0;
  for (uint32_t i = 0; i < rows; i++) {
    uint32_t* p = (uint32_t*)(t + (size_t)i * 20);
    uint32_t c = canon_club(*p);
    if (c == *p) continue;
    if (!bad && !tbad) { was = *p; now = c; }
    tbad++;
  }
  char note[48];
  if (bad || tbad)
    logf("fl26swiss: reg %u -- %s: %d of %u listed club(s) and %d of %u table row(s) do not name their team record "
         "(%08x: %s, would be %08x)", (unsigned)reg, when, bad, n, tbad, (unsigned)rows, was,
         club_note(was, note, sizeof note), now);
  else if (n)
    logf("fl26swiss: reg %u -- %s: %u listed club(s), %u table row(s), all name their team record (%08x ...)",
         (unsigned)reg, when, n, (unsigned)rows, l[0]);
  return bad + tbad;
}

static int in_rec(uint16_t id, uint32_t c)
{
  unsigned char* r = get_rec(id);
  return r && has_club(rec_clubs(r), rec_count(r), c);
}

static uint32_t g_acc[3][FIELD]; static unsigned g_nacc[3];
static int g_access_on;
static int abs_day(void);
static int uecl_fill(void* started)
{
  unsigned char* rec = get_rec(UECL_REG);
  if (!rec || !get_rec(UECL_ROW)) { logf("fl26swiss: no Conference League in this world (reg %u)", UECL_REG); return 0; }

  static int filled_year = -1;
  int year = (abs_day() + 183) / 365;
  unsigned char* row0 = get_rec(UECL_ROW);
  if (rec_count(row0)) {
    int live = *(const uint16_t*)(row0 + 0x2fc) != 0xffff;
    if (live || filled_year == year) {
      logf("fl26swiss: row %u already holds %u clubs%s; Conference League not filled again", UECL_ROW,
           rec_count(row0), live ? " in this season" : " (filled once this season)");
      return 0;
    }
    logf("fl26swiss: row %u still holds %u club(s) of an earlier season and is in no season -- filled anew",
         UECL_ROW, rec_count(row0));
    static uint32_t none[1];
    u32vec e = { none, none, none };
    ((setcl_fn)(uintptr_t)(g_base + SETCL_RVA))(UECL_ROW, &e, 1);
    run_flush();
  }
  filled_year = year;
  static uint32_t buf[48]; unsigned n = 0, own = 0, spill = 0, loader = 0;
  uint32_t cand[160]; unsigned nc = 0;
  if (g_access_on && g_nacc[2] == FIELD) {
    for (unsigned i = 0; i < FIELD; i++) cand[nc++] = g_acc[2][i];
    own = nc;
    goto pick;
  }
  for (unsigned i = 0; i < g_nspill && nc < 160; i++) cand[nc++] = g_spill[i];
  spill = nc;
  unsigned rn = rec_count(rec);
  uint32_t mine[48]; for (unsigned i = 0; i < rn && i < 48; i++) mine[i] = rec_clubs(rec)[i];
  for (unsigned i = 0; i < rn && i < 48 && nc < 160; i++) cand[nc++] = mine[i];
  own = nc - spill;
  unsigned unresolved = 0;
  for (unsigned i = 0; i < g_uecl_n && nc < 160; i++) {
    uint32_t v = full_club(g_uecl_list[i]);
    if (v) cand[nc++] = v; else unresolved++;
  }
  loader = nc - spill - own;
  if (unresolved) logf("fl26swiss: reg %u -- %u club(s) of the loader's list are in no league list; left out", UECL_REG, unresolved);
pick:
  for (unsigned i = 0; i < nc && n < FIELD; i++) {
    uint32_t c = cand[i];
    if (!(c >> 14) || has_club(buf, n, c)) continue;
    if (in_rec(3, c) || in_rec(1027, c) || in_rec(5, c) || in_rec(1029, c)) continue;
    buf[n++] = c;
  }
  logf("fl26swiss: reg %u -- Conference League field %u (candidates: %u cut from the Europa League, %u own, %u from the loader)",
       UECL_REG, n, spill, own, loader);
  if (n < FL26_SWISS_MIN_CLUBS) { logf("fl26swiss: reg %u -- field too short, not started", UECL_REG); return 0; }
  u32vec v = { buf, buf + n, buf + n };
  ((setcl_fn)(uintptr_t)(g_base + SETCL_RVA))(UECL_REG, &v, 1);
  ((gdraw_fn)(uintptr_t)(g_base + GDRAW_RVA))(UECL_REG, &v, 1);
  run_flush();
  unsigned char* row = get_rec(UECL_ROW);
  logf("fl26swiss: reg %u now %u clubs, row %u %u", UECL_REG, rec_count(rec), UECL_ROW, row ? rec_count(row) : 0);
  start_stage(started, UECL_REG);
  return 1;
}

#define FREETAB_RVA 0x1363040
typedef char (*freetab_fn)(void* self, uint64_t id);
static int uecl_ko(void* started)
{
  unsigned char* ko = get_rec(UECL_KO);
  if (!ko) return 0;

  static int filled_year = -1;
  int year = (abs_day() + 183) / 365;
  if (rec_count(ko)) {
    if (*(const uint16_t*)(ko + 0x2fc) != 0xffff || filled_year == year) return 0;
    logf("fl26swiss: reg %u still holds %u club(s) of an earlier season and is in no season -- filled anew",
         UECL_KO, rec_count(ko));
  }
  filled_year = year;
  ((freetab_fn)(uintptr_t)(g_base + FREETAB_RVA))(0, UECL_KO);
  uint32_t one = 1; u32vec v = { &one, &one + 1, &one + 1 };
  ((setcl_fn)(uintptr_t)(g_base + SETCL_RVA))(UECL_KO, &v, 1);
  run_flush();
  logf("fl26swiss: reg %u now %u clubs", UECL_KO, rec_count(ko));
  if (!rec_count(ko)) return 0;
  start_stage(started, UECL_KO);
  return 1;
}

#ifndef TODAY_OFF
#define TODAY_OFF  0x19115e4
#endif
enum { BUILD_DAY_OFFSET = TODAY_OFF };
#undef TODAY_OFF
static uint32_t g_live_day = BUILD_DAY_OFFSET;
static uint32_t g_live_user = 0x1798ab0;
static uint32_t g_live_stride = BUILD_DAY_OFFSET == 0x19115e4 ? 0x6c4 : 0x2c4;
static uint32_t g_live_id_cap = BUILD_DAY_OFFSET == 0x19115e4 ? 792 : 280;
static uint32_t g_live_count = BUILD_DAY_OFFSET == 0x19115e4 ? 0x630 : 0x230;
static uint32_t g_live_id_width = 2;
#define TODAY_OFF g_live_day

static void read_calendar_layout(uint64_t base)
{
  g_live_day = fl26_date_offset(base, BUILD_DAY_OFFSET + 8) - 8;
  uint32_t calendar = fl26_layout_u32(base, 0x13502b3);
  uint32_t stride = fl26_layout_u32(base, 0x13502c3);
  uint32_t ids = fl26_layout_u32(base, 0x135033c);
  uint32_t count = fl26_layout_u32(base, 0x135034f);
  if (stride >= 0x2c4 && stride <= 0x10000 && ids >= 280 && ids <= 16384 &&
      (count == ids * 2u || count == ids * 4u) && count + 2u < stride &&
      calendar <= g_live_day && g_live_day - calendar == 365u * stride) {
    g_live_stride = stride;
    g_live_id_cap = ids;
    g_live_count = count;
    g_live_id_width = count / ids;
  }
  const unsigned char* user = (const unsigned char*)(uintptr_t)(base + 0xac8fe3);
  static const unsigned char user_lea[] = {0, 0, 0};
  uint32_t user_offset = fl26_layout_u32(base, 0xac8fe6);
  if (!memcmp(user, user_lea, sizeof user_lea) && user_offset >= 0x100000 && user_offset < g_live_day)
    g_live_user = user_offset;
  logf("fl26swiss: live calendar day +0x%x, stride 0x%x, %u fixtures a day (%u bytes each), user +0x%x",
       g_live_day, g_live_stride, g_live_id_cap, g_live_id_width, g_live_user);
}
#define WINNER_RVA 0x151b2e0
#define PO_MONTHS_BEFORE 180
typedef void* (*winner_fn)(uint32_t* out, uint64_t id);
static int g_po_enabled = 1;
#ifdef FL26_RCAL_TEST
int rcal_test_today(void);
#endif
static int today(void)
{
#ifdef FL26_RCAL_TEST
  return rcal_test_today();
#endif
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  return blk ? *(uint16_t*)(blk + TODAY_OFF) : -1;
}
static int po_season_half(void) { int d = today(); return d >= 0 && d < PO_MONTHS_BEFORE; }

static int g_year_off = 0, g_last_day = -1, g_timeline = 0;
static int g_new_career = 0, g_day_ticked = 0, g_first_day = -1;

static int g_built_gdate = -1, g_built_stored = 0;
static int abs_day(void)
{
  int d = today();
  if (d < 0) return d;
  if (g_last_day >= 0 && d < g_last_day) {
    if (d + 182 < g_last_day && g_last_day >= 300) g_year_off += 365;
    else {
      g_year_off += 730; g_timeline++;
      g_new_career = 0; g_day_ticked = 0; g_first_day = -1;
      g_built_gdate = -1; g_built_stored = 0;
    }
  }
  else if (g_last_day >= 0 && d > g_last_day + 182 && g_year_off >= 365) g_year_off -= 365;
  g_last_day = d;
  return d + g_year_off;
}

#define FIRST_SUMMER_END 300
static int game_date(void);
static int first_summer_over(void)
{
  int gn = game_date();
  if (gn < 0 || g_built_gdate < 0) return 0;

  return gn - g_built_gdate > (gn % 365 - FIRST_SUMMER_END + 365) % 365;
}

static int log_season(void) { int a = abs_day(); return a < 0 ? -1 : (a + 184) / 365; }
#define SAID_RESET(n) do { static int sg_ = -1000; int sk_ = log_season(); if (sk_ != sg_) { sg_ = sk_; (n) = 0; } } while (0)

static const uint16_t MONTH0[13] = { 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334, 365 };

#define JANELA_FIM(d) ((d) == 30 || (d) == 242)
#define JANELA_PERTO(d) (((d) >= 27 && (d) <= 33) || ((d) >= 239 && (d) <= 245))
static int g_test_year = 0;
static int g_sy_force = 0;
static int season_year(void)
{
  if (g_sy_force) return g_sy_force;
  if (g_test_year) return g_test_year;

  static uint64_t at = 0; static int was = 0;
  uint64_t now = GetTickCount64();
  if (at && now - at < 50) return was;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk) return was = 0;
  int t = *(uint16_t*)(blk + TODAY_OFF), y = *(uint16_t*)(blk + TODAY_OFF + 8);
  at = now;
  return was = t >= 365 || y < 1990 || y > 2200 ? 0 : t >= 175 ? y : y - 1;
}
static int dow(int y, int m, int dd)
{
  static const int T[12] = { 0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4 };
  if (m < 3) y--;
  return ((y + y / 4 - y / 100 + y / 400 + T[m - 1] + dd) + 6) % 7;
}
static int wday_in(uint32_t d, int sy)
{
  if (!sy || d >= 365) return (int)((d + 3) % 7);
  int y = d >= 181 ? sy : sy + 1, m = 1;
  while (m < 12 && d >= MONTH0[m]) m++;
  return dow(y, m, (int)(d - MONTH0[m - 1]) + 1);
}
static int wday(uint32_t d) { return wday_in(d, season_year()); }

static const char* dstr(uint32_t d, char* buf, size_t cap)
{
  static const char* const W[7] = { "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun" };
  int sy = season_year(), m = 1;
  if (d >= 365) { snprintf(buf, cap, "day %u", d); return buf; }
  while (m < 12 && d >= MONTH0[m]) m++;
  snprintf(buf, cap, "%s %02u.%02d.%d", W[wday_in(d, sy)], d - MONTH0[m - 1] + 1, m, sy ? (d >= 181 ? sy : sy + 1) : 0);
  return buf;
}

static uint32_t eday(uint32_t d)
{
  if (d >= 365) return d;
  int s = ((int)((d + 3) % 7) - wday(d) + 7) % 7;
  if (s > 3) s -= 7;
  return (uint32_t)(((int)d + s + 365) % 365);
}
static uint32_t g_rng;
static int coin(void)
{
  if (!g_rng) g_rng = (uint32_t)GetTickCount() ^ (uint32_t)__rdtsc() ^ 0x9e3779b9u;
  g_rng ^= g_rng << 13; g_rng ^= g_rng >> 17; g_rng ^= g_rng << 5;
  return (g_rng >> 7) & 1;
}

typedef struct { uint16_t league, row, po, ko; uint32_t days[2]; const char* name; } cup_t;
static const cup_t CUPS[3] = {
  { 3,        1027,     2,       4,       { 48, 55 }, "Champions League" },
  { 5,        1029,     UEL_PO,  6,       { 49, 56 }, "Europa League" },
  { UECL_REG, UECL_ROW, UECL_PO, UECL_KO, { 49, 56 }, "Conference League" },
};

static void lb_clear_phase(uint16_t row)
{
  for (int i = 0; i < 3; i++) {
    const cup_t* c = &CUPS[i];
    if (!cup_on(i) || c->row != row) continue;
    unsigned yl = 0, yr = 0;
    unsigned char* l = stage_table(c->league, 0, &yl);
    unsigned char* t = l ? stage_table(row, yl, &yr) : 0;
    if (!t || yr != yl) return;
    unsigned rows = *(uint32_t*)(t + 0x318 + 0x3c0), played = 0;
    if (rows > 48) rows = 48;
    for (unsigned j = 0; j < rows; j++) played += t[0x318 + 0x14 * j + 0x0f];
    unsigned g = *(uint32_t*)(l + LB_GOALS + 0x320), a = *(uint32_t*)(l + LB_ASSISTS + 0x320);
    if (played || (!g && !a)) return;
    *(uint32_t*)(l + LB_GOALS + 0x320) = 0;
    *(uint32_t*)(l + LB_ASSISTS + 0x320) = 0;
    logf("fl26swiss: %s scorers -- reg %u (season %u) held %u goal and %u assist rows of an older table; cleared at the draw",
         c->name, (unsigned)c->league, yl, g, a);
    return;
  }
}
static int g_po_day[3] = { -100000, -100000, -100000 };
static uint16_t tie_id(const cup_t* c, int k) { return (uint16_t)(c->po + 1024 * (k + 1)); }
static int po_available(const cup_t* c) { return get_rec(c->po) && get_rec(tie_id(c, 7)); }

static int po_start(int ci, void* started)
{
  const cup_t* c = &CUPS[ci];
  int d = today();
  int ad = abs_day();
  if (ad >= g_po_day[ci] && ad - g_po_day[ci] < 60) {
    logf("fl26swiss: %s play-off already drawn on day %d; not drawn again", c->name, d);
    return 1;
  }

  if (d > (int)c->days[1] + 14 && d < 300) {
    logf("fl26swiss: %s play-off -- day %d is past its second leg (day %u); not drawn again",
         c->name, d, (unsigned)c->days[1]);
    g_po_day[ci] = ad;
    return 1;
  }
  unsigned char* ph = get_rec(c->row);
  unsigned char* t = ph && rec_count(ph) >= 24 ? lp_table(c->row) : 0;
  uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
  if (rows < 24 || rows > 48) {
    logf("fl26swiss: %s play-off not built (table rows %u)", c->name, rows);
    return 0;
  }

  for (int k = 0; k < 8; k++)
    ((freetab_fn)(uintptr_t)(g_base + FREETAB_RVA))(0, tie_id(c, k));
  static uint32_t all[16];
  for (int b = 0; b < 4; b++) {
    int cn = coin();
    for (int j = 0; j < 2; j++) {
      int k = 2 * b + j, seed = 8 + 2 * b + j, other = 22 - 2 * b + (j ^ cn);
      all[2 * k] = *(uint32_t*)(t + other * 20);
      all[2 * k + 1] = *(uint32_t*)(t + seed * 20);
      logf("fl26swiss:   %s play-off tie %d: rank %d v rank %d", c->name, k, other + 1, seed + 1);
    }
  }
  canon_list(all, 16, "cup play-off reg", c->po);
  u32vec va = { all, all + 16, all + 16 };
  ((setclr_fn)(uintptr_t)g_tramp_setcl)(c->po, &va, 1);
  for (int k = 0; k < 8; k++) {
    u32vec v = { all + 2 * k, all + 2 * k + 2, all + 2 * k + 2 };
    ((setclr_fn)(uintptr_t)g_tramp_setcl)(tie_id(c, k), &v, 1);
  }
  run_flush();
  unsigned char* r2 = get_rec(c->po);
  logf("fl26swiss: %s play-off -- ranks 9-24 of reg %u into reg %u (%u clubs), UEFA bracket drawn; day %d",
       c->name, (unsigned)c->row, (unsigned)c->po, r2 ? rec_count(r2) : 0, d);
  g_po_day[ci] = ad;

  {
    uint16_t yr = ph ? *(uint16_t*)(ph + 0x2fc) : 0xffff;
    unsigned char* po = get_rec(c->po);
    if (yr != 0xffff && po && *(uint16_t*)(po + 0x2fc) == 0xffff) {
      int nt = 0;
      *(uint16_t*)(po + 0x2fc) = yr;
      for (int k = 0; k < 8; k++) {
        unsigned char* tr = get_rec(tie_id(c, k));
        if (tr && *(uint16_t*)(tr + 0x2fc) == 0xffff) { *(uint16_t*)(tr + 0x2fc) = yr; nt++; }
      }
      logf("fl26swiss: %s play-off reg %u was outside the season (+0x2fc 0xffff); season %u of reg %u set on it and %d tie(s) before the start, so the game does not open a %u season from today's date",
           c->name, (unsigned)c->po, (unsigned)yr, (unsigned)c->row, nt, (unsigned)yr + 1);
    }
  }
  if (start_stage(started, c->po)) lb_carry(c->name, c->league, c->po);
  return 1;
}

static int lb_has(const unsigned char* dst, const unsigned char* src)
{
  unsigned nd = *(const uint32_t*)(dst + 0x320), ns = *(const uint32_t*)(src + 0x320);
  if (nd > LB_ROWS) nd = LB_ROWS;
  if (ns > 10) ns = 10;
  for (unsigned k = 0; k < ns; k++) {
    const lb_row_t* s = (const lb_row_t*)src + k;
    unsigned i = 0;
    while (i < nd && ((const lb_row_t*)dst)[i].player != s->player) i++;
    if (i == nd || ((const lb_row_t*)dst)[i].n < s->n) return 0;
  }
  return 1;
}

static int from_league(const cup_t* c, uint16_t stage)
{
  unsigned char* r = get_rec(stage);
  unsigned char* lg = get_rec(c->league);
  if (!r || !lg || rec_count(r) != 16) return 0;
  const uint32_t* rc = rec_clubs(r); const uint32_t* lc = rec_clubs(lg);
  unsigned nl = rec_count(lg);
  for (unsigned i = 0; i < 16; i++) {
    unsigned j = 0;
    while (j < nl && !same_club(rc[i], lc[j])) j++;
    if (j == nl) return 0;
  }
  return 1;
}

static int po_running(const cup_t* c, int d)
{
  return d >= 0 && (d >= 335 || d <= (int)c->days[1] + 14) && from_league(c, c->po);
}
static int ko_running(const cup_t* c, int d)
{
  return d >= (int)c->days[0] && d <= 180 && from_league(c, c->ko);
}
static void lb_fix(const cup_t* c, uint16_t stage, int d, const char* why)
{
  unsigned yt = 0, yl = 0, yp = 0;
  unsigned char* t = stage_table(stage, 0, &yt);
  unsigned char* l = stage_table(c->league, 0, &yl);
  if (!t || !l || yt != yl) return;
  unsigned char* p = stage == c->ko ? stage_table(c->po, yt, &yp) : 0;
  if (p && yp != yt) p = 0;
  unsigned n[2] = { 0, 0 }; int fixed = 0;
  for (int k = 0; k < 2; k++) {
    unsigned off = k ? LB_ASSISTS : LB_GOALS;
    n[k] = *(uint32_t*)(t + off + 0x320);
    if (lb_has(t + off, l + off)) continue;
    if (p) n[k] = lb_add(t + off, p + off);
    if (!lb_has(t + off, l + off)) n[k] = lb_add(t + off, l + off);
    fixed = 1;
  }
  if (fixed)
    logf("fl26swiss: %s scorers -- reg %u (season %u) without the league phase's; %s and the league phase's added again (%s, day %d): %u goal rows, %u assist rows",
         c->name, (unsigned)stage, yt, p ? "the play-off's" : "nothing before it", why, d, n[0], n[1]);
}
static void lb_keep(const cup_t* c, int d)
{
  if (po_running(c, d)) lb_fix(c, c->po, d, "day loop");
  if (ko_running(c, d)) lb_fix(c, c->ko, d, "day loop");
}
#define LBBUILD_RVA 0xfbd900
static const unsigned char SIG_LBBUILD[14] = {
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
unsigned char* g_tramp_lbbuild = 0;
typedef uint64_t (*lbbuild_fn)(void*, uint64_t, void*, uint64_t);
static int cp_of_reg(uint16_t reg);
uint64_t lbbuild_handler(void* self, uint64_t reg, void* players, uint64_t a4)
{
  uint64_t r = ((lbbuild_fn)(uintptr_t)g_tramp_lbbuild)(self, reg, players, a4);
  int d = today();

  for (int i = 0; i < 3; i++) {
    const cup_t* c = &CUPS[i];
    if (!cup_on(i)) continue;
    if ((uint16_t)reg == c->po && po_running(c, d)) lb_fix(c, c->po, d, "after the game's build");
    else if ((uint16_t)reg == c->ko && ko_running(c, d)) lb_fix(c, c->ko, d, "after the game's build");
  }
  return r;
}

static uint32_t po_tie_winner(const cup_t* c, int k)
{
  uint16_t id = tie_id(c, k);
  unsigned char* r = get_rec(id);
  if (!r || rec_count(r) != 2) return 0;
  uint32_t a = rec_clubs(r)[0], b = rec_clubs(r)[1], w = 0;
  ((winner_fn)(uintptr_t)(g_base + WINNER_RVA))(&w, id);
  if ((w >> 14) && (same_club(w, a) || same_club(w, b))) return same_club(w, a) ? a : b;
  unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(id);
  uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0, top = rows == 2 ? *(uint32_t*)t : 0, two = rows == 2 ? *(uint32_t*)(t + 20) : 0;
  int by_table = rows == 2 &&
                 ((same_club(top, a) && same_club(two, b)) || (same_club(top, b) && same_club(two, a)));
  uint32_t got = by_table ? (same_club(top, a) ? a : b) : b;
  logf("fl26swiss: %s play-off tie %d -- the winner read (%08x) is neither of its clubs (%08x, %08x); %08x goes through (%s)",
       c->name, k, w, a, b, got, by_table ? "the tie's table" : "the seeded club");
  return got;
}

static int po_finish(int ci, void* started)
{
  const cup_t* c = &CUPS[ci];
  unsigned char* ph = get_rec(c->row);
  unsigned char* t = ph && rec_count(ph) >= 24 ? lp_table(c->row) : 0;
  uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
  if (rows < 24) {
    logf("fl26swiss: %s play-off ended but reg %u has no table (rows %u)", c->name, (unsigned)c->row, rows);
    return 0;
  }
  static uint32_t list[16]; int bad = 0;
  uint32_t w[8];
  for (int k = 0; k < 8; k++) {
    w[k] = po_tie_winner(c, k);
    if (!(w[k] >> 14)) bad++;
  }
  if (bad) {
    logf("fl26swiss: %s play-off -- %d tie(s) without a winner; the knockout is left to the game", c->name, bad);
    return 0;
  }

  static const int PAIR_AT[4] = { 0, 3, 1, 2 };
  for (int s = 0; s < 4; s++) {
    int p = PAIR_AT[s], b = 3 - p, top = coin(), draw = coin();
    for (int half = 0; half < 2; half++) {
      int seed = 2 * p + (half ^ top), tie = 2 * b + (half ^ top ^ draw), slot = s + 4 * half;
      list[2 * slot] = w[tie];
      list[2 * slot + 1] = *(uint32_t*)(t + seed * 20);
      logf("fl26swiss:   %s round of 16 tie %d: winner of play-off tie %d (%08x) v rank %d",
           c->name, slot, tie, w[tie], seed + 1);
    }
  }
  canon_list(list, 16, "cup round of 16 reg", c->ko);
  u32vec v = { list, list + 16, list + 16 };
  ((setclr_fn)(uintptr_t)g_tramp_setcl)(c->ko, &v, 1);
  run_flush();
  unsigned char* ko = get_rec(c->ko);
  logf("fl26swiss: %s play-off over -- reg %u now %u clubs", c->name, (unsigned)c->ko, ko ? rec_count(ko) : 0);
  if (ko && rec_count(ko)) {
    lb_keep(c, today());
    if (start_stage(started, c->ko)) lb_carry(c->name, c->po, c->ko);
    return 1;
  }
  return 0;
}

enum { UCL = 0, UEL = 1, UECL = 2, LIB = 3, LIBQ = 4, AFCL = 5, UCLQ = 10, UELQ = 11, UECLQ = 12 };

typedef struct { uint16_t reg; uint8_t rank; uint8_t comp; uint16_t alt; } access_t;
#define R_ENG 17
#define R_ITA 18
#define R_ESP 19
#define R_FRA 20
#define R_NED 21
#define R_POR 22
#define R_GER 50
#define R_GRE 117
#define R_TUR 118
#define R_SCO 134
#define R_DEN 147
#define R_BEL 155
#define R_UCLKO 4
#define R_UELKO 6
static const access_t ACCESS[] = {

  {R_UCLKO,0,UCL,R_ENG},{R_UELKO,0,UCL,R_ESP},
  {R_ENG,1,UCL},{R_ITA,1,UCL},{R_ESP,1,UCL},{R_GER,1,UCL},{R_FRA,1,UCL},{R_NED,1,UCL},{R_POR,1,UCL},
  {R_BEL,1,UCL},{R_TUR,1,UCL},
  {R_ENG,2,UCL},{R_ITA,2,UCL},{R_ESP,2,UCL},{R_GER,2,UCL},{R_FRA,2,UCL},{R_NED,2,UCL},
  {R_ENG,3,UCL},{R_ITA,3,UCL},{R_ESP,3,UCL},{R_GER,3,UCL},{R_FRA,3,UCL},
  {R_ENG,4,UCL},{R_ITA,4,UCL},{R_ESP,4,UCL},{R_GER,4,UCL},
  {R_ENG,5,UCL},{R_ESP,5,UCL},

  {R_POR,2,UCLQ},{R_SCO,1,UCLQ},{R_GRE,1,UCLQ},{R_FRA,4,UCLQ},{R_NED,3,UCLQ},{R_BEL,2,UCLQ},
  {R_DEN,1,UCLQ},{R_TUR,2,UCLQ},{R_SCO,2,UCLQ},{R_GRE,2,UCLQ},{R_POR,3,UCLQ},{R_BEL,3,UCLQ},
  {R_NED,4,UCLQ},{R_DEN,2,UCLQ},{R_TUR,3,UCLQ},{R_SCO,3,UCLQ},

  {UECL_KO,0,UEL,R_ITA},
  {R_ENG,6,UEL},{R_ITA,5,UEL},{R_ESP,6,UEL},{R_GER,5,UEL},{R_FRA,5,UEL},
  {R_ENG,7,UEL},{R_ITA,6,UEL},{R_ESP,7,UEL},{R_GER,6,UEL},{R_FRA,6,UEL},
  {R_NED,5,UEL},{R_POR,4,UEL},{R_BEL,4,UEL},
  {R_TUR,4,UEL},{R_SCO,4,UEL},{R_GRE,3,UEL},{R_DEN,3,UEL},{R_NED,6,UEL},{R_POR,5,UEL},

  {R_ENG,8,UELQ},{R_ITA,7,UELQ},{R_ESP,8,UELQ},{R_GER,7,UELQ},{R_FRA,7,UELQ},
  {R_BEL,5,UELQ},{R_TUR,5,UELQ},{R_SCO,5,UELQ},{R_GRE,4,UELQ},{R_DEN,4,UELQ},
  {R_NED,7,UELQ},{R_POR,6,UELQ},{R_BEL,6,UELQ},{R_TUR,6,UELQ},{R_GRE,5,UELQ},{R_DEN,5,UELQ},

  {R_ENG,9,UECL},{R_ITA,8,UECL},{R_ESP,9,UECL},{R_GER,8,UECL},{R_FRA,8,UECL},
  {R_NED,8,UECL},{R_POR,7,UECL},{R_BEL,7,UECL},{R_TUR,7,UECL},{R_SCO,6,UECL},{R_GRE,6,UECL},{R_DEN,6,UECL},
  {R_NED,9,UECL},{R_POR,8,UECL},{R_BEL,8,UECL},{R_TUR,8,UECL},{R_GRE,7,UECL},{R_SCO,7,UECL},{R_DEN,7,UECL},
  {R_ENG,10,UECL},

  {R_ITA,9,UECLQ},{R_ESP,10,UECLQ},{R_GER,9,UECLQ},{R_FRA,9,UECLQ},{R_NED,10,UECLQ},{R_POR,9,UECLQ},
  {R_BEL,9,UECLQ},{R_TUR,9,UECLQ},{R_GRE,8,UECLQ},{R_SCO,8,UECLQ},{R_DEN,8,UECLQ},{R_ENG,11,UECLQ},
  {R_ITA,10,UECLQ},{R_ESP,11,UECLQ},{R_GER,10,UECLQ},{R_FRA,10,UECLQ},
};
#define NACCESS (sizeof ACCESS / sizeof ACCESS[0])

#define ACCESS_MAX 1024
static access_t g_access_buf[ACCESS_MAX];
static const access_t* g_access = ACCESS;
static size_t g_naccess = NACCESS;
static int g_access_cfg = 0;
#define FINAL_MAX 40
typedef struct { uint16_t reg; uint16_t n; int day; uint32_t club[FINAL_MAX]; } final_t;

#define FINAL_N 1024
static final_t g_final[FINAL_N]; static int g_nfinal = 0;
static final_t* final_new(uint16_t reg)
{
  static int told = 0;
  if (g_nfinal >= FINAL_N) {
    if (!told) logf("fl26swiss: no room for more final tables (%d kept); reg %u and the leagues after it go by the live table", FINAL_N, (unsigned)reg);
    told = 1;
    return 0;
  }
  return &g_final[g_nfinal++];
}
static const char* COMP_NAME[3] = { "Champions League", "Europa League", "Conference League" };

typedef struct { uint16_t reg; int day; uint32_t club; } cupwin_t;
#define CUPWIN_MAX 512
static cupwin_t g_cupwin[CUPWIN_MAX]; static int g_ncupwin = 0;

#define CUPWIN_LIB_RUNNER 0xfffeu

static void state_sync(void);
static void state_store(void);
static int g_st_read_back = 0;

static uint32_t apf_copa_vencedor(int ano);
static int apf_copa_banco_ativo(void);
static int caliente_ativo(void);
static uint32_t caliente_campeao(int ano);
static int ch1_ativo(void);
static uint32_t ch1_campeao(int ano);
static int chsc_ativa(void);
static int ur_copas_ativas(void);
static uint32_t ur_copa_jan_vencedor(uint16_t rid,int ano);
static int ec27_ativo(int ano);
static uint32_t ec27_campeao(int ano);
static int apf_nb_ativa(void);
static uint32_t apf_nb_vencedor(uint16_t r,int ano);
static int tc_ativa(void);
static int tc_resultados(int ano,unsigned fase,uint32_t* w,uint32_t* l);
#define VEN_SUPER 64131u
static int ven_super_ativa(void);
static uint32_t ven_super_campeao(int ano);
static int ofi_super_ativa(void);
static uint32_t ofi_super_campeao(int ano);
static int apf_honor_ativa(void);
static uint32_t apf_super_campeao(int ano);
static int ce_ativa(void);
static uint32_t ce_campeao(uint16_t rid,int ano);
static int arg_copas_ativas(void);
static uint32_t arg_copas_campeao(uint16_t rid,int ano);
static int ca_ativa(void);
static uint32_t ca_campeao(int ano);
static int aucup_ativa(void);
static uint32_t aucup_campeao(int ano);
static int col_super_ativa(void);
static uint32_t col_super_campeao(int ano);
static int betcup_ativa(void);
static uint32_t betcup_campeao(int ano);
static int chcup_ativo(void);
static uint32_t chcup_campeao(int ano);
static int ch3_ativo(void);
static uint32_t ch3_campeao(int ano);
static int pe1_ativo(void);
static uint32_t pe1_campeao(int ano);

static uint32_t winner_now(uint16_t reg)
{
  if (reg==541 && apf_copa_banco_ativo()) return apf_copa_vencedor(orc_cal_year());
  if (reg==543 && caliente_ativo()) return caliente_campeao(orc_cal_year());
  if (reg==226 && pe1_ativo()) return pe1_campeao(orc_cal_year());
  if (reg==339 && ch3_ativo()) return ch3_campeao(orc_cal_year());
  if (reg==68 && chcup_ativo()) return chcup_campeao(orc_cal_year());
  if (reg==126 && betcup_ativa()) return betcup_campeao(orc_cal_year());
  if (reg==131 && col_super_ativa()) return col_super_campeao(orc_cal_year());
  if (reg==544 && aucup_ativa()) return aucup_campeao(orc_cal_year());
  if (reg==59 && ca_ativa()) return ca_campeao(orc_cal_year());
  if ((reg==64019 || reg==64020) && apf_nb_ativa()) return apf_nb_vencedor(reg,orc_cal_year());
  if (reg==64128 && tc_ativa()) {uint32_t w;return tc_resultados(orc_cal_year()-1,2,&w,NULL)?w:0;}
  if (reg==VEN_SUPER && ven_super_ativa()) return ven_super_campeao(orc_cal_year());
  if (reg==64127 && ofi_super_ativa()) return ofi_super_campeao(orc_cal_year());
  if (reg==542 && apf_honor_ativa()) return apf_super_campeao(orc_cal_year());
  if ((reg==539 || reg==540) && ce_ativa()) return ce_campeao(reg,orc_cal_year());
  if (reg==224 && ec27_ativo(orc_cal_year())) return ec27_campeao(orc_cal_year());
  if ((reg==92 || (reg>=64123 && reg<=64125)) && arg_copas_ativas()) return arg_copas_campeao(reg,orc_cal_year());
  if ((reg==545 || reg==64122) && ur_copas_ativas()) return ur_copa_jan_vencedor(reg,orc_cal_year());
  if (reg==67 && ch1_ativo()) return ch1_campeao(orc_cal_year());
  if (!get_rec(reg)) return 0;
  uint32_t c = 0;
  ((right_fn)(uintptr_t)(g_base + RIGHT_RVA))(&c, reg, 0);
  if (c == *(uint32_t*)(g_base + NOCLUB_RVA) || !(c >> 14)) return 0;
  return c;
}
static cupwin_t* cupwin_of(uint16_t reg)
{
  state_sync();
  for (int i = 0; i < g_ncupwin; i++) if (g_cupwin[i].reg == reg) return &g_cupwin[i];
  return 0;
}

static final_t* final_of(uint16_t reg)
{
  state_sync();
  for (int i = 0; i < g_nfinal; i++) if (g_final[i].reg == reg) return &g_final[i];
  return 0;
}

static int retained_recent(int now, int day, int max_age)
{
  return now >= day && now - day <= max_age;
}

__declspec(dllexport) int fl26_swiss_kept_table(uint32_t reg, int max_age, uint32_t* out, int cap)
{
  if (!g_base || !reg || reg > UINT16_MAX || max_age < 0 || !out || cap <= 0) return 0;
  final_t* f = final_of((uint16_t)reg);
  if (!f || !retained_recent(abs_day(), f->day, max_age)) return 0;
  int n = f->n < cap ? f->n : cap;
  memcpy(out, f->club, n * sizeof(*out));
  return n;
}

static int auf_d_promoted(uint16_t year, uint32_t* winner);
static uint16_t pacena_final(uint16_t reg);
static int co_owned_playoff(uint16_t reg);
static int ven2_playoff(uint16_t reg) { return reg==1370 && pacena_final(346)==1370; }
static uint32_t closing_playoff_winner(uint16_t reg, int max_age);
__declspec(dllexport) uint32_t fl26_swiss_kept_winner(uint32_t reg, int max_age)
{
  if (!g_base || !reg || reg > UINT16_MAX || max_age < 0) return 0;
  reg = pacena_final((uint16_t)reg);
  uint32_t live = closing_playoff_winner((uint16_t)reg, max_age);
  if (live || fl27_new_cup(reg) || ven2_playoff((uint16_t)reg) || co_owned_playoff((uint16_t)reg)) return live;
  cupwin_t* w = cupwin_of((uint16_t)reg);
  return w && retained_recent(abs_day(), w->day, max_age) ? w->club : 0;
}

static uint16_t g_keep_playoffs[CUPWIN_MAX], g_keep_leagues[FINAL_N];
static unsigned g_nkeep_playoffs, g_nkeep_leagues;

__declspec(dllexport) int fl26_swiss_keep_closure(const uint32_t* v, int n)
{
  if (!v || n < 2 || v[0] > CUPWIN_MAX || v[0] > (uint32_t)n - 2) return 0;
  unsigned nc = v[0], nl = v[1 + nc];
  if (nl > FINAL_N || nc + nl + 2 != (unsigned)n) return 0;
  for (unsigned i = 0; i < nc + nl + 2; i++)
    if (i && i != nc + 1 && (!v[i] || v[i] > UINT16_MAX)) return 0;
  for (unsigned i = 0; i < nc; i++) g_keep_playoffs[i] = (uint16_t)v[i + 1];
  for (unsigned i = 0; i < nl; i++) g_keep_leagues[i] = (uint16_t)v[nc + 2 + i];
  g_nkeep_playoffs = nc; g_nkeep_leagues = nl;
  return nc + nl;
}
#define BUILD_DAY 210

#define NEWYEAR_FROM 335
#define NEWYEAR_TO   45
static int season_played(uint16_t reg);

static int unplayed(unsigned char* rec, unsigned char* t, uint32_t rows)
{
  int listed = rec_count(rec) == rows;
  for (uint32_t k = 0; k < rows && listed; k++) listed = *(uint32_t*)(t + k * 20) == rec_clubs(rec)[k];
  for (uint32_t k = 0; k < rows && listed; k++) if (t[k * 20 + 0x0f]) listed = 0;
  return listed;
}

static int keep_final(uint16_t reg, int d, int ad)
{
  final_t* f = final_of(reg);

  if (f && ad >= f->day && ad - f->day < 60) return 0;
  unsigned char* rec = get_rec(reg);
  if (!rec) return 0;
  unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(reg);
  uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
  if (rows < 4 || rows > FINAL_MAX) return 0;

  if ((d >= BUILD_DAY && d < NEWYEAR_FROM) || unplayed(rec, t, rows)) return -1;
  if (!f) { if (!(f = final_new(reg))) return 0; f->reg = reg; }
  f->n = (uint16_t)rows; f->day = ad;
  for (uint32_t k = 0; k < rows; k++) f->club[k] = *(uint32_t*)(t + k * 20);
  return 1;
}

static void access_capture(void)
{
  int got = 0, skipped = 0, running = 0, d = today(), ad = abs_day();

  int newyear = d >= NEWYEAR_FROM || d <= NEWYEAR_TO;
  if (newyear) {
    if (modern_conmebol()) {

      const uint16_t libko = 10;
    cupwin_t* lw = cupwin_of(libko);
    if (!(lw && ad >= lw->day && ad - lw->day < 60)) {
      uint32_t lc = winner_now(libko);
      if (lc) {
        if (!lw && g_ncupwin < CUPWIN_MAX) { lw = &g_cupwin[g_ncupwin++]; lw->reg = libko; }
        if (lw) {
          lw->day = ad; lw->club = lc;
          logf("fl26swiss: access -- Libertadores holder reg %u won by %08x retained at New Year (day %d)",
               (unsigned)libko, lc, d);
        }
      }
    }

    cupwin_t* rw = cupwin_of(CUPWIN_LIB_RUNNER);
    if (!(rw && ad >= rw->day && ad - rw->day < 60)) {
      uint32_t rc = knockout_runner_now(libko);
      if (rc) {
        if (!rw && g_ncupwin < CUPWIN_MAX) {
          rw = &g_cupwin[g_ncupwin++];
          rw->reg = CUPWIN_LIB_RUNNER;
        }
        if (rw) {
          rw->day = ad; rw->club = rc;
          logf("fl26swiss: access -- Libertadores runner-up %08x retained at New Year (day %d)",
               rc, d);
        }
      }
    }
    }

    for (size_t i = 0; i < g_naccess; i++) {
      uint16_t reg = g_access[i].reg;

      if (assoc_source(reg) || !g_access[i].rank || !season_played(reg)) continue;
      int dup = 0;
      for (size_t j = 0; j < i; j++) dup |= g_access[j].rank && g_access[j].reg == reg;
      if (!dup && keep_final(reg, d, ad) > 0) got++;
    }
    if (got) logf("fl26swiss: access -- New Year: final tables of %d league(s) kept on day %d", got, d);
    return;
  }
  if (d < 140 || d > 230) return;
  for (size_t i = 0; i < g_naccess; i++) {
    uint16_t reg = g_access[i].reg;
    if (assoc_source(reg)) continue;
    if (g_access[i].rank && !season_played(reg)) {
      final_t* f = final_of(reg);
      if (f && ad >= f->day && ad - f->day < 250) { running++; continue; }
    }
    if (!g_access[i].rank) {
      cupwin_t* w = cupwin_of(reg);
      if (w && ad >= w->day && ad - w->day < 60) continue;
      uint32_t c = winner_now(reg);
      if (!c) continue;
      if (!w) { if (g_ncupwin >= CUPWIN_MAX) continue; w = &g_cupwin[g_ncupwin++]; w->reg = reg; }
      w->day = ad; w->club = c;
      logf("fl26swiss: access -- cup reg %u won by %08x (day %d)", (unsigned)reg, c, d);
      continue;
    }
    int r = keep_final(reg, d, ad);
    got += r > 0; skipped += r < 0;
  }
  if (got) logf("fl26swiss: access -- final tables of %d league(s) kept on day %d", got, d);
  if (skipped) logf("fl26swiss: access -- %d table(s) with no match played yet not kept (day %d)", skipped, d);
  if (running) logf("fl26swiss: access -- %d league(s) mid-season: their New Year table stands (day %d)", running, d);
}

static uint16_t g_kcup_reg = 0;
static uint32_t cup_winner_within(uint16_t reg, int maxage)
{
  reg = pacena_final(reg);
  if (fl27_new_cup(reg) || ven2_playoff(reg) || co_owned_playoff(reg)) return closing_playoff_winner(reg, maxage);
  if (g_kcup_reg && reg == g_kcup_reg && maxage < 330) maxage = 330;
  cupwin_t* w = cupwin_of(reg);
  int d = abs_day();
  if (w && d >= w->day && d - w->day < maxage) return w->club;
  return ccup_ko_winner(reg);
}
static uint32_t cup_winner(uint16_t reg) { return cup_winner_within(reg, 120); }

__declspec(dllexport) uint32_t fl26_swiss_cup_winner(uint16_t reg) { return cup_winner_within(reg, 200); }

static uint32_t cal_cup_winner(uint16_t reg)
{
  uint32_t c = winner_now(reg);
  return c ? c : cup_winner_within(reg, 330);
}

#define TEAMGET_RVA   0x14bb580
#define PLAYERGET_RVA 0x14bb2a0
typedef unsigned char* (*teamget_fn)(void* blk, uint64_t handle);
typedef unsigned char* (*playerget_fn)(void* blk, uint64_t handle);
static const uint8_t AB_OUT[20][2] = {
  {0x03,0},{0x06,5},{0x05,6},{0x08,0},{0x09,6},{0x0a,5},{0x08,7},{0x0c,0},{0x0e,5},{0x10,0},
  {0x14,7},{0x18,7},{0x18,0},{0x19,6},{0x15,6},{0x16,5},{0x1a,5},{0x04,0},{0x0c,7},{0x0d,6} };
static const uint8_t AB_GK[5][2] = { {0x04,7},{0x10,7},{0x11,6},{0x12,5},{0x14,0} };
static int ab7(const unsigned char* p, const uint8_t* bs) { return ((p[bs[0]] | p[bs[0] + 1] << 8) >> bs[1]) & 0x7f; }
static void sort_desc(int* v, int n)
{
  for (int i = 1; i < n; i++) { int x = v[i], j = i; while (j > 0 && v[j - 1] < x) { v[j] = v[j - 1]; j--; } v[j] = x; }
}

static int player_value(const unsigned char* p, int* gk)
{
  int s = 0;
  *gk = ((p[7] >> 4) & 0xf) == 0;
  if (*gk) { for (int i = 0; i < 5; i++) s += ab7(p, AB_GK[i]); return s * 2; }
  int v[20];
  for (int i = 0; i < 20; i++) v[i] = ab7(p, AB_OUT[i]);
  sort_desc(v, 20);
  for (int i = 0; i < 10; i++) s += v[i];
  return s;
}

static int club_strength(void* blk, uint32_t club)
{
  unsigned char* t = ((teamget_fn)(uintptr_t)(g_base + TEAMGET_RVA))(blk, club);
  if (!t || *(uint32_t*)t >> 14 != club >> 14) return 0;
  int n = t[0x426] & 0x7f, gk = 0, of[128], nof = 0;
  for (int k = 0; k < n; k++) {
    uint64_t h = *(uint64_t*)(t + 0x14c + 8 * k);
    unsigned char* p = ((playerget_fn)(uintptr_t)(g_base + PLAYERGET_RVA))(blk, h);
    if (!p || *(uint32_t*)(p + 0x30) != (uint32_t)(h >> 32)) continue;
    int g, v = player_value(p, &g);
    if (g) { if (v > gk) gk = v; } else of[nof++] = v;
  }
  if (!gk || nof < 10) return 0;
  sort_desc(of, nof);
  int s = gk;
  for (int i = 0; i < 10; i++) s += of[i];
  return s / 11;
}
#define SEED_N 256
static final_t g_seed[SEED_N]; static int g_nseed = 0;

#define ASSOC_SOURCE       0x8000u
#define ASSOC_COUNTRY_MASK 0x01ffu
#define ASSOC_POOL_LATAM   73
#define ASSOC_MIN_SQUAD    18
static int assoc_source(uint16_t source)
{
  return (source & ASSOC_SOURCE) && !(source & ~(ASSOC_SOURCE | ASSOC_COUNTRY_MASK))
         && (source & ASSOC_COUNTRY_MASK);
}
static int assoc_country(uint16_t source) { return source & ASSOC_COUNTRY_MASK; }

static int club_pool(void* blk, uint32_t c, int pool);
static final_t* assoc_seed(uint16_t source)
{
  if (!assoc_source(source)) return 0;
  state_sync();
  int d = abs_day();
  final_t* f = 0;
  for (int i = 0; i < g_nseed; i++) if (g_seed[i].reg == source) f = &g_seed[i];
  if (f && d >= f->day && d - f->day < 120) return f->n ? f : 0;

  uint32_t na = 0;
  unsigned char* a = team_array(&na);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  if (!a || !blk) return 0;
  if (!f) { if (g_nseed >= SEED_N) return 0; f = &g_seed[g_nseed++]; f->reg = source; }
  f->day = d; f->n = 0;

  int str[FINAL_MAX], known = 0;
  unsigned n = 0;
  int country = assoc_country(source);
  for (uint32_t i = 0; i < na && n < FINAL_MAX; i++) {
    uint32_t v = team_at(a, i);
    if (v == 0xffffffffu || !(v >> 14) || (v >> 14) == 0x3ffff || (v & 0x3fff) != i) continue;
    v = canon_club(v);
    unsigned char* t = ((teamget_fn)(uintptr_t)(g_base + TEAMGET_RVA))(blk, v);
    if (!t || *(uint32_t*)t >> 14 != v >> 14) continue;
    if (((*(uint16_t*)(t + 0x418)) & 0x1ff) != country) continue;
    if (!club_pool(blk, v, ASSOC_POOL_LATAM)) continue;
    if ((t[0x426] & 0x7f) < ASSOC_MIN_SQUAD) continue;

    f->club[n] = v;
    str[n] = club_strength(blk, v);
    known += str[n] > 0;
    for (unsigned j = n; j > 0 && str[j - 1] < str[j]; j--) {
      int ss = str[j]; str[j] = str[j - 1]; str[j - 1] = ss;
      uint32_t c = f->club[j]; f->club[j] = f->club[j - 1]; f->club[j - 1] = c;
    }
    n++;
  }
  f->n = (uint16_t)n;
  if (!n) {
    logf("fl26swiss: CONMEBOL association source %u (country %d) -- no eligible Other Latin American club",
         (unsigned)source, country);
    return 0;
  }
  logf("fl26swiss: CONMEBOL association source %u (country %d) -- %u club(s), %d strength(s) read%s",
       (unsigned)source, country, n, known, known ? "" : "; stable team-array order stands");
  if (known) state_store();
  for (unsigned i = 0; i < n && i < 8; i++)
    logf("fl26swiss:   association country %d rank %u -> %08x%s%d.%d", country, i + 1, f->club[i],
         str[i] ? " strength " : " strength unreadable ", str[i] / 10, str[i] % 10);
  return f;
}

static final_t* seed_of(uint16_t reg)
{
  if (assoc_source(reg)) return assoc_seed(reg);
  state_sync();
  int d = abs_day();
  final_t* f = 0;
  for (int i = 0; i < g_nseed; i++) if (g_seed[i].reg == reg) f = &g_seed[i];
  if (f && d >= f->day && d - f->day < 120) return f->n ? f : 0;
  unsigned char* rec = get_rec(reg);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  if (!rec || !blk) return 0;
  if (!f) { if (g_nseed >= SEED_N) return 0; f = &g_seed[g_nseed++]; f->reg = reg; }
  f->day = d;
  unsigned n = rec_count(rec);
  if (n > FINAL_MAX) n = FINAL_MAX;
  int str[FINAL_MAX], known = 0;
  for (unsigned k = 0; k < n; k++) {
    f->club[k] = rec_clubs(rec)[k];
    str[k] = club_strength(blk, f->club[k]);
    known += str[k] > 0;

    for (unsigned j = k; j > 0 && str[j - 1] < str[j]; j--) {
      int s = str[j]; str[j] = str[j - 1]; str[j - 1] = s;
      uint32_t c = f->club[j]; f->club[j] = f->club[j - 1]; f->club[j - 1] = c;
    }
  }
  f->n = known ? (uint16_t)n : 0;
  if (!known) { logf("fl26swiss: first season -- reg %u: no squad could be read; list order stands", (unsigned)reg); return 0; }
  state_store();
  if (n < 3) return f;
  logf("fl26swiss: first season -- reg %u by squad strength (%d of %u read): %08x %d.%d, %08x %d.%d, %08x %d.%d ... last %08x %d.%d",
       (unsigned)reg, known, n, f->club[0], str[0] / 10, str[0] % 10, f->club[1], str[1] / 10, str[1] % 10,
       f->club[2], str[2] / 10, str[2] % 10, f->club[n - 1], str[n - 1] / 10, str[n - 1] % 10);
  return f;
}

static uint32_t access_club_kept(uint16_t reg, int rank, int* from_table, int keep)
{
  final_t* f = final_of(reg);
  int d = abs_day();

  if (f && rank <= f->n && d >= f->day && d - f->day < keep) { *from_table = 1; return canon_club(f->club[rank - 1]); }
  *from_table = 0;
  final_t* s = seed_of(reg);
  if (s) return rank <= s->n ? canon_club(s->club[rank - 1]) : 0;
  unsigned char* rec = get_rec(reg);
  if (!rec || (unsigned)rank > rec_count(rec)) return 0;
  return canon_club(rec_clubs(rec)[rank - 1]);
}
static uint32_t access_club(uint16_t reg, int rank, int* from_table) { return access_club_kept(reg, rank, from_table, 120); }
static int g_access_on = 1;

static uint32_t g_first[3][48]; static unsigned g_nfirst[3];

typedef struct { uint16_t reg; uint8_t rank; } how_t;
static how_t g_how[3][FIELD];
static int any_final_kept(void)
{
  state_sync();
  int d = abs_day();
  for (int i = 0; i < g_nfinal; i++) if (d >= g_final[i].day && d - g_final[i].day < 120) return 1;
  return 0;
}

#define Q_N 16
#define NQ 3
#define NQR 9
typedef struct { uint16_t reg; uint8_t comp, to_win, to_lose; const char* name; } qcup_t;
static const qcup_t QCUPS[NQ] = {
  { 2,       UCLQ,  UCL,  UEL,  "Champions League" },
  { UEL_PO,  UELQ,  UEL,  UECL, "Europa League" },
  { UECL_PO, UECLQ, UECL, 0xff, "Conference League" },
};
static const char* const QSTAGE[3] = { "play-off", "third qualifying round", "second qualifying round" };

static uint32_t g_qr_leg[3][2]; static int g_qr_sy = -1;
static uint32_t qr_pick(uint32_t mon, uint32_t first, uint32_t lim, int sy)
{

  static const int PREF[3] = { 2, 1, 3 };
  uint32_t best = 0;
  for (int k = 0; k < 4; k++) {
    uint32_t d = k == 0 ? (first ? first + 7 : 0) : mon + (uint32_t)PREF[k - 1];
    if (!d || d < 218 || d < mon + 1 || d > mon + 3) continue;
    if (first && (d < first + 6 || d > first + 8)) continue;
    if (lim && d > lim && best) continue;
    if (!best || (lim && best > lim && d <= lim)) best = d;
  }
  (void)sy;
  return best ? best : mon + 2;
}
static void qr_plan(void)
{
  int sy = season_year();
  if (sy == g_qr_sy && g_qr_leg[0][0]) return;
  uint32_t d = 218;
  while (d < 230 && (wday_in(d, sy) < 1 || wday_in(d, sy) > 3)) d++;
  uint32_t mon = d - (uint32_t)wday_in(d, sy);
  if (g_native_uefa) {

    mon = 218;
    while (wday_in(mon, sy) != 2) mon++;
    mon--;
    for (int st = 2; st >= 0; st--) { g_qr_leg[st][0] = mon + 1; g_qr_leg[st][1] = mon + 3; mon += 7; }
    g_qr_sy = sy;
    return;
  }
  for (int st = 2; st >= 0; st--) {

    uint32_t a = qr_pick(mon, 0, 0, sy);
    g_qr_leg[st][0] = a;
    g_qr_leg[st][1] = qr_pick(mon + 7, a, st ? 0 : eday(SWISS_DAYS[0]) + 1, sy);
    mon += 14;
  }
  g_qr_sy = sy;
}
static uint32_t qr_day(int stage, int leg) { qr_plan(); return g_qr_leg[stage][leg]; }

static uint32_t swiss_day(int i)
{
  uint32_t d = eday(SWISS_DAYS[i]);
  if (i < 2) {
    uint32_t md = eday(SWISS_DAYS[0]), last = qr_day(0, 1);
    while (md < last + 6) { md += 7; d += 7; }
  }
  return d;
}
static uint32_t g_q[NQR][Q_N]; static unsigned g_nq[NQR], g_nnew[NQR]; static int g_q_day = -100000, g_qmask = 0;
static how_t g_qhow[NQR][Q_N];
static unsigned char g_qdrawn[NQR];
static uint32_t g_qwin[NQR][Q_N / 2], g_qlose[NQR][Q_N / 2];
static how_t g_qwhow[NQR][Q_N / 2], g_qlhow[NQR][Q_N / 2];
#define QNAME(i) QCUPS[(i) % NQ].name, QSTAGE[(i) / NQ]
static uint16_t q_reg(int i) { return i < NQ ? QCUPS[i].reg : g_qreg[i]; }

static int lift_from_below(const int* order, int n_order, int o, uint16_t reg, uint32_t c)
{
  for (int o2 = o + 1; o2 < n_order; o2++) {
    int k = order[o2] < 0 ? -1 - order[o2] : -1, qi = order[o2] >= 0 ? order[o2] : -1;
    uint32_t* L = qi < 0 ? g_acc[k] : g_q[qi];
    how_t* H = qi < 0 ? g_how[k] : g_qhow[qi];
    unsigned* N = qi < 0 ? &g_nacc[k] : &g_nq[qi];
    for (unsigned i = 0; i < *N; i++) {
      if (L[i] != c) continue;
      if (H[i].reg != reg || !H[i].rank) return 0;
      static const char* const LP[3] = { "UCL", "UEL", "UECL" };
      char from[64], to[64];
      int tk = order[o] < 0 ? -1 - order[o] : -1, tq = order[o] >= 0 ? order[o] : -1;
      if (qi < 0) snprintf(from, sizeof from, "the %s league phase", LP[k]); else snprintf(from, sizeof from, "the %s %s", QNAME(qi));
      if (tq < 0) snprintf(to, sizeof to, "the %s league phase", LP[tk]); else snprintf(to, sizeof to, "the %s %s", QNAME(tq));
      logf("fl26swiss: access -- reg %u position %u goes up from %s to %s", (unsigned)H[i].reg, (unsigned)H[i].rank, from, to);
      for (unsigned m = i + 1; m < *N; m++) { L[m - 1] = L[m]; H[m - 1] = H[m]; }
      (*N)--;
      return 1;
    }
  }
  return 0;
}
static uint16_t q_tie_of(int i, int k) { return (uint16_t)(q_reg(i) + 1024 * (k + 1)); }
static uint16_t q_tie(int k) { return q_tie_of(0, k); }

static int q_of_comp(int comp)
{
  for (int p = 0; p < NQ; p++) if (QCUPS[p].comp == comp) return p;
  return -1;
}
static int q_listed(int i)
{
  for (size_t j = 0; j < g_naccess; j++) if (g_access[j].comp == QCUPS[i % NQ].comp) return 1;
  return 0;
}

static int q_world_p(int i)
{
  if (!g_access_on || !q_reg(i) || !q_listed(i)) return 0;
  if (i >= NQ && !q_world_p(i % NQ)) return 0;
  return get_rec(q_reg(i)) && get_rec(q_tie_of(i, Q_N / 2 - 1));
}

static void q_why(int i)
{
  static int said[NQR] = { -1, -1, -1, -1, -1, -1, -1, -1, -1 };
  int y = season_year();
  if (said[i] == y) return;
  said[i] = y;
  const char* why = !g_access_on ? "the access list is off" : !q_reg(i) ? "no regulation named for it"
                  : !q_listed(i) ? "no place of the access list is in it"
                  : i >= NQ && !q_world_p(i % NQ) ? "its play-off is not played"
                  : !get_rec(q_reg(i)) ? "its regulation is not found" : "its last tie is not found";
  logf("fl26swiss: %s %s not played this season: %s (reg %u, tie %u, day %d)", QNAME(i), why,
       (unsigned)q_reg(i), (unsigned)q_tie_of(i, Q_N / 2 - 1), today());
}
static int q_world(void) { return q_world_p(0); }
static int q_world_mask(void)
{
  int m = 0;
  for (int i = 0; i < NQR; i++) if (q_world_p(i)) m |= 1 << i;
  return m;
}

static int q_up(int mask, int i)
{
  for (int j = i - NQ; j >= 0; j -= NQ) if (mask >> j & 1) return j;
  return -1;
}
static int q_down(int mask, int i)
{
  int p = i % NQ, s = i / NQ;
  if (p == NQ - 1) return -2;
  if (!s) return -1;
  int j = p + 1 + NQ * (s - 1);
  return mask >> j & 1 ? j : -2;
}
static unsigned q_room(int mask, int i)
{
  unsigned n = Q_N;
  for (int j = 0; j < NQR; j++)
    if (j != i && (mask >> j & 1) && (q_up(mask, j) == i || q_down(mask, j) == i)) n -= Q_N / 2;
  return n;
}

static uint32_t q_first_leg(int i) { return qr_day(i / NQ, 0); }
static uint32_t q_fill_from(int mask, int i)
{
  uint32_t d = 0;
  for (int j = 0; j < NQR; j++)
    if (j != i && (mask >> j & 1) && (q_up(mask, j) == i || q_down(mask, j) == i)) {

      uint32_t e = qr_day(j / NQ, 1) + 1, old = j / NQ == 2 ? 226 : 237;
      if (e < old && !g_native_uefa) e = old;
      if (e > d) d = e;
    }
  return d ? d : i ? 217 : 205;
}

static int holder_in(int k, uint32_t c)
{
  for (unsigned j = 0; j < g_nacc[k]; j++) {
    uint16_t r = g_how[k][j].reg;
    if (same_club(g_acc[k][j], c) && !g_how[k][j].rank && (r == R_UCLKO || r == R_UELKO || r == UECL_KO)) {
      uint32_t w = cup_winner(r);
      return w && same_club(w, c);
    }
  }
  return 0;
}

static int in_league(uint16_t reg, uint32_t c)
{
  int ft;
  for (int rank = 1; rank <= FINAL_MAX; rank++) {
    uint32_t x = access_club(reg, rank, &ft);
    if (!x) return 0;
    if (same_club(x, c)) return 1;
  }
  return 0;
}

static int nat_places(int k, uint16_t reg)
{
  int n = 0;
  for (size_t i = 0; i < g_naccess; i++) {
    const access_t* a = &g_access[i];
    int ak = q_of_comp(a->comp) >= 0 ? q_of_comp(a->comp) : a->comp;
    if (ak != k) continue;
    if (!a->rank && (a->reg == R_UCLKO || a->reg == R_UELKO || a->reg == UECL_KO)) continue;
    if (a->rank ? a->reg == reg : a->alt == reg) n++;
  }
  return n;
}
static int nat_count(int k, uint16_t reg)
{
  int n = 0;
  if (k < 0 || k > 2) return 0;
  for (unsigned i = 0; i < g_nacc[k]; i++)
    if (g_how[k][i].reg == reg || in_league(reg, g_acc[k][i])) n++;
  for (int qi = k; qi < NQR; qi += NQ)
    for (unsigned i = 0; i < g_nq[qi]; i++)
      if (g_qhow[qi][i].reg == reg || in_league(reg, g_q[qi][i])) n++;
  return n;
}

static int q_matches(int p);
static int q_summer(void);

static void career_mark(const char* where);
static int access_build(int q, int mask)
{
  career_mark("the access list");
  uint32_t used[3 * FIELD + NQR * Q_N + 8]; unsigned nused = 0; int tables = 0, orders = 0, gaps = 0, listed = 0, held = 0;
  int on[NQR]; unsigned room[NQR];
  for (int i = 0; i < NQR; i++) { on[i] = q && (mask >> i & 1); room[i] = on[i] ? q_room(mask, i) : 0; }
  unsigned cap[3] = { FIELD, FIELD, FIELD };
  for (int p = 0; p < NQ; p++) {
    if (!on[p]) continue;
    cap[QCUPS[p].to_win] -= Q_N / 2;
    if (QCUPS[p].to_lose != 0xff) cap[QCUPS[p].to_lose] -= Q_N / 2;
  }
  g_nacc[0] = g_nacc[1] = g_nacc[2] = 0;
  for (int i = 0; i < NQR; i++) {
    if (q == 1 && on[i]) { g_nq[i] = 0; g_qdrawn[i] = 0; }
    if (q == 2 && on[i]) for (unsigned j = 0; j < g_nq[i]; j++) if (!has_club(used, nused, g_q[i][j])) used[nused++] = g_q[i][j];
  }

  if (q == 1 && q_summer()) {
    uint32_t qt[NQR][Q_N]; int filled[NQR], kept = 0;
    for (int i = 0; i < NQR; i++) {
      filled[i] = on[i] && q_matches(i) > 0;
      for (int k = 0; k < Q_N / 2 && filled[i]; k++) {
        unsigned char* t = get_rec(q_tie_of(i, k));
        if (!t || rec_count(t) != 2) filled[i] = 0;
        else { qt[i][2 * k] = rec_clubs(t)[0]; qt[i][2 * k + 1] = rec_clubs(t)[1]; }
      }
    }
    for (int i = 0; i < NQR; i++) {
      if (!filled[i]) continue;
      for (int n = 0; n < Q_N; n++) {
        uint32_t c = qt[i][n];
        if (!(c >> 14) || has_club(used, nused, c)) continue;
        used[nused++] = c;
        int fed = 0;
        for (int j = 0; j < NQR && !fed; j++)
          if (j != i && filled[j] && (q_up(mask, j) == i || q_down(mask, j) == i)) fed = has_club(qt[j], Q_N, c);
        if (!fed && g_nq[i] < room[i]) {
          g_qhow[i][g_nq[i]].reg = q_reg(i); g_qhow[i][g_nq[i]].rank = 0;
          g_q[i][g_nq[i]++] = c;
        }
      }
      kept++;
    }
    if (kept) logf("fl26swiss: access -- %d qualifying round(s) already played this summer keep their clubs", kept);
  }
  if (g_nfirst[0] + g_nfirst[1] + g_nfirst[2] && !any_final_kept() && !g_new_career) {
    static int said = 0;
    if (!said++) logf("fl26swiss: first-season list -- not a career built in this session; the list is left out");
  }

  #define QSLOT(p, out) do { out = -1; for (int s_ = 0; s_ < 3 && out < 0; s_++) { int i_ = (p) + NQ * s_; \
      if (on[i_] && g_nq[i_] < room[i_]) out = i_; } } while (0)
  int first_summer = g_new_career && !g_st_read_back && (g_first_day < 0 || abs_day() - g_first_day < 120)
                     && !first_summer_over();
  if (g_nfirst[0] + g_nfirst[1] + g_nfirst[2] && first_summer) {
    int missing = 0, twice = 0, over = 0, inq = 0;
    if (g_first_day < 0) g_first_day = abs_day();
    for (int k = 0; k < 3; k++)
      for (unsigned i = 0; i < g_nfirst[k]; i++) {
        uint32_t c = club_of_id(g_first[k][i]);
        if (!c) { missing++; logf("fl26swiss: first-season list -- team %u is not in any league of this game", g_first[k][i]); continue; }
        if (has_club(used, nused, c)) { twice++; continue; }
        if (g_nacc[k] >= cap[k]) {

          int qi = -1;
          if (q == 1) QSLOT(k, qi);
          if (qi < 0) { over++; continue; }
          g_qhow[qi][g_nq[qi]].reg = 0; g_qhow[qi][g_nq[qi]].rank = 0;
          g_q[qi][g_nq[qi]++] = c; used[nused++] = c; listed++; inq++;
          continue;
        }
        g_how[k][g_nacc[k]].reg = 0; g_how[k][g_nacc[k]].rank = 0;
        g_acc[k][g_nacc[k]++] = c; used[nused++] = c; listed++;
      }
    logf("fl26swiss: first-season list -- %u / %u / %u clubs taken (%d into the qualifying rounds, %d not in this game, %d listed twice, %d over %d)",
         g_nacc[0], g_nacc[1], g_nacc[2], inq, missing, twice, over, FIELD);
  }
  for (size_t i = 0; i < g_naccess; i++) {
    const access_t* a = &g_access[i];
    int qp = q_of_comp(a->comp), qi = -1;
    if (qp >= 0 ? q != 1 : a->comp > UECL) continue;
    if (qp >= 0) { QSLOT(qp, qi); if (qi < 0) continue; }
    uint32_t c = 0; int ft = 0;
    uint16_t reg = a->reg; int first = a->rank;
    if (!first) {
      c = cup_winner(reg);
      if (c && !has_club(used, nused, c)) ft = 1;
      else if (c && (reg == R_UCLKO || reg == R_UELKO || reg == UECL_KO)) {

        held++;
        continue;
      }
      else { c = 0; reg = a->alt; first = a->alt ? 1 : FINAL_MAX + 1; }
    }
    int vacated = 0;
    for (int rank = first; !c && rank <= FINAL_MAX; rank++) {
      c = access_club(reg, rank, &ft);
      if (!c) break;
      if (!(c >> 14) || has_club(used, nused, c)) {
        if (a->rank && qp < 0 && holder_in(a->comp, c)) { c = 0; vacated = 1; break; }
        c = 0; continue;
      }
      break;
    }
    if (vacated) { held++; continue; }
    if (!c) { gaps++; logf("fl26swiss: access -- reg %u %s %u: no club", (unsigned)a->reg, a->rank ? "position" : "winner", (unsigned)a->rank); continue; }
    if (nused >= sizeof used / sizeof used[0]) continue;
    if (qp < 0 && g_nacc[a->comp] >= cap[a->comp]) {

      if (q == 1) QSLOT(a->comp, qi);
      if (qi < 0) continue;
    }
    if (qi >= 0) {
      g_qhow[qi][g_nq[qi]].reg = a->reg; g_qhow[qi][g_nq[qi]].rank = a->rank;
      g_q[qi][g_nq[qi]++] = c; used[nused++] = c;
      if (ft) tables++; else orders++;
      continue;
    }
    g_how[a->comp][g_nacc[a->comp]].reg = a->reg; g_how[a->comp][g_nacc[a->comp]].rank = (uint8_t)(a->rank ? a->rank : 0);
    g_acc[a->comp][g_nacc[a->comp]++] = c;
    used[nused++] = c;
    if (ft) tables++; else orders++;
  }
  #undef QSLOT

  static const uint16_t RESERVE[5] = { R_ENG, R_ESP, R_ITA, R_GER, R_FRA };
  int topped = 0, lifted = 0;

  static const int ORDER[NQ + NQR] = { -1, 0, 3, 6, -2, 1, 4, 7, -3, 2, 5, 8 };
  for (int o = 0; o < NQ + NQR; o++) {
    int k = ORDER[o] < 0 ? -1 - ORDER[o] : -1, qi = ORDER[o] >= 0 ? ORDER[o] : -1;
    uint32_t* L = qi < 0 ? g_acc[k] : g_q[qi];
    how_t* H = qi < 0 ? g_how[k] : g_qhow[qi];
    unsigned* N = qi < 0 ? &g_nacc[k] : &g_nq[qi];
    unsigned C = qi < 0 ? cap[k] : q == 1 && on[qi] ? room[qi] : 0;
    int rank[5] = { 1, 1, 1, 1, 1 }, done[5] = { 0 }, cnt[5] = { 0 }, room5[5] = { 0 };
    if (*N < C)
      for (unsigned i = 0; i < *N; i++)
        for (int j = 0; j < 5; j++)
          if (H[i].reg == RESERVE[j] || in_league(RESERVE[j], L[i])) { cnt[j]++; break; }

    int capped = 0;
    if (*N < C) {
      int k3 = qi < 0 ? k : qi % NQ;
      for (int j = 0; j < 5; j++) {
        room5[j] = nat_places(k3, RESERVE[j]) - nat_count(k3, RESERVE[j]);
        if (room5[j] > 0) capped = 1;
      }
    }
    while (*N < C && nused < sizeof used / sizeof used[0]) {
      int j = -1;
      for (int r = 0; r < 5; r++) if (!done[r] && (!capped || room5[r] > 0) && (j < 0 || cnt[r] < cnt[j])) j = r;
      if (j < 0 && capped) { capped = 0; continue; }
      if (j < 0) break;
      uint32_t c = 0; int ft = 0;
      int up = 0;
      while (rank[j] <= FINAL_MAX) {
        c = access_club(RESERVE[j], rank[j]++, &ft);
        if (!c) break;
        if ((c >> 14) && !has_club(used, nused, c)) break;

        if ((c >> 14) && lift_from_below(ORDER, NQ + NQR, o, RESERVE[j], c)) { up = 1; break; }
        c = 0;
      }
      if (!c) { done[j] = 1; continue; }
      H[*N].reg = RESERVE[j]; H[*N].rank = (uint8_t)(rank[j] - 1);
      L[(*N)++] = c; topped++; cnt[j]++; room5[j]--;
      if (up) lifted++; else used[nused++] = c;
    }
  }
  if (held) logf("fl26swiss: access -- %d league place(s) left by a title holder, given to the top-up", held);
  if (topped) logf("fl26swiss: access -- %d place(s) topped up from the big five (%d by a club going up from a lower competition)", topped, lifted);
  char qs[96] = "";
  if (q == 1) {
    int n = snprintf(qs, sizeof qs, ", qualifying");
    for (int i = 0; i < NQR && n < (int)sizeof qs - 8; i++) if (on[i]) n += snprintf(qs + n, sizeof qs - n, " %u", g_nq[i]);
  } else if (q == 2) snprintf(qs, sizeof qs, " direct, the qualifying rounds' clubs left out");
  logf("fl26swiss: access -- %u / %u / %u clubs%s (%d from the first-season list, %d positions from last season's tables, %d from first-season order, %d missing)",
       g_nacc[0], g_nacc[1], g_nacc[2], qs, listed, tables, orders, gaps);
  {
    static const uint16_t BIG5[5] = { R_ENG, R_ESP, R_ITA, R_GER, R_FRA };
    char bs[256]; int bn = 0;
    for (int j = 0; j < 5 && bn < (int)sizeof bs - 40; j++)
      bn += snprintf(bs + bn, sizeof bs - bn, " reg %u %d/%d %d/%d %d/%d;", (unsigned)BIG5[j],
                     nat_count(0, BIG5[j]), nat_places(0, BIG5[j]), nat_count(1, BIG5[j]), nat_places(1, BIG5[j]),
                     nat_count(2, BIG5[j]), nat_places(2, BIG5[j]));
    logf("fl26swiss: access -- the big five, clubs/places in the three competitions:%s", bs);
  }
  for (int i = 0; i < NQR; i++) {
    if (q == 1 && on[i]) g_nnew[i] = g_nq[i];
    if (q == 1 && on[i] && g_nq[i] < room[i]) logf("fl26swiss: access -- the %s %s has only %u of its %u new club(s)", QNAME(i), g_nq[i], room[i]);
  }
  return g_nacc[0] == cap[0];
}

static uint32_t q_rand(uint32_t n) { coin(); return n ? g_rng % n : 0; }
static void q_draw(int p)
{
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  uint32_t* Q = g_q[p]; how_t* QH = g_qhow[p];
  int str[Q_N]; unsigned idx[Q_N];
  for (unsigned i = 0; i < Q_N; i++) { idx[i] = i; str[i] = blk ? club_strength(blk, Q[i]) : 0; }
  for (unsigned i = 1; i < Q_N; i++)
    for (unsigned j = i; j > 0 && str[idx[j - 1]] < str[idx[j]]; j--) { unsigned t = idx[j]; idx[j] = idx[j - 1]; idx[j - 1] = t; }
  unsigned* seed = idx; unsigned* un = idx + Q_N / 2;
  for (unsigned i = Q_N / 2 - 1; i > 0; i--) { unsigned j = q_rand(i + 1), t = un[i]; un[i] = un[j]; un[j] = t; }
  #define QLG(x) (QH[x].reg)
  for (unsigned k = 0; k < Q_N / 2; k++) {
    if (!QLG(un[k]) || QLG(un[k]) != QLG(seed[k])) continue;
    for (unsigned j = 0; j < Q_N / 2; j++) {
      if (j == k || QLG(un[j]) == QLG(seed[k]) || (QLG(un[k]) && QLG(un[k]) == QLG(seed[j]))) continue;
      unsigned t = un[k]; un[k] = un[j]; un[j] = t;
      break;
    }
  }
  #undef QLG
  uint32_t c[Q_N]; how_t h[Q_N];
  for (unsigned k = 0; k < Q_N / 2; k++) {
    c[2 * k] = Q[un[k]]; h[2 * k] = QH[un[k]];
    c[2 * k + 1] = Q[seed[k]]; h[2 * k + 1] = QH[seed[k]];
  }
  memcpy(Q, c, sizeof c); memcpy(QH, h, sizeof h);
}
static void q_draw_log(int i)
{
  q_draw(i);
  g_qdrawn[i] = 1;
  for (unsigned k = 0; k < Q_N / 2; k++)
    logf("fl26swiss:   %s %s tie %u: reg %u position %u (%08x) v reg %u position %u (%08x, seeded)", QNAME(i), k,
         (unsigned)g_qhow[i][2 * k].reg, (unsigned)g_qhow[i][2 * k].rank, g_q[i][2 * k],
         (unsigned)g_qhow[i][2 * k + 1].reg, (unsigned)g_qhow[i][2 * k + 1].rank, g_q[i][2 * k + 1]);
}

static int q_prepare(void)
{
  int ad = abs_day();
  if (g_qmask && ad >= g_q_day && ad - g_q_day < 60) return g_qmask;
  int mask = q_world_mask();
  if (!mask) return 0;
  if (!access_build(1, mask)) {
    for (int i = 0; i < NQR; i++) g_nq[i] = g_nnew[i] = 0;
    logf("fl26swiss: qualifying -- the access list came out short; the game's own play-off stands");
    return 0;
  }
  g_qmask = 0;
  for (int i = 0; i < NQR; i++) {
    if (!(mask >> i & 1)) continue;
    unsigned room = q_room(mask, i);
    if (g_nq[i] < room) { g_nq[i] = g_nnew[i] = 0; logf("fl26swiss: %s %s left out: short of clubs", QNAME(i)); continue; }
    g_qmask |= 1 << i;
    if (room == Q_N) q_draw_log(i);
    else logf("fl26swiss: %s %s -- %u new club(s), the other %u from the rounds before it", QNAME(i), room, Q_N - room);
  }
  g_q_day = ad;
  return g_qmask;
}
static int ccup_matches(uint16_t reg);

static int q_matches(int p)
{
  int m = ccup_matches(q_reg(p));
  if (m < 0) return -1;
  for (int k = 0; k < Q_N / 2; k++) { int x = ccup_matches(q_tie_of(p, k)); if (x > 0) m += x; }
  return m;
}
static int q_complete(int i);

static const char* q_dest(int i, int lose, char* buf, size_t cap)
{
  int m = g_qmask ? g_qmask : q_world_mask(), j = lose ? q_down(m, i) : q_up(m, i);
  if (j >= 0) snprintf(buf, cap, "to the %s %s", QNAME(j));
  else if (j == -2) snprintf(buf, cap, "out");
  else snprintf(buf, cap, "to the %s", COMP_NAME[lose ? QCUPS[i % NQ].to_lose : QCUPS[i % NQ].to_win]);
  return buf;
}

static int q_result(int p)
{
  uint32_t pr[Q_N]; how_t ph[Q_N]; int ties = 1, nodec = 0;

  if (p && q_matches(p) <= 0) ties = 0;
  for (int k = 0; k < Q_N / 2 && ties; k++) {
    unsigned char* t = get_rec(q_tie_of(p, k));
    if (!t || rec_count(t) != 2) ties = 0;
    else { pr[2 * k] = rec_clubs(t)[0]; pr[2 * k + 1] = rec_clubs(t)[1]; }
  }
  if (ties) {
    int same = g_nq[p] == Q_N;
    for (int i = 0; i < Q_N && same; i++) same = has_club(g_q[p], Q_N, pr[i]);
    if (!same) {
      logf("fl26swiss: %s %s -- the ties hold clubs this session did not draw; taken as they are", QNAME(p));
      memcpy(g_q[p], pr, sizeof pr); g_nq[p] = Q_N; g_qdrawn[p] = 1;
      for (int i = 0; i < Q_N; i++) { g_qhow[p][i].reg = q_reg(p); g_qhow[p][i].rank = (uint8_t)(i + 1); }
    }
    for (int i = 0; i < Q_N; i++) {
      ph[i].reg = q_reg(p); ph[i].rank = 0;
      for (int j = 0; j < Q_N; j++) if (same_club(g_q[p][j], pr[i])) { ph[i] = g_qhow[p][j]; break; }
    }
  } else {
    if (!q_complete(p)) return 0;
    memcpy(pr, g_q[p], sizeof pr); memcpy(ph, g_qhow[p], sizeof ph);
    logf("fl26swiss: %s %s -- the ties were never filled (not played); the seeded clubs go through", QNAME(p));
  }
  char wto[96], lto[96];
  q_dest(p, 0, wto, sizeof wto); q_dest(p, 1, lto, sizeof lto);
  for (int k = 0; k < Q_N / 2; k++) {
    uint32_t w = 0;
    if (ties) ((winner_fn)(uintptr_t)(g_base + WINNER_RVA))(&w, q_tie_of(p, k));
    int i = !(w >> 14) ? -1 : same_club(w, pr[2 * k]) ? 0 : same_club(w, pr[2 * k + 1]) ? 1 : -1;
    if (i < 0) { i = 1; nodec++; }
    g_qwin[p][k] = pr[2 * k + i]; g_qlose[p][k] = pr[2 * k + (i ^ 1)];
    g_qwhow[p][k] = ph[2 * k + i]; g_qlhow[p][k] = ph[2 * k + (i ^ 1)];
    logf("fl26swiss:   %s %s tie %d: %08x through %s, %08x %s%s", QNAME(p), k, g_qwin[p][k], wto, g_qlose[p][k], lto,
         w >> 14 ? "" : " (no winner read: the seeded club)");
  }
  if (ties && nodec) logf("fl26swiss: %s %s -- %d tie(s) without a winner", QNAME(p), nodec);
  return 1;
}

static int q_complete(int i)
{
  int mask = q_prepare();
  if (!(mask >> i & 1)) return 0;
  if (g_qdrawn[i]) return 1;
  g_nq[i] = g_nnew[i];
  for (int j = 0; j < NQR; j++) {
    if (j == i || !(mask >> j & 1)) continue;
    int win = q_up(mask, j) == i, lose = q_down(mask, j) == i;
    if (!win && !lose) continue;
    if (!q_result(j)) {
      logf("fl26swiss: %s %s -- no result of the %s %s to fill it from", QNAME(i), QNAME(j));
      g_nq[i] = g_nnew[i];
      return 0;
    }
    for (int k = 0; k < Q_N / 2 && g_nq[i] < Q_N; k++) {
      g_qhow[i][g_nq[i]] = win ? g_qwhow[j][k] : g_qlhow[j][k];
      g_q[i][g_nq[i]++] = win ? g_qwin[j][k] : g_qlose[j][k];
    }
  }
  if (g_nq[i] < Q_N) {
    logf("fl26swiss: %s %s -- only %u club(s); not played", QNAME(i), g_nq[i]);
    g_nq[i] = g_nnew[i];
    return 0;
  }
  q_draw_log(i);
  return 1;
}

static void q_place(int mask)
{
  for (int p = 0; p < NQ; p++) {
    if (!(mask >> p & 1)) continue;
    for (int k = 0; k < Q_N / 2; k++) {
      int w = QCUPS[p].to_win, l = QCUPS[p].to_lose;
      if (g_nacc[w] < FIELD) { g_how[w][g_nacc[w]].reg = QCUPS[p].reg; g_how[w][g_nacc[w]].rank = (uint8_t)(k + 1); g_acc[w][g_nacc[w]++] = g_qwin[p][k]; }
      if (l != 0xff && g_nacc[l] < FIELD) { g_how[l][g_nacc[l]].reg = QCUPS[p].reg; g_how[l][g_nacc[l]].rank = (uint8_t)(k + 1); g_acc[l][g_nacc[l]++] = g_qlose[p][k]; }
    }
  }
  logf("fl26swiss: access -- with the play-offs: %u / %u / %u clubs", g_nacc[0], g_nacc[1], g_nacc[2]);
}

static int q_summer(void) { int d = today(); return d >= 180 && d < (int)swiss_day(0); }

static int q_setcl(uint16_t r, uint64_t id, uint64_t flag, char* ok)
{
  if (!q_summer()) return 0;
  if (!q_world()) { q_why(0); return 0; }
  if (!(q_prepare() & 1)) return 0;
  int k = r == 2 ? -1 : (int)(r >> 10) - 1;
  if (k >= Q_N / 2) return 0;
  u32vec v;
  if (!g_qdrawn[0]) {

    if (k >= 0) {
      *ok = 1;
      logf("fl26swiss: set_clubs reg %u on day %d -- left empty: the play-off waits for its qualifying rounds", (unsigned)r, today());
      return 1;
    }
    v.b = g_q[0]; v.e = v.c = g_q[0] + g_nnew[0];
  } else if (k < 0) { v.b = g_q[0]; v.e = v.c = g_q[0] + Q_N; }
  else { v.b = g_q[0] + 2 * k; v.e = v.c = g_q[0] + 2 * k + 2; }
  *ok = ((setclr_fn)(uintptr_t)g_tramp_setcl)(id, &v, flag);
  run_flush();
  logf("fl26swiss: set_clubs reg %u on day %d -- the play-off's %s instead of the game's", (unsigned)r, today(),
       k >= 0 ? "tie" : g_qdrawn[0] ? "sixteen" : "new entrants");
  return 1;
}

static int g_access_ready = 0;
static u32vec g_acc_vec;
static u32vec* access_list(uint16_t r, uint64_t flag)
{
  if (!g_access_on || (r != 3 && r != 5) || po_season_half()) return 0;

  if (r == 3) {
    int mask = 0, all = q_world_mask();
    if (all & ~((1 << NQ) - 1)) q_prepare();
    for (int p = 0; p < NQ; p++) if ((all >> p & 1) && q_result(p)) mask |= 1 << p;
    g_access_ready = access_build(mask ? 2 : 0, mask ? mask | (all & ~((1 << NQ) - 1)) : 0);
    if (g_access_ready && mask) q_place(mask);
    if (!g_access_ready) logf("fl26swiss: access -- Champions League list short; the game's lists stand");
    else
      for (int k = 0; k < 3; k++)
        for (unsigned i = 0; i < g_nacc[k]; i++) {
          const how_t* h = &g_how[k][i];
          if (!h->reg) logf("fl26swiss:   %s %2u: first-season list -> %08x", COMP_NAME[k], i + 1, g_acc[k][i]);
          else logf("fl26swiss:   %s %2u: reg %u %s %u -> %08x", COMP_NAME[k], i + 1, (unsigned)h->reg,
                    h->rank ? "position" : "winner", (unsigned)h->rank, g_acc[k][i]);
        }
  }
  int k = r == 3 ? UCL : UEL;
  if (!g_access_ready || g_nacc[k] < FIELD) return 0;
  canon_list(g_acc[k], FIELD, "league phase reg", r);
  g_acc_vec.b = g_acc[k]; g_acc_vec.e = g_acc_vec.c = g_acc[k] + FIELD;
  ((setclr_fn)(uintptr_t)g_tramp_setcl)(r, &g_acc_vec, flag & 0xff);
  run_flush();
  logf("fl26swiss: access -- %s: reg %u given the access list of %d", COMP_NAME[k], (unsigned)r, FIELD);
  return &g_acc_vec;
}

#define POOL_LATAM 73
#define POOL_ASIA  70
#define CONT_MAX   32
#define CONT_KEEP  330
static const char* CONT_NAME[3] = { "Libertadores", "Libertadores qualifying", "AFC Champions League" };

static int cont_comp(uint16_t id)
{
  uint16_t b = id > 1024 ? id & 0x3ff : id;
  return b == 9 ? LIB : b == 8 ? LIBQ : b == 15 ? AFCL : -1;
}
static uint32_t g_cont[3][CONT_MAX]; static unsigned g_ncont[3]; static how_t g_chow[3][CONT_MAX];
static int cont_any(int comp)
{
  for (size_t i = 0; i < g_naccess; i++) if (g_access[i].comp == comp) return 1;
  return 0;
}
#include "abertura_continental.h"
#include "fichas_criacao.h"

static void cont_build(void)
{
  uint32_t used[3 * CONT_MAX]; unsigned nused = 0;

  uint32_t holder[2] = { 0, 0 };
  lib9_titleholders(holder);
  for (int h = 0; h < 2 && nused < sizeof used / sizeof used[0]; h++)
    if (holder[h] && !has_club(used, nused, holder[h]))
      used[nused++] = holder[h];

  g_ncont[0] = g_ncont[1] = g_ncont[2] = 0;

  unsigned fe = fe_lib_places(g_cont[0], CONT_MAX);
  for (unsigned j = 0; j < fe && nused < sizeof used / sizeof used[0]; j++) {
    g_chow[0][j].reg = FE_LIBGROUP; g_chow[0][j].rank = (uint8_t)(j + 1);
    if (!has_club(used, nused, g_cont[0][j])) used[nused++] = g_cont[0][j];
  }
  g_ncont[0] = fe;
  for (size_t i = 0; i < g_naccess; i++) {
    const access_t* a = &g_access[i];
    if (a->comp < LIB || a->comp > AFCL) continue;
    if (fe && a->comp == LIB) continue;
    int k = a->comp - LIB, ft = 0; uint32_t c = 0;
    uint16_t reg = a->reg; int first = a->rank, picked = 0;
    if (!first) {
      c = cup_winner(reg);
      if (c && has_club(used, nused, c)) c = 0;
      if (!c) { reg = a->alt; first = a->alt ? 1 : FINAL_MAX + 1; }
    }
    for (int rank = first; !c && rank <= FINAL_MAX; rank++) {
      c = access_club_kept(reg, rank, &ft, CONT_KEEP);
      if (!c) break;
      if (!(c >> 14) || has_club(used, nused, c)) { c = 0; continue; }
      picked = rank;
    }
    if (!c || g_ncont[k] >= CONT_MAX || nused >= sizeof used / sizeof used[0]) continue;
    if (a->rank && picked > a->rank)
      logf("fl26swiss: %s access -- source reg %u requested position %u -> position %u (%08x), earlier candidate already taken",
           CONT_NAME[k], (unsigned)a->reg, (unsigned)a->rank, (unsigned)picked, c);
    g_chow[k][g_ncont[k]].reg = a->reg; g_chow[k][g_ncont[k]].rank = a->rank;
    g_cont[k][g_ncont[k]++] = c; used[nused++] = c;
  }
}

#define CLUB_SLOT_READER_RVA 0xb08f6b
static int slot_of(const unsigned char* t)
{
  unsigned mask = fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base + CLUB_SLOT_READER_RVA));
  return mask ? (int)fl26_club_slot(t, mask) : -1;
}

static int club_slot(void* blk, uint32_t c)
{
  unsigned char* t = ((teamget_fn)(uintptr_t)(g_base + TEAMGET_RVA))(blk, c);
  if (!t || *(uint32_t*)t >> 14 != c >> 14) return -1;
  return slot_of(t);
}

typedef uint32_t (*pool_of_fn)(uint32_t handle);
static int club_pool(void* blk, uint32_t c, int pool)
{
  static pool_of_fn pool_of;
  if (club_slot(blk, c) == pool) return 1;
  if (!pool_of) {
    HMODULE clubs = GetModuleHandleA("fl26clubs.dll");
    if (clubs) pool_of = (pool_of_fn)(void*)GetProcAddress(clubs, "fl26_clubs_pool_of");
  }
  return pool_of && (int)pool_of(c) == pool;
}

__declspec(dllexport) int fl26_swiss_club_pool(void) { return 1; }

#define NATION_RVA 0x14cdda0
static const unsigned char NATION_SIG[] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
typedef uint32_t (*nation_fn)(uint32_t slot);
static uint16_t g_nat[256];

__declspec(dllexport) int fl26_swiss_nations(const uint16_t* v, int n)
{
  if (!v || n < 0) return -1;
  int k = 0;
  for (int i = 0; i < n; i++)
    if (v[2 * i] != 123 && v[2 * i] < 250 && v[2 * i + 1]) { g_nat[v[2 * i]] = v[2 * i + 1]; k++; }
  logf("fl26swiss: league-phase draw -- countries of %d league slot(s) from the world file", k);
  return k;
}

static int club_key(void* blk, uint32_t c, int i)
{
  unsigned char* t = ((teamget_fn)(uintptr_t)(g_base + TEAMGET_RVA))(blk, c);
  if (!t || *(uint32_t*)t >> 14 != c >> 14) return 2000 + i;
  int s = slot_of(t);
  if (s != 123 && s < 250 && g_nat[s]) return g_nat[s];
  if (s < 123 && !memcmp((const void*)(g_base + NATION_RVA), NATION_SIG, sizeof NATION_SIG)) {
    uint32_t k = ((nation_fn)(uintptr_t)(g_base + NATION_RVA))((uint32_t)s) & 0xffff;
    if (k && k < 0xfffc) return (int)k;
  }
  int own = *(uint16_t*)(t + 0x418) & 0x1ff;
  if (own && own != 21) return own;
  return s != 123 && s < 250 ? 1000 + s : 2000 + i;
}

static int spread_leagues(const uint32_t* clubs, int n, const fl26_pair_t* table, int npairs, int pot,
                          uint8_t* perm, uint16_t id)
{
  int key[FL26_SWISS36_CLUBS];
  for (int i = 0; i < FL26_SWISS36_CLUBS; i++) perm[i] = (uint8_t)i;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  if (!blk || !clubs || n < 2) return -1;
  for (int i = 0; i < n; i++) key[i] = club_key(blk, clubs[i], i);
  int before = 0, steps = 0;
  int left = draw_spread(key, clubs, n, table, npairs, pot, perm, &before, &steps);
  logf("fl26swiss: reg %u -- draw by association: %d same-association pair(s) and %d third opponent(s) "
       "before, %d and %d after (%d repairs)%s", (unsigned)id, before / 100, before % 100, left / 100,
       left % 100, steps, left ? " -- no draw keeps both rules for this field; the closest one stands" : "");

  for (int x = 0; x < n; x++) {
    char buf[160]; int m = 0;
    for (int k = 0; k < npairs && m < (int)sizeof buf - 8; k++) {
      int h = table[k].home, a = table[k].away;
      if (h >= n || a >= n || (h != x && a != x)) continue;
      m += snprintf(buf + m, sizeof buf - m, "%s%d", m ? "," : "", key[perm[h == x ? a : h]]);
    }
    buf[m] = 0;
    logf("fl26swiss: reg %u draw: pot %d team %u [%d] v %s", (unsigned)id, x / pot + 1,
         (unsigned)(clubs[perm[x]] >> 14), key[perm[x]], buf);
  }
  return left;
}

static uint32_t g_mfrom[3][CONT_MAX], g_mto[3][CONT_MAX]; static unsigned g_nmap[3]; static int g_mday[3] = { -100000, -100000, -100000 };

static uint32_t g_libq_sanitize_from[CONT_MAX], g_libq_sanitize_to[CONT_MAX];
static unsigned g_nlibq_sanitize = 0;
static int g_libq_sanitize_day = -100000;

static uint32_t g_libdup_from[CONT_MAX], g_libdup_to[CONT_MAX];
static unsigned g_nlibdup = 0;
static int g_libdup_day = -100000;

static uint32_t cont_map_one(int k, uint32_t c, const uint32_t* have, size_t nh, const how_t** how, uint16_t id)
{
  unsigned j;
  for (j = 0; j < g_nmap[k]; j++)
    if (same_club(g_mfrom[k][j], c)) return has_club(have, nh, g_mto[k][j]) ? 0 : g_mto[k][j];
  unsigned char* whole = id > 1024 ? get_rec(id & 0x3ff) : 0;
  size_t nw = whole ? rec_count(whole) : 0;
  for (j = 0; j < g_ncont[k] && g_nmap[k] < CONT_MAX; j++) {
    uint32_t cand = g_cont[k][j]; int given = 0;
    for (unsigned q = 0; q < g_nmap[k] && !given; q++) given = same_club(g_mto[k][q], cand);
    if (given || has_club(have, nh, cand)) continue;
    if (whole && has_club(rec_clubs(whole), nw, cand)) continue;
    g_mfrom[k][g_nmap[k]] = c; g_mto[k][g_nmap[k]++] = cand;
    if (how) *how = &g_chow[k][j];
    return cand;
  }
  return 0;
}

#define USERCLUB_RVA 0x14bb650
typedef void* (*userclub_fn)(void* blk, uint32_t* team, const char* name, int* mode);
static uint32_t user_club(void* blk)
{
  uint32_t t = 0; int mode = 3; static const char none[1] = { 0 };
  if (!blk) return 0;
  ((userclub_fn)(uintptr_t)(g_base + USERCLUB_RVA))(blk, &t, none, &mode);
  return t >> 14 ? t : 0;
}

static int cont_mapped(int k, uint32_t c)
{
  for (unsigned j = 0; j < g_nmap[k]; j++) if (same_club(g_mfrom[k][j], c)) return 1;
  return 0;
}

static unsigned cont_standins(int k, u32vec* list, size_t n, void* blk, int pool, unsigned put, uint16_t id)
{
  unsigned need = 0, done = 0;
  uint32_t holder[2] = { 0, 0 };
  if (k == 0) lib9_titleholders(holder);
  for (unsigned j = 0; j < g_ncont[k]; j++) {
    uint32_t cand = g_cont[k][j]; int given = 0;
    for (unsigned q = 0; q < g_nmap[k] && !given; q++) given = same_club(g_mto[k][q], cand);
    if (!given && !has_club(list->b, n, cand)) need++;
  }
  if (!need || n < 2 || n > 64) return 0;
  int key[64]; uint8_t out[64];
  uint32_t uc = user_club(blk);
  for (size_t i = 0; i < n; i++) {
    uint32_t c = list->b[i];
    int s = club_slot(blk, c);
    key[i] = s < 0 ? 1000 + (int)i : s;

    out[i] = !(c >> 14) || s == pool || club_pool(blk, c, pool) || has_club(g_cont[k], g_ncont[k], c) || cont_mapped(k, c)
             || (uc && same_club(c, uc))
             || (k == 0 && ((holder[0] && same_club(c, holder[0])) ||
                            (holder[1] && same_club(c, holder[1]))));
    for (unsigned q = 0; q < g_nmap[k] && !out[i]; q++) out[i] = same_club(g_mto[k][q], c);
  }
  unsigned room = n > 2 ? (unsigned)n - 2 : 0;
  unsigned cap = room > put ? room - put : 0;
  while (need && cap) {
    int best = -1, most = 0;
    for (int i = (int)n - 1; i >= 0; i--) {
      if (out[i]) continue;
      int cnt = 0;
      for (size_t j = 0; j < n; j++) cnt += !out[j] && key[j] == key[i];
      if (cnt > most) { most = cnt; best = i; }
    }
    if (best < 0) break;
    out[best] = 1;
    uint32_t c = list->b[best];
    const how_t* h = 0;
    uint32_t to = cont_map_one(k, c, list->b, n, &h, id);
    if (!to) break;
    list->b[best] = to; need--; cap--; done++;
    logf("fl26swiss:   %s: reg %u %s %u -> %08x, in place of %08x (slot %d, %d of its league in the round)",
         CONT_NAME[k], h ? (unsigned)h->reg : 0u, h && !h->rank ? "winner" : "position", h ? (unsigned)h->rank : 0u,
         to, c, key[best], most);
  }
  if (need) logf("fl26swiss: %s (reg %u) -- %u place(s) of ours left out: all but two places of the round are given away already",
                 CONT_NAME[k], (unsigned)id, need);
  return done;
}

static void* cont_begin(int k)
{
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  if (!blk) return 0;
  int ad = abs_day();
  if (ad - g_mday[k] > 30 || ad < g_mday[k]) g_nmap[k] = 0;
  g_mday[k] = ad;
  cont_build();
  return blk;
}

static void br_afc_domestic_rights(void* blk, uint32_t* field, size_t n)
{
  static const struct { uint16_t league, cup, country, places; } rights[] = {
    {120, 127, 7, 4}, {162, 164, 31, 2}, {52, 55, 13, 4}
  };
  int k = AFCL - LIB;
  for (size_t i = 0; i < n; i++) {
    uint32_t old = field[i];
    if (team_country(blk, old) != 146) continue;
    if (cont_mapped(k, old)) {
      uint32_t known = cont_map_one(k, old, field, n, NULL, 15);
      if (known) field[i] = known;
      continue;
    }
    for (unsigned r = 0; r < sizeof rights / sizeof rights[0]; r++) {
      int country = rights[r].country, present = 0;
      for (size_t j = 0; j < n; j++)
        if (team_country(blk, field[j]) == country && !has_club(g_cont[k], g_ncont[k], field[j])) present++;
      if (present >= rights[r].places) continue;
      for (int rank = 0; rank <= FINAL_MAX; rank++) {
        int recorded = 0;
        uint32_t next = rank ? access_club_kept(rights[r].league, rank, &recorded, CONT_KEEP)
                             : cup_winner(rights[r].cup);
        if (rank && !recorded) break;
        if (!next || team_country(blk, next) != country || has_club(field, n, next) ||
            has_club(g_cont[k], g_ncont[k], next)) continue;
        if (g_nmap[k] >= CONT_MAX) return;
        g_mfrom[k][g_nmap[k]] = old;
        g_mto[k][g_nmap[k]++] = next;
        field[i] = next;
        logf("fl26swiss: AFC domestic right reg %u rank %d -> %08x in place of Brazilian %08x",
             rank ? rights[r].league : rights[r].cup, rank, next, old);
        break;
      }
      if (field[i] != old) break;
    }
  }
}

static void cont_swap(uint16_t id, u32vec* list, const char* where)
{
  int comp = cont_comp(id);
  size_t n = list && list->b ? (size_t)(list->e - list->b) : 0;
  if (comp < 0 || !n) return;
  int k = comp - LIB, pool = comp == AFCL ? POOL_ASIA : POOL_LATAM;
  void* blk = cont_begin(k);
  if (!blk) return;

  if (modern_conmebol() && (comp == LIB || comp == LIBQ) && id < 1024 && g_confed_n) {
    if (comp == LIBQ && g_libq_sanitize_day != abs_day()) {
      g_nlibq_sanitize = 0;
      g_libq_sanitize_day = abs_day();
    }

    uint32_t holder[2] = { 0, 0 };
    if (comp == LIBQ) lib9_titleholders(holder);

    int path = comp == LIBQ && today() >= 0 && today() < 34 && !libq_f3_ready();
    for (size_t i = 0; i < n; i++) {
      uint32_t old = list->b[i];
      int cf = confed_of(team_country(blk, old));
      int reserved = comp == LIBQ &&
          (has_club(g_cont[0], g_ncont[0], old) ||
           (holder[0] && same_club(old, holder[0])) ||
           (holder[1] && same_club(old, holder[1])) ||
           (path && lib_path_has(old)));

      if (cf == 4 && !reserved) continue;

      uint32_t to = conmebol_fallback(blk, list->b, (unsigned)n);
      if (!to) {
        if (reserved)
          logf("fl26swiss: Libertadores qualifying reg %u -- reserved direct/titleholder/F1-F2 %08x has no safe CONMEBOL replacement",
               (unsigned)id, old);
        else
          logf("fl26swiss: %s reg %u -- NON-CONMEBOL %08x (confederation %d) has no CONMEBOL replacement",
               CONT_NAME[k], (unsigned)id, old, cf);
        continue;
      }

      list->b[i] = to;
      if (comp == LIBQ) {
        unsigned q;
        for (q = 0; q < g_nlibq_sanitize; q++)
          if (same_club(g_libq_sanitize_from[q], old)) {
            g_libq_sanitize_to[q] = to;
            break;
          }
        if (q == g_nlibq_sanitize && g_nlibq_sanitize < CONT_MAX) {
          g_libq_sanitize_from[g_nlibq_sanitize] = old;
          g_libq_sanitize_to[g_nlibq_sanitize] = to;
          g_nlibq_sanitize++;
        }
      }

      if (reserved)
        logf("fl26swiss: Libertadores qualifying reg %u -- reserved direct/titleholder/F1-F2 %08x replaced by CONMEBOL %08x",
             (unsigned)id, old, to);
      else
        logf("fl26swiss: %s reg %u -- NON-CONMEBOL %08x (confederation %d) replaced by CONMEBOL %08x",
             CONT_NAME[k], (unsigned)id, old, cf, to);
    }
  }

  if (modern_conmebol() && comp == LIBQ && id > 1024 &&
      g_nlibq_sanitize && g_libq_sanitize_day == abs_day()) {
    unsigned changed = 0;
    for (size_t i = 0; i < n; i++) {
      for (unsigned q = 0; q < g_nlibq_sanitize; q++) {
        if (!same_club(list->b[i], g_libq_sanitize_from[q])) continue;
        uint32_t old = list->b[i], to = g_libq_sanitize_to[q];
        if (has_club(list->b, n, to)) {
          logf("fl26swiss: Libertadores qualifying child reg %u -- parent replacement %08x -> %08x already present; original left alone",
               (unsigned)id, old, to);
          break;
        }
        list->b[i] = to;
        changed++;
        logf("fl26swiss: Libertadores qualifying child reg %u -- parent replacement %08x -> %08x propagated",
             (unsigned)id, old, to);
        break;
      }
    }
    if (changed)
      logf("fl26swiss: Libertadores qualifying child reg %u -- %u parent replacement(s) propagated",
           (unsigned)id, changed);
  }

  if ((comp == LIB || comp == LIBQ) && g_confed_n) {
    static uint32_t held[1536];
    unsigned nh = world_cup_clubs(held, 1024);
    int ad = abs_day();
    if (ad - g_libdup_day > 120 || ad < g_libdup_day) g_nlibdup = 0;
    for (size_t i = 0; i < n && nh; i++) {
      uint32_t old = list->b[i];
      if (!has_club(held, nh, old) || confed_of(team_country(blk, old)) == 4) continue;
      g_libdup_day = ad;
      uint32_t to = 0;
      for (unsigned q = 0; q < g_nlibdup && !to; q++)
        if (same_club(g_libdup_from[q], old)) to = g_libdup_to[q];
      if (to && has_club(list->b, n, to)) to = 0;
      if (!to && id < 1024) {

        unsigned nt = nh;
        for (size_t j = 0; j < n && nt < sizeof held / sizeof held[0]; j++) held[nt++] = list->b[j];
        static const uint16_t LIBS[] = { 9, 8 };
        for (unsigned r = 0; r < 2; r++) {
          unsigned char* rec = get_rec(LIBS[r]);
          unsigned rc = rec ? rec_count(rec) : 0;
          for (unsigned j = 0; j < rc && nt < sizeof held / sizeof held[0]; j++) held[nt++] = rec_clubs(rec)[j];
        }
        to = conmebol_fallback(blk, held, nt);
        if (to) {
          unsigned q;
          for (q = 0; q < g_nlibdup; q++) if (same_club(g_libdup_from[q], old)) { g_libdup_to[q] = to; break; }
          if (q == g_nlibdup && g_nlibdup < CONT_MAX) { g_libdup_from[q] = old; g_libdup_to[q] = to; g_nlibdup++; }
        }
      }
      if (!to) {
        logf("fl26swiss: %s reg %u (%s) -- day %d: %08x (confederation %d) is in a cup of the world's too; no CONMEBOL club to put in, left",
             CONT_NAME[k], (unsigned)id, where, today(), old, confed_of(team_country(blk, old)));
        continue;
      }
      list->b[i] = to;
      logf("fl26swiss: %s reg %u (%s) -- day %d: %08x (confederation %d) is in a cup of the world's too; CONMEBOL %08x in its place",
           CONT_NAME[k], (unsigned)id, where, today(), old, confed_of(team_country(blk, old)), to);
    }
  }

  if (!cont_any(comp)) return;

  size_t order[64], no = 0;
  uint32_t holder[2] = { 0, 0 };
  if (comp == LIB && id < 1024) lib9_titleholders(holder);
  int grouped = comp == AFCL && id == 15 && n % 4 == 0 && n <= 64;
  if (grouped) {
    for (size_t r = 0; r < 4; r++)
      for (size_t g = 0; g < n / 4; g++)
        for (size_t i = g * 4, seen = 0; i < g * 4 + 4; i++)
          if (club_pool(blk, list->b[i], pool) && seen++ == r) { order[no++] = i; break; }
  } else {
    for (size_t i = 0; i < n && no < 64; i++) {
      uint32_t c = list->b[i];
      if (comp == LIB && id < 1024 &&
          ((holder[0] && same_club(c, holder[0])) ||
           (holder[1] && same_club(c, holder[1]))))
        continue;
      if (club_pool(blk, c, pool) || cont_mapped(k, c)) order[no++] = i;
    }
  }
  unsigned npool = 0, put = 0, left = 0, before = g_nmap[k];
  uint32_t uc = user_club(blk);
  for (size_t q = 0; q < no; q++) {
    size_t i = order[q];
    uint32_t c = list->b[i];
    npool++;
    if (uc && same_club(c, uc) && !cont_mapped(k, c)) { left++; continue; }
    const how_t* h = 0;
    uint32_t to = cont_map_one(k, c, list->b, n, &h, id);
    if (!to) { left++; continue; }
    list->b[i] = to; put++;
    if (h) logf("fl26swiss:   %s: reg %u %s %u -> %08x, in place of pool club %08x", CONT_NAME[k],
                (unsigned)h->reg, h->rank ? "position" : "winner", (unsigned)h->rank, to, c);
  }
  if ((comp == LIB || comp == LIBQ) && id < 1024)
    put += cont_standins(k, list, n, blk, pool, put, id);
  if (brgrid_count && comp == AFCL && id == 15 && n == 32)
    br_afc_domestic_rights(blk, list->b, n);

  unsigned present = 0;
  for (unsigned j = 0; j < g_ncont[k]; j++)
    if (has_club(list->b, n, g_cont[k][j])) present++;

  logf("fl26swiss: %s (reg %u, %s) -- day %d: %u clubs, %u from pool %d; %u put in (%u newly paired), %u pool clubs left; our places %u, present %u, paired %u",
       CONT_NAME[k], (unsigned)id, where, today(), (unsigned)n, npool, pool, put, g_nmap[k] - before, left,
       g_ncont[k], present, g_nmap[k]);
}

static uint32_t cont_add(void* rec, uint32_t club)
{
  uint16_t id = rec_id(rec);
  int comp = id > 1024 ? cont_comp(id) : -1;
  if (comp < 0 || !cont_any(comp)) return 0;
  int k = comp - LIB, pool = comp == AFCL ? POOL_ASIA : POOL_LATAM;
  void* blk = cont_begin(k);
  if (!blk || (!club_pool(blk, club, pool) && !(comp == AFCL && cont_mapped(k, club)))) return 0;
  uint32_t have[48]; size_t nh = rec_count(rec);
  if (nh > 48) nh = 48;
  memcpy(have, (unsigned char*)rec + 0x170, nh * 4);
  uint32_t to = cont_map_one(k, club, have, nh, 0, id);
  if (to) logf("fl26swiss: %s group reg %u -- pool club %08x added straight, %08x in its place", CONT_NAME[k], (unsigned)id, club, to);
  return to;
}

#define CWC_REG 1
#define CWC_KO  g_cwc_ko
static uint16_t g_cwc_ko = 200, g_cwc_every = 0, g_cwc_first = 0;
#define CWC_GROUPS 8
#define CWC_N 32
#define R_BRA 29
#define R_ARG 30
#define R_USA 51
#define R_JPN 52
#define R_CHI 67
#define R_CHN 120
#define R_KSA 162
#define R_JPL 115
#define R_WCGROUP 34
#define R_WCKO    35

static const uint32_t CWC_GROUP_DAYS[6] = { 153, 154, 157, 158, 161, 162 };
static const uint32_t CWC_KO_DAYS[10] = { 165, 166, 169, 170, 173, 174, 177, 178, 177, 178 };
typedef struct { uint16_t reg; uint8_t rank; } cwcacc_t;
static const cwcacc_t CWC_ACCESS[] = {
    {R_ENG,1},{R_ESP,1},{R_ITA,1},{R_GER,1},{R_BRA,1},{R_BRA,2},{R_ARG,1},{R_FRA,1},
    {R_ENG,2},{R_ESP,2},{R_ITA,2},{R_GER,2},{R_POR,1},{R_NED,1},{R_JPL,1},{R_BRA,3},
    {R_ARG,2},{R_CHI,1},{R_JPN,1},{R_KSA,1},{R_CHN,1},{R_JPN,2},{R_USA,1},{R_USA,2},
    {R_USA,3},{R_USA,4},{R_KSA,2},{R_CHN,2},
  {R_FRA,2},{R_POR,2},{R_NED,2},{R_ENG,3},
};
static const int CWC_BRACKET[16][2] = {
  {0,0},{1,1},{2,0},{3,1},{4,0},{5,1},{6,0},{7,1},
  {1,0},{0,1},{3,0},{2,1},{5,0},{4,1},{7,0},{6,1} };
#define REGALL_RVA 0x1343bf0
typedef void (*regall_fn)(void* ctx, void* ids);
static uint16_t cwc_rep(int g) { return (uint16_t)(CWC_REG + 1024 * (g + 1)); }
__declspec(dllexport) int fl26_swiss_cwc(const uint16_t* v, int n)
{
  if (!v || n != 5 || !v[1] || v[1] > 2200 || v[2] < 1990 || v[2] > 2200 || v[3] || v[4]) return 0;
  unsigned ko = v[0];
  if (!fl27_new_cup(ko) && (ko <= 175 || ko >= 1024)) return 0;
  g_cwc_ko = (uint16_t)ko;
  g_cwc_every = v[1];
  g_cwc_first = v[2];
  return 1;
}

static int cwc_cycle_year(void)
{
  if (!g_cwc_every) return 1;
  int gd = game_date();
  if (gd < 0) return 0;
  int year = gd / 365 + (gd % 365 >= 182);
  return year >= g_cwc_first && (year - g_cwc_first) % g_cwc_every == 0;
}

static int cwc_rec(uint16_t id)
{
  const unsigned char* r = get_rec(id);
  return r && *(const uint32_t*)(r + 0x80) == CWC_REG;
}

static int cwc_world(void)
{
  if (!cwc_rec(CWC_REG) || !cwc_rec(CWC_KO)) return 0;
  for (int g = 0; g < CWC_GROUPS; g++) if (!cwc_rec(cwc_rep(g))) return 0;
  return 1;
}
static int cwc_id(uint16_t id) { return id == CWC_REG || (id > 1024 && (id & 0x3ff) == CWC_REG && id <= cwc_rep(CWC_GROUPS - 1)); }
#include "mundial_instancia1.h"

#define MATCH_BASE_SITE 0x13146e8
#define MATCH_CAP_SITE  0x131471b
#define MATCH_STRIDE    0x254
typedef struct split_s split_t;
static int split_part(uint16_t id, const split_t** out);
static final_t g_ptab;
static int g_ptab_day = -1;
static int g_ctab_pts[3];

static int ccup_matches(uint16_t reg)
{
  const unsigned char* bs = (const unsigned char*)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(g_base + MATCH_CAP_SITE);
  if (bs[0] != 0 /* offline */ || bs[1] != 0 /* offline */ || bs[2] != 0 /* offline */ || cs[0] != 0 /* offline */ || cs[1] != 0 /* offline */) return -1;
  uint32_t base = *(const uint32_t*)(bs + 3), cap = *(const uint32_t*)(cs + 2);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk || !cap || cap > 200000) return -1;
  int n = 0;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = blk + base + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m != 0xffff && (reg == 0xffff || *(const uint16_t*)(m + 4) == reg)) n++;
  }
  return n;
}

static int ccup_unplayed(uint16_t reg)
{
  const unsigned char* bs = (const unsigned char*)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(g_base + MATCH_CAP_SITE);
  if (bs[0] != 0 /* offline */ || bs[1] != 0 /* offline */ || bs[2] != 0 /* offline */ || cs[0] != 0 /* offline */ || cs[1] != 0 /* offline */) return -1;
  uint32_t base = *(const uint32_t*)(bs + 3), cap = *(const uint32_t*)(cs + 2);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk || !cap || cap > 200000) return -1;
  int n = 0;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = blk + base + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m != 0xffff && *(const uint16_t*)(m + 4) == reg && !(m[7] & 0x40)) n++;
  }
  return n;
}

static int count_table(const uint16_t* regs, int nr, final_t* out, int* played_out)
{
  *played_out = 0; out->n = 0;
  const unsigned char* bs = (const unsigned char*)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(g_base + MATCH_CAP_SITE);
  static int said;
  if (bs[0] != 0 /* offline */ || bs[1] != 0 /* offline */ || bs[2] != 0 /* offline */ || cs[0] != 0 /* offline */ || cs[1] != 0 /* offline */) {
    if (!said++) logf("fl26swiss: the match table's walk is not where it was (0x1413146e8); no table from matches");
    return 0;
  }
  uint32_t base = *(const uint32_t*)(bs + 3), cap = *(const uint32_t*)(cs + 2);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk || !cap || cap > 200000) return 0;
  uint32_t club[FINAL_MAX]; int pts[FINAL_MAX], gd[FINAL_MAX], gf[FINAL_MAX];
  int n = 0, played = 0;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = blk + base + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || !(m[7] & 0x40)) continue;
    int mine = 0;
    for (int r = 0; r < nr; r++) if (*(const uint16_t*)(m + 4) == regs[r]) mine = 1;
    if (!mine) continue;
    uint32_t side[2] = { *(const uint32_t*)(m + 0x14), *(const uint32_t*)(m + 0x18) };
    int goals[2] = { m[0x1c], m[0x1f] }, at[2];
    for (int j = 0; j < 2; j++) {
      int k = 0;
      while (k < n && club[k] != side[j]) k++;
      if (k == n) {
        if (n >= FINAL_MAX || !(side[j] >> 14)) { k = -1; }
        else { club[n] = side[j]; pts[n] = gd[n] = gf[n] = 0; n++; }
      }
      at[j] = k;
    }
    if (at[0] < 0 || at[1] < 0) continue;
    for (int j = 0; j < 2; j++) {
      int me = goals[j], them = goals[1 - j];
      pts[at[j]] += me > them ? 3 : me == them ? 1 : 0;
      gd[at[j]] += me - them; gf[at[j]] += me;
    }
    played++;
  }
  *played_out = played;
  if (n < 4) return 0;
  for (int a = 1; a < n; a++)
    for (int b = a; b > 0; b--) {
      int x = b - 1, y = b;
      if (pts[y] < pts[x] || (pts[y] == pts[x] && (gd[y] < gd[x] || (gd[y] == gd[x] && gf[y] <= gf[x])))) break;
      uint32_t c = club[x]; club[x] = club[y]; club[y] = c;
      int t = pts[x]; pts[x] = pts[y]; pts[y] = t;
      t = gd[x]; gd[x] = gd[y]; gd[y] = t;
      t = gf[x]; gf[x] = gf[y]; gf[y] = t;
    }
  out->n = (uint16_t)n;
  for (int k = 0; k < n; k++) out->club[k] = club[k];
  g_ctab_pts[0] = pts[0]; g_ctab_pts[1] = pts[1]; g_ctab_pts[2] = pts[n - 1];
  return n;
}
typedef struct { uint16_t target, parts[3]; } seasonsum_t;
typedef struct { uint16_t total, regular, top, bottom; } gsplit_t;
static seasonsum_t g_seasonsum[32];
static gsplit_t g_gsplit[8];
static int g_nseasonsum, g_ngsplit;

__declspec(dllexport) int fl26_swiss_seasonsum(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0 || n > 32) return -1;
  g_nseasonsum = 0;
  for (int i = 0; i < n; i++, v += 4) {
    if (!v[0] || !v[1] || !v[2] || v[1] == v[2] || v[0] == v[1] || v[0] == v[2] ||
        (v[3] && (v[3] == v[0] || v[3] == v[1] || v[3] == v[2]))) continue;
    seasonsum_t entry = {v[0], {v[1], v[2], v[3]}};
    g_seasonsum[g_nseasonsum++] = entry;
  }
  return g_nseasonsum;
}

__declspec(dllexport) int fl26_swiss_gsplits(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0 || n > 8) return -1;
  g_ngsplit = 0;
  for (int i = 0; i < n; i++, v += 4) {
    if (!v[0] || !v[1] || !v[2] || !v[3] || v[2] == v[3]) continue;
    gsplit_t entry = {v[0], v[1], v[2], v[3]};
    g_gsplit[g_ngsplit++] = entry;
  }
  return g_ngsplit;
}

static uint32_t split_source_club(const gsplit_t* split, int rank)
{
  uint16_t regs[2] = {split->top, split->bottom};
  for (int i = 0; i < 2; i++) {
    unsigned char* rec = get_rec(regs[i]);
    if (!rec) return 0;
    unsigned char* table = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(regs[i]);
    unsigned rows = table ? *(uint32_t*)(table + 0x3c0) : 0;
    if (!rows || rows > 48 || unplayed(rec, table, rows)) return 0;
    if (rank <= (int)rows) return *(uint32_t*)(table + (rank - 1) * 20);
    rank -= rows;
  }
  return 0;
}

static final_t* phase_table(uint16_t reg)
{
  const split_t* s;
  int d = abs_day(), played;
  if (reg <= 175 || split_part(reg, &s) < 2) return 0;
  if (g_ptab_day == d && g_ptab.reg == reg) return g_ptab.n ? &g_ptab : 0;
  g_ptab_day = d; g_ptab.reg = reg; g_ptab.day = d;
  int n = count_table(&reg, 1, &g_ptab, &played);
  if (n < 4 || played < n / 2) {
    logf("fl26swiss: reg %u -- %d played match(es) of %d club(s): no table from matches", (unsigned)reg, played, n);
    g_ptab.n = 0;
    return 0;
  }
  logf("fl26swiss: reg %u -- table from %d played matches: %08x %d pts, %08x %d pts ... last %08x %d pts",
       (unsigned)reg, played, g_ptab.club[0], g_ctab_pts[0], g_ptab.club[1], g_ctab_pts[1],
       g_ptab.club[n - 1], g_ctab_pts[2]);
  return &g_ptab;
}

static uint32_t cwc_club(uint16_t reg, int rank, const char** how)
{
  if (rank < 1) return 0;
  if (assoc_source(reg)) {
    final_t* a = assoc_seed(reg);
    *how = "association squad strength";
    return a && rank >= 1 && rank <= a->n ? a->club[rank - 1] : 0;
  }
  final_t* f = final_of(reg);
  int d = abs_day();
  if (f && rank <= f->n && d >= f->day && d - f->day < 120) { *how = "kept table"; return f->club[rank - 1]; }
  for (int i = 0; i < g_ngsplit; i++) {
    const gsplit_t* split = &g_gsplit[i];
    if (split->total != reg) continue;
    uint32_t club = split_source_club(split, rank);
    if (club) { *how = "split groups"; return club; }
    reg = split->regular;
    break;
  }
  for (int i = 0; i < g_nseasonsum; i++) {
    const seasonsum_t* sum = &g_seasonsum[i];
    if (sum->target != reg) continue;
    if (g_ptab_day != d || g_ptab.reg != reg) {
      int played;
      g_ptab_day = d; g_ptab.reg = reg; g_ptab.day = d;
      count_table(sum->parts, sum->parts[2] ? 3 : 2, &g_ptab, &played);
    }
    if (rank <= g_ptab.n) { *how = "whole season"; return g_ptab.club[rank - 1]; }
    break;
  }
  unsigned char* rec = get_rec(reg);
  if (!rec) return 0;
  unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(reg);
  uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
  if (rows && rows <= 48 && (uint32_t)rank <= rows && !unplayed(rec, t, rows)) { *how = "live table"; return *(uint32_t*)(t + (rank - 1) * 20); }
  final_t* p = phase_table(reg);
  if (p) { *how = "played matches"; return (uint32_t)rank <= p->n ? p->club[rank - 1] : 0; }
  final_t* s = seed_of(reg);
  if (s) { *how = "squad strength"; return (uint32_t)rank <= s->n ? s->club[rank - 1] : 0; }
  *how = "list order";
  return (uint32_t)rank <= rec_count(rec) ? rec_clubs(rec)[rank - 1] : 0;
}

#define CWC_AFRICA 9030u

#define CWC_GAME_N 4u
#define MAX_CCUP_FWD 128
static int ccup_champions(uint32_t* out, int max, uint16_t* cup);
static int caf_country(int f) { return (f >= 44 && f <= 95) || f == 98 || f == 312; }
static uint8_t g_confed[512];
static int g_confed_n;
static int confed_of(int f)
{
  if (f < 0 || f >= 512) return 0;
  if (g_confed_n) return g_confed[f];
  return caf_country(f) ? 5 : 0;
}
__declspec(dllexport) int fl26_swiss_confed(const uint16_t* v, int n)
{
  memset(g_confed, 0, sizeof g_confed);
  g_confed_n = 0;
  for (int i = 0; i < n; i++)
    if (v[2 * i] < 512 && v[2 * i + 1] >= 2 && v[2 * i + 1] <= 7) { g_confed[v[2 * i]] = (uint8_t)v[2 * i + 1]; g_confed_n++; }
  return g_confed_n;
}
static int team_country(void* blk, uint32_t club)
{
  unsigned char* t = blk ? ((teamget_fn)(uintptr_t)(g_base + TEAMGET_RVA))(blk, club) : 0;
  return t && *(uint32_t*)t >> 14 == club >> 14 ? *(uint16_t*)(t + 0x418) & 0x1ff : -1;
}
static u32vec* cwc_game_champions(u32vec* list)
{
  uint32_t cw[MAX_CCUP_FWD]; uint16_t cc[MAX_CCUP_FWD];
  int nw = ccup_champions(cw, MAX_CCUP_FWD, cc);
  size_t n = (size_t)(list->e - list->b);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  static uint32_t full[CWC_GAME_N];
  static u32vec fv;
  if (blk && n + 1 == CWC_GAME_N) {
    uint32_t add = 0;
    const char* how = "";
    for (int k = 0; k < nw && !add; k++)
      if (!has_club(list->b, n, cw[k]) && (g_confed_n ? confed_of(team_country(blk, cw[k])) : 5) == 5) {
        add = cw[k]; how = "our CAF champion";
      }
    if (!add) {
      unsigned char* t = ((teamget_fn)(uintptr_t)(g_base + TEAMGET_RVA))(blk, canon_club((uint32_t)CWC_AFRICA << 14));
      if (t && *(uint32_t*)t >> 14 == CWC_AFRICA && !has_club(list->b, n, *(uint32_t*)t)) {
        add = *(uint32_t*)t; how = "Wydad Casablanca, from its league";
      }
    }
    if (add) {
      for (size_t i = 0; i < n; i++) full[i] = list->b[i];
      full[n] = add;
      fv.b = full; fv.e = fv.c = full + n + 1;
      logf("fl26swiss: Club World Cup (the game's) -- %u club(s) offered for %u places; %08x added (%s)",
           (unsigned)n, CWC_GAME_N, add, how);
      list = &fv;
      n++;
    } else
      logf("fl26swiss: Club World Cup (the game's) -- %u club(s) offered for %u places; no CAF champion of ours and no Wydad (%08x) to add",
           (unsigned)n, CWC_GAME_N, canon_club((uint32_t)CWC_AFRICA << 14));
  }
  static int said_year = -1;
  int y = abs_day() / 365;
  if (said_year != y && blk) {
    said_year = y;
    logf("fl26swiss: Club World Cup (the game's) -- day %d, %u club(s) offered, %d champion(s) of ours", today(),
         (unsigned)n, nw);
    for (size_t i = 0; i < n && i < 40; i++) {
      unsigned char* t = ((teamget_fn)(uintptr_t)(g_base + TEAMGET_RVA))(blk, list->b[i]);
      int ok = t && *(uint32_t*)t >> 14 == list->b[i] >> 14;
      logf("fl26swiss:   entrant %2u: %08x slot %d country %d", (unsigned)i, list->b[i], ok ? slot_of(t) : -1,
           ok ? *(uint16_t*)(t + 0x418) & 0x1ff : -1);
    }
  }
  if (!blk) return list;

  uint8_t keep[CWC_GAME_N + 8] = { 0 };
  for (size_t i = 0; i < n && i < sizeof keep; i++) {
    int cf = g_confed_n ? confed_of(team_country(blk, list->b[i])) : 0;
    keep[i] = list == &fv && i == n - 1 ? 1 : cf == 2 || cf == 4;
    for (int j = 0; j < nw; j++) if (list->b[i] == cw[j]) keep[i] = 1;
  }
  for (int k = 0; k < nw; k++) {
    if (has_club(list->b, n, cw[k])) continue;
    int want = g_confed_n ? confed_of(team_country(blk, cw[k])) : 5;
    size_t at = n;
    for (size_t i = 0; i < n && at == n; i++) {
      int mine = 0;
      for (int j = 0; j < nw; j++) if (list->b[i] == cw[j]) mine = 1;
      if (!mine && want && confed_of(team_country(blk, list->b[i])) == want) at = i;
    }
    const char* how = want == 5 ? "an African entrant" : "an entrant of its confederation";
    if (at == n) {
      for (size_t i = n; i-- > 0 && at == n; ) if (i >= sizeof keep || !keep[i]) at = i;
      how = "the last entrant not kept, none of its confederation offered";
    }
    if (at == n) {
      logf("fl26swiss: Club World Cup (the game's) -- winner of cup %u %08x stays out: no entrant of its confederation and every place kept",
           (unsigned)cc[k], cw[k]);
      continue;
    }
    logf("fl26swiss: Club World Cup (the game's) -- winner of cup %u %08x in place of %08x (%s)", (unsigned)cc[k], cw[k],
         list->b[at], how);
    list->b[at] = cw[k];
    if (at < sizeof keep) keep[at] = 1;
  }
  return list;
}

static uint32_t g_cwc[CWC_N];
static int cwc_add(unsigned* n, uint32_t c)
{
  if (*n >= CWC_N || !(c >> 14) || has_club(g_cwc, *n, c)) return 0;
  g_cwc[(*n)++] = c;
  return 1;
}

static char cwc_setcl(uint64_t id, u32vec* list, uint64_t flag)
{
  if (!cwc_cycle_year()) return 1;
  unsigned char* rec = get_rec(CWC_REG);
  unsigned char* g0 = get_rec(cwc_rep(0));
  size_t offered = list && list->b && list->e >= list->b ? (size_t)(list->e - list->b) : 0;
  if (rec && g0 && rec_count(rec) == CWC_N && rec_count(g0)) {
    logf("fl26swiss: Club World Cup -- the game offered %u club(s) on day %d, but the 32 are already drawn; ignored",
         (unsigned)offered, today());
    return 1;
  }
  unsigned n = 0, gaps = 0, game = 0;
  if (g_cwc_every && offered == CWC_N) {
    for (size_t i = 0; i < offered && n == i; i++) cwc_add(&n, list->b[i]);
    if (n != CWC_N) n = 0;
  }
  if (n != CWC_N) {

    const size_t POT3 = 24;
    for (size_t i = 0; i < sizeof CWC_ACCESS / sizeof CWC_ACCESS[0]; i++) {
      if (i == POT3) {
        uint32_t cw[MAX_CCUP_FWD]; uint16_t cc[MAX_CCUP_FWD];
        int nw = ccup_champions(cw, MAX_CCUP_FWD, cc);
        for (int k = 0; k < nw; k++)
          if (cwc_add(&n, cw[k]))
            logf("fl26swiss:   Club World Cup %2u: winner of cup %u -> %08x", n, (unsigned)cc[k], cw[k]);
        for (size_t k = 0; k < offered; k++) if (cwc_add(&n, list->b[k])) game++;
      }
      const char* how = "";
      uint32_t c = 0;
      for (int rank = CWC_ACCESS[i].rank; rank <= FINAL_MAX; rank++) {
        c = cwc_club(CWC_ACCESS[i].reg, rank, &how);
        if (!c) break;
        if ((c >> 14) && !has_club(g_cwc, n, c)) break;
        c = 0;
      }
      if (c && cwc_add(&n, c))
        logf("fl26swiss:   Club World Cup %2u: reg %u position %u -> %08x (%s)", n, (unsigned)CWC_ACCESS[i].reg,
             (unsigned)CWC_ACCESS[i].rank, c, how);
      else gaps++;
    }
    static const uint16_t RESERVE[5] = { R_ENG, R_ESP, R_ITA, R_GER, R_FRA };
    for (int rank = 3, stuck = 0; n < CWC_N && rank <= FINAL_MAX && stuck < 2; rank++) {
      unsigned before = n; const char* how;
      for (int j = 0; j < 5 && n < CWC_N; j++) cwc_add(&n, cwc_club(RESERVE[j], rank, &how));
      stuck = n == before ? stuck + 1 : 0;
    }
    logf("fl26swiss: Club World Cup -- day %d: the game offered %u, field %u (%u of the game's, %u list places without a club)",
         today(), (unsigned)offered, n, game, gaps);
    if (n != CWC_N) {
      logf("fl26swiss: Club World Cup -- short field; the game's own entrants stand");
      return ((setclr_fn)(uintptr_t)g_tramp_setcl)(id, list, flag);
    }
  }
  u32vec v = { g_cwc, g_cwc + CWC_N, g_cwc + CWC_N };
  char ok = ((setclr_fn)(uintptr_t)g_tramp_setcl)(id, &v, flag);
  run_flush();
  u32vec w = { g_cwc, g_cwc + CWC_N, g_cwc + CWC_N };
  ((gdraw_fn)(uintptr_t)(g_base + GDRAW_RVA))(CWC_REG, &w, 1);
  run_flush();
  char line[160]; int p = 0;
  for (int g = 0; g < CWC_GROUPS; g++) {
    unsigned char* rg = get_rec(cwc_rep(g));
    p += snprintf(line + p, sizeof line - p, " %c:%u", 'A' + g, rg ? rec_count(rg) : 0);
  }
  logf("fl26swiss: Club World Cup -- reg 1 holds %u, groups%s", rec ? rec_count(rec) : 0, line);

  uint16_t reps[CWC_GROUPS];
  for (int g = 0; g < CWC_GROUPS; g++) reps[g] = cwc_rep(g);
  struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv = { reps, reps + CWC_GROUPS, reps + CWC_GROUPS };
  ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
  run_flush();
  logf("fl26swiss: Club World Cup -- groups %u..%u handed to register_all", (unsigned)reps[0],
       (unsigned)reps[CWC_GROUPS - 1]);
  return ok;
}

static int season_matches_played(uint16_t reg, int expected);
static int cwc_progress(uint16_t r, void* started)
{
  if (!cwc_cycle_year()) return 0;

  for (int g = 0; g < CWC_GROUPS; g++)
    if (!season_matches_played(cwc_rep(g), g_cwc_every ? 6 : 0)) return 0;
  logf("fl26swiss: Club World Cup -- all groups played, progression at reg %u", (unsigned)r);
  unsigned char* ko = get_rec(CWC_KO);
  if (!ko || rec_count(ko)) return 0;
  static uint32_t buf[16];
  for (int i = 0; i < 16; i++) {
    uint16_t rep = cwc_rep(CWC_BRACKET[i][0]);
    unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(rep);
    uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
    if (rows < 2 || rows > 8) {
      logf("fl26swiss: Club World Cup -- group %c has a table of %u rows; knockout not filled",
           'A' + CWC_BRACKET[i][0], (unsigned)rows);
      return 0;
    }
    buf[i] = *(uint32_t*)(t + CWC_BRACKET[i][1] * 20);
    if (!(buf[i] >> 14) || has_club(buf, i, buf[i])) return 0;
  }
  u32vec v = { buf, buf + 16, buf + 16 };
  ((setcl_fn)(uintptr_t)(g_base + SETCL_RVA))(CWC_KO, &v, 1);
  run_flush();
  logf("fl26swiss: Club World Cup -- knockout reg %u now %u clubs (A1 %08x v B2 %08x ...)",
       (unsigned)CWC_KO, rec_count(ko), buf[0], buf[1]);
  if (rec_count(ko) != 16) return 0;
  start_stage(started, CWC_KO);
  return 1;
}

static uint64_t cwc_dates(uint16_t id, uint64_t reg, void* vec)
{
  int ko = id == CWC_KO;
  uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | (ko ? R_WCKO : R_WCGROUP), vec);
  vec_t* v = (vec_t*)vec;
  size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  date_t* r = (date_t*)v->b;
  size_t want = ko ? 10 : 6;
  static unsigned said = 0; unsigned bit = ko ? 1 : 2;

  if (have == 0 || have > want) {
    if (!(said & bit)) logf("fl26swiss: Club World Cup -- reg %u: the borrowed calendar has %u records (up to %u expected); left as it is",
                            (unsigned)id, (unsigned)have, (unsigned)want);
    said |= bit;
    return rv;
  }
  if (!(said & bit))
    for (size_t i = 0; i < have; i++)
      logf("fl26swiss: Club World Cup -- reg %u borrowed record %u: day %u round %u kind %u", (unsigned)id,
           (unsigned)i, r[i].day, r[i].round, r[i].kind);
  for (size_t i = 0; i < have; i++) {
    size_t k = i * want / have;
    r[i].day = ko ? CWC_KO_DAYS[k] : CWC_GROUP_DAYS[k];
  }
  cont_note(CWC_REG, vec);
  if (!(said & bit))
    logf("fl26swiss: Club World Cup -- reg %u dated: %s days %u..%u (%u records)", (unsigned)id,
         ko ? "knockout" : "groups", r[0].day, r[have - 1].day, (unsigned)have);
  said |= bit;
  return rv;
}

#define MAX_CCUP 128
_Static_assert(MAX_CCUP == MAX_CCUP_FWD, "the Club World Cup sizes its list of champions by MAX_CCUP_FWD");
#define CCUP_MAX_GROUPS 8
#define CCUP_MAX_ENTRY 48
#define CCUP_LIKE_MAX 44
#define CCUP_MAX_DAYS 8
#define R_LIBGROUP 9
#define R_UCLKO    4
#define R_LIBKO    10

typedef struct { uint16_t reg, ko, groups, n; uint16_t ereg[CCUP_MAX_ENTRY]; uint8_t erank[CCUP_MAX_ENTRY];
                 uint16_t ealt[CCUP_MAX_ENTRY];
                 uint8_t efrom[CCUP_MAX_ENTRY];
                 uint16_t fill, national, nd, nc; uint16_t days[CCUP_MAX_DAYS]; uint32_t clubs[CCUP_MAX_ENTRY];
                 int filled_year;
                 uint16_t like;
                 uint8_t region;
                 unsigned rgen;
                 uint8_t cal;
                 uint16_t first[CCUP_MAX_ENTRY];
               } ccup_t;
static ccup_t g_ccup[MAX_CCUP]; static int g_nccup = 0;

static uint16_t g_clike[MAX_CCUP][2]; static int g_nclike = 0;
static uint16_t clike_of(uint16_t ko)
{
  for (int i = 0; i < g_nclike; i++) if (g_clike[i][0] == ko) return g_clike[i][1];
  return 0;
}

static int like_size_ok(unsigned n)
{
  if (n < 2 || n > CCUP_LIKE_MAX || n > CCUP_MAX_ENTRY) return 0;
  return n <= 16 || n == 18 || n == 20 || n == 24 || n == 28 || n == 30 || n == 32 || n == 44;
}
static uint32_t g_ccup_field[MAX_CCUP][CCUP_MAX_ENTRY]; static unsigned g_ccup_nf[MAX_CCUP];
static unsigned g_ccup_done[MAX_CCUP];
static int g_ccup_anew_year[MAX_CCUP];

enum { CR_NONE = 0, CR_LIB, CR_AFC, CR_N };
static const char* const CR_NAME[CR_N] = { "the days of before", "the Libertadores' weeks free",
                                           "the AFC Champions League's weeks free" };
static const uint32_t CCUP_GROUP_DAYS[CR_N][2][6] = {
  { { 327, 334, 26, 33, 40, 47 }, { 328, 335, 27, 34, 41, 48 } },
  { { 327, 334, 19, 26, 47, 54 }, { 328, 335, 20, 27, 48, 55 } },
  { { 327, 334, 12, 19, 26, 33 }, { 328, 335, 13, 20, 27, 34 } },
};
static const uint32_t CCUP_KO_DAYS[CR_N][2][7] = {
  { { 75, 82, 96, 103, 117, 124, 138 }, { 76, 83, 97, 104, 118, 125, 139 } },
  { { 68, 89, 96, 110, 124, 131, 145 }, { 69, 90, 97, 111, 125, 132, 146 } },
  { { 47, 68, 82, 89, 103, 117, 131 }, { 48, 69, 83, 90, 104, 118, 132 } },
};

static unsigned g_ccup_gen = 1;
static int ccup_region(ccup_t* c);

static uint16_t g_ccup_gday0[MAX_CCUP];

static uint16_t ccup_rep(const ccup_t* c, int g) { return (uint16_t)(c->reg + 1024 * (g + 1)); }

static int ccup_tier(const ccup_t* c)
{
  for (int e = 0; e < c->n && e < CCUP_MAX_ENTRY; e++) if (c->erank[e] == 1) return 0;
  return 1;
}

static int ccup_like_ok(const ccup_t* c);

static const uint32_t LCUP_OLD_DAYS[7] = { 256, 287, 291, 314, 326, 340, 356 };
static uint32_t ccup_day(const ccup_t* c, int ko, int j)
{
  if (ko && c->like && !ccup_like_ok(c)) return LCUP_OLD_DAYS[j < 7 ? j : 6];
  if (ko && c->nd) return c->days[j < c->nd ? j : c->nd - 1];
  int cr = ccup_region((ccup_t*)c);
  return ko ? CCUP_KO_DAYS[cr][ccup_tier(c)][j] : CCUP_GROUP_DAYS[cr][ccup_tier(c)][j];
}
static int ccup_world(const ccup_t* c)
{
  if (!c->groups) return get_rec(c->ko) != 0;
  return get_rec(c->reg) && get_rec(c->ko) && get_rec(ccup_rep(c, 0)) && get_rec(ccup_rep(c, c->groups - 1));
}

static int ccup_of(uint16_t id, int* ko)
{
  for (int k = 0; k < g_nccup; k++) {
    const ccup_t* c = &g_ccup[k];
    *ko = id == c->ko;
    if (id == c->reg || id == c->ko) return k;
    if (c->groups && id > 1024 && (id & 0x3ff) == c->reg && id <= ccup_rep(c, c->groups - 1)) return k;
  }
  return -1;
}

static int ccup_taken(uint32_t c)
{
  static const uint16_t SHIPPED[] = { 9, 8, 15 };
  for (int k = 0; k < g_nccup; k++)
    if (!g_ccup[k].national && has_club(g_ccup_field[k], g_ccup_nf[k], c)) return 1;
  for (unsigned i = 0; i < sizeof SHIPPED / sizeof SHIPPED[0]; i++) {
    unsigned char* rec = get_rec(SHIPPED[i]);
    if (rec && has_club(rec_clubs(rec), rec_count(rec), c)) return 1;
  }
  return 0;
}

static unsigned world_cup_clubs(uint32_t* out, unsigned cap)
{
  unsigned n = 0;
  for (int k = 0; k < g_nccup; k++) {
    const ccup_t* c = &g_ccup[k];
    if (c->national || c->cal) continue;
    for (unsigned i = 0; i < g_ccup_nf[k] && n < cap; i++)
      if (!has_club(out, n, g_ccup_field[k][i])) out[n++] = g_ccup_field[k][i];
    uint16_t regs[2 + CCUP_MAX_GROUPS]; int nr = 0;
    regs[nr++] = c->reg;
    if (c->ko && c->ko != c->reg) regs[nr++] = c->ko;
    for (int g = 0; g < c->groups && g < CCUP_MAX_GROUPS; g++) regs[nr++] = ccup_rep(c, g);
    for (int r = 0; r < nr; r++) {
      unsigned char* rec = get_rec(regs[r]);
      unsigned rc = rec ? rec_count(rec) : 0;
      for (unsigned i = 0; i < rc && n < cap; i++) {
        uint32_t x = rec_clubs(rec)[i];
        if ((x >> 14) && (x >> 14) != 0x3ffff && !has_club(out, n, x)) out[n++] = x;
      }
    }
  }
  return n;
}

__declspec(dllexport) int fl26_swiss_ccup(const uint16_t* v, int n)
{

  if ((!v && n) || n < 0) return -1;
  g_nccup = 0;
  g_ccup_gen++;
  size_t p = 0;
  for (int i = 0; i < n && g_nccup < MAX_CCUP; i++) {
    ccup_t* c = &g_ccup[g_nccup];
    c->reg = v[p]; c->ko = v[p + 1]; c->groups = v[p + 2]; unsigned ne = v[p + 3]; p += 4;
    c->n = 0; c->fill = c->national = c->nd = c->nc = 0; c->filled_year = -1; c->like = 0; c->cal = 0;
    memset(c->ealt, 0, sizeof c->ealt);
    memset(c->efrom, 0, sizeof c->efrom);
    memset(c->first, 0, sizeof c->first);
    g_ccup_gday0[g_nccup] = 0;
    for (unsigned e = 0; e < ne; e++, p += 2)
      if (c->n < CCUP_MAX_ENTRY) { c->ereg[c->n] = v[p]; c->erank[c->n] = (uint8_t)v[p + 1]; c->n++; }
    if (!c->groups) {
      c->reg = c->ko;
      c->like = clike_of(c->ko);
      if (c->like) {
        if (ne > CCUP_MAX_ENTRY || !like_size_ok(c->n)) {
          logf("fl26swiss: cup %u -- a single-match knockout of %u clubs is not a field the bracket screen draws; left out",
               (unsigned)c->ko, (unsigned)ne);
          continue;
        }
        logf("fl26swiss: cup %u from the world file: a single-match knockout of %u, shaped and dated as reg %u",
             (unsigned)c->ko, (unsigned)c->n, (unsigned)c->like);
        g_nccup++;
        continue;
      }
      if (c->n != 2 && c->n != 4 && c->n != 8 && c->n != 16 && c->n != 32) {
        logf("fl26swiss: cup %u -- a knockout of %u clubs is not 2, 4, 8, 16 or 32; left out", (unsigned)c->ko,
             (unsigned)c->n);
        continue;
      }
      logf("fl26swiss: cup %u from the world file: a knockout of %u", (unsigned)c->ko, (unsigned)c->n);
      g_nccup++;
      continue;
    }
    if (c->groups > CCUP_MAX_GROUPS || c->n != 4u * c->groups) {
      logf("fl26swiss: cup %u -- %u group(s) and %u entries do not make groups of four; left out",
           (unsigned)c->reg, (unsigned)c->groups, (unsigned)c->n);
      continue;
    }
    logf("fl26swiss: cup %u (knockout %u) from the world file: %u groups, %u entries", (unsigned)c->reg,
         (unsigned)c->ko, (unsigned)c->groups, (unsigned)c->n);
    g_nccup++;
  }
  return g_nccup;
}

__declspec(dllexport) int fl26_swiss_ccup_opts(const uint32_t* v, int n)
{
  int got = 0;
  size_t p = 0;
  for (int i = 0; v && i < n; i++) {
    uint32_t ko = v[p], fill = v[p + 1], national = v[p + 2], nd = v[p + 3];
    p += 4;
    const uint32_t* days = v + p; p += nd;
    uint32_t nc = v[p++];
    const uint32_t* clubs = v + p; p += nc;
    ccup_t* c = 0;
    for (int k = 0; k < g_nccup; k++) if (g_ccup[k].ko == ko) c = &g_ccup[k];
    if (!c) { logf("fl26swiss: cup options for %u -- no such cup in the list; left out", (unsigned)ko); continue; }
    c->fill = (uint16_t)(fill <= 365 ? fill : 0); c->national = national ? 1 : 0;
    c->nd = 0;
    for (uint32_t j = 0; j < nd && j < CCUP_MAX_DAYS; j++) if (days[j] >= 1 && days[j] <= 365) c->days[c->nd++] = (uint16_t)days[j];
    c->nc = 0;
    for (uint32_t j = 0; j < nc && j < CCUP_MAX_ENTRY; j++) if (clubs[j] && !(clubs[j] >> 18)) c->clubs[c->nc++] = clubs[j];
    if (c->nc && c->nc != c->n) {
      logf("fl26swiss: cup %u -- %u invited clubs for a field of %u; the invitations are dropped",
           (unsigned)ko, (unsigned)c->nc, (unsigned)c->n);
      c->nc = 0;
    }
    logf("fl26swiss: cup %u options -- fill %s%u, %s, %u day(s), %u invited club(s)", (unsigned)ko,
         c->fill ? "on day " : "with the play-off ", (unsigned)c->fill, c->national ? "national" : "continental",
         (unsigned)c->nd, (unsigned)c->nc);
    got++;
  }
  return got;
}

__declspec(dllexport) int fl26_swiss_ccup_alt(const uint16_t* v, int n)
{
  int got = 0;
  for (int i = 0; v && i < n; i++) {
    uint16_t ko = v[3 * i], e = v[3 * i + 1], league = v[3 * i + 2];
    ccup_t* c = 0;
    for (int k = 0; k < g_nccup; k++) if (g_ccup[k].ko == ko) c = &g_ccup[k];
    if (!c || e >= c->n || c->erank[e]) {
      logf("fl26swiss: cup %u -- alt for entry %u does not name a cup winner's entry; left out", (unsigned)ko, (unsigned)e);
      continue;
    }
    c->ealt[e] = league & 0x3ff;
    c->efrom[e] = (uint8_t)(league >> 10);
    g_ccup_gen++;
    got++;
  }
  if (got) logf("fl26swiss: %d cup winner place(s) with a league to fall back on", got);
  return got;
}

__declspec(dllexport) int fl26_swiss_ccup_like(const uint16_t* v, int n)
{
  g_nclike = 0;
  for (int i = 0; v && i < n && g_nclike < MAX_CCUP; i++) {
    uint16_t ko = v[2 * i], like = v[2 * i + 1];
    if ((!fl27_new_cup(ko) && (ko < 176 || ko > 1023)) || like < 2 || like > 175) {
      logf("fl26swiss: single-match cup record %u like %u -- not a cup of ours and a shipped cup; left out", (unsigned)ko, (unsigned)like);
      continue;
    }
    g_clike[g_nclike][0] = ko; g_clike[g_nclike][1] = like; g_nclike++;
  }
  logf("fl26swiss: %d single-match league cup(s) named by the world file", g_nclike);
  return g_nclike;
}

static int ccup_like_ok(const ccup_t* c)
{
  if (!c->like || c->groups) return 0;
  unsigned char* r = get_rec(c->ko);
  if (!r) return 0;
  uint32_t fmt = (*(uint32_t*)(r + 0x308) >> 23) & 0x3f, br = *(uint32_t*)(r + 0x30c) & 0x7f;
  return fmt == 2 && br == c->n;
}

static unsigned ccup_size(const ccup_t* c)
{
  if (!c->like || ccup_like_ok(c)) return c->n;
  unsigned char* r = get_rec(c->ko);
  unsigned br = r ? (*(uint32_t*)(r + 0x30c) & 0x7f) : 0, p = 1;
  while (p * 2 <= br && p * 2 <= c->n) p *= 2;
  static uint16_t said[MAX_CCUP]; static int nsaid = 0; int seen = 0;
  for (int i = 0; i < nsaid; i++) seen |= said[i] == c->ko;
  if (!seen && nsaid < MAX_CCUP) {
    said[nsaid++] = c->ko;
    logf("fl26swiss: cup %u -- the world file makes it a single-match cup of %u, but this career's row is format %u, bracket %u: "
         "the old two-legged knockout of %u is played", (unsigned)c->ko, (unsigned)c->n,
         r ? (unsigned)((*(uint32_t*)(r + 0x308) >> 23) & 0x3f) : 0u, br, p >= 2 ? p : 0u);
  }
  return p >= 2 ? p : 0;
}

__declspec(dllexport) int fl26_swiss_ccup_cal(const uint16_t* v, int n)
{
  int got = 0;
  for (int i = 0; v && i < n; i++)
    for (int k = 0; k < g_nccup; k++)
      if (g_ccup[k].ko == v[i]) {
        g_ccup[k].cal = 1;
        got++;
        logf("fl26swiss: cup %u -- on the South American calendar%s",
             (unsigned)g_ccup[k].ko, g_ccup[k].fill ? "" : " (no fill day: it will never be filled)");
      }
  return got;
}

__declspec(dllexport) int fl26_swiss_ccup_first(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  int got = 0;
  size_t p = 0;
  for (int i = 0; i < n; i++) {
    uint16_t ko = v[p], cnt = v[p + 1];
    const uint16_t* ids = v + p + 2;
    p += 2 + (size_t)cnt;
    for (int k = 0; k < g_nccup; k++)
      if (g_ccup[k].ko == ko) {
        memset(g_ccup[k].first, 0, sizeof g_ccup[k].first);
        for (unsigned j = 0; j < cnt && j < CCUP_MAX_ENTRY; j++)
          g_ccup[k].first[j] = ids[j];
        got++;
        logf("fl26swiss: cup %u -- %u first-season fallback club(s)%s",
             (unsigned)ko, (unsigned)cnt, cnt ? " configured" : "");
      }
  }
  return got;
}

#define MAX_LPRE 16
#define LPRE_TIES 8
#define LPRE_MAX 19

typedef struct { uint16_t reg, ko, fill, ties; uint16_t days[2]; uint16_t ereg[2 * LPRE_MAX];
                 uint8_t erank[2 * LPRE_MAX]; uint16_t ealt[2 * LPRE_MAX]; uint8_t efrom[2 * LPRE_MAX];
                 int filled_year; uint32_t club[2 * LPRE_MAX]; unsigned nclub;
                 uint8_t single, alias, feed8, poko; int ko_year;
                 uint32_t gwin[8]; int gwin_year;
                 uint8_t managed;
                 uint8_t reseed;
                 uint16_t rows; } lpre_t;
static lpre_t g_lpre[MAX_LPRE]; static int g_nlpre = 0;

static int modern_conmebol(void)
{
  for (int i = 0; i < g_nlpre; i++)
    if (g_lpre[i].alias) return 1;
  return 0;
}
static volatile uint16_t* g_single_po_slots = 0;
static int season_ord(int d);
static uint16_t lpre_tie(const lpre_t* l, int k) { return (uint16_t)(l->reg + (l->reg == QA_CCC_PRE ? 1 : 1024) * (k + 1)); }

static int lpre_rows(const lpre_t* l)
{
  if (l->managed) return l->rows;
  return (l->alias || l->single || l->poko || l->ties > LPRE_TIES) ? l->ties : LPRE_TIES;
}

static int lpre_of(uint16_t id, int* tie)
{
  for (int i = 0; i < g_nlpre; i++) {
    if (id == g_lpre[i].reg) { *tie = -1; return i; }
    if (g_lpre[i].reg == QA_CCC_PRE && id > QA_CCC_PRE && id <= QA_CCC_PRE + lpre_rows(&g_lpre[i])) {
      *tie = id - QA_CCC_PRE - 1;
      return i;
    }
    if (id > 1024 && (id & 0x3ff) == g_lpre[i].reg && (id >> 10) <= lpre_rows(&g_lpre[i])) { *tie = (id >> 10) - 1; return i; }
  }
  return -1;
}
static int lpre_world(const lpre_t* l)
{
  if (!get_rec(l->reg)) return 0;
  for (int k = 0; k < lpre_rows(l); k++)
    if (!get_rec(lpre_tie(l, k))) return 0;
  return 1;
}
static int lpre_year(void) { return (abs_day() + 183) / 365; }

static int lpre_matches(const lpre_t* l)
{
  int m = ccup_matches(l->reg);
  if (m < 0) return -1;
  for (int k = 0; k < lpre_rows(l); k++) { int x = ccup_matches(lpre_tie(l, k)); if (x > 0) m += x; }
  return m;
}

static void po_fill(void);
__declspec(dllexport) int fl26_swiss_lpre(const uint16_t* v, int n)
{

  if ((!v && n) || n < 0) return -1;
  g_nlpre = 0;
  size_t p = 0;
  for (int i = 0; i < n; i++) {
    uint16_t reg = v[p], ko = v[p + 1], fill = v[p + 2], d1 = v[p + 3], d2 = v[p + 4];
    unsigned ne = v[p + 5];
    const uint16_t* e = v + p + 6;
    p += 6 + 2 * (size_t)ne;
    int k = -1;
    for (int j = 0; j < g_nccup; j++) if (ko && g_ccup[j].ko == ko) k = j;

    if (g_nlpre >= MAX_LPRE || (ko && k < 0) || ne < 2 || ne > 2 * LPRE_MAX || ne % 2 ||
        ((reg <= 2 || reg > 1023) &&
         !(reg == QA_CCC_PRE && ko == QA_CCC_KO && ne == 22 && fl27_new_cup(reg) &&
           fl27_new_cup(reg + 11) && fl27_new_cup(ko)))
        || !fill || fill > 365 || !d1 || d1 > 365 || !d2 || d2 > 365) {
      logf("fl26swiss: pre-round %u of cup %u (%u entries) -- not one this module can run; left out",
           (unsigned)reg, (unsigned)ko, ne);
      continue;
    }
    lpre_t* l = &g_lpre[g_nlpre++];
    memset(l, 0, sizeof *l);
    l->reg = reg; l->ko = ko; l->fill = fill; l->days[0] = d1; l->days[1] = d2;
    l->ties = (uint16_t)(ne / 2); l->rows = l->ties; l->filled_year = -1; l->ko_year = -1; l->gwin_year = -1;
    for (unsigned j = 0; j < ne; j++) { l->ereg[j] = e[2 * j]; l->erank[j] = (uint8_t)e[2 * j + 1]; }
    int fed = 0;
    for (unsigned j = 0; k >= 0 && j < g_ccup[k].n; j++) {
      int t;
      if (!g_ccup[k].erank[j] && lpre_of(g_ccup[k].ereg[j], &t) == g_nlpre - 1 && t >= 0 && t < l->ties) fed++;
    }
    logf("fl26swiss: pre-round %u from the world file: %u tie(s) for cup %u (%d of its places), filled from day %u, "
         "played on days %u and %u", (unsigned)reg, (unsigned)l->ties, (unsigned)ko, fed, (unsigned)fill,
         (unsigned)d1, (unsigned)d2);
  }
  po_fill();
  return g_nlpre;
}

__declspec(dllexport) int fl26_swiss_lpre_alt(const uint16_t* v, int n)
{
  int got = 0;
  for (int i = 0; v && i < n; i++) {
    uint16_t master = v[4 * i], slot = v[4 * i + 1], alt = v[4 * i + 2], from = v[4 * i + 3];
    if (!slot || !alt || !from) continue;
    for (int j = 0; j < g_nlpre; j++) {
      lpre_t* l = &g_lpre[j];
      if (l->reg != master || slot > 2u * l->ties) continue;
      unsigned at = slot - 1;
      l->ealt[at] = alt;
      l->efrom[at] = (uint8_t)(from > FINAL_MAX ? FINAL_MAX : from);
      got++;
      logf("fl26swiss: pre-round %u entry %u -- cup-winner fallback source %u from position %u",
           (unsigned)master, (unsigned)slot, (unsigned)alt, (unsigned)l->efrom[at]);
      break;
    }
  }
  return got;
}

__declspec(dllexport) int fl26_swiss_lpre_single(const uint16_t* v, int n)
{
  int got = 0;
  for (int i = 0; v && i < n; i++)
    for (int j = 0; j < g_nlpre; j++)
      if (g_lpre[j].reg == v[i]) {
        g_lpre[j].single = 1;
        if (g_single_po_slots)
          for (int q = 0; q < MAX_LPRE; q++)
            if (g_single_po_slots[q] == 0xfffe || g_single_po_slots[q] == v[i]) {
              g_single_po_slots[q] = v[i];
              break;
            }
        got++;
        logf("fl26swiss: pre-round %u -- one match a tie, on day %u",
             (unsigned)v[i], (unsigned)g_lpre[j].days[0]);
      }
  return got;
}

static unsigned lpre_clubs(const lpre_t* l, uint32_t* out)
{

  if (lpre_matches(l) <= 0) return 0;
  unsigned n = 0;
  for (int k = 0; k < l->ties; k++) {
    unsigned char* t = get_rec(lpre_tie(l, k));
    if (!t || rec_count(t) != 2) return 0;
    out[n++] = rec_clubs(t)[0]; out[n++] = rec_clubs(t)[1];
  }
  return n;
}

static int lpre_has(uint16_t ko, uint32_t c)
{
  for (int i = 0; i < g_nlpre; i++) {
    if (g_lpre[i].ko != ko) continue;
    uint32_t cl[2 * LPRE_MAX];
    unsigned n = lpre_clubs(&g_lpre[i], cl);
    if (has_club(cl, n, c)) return 1;
  }
  return 0;
}

static int modern_suda_ccup(void)
{
  for (int k = 0; k < g_nccup; k++) {
    const ccup_t* c = &g_ccup[k];
    if (c->national || c->groups != 8) continue;
    for (unsigned i = 0; i < c->n; i++)
      if (c->ereg[i] == 8 && c->erank[i] == 255) return k;
  }
  return -1;
}
static int lpre_is_suda(const lpre_t* l)
{
  int k = modern_suda_ccup();
  return k >= 0 && l && l->single && l->ko == g_ccup[k].ko;
}
static const ccup_t* lpre_cup(const lpre_t* l)
{
  if (!l) return 0;
  for (int k = 0; k < g_nccup; k++)
    if (g_ccup[k].ko == l->ko) return &g_ccup[k];
  return 0;
}
static int lpre_cal(const lpre_t* l)
{
  const ccup_t* c = lpre_cup(l);
  return c && c->cal;
}

static uint32_t kept_conmebol_holder(uint16_t reg)
{
  cupwin_t* w = cupwin_of(reg);
  int ad = abs_day();
  if (!w || ad < w->day || ad - w->day > 330 || !(w->club >> 14)) return 0;
  return canon_club(w->club);
}

static unsigned lib9_titleholders(uint32_t holder[2])
{
  holder[0] = holder[1] = 0;

  if (!modern_conmebol()) return 0;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  if (!blk) return 0;

  int sk = modern_suda_ccup();
  uint32_t candidate[2] = {
    kept_conmebol_holder(10),
    sk >= 0 ? kept_conmebol_holder(g_ccup[sk].ko)
            : kept_conmebol_holder(CUPWIN_LIB_RUNNER)
  };
  unsigned n = 0;
  for (int h = 0; h < 2; h++) {
    uint32_t club = candidate[h];
    if (!club) continue;
    if (g_confed_n && confed_of(team_country(blk, club)) != 4) continue;
    if (h && holder[0] && same_club(club, holder[0])) continue;
    holder[h] = club;
    n++;
  }
  return n;
}

static int lib_path_has_except(uint32_t c, int skip)
{
  c = canon_club(c);
  for (int i = 0; i < g_nlpre; i++) {
    const lpre_t* l = &g_lpre[i];
    if (i == skip || !l->alias) continue;

    uint32_t cl[2 * LPRE_MAX];
    unsigned n = lpre_clubs(l, cl);
    if (has_club(cl, n, c)) return 1;

    if (n) continue;

    for (unsigned j = 0; j < 2u * l->ties; j++) {
      int ftk = -1;
      uint32_t fe = (l->erank[j] || lpre_of(l->ereg[j], &ftk) < 0) ? fe_club(l->reg, j) : 0;
      if (fe) { if (same_club(c, fe)) return 1; continue; }
      if (!l->erank[j]) continue;
      const char* how = "";
      uint32_t v = cwc_club(l->ereg[j], l->erank[j], &how);
      if ((v >> 14) && same_club(c, canon_club(v))) return 1;
    }
  }
  return 0;
}
static int lib_path_has(uint32_t c) { return lib_path_has_except(c, -1); }

static int lib_reserved_except(uint32_t c, int skip_lpre)
{
  c = canon_club(c);
  uint32_t holder[2] = { 0, 0 };
  lib9_titleholders(holder);
  if (has_club(g_cont[0], g_ncont[0], c) || has_club(g_cont[1], g_ncont[1], c)) return 1;
  if ((holder[0] && same_club(c, holder[0])) || (holder[1] && same_club(c, holder[1]))) return 1;
  return lib_path_has_except(c, skip_lpre);
}
static int lib_reserved(uint32_t c) { return lib_reserved_except(c, -1); }

static int lib9_has(uint32_t c)
{
  unsigned char* g = get_rec(R_LIBGROUP);
  unsigned m = g ? rec_count(g) : 0;
  c = canon_club(c);
  if (!(c >> 14)) return 0;
  for (unsigned i = 0; i < m && i < 64; i++) {
    uint32_t a = rec_clubs(g)[i];
    if ((a >> 14) && same_club(canon_club(a), c)) return 1;
  }
  return 0;
}
static int lib_taken(uint32_t c) { return lib_reserved(c) || lib9_has(c); }

static uint32_t conmebol_fallback(void* blk, const uint32_t* taken, unsigned nt)
{
  uint32_t na = 0;
  unsigned char* a = team_array(&na);
  if (!blk || !a || !g_confed_n) return 0;

  for (int pass = 0; pass < 2; pass++) {
    for (uint32_t i = 0; i < na; i++) {
      uint32_t c = team_at(a, i);
      if (c == 0xffffffffu || !(c >> 14) || (c >> 14) == 0x3ffff || (c & 0x3fff) != i) continue;
      c = canon_club(c);
      if (has_club(taken, nt, c)) continue;
      if (confed_of(team_country(blk, c)) != 4) continue;
      if (lib_reserved(c)) continue;

      int in_pool = club_pool(blk, c, POOL_LATAM);
      if (pass == 0 && !in_pool) continue;
      if (pass == 1 && in_pool) continue;
      return c;
    }
  }
  return 0;
}

static void lib9_clean(u32vec* list)
{
  if (!list || !list->b || list->e <= list->b) return;
  size_t n = (size_t)(list->e - list->b);

  for (size_t i = 0; i < n; i++)
    for (size_t j = i + 1; j < n; j++)
      if (same_club(list->b[i], list->b[j]))
        logf("fl26swiss: Libertadores group stage -- day %d: %08x is in the list twice (places %u and %u)",
             today(), list->b[i], (unsigned)i + 1, (unsigned)j + 1);

  int any = 0;
  for (int i = 0; i < g_nlpre && !any; i++) any = g_lpre[i].alias;
  if (!any || today() >= 34) return;

  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  if (!blk) return;
  cont_build();

  for (size_t i = 0; i < n; i++) {
    uint32_t c = canon_club(list->b[i]);
    if (!lib_path_has(c)) continue;
    uint32_t sub = conmebol_fallback(blk, list->b, (unsigned)n);
    if (sub) list->b[i] = sub;
    logf("fl26swiss: Libertadores group stage -- day %d: %08x is reserved for F1/F2; %s %08x",
         today(), c, sub ? "replaced by spare CONMEBOL filler" : "NO safe CONMEBOL filler to replace it,", sub);
  }
}

static void lib9_holders(u32vec* list)
{
  if (!list || !list->b || list->e <= list->b) return;
  size_t n = (size_t)(list->e - list->b);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  if (!blk) return;

  uint32_t holder[2] = { 0, 0 };
  lib9_titleholders(holder);
  int sk = modern_suda_ccup();
  const char* name[2] = {
    "Libertadores holder",
    sk >= 0 ? "Sudamericana holder" : "Libertadores runner-up"
  };
  unsigned char* r8 = get_rec(8);

  for (int h = 0; h < 2; h++) {
    uint32_t club = holder[h];
    if (!club) continue;
    if (has_club(list->b, n, club)) {
      logf("fl26swiss: Libertadores group stage -- retained %s %08x already present and protected",
           name[h], club);
      continue;
    }

    int place = -1;
    for (int pass = 0; pass < 2 && place < 0; pass++) {
      for (size_t i = 0; i < n; i++) {
        uint32_t old = list->b[i];
        if (!(old >> 14)) continue;
        if ((holder[0] && same_club(old, holder[0])) ||
            (holder[1] && same_club(old, holder[1]))) continue;
        if (has_club(g_cont[0], g_ncont[0], old)) continue;
        if (lib_path_has(old)) continue;
        if (r8 && has_club(rec_clubs(r8), rec_count(r8), old)) continue;
        if (!pass && !club_pool(blk, old, POOL_LATAM)) continue;
        place = (int)i;
        break;
      }
    }

    if (place < 0) {
      logf("fl26swiss: Libertadores group stage -- retained %s %08x has NO protected spare direct place",
           name[h], club);
      continue;
    }
    uint32_t old = list->b[place];
    list->b[place] = club;
    logf("fl26swiss: Libertadores group stage -- retained %s %08x takes reserved direct place %u from %08x",
         name[h], club, (unsigned)place + 1, old);
  }
}

static uint32_t lpre_winner(uint16_t id, const char** how)
{
  int k, i = lpre_of(id, &k);
  if (i < 0 || k < 0 || k >= g_lpre[i].ties) return 0;
  const lpre_t* l = &g_lpre[i];
  unsigned char* t = get_rec(id);
  if (lpre_matches(l) > 0 && t && rec_count(t) == 2) {
    uint32_t a = rec_clubs(t)[0], b = rec_clubs(t)[1], w = 0;
    ((winner_fn)(uintptr_t)(g_base + WINNER_RVA))(&w, id);
    if ((w >> 14) && (same_club(w, a) || same_club(w, b))) { *how = "pre-round winner"; return canon_club(same_club(w, a) ? a : b); }
    *how = "pre-round, no winner read: the better placed";
    return canon_club(b);
  }
  if (l->nclub == 2u * l->ties) { *how = "pre-round not played: the better placed"; return l->club[2 * k + 1]; }
  *how = "pre-round never filled: the better placed";
  for (int rank = l->erank[2 * k + 1]; rank >= 1 && rank <= FINAL_MAX; rank++) {
    const char* h2 = "";
    uint32_t c = cwc_club(l->ereg[2 * k + 1], rank, &h2);
    if (!c) break;
    if (c >> 14) return canon_club(c);
  }
  return 0;
}

static int lpre_decided(const lpre_t* l, uint32_t* win)
{
  if (!l || lpre_matches(l) <= 0) return 0;
  for (int k = 0; k < l->ties; k++) {
    const char* how = "";
    win[k] = lpre_winner(lpre_tie(l, k), &how);
    if (!win[k] || strcmp(how, "pre-round winner")) return 0;
  }
  return 1;
}

#define CONM_LIB_CID        5
#define CONM_LIBQ_REG       8
#define CONM_OWNER_RVA      0x3705e10
#define CONM_MATCH_BASE     0x13146e8
#define CONM_MATCH_CAP      0x131471b
#define CONM_MATCH_STRIDE   0x254
#define CONM_RNDREC_RVA     0x1579bd0

static int libq_records(uint16_t reg, int* unplayed)
{
  const unsigned char* bs = (const unsigned char*)(uintptr_t)(g_base + CONM_MATCH_BASE);
  const unsigned char* cs = (const unsigned char*)(uintptr_t)(g_base + CONM_MATCH_CAP);

  if (bs[0] != 0 /* offline */ || bs[1] != 0 /* offline */ || bs[2] != 0 /* offline */ ||
      cs[0] != 0 /* offline */ || cs[1] != 0 /* offline */)
    return -1;

  uint32_t base = *(const uint32_t*)(bs + 3);
  uint32_t cap  = *(const uint32_t*)(cs + 2);

  void** owner = *(void***)(uintptr_t)(g_base + CONM_OWNER_RVA);
  unsigned char* blk = owner ? (unsigned char*)owner[0x48 / 8] : 0;

  if (!blk || !cap || cap > 200000) return -1;

  int n = 0;
  *unplayed = 0;
  for (uint32_t i = 0; i < cap; i++) {
    unsigned char* m = blk + base + (size_t)i * CONM_MATCH_STRIDE;
    if (*(uint16_t*)m == 0xffff || *(uint16_t*)(m + 4) != reg) continue;
    n++;
    if (!(m[7] & 0x40)) (*unplayed)++;
  }
  return n;
}

static int libq_decided(const lpre_t* l, uint32_t* win)
{
  if (lpre_matches(l) <= 0) return 0;
  for (int k = 0; k < l->ties; k++) {
    int unplayed = 0, n = libq_records(lpre_tie(l, k), &unplayed);
    if (n <= 0 || unplayed) return 0;
  }
  for (int k = 0; k < l->ties; k++) {
    const char* how = "";
    win[k] = lpre_winner(lpre_tie(l, k), &how);
    if (!win[k] || strcmp(how, "pre-round winner")) return 0;
  }
  return 1;
}

static uint32_t g_lib8_last[4][2];

static int libq_leg_pair(uint32_t* c, uint32_t a, uint32_t b, uint32_t pa, uint32_t pb,
                         uint32_t na, uint32_t nb, int* leg)
{
  uint32_t h = c[0], w = c[1];
  *leg = 0;
  if (same_club(h, na) && same_club(w, nb)) { *leg = 1; return 0; }
  if (same_club(h, nb) && same_club(w, na)) { *leg = 2; return 0; }
  const uint32_t x[3] = { a, pa, na }, y[3] = { b, pb, nb };
  for (int s = 0; s < 3; s++) {
    if (!x[s] || !y[s]) continue;
    int fwd = same_club(h, x[s]) || same_club(w, y[s]);
    int rev = same_club(h, y[s]) || same_club(w, x[s]);
    if (fwd == rev) continue;
    c[0] = fwd ? na : nb;
    c[1] = fwd ? nb : na;
    return *leg = fwd ? 1 : 2;
  }
  return -1;
}

static int libq_match_swap(uint16_t reg, uint32_t a, uint32_t b,
                           uint32_t pa, uint32_t pb,
                           uint32_t na, uint32_t nb, int* played)
{
  const unsigned char* bs = (const unsigned char*)(uintptr_t)(g_base + CONM_MATCH_BASE);
  const unsigned char* cs = (const unsigned char*)(uintptr_t)(g_base + CONM_MATCH_CAP);

  if (bs[0] != 0 /* offline */ || bs[1] != 0 /* offline */ || bs[2] != 0 /* offline */ ||
      cs[0] != 0 /* offline */ || cs[1] != 0 /* offline */)
    return -1;

  uint32_t base = *(const uint32_t*)(bs + 3);
  uint32_t cap  = *(const uint32_t*)(cs + 2);

  void** owner = *(void***)(uintptr_t)(g_base + CONM_OWNER_RVA);
  unsigned char* blk = owner ? (unsigned char*)owner[0x48 / 8] : 0;

  if (!blk || !cap || cap > 200000) return -1;

  int n = 0, taken = 0, nopen = 0;
  uint32_t* open[8];
  for (uint32_t i = 0; i < cap; i++) {
    unsigned char* m = blk + base + (size_t)i * CONM_MATCH_STRIDE;
    if (*(uint16_t*)m == 0xffff || *(uint16_t*)(m + 4) != reg) continue;

    uint32_t* c = (uint32_t*)(m + 0x14);
    int leg;
    if (m[7] & 0x40) {
      uint32_t look[2] = { c[0], c[1] };
      libq_leg_pair(look, a, b, pa, pb, na, nb, &leg);
      taken |= leg;
      (*played)++;
      continue;
    }

    uint32_t was0 = c[0], was1 = c[1];
    int got = libq_leg_pair(c, a, b, pa, pb, na, nb, &leg);
    if (got < 0) {
      if (nopen < 8) open[nopen++] = c;
      continue;
    }
    if (got > 0)
      logf("fl26swiss: Libertadores phase 3 -- tie %u: %s leg %08x v %08x -> %08x v %08x",
           (unsigned)reg, leg == 1 ? "first" : "return", was0, was1, c[0], c[1]);
    taken |= leg;
    n++;
  }
  for (int k = 0; k < nopen; k++) {
    uint32_t* c = open[k];
    int both = (same_club(c[0], na) || same_club(c[0], nb)) &&
               (same_club(c[1], na) || same_club(c[1], nb));
    int leg = taken == 1 ? 2 : taken == 2 ? 1 : 0;
    if (!both || !leg || nopen > 1) {
      logf("fl26swiss: Libertadores phase 3 -- tie %u: a match holds %08x v %08x, "
           "no leg of %08x v %08x; left alone", (unsigned)reg, c[0], c[1], na, nb);
      continue;
    }
    logf("fl26swiss: Libertadores phase 3 -- tie %u: a match held %08x v %08x, given the %s leg",
         (unsigned)reg, c[0], c[1], leg == 1 ? "first" : "return");
    c[0] = leg == 1 ? na : nb;
    c[1] = leg == 1 ? nb : na;
    n++;
  }
  return n;
}

typedef unsigned char* (*libq_rndrec_fn)(uint16_t* id, uint32_t* round);

static unsigned char* libq_round_rec(uint16_t tid, uint32_t round)
{
  uint16_t id = tid;
  uint32_t rd = round;
  unsigned char* r =
      ((libq_rndrec_fn)(uintptr_t)(g_base + CONM_RNDREC_RVA))(&id, &rd);

  if (!r || (*(uint32_t*)(r + 0x204) >> 26) != round) return 0;
  return r;
}

static int libq_round_swap(uint16_t tid, uint32_t a, uint32_t b,
                           uint32_t na, uint32_t nb, uint32_t* was)
{
  unsigned char* r = libq_round_rec(tid, 0x35);
  if (!r) return -1;

  uint32_t* pair = (uint32_t*)(r + 4);
  was[0] = pair[0];
  was[1] = pair[1];

  int n = 0;
  for (int i = 0; i < 2; i++) {
    if (same_club(pair[i], a) && !same_club(a, na)) {
      pair[i] = na;
      n++;
    } else if (same_club(pair[i], b) && !same_club(b, nb)) {
      pair[i] = nb;
      n++;
    }
  }
  return n;
}

static void lib8_swap(int i)
{
  lpre_t* l = &g_lpre[i];
  int d = today();

  if (!l->feed8 || l->ties != 8) return;
  if (d <= l->days[1]) {

    memset(g_lib8_last, 0, sizeof g_lib8_last);
    return;
  }
  if (d >= 34) return;

  uint32_t win[LPRE_TIES];
  if (!libq_decided(l, win)) return;

  int already = 1;
  for (int k = 0; k < 4 && already; k++) {
    unsigned char* t =
        get_rec((uint16_t)(CONM_LIBQ_REG + 1024 * (k + 1)));

    already =
        t && rec_count(t) == 2 &&
        same_club(rec_clubs(t)[0], win[2 * k]) &&
        same_club(rec_clubs(t)[1], win[2 * k + 1]);
  }
  if (already) return;

  int done = 0, played = 0, changed = 0;
  uint32_t all[LPRE_TIES];
  uint32_t old8[LPRE_TIES];
  uint32_t prev8[LPRE_TIES];

  for (int k = 0; k < 4; k++) {
    uint16_t tid =
        (uint16_t)(CONM_LIBQ_REG + 1024 * (k + 1));

    unsigned char* t = get_rec(tid);
    if (!t || rec_count(t) != 2) {
      logf("fl26swiss: Libertadores phase 3 -- tie %u holds %u club(s), not 2; left alone",
           (unsigned)tid, t ? rec_count(t) : 0);
      continue;
    }

    uint32_t a = rec_clubs(t)[0];
    uint32_t b = rec_clubs(t)[1];
    uint32_t na = win[2 * k];
    uint32_t nb = win[2 * k + 1];

    int r = libq_match_swap(tid, a, b, g_lib8_last[k][0], g_lib8_last[k][1],
                            na, nb, &played);
    if (r < 0) {
      logf("fl26swiss: Libertadores phase 3 -- match table signature changed; F3 not swapped");
      return;
    }

    uint32_t was[2] = { 0, 0 };
    int rr = libq_round_swap(tid, a, b, na, nb, was);

    logf("fl26swiss: Libertadores phase 3 -- tie %u round record %s: %08x v %08x",
         (unsigned)tid, rr < 0 ? "not found" : "updated",
         was[0], was[1]);

    uint32_t pair[2] = { na, nb };
    u32vec v = { pair, pair + 2, pair + 2 };
    ((setclr_fn)(uintptr_t)g_tramp_setcl)(tid, &v, 1);

    t = get_rec(tid);
    if (t && rec_count(t) == 2 &&
        !(same_club(rec_clubs(t)[0], na) &&
          same_club(rec_clubs(t)[1], nb))) {
      rec_clubs(t)[0] = na;
      rec_clubs(t)[1] = nb;
    }

    all[2 * k] = na;
    all[2 * k + 1] = nb;
    old8[2 * k] = a;
    old8[2 * k + 1] = b;
    prev8[2 * k] = g_lib8_last[k][0];
    prev8[2 * k + 1] = g_lib8_last[k][1];
    g_lib8_last[k][0] = na;
    g_lib8_last[k][1] = nb;

    changed += r;
    done++;

    logf("fl26swiss: Libertadores phase 3 -- tie %u: %08x v %08x -> %08x v %08x",
         (unsigned)tid, a, b, na, nb);
  }

  if (done == 4) {
    u32vec v = { all, all + 8, all + 8 };
    ((setclr_fn)(uintptr_t)g_tramp_setcl)(CONM_LIBQ_REG, &v, 1);

    unsigned char* master = get_rec(CONM_LIBQ_REG);
    unsigned count = master ? rec_count(master) : 0;

    for (unsigned i2 = 0; i2 < count && i2 < 64; i2++) {
      uint32_t* c = &rec_clubs(master)[i2];
      int j = 0;
      while (j < 8 && !same_club(*c, all[j])) j++;
      if (j < 8) continue;
      for (j = 0; j < 8; j++)
        if (same_club(*c, old8[j]) || (prev8[j] && same_club(*c, prev8[j]))) break;
      if (j >= 8) continue;
      for (j = 0; j < 8; j++) {
        unsigned i3 = 0;
        while (i3 < count && i3 < 64 && !same_club(rec_clubs(master)[i3], all[j])) i3++;
        if (i3 >= count || i3 >= 64) {
          *c = all[j];
          break;
        }
      }
    }
  }

  run_flush();

  logf("fl26swiss: Libertadores phase 3 -- day %d: %d/4 ties given F2 winners, %d match record(s) changed%s",
       d, done, changed,
       played ? " -- WARNING: some F3 matches were already played" : "");
}

__declspec(dllexport) int fl26_swiss_lpre_flags(const uint16_t* v, int n)
{
  int got = 0;

  for (int i = 0; v && i < n; i++) {
    uint16_t reg = v[2 * i];
    uint16_t flags = v[2 * i + 1];

    for (int j = 0; j < g_nlpre; j++) {
      if (g_lpre[j].reg != reg) continue;

      g_lpre[j].alias = (flags & 1) != 0;
      g_lpre[j].feed8 = (flags & 2) != 0;
      g_lpre[j].poko = (flags & 4) != 0;

      if (g_lpre[j].poko && g_single_po_slots)
        for (int q = 0; q < MAX_LPRE; q++)
          if (g_single_po_slots[q] == 0xfffe || g_single_po_slots[q] == reg) {
            g_single_po_slots[q] = reg;
            break;
          }

      logf("fl26swiss: pre-round %u -- %s%s",
           (unsigned)reg,
           g_lpre[j].alias
             ? "a Libertadores qualifying phase"
             : g_lpre[j].poko
               ? "the Sudamericana play-off (runners-up v Libertadores thirds)"
               : "a pre-round",
           g_lpre[j].feed8
             ? ", its winners feed native reg 8 (phase 3)"
             : g_lpre[j].poko
               ? ", its winners feed the Sudamericana round of 16"
               : "");

      got++;
    }
  }

  po_fill();
  return got;
}

static int libq_alias_stage(uint16_t id)
{
  int tie = -1;
  int i = lpre_of(id, &tie);
  if (i < 0 || !g_lpre[i].alias) return 0;
  return g_lpre[i].feed8 ? 2 : 1;
}

#define POKO_PHFIN 0x1546c70
typedef char (*pokofin_fn)(uint64_t id);

static void poko_keep_winners(lpre_t* l)
{
  const ccup_t* c = lpre_cup(l);
  l->gwin_year = -1;
  if (!c || c->groups != 8) return;
  for (int j = 0; j < 8; j++) {
    const char* how = "";
    uint32_t w = cwc_club(ccup_rep(c, j), 1, &how);
    if (w >> 14) w = canon_club(w);
    if (!(w >> 14)) {
      logf("fl26swiss: cup %u -- group %c winner not readable at the play-off fill; not kept",
           (unsigned)c->reg, 'A' + j);
      return;
    }
    l->gwin[j] = w;
  }
  l->gwin_year = lpre_year();
  logf("fl26swiss: cup %u -- the 8 group winners kept for the round of 16 (A %08x ... H %08x)",
       (unsigned)c->reg, l->gwin[0], l->gwin[7]);
}

__declspec(dllexport) int fl26_swiss_lpre_reseed(const uint16_t* v, int n)
{
  int got = 0;
  for (int i = 0; v && i < n; i++)
    for (int j = 0; j < g_nlpre; j++)
      if (g_lpre[j].reg == v[i]) { g_lpre[j].reseed = 1; got++; }
  return got;
}
static void lpre_reseed(lpre_t* l, unsigned n)
{
  if (n != 2u * l->ties || l->ties != 2) return;
  int seed[2] = { -1, -1 }, win[2] = { -1, -1 };
  for (int k = 0; k < 2; k++)
    for (int j = 2 * k; j < 2 * k + 2; j++) { if (l->erank[j]) seed[k] = j; else win[k] = j; }
  if (seed[0] < 0 || seed[1] < 0 || win[0] < 0 || win[1] < 0) return;
  uint16_t lg = l->ereg[seed[0]];
  int pos[2] = { 99, 99 };
  for (int w = 0; w < 2; w++)
    for (int rank = 1; rank <= FINAL_MAX; rank++) {
      const char* how = "";
      uint32_t c = cwc_club(lg, rank, &how);
      if (!c) break;
      if (same_club(c, l->club[win[w]])) { pos[w] = rank; break; }
    }
  int best = l->erank[seed[0]] <= l->erank[seed[1]] ? 0 : 1;
  int lower = pos[0] >= pos[1] ? 0 : 1;
  if (best != lower) {
    uint32_t t = l->club[win[0]]; l->club[win[0]] = l->club[win[1]]; l->club[win[1]] = t;
  }
  logf("fl26swiss: pre-round %u reseeded: %08x (place %u) v %08x, %08x (place %u) v %08x", (unsigned)l->reg,
       l->club[seed[0]], (unsigned)l->erank[seed[0]], l->club[win[0]], l->club[seed[1]], (unsigned)l->erank[seed[1]],
       l->club[win[1]]);
}

static void lpre_commit(lpre_t* l, unsigned n, int d)
{
  for (int k = 0; k < lpre_rows(l); k++)
    ((freetab_fn)(uintptr_t)(g_base + FREETAB_RVA))(0, lpre_tie(l, k));
  canon_list(l->club, n, "pre-round reg", l->reg);
  u32vec va = { l->club, l->club + n, l->club + n };
  ((setclr_fn)(uintptr_t)g_tramp_setcl)(l->reg, &va, 1);
  for (int k = 0; k < l->ties; k++) {
    u32vec v = { l->club + 2 * k, l->club + 2 * k + 2, l->club + 2 * k + 2 };
    ((setclr_fn)(uintptr_t)g_tramp_setcl)(lpre_tie(l, k), &v, 1);
  }
  run_flush();
  l->nclub = n;
  if (l->poko) poko_keep_winners(l);
  start_stage(0, l->reg);
  uint16_t id = l->reg;
  struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv = { &id, &id + 1, &id + 1 };
  ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
  run_flush();
  int mm = ccup_matches(l->reg), mt = 0;
  for (int k = 0; k < l->ties; k++) { int x = ccup_matches(lpre_tie(l, k)); if (x > 0) mt += x; }
  if (mm <= 0 && mt <= 0) {
    uint16_t ties[LPRE_MAX];
    for (int k = 0; k < l->ties; k++) ties[k] = lpre_tie(l, k);
    struct { uint16_t* b; uint16_t* e; uint16_t* c; } tv = { ties, ties + l->ties, ties + l->ties };
    ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &tv);
    run_flush();
    mm = ccup_matches(l->reg); mt = 0;
    for (int k = 0; k < l->ties; k++) { int x = ccup_matches(lpre_tie(l, k)); if (x > 0) mt += x; }
  }
  unsigned char* t0 = get_rec(lpre_tie(l, 0));
  logf("fl26swiss: pre-round %u -- day %d: %u tie(s) filled (tie 0 holds %u), started and registered; "
       "%d match record(s) under it, %d under its ties", (unsigned)l->reg, d, (unsigned)l->ties,
       t0 ? rec_count(t0) : 0, mm, mt);
}
static void lpre_fill(int i)
{
  lpre_t* l = &g_lpre[i];
  int d = today();
  if (d < 1) return;
  if (l->reg == QA_CCC_PRE) return;
  if (l->managed) return;
  if (l->poko) {
    const ccup_t* c = lpre_cup(l);
    pokofin_fn fin = (pokofin_fn)(uintptr_t)(g_base + POKO_PHFIN);
    if (!c || !fin(c->reg) || !fin(R_LIBGROUP)) return;
  }
  int s = season_ord(d), f = season_ord(l->fill), last = season_ord(l->days[0]) - 1, year = lpre_year();
  if (last < f) last = f + 7;
  if (s < f || s > last) return;
  int was = l->filled_year == year;
  if (!lpre_world(l)) {
    if (!was) logf("fl26swiss: pre-round %u -- its rows are not all in this world; left alone", (unsigned)l->reg);
    l->filled_year = year;
    return;
  }
  int m = lpre_matches(l);
  if (m != 0) {
    if (m > 0 && !was) logf("fl26swiss: pre-round %u already has %d match record(s) this season; not filled again", (unsigned)l->reg, m);
    l->filled_year = year;
    return;
  }
  if (was) logf("fl26swiss: pre-round %u -- filled earlier this session but has no match now (a save loaded); filled again", (unsigned)l->reg);
  l->filled_year = year;
  l->nclub = 0;
  int lib_stage = l->alias;
  int suda_first = lpre_is_suda(l);
  if (lib_stage || suda_first) cont_build();
  unsigned n = 0;
  for (unsigned j = 0; j < 2u * l->ties; j++) {
    const char* how = ""; uint32_t club = 0;
    int ftk = -1;
    uint32_t fe = (l->erank[j] || lpre_of(l->ereg[j], &ftk) < 0) ? fe_club(l->reg, j) : 0;
    if (fe && !has_club(l->club, n, fe)) { club = fe; how = "opening list"; }
    else if (!l->erank[j]) {
      int tk = -1;
      if (lpre_of(l->ereg[j], &tk) >= 0) {

        club = lpre_winner(l->ereg[j], &how);
        if (club && has_club(l->club, n, club)) club = 0;
      } else {

        club = cal_cup_winner(l->ereg[j]);
        how = "cup winner";
        if (club) club = canon_club(club);
        if (club && (has_club(l->club, n, club) ||
                     ((lib_stage || suda_first) && (lib_reserved_except(club, i) || (!l->poko && lib9_has(club))))))
          club = 0;
        if (!club && l->ealt[j]) {
          for (int rank = l->efrom[j] ? l->efrom[j] : 1; rank <= FINAL_MAX; rank++) {
            club = cwc_club(l->ealt[j], rank, &how);
            if (!club) break;
            if (club >> 14) club = canon_club(club);
            if (!(club >> 14) || has_club(l->club, n, club)) { club = 0; continue; }
            if ((lib_stage || suda_first) && (lib_reserved_except(club, i) || (!l->poko && lib9_has(club)))) { club = 0; continue; }
            logf("fl26swiss: pre-round %u -- cup winner from reg %u unavailable; same-source fallback %u position %d -> %08x",
                 (unsigned)l->reg, (unsigned)l->ereg[j], (unsigned)l->ealt[j], rank, club);
            break;
          }
        }
      }
    } else {
      for (int rank = l->erank[j]; rank >= 1 && rank <= FINAL_MAX; rank++) {
        club = cwc_club(l->ereg[j], rank, &how);
        if (!club) break;
        if (club >> 14) club = canon_club(club);
        if (!(club >> 14) || has_club(l->club, n, club)) { club = 0; continue; }
        if ((lib_stage || suda_first) && (lib_reserved_except(club, i) || (!l->poko && lib9_has(club)))) {
          logf("fl26swiss: pre-round %u -- source %u position %d -> %08x skipped; already reserved for Libertadores",
               (unsigned)l->reg, (unsigned)l->ereg[j], rank, club);
          club = 0;
          continue;
        }
        if (rank != l->erank[j])
          logf("fl26swiss: pre-round %u -- source %u requested position %u cascades to position %d (%08x)",
               (unsigned)l->reg, (unsigned)l->ereg[j], (unsigned)l->erank[j], rank, club);
        break;
      }
    }
    if (!club) {
      logf("fl26swiss: pre-round %u -- reg %u position %u has no club to send; not filled", (unsigned)l->reg,
           (unsigned)l->ereg[j], (unsigned)l->erank[j]);
      return;
    }
    l->club[n++] = club;
    logf("fl26swiss:   pre-round %u entry %2u: reg %u position %u -> %08x (%s)", (unsigned)l->reg, n,
         (unsigned)l->ereg[j], (unsigned)l->erank[j], club, how);
  }
  if (l->reseed) lpre_reseed(l, n);
  lpre_commit(l, n, d);
}

#define STC_EURO 254
#define STC_MAXCL 128
#define STC_AREA_MAX 512
typedef struct {
  uint16_t top, low[6], pre, r1[2], r2[2], ko, size; int nlow, on;
  int year_pre, year_r1, year_r2, year_ko;
  uint32_t euro[24]; unsigned neuro;
  uint16_t later[5]; int year_later[5];

  uint32_t champ; int year_champ;
  int year_euro;
} stcup_t;
static stcup_t g_stc;
static uint32_t g_area_team[STC_AREA_MAX]; static uint8_t g_area_val[STC_AREA_MAX]; static unsigned g_narea;

static int stc_lpre(uint16_t reg) { int t; int i = lpre_of(reg, &t); return (i >= 0 && t < 0) ? i : -1; }

__declspec(dllexport) int fl26_swiss_stcup(const uint16_t* v, int n)
{

  memset(&g_stc, 0, sizeof g_stc);
  g_stc.year_pre = g_stc.year_r1 = g_stc.year_r2 = g_stc.year_ko = g_stc.year_champ = g_stc.year_euro = -1;
  for (int i = 0; i < 5; i++) g_stc.year_later[i] = -1;
  if (!v || n < 9) return 0;
  int p = 0;
  g_stc.top = v[p++]; g_stc.nlow = v[p++];
  if (g_stc.nlow < 1 || g_stc.nlow > 6 || (n != 2 + g_stc.nlow + 7 && n != 2 + g_stc.nlow + 12)) {
    logf("fl26swiss: stcup -- bad line (%d values)", n); return 0;
  }
  for (int i = 0; i < g_stc.nlow; i++) g_stc.low[i] = v[p++];
  g_stc.pre = v[p++]; g_stc.r1[0] = v[p++]; g_stc.r1[1] = v[p++]; g_stc.r2[0] = v[p++]; g_stc.r2[1] = v[p++];
  g_stc.ko = v[p++]; g_stc.size = v[p++];
  if (n == 2 + g_stc.nlow + 12) for (int i = 0; i < 5; i++) g_stc.later[i] = v[p++];
  uint16_t m[10] = { g_stc.pre, g_stc.r1[0], g_stc.r1[1], g_stc.r2[0], g_stc.r2[1],
                     g_stc.later[0], g_stc.later[1], g_stc.later[2], g_stc.later[3], g_stc.later[4] };
  for (int i = 0; i < 10; i++) {
    if (i >= 5 && !m[i]) continue;
    int li = stc_lpre(m[i]);
    if (li < 0 || (!g_lpre[li].single && i != 8)) {
      logf("fl26swiss: stcup -- pre-round %u is not a one-match lpre of the world; cup off", (unsigned)m[i]);
      return 0;
    }
    g_lpre[li].managed = 1;
  }
  g_stc.on = 1;
  logf("fl26swiss: stcup -- staged league cup: top %u, %d division(s) below, preliminary %u, round 1 %u/%u, "
       "round 2 %u/%u, knockout %u of %u", (unsigned)g_stc.top, g_stc.nlow, (unsigned)g_stc.pre,
       (unsigned)g_stc.r1[0], (unsigned)g_stc.r1[1], (unsigned)g_stc.r2[0], (unsigned)g_stc.r2[1],
       (unsigned)g_stc.ko, (unsigned)g_stc.size);
  return 1;
}
__declspec(dllexport) int fl26_swiss_stcup_area(const uint32_t* v, int n)
{
  g_narea = 0;
  for (int i = 0; v && i + 1 < n && g_narea < STC_AREA_MAX; i += 2) {
    g_area_team[g_narea] = v[i]; g_area_val[g_narea] = (uint8_t)v[i + 1]; g_narea++;
  }
  logf("fl26swiss: stcup -- %u club area(s) (north/south)", g_narea);
  return (int)g_narea;
}
static int stc_area(uint32_t c)
{
  uint32_t t = c >> 14;
  for (unsigned i = 0; i < g_narea; i++) if (g_area_team[i] == t) return g_area_val[i];
  return 0;
}

static unsigned stc_league(uint16_t reg, uint32_t* out, unsigned cap)
{

  uint32_t mem[FINAL_MAX]; unsigned nm = 0;
  unsigned char* rec = get_rec(reg);
  if (rec) { uint32_t* rc = rec_clubs(rec); unsigned k = rec_count(rec);
             for (unsigned i = 0; i < k && nm < FINAL_MAX; i++) if (rc[i] >> 14) mem[nm++] = canon_club(rc[i]); }
  unsigned n = 0;
  for (int rank = 1; rank <= FINAL_MAX && n < cap; rank++) {
    const char* how = "";
    uint32_t c = cwc_club(reg, rank, &how);
    if (!c) break;
    if (!(c >> 14)) continue;
    c = canon_club(c);
    if (nm && !has_club(mem, nm, c)) continue;
    if (!has_club(out, n, c)) out[n++] = c;
  }
  for (unsigned i = 0; i < nm && n < cap; i++) if (!has_club(out, n, mem[i])) out[n++] = mem[i];
  return n;
}

static int stc_in_europe(uint32_t c)
{
  for (int k = 0; k < 3; k++) if (has_club(g_acc[k], g_nacc[k], c)) return 1;
  for (int q = 0; q < NQR; q++) if (has_club(g_q[q], g_nq[q], c)) return 1;
  return 0;
}
static void stc_shuffle(uint32_t* a, unsigned n)
{
  for (unsigned i = n; i > 1; i--) { unsigned j = q_rand(i); uint32_t t = a[i - 1]; a[i - 1] = a[j]; a[j] = t; }
}

static void stc_sides(const uint32_t* cl, unsigned n, uint32_t* north, unsigned* nn, uint32_t* south, unsigned* ns,
                      unsigned capn, unsigned caps)
{
  uint32_t loose[STC_MAXCL]; unsigned nl = 0;
  *nn = *ns = 0;
  for (unsigned i = 0; i < n; i++) {
    int a = stc_area(cl[i]);
    if (a == 1) north[(*nn)++] = cl[i]; else if (a == 2) south[(*ns)++] = cl[i]; else loose[nl++] = cl[i];
  }
  for (unsigned i = 0; i < nl; i++) { if (*nn <= *ns) north[(*nn)++] = loose[i]; else south[(*ns)++] = loose[i]; }
  if (nl) logf("fl26swiss: stcup -- %u club(s) with no area went to the smaller side", nl);
  stc_shuffle(north, *nn); stc_shuffle(south, *ns);
  if (*nn % 2) {
    south[(*ns)++] = north[--(*nn)];
    logf("fl26swiss: stcup -- odd sides: %08x plays in the south", south[*ns - 1]);
  }
  while (*nn > 2 * capn && *ns + 2 <= 2 * caps) { south[(*ns)++] = north[--(*nn)]; south[(*ns)++] = north[--(*nn)]; }
  while (*ns > 2 * caps && *nn + 2 <= 2 * capn) { north[(*nn)++] = south[--(*ns)]; north[(*nn)++] = south[--(*ns)]; }
}

static int stc_winners(int li, uint32_t* out, unsigned* n)
{
  if (li < 0) return 0;
  lpre_t* l = &g_lpre[li];
  if (lpre_matches(l) <= 0) return 0;
  int t = 0;
  while (t < l->rows) { unsigned char* r = get_rec(lpre_tie(l, t)); if (!r || rec_count(r) != 2) break; t++; }
  l->ties = (uint16_t)t;
  for (int k = 0; k < t; k++) {
    const char* how = "";
    uint32_t w = lpre_winner(lpre_tie(l, k), &how);
    if (!w || strcmp(how, "pre-round winner")) return 0;
    out[(*n)++] = w;
  }
  return 1;
}
static unsigned stc_played(int li, uint32_t* out, unsigned n)
{
  if (li < 0) return n;
  lpre_t* l = &g_lpre[li];
  if (lpre_matches(l) <= 0) return n;
  for (int k = 0; k < l->rows; k++) {
    unsigned char* r = get_rec(lpre_tie(l, k));
    if (!r || rec_count(r) != 2) break;
    for (int j = 0; j < 2; j++) { uint32_t c = canon_club(rec_clubs(r)[j]); if (!has_club(out, n, c)) out[n++] = c; }
  }
  return n;
}
static void stc_commit(uint16_t reg, const uint32_t* cl, unsigned n, const char* what)
{
  int li = stc_lpre(reg);
  if (li < 0 || !n) return;
  lpre_t* l = &g_lpre[li];
  if (n > 2u * l->rows) { logf("fl26swiss: stcup -- %s: %u clubs for %u rows; not filled", what, n, (unsigned)l->rows); return; }
  if (!lpre_world(l)) { logf("fl26swiss: stcup -- %s: rows of %u missing; not filled", what, (unsigned)reg); return; }
  memcpy(l->club, cl, n * sizeof *cl);
  l->ties = (uint16_t)(n / 2); l->filled_year = lpre_year();
  for (unsigned i = 0; i < n; i += 2)
    logf("fl26swiss:   stcup %s tie %2u: %08x v %08x", what, i / 2 + 1, cl[i], cl[i + 1]);
  lpre_commit(l, n, today());
}

static int stc_window(uint16_t reg)
{
  int li = stc_lpre(reg); if (li < 0) return 0;
  const lpre_t* l = &g_lpre[li];
  int s = season_ord(today()), f = season_ord(l->fill), last = season_ord(l->days[0]) - 1;
  return s >= f && s <= last;
}
static int stc_filled(uint16_t reg) { int li = stc_lpre(reg); return li >= 0 && lpre_matches(&g_lpre[li]) > 0; }

static void stc_europe(void)
{
  if (g_stc.year_euro == lpre_year() && g_stc.neuro) return;
  g_stc.year_euro = lpre_year();
  uint32_t top[FINAL_MAX]; unsigned nt = stc_league(g_stc.top, top, FINAL_MAX);
  int first = 0;
  for (int k = 0; k < 3; k++) for (unsigned i = 0; i < g_nacc[k]; i++)
    if (!g_how[k][i].reg && has_club(top, nt, g_acc[k][i])) first = 1;
  g_stc.neuro = 0;
  for (int k = 0; k < 3; k++) {
    int room = nat_places(k, g_stc.top), took = 0;
    for (int part = 0; part < 4; part++) {
      int qi = part ? k + NQ * (part - 1) : -1;
      if (qi >= NQR) continue;
      unsigned n = qi < 0 ? g_nacc[k] : g_nq[qi];
      for (unsigned i = 0; i < n && g_stc.neuro < 24; i++) {
        uint32_t c = qi < 0 ? g_acc[k][i] : g_q[qi][i];
        const how_t* h = qi < 0 ? &g_how[k][i] : &g_qhow[qi][i];
        if (!has_club(top, nt, c) || has_club(g_stc.euro, g_stc.neuro, c)) continue;
        int ok = first ? !h->reg : (h->reg && took < room);
        if (!first && h->reg) took++;
        logf("fl26swiss:   stcup europe? comp %d %s %u: %08x (reg %u place %u)%s", k, qi < 0 ? "phase" : "round", i,
             c, (unsigned)h->reg, (unsigned)h->rank, ok ? " -- counted" : "");
        if (ok) g_stc.euro[g_stc.neuro++] = canon_club(c);
      }
    }
  }
}

static unsigned stc_lower(uint32_t* out)
{
  unsigned n = 0;
  for (int i = 0; i < g_stc.nlow; i++) {
    uint32_t t[FINAL_MAX]; unsigned m = stc_league(g_stc.low[i], t, FINAL_MAX);
    for (unsigned j = 0; j < m && n < STC_MAXCL; j++) out[n++] = t[j];
  }
  return n;
}

static int stc_diff(unsigned nlow, unsigned ntop)
{
  int w1 = 2 * (int)g_stc.size - (int)ntop - (int)g_stc.neuro;
  return (int)nlow - 2 * w1;
}

static void stcup_tick(void)
{
  if (!g_stc.on || today() < 1) return;
  int year = lpre_year();
  uint32_t low[STC_MAXCL]; unsigned nlow = 0;
  uint32_t top[FINAL_MAX]; unsigned ntop = 0;

  if (g_stc.year_pre != year && stc_window(g_stc.pre) && !stc_filled(g_stc.pre)) {
    g_stc.year_pre = year;
    if (!g_access_ready) logf("fl26swiss: stcup -- the access lists are not built yet; the clubs in Europe may be short");
    stc_europe();
    nlow = stc_lower(low); ntop = stc_league(g_stc.top, top, FINAL_MAX);
    int diff = stc_diff(nlow, ntop);
    logf("fl26swiss: stcup -- day %d: %u top-division club(s) in Europe, %u in the divisions below, %u in the top one: "
         "%s %d", today(), g_stc.neuro, nlow, ntop,
         diff > 0 ? "preliminary round of" : diff < 0 ? "round-1 byes:" : "no preliminary round,", diff > 0 ? 2 * diff : -diff);
    for (unsigned i = 0; i < g_stc.neuro; i++) logf("fl26swiss:   stcup in Europe: %08x", g_stc.euro[i]);
    if (diff > 0 && (unsigned)(2 * diff) <= nlow) {
      uint32_t pre[STC_MAXCL]; unsigned np = 0;
      for (int i = 0; i < 2 * diff; i++) pre[np++] = low[nlow - 2 * diff + i];
      stc_shuffle(pre, np);
      stc_commit(g_stc.pre, pre, np, "preliminary");
    }
  }

  if (g_stc.year_r1 != year && stc_window(g_stc.r1[0]) && !stc_filled(g_stc.r1[0]) && !stc_filled(g_stc.r1[1])) {
    int lp = stc_lpre(g_stc.pre);
    uint32_t pw[STC_MAXCL]; unsigned npw = 0;
    int pre_on = stc_filled(g_stc.pre);
    if (pre_on && !stc_winners(lp, pw, &npw)) return;
    g_stc.year_r1 = year;
    stc_europe();
    nlow = stc_lower(low); ntop = stc_league(g_stc.top, top, FINAL_MAX);
    uint32_t prec[STC_MAXCL]; unsigned nprec = pre_on ? stc_played(lp, prec, 0) : 0;
    int diff = stc_diff(nlow, ntop);
    unsigned byes = diff < 0 ? (unsigned)-diff : 0;
    uint32_t r1[STC_MAXCL]; unsigned n1 = 0;
    for (unsigned i = byes; i < nlow; i++) if (!has_club(prec, nprec, low[i])) r1[n1++] = low[i];
    for (unsigned i = 0; i < npw; i++) r1[n1++] = pw[i];
    if (n1 % 2) { logf("fl26swiss: stcup -- round 1 has %u clubs (odd); not filled", n1); return; }
    int a1 = stc_lpre(g_stc.r1[0]), b1 = stc_lpre(g_stc.r1[1]);
    uint32_t nn[STC_MAXCL], ss[STC_MAXCL]; unsigned a, b;
    stc_sides(r1, n1, nn, &a, ss, &b, g_lpre[a1].rows, g_lpre[b1].rows);
    logf("fl26swiss: stcup -- day %d: round 1, %u clubs (%u bye(s) to round 2, %u from the preliminary round): "
         "%u north, %u south", today(), n1, byes, npw, a, b);
    stc_commit(g_stc.r1[0], nn, a, "round 1 north");
    stc_commit(g_stc.r1[1], ss, b, "round 1 south");
  }

  if (g_stc.year_r2 != year && stc_window(g_stc.r2[0]) && !stc_filled(g_stc.r2[0]) && !stc_filled(g_stc.r2[1])) {
    uint32_t w[STC_MAXCL]; unsigned nw = 0;
    int a1 = stc_lpre(g_stc.r1[0]), b1 = stc_lpre(g_stc.r1[1]), lp = stc_lpre(g_stc.pre);
    if (!stc_winners(a1, w, &nw) || !stc_winners(b1, w, &nw)) return;
    g_stc.year_r2 = year;
    stc_europe();
    nlow = stc_lower(low); ntop = stc_league(g_stc.top, top, FINAL_MAX);
    uint32_t seen[STC_MAXCL]; unsigned ns = 0;
    ns = stc_played(a1, seen, ns); ns = stc_played(b1, seen, ns); ns = stc_played(lp, seen, ns);
    uint32_t r2[STC_MAXCL]; unsigned n2 = 0, byes = 0, rest = 0;
    for (unsigned i = 0; i < nw; i++) r2[n2++] = w[i];
    for (unsigned i = 0; i < nlow; i++) if (!has_club(seen, ns, low[i])) { r2[n2++] = low[i]; byes++; }
    for (unsigned i = 0; i < ntop; i++) if (!has_club(g_stc.euro, g_stc.neuro, top[i])) { r2[n2++] = top[i]; rest++; }
    if (n2 % 2) { logf("fl26swiss: stcup -- round 2 has %u clubs (odd); not filled", n2); return; }
    int a2 = stc_lpre(g_stc.r2[0]), b2 = stc_lpre(g_stc.r2[1]);
    uint32_t nn[STC_MAXCL], ss[STC_MAXCL]; unsigned a, b;
    stc_sides(r2, n2, nn, &a, ss, &b, g_lpre[a2].rows, g_lpre[b2].rows);
    logf("fl26swiss: stcup -- day %d: round 2, %u clubs (%u round-1 winners, %u byes, %u of the top division): "
         "%u north, %u south", today(), n2, nw, byes, rest, a, b);
    stc_commit(g_stc.r2[0], nn, a, "round 2 north");
    stc_commit(g_stc.r2[1], ss, b, "round 2 south");
  }

  if (g_stc.later[0]) {
    static const char* NAME[5] = { "round 3", "round 4", "quarter-finals", "semi-finals", "final" };
    for (int r = 0; r < 5; r++) {
      uint16_t reg = g_stc.later[r];
      if (g_stc.year_later[r] == year || !stc_window(reg) || stc_filled(reg)) continue;
      uint32_t w[STC_MAXCL]; unsigned nw = 0;
      if (r == 0) {
        if (!stc_winners(stc_lpre(g_stc.r2[0]), w, &nw) || !stc_winners(stc_lpre(g_stc.r2[1]), w, &nw)) continue;
        stc_europe();
        for (unsigned i = 0; i < g_stc.neuro; i++) if (!has_club(w, nw, g_stc.euro[i])) w[nw++] = g_stc.euro[i];
      } else if (!stc_winners(stc_lpre(g_stc.later[r - 1]), w, &nw)) continue;
      g_stc.year_later[r] = year;
      if (nw % 2) { logf("fl26swiss: stcup -- %s has %u clubs (odd); not filled", NAME[r], nw); continue; }
      stc_shuffle(w, nw);
      logf("fl26swiss: stcup -- day %d: %s, %u clubs%s", today(), NAME[r], nw,
           r == 0 ? " (the round-2 winners and the clubs in Europe)" : "");
      stc_commit(reg, w, nw, NAME[r]);
    }
    if (g_stc.later[4] && g_stc.year_champ != year) {
      uint32_t w[2]; unsigned nw = 0;
      if (stc_winners(stc_lpre(g_stc.later[4]), w, &nw) && nw == 1) {
        g_stc.champ = w[0]; g_stc.year_champ = year;
        logf("fl26swiss: stcup -- day %d: the cup's winner is %08x", today(), w[0]);
      }
    }
    return;
  }

  if (stc_filled(g_stc.r2[0])) {
    int k = -1;
    for (int j = 0; j < g_nccup; j++) if (g_ccup[j].ko == g_stc.ko) k = j;
    if (k < 0) return;
    ccup_t* c = &g_ccup[k];
    int a2 = stc_lpre(g_stc.r2[0]), b2 = stc_lpre(g_stc.r2[1]);
    uint32_t w[STC_MAXCL]; unsigned nw = 0;
    if (!stc_winners(a2, w, &nw) || !stc_winners(b2, w, &nw)) return;
    if (!g_stc.neuro) stc_europe();
    unsigned n = 0;
    for (int s = 0; s < 2; s++) {
      const lpre_t* l = &g_lpre[s ? b2 : a2];
      for (int t = 0; t < l->ties && n < CCUP_MAX_ENTRY; t++) { c->ereg[n] = lpre_tie(l, t); c->erank[n] = 0; c->ealt[n] = 0; n++; }
    }
    for (unsigned i = 0; i < g_stc.neuro && n < CCUP_MAX_ENTRY; i++) { c->ereg[n] = (uint16_t)i; c->erank[n] = STC_EURO; c->ealt[n] = 0; n++; }
    if (g_stc.year_ko != year) {
      g_stc.year_ko = year;
      logf("fl26swiss: stcup -- knockout %u: %u place(s), %u round-2 winner(s) and %u club(s) in Europe%s",
           (unsigned)g_stc.ko, n, nw, g_stc.neuro, n == c->n ? "" : " -- NOT the cup's size");
    }
  }
}
static uint32_t stc_euro_club(uint16_t i) { return i < g_stc.neuro ? g_stc.euro[i] : 0; }

static void poko_ko(int i, void* started)
{
  lpre_t* l = &g_lpre[i];
  int d = today(), year = lpre_year();
  if (!l->poko || d < l->days[1] || d >= 182) return;
  const ccup_t* c = lpre_cup(l);
  int k = c ? (int)(c - g_ccup) : -1;
  unsigned char* ko = c ? get_rec(c->ko) : 0;
  if (!c || !ko || c->groups != 8 || l->ties != 8) return;
  if (rec_count(ko)) { l->ko_year = year; return; }

  uint32_t win[LPRE_MAX];
  if (!lpre_decided(l, win)) return;

  static uint32_t buf[16];
  for (int j = 0; j < 8; j++) {

    uint32_t w = l->gwin_year == year ? l->gwin[j] : 0;
    if (!(w >> 14)) {
      unsigned char* tab = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(ccup_rep(c, j));
      uint32_t rows = tab ? *(uint32_t*)(tab + 0x3c0) : 0;
      if (rows >= 2 && rows <= 8) w = *(uint32_t*)tab;
      else {
        static final_t ft;
        uint16_t rep = ccup_rep(c, j);
        int played = 0, n = count_table(&rep, 1, &ft, &played);
        if (n >= 4 && played >= n) {
          w = ft.club[0];
          logf("fl26swiss: cup %u -- group %c table empty; winner %08x counted from %d played match(es)",
               (unsigned)c->reg, 'A' + j, w, played);
        } else {
          logf("fl26swiss: cup %u -- group %c has a table of %u rows and %d played match(es); round of 16 not filled",
               (unsigned)c->reg, 'A' + j, (unsigned)rows, played);
          return;
        }
      }
    }
    buf[2 * j] = w;
    buf[2 * j + 1] = win[(j + 4) % 8];
  }

  l->ko_year = year;
  u32vec v = { buf, buf + 16, buf + 16 };
  ((setcl_fn)(uintptr_t)(g_base + SETCL_RVA))(c->ko, &v, 1);
  run_flush();
  if (rec_count(ko) != 16) {
    logf("fl26swiss: cup %u -- round-of-16 reg %u took %u of 16 clubs; not started",
         (unsigned)c->reg, (unsigned)c->ko, rec_count(ko));
    return;
  }

  start_stage(started, c->ko);
  if (!started) {
    uint16_t id = c->ko;
    struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv = { &id, &id + 1, &id + 1 };
    ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
    run_flush();
  }
  if (k >= 0) g_ccup_done[k] = 0;
  logf("fl26swiss: cup %u -- day %d: round of 16 from 8 group winners + 8 play-off winners "
       "(A1 %08x v %08x ...), %d match record(s)",
       (unsigned)c->reg, d, buf[0], buf[1], ccup_matches(c->ko));
}

static void kcup_tick(void);
static void brasil_tick(void);
static void lpre_fill_days(void)
{
  stcup_tick();
  kcup_tick();
  brasil_tick();
  for (int i = 0; i < g_nlpre; i++) {
    lpre_fill(i);
    lib8_swap(i);
    poko_ko(i, 0);
  }
}

#define QUAL_LOSER 255
static uint32_t qual_loser(uint16_t q, const uint32_t* taken, unsigned nt, const char** how)
{
  unsigned char* g = get_rec(R_LIBGROUP);
  if (!g || !rec_count(g)) { *how = "Libertadores groups not filled yet"; return 0; }
  for (int t = 0; t <= 8; t++) {
    unsigned char* r = get_rec((uint16_t)(t ? q + 1024 * t : q));
    unsigned m = r ? rec_count(r) : 0;
    for (unsigned i = 0; i < m && i < 64; i++) {
      uint32_t c = canon_club(rec_clubs(r)[i]);
      if (!(c >> 14) || has_club(rec_clubs(g), rec_count(g), c) || has_club(taken, nt, c)) continue;
      *how = "eliminated in the Libertadores qualifying";
      return c;
    }
  }
  *how = "no Libertadores qualifying loser left";
  return 0;
}

static int from_qual(const ccup_t* c, unsigned cn, uint32_t club)
{
  unsigned char* g = get_rec(R_LIBGROUP);
  club = canon_club(club);
  if (g && has_club(rec_clubs(g), rec_count(g), club)) return 0;
  for (unsigned j = 0; j < cn; j++) {
    if (c->erank[j] != QUAL_LOSER) continue;
    for (int t = 0; t <= 8; t++) {
      unsigned char* r = get_rec((uint16_t)(t ? c->ereg[j] + 1024 * t : c->ereg[j]));
      unsigned m = r ? rec_count(r) : 0;
      for (unsigned i = 0; i < m && i < 64; i++)
        if (canon_club(rec_clubs(r)[i]) == club) return 1;
    }
  }
  return 0;
}

static int cont_league(uint16_t reg)
{
  for (size_t i = 0; i < g_naccess; i++)
    if (g_access[i].comp >= LIB && g_access[i].comp <= AFCL && (g_access[i].reg == reg || g_access[i].alt == reg)) return 1;
  return 0;
}
static uint32_t ccup_club(const ccup_t* c, uint16_t reg, int rank, const char** how)
{
  if (c->national || !cont_league(reg)) return cwc_club(reg, rank, how);
  int ft = 0;
  uint32_t x = access_club_kept(reg, rank, &ft, CONT_KEEP);
  *how = ft ? "kept table" : seed_of(reg) ? "squad strength" : "list order";
  for (int k = 0; x && k < 3; k++) if (has_club(g_cont[k], g_ncont[k], x)) *how = "in the Libertadores / AFC list";
  return x;
}
static int ccup_cont(const char* how) { return !strcmp(how, "in the Libertadores / AFC list"); }

#define CS_KEYOF_RVA    0x15451a0
#define CS_TABBASE_IMM  0x158df94
#define CS_SUBRESET_RVA 0x158f870
#define CS_SUBFILL_RVA  0x158f9b0
typedef void (*cs_keyof_fn)(uint32_t* out, uint64_t id);
typedef void (*cs_subreset_fn)(unsigned char* sub);
typedef void (*cs_subfill_fn)(unsigned char* entry, uint64_t year, uint64_t flag);

#define CS_TABN 600
typedef void (*cs_tabclr_fn)(unsigned char* t);
static const uint32_t CS_TABCLR_RVA[5] = { 0x14ff000, 0x14ff070, 0x14ff010, 0x14fefa0, 0x14ff090 };
static int table_pool_reap(const char* when)
{
  static uint8_t held[CS_TABN];
  int year = season_year();
  uint32_t tabbase = *(const uint32_t*)(uintptr_t)(g_base + CS_TABBASE_IMM);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* std = o ? *(unsigned char**)(o + 0x78) : 0;
  if (!std || year < 1990 || tabbase < 0x4650 || tabbase > 0x10000 || tabbase % 0xb4) return -1;

  int ntab = (int)pool_tables(tabbase);
  memset(held, 0, sizeof held);
  for (uint32_t h = 0; h < tabbase / 0xb4; h++)
    for (int k = 0; k < 2; k++) {
      const unsigned char* sl = std + (size_t)h * 0xb4 + 4 + k * 0x58;
      for (int i = 0; i < 20; i++) {
        int32_t ix = *(const int32_t*)(sl + 8 + 4 * i);
        if (ix == -1) break;
        if (ix >= 0 && ix < ntab) held[ix] = 1;
      }
    }
  int nfree = 0, freed = 0, lo = 0xffff, hi = 0;
  for (int i = 0; i < ntab; i++) {
    unsigned char* t = std + tabbase + (size_t)i * 0x187c;
    uint16_t id = *(uint16_t*)t, yr = *(uint16_t*)(t + 2);
    if (id == 0xffff && yr == 0xffff) { nfree++; continue; }
    if (held[i] || yr < 1990 || yr >= year) continue;
    *(uint32_t*)t = 0xffffffff;
    for (int f = 0; f < 5; f++) ((cs_tabclr_fn)(uintptr_t)(g_base + CS_TABCLR_RVA[f]))(t);
    *(uint64_t*)(t + 0x1874) = 0xffffffffffffffffull;
    freed++; nfree++;
    if (yr < lo) lo = yr;
    if (yr > hi) hi = yr;
  }
  if (freed)
    logf("fl26swiss: table pool (%s) -- %d table(s) of seasons %d..%d held by no season freed; %d of %d free",
         when, freed, lo, hi, nfree, ntab);
  return nfree;
}

#define POOL_LOW 120
#define SECOND_HALF 181
#define SLOTFREE_RVA 0x158f870
typedef void (*slotfree_fn)(unsigned char* slot);
static void table_pool_old_slots(const char* when)
{
  static const unsigned char SIG[8] = { 0, 0, 0, 0, 0, 0, 0, 0 };
  unsigned char* f = (unsigned char*)(uintptr_t)(g_base + SLOTFREE_RVA);
  uint32_t tabbase = *(const uint32_t*)(uintptr_t)(g_base + CS_TABBASE_IMM);

  if (memcmp(f, SIG, sizeof SIG) || *(const uint32_t*)(f + 0x73) != tabbase) return;
  if (tabbase < 0x4650 || tabbase > 0x10000 || tabbase % 0xb4) return;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* std = o ? *(unsigned char**)(o + 0x78) : 0;
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!std || !blk) return;
  int t = *(uint16_t*)(blk + TODAY_OFF), y = *(uint16_t*)(blk + TODAY_OFF + 8);
  if (y < 1990 || y > 2200 || t >= 365) return;

  int last = t >= SECOND_HALF ? y - 1 : y - 2;
  int ntab = (int)pool_tables(tabbase), nfree = 0;
  for (int i = 0; i < ntab; i++)
    if (*(uint32_t*)(std + tabbase + (size_t)i * 0x187c) == 0xffffffffu) nfree++;

  int early = (t >= SECOND_HALF && t < BUILD_DAY) || t < 20;
  enum { SHORT_MAX = 64 };
  unsigned char* shorts[SHORT_MAX]; int nshort = 0, want = 0;

  int slots = 0, freed = 0, lo = 0xffff, hi = 0;
  for (int pass = 0; pass < 2; pass++) {
    if (pass == 1) {

      if (!nshort && nfree >= POOL_LOW && nfree >= freed) return;
      freed = 0;
    }
    for (uint32_t h = 0; h < tabbase / 0xb4; h++)
      for (int k = 0; k < 2; k++) {
        unsigned char* sl = std + (size_t)h * 0xb4 + 4 + k * 0x58;
        unsigned char* other = std + (size_t)h * 0xb4 + 4 + (1 - k) * 0x58;
        int w = *(uint16_t*)(sl + 4), w2 = *(uint16_t*)(other + 4);
        if (*(uint32_t*)sl == 0xffffffffu || w == 0xffff || w < 1990 || w > last) continue;
        if (*(uint32_t*)other == 0xffffffffu || w2 == 0xffff || w2 <= w) continue;
        int n = 0, n2 = 0;
        for (int i = 0; i < 20 && *(int32_t*)(sl + 8 + 4 * i) != -1; i++)
          if (*(int32_t*)(sl + 8 + 4 * i) >= 0 && *(int32_t*)(sl + 8 + 4 * i) < ntab) n++;
        for (int i = 0; i < 20 && *(int32_t*)(other + 8 + 4 * i) != -1; i++)
          if (*(int32_t*)(other + 8 + 4 * i) >= 0 && *(int32_t*)(other + 8 + 4 * i) < ntab) n2++;
        freed += n;
        if (pass == 0) {
          if (early && w2 >= y && n2 < n && nshort < SHORT_MAX) {
            shorts[nshort++] = std + (size_t)h * 0xb4;
            want += n - n2;
          }
          continue;
        }
        ((slotfree_fn)(uintptr_t)(g_base + SLOTFREE_RVA))(sl);
        slots++;
        if (w < lo) lo = w;
        if (w > hi) hi = w;
      }
  }
  if (slots)
    logf("fl26swiss: table pool (%s, %d) -- %d of %d free: %d slot(s) of seasons %d..%d freed, %d table(s); %d free now",
         when, y, nfree, ntab, slots, lo, hi, freed, nfree + freed);
  if (!nshort) return;
  int rebuilt = 0, before = 0, after = 0;
  for (int s = 0; s < nshort; s++) {
    unsigned char* e = shorts[s];
    for (int k = 0; k < 2; k++) {
      unsigned char* sl = e + 4 + k * 0x58;
      uint32_t key = *(uint32_t*)sl;
      int w = *(uint16_t*)(sl + 4), had = 0, now = 0;
      if (key == 0xffffffffu || w == 0xffff || w < y) continue;
      for (int i = 0; i < 20 && *(int32_t*)(sl + 8 + 4 * i) != -1; i++) had++;
      ((slotfree_fn)(uintptr_t)(g_base + SLOTFREE_RVA))(sl);
      ((cs_subfill_fn)(uintptr_t)(g_base + CS_SUBFILL_RVA))(e, (uint64_t)w, 0);
      for (int k2 = 0; k2 < 2; k2++) {
        unsigned char* s2 = e + 4 + k2 * 0x58;
        if (*(uint32_t*)s2 == 0xffffffffu || *(uint16_t*)(s2 + 4) != w) continue;
        for (int i = 0; i < 20 && *(int32_t*)(s2 + 8 + 4 * i) != -1; i++) now++;
      }
      logf("fl26swiss: table pool -- competition %08x: season %d built short at the rollover (%d table(s)), built again: %d",
           key, w, had, now);
      rebuilt++; before += had; after += now;
      break;
    }
  }
  logf("fl26swiss: table pool (%s, %d) -- %d slot(s) built short (%d table(s) missing) built again: %d table(s) before, %d now",
       when, y, rebuilt, want, before, after);
}
static void ccup_season_fix(uint16_t master, const uint16_t* reps, int n)
{
  int out = 0;
  for (int g = 0; g < n; g++) {
    unsigned char* rg = get_rec(reps[g]);
    if (rg && *(uint16_t*)(rg + 0x2fc) == 0xffff) out++;
  }
  if (!out) return;
  int year = season_year();
  uint32_t tabbase = *(const uint32_t*)(uintptr_t)(g_base + CS_TABBASE_IMM);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* std = o ? *(unsigned char**)(o + 0x78) : 0;
  uint32_t key = 0xffffffff;
  if (year) ((cs_keyof_fn)(uintptr_t)(g_base + CS_KEYOF_RVA))(&key, master);
  unsigned char* e = 0;
  if (std && key != 0xffffffff && tabbase >= 0x4650 && tabbase <= 0x10000 && tabbase % 0xb4 == 0)
    for (uint32_t k = 0; k < tabbase / 0xb4 && !e; k++)
      if (*(const uint32_t*)(std + (size_t)k * 0xb4) == key) e = std + (size_t)k * 0xb4;
  if (!e) {
    logf("fl26swiss: cup %u -- %d of %d group(s) entered no season, and its header entry was not found (year %d, key %08x)",
         (unsigned)master, out, n, year, key);
    return;
  }
  int cleared = 0;
  for (int h = 0; h < 2; h++) {
    unsigned char* s = e + 4 + h * 0x58;
    if (*(const uint32_t*)s != 0xffffffff && *(const uint16_t*)(s + 4) == year) {
      ((cs_subreset_fn)(uintptr_t)(g_base + CS_SUBRESET_RVA))(s);
      cleared = 1;
    }
  }
  ((cs_subfill_fn)(uintptr_t)(g_base + CS_SUBFILL_RVA))(e, (uint64_t)year, 0);
  int in = 0;
  for (int g = 0; g < n; g++) {
    unsigned char* rg = get_rec(reps[g]);
    if (rg && *(uint16_t*)(rg + 0x2fc) == (uint16_t)year) in++;
  }
  logf("fl26swiss: cup %u -- %d of %d group(s) entered no season; season %d built for them%s: %d of %d now in it",
       (unsigned)master, out, n, year, cleared ? " (its old slot of that year cleared)" : "", in, n);
}

static int pot_place(const int* key, int i, int groups, int has[CCUP_MAX_GROUPS][8], int filled,
                     int* used, int* to)
{
  if (i == groups) return 1;
  unsigned order[CCUP_MAX_GROUPS];
  for (int g = 0; g < groups; g++) order[g] = (unsigned)g;
  for (unsigned x = (unsigned)groups - 1; x > 0; x--) {
    unsigned j = q_rand(x + 1), s = order[x]; order[x] = order[j]; order[j] = s;
  }
  for (int o = 0; o < groups; o++) {
    int g = (int)order[o], clash = 0;
    if (used[g]) continue;
    for (int q = 0; q < filled && !clash; q++) clash = has[g][q] == key[i];
    if (clash) continue;
    used[g] = 1; to[i] = g;
    if (pot_place(key, i + 1, groups, has, filled, used, to)) return 1;
    used[g] = 0;
  }
  return 0;
}

static int pot_draw(const uint32_t* field, const int* key, unsigned n, int groups,
                    uint32_t grp[CCUP_MAX_GROUPS][8], int* tries)
{
  unsigned per = n / (unsigned)groups;
  int best = -1;
  for (*tries = 0; *tries < 200 && best != 0; (*tries)++) {
    uint32_t t[CCUP_MAX_GROUPS][8]; int kt[CCUP_MAX_GROUPS][8], pairs = 0;
    for (unsigned pot = 0; pot < per; pot++) {
      int used[CCUP_MAX_GROUPS] = { 0 }, to[CCUP_MAX_GROUPS];
      const int* pk = key + pot * (unsigned)groups;
      if (!pot_place(pk, 0, groups, kt, (int)pot, used, to)) {
        unsigned perm[CCUP_MAX_GROUPS];
        for (int g = 0; g < groups; g++) perm[g] = (unsigned)g;
        for (unsigned i = (unsigned)groups - 1; i > 0; i--) {
          unsigned j = q_rand(i + 1), s = perm[i]; perm[i] = perm[j]; perm[j] = s;
        }
        for (int g = 0; g < groups; g++) to[g] = (int)perm[g];
      }
      for (int g = 0; g < groups; g++) {
        unsigned e = pot * (unsigned)groups + (unsigned)g;
        for (unsigned q = 0; q < pot; q++) pairs += kt[to[g]][q] == key[e];
        t[to[g]][pot] = field[e]; kt[to[g]][pot] = key[e];
      }
    }
    if (best < 0 || pairs < best) { best = pairs; memcpy(grp, t, sizeof t); }
  }
  return best;
}

static int ko_sync(uint16_t reg, const char* why);
static int ccup_fill_one(int k, void* started)
{
  const ccup_t* c = &g_ccup[k];
  if (c->ko == QA_CCC_KO) return 0;
  unsigned char* rec = get_rec(c->reg);
  if ((c->reg==59 && ca_ativa()) || (c->reg==539 && ce_ativa())) return 0;
  if (!ccup_world(c)) { logf("fl26swiss: cup %u -- its rows are not all in this world; left alone", (unsigned)c->reg); return 0; }
  unsigned held = rec_count(rec);
  int anew = 0;
  if (c->groups && (held || rec_count(get_rec(ccup_rep(c, 0))))) {

    int live = rec && *(const uint16_t*)(rec + 0x2fc) != 0xffff;
    for (int g = 0; g < c->groups && !live; g++) {
      unsigned char* rg = get_rec(ccup_rep(c, g));
      live = rg && *(const uint16_t*)(rg + 0x2fc) != 0xffff;
    }
    int year = (abs_day() + 183) / 365;
    if (live || g_ccup_anew_year[k] == year) {
      logf("fl26swiss: cup %u already holds %u clubs%s; not filled again", (unsigned)c->reg, held,
           live ? " in this season" : " (filled anew once this season)");
      return 0;
    }
    g_ccup_anew_year[k] = year;
    anew = 1;
    logf("fl26swiss: cup %u still holds %u club(s) of an earlier season, its groups in no season -- filled anew",
         (unsigned)c->reg, held);
  }
  unsigned n = 0, gaps = 0, cn = ccup_size(c);
  uint16_t unplayed_phase = 0;
  g_ccup_nf[k] = 0;
  if (!cn) return 0;
  if (!c->national) cont_build();
  int suda = modern_suda_ccup() == k;
  int single = ccup_like_ok(c);
  if (single)
    logf("fl26swiss: cup %u -- a single-match knockout of %u (reg %u's shape), day %d", (unsigned)c->ko, cn,
         (unsigned)c->like, today());
  for (unsigned i = 0; i < cn; i++) {
    const char* how = ""; uint32_t club = 0;
    if (c->nc) {
      club = canon_club(full_club(c->clubs[i]));
      if (club && !has_club(g_ccup_field[k], n, club)) {
        g_ccup_field[k][n++] = club; g_ccup_nf[k] = n;
        logf("fl26swiss:   cup %u entry %2u: team %u -> %08x (invited)", (unsigned)c->reg, n, (unsigned)c->clubs[i], club);
      } else {
        logf("fl26swiss:   cup %u entry: team %u is not in any league of this season", (unsigned)c->reg, (unsigned)c->clubs[i]);
        gaps++;
      }
      continue;
    }
    int ftk = -1;
    uint32_t fe = c->erank[i] == QUAL_LOSER || c->erank[i] == STC_EURO
                  || (!c->erank[i] && lpre_of(c->ereg[i], &ftk) >= 0) ? 0 : fe_club(c->reg, i);
    if (fe && has_club(g_ccup_field[k], n, fe)) fe = 0;
    if (fe) { club = fe; how = "opening list"; } else
    if (c->erank[i] == STC_EURO) {
      club = stc_euro_club(c->ereg[i]); how = "staged cup, in Europe";
      if (club && has_club(g_ccup_field[k], n, club)) club = 0;
      if (!club) logf("fl26swiss:   cup %u entry: staged cup place %u in Europe has no club", (unsigned)c->reg, (unsigned)c->ereg[i]);
    } else
    if (c->erank[i] == QUAL_LOSER) {
      club = qual_loser(c->ereg[i], g_ccup_field[k], n, &how);
      if (!club)
        logf("fl26swiss:   cup %u entry: reg %u -- %s",
             (unsigned)c->reg, (unsigned)c->ereg[i], how);
    } else if (!c->erank[i]) {
      int tk;
      if (lpre_of(c->ereg[i], &tk) >= 0) club = lpre_winner(c->ereg[i], &how);
      else { club = c->cal ? cal_cup_winner(c->ereg[i]) : cup_winner(c->ereg[i]); how = "cup winner"; }
      if (club && has_club(g_ccup_field[k], n, club)) club = 0;
      if (club && suda && lib_taken(canon_club(club))) {
        logf("fl26swiss:   Sudamericana entry: cup/pre-round winner %08x already has a Libertadores place; using same-source fallback if available",
             canon_club(club));
        club = 0;
      }
      if (club && c->ealt[i] && ((!c->national && ccup_taken(club)) || lpre_has(c->ko, club))) club = 0;
      if (!club && c->ealt[i]) {
        for (int rank = c->efrom[i] ? c->efrom[i] : 1; rank <= FINAL_MAX; rank++) {
          uint32_t a = ccup_club(c, c->ealt[i], rank, &how);
          if (!a) break;
          if (suda && (a >> 14) && lib_taken(canon_club(a))) {
            logf("fl26swiss:   Sudamericana entry: source %u fallback position %d -> %08x skipped; already in Libertadores",
                 (unsigned)c->ealt[i], rank, canon_club(a));
            continue;
          }
          if ((a >> 14) && !ccup_cont(how) && !has_club(g_ccup_field[k], n, a) && (c->national || !ccup_taken(a)) && !lpre_has(c->ko, a)) {
            club = a;
            logf("fl26swiss:   cup %u entry: reg %u's winner place goes to reg %u position %d", (unsigned)c->reg,
                 (unsigned)c->ereg[i], (unsigned)c->ealt[i], rank);
            break;
          }
        }
      }
      if (!club && c->first[i]) {
        club = canon_club(full_club(c->first[i]));
        how = "first-season fallback";
        if (club && has_club(g_ccup_field[k], n, club)) club = 0;
      }
      if (!club) logf("fl26swiss:   cup %u entry: reg %u has no winner to send", (unsigned)c->reg, (unsigned)c->ereg[i]);
    } else
    for (int rank = c->erank[i]; rank <= FINAL_MAX; rank++) {
      club = ccup_club(c, c->ereg[i], rank, &how);
      if (!club) break;
      if (suda && (club >> 14) && lib_taken(canon_club(club))) {
        logf("fl26swiss:   Sudamericana entry: source %u position %d -> %08x skipped; already in Libertadores",
             (unsigned)c->ereg[i], rank, canon_club(club));
        club = 0;
        continue;
      }
      if ((club >> 14) && !ccup_cont(how) && !has_club(g_ccup_field[k], n, club) && (c->national || !ccup_taken(club))
          && !lpre_has(c->ko, club) && !lpre_has(0, club)) break;
      club = 0;
    }
    if (club) {
      const split_t* sp;
      if (!fe && split_part(c->ereg[i], &sp) >= 2 && strcmp(how, "played matches") && strcmp(how, "live table")
          && strcmp(how, "kept table"))
        unplayed_phase = c->ereg[i];
      uint32_t v = canon_club(club);
      char note[48];
      if (v != club) logf("fl26swiss:   cup %u: %08x does not name its team record (%s) -- %08x taken",
                          (unsigned)c->reg, club, club_note(club, note, sizeof note), v);
      club = v;
      g_ccup_field[k][n++] = club; g_ccup_nf[k] = n;
      logf("fl26swiss:   cup %u entry %2u: reg %u position %u -> %08x (%s)", (unsigned)c->reg, n,
           (unsigned)c->ereg[i], (unsigned)c->erank[i], club, how);
    } else gaps++;
  }

  if (unplayed_phase) {
    logf("fl26swiss: cup %u -- reg %u has no played match to rank its clubs by; the playoff is not filled",
         (unsigned)c->reg, (unsigned)unplayed_phase);
    g_ccup_nf[k] = 0;
    return 0;
  }

  if (n < cn && !c->nc && !c->national) {
    uint16_t lg[CCUP_MAX_ENTRY]; int top[CCUP_MAX_ENTRY], nl = 0;
    for (int i = (int)cn - 1; i >= 0; i--) {
      if (!c->erank[i]) continue;
      int j = 0;
      while (j < nl && lg[j] != c->ereg[i]) j++;
      if (j == nl) { lg[nl] = c->ereg[i]; top[nl++] = 0; }
      if (c->erank[i] > top[j]) top[j] = c->erank[i];
    }
    int more = 1;
    for (int r = 1; n < cn && more && r <= FINAL_MAX; r++) {
      more = 0;
      for (int j = 0; j < nl && n < cn; j++) {
        const char* how = "";
        if (top[j] + r > FINAL_MAX) continue;
        uint32_t club = ccup_club(c, lg[j], top[j] + r, &how);
        if (!club) continue;
        more = 1;
        if (!(club >> 14) || ccup_cont(how) || ccup_taken(club) || lpre_has(c->ko, club)) continue;
        club = canon_club(club);
        if (has_club(g_ccup_field[k], n, club)) continue;
        g_ccup_field[k][n++] = club; g_ccup_nf[k] = n;
        logf("fl26swiss:   cup %u entry %2u: reg %u position %d -> %08x (%s; in place of a club taken elsewhere)",
             (unsigned)c->reg, n, (unsigned)lg[j], top[j] + r, club, how);
      }
    }
  }
  if (n != cn) {
    logf("fl26swiss: cup %u -- only %u of %u clubs found; not started", (unsigned)c->reg, n, cn);
    g_ccup_nf[k] = 0;
    return 0;
  }
  if (!c->groups) {

    if (held) {
      int same = held == n;
      for (unsigned i = 0; i < n && same; i++) same = has_club(rec_clubs(rec), held, g_ccup_field[k][i]);
      if (same) {
        logf("fl26swiss: cup %u already holds this season's %u clubs; not filled again", (unsigned)c->reg, held);
        return 0;
      }

      if (single && ccup_unplayed(c->ko) > 0) {
        logf("fl26swiss: cup %u -- the game has filled it itself (%u clubs, %d unplayed match(es)); left as it is",
             (unsigned)c->ko, held, ccup_unplayed(c->ko));
        return 0;
      }
      logf("fl26swiss: cup %u still holds %u club(s) of an earlier season (%08x ...) -- filled anew",
           (unsigned)c->reg, held, rec_clubs(rec)[0]);
    }

    ((freetab_fn)(uintptr_t)(g_base + FREETAB_RVA))(0, c->ko);
    u32vec v = { g_ccup_field[k], g_ccup_field[k] + n, g_ccup_field[k] + n };
    ((setcl_fn)(uintptr_t)(g_base + SETCL_RVA))(c->ko, &v, 1);
    run_flush();
    logf("fl26swiss: cup %u -- day %d: knockout of %u clubs (%08x v %08x ...)", (unsigned)c->ko, today(),
         rec_count(rec), g_ccup_field[k][0], g_ccup_field[k][1]);
    check_reg(c->ko, "filled");
    if (rec_count(rec) != n) return 0;
    start_stage(started, c->ko);

    if (!started) {
      uint16_t id = c->ko;
      struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv = { &id, &id + 1, &id + 1 };
      ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
      run_flush();
      logf("fl26swiss: cup %u -- knockout registered, %d match record(s)", (unsigned)c->ko,
           ccup_matches(c->ko));
    }
    ko_sync(c->ko, "filled");
    return 1;
  }
  if (anew)
    for (int g = 0; g < c->groups; g++) {
      u32vec e = { g_ccup_field[k], g_ccup_field[k], g_ccup_field[k] };
      ((setcl_fn)(uintptr_t)(g_base + SETCL_RVA))(ccup_rep(c, g), &e, 1);
    }
  u32vec v = { g_ccup_field[k], g_ccup_field[k] + n, g_ccup_field[k] + n };
  ((setcl_fn)(uintptr_t)(g_base + SETCL_RVA))(c->reg, &v, 1);
  run_flush();
  u32vec w = { g_ccup_field[k], g_ccup_field[k] + n, g_ccup_field[k] + n };
  ((gdraw_fn)(uintptr_t)(g_base + GDRAW_RVA))(c->reg, &w, 1);
  run_flush();

  if (c->cal && c->groups && n % c->groups == 0 && n / c->groups <= 8) {
    unsigned per = n / c->groups;
    uint32_t grp[CCUP_MAX_GROUPS][8];

    int key[CCUP_MAX_GROUPS * 8], best, tries = 0;
    unsigned char* own = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
    void* blk = own ? *(void**)(own + 0x48) : 0;

    for (unsigned i = 0; i < n; i++)
      key[i] = !blk || from_qual(c, cn, g_ccup_field[k][i]) ? 3000 + (int)i : club_key(blk, g_ccup_field[k][i], (int)i);
    best = pot_draw(g_ccup_field[k], key, n, c->groups, grp, &tries);
    logf("fl26swiss: cup %u -- groups by pots: %d same-association pair(s) after %d draw(s)%s",
         (unsigned)c->reg, best, tries, best ? " -- no draw keeps every association apart; the closest one stands" : "");
    for (int g = 0; g < c->groups; g++) {
      u32vec gv = { grp[g], grp[g] + per, grp[g] + per };
      ((setcl_fn)(uintptr_t)(g_base + SETCL_RVA))(ccup_rep(c, g), &gv, 1);
      run_flush();
      int kg[4] = { 0, 0, 0, 0 };
      for (unsigned q = 0; q < per && q < 4; q++)
        for (unsigned i = 0; i < n; i++)
          if (g_ccup_field[k][i] == grp[g][q]) { kg[q] = key[i]; break; }
      logf("fl26swiss: cup %u -- group %c by pots: %08x %08x %08x %08x (associations %d %d %d %d)",
           (unsigned)c->reg, 'A' + g, grp[g][0], per > 1 ? grp[g][1] : 0, per > 2 ? grp[g][2] : 0,
           per > 3 ? grp[g][3] : 0, kg[0], kg[1], kg[2], kg[3]);
    }
  }
  char line[96]; int p = 0;
  uint16_t reps[CCUP_MAX_GROUPS];
  for (int g = 0; g < c->groups; g++) {
    reps[g] = ccup_rep(c, g);
    unsigned char* rg = get_rec(reps[g]);
    p += snprintf(line + p, sizeof line - p, " %c:%u", 'A' + g, rg ? rec_count(rg) : 0);
  }
  logf("fl26swiss: cup %u -- day %d: %u clubs drawn, groups%s", (unsigned)c->reg, today(), rec_count(rec), line);
  struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv = { reps, reps + c->groups, reps + c->groups };
  table_pool_reap("cup draw");
  ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
  run_flush();
  logf("fl26swiss: cup %u -- groups %u..%u handed to register_all", (unsigned)c->reg, (unsigned)reps[0],
       (unsigned)reps[c->groups - 1]);
  ccup_season_fix(c->reg, reps, c->groups);
  g_ccup_done[k] = 0;
  return 0;
}

static int season_matches_played(uint16_t reg, int expected)
{
  const unsigned char* bs = (const unsigned char*)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(g_base + MATCH_CAP_SITE);
  if (bs[0] != 0 /* offline */ || bs[1] != 0 /* offline */ || bs[2] != 0 /* offline */ || cs[0] != 0 /* offline */ || cs[1] != 0 /* offline */) return 0;
  uint32_t base = *(const uint32_t*)(bs + 3), cap = *(const uint32_t*)(cs + 2);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk || !cap || cap > 200000) return 0;
  int all = 0, played = 0;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = blk + base + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || *(const uint16_t*)(m + 4) != reg) continue;
    all++; played += (m[7] & 0x40) != 0;
  }
  return all > 0 && played == all && (!expected || all == expected);
}
static int season_played(uint16_t reg) { return season_matches_played(reg, 0); }
static void ccup_keep_tables(const uint16_t* ids, int n)
{
  int d = today(), ad = abs_day();
  if (d < 140 || d > 230) return;
  for (int k = 0; k < g_nccup; k++)
    for (unsigned i = 0; i < g_ccup[k].n; i++) {
      uint16_t regs[2] = { g_ccup[k].erank[i] ? g_ccup[k].ereg[i] : 0, g_ccup[k].ealt[i] };
      for (int r = 0; r < 2; r++) {
        int closing = 0;
        for (int j = 0; j < n && regs[r] && !closing; j++) closing = ids[j] == regs[r];

        if (!closing && regs[r]) closing = season_played(regs[r]);
        if (closing && keep_final(regs[r], d, ad) > 0) {
          logf("fl26swiss: reg %u -- final table kept for cup %u (day %d)", (unsigned)regs[r],
               (unsigned)g_ccup[k].reg, d);
        }
      }
    }
}

static void ccup_keep_winners(int cal)
{
  int d = today(), ad = abs_day();

  if (!cal && (d < 140 || d > 230)) return;
  for (int k = 0; k < g_nccup; k++) {
    if ((g_ccup[k].cal != 0) != (cal != 0)) continue;
    for (unsigned i = 0; i < g_ccup[k].n; i++) {
      uint16_t reg = g_ccup[k].ereg[i];
      int tk;
      if (g_ccup[k].erank[i] || lpre_of(reg, &tk) >= 0) continue;
      cupwin_t* w = cupwin_of(reg);
      if (w && ad >= w->day && ad - w->day < 60) continue;
      uint32_t c = ccup_ko_winner(reg);
      if (!c) continue;
      if (!w) { if (g_ncupwin >= CUPWIN_MAX) continue; w = &g_cupwin[g_ncupwin++]; w->reg = reg; }
      w->day = ad; w->club = c;
      logf("fl26swiss: cup reg %u won by %08x (day %d), kept for cup %u", (unsigned)reg, c, d, (unsigned)g_ccup[k].ko);
    }

    if (!g_ccup[k].national && (!ccup_tier(&g_ccup[k]) || modern_suda_ccup() == k)) {
      uint16_t reg = g_ccup[k].ko;
      cupwin_t* w = cupwin_of(reg);
      if (!(w && ad >= w->day && ad - w->day < 60)) {
        uint32_t c = ccup_ko_winner(reg);
        if (c) {
          if (!w && g_ncupwin < CUPWIN_MAX) { w = &g_cupwin[g_ncupwin++]; w->reg = reg; }
          if (w) {
            w->day = ad; w->club = c;
            logf("fl26swiss: cup %u won by %08x (day %d), retained as continental champion", (unsigned)reg, c, d);
          }
        }
      }
    }
  }
}

static int ccup_champions(uint32_t* out, int max, uint16_t* cup)
{
  int n = 0, ad = abs_day();
  for (int k = 0; k < g_nccup && n < max; k++) {

    if (g_ccup[k].national || ccup_tier(&g_ccup[k]) || ccup_region(&g_ccup[k]) != CR_NONE) continue;
    cupwin_t* w = cupwin_of(g_ccup[k].ko);
    if (!w || ad < w->day || ad - w->day > 300 || !(w->club >> 14)) continue;
    cup[n] = g_ccup[k].ko; out[n++] = w->club;
  }
  return n;
}
static int ccup_fill(void* started)
{
  int any = 0;
  for (int k = 0; k < g_nccup; k++)
    if (!g_ccup[k].fill && !g_ccup[k].cal) any |= ccup_fill_one(k, started);
  return any;
}

static int season_ord(int d) { return d >= 182 ? d - 182 : d + 183; }
static void ccup_fill_days(void)
{
  int d = today(), year = (abs_day() + 183) / 365;
  if (d < 1) return;
  for (int k = 0; k < g_nccup; k++) {
    ccup_t* c = &g_ccup[k];
    if (!c->fill) continue;
    int f = season_ord(c->fill), s = season_ord(d);
    int first = (c->cal && c->groups) ? g_ccup_gday0[k] : (c->nd ? c->days[0] : 0);
    int last = (first && season_ord(first) > f) ? season_ord(first) - 1 : f + 7;
    if (s < f || s > last || c->filled_year == year || !ccup_world(c)) continue;
    c->filled_year = year;
    logf("fl26swiss: cup %u -- its fill day %u (day %d)", (unsigned)c->ko, (unsigned)c->fill, d);
    ccup_fill_one(k, 0);
  }
}

static void ccup_fill_ahead(uint16_t src, const char* why, void* started)
{
  int d = today();
  if (d < 1) return;
  int s = season_ord(d);
  for (int k = 0; k < g_nccup; k++) {
    ccup_t* c = &g_ccup[k];
    if (!c->fill) continue;
    int ahead = (season_ord(c->fill) - s + 365) % 365;
    if (ahead > 7) continue;
    int from = !src;
    for (unsigned i = 0; i < c->n && !from; i++) if (c->ereg[i] == src) from = 1;
    if (!from) continue;
    int year = (abs_day() + ahead + 183) / 365;
    if (c->filled_year == year || !ccup_world(c)) continue;
    c->filled_year = year;
    logf("fl26swiss: cup %u -- filled on day %d at %s, %d day(s) before its fill day %u",
         (unsigned)c->ko, d, why, ahead, (unsigned)c->fill);
    ccup_fill_one(k, started);
  }
}

static unsigned char* ccup_group_table(const ccup_t* c, int g)
{
  uint16_t id = ccup_rep(c, g);
  unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(id);
  uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
  if (rows >= 2 && rows <= 8) return t;
  unsigned char* rec = get_rec(id);
  unsigned n = rec ? rec_count(rec) : 0, yr = 0;
  if (n < 2) return 0;
  unsigned char* t2 = season_table_x(id, n, n, rec_clubs(rec), n, &yr);
  if (t2) logf("fl26swiss: cup %u -- group %c: the latest season's table has %u rows; season %u's table (%u rows) is used",
               (unsigned)c->reg, 'A' + g, (unsigned)rows, yr, (unsigned)n);
  return t2;
}
static int ccup_progress(int k, uint16_t r, void* started)
{
  const ccup_t* c = &g_ccup[k];
  unsigned all = (1u << c->groups) - 1;
  if (r == c->reg) g_ccup_done[k] = all;
  else g_ccup_done[k] |= 1u << (((r >> 10) - 1) & 31);
  logf("fl26swiss: cup %u -- progression for reg %u on day %d (groups reported %02x)", (unsigned)c->reg,
       (unsigned)r, today(), g_ccup_done[k]);
  if (g_ccup_done[k] != all) return 0;
  for (int i = 0; i < g_nlpre; i++)
    if (g_lpre[i].poko && g_lpre[i].ko == c->ko) {
      logf("fl26swiss: cup %u -- groups over; round of 16 waits for Sudamericana play-off %u",
           (unsigned)c->reg, (unsigned)g_lpre[i].reg);
      g_ccup_done[k] = 0;
      return 0;
    }
  unsigned char* ko = get_rec(c->ko);
  if (!ko || rec_count(ko)) return 0;
  static uint32_t buf[2 * CCUP_MAX_GROUPS];
  int nk = 2 * c->groups;
  for (int i = 0; i < nk; i++) {

    int half = i >= c->groups, j = (i % c->groups) / 2, away = i & 1;
    int g = 2 * j + (half ? !away : away), place = away;
    unsigned char* t = ccup_group_table(c, g);
    uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
    if (rows < 2 || rows > 8) {
      logf("fl26swiss: cup %u -- group %c has a table of %u rows; knockout not filled", (unsigned)c->reg,
           'A' + g, (unsigned)rows);
      return 0;
    }
    buf[i] = *(uint32_t*)(t + place * 20);
  }
  u32vec v = { buf, buf + nk, buf + nk };
  ((setcl_fn)(uintptr_t)(g_base + SETCL_RVA))(c->ko, &v, 1);
  run_flush();
  logf("fl26swiss: cup %u -- knockout reg %u now %u clubs (A1 %08x v B2 %08x ...)", (unsigned)c->reg,
       (unsigned)c->ko, rec_count(ko), buf[0], buf[1]);
  g_ccup_done[k] = 0;
  if ((int)rec_count(ko) != nk) return 0;
  start_stage(started, c->ko);
  return 1;
}

static int like_slot(uint32_t round)
{
  switch (round) {
    case 0x2e: return 0; case 0x2f: return 1; case 0x30: case 0x31: case 0x32: return 2;
    case 0x33: return 3; case 0x34: return 4; case 0x35: return 5;
  }
  return -1;
}
static uint64_t ccup_like_dates(int k, uint16_t id, uint64_t reg, void* vec)
{
  const ccup_t* cc = &g_ccup[k];
  uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | cc->like, vec);
  vec_t* v = (vec_t*)vec;
  size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  date_t* r = (date_t*)v->b;
  static unsigned char said[MAX_CCUP];
  if (!have || !cc->nd) {
    if (!said[k]) logf("fl26swiss: cup reg %u: reg %u's calendar gave %u record(s), %u day(s) of its own; left as it is",
                       (unsigned)id, (unsigned)cc->like, (unsigned)have, (unsigned)cc->nd);
    said[k] = 1;
    return rv;
  }
  for (size_t i = 0; i < have; i++) {
    int j = like_slot(r[i].kind);
    if (j < 0) j = like_slot(r[i].round);
    if (j < 0) j = (int)(have > 1 ? i * 5 / (have - 1) : 5);
    if (!said[k])
      logf("fl26swiss: cup reg %u borrowed record %u: day %u round %#x kind %#x -> day %u", (unsigned)id, (unsigned)i,
           r[i].day, r[i].round, r[i].kind, (unsigned)cc->days[j < cc->nd ? j : cc->nd - 1]);
    r[i].day = cc->days[j < cc->nd ? j : cc->nd - 1];
  }
  if (!said[k])
    logf("fl26swiss: cup reg %u dated as reg %u: %u record(s), days %u..%u", (unsigned)id, (unsigned)cc->like,
         (unsigned)have, r[0].day, r[have - 1].day);
  said[k] = 1;
  return rv;
}

static int g_ko_cr[MAX_CCUP], g_ko_cr_year[MAX_CCUP];
static int ccup_ko_table(int k, size_t j0)
{
  ccup_t* c = &g_ccup[k];
  if (c->nd || c->like) return -1;
  int y = season_year() + 1;
  if (g_ko_cr_year[k] == y) return g_ko_cr[k];
  int cr = ccup_region(c), t = today();
  uint32_t d0 = CCUP_KO_DAYS[cr][ccup_tier(c)][j0 < 7 ? j0 : 6];
  uint32_t p0 = d0 >= 182 ? d0 - 182 : d0 + 183, pt = t >= 182 ? (uint32_t)t - 182 : (uint32_t)t + 183;
  if (cr != CR_NONE && t >= 0 && t < 365 && p0 <= pt) {
    logf("fl26swiss: cup %u -- knockout dated on day %d, after its first day %u in %s: its groups were "
         "dated on the days of before, so this season's knockout keeps them", (unsigned)c->ko, t, d0, CR_NAME[cr]);
    cr = CR_NONE;
  }
  g_ko_cr[k] = cr; g_ko_cr_year[k] = y;
  return cr;
}
static uint64_t ccup_dates(int k, int ko, uint16_t id, uint64_t reg, void* vec)
{
  if (ccup_like_ok(&g_ccup[k])) return ccup_like_dates(k, id, reg, vec);
  const ccup_t* cc = &g_ccup[k];

  int keep = cc->cal && (!ko || !cc->nd);
  uint16_t src = ko ? (keep ? R_LIBKO : R_UCLKO) : R_LIBGROUP;
  uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | src, vec);
  vec_t* v = (vec_t*)vec;
  size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  date_t* r = (date_t*)v->b;
  size_t want = ko ? ((cc->nd && !cc->like) ? cc->nd : 7) : 6;
  static unsigned said[MAX_CCUP];
  unsigned bit = ko ? 1 : 2;
  if (keep) {
    if (!ko && have && (!g_ccup_gday0[k] || r[0].day < g_ccup_gday0[k])) g_ccup_gday0[k] = (uint16_t)r[0].day;
    if (!(said[k] & bit))
      logf("fl26swiss: cup reg %u dated as the Libertadores' %s (reg %u): %u record(s)",
           (unsigned)id, ko ? "knockout" : "group stage", (unsigned)src, (unsigned)have);
    said[k] |= bit;
    return rv;
  }
  if (have == 0 || have > want) {
    if (!(said[k] & bit)) logf("fl26swiss: cup reg %u: the borrowed calendar has %u records (up to %u expected); left as it is",
                               (unsigned)id, (unsigned)have, (unsigned)want);
    said[k] |= bit;
    return rv;
  }
  if (!(said[k] & bit))
    for (size_t i = 0; i < have; i++)
      logf("fl26swiss: cup reg %u borrowed record %u: day %u round %u kind %u", (unsigned)id, (unsigned)i,
           r[i].day, r[i].round, r[i].kind);

  int kcr = ko ? ccup_ko_table(k, have == 1 ? want - 1 : want - have) : -1;
  for (size_t i = 0; i < have; i++) {
    size_t j = ko ? (i + 1 == have ? want - 1 : i + (want - have)) : i * want / have;
    r[i].day = kcr >= 0 ? CCUP_KO_DAYS[kcr][ccup_tier(cc)][j] : ccup_day(cc, ko, (int)j);
  }
  if (!(said[k] & bit))
    logf("fl26swiss: cup reg %u dated: %s days %u..%u (%u records)", (unsigned)id, ko ? "knockout" : "groups",
         r[0].day, r[have - 1].day, (unsigned)have);
  said[k] |= bit;
  return rv;
}

#define SPLIT_FN_RVA 0x1343d70
typedef char (*splitfn_t)(void* ctx, uint64_t id, void* started);
typedef struct split_s split_t;
static int split_part(uint16_t id, const split_t** out);
static void split_keys(void);
static void canon_groups(const split_t* s);

char prog_handler(void* ctx, uint64_t id, void* started)
{
  uint16_t r = (uint16_t)id;
  split_keys();
  {
    const split_t* s; int part = split_part(r, &s);
    if (part) {
      char ok = ((prog_fn)(uintptr_t)g_tramp_prog)(ctx, id, started);
      if (part == 2 && r > 175) {
        check_reg(r, "its phase over");
        char sp = ((splitfn_t)(uintptr_t)(g_base + SPLIT_FN_RVA))(ctx, id, started);
        logf("fl26swiss: reg %u -- split regular phase over on day %d, groups filled by 0x141343d70 -> %d",
             (unsigned)r, today(), (int)sp);
        canon_groups(s);
        ok |= sp;
      } else {
        logf("fl26swiss: reg %u -- split progression on day %d -> %d", (unsigned)r, today(), (int)ok);
      }
      if (part > 1 && r > 175) ccup_fill_ahead(r, "the end of its phase", started);
      return ok;
    }
  }
  if (cwc_id(r) && cwc_world()) {
    char ok = ((prog_fn)(uintptr_t)g_tramp_prog)(ctx, id, started);
    if (cwc_progress(r, started)) ok = 1;
    return ok;
  }
  {
    int ko, k = ccup_of(r, &ko);
    if (k >= 0 && ccup_world(&g_ccup[k])) {
      char ok = ((prog_fn)(uintptr_t)g_tramp_prog)(ctx, id, started);
      if (!ko && ccup_progress(k, r, started)) ok = 1;
      return ok;
    }
  }
  {

    int tk, li = lpre_of(r, &tk);
    if (li >= 0 && g_lpre[li].poko) {
      char ok = ((prog_fn)(uintptr_t)g_tramp_prog)(ctx, id, started);
      int before = g_lpre[li].ko_year;
      g_lpre[li].ko_year = -1;
      poko_ko(li, started);
      if (g_lpre[li].ko_year == lpre_year() && before != lpre_year()) ok = 1;
      return ok;
    }
  }

  int dec = today() >= 300;
  if (g_po_enabled && (po_season_half() || dec)) {
    for (int ci = 0; ci < 3; ci++) {
      const cup_t* c = &CUPS[ci];
      if (!cup_on(ci)) continue;
      int begin = r == c->league || (ci && r == c->row), finish = r == c->po;
      if (!begin && !finish) continue;
      if (!po_season_half() && !(ci == 2 && begin)) break;
      if (!po_available(c)) {
        static int said_po[3];
        if (!said_po[ci]++)
          logf("fl26swiss: %s play-off -- this world has no regulation %u (tools/mkeuropo.py adds it); "
               "the game's own progression runs instead", c->name, (unsigned)c->po);
        break;
      }
      int done = begin ? po_start(ci, started) : po_finish(ci, started);
      logf("fl26swiss: progression for reg %u on day %d -- %s", (unsigned)r, today(),
           done ? "handled by the play-off" : "the play-off could not, left to the game");
      if (done) return 1;
      break;
    }
  }
  char ok = ((prog_fn)(uintptr_t)g_tramp_prog)(ctx, id, started);
  if (european(r) && r < 1024 && !g_prog_seen[r]) {
    g_prog_seen[r] = 1;
    logf("fl26swiss: progression asked for reg %u -> %d", (unsigned)r, (int)ok);
  }
  if (r == 2) { if (uecl_fill(started)) ok = 1; if (ccup_fill(started)) ok = 1; }
  else if (r == UECL_REG || r == UECL_ROW) { if (uecl_ko(started)) ok = 1; }
  return ok;
}

#define FIXFIND_RVA 0x1579ee0
#define MATCH_RVA   0x14bc560
#define KO_TBD      0x3fffffu
typedef unsigned char* (*fixfind_fn)(const uint16_t* reg, const uint32_t* kind);
typedef unsigned char* (*match_fn)(void* blk, uint64_t id);
static unsigned char* ko_round(uint16_t reg, uint32_t kind)
{
  return ((fixfind_fn)(uintptr_t)(g_base + FIXFIND_RVA))(&reg, &kind);
}
static unsigned char* ko_match(uint16_t id)
{
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  if (!blk || id == 0xffff) return 0;
  unsigned char* m = ((match_fn)(uintptr_t)(g_base + MATCH_RVA))(blk, id);
  return m && *(uint16_t*)m == id ? m : 0;
}
static uint32_t* ko_slot(unsigned char* rnd, int s) { return (uint32_t*)(rnd + 4 + 32 * s); }
static int ko_slots(unsigned char* rnd) { return rnd ? (int)(*(uint32_t*)(rnd + 0x204) & 0xff) : 0; }
#include "ko_match_rk.h"

#define SCHED_OWNER_OFF (TODAY_OFF + 0x10)
#define USER_CLUB_OFF   g_live_user

#define SCHED_BUILD_RVA 0x158c820
static const unsigned char SIG_SCHED_BUILD[10] = { 0,0,0,0,0,0, 0,0,0,0 };
static int g_sched_now_tl = -1, g_sched_now_day = -1;
static int sched_first_day(void)
{
  if (g_sched_now_tl != g_timeline || g_sched_now_day < 0) return 0;
  if (abs_day() != g_sched_now_day) { g_sched_now_tl = -1; return 0; }
  return 1;
}
static void sched_build_now(unsigned char* blk, const char* why)
{
  static int bad;
  if (bad) return;
  if (memcmp((const void*)(uintptr_t)(g_base + SCHED_BUILD_RVA), SIG_SCHED_BUILD, sizeof SIG_SCHED_BUILD)) {
    bad = 1;
    logf("fl26swiss: the schedule rebuild at %llx is not the expected code -- left to the next day (B258c)",
         (unsigned long long)(g_base + SCHED_BUILD_RVA));
    return;
  }
  ((void (*)(int))(uintptr_t)(g_base + SCHED_BUILD_RVA))(0);
  uint32_t user = *(uint32_t*)(blk + USER_CLUB_OFF), owner = *(uint32_t*)(blk + SCHED_OWNER_OFF);
  logf("fl26swiss: the user's day schedule built again now, day %d (%s; B258c: the first day of a career or a load)%s",
       today(), why, owner == user ? "" : " -- owner still not the user's club");
}
static void sched_rebuild(const char* why)
{
#ifdef FL26_RCAL_TEST
  (void)why; return;
#endif
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk) return;
  uint32_t user = *(uint32_t*)(blk + USER_CLUB_OFF);
  uint32_t* owner = (uint32_t*)(blk + SCHED_OWNER_OFF);
  if (user == 0 || user == 0xffffffffu || *owner != user) return;
  *owner = 0xffffffffu;
  if (sched_first_day()) { sched_build_now(blk, why); return; }
  logf("fl26swiss: the user's day schedule is built again tomorrow (%s)", why);
}

static uint32_t knockout_runner_now(uint16_t reg)
{
  uint32_t win = winner_now(reg);
  if (!(win >> 14)) return 0;

  unsigned char* rnd = ko_round(reg, 0x35);
  if (!rnd || ko_slots(rnd) != 1) return 0;

  uint32_t* sl = ko_slot(rnd, 0);
  uint32_t a = canon_club(sl[0]), b = canon_club(sl[1]);
  if (!(a >> 14) || !(b >> 14) || same_club(a, b)) return 0;
  if (same_club(win, a)) return b;
  if (same_club(win, b)) return a;
  return 0;
}

static int ko_bracket(uint16_t reg, uint32_t kind, const char* name)
{
  unsigned char* rnd = ko_round(reg, kind);
  int n = ko_slots(rnd);
  if (n < 2 || n > 8) return -1;
  uint32_t fill[16], want[16];
  for (int s = 0; s < n; s++) {
    uint32_t* sl = ko_slot(rnd, s);
    fill[2 * s] = sl[0]; fill[2 * s + 1] = sl[1];
    if ((sl[0] & KO_TBD) == KO_TBD || (sl[1] & KO_TBD) == KO_TBD) return -1;
  }
  for (int s = 0; s < n; s++) {
    uint32_t* sl = ko_slot(rnd, s);
    for (int side = 0; side < 2; side++) {
      uint32_t key = sl[6 + side];
      if ((uint16_t)key != reg) return -1;
      unsigned char* prev = ko_round(reg, (key >> 16) & 0x3f);
      int ps = (int)(key >> 22);
      if (!prev || ps >= ko_slots(prev)) return -1;
      uint32_t* src = ko_slot(prev, ps);

      uint32_t w = 0; int hits = 0;
      for (int k = 0; k < 2 * n; k++)
        for (int j = 0; j < 2; j++)
          if ((fill[k] & KO_TBD) == (src[j] & KO_TBD)) { w = fill[k]; hits++; }
      if (hits != 1) return -1;
      want[2 * s + side] = w;
    }
  }
  int moved = 0;
  for (int k = 0; k < 2 * n; k++) if ((want[k] & KO_TBD) != (fill[k] & KO_TBD)) moved++;
  if (!moved) return 0;

  for (int s = 0; s < n; s++) {
    uint16_t* ids = (uint16_t*)(ko_slot(rnd, s) + 2);
    for (int l = 0; l < 2; l++) {
      if (ids[l] == 0xffff) continue;
      unsigned char* m = ko_slot_match(rnd, s, l);
      if (!m || (m[7] & 0x40)) return -1;
    }
  }
  for (int s = 0; s < n; s++) {
    uint32_t* sl = ko_slot(rnd, s);
    uint16_t* ids = (uint16_t*)(sl + 2);
    uint32_t h = want[2 * s], a = want[2 * s + 1];
    sl[0] = h; sl[1] = a;
    unsigned char* m1 = ko_slot_match(rnd, s, 0);
    unsigned char* m2 = ko_slot_match(rnd, s, 1);
    if (m1) { *(uint32_t*)(m1 + 0x14) = h; *(uint32_t*)(m1 + 0x18) = a; }
    if (m2) { *(uint32_t*)(m2 + 0x14) = a; *(uint32_t*)(m2 + 0x18) = h; }
    logf("fl26swiss:   %s %s tie %d: winner of tie %d (%06x) v winner of tie %d (%06x)", name,
         kind == 0x33 ? "quarter-final" : "semi-final", s, (int)(sl[6] >> 22), h & KO_TBD,
         (int)(sl[7] >> 22), a & KO_TBD);
  }
  logf("fl26swiss: %s %s put back in bracket order (%d club(s) moved); day %d", name,
       kind == 0x33 ? "quarter-finals" : "semi-finals", moved, today());
  sched_rebuild("European bracket order");
  return 1;
}

static int ko_sync(uint16_t reg, const char* why)
{
  int fixed = 0, rounds = 0;
  unsigned char* rec = get_rec(reg);
  if (!rec || !rec_count(rec) || *(const uint16_t*)(rec + 0x2fc) == 0xffff) return 0;
  for (uint32_t kind = 0x20; kind < 0x40; kind++) {
    unsigned char* rnd = ko_round(reg, kind);
    int n = ko_slots(rnd);
    if (n < 1 || n > 16) continue;
    rounds++;
    for (int s = 0; s < n; s++) {
      uint32_t* sl = ko_slot(rnd, s);
      unsigned char* m = ko_slot_match(rnd, s, 0);
      if (!m || (m[7] & 0x40)) continue;
      uint32_t h = *(uint32_t*)(m + 0x14), a = *(uint32_t*)(m + 0x18);
      if (sl[0] == h && sl[1] == a) continue;
      if (fixed < 4)
        logf("fl26swiss:   reg %u round %#x tie %d: slot %08x v %08x, its first leg %08x v %08x", (unsigned)reg,
             (unsigned)kind, s, sl[0], sl[1], h, a);
      sl[0] = h; sl[1] = a;
      fixed++;
    }
  }
  if (fixed)
    logf("fl26swiss: reg %u -- %d knockout slot(s) of %d round(s) held another season's clubs; given their "
         "matches' clubs (%s, day %d)", (unsigned)reg, fixed, rounds, why, today());
  return fixed;
}

static uint32_t rt_lay(uint32_t rva, const char* op, int n, uint32_t lo, uint32_t hi, uint32_t fb)
{
  if (!g_base || memcmp((const void*)(uintptr_t)(g_base + rva), op, (size_t)n)) return fb;
  uint32_t v = fl26_layout_u32(g_base, rva + (uint32_t)n);
  return v >= lo && v <= hi ? v : fb;
}

static uint32_t rt_off(void) { return rt_lay(0xcaf678, "\000\000\000", 3, 0x100000u, 0x40000000u, 0x447ed20u); }
static uint32_t rt_n(void) { return rt_lay(0x14bba84, "\000", 1, 1u, 100000u, 0x1f40u); }
#define RT_OFF  rt_off()
#define RT_REC  0x208
#define RT_N    rt_n()

static unsigned char* ko_slot_match(unsigned char* rnd, int s, int leg);

static const uint32_t* ko_sl_fora;
static unsigned char* ko_sl_fora_m[2];
static unsigned char* ko_sl_match(const uint32_t* sl, int leg)
{
  if (sl && sl == ko_sl_fora) return leg >= 0 && leg < 2 ? ko_sl_fora_m[leg] : 0;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  size_t off = blk && sl ? (size_t)((const unsigned char*)sl - (blk + RT_OFF)) : (size_t)-1;
  if (off >= (size_t)RT_N * RT_REC || off % RT_REC < 4 || (off % RT_REC - 4) % 32)
    return sl && leg >= 0 && leg < 2 ? ko_match(((const uint16_t*)(sl + 2))[leg]) : 0;
  return ko_slot_match(blk + RT_OFF + off / RT_REC * RT_REC, (int)((off % RT_REC - 4) / 32), leg);
}
static int real_club(uint32_t v) { return !(v >> 28) && (v & KO_TBD) != KO_TBD && (v >> 14); }
static int ko_sync_all(const char* why)
{
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk) return 0;
  int fixed = 0;
  for (uint32_t i = 0; i < RT_N; i++) {
    unsigned char* rnd = blk + RT_OFF + (size_t)i * RT_REC;
    uint16_t reg = *(uint16_t*)rnd;
    uint32_t kind = *(uint32_t*)(rnd + 0x204) >> 26;
    int n = ko_slots(rnd);
    if (reg == 0 || reg == 0xffff || kind < 0x20 || n < 1 || n > 16) continue;
    int here = 0;
    for (int s = 0; s < n; s++) {
      uint32_t* sl = ko_slot(rnd, s);
      if (!real_club(sl[0]) || !real_club(sl[1])) continue;
      unsigned char* m = ko_slot_match(rnd, s, 0);
      if (!m || (m[7] & 0x40)) continue;
      if (*(uint16_t*)(m + 4) != reg || m[6] != kind) continue;
      uint32_t h = *(uint32_t*)(m + 0x14), a = *(uint32_t*)(m + 0x18);
      if (!real_club(h) || !real_club(a)) continue;
      if ((same_club(sl[0], h) && same_club(sl[1], a)) || (same_club(sl[0], a) && same_club(sl[1], h))) continue;
      if (!here && ko_round(reg, kind) != rnd) break;
      here = 1;
      if (fixed < 8)
        logf("fl26swiss:   reg %u round %#x tie %d: slot %08x v %08x, its first leg %08x v %08x", (unsigned)reg,
             (unsigned)kind, s, sl[0], sl[1], h, a);
      sl[0] = h; sl[1] = a;
      fixed++;
    }
  }
  if (fixed)
    logf("fl26swiss: %d knockout slot(s) of the game's competitions held another season's clubs; given "
         "their matches' clubs (%s, day %d)", fixed, why, today());
  return fixed;
}

static int rows_heal(const char* why)
{
  const unsigned char* bs = (const unsigned char*)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(g_base + MATCH_CAP_SITE);
  if (bs[0] != 0 /* offline */ || bs[1] != 0 /* offline */ || bs[2] != 0 /* offline */ || cs[0] != 0 /* offline */ || cs[1] != 0 /* offline */) return 0;
  uint32_t base = *(const uint32_t*)(bs + 3), cap = *(const uint32_t*)(cs + 2);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  uint32_t nteams;
  if (!blk || !cap || cap > 200000 || !team_array(&nteams)) return 0;
  int fixed = 0, slots = 0, lists = 0;
  for (uint32_t i = 0; i < cap; i++) {
    unsigned char* m = blk + base + (size_t)i * MATCH_STRIDE;
    uint16_t id = *(const uint16_t*)m;
    if (id == 0xffff || (m[7] & 0x40)) continue;
    for (int side = 0; side < 2; side++) {
      uint32_t* v = (uint32_t*)(m + 0x14 + 4 * side);
      if (*v == 0xffffffffu || !(*v >> 14)) continue;
      uint32_t old = *v, c = canon_club(old);
      if (c == old) continue;
      uint16_t reg = *(const uint16_t*)(m + 4);
      char buf[48];
      if (fixed < 8)
        logf("fl26swiss:   match %04x reg %u %04u-%02u-%02u %s: %08x -> %08x (%s)", (unsigned)id, (unsigned)reg,
             (unsigned)*(const uint16_t*)(m + 8), (unsigned)m[10], (unsigned)m[11], side ? "away" : "home",
             old, c, club_note(old, buf, sizeof buf));
      *v = c; fixed++;
      for (uint32_t r = 0; r < RT_N; r++) {
        unsigned char* rnd = blk + RT_OFF + (size_t)r * RT_REC;
        int n = ko_slots(rnd);
        if (*(uint16_t*)rnd != reg || n < 1 || n > 16) continue;
        for (int k = 0; k < n; k++) {
          uint32_t* sl = ko_slot(rnd, k);
          if ((sl[2] & 0xffff) != id && (sl[3] & 0xffff) != id) continue;
          for (int j = 0; j < 2; j++) if (sl[j] == old) { sl[j] = c; slots++; }
        }
      }
      uint16_t regs[2] = { reg, (uint16_t)(reg >= 1024 ? reg % 1024 : 0) };
      for (int j = 0; j < 2; j++) {
        unsigned char* rec = regs[j] ? get_rec(regs[j]) : 0;
        unsigned n = rec ? rec_count(rec) : 0;
        if (n > 48) n = 48;
        for (unsigned k = 0; k < n; k++) if (rec_clubs(rec)[k] == old) { rec_clubs(rec)[k] = c; lists++; }
      }
    }
  }
  if (fixed)
    logf("fl26swiss: %d club value(s) of unplayed matches named a row holding another club; given their "
         "club's row, with %d round slot(s) and %d list entr(ies) (%s, day %d)", fixed, slots, lists, why, today());
  return fixed;
}

static int ko_goals(const unsigned char* m, int side) { return m[0x1c + 3 * side] + m[0x1d + 3 * side]; }
static int ko_winner(const uint32_t* sl, uint32_t* w)
{
  const uint16_t* ids = (const uint16_t*)(sl + 2);
  unsigned char* m1 = ko_sl_match(sl, 0);
  if (!m1 || !(m1[7] & 0x40)) return 0;
  uint32_t h = *(uint32_t*)(m1 + 0x14), a = *(uint32_t*)(m1 + 0x18);
  int gh = ko_goals(m1, 0), ga = ko_goals(m1, 1), ph = m1[0x1e], pa = m1[0x21], awh = 0, awa = ga;
  if (ids[1] != 0xffff) {
    unsigned char* m2 = ko_sl_match(sl, 1);
    if (!m2 || !(m2[7] & 0x40)) return 0;
    if (!same_club(*(uint32_t*)(m2 + 0x14), a) || !same_club(*(uint32_t*)(m2 + 0x18), h)) return 0;
    gh += ko_goals(m2, 1); ga += ko_goals(m2, 0);
    awh = ko_goals(m2, 1);
    ph = m2[0x21]; pa = m2[0x1e];
  }
  if (gh == ga) { gh = ph; ga = pa; }
  if (gh == ga && ids[1] != 0xffff) { gh = awh; ga = awa; }
  if (gh == ga) return 0;
  *w = gh > ga ? h : a;
  return 1;
}

#define KC_ROUNDS 8
#define KC_CHUNKS 4
static const char* const KC_NAME[KC_ROUNDS] = { "preliminary", "round 1", "round 2", "round 3", "round 4",
                                                "quarter-finals", "semi-finals", "final" };

static const uint8_t KC_KIND[KC_ROUNDS][KC_CHUNKS] = {
  { 0x20 }, { 0x21, 0x22, 0x23, 0x24 }, { 0x25, 0x26, 0x27, 0x28 }, { 0x30 }, { 0x31 }, { 0x33 }, { 0x34 }, { 0x35 } };
#define CREATE_RVA 0x13f54b0

#define KC_CAL_STRIDE g_live_stride
#define KC_CAL_IDCAP  g_live_id_cap
#define KC_CAL_BASE   (TODAY_OFF - 365 * KC_CAL_STRIDE)
static int rec_day(unsigned char* blk, uint16_t id);

static int row_day(const unsigned char* m)
{
  int mo = m ? m[8 + 2] : 0, dd = m ? m[8 + 3] : 0;
  return mo < 1 || mo > 12 || dd < 1 || dd > 31 ? -1 : MONTH0[mo - 1] + dd - 1;
}
#define KC_SCHED_RVA 0x1350290
typedef char (*kc_sched_fn)(void* ctx, uint64_t day, uint64_t id);
typedef char (*kc_create_fn)(void* ctx, void* vec, uint64_t reg, uint64_t kind, uint64_t leg, uint64_t tie);
typedef struct {
  uint16_t reg, top, low[6], size; int nlow, on;
  uint16_t fill[KC_ROUNDS], day[KC_ROUNDS], sf2;
  int year_made[KC_ROUNDS], year_reg, year_euro, year_champ;
  uint32_t euro[24]; unsigned neuro; uint32_t champ;
} kcup_t;
static kcup_t g_kc;

__declspec(dllexport) int fl26_swiss_kcup(const uint16_t* v, int n)
{

  memset(&g_kc, 0, sizeof g_kc);
  if (!v || n < 5) return 0;
  int p = 0;
  g_kc.reg = v[p++]; g_kc.top = v[p++]; g_kc.size = v[p++]; g_kc.sf2 = v[p++]; g_kc.nlow = v[p++];
  if (g_kc.nlow < 1 || g_kc.nlow > 6 || n != 5 + g_kc.nlow + 2 * KC_ROUNDS) { logf("fl26swiss: kcup -- bad line (%d values)", n); return 0; }
  for (int i = 0; i < g_kc.nlow; i++) g_kc.low[i] = v[p++];
  for (int r = 0; r < KC_ROUNDS; r++) g_kc.fill[r] = v[p++];
  for (int r = 0; r < KC_ROUNDS; r++) g_kc.day[r] = v[p++];
  for (int r = 0; r < KC_ROUNDS; r++) g_kc.year_made[r] = -1;
  g_kc.year_reg = g_kc.year_euro = g_kc.year_champ = -1;
  g_kc.on = 1; g_kcup_reg = g_kc.reg;
  logf("fl26swiss: kcup -- the staged league cup on one regulation: reg %u, top %u, %d division(s) below, "
       "first round filled on day %u", (unsigned)g_kc.reg, (unsigned)g_kc.top, g_kc.nlow, (unsigned)g_kc.fill[0]);
  return 1;
}

static unsigned char* kc_rnd(uint8_t kind) { return ko_round(g_kc.reg, kind); }

static int kc_season_of(int y, int d) { return d >= 182 ? y : y - 1; }

static int kc_fresh(unsigned char* rnd)
{
  if (ko_slots(rnd) < 1) return 0;
  unsigned char* o_ = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk_ = o_ ? *(unsigned char**)(o_ + 0x48) : 0;
  if (!blk_) return 0;
  unsigned char* m = ko_slot_match(rnd, 0, 0);
  if (!m || *(uint16_t*)(m + 4) != g_kc.reg) return 0;
  int my = *(uint16_t*)(m + 8), md = row_day(m);
  int ty = *(uint16_t*)(blk_ + TODAY_OFF + 8), td = today();
  return md >= 0 && kc_season_of(my, md) == kc_season_of(ty, td);
}
static int kc_ties(int r)
{
  int n = 0;
  for (int c = 0; c < KC_CHUNKS && KC_KIND[r][c]; c++) {
    unsigned char* rnd = kc_rnd(KC_KIND[r][c]);
    if (kc_fresh(rnd)) n += ko_slots(rnd);
  }
  return n;
}

static void kc_new_edition(void)
{
  int emptied = 0;
  for (int r = 0; r < KC_ROUNDS; r++)
    for (int c = 0; c < KC_CHUNKS && KC_KIND[r][c]; c++) {
      unsigned char* rnd = kc_rnd(KC_KIND[r][c]);
      int k = ko_slots(rnd);
      if (k < 1 || kc_fresh(rnd)) continue;
      for (int s2 = 0; s2 < k && s2 < 16; s2++) {
        uint32_t* sl = ko_slot(rnd, s2);
        memset(sl, 0xff, 32);
      }
      *(uint32_t*)(rnd + 0x204) &= ~0x3ffffffu;
      emptied++;
    }
  if (emptied) logf("fl26swiss: kcup -- a new edition: %d round record(s) of reg %u held last season's ties; emptied",
                    emptied, (unsigned)g_kc.reg);
}

static int kc_winners(int r, uint32_t* out, unsigned* n)
{
  int any = 0;
  for (int c = 0; c < KC_CHUNKS && KC_KIND[r][c]; c++) {
    unsigned char* rnd = kc_rnd(KC_KIND[r][c]);
    int k = ko_slots(rnd);
    for (int s = 0; s < k; s++) {
      uint32_t w = 0;
      if (!ko_winner(ko_slot(rnd, s), &w) || !(w >> 14)) return 0;
      out[(*n)++] = canon_club(w); any = 1;
    }
  }
  return any;
}
static unsigned kc_clubs(int r, uint32_t* out, unsigned n)
{
  for (int c = 0; c < KC_CHUNKS && KC_KIND[r][c]; c++) {
    unsigned char* rnd = kc_rnd(KC_KIND[r][c]);
    int k = ko_slots(rnd);
    for (int s = 0; s < k; s++) {
      uint32_t* sl = ko_slot(rnd, s);
      for (int j = 0; j < 2; j++) { uint32_t x = canon_club(sl[j]); if ((x >> 14) && !has_club(out, n, x)) out[n++] = x; }
    }
  }
  return n;
}
static int kc_window(int r)
{
  int s = season_ord(today()), f = season_ord(g_kc.fill[r]), last = season_ord(g_kc.day[r]) - 1;
  return s >= f && s <= last;
}

static void kc_register(void)
{
  int year = lpre_year();
  if (g_kc.year_reg == year) return;
  g_kc.year_reg = year;
  if (!get_rec(g_kc.reg)) { logf("fl26swiss: kcup -- reg %u is not in this world", (unsigned)g_kc.reg); return; }
  if (ccup_matches(g_kc.reg) > 0) {
    logf("fl26swiss: kcup -- reg %u has %d match record(s) this season; not registered again", (unsigned)g_kc.reg,
         ccup_matches(g_kc.reg));
    return;
  }
  start_stage(0, g_kc.reg);

  unsigned char* rec = get_rec(g_kc.reg);
  unsigned had = rec ? rec_count(rec) : 0;
  if (had) {
    uint32_t none[1] = { 0 };
    u32vec va = { none, none, none };
    ((setclr_fn)(uintptr_t)g_tramp_setcl)(g_kc.reg, &va, 1);
    run_flush();
  }
  logf("fl26swiss: kcup -- reg %u: %u club(s) the stage start gave it, %u left", (unsigned)g_kc.reg, had,
       rec ? rec_count(rec) : 0u);
  uint16_t id = g_kc.reg;
  struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv = { &id, &id + 1, &id + 1 };
  ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
  run_flush();
  logf("fl26swiss: kcup -- reg %u registered for the season (day %d), %d match record(s) under it", (unsigned)g_kc.reg,
       today(), ccup_matches(g_kc.reg));
}

static int kc_make_kind(int r, uint8_t kind, uint32_t* cl, unsigned n)
{
  kc_create_fn mk = (kc_create_fn)(uintptr_t)(g_base + CREATE_RVA);
  struct { uint32_t* b; uint32_t* e; uint32_t* c; } vec = { cl, cl + n, cl + n };
  int made = 0;
  for (unsigned t = 0; t < n / 2 && t < 16; t++) {
    if (r == 6) { made += mk(0, &vec, g_kc.reg, kind, 0, t) != 0; made += mk(0, &vec, g_kc.reg, kind, 1, t) != 0; }
    else made += mk(0, &vec, g_kc.reg, kind, 2, t) != 0;
  }
  unsigned char* rnd = kc_rnd(kind);
  int k = ko_slots(rnd);

  for (int s = 0; s < k && 2 * s + 1 < (int)n; s++) {
    uint32_t* sl = ko_slot(rnd, s);
    unsigned t = (sl[3] >> 22) & 0x1f;
    if (2 * t + 1 >= n) continue;
    uint32_t h = cl[2 * t], a = cl[2 * t + 1];
    uint16_t* ids = (uint16_t*)(sl + 2);
    sl[0] = h; sl[1] = a;
    unsigned char* m1 = ko_slot_match(rnd, s, 0);
    unsigned char* m2 = ids[1] == 0xffff ? 0 : ko_slot_match(rnd, s, 1);
    if (m1) { *(uint32_t*)(m1 + 0x14) = h; *(uint32_t*)(m1 + 0x18) = a; }
    if (m2) { *(uint32_t*)(m2 + 0x14) = a; *(uint32_t*)(m2 + 0x18) = h; }

    static unsigned char kc_ctx[256];

    if (m1) ((kc_sched_fn)(uintptr_t)(g_base + KC_SCHED_RVA))(kc_ctx, g_kc.day[r], *(const uint32_t*)m1);
    if (m2) ((kc_sched_fn)(uintptr_t)(g_base + KC_SCHED_RVA))(kc_ctx, g_kc.sf2, *(const uint32_t*)m2);
  }
  for (int s = 0; s < k; s++) {
    uint32_t* sl = ko_slot(rnd, s);
    uint16_t* ids = (uint16_t*)(sl + 2);
    unsigned char* m = ko_slot_match(rnd, s, 0);
    unsigned char* o_ = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
    unsigned char* blk_ = o_ ? *(unsigned char**)(o_ + 0x48) : 0;
    int rd = blk_ ? row_day(m) : -1, listed = 0;
    if (blk_ && rd >= 0 && rd < 365) {
      const unsigned char* day = blk_ + KC_CAL_BASE + (size_t)rd * KC_CAL_STRIDE;
      for (unsigned q = 0; q < KC_CAL_IDCAP; q++) {
        uint32_t value = g_live_id_width == 4 ? ((const uint32_t*)day)[q] : ((const uint16_t*)day)[q];
        if (value == (g_live_id_width == 4 ? UINT32_MAX : 0xffffu)) break;
        if (value == (g_live_id_width == 4 && m ? *(const uint32_t*)m : ids[0])) { listed = 1; break; }
      }
    }
    logf("fl26swiss:   kcup %s kind %#x tie %2d: %08x v %08x, match %u/%u (reg %u kind %#x), day %d%s", KC_NAME[r], kind, s,
         sl[0], sl[1], (unsigned)ids[0], (unsigned)ids[1],
         m ? (unsigned)*(uint16_t*)(m + 4) : 0u, m ? (unsigned)(*(uint16_t*)(m + 6) & 0xfff) : 0u, rd,
         listed ? " in its day's list" : " NOT in a day's list");
  }
  return made;
}

static void kc_new_edition(void);
static void kc_make(int r, uint32_t* north, unsigned nn, uint32_t* south, unsigned ns)
{
  kc_register();
  kc_new_edition();
  int c = 0, made = 0;
  uint32_t* side[2] = { north, south }; unsigned len[2] = { nn, ns };
  for (int s = 0; s < 2; s++)
    for (unsigned off = 0; off < len[s]; off += 32) {
      if (c >= KC_CHUNKS || !KC_KIND[r][c]) { logf("fl26swiss: kcup -- %s: more ties than its kinds hold", KC_NAME[r]); break; }
      unsigned cnt = len[s] - off < 32 ? len[s] - off : 32;
      made += kc_make_kind(r, KC_KIND[r][c++], side[s] + off, cnt);
    }
  g_kc.year_made[r] = lpre_year();

  {
    unsigned char* o_ = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
    unsigned char* blk_ = o_ ? *(unsigned char**)(o_ + 0x48) : 0;
    uint32_t user = blk_ ? *(uint32_t*)(blk_ + USER_CLUB_OFF) : 0;
    static uint32_t lst[48]; unsigned nl_ = 0;
    uint32_t all[STC_MAXCL]; unsigned na = kc_clubs(r, all, 0);
    for (unsigned i = 0; i < na; i++) if (same_club(all[i], user)) { lst[nl_++] = all[i]; break; }
    for (unsigned i = 0; i < na && nl_ < 48; i++) if (!has_club(lst, nl_, all[i])) lst[nl_++] = all[i];
    u32vec va = { lst, lst + nl_, lst + nl_ };
    ((setclr_fn)(uintptr_t)g_tramp_setcl)(g_kc.reg, &va, 1);
    run_flush();
    unsigned char* rec = get_rec(g_kc.reg);
    logf("fl26swiss: kcup -- reg %u's list: %u club(s) of the round's %u%s", (unsigned)g_kc.reg, rec ? rec_count(rec) : 0u, na,
         nl_ && same_club(lst[0], user) ? ", the user's first" : " (the user's club is not in this round)");
  }
  logf("fl26swiss: kcup -- day %d: %s made, %u ties, %d match(es), %d kind(s) of reg %u; %d match record(s) under it",
       today(), KC_NAME[r], (nn + ns) / 2, made, c, (unsigned)g_kc.reg, ccup_matches(g_kc.reg));
  sched_rebuild("kcup round made");
}

static void kc_europe(void)
{
  if (g_kc.year_euro == lpre_year() && g_kc.neuro) return;
  g_kc.year_euro = lpre_year();
  uint16_t keep = g_stc.top; g_stc.top = g_kc.top;
  int ky = g_stc.year_euro; g_stc.year_euro = -1;
  stc_europe();
  memcpy(g_kc.euro, g_stc.euro, sizeof g_kc.euro); g_kc.neuro = g_stc.neuro;
  g_stc.top = keep; g_stc.year_euro = ky;
}
static unsigned kc_lower(uint32_t* out)
{
  unsigned n = 0;
  for (int i = 0; i < g_kc.nlow; i++) {
    uint32_t t[FINAL_MAX]; unsigned m = stc_league(g_kc.low[i], t, FINAL_MAX);
    for (unsigned j = 0; j < m && n < STC_MAXCL; j++) out[n++] = t[j];
  }
  return n;
}

static void kcup_tick(void)
{
  if (!g_kc.on || today() < 1) return;
  int year = lpre_year();
  for (int r = 0; r < KC_ROUNDS; r++) {
    if (g_kc.year_made[r] == year || !kc_window(r)) continue;
    if (kc_ties(r) > 0) { g_kc.year_made[r] = year; continue; }
    uint32_t low[STC_MAXCL], top[FINAL_MAX], w[STC_MAXCL], cl[STC_MAXCL];
    unsigned nlow = 0, ntop = 0, nw = 0, n = 0;
    kc_europe();
    nlow = kc_lower(low); ntop = stc_league(g_kc.top, top, FINAL_MAX);
    int w1 = 2 * (int)g_kc.size - (int)ntop - (int)g_kc.neuro, diff = (int)nlow - 2 * w1;
    if (r == 0) {
      g_kc.year_made[r] = year;
      kc_new_edition();
      logf("fl26swiss: kcup -- day %d: %u top-division club(s) in Europe, %u below: %s %d", today(), g_kc.neuro, nlow,
           diff > 0 ? "preliminary round of" : diff < 0 ? "round-1 byes:" : "no preliminary round,", diff > 0 ? 2 * diff : -diff);
      if (diff <= 0) continue;
      for (int i = 0; i < 2 * diff; i++) cl[n++] = low[nlow - 2 * diff + i];
      stc_shuffle(cl, n);
      kc_make(0, cl, n, 0, 0);
      continue;
    }
    if (r == 1) {
      uint32_t pre[STC_MAXCL]; unsigned np = kc_clubs(0, pre, 0);
      if (np && !kc_winners(0, w, &nw)) continue;
      unsigned byes = diff < 0 ? (unsigned)-diff : 0;
      for (unsigned i = byes; i < nlow; i++) if (!has_club(pre, np, low[i])) cl[n++] = low[i];
      for (unsigned i = 0; i < nw; i++) cl[n++] = w[i];
    } else if (r == 2) {
      if (!kc_winners(1, w, &nw)) continue;
      uint32_t seen[STC_MAXCL]; unsigned ns = kc_clubs(1, seen, 0); ns = kc_clubs(0, seen, ns);
      if (!g_kc.neuro) {

        int byes_ = 0;
        for (unsigned i = 0; i < nlow; i++) if (!has_club(seen, ns, low[i])) byes_++;
        int e = 2 * (int)g_kc.size - (int)ntop - (kc_ties(1) + byes_);
        for (int i = 0; i < e && i < (int)ntop && g_kc.neuro < 24; i++) g_kc.euro[g_kc.neuro++] = top[i];
        logf("fl26swiss: kcup -- no access list to read: %d club(s) in Europe by round 1's size, the top division's first", e);
      }
      for (unsigned i = 0; i < nw; i++) cl[n++] = w[i];
      for (unsigned i = 0; i < nlow; i++) if (!has_club(seen, ns, low[i])) cl[n++] = low[i];
      for (unsigned i = 0; i < ntop; i++) if (!has_club(g_kc.euro, g_kc.neuro, top[i])) cl[n++] = top[i];
    } else {
      if (!kc_winners(r - 1, w, &nw)) continue;
      for (unsigned i = 0; i < nw; i++) cl[n++] = w[i];
      if (r == 3) {

        uint32_t seen[STC_MAXCL]; unsigned ns = kc_clubs(2, seen, 0); ns = kc_clubs(1, seen, ns); ns = kc_clubs(0, seen, ns);
        unsigned add = 0;
        for (unsigned i = 0; i < ntop; i++)
          if (!has_club(seen, ns, top[i]) && !has_club(cl, n, top[i])) { cl[n++] = top[i]; add++; }
        logf("fl26swiss: kcup -- round 3: %u round-2 winner(s) and %u top-division club(s) that played no earlier round (in Europe)", nw, add);
      }
    }
    if (n % 2 || !n) { logf("fl26swiss: kcup -- %s has %u clubs; not made", KC_NAME[r], n); g_kc.year_made[r] = year; continue; }
    if (r <= 2) {
      uint32_t nn[STC_MAXCL], ss[STC_MAXCL]; unsigned a, b;
      stc_sides(cl, n, nn, &a, ss, &b, 32, 32);
      logf("fl26swiss: kcup -- day %d: %s, %u clubs: %u north, %u south", today(), KC_NAME[r], n, a, b);
      kc_make(r, nn, a, ss, b);
    } else {
      stc_shuffle(cl, n);
      logf("fl26swiss: kcup -- day %d: %s, %u clubs", today(), KC_NAME[r], n);
      kc_make(r, cl, n, 0, 0);
    }
  }
  if (g_kc.year_champ != year && kc_ties(7) == 1 && kc_fresh(kc_rnd(KC_KIND[7][0]))) {
    uint32_t w[2]; unsigned nw = 0;
    if (kc_winners(7, w, &nw) && nw == 1) {
      g_kc.champ = w[0]; g_kc.year_champ = year;
      logf("fl26swiss: kcup -- day %d: the cup's winner is %08x", today(), w[0]);

      cupwin_t* cw = cupwin_of(g_kc.reg);
      if (!cw && g_ncupwin < CUPWIN_MAX) { cw = &g_cupwin[g_ncupwin++]; cw->reg = g_kc.reg; }
      if (cw) { cw->day = abs_day(); cw->club = w[0]; state_store(); }
    }
  }
}

static int kc_dates(uint64_t reg, void* vec, uint64_t* rv)
{
  if (!g_kc.on || (uint16_t)reg != g_kc.reg) return 0;
  *rv = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | 17, vec);
  vec_t* v = (vec_t*)vec;
  size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  date_t* d = (date_t*)v->b;
  size_t k = 0;
  for (int r = 0; r < KC_ROUNDS; r++)
    for (int c = 0; c < KC_CHUNKS && KC_KIND[r][c]; c++) {
      if (r == 6) {
        if (k < have) { d[k].day = g_kc.day[r]; d[k].round = KC_KIND[r][c]; d[k].kind = 0; k++; }
        if (k < have) { d[k].day = g_kc.sf2; d[k].round = KC_KIND[r][c]; d[k].kind = 1; k++; }
      } else if (k < have) { d[k].day = g_kc.day[r]; d[k].round = KC_KIND[r][c]; d[k].kind = 2; k++; }
    }
  v->e = v->b + k * sizeof(date_t);
  static int said;
  if (!said++) logf("fl26swiss: kcup -- reg %u dated: %u record(s) (of %u borrowed)", (unsigned)g_kc.reg, (unsigned)k, (unsigned)have);
  return 1;
}

static unsigned char* orc_blk(void)
{
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  return o ? *(unsigned char**)(o + 0x48) : 0;
}
static int orc_cal_year(void) { unsigned char* b = orc_blk(); return b ? *(uint16_t*)(b + TODAY_OFF + 8) : -1; }

static uint32_t orc_tie_winner(const uint32_t* sl)
{
  uint32_t w = 0;
  if (ko_winner(sl, &w) && (w >> 14)) return canon_club(w);
  const uint16_t* ids = (const uint16_t*)(sl + 2);
  unsigned char* m1 = ko_sl_match(sl, 0);
  unsigned char* m2 = ids[1] == 0xffff ? 0 : ko_sl_match(sl, 1);
  if (!m1 || !(m1[7] & 0x40) || (ids[1] != 0xffff && (!m2 || !(m2[7] & 0x40)))) return 0;
  return canon_club(m2 ? *(uint32_t*)(m2 + 0x14) : *(uint32_t*)(m1 + 0x14));
}
static int orc_fresh(uint16_t reg, unsigned char* rnd, int year)
{
  if (ko_slots(rnd) < 1) return 0;
  unsigned char* m = ko_slot_match(rnd, 0, 0);
  return m && *(uint16_t*)(m + 4) == reg && *(uint16_t*)(m + 8) == year;
}
static int br_temporada_anterior_sai(uint16_t reg, int year, const char* what);
static void orc_register(uint16_t reg, int year, const char* what)
{
  if (!get_rec(reg)) { logf("fl26swiss: cup -- %s reg %u is not in this world", what, (unsigned)reg); return; }

  br_temporada_anterior_sai(reg, year, what);
  int before = ccup_matches(reg);
  start_stage(0, reg);
  unsigned char* rec = get_rec(reg);
  unsigned had = rec ? rec_count(rec) : 0;
  if (had) {
    uint32_t none[1] = { 0 };
    u32vec va = { none, none, none };
    ((setclr_fn)(uintptr_t)g_tramp_setcl)(reg, &va, 1);
    run_flush();
  }
  uint16_t id = reg;
  struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv = { &id, &id + 1, &id + 1 };
  ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
  run_flush();
  int after = ccup_matches(reg);
  logf("fl26swiss: cup -- %s reg %u registered for %d (day %d): %u club(s) from the stage start, emptied; match records %d -> %d%s",
       what, (unsigned)reg, year, today(), had, before, after, after > before ? " -- THE GAME MADE MATCHES OF ITS OWN" : "");
}
static void orc_list(uint16_t reg, const uint32_t* cl, unsigned n)
{
  unsigned char* blk = orc_blk();
  uint32_t user = blk ? *(uint32_t*)(blk + USER_CLUB_OFF) : 0, lst[48]; unsigned nl = 0;

  for (unsigned i = 0; i < n; i++) if (user && same_club(cl[i], user)) {
    lst[nl++] = canon_club(cl[i]);
    if (!(n & 1) && !has_club(lst, nl, cl[i ^ 1])) lst[nl++] = canon_club(cl[i ^ 1]);
    break;
  }
  for (unsigned i = 0; i < n && nl < 48; i++) if (!has_club(lst, nl, cl[i])) lst[nl++] = canon_club(cl[i]);
  u32vec va = { lst, lst + nl, lst + nl };
  ((setclr_fn)(uintptr_t)g_tramp_setcl)(reg, &va, 1);
  run_flush();

  unsigned char* rec = get_rec(reg);
  if (rec && nl && rec_count(rec) == nl) {
    uint32_t* cur = rec_clubs(rec); int falta = 0;
    for (unsigned i = 0; i < nl; i++) falta |= !has_club(cur, nl, lst[i]);
    if (falta) {
      logf("fl26swiss: cup -- reg %u: the list set was replaced on the way (%u v %u listed); the runtime's %u club(s) written to the record (CAL-DESC-05)",
           (unsigned)reg, cur[0] >> 14, nl > 1 ? cur[1] >> 14 : 0, nl);
      memcpy(cur, lst, nl * sizeof *lst);
    }
  }
}

#define PE_LAMBAYEQUE_MOTOR
static int pe_lamb_motor_ativo;
static void id16_log(void);
#include "brasil_engine.h"

static int orc_owned(uint16_t reg)
{
  if (reg && reg == brcup.reg && brcup.takeover) return 1;
  for (int i = 0; i < brreg_count; i++) if (brreg[i].cup == reg && brreg[i].cup != brreg[i].league) return 1;

  return ca_propria(reg) || (reg == CHCUP_MAIN && chcup_ativo()) || (reg == BETCUP && betcup_ativa()) ||
         (reg == CE_COPA && ce_ativa()) || (reg == AUCUP && aucup_ativa()) ||

         (reg == EC27_CHAVE && ec27_ativo(2027)) || ((reg == LPF_AP || reg == LPF_CL) && lpf_campo_ativo()) ||
         ((reg == 3300 || reg == 4324 || reg == VEN_ABSOLUTA) && ven_elite_ativo()) ||

         (reg == PE1_CHAVE && pe1_ativo());
}
static int seasonpass_foreign(uint16_t reg, const u32vec* list, uintptr_t ra)
{
  if (!list || !list->b || list->e <= list->b || ra != g_base + SEASONPASS_SETCL_RET || !orc_owned(reg)) return 0;
  logf("fl26swiss: HOM-02-12a -- reg %u: the season pass offered %u club(s) of its region's first league; empty until its draw",
       (unsigned)reg, (unsigned)(list->e - list->b));
  return 1;
}

static uint32_t ko_final_winner(uint16_t reg)
{
  static const uint32_t kinds[2] = { 0x36, 0x35 };
  for (int i = 0; i < 2; i++) {
    unsigned char* rnd = ko_round(reg, kinds[i]);
    uint32_t w = 0;
    if (!rnd || *(uint16_t*)rnd != reg || ko_slots(rnd) != 1) continue;
    return ko_winner(ko_slot(rnd, 0), &w) && (w >> 14) ? canon_club(w) : 0;
  }
  return 0;
}

static uint32_t ccup_ko_winner(uint16_t reg)
{
  if (reg==VEN_SUPER && ven_super_ativa()) return winner_now(reg);
  if ((reg==541 && apf_copa_banco_ativo()) || (reg==543 && caliente_ativo()) ||
      (reg==68 && chcup_ativo()) || (reg==126 && betcup_ativa()) ||
      (reg==131 && col_super_ativa()) || (reg==544 && aucup_ativa()) || ((reg==545 || reg==64122) && ur_copas_ativas())) return winner_now(reg);
  uint32_t brazil;
  if (b_access_winner(reg, &brazil)) return brazil;
  uint32_t r = winner_now(reg), f = reg > 175 ? ko_final_winner(reg) : 0;
  if (!f) return r;
  if (!r || !same_club(f, r))
    logf("fl26swiss: cup reg %u -- its final was won by %08x, the rights code names %08x: the final's winner goes",
         (unsigned)reg, f, r);
  return f;
}

static uint32_t closing_playoff_winner(uint16_t reg, int max_age)
{
  uint32_t winner;
  if (b_access_winner(reg, &winner)) return winner;
  const unsigned char* blk = orc_blk();
  if (!blk) return 0;
  int year = orc_cal_year(), day = today();
  if (year < 1900 || day < 0) return 0;
  const uint8_t final_kinds[] = {0x36, 0x35, 0x34};
  for (unsigned i = 0; i < sizeof(final_kinds); i++) {
    if (final_kinds[i] == 0x34 && reg != 6144) continue;
    unsigned char* round = ko_round(reg, final_kinds[i]);
    if (ko_slots(round) != 1) continue;
    const uint32_t* slot = ko_slot(round, 0);
    const uint16_t* ids = (const uint16_t*)(slot + 2);
    uint16_t id = ids[1] == 0xffff ? ids[0] : ids[1];
    unsigned char* match = ko_slot_match(round, 0, ids[1] == 0xffff ? 0 : 1);
    if (!match || *(uint16_t*)(match + 4) != reg || !(match[7] & 0x40)) continue;
    int match_day = row_day(match);
    int match_year = *(uint16_t*)(match + 8);
    int elapsed = (year - match_year) * 365 + day - match_day;
    if (match_day < 0 || elapsed < 0 || elapsed > max_age) continue;
    if (reg == 6144) {
      uint32_t promoted = 0;
      if (!auf_d_promoted((uint16_t)match_year, &promoted)) continue;
      if (!brreg_score_winner(slot, &winner) || !same_club(promoted,winner)) continue;
      return canon_club(promoted);
    }
    if (fl27_new_cup(reg) || ven2_playoff(reg) || co_owned_playoff(reg)) {
      if (!orc_fresh(reg, round, match_year) || !brreg_score_winner(slot, &winner)) continue;
    } else winner = orc_tie_winner((uint32_t*)slot);
    if (winner >> 14) return canon_club(winner);
  }
  return 0;
}
static int ko_put(unsigned char* m, int side, uint32_t w)
{
  uint32_t* f = (uint32_t*)(m + 0x14 + 4 * side);
  if (*f != 0xffffffffu) return 0;
  *f = w;
  return 1;
}
static int ko_heal_played(const char* why)
{
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk) return 0;
  int healed = 0;
  for (uint32_t i = 0; i < RT_N; i++) {
    unsigned char* rnd = blk + RT_OFF + (size_t)i * RT_REC;
    uint16_t reg = *(uint16_t*)rnd;
    uint32_t kind = *(uint32_t*)(rnd + 0x204) >> 26;
    int n = ko_slots(rnd);
    if (reg == 0 || reg == 0xffff || kind < 0x20 || n < 1 || n > 16) continue;
    int here = 0;
    for (int s = 0; s < n; s++) {
      uint32_t* sl = ko_slot(rnd, s);
      if (!real_club(sl[0]) || !real_club(sl[1])) continue;
      unsigned char* m = ko_slot_match(rnd, s, 0);
      if (!m || !(m[7] & 0x40)) continue;
      if (*(uint16_t*)(m + 4) != reg || m[6] != kind) continue;
      uint32_t h = *(uint32_t*)(m + 0x14), a = *(uint32_t*)(m + 0x18);
      if (!real_club(h) || !real_club(a)) continue;
      if ((same_club(sl[0], h) && same_club(sl[1], a)) || (same_club(sl[0], a) && same_club(sl[1], h))) continue;
      if (!here && ko_round(reg, kind) != rnd) break;
      here = 1;
      uint32_t w;
      if (!ko_winner(sl, &w)) continue;
      uint32_t next = sl[4];
      if ((next & 0xffff) != reg) continue;
      unsigned char* rnd2 = ko_round(reg, (next >> 16) & 0x3f);
      int t = (int)(next >> 22);
      if (t >= ko_slots(rnd2)) continue;
      uint32_t* ns = ko_slot(rnd2, t);
      int side = ns[6] == sl[3] ? 0 : ns[7] == sl[3] ? 1 : -1;
      if (side < 0) continue;
      uint16_t* nid = (uint16_t*)(ns + 2);
      unsigned char* n1 = ko_slot_match(rnd2, t, 0);
      unsigned char* n2 = ko_slot_match(rnd2, t, 1);
      if (!n1 || (n1[7] & 0x40) || *(uint16_t*)(n1 + 4) != reg) continue;
      uint32_t f = *(uint32_t*)(n1 + 0x14 + 4 * side);
      if (f != 0xffffffffu && !same_club(f, w)) continue;
      int put = ko_put(n1, side, w);
      if (n2 && !(n2[7] & 0x40)) put += ko_put(n2, 1 - side, w);
      logf("fl26swiss:   reg %u round %#x tie %d (played): slot %08x v %08x, its first leg %08x v %08x; "
           "winner %08x to round %#x tie %d (%s, %d leg(s) given it)", (unsigned)reg, (unsigned)kind, s,
           sl[0], sl[1], h, a, w, (unsigned)((next >> 16) & 0x3f), t, side ? "away" : "home", put);
      sl[0] = h; sl[1] = a;
      ns[side] = w;
      healed++;
    }
  }
  if (healed) {
    logf("fl26swiss: %d played knockout tie(s) had another season's clubs in their slot; winners put "
         "through (%s, day %d)", healed, why, today());
    sched_rebuild("played knockout healed");
  }
  return healed;
}

#define CD_MAX     32
#define CD_TIERS   6
#define CD_CLUBS   128
typedef struct { uint16_t reg, mode, ntier, tier[CD_TIERS]; uint32_t kmask, done_key; } cupdraw_t;
static cupdraw_t g_cd[CD_MAX];
static int g_ncd;

__declspec(dllexport) int fl26_swiss_cupdraw(const uint16_t* v, int n)
{
  g_ncd = 0;
  g_ccup_gen++;
  for (int i = 0, q = 0; i < n && g_ncd < CD_MAX; i++) {
    cupdraw_t* c = &g_cd[g_ncd];
    c->reg = v[q]; c->mode = v[q + 1]; c->ntier = v[q + 2]; q += 3;
    for (int k = 0; k < c->ntier; k++, q++) if (k < CD_TIERS) c->tier[k] = v[q];
    if (c->ntier > CD_TIERS) c->ntier = CD_TIERS;
    c->kmask = 0; c->done_key = 0;
    if (c->reg && c->mode) g_ncd++;
  }
  logf("fl26swiss: %d country cup draw(s) taken", g_ncd);
  return g_ncd;
}

static uint32_t cd_rng;
static uint32_t cd_rand(uint32_t n)
{
  cd_rng ^= cd_rng << 13; cd_rng ^= cd_rng >> 17; cd_rng ^= cd_rng << 5;
  return n ? cd_rng % n : 0;
}
static void cd_shuffle(uint32_t* a, int n)
{
  for (int i = n - 1; i > 0; i--) { int j = (int)cd_rand((uint32_t)i + 1); uint32_t t = a[i]; a[i] = a[j]; a[j] = t; }
}

typedef struct { uint32_t* sl; uint16_t legs[2]; int round, both, side, slot, nslots; } cd_place_t;

static int cd_bitrev(int s, int n)
{
  int bits = 0, r = 0;
  while ((1 << bits) < n) bits++;
  for (int i = 0; i < bits; i++) if (s >> i & 1) r |= 1 << (bits - 1 - i);
  return r;
}

static void cd_deal(const cd_place_t* pl, const int* idx, int n, uint32_t* clubs, const int* tiers, uint32_t* want)
{
  int ord[CD_CLUBS], ns = n ? pl[idx[0]].nslots : 1, bits = 0;
  while ((1 << bits) < ns) bits++;
  int flip = (int)cd_rand(1u << bits);
  for (int i = 0; i < n; i++) ord[i] = idx[i];
  for (int i = 1; i < n; i++)
    for (int j = i; j > 0 && cd_bitrev(pl[ord[j - 1]].slot ^ flip, ns) > cd_bitrev(pl[ord[j]].slot ^ flip, ns); j--) {
      int t = ord[j]; ord[j] = ord[j - 1]; ord[j - 1] = t;
    }
  for (int a = 0; a < n;) {
    int b = a;
    while (b < n && tiers[b] == tiers[a]) b++;
    cd_shuffle(clubs + a, b - a);
    a = b;
  }
  for (int i = 0; i < n; i++) want[ord[i]] = clubs[i];
}

static int game_date(void);
static int ko_mdate(const unsigned char* m)
{
  int y = *(const uint16_t*)(m + 8), mo = m[10], dd = m[11];
  if (y < 1990 || y > 2200 || mo < 1 || mo > 12 || dd < 1 || dd > 31) return -1;
  return y * 365 + MONTH0[mo - 1] + dd - 1;
}

static int cup_draw(cupdraw_t* c)
{
  unsigned char* rounds[16]; int kinds[16], nr = 0;
  for (int pass = c->kmask ? 0 : 1; pass < 2 && !nr; pass++) {
    uint32_t mask = pass ? 0xffffffffu : c->kmask, found = 0;
    for (uint32_t kind = 0x20; kind < 0x40 && nr < 16; kind++) {
      if (!(mask >> (kind - 0x20) & 1)) continue;
      unsigned char* r = ko_round(c->reg, kind);
      if (!r || *(uint16_t*)r != c->reg || ko_slots(r) < 1 || ko_slots(r) > 16) continue;
      int dup = 0;
      for (int i = 0; i < nr; i++) dup |= rounds[i] == r;
      if (!dup) { rounds[nr] = r; kinds[nr] = (int)kind; nr++; found |= 1u << (kind - 0x20); }
    }
    if (pass == 0 && found != c->kmask) nr = 0;
    if (nr) c->kmask = found;
  }
  if (!nr) return 0;

  uint32_t ckey = ((uint32_t)*(uint16_t*)(ko_slot(rounds[0], 0) + 2) << 16) ^ (uint32_t)(uintptr_t)rounds[0];
  if (ckey == c->done_key) return 0;
  cd_place_t pl[CD_CLUBS]; int np = 0;
  uint32_t club[CD_CLUBS]; int nc = 0;
  int gd = game_date();
  uint32_t user = 0;
  {
    unsigned char* uo = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
    void* ub = uo ? *(void**)(uo + 0x48) : 0;
    user = ub ? user_club(ub) : 0;
    if (user == 0xffffffffu) user = 0;
  }
  for (int i = 0; i < nr; i++)
    for (int s = 0; s < ko_slots(rounds[i]); s++) {
      uint32_t* sl = ko_slot(rounds[i], s);
      int k0 = (sl[0] & KO_TBD) != KO_TBD, k1 = (sl[1] & KO_TBD) != KO_TBD;
      if (!k0 && !k1) continue;
      uint16_t* ids = (uint16_t*)(sl + 2);
      for (int l = 0; l < 2; l++) {
        if (ids[l] == 0xffff) continue;
        unsigned char* m = ko_slot_match(rounds[i], s, l);
        if (m && (m[7] & 0x40)) {
          c->done_key = ckey; sched_rebuild("cup under way"); return -1;
        }

        int md = m && gd >= 0 ? ko_mdate(m) : -1;
        int mine = user && ((sl[0] & KO_TBD) == (user & KO_TBD) || (sl[1] & KO_TBD) == (user & KO_TBD));
        if (md >= 0 && (md < gd || (md == gd && mine))) {
          c->done_key = ckey;
          logf("fl26swiss: cup %d not drawn: a first match is on day %d of %d, today is day %d%s (B280)",
               c->reg, md % 365, md / 365, gd % 365, md == gd ? " and the user's club plays it" : "");
          if (md < gd) sched_rebuild("cup's first day gone by");
          return -1;
        }
      }
      for (int side = 0; side < 2; side++) {
        if (!(side ? k1 : k0) || np >= CD_CLUBS) continue;
        pl[np].sl = sl; pl[np].legs[0] = ids[0]; pl[np].legs[1] = ids[1];
        pl[np].round = i; pl[np].both = k0 && k1; pl[np].side = side;
        pl[np].slot = s; pl[np].nslots = ko_slots(rounds[i]); np++;
        club[nc++] = sl[side];
      }
    }
  if (nc < 4) return 0;

  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  int key[CD_CLUBS], tier[CD_CLUBS], ntiers_seen = 0, seen[CD_TIERS + 1] = { 0 };
  for (int k = 0; k < nc; k++) {
    int t = c->ntier;
    for (int i = 0; i < c->ntier; i++) if (in_league(c->tier[i], club[k])) { t = i; break; }
    tier[k] = t;
    if (!seen[t]++) ntiers_seen++;
    key[k] = t * 100000 - (blk && c->mode != 3 ? club_strength(blk, club[k]) : 0);
  }

  if ((c->mode == 1 || c->mode == 3) && ntiers_seen > 1) {
    int ok = 1, worst_single = -1, best_pair = 1 << 30;
    for (int k = 0; k < np; k++) {
      if (pl[k].both) { if (tier[k] < best_pair) best_pair = tier[k]; }
      else if (tier[k] > worst_single) worst_single = tier[k];
      if (pl[k].both && pl[k].side == 0 && k + 1 < np && pl[k + 1].sl == pl[k].sl && tier[k] < tier[k + 1]) ok = 0;
    }
    int max_away = -1, min_home = 1 << 30;
    for (int k = 0; k < np; k++) if (pl[k].both) {
      if (pl[k].side) { if (tier[k] > max_away) max_away = tier[k]; }
      else if (tier[k] < min_home) min_home = tier[k];
    }
    if (worst_single > best_pair || max_away > min_home) ok = 0;

    if (ok) { c->done_key = ckey; sched_rebuild("cup already drawn"); return -1; }
  }

  cd_rng = 0x9e3779b9u ^ ((uint32_t)c->reg << 16) ^ (uint32_t)pl[0].legs[0] * 2654435761u ^ (uint32_t)((abs_day() + 183) / 365);
  if (!cd_rng) cd_rng = 1;
  uint32_t order[CD_CLUBS]; int ord_key[CD_CLUBS], ord_tier[CD_CLUBS];
  for (int k = 0; k < nc; k++) { order[k] = club[k]; ord_key[k] = key[k]; ord_tier[k] = tier[k]; }
  for (int k = 1; k < nc; k++)
    for (int j = k; j > 0 && ord_key[j - 1] > ord_key[j]; j--) {
      int t = ord_key[j]; ord_key[j] = ord_key[j - 1]; ord_key[j - 1] = t;
      t = ord_tier[j]; ord_tier[j] = ord_tier[j - 1]; ord_tier[j - 1] = t;
      uint32_t u = order[j]; order[j] = order[j - 1]; order[j - 1] = u;
    }
  if (c->mode == 3)
    for (int a = 0; a < nc;) {
      int b = a;
      while (b < nc && ord_tier[b] == ord_tier[a]) b++;
      cd_shuffle(order + a, b - a);
      a = b;
    }
  uint32_t want[CD_CLUBS];
  if (c->mode == 2) {
    cd_shuffle(order, nc);
    for (int k = 0; k < np; k++) want[k] = order[k];
  } else {
    int next = 0;
    for (int r = nr - 1; r >= 0; r--) {

      int idx[CD_CLUBS], n1 = 0;
      for (int k = 0; k < np; k++) if (pl[k].round == r && !pl[k].both) idx[n1++] = k;
      if (n1) {
        cd_deal(pl, idx, n1, order + next, ord_tier + next, want);
        next += n1;
      }

      int home[CD_CLUBS], away[CD_CLUBS], nt = 0;
      for (int k = 0; k < np; k++)
        if (pl[k].round == r && pl[k].both && pl[k].side == 0 && k + 1 < np && pl[k + 1].sl == pl[k].sl) {
          home[nt] = k; away[nt] = k + 1; nt++;
        }
      if (nt) {
        cd_deal(pl, away, nt, order + next, ord_tier + next, want);
        cd_deal(pl, home, nt, order + next + nt, ord_tier + next + nt, want);
        next += 2 * nt;
      }
    }
    if (next != np) { c->done_key = ckey; return -1; }
  }
  int moved = 0;
  for (int k = 0; k < np; k++) if ((want[k] & KO_TBD) != (club[k] & KO_TBD)) moved++;
  for (int k = 0; k < np; k++) {
    uint32_t* sl = pl[k].sl;
    sl[pl[k].side] = want[k];
    unsigned char* m1 = ko_sl_match(pl[k].sl, 0);
    unsigned char* m2 = ko_sl_match(pl[k].sl, 1);
    if (m1) *(uint32_t*)(m1 + (pl[k].side ? 0x18 : 0x14)) = want[k];
    if (m2) *(uint32_t*)(m2 + (pl[k].side ? 0x14 : 0x18)) = want[k];
  }

  unsigned char* rec = get_rec(c->reg);
  int relisted = 0;
  if (rec) {

    uint32_t* lst = rec_clubs(rec);
    int nl = (int)rec_count(rec);
    if (nl > (0x308 - 0x170) / 4) nl = (0x308 - 0x170) / 4;
    for (int p = 0; p < nl && lst[p] != 0xffffffffu; p++)
      for (int k = 0; k < np; k++)
        if (club[k] == lst[p]) { if (lst[p] != want[k]) relisted++; lst[p] = want[k]; break; }
  }
  logf("fl26swiss: cup %d drawn %s: %d place(s) in %d round(s), %d club(s) moved, %d division(s), %d entry list place(s) rewritten; day %d",
       c->reg, c->mode == 2 ? "at random" : c->mode == 3 ? "at random, the byes to the top division" : "with seeds", np, nr, moved, ntiers_seen, relisted, today());
  for (int k = 0; k < np; k++) {
    if (!pl[k].both)
      logf("fl26swiss:   cup %d round %#x slot: %06x through", c->reg, kinds[pl[k].round], want[k] & KO_TBD);
    else if (pl[k].side == 0 && k + 1 < np)
      logf("fl26swiss:   cup %d round %#x tie: %06x v %06x", c->reg, kinds[pl[k].round], want[k] & KO_TBD,
           want[k + 1] & KO_TBD);
  }
  sched_rebuild("cup draw");
  c->done_key = ckey;
  return 1;
}

static void cupdraw_tick(void)
{
  static ULONGLONG last;
  if (!g_ncd) return;
  ULONGLONG now = GetTickCount64();
  if (now - last < 3000) return;
  last = now;
  for (int i = 0; i < g_ncd; i++)
    if (get_rec(g_cd[i].reg)) cup_draw(&g_cd[i]);
}

#define USER_NT_OFF (USER_CLUB_OFF + 4)
static void nt_keep_user(void)
{
  uint32_t n;
  unsigned char* a = team_array(&n);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!a || !blk) return;
  uint32_t user = *(const uint32_t*)(blk + USER_CLUB_OFF), nt = *(const uint32_t*)(blk + USER_NT_OFF);
  if (!(user >> 14) || user == 0xffffffffu || !(nt >> 14) || nt == 0xffffffffu || nt == user) return;
  uint32_t ur = user & 0x3fff, nr = nt & 0x3fff;
  if (ur >= n || nr >= n || team_at(a, ur) != user || team_at(a, nr) != nt) return;
  if (a[(size_t)ur * TEAM_STRIDE + CTL_OFF] != 0) return;
  unsigned char* ctl = a + (size_t)nr * TEAM_STRIDE + CTL_OFF;
  if (*ctl != 0xff) return;
  *ctl = 0;
  logf("fl26swiss: the user's national team %08x (%s) was at the computer's controller; back on the user's (B20), day %d",
       nt, (const char*)(a + (size_t)nr * TEAM_STRIDE + 4), today());
  sched_rebuild("the user's national team back on the user's controller");
}

__declspec(dllexport) void fl26_swiss_ko_tick(void)
{
  if (!g_base) return;
  int d = today();
  abs_day();
  lpre_fill_days();
  ccup_fill_days();
  cupdraw_tick();
  {
    static ULONGLONG last;
    ULONGLONG now = GetTickCount64();
    if (now - last >= 3000) {
      last = now;
      for (int k = 0; k < g_nccup; k++)
        if (g_ccup[k].ko) ko_sync(g_ccup[k].ko, "day loop");
      ko_sync(UECL_KO, "day loop");
      ko_heal_played("day loop");
      rows_heal("day loop");
      ko_sync_all("day loop");
      nt_keep_user();
      for (int i = 0; i < 3; i++) if (cup_on(i)) lb_keep(&CUPS[i], d);
    }
  }
  if (d < 60 || d > 150) return;
  static const uint16_t KO_REGS[3] = { 4, 6, UECL_KO };
  static const char* KO_NAME[3] = { "Champions League", "Europa League", "Conference League" };
  static unsigned char loaded[3][2];
  for (int i = 0; i < 3; i++) {
    if (!cup_on(i) || !get_rec(KO_REGS[i])) continue;
    for (int k = 0; k < 2; k++)
      if (ko_bracket(KO_REGS[i], 0x33 + k, KO_NAME[i]) == 0 && !loaded[i][k]) {
        loaded[i][k] = 1;
        sched_rebuild("European bracket already in order");
      }
  }
}

__declspec(dllexport) int fl26_swiss_access(const uint16_t* v, int n)
{
  int k = 0;
  g_ccup_gen++;
  for (int i = 0; v && i < n && k < ACCESS_MAX; i++) {
    const uint16_t* e = v + 4 * i;
    if (!e[0] || (e[2] > AFCL && (e[2] < UCLQ || e[2] > UECLQ)) || e[1] > FINAL_MAX) continue;
    g_access_buf[k].reg = e[0]; g_access_buf[k].rank = (uint8_t)e[1];
    g_access_buf[k].comp = (uint8_t)e[2]; g_access_buf[k].alt = e[3];
    k++;
  }
  if (!k) return -1;
  g_access = g_access_buf; g_naccess = (size_t)k; g_access_cfg = 1;
  return k;
}

static void po_fill(void);
__declspec(dllexport) int fl26_swiss_qrounds(const uint16_t* v, int n)
{
  memset(g_qreg, 0, sizeof g_qreg);
  int k = 0;
  for (int i = 0; v && i < n; i++) {
    const uint16_t* e = v + 3 * i;
    if (e[0] < UCLQ || e[0] > UECLQ || (e[1] != 2 && e[1] != 3) || e[2] < 2 || e[2] > 0x3ff) continue;
    g_qreg[(e[0] - UCLQ) + NQ * (e[1] == 3 ? 1 : 2)] = e[2];
    k++;
  }
  po_fill();
  return k;
}

__declspec(dllexport) int fl26_swiss_first(const uint32_t* v, int n)
{
  g_nfirst[0] = g_nfirst[1] = g_nfirst[2] = 0;
  int k = 0;
  for (int i = 0; v && i < n; i++) {
    uint32_t comp = v[2 * i], id = v[2 * i + 1];
    if (comp > 2 || !id || id >> 18 || g_nfirst[comp] >= 48) continue;
    g_first[comp][g_nfirst[comp]++] = id; k++;
  }
  return k;
}

__declspec(dllexport) void fl26_swiss_uecl(const uint32_t* clubs, int n)
{
  g_uecl_n = 0;
  for (int i = 0; clubs && i < n && i < 48; i++) g_uecl_list[g_uecl_n++] = clubs[i];
}

#define STAND_RVA  0xaf72b0
#define UIROOT_RVA 0xe3dc90
#define UICHILD_RVA 0xe5a790
#define UICHILD_COUNT_RVA 0xe5a7b0
static const unsigned char SIG_STAND[15] = {
  0,0,0, 0, 0,0, 0,0, 0,0, 0,0, 0,0,0 };
typedef uint64_t (*stand_fn)(void* self);
typedef void* (*uiroot_fn)(void* self);
typedef void* (*uichild_fn)(void* w, uint64_t i);
typedef unsigned (*uichild_count_fn)(void* w);
static unsigned child_count(void* widget)
{
  return widget ? ((uichild_count_fn)(uintptr_t)(g_base + UICHILD_COUNT_RVA))(widget) : 0;
}

static void* standings_list(void* self)
{
  void* root = ((uiroot_fn)(uintptr_t)(g_base + UIROOT_RVA))(self);
  return child_count(root) ? ((uichild_fn)(uintptr_t)(g_base + UICHILD_RVA))(root, 0) : NULL;
}
static void br_quadrangular_title(void* self, uint16_t reg);
unsigned char* g_tramp_stand = 0;
static int g_stand_said = 0;

static uint16_t g_gs_regs[72]; static int g_gs_n = 0; static DWORD g_gs_tick = 0;
static char g_gs_name[64];

typedef struct { uint32_t club; int rank, played, pts, wins, draws, losses, gf, ga, gd; } br_screen_row;
static br_screen_row br_group_rows[70][BRREG_GROUP_SIZE];
static unsigned char* br_group_view[70][3];
static const brreg_t* br_group_config;
static void br_compact_stakes(void* list,uint16_t reg,unsigned group,const br_screen_row* rows,unsigned count);
static uint32_t reg_comp(uint16_t reg);
#include "trfa_tabelas.h"
#include "trfa_chaves.h"
#include "interior_runtime.h"
#include "virada_swiss.h"
#include "simon_tabelas.h"
#include "tarija_virada.h"
#include "tarija_carreira.h"
#include "ofi_b_menu.h"
#include "copa_peru_menu.h"
#include "tradicion_menu.h"
#include "ascenso_ec_menu.h"
#include "apf_nacional_b_menu.h"
#include "promocional_menu.h"
#include "copa_chile_nacional_menu.h"
#include "chile_anfa_menu.h"
#include "copa_colombia_menu.h"
#include "colombia_ascenso_menu.h"
#include "primera_auf_menu.h"
#include "primera_nacional_menu.h"
#include "copa_auf_menu.h"
#include "col_c2_menu.h"
#include "col_c2_fases.h"
static uint16_t g_lph_std;
static int lph_groups_of(uint32_t comp, uint16_t* out, int cap);

static int brreg_ko_por_grupo(const brreg_t* cfg)
{
  if (!cfg->nphases) return 0;
  for (unsigned t = 0; t < cfg->phases[0].count; t++)
    for (int s = 0; s < 2; s++) {
      unsigned r = cfg->phases[0].ref[t][s];
      if (r < 0x1000u && (r & 0xffu) && (r >> 8) < (unsigned)cfg->ngroups) return 1;
    }
  return 0;
}
static int brreg_grupos_fechados(const brreg_t* cfg, uint32_t comp)
{
  if (cfg->active != BRREG_STATE && cfg->active != BRREG_TABLE) return 0;
  uint16_t lg[2];
  if (lph_groups_of(comp, lg, 2)) return 0;
  for (int k = 0; k < brreg_count; k++)
    if (brreg[k].league != cfg->league && brreg[k].ngroups > 1 && reg_comp(brreg[k].league) == comp) return 0;
  unsigned n = 0;
  for (int g = 0; g < cfg->ngroups; g++) n += cfg->group_sizes[g];
  unsigned char* rec = get_rec(cfg->league);
  const brgrid_t* plan = brreg_grid(cfg->league, n);
  if (!rec || rec_count(rec) != n || !plan || !plan->count) return 0;
  int grp[BRGRID_CLUBS];
  for (unsigned k = 0; k < n; k++) {
    grp[k] = -1;
    for (int g = 0; g < cfg->ngroups; g++)
      for (int j = 0; j < cfg->group_sizes[g]; j++) if (cfg->ids[g][j] == plan->ids[k]) grp[k] = g;
    if (grp[k] < 0) return 0;
  }
  int cruzado_ok = brreg_ko_por_grupo(cfg);
  for (unsigned i = 0; i < plan->count; i++)
    if (plan->pairs[i].home >= n || plan->pairs[i].away >= n ||
        (!cruzado_ok && grp[plan->pairs[i].home] != grp[plan->pairs[i].away])) return 0;
  return 1;
}
static const brreg_t* br_comp_groups(uint32_t comp)
{
  if (comp==TI_CID && ti_ativo() && br_reg_matches(TI_GRUPO,orc_cal_year(),NULL)) return &ti_menu;
  if (trfa_field(comp)) return &trfa_menu;
  if (col_c2_ativo(comp)) return &col_c2_menu;
  if (comp==TC_CID && tc_ativa()) return &tc_menu;
  if ((comp==218 || comp==219) && na_ativa()) return &na_menu;
  if (comp==234 && ur1_ativa() && br_reg_matches(UR1_GROUP,orc_cal_year(),NULL)) return &ur1_menu;
  if (comp==235 && ur2_ativa() && br_reg_matches(UR2_GROUP,orc_cal_year(),NULL)) return &ur2_menu;
  if (comp==442 && aucup_ativa() && br_reg_matches(AUCUP_G,orc_cal_year(),NULL)) return &aucup_menu;
  if (comp==226 && cotorneo_ativo() && (g_lph_std==COTORNEO_I || g_lph_std==COTORNEO_II))
    return cotorneo_menu+(g_lph_std==COTORNEO_II);
  if (comp==BETCUP_CID && betcup_ativa() && br_reg_matches(BETCUP_G,orc_cal_year(),NULL)) return &betcup_menu;
  if (comp==542 && anfa_ativa() && br_reg_matches(ANFA_B,orc_cal_year(),NULL)) return &anfa_menu;
  if (comp==CHCUP_CID && chcup_ativo() && br_reg_matches(chcup_grupos[0],orc_cal_year(),NULL)) return &chcup_menu;
  if (comp==PA_CID && pa_ativa()) return &pa_menu;
  if (comp==APF_NB_CID && apf_nb_ativa() && br_reg_matches(APF_NB_BASE,orc_cal_year(),NULL)) {
    apf_nb_menu.ngroups=br_reg_matches(APF_NB_OITO,orc_cal_year(),NULL)?5:4;
    return &apf_nb_menu;
  }
  if (comp==ASC_EC_CID && asc_ec_ativo() && br_reg_matches(ASC_EC_A,orc_cal_year(),NULL)) {
    int ano=orc_cal_year();
    asc_ec_menu.ngroups=br_reg_matches(ASC_EC_FINAL,ano,NULL)?13:br_reg_matches(ASC_EC_A+2,ano,NULL)?12:8;
    return &asc_ec_menu;
  }
  if (comp==CPERU_CID && cperu_ativo() && br_reg_matches(CPERU_REG,orc_cal_year(),NULL)) return &cperu_menu;
  if (comp==827 && ofib_ativo() && br_reg_matches(OFIB_GR1,orc_cal_year(),NULL)) return &ofib_menu;
  if (simon_field(comp,simon_national,6) && br_reg_matches(12717,orc_cal_year(),NULL)) return &simon_final_menu;
  if (simon_field(comp,simon_zones,18)) return &simon_menu;
  for (int k=0; k<brreg_count; k++) {
    const brreg_t* cfg=&brreg[k];
    if (cfg->ngroups<2 || reg_comp(cfg->league)!=comp || !brreg_in_year(cfg,orc_cal_year()) ||
        (cfg->active!=1 && !pc_config(cfg) && cfg->league!=344 && !brreg_grupos_fechados(cfg,comp))) continue;
    unsigned char* rec=get_rec(cfg->league);
    if (rec && rec_count(rec)) return cfg;
  }
  return NULL;
}

static int brreg_grupos_pelos_jogos(const brreg_t* cfg, int year, br_row_t groups[BRREG_GROUPS][BRREG_GROUP_SIZE])
{
  unsigned char* rec = get_rec(cfg->league);
  unsigned n = rec ? rec_count(rec) : 0, total = 0, raiz[32];
  for (int g = 0; g < cfg->ngroups; g++) total += cfg->group_sizes[g];
  if (!n || n != total || n > 32) return 0;
  const uint32_t* cl = rec_clubs(rec);
  for (unsigned i = 0; i < n; i++) raiz[i] = i;
  uint32_t cap = 0;
  const unsigned char* ms = br_matches(&cap);
  for (uint32_t k = 0; ms && k < cap; k++) {
    const unsigned char* m = ms + (size_t)k * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || *(const uint16_t*)(m + 4) != cfg->league || *(const uint16_t*)(m + 8) != year) continue;
    unsigned h = 0, a = 0;
    while (h < n && !same_club(cl[h], *(const uint32_t*)(m + 0x14))) h++;
    while (a < n && !same_club(cl[a], *(const uint32_t*)(m + 0x18))) a++;
    if (h == n || a == n) return 0;
    while (raiz[h] != h) h = raiz[h];
    while (raiz[a] != a) a = raiz[a];
    if (h < a) raiz[a] = h; else raiz[h] = a;
  }
  uint32_t usado = 0;
  for (int g = 0; g < cfg->ngroups; g++) {
    unsigned j = 0, c = 0;
    for (; j < n; j++) {
      if (raiz[j] != j || ((usado >> j) & 1)) continue;
      c = 0;
      for (unsigned i = 0; i < n; i++) { unsigned r = i; while (raiz[r] != r) r = raiz[r]; c += r == j; }
      if (c == cfg->group_sizes[g]) break;
    }
    if (j == n) return 0;
    usado |= 1u << j;
    c = 0;
    for (unsigned i = 0; i < n; i++) {
      unsigned r = i;
      while (raiz[r] != r) r = raiz[r];
      if (r == j) groups[g][c++] = (br_row_t){.club = cl[i], .pos = (int)i};
    }
    br_count(groups[g], (int)c, &cfg->league, 1, year, 0, 0, 0, 1);
    br_sort(groups[g], (int)c);
  }
  return (int)n;
}

static int br_make_group_view(const brreg_t* cfg)
{
  if (cfg==&ti_menu) return ti_menu_tabelas(orc_cal_year());
  if (cfg==&trfa_menu) return trfa_tables();
  if (cfg==&col_c2_menu) return col_c2_tabelas(orc_cal_year());
  if (cfg==&anfa_menu) return anfa_ve_tabelas();
  if (cfg==&betcup_menu) return betcup_tabelas();
  if (cfg==&aucup_menu) return aucup_menu_tabelas();
  if (cfg==&ur1_menu) return ur1_menu_tabelas();
  if (cfg==&na_menu) return na_menu_tabelas();
  if (cfg==&ur2_menu) return ur_auf_menu_tabelas(UR2_GROUP,7);
  if (cfg==cotorneo_menu || cfg==cotorneo_menu+1) return cotorneo_tabelas((unsigned)(cfg-cotorneo_menu));
  if (cfg==&chcup_menu) return chcup_ve_tabelas();
  if (cfg==&pa_menu) return pa_paginas(orc_cal_year());
  if (cfg==&apf_nb_menu) return apf_nb_paginas(orc_cal_year());
  if (cfg==&asc_ec_menu) return asc_ec_paginas(orc_cal_year());
  if (cfg==&cperu_menu) return cperu_classificacao();
  if (cfg==&tc_menu) return tc_tabelas();
  if (cfg==&ofib_menu) return ofib_tabelas();
  if (cfg==&simon_menu) return simon_tables(simon_zones,18);
  if (cfg==&simon_final_menu) return simon_tables(simon_national,6);
  br_row_t ranks[BRREG_GROUPS][BRREG_GROUP_SIZE], all[BRREG_GROUP_SIZE];
  unsigned total=0;
  for (int g=0; g<cfg->ngroups; g++) total+=cfg->group_sizes[g];
  unsigned char* rec=get_rec(cfg->league);
  if (total>BRREG_GROUP_SIZE || !rec || total!=rec_count(rec)) return 0;
  int got=ecl_config(cfg)?ecl_tabelas(cfg,orc_cal_year(),ranks,all,0):brreg_tables(cfg,orc_cal_year(),ranks,all);
  if (got!=(int)total && (co_config(cfg) || ch_config(cfg) || ven2_config(cfg)))
    got=brreg_grupos_pelos_jogos(cfg,orc_cal_year(),ranks);
  if (got!=(int)total) return 0;
  uint32_t seen=0;
  for (int g=0; g<cfg->ngroups; g++) {
    for (int i=0; i<cfg->group_sizes[g]; i++) {
      br_row_t r=ranks[g][i];
      unsigned slot=0;
      while (slot<total && !same_club(rec_clubs(rec)[slot],r.club)) slot++;
      if (slot==total || (seen & (1u<<slot))) return 0;
      seen |= 1u<<slot;
      int draws=r.pts-3*r.w;
      br_group_rows[g][i]=(br_screen_row){r.club,i+1,r.played,r.pts,r.w,draws,
                                          r.played-r.w-draws,r.gf,r.gf-r.gd,r.gd};
    }
    br_group_view[g][0]=(unsigned char*)br_group_rows[g];
    br_group_view[g][1]=br_group_view[g][2]=(unsigned char*)(br_group_rows[g]+cfg->group_sizes[g]);
  }
  return 1;
}
static const char* lpn_name(uint16_t reg);
#define STRASSIGN_RVA 0x402370
#define UIROWS_RVA 0xe419a0
typedef void (*uirows_fn)(void* self, uint64_t n, uint64_t list);
typedef void* (*sassign_fn)(void* str, const char* p, size_t n);
#define GNAME_RVA 0xaf53e0
static const unsigned char SIG_GNAME[15] = {
  0,0, 0,0,0,0, 0,0,0,0,0,0,0,0,0 };
typedef void* (*gname_fn)(void* self, void* out);
unsigned char* g_tramp_gname = 0;
static volatile int g_paging = 0;

void* gname_handler(void* self, void* out)
{
  void* r = ((gname_fn)(uintptr_t)g_tramp_gname)(self, out);
  unsigned char* str = (unsigned char*)out;
  if (g_paging == 2 && str && g_gs_name[0]) {
    ((sassign_fn)(uintptr_t)(g_base + STRASSIGN_RVA))(str, g_gs_name, strlen(g_gs_name));
    return r;
  }
  static const char NAME[] = "League Phase";
  if (g_paging && str && *(uint64_t*)(str + 0x18) == 15) {
    memcpy(str, NAME, sizeof NAME);
    *(uint64_t*)(str + 0x10) = sizeof NAME - 1;
  }
  return r;
}

static unsigned gs_pages(unsigned char* vb, size_t ngroups, unsigned nw)
{
  unsigned pages = 0;
  for (size_t gi = 0; gi < ngroups && pages < (br_group_config==&trfa_menu ? 245u : 64u); gi++) {
    unsigned char** in = (unsigned char**)(vb + gi * 24);
    size_t rows = in[0] && in[1] >= in[0] ? (size_t)(in[1] - in[0]) / 40 : 0;
    pages += rows > nw ? (unsigned)((rows + nw - 1) / nw) : 1;
  }
  unsigned max_pages=br_group_config==&trfa_menu ? 245u : 64u;
  return pages>max_pages ? max_pages : pages;
}

#define GCOUNT_RVA 0xaf6c60
typedef void (*gcount_fn)(void* self);
void gcount_handler(void* self)
{
  unsigned char* s = (unsigned char*)self;
  unsigned char* vb = *(unsigned char**)(s + 0xa0); unsigned char* ve = *(unsigned char**)(s + 0xa8);
  size_t ngroups = vb ? (size_t)(ve - vb) / 24 : 0;
  if (g_gs_n > 1 && ngroups == (size_t)g_gs_n && GetTickCount() - g_gs_tick < 3600000u) {
    unsigned nw = child_count(standings_list(self));
    if (nw) {
      unsigned pages = gs_pages(br_group_config ? (unsigned char*)br_group_view : vb, ngroups, nw);
      *(unsigned char**)(s + 0xa8) = vb + (size_t)pages * 24;
      ((gcount_fn)(uintptr_t)(g_base + GCOUNT_RVA))(self);
      *(unsigned char**)(s + 0xa8) = ve;
      return;
    }
  }
  ((gcount_fn)(uintptr_t)(g_base + GCOUNT_RVA))(self);
}
uint64_t stand_handler(void* self)
{
  unsigned char* s = (unsigned char*)self;
  void* list = standings_list(self);
  unsigned nw = child_count(list);
  uint32_t g = *(uint32_t*)(s + 0x90);
  unsigned char* vb = *(unsigned char**)(s + 0xa0); unsigned char* ve = *(unsigned char**)(s + 0xa8);
  size_t ngroups = vb && ve > vb ? (size_t)(ve - vb) / 24 : 0;

  if (!ngroups || !nw) return 0;

  if (g_gs_n > 1 && ngroups == (size_t)g_gs_n && GetTickCount() - g_gs_tick < 3600000u) {
    static unsigned char* fake[245][3];
    static uint8_t pg_grp[245], pg_part[245], pg_parts[245];
    unsigned pages = 0;
    for (size_t gi = 0; gi < ngroups && pages < (br_group_config==&trfa_menu ? 245u : 64u); gi++) {
      unsigned char** in = br_group_config ? br_group_view[gi] : (unsigned char**)(vb + gi * 24);
      size_t rows = in[0] && in[1] >= in[0] ? (size_t)(in[1] - in[0]) / 40 : 0;
      unsigned parts = rows > nw ? (unsigned)((rows + nw - 1) / nw) : 1;
      size_t per = rows ? (rows + parts - 1) / parts : 0;
      for (unsigned q = 0; q < parts && pages < (br_group_config==&trfa_menu ? 245u : 64u); q++) {
        size_t a = q * per, z = a + per; if (z > rows) z = rows; if (a > rows) a = rows;
        fake[pages][0] = in[0] + a * 40; fake[pages][1] = in[0] + z * 40; fake[pages][2] = fake[pages][1];
        pg_grp[pages] = (uint8_t)gi; pg_part[pages] = (uint8_t)q; pg_parts[pages] = (uint8_t)parts;
        pages++;
      }
    }
    *(uint32_t*)(s + 0x94) = pages;
    if (g >= pages) { g = 0; *(uint32_t*)(s + 0x90) = 0; }
    const char* nm = lpn_name(g_gs_regs[pg_grp[g]]);
    char group_label[32];
    if (br_group_config==&trfa_menu) nm=(trfa_menu.ngroups==TRFA27_ZONAS?trfa27_zonas:trfa_zones)[pg_grp[g]].name;
    else if (br_group_config==&col_c2_menu) {
      snprintf(group_label,sizeof group_label,"Grupo %u",1u+pg_grp[g]);nm=group_label;
    } else if (br_group_config==&simon_menu) nm=simon_zones[pg_grp[g]].name;
    else if (br_group_config==&simon_final_menu) nm=simon_national[pg_grp[g]].name;
    else if (br_group_config==&apf_nb_menu && pg_grp[g]==4) nm="Octogonal";
    else if (br_group_config==&asc_ec_menu) {
      unsigned p=pg_grp[g];
      if (p==12) nm="Cuadrangular Final";
      else {snprintf(group_label,sizeof group_label,p<8?"Hexagonal %c":"Clasificación %c",'A'+(p<8?p:p-8));nm=group_label;}
    } else if (br_group_config==&cperu_menu)
      nm=pg_grp[g]?"Tabla única · 26 a 50":"Tabla única · 1 a 25";
    else if (br_group_config) {
      snprintf(group_label,sizeof group_label,br_group_config==&ofib_menu?"Serie %c":(br_group_config==&pa_menu || br_group_config==&ti_menu)?"Zona %c":"Grupo %c",'A'+pg_grp[g]);
      nm=group_label;
    } else if (g_cq.ns>0 && g_gs_regs[pg_grp[g]]==g_cq.src[0] && ngroups==2) nm="Grupo A";
    if (pg_parts[g] > 1) snprintf(g_gs_name, sizeof g_gs_name, "%s (%u/%u)", nm, pg_part[g] + 1u, (unsigned)pg_parts[g]);
    else snprintf(g_gs_name, sizeof g_gs_name, "%s", nm);
    *(unsigned char**)(s + 0xa0) = (unsigned char*)fake; *(unsigned char**)(s + 0xa8) = (unsigned char*)(fake + pages);

    ((uirows_fn)(uintptr_t)(g_base + UIROWS_RVA))(self, (uint64_t)((fake[g][1] - fake[g][0]) / 40), 0);
    g_paging = 2;
    uint64_t r = ((stand_fn)(uintptr_t)g_tramp_stand)(self);
    g_paging = 0;
    br_quadrangular_title(self, g_gs_regs[pg_grp[g]]);
    if (br_group_config!=&trfa_menu && br_group_config!=&col_c2_menu) br_compact_stakes(list,g_gs_regs[pg_grp[g]],pg_grp[g],(const br_screen_row*)fake[g][0],
                      (unsigned)((fake[g][1]-fake[g][0])/sizeof(br_screen_row)));
    *(unsigned char**)(s + 0xa0) = vb; *(unsigned char**)(s + 0xa8) = ve;
    static int said = 0;
    if (said++ < 6) logf("fl26swiss: groups screen -- %u group(s) of ours in %u page(s) of %u rows; page %u: %s", (unsigned)ngroups,
                         pages, nw, g, g_gs_name);
    return r;
  }

  unsigned char** one = (unsigned char**)vb;
  size_t rows = (size_t)(one[1] - one[0]) / 40;
  if (ngroups == 1 && rows > nw) {
    unsigned pages = (unsigned)((rows + nw - 1) / nw);
    if (pages > 8) pages = 8;
    size_t per = (rows + pages - 1) / pages;
    *(uint32_t*)(s + 0x94) = pages;
    if (g >= pages) { g = 0; *(uint32_t*)(s + 0x90) = 0; }
    static unsigned char* fake[8][3];
    for (unsigned i = 0; i < pages; i++) {
      size_t a = i * per, z = a + per; if (z > rows) z = rows; if (a > rows) a = rows;
      fake[i][0] = one[0] + a * 40; fake[i][1] = one[0] + z * 40; fake[i][2] = fake[i][1];
    }
    *(unsigned char**)(s + 0xa0) = (unsigned char*)fake; *(unsigned char**)(s + 0xa8) = (unsigned char*)(fake + pages);
    g_paging = 1;
    uint64_t r = ((stand_fn)(uintptr_t)g_tramp_stand)(self);
    g_paging = 0;
    *(unsigned char**)(s + 0xa0) = vb; *(unsigned char**)(s + 0xa8) = ve;
    if (!g_stand_said) { g_stand_said = 1;
      logf("fl26swiss: standings screen has %u rows for a table of %u -- %u pages of %u (L1/R1)",
           nw, (unsigned)rows, pages, (unsigned)per); }
    return r;
  }

  if (g >= ngroups) { g = 0; *(uint32_t*)(s + 0x90) = 0; }
  unsigned char** inner = (unsigned char**)(vb + (size_t)g * 24);
  rows = (size_t)(inner[1] - inner[0]) / 40;
  if (rows <= nw) return ((stand_fn)(uintptr_t)g_tramp_stand)(self);
  unsigned char* keep = inner[1];
  inner[1] = inner[0] + (size_t)nw * 40;
  uint64_t r = ((stand_fn)(uintptr_t)g_tramp_stand)(self);
  inner[1] = keep;
  return r;
}

#define CURPH_RVA 0x150c3c0
#define PHFIN_RVA 0x1546c70
static const unsigned char SIG_CURPH[15] = {
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
typedef uint64_t (*curph_fn)(uint64_t comp, uint64_t flag, uint64_t flag2);
typedef char (*phfin_fn)(uint64_t id);
unsigned char* g_tramp_curph = 0;
static uint32_t g_curph_n = 0;
static unsigned char* find_rec(uint16_t id)
{
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  return blk ? (unsigned char*)((findrec_fn)(uintptr_t)(g_base + FINDREC_RVA))(blk, id) : 0;
}

static int libq_current(uint32_t comp)
{
  int best = -1, first = -1, year = lpre_year();
  static int seen_day[MAX_LPRE], seen_has[MAX_LPRE];
  int td = abs_day();

  for (int i = 0; i < g_nlpre; i++) {
    if (!g_lpre[i].alias) continue;

    if (comp) {
      unsigned char* mr = find_rec(g_lpre[i].reg);
      if (!mr || *(uint32_t*)(mr + 0x80) != comp) continue;
    }

    if (first < 0 ||
        season_ord(g_lpre[i].fill) < season_ord(g_lpre[first].fill))
      first = i;

    if (seen_day[i] != td + 1) {
      seen_day[i] = td + 1;
      seen_has[i] = lpre_matches(&g_lpre[i]) > 0;
    }

    if ((g_lpre[i].filled_year == year || seen_has[i]) &&
        (best < 0 ||
         season_ord(g_lpre[i].fill) > season_ord(g_lpre[best].fill)))
      best = i;
  }

  return best >= 0 ? best : first;
}
static void lph_unswap_old(void);
uint64_t curph_handler(uint64_t comp, uint64_t flag, uint64_t flag2)
{
  split_keys();
  lph_unswap_old();
  uint64_t r = ((curph_fn)(uintptr_t)g_tramp_curph)(comp, flag, flag2);
  for (int ci = 0; ci < 3; ci++) {
    const cup_t* c = &CUPS[ci];
    if (!cup_on(ci)) continue;
    unsigned char* lg = find_rec(c->league);
    if (!lg || *(uint32_t*)(lg + 0x80) != (uint32_t)comp) continue;
    const uint16_t order[3] = { c->league, c->po, c->ko };
    for (int k = 0; k < 3; k++) {
      if (!find_rec(order[k])) continue;
      if (((phfin_fn)(uintptr_t)(g_base + PHFIN_RVA))(order[k])) continue;
      if (order[k] != (uint16_t)r && g_curph_n++ < 8)
        logf("fl26swiss: %s is in phase %u, not %u (the format table's order)",
             c->name, (unsigned)order[k], (unsigned)(uint16_t)r);
      return (r & ~0xffffull) | order[k];
    }
    return r;
  }

  {
    int i = libq_current((uint32_t)comp);
    if (i >= 0) {
      unsigned char* mr = find_rec(g_lpre[i].reg);
      if (mr && *(uint32_t*)(mr + 0x80) == (uint32_t)comp) {
        uint16_t q = g_lpre[i].reg;
        if (q != (uint16_t)r && g_curph_n++ < 8)
          logf("fl26swiss: Libertadores qualifying (competition %u) is in phase %u, not %u",
               (unsigned)comp, (unsigned)q, (unsigned)(uint16_t)r);
        return (r & ~0xffffull) | q;
      }
    }
  }

  return r;
}

#define PHKIND_RVA 0x150af30
static const unsigned char SIG_PHKIND[15] = {
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
typedef uint64_t (*phkind_fn)(uint32_t* comp, uint64_t kind);
unsigned char* g_tramp_phkind = 0;
#define MENU_KO_RA  0x151f7c0
#define MENU_KO4_RA 0x151f7da
#define MENU_GRP_RA  0x151f78c
#define MENU_GRP2_RA 0x151fc11
#define PAGE_GRP_RA  0x1542354

#define LIBQ_MENU_LO      0x151e000
#define LIBQ_MENU_HI      0x1521000
#define LIBQ_PAGE_LIST_RA 0xc6b9dc
#define LIBQ_PAGE_DATA_RA 0x1542354

static int libq_f3_ready(void);
static int libq_redirect_live(void)
{
  int d = today();
  if (d < 0 || d >= 34) return 0;

  for (int i = 0; i < g_nlpre; i++)
    if (g_lpre[i].alias && g_lpre[i].feed8)
      return !libq_f3_ready();

  return 0;
}

static uint32_t g_kogrey_n = 0, g_roll_n = 0;

static uint16_t g_ci_native = 0xffff, g_ci_pick = 0xffff;
static uint32_t g_ci_native_comp = 0xffffffffu, g_ci_pick_comp = 0xffffffffu, g_ci_pick_n = 0;

static uint16_t g_mr_pick = 0xffff;
static uint32_t g_mr_pick_comp = 0xffffffffu, g_mr_pick_n = 0;
static int g_mr_pick_day = -1;

static int ci_of_comp(uint32_t comp)
{
  for (int ci = 0; ci < 3; ci++) {
    unsigned char* lg = find_rec(CUPS[ci].league);
    if (lg && *(uint32_t*)(lg + 0x80) == comp) return ci;
  }
  return -1;
}

static int kopo_window(int ci)
{
  int d = today();
  if (d < 0 || ci < 0 || ci > 2 || !cup_on(ci)) return 0;
  int ad = abs_day();
  if (g_po_day[ci] > -100000 && ad >= g_po_day[ci] && ad - g_po_day[ci] < 160) return 1;
  return d >= 28 && d < PO_MONTHS_BEFORE;
}

static int po_cup_of(uint16_t id)
{
  for (int ci = 0; ci < 3; ci++)
    if ((id & 0x3ff) == CUPS[ci].po && (id >> 10) <= 8) return ci;
  return -1;
}

static int q_rolling(uint16_t r)
{

  int p = -1, qa = q_added(r);
  for (int k = 0; k < NQ; k++) if (QCUPS[k].reg == r) p = k;
  if (p < 0 && qa >= 0 && (r >> 10) == 0) p = qa % NQ;
  if (p < 0 || !q_summer()) return -1;
  for (int st = 0; st < 3; st++) {
    int i = p + NQ * st;
    if (!q_reg(i) || !find_rec(q_reg(i))) continue;
    unsigned char* tie = find_rec(q_tie_of(i, 0));
    if (tie && rec_count(tie)) return i;
  }
  return -1;
}

static int native_group_stage(uint16_t r)
{
  if (r >= 1024) return 0;
  for (int ci = 0; ci < 3; ci++)
    if (r == CUPS[ci].league || r == CUPS[ci].row || r == CUPS[ci].po || r == CUPS[ci].ko) return 0;
  for (int k = 0; k < g_nccup; k++)
    if (r == g_ccup[k].reg || r == g_ccup[k].ko) return 0;
  return get_rec((uint16_t)(r + 1024)) != 0;
}

static int libq_item_live(uint16_t q)
{
  if (q == CONM_LIBQ_REG) {
    unsigned char* t = find_rec((uint16_t)(CONM_LIBQ_REG + 1024));
    return t && rec_count(t) == 2;
  }
  int tk = -1, li = lpre_of(q, &tk);
  if (li < 0 || tk >= 0 || !g_lpre[li].alias) return 0;

  int d = today();
  if (d < 0 || d < g_lpre[li].fill) return 0;
  unsigned char* t = find_rec(lpre_tie(&g_lpre[li], 0));
  return t && rec_count(t) == 2;
}

static int libq_any_live(void)
{
  if (libq_item_live(CONM_LIBQ_REG)) return 1;
  for (int li = 0; li < g_nlpre; li++)
    if (g_lpre[li].alias && libq_item_live(g_lpre[li].reg)) return 1;
  return 0;
}
static int libq_page_phases(uint16_t* order);

static int libq_item_want(void)
{
  int feed = 0;
  for (int i = 0; i < g_nlpre; i++)
    if (g_lpre[i].alias && g_lpre[i].feed8) feed = 1;
  if (!feed) return -1;
  int d = today();
  if (d < 0) return libq_any_live() ? 1 : -1;
  uint16_t order[MAX_LPRE + 1];
  if (libq_page_phases(order) > 0) return 1;

  return d >= 182 ? (libq_any_live() ? 1 : -1) : 0;
}
#define KCPG_KO_RA 0xaf9887
static uint32_t kc_comp(void);
static int kc_is_comp(uint32_t c);
static int g_cp;
static int cp_of_comp(uint32_t c);
static uint16_t cp_main(int cp);
#define STATS_PH_RA 0xc6b9dc
static uint64_t phkind_core(uint32_t* comp, uint64_t kind, uintptr_t ra, uint64_t* inner);

#define LPH_MENU_MAX 13
#define LPH_MAX 640
#define CP_CC_BASE 200
#ifndef CP_BR_BASE
#define CP_BR_BASE (CP_CC_BASE + MAX_CCUP)
#endif

static int br_cp_reg(int cp);
static int br_cp_of(uint16_t reg);
static int br_cp_entries(int cp, uint16_t* reg, uint8_t* kind, uint8_t* round, int max);
#define PPO_TEXT 0x3a2ffe1u
#define PLO_TEXT 0x3a2ffe2u
#define GRB_TEXT 0x3a2ffe3u
#define GRA_TEXT 0x3a2ffe4u
typedef struct { uint16_t host, reg; uint8_t text; } lph_t;
static lph_t g_lph[LPH_MAX]; static int g_nlph = 0;

#define LPN_MAX 640
#define LPN_TEXT0 0x3a2fd00u
_Static_assert(LPN_TEXT0 + LPN_MAX <= PPO_TEXT, "phase label capacity");
typedef struct { uint16_t reg; char name[48]; } lpn_t;
static lpn_t g_lpn[LPN_MAX]; static int g_nlpn = 0;
static uint32_t lpn_text(uint16_t reg)
{
  for (int k = 0; k < g_nlpn; k++) if (g_lpn[k].reg == reg) return LPN_TEXT0 + (uint32_t)k;
  return 0;
}
__declspec(dllexport) int fl26_swiss_lphase_name(uint32_t reg, const char* name)
{
  if (!reg || reg > 0xffff || !name || !*name) return g_nlpn;
  int k = 0;
  while (k < g_nlpn && g_lpn[k].reg != reg) k++;
  if (k == LPN_MAX) return g_nlpn;
  g_lpn[k].reg = (uint16_t)reg;
  snprintf(g_lpn[k].name, sizeof g_lpn[k].name, "%s", name);
  if (k == g_nlpn) g_nlpn++;
  return g_nlpn;
}
static void* g_lph_vec = 0;
static uint32_t g_lph_comp = 0xffffffffu;
static int g_lph_n = 0, g_lph_cp[32], g_lph_pk[32];
static uint16_t g_lph_sreg[32];
static int g_lph_pick = -1;
static uint16_t g_lph_std = 0xffff;
__declspec(dllexport) int fl26_swiss_lphase(const uint32_t* v, int n)
{
  g_nlph = 0;
  for (int i = 0; v && i + 2 < n && g_nlph < LPH_MAX; i += 3) {
    if (!v[i] || !v[i + 1] || v[i] > 0xffff || v[i + 1] > 0xffff) continue;
    g_lph[g_nlph].host = (uint16_t)v[i]; g_lph[g_nlph].reg = (uint16_t)v[i + 1]; g_lph[g_nlph].text = (uint8_t)v[i + 2];
    g_nlph++;
  }

  for (int a = 1; a < g_nlph; a++)
    for (int b = a; b > 0 && g_lph[b].text == 3 && g_lph[b - 1].text != 3; b--) { lph_t t = g_lph[b]; g_lph[b] = g_lph[b - 1]; g_lph[b - 1] = t; }
  logf("fl26swiss: lphase -- %d phase(s) of a league shown in its own menu", g_nlph);
  return g_nlph;
}

static uint32_t reg_comp(uint16_t reg);
#define ACTPH_RVA 0x150c230
static const unsigned char SIG_ACTPH[15] = { 0,0,0,0,0, 0,0,0,0,0, 0,0,0,0,0 };
typedef uint64_t (*actph_fn)(uint64_t, uint64_t, uint64_t, uint64_t);
unsigned char* g_tramp_actph = 0;
static DWORD g_lph_std_tick = 0;
uint64_t actph_handler(uint64_t comp, uint64_t a, uint64_t b, uint64_t c)
{
  uint64_t r = ((actph_fn)(uintptr_t)g_tramp_actph)(comp, a, b, c);
  uintptr_t ra = (uintptr_t)__builtin_return_address(0);
  if (g_lph_std != 0xffff && (uint32_t)comp == g_lph_comp && GetTickCount() - g_lph_std_tick < 60000)
    for (int i = 0; i < g_nlph; i++)
      if (g_lph[i].reg == g_lph_std && (uint16_t)r == g_lph[i].host) {
        static int said = 0;
        if (said++ < 12) logf("fl26swiss: lphase -- comp %u: the group item's table, reg %u for %u (from %llx)", (unsigned)comp,
                              (unsigned)g_lph_std, (unsigned)(uint16_t)r, (unsigned long long)(ra - g_base + 0x140000000ull));
        return (r & ~0xffffull) | g_lph_std;
      }
  return r;
}

#define TBL_BODY_RVA 0x158b6f0
static int g_tbl_said = 0;
uint64_t tbl_handler(uint64_t id)
{
  uintptr_t ra = (uintptr_t)__builtin_return_address(0);
  if (g_lph_std != 0xffff && GetTickCount() - g_lph_std_tick < 60000 && ra >= g_base && ra < g_base + 0x4000000)
    for (int i = 0; i < g_nlph; i++)
      if (g_lph[i].reg == g_lph_std && (uint16_t)id == g_lph[i].host) {
        if (g_tbl_said++ < 12) logf("fl26swiss: lphase -- table of %u asked from %llx: the group's, %u", (unsigned)(uint16_t)id,
                                    (unsigned long long)(ra - g_base + 0x140000000ull), (unsigned)g_lph_std);
        id = (id & ~0xffffull) | g_lph_std;
        break;
      }
  return (uint64_t)(uintptr_t)((table_fn)(uintptr_t)(g_base + TBL_BODY_RVA))(id);
}
static int tbl_install(uint64_t exe_base)
{
  unsigned char* th = (unsigned char*)(uintptr_t)(exe_base + TABLE_RVA);
  if (th[0] != 0xe9 || (uint64_t)(uintptr_t)(th + 5) + *(int32_t*)(th + 1) != exe_base + TBL_BODY_RVA) return 2;
  unsigned char* st = 0;
  for (uint64_t k = 1; k < 512 && !st; k++) {
    uint64_t want = (exe_base - k * 0x100000ull) & ~0xffffull;
    st = (unsigned char*)VirtualAlloc((void*)(uintptr_t)want, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  }
  if (!st) return 3;
  int64_t rel = (int64_t)(uintptr_t)st - (int64_t)(uintptr_t)(th + 5);
  if (rel > 0x7fffffffll || rel < -0x80000000ll) return 4;

  st[0] = 0x48; st[1] = 0xb8; *(uint64_t*)(st + 2) = (uint64_t)(uintptr_t)tbl_handler; st[10] = 0xff; st[11] = 0xe0;
  DWORD old;
  if (!VirtualProtect(th, 5, PAGE_EXECUTE_READWRITE, &old)) return 5;
  *(int32_t*)(th + 1) = (int32_t)rel;
  VirtualProtect(th, 5, old, &old);
  FlushInstructionCache(GetCurrentProcess(), th, 5);
  return 0;
}

static unsigned char *g_sw_a = 0, *g_sw_b = 0;
static uint32_t g_sw_ca = 0, g_sw_cb = 0;
static DWORD g_sw_tick = 0;
static int g_sw_day = -1;
static void lph_unswap(const char* why)
{
  if (!g_sw_a) return;
  *(uint32_t*)(g_sw_a + 0x80) = g_sw_ca; *(uint32_t*)(g_sw_b + 0x80) = g_sw_cb;
  g_sw_a = g_sw_b = 0;
  static int said = 0;
  if (said++ < 12) logf("fl26swiss: lphase -- group records put back (%s)", why);
}
static void lph_swap(uint16_t host, uint16_t grp)
{
  lph_unswap("another group item");
  unsigned char* a = find_rec(host);
  unsigned char* b = find_rec(grp);
  if (!a || !b) return;
  g_sw_a = a; g_sw_b = b; g_sw_ca = *(uint32_t*)(a + 0x80); g_sw_cb = *(uint32_t*)(b + 0x80); g_sw_tick = GetTickCount(); g_sw_day = abs_day();
  *(uint32_t*)(a + 0x80) = g_sw_cb; *(uint32_t*)(b + 0x80) = g_sw_ca;
  static int said = 0;
  if (said++ < 12) logf("fl26swiss: lphase -- group item: reg %u shown as competition %u's league (reg %u aside)", (unsigned)grp,
                        (unsigned)g_sw_ca, (unsigned)host);
}
static void lph_unswap_old(void) { if (g_sw_a && GetTickCount() - g_sw_tick > 120000) lph_unswap("two minutes"); }
static void lph_unswap_day(void) { if (g_sw_a && abs_day() != g_sw_day) lph_unswap("a new day"); }
static uint64_t phkind_layer(uint32_t* comp, uint64_t kind, uintptr_t ra, uint64_t* inner)
{
  lph_unswap_old();
  uint64_t r = phkind_core(comp, kind, ra, inner);
  if (!comp) return r;

  if (kind == 0 && ra == g_base + PAGE_GRP_RA && g_lph_pick >= 0 && *comp == g_lph_comp) {
    g_cp = g_lph_pick;
    static int said_lp = 0;
    if (said_lp++ < 12)
      logf("fl26swiss: lphase -- comp %u: the picked play-off's pages (cup %d, reg %u)", *comp, g_cp, (unsigned)cp_main(g_cp));
    return (r & ~0xffffull) | cp_main(g_cp);
  }

  if (ra == g_base + STATS_PH_RA && kind == 2 && (uint16_t)r == 0xffff)
    for (int i = 0; i < g_nlph; i++)
      if (g_lph[i].text == 3 && reg_comp(g_lph[i].host) == *comp && find_rec(g_lph[i].reg)) {
        static int said_gs = 0;
        if (said_gs++ < 6) logf("fl26swiss: lphase -- scorers of comp %u: group league %u added", *comp, (unsigned)g_lph[i].reg);
        return (r & ~0xffffull) | g_lph[i].reg;
      }

  if (((kind == 0 && (ra == g_base + PAGE_GRP_RA || ra == g_base + LIBQ_PAGE_LIST_RA)) || (kind == 3 && ra == g_base + KCPG_KO_RA))) {
    int cp = cp_of_comp(*comp);
    if (cp >= 0) {
      uint16_t mr = cp_main(cp);
      g_cp = cp;
      static int said_kc = 0;
      if ((uint16_t)r != mr && said_kc++ < 8)
        logf("fl26swiss: Competition Info -- cup %d phase kind %u from %llx: the game said %u, %u given", cp, (unsigned)kind,
             (unsigned long long)(ra - g_base + 0x140000000ull), (unsigned)(uint16_t)r, (unsigned)mr);
      return (r & ~0xffffull) | mr;
    }
  }
  if (ra == g_base + MENU_GRP_RA) { g_ci_native = (uint16_t)r; g_ci_native_comp = *comp; }

  if (ra == g_base + PAGE_GRP_RA && g_ci_pick != 0xffff && *comp == g_ci_pick_comp && find_rec(g_ci_pick)) {
    if (g_ci_pick_n++ < 12)
      logf("fl26swiss: Competition Info -- page shows regulation %u (picked item; the game answered %u)",
           (unsigned)g_ci_pick, (unsigned)(uint16_t)r);
    return (r & ~0xffffull) | g_ci_pick;
  }

  if (ra == g_base + PAGE_GRP_RA && g_mr_pick != 0xffff && *comp == g_mr_pick_comp
      && today() == g_mr_pick_day && find_rec(g_mr_pick)) {
    if (g_mr_pick_n++ < 12)
      logf("fl26swiss: Match Results -- page shows regulation %u (the round played; the game answered %u)",
           (unsigned)g_mr_pick, (unsigned)(uint16_t)r);
    return (r & ~0xffffull) | g_mr_pick;
  }
  return r;
}

static int sw_phkind_site(uintptr_t ra)
{
  return (ra >= g_base + LIBQ_MENU_LO && ra < g_base + LIBQ_MENU_HI)
      || ra == g_base + PAGE_GRP_RA || ra == g_base + LIBQ_PAGE_LIST_RA;
}
uint64_t phkind_handler(uint32_t* comp, uint64_t kind)
{
  uintptr_t ra = (uintptr_t)__builtin_return_address(0);
  uint64_t inner = 0, r = phkind_layer(comp, kind, ra, &inner);
  if (r == inner && sw_phkind_site(ra))
    __attribute__((musttail)) return ((phkind_fn)(uintptr_t)g_tramp_phkind)(comp, kind);
  return r;
}
static uint64_t phkind_core(uint32_t* comp, uint64_t kind, uintptr_t ra, uint64_t* inner)
{
  uint64_t r = ((phkind_fn)(uintptr_t)g_tramp_phkind)(comp, kind);
  *inner = r;

  if (comp && (uint16_t)r != 0xffff) {
    int tk = -1;
    int li = lpre_of((uint16_t)r, &tk);

    if (li >= 0 && g_lpre[li].alias && tk < 0) {
      int cur = libq_current(*comp);
      if (cur >= 0 && g_lpre[cur].reg != (uint16_t)r)
        return (r & ~0xffffull) | g_lpre[cur].reg;
    }
  }

  if (comp && *comp == CONM_LIB_CID &&
      (uint16_t)r == CONM_LIBQ_REG &&
      libq_redirect_live()) {
    int i = libq_current(0);
    int ui = (ra >= g_base + LIBQ_MENU_LO && ra < g_base + LIBQ_MENU_HI)
          || ra == g_base + LIBQ_PAGE_LIST_RA
          || ra == g_base + LIBQ_PAGE_DATA_RA;

    static uintptr_t seen[16];
    static int nseen = 0;
    int known = 0;

    for (int q = 0; q < nseen; q++)
      if (seen[q] == ra) known = 1;

    if (!known && nseen < 16) {
      seen[nseen++] = ra;
      logf("fl26swiss: Libertadores -- reg 8 asked (kind %u) from %llx: %s",
           (unsigned)kind,
           (unsigned long long)(ra - g_base + 0x140000000ull),
           ui && i >= 0 ? "shown as the qualifying phase being played" : "left as it is");
    }

    if (ui && i >= 0)
      return (r & ~0xffffull) | g_lpre[i].reg;
  }

  if (comp && (uint16_t)r != 0xffff &&
      ((kind == 3 && ra == g_base + MENU_KO_RA) || (kind == 4 && ra == g_base + MENU_KO4_RA))) {
    uint64_t cur = ((curph_fn)(uintptr_t)(g_base + CURPH_RVA))(*comp, 1, 0);
    if ((uint16_t)cur != (uint16_t)r) {
      if (g_kogrey_n++ < 8)
        logf("fl26swiss: Knockout Phase greyed for comp %u (knockout %u, current phase %u)",
             *comp, (unsigned)(uint16_t)r, (unsigned)(uint16_t)cur);
      return r | 0xffff;
    }
    return r;
  }

  if (comp && (ra == g_base + MENU_GRP_RA || ra == g_base + MENU_GRP2_RA) && (uint16_t)r != 0xffff) {
    for (int k = 0; k < g_nccup; k++) {
      const ccup_t* c = &g_ccup[k];
      if (!c->groups || (uint16_t)r != c->reg) continue;
      for (int g = 0; g < c->groups; g++) {
        uint16_t id = ccup_rep(c, g);
        unsigned char* rec = get_rec(id);
        unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(id);
        unsigned n = rec ? rec_count(rec) : 0, rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
        if (n >= 2 && rows == n) continue;
        static int said_grp = 0;
        if (said_grp++ < 8)
          logf("fl26swiss: Competition Info -- Group stage of cup %u greyed: group %c has %u clubs, a table of %u rows",
               (unsigned)c->reg, 'A' + g, n, rows);
        return r | 0xffff;
      }
    }
  }

  if (comp && (ra == g_base + MENU_GRP_RA || ra == g_base + MENU_GRP2_RA) && (uint16_t)r != 0xffff
      && native_group_stage((uint16_t)r)) {
    uint16_t reg = (uint16_t)r;
    for (int g = 0; g < 16; g++) {
      uint16_t id = (uint16_t)(reg + 1024 * (g + 1));
      unsigned char* rec = get_rec(id);
      if (!rec) break;
      unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(id);
      unsigned rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
      static int said_native = 0;
      if (said_native < 40) {
        said_native++;
        logf("fl26swiss: Competition Info -- comp %u Group stage, reg %u group %c: %u clubs, a table of %u rows (%s)",
             *comp, (unsigned)reg, 'A' + g, rec_count(rec), rows, t ? "found" : "none");
      }

      if (rows >= 2 && rec_count(rec) >= 2) continue;
      static int said_ngrp = 0;
      if (said_ngrp++ < 8)
        logf("fl26swiss: Competition Info -- Group stage of reg %u greyed: group %c has %u clubs, a table of %u rows",
             (unsigned)reg, 'A' + g, rec_count(rec), rows);
      return r | 0xffff;
    }
  }

  if (comp && (ra == g_base + MENU_GRP_RA || ra == g_base + MENU_GRP2_RA || ra == g_base + PAGE_GRP_RA)
      && (uint16_t)r != 0xffff) {
    static int asked = 0;
    if (asked < 6 && q_summer()) {
      asked++;
      logf("fl26swiss: Competition Info -- site %s asks kind %u, the game answers regulation %u",
           ra == g_base + MENU_GRP_RA ? "item" : ra == g_base + MENU_GRP2_RA ? "enable" : "page",
           (unsigned)kind, (unsigned)(uint16_t)r);
    }

    int i = ra == g_base + MENU_GRP_RA ? q_rolling((uint16_t)r) : -1;
    if (i >= 0) {
      if (g_roll_n++ < 12)
        logf("fl26swiss: Competition Info -- %s item shown under its play-off item (regulation %u)",
             QNAME(i), (unsigned)q_reg(i));
      return (r & ~0xffffull) | q_reg(i);
    }
    if (ra == g_base + MENU_GRP2_RA && q_summer()) {
      for (int ci = 0; ci < 3; ci++) {
        const cup_t* c = &CUPS[ci];
        if ((uint16_t)r != c->po) continue;
        unsigned char* tie = find_rec(tie_id(c, 0)), *po = find_rec(c->po), *r2 = find_rec(CUPS[0].po);
        if (!tie || !rec_count(tie)) {
          static int said_grey = 0;
          if (said_grey++ < 6) logf("fl26swiss: Competition Info -- %s Play-offs greyed: not drawn yet", c->name);
          return r | 0xffff;
        }

        if (!(po && ((*(uint32_t*)(po + 0x304) >> 8) & 1)) && r2 && ((*(uint32_t*)(r2 + 0x304) >> 8) & 1))
          return (r & ~0xffffull) | CUPS[0].po;
        return r;
      }
    }
  }
  if (comp && kind == 0 && (ra == g_base + MENU_GRP_RA || ra == g_base + MENU_GRP2_RA)) {
    for (int ci = 1; ci < 3; ci++) {
      const cup_t* c = &CUPS[ci];
      if ((uint16_t)r != c->po) continue;
      unsigned char* po = find_rec(c->po);
      if (!po || !((*(uint32_t*)(po + 0x304) >> 8) & 1)) return r | 0xffff;
    }

    if ((uint16_t)r == CUPS[0].po) {
      unsigned char* tie = find_rec(tie_id(&CUPS[0], 0));
      if (!tie || !rec_count(tie)) return r | 0xffff;
    }
  }
  return r;
}

#define LP_TEXT    0x3a2fff1u
#define QR3_TEXT   0x3a2fff2u
#define QR2_TEXT   0x3a2fff3u
#define KOPO_TEXT  0x3a2fff4u
#define SUD1_TEXT  0x3a2fff5u
#define KCI_TEXT   0x3a2fff6u
#define KCE_TEXT   0x3a2fff7u
#define KCT_TEXT   0x3a2fff8u
static uint16_t g_sud1_reg = 0xffff;
#define TXTGET_RVA 0x14996f0
static const unsigned char SIG_TXTGET[14] = {
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
typedef const char* (*txtget_fn)(void* table, uint64_t index);
unsigned char* g_tramp_txtget = 0;
const char* txtget_handler(void* table, uint64_t index)
{
  if ((uint16_t)index == (uint16_t)LP_TEXT) return "League Phase";
  if ((uint16_t)index == (uint16_t)QR3_TEXT) return "3rd Qualifying Round";
  if ((uint16_t)index == (uint16_t)QR2_TEXT) return "2nd Qualifying Round";
  if ((uint16_t)index == (uint16_t)KOPO_TEXT) return "Knockout round play-offs";
  if ((uint16_t)index == (uint16_t)SUD1_TEXT) return "Primeira fase";
  if ((uint16_t)index == (uint16_t)KCI_TEXT) return "Fase inicial";
  if ((uint16_t)index == (uint16_t)KCE_TEXT) return "Fase eliminat\xc3\xb3ria";
  if ((uint16_t)index == (uint16_t)KCT_TEXT) return "Time do torneio";
  if ((uint16_t)index == (uint16_t)PPO_TEXT) return "Playoff de acesso";
  if ((uint16_t)index == (uint16_t)PLO_TEXT) return "Playoffs";
  if ((uint16_t)index == (uint16_t)GRB_TEXT) return "Grupo B";
  if ((uint16_t)index == (uint16_t)GRA_TEXT) return "Grupo A";
  if ((uint16_t)index >= (uint16_t)LPN_TEXT0 && (uint16_t)index < (uint16_t)(LPN_TEXT0 + (uint32_t)g_nlpn))
    return g_lpn[(uint16_t)index - (uint16_t)LPN_TEXT0].name;
  return ((txtget_fn)(uintptr_t)g_tramp_txtget)(table, index);
}

#define PHNAME_RVA 0x14cb830
#define PHREC_RVA  0x14fdbc0
#define MENU_NAME_RA 0x151f7a2
static const unsigned char SIG_PHNAME[17] = {
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
typedef char (*phrec_fn)(uint64_t reg, unsigned char* out);
unsigned char* g_tramp_phname = 0;
uint64_t phname_handler(uint64_t reg)
{
  unsigned char rec[0x200];
  phrec_fn get = (phrec_fn)(uintptr_t)(g_base + PHREC_RVA);
  for (int ci = 0; ci < 3 && g_tramp_txtget; ci++)
    if (cup_on(ci) && ((uint16_t)reg == CUPS[ci].league || (uint16_t)reg == CUPS[ci].row)) return LP_TEXT;

  if (libq_alias_stage((uint16_t)reg)) {
    unsigned char qrec[0x200];
    if (get(CONM_LIBQ_REG, qrec)) return *(uint32_t*)(qrec + 0x40);
  }

  int qa = q_added((uint16_t)reg);
  if (qa >= 0 && g_tramp_txtget) {
    static int said = 0;
    if (said < 4) { said++; logf("fl26swiss: phase name -- regulation %u named %s qualifying round (asked from %llx)",
                                 (unsigned)(uint16_t)reg, qa / NQ == 1 ? "3rd" : "2nd",
                                 (unsigned long long)((uintptr_t)__builtin_return_address(0) - g_base + 0x140000000ull)); }
    return qa / NQ == 1 ? QR3_TEXT : QR2_TEXT;
  }

  int pc = po_cup_of((uint16_t)reg);
  if (pc >= 0 && g_tramp_txtget && kopo_window(pc)) {
    static int said_ko = 0;
    if (said_ko < 4) { said_ko++; logf("fl26swiss: phase name -- regulation %u named Knockout round play-offs (%s)",
                                       (unsigned)(uint16_t)reg, CUPS[pc].name); }
    return KOPO_TEXT;
  }
  if ((uint16_t)reg == g_sud1_reg) return SUD1_TEXT;
  if (get(reg & 0xffff, rec)) return *(uint32_t*)(rec + 0x40);
  if ((uintptr_t)__builtin_return_address(0) == g_base + MENU_NAME_RA &&
      ((uint16_t)reg == CUPS[1].po || (uint16_t)reg == CUPS[2].po || q_added((uint16_t)reg) >= 0
       || lpre_of((uint16_t)reg, &(int){0}) >= 0) && get(CUPS[0].po, rec))
    return *(uint32_t*)(rec + 0x40);
  return 0xffffffffull;
}

#define GSTAGE_RVA 0x151be10
static const unsigned char SIG_GSTAGE[19] = {
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
  0, 0, 0, 0, 0, 0, 0, 0, 0 };
typedef uint64_t (*gstage_fn)(uint32_t* comp);
unsigned char* g_tramp_gstage = 0;
static uint32_t g_gstage_n = 0;
uint64_t gstage_handler(uint32_t* comp)
{
  uint64_t r = ((gstage_fn)(uintptr_t)g_tramp_gstage)(comp);
  if (!comp) return r;

  for (int ci = 0; ci < 3; ci++) {
    const cup_t* c = &CUPS[ci];
    if (!cup_on(ci)) continue;
    unsigned char* lg = find_rec(c->league);
    if (!lg || *(uint32_t*)(lg + 0x80) != *comp) continue;
    uint64_t on = (*(uint32_t*)(lg + 0x304) >> 8) & 1;

    if (!on && rec_count(lg) >= 24) {
      unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(c->row);
      uint32_t rows = t ? *(uint32_t*)(t + 0x3c0) : 0;
      if (rows >= 24 && rows <= 48) on = 1;
    } else if (on) {

      unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(c->row);
      if (!t || *(uint32_t*)(t + 0x3c0) < 2) {
        static int said_none = 0;
        if (said_none++ < 3) logf("fl26swiss: %s Group stage item greyed: the league phase has no table", c->name);
        on = 0;
      }
    }
    if ((r & 0xff) != on && g_gstage_n++ < 8)
      logf("fl26swiss: %s Group stage item %s (league phase %u)", c->name, on ? "enabled" : "disabled",
           (unsigned)c->league);
    return (r & ~0xffull) | on;
  }
  return r;
}

#define LIBQ_TLIST_RVA   0x1541480
#define LIBQ_TLIST_RA    0x154236f
#define LIBQ_KOBUILD_RVA 0xcaad90

static uint32_t libq_selcomp_off(void)
{
  const unsigned char* p = (const unsigned char*)(uintptr_t)(g_base + 0xa9ac07);
  return g_base && p[0] == 0 /* offline */ && p[1] == 0 /* offline */ ? fl26_layout_u32(g_base, 0xa9ac09) : 0x1787b5cu;
}
#define LIBQ_SELCOMP_OFF libq_selcomp_off()

static const unsigned char SIG_LIBQ_TLIST[16] = {
  0, 0, 0, 0, 0, 0, 0, 0,
  0, 0, 0, 0, 0, 0, 0, 0
};
static const unsigned char SIG_LIBQ_KOBUILD[16] = {
  0, 0, 0, 0, 0, 0, 0, 0,
  0, 0, 0, 0, 0, 0, 0, 0
};

typedef void (*libq_tlist_fn)(uint64_t phase, void* out);
typedef void (*libq_kobuild_fn)(void* page);

static unsigned char* g_tramp_libq_tlist = 0;
static unsigned char* g_tramp_libq_kobuild = 0;
static uint16_t g_libq_tlist_only = 0;
static int g_libq_tlist_hit = 0;

static int libq_f3_ready(void)
{
  int feed = -1;

  for (int i = 0; i < g_nlpre; i++)
    if (g_lpre[i].alias && g_lpre[i].feed8) {
      feed = i;
      break;
    }

  if (feed < 0) return 0;

  uint32_t win[LPRE_TIES];
  if (!libq_decided(&g_lpre[feed], win)) return 0;

  for (int k = 0; k < 4; k++) {
    unsigned char* r =
        find_rec((uint16_t)(CONM_LIBQ_REG + 1024 * (k + 1)));

    if (!r || rec_count(r) != 2) return 0;

    for (int side = 0; side < 2; side++) {
      uint32_t c = rec_clubs(r)[side];
      int found = 0;

      for (int j = 0; j < 8; j++)
        if (same_club(c, win[j])) {
          found = 1;
          break;
        }

      if (!found) return 0;
    }
  }

  return 1;
}

static int libq_page_phases(uint16_t* order)
{
  int feed = -1, year = lpre_year(), d = today(), n = 0;

  for (int i = 0; i < g_nlpre; i++)
    if (g_lpre[i].alias && g_lpre[i].feed8)
      feed = i;

  if (feed < 0 || d < 0) return 0;

  for (int i = 0; i < g_nlpre; i++) {
    if (!g_lpre[i].alias || d < g_lpre[i].fill ||
        (g_lpre[i].filled_year != year &&
         lpre_matches(&g_lpre[i]) <= 0))
      continue;

    int at = n, tk = -1;

    while (at > 0) {
      int pi = lpre_of(order[at - 1], &tk);
      if (pi < 0 ||
          season_ord(g_lpre[pi].fill) <= season_ord(g_lpre[i].fill))
        break;
      at--;
    }

    memmove(order + at + 1, order + at,
            (size_t)(n - at) * sizeof(*order));
    order[at] = g_lpre[i].reg;
    n++;
  }

  if (n && (libq_f3_ready() || d >= 34))
    order[n++] = CONM_LIBQ_REG;

  return n;
}

#define KCPG_FIX_THUNK 0x1579da0
#define KCPG_FIX_RA    0xaf8acd
#define KCPG_GROW_RVA  0x0ba63c0
#define KCPG_MAX       64
typedef void (*kcpg_grow_fn)(void* vec, uint64_t n);
static struct { int on, n, next; uint8_t kind[KCPG_MAX], round[KCPG_MAX], slots[KCPG_MAX]; uint16_t reg[KCPG_MAX];
                const unsigned char* start; } g_kcpg;

static int g_kc_menu_live = 0, g_kc_pick = 0;

static int br_results_record = -1, br_results_count = 0;
#define KCPG_MAXR 32
static uint32_t kc_comp(void)
{
  unsigned char* r = g_kc.reg ? find_rec(g_kc.reg) : 0;
  if (!r) r = g_kc.reg ? get_rec(g_kc.reg) : 0;
  return r ? *(uint32_t*)(r + 0x80) : 0xffffffffu;
}

static int kc_is_comp(uint32_t c)
{
  if (!g_kc.on || !g_kc.reg) return 0;
  uint32_t mine = kc_comp();
  int yes = c == mine;
  if (!yes) {
    unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
    unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
    typedef uint64_t (*kc_act_fn)(uint64_t, uint64_t, uint64_t, uint64_t);
    if (blk && (uint16_t)((kc_act_fn)(uintptr_t)(g_base + 0x150c230))(c, *(uint16_t*)(blk + TODAY_OFF), 0, 0) == g_kc.reg) yes = 1;
  }
  static int said = 0;
  if (said < 2 && yes) { said++; logf("fl26swiss: kcup competition test: %u (the record says %u) -> %s", c, mine, yes ? "ours" : "not ours"); }
  return yes;
}

static int g_cp = -1;
static uint32_t reg_comp(uint16_t reg)
{
  unsigned char* r = reg ? find_rec(reg) : 0;
  if (!r) r = reg ? get_rec(reg) : 0;
  return r ? *(uint32_t*)(r + 0x80) : 0xffffffffu;
}
static int cp_of_reg(uint16_t reg)
{
  if (!reg || reg == 0xffff) return -1;
  if (g_kc.on && reg == g_kc.reg) return 0;
  if (brcup.takeover && reg == brcup.reg) return CP_BR_BASE + 3;
  return -1;
}
static uint16_t cp_main(int cp)
{
  if (cp >= CP_BR_BASE) return (uint16_t)br_cp_reg(cp);
  if (cp >= CP_CC_BASE) return cp - CP_CC_BASE < g_nccup ? g_ccup[cp - CP_CC_BASE].ko : 0xffff;
  return cp == 0 ? g_kc.reg : 0xffff;
}
static int cp_of_comp(uint32_t c)
{
  if (g_kc.on && g_kc.reg && kc_is_comp(c)) return 0;
  if (brcup.takeover && brcup.reg && reg_comp(brcup.reg) == c) return CP_BR_BASE + 3;
  for (int k = 0; k < brreg_count; k++)
    if ((brreg[k].active == BRREG_DIRECT || brreg[k].cup == PA_GRAO) && reg_comp(brreg[k].cup) == c)
      return br_cp_of(brreg[k].cup);
  return -1;
}

static int cp_entries(int cp, int pick, uint16_t* reg, uint8_t* kind, uint8_t* round, int max)
{
  int n = 0;
  if (cp >= CP_BR_BASE) {
    int found = br_cp_entries(cp, reg, kind, round, max);
    if (cp != CP_BR_BASE + 3) return found;
    int keep = 0;
    for (int i = 0; i < found; i++) {
      if ((round[i] >= 4) != (pick != 0)) continue;
      reg[keep] = reg[i]; kind[keep] = kind[i]; round[keep++] = round[i];
    }
    return keep;
  }
  if (cp >= CP_CC_BASE) {
    (void)pick;
    if (cp - CP_CC_BASE >= g_nccup) return 0;
    uint16_t ko = g_ccup[cp - CP_CC_BASE].ko;
    static const uint8_t K[] = { 0x2e, 0x2f, 0x33, 0x34, 0x35 };
    for (int r = 0; r < 5 && n < max; r++) {
      unsigned char* rnd = ko_round(ko, K[r]);
      if (ko_slots(rnd) < 1) continue;
      unsigned char* m = ko_slot_match(rnd, 0, 0);
      if (!m || *(uint16_t*)(m + 4) != ko) continue;
      reg[n] = ko; kind[n] = K[r]; round[n] = (uint8_t)r; n++;
    }
    return n;
  }
  (void)pick;
  return n;
}

static const char* lph_gen_titulo(uint16_t reg, uint32_t kind);
static const char* lph_conj_titulo(uint16_t reg, uint32_t kind);

static int br_rodadas_local(int cp) { return cp >= BR_LOCAL_CP && cp < LPH_GEN_CP; }
static const char* cp_title(uint16_t reg, uint32_t kind)
{
  if (brcup.takeover && reg == brcup.reg) {
    static const char* names[BRCUP_PHASES] = {
      "1ª fase", "2ª fase", "3ª fase", "4ª fase", "5ª fase",
      "Oitavas de final", "Quartas de final", "Semifinal", "Final"
    };
    for (int phase = 0; phase < BRCUP_PHASES; phase++)
      for (int k = 0; k < 3 && brcup_kinds[phase][k]; k++)
        if (brcup_kinds[phase][k] == kind) return names[phase];
  }
  if (reg==RJ_FINAIS) {
    if (kind==RJ_TACA_SEMI) return "Taça Rio - Semifinal";
    if (kind==RJ_TACA_FINAL) return "Taça Rio - Final";
  }
  if (br_mg.cup && reg==br_mg.cup) {
    if (kind==MG_INCONF_SEMI) return "Troféu Inconfidência - Semifinal";
    if (kind==MG_INCONF_FINAL) return "Troféu Inconfidência - Final";
    if (kind==MG_INTERIOR) return "Troféu Campeão do Interior";
  }

  if (ca_propria(reg) && kind >= 50 && kind <= 54) {
    static const char* const ca_nome[] = { "16avos de final", "Oitavas de final", "Quartas de final", "Semifinal", "Final" };
    return reg == CA_A ? "32avos de final - A" : reg == CA_B ? "32avos de final - B" : ca_nome[kind - 50];
  }

  if (kind == 0x36 && br_rodadas_local(br_cp_of(reg)) && ko_slots(ko_round(reg, 0x36)) == 1) return "Final";
  { const char* g = lph_conj_titulo(reg, kind); if (g) return g; }
  { const char* g = lph_gen_titulo(reg, kind); if (g) return g; }
  for (int i = 0; i < g_nlph; i++)
    if (reg == g_lph[i].reg)
      return kind == 0x35 ? "Final" : kind == 0x34 ? "Semifinal" : kind == 0x33 ? "Quartas de final" : 0;
  return 0;
}
static int kcpg_build(void* out)
{
  struct { uint16_t *b, *e, *c; }* v = out;
  g_kcpg.on = 0; g_kcpg.n = 0; g_kcpg.next = 0; g_kcpg.start = 0;
  if (g_cp > 0) {
    uint16_t rg[KCPG_MAX]; uint8_t kd[KCPG_MAX], rd[KCPG_MAX];
    int m = cp_entries(g_cp, g_kc_pick, rg, kd, rd, KCPG_MAX);
    if (br_results_record >= 0 && g_cp >= CP_BR_BASE) br_results_count = m;
    for (int k = 0; k < m; k++) {
      if (br_results_record >= 0 && g_cp >= CP_BR_BASE && k != br_results_record) continue;
      unsigned char* rnd = ko_round(rg[k], kd[k]);
      g_kcpg.kind[g_kcpg.n] = kd[k]; g_kcpg.round[g_kcpg.n] = rd[k]; g_kcpg.reg[g_kcpg.n] = rg[k];
      g_kcpg.slots[g_kcpg.n] = (uint8_t)ko_slots(rnd); g_kcpg.n++;
      if (v->e == v->c) ((kcpg_grow_fn)(uintptr_t)(g_base + KCPG_GROW_RVA))(v, 1);
      if (v->e) *v->e = cp_main(g_cp);
      v->e++;
    }
    g_kcpg.on = g_kcpg.n > 0;
    static int said_cp = 0;
    if (said_cp++ < 8) {
      char line[96]; int o = 0;
      for (int k = 0; k < g_kcpg.n && o < 80; k++) o += snprintf(line + o, sizeof line - o, " %u:%02x/%u", (unsigned)g_kcpg.reg[k], g_kcpg.kind[k], g_kcpg.slots[k]);
      logf("fl26swiss: Competition Info -- cup %d item %d: %d round(s) (reg:kind/ties):%s", g_cp, g_kc_pick, g_kcpg.n, line);
    }
    return g_kcpg.n;
  }
  int r0 = g_kc_pick ? 3 : 0, r1 = g_kc_pick ? KC_ROUNDS - 1 : 2;
  for (int r = r0; r <= r1; r++)
    for (int c = 0; c < KC_CHUNKS && KC_KIND[r][c]; c++) {
      unsigned char* rnd = kc_rnd(KC_KIND[r][c]);
      if (!rnd || !kc_fresh(rnd) || g_kcpg.n >= KCPG_MAX) continue;
      g_kcpg.kind[g_kcpg.n] = KC_KIND[r][c]; g_kcpg.round[g_kcpg.n] = (uint8_t)r; g_kcpg.reg[g_kcpg.n] = g_kc.reg;
      g_kcpg.slots[g_kcpg.n] = (uint8_t)ko_slots(rnd); g_kcpg.n++;
      if (v->e == v->c) ((kcpg_grow_fn)(uintptr_t)(g_base + KCPG_GROW_RVA))(v, 1);
      if (v->e) *v->e = g_kc.reg;
      v->e++;
    }
  g_kcpg.on = g_kcpg.n > 0;
  static int said = 0;
  if (said++ < 8) {
    char line[96]; int o = 0;
    for (int k = 0; k < g_kcpg.n && o < 80; k++) o += snprintf(line + o, sizeof line - o, " %02x/%u", g_kcpg.kind[k], g_kcpg.slots[k]);
    logf("fl26swiss: Competition Info -- kcup %s: %d kind(s) (kind/ties):%s", g_kc_pick ? "Fase eliminatoria" : "Fase inicial", g_kcpg.n, line);
  }
  return g_kcpg.n;
}
unsigned char* kcpg_fix_handler(const uint16_t* reg, const uint32_t* kind)
{
  if ((uintptr_t)__builtin_return_address(0) == g_base + KCPG_FIX_RA && g_kcpg.on && reg && g_cp >= 0 && *reg == cp_main(g_cp)
      && g_kcpg.next < g_kcpg.n) {
    uint32_t k = g_kcpg.kind[g_kcpg.next];
    uint16_t rr = g_kcpg.reg[g_kcpg.next++];
    return ((fixfind_fn)(uintptr_t)(g_base + FIXFIND_RVA))(&rr, &k);
  }
  return ((fixfind_fn)(uintptr_t)(g_base + FIXFIND_RVA))(reg, kind);
}

static int kcpg_break(const unsigned char* cur, const unsigned char* end)
{
  if (!g_kcpg.on || !cur || cur + 16 > end) return -1;
  if (!g_kcpg.start) g_kcpg.start = cur;
  if (cur < g_kcpg.start) return -1;
  long i = (long)((cur - g_kcpg.start) / 8), acc = 0;
  int ra = -1, rb = -1;
  for (int k = 0; k < g_kcpg.n; k++) {
    if (ra < 0 && i < acc + g_kcpg.slots[k]) ra = g_kcpg.round[k];
    if (rb < 0 && i + 1 < acc + g_kcpg.slots[k]) rb = g_kcpg.round[k];
    acc += g_kcpg.slots[k];
  }
  if (ra < 0 || rb < 0) return -1;
  return ra != rb;
}

#define KCT_RVA 0x152a590
static const unsigned char SIG_KCT[17] = { 0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0 };
typedef uint64_t (*kct_fn)(void*, void*, uint64_t, uint64_t, uint64_t, uint64_t);
unsigned char* g_tramp_kct = 0;
uint64_t kct_handler(void* out, void* info, uint64_t a3, uint64_t a4, uint64_t a5, uint64_t a6)
{
  uint64_t r = ((kct_fn)(uintptr_t)g_tramp_kct)(out, info, a3, a4, a5, a6);
  if (info && out) {
    int bk = br_round_key(*(uint16_t*)info, *(const uint16_t*)((const unsigned char*)info + 4));
    for (int k = 0; bk >= 0 && k < g_nlpn; k++)
      if (g_lpn[k].reg == (uint32_t)bk) {
        ((sassign_fn)(uintptr_t)(g_base + STRASSIGN_RVA))(out, g_lpn[k].name, strlen(g_lpn[k].name));
        return r;
      }
  }

  if (info && out && !(g_kc.on && *(uint16_t*)info == g_kc.reg)) {
    const char* nm = cp_title(*(uint16_t*)info, *(const uint16_t*)((const unsigned char*)info + 4));
    if (nm) {
      ((sassign_fn)(uintptr_t)(g_base + STRASSIGN_RVA))(out, nm, strlen(nm));
    }
  }
  if (g_kc.on && info && out && *(uint16_t*)info == g_kc.reg) {
    uint32_t kind = *(const uint16_t*)((const unsigned char*)info + 4);
    const char* nm = kind == 0x20 ? "Preliminar" : kind >= 0x21 && kind <= 0x24 ? "1\xc2\xaa fase"
                   : kind >= 0x25 && kind <= 0x28 ? "2\xc2\xaa fase" : kind == 0x30 ? "3\xc2\xaa fase"
                   : kind == 0x31 ? "Oitavas de final" : kind == 0x33 ? "Quartas de final"
                   : kind == 0x34 ? "Semifinal" : kind == 0x35 ? "Final" : 0;
    unsigned char* o = (unsigned char*)out;
    uint64_t cap = *(uint64_t*)(o + 0x18);
    size_t len = nm ? strlen(nm) : 0;
    if (nm && len > cap && kind == 0x31) { nm = "Oitavas"; len = 7; }
    if (nm && len > cap && kind == 0x33) { nm = "Quartas"; len = 7; }
    if (nm && len <= cap) {
      char* d = cap >= 16 ? *(char**)o : (char*)o;
      memcpy(d, nm, len); d[len] = 0; *(uint64_t*)(o + 0x10) = len;
    }
  }
  return r;
}
static int kcpg_install(uint64_t exe_base)
{
  unsigned char* t = (unsigned char*)(uintptr_t)(exe_base + KCPG_FIX_THUNK);
  static const unsigned char SIG[16] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
  if (memcmp(t, SIG, 16)) return 2;
  DWORD old;
  if (!VirtualProtect(t, 16, PAGE_EXECUTE_READWRITE, &old)) return 4;
  t[0] = 0xff; t[1] = 0x25; *(uint32_t*)(t + 2) = 0; *(uint64_t*)(t + 6) = (uint64_t)(uintptr_t)kcpg_fix_handler;
  VirtualProtect(t, 16, old, &old);
  FlushInstructionCache(GetCurrentProcess(), t, 16);
  return 0;
}

static void libq_tlist_handler(uint64_t phase, void* out)
{
  libq_tlist_fn f =
      (libq_tlist_fn)(uintptr_t)g_tramp_libq_tlist;

  if ((uintptr_t)__builtin_return_address(0) !=
      g_base + LIBQ_TLIST_RA) {
    f(phase, out);
    return;
  }
  g_kcpg.on = 0;
  if (!g_libq_tlist_only && g_cp >= 0 && (uint16_t)phase == cp_main(g_cp) && out && kcpg_build(out) > 0)
    return;

  if (g_libq_tlist_only) {
    g_libq_tlist_hit = 1;
    f((phase & ~0xffffull) | g_libq_tlist_only, out);
    return;
  }

  uint16_t ph = (uint16_t)phase;
  uint16_t order[MAX_LPRE + 1];
  int tk = -1, li = lpre_of(ph, &tk);
  int mine = ph == CONM_LIBQ_REG ||
             (li >= 0 && g_lpre[li].alias && tk < 0);
  int n = mine ? libq_page_phases(order) : 0;

  if (n < 1) {
    f(phase, out);
    return;
  }

  for (int k = 0; k < n; k++)
    f((phase & ~0xffffull) | order[k], out);
}

#define LIBQ_PGLOOP_RVA  0xaf8e4c
#define LIBQ_PGLOOP_ADD  0xaf8e5c
#define LIBQ_PGLOOP_SKIP 0xaf8e7b
static const unsigned char SIG_LIBQ_PGLOOP[16] = {
  0, 0, 0, 0, 0, 0, 0, 0,
  0, 0, 0, 0, 0, 0, 0, 0
};

#define LIBQ_MATCHREC_RVA 0x14bb280
typedef unsigned char* (*libq_matchrec_fn)(void* blk, uint64_t idx);

static int libq_page_key(uint16_t tie)
{
  if ((tie & 0x3ff) == CONM_LIBQ_REG && tie > 1024)
    return 100;

  int tk = -1;
  int i = lpre_of(tie, &tk);
  if (i < 0 || !g_lpre[i].alias) return -1;
  return season_ord(g_lpre[i].fill);
}

static int libq_item_key(void* blk, const unsigned char* item)
{
  unsigned char* m =
      ((libq_matchrec_fn)(uintptr_t)(g_base + LIBQ_MATCHREC_RVA))
      (blk, *(const uint16_t*)(item + 4));

  return m ? libq_page_key(*(uint16_t*)(m + 4)) : -1;
}

static uint64_t libq_page_break(const unsigned char* cur,
                                const unsigned char* end)
{
  if (!cur || cur + 16 > end) return 0;
  {
    int kb = kcpg_break(cur, end);
    if (kb >= 0) return (uint64_t)kb;
  }

  unsigned char* o =
      (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  if (!blk) return 0;

  int a = libq_item_key(blk, cur);
  if (a < 0) return 0;

  int b = libq_item_key(blk, cur + 8);
  if (b < 0 || a == b) return 0;

  static int said_day = -1;
  if (said_day != abs_day()) {
    said_day = abs_day();
    logf("fl26swiss: Libertadores qualifying page -- a page break between phases");
  }

  return 1;
}

static void libq_abs_jmp(unsigned char* p, uint64_t to)
{
  p[0] = 0xff;
  p[1] = 0x25;
  *(uint32_t*)(p + 2) = 0;
  *(uint64_t*)(p + 6) = to;
}

#define SINGLE_POPAGE_RVA 0xaf9455
#define SINGLE_POPAGE_NO  0xaf9465
#define SINGLE_POPAGE_YES 0xaf9479
static const unsigned char SIG_SINGLE_POPAGE[16] = {
  0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0 };
static int single_popage_patch(uint64_t exe_base)
{
  unsigned char* t = (unsigned char*)(uintptr_t)(exe_base + SINGLE_POPAGE_RVA);
  if (memcmp(t, SIG_SINGLE_POPAGE, 16)) return 2;
  unsigned char* st = (unsigned char*)VirtualAlloc(0, 0x800, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!st) return 3;
  uint16_t* slots = (uint16_t*)(st + 0x600);
  for (int i = 0; i < MAX_LPRE; i++) slots[i] = 0xfffe;
  unsigned char* q = st;
  unsigned char* je[MAX_LPRE];
  for (int i = 0; i < MAX_LPRE; i++) {
    q[0]=0x66; q[1]=0x3b; q[2]=0x35;
    *(int32_t*)(q+3)=(int32_t)((unsigned char*)&slots[i]-(q+7)); q+=7;
    q[0]=0x0f; q[1]=0x84; je[i]=q; q+=6;
  }
  memcpy(q, SIG_SINGLE_POPAGE, 16);
  unsigned char* ja=q+4, *jb=q+14; q+=16;
  unsigned char* no=q;  libq_abs_jmp(q, exe_base + SINGLE_POPAGE_NO);  q+=14;
  unsigned char* yes=q; libq_abs_jmp(q, exe_base + SINGLE_POPAGE_YES); q+=14;
  for (int i=0;i<MAX_LPRE;i++) *(int32_t*)(je[i]+2)=(int32_t)(yes-(je[i]+6));
  ja[1]=(unsigned char)(no-(ja+2));
  jb[1]=(unsigned char)(yes-(jb+2));
  DWORD old;
  if (!VirtualProtect(t,16,PAGE_EXECUTE_READWRITE,&old)) return 4;
  libq_abs_jmp(t,(uint64_t)(uintptr_t)st); t[14]=0x90; t[15]=0x90;
  VirtualProtect(t,16,old,&old);
  FlushInstructionCache(GetCurrentProcess(),t,16);
  g_single_po_slots=slots;
  for (int i=0;i<g_nlpre;i++) if (g_lpre[i].single)
    for (int k=0;k<MAX_LPRE;k++) if (slots[k]==0xfffe) { slots[k]=g_lpre[i].reg; break; }
  return 0;
}

static int libq_pgloop_install(uint64_t exe_base)
{
  unsigned char* t =
      (unsigned char*)(uintptr_t)(exe_base + LIBQ_PGLOOP_RVA);

  if (memcmp(t, SIG_LIBQ_PGLOOP, 16)) return 2;

  unsigned char* st =
      (unsigned char*)VirtualAlloc(0, 0x200,
                                  MEM_COMMIT | MEM_RESERVE,
                                  PAGE_EXECUTE_READWRITE);
  if (!st) return 3;

  unsigned char* p = st;
  static const unsigned char head[] = {
    0, 0, 0,
    0, 0, 0,
    0, 0, 0, 0,
    0, 0, 0, 0,
    0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0,
    0, 0, 0,
    0, 0, 0,
    0, 0, 0,0,0,0,0,0,0,0,
    0, 0,
    0, 0, 0,
    0, 0, 0, 0,
    0, 0, 0,
    0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,
    0, 0, 0, 0, 0, 0
  };

  memcpy(p, head, sizeof head);

  unsigned char* jae_at = p + 14;
  unsigned char* call_imm = p + 20 + 11 + 4 + 3 + 3 + 2;
  unsigned char* jnz_at = p + sizeof head - 6;

  *(uint64_t*)call_imm = (uint64_t)(uintptr_t)libq_page_break;
  p += sizeof head;

  unsigned char* skip = p;
  libq_abs_jmp(p, exe_base + LIBQ_PGLOOP_SKIP);
  p += 14;

  unsigned char* add = p;
  libq_abs_jmp(p, exe_base + LIBQ_PGLOOP_ADD);
  p += 14;

  *(int32_t*)(jae_at + 2) =
      (int32_t)(add - (jae_at + 6));
  *(int32_t*)(jnz_at + 2) =
      (int32_t)(add - (jnz_at + 6));
  (void)skip;

  DWORD old;
  if (!VirtualProtect(t, 16, PAGE_EXECUTE_READWRITE, &old))
    return 4;

  libq_abs_jmp(t, (uint64_t)(uintptr_t)st);
  t[14] = 0x90;
  t[15] = 0x90;

  VirtualProtect(t, 16, old, &old);
  FlushInstructionCache(GetCurrentProcess(), t, 16);
  return 0;
}

#define LIBQ_PGFIRST_RVA  0xaf8eec
#define LIBQ_PGFIRST_BACK 0xaf8efe
#define LIBQ_PGFIND_RVA   0xca3c50
static const unsigned char SIG_LIBQ_PGFIRST[18] = {
  0, 0, 0, 0, 0, 0, 0, 0, 0,
  0, 0, 0, 0, 0, 0, 0, 0, 0
};

static int libq_result_page_key(unsigned char* page, size_t i)
{
  unsigned char* b = *(unsigned char**)(page + 0x90);
  return libq_page_key(*(uint16_t*)(b + 32 * i + 4));
}

static uint64_t libq_pgfirst_fix(unsigned char* page,
                                 uint64_t tie,
                                 uint64_t chosen)
{
  if (!page || IsBadReadPtr(page, 0xb0)) return chosen;

  unsigned char* b = *(unsigned char**)(page + 0x90);
  unsigned char* e = *(unsigned char**)(page + 0x98);
  size_t n = b && e > b ? (size_t)(e - b) / 32 : 0;

  if (n < 2) return chosen;

  for (size_t i = 0; i < n; i++)
    if (libq_result_page_key(page, i) < 0)
      return chosen;

  int want = libq_page_key((uint16_t)tie);
  int why = 0;

  if (want < 0) {
    int cur = libq_current(0);
    want = cur >= 0 ? season_ord(g_lpre[cur].fill) : -1;
    why = 1;
  }

  uint64_t r = chosen;

  if (want >= 0 &&
      (chosen >= n ||
       libq_result_page_key(page, (size_t)chosen) != want))
    for (size_t i = 0; i < n; i++)
      if (libq_result_page_key(page, i) == want) {
        r = i;
        break;
      }

  static int said = 0;
  if (said++ < 8)
    logf("fl26swiss: Libertadores qualifying page after a match -- tie %u, the game chose page %u, shown page %u%s",
         (unsigned)(uint16_t)tie,
         (unsigned)chosen,
         (unsigned)r,
         why ? " (by the phase being played)" : "");

  return r;
}

static int libq_pgfirst_install(uint64_t exe_base)
{
  unsigned char* t =
      (unsigned char*)(uintptr_t)(exe_base + LIBQ_PGFIRST_RVA);

  if (memcmp(t, SIG_LIBQ_PGFIRST, 18)) return 2;

  unsigned char* st =
      (unsigned char*)VirtualAlloc(0, 0x100,
                                  MEM_COMMIT | MEM_RESERVE,
                                  PAGE_EXECUTE_READWRITE);
  if (!st) return 3;

  unsigned char code[] = {
    0, 0, 0,
    0,
    0, 0, 0, 0,
    0, 0, 0,
    0, 0, 0,0,0,0,0,0,0,0,
    0, 0,
    0, 0, 0,
    0, 0, 0, 0,
    0, 0, 0,
    0, 0, 0,0,0,0,0,0,0,0,
    0, 0,
    0, 0, 0, 0,
    0,
    0, 0, 0, 0, 0, 0, 0
  };

  *(uint64_t*)(code + 13) = exe_base + LIBQ_PGFIND_RVA;
  *(uint64_t*)(code + 35) =
      (uint64_t)(uintptr_t)libq_pgfirst_fix;

  memcpy(st, code, sizeof code);
  libq_abs_jmp(st + sizeof code,
               exe_base + LIBQ_PGFIRST_BACK);

  DWORD old;
  if (!VirtualProtect(t, 18, PAGE_EXECUTE_READWRITE, &old))
    return 4;

  libq_abs_jmp(t, (uint64_t)(uintptr_t)st);
  for (int i = 14; i < 18; i++) t[i] = 0x90;

  VirtualProtect(t, 18, old, &old);
  FlushInstructionCache(GetCurrentProcess(), t, 18);
  return 0;
}

#define LIBQ_SKIPPH_RVA 0x14cfb20
#define LIBQ_LIST_RA1   0xaccdc5
#define LIBQ_LIST_RA2   0xacd635
#define LIBQ_LIST_RA3   0xc6a6f7
static const unsigned char SIG_LIBQ_SKIPPH[9] = {
  0, 0, 0, 0, 0, 0, 0, 0, 0
};

static uint64_t libq_skipph_handler(uint64_t reg)
{
  unsigned char* r = find_rec((uint16_t)reg);
  if (!r) return 0;

  if ((*(uint32_t*)(r + 0x308) & 0x1f800000u) ==
      0x11000000u)
    return 1;

  uintptr_t ra = (uintptr_t)__builtin_return_address(0);
  if (ra != g_base + LIBQ_LIST_RA1 &&
      ra != g_base + LIBQ_LIST_RA2 &&
      ra != g_base + LIBQ_LIST_RA3)
    return 0;

  uint32_t comp = *(uint32_t*)(r + 0x80);

  for (int i = 0; i < g_nlph; i++) {
    unsigned char* pr = find_rec(g_lph[i].reg);
    unsigned char* hr = find_rec(g_lph[i].host);
    if (pr && hr && *(uint32_t*)(pr + 0x80) == comp && *(uint32_t*)(hr + 0x80) != comp) {
      static int said_lh = 0;
      if (said_lh++ < 6) logf("fl26swiss: Info Database -- competition %u (reg %u) is a phase of reg %u: left out of the list",
                              comp, (unsigned)g_lph[i].reg, (unsigned)g_lph[i].host);
      return 1;
    }
  }

  for (int i = 0; i < g_nlpre; i++) {

    int technical = g_lpre[i].alias || lpre_is_suda(&g_lpre[i]) || g_lpre[i].poko;
    if (!technical) continue;

    unsigned char* master = find_rec(g_lpre[i].reg);
    if (master && *(uint32_t*)(master + 0x80) == comp) {
      static int said = 0;
      if (said++ < 3)
        logf("fl26swiss: Info Database -- technical CONMEBOL helper competition %u hidden",
             comp);
      return 1;
    }
  }

  return 0;
}

static int libq_skipph_install(uint64_t exe_base)
{
  unsigned char* t =
      (unsigned char*)(uintptr_t)(exe_base + LIBQ_SKIPPH_RVA);

  if (memcmp(t, SIG_LIBQ_SKIPPH, 9)) return 2;

  DWORD old;
  if (!VirtualProtect(t, 14, PAGE_EXECUTE_READWRITE, &old))
    return 4;

  libq_abs_jmp(t, (uint64_t)(uintptr_t)libq_skipph_handler);

  VirtualProtect(t, 14, old, &old);
  FlushInstructionCache(GetCurrentProcess(), t, 14);
  return 0;
}

static void libq_kobuild_handler(void* page)
{
  libq_kobuild_fn f =
      (libq_kobuild_fn)(uintptr_t)g_tramp_libq_kobuild;

  unsigned char* o =
      (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  uint16_t order[MAX_LPRE + 1];

  int n = blk &&
          *(uint32_t*)(blk + LIBQ_SELCOMP_OFF) == CONM_LIB_CID
        ? libq_page_phases(order)
        : 0;

  static int said = 0;
  if (said++ < 6)
    logf("fl26swiss: knockout page builder -- selected competition %u, %d qualifying phase(s)",
         blk ? *(uint32_t*)(blk + LIBQ_SELCOMP_OFF) : 0u,
         n);

  if (n < 2) {
    f(page);
    return;
  }

  g_libq_tlist_hit = 0;
  g_libq_tlist_only = order[0];
  f(page);
  g_libq_tlist_only = 0;

  if (!g_libq_tlist_hit) {
    static int said_ko = 0;
    if (said_ko++ < 6)
      logf("fl26swiss: Libertadores main knockout page -- built once");
    return;
  }

  for (int k = 1; k < n; k++) {
    g_libq_tlist_only = order[k];
    f(page);
  }

  g_libq_tlist_only = 0;

  static int said_day = -1;
  if (said_day != abs_day()) {
    said_day = abs_day();
    char line[64];
    int lo = 0;

    for (int k = 0; k < n && lo < 56; k++)
      lo += snprintf(line + lo, sizeof line - lo,
                     " %u", (unsigned)order[k]);

    logf("fl26swiss: Libertadores qualifying page -- built a phase at a time:%s",
         line);
  }
}

#define CATREGS_RVA 0x15789c0
static const unsigned char SIG_CATREGS[15] = {
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
typedef uint64_t (*catregs_fn)(void* cat, uint16_t** vec);
unsigned char* g_tramp_catregs = 0;
static uint32_t g_catregs_n = 0;

#define BR_CATALOG_CAP 128
static uint16_t g_br_catalog[BR_CATALOG_CAP];
static int g_br_catalog_count;
static int g_br_detail_category;

__declspec(dllexport) int fl26_swiss_brcatalog(const uint32_t* rows, int count)
{
  if (!rows || count < 6 || count > BR_CATALOG_CAP) return 0;
  for (int i = 0; i < count; i++) {
    if (!br_fixture_reg(rows[i])) return 0;
    for (int j = 0; j < i; j++) if (rows[j] == rows[i]) return 0;
  }
  for (int i = 0; i < count; i++) g_br_catalog[i] = (uint16_t)rows[i];
  g_br_catalog_count = count;
  return count;
}

static int br_catalog_fill(uint16_t** vec, uintptr_t caller, unsigned char* (*lookup)(uint16_t), push16_fn append)
{
  if (!g_br_catalog_count || (caller != g_base + 0xacd5ee && caller != g_base + 0xc6a6a3) ||
      !vec || !vec[0] || vec[1] <= vec[0]) return 0;
  int brazil = 0;
  for (const uint16_t* p = vec[0]; p < vec[1]; p++) brazil |= *p == g_br_catalog[0];
  if (caller == g_base + 0xc6a6a3) g_br_detail_category = brazil;
  if (!brazil) return 0;

  vec[1] = vec[0];
  for (int i = 0; i < g_br_catalog_count; i++) {
    if (lookup(g_br_catalog[i])) append(vec, &g_br_catalog[i]);
  }
  static int said;
  if (said++ < 4) logf("fl26brasil: Competition Info ordered %d Brazilian competitions", (int)(vec[1]-vec[0]));
  return 1;
}

static int br_catalog_filter(uint16_t** vec, uintptr_t caller)
{
  return br_catalog_fill(vec, caller, find_rec, (push16_fn)(uintptr_t)(g_base + PUSH16_RVA));
}

typedef struct { uint32_t comp; uint16_t reg, padding; uint32_t display; } br_menu_row;
typedef void (*br_menu_sort_fn)(br_menu_row**);
typedef void (*br_menu_push_fn)(br_menu_row**, const br_menu_row*);
static void ordem_linhas(br_menu_row** rows);
static void br_detail_order(br_menu_row** rows)
{
  int brazil = g_br_detail_category;
  g_br_detail_category = 0;
  ((br_menu_sort_fn)(uintptr_t)(g_base + 0xeae260))(rows);
  if (!brazil) { ordem_linhas(rows); return; }
  if (!rows || !rows[0] || rows[1] <= rows[0]) return;
  br_menu_row ordered[BR_CATALOG_CAP];
  int count = 0;
  for (int i = 0; i < g_br_catalog_count; i++) {
    uint16_t reg = g_br_catalog[i];
    unsigned char* rec = find_rec(reg);
    if (!rec) continue;
    uint32_t comp = *(uint32_t*)(rec + 0x80);
    br_menu_row row = {comp, reg, 0, 0};
    br_menu_row* p = rows[0];
    for (; p < rows[1]; p++) {
      if (p->reg == reg || (p->reg == 0xffff && p->comp == comp)) {
        row.display = p->display;
        break;
      }
    }
    if (p == rows[1])
      row.display = ((uint32_t (*)(uint64_t))(uintptr_t)(g_base + 0x1543ea0))(reg);
    ordered[count++] = row;
  }
  rows[1] = rows[0];
  for (int i = 0; i < count; i++)
    ((br_menu_push_fn)(uintptr_t)(g_base + 0xc6cbb0))(rows, ordered+i);
  logf("fl26brasil: detailed Brazilian competition list -- %d public entries", count);
}

#include "listas_internas.h"
uint64_t catregs_handler(void* cat, uint16_t** vec)
{
  const uintptr_t caller = (uintptr_t)__builtin_return_address(0);
  if (g_br_catalog_count && (caller == g_base + 0xacd5ee || caller == g_base + 0xc6a6a3))
    br_restore_regional_cups();
  uint64_t r = ((catregs_fn)(uintptr_t)g_tramp_catregs)(cat, vec);
  internas_filtrar(vec, caller);
  ordem_vetor(vec);
  if (br_catalog_filter(vec, caller)) return r;
  if (!vec || !vec[0] || !g_nlpre) return r;
  uint16_t *in = vec[0], *out = vec[0], *end = vec[1];
  int tie, cut = 0;
  for (; in < end; in++) {
    int li = lpre_of(*in, &tie);
    if (li >= 0 && tie >= 0) { cut++; continue; }
    *out++ = *in;
  }
  if (cut) {
    vec[1] = out;
    if (g_catregs_n++ < 4) logf("fl26swiss: Competition Info -- %d pre-round tie(s) left out of a category", cut);
  }
  return r;
}

static const uint32_t KO_DAYS[3][7] = {
  { 69, 76,  97, 104, 118, 125, 149 },
  { 70, 77,  98, 105, 119, 126, 139 },
  { 70, 77,  98, 105, 119, 126, 146 },
};

#define MAX_OUR_LEAGUES 512
static uint16_t OUR_LEAGUES[MAX_OUR_LEAGUES] = {
  11, 49, 60, 61, 62, 74, 76, 93, 94, 96, 98, 100, 109, 110, 111, 112, 113, 114, 121, 138, 139,
  140, 143, 144, 145, 146, 170, 171, 173, 174, 176, 178, 179, 180, 181, 182, 183, 184, 185, 190 };
static int g_nour = 40;
#define LONG_CAL_REG 79
#define MID_CAL_REG 17
static int our_league(uint16_t id)
{
  for (int i = 0; i < g_nour; i++)
    if (OUR_LEAGUES[i] == id) return 1;
  return 0;
}

__declspec(dllexport) int fl26_swiss_leagues(const uint16_t* ids, int n)
{
  if (!ids || n < 0) return -1;
  if (n > MAX_OUR_LEAGUES) n = MAX_OUR_LEAGUES;
  for (int i = 0; i < n; i++) OUR_LEAGUES[i] = ids[i];
  g_nour = n;
  logf("fl26swiss: league calendars for %d leagues of the world file", n);
  return n;
}

#define CAL_FIRST 45
#define CAL_LAST  333
static uint16_t g_calyear[MAX_OUR_LEAGUES]; static int g_ncalyear = 0;
__declspec(dllexport) int fl26_swiss_calendar_year(const uint16_t* ids, int n)
{
  if ((!ids && n) || n < 0) return -1;
  if (n > MAX_OUR_LEAGUES) n = MAX_OUR_LEAGUES;
  for (int i = 0; i < n; i++) g_calyear[i] = ids[i];
  g_ncalyear = n;
  logf("fl26swiss: %d league(s) on a January-December calendar", n);
  return n;
}
static int calyear(uint16_t id)
{
  for (int i = 0; i < g_ncalyear; i++) if (g_calyear[i] == id) return 1;
  return 0;
}

static uint16_t g_eudate[16]; static int g_neudate = 0;
__declspec(dllexport) int fl26_swiss_european(const uint16_t* ids, int n)
{
  if ((!ids && n) || n < 0) return -1;
  if (n > 16) n = 16;
  for (int i = 0; i < n; i++) g_eudate[i] = ids[i];
  g_neudate = n;
  logf("fl26swiss: %d league(s) of the game moved to the European calendar", n);
  return n;
}
static int eudate(uint16_t id)
{
  for (int i = 0; i < g_neudate; i++) if (g_eudate[i] == id) return 1;
  return 0;
}

static int euro_day(uint32_t d)
{
  for (int i = 0; i < FL26_SWISS36_MATCHDAYS; i++) if (swiss_day(i) == d) return 1;
  for (int i = 0; i < FL26_SWISS6_MATCHDAYS; i++) if (eday(UECL_DAYS[i]) == d) return 1;
  for (int c = 0; c < 3; c++) {
    for (int i = 0; i < 7; i++) if (eday(KO_DAYS[c][i]) == d) return 1;
    for (int i = 0; i < 2; i++) if (qr_day(c, i) == d || eday(CUPS[c].days[i]) == d) return 1;
  }
  return 0;
}
static uint32_t season_pos(uint32_t d) { return d >= 182 ? d - 182 : d + 183; }
static int declash(date_t* r, uint32_t n)
{
  static const int step[6] = { 1, -1, 2, -2, 3, -3 };
  int moved = 0;
  for (uint32_t i = 0; i < n; i++) {
    if (!euro_day(r[i].day)) continue;
    for (int k = 0; k < 6; k++) {
      uint32_t d = (uint32_t)(((int)r[i].day + 365 + step[k]) % 365);
      if (euro_day(d)) continue;
      if (i && season_pos(d) <= season_pos(r[i - 1].day)) continue;
      if (i + 1 < n && season_pos(d) >= season_pos(r[i + 1].day)) continue;
      r[i].day = d; moved++; break;
    }
  }
  return moved;
}

static int euro_near(uint32_t d)
{
  return euro_day(d) || euro_day((d + 1) % 365) || euro_day((d + 364) % 365);
}

static int declash_near(date_t* r, uint32_t n)
{
  static const int step[6] = { 1, -1, 2, -2, 3, -3 };
  int moved = 0;
  for (uint32_t i = 0; i < n; i++) {
    if (r[i].day >= 365 || !euro_near(r[i].day)) continue;
    for (int k = 0; k < 6; k++) {
      uint32_t d = (uint32_t)(((int)r[i].day + 365 + step[k]) % 365);
      if (euro_near(d)) continue;
      if (i && season_pos(d) <= season_pos(r[i - 1].day)) continue;
      if (i + 1 < n && season_pos(d) >= season_pos(r[i + 1].day)) continue;
      r[i].day = d; moved++; break;
    }
  }
  return moved;
}
static void declash_log(uint16_t id, int moved)
{
  static uint16_t said[64]; static int nsaid = 0;
  if (!moved) return;
  for (int k = 0; k < nsaid; k++) if (said[k] == id) return;
  if (nsaid < 64) said[nsaid++] = id;
  logf("fl26swiss: reg %u -- %d league round(s) moved off European days", (unsigned)id, moved);
}

#define REST 3
#define CALENDAR_NATCUP_LIKE 23
static uint16_t g_calendar_natcup_shift = 0;
#define MAX_DATE_DAYS 32
static uint16_t g_calendar_natcup_days[MAX_DATE_DAYS];
static int g_calendar_natcup_ndays = 0;
static const uint16_t NATCUP_DAYS[12] = { 251, 254, 286, 289, 6, 9, 41, 44, 83, 86, 132, 135 };

static int natcup_clear(uint32_t d)
{
#define NC_FAR(e) do { uint32_t e_ = (e); if ((d > e_ ? d - e_ : e_ - d) < 3) return 0; } while (0)
  for (int s_ = 0; s_ < 3; s_++) for (int l = 0; l < 2; l++) NC_FAR(qr_day(s_, l));
  for (int i = 0; i < FL26_SWISS36_MATCHDAYS; i++) NC_FAR(swiss_day(i));
  for (int i = 0; i < FL26_SWISS6_MATCHDAYS; i++) NC_FAR(eday(UECL_DAYS[i]));
#undef NC_FAR
  return 1;
}
static uint32_t natcup_day(int i)
{
  if (i >= 2) return NATCUP_DAYS[i];
  static int sy_ = -1; static uint32_t a_ = 0;
  int sy = season_year();
  if (sy != sy_ || !a_) {
    a_ = NATCUP_DAYS[0];
    for (uint32_t a = NATCUP_DAYS[0] + 1; a + 3 + 3 <= NATCUP_DAYS[2]; a++)
      if (wday(a) == 1 && natcup_clear(a) && natcup_clear(a + 3)) { a_ = a; break; }
    sy_ = sy;
  }
  return a_ + (i ? 3u : 0u);
}

static int natcup_fix(uint16_t id, void* vec)
{
  vec_t* v = (vec_t*)vec;
  size_t have = (v && v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  if (have < 2 || have > 64) return 0;
  date_t* r = (date_t*)v->b;
  int r1 = 0;
  for (size_t i = 0; i < have; i++) {
    int k = -1;
    for (int j = 0; j < 12; j++) if (r[i].day == NATCUP_DAYS[j]) k = j;
    if (k < 0) return 0;
    if (k < 2) r1++;
  }
  if (!r1) return 0;
  uint32_t a = natcup_day(0), b = natcup_day(1);
  if (a == NATCUP_DAYS[0]) return 0;
  int moved = 0;
  for (size_t i = 0; i < have; i++)
    if (r[i].day == NATCUP_DAYS[0]) { r[i].day = a; moved++; }
    else if (r[i].day == NATCUP_DAYS[1]) { r[i].day = b; moved++; }
  static uint16_t said[64]; static int nsaid = 0; int seen = 0;
  SAID_RESET(nsaid);
  for (int k = 0; k < nsaid; k++) if (said[k] == id) seen = 1;
  if (!seen && nsaid < 64) {
    said[nsaid++] = id;
    char b0[24], b1[24];
    logf("fl26swiss: reg %u -- national cup first round on %s and %s (days %u and %u, not 251 and 254): clear of the European days",
         (unsigned)id, dstr(a, b0, sizeof b0), dstr(b, b1, sizeof b1), a, b);
  }
  return moved;
}

#define CUPD_MAX 256
#define CUPD_DAYS 48
typedef struct { uint16_t reg, n, d[CUPD_DAYS]; } cupd_t;
static cupd_t g_cupd[CUPD_MAX]; static int g_ncupd = 0;
__declspec(dllexport) int fl26_swiss_cupdays(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  int k = 0;
  for (int i = 0; i < n && k < CUPD_MAX; i++) {
    const uint16_t* e = v + 50 * i;
    if (!e[0] || !e[1]) continue;
    cupd_t* c = &g_cupd[k];
    c->reg = e[0]; c->n = 0;
    for (int j = 0; j < e[1] && j < CUPD_DAYS; j++) if (e[2 + j] < 365) c->d[c->n++] = e[2 + j];
    if (c->n) k++;
  }
  g_ncupd = k;
  logf("fl26swiss: %d league(s) keep clear of their country's cup days", k);
  return k;
}
static const cupd_t* cupd_of(uint16_t id)
{
  for (int i = 0; i < g_ncupd; i++) if (g_cupd[i].reg == id) return &g_cupd[i];
  return 0;
}

enum { GC_CWC = 0, GC_LIBQ, GC_LIB, GC_AFC, GC_N };
static const char* const GC_NAME[GC_N] = { "Club World Cup", "Libertadores qualifying", "Libertadores", "AFC Champions League" };
#define GC_MAX_DAYS 64
static uint16_t g_gcday[GC_N][GC_MAX_DAYS]; static int g_ngcday[GC_N];

static int gc_of(uint16_t id)
{
  uint16_t b = id > 1024 ? (uint16_t)(id & 0x3ff) : id;
  return b == 1 ? GC_CWC : b == 8 ? GC_LIBQ : b == 9 || b == 10 ? GC_LIB : b == 15 || b == 16 ? GC_AFC : -1;
}
static int gc_add(int g, uint32_t d)
{
  if (d >= 365) return 0;
  for (int j = 0; j < g_ngcday[g]; j++) if (g_gcday[g][j] == d) return 0;
  if (g_ngcday[g] >= GC_MAX_DAYS) return 0;
  g_gcday[g][g_ngcday[g]++] = (uint16_t)d;
  return 1;
}
static uint32_t midweek(uint32_t d);
static void gc_seed(void)
{
  static int done = 0;
  if (done) return;
  done = 1;

  static const uint16_t CWC_[] = { 348, 349, 351, 352 }, LIBQ_[] = { 34, 41 },
    LIB_[] = { 62, 76, 83, 104, 118, 139, 163, 223, 258, 265, 296, 303, 324, 331 },
    AFC_[] = { 55, 62, 76, 97, 111, 125, 139, 146, 237, 258, 272, 293, 310, 324 };
  for (size_t i = 0; i < sizeof CWC_ / sizeof CWC_[0]; i++) gc_add(GC_CWC, CWC_[i]);
  for (size_t i = 0; i < sizeof LIBQ_ / sizeof LIBQ_[0]; i++) gc_add(GC_LIBQ, LIBQ_[i]);
  for (size_t i = 0; i < sizeof LIB_ / sizeof LIB_[0]; i++) gc_add(GC_LIB, LIB_[i]);
  for (size_t i = 0; i < sizeof AFC_ / sizeof AFC_[0]; i++) gc_add(GC_AFC, midweek(AFC_[i]));
}

static void cont_note(uint16_t id, void* vec)
{
  int g = gc_of(id);
  if (g < 0 || !vec) return;
  gc_seed();
  vec_t* v = (vec_t*)vec;
  size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  const date_t* r = (const date_t*)v->b;
  char buf[GC_MAX_DAYS * 5 + 1]; size_t bl = 0; buf[0] = 0;
  int fresh = 0;
  for (size_t i = 0; i < have && i < GC_MAX_DAYS; i++) {
    fresh += gc_add(g, r[i].day);
    if (bl + 6 < sizeof buf) bl += (size_t)snprintf(buf + bl, sizeof buf - bl, "%s%u", bl ? " " : "", r[i].day);
  }
  static uint16_t said[32]; static int nsaid = 0; int seen = 0;
  SAID_RESET(nsaid);
  for (int k = 0; k < nsaid; k++) if (said[k] == id) seen = 1;
  if (!seen && id < 1024 && nsaid < 32) said[nsaid++] = id;
  else if (!fresh) return;
  if (have)
    logf("fl26swiss: the game's reg %u (%s) plays %u date(s): %s -- %d not among its shipped days; a league with a place in it keeps clear",
         (unsigned)id, GC_NAME[g], (unsigned)have, buf, fresh);
}

static const uint16_t NT_REGS[] = { 34, 35, 36, 37, 38, 39, 40, 41, 42, 43, 104, 44, 45, 46 };
#define NT_QUAL(id) ((id) >= 36 && (id) <= 40)

static int nt_reg(uint16_t id)
{
  if (id >= 0x3400) return 0;
  for (unsigned i = 0; i < sizeof NT_REGS / sizeof NT_REGS[0]; i++) if ((id & 0x3ff) == NT_REGS[i]) return 1;
  return 0;
}
#define NT_MAX_DAYS 160
static int game_date(void);
static uint16_t g_ntday[NT_MAX_DAYS]; static int g_nntday = 0;
static uint16_t g_nqday[NT_MAX_DAYS]; static int g_nnqday = 0;
static void nt_add(uint16_t* a, int* n, uint32_t d)
{
  for (int q = 0; q < *n; q++) if (a[q] == d) return;
  if (*n < NT_MAX_DAYS) a[(*n)++] = (uint16_t)d;
}
static void nt_sample(uint64_t reg, void* vec)
{
  static int key = -1000000, tl = -1;
  int k = abs_day();
  if (!vec || k < 0 || (k == key && tl == g_timeline)) return;
  key = k; tl = g_timeline; g_nntday = 0; g_nnqday = 0;
  vec_t* v = (vec_t*)vec;
  if (v->e < v->b) return;
  int gd = game_date(), t = today();
  int yr = gd >= 0 ? gd / 365 : -1;
  char buf[2][300]; size_t bl[2] = { 0, 0 }; buf[0][0] = buf[1][0] = 0;
  for (size_t i = 0; i < sizeof NT_REGS / sizeof NT_REGS[0]; i++) {
    uint16_t id = NT_REGS[i];
    const unsigned char* r = find_rec(id);
    unsigned year = r ? *(const uint16_t*)(r + 0x2fc) : 0xffff;
    size_t at = v->b ? (size_t)(v->e - v->b) : 0;
    ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | id, vec);
    size_t have = (v->b && v->e >= v->b + at) ? (size_t)(v->e - v->b - at) / sizeof(date_t) : 0;
    const date_t* d = (const date_t*)(v->b + at);
    uint32_t lo = 365, hi = 0; int kept = 0;
    for (size_t j = 0; j < have; j++) {
      uint32_t day = d[j].day;
      if (day >= 365) continue;
      if (day < lo) lo = day;
      if (day > hi) hi = day;
      if (NT_QUAL(id)) { nt_add(g_nqday, &g_nnqday, day); kept++; continue; }
      if (year == 0xffff || yr < 0) continue;
      int when = (int)year + (day >= 213 ? 0 : 1), ours = yr + ((int)day >= t ? 0 : 1);
      if (when == ours) { nt_add(g_ntday, &g_nntday, day); kept++; }
    }
    if (v->b) v->e = v->b + at;
    int h = i >= 7;
    if (bl[h] + 40 < sizeof buf[h])
      bl[h] += (size_t)snprintf(buf[h] + bl[h], sizeof buf[h] - bl[h], " %u:%u/%u", (unsigned)id, year, (unsigned)have);
    if (have && bl[h] + 24 < sizeof buf[h])
      bl[h] += (size_t)snprintf(buf[h] + bl[h], sizeof buf[h] - bl[h], "(%u..%u)%s", lo, hi, kept ? "*" : "");
  }

  for (int i = 0; i < g_nntday; i++)
    for (int j = 0; j < g_nntday; j++) {
      int a = g_ntday[i], b = g_ntday[j];
      if (b <= a || b - a > 5) continue;
      for (int x = a + 1; x < b; x++) nt_add(g_ntday, &g_nntday, (uint32_t)x);
    }
  logf("fl26swiss: national teams (B254) -- %d, day %d: %d tournament day(s) and %d window day(s) kept clear;%s",
       yr, t, g_nntday, g_nnqday, buf[0]);
  logf("fl26swiss: national teams (B254) -- (cont.)%s", buf[1]);
}

static int nt_day(uint32_t d)
{
  if (JANELA_FIM(d)) return 1;
  for (int i = 0; i < g_nntday; i++) if (g_ntday[i] == d) return 1;
  for (int i = 0; i < g_nnqday; i++) if (g_nqday[i] == d) return 1;
  return 0;
}
static void nt_cup_clear(uint16_t id, void* vec)
{
  vec_t* v = (vec_t*)vec;
  size_t n = (v && v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  if (!n) return;
  date_t* r = (date_t*)v->b;
  uint32_t first = 365; uint16_t fr = 0xffff;
  for (size_t q = 0; q < n; q++) if (r[q].day < 365 && r[q].round < fr) { fr = r[q].round; first = r[q].day; }
  if (first >= 365) return;
  static const int STEP[] = { -7, 7, -14, 14, -21, 21, -28, 28, -1, 1, -2, 2, -3, 3 };
  char buf[300]; size_t bl = 0; buf[0] = 0; int moved = 0, stuck = 0;
  for (size_t j = 0; j < n; j++) {
    uint32_t d = r[j].day;
    if (d >= 365 || !nt_day(d)) continue;

#define SK(x) (((x) + 365u - first) % 365u)
    uint32_t lo = 0, hi = 365;
    for (size_t q = 0; q < n; q++) {
      if (q == j || r[q].day >= 365 || r[q].day == d) continue;
      uint32_t kq = SK(r[q].day);
      if (kq < SK(d) && kq + 1 > lo) lo = kq + 1;
      if (kq > SK(d) && kq < hi) hi = kq;
    }
    int to = -1;
    for (size_t s = 0; s < sizeof STEP / sizeof STEP[0] && to < 0; s++) {
      int c = (int)d + STEP[s];
      if (c < 0 || c >= 365 || nt_day((uint32_t)c)) continue;
      uint32_t kc = SK((uint32_t)c);
      if (kc < lo || kc >= hi) continue;
      to = c;
    }
#undef SK
    if (to < 0) { stuck++; continue; }
    for (size_t q = 0; q < n; q++) if (q != j && r[q].day == d && r[q].round == r[j].round) r[q].day = (uint32_t)to;
    r[j].day = (uint32_t)to; moved++;
    if (bl + 16 < sizeof buf) bl += (size_t)snprintf(buf + bl, sizeof buf - bl, " %u->%d", d, to);
  }
  static uint16_t said[64]; static int nsaid = 0, syr = -1, stl = -1;
  if (syr != game_date() / 365 || stl != g_timeline) { nsaid = 0; syr = game_date() / 365; stl = g_timeline; }
  for (int q = 0; q < nsaid; q++) if (said[q] == id) return;
  if (nsaid < 64) said[nsaid++] = id;
  if (moved || stuck)
    logf("fl26swiss: reg %u -- %d cup date(s) moved off national-team days (B254)%s%s", (unsigned)id, moved, buf,
         stuck ? ", some left: no free day near" : "");
}

static int cupdraw_has(uint16_t cup, uint16_t id)
{
  for (int k = 0; k < g_ncd; k++)
    if (g_cd[k].reg == cup) for (int t = 0; t < g_cd[k].ntier; t++) if (g_cd[k].tier[t] == id) return 1;
  return 0;
}

static int place_for(const access_t* a, uint16_t id)
{
  if (a->rank) return a->reg == id;
  return a->alt == id || cupdraw_has(a->reg, id);
}
static int feeds_comp(uint16_t id, int comp)
{
  for (size_t i = 0; i < g_naccess; i++) if (g_access[i].comp == comp && place_for(&g_access[i], id)) return 1;
  return 0;
}

static int game_rights(uint16_t id, int g)
{
  static const uint16_t LIBR[] = { 29, 30, 67, 166, 167 }, AFCR[] = { 52, 120, 162 };
  const uint16_t* t = g == GC_AFC ? AFCR : LIBR;
  size_t n = g == GC_AFC ? sizeof AFCR / sizeof AFCR[0] : sizeof LIBR / sizeof LIBR[0];
  for (size_t i = 0; i < n; i++) if (t[i] == id) return 1;
  return 0;
}
static int ccup_feeds(int k, uint16_t id);
static int gc_feeds(uint16_t id, int g)
{
  switch (g) {
  case GC_LIBQ: return feeds_comp(id, LIBQ);
  case GC_LIB:  return feeds_comp(id, LIB) || feeds_comp(id, LIBQ) || game_rights(id, GC_LIB);
  case GC_AFC:  return feeds_comp(id, AFCL) || game_rights(id, GC_AFC);
  case GC_CWC:
    if (feeds_comp(id, UCL) || feeds_comp(id, UCLQ) || gc_feeds(id, GC_LIB) || gc_feeds(id, GC_AFC)) return 1;
    for (int k = 0; k < g_nccup; k++)
      if (!g_ccup[k].national && !ccup_tier(&g_ccup[k]) && ccup_feeds(k, id)) return 1;
    return 0;
  }
  return 0;
}

static int ccup_region(ccup_t* c)
{
  if (c->region && c->rgen == g_ccup_gen) return c->region - 1;
  int lib = 0, afc = 0;
  for (int e = 0; e < c->n && e < CCUP_MAX_ENTRY; e++) {
    uint16_t lg = c->erank[e] ? c->ereg[e] : c->ealt[e];
    if (!lg) continue;
    lib |= gc_feeds(lg, GC_LIB);
    afc |= gc_feeds(lg, GC_AFC);
  }
  int cr = lib ? CR_LIB : afc ? CR_AFC : CR_NONE;
  c->region = (uint8_t)(cr + 1); c->rgen = g_ccup_gen;
  logf("fl26swiss: cup %u -- its leagues reach%s%s%s%s: %s", (unsigned)c->reg, lib ? " the Libertadores" : "",
       lib && afc ? " and" : "", afc ? " the AFC Champions League" : "", lib || afc ? "" : " no competition of the game",
       CR_NAME[cr]);
  if (lib && afc)
    logf("fl26swiss: cup %u -- no table is clear of both; the AFC Champions League's days are not kept clear",
         (unsigned)c->reg);
  return cr;
}

static int rcal_eu(uint16_t id);
static int uefa_feeds(uint16_t id)
{
  if (rcal_eu(id)) return 1;
  for (size_t i = 0; i < g_naccess; i++) {
    int c = g_access[i].comp;
    if ((c == UCL || c == UEL || c == UECL || c == UCLQ || c == UELQ || c == UECLQ) && place_for(&g_access[i], id)) return 1;
  }
  return 0;
}

enum {
  BZ_CONT,
  BZ_CWC,
  BZ_EURO,
  BZ_QUAL,
  BZ_NATCUP,
  BZ_CALCUP,
  BZ_CUPD,
  BZ_LCUP,
  BZ_NT,
  BZ_NTQ,
  BZ_JANELA
};
typedef struct { uint16_t day; uint8_t kind; } busy_t;
#define BUSY_MAX 1024
static int busy_set(uint16_t id, busy_t* out);

static int cal_cup_days(uint16_t id, uint32_t* out, int cap);
static int ccup_of_league(int k, uint16_t id)
{
  for (int e = 0; e < g_ccup[k].n && e < CCUP_MAX_ENTRY; e++) if (g_ccup[k].ereg[e] == id) return 1;
  return 0;
}

static int ccup_feeds(int k, uint16_t id)
{
  const ccup_t* c = &g_ccup[k];
  for (int e = 0; e < c->n && e < CCUP_MAX_ENTRY; e++) {
    if (c->ereg[e] == id) return 1;
    if (!c->erank[e] && (c->ealt[e] == id || cupdraw_has(c->ereg[e], id))) return 1;
  }
  return 0;
}

#ifdef FL26_RCAL_TEST
int rcal_test_invites(int k, uint16_t id);
#endif
static int ccup_invites(int k, uint16_t id)
{
#ifdef FL26_RCAL_TEST
  return rcal_test_invites(k, id);
#endif
  for (int i = 0; i < g_ccup[k].nc && i < CCUP_MAX_ENTRY; i++)
    if (in_rec(id, canon_club(full_club(g_ccup[k].clubs[i])))) return 1;
  return 0;
}
static int cup_league(uint16_t id)
{
  for (int k = 0; k < g_nccup; k++) if (ccup_of_league(k, id)) return 1;
  return 0;
}

static uint32_t g_org = 182;
static uint32_t rpos(uint32_t d) { return (d + 365 - g_org) % 365; }
static int in_order(const date_t* r, uint32_t n)
{
  for (uint32_t i = 0; i < n; i++)
    if (r[i].day >= 365 || (i && rpos(r[i].day) <= rpos(r[i - 1].day))) return 0;
  return 1;
}
static void block(uint8_t* bad, uint32_t d, int buf)
{
  if (d >= 365) return;
  int p = (int)rpos(d);
  for (int k = -(buf - 1); k <= buf - 1; k++) if (p + k >= 0 && p + k < 365) bad[p + k] = 1;
}

static void busy_days(uint16_t id, int level, int buf, uint8_t* bad)
{
  static busy_t z[BUSY_MAX];
  memset(bad, 0, 365);
  int n = busy_set(id, z);

  int cup = buf > 2 ? buf - 1 : buf;
  for (int i = 0; i < n; i++) {
    uint32_t d = z[i].day;
    switch (z[i].kind) {
    case BZ_CONT: case BZ_EURO: block(bad, d, buf); break;
    case BZ_CWC: block(bad, d, 2); break;

    case BZ_QUAL: block(bad, d, buf < 3 ? 3 : buf); break;
    case BZ_CUPD: if (level < 3) block(bad, d, 2); break;
    case BZ_NATCUP: case BZ_CALCUP: if (level < 2) block(bad, d, cup); break;
    case BZ_LCUP: if (level < 1) block(bad, d, buf); break;
    case BZ_NT: block(bad, d, 2); break;
    case BZ_NTQ: block(bad, d, 1); break;
    case BZ_JANELA: block(bad, d, 1); break;
    }
  }
}

static int respace(date_t* r, uint32_t n, const uint8_t* bad, int gap, int jit)
{
  static int32_t cost[2][365]; static int16_t prev[64][365]; static int32_t o[64];
  const int32_t INF = 0x3fffffff;
  if (n < 2 || n > 64) return -1;
  if (!in_order(r, n)) return -1;

  static int32_t jj[64];
  for (uint32_t i = 0; i < n; i++) {
    o[i] = (int32_t)rpos(r[i].day);
    jj[i] = jit && r[i].day < 365 && (r[i].day + 3) % 7 == 5 ? 1 : 0;
  }
  int lo = o[0], hi = o[n - 1];
  for (int p = 0; p < 365; p++) cost[0][p] = (p >= lo && p <= hi && !bad[p]) ? abs(p - o[0] - jj[0]) : INF;
  for (uint32_t i = 1; i < n; i++) {
    int32_t* c = cost[i & 1]; const int32_t* b = cost[(i - 1) & 1];
    int32_t best = INF; int arg = -1;
    for (int p = 0; p < 365; p++) {
      int q = p - gap;
      if (q >= 0 && b[q] < best) { best = b[q]; arg = q; }
      c[p] = INF; prev[i][p] = -1;
      if (p >= lo && p <= hi && !bad[p] && best < INF) { c[p] = best + abs(p - o[i] - jj[i]); prev[i][p] = (int16_t)arg; }
    }
  }
  const int32_t* last = cost[(n - 1) & 1];
  int p = -1;
  for (int k = 0; k < 365; k++) if (last[k] < INF && (p < 0 || last[k] < last[p])) p = k;
  if (p < 0) return -1;
  int moved = 0;
  for (int i = (int)n - 1; i >= 0; i--) {
    uint32_t d = ((uint32_t)p + g_org) % 365;
    if (r[i].day != d) { r[i].day = d; moved++; }
    if (i) p = prev[i][p];
  }
  return moved;
}

#define MAX_JULY 512
static uint16_t g_july[MAX_JULY][2]; static int g_njuly = 0;
__declspec(dllexport) int fl26_swiss_july(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  if (n > MAX_JULY) n = MAX_JULY;
  for (int i = 0; i < n; i++) { g_july[i][0] = v[2 * i]; g_july[i][1] = v[2 * i + 1]; }
  g_njuly = n;
  logf("fl26swiss: %d league(s) start in July", n);
  return n;
}
static void july_start(uint16_t id, date_t* r, uint32_t n, int seen)
{
  uint32_t want = 0;
  for (int i = 0; i < g_njuly; i++) if (g_july[i][0] == id) want = g_july[i][1];
  if (!want || n < 2) return;
  int t = today();
  if (t < 175 || t >= BUILD_DAY) {
    if (!seen) logf("fl26swiss: reg %u -- dated on day %d, not at the July rollover; starts as the game dates it",
                    (unsigned)id, t);
    return;
  }
  uint32_t f = season_pos(r[0].day), w = season_pos(want), ny = 183;
  if (r[0].day >= 365 || w >= f || f >= ny) return;

  const cupd_t* c = cupd_of(id);
  uint32_t lim = w;
  for (int j = 0; c && j < c->n; j++) {
    uint32_t q = season_pos(c->d[j]);
    if (q >= w && q < f && q + 7 > lim) lim = q + 7;
  }
  if (lim > w) {
    if (!seen) logf("fl26swiss: reg %u -- a cup of its country plays on day %u before its first round (day %u): "
                    "starts no earlier than a week after it", (unsigned)id, (unsigned)((lim - 7 + 182) % 365),
                    (unsigned)r[0].day);
    w = lim;
    if (w >= f || (f - w) / 7 == 0) return;
  }
  uint32_t weeks = (f - w) / 7, first = r[0].day;
  for (uint32_t i = 0; i < n; i++) {
    uint32_t p = season_pos(r[i].day);
    if (r[i].day >= 365 || p >= ny) break;
    uint32_t k = (weeks * (ny - p) + (ny - f) / 2) / (ny - f);
    int32_t d = (int32_t)r[i].day - 7 * (int32_t)k;
    r[i].day = (uint32_t)(d < 0 ? d + 365 : d);
  }
  if (!seen) logf("fl26swiss: reg %u -- starts in July: first round day %u, was %u", (unsigned)id, r[0].day, first);
}

static void rest_dates(uint16_t id, date_t* r, uint32_t n)
{
  static const int LEVEL[5] = { 0, 1, 2, 2, 3 }, GAP[5] = { REST, REST, REST, REST - 1, REST - 1 };
  static uint8_t bad[365];
  static uint16_t said[128]; static int nsaid = 0;
  int seen = 0;
  SAID_RESET(nsaid);
  for (int k = 0; k < nsaid; k++) if (said[k] == id) seen = 1;
  if (!seen && nsaid < 128) said[nsaid++] = id;
  july_start(id, r, n, seen);
  g_org = 182;
  if (!in_order(r, n)) g_org = 0;
  if (!in_order(r, n)) {
    g_org = 182;
    if (!seen) logf("fl26swiss: reg %u -- rounds not in date order; off European days only", (unsigned)id);
    declash_log(id, declash(r, n));
    return;
  }
  for (int t = 0; t < 5; t++) {
    busy_days(id, LEVEL[t], GAP[t], bad);
    int moved = respace(r, n, bad, GAP[t], id % 3);
    if (moved < 0) continue;
    g_org = 182;
    if (!seen)
      logf("fl26swiss: reg %u -- %d of %u round(s) moved for %d day(s) between matches%s", (unsigned)id, moved,
           (unsigned)n, GAP[t], t == 1 ? " (not around the league cup)" : t == 4 ? " (not around any cup)" : t >= 2 ? " (not around the cups)" : "");
    return;
  }
  g_org = 182;
  int kept = declash_near(r, n);
  if (!seen) logf("fl26swiss: reg %u -- no calendar with free days between matches; %d round(s) moved a day clear of European days",
                  (unsigned)id, kept);
  declash_log(id, declash(r, n));
}

#define MAX_RCAL 512
#define RCAL_SEASON1 219
typedef struct { uint16_t reg, first, last, b0, b1, days, also, eu; } rcal_t;
static rcal_t g_rcal[MAX_RCAL]; static int g_nrcal = 0;
__declspec(dllexport) int fl26_swiss_rcal(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  int k = 0;
  for (int i = 0; i < n && k < MAX_RCAL; i++) {
    const uint16_t* e = v + 8 * i;
    if (!e[0] || e[1] >= 365 || e[2] >= 365 || e[3] >= 365 || e[4] >= 365 || e[1] == e[2] || !(e[5] & 0x7f)) continue;
    rcal_t* c = &g_rcal[k++];
    c->reg = e[0]; c->first = e[1]; c->last = e[2]; c->b0 = e[3]; c->b1 = e[4];
    c->days = e[5] & 0x7f; c->also = e[6] & 0x7f; c->eu = e[7];
  }
  g_nrcal = k;
  logf("fl26swiss: %d league(s) on a real calendar", k);
  return k;
}
static const rcal_t* rcal_of(uint16_t id)
{
  for (int i = 0; i < g_nrcal; i++) if (g_rcal[i].reg == id) return &g_rcal[i];
  return 0;
}

static int rcal_eu(uint16_t id)
{
  const rcal_t* c = rcal_of(id);
  return c && c->eu;
}

static int uefa_days(uint32_t* out, int cap, int quals)
{
  int n = 0;
#define UD(d) do { if (n < cap) out[n++] = (d); } while (0)
  if (quals) {
    for (int c = 0; c < 3; c++) for (int i = 0; i < 2; i++) UD(qr_day(c, i));
    return n;
  }
  for (int i = 0; i < FL26_SWISS36_MATCHDAYS; i++) UD(swiss_day(i));
  for (int i = 0; i < FL26_SWISS6_MATCHDAYS; i++) UD(eday(UECL_DAYS[i]));
  for (int c = 0; c < 3; c++) {
    for (int i = 0; i < 7; i++) UD(eday(KO_DAYS[c][i]));
    for (int i = 0; i < 2; i++) UD(eday(CUPS[c].days[i]));
  }
#undef UD
  return n;
}

static int uefa_days_of(uint32_t* out, int cap, int quals)
{
  int sy = season_year();
  if (g_org != 0 || !sy) return uefa_days(out, cap, quals);
  int t = today(), y = t >= 0 && t < 175 ? sy + 1 : sy;
  uint32_t tmp[96]; int n = 0;
  for (int half = 0; half < 2; half++) {
    g_sy_force = half ? y : y - 1;
    int m = uefa_days(tmp, 96, quals);
    for (int i = 0; i < m && n < cap; i++) if ((tmp[i] >= 181) == half) out[n++] = tmp[i];
  }
  g_sy_force = 0;
  return n;
}
static int busy_set(uint16_t id, busy_t* out)
{
  static uint16_t seen[365];
  int n = 0;
  memset(seen, 0, sizeof seen);
#define BZ(d, k) do { uint32_t d_ = (d); if (d_ < 365 && !(seen[d_] >> (k) & 1) && n < BUSY_MAX) { \
    seen[d_] |= (uint16_t)(1 << (k)); out[n].day = (uint16_t)d_; out[n].kind = (uint8_t)(k); n++; } } while (0)
  for (int k = 0; k < g_nccup; k++) {
    const ccup_t* x = &g_ccup[k];
    if (!x->national && ccup_feeds(k, id)) {
      if (x->groups) for (int i = 0; i < 6; i++) BZ(ccup_day(x, 0, i), BZ_CONT);
      for (int i = 0; i < (x->nd ? x->nd : 7) && i < CCUP_MAX_DAYS; i++) BZ(ccup_day(x, 1, i), BZ_CONT);
    } else if (x->national && x->nc && (ccup_of_league(k, id) || ccup_invites(k, id))) {

      for (int i = 0; i < x->nd && i < CCUP_MAX_DAYS; i++) BZ(x->days[i], BZ_CONT);
    } else if (x->national && !x->nc && ccup_of_league(k, id)) {
      for (int i = 0; i < x->nd && i < CCUP_MAX_DAYS; i++) BZ(x->days[i], BZ_LCUP);
      for (int li = 0; li < g_nlpre; li++)
        if (g_lpre[li].ko == x->ko) { BZ(g_lpre[li].days[0], BZ_LCUP); BZ(g_lpre[li].days[1], BZ_LCUP); }
    }
  }
  gc_seed();
  for (int g = 0; g < GC_N; g++)
    if (g_ngcday[g] && gc_feeds(id, g))
      for (int i = 0; i < g_ngcday[g]; i++) BZ(g_gcday[g][i], g == GC_CWC ? BZ_CWC : BZ_CONT);

  if (uefa_feeds(id)) {
    uint32_t ud[96]; int nu = uefa_days_of(ud, 96, 0);
    for (int i = 0; i < nu; i++) BZ(ud[i], BZ_EURO);
    nu = uefa_days_of(ud, 96, 1);
    for (int i = 0; i < nu; i++) BZ(ud[i], BZ_QUAL);
  }
  for (int i = 0; i < g_nntday; i++) BZ(g_ntday[i], BZ_NT);
  for (int i = 0; i < g_nnqday; i++) BZ(g_nqday[i], BZ_NTQ);
  BZ(30, BZ_JANELA); BZ(242, BZ_JANELA);
  const cupd_t* cd = cupd_of(id);
  if (cd) for (int i = 0; i < cd->n; i++) BZ(cd->d[i], BZ_CUPD);
  if (g_org == 182) {
    for (int i = 0; i < 12; i++) BZ(natcup_day(i), BZ_NATCUP);
  } else {
    uint32_t cc[MAX_DATE_DAYS + 12]; int nc = cal_cup_days(id, cc, MAX_DATE_DAYS + 12);
    for (int i = 0; i < nc; i++) BZ(cc[i], BZ_CALCUP);
  }
#undef BZ
  return n;
}

static void rcal_cost(uint16_t id, const rcal_t* c, int strict, int euhard, int32_t* pen)
{
  static const int32_t OTHER[7] = { 8, 12, 12, 14, 8, 6, 6 };
  for (int p = 0; p < 365; p++) {
    uint32_t d = (uint32_t)(p + (int)g_org) % 365;
    int w = wday(d);
    pen[p] = (c->days >> w & 1) ? 0 : (c->also >> w & 1) ? 2 : OTHER[w];
  }
  if (c->b0 || c->b1) {
    int a = (int)rpos(eday(c->b0)), b = (int)rpos(eday(c->b1));
    for (int p = 0; p < 365; p++) if (a <= b ? p >= a && p <= b : p >= a || p <= b) pen[p] = -1;
  }
#define RNEAR(d, hard, soft) do { if ((d) < 365) { int q_ = (int)rpos(d); \
    for (int k_ = -(soft); k_ <= (soft); k_++) { int p_ = q_ + k_; if (p_ < 0 || p_ >= 365 || pen[p_] < 0) continue; \
      if (abs(k_) <= (hard)) pen[p_] = -1; else pen[p_] += 10; } } } while (0)

  static busy_t z[BUSY_MAX];
  int nz = busy_set(id, z);
  for (int i = 0; i < nz; i++) {
    uint32_t d = z[i].day;
    switch (z[i].kind) {
    case BZ_CONT: case BZ_QUAL: RNEAR(d, 2, 2); break;
    case BZ_CWC: RNEAR(d, 1, 2); break;
    case BZ_EURO: RNEAR(d, euhard, 2); break;
    case BZ_CUPD: case BZ_CALCUP: RNEAR(d, 1, strict ? 2 : 1); break;
    case BZ_NATCUP: case BZ_LCUP: if (strict) RNEAR(d, 1, 2); break;
    case BZ_NT: RNEAR(d, 1, 2); break;
    case BZ_NTQ: RNEAR(d, 0, 1); break;
    case BZ_JANELA: RNEAR(d, 0, 0); break;
    }
  }
#undef RNEAR
}

static int rcal_pick(const int32_t* pen, int lo, int hi, int gap, date_t* r, uint32_t n, int* soft)
{
  static int32_t cost[2][365]; static int16_t prev[64][365]; static int32_t eff[365];
  const int32_t INF = 0x3fffffff;
  if (n < 2 || n > 64 || lo < 0 || hi >= 365 || hi <= lo) return -1;
  int e = 0;
  for (int p = 0; p < 365; p++) { eff[p] = e; if (p >= lo && p <= hi && pen[p] >= 0) e++; }
  int span = eff[hi];
  int last = hi + 2 < 365 ? hi + 2 : 364;
  for (int i = 0; i < (int)n; i++) {
    int32_t* c = cost[i & 1]; const int32_t* b = cost[(i - 1) & 1];
    int t = (int)(((int64_t)i * span * 2 + (n - 1)) / (2 * (int64_t)(n - 1)));
    int32_t best = INF; int arg = -1;
    for (int p = 0; p < 365; p++) {
      int q = p - gap;
      if (i && q >= 0 && b[q] < best) { best = b[q]; arg = q; }
      c[p] = INF; prev[i][p] = -1;
      if (p < lo || p > last || pen[p] < 0) continue;
      if (i && best >= INF) continue;
      c[p] = (i ? best : 0) + abs(eff[p] - t) + pen[p];
      prev[i][p] = (int16_t)arg;
    }
  }
  const int32_t* f = cost[(n - 1) & 1];
  int p = -1;
  for (int k = 0; k < 365; k++) if (f[k] < INF && (p < 0 || f[k] < f[p])) p = k;
  if (p < 0) return -1;
  int moved = 0; *soft = 0;
  for (int i = (int)n - 1; i >= 0; i--) {
    uint32_t d = ((uint32_t)p + g_org) % 365;
    if (r[i].day != d) moved++;
    r[i].day = d;
    if (pen[p] >= 10) (*soft)++;
    if (i) p = prev[i][p];
  }
  return moved;
}
static int rcal_dates(uint16_t id, const rcal_t* c, date_t* r, uint32_t n, int seen)
{
  static int32_t pen[365];
  int cy = c->first < c->last;
  g_org = cy ? 0 : 182;

  int lo = (int)rpos(eday(c->first)), hi = (int)rpos(eday(c->last)), t = today();
  if (cy && lo < CAL_FIRST) lo = CAL_FIRST;
  if (!cy && !(t >= 175 && t < BUILD_DAY) && (int)rpos(eday(RCAL_SEASON1)) > lo) lo = (int)rpos(eday(RCAL_SEASON1));
  static const int RSTRICT[3] = { 1, 0, 0 }, RGAP[3] = { REST, REST, REST - 1 }, REU[3] = { 2, 2, 1 };
  int moved = -1, soft = 0, lv = 0;
  for (; lv < 3 && moved < 0; lv++) {
    rcal_cost(id, c, RSTRICT[lv], REU[lv], pen);
    moved = rcal_pick(pen, lo, hi, RGAP[lv], r, n, &soft);
  }
  g_org = 182;
  if (moved < 0) {
    if (!seen) logf("fl26swiss: reg %u -- no real calendar fits %u rounds between days %u and %u; dated the old way",
                    (unsigned)id, (unsigned)n, eday(c->first), eday(c->last));
    return -1;
  }
  if (!seen) {
    int wk = 0;
    for (uint32_t i = 0; i < n; i++) wk += c->days >> wday(r[i].day) & 1 || c->also >> wday(r[i].day) & 1;
    char b0[24], b1[24];
    logf("fl26swiss: reg %u -- real calendar: %u rounds, first %s, then %s, days %u..%u (wanted %u..%u%s), %d on its weekdays, %d on a costly day (another weekday, two days from a cup)%s",
         (unsigned)id, (unsigned)n, dstr(r[0].day, b0, sizeof b0), dstr(r[1].day, b1, sizeof b1), r[0].day, r[n - 1].day, eday(c->first), eday(c->last), lo > (int)rpos(eday(c->first)) && !cy ? ", a new career's first weekend" : "",
         wk, soft, lv > 1 ? (lv > 2 ? " (one day between matches)" : " (cups let go)") : "");
  }
  return moved;
}

static int rest_league(uint16_t id, size_t have)
{
  unsigned char* rec = get_rec(id);
  if (!rec) return 0;
  uint32_t clubs = *(uint32_t*)(rec + 0x30c) & 0x7f, legs = *(uint32_t*)(rec + 0x308) >> 29;
  return clubs >= 4 && legs && have >= 9;
}

#define MAX_LFIRST 512
static struct { uint16_t id, day; } g_lfirst[MAX_LFIRST];
static int g_nlfirst = 0;
static void note_first_round(uint16_t id, const date_t* r, uint32_t n)
{
  uint32_t best = 0xffff;
  for (uint32_t i = 0; i < n; i++)
    if (r[i].day < 365 && (best == 0xffff || season_pos(r[i].day) < season_pos(best))) best = r[i].day;
  if (best == 0xffff) return;
  int k = 0;
  while (k < g_nlfirst && g_lfirst[k].id != id) k++;
  if (k == g_nlfirst) { if (g_nlfirst >= MAX_LFIRST) return; g_nlfirst++; }
  g_lfirst[k].id = id;
  g_lfirst[k].day = (uint16_t)best;
}
#define BR_LEAGUE_CALENDARS 384
#define BR_CALENDAR_ROUNDS 52
typedef struct { uint16_t reg, count, day[BR_CALENDAR_ROUNDS]; } br_league_calendar_t;
static br_league_calendar_t g_br_cal[BR_LEAGUE_CALENDARS];
static unsigned g_br_cal_count;

static unsigned pe_local_data_liga(uint16_t rid,unsigned rodadas)
{
  for (unsigned i=0;i<g_br_cal_count;i++)
    if (g_br_cal[i].reg==rid && g_br_cal[i].count==rodadas) return g_br_cal[i].day[0];
  return 0;
}

__declspec(dllexport) int fl26_swiss_br_dates(const uint32_t* v, int n)
{
  br_league_calendar_t calendars[BR_LEAGUE_CALENDARS] = {0};
  unsigned count = 0;
  if (n < 0 || (n && !v)) return -1;
  for (int p = 0; p < n;) {
    if (n - p < 2 || count == BR_LEAGUE_CALENDARS) return -1;
    uint32_t reg = v[p++], days = v[p++];
    if (!reg || reg > UINT16_MAX || !days || days > BR_CALENDAR_ROUNDS || days > (unsigned)(n - p))
      return -1;
    for (unsigned i = 0; i < count; i++)
      if (calendars[i].reg == reg && calendars[i].count == days) return -1;
    br_league_calendar_t* c = &calendars[count++];
    c->reg = (uint16_t)reg; c->count = (uint16_t)days;
    for (unsigned i = 0; i < days; i++, p++) {
      if (v[p] >= 365 || (i && v[p] <= c->day[i-1])) return -1;
      c->day[i] = (uint16_t)v[p];
    }
  }
  memcpy(g_br_cal, calendars, count * sizeof(calendars[0]));
  g_br_cal_count = count;
  return (int)count;
}

static int br_competicoes_vivas(int year, uint8_t* vivas)
{
  memset(vivas, 0, 0x10000 / 8);
  int grande = 0;
  uint32_t cap = 0; unsigned char* mt = br_matches(&cap);
  if (!mt) return -1;
  uint16_t ult = 0xffff; uint32_t comp = 0xffffffffu; int velha = 0;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || (m[7] & 0x40) || *(const uint16_t*)(m + 8) == 0xffff) continue;
    uint16_t reg = *(const uint16_t*)(m + 4);
    if (reg != ult) {
      unsigned char* r = get_rec(reg);
      uint16_t y = r ? *(const uint16_t*)(r + 0x2fc) : 0xffff;
      ult = reg; comp = r ? *(const uint32_t*)(r + 0x80) : 0xffffffffu; velha = y != 0xffff && (int)y < year;
    }
    if (!velha) continue;
    if (comp >= 0x10000u) grande = 1;
    else vivas[comp >> 3] |= (uint8_t)(1u << (comp & 7));
  }
  return grande;
}
static int br_competicao_viva(uint32_t c, int grande, const uint8_t* vivas)
{
  return c >= 0x10000u ? grande || c == 0xffffffffu : (vivas[c >> 3] >> (c & 7)) & 1;
}
static void br_temporadas_civis(int year)
{
  static int feito = -1;
  int dia = today();
  if (year <= 0 || feito == year * 400 + dia) return;
  feito = year * 400 + dia;
  uint16_t cand[BR_LEAGUE_CALENDARS]; int nc = 0;
  for (unsigned i = 0; i < g_br_cal_count; i++) {
    uint16_t reg = g_br_cal[i].reg;
    unsigned char* r = get_rec(reg);
    uint16_t y = r ? *(const uint16_t*)(r + 0x2fc) : 0xffff;
    int dup = 0;
    for (int k = 0; k < nc && !dup; k++) dup = cand[k] == reg;
    if (!dup && y != 0xffff && (int)y < year) cand[nc++] = reg;
  }
  if (!nc) return;
  static uint8_t vivas[0x10000 / 8];
  int grande = br_competicoes_vivas(year, vivas);
  if (grande < 0) return;
  int sai = 0;
  for (int k = 0; k < nc; k++)
    if (!br_competicao_viva(reg_comp(cand[k]), grande, vivas))
      sai += br_temporada_anterior_sai(cand[k], year, "calendar-year phase (br_dates)");
  if (sai || dia < 2)
    logf("fl26swiss: calendar-year phases -- %d: %d reg(s) of an earlier season, %d back to 0xffff (HOM-01-69d/e)", year, nc, sai);
}

static void br_porta_temporada(uint16_t reg)
{
  unsigned i = 0;
  while (i < g_br_cal_count && g_br_cal[i].reg != reg) i++;
  int year = i < g_br_cal_count ? orc_cal_year() : -1;
  unsigned char* r = year > 0 ? get_rec(reg) : 0;
  uint16_t y = r ? *(const uint16_t*)(r + 0x2fc) : 0xffff;
  if (y == 0xffff || (int)y >= year) return;
  static uint8_t vivas[0x10000 / 8];
  int grande = br_competicoes_vivas(year, vivas);
  if (grande >= 0 && !br_competicao_viva(reg_comp(reg), grande, vivas))
    br_temporada_anterior_sai(reg, year, "season builder's door, before the new grid (HOM-02-15)");
}
static int br_league_dates(uint16_t id, date_t* rounds, uint32_t count)
{
  for (unsigned i = 0; i < g_br_cal_count; i++) {
    const br_league_calendar_t* c = &g_br_cal[i];
    if (c->reg != id || c->count != count) continue;
    uint64_t seen = 0;
    for (uint32_t j = 0; j < count; j++) {
      uint32_t ordinal = rounds[j].round;
      if (ordinal >= count || (seen & (UINT64_C(1) << ordinal))) return 0;
      seen |= UINT64_C(1) << ordinal;
    }
    for (uint32_t j = 0; j < count; j++) rounds[j].day = sro_dia_rodada(id,orc_cal_year(),rounds[j].round,ec27_dia(id,orc_cal_year(),rounds[j].round,ur1_dia(id,orc_cal_year(),rounds[j].round,c->day[rounds[j].round])));
    return 1;
  }
  return 0;
}

#include "copa_pais_datas.h"

static int br_grid_dates(uint64_t reg, vec_t* dates, uint64_t* result)
{
  if (pais_datas(reg,dates,result)) return 1;
  if ((uint16_t)reg==PB_TURNO_RID && pb_turno_registrando==PB_TURNO_RID) {
    const pb_turno_contexto_t* a=&pb_turno_bancada;
    unsigned n=a->n-1+a->n%2;
    *result=((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff)|MID_CAL_REG,dates);
    size_t have=dates->b && dates->e>=dates->b?(size_t)(dates->e-dates->b)/sizeof(date_t):0;
    if (have<n) { dates->e=dates->b;*result=0;return 1; }
    date_t* rodadas=(date_t*)dates->b;
    for (unsigned i=0;i<n;i++) rodadas[i]=(date_t){a->inicio+a->passo*i,i,FL26_DATE_KIND_LEAGUE};
    dates->e=dates->b+n*sizeof(date_t);
    return 1;
  }
  lpf_grade((uint16_t)reg);
  if ((uint16_t)reg==1015) pa1_grade((uint16_t)reg,orc_cal_year());
  const br_league_calendar_t* cal = 0;
  unsigned versions = 0;
  for (unsigned i = 0; i < g_br_cal_count; i++) {
    if (g_br_cal[i].reg != (uint16_t)reg) continue;
    if (!versions++) cal = &g_br_cal[i];
  }
  if (!cal) return 0;
  if (versions > 1) {
    unsigned char* record = get_rec((uint16_t)reg);
    if (record) {
      unsigned clubs = rec_count(record);
      if (reg==335 && clubs==22) return 0;
      for (int j = 0; j < brgrid_count; j++) {
        if (brgrid[j].reg != (uint16_t)reg || brgrid[j].clubs != clubs) continue;
        for (unsigned i = 0; i < g_br_cal_count; i++)
          if (g_br_cal[i].reg == (uint16_t)reg && g_br_cal[i].count == brgrid[j].rounds) cal = &g_br_cal[i];
      }
    }
  }
  for (int i = 0; i < brgrid_count; i++) {
    if (brgrid[i].reg != cal->reg || brgrid[i].rounds != cal->count) continue;
    uint16_t template = cal->count <= 38 ? MID_CAL_REG : LONG_CAL_REG;
    *result = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | template, dates);
    size_t have = dates->b && dates->e >= dates->b ? (size_t)(dates->e - dates->b) / sizeof(date_t) : 0;
    if (have < cal->count) return 0;
    date_t* rows = (date_t*)dates->b;
    for (unsigned round = 0; round < cal->count; round++)
      rows[round] = (date_t){sro_dia_rodada(cal->reg,orc_cal_year(),round,ec27_dia(cal->reg,orc_cal_year(),round,ur1_dia(cal->reg,orc_cal_year(),round,pa1_dia(cal->reg,orc_cal_year(),round,cal->day[round])))), round, FL26_DATE_KIND_LEAGUE};
    dates->e = dates->b + cal->count * sizeof(date_t);
    note_first_round(cal->reg, rows, cal->count);
    return 1;
  }
  return 0;
}

static void league_rest(uint16_t id, date_t* r, uint32_t n)
{
  if (br_league_dates(id, r, n)) {
    note_first_round(id, r, n);
    return;
  }
  const rcal_t* c = rcal_of(id);
  int done = 0;
  if (c) {
    static uint16_t said[MAX_RCAL]; static int nsaid = 0; int seen = 0;
    SAID_RESET(nsaid);
    for (int k = 0; k < nsaid; k++) if (said[k] == id) seen = 1;
    if (!seen && nsaid < MAX_RCAL) said[nsaid++] = id;
    done = rcal_dates(id, c, r, n, seen) >= 0;
  }
  if (!done) rest_dates(id, r, n);
  note_first_round(id, r, n);
}

#define PUSHDATE_RVA 0x1586640
static const unsigned char SIG_PUSHDATE[16] = {
  0,0,0,0,0, 0, 0,0,0,0, 0,0,0, 0,0,0 };
typedef void (*pushdate_fn)(vec_t* v, const date_t* d);
static int g_pushdate_ok = 0;

static size_t more_dates(uint16_t id, vec_t* v, size_t have, uint32_t n, int seen)
{
  if (!g_pushdate_ok || n > 64 || have < 2 || have >= n) return have;
  date_t src[64];
  memcpy(src, v->b, have * sizeof(date_t));
  pushdate_fn push = (pushdate_fn)(uintptr_t)(g_base + PUSHDATE_RVA);
  for (size_t i = have; i < n; i++) push(v, &src[have - 1]);
  size_t got = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  if (got != n) {
    if (!seen) logf("fl26swiss: reg %u -- the calendar grew to %u dates, not %u; left as it was", (unsigned)id,
                    (unsigned)got, (unsigned)n);
    if (got > have) v->e = v->b + have * sizeof(date_t);
    return have;
  }
  date_t* r = (date_t*)v->b;
  uint32_t d0 = src[0].day;
  for (uint32_t i = 0; i < n; i++) {
    uint64_t at = (uint64_t)i * (have - 1);
    size_t j = (size_t)(at / (n - 1));
    uint32_t fr = (uint32_t)(at % (n - 1));
    uint32_t a = (src[j].day + 365 - d0) % 365;
    uint32_t b = j + 1 < have ? (src[j + 1].day + 365 - d0) % 365 : a;
    uint32_t p = a + (uint32_t)(((uint64_t)(b > a ? b - a : 0) * fr * 2 + (n - 1)) / (2 * (n - 1)));
    r[i].day = (d0 + p) % 365;
    r[i].round = i;
    r[i].kind = src[0].kind;
  }
  if (!seen) logf("fl26swiss: reg %u -- the calendar's %u dates stretched to %u (days %u..%u)", (unsigned)id,
                  (unsigned)have, n, r[0].day, r[n - 1].day);
  return n;
}

static void league_dates(uint16_t id, uint64_t reg, void* vec)
{
  unsigned char* rec = get_rec(id);
  vec_t* v = (vec_t*)vec;
  size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  if (!rec || have < 2) return;
  uint32_t clubs = *(uint32_t*)(rec + 0x30c) & 0x7f, legs = *(uint32_t*)(rec + 0x308) >> 29;
  uint32_t n = (clubs & 1 ? clubs : clubs - 1) * legs;
  int cy = calyear(id), eu = eudate(id);
  if (clubs < 4 || !legs) return;
  if (n == have && !cy && !eu) { league_rest(id, (date_t*)v->b, n); return; }
  static uint16_t said[64]; static int nsaid = 0; int seen = 0;
  SAID_RESET(nsaid);
  for (int k = 0; k < nsaid; k++) if (said[k] == id) seen = 1;
  if (!seen && nsaid < 64) said[nsaid++] = id;
  date_t* r = (date_t*)v->b;
  int32_t shift = 0;
  if (eu) {
    ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | (n <= 38 ? MID_CAL_REG : LONG_CAL_REG), vec);
    have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
    if (n > have) have = more_dates(id, v, have, n, seen);
    r = (date_t*)v->b;
    if (n > have || have < 2) return;
  } else if (n > have) {
    uint32_t first = r[0].day;
    ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | (n <= 38 ? MID_CAL_REG : LONG_CAL_REG), vec);
    have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
    if (n > have) have = more_dates(id, v, have, n, seen);
    r = (date_t*)v->b;
    if (n > have) {
      if (!seen) logf("fl26swiss: reg %u -- %u clubs x %u need %u rounds, the longest calendar has %u; left short",
                      (unsigned)id, clubs, legs, n, (unsigned)have);
      return;
    }
    shift = (int32_t)first - (int32_t)r[0].day;
  }
  static date_t tmp[64];
  if (have > 64) return;
  for (uint32_t i = 0; i < n; i++) {
    size_t j = n == 1 ? 0 : (size_t)((i * (have - 1) * 2 + (n - 1)) / (2 * (n - 1)));
    tmp[i] = r[j];
    int32_t d = (int32_t)tmp[i].day + shift;
    tmp[i].day = (uint32_t)(d < 0 ? d + 365 : d >= 365 ? d - 365 : d);
    tmp[i].round = r[i].round;
    if (cy) tmp[i].day = n == 1 ? CAL_FIRST
                                : CAL_FIRST + (i * (CAL_LAST - CAL_FIRST) * 2 + (n - 1)) / (2 * (n - 1));
  }
  memcpy(r, tmp, n * sizeof(date_t));
  v->e = v->b + (size_t)n * sizeof(date_t);
  league_rest(id, r, n);
  if (!seen)
    logf("fl26swiss: reg %u -- %u clubs x %u = %u rounds, calendar resampled from %u dates (days %u..%u, shift %d)",
         (unsigned)id, clubs, legs, n, (unsigned)have, r[0].day, r[n - 1].day, (int)shift);
}

struct split_s { uint16_t total, regular, group[3]; };

#define MAX_SPLITS 32
static split_t SPLITS[MAX_SPLITS] = {
  { 0 }
};
static int g_nsplits = 0;

__declspec(dllexport) int fl26_swiss_splits(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  if (n > MAX_SPLITS) n = MAX_SPLITS;
  for (int i = 0; i < n; i++) {
    SPLITS[i].total = v[5 * i]; SPLITS[i].regular = v[5 * i + 1];
    for (int g = 0; g < 3; g++) SPLITS[i].group[g] = v[5 * i + 2 + g];
  }
  g_nsplits = n;
  logf("fl26swiss: %d split season(s) from the world file", n);
  return n;
}

static uint16_t g_nocarry[MAX_SPLITS]; static int g_nnocarry = 0;
__declspec(dllexport) int fl26_swiss_nocarry(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  if (n > MAX_SPLITS) n = MAX_SPLITS;
  for (int i = 0; i < n; i++) g_nocarry[i] = v[i];
  g_nnocarry = n;
  logf("fl26swiss: %d split(s) without a points carry (Apertura/Clausura)", n);
  return n;
}
static int nocarry(uint16_t total)
{
  for (int i = 0; i < g_nnocarry; i++) if (g_nocarry[i] == total) return 1;
  return 0;
}

static const uint16_t SCOT_DAYS[38] = {
  226, 233, 240, 257, 261, 268, 275, 296, 300, 303, 310, 321, 324, 331, 338, 345, 356, 359, 363,
  2, 13, 16, 20, 23, 31, 34, 37, 51, 58, 65, 72, 79, 100,
  107, 114, 121, 128, 142 };

static void canon_groups(const split_t* s)
{
  for (int g = 0; g < 3; g++) if (s->group[g]) check_reg(s->group[g], "its group filled");
}

static void split_regular_clubs(uint16_t r, const split_t* s, u32vec* list)
{
  unsigned char* t = get_rec(s->total);
  uint32_t n = (uint32_t)(list->e - list->b), m = t ? rec_count(t) : 0;
  if (!t || n > 48) return;
  const uint32_t* want = rec_clubs(t);

  if (!m) while (m < 48 && want[m] != 0xffffffffu) m++;
  if (m != n) {
    logf("fl26swiss: set_clubs reg %u -- total %u has %u club(s), the phase %u: left as it is",
         (unsigned)r, (unsigned)s->total, m, n);
    return;
  }

  int moved = 0;
  for (uint32_t i = 0; i < n; i++) {
    int have = 0;
    for (uint32_t j = 0; j < n; j++) have |= (list->b[j] >> 14) == (want[i] >> 14);
    if (!have) moved++;
  }
  if (!moved) return;
  for (uint32_t i = 0; i < n; i++) list->b[i] = canon_club(want[i]);
  logf("fl26swiss: set_clubs reg %u -- the clubs of total %u taken on day %d: %d promoted in, %d relegated out",
       (unsigned)r, (unsigned)s->total, today(), moved, moved);
}

static int split_part(uint16_t id, const split_t** out)
{
  for (int i = 0; i < g_nsplits; i++) {
    const split_t* s = &SPLITS[i];
    *out = s;
    if (id == s->total) return 1;
    if (id == s->regular) return 2;
    for (int g = 0; g < 3; g++) if (s->group[g] && id == s->group[g]) return 3;
  }
  return 0;
}

#define CARRY_SITE_RVA 0x134a680
#define CARRY_FULL_RVA 0x134a68e
#define CARRY_NONE_RVA 0x134a8aa
static const unsigned char SIG_CARRY[14] = {
  0,0,0, 0,0, 0,0,0, 0,0,0,0,0,0 };
#define CARRY_SLOTS 8
static unsigned char* g_carry_stub = 0;
static unsigned g_carry_keys = 0;

static int carry_install(uint64_t exe_base)
{
  unsigned char* site = (unsigned char*)(uintptr_t)(exe_base + CARRY_SITE_RVA);
  for (int i = 0; i < 14; i++) if (site[i] != SIG_CARRY[i]) return 2;
  unsigned char* t = (unsigned char*)VirtualAlloc(0, 0x100, MEM_COMMIT|MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!t) return 3;
  int n = 0, full = 10 + 5 * CARRY_SLOTS + 14;
  t[n++] = 0x83; t[n++] = 0xef; t[n++] = 0x01;
  t[n++] = 0x74; t[n] = (unsigned char)(full - (n + 1)); n++;
  t[n++] = 0x83; t[n++] = 0xff; t[n++] = 0x03;
  t[n++] = 0x74; t[n] = (unsigned char)(full - (n + 1)); n++;
  for (int i = 0; i < CARRY_SLOTS; i++) {
    t[n++] = 0x83; t[n++] = 0xff; t[n++] = 0x7f;
    t[n++] = 0x74; t[n] = (unsigned char)(full - (n + 1)); n++;
  }
  t[n++] = 0xFF; t[n++] = 0x25; *(uint32_t*)(t + n) = 0; n += 4;
  *(uint64_t*)(t + n) = exe_base + CARRY_NONE_RVA; n += 8;
  t[n++] = 0xFF; t[n++] = 0x25; *(uint32_t*)(t + n) = 0; n += 4;
  *(uint64_t*)(t + n) = exe_base + CARRY_FULL_RVA; n += 8;
  DWORD old;
  if (!VirtualProtect(site, 14, PAGE_EXECUTE_READWRITE, &old)) return 4;
  site[0] = 0xFF; site[1] = 0x25; *(uint32_t*)(site + 2) = 0; *(uint64_t*)(site + 6) = (uint64_t)(uintptr_t)t;
  VirtualProtect(site, 14, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, 14);
  g_carry_stub = t;
  return 0;
}

#define CONT_RVA 0x15111c0
static const uint32_t CONT_CALLS[] = {
  0xedc75a, 0xedc77b, 0xedc87c, 0xedc893, 0xedca17, 0xedca2e, 0xedcc22, 0xedcc30, 0xedcc80,
  0xedcca6, 0xedd507, 0xedd51b, 0xedd75a, 0xedd77b, 0xeddaa5, 0xeddacb, 0xede311, 0xede324 };
typedef int (*cont_fn)(void* club);

static int cont_handler(void* club)
{
  int r = ((cont_fn)(uintptr_t)(g_base + CONT_RVA))(club);
  static int asked = 0;
  if (asked < 3 && club) {
    asked++;
    logf("fl26swiss: board objective -- the owner asks the continent of club %08x: %d (%d countries known)",
         *(uint32_t*)club, r, g_confed_n);
  }
  if (r != 0 || !g_confed_n || !club) return r;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  void* blk = o ? *(void**)(o + 0x48) : 0;
  int c = team_country(blk, *(uint32_t*)club);
  int f = c >= 0 ? confed_of(c) : 0;
  int want = f == 3 ? 2 : f == 4 ? 1 : 0;
  static int said = 0;
  if (want && said < 20) {
    said++;
    logf("fl26swiss: board objective -- club %08x (country %d, %s) gets the %s, not the Champions League",
         *(uint32_t*)club, c, f == 3 ? "AFC" : "CONMEBOL", f == 3 ? "AFC Champions League" : "Libertadores");
  }
  return want;
}

static unsigned char* near_alloc(uint64_t exe_base)
{
  for (uint64_t a = (exe_base & ~0xffffULL) - 0x10000; a > exe_base - 0x70000000ULL; a -= 0x10000) {
    void* p = VirtualAlloc((void*)(uintptr_t)a, 0x1000, MEM_COMMIT|MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (p) return (unsigned char*)p;
  }
  return 0;
}

typedef struct { uint32_t at, end; uint8_t reg; } zdiv_t;
static const zdiv_t ZDIV[3] = { { 0xfb38b4, 0xfb3a50, 1 }, { 0xfb3ad8, 0xfb3d23, 0 }, { 0xfb3d93, 0xfb3e63, 5 } };
static int zdiv_install(uint64_t exe_base)
{
  int bad = 0;
  for (int z = 0; z < 3; z++) {
    unsigned char* s = (unsigned char*)(uintptr_t)(exe_base + ZDIV[z].at);
    uint64_t end = exe_base + ZDIV[z].end, back = exe_base + ZDIV[z].at + 9;
    if (s[0] != 0 /* offline */ || s[1] != (0xf8 | ZDIV[z].reg) || s[2] != 0 /* offline */ || s[3] != 0 /* offline */ || s[4] != 0 /* offline */ ||
        (uint64_t)(uintptr_t)(s + 9) + *(int32_t*)(s + 5) != end) { bad |= 1 << z; continue; }
    unsigned char* t = near_alloc(exe_base);
    if (!t) { bad |= 1 << z; continue; }
    int k = 0;
    t[k++] = 0x83; t[k++] = (unsigned char)(0xf8 | ZDIV[z].reg); t[k++] = 0x23;
    t[k++] = 0x0f; t[k++] = 0x87; *(int32_t*)(t + k) = (int32_t)((int64_t)end - (int64_t)(uintptr_t)(t + k + 4)); k += 4;
    t[k++] = 0x85; t[k++] = (unsigned char)(0xc0 | (ZDIV[z].reg << 3) | ZDIV[z].reg);
    t[k++] = 0x0f; t[k++] = 0x84; *(int32_t*)(t + k) = (int32_t)((int64_t)end - (int64_t)(uintptr_t)(t + k + 4)); k += 4;
    t[k++] = 0xe9; *(int32_t*)(t + k) = (int32_t)((int64_t)back - (int64_t)(uintptr_t)(t + k + 4)); k += 4;
    FlushInstructionCache(GetCurrentProcess(), t, (SIZE_T)k);
    DWORD old;
    if (!VirtualProtect(s, 9, PAGE_EXECUTE_READWRITE, &old)) { bad |= 1 << z; continue; }
    s[0] = 0xe9; *(int32_t*)(s + 1) = (int32_t)((int64_t)(uintptr_t)t - (int64_t)(uintptr_t)(s + 5));
    for (int i = 5; i < 9; i++) s[i] = 0x90;
    VirtualProtect(s, 9, old, &old);
    FlushInstructionCache(GetCurrentProcess(), s, 9);
  }

  static const struct { uint32_t at; unsigned char old[6]; unsigned char body[16]; int nbody, divoff; } DS[2] = {

    { 0xfb41a8, { 0,0,0,0,0,0 }, { 0,0,0,0, 0,0, 0,0, 0,0, 0,0, 0,0 }, 14, 0 },

    { 0xfb45dc, { 0,0,0,0,0,0 }, { 0,0,0, 0,0,0, 0,0, 0,0,0, 0,0, 0,0 }, 15, 0 } };
  for (int z = 0; z < 2; z++) {
    unsigned char* s2 = (unsigned char*)(uintptr_t)(exe_base + DS[z].at);
    if (memcmp(s2, DS[z].old, 6)) { bad |= 8 << z; continue; }
    unsigned char* t = near_alloc(exe_base);
    if (!t) { bad |= 8 << z; continue; }
    memcpy(t, DS[z].body, (size_t)DS[z].nbody);
    int k = DS[z].nbody;
    uint64_t back = exe_base + DS[z].at + 6;
    t[k++] = 0xe9; *(int32_t*)(t + k) = (int32_t)((int64_t)back - (int64_t)(uintptr_t)(t + k + 4)); k += 4;
    FlushInstructionCache(GetCurrentProcess(), t, (SIZE_T)k);
    DWORD old;
    if (!VirtualProtect(s2, 6, PAGE_EXECUTE_READWRITE, &old)) { bad |= 8 << z; continue; }
    s2[0] = 0xe9; *(int32_t*)(s2 + 1) = (int32_t)((int64_t)(uintptr_t)t - (int64_t)(uintptr_t)(s2 + 5)); s2[5] = 0x90;
    VirtualProtect(s2, 6, old, &old);
    FlushInstructionCache(GetCurrentProcess(), s2, 6);
  }
  return bad;
}

static int cont_install(uint64_t exe_base)
{
  int n = (int)(sizeof CONT_CALLS / sizeof CONT_CALLS[0]);
  for (int i = 0; i < n; i++) {
    unsigned char* s = (unsigned char*)(uintptr_t)(exe_base + CONT_CALLS[i]);
    if (s[0] != 0xE8 || (uint64_t)(uintptr_t)(s + 5) + *(int32_t*)(s + 1) != exe_base + CONT_RVA) return 2;
  }
  unsigned char* t = near_alloc(exe_base);
  if (!t) return 3;
  t[0] = 0xFF; t[1] = 0x25; *(uint32_t*)(t + 2) = 0; *(uint64_t*)(t + 6) = (uint64_t)(uintptr_t)cont_handler;
  FlushInstructionCache(GetCurrentProcess(), t, 14);
  for (int i = 0; i < n; i++) {
    unsigned char* s = (unsigned char*)(uintptr_t)(exe_base + CONT_CALLS[i]);
    DWORD old;
    if (!VirtualProtect(s, 5, PAGE_EXECUTE_READWRITE, &old)) return 4;
    *(int32_t*)(s + 1) = (int32_t)((int64_t)(uintptr_t)t - (int64_t)(uintptr_t)(s + 5));
    VirtualProtect(s, 5, old, &old);
    FlushInstructionCache(GetCurrentProcess(), s, 5);
  }
  return 0;
}

#define ACTCOMP_RVA  0x150c230
#define POSEL_CALL   0xaf9421
#define POTTL_SITE   0x152ada3
#define POTTL_NATIVE 0x152ad97
#define POTTL_RESUME 0x152adab
static const unsigned char SIG_POTTL[10] = { 0,0,0,0, 0,0,0,0, 0,0 };
typedef uint64_t (*actcomp_fn)(uint64_t, uint64_t, uint64_t, uint64_t);

static int our_po(uint16_t id)
{
  int tie;
  return (is_playoff(id) && id >= 0x400) || new_po(id) || q_added(id) >= 0 || lpre_of(id, &tie) >= 0;
}

static uint64_t po_sel(uint64_t a, uint64_t b, uint64_t c, uint64_t d)
{
  uint64_t r = ((actcomp_fn)(uintptr_t)(g_base + ACTCOMP_RVA))(a, b, c, d);
  uint16_t id = (uint16_t)r;

  g_mr_pick = 0xffff; g_ci_pick = 0xffff;
  if (!our_po(id)) return r;
  unsigned char* rec = get_rec(id);
  if (!rec || *(uint32_t*)(rec + 0x84) != 2) return r;
  if (id < 0x400 && q_added(id) >= 0) {
    g_mr_pick = id; g_mr_pick_comp = *(uint32_t*)(rec + 0x80); g_mr_pick_day = today();
  }
  static int said = 0;
  if (said < 5) { said++; logf("fl26swiss: Match Results -- regulation %u shown as a play-off", id); }
  return (r & ~0xffffULL) | 2;
}

#define PO_SLOTS (8 + MAX_LPRE)
static uint32_t* g_po_tab = 0;
static void po_fill(void)
{
  if (!g_po_tab) return;
  uint32_t v[PO_SLOTS];
  v[0] = UEL_PO; v[1] = UECL_PO;
  for (int i = 3; i < 9; i++) v[i - 1] = g_qreg[i] ? g_qreg[i] : 0xffff;
  for (int i = 0; i < MAX_LPRE; i++) v[8 + i] = i < g_nlpre ? g_lpre[i].reg : 0xffff;
  for (int i = 0; i < PO_SLOTS; i++) g_po_tab[i] = v[i];
}

#define TTL_CALL1 0x152a7e6
#define TTL_CALL2 0x0cae00c
#define TEXTFETCH_RVA 0x1496ca0
typedef void* (*textfetch_fn)(void* str, uint64_t id);
static void* title_text(void* str, uint64_t id, uint64_t phase)
{
  uint32_t t = (uint32_t)id;
  if (t == 0x3a20010u || t == 0x510029u) {
    int ls = libq_alias_stage((uint16_t)phase);
    int f3 = (((uint16_t)phase & 0x3ff) == CONM_LIBQ_REG) &&
             ((uint16_t)phase >> 10) <= 4;

    if (ls || f3) {
      unsigned char qrec[0x200];
      phrec_fn get = (phrec_fn)(uintptr_t)(g_base + PHREC_RVA);
      if (get(CONM_LIBQ_REG, qrec)) t = *(uint32_t*)(qrec + 0x40);
    }
    int qa = (ls || f3) ? -2 : q_added((uint16_t)phase);
    if (qa >= 0 && g_tramp_txtget) {
      static int said = 0;
      if (said < 4) { said++; logf("fl26swiss: match title -- regulation %u named %s qualifying round", (unsigned)(uint16_t)phase, qa / NQ == 1 ? "3rd" : "2nd"); }
      t = qa / NQ == 1 ? QR3_TEXT : QR2_TEXT;
    }
    int pc = po_cup_of((uint16_t)phase);
    if (qa < 0 && pc >= 0 && g_tramp_txtget && kopo_window(pc)) t = KOPO_TEXT;
  }
  return ((textfetch_fn)(uintptr_t)(g_base + TEXTFETCH_RVA))(str, t);
}
static int ttl_install(uint64_t exe_base)
{
  static const uint32_t SITE[2] = { TTL_CALL1, TTL_CALL2 };
  static const unsigned char MOV[2][3] = { { 0, 0, 0 }, { 0, 0, 0 } };
  for (int i = 0; i < 2; i++) {
    unsigned char* c = (unsigned char*)(uintptr_t)(exe_base + SITE[i]);
    if (c[0] != 0xE8 || (uint64_t)(uintptr_t)(c + 5) + *(int32_t*)(c + 1) != exe_base + TEXTFETCH_RVA) return 2;
  }
  unsigned char* t = near_alloc(exe_base);
  if (!t) return 3;
  for (int i = 0; i < 2; i++) {
    unsigned char* s = t + 0x20 * i;
    memcpy(s, MOV[i], 3);
    s[3] = 0xFF; s[4] = 0x25; *(uint32_t*)(s + 5) = 0; *(uint64_t*)(s + 9) = (uint64_t)(uintptr_t)title_text;
  }
  FlushInstructionCache(GetCurrentProcess(), t, 0x40);
  for (int i = 0; i < 2; i++) {
    unsigned char* c = (unsigned char*)(uintptr_t)(exe_base + SITE[i]);
    DWORD old;
    if (!VirtualProtect(c, 5, PAGE_EXECUTE_READWRITE, &old)) return 4;
    *(int32_t*)(c + 1) = (int32_t)((int64_t)(uintptr_t)(t + 0x20 * i) - (int64_t)(uintptr_t)(c + 5));
    VirtualProtect(c, 5, old, &old);
    FlushInstructionCache(GetCurrentProcess(), c, 5);
  }
  return 0;
}

static int po_install(uint64_t exe_base)
{
  unsigned char* call = (unsigned char*)(uintptr_t)(exe_base + POSEL_CALL);
  unsigned char* site = (unsigned char*)(uintptr_t)(exe_base + POTTL_SITE);
  if (call[0] != 0xE8 || (uint64_t)(uintptr_t)(call + 5) + *(int32_t*)(call + 1) != exe_base + ACTCOMP_RVA) return 2;
  if (memcmp(site, SIG_POTTL, 10)) return 2;
  unsigned char* t = near_alloc(exe_base);
  if (!t) return 3;

  t[0] = 0xFF; t[1] = 0x25; *(uint32_t*)(t + 2) = 0; *(uint64_t*)(t + 6) = (uint64_t)(uintptr_t)po_sel;

  g_po_tab = (uint32_t*)(t + 0x400);
  for (int i = 0; i < PO_SLOTS; i++) g_po_tab[i] = 0xffff;
  po_fill();
  unsigned char* s = t + 0x20;
  int n = 0, jn[PO_SLOTS + 2], nj = 0, jo = 0;
  s[n++] = 0x50;
  s[n++] = 0x0f; s[n++] = 0xb7; s[n++] = 0xc6;
  s[n++] = 0x3d; *(uint32_t*)(s + n) = 0x23ff; n += 4;
  s[n++] = 0x0f; s[n++] = 0x87; jo = n; n += 4;

  s[n++] = 0xf6; s[n++] = 0xc4; s[n++] = 0xfc;
  s[n++] = 0x74; int jz = n++;
  s[n++] = 0x25; *(uint32_t*)(s + n) = 0x3ff; n += 4;
  s[n++] = 0x83; s[n++] = 0xf8; s[n++] = 0x02;
  s[n++] = 0x0f; s[n++] = 0x84; jn[nj++] = n; n += 4;
  s[jz] = (unsigned char)(n - (jz + 1));
  s[n++] = 0x25; *(uint32_t*)(s + n) = 0x3ff; n += 4;
  for (int i = 0; i < PO_SLOTS; i++) {
    s[n++] = 0x3b; s[n++] = 0x05;
    *(int32_t*)(s + n) = (int32_t)((unsigned char*)(g_po_tab + i) - (s + n + 4)); n += 4;
    s[n++] = 0x0f; s[n++] = 0x84; jn[nj++] = n; n += 4;
  }
  *(int32_t*)(s + jo) = n - (jo + 4);
  s[n++] = 0x58;
  s[n++] = 0x66; s[n++] = 0x83; s[n++] = 0xee; s[n++] = 0x45;
  s[n++] = 0x66; s[n++] = 0x83; s[n++] = 0xfe; s[n++] = 0x04;
  s[n++] = 0xFF; s[n++] = 0x25; *(uint32_t*)(s + n) = 0; n += 4;
  *(uint64_t*)(s + n) = exe_base + POTTL_RESUME; n += 8;
  for (int i = 0; i < nj; i++) *(int32_t*)(s + jn[i]) = n - (jn[i] + 4);
  s[n++] = 0x58;
  s[n++] = 0xFF; s[n++] = 0x25; *(uint32_t*)(s + n) = 0; n += 4;
  *(uint64_t*)(s + n) = exe_base + POTTL_NATIVE; n += 8;
  FlushInstructionCache(GetCurrentProcess(), t, 0x400 + 4 * PO_SLOTS);
  DWORD old;
  if (!VirtualProtect(call, 5, PAGE_EXECUTE_READWRITE, &old)) return 4;
  *(int32_t*)(call + 1) = (int32_t)((int64_t)(uintptr_t)t - (int64_t)(uintptr_t)(call + 5));
  VirtualProtect(call, 5, old, &old);
  FlushInstructionCache(GetCurrentProcess(), call, 5);
  if (!VirtualProtect(site, 8, PAGE_EXECUTE_READWRITE, &old)) return 4;
  site[0] = 0xE9; *(int32_t*)(site + 1) = (int32_t)((int64_t)(uintptr_t)s - (int64_t)(uintptr_t)(site + 5));
  site[5] = site[6] = site[7] = 0x90;
  VirtualProtect(site, 8, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, 8);
  return 0;
}

#define GRP_GROUP 0x3a20013u
#define GRP_STAGE 0x3a20011u

typedef struct { uint32_t rva, text; int kind; } grp_site_t;
static const grp_site_t GRP_SITES[] = {
  { 0xaf5384,  GRP_GROUP, 4 }, { 0xaf54b4,  GRP_GROUP, 3 }, { 0xca5d8c, GRP_GROUP, 0 },
  { 0xcb9e2d,  GRP_GROUP, 0 }, { 0x12aaf3e, GRP_GROUP, 2 }, { 0x152a75c, GRP_STAGE, 1 } };
#define GRP_N ((int)(sizeof GRP_SITES / sizeof GRP_SITES[0]))

static int lp_ours(uint32_t id)
{
  if (id > 0xffff || (id >> 10) > 8) return 0;
  for (int i = 0; i < g_nreg; i++) if ((g_reg[i] & 0x3ff) == (id & 0x3ff)) return 1;
  return 0;
}

static int grp_one_big(const unsigned char* w, int vec, int rows_known)
{
  if (!w || IsBadReadPtr(w + vec, 16)) return 0;
  const unsigned char* b = *(unsigned char* const*)(w + vec);
  const unsigned char* e = *(unsigned char* const*)(w + vec + 8);
  if (!b || e - b != 24) return 0;
  if (!rows_known) return 1;
  const unsigned char* rb = *(unsigned char* const*)b;
  const unsigned char* re = *(unsigned char* const*)(b + 8);
  return rb && re > rb && (re - rb) % 0x28 == 0 && (re - rb) / 0x28 >= 24;
}

static uint32_t grp_text(uint32_t text, uint64_t arg, const char* letter, uint32_t site)
{
  if (!g_tramp_txtget || !g_nreg) return text;
  int kind = GRP_SITES[site].kind;
  uint32_t reg = kind >= 3 ? 0xffffffffu : (uint32_t)arg;
  if (text == GRP_GROUP) {
    if (!letter || letter[0] != 'A' || letter[1]) return text;
    if (kind >= 3) {
      int big = grp_one_big((const unsigned char*)(uintptr_t)arg, kind == 3 ? 0xa0 : 0xb0, kind == 3);
      static int said_w = 0;
      if (said_w < 6) { said_w++; logf("fl26swiss: Group A at %llx -- the shown phase is %s",
          (unsigned long long)(0x140000000ull + GRP_SITES[site].rva), big ? "one group of 24+ (League Phase)" : "not ours"); }
      return big ? LP_TEXT : text;
    }
    if (reg == 0xffffffffu) {
      unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
      unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
      if (!blk) return text;
      reg = (uint16_t)((actcomp_fn)(uintptr_t)(g_base + ACTCOMP_RVA))(*(uint32_t*)(blk + LIBQ_SELCOMP_OFF),
                                                                       *(uint16_t*)(blk + TODAY_OFF), 0, 0);
    }
  }
  int ours = lp_ours(reg);
  static int said = 0;
  if (said < 12 && (text == GRP_GROUP || ours)) {
    said++;
    logf("fl26swiss: %s at %llx for regulation %u -> %s", text == GRP_GROUP ? "Group A" : "Group stage",
         (unsigned long long)(0x140000000ull + GRP_SITES[site].rva), reg, ours ? "League Phase" : "kept");
  }
  return ours ? LP_TEXT : text;
}

static int grp_install(uint64_t exe_base)
{
  for (int i = 0; i < GRP_N; i++) {
    unsigned char* s = (unsigned char*)(uintptr_t)(exe_base + GRP_SITES[i].rva);
    if (s[0] != 0xBA || *(uint32_t*)(s + 1) != GRP_SITES[i].text) return 2;
  }
  unsigned char* t = near_alloc(exe_base);
  if (!t) return 3;
  unsigned char* stub[GRP_N];
  int n = 0;
  for (int i = 0; i < GRP_N; i++) {
    stub[i] = t + n;
    t[n++] = 0x50; t[n++] = 0x51;
    t[n++] = 0x41; t[n++] = 0x50; t[n++] = 0x41; t[n++] = 0x51;
    t[n++] = 0x41; t[n++] = 0x52; t[n++] = 0x41; t[n++] = 0x53;
    t[n++] = 0x48; t[n++] = 0x83; t[n++] = 0xec; t[n++] = 0x28;
    t[n++] = 0xb9; *(uint32_t*)(t + n) = GRP_SITES[i].text; n += 4;
    if (GRP_SITES[i].kind == 1) { t[n++] = 0x0f; t[n++] = 0xb7; t[n++] = 0xd6; }
    else if (GRP_SITES[i].kind == 2) { t[n++] = 0x41; t[n++] = 0x0f; t[n++] = 0xb7; t[n++] = 0x55; t[n++] = 0xf0; }
    else if (GRP_SITES[i].kind == 3) { t[n++] = 0x48; t[n++] = 0x89; t[n++] = 0xf2; }
    else if (GRP_SITES[i].kind == 4) { t[n++] = 0x4c; t[n++] = 0x89; t[n++] = 0xf2; }
    else { t[n++] = 0xba; *(uint32_t*)(t + n) = 0xffffffffu; n += 4; }
    t[n++] = 0x41; t[n++] = 0xb9; *(uint32_t*)(t + n) = (uint32_t)i; n += 4;
    t[n++] = 0x48; t[n++] = 0xb8; *(uint64_t*)(t + n) = (uint64_t)(uintptr_t)grp_text; n += 8;
    t[n++] = 0xff; t[n++] = 0xd0;
    t[n++] = 0x48; t[n++] = 0x83; t[n++] = 0xc4; t[n++] = 0x28;
    t[n++] = 0x89; t[n++] = 0xc2;
    t[n++] = 0x41; t[n++] = 0x5b; t[n++] = 0x41; t[n++] = 0x5a;
    t[n++] = 0x41; t[n++] = 0x59; t[n++] = 0x41; t[n++] = 0x58;
    t[n++] = 0x59; t[n++] = 0x58; t[n++] = 0xc3;
  }
  FlushInstructionCache(GetCurrentProcess(), t, n);
  for (int i = 0; i < GRP_N; i++) {
    unsigned char* s = (unsigned char*)(uintptr_t)(exe_base + GRP_SITES[i].rva);
    DWORD old;
    if (!VirtualProtect(s, 5, PAGE_EXECUTE_READWRITE, &old)) return 4;
    s[0] = 0xE8; *(int32_t*)(s + 1) = (int32_t)((int64_t)(uintptr_t)stub[i] - (int64_t)(uintptr_t)(s + 5));
    VirtualProtect(s, 5, old, &old);
    FlushInstructionCache(GetCurrentProcess(), s, 5);
  }
  return 0;
}

#define CIV_VTBL     0x2689d98
#define CIMENU_RVA   0x151f5f0
#define CIPUSH_RVA   0x152c9e0
#define CISEL_RVA    0x0e3d310
#define KOLIST_CALL  0x0af98c9
#define KOLIST_RVA   0x1548120
#define SCHED_SITE   0x0cae1db
#define SCHED_TEXT   0x0cae217
#define SCHED_C2     0x0cae1e0
#define SCHED_NOT2   0x0cae1f4
#define TITLE_SITE   0x152a9e7
#define TITLE_R16    0x152aa31
#define TITLE_C2     0x152a9ed
#define TITLE_NOT2   0x152aa09
static const unsigned char SIG_CIMENU[17] = {
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
static const unsigned char SIG_CISEL[20] = {
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
static const unsigned char SIG_SCHED[5]  = { 0, 0, 0, 0, 0 };
static const unsigned char SIG_SCHEDT[5] = { 0, 0, 0, 0, 0 };
static const unsigned char SIG_TITLE[6]  = { 0, 0, 0, 0, 0, 0 };
static const unsigned char SIG_TITLER[7] = { 0, 0, 0, 0, 0, 0, 0 };

static int ccup_cont_ko(uint16_t reg)
{
  for (int k = 0; k < g_nccup; k++) {
    const ccup_t* c = &g_ccup[k];
    if (c->groups && !c->like && reg == c->ko) return 1;
  }
  return 0;
}

static int uefa_ko_of(uint16_t reg)
{
  for (int ci = 0; ci < 3; ci++) {
    const cup_t* c = &CUPS[ci];
    if (cup_on(ci) && ((reg & 0x3ff) == c->ko && (reg >> 10) <= 16) && (lp_ours(c->league) || lp_ours(c->row))) return ci;
  }
  return -1;
}

static uint32_t g_kotext_n = 0;
static uint32_t ko_text(uint32_t comp, uint32_t reg, uint32_t clubs, const char* where)
{
  uint32_t n = 0;
  if (uefa_ko_of((uint16_t)reg) >= 0) n = 16;
  else if (ccup_cont_ko((uint16_t)reg)) n = clubs & 0x7f;
  if (!n) return 0;
  uint32_t t = n > 16 ? 0x3a20018u : n > 8 ? 0x3a20019u : n > 4 ? 0x3a2001bu : n > 2 ? 0x3a2001cu : 0x3a2001du;
  if (g_kotext_n++ < 6)
    logf("fl26swiss: %s -- knockout %u (competition %u, %u clubs): first round named %s", where, reg, comp, n,
         t == 0x3a20019u ? "Round of 16" : t == 0x3a20018u ? "Round of 32" : t == 0x3a2001bu ? "Quarter-finals" :
         t == 0x3a2001cu ? "Semi-finals" : "Final");
  return t;
}
uint64_t ko_sched_text(uint64_t comp, uint64_t reg, uint64_t clubs, uint64_t prev)
{
  (void)prev;
  return ko_text((uint32_t)comp, (uint32_t)(uint16_t)reg, (uint32_t)clubs, "schedule");
}
uint64_t ko_title_r16(uint64_t comp, uint64_t reg, uint64_t clubs, uint64_t prev)
{
  (void)prev;
  return ko_text((uint32_t)comp, (uint32_t)(uint16_t)reg, (uint32_t)clubs, "match title") == 0x3a20019u;
}

typedef uint64_t (*kolist_fn)(uint64_t reg);
static uint32_t g_kolist_n = 0;
uint64_t kolist_test(uint64_t reg)
{
  uint16_t id = (uint16_t)reg;
  if ((id == UECL_KO && (lp_ours(UECL_REG) || lp_ours(UECL_ROW))) || ccup_cont_ko(id)) {
    if (g_kolist_n++ < 6) logf("fl26swiss: Competition Info -- knockout %u shown as a list, not a bracket", (unsigned)id);
    return 1;
  }
  return ((kolist_fn)(uintptr_t)(g_base + KOLIST_RVA))(reg);
}

typedef struct { uint32_t type; uint8_t en; uint8_t pad[3]; uint32_t text; uint32_t pad2;
                 char buf[16]; uint64_t size, cap; } ci_item_t;
_Static_assert(sizeof(ci_item_t) == 0x30, "Competition Info item is 0x30 bytes");
typedef struct { ci_item_t *b, *e, *c; } ci_vec_t;
typedef uint64_t (*cimenu_fn)(ci_vec_t* v, uint32_t* comp, uint64_t flag);
typedef void (*cipush_fn)(ci_vec_t* v, const ci_item_t* it);
typedef unsigned char* (*cisel_fn)(unsigned char* menu);
unsigned char* g_tramp_cimenu = 0;
unsigned char* g_tramp_cisel = 0;
#define CI_MAX 32
static ci_vec_t* g_ci_vec = 0;
static int g_ci_n = 0;
static uint16_t g_ci_reg[CI_MAX];
static uint32_t g_ci_comp = 0xffffffffu, g_ci_menu_n = 0, g_ci_sel_n = 0;

static void kc_menu(ci_vec_t* v, int cp)
{
    static const struct { uint32_t type, text; const char* flow; } W0[7] = {
    { 0x0, KCI_TEXT, "playoff" }, { 0x0, KCE_TEXT, "playoff" }, { 0x7, 0x1a00d6, "goalranking" },
    { 0x8, 0x1a00d7, "assistranking" }, { 0xa, 0x1a00e9, "personaltitle" }, { 0xb, KCT_TEXT, "besteleven" },
    { 0x9, 0x2bc01f5, "regulations" } };
  typedef struct { uint32_t type, text; const char* flow; } w_t;
  w_t W[7]; memcpy(W, W0, sizeof W);
  const int NW = 7;
  int had = (int)(v->e - v->b);

  int native_en[16]; for (int k = 0; k < 16; k++) native_en[k] = -1;
  for (int k = 0; k < had; k++) if (v->b[k].type < 16) native_en[v->b[k].type] = v->b[k].en;
  for (int k = had; k < NW; k++) {
    ci_item_t it; memset(&it, 0, sizeof it); it.cap = 15;
    ((cipush_fn)(uintptr_t)(g_base + CIPUSH_RVA))(v, &it);
  }
  int n = (int)(v->e - v->b);
  int ok = n >= NW;
  for (int k = 0; k < n && ok; k++) if (v->b[k].cap != 15) ok = 0;
  if (ok) {
    for (int k = 0; k < NW; k++) {
      ci_item_t* it = &v->b[k];
      size_t len = strlen(W[k].flow);
      it->type = W[k].type; it->text = W[k].text;
      it->en = (W[k].type == 0xa || W[k].type == 0xb) ? (uint8_t)(native_en[W[k].type] > 0) : 1;
      memset(it->buf, 0, sizeof it->buf); memcpy(it->buf, W[k].flow, len); it->size = len; it->cap = 15;
    }
    v->e = v->b + NW;
    for (int k = 0; k < 2; k++) {
      if (cp == CP_BR_BASE + 3) {
        uint16_t regs[KCPG_MAX]; uint8_t kinds[KCPG_MAX], rounds[KCPG_MAX];
        v->b[k].en = cp_entries(cp, k, regs, kinds, rounds, KCPG_MAX) > 0;
        continue;
      }
      int any = 0;
      for (int r = k ? 3 : 0; r <= (k ? KC_ROUNDS - 1 : 2) && !any; r++)
        for (int c = 0; c < KC_CHUNKS && KC_KIND[r][c] && !any; c++) {
          unsigned char* rnd = kc_rnd(KC_KIND[r][c]);
          if (rnd && kc_fresh(rnd)) any = 1;
        }
      v->b[k].en = (uint8_t)any;
    }
    g_kc_menu_live = 1; g_cp = cp;
  }
  static int said_kcm = 0;
  if (said_kcm++ < 4) logf("fl26swiss: Competition Info -- kcup menu %s (%d native item(s), %d now)",
                           ok ? "rebuilt: Fase inicial, Fase eliminatoria, Gols, Assistencias, Titulos, Time do torneio, Regras" : "LEFT AS IT WAS (a long string)",
                           had, (int)(v->e - v->b));
}
static int lph_menu(ci_vec_t* v, uint32_t comp);

#define CIMENU2_RVA 0x1520040
typedef uint64_t (*cimenu2_fn)(ci_vec_t* v, uint16_t* reg, uint64_t flag);
unsigned char* g_tramp_cimenu2 = 0;
static void br_stats_menu(ci_vec_t* menu, uint16_t reg);
static void br_grey_dead(ci_vec_t* menu, uint32_t comp);
static const brreg_t* br_comp_groups(uint32_t comp);
uint64_t ci_menu2_handler(ci_vec_t* v, uint16_t* reg, uint64_t flag)
{
  g_in_cimenu2++;
  uint64_t r = ((cimenu2_fn)(uintptr_t)g_tramp_cimenu2)(v, reg, flag);
  g_in_cimenu2--;
  g_kc_menu_live = 0;
  lph_unswap("menu built (one regulation)");
  g_lph_vec = 0; g_lph_pick = -1; g_lph_std = 0xffff;
  lph_fase_menu(reg ? reg_comp(*reg) : 0xffffffffu);
  int cp = reg ? cp_of_reg(*reg) : -1;
  if (cp >= 0 && v && v->b && v->e >= v->b) kc_menu(v, cp);
  else if (reg && v && v->b && v->e > v->b && g_tramp_txtget) {

    uint32_t comp = reg_comp(*reg);
    g_lph_menu_reg = *reg;
    int ok = lph_menu(v, comp);
    static int said = 0;
    if (said++ < 8) logf("fl26swiss: lphase -- menu of reg %u (comp %u, Info Database): %s", (unsigned)*reg, comp, ok ? "ours" : "not ours");
  }
  if (reg) br_stats_menu(v, *reg);
  if (reg && v && v->b && v->e > v->b) br_grey_dead(v, reg_comp(*reg));
#ifdef HOM0133_SONDA
  if (reg && v && v->b) { void br_sonda_menu(ci_vec_t*, uint32_t); void br_varredura(uint64_t); br_varredura(flag); br_sonda_menu(v, reg_comp(*reg)); }
#endif
  return r;
}

static int lph_live_groups(uint32_t comp, uint16_t* out, int cap);
static int lph_set_of(uint32_t comp, uint16_t* out, int cap);

static void lph_item_liga(ci_item_t* it, int i)
{
  uint16_t rid = g_lph[i].reg;
  if (!internas_oculta(rid) && rid != g_lph[i].host) return;
  it->type = 1;
  memset(it->buf, 0, sizeof it->buf); memcpy(it->buf, "standingsleague", 15); it->size = 15; it->cap = 15;
  it->en = (uint8_t)lph_tabela_propria(i);
}

static void lph_fase_pagina_liga(ci_item_t* it, uint32_t comp, uint16_t rid, uint16_t host)
{
  const brreg_t* g = it->type == 2 && rid != host ? br_comp_groups(comp) : 0;
  if (!g || (uintptr_t)g < (uintptr_t)brreg || (uintptr_t)g >= (uintptr_t)(brreg + brreg_count)) return;
  static int said = 0;
  if (said++ < 8) logf("fl26swiss: lphase -- phase item on the league page, not the group screen (REV1012-01-RT)");
  it->type = 1;
  memset(it->buf, 0, sizeof it->buf); memcpy(it->buf, "standingsleague", 15); it->size = 15;
}

static int lph_ko_nativo(const ci_vec_t* v, int n, uint32_t comp, uint16_t reg)
{
  int k = 0;
  while (k < n && v->b[k].type != 5 && v->b[k].type != 6) k++;
  if (k == n) return -1;
  uint32_t c = comp;
  uint16_t ko = (uint16_t)((phkind_fn)(uintptr_t)(g_base + PHKIND_RVA))(&c, 3);
  if (ko == 0xffff) ko = (uint16_t)((phkind_fn)(uintptr_t)(g_base + PHKIND_RVA))(&c, 4);
  return ko == reg ? k : -1;
}

static unsigned br_table_rows(uint16_t reg);
static uint16_t br_liga_hospedeira(uint32_t comp)
{
  uint16_t h = 0xffff, fora = 0xffff;
  for (int i = 0; i < g_nlph; i++) {
    uint16_t x = g_lph[i].host;
    if (x == h || x == fora) continue;
    if (reg_comp(x) != comp) { fora = x; continue; }
    if (h != 0xffff) return 0xffff;
    h = x;
  }
  return h != 0xffff && br_table_rows(h) ? h : 0xffff;
}

static int br_fase_secundaria(uint16_t reg)
{
  for (int i = 0; i < g_nlph; i++)
    if (g_lph[i].reg == reg && g_lph[i].text == 5 && g_lph[i].host != reg)
      return br_liga_hospedeira(reg_comp(reg)) == g_lph[i].host;
  return 0;
}
static int lph_menu(ci_vec_t* v, uint32_t comp)
{
  int add = 0;
  int grouped = 0, set = 0;
  uint32_t conj_vistos = 0, conj_feitos = 0;
#define LPH_CONJ_BIT(t) (1u << ((((t) >> 4) & 15) * 2 + (((t) & 15) == 7)))
  for (int i = 0; i < g_nlph; i++)
    if (lph_no_menu(i, comp)) {
      if (lph_conj_t(g_lph[i].text)) { if (!(conj_vistos & LPH_CONJ_BIT(g_lph[i].text))) add++; conj_vistos |= LPH_CONJ_BIT(g_lph[i].text); }
      else if (g_lph[i].text == 3) grouped = 1;
      else if (g_lph[i].text == 4) { if (!set) add++; set = 1; }
      else add++;
    }
  if (grouped) { uint16_t rg[72]; grouped = lph_live_groups(comp, rg, 72) > 1; }
  if (!grouped && br_comp_groups(comp) && lpmenu_grupos(br_comp_groups(comp)->league) &&
      !br_fase_secundaria(br_comp_groups(comp)->league)) grouped=1;
  ci_item_t primeiro = v->e > v->b ? v->b[0] : (ci_item_t){0};

  if (grouped && v->e > v->b && v->b[0].cap == 15) {
    v->b[0].type = 2;
    v->b[0].en = 1;
    memset(v->b[0].buf, 0, sizeof v->b[0].buf); memcpy(v->b[0].buf, "standings", 9); v->b[0].size = 9;
  }
  if (!add) return grouped;
  int n = (int)(v->e - v->b);

  if (n < 1) return 0;
  if (n + add > LPH_MENU_MAX) {
    static int warned = 0;
    if (warned++ < 4) logf("fl26swiss: lphase -- comp %u: %d native + %d phase item(s) > %d; only the first %d phase item(s)",
                           comp, n, add, LPH_MENU_MAX, LPH_MENU_MAX - n);
    add = LPH_MENU_MAX - n;
    if (add <= 0) return 0;
  }
  int map_cp[32], map_pk[32]; uint16_t map_std[32]; uint8_t map_conj[32];
  for (int k = 0; k < 32; k++) { map_cp[k] = -1; map_pk[k] = 0; map_std[k] = 0xffff; map_conj[k] = 0; }

  int pos = 1;
  char items[200]; int o = 0;
  for (int k = 0; k < n && o < 180; k++)
    o += snprintf(items + o, sizeof items - o, " %u/%u/%.15s", v->b[k].type, v->b[k].en, v->b[k].cap == 15 ? v->b[k].buf : "-");
  int pushed = 0;
  int set_done = 0;
  ci_item_t ko_it; int ko_cp = -1;
  for (int i = 0; i < g_nlph; i++) {
    if (!lph_no_menu(i, comp) || g_lph[i].text == 3) continue;
    if (g_lph[i].text == 4 && set_done) continue;
    if (lph_conj_t(g_lph[i].text) && (conj_feitos & LPH_CONJ_BIT(g_lph[i].text))) continue;
    if (lph_conj_t(g_lph[i].text)) conj_feitos |= LPH_CONJ_BIT(g_lph[i].text);
    if (pushed >= add) break;
    pushed++;
    ci_item_t it; memset(&it, 0, sizeof it);
    int cp = -1;
    if (lph_conj_t(g_lph[i].text)) {
      uint8_t t = g_lph[i].text;
      uint32_t tx = lpn_text((uint16_t)(0xff00u | t));
      if ((t & 15) == 6) {
        it = v->b[0];
        if (it.cap != 15) continue;
        it.type = 2;
        memset(it.buf, 0, sizeof it.buf); memcpy(it.buf, "standings", 9); it.size = 9;
        it.text = tx ? tx : GRA_TEXT;
        uint16_t lg[72];
        it.en = lph_conj_ligas(t, lg, 72) >= 1;
      } else {
        cp = LPH_CONJ_CP + ((t >> 4) & 15);
        uint16_t rg[KCPG_MAX]; uint8_t kd[KCPG_MAX], rd[KCPG_MAX];
        it.type = 0; it.text = tx ? tx : PLO_TEXT;
        it.en = (uint8_t)(cp_entries(cp, 0, rg, kd, rd, KCPG_MAX) > 0);
        memcpy(it.buf, "playoff", 8); it.size = 7; it.cap = 15;
      }
    } else if (g_lph[i].text == 4) {
      set_done = 1;
      it = v->b[0];
      if (it.cap != 15) continue;
      it.type = 2;
      memset(it.buf, 0, sizeof it.buf); memcpy(it.buf, "standings", 9); it.size = 9;
      uint32_t tx = lpn_text((uint16_t)(0x8000u | g_lph[i].host));
      if (tx) it.text = tx;
      uint16_t groups[72];
      it.en = lph_set_of(comp, groups, 72) >= 2;
    } else if (g_lph[i].text == 5) {
      it = lpmenu_tem(g_lph_menu_reg) ? primeiro : v->b[0];
      if (it.cap != 15) continue;
      lph_fase_pagina_liga(&it, comp, g_lph[i].reg, g_lph[i].host);
      unsigned char* phase = get_rec(g_lph[i].reg);
      const br_state_pool_t* pool = br_state_pool_for(g_lph[i].reg);
      it.text = lpn_text(g_lph[i].reg) ? lpn_text(g_lph[i].reg) : GRA_TEXT;
      uint16_t rid=g_lph[i].reg;
      unsigned width=pool?pool->count:sro_largura(rid);
      if (ch3_proprio(rid) && rid!=CH3_BASE && rid!=CH3_KO) width=7;
      if (caliente_proprio(rid) && rid!=CALIENTE_CUP) width=17;
      if (cotorneo_proprio(rid) && rid!=COTORNEO_KO) width=8;
      if (apf_nb_propria(rid) && rid<=APF_NB_OITO) width=apf_nb_larguras[rid-APF_NB_BASE];
      if (asc_ec_proprio(rid)) width=asc_ec_larguras[rid-ASC_EC_A];
      if (liga3_proprio(rid) && rid>=62976 && rid<=62983) width=liga3_largura(rid-62976,orc_cal_year());
      if (!width) lph_item_liga(&it, i);
      it.en = phase && width && rec_count(phase) == width &&
              br_reg_matches(g_lph[i].reg, orc_cal_year(), 0) > 0;
      if (!width && phase && lph_tabela_propria(i)) it.en = 1;

      unsigned char* hrec = get_rec(g_lph[i].host);
      uint16_t ps = phase ? *(const uint16_t*)(phase + 0x2fc) : 0xffff, hs = hrec ? *(const uint16_t*)(hrec + 0x2fc) : 0xffff;
      if (ps != 0xffff && ps < (hs != 0xffff ? hs : orc_cal_year())) it.en = 0;
      const brreg_t* gcfg = br_comp_groups(comp);
      if (gcfg && gcfg->league == rid && br_fase_secundaria(rid)) {
        it.type = 2;
        memset(it.buf, 0, sizeof it.buf); memcpy(it.buf, "standings", 9); it.size = 9;
        it.en = (uint8_t)br_make_group_view(gcfg);
      }
    } else {
      for (int k = 0; k < g_nccup; k++) if (g_ccup[k].ko == g_lph[i].reg) cp = CP_CC_BASE + k;
      if (cp < 0) cp = br_cp_of(g_lph[i].reg);
      if (cp < 0) continue;
      int kn = lph_ko_nativo(v, n, comp, g_lph[i].reg);
      if (cp >= LPH_GEN_CP && cp < LPH_GEN_CP + LPH_GEN_MAX && kn >= 0 && v->b[kn].en) continue;
      uint16_t rg[8]; uint8_t kd[8], rd[8];
      it.type = 0; it.text = g_lph[i].text == 2 ? PLO_TEXT : PPO_TEXT;
      if (lpn_text(g_lph[i].reg)) it.text = lpn_text(g_lph[i].reg);
      it.en = (uint8_t)(cp_entries(cp, 0, rg, kd, rd, 8) > 0);
      if (it.en && cp >= CP_BR_BASE && cp < BR_LOCAL_CP)
        it.en = br_reg_matches(g_lph[i].reg, orc_cal_year(), 0) > 0;
      memcpy(it.buf, "playoff", 8); it.size = 7; it.cap = 15;
      if (kn >= 0 && !v->b[kn].en && v->b[kn].cap == 15 && ko_cp < 0) { ko_it = it; ko_cp = cp; continue; }
    }
    ((cipush_fn)(uintptr_t)(g_base + CIPUSH_RVA))(v, &it);
    int m = (int)(v->e - v->b);
    if (m != n + 1) { logf("fl26swiss: lphase -- item not added (vector %d -> %d)", n, m); break; }
    ci_item_t last = v->b[m - 1];
    memmove(v->b + pos + 1, v->b + pos, (size_t)(m - 1 - pos) * sizeof(ci_item_t));
    v->b[pos] = last;
    memmove(map_cp + pos + 1, map_cp + pos, (size_t)(n - pos) * sizeof map_cp[0]);
    memmove(map_pk + pos + 1, map_pk + pos, (size_t)(n - pos) * sizeof map_pk[0]);
    memmove(map_std + pos + 1, map_std + pos, (size_t)(n - pos) * sizeof map_std[0]);
    memmove(map_conj + pos + 1, map_conj + pos, (size_t)(n - pos) * sizeof map_conj[0]);
    map_cp[pos] = cp; map_pk[pos] = 0; map_std[pos] = g_lph[i].text == 5 ? g_lph[i].reg : g_lph[i].text == 4 ? 0xfffe : 0xffff;
    if (lph_conj_t(g_lph[i].text) && (g_lph[i].text & 15) == 6) { map_std[pos] = 0xfffd; map_conj[pos] = g_lph[i].text; }
    n = m; pos++;
  }

  for (int k = 0; ko_cp >= 0 && k < n && k < 32; k++)
    if ((v->b[k].type == 5 || v->b[k].type == 6) && !v->b[k].en && v->b[k].cap == 15) {
      v->b[k] = ko_it;
      map_cp[k] = ko_cp; map_pk[k] = 0; map_std[k] = 0xffff; map_conj[k] = 0;
      static int said_ko = 0;
      if (said_ko++ < 12) logf("fl26swiss: lphase -- comp %u: the grey Knockout Phase item replaced by ours (cp %d, %s)",
                               comp, ko_cp, ko_it.en ? "lit" : "grey");
      break;
    }
  memcpy(g_lph_cp, map_cp, sizeof map_cp); memcpy(g_lph_pk, map_pk, sizeof map_pk); memcpy(g_lph_sreg, map_std, sizeof map_std);
  memcpy(g_lph_conj_map, map_conj, sizeof map_conj);
  g_lph_n = n; g_lph_vec = v; g_lph_comp = comp;
  static int said = 0;
  if (said++ < 12) logf("fl26swiss: lphase -- menu of comp %u: %d phase item(s) added; native items:%s", comp, add, items);
  return 1;
}

static const char* lpn_name(uint16_t reg)
{
  for (int k = 0; k < g_nlpn; k++) if (g_lpn[k].reg == reg) return g_lpn[k].name;
  static char buf[16]; snprintf(buf, sizeof buf, "%u", (unsigned)reg); return buf;
}

static int lph_groups_of(uint32_t comp, uint16_t* out, int cap)
{
  uint16_t host = 0; int n = 0;
  for (int i = 0; i < g_nlph && !host; i++) if (g_lph[i].text == 3 && reg_comp(g_lph[i].host) == comp) host = g_lph[i].host;
  if (!host) return 0;
  out[n++] = host;
  for (int i = 0; i < g_nlph && n < cap; i++) if (g_lph[i].text == 3 && g_lph[i].host == host && find_rec(g_lph[i].reg)) out[n++] = g_lph[i].reg;
  return n;
}

static int lph_live_groups(uint32_t comp, uint16_t* out, int cap)
{
  int n = lph_groups_of(comp, out, cap), k = n > 0 ? 1 : 0;
  if (n == 16 && g_br_catalog_count >= 4 && out[0] == g_br_catalog[3]) return n;
  for (int i = 1; i < n; i++) {
    if (g_br_catalog_count >= 3 && out[0] == g_br_catalog[2]) {
      unsigned char* host = get_rec(out[0]);
      int year = host ? *(uint16_t*)(host + 0x2fc) : 0;
      int active = 0;
      for (int j = 0; j < g_nbsh; j++)
        if (out[i] == g_bsh_reg[j] && year >= g_bsh_from[j]) active = 1;
      if (!active) continue;
    }
    unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(out[i]);
    if (t && *(uint32_t*)(t + 0x3c0) > 0) out[k++] = out[i];
  }
  return k;
}

static int lph_set_of(uint32_t comp, uint16_t* out, int cap)
{
  int year = orc_cal_year();
  int n = 0;
  for (int i = 0; i < g_nlph && n < cap; i++) {
    uint16_t reg = g_lph[i].reg;
    if (g_lph[i].text != 4 || reg_comp(g_lph[i].host) != comp) continue;
    unsigned char* rec = get_rec(reg);
    if (!rec || *(const uint16_t*)(rec + 0x2fc) != year || !rec_count(rec)) continue;
    unsigned char* table = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(reg);
    if (table && *(const uint32_t*)(table + 0x3c0)) out[n++] = reg;
  }
  return n;
}

#define GRPLIST_CALL_RVA 0xaf6213
#define PGLIST_RVA 0x1542300
typedef void (*pglist_fn)(void* vec, int* comp, uint64_t kind, uint64_t p4);
typedef void (*push16_fn)(void* vec, const uint16_t* v);
void grplist_handler(void* vec, int* comp, uint64_t kind, uint64_t p4)
{
  br_group_config=NULL;
  if (comp && kind == 2) {
    uint16_t rg[72]; int n;
    const brreg_t* regional=br_comp_groups((uint32_t)*comp);
    int conj = g_lph_std == 0xfffd && g_lph_conj && g_lph_comp == (uint32_t)*comp && GetTickCount() - g_lph_std_tick < 600000u;
    if (conj) n = lph_conj_ligas(g_lph_conj, rg, 72);
    else if (regional && br_make_group_view(regional)) {
      br_group_config=regional;
      n=regional->ngroups;
      for (int k=0;k<n;k++) rg[k]=regional->league;
    } else if (g_lph_std == 0xfffe && g_lph_comp == (uint32_t)*comp &&
               GetTickCount() - g_lph_std_tick < 600000u) n = lph_set_of((uint32_t)*comp, rg, 72);
    else n = lph_live_groups((uint32_t)*comp, rg, 72);
    if (n > 1 || (conj && n == 1)) {
      for (int k = 0; k < n; k++) ((push16_fn)(uintptr_t)(g_base + PUSH16_RVA))(vec, &rg[k]);
      memcpy(g_gs_regs, rg, sizeof rg[0] * (size_t)n); g_gs_n = n; g_gs_tick = GetTickCount();
      static int said = 0;
      if (said++ < 8) logf("fl26swiss: groups screen -- comp %d: league %u and %d group league(s)", *comp, (unsigned)rg[0], n - 1);
      static int said2 = 0;
      if (said2++ < 4) {
        char line[900]; int q = 0;
        for (int k = 0; k < n && q < 860; k++) {
          unsigned char* rec = find_rec(rg[k]);
          unsigned char* t = ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(rg[k]);
          q += snprintf(line + q, sizeof line - (size_t)q, " %u:%u/%u", (unsigned)rg[k], rec ? rec_count(rec) : 0u,
                        t ? *(uint32_t*)(t + 0x3c0) : 0u);
        }
        logf("fl26swiss: groups screen -- list/table rows:%s", line);
      }
      return;
    }
  }
  g_gs_n = 0;
  ((pglist_fn)(uintptr_t)(g_base + PGLIST_RVA))(vec, comp, kind, p4);
}

#define PLIST_RVA 0xb08e20
#define PLIST_CALL1_RVA 0xb09388
#define PLIST_CALL2_RVA 0xb094ce
typedef void (*plist_fn)(void* self, void* out, void* regs);
typedef void (*plist_reserve_fn)(uint32_t** out, uint64_t count);

static int br_participant_page(void* self, uint32_t** out, const uint32_t* ids, unsigned total)
{
  if (!self || !out || !total || total > BRCUP_ENTRANTS) return 0;
  unsigned char* page = self;
  unsigned page_size = *(unsigned*)(page + 0xd8);
  if (!page_size || page_size > BRCUP_ENTRANTS) return 0;
  unsigned pages = (total + page_size - 1) / page_size;
  unsigned current = *(unsigned*)(page + 0xbc);
  if (current < 1) current = 1;
  if (current > pages) current = pages;
  unsigned first = (current - 1) * page_size;
  unsigned count = total - first;
  if (count > page_size) count = page_size;
  uint32_t handles[BRCUP_ENTRANTS];
  for (unsigned i = 0; i < count; i++) {
    handles[i] = br_registered_team(ids[first + i]);
    if (!handles[i]) return 0;
  }
  out[1] = out[0];
  if (!out[0] || (size_t)(out[2] - out[0]) < count)
    ((plist_reserve_fn)(uintptr_t)(g_base + 0x406b80))(out, count);
  memcpy(out[0], handles, count * sizeof(*handles));
  out[1] = out[0] + count;
  *(unsigned*)(page + 0xb8) = pages;
  *(unsigned*)(page + 0xbc) = current;
  return 1;
}

static int br_direct_participants(unsigned reg, void* self, uint32_t** out)
{
  if (reg == PA_GRAO) {
    int year = orc_cal_year();
    for (int i = 0; i < brreg_count; i++) {
      brreg_t elite = brreg[i];
      if (elite.league != PA_LIGA || elite.cup != PA_FINAIS || !brreg_in_year(&elite, year)) continue;
      elite.year = (uint16_t)year;
      br_row_t rows[6];
      uint32_t ids[6];
      unsigned quarters = br_para_eliminated(&elite, 0, rows);
      if (quarters != 4) return 0;
      unsigned total = quarters + br_para_eliminated(&elite, 1, rows + quarters);
      for (unsigned j = 0; j < total; j++) ids[j] = rows[j].club >> 14;
      return br_participant_page(self, out, ids, total);
    }
  }
  for (int i = 0; i < brreg_count; i++) {
    const brreg_t* config = &brreg[i];
    if (config->cup != reg || config->active != BRREG_DIRECT ||
        !brreg_in_year(config, orc_cal_year())) continue;
    rio_campo((brreg_t*)config, orc_cal_year());
    brcup_campo((brreg_t*)config, orc_cal_year(), 0);
    uint32_t ids[BRREG_GROUP_SIZE];
    int lower = brreg_lower_field(config, orc_cal_year(), ids);
    if (lower < 0) return 0;
    unsigned total = (unsigned)lower;
    for (unsigned group = 0; group < config->ngroups && !lower; group++) {
      unsigned n = config->group_sizes[group];
      if (total + n > BRREG_GROUP_SIZE) return 0;
      memcpy(ids + total, config->ids[group], n * sizeof(*ids));
      total += n;
    }
    return br_participant_page(self, out, ids, total);
  }
  return 0;
}

static int lib_participants(void* self, uint32_t** out, const uint16_t* r0, const uint16_t* r1)
{
  if (!cont_any(LIB) && !cont_any(LIBQ)) return 0;
  uint32_t ids[BRCUP_ENTRANTS], seen[BRCUP_ENTRANTS];
  unsigned n = 0;
  int lib = 0;
  for (const uint16_t* r = r0; r < r1; r++) {
    unsigned char* rec = get_rec(*r);
    if (!rec) return 0;
    if (*(uint32_t*)(rec + 0x80) == CONM_LIB_CID) lib = 1;
    for (unsigned j = 0, c = rec_count(rec); j < c; j++) {
      uint32_t h = rec_clubs(rec)[j];
      unsigned k = 0;
      while (k < n && seen[k] != h) k++;
      if (k < n || !(h >> 14) || h >> 14 == 0x3ffffu) continue;
      if (n == BRCUP_ENTRANTS) return 0;
      seen[n] = h;
      ids[n++] = h >> 14;
    }
  }
  if (!lib || !n || !br_participant_page(self, out, ids, n)) return 0;
  static int said = 0;
  if (said++ < 4) logf("fl26swiss: participants -- Libertadores reg %u: %u club(s), slot 73 not tested (QA-05)", (unsigned)*r0, n);
  return 1;
}

static int plist_sobra(uint16_t reg, const uint16_t* r0, const uint16_t* r1)
{
  unsigned char* rec = get_rec(reg);
  unsigned n = rec ? rec_count(rec) : 0;
  int year = orc_cal_year();
  uint32_t cap = 0;
  unsigned char* mt = n && n <= 64 && year > 1900 && orc_owned(reg) ? br_matches(&cap) : 0;
  if (!mt) return 0;
  const uint32_t* cl = rec_clubs(rec);
  uint64_t todos = 0, falta = 0;
  for (unsigned k = 0; k < n; k++) if ((cl[k] >> 14) && (cl[k] >> 14) != 0x3ffffu) todos |= 1ull << k;
  int ant = 0, jog = 0, ult = 0;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || *(const uint16_t*)(m + 4) != reg) continue;
    int y = *(const uint16_t*)(m + 8);
    if (y == year) return 0;
    if (y > year || y < 1990 || y < ult) continue;
    if (y > ult) { ult = y; ant = jog = 0; falta = todos; }
    ant++; jog += (m[7] & 0x40) != 0;
    for (unsigned k = 0; k < n; k++)
      if (same_club(cl[k], *(const uint32_t*)(m + 0x14)) || same_club(cl[k], *(const uint32_t*)(m + 0x18))) falta &= ~(1ull << k);
  }
  if (!ant || jog != ant || falta) return 0;
  for (const uint16_t* r = r0; r < r1; r++) if (*r != reg && br_reg_matches(*r, year, 0) > 0) return 1;
  return 0;
}

static int i1_cn_arquivo(const wchar_t* nome);
static int telas_lista_on(void)
{
  static int v = -1;
  if (v < 0) {
    v = !i1_cn_arquivo(L"fl26brasil-telaslista.off");
    logf("fl26brasil: TELAS-LISTA-1212 -- season pass list off the league panel, Info. do time blocks on a tie: %s",
         v ? "on" : "switched off (fl26brasil-telaslista.off)");
  }
  return v;
}

static int plist_passagem(uint16_t reg, const uint16_t* r0, const uint16_t* r1)
{
  unsigned char* rec = get_rec(reg);
  unsigned n = rec ? rec_count(rec) : 0;
  int year = orc_cal_year();
  if (!n || n > 64 || year <= 1900 || !orc_owned(reg) || !telas_lista_on() || br_reg_matches(reg, year, 0) > 0) return 0;
  const uint32_t* cl = rec_clubs(rec);
  for (const uint16_t* r = r0; r < r1; r++) {
    unsigned char* q = *r != reg ? get_rec(*r) : 0;
    unsigned m = q ? rec_count(q) : 0, k = 0;
    if (m < 8 || m >= n || br_reg_matches(*r, year, 0) <= 0) continue;
    for (; k < m; k++) {
      uint32_t h = rec_clubs(q)[k], j = 0;
      if (!(h >> 14) || (h >> 14) == 0x3ffffu) continue;
      while (j < n && !same_club(cl[j], h)) j++;
      if (j == n) break;
    }
    if (k == m) return 1;
  }
  return 0;
}

void plist_handler(void* self, void* out, uint16_t** regs)
{
  uint16_t keep[64]; uint16_t* kv[3];
  if (regs && regs[0] && regs[1] > regs[0] + 1 && regs[1] - regs[0] < 64) {
    int n = 0;
    for (uint16_t* r = regs[0]; r < regs[1]; r++) {
      int fora = r == regs[0] ? 0 : plist_sobra(*r, regs[0], regs[1]) ? 1 : plist_passagem(*r, regs[0], regs[1]) ? 2 : 0;
      if (fora) {
        static int said = 0;
        if (said++ < 12) logf(fora == 2 ? "fl26swiss: participants -- reg %u: the season pass's list (%u club(s): the league and the "
                                          "one below) left off the panel until its draw (TELAS-LISTA-1212)"
                                        : "fl26swiss: participants -- reg %u: last year's list (%u club(s)) left off the panel until its draw "
                                          "(LISTA-CARREIRA-1112)", (unsigned)*r, rec_count(get_rec(*r)));
        continue;
      }
      keep[n++] = *r;
    }
    if (n < regs[1] - regs[0]) { kv[0] = keep; kv[1] = kv[2] = keep + n; regs = kv; }
  }
  if (regs && regs[0] && regs[1] > regs[0] && regs[1] - regs[0] < 64) {
    unsigned reg = regs[0][0];
    if (lib_participants(self, out, regs[0], regs[1])) return;

    if (reg == brcup.reg && brcup.takeover && brcup.ready &&
        br_participant_page(self, out, brcup_ids(), BRCUP_ENTRANTS)) return;
    if (reg == CA_CUP && ca_ativa()) {
      uint32_t t[64], ids[64];
      int year = orc_cal_year();
      if (ca_campo_guardado(year, t) || (year == 2026 && ca_campo_novo(2026, t))) {
        for (unsigned i = 0; i < 64; i++) ids[i] = t[i] >> 14;
        if (br_participant_page(self, out, ids, 64)) return;
      }
    }
    if (br_direct_participants(reg, self, out)) return;
    if (g_br_catalog_count >= 3 && regs[0][0] == g_br_catalog[2]) {
      uint16_t groups[BR_SHAPE_MAX];
      int count = lph_live_groups(reg_comp(regs[0][0]), groups, BR_SHAPE_MAX);
      if (count > 0 && groups[0] == regs[0][0]) {
        uint16_t* current[3] = {groups, groups + count, groups + count};
        ((plist_fn)(uintptr_t)(g_base + PLIST_RVA))(self, out, current);
        return;
      }
    }
    uint16_t buf[512]; int n = 0, added = 0;
    for (uint16_t* r = regs[0]; r < regs[1] && n < 440; r++) {
      buf[n++] = *r;
      uint16_t rg[72]; int g = lph_groups_of(reg_comp(*r), rg, 72);
      if (g > 1 && rg[0] == *r) for (int k = 1; k < g && n < 512; k++) { buf[n++] = rg[k]; added++; }
    }
    if (added) {
      uint16_t* v[3] = { buf, buf + n, buf + n };
      static int said = 0;
      if (said++ < 6) logf("fl26swiss: participants -- reg %u: %d group league(s) added", (unsigned)regs[0][0], added);
      ((plist_fn)(uintptr_t)(g_base + PLIST_RVA))(self, out, v);
      return;
    }
  }
  ((plist_fn)(uintptr_t)(g_base + PLIST_RVA))(self, out, regs);
}

static int call_retarget(uint64_t exe_base, uint32_t ra, int64_t want, void* handler)
{
  unsigned char* c = (unsigned char*)(uintptr_t)(exe_base + ra);
  if (c[0] != 0xe8 || (uint64_t)(uintptr_t)(c + 5) + *(int32_t*)(c + 1) != exe_base + want) return 2;
  unsigned char* st = 0;
  for (uint64_t k = 1; k < 512 && !st; k++) {
    uint64_t at = (exe_base - k * 0x100000ull) & ~0xffffull;
    st = (unsigned char*)VirtualAlloc((void*)(uintptr_t)at, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  }
  if (!st) return 3;
  int64_t rel = (int64_t)(uintptr_t)st - (int64_t)(uintptr_t)(c + 5);
  if (rel > 0x7fffffffll || rel < -0x80000000ll) return 4;
  st[0] = 0x48; st[1] = 0xb8; *(uint64_t*)(st + 2) = (uint64_t)(uintptr_t)handler; st[10] = 0xff; st[11] = 0xe0;
  DWORD old;
  if (!VirtualProtect(c, 5, PAGE_EXECUTE_READWRITE, &old)) return 5;
  *(int32_t*)(c + 1) = (int32_t)rel;
  VirtualProtect(c, 5, old, &old);
  FlushInstructionCache(GetCurrentProcess(), c, 5);
  return 0;
}
#include "id16_guard.h"
#include "copa_peru_lambayeque_motor.h"

#define RANK_CALL_RVA 0xb1768b
#define RANK_RVA 0x157c5d0
#define RANK_ROWS 40
typedef unsigned char* (*rank_fn)(uint64_t reg, uint64_t key, uint64_t assists);
static unsigned char g_rank_buf[0x400];
static int g_rank_said = 0;
static void rank_dump(const char* what, uint16_t reg, const unsigned char* L)
{
  if (!L || g_rank_said >= 12) return;
  g_rank_said++;
  unsigned n = *(const uint32_t*)(L + 0x320);
  char line[400]; int o = 0;
  for (unsigned i = 0; i < n && i < 4 && o < 360; i++) {
    o += snprintf(line + o, sizeof line - o, " [");
    for (int b = 0; b < 0x14; b++) o += snprintf(line + o, sizeof line - o, "%02x", L[i * 0x14 + b]);
    o += snprintf(line + o, sizeof line - o, "]");
  }
  logf("fl26swiss: ranking -- %s reg %u: %u row(s)%s", what, (unsigned)reg, n, line);
}

static unsigned rank_key(const unsigned char* r) { return *(const uint32_t*)(r + 0x10); }

#define RANK_ACC 640
typedef struct { uint32_t player; unsigned key; unsigned char row[0x14]; } rank_acc_t;
static rank_acc_t g_rank_acc[RANK_ACC];
unsigned char* rank_handler(uint64_t reg, uint64_t key, uint64_t assists)
{
  rank_fn orig = (rank_fn)(uintptr_t)(g_base + RANK_RVA);
  unsigned char* L = orig(reg, key, assists);
  uint16_t host = (uint16_t)reg;
  uint16_t rg[80]; int n = lph_groups_of(reg_comp(host), rg, 72);
  rank_dump(assists & 0xff ? "assists" : "goals", host, L);
  if (n < 1 || rg[0] != host) { n = 1; rg[0] = host; }
  for (int i = 0; i < g_nlph && n < 80; i++) {
    if ((g_lph[i].text != 2 && g_lph[i].text != 4) || g_lph[i].host != host) continue;
    uint16_t r = g_lph[i].reg;
    if (g_lph[i].text == 2 && !((g_sd.on && r == g_sd.reg) || (g_cq.on && r == g_cq.freg))) continue;
    int have = 0;
    for (int k = 0; k < n; k++) have |= rg[k] == r;
    if (!have && get_rec(r)) rg[n++] = r;
  }
  if (n < 2 || !L) return L;
  unsigned na = 0, summed = 0;
  for (int k = 0; k < n; k++) {
    unsigned char* G = L;
    if (k) {
      unsigned char* rec = get_rec(rg[k]);
      if (!rec) continue;
      G = orig(rg[k], *(uint16_t*)(rec + 0x2fc), assists);
      if (!G) continue;
      if (k == 1) rank_dump("group", rg[k], G);
    }
    unsigned m = *(uint32_t*)(G + 0x320);
    for (unsigned i = 0; i < m && i < RANK_ROWS; i++) {
      const unsigned char* r = G + i * 0x14;
      uint32_t pl = *(const uint32_t*)r;
      unsigned j = 0;
      while (j < na && g_rank_acc[j].player != pl) j++;
      if (j < na) { g_rank_acc[j].key += rank_key(r); summed++; continue; }
      if (na >= RANK_ACC) continue;
      g_rank_acc[na].player = pl; g_rank_acc[na].key = rank_key(r); memcpy(g_rank_acc[na].row, r, 0x14); na++;
    }
  }

  for (unsigned a = 1; a < na; a++)
    for (unsigned b = a; b > 0 && g_rank_acc[b].key > g_rank_acc[b - 1].key; b--) { rank_acc_t t = g_rank_acc[b]; g_rank_acc[b] = g_rank_acc[b - 1]; g_rank_acc[b - 1] = t; }
  unsigned char* B = g_rank_buf; unsigned nb = na < RANK_ROWS ? na : RANK_ROWS;
  memset(B, 0, sizeof g_rank_buf);
  for (unsigned i = 0; i < nb; i++) {
    memcpy(B + i * 0x14, g_rank_acc[i].row, 0x14);
    *(uint32_t*)(B + i * 0x14 + 0x10) = g_rank_acc[i].key;
  }
  for (unsigned i = 0; i < nb; i++)
    *(uint32_t*)(B + i * 0x14 + 0xc) = (i && rank_key(B + i * 0x14) == rank_key(B + (i - 1) * 0x14))
                                       ? *(uint32_t*)(B + (i - 1) * 0x14 + 0xc) : i + 1;
  memcpy(B + 0x320, &nb, 4);
  static int said = 0;
  if (said++ < 8) logf("fl26swiss: ranking -- reg %u and %d other phase(s): %u player(s), %u row(s) summed into another phase's",
                       (unsigned)host, n - 1, nb, summed);
  return B;
}

#include "brasil_estatisticas.h"

#define PHLIST_RVA 0xc6b9b0
static const unsigned char SIG_PHLIST[17] = {
  0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
typedef uint64_t (*phlist_fn)(uint64_t a1, void* vec, uint64_t comp, uint64_t a4);
unsigned char* g_tramp_phlist = 0;

uint64_t phlist_handler(uint64_t a1, void* vec, uint64_t comp, uint64_t a4)
{
  uint64_t r = ((phlist_fn)(uintptr_t)g_tramp_phlist)(a1, vec, comp, a4);
  comp &= 0xffffffffu;
  uint16_t rg[72]; int n = lph_groups_of((uint32_t)comp, rg, 72);
  if (n > 1 && vec) {
    uint16_t** v = (uint16_t**)vec; int added = 0;
    for (int k = 0; k < n; k++) {
      int have = 0;
      for (uint16_t* q = v[0]; q && q < v[1]; q++) if (*q == rg[k]) have = 1;
      if (!have) { ((push16_fn)(uintptr_t)(g_base + PUSH16_RVA))(vec, &rg[k]); added++; }
    }
    static int said = 0;
    if (said++ < 8) logf("fl26swiss: groups -- phase list of comp %u: %d group league(s) added", (unsigned)comp, added);
  }
  return r;
}

uint64_t ci_menu_handler(ci_vec_t* v, uint32_t* comp, uint64_t flag)
{
  g_ci_native = 0xffff; g_ci_native_comp = 0xffffffffu;
  g_mr_pick = 0xffff;
  uint64_t r = ((cimenu_fn)(uintptr_t)g_tramp_cimenu)(v, comp, flag);
  g_kc_menu_live = 0;
  g_ci_pick = 0xffff;
  if (v == g_ci_vec) { g_ci_vec = 0; g_ci_n = 0; }
  lph_unswap("menu built");
  g_lph_vec = 0; g_lph_pick = -1; g_lph_std = 0xffff;
  if (!v || !comp || !v->b || v->e < v->b || !g_tramp_txtget) return r;
  g_lph_menu_reg = 0xffff;
  if (lph_menu(v, *comp)) return r;
  { int cp = cp_of_comp(*comp); if (cp >= 0) { kc_menu(v, cp); return r; } }

  int want = *comp == CONM_LIB_CID ? libq_item_want() : -1;
  if (want >= 0) {
    int n = (int)(v->e - v->b), lit = 0;
    for (int k = 0; k < n; k++)
      if (v->b[k].en != want && v->b[k].size == 7 && !memcmp(v->b[k].buf, "playoff", 7)) {
        v->b[k].en = (uint8_t)want;
        lit += want ? 1 : -1;
      }
    static int said_libq = 0;
    if (lit && said_libq++ < 6) {
      char items[160]; int o = 0;
      for (int k = 0; k < n && k < 10 && o < 140; k++)
        o += snprintf(items + o, sizeof items - o, " %u/%u/%.7s", v->b[k].type, v->b[k].en, v->b[k].size < 16 ? v->b[k].buf : "-");
      logf("fl26swiss: Competition Info -- Libertadores menu, qualifying item %s (day %d):%s", lit > 0 ? "on" : "grey", today(), items);
    }
  }

  int ci = ci_of_comp(*comp);
  if (ci < 0) {

    int sk = modern_suda_ccup();
    const ccup_t* sc = sk >= 0 ? &g_ccup[sk] : 0;
    unsigned char* sr = sc ? find_rec(sc->reg) : 0;
    if (!sc || !sr || *(uint32_t*)(sr + 0x80) != *comp) return r;

    int fi = -1, pi = -1;
    for (int i = 0; i < g_nlpre; i++) {
      if (lpre_is_suda(&g_lpre[i])) fi = i;
      if (g_lpre[i].poko && g_lpre[i].ko == sc->ko) pi = i;
    }
    if (fi < 0 || pi < 0) return r;

    unsigned char* fm = find_rec(g_lpre[fi].reg);
    unsigned char* pm = find_rec(g_lpre[pi].reg);
    if (!fm || !pm) return r;

    int n = (int)(v->e - v->b);
    if (n + 2 > CI_MAX) return r;

    int gp = -1;
    for (int k = 0; k < n; k++)
      if (v->b[k].type == 2) { gp = k; break; }

    if (gp < 0) {
      ci_item_t only;
      memset(&only, 0, sizeof only);
      only.type = 0;
      only.en = today() >= g_lpre[fi].fill ? 1 : 0;
      only.text = SUD1_TEXT;
      memcpy(only.buf, "playoff", 8);
      only.size = 7;
      only.cap = 15;
      ((cipush_fn)(uintptr_t)(g_base + CIPUSH_RVA))(v, &only);
      int m1 = (int)(v->e - v->b);
      if (m1 != n + 1) {
        logf("fl26swiss: Competition Info -- Sudamericana first-stage item not added (vector %d -> %d)", n, m1);
        return r;
      }
      ci_item_t top = v->b[m1 - 1];
      memmove(v->b + 1, v->b, (size_t)(m1 - 1) * sizeof(ci_item_t));
      v->b[0] = top;
      g_sud1_reg = g_lpre[fi].reg;
      g_ci_reg[0] = g_lpre[fi].reg;
      for (int k = 1; k < m1; k++) g_ci_reg[k] = 0xffff;
      g_ci_n = m1;
      g_ci_vec = v;
      g_ci_comp = *comp;
      if (g_ci_menu_n++ < 12)
        logf("fl26swiss: Competition Info -- Sudamericana first stage reg %u at item 0 (%s), no Group stage item yet",
             (unsigned)g_lpre[fi].reg, only.en ? "enabled" : "grey until drawn");
      return r;
    }

    uint16_t first_reg = g_lpre[fi].reg;
    uint16_t post_reg = g_lpre[pi].reg;
    g_sud1_reg = first_reg;

    unsigned char* ftie = find_rec(lpre_tie(&g_lpre[fi], 0));
    ci_item_t first;
    memset(&first, 0, sizeof first);
    first.type = 0;

    first.en = today() >= g_lpre[fi].fill ? 1 : 0;
    first.text = SUD1_TEXT;
    memcpy(first.buf, "playoff", 8);
    first.size = 7;
    first.cap = 15;
    ((cipush_fn)(uintptr_t)(g_base + CIPUSH_RVA))(v, &first);

    int m = (int)(v->e - v->b);
    if (m != n + 1) {
      logf("fl26swiss: Competition Info -- Sudamericana first-stage item not added (vector %d -> %d)", n, m);
      return r;
    }

    ci_item_t last = v->b[m - 1];
    memmove(v->b + gp + 1, v->b + gp, (size_t)(m - 1 - gp) * sizeof(ci_item_t));
    v->b[gp] = last;

    unsigned char* ptie = find_rec(lpre_tie(&g_lpre[pi], 0));
    ci_item_t post;
    memset(&post, 0, sizeof post);
    post.type = 0;
    post.en = ptie && rec_count(ptie) ? 1 : 0;
    post.text = 0x3a20010u;
    memcpy(post.buf, "playoff", 8);
    post.size = 7;
    post.cap = 15;
    ((cipush_fn)(uintptr_t)(g_base + CIPUSH_RVA))(v, &post);

    int z = (int)(v->e - v->b);
    if (z != n + 2) {
      logf("fl26swiss: Competition Info -- Sudamericana play-off item not added (vector %d -> %d)", m, z);
      return r;
    }

    int pp = gp + 2;
    last = v->b[z - 1];
    memmove(v->b + pp + 1, v->b + pp, (size_t)(z - 1 - pp) * sizeof(ci_item_t));
    v->b[pp] = last;

    uint16_t map[CI_MAX];
    for (int k = 0; k < z; k++) map[k] = 0xffff;
    map[gp] = first_reg;
    map[pp] = post_reg;
    memcpy(g_ci_reg, map, (size_t)z * sizeof map[0]);
    g_ci_n = z;
    g_ci_vec = v;
    g_ci_comp = *comp;

    if (g_ci_menu_n++ < 12)
      logf("fl26swiss: Competition Info -- Sudamericana pages: first stage reg %u at item %d (%s), play-off reg %u at item %d (%s)",
           (unsigned)first_reg, gp, first.en ? "enabled" : "grey until drawn",
           (unsigned)post_reg, pp, post.en ? "enabled" : "grey until drawn");
    return r;
  }
  uint16_t native = g_ci_native_comp == *comp ? g_ci_native : 0xffff;
  uint16_t xr[3]; uint32_t xt[3]; int nx = 0;
  for (int st = 2; st >= 0; st--) {
    int i = ci + NQ * st;
    uint16_t q = q_reg(i);
    if (!q || q == native || !find_rec(q)) continue;

    if (st == 0) {
      uint32_t want = kopo_window(ci) ? KOPO_TEXT : 0x3a20010u;
      int dup = 0;
      for (ci_item_t* k = v->b; k < v->e; k++) if (k->text == want) dup = 1;
      if (dup) {
        static int said_dup = 0;
        if (said_dup++ < 4) logf("fl26swiss: Competition Info -- %s play-off item left out: a native item already shows it",
                                 CUPS[ci].name);
        continue;
      }
    }
    unsigned char* tie = find_rec(q_tie_of(i, 0));
    if (!tie || !rec_count(tie)) continue;
    xr[nx] = q;
    xt[nx] = st == 2 ? QR2_TEXT : st == 1 ? QR3_TEXT : kopo_window(ci) ? KOPO_TEXT : 0x3a20010u;
    nx++;
  }
  int n = (int)(v->e - v->b);
  if (!nx || n + nx > CI_MAX) return r;

  int pos = -1;
  for (int k = 0; k < n && pos < 0; k++) if (v->b[k].type == 0) pos = k;
  for (int k = 0; k < n && pos < 0; k++) { uint32_t t = v->b[k].type; if (t != 3 && t != 4 && t != 12) pos = k; }
  if (pos < 0) pos = n;
  uint16_t map[CI_MAX];
  for (int k = 0; k < n; k++) map[k] = 0xffff;
  for (int j = 0; j < nx; j++) {
    ci_item_t it;
    memset(&it, 0, sizeof it);
    it.type = 0; it.en = 1; it.text = xt[j];
    memcpy(it.buf, "playoff", 8); it.size = 7; it.cap = 15;
    ((cipush_fn)(uintptr_t)(g_base + CIPUSH_RVA))(v, &it);
    int m = (int)(v->e - v->b);
    if (m != n + 1) { logf("fl26swiss: Competition Info -- item not added (vector %d -> %d)", n, m); break; }
    ci_item_t last = v->b[m - 1];
    memmove(v->b + pos + 1, v->b + pos, (size_t)(m - 1 - pos) * sizeof(ci_item_t));
    v->b[pos] = last;
    memmove(map + pos + 1, map + pos, (size_t)(n - pos) * sizeof map[0]);
    map[pos] = xr[j];
    n = m; pos++;
  }
  memcpy(g_ci_reg, map, (size_t)n * sizeof map[0]);
  g_ci_n = n; g_ci_vec = v; g_ci_comp = *comp;
  if (g_ci_menu_n++ < 12) {
    char b[128]; int o = 0;
    for (int k = 0; k < n && o < 100; k++)
      if (map[k] != 0xffff) o += snprintf(b + o, sizeof b - o, " %u@%d", (unsigned)map[k], k);
    b[o] = 0;
    logf("fl26swiss: Competition Info -- %s menu: %d item(s) for its rounds (regulation@item:%s; the native item shows %u)",
         CUPS[ci].name, nx, b, (unsigned)native);
  }
  return r;
}

unsigned char* ci_sel_handler(unsigned char* flow)
{
  unsigned char* e = ((cisel_fn)(uintptr_t)g_tramp_cisel)(flow);
  if (e && flow && g_lph_vec) {
    unsigned char* lctx = *(unsigned char**)(flow + 0x88);
    int lidx = lctx ? *(int32_t*)(lctx + 0xd8) : -1;
    g_lph_pick = lidx >= 0 && lidx < g_lph_n ? g_lph_cp[lidx] : -1;
    g_lph_std = lidx >= 0 && lidx < g_lph_n ? g_lph_sreg[lidx] : 0xffff;
    lph_conj_escolha(lidx);
    lph_fase_escolha();
    if (g_lph_pick >= 0) g_kc_pick = g_lph_pk[lidx];
    g_lph_std_tick = GetTickCount();

    if (lctx && !IsBadWritePtr(lctx + 0x170, 2)) {
      uint16_t* slot = (uint16_t*)(lctx + 0x170);
      for (int i = 0; i < g_nlph; i++) {
        if (reg_comp(g_lph[i].host) != g_lph_comp || (g_lph[i].text != 3 && g_lph[i].text != 5)) continue;
        uint16_t want = g_lph_std == g_lph[i].reg ? g_lph[i].reg : g_lph[i].host;
        if ((*slot == g_lph[i].host || *slot == g_lph[i].reg) && *slot != want) {
          logf("fl26swiss: lphase -- the menu's league %u -> %u", (unsigned)*slot, (unsigned)want);
          *slot = want;
        }
      }
      lpmenu_liga(slot);
    }
    static int said_lp = 0;
    if (said_lp++ < 16) logf("fl26swiss: lphase -- item %d chosen (flow %.24s): play-off cup %d, group league %u", lidx,
                             (const char*)e, g_lph_pick, (unsigned)g_lph_std);
    return e;
  }
  if (e && flow && g_kc_menu_live && !strcmp((const char*)e, "playoff")) {
    unsigned char* kctx = *(unsigned char**)(flow + 0x88);
    int kidx = kctx ? *(int32_t*)(kctx + 0xd8) : -1;
    g_kc_pick = g_cp > 0 ? (kidx == 1) : kidx == 1;
    static int said_kp = 0;
    if (said_kp++ < 8) logf("fl26swiss: Competition Info -- kcup item %d chosen: %s", kidx, g_kc_pick ? "Fase eliminatoria" : "Fase inicial");
    return e;
  }
  if (!e || !flow || !g_ci_vec || strcmp((const char*)e, "playoff")) return e;
  unsigned char* ctx = *(unsigned char**)(flow + 0x88);
  if (!ctx) return e;
  int list = *(int32_t*)(ctx + 0xa0), idx = *(int32_t*)(ctx + 0xd8), alt = *(int32_t*)(ctx + 0xfc);
  uint16_t p = idx >= 0 && idx < g_ci_n ? g_ci_reg[idx] : 0xffff;
  g_ci_pick = p; g_ci_pick_comp = g_ci_comp;
  if (g_ci_sel_n++ < 16) {
    if (p != 0xffff) logf("fl26swiss: Competition Info -- item %d chosen: regulation %u (list %d, +0xfc %d)", idx, (unsigned)p, list, alt);
    else logf("fl26swiss: Competition Info -- item %d chosen, the game's own (list %d, +0xfc %d, %d items)", idx, list, alt, g_ci_n);
  }
  return e;
}

static int ci_jmp(unsigned char* s, int n, uint64_t to)
{
  s[n++] = 0xFF; s[n++] = 0x25; *(uint32_t*)(s + n) = 0; n += 4; *(uint64_t*)(s + n) = to; n += 8;
  return n;
}

static int ci_stub(unsigned char* s, const unsigned char* ld, int ld_n, void* fn, int keep_edx, uint64_t yes,
                   const unsigned char* cmp, int cmp_n, uint64_t eq, uint64_t no)
{
  int n = 0;
  static const unsigned char PRO[12] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
  memcpy(s + n, PRO, 12); n += 12;
  memcpy(s + n, ld, ld_n); n += ld_n;
  s[n++] = 0x48; s[n++] = 0xb8; *(uint64_t*)(s + n) = (uint64_t)(uintptr_t)fn; n += 8;
  s[n++] = 0xff; s[n++] = 0xd0;
  s[n++] = 0x48; s[n++] = 0x89; s[n++] = 0xec; s[n++] = 0x5d;
  s[n++] = 0x85; s[n++] = 0xc0;
  s[n++] = 0x74; int jz = n++;
  if (keep_edx) { s[n++] = 0x89; s[n++] = 0xc2; }
  n = ci_jmp(s, n, yes);
  s[jz] = (unsigned char)(n - (jz + 1));
  memcpy(s + n, cmp, cmp_n); n += cmp_n;
  s[n++] = 0x75; s[n++] = 14;
  n = ci_jmp(s, n, eq);
  n = ci_jmp(s, n, no);
  return n;
}
static int ci_patch(unsigned char* site, int len, unsigned char* to)
{
  DWORD old;
  if (!VirtualProtect(site, len, PAGE_EXECUTE_READWRITE, &old)) return 4;
  site[0] = 0xE9; *(int32_t*)(site + 1) = (int32_t)((int64_t)(uintptr_t)to - (int64_t)(uintptr_t)(site + 5));
  for (int i = 5; i < len; i++) site[i] = 0x90;
  VirtualProtect(site, len, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, len);
  return 0;
}

static int kolist_install(uint64_t exe_base)
{
  unsigned char* c = (unsigned char*)(uintptr_t)(exe_base + KOLIST_CALL);
  if (c[0] != 0xE8 || (uint64_t)(uintptr_t)(c + 5) + *(int32_t*)(c + 1) != exe_base + KOLIST_RVA) return 2;
  unsigned char* t = near_alloc(exe_base);
  if (!t) return 3;
  ci_jmp(t, 0, (uint64_t)(uintptr_t)kolist_test);
  FlushInstructionCache(GetCurrentProcess(), t, 14);
  DWORD old;
  if (!VirtualProtect(c, 5, PAGE_EXECUTE_READWRITE, &old)) return 4;
  *(int32_t*)(c + 1) = (int32_t)((int64_t)(uintptr_t)t - (int64_t)(uintptr_t)(c + 5));
  VirtualProtect(c, 5, old, &old);
  FlushInstructionCache(GetCurrentProcess(), c, 5);
  return 0;
}

static int kotext_install(uint64_t exe_base, int* why)
{
  int done = 0;
  *why = 0;
  unsigned char* ss = (unsigned char*)(uintptr_t)(exe_base + SCHED_SITE);
  unsigned char* st = (unsigned char*)(uintptr_t)(exe_base + SCHED_TEXT);
  unsigned char* ts = (unsigned char*)(uintptr_t)(exe_base + TITLE_SITE);
  unsigned char* tr = (unsigned char*)(uintptr_t)(exe_base + TITLE_R16);
  unsigned char* t = near_alloc(exe_base);
  if (!t) { *why = 3; return 0; }
  if (!memcmp(ss, SIG_SCHED, 5) && !memcmp(st, SIG_SCHEDT, 5) && *(uint32_t*)(st - 4) == 0x3a20019u) {

    static const unsigned char LD[13] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
    int n = ci_stub(t, LD, 13, (void*)ko_sched_text, 1, exe_base + SCHED_TEXT, SIG_SCHED, 3,
                    exe_base + SCHED_C2, exe_base + SCHED_NOT2);
    FlushInstructionCache(GetCurrentProcess(), t, n);
    int e = ci_patch(ss, 5, t);
    if (!e) done |= 1; else *why = e;
  } else *why = 2;
  if (!memcmp(ts, SIG_TITLE, 6) && !memcmp(tr, SIG_TITLER, 7)) {

    static const unsigned char LD[13] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
    unsigned char* s = t + 0x100;
    int n = ci_stub(s, LD, 13, (void*)ko_title_r16, 0, exe_base + TITLE_R16, SIG_TITLE, 4,
                    exe_base + TITLE_C2, exe_base + TITLE_NOT2);
    FlushInstructionCache(GetCurrentProcess(), s, n);
    int e = ci_patch(ts, 6, s);
    if (!e) done |= 2; else *why = e;
  } else if (ts[0] == 0 /* offline */ && ts[5] == 0 /* offline */ && !memcmp(tr, SIG_TITLER, 7)) {

    static const unsigned char LD[13] = { 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0 };
    unsigned char* s = t + 0x100;
    uint64_t theirs = (uint64_t)(uintptr_t)(ts + 5) + *(int32_t*)(ts + 1);
    int n = ci_stub(s, LD, 13, (void*)ko_title_r16, 0, exe_base + TITLE_R16, SIG_TITLE, 0,
                    theirs, theirs);
    FlushInstructionCache(GetCurrentProcess(), s, n);
    int e = ci_patch(ts, 5, s);
    if (!e) done |= 2; else *why = e;
  } else *why = 2;
  return done;
}

#define RIX_SITE   0x154358d
#define RIX_CMP1   0x15435a9
#define RIX_CMP2   0x15435fa
#define RIX_CNT2   0x15435da
#define RIX_FOUND  0x15435c0
#define RIX_NONE   0x154368b
#define RIX_SKIP   0x15435ce
#define RIX_AFTER  0x154361a
static const unsigned char SIG_RIX[5]    = { 0,0, 0,0,0 };
static const unsigned char SIG_RIXT[5]   = { 0,0,0, 0,0 };
static const unsigned char SIG_RCMP1[5]  = { 0,0,0,0,0 };
static const unsigned char SIG_RCMP2[5]  = { 0,0,0,0,0 };
static const unsigned char SIG_RCNT2[3]  = { 0,0,0 };
static const unsigned char SIG_RAFTER[6] = { 0,0,0,0,0,0 };

static int put_jmp_abs(unsigned char* s, int n, uint64_t to)
{
  s[n++] = 0xFF; s[n++] = 0x25; *(uint32_t*)(s + n) = 0; n += 4; *(uint64_t*)(s + n) = to; n += 8;
  return n;
}

static int rix_install(uint64_t exe_base)
{
  unsigned char* site = (unsigned char*)(uintptr_t)(exe_base + RIX_SITE);
  unsigned char* c1 = (unsigned char*)(uintptr_t)(exe_base + RIX_CMP1);
  unsigned char* c2 = (unsigned char*)(uintptr_t)(exe_base + RIX_CMP2);
  unsigned char* n2 = (unsigned char*)(uintptr_t)(exe_base + RIX_CNT2);
  unsigned char* skip = (unsigned char*)(uintptr_t)(exe_base + RIX_SKIP);
  unsigned char* after = (unsigned char*)(uintptr_t)(exe_base + RIX_AFTER);
  if (memcmp(site, SIG_RIX, 5) || memcmp(site + 9, SIG_RIXT, 5) || memcmp(c1, SIG_RCMP1, 5) ||
      memcmp(c2, SIG_RCMP2, 5) || memcmp(n2, SIG_RCNT2, 3) || memcmp(after, SIG_RAFTER, 6) || skip[0] != 0xE8)
    return 2;
  uint32_t count = *(uint32_t*)(site + 5), regs = *(uint32_t*)(c1 + 5);
  if (regs != *(uint32_t*)(c2 + 5) || count != *(uint32_t*)(n2 + 3)) return 2;
  uint16_t* tab = (uint16_t*)VirtualAlloc(0, 0x20000, MEM_COMMIT|MEM_RESERVE, PAGE_READWRITE);
  if (!tab) return 5;
  memset(tab, 0xff, 0x20000);
  unsigned char* t = near_alloc(exe_base);
  if (!t) return 3;
  uint32_t* last = (uint32_t*)(t + 0x800);
  *last = 0xffffffffu;
  unsigned char* s = t;
  int n = 0, j_cached, j_slow1, j_slow2, j_none, j_loop, j_hit, j_next;
  s[n++] = 0x0f; s[n++] = 0xb7; s[n++] = 0xc3;
  s[n++] = 0x48; s[n++] = 0xb9; *(uint64_t*)(s + n) = (uint64_t)(uintptr_t)tab; n += 8;
  s[n++] = 0x45; s[n++] = 0x8b; s[n++] = 0x85; *(uint32_t*)(s + n) = count; n += 4;
  s[n++] = 0x44; s[n++] = 0x3b; s[n++] = 0x05;
  *(int32_t*)(s + n) = (int32_t)((unsigned char*)last - (s + n + 4)); n += 4;
  s[n++] = 0x74; j_cached = n++;
  s[n++] = 0x44; s[n++] = 0x89; s[n++] = 0x05;
  *(int32_t*)(s + n) = (int32_t)((unsigned char*)last - (s + n + 4)); n += 4;
  s[n++] = 0x57; s[n++] = 0x51;
  s[n++] = 0x48; s[n++] = 0x89; s[n++] = 0xcf;
  s[n++] = 0xb9; *(uint32_t*)(s + n) = 0x4000; n += 4;
  s[n++] = 0x48; s[n++] = 0xc7; s[n++] = 0xc0; *(uint32_t*)(s + n) = 0xffffffffu; n += 4;
  s[n++] = 0xf3; s[n++] = 0x48; s[n++] = 0xab;
  s[n++] = 0x59; s[n++] = 0x5f;
  s[n++] = 0x0f; s[n++] = 0xb7; s[n++] = 0xc3;
  s[j_cached] = (unsigned char)(n - (j_cached + 1));
  s[n++] = 0x0f; s[n++] = 0xb7; s[n++] = 0x14; s[n++] = 0x41;
  s[n++] = 0x44; s[n++] = 0x39; s[n++] = 0xc2;
  s[n++] = 0x73; j_slow1 = n++;
  s[n++] = 0x48; s[n++] = 0x69; s[n++] = 0xd2; *(uint32_t*)(s + n) = 0x314; n += 4;
  s[n++] = 0x66; s[n++] = 0x42; s[n++] = 0x39; s[n++] = 0x9c; s[n++] = 0x2a;
  *(uint32_t*)(s + n) = regs; n += 4;
  s[n++] = 0x75; j_slow2 = n++;
  n = put_jmp_abs(s, n, exe_base + RIX_FOUND);
  s[j_slow1] = (unsigned char)(n - (j_slow1 + 1));
  s[j_slow2] = (unsigned char)(n - (j_slow2 + 1));
  s[n++] = 0x31; s[n++] = 0xc0;
  s[n++] = 0x45; s[n++] = 0x85; s[n++] = 0xc0;
  s[n++] = 0x74; j_none = n++;
  j_loop = n;
  s[n++] = 0x89; s[n++] = 0xc2;
  s[n++] = 0x48; s[n++] = 0x69; s[n++] = 0xd2; *(uint32_t*)(s + n) = 0x314; n += 4;
  s[n++] = 0x66; s[n++] = 0x42; s[n++] = 0x39; s[n++] = 0x9c; s[n++] = 0x2a;
  *(uint32_t*)(s + n) = regs; n += 4;
  s[n++] = 0x74; j_hit = n++;
  s[n++] = 0xff; s[n++] = 0xc0;
  s[n++] = 0x44; s[n++] = 0x39; s[n++] = 0xc0;
  s[n++] = 0x72; j_next = n++;
  s[j_next] = (unsigned char)(j_loop - (j_next + 1));
  s[j_none] = (unsigned char)(n - (j_none + 1));
  n = put_jmp_abs(s, n, exe_base + RIX_NONE);
  s[j_hit] = (unsigned char)(n - (j_hit + 1));
  s[n++] = 0x44; s[n++] = 0x0f; s[n++] = 0xb7; s[n++] = 0xc3;
  s[n++] = 0x66; s[n++] = 0x42; s[n++] = 0x89; s[n++] = 0x04; s[n++] = 0x41;
  n = put_jmp_abs(s, n, exe_base + RIX_FOUND);
  FlushInstructionCache(GetCurrentProcess(), t, n);
  DWORD old;
  if (!VirtualProtect(site, 5, PAGE_EXECUTE_READWRITE, &old)) return 4;
  site[0] = 0xE9; *(int32_t*)(site + 1) = (int32_t)((int64_t)(uintptr_t)t - (int64_t)(uintptr_t)(site + 5));
  VirtualProtect(site, 5, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, 5);
  if (!VirtualProtect(skip, 2, PAGE_EXECUTE_READWRITE, &old)) return 4;
  skip[0] = 0xEB; skip[1] = (unsigned char)(RIX_AFTER - (RIX_SKIP + 2));
  VirtualProtect(skip, 2, old, &old);
  FlushInstructionCache(GetCurrentProcess(), skip, 2);
  logf("fl26swiss: team-to-league lookup indexed (REGS +0x%x, COUNT +0x%x, stub %d bytes)", regs, count, n);
  return 0;
}

static unsigned rec_region(const unsigned char* rr)
{
  static const unsigned char NEW[7] = { 0,0,0,0,0,0,0 };
  unsigned six = (*(const uint32_t*)(rr + 0x30c) >> 7) & 0x3f;
  if (g_base && !memcmp((const void*)(uintptr_t)(g_base + 0x1541639), NEW, sizeof NEW)
      && rr[0x2ff] == 0x5a && rr[0x2fe] <= 127)
    return rr[0x2fe];
  return six;
}

static void split_keys(void)
{
  static uint32_t said_nc = 0;
  if (!g_carry_stub || g_carry_keys >= CARRY_SLOTS) return;
  for (int k = 0; k < g_nsplits; k++) {
    unsigned char* rr = get_rec(SPLITS[k].regular);
    if (!rr || ((*(uint32_t*)(rr + 0x308) >> 23) & 0x3f) != 12) continue;
    unsigned key = rec_region(rr);
    if (nocarry(SPLITS[k].total)) {
      if (k < 32 && !(said_nc & (1u << k))) {
        said_nc |= 1u << k;
        logf("fl26swiss: reg %u -- Apertura/Clausura under key %u: the Clausura starts from zero%s",
             (unsigned)SPLITS[k].regular, key, key == 12 || key == 15 ? " -- NOT: the game carries key 12/15 itself" : "");
      }
      continue;
    }
    if (key == 12 || key == 15) continue;
    unsigned char imm = (unsigned char)(key - 12);
    int have = 0;
    for (unsigned i = 0; i < g_carry_keys; i++) if (g_carry_stub[12 + 5 * i] == imm) have = 1;
    if (have || g_carry_keys >= CARRY_SLOTS) continue;
    g_carry_stub[12 + 5 * g_carry_keys++] = imm;
    logf("fl26swiss: reg %u -- split under key %u: the groups start from its points (0x14134a540)",
         (unsigned)SPLITS[k].regular, key);
  }
}

#define SPLIT_SKIP 3

static uint32_t rec_rounds(uint16_t id)
{
  unsigned char* rec = get_rec(id);
  if (!rec) return 0;
  uint32_t clubs = *(uint32_t*)(rec + 0x30c) & 0x7f, legs = *(uint32_t*)(rec + 0x308) >> 29;
  return (clubs & 1 ? clubs : clubs - 1) * legs;
}

static uint64_t split_dates(uint16_t id, uint64_t reg, void* vec, int part, const split_t* s)
{
  vec_t* v = (vec_t*)vec;
  static uint16_t said[16]; static int nsaid = 0; int seen = 0;
  SAID_RESET(nsaid);
  for (int k = 0; k < nsaid; k++) if (said[k] == id) seen = 1;
  if (!seen && nsaid < 16) said[nsaid++] = id;

  if (part == 1) {
    uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)(reg, vec);
    if (v->b) v->e = v->b;
    if (!seen) logf("fl26swiss: reg %u -- split total, no dates of its own", (unsigned)id);
    return rv;
  }
  uint32_t n1 = rec_rounds(s->regular), n2 = 0;
  for (int g = 0; g < 3; g++) if (s->group[g]) { uint32_t r = rec_rounds(s->group[g]); if (r > n2) n2 = r; }
  uint32_t T = n1 + n2, n = part == 2 ? n1 : rec_rounds(id);
  uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | (T <= 38 ? MID_CAL_REG : LONG_CAL_REG), vec);
  size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  date_t* r = (date_t*)v->b;
  if (!n1 || !n2 || !n || T < 2 || T > 64 || have < T) {
    if (v->b) v->e = v->b;
    if (!seen) logf("fl26swiss: reg %u -- split phase NOT dated (regular %u, groups %u, this %u, calendar %u)",
                    (unsigned)id, n1, n2, n, (unsigned)have);
    return rv;
  }
  uint16_t line[64]; size_t L;
  if (T <= 38) {
    size_t skip = 38 - T < SPLIT_SKIP ? 38 - T : SPLIT_SKIP;
    L = 38 - skip; for (size_t i = 0; i < L; i++) line[i] = SCOT_DAYS[skip + i];
  }
  else { L = have; for (size_t i = 0; i < L; i++) line[i] = (uint16_t)r[i].day; }
  uint32_t first = part == 2 ? 0 : n1;
  for (uint32_t i = 0; i < n; i++) {
    uint32_t t = first + i;
    size_t j = (size_t)((t * (L - 1) * 2 + (T - 1)) / (2 * (T - 1)));
    r[i].day = line[j];
    r[i].round = i;
    r[i].kind = FL26_DATE_KIND_LEAGUE;
  }
  v->e = v->b + (size_t)n * sizeof(date_t);
  league_rest(id, r, n);
  if (!seen)
    logf("fl26swiss: reg %u -- split %s of %u: %u rounds on days %u..%u (season %u+%u on a %u-date line)",
         (unsigned)id, part == 2 ? "regular phase" : "group", (unsigned)s->total, n,
         r[0].day, r[n - 1].day, n1, n2, (unsigned)L);
  if (!seen && part == 2 && id > 175) check_reg(id, "dated");
  return rv;
}

#define MAX_DATELIKE 256
static uint16_t g_dlike[MAX_DATELIKE][2]; static int g_ndlike = 0;

static uint16_t g_dshift[MAX_DATELIKE][2]; static int g_ndshift = 0;

typedef struct {
  uint16_t id, n;
  uint16_t day[MAX_DATE_DAYS];
} datedays_t;

static datedays_t g_ddays[MAX_DATELIKE];
static int g_nddays = 0;

#define CALENDAR_CUP_TEARDOWN_LIKE   55
#define CALENDAR_SUPER_TEARDOWN_LIKE 97

static uint16_t date_shift_for(uint16_t id)
{
  for (int i = 0; i < g_ndshift; i++)
    if (g_dshift[i][0] == id) return g_dshift[i][1];
  return 0;
}

static const datedays_t* date_days_for(uint16_t id)
{
  for (int i = 0; i < g_nddays; i++)
    if (g_ddays[i].id == id) return &g_ddays[i];
  return 0;
}

static int cal_cup_days(uint16_t id, uint32_t* out, int cap)
{
  int n = 0;
  for (int k = 0; k < g_ncd; k++) {
    int mine = 0;
    for (int t = 0; t < g_cd[k].ntier; t++) if (g_cd[k].tier[t] == id) mine = 1;
    if (!mine) continue;
    for (int i = 0; i < g_ndlike; i++) {
      if (g_dlike[i][0] != g_cd[k].reg || g_dlike[i][1] != CALENDAR_NATCUP_LIKE) continue;
      const datedays_t* dd = date_days_for(g_cd[k].reg);
      uint16_t sh = date_shift_for(g_cd[k].reg);
      if (dd) for (int j = 0; j < dd->n && n < cap; j++) out[n++] = dd->day[j];
      else for (int j = 0; j < 12 && n < cap; j++) out[n++] = sh ? (NATCUP_DAYS[j] + sh) % 365u : natcup_day(j);
      return n;
    }
  }
  if (g_calendar_natcup_ndays)
    for (int j = 0; j < g_calendar_natcup_ndays && n < cap; j++) out[n++] = g_calendar_natcup_days[j];
  else if (g_calendar_natcup_shift)
    for (int j = 0; j < 12 && n < cap; j++) out[n++] = (NATCUP_DAYS[j] + g_calendar_natcup_shift) % 365u;
  return n;
}

static int calendar_natcup_round_slot(uint32_t round)
{
  static const uint16_t rounds[7] = {
    0x2e, 0x2f, 0x30, 0x33, 0x34, 0x35, 0x36
  };

  for (int i = 0; i < 7; i++)
    if (round == rounds[i]) return i;

  return -1;
}

static int calendar_natcup_slot(uint32_t round, uint32_t kind)
{
  int r = calendar_natcup_round_slot(round);
  if (r < 0 || kind > 1) return -1;
  return 2 * r + (int)kind;
}

__declspec(dllexport) int fl26_swiss_datedays(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;

  if (n == 0) {
    g_nddays = 0;
    g_calendar_natcup_ndays = 0;
    return 0;
  }

  if (n < 2 || n > MAX_DATE_DAYS + 1) return -1;

  uint16_t id = v[0];
  if (id < 2) return 0;

  int k = -1;
  for (int i = 0; i < g_nddays; i++)
    if (g_ddays[i].id == id) {
      k = i;
      break;
    }

  if (k < 0) {
    if (g_nddays >= MAX_DATELIKE) return 0;
    k = g_nddays++;
  }

  g_ddays[k].id = id;
  g_ddays[k].n = (uint16_t)(n - 1);

  for (int i = 1; i < n; i++)
    g_ddays[k].day[i - 1] = (uint16_t)(v[i] % 365u);

  for (int i = 0; i < g_ndlike; i++)
    if (g_dlike[i][0] == id &&
        g_dlike[i][1] == CALENDAR_NATCUP_LIKE) {
      g_calendar_natcup_ndays = n - 1;
      memcpy(g_calendar_natcup_days, g_ddays[k].day,
             (size_t)g_calendar_natcup_ndays * sizeof(uint16_t));
    }

  logf("fl26swiss: explicit date days set for reg %u (%d records)",
       (unsigned)id, n - 1);
  return 1;
}

__declspec(dllexport) int fl26_swiss_dateshift(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  if (n > MAX_DATELIKE) n = MAX_DATELIKE;

  g_calendar_natcup_shift = 0;
  int k = 0;
  for (int i = 0; i < n; i++) {
    uint16_t id = v[2 * i];
    uint16_t shift = (uint16_t)(v[2 * i + 1] % 365u);

    if (id >= 2 && shift) {
      g_dshift[k][0] = id;
      g_dshift[k][1] = shift;

      for (int j = 0; j < g_ndlike; j++)
        if (g_dlike[j][0] == id && g_dlike[j][1] == CALENDAR_NATCUP_LIKE)
          g_calendar_natcup_shift = shift;

      k++;
    }
  }

  g_ndshift = k;
  logf("fl26swiss: date shift set for %d cup(s)", k);
  return k;
}

__declspec(dllexport) int fl26_swiss_datelike(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  if (n > MAX_DATELIKE) n = MAX_DATELIKE;
  int k = 0;
  for (int i = 0; i < n; i++)

    if (v[2 * i] >= 2 && v[2 * i] != v[2 * i + 1] && v[2 * i + 1] >= 2 && v[2 * i + 1] <= 175) { g_dlike[k][0] = v[2 * i]; g_dlike[k][1] = v[2 * i + 1]; k++; }
  g_ndlike = k;
  logf("fl26swiss: %d cup(s) dated as the shipped cup they were copied from", k);
  return k;
}

#define OWN_MAX 32
static void moved_cup_days(const date_t* own, int nown, void* vec)
{
  vec_t* v = (vec_t*)vec;
  size_t have = (v && v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  size_t cap = (v && v->b && v->c >= v->b) ? (size_t)(v->c - v->b) / sizeof(date_t) : 0;
  if (!have || nown < 1 || (size_t)nown > cap) return;
  date_t* r = (date_t*)v->b;
  uint32_t d[OWN_MAX]; int nd = 0;
  for (size_t j = 0; j < have; j++) {
    int dup = 0;
    for (int k = 0; k < nd; k++) if (d[k] == r[j].day) dup = 1;
    if (!dup && nd < OWN_MAX) d[nd++] = r[j].day;
  }
#define SEASON_KEY(x) (((x) + 365u - SECOND_HALF) % 365u)
  for (int a = 1; a < nd; a++)
    for (int b = a; b > 0 && SEASON_KEY(d[b]) < SEASON_KEY(d[b - 1]); b--) { uint32_t t = d[b]; d[b] = d[b - 1]; d[b - 1] = t; }
#undef SEASON_KEY
  if (nown > nd) return;
  for (int j = 0; j < nown; j++) {
    int k = nown == 1 ? nd - 1 : (j * (nd - 1) * 2 + (nown - 1)) / (2 * (nown - 1));
    r[j] = own[j];
    r[j].day = d[k];
  }
  v->e = v->b + (size_t)nown * sizeof(date_t);
}

static void aug_scup_before_league(uint16_t id, void* vec)
{
  const cal_scup_t* cs = 0;
  for (int i = 0; i < g_naug_scup; i++) if (g_aug_scup[i].reg == id) cs = &g_aug_scup[i];
  vec_t* v = (vec_t*)vec;
  size_t n = (v && v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  int f = -1, t = today();
  for (int k = 0; cs && k < g_nlfirst; k++) if (g_lfirst[k].id == cs->league) f = g_lfirst[k].day;
  if (!cs || !n || n > 2 || f < 0 || t < 0) return;
  date_t* r = (date_t*)v->b;
  uint32_t fp = season_pos((uint32_t)f), tp = season_pos((uint32_t)t), late = 0;

  if (t >= 140 && t < 182) tp = 0;
  for (size_t j = 0; j < n; j++) if (r[j].day >= 365 || season_pos(r[j].day) >= fp) late = 1;
  if (!late) return;
  uint32_t gap = n == 2 ? 4 : 0;
  if (fp < tp + 2 + gap) {
    logf("fl26swiss: reg %u -- super cup after league %u's first round (day %d), no day left before it",
         (unsigned)id, (unsigned)cs->league, f);
    return;
  }
  uint32_t want = fp >= tp + 8 + gap ? fp - 7 : tp + 1 + gap;
  uint32_t was = r[0].day;
  for (size_t j = 0; j < n; j++) {
    uint32_t p = want - gap * (uint32_t)(n - 1 - j);
    r[j].day = p < 183 ? p + 182 : p - 183;
  }
  logf("fl26swiss: reg %u -- super cup on day %u, before league %u's first round on day %d (was day %u)",
       (unsigned)id, r[n - 1].day, (unsigned)cs->league, f, was);
}

static uint64_t datelike_dates(uint16_t id, uint64_t reg, void* vec)
{
  static uint16_t said[MAX_DATELIKE]; static int nsaid = 0;
  for (int i = 0; i < g_ndlike; i++) {
    if (g_dlike[i][0] != id) continue;

    static date_t own[OWN_MAX]; int nown = 0;
    if (id <= 175 && !date_days_for(id) && !date_shift_for(id)) {
      ((date_fn)(uintptr_t)g_tramp_date)(reg, vec);
      vec_t* ov = (vec_t*)vec;
      size_t on = (ov && ov->b && ov->e >= ov->b) ? (size_t)(ov->e - ov->b) / sizeof(date_t) : 0;
      if (on <= OWN_MAX) { memcpy(own, ov->b, on * sizeof(date_t)); nown = (int)on; }
      if (ov && ov->b) ov->e = ov->b;
      for (int a = 1; a < nown; a++)
        for (int b = a; b > 0 && (own[b].round < own[b - 1].round ||
             (own[b].round == own[b - 1].round && own[b].kind < own[b - 1].kind)); b--) {
          date_t t = own[b]; own[b] = own[b - 1]; own[b - 1] = t; }
    }
    uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | g_dlike[i][1], vec);
    const datedays_t* dd = date_days_for(id);

    if (dd) {
      vec_t* sv = (vec_t*)vec;
      size_t sn = (sv && sv->b && sv->e >= sv->b)
                ? (size_t)(sv->e - sv->b) / sizeof(date_t) : 0;
      date_t* sr = sv ? (date_t*)sv->b : 0;
      int ok = sr != 0;

      if (ok && g_dlike[i][1] == CALENDAR_NATCUP_LIKE && dd->n == 7) {
        for (size_t j = 0; j < sn; j++)
          if (calendar_natcup_round_slot(sr[j].round) < 0)
            ok = 0;

        if (ok)
          for (size_t j = 0; j < sn; j++)
            sr[j].day = dd->day[calendar_natcup_round_slot(sr[j].round)];
      } else if (ok && g_dlike[i][1] == CALENDAR_NATCUP_LIKE && dd->n == 14) {
        for (size_t j = 0; j < sn; j++)
          if (calendar_natcup_slot(sr[j].round, sr[j].kind) < 0)
            ok = 0;

        if (ok)
          for (size_t j = 0; j < sn; j++)
            sr[j].day = dd->day[calendar_natcup_slot(sr[j].round, sr[j].kind)];
      } else if (ok && g_dlike[i][1] == CALENDAR_SUPER_TEARDOWN_LIKE && dd->n == 1) {
        for (size_t j = 0; j < sn; j++)
          sr[j].day = dd->day[0];
      } else if (ok && g_dlike[i][1] == CALENDAR_SUPER_TEARDOWN_LIKE && dd->n == 2) {
        for (size_t j = 0; j < sn; j++)
          if (sr[j].kind > 1)
            ok = 0;

        if (ok)
          for (size_t j = 0; j < sn; j++)
            sr[j].day = dd->day[sr[j].kind];
      } else if (ok && sn == dd->n) {
        for (size_t j = 0; j < sn; j++)
          sr[j].day = dd->day[j];
      } else {
        ok = 0;
      }

      if (!ok)
        logf("fl26swiss: reg %u -- explicit dates rejected: game gave %u records, world has %u",
             (unsigned)id, (unsigned)sn, (unsigned)dd->n);
    } else {
      uint16_t shift = date_shift_for(id);

      if (shift) {
        vec_t* sv = (vec_t*)vec;
        size_t sn = (sv && sv->b && sv->e >= sv->b)
                  ? (size_t)(sv->e - sv->b) / sizeof(date_t) : 0;
        date_t* sr = sv ? (date_t*)sv->b : 0;

        for (size_t j = 0; sr && j < sn; j++)
          sr[j].day = (sr[j].day + shift) % 365u;
      } else {
        natcup_fix(id, vec);
      }
    }
    if (nown) moved_cup_days(own, nown, vec);
    aug_scup_before_league(id, vec);
    nt_cup_clear(id, vec);
    vec_t* v = (vec_t*)vec;
    size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
    int seen = 0;
    for (int k = 0; k < nsaid; k++) if (said[k] == id) seen = 1;
    if (!seen && nsaid < MAX_DATELIKE) {
      said[nsaid++] = id;
      date_t* r = (date_t*)v->b;
      if (have) logf("fl26swiss: reg %u -- dated as %u: %u dates, days %u..%u", (unsigned)id, (unsigned)g_dlike[i][1],
                     (unsigned)have, r[0].day, r[have - 1].day);
      else logf("fl26swiss: reg %u -- dated as %u: the game gave no dates", (unsigned)id, (unsigned)g_dlike[i][1]);
      if (nown && have) {
        char ob[400]; int op = 0; ob[0] = 0;
        for (size_t j = 0; j < have && op < (int)sizeof ob - 24; j++)
          op += snprintf(ob + op, sizeof ob - (size_t)op, "%x/%u:%u ", r[j].round, r[j].kind, r[j].day);
        logf("fl26swiss: reg %u -- its own %d round date(s) on those days (round/leg:day): %s", (unsigned)id, nown, ob);
      }
    }
    return rv;
  }
  return (uint64_t)-1;
}

#define AFC_GROUPS 15
#define AFC_KO     16
static int afc_reg(uint16_t id)
{
  return id == AFC_KO || id == AFC_GROUPS || (id > 1024 && (id & 0x3ff) == AFC_GROUPS && id <= AFC_GROUPS + 1024 * 8);
}
static uint32_t midweek(uint32_t d)
{
  static const int to[7] = { 0, -1, -2, 2, 1, 0, 0 };
  if (d >= 365) return d;
  return (uint32_t)(((int)d + 365 + to[d % 7]) % 365);
}

static int game_date(void);

static int career_has_past(int gdate)
{
  static int key = -1, val = 0;
  if (gdate == key) return val;
  uint32_t cap = 0; const unsigned char* mt = br_matches(&cap);
  if (!mt) return 0;
  key = gdate; val = 0;
  for (uint32_t i = 0; i < cap && !val; i++) {
    const unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
    int y = *(const uint16_t*)(m + 8);
    val = *(const uint16_t*)m != 0xffff && (m[7] & 0x40) && y >= 1990 && y < gdate / 365;
  }
  return val;
}
static void career_mark(const char* where)
{
  abs_day();
  if (g_new_career || g_day_ticked) return;
  int t = today();
  if (t == 0) { int g = game_date(); if (g >= 0 && career_has_past(g)) return; }
  if ((t >= SECOND_HALF && t <= 240) || t == 0) {
    g_new_career = 1; g_built_gdate = game_date(); g_built_stored = 0;
    logf("fl26swiss: a new career, built on day %d (%s)", t, where);
  }
}
uint64_t date_handler(uint64_t reg, void* vec)
{
  uint16_t id = (uint16_t)reg;
  if (vec) br_shape(id, "its dates");
  if (vec) career_mark("its dates");
  if (vec) nt_sample(reg, vec);
  if (vec && g_ndlike) {
    for (int i = 0; i < g_ndlike; i++) if (g_dlike[i][0] == id) return datelike_dates(id, reg, vec);
  }
  {
    const split_t* s; int part;
    if (vec && (part = split_part(id, &s)) != 0) { uint64_t rv = split_dates(id, reg, vec, part, s); split_keys(); return rv; }
  }
  if (vec && (cwc_id(id) || id == CWC_KO) && cwc_world()) return cwc_dates(id, reg, vec);
  if (vec) {
    int ko, k = ccup_of(id, &ko);
    if (k >= 0 && ccup_world(&g_ccup[k])) return ccup_dates(k, ko, id, reg, vec);
  }
  if (vec) {
    { uint64_t krv; if (kc_dates(reg, vec, &krv)) return krv; }
    { uint64_t brv; if (br_grid_dates(reg, vec, &brv) || sd_dates(reg, vec, &brv) || cq_dates(reg, vec, &brv)) return brv; }

    int tk, li = lpre_of(id, &tk);
    if (li >= 0) {
      const lpre_t* l = &g_lpre[li];

      uint16_t src = l->single ? (uint16_t)(tk >= 0 ? 1024 + CONM_LIBQ_REG : CONM_LIBQ_REG)
                               : (uint16_t)((id & ~0x3ff) | 2);
      uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | src, vec);
      vec_t* v = (vec_t*)vec;
      size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
      date_t* r = (date_t*)v->b;
      static unsigned char said[MAX_LPRE];
      if (l->single && have >= 1) {
        r[0].day = l->days[0];
        r[0].kind = 2;
        v->e = v->b + sizeof(date_t);
        if (!said[li]++)
          logf("fl26swiss: reg %u -- one-match pre-round dated day %u (%u record(s) -> 1)",
               (unsigned)id, l->days[0], (unsigned)have);
        return rv;
      }
      for (size_t i = 0; i < have; i++) r[i].day = l->days[i < 2 ? i : 1];
      if (!said[li]++)
        logf("fl26swiss: reg %u -- league cup pre-round dated days %u and %u (%u record(s))", (unsigned)id,
             l->days[0], l->days[1], (unsigned)have);
      return rv;
    }
  }
  if (vec && afc_reg(id)) {
    uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)(reg, vec);
    vec_t* v = (vec_t*)vec;
    size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
    date_t* r = (date_t*)v->b;
    int moved = 0;
    for (size_t i = 0; i < have; i++) {
      uint32_t d = midweek(r[i].day);
      if (d != r[i].day) { r[i].day = d; moved++; }
    }
    cont_note(id, vec);
    static unsigned char said[2];
    if (have && !said[id == AFC_KO]++)
      logf("fl26swiss: reg %u -- AFC Champions League %s: %d of %u date(s) moved to midweek, days %u..%u",
           (unsigned)id, id == AFC_KO ? "knockout" : "groups", moved, (unsigned)have, r[0].day, r[have - 1].day);
    return rv;
  }
  if (european(id)) seen_once(1, id, 0);

  if (vec && g_native_uefa && ((id >= 3 && id <= 6) || id == 1027 || id == 1029)) {
    uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)(reg, vec);
    vec_t* v = (vec_t*)vec;
    size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
    static int said[8], sk = -1000;
    { int k_ = log_season(); if (k_ != sk) { sk = k_; memset(said, 0, sizeof said); } }
    if (!said[id >= 1024 ? 6 + (id == 1029) : id - 3]++) {
      char b[200]; int o = 0;
      for (size_t i = 0; i < have && i < 20 && o < 190; i++)
        o += snprintf(b + o, sizeof b - o, " %u", ((date_t*)v->b)[i].day);
      logf("fl26swiss: reg %u -- FL27's own, its %u date(s) kept:%s", (unsigned)id, (unsigned)have, b);
    }
    return rv;
  }
  if (vec && is_playoff(id)) {
    uint64_t prv = ((date_fn)(uintptr_t)g_tramp_date)(reg, vec);
    vec_t* v = (vec_t*)vec;
    size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
    date_t* r = (date_t*)v->b;
    if (g_po_enabled && po_season_half()) {
      for (size_t i = 0; i < have; i++) r[i].day = eday(CUPS[0].days[i < 2 ? i : 1]);
      static int said = 0;
      SAID_RESET(said);
      if (have && !said++) logf("fl26swiss: reg %u -- knockout play-off dated days %u and %u (%u record(s))",
                                (unsigned)id, eday(CUPS[0].days[0]), eday(CUPS[0].days[1]), (unsigned)have);
      return prv;
    }

    for (size_t i = 0; i < have; i++)
      if (r[i].day >= 200 && r[i].day < 300) r[i].day = qr_day(0, r[i].day < 234 ? 0 : 1);
    SAID_RESET(g_playoff_said);
    if (have && !g_playoff_said++)
      logf("fl26swiss: reg %u -- play-off on days %u and %u (shipped 230 and 237), first leg on day %u",
           (unsigned)id, qr_day(0, 0), qr_day(0, 1), r[0].day);
    return prv;
  }
  if (vec && (new_po(id) || q_added(id) >= 0)) {

    int qi = q_added(id), ci = qi >= 0 ? qi % NQ : (id & 0x3ff) == UEL_PO ? 1 : 2;
    uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)((reg & ~(uint64_t)0xffff) | (uint16_t)((id & ~0x3ff) | 2), vec);
    vec_t* v = (vec_t*)vec;
    size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
    date_t* r = (date_t*)v->b;

    int aug = q_summer() || qi >= 0;
    uint32_t days[2];
    for (int l = 0; l < 2; l++) days[l] = qi >= 0 ? qr_day(qi / NQ, l) : aug ? qr_day(0, l) : eday(CUPS[ci].days[l]);
    for (size_t i = 0; i < have; i++) r[i].day = days[i < 2 ? i : 1];
    static int said[2][NQR], sk = -1000;
    { int k_ = log_season(); if (k_ != sk) { sk = k_; memset(said, 0, sizeof said); } }
    int si = qi >= 0 ? qi : ci;
    if (!said[aug][si]++)
      logf("fl26swiss: reg %u -- %s %s %s dated days %u and %u (%u record(s))", (unsigned)id, CUPS[ci].name,
           aug ? "August" : "knockout", qi >= 0 ? QSTAGE[qi / NQ] : "play-off", days[0], days[1], (unsigned)have);
    return rv;
  }
  if (vec && (id == UECL_KO || id == 4 || id == 6)) {

    uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)(id == UECL_KO ? (reg & ~(uint64_t)0xffff) | 6 : reg, vec);
    vec_t* v = (vec_t*)vec;
    size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
    date_t* r = (date_t*)v->b;
    int k = id == 4 ? 0 : id == 6 ? 1 : 2;
    static int said[3];
    { static int sk = -1000; int k_ = log_season(); if (k_ != sk) { sk = k_; memset(said, 0, sizeof said); } }
    if (have == 9) {

      r[0].day = r[2].day = eday(KO_DAYS[k][0]);
      r[1].day = r[3].day = eday(KO_DAYS[k][1]);
      for (int i = 4; i < 9; i++) r[i].day = eday(KO_DAYS[k][i - 2]);
      if (!said[k]++) logf("fl26swiss: reg %u -- knockout (9 records) on UEFA's dates: %u/%u, %u/%u, %u/%u, final %u",
                           (unsigned)id, r[0].day, r[1].day, r[4].day, r[5].day, r[6].day, r[7].day, r[8].day);
    } else if (have == 7) {
      for (int i = 0; i < 7; i++) r[i].day = eday(KO_DAYS[k][i]);
      if (!said[k]++) logf("fl26swiss: reg %u -- knockout on UEFA's dates: %u/%u, %u/%u, %u/%u, final %u",
                           (unsigned)id, r[0].day, r[1].day, r[2].day, r[3].day, r[4].day, r[5].day, r[6].day);
    } else if (!said[k]++) {
      logf("fl26swiss: reg %u -- knockout calendar has %u date(s), not 7; left as the game gave it",
           (unsigned)id, (unsigned)have);
      for (size_t i = 0; i < have && i < 16; i++)
        logf("fl26swiss:   date %u: day %u round %u kind %u", (unsigned)i, r[i].day, r[i].round, r[i].kind);
    }
    return rv;
  }
  if (vec && (our_league(id) || eudate(id))) {
    uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)(reg, vec);
    league_dates(id, reg, vec);
    return rv;
  }
  if (vec && !ours(id)) {
    uint64_t rv = ((date_fn)(uintptr_t)g_tramp_date)(reg, vec);
    cont_note(id, vec);
    if (natcup_fix(id, vec)) return rv;
    vec_t* v = (vec_t*)vec;
    size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
    if (have >= 2 && have <= 64 && !br_league_dates(id, (date_t*)v->b, (uint32_t)have)
        && rest_league(id, have)) rest_dates(id, (date_t*)v->b, (uint32_t)have);
    return rv;
  }
  if (!vec || !ours(id))
    return ((date_fn)(uintptr_t)g_tramp_date)(reg, vec);

  uint64_t rv = ((date_fn)(uintptr_t)(g_base + CASE5_RVA))(reg, vec);

  vec_t* v = (vec_t*)vec;
  size_t have = (v->b && v->e >= v->b) ? (size_t)(v->e - v->b) / sizeof(date_t) : 0;
  int six = id == UECL_ROW;
  int nmd = six ? FL26_SWISS6_MATCHDAYS : FL26_SWISS36_MATCHDAYS;
  if (have < (size_t)nmd) {
    logf("fl26swiss: reg %u wanted %d matchdays but the shipped calendar gave %u -- left alone",
         (unsigned)id, nmd, (unsigned)have);
    return rv;
  }

  date_t* r = (date_t*)v->b;
  uint32_t shift = six ? 0 : day_shift(id);
  const uint32_t* days = six ? UECL_DAYS : SWISS_DAYS;
  for (int i = 0; i < nmd; i++) {
    r[i].day   = (six ? eday(days[i]) : swiss_day(i)) + shift;
    r[i].round = (uint32_t)i;
    r[i].kind  = FL26_DATE_KIND_LEAGUE;
  }
  v->e = v->b + (size_t)nmd * sizeof(date_t);
  g_stat[4]++;

  static uint16_t said[MAX_REGS]; static int nsaid = 0; int seen = 0;
  SAID_RESET(nsaid);
  for (int k = 0; k < nsaid; k++) if (said[k] == id) seen = 1;
  if (!seen && nsaid < MAX_REGS) said[nsaid++] = id;
  if (!seen)
    logf("fl26swiss: reg %u -- calendar written: %d matchdays, days %u..%u",
         (unsigned)id, nmd, r[0].day, r[nmd - 1].day);
  return rv;
}

#define CUPSEL_VT_RVA   0x2692d18
#define CUPSEL_INIT_RVA 0xb1c990
typedef char (*cupsel_fn)(void* self, uint64_t a, uint64_t b, uint64_t c);
static uint32_t g_cupsel_n = 0;
char cupsel_handler(unsigned char* self, uint64_t a, uint64_t b, uint64_t c)
{
  unsigned char** pb = (unsigned char**)(self + 0x90);
  unsigned char** pe = (unsigned char**)(self + 0x98);
  unsigned char* w = *pb;
  int gone = 0;
  for (unsigned char* p = *pb; p && p + 12 <= *pe; p += 12) {
    uint32_t cid = *(uint32_t*)p;
    uint16_t g = (uint16_t)((phkind_fn)(uintptr_t)(g_base + PHKIND_RVA))(&cid, 2);
    unsigned char* rec = g != 0xffff ? find_rec(g) : 0;
    if (rec && (rec[0x30c] & 0x7f) > 32) {
      if (g_cupsel_n++ < 8)
        logf("fl26swiss: Cup mode -- competition %u left out (group phase %u has %u clubs)",
             (unsigned)*(uint32_t*)p, (unsigned)g, (unsigned)(rec[0x30c] & 0x7f));
      gone++;
      continue;
    }
    if (w != p) memmove(w, p, 12);
    w += 12;
  }
  if (gone) *pe = w;
  return ((cupsel_fn)(uintptr_t)(g_base + CUPSEL_INIT_RVA))(self, a, b, c);
}

static int cupsel_install(uint64_t exe_base)
{
  uint64_t* slot = (uint64_t*)(uintptr_t)(exe_base + CUPSEL_VT_RVA);
  if (*slot != exe_base + CUPSEL_INIT_RVA) return 2;
  DWORD old;
  if (!VirtualProtect(slot, 8, PAGE_READWRITE, &old)) return 4;
  *slot = (uint64_t)(uintptr_t)cupsel_handler;
  VirtualProtect(slot, 8, old, &old);
  return 0;
}

#define MDLABEL_RVA 0x152a590
static const unsigned char SIG_MDLABEL[17] = {
  0,0, 0, 0, 0,0, 0,0, 0,0, 0,0, 0,0,0,0,0 };
typedef void* (*mdlabel_fn)(void* out, uint16_t* reg, uint32_t* md, uint32_t* leg, uint8_t a5, uint8_t a6);
unsigned char* g_tramp_mdlabel = 0;

static int ours_rep(uint16_t id)
{
  if (id < 0x400) return 0;
  for (int i = 0; i < g_nreg; i++) if ((g_reg[i] & 0x3ff) == (id & 0x3ff)) return 1;
  return 0;
}
void* mdlabel_handler(void* out, uint16_t* reg, uint32_t* md, uint32_t* leg, uint8_t a5, uint8_t a6)
{
  if (reg && md && *md < FL26_SWISS36_MATCHDAYS && ours_rep(*reg)) {
    uint32_t m = *md / 2;
    return ((mdlabel_fn)g_tramp_mdlabel)(out, reg, &m, leg, a5, a6);
  }
  return ((mdlabel_fn)g_tramp_mdlabel)(out, reg, md, leg, a5, a6);
}

#include "copa_nacional.h"
#include "diretoria_judges.h"
#include "preseason_sa.h"

static int hook(unsigned char* target, const unsigned char* sig, int n, void* handler, unsigned char** tramp_out)
{
  for (int i = 0; i < n; i++) if (target[i] != sig[i]) return 2;
  unsigned char* t = (unsigned char*)VirtualAlloc(0, 0x100, MEM_COMMIT|MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!t) return 3;
  memcpy(t, target, n);
  t[n] = 0xFF; t[n+1] = 0x25; *(uint32_t*)(t + n + 2) = 0; *(uint64_t*)(t + n + 6) = (uint64_t)(uintptr_t)(target + n);
  DWORD old;
  if (!VirtualProtect(target, n, PAGE_EXECUTE_READWRITE, &old)) return 4;
  target[0] = 0xFF; target[1] = 0x25; *(uint32_t*)(target + 2) = 0; *(uint64_t*)(target + 6) = (uint64_t)(uintptr_t)handler;
  for (int i = 14; i < n; i++) target[i] = 0x90;
  VirtualProtect(target, n, old, &old);
  FlushInstructionCache(GetCurrentProcess(), target, n);
  *tramp_out = t;
  return 0;
}

static int g_chained = 0;

#define STATE_FILE "fl26swiss-state.bin"
#define STATE_AGE  400
static int state_final_age(uint16_t rid, int gdate)
{

  if (rid==PA_KO) return (gdate/365+3)*365-1-gdate;
  if (rid==TARIJA_RESTAURAR) return TARIJA_RESTAURAR_IDADE;
  if (pais_chave_estado(rid)) return PAIS_TROFEU_IDADE;
  if (rid==TRFA27_FECHO || rid==PE_LOCAL_NACIONAL || rid==PE_LOCAL_NACIONAL+1) return 390;
  if (rid==65518 || rid==65519) return 550;

  if (rid==65516) return 730;
  if (rid>=65520 && rid<=65522) return 900;
  if (rid==62991 || rid==62992 || rid==63086) return 420;
  if (rid==65525 || rid==65526) return 430;
  return ((rid>=65497 && rid<=65505) || (rid>=65510 && rid<=65512) || (rid>=65468 && rid<=65470))?1100:STATE_AGE;
}
static const char STATE_MAGIC[8] = { 'F', 'L', '2', '6', 'S', 'S', 'T', '1' };
typedef struct {
  uint32_t user;
  int32_t gdate;
  uint16_t reg;
  uint8_t kind, n;

  uint32_t club[FINAL_MAX];
  uint32_t check;
} state_rec_t;

#define STATE_MAXREC (FINAL_N + CUPWIN_MAX + 1 + SEED_N)

#define STATE_READMAX 4096
#define STATE_BUILT 2

#define STATE_SEED 3
#define BUILT_SUMMER 300
static int g_st_off = -0x7fffffff, g_st_day = -0x7fffffff, g_st_busy = 0;
static uint32_t g_st_user = 0;

static uint32_t g_st_last = 0; static int g_st_moved = 0;
#if defined(FL26_RCAL_TEST) && !defined(FL26_STATE_TEST)
#define STATE_OFF
#endif
#ifdef FL26_STATE_TEST
int state_test_date(void);
uint32_t state_test_user(void);
const char* state_test_path(void);
#endif

static int game_date(void)
{
#ifdef FL26_STATE_TEST
  return state_test_date();
#else
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk) return -1;
  int t = *(uint16_t*)(blk + TODAY_OFF), y = *(uint16_t*)(blk + TODAY_OFF + 8);
  return t >= 365 || y < 1990 || y > 2200 ? -1 : y * 365 + t;
#endif
}
static uint32_t state_user(void)
{
#ifdef FL26_STATE_TEST
  return state_test_user();
#else
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  return user_club(o ? *(void**)(o + 0x48) : 0);
#endif
}

static const char* state_path(void)
{
#ifdef FL26_STATE_TEST
  return state_test_path();
#else
  static char path[1024]; static int told = 0;
  char d[sizeof path - 32];
  if (!fl26_save_dir(d, sizeof d)) {
    if (!told) logf("fl26swiss: state -- no Documents folder; kept tables live in memory only");
    told = 1;
    return 0;
  }
  snprintf(path, sizeof path, "%s\\" STATE_FILE, d);
  return path;
#endif
}
static uint32_t state_check(const state_rec_t* r)
{
  const unsigned char* p = (const unsigned char*)r;
  uint32_t h = 2166136261u;
  for (size_t i = 0; i < sizeof *r - sizeof r->check; i++) { h ^= p[i]; h *= 16777619u; }
  return h;
}

static HANDLE state_open(const char* p, int write)
{
  wchar_t w[MAX_PATH * 2];
  if (!fl26_u2w(p, w, MAX_PATH * 2)) return 0;
  HANDLE h = CreateFileW(w, GENERIC_READ | (write ? GENERIC_WRITE : 0), FILE_SHARE_READ, 0,
                         write ? OPEN_ALWAYS : OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, 0);
  if (h == INVALID_HANDLE_VALUE) return 0;
  char m[8]; DWORD got = 0;
  if (ReadFile(h, m, 8, &got, 0) && got == 8 && !memcmp(m, STATE_MAGIC, 8)) return h;
  LARGE_INTEGER size, zero; zero.QuadPart = 0;
  DWORD put = 0;
  if (write && got < 8 && GetFileSizeEx(h, &size) && size.QuadPart < 8 &&
      SetFilePointerEx(h, zero, 0, FILE_BEGIN) && SetEndOfFile(h) &&
      WriteFile(h, STATE_MAGIC, 8, &put, 0) && put == 8) return h;
  CloseHandle(h);
  return 0;
}

#define STATE_CAREER 4
#define CAR_WIT    9
#define CAR_MARKS  2048
#define CAR_IDS    16
#define CAR_PER_ID 6
#define CAR_EVERY  30
#define CAR_NEAR   90
static uint32_t g_car = 0;
static int g_car_novo = 0;
static int g_car_legado = 0, g_car_dia = -0x7fffffff, g_car_nw = 0;
typedef struct { uint32_t id; int gdate, legado, nw, pos, e2; uint32_t w[4 * CAR_WIT]; } car_marca_t;
static car_marca_t g_cm[CAR_MARKS];
static int g_ncm, g_cm_pos;

#define CAR_E2 0x32454550u
static int g_car_morto[CAR_MARKS], g_ncar_morto;

static int g_car_fim = 0x7fffffff, g_car_ate = 0x7fffffff;
static int car_morto(int pos)
{
  int lo = 0, hi = g_ncar_morto;
  while (lo < hi) { int m = (lo + hi) / 2; if (g_car_morto[m] < pos) lo = m + 1; else hi = m; }
  return g_car && lo < g_ncar_morto && g_car_morto[lo] == pos;
}
static int car_int_cmp(const void* a, const void* b) { int x = *(const int*)a, y = *(const int*)b; return (x > y) - (x < y); }

static int car_wdia(const uint32_t* x)
{
  static const int ini[12] = { 0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334 };
  unsigned mes = x[1] >> 24, dia = (x[1] >> 16) & 0xff;
  return mes < 1 || mes > 12 ? 0x7fffffff : (int)(x[0] & 0xffff) * 365 + ini[mes - 1] + (int)dia - 1;
}
#ifdef FL26_STATE_TEST_MATCHES
const unsigned char* state_test_matches(uint32_t* cap);
#endif

static const unsigned char* car_tabela(uint32_t* cap)
{
#if defined(FL26_STATE_TEST_MATCHES)
  return state_test_matches(cap);
#elif defined(FL26_STATE_TEST)
  (void)cap; return 0;
#else
  const unsigned char* bs = (const unsigned char*)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(g_base + MATCH_CAP_SITE);
  if (bs[0] != 0 /* offline */ || bs[1] != 0 /* offline */ || bs[2] != 0 /* offline */ || cs[0] != 0 /* offline */ || cs[1] != 0 /* offline */) return 0;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  *cap = *(const uint32_t*)(cs + 2);
  if (!blk || !*cap || *cap > 200000) return 0;
  return blk + *(const uint32_t*)(bs + 3);
#endif
}
static int car_jogada(const unsigned char* m)
{
  uint16_t y = *(const uint16_t*)(m + 8);
  return *(const uint16_t*)m != 0xffff && (m[7] & 0x40) && y >= 1990 && y <= 2200 && m[10] >= 1 && m[10] <= 12;
}
static uint32_t car_quando(const unsigned char* m) { return (uint32_t)*(const uint16_t*)(m + 8) * 512u + m[10] * 32u + m[11]; }
static void car_pack(const unsigned char* m, uint32_t* w)
{
  w[0] = (uint32_t)*(const uint16_t*)(m + 4) << 16 | *(const uint16_t*)(m + 8);
  w[1] = (uint32_t)m[10] << 24 | (uint32_t)m[11] << 16 | (uint32_t)m[0x1c] << 8 | m[0x1f];
  w[2] = *(const uint32_t*)(m + 0x14); w[3] = *(const uint32_t*)(m + 0x18);
}

static int car_testemunhas(uint32_t* w)
{
  uint32_t cap; const unsigned char* t = car_tabela(&cap);
  if (!t) return -1;
  const unsigned char* best[CAR_WIT]; int nb = 0;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = t + (size_t)i * MATCH_STRIDE;
    if (!car_jogada(m)) continue;
    uint16_t reg = *(const uint16_t*)(m + 4);
    int k = 0;
    while (k < nb && *(const uint16_t*)(best[k] + 4) != reg) k++;
    if (k < nb) { if (car_quando(m) > car_quando(best[k])) best[k] = m; continue; }
    if (nb < CAR_WIT) { best[nb++] = m; continue; }
    int lo = 0;
    for (int j = 1; j < nb; j++) if (car_quando(best[j]) < car_quando(best[lo])) lo = j;
    if (car_quando(m) > car_quando(best[lo])) best[lo] = m;
  }
  for (int k = 0; k < nb; k++) car_pack(best[k], w + 4 * k);
  return nb;
}
static uint32_t car_novo_id(void)
{
  LARGE_INTEGER q; QueryPerformanceCounter(&q);
  uint64_t x = (uint64_t)q.QuadPart ^ ((uint64_t)GetCurrentProcessId() << 32) ^ GetTickCount64() ^ (uintptr_t)&q;
  x ^= x >> 33; x *= 0xff51afd7ed558ccdull; x ^= x >> 33; x *= 0xc4ceb9fe1a85ec53ull; x ^= x >> 33;
  return (uint32_t)x ? (uint32_t)x : 1u;
}

static int car_escrever(HANDLE h, int gn, int an, uint32_t u)
{
  state_rec_t r; memset(&r, 0, sizeof r);
  int nw = car_testemunhas(r.club + 2);
  if (nw < 0) nw = 0;
  r.user = u; r.gdate = gn; r.reg = (uint16_t)(g_car_legado ? 1 : 0); r.kind = STATE_CAREER;
  r.n = (uint8_t)(2 + 4 * nw); r.club[0] = g_car; r.club[1] = (uint32_t)g_built_gdate; r.club[FINAL_MAX - 1] = CAR_E2;
  r.check = state_check(&r);
  LARGE_INTEGER size, end; DWORD put = 0;
  if (!GetFileSizeEx(h, &size)) return 0;
  end.QuadPart = size.QuadPart < 8 ? 8 : 8 + (size.QuadPart - 8) / (LONGLONG)sizeof r * (LONGLONG)sizeof r;
  if (!SetFilePointerEx(h, end, 0, FILE_BEGIN) || !SetEndOfFile(h) || !WriteFile(h, &r, sizeof r, &put, 0) || put != sizeof r)
    return 0;
  g_car_dia = an; g_car_nw = nw;
  return 1;
}
static void car_marcar(int gn, int an, uint32_t u)
{
#ifndef STATE_OFF
  const char* p = g_car ? state_path() : 0;
  HANDLE h = p ? state_open(p, 1) : 0;
  if (!h) return;
  if (!car_escrever(h, gn, an, u)) logf("fl26swiss: state -- career %08x: marker not written (error %lu) (C-05)", g_car, GetLastError());
  CloseHandle(h);
#else
  (void)gn; (void)an; (void)u;
#endif
}

static int car_e_marca(const state_rec_t* r)
{

  return r->kind == STATE_CAREER && r->reg <= 1 && r->check == state_check(r) && r->n >= 2 && r->n <= FINAL_MAX && (r->n - 2) % 4 == 0;
}

static int car_aceita(uint32_t seg) { return !g_car || seg == g_car || (!seg && g_car_legado); }
typedef struct { uint64_t k; int m; int j; } car_chave_t;
static uint64_t car_k(const uint32_t* w) { return ((uint64_t)w[0] << 32 | (w[1] & 0xffff0000u)) ^ ((uint64_t)w[2] * 0x9e3779b97f4a7c15ull) ^ ((uint64_t)w[3] << 17); }
static int car_ck_cmp(const void* a, const void* b) { uint64_t x = ((const car_chave_t*)a)->k, y = ((const car_chave_t*)b)->k; return (x > y) - (x < y); }

static void car_decidir(int gn, uint32_t u)
{
  uint32_t w[4 * CAR_WIT];
  int jog = car_testemunhas(w);
  g_car_novo = 0; g_ncar_morto = 0;
  if (jog < 0) { g_car = 0; g_car_legado = 0; return; }
  if (jog == 0) {
    g_car_novo = 1;
    g_car = car_novo_id(); g_car_legado = 0;
    int outros = 0;
    for (int i = 0; i < g_ncm; i++) if (g_cm[i].id) outros++;
    logf("fl26swiss: state -- club %08x: no match played in this save, a career just built: career %08x, the state file's records "
         "of other careers are not read (%d marker(s) dated today or before) (C-05)", u, g_car, outros);
    return;
  }

  uint32_t ids[CAR_IDS]; int nid = 0, ult[CAR_IDS], contra_any[CAR_IDS], perto[CAR_IDS], leg[CAR_IDS];
  static int sel[CAR_IDS * CAR_PER_ID]; int nsel = 0;
  for (int t = g_ncm - 1; t >= 0; t--) {
    const car_marca_t* c = &g_cm[(g_cm_pos - g_ncm + t + CAR_MARKS * 2) % CAR_MARKS];
    int k = 0;
    while (k < nid && ids[k] != c->id) k++;
    if (k == nid) {
      if (nid == CAR_IDS) continue;
      ids[nid] = c->id; ult[nid] = c->gdate; contra_any[nid] = 0; perto[nid] = gn - c->gdate <= CAR_NEAR; leg[nid] = 0; nid++;
    }
    if (c->legado) leg[k] = 1;
    int n_k = 0;
    for (int s = 0; s < nsel; s++) if (g_cm[sel[s]].id == c->id) n_k++;
    if (c->nw && n_k < CAR_PER_ID) sel[nsel++] = (int)(c - g_cm);
  }

  static car_chave_t ck[CAR_MARKS * CAR_WIT];
  static int agree[CAR_MARKS], contra[CAR_MARKS], forte[CAR_MARKS], abandonado[CAR_MARKS];
  int nck = 0;
  for (int s = 0; s < g_ncm; s++) {
    agree[s] = contra[s] = forte[s] = abandonado[s] = 0;
    for (int j = 0; j < g_cm[s].nw; j++) { ck[nck].k = car_k(g_cm[s].w + 4 * j); ck[nck].m = s; ck[nck].j = j; nck++; }
  }
  {
    uint32_t vid[64]; int vmin[64], nv = 0;
    for (int t = g_ncm - 1; t >= 0; t--) {
      int s = (g_cm_pos - g_ncm + t + CAR_MARKS * 2) % CAR_MARKS, k = 0;
      while (k < nv && vid[k] != g_cm[s].id) k++;
      if (k == nv) { if (nv == 64) continue; vid[nv] = g_cm[s].id; vmin[nv++] = 0x7fffffff; }
      if (vmin[k] <= g_cm[s].gdate) abandonado[s] = 1;
      if (g_cm[s].gdate < vmin[k]) vmin[k] = g_cm[s].gdate;
    }
  }
  qsort(ck, nck, sizeof ck[0], car_ck_cmp);
  uint32_t cap; const unsigned char* t = car_tabela(&cap);
  for (uint32_t i = 0; i < cap && nck; i++) {
    const unsigned char* m = t + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || *(const uint16_t*)(m + 8) < 1990 || *(const uint16_t*)(m + 8) > 2200) continue;
    uint32_t v[4]; car_pack(m, v);
    car_chave_t q = { car_k(v), 0, 0 };
    car_chave_t* f = (car_chave_t*)bsearch(&q, ck, nck, sizeof ck[0], car_ck_cmp);
    if (!f) continue;
    while (f > ck && f[-1].k == q.k) f--;
    for (; f < ck + nck && f->k == q.k; f++) {
      const uint32_t* x = g_cm[f->m].w + 4 * f->j;
      if (x[0] != v[0] || (x[1] >> 16) != (v[1] >> 16) || x[2] != v[2] || x[3] != v[3]) continue;
      if (!(m[7] & 0x40) || (x[1] & 0xffff) != (v[1] & 0xffff)) contra[f->m]++; else agree[f->m]++;
      if ((m[7] & 0x40) ? (x[1] & 0xffff) != (v[1] & 0xffff) : car_wdia(x) < gn - 1) forte[f->m]++;
    }
  }
  int best = -1, best_g = -0x7fffffff, a_best = 0, n_best = 0;
  for (int s0 = 0; s0 < nsel; s0++) {
    int s = sel[s0];
    const car_marca_t* c = &g_cm[s];
    int k = 0; while (ids[k] != c->id) k++;
    if (contra[s] && !abandonado[s]) contra_any[k] = 1;
    if (!contra[s] && agree[s] && agree[s] >= (c->nw < 3 ? c->nw : 3) && c->gdate > best_g) { best = k; best_g = c->gdate; a_best = agree[s]; n_best = c->nw; }
  }
  for (int s = 0; s < g_ncm; s++) if (forte[s] && g_cm[s].e2) g_car_morto[g_ncar_morto++] = g_cm[s].pos;
  qsort(g_car_morto, g_ncar_morto, sizeof *g_car_morto, car_int_cmp);
  const char* how = "its witnesses found in this save";
  if (best < 0) {
    for (int k = 0; k < nid && best < 0; k++) if (!contra_any[k] && perto[k]) best = k;
    how = "none of its markers contradicted, written lately";
  }
  if (best >= 0) {
    g_car = ids[best]; g_car_legado = leg[best];
    logf("fl26swiss: state -- club %08x: career %08x (%s%s; %d/%d witness(es)), %d career(s) in the state file (C-05)",
         u, g_car, how, g_car_legado ? ", goes on from a save of before the ids" : "", a_best, n_best, nid);
    if (g_ncar_morto)
      logf("fl26swiss: state -- %d marker(s) of a branch this save did not take (witnesses contradicted): their records are not read "
           "(PERSISTENCIA-1012 E2)", g_ncar_morto);
    return;
  }
  g_car = car_novo_id(); g_car_legado = 1;
  logf("fl26swiss: state -- club %08x: no career of the state file is this save (%d of them, none near day %d or every one "
       "contradicted): a save of before the ids, career %08x goes on from the records written before them (C-05)", u, nid, gn % 365, g_car);
}

static void state_sync(void);
static void car_tick(void)
{
#ifndef STATE_OFF
  state_sync();
  int an = abs_day(), gn = game_date();
  if (!g_car || an < 0 || gn < 0 || an == g_car_dia) return;
  if (an - g_car_dia < CAR_EVERY && g_car_nw >= CAR_WIT) return;
  if (an - g_car_dia < CAR_EVERY) {
    uint32_t w[4 * CAR_WIT];
    if (car_testemunhas(w) <= g_car_nw) return;
  }
  car_marcar(gn, an, state_user());
#endif
}

static void state_store(void)
{
#ifndef STATE_OFF
  int gn = game_date(), an = abs_day();
  if (gn < 0 || an < 0) return;
  if (!g_car) state_sync();
  static state_rec_t want[STATE_MAXREC];
  static int have[STATE_MAXREC];
  int nw = 0;
  memset(have, 0, sizeof have);
  uint32_t u = state_user();
  for (int i = 0; i < g_nfinal + g_ncupwin; i++) {
    int fin = i < g_nfinal, age = an - (fin ? g_final[i].day : g_cupwin[i - g_nfinal].day);
    if (!fin && fl27_new_cup(g_cupwin[i - g_nfinal].reg)) continue;
    unsigned n = fin ? g_final[i].n : 1;
    if (age < 0 || age > (fin?state_final_age(g_final[i].reg, gn - age):STATE_AGE) ||
        !n || n > FINAL_MAX || nw >= STATE_MAXREC) continue;
    state_rec_t* r = &want[nw++];
    memset(r, 0, sizeof *r);
    r->user = u; r->gdate = gn - age; r->kind = (uint8_t)!fin; r->n = (uint8_t)n;
    r->reg = fin ? g_final[i].reg : g_cupwin[i - g_nfinal].reg;
    if (fin) memcpy(r->club, g_final[i].club, n * sizeof(uint32_t));
    else r->club[0] = g_cupwin[i - g_nfinal].club;
    r->check = state_check(r);
  }
  for (int i = 0; i < g_nseed && u; i++) {
    int age = an - g_seed[i].day;
    unsigned n = g_seed[i].n;
    if (age < 0 || age > STATE_AGE || !n || n > FINAL_MAX || nw >= STATE_MAXREC) continue;
    state_rec_t* r = &want[nw++];
    memset(r, 0, sizeof *r);
    r->user = u; r->gdate = gn - age; r->kind = STATE_SEED; r->n = (uint8_t)n;
    r->reg = g_seed[i].reg;
    memcpy(r->club, g_seed[i].club, n * sizeof(uint32_t));
    r->check = state_check(r);
  }
  if (g_new_career && g_built_gdate >= 0 && u && nw < STATE_MAXREC) {
    state_rec_t* r = &want[nw++];
    memset(r, 0, sizeof *r);
    r->user = u; r->gdate = g_built_gdate; r->kind = STATE_BUILT; r->n = 1; r->club[0] = u;
    r->check = state_check(r);
  }
  if (!nw) return;
  const char* p = state_path();
  HANDLE h = p ? state_open(p, 1) : 0;
  if (!h) {
    if (p) logf("fl26swiss: state -- cannot write %s (error %lu); kept tables live in memory only", p, GetLastError());
    return;
  }
  state_rec_t r; DWORD got = 0;
  LARGE_INTEGER end; end.QuadPart = 8;
  uint32_t seg = 0;
  int morto = 0;
  for (int pos = 0; ReadFile(h, &r, sizeof r, &got, 0) && got == sizeof r; pos++) {
    end.QuadPart += sizeof r;

    if (car_e_marca(&r)) { seg = r.club[0]; morto = car_morto(pos) || (g_car && r.gdate > g_car_ate && pos < g_car_fim); continue; }
    if (!car_aceita(seg) || morto) continue;
    for (int k = 0; k < nw; k++) if (!have[k] && !memcmp(&r, &want[k], sizeof r)) have[k] = 1;
  }
  int put = 0, ok = SetFilePointerEx(h, end, 0, FILE_BEGIN) && SetEndOfFile(h);
  int falta = 0;
  for (int k = 0; k < nw; k++) falta += !have[k];

  if (ok && falta && g_car && (seg != g_car || morto || an != g_car_dia)) ok = car_escrever(h, gn, an, u);
  for (int k = 0; k < nw && ok; k++) {
    if (have[k]) continue;
    DWORD w = 0;
    ok = WriteFile(h, &want[k], sizeof want[k], &w, 0) && w == sizeof want[k];
    put += ok;
  }
  CloseHandle(h);
  if (ok && g_new_career && g_built_gdate >= 0 && u) g_built_stored = 1;
  if (put || !ok)
    logf("fl26swiss: state -- %d keep(s) written for club %08x on day %d%s", put, u, today(), ok ? "" : " (write failed)");
#endif
}

static void state_sync(void)
{
#ifndef STATE_OFF
  if (g_st_busy) return;
  int gn = game_date();
  if (gn < 0) return;
  int an = abs_day();
  if (an < 0 || (gn - an == g_st_off && an == g_st_day && g_st_user)) return;
  uint32_t u = state_user();
  if (gn - an == g_st_off && u == g_st_user) { g_st_day = an; return; }

  int old = g_st_off, off = gn - an, later = 0;
  int moved_now = (old != -0x7fffffff && old != off) || (g_st_day != -0x7fffffff && an - g_st_day > 1);
  if (moved_now) g_st_moved = 1;

  if (u && g_st_last && u != g_st_last && g_st_moved) {
    logf("fl26swiss: state -- club %08x's career loaded over club %08x's: %d keep(s) of the other career dropped",
         u, g_st_last, g_nfinal + g_ncupwin + g_nseed);
    g_nfinal = g_ncupwin = g_nseed = 0;
  }
  if (u) { g_st_last = u; g_st_moved = 0; }
  if (old != -0x7fffffff && old != off) {
    for (int i = 0; i < g_nfinal; ) {
      if (g_final[i].day + old > gn) { g_final[i] = g_final[--g_nfinal]; later++; continue; }
      g_final[i].day += old - off; i++;
    }
    for (int i = 0; i < g_ncupwin; ) {
      if (g_cupwin[i].day + old > gn) { g_cupwin[i] = g_cupwin[--g_ncupwin]; later++; continue; }
      g_cupwin[i].day += old - off; i++;
    }
    for (int i = 0; i < g_nseed; ) {
      if (g_seed[i].day + old > gn) { g_seed[i] = g_seed[--g_nseed]; later++; continue; }
      g_seed[i].day += old - off; i++;
    }
    if (later) logf("fl26swiss: state -- %d keep(s) of a later date left out: a save of an earlier day loaded", later);
  }

  int decidir = u && (!g_car || (old != -0x7fffffff && old != off) || moved_now);
  if (!u) g_car = 0;
  g_st_off = off; g_st_day = an; g_st_user = u; g_st_read_back = 0;
  const char* p = state_path();
  HANDLE h = p ? state_open(p, 0) : 0;
  if (!h) {
    if (decidir) { g_ncm = g_cm_pos = 0; g_car_fim = 0; g_car_ate = gn; car_decidir(gn, u); if (g_car) car_marcar(gn, an, u); }
    return;
  }
  static state_rec_t best[STATE_READMAX];
  int nb = 0, cheio = 0, semlugar = 0, outra = 0;
  state_rec_t r; DWORD got = 0;
  if (decidir) {
    g_ncm = g_cm_pos = 0;
    int pos = 0;
    for (; ReadFile(h, &r, sizeof r, &got, 0) && got == sizeof r; pos++) {
      if (!car_e_marca(&r) || r.gdate > gn) continue;
      car_marca_t* c = &g_cm[g_cm_pos]; g_cm_pos = (g_cm_pos + 1) % CAR_MARKS; if (g_ncm < CAR_MARKS) g_ncm++;
      c->id = r.club[0]; c->gdate = r.gdate; c->legado = r.reg & 1; c->nw = (r.n - 2) / 4; c->pos = pos; c->e2 = r.club[FINAL_MAX - 1] == CAR_E2;
      memcpy(c->w, r.club + 2, sizeof c->w);
    }
    g_car_fim = pos; g_car_ate = gn;
    car_decidir(gn, u);
    if (g_car_novo) {
      int fora = 0;
      for (int i = 0; i < g_nfinal; ) { if (g_final[i].day < an) { g_final[i] = g_final[--g_nfinal]; fora++; } else i++; }
      for (int i = 0; i < g_ncupwin; ) { if (g_cupwin[i].day < an) { g_cupwin[i] = g_cupwin[--g_ncupwin]; fora++; } else i++; }
      for (int i = 0; i < g_nseed; ) { if (g_seed[i].day < an) { g_seed[i] = g_seed[--g_nseed]; fora++; } else i++; }
      if (fora) logf("fl26swiss: state -- %d keep(s) in memory of before this new career dropped (C-05)", fora);
    }
    CloseHandle(h);
    h = state_open(p, 0);
    if (!h) return;
  }
  uint32_t seg = 0; int morto = 0, n_morto = 0;
  for (int pos = 0; ReadFile(h, &r, sizeof r, &got, 0) && got == sizeof r; pos++) {
    if (car_e_marca(&r)) { seg = r.club[0]; morto = car_morto(pos); continue; }
    if (!car_aceita(seg)) { outra += r.user == u && r.kind <= STATE_SEED; continue; }
    if (morto) { n_morto += r.user == u && r.kind <= STATE_SEED; continue; }
    if (r.kind == 1 && fl27_new_cup(r.reg)) continue;
    if (r.check != state_check(&r) || r.user != u || r.gdate > gn || gn - r.gdate > (r.kind==0?state_final_age(r.reg, r.gdate):STATE_AGE) ||
        r.kind > STATE_SEED || !r.n || r.n > FINAL_MAX ||
        ((r.kind == 1 || r.kind == STATE_BUILT) && r.n != 1)) continue;
    int k = 0;
    while (k < nb && (best[k].kind != r.kind || best[k].reg != r.reg)) k++;
    if (k == nb) { if (nb >= STATE_READMAX) { cheio++; continue; } nb++; }
    else if (r.gdate < best[k].gdate) continue;
    best[k] = r;
  }
  CloseHandle(h);
  if (decidir && g_car) car_marcar(gn, an, u);
  if (decidir && outra)
    logf("fl26swiss: state -- %d record(s) of club %08x of other careers not read (C-05)", outra, u);
  if (n_morto)
    logf("fl26swiss: state -- %d record(s) of club %08x of a branch this save did not take not read (PERSISTENCIA-1012 E2)", n_morto, u);
  int nf = 0, nc = 0, ns = 0, built = -1;

  for (int k = 0; k < nb; k++)
    if (best[k].kind == STATE_BUILT && gn - best[k].gdate < BUILT_SUMMER) built = best[k].gdate;
  if (built >= 0 && !g_new_career && (gn - built > (gn % 365 - FIRST_SUMMER_END + 365) % 365)) {
    logf("fl26swiss: state -- club %08x's career was built %d day(s) ago, its first summer is over", u, gn - built);
    built = -1;
  }
  if (built >= 0 && !g_new_career) {
    g_new_career = 1; g_built_gdate = built; g_built_stored = 1; g_first_day = -1;
    logf("fl26swiss: state -- club %08x's career was built %d day(s) ago: still its first summer", u, gn - built);
  }
  g_st_busy = 1;
  for (int k = 0; k < nb; k++) {
    int day = an - (gn - best[k].gdate);
    if (best[k].kind == STATE_BUILT) continue;
    if (best[k].kind == STATE_SEED) {
      final_t* f = 0;
      for (int i = 0; i < g_nseed; i++) if (g_seed[i].reg == best[k].reg) f = &g_seed[i];
      if (f && f->day >= day) continue;
      if (!f) { if (g_nseed >= SEED_N) { semlugar++; continue; } f = &g_seed[g_nseed++]; }
      memset(f, 0, sizeof *f);
      f->reg = best[k].reg; f->n = best[k].n; f->day = day;
      memcpy(f->club, best[k].club, best[k].n * sizeof(uint32_t));
      ns++;
      continue;
    }
    if (!best[k].kind) {
      final_t* f = final_of(best[k].reg);
      if (f && f->day >= day) continue;
      if (!f) { if (g_nfinal >= FINAL_N) { semlugar++; continue; } f = &g_final[g_nfinal++]; }
      f->reg = best[k].reg; f->n = best[k].n; f->day = day;
      memcpy(f->club, best[k].club, sizeof f->club);
      nf++;
      if (best[k].reg != TARIJA_RESTAURAR && !sr_estado(best[k].reg) && !pais_chave_estado(best[k].reg) &&
          an - day < 120 && !(built >= 0 && best[k].gdate >= built))
        g_st_read_back = 1;
    } else {
      cupwin_t* w = cupwin_of(best[k].reg);
      if (w && w->day >= day) continue;
      if (!w) { if (g_ncupwin >= CUPWIN_MAX) { semlugar++; continue; } w = &g_cupwin[g_ncupwin++]; }
      w->reg = best[k].reg; w->day = day; w->club = best[k].club[0];
      nc++;
    }
  }
  g_st_busy = 0;
  if (nf || nc || ns)
    logf("fl26swiss: state -- %d final table(s), %d cup winner(s) and %d squad-strength order(s) of club %08x's career read back on day %d (%s)",
         nf, nc, ns, u, today(), STATE_FILE);
  if (cheio || semlugar)
    logf("fl26swiss: state -- %d key(s) past the read-back's %d and %d with no room in memory (%d/%d/%d) left out", cheio, STATE_READMAX,
         semlugar, FINAL_N, CUPWIN_MAX, SEED_N);
#endif
}

static void apclau_keep(void)
{
  static int last = -1;
  int d = abs_day(), td = today();
  if (d == last || td < 60 || td > 180 || !g_nnocarry) return;
  last = d;
  for (int k = 0; k < g_nsplits; k++) {
    const split_t* s = &SPLITS[k];
    if (!nocarry(s->total) || !s->group[0]) continue;
    final_t* f = final_of(s->total);
    if (f && d >= f->day && d - f->day < 60) continue;
    uint16_t regs[2] = { s->regular, s->group[0] };
    final_t t;
    int played, n = count_table(regs, 2, &t, &played);
    if (n < 4 || played < n * (n - 1)) continue;
    if (!f && !(f = final_new(s->total))) continue;
    *f = t; f->reg = s->total; f->day = d;
    logf("fl26swiss: reg %u -- Apertura + Clausura table from %d matches kept as the final table: "
         "%08x %d pts, %08x %d pts ... last %08x %d pts", (unsigned)s->total, played,
         t.club[0], g_ctab_pts[0], t.club[1], g_ctab_pts[1], t.club[n - 1], g_ctab_pts[2]);
    state_store();
  }
}

#define DAYCHK_RVA 0x1314fc0
static const unsigned char SIG_DAYCHK[17] = {
  0,0,0,0,0, 0, 0, 0, 0, 0,0, 0,0, 0,0, 0,0 };
typedef char (*daychk_fn)(void*);
unsigned char* g_tramp_daychk = 0;
static int g_td_fresh = 0;

static int g_q_fill_year[NQR] = { -1, -1, -1, -1, -1, -1, -1, -1, -1 };
static void q_fill(int p)
{
  int d = today();
  if (d < 205 || d > (int)qr_day(0, 1)) return;
  if (!q_world_p(p)) { if (q_reg(p)) q_why(p); return; }
  int mask = q_world_mask();
  if (d < (int)q_fill_from(mask, p) || d >= (int)q_first_leg(p)) return;
  int year = (abs_day() + 183) / 365;
  if (g_q_fill_year[p] == year) return;
  g_q_fill_year[p] = year;
  uint16_t reg = q_reg(p);
  if (!p) {
    unsigned char* t0 = get_rec(q_tie(0));
    if (!t0 || rec_count(t0)) return;
    if (ccup_matches(2) > 0) return;
  } else if (q_matches(p) != 0) {
    if (q_matches(p) > 0) logf("fl26swiss: %s %s already has its matches this summer; not filled again", QNAME(p));
    return;
  }
  if (!q_complete(p)) { logf("fl26swiss: %s %s -- day %d: its sixteen are not known; not filled", QNAME(p), d); return; }
  canon_list(g_q[p], Q_N, "qualifying reg", reg);
  for (int k = 0; k < Q_N / 2; k++)
    ((freetab_fn)(uintptr_t)(g_base + FREETAB_RVA))(0, q_tie_of(p, k));
  u32vec va = { g_q[p], g_q[p] + Q_N, g_q[p] + Q_N };
  ((setclr_fn)(uintptr_t)g_tramp_setcl)(reg, &va, 1);
  for (int k = 0; k < Q_N / 2; k++) {
    u32vec v = { g_q[p] + 2 * k, g_q[p] + 2 * k + 2, g_q[p] + 2 * k + 2 };
    ((setclr_fn)(uintptr_t)g_tramp_setcl)(q_tie_of(p, k), &v, 1);
  }
  run_flush();
  start_stage(0, reg);
  uint16_t id = reg;
  struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv = { &id, &id + 1, &id + 1 };
  ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
  run_flush();
  int m = ccup_matches(reg), mt = 0;
  for (int k = 0; k < Q_N / 2; k++) { int x = ccup_matches(q_tie_of(p, k)); if (x > 0) mt += x; }
  if (m <= 0 && mt <= 0) {
    uint16_t ties[Q_N / 2];
    for (int k = 0; k < Q_N / 2; k++) ties[k] = q_tie_of(p, k);
    struct { uint16_t* b; uint16_t* e; uint16_t* c; } tv = { ties, ties + Q_N / 2, ties + Q_N / 2 };
    ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &tv);
    run_flush();
    m = ccup_matches(reg); mt = 0;
    for (int k = 0; k < Q_N / 2; k++) { int x = ccup_matches(q_tie_of(p, k)); if (x > 0) mt += x; }
  }
  logf("fl26swiss: %s %s -- day %d: reg %u filled, started and registered; %d match record(s) under it, %d under its ties",
       QNAME(p), d, (unsigned)reg, m, mt);
}

#define CAL_STRIDE g_live_stride
#define CAL_IDCAP  g_live_id_cap
#define CAL_COUNT  g_live_count
#define CAL_BASE   (TODAY_OFF - 365 * CAL_STRIDE)
#define MREC_RVA   0x14bb280
typedef unsigned char* (*mrec_fn)(void* blk, uint64_t id);
static uint16_t g_cal_first[65536];
#ifdef FL26_RCAL_TEST
int rcal_test_recday(uint16_t id);
#endif
static int rec_day(unsigned char* blk, uint16_t id)
{
#ifdef FL26_RCAL_TEST
  return rcal_test_recday(id);
#endif
  unsigned char* m = ((mrec_fn)(uintptr_t)(g_base + MREC_RVA))(blk, id);
  if (!m || *(uint16_t*)m != id) return -1;
  int mo = m[8 + 2], dd = m[8 + 3];
  if (mo < 1 || mo > 12 || dd < 1 || dd > 31) return -1;
  return MONTH0[mo - 1] + dd - 1;
}
static void cal_dedupe(void)
{

  if (g_live_id_width != 2) return;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk) return;
  static uint8_t seen[65536 / 8];
  int same = 0, cross = 0, fixed = 0, total = 0, ex = 0;
  char exs[200]; size_t el = 0; exs[0] = 0;
  memset(g_cal_first, 0xff, sizeof g_cal_first);
  for (int d = 0; d < 365; d++) {
    unsigned char* day = blk + CAL_BASE + (size_t)d * CAL_STRIDE;
    uint16_t* ids = (uint16_t*)day;
    int n = 0, w = 0, removed = 0;
    while (n < CAL_IDCAP && ids[n] != 0xffff) n++;
    for (int i = 0; i < n; i++) {
      uint16_t v = ids[i];
      if (seen[v >> 3] & (1 << (v & 7))) {
        removed++;
        if (ex < 6 && el < sizeof exs - 24) { el += snprintf(exs + el, sizeof exs - el, " %u@%d", v, d); ex++; }
        continue;
      }
      seen[v >> 3] |= (uint8_t)(1 << (v & 7));
      ids[w++] = v;
    }
    for (int i = 0; i < w; i++) seen[ids[i] >> 3] = 0;
    if (removed) {
      for (int i = w; i < n; i++) ids[i] = 0xffff;
      uint16_t* cnt = (uint16_t*)(day + CAL_COUNT);
      *cnt = (uint16_t)(*cnt >= removed ? *cnt - removed : w);
      same += removed;
    }
    total += w;

    for (int i = 0; i < w; i++) {
      uint16_t v = ids[i];
      if (g_cal_first[v] == 0xffff) { g_cal_first[v] = (uint16_t)d; continue; }
      cross++;
      int e = g_cal_first[v], rd = rec_day(blk, v), drop = rd == d ? e : rd == e ? d : -1;
      if (ex < 6 && el < sizeof exs - 32) { el += snprintf(exs + el, sizeof exs - el, " %u@%d+%d(rec %d)", v, e, d, rd); ex++; }
      if (drop < 0) continue;
      unsigned char* dr = blk + CAL_BASE + (size_t)drop * CAL_STRIDE;
      uint16_t* dl = (uint16_t*)dr;
      int m = 0; while (m < CAL_IDCAP && dl[m] != 0xffff) m++;
      for (int k = 0; k < m; k++)
        if (dl[k] == v) {
          memmove(dl + k, dl + k + 1, (size_t)(m - k - 1) * 2); dl[m - 1] = 0xffff;
          uint16_t* cnt = (uint16_t*)(dr + CAL_COUNT); if (*cnt) (*cnt)--;
          fixed++;
          if (drop == d) { w--; i--; }
          break;
        }
      g_cal_first[v] = (uint16_t)(rd == d ? d : e);
    }
  }
  static int sk = -1000;
  int k_ = log_season();
  if (same || cross) logf("fl26swiss: day lists -- %d id(s) twice on one day removed, %d on two days (%d taken off the day their record does not name):%s",
                          same, cross, fixed, exs);
  else if (k_ != sk) logf("fl26swiss: day lists -- %d match id(s), each listed once", total);
  sk = k_;
}

#define SCHED_ENT_OFF (TODAY_OFF + 0x14)
static void sched_days(void)
{
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk) return;
  uint32_t user = *(uint32_t*)(blk + USER_CLUB_OFF);
  if (user == 0 || user == 0xffffffffu || *(uint32_t*)(blk + SCHED_OWNER_OFF) != user) return;
  unsigned char* s = blk + SCHED_ENT_OFF;
  static unsigned char out[365][16];
  static int16_t to[365], from[365];
  static int last_lost = 0;
  unsigned char none[16];
  int n = 0, have_none = 0;
  for (int d = 0; d < 365; d++) {
    unsigned char* e = s + (size_t)d * 16;
    if (*(uint16_t*)e == 0xffff) { if (!have_none) { memcpy(none, e, 16); have_none = 1; } continue; }
    if (*(uint32_t*)(e + 12) != user) continue;
    int c = g_cal_first[*(uint16_t*)e];
    if (c == 0xffff || c == d || c >= 365) continue;
    memcpy(out[n], e, 16); from[n] = (int16_t)d; to[n++] = (int16_t)c;
  }
  if (!n || !have_none) return;
  for (int d = 0; d < 365; d++) {
    unsigned char* e = s + (size_t)d * 16;
    for (int i = 0; i < n; i++)
      if (*(uint16_t*)e == *(uint16_t*)out[i] && *(uint32_t*)(e + 12) == user) { memcpy(e, none, 16); break; }
  }
  int moved = 0, lost = 0, ex = 0;
  char exs[160]; size_t el = 0; exs[0] = 0;
  for (int i = 0; i < n; i++) {
    unsigned char* t = s + (size_t)to[i] * 16;
    if (*(uint16_t*)t != 0xffff) { to[i] = -1; continue; }
    memcpy(t, out[i], 16);
    moved++;
    if (ex < 5 && el < sizeof exs - 24) { el += snprintf(exs + el, sizeof exs - el, " %u->%d", *(uint16_t*)out[i], to[i]); ex++; }
  }
  for (int i = 0; i < n; i++) {
    if (to[i] >= 0) continue;
    unsigned char* f = s + (size_t)from[i] * 16;
    if (*(uint16_t*)f == 0xffff) memcpy(f, out[i], 16);
    lost++;
  }
  if (moved || lost != last_lost)
    logf("fl26swiss: the user's day schedule -- %d match(es) moved to their calendar day, %d left where they were (that day holds another of the user's):%s",
         moved, lost, exs);
  last_lost = lost;
}

static void calendar_scup_fill_days(void)
{
  int d = today();
  if (!g_ncal_scup || d < 0 || d >= 38) return;

  for (int i = 0; i < g_ncal_scup; i++) {
    const cal_scup_t* cs = &g_cal_scup[i];
    if (cs->reg==UR_SUPER && ur_copas_ativas()) continue;
    if (cs->reg==APF_SUPER && apf_honor_ativa()) continue;
    if ((cs->reg==ARG_SUPER && arg_copas_ativas()) || (cs->reg==CE_SUPER && ce_ativa())) continue;
    unsigned char* rec = get_rec(cs->reg);
    if (!rec || ccup_matches(cs->reg) > 0) continue;

    uint32_t champion = calendar_scup_right(cs->league, 13);
    uint32_t runner   = calendar_scup_right(cs->league, 14);
    uint32_t cupwin   = calendar_scup_right(cs->cup, 0);
    if (!champion || !cupwin) continue;

    uint32_t opponent =
      ((champion >> 14) == (cupwin >> 14)) ? runner : cupwin;
    if (!opponent || (opponent >> 14) == (champion >> 14)) continue;

    uint32_t clubs[2] = { champion, opponent };
    u32vec v = { clubs, clubs + 2, clubs + 2 };

    ((setclr_fn)(uintptr_t)g_tramp_setcl)(cs->reg, &v, 1);
    run_flush();

    if (rec_count(rec) != 2) {
      logf("fl26swiss: calendar Super Cup %u -- day %d: set_clubs left %u club(s)",
           (unsigned)cs->reg, d, (unsigned)rec_count(rec));
      continue;
    }

    start_stage(0, cs->reg);

    uint16_t id = cs->reg;
    struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv =
      { &id, &id + 1, &id + 1 };

    ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
    run_flush();

    logf("fl26swiss: calendar Super Cup %u -- day %d: league %u champion %u v %s %u; registered, %d match record(s)",
         (unsigned)cs->reg, d, (unsigned)cs->league, champion >> 14,
         (champion >> 14) == (cupwin >> 14) ? "league runner-up" : "cup winner",
         opponent >> 14, ccup_matches(cs->reg));
  }
}

static int ccup_played_since(uint16_t reg, int from)
{
  const unsigned char* bs = (const unsigned char*)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(g_base + MATCH_CAP_SITE);
  if (bs[0] != 0 /* offline */ || bs[1] != 0 /* offline */ || bs[2] != 0 /* offline */ || cs[0] != 0 /* offline */ || cs[1] != 0 /* offline */) return 0;
  uint32_t base = *(const uint32_t*)(bs + 3), cap = *(const uint32_t*)(cs + 2);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk || !cap || cap > 200000) return 0;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = blk + base + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m != 0xffff && *(const uint16_t*)(m + 4) == reg && (m[7] & 0x40) && ko_mdate(m) >= from)
      return 1;
  }
  return 0;
}

static void aug_scup_fill_days(void)
{
  int d = today();
  if (!g_naug_scup || d < 182 || d >= 220) return;

  for (int i = 0; i < g_naug_scup; i++) {
    const cal_scup_t* cs = &g_aug_scup[i];
    unsigned char* rec = get_rec(cs->reg);
    if (!rec) continue;

    int ad = abs_day();
    final_t* f = final_of(cs->league);
    int fk = f && f->n >= 2 && ad >= f->day && ad - f->day < 60;
    cupwin_t* w = cs->cup ? cupwin_of(cs->cup) : 0;
    int wk = w && ad >= w->day && ad - w->day < 60;
    uint32_t champion = fk ? f->club[0] : calendar_scup_right(cs->league, 13);
    uint32_t runner   = fk ? f->club[1] : calendar_scup_right(cs->league, 14);
    uint32_t cupwin   = !cs->cup ? 0 : wk ? w->club : calendar_scup_right(cs->cup, 0);
    if (!champion || (cs->cup && !cupwin)) {
      static int said_season[MAX_CAL_SCUPS];
      if (said_season[i] != log_season() + 1) {
        said_season[i] = log_season() + 1;
        logf("fl26swiss: August-May Super Cup %u -- day %d: no %s yet (league %u%s, cup %u%s)", (unsigned)cs->reg, d,
               champion ? "cup winner" : "league champion", (unsigned)cs->league, fk ? " kept" : "",
               (unsigned)cs->cup, wk ? " kept" : "");
      }
      continue;
    }

    int by_runner = !cs->cup || (champion >> 14) == (cupwin >> 14);
    uint32_t opponent = by_runner ? runner : cupwin;
    if (!opponent || (opponent >> 14) == (champion >> 14)) continue;

    uint32_t clubs[2] = { champion, opponent };
    if (rec_count(rec) == 2 && has_club(rec_clubs(rec), 2, champion) && has_club(rec_clubs(rec), 2, opponent)
        && ccup_unplayed(cs->reg) > 0)
      continue;

    int gd = game_date();
    if (gd >= 0 && ccup_played_since(cs->reg, gd - (d - 182))) {
      static int said_done[MAX_CAL_SCUPS];
      if (said_done[i] != log_season() + 1) {
        said_done[i] = log_season() + 1;
        logf("fl26swiss: August-May Super Cup %u -- day %d: played this summer, done for the season", (unsigned)cs->reg, d);
      }
      continue;
    }

    ((freetab_fn)(uintptr_t)(g_base + FREETAB_RVA))(0, cs->reg);
    u32vec v = { clubs, clubs + 2, clubs + 2 };
    ((setclr_fn)(uintptr_t)g_tramp_setcl)(cs->reg, &v, 1);
    run_flush();

    if (rec_count(rec) != 2) {
      logf("fl26swiss: August-May Super Cup %u -- day %d: set_clubs left %u club(s)",
           (unsigned)cs->reg, d, (unsigned)rec_count(rec));
      continue;
    }
    *(uint32_t*)(rec + 0x304) |= 1u << 8;

    start_stage(0, cs->reg);

    uint16_t id = cs->reg;
    struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv = { &id, &id + 1, &id + 1 };
    ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
    run_flush();

    logf("fl26swiss: August-May Super Cup %u -- day %d: league %u champion %u v %s %u; registered, %d match record(s), %d unplayed",
         (unsigned)cs->reg, d, (unsigned)cs->league, champion >> 14,
         by_runner ? "league runner-up" : "cup winner", opponent >> 14,
         ccup_matches(cs->reg), ccup_unplayed(cs->reg));
  }
}

static void join_on_day0(void)
{
  if (today() != 0 || !g_new_career || g_built_gdate < 0 || g_built_gdate != game_date()) return;
  int before = ccup_matches(0xffff);
  uint16_t none = 0;
  struct { uint16_t* b; uint16_t* e; uint16_t* c; } rv = { &none, &none, &none + 1 };
  ((regall_fn)(uintptr_t)(g_base + REGALL_RVA))(0, &rv);
  run_flush();
  logf("fl26swiss: the leagues of ours registered on day 0, not on day 1 (B258c): %d match record(s) before, %d after",
       before, ccup_matches(0xffff));
}

char daychk_handler(void* ctx)
{
  table_pool_old_slots("day");
  char r = ((daychk_fn)(uintptr_t)g_tramp_daychk)(ctx);
  if (g_td_fresh) { g_td_fresh = 0; ccup_fill_ahead(0, "the July teardown", 0); }
  static int last = -1, seen, tl = 0;
  int d = abs_day();
  if (tl != g_timeline) { tl = g_timeline; seen = 0; last = -1; }
  g_day_ticked = 1;

  if (last < 0) {
    g_sched_now_tl = g_timeline; g_sched_now_day = d;
    join_on_day0();
    sched_rebuild("the first day after a load or a new career (B258)");
  }
  if (d != last) {
    if (seen++ < 3) logf("fl26swiss: day loop on day %d", today());
    else if (last >= 0 && d > last + 1) logf("fl26swiss: day loop skipped day(s) %d..%d", last + 1, d - 1);
    last = d;
  }
  apclau_keep();
  lpre_fill_days();
  ccup_fill_days();
  calendar_scup_fill_days();
  aug_scup_fill_days();
  for (int p = NQR - 1; p >= 0; p--) q_fill(p);
  cal_dedupe();
  sched_days();
  car_tick();
  if (g_new_career && !g_built_stored && g_built_gdate >= 0) {
    any_final_kept();
    if (g_st_read_back) g_built_stored = 1; else state_store();
  }
  return r;
}

#define TEARDOWN_RVA 0x1314350
static const unsigned char SIG_TEARDOWN[14] = {
  0,0,0,0,0, 0, 0, 0, 0,0, 0,0, 0,0 };
typedef struct { uint16_t* b; uint16_t* e; uint16_t* c; } vec16_t;
unsigned char* g_tramp_teardown = 0;
static uint16_t g_td_list[512];
static vec16_t  g_td_vec;

static void aug_scup_keep(void)
{
  int d = today(), ad = abs_day();
  if (!g_naug_scup || d < 140 || d > 230) return;
  for (int i = 0; i < g_naug_scup; i++) {
    const cal_scup_t* cs = &g_aug_scup[i];
    int r = keep_final(cs->league, d, ad);
    if (r > 0) logf("fl26swiss: reg %u -- final table kept for Super Cup %u (day %d)", (unsigned)cs->league,
                    (unsigned)cs->reg, d);
    if (!cs->cup) continue;
    cupwin_t* w = cupwin_of(cs->cup);
    if (w && ad >= w->day && ad - w->day < 60) continue;
    uint32_t c = winner_now(cs->cup);
    if (!c) continue;
    if (!w) { if (g_ncupwin >= CUPWIN_MAX) continue; w = &g_cupwin[g_ncupwin++]; w->reg = cs->cup; }
    w->day = ad; w->club = c;
    logf("fl26swiss: cup reg %u won by %08x (day %d), kept for Super Cup %u", (unsigned)cs->cup, c, d,
         (unsigned)cs->reg);
  }
}

static void i1_ft_reter(const uint16_t* ids, int n);
vec16_t* teardown_pre(uint64_t ctx, vec16_t* in)
{
  (void)ctx;
  if (!in || !in->b || in->e < in->b) return in;
  int n = (int)(in->e - in->b), euro = 0, has186 = 0, has187 = 0, has1210 = 0, has1027 = 0, has1029 = 0;
  if (n + 24 > 512) return in;
  access_capture();
  ccup_keep_tables(in->b, n);
  i1_ft_reter(in->b, n);
  table_pool_reap("July teardown");
  ccup_keep_winners(0);
  ccup_keep_winners(1);
  if (g_nkeep_playoffs || g_nkeep_leagues) {
    int day = today(), stamp = abs_day();
    for (unsigned i = 0; i < g_nkeep_leagues; i++)
      for (int j = 0; j < n; j++)
        if (in->b[j] == g_keep_leagues[i]) {
          if (season_played(g_keep_leagues[i])) keep_final(g_keep_leagues[i], day, stamp);
          break;
        }
    for (unsigned i = 0; i < g_nkeep_playoffs; i++) {
      uint16_t reg = g_keep_playoffs[i];
      uint32_t winner = closing_playoff_winner(reg, 60);
      if (!winner) continue;
      cupwin_t* record = cupwin_of(reg);
      if (!record && g_ncupwin < CUPWIN_MAX) {
        record = &g_cupwin[g_ncupwin++];
        record->reg = reg;
        record->day = stamp;
        record->club = winner;
      }
      if (record && !retained_recent(stamp, record->day, 60)) {
        record->club = winner;
        record->day = stamp;
      }
    }
  }
  aug_scup_keep();
  state_store();
  int bra = 0, libq = 0;
  for (int j = 0; j < n; j++) {
    uint16_t id = in->b[j];
    if (id == 2) euro = 1;
    if (id == CONM_LIBQ_REG) libq = 1;
    if (id == UECL_REG) has186 = 1;
    if (id == UECL_KO) has187 = 1;
    if (id == UECL_ROW) has1210 = 1;
    if (id == 1027) has1027 = 1;
    if (id == 1029) has1029 = 1;
    if (id == 29) bra = 1;
  }
  int ncal = 0;
  for (int c = 0; c < g_nccup; c++) if (g_ccup[c].cal && ccup_world(&g_ccup[c])) ncal++;

  uint16_t dcl[MAX_DATELIKE]; int ndcl = 0;
  for (int i = 0; i < g_ndlike; i++) {
    uint16_t id = g_dlike[i][0]; int like = 0, there = 0;
    uint16_t close_like = g_dlike[i][1];
    if (date_shift_for(id) || date_days_for(id))
      close_like = g_dlike[i][1] == CALENDAR_SUPER_TEARDOWN_LIKE
                 ? CALENDAR_SUPER_TEARDOWN_LIKE : CALENDAR_CUP_TEARDOWN_LIKE;
    if (id < 176 || !get_rec(id)) continue;
    for (int j = 0; j < n; j++) { if (in->b[j] == close_like) like = 1; if (in->b[j] == id) there = 1; }
    if (like && !there && n + ndcl < 512) dcl[ndcl++] = id;
  }

  int nal = 0;
  for (int i = 0; i < g_nlpre; i++) if (g_lpre[i].alias && !lpre_cal(&g_lpre[i])) nal++;
  if (!euro) {
    int cal = bra && ncal, qal = nal && (libq || cal);
    if (!cal && !ndcl && !qal) return in;
    memcpy(g_td_list, in->b, (size_t)n * sizeof(uint16_t));
    int k = n, added = 0;
    for (int c = 0; cal && c < g_nccup; c++) {
      const ccup_t* cc = &g_ccup[c];
      if (!cc->cal || !ccup_world(cc)) continue;
      for (int g = -2; g < cc->groups; g++) {
        uint16_t id = g == -2 ? cc->ko : g == -1 ? cc->reg : ccup_rep(cc, g);
        int there = 0;
        for (int j = 0; j < k; j++) if (g_td_list[j] == id) there = 1;
        if (!there && get_rec(id) && k < 512) { g_td_list[k++] = id; added++; }
      }
    }
    for (int i = 0; cal && i < g_nlpre; i++) {
      if (!lpre_cal(&g_lpre[i])) continue;
      for (int g = -1; g < lpre_rows(&g_lpre[i]); g++) {
        uint16_t id = g < 0 ? g_lpre[i].reg : lpre_tie(&g_lpre[i], g);
        int there = 0;
        for (int j = 0; j < k; j++) if (g_td_list[j] == id) there = 1;
        if (!there && get_rec(id) && k < 512) { g_td_list[k++] = id; added++; }
      }
    }
    if (cal) logf("fl26swiss: calendar-year teardown on day %d -- %d regulation(s) of %d South American cup(s) added",
                  today(), added, ncal);
    int qadded = 0;
    for (int i = 0; qal && i < g_nlpre; i++) {
      if (!g_lpre[i].alias || lpre_cal(&g_lpre[i])) continue;
      for (int g = -1; g < lpre_rows(&g_lpre[i]); g++) {
        uint16_t id = g < 0 ? g_lpre[i].reg : lpre_tie(&g_lpre[i], g);
        int there = 0;
        for (int j = 0; j < k; j++) if (g_td_list[j] == id) there = 1;
        if (!there && get_rec(id) && k < 512) { g_td_list[k++] = id; qadded++; }
      }
    }
    if (qal) logf("fl26swiss: teardown on day %d -- Libertadores qualifying phases 1/2: %d regulation(s) added (phase 3 %s on the list)",
                  today(), qadded, libq ? "is" : "is NOT");
    for (int i = 0; i < ndcl && k < 512; i++) g_td_list[k++] = dcl[i];
    if (ndcl) logf("fl26swiss: teardown on day %d -- %d cup(s) of ours closed with the cup they are dated as", today(), ndcl);
    g_td_vec.b = g_td_list; g_td_vec.e = g_td_list + k; g_td_vec.c = g_td_list + 512;
    return &g_td_vec;
  }
  g_td_fresh = 1;
  logf("fl26swiss: July teardown on day %d (%d ids)", today(), n);
  int uecl = get_rec(UECL_REG) && !(has186 && has187 && has1210);
  int cwc = cwc_world(), nccw = 0;
  for (int c = 0; c < g_nccup; c++) if (ccup_world(&g_ccup[c])) nccw++;

  int pos = get_rec(CUPS[1].po) || get_rec(CUPS[2].po);
  for (int i = 3; i < 9; i++) if (g_qreg[i] && get_rec(g_qreg[i])) pos = 1;
  if (!uecl && !cwc && !nccw && !pos && !ndcl) return in;

  memcpy(g_td_list, in->b, (size_t)n * sizeof(uint16_t));
  int k = n;
  if (uecl) {
    if (!has186) g_td_list[k++] = UECL_REG;
    if (!has187 && get_rec(UECL_KO)) g_td_list[k++] = UECL_KO;
    if (!has1210 && get_rec(UECL_ROW)) g_td_list[k++] = UECL_ROW;
  }

  if (cwc) {
    int ncwc = 0;
    for (int g = -2; g < CWC_GROUPS; g++) {
      uint16_t id = g == -2 ? CWC_KO : g == -1 ? CWC_REG : cwc_rep(g);
      int there = 0;
      for (int j = 0; j < k; j++) if (g_td_list[j] == id) there = 1;
      if (!there && get_rec(id) && k < 512) { g_td_list[k++] = id; ncwc++; }
    }
    logf("fl26swiss: July teardown -- %d Club World Cup regulation(s) added", ncwc);
  }

  for (int c = 0; c < g_nccup; c++) {
    const ccup_t* cc = &g_ccup[c];
    if (!ccup_world(cc)) continue;
    if (cc->cal) {
      logf("fl26swiss: July teardown -- cup %u is on the South American calendar; kept open", (unsigned)cc->reg);
      continue;
    }
    int nc = 0;
    for (int g = -2; g < cc->groups; g++) {
      uint16_t id = g == -2 ? cc->ko : g == -1 ? cc->reg : ccup_rep(cc, g);
      int there = 0;
      for (int j = 0; j < k; j++) if (g_td_list[j] == id) there = 1;
      if (!there && get_rec(id) && k < 512) { g_td_list[k++] = id; nc++; }
    }
    logf("fl26swiss: July teardown -- cup %u: %d regulation(s) added", (unsigned)cc->reg, nc);
  }

  int npo = 0;
  for (int c = 1; c < 3; c++)
    for (int g = -1; g < 8; g++) {
      uint16_t id = g < 0 ? CUPS[c].po : tie_id(&CUPS[c], g);
      int there = 0;
      for (int j = 0; j < n; j++) if (in->b[j] == id) there = 1;
      if (!there && get_rec(id) && k < 512) { g_td_list[k++] = id; npo++; }
    }
  for (int i = 3; i < 9; i++)
    for (int g = -1; g < 8 && g_qreg[i]; g++) {
      uint16_t id = (uint16_t)(g_qreg[i] + (g < 0 ? 0 : 1024 * (g + 1)));
      int there = 0;
      for (int j = 0; j < n; j++) if (in->b[j] == id) there = 1;
      if (!there && get_rec(id) && k < 512) { g_td_list[k++] = id; npo++; }
    }
  if (npo) logf("fl26swiss: July teardown -- %d play-off and qualifying regulation(s) added", npo);

  int npre = 0, nkept = 0;
  for (int i = 0; i < g_nlpre; i++) {
    if (lpre_cal(&g_lpre[i])) continue;
    if (g_lpre[i].alias && !libq) { nkept++; continue; }
    for (int g = -1; g < lpre_rows(&g_lpre[i]); g++) {
      uint16_t id = g < 0 ? g_lpre[i].reg : lpre_tie(&g_lpre[i], g);
      int there = 0;
      for (int j = 0; j < k; j++) if (g_td_list[j] == id) there = 1;
      if (!there && get_rec(id) && k < 512) { g_td_list[k++] = id; npre++; }
    }
  }
  if (npre) logf("fl26swiss: July teardown -- %d league cup pre-round regulation(s) added", npre);
  if (nkept) logf("fl26swiss: July teardown -- %d Libertadores qualifying phase(s) kept open until January, with phase 3", nkept);
  int nd = 0;
  for (int i = 0; i < ndcl && k < 512; i++) { g_td_list[k++] = dcl[i]; nd++; }
  if (nd) logf("fl26swiss: July teardown -- %d national/super cup(s) of ours added", nd);
  g_td_vec.b = g_td_list; g_td_vec.e = g_td_list + k; g_td_vec.c = g_td_list + 512;
  logf("fl26swiss: July teardown -- %d ids, Conference League %u/%u/%u added (the list %s 1027, %s 1029)",
       n, UECL_REG, UECL_KO, UECL_ROW, has1027 ? "has" : "does NOT have", has1029 ? "has" : "does NOT have");
  return &g_td_vec;
}
__attribute__((naked)) void teardown_handler(void)
{
  __asm__ volatile(
    "push %rbx\n"
    "push %rbp\n"
    "push %rsi\n"
    "push %rdi\n"
    "sub  $0x28, %rsp\n"
    "mov  %rcx, %rbx\n"
    "call teardown_pre\n"
    "mov  %rbx, %rcx\n"
    "mov  %rax, %rdx\n"
    "call *g_tramp_teardown(%rip)\n"
    "add  $0x28, %rsp\n"
    "pop  %rdi\n"
    "pop  %rsi\n"
    "pop  %rbp\n"
    "pop  %rbx\n"
    "ret\n");
}

static unsigned char* e9_dest(const unsigned char* target, int n)
{
  if (n < 14 || target[0] != 0xE9) return 0;
  for (int i = 5; i < n; i++) if (target[i] != 0x90) return 0;
  return (unsigned char*)target + 5 + *(const int32_t*)(target + 1);
}

static int e9_retarget(unsigned char* target, void* handler, unsigned char** tramp_out)
{
  if (target[0] != 0xE9) return 2;
  unsigned char* stub = target + 5 + *(const int32_t*)(target + 1);
  unsigned char* t = near_alloc(g_base);
  if (!t) return 3;
  int64_t rel = (int64_t)(uintptr_t)t - (int64_t)(uintptr_t)(target + 5);
  if (rel != (int32_t)rel) return 3;
  t[0] = 0xFF; t[1] = 0x25; *(uint32_t*)(t + 2) = 0; *(uint64_t*)(t + 6) = (uint64_t)(uintptr_t)handler;
  t[16] = 0xFF; t[17] = 0x25; *(uint32_t*)(t + 18) = 0; *(uint64_t*)(t + 22) = (uint64_t)(uintptr_t)stub;
  DWORD old;
  if (!VirtualProtect(target, 5, PAGE_EXECUTE_READWRITE, &old)) return 4;
  *(int32_t*)(target + 1) = (int32_t)rel;
  VirtualProtect(target, 5, old, &old);
  FlushInstructionCache(GetCurrentProcess(), target, 5);
  *tramp_out = t + 16;
  g_chained = 1;
  return 0;
}
static int hook_or_chain(unsigned char* target, const unsigned char* sig, int n, void* handler, unsigned char** tramp_out)
{
  static const unsigned char JMP[6] = { 0, 0, 0, 0, 0, 0 };
  if (!memcmp(target, sig, n)) return hook(target, sig, n, handler, tramp_out);
  if (target[0] == 0xE9 && !e9_dest(target, n)) return e9_retarget(target, handler, tramp_out);
  unsigned char* stub = e9_dest(target, n);
  if (stub) {
    unsigned char* t = (unsigned char*)VirtualAlloc(0, 0x100, MEM_COMMIT|MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (!t) return 3;
    t[0] = 0xFF; t[1] = 0x25; *(uint32_t*)(t + 2) = 0; *(uint64_t*)(t + 6) = (uint64_t)(uintptr_t)stub;
    DWORD old;
    if (!VirtualProtect(target, n, PAGE_EXECUTE_READWRITE, &old)) return 4;
    target[0] = 0xFF; target[1] = 0x25; *(uint32_t*)(target + 2) = 0; *(uint64_t*)(target + 6) = (uint64_t)(uintptr_t)handler;
    for (int i = 14; i < n; i++) target[i] = 0x90;
    VirtualProtect(target, n, old, &old);
    FlushInstructionCache(GetCurrentProcess(), target, n);
    *tramp_out = t;
    g_chained = 1;
    return 0;
  }
  if (memcmp(target, JMP, 6)) return 2;
  unsigned char* t = (unsigned char*)VirtualAlloc(0, 0x100, MEM_COMMIT|MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!t) return 3;
  memcpy(t, target, 14);
  DWORD old;
  if (!VirtualProtect(target, 14, PAGE_EXECUTE_READWRITE, &old)) return 4;
  *(uint64_t*)(target + 6) = (uint64_t)(uintptr_t)handler;
  VirtualProtect(target, 14, old, &old);
  FlushInstructionCache(GetCurrentProcess(), target, 14);
  *tramp_out = t;
  g_chained = 1;
  return 0;
}

typedef uint64_t (*u10_factory_fn)(uint64_t,uint64_t,uint64_t);
typedef uint64_t (*u10_init_fn)(uint64_t,uint64_t,uint64_t,uint64_t);
static unsigned char* u10_group_tramp;
static uintptr_t u10_vtable[1+0x250/8];
static int32_t u10_selection_offset;
static owner_fn u10_owner;
static table_fn u10_table;
static u10_factory_fn u10_league;
static u10_init_fn u10_native_init;
static unsigned u10_logs;

static uint16_t u10_reg(unsigned comp,unsigned selected) {
 unsigned phase=comp==2?3:comp==3?5:comp==174?186:0;
 if(g_native_uefa && (phase==3 || phase==5))return 0;
 unsigned row=phase==3?1027:phase==5?1029:phase==186?1210:0;
 if(!phase || (selected!=0xffff && selected!=phase && selected!=row))return 0;
 return (uint16_t)row;
}
static unsigned u10_count(uint64_t self) {
 uintptr_t b=*(uintptr_t*)(self+0x90),e=*(uintptr_t*)(self+0x98),c=*(uintptr_t*)(self+0xa0);
 return b && e>=b && c>=e && e-b<=48*4 && (e-b)%4==0?(unsigned)((e-b)/4):0;
}
static uint64_t u10_initialize(uint64_t a,uint64_t b,uint64_t c,uint64_t d) {
 uint64_t ok=u10_native_init(a,b,c,d);
 unsigned reg=*(uint16_t*)(a+0xa8),count=u10_count(a);
 logf("UEFA10 initialized reg=%u result=%u rows=%u expected=36",reg,(unsigned)(ok&255),count);
 return ok;
}
static uint64_t u10_factory(uint64_t a,uint64_t b,uint64_t c) {
 unsigned char* owner=u10_owner();
 unsigned char* block=owner?*(unsigned char**)(owner+0x48):0;
 unsigned comp=0,selected=0;uint16_t row=0;
 if(block) {
   comp=*(uint32_t*)(block+u10_selection_offset);
   selected=*(uint16_t*)(block+u10_selection_offset+4);
   row=u10_reg(comp,selected);
 }
 unsigned char* table=row?lp_table(row):0;
 unsigned count=table?*(uint32_t*)(table+0x3c0):0;
 if(!row || count!=36) {
   if(u10_logs++<80)logf("UEFA10 original comp=%u selected=%u row=%u count=%u",comp,selected,row,count);
   return ((u10_factory_fn)(uintptr_t)u10_group_tramp)(a,b,c);
 }
 uint64_t self=u10_league(a,b,c);
 if(self) {

   *(uint16_t*)(self+0xa8)=row;
   *(uintptr_t*)self=(uintptr_t)(u10_vtable+1);
 }
 logf("UEFA10 routed comp=%u selected=%u row=%u count=%u object=%llx",comp,selected,row,count,(unsigned long long)self);
 return self;
}
static int u10_decode_offset(unsigned char* compare,unsigned char* load,int32_t* out) {

 static const unsigned char cmp[]={0,0,0};
 static const unsigned char mov[]={0,0,0,0};
 int32_t x,y;

 if(g_native_uefa && compare[0]==0xe9 && !memcmp(load,mov,4)) {
   memcpy(&y,load+4,4);
   if(y<0x1000 || y>0x10000000)return 0;
   *out=y;return 1;
 }
 if(memcmp(compare,cmp,3) || compare[7]!=8 || memcmp(load,mov,4))return 0;
 memcpy(&x,compare+3,4);memcpy(&y,load+4,4);
 if(x!=y || x<0x1000 || x>0x10000000)return 0;
 *out=x;return 1;
}
static void u10_install(void) {
 static const unsigned char sig[]={0,0,0,0,0,0,0,0,0,0,0,0,0,0,0};
 uintptr_t* vt=(uintptr_t*)(uintptr_t)(g_base+0x2684408);
 if(!u10_decode_offset((unsigned char*)(uintptr_t)(g_base+0xaf4ea9),(unsigned char*)(uintptr_t)(g_base+0xaed39c),&u10_selection_offset)
    || vt[0xd8/8]!=g_base+0xaeda10) {
   logf("UEFA10 disabled: selection signatures or league initializer differ");return;
 }
 memcpy(u10_vtable,vt-1,sizeof u10_vtable);
 u10_vtable[1+0xd8/8]=(uintptr_t)u10_initialize;
 u10_owner=(owner_fn)(uintptr_t)(g_base+OWNER_RVA);
 u10_table=(table_fn)(uintptr_t)(g_base+TABLE_RVA);
 u10_league=(u10_factory_fn)(uintptr_t)(g_base+0xaed610);
 u10_native_init=(u10_init_fn)(uintptr_t)(g_base+0xaeda10);
 int status=hook_or_chain((unsigned char*)(uintptr_t)(g_base+0xaf4e20),sig,sizeof sig,(void*)u10_factory,&u10_group_tramp);
 logf("UEFA10 install=%d selection-offset=%x; exact UEFA 36-team tables only",status,(unsigned)u10_selection_offset);
}

#define LPPAGE_THUNK 0x1579b90
static unsigned char* lppage_table(uint64_t id)
{
  unsigned char* t = ((table_fn)(uintptr_t)(g_base + LPPAGE_THUNK))(id);
  uint16_t r = (uint16_t)id;
  if (r != 1027 && r != 1029 && r != UECL_ROW) return t;
  if (t && *(uint32_t*)(t + 0x3c0) >= 24) return t;
  unsigned yr = 0;
  unsigned char* t2 = season_table(r, &yr);
  if (!t2) return t;
  static uint16_t said[3];
  int k = r == 1027 ? 0 : r == 1029 ? 1 : 2;
  if (said[k] != (uint16_t)yr) {
    said[k] = (uint16_t)yr;
    logf("fl26swiss: League Phase page, reg %u -- the latest season's table has %u rows; season %u's (%u rows) is shown",
         (unsigned)r, t ? *(uint32_t*)(t + 0x3c0) : 0, yr, *(uint32_t*)(t2 + 0x3c0));
  }
  return t2;
}
static void lppage_install(uint64_t exe_base)
{
  static const uint32_t CALLS[5] = { 0xaedd37, 0xaee0f5, 0xaee4fa, 0xaf591e, 0xaf63db };
  for (int i = 0; i < 5; i++) {
    unsigned char* c = (unsigned char*)(uintptr_t)(exe_base + CALLS[i]);
    if (c[0] != 0xe8 || (uint64_t)(uintptr_t)(c + 5) + *(int32_t*)(c + 1) != exe_base + LPPAGE_THUNK) {
      logf("fl26swiss: League Phase page fallback NOT installed (call %d is not the one expected)", i);
      return;
    }
  }
  unsigned char* t = near_alloc(exe_base);
  if (!t) { logf("fl26swiss: League Phase page fallback NOT installed (no page in reach)"); return; }
  t[0] = 0xFF; t[1] = 0x25; *(uint32_t*)(t + 2) = 0; *(uint64_t*)(t + 6) = (uint64_t)(uintptr_t)lppage_table;
  FlushInstructionCache(GetCurrentProcess(), t, 14);
  for (int i = 0; i < 5; i++) {
    unsigned char* c = (unsigned char*)(uintptr_t)(exe_base + CALLS[i]);
    DWORD old;
    if (!VirtualProtect(c, 5, PAGE_EXECUTE_READWRITE, &old)) return;
    *(int32_t*)(c + 1) = (int32_t)((int64_t)(uintptr_t)t - (int64_t)(uintptr_t)(c + 5));
    VirtualProtect(c, 5, old, &old);
    FlushInstructionCache(GetCurrentProcess(), c, 5);
  }
  logf("fl26swiss: League Phase page fallback live (5 page calls)");
}

#define MPFILL_RVA  0xaee0c0u
#define MPNUM_RVA   0xe493a0u
#define MPTXT_RVA   0xe48bf0u
#define MPROOT_RVA  0xe3d4f0u
typedef uint64_t (*mpfill_fn)(void*, void*, uint64_t, uint64_t);
typedef void (*mpnum_fn)(void*, int64_t);
typedef void (*mptxt_fn)(void*, void*, uint64_t, uint64_t);
typedef void* (*mproot_fn)(void*, uint64_t);
typedef void* (*mpchild_fn)(void*, const char*);
static unsigned char* g_tramp_mpfill;
static int g_mp_cells, g_mp_said, g_mp_way;
static void* mp_child(void* widget, const char* name)
{
  if (!widget) return 0;
  unsigned char* finder = (unsigned char*)widget + 0x98;
  void** vt = *(void***)finder;
  return vt ? ((mpchild_fn)vt[1])(finder, name) : 0;
}

enum { ZONE_CL, ZONE_EL, ZONE_ECL, ZONE_UP, ZONE_PO, ZONE_DOWN, ZONE_N };
static const int ZONE_COLOUR[ZONE_N] = { 70, 3, 34, 62, 67, 72 };
static const char* const ZONE_NAME[ZONE_N] = { "Champions League", "Europa League", "Conference League", "up", "play-off", "down" };
#define ZONE_SCALE 1.85f
#define ZCOL_RVA   0xe48a80u
#define ZDB_RVA    0x14b6a60u
#define ZCOMP_RVA  0x14bb000u
#define ZDOWN_RVA  0xea0bb0u
#define ZUP_RVA    0xea1c00u
typedef int (*zcol_fn)(void*, int, uint64_t);
typedef void* (*zdb_fn)(void);
typedef unsigned char* (*zcomp_fn)(void*, uint64_t);
typedef uint64_t (*zdown_fn)(uint64_t);
typedef uint64_t (*zup_fn)(uint64_t, uint64_t);
static int g_zone_said;
static uint16_t g_group_zones[MAX_OUR_LEAGUES][3];
static int g_ngroup_zones;
static uint16_t g_cup_zones[MAX_CCUP][2];
static int g_ncup_zones;

__declspec(dllexport) int fl26_swiss_gzone(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0 || n > MAX_OUR_LEAGUES) return -1;
  if (n) memcpy(g_group_zones, v, n * sizeof(g_group_zones[0]));
  return g_ngroup_zones = n;
}

__declspec(dllexport) int fl26_swiss_ccup_zone(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0 || n > MAX_CCUP) return -1;
  if (n) memcpy(g_cup_zones, v, n * sizeof(g_cup_zones[0]));
  return g_ncup_zones = n;
}

static const struct { uint16_t reg, first, second; uint8_t n1, n2; } ZSPLITS[] = {
  { 134, 135, 136, 6, 6 },
  { 147, 148, 175, 6, 6 },
  { 155, 156, 172, 4, 4 },
};

static int zsplit_world(size_t k)
{
  if (!g_ngsplit) return 1;
  for (int g = 0; g < g_ngsplit; g++)
    if (g_gsplit[g].regular == ZSPLITS[k].reg && g_gsplit[g].top == ZSPLITS[k].first && g_gsplit[g].bottom == ZSPLITS[k].second)
      return 1;
  return 0;
}
static unsigned char* zcomp(uint16_t reg)
{
  void* db = ((zdb_fn)(uintptr_t)(g_base + ZDB_RVA))();
  return db ? ((zcomp_fn)(uintptr_t)(g_base + ZCOMP_RVA))(*(void**)((unsigned char*)db + 0x48), reg) : 0;
}
static unsigned zclubs(uint16_t reg, unsigned dflt)
{
  unsigned char* c = zcomp(reg);
  unsigned n = c ? *(uint16_t*)(c + 0x30a) & 0x7f : 0;
  return n ? n : dflt;
}

static int zone_access(uint16_t reg, unsigned rank)
{
  for (size_t k = 0; k < g_naccess; k++) {
    const access_t* a = &g_access[k];
    if (a->reg != reg || a->rank != rank) continue;
    switch (a->comp) {
      case UCL: case UCLQ: case LIB: case LIBQ: case AFCL: return ZONE_CL;
      case UEL: case UELQ: return ZONE_EL;
      case UECL: case UECLQ: return ZONE_ECL;
    }
  }
  int zone = -1;
  for (int i = 0; i < g_ncup_zones; i++) {
    unsigned code = g_cup_zones[i][1];
    int kind = code == 6 || code == 13 || code == 14 ? ZONE_CL :
               code == 7 || code == 8 || code == 9 ? ZONE_EL :
               code == 15 ? ZONE_ECL : -1;
    if (kind < 0 || (zone >= 0 && kind >= zone)) continue;
    for (int j = 0; j < g_nccup; j++) {
      const ccup_t* cup = &g_ccup[j];
      if (cup->ko != g_cup_zones[i][0]) continue;
      for (unsigned k = 0; k < cup->n; k++)
        if (cup->ereg[k] == reg && cup->erank[k] == rank) zone = kind;
    }
  }
  return zone;
}
static int zone_down(uint16_t reg, unsigned i)
{
  unsigned char* c = zcomp(reg);
  if (!c || *(uint16_t*)(c + 0x7e) == 0xffff) return 0;
  unsigned n = *(uint16_t*)(c + 0x30a) & 0x7f;
  unsigned d = (unsigned)((zdown_fn)(uintptr_t)(g_base + ZDOWN_RVA))(reg);
  return d && i < n && i + d >= n;
}

static int br_seed_from_table(const brreg_t* cfg,unsigned rank)
{
  if (cfg->active!=BRREG_STATE || cfg->ngroups!=1 || !rank || rank>cfg->group_sizes[0]) return 0;
  for (int stage=0;stage<cfg->nphases;stage++)
    for (unsigned tie=0;tie<cfg->phases[stage].count;tie++)
      for (unsigned side=0;side<2;side++) {
        unsigned seed=cfg->phases[stage].ref[tie][side];
        if (seed==rank || seed==(BRREG_OVERALL|rank)) return 1;
      }
  return 0;
}

static int brazil_zone(uint16_t reg, unsigned i)
{
  if (g_b_access_cups[0] && reg == 163) {
    if (i < 2) return ZONE_UP;
    if (i < 6) {
      uint32_t winners[2];
      int year = orc_cal_year();
      const char* source = "";
      uint32_t team = cwc_club(reg, i + 1, &source);
      int tie = (i == 2 || i == 5) ? 0 : 1;
      if (b_access_winner_year(g_b_access_cups[tie], year, &winners[tie]) && winners[tie] >> 14)
        return (team >> 14) && same_club(team, winners[tie]) ? ZONE_UP : -1;
      return ZONE_PO;
    }
    return i >= 16 && i < 20 ? ZONE_DOWN : -1;
  }
  if (g_cq.on) {
    for (int g = 0; g < g_cq.ns; g++) if (reg == g_cq.src[g]) {
      unsigned char* rec = get_rec(reg);
      unsigned count = rec ? rec_count(rec) : 0;
      if (count == 24) return i < 8 ? ZONE_PO : i >= 22 && i < count ? ZONE_DOWN : -1;
      if (count == 14) return i < 4 ? ZONE_PO : i >= 11 && i < count ? ZONE_DOWN : -1;
      return -1;
    }
  }
  if (g_cql_on && (reg == g_cql[0] || reg == g_cql[1])) return i < 2 ? ZONE_UP : -1;
  if (g_sd.on) for (int g = 0; g < g_sd.ng; g++) if (reg == g_sd.g[g])
    return i < 4 ? ZONE_PO : -1;
  typedef int (*state_stakes_fn)(unsigned,unsigned,unsigned);
  static state_stakes_fn state_stakes;
  if (!state_stakes) {
    HMODULE join=GetModuleHandleA("fl26join.dll");
    if (join) state_stakes=(state_stakes_fn)(void*)GetProcAddress(join,"fl26_join_br_table_stakes");
  }
  if (state_stakes) {
    int stakes=state_stakes(reg,orc_cal_year()+1,i+1);
    if (stakes&2) return ZONE_DOWN;
    if (stakes&1) return ZONE_UP;
  }
  for (int k=0;k<brreg_count;k++) {
    const brreg_t* cfg=&brreg[k];
    if (cfg->league==reg && br_seed_from_table(cfg,i+1) && brreg_in_year(cfg,orc_cal_year()))
      return ZONE_PO;
  }
  return -2;
}
static int zone_of(uint16_t reg, unsigned i)
{
  int own = brazil_zone(reg, i);
  if (own != -2) return own;
  if (reg == 1027 || reg == 1029 || reg == UECL_ROW)
    return i < 8 ? ZONE_UP : i < 24 ? ZONE_PO : -1;
  for (int k = 0; k < g_ngroup_zones; k++) {
    const uint16_t* zone = g_group_zones[k];
    if (zone[0] != reg) continue;
    if (i < zone[1]) return ZONE_UP;
    unsigned teams = zclubs(reg, 0);
    if (i < teams && i + zone[2] >= teams) return ZONE_DOWN;
    break;
  }
  int split = 0;
  for (size_t k = 0; k < sizeof ZSPLITS / sizeof *ZSPLITS; k++) {
    if (!zsplit_world(k)) continue;
    if (reg == ZSPLITS[k].first) return zone_access(ZSPLITS[k].reg, i + 1);
    if (reg == ZSPLITS[k].second) return zone_access(ZSPLITS[k].reg, zclubs(ZSPLITS[k].first, ZSPLITS[k].n1) + i + 1);
    if (reg != ZSPLITS[k].reg) continue;
    unsigned a = zclubs(ZSPLITS[k].first, ZSPLITS[k].n1), b = zclubs(ZSPLITS[k].second, ZSPLITS[k].n2);
    static unsigned said_split;
    if (!(said_split & 1u << k)) {
      said_split |= 1u << k;
      logf("fl26swiss: zone -- split league %u: groups %u (%u clubs) and %u (%u clubs)",
           (unsigned)reg, (unsigned)ZSPLITS[k].first, a, (unsigned)ZSPLITS[k].second, b);
    }
    if (i < a) return ZONE_UP;
    if (zone_down(reg, i)) return ZONE_DOWN;
    if (i < a + b) {
      for (unsigned r = a + 1; r <= a + b; r++)
        if (zone_access(reg, r) >= 0) return ZONE_PO;
    }
    split = 1;
  }
  if (!split) {
    int z = zone_access(reg, i + 1);
    if (z >= 0) return z;
  }
  unsigned char* c = zcomp(reg);
  if (!c) return -1;
  if (*(uint16_t*)(c + 0x7c) != 0xffff && i < (unsigned)((zup_fn)(uintptr_t)(g_base + ZUP_RVA))(reg, 0))
    return ZONE_UP;
  return zone_down(reg, i) ? ZONE_DOWN : -1;
}
static void zone_cell_paint(void* roww, const char* cell, uint16_t reg, unsigned i, int z)
{
  void* w = mp_child(roww, cell);
  if (!w) return;
  struct { char buf[16]; uint64_t size, cap; } str;
  memset(&str, 0, sizeof str); str.cap = 15;
  if (z >= 0) { memcpy(str.buf, "\xe2\x96\x8c", 4); str.size = 3; }
  float* props = *(float**)((unsigned char*)w + 0x98);
  if (props) props[1] = ZONE_SCALE;
  ((mptxt_fn)(uintptr_t)(g_base + MPTXT_RVA))(w, &str, 0, 0);
  if (z >= 0) ((zcol_fn)(uintptr_t)(g_base + ZCOL_RVA))(w, ZONE_COLOUR[z], 1);
  if (g_zone_said < 12 && z >= 0) { g_zone_said++; logf("fl26swiss: zone -- reg %u place %u: %s", (unsigned)reg, i + 1, ZONE_NAME[z]); }
}
static void zone_paint(void* roww, uint16_t reg, unsigned i, int z)
{
  zone_cell_paint(roww,"flZone",reg,i,z);
}
static uint64_t mp_fill(void* screen, void* roww, uint64_t idx, uint64_t r9)
{
  uint64_t ret = ((mpfill_fn)(uintptr_t)g_tramp_mpfill)(screen, roww, idx, r9);
  if (!screen || !roww) return ret;
  unsigned i = (unsigned)idx;
  uint16_t reg = *(uint16_t*)((unsigned char*)screen + 0xa8);

  unsigned char* tab = reg == 1027 || reg == 1029 || reg == UECL_ROW ? lp_table(reg)
                     : ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(reg);
  if (!tab) return ret;
  unsigned char* row = i < 0x30 ? tab + i * 0x14 : tab;
  zone_paint(roww, reg, i, zone_of(reg, i));
  void* w = mp_child(roww, "num_MatchesPlayed");
  if (!w) {
    if (!g_mp_said++) logf("fl26swiss: MP -- this standings layout has no num_MatchesPlayed cell (game's own layout); nothing added");
    return ret;
  }
  ((mpnum_fn)(uintptr_t)(g_base + MPNUM_RVA))(w, (int64_t)row[0x0f]);
  if (g_mp_cells++ < 3) logf("fl26swiss: MP -- reg %u row %u: %u played", (unsigned)*(uint16_t*)((unsigned char*)screen + 0xa8), i, (unsigned)row[0x0f]);

  void* lab = mp_child(roww, "title_MatchesPlayed");
  if (lab) {
    void* root = ((mproot_fn)(uintptr_t)(g_base + MPROOT_RVA))(screen, 0);
    int top = root && mp_child(root, "choice_0") == roww;
    struct { char buf[16]; uint64_t size, cap; } str;
    memset(&str, 0, sizeof str); str.cap = 15;
    if (top) { memcpy(str.buf, "MP", 3); str.size = 2; }
    {

      void* tp = root ? mp_child(root, "title_Points") : 0;
      uint32_t* hp = tp ? *(uint32_t**)((unsigned char*)tp + 0x98) : 0;
      uint32_t* lp = *(uint32_t**)((unsigned char*)lab + 0x98);
      if (hp && lp) lp[3] = hp[3];
    }
    ((mptxt_fn)(uintptr_t)(g_base + MPTXT_RVA))(lab, &str, 0, 0);
    if (top && !g_mp_way) { g_mp_way = 1; logf("fl26swiss: MP -- header in the top row's cell"); }
  }
  return ret;
}
static const unsigned char SIG_MPFILL[] = { 0,0, 0, 0, 0,0,0,0, 0,0,0,0,0,0,0,0,0 };

static uint64_t brazil_mp_fill(void* screen, void* roww, uint64_t idx, uint64_t arg)
{
  uint64_t ret = ((mpfill_fn)(uintptr_t)g_tramp_mpfill)(screen, roww, idx, arg);
  if (!screen || !roww || idx >= 32) return ret;
  uint16_t reg = *(uint16_t*)((unsigned char*)screen + 0xa8);
  int zone = brazil_zone(reg, (unsigned)idx);
  if (zone != -2) zone_paint(roww, reg, (unsigned)idx, zone);
  return ret;
}
static void brazil_division_icon(void* screen, void* roww, unsigned idx)
{
  typedef void (*division_icon_fn)(void*, void*, unsigned);
  uint16_t reg = *(uint16_t*)((unsigned char*)screen + 0xa8);
  int zone = brazil_zone(reg, idx);
  if (zone == -2) {
    ((division_icon_fn)(uintptr_t)(g_base + 0xaee370u))(screen, roww, idx);
    return;
  }

  typedef void* (*child_index_fn)(void*, unsigned, unsigned);
  typedef void (*icon_state_fn)(void*, const char*, unsigned char);
  typedef void (*icon_show_fn)(void*, unsigned char, unsigned);
  void* icon = ((child_index_fn)(uintptr_t)(g_base + 0xe4d1c0u))((unsigned char*)roww + 0x98, 0x1a, 0);
  if (!icon) return;
  int show = zone == ZONE_UP || zone == ZONE_DOWN;
  if (show) {
    void** methods = *(void***)icon;
    ((icon_state_fn)methods[0x80 / sizeof(void*)])(icon, zone == ZONE_UP ? "icon_divisionUp" : "icon_divisionDown", 1);
  }
  ((icon_show_fn)(uintptr_t)(g_base + 0xe4c240u))(icon, (unsigned char)show, 2);
}
static void mp_install(void)
{
  int st = hook((unsigned char*)(uintptr_t)(g_base + MPFILL_RVA), SIG_MPFILL, sizeof SIG_MPFILL, (void*)mp_fill, &g_tramp_mpfill);
  logf("fl26swiss: MP column hook %s (%d)", st ? "NOT installed" : "live", st);
}

__declspec(dllexport) int fl26_swiss_install(uint64_t exe_base, const uint16_t* regs, int nregs)
{
  return 9; /* Offline source distribution. Native installation unavailable. */
  if (!regs || nregs < 1 || nregs > MAX_REGS) return 9;
  g_base = exe_base;
  read_calendar_layout(exe_base);

  g_native_uefa = e9_dest((const unsigned char*)(uintptr_t)(exe_base + SETCL_RVA), 15) != 0
               || e9_dest((const unsigned char*)(uintptr_t)(exe_base + STAND_RVA), 15) != 0;
  g_nreg = 0;
  for (int i = 0; i < nregs; i++)
    if (!g_native_uefa || (regs[i] != 1027 && regs[i] != 1029)) g_reg[g_nreg++] = regs[i];
  if (g_native_uefa)
    logf("fl26swiss: FL27 -- UCL/UEL league phase and knockout are the game's; ours: access list, "
         "qualifying rounds, Conference League (%d of %d regulation(s) kept)", g_nreg, nregs);

  if (memcmp((void*)(uintptr_t)(exe_base + GEN_RVA),  SIG_GEN,  16)) return 2;
  if (memcmp((void*)(uintptr_t)(exe_base + DATE_RVA), SIG_DATE, 17)) return 12;
  if (memcmp((void*)(uintptr_t)(exe_base + GROUP_RVA), SIG_GROUP, 14)) return 22;

  g_pushdate_ok = !memcmp((void*)(uintptr_t)(exe_base + PUSHDATE_RVA), SIG_PUSHDATE, 16);
  if (!g_pushdate_ok) logf("fl26swiss: the calendar push_back (0x%llx) is not the expected code; leagues of more "
                           "than 46 rounds keep 46 dates", (unsigned long long)(exe_base + PUSHDATE_RVA));
  int r = hook((unsigned char*)(uintptr_t)(exe_base + GEN_RVA), SIG_GEN, 16, (void*)gen_handler, &g_tramp_gen);
  if (r) return r;
  r = hook((unsigned char*)(uintptr_t)(exe_base + DATE_RVA), SIG_DATE, 17, (void*)date_handler, &g_tramp_date);
  if (r) return r + 10;
  r = hook((unsigned char*)(uintptr_t)(exe_base + GROUP_RVA), SIG_GROUP, 14, (void*)group_handler, &g_tramp_group);
  if (r) return r + 20;

  if (!memcmp((void*)(uintptr_t)(exe_base + ADDCLUB_RVA), SIG_ADDCLUB, 17) &&
      !memcmp((void*)(uintptr_t)(exe_base + CLRCLUB_RVA), SIG_CLRCLUB, 16) &&
      !memcmp((void*)(uintptr_t)(exe_base + SETCOUNT_RVA), SIG_SETCOUNT, 16) &&
      !hook((unsigned char*)(uintptr_t)(exe_base + ADDCLUB_RVA), SIG_ADDCLUB, 17, (void*)addclub_handler, &g_tramp_add) &&
      !hook((unsigned char*)(uintptr_t)(exe_base + CLRCLUB_RVA), SIG_CLRCLUB, 16, (void*)clrclub_handler, &g_tramp_clr) &&
      !hook((unsigned char*)(uintptr_t)(exe_base + SETCOUNT_RVA), SIG_SETCOUNT, 16, (void*)setcount_handler, &g_tramp_set))
    logf("fl26swiss: watching European club lists (add@%llx clear@%llx set@%llx)",
         (unsigned long long)(exe_base + ADDCLUB_RVA), (unsigned long long)(exe_base + CLRCLUB_RVA),
         (unsigned long long)(exe_base + SETCOUNT_RVA));
  else
    logf("fl26swiss: club-list watch NOT installed (signature)");
  if (!memcmp((void*)(uintptr_t)(exe_base + SEED_RVA), SIG_SEED, 15) &&
      !memcmp((void*)(uintptr_t)(exe_base + GDRAW_RVA), SIG_GDRAW, 16) &&
      !hook((unsigned char*)(uintptr_t)(exe_base + SEED_RVA), SIG_SEED, 15, (void*)seed_handler, &g_tramp_seed) &&
      !hook((unsigned char*)(uintptr_t)(exe_base + GDRAW_RVA), SIG_GDRAW, 16, (void*)gdraw_handler, &g_tramp_gdraw))
    logf("fl26swiss: league-phase entry hooks live (seeding@%llx draw@%llx)",
         (unsigned long long)(exe_base + SEED_RVA), (unsigned long long)(exe_base + GDRAW_RVA));
  else
    logf("fl26swiss: league-phase entry hooks NOT installed (signature)");
  if (!hook_or_chain((unsigned char*)(uintptr_t)(exe_base + SETCL_RVA), SIG_SETCL, 15, (void*)setcl_handler, &g_tramp_setcl))
    logf("fl26swiss: knockout entry live (set_clubs@%llx%s: top %d of the league phase)",
         (unsigned long long)(exe_base + SETCL_RVA), g_chained ? ", in front of another module's hook" : "", KO_N);
  else
    logf("fl26swiss: knockout entry NOT installed (signature)");
  if (!hook((unsigned char*)(uintptr_t)(exe_base + PROG_RVA), SIG_PROG, 15, (void*)prog_handler, &g_tramp_prog))
    logf("fl26swiss: Conference League hand-overs live (progression@%llx)", (unsigned long long)(exe_base + PROG_RVA));
  else
    logf("fl26swiss: Conference League hand-overs NOT installed (signature)");
  {
    unsigned char* td = (unsigned char*)(uintptr_t)(exe_base + TEARDOWN_RVA);
    int chained = td[0] == 0 /* offline */ && td[1] == 0 /* offline */;
    if (!hook_or_chain(td, SIG_TEARDOWN, 14, (void*)teardown_handler, &g_tramp_teardown))
      logf("fl26swiss: Conference League July teardown live (@%llx%s)", (unsigned long long)(uintptr_t)td,
           chained ? ", in front of another module's hook" : "");
    else
      logf("fl26swiss: Conference League July teardown NOT installed (signature)");
  }
  if (!hook((unsigned char*)(uintptr_t)(exe_base + DAYCHK_RVA), SIG_DAYCHK, 17, (void*)daychk_handler, &g_tramp_daychk))
    logf("fl26swiss: cup fill days live (day loop@%llx)", (unsigned long long)(exe_base + DAYCHK_RVA));
  else
    logf("fl26swiss: cup fill days NOT on the day loop (signature); the loader's tick only");
  {
    int cr = carry_install(exe_base);
    if (!cr) logf("fl26swiss: split points carry live (key switch@%llx)", (unsigned long long)(exe_base + CARRY_SITE_RVA));
    else logf("fl26swiss: split points carry NOT installed (%d)", cr);
  }
  {
    int cr = cont_install(exe_base);
    if (!cr) logf("fl26swiss: board objective by continent live (18 calls of the owner's judges)");
    else logf("fl26swiss: board objective by continent NOT installed (%d)", cr);
  }
  { int tr = tbl_install(exe_base); logf("fl26swiss: lphase -- table getter %s (%d)", tr ? "NOT redirected" : "redirected through the group stub", tr); }
  { static const uint32_t at[3] = { 0xaf6ae5, 0xaf6b65, 0xaf692d };
    int bad = 0;
    for (int k = 0; k < 3; k++) bad += call_retarget(exe_base, at[k], GCOUNT_RVA, (void*)gcount_handler) != 0;
    logf("fl26swiss: groups screen -- page count %s (%d of 3 call(s) not)", bad ? "partly redirected" : "redirected", bad); }
  { int zr = zdiv_install(exe_base);
    logf("fl26swiss: empty league guard (LayerProcess18) %s (%d)", zr ? "NOT installed" : "installed", zr); }
  { int rr = call_retarget(exe_base, RANK_CALL_RVA, RANK_RVA, (void*)rank_handler);
    logf("fl26swiss: ranking -- goals/assists of group leagues %s (%d)", rr ? "NOT merged" : "merged", rr); }
  { int gr = call_retarget(exe_base, GRPLIST_CALL_RVA, PGLIST_RVA, (void*)grplist_handler);
    logf("fl26swiss: groups screen -- group list %s (%d)", gr ? "NOT redirected" : "redirected", gr); }
  { int p1 = call_retarget(exe_base, PLIST_CALL1_RVA, PLIST_RVA, (void*)plist_handler);
    int p2 = call_retarget(exe_base, PLIST_CALL2_RVA, PLIST_RVA, (void*)plist_handler);
    logf("fl26swiss: participants -- group leagues %s (%d %d)", p1 || p2 ? "NOT all redirected" : "redirected", p1, p2); }
  if (!hook((unsigned char*)(uintptr_t)(exe_base + PHLIST_RVA), SIG_PHLIST, 17, (void*)phlist_handler, &g_tramp_phlist))
    logf("fl26swiss: groups -- phase list hook live (@%llx)", (unsigned long long)(exe_base + PHLIST_RVA));
  else logf("fl26swiss: groups -- phase list hook NOT installed (signature)");
  if (!hook((unsigned char*)(uintptr_t)(exe_base + ACTPH_RVA), SIG_ACTPH, 15, (void*)actph_handler, &g_tramp_actph))
    logf("fl26swiss: lphase -- active phase hook live (0x%llx)", (unsigned long long)(exe_base + ACTPH_RVA));
  else
    logf("fl26swiss: lphase -- active phase hook NOT installed (signature)");
  if (!hook((unsigned char*)(uintptr_t)(exe_base + CURPH_RVA), SIG_CURPH, 15, (void*)curph_handler, &g_tramp_curph))
    logf("fl26swiss: phase order live (current phase@%llx: league, play-off, knockout)",
         (unsigned long long)(exe_base + CURPH_RVA));
  else
    logf("fl26swiss: phase order NOT installed (signature)");
  if (!hook((unsigned char*)(uintptr_t)(exe_base + PHKIND_RVA), SIG_PHKIND, 15, (void*)phkind_handler, &g_tramp_phkind))
    logf("fl26swiss: knockout item guard live (phase by kind@%llx)", (unsigned long long)(exe_base + PHKIND_RVA));
  else
    logf("fl26swiss: knockout item guard NOT installed (signature)");
  if (!hook((unsigned char*)(uintptr_t)(exe_base + TXTGET_RVA), SIG_TXTGET, 14, (void*)txtget_handler, &g_tramp_txtget))
    logf("fl26swiss: League Phase text live (@%llx)", (unsigned long long)(exe_base + TXTGET_RVA));
  else
    logf("fl26swiss: League Phase text NOT installed (signature)");
  if (!hook((unsigned char*)(uintptr_t)(exe_base + PHNAME_RVA), SIG_PHNAME, 17, (void*)phname_handler, &g_tramp_phname))
    logf("fl26swiss: play-off names live (@%llx)", (unsigned long long)(exe_base + PHNAME_RVA));
  else
    logf("fl26swiss: play-off names NOT installed (signature)");
  if (!hook((unsigned char*)(uintptr_t)(exe_base + GSTAGE_RVA), SIG_GSTAGE, 19, (void*)gstage_handler, &g_tramp_gstage))
    logf("fl26swiss: group stage item live (@%llx)", (unsigned long long)(exe_base + GSTAGE_RVA));
  else
    logf("fl26swiss: group stage item NOT installed (signature)");
  if (!hook((unsigned char*)(uintptr_t)(exe_base + CATREGS_RVA), SIG_CATREGS, 15, (void*)catregs_handler, &g_tramp_catregs))
    logf("fl26swiss: pre-round ties out of Competition Info (@%llx)", (unsigned long long)(exe_base + CATREGS_RVA));
  else
    logf("fl26swiss: pre-round ties in Competition Info NOT installed (signature)");

  if (!hook((unsigned char*)(uintptr_t)(exe_base + LIBQ_TLIST_RVA),
            SIG_LIBQ_TLIST, 16,
            (void*)libq_tlist_handler,
            &g_tramp_libq_tlist))
    logf("fl26swiss: Libertadores qualifying tie-list routing live (@%llx)",
         (unsigned long long)(exe_base + LIBQ_TLIST_RVA));
  else
    logf("fl26swiss: Libertadores qualifying tie-list routing NOT installed (signature)");

  if (!hook((unsigned char*)(uintptr_t)(exe_base + LIBQ_KOBUILD_RVA),
            SIG_LIBQ_KOBUILD, 16,
            (void*)libq_kobuild_handler,
            &g_tramp_libq_kobuild))
    logf("fl26swiss: Libertadores qualifying pages F1/F2/F3 live (@%llx)",
         (unsigned long long)(exe_base + LIBQ_KOBUILD_RVA));
  else
    logf("fl26swiss: Libertadores qualifying pages F1/F2/F3 NOT installed (signature)");

  {
    int pf = libq_pgfirst_install(exe_base);
    if (!pf)
      logf("fl26swiss: Libertadores qualifying page after a match live (@%llx)",
           (unsigned long long)(exe_base + LIBQ_PGFIRST_RVA));
    else
      logf("fl26swiss: Libertadores qualifying page after a match NOT installed (%d)",
           pf);
  }

  {
    int lp = libq_pgloop_install(exe_base);

    if (!lp)
      logf("fl26swiss: Libertadores qualifying page breaks live (@%llx)",
           (unsigned long long)(exe_base + LIBQ_PGLOOP_RVA));
    else
      logf("fl26swiss: Libertadores qualifying page breaks NOT installed (%d)",
           lp);
  }
  if (!hook((unsigned char*)(uintptr_t)(exe_base + CIMENU2_RVA), SIG_CIMENU, 17, (void*)ci_menu2_handler, &g_tramp_cimenu2))
    logf("fl26swiss: kcup Competition Info menu (one regulation) live (@%llx)", (unsigned long long)(exe_base + CIMENU2_RVA));
  else
    logf("fl26swiss: kcup Competition Info menu (one regulation) NOT installed (signature)");
  if (!hook((unsigned char*)(uintptr_t)(exe_base + KCT_RVA), SIG_KCT, 17, (void*)kct_handler, &g_tramp_kct))
    logf("fl26swiss: kcup titles watched (@%llx)", (unsigned long long)(exe_base + KCT_RVA));
  else
    logf("fl26swiss: kcup titles NOT watched (signature)");
  {
    int kp = kcpg_install(exe_base);
    logf(kp ? "fl26swiss: kcup Fase inicial round records NOT installed (%d)" : "fl26swiss: kcup Fase inicial round records live (@%llx)",
         kp ? (unsigned long long)kp : (unsigned long long)(exe_base + KCPG_FIX_THUNK));
  }
  {
    int sp = single_popage_patch(exe_base);
    if (!sp) logf("fl26swiss: one-match pre-round post-match page routing live (@%llx)",
                  (unsigned long long)(exe_base + SINGLE_POPAGE_RVA));
    else logf("fl26swiss: one-match pre-round post-match page routing NOT installed (%d)", sp);
  }

  {
    int lr = libq_skipph_install(exe_base);

    if (!lr)
      logf("fl26swiss: technical Libertadores qualifying competition hidden (@%llx)",
           (unsigned long long)(exe_base + LIBQ_SKIPPH_RVA));
    else
      logf("fl26swiss: technical Libertadores qualifying competition hide NOT installed (%d)",
           lr);
  }
  if (!hook((unsigned char*)(uintptr_t)(exe_base + LBBUILD_RVA), SIG_LBBUILD, 14, (void*)lbbuild_handler, &g_tramp_lbbuild))
    logf("fl26swiss: cup scorers kept through the game's list builds (@%llx)", (unsigned long long)(exe_base + LBBUILD_RVA));
  else
    logf("fl26swiss: cup scorers hook NOT installed (signature)");
  if (!hook_or_chain((unsigned char*)(uintptr_t)(exe_base + STAND_RVA), SIG_STAND, 15, (void*)stand_handler, &g_tramp_stand))
    logf("fl26swiss: standings row guard live (@%llx)", (unsigned long long)(exe_base + STAND_RVA));
  else
    logf("fl26swiss: standings row guard NOT installed (signature)");
  if (!memcmp((void*)(uintptr_t)(exe_base + GNAME_RVA), SIG_GNAME, 15) &&
      !hook((unsigned char*)(uintptr_t)(exe_base + GNAME_RVA), SIG_GNAME, 15, (void*)gname_handler, &g_tramp_gname))
    logf("fl26swiss: league-phase header live (@%llx)", (unsigned long long)(exe_base + GNAME_RVA));
  else
    logf("fl26swiss: league-phase header NOT installed (signature)");
  if (!hook((unsigned char*)(uintptr_t)(exe_base + MDLABEL_RVA), SIG_MDLABEL, 17, (void*)mdlabel_handler, &g_tramp_mdlabel))
    logf("fl26swiss: league-phase matchday labels live (@%llx: 1..8, not 1..16)", (unsigned long long)(exe_base + MDLABEL_RVA));
  else
    logf("fl26swiss: league-phase matchday labels NOT installed (signature)");
  {
    int pr = po_install(exe_base);
    if (!pr) logf("fl26swiss: our play-offs on Match Results live (subclass@%llx, title@%llx)",
                  (unsigned long long)(exe_base + POSEL_CALL), (unsigned long long)(exe_base + POTTL_SITE));
    else logf("fl26swiss: our play-offs on Match Results NOT installed (%d)", pr);
    int tr = ttl_install(exe_base);
    if (!tr) logf("fl26swiss: qualifying round names in match titles live (@%llx, @%llx)",
                  (unsigned long long)(exe_base + TTL_CALL1), (unsigned long long)(exe_base + TTL_CALL2));
    else logf("fl26swiss: qualifying round names in match titles NOT installed (%d)", tr);
  }
  {
    int gr = grp_install(exe_base);
    if (!gr) logf("fl26swiss: League Phase instead of Group A / Group stage live (%d sites)", GRP_N);
    else logf("fl26swiss: League Phase instead of Group A NOT installed (%d)", gr);
  }
  {
    int rx = rix_install(exe_base);
    if (rx) logf("fl26swiss: team-to-league lookup index NOT installed (%d)", rx);
  }
  {
    int kl = kolist_install(exe_base);
    if (!kl) logf("fl26swiss: Competition Info knockouts as a list live (Conference League, world-built continental cups; call@%llx)",
                  (unsigned long long)(exe_base + KOLIST_CALL));
    else logf("fl26swiss: Competition Info knockouts as a list NOT installed (%d); they stay brackets", kl);
    int why = 0, kt = kotext_install(exe_base, &why);
    logf("fl26swiss: Round of 16 names %s (schedule line %s, match title / Competition Info list %s%s)",
         kt == 3 ? "live" : kt ? "partly live" : "NOT installed", kt & 1 ? "yes" : "no", kt & 2 ? "yes" : "no",
         why == 2 ? "; a site was not the one expected" : why == 3 ? "; no page in reach" : why == 4 ? "; VirtualProtect" : "");
    if (!hook((unsigned char*)(uintptr_t)(exe_base + CIMENU_RVA), SIG_CIMENU, 17, (void*)ci_menu_handler, &g_tramp_cimenu)
        && !hook((unsigned char*)(uintptr_t)(exe_base + CISEL_RVA), SIG_CISEL, 20, (void*)ci_sel_handler, &g_tramp_cisel))
      logf("fl26swiss: Competition Info item per qualifying round live (menu@%llx, choice@%llx)",
           (unsigned long long)(exe_base + CIMENU_RVA), (unsigned long long)(exe_base + CISEL_RVA));
    else
      logf("fl26swiss: Competition Info item per qualifying round NOT installed (signature)%s",
           g_tramp_cimenu ? " -- menu hooked, choice not: extra items open the native item's page" : "");
  }
  u10_install();
  lppage_install(exe_base);
  mp_install();
  if (!cupsel_install(exe_base))
    logf("fl26swiss: Cup mode list live (no league phase of 36 in Kick Off > Cup)");
  else
    logf("fl26swiss: Cup mode list NOT installed (vtable slot)");
  logf("fl26swiss: hooks live (schedule@%llx dates@%llx) for %d regulation(s)",
       (unsigned long long)(exe_base + GEN_RVA), (unsigned long long)(exe_base + DATE_RVA), nregs);
  return 0;
}

static char brazil_layer_gen(void* ctx, uint64_t reg, uint64_t flag)
{

  if (ctx) br_porta_temporada((uint16_t)reg);
  int pais=pais_preparar_grade(ctx,(uint16_t)reg);
  if (pais>=0) return (char)pais;
  if (reg==PB_DESCENSO_RID && pb_descenso_ativo()) return 0;
  if (reg==PB_TURNO_RID) {
    if (!ctx || pb_turno_registrando!=PB_TURNO_RID) return 0;
    *(uint32_t*)((unsigned char*)ctx+OFF_LEGS)=1;
  }
  if (reg==427 && anfa_ativa() && !anfa_b_grade_atual(orc_cal_year())) return 0;
  if (reg==344 && !pe_inf_registrando && !pe_inf_publicado(orc_cal_year()) &&
      pe_inf_defer(orc_cal_year())) return 0;
  if (ti_proprio((uint16_t)reg) && reg!=ti_registrando) return 0;
  if (ti_bloqueia_regional((uint16_t)reg)) return 0;
  if (apf_copa_proprio((uint16_t)reg) && reg!=apf_tri_registrando) return 0;
  if (ven_elite_reg((uint16_t)reg) && reg!=ven_elite_registrando) return 0;
  if (reg==OFI_A && ofi_a_geracao_propria(orc_cal_year())) return 0;
  if (ofib_proprio((uint16_t)reg) && reg!=ofib_registrando) return 0;
  if (sru_proprio((uint16_t)reg,orc_cal_year())) return 0;
  if (sro_proprio((uint16_t)reg) && reg!=sro_registrando) return 0;
  if (caliente_proprio((uint16_t)reg) && reg!=caliente_registrando) return 0;
  if (reg==VEN_SUPER && ven_super_ativa()) return 0;
  if (reg==OFI_SUPER && ofi_super_ativa()) return 0;
  if (apf_nb_propria((uint16_t)reg) && reg!=apf_nb_registrando) return 0;
  if (pich_proprio((uint16_t)reg) && reg!=pich_registrando) return 0;
  if (asc_ec_proprio((uint16_t)reg) && reg!=asc_ec_registrando) return 0;
  if (liga3_proprio((uint16_t)reg) && reg!=liga3_registrando) return 0;
  if (ch3_proprio((uint16_t)reg) && reg!=ch3_registrando) return 0;
  if (chcup_proprio((uint16_t)reg) && reg!=chcup_registrando) return 0;
  if (anfa_proprio((uint16_t)reg)) return 0;
  if (betcup_proprio((uint16_t)reg) && reg!=betcup_registrando) return 0;
  if (cotorneo_proprio((uint16_t)reg) && reg!=cotorneo_registrando) return 0;
  if (reg==COL_SUPER && col_super_ativa()) return 0;
  if (aucup_propria((uint16_t)reg) && reg!=aucup_registrando) return 0;
  if ((reg==APF_SUPER && apf_honor_ativa()) || ca_propria((uint16_t)reg) || ce_propria((uint16_t)reg) || (reg==EC27_CHAVE && ec27_ativo(2027))) return 0;
  if ((reg==ARG_SUPER || (reg>=ARG_TROFEO && reg<=ARG_RECOPA)) && arg_copas_ativas()) return 0;
  if ((reg==LPF_AP || reg==LPF_CL) && lpf_campo_ativo()) return 0;
  if (ur1_ativa() && (reg==UR1_FINAL || (reg==UR1_GROUP && reg!=ur1_registrando))) return 0;
  if (ur2_ativa() && (reg==UR2_PLAY || (reg==UR2_GROUP && reg!=ur2_registrando))) return 0;
  if ((reg==UR_SUPER || reg==UR_LIGACUP) && ur_copas_ativas()) return 0;
  if (fa_propria((uint16_t)reg) && reg!=fa_registrando) return 0;
  if (na_ativa() && (reg==NA_KO || ((reg==NA_IA || reg==NA_IB) && reg!=na_registrando))) return 0;
  if ((reg==CHSC && chsc_ativa()) || (reg==CH1_DESEMPATE && ch1_ativo())) return 0;
  if ((reg==TC_CHAVE || (reg>=TC_REG && reg<TC_REG+8 && reg!=tc_registrando)) && tc_ativa()) return 0;
  if ((cperu_proprio((uint16_t)reg) || pe_local_regulamento(0,(uint16_t)reg) ||
       (pe_tacna_ativo() && (reg==PE_TACNA_GRUPO || reg==PE_TACNA_FINAL ||
        (reg==PE_TACNA_PRELIM && orc_cal_year()!=2026))) || (reg==63015 && orc_cal_year()!=2026)) &&
      reg!=cperu_registrando) return 0;
  if ((reg==PE1_CHAVE && pe1_ativo()) || (reg==PE1_RECOPA && recopa_peru_ativa())) return 0;
  if (tarija_tomada((uint16_t)reg,orc_cal_year())) return 0;
  if ((br_state_pool_for((uint16_t)reg) || reg==SIMON_NACIONAL) && (uint16_t)reg != br_state_pool_registering) return 0;
  if ((uint16_t)reg == brcup.reg && brcup.takeover) {
    int year = orc_cal_year();
    if (year >= 0 && brcup_active((uint32_t)year)) return 0;
  }
  if (brreg_count && brreg_owns_bracket((uint16_t)reg, orc_cal_year())) return 0;
  if (ctx) {
    if ((uint16_t)reg == 346) brgrid_edition = orc_cal_year();
    if (lpf_grade((uint16_t)reg)) *(uint32_t*)((unsigned char*)ctx+OFF_LEGS)=2;
    if ((uint16_t)reg==1015) pa1_grade((uint16_t)reg,orc_cal_year());
    int handled = brgrid_write(ctx, (uint16_t)reg);
    if (handled >= 0) return (char)handled;
  }
  return ((gen_fn)(uintptr_t)g_tramp_gen)(ctx, reg, flag);
}

#include "janela_fim.h"

static uint64_t brazil_layer_dates(uint64_t reg, void* calendar)
{
  uint64_t result;
  if (calendar) {
    br_select_phase_calendar();
    br_shape((uint16_t)reg, "Brazil calendar layer");
    if (br_grid_dates(reg, calendar, &result) || sd_dates(reg, calendar, &result) ||
        cq_dates(reg, calendar, &result)) { janela_desvia((uint16_t)reg, calendar); return result; }
  }
  result = ((date_fn)(uintptr_t)g_tramp_date)(reg, calendar);
  if (calendar) {
    vec_t* dates = calendar;
    size_t count = dates->b && dates->e >= dates->b ? (size_t)(dates->e - dates->b) / sizeof(date_t) : 0;
    if (count == 6 && g_cql_on && ((uint16_t)reg == g_cql[0] || (uint16_t)reg == g_cql[1])) {
      date_t* rows = (date_t*)dates->b;
      for (unsigned i = 0; i < count; i++)
        if (rows[i].round < 6) rows[i].day = g_cq.day[rows[i].round];
    } else if (count && count <= 64) {
      br_league_dates((uint16_t)reg, (date_t*)dates->b, (uint32_t)count);
    }
    janela_desvia((uint16_t)reg, dates);
  }
  return result;
}

#include "cwc_classificacao.h"
static void br_reconcile_rest(unsigned char* block);
#include "vencedores_instancia1.h"
#include "sorteio_instancia1.h"
#include "mundial_acesso_i1.h"
#include "zsplits_i1.h"

static int br_calendar_dirty;
static int i1_cd_sorteou(void)
{
  static uint64_t visto;
  const unsigned char* s = g_i1_cd_s;
  const int n = s ? *(const int*)(s + I1_NCD) : -1;
  if (n < 0 || n > I1_CD_MAX) return 0;
  uint64_t h = 0xcbf29ce484222325ull ^ (uint64_t)n;
  for (int i = 0; i < n; i++) {
    const i1_cupdraw_t* c = (const i1_cupdraw_t*)(s + I1_CD) + i;
    h = (h ^ ((uint64_t)c->reg << 32 | c->done_key)) * 0x100000001b3ull;
  }
  if (h == visto) return 0;
  visto = h;
  return 1;
}

static char brazil_layer_day(void* ctx)
{
  typedef void (*restore_slots_fn)(int);
  static restore_slots_fn restore_slots;
  typedef int (*clubs_restore_fn)(void);
  static clubs_restore_fn clubs_restore;
  if (!restore_slots) {
    HMODULE join = GetModuleHandleA("fl26join.dll");
    if (join) restore_slots = (restore_slots_fn)(void*)GetProcAddress(join, "fl26_join_br_restore_slots");
  }
  if (restore_slots) restore_slots(0);
  {
    if (!clubs_restore) {
      HMODULE clubs = GetModuleHandleA("fl26clubs.dll");
      if (clubs) clubs_restore = (clubs_restore_fn)(void*)GetProcAddress(clubs, "fl26_clubs_restore");
    }
    if (clubs_restore) clubs_restore();
  }
  if (orc_blk()) sr_instancias_tick(abs_day());
  if (orc_blk()) i1_vencedores_tick(0);
  if (orc_blk()) i1_cf_sincroniza();
  if (orc_blk()) reg230_repair();
  char result = ((daychk_fn)(uintptr_t)g_tramp_daychk)(ctx);
  unsigned char* block = orc_blk();
  if (block) {
    brasil_tick();

    if (g_campo_relista && clubs_restore) { g_campo_relista = 0; clubs_restore(); }
    if (i1_cd_sorteou()) br_calendar_dirty = 1;
    br_reconcile_rest(block);
    i1_vencedores_tick(1);
    cx_tick();
  }
  return result;
}

static int layered_jump(const unsigned char* p)
{
  static const unsigned char prefix[6] = {0, 0, 0, 0, 0, 0};
  return !memcmp(p, prefix, sizeof prefix);
}

typedef void (*br_stand_button_fn)(void* self);

static int br_stand_serie_d(void* self)
{
  unsigned char* screen = self;
  unsigned char* begin = *(unsigned char**)(screen + 0xa0);
  unsigned char* end = *(unsigned char**)(screen + 0xa8);
  return g_br_catalog_count >= 4 && g_gs_n == 16 && g_gs_regs[0] == g_br_catalog[3] &&
         begin && end == begin + 16 * 24 && GetTickCount() - g_gs_tick < 3600000u;
}

typedef char (*br_button_query_fn)(void*, void*, int);
typedef char (*br_pad_state_fn)(void*, int);
static char br_stand_query(void* self, void* pad, int button)
{

  br_button_query_fn original = (br_button_query_fn)(uintptr_t)(g_base + 0xe46b50);
  if ((button != 8 && button != 9) || !pad || !br_stand_serie_d(self))
    return original(self, pad, button);
  unsigned char* settings = *(unsigned char**)((unsigned char*)self + 0x88);
  if (!settings) return 0;
  const int* modes = (const int*)(settings + 0x120);
  if (modes[button]) return original(self, pad, button);
  int mode = modes[button - 2];
  if (mode < 1 || mode > 3) return 0;
  const int* pad_buttons = (const int*)(uintptr_t)(g_base + 0x27b3090);
  br_pad_state_fn* methods = *(br_pad_state_fn**)pad;
  return methods[10 - mode](pad, pad_buttons[button]);
}

static void br_stand_l2(void* self)
{
  if (br_stand_serie_d(self)) ((br_stand_button_fn)(uintptr_t)(g_base + 0xaf6ac0))(self);
}
static void br_stand_r2(void* self)
{
  if (br_stand_serie_d(self)) ((br_stand_button_fn)(uintptr_t)(g_base + 0xaf6b40))(self);
}

typedef struct { uint32_t home, away; uint16_t reg, from, to; } br_fixture_day;
enum { BR_FIXTURE_MAX = 5632 };
static br_fixture_day br_fixture_days[BR_FIXTURE_MAX];
static int br_fixture_count, br_fixture_year;
static unsigned char br_fixture_from[365];

__declspec(dllexport) int fl26_swiss_br_fixture_days(const uint32_t* v, int n)
{
  if (!v || n < 6 || (n - 1) % 5 || (n - 1) / 5 > BR_FIXTURE_MAX || v[0] < 1990 || v[0] > 2200) return 0;
  for (int i = 1; i < n; i += 5) {
    if ((!br_fixture_reg(v[i]) && !fl27_new_cup(v[i]) && v[i]!=1193) || !v[i+1] || v[i+1] >= 0x3ffff || !v[i+2] ||
        v[i+2] >= 0x3ffff || v[i+1] == v[i+2] || v[i+3] >= 365 || v[i+4] >= 365) return 0;
    for (int j = 1; j < i; j += 5)
      if (v[i] == v[j] && v[i+1] == v[j+1] && v[i+2] == v[j+2] && v[i+3] == v[j+3]) return 0;
  }
  br_fixture_count = 0;
  br_fixture_year = v[0];
  memset(br_fixture_from, 0, sizeof br_fixture_from);
  for (int i = 1; i < n; i += 5) {
    br_fixture_from[v[i+3]] = 1;
    br_fixture_days[br_fixture_count++] = (br_fixture_day){v[i+1], v[i+2], v[i], v[i+3], v[i+4]};
  }
  return br_fixture_count;
}

static int br_club_booked(unsigned char* block, int year, int day, uint32_t self,
                          uint32_t home, uint32_t away)
{
  const unsigned char* bucket = block + CAL_BASE + (size_t)day * CAL_STRIDE;
  unsigned count = *(const uint16_t*)(bucket + CAL_COUNT);
  if (count > CAL_IDCAP) return 1;
  for (unsigned i = 0; i < count; i++) {
    uint32_t id = g_live_id_width == 4 ? ((const uint32_t*)bucket)[i] : ((const uint16_t*)bucket)[i];
    if (id == self || (uint16_t)id == 0xffff) continue;
    const unsigned char* m = ((match_fn)(uintptr_t)(g_base + MATCH_RVA))(block, id);
    if (!m || *(const uint32_t*)m != id || *(const uint16_t*)(m+8) != year) continue;
    uint32_t h = *(const uint32_t*)(m+0x14) >> 14, a = *(const uint32_t*)(m+0x18) >> 14;
    if (home == h || home == a || away == h || away == a) return 1;
  }
  return 0;
}

static int br_national_round_count(uint16_t reg, unsigned clubs)
{
  if ((reg == R_BRA || reg == 163) && clubs == 20) return 38;
  for (int k = 0; k < g_cq.ns; k++) if (reg == g_cq.src[k])
    return clubs == 24 ? 23 : clubs == 14 ? 26 : 0;
  for (int k = 0; k < g_sd.ng; k++) if (reg == g_sd.g[k])
    return clubs == 6 ? 10 : 0;
  return 0;
}

static void br_reserve_league_dates(uint8_t busy[365], const br_league_calendar_t* cal,
                                    unsigned char* rec, int year, uint32_t home, uint32_t away)
{
  if (!rec || *(const uint16_t*)(rec + 0x2fc) != year) return;
  unsigned slots = rec_count(rec);
  if (br_national_round_count(cal->reg, slots) != cal->count) return;
  const uint32_t* list = rec_clubs(rec);
  for (unsigned j = 0; j < slots; j++) {
    uint32_t club = list[j] >> 14;
    if (club != home && club != away) continue;
    for (unsigned d = 0; d < cal->count; d++) busy[cal->day[d]] = 1;
    return;
  }
}

static void br_reserve_national_rounds(uint8_t busy[365], int year, uint32_t home, uint32_t away)
{
  for (unsigned i = 0; i < g_br_cal_count; i++) {
    const br_league_calendar_t* cal = &g_br_cal[i];
    if (cal->count != 10 && cal->count != 23 && cal->count != 26 && cal->count != 38) continue;
    br_reserve_league_dates(busy, cal, get_rec(cal->reg), year, home, away);
  }
}

static int br_group_stage(uint16_t reg, int year, int* latest)
{
  const br_state_pool_t* pool = br_state_pool_for(reg);
  int eligible = pool && year >= pool->starting_year;
  for (int i = 0; i < brreg_count; i++) {
    const brreg_t* cfg = &brreg[i];

    if (cfg->league != reg || cfg->active == BRREG_DIRECT || !brreg_in_year(cfg, year)) continue;
    if (cfg->nphases) *latest = cfg->phases[0].first - 4;
    return 1;
  }
  if (!eligible && year >= brcup.first_season) {
    for (int i = 0; i < brgrid_count; i++) {
      if (brgrid[i].reg != reg || reg == 29 || br_national_round_count(reg, brgrid[i].clubs)) continue;
      return 1;
    }
  }
  return eligible;
}

static int br_group_fixture_day(unsigned char* block, uint16_t reg, int year, int nominal,
                                uint32_t id, uint32_t home, uint32_t away)
{
  int latest = 364;
  const int group = br_group_stage(reg, year, &latest);
  if ((!group && reg != R_BRA) || !brcup_team(home) || !brcup_team(away)) return nominal;
  uint8_t busy[365] = {0};
  brreg_reserve_cup(busy, year, home, away);
  if (group) br_reserve_national_rounds(busy, year, home, away);
  int earliest = *(const uint16_t*)(block + TODAY_OFF);

  const int radius = 4;
  for (int day = nominal - radius - (BR_MIN_MATCH_GAP - 1); day <= nominal + radius + (BR_MIN_MATCH_GAP - 1); day++) {
    if (day >= 0 && day < 365 && !busy[day])
      busy[day] = br_club_booked(block, year, day, id, home, away);
  }
  int day = brreg_nearby_day(busy, nominal, earliest, latest, radius, BR_MIN_MATCH_GAP);

  for (int folga = BR_MIN_MATCH_GAP - 1; day < 0 && folga >= 1; folga--)
    day = brreg_nearby_day(busy, nominal, earliest, latest, radius, folga);
  return day >= 0 ? day : nominal;
}

static unsigned char* br_native_scheduler;
static int br_calendar_dirty = 1;
static const unsigned char BR_SCHED_PROLOGUE[] = {
  0,0,0,0,0, 0, 0,0, 0,0, 0,0, 0,0,0,0
};

static char br_note_booking(void* ctx, uint64_t day, uint64_t id)
{
  if (day < 365) br_calendar_dirty = 1;
  return ((kc_sched_fn)(uintptr_t)br_native_scheduler)(ctx, day, id);
}

static int br_booked_day(const unsigned char* m, int year)
{
  if (!m || *(const uint16_t*)(m+8) != year || m[10] < 1 || m[10] > 12 ||
      m[11] < 1 || m[11] > 31) return -1;
  int day = MONTH0[m[10]-1] + m[11]-1;
  return day < 365 ? day : -1;
}

static uint32_t* br_day_matches(unsigned char* block, int day, uint16_t** count)
{
  unsigned char* bucket = block + CAL_BASE + (size_t)day * CAL_STRIDE;
  *count = (uint16_t*)(bucket + CAL_COUNT);
  return (uint32_t*)bucket;
}

static int br_tie_window(const unsigned char* match, int year, int* first, int* latest)
{
  unsigned char* round = ko_round(*(const uint16_t*)(match+4), match[6]);
  const int slots = ko_slots(round);
  if (slots < 1 || slots > 16) return 0;
  for (int tie = 0; tie < slots; tie++) {
    const uint16_t* legs = (const uint16_t*)(ko_slot(round, tie) + 2);
    const unsigned char* outbound = ko_slot_match(round, tie, 0);
    const unsigned char* inbound = legs[1] == 0xffff ? 0 : ko_slot_match(round, tie, 1);
    if (outbound == match) {
      const int other = br_booked_day(inbound, year);
      if (other < 0) return 0;
      if (*latest > other - BR_MIN_MATCH_GAP) *latest = other - BR_MIN_MATCH_GAP;
      return 1;
    }
    if (inbound == match) {
      const int other = br_booked_day(outbound, year);
      if (other < 0) return 0;
      if (*first < other + BR_MIN_MATCH_GAP) *first = other + BR_MIN_MATCH_GAP;
      return 1;
    }
  }
  return 0;
}

#define LPJ_MAX 8
static struct { uint16_t reg, d1, d2; } g_lpj[LPJ_MAX];
static int g_nlpj = -1;
static void lpj_ler(void)
{
  g_nlpj = 0;
  if (i1_cn_arquivo(L"fl26brasil-lprejanela.off")) {
    logf("fl26brasil: CAL-G28D-1212 -- poko pre-round ties: switched off (fl26brasil-lprejanela.off)");
    return;
  }
  HMODULE me = 0; wchar_t p[MAX_PATH + 32];
  if (!GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                          (LPCWSTR)(void*)lpj_ler, &me) || !GetModuleFileNameW(me, p, MAX_PATH)) return;
  wchar_t* barra = wcsrchr(p, L'\\');
  if (!barra) return;
  wcscpy(barra + 1, L"fl26world.txt");
  FILE* f = _wfopen(p, L"rb");
  if (!f) { logf("fl26brasil: CAL-G28D-1212 -- no fl26world.txt beside the DLL: poko pre-round ties stay put"); return; }
  static char l[8192];
  int inicio = 1;
  while (fgets(l, sizeof l, f)) {
    const int linha = inicio;
    inicio = strchr(l, '\n') != NULL;
    unsigned reg, d1, d2;
    const char* d = strstr(l, " days=");
    if (!linha || strncmp(l, "lpre ", 5) || !strstr(l, " poko=1") || !d || sscanf(l + 5, "%u", &reg) != 1 ||
        sscanf(d + 6, "%u,%u", &d1, &d2) != 2 || !reg || reg >= 1024 || d1 > d2 || d2 > 350 || g_nlpj >= LPJ_MAX) continue;
    g_lpj[g_nlpj].reg = (uint16_t)reg; g_lpj[g_nlpj].d1 = (uint16_t)d1; g_lpj[g_nlpj].d2 = (uint16_t)d2;
    logf("fl26brasil: CAL-G28D-1212 -- poko pre-round %u (days %u,%u): a tie moves within first leg + 3 .. %u", reg, d1, d2, d2 + 7);
    g_nlpj++;
  }
  fclose(f);
}
static int lpre_janela(uint16_t reg, int* latest)
{
  if (g_nlpj < 0) lpj_ler();
  if (reg <= 1024 || (reg >> 10) > 8) return 0;
  for (int i = 0; i < g_nlpj; i++)
    if ((reg & 0x3ff) == g_lpj[i].reg) {
      if (*latest > g_lpj[i].d2 + 7) *latest = g_lpj[i].d2 + 7;
      return 1;
    }
  return 0;
}
static int br_knockout_fixture_window(const unsigned char* match, int year, int* first, int* latest)
{
  const uint16_t reg = *(const uint16_t*)(match+4);
  const uint8_t kind = match[6];
  if (reg == brcup.reg && brcup_active(year)) {
    for (int phase = 0; phase < BRCUP_PHASES; phase++) {
      for (int chunk = 0; chunk < 3 && brcup_kinds[phase][chunk]; chunk++) {
        if (brcup_kinds[phase][chunk] != kind) continue;

        if (phase + 1 < BRCUP_PHASES) {
          int finish = 0;
          for (int j = 0; j < 4; j++) if (brcup.day[phase][j] > finish) finish = brcup.day[phase][j];
          *latest = brcup.day[phase+1][0] - BR_MIN_MATCH_GAP;
          if (*latest < finish) *latest = finish;
        }
        return (phase < 4 || phase > 7 || br_tie_window(match, year, first, latest)) ? 1 : -1;
      }
    }
    return 0;
  }
  if (g_sd.on && reg == g_sd.reg) {
    for (int phase = 0; phase < BR_ROUNDS; phase++) {
      for (int chunk = 0; chunk < 2 && BR_KIND[phase][chunk]; chunk++) {
        if (BR_KIND[phase][chunk] != kind) continue;
        *latest = sd_round_last_day(phase);
        return br_tie_window(match, year, first, latest) ? 1 : -1;
      }
    }
    return 0;
  }
  for (int i = 0; i < brreg_count; i++) {
    const brreg_t* config = &brreg[i];
    if (config->cup != reg || !brreg_in_year(config, year)) continue;
    for (int phase = 0; phase < config->nphases; phase++) {
      const brreg_phase_t* stage = &config->phases[phase];
      const int bronze = kind == BRREG_BRONZE_KIND && (stage->flags & BRREG_BRONZE);
      if (!bronze && kind != brreg_phase_kind(config, phase)) continue;
      const int second = bronze ? stage->bronze_second : stage->second;
      const int finish = second ? second : bronze ? stage->bronze_first : stage->first;

      if (phase + 1 < config->nphases) {
        *latest = config->phases[phase+1].first - BR_MIN_MATCH_GAP;
        if (*latest < finish) *latest = finish;
      }
      if (finish < MONTH0[3] && *latest >= MONTH0[3]) *latest = MONTH0[3] - 1;
      return (!second || br_tie_window(match, year, first, latest)) ? 1 : -1;
    }
  }
#ifdef CHJ_MAX

  {
    int volta = 0;
    if (chcup_janela(reg, kind, year, br_booked_day(match, year), latest, &volta))
      return (!volta || br_tie_window(match, year, first, latest)) ? 1 : -1;
  }
#endif
#ifdef LPJ_MAX
  if (lpre_janela(reg, latest)) return br_tie_window(match, year, first, latest) ? 1 : -1;
#endif
  return 0;
}

static int g28_conmebol(int country) { return country >= 144 && country <= 153; }
static int g28_copa_ou_continental(uint16_t reg)
{
  int ko;
  return gc_of(reg) >= 0 || ccup_of(reg, &ko) >= 0 || european(reg) || afc_reg(reg) || cwc_id(reg);
}
static int g28_ultimo_dia_reg(unsigned char* block, int year, uint16_t reg, uint32_t self, int nominal, int to)
{
  match_fn get_match = (match_fn)(uintptr_t)(g_base + MATCH_RVA);
  for (int d = to > 364 ? 364 : to; d > nominal; d--) {
    uint16_t* count;
    const uint32_t* ids = br_day_matches(block, d, &count);
    if (*count > CAL_IDCAP) continue;
    for (unsigned i = 0; i < *count; i++) {
      if (ids[i] == self || (uint16_t)ids[i] == 0xffff) continue;
      const unsigned char* m = get_match(block, ids[i]);
      if (m && *(const uint32_t*)m == ids[i] && *(const uint16_t*)(m+4) == reg && br_booked_day(m, year) == d) return d;
    }
  }
  return nominal;
}

static void g28_reporta(uint32_t club, int year, int d1, uint16_t r1, int d2, uint16_t r2)
{
  enum { G28C_BITS = 15, G28C_CAP = 3u << (G28C_BITS - 2) };
  static uint64_t vistos[1u << G28C_BITS]; static unsigned n; static int ano = -1, cheio;
  if (ano != year) { memset(vistos, 0, sizeof vistos); n = 0; cheio = 0; ano = year; }
  if (club >= (1u << 18) || d2 < 0 || d2 > 511 || d2 - d1 < 0 || d2 - d1 > 3) return;
  const uint64_t k = (uint64_t)club | (uint64_t)d2 << 18 | (uint64_t)(d2 - d1) << 27 | (uint64_t)r1 << 29 |
                     (uint64_t)r2 << 45 | 1ull << 63;
  unsigned h = (unsigned)((k * 0x9e3779b97f4a7c15ull) >> (64 - G28C_BITS));
  while (vistos[h]) {
    if (vistos[h] == k) return;
    h = (h + 1) & ((1u << G28C_BITS) - 1);
  }
  if (n >= G28C_CAP) {
    if (!cheio) logf("G-28 rest: %u conflicts logged in year %d, the table is full; further conflicts not logged this year", n, year);
    cheio = 1;
    return;
  }
  vistos[h] = k; n++;
  logf("G-28 rest: club %u, year %d: reg %u day %d and reg %u day %d, %d day(s) apart; no date with two free days in either window, kept",
       club, year, r1, d1, r2, d2, d2 - d1);
}

static int g28b_selecao(uint16_t reg) { return nt_reg(reg); }
static int g28b_grade(uint16_t reg)
{
  for (int i = 0; i < brgrid_count; i++) if (brgrid[i].reg == reg) return 1;
  return 0;
}

static int g28d_alta;
static int g28d_on(void)
{
  static int v = -1;
  if (v < 0) {
    v = !i1_cn_arquivo(L"fl26brasil-g28d.off");
    logf("fl26brasil: CAL-G28D-1212 -- a state league round may pass its last round up to the knockout's eve on a 0-1 day "
         "conflict: %s", v ? "on" : "switched off (fl26brasil-g28d.off)");
  }
  return v;
}
static int g28d_limite(uint16_t reg, int year)
{
  int lim = -1;
  for (int i = 0; i < brreg_count; i++) {
    const brreg_t* cfg = &brreg[i];
    if (cfg->league != reg || cfg->active == BRREG_DIRECT || !brreg_in_year(cfg, year)) continue;
    if (!cfg->nphases) return -1;
    const int abre = cfg->phases[0].bronze_first && cfg->phases[0].bronze_first < cfg->phases[0].first ?
                     cfg->phases[0].bronze_first : cfg->phases[0].first;
    if (lim < 0 || abre - 4 < lim) lim = abre - 4;
  }
  return lim;
}

static int br_move_booked_match(unsigned char* block, int year, int today_idx, unsigned char* match,
                                int knockout, int folga)
{
  const int nominal = br_booked_day(match, year);
  if (nominal < today_idx || (match[7] & 0x40)) return 0;
  const uint32_t id = *(uint32_t*)match;
  const uint32_t home = *(uint32_t*)(match+0x14) >> 14, away = *(uint32_t*)(match+0x18) >> 14;
  const uint16_t reg = *(uint16_t*)(match+4);
  int latest = 364, first = today_idx == 0 ? 0 : today_idx + 1;
  if (knockout == 1) {
    if (br_knockout_fixture_window(match, year, &first, &latest) != 1) return 0;
  } else {

    if (!(match[7] & 0x20) || reg == brcup.reg ||
        br_knockout_fixture_window(match, year, &first, &latest) != 0) return 0;
    br_group_stage(reg, year, &latest);
    if (g28_copa_ou_continental(reg)) return 0;
    if (match[6] >= BR_KIND_KO || (knockout == 2 && g28b_grade(reg))) return 0;
    {
      const int fim = g28_ultimo_dia_reg(block, year, reg, id, nominal, nominal + 11);
      const int lim = g28d_alta && g28d_on() ? g28d_limite(reg, year) : -1;
      if (lim > fim) { if (latest > lim) latest = lim; } else if (latest > fim) latest = fim;
    }
  }
  uint16_t* original_count;
  uint32_t* original = br_day_matches(block, nominal, &original_count);
  unsigned slot = 0, old_count = *original_count;
  if (old_count > CAL_IDCAP) return 0;
  while (slot < old_count && original[slot] != id) slot++;
  if (slot == old_count) return 0;

  uint8_t busy[365] = {0};
  const int radius = knockout == 1 ? 21 : 10;
  for (int d = nominal - radius - (BR_MIN_MATCH_GAP - 1); d <= nominal + radius + (BR_MIN_MATCH_GAP - 1); d++) {
    if (d >= 0 && d < 365) busy[d] = br_club_booked(block, year, d, id, home, away);
  }
  if (brreg_day_available(busy, nominal, BR_MIN_MATCH_GAP)) return 0;
  const int target = brreg_nearby_day(busy, nominal, first, latest, radius, folga);
  if (target < 0) return 0;
  uint16_t* target_count;
  uint32_t* destination = br_day_matches(block, target, &target_count);
  if (*target_count >= CAL_IDCAP) return 0;
  const unsigned previous_target = *target_count;
  const uint32_t sentinel = destination[previous_target];
  if (sentinel != 0xffff && sentinel != 0xffffffff) return 0;

  static unsigned char scheduler_ctx[256];
  unsigned char original_date[12];
  memcpy(original_date, match+8, sizeof original_date);
  if (!((kc_sched_fn)(uintptr_t)br_native_scheduler)(scheduler_ctx, target, id) ||
      *target_count != previous_target + 1 || destination[previous_target] != id ||
      br_booked_day(match, year) != target) {
    if (*target_count == previous_target + 1 && destination[previous_target] == id) {
      *target_count = (uint16_t)previous_target;
      destination[previous_target] = sentinel;
    }
    memcpy(match+8, original_date, sizeof original_date);
    return 0;
  }
  memmove(original + slot, original + slot + 1, (old_count - slot - 1) * sizeof *original);
  original[old_count-1] = sentinel;
  *original_count = (uint16_t)(old_count-1);
  logf("Brazil reg %u: match %u (%u v %u) moved from day %d to %d for %s spacing",
       reg, id, home, away, nominal, target, folga >= BR_MIN_MATCH_GAP ? "two-day" : folga == 2 ? "one-day (G-37/CAL-DESCANSO-1012: no date with two)" : "next-day (CAL-1012: same day, no date with one)");
  return 1;
}

static void br_reconcile_rest(unsigned char* block)
{
  static uint32_t last_id[1u << 18];
  static uint16_t last_day[1u << 18];
  static unsigned char* last_block;
  static int last_year = -1;
  const int year = *(const uint16_t*)(block + TODAY_OFF + 8);
  const int today_idx = *(const uint16_t*)(block + TODAY_OFF);
  if (!br_native_scheduler || g_live_id_width != 4 || year < brcup.first_season || today_idx >= 365 ||
      (!br_calendar_dirty && block == last_block && year == last_year)) return;
  br_calendar_dirty = 0;
  last_block = block;
  last_year = year;
  memset(last_day, 0, sizeof last_day);
  const uint32_t manager = *(const uint32_t*)(block + USER_CLUB_OFF) >> 14;
  match_fn get_match = (match_fn)(uintptr_t)(g_base + MATCH_RVA);
  int rebuild = 0;
  for (int day = today_idx ? today_idx - 1 : 0; day < 365; day++) {
    uint16_t* count;
    const uint32_t* ids = br_day_matches(block, day, &count);
    if (*count > CAL_IDCAP) {
      static int said_cap = 0;
      if (said_cap++ < 8) logf("Brazil: recovery days %d -- day %d has %u match ids > %u, not reconciled (CAL-1012)", year, day, (unsigned)*count, (unsigned)CAL_IDCAP);
      continue;
    }
    for (unsigned index = 0; index < *count; index++) {
      const uint32_t id = ids[index];
      if ((uint16_t)id == 0xffff) continue;
      unsigned char* match = get_match(block, id);
      if (br_booked_day(match, year) != day || *(const uint32_t*)match != id) continue;
      const uint32_t handles[] = {*(const uint32_t*)(match+0x14), *(const uint32_t*)(match+0x18)};
      if (!brcup_team(handles[0] >> 14) || !brcup_team(handles[1] >> 14) ||
          g28b_selecao(*(const uint16_t*)(match+4))) continue;
      int moved = 0;
      for (unsigned side = 0; side < 2 && !moved; side++) {
        const uint32_t club = handles[side] >> 14;
        if (!last_day[club] || day - (last_day[club]-1) >= BR_MIN_MATCH_GAP ||
            last_id[club] == id) continue;
        unsigned char* previous = get_match(block, last_id[club]);
        if (!previous || *(uint32_t*)previous != last_id[club] ||
            br_booked_day(previous, year) != last_day[club]-1) continue;

        const int cm = g28_conmebol(team_country(block, handles[side]));
        int moved_previous = 0;

        const int folga_min = last_day[club]-1 == day ? 1 : BR_MIN_MATCH_GAP;
        const int folga_ult = day - (last_day[club]-1) == 1 ? 2 : folga_min;

        g28d_alta = day - (last_day[club]-1) <= 1;
        for (int folga = BR_MIN_MATCH_GAP; folga >= folga_ult && !moved && !moved_previous; folga--) {
          moved = br_move_booked_match(block, year, today_idx, match, cm ? 0 : 2, folga);
          moved_previous = !moved && br_move_booked_match(block, year, today_idx, previous, cm ? 0 : 2, folga);
          if (!moved && !moved_previous && cm) {
            moved = br_move_booked_match(block, year, today_idx, match, 1, folga);
            moved_previous = !moved && br_move_booked_match(block, year, today_idx, previous, 1, folga);
          }
        }
        g28d_alta = 0;
        if (!moved && !moved_previous)
          g28_reporta(club, year, last_day[club]-1, *(const uint16_t*)(previous+4), day, *(const uint16_t*)(match+4));
        if (moved) {
          rebuild |= (handles[0] >> 14) == manager || (handles[1] >> 14) == manager;
          index--;
        } else if (moved_previous) {
          rebuild |= (*(uint32_t*)(previous+0x14) >> 14) == manager ||
                     (*(uint32_t*)(previous+0x18) >> 14) == manager;
          if (last_day[club]-1 == day) index--;
        }
      }
      if (!moved) for (unsigned side = 0; side < 2; side++) {
        uint32_t club = handles[side] >> 14;
        last_day[club] = (uint16_t)(day+1);
        last_id[club] = id;
      }
    }
  }
  if (rebuild) sched_rebuild("Brazil football club recovery days");
}

static const unsigned char* br_match_exact(unsigned char* block, uint64_t id)
{
  static uint32_t off, cap; static int tried;
  if (!tried) {
    tried = 1;
    HMODULE h = GetModuleHandleA("fl26match.dll");
    void (*st)(uint32_t*) = h ? (void (*)(uint32_t*))(uintptr_t)GetProcAddress(h, "fl26_match_stats") : 0;
    uint32_t s[16] = {0};
    if (st) { st(s); if (s[3] == 0xffffffffu) { off = s[0]; cap = s[1]; } }
  }
  if (!off || id >= cap || (id & 0xffff) == 0xffff) return ((match_fn)(uintptr_t)(g_base + MATCH_RVA))(block, id);
  const unsigned char* m = block + off + id * 0x254;
  return *(const uint32_t*)m == (uint32_t)id ? m : ((match_fn)(uintptr_t)(g_base + MATCH_RVA))(block, id);
}
static char br_schedule_fixture(void* ctx, uint64_t day, uint64_t id)
{
  if (day < 365) {
    unsigned char* block = orc_blk();
    if (block) {
      int year = *(const uint16_t*)(block + TODAY_OFF + 8);
      const unsigned char* match = br_match_exact(block, id);
      if (match && *(const uint32_t*)match == id) {
        uint16_t reg = *(const uint16_t*)(match + 4);
        uint32_t home = *(const uint32_t*)(match + 0x14) >> 14;
        uint32_t away = *(const uint32_t*)(match + 0x18) >> 14;
        if (br_fixture_from[day] && year == br_fixture_year) for (int i = 0; i < br_fixture_count; i++) {
          const br_fixture_day* f = br_fixture_days + i;
          if (f->reg == reg && f->from == day && f->home == home && f->away == away) {
            day = f->to;
            break;
          }
        }
        day = sro_dia_partida(reg,year,home,away,(unsigned)day);
        day = br_group_fixture_day(block, reg, year, (int)day, (uint32_t)id, home, away);
      }
    }
  }

  return ((kc_sched_fn)(uintptr_t)(g_base + KC_SCHED_RVA))(ctx, day, id);
}

static int brazil_layer_triggers(uint64_t base)
{

  uintptr_t* buttons = (uintptr_t*)(uintptr_t)(base + 0x26862e0);
  if (buttons[17] != base + 0xe46b50 || buttons[0] != base + 0xaf6ac0 || buttons[1] != base + 0xaf6b40 ||
      buttons[2] != base + 0x1794410 || buttons[3] != base + 0x1794410) return 2;
  DWORD saved;
  if (!VirtualProtect(buttons + 2, 16 * sizeof *buttons, PAGE_READWRITE, &saved)) return 4;
  buttons[2] = (uintptr_t)br_stand_l2;
  buttons[3] = (uintptr_t)br_stand_r2;
  buttons[17] = (uintptr_t)br_stand_query;
  DWORD ignored;
  VirtualProtect(buttons + 2, 16 * sizeof *buttons, saved, &ignored);
  return 0;
}

static void br_results_rounds(uint64_t phase, void* out)
{
  g_kcpg.on = 0;
  if (g_cp >= CP_BR_BASE && (uint16_t)phase == cp_main(g_cp) && out && kcpg_build(out)) return;

  int rt = out ? br_cp_of((uint16_t)phase) : -1;
  if (br_rodadas_local(rt)) {
    uint16_t rg[KCPG_MAX]; uint8_t kd[KCPG_MAX], rd[KCPG_MAX];
    int n = cp_entries(rt, 0, rg, kd, rd, KCPG_MAX), nativo = 0;
    for (int i = 0; i < n; i++) nativo |= kd[i] < 0x36;
    if (n > 0 && !nativo) {
      g_cp = rt;
      if (kcpg_build(out)) return;
    }
  }

  __attribute__((musttail)) return ((libq_tlist_fn)(uintptr_t)(g_base + LIBQ_TLIST_RVA))(phase, out);
}

static unsigned char* br_native_results_page;
static void br_results_pages(void* page)
{
  libq_kobuild_fn build = (libq_kobuild_fn)(uintptr_t)br_native_results_page;
  int previous_record = br_results_record, previous_count = br_results_count;
  br_results_record = 0;
  br_results_count = 0;
  build(page);
  int count = br_results_count;
  for (int i = 1; i < count; i++) {
    br_results_record = i;
    build(page);
  }
  br_results_record = previous_record;
  br_results_count = previous_count;
}

#include "brasil_resultados.h"
#include "brasil_painel.h"

static void br_quadrangular_title(void* self, uint16_t reg)
{
  if (!g_cql_on || (reg != g_cql[0] && reg != g_cql[1])) return;
  void* header = ((uiroot_fn)(uintptr_t)(g_base + 0xe3d790))(self);
  char title[64];
  snprintf(title, sizeof title, "Série C - %s", lpn_name(reg));
  br_panel_text(mp_child(header, "compeName"), title);
}

static int br_group_advances(const brreg_t* cfg,unsigned group,unsigned rank)
{
  if (!cfg || group>=cfg->ngroups || !rank || rank>cfg->group_sizes[group]) return 0;
  unsigned seat=(group<<8)|rank;
  for (int stage=0;stage<cfg->nphases;stage++)
    for (unsigned tie=0;tie<cfg->phases[stage].count;tie++)
      for (unsigned side=0;side<2;side++)
        if (cfg->phases[stage].ref[tie][side]==seat ||
            (!stage && (cfg->phases[0].ref[tie][side]&0xff00u)==BRREG_GROUP_TOP_FOUR && rank<=4)) return 1;
  return 0;
}

static void br_compact_stakes(void* list,uint16_t reg,unsigned group,const br_screen_row* rows,unsigned count)
{
  if (!rows) return;
  for (unsigned i=0;i<count;i++) {
    const br_screen_row* row=rows+i;
    if (row->rank<1 || row->rank>48) continue;
    int zone=br_group_config ? -1 : brazil_zone(reg,(unsigned)row->rank-1);
    if (br_group_advances(br_group_config,group,(unsigned)row->rank)) zone=ZONE_PO;
    void* widget=((uichild_fn)(uintptr_t)(g_base+UICHILD_RVA))(list,i);
    zone_paint(widget,reg,(unsigned)row->rank-1,zone);
    zone_cell_paint(widget,"flZoneLower",reg,(unsigned)row->rank-1,zone);
  }
}

static uint64_t br_results_header(void* screen)
{
  uint64_t result = ((uint64_t(*)(void*))(uintptr_t)(g_base + 0xca2940))(screen);
  unsigned char* page = ((unsigned char*(*)(void*))(uintptr_t)(g_base + 0xca1ed0))(screen);
  if (!page) return result;
  const uint32_t* first = *(const uint32_t**)(page+8);
  const uint32_t* end = *(const uint32_t**)(page+16);
  if (!first || end <= first || (size_t)(end-first) < 2) return result;
  uint16_t match_id = (uint16_t)first[1];
  unsigned char* match = ko_match(match_id);

  if (match && ca_propria(*(uint16_t*)(match+4))) {
    const unsigned char* cup = get_rec(CA_CUP);
    unsigned char* hdr = *(unsigned char**)(uintptr_t)(g_base + 0x36f9a98);
    if (cup && hdr) {
      const char* nome = (const char*)cup + 2;
      ((sassign_fn)(uintptr_t)(g_base + STRASSIGN_RVA))(hdr + 0x20, nome, strlen(nome));
      hdr[0x41] = 1;
      static int dito;
      if (dito++ < 4) logf("fl26swiss: HOM-01-29 -- results header of reg %u: %s", (unsigned)*(uint16_t*)(match+4), nome);
    }
  }
  if (!g_sd.on) return result;
  if (!match || *(uint16_t*)(match+4) != g_sd.reg) return result;
  static const char* names[BR_ROUNDS] = {"2ª fase", "3ª fase", "Oitavas de final", "Quartas de final",
                                         "Repescagem", "Semifinais", "Final"};
  for (int r = 0; r < BR_ROUNDS; r++) {
    for (int k = 0; k < 2 && BR_KIND[r][k]; k++) {
      unsigned char* round = ko_round(g_sd.reg, BR_KIND[r][k]);
      int count = ko_slots(round);
      for (int i = 0; i < count && i < 16; i++) {
        const uint16_t* legs = (const uint16_t*)(ko_slot(round,i)+2);
        if (legs[0] != match_id && legs[1] != match_id) continue;
        void* root = ((uiroot_fn)(uintptr_t)(g_base + UIROOT_RVA))(screen);
        void* label = mp_child(root, "headline");
        if (label) ((void(*)(void*,const char*))(uintptr_t)(g_base + 0xe54990))(label, names[r]);
        br_panel_text(mp_child(root, "compeName"), names[r]);
        static unsigned shown;
        if (shown++ < 18) logf("Brazil: results page %u, match %u, round %s", *(unsigned*)((char*)screen+0xa8)+1, match_id,names[r]);
        return result;
      }
    }
  }
  return result;
}

#include "brasil_afc_layer.h"

static unsigned char* br_draw_next;
static unsigned char* br_afc_add_next;

static br_afc_table_fn br_afc_official_table;
static br_afc_winner_fn br_afc_official_winner;

static int br_afc_read_table(uint16_t rid, int age, uint32_t* out, int cap)
{
  int n = fl26_swiss_kept_table(rid, age, out, cap);
  return n || !br_afc_official_table ? n : br_afc_official_table(rid, age, out, cap);
}

static uint32_t br_afc_read_winner(uint16_t rid, int age)
{
  uint32_t winner = fl26_swiss_kept_winner(rid, age);
  return winner || !br_afc_official_winner ? winner : br_afc_official_winner(rid, age);
}

__declspec(dllexport) void fl26_brasil_afc_close(const uint16_t* closing, int count)
{
  if (!br_afc_add_next || !br_draw_next || !closing || count <= 0) return;
  int day = today(), absolute = abs_day();
  if (day < 0 || absolute < 0) return;
  int kept = 0;
  for (int i = 0; i < count; i++) {
    uint16_t rid = closing[i];
    if (rid == 52 || rid == 120 || rid == 162) {
      if (season_played(rid) && keep_final(rid, day, absolute) > 0) {
        logf("Brazil: retained AFC domestic final table, regulation %u", (unsigned)rid);
        kept++;
      }
    } else if (rid == 55 || rid == 127 || rid == 164) {
      uint32_t winner = closing_playoff_winner(rid, 90);
      if (!winner) continue;
      cupwin_t* cup = cupwin_of(rid);
      if (cup && cup->day == absolute && same_club(cup->club, winner)) continue;
      if (!cup && g_ncupwin < CUPWIN_MAX) { cup = &g_cupwin[g_ncupwin++]; cup->reg = rid; }
      if (cup) { cup->day = absolute; cup->club = winner; kept++; }
    }
  }
  if (kept) state_store();
}

static void br_afc_group_add(void* rec, uint64_t club)
{
  if (rec && (rec_id(rec) & 0x3ff) == 9 && rec_id(rec) != 9 && (rec_id(rec) >> 10) <= 8) {
    unsigned before_n = rec_count(rec);
    uint32_t want = (uint32_t)club;
    ((rec_fn)(uintptr_t)br_afc_add_next)(rec, club);
    unsigned char* parent = get_rec(9);
    if (parent && rec_count(parent) == 32 && rec_count(rec) == before_n + 1 && before_n < 4 &&
        (want >> 14) && has_club(rec_clubs(parent), 32, want)) {
      uint32_t* dst = rec_clubs(rec);
      if (!same_club(dst[before_n], want) && !has_club(dst, before_n, want)) {
        logf("Brazil: Libertadores group %u add_club preserved parent club %08x (blocked remap to %08x)",
             (unsigned)rec_id(rec), want, dst[before_n]);
        dst[before_n] = want;
      }
    }
    return;
  }
  if (rec && (rec_id(rec) & 0x3ff) == BR_AFC_REG && rec_id(rec) != BR_AFC_REG) {
    unsigned n = rec_count(rec);
    if (n <= 48) {
      uint32_t next = br_afc_group_replacement(rec_id(rec), (uint32_t)club, abs_day(),
                                               rec_clubs(rec), n);
      if (next) club = (club & ~0xffffffffull) | next;
    }
  }
  ((rec_fn)(uintptr_t)br_afc_add_next)(rec, club);
}

static char br_draw_field(uint64_t reg, u32vec* field, uint64_t flags)
{
  setclr_fn next = (setclr_fn)(uintptr_t)br_draw_next;
  uint16_t rid = (uint16_t)reg;
  if (i1_cwc_fora_do_ciclo(rid)) return 1;
  if (rid == CWC_REG && cx_campo_pronto()) {
    uint32_t none[1] = { 0 };
    u32vec v = { none, none, none };
    char r = next(reg, &v, flags);
    cx_campo_fim();
    return r;
  }
  if (seasonpass_foreign(rid, field, (uintptr_t)__builtin_return_address(0))) {
    uint32_t none[1] = { 0 };
    u32vec v = { none, none, none };
    return next(reg, &v, flags);
  }
  if ((rid & 0x3ff) == 9 && rid != 9 && (rid >> 10) <= 8 &&
      field && field->b && field->e - field->b == 4) {
    fe_lib9_group(field->b, 4);
    uint32_t orig[4];
    memcpy(orig, field->b, sizeof orig);
    unsigned char* parent = get_rec(9);
    int valid_parent = parent && rec_count(parent) == 32;
    if (valid_parent) {
      const uint32_t* pclubs = rec_clubs(parent);
      for (int i = 0; i < 4 && valid_parent; i++) {
        if (!(orig[i] >> 14) || !has_club(pclubs, 32, orig[i])) valid_parent = 0;
        for (int j = 0; j < i && valid_parent; j++)
          if (same_club(orig[i], orig[j])) valid_parent = 0;
      }
    }
    char result = next(reg, field, flags);
    if (valid_parent) {
      unsigned char* child = get_rec(rid);
      if (child && rec_count(child) == 4) {
        uint32_t* stored = rec_clubs(child);
        for (int i = 0; i < 4; i++) {
          if (!same_club(stored[i], orig[i])) {
            logf("Brazil: Libertadores group %u preserved parent-verified club %08x (blocked remap %08x)",
                 (unsigned)rid, orig[i], stored[i]);
            stored[i] = orig[i];
          }
          if (!same_club(field->b[i], orig[i])) field->b[i] = orig[i];
        }
      }
    }
    return result;
  }
  if (rid == FE_LIBGROUP && field && field->b && field->e > field->b && field->e - field->b <= 64) {
    uint32_t nat[64]; size_t nn = (size_t)(field->e - field->b);
    memcpy(nat, field->b, nn * sizeof *nat);
    char result = next(reg, field, flags);
    unsigned char* stored = fe_lib9_stored(nat, nn) ? get_rec(FE_LIBGROUP) : 0;
    if (stored && rec_count(stored) == (uint32_t)(field->e - field->b))
      memcpy(field->b, rec_clubs(stored), rec_count(stored) * sizeof *field->b);
    return result;
  }
  if (rid == FE_SULA && field && field->b && field->e > field->b) {
    fe_t* f = fe_on(FE_SULA);
    if (f) fe_cup_list(f, field->b, (unsigned)(field->e - field->b));
  }
  if ((rid & 0x3ff) != BR_AFC_REG || !field || !field->b || field->e < field->b)
    return next(reg, field, flags);

  size_t count = (size_t)(field->e - field->b);
  if (rid != BR_AFC_REG) {
    if (count <= 4) {
      for (size_t i = 0; i < count; i++) {
        uint32_t replacement = br_afc_group_replacement(rid, field->b[i], abs_day(), field->b, count);
        if (replacement) field->b[i] = replacement;
      }
    }
    return next(reg, field, flags);
  }
  if (count != BR_AFC_SIZE) return next(reg, field, flags);

  uint32_t input[BR_AFC_SIZE];
  memcpy(input, field->b, sizeof input);
  uintptr_t caller = (uintptr_t)__builtin_return_address(0);
  void* block = orc_blk();
  if (br_afc_add_next) br_afc_prepare(block, field->b, abs_day());
  char result = next(reg, field, flags);
  unsigned char* record = get_rec(BR_AFC_REG);
  if (record && rec_count(record) == BR_AFC_SIZE) {
    const uint32_t* output = rec_clubs(record);
    if (block) br_afc_reconcile(block, output);
    for (unsigned i = 0; i < BR_AFC_SIZE; i++)
      logf("Brazil: AFC entry %u, caller %llx, incoming %08x, registered %08x",
           i + 1, (unsigned long long)caller, input[i], output[i]);
  } else {
    br_afc_nswaps = 0;
  }
  return result;
}

typedef struct { uint16_t *b, *e, *c; } br_u16vec;
static void br_u16vec_free(br_u16vec* v)
{
  int tag = 2;
  if (v->b) ((void (*)(int*, void*))(uintptr_t)(g_base + 0x3fb5b0))(&tag, v->b);
}
static uint16_t br_league_page_reg(uint32_t comp, int use_selected)
{
  static const unsigned char movsd[4] = { 0, 0, 0, 0 };
  const unsigned char* l1 = (const unsigned char*)(uintptr_t)(g_base + 0xaed39c);
  const unsigned char* l2 = (const unsigned char*)(uintptr_t)(g_base + 0xaed3a9);
  if (memcmp(l1, movsd, 4) || l2[0] != 0 /* offline */ || l2[1] != 0 /* offline */) return 0xffff;
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  if (!blk) return 0xffff;
  uint16_t sel = use_selected ? *(uint16_t*)(blk + *(const int32_t*)(l1 + 4) + 4) : 0xffff;
  uint32_t x = *(uint32_t*)(blk + *(const int32_t*)(l2 + 2));
  uint16_t reg = (uint16_t)((uint64_t (*)(uint64_t, uint64_t))(uintptr_t)(g_base + 0x26da410))(comp, x);
  if (reg == 0xffff) reg = sel;
  if (reg == 0xffff) {
    br_u16vec v = {0};
    ((void (*)(uint64_t, br_u16vec*, uint64_t))(uintptr_t)(g_base + 0x150b860))(comp, &v, 0);
    for (uint16_t* p = v.b; p && p < v.e; p++) reg = *p;
    br_u16vec_free(&v);
  }
  uint32_t one = 1, mode = 0;
  void* m = ((void* (*)(uint32_t*))(uintptr_t)(g_base + 0x15765e0))(&mode);
  if ((char)((uint64_t (*)(uint32_t*, void*))(uintptr_t)(g_base + 0x1576950))(&one, m) &&
      (char)((uint64_t (*)(uint64_t))(uintptr_t)(g_base + 0x14cf750))(reg)) {
    uint32_t c = (uint32_t)((uint64_t (*)(uint64_t))(uintptr_t)(g_base + 0x15415f0))(reg);
    br_u16vec v = {0};
    ((void (*)(uint64_t, br_u16vec*))(uintptr_t)(g_base + 0x14ce270))(c, &v);
    for (uint16_t* p = v.b; p && p < v.e; p++)
      if ((uint32_t)((uint64_t (*)(uint64_t))(uintptr_t)(g_base + 0x1543910))(*p) == 0xb) { reg = *p; break; }
    br_u16vec_free(&v);
  }
  return reg;
}
static unsigned br_table_rows(uint16_t reg)
{
  unsigned char* t = reg != 0xffff ? ((table_fn)(uintptr_t)(g_base + TABLE_RVA))(reg) : 0;
  return t ? *(uint32_t*)(t + 0x3c0) : 0;
}

static int br_comp_has_table(uint32_t comp)
{
  br_u16vec v = {0};
  int yes = 0;
  ((void (*)(uint64_t, br_u16vec*, uint64_t))(uintptr_t)(g_base + 0x150b860))(comp, &v, 0);
  for (uint16_t* p = v.b; p && p < v.e && !yes; p++) yes = br_table_rows(*p) > 0;
  br_u16vec_free(&v);
  return yes;
}

static int br_groups_screen_has_groups(uint32_t comp)
{
  const brreg_t* cfg = br_comp_groups(comp);
  if (cfg && br_make_group_view(cfg)) return 1;
  uint16_t rg[72];
  if (lph_live_groups(comp, rg, 72) > 1) return 1;
  br_u16vec v = {0};
  int c = (int)comp;
  ((void (*)(br_u16vec*, int*, uint64_t, uint64_t))(uintptr_t)(g_base + PGLIST_RVA))(&v, &c, 2, 0);
  int n = v.b ? (int)(v.e - v.b) : 0;
  br_u16vec_free(&v);
  return n > 0;
}
static void br_grey_dead(ci_vec_t* menu, uint32_t comp)
{
  static int said = 0;

  int lph = menu == g_lph_vec && g_lph_comp == comp && (int)(menu->e - menu->b) == g_lph_n;
  for (ci_item_t* it = menu->b; it && it < menu->e; it++) {

    if (!it->en && it == menu->b && it->type == 1 && br_liga_hospedeira(comp) != 0xffff) {
      it->en = 1;
      if (said++ < 24) logf("Brazil: Classificação of competition %u lit -- the league %u has a table", comp,
                            (unsigned)br_liga_hospedeira(comp));
      continue;
    }
    if (!it->en) continue;
    int k = (int)(it - menu->b);
    if (lph && k < 32 && g_lph_sreg[k] != 0xffff) continue;
    if (it->type == 1) {
      uint16_t page = br_league_page_reg(comp, 1);
      if (page == 0xffff || br_table_rows(page) || br_comp_has_table(comp)) continue;
      it->en = 0;
      if (said++ < 24) logf("Brazil: Classificação of competition %u greyed -- no table this season (league page would show %u)",
                            comp, (unsigned)page);
    } else if (it->type == 2 && !br_groups_screen_has_groups(comp)) {
      it->en = 0;
      if (said++ < 24) logf("Brazil: group standings of competition %u greyed -- no group list this season", comp);
    }
  }
}

unsigned char* br_league_page_table(uint64_t reg, unsigned char* self);
__asm__(".globl br_league_page_thunk\nbr_league_page_thunk:\n  movq %rdi, %rdx\n  jmp br_league_page_table\n");
void br_league_page_thunk(void);
static table_fn br_lp_prev;
static int br_lp_live;
unsigned char* br_league_page_table(uint64_t reg, unsigned char* self)
{
  table_fn table = br_lp_prev ? br_lp_prev : (table_fn)(uintptr_t)(g_base + TABLE_RVA);
  {
    uint16_t fase = self ? lph_fase_pagina((uint16_t)reg) : 0xffff;
    if (fase != 0xffff) {
      static int said_f = 0;
      if (said_f++ < 12) logf("fl26swiss: lphase -- league page of %u shows the phase picked, %u", (unsigned)(uint16_t)reg, (unsigned)fase);
      *(uint16_t*)(self + 0xa8) = fase;
      return table(fase);
    }
  }
  unsigned char* t = table(reg);
  if ((t && *(uint32_t*)(t + 0x3c0)) || !self || (uint16_t)reg == 0xffff) return t;
  unsigned char* rec = get_rec((uint16_t)reg);
  if (!rec) return t;
  uint32_t comp = *(uint32_t*)(rec + 0x80);
  br_u16vec v = {0};
  uint16_t alt = br_liga_hospedeira(comp);
  if (alt == 0xffff) ((void (*)(uint64_t, br_u16vec*, uint64_t))(uintptr_t)(g_base + 0x150b860))(comp, &v, 0);
  for (uint16_t* p = v.b; p && p < v.e && alt == 0xffff; p++) if (br_table_rows(*p)) alt = *p;
  br_u16vec_free(&v);
  if (alt == 0xffff) return t;
  static int said = 0;
  if (said++ < 16) logf("Brazil: standings of competition %u -- regulation %u has no table, %u shown", comp,
                        (unsigned)(uint16_t)reg, (unsigned)alt);
  *(uint16_t*)(self + 0xa8) = alt;
  return table(alt);
}

static void br_lit_league(ci_vec_t* menu, uint32_t comp)
{
  static int said = 0;
  if (!br_lp_live) return;
  int lph = menu == g_lph_vec && g_lph_comp == comp && (int)(menu->e - menu->b) == g_lph_n;
  for (ci_item_t* it = menu->b; it && it < menu->e; it++) {
    int k = (int)(it - menu->b);
    if (it->en || it->type != 1 || (lph && k < 32 && g_lph_sreg[k] != 0xffff)) continue;
    uint16_t page = br_league_page_reg(comp, 1);
    if (page == 0xffff || (!br_table_rows(page) && !br_comp_has_table(comp))) continue;
    it->en = 1;
    if (said++ < 24) logf("Brazil: Classificação of competition %u enabled -- the game greys it on its last league phase's "
                          "empty table; the league page (%u) has one", comp, (unsigned)page);
  }
}

const char* br_league_title_name(void* rec, unsigned char* self);
__asm__(".globl br_league_title_thunk\nbr_league_title_thunk:\n  movq %rdi, %rdx\n  jmp br_league_title_name\n");
void br_league_title_thunk(void);
const char* br_league_title_name(void* rec, unsigned char* self)
{
  typedef const char* (*recname_fn)(void*);
  recname_fn name = (recname_fn)(uintptr_t)(g_base + 0x14c98b0);
  uint16_t reg = self ? *(uint16_t*)(self + 0xa8) : 0xffff;
  if (reg == 0xffff || lph_fase_espia(reg) != 0xffff) return name(rec);
  table_fn table = br_lp_prev ? br_lp_prev : (table_fn)(uintptr_t)(g_base + TABLE_RVA);
  unsigned char* t = table(reg);
  if (t && *(uint32_t*)(t + 0x3c0)) return name(rec);
  unsigned char* r0 = get_rec(reg);
  if (!r0) return name(rec);
  br_u16vec v = {0};
  uint16_t alt = br_liga_hospedeira(*(uint32_t*)(r0 + 0x80));
  if (alt == 0xffff) ((void (*)(uint64_t, br_u16vec*, uint64_t))(uintptr_t)(g_base + 0x150b860))(*(uint32_t*)(r0 + 0x80), &v, 0);
  for (uint16_t* p = v.b; p && p < v.e && alt == 0xffff; p++) if (br_table_rows(*p)) alt = *p;
  br_u16vec_free(&v);
  unsigned char* ra = alt != 0xffff ? get_rec(alt) : 0;
  if (!ra) return name(rec);
  static int said = 0;
  if (said++ < 12) logf("Brazil: standings title of regulation %u -- named after regulation %u, the one with the table", (unsigned)reg, (unsigned)alt);
  return name(ra);
}

#ifdef HOM0133_SONDA

static void br_sonda(const char* fmt, ...)
{
  FILE* f = fopen(HOM0133_SONDA, "a"); if (!f) return;
  va_list ap; va_start(ap, fmt); vfprintf(f, fmt, ap); va_end(ap); fclose(f);
}
static const brreg_t* br_comp_groups(uint32_t comp);
static unsigned char* br_native_comp_menu;
static uint16_t g_sonda_jogos[65536];
static void br_sonda_lista(uint32_t comp, uint64_t kind, br_u16vec* v)
{
  int c = (int)comp;
  ((void (*)(br_u16vec*, int*, uint64_t, uint64_t))(uintptr_t)(g_base + 0x1542300))(v, &c, kind, 0);
}
void br_varredura(uint64_t flags)
{
  static int feito_ano = -1;
  int ano = orc_cal_year();
  if (ano == feito_ano) return;
  feito_ano = ano;
  memset(g_sonda_jogos, 0, sizeof g_sonda_jogos);
  uint32_t cap = 0; unsigned char* mt = br_matches(&cap);
  for (uint32_t i = 0; mt && i < cap; i++) {
    const unsigned char* m = mt + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m == 0xffff || *(const uint16_t*)(m + 8) != (uint16_t)ano) continue;
    uint16_t r = *(const uint16_t*)(m + 4);
    if (g_sonda_jogos[r] < 65535) g_sonda_jogos[r]++;
  }
  br_sonda("#ano %d flags %llx\nano\tcomp\tnome\titem\ttipo\tativo\tfases\tjogos_fases\tpagina_liga\tlinhas_liga\ttabela_em_alguma_fase"
           "\tgrupos\tlinhas_grupos\tmata_mata\tjogos_mata_mata\tnossos_grupos\ttela_grupos_tem_lista\tantes\tdepois\n", ano, (unsigned long long)flags);
  for (uint32_t comp = 0; comp < 4096; comp++) {
    br_u16vec ph = {0};
    ((void (*)(uint64_t, br_u16vec*, uint64_t))(uintptr_t)(g_base + 0x150b860))(comp, &ph, 0);
    unsigned n = ph.b ? (unsigned)(ph.e - ph.b) : 0, jf = 0;
    for (unsigned k = 0; k < n; k++) jf += g_sonda_jogos[ph.b[k]];
    uint16_t first = n ? ph.b[0] : 0xffff;
    br_u16vec_free(&ph);
    if (!n) continue;
    uint16_t page = br_league_page_reg(comp, 0);
    unsigned rows = br_table_rows(page);
    int any = br_comp_has_table(comp), ours = br_comp_groups(comp) != 0;
    br_u16vec g = {0}, k3 = {0};
    br_sonda_lista(comp, 2, &g); br_sonda_lista(comp, 3, &k3);
    unsigned ng = g.b ? (unsigned)(g.e - g.b) : 0, rg = 0, nk = k3.b ? (unsigned)(k3.e - k3.b) : 0, jk = 0;
    for (unsigned k = 0; k < ng; k++) rg += br_table_rows(g.b[k]);
    for (unsigned k = 0; k < nk; k++) jk += g_sonda_jogos[k3.b[k]];
    br_u16vec_free(&g); br_u16vec_free(&k3);
    unsigned char* rec = get_rec(first);
    char nome[64]; snprintf(nome, sizeof nome, "%.48s", rec ? (const char*)rec + 2 : "?");
    for (char* q = nome; *q; q++) if (*q == '\t' || *q == '\n') *q = ' ';
    ci_vec_t menu = {0};
    uint32_t c = comp;
    ((cimenu_fn)(uintptr_t)br_native_comp_menu)(&menu, &c, flags);
    int gs = br_groups_screen_has_groups(comp);
    for (ci_item_t* it = menu.b; it && it < menu.e; it++) {
      const char *antes = "ok", *depois = "ok";
      if (!it->en) antes = depois = "inativo (jogo)";
      else if (it->type == 1 && page != 0xffff && !rows) {
        antes = "TRAVA (tela de liga sem tabela)";
        depois = any ? "tabela de outra fase" : "cinza";
      } else if (it->type == 2 && !gs) { antes = "QUEDA (grupos sem lista)"; depois = "cinza"; }
      br_sonda("%d\t%u\t%s\t%.15s\t%u\t%u\t%u\t%u\t%u\t%u\t%d\t%u\t%u\t%u\t%u\t%d\t%d\t%s\t%s\n", ano, comp, nome,
               it->cap < 16 ? it->buf : "(heap)", it->type, it->en, n, jf, (unsigned)page, rows, any, ng, rg, nk, jk, ours,
               gs, antes, depois);
    }
    if (!menu.b || menu.b == menu.e) br_sonda("%d\t%u\t%s\t(sem menu)\t-\t-\t%u\t%u\t%u\t%u\t%d\t%u\t%u\t%u\t%u\t%d\n", ano, comp,
                                             nome, n, jf, (unsigned)page, rows, any, ng, rg, nk, jk, ours);

  }
  br_sonda("#fim %d\n", ano);
}
void br_sonda_menu(ci_vec_t* menu, uint32_t comp)
{
  br_sonda("MENU %d comp %u pagina_liga(sel) %u:", orc_cal_year(), comp, (unsigned)br_league_page_reg(comp, 1));
  for (ci_item_t* it = menu->b; it < menu->e; it++)
    br_sonda(" [%u en%u %.15s]", it->type, it->en, it->cap < 16 ? it->buf : "(heap)");
  br_sonda("\n");
}
#endif
static unsigned char* br_native_comp_menu;
static uint32_t g_br_std_comp;
static uint64_t br_group_menu(ci_vec_t* menu,uint32_t* comp,uint64_t flags)
{
  uint64_t result=((cimenu_fn)(uintptr_t)br_native_comp_menu)(menu,comp,flags);
  if (comp) lph_fase_menu(*comp);
  if (!comp || !menu || !menu->b || menu->e<=menu->b) return result;
#ifdef HOM0133_SONDA
  br_varredura(flags); br_sonda_menu(menu,*comp);
#endif
  const brreg_t* cfg=br_comp_groups(*comp);
  g_br_std_comp=0;
  if (cfg && menu->b[0].cap==15 && !br_fase_secundaria(cfg->league) && br_make_group_view(cfg)) {
    g_br_std_comp=*comp;
    ci_item_t* item=menu->b;
    item->type=2; item->en=1; item->size=9;
    memcpy(item->buf,"standings",10);
    logf("Brazil: group standings enabled for competition %u, regulation %u",*comp,cfg->league);
  }

  if (!g_in_cimenu2 && g_tramp_txtget && cp_of_comp(*comp) != 0) {
    g_kc_menu_live = 0;
    lph_unswap("menu built (by competition)");
    g_lph_vec = 0; g_lph_pick = -1; g_lph_std = 0xffff; g_lph_menu_reg = 0xffff;
    int ok = lph_menu(menu, *comp);
    static int said = 0;
    if (said++ < 8) logf("fl26swiss: lphase -- menu of comp %u (by competition): %s", *comp, ok ? "ours" : "not ours");
  }
  if (cfg && cfg!=&trfa_menu && cfg!=&ofib_menu && cfg!=&cperu_menu && cfg!=&asc_ec_menu && cfg!=&apf_nb_menu && cfg!=&pa_menu) br_stats_menu(menu, cfg->league);
  if (!g_br_std_comp) { br_lit_league(menu,*comp); br_grey_dead(menu,*comp); }
  return result;
}

static table_fn br_native_comp_table;
static unsigned char* br_group_table(uint64_t reg)
{
  unsigned char* native=br_native_comp_table(reg);

  static unsigned char empty[0x3c4];
  return !native && br_group_config && br_group_config->league==(uint16_t)reg ? empty : native;
}

static void* br_screen_entry(const char* name)
{
  typedef void* (*entry_fn)(const char*);
  entry_fn native = (entry_fn)(uintptr_t)(g_base + 0xe9fce0);
  static const unsigned char movsd[4] = { 0, 0, 0, 0 };
  const unsigned char* load = (const unsigned char*)(uintptr_t)(g_base + 0xaed39c);
  if (!g_br_std_comp || !name || strcmp(name, "Common/CmnStandingsLeagueMenu") || memcmp(load, movsd, 4)) return native(name);
  unsigned char* o = (unsigned char*)((owner_fn)(uintptr_t)(g_base + OWNER_RVA))();
  unsigned char* blk = o ? *(unsigned char**)(o + 0x48) : 0;
  uint32_t comp = blk ? *(uint32_t*)(blk + *(const int32_t*)(load + 4)) : 0;
  if (comp != g_br_std_comp || !br_comp_groups(comp)) return native(name);
  static int said = 0;
  if (said++ < 8) logf("Brazil: standings of competition %u -- the groups screen, not the league one", comp);
  return native("Common/CmnStandingsMenu");
}

#include "brasil_selecao.h"
#include "regras_texto.h"

static int brazil_layer_menu(uint64_t base)
{
  int failures = 0;
  uintptr_t* draw_results = (uintptr_t*)(uintptr_t)(base + 0x2686b90);
  DWORD saved;
  if (*draw_results == base + 0xca2940 && VirtualProtect(draw_results, sizeof(*draw_results), PAGE_READWRITE, &saved)) {
    *draw_results = (uintptr_t)br_results_header;
    DWORD ignored;
    VirtualProtect(draw_results, sizeof(*draw_results), saved, &ignored);
  } else failures++;
#define BR_MENU_HOOK(rva, signature, handler, trampoline) \
  failures += hook_or_chain((unsigned char*)(uintptr_t)(base + (rva)), signature, sizeof(signature), \
                            (void*)handler, &trampoline) != 0
  if (br_pick_n >= BR_PICK_BRAZIL) {
    static const unsigned char slot_label_prologue[] = {
      0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    };
    BR_MENU_HOOK(0xea08e0, slot_label_prologue, br_pick_slot_label, br_pick_label_original);
    static const unsigned char add_prologue[] = {
      0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0,0
    };

    if (call_retarget(base,0xc9383c,0x1518610,(void*)br_pick_clubs)) failures++;
    else { BR_MENU_HOOK(0xc93780, add_prologue, br_pick_add, br_pick_add_original); }
    failures += call_retarget(base, 0xe7db99, TEAMGET_RVA, (void*)br_pick_team_name) != 0;
    if (br_pick_flags) {
      const unsigned char* emblem_call = (const unsigned char*)(uintptr_t)(base + 0xc97417);
      if (*emblem_call == 0xe8) {
        int64_t target = 0xc9741c + (int64_t)*(const int32_t*)(emblem_call + 1);
        br_pick_emblem_original = (br_pick_emblem_fn)(uintptr_t)(base + target);
        failures += call_retarget(base, 0xc97417, target, (void*)br_pick_emblem) != 0;
        failures += call_retarget(base, 0xc9741f, 0xc950d0, (void*)br_pick_mini_flag) != 0;
      } else failures++;
    }
  }
  BR_MENU_HOOK(CATREGS_RVA, SIG_CATREGS, catregs_handler, g_tramp_catregs);
  BR_MENU_HOOK(CIMENU2_RVA, SIG_CIMENU, ci_menu2_handler, g_tramp_cimenu2);
  BR_MENU_HOOK(CIMENU_RVA, SIG_CIMENU, br_group_menu, br_native_comp_menu);
  BR_MENU_HOOK(CISEL_RVA, SIG_CISEL, ci_sel_handler, g_tramp_cisel);
  BR_MENU_HOOK(TXTGET_RVA, SIG_TXTGET, txtget_handler, g_tramp_txtget);
  BR_MENU_HOOK(STAND_RVA, SIG_STAND, stand_handler, g_tramp_stand);
  BR_MENU_HOOK(GNAME_RVA, SIG_GNAME, gname_handler, g_tramp_gname);
  BR_MENU_HOOK(PHKIND_RVA, SIG_PHKIND, phkind_handler, g_tramp_phkind);
  BR_MENU_HOOK(ACTPH_RVA, SIG_ACTPH, actph_handler, g_tramp_actph);
  BR_MENU_HOOK(KCT_RVA, SIG_KCT, kct_handler, g_tramp_kct);

  BR_MENU_HOOK(0xaf89d0, SIG_LIBQ_KOBUILD, br_results_pages, br_native_results_page);
  BR_MENU_HOOK(MPFILL_RVA, SIG_MPFILL, brazil_mp_fill, g_tramp_mpfill);
#undef BR_MENU_HOOK
  failures += call_retarget(base, 0xaee04fu, 0xaee370u, (void*)brazil_division_icon) != 0;
  failures += call_retarget(base, GRPLIST_CALL_RVA, PGLIST_RVA, (void*)grplist_handler) != 0;
  failures += call_retarget(base, 0xa9550d, 0xe9fce0, (void*)br_screen_entry) != 0;
  {
    unsigned char* site = (unsigned char*)(uintptr_t)(base + 0xaedd37);
    if (*site == 0xe8) {
      unsigned char* target = site + 5 + *(int32_t*)(site + 1);
      br_lp_prev = (table_fn)(uintptr_t)target;
      int bad = call_retarget(base, 0xaedd37, (int64_t)(uintptr_t)target - (int64_t)base, (void*)br_league_page_thunk) != 0;
      failures += bad; br_lp_live = !bad;
    } else failures++;
  }

  { int rt = call_retarget(base, 0xaedc74, 0x14c98b0, (void*)br_league_title_thunk);
    if (rt) logf("Brazil: league standings title hook unavailable (%d)", rt); }
  unsigned char* site=(unsigned char*)(uintptr_t)(base+0xaf63db);
  if (*site==0xe8) {
    unsigned char* target=site+5+*(int32_t*)(site+1);
    br_native_comp_table=(table_fn)(uintptr_t)target;
    failures += call_retarget(base,0xaf63db,(int64_t)(uintptr_t)target-(int64_t)base,(void*)br_group_table)!=0;
  } else failures++;
  failures += call_retarget(base, PLIST_CALL1_RVA, PLIST_RVA, (void*)plist_handler) != 0;
  failures += call_retarget(base, PLIST_CALL2_RVA, PLIST_RVA, (void*)plist_handler) != 0;
  failures += call_retarget(base, RANK_CALL_RVA, RANK_RVA, (void*)br_rank_display) != 0;
  failures += call_retarget(base, 0xfc4182, 0x157c5f0, (void*)br_award_goals) != 0;
  failures += call_retarget(base, 0xfc4189, 0x157c5e0, (void*)br_award_assists) != 0;
  failures += call_retarget(base, 0xb11d2d, BR_AWARD_NATIVE_RVA, (void*)br_awards_display) != 0;
  failures += br_panel_widen(base, 0xca22bf, "\000\000\000", "\000\000\000", 3);

  failures += br_panel_widen(base, 0xca1d91, "\000\000\000", "\000\000\000", 3);
  failures += br_panel_widen(base, 0xca1bba, "\000\000\000\000", "\000\000\000\000", 4);
  failures += br_panel_widen(base, 0xca1bc6, "\000\000\000\000", "\000\000\000\000", 4);
  failures += call_retarget(base, 0xca3e7c, 0x1510bd0, (void*)br_league_day_results) != 0;
  failures += call_retarget(base, 0xcaced4, 0xaf85c0, (void*)br_knockout_day_results) != 0;
  int strip = br_strip_install(base);
  failures += strip != 0;
  if (!strip) failures += call_retarget(base, 0xcd6983, 0x157b300, (void*)br_club_strip) != 0;
  static const uint32_t page_counts[] = {0xaf6ae5, 0xaf6b65, 0xaf692d};
  for (unsigned i = 0; i < sizeof page_counts / sizeof *page_counts; i++)
    failures += call_retarget(base, page_counts[i], GCOUNT_RVA, (void*)gcount_handler) != 0;
  failures += tbl_install(base) != 0;
  failures += kcpg_install(base) != 0;
  failures += call_retarget(base, LIBQ_TLIST_RA - 5, LIBQ_TLIST_RVA, (void*)br_results_rounds) != 0;
  failures += brazil_layer_triggers(base) != 0;
  failures += br_panel_install(base) != 0;
  int afc_parent = hook_or_chain((unsigned char*)(uintptr_t)(base + SETCL_RVA),
                                SIG_SETCL, sizeof(SIG_SETCL), (void*)br_draw_field, &br_draw_next);
  failures += afc_parent != 0;
  HMODULE swiss = GetModuleHandleA("fl26swiss.dll");
  if (swiss) {
    br_afc_official_table = (br_afc_table_fn)(void*)GetProcAddress(swiss, "fl26_swiss_kept_table");
    br_afc_official_winner = (br_afc_winner_fn)(void*)GetProcAddress(swiss, "fl26_swiss_kept_winner");
  }
  br_afc_kept_table = br_afc_read_table;
  br_afc_kept_winner = br_afc_read_winner;
  int afc_child = hook_or_chain((unsigned char*)(uintptr_t)(base + ADDCLUB_RVA),
                               SIG_ADDCLUB, sizeof(SIG_ADDCLUB), (void*)br_afc_group_add, &br_afc_add_next);
  failures += afc_child != 0;
  if (!afc_parent && !afc_child) logf("Brazil: AFC native qualifying seats and child groups enabled");
  failures += call_retarget(base, 0xc6a79e, 0xeae260, (void*)br_detail_order) != 0;
  if (g_br_cal_count || br_fixture_count) {
    failures += hook((unsigned char*)(uintptr_t)(base + KC_SCHED_RVA), BR_SCHED_PROLOGUE,
                     sizeof BR_SCHED_PROLOGUE, (void*)br_note_booking, &br_native_scheduler) != 0;
    failures += call_retarget(base, 0x1350cf7, KC_SCHED_RVA, (void*)br_schedule_fixture) != 0;
  }
  rg_instalar(base);
  logf("fl26brasil: Competition Info extensions loaded, %d hook(s) unavailable", failures);
  return failures;
}

__declspec(dllexport) int fl26_brasil_install_layer(uint64_t base)
{
  return 9; /* Offline source distribution. Native installation unavailable. */
  if (!base) return 9;
  if (g_tramp_gen || g_tramp_date || g_tramp_daychk) return 10;
  unsigned char* gen = (unsigned char*)(uintptr_t)(base + GEN_RVA);
  unsigned char* date = (unsigned char*)(uintptr_t)(base + DATE_RVA);
  unsigned char* day = (unsigned char*)(uintptr_t)(base + DAYCHK_RVA);
  unsigned char* set = (unsigned char*)(uintptr_t)(base + SETCL_RVA);
  if (!layered_jump(gen)) return 2;
  if (!layered_jump(date)) return 12;
  if (!layered_jump(day)) return 22;
  if (!layered_jump(set)) return 32;

  unsigned char* originals = VirtualAlloc(0, 48, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!originals) return 3;
  unsigned char* sites[3] = {gen, date, day};
  void* handlers[3] = {(void*)brazil_layer_gen, (void*)brazil_layer_dates, (void*)brazil_layer_day};
  DWORD protection[3];
  int count = 0;
  for (; count < 3; count++) {
    if (!VirtualProtect(sites[count] + 6, 8, PAGE_EXECUTE_READWRITE, &protection[count])) break;
    memcpy(originals + 16 * count, sites[count], 14);
  }
  if (count < 3) {
    for (int i = count - 1; i >= 0; i--) {
      DWORD ignored;
      VirtualProtect(sites[i] + 6, 8, protection[i], &ignored);
    }
    VirtualFree(originals, 0, MEM_RELEASE);
    return 4;
  }
  g_base = base;
  read_calendar_layout(base);
  g_tramp_gen = originals;
  g_tramp_date = originals + 16;
  g_tramp_daychk = originals + 32;
  g_tramp_setcl = set;
  FlushInstructionCache(GetCurrentProcess(), originals, 48);
  for (int i = 0; i < 3; i++) memcpy(sites[i] + 6, &handlers[i], sizeof handlers[i]);
  for (int i = 2; i >= 0; i--) {
    DWORD ignored;
    VirtualProtect(sites[i] + 6, 8, protection[i], &ignored);
    FlushInstructionCache(GetCurrentProcess(), sites[i], 14);
  }
  logf("fl26brasil: Swiss layer installed over existing callbacks");
  i1_jan_instalar((unsigned char*)GetModuleHandleA("fl26swiss.dll"));
  fe_sw_install((unsigned char*)GetModuleHandleA("fl26swiss.dll"));
  i1_cwc_install((unsigned char*)GetModuleHandleA("fl26swiss.dll"));
  i1_cw_install((unsigned char*)GetModuleHandleA("fl26swiss.dll"));
  i1_acesso_install((unsigned char*)GetModuleHandleA("fl26swiss.dll"));
  i1_zs_install((unsigned char*)GetModuleHandleA("fl26swiss.dll"));
  i1_cd_install((unsigned char*)GetModuleHandleA("fl26swiss.dll"));
  fc_install(base);
  if (g_br_catalog_count) brazil_layer_menu(base);
  pe_lamb_instalar(base);
  { int dr = dcup_install(base);
    logf("fl26brasil: copa nacional da liga %s (%d)", dr ? "NOT installed" : "live (0x141542d30)", dr); }
  cx_install(base, (unsigned char*)GetModuleHandleA("fl26swiss.dll"));

  { int zr = zdiv_install(base);
    logf("fl26brasil: empty squad guard (LayerProcess18) %s (%d)", zr ? "NOT installed" : "installed", zr); }
  { int jr = dj_install(base);
    logf("fl26brasil: diretoria -- liga principal e tabela iniciada nos avisos de demissão %s (%d)", jr ? "NOT installed" : "live", jr); }
  { int pr = presa_install(base);
    logf("fl26brasil: Pre-season friendly Cup SA (reg 106) %s (%d)", pr ? "NOT switched off" : "switched off: no pick, no edition", pr); }
  id16_install(base);
  return 0;
}

__declspec(dllexport) int fl26_swiss_log(char* out, int cap)
{
  if (g_log_lost && g_log_len + 128 < (int)sizeof g_log) {
    uint32_t lost = g_log_lost; g_log_lost = 0;
    logf("fl26swiss: %u log line(s) lost before this point -- the log was full and not drained", (unsigned)lost);
  }
  int n = g_log_len; if (n > cap - 1) n = cap - 1; if (n < 0) n = 0;
  if (n < g_log_len) { int k = n; while (k > 0 && g_log[k - 1] != '\n') k--; if (k > 0) n = k; }
  memcpy(out, g_log, n); out[n] = 0;
  if (n < g_log_len) { memmove(g_log, g_log + n, g_log_len - n); g_log_len -= n; } else g_log_len = 0;
  return n;
}

__declspec(dllexport) void fl26_swiss_stats(uint32_t* out5)
{
  for (int i = 0; i < 5; i++) out5[i] = g_stat[i];
}

BOOL WINAPI DllMain(HINSTANCE h, DWORD reason, LPVOID r) { (void)h;(void)reason;(void)r; return FALSE; }

#include "historico_b.h"

#include "cq_parser.h"
__declspec(dllexport) int qa_ccc_parse(const uint16_t* v, int n)
{
  static cq_config config;
  return cq_parse(&config, v, n);
}
__declspec(dllexport) int qa_ccc_lookup(unsigned reg)
{
  int tie = -9, i = lpre_of((uint16_t)reg, &tie);
  if (i < 0 || g_lpre[i].reg != QA_CCC_PRE) return -2;
  return tie;
}
