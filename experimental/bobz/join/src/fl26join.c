#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <stdarg.h>
#include "brasil_qualificacao.h"
#include "brasil_carreira.h"

#define JOIN_RVA 0x1343bf0
#define REG_RVA  0x158f420
#define BLD_RVA  0x13156e0
#define DOOR_RVA 0x13ac170
#define SET_RVA  0x14ca020
#define CLOSE_RVA 0x1363210
#define BLD_RET_RVA 0x1315c0b
#define OWNER_RVA 0x3705e10
#ifndef REG_ARRAY_OFF
#define REG_ARRAY_OFF 0x1d4c330
#endif
#define REG_STRIDE    0x314
#include "fl26_layout.h"

#define MAX_IDS   768
#define MAX_LIST  2048
#define TRACK_REGS (FL27_LAST_CUP + 1)

static const unsigned char SIG_JOIN[16] = {@GAME_20197872_16@};
static const unsigned char SIG_REG[15] = {@GAME_22604320_15@};
static const unsigned char SIG_BLD[15] = {@GAME_3841957_15@};
static const unsigned char SIG_DOOR[14] = {@GAME_3475552_14@};

static const unsigned char SIG_SET[16] = {@GAME_21796384_16@};

static const unsigned char SIG_CLOSE[15] = {@GAME_2259200_15@};

typedef struct { uint16_t* b; uint16_t* e; uint16_t* c; } vec16_t;

static uint64_t           g_base = 0;
unsigned char*            g_tramp_join = 0;
unsigned char*            g_tramp_reg  = 0;
unsigned char*            g_tramp_bld  = 0;
unsigned char*            g_tramp_door = 0;
unsigned char*            g_tramp_set  = 0;
unsigned char*            g_tramp_close = 0;
static char               g_path[520];
static FILE*              g_logf = 0;
static volatile uint32_t* g_cave = 0;

static uint16_t  g_ids[MAX_IDS];
static int       g_nids = 0;
static uint16_t  g_list[MAX_LIST];
static vec16_t   g_vec;

static uint16_t  g_builder_extra[MAX_IDS];
static uint16_t  g_builder_league[MAX_IDS];
static uint8_t g_chain_cup_field[1024];

__declspec(dllexport) int fl26_join_chain_fields(const uint32_t* ids, int n)
{
  if (!ids || n < 1 || n > 1024) return 0;
  for (int i=0; i<n; i++) if (ids[i]>=1024) return 0;
  memset(g_chain_cup_field, 0, sizeof g_chain_cup_field);
  for (int i=0; i<n; i++) g_chain_cup_field[ids[i]]=1;
  return n;
}
static int       g_nbuilder_extra = 0;

static uint8_t   g_extra_yes[MAX_IDS];
static uint16_t  g_builder_list[MAX_LIST];
static vec16_t   g_builder_vec;
typedef struct { uint16_t id, conf; } builder_conf_t;
static builder_conf_t g_builder_conf[MAX_IDS];
static int g_nbuilder_conf = 0;

static uint16_t g_july_extra[MAX_IDS];
static uint8_t  g_july_was[MAX_IDS];
static int      g_njuly = 0;

static int builder_runtime_conf(uint16_t id)
{
  for (int i = 0; i < g_nbuilder_conf; i++)
    if (g_builder_conf[i].id == id) return g_builder_conf[i].conf;
  return -1;
}

static volatile uint32_t g_stat[8];

static volatile int g_euro_build = 0;

static char g_log[65536]; static volatile int g_log_len = 0;
static void logf(const char* fmt, ...)
{
  char line[512]; va_list ap; va_start(ap, fmt);
  int n = vsnprintf(line, sizeof line, fmt, ap); va_end(ap);
  if (n <= 0) return; if (n >= (int)sizeof line) n = sizeof line - 1;
  if (g_path[0]) {

    if (!g_logf) g_logf = fopen(g_path, "ab");
    if (g_logf) { line[n] = '\n'; fwrite(line, 1, (size_t)n + 1, g_logf); fflush(g_logf); }
  }
  if (g_log_len + n + 1 >= (int)sizeof g_log) return;
  memcpy(g_log + g_log_len, line, n); g_log_len += n; g_log[g_log_len++] = '\n';
}

static int ours(uint16_t id) { for (int i = 0; i < g_nids; i++) if (g_ids[i] == id) return 1; return 0; }

#define MAX_TD_EXTRA MAX_IDS
static uint16_t g_td_extra[MAX_TD_EXTRA];
static int      g_ntd_extra = 0;
static int td_extra(uint16_t id) { for (int i = 0; i < g_ntd_extra; i++) if (g_td_extra[i] == id) return 1; return 0; }

static uint16_t g_cal[MAX_IDS]; static int g_ncal = 0;
static int calyr(uint16_t id) { for (int i = 0; i < g_ncal; i++) if (g_cal[i] == id) return 1; return 0; }
static uint16_t g_br_early[MAX_IDS]; static int g_nbr_early;
static int br_early(uint16_t id)
{
  for (int i = 0; i < g_nbr_early; i++) if (g_br_early[i] == id) return 1;
  return 0;
}

__declspec(dllexport) int fl26_join_br_early(const uint32_t* ids, int n)
{
  if (!ids || n < 1 || n > MAX_IDS) return 0;
  for (int i = 0; i < n; i++) {
    if (!ids[i] || ids[i] > 1022) return 0;
    for (int j = 0; j < i; j++) if (ids[i] == ids[j]) return 0;
  }
  for (int i = 0; i < n; i++) g_br_early[i] = (uint16_t)ids[i];
  g_nbr_early = n;
  return n;
}

#define REG128_MARK 0x5a
static int reg128_live(void);
static int rec_region(const unsigned char* rec)
{
  if (!rec) return -1;
  int six = (int)((*(const uint32_t*)(rec + 0x30c) >> 7) & 63);

  if (reg128_live() && rec[0x2ff] == REG128_MARK) return rec[0x2fe];
  return six;
}

static int control(uint16_t id) { return id == 17 || id == 21 || id == 50 || id == 81 || id == 82; }

static void list_ids(const uint16_t* b, int n, char* buf, int cap)
{
  int p = 0; buf[0] = 0;
  for (int j = 0; j < n && p < cap - 8; j++) p += snprintf(buf + p, (size_t)(cap - p), "%u ", b[j]);
}

static const unsigned char* find_record(uint16_t cid);
static void log_tables(void);
static int has_table(uint16_t id);

#define MOVED_N 14
static const uint16_t MOVED[MOVED_N][2] = {
  {29,16}, {163,16}, {31,16}, {67,18}, {68,18}, {120,21}, {127,21}, {132,21},
  {52,24}, {55,24}, {97,24}, {162,28}, {164,28}, {165,28} };
static uint8_t g_moved_conf[256];
static int moved_region(int r);
static int moved(uint16_t id)
{
  for (int i = 0; i < MOVED_N; i++) {
    if (MOVED[i][0] != id) continue;
    const unsigned char* rec = find_record(id);
    return moved_region(MOVED[i][1]) && !ours(id) && rec && rec_region(rec) == MOVED[i][1];
  }
  return 0;
}
static void moved_conf_back(uint16_t only, const char* why)
{
  for (int i = 0; i < MOVED_N; i++) {
    uint16_t id = MOVED[i][0];
    if (!g_moved_conf[id] || (only && id != only)) continue;
    unsigned char* rec = (unsigned char*)find_record(id);
    if (rec) {
      uint32_t* meta = (uint32_t*)(rec + 0x300);
      *meta = (*meta & ~(0xFu << 25)) | ((uint32_t)(g_moved_conf[id] & 0xf) << 25);
    }
    logf("moved %u: runtime confederation back to %u (%s)", id, (unsigned)(g_moved_conf[id] & 0xf), why);
    g_moved_conf[id] = 0;
  }
  for (int i = 0; i < g_njuly; i++) {
    uint16_t id = g_july_extra[i];
    if (!g_july_was[i] || (only && id != only)) continue;
    unsigned char* rec = (unsigned char*)find_record(id);
    if (rec) {
      uint32_t* meta = (uint32_t*)(rec + 0x300);
      *meta = (*meta & ~(0xFu << 25)) | ((uint32_t)(g_july_was[i] & 0xf) << 25);
    }
    logf("July super cup %u: runtime confederation back to %u (%s)", id, (unsigned)(g_july_was[i] & 0xf), why);
    g_july_was[i] = 0;
  }
}

static uint8_t g_door_yes[TRACK_REGS];
static uint8_t g_door_held[TRACK_REGS];

static int g_cal_midseason = 0;

static uint8_t g_cal_shut[TRACK_REGS];

static void timeline_check(const char* where, int newyear);

static int has_rounds(const unsigned char* rec)
{
  return rec && ((*(const uint32_t*)(rec + 0x300) >> 19) & 0x3f)
         && *(const uint32_t*)(rec + 0x88) != 0xffffffffu;
}

#define MATCH_BASE_SITE 0x13146e8
#define MATCH_CAP_SITE  0x131471b
#define MATCH_STRIDE    0x254
#define FL26_JOIN_LM_CACHE 1
static int g_lm_scope;
static const unsigned char* g_lm_blk;
static uint32_t g_lm_hist[65536];
static int league_matches(uint16_t id)
{
  const unsigned char* bs = (const unsigned char*)(uintptr_t)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(uintptr_t)(g_base + MATCH_CAP_SITE);
  if (bs[0] != 0x48 || bs[1] != 0x8d || bs[2] != 0x88 || cs[0] != 0x81 || cs[1] != 0xff) return -1;
  uint32_t base = *(const uint32_t*)(bs + 3), cap = *(const uint32_t*)(cs + 2);
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  const unsigned char* blk = owner ? (const unsigned char*)owner[0x48 / 8] : 0;
  if (!blk || !cap || cap > 200000) return -1;

  if (g_lm_scope) {
    if (g_lm_blk != blk) {
      memset(g_lm_hist, 0, sizeof g_lm_hist);
      for (uint32_t i = 0; i < cap; i++) {
        const unsigned char* m = blk + base + (size_t)i * MATCH_STRIDE;
        if (*(const uint16_t*)m != 0xffff) g_lm_hist[*(const uint16_t*)(m + 4)]++;
      }
      g_lm_blk = blk;
    }
    return (int)g_lm_hist[id];
  }
  int n = 0;
  for (uint32_t i = 0; i < cap; i++) {
    const unsigned char* m = blk + base + (size_t)i * MATCH_STRIDE;
    if (*(const uint16_t*)m != 0xffff && *(const uint16_t*)(m + 4) == id) n++;
  }
  return n;
}

static int game_date(void);
static int jogodup_on(void)
{
  static int on = -1;
  if (on >= 0) return on;
  on = 1;
  wchar_t p[MAX_PATH]; HMODULE me = 0;
  if (GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                         (LPCWSTR)(void*)jogodup_on, &me) && GetModuleFileNameW(me, p, MAX_PATH)) {
    wchar_t* barra = wcsrchr(p, L'\\');
    if (barra && (wcscpy(barra + 1, L"fl26join-jogodup.off"), GetFileAttributesW(p) != INVALID_FILE_ATTRIBUTES)) on = 0;
  }
  logf(on ? "JOGO-DUP: on 1/2 January register_all keeps the calendar cups whose edition is already in the match table"
          : "JOGO-DUP: switched off (fl26join-jogodup.off) -- no calendar cup kept on 1/2 January, as before");
  return on;
}
static void remember_active_calendar_cups(int resume)
{
  int stamp = game_date();
  if (stamp < 0 || stamp % 365 >= 360) return;
  if (stamp % 365 < 2 && !(resume && jogodup_on())) return;
  unsigned char missing[TRACK_REGS] = {0};
  int remaining = 0;
  for (int i = 0; i < g_nbuilder_extra; i++) {
    unsigned id = g_builder_extra[i];
    if (id < TRACK_REGS && !g_extra_yes[i]) {
      missing[id] = 1;
      remaining++;
    }
  }
  if (!remaining) return;
  const unsigned char* bs = (const unsigned char*)(uintptr_t)(g_base + MATCH_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(uintptr_t)(g_base + MATCH_CAP_SITE);
  if (bs[0]!=0x48 || bs[1]!=0x8d || bs[2]!=0x88 || cs[0]!=0x81 || cs[1]!=0xff) return;
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  const unsigned char* blk = owner ? (const unsigned char*)owner[0x48 / 8] : 0;
  uint32_t cap = *(const uint32_t*)(cs + 2);
  if (!blk || !cap || cap > 200000) return;
  const unsigned char* table = blk + *(const uint32_t*)(bs + 3);
  for (uint32_t j = 0; remaining && j < cap; j++) {
    const unsigned char* match = table + (size_t)j * MATCH_STRIDE;
    unsigned id = *(const uint16_t*)(match + 4);
    if (id < TRACK_REGS && missing[id]==1 && *(const uint16_t*)match != 0xffff &&
        *(const uint16_t*)(match+8) == stamp/365 &&
        *(const uint32_t*)(match+0x14) != 0xffffffffu && *(const uint32_t*)(match+0x18) != 0xffffffffu) {
      missing[id] = 2;
      remaining--;
    }
  }
  for (int i = 0; i < g_nbuilder_extra; i++)
    if (g_builder_extra[i]<TRACK_REGS && missing[g_builder_extra[i]]==2) {
      g_extra_yes[i] = 1;
      logf("calendar cup %u: retained existing fixtures on career resume", g_builder_extra[i]);
    }
}
static int live_rounds(uint16_t id, const unsigned char* rec)
{
  if (!has_rounds(rec)) return 0;
  if (!calyr(id) || league_matches(id) != 0) return 1;
  logf("register_all: %u has rounds but no match left in the table -- last season's, let in", id);
  return 0;
}
static int rg_all_pool(uint16_t cid);
static vec16_t* join_pre_body(vec16_t* in);
vec16_t* join_pre(vec16_t* in)
{
  g_lm_scope = 1; g_lm_blk = 0;
  vec16_t* r = join_pre_body(in);
  g_lm_scope = 0; g_lm_blk = 0;
  return r;
}
static vec16_t* join_pre_body(vec16_t* in)
{
  g_stat[0]++;
  timeline_check("register_all", 0);
  log_tables();
  int n = 0;
  if (in && in->b && in->e >= in->b) {
    n = (int)(in->e - in->b);
    if (n > MAX_LIST - MAX_IDS) {

      logf("register_all: vector has %d ids, too long to extend -- passed through untouched", n);
      g_stat[2]++;
      return in;
    }
    memcpy(g_list, in->b, (size_t)n * 2);
  }

  int added = 0, already = 0, added_cal = 0;
  for (int i = 0; i < g_nids; i++) {
    int dup = 0;
    for (int j = 0; j < n; j++) if (g_list[j] == g_ids[i]) { dup = 1; break; }
    if (dup) continue;
    if (rg_all_pool(g_ids[i])) continue;
    const unsigned char* rec = find_record(g_ids[i]);

    if (rec && ((*(const uint32_t*)(rec + 0x304) >> 8) & 1)
        && (live_rounds(g_ids[i], rec) || (!calyr(g_ids[i]) && has_table(g_ids[i]))
            || (g_ids[i] < TRACK_REGS && g_door_yes[g_ids[i]])
            || (g_cal_midseason && calyr(g_ids[i])))) { already++; continue; }
    if (rec && ((*(const uint32_t*)(rec + 0x304) >> 8) & 1))
      logf("register_all: %u is flagged in a season but has no table -- appended", g_ids[i]);
    g_list[n++] = g_ids[i]; added++;
    if (calyr(g_ids[i])) added_cal++;
  }

  if (added_cal) remember_active_calendar_cups(1);
  for (int i = 0; added_cal && i < g_nbuilder_extra && n < MAX_LIST; i++) {
    uint16_t id = g_builder_extra[i];
    if (g_extra_yes[i]) continue;
    int dup = 0;
    for (int j = 0; j < n; j++) if (g_list[j] == id) { dup = 1; break; }
    unsigned char* rec = (unsigned char*)find_record(id);
    if (dup || !rec) continue;
    uint32_t* fl = (uint32_t*)(rec + 0x304);
    if (!((*fl >> 8) & 1)) *fl |= 1u << 8;
    logf("register_all: calendar cup %u behind our January-December leagues -- appended", id);
    g_list[n++] = id; added++;
  }
  g_vec.b = g_list; g_vec.e = g_list + n; g_vec.c = g_list + MAX_LIST;
  g_stat[1] += (uint32_t)added;

  if (g_stat[0] <= 4) {
    char buf[240]; int p = 0;
    for (int j = 0; j < n - added && p < (int)sizeof buf - 8; j++)
      p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", g_list[j]);
    buf[p] = 0;
    logf("register_all %u: game gave %d ids [%s], we appended %d -> %d (%d of ours already in a season)",
         g_stat[0], n - added, buf, added, n, already);
  }
  return &g_vec;
}

static int g_reg_logged = 0;
void reg_pre(uint64_t compid, uint64_t ret, uint64_t ret2)
{
  g_stat[3]++;
  if (g_cave) {
    uint32_t idx = g_cave[1] & 255;
    uint16_t* ring = (uint16_t*)((void*)(g_cave + 2));
    ring[idx] = (uint16_t)compid;
    g_cave[1] = (g_cave[1] + 1) & 255;
    g_cave[0]++;
  }
  if (++g_reg_logged <= 200) {
    uint64_t site = (ret == g_base + 0x159044c) ? ret2 : ret;
    logf("enter_season(%u) from %llx", (unsigned)(compid & 0xffff),
         (unsigned long long)site);
  }
}

typedef struct { uint32_t rva; uint8_t n; uint8_t b[52]; } sc128_sig_t;
static const sc128_sig_t SC128_SIG[] = {
  {0x006fd8, 7,{@SWISS_25560_7@}},
  {0x007117,22,{@SWISS_25879_22@}},
  {0x02b951, 9,{@SWISS_175441_9@}},
  {0x02ba14,16,{@SWISS_175636_16@}},
  {0x02ba65,23,{@SWISS_175717_23@}},
  {0x02ba82,19,{@SWISS_175746_19@}},
  {0x02baa0,21,{@SWISS_175776_21@}},
  {0x02bac5,34,{@SWISS_175813_34@}},
  {0x02baf0,17,{@SWISS_175856_17@}},
  {0x02bb17, 8,{@SWISS_175895_8@}},
  {0x02bbd0, 3,{@SWISS_39502_3@}},
  {0x02bbed,38,{@SWISS_176109_38@}},
  {0x02bcad,51,{@SWISS_176301_51@}},
  {0x02bd59,18,{@SWISS_176473_18@}},
  {0x00d9e0,24,{@SWISS_52704_24@}},
};
#define SC128_AUG      0x07c3d0
#define SC128_NAUG     0x07cfd0
#define SC128_NFINAL   0x1d58f4
#define SC128_FINAL    0x1d5900
#define SC128_NCUPWIN  0x1ff900
#define SC128_CUPWIN   0x1ff910
#define SC128_ABSDAY   0x00d9e0
static int g_sc128 = -1;
static const unsigned char* g_sc128_i1;
static uint8_t g_july_skip[MAX_IDS];
#ifdef FL26_JOIN_TEST
extern int g_sc128_test_ad;
#endif
static int sc128_on(void)
{
  if (g_sc128 >= 0) return g_sc128;
  g_sc128 = 0;
  wchar_t p[MAX_PATH]; HMODULE me = 0;
  if (GetModuleHandleExW(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                         (LPCWSTR)(void*)sc128_on, &me) && GetModuleFileNameW(me, p, MAX_PATH)) {
    wchar_t* barra = wcsrchr(p, L'\\');
    if (barra && (wcscpy(barra + 1, L"fl26join-sc128.off"), GetFileAttributesW(p) != INVALID_FILE_ATTRIBUTES)) {
      logf("SC128: switched off (fl26join-sc128.off) -- the July build enters every July super cup as before");
      return 0;
    }
  }
  const unsigned char* s = (const unsigned char*)GetModuleHandleA("fl26swiss.dll");
  unsigned ok = 0, n = sizeof SC128_SIG / sizeof *SC128_SIG;
  if (s) {
    const IMAGE_NT_HEADERS* nt = (const IMAGE_NT_HEADERS*)(s + ((const IMAGE_DOS_HEADER*)s)->e_lfanew);
    if (nt->OptionalHeader.SizeOfImage >= SC128_CUPWIN + 512 * 12)
      while (ok < n && !memcmp(s + SC128_SIG[ok].rva, SC128_SIG[ok].b, SC128_SIG[ok].n)) ok++;
  }
  g_sc128 = ok == n;
  g_sc128_i1 = g_sc128 ? s : 0;
  logf(g_sc128 ? "SC128: instance 1 (fl26swiss 0.4.1b) recognised, %u site(s): a first-season July super cup it fills goes off the July build"
               : "SC128: instance 1 not recognised (%u site(s) of %u) -- the July build enters every July super cup as before", ok, n);
  return g_sc128;
}

static int sc128_skip(uint16_t id, const unsigned char* rec)
{
  if (!rec || *(const uint16_t*)(rec + 0x2fc) != 0xffff) return 0;
  int date = game_date(), t = date < 0 ? -1 : date % 365;
  if (t < 181 || t > 218 || !sc128_on()) return 0;
  const unsigned char* i1 = g_sc128_i1;
  int naug = *(const int*)(i1 + SC128_NAUG), nf = *(const int*)(i1 + SC128_NFINAL), nc = *(const int*)(i1 + SC128_NCUPWIN);
  if (naug <= 0 || naug > 512 || nf <= 0 || nf > 1024 || nc < 0 || nc > 512) return 0;
  const uint16_t* a = (const uint16_t*)(i1 + SC128_AUG);
  int k = 0;
  while (k < naug && a[3 * k] != id) k++;
  if (k == naug) return 0;
  uint16_t league = a[3 * k + 1], cup = a[3 * k + 2];
#ifdef FL26_JOIN_TEST
  int ad = g_sc128_test_ad;
#else
  int ad = ((int (*)(void))(void*)(i1 + SC128_ABSDAY))();
#endif
  if (ad < 0) return 0;
  ad += 1;
  const unsigned char* f = 0;
  for (int i = 0; i < nf && !f; i++) if (*(const uint16_t*)(i1 + SC128_FINAL + 0xa8 * i) == league) f = i1 + SC128_FINAL + 0xa8 * i;
  if (!f || *(const uint16_t*)(f + 2) < 2 || ad < *(const int*)(f + 4) || ad - *(const int*)(f + 4) >= 60) return 0;
  uint32_t champion = *(const uint32_t*)(f + 8), opponent = *(const uint32_t*)(f + 0xc);
  if (cup) {
    const unsigned char* w = 0;
    for (int i = 0; i < nc && !w; i++) if (*(const uint16_t*)(i1 + SC128_CUPWIN + 12 * i) == cup) w = i1 + SC128_CUPWIN + 12 * i;
    if (!w || ad < *(const int*)(w + 4) || ad - *(const int*)(w + 4) >= 60) return 0;
    uint32_t cw = *(const uint32_t*)(w + 8);
    if (!cw) return 0;
    if ((cw ^ champion) >= 0x4000) opponent = cw;
  }
  if (!champion || !opponent || (opponent >> 14) == (champion >> 14)) return 0;
  logf("July super cup %u: left off the July build -- its first edition, instance 1 fills it tomorrow: league %u "
       "champion %u v %u (SC128)", id, league, champion >> 14, opponent >> 14);
  return 1;
}

vec16_t* bld_pre(uint64_t ctx, uint64_t events, vec16_t* inc)
{
  (void)ctx; (void)events;
  g_stat[4]++;
  moved_conf_back(0, "a build without its door");
  int n = (inc && inc->b && inc->e >= inc->b) ? (int)(inc->e - inc->b) : 0;

  g_euro_build = 0;
  int calendar_build = 0;
  for (int j = 0; j < n; j++) {
    uint16_t id = inc->b[j];
    if (id == 2) g_euro_build = 1;
    if (id == 55 || id == 97 || id == 127 || id == 164 || id == 165)
      calendar_build = 1;
  }
  if (calendar_build) {
    memset(g_extra_yes, 0, sizeof g_extra_yes);
    remember_active_calendar_cups(0);
  }

  if (g_stat[4] <= 8) {
    char buf[480]; list_ids(inc ? inc->b : 0, n, buf, sizeof buf);
    logf("builder %u: include list has %d ids [%s]", g_stat[4], n, buf);
  }

  if (calendar_build && g_nbuilder_extra && g_nbuilder_conf) {
    for (int i = 0; i < g_nbuilder_extra; i++) {
      uint16_t id = g_builder_extra[i];
      int runtime_conf = builder_runtime_conf(id);
      if (runtime_conf < 0) continue;

      unsigned char* rec = (unsigned char*)find_record(id);
      if (!rec) continue;

      uint32_t* meta = (uint32_t*)(rec + 0x300);
      uint32_t before = *meta;
      uint32_t old_conf = (before >> 25) & 0xf;
      if (old_conf == (uint32_t)runtime_conf) continue;

      *meta = (before & ~(0xFu << 25)) | ((uint32_t)runtime_conf << 25);
      logf("builder extra %u: runtime conf %u -> %u",
           id, old_conf, (unsigned)runtime_conf);
    }
  }

  uint16_t extra[2 * MAX_IDS + MOVED_N]; int ne = 0, nmoved = 0, njuly = 0;
  if (calendar_build) {
    for (int i = 0; i < g_nbr_early; i++) {
      uint16_t id = g_br_early[i];
      unsigned char* rec = (unsigned char*)find_record(id);
      if (!rec || !ours(id) || !calyr(id)) continue;
      *(uint32_t*)(rec + 0x304) |= 1u << 8;
      extra[ne++] = id;
    }
    for (int i = 0; i < g_nbuilder_extra; i++)
      if (!g_extra_yes[i]) extra[ne++] = g_builder_extra[i];
  }

  memset(g_july_skip, 0, sizeof g_july_skip);
  if (g_euro_build)
    for (int i = 0; i < g_njuly; i++) {
      uint16_t id = g_july_extra[i];
      unsigned char* rec = (unsigned char*)find_record(id);
      if (!rec) continue;
      if (sc128_skip(id, rec)) { g_july_skip[i] = 1; continue; }
      uint32_t* meta = (uint32_t*)(rec + 0x300);
      uint32_t own = (*meta >> 25) & 0xf;
      if (own != 1) {
        g_july_was[i] = (uint8_t)(0x80 | own);
        *meta = (*meta & ~(0xFu << 25)) | (1u << 25);
      }

      uint32_t* fl = (uint32_t*)(rec + 0x304);
      if (!((*fl >> 8) & 1)) {
        *fl |= 1u << 8;
        logf("July super cup %u: runs-this-season flag was clear -- set for the build", id);
      }
      extra[ne++] = id; njuly++;
    }
  if (g_euro_build)
    for (int i = 0; i < MOVED_N; i++) {
      uint16_t id = MOVED[i][0];
      if (!moved(id)) continue;
      uint32_t* meta = (uint32_t*)((unsigned char*)find_record(id) + 0x300);
      uint32_t own = (*meta >> 25) & 0xf;
      if (own != 1) {
        g_moved_conf[id] = (uint8_t)(0x80 | own);
        *meta = (*meta & ~(0xFu << 25)) | (1u << 25);
      }
      extra[ne++] = id; nmoved++;
    }

  if (!ne || !inc || !inc->b || inc->e < inc->b)
    return inc;
  if (n + ne > MAX_LIST) {
    logf("builder %u: cannot append %d competition(s): %d + %d exceeds %d",
         g_stat[4], ne, n, ne, MAX_LIST);
    moved_conf_back(0, "not appended");
    return inc;
  }

  memcpy(g_builder_list, inc->b, (size_t)n * sizeof g_builder_list[0]);
  int k = n, added = 0;
  char buf[160]; int p = 0; buf[0] = 0;

  for (int i = 0; i < ne; i++) {
    uint16_t id = extra[i];
    int dup = 0;
    for (int j = 0; j < k; j++)
      if (g_builder_list[j] == id) { dup = 1; break; }
    if (dup) continue;

    g_builder_list[k++] = id;
    added++;
    if (p < (int)sizeof buf - 8)
      p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", id);
  }

  if (!added) return inc;

  g_builder_vec.b = g_builder_list;
  g_builder_vec.e = g_builder_list + k;
  g_builder_vec.c = g_builder_list + MAX_LIST;
  logf("builder %u: appended %d %s [%s] -> %d ids", g_stat[4], added,
       nmoved ? (njuly ? "super cup(s) of ours and competition(s) of the game moved to August-May, with UEFA's code for the build"
                       : "competition(s) of the game moved to August-May, with UEFA's code for the build")
              : njuly ? "super cup(s) of our August-May leagues, with UEFA's code for the build"
                      : "calendar cup(s)", buf, k);
  return &g_builder_vec;
}

#define REG_DISP_RVA 0x15435a9
static uint32_t reg_off(void)
{
  const unsigned char* p = (const unsigned char*)(uintptr_t)(g_base + REG_DISP_RVA);
  if (p[0] == 0x66 && p[1] == 0x42 && p[2] == 0x39 && p[3] == 0x9c && p[4] == 0x2a)
    return *(const uint32_t*)(p + 5);
  return REG_ARRAY_OFF;
}

static const unsigned char* find_record(uint16_t cid)
{
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  if (!owner) return 0;
  const unsigned char* block = (const unsigned char*)owner[0x48 / 8];
  if (!block) return 0;

  const unsigned char* rec = block + reg_off();
  uint32_t rows = fl26_regulation_rows(g_base);
  for (uint32_t i = 0; i < rows; i++, rec += REG_STRIDE)
    if (*(const uint16_t*)rec == cid) return rec;
  return 0;
}

static void count_listed(uint16_t cid)
{
  unsigned char* rec = (unsigned char*)find_record(cid);
  if (!rec || *(uint32_t*)(rec + 0x84) != 1 || !((*(uint32_t*)(rec + 0x304) >> 8) & 1)) return;
  uint32_t w = *(uint32_t*)(rec + 0x308);
  if ((w >> 16) & 0x7f) return;
  uint32_t n = 0;
  while (n < 48 && *(uint32_t*)(rec + 0x170 + 4 * n) != 0xffffffffu) n++;
  if (n < 2 || n != (*(uint32_t*)(rec + 0x30c) & 0x7f)) return;
  *(uint32_t*)(rec + 0x308) = (w & 0xff80ffffu) | (n << 16);
  logf("door(%u): %u clubs listed but a count of 0 (a split's regular phase) -- count set to %u", cid, n, n);
}

#define TEAMLOOK_SITE 0x14bb5fa
#define TEAM_STRIDE   0x690
#define TEAM_CONTROLLER_OFF 0x41d
static void rg_reapply(uint16_t cid);
static void br_state_reapply(uint16_t cid);
static int game_date(void);
static int rg_all_pool(uint16_t cid);
static int rlate_door(uint16_t cid);
static void calendar_cup_field(uint16_t cid);
static int cal_real(uint16_t id);
static void seed_field_blocks(uint16_t reg);

static uint32_t club_handle(uint32_t h, int allow_multiple)
{
  const unsigned char* c = (const unsigned char*)(uintptr_t)(g_base + TEAMLOOK_SITE);
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* blk = owner ? (unsigned char*)owner[0x48 / 8] : 0;
  if (!blk || c[0] != 0x8b || c[1] != 0x83 || *(const uint32_t*)(c + 16) != TEAM_STRIDE) return 0;
  uint32_t nt = *(const uint32_t*)(blk + *(const int32_t*)(c + 2));
  const unsigned char* arr = blk + *(const int32_t*)(c + 9);
  if (!nt || nt > 0x3fff) return 0;
  unsigned row = h & 0x3fff;
  if (allow_multiple && row < nt && *(const uint32_t*)(arr + (size_t)row * TEAM_STRIDE) == h)
    return h;
  uint32_t got = 0; int hits = 0;
  for (uint32_t j = 0; j < nt; j++) {
    const unsigned char* team = arr + (size_t)j * TEAM_STRIDE;
    uint32_t v = *(const uint32_t*)team;
    if ((v >> 14) != (h >> 14) || (v & 0x3fff) != j) continue;
    if (allow_multiple && team[TEAM_CONTROLLER_OFF] == 0) return v;
    if (!got) got = v;
    hits++;
  }
  return allow_multiple || hits == 1 ? got : 0;
}

#define USERCLUB_RVA 0x14bb650
static int usuario_e(uint32_t h)
{
  static const unsigned char sig[12] = {@GAME_21736528_12@};
  if (!g_base || !(h >> 14) || memcmp((const void*)(uintptr_t)(g_base + USERCLUB_RVA), sig, sizeof sig)) return 0;
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  void* blk = owner ? owner[0x48 / 8] : 0;
  uint32_t t = 0; int mode = 3; static const char none[1] = {0};
  if (!blk) return 0;
  ((void* (*)(void*, uint32_t*, const char*, int*))(uintptr_t)(g_base + USERCLUB_RVA))(blk, &t, none, &mode);
  return (t >> 14) && (t >> 14) == (h >> 14);
}
static uint32_t canon_h(uint32_t h) { return club_handle(h, 0); }
static void canon_listed(uint16_t cid)
{
  unsigned char* rec = (unsigned char*)find_record(cid);
  const unsigned char* c = (const unsigned char*)(uintptr_t)(g_base + TEAMLOOK_SITE);
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* blk = owner ? (unsigned char*)owner[0x48 / 8] : 0;
  static int said;
  if (!rec || !blk) return;
  if (c[0] != 0x8b || c[1] != 0x83 || c[6] != 0x48 || c[7] != 0x8d || c[8] != 0x93
      || c[13] != 0x48 || c[14] != 0x69 || c[15] != 0xc8 || *(const uint32_t*)(c + 16) != TEAM_STRIDE) {
    if (!said++) logf("door: the team lookup is not where it was (0x1414bb5fa); club values are not checked");
    return;
  }
  uint32_t nt = *(const uint32_t*)(blk + *(const int32_t*)(c + 2));
  const unsigned char* arr = blk + *(const int32_t*)(c + 9);
  if (!nt || nt > 0x3fff) return;
  uint32_t* l = (uint32_t*)(rec + 0x170);
  int bad = 0, fixed = 0;
  uint32_t was = 0, now = 0, held = 0, n = 0;
  while (n < 48 && l[n] != 0xffffffffu) n++;
  for (uint32_t i = 0; i < n; i++) {
    uint32_t h = l[i], row = h & 0x3fff;
    if (!(h >> 14) || (row < nt && *(const uint32_t*)(arr + (size_t)row * TEAM_STRIDE) == h)) continue;
    uint32_t got = 0; int hits = 0;
    for (uint32_t j = 0; j < nt; j++) {
      uint32_t v = *(const uint32_t*)(arr + (size_t)j * TEAM_STRIDE);
      if ((v >> 14) == (h >> 14) && (v & 0x3fff) == j) { got = v; hits++; }
    }
    if (!bad++) { was = h; held = row < nt ? *(const uint32_t*)(arr + (size_t)row * TEAM_STRIDE) : 0; now = hits == 1 ? got : h; }
    if (hits == 1) { l[i] = got; fixed++; }
  }
  if (bad)
    logf("door(%u): %d of %u listed club(s) do not name their team record (%08x, whose row holds %08x -> %08x); "
         "%d rewritten", cid, bad, n, was, held, now, fixed);
  else if (n)
    logf("door(%u): %u listed club(s), all name their team record (%08x ...)", cid, n, l[0]);
}

#define ROUND_BASE_SITE 0x1579e38
#define ROUND_CAP_SITE  0x1579e2e
#define ROUND_STRIDE    0x208
#define ROUND_SLOTS     16
#define ROUND_KO_KEY    0x20
#define ROUND_FREE_KEY  0x37

static int round_held(unsigned char* table, uint32_t cap, uint32_t gi, uint16_t cid, uint32_t nrounds, unsigned char** out)
{
  if (gi >= cap) return -1;
  unsigned char* rd = table + (size_t)gi * ROUND_STRIDE;
  uint32_t w = *(const uint32_t*)(rd + 0x204), key = w >> 26;
  if (*(const uint16_t*)rd != cid || key == ROUND_FREE_KEY || (key >= ROUND_KO_KEY && key >= nrounds)) return -1;
  int used = 0;
  for (int k = 0; k < ROUND_SLOTS; k++)
    if (((*(const uint32_t*)(rd + 0x10 + 0x20 * k) >> 22) & 0x1f) != 0x1f) used++;
  if (!used && !(w & 0x3ffffff)) return -1;
  if (out) *out = rd;
  return used;
}
static void free_stale_rounds(uint16_t cid)
{
  unsigned char* rec = (unsigned char*)find_record(cid);
  if (!rec || *(const uint32_t*)(rec + 0x84) != 1 || !has_rounds(rec)) return;
  const unsigned char* bs = (const unsigned char*)(uintptr_t)(g_base + ROUND_BASE_SITE);
  const unsigned char* cs = (const unsigned char*)(uintptr_t)(g_base + ROUND_CAP_SITE);
  static int said;
  if (bs[0] != 0x48 || bs[1] != 0x8d || bs[2] != 0xbe || cs[0] != 0x81 || cs[1] != 0xfb) {
    if (!said++) logf("door: the round table is not where it was (0x141579e38); rounds are not checked");
    return;
  }
  uint32_t base = *(const uint32_t*)(bs + 3), cap = *(const uint32_t*)(cs + 2);
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* blk = owner ? (unsigned char*)owner[0x48 / 8] : 0;
  if (!blk || !cap || cap > 100000) return;
  uint32_t n = (*(const uint32_t*)(rec + 0x300) >> 19) & 0x3f, freed = 0, slots = 0;
  if (n > 0x3a) n = 0x3a;

  int held = 0;
  for (uint32_t s = 0; s < n && !held; s++)
    held = round_held(blk + base, cap, *(const uint32_t*)(rec + 0x88 + 4 * s), cid, n, 0) >= 0;
  if (!held || league_matches(cid) != 0) return;
  for (uint32_t s = 0; s < n; s++) {
    unsigned char* rd = 0;
    int used = round_held(blk + base, cap, *(const uint32_t*)(rec + 0x88 + 4 * s), cid, n, &rd);
    if (used < 0) continue;
    uint32_t w = *(uint32_t*)(rd + 0x204);
    for (int k = 0; k < ROUND_SLOTS; k++) {
      uint32_t* sl = (uint32_t*)(rd + 4 + 0x20 * k);
      sl[0] = sl[1] = sl[2] = 0xffffffffu;
      for (int j = 3; j < 8; j++) sl[j] = 0x07f7ffffu;
    }
    *(uint32_t*)(rd + 0x204) = w & 0xfc000000u;
    freed++; slots += used;
  }
  if (freed)
    logf("door(%u): %u of %u round(s) still held last season's slots (%u, no match of it left) -- set free",
         cid, freed, n, slots);
}

static int sc128_door(uint16_t cid, uint64_t ret)
{
  if (ret != g_base + BLD_RET_RVA) return 0;
  for (int i = 0; i < g_njuly; i++)
    if (g_july_extra[i] == cid && g_july_skip[i]) {
      g_stat[6]++;
      logf("door(%u) refused by us: a first-season July super cup left off the build, instance 1 fills it tomorrow (SC128)", cid);
      return 1;
    }
  return 0;
}

#ifndef FL26_JOIN_TEST
static int col_amador_porta(uint16_t);
#endif
int door_pre(uint64_t id, uint64_t ret)
{
#ifndef FL26_JOIN_TEST
  if (col_amador_porta((uint16_t)id)) return 1;
#endif
  uint16_t cid = (uint16_t)id;
  if (sc128_door(cid, ret)) return 1;
  if (br_configured && (cid <= 1022 || fl27_new_cup(cid))) {
    HMODULE layer = GetModuleHandleA("fl26brasil.dll");
    typedef int (*cup_gate_fn)(uint32_t, uint32_t);
    cup_gate_fn cup_gate = layer ? (cup_gate_fn)(void*)GetProcAddress(layer,
        cid == 31 ? "fl26_swiss_brcup_blocks_legacy" : "fl26_swiss_brregional_blocks_legacy") : 0;
    int date = cup_gate ? game_date() : -1;
    if (date >= 0 && cup_gate(cid, (unsigned)date / 365)) return 1;
  }
  free_stale_rounds(cid);
  seed_field_blocks(cid);
  calendar_cup_field(cid);
  if (ours(cid) || (br_configured && (cid == br_top || cid == br_second))) {
    timeline_check("door", 0);
    rg_reapply(cid);
    br_state_reapply(cid);
  }
  if (ours(cid)) { canon_listed(cid); count_listed(cid); }
  if (ours(cid) && rlate_door(cid)) return 1;
  if (ours(cid) && rg_all_pool(cid)) {
    logf("door(%u) refused by us: it holds only reserve-list clubs (a group that sleeps this season)", cid);
    return 1;
  }
  if (!ours(cid) || ret != g_base + BLD_RET_RVA) return 0;
  if (!g_euro_build && br_early(cid) && calyr(cid)) return 0;

  if (calyr(cid)) {
    g_stat[6]++;
    logf("door(%u) refused by us: a January-December league, it joins on day 41", cid);
    return 1;
  }

  if (g_euro_build) return 0;
  g_stat[6]++;
  logf("door(%u) refused by us: the builder asked at creation; it enters via register_all instead", cid);
  return 1;
}

void door_post(uint64_t id, uint64_t result, uint64_t ret)
{
  uint16_t cid = (uint16_t)id;
  g_stat[5]++;
  if (cid < 256 && g_moved_conf[cid]) moved_conf_back(cid, (result & 0xff) ? "the door said YES" : "the door said no");
  for (int i = 0; i < g_njuly; i++)
    if (g_july_extra[i] == cid) {
      if (g_july_was[i]) moved_conf_back(cid, (result & 0xff) ? "the door said YES" : "the door said no");
      logf("door(%u) -> %s  July super cup of ours", cid, (result & 0xff) ? "YES" : "no");
    }
  for (int i = 0; i < g_nbuilder_extra; i++)
    if (g_builder_extra[i] == cid) {
      if (result & 0xff) g_extra_yes[i] = 1;
      logf("door(%u) -> %s  calendar cup of ours  from %llx", cid, (result & 0xff) ? "YES" : "no",
           (unsigned long long)ret);
      if ((result & 0xff) && g_builder_league[i] && cal_real(cid) == 0)
        logf("calendar cup %u: in its season with no club -- its winner's place will fall back to a league (A-10)", cid);
    }
  if (!(result & 0xff)) g_stat[6]++;
  if (!ours(cid) && !control(cid)) return;
  if (ours(cid)) g_stat[7]++;
  if (ours(cid) && (result & 0xff) && cid < TRACK_REGS) g_door_yes[cid] = 1;
  uint32_t flags = 0, kind = 0, clubs = 0; int found = 0;
  const unsigned char* rec = find_record(cid);
  if (rec) {
    found = 1;
    flags = *(const uint32_t*)(rec + 0x304); kind = *(const uint32_t*)(rec + 0x84);
    clubs = (*(const uint32_t*)(rec + 0x308) >> 16) & 0x7f;
  }
  logf("door(%u) -> %s  %s flag %s kind %u clubs %u  from %llx", cid, (result & 0xff) ? "YES" : "no",
       ours(cid) ? "ours" : "ctrl", found ? (((flags >> 8) & 1) ? "on" : "OFF") : "no-record",
       kind, clubs, (unsigned long long)ret);
}

void set_pre(uint64_t rec, uint64_t flag, const uint64_t* sp)
{
  if (flag & 1) return;
  uint16_t cid = *(const uint16_t*)(uintptr_t)rec;
  if (!ours(cid)) return;
  static int n = 0;
  if (++n > 300) return;
  uint32_t clubs = (*(const uint32_t*)(uintptr_t)(rec + 0x308) >> 16) & 0x7f;
  char buf[200]; int p = 0; int hits = 0;
  for (int i = 1; i < 96 && hits < 8 && p < (int)sizeof buf - 20; i++) {
    uint64_t v = sp[i];
    if (v > g_base + 0x1000 && v < g_base + 0x2600000) {
      p += snprintf(buf + p, sizeof buf - (size_t)p, "%llx ", (unsigned long long)v); hits++;
    }
  }
  buf[p] = 0;
  logf("flag off(%u) clubs %u  from %llx  stack [%s]", cid, clubs, (unsigned long long)sp[0], buf);
}

__attribute__((naked)) void set_handler(void)
{
  __asm__ volatile(
    "push %rcx\n"
    "push %rdx\n"
    "push %r8\n"
    "push %r9\n"
    "push %r10\n"
    "push %r11\n"
    "push %rax\n"
    "sub  $0x20, %rsp\n"
    "lea  0x58(%rsp), %r8\n"
    "call set_pre\n"
    "add  $0x20, %rsp\n"
    "pop  %rax\n"
    "pop  %r11\n"
    "pop  %r10\n"
    "pop  %r9\n"
    "pop  %r8\n"
    "pop  %rdx\n"
    "pop  %rcx\n"
    "jmp  *g_tramp_set(%rip)\n");
}

static uint16_t g_close_list[MAX_LIST];
static vec16_t  g_close_vec;
vec16_t* close_pre(vec16_t* in)
{
  if (!in || !in->b || in->e < in->b) return in;
  int n = (int)(in->e - in->b), k = 0, dropped = 0;
  if (n > MAX_LIST) return in;

  for (int j = 0; j < n; j++) if (in->b[j] == 2) return in;
  char buf[200]; int p = 0; buf[0] = 0;
  for (int j = 0; j < n; j++) {
    uint16_t id = in->b[j];
    if (ours(id)) {
      dropped++;
      if (p < (int)sizeof buf - 8) p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", id);
      continue;
    }
    g_close_list[k++] = id;
  }
  if (!dropped) return in;
  g_close_vec.b = g_close_list; g_close_vec.e = g_close_list + k; g_close_vec.c = g_close_list + MAX_LIST;
  logf("new-year close: %d ids, kept ours out of it: [%s]", n, buf);
  return &g_close_vec;
}

__attribute__((naked)) void close_handler(void)
{
  __asm__ volatile(
    "push %rbx\n"
    "push %rbp\n"
    "push %rsi\n"
    "push %rdi\n"
    "sub  $0x28, %rsp\n"
    "mov  %rcx, %rbx\n"
    "mov  %rdx, %rcx\n"
    "call close_pre\n"
    "mov  %rax, %rdx\n"
    "mov  %rbx, %rcx\n"
    "call *g_tramp_close(%rip)\n"
    "add  $0x28, %rsp\n"
    "pop  %rdi\n"
    "pop  %rsi\n"
    "pop  %rbp\n"
    "pop  %rbx\n"
    "ret\n");
}

__attribute__((naked)) void bld_handler(void)
{
  __asm__ volatile(
    "push %rbx\n"
    "push %rbp\n"
    "push %rsi\n"
    "push %rdi\n"
    "sub  $0x28, %rsp\n"
    "mov  %rcx, %rbx\n"
    "mov  %rdx, %rsi\n"
    "mov  %r8,  %rdi\n"
    "call bld_pre\n"
    "mov  %rax, %r8\n"
    "mov  %rbx, %rcx\n"
    "mov  %rsi, %rdx\n"
    "call *g_tramp_bld(%rip)\n"
    "add  $0x28, %rsp\n"
    "pop  %rdi\n"
    "pop  %rsi\n"
    "pop  %rbp\n"
    "pop  %rbx\n"
    "ret\n");
}

__attribute__((naked)) void door_handler(void)
{
  __asm__ volatile(
    "push %rbx\n"
    "push %rbp\n"
    "push %rsi\n"
    "push %rdi\n"
    "sub  $0x28, %rsp\n"
    "mov  %rcx, %rdi\n"
    "mov  %rdx, %rsi\n"
    "movzx %si, %ecx\n"
    "mov  0x48(%rsp), %rdx\n"
    "call door_pre\n"
    "test %eax, %eax\n"
    "jnz  1f\n"
    "mov  %rdi, %rcx\n"
    "mov  %rsi, %rdx\n"
    "call *g_tramp_door(%rip)\n"
    "mov  %rax, %rbx\n"
    "movzx %si, %ecx\n"
    "mov  %rax, %rdx\n"
    "mov  0x48(%rsp), %r8\n"
    "call door_post\n"
    "mov  %rbx, %rax\n"
    "jmp  2f\n"
    "1:\n"
    "xor  %eax, %eax\n"
    "2:\n"
    "add  $0x28, %rsp\n"
    "pop  %rdi\n"
    "pop  %rsi\n"
    "pop  %rbp\n"
    "pop  %rbx\n"
    "ret\n");
}

__attribute__((naked)) void join_handler(void)
{
  __asm__ volatile(
    "push %rbx\n"
    "push %rbp\n"
    "push %rsi\n"
    "push %rdi\n"
    "sub  $0x28, %rsp\n"
    "mov  %rcx, %rbx\n"
    "mov  %rdx, %rcx\n"
    "call join_pre\n"
    "mov  %rax, %rdx\n"
    "mov  %rbx, %rcx\n"
    "call *g_tramp_join(%rip)\n"
    "add  $0x28, %rsp\n"
    "pop  %rdi\n"
    "pop  %rsi\n"
    "pop  %rbp\n"
    "pop  %rbx\n"
    "ret\n");
}

__attribute__((naked)) void reg_handler(void)
{
  __asm__ volatile(
    "push %rbx\n"
    "push %rbp\n"
    "push %rsi\n"
    "push %rdi\n"
    "sub  $0x28, %rsp\n"
    "mov  %rcx, %rbx\n"
    "mov  %rdx, %rsi\n"
    "mov  %r8,  %rdi\n"
    "mov  0x48(%rsp), %rdx\n"
    "mov  0x78(%rsp), %r8\n"
    "call reg_pre\n"
    "mov  %rbx, %rcx\n"
    "mov  0x48(%rsp), %rdx\n"
    "call reg_fix_pre\n"
    "mov  %rbx, %rcx\n"
    "mov  %rsi, %rdx\n"
    "mov  %rdi, %r8\n"
    "call *g_tramp_reg(%rip)\n"
    "movzx %al, %r8d\n"
    "mov  %rbx, %rcx\n"
    "mov  0x48(%rsp), %rdx\n"
    "call reg_post\n"
    "add  $0x28, %rsp\n"
    "pop  %rdi\n"
    "pop  %rsi\n"
    "pop  %rbp\n"
    "pop  %rbx\n"
    "ret\n");
}

#define CTABLE_RVA   0x1579b90
#define SETCLUBS_RVA 0x1522b50
#define CLUBREC_RVA  0x14bca80
#define NOPARENT_RVA 0x351ae44
#define CLUB_SLOT_READER_RVA 0xb08f6b
#define CAL_MAXCLUBS 48
typedef struct { uint32_t* b; uint32_t* e; uint32_t* c; } vec32_t;
typedef void (*setclubs_fn)(uint64_t id, vec32_t* v, uint64_t flag);
typedef unsigned char* (*ctable_fn)(uint64_t id);
typedef unsigned char* (*clubrec_fn)(unsigned char* block, uint64_t handle);
#define MAX_CPAIR 64
typedef struct { uint16_t up, low; uint8_t n; } cpair_t;
static cpair_t g_cpair[MAX_CPAIR]; static int g_ncpair = 0;
static uint8_t g_cpair_done[MAX_CPAIR];
typedef struct { uint16_t year; uint32_t entrant, withdrawal; } auf_permit_t;
static auf_permit_t auf_permits[16];
static unsigned auf_permit_count;
__declspec(dllexport) int fl26_join_auf_licencas(const uint32_t* v,int n)
{
  if(!v || n!=3 || v[0]<2027 || v[0]>2999 || !(v[1] || v[2]) || v[1]==v[2] ||
     v[1]>=0x3ffff || v[2]>=0x3ffff)return 0;
  unsigned i=0;
  while(i<auf_permit_count && auf_permits[i].year!=v[0])i++;
  if(i==auf_permit_count){if(i==16)return 0;auf_permit_count++;}
  auf_permits[i]=(auf_permit_t){(uint16_t)v[0],v[1],v[2]};
  return 1;
}
static int auf_poupado;
static auf_permit_t auf_permit(int year)
{
  if(year==auf_poupado)return (auf_permit_t){0};
  for(unsigned i=0;i<auf_permit_count;i++)if(auf_permits[i].year==year)return auf_permits[i];
  return (auf_permit_t){0};
}
static int simon_moved, colombia_moved, lpf_moved, asc_ec_moved, apf_bc_moved, pa_moved, apf_int_moved;
static int anfa_moved, ar_moved, ch1_moved;
static int col_amador_moved;
static uint32_t n_anfa[33];
static int ar_exchanged(uint16_t id)
{
  return ar_moved && (id==30 || (id>=333 && id<=335) || id==56320 || id==63000 || id==63001);
}

static int moved_by(uint16_t id)
{
  int m = 0;
  if (ar_exchanged(id)) m |= 1;
  if (anfa_moved && (id==325 || id==339 || id==427)) m |= 2;
  if (ch1_moved && (id==67 || id==338)) m |= 4;
  if (apf_int_moved && (id==342 || id==343)) m |= 8;
  if (pa_moved && (id==56320 || id==63000 || id==63001)) m |= 16;
  if (apf_bc_moved && (id==343 || id==62464)) m |= 32;
  if (asc_ec_moved && (id==341 || id==62991 || id==62992)) m |= 64;
  if (lpf_moved && (id==30 || id==333 || id==334)) m |= 128;
  if (colombia_moved && (id==119 || id==168 || id==169 || id==340)) m |= 256;
  if (simon_moved && (id==223 || id==429 || id==1453 || id==2477)) m |= 512;

  if (col_amador_moved && (id==428 || id==58368 || id==60416 || (id>=63089 && id<=63094))) m |= 1024;
  return m;
}
static int cal_exchanged(uint16_t id)
{
  if (moved_by(id)) return 1;
  for (int i = 0; i < g_ncpair; i++) if (g_cpair_done[i] && (g_cpair[i].up == id || g_cpair[i].low == id || (id==5120 && g_cpair[i].low==17408))) return 1;
  return 0;
}

__declspec(dllexport) int fl26_join_pair_moved(uint32_t up, uint32_t low)
{
  uint16_t a = (uint16_t)up, b = (uint16_t)low;
  if (moved_by(a) & moved_by(b)) return 1;
  for (int i = 0; i < g_ncpair; i++)
    if (g_cpair_done[i] && ((g_cpair[i].up == a && g_cpair[i].low == b) || (g_cpair[i].up == b && g_cpair[i].low == a))) return 1;
  return 0;
}

typedef int (*eligible_fn)(uint32_t h);

static int cal_whole(const uint8_t* p, int r)
{
  int lo = 255, hi = 0;
  for (int k = 0; k < r; k++) { if (p[k] < lo) lo = p[k]; if (p[k] > hi) hi = p[k]; }
  int gap = hi / 8 > 2 ? hi / 8 : 2;
  return lo > 0 && hi - lo <= gap;
}
static int cal_swap(const uint32_t* ta, const uint8_t* pa, int ra, uint32_t* la, int* na,
                    const uint32_t* tb, const uint8_t* pb, int rb, uint32_t* lb, int* nb,
                    int n, eligible_fn eligible, uint32_t* down, uint32_t* up)
{
  if (n <= 0) return 0;
  if (ra < *na || rb < *nb || ra < 2 || rb < 2) return -1;
  if (!cal_whole(pa, ra) || !cal_whole(pb, rb)) return -1;
  if (n >= ra || n >= rb) return 0;
  int nd = 0, nu = 0;
  for (int k = ra - n; k < ra; k++) down[nd++] = ta[k];
  for (int k = 0; k < rb && nu < n; k++) if (!eligible || eligible(tb[k])) up[nu++] = tb[k];
  if (nu < n) return 0;
  for (int i = 0; i < n; i++) {
    int ia = -1, ib = -1;
    for (int j = 0; j < *na; j++) if (la[j] == down[i]) ia = j;
    for (int j = 0; j < *nb; j++) if (lb[j] == up[i]) ib = j;
    if (ia < 0 || ib < 0) return -2;
  }
  for (int i = 0; i < n; i++) {
    for (int j = 0; j < *na; j++) if (la[j] == down[i]) { la[j] = up[i]; break; }
    for (int j = 0; j < *nb; j++) if (lb[j] == up[i]) { lb[j] = down[i]; break; }
  }
  return n;
}

#include "primera_bc_join.h"

#ifndef FL26_JOIN_TEST
static int cal_eligible(uint32_t h)
{
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* blk = owner ? (unsigned char*)owner[0x48 / 8] : 0;
  unsigned char* c = blk ? ((clubrec_fn)(uintptr_t)(g_base + CLUBREC_RVA))(blk, h) : 0;
  return c && *(const uint32_t*)(c + 0x628) == *(const uint32_t*)(uintptr_t)(g_base + NOPARENT_RVA);
}
static int cal_table(uint16_t id, uint32_t* club, uint8_t* played)
{
  unsigned char* t = ((ctable_fn)(uintptr_t)(g_base + CTABLE_RVA))(id);
  uint32_t rows = t ? *(const uint32_t*)(t + 0x3c0) : 0;
  if (!t || rows > CAL_MAXCLUBS) return 0;
  for (uint32_t k = 0; k < rows; k++) { club[k] = *(const uint32_t*)(t + k * 20); played[k] = t[k * 20 + 0x0f]; }
  return (int)rows;
}
static int cal_list(uint16_t id, uint32_t* out)
{
  const unsigned char* rec = find_record(id);
  if (!rec) return -1;
  int n = 0;
  while (n < CAL_MAXCLUBS && *(const uint32_t*)(rec + 0x170 + n * 4) != 0xffffffffu) { out[n] = *(const uint32_t*)(rec + 0x170 + n * 4); n++; }
  return n;
}

static int cal_real(uint16_t id)
{
  uint32_t buf[CAL_MAXCLUBS];
  int n = cal_list(id, buf), k = 0;
  for (int j = 0; j < n; j++) k += (buf[j] >> 14) != 0 && (buf[j] >> 14) != 0x3ffffu;
  return n < 0 ? -1 : k;
}

static int club_same(uint32_t a, uint32_t b) { return (a >> 14) && (b >> 14) ? (a >> 14) == (b >> 14) : a == b; }
static int club_find(const uint32_t* l, int n, uint32_t h) { for (int j = 0; j < n; j++) if (club_same(l[j], h)) return j; return -1; }

static void calendar_cup_field(uint16_t cup)
{

  uint32_t clubs[CAL_MAXCLUBS], current[CAL_MAXCLUBS];
  if (cup < 1024 && g_chain_cup_field[cup] && cal_real(cup) != 0) return;
  for (int i = 0; i < g_nbuilder_extra; i++) {
    if (g_builder_extra[i] != cup || !g_builder_league[i] || g_extra_yes[i]) continue;
    const unsigned char* rec = find_record(cup);
    if (!rec || (has_rounds(rec) && league_matches(cup) != 0)) return;
    int n = cal_list(g_builder_league[i], clubs);
    if (n <= 0) {
      logf("calendar cup %u: league %u has no club to give it -- the cup stays empty (A-10)", cup, g_builder_league[i]);
      return;
    }
    int used = cal_list(cup, current);
    if (used == n && !memcmp(clubs, current, n * sizeof(*clubs))) return;
    vec32_t entries = {clubs, clubs + n, clubs + CAL_MAXCLUBS};
    ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(cup, &entries, 1);
    logf("calendar cup %u: %d clubs from league %u", cup, n, g_builder_league[i]);
    return;
  }
}

#define RG_MAX 64
#define RH_MAX 640
#define RM_MAX 64
#define RTI_MAX 16
#define RR_MAX 128
#define RCL_MAX 640
typedef struct { uint16_t reg; uint8_t tier, size, up, down, slot; uint8_t flags; } rgrp_t;

#define RGF_HOME  1
#define RGF_EMPTY 2
#define RGF_EXT   4
#define RDN_MAX 32
static uint16_t g_rdn_reg[RDN_MAX], g_rdn_year[RDN_MAX]; static uint8_t g_rdn_down[RDN_MAX]; static int g_nrdn = 0;
#define RPOOL_MAX 64
static uint32_t g_rpool[RPOOL_MAX]; static int g_nrpool = 0;
static rgrp_t g_rg[RG_MAX]; static int g_nrg = 0;
static uint32_t g_rh_club[RH_MAX]; static uint16_t g_rh_dist[RH_MAX]; static int g_nrh = 0;
static uint16_t g_rm_dist[RM_MAX], g_rm_g3[RM_MAX], g_rm_g2[RM_MAX]; static int g_nrm = 0;
static uint16_t g_rti_reg[RTI_MAX]; static uint8_t g_rti_tie[RTI_MAX], g_rti_win[RTI_MAX], g_rti_lose[RTI_MAX]; static int g_nrti = 0;
static uint32_t g_rr_club[RR_MAX], g_rr_parent[RR_MAX]; static int g_nrr = 0;
static int g_rg_done = 0;
typedef int (*tcupres_fn)(uint32_t reg, uint32_t tie, uint32_t* win, uint32_t* lose);

__declspec(dllexport) int fl26_join_regional(const uint32_t* v, int n)
{
  g_nrg = g_nrh = g_nrm = g_nrti = g_nrr = 0; g_rg_done = 0;
  int p = 0;
#define TAKE(k) (p + (k) <= n)
  if (!v || !TAKE(1)) return 0;
  int ng = (int)v[p++];
  for (int i = 0; i < ng && TAKE(6); i++, p += 6)
    if (g_nrg < RG_MAX) { rgrp_t* g = &g_rg[g_nrg++]; g->flags = 0; g->reg = (uint16_t)v[p]; g->tier = (uint8_t)v[p + 1]; g->size = (uint8_t)v[p + 2];
                          g->up = (uint8_t)v[p + 3]; g->down = (uint8_t)v[p + 4]; g->slot = (uint8_t)v[p + 5]; }
  if (!TAKE(1)) return g_nrg;
  int nh = (int)v[p++];
  for (int i = 0; i < nh && TAKE(2); i++, p += 2)
    if (g_nrh < RH_MAX) { g_rh_club[g_nrh] = v[p] << 14; g_rh_dist[g_nrh] = (uint16_t)v[p + 1]; g_nrh++; }
  if (!TAKE(1)) return g_nrg;
  int nm = (int)v[p++];
  for (int i = 0; i < nm && TAKE(3); i++, p += 3)
    if (g_nrm < RM_MAX) { g_rm_dist[g_nrm] = (uint16_t)v[p]; g_rm_g3[g_nrm] = (uint16_t)v[p + 1]; g_rm_g2[g_nrm] = (uint16_t)v[p + 2]; g_nrm++; }
  if (!TAKE(1)) return g_nrg;
  int nt = (int)v[p++];
  for (int i = 0; i < nt && TAKE(4); i++, p += 4)
    if (g_nrti < RTI_MAX) { g_rti_reg[g_nrti] = (uint16_t)v[p]; g_rti_tie[g_nrti] = (uint8_t)v[p + 1];
                            g_rti_win[g_nrti] = (uint8_t)v[p + 2]; g_rti_lose[g_nrti] = (uint8_t)v[p + 3]; g_nrti++; }
  if (!TAKE(1)) return g_nrg;
  int nr = (int)v[p++];
  for (int i = 0; i < nr && TAKE(2); i++, p += 2)
    if (g_nrr < RR_MAX) { g_rr_club[g_nrr] = v[p] << 14; g_rr_parent[g_nrr] = v[p + 1] << 14; g_nrr++; }
#undef TAKE
  logf("regional pyramid: %d league(s), %d home(s), %d district map(s), %d tie rule(s), %d reserve side(s)",
       g_nrg, g_nrh, g_nrm, g_nrti, g_nrr);
  return g_nrg;
}

__declspec(dllexport) int fl26_join_rflags(const uint32_t* v, int n)
{
  int k = 0;
  for (int i = 0; v && i + 1 < n; i += 2)
    for (int g = 0; g < g_nrg; g++) if (g_rg[g].reg == v[i]) { g_rg[g].flags = (uint8_t)v[i + 1]; k++; }
  logf("regional pyramid: flags on %d league(s)", k);
  return k;
}

__declspec(dllexport) int fl26_join_rdown(const uint32_t* v, int n)
{
  g_nrdn = 0;
  for (int i = 0; v && i + 2 < n && g_nrdn < RDN_MAX; i += 3) {
    g_rdn_reg[g_nrdn] = (uint16_t)v[i]; g_rdn_year[g_nrdn] = (uint16_t)v[i + 1]; g_rdn_down[g_nrdn] = (uint8_t)v[i + 2]; g_nrdn++;
  }
  logf("regional pyramid: %d down rule(s) by season", g_nrdn);
  return g_nrdn;
}

__declspec(dllexport) int fl26_join_rpool(const uint32_t* v, int n)
{
  g_nrpool = 0;
  for (int i = 0; v && i < n && g_nrpool < RPOOL_MAX; i++) g_rpool[g_nrpool++] = v[i] << 14;
  logf("regional pyramid: a reserve list of %d club(s)", g_nrpool);
  return g_nrpool;
}

#define RSH_MAX 16
static uint16_t g_rsh_reg[RSH_MAX], g_rsh_from[RSH_MAX]; static uint8_t g_rsh_clubs[RSH_MAX], g_rsh_legs[RSH_MAX]; static int g_nrsh = 0;
__declspec(dllexport) int fl26_join_rshape(const uint32_t* v, int n)
{
  g_nrsh = 0;
  for (int i = 0; v && i + 3 < n && g_nrsh < RSH_MAX; i += 4) {
    g_rsh_reg[g_nrsh] = (uint16_t)v[i]; g_rsh_from[g_nrsh] = (uint16_t)v[i + 1];
    g_rsh_clubs[g_nrsh] = (uint8_t)v[i + 2]; g_rsh_legs[g_nrsh] = (uint8_t)v[i + 3]; g_nrsh++;
  }
  logf("regional pyramid: %d league shape rule(s) by season", g_nrsh);
  return g_nrsh;
}
typedef int (*seasonyr_fn)(void);
typedef int (*promoted_fn)(uint32_t reg, uint32_t* out, int cap);
typedef int (*promoted_year_fn)(uint32_t reg, uint32_t year, uint32_t* out, int cap);
typedef struct { uint32_t club; int g, rank, tier, to, fresh; } rcl_t;
static int rg_of(uint16_t reg) { for (int i = 0; i < g_nrg; i++) if (g_rg[i].reg == reg) return i; return -1; }
static int rcl_find(const rcl_t* c, int n, uint32_t club)
{
  for (int i = 0; i < n; i++) if (club_same(c[i].club, club)) return i;
  return -1;
}
static uint16_t rh_home(uint32_t club)
{
  for (int i = 0; i < g_nrh; i++) if ((g_rh_club[i] >> 14) == (club >> 14)) return g_rh_dist[i];
  return 0;
}
static uint32_t rr_parent(uint32_t club)
{
  for (int i = 0; i < g_nrr; i++) if ((g_rr_club[i] >> 14) == (club >> 14)) return g_rr_parent[i];
  return 0;
}

static int rr_top(const rcl_t* c, int n, uint32_t club)
{
  uint32_t par = rr_parent(club);
  if (!par) return 0;
  int j = rcl_find(c, n, par);
  if (j < 0) return 0;
  int pt = c[j].tier;
  int top = pt + 1;
  if (pt <= 2 && top < 3) top = 3;
  return top;
}
static int rg_count(const rcl_t* c, int n, int g) { int k = 0; for (int i = 0; i < n; i++) k += c[i].to == g; return k; }

static int rg_place(const rcl_t* c, int n, int i, int t, const int* targets)
{
  if (targets[c[i].g] >= 0 && g_rg[c[i].g].tier == t && !(g_rg[c[i].g].flags & RGF_HOME) && !c[i].fresh)
    return c[i].g;
  uint16_t home = rh_home(c[i].club), want = 0;
  if (home) {
    int ht = -1;
    for (int g = 0; g < g_nrg; g++) if (g_rg[g].reg == home) ht = g_rg[g].tier;
    if (t == ht) want = home;
    else for (int m = 0; m < g_nrm; m++) if (g_rm_dist[m] == home) want = t == ht - 1 ? g_rm_g3[m] : t == ht - 2 ? g_rm_g2[m] : 0;
  }
  int best = -1, bestn = 1 << 30;
  for (int g = 0; g < g_nrg; g++) {
    if (g_rg[g].tier != t || targets[g] < 0) continue;
    if (g_rg[g].reg == want && (!targets[g] || rg_count(c, n, g) < targets[g])) return g;
    int k = rg_count(c, n, g);
    if (k < bestn) { bestn = k; best = g; }
  }
  return best;
}

static uint32_t g_rgl_cl[RG_MAX][CAL_MAXCLUBS]; static int g_rgl_n[RG_MAX]; static int g_rgl_on = 0, g_rgl_season = -1;

static void rg_shape(int g, int season, const char* when)
{
  if (season <= 0) return;
  int best = -1;
  for (int k = 0; k < g_nrsh; k++)
    if (g_rsh_reg[k] == g_rg[g].reg && g_rsh_from[k] <= season + 1 && (best < 0 || g_rsh_from[k] > g_rsh_from[best])) best = k;
  if (best < 0) return;
  unsigned char* rec = (unsigned char*)find_record(g_rg[g].reg);
  if (!rec) return;
  uint32_t a = *(uint32_t*)(rec + 0x308), b = *(uint32_t*)(rec + 0x30c);
  uint32_t na = (a & ~(7u << 29)) | ((uint32_t)(g_rsh_legs[best] & 7) << 29), nb = (b & ~0x7fu) | (g_rsh_clubs[best] & 0x7f);
  if (na == a && nb == b) return;
  *(uint32_t*)(rec + 0x308) = na; *(uint32_t*)(rec + 0x30c) = nb;
  logf("%s: regional -- league %u set to %u clubs, %u meeting(s) for the season after %d (was %u, %u)", when, g_rg[g].reg,
       (unsigned)g_rsh_clubs[best], (unsigned)g_rsh_legs[best], season, (unsigned)(b & 0x7f), (unsigned)(a >> 29));
}

static const uint16_t* g_rg_all = 0; static int g_rg_nall = 0;

typedef int (*br_result_fn)(uint32_t year, uint32_t* out, int cap);
typedef int (*br_closed_order_fn)(uint32_t reg, uint32_t year, const uint32_t* clubs,
                                  int n, int games, uint32_t* order);

static int br_assign_b_playoffs(rcl_t* clubs, int n, HMODULE swiss, int year)
{
  int a = rg_of(br_top), b = rg_of(br_second);
  if (a < 0 || b < 0 || g_rg[b].tier != g_rg[a].tier + 1) return 0;
  br_result_fn winners = (br_result_fn)(void*)GetProcAddress(swiss, "fl26_swiss_br_b_winners");
  uint32_t win[2];
  if (!winners || winners(year, win, 2) != 2 || club_same(win[0], win[1])) return 0;
  static const int high[] = {3, 4}, low[] = {6, 5};
  int place[2];
  for (int i = 0; i < 2; i++) {
    int k = rcl_find(clubs, n, win[i]);
    if (k < 0 || clubs[k].g != b || (clubs[k].rank != high[i] && clubs[k].rank != low[i])) return 0;
    place[i] = k;
  }
  for (int i = 0; i < 2; i++) clubs[place[i]].tier = g_rg[a].tier;
  return 1;
}

static int br_assign_d_field(rcl_t* clubs, int* n, HMODULE swiss, int completed_year, int next_year,
                             int division_c, int division_d)
{
  uint32_t blocked[68], down[6], last32[32], field[BRD_TEAMS];
  unsigned nb = 0, nd = 0;
  int first_group = -1;
  for (int g = 0; g < g_nrg; g++)
    if (g_rg[g].tier == division_d) { first_group = g; break; }
  if (first_group < 0) return 0;
  for (int i = 0; i < *n; i++) {
    if (clubs[i].tier < division_d) {
      if (nb == 68) return 0;
      blocked[nb++] = clubs[i].club >> 14;
    } else if (g_rg[clubs[i].g].tier == division_c) {
      if (nd == 6) return 0;
      down[nd++] = clubs[i].club >> 14;
    }
  }
  if (nb != (next_year == 2027 && !br_opening_year ? 64u : 68u) || (nd != 2 && nd != 6)) return 0;
  br_result_fn source = (br_result_fn)(void*)GetProcAddress(swiss, "fl26_swiss_sdko_last32");
  if (!source || source(completed_year, last32, 32) != 32 ||
      br_make_field(next_year, blocked, nb, down, nd, last32, field) != BRD_TEAMS) return 0;
  uint32_t handles[BRD_TEAMS];
  for (int i = 0; i < BRD_TEAMS; i++) {
    int k = rcl_find(clubs, *n, field[i] << 14);
    handles[i] = k >= 0 ? clubs[k].club : club_handle(field[i] << 14, 1);
    if (!(handles[i] >> 14) || (handles[i] >> 14) != field[i]) return 0;
  }
  for (int i = 0; i < *n; i++)
    if (clubs[i].tier == division_d && !brd_contains(field, BRD_TEAMS, clubs[i].club >> 14))
      clubs[i].tier = 0;
  for (int i = 0; i < BRD_TEAMS; i++)
    if (rcl_find(clubs, *n, handles[i]) < 0) {
      if (*n == RCL_MAX) return 0;
      clubs[(*n)++] = (rcl_t){handles[i], first_group, 999, division_d, -1, 1};
    }
  return 1;
}

static int br_next_cup(HMODULE layer, unsigned year)
{
  if (!layer || !br_cup_titles[0].reg || !br_ranking_size) return 0;
  typedef int (*title_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t*);
  typedef int (*edition_fn)(uint32_t, const uint32_t*, int, const uint32_t*, unsigned);
  title_fn title = (title_fn)(void*)GetProcAddress(layer, "fl26_swiss_brcup_finalists");
  typedef int (*substitute_fn)(uint32_t, uint32_t, uint32_t, uint32_t, const uint32_t*, unsigned, uint32_t*);
  substitute_fn substitute = (substitute_fn)(void*)GetProcAddress(layer, "fl26_swiss_brcup_regional_substitute");
  edition_fn edition = (edition_fn)(void*)GetProcAddress(layer, "fl26_swiss_brcup_edition");
  if (!title || !edition) return 0;
  uint32_t input[20 + 6*4 + BRD_STATES*(4+2*BR_STATE_ROWS) + 1 + BR_RANK_MAX];
  uint32_t clubs[CAL_MAXCLUBS];
  if (cal_list(br_top, clubs) != 20) return 0;
  for (int i = 0; i < 20; i++) input[i] = clubs[i] >> 14;
  const sp_decision_t* choice=NULL;
  uint32_t taken[26];
  memcpy(taken, input, 20*sizeof(*taken));
  unsigned cursor = 20;
  for (int i = 0; i < 6; i++) {
    br_title_route_t* t = &br_cup_titles[i];
    if (title(t->reg, t->kind, t->tie, year-1, input+cursor+1) != 2) {
      logf("Brazil Cup %u: closing final missing, reg %u kind %u tie %u", year, t->reg, t->kind, t->tie);
      return 0;
    }
    unsigned candidates = 2, pos = 0;
    uint32_t* choices = input + cursor + 1;
    while (pos < candidates && brd_contains(taken, 20+i, choices[pos])) pos++;
    if (pos == candidates) {
      if (!substitute || !substitute(t->reg, t->kind, t->tie, year-1, taken, 20+i, choices+pos) ||
          brd_contains(taken, 20+i, choices[pos])) {
        logf("Brazil Cup %u: no verified eligible successor for regulation %u, tie %u", year, t->reg, t->tie);
        return 0;
      }
      candidates++;
    }
    taken[20+i] = choices[pos];
    input[cursor] = candidates;
    cursor += 1+candidates;
  }
  for (int i = 0; i < BRD_STATES; i++) {
    unsigned reg = br_cup_feds[i].reg, j = 0;
    while (j < BRD_STATES && br_federations[j].reg != reg) j++;
    if (j == BRD_STATES) {
      logf("Brazil Cup %u: regulation %u is not a federation", year, reg);
      return 0;
    }

    const br_order_t* senior = &br_cup_state_order[j];
    unsigned have = senior->year == year && senior->size <= BR_STATE_ROWS ? senior->size : 0;
    if (have < br_cup_feds[i].quota)
      logf("Brazil Cup %u: state order of regulation %u has %u of %u clubs -- the rest go by the national ranking",
           year, reg, have, (unsigned)br_cup_feds[i].quota);
    unsigned place = br_cup_selective_place[j];
    int cup_only = (br_fed_selective_flags[j] & BR_SELECTIVE_NATIONAL_CUP_ONLY) != 0;

    if (cup_only && !find_record(br_fed_selective[j])) place = 0;
    const br_order_t* cup = &br_selective_order[j];
    if (place && (cup->year != year || cup->size < place || cup->size > BR_STATE_ROWS)) {
      br_selective_missing("Cup place", year, j);
      place = 0;
    }

    const sp_decision_t* candidate = place ? sp_choice(j, year) : NULL;
    if (candidate && !sp_available(candidate, taken, 26)) {
      logf("Brazil Cup %u: the declared choice for regulation %u names a club already in -- the cup's order goes", year, reg);
      candidate = NULL;
    }
    uint32_t from_cup[2]; unsigned ncup = 0;
    if (place && cup_only && !candidate) {
      uint32_t own[6]; unsigned nown = 0, quota_own = br_cup_feds[i].quota - 1u, open = 0;
      for (unsigned k = 0; k < have && nown < quota_own && nown < 6; k++)
        if (senior->ids[k] < 0x3ffffu && !brd_contains(taken, 26, senior->ids[k])) own[nown++] = senior->ids[k];
      for (unsigned k = 0; k < 2 && k < cup->size; k++)
        if (cup->ids[k] < 0x3ffffu) {
          from_cup[ncup++] = cup->ids[k];
          open += !brd_contains(taken, 26, cup->ids[k]) && !brd_contains(own, nown, cup->ids[k]);
        }
      if (!open && ncup)
        logf("Brazil Cup %u: cup %u's winner%s already in -- the place goes by the state order", year,
             (unsigned)br_fed_selective[j], ncup > 1 ? " and runner-up" : " (no runner-up)");
      if (!ncup && !have) { br_selective_missing("Cup place", year, j); place = 0; }
      else if (!ncup) br_selective_missing("Cup place", year, j);
    }

    input[cursor++] = br_cup_feds[i].quota | (place ? 0x100u : 0u);
    input[cursor++] = have;
    memcpy(input + cursor, senior->ids, have * sizeof(uint32_t));
    cursor += have;
    if (place) {
      if(candidate){
        input[cursor++]=1;input[cursor++]=candidate->copa;choice=candidate;
      } else if (cup_only) {
        unsigned at = cursor++;
        for (unsigned k = 0; k < ncup; k++) input[cursor++] = from_cup[k];
        for (unsigned i = 0; i < have; i++)
          if (!brd_contains(from_cup, ncup, senior->ids[i])) input[cursor++] = senior->ids[i];
        input[at] = cursor - at - 1;
      } else {
        unsigned count = cup->size + 1 - place;
        input[cursor++] = count;
        memcpy(input+cursor, cup->ids+place-1, count*sizeof(uint32_t));
        cursor += count;
      }
    }
  }
  input[cursor++] = br_ranking_size;
  memcpy(input+cursor, br_ranking, br_ranking_size*sizeof(uint32_t));
  int n=(int)(cursor+br_ranking_size);
  if(choice) {
    typedef int (*qualify_fn)(const uint32_t*,int,uint32_t*,int);
    qualify_fn qualify=(qualify_fn)(void*)GetProcAddress(layer,"fl26_swiss_brcup_qualify");
    uint32_t field[128];
    if(!qualify || !sp_correct(choice,field,qualify(input,n,field,128),1))
      logf("Brazil Cup %u: the declared choice is not in the field as declared", year);
  }
  return edition(year,input,n,br_ranking,br_ranking_size);
}

static int br_next_regional_states(HMODULE layer, unsigned year)
{
  if (!layer || !br_configured) return 0;
  typedef int (*states_fn)(uint32_t, const uint32_t*, int);
  states_fn send = (states_fn)(void*)GetProcAddress(layer, "fl26_swiss_brregional_states");
  if (!send) return 0;
  uint32_t buf[BRD_STATES * (2 + BR_STATE_ROWS)];
  unsigned cursor = 0;
  for (int i = 0; i < BRD_STATES; i++) {
    const br_order_t* ord = &br_cup_state_order[i];
    if (ord->year != year || ord->size < 2 || ord->size > BR_STATE_ROWS) return 0;
    buf[cursor++] = br_federations[i].reg;
    buf[cursor++] = ord->size;
    memcpy(buf + cursor, ord->ids, ord->size * sizeof(uint32_t));
    cursor += ord->size;
  }
  return send(year, buf, (int)cursor);
}

#include "brasil_movimentos.h"

static void br_list_movements(const rcl_t* clubs, int n, int top, int year, uint32_t managed, br_movements* out)
{
  br_movements result = {0};
  int found = 0;
  for (int i = 0; i < n; i++) {
    int from = g_rg[clubs[i].g].tier - top, to = clubs[i].tier - top;
    found |= club_same(managed, clubs[i].club);
    if (from == to) continue;
    int down = from < to;
    int pair = down ? from : to;
    if (pair < 0 || pair > 2 || (down ? to - from : from - to) != 1) return;
    uint32_t* count = &result.count[pair][down];
    if (*count >= 6) return;
    result.clubs[pair][down][(*count)++] = clubs[i].club;
  }
  if (!found || result.count[0][0] != 4 || result.count[0][1] != 4 ||
      result.count[1][0] != 4 || result.count[1][1] != 4 || result.count[2][0] != 6 ||
      (result.count[2][1] != 2 && result.count[2][1] != 6)) return;
  result.season = year;
  *out = result;
}

static void regional_exchange(const uint16_t* closed, int nclosed, unsigned char* blk, uint32_t mask,
                              uint32_t managed, br_movements* preview)
{
  if (!g_nrg || (!preview && g_rg_done)) return;
  int second = br_configured ? rg_of(br_second) : -1;
  if (br_configured && (second < 0 || rg_of(br_top) < 0)) return;
  int c_tier = second < 0 ? -1 : g_rg[second].tier + 1;
  for (int i = 0; !preview && i < g_nrg; i++) {
    int in = 0;
    if (g_rg[i].flags & RGF_EXT) continue;
    if ((g_rg[i].flags & RGF_EMPTY) && rg_all_pool(g_rg[i].reg)) continue;
    for (int j = 0; j < nclosed; j++) in |= closed[j] == g_rg[i].reg;
    for (int j = 0; j < g_rg_nall && g_rg_all; j++) in |= g_rg_all[j] == g_rg[i].reg;
    if (!in) return;
  }
  HMODULE sw0 = GetModuleHandleA("fl26brasil.dll");
  if (!sw0) sw0 = GetModuleHandleA("fl26swiss.dll");
  seasonyr_fn syr = sw0 ? (seasonyr_fn)(void*)GetProcAddress(sw0, "fl26_swiss_season_year") : 0;
  promoted_fn prom = sw0 ? (promoted_fn)(void*)GetProcAddress(sw0, "fl26_swiss_promoted") : 0;
  promoted_year_fn prom_year = sw0 ? (promoted_year_fn)(void*)GetProcAddress(sw0, "fl26_swiss_promoted_year") : 0;
  br_closed_order_fn recover = sw0 ? (br_closed_order_fn)(void*)GetProcAddress(sw0, "fl26_swiss_br_closed_order") : 0;
  int season = syr ? syr() : -1;
  int match_year = season;
  {
    int best = -1;
    for (int g = 0; g < g_nrg; g++) {
      if (g_rg[g].flags & RGF_EXT) continue;
      const unsigned char* r0 = find_record(g_rg[g].reg);
      int y = r0 ? *(const uint16_t*)(r0 + 0x2fc) : -1;
      if (y >= 1900 && y < 3000 && y > best) best = y;
    }
    if (best > 0) { season = best; match_year = best + 1; }
  }
  int targets[RG_MAX];
  for (int g = 0; g < g_nrg; g++) {
    targets[g] = g_rg[g].size;
    if (br_configured && !br_opening_year && match_year == 2027 && g_rg[g].tier == c_tier)
      targets[g] = (g_rg[g].flags & RGF_EMPTY) ? -1 : 24;
  }
  rcl_t c[RCL_MAX]; int n = 0;

  for (int g = 0; g < g_nrg; g++) {
    uint32_t t[CAL_MAXCLUBS], l[CAL_MAXCLUBS]; uint8_t pl[CAL_MAXCLUBS];
    int r = cal_table(g_rg[g].reg, t, pl), m = cal_list(g_rg[g].reg, l);
    if ((m <= 0 || rg_all_pool(g_rg[g].reg)) && (g_rg[g].flags & RGF_EMPTY)) continue;
    if (m <= 0) { logf("new year: regional -- league %u has no clubs; nobody moves", g_rg[g].reg); return; }
    if (br_configured && g_rg[g].tier > c_tier && m == 7 && l[6] >> 14 == 0x3ffffu) m--;
    int games = g_rg[g].tier < c_tier ? 38 : g_rg[g].tier > c_tier ? 10 : m == 20 ? 19 : m == 24 ? 23 : 26;
    int complete = r == m;
    for (int k = 0; complete && k < r; k++) complete = pl[k] == games && club_find(l, m, t[k]) >= 0 && club_find(t, k, t[k]) < 0;
    if (br_configured && recover &&
        recover(g_rg[g].reg, season, l, m, games, t) == m) {
      r = m;
      memset(pl, games, (size_t)m);
      complete = 1;
      logf("new year: Brazil -- regulation %u: %d final positions recovered for season %d",
           g_rg[g].reg, m, season);
    }
    if (r < m || !cal_whole(pl, r) || (br_configured && !complete)) {
      logf("new year: regional -- league %u: its table is not a whole season (%d rows, %d listed); nobody moves", g_rg[g].reg, r, m);
      return;
    }
    for (int k = 0; k < r && n < RCL_MAX; k++) {
      if (club_find(l, m, t[k]) < 0) {
        if (br_configured) return;
        continue;
      }
      c[n].club = t[k]; c[n].g = g; c[n].rank = k + 1; c[n].tier = g_rg[g].tier; c[n].to = -1; c[n].fresh = 0; n++;
    }

    for (int k = 0, extra = 0; k < m && n < RCL_MAX; k++)
      if (club_find(t, r, l[k]) < 0 && rcl_find(c, n, l[k]) < 0) {
        c[n].club = l[k]; c[n].g = g; c[n].rank = r + 1 + extra++; c[n].tier = g_rg[g].tier; c[n].to = -1; c[n].fresh = 0; n++;
      }
  }

  for (int g = 0; g < g_nrg; g++) {
    int rows = 0; for (int i = 0; i < n; i++) rows += c[i].g == g;
    int down = g_rg[g].down;
    for (int k = 0; k < g_nrdn; k++) if (g_rdn_reg[k] == g_rg[g].reg && g_rdn_year[k] == season) down = g_rdn_down[k];
    if (g_rg[g].tier == c_tier && (rows == 20 || rows == 24)) down = 2;
    for (int i = 0; i < n; i++) if (c[i].g == g && c[i].rank > rows - down) c[i].tier = g_rg[g].tier + 1;
    if (g_rg[g].up == 255) {
      uint32_t up[8];
      int nu = prom_year ? prom_year(g_rg[g].reg, season, up, 8) : prom ? prom(g_rg[g].reg, up, 8) : 0;
      if (!rows && (g_rg[g].flags & RGF_EMPTY)) continue;
      int expected = g_rg[g].tier == c_tier ? 4 : 6;
      if (nu <= 0 || nu > 8 || (br_configured && nu != expected)) {
        logf("new year: regional -- league %u: missing playoff outcome in %d, registrations deferred",
             g_rg[g].reg, season);
        return;
      }
      for (int u = 0; u < nu; u++) {
        int i = rcl_find(c, n, up[u]);
        if (i >= 0 && c[i].g == g) { c[i].tier = g_rg[g].tier - 1; logf("new year: regional -- %08x up from %u (fl26swiss)", c[i].club, g_rg[g].reg); }
      }
      continue;
    }
    int left = g_rg[g].up;
    for (int rank = 1; rank <= rows && left > 0; rank++)
      for (int i = 0; i < n; i++)
        if (c[i].g == g && c[i].rank == rank) {
          int top = rr_top(c, n, c[i].club);
          if (top && g_rg[g].tier - 1 < top) break;
          c[i].tier = g_rg[g].tier - 1; left--; break;
        }
  }
  if (br_configured && (!sw0 || !br_assign_b_playoffs(c, n, sw0, season))) {
    logf("new year: Brazil -- Série B playoffs for %d incomplete", season);
    return;
  }

  HMODULE sw = GetModuleHandleA("fl26swiss.dll");
  tcupres_fn res = sw ? (tcupres_fn)(void*)GetProcAddress(sw, "fl26_swiss_tcup_result") : 0;
  for (int k = 0; k < g_nrti; k++) {
    uint32_t w = 0, l = 0;
    if (!res || !res(g_rti_reg[k], g_rti_tie[k], &w, &l)) {
      logf("new year: regional -- tie %u/%u not decided, registrations deferred", g_rti_reg[k], g_rti_tie[k]);
      return;
    }
    int iw = rcl_find(c, n, w), il = rcl_find(c, n, l);
    if (iw >= 0 && g_rti_win[k]) c[iw].tier = g_rti_win[k];
    if (il >= 0 && g_rti_lose[k]) c[il].tier = g_rti_lose[k];
    logf("new year: regional -- tie %u/%u: %08x to tier %u, %08x to tier %u", g_rti_reg[k], g_rti_tie[k], w, g_rti_win[k], l, g_rti_lose[k]);
  }

  for (int pass = 0; pass < 4; pass++)
    for (int i = 0; i < n; i++) {
      int top = rr_top(c, n, c[i].club);
      if (top && c[i].tier < top) {
        logf("new year: regional -- reserve %08x down to tier %d (its first team's tier next season)", c[i].club, top);
        c[i].tier = top;
      }
    }
  if (preview) {
    br_list_movements(c, n, g_rg[rg_of(br_top)].tier, season, managed, preview);
    return;
  }

  int maxt = 0; for (int g = 0; g < g_nrg; g++) if (g_rg[g].tier > maxt) maxt = g_rg[g].tier;
  if (br_configured && !br_assign_d_field(c, &n, sw0, season, match_year, maxt - 1, maxt)) {
    logf("new year: Brazil -- Série D eligibility for %d incomplete", match_year);
    return;
  }
  for (int t = 1; t <= maxt; t++) {
    int size = 0, fixed = 1;
    for (int g = 0; g < g_nrg; g++) if (g_rg[g].tier == t && targets[g] >= 0) {
      if (!targets[g]) fixed = 0;
      size += targets[g];
    }
    if (!fixed) continue;
    for (int guard = 0; guard < 32; guard++) {
      int have = 0; for (int i = 0; i < n; i++) have += c[i].tier == t;
      if (have == size) break;
      if (br_configured) {
        logf("new year: Brazil -- tier %d has %d clubs, expected %d", t, have, size);
        return;
      }
      int pick = -1;
      if (have < size) {
        for (int i = 0; i < n; i++)
          if (c[i].tier == t + 1 && g_rg[c[i].g].tier == t + 1) {
            int top = rr_top(c, n, c[i].club);
            if (top && t < top) continue;
            if (pick < 0 || c[i].rank < c[pick].rank) pick = i;
          }
        if (pick < 0) {
          int any = 0;
          for (int q = 0; q < g_nrpool && n < RCL_MAX; q++) {
            if (rcl_find(c, n, g_rpool[q]) >= 0) continue;
            uint32_t ph = canon_h(g_rpool[q]);
            if (!ph) { logf("new year: regional -- reserve club %08x is not in this career (no team record); passed over", g_rpool[q]); continue; }
            int g0 = -1; for (int g = 0; g < g_nrg; g++) if (g_rg[g].tier == t) { g0 = g; break; }
            if (g0 < 0) break;
            c[n].club = ph; c[n].g = g0; c[n].rank = 999; c[n].tier = t; c[n].to = -1; c[n].fresh = 1; n++;
            logf("new year: regional -- tier %d short of %d: %08x from the reserve list", t, size, ph);
            any = 1; break;
          }
          if (!any) break;
          continue;
        }
        c[pick].tier = t;
        logf("new year: regional -- tier %d short of %d: %08x (place %d) goes up as well", t, size, c[pick].club, c[pick].rank);
      } else {
        if (t == maxt) break;
        for (int i = 0; i < n; i++)
          if (c[i].tier == t && g_rg[c[i].g].tier == t && (pick < 0 || c[i].rank > c[pick].rank)) pick = i;
        if (pick < 0) break;
        c[pick].tier = t + 1;
        logf("new year: regional -- tier %d over %d: %08x (place %d) goes down as well", t, size, c[pick].club, c[pick].rank);
      }
    }
  }

  for (int i = 0; i < n; i++) if (targets[c[i].g] >= 0 && c[i].tier == g_rg[c[i].g].tier && !c[i].fresh &&
      !(g_rg[c[i].g].flags & RGF_HOME)) c[i].to = c[i].g;
  for (int i = 0; i < n; i++) if (c[i].to < 0) c[i].to = rg_place(c, n, i, c[i].tier, targets);

  for (int g = 0; g < g_nrg; g++) {
    if (targets[g] <= 0) continue;
    for (int guard = 0; guard < 16 && rg_count(c, n, g) > targets[g]; guard++) {
      int mv = -1;
      for (int i = n - 1; i >= 0 && mv < 0; i--) if (c[i].to == g && (c[i].g != g || c[i].fresh || (g_rg[g].flags & RGF_HOME))) mv = i;
      if (mv < 0) break;
      int best = -1, bestn = 1 << 30;
      for (int h = 0; h < g_nrg; h++)
        if (h != g && targets[h] >= 0 && g_rg[h].tier == g_rg[g].tier) {
          int k = rg_count(c, n, h);
          if (k < bestn) { bestn = k; best = h; }
        }
      if (best < 0) break;
      c[mv].to = best;
    }
  }
  for (int g = 0; g < g_nrg; g++) {
    int assigned = rg_count(c, n, g);
    int expected = targets[g] < 0 ? 0 : targets[g];
    if (assigned > CAL_MAXCLUBS || (targets[g] && assigned != expected)) {
      logf("new year: regional -- regulation %u has %d clubs planned, expected %d; lists not written",
           g_rg[g].reg, assigned, expected);
      return;
    }
  }

  g_rg_done = 1;
  clubrec_fn club = (clubrec_fn)(uintptr_t)(g_base + CLUBREC_RVA);
  int moved = 0;
  uint16_t slotof[RG_MAX];
  for (int g = 0; g < g_nrg; g++) {
    slotof[g] = g_rg[g].slot;
    if (g_rg[g].slot == 255) {
      slotof[g] = 0x7b;
      for (int i = 0; i < n; i++) if (c[i].g == g && c[i].to == g && !c[i].fresh) { unsigned char* rc = club(blk, c[i].club); if (rc) { slotof[g] = (uint16_t)fl26_club_slot(rc, mask); break; } }
    }
  }
  for (int i = 0; i < n; i++) {
    int dest = c[i].to;
    if (dest < 0) continue;
    int transfer = dest != c[i].g || c[i].fresh;
    if (!transfer && !(br_configured && g_rg[dest].slot != 255)) continue;
    unsigned char* rc = club(blk, c[i].club);
    if (rc && fl26_club_slot(rc, mask) != slotof[dest]) {
      fl26_assign_slot(rc, mask, slotof[dest]);
      if (!transfer) logf("Brazil: retained club %08x assigned slot %u for regulation %u", c[i].club, slotof[dest], g_rg[dest].reg);
    }
    if (!transfer) continue;
    moved++;
    logf("new year: regional -- %08x: %u (place %d) -> %u", c[i].club, g_rg[c[i].g].reg, c[i].rank, g_rg[dest].reg);
  }
  for (int g = 0; g < g_nrg; g++) {
    if (targets[g] < 0) continue;
    uint32_t lst[CAL_MAXCLUBS]; int m = 0;
    for (int i = 0; i < n && m < CAL_MAXCLUBS; i++) if (c[i].to == g) lst[m++] = c[i].club;
    vec32_t va = { lst, lst + m, lst + CAL_MAXCLUBS };
    ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(g_rg[g].reg, &va, 1);
    g_rgl_n[g] = m; memcpy(g_rgl_cl[g], lst, sizeof(uint32_t) * (size_t)m);
  }
  g_rgl_on = 1;
  logf("new year: regional pyramid -- %d club(s), %d moved, %d league(s) written", n, moved, g_nrg);
  g_rgl_season = season;
  for (int g = 0; g < g_nrg; g++) rg_shape(g, g_rgl_season, "new year");
  if (br_configured && br_cup_titles[0].reg) {
    int admitted = br_next_cup(sw0, match_year);
    logf("Brazil Cup %d: %d distinct qualified clubs saved from the closing competitions", match_year, admitted);
    int rstates = br_next_regional_states(sw0, match_year);
    logf("Brazil Regional %d: %d state ranking(s) saved for regional cups", match_year, rstates);
  }

}

__declspec(dllexport) int fl26_join_br_movements(uint32_t managed, br_movements* out, unsigned bytes)
{
  if (!br_configured || !managed || !out || bytes != sizeof(*out)) return 0;
  memset(out, 0, sizeof(*out));
  regional_exchange(0, 0, 0, 0, managed, out);
  return out->season != 0;
}

static int rg_all_pool(uint16_t cid)
{
  if (!g_nrpool) return 0;
  uint32_t l[CAL_MAXCLUBS]; int m = cal_list(cid, l);
  if (m <= 0) return 0;
  for (int i = 0; i < m; i++) {
    int in = 0;
    for (int q = 0; q < g_nrpool && !in; q++) in = club_same(l[i], g_rpool[q]);
    if (!in && cid == br_registry_reg) in = brd_contains(br_registry_ids, br_registry_size, l[i] >> 14);
    if (!in) return 0;
  }
  return 1;
}

__declspec(dllexport) void fl26_join_br_restore_slots(int force)
{
  static int last_date = -1;
  static const void* last_block;
  if (!g_base || !br_configured) return;
  int date = game_date(), second = rg_of(br_second);
  if (date < 0 || second < 0) return;
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* block = owner ? (unsigned char*)owner[0x48 / 8] : 0;
  if (!block || (!force && block == last_block && date == last_date)) return;
  unsigned mask = fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base + CLUB_SLOT_READER_RVA));
  if (mask < 255) return;
  clubrec_fn club = (clubrec_fn)(uintptr_t)(g_base + CLUBREC_RVA);
  int active = 0;
  for (int g = 0; g < g_nrg; g++) {
    const rgrp_t* group = &g_rg[g];
    int depth = group->tier - g_rg[second].tier;
    if ((depth != 1 && depth != 2) || group->slot == 255) continue;
    const unsigned char* record = find_record(group->reg);
    if (!record || *(const uint16_t*)(record + 0x2fc) != date / 365) continue;
    if ((group->flags & RGF_EMPTY) && rg_all_pool(group->reg)) continue;
    uint32_t ids[CAL_MAXCLUBS];
    int count = cal_list(group->reg, ids);
    if (count <= 0 || count >= CAL_MAXCLUBS) continue;
    active++;
    for (int i = 0; i < count; i++) {
      if (!(ids[i] >> 14) || ids[i] >> 14 == 0x3ffffu) continue;
      unsigned char* team = club(block, ids[i]);
      if (!team || *(const uint32_t*)team != ids[i]) continue;
      unsigned before = fl26_club_slot(team, mask);
      if (before == group->slot) continue;
      fl26_assign_slot(team, mask, group->slot);
      logf("Brazil: restored registration %08x in league %u, slot %u -> %u, date %d",
           ids[i], group->reg, before, group->slot, date);
    }
  }
  if (active) { last_block = block; last_date = date; }
}
static void rg_reapply(uint16_t cid)
{

  if (br_configured && !g_rgl_on) {
    int group = rg_of(cid), second = rg_of(br_second);
    if (group >= 0 && second >= 0 && g_rg[group].tier == g_rg[second].tier + 2 &&
        g_rg[group].size == 6) {
      uint32_t list[CAL_MAXCLUBS];
      if (cal_list(cid, list) == 7 && list[6] >> 14 == 0x3ffffu) {
        int valid = 1;
        for (int i = 0; i < 6; i++)
          if (!(list[i] >> 14) || list[i] >> 14 == 0x3ffffu || club_find(list, i, list[i]) >= 0) valid = 0;
        if (valid) {
          vec32_t field = {list, list + 6, list + CAL_MAXCLUBS};
          ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(cid, &field, 1);
          logf("Brazil reg %u: six distinct Serie D clubs registered before opening", cid);
        }
      }
    }
  }
  if (!g_rgl_on) return;
  for (int g = 0; g < g_nrg; g++) {
    if (g_rg[g].reg != cid || (!br_configured && (g_rg[g].flags & RGF_EXT))) continue;
    rg_shape(g, g_rgl_season, "door");
    uint32_t now[CAL_MAXCLUBS]; int m = cal_list(cid, now), same = m == g_rgl_n[g];
    for (int i = 0; same && i < m; i++) same = club_find(g_rgl_cl[g], g_rgl_n[g], now[i]) >= 0;
    if (same) return;
    uint32_t lst[CAL_MAXCLUBS]; memcpy(lst, g_rgl_cl[g], sizeof(uint32_t) * (size_t)g_rgl_n[g]);
    vec32_t va = { lst, lst + g_rgl_n[g], lst + CAL_MAXCLUBS };
    ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(cid, &va, 1);
    logf("door(%u): the regional mover's list written again -- the league held %d club(s), the mover's %d", cid, m, g_rgl_n[g]);
    return;
  }
}

#define RLATE_MAX 8
#define RLATE_CL 8
static uint16_t g_rlate[RLATE_MAX]; static uint32_t g_rlate_cl[RLATE_MAX][RLATE_CL]; static int g_rlate_n[RLATE_MAX];
static uint8_t g_rlate_open[RLATE_MAX]; static int g_nrlate = 0;
__declspec(dllexport) int fl26_join_rlate(const uint32_t* v, int n)
{
  g_nrlate = 0;
  for (int i = 0; v && i + 1 < n && g_nrlate < RLATE_MAX; ) {
    int k = g_nrlate, m = (int)v[i + 1];
    if (m < 1 || m > RLATE_CL || i + 2 + m > n) { logf("regional pyramid: rlate -- bad line at value %d", i); break; }
    g_rlate[k] = (uint16_t)v[i]; g_rlate_n[k] = m; g_rlate_open[k] = 0;
    for (int j = 0; j < m; j++) g_rlate_cl[k][j] = v[i + 2 + j] << 14;
    g_nrlate++; i += 2 + m;
  }
  logf("regional pyramid: %d league(s) entering mid-season only (rlate)", g_nrlate);
  return g_nrlate;
}
static int rlate_of(uint16_t cid) { for (int k = 0; k < g_nrlate; k++) if (g_rlate[k] == cid) return k; return -1; }
__declspec(dllexport) int fl26_join_late_open(uint32_t reg)
{
  int k = rlate_of((uint16_t)reg);
  if (k < 0) return 0;
  g_rlate_open[k] = 1;
  logf("rlate: %u opened for its mid-season entry", (unsigned)reg);
  return 1;
}

static int rlate_door(uint16_t cid)
{
  int k = rlate_of(cid);
  if (k < 0) return 0;
  if (g_rlate_open[k]) { g_rlate_open[k] = 0; logf("door(%u): a mid-season league, opened by fl26swiss -- let in", cid); return 0; }
  uint32_t now[CAL_MAXCLUBS], lst[RLATE_CL]; int m = cal_list(cid, now), nl = 0;
  for (int j = 0; j < g_rlate_n[k]; j++) { uint32_t h = canon_h(g_rlate_cl[k][j]); if (h) lst[nl++] = h; }
  int same = m == nl;
  for (int j = 0; same && j < m; j++) same = club_find(lst, nl, now[j]) >= 0;
  if (!same && nl > 0) {
    vec32_t va = { lst, lst + nl, lst + RLATE_CL };
    ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(cid, &va, 1);
    logf("door(%u): a mid-season league asleep -- its %d placeholder club(s) written back (it held %d)", cid, nl, m);
  }
  logf("door(%u) refused by us: it enters mid-season, when fl26swiss fills it", cid);
  return 1;
}

static int calendar_closing_year(int date);
static int ec_filial_eligible(uint32_t handle)
{
    unsigned id=handle>>14;
    return id!=183497 && id!=183499 && cal_eligible(handle);
}
typedef int (*ec_table_fn)(uint16_t,int,uint32_t*,uint8_t*,int);

#include "simon_movimentos.h"

#include "colombia_ascenso_join.h"
#include "chile_primera_join.h"
#include "liga_profesional_join.h"
#include "ascenso_ec_join.h"
#include "apf_bc_join.h"

#define AUF_D_MINIMO 10
static int auf_d_acesso_aberto(int nd,int edition)
{
  static int dito=-1;
  if(nd>=AUF_D_MINIMO)return 1;
  if(dito!=edition){dito=edition;logf("AUF: Divisional D with %d clubs (< %d): nobody promoted to C in %d (B07)",nd,AUF_D_MINIMO,edition);}
  return 0;
}

static uint32_t auf_c_ultimo;
static int auf_c_ultimo_ano,auf_dc_ano;
static int auf_dc_troca(uint32_t* field_c,int nc,uint32_t* field_d,int nd,uint32_t sobe,uint32_t desce)
{
  int k=club_find(field_d,nd,sobe),u=desce?club_find(field_c,nc,desce):-1;
  if(k<0 || u<0 || club_find(field_c,nc,sobe)>=0 || club_find(field_d,nd,desce)>=0)return 0;
  uint32_t promovido=field_d[k];
  field_d[k]=field_c[u];
  field_c[u]=promovido;
  return 1;
}

static void cal_exchange(const uint16_t* closed, int nclosed)
{
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* blk = owner ? (unsigned char*)owner[0x48 / 8] : 0;
  if (!blk) return;
  uint32_t mask = fl26_slot_mask((const unsigned char*)(uintptr_t)(g_base + CLUB_SLOT_READER_RVA));
  if (!mask) { logf("new year: unsupported club slot layout"); return; }
  clubrec_fn club = (clubrec_fn)(uintptr_t)(g_base + CLUBREC_RVA);
  if (!simon_moved && simon_apply(closed,nclosed,blk,mask,club)) simon_moved=1;
  for (int i = 0; i < g_ncpair; i++) {
    cpair_t* p = &g_cpair[i];
    int has_up = 0, has_low = 0;
    for (int j = 0; j < nclosed; j++) { has_up |= closed[j] == p->up; has_low |= closed[j] == p->low; }
    if (!has_up || !has_low || g_cpair_done[i] || ar_exchanged(p->up) || ar_exchanged(p->low)) continue;
    uint32_t ta[CAL_MAXCLUBS], tb[CAL_MAXCLUBS], la[CAL_MAXCLUBS], lb[CAL_MAXCLUBS], down[CAL_MAXCLUBS], up[CAL_MAXCLUBS];
    uint8_t pa[CAL_MAXCLUBS], pb[CAL_MAXCLUBS];
    int ra=-1, rb=-1, apf_prof=0;
    uint32_t apf_fecho[4];
    eligible_fn eligible=cal_eligible;
    if (p->up==342 && p->low==343) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      typedef int (*apf_read_fn)(int,uint32_t*,int);
      apf_read_fn read=layer?(apf_read_fn)(void*)GetProcAddress(layer,"fl26_swiss_apf_intermedia_fechamento"):NULL;
      if (read && read(calendar_closing_year(game_date())-1,NULL,0)>=0) continue;
    }
    if (p->up==225 && p->low==342 && p->n==2) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      typedef int (*apf_read_fn)(int,uint32_t*,int);
      apf_read_fn read=layer?(apf_read_fn)(void*)GetProcAddress(layer,"fl26_swiss_apf_prof_fechamento"):NULL;
      if (read) {
        if (read(calendar_closing_year(game_date())-1,apf_fecho,4)!=4) continue;
        apf_prof=1;
      }
    }
    if (p->up==224 && p->low==341) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      ec_table_fn final=layer?(ec_table_fn)(void*)GetProcAddress(layer,"fl26_swiss_ec_table"):NULL;
      if(final) {
        int year=calendar_closing_year(game_date())-1;
        ra=final(p->up,year,ta,pa,CAL_MAXCLUBS);
        rb=final(p->low,year,tb,pb,CAL_MAXCLUBS);
        if(rb>0) {
          eligible=ec_filial_eligible;
          unsigned count=0;
          for(int j=0;j<rb && j<6;j++)count+=eligible(tb[j])!=0;
          if(count<p->n)continue;
        }
      }
    }
    if(p->up==228 && p->low==346 && p->n==1) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      ec_table_fn read=layer?(ec_table_fn)(void*)GetProcAddress(layer,"fl26_swiss_ven_table"):NULL;
      if(read){
        int year=calendar_closing_year(game_date())-1;
        rb=read(p->low,year,tb,pb,CAL_MAXCLUBS);
        if(rb==-2){g_cpair_done[i]=1;continue;}
        if(rb>=0) {
          ra=read(p->up,year,ta,pa,CAL_MAXCLUBS);
          if(ra<=0 || rb==0)continue;
          eligible=NULL;
        }
      }
    }
    if(p->up==345 && p->low==17408) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      ec_table_fn read=layer?(ec_table_fn)(void*)GetProcAddress(layer,"fl26_swiss_auf_table"):NULL;
      if(!read || p->n!=2)continue;
      int year=calendar_closing_year(game_date())-1;
      ra=read(p->up,year,ta,pa,CAL_MAXCLUBS);
      rb=read(p->low,year,tb,pb,CAL_MAXCLUBS);
      if(ra<=0 || rb<=0)continue;
      eligible=NULL;
      auf_c_ultimo=tb[rb-1];auf_c_ultimo_ano=year;
    }

    int anfa_rule=0;
    uint32_t anfa_cai[2]={0,0},anfa_sobe[2]={0,0};
    if (p->up==325 && p->low==427) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      typedef int (*anfa_read_fn)(int,uint32_t*,int);
      anfa_read_fn anfa=layer?(anfa_read_fn)(void*)GetProcAddress(layer,"fl26_swiss_anfa_movimentos"):NULL;
      int year=calendar_closing_year(game_date())-1;
      uint32_t v[17];

      if (anfa && anfa(year,NULL,0)>=0) {
        if (n_anfa[0]==(uint32_t)(year+1)) continue;
        if (p->n!=2 || anfa(year,v,17)!=17 || anfa_regra_estavel(427,NULL,v,anfa_cai,anfa_sobe)!=2) {
          logf("new year: 325<->427 %d -- ANFA movements missing, nobody moves",year);
          continue;
        }
        anfa_rule=1;
      }
    }
    uint32_t segunda[3], ascenso[16];
    int chile=0;
    if ((p->up==338 && p->low==339) || (p->up==339 && p->low==325)) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      typedef int (*ch_read_fn)(int,uint32_t*,int);
      ch_read_fn ler=layer?(ch_read_fn)(void*)GetProcAddress(layer,"fl26_swiss_ch3_fechamento"):NULL;
      int year=calendar_closing_year(game_date())-1;
      int situacao=ler?ler(year,segunda,3):-1;
      if (situacao>=0 && p->low==325) {

        typedef int (*anfa_read_fn)(int,uint32_t*,int);
        anfa_read_fn anfa=(anfa_read_fn)(void*)GetProcAddress(layer,"fl26_swiss_anfa_movimentos");
        uint32_t v[17];
        if (n_anfa[0]==(uint32_t)(year+1)) continue;
        if (p->n!=2 || situacao!=3 || !anfa || anfa(year,v,17)!=17 || anfa_regra_estavel(325,segunda,v,anfa_cai,anfa_sobe)!=2) {
          logf("new year: 339<->325 %d -- Segunda closing %d/3 or ANFA movements missing, nobody moves",year,situacao);
          continue;
        }
        anfa_rule=1;
      } else if (situacao>=0) {

        if (p->n!=1 || situacao!=3) continue;
        ch_read_fn topo=(ch_read_fn)(void*)GetProcAddress(layer,"fl26_swiss_ch_ascenso_order");
        if (!topo || topo(year,ascenso,16)!=16) continue;
        chile=1;
      }
    }
    if (p->up==168 && p->low==340) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      typedef int (*col_reader)(int,uint32_t*,int);
      col_reader ler=layer?(col_reader)(void*)GetProcAddress(layer,"fl26_swiss_col_virada"):NULL;
      if (ler && ler(calendar_closing_year(game_date())-1,NULL,0)>=0) continue;
    }
    if (p->up==30 && (p->low==333 || p->low==334)) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      if (layer && GetProcAddress(layer,"fl26_swiss_lpf_descensos")) continue;
    }
    int uruguai=p->up==227 && p->low==345 && p->n==3;
    int metro=p->up==335 && p->low==56320 && p->n==2;
    int peru=p->up==226 && p->low==344 && p->n==2;

    int nacional=p->up==334 && p->low==335 && p->n==2;
    if (!uruguai && !metro && !peru && !chile && !apf_prof && !nacional && !anfa_rule && ra<0) ra=cal_table(p->up,ta,pa);
    if (!uruguai && !metro && !peru && !chile && !apf_prof && !nacional && !anfa_rule && rb<0) rb=cal_table(p->low,tb,pb);
    int na = cal_list(p->up, la), nb = cal_list(p->low, lb);
    if (na <= 0 || nb <= 0 || (!uruguai && !metro && !peru && !chile && !apf_prof && !nacional && !anfa_rule && (ra <= 0 || rb <= 0))) {
      logf("new year: %u<->%u -- no table or no clubs (%d/%d rows, %d/%d clubs), nobody moves", p->up, p->low, ra, rb, na, nb);
      continue;
    }

    unsigned char* sa = club(blk, la[0]); unsigned char* sb = club(blk, lb[0]);
    uint32_t slot_up = sa ? fl26_club_slot(sa, mask) : 0x7b, slot_low = sb ? fl26_club_slot(sb, mask) : 0x7b;
    int r;
    if (apf_prof) {
      if (na!=12 || nb!=16) continue;
      r=cal_swap_selected(la,na,lb,nb,apf_fecho+2,apf_fecho,down,up,2);
    } else if (chile) {
      if (na!=16 || nb!=14) continue;
      r=cal_swap_selected(la,na,lb,nb,ascenso+15,segunda,down,up,1);
    } else if (uruguai) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      typedef int (*ur_read)(int,uint32_t*,int);
      ur_read sobe=layer?(ur_read)(void*)GetProcAddress(layer,"fl26_swiss_ur2_acessos"):NULL;
      ur_read desce=layer?(ur_read)(void*)GetProcAddress(layer,"fl26_swiss_ur1_descensos"):NULL;
      uint32_t subiram[3],cairam[3];
      int ano=calendar_closing_year(game_date())-1;
      if (na!=16 || nb!=14 || !sobe || !desce || sobe(ano,subiram,3)!=3 || desce(ano,cairam,3)!=3) continue;
      r=cal_swap_selected(la,na,lb,nb,cairam,subiram,down,up,3);
    } else if (anfa_rule) {
      if (na!=14 || nb!=(p->low==427?28:14)) {
        logf("new year: %u<->%u -- ANFA stable rule wants lists 14/%d, has %d/%d: nobody moves",p->up,p->low,p->low==427?28:14,na,nb);
        continue;
      }
      r=cal_swap_ids(la,na,lb,nb,anfa_cai,anfa_sobe,down,up);
    } else if (nacional) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      typedef int (*na_read)(int,uint32_t*,int);
      typedef int (*kept_read)(uint32_t,int,uint32_t*,int);
      na_read fecho=layer?(na_read)(void*)GetProcAddress(layer,"fl26_swiss_nacional_fechamento"):NULL;
      kept_read kept=layer?(kept_read)(void*)GetProcAddress(layer,"fl26_swiss_kept_table"):NULL;
      uint32_t nac[21],metro_fecho[5];
      int year=calendar_closing_year(game_date())-1;
      int rn=fecho?fecho(year,nac,21):-1,rm=kept?kept(1359,120,metro_fecho,5):-1;
      if (na!=18 || nb!=22 || rn!=21 || rm!=5) {
        logf("new year: 334<->335 -- Primera Nacional %d/21, B Metro %d/5, lists %d/%d: nobody moves",rn,rm,na,nb);
        continue;
      }
      r=cal_swap_ids(la,na,lb,nb,nac+4,metro_fecho,down,up);
    } else if (metro || peru) {
      HMODULE layer=GetModuleHandleA("fl26brasil.dll");
      typedef int (*pc_acessos_fn)(int,uint32_t*,int);
      pc_acessos_fn sobe=layer?(pc_acessos_fn)(void*)GetProcAddress(layer,peru?"fl26_swiss_pe2_fechamento":"fl26_swiss_pc_promovidos"):NULL;
      pc_acessos_fn desce=layer?(pc_acessos_fn)(void*)GetProcAddress(layer,peru?"fl26_swiss_pe1_descensos":"fl26_swiss_pb_descensos"):NULL;
      uint32_t subiram[4],cairam[2];
      int year=calendar_closing_year(game_date())-1;
      int entradas=peru?4:2;
      int rs=-1,rd=-1;
      if (na!=(peru?18:22) || nb!=(peru?18:28) || !sobe || !desce ||
          (rs=sobe(year,subiram,entradas))!=entradas || (rd=desce(year,cairam,2))!=2) {

        logf("new year: %u<->%u -- lists %d/%d, promoted %d/%d, relegated %d/2: nobody moves",p->up,p->low,na,nb,rs,
             entradas,rd);
        continue;
      }
      r=cal_swap_ids(la,na,lb,nb,cairam,subiram,down,up);
    } else r=cal_swap(ta,pa,ra,la,&na,tb,pb,rb,lb,&nb,p->n,eligible,down,up);
    if (r <= 0) {
      logf("new year: %u<->%u -- %s, nobody moves", p->up, p->low,
           r == -1 ? "a table is not a whole season" : r == -2 ? "a club is not in the league its table says" : "not enough clubs");
      continue;
    }
    for (int k = 0; k < r; k++) {
      unsigned char* c = club(blk, down[k]); if (c) fl26_assign_slot(c, mask, slot_low);
      c = club(blk, up[k]);                  if (c) fl26_assign_slot(c, mask, slot_up);
    }
    vec32_t va = { la, la + na, la + CAL_MAXCLUBS }, vb = { lb, lb + nb, lb + CAL_MAXCLUBS };
    ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(p->up, &va, 1);
    ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(p->low, &vb, 1);
    g_cpair_done[i] = 1;
    logf("new year: %u<->%u -- %d down (%08x %08x %08x) %d up (%08x %08x %08x); lists %d/%d",
         p->up, p->low, r, down[0], r > 1 ? down[1] : 0, r > 2 ? down[2] : 0,
         r, up[0], r > 1 ? up[1] : 0, r > 2 ? up[2] : 0, na, nb);
  }

  int has_c=0,has_d=0;
  for(int j=0;j<nclosed;j++){has_c|=closed[j]==17408;has_d|=closed[j]==5120;}
  if(has_c && has_d && cal_exchanged(17408)) {
    uint32_t field_c[CAL_MAXCLUBS],field_d[CAL_MAXCLUBS],winner=0;
    int nc=cal_list(17408,field_c),nd=cal_list(5120,field_d);
    HMODULE layer=GetModuleHandleA("fl26brasil.dll");
    typedef int (*promotion_fn)(uint32_t,uint32_t*);
    promotion_fn promotion=layer?(promotion_fn)(void*)GetProcAddress(layer,"fl26_swiss_auf_d_acesso"):NULL;
    int edition=calendar_closing_year(game_date());
    auf_permit_t permit=auf_permit(edition);
    int next_c=nc+1-(permit.withdrawal!=0),next_d=nd-1+(permit.entrant!=0);

    int ato=permit.entrant || permit.withdrawal;
    int pool=!ato && auf_c_ultimo && auf_c_ultimo_ano==edition-1 && club_find(field_c,nc,auf_c_ultimo)>=0;
    if(pool){next_c=nc;next_d=nd;}
    else if(!ato && auf_dc_ano!=edition){
      static int dito=-1;
      if(dito!=edition){dito=edition;logf("AUF: last of the Primera C of %d unknown: nobody moves between C and D in %d (URU-DIVISIONAL-D)",edition-1,edition);}
    }
    if(nc>=28 && nc<=32 && nd>=8 && nd<=12 && (pool || (ato && auf_d_acesso_aberto(nd,edition))) && next_c<=32 && next_d>=8 && promotion &&
       promotion(calendar_closing_year(game_date())-1,&winner)) {
      int k=club_find(field_d,nd,winner<<14);
      if(k>=0 && club_find(field_c,nc,winner<<14)<0) {
        unsigned char* cr=(unsigned char*)find_record(17408);
        unsigned char* dr=(unsigned char*)find_record(5120);
        if(!cr || !dr)return;
        uint32_t promoted=field_d[k];
        if(pool){
          uint32_t caido=field_c[club_find(field_c,nc,auf_c_ultimo)];
          unsigned char* sobe=club(blk,promoted);
          unsigned char* desce=club(blk,caido);
          if(!sobe || !desce || !auf_dc_troca(field_c,nc,field_d,nd,promoted,caido))goto auf_finish;
          unsigned slot_d=fl26_club_slot(sobe,mask),slot_c=fl26_club_slot(desce,mask);
          fl26_assign_slot(sobe,mask,slot_c);
          fl26_assign_slot(desce,mask,slot_d);
          vec32_t pc={field_c,field_c+nc,field_c+CAL_MAXCLUBS},pd={field_d,field_d+nd,field_d+CAL_MAXCLUBS};
          ((setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA))(5120,&pd,1);
          ((setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA))(17408,&pc,1);
          auf_dc_ano=edition;
          logf("AUF: %u gained promotion from D to C and %u went down from C to D (closed pool, URU-DIVISIONAL-D), fields %d/%d",
               winner,caido>>14,nc,nd);
          goto auf_finish;
        }
        int vacancy=-1;
        uint32_t entrant=0;
        if(permit.withdrawal){
          vacancy=club_find(field_c,nc,permit.withdrawal<<14);
          if(vacancy<0)goto auf_finish;
        }
        if(permit.entrant){
          uint32_t other[CAL_MAXCLUBS],h=permit.entrant<<14;
          int na=cal_list(227,other);
          if(na<=0 || club_find(other,na,h)>=0)goto auf_finish;
          na=cal_list(345,other);
          if(na<=0 || club_find(other,na,h)>=0 || club_find(field_c,nc,h)>=0 || club_find(field_d,nd,h)>=0)goto auf_finish;
          entrant=club_handle(h,1);
          if(!entrant || entrant>>14!=permit.entrant)goto auf_finish;
        }
        unsigned char* member=club(blk,promoted);
        unsigned char* incoming=entrant?club(blk,entrant):NULL;
        unsigned char* outgoing=vacancy>=0?club(blk,field_c[vacancy]):NULL;
        if(!member || (entrant && !incoming) || (vacancy>=0 && !outgoing))goto auf_finish;
        unsigned slot=fl26_club_slot(member,mask);
        if(incoming)fl26_assign_slot(incoming,mask,slot);
        if(outgoing && fl26_club_slot(outgoing,mask)==slot)fl26_assign_slot(outgoing,mask,0x7b);
        if(vacancy>=0)field_c[vacancy]=promoted;
        else field_c[nc++]=promoted;
        memmove(field_d+k,field_d+k+1,(size_t)(nd-k-1)*sizeof *field_d);nd--;
        if(entrant)field_d[nd++]=entrant;
        vec32_t vc={field_c,field_c+nc,field_c+CAL_MAXCLUBS},vd={field_d,field_d+nd,field_d+CAL_MAXCLUBS};
        *(uint32_t*)(dr+0x30c)=(*(uint32_t*)(dr+0x30c)&~0x7fu)|(unsigned)nd;
        *(uint32_t*)(cr+0x30c)=(*(uint32_t*)(cr+0x30c)&~0x7fu)|(unsigned)nc;
        ((setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA))(5120,&vd,1);
        ((setclubs_fn)(uintptr_t)(g_base+SETCLUBS_RVA))(17408,&vc,1);
        logf("AUF: %u gained promotion from D to C, new fields %d/%d",winner,nc,nd);
      }
    }
  }
auf_finish:
  regional_exchange(closed, nclosed, blk, mask, 0, 0);
}
#else
static void cal_exchange(const uint16_t* closed, int nclosed) { (void)closed; (void)nclosed; }
static int rg_all_pool(uint16_t cid) { (void)cid; return 0; }
static int rlate_door(uint16_t cid) { (void)cid; return 0; }
static void rg_reapply(uint16_t cid) { (void)cid; }
static void calendar_cup_field(uint16_t cid) { (void)cid; }
#endif

static const char* br_state_gate(const br_state_rule_t* rule, const uint16_t* closing, int count)
{
  int ko = br_state_ko(rule->lower), upper = 0, lower = ko;
  for (int i = 0; i < count; i++) {
    upper |= closing[i] == rule->upper;
    lower |= closing[i] == rule->lower;
  }
  if (!upper) return "";
  if (!ours(rule->upper) || (!ko && !ours(rule->lower))) return "not ours";
  if (!calyr(rule->upper) || (!ko && !calyr(rule->lower))) return "not calendar-year";
  return lower ? 0 : "lower division not on the closing list";
}

#ifndef FL26_JOIN_TEST
static int br_state_read(uint16_t reg, uint16_t year, unsigned games, uint32_t* ids)
{
  if (br_state_ko(reg)) {

    HMODULE layer = GetModuleHandleA("fl26brasil.dll");
    typedef int (*ko_order_fn)(uint32_t, uint32_t, uint32_t*, int);
    ko_order_fn order = layer ? (ko_order_fn)(void*)GetProcAddress(layer, "fl26_swiss_brstate_order") : 0;
    return order ? order(reg, year - 1, ids, CAL_MAXCLUBS) : 0;
  }
  if (games == 64 || games == 192 || games == 255) {
    HMODULE layer = GetModuleHandleA("fl26brasil.dll");
    typedef int (*loss_fn)(uint32_t, uint32_t, uint32_t*, int);
    const char* symbol = games == 64 ? "fl26_swiss_brstate_losses" :
      games == 192 ? "fl26_swiss_brstate_pool_order" : "fl26_swiss_brstate_order";
    loss_fn losses = layer ? (loss_fn)(void*)GetProcAddress(layer, symbol) : 0;
    return losses ? losses(reg, year - 1, ids, CAL_MAXCLUBS) : 0;
  }
  const unsigned char* record = find_record(reg);
  if (!record || *(const uint16_t*)(record + 0x2fc) + 1 != year) return 0;
  if (!games) {
    int n = cal_list(reg, ids);
    for (int i = 0; i < n; i++) ids[i] >>= 14;
    return n;
  }
  uint32_t listed[CAL_MAXCLUBS];
  uint8_t played[CAL_MAXCLUBS];
  int m = cal_list(reg, listed);
  if (m < 2) return 0;
  if (games & 192) {

    HMODULE layer = GetModuleHandleA("fl26brasil.dll");
    typedef int (*state_order_fn)(uint32_t, uint32_t, uint32_t*, int);
    const char* name = games & 128 ? "fl26_swiss_brstate_order" : "fl26_swiss_brstate_group_last";
    state_order_fn order = layer ? (state_order_fn)(void*)GetProcAddress(layer, name) : 0;
    if (!order) return 0;
    int n = order(reg, year - 1, ids, CAL_MAXCLUBS);
    if (games & 128 ? n != m : n < 2 || n > m) return 0;
    for (int i = 0; i < n; i++) if (club_find(listed, m, ids[i] << 14) < 0) return 0;
    return n;
  }
  HMODULE sports_layer = GetModuleHandleA("fl26brasil.dll");
  typedef void (*state_sort_fn)(uint32_t, unsigned char*, const uint32_t*, int);
  state_sort_fn sort_live = sports_layer ? (state_sort_fn)(void*)GetProcAddress(sports_layer, "fl26_swiss_brstate_sort_live") : 0;
  if (sort_live) sort_live(reg, ((ctable_fn)(uintptr_t)(g_base + CTABLE_RVA))(reg), listed, m);
  int n = cal_table(reg, ids, played);
  int complete = n == m;
  for (int i = 0; complete && i < n; i++)
    complete = played[i] == games && club_find(listed, m, ids[i]) >= 0 && club_find(ids, i, ids[i]) < 0;
  if (!complete) {
    HMODULE layer = GetModuleHandleA("fl26brasil.dll");
    br_closed_order_fn recover = layer ? (br_closed_order_fn)(void*)GetProcAddress(layer, "fl26_swiss_brstate_closed_table") : 0;
    if (!recover || recover(reg, year - 1, listed, m, games, ids) != m) return 0;
    n = m;
  }
  for (int i = 0; i < n; i++) ids[i] >>= 14;
  return n;
}

static void br_state_feed(const uint16_t* closing, int count)
{
  for (int s = 0; s < BRD_STATES && br_configured; s++) {
    const uint16_t id = br_federations[s].reg;
    if (!br_fed_games[s]) continue;
    int included = 0;
    for (int j = 0; j < count; j++) included |= closing[j] == id;
    const unsigned char* record = included ? find_record(id) : 0;
    if (!record) continue;
    uint16_t year = *(const uint16_t*)(record + 0x2fc) + 1;
    uint32_t field[BR_STATE_ROWS + 2] = {year, id};
    unsigned games = br_fed_games[s];
    int n = br_state_read(id, year, games, field + 2);
    if (n >= 2 && fl26_join_br_fed_result(field, n + 2) == n) {
      br_cup_state_order[s] = br_fed_order[s];
      logf("Brazil %u: %u clubs qualified from completed regulation %u", year, n, id);
    }
    if (br_fed_selective[s]) {
      field[1] = br_fed_selective[s];
      n = br_state_read((uint16_t)field[1], year, br_fed_selective_games[s], field + 2);
      if (n >= 2 && fl26_join_br_selective_result(field, n + 2) == n)
        logf("Brazil %u: selective cup %u completed, %d teams ranked", year, (unsigned)field[1], n);
    }
    if (id == br_frevo_top && br_frevo_feed(year, br_state_read))
      logf("Brazil %u: Frevo retained seven clubs and admitted three from Forro", year);
  }
  for (int s = 0; s < BR_STATE_RULES; s++) {
    br_state_rule_t rule = br_state_rules[s];
    if (!rule.year) continue;
    const char* gate = br_state_gate(&rule, closing, count);
    if (gate) {
      if (*gate) logf("Brazil: regulation %u / %u (rule %u) not fed: %s", rule.upper, rule.lower, rule.year, gate);
      continue;
    }
    const unsigned char* record = find_record(rule.upper);
    if (!record) continue;
    unsigned year = *(const uint16_t*)(record + 0x2fc) + 1;
    if (year < rule.year || year > 2999) continue;
    int replaced = 0;
    for (int i = 0; i < BR_STATE_RULES; i++)
      replaced |= br_state_rules[i].upper == rule.upper && br_state_rules[i].year > rule.year &&
                  br_state_rules[i].year <= year;
    if (replaced) continue;
    rule.year = (uint16_t)year;
    unsigned result = br_state_feed_rule(&rule, br_state_read);
    logf("Brazil %u: regulation %u / %u, qualifying order %s, state exchange %s",
         rule.year, rule.upper, rule.lower, result & 1 ? "ready" : "pending",
         result & 2 ? "ready" : "pending");
  }
}

#include "campos_seriados.h"
#include "col_amador_dados.h"
#include "col_amador_join.h"

static void auf_usuario(void)
{
  int edition=calendar_closing_year(game_date());
  auf_permit_t p=auf_permit(edition);
  if(!p.withdrawal || !usuario_e(club_handle(p.withdrawal<<14,1)))return;
  auf_poupado=edition;
  logf("USUARIO-SEM-LIGA: %u fica em 17408 (licenca AUF retirada em %d ignorada: sem retirada e sem entrante)",p.withdrawal,edition);
}
#include "virada_join.h"
#include "promocional_join.h"
#include "apf_intermedia_join.h"
#include "apf_intermedia_impar_join.h"
#include "chile_inscricoes_join.h"
static int br_state_matches(uint16_t reg, const uint32_t* expected, unsigned size)
{
  uint32_t ids[CAL_MAXCLUBS];
  if (cal_list(reg, ids) != (int)size) return 0;
  for (unsigned i = 0; i < size; i++) ids[i] >>= 14;
  if (!br_ids_valid(ids, size)) return 0;
  for (unsigned i = 0; i < size; i++)
    if (!brd_contains(expected, size, ids[i])) return 0;
  return 1;
}

static br_state_field_t br_state_written[FL27_REG_SLOTS];

static int br_state_handles(const br_state_field_t* field, uint32_t* out)
{
  uint32_t existing[CAL_MAXCLUBS];
  int count = cal_list(field->reg, existing);
  for (unsigned i = 0; i < field->count; i++) {
    uint32_t id = field->ids[i];
    int j = club_find(existing, count, id << 14);

    out[i] = club_handle(j >= 0 ? existing[j] : id << 14, 1);
    if (!out[i]) return 0;
  }
  return 1;
}

static void br_state_write(const br_state_field_t* field, uint32_t* handles)
{
  unsigned char* record = (unsigned char*)find_record(field->reg);
  uint32_t* count = (uint32_t*)(record + 0x30c);
  *count = (*count & ~0x7fu) | field->count;
  vec32_t list = {handles, handles + field->count, handles + CAL_MAXCLUBS};
  ((setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA))(field->reg, &list, 1);
}

static int br_state_ready(const br_state_move_t* move, const uint16_t* closing, int count)
{
  if (!br_state_verify_paired(move,br_state_read)) return 0;
  for (unsigned i = 0; i < 2 && move->reg[i]; i++) {
    uint16_t reg = move->reg[i];
    if (i == 1 && br_state_ko(reg)) continue;
    const unsigned char* record = find_record(reg);
    int included = 0;
    for (int j = 0; j < count; j++) included |= closing[j] == reg;
    if (!included || !record || !ours(reg) || !calyr(reg) || rg_of(reg) >= 0 ||
        *(const uint16_t*)(record + 0x2fc) + 1 != move->year ||
        !br_state_matches(reg, move->before[i], move->before_count[i])) return 0;
  }
  return 1;
}

static void br_state_exchange(const uint16_t* closing, int count)
{
  for (int s = 0; s < BR_STATE_MOVES; s++) {
    br_state_move_t* first = &br_state_moves[s];
    if (!first->year || first->applied) continue;
    int has_above = 0;
    for (int j = 0; j < BR_STATE_MOVES; j++)
      has_above |= br_state_moves[j].year == first->year && br_state_moves[j].reg[1] == first->reg[0];
    if (has_above) continue;

    br_state_move_t* chain[BR_STATE_MOVES] = {first};
    br_state_field_t fields[BR_STATE_MOVES + 1];
    uint32_t handles[BR_STATE_MOVES + 1][CAL_MAXCLUBS];
    unsigned links = 0, divisions = 0;
    int ready = 1;
    while (links < BR_STATE_MOVES && chain[links]) {
      br_state_move_t* move = chain[links];
      if (move->applied || !br_state_ready(move, closing, count)) { ready = 0; break; }
      unsigned side = 0;
      if (links) {
        if (!br_state_merge(chain[links - 1], move, &fields[divisions++])) { ready = 0; break; }
        side = 1;
      }
      br_state_move_t* next = 0;
      if (move->reg[1]) {
        for (int j = 0; j < BR_STATE_MOVES; j++)
          if (br_state_moves[j].year == move->year && br_state_moves[j].reg[0] == move->reg[1])
            next = &br_state_moves[j];
      }
      for (; side < 2 && move->reg[side] && !(side == 1 && next); side++) {
        if (side == 1 && br_state_ko(move->reg[1])) continue;
        br_state_field_t* field = &fields[divisions++];
        *field = (br_state_field_t){.year = move->year, .reg = move->reg[side], .count = move->after_count[side]};
        memcpy(field->ids, move->after[side], field->count * sizeof(uint32_t));
      }
      if (++links < BR_STATE_MOVES) chain[links] = next;
      else if (next) ready = 0;
    }
    for (unsigned i = 0; i < divisions && ready; i++) {
      ready = br_state_handles(&fields[i], handles[i]);
      for (unsigned j = 0; j < i && ready; j++)
        for (unsigned k = 0; k < fields[i].count && ready; k++)
          ready = !brd_contains(fields[j].ids, fields[j].count, fields[i].ids[k]);
    }
    if (!ready) continue;
    for (unsigned i = 0; i < divisions; i++) {
      br_state_write(&fields[i], handles[i]);
      br_state_written[fl27_reg_slot(fields[i].reg)] = fields[i];
    }
    for (unsigned i = 0; i < links; i++) chain[i]->applied = 1;
    logf("new year: Brazil state chain starting at %u wrote %u divisions for %u",
         first->reg[0], divisions, first->year);
  }
}

static void br_state_reapply(uint16_t cid)
{
  unsigned slot = fl27_reg_slot(cid);
  if (slot >= FL27_REG_SLOTS) return;
  const br_state_field_t* field = &br_state_written[slot];
  if (!field->year) return;
  const unsigned char* record = find_record(cid);
  if (!record) return;
  unsigned year = *(const uint16_t*)(record + 0x2fc);
  if (year + 1 != field->year && year != field->year) return;
  uint32_t handles[CAL_MAXCLUBS];
  if (br_state_matches(cid, field->ids, field->count)) {
    if ((*(const uint32_t*)(record + 0x30c) & 0x7f) == field->count) return;
  } else {
    for (unsigned j=0;j<BR_STATE_MOVES;j++) {
      const br_state_move_t* move=&br_state_moves[j];
      if (move->year!=field->year || (!fl27_new_league(move->reg[0]) && !fl27_new_league(move->reg[1]))) continue;
      if (cid!=move->reg[0] && cid!=move->reg[1]) continue;
      unsigned side=cid==move->reg[1];
      if (!br_state_matches(cid,move->before[side],move->before_count[side]) ||
          !br_state_verify_paired(move,br_state_read)) return;
    }
  }
  if (br_state_handles(field,handles)) br_state_write(field,handles);
}
#else
static void seed_field_blocks(uint16_t reg) { (void)reg; }
static void br_state_reapply(uint16_t cid) { (void)cid; }
static void br_state_exchange(const uint16_t* closing, int count) { (void)closing; (void)count; }
static void br_state_feed(const uint16_t* closing, int count) { (void)closing; (void)count; }
#endif

__declspec(dllexport) int fl26_join_cal_pairs(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0) return -1;
  if (n > MAX_CPAIR) n = MAX_CPAIR;
  for (int i = 0; i < n; i++) {
    g_cpair[i].up = v[3 * i]; g_cpair[i].low = v[3 * i + 1];
    g_cpair[i].n = (uint8_t)(v[3 * i + 2] > CAL_MAXCLUBS ? 0 : v[3 * i + 2]);
  }
  g_ncpair = n;
  memset(g_cpair_done, 0, sizeof g_cpair_done);
  logf("calendar-year pairs of ours exchanged at New Year: %d", n);
  return n;
}

#define MOVER_RVA   0x1365110
#define DEGEN_RVA   0x1365ed0
#define HASTAB_RVA  0x1590750
#define SPLIT_FLAG_RVA 0x252eef0
static const unsigned char SIG_MOVER[15] = {@GAME_5962117_15@};
static unsigned char* g_tramp_mover = 0;
static uint16_t g_mv_list[MAX_LIST], g_dg_list[MAX_LIST];
static vec16_t  g_mv_vec, g_dg_vec;
typedef char (*hastab_fn)(uint64_t id);
typedef void (*degen_fn)(void* ctx, vec16_t* ids);

static void ensure_tables(const vec16_t* in);
static int br_manages_exchange(uint16_t id)
{
#ifndef FL26_JOIN_TEST
  if (br_configured && rg_of(id) >= 0) return 1;
  if (id && id == br_frevo_top) return 1;
  for (int i = 0; i < BR_STATE_RULES; i++)
    if (br_state_rules[i].year && (br_state_rules[i].upper == id || br_state_rules[i].lower == id)) return 1;
#else
  (void)id;
#endif
  return 0;
}

static int g_nnysv;
#ifndef FL26_JOIN_TEST
#define FL26_JOIN_NY_REPOR 1
#define NYSV_MAX 16
static struct { uint16_t id; int n; uint32_t cl[CAL_MAXCLUBS]; } g_nysv[NYSV_MAX];
static void ny_guardar(const uint16_t* ids, int n)
{
  for (int j = 0; j < n && g_nnysv < NYSV_MAX; j++) {
    int ja = 0;
    for (int i = 0; i < g_nnysv; i++) ja |= g_nysv[i].id == ids[j];
    if (ja || !cal_exchanged(ids[j]) || cal_real(ids[j]) <= 0) continue;
    g_nysv[g_nnysv].id = ids[j];
    g_nysv[g_nnysv].n = cal_list(ids[j], g_nysv[g_nnysv].cl);
    g_nnysv++;
  }
}
static int ny_repor(const vec16_t* in, setclubs_fn gravar)
{
  int r = 0;
  for (int i = 0; i < g_nnysv; i++) {
    int dentro = 0;
    for (const uint16_t* p = in->b; p < in->e; p++) dentro |= *p == g_nysv[i].id;
    if (!dentro || g_nysv[i].n <= 0 || cal_real(g_nysv[i].id) != 0) continue;
    vec32_t v = {g_nysv[i].cl, g_nysv[i].cl + g_nysv[i].n, g_nysv[i].cl + g_nysv[i].n};
    gravar(g_nysv[i].id, &v, 1);
    logf("new year: %u was moved here and then emptied by the game's teardown (it had a final table): its %d club(s) put back",
         g_nysv[i].id, g_nysv[i].n);
    g_nysv[i].n = 0; r++;
  }
  return r;
}
#endif

vec16_t* mover_pre(void* ctx, vec16_t* in)
{
  ensure_tables(in);
  log_tables();
  if (!in || !in->b || in->e < in->b) return in;
#ifndef FL26_JOIN_TEST
  if (g_nnysv && g_base) ny_repor(in, (setclubs_fn)(uintptr_t)(g_base + SETCLUBS_RVA));
#endif
  int n = (int)(in->e - in->b), k = 0, d = 0;
  if (n > MAX_LIST) return in;
  hastab_fn has = (hastab_fn)(uintptr_t)(g_base + HASTAB_RVA);
  char buf[240]; int p = 0; buf[0] = 0;
  for (int j = 0; j < n; j++) {
    uint16_t id = in->b[j];
    const unsigned char* rec = find_record(id);
    int ok = rec && (has(id) & 1);
    const char* why = "no table";
    if (ok && cal_exchanged(id)) { ok = 0; why = "moved at New Year"; }
    if (ok && br_manages_exchange(id)) { ok = 0; why = "Brazil rollover owns movement"; }
    if (ok) {
      uint16_t below = *(const uint16_t*)(rec + 0x7e);
      if (below != 0xffff && find_record(below) && !(has(below) & 1)) { ok = 0; why = "below has none"; }
    }
    if (ok) { g_mv_list[k++] = id; continue; }
    g_dg_list[d++] = id;
    if (p < (int)sizeof buf - 24) p += snprintf(buf + p, sizeof buf - (size_t)p, "%u(%s) ", id, why);
  }
  if (!d) return in;
  logf("season end: %d leagues, %d kept still: [%s]", n, d, buf);
  g_dg_vec.b = g_dg_list; g_dg_vec.e = g_dg_list + d; g_dg_vec.c = g_dg_list + MAX_LIST;
  ((degen_fn)(uintptr_t)(g_base + DEGEN_RVA))(ctx, &g_dg_vec);
  g_mv_vec.b = g_mv_list; g_mv_vec.e = g_mv_list + k; g_mv_vec.c = g_mv_list + MAX_LIST;
  return &g_mv_vec;
}

static int has_table(uint16_t id)
{
  return g_base && (((hastab_fn)(uintptr_t)(g_base + HASTAB_RVA))(id) & 1);
}

static void log_tables(void)
{
  if (!g_base) return;
  hastab_fn has = (hastab_fn)(uintptr_t)(g_base + HASTAB_RVA);
  char yes[400], no[400]; int py = 0, pn = 0; yes[0] = no[0] = 0;

  static const uint16_t YARD[] = { 81, 82, 133, 134, 135, 136 };
  int nyard = (int)(sizeof YARD / sizeof YARD[0]);
  for (int i = 0; i < g_nids + g_ntd_extra + nyard; i++) {
    uint16_t id = i < g_nids ? g_ids[i] : i < g_nids + g_ntd_extra ? g_td_extra[i - g_nids]
                : YARD[i - g_nids - g_ntd_extra];
    if (!find_record(id)) continue;
    int t = has(id) & 1;
    char* b = t ? yes : no; int* pp = t ? &py : &pn;
    if (*pp < 390) *pp += snprintf(b + *pp, 400 - (size_t)*pp, "%u ", id);
  }
  logf("tables: with [%s] without [%s]", yes, no);
}

#define GETCTX_RVA   0x14b6a60
#define KEYOF_RVA    0x15451a0
#define ACTIVATE_RVA 0x1313cd0
#define GATE1_RVA    0x1313d47
#define GATE2_RVA    0x13140d6
#define TABBASE_IMM  0x158df94
typedef uint64_t (*getctx_fn)(void);
typedef void (*keyof_fn)(uint32_t* out, uint64_t id);
typedef void (*activate_fn)(uint64_t ctx, uint64_t id);

static int aug_may_finalise_now(int cal, int month)
{
  return cal || month < 1 || (month >= 5 && month <= 8);
}

static int aug_may_door_reset(int cal, int month)
{
  return cal || month < 1 || month >= 7;
}
static int game_month(void);
static void ensure_tables(const vec16_t* in)
{
  if (!g_base) return;
  hastab_fn has = (hastab_fn)(uintptr_t)(g_base + HASTAB_RVA);
  uint32_t tabbase = *(const uint32_t*)(uintptr_t)(g_base + TABBASE_IMM);
  unsigned entries, table_count;
  if (!fl26_standings_dimensions(g_base, tabbase, &entries, &table_count)) return;
  uint64_t ctx = ((getctx_fn)(uintptr_t)(g_base + GETCTX_RVA))();
  if (!ctx) return;
  const unsigned char* std = *(const unsigned char* const*)(uintptr_t)(ctx + 0x78);
  if (!std) return;
  int month = game_month(), held = 0;
  for (int i = 0; i < g_nids; i++) {
    uint16_t id = g_ids[i];
    unsigned char* rec = (unsigned char*)find_record(id);
    if (!rec) continue;
    if (!aug_may_finalise_now(calyr(id), month)) { held++; continue; }

    if (calyr(id)) {
      int reg = rec_region(rec), mate = 0;
      if (in && in->b && in->e > in->b)
        for (const uint16_t* q = in->b; q < in->e; q++)
          if (*q == id || rec_region(find_record(*q)) == reg) { mate = 1; break; }
      if (!mate) continue;
    }
    uint16_t cur = *(const uint16_t*)(rec + 0x2fc);
    uint32_t key = 0xffffffff;
    ((keyof_fn)(uintptr_t)(g_base + KEYOF_RVA))(&key, id);
    if (key == 0xffffffff) continue;
    uint32_t year = 0xffff, earliest = 0xffff; int cur_final = -1;
    for (uint32_t k = 0; k < entries; k++) {
      const unsigned char* e = std + (size_t)k * 0xb4;
      if (*(const uint32_t*)e != key) continue;
      for (int h = 0; h < 2; h++) {
        const unsigned char* s = e + 4 + h * 0x58;
        uint16_t y = *(const uint16_t*)(s + 4);
        if (*(const uint32_t*)s == 0xffffffff || y == 0xffff) continue;
        int32_t t0 = *(const int32_t*)(s + 8);
        if (t0 < 0 || (unsigned)t0 >= table_count) continue;
        if (y < earliest) earliest = y;
        if (y == cur) cur_final = std[tabbase + (size_t)t0 * 0x187c + 0x314] != 0;
      }
      break;
    }

    (void)earliest;
    if (cur_final == 0) year = cur;
    if (year == 0xffff) continue;

    uint16_t was = cur;
    *(uint16_t*)(rec + 0x2fc) = (uint16_t)year;

    unsigned char* g1 = (unsigned char*)(uintptr_t)(g_base + GATE1_RVA);
    unsigned char* g2 = (unsigned char*)(uintptr_t)(g_base + GATE2_RVA);
    unsigned char s1[2], s2[6]; DWORD o1, o2; int open = 0;
    if (g1[0] == 0x74 && g2[0] == 0x0f && g2[1] == 0x84 &&
        VirtualProtect(g1, 2, PAGE_EXECUTE_READWRITE, &o1)) {
      if (VirtualProtect(g2, 6, PAGE_EXECUTE_READWRITE, &o2)) {
        memcpy(s1, g1, 2); memcpy(s2, g2, 6);
        memset(g1, 0x90, 2); memset(g2, 0x90, 6);
        open = 1;
      } else VirtualProtect(g1, 2, o1, &o1);
    }
    if (open) {
      ((activate_fn)(uintptr_t)(g_base + ACTIVATE_RVA))(0, id);
      memcpy(g1, s1, 2); memcpy(g2, s2, 6);
      VirtualProtect(g2, 6, o2, &o2); VirtualProtect(g1, 2, o1, &o1);
      FlushInstructionCache(GetCurrentProcess(), g1, 2);
      FlushInstructionCache(GetCurrentProcess(), g2, 6);
    }
    *(uint16_t*)(rec + 0x2fc) = was;
    logf("table finalised: %u season %u (+0x2fc %u) -> %s", id, year, was,
         (has(id) & 1) ? "has a table now" : "STILL NONE");
  }
  if (held) logf("season end (month %d): %d August-May league(s) of ours mid-season, not finalised (UP050-A)", month, held);
}

#define DOOR_RET_RVA 0x13ac37e
#define SUBRESET_RVA 0x158f870
#define SUBFILL_RVA  0x158f9b0
#ifndef TODAY_OFF
#define TODAY_OFF    0x19115ec
#endif
static uint32_t g_live_date = TODAY_OFF;
typedef void (*subreset_fn)(unsigned char* sub);
typedef void (*subfill_fn)(unsigned char* entry, uint64_t year, uint64_t flag);

static int g_seen_date = -1, g_ny_date = -1, g_calendar_closing_year = -1;

static int calendar_closing_year(int date)
{
  if (date < 0) return -1;

  return date / 365 + (date % 365 >= 334);
}

static int game_date(void)
{
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  const unsigned char* blk = owner ? (const unsigned char*)owner[0x48 / 8] : 0;
  if (!blk) return -1;
  int t = *(const uint16_t*)(blk + g_live_date - 8), y = *(const uint16_t*)(blk + g_live_date);
  return t >= 365 || y < 1990 || y > 2200 ? -1 : y * 365 + t;
}

static int game_month(void)
{
  if (!g_base) return -1;
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  const unsigned char* blk = owner ? (const unsigned char*)owner[0x48 / 8] : 0;
  if (!blk) return -1;
  int m = blk[g_live_date + 2];
  return m >= 1 && m <= 12 ? m : -1;
}
static void timeline_check(const char* where, int newyear)
{
  int d = g_base ? game_date() : -1;
  if (d < 0) return;

  int y = d / 365, other = g_seen_date >= 0 && (d < g_seen_date || d > g_seen_date + 400);
  if (newyear && g_ny_date >= 0 && d <= g_ny_date) other = 1;
  if (other) {
    memset(g_door_yes, 0, sizeof g_door_yes);
    memset(g_door_held, 0, sizeof g_door_held);
    memset(g_cal_shut, 0, sizeof g_cal_shut);
    g_cal_midseason = 0; g_reg_logged = 0; g_ny_date = -1; g_nnysv = 0;
    g_calendar_closing_year = -1;
    simon_moved=0;colombia_moved=0;lpf_moved=0;ar_moved=0;asc_ec_moved=0;apf_bc_moved=0;pa_moved=0;apf_int_moved=0;anfa_moved=0;ch1_moved=0;col_amador_moved=0;
#ifndef FL26_JOIN_TEST
    g_rgl_on = g_rg_done = 0; g_rgl_season = -1;
#endif
    memset(br_fed_order, 0, sizeof br_fed_order);
    memset(br_cup_state_order, 0, sizeof br_cup_state_order);
    memset(br_selective_order, 0, sizeof br_selective_order);
    memset(br_state_moves, 0, sizeof br_state_moves);
#ifndef FL26_JOIN_TEST
    memset(br_state_written, 0, sizeof br_state_written);
#endif
    logf("another career or save in this run (%s, game date %d/%d -> %d/%d): door and New Year memory cleared",
         where, g_seen_date / 365, g_seen_date % 365, y, d % 365);
  }
  if (newyear) g_ny_date = d;
  g_seen_date = d;
}

static unsigned char* season_entry(uint16_t id, unsigned char** std_out, uint32_t* tabbase_out)
{
  if (!g_base) return 0;
  uint32_t tabbase = *(const uint32_t*)(uintptr_t)(g_base + TABBASE_IMM);
  unsigned entries, table_count;
  if (!fl26_standings_dimensions(g_base, tabbase, &entries, &table_count)) return 0;
  uint64_t ctx = ((getctx_fn)(uintptr_t)(g_base + GETCTX_RVA))();
  if (!ctx) return 0;
  unsigned char* std = *(unsigned char* const*)(uintptr_t)(ctx + 0x78);
  if (!std) return 0;
  uint32_t key = 0xffffffff;
  ((keyof_fn)(uintptr_t)(g_base + KEYOF_RVA))(&key, id);
  if (key == 0xffffffff) return 0;
  for (uint32_t k = 0; k < entries; k++) {
    unsigned char* e = std + (size_t)k * 0xb4;
    if (*(const uint32_t*)e == key) { *std_out = std; *tabbase_out = tabbase; return e; }
  }
  return 0;
}

static int sub_final(const unsigned char* e, const unsigned char* std, uint32_t tabbase,
                     uint16_t year, int* h_out)
{
  unsigned entries, table_count;
  if (!fl26_standings_dimensions(g_base, tabbase, &entries, &table_count)) return -1;
  for (int h = 0; h < 2; h++) {
    const unsigned char* s = e + 4 + h * 0x58;
    if (*(const uint32_t*)s == 0xffffffff || *(const uint16_t*)(s + 4) != year) continue;
    int fin = 0;
    for (int j = 0; j < 20; j++) {
      int32_t t = *(const int32_t*)(s + 8 + j * 4);
      if (t < 0) break;
      if ((unsigned)t < table_count && std[tabbase + (size_t)t * 0x187c + 0x314]) fin = 1;
    }
    if (h_out) *h_out = h;
    return fin;
  }
  return -1;
}

void reg_fix_pre(uint64_t compid, uint64_t ret)
{
  uint16_t id = (uint16_t)compid;
  if (ret != g_base + DOOR_RET_RVA || !ours(id)) return;
  unsigned char* rec = (unsigned char*)find_record(id);
  if (!rec) return;
  uint16_t cur = *(const uint16_t*)(rec + 0x2fc);
  if (cur == 0xffff) return;
  unsigned char* std; uint32_t tabbase;
  unsigned char* e = season_entry(id, &std, &tabbase);
  if (!e || sub_final(e, std, tabbase, cur, 0) != 1) return;

  if (!aug_may_door_reset(calyr(id), game_month())) {
    if (id < TRACK_REGS && !g_door_held[id]) {
      g_door_held[id] = 1;
      logf("enter %u: season %u final before July, an August-May league mid-season -- +0x2fc kept (HOM-02-25)", id, cur);
    }
    return;
  }
  if (id < TRACK_REGS && g_door_held[id]) {
    g_door_held[id] = 0;
    logf("enter %u: the door no longer keeps season %u (HOM-02-25)", id, cur);
  }
  *(uint16_t*)(rec + 0x2fc) = 0xffff;
  logf("enter %u: season %u is over (final table), +0x2fc reset so the new one can enter", id, cur);
}

uint64_t reg_post(uint64_t compid, uint64_t ret, uint64_t result)
{
  uint16_t id = (uint16_t)compid;
  if ((result & 0xff) || ret != g_base + DOOR_RET_RVA || !ours(id)) return result;
  unsigned char* rec = (unsigned char*)find_record(id);
  if (!rec || *(const uint16_t*)(rec + 0x2fc) != 0xffff) return result;
  uint64_t ctx = ((getctx_fn)(uintptr_t)(g_base + GETCTX_RVA))();
  const unsigned char* blk = ctx ? *(const unsigned char* const*)(uintptr_t)(ctx + 0x48) : 0;
  if (!blk) return result;
  uint16_t year = *(const uint16_t*)(blk + g_live_date);
  unsigned char* std; uint32_t tabbase; int h = -1;
  unsigned char* e = season_entry(id, &std, &tabbase);
  int fin = e ? sub_final(e, std, tabbase, year, &h) : -1;

  if (fin == 1 && blk[g_live_date + 2] >= 7) {
    logf("enter %u: season %u sub-record is final but over (month %u) -- rebuilt for the new season",
         id, year, (unsigned)blk[g_live_date + 2]);
    fin = 0;
  }
  if (fin != 0) {
    logf("enter %u: refused, season %u sub-record %s -- left alone", id, year,
         fin < 0 ? "missing" : "is final");
    return result;
  }
  ((subreset_fn)(uintptr_t)(g_base + SUBRESET_RVA))(e + 4 + h * 0x58);
  ((subfill_fn)(uintptr_t)(g_base + SUBFILL_RVA))(e, year, 0);
  uint16_t now = *(const uint16_t*)(rec + 0x2fc);
  logf("enter %u: stale season %u sub-record rebuilt -> +0x2fc %u", id, year, now);
  return now == year ? 1 : result;
}

__attribute__((naked)) void mover_handler(void)
{
  __asm__ volatile(
    "push %rbx\n"
    "push %rbp\n"
    "push %rsi\n"
    "push %rdi\n"
    "sub  $0x28, %rsp\n"
    "mov  %rcx, %rbx\n"
    "mov  %rdx, %rsi\n"
    "mov  %r8,  %rdi\n"
    "call mover_pre\n"
    "mov  %rbx, %rcx\n"
    "mov  %rax, %rdx\n"
    "mov  %rdi, %r8\n"
    "call *g_tramp_mover(%rip)\n"
    "add  $0x28, %rsp\n"
    "pop  %rdi\n"
    "pop  %rsi\n"
    "pop  %rbp\n"
    "pop  %rbx\n"
    "ret\n");
}

#define TEARDOWN_RVA 0x1314350
static const unsigned char SIG_TEARDOWN[14] = {@GAME_2484848_14@};
unsigned char* g_tramp_teardown = 0;

#define TEARDOWN_CAP (MAX_LIST + MAX_IDS + MAX_TD_EXTRA + MOVED_N)
static uint16_t g_td_list[TEARDOWN_CAP];
static vec16_t  g_td_vec;
vec16_t* teardown_pre(uint64_t ctx, vec16_t* in)
{
  (void)ctx;
  if (!in || !in->b || in->e < in->b) return in;
  int n = (int)(in->e - in->b), k = 0, euro = 0, newyear = 0, changed = 0;
  if (n > MAX_LIST) {
    logf("teardown: incoming list of %d exceeds the supported %d regulations", n, MAX_LIST);
    return in;
  }
  for (int j = 0; j < n; j++) {
    euro |= in->b[j] == 2;
    newyear |= in->b[j] == 8;
  }
  timeline_check("teardown", newyear);
  uint8_t keep_brazil[TRACK_REGS] = {0};
#ifndef FL26_JOIN_TEST
  if (euro || newyear) fl26_join_br_restore_slots(1);
  if (!newyear && br_configured) {
    HMODULE module = GetModuleHandleA("fl26brasil.dll");
    typedef int (*calendar_ids_fn)(uint8_t*, int);
    calendar_ids_fn read_ids = module ? (calendar_ids_fn)(void*)GetProcAddress(module, "fl26_swiss_br_calendar_ids") : 0;
    if (read_ids) read_ids(keep_brazil, TRACK_REGS);
  }
#endif
  if (newyear && !euro && g_base) {
    int closing_year = calendar_closing_year(game_date());
    if (closing_year >= 0 && g_calendar_closing_year != closing_year) {

      memset(g_cal_shut, 0, sizeof g_cal_shut);
      g_calendar_closing_year = closing_year;
      simon_moved=0;colombia_moved=0;lpf_moved=0;ar_moved=0;asc_ec_moved=0;apf_bc_moved=0;pa_moved=0;apf_int_moved=0;anfa_moved=0;ch1_moved=0;col_amador_moved=0;
      g_nnysv = 0;
      logf("teardown: calendar close for %d started", closing_year);
    }
  }
  if (euro) memset(g_door_yes, 0, sizeof g_door_yes);
  if (euro) memset(g_door_held, 0, sizeof g_door_held);
  if (euro) {
    g_cal_midseason = 1; memset(g_cal_shut, 0, sizeof g_cal_shut); g_reg_logged = 0; g_nnysv = 0;
    memset(g_cpair_done, 0, sizeof g_cpair_done);
#ifndef FL26_JOIN_TEST
    g_rg_done = 0;
#endif
  }
  char buf[320]; int p = 0; buf[0] = 0;
  for (int j = 0; j < n; j++) {
    uint16_t id = in->b[j];
    if ((id < TRACK_REGS && keep_brazil[id]) ||
        (euro ? calyr(id) : ((ours(id) && !calyr(id)) || td_extra(id) || moved(id)))) {
      changed++;
      if (p < (int)sizeof buf - 8) p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", id);
      continue;
    }
    g_td_list[k++] = id;
  }
  if (euro) {
    for (int i = 0; i < g_nids; i++) {
      uint16_t id = g_ids[i]; int dup = 0;
      for (int j = 0; j < k; j++) if (g_td_list[j] == id) { dup = 1; break; }
      if (dup || !find_record(id) || calyr(id) || (id < TRACK_REGS && keep_brazil[id])) continue;
      g_td_list[k++] = id; changed++;
      if (p < (int)sizeof buf - 8) p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", id);
    }
    for (int i = 0; i < MOVED_N; i++) {
      uint16_t id = MOVED[i][0]; int dup = 0;
      for (int j = 0; j < k; j++) if (g_td_list[j] == id) { dup = 1; break; }
      if (dup || !moved(id) || (id < TRACK_REGS && keep_brazil[id])) continue;
      g_td_list[k++] = id; changed++;
      if (p < (int)sizeof buf - 8) p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", id);
    }
    for (int i = 0; i < g_ntd_extra; i++) {
      uint16_t id = g_td_extra[i]; int dup = 0;
      for (int j = 0; j < k; j++) if (g_td_list[j] == id) { dup = 1; break; }

      if (dup || !find_record(id) || calyr(id) || (id < TRACK_REGS && keep_brazil[id])) continue;
      g_td_list[k++] = id; changed++;
      if (p < (int)sizeof buf - 8) p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", id);
    }
  }

  int cadd = 0, cdup = 0; char cbuf[160]; int cp = 0; cbuf[0] = 0;
  uint16_t alone[MAX_IDS]; int nalone = 0;

  if (!euro) {
    for (int i = 0; i < g_ncal; i++) {
      uint16_t id = g_cal[i]; int dup = 0, mate = 0, game = 0;
      if (id < TRACK_REGS && keep_brazil[id]) continue;
      const unsigned char* rec = find_record(id);
      if (!rec) continue;
      int reg = rec_region(rec);
      for (int j = 0; j < k; j++) {
        if (g_td_list[j] == id) dup = 1;
        else if (!ours(g_td_list[j]) && rec_region(find_record(g_td_list[j])) == reg) {
          mate = 1;

          int cup = 0;
          for (int c = 0; c < g_nbuilder_extra; c++) cup |= g_builder_extra[c] == g_td_list[j];
          if (!cup) game = 1;
        }
      }

      if (dup) { if (id < TRACK_REGS) { g_door_yes[id] = 0; g_cal_shut[id] = 1; } cdup++; if (!game) alone[nalone++] = id; continue; }
      if (id < TRACK_REGS && g_cal_shut[id]) continue;
      if ((!mate && !newyear) || k >= TEARDOWN_CAP) continue;
      g_td_list[k++] = id; changed++; cadd++;

      if (!game || newyear) alone[nalone++] = id;
      if (id < TRACK_REGS) { g_door_yes[id] = 0; g_cal_shut[id] = 1; }
      if (cp < (int)sizeof cbuf - 8) cp += snprintf(cbuf + cp, sizeof cbuf - (size_t)cp, "%u ", id);
    }
  }
  if (cadd || cdup) g_cal_midseason = 0;
  if (newyear) br_state_feed(g_td_list, k);
#ifndef FL26_JOIN_TEST
  if (br_configured) {
    HMODULE layer = GetModuleHandleA("fl26brasil.dll");
    typedef void (*afc_close_fn)(const uint16_t*, int);
    afc_close_fn retain = layer ? (afc_close_fn)(void*)GetProcAddress(layer, "fl26_brasil_afc_close") : 0;
    if (retain) retain(g_td_list, k);
  }
  g_rg_all = g_td_list; g_rg_nall = k;
  if (newyear) {auf_usuario();ar_exchange();if (!ar_moved) lpf_exchange();}
  if ((nalone || (newyear && g_nrg)) && (g_ncpair || g_nrg)) cal_exchange(alone, nalone);
  g_rg_all = 0; g_rg_nall = 0;
  if (newyear) {colombia_exchange();col_amador_exchange();asc_ec_exchange();apf_bc_exchange();apf_int_exchange();apf_impar_exchange();if (!ar_moved) pa_exchange();ch1_exchange();anfa_exchange();}
  if (newyear) ny_guardar(g_td_list, k);
#else
  if (nalone && g_ncpair) cal_exchange(alone, nalone);
#endif
  if (newyear) br_state_exchange(g_td_list, k);
  if (cdup) logf("teardown: %d calendar-year league(s) of ours on the list itself, closed with it", cdup);
  if (!changed) return in;
  if (cadd) logf("teardown: calendar-year leagues of ours closed with their region: [%s]", cbuf);
  g_td_vec.b = g_td_list; g_td_vec.e = g_td_list + k; g_td_vec.c = g_td_list + TEARDOWN_CAP;
  logf("teardown: %d ids, ours (and moved ones of the game) %s: [%s]", n, euro ? "added" : "kept out", buf);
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

__declspec(dllexport) int fl26_join_install(uint64_t exe_base, uint64_t cave_addr,
                                            const uint16_t* ids, int nids, const char* logpath)
{
  if (!ids || nids < 1 || nids > MAX_IDS) return 9;
  g_base = exe_base; g_cave = (volatile uint32_t*)(uintptr_t)cave_addr;
  g_live_date = fl26_date_offset(g_base, TODAY_OFF);
  logf("fl26join: live layout has %u regulation rows, date +0x%x",
       fl26_regulation_rows(g_base), g_live_date);
  g_nids = nids;
  for (int i = 0; i < nids; i++) g_ids[i] = ids[i];
  if (g_logf) { fclose(g_logf); g_logf = 0; }
  g_path[0] = 0;
  if (logpath && logpath[0] && strlen(logpath) < sizeof g_path) strcpy(g_path, logpath);

  if (memcmp((void*)(uintptr_t)(exe_base + JOIN_RVA), SIG_JOIN, 16)) return 2;
  if (memcmp((void*)(uintptr_t)(exe_base + REG_RVA),  SIG_REG,  15)) return 12;
  if (memcmp((void*)(uintptr_t)(exe_base + BLD_RVA),  SIG_BLD,  15)) return 22;
  if (memcmp((void*)(uintptr_t)(exe_base + DOOR_RVA), SIG_DOOR, 14)) return 32;
  if (memcmp((void*)(uintptr_t)(exe_base + SET_RVA),  SIG_SET,  16)) return 42;
  if (memcmp((void*)(uintptr_t)(exe_base + CLOSE_RVA), SIG_CLOSE, 15)) return 52;
  if (memcmp((void*)(uintptr_t)(exe_base + MOVER_RVA), SIG_MOVER, 15)) return 62;
  if (memcmp((void*)(uintptr_t)(exe_base + TEARDOWN_RVA), SIG_TEARDOWN, 14)) return 72;
  int r = hook((unsigned char*)(uintptr_t)(exe_base + JOIN_RVA), SIG_JOIN, 16, (void*)join_handler, &g_tramp_join);
  if (r) return r;
  r = hook((unsigned char*)(uintptr_t)(exe_base + REG_RVA), SIG_REG, 15, (void*)reg_handler, &g_tramp_reg);
  if (r) return r + 10;
  r = hook((unsigned char*)(uintptr_t)(exe_base + BLD_RVA), SIG_BLD, 15, (void*)bld_handler, &g_tramp_bld);
  if (r) return r + 20;
  r = hook((unsigned char*)(uintptr_t)(exe_base + DOOR_RVA), SIG_DOOR, 14, (void*)door_handler, &g_tramp_door);
  if (r) return r + 30;
  r = hook((unsigned char*)(uintptr_t)(exe_base + SET_RVA), SIG_SET, 16, (void*)set_handler, &g_tramp_set);
  if (r) return r + 40;
  r = hook((unsigned char*)(uintptr_t)(exe_base + CLOSE_RVA), SIG_CLOSE, 15, (void*)close_handler, &g_tramp_close);
  if (r) return r + 50;
  r = hook((unsigned char*)(uintptr_t)(exe_base + MOVER_RVA), SIG_MOVER, 15, (void*)mover_handler, &g_tramp_mover);
  if (r) return r + 60;
  r = hook((unsigned char*)(uintptr_t)(exe_base + TEARDOWN_RVA), SIG_TEARDOWN, 14, (void*)teardown_handler, &g_tramp_teardown);
  if (r) return r + 70;
  {
    volatile unsigned char* flag = (volatile unsigned char*)(uintptr_t)(exe_base + SPLIT_FLAG_RVA);
    DWORD old;
    if (VirtualProtect((void*)flag, 1, PAGE_EXECUTE_READWRITE, &old)) {
      *flag = 1;
      VirtualProtect((void*)flag, 1, old, &old);
    }
  }
  logf("fl26join: hooks live (register_all %llx, enter_season %llx, builder %llx, door %llx), %d competition ids",
       (unsigned long long)(exe_base + JOIN_RVA), (unsigned long long)(exe_base + REG_RVA),
       (unsigned long long)(exe_base + BLD_RVA), (unsigned long long)(exe_base + DOOR_RVA), nids);
  return 0;
}

__declspec(dllexport) int fl26_join_builder_extra(const uint16_t* ids, int n)
{
  if ((!ids && n) || n < 0 || n > MAX_IDS) return -1;
  g_nbuilder_extra = n;
  memset(g_builder_league, 0, sizeof g_builder_league);
  for (int i = 0; i < n; i++) g_builder_extra[i] = ids[i];

  char buf[160]; list_ids(g_builder_extra, g_nbuilder_extra, buf, sizeof buf);
  logf("calendar-year builder extras: %d ids [%s]", g_nbuilder_extra, buf);
  return n;
}

__declspec(dllexport) int fl26_join_cal_cups(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0 || n > MAX_IDS) return -1;
  memset(g_builder_league, 0, sizeof g_builder_league);
  int found = 0;
  for (int j = 0; j < n; j++) {
    uint16_t cup = v[2 * j], league = v[2 * j + 1];
    if (!league || league == cup) continue;
    for (int i = 0; i < g_nbuilder_extra; i++)
      if (g_builder_extra[i] == cup) {
        if (!g_builder_league[i]) found++;
        g_builder_league[i] = league;
        break;
      }
  }
  return found;
}

#define LIST_RVA    0x1367290
#define RESERVE_RVA 0x0b09c50
static const unsigned char SIG_LIST[15] = {@GAME_20342928_15@};
unsigned char* g_tramp_list = 0;
void list_post(vec16_t* out)
{
  if (!g_euro_build || !g_njuly || !out || !out->b || out->e < out->b) return;
  typedef void (*reserve_fn)(vec16_t*, uint64_t);
  reserve_fn reserve = (reserve_fn)(uintptr_t)(g_base + RESERVE_RVA);
  char buf[160]; int p = 0, added = 0; buf[0] = 0;
  for (int i = 0; i < g_njuly; i++) {
    uint16_t id = g_july_extra[i]; int dup = 0;
    if (!find_record(id) || g_july_skip[i]) continue;
    for (uint16_t* q = out->b; q < out->e; q++) if (*q == id) { dup = 1; break; }
    if (dup) continue;
    if (out->e >= out->c) reserve(out, (uint64_t)(out->e - out->b) + 8);
    if (out->e >= out->c) break;
    *out->e++ = id; added++;
    if (p < (int)sizeof buf - 8) p += snprintf(buf + p, sizeof buf - (size_t)p, "%u ", id);
  }
  if (added) logf("July door list: %d super cup(s) of ours appended [%s] -> %d ids", added, buf,
                  (int)(out->e - out->b));
}

__attribute__((naked)) void list_handler(void)
{
  __asm__ volatile(
    "push %rbx\n"
    "push %rbp\n"
    "push %rsi\n"
    "push %rdi\n"
    "sub  $0x28, %rsp\n"
    "mov  %r8, %rbx\n"
    "call *g_tramp_list(%rip)\n"
    "mov  %rbx, %rcx\n"
    "call list_post\n"
    "add  $0x28, %rsp\n"
    "pop  %rdi\n"
    "pop  %rsi\n"
    "pop  %rbp\n"
    "pop  %rbx\n"
    "ret\n");
}

__declspec(dllexport) int fl26_join_july_extra(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0 || n > MAX_IDS) return -1;
  g_njuly = 0;
  for (int i = 0; i < n; i++) {
    uint16_t id = v[2 * i], conf = v[2 * i + 1];
    if (!id || conf > 15) continue;
    int dup = 0;
    for (int j = 0; j < g_njuly; j++) if (g_july_extra[j] == id) dup = 1;
    if (dup) continue;
    g_july_extra[g_njuly] = id; g_july_was[g_njuly] = 0;
    g_njuly++;
  }
  char buf[160]; list_ids(g_july_extra, g_njuly, buf, sizeof buf);
  logf("July builder super cups: %d ids [%s]", g_njuly, buf);

  if (g_njuly && !g_tramp_list && g_base) {
    int r = hook((unsigned char*)(uintptr_t)(g_base + LIST_RVA), SIG_LIST, 15, (void*)list_handler, &g_tramp_list);
    if (r) logf("July door list: hook at %llx failed (%d) -- the super cups stay off the door list",
                (unsigned long long)(g_base + LIST_RVA), r);
    else logf("July door list: hook live (%llx)", (unsigned long long)(g_base + LIST_RVA));
  }
  return g_njuly;
}

__declspec(dllexport) int fl26_join_builder_conf(const uint16_t* v, int n)
{
  if ((!v && n) || n < 0 || n > MAX_IDS) return -1;
  g_nbuilder_conf = 0;
  for (int i = 0; i < n; i++) {
    uint16_t id = v[2 * i], conf = v[2 * i + 1];
    if (!id || conf > 15) continue;

    int found = -1;
    for (int j = 0; j < g_nbuilder_conf; j++)
      if (g_builder_conf[j].id == id) { found = j; break; }

    if (found >= 0) g_builder_conf[found].conf = conf;
    else {
      g_builder_conf[g_nbuilder_conf].id = id;
      g_builder_conf[g_nbuilder_conf].conf = conf;
      g_nbuilder_conf++;
    }
  }
  logf("calendar-year builder runtime confs: %d", g_nbuilder_conf);
  return g_nbuilder_conf;
}

__declspec(dllexport) int fl26_join_calendar(const uint16_t* ids, int n)
{
  if ((!ids && n) || n < 0) return -1;
  if (n > MAX_IDS) n = MAX_IDS;
  for (int i = 0; i < n; i++) g_cal[i] = ids[i];
  g_ncal = n;
  logf("calendar-year leagues of ours (closed at New Year): %d", n);
  return n;
}

__declspec(dllexport) int fl26_join_teardown_extra(const uint16_t* ids, int n)
{
  if (!ids || n < 0 || n > MAX_TD_EXTRA) return -1;
  for (int i = 0; i < n; i++) g_td_extra[i] = ids[i];
  g_ntd_extra = n;
  logf("teardown extras (July list only): %d ids", n);
  return n;
}

#define STYPE_RVA 0x1576140
static const unsigned char SIG_STYPE[14] = {@GAME_22501184_14@};

static const uint32_t STYPE_RDATA[12] = {
  0x298b9c0, 0x298b9b0, 0x298b9d0, 0x298b9e0, 0x298ba10, 0x298b9f0,
  0x298ba00, 0x298ba50, 0x298ba20, 0x298ba30, 0x298ba60, 0x298ba40 };

static uint32_t STYPE_EXPECT[25][2] = {
  {2,0},{4,0},{5,0},{3,0},{7,0},{6,0},{22,0},{8,0},{9,0},{27,0},{15,0},{10,0},{11,0},{12,0},
  {14,2},{13,2},{16,1},{18,1},{23,1},{19,1},{17,3},{20,3},{21,1},{28,1},{24,1} };
static uint8_t g_stype[256];
static int g_stype_live = 0;
unsigned char* g_tramp_stype = 0;
uint32_t stype_handler(const int32_t* region)
{
  int32_t r = *region;
  if (r >= 0 && r < 256 && g_stype[r] != 0xff) return g_stype[r];
  if (!r) return 5;
  for (int i = 0; i < 25; i++) if ((int32_t)STYPE_EXPECT[i][0] == r) return STYPE_EXPECT[i][1];

  return (r >= 29 && r < 256) ? 0 : 5;
}

static int moved_region(int r)
{
  if (!g_stype_live || r < 0 || r >= 256 || g_stype[r] != 0) return 0;
  for (int i = 0; i < 25; i++) if ((int)STYPE_EXPECT[i][0] == r) return STYPE_EXPECT[i][1] == 1;
  return 0;
}

__declspec(dllexport) int fl26_join_season_types(const uint8_t* v, int n)
{
  if ((!v && n) || n < 0 || n > 256 || !g_base) return -1;
  memset(g_stype, 0xff, sizeof g_stype);
  int k = 0;
  for (int i = 0; i < n; i++) {
    uint8_t r = v[2 * i], t = v[2 * i + 1];
    if (t > 3) continue;
    g_stype[r] = t; k++;
  }
  if (!k) return 0;
  if (!g_stype_live) {
    for (int i = 0; i < 12; i++) {
      const uint32_t* q = (const uint32_t*)(uintptr_t)(g_base + STYPE_RDATA[i]);
      for (int j = 0; j < 2; j++)
        if (q[2 * j] != STYPE_EXPECT[2 * i + j][0] || q[2 * j + 1] > 3) {
          logf("season types: the exe's region table differs at pair %d -- nothing hooked", 2 * i + j);
          return -2;
        }
    }
    for (int i = 0; i < 12; i++) {
      const uint32_t* q = (const uint32_t*)(uintptr_t)(g_base + STYPE_RDATA[i]);
      for (int j = 0; j < 2; j++)
        if (q[2 * j + 1] != STYPE_EXPECT[2 * i + j][1]) {
          logf("season types: the exe plays region %u as type %u (FL26: %u) -- taken from the exe",
               q[2 * j], q[2 * j + 1], STYPE_EXPECT[2 * i + j][1]);
          STYPE_EXPECT[2 * i + j][1] = q[2 * j + 1];
        }
    }
    if (hook((unsigned char*)(uintptr_t)(g_base + STYPE_RVA), SIG_STYPE, 14, (void*)stype_handler, &g_tramp_stype)) {
      logf("season types: 0x141576140 does not match or could not be written -- nothing hooked");
      return -3;
    }
    g_stype_live = 1;
  }
  char buf[1400]; int p = 0;
  for (int r = 0; r < 256 && p < (int)sizeof buf - 12; r++)
    if (g_stype[r] != 0xff) p += snprintf(buf + p, sizeof buf - (size_t)p, "%d:%u ", r, g_stype[r]);
  buf[p] = 0;
  logf("season types from the world file (region:type, 0 August-May, 1 January-December): %s", buf);
  return k;
}

#define RECOUNT_RVA 0x14bc0a0
static const unsigned char SIG_RECOUNT[16] = {@GAME_3811632_16@};
#define REG128_RVA 0x1541639
static const unsigned char REG128_NEW[7] = { 0x0f,0xb6,0x80,0xfe,0x02,0x00,0x00 };
unsigned char* g_tramp_recount = 0;
static int g_regions_live = 0;
static volatile uint32_t g_regions_fixed = 0, g_regions_passes = 0;

static int reg128_live(void)
{
  return g_base && !memcmp((const void*)(uintptr_t)(g_base + REG128_RVA), REG128_NEW, sizeof REG128_NEW);
}

static int repair_block(unsigned char* block)
{
  unsigned char* rec = block + reg_off();
  uint32_t rows = fl26_regulation_rows(g_base);
  int fixed = 0;
  for (uint32_t i = 0; i < rows; i++, rec += REG_STRIDE) {
    if (*(const uint16_t*)rec == 0) continue;
    if (rec[0x2ff] == REG128_MARK) continue;
    rec[0x2fe] = (unsigned char)((*(const uint32_t*)(rec + 0x30c) >> 7) & 63);
    rec[0x2ff] = REG128_MARK;
    fixed++;
  }
  return fixed;
}

static int repair_regions(unsigned char* block)
{
  if (!reg128_live()) return 0;
  int fixed = 0;
  void** owner = *(void***)(uintptr_t)(g_base + OWNER_RVA);
  unsigned char* edit = owner ? (unsigned char*)owner[0x48 / 8] : 0;
  if (edit) fixed += repair_block(edit);
  if (block && block != edit) fixed += repair_block(block);
  return fixed;
}

#include "brasil_grao_para.h"

void recount_pre(unsigned char* block)
{
  int n = repair_regions(block);
  br_grao_recount(block);
  g_regions_passes++;
  if (n) {
    g_regions_fixed += (uint32_t)n;
    static int logged = 0;
    if (logged++ < 40) logf("regions: %d regulation record(s) of an old career given their region from the 6-bit field (recount %u)", n, g_regions_passes);
  }
}

__attribute__((naked)) void recount_handler(void)
{
  __asm__ volatile(
    "push %rcx\n"
    "push %rdx\n"
    "push %r8\n"
    "push %r9\n"
    "push %r10\n"
    "push %r11\n"
    "push %rax\n"
    "sub  $0x20, %rsp\n"
    "call recount_pre\n"
    "add  $0x20, %rsp\n"
    "pop  %rax\n"
    "pop  %r11\n"
    "pop  %r10\n"
    "pop  %r9\n"
    "pop  %r8\n"
    "pop  %rdx\n"
    "pop  %rcx\n"
    "jmp  *g_tramp_recount(%rip)\n");
}

__declspec(dllexport) int fl26_join_regions(void)
{
  if (!g_base) return -1;
  if (!g_regions_live) {
    int r = hook((unsigned char*)(uintptr_t)(g_base + RECOUNT_RVA), SIG_RECOUNT, 16, (void*)recount_handler, &g_tramp_recount);
    if (r) { logf("regions: recount 0x1414bc0a0 hook failed (%d) -- old careers keep wrong regions", r); return r; }
    g_regions_live = 1;
  }
  int n = repair_regions(0);
  logf("regions: old-career repair hooked on the recount, %u rows per block, fl26reg128 %s, %d fixed now",
       fl26_regulation_rows(g_base), reg128_live() ? "live" : "not live yet", n);
  return 0;
}

__declspec(dllexport) int fl26_join_log(char* out, int cap)
{
  int n = g_log_len; if (n > cap - 1) n = cap - 1; if (n < 0) n = 0;
  memcpy(out, g_log, n); out[n] = 0;
  if (n < g_log_len) { memmove(g_log, g_log + n, g_log_len - n); g_log_len -= n; } else g_log_len = 0;
  return n;
}

__declspec(dllexport) void fl26_join_stats(uint32_t* out8)
{
  for (int i = 0; i < 8; i++) out8[i] = g_stat[i];
}

BOOL WINAPI DllMain(HINSTANCE h, DWORD reason, LPVOID r) { (void)h;(void)reason;(void)r; return TRUE; }
