/* Powered by FL ModStudio. Matozanato and contributors. BobZ96 modifications. See LICENSE and LICENSE-MIT. */
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <stdarg.h>
#include <stdlib.h>

#define COUNT_RVA  0x14d62c0
#define GET_RVA    0x14d6290
#define SET_RVA    0x14d6330
#define REG_RVA    0x14bb000
#define OWNER_RVA  0x3705e10
#define PICK_PREVIEW_CALL 0xc98bcf
#define PICK_PREVIEW_RVA  0xc6ccb0
#define COMP_REG_RVA      0x15177e0

#define SLOTS       123
#define STRIDE      750
#define COUNT_OFF   0x5a168

static unsigned        g_slots  = SLOTS;
static unsigned        g_cntoff = COUNT_OFF;
static const uint32_t* g_off    = 0;
static const uint32_t* g_cap    = 0;
static int      slot_ok(unsigned s) { return s < g_slots && (!g_off || s != 123); }
static unsigned slot_cap(unsigned s) { return g_cap ? g_cap[s] : STRIDE; }
static uint32_t* slot_list(void* self, unsigned s)
{ return (uint32_t*)self + (g_off ? g_off[s] : s * STRIDE); }
static uint16_t* slot_count(void* self, unsigned s)
{ return (uint16_t*)((unsigned char*)self + g_cntoff + s * 2); }
#define REG_CLUBS   0x170
#define MAX_CLUBS   48
#define HANDLE_SHIFT 14

#define MAX_CFG     16
#define MAX_GROUPS  16
#define MAX_PICK    128

#define SLOTFN_COUNT1_RET 0x1263bdb
#define SLOTFN_GET_RET    0x1263bfe
#define SLOTFN_COUNT2_RET 0x12640cf

#define MLDEF_SLOT        0x48
#define MLDEF_COUNT1_RET  0x1264f9a
#define MLDEF_GET_RET     0x1264fc5
#define MLDEF_COUNT2_RET  0x1265055

#define RSSEL_SLOT        0x4d
#define RSSEL_COUNT1_RET  0x156224c
#define RSSEL_GET_RET     0x1562272
#define RSSEL_COUNT2_RET  0x156242f
static int g_mldef, g_rssel;
static int mldef_call(uintptr_t ra, unsigned slot)
{
  return (g_mldef && slot == MLDEF_SLOT &&
          (ra == MLDEF_COUNT1_RET || ra == MLDEF_GET_RET || ra == MLDEF_COUNT2_RET)) ||
         (g_rssel && slot == RSSEL_SLOT &&
          (ra == RSSEL_COUNT1_RET || ra == RSSEL_GET_RET || ra == RSSEL_COUNT2_RET));
}
static int is_pool(unsigned slot) { return slot == 69 || slot == 70 || slot == 73 || slot == 75; }
static unsigned g_own[4];
static int      g_nown;
static int owned(unsigned slot)
{
  for (int k = 0; k < g_nown; k++) if (g_own[k] == slot) return 1;
  return 0;
}
static int pool_index(unsigned slot)
{
  return slot == 69 ? 0 : slot == 70 ? 1 : slot == 73 ? 2 : slot == 75 ? 3 : -1;
}

#define MAX_KEEP 512

typedef struct { uint16_t slot; uint16_t reg; } fl26_clubs_cfg_t;

typedef void* (*reg_fn)(void*, unsigned);

static uint64_t g_base;
#include "fl26layout.h"
static fl26_clubs_cfg_t g_cfg[MAX_CFG];
static int      g_ncfg;
static uint32_t g_list[MAX_CFG][MAX_PICK];
static int      g_n[MAX_CFG];
static int      g_grouped_slot = -1;
static int      g_group_count;
static uint16_t g_group_regs[MAX_GROUPS];
static int      g_group_last_count;
static uint16_t g_preview_regs[4];
typedef uint32_t* (*preview_fn)(uint32_t*, uint32_t, void*);
static preview_fn g_preview_base;
static uint32_t g_stat[4];
static uint32_t g_pool[STRIDE];
static int      g_npool = -1;
static unsigned g_pool_slot = SLOTS;
static uint32_t g_pool_calls;
static uint32_t g_keep[MAX_KEEP];
static int      g_nkeep;
static uint32_t g_kp[4][STRIDE];
static int      g_kn[4] = { -1, -1, -1, -1 };

static char g_log[4096];
static volatile long g_log_len;

static void logf(const char* fmt, ...)
{
  char line[256];
  va_list ap; va_start(ap, fmt);
  int n = vsnprintf(line, sizeof line - 1, fmt, ap);
  va_end(ap);
  if (n < 0) return;
  if (n > (int)sizeof line - 2) n = (int)sizeof line - 2;
  line[n++] = '\n';
  long len = g_log_len;
  if (len + n >= (long)sizeof g_log) return;
  memcpy(g_log + len, line, n);
  g_log_len = len + n;
}

static void* block(void)
{
  unsigned char* owner = *(unsigned char**)(uintptr_t)(g_base + OWNER_RVA);
  return owner ? *(void**)(owner + 0x48) : 0;
}

static int cfg_index(unsigned slot)
{
  for (int i = 0; i < g_ncfg; i++) if (g_cfg[i].slot == slot) return i;
  return -1;
}

static int append_reg(void* blk, unsigned id, uint32_t* list, int count, int capacity)
{
  void* reg = ((reg_fn)(uintptr_t)(g_base + REG_RVA))(blk, id);
  if (!reg || *(uint16_t*)reg != id) return -1;
  uint32_t* h = (uint32_t*)((unsigned char*)reg + REG_CLUBS);
  int end = count;
  for (int k = 0; k < MAX_CLUBS; k++) {
    uint32_t v = h[k];
    if (v == 0xffffffffu || v == 0) break;
    if (end >= capacity) return -1;
    list[end++] = v >> HANDLE_SHIFT;
  }
  return end > count ? end : -1;
}

static int rebuild(int i)
{
  g_n[i] = -1;
  void* blk = block();
  if (!blk) return 0;
  int n = 0;
  if (i == g_grouped_slot) {
    for (int group = 0; group < g_group_count; group++) {
      n = append_reg(blk, g_group_regs[group], g_list[i], n, MAX_PICK);
      if (n < 0) return 0;
    }
    int unique = 0;
    for (int k = 0; k < n; k++) {
      int duplicate = 0;
      for (int j = 0; j < unique; j++) duplicate |= g_list[i][j] == g_list[i][k];
      if (!duplicate) g_list[i][unique++] = g_list[i][k];
    }
    n = unique;
    if (g_group_last_count != n) {
      g_group_last_count = n;
      logf("fl26clubs: grouped division has %d unique clubs in the selector", n);
    }
  } else {
    n = append_reg(blk, g_cfg[i].reg, g_list[i], 0, MAX_CLUBS);
  }
  if (n <= 0) return 0;
  g_n[i] = n;
  g_stat[2]++;
  return n;
}

__declspec(dllexport) int fl26_clubs_grouped(unsigned slot, const uint16_t* regs, int n)
{
  if (!g_base || !slot_ok(slot) || !regs || n < 2 || n > MAX_GROUPS) return 9;
  int i = cfg_index(slot);
  if (i < 0) {
    if (g_ncfg == MAX_CFG) return 9;
    i = g_ncfg++;
  }
  g_cfg[i] = (fl26_clubs_cfg_t){(uint16_t)slot, regs[0]};
  g_n[i] = -1;
  g_grouped_slot = i;
  g_group_count = n;
  g_group_last_count = 0;
  memcpy(g_group_regs, regs, (size_t)n * sizeof(*regs));
  logf("fl26clubs: division slot %u lists clubs from %d groups", slot, n);
  return 0;
}

static uint32_t* division_preview(uint32_t* output, uint32_t competition, void* selector)
{
  typedef unsigned (*get_reg_fn)(uint32_t*, uint8_t*);
  uint32_t* result = g_preview_base(output, competition, selector);
  if (!result) return result;
  uint8_t exact = 0;
  unsigned reg = (uint16_t)((get_reg_fn)(uintptr_t)(g_base + COMP_REG_RVA))(&competition, &exact);
  for (unsigned i = 0; i < sizeof g_preview_regs / sizeof g_preview_regs[0]; i++) {
    if (g_preview_regs[i] != reg) continue;
    for (unsigned cup = 1; cup <= 6; cup++) result[cup] = 0xffffffffu;
    if (i >= 2) {
      void* career = block();
      reg_fn lookup = (reg_fn)(uintptr_t)(g_base + REG_RVA);
      const unsigned char* upper = career ? lookup(career, g_preview_regs[i - 1]) : NULL;
      const unsigned char* lower = career && i == 2 ? lookup(career, g_preview_regs[3]) : NULL;
      if (upper && *(const uint16_t*)upper == g_preview_regs[i - 1])
        memcpy(&result[7], upper + 0x80, sizeof result[7]);
      if (lower && *(const uint16_t*)lower == g_preview_regs[3])
        memcpy(&result[8], lower + 0x80, sizeof result[8]);
      else if (i == 3)
        result[8] = UINT32_MAX;
    }
    break;
  }
  return result;
}

static unsigned char* preview_thunk(uintptr_t call)
{
  uintptr_t at = (call + 65535) & ~(uintptr_t)65535;
  const uintptr_t end = call + 0x7fff0000u;
  MEMORY_BASIC_INFORMATION range;
  while (at < end && VirtualQuery((void*)at, &range, sizeof range)) {
    uintptr_t next = (uintptr_t)range.BaseAddress + range.RegionSize;
    if (range.State == MEM_FREE && next - at >= 128) {
      unsigned char* page = VirtualAlloc((void*)at, 128, MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE);
      if (page) return page;
    }
    at = (next + 65535) & ~(uintptr_t)65535;
  }
  return 0;
}

static void preview_relative(unsigned char* operand, const unsigned char* target)
{
  int32_t distance = (int32_t)((uintptr_t)target - (uintptr_t)(operand + 4));
  memcpy(operand, &distance, sizeof distance);
}

static void preview_detour(unsigned char* site, size_t length, const unsigned char* target)
{
  site[0] = 0xe9;
  preview_relative(site + 1, target);
  memset(site + 5, 0x90, length - 5);
  FlushInstructionCache(GetCurrentProcess(), site, length);
}

__declspec(dllexport) int fl26_clubs_clean_division_preview(const uint16_t* regs, int n)
{
  static const unsigned char model[] = {0x4c,0x8b,0x87,0x98,0,0,0,0x48,0xb8};
  static const unsigned char following[] = {@ARRAY_13205972_7@};
  static const unsigned char jump[] = {0xff, 0x25, 0, 0, 0, 0};
  static const unsigned char names_original[] = {@ARRAY_13206192_17@};
  static const unsigned char rows_original[] = {@ARRAY_13206477_7@};
  if (!g_base || !regs || n != 4) return 9;
  unsigned char* call = (unsigned char*)(uintptr_t)(g_base + PICK_PREVIEW_CALL);
  unsigned char* names_site = (unsigned char*)(uintptr_t)(g_base + 0xc98cb0);
  unsigned char* rows_site = (unsigned char*)(uintptr_t)(g_base + 0xc98dcd);
  if (call[0] != 0xe8 || memcmp(call + 5, following, sizeof following) ||
      memcmp(names_site, names_original, sizeof names_original) ||
      memcmp(rows_site, rows_original, sizeof rows_original))
    return 9;
  int32_t rel;
  memcpy(&rel, call + 1, sizeof rel);
  uintptr_t previous = (uintptr_t)(call + 5) + (intptr_t)rel;
  int with_model = previous != g_base + PICK_PREVIEW_RVA;
  if (with_model) {

    const unsigned char* bridge = (const unsigned char*)previous;
    MEMORY_BASIC_INFORMATION page;
    if (!VirtualQuery(bridge, &page, sizeof page) || page.State != MEM_COMMIT ||
        memcmp(bridge, model, sizeof model) || bridge[17] != 0xff || bridge[18] != 0xe0)
      return 9;
    memcpy(&previous, bridge + sizeof model, sizeof previous);
  }
  unsigned char* thunk = preview_thunk((uintptr_t)call);
  if (!thunk) return 10;
  size_t offset = with_model ? 7 : 0;
  uintptr_t target = (uintptr_t)division_preview;
  if (with_model) memcpy(thunk, model, offset);
  memcpy(thunk + offset, jump, sizeof jump);
  memcpy(thunk + offset + sizeof jump, &target, sizeof target);

  unsigned char names_code[] = {@ARRAY_13206192_11@,117,12,139,69,219,131,248,255,15,132,0,0,0,0,233,0,0,0,0};
  unsigned char rows_code[] = {@ARRAY_5305367_5@,15,133,0,0,0,0,137,248,209,232,139,68,5,219,131,248,255,15,132,0,0,0,0,65,137,7,233,0,0,0,0};
  unsigned char* names = thunk + 32;
  unsigned char* rows = thunk + 64;
  memcpy(names, names_code, sizeof names_code);
  memcpy(rows, rows_code, sizeof rows_code);
  preview_relative(names + 21, (unsigned char*)(uintptr_t)(g_base + 0xc98d6a));
  preview_relative(names + 26, names_site + sizeof names_original);
  preview_relative(rows + 7, (unsigned char*)(uintptr_t)(g_base + 0xc98e24));
  preview_relative(rows + 24, (unsigned char*)(uintptr_t)(g_base + 0xc98e24));
  preview_relative(rows + 32, rows_site + sizeof rows_original);
  FlushInstructionCache(GetCurrentProcess(), thunk, 64 + sizeof rows_code);
  DWORD old;
  size_t protected_length = (size_t)(rows_site + sizeof rows_original - call);
  if (!VirtualProtect(call, protected_length, PAGE_EXECUTE_READWRITE, &old)) {
    VirtualFree(thunk, 0, MEM_RELEASE);
    return 11;
  }
  int32_t delta = (int32_t)((uintptr_t)thunk - (uintptr_t)(call + 5));
  g_preview_base = (preview_fn)previous;
  memcpy(g_preview_regs, regs, sizeof g_preview_regs);
  memcpy(call + 1, &delta, sizeof delta);
  FlushInstructionCache(GetCurrentProcess(), call, 5);
  preview_detour(names_site, sizeof names_original, names);
  preview_detour(rows_site, sizeof rows_original, rows);
  DWORD unused;
  VirtualProtect(call, protected_length, old, &unused);
  logf("fl26clubs: Brazilian division picker has independent upper and lower league rows");
  return 0;
}

static int kept_out(uint32_t v)
{
  for (int j = 0; j < g_nkeep; j++) if (g_keep[j] == v) return 1;
  return 0;
}

static unsigned pool_build(void* self, unsigned slot, int i)
{
  g_npool = 0; g_pool_slot = slot; g_pool_calls++;
  unsigned n = *slot_count(self, slot);
  if (n > slot_cap(slot)) n = slot_cap(slot);
  int ours = rebuild(i);
  const uint32_t* stored = slot_list(self, slot);
  for (unsigned k = 0; k < n; k++) {
    uint32_t v = stored[k];
    int mine = kept_out(v);
    for (int j = 0; j < ours && !mine; j++) if (g_list[i][j] == v) mine = 1;
    if (!mine) g_pool[g_npool++] = v;
  }
  return (unsigned)g_npool;
}

static int is_pad(uint32_t v) { return v == 0 || v == 0x3ffffu || v == 0xffffffffu; }

static void*    g_hi_self[4];
static unsigned g_hi[4];

#define EDIT_REFILL_SET_RET 0x1f14afb

__declspec(dllexport) void set_hook(void* self, unsigned slot, unsigned idx, uint32_t v)
{
  if (!slot_ok(slot) || idx >= slot_cap(slot)) return;
  slot_list(self, slot)[idx] = v;
  int p = pool_index(slot);
  if (p < 0) return;
  uintptr_t ra = (uintptr_t)__builtin_return_address(0) - (uintptr_t)g_base;
  if (ra != EDIT_REFILL_SET_RET) {
    if (g_hi_self[p] == self) { g_hi_self[p] = 0; g_hi[p] = 0; }
    return;
  }
  if (g_hi_self[p] != self || idx == 0) { g_hi_self[p] = self; g_hi[p] = 0; }
  if (idx + 1 > g_hi[p]) g_hi[p] = idx + 1;
}

static int g_kp_said[4];

static unsigned keep_build(void* self, unsigned slot, int p)
{
  unsigned n = *slot_count(self, slot);
  if (n > slot_cap(slot)) n = slot_cap(slot);
  const uint32_t* stored = slot_list(self, slot);
  unsigned len = n;
  if (g_hi_self[p] == self && g_hi[p] > n) {
    len = g_hi[p];
    if (!g_kp_said[p]) {
      g_kp_said[p] = 1;
      logf("fl26clubs: slot %u was written %u past its count of %u (an Edit list) -- served to its end",
           slot, len - n, n);
    }
  }
  int m = 0;
  for (unsigned k = 0; k < len; k++) {
    uint32_t v = stored[k];
    if (k >= n && is_pad(v)) continue;
    if (kept_out(v)) continue;
    int dup = 0;
    if (k >= n) for (int j = 0; j < m && !dup; j++) if (g_kp[p][j] == v) dup = 1;
    if (!dup) g_kp[p][m++] = v;
  }
  g_kn[p] = m;
  return (unsigned)m;
}

#define S73_IDS        (1u << 18)
#define S73_SWITCH     0x1264208
#define S73_TABLE      0x12641e8
#define S73_FLAG_SITE  0x1263f7c
#define S73_LIST_SITE  0x1263b77
#define S73_TCNT_SITE  0x14bb5fa
#define S73_TEAM_SITE  0x14bb600
#define S73_SLOTFN     0x1263b40
#define S73_LIST_MAX   2048
typedef struct { uint8_t mark[S73_IDS]; uint32_t league[S73_IDS / 32]; } s73_t;
static s73_t           g_s73buf[2];
static s73_t* volatile g_s73 = &g_s73buf[0];
static uint64_t        g_s73_fp;
static volatile long   g_s73_lock;
static const uint8_t*  g_s73_switch;

static uint32_t s73_disp(uint32_t site, int oplen) { return *(const uint32_t*)(uintptr_t)(g_base + site + oplen); }
#define g_s73_flag s73_disp(S73_FLAG_SITE, 2)
#define g_s73_list s73_disp(S73_LIST_SITE, 3)
#define g_s73_tcnt s73_disp(S73_TCNT_SITE, 2)
#define g_s73_team s73_disp(S73_TEAM_SITE, 3)
static int             g_s73_hooks;
static int             g_s73_h75;
static int             g_s73_said;
static uint64_t        g_s73_rest_key;
typedef uint32_t (*s73_slotfn_t)(void* ctx, const uint32_t* team);
static s73_slotfn_t    g_s73_slotfn;
static _Thread_local uint32_t t_fd[S73_LIST_MAX];
static _Thread_local int      t_nfd = -1;
static _Thread_local unsigned t_fd_slot = ~0u;

static int pool_win(int v) { return v == 69 || v == 70 || v == 73; }

static int sf_value(unsigned s)
{
  if (s < 16 || s > 80 || !g_s73_switch) return (int)s;
  unsigned char* blk = (unsigned char*)block();
  int flag = blk ? blk[g_s73_flag] != 0 : 0;
  switch (g_s73_switch[s - 16]) {
    case 0: return flag ? (int)s : 69;
    case 1: return flag ? (int)s : 73;
    case 2: case 3: return 73;
    case 4: return 70;
    case 5: return 69;
    case 6: return -1;
    default: return (int)s;
  }
}
static int s73_in(const uint32_t* bits, uint32_t t) { return t < S73_IDS && (bits[t >> 5] >> (t & 31) & 1); }

static int s73_reg_list(int i, uint32_t* out, int cap)
{
  void* blk = block();
  if (!blk) return 0;
  int n = 0;
  if (i == g_grouped_slot) {
    for (int g = 0; g < g_group_count; g++) {
      n = append_reg(blk, g_group_regs[g], out, n, cap);
      if (n < 0) return 0;
    }
    int u = 0;
    for (int k = 0; k < n; k++) {
      int d = 0;
      for (int j = 0; j < u && !d; j++) d = out[j] == out[k];
      if (!d) out[u++] = out[k];
    }
    return u;
  }
  n = append_reg(blk, g_cfg[i].reg, out, 0, cap < MAX_CLUBS ? cap : MAX_CLUBS);
  return n > 0 ? n : 0;
}

static int s73_seen(void* self, unsigned s, uint32_t* out, int cap)
{
  if (!self || !slot_ok(s)) return 0;
  int i = cfg_index(s);
  unsigned n = *slot_count(self, s);
  if (n > slot_cap(s)) n = slot_cap(s);
  const uint32_t* st = slot_list(self, s);
  int m = 0;
  if (i >= 0 && is_pool(s) && !owned(s)) {
    uint32_t ours[MAX_PICK];
    int no = s73_reg_list(i, ours, MAX_PICK);
    for (unsigned k = 0; k < n && m < cap; k++) {
      int mine = kept_out(st[k]);
      for (int j = 0; j < no && !mine; j++) mine = ours[j] == st[k];
      if (!mine) out[m++] = st[k];
    }
    return m;
  }
  if (i >= 0) {
    int r = s73_reg_list(i, out, cap);
    if (r) return r;
  } else if (pool_index(s) >= 0) {
    int p = pool_index(s);
    unsigned len = g_hi_self[p] == self && g_hi[p] > n ? g_hi[p] : n;
    if (len > slot_cap(s)) len = slot_cap(s);
    for (unsigned k = 0; k < len && m < cap; k++) {
      uint32_t v = st[k];
      if ((k >= n && is_pad(v)) || kept_out(v)) continue;
      int dup = 0;
      if (k >= n) for (int j = 0; j < m && !dup; j++) dup = out[j] == v;
      if (!dup) out[m++] = v;
    }
    return m;
  }
  for (unsigned k = 0; k < n && m < cap; k++) out[m++] = st[k];
  return m;
}

static void* s73_self(void)
{
  unsigned char* blk = (unsigned char*)block();
  return blk ? blk + g_s73_list : 0;
}

static uint64_t s73_fingerprint(void* self)
{
  uint64_t h = 1469598103934665603ull ^ (uint64_t)(uintptr_t)self;
  for (unsigned s = 0; s < g_slots; s++) { h ^= *slot_count(self, s) + ((uint64_t)s << 20); h *= 1099511628211ull; }
  uint32_t buf[MAX_PICK];
  for (int i = 0; i < g_ncfg; i++) {
    int n = s73_reg_list(i, buf, MAX_PICK);
    h ^= (uint64_t)n << 32 | (n ? buf[0] : 0); h *= 1099511628211ull;
    h ^= n ? buf[n - 1] : 0; h *= 1099511628211ull;
  }
  return h;
}

static void s73_build(void* self, s73_t* b)
{
  static uint32_t buf[S73_LIST_MAX];
  memset(b, 0, sizeof *b);
  for (unsigned s = 0; s < g_slots; s++) {
    if (s == 123) continue;
    int v = sf_value(s);
    if (v < 0) continue;
    int own = !pool_win(v) && v != 75 && v != 123;
    if (!pool_win(v) && !own) continue;
    int n = s73_seen(self, s, buf, S73_LIST_MAX);
    for (int k = 0; k < n; k++) {
      uint32_t t = buf[k];
      if (!t || t >= S73_IDS - 1) continue;
      if (own) b->league[t >> 5] |= 1u << (t & 31);
      else if (!b->mark[t]) b->mark[t] = (uint8_t)v;
    }
  }
}

static s73_t* s73_refresh(void)
{
  void* self = s73_self();
  if (!g_s73_switch || !self) return 0;
  uint64_t fp = s73_fingerprint(self);
  if (fp == g_s73_fp) return g_s73;
  if (InterlockedCompareExchange(&g_s73_lock, 1, 0)) return g_s73;
  s73_t* spare = g_s73 == &g_s73buf[0] ? &g_s73buf[1] : &g_s73buf[0];
  s73_build(self, spare);
  g_s73 = spare;
  g_s73_fp = fp;
  InterlockedExchange(&g_s73_lock, 0);
  return g_s73;
}

static int s73_brasil(void)
{
  static int ok;
  if (!ok) {
    HMODULE layer = GetModuleHandleA("fl26brasil.dll");
    ok = layer && GetProcAddress(layer, "fl26_swiss_club_pool");
  }
  return ok;
}
static int s73_on(void)
{
  int on = g_s73_switch && g_s73_hooks == 4 && s73_brasil();
  if (on && !g_s73_said) {
    g_s73_said = 1;
    logf("fl26clubs: HI-SLOT73 on -- a club of a league gets its league's slot, not the pool a feeder slot "
         "sends it to; the cups' fill keeps the pool through the table");
  }
  return on;
}

static int s73_count(void* self, unsigned slot, uintptr_t ra, unsigned* r)
{
  if (ra == SLOTFN_COUNT1_RET) {
    t_fd_slot = ~0u; t_nfd = -1;
    if (slot == 0) s73_refresh();
    int v = sf_value(slot);
    if (!pool_win(v) || owned(slot) || !s73_on()) return 0;
    const s73_t* t = g_s73;
    static _Thread_local uint32_t seen[S73_LIST_MAX];
    int n = s73_seen(self, slot, seen, S73_LIST_MAX), m = 0;
    for (int k = 0; k < n; k++) if (!s73_in(t->league, seen[k])) t_fd[m++] = seen[k];
    t_nfd = m; t_fd_slot = slot;
    *r = (unsigned)m;
    return 1;
  }
  if (ra == SLOTFN_COUNT2_RET && t_fd_slot == slot && t_nfd >= 0) { *r = (unsigned)t_nfd; return 1; }
  return 0;
}

static uint16_t g_pool_cty[4] = { 0xffff, 0xffff, 0xffff, 0xffff };
static const uint32_t S73_READERS[5] = { 0x1354dc9, 0x1358f74, 0x135a8c5, 0x135b175, 0x135ae09 };
#define S73_THUNK 160
static int s73_thunk(const unsigned char* stub, unsigned char* out, uintptr_t at, uintptr_t* back)
{
  if (stub[0] != 0x0f || stub[1] != 0xb7 || (stub[2] & 0xc0) != 0x80 || memcmp(stub + 3, "@ESC_223415_4@", 4)) return 0;
  int rm = stub[2] & 7;
  if (rm == 4 || rm == 5) return 0;
  if (stub[7] != 0x66 || stub[8] != 0xc1 || stub[10] != 0x08) return 0;
  int L = stub[11] == 0x25 ? 16 : stub[11] == 0x81 ? 17 : 0;
  if (!L || stub[L] != 0x83 || !(pool_win(stub[L + 2]) || stub[L + 2] == 75) || stub[L + 3] != 0xe9) return 0;
  int P = stub[L + 2];
  L += 3;
  *back = (uintptr_t)stub + L + 5 + (intptr_t)*(const int32_t*)(stub + L + 1);
  unsigned char* o = out;
  memcpy(o, stub, L); o += L;
  *o++ = 0x0f; *o++ = 0x85; unsigned char* jmark = o; o += 4;
  *o++ = 0x41; *o++ = 0x52; *o++ = 0x41; *o++ = 0x53;
  *o++ = 0x44; *o++ = 0x0f; *o++ = 0xb7; *o++ = (unsigned char)(0x90 | rm); *o++ = 0x18; *o++ = 0x04; *o++ = 0; *o++ = 0;
  *o++ = 0x41; *o++ = 0x81; *o++ = 0xe2; *o++ = 0xff; *o++ = 0x01; *o++ = 0; *o++ = 0;
  *o++ = 0x49; *o++ = 0xbb; { uint64_t a = (uint64_t)(uintptr_t)&g_pool_cty[pool_index((unsigned)P)]; memcpy(o, &a, 8); o += 8; }
  *o++ = 0x66; *o++ = 0x45; *o++ = 0x3b; *o++ = 0x13;
  *o++ = 0x41; *o++ = 0x5b; *o++ = 0x41; *o++ = 0x5a;
  *o++ = 0x75; *o++ = 0x08;
  *o++ = 0x48; *o++ = 0x85; *o++ = 0xe4;
  *o++ = 0xe9; { int32_t d = (int32_t)(*back - (at + (o - out) + 4)); memcpy(o, &d, 4); o += 4; }
  memcpy(o, stub + L - 3, 3); o += 3;
  *o++ = 0xe9; { int32_t d = (int32_t)(*back - (at + (o - out) + 4)); memcpy(o, &d, 4); o += 4; }
  { int32_t d = (int32_t)(o - (jmark + 4)); memcpy(jmark, &d, 4); }
  *o++ = 0x41; *o++ = 0x52; *o++ = 0x41; *o++ = 0x53;
  *o++ = 0x44; *o++ = 0x8b; *o++ = (unsigned char)(0x10 | rm);
  *o++ = 0x41; *o++ = 0xc1; *o++ = 0xea; *o++ = 0x0e;
  *o++ = 0x49; *o++ = 0xbb; { uint64_t a = (uint64_t)(uintptr_t)&g_s73; memcpy(o, &a, 8); o += 8; }
  *o++ = 0x4d; *o++ = 0x8b; *o++ = 0x1b;
  *o++ = 0x43; *o++ = 0x80; *o++ = 0x3c; *o++ = 0x13; *o++ = (unsigned char)P;
  *o++ = 0x41; *o++ = 0x5b; *o++ = 0x41; *o++ = 0x5a;
  *o++ = 0xe9; { int32_t d = (int32_t)(*back - (at + (o - out) + 4)); memcpy(o, &d, 4); o += 4; }
  return (int)(o - out);
}

static unsigned char* s73_near(uintptr_t from, size_t size)
{
  uintptr_t at = (from + 65535) & ~(uintptr_t)65535, end = from + 0x7fff0000u;
  MEMORY_BASIC_INFORMATION range;
  while (at < end && VirtualQuery((void*)at, &range, sizeof range)) {
    uintptr_t next = (uintptr_t)range.BaseAddress + range.RegionSize;
    if (range.State == MEM_FREE && next - at >= size) {
      unsigned char* page = VirtualAlloc((void*)at, size, MEM_RESERVE | MEM_COMMIT, PAGE_EXECUTE_READWRITE);
      if (page) return page;
    }
    at = (next + 65535) & ~(uintptr_t)65535;
  }
  return 0;
}

static const uint32_t S73_CASES[8] = { 0x1263f74, 0x1263fc4, 0x1263d6e, 0x1263eac, 0x1263f01, 0x1263c34, 0x12640c1, 0x1263fde };

static int s73_install(uint64_t exe_base)
{
  const unsigned char* b = (const unsigned char*)(uintptr_t)exe_base;
  for (int k = 0; k < 8; k++)
    if (*(const uint32_t*)(b + S73_TABLE + 4 * k) != S73_CASES[k]) { logf("fl26clubs: HI-SLOT73 off -- the club-slot switch's targets differ"); return 0; }
  if (b[S73_SWITCH + 18 - 16] != 7 || b[S73_FLAG_SITE] != 0x80 || b[S73_FLAG_SITE + 1] != 0xb8 ||
      memcmp(b + S73_LIST_SITE, "@ESC_4839964_3@", 3) || memcmp(b + S73_TCNT_SITE, "@ESC_41088_2@", 2) ||
      memcmp(b + S73_TEAM_SITE, "@ESC_3192745_3@", 3)) {
    logf("fl26clubs: HI-SLOT73 off -- the club-slot function or the team table site differ");
    return 0;
  }
  g_s73_slotfn = (s73_slotfn_t)(uintptr_t)(exe_base + S73_SLOTFN);
  unsigned char* stub[4];
  for (int k = 0; k < 4; k++) {
    const unsigned char* site = b + S73_READERS[k];
    if (site[0] != 0xe9) { logf("fl26clubs: HI-SLOT73 off -- fl26slot7's stub of %llx is not there", (unsigned long long)(exe_base + S73_READERS[k])); return 0; }
    stub[k] = (unsigned char*)site + 5 + *(const int32_t*)(site + 1);
    uintptr_t back; unsigned char probe[S73_THUNK];
    if (!s73_thunk(stub[k], probe, (uintptr_t)stub[k], &back)) { logf("fl26clubs: HI-SLOT73 off -- stub of %llx not as fl26slot7 writes it", (unsigned long long)(exe_base + S73_READERS[k])); return 0; }
  }
  unsigned char* page = s73_near((uintptr_t)stub[0], 5 * S73_THUNK);
  if (!page) { logf("fl26clubs: HI-SLOT73 off -- no page near fl26slot7's stubs"); return 0; }
  g_s73_switch = b + S73_SWITCH;
  for (int k = 0; k < 4; k++) {
    uintptr_t back;
    unsigned char* th = page + S73_THUNK * k;
    s73_thunk(stub[k], th, (uintptr_t)th, &back);
    DWORD old;
    if (!VirtualProtect(stub[k], 5, PAGE_EXECUTE_READWRITE, &old)) break;
    stub[k][0] = 0xe9;
    int32_t d = (int32_t)((uintptr_t)th - ((uintptr_t)stub[k] + 5));
    memcpy(stub[k] + 1, &d, 4);
    VirtualProtect(stub[k], 5, old, &old);
    FlushInstructionCache(GetCurrentProcess(), stub[k], 5);
    g_s73_hooks++;
  }
  if (g_s73_hooks == 4) {
    const unsigned char* site = b + S73_READERS[4];
    unsigned char* st = site[0] == 0xe9 ? (unsigned char*)site + 5 + *(const int32_t*)(site + 1) : 0;
    uintptr_t back; unsigned char* th = page + S73_THUNK * 4; DWORD old;
    if (st && s73_thunk(st, th, (uintptr_t)th, &back) && VirtualProtect(st, 5, PAGE_EXECUTE_READWRITE, &old)) {
      st[0] = 0xe9;
      int32_t d = (int32_t)((uintptr_t)th - ((uintptr_t)st + 5));
      memcpy(st + 1, &d, 4);
      VirtualProtect(st, 5, old, &old);
      FlushInstructionCache(GetCurrentProcess(), st, 5);
      g_s73_h75 = 1;
    } else logf("fl26clubs: HI-SLOT-POOL -- slot 75's fill reader not hooked (fl26slot7's stub of %llx differs)", (unsigned long long)(exe_base + S73_READERS[4]));
  }
  FlushInstructionCache(GetCurrentProcess(), page, 5 * S73_THUNK);
  logf("fl26clubs: HI-SLOT73 -- %d fill reader(s) read the pool table (list object +0x%x, teams +0x%x)%s",
       g_s73_hooks, g_s73_list, g_s73_team, g_s73_h75 ? "; slot 75's too" : "");
  return g_s73_hooks;
}

__declspec(dllexport) uint32_t fl26_clubs_pool_of(uint32_t handle)
{
  const s73_t* t = s73_refresh();
  uint32_t id = handle >> 14;
  return t && id < S73_IDS ? t->mark[id] : 0;
}

static uint16_t g_home[S73_IDS];
static uint16_t g_home_cty[512];
static int home_ok(uint32_t s)
{ return s > 6 && s != 123 && s < 465 && !is_pool(s) && s != 26 && s != 27 && s != 30 && s != 67; }
__declspec(dllexport) int fl26_clubs_homes(const uint32_t* v, int n)
{
  int k = 0;
  memset(g_home, 0, sizeof g_home); memset(g_home_cty, 0, sizeof g_home_cty);
  for (int p = 0; p < 4; p++) g_pool_cty[p] = 0xffff;
  for (int i = 0; v && i < n; i++) {
    uint32_t key = v[2 * i], s = v[2 * i + 1];
    if ((key & 0xc0000000u) == 0x40000000u) {
      int p = pool_index(key & 0x1ff);
      if (p >= 0 && s && s < 0x1ff && g_pool_cty[p] == 0xffff) { g_pool_cty[p] = (uint16_t)s; k++; }
      continue;
    }
    if (!home_ok(s)) continue;
    if (key & 0x80000000u) { if ((key & 0x1ff) && !g_home_cty[key & 0x1ff]) { g_home_cty[key & 0x1ff] = (uint16_t)s; k++; } }
    else if (key && key < S73_IDS && !g_home[key]) { g_home[key] = (uint16_t)s; k++; }
  }
  logf("fl26clubs: HI-SLOT-POOL -- %d home(s) for clubs with no league of their own (state views, country's lowest league)", k);
  return k;
}
static uint32_t s73_home(const unsigned char* rec, uint32_t id)
{
  uint32_t s = id < S73_IDS ? g_home[id] : 0;
  return s ? s : g_home_cty[*(const uint16_t*)(rec + 0x418) & 0x1ff];
}

#define DV_MAX 2048
static uint16_t g_dv_slot[DV_MAX]; static uint32_t g_dv_key[DV_MAX]; static int g_ndv;
static uint16_t g_dv_a[S73_IDS], g_dv_b[S73_IDS];
static uint8_t  g_dv_over[S73_IDS / 8];
static uint16_t g_dv_n[512];
static uint8_t  g_dv_is[512], g_dv_on[512];
static uint64_t g_dv_hash;
__declspec(dllexport) int fl26_clubs_divisions(const uint32_t* v, int n)
{
  g_ndv = 0;
  for (int i = 0; v && i < n && g_ndv < DV_MAX; i++)
    if (v[2 * i] > 80 && v[2 * i] < 512 && v[2 * i] != 123 && v[2 * i + 1])
      { g_dv_slot[g_ndv] = (uint16_t)v[2 * i]; g_dv_key[g_ndv++] = v[2 * i + 1]; }
  logf("fl26clubs: HI-SLOT199 -- %d division line(s): a club's slot follows its division's lists (A8)", g_ndv);
  return g_ndv;
}

#define FD_CIDS 4096
#define FD_POOL 4096
static uint32_t g_fd_ids[FD_POOL], g_fd_used;
static uint32_t g_fd_off[FD_CIDS], g_fd_cap[FD_CIDS];
static uint16_t g_fd_n[FD_CIDS], g_fd_year[FD_CIDS];
static int g_fd_count;
__declspec(dllexport) int fl26_clubs_field(unsigned cid, unsigned year, const uint32_t* ids, int n)
{
  if (!cid || cid >= FD_CIDS || year < 2000 || year > 2999 || n < 0 || n > 4096 || (n && !ids)) return -1;
  for (int i = 0; i < n; i++) if (!ids[i] || ids[i] >= S73_IDS - 1) return -1;
  if ((uint32_t)n > g_fd_cap[cid]) {
    if (g_fd_used + (uint32_t)n > FD_POOL) { logf("fl26clubs: HI-CAMPO-COMPLETO -- field of %u refused: pool full", cid); return -1; }
    g_fd_off[cid] = g_fd_used; g_fd_cap[cid] = (uint32_t)n; g_fd_used += (uint32_t)n;
  }
  if (!g_fd_n[cid] && n) g_fd_count++;
  if (g_fd_n[cid] && !n) g_fd_count--;
  if (n) memcpy(g_fd_ids + g_fd_off[cid], ids, (size_t)n * sizeof *ids);
  if (g_fd_n[cid] != n || g_fd_year[cid] != year)
    logf("fl26clubs: HI-CAMPO-COMPLETO -- competition %u: field of %d club(s) for %u (%d competition field(s))", cid, n, year, g_fd_count);
  g_fd_n[cid] = (uint16_t)n; g_fd_year[cid] = (uint16_t)year;
  return n;
}

#define DV_RCNT  0x151018f
#define DV_RBASE 0x15101b9
#define DV_RLIM  0x15101a6
static const unsigned char* dv_regs(const unsigned char* blk, uint32_t* n)
{
  const unsigned char* b = (const unsigned char*)(uintptr_t)g_base;
  if (memcmp(b + DV_RCNT, "@ESC_8362935_3@", 3) || memcmp(b + DV_RBASE, "@ESC_3147565_3@", 3) || memcmp(b + DV_RLIM, "@ESC_23890_2@", 2)) return 0;
  uint32_t c = *(const uint32_t*)(blk + *(const uint32_t*)(b + DV_RCNT + 3)), lim = *(const uint32_t*)(b + DV_RLIM + 2);
  *n = c < lim ? c : lim;
  return blk + *(const uint32_t*)(b + DV_RBASE + 3);
}

#define INA_MAX 8
static uint32_t g_ina[INA_MAX]; static int g_nina;
static int dv_inactive(uint32_t id) { for (int i = 0; i < g_nina; i++) if (g_ina[i] == id) return 1; return 0; }
static int dv_in(uint32_t id, unsigned s)
{ return g_dv_a[id] == s || g_dv_b[id] == s || (g_dv_over[id >> 3] >> (id & 7) & 1); }

static void dv_build(const unsigned char* blk)
{
  static uint8_t miss[512];
  memset(g_dv_a, 0, sizeof g_dv_a); memset(g_dv_b, 0, sizeof g_dv_b); memset(g_dv_over, 0, sizeof g_dv_over);
  memset(g_dv_n, 0, sizeof g_dv_n); memset(g_dv_is, 0, sizeof g_dv_is); memset(g_dv_on, 0, sizeof g_dv_on);
  memset(miss, 0, sizeof miss);
  g_dv_hash = 1469598103934665603ull;
  g_nina = 0;
  { HMODULE jn = GetModuleHandleA("fl26join.dll");
    int (*ina)(uint32_t*, int) = jn ? (int (*)(uint32_t*, int))(void*)GetProcAddress(jn, "fl26_join_inativos") : 0;
    uint32_t v[3 * INA_MAX]; int n = ina ? ina(v, INA_MAX) : 0;
    for (int i = 0; i < n && i < INA_MAX; i++) {
      g_ina[g_nina++] = v[3 * i];
      g_dv_hash = (g_dv_hash ^ (0x494e4100000000ull + v[3 * i])) * 1099511628211ull;
    } }
  int grp = g_grouped_slot >= 0 ? (int)g_cfg[g_grouped_slot].slot : -1;
  if (grp > 0 && grp < 512) g_dv_is[grp] = 1;
  for (int k = 0; k < g_ndv; k++) g_dv_is[g_dv_slot[k]] = 1;
  uint32_t nr = 0;
  const unsigned char* t = (g_ndv || grp > 0) ? dv_regs(blk, &nr) : 0;
  if (!t) return;
  static uint8_t seen_reg[65536 / 8];
  memset(seen_reg, 0, sizeof seen_reg);
  unsigned year = 0;
  static uint16_t cyear[FD_CIDS];
  memset(cyear, 0, sizeof cyear);
  for (uint32_t i = 0; i < nr; i++) {
    const unsigned char* r = t + (size_t)i * 0x314;
    uint16_t id = *(const uint16_t*)r; uint32_t cid = *(const uint32_t*)(r + 0x80);
    if (id == 0xffff || !id) continue;
    { uint16_t y = *(const uint16_t*)(r + 0x2fc);
      if (y >= 2000 && y <= 2999) { if (y > year) year = y; if (cid < FD_CIDS && y > cyear[cid]) cyear[cid] = y; } }
    uint32_t cnt = *(const uint32_t*)(r + 0x308) >> 16 & 0x7f;
    if (cnt > MAX_CLUBS) cnt = MAX_CLUBS;
    for (int k = -1; k < g_ndv; k++) {
      unsigned s;
      if (k < 0) {
        int g = 0; while (g < g_group_count && g_group_regs[g] != id) g++;
        if (grp <= 0 || g == g_group_count) continue;
        s = (unsigned)grp;
      } else {
        if (g_dv_key[k] != cid && g_dv_key[k] != (0x10000u | id)) continue;
        s = g_dv_slot[k];
      }
      int listed = 0;
      for (uint32_t j = 0; j < cnt; j++) {
        uint32_t h = *(const uint32_t*)(r + REG_CLUBS + 4 * j), tid = h >> HANDLE_SHIFT;
        if (!h || h == 0xffffffffu || !tid || tid >= S73_IDS - 1) continue;
        listed++;
        g_dv_hash = (g_dv_hash ^ (h + ((uint64_t)s << 32))) * 1099511628211ull;
        if (dv_in(tid, s)) continue;
        if (!g_dv_a[tid]) g_dv_a[tid] = (uint16_t)s;
        else if (!g_dv_b[tid]) g_dv_b[tid] = (uint16_t)s;
        else g_dv_over[tid >> 3] |= (uint8_t)(1u << (tid & 7));
        if (g_dv_n[s] < 0xffff) g_dv_n[s]++;
      }
      if (k < 0 || (g_dv_key[k] & 0x10000u)) { if (!listed) miss[s] = 1; seen_reg[id >> 3] |= (uint8_t)(1u << (id & 7)); }
    }
  }
  for (int k = 0; g_fd_count && k < g_ndv; k++) {
    uint32_t cid = g_dv_key[k]; unsigned s = g_dv_slot[k];

    if ((cid & 0x10000u) || cid >= FD_CIDS || !g_fd_n[cid] || g_fd_year[cid] > year || cyear[cid] > g_fd_year[cid]) continue;
    int dup = 0;
    for (int j = 0; j < k && !dup; j++) dup = g_dv_key[j] == cid && g_dv_slot[j] == s;
    if (dup) continue;
    const uint32_t* f = g_fd_ids + g_fd_off[cid];
    for (unsigned i = 0; i < g_fd_n[cid]; i++) {
      uint32_t tid = f[i];
      g_dv_hash = (g_dv_hash ^ (((uint64_t)tid << 14) + ((uint64_t)s << 32) + g_fd_year[cid])) * 1099511628211ull;
      if (dv_in(tid, s)) continue;
      if (!g_dv_a[tid]) g_dv_a[tid] = (uint16_t)s;
      else if (!g_dv_b[tid]) g_dv_b[tid] = (uint16_t)s;
      else g_dv_over[tid >> 3] |= (uint8_t)(1u << (tid & 7));
      if (g_dv_n[s] < 0xffff) g_dv_n[s]++;
    }
  }
  for (int k = 0; k < g_ndv; k++)
    if ((g_dv_key[k] & 0x10000u) && !(seen_reg[(g_dv_key[k] & 0xffff) >> 3] >> (g_dv_key[k] & 7) & 1)) miss[g_dv_slot[k]] = 1;
  for (int g = 0; grp > 0 && g < g_group_count; g++)
    if (!(seen_reg[g_group_regs[g] >> 3] >> (g_group_regs[g] & 7) & 1)) miss[grp] = 1;
  for (unsigned s = 0; s < 512; s++) g_dv_on[s] = g_dv_is[s] && !miss[s] && g_dv_n[s] && s < g_slots;
}
static uint8_t g_a4_homed[S73_IDS / 8];

static uint32_t dv_slot(const unsigned char* rec, uint32_t id, uint32_t s)
{
  if (s <= 6 || s >= 512 || is_pool(s) || id >= S73_IDS - 1) return 0;
  if (dv_inactive(id)) return g_dv_is[s] ? 123 : 0;
  if ((g_a4_homed[id >> 3] >> (id & 7) & 1) && s73_home(rec, id) == s) return 0;
  int over = g_dv_over[id >> 3] >> (id & 7) & 1;
  uint32_t one = g_dv_a[id] && !g_dv_b[id] && !over && g_dv_on[g_dv_a[id]] && g_dv_n[g_dv_a[id]] <= slot_cap(g_dv_a[id]) ? g_dv_a[id] : 0;
  if (g_dv_on[s] && !dv_in(id, s)) {
    if (one) return one;
    if (g_dv_a[id]) return 0;
    uint32_t h = s73_home(rec, id);
    return h && h != s && h < g_slots && h < 512 && !g_dv_is[h] ? h : 123;
  }
  if (one && one != s && (s == 123 || (s >= 406 && s < 465 && !g_dv_is[s]))) return one;
  return 0;
}

#define LNAME_RVA   0x1509480
#define LNAME_NONE  0x15094e3
#define TREC_RVA    0x14bb580
#define SLABEL_RVA  0x0ea08e0
static const uint32_t LNAME_CALLS[3] = { 0xb11339, 0xb11397, 0xb94fd4 };
static const uint32_t* g_lname_none;
static void* lname_hook(void* out, const uint32_t* team)
{
  void* r = ((void* (*)(void*, const uint32_t*))(uintptr_t)(g_base + LNAME_RVA))(out, team);
  if (!r || !team || *(const uint64_t*)((const unsigned char*)r + 0x10) || !g_lname_none || *team == *g_lname_none) return r;
  void* blk = block();
  const unsigned char* rec = blk ? ((const unsigned char* (*)(void*, uint32_t))(uintptr_t)(g_base + TREC_RVA))(blk, *team) : 0;
  uint32_t s = rec ? lay_slot(rec) : 123;
  if (s != 123 && s < g_slots) ((void (*)(void*, uint32_t))(uintptr_t)(g_base + SLABEL_RVA))(r, s);
  return r;
}
static void lname_install(uint64_t exe_base)
{
  unsigned char* b = (unsigned char*)(uintptr_t)exe_base;
  for (int k = 0; k < 3; k++) {
    const unsigned char* c = b + LNAME_CALLS[k];
    if (c[0] != 0xe8 || LNAME_CALLS[k] + 5 + *(const int32_t*)(c + 1) != LNAME_RVA) {
      logf("fl26clubs: HI-SLOT-POOL -- League line not hooked (call %llx differs)", (unsigned long long)(exe_base + LNAME_CALLS[k]));
      return;
    }
  }
  if (memcmp(b + LNAME_NONE, "@ESC_3900_2@", 2)) { logf("fl26clubs: HI-SLOT-POOL -- League line not hooked (0x%x differs)", LNAME_NONE); return; }
  unsigned char* th = s73_near((uintptr_t)(b + LNAME_CALLS[0]), 16);
  if (!th) { logf("fl26clubs: HI-SLOT-POOL -- League line not hooked (no page near)"); return; }
  g_lname_none = (const uint32_t*)(b + LNAME_NONE + 6 + *(const int32_t*)(b + LNAME_NONE + 2));
  th[0] = 0x48; th[1] = 0xb8; { uint64_t a = (uint64_t)(uintptr_t)lname_hook; memcpy(th + 2, &a, 8); } th[10] = 0xff; th[11] = 0xe0;
  FlushInstructionCache(GetCurrentProcess(), th, 16);
  for (int k = 0; k < 3; k++) {
    unsigned char* c = b + LNAME_CALLS[k]; DWORD old;
    if (!VirtualProtect(c, 5, PAGE_EXECUTE_READWRITE, &old)) continue;
    int32_t d = (int32_t)((uintptr_t)th - ((uintptr_t)c + 5));
    memcpy(c + 1, &d, 4);
    VirtualProtect(c, 5, old, &old);
    FlushInstructionCache(GetCurrentProcess(), c, 5);
  }
  logf("fl26clubs: HI-SLOT-POOL -- League line: a club off the game's 29 named slots reads its slot's label");
}

#define LSLOT_RVA    0x1509c20
#define CT_COUNT_RVA 0x14fe1e0
#define CT_ROW_RVA   0x14fdd60
#define STRSET_RVA   0x0402370
#define LREG_CNT     0x151018f
#define LREG_BASE    0x15101b9
#define LREG_LIM     0x15101a6
#define LREG_TAG     0x40000000u
#define LREG_MASK    0x2000000000842ull
static const uint32_t LSLOT_SITES[4][2] = {
  { 0xc36686, 0xc36696 }, { 0xc6ea6b, 0xc6ea7e }, { 0xd2ccbe, 0xd2ccf9 }, { 0xdfb22a, 0xdfb23a } };
static uint8_t  g_ct[65536 / 8];
static uint32_t g_ct_rows = ~0u;
static int ct_has(uint16_t id)
{
  uint32_t n = ((uint32_t (*)(void))(uintptr_t)(g_base + CT_COUNT_RVA))();
  if (n != g_ct_rows) {
    unsigned char row[0x108];
    memset(g_ct, 0, sizeof g_ct);
    for (uint32_t i = 0; i < n; i++)
      if (((unsigned char (*)(uint32_t, void*))(uintptr_t)(g_base + CT_ROW_RVA))(i, row) & 1) {
        uint16_t r = *(const uint16_t*)row; g_ct[r >> 3] |= (uint8_t)(1u << (r & 7));
      }
    g_ct_rows = n;
  }
  return g_ct[id >> 3] >> (id & 7) & 1;
}

static const unsigned char* lreg_table(uint32_t* n)
{
  const unsigned char* b = (const unsigned char*)(uintptr_t)g_base;
  unsigned char* blk = block();
  if (!blk || memcmp(b + LREG_CNT, "@ESC_8362935_3@", 3) || memcmp(b + LREG_BASE, "@ESC_3147565_3@", 3)
      || memcmp(b + LREG_LIM, "@ESC_23890_2@", 2)) return 0;
  uint32_t c = *(const uint32_t*)(blk + *(const uint32_t*)(b + LREG_CNT + 3)), lim = *(const uint32_t*)(b + LREG_LIM + 2);
  *n = c < lim ? c : lim;
  return blk + *(const uint32_t*)(b + LREG_BASE + 3);
}
static uint32_t lreg_of(uint32_t team)
{
  uint32_t n = 0, later = 0;
  const unsigned char* t = lreg_table(&n);
  for (uint32_t i = 0; t && i < n; i++) {
    const unsigned char* r = t + (size_t)i * 0x314;
    uint16_t id = *(const uint16_t*)r;
    uint32_t f = *(const uint32_t*)(r + 0x308) >> 23 & 0x3f;
    if (id == 0xffff || !(LREG_MASK >> f & 1) || !r[2] || (*(const uint16_t*)(r + 0x2fc) == 0xffff && later)) continue;
    int k = *(const uint16_t*)(r + 0x30a) & 0x7f, hit = 0;
    for (int j = 0; j < k && !hit; j++) hit = *(const uint32_t*)(r + REG_CLUBS + 4 * j) == team;
    if (!hit) continue;
    if (*(const uint16_t*)(r + 0x2fc) != 0xffff) return LREG_TAG | i;
    if (ct_has(id)) later = LREG_TAG | i;
  }
  return later;
}
static uint32_t lslot_hook(const uint32_t* team)
{
  uint32_t r = ((uint32_t (*)(const uint32_t*))(uintptr_t)(g_base + LSLOT_RVA))(team);
  if (r != 123 || !team || (*team & 0x3fff) == 0x3fff) return r;
  void* blk = block();
  const unsigned char* rec = blk ? ((const unsigned char* (*)(void*, uint32_t))(uintptr_t)(g_base + TREC_RVA))(blk, *team) : 0;
  if (!rec) return r;
  uint32_t s = lay_slot(rec);
  if (s > 6 && s != 123 && s < g_slots && !is_pool(s)) return s;
  if (s != 123 && !is_pool(s)) return r;
  if ((*team >> 14) < S73_IDS && g_home[*team >> 14]) return g_home[*team >> 14];
  uint32_t g = lreg_of(*team);
  return g ? g : r;
}
static void* llabel_hook(void* out, uint32_t slot)
{
  uint32_t n = 0;
  const unsigned char* t = (slot & LREG_TAG) ? lreg_table(&n) : 0;
  if (!(slot & LREG_TAG)) return ((void* (*)(void*, uint32_t))(uintptr_t)(g_base + SLABEL_RVA))(out, slot);
  if (t && (slot & 0xffff) < n) {
    const char* name = (const char*)t + (size_t)(slot & 0xffff) * 0x314 + 2;
    ((void* (*)(void*, const char*, size_t))(uintptr_t)(g_base + STRSET_RVA))(out, name, strnlen(name, 0x7e));
  }
  return out;
}
static void lslot_install(uint64_t exe_base)
{
  unsigned char* b = (unsigned char*)(uintptr_t)exe_base;
  for (int k = 0; k < 4; k++) {
    const unsigned char* c = b + LSLOT_SITES[k][0], *l = b + LSLOT_SITES[k][1];
    if (c[0] != 0xe8 || LSLOT_SITES[k][0] + 5 + *(const int32_t*)(c + 1) != LSLOT_RVA
        || l[0] != 0xe8 || LSLOT_SITES[k][1] + 5 + *(const int32_t*)(l + 1) != SLABEL_RVA) {
      logf("fl26clubs: HI-LIGA-JOGADOR -- player League line not hooked (call %llx differs)",
           (unsigned long long)(exe_base + LSLOT_SITES[k][0]));
      return;
    }
  }
  unsigned char* th = s73_near((uintptr_t)(b + LSLOT_SITES[0][0]), 32);
  if (!th) { logf("fl26clubs: HI-LIGA-JOGADOR -- player League line not hooked (no page near)"); return; }
  void* fn[2] = { (void*)lslot_hook, (void*)llabel_hook };
  for (int j = 0; j < 2; j++) {
    unsigned char* p = th + 16 * j; uint64_t a = (uint64_t)(uintptr_t)fn[j];
    p[0] = 0x48; p[1] = 0xb8; memcpy(p + 2, &a, 8); p[10] = 0xff; p[11] = 0xe0;
  }
  FlushInstructionCache(GetCurrentProcess(), th, 32);
  for (int k = 0; k < 4; k++)
    for (int j = 0; j < 2; j++) {
      unsigned char* c = b + LSLOT_SITES[k][j]; DWORD old;
      if (!VirtualProtect(c, 5, PAGE_EXECUTE_READWRITE, &old)) continue;
      int32_t d = (int32_t)((uintptr_t)(th + 16 * j) - ((uintptr_t)c + 5));
      memcpy(c + 1, &d, 4);
      VirtualProtect(c, 5, old, &old);
      FlushInstructionCache(GetCurrentProcess(), c, 5);
    }
  logf("fl26clubs: HI-LIGA-JOGADOR -- player League line: no slot of the game -> the club's own slot, else its league");
}

static uint8_t g_pl[S73_IDS];
static void s73_pool_leagues(void)
{
  static uint32_t buf[MAX_PICK];
  memset(g_pl, 0, sizeof g_pl);
  for (int i = 0; i < g_ncfg; i++) {
    unsigned s = g_cfg[i].slot;
    if (!is_pool(s) || owned(s) || g_pool_cty[pool_index(s)] == 0xffff) continue;
    int n = s73_reg_list(i, buf, MAX_PICK);
    for (int k = 0; k < n; k++) { uint32_t t = buf[k]; if (t && t < S73_IDS && !g_pl[t]) g_pl[t] = (uint8_t)s; }
  }
}

__declspec(dllexport) int fl26_clubs_restore(void)
{
  if (!s73_on()) return 0;
  unsigned char* blk = (unsigned char*)block();
  if (!blk || !s73_refresh()) return 0;
  uint32_t count = *(const uint32_t*)(blk + g_s73_tcnt);
  if (!count || count > 0x4000) return 0;
  uint64_t key = (g_s73_fp ^ (uint64_t)(uintptr_t)blk) * 1099511628211ull + count;
  dv_build(blk);
  key = (key ^ g_dv_hash) * 1099511628211ull;
  if (key == g_s73_rest_key) return 0;
  int fixed = 0, pools = 0, homed = 0, onpool = 0, dvout = 0, dvin = 0;
  s73_pool_leagues();
  for (uint32_t i = 0; i < count; i++) {
    unsigned char* rec = blk + g_s73_team + (size_t)i * 0x690;
    uint32_t h = *(const uint32_t*)rec;
    if ((h & 0x3fff) != i || !(h >> 14) || (h >> 14) >= 0x3ffff) continue;
    if ((*(const uint32_t*)(rec + 0x420) >> 26 & 7) != 0) continue;
    uint32_t s = lay_slot(rec);
    uint32_t pl = g_pl[h >> 14];
    if (pl && (*(const uint16_t*)(rec + 0x418) & 0x1ff) == g_pool_cty[pool_index(pl)]) {
      if (s == pl || !(s == 123 || pool_win((int)s))) continue;
      logf("fl26clubs: HI-SLOT-POOL -- club %08x: slot %u -> %u (its league sits on that pool; not the pool's fill)", h, s, pl);
      lay_set_slot(rec, pl);
      fixed++; onpool++;
      continue;
    }
    uint32_t dv = dv_slot(rec, h >> 14, s);
    if (dv) {
      int ina = dv_inactive(h >> 14), out = ina || (g_dv_on[s] && !dv_in(h >> 14, s));
      if (dvout + dvin < 12 || ina)
        logf("fl26clubs: HI-SLOT199 -- club %08x: slot %u -> %u (%s)", h, s, dv, ina ? "sits this season out (ARG-INATIVO)" : out ? "not in the lists of the division on it" : "listed by that division");
      out ? dvout++ : dvin++;
      lay_set_slot(rec, dv);
      fixed++;
      continue;
    }
    if (!pool_win((int)s)) continue;
    pools++;
    uint32_t now = g_s73_slotfn(0, &h);
    if (now == s || now == 123 || now >= g_slots || is_pool(now)) {
      now = s73_home(rec, h >> 14);
      if (g_grouped_slot >= 0 && now == g_cfg[g_grouped_slot].slot && !dv_in(h >> 14, now)) now = 123;
      if (!now || now == s || now >= g_slots) continue;
      if (now != 123) g_a4_homed[(h >> 14) >> 3] |= (uint8_t)(1u << ((h >> 14) & 7));
      homed++;
      logf("fl26clubs: HI-SLOT-POOL -- club %08x: slot %u -> %u (home in its country; stays in the pool's fill)", h, s, now);
    } else
      logf("fl26clubs: HI-SLOT73 -- club %08x: slot %u -> %u (its own; the pool came from a feeder slot)", h, s, now);
    lay_set_slot(rec, now);
    fixed++;
  }
  g_s73_rest_key = key;
  if (fixed) logf("fl26clubs: HI-SLOT73 -- career checked: %d club(s) on a pool slot, %d moved to their own, %d to a home in their country, %d to their league on a pool", pools, fixed - homed - onpool - dvout - dvin, homed, onpool);
  if (dvout + dvin) logf("fl26clubs: HI-SLOT199 -- %d club(s) off a division that does not list them, %d onto the one that does (A8)", dvout, dvin);
  return fixed;
}

__declspec(dllexport) unsigned count_hook(void* self, unsigned slot)
{
  { uintptr_t ra = (uintptr_t)__builtin_return_address(0) - (uintptr_t)g_base; unsigned r;
    if ((ra == SLOTFN_COUNT1_RET || ra == SLOTFN_COUNT2_RET) && self && slot_ok(slot) && s73_count(self, slot, ra, &r)) return r; }
  int i = mldef_call((uintptr_t)__builtin_return_address(0) - (uintptr_t)g_base, slot) ? -1 : cfg_index(slot);
  if (i >= 0 && self && is_pool(slot) && !owned(slot)) {
    uintptr_t ra = (uintptr_t)__builtin_return_address(0) - (uintptr_t)g_base;
    if (ra == SLOTFN_COUNT1_RET) return pool_build(self, slot, i);
    if (ra == SLOTFN_COUNT2_RET && g_pool_slot == slot && g_npool >= 0) return (unsigned)g_npool;
  }
  if (i >= 0) {
    int n = rebuild(i);
    if (n) { g_stat[0]++; return (unsigned)n; }
    g_stat[3]++;
  }
  if (!slot_ok(slot) || !self) return 0;
  if (i < 0) {
    int p = pool_index(slot);
    if (p >= 0) return keep_build(self, slot, p);
  }
  unsigned n = *slot_count(self, slot);
  return n > slot_cap(slot) ? slot_cap(slot) : n;
}

__declspec(dllexport) unsigned get_hook(void* self, unsigned slot, unsigned idx)
{
  if (t_fd_slot == slot && t_nfd >= 0 && (uintptr_t)__builtin_return_address(0) - (uintptr_t)g_base == SLOTFN_GET_RET)
    return idx < (unsigned)t_nfd ? t_fd[idx] : 0xffffffffu;
  int i = mldef_call((uintptr_t)__builtin_return_address(0) - (uintptr_t)g_base, slot) ? -1 : cfg_index(slot);
  if (i >= 0 && is_pool(slot) && !owned(slot) && g_pool_slot == slot && g_npool >= 0 &&
      (uintptr_t)__builtin_return_address(0) - (uintptr_t)g_base == SLOTFN_GET_RET)
    return idx < (unsigned)g_npool ? g_pool[idx] : 0xffffffffu;
  if (i >= 0 && g_n[i] > 0) {
    if (idx >= (unsigned)g_n[i]) return 0xffffffffu;
    g_stat[1]++;
    return g_list[i][idx];
  }
  if (!slot_ok(slot) || !self) return 0xffffffffu;
  if (i < 0) {
    int p = pool_index(slot);
    if (p >= 0) {
      if (g_kn[p] < 0) keep_build(self, slot, p);
      return idx < (unsigned)g_kn[p] ? g_kp[p][idx] : 0xffffffffu;
    }
  }
  unsigned n = *slot_count(self, slot);
  if (idx >= n || idx >= slot_cap(slot)) return 0xffffffffu;
  return slot_list(self, slot)[idx];
}

#define RANKFIND_RVA 0x0de2310
static int replace(unsigned char* target, void* handler);
#define FANS_RVA     0x150e950
#define FTOTAL_RVA   0x1589e90
#define RANKPOS_RVA  0x0b8abd0
#define BLK_RANKING  lay_ranking()
#define BLK_FBASE    lay_fbase()
#define BLK_FANS     lay_fans()
#define RANK_COUNT   0x2ee0
#define MAX_FANS     16384

typedef struct { uint32_t tid; uint16_t share; uint8_t cls, fine; } fan_t;
#define FANS_FLOOR      1000
#define FANS_FLOOR_FINE 100
static fan_t    g_fans[MAX_FANS];
static int      g_nfans;
static unsigned char g_virt[8][16];
static volatile long g_virt_i;
static uint32_t g_fstat[2];
unsigned char* g_tramp_fans = 0;
unsigned char* g_tramp_ftotal = 0;
static uint32_t g_fstat2[2];
static int      g_nfine;
static uint32_t g_fin;
static uint32_t g_istat[3];
static int      g_ilog;
static const float CLASS_MULT[10] = { 1.0f, 1.25f, 1.5f, 2.0f, 3.0f, 4.5f, 6.0f, 7.5f, 10.0f, 40.0f };
static const uint32_t CLASS_RANK[10] = { 450, 370, 310, 250, 190, 130, 80, 45, 20, 5 };

static const fan_t* fan_of(uint32_t tid)
{
  int lo = 0, hi = g_nfans - 1;
  while (lo <= hi) {
    int m = (lo + hi) / 2;
    if (g_fans[m].tid == tid) return &g_fans[m];
    if (g_fans[m].tid < tid) lo = m + 1; else hi = m - 1;
  }
  return 0;
}

#define LIVE_TID   (1u << (32 - HANDLE_SHIFT))
#define LIVE_DIVS  2048
#define LIVE_HOLD  32
#define REG_COUNTW 0x308
#define REG_MAXH   ((REG_COUNTW - REG_CLUBS) / 4)
static const uint8_t LIVE_CEIL[7] = { 0, 9, 5, 3, 2, 1, 0 };
static uint16_t g_ldreg[LIVE_DIVS];
static uint8_t  g_ldtier[LIVE_DIVS];
static int      g_lndiv;
static uint16_t g_lhreg[LIVE_HOLD];
static int      g_lnhold;
static uint8_t  g_lref[LIVE_TID];
static uint8_t  g_ltier[LIVE_TID];
static uint16_t g_ldv[LIVE_TID];
static uint8_t  g_lhold[LIVE_TID];
static uint8_t  g_dlo[LIVE_DIVS], g_dhi[LIVE_DIVS];
static int      g_lready, g_lnref, g_lfound;
static uint32_t g_lday = 0xffffffffu, g_lfp;
static volatile long g_lbusy;
static uint64_t g_lfans_tick;
static uint32_t g_lstat[6];
static unsigned char* g_ltest_blk;
static reg_fn   g_ltest_reg;
static unsigned char* ml_block(void);

__declspec(dllexport) int fl26_clubs_classe_regra(int base, int ref, int tier, int lo, int hi, int holder)
{
  int c = base;
  if (ref > 0 && tier > 0 && ref != tier) {
    int cap = LIVE_CEIL[tier > 6 ? 6 : tier];
    if (hi > cap) cap = hi;
    c = base + (ref - tier);
    if (c < lo) c = lo;
    if (c > cap) c = cap;
    if (tier < ref && c < base) c = base;
    if (tier > ref && c > base) c = base;
  }
  if (holder) c++;
  return c < 0 ? 0 : c > 9 ? 9 : c;
}

static unsigned char* live_blk(void) { return g_ltest_blk ? g_ltest_blk : ml_block(); }
static void* live_reg(unsigned char* blk, unsigned id)
{
  void* r = g_ltest_reg ? g_ltest_reg(blk, id) : ((reg_fn)(uintptr_t)(g_base + REG_RVA))(blk, id);
  return r && *(uint16_t*)r == id ? r : 0;
}
static int reg_handles(unsigned char* blk, unsigned id, const uint32_t** out)
{
  unsigned char* r = (unsigned char*)live_reg(blk, id);
  if (!r) return 0;
  unsigned n = (*(uint32_t*)(r + REG_COUNTW) >> 16) & 0x7f;
  if (!n || n > REG_MAXH) n = REG_MAXH;
  const uint32_t* h = (const uint32_t*)(r + REG_CLUBS);
  unsigned k = 0;
  while (k < n && h[k] && h[k] != 0xffffffffu) k++;
  *out = h;
  return (int)k;
}
static uint32_t live_fp(unsigned char* blk)
{
  uint32_t f = 2166136261u;
  for (int k = 0; k < g_lndiv + g_lnhold; k++) {
    const uint32_t* h; int n = reg_handles(blk, k < g_lndiv ? g_ldreg[k] : g_lhreg[k - g_lndiv], &h);
    f = (f ^ (uint32_t)n) * 16777619u;
    for (int j = 0; j < n; j++) f = (f ^ h[j]) * 16777619u;
  }
  return f;
}

static int base_of(const uint8_t* nat, uint32_t t)
{
  if (nat[t] != 0xff) return nat[t];
  const fan_t* f = g_nfans ? fan_of(t) : 0;
  return f ? f->cls : -1;
}
static void live_recompute(unsigned char* blk)
{
  static uint8_t nat[LIVE_TID], T[LIVE_TID], H[LIVE_TID];
  static uint16_t DV[LIVE_TID];
  LARGE_INTEGER a, b, fq; QueryPerformanceCounter(&a);
  memset(nat, 0xff, sizeof nat); memset(T, 0, sizeof T); memset(DV, 0, sizeof DV); memset(H, 0, sizeof H);
  unsigned char* table = blk + BLK_RANKING;
  uint32_t n = *(uint32_t*)(table + RANK_COUNT);
  for (uint32_t i = 0; i < n && i < 750; i++) {
    uint32_t t = *(uint32_t*)(table + 16 * i) >> HANDLE_SHIFT;
    if (t < LIVE_TID) nat[t] = table[16 * i + 0x0e] > 9 ? 9 : table[16 * i + 0x0e];
  }
  int found = 0, movers = 0, holders = 0;
  for (int k = 0; k < g_lndiv; k++) {
    const uint32_t* h; int c = reg_handles(blk, g_ldreg[k], &h);
    for (int j = 0; j < c; j++) {
      uint32_t t = h[j] >> HANDLE_SHIFT;
      if (t >= LIVE_TID) continue;
      if (!T[t]) found++;
      if (!T[t] || g_ldtier[k] < T[t]) { T[t] = g_ldtier[k]; DV[t] = (uint16_t)(k + 1); }
    }
  }
  if (g_lfound && found * 2 < g_lfound) { g_lstat[5]++; return; }
  for (int k = 0; k < g_lnhold; k++) {
    const uint32_t* h; int c = reg_handles(blk, g_lhreg[k], &h);
    for (int j = 0; j < c; j++) { uint32_t t = h[j] >> HANDLE_SHIFT; if (t < LIVE_TID && !H[t]) { H[t] = 1; holders++; } }
  }

  static uint8_t lo[LIVE_DIVS], hi[LIVE_DIVS];
  memset(lo, 0, sizeof lo); memset(hi, 0, sizeof hi);
  static uint8_t seen[LIVE_DIVS]; memset(seen, 0, sizeof seen);
  for (uint32_t t = 1; t < LIVE_TID; t++) {
    if (!DV[t]) continue;
    if (g_lref[t] && g_lref[t] != T[t]) { movers++; continue; }
    int b = base_of(nat, t), d = DV[t] - 1;
    if (b < 0) continue;
    if (!seen[d] || b < lo[d]) lo[d] = (uint8_t)b;
    if (!seen[d] || b > hi[d]) hi[d] = (uint8_t)b;
    seen[d] = 1;
  }
  memcpy(g_ltier, T, sizeof T); memcpy(g_ldv, DV, sizeof DV); memcpy(g_lhold, H, sizeof H);
  memcpy(g_dlo, lo, sizeof lo); memcpy(g_dhi, hi, sizeof hi);
  g_lfound = found; g_lready = 1;
  QueryPerformanceCounter(&b); QueryPerformanceFrequency(&fq);
  g_lstat[1]++; g_lstat[2] = (uint32_t)((b.QuadPart - a.QuadPart) * 1000000 / fq.QuadPart);
  g_lstat[3] = (uint32_t)movers; g_lstat[4] = (uint32_t)holders;
  logf("fl26clubs: live class -- %d club(s) in %d division(s), %d up or down from where they started, "
       "%d title holder(s); %u us", found, g_lndiv, movers, holders, g_lstat[2]);
}

static void live_tick(const unsigned char* table, int force)
{
  if (!g_lndiv || !g_lnref) return;
  unsigned char* blk = live_blk();
  if (!blk || (table && table != blk + BLK_RANKING)) return;
  uint32_t day = *(uint16_t*)(blk + lay_today()) | (uint32_t)*(uint16_t*)(blk + lay_today() + 8) << 16;
  if (!force && day == g_lday && g_lready) return;
  if (InterlockedExchange(&g_lbusy, 1)) return;
  g_lday = day; g_lstat[0]++;
  uint32_t fp = live_fp(blk);
  if (fp != g_lfp || !g_lready) { g_lfp = fp; live_recompute(blk); }
  InterlockedExchange(&g_lbusy, 0);
}

static int live_cls(uint32_t t, int base)
{
  if (!g_lready || t >= LIVE_TID) return base;
  int d = g_ldv[t];
  return fl26_clubs_classe_regra(base, g_lref[t], g_ltier[t], d ? g_dlo[d - 1] : 0, d ? g_dhi[d - 1] : 0, g_lhold[t]);
}

__declspec(dllexport) int fl26_clubs_ftier(const uint32_t* rows, int n)
{
  memset(g_lref, 0, sizeof g_lref); g_lnref = 0;
  for (int k = 0; rows && k < n; k++)
    if (rows[2 * k] && rows[2 * k] < LIVE_TID && rows[2 * k + 1] >= 1 && rows[2 * k + 1] <= 9) {
      if (!g_lref[rows[2 * k]]) g_lnref++;
      g_lref[rows[2 * k]] = (uint8_t)rows[2 * k + 1];
    }
  g_lready = 0; g_lfound = 0;
  return g_lnref;
}

__declspec(dllexport) int fl26_clubs_divs(const uint32_t* rows, int n)
{
  g_lndiv = 0;
  for (int k = 0; rows && k < n && g_lndiv < LIVE_DIVS; k++)
    if (rows[2 * k] && rows[2 * k] <= 0xffff && rows[2 * k + 1] >= 1 && rows[2 * k + 1] <= 9) {
      g_ldreg[g_lndiv] = (uint16_t)rows[2 * k]; g_ldtier[g_lndiv] = (uint8_t)rows[2 * k + 1]; g_lndiv++;
    }
  g_lready = 0; g_lfound = 0;
  return g_lndiv;
}
__declspec(dllexport) int fl26_clubs_holders(const uint32_t* regs, int n)
{
  g_lnhold = 0;
  for (int k = 0; regs && k < n && g_lnhold < LIVE_HOLD; k++)
    if (regs[k] && regs[k] <= 0xffff) g_lhreg[g_lnhold++] = (uint16_t)regs[k];
  g_lready = 0;
  return g_lnhold;
}

__declspec(dllexport) void fl26_clubs_viva_stats(uint32_t* out6) { for (int i = 0; i < 6; i++) out6[i] = g_lstat[i]; }

__declspec(dllexport) void fl26_clubs_teste_viva(unsigned char* blk, reg_fn reg)
{
  g_ltest_blk = blk; g_ltest_reg = reg; g_lready = 0; g_lday = 0xffffffffu; g_lfound = 0;
  memset(g_lstat, 0, sizeof g_lstat);
}

__declspec(dllexport) void* rank_find_hook(unsigned char* table, const uint32_t* key)
{
  uint32_t n = *(uint32_t*)(table + RANK_COUNT), h = *key;
  live_tick(table, 0);
  for (uint32_t i = 0; i < n; i++)
    if (*(uint32_t*)(table + 16 * i) == h) {
      unsigned char* e = table + 16 * i;
      int c = g_lready ? live_cls(h >> HANDLE_SHIFT, e[0x0e] > 9 ? 9 : e[0x0e]) : e[0x0e];
      if (c == e[0x0e]) return e;
      unsigned char* v = g_virt[(unsigned long)InterlockedIncrement(&g_virt_i) & 7];
      memcpy(v, e, 16);
      v[0x0e] = (unsigned char)c;
      return v;
    }
  const fan_t* f = g_nfans ? fan_of(h >> HANDLE_SHIFT) : 0;
  if (!f) return table;
  unsigned char* e = g_virt[(unsigned long)InterlockedIncrement(&g_virt_i) & 7];
  int c = live_cls(h >> HANDLE_SHIFT, f->cls);
  memset(e, 0, 16);
  *(uint32_t*)e = h;
  *(uint32_t*)(e + 4) = CLASS_RANK[c];
  e[0x0e] = (unsigned char)c;
  g_fstat[0]++;
  return e;
}

__declspec(dllexport) int fl26_clubs_classe(uint32_t handle, int32_t* out6)
{
  unsigned char* blk = live_blk();
  if (!blk) return -1;
  unsigned char* table = blk + BLK_RANKING;
  live_tick(table, 0);
  uint32_t n = *(uint32_t*)(table + RANK_COUNT), t = handle >> HANDLE_SHIFT;
  int base = -1, src = 0;
  for (uint32_t i = 0; i < n && i < 750; i++)
    if (*(uint32_t*)(table + 16 * i) == handle) { base = table[16 * i + 0x0e] > 9 ? 9 : table[16 * i + 0x0e]; src = 1; break; }
  if (base < 0) { const fan_t* f = g_nfans ? fan_of(t) : 0; if (f) { base = f->cls; src = 2; } }
  if (base < 0) return -1;
  int c = live_cls(t, base);
  if (out6) {
    out6[0] = base; out6[1] = c; out6[2] = t < LIVE_TID ? g_lref[t] : 0; out6[3] = t < LIVE_TID ? g_ltier[t] : 0;
    out6[4] = t < LIVE_TID ? g_lhold[t] : 0; out6[5] = src;
  }
  return c;
}

__declspec(dllexport) int fans_post(uint32_t h, int base)
{
  const fan_t* f = g_nfans ? fan_of(h >> HANDLE_SHIFT) : 0;
  if (!f || f->share >= 10000 || base <= 0) return base;
  int v = (int)((int64_t)base * f->share / 10000), lo = f->fine ? FANS_FLOOR_FINE : FANS_FLOOR;
  g_fstat[1]++;
  return v < lo ? lo : v;
}

__declspec(dllexport) int rank_pos_hook(unsigned char* table, const uint32_t* key)
{
  uint32_t n = *(uint32_t*)(table + RANK_COUNT), h = *key;
  live_tick(table, 0);
  for (uint32_t i = 0; i < n; i++)
    if (*(uint32_t*)(table + 16 * i) == h) return *(int*)(table + 16 * i + 4);
  const fan_t* f = g_nfans ? fan_of(h >> HANDLE_SHIFT) : 0;
  if (!f) return -1;
  g_fstat2[0]++;
  return (int)CLASS_RANK[live_cls(h >> HANDLE_SHIFT, f->cls)];
}

__declspec(dllexport) void fans_total_post(uint32_t h, unsigned char* blk)
{
  const fan_t* f = g_nfans ? fan_of(h >> HANDLE_SHIFT) : 0;
  if (!f || f->share >= 10000 || !blk) return;
  uint32_t key = h;
  unsigned char* e = (unsigned char*)rank_find_hook(blk + BLK_RANKING, &key);
  unsigned cls = e[0x0e] > 9 ? 9 : e[0x0e];
  int fb = *(int*)(blk + BLK_FBASE), v = *(int*)(blk + BLK_FANS);
  float x = (float)fb * CLASS_MULT[cls];
  int base = (int)(x < 0 ? x - 0.5f : x + 0.5f);
  int star = v - base;
  if (star <= 0) return;
  int64_t cut = (int64_t)star * f->share / 10000, room = (int64_t)base * f->share / 10000;
  if (cut > room) cut = room;
  *(int*)(blk + BLK_FANS) = base + (int)cut;
  g_fstat2[1]++;
}

static unsigned char* ml_block(void)
{
  unsigned char* owner = *(unsigned char**)(uintptr_t)(g_base + OWNER_RVA);
  return owner ? *(unsigned char**)(owner + 0x48) : 0;
}

__declspec(dllexport) void fans_total_after(uint32_t h) { fans_total_post(h, ml_block()); }

__attribute__((naked)) void ftotal_handler(void)
{
  __asm__ volatile(
    "push %rbx\n"
    "sub  $0x20, %rsp\n"
    "mov  %ecx, %ebx\n"
    "call *g_tramp_ftotal(%rip)\n"
    "mov  %ebx, %ecx\n"
    "call fans_total_after\n"
    "add  $0x20, %rsp\n"
    "pop  %rbx\n"
    "ret\n");
}

__declspec(dllexport) void fans_pre(void)
{
  uint64_t now = GetTickCount64();
  if (now - g_lfans_tick > 500) live_tick(0, 1);
  g_lfans_tick = now;
}

__attribute__((naked)) void fans_handler(void)
{
  __asm__ volatile(
    "push %rbx\n"
    "sub  $0x20, %rsp\n"
    "mov  %ecx, %ebx\n"
    "call fans_pre\n"
    "mov  %ebx, %ecx\n"
    "call *g_tramp_fans(%rip)\n"
    "mov  %ebx, %ecx\n"
    "mov  %eax, %edx\n"
    "call fans_post\n"
    "add  $0x20, %rsp\n"
    "pop  %rbx\n"
    "ret\n");
}

static const unsigned char SIG_RANKFIND[14] = {@ARRAY_2373040_14@};

static const unsigned char SIG_FANS[14] = {@ARRAY_6124529_14@};

static const unsigned char SIG_FTOTAL[15] = {@ARRAY_6372374_15@};
static const unsigned char SIG_RANKPOS[14] = {@ARRAY_2474608_14@};

static int cmp_fan(const void* a, const void* b)
{
  uint32_t x = ((const fan_t*)a)->tid, y = ((const fan_t*)b)->tid;
  return x < y ? -1 : x > y;
}

__declspec(dllexport) int fl26_clubs_fans(const uint32_t* rows, int n)
{
  g_nfans = 0;
  for (int k = 0; rows && k < n && g_nfans < MAX_FANS; k++) {
    uint32_t cls = (rows[2 * k + 1] >> 8) & 0xff, pct = rows[2 * k + 1] & 0xff;
    if (!rows[2 * k] || cls > 9 || !pct) continue;
    g_fans[g_nfans].tid = rows[2 * k]; g_fans[g_nfans].cls = (uint8_t)cls;
    g_fans[g_nfans].share = (uint16_t)((pct > 100 ? 100 : pct) * 100); g_fans[g_nfans].fine = 0;
    g_nfans++;
  }
  qsort(g_fans, g_nfans, sizeof g_fans[0], cmp_fan);
  g_nfine = 0;
  return g_nfans;
}

__declspec(dllexport) int fl26_clubs_fans2(const uint32_t* rows, int n)
{
  g_nfine = 0;
  for (int k = 0; rows && k < n; k++) {
    fan_t* f = (fan_t*)fan_of(rows[2 * k]);
    uint32_t sh = rows[2 * k + 1];
    if (!f || !sh || sh > 10000) continue;
    f->share = (uint16_t)sh; f->fine = 1;
    g_nfine++;
  }
  return g_nfine;
}

#define TV_RVA          0x1567ca0
#define SPONSOR_RVA     0x1567d00
#define SPONSOR_PRE_RVA 0x1568770
#define FIN_WAGES       0x14
static const unsigned char SIG_TV[9]       = {@ARRAY_9341153_9@};
static const unsigned char SIG_SPONSOR[10] = {@ARRAY_15332469_10@};
typedef int   (*fbase_fn)(uint32_t);
typedef void* (*spre_fn)(uint32_t, uint32_t, void*);
static unsigned char* ml_block(void);

static int tv_plain(unsigned char* blk, uint32_t h)
{
  uint32_t key = h;
  int rank = rank_pos_hook(blk + BLK_RANKING, &key);
  int v = (int)(23000000u / (uint32_t)(rank + 10)) - 40000;
  return v <= 0 ? 1000 : v;
}

static int sponsor_plain(unsigned char* blk, uint32_t h, int pre)
{
  if (pre) ((spre_fn)(uintptr_t)(g_base + SPONSOR_PRE_RVA))(h, 0, 0);
  int base = ((fbase_fn)(uintptr_t)(g_base + FANS_RVA))(h);
  uint32_t key = h;
  unsigned char* e = (unsigned char*)rank_find_hook(blk + BLK_RANKING, &key);
  uint32_t rank = *(uint32_t*)(e + 4);
  if (rank > 400) rank = 400;
  if (base < 150000) base = 150000;
  int v = base * 25 - (int)rank * 670 - 3451330;
  return v <= 0 ? 1000 : v;
}

__declspec(dllexport) int fl26_clubs_pay(int mine, int other, int wages, uint32_t share)
{
  int64_t orig = (int64_t)mine + other, need = (int64_t)wages * 112 / 100;
  if (wages <= 0 || mine <= 0 || other < 0 || share >= 10000 || orig <= need) return mine;
  int v = (int)((int64_t)mine * (need + (orig - need) * share / 10000) / orig);
  return v < 1 ? 1 : v;
}

static int income_scaled(unsigned char* blk, uint32_t h, int mine, int other, const char* what)
{
  const fan_t* f = g_nfans ? fan_of(h >> HANDLE_SHIFT) : 0;
  if (!f || !f->fine || f->share >= 10000 || !g_fin) return mine;
  int64_t orig = (int64_t)mine + other;
  int wages = *(int*)(blk + g_fin + FIN_WAGES), v = fl26_clubs_pay(mine, other, wages, f->share);
  g_istat[wages <= 0 ? 2 : v == mine ? 1 : 0]++;
  if (g_ilog < 12 && wages > 0) {
    g_ilog++;
    logf("fl26clubs: season income of club %u, %s: %d -> %d (with the other payment %d, salary budget %d, "
         "share %u of 10000)", h >> HANDLE_SHIFT, what, mine, v, (int)orig, wages, f->share);
  }
  return v;
}

#define INIT_RVA    0x15698f0
#define FIN_TV      0x2c
#define FIN_SPONSOR 0x30
#define FIN_MARK    0x7ffffffe

static const unsigned char SIG_INIT[16] = {@ARRAY_3930768_16@};
unsigned char* g_tramp_init = 0;
static int g_was_tv, g_was_sp;

__declspec(dllexport) void init_before(const uint32_t* ph)
{
  unsigned char* blk = ml_block();
  (void)ph;
  if (!blk || !g_fin) return;
  int* m = (int*)(blk + g_fin);
  g_was_tv = m[FIN_TV / 4]; g_was_sp = m[FIN_SPONSOR / 4];
  m[FIN_TV / 4] = FIN_MARK; m[FIN_SPONSOR / 4] = FIN_MARK;
}

__declspec(dllexport) void init_after(const uint32_t* ph)
{
  unsigned char* blk = ml_block();
  if (!blk || !g_fin) return;
  int* m = (int*)(blk + g_fin);
  int tv = m[FIN_TV / 4], sp = m[FIN_SPONSOR / 4];
  if (tv == FIN_MARK || sp == FIN_MARK) {
    if (tv == FIN_MARK) m[FIN_TV / 4] = g_was_tv;
    if (sp == FIN_MARK) m[FIN_SPONSOR / 4] = g_was_sp;
    return;
  }
  uint32_t h = ph ? *ph : 0;
  const fan_t* f = g_nfans ? fan_of(h >> HANDLE_SHIFT) : 0;
  if (!f || !f->fine || f->share >= 10000) return;
  int wages = m[FIN_WAGES / 4];
  int tv2 = tv, sp2 = sp;
  if (wages <= 0 || tv <= 0 || sp <= 0) g_istat[2]++;
  else {
    tv2 = fl26_clubs_pay(tv, sp, wages, f->share); sp2 = fl26_clubs_pay(sp, tv, wages, f->share);
    m[FIN_TV / 4] = tv2; m[FIN_SPONSOR / 4] = sp2;
    g_istat[tv2 == tv && sp2 == sp ? 1 : 0]++;
  }
  logf("fl26clubs: a career's first income of club %u: broadcasting %d -> %d, sponsors %d -> %d "
       "(salary budget %d, share %u of 10000)", h >> HANDLE_SHIFT, tv, tv2, sp, sp2, wages, f->share);
}

__attribute__((naked)) void init_handler(void)
{
  __asm__ volatile(
    "push %rbx\n"
    "sub  $0x20, %rsp\n"
    "mov  %rcx, %rbx\n"
    "mov  %rdx, 0x38(%rsp)\n"
    "call init_before\n"
    "mov  %rbx, %rcx\n"
    "mov  0x38(%rsp), %rdx\n"
    "call *g_tramp_init(%rip)\n"
    "mov  %rbx, %rcx\n"
    "call init_after\n"
    "add  $0x20, %rsp\n"
    "pop  %rbx\n"
    "ret\n");
}

__declspec(dllexport) int tv_hook(uint32_t h)
{
  unsigned char* blk = ml_block();
  if (!blk) return 1000;
  int tv = tv_plain(blk, h);
  const fan_t* f = g_nfans ? fan_of(h >> HANDLE_SHIFT) : 0;
  if (!f || !f->fine) return tv;
  return income_scaled(blk, h, tv, sponsor_plain(blk, h, 0), "broadcasting");
}

__declspec(dllexport) int sponsor_hook(uint32_t h)
{
  unsigned char* blk = ml_block();
  if (!blk) return 1000;
  int sp = sponsor_plain(blk, h, 1);
  const fan_t* f = g_nfans ? fan_of(h >> HANDLE_SHIFT) : 0;
  if (!f || !f->fine) return sp;
  return income_scaled(blk, h, sp, tv_plain(blk, h), "sponsors");
}

__declspec(dllexport) void fl26_clubs_income_stats(uint32_t* out3)
{
  out3[0] = g_istat[0]; out3[1] = g_istat[1]; out3[2] = g_istat[2];
}

static int rel_to(const unsigned char* at, uint32_t rva)
{
  return at[0] == 0xe8 && (uintptr_t)(at + 5 + *(const int32_t*)(at + 1)) == (uintptr_t)(g_base + rva);
}

static unsigned char* tramp(unsigned char* fn, int n);

static int install_income(uint64_t exe_base)
{
  unsigned char* in = (unsigned char*)(uintptr_t)(exe_base + INIT_RVA);
  unsigned char* tv = (unsigned char*)(uintptr_t)(exe_base + TV_RVA);
  unsigned char* sp = (unsigned char*)(uintptr_t)(exe_base + SPONSOR_RVA);
  if (memcmp(tv, SIG_TV, 9) || memcmp(sp, SIG_SPONSOR, 10)) return 1;
  if (tv[0x11] != 0x48 || tv[0x12] != 0x8d || tv[0x13] != 0x81) return 1;
  if (memcmp(in, SIG_INIT, 16)) return 1;
  if (!rel_to(tv + 0x2e, RANKPOS_RVA) || !rel_to(sp + 0x32, SPONSOR_PRE_RVA) || !rel_to(sp + 0x3b, FANS_RVA)
      || !rel_to(sp + 0x4e, RANKFIND_RVA)) return 1;
  uint32_t fin = *(uint32_t*)(tv + 0x14);
  if (!(g_tramp_init = tramp(in, 16))) return 2;
  if (replace(tv, (void*)tv_hook) || replace(sp, (void*)sponsor_hook)) return 2;
  g_fin = fin;
  if (replace(in, (void*)init_handler)) return 2;
  return 0;
}

static unsigned char* tramp(unsigned char* fn, int n)
{
  unsigned char* t = (unsigned char*)VirtualAlloc(0, 0x40, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!t) return 0;
  memcpy(t, fn, n);
  t[n] = 0xFF; t[n + 1] = 0x25; *(uint32_t*)(t + n + 2) = 0; *(uint64_t*)(t + n + 6) = (uint64_t)(uintptr_t)(fn + n);
  FlushInstructionCache(GetCurrentProcess(), t, 0x40);
  return t;
}

static int install_fans(uint64_t exe_base)
{
  unsigned char* rf = (unsigned char*)(uintptr_t)(exe_base + RANKFIND_RVA);
  unsigned char* fb = (unsigned char*)(uintptr_t)(exe_base + FANS_RVA);
  unsigned char* ft = (unsigned char*)(uintptr_t)(exe_base + FTOTAL_RVA);
  unsigned char* rp = (unsigned char*)(uintptr_t)(exe_base + RANKPOS_RVA);
  if (memcmp(rf, SIG_RANKFIND, 14)) return 1;
  if (memcmp(fb, SIG_FANS, 14) || memcmp(ft, SIG_FTOTAL, 15)) return 2;
  if (memcmp(rp, SIG_RANKPOS, 14)) return 4;
  if (!(g_tramp_fans = tramp(fb, 14)) || !(g_tramp_ftotal = tramp(ft, 15))) return 3;
  if (replace(rf, (void*)rank_find_hook)) return 3;
  if (replace(rp, (void*)rank_pos_hook)) return 3;
  if (replace(fb, (void*)fans_handler)) return 3;
  if (replace(ft, (void*)ftotal_handler)) return 3;
  return 0;
}

__declspec(dllexport) void fl26_clubs_fan_stats(uint32_t* out2)
{
  out2[0] = g_fstat[0]; out2[1] = g_fstat[1];
}

__declspec(dllexport) void fl26_clubs_fan_stats2(uint32_t* out2)
{
  out2[0] = g_fstat2[0]; out2[1] = g_fstat2[1];
}

static const unsigned char SIG_COUNT[14] = {@ARRAY_21846208_14@};
static const unsigned char SIG_GET[14] = {@ARRAY_21846160_14@};

static const unsigned char SIG_SET[14] = {@ARRAY_21846320_14@};

static int replace(unsigned char* target, void* handler)
{
  DWORD old;
  if (!VirtualProtect(target, 14, PAGE_EXECUTE_READWRITE, &old)) return 1;
  target[0] = 0xFF; target[1] = 0x25; *(uint32_t*)(target + 2) = 0;
  *(uint64_t*)(target + 6) = (uint64_t)(uintptr_t)handler;
  VirtualProtect(target, 14, old, &old);
  FlushInstructionCache(GetCurrentProcess(), target, 14);
  return 0;
}

__declspec(dllexport) int fl26_clubs_keep_out(const uint32_t* tids, int n)
{
  g_nkeep = 0;
  for (int k = 0; tids && k < n && g_nkeep < MAX_KEEP; k++)
    if (tids[k] && !kept_out(tids[k])) g_keep[g_nkeep++] = tids[k];
  for (int p = 0; p < 4; p++) g_kn[p] = -1;
  logf("fl26clubs: %d club(s) of the game play in our leagues -- left out of the other-clubs pools", g_nkeep);
  return g_nkeep;
}

__declspec(dllexport) int fl26_clubs_own_pools(const uint16_t* slots, int n)
{
  g_nown = 0;
  for (int k = 0; slots && k < n && g_nown < 4; k++)
    if (is_pool(slots[k]) && slots[k] != 70 && !owned(slots[k])) g_own[g_nown++] = slots[k];
  if (g_nown)
    logf("fl26clubs: %d pool slot(s) taken by choice -- their league's clubs get the slot in the Master League",
         g_nown);
  return g_nown;
}

static uint64_t jmp_target(uint64_t at)
{
  const unsigned char* b = (const unsigned char*)(uintptr_t)at;
  return b[0] == 0xE9 ? at + 5 + (int64_t)*(const int32_t*)(b + 1) : 0;
}
static uint64_t nth_lea_rdx(uint64_t body, int nth)
{
  const unsigned char* b = (const unsigned char*)(uintptr_t)body;
  for (int k = 0; k < 0x40; k++)
    if (b[k] == 0x48 && b[k + 1] == 0x8d && b[k + 2] == 0x15 && --nth == 0)
      return body + k + 7 + (int64_t)*(const int32_t*)(b + k + 3);
  return 0;
}
static int slots_layout(uint64_t exe_base)
{
  uint64_t c = jmp_target(exe_base + COUNT_RVA), g = jmp_target(exe_base + GET_RVA),
           t = jmp_target(exe_base + SET_RVA);
  if (!c && !g && !t) return 0;
  if (!c || !g || !t) return -1;
  const unsigned char* b = (const unsigned char*)(uintptr_t)c;
  if (b[0] != 0x31 || b[1] != 0xc0 || b[2] != 0x81 || b[3] != 0xfa) return -1;
  unsigned n = *(const uint32_t*)(b + 4), d = 0;
  for (int k = 0; k < 0x40 && !d; k++)
    if (b[k] == 0x0f && b[k + 1] == 0xb7 && b[k + 2] == 0x84 && b[k + 3] == 0x41) d = *(const uint32_t*)(b + k + 4);
  uint64_t cap = nth_lea_rdx(c, 1), off = nth_lea_rdx(g, 2);
  if (n <= SLOTS || n > 1024 || !d || !cap || !off) return -1;
  g_slots = n; g_cntoff = d;
  g_cap = (const uint32_t*)(uintptr_t)cap; g_off = (const uint32_t*)(uintptr_t)off;
  logf("fl26clubs: fl26slots is loaded -- %u slots, counts at +0x%x, capacities at %llx, lists from %llx",
       n, d, (unsigned long long)cap, (unsigned long long)off);
  return 1;
}

__declspec(dllexport) int fl26_clubs_install(uint64_t exe_base, const fl26_clubs_cfg_t* cfg, int ncfg)
{
  if (ncfg < 0 || ncfg > MAX_CFG || (ncfg && !cfg)) return 9;
  g_base = exe_base;
  g_ncfg = ncfg;
  g_grouped_slot = -1;
  g_group_count = 0;
  int widened = slots_layout(exe_base);
  if (widened < 0) return 10;
  for (int i = 0; i < ncfg; i++) {
    if (!slot_ok(cfg[i].slot)) return 9;
    g_cfg[i] = cfg[i];
    g_n[i] = -1;
  }

  if (!widened) {
    if (memcmp((void*)(uintptr_t)(exe_base + COUNT_RVA), SIG_COUNT, 14)) return 2;
    if (memcmp((void*)(uintptr_t)(exe_base + GET_RVA),   SIG_GET,   14)) return 3;
    if (memcmp((void*)(uintptr_t)(exe_base + SET_RVA),   SIG_SET,   14)) return 6;
  }

  {
    static const struct { uint32_t ret, target; } MLDEF[6] = {
      { MLDEF_COUNT1_RET, COUNT_RVA }, { MLDEF_GET_RET, GET_RVA }, { MLDEF_COUNT2_RET, COUNT_RVA },
      { RSSEL_COUNT1_RET, COUNT_RVA }, { RSSEL_GET_RET, GET_RVA }, { RSSEL_COUNT2_RET, COUNT_RVA } };
    int good[2] = { 1, 1 };
    for (int k = 0; k < 6; k++) {
      const unsigned char* c = (const unsigned char*)(uintptr_t)(exe_base + MLDEF[k].ret - 5);
      if (c[0] != 0xe8 || MLDEF[k].ret + *(const int32_t*)(c + 1) != MLDEF[k].target) good[k / 3] = 0;
    }
    g_mldef = good[0]; g_rssel = good[1];
    logf("fl26clubs: ML default clubs (slot %d) %s", MLDEF_SLOT,
         g_mldef ? "read from the game's own list for the Master League's default players"
                 : "calls not found in this exe -- left as before");
    logf("fl26clubs: Random Selection pool (slot %d) %s", RSSEL_SLOT,
         g_rssel ? "leaves out the game's own list (the classic teams)"
                 : "calls not found in this exe -- left as before");
  }
  if (replace((unsigned char*)(uintptr_t)(exe_base + COUNT_RVA), (void*)count_hook)) return 4;
  if (replace((unsigned char*)(uintptr_t)(exe_base + GET_RVA),   (void*)get_hook))   return 5;
  if (replace((unsigned char*)(uintptr_t)(exe_base + SET_RVA),   (void*)set_hook))   return 7;
  s73_install(exe_base);
  lname_install(exe_base);
  lslot_install(exe_base);
  if (g_nfans) {

    int r = install_fans(exe_base);
    if (r) logf("fl26clubs: followers NOT fixed (%s) -- %d club(s) keep the game's ranking fallback",
                r == 1 ? "ranking lookup signature differs" : r == 2 ? "followers function signature differs"
                : r == 4 ? "rank lookup signature differs"
                : "alloc/protect failed", g_nfans);
    else logf("fl26clubs: club ranking lookups replaced, followers wrapped -- %d club(s) with a class, a rank "
              "and a followers share of their own", g_nfans);
    if (!r && g_nfine) {
      int q = install_income(exe_base);
      if (q) logf("fl26clubs: season income NOT scaled (%s) -- %d club(s) keep the game's broadcasting fee and sponsors",
                  q == 1 ? "the income functions differ in this game" : "protect failed", g_nfine);
      else logf("fl26clubs: a finer followers share for %d club(s), their broadcasting fee and sponsors by it "
                "(money at block+0x%x)", g_nfine, g_fin);
    }
  }
  logf("fl26clubs: readers and the setter replaced (count@%llx get@%llx), %d slot(s) served from our regulations, "
       "%d club(s) kept out of the pools",
       (unsigned long long)(exe_base + COUNT_RVA), (unsigned long long)(exe_base + GET_RVA), ncfg, g_nkeep);
  return 0;
}

__declspec(dllexport) int fl26_clubs_log(char* out, int cap)
{
  int n = (int)g_log_len; if (n > cap - 1) n = cap - 1; if (n < 0) n = 0;
  memcpy(out, g_log, n); out[n] = 0;
  if (n < g_log_len) { memmove(g_log, g_log + n, g_log_len - n); g_log_len -= n; } else g_log_len = 0;
  return n;
}

__declspec(dllexport) void fl26_clubs_stats(uint32_t* out4)
{
  for (int i = 0; i < 4; i++) out4[i] = g_stat[i];
}

__declspec(dllexport) uint32_t fl26_clubs_pool_calls(void) { return g_pool_calls; }

BOOL WINAPI DllMain(HINSTANCE h, DWORD reason, LPVOID r) { (void)h;(void)reason;(void)r; return TRUE; }
