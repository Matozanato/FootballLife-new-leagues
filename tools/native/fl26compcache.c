/* fl26compcache.dll -- the per-player competition scan without asking the same question
 * sixty thousand times.
 *
 * Speed fix, not a capacity patch.  Found 13.10.2026: a 0.2.2 career (test world, 2400 clubs,
 * 600 regulations, 61905 players) sat 20-30 minutes on the loading screen on day 30 (the end of
 * January, the winter transfer deadline), every core busy.  Thread samples all ended in one loop:
 *
 *     0x140f68760 (a day event of the dispatcher 0x1413007d0)
 *       call 0x140f59360    for every player record (count at the edit block's count block,
 *                           stride 0x17c, up to 61905 with the players cap):
 *         0x141569090 -> 0x141567300 -> 0x141568d00   a score for the player's club
 *             for every regulation (up to 600): a league (kind 1, no parent) or kind 5 ->
 *               call 0x14157c6a0(reg)    -> 0x14158e000: 0x1415451a0 walks the regulation
 *                                           array for the id, 0x14159ecd0 / 0x14158df30 walk
 *                                           the season header's phase tables
 *               call 0x140fc1340         the competition's club list, searched for the club
 *
 * The lookup at 0x14157c6a0 depends on the regulation id alone and was about four fifths of the
 * busy thread.  The game asks it again for every player: 61905 x the leagues of 600 regulations.
 *
 * What the DLL does.  The call at 0x140f687df (the event's call of the player loop) goes through
 * a wrapper: the thread takes the scope and the cache is emptied; afterwards the scope is dropped
 * and fl26compcache.log (beside the dll) gets the loop's time and the cache's hits.  The call at 0x141568f86 (the lookup)
 * goes through the cache: on the thread holding the scope, the first player computes the answer
 * per regulation as the game does and keeps it; every later player reuses it.  Any other thread,
 * or outside the loop: the original call, unchanged.  The loop only reads -- it fills a map of
 * scores and changes no competition, table or club -- so within one loop the answer cannot change.
 *
 * 16.11.2026: the loop has one more caller, 0x140eeacff, run while a career is created; there the
 * lookups were a fifth of the creating thread with a large world.  It goes through the same wrapper.
 *
 * Both sites are checked (a rel32 call to the expected function) before anything is written; one
 * mismatch and nothing is patched.  The two stubs are plain jumps to the C functions, in a page
 * within 2 GB of the exe.
 *
 * The league of a team (15.11.2026).  Sampled in a GigaPack career (about 1270 regulations): a
 * Forward Time > Next took 25-33 s against 9-16 s in a one-league world with the same modules,
 * and the busy thread's first address was 0x141543510, "which league does this team play in":
 *
 *     0x1414ccd10 makes a vector of the ids of the regulations of the kinds 0xf9c2, in the
 *                 order of the regulation array (count at base + COUNT, records of 0x314 bytes
 *                 at base + REGS; an index at or past CAP reads the blank record instead)
 *     for each id:  the first record of the array with that id (a search; fl26regfast.lua and
 *                   fl26swiss made it cheaper), its kind in 0x842, and one of its
 *                   (word +0x30a & 0x7f) teams, dwords at +0x170 (0x140a9d150), is the team:
 *                   the answer is the record's id; none, 0xffff
 *
 * so every question allocates and grows a vector, looks every league up again and reads its
 * teams one call each.  The function's entry now jumps to league_of.  While the ids of the array
 * rise strictly (each id once, so "the first record with that id" is the record itself) and the
 * count is within CAP, the answer is one pass over the array: kind in 0x842, team among its
 * teams.  Otherwise the walk is the game's own, step for step (its vector, the first record with
 * the id).  COUNT, REGS and CAP are read at each question from the instructions of 0x1414ccd10,
 * as fl26caps leaves them.  The entry's bytes and those three instructions are checked first;
 * anything else there and the function is left alone.  Nothing is kept between questions and
 * nothing is written, so two threads may ask at once.  fl26compcache.log gets the count and the
 * time of the questions.
 *
 * A regulation by its id, and its kind (16.11.2026).  With league_of in, every sample of the
 * busy threads was kept with its callers (fl26loaddiag_raw.bin): in a Next 28-45 % of the
 * worker thread was in 0x141543910, "the kind of regulation id" -- a walk of the regulation
 * array from 0 for the id, then 0x1414bb000 (id -> record), which in a career (base + MODE is
 * 2) walks the array again -- and 3-7 % in 0x1414bb000 itself, from its other callers.
 *   - 0x1414bb000's entry jumps to reg_of: the index of an id is kept (id -> index + 1, 64K
 *     words) and used only while that record still carries the id and lies inside the part of
 *     the array the game would search (CAP records in mode 2, COUNT otherwise); anything else,
 *     and the id 0xffff, goes to the game's own code (its first 6 bytes moved to a stub), whose
 *     answer is remembered when it is a record of the array.
 *   - 0x141543910's entry jumps to kind_of: the same index; a miss walks as the game does.
 *   - 0x1415451a0 (out, id) -> the dword at +0x80 of the id's regulation, the game's default
 *     when nobody has it: the same walk and the same lookup, 9 % of the thread that creates a
 *     career; its entry jumps to word80_of.
 * One id in two records would make "the first record with it" something an index cannot know,
 * and the game's binary search needs the ids in order, so whenever COUNT or the base changes the
 * array is read once: ids rising strictly -> the index is used (emptied first); otherwise both
 * answers are the game's own until the count changes again.
 * The same check and bytes-first rule: entries and the four instructions carrying MODE, REGS,
 * CAP and COUNT must be the ones expected, or the two functions are left alone.
 *
 * Forward Time, from the Real Master League team's measurements (24.11.2026, FL 2027 + Mod
 * Studio 0.4, 134,488 players, 5,225 teams; RML_PERFORMANCE_FINDINGS_FOR_MODSTUDIO.md):
 *   - 0x1414bb650 ResolveManagedTeamSlot, mode 1 (team spirit, about 89 times per AI line-up
 *     pick) walks all teams for a team of type 1, a national team (143 in every world): answered
 *     from the teams of type 1 alone (slot_of below); about half of every AI match.
 *   - 0x141508b40, the daily retirement-match check, looks up the team and calendar class of
 *     every player before testing the "will retire" flag: the flag is tested first (fw_install),
 *     about 9 s on a 20-day Forward Time.
 *   - their third, "fl26compcache.dll+0x1790 0.6 s per call", is loop_wrap above: the time is the
 *     game's own player loop inside it, and fl26compcache.log times every such loop.
 *
 * Loading speed-ups based on LoadingFix by BobZ96 (Megapack Brasil) (0.5.0, 30.11.2026): the
 * parts of his fl26perf.c that give the game's own answers, each re-checked against FL 2027 1.2
 * and taken with a stricter guard where his could answer differently (see each OPT_ below).
 * Every one is its own option: a line with its name (OPT_DB_NOSLEEP ...) in fl26compcache.off
 * beside the dll switches it off, and each checks its bytes first and says in the log what it did.
 * Taken: OPT_DB_NOSLEEP, OPT_TACTICS_BSEARCH, OPT_PLAYER_LOOP_PREINDEX, OPT_ML_CREATE_HASH,
 * OPT_ML_CREATE_DUP_HASH, OPT_REG_O1 (three of his walks, not his 27 other getters), OPT_OVR_CACHE.
 * Not taken: OPT_SEASON_HDR_INDEX (fl26caps, fl26hdr255 and fl26chain patch inside the functions
 * it replaces), the team-country cache, fl26caps.bin, the LiveCPK disk cache, his patches of other
 * modules and of sider.dll.
 */
#include <windows.h>
#include <stdint.h>
#include <string.h>
#include <stdio.h>
#include <stdarg.h>

static char g_log[8192];
static int g_log_len;

static void logf(const char* fmt, ...)
{
  char line[400];
  va_list ap; va_start(ap, fmt);
  int n = vsnprintf(line, sizeof line - 1, fmt, ap);
  va_end(ap);
  if (n < 0) return;
  if (n > (int)sizeof line - 2) n = (int)sizeof line - 2;
  line[n++] = '\n';
  if (g_log_len + n < (int)sizeof g_log) { memcpy(g_log + g_log_len, line, n); g_log_len += n; }
}

#define LOOP_SITE    0x0f687df          /* call 0x140f59360 -- the player loop */
#define LOOP_FN      0x0f59360
#define LOOP_SITE2   0x0eeacff          /* the loop's other call: while a career is created (16.11.2026) */
#define LOOKUP_SITE  0x1568f86          /* call 0x14157c6a0 -- competition id -> standings object */
#define LOOKUP_FN    0x157c6a0

typedef uint64_t (*fn1_t)(uint64_t);

static uint64_t g_base;
static char g_file[MAX_PATH];           /* fl26compcache.log beside the dll: the loop runs long after init */

static void filelog(const char* line)
{
  if (!g_file[0]) return;
  HANDLE h = CreateFileA(g_file, FILE_APPEND_DATA, FILE_SHARE_READ, 0, OPEN_ALWAYS, 0, 0);
  if (h == INVALID_HANDLE_VALUE) return;
  SYSTEMTIME st; GetLocalTime(&st);
  char b[512]; int n = snprintf(b, sizeof b, "%04d-%02d-%02d %02d:%02d:%02d %s\r\n",
                               st.wYear, st.wMonth, st.wDay, st.wHour, st.wMinute, st.wSecond, line);
  DWORD w; if (n > 0) WriteFile(h, b, (DWORD)n, &w, 0);
  CloseHandle(h);
}
static volatile DWORD g_scope;          /* thread id holding the loop, 0 none */
static uint64_t g_val[65536];
static uint8_t g_ok[65536];
static uint64_t g_calls, g_hits;
static int g_loops;
static volatile LONG g_plb_gen;         /* OPT_PLAYER_LOOP_PREINDEX: a new loop, a new index */
static uint64_t g_plb_q, g_plb_fast, g_plb_regs;

static uint64_t cached_lookup(uint64_t reg)
{
  fn1_t f = (fn1_t)(uintptr_t)(g_base + LOOKUP_FN);
  if (g_scope != GetCurrentThreadId()) return f(reg);
  uint16_t id = (uint16_t)reg;
  g_calls++;
  if (g_ok[id]) { g_hits++; return g_val[id]; }
  uint64_t v = f(reg);
  g_val[id] = v; g_ok[id] = 1;
  return v;
}

static uint64_t loop_wrap(uint64_t self)
{
  fn1_t f = (fn1_t)(uintptr_t)(g_base + LOOP_FN);
  DWORD me = GetCurrentThreadId();
  if (InterlockedCompareExchange((volatile LONG*)&g_scope, (LONG)me, 0) != 0) return f(self);
  memset(g_ok, 0, sizeof g_ok);
  g_calls = g_hits = 0;
  g_plb_q = g_plb_fast = g_plb_regs = 0;
  InterlockedIncrement(&g_plb_gen);
  DWORD t0 = GetTickCount();
  uint64_t r = f(self);
  DWORD ms = GetTickCount() - t0;
  memset(g_ok, 0, sizeof g_ok);
  InterlockedIncrement(&g_plb_gen);
  InterlockedExchange((volatile LONG*)&g_scope, 0);
  if (g_loops++ < 400) {
    char b[260];
    snprintf(b, sizeof b, "player loop %.1f s, %llu competition lookups, %llu from the cache; "
             "club scores %llu, %llu from the index of %llu competitions",
             ms / 1000.0, (unsigned long long)g_calls, (unsigned long long)g_hits,
             (unsigned long long)g_plb_q, (unsigned long long)g_plb_fast, (unsigned long long)g_plb_regs);
    filelog(b);
  }
  return r;
}

/* ---- the league of a team ---- */
static int jmp_abs(unsigned char* s, int n, uint64_t to);
#define LOT_FN     0x1543510
#define LOT_MGR    0x14b6a60            /* () -> the object whose +0x48 is the base */
#define LOT_LIST   0x14ccd10            /* (vector*) : the ids of the regulations to ask */
#define LOT_COUNT  0x14ccd2b            /* mov r14d, [rbp + COUNT] : 44 8b b5 disp32 */
#define LOT_CAP    0x14ccd50            /* cmp edi, CAP            : 81 ff imm32 */
#define LOT_REGS   0x14ccd6a            /* add rcx, REGS           : 48 81 c1 imm32 */
#define LOT_FREE   0x03fb5b0            /* (int* 2, p) : the vector's memory back */
#define REC        0x314

typedef struct { uint16_t* b; uint16_t* e; uint16_t* cap; } lot_vec_t;
static volatile LONG64 g_lot_calls, g_lot_ticks, g_lot_slow;

static int lot_has(const uint8_t* r, uint32_t team)
{
  uint32_t kind = (*(const uint32_t*)(r + 0x308) >> 0x17) & 0x3f;
  if (kind > 0xb || !((0x842u >> kind) & 1)) return 0;
  uint32_t n = *(const uint16_t*)(r + 0x30a) & 0x7f;
  const uint32_t* t = (const uint32_t*)(r + 0x170);
  for (uint32_t i = 0; i < n; i++) if (t[i] == team) return 1;
  return 0;
}

/* the game's own walk */
static uint32_t lot_slow(uint8_t* regs, uint32_t count, uint32_t team)
{
  uint32_t out = 0xffff;
  lot_vec_t v = { 0, 0, 0 };
  ((void (*)(lot_vec_t*))(uintptr_t)(g_base + LOT_LIST))(&v);
  for (uint16_t* p = v.b; p != v.e; p++) {
    uint16_t id = *p;
    if (id == 0xffff) continue;
    uint8_t* r = 0;
    for (uint32_t i = 0; i < count; i++)
      if (*(uint16_t*)(regs + (uint64_t)i * REC) == id) { r = regs + (uint64_t)i * REC; break; }
    if (r && lot_has(r, team)) { out = id; break; }
  }
  if (v.b) { int two = 2; ((void (*)(int*, void*))(uintptr_t)(g_base + LOT_FREE))(&two, v.b); }
  return out;
}

static uint32_t league_of(uint32_t team)
{
  LARGE_INTEGER q0, q1;
  QueryPerformanceCounter(&q0);
  uint8_t* base = *(uint8_t**)((uint8_t*)((void* (*)(void))(uintptr_t)(g_base + LOT_MGR))() + 0x48);
  uint32_t count = *(uint32_t*)(base + *(int32_t*)(uintptr_t)(g_base + LOT_COUNT + 3));
  uint32_t cap = *(uint32_t*)(uintptr_t)(g_base + LOT_CAP + 2);
  uint8_t* regs = base + *(int32_t*)(uintptr_t)(g_base + LOT_REGS + 3);
  uint32_t out = 0xffff;
  int plain = count <= cap, found = 0;
  if (plain) {
    int32_t last = -1;
    const uint8_t* r = regs;
    for (uint32_t i = 0; i < count; i++, r += REC) {
      uint16_t id = *(const uint16_t*)r;
      if ((int32_t)id <= last || id == 0xffff) { plain = 0; break; }
      last = id;
      if (!found && lot_has(r, team)) { found = 1; out = id; }
    }
  }
  if (!plain) { out = lot_slow(regs, count, team); InterlockedIncrement64(&g_lot_slow); }
  QueryPerformanceCounter(&q1);
  InterlockedAdd64(&g_lot_ticks, q1.QuadPart - q0.QuadPart);
  LONG64 n = InterlockedIncrement64(&g_lot_calls);
  if ((n == 1000 || n % 100000 == 0) && n <= 20000000) {
    LARGE_INTEGER f; QueryPerformanceFrequency(&f);
    char b[200];
    snprintf(b, sizeof b, "league of a team: %lld questions, %.2f s in all, %lld by the game's own walk, %u regulations",
             (long long)n, (double)g_lot_ticks / (double)f.QuadPart, (long long)g_lot_slow, (unsigned)count);
    filelog(b);
  }
  return out;
}

/* the entry of 0x141543510 -> league_of; 0 done, 2 not the bytes expected, 4 VirtualProtect */
static int lot_install(uint64_t exe_base, unsigned char* stub)
{
  static const unsigned char ENTRY[15] = { 0x89, 0x4c, 0x24, 0x08, 0x55, 0x56, 0x57, 0x41, 0x54, 0x41, 0x55,
                                           0x41, 0x56, 0x41, 0x57 };
  static const unsigned char LIST[9] = { 0x48, 0x89, 0x5c, 0x24, 0x20, 0x55, 0x57, 0x41, 0x56 };
  static const unsigned char CNT[3] = { 0x44, 0x8b, 0xb5 };
  static const unsigned char CAP[2] = { 0x81, 0xff };
  static const unsigned char REGS[3] = { 0x48, 0x81, 0xc1 };
  unsigned char* at = (unsigned char*)(uintptr_t)(exe_base + LOT_FN);
  if (memcmp(at, ENTRY, sizeof ENTRY) || memcmp((void*)(uintptr_t)(exe_base + LOT_LIST), LIST, sizeof LIST) ||
      memcmp((void*)(uintptr_t)(exe_base + LOT_COUNT), CNT, sizeof CNT) ||
      memcmp((void*)(uintptr_t)(exe_base + LOT_CAP), CAP, sizeof CAP) ||
      memcmp((void*)(uintptr_t)(exe_base + LOT_REGS), REGS, sizeof REGS))
    return 2;
  jmp_abs(stub, 0, (uint64_t)(uintptr_t)league_of);
  FlushInstructionCache(GetCurrentProcess(), stub, 16);
  DWORD old;
  if (!VirtualProtect(at, 5, PAGE_EXECUTE_READWRITE, &old)) return 4;
  at[0] = 0xe9;
  *(int32_t*)(at + 1) = (int32_t)((int64_t)(uintptr_t)stub - (int64_t)(exe_base + LOT_FN + 5));
  VirtualProtect(at, 5, old, &old);
  FlushInstructionCache(GetCurrentProcess(), at, 5);
  return 0;
}

/* ---- a regulation by its id, and its kind ---- */
#define REG_FN     0x14bb000            /* (base, id) -> record; the blank record when nobody has it */
#define REG_MODE   0x14bb024            /* cmp dword [rcx + MODE], 2 : 83 b9 disp32 02 */
#define REG_REGS   0x14bb02f            /* add rcx, REGS             : 48 81 c1 imm32 */
#define REG_CAP    0x14bb045            /* cmp eax, CAP              : 3d imm32 */
#define REG_COUNT  0x14bb070            /* mov eax, [rcx + COUNT]    : 8b 81 disp32 */
#define KIND_FN    0x1543910            /* (id) -> the kind of its regulation, 0 when nobody has it */
#define W80_FN     0x15451a0            /* (out, id) -> out; *out = dword [regulation + 0x80], or the default */
#define W80_COUNT  0x15451bc            /* mov ecx, [r9 + COUNT] : 41 8b 89 disp32 */
#define W80_REGS   0x15451c7            /* lea rax, [r9 + REGS]  : 49 8d 81 disp32 */
#define W80_DEF    0x15451e3            /* mov eax, [rip + default] : 8b 05 rel32 */

typedef uint8_t* (*reg_fn_t)(uint8_t*, uint64_t);
static reg_fn_t g_reg_game;             /* the game's 0x1414bb000, past our jump */
static uint16_t g_rix[65536];           /* id -> index + 1; 0 not known */
static uint8_t* volatile g_rcache[65536];  /* id -> the record the game's own walk gave, checked on use */
static uint8_t* volatile g_rix_base;
static volatile LONG g_rix_count = -1, g_rix_ok, g_rix_lock;
static volatile LONG64 g_reg_calls, g_reg_hits, g_kind_calls, g_kind_hits, g_rix_resets;

/* the array changed size or place: do its ids rise strictly (each once, and in the order a
   binary search needs)? */
static void rix_look(uint8_t* base, uint8_t* regs, uint32_t count)
{
  if (InterlockedCompareExchange(&g_rix_lock, 1, 0) != 0) return;     /* another thread is at it */
  InterlockedExchange(&g_rix_ok, 0);
  memset(g_rix, 0, sizeof g_rix);
  memset((void*)g_rcache, 0, sizeof g_rcache);
  int ok = 1;
  int32_t last = -1;
  for (uint32_t i = 0; i < count; i++) {
    uint16_t id = *(uint16_t*)(regs + (uint64_t)i * REC);
    if ((int32_t)id <= last || id == 0xffff) { ok = 0; break; }
    last = id;
  }
  g_rix_base = base;
  InterlockedExchange(&g_rix_count, (LONG)count);
  InterlockedExchange(&g_rix_ok, ok);
  InterlockedIncrement64(&g_rix_resets);
  InterlockedExchange(&g_rix_lock, 0);
}

/* the record of the index kept for id, when it may be used; else 0 */
static inline int rcache_ok(uint8_t* regs, uint32_t count, uint32_t limit, uint16_t id, uint8_t* r)
{
  if (!r) return 0;
  uintptr_t rp = (uintptr_t)r, rb = (uintptr_t)regs;
  if (rp < rb || rp >= rb + (uint64_t)count * REC || (rp - rb) % REC) return 0;
  if ((uint64_t)(rp - rb) / REC >= limit) return 0;
  return *(uint16_t*)r == id;
}

static inline uint8_t* rix_hit(uint8_t* base, uint8_t* regs, uint32_t count, uint32_t limit, uint16_t id)
{
  if (g_rix_base != base || (uint32_t)g_rix_count != count) { rix_look(base, regs, count); return 0; }
  if (g_rix_ok && !g_rix_lock) {
    uint32_t k = g_rix[id];
    if (k && k <= count && k <= limit) {
      uint8_t* r = regs + (uint64_t)(k - 1) * REC;
      if (*(uint16_t*)r == id &&
          !(k > 1 && *(uint16_t*)(r - REC) >= id) &&
          !(k < count && *(uint16_t*)(r + REC) <= id)) return r;
    }
  }
  uint8_t* c = g_rcache[id];
  if (rcache_ok(regs, count, limit, id, c)) return c;
  return 0;
}

static inline void rix_keep(uint8_t* base, uint8_t* regs, uint32_t count, uint16_t id, uint8_t* r)
{
  if (!r) return;
  uintptr_t rp = (uintptr_t)r, rb = (uintptr_t)regs;
  if (rp < rb || rp >= rb + (uint64_t)count * REC || (rp - rb) % REC) return;
  if (*(uint16_t*)r != id) return;
  g_rcache[id] = r;
  if (!g_rix_ok || g_rix_lock || g_rix_base != base || (uint32_t)g_rix_count != count) return;
  g_rix[id] = (uint16_t)((uint64_t)(r - regs) / REC + 1);
}

static volatile LONG64 g_reg_said;
static void reg_stats(void)
{
  LONG64 n = g_reg_calls + g_kind_calls, said = g_reg_said;
  if (n < said + (said ? 2000000 : 100000) || n > 2000000000) return;
  if (InterlockedCompareExchange64(&g_reg_said, n, said) != said) return;
  char b[240];
  snprintf(b, sizeof b, "regulation by id: %lld questions, %lld from the index; kind of a regulation: %lld, %lld from the index; "
           "the array looked over %lld times, ids %s", (long long)g_reg_calls, (long long)g_reg_hits, (long long)g_kind_calls,
           (long long)g_kind_hits, (long long)g_rix_resets, g_rix_ok ? "rising" : "NOT rising (index off)");
  filelog(b);
}

static uint8_t* reg_of(uint8_t* base, uint64_t idq)
{
  uint16_t id = (uint16_t)idq;
  InterlockedIncrement64(&g_reg_calls);
  if (id != 0xffff) {
    uint8_t* regs = base + *(int32_t*)(uintptr_t)(g_base + REG_REGS + 3);
    uint32_t count = *(uint32_t*)(base + *(int32_t*)(uintptr_t)(g_base + REG_COUNT + 2));
    uint32_t limit = *(int32_t*)(base + *(int32_t*)(uintptr_t)(g_base + REG_MODE + 2)) == 2
                     ? *(uint32_t*)(uintptr_t)(g_base + REG_CAP + 1) : count;
    uint8_t* r = rix_hit(base, regs, count, limit, id);
    if (r) { if (!(InterlockedIncrement64(&g_reg_hits) & 0xfffff)) reg_stats(); return r; }
    r = g_reg_game(base, idq);
    rix_keep(base, regs, count, id, r);
    reg_stats();
    return r;
  }
  return g_reg_game(base, idq);
}

static uint32_t kind_of(uint32_t idq)
{
  uint16_t id = (uint16_t)idq;
  uint8_t* base = *(uint8_t**)((uint8_t*)((void* (*)(void))(uintptr_t)(g_base + LOT_MGR))() + 0x48);
  uint8_t* regs = base + *(int32_t*)(uintptr_t)(g_base + REG_REGS + 3);
  uint32_t count = *(uint32_t*)(base + *(int32_t*)(uintptr_t)(g_base + REG_COUNT + 2));
  InterlockedIncrement64(&g_kind_calls);
  uint8_t* r = 0;
  if (id != 0xffff) {
    uint32_t limit = *(int32_t*)(base + *(int32_t*)(uintptr_t)(g_base + REG_MODE + 2)) == 2
                     ? *(uint32_t*)(uintptr_t)(g_base + REG_CAP + 1) : count;
    r = rix_hit(base, regs, count, limit, id);
    if (r) InterlockedIncrement64(&g_kind_hits);
  }
  if (!r) {                                       /* as the game: is the id in the array, then its record */
    uint32_t i = 0;
    for (; i < count; i++) if (*(uint16_t*)(regs + (uint64_t)i * REC) == id) break;
    if (i == count) return 0;
    r = g_reg_game(base, id);
    if (id != 0xffff) rix_keep(base, regs, count, id, r);
    reg_stats();
  }
  return (*(uint32_t*)(r + 0x308) >> 0x17) & 0x3f;
}

static volatile LONG64 g_w80_calls, g_w80_hits;
static uint32_t* word80_of(uint32_t* out, uint32_t idq)
{
  uint16_t id = (uint16_t)idq;
  uint8_t* base = *(uint8_t**)((uint8_t*)((void* (*)(void))(uintptr_t)(g_base + LOT_MGR))() + 0x48);
  int32_t dregs = *(int32_t*)(uintptr_t)(g_base + W80_REGS + 3), dcount = *(int32_t*)(uintptr_t)(g_base + W80_COUNT + 3);
  uint8_t* regs = base + dregs;
  uint32_t count = *(uint32_t*)(base + dcount);
  InterlockedIncrement64(&g_w80_calls);
  uint8_t* r = 0;
  if (id != 0xffff && dregs == *(int32_t*)(uintptr_t)(g_base + REG_REGS + 3) && dcount == *(int32_t*)(uintptr_t)(g_base + REG_COUNT + 2)) {
    uint32_t limit = *(int32_t*)(base + *(int32_t*)(uintptr_t)(g_base + REG_MODE + 2)) == 2
                     ? *(uint32_t*)(uintptr_t)(g_base + REG_CAP + 1) : count;
    r = rix_hit(base, regs, count, limit, id);
    if (r) InterlockedIncrement64(&g_w80_hits);
  }
  if (!r) {
    uint32_t i = 0;
    for (; i < count; i++) if (*(uint16_t*)(regs + (uint64_t)i * REC) == id) break;
    if (i == count) {
      uint64_t at = g_base + W80_DEF;
      *out = *(uint32_t*)(uintptr_t)(at + 6 + *(int32_t*)(uintptr_t)(at + 2));
      return out;
    }
    r = g_reg_game(base, id);
    if (id != 0xffff) rix_keep(base, regs, count, id, r);
  }
  *out = *(uint32_t*)(r + 0x80);
  return out;
}

static int put_jmp5(uint64_t at_va, unsigned char* to, int pad)
{
  unsigned char* at = (unsigned char*)(uintptr_t)at_va;
  DWORD old;
  if (!VirtualProtect(at, 5 + pad, PAGE_EXECUTE_READWRITE, &old)) return 0;
  at[0] = 0xe9;
  *(int32_t*)(at + 1) = (int32_t)((int64_t)(uintptr_t)to - (int64_t)(at_va + 5));
  for (int i = 0; i < pad; i++) at[5 + i] = 0x90;
  VirtualProtect(at, 5 + pad, old, &old);
  FlushInstructionCache(GetCurrentProcess(), at, 5 + pad);
  return 1;
}

/* 0 done, 2 not the bytes expected, 4 VirtualProtect; stub: 64 bytes of the near page */
static int reg_install(uint64_t exe_base, unsigned char* stub)
{
  static const unsigned char REG_E[11] = { 0x40, 0x53, 0x48, 0x83, 0xec, 0x20, 0xb8, 0xff, 0xff, 0x00, 0x00 };
  static const unsigned char KIND_E[9] = { 0x40, 0x53, 0x48, 0x83, 0xec, 0x20, 0x0f, 0xb7, 0xd9 };
  static const unsigned char MODE[2] = { 0x83, 0xb9 }, REGS[3] = { 0x48, 0x81, 0xc1 }, CNT[2] = { 0x8b, 0x81 };
  unsigned char* e = (unsigned char*)(uintptr_t)exe_base;
  if (memcmp(e + REG_FN, REG_E, sizeof REG_E) || memcmp(e + KIND_FN, KIND_E, sizeof KIND_E) ||
      memcmp(e + REG_MODE, MODE, 2) || e[REG_MODE + 6] != 2 || memcmp(e + REG_REGS, REGS, 3) ||
      e[REG_CAP] != 0x3d || memcmp(e + REG_COUNT, CNT, 2))
    return 2;
  memcpy(stub, REG_E, 6);                         /* push rbx; sub rsp, 0x20; then the game's own code */
  jmp_abs(stub, 6, exe_base + REG_FN + 6);
  jmp_abs(stub + 24, 0, (uint64_t)(uintptr_t)reg_of);
  jmp_abs(stub + 40, 0, (uint64_t)(uintptr_t)kind_of);
  FlushInstructionCache(GetCurrentProcess(), stub, 64);
  g_reg_game = (reg_fn_t)(uintptr_t)stub;
  if (!put_jmp5(exe_base + REG_FN, stub + 24, 1)) return 4;
  if (!put_jmp5(exe_base + KIND_FN, stub + 40, 1)) return 4;
  static const unsigned char W80_E[17] = { 0x48, 0x89, 0x5c, 0x24, 0x08, 0x57, 0x48, 0x83, 0xec, 0x20, 0x0f, 0xb7, 0xda, 0x48, 0x8b, 0xf9, 0xe8 };
  if (!memcmp(e + W80_FN, W80_E, sizeof W80_E) && e[W80_COUNT] == 0x41 && e[W80_COUNT + 1] == 0x8b && e[W80_COUNT + 2] == 0x89 &&
      e[W80_REGS] == 0x49 && e[W80_REGS + 1] == 0x8d && e[W80_REGS + 2] == 0x81 && e[W80_DEF] == 0x8b && e[W80_DEF + 1] == 0x05) {
    jmp_abs(stub + 56, 0, (uint64_t)(uintptr_t)word80_of);
    FlushInstructionCache(GetCurrentProcess(), stub, 80);
    if (!put_jmp5(exe_base + W80_FN, stub + 56, 0)) return 4;
  }
  return 0;
}

/* ---- the Real Master League team's findings (24.11.2026) ----
 *
 * Both sites are checked as a whole: the function's bytes, with only the fields fl26caps moves
 * left out, must hash to what FL 2027 1.2 (and 1.0) carry.  Anything else -- another version, FL26,
 * or another mod's change inside (the RML DLL patches 0x1414bb671 / 0x1414bb8f1 and 0x141508c9a)
 * -- and that function is left as the game has it, with a line saying why. */
static uint64_t masked_fnv(uint64_t at, uint32_t n, const uint32_t* masks, int nm)
{
  uint64_t h = 0xcbf29ce484222325ULL;
  const uint8_t* p = (const uint8_t*)(uintptr_t)at;
  for (uint32_t i = 0; i < n; i++) {
    uint8_t c = p[i];
    for (int k = 0; k < nm; k++) if (i >= masks[k] && i < masks[k] + 4) { c = 0; break; }
    h ^= c; h *= 0x100000001b3ULL;
  }
  return h;
}

/* #1 ResolveManagedTeamSlot (db, u32* out, u8* flag, int* mode) -> out.  Modes 0 and 1 first take
   the user's club / national team key (db + QUICK, + 4); when that is the null key, and always in
   modes 2 and 3, every team of the table is walked (index < COUNT; at or past CAP the one record at
   OVF) for the first with a key, +0x41d == *flag and type ((+0x420 >> 26) & 7) == the mode (mode 3:
   type 0, then the last of type 1 or 2).  Mode 1 is asked about 89 times per AI line-up pick, and
   each question with the null national team key walks all 5225 teams.
   The type is set by the Team DB loader (0x1414f5b65): Team.bin dword +0x50 bit 29 -> 2 (the one
   "World Selection" team, id 5129), else bit 31 (the top bit of byte 0x53, leaguebuilder.T_NATIONAL)
   -> 1, else 0.  Type 1 is a national team, and every world has the 143 the game ships (GigaPack
   1.0: the first at index 5080 of 5225, fl26compcache.log 25.11.2026).
   Here mode 1 with the null national team key is answered by the game's own rule over the teams of
   type 1 only: their indices are listed (rising) whenever the team count or the layout changes, and
   at least every 250 ms; each question reads the key, +0x41d and the type of the listed teams as they
   are now and takes the first that the walk would take (none: the null key).  The list is rewritten
   under a sequence count; a question that overlaps a rewrite goes to the game's walk, and so does
   every question while more than T1_MAX teams are of type 1.  Modes 0, 2, 3 and every other case:
   the game's own code.  The RML team's full per-mode cache (cleared at each Forward Time, load and
   club change) is not done: the answer of mode 3 follows +0x41d, which a club change rewrites, and
   so can mode 1's (a national team keeps the user's pad, fl26ctlguard). */
#define SLOT_FN     0x14bb650
#define SLOT_LEN    0x2bd
#define SLOT_FNV    0x0c19dbe09c03923eULL
#define SLOT_NULL   0x14bb66b           /* mov edi, [rip + null key]  : 8b 3d rel32 */
#define SLOT_QUICK  0x14bb6b6           /* lea rcx, [r13 + QUICK]     : 49 8d 8d disp32 (mode 1 reads +4) */
#define SLOT_COUNT  0x14bb746           /* cmp [r13 + COUNT], r14d    : 45 39 b5 disp32 */
#define SLOT_CAP    0x14bb753           /* cmp ebp, CAP               : 81 fd imm32 */
#define SLOT_OVF    0x14bb75b           /* lea rsi, [r13 + OVF]       : 49 8d b5 disp32 */
#define SLOT_TEAMS  0x14bb766           /* lea rsi, [r13 + TEAMS]     : 49 8d b5 disp32, records of 0x690 */
#define SLOT_COUNT2 0x14bb7f5           /* cmp ebp, [r13 + COUNT]     : 41 3b ad disp32 */
#define SLOT_RML1   0x14bb671           /* where the RML DLL puts its entry jump */
#define SLOT_RML2   0x14bb8f1           /* and its exit jump */
#define TEAM_REC    0x690

typedef uint32_t* (*slot_fn_t)(uint8_t*, uint32_t*, uint8_t*, int32_t*);
static slot_fn_t g_slot_game;           /* the game's 0x1414bb650, past our jump */
#define T1_MAX      1024                /* more teams of type 1 than this: mode 1 to the game's walk */
static volatile LONG g_t1_lock;         /* the one thread rewriting the list */
static volatile LONG g_t1_seq;          /* odd while the list is being rewritten */
static uint8_t* volatile g_t1_db;
static volatile uint32_t g_t1_count, g_t1_cap, g_t1_n;   /* g_t1_n: teams listed, T1_MAX + 1 too many */
static volatile int32_t g_t1_teams, g_t1_ovf;
static volatile uint64_t g_t1_tick;
static volatile uint32_t g_t1_at[T1_MAX];  /* indices of the teams of type 1, rising (past CAP: CAP, once) */
static volatile LONG64 g_slot_q, g_slot_fast, g_slot_found, g_t1_scans, g_slot_said;
static volatile LONG g_t1_seen = -1;   /* the last look's number of teams of type 1, for the log */
static volatile LONG64* g_fw_looked;    /* #2: players flagged "will retire" that took the lookups */

static const uint8_t* t1_rec(uint8_t* db, uint32_t i, uint32_t cap, int32_t teams, int32_t ovf)
{
  return i < cap ? db + teams + (uint64_t)i * TEAM_REC : db + ovf;
}

/* the walk's answer over the listed teams: the first with a key, +0x41d == flag and type 1 */
static uint32_t t1_pick(uint8_t* db, uint32_t n, uint8_t flag, uint32_t nul, uint32_t cap, int32_t teams, int32_t ovf)
{
  for (uint32_t k = 0; k < n; k++) {
    const volatile uint8_t* r = t1_rec(db, g_t1_at[k], cap, teams, ovf);
    uint32_t key = *(const volatile uint32_t*)r;
    if (key != nul && r[0x41d] == flag && ((*(const volatile uint32_t*)(r + 0x420) >> 26) & 7) == 1) return key;
  }
  return nul;
}

/* 1: *ans is what the game's walk gives for mode 1 and this flag; 0: the game's walk must answer */
static int t1_answer(uint8_t* db, uint8_t flag, uint32_t nul, uint32_t* ans)
{
  int32_t dcount = *(int32_t*)(uintptr_t)(g_base + SLOT_COUNT + 3);
  if (dcount != *(int32_t*)(uintptr_t)(g_base + SLOT_COUNT2 + 3)) return 0;
  uint32_t count = *(volatile uint32_t*)(db + dcount);
  uint32_t cap = *(uint32_t*)(uintptr_t)(g_base + SLOT_CAP + 2);
  int32_t teams = *(int32_t*)(uintptr_t)(g_base + SLOT_TEAMS + 3), ovf = *(int32_t*)(uintptr_t)(g_base + SLOT_OVF + 3);
  uint64_t now = GetTickCount64();
  LONG s = InterlockedCompareExchange(&g_t1_seq, 0, 0);
  if (!(s & 1) && g_t1_db == db && g_t1_count == count && g_t1_cap == cap && g_t1_teams == teams &&
      g_t1_ovf == ovf && now - g_t1_tick < 250) {
    uint32_t n = g_t1_n;
    if (n > T1_MAX) return 0;
    uint32_t a = t1_pick(db, n, flag, nul, cap, teams, ovf);
    if (InterlockedCompareExchange(&g_t1_seq, 0, 0) != s) return 0;      /* rewritten meanwhile */
    *ans = a;
    return 1;
  }
  if (InterlockedCompareExchange(&g_t1_lock, 1, 0) != 0) return 0;          /* another thread is at it */
  InterlockedIncrement(&g_t1_seq);
  uint32_t n = 0;
  for (uint32_t i = 0; i < count; i++) {
    const volatile uint8_t* r = t1_rec(db, i, cap, teams, ovf);
    if (((*(const volatile uint32_t*)(r + 0x420) >> 26) & 7) == 1) {
      if (n < T1_MAX) g_t1_at[n] = i;
      n++;
    }
    if (i >= cap) break;                          /* every later index reads the same record */
  }
  if (n > T1_MAX) n = T1_MAX + 1;
  g_t1_db = db; g_t1_count = count; g_t1_cap = cap; g_t1_teams = teams; g_t1_ovf = ovf;
  g_t1_tick = now; g_t1_n = n;
  InterlockedIncrement(&g_t1_seq);
  uint32_t a = n <= T1_MAX ? t1_pick(db, n, flag, nul, cap, teams, ovf) : nul;
  uint32_t first = n ? g_t1_at[0] : 0;
  uint32_t first_key = n ? *(const volatile uint32_t*)t1_rec(db, first, cap, teams, ovf) : 0;
  InterlockedExchange(&g_t1_lock, 0);
  InterlockedIncrement64(&g_t1_scans);
  if (InterlockedExchange(&g_t1_seen, (LONG)n) != (LONG)n) {
    char b[240];
    if (!n) snprintf(b, sizeof b, "managed team slot: no team of type 1 among %u teams -- mode 1 answered without the walk", count);
    else if (n > T1_MAX) snprintf(b, sizeof b, "managed team slot: more than %d of %u teams are of type 1 -- mode 1 goes to the game's walk",
                                  T1_MAX, count);
    else snprintf(b, sizeof b, "managed team slot: %u of %u teams are of type 1 (national), the first at index %u (team id %u) -- "
                  "mode 1 asks only them", n, count, first, first_key >> 14);
    filelog(b);
  }
  if (n > T1_MAX) return 0;
  *ans = a;
  return 1;
}

static void slot_stats(void)
{
  LONG64 n = g_slot_fast, said = g_slot_said;
  if (n < said + (said ? 250000 : 1000) || n > 2000000000) return;
  if (InterlockedCompareExchange64(&g_slot_said, n, said) != said) return;
  char b[300];
  snprintf(b, sizeof b, "managed team slot, mode 1: %lld questions, %lld without the walk (%lld of them a team), the teams looked "
           "over %lld times; retirement-match check: %lld flagged players looked up", (long long)g_slot_q, (long long)n,
           (long long)g_slot_found, (long long)g_t1_scans, g_fw_looked ? (long long)*g_fw_looked : -1LL);
  filelog(b);
}

static uint32_t* slot_of(uint8_t* db, uint32_t* out, uint8_t* flag, int32_t* mode)
{
  if (*mode == 1 && *flag != 0xff) {
    uint64_t at = g_base + SLOT_NULL;
    uint32_t nul = *(uint32_t*)(uintptr_t)(at + 6 + *(int32_t*)(uintptr_t)(at + 2));
    uint32_t quick = *(uint32_t*)(db + *(int32_t*)(uintptr_t)(g_base + SLOT_QUICK + 3) + 4);
    uint32_t a;
    InterlockedIncrement64(&g_slot_q);
    if (quick == nul && t1_answer(db, *flag, nul, &a)) {
      *out = a;
      InterlockedIncrement64(&g_slot_fast);
      if (a != nul) InterlockedIncrement64(&g_slot_found);
      slot_stats();
      return out;
    }
  }
  return g_slot_game(db, out, flag, mode);
}

/* 0 done; 2 not the code expected; 5 another mod's change at the RML sites; 4 VirtualProtect.
   stub: 48 bytes of the near page */
static int slot_install(uint64_t exe_base, unsigned char* stub)
{
  static const unsigned char ENTRY[6] = { 0x40, 0x53, 0x56, 0x57, 0x41, 0x55 };   /* push rbx, rsi, rdi, r13 */
  static const unsigned char RML1[6] = { 0x45, 0x33, 0xf6, 0x4c, 0x8b, 0xe9 };
  static const unsigned char RML2[8] = { 0x48, 0x8b, 0xc6, 0x48, 0x8b, 0x4c, 0x24, 0x50 };
  static const uint32_t MASKS[7] = { 0x69, 0x7c, 0xf9, 0x105, 0x10e, 0x119, 0x1a8 };    /* fl26caps' fields */
  unsigned char* e = (unsigned char*)(uintptr_t)exe_base;
  if (masked_fnv(exe_base + SLOT_FN, SLOT_LEN, MASKS, 7) != SLOT_FNV)
    return memcmp(e + SLOT_RML1, RML1, 6) || memcmp(e + SLOT_RML2, RML2, 8) ? 5 : 2;
  memcpy(stub, ENTRY, 6);
  jmp_abs(stub, 6, exe_base + SLOT_FN + 6);
  jmp_abs(stub + 32, 0, (uint64_t)(uintptr_t)slot_of);
  FlushInstructionCache(GetCurrentProcess(), stub, 48);
  g_slot_game = (slot_fn_t)(uintptr_t)stub;
  if (!put_jmp5(exe_base + SLOT_FN, stub + 32, 1)) return 4;
  return 0;
}

/* #2 the retirement (farewell) match check 0x141508b40: after the managed squad, every player
   record is asked for its team (0x1414c0430) and that team's calendar class (0x1415773e0, through
   the league of a team) and only then for the "will retire" flag (bit 26 of +0x13c) -- the only
   thing that counts.  Outside the announcement days nobody carries it, so each call made two
   lookups for each of 134,488 players to return 0.  The first instruction of the lookups jumps to
   a cave: flag clear -> the loop's not-counted tail 0x141508d02 (which reloads ecx, as the skipped
   path would leave it); flag set -> the original two instructions and back.  The lookups only read
   (no RNG, no write but their own out slots), so the count, the answer and who retires are the
   game's. */
#define FW_FN       0x1508b40
#define FW_LEN      0x1f0
#define FW_FNV      0x7aa3d300e0e13d48ULL
#define FW_SITE     0x1508c9a           /* lea r8, [rsp+58h]; mov [rsp+58h], r15d (10 bytes) */
#define FW_BACK     0x1508ca4
#define FW_SKIP     0x1508d02           /* mov ecx, [rip + null]; inc ebx: the not-counted tail */

static int rel32_to(unsigned char* s, int n, uint64_t to)          /* rel32 at s+n, for an instruction ending at s+n+4 */
{
  int64_t d = (int64_t)to - (int64_t)(uintptr_t)(s + n + 4);
  if (d != (int32_t)d) return -1;
  *(int32_t*)(s + n) = (int32_t)d;
  return n + 4;
}

/* 0 done; 2 not the code expected; 5 another mod's change at the site; 3 out of reach; 4 VirtualProtect.
   cave: 48 bytes of the near page; counter: 8 bytes of it */
static int fw_install(uint64_t exe_base, unsigned char* cave, volatile LONG64* counter)
{
  static const unsigned char SITE[10] = { 0x4c, 0x8d, 0x44, 0x24, 0x58, 0x44, 0x89, 0x7c, 0x24, 0x58 };
  static const uint32_t MASKS[4] = { 0xf5, 0x107, 0x10e, 0x1cc };                   /* fl26caps' fields */
  unsigned char* e = (unsigned char*)(uintptr_t)exe_base;
  if (masked_fnv(exe_base + FW_FN, FW_LEN, MASKS, 4) != FW_FNV)
    return memcmp(e + FW_SITE, SITE, 10) ? 5 : 2;
  int n = 0;
  cave[n++] = 0xf6; cave[n++] = 0x87; *(uint32_t*)(cave + n) = 0x13f; n += 4; cave[n++] = 0x04;  /* test byte [rdi+13Fh], 4 */
  cave[n++] = 0x0f; cave[n++] = 0x84;                                                           /* jz the tail */
  if ((n = rel32_to(cave, n, exe_base + FW_SKIP)) < 0) return 3;
  cave[n++] = 0xf0; cave[n++] = 0x48; cave[n++] = 0xff; cave[n++] = 0x05;                       /* lock inc qword [rip+counter] */
  if ((n = rel32_to(cave, n, (uint64_t)(uintptr_t)counter)) < 0) return 3;
  memcpy(cave + n, SITE, 10); n += 10;                                                         /* the original two */
  cave[n++] = 0xe9;
  if ((n = rel32_to(cave, n, exe_base + FW_BACK)) < 0) return 3;
  *counter = 0;
  g_fw_looked = counter;
  FlushInstructionCache(GetCurrentProcess(), cave, 48);
  if ((int64_t)(uintptr_t)cave - (int64_t)(exe_base + FW_SITE + 5) != (int32_t)((int64_t)(uintptr_t)cave - (int64_t)(exe_base + FW_SITE + 5)))
    return 3;
  if (!put_jmp5(exe_base + FW_SITE, cave, 5)) return 4;
  return 0;
}

static unsigned char* near_alloc(uint64_t exe_base)
{
  for (uint64_t a = (exe_base & ~0xffffULL) - 0x10000; a > exe_base - 0x70000000ULL; a -= 0x10000) {
    void* p = VirtualAlloc((void*)(uintptr_t)a, 0x1000, MEM_COMMIT|MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (p) return (unsigned char*)p;
  }
  return 0;
}

static int is_call_to(uint64_t site, uint64_t fn)
{
  unsigned char* p = (unsigned char*)(uintptr_t)site;
  return p[0] == 0xe8 && site + 5 + (int64_t)*(int32_t*)(p + 1) == fn;
}

static int put_call(uint64_t site, unsigned char* to)
{
  unsigned char* at = (unsigned char*)(uintptr_t)site;
  DWORD old;
  if (!VirtualProtect(at, 5, PAGE_EXECUTE_READWRITE, &old)) return 0;
  *(int32_t*)(at + 1) = (int32_t)((int64_t)(uintptr_t)to - (int64_t)(site + 5));
  VirtualProtect(at, 5, old, &old);
  FlushInstructionCache(GetCurrentProcess(), at, 5);
  return 1;
}

static int jmp_abs(unsigned char* s, int n, uint64_t to)
{
  s[n++] = 0xff; s[n++] = 0x25; *(uint32_t*)(s + n) = 0; n += 4; *(uint64_t*)(s + n) = to; n += 8;
  return n;
}

/* ---- loading speed-ups based on LoadingFix by BobZ96 (Megapack Brasil) ----
 * Each one is an option (g_opts); fl26compcache.off beside the dll, one name a line, switches
 * any of them off, and fl26_compcache_opts() sets them before the install (the tests). */
#define OPT_DB_NOSLEEP           0x01u
#define OPT_TACTICS_BSEARCH      0x02u
#define OPT_PLAYER_LOOP_PREINDEX 0x04u
#define OPT_ML_CREATE_HASH       0x08u
#define OPT_ML_CREATE_DUP_HASH   0x10u
#define OPT_REG_O1               0x20u
#define OPT_OVR_CACHE            0x40u
#define OPT_REGION_SLOT_CACHE    0x80u
#define OPT_ALL                  0xffu
static uint32_t g_opts = OPT_ALL;
static const struct { uint32_t bit; const char* name; } OPT_NAMES[] = {
  { OPT_DB_NOSLEEP, "OPT_DB_NOSLEEP" }, { OPT_TACTICS_BSEARCH, "OPT_TACTICS_BSEARCH" },
  { OPT_PLAYER_LOOP_PREINDEX, "OPT_PLAYER_LOOP_PREINDEX" }, { OPT_ML_CREATE_HASH, "OPT_ML_CREATE_HASH" },
  { OPT_ML_CREATE_DUP_HASH, "OPT_ML_CREATE_DUP_HASH" }, { OPT_REG_O1, "OPT_REG_O1" },
  { OPT_OVR_CACHE, "OPT_OVR_CACHE" }, { OPT_REGION_SLOT_CACHE, "OPT_REGION_SLOT_CACHE" },
};

__declspec(dllexport) void fl26_compcache_opts(uint32_t on);
__declspec(dllexport) void fl26_compcache_opts(uint32_t on) { g_opts = on & OPT_ALL; }

static void opts_read(void)
{
  if (!g_file[0]) return;
  char path[MAX_PATH + 8];
  snprintf(path, sizeof path, "%s", g_file);
  char* dot = strrchr(path, '.');
  if (!dot) return;
  strcpy(dot, ".off");
  FILE* f = fopen(path, "rb");
  if (!f) return;
  char line[128];
  while (fgets(line, sizeof line, f)) {
    for (size_t i = 0; i < sizeof OPT_NAMES / sizeof OPT_NAMES[0]; i++) {
      size_t n = strlen(OPT_NAMES[i].name);
      char* p = strstr(line, OPT_NAMES[i].name);
      if (p && (p == line || p[-1] == ' ' || p[-1] == '\t') && (p[n] == 0 || p[n] == '\r' || p[n] == '\n' || p[n] == ' '))
        if (g_opts & OPT_NAMES[i].bit) { g_opts &= ~OPT_NAMES[i].bit; logf("fl26compcache: %s off (fl26compcache.off)", OPT_NAMES[i].name); }
    }
  }
  fclose(f);
}

static int write_code(uint64_t va, const void* b, int n)
{
  unsigned char* at = (unsigned char*)(uintptr_t)va;
  DWORD old;
  if (!VirtualProtect(at, n, PAGE_EXECUTE_READWRITE, &old)) return 0;
  memcpy(at, b, n);
  VirtualProtect(at, n, old, &old);
  FlushInstructionCache(GetCurrentProcess(), at, n);
  return 1;
}

/* OPT_DB_NOSLEEP.  0x1414f5120 (a database load step run on the loading screen) sleeps 1 ms in
 * each of two record loops, `mov ecx, 1 ; call [Sleep]` at 0x1414f6213 and 0x1414f6494, about
 * 5800 times each with a large world (his measurement).  Nothing waits on another thread there:
 * the code after each call reloads what it uses (rdx from [rbp-0x10], r12 from the stack) and the
 * call's volatile registers are dead, so both become 11 nops.  Both sites must be those exact
 * 11 bytes (the same import slot), or neither is touched.  The third Sleep(1) of the function,
 * 0x1414f57f3, LoadingFix leaves alone and so do we. */
#define NOSLEEP1   0x14f6213
#define NOSLEEP2   0x14f6494
static const unsigned char NOSLEEP1_B[11] = { 0xb9, 0x01, 0x00, 0x00, 0x00, 0xff, 0x15, 0x72, 0x91, 0x03, 0x01 };
static const unsigned char NOSLEEP2_B[11] = { 0xb9, 0x01, 0x00, 0x00, 0x00, 0xff, 0x15, 0xf1, 0x8e, 0x03, 0x01 };

/* 0 done, 2 not the bytes expected, 4 VirtualProtect */
static int nosleep_install(uint64_t exe_base)
{
  static const unsigned char NOP11[11] = { 0x66, 0x0f, 0x1f, 0x84, 0x00, 0x00, 0x00, 0x00, 0x00, 0x66, 0x90 };
  unsigned char* e = (unsigned char*)(uintptr_t)exe_base;
  if (memcmp(e + NOSLEEP1, NOSLEEP1_B, 11) || memcmp(e + NOSLEEP2, NOSLEEP2_B, 11)) return 2;
  if (!write_code(exe_base + NOSLEEP1, NOP11, 11) || !write_code(exe_base + NOSLEEP2, NOP11, 11)) return 4;
  return 0;
}

/* stubs and caves of the LoadingFix parts: a second page within 2 GB of the exe */
static unsigned char* g_lf_page;
static int g_lf_used;
static unsigned char* lf_code(uint64_t exe_base, int n)
{
  n = (n + 15) & ~15;
  if (!g_lf_page || g_lf_used + n > 0x1000) {
    g_lf_page = near_alloc(exe_base);
    if (!g_lf_page) return 0;
    memset(g_lf_page, 0xcc, 0x1000);
    g_lf_used = 0;
  }
  unsigned char* p = g_lf_page + g_lf_used;
  g_lf_used += n;
  return p;
}
static int in_reach(uint64_t from_end, const void* to)
{
  int64_t d = (int64_t)(uintptr_t)to - (int64_t)from_end;
  return d == (int32_t)d;
}

/* OPT_TACTICS_BSEARCH.  In the same database step, for each entry of an outer list the loop at
 * 0x1414f6740 walks a vector of 16-byte elements {record*, key << 32 | ...} from its start to the
 * first element whose record's first dword is not below the entry's key ([rsp+0x28] = r12d):
 * equal -> that run is processed, greater -> done, below -> next.  The vector is built just
 * before (0x1414f5850, from 12-byte records) and sorted on its second qword by std::sort
 * (call 0x1414edc50 at 0x1414f59af), so the walk is a lower bound.  LoadingFix searches it with
 * the order checked at its two ends only; here:
 *   - the call of the sort goes through tac_sorted: after the game's sort, the whole vector is
 *     checked once -- every record's key not below the one before, and equal to the key the
 *     element carries -- and the verdict is kept for that thread with the vector's begin and end;
 *   - at 0x1414f672b (mov rbx, rdi ; cmp rdi, r13 ; je ... ; mov r14d, [rsp+50h]) a cave asks
 *     tac_first(begin, end, key) where the walk would stop: a binary search only for the vector
 *     that thread's sort checked (same begin and end), each element it reads again checked
 *     (record key = carried key); anything else a plain walk.  When no element is that far the
 *     answer is the last element, so the game's loop still reads it, writes [rbp+28h] and ends
 *     as it would have.  rbx is set to the answer and the game's loop goes on at 0x1414f6740.
 * Between the sort and the walk the game writes neither the vector (after 0x1414f59af its fields
 * are only read, until it is freed) nor its rows (the database's table 0x18, from 0x14125f290), so
 * the order checked after the sort is the order the walk sees.
 * The cave keeps rcx, rdx, r8-r11 and xmm0-5; rax is written by the loop's first instruction. */
#define TAC_SITE   0x14f672b
#define TAC_LOOP   0x14f6740
#define TAC_EMPTY  0x14f690b
#define TAC_SORT_AT 0x14f59af
#define TAC_SORT   0x14edc50
static const unsigned char TAC_B[29] = {
  0x48, 0x8b, 0xdf, 0x49, 0x3b, 0xfd, 0x0f, 0x84, 0xd4, 0x01, 0x00, 0x00, 0x44, 0x8b, 0x74, 0x24, 0x50,   /* 0x1414f672b */
  0x0f, 0x1f, 0x40, 0x00,                                                                              /* 0x1414f673c */
  0x4c, 0x8b, 0x03, 0x4c, 0x89, 0x45, 0x28, 0x41 };                                                    /* 0x1414f6740 */
static const unsigned char TAC_LOOP_B[11] = { 0x41, 0x8b, 0x00, 0x41, 0x3b, 0xc4, 0x0f, 0x87, 0xac, 0x01, 0x00 };   /* 0x1414f6747 */
static const unsigned char TAC_EMPTY_B[3] = { 0x49, 0x8b, 0xd9 };
static const unsigned char TAC_SORT_B[13] = { 0x4c, 0x8d, 0x4c, 0x24, 0x20, 0x49, 0x8b, 0xd5, 0x49, 0x8b, 0xce, 0xe8, 0x9c };   /* 0x1414f59a4 */

typedef struct { uint8_t* b; uint8_t* e; int ok; } tac_seen_t;
typedef uint64_t (*sort4_t)(uint64_t, uint64_t, uint64_t, uint64_t);
/* the game's GetLastError stays what it was: TlsGetValue sets it to 0, an allocation may set it */
static void* tls_get(DWORD i) { DWORD le = GetLastError(); void* v = TlsGetValue(i); SetLastError(le); return v; }
static void* tls_new(DWORD i, SIZE_T n)
{
  DWORD le = GetLastError();
  void* v = HeapAlloc(GetProcessHeap(), HEAP_ZERO_MEMORY, n);
  if (v && !TlsSetValue(i, v)) { HeapFree(GetProcessHeap(), 0, v); v = 0; }
  SetLastError(le);
  return v;
}
static void* big_alloc(SIZE_T n) { DWORD le = GetLastError(); void* v = VirtualAlloc(0, n, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE); SetLastError(le); return v; }

static DWORD g_tac_tls = TLS_OUT_OF_INDEXES;
static volatile LONG64 g_tac_sorts, g_tac_unsorted, g_tac_q, g_tac_bs, g_tac_said;

static inline uint32_t tac_key(const uint8_t* el) { return **(const uint32_t* const*)el; }
static inline int tac_same(const uint8_t* el) { return tac_key(el) == *(const uint32_t*)(el + 12); }

static uint64_t tac_sorted(uint64_t b, uint64_t e, uint64_t n, uint64_t pred)
{
  uint64_t r = ((sort4_t)(uintptr_t)(g_base + TAC_SORT))(b, e, n, pred);
  tac_seen_t* t = (tac_seen_t*)tls_get(g_tac_tls);
  if (!t && !(t = (tac_seen_t*)tls_new(g_tac_tls, sizeof *t))) return r;
  int ok = 1;
  uint8_t* p = (uint8_t*)(uintptr_t)b, * end = (uint8_t*)(uintptr_t)e;
  for (uint8_t* q = p; q < end; q += 16)
    if (!tac_same(q) || (q > p && tac_key(q) < tac_key(q - 16))) { ok = 0; break; }
  t->b = p; t->e = end; t->ok = ok;
  InterlockedIncrement64(&g_tac_sorts);
  if (!ok) InterlockedIncrement64(&g_tac_unsorted);
  return r;
}

static uint8_t* tac_first(uint8_t* b, uint8_t* e, uint32_t key)
{
  uint64_t n = (uint64_t)(e - b) >> 4;              /* the cave asks only when b != e */
  InterlockedIncrement64(&g_tac_q);
  tac_seen_t* t = (tac_seen_t*)tls_get(g_tac_tls);
  if (t && t->ok && t->b == b && t->e == e && !((uint64_t)(e - b) & 15)) {
    uint64_t lo = 0, hi = n;
    int good = 1;
    while (lo < hi) {
      uint64_t mid = (lo + hi) >> 1;
      const uint8_t* m = b + (mid << 4);
      if (!tac_same(m)) { good = 0; break; }
      if (tac_key(m) < key) lo = mid + 1; else hi = mid;
    }
    if (good && (lo == n || tac_same(b + (lo << 4)))) {
      InterlockedIncrement64(&g_tac_bs);
      return b + ((lo < n ? lo : n - 1) << 4);
    }
  }
  uint8_t* p = b;                                   /* the game's walk */
  for (; p + 16 < e; p += 16) if (tac_key(p) >= key) break;
  return p;
}

/* the cave at 0x1414f672b; back: the loop (0x1414f6740), empty: the game's empty-vector branch */
static int tac_cave(unsigned char* c, uint64_t back, uint64_t empty)
{
  static const unsigned char A[] = {
    0x48, 0x8b, 0xdf,                   /* mov rbx, rdi */
    0x49, 0x3b, 0xfd,                   /* cmp rdi, r13 */
    0x75, 0x0e };                       /* jne +14 */
  static const unsigned char B[] = {
    0x51, 0x52, 0x41, 0x50, 0x41, 0x51, 0x41, 0x52, 0x41, 0x53,         /* push rcx rdx r8 r9 r10 r11 */
    0x48, 0x81, 0xec, 0x80, 0x00, 0x00, 0x00,                           /* sub rsp, 0x80 */
    0xf3, 0x0f, 0x7f, 0x44, 0x24, 0x20, 0xf3, 0x0f, 0x7f, 0x4c, 0x24, 0x30, 0xf3, 0x0f, 0x7f, 0x54, 0x24, 0x40,
    0xf3, 0x0f, 0x7f, 0x5c, 0x24, 0x50, 0xf3, 0x0f, 0x7f, 0x64, 0x24, 0x60, 0xf3, 0x0f, 0x7f, 0x6c, 0x24, 0x70,
    0x48, 0x89, 0xf9,                   /* mov rcx, rdi */
    0x4c, 0x89, 0xea,                   /* mov rdx, r13 */
    0x45, 0x89, 0xe0,                   /* mov r8d, r12d */
    0x48, 0xb8 };                       /* mov rax, imm64 */
  static const unsigned char C[] = {
    0xff, 0xd0,                         /* call rax */
    0x48, 0x89, 0xc3,                   /* mov rbx, rax */
    0xf3, 0x0f, 0x6f, 0x44, 0x24, 0x20, 0xf3, 0x0f, 0x6f, 0x4c, 0x24, 0x30, 0xf3, 0x0f, 0x6f, 0x54, 0x24, 0x40,
    0xf3, 0x0f, 0x6f, 0x5c, 0x24, 0x50, 0xf3, 0x0f, 0x6f, 0x64, 0x24, 0x60, 0xf3, 0x0f, 0x6f, 0x6c, 0x24, 0x70,
    0x48, 0x81, 0xc4, 0x80, 0x00, 0x00, 0x00,                           /* add rsp, 0x80 */
    0x41, 0x5b, 0x41, 0x5a, 0x41, 0x59, 0x41, 0x58, 0x5a, 0x59,         /* pop r11 r10 r9 r8 rdx rcx */
    0x44, 0x8b, 0x74, 0x24, 0x50 };     /* mov r14d, [rsp+50h] */
  int n = 0;
  memcpy(c + n, A, sizeof A); n += sizeof A;
  n = jmp_abs(c, n, empty);
  memcpy(c + n, B, sizeof B); n += sizeof B;
  *(uint64_t*)(c + n) = (uint64_t)(uintptr_t)tac_first; n += 8;
  memcpy(c + n, C, sizeof C); n += sizeof C;
  n = jmp_abs(c, n, back);
  return n;
}

/* 0 done, 2 not the bytes expected, 3 no page in reach, 4 VirtualProtect */
static int tac_install(uint64_t exe_base)
{
  unsigned char* e = (unsigned char*)(uintptr_t)exe_base;
  if (memcmp(e + TAC_SITE, TAC_B, sizeof TAC_B) || memcmp(e + TAC_LOOP + 7, TAC_LOOP_B, sizeof TAC_LOOP_B) ||
      memcmp(e + TAC_EMPTY, TAC_EMPTY_B, 3) || memcmp(e + TAC_SORT_AT - 11, TAC_SORT_B, sizeof TAC_SORT_B - 1) ||
      !is_call_to(exe_base + TAC_SORT_AT, exe_base + TAC_SORT))
    return 2;
  if (g_tac_tls == TLS_OUT_OF_INDEXES && (g_tac_tls = TlsAlloc()) == TLS_OUT_OF_INDEXES) return 4;
  unsigned char* s = lf_code(exe_base, 16), * c = lf_code(exe_base, 192);
  if (!s || !c || !in_reach(exe_base + TAC_SORT_AT + 5, s) || !in_reach(exe_base + TAC_SITE + 5, c)) return 3;
  jmp_abs(s, 0, (uint64_t)(uintptr_t)tac_sorted);
  tac_cave(c, exe_base + TAC_LOOP, exe_base + TAC_EMPTY);
  FlushInstructionCache(GetCurrentProcess(), s, 16);
  FlushInstructionCache(GetCurrentProcess(), c, 192);
  if (!put_call(exe_base + TAC_SORT_AT, s)) return 4;
  if (!put_jmp5(exe_base + TAC_SITE, c, 12)) return 4;
  return 0;
}

/* OPT_PLAYER_LOOP_PREINDEX.  Inside the player loop (loop_wrap above, the calls at 0x140f687df and
 * 0x140eeacff) every player's club score ends in a walk of every regulation (0x141568f1d ..
 * 0x141569056 of 0x141568d00):
 *     for i < COUNT (re-read each round):  rec = i < CAP ? REGS + i * 0x314 : the blank record
 *       id 0xffff -> next; kind (dword +0x84) 1 with no parent (word +0x76 = 0xffff), or 5, else next
 *       obj = 0x14157c6a0(id); none -> next
 *       the qwords 0x140fc1340(obj, &0) gives (a vector, freed after): each one that is the player's
 *       key -- the same high dword and low word, or for a key whose high dword is 0, any qword whose
 *       high dword is 0 -- adds 10 to the score
 * The answer for a regulation does not depend on the player, and the loop changes no competition
 * (as cached_lookup already relies on), so on the thread holding the loop the first score builds
 * one index of the whole walk -- every qword's count, by its normalised key -- and every score
 * after it is score += 10 x the count of the player's key.  The index is built as the game walks
 * (COUNT, CAP and both bases read from these instructions, as fl26caps leaves them; COUNT records,
 * the blank record past CAP as many times as the game reads it), at most once per loop, and used
 * only on that thread, for that block and that COUNT; any other case, or an index too large for
 * its table, runs the game's walk.  LoadingFix walked min(COUNT, CAP) records and also took the
 * career-creation call at 0x1412697db; that call is not taken here (no proof that nothing there
 * changes the competitions' lists between two players).
 * The site: 15 bytes at 0x141568f1d become a jump to a cave; the walk's code, with the fields
 * fl26caps moves left out, must hash to what FL 2027 1.2 carries, and the lookup's call must be the
 * game's. */
#define PLB_SITE    0x1568f1d           /* mov ebx, r14d ; cmp [rbp + COUNT], ebx ; jbe END */
#define PLB_TOP     0x1568f2c
#define PLB_END     0x1569056           /* mov eax, esi : the score */
#define PLB_LEN     (PLB_END + 2 - PLB_SITE)
#define PLB_RECNT   0x120               /* the COUNT of the round's end (0x14156903b cmp ebx, [rbp + COUNT]): our jump covers the first */
#define PLB_FNV     0x21df654562429fc3ULL
#define PLB_LIST    0x0fc1340
#define PLB_BITS    19
#define PLB_SLOTS   (1u << PLB_BITS)
typedef struct { uint64_t key; uint32_t n10; uint32_t gen; } plb_slot_t;
typedef struct { uint64_t* b; uint64_t* e; uint64_t* cap; } plb_vec_t;
typedef void (*plb_list_t)(uint64_t, uint32_t*, plb_vec_t*);
typedef void (*plb_free_t)(uint32_t*, void*);
static plb_slot_t* g_plb;
static LONG g_plb_built = -1;           /* the loop (g_plb_gen) the index is of; its state below */
static int g_plb_ok;
static uint32_t g_plb_tgen, g_plb_zero, g_plb_used, g_plb_count;
static uint8_t* g_plb_blk;

static inline uint64_t plb_norm(uint64_t k) { return (k >> 32) ? (k & 0xffffffff0000ffffULL) : 0; }
static inline uint32_t plb_hash(uint64_t k) { k ^= k >> 33; k *= 0xff51afd7ed558ccdULL; k ^= k >> 33; return (uint32_t)k & (PLB_SLOTS - 1); }

static int plb_add(uint64_t raw)
{
  uint64_t k = plb_norm(raw);
  if (!k) { g_plb_zero += 10; return 1; }
  for (uint32_t h = plb_hash(k), s = 0; s < PLB_SLOTS; s++, h = (h + 1) & (PLB_SLOTS - 1)) {
    plb_slot_t* e = &g_plb[h];
    if (e->gen != g_plb_tgen) {
      if (++g_plb_used > PLB_SLOTS / 2) return 0;            /* too full to stay fast: the game's walk */
      e->gen = g_plb_tgen; e->key = k; e->n10 = 10; return 1;
    }
    if (e->key == k) { e->n10 += 10; return 1; }
  }
  return 0;
}

static void plb_build(uint8_t* blk)
{
  uint64_t at = g_base + PLB_SITE;
  int32_t dcount = *(int32_t*)(uintptr_t)(at + PLB_RECNT);
  uint32_t cap = *(uint32_t*)(uintptr_t)(g_base + 0x1568f34);
  int32_t dblank = *(int32_t*)(uintptr_t)(g_base + 0x1568f3d), dregs = *(int32_t*)(uintptr_t)(g_base + 0x1568f4f);
  uint32_t count = *(uint32_t*)(blk + dcount);
  fn1_t look = (fn1_t)(uintptr_t)(g_base + LOOKUP_FN);
  plb_list_t list = (plb_list_t)(uintptr_t)(g_base + PLB_LIST);
  plb_free_t give = (plb_free_t)(uintptr_t)(g_base + LOT_FREE);
  if (++g_plb_tgen == 0) { memset(g_plb, 0, sizeof(plb_slot_t) * PLB_SLOTS); g_plb_tgen = 1; }
  g_plb_zero = g_plb_used = 0;
  int ok = 1;
  for (uint32_t i = 0; i < count; i++) {
    uint8_t* r = i < cap ? blk + dregs + (uint64_t)i * REC : blk + dblank;
    uint16_t id = *(uint16_t*)r;
    if (id == 0xffff) continue;
    uint32_t kind = *(uint32_t*)(r + 0x84);
    if (!(kind == 1 ? *(uint16_t*)(r + 0x76) == 0xffff : kind == 5)) continue;
    uint64_t obj = look(id);
    if (!obj) continue;
    g_plb_regs++;
    plb_vec_t v = { 0, 0, 0 };
    uint32_t zero = 0;
    list(obj, &zero, &v);
    for (uint64_t* q = v.b; ok && q && q < v.e; q++) ok = plb_add(*q);
    if (v.b) { uint32_t two = 2; give(&two, v.b); }
  }
  g_plb_ok = ok;
  g_plb_blk = blk;
  g_plb_count = count;
}

/* the cave's question: the score to add, or 0xffffffff for the game's walk (10 x n is never odd) */
static uint32_t plb_score(uint8_t* blk, uint64_t key)
{
  if (g_scope != GetCurrentThreadId() || !g_plb) return 0xffffffffu;
  g_plb_q++;
  LONG gen = g_plb_gen;
  if (g_plb_built != gen) { g_plb_built = gen; plb_build(blk); }
  if (!g_plb_ok || blk != g_plb_blk || *(uint32_t*)(blk + *(int32_t*)(uintptr_t)(g_base + PLB_SITE + PLB_RECNT)) != g_plb_count)
    return 0xffffffffu;
  g_plb_fast++;
  uint64_t k = plb_norm(key);
  if (!k) return g_plb_zero;
  for (uint32_t h = plb_hash(k), s = 0; s < PLB_SLOTS; s++, h = (h + 1) & (PLB_SLOTS - 1)) {
    const plb_slot_t* e = &g_plb[h];
    if (e->gen != g_plb_tgen) return 0;
    if (e->key == k) return e->n10;
  }
  return 0;
}

/* the cave at 0x141568f1d; end: the score's tail (0x141569056), top: the walk's first record */
static int plb_cave(unsigned char* c, uint64_t end, uint64_t top, const unsigned char* site15)
{
  static const unsigned char A[] = {
    0x4d, 0x85, 0xf6,                   /* test r14, r14   (the walk starts at r14d, always 0) */
    0x75, 0x31,                         /* jnz game */
    0x48, 0x89, 0xe9,                   /* mov rcx, rbp */
    0x48, 0x8b, 0x54, 0x24, 0x70,       /* mov rdx, [rsp+70h]  the player's key */
    0x48, 0x83, 0xec, 0x20,             /* sub rsp, 0x20 */
    0x48, 0xb8 };                       /* mov rax, imm64 */
  static const unsigned char B[] = {
    0xff, 0xd0,                         /* call rax */
    0x48, 0x83, 0xc4, 0x20,             /* add rsp, 0x20 */
    0x83, 0xf8, 0xff,                   /* cmp eax, -1 */
    0x74, 0x10,                         /* je game */
    0x01, 0xc6 };                       /* add esi, eax */
  int n = 0;
  memcpy(c + n, A, sizeof A); n += sizeof A;
  *(uint64_t*)(c + n) = (uint64_t)(uintptr_t)plb_score; n += 8;
  memcpy(c + n, B, sizeof B); n += sizeof B;
  n = jmp_abs(c, n, end);               /* 16 bytes past `je`: 2 + 14 */
  /* game: the 15 bytes as they were, the jbe to the tail re-aimed, then on into the walk */
  memcpy(c + n, site15, 9); n += 9;
  c[n++] = 0x0f; c[n++] = 0x86;
  if ((n = rel32_to(c, n, end)) < 0) return -1;
  n = jmp_abs(c, n, top);
  return n;
}

/* 0 done, 2 not the code expected, 3 no page in reach, 4 VirtualProtect */
static int plb_install(uint64_t exe_base)
{
  static const uint32_t MASKS[5] = { 0x05, 0x17, 0x20, 0x32, 0x120 };   /* COUNT, CAP, blank, REGS, COUNT */
  unsigned char* e = (unsigned char*)(uintptr_t)exe_base;
  if (masked_fnv(exe_base + PLB_SITE, PLB_LEN, MASKS, 5) != PLB_FNV || !is_call_to(exe_base + LOOKUP_SITE, exe_base + LOOKUP_FN) ||
      *(int32_t*)(e + PLB_SITE + 5) != *(int32_t*)(e + PLB_SITE + 0x120))
    return 2;
  if (!g_plb && !(g_plb = VirtualAlloc(0, sizeof(plb_slot_t) * PLB_SLOTS, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE))) return 4;
  unsigned char* c = lf_code(exe_base, 96);
  if (!c || !in_reach(exe_base + PLB_SITE + 5, c)) return 3;
  if (plb_cave(c, exe_base + PLB_END, exe_base + PLB_TOP, e + PLB_SITE) < 0) return 3;
  FlushInstructionCache(GetCurrentProcess(), c, 96);
  if (!put_jmp5(exe_base + PLB_SITE, c, 10)) return 4;
  return 0;
}

/* OPT_ML_CREATE_HASH.  While a Master League is created, the function at 0x14126c640 first collects
 * the keys of the clubs' players into a vector of its own ([r12, rdi): its heap, filled before
 * 0x14126e10e, freed after the loop), then for every player of the database (the loop
 * 0x14126e140 .. 0x14126e2fa) walks that vector for the player's key (0x14126e162 .. 0x14126e19b:
 * the same high dword and low word, or for a key whose high dword is 0, any key whose high dword
 * is 0); not in it -> 0x14126e1a1 (the free-agent tests), in it -> 0x14126e2eb (next player).
 * Inside the loop nothing writes r12, rdi or the vector (no call gets its address), and the loop
 * is entered only through 0x14126e123..e140 (the one branch into it is its own back edge,
 * 0x14126e2fa), so the vector is the same for every player of one loop.  The call at 0x14126e123
 * (once before the loop) now first starts a new generation on its thread; the first question of
 * a generation indexes the vector (normalised key -> its first position) on that thread, and every
 * question after it, on that thread, for the same bounds, is one look in the index, with the
 * game's answer: rdx at the first match (or the end), r8d the key's high dword, rax the key.  A
 * new loop, other bounds, another thread, or an index too full: the game's walk.  LoadingFix
 * kept one table for all threads, keyed by the bounds, a date and three of the keys. */
#define MLC_INIT     0x126e123          /* call 0x1414d9a60, once before the loop */
#define MLC_INIT_FN  0x14d9a60
#define MLC_CHECK    0x126e15d          /* mov [rsp+68h], rax .. mov [rsp+68h], rax at 0x14126e1a1 */
#define MLC_CHECK_N  0x49
#define MLC_FNV      0x61a0b6e8ae66b6c2ULL
#define MLC_SITE     0x126e162          /* mov rdx, r12 ; cmp r12, rdi ; je MISS */
#define MLC_LOOP     0x126e16a
#define MLC_MISS     0x126e1a1
#define MLC_FOUND    0x126e2eb          /* inc esi ; mov rcx, [rsp+50h] */
#define MLC_BITS     19
#define MLC_SLOTS    (1u << MLC_BITS)
#define MLC_NONE     0xffffffffu
typedef uint64_t (*fn4_t)(uint64_t, uint64_t, uint64_t, uint64_t);
typedef struct { uint64_t key; uint32_t idx; uint32_t gen; } mlc_slot_t;
typedef struct {
  uint64_t gen, built;                  /* the thread's loop; the loop the index is of */
  const uint64_t* b; const uint64_t* e;
  uint32_t tgen, used, zidx, ok;
  mlc_slot_t* tab;
} mlc_t;
static DWORD g_mlc_tls = TLS_OUT_OF_INDEXES;
static volatile LONG64 g_mlc_q, g_mlc_fast, g_mlc_builds, g_mlc_loops;

static uint64_t mlc_begin(uint64_t a, uint64_t b, uint64_t c, uint64_t d)
{
  mlc_t* m = (mlc_t*)tls_get(g_mlc_tls);
  if (!m) m = (mlc_t*)tls_new(g_mlc_tls, sizeof *m);
  if (m) { m->gen++; InterlockedIncrement64(&g_mlc_loops); }
  return ((fn4_t)(uintptr_t)(g_base + MLC_INIT_FN))(a, b, c, d);
}

static void mlc_build(mlc_t* m, const uint64_t* b, const uint64_t* e)
{
  m->built = m->gen; m->b = b; m->e = e; m->ok = 0;
  if (!m->tab && !(m->tab = big_alloc(sizeof(mlc_slot_t) * MLC_SLOTS))) return;
  if (++m->tgen == 0) { memset(m->tab, 0, sizeof(mlc_slot_t) * MLC_SLOTS); m->tgen = 1; }
  m->used = 0; m->zidx = MLC_NONE;
  InterlockedIncrement64(&g_mlc_builds);
  for (uint32_t i = 0; b + i < e; i++) {
    uint64_t k = plb_norm(b[i]);
    if (!k) { if (m->zidx == MLC_NONE) m->zidx = i; continue; }
    for (uint32_t h = plb_hash(k), s = 0; ; s++, h = (h + 1) & (MLC_SLOTS - 1)) {
      mlc_slot_t* x = &m->tab[h];
      if (x->gen != m->tgen) {
        if (++m->used > MLC_SLOTS / 2 || s == MLC_SLOTS) return;   /* too full: the game's walk */
        x->gen = m->tgen; x->key = k; x->idx = i; break;
      }
      if (x->key == k) break;                                       /* the first one stays */
    }
  }
  m->ok = 1;
}

/* the cave's question: where the game's walk stops (the first match, or e), or 0 for the game's walk */
static const uint64_t* mlc_find(const uint64_t* b, const uint64_t* e, uint64_t key)
{
  mlc_t* m = (mlc_t*)tls_get(g_mlc_tls);
  if (!m || !m->gen) return 0;
  InterlockedIncrement64(&g_mlc_q);
  if (m->built != m->gen || m->b != b || m->e != e) mlc_build(m, b, e);
  if (!m->ok) return 0;
  InterlockedIncrement64(&g_mlc_fast);
  uint64_t k = plb_norm(key);
  if (!k) return m->zidx == MLC_NONE ? e : b + m->zidx;
  for (uint32_t h = plb_hash(k), s = 0; s < MLC_SLOTS; s++, h = (h + 1) & (MLC_SLOTS - 1)) {
    const mlc_slot_t* x = &m->tab[h];
    if (x->gen != m->tgen) return e;
    if (x->key == k) return b + x->idx;
  }
  return e;
}

static int mlc_cave(unsigned char* c, uint64_t miss, uint64_t found, uint64_t loop)
{
  static const unsigned char A[] = {
    0x49, 0x8b, 0xd4,                   /* mov rdx, r12 */
    0x4c, 0x3b, 0xe7,                   /* cmp r12, rdi */
    0x75, 0x0e };                       /* jne +14: past the jump to MISS */
  static const unsigned char B[] = {
    0x51, 0x41, 0x51, 0x41, 0x52, 0x41, 0x53,             /* push rcx, r9, r10, r11 */
    0x48, 0x81, 0xec, 0x80, 0x00, 0x00, 0x00,             /* sub rsp, 0x80 */
    0xf3, 0x0f, 0x7f, 0x44, 0x24, 0x20, 0xf3, 0x0f, 0x7f, 0x4c, 0x24, 0x30, 0xf3, 0x0f, 0x7f, 0x54, 0x24, 0x40,
    0xf3, 0x0f, 0x7f, 0x5c, 0x24, 0x50, 0xf3, 0x0f, 0x7f, 0x64, 0x24, 0x60, 0xf3, 0x0f, 0x7f, 0x6c, 0x24, 0x70,
    0x4c, 0x89, 0xe1,                   /* mov rcx, r12 */
    0x48, 0x89, 0xfa,                   /* mov rdx, rdi */
    0x49, 0x89, 0xc0,                   /* mov r8, rax */
    0x48, 0xb8 };                       /* mov rax, imm64 */
  static const unsigned char C[] = {
    0xff, 0xd0,                         /* call rax */
    0xf3, 0x0f, 0x6f, 0x44, 0x24, 0x20, 0xf3, 0x0f, 0x6f, 0x4c, 0x24, 0x30, 0xf3, 0x0f, 0x6f, 0x54, 0x24, 0x40,
    0xf3, 0x0f, 0x6f, 0x5c, 0x24, 0x50, 0xf3, 0x0f, 0x6f, 0x64, 0x24, 0x60, 0xf3, 0x0f, 0x6f, 0x6c, 0x24, 0x70,
    0x48, 0x81, 0xc4, 0x80, 0x00, 0x00, 0x00,             /* add rsp, 0x80 */
    0x41, 0x5b, 0x41, 0x5a, 0x41, 0x59, 0x59,             /* pop r11, r10, r9, rcx */
    0x44, 0x8b, 0x44, 0x24, 0x6c,       /* mov r8d, [rsp+6ch]  as the walk leaves it */
    0x48, 0x85, 0xc0,                   /* test rax, rax */
    0x74, 0x29,                         /* jz game: past 13 bytes and two jumps of 14 */
    0x48, 0x89, 0xc2,                   /* mov rdx, rax */
    0x48, 0x8b, 0x44, 0x24, 0x68,       /* mov rax, [rsp+68h]  the key */
    0x48, 0x3b, 0xd7,                   /* cmp rdx, rdi */
    0x74, 0x0e };                       /* je MISS (past the jump to FOUND) */
  static const unsigned char G[] = {
    0x48, 0x8b, 0x44, 0x24, 0x68,       /* game: mov rax, [rsp+68h] */
    0x49, 0x8b, 0xd4 };                 /*       mov rdx, r12 */
  int n = 0;
  memcpy(c + n, A, sizeof A); n += sizeof A;
  n = jmp_abs(c, n, miss);
  memcpy(c + n, B, sizeof B); n += sizeof B;
  *(uint64_t*)(c + n) = (uint64_t)(uintptr_t)mlc_find; n += 8;
  memcpy(c + n, C, sizeof C); n += sizeof C;
  n = jmp_abs(c, n, found);
  n = jmp_abs(c, n, miss);
  memcpy(c + n, G, sizeof G); n += sizeof G;
  n = jmp_abs(c, n, loop);
  return n;
}

/* 0 done, 2 not the code expected, 3 no page in reach, 4 VirtualProtect / TLS */
static int mlc_install(uint64_t exe_base)
{
  static const unsigned char FOUND_B[7] = { 0xff, 0xc6, 0x48, 0x8b, 0x4c, 0x24, 0x50 };
  unsigned char* e = (unsigned char*)(uintptr_t)exe_base;
  if (masked_fnv(exe_base + MLC_CHECK, MLC_CHECK_N, 0, 0) != MLC_FNV || memcmp(e + MLC_FOUND, FOUND_B, 7) ||
      !is_call_to(exe_base + MLC_INIT, exe_base + MLC_INIT_FN))
    return 2;
  if (g_mlc_tls == TLS_OUT_OF_INDEXES && (g_mlc_tls = TlsAlloc()) == TLS_OUT_OF_INDEXES) return 4;
  unsigned char* c = lf_code(exe_base, 224);
  unsigned char* s = lf_code(exe_base, 16);
  if (!c || !s || !in_reach(exe_base + MLC_SITE + 5, c) || !in_reach(exe_base + MLC_INIT + 5, s)) return 3;
  int n = mlc_cave(c, exe_base + MLC_MISS, exe_base + MLC_FOUND, exe_base + MLC_LOOP);
  if (n > 224) return 3;
  jmp_abs(s, 0, (uint64_t)(uintptr_t)mlc_begin);
  FlushInstructionCache(GetCurrentProcess(), c, 224);
  FlushInstructionCache(GetCurrentProcess(), s, 16);
  if (!put_call(exe_base + MLC_INIT, s)) return 4;
  if (!put_jmp5(exe_base + MLC_SITE, c, 3)) return 4;
  return 0;
}

/* OPT_ML_CREATE_DUP_HASH.  0x1412646d0(team, &key, &flag), asked while a Master League is created
 * (0x14126dcad, 0x14126e385), says whether the team's player list (records of 0x17c from
 * team+0x30 to team+0x38) already holds the player: a record whose key's high dword, masked as
 * 0x1414bdac0 does (& 0x8fffffff) and, when flag is 0, with bit 18 cleared (0x141e532b0 tests it,
 * 0x141e53280 clears it; the key asked for the same way), equals the player's, and whose word
 * +0x144 equals the word +0x144 of the player's record, 0x1414bb2a0(the block, key).  The game
 * calls those three for every record and the lookup 0x1414bb2a0 (a search of the players) for
 * every record as well, with the same arguments each time.  The three are bit operations (checked
 * here byte for byte), and the lookup only reads; this does the same walk with the bits inline
 * and asks the lookup once, for a list that is not empty (as the game asks at the first record).
 * The answer is the game's for every list.  LoadingFix also kept a table of the list between two
 * calls and added only the records past its old end; that needs every record before it to stay
 * the same between two calls, which is not shown here, so this keeps no table: every call walks
 * the list (no lock needed: nothing is kept). */
#define DUP_FN       0x12646d0
#define DUP_N        0xdd
#define DUP_FNV      0x6d27a1045e040064ULL
#define DUP_MASKID   0x14bdac0          /* and ecx, 0x8fffffff ; mov eax, ecx ; ret */
#define DUP_BIT18    0x1e532b0          /* shr ecx, 18 ; and ecx, 1 ; movzx eax, cl ; ret */
#define DUP_CLR18    0x1e53280          /* btr ecx, 18 ; mov eax, ecx ; ret */
#define DUP_OWNER    0x14b6a60
#define DUP_PLAYER   0x14bb2a0
#define DUP_REC      0x17c
typedef uint64_t (*fn0_t)(void);
typedef uint64_t (*fn2_t)(uint64_t, uint64_t);
static volatile LONG64 g_dup_calls, g_dup_recs;

static uint64_t dup_has(uint8_t* team, const uint64_t* key, const uint8_t* flag)
{
  uint64_t owner = ((fn0_t)(uintptr_t)(g_base + DUP_OWNER))();
  uint64_t blk = *(uint64_t*)(uintptr_t)(owner + 0x48);
  uint32_t mask = *flag ? 0x8fffffffu : 0x8ffbffffu;
  uint32_t want = (uint32_t)(*key >> 32) & mask;
  uint8_t* p = *(uint8_t**)(team + 0x30);
  uint8_t* end = *(uint8_t**)(team + 0x38);
  InterlockedIncrement64(&g_dup_calls);
  if (p == end) return 0;
  const uint8_t* rec = (const uint8_t*)(uintptr_t)((fn2_t)(uintptr_t)(g_base + DUP_PLAYER))(blk, *key);
  uint64_t n = 0;
  for (; p != end; p += DUP_REC, n++)
    if (((uint32_t)(*(uint64_t*)(p + 0x2c) >> 32) & mask) == want && *(uint16_t*)(p + 0x144) == *(const uint16_t*)(rec + 0x144)) {
      InterlockedAdd64(&g_dup_recs, (LONG64)n + 1);
      return 1;
    }
  InterlockedAdd64(&g_dup_recs, (LONG64)n);
  return 0;
}

static int dup_install(uint64_t exe_base)
{
  static const unsigned char MASKID_B[9] = { 0x81, 0xe1, 0xff, 0xff, 0xff, 0x8f, 0x8b, 0xc1, 0xc3 };
  static const unsigned char BIT18_B[10] = { 0xc1, 0xe9, 0x12, 0x83, 0xe1, 0x01, 0x0f, 0xb6, 0xc1, 0xc3 };
  static const unsigned char CLR18_B[7] = { 0x0f, 0xba, 0xf1, 0x12, 0x8b, 0xc1, 0xc3 };
  unsigned char* e = (unsigned char*)(uintptr_t)exe_base;
  if (masked_fnv(exe_base + DUP_FN, DUP_N, 0, 0) != DUP_FNV || memcmp(e + DUP_MASKID, MASKID_B, 9) ||
      memcmp(e + DUP_BIT18, BIT18_B, 10) || memcmp(e + DUP_CLR18, CLR18_B, 7))
    return 2;
  unsigned char* s = lf_code(exe_base, 16);
  if (!s || !in_reach(exe_base + DUP_FN + 5, s)) return 3;
  jmp_abs(s, 0, (uint64_t)(uintptr_t)dup_has);
  FlushInstructionCache(GetCurrentProcess(), s, 16);
  if (!put_jmp5(exe_base + DUP_FN, s, 0)) return 4;
  return 0;
}

/* REG_O1 (LoadingFix's OPT_REG_O1_GLOBAL, the three walks it took besides the ones reg_of, kind_of
 * and word80_of above already answer).  Each asks only "is the id among the first COUNT records of
 * the regulation array" (COUNT, not CAP: the game walks COUNT records and so does this):
 *   0x14151d190 has_reg(id) -> al          (42 callers, each tests al only): its entry jumps here;
 *   0x1414cb660, the walk 0x1414cb6f0 .. 0x1414cb72c for word [vector + i * 0x108]: found ->
 *     0x1414cb731 (rbx = i * 0x108, r11 = the element, as the walk leaves them), else 0x1414cb7c6
 *     (r9 kept: it is read there);
 *   0x1414cac20, the walk 0x1414cacf4 .. 0x1414cad2b for word [rsp+60h]: found -> 0x1414cad30
 *     (r9d = that word, as the walk leaves it), else 0x1414caf52.
 * The answer: the index reg_of keeps, when it has the id at a record below COUNT that still carries
 * it (a yes is then certain); otherwise the game's walk, here (a yes found so is kept in the index,
 * as reg_of does).  The array is the one 0x1414bb000 reads (the same REGS and COUNT fields, read
 * live from each walk's instructions, as fl26caps leaves them), or the index is not used at all.
 * Each function's bytes, with only those two fields left out, must hash to what FL 2027 1.2 carries.
 * LoadingFix also replaced 27 other getters; those are not taken. */
#define HR_FN       0x151d190
#define HR_N        0x48
#define HR_FNV      0x53c35d632fd4e49cULL
#define HR_COUNT    0x151d1a4           /* mov r8d, [rax + COUNT] : 44 8b 80 disp32 */
#define HR_REGS     0x151d1b0           /* add rax, REGS          : 48 05 imm32 */
#define CB_FN       0x14cb660
#define CB_N        0x1c3
#define CB_FNV      0x8f8913097593bbb7ULL
#define CB_SITE     0x14cb6f0           /* xor eax, eax ; mov r8d, [rsi + COUNT] */
#define CB_COUNT    0x14cb6f2
#define CB_REGS     0x14cb71a           /* cmp word [rdx + rsi + REGS], r10w : 66 44 39 94 32 disp32 */
#define CB_FOUND    0x14cb731
#define CB_SKIP     0x14cb7c6
#define CA_FN       0x14cac20
#define CA_N        0x3c8
#define CA_FNV      0xfac74f2cab590806ULL
#define CA_SITE     0x14cacf4           /* xor edx, edx ; mov r8d, [r15 + COUNT] */
#define CA_COUNT    0x14cacf6
#define CA_REGS     0x14cad19           /* cmp word [rcx + r15 + REGS], r9w : 66 46 39 8c 39 disp32 */
#define CA_FOUND    0x14cad30
#define CA_SKIP     0x14caf52
static volatile LONG64 g_rin_calls, g_rin_hits;
/* the two fields of each walk, read when it is written over (our jump covers the count's instruction) */
static int32_t g_hr_regs, g_hr_count, g_cb_regs, g_cb_count, g_ca_regs, g_ca_count;

static uint64_t reg_in(uint8_t* base, uint64_t idq, int32_t dregs, int32_t dcount)
{
  uint16_t id = (uint16_t)idq;
  uint8_t* regs = base + dregs;
  uint32_t count = *(uint32_t*)(base + dcount);
  int same = g_reg_game && dregs == *(int32_t*)(uintptr_t)(g_base + REG_REGS + 3) && dcount == *(int32_t*)(uintptr_t)(g_base + REG_COUNT + 2) && id != 0xffff;
  InterlockedIncrement64(&g_rin_calls);
  if (same && rix_hit(base, regs, count, count, id)) { InterlockedIncrement64(&g_rin_hits); return 1; }
  for (uint32_t i = 0; i < count; i++) {
    uint8_t* r = regs + (uint64_t)i * REC;
    if (*(uint16_t*)r == id) { if (same) rix_keep(base, regs, count, id, r); return 1; }
  }
  return 0;
}

static uint64_t has_reg_of(uint64_t idq)
{
  uint8_t* base = *(uint8_t**)((uint8_t*)((void* (*)(void))(uintptr_t)(g_base + LOT_MGR))() + 0x48);
  return reg_in(base, idq, g_hr_regs, g_hr_count);
}
/* 0x1414cb660 asks the walk once for every phase row (2606 in the fused world), and an id that is
   not among the regulations -- the group replicas' rows -- walked all COUNT records each time.  The
   array cannot change inside one call (the loop only reads it and fills its own vector), so at row 0
   the ids present are put in a bitmap and the other rows of that call read it (09.12.2026). */
static uint8_t g_cbm[8192];
static uint8_t* g_cbm_base;
static uint32_t g_cbm_count;
static DWORD g_cbm_tid;
static volatile LONG g_cbm_lock;
static volatile LONG64 g_cbm_builds, g_cbm_hits;
static uint64_t cb_in(uint8_t* base, uint64_t idq, uint64_t row)
{
  uint16_t id = (uint16_t)idq;
  uint8_t* regs = base + g_cb_regs;
  uint32_t count = *(uint32_t*)(base + g_cb_count);
  DWORD tid = GetCurrentThreadId();
  if (row == 0 && InterlockedCompareExchange(&g_cbm_lock, 1, 0) == 0) {
    memset(g_cbm, 0, sizeof g_cbm);
    for (uint32_t i = 0; i < count; i++) {
      uint16_t v = *(uint16_t*)(regs + (uint64_t)i * REC);
      g_cbm[v >> 3] |= (uint8_t)(1u << (v & 7));
    }
    g_cbm_base = base; g_cbm_count = count; g_cbm_tid = tid;
    InterlockedIncrement64(&g_cbm_builds);
    InterlockedExchange(&g_cbm_lock, 0);
  }
  if (row != 0 && !g_cbm_lock && g_cbm_tid == tid && g_cbm_base == base && g_cbm_count == count) {
    InterlockedIncrement64(&g_cbm_hits);
    return (g_cbm[id >> 3] >> (id & 7)) & 1;
  }
  return reg_in(base, idq, g_cb_regs, g_cb_count);
}
static uint64_t ca_in(uint8_t* base, uint64_t idq)
{
  return reg_in(base, idq, g_ca_regs, g_ca_count);
}

/* 0 done (all three), 2 not the bytes expected (that one left alone), 3 no page, 4 VirtualProtect;
   *done gets a bit for each one written */
static int ro1_install(uint64_t exe_base, int* done)
{
  static const uint32_t HR_M[2] = { 0x17, 0x22 }, CB_M[2] = { 0x95, 0xbf }, CA_M[2] = { 0xd9, 0xfe };
  int bad = 0;
  *done = 0;
  if (masked_fnv(exe_base + HR_FN, HR_N, HR_M, 2) == HR_FNV) {
    unsigned char* s = lf_code(exe_base, 16);
    if (!s || !in_reach(exe_base + HR_FN + 5, s)) return 3;
    g_hr_regs = *(int32_t*)(uintptr_t)(exe_base + HR_REGS + 2); g_hr_count = *(int32_t*)(uintptr_t)(exe_base + HR_COUNT + 3);
    jmp_abs(s, 0, (uint64_t)(uintptr_t)has_reg_of);
    FlushInstructionCache(GetCurrentProcess(), s, 16);
    if (!put_jmp5(exe_base + HR_FN, s, 1)) return 4;
    *done |= 1;
  } else bad = 1;
  if (masked_fnv(exe_base + CB_FN, CB_N, CB_M, 2) == CB_FNV) {
    static const unsigned char A[] = {
      0x48, 0x69, 0xd9, 0x08, 0x01, 0x00, 0x00,     /* imul rbx, rcx, 0x108 */
      0x4e, 0x8d, 0x1c, 0x0b,                       /* lea r11, [rbx + r9] */
      0x41, 0x51, 0x41, 0x53,                       /* push r9 ; push r11 */
      0x48, 0x83, 0xec, 0x20,                       /* sub rsp, 0x20 */
      0x49, 0x89, 0xc8,                             /* mov r8, rcx   (the row) */
      0x48, 0x89, 0xf1,                             /* mov rcx, rsi  (the base) */
      0x41, 0x0f, 0xb7, 0x13,                       /* movzx edx, word [r11] */
      0x48, 0xb8 };                                 /* mov rax, imm64 */
    static const unsigned char B[] = {
      0xff, 0xd0,                                   /* call rax */
      0x48, 0x83, 0xc4, 0x20,                       /* add rsp, 0x20 */
      0x41, 0x5b, 0x41, 0x59,                       /* pop r11 ; pop r9 */
      0x85, 0xc0,                                   /* test eax, eax */
      0x74, 0x0e };                                 /* jz past the jump to FOUND */
    unsigned char* c = lf_code(exe_base, 96);
    if (!c || !in_reach(exe_base + CB_SITE + 5, c)) return 3;
    g_cb_regs = *(int32_t*)(uintptr_t)(exe_base + CB_REGS + 5); g_cb_count = *(int32_t*)(uintptr_t)(exe_base + CB_COUNT + 3);
    int n = 0;
    memcpy(c, A, sizeof A); n += sizeof A;
    *(uint64_t*)(c + n) = (uint64_t)(uintptr_t)cb_in; n += 8;
    memcpy(c + n, B, sizeof B); n += sizeof B;
    n = jmp_abs(c, n, exe_base + CB_FOUND);
    n = jmp_abs(c, n, exe_base + CB_SKIP);
    FlushInstructionCache(GetCurrentProcess(), c, 96);
    if (!put_jmp5(exe_base + CB_SITE, c, 4)) return 4;
    *done |= 2;
  } else bad = 1;
  if (masked_fnv(exe_base + CA_FN, CA_N, CA_M, 2) == CA_FNV) {
    static const unsigned char A[] = {
      0x44, 0x0f, 0xb7, 0x4c, 0x24, 0x60,           /* movzx r9d, word [rsp+60h]  as the walk sets it */
      0x41, 0x51,                                   /* push r9 */
      0x48, 0x83, 0xec, 0x28,                       /* sub rsp, 0x28 */
      0x4c, 0x89, 0xf9,                             /* mov rcx, r15  (the base) */
      0x44, 0x89, 0xca,                             /* mov edx, r9d */
      0x48, 0xb8 };                                 /* mov rax, imm64 */
    static const unsigned char B[] = {
      0xff, 0xd0,                                   /* call rax */
      0x48, 0x83, 0xc4, 0x28,                       /* add rsp, 0x28 */
      0x41, 0x59,                                   /* pop r9 */
      0x85, 0xc0,                                   /* test eax, eax */
      0x74, 0x0e };                                 /* jz past the jump to FOUND */
    unsigned char* c = lf_code(exe_base, 80);
    if (!c || !in_reach(exe_base + CA_SITE + 5, c)) return 3;
    g_ca_regs = *(int32_t*)(uintptr_t)(exe_base + CA_REGS + 5); g_ca_count = *(int32_t*)(uintptr_t)(exe_base + CA_COUNT + 3);
    int n = 0;
    memcpy(c, A, sizeof A); n += sizeof A;
    *(uint64_t*)(c + n) = (uint64_t)(uintptr_t)ca_in; n += 8;
    memcpy(c + n, B, sizeof B); n += sizeof B;
    n = jmp_abs(c, n, exe_base + CA_FOUND);
    n = jmp_abs(c, n, exe_base + CA_SKIP);
    FlushInstructionCache(GetCurrentProcess(), c, 80);
    if (!put_jmp5(exe_base + CA_SITE, c, 4)) return 4;
    *done |= 4;
  } else bad = 1;
  return bad ? 2 : 0;
}

/* OPT_REGION_SLOT_CACHE (FL27, 09.12.2026).  On the loading screen the loop at 0x1414f7530 asks
 * 0x1414cb030(int* key) once for every entry of its list, with a key of one byte: "the slot of the
 * first competition whose regulation has this key at +0x80", 0x7b when none.  Each call copies the
 * whole phase table (0x1414fdde0, 2606 rows of 0x108 in the fused world) and walks it against the
 * regulations: in fl26watch.log (09.12.) about 40 s of the load, all inside it.  The answer depends
 * only on the phase rows' id and slot (+0, +4) and the regulations' id and +0x80, so it is kept per
 * key.  A signature of exactly those fields is taken again on another thread or after 1 ms, and the
 * kept answers go when it changes; every 64th answer from the cache is asked of the game as well,
 * and one difference turns the cache off for good. */
#define RS_FN      0x14cb030
#define RS_N       0x2a1
#define RS_FNV     0x1f918d830eb4ff45ULL       /* bytes 0xc0..0xc9 left out: fl26slots250 puts a jump there */
#define RS_GUARD   0xc0
#define RS_PHASES  0x14fde07            /* lea r14, [rip + phase table] : 4c 8d 35 rel32 */
#define RS_PCOUNT  0x14fde1b            /* mov r12d, count               : 41 bc imm32 */
typedef int32_t (*rs_fn_t)(int32_t*);
static rs_fn_t g_rs_game;
static uint64_t g_rs_sig;
static int64_t g_rs_at, g_rs_tick;
static DWORD g_rs_tid;
static int32_t g_rs_val[65536];
static uint8_t g_rs_has[65536];
static volatile LONG g_rs_lock, g_rs_off;
static volatile LONG64 g_rs_calls, g_rs_hits, g_rs_checks, g_rs_flush, g_rs_said;

static uint64_t rs_sig(void)
{
  uint64_t h = 0xcbf29ce484222325ULL;
#define RS_MIX(v) do { h ^= (uint64_t)(v); h *= 0x100000001b3ULL; } while (0)
  const uint8_t* lea = (const uint8_t*)(uintptr_t)(g_base + RS_PHASES);
  const uint8_t* rows = lea + 7 + *(const int32_t*)(lea + 3);
  uint32_t pn = *(const uint32_t*)(uintptr_t)(g_base + RS_PCOUNT + 2);
  RS_MIX((uintptr_t)rows); RS_MIX(pn);
  for (uint32_t i = 0; i < pn; i++) {
    const uint8_t* r = rows + (uint64_t)i * 0x108;
    RS_MIX(*(const uint16_t*)r); RS_MIX(*(const uint32_t*)(r + 4));
  }
  uint8_t* base = *(uint8_t**)((uint8_t*)((void* (*)(void))(uintptr_t)(g_base + LOT_MGR))() + 0x48);
  int32_t dregs = g_cb_regs ? g_cb_regs : *(int32_t*)(uintptr_t)(g_base + CB_REGS + 5);
  int32_t dcount = g_cb_count ? g_cb_count : *(int32_t*)(uintptr_t)(g_base + CB_COUNT + 3);
  const uint8_t* regs = base + dregs;
  uint32_t count = *(const uint32_t*)(base + dcount);
  RS_MIX((uintptr_t)regs); RS_MIX(count);
  for (uint32_t i = 0; i < count; i++) {
    const uint8_t* r = regs + (uint64_t)i * REC;
    RS_MIX(*(const uint16_t*)r); RS_MIX(*(const uint32_t*)(r + 0x80));
  }
#undef RS_MIX
  return h;
}

static void rs_stats(void)
{
  LONG64 n = g_rs_calls, said = g_rs_said;
  if (n < said + (said < 10000 ? 1000 : 200000)) return;
  if (InterlockedCompareExchange64(&g_rs_said, n, said) != said) return;
  char b[200];
  snprintf(b, sizeof b, "region slot: %lld questions, %lld from the cache, %lld checked against the game, the tables changed %lld times%s",
           (long long)g_rs_calls, (long long)g_rs_hits, (long long)g_rs_checks, (long long)g_rs_flush, g_rs_off ? " -- CACHE OFF (a difference)" : "");
  filelog(b);
}

static int32_t rs_cached(int32_t* key)
{
  InterlockedIncrement64(&g_rs_calls);
  uint32_t k = (uint32_t)*key;
  if (k > 65535 || g_rs_off || InterlockedCompareExchange(&g_rs_lock, 1, 0) != 0) return g_rs_game(key);
  LARGE_INTEGER now;
  QueryPerformanceCounter(&now);
  DWORD tid = GetCurrentThreadId();
  if (tid != g_rs_tid || now.QuadPart - g_rs_at >= g_rs_tick) {
    uint64_t s = rs_sig();
    if (s != g_rs_sig || tid != g_rs_tid) { memset(g_rs_has, 0, sizeof g_rs_has); g_rs_sig = s; g_rs_tid = tid; InterlockedIncrement64(&g_rs_flush); }
    g_rs_at = now.QuadPart;
  }
  int has = g_rs_has[k];
  int32_t v = g_rs_val[k];
  InterlockedExchange(&g_rs_lock, 0);
  if (has) {
    LONG64 hits = InterlockedIncrement64(&g_rs_hits);
    if (!(hits & 63)) {
      InterlockedIncrement64(&g_rs_checks);
      int32_t w = g_rs_game(key);
      if (w != v) {
        InterlockedExchange(&g_rs_off, 1);
        char b[160];
        snprintf(b, sizeof b, "region slot: key %u kept %d, the game says %d -- the cache is off from now on", k, v, w);
        filelog(b);
        return w;
      }
    }
    rs_stats();
    return v;
  }
  v = g_rs_game(key);
  if (InterlockedCompareExchange(&g_rs_lock, 1, 0) == 0) {
    if (g_rs_tid == tid) { g_rs_val[k] = v; g_rs_has[k] = 1; }
    InterlockedExchange(&g_rs_lock, 0);
  }
  rs_stats();
  return v;
}

/* 0 done, 2 not the code expected, 3 no page, 4 VirtualProtect */
static int rs_install(uint64_t exe_base)
{
  static const unsigned char E[8] = { 0x48, 0x8b, 0xc4, 0x55, 0x41, 0x56, 0x41, 0x57 };
  static const unsigned char P[3] = { 0x4c, 0x8d, 0x35 }, C[2] = { 0x41, 0xbc };
  static const unsigned char G0[10] = { 0x41, 0x83, 0xf8, 0x7b, 0x0f, 0x8d, 0x3e, 0x01, 0x00, 0x00 };
  static const uint32_t M[3] = { RS_GUARD, RS_GUARD + 4, RS_GUARD + 6 };
  const unsigned char* g = (const unsigned char*)(uintptr_t)(exe_base + RS_FN + RS_GUARD);
  if (memcmp(g, G0, 10) && (g[0] != 0xe9 || memcmp(g + 5, "\x90\x90\x90\x90\x90", 5)))
    return 2;
  if (masked_fnv(exe_base + RS_FN, RS_N, M, 3) != RS_FNV ||
      memcmp((void*)(uintptr_t)(exe_base + RS_PHASES), P, 3) || memcmp((void*)(uintptr_t)(exe_base + RS_PCOUNT), C, 2))
    return 2;
  LARGE_INTEGER f;
  QueryPerformanceFrequency(&f);
  g_rs_tick = f.QuadPart / 1000;
  unsigned char* s = lf_code(exe_base, 48);
  if (!s || !in_reach(exe_base + RS_FN + 5, s + 32)) return 3;
  memcpy(s, E, sizeof E);
  jmp_abs(s, sizeof E, exe_base + RS_FN + sizeof E);
  jmp_abs(s + 32, 0, (uint64_t)(uintptr_t)rs_cached);
  FlushInstructionCache(GetCurrentProcess(), s, 48);
  g_rs_game = (rs_fn_t)(uintptr_t)s;
  if (!put_jmp5(exe_base + RS_FN, s + 32, 3)) return 4;
  return 0;
}

/* OVR_CACHE (LoadingFix's OPT_OVR_CACHE): 0x1414e2120 (player, u32* position, int form) -> the
 * player's rating at that position, 17 callers.  What it reads, from its code (FL 2027 1.2):
 *   - the "none" player key {u16 at 0x14351ae30, u32 at 0x14351ae34} and the player's key at +0x2c:
 *     the none player is 0x46 without the rest (our wrapper sends that case to the game's code:
 *     LoadingFix reads the u16 at 0x14351ae2e, two bytes off);
 *   - through the getter 0x1414c66c0, field 0x0c and the 39 fields of the table at 0x14297bd10:
 *     bits of the player's bytes 3 .. 0x23 only (each case checked: +3 & 0x7f, the dwords at +4,
 *     +8, +0xc, +0x10, +0x14, +0x18, bits 25..31 of +0x1c, bits 0..21 of +0x20);
 *   - *position (32 bits), form (32 bits; 0..4 index a 5-float table, other values none);
 *   - read-only tables of .rdata (0x14297bd10, 0x14297be50, 0x142588200, 0x142b47ad0 .. 0x142b482c0)
 *     and code: 0x1414e2060, 0x141e5b480, 0x141e5b540.
 * It writes nothing but its stack.  So the answer is a function of those bits, position and form:
 * kept here by exactly those (all compared, not a hash of them), for form 0 .. 255.  All the code
 * and tables named above must have FL 2027 1.2's bytes; the getter's first 9 bytes are the game's
 * or fl26nullguard5's jump (to its null check, then the same bounds check and back), nothing else. */
#define OVR_FN      0x14e2120
#define OVR_SLOTS   (1u << 17)
#define OVR_STRIPES 256u
typedef struct { uint64_t w0, w1, w2, w3; uint32_t pos; uint8_t form, val, used, pad; } ovr_slot_t;
static ovr_slot_t* g_ovr;
static SRWLOCK g_ovr_lock[OVR_STRIPES];
typedef uint64_t (*ovr_fn_t)(const uint8_t*, const uint32_t*, int);
static ovr_fn_t g_ovr_game;
static volatile LONG64 g_ovr_calls, g_ovr_hits;

static uint64_t ovr_of(const uint8_t* p, const uint32_t* pos, int form)
{
  if (!p || !pos || (uint32_t)form > 0xff) return g_ovr_game(p, pos, form);
  uint64_t key = *(const uint64_t*)(p + 0x2c);
  uint32_t nhi = *(const uint32_t*)(uintptr_t)(g_base + 0x351ae34);
  if (nhi == 0 ? (uint32_t)(key >> 32) == 0 : ((uint16_t)key == *(const uint16_t*)(uintptr_t)(g_base + 0x351ae30) && (uint32_t)(key >> 32) == nhi))
    return g_ovr_game(p, pos, form);                              /* the none player: the game's code */
  ovr_slot_t k;
  k.w0 = *(const uint64_t*)(p + 0x04);
  k.w1 = *(const uint64_t*)(p + 0x0c);
  k.w2 = *(const uint64_t*)(p + 0x14);
  k.w3 = (uint64_t)(p[3] & 0x7f) | ((uint64_t)(*(const uint32_t*)(p + 0x1c) >> 25) << 8) | ((uint64_t)(*(const uint32_t*)(p + 0x20) & 0x3fffff) << 16);
  k.pos = *pos;
  k.form = (uint8_t)form;
  uint64_t h = k.w0 * 0x9e3779b97f4a7c15ULL ^ k.w1 * 0xbf58476d1ce4e5b9ULL ^ k.w2 * 0x94d049bb133111ebULL ^
               (k.w3 ^ ((uint64_t)k.pos << 40) ^ ((uint64_t)k.form << 32)) * 0xd6e8feb86659fd93ULL;
  h ^= h >> 29;
  uint32_t i = (uint32_t)h & (OVR_SLOTS - 1);
  SRWLOCK* l = &g_ovr_lock[i & (OVR_STRIPES - 1)];
  ovr_slot_t* s = &g_ovr[i];
  InterlockedIncrement64(&g_ovr_calls);
  AcquireSRWLockShared(l);
  int hit = s->used && s->w0 == k.w0 && s->w1 == k.w1 && s->w2 == k.w2 && s->w3 == k.w3 && s->pos == k.pos && s->form == k.form;
  uint8_t v = s->val;
  ReleaseSRWLockShared(l);
  if (hit) { InterlockedIncrement64(&g_ovr_hits); return v; }
  uint64_t r = g_ovr_game(p, pos, form);
  if (r <= 0xff) {                                                /* as the game returns it: one byte, zero-extended */
    k.val = (uint8_t)r; k.used = 1; k.pad = 0;
    AcquireSRWLockExclusive(l);
    *s = k;
    ReleaseSRWLockExclusive(l);
  }
  return r;
}

/* 0 done, 2 not the bytes expected, 3 no page / no memory, 4 VirtualProtect */
static int ovr_install(uint64_t exe_base)
{
  static const struct { uint32_t va, n; uint64_t fnv; } R[] = {
    { 0x14e2120, 0x238, 0x4c746ce9a5abb86dULL },   /* 0x1414e2120 itself */
    { 0x14e2060, 0x0b4, 0xfc8962611f562c93ULL },   /* the position's group, and its jump table */
    { 0x14c66c9, 0x7c3, 0x07eb23f4a1a8035aULL },   /* the getter past its first 9 bytes, and its jump table */
    { 0x1e5b480, 0x326, 0x1df883bf7d81e404ULL },   /* the rating of the fields at a group, and 0x141e5b480 */
    { 0x297bd10, 0x138, 0x9eea70104bfacf0fULL },   /* the 39 (field, slot) */
    { 0x297be50, 0x010, 0x2e2bd87b8c0e919bULL },   /* the form table */
    { 0x2588200, 0x004, 0x848a69dce2401057ULL },
    { 0x2b47ad0, 0x7f0, 0x0aaec96092ff5f07ULL } }; /* the formula's tables */
  for (size_t k = 0; k < sizeof R / sizeof R[0]; k++)
    if (masked_fnv(exe_base + R[k].va, R[k].n, 0, 0) != R[k].fnv) return 2;
  static const unsigned char G0[9] = { 0x83, 0xfa, 0x6b, 0x0f, 0x87, 0x0f, 0x06, 0x00, 0x00 };
  const unsigned char* g = (const unsigned char*)(uintptr_t)(exe_base + 0x14c66c0);
  if (memcmp(g, G0, 9) != 0) {
    /* fl26nullguard5: jmp T; 4 nop.  T: test rcx, rcx; je 0x1414c6cd8; cmp edx, 0x6b; ja 0x1414c6cd8; jmp 0x1414c66c9 */
    static const unsigned char NG[] = { 0x48, 0x85, 0xc9, 0x0f, 0x84 };
    if (g[0] != 0xe9 || memcmp(g + 5, "\x90\x90\x90\x90", 4) != 0) return 2;
    const unsigned char* t = g + 5 + *(const int32_t*)(g + 1);
#define REL_AT(q) ((uint64_t)(uintptr_t)(q) + 4 + (int64_t)*(const int32_t*)(q))
    if (memcmp(t, NG, 5) != 0 || REL_AT(t + 5) != exe_base + 0x14c6cd8 ||
        memcmp(t + 9, "\x83\xfa\x6b\x0f\x87", 5) != 0 || REL_AT(t + 14) != exe_base + 0x14c6cd8 ||
        t[18] != 0xe9 || REL_AT(t + 19) != exe_base + 0x14c66c9) return 2;
#undef REL_AT
  }
  if (!g_ovr) {
    g_ovr = (ovr_slot_t*)VirtualAlloc(0, (size_t)OVR_SLOTS * sizeof(ovr_slot_t), MEM_RESERVE | MEM_COMMIT, PAGE_READWRITE);
    if (!g_ovr) return 3;
    for (unsigned k = 0; k < OVR_STRIPES; k++) InitializeSRWLock(&g_ovr_lock[k]);
  }
  unsigned char* c = lf_code(exe_base, 48);
  if (!c || !in_reach(exe_base + OVR_FN + 5, c)) return 3;
  memcpy(c, (const void*)(uintptr_t)(exe_base + OVR_FN), 6);    /* push rbp ; push r12 ; push r14 */
  jmp_abs(c, 6, exe_base + OVR_FN + 6);                         /* the game's code, past them */
  jmp_abs(c, 32, (uint64_t)(uintptr_t)ovr_of);
  FlushInstructionCache(GetCurrentProcess(), c, 48);
  g_ovr_game = (ovr_fn_t)(uintptr_t)c;
  if (!put_jmp5(exe_base + OVR_FN, c + 32, 1)) return 4;
  return 0;
}

static const char* lf_why(int r)
{
  return r == 2 ? "not the bytes expected" : r == 3 ? "no page in reach" : r == 5 ? "another part it needs is off" : "the page could not be written";
}

static void lf_install(uint64_t exe_base)
{
  if (g_opts & OPT_DB_NOSLEEP) {
    int r = nosleep_install(exe_base);
    if (r == 0) logf("fl26compcache: OPT_DB_NOSLEEP: the two Sleep(1) of the record loops (0x1414f6213, 0x1414f6494) taken out (LoadingFix)");
    else logf("fl26compcache: OPT_DB_NOSLEEP left as the game has it (%s)", lf_why(r));
  }
  if (g_opts & OPT_TACTICS_BSEARCH) {
    int r = tac_install(exe_base);
    if (r == 0) logf("fl26compcache: OPT_TACTICS_BSEARCH: the walk at 0x1414f672b searches the sorted vector, its order checked after the game's sort (LoadingFix)");
    else logf("fl26compcache: OPT_TACTICS_BSEARCH left as the game has it (%s)", lf_why(r));
  }
  if (g_opts & OPT_ML_CREATE_HASH) {
    int r = mlc_install(exe_base);
    if (r == 0) logf("fl26compcache: OPT_ML_CREATE_HASH: a new Master League looks its players up in one index of the clubs' players (0x14126e162, LoadingFix)");
    else logf("fl26compcache: OPT_ML_CREATE_HASH left as the game has it (%s)", lf_why(r));
  }
  if (g_opts & OPT_ML_CREATE_DUP_HASH) {
    int r = dup_install(exe_base);
    if (r == 0) logf("fl26compcache: OPT_ML_CREATE_DUP_HASH: 0x1412646d0 walks a team's list without three calls a record (LoadingFix)");
    else logf("fl26compcache: OPT_ML_CREATE_DUP_HASH left as the game has it (%s)", lf_why(r));
  }
  if (g_opts & OPT_REG_O1) {
    int done = 0, r = ro1_install(exe_base, &done);
    static const char* WHAT[3] = { "has_reg 0x14151d190", "the walk in 0x1414cb660", "the walk in 0x1414cac20" };
    for (int k = 0; k < 3; k++)
      if (done & (1 << k)) logf("fl26compcache: OPT_REG_O1: %s asks the regulation index first (LoadingFix)", WHAT[k]);
      else logf("fl26compcache: OPT_REG_O1: %s left as the game has it (%s)", WHAT[k], lf_why(r == 0 ? 2 : r));
  }
  if (g_opts & OPT_REGION_SLOT_CACHE) {
    int r = rs_install(exe_base);
    if (r == 0) logf("fl26compcache: OPT_REGION_SLOT_CACHE: 0x1414cb030 keeps the slot of each region key while the tables stay the same");
    else logf("fl26compcache: OPT_REGION_SLOT_CACHE left as the game has it (%s)", lf_why(r));
  }
  if (g_opts & OPT_OVR_CACHE) {
    int r = ovr_install(exe_base);
    if (r == 0) logf("fl26compcache: OPT_OVR_CACHE: 0x1414e2120 keeps each rating by all it reads (LoadingFix)");
    else logf("fl26compcache: OPT_OVR_CACHE left as the game has it (%s)", lf_why(r));
  }
}

/* 0 ok; 2 a site is not the one expected (nothing patched); 3 no page in reach; 4 VirtualProtect */
__declspec(dllexport) int fl26_compcache_install(uint64_t exe_base);
__declspec(dllexport) int fl26_compcache_install(uint64_t exe_base)
{
  g_base = exe_base;
  {
    HMODULE me = 0;
    GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS | GET_MODULE_HANDLE_EX_FLAG_UNCHANGED_REFCOUNT,
                       (LPCSTR)(uintptr_t)fl26_compcache_install, &me);
    DWORD k = me ? GetModuleFileNameA(me, g_file, MAX_PATH - 32) : 0;
    char* dot = k ? strrchr(g_file, '.') : 0;
    if (dot) strcpy(dot, ".log"); else g_file[0] = 0;
  }
  opts_read();
  lf_install(exe_base);
  if (!is_call_to(exe_base + LOOP_SITE, exe_base + LOOP_FN) ||
      !is_call_to(exe_base + LOOKUP_SITE, exe_base + LOOKUP_FN)) {
    logf("fl26compcache: 0x%llx / 0x%llx are not the calls expected -- nothing patched",
         (unsigned long long)(0x140000000ULL + LOOP_SITE), (unsigned long long)(0x140000000ULL + LOOKUP_SITE));
    return 2;
  }
  if (g_opts & OPT_PLAYER_LOOP_PREINDEX) {                /* before our own call at 0x141568f86 */
    int r = plb_install(exe_base);
    if (r == 0) logf("fl26compcache: OPT_PLAYER_LOOP_PREINDEX: in the player loop a club's score comes from one index of the competitions' lists (LoadingFix)");
    else logf("fl26compcache: OPT_PLAYER_LOOP_PREINDEX left as the game has it (%s)", lf_why(r));
  }
  unsigned char* t = near_alloc(exe_base);
  if (!t) return 3;
  memset(t, 0xcc, 0x1000);
  int n = jmp_abs(t, 0, (uint64_t)(uintptr_t)loop_wrap);
  unsigned char* s2 = t + 16;
  jmp_abs(s2, 0, (uint64_t)(uintptr_t)cached_lookup);
  (void)n;
  FlushInstructionCache(GetCurrentProcess(), t, 0x1000);
  if (!put_call(exe_base + LOOKUP_SITE, s2)) return 4;
  if (!put_call(exe_base + LOOP_SITE, t)) return 4;
  if (is_call_to(exe_base + LOOP_SITE2, exe_base + LOOP_FN)) {
    if (!put_call(exe_base + LOOP_SITE2, t)) return 4;
    logf("fl26compcache: the same for the loop's call while a career is created");
  }
  logf("fl26compcache: the per-player competition scan reuses each competition's lookup (2 calls redirected)");
  int lr = lot_install(exe_base, t + 32);
  if (lr == 0) logf("fl26compcache: the league of a team is found in one pass over the regulations");
  else logf("fl26compcache: the league of a team left as the game has it (%s)",
            lr == 2 ? "0x141543510 is not the code expected" : "the page could not be written");
  int rr = reg_install(exe_base, t + 64);
  if (rr == 0) logf("fl26compcache: a regulation and its kind are found through an index of the ids");
  else logf("fl26compcache: regulation lookups left as the game has them (%s)",
            rr == 2 ? "0x1414bb000 / 0x141543910 are not the code expected" : "the page could not be written");
  int sr = slot_install(exe_base, t + 160);
  if (sr == 0) logf("fl26compcache: managed team slot (0x1414bb650): mode 1 answered without walking the teams, from the teams of type 1 (Real Master League team)");
  else logf("fl26compcache: managed team slot left as the game has it (%s)",
            sr == 2 ? "0x1414bb650 is not the code expected" :
            sr == 5 ? "another mod already changed 0x1414bb671 / 0x1414bb8f1" : "the page could not be written");
  int fr = fw_install(exe_base, t + 208, (volatile LONG64*)(t + 0x800));
  if (fr == 0) logf("fl26compcache: retirement-match check (0x141508b40) tests the will-retire flag before the two lookups (Real Master League team)");
  else logf("fl26compcache: retirement-match check left as the game has it (%s)",
            fr == 2 ? "0x141508b40 is not the code expected" :
            fr == 5 ? "another mod already changed 0x141508c9a" :
            fr == 3 ? "no page in reach" : "the page could not be written");
  return 0;
}

__declspec(dllexport) int fl26_compcache_log(char* out, int cap)
{
  int n = g_log_len; if (n > cap - 1) n = cap - 1; if (n < 0) n = 0;
  memcpy(out, g_log, n); out[n] = 0;
  g_log_len = 0;
  return n;
}
