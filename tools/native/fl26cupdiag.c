/* fl26cupdiag: read-only probes of the Cup mode draw and start (FL_2027.exe).
 *
 * Logs to modules/fl26cupdiag.log what the game holds when:
 *   draw   0x140b31840  the Cup menu draw (self+0xe0 per group, +0xe4 groups)
 *   pots   0x141556200  builds the groups of a group-stage regulation for the draw
 *   assign 0x14126be60  copies the drawn teams (block+0x1787a48, 32 entries of 0xc4:
 *                       u16 reg at +0x120, 48 team dwords at +0x124) into each regulation
 *   start  0x14126f000  copies each regulation, with its teams at +0x170, to the season block
 *   kofill 0x140b334f0  the knockout screen fills its bracket: +0x94 (teams copied at the ctor)
 *   gdraw  0x140b31330  the group screen redraws: cid/+0xe0/+0xe4 and each box widget's flags
 * Each site is checked byte by byte before it is hooked; nothing in the game is written
 * except the jump at each entry.
 */
#include <windows.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define OWNER_RVA 0x3705e10u
#define EMPTY_RVA 0x351ae44u
#define SETUP_OFF 0x1787a48u
#define REC_SZ    0x314u

static char g_dir[MAX_PATH];
static uintptr_t g_base;
#include "fl26layout.h"

static void logf_(const char* fmt, ...)
{
  char path[MAX_PATH + 32];
  snprintf(path, sizeof path, "%sfl26cupdiag.log", g_dir);
  FILE* f = fopen(path, "a");
  if (!f) return;
  SYSTEMTIME t;
  GetLocalTime(&t);
  fprintf(f, "%02d:%02d:%02d.%03d ", t.wHour, t.wMinute, t.wSecond, t.wMilliseconds);
  va_list ap;
  va_start(ap, fmt);
  vfprintf(f, fmt, ap);
  va_end(ap);
  fputc('\n', f);
  fclose(f);
}

static int readable(const void* p, size_t n)
{
  MEMORY_BASIC_INFORMATION m;
  if (!p || !VirtualQuery(p, &m, sizeof m) || m.State != MEM_COMMIT) return 0;
  if (m.Protect & (PAGE_NOACCESS | PAGE_GUARD)) return 0;
  return (uintptr_t)p + n <= (uintptr_t)m.BaseAddress + m.RegionSize;
}

static unsigned char* block_now(void)
{
  uintptr_t owner = *(uintptr_t*)(g_base + OWNER_RVA);
  if (!readable((void*)(owner + 0x48), 8)) return NULL;
  unsigned char* block = *(unsigned char**)(owner + 0x48);
  return readable(block + SETUP_OFF, 0x1a00) ? block : NULL;
}

static void log_setup(const char* tag)
{
  unsigned char* block = block_now();
  if (!block) { logf_("%s: no block", tag); return; }
  unsigned char* s = block + SETUP_OFF;
  logf_("%s: cid=%u b58=%u aa0=%u count=%u", tag, *(uint32_t*)(s + 0x114), *(uint32_t*)(s + 0x110),
        *(uint32_t*)(s + 0x58), s[0x54]);
  char line[1024];
  size_t q = 0;
  for (int i = 0; i < 0x54; i += 4)
    q += (size_t)snprintf(line + q, sizeof line - q, " %x", *(uint32_t*)(s + i));
  logf_("%s: head%s", tag, line);
  for (int e = 0; e < 32; e++) {
    unsigned char* r = s + 0x120 + e * 0xc4;
    uint16_t id = *(uint16_t*)r;
    if (id == 0 || id == 0xffff) continue;
    q = 0;
    for (int k = 0; k < 48; k++)
      q += (size_t)snprintf(line + q, sizeof line - q, " %x", *(uint32_t*)(r + 4 + k * 4));
    logf_("%s: entry %d reg=%u teams%s", tag, e, id, line);
  }
}

static void log_regs(const char* tag, unsigned char* session)
{
  if (!readable(session + 0x48, 0x40)) { logf_("%s: session %p unreadable", tag, (void*)session); return; }
  unsigned char* b = *(unsigned char**)(session + 0x48);
  unsigned char* e = *(unsigned char**)(session + 0x50);
  logf_("%s: session=%p mode=%u regs=%lld", tag, (void*)session, *(uint32_t*)(session + 0x78),
        (long long)((e - b) / (ptrdiff_t)REC_SZ));
  for (unsigned char* r = b; r && r < e && readable(r, REC_SZ); r += REC_SZ) {
    unsigned n = *(uint16_t*)(r + 0x30a) & 0x7f, in = (*(uint32_t*)(r + 0x308) >> 16) & 0x7f;
    char line[640];
    size_t q = 0;
    for (unsigned k = 0; k < n && k < 48; k++)
      q += (size_t)snprintf(line + q, sizeof line - q, " %x", *(uint32_t*)(r + 0x170 + k * 4));
    logf_("%s:   reg=%u cid=%u type=%u parent=%u slots=%u entered=%u bits304=%x teams%s", tag,
          *(uint16_t*)r, *(uint32_t*)(r + 0x80), *(uint32_t*)(r + 0x84), *(uint16_t*)(r + 0x76), n, in,
          *(uint32_t*)(r + 0x304), line);
  }
}

static void on_draw(unsigned char* self, uint64_t flag)
{
  unsigned e0 = readable(self + 0xe0, 8) ? *(uint32_t*)(self + 0xe0) : 0;
  unsigned e4 = readable(self + 0xe0, 8) ? *(uint32_t*)(self + 0xe4) : 0;
  logf_("draw: self=%p flag=%u per_group=%u groups=%u", (void*)self, (unsigned)(flag & 0xff), e0, e4);
  log_setup("draw");
}

static void on_pots(uint64_t reg, uint64_t edx)
{
  logf_("pots: reg=%u arg=%u", (unsigned)(reg & 0xffff), (unsigned)edx);
}

static void on_assign(unsigned char* session)
{
  log_setup("assign");
  log_regs("assign", session);
}

static void on_start(unsigned char* session)
{
  log_regs("start", session);
}

/* The knockout screen (ctor 0x140b32a20) copies its team count into +0x94 from the session
 * regulation's slots (0x140b32c6e) and fills the bracket (0x140b334f0) bounded by it. By then
 * the picked clubs are only in the setup table (+0x120 rows), so +0x94 may still be 0. */
static int setup_count(unsigned id)
{
  unsigned char* block = block_now();
  if (!block) return -1;
  uint32_t empty = *(uint32_t*)(g_base + EMPTY_RVA) & 0xffffc000u;
  /* the setup table's offset is the disp of the lea at 0x14126bf97, as fl26caps may move it;
     the fixed SETUP_OFF read garbage once the moved table no longer sits there. */
  const unsigned char* ins = (const unsigned char*)(g_base + 0x126bf97u);
  unsigned char* s = (ins[0] == 0x49 && ins[1] == 0x8d && ins[2] == 0x8f)
                         ? block + *(const int32_t*)(ins + 3) : block + SETUP_OFF;
  for (int e = 0; e < 32; e++) {
    unsigned char* r = s + 0x120 + e * 0xc4;
    if (*(uint16_t*)r != id) continue;
    int n = 0;
    for (int k = 0; k < 48; k++) n += ((*(uint32_t*)(r + 4 + 4 * k) & 0xffffc000u) != empty);
    return n;
  }
  return -1;
}

static void on_kofill(unsigned char* self)
{
  if (!self || !readable(self + 0xe4, 0x20)) return;
  static int called;
  if (called++ >= 400) return;
  unsigned reg = *(uint16_t*)(self + 0xe0);
  uint64_t b = *(uint64_t*)(self + 0xc0), e = *(uint64_t*)(self + 0xc8);
  long nvec = (b && e >= b) ? (long)((e - b) / 4) : -1;
  logf_("kofill: reg=%u n90=%u n94=%u f98=%u vec=%ld setup=%d", reg,
        *(uint32_t*)(self + 0x90), *(uint32_t*)(self + 0x94), *(uint32_t*)(self + 0x98) & 0xff,
        nvec, setup_count(reg));
}

typedef void* (*root_t)(void*);
typedef void* (*child_t)(void*, const char*);

static void* child_of(void* widget, const char* name)
{
  if (!widget || !readable((unsigned char*)widget + 0x98, 8)) return NULL;
  unsigned char* list = (unsigned char*)widget + 0x98;
  void** vt = *(void***)list;
  if (!vt || !readable((unsigned char*)vt + 8, 8)) return NULL;
  return ((child_t)vt[1])(list, name);
}

/* The group screen's ctor (0x140ca51d0) hides every box from +0xe0 on (0x140ca55d1, calling
 * SHOW (box,0,2) = 0x140e4c240, which clears bit 1 at +0xc). At redraw time the league phase
 * (+0xe0=1) should show its 36 clubs in 9 boxes of 4: log each box widget's flags. */
static void on_gdraw(unsigned char* self)
{
  if (!self || !readable(self + 0xc4, 0x28)) return;
  int cid = *(int*)(self + 0xc4);
  int idx = cid == 2 ? 0 : cid == 3 ? 1 : cid == 174 ? 2 : -1;
  if (idx < 0) return;
  static int said[3];
  if (said[idx]++ >= 8) return;
  unsigned e0 = *(uint32_t*)(self + 0xe0), e4 = *(uint32_t*)(self + 0xe4);
  void* root = ((root_t)(g_base + 0xe3dc90))(self);
  char line[640];
  size_t q = 0;
  int shown = 0;
  for (int k = 0; k < 12; k++) {
    char name[16];
    snprintf(name, sizeof name, "p_team_%d", k);
    void* box = root ? child_of(root, name) : NULL;
    unsigned fc = box ? *(uint32_t*)((unsigned char*)box + 0xc) : 0xffffffffu;
    unsigned f10 = box ? *(uint32_t*)((unsigned char*)box + 0x10) : 0xffffffffu;
    if (box && (fc & 2)) shown++;
    if (q < sizeof line - 44) q += (size_t)snprintf(line + q, sizeof line - q, " b%d=%p/%x/%x", k, box, fc, f10);
  }
  logf_("gdraw: cid=%d e0=%u e4=%u shown=%d/12%s", cid, e0, e4, shown, line);
}

static int ours(unsigned reg)
{
  if (reg == 15 || reg == 16 || (reg >= 1039 && reg <= 8207 && (reg-15)%1024 == 0)) return 1;
  if (reg == 7 || reg == 23) return 1;
  if (reg == 2288 || reg == 10) return 1;
  if (reg >= 41 && reg <= 6185 && (reg - 41) % 1024 == 0) return 1;  /* Euro: 41, its groups, 42 is not of the form */
  if (reg == 3 || reg == 1027 || reg == 4 || reg == 5 || reg == 1029 || reg == 6 ||
      reg == 186 || reg == 1210 || reg == 187) return 1;  /* UCL / UEL / UECL */
  if (reg == 33800 || reg == 46 || reg == 44 || reg == 45) return 1;
  if (reg >= 34824 && reg <= 39944 && (reg - 34824) % 1024 == 0) return 1;   /* AFCON groups */
  if (reg >= 1068 && reg <= 6188 && (reg > 5000 ? (reg - 5164) % 1024 == 0 : (reg - 1068) % 1024 == 0)) return 1;  /* Asian Cup groups */
  if (reg >= 2287 && reg <= 2287 + 16 * 1024 && (reg - 2287) % 1024 == 0) return 1;
  return reg >= 9 && reg <= 9 + 16 * 1024 && (reg - 9) % 1024 == 0;
}

static unsigned g_nsched, g_ncount, g_nemit;
static int g_scan = 1, g_nscan;

typedef uint32_t* (*date_fn)(uint32_t*);

static void today(char* out, size_t cap)
{
  uint32_t d = 0;
  ((date_fn)(g_base + 0x15765e0))(&d);
  snprintf(out, cap, "%04u-%02u-%02u", d & 0xffff, (d >> 16) & 0xff, d >> 24);
}

static void on_sched(unsigned char* ctx, uint64_t reg)
{
  unsigned r = (unsigned)(reg & 0xffff);
  if (!(g_nsched++ % 500)) logf_("schedule: %u call(s) so far", g_nsched);
  if (ours(r)) {
    char d[16];
    today(d, sizeof d);
    logf_("schedule: reg %u ctx=%p on %s", r, (void*)ctx, d);
    if (r == 3311 || r == 1033) g_scan = 1;
  }
}

static void on_count(unsigned char* ctx, uint64_t reg)
{
  unsigned r = (unsigned)(reg & 0xffff);
  if (!(g_ncount++ % 500)) logf_("matchdays: %u call(s) so far", g_ncount);
  if (ours(r)) logf_("matchdays: reg %u ctx=%p", r, (void*)ctx);
}

static void scan_euro(void);
static void on_emit(unsigned char* ctx, uint64_t reg)
{
  unsigned r = (unsigned)(reg & 0xffff);
  if (!(g_nemit++ % 500)) logf_("emit: %u call(s) so far", g_nemit);
  if (ours(r) && readable(ctx, 0x48))
    logf_("emit: reg %u matchdays=%u legs=%u clubs=%u odd=%u", r, *(uint32_t*)(ctx + 0x38),
          *(uint32_t*)(ctx + 0x3c), *(uint32_t*)(ctx + 0x40), *(uint32_t*)(ctx + 0x44));
  if (r == 6185) { static int nscan; if (nscan++ < 6) scan_euro(); }
  if (0 && readable(ctx, 0x48))
    logf_("emit: reg %u matchdays=%u legs=%u clubs=%u odd=%u", r, *(uint32_t*)(ctx + 0x38),
          *(uint32_t*)(ctx + 0x3c), *(uint32_t*)(ctx + 0x40), *(uint32_t*)(ctx + 0x44));
}
/* The day loop (0x141307150) stops when 0x141306b50 says so: a day whose list (the calendar's 365
 * day records, block + lay_calendar()) holds a match (0x1414bc990) of a club whose team record
 * (+0x41d) carries a user's number. After each build of a group schedule the calendar is read
 * once: the matches of the Sudamericana (2287 + 1024k, 2288) and of the Libertadores (9 + 1024k,
 * 10), the first one's date and clubs, and the team records marked as a user's. */
#define STOP_RVA     0x1306b50u
#define MATCH_FN     0x14bc990u
#define T_LEA        0x14bcadeu
#define T_COUNT      0x14bcb24u
#define T_CAP        0x14bb753u
typedef unsigned char* (*match_fn)(void*, uint64_t);
static unsigned g_nstop;

static int sud(unsigned r) { return r == 2288 || (r >= 2287 && (r - 2287) % 1024 == 0 && r <= 2287 + 16 * 1024); }
static int lib(unsigned r) { return r == 10 || (r >= 9 && (r - 9) % 1024 == 0 && r <= 9 + 16 * 1024 && r != 9); }

static unsigned char* block_of(void)
{
  uintptr_t owner = *(uintptr_t*)(g_base + OWNER_RVA);
  if (!owner || !readable((void*)(owner + 0x48), 8)) return NULL;
  return *(unsigned char**)(owner + 0x48);
}

static int user_byte(unsigned char* block, uint32_t value)
{
  const unsigned char* a = (const unsigned char*)(g_base + T_LEA);
  const unsigned char* b = (const unsigned char*)(g_base + T_COUNT);
  const unsigned char* c = (const unsigned char*)(g_base + T_CAP);
  if (a[0] != 0x49 || a[1] != 0x8d || a[2] != 0xb8 || b[0] != 0x41 || b[1] != 0x8b || c[0] != 0x81) return -2;
  unsigned char* t = block + *(const int32_t*)(a + 3);
  uint32_t n = *(uint32_t*)(block + *(const int32_t*)(b + 3)), cap = *(const uint32_t*)(c + 2);
  if (n > cap) n = cap;
  for (uint32_t k = 0; k < n; k++) {
    unsigned char* e = t + (size_t)k * 0x690;
    if (*(uint32_t*)e == value) return e[0x41d];
  }
  return -1;
}

static void marks_line(unsigned char* block, char* line, size_t cap)
{
  const unsigned char* a = (const unsigned char*)(g_base + T_LEA);
  const unsigned char* b = (const unsigned char*)(g_base + T_COUNT);
  const unsigned char* c = (const unsigned char*)(g_base + T_CAP);
  line[0] = 0;
  if (a[0] != 0x49 || b[0] != 0x41 || c[0] != 0x81) return;
  unsigned char* t = block + *(const int32_t*)(a + 3);
  uint32_t n = *(uint32_t*)(block + *(const int32_t*)(b + 3)), cap2 = *(const uint32_t*)(c + 2);
  if (n > cap2) n = cap2;
  size_t q = (size_t)snprintf(line, cap, "%u team record(s), a user's:", n);
  int m = 0;
  for (uint32_t k = 0; k < n; k++) {
    unsigned char* e = t + (size_t)k * 0x690;
    if (e[0x41d] == 0xff) continue;
    if (++m <= 8 && q < cap - 24) q += (size_t)snprintf(line + q, cap - q, " %u:%u", *(uint32_t*)e >> 14, e[0x41d]);
  }
  if (!m) snprintf(line + q, cap - q, " none");
}

static int scan_days(void)
{
  unsigned char* block = block_of();
  if (!block) return 0;
  unsigned char* cal = block + lay_calendar();
  uint32_t size = lay_day_size(), cnt = lay_day_count();
  int ids = lay_day_ids(), ns = 0, nl = 0, ds = 0, user_s = 0, user_l = 0;
  int nt7 = 0, nt23 = 0;
  char first[160] = "none", firstl[48] = "none", first7[256] = "none", first23[256] = "none";
  for (int d = 0; d < 365; d++) {
    unsigned char* day = cal + (size_t)d * size;
    unsigned n = *(uint16_t*)(day + cnt);
    int had = 0;
    for (unsigned i = 0; i < n && (int)i < ids; i++) {
      uint32_t id = lay_day_id(day, (int)i);
      if (id == 0xffff || id == 0xffffffffu) continue;
      unsigned char* m = ((match_fn)(g_base + MATCH_FN))(block, id);
      if (!m) continue;
      unsigned r = *(uint16_t*)(m + 4);
      uint32_t dt = *(uint32_t*)(m + 8), h = *(uint32_t*)(m + 0x14), w = *(uint32_t*)(m + 0x18);
      if (sud(r)) {
        int bh = user_byte(block, h), bw = user_byte(block, w);
        user_s += (bh >= 0 && bh != 0xff) || (bw >= 0 && bw != 0xff);
        if (!ns) snprintf(first, sizeof first, "day %d, %04u-%02u-%02u reg %u: %u (%d) v %u (%d)", d, dt & 0xffff,
                          (dt >> 16) & 0xff, dt >> 24, r, h >> 14, bh, w >> 14, bw);
        ns++;
        had = 1;
      } else if (lib(r)) {
        int bh = user_byte(block, h), bw = user_byte(block, w);
        user_l += (bh >= 0 && bh != 0xff) || (bw >= 0 && bw != 0xff);
        if (!nl) snprintf(firstl, sizeof firstl, "%04u-%02u-%02u", dt & 0xffff, (dt >> 16) & 0xff, dt >> 24);
        nl++;
      } else if (r == 7 || r == 23) {
        int bh = user_byte(block, h), bw = user_byte(block, w);
        char* fs = r == 7 ? first7 : first23;
        int* np = r == 7 ? &nt7 : &nt23;
        if (!*np) snprintf(fs, 256, "%04u-%02u-%02u home=%u(%d) away=%u(%d) flags=%08x played=%u",
                           dt & 0xffff, (dt >> 16) & 0xff, dt >> 24, h >> 14, bh, w >> 14, bw,
                           *(uint32_t*)(m + 4), (*(uint32_t*)(m + 4) >> 30) & 1);
        *np += 1;
      }
    }
    ds += had;
  }
  char now[16], marks[256];
  today(now, sizeof now);
  marks_line(block, marks, sizeof marks);
  logf_("target: reg7=%d %s | reg23=%d %s", nt7, first7, nt23, first23);
  logf_("days on %s: Sudamericana %d match(es) on %d day(s), %d with a user's club, first %s; "
        "Libertadores %d (first %s), %d with a user's club; %s", now, ns, ds, user_s, first, nl, firstl, user_l, marks);
  return nt7 + nt23;
}

static unsigned g_append_seen[16];
static unsigned g_append_total;

/* Euro calendar scan after the last group emits: matches by day, first with a user's club */
static void scan_euro(void)
{
  unsigned char* block = block_of();
  if (!block) return;
  unsigned char* cal = block + lay_calendar();
  uint32_t size = lay_day_size(), cnt = lay_day_count();
  int ids = lay_day_ids(), n = 0, firstd = -1, user = 0;
  char first[160] = "none", ft[16] = "";
  for (int d = 0; d < 365; d++) {
    unsigned char* day = cal + (size_t)d * size;
    unsigned nm = *(uint16_t*)(day + cnt);
    for (unsigned i = 0; i < nm && (int)i < ids; i++) {
      uint32_t id = lay_day_id(day, (int)i);
      if (id == 0xffff || id == 0xffffffffu) continue;
      unsigned char* m = ((match_fn)(g_base + MATCH_FN))(block, id);
      if (!m) continue;
      unsigned r = *(uint16_t*)(m + 4);
      if (!(r == 41 || r == 42 || (r >= 1065 && r <= 6185 && (r - 41) % 1024 == 0))) continue;
      uint32_t dt = *(uint32_t*)(m + 8), h = *(uint32_t*)(m + 0x14), w = *(uint32_t*)(m + 0x18);
      int bh = user_byte(block, h), bw = user_byte(block, w);
      if ((bh >= 0 && bh != 0xff) || (bw >= 0 && bw != 0xff)) user++;
      if (firstd < 0) {
        firstd = d;
        snprintf(ft, sizeof ft, "%04u-%02u-%02u", dt & 0xffff, (dt >> 16) & 0xff, dt >> 24);
        snprintf(first, sizeof first, "reg %u: %u (%d) v %u (%d)", r, h >> 14, bh, w >> 14, bw);
      }
      n++;
    }
  }
  logf_("euro scan: %d match(es), first day %d (%s) %s, %d with a user's club", n, firstd, ft, first, user);
  logf_("append probe: %u appends, per group slot 1..6: %u %u %u %u %u %u", g_append_total,
        g_append_seen[2], g_append_seen[3], g_append_seen[4], g_append_seen[5], g_append_seen[6], g_append_seen[7]);
}

/* probe (11/12): every match the scheduler appends to a day, by regulation: the Euro's
   third group never shows up there, so this tells whether it is even attempted */
static void on_append(uint64_t id)
{
  g_append_total++;
  unsigned char* block = block_of();
  if (!block) return;
  unsigned char* m = ((match_fn)(g_base + MATCH_FN))(block, id & 0xffff);
  if (!m) return;
  unsigned r = *(unsigned short*)(m + 4);
  int gi = (r == 41) ? 0 : (r == 42) ? 1 : (r >= 1065 && r <= 6185 && (r - 41) % 1024 == 0) ? 2 + (int)((r - 1065) / 1024) : -1;
  if (gi >= 0) {
    if (g_append_seen[gi]++ < 4) logf_("append: reg %u id %u (group slot %d)", r, (unsigned)(id & 0xffff), gi);
    return;
  }
  if (r == 33800 || r == 46 || (r >= 34824 && r <= 39944 && (r - 34824) % 1024 == 0)) {
    static int naf;
    if (naf++ < 12) logf_("append: AFCON reg %u id %u", r, (unsigned)(id & 0xffff));
    return;
  }
  if (r == 44 || r == 45 || r == 1068 || r == 2092 || r == 3116 || r == 4140 || r == 5164 || r == 6188) {
    static int nas;
    if (nas++ < 12) logf_("append: ASIA reg %u id %u", r, (unsigned)(id & 0xffff));
    return;
  }
}

/* day append entry (0x1350290): rcx this, edx day, r8w match id; logs the lookup that decides whether the
   append goes on, for the matches the append site below never sees */
static void on_append_entry(void* self, uint64_t day, uint64_t id, const uint64_t* retslot)
{
  (void)self;
  { static int rs; if (rs++ < 12) logf_("append entry: id %u day %u from %#llx", (unsigned)(id & 0xffff), (unsigned)day, (unsigned long long)(retslot[0] - g_base)); }
  static int said;
  unsigned char* block = block_of();
  if (!block) return;
  unsigned char* m = ((match_fn)(g_base + MATCH_FN))(block, id & 0xffff);
  unsigned r = m ? *(unsigned short*)(m + 4) : 0;
  int gi = (r == 41) ? 0 : (r == 42) ? 1 : (r >= 1065 && r <= 6185 && (r - 41) % 1024 == 0) ? 2 + (int)((r - 1065) / 1024) : -1;
  if (!m || gi == 4) { if (said++ < 40) logf_("append entry: day %u id %u lookup %s reg %u", (unsigned)day, (unsigned)(id & 0xffff), m ? "ok" : "NULL", r); }
}

/* day placement (0x1350b40) right after it reads a match's round: r13 the competition record, rbx the match,
   r9 the date entries (12 bytes: day, round, leg), r10 their count. Logs why a group gets no day. */
static void on_place(const unsigned char* comp, const unsigned char* match, const unsigned char* vec, uint64_t cnt)
{
  unsigned reg = *(const unsigned short*)comp;
  unsigned w = *(const unsigned*)(match + 4);
  static int said[8];
  int gi = (reg == 41) ? 0 : (reg >= 1065 && reg <= 6185 && (reg - 41) % 1024 == 0) ? 1 + (int)((reg - 1065) / 1024) : 7;
  if (said[gi]++ >= 3) return;
  char b[200]; size_t q = 0;
  for (unsigned k = 0; k < cnt && k < 4; k++) q += (size_t)snprintf(b + q, sizeof b - q, " [%u,%u,%u]", ((const unsigned*)vec)[3 * k], ((const unsigned*)vec)[3 * k + 1], ((const unsigned*)vec)[3 * k + 2]);
  logf_("place: reg %u match word %#x (round %u leg %u) vec %llu entries:%s", reg, w, (w >> 16) & 0xfff, (w >> 28) & 3, (unsigned long long)cnt, q ? b : " none");
}

static int put_append_hook(unsigned char* stub, uintptr_t rva, const unsigned char* head, size_t headlen, void* fnp, int adj, const unsigned char* argmov, size_t argn)
{
  unsigned char* site = (unsigned char*)(g_base + rva);
  if (memcmp(site, head, headlen) != 0) return 1;
  size_t n = 0;
  stub[n++] = 0x50;                                            /* push rax */
  stub[n++] = 0x51; stub[n++] = 0x52;                          /* push rcx, rdx */
  stub[n++] = 0x41; stub[n++] = 0x50; stub[n++] = 0x41; stub[n++] = 0x51;  /* push r8, r9 */
  stub[n++] = 0x41; stub[n++] = 0x52; stub[n++] = 0x41; stub[n++] = 0x53;  /* push r10, r11 */
  memcpy(stub + n, argmov, argn); n += argn;                   /* the arguments, set after the saves and before the sub */
  stub[n++] = 0x48; stub[n++] = 0x83; stub[n++] = 0xec; stub[n++] = (unsigned char)adj;  /* sub rsp, adj: 7 pushes + the site's alignment */
  stub[n++] = 0xff; stub[n++] = 0x15;
  size_t call_disp = n; n += 4;
  stub[n++] = 0x48; stub[n++] = 0x83; stub[n++] = 0xc4; stub[n++] = (unsigned char)adj;  /* add rsp, adj */
  stub[n++] = 0x41; stub[n++] = 0x5b; stub[n++] = 0x41; stub[n++] = 0x5a;  /* pop r11, r10 */
  stub[n++] = 0x41; stub[n++] = 0x59; stub[n++] = 0x41; stub[n++] = 0x58;  /* pop r9, r8 */
  stub[n++] = 0x5a; stub[n++] = 0x59;                          /* pop rdx, rcx */
  stub[n++] = 0x58;                                            /* pop rax */
  memcpy(stub + n, head, headlen); n += headlen;
  stub[n++] = 0xff; stub[n++] = 0x25; memset(stub + n, 0, 4); n += 4;
  uint64_t back = (uint64_t)(uintptr_t)(site + headlen);
  memcpy(stub + n, &back, 8); n += 8;
  int32_t disp = (int32_t)((stub + n) - (stub + call_disp + 4));
  memcpy(stub + call_disp, &disp, 4);
  uint64_t fn = (uint64_t)(uintptr_t)fnp;
  memcpy(stub + n, &fn, 8); n += 8;
  FlushInstructionCache(GetCurrentProcess(), stub, n);
  DWORD old;
  if (!VirtualProtect(site, 5, PAGE_EXECUTE_READWRITE, &old)) return 2;
  int32_t rel = (int32_t)(stub - (site + 5));
  site[0] = 0xe9;
  memcpy(site + 1, &rel, 4);
  VirtualProtect(site, 5, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, 5);
  return 0;
}

static void on_stop(void* obj)
{
  (void)obj;
  g_nstop++;
  if (g_scan && g_nscan < 400) { g_scan = 0; g_nscan++; if (!scan_days()) g_scan = 1; }
}

typedef struct { uint32_t rva; const char* head; int len; void* fn; const char* name; } hook_t;

static const hook_t HOOKS[] = {
  { 0xb31840,  "\x48\x89\x4c\x24\x08\x55",     6, (void*)on_draw,   "draw" },
  { 0x1556200, "\x48\x8b\xc4\x4c\x89\x40\x18", 7, (void*)on_pots,   "pots" },
  { 0x126be60, "\x48\x8b\xc4\x55\x41\x54",     6, (void*)on_assign, "assign" },
  { 0x126f000, "\x48\x89\x4c\x24\x08\x55",     6, (void*)on_start,  "start" },
  { 0x13f36c0, "\x48\x89\x5c\x24\x08",         5, (void*)on_sched,  "schedule" },
  { 0x13f29e0, "\x40\x53\x56\x57\x48\x83\xec\x20", 8, (void*)on_count, "matchdays" },
  { 0x13f4430, "\x66\x89\x54\x24\x10",         5, (void*)on_emit,   "emit" },
  /* stop is hooked by fl26cupmode (the deferred user mark); two hooks cannot share the site */
  { 0xb334f0,  "\x48\x89\x5c\x24\x20",         5, (void*)on_kofill, "kofill" },
  { 0xb31330,  "\x40\x57\x41\x56\x48\x83\xec\x38", 8, (void*)on_gdraw, "gdraw" },
};

static unsigned char* alloc_near(uintptr_t base, size_t size)
{
  for (uintptr_t off = 0x20000000; off < 0x78000000; off += 0x00400000) {
    unsigned char* p = VirtualAlloc((void*)(base + off), size, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    if (p) return p;
  }
  return NULL;
}

static int put_hook(unsigned char* stub, const hook_t* h)
{
  unsigned char* site = (unsigned char*)(g_base + h->rva);
  if (memcmp(site, h->head, (size_t)h->len) != 0) {
    logf_("%s: 0x%x is not as expected; not hooked", h->name, h->rva);
    return 1;
  }
  static const unsigned char save[] = { 0x51, 0x52, 0x41, 0x50, 0x41, 0x51, 0x50, 0x41, 0x52, 0x41, 0x53,
                                        0x48, 0x83, 0xec, 0x20 };
  static const unsigned char restore[] = { 0x48, 0x83, 0xc4, 0x20, 0x41, 0x5b, 0x41, 0x5a, 0x58,
                                           0x41, 0x59, 0x41, 0x58, 0x5a, 0x59 };
  size_t n = 0;
  memcpy(stub + n, save, sizeof save); n += sizeof save;
  stub[n++] = 0xff; stub[n++] = 0x15;
  size_t call_disp = n; n += 4;
  memcpy(stub + n, restore, sizeof restore); n += sizeof restore;
  memcpy(stub + n, site, (size_t)h->len); n += (size_t)h->len;
  stub[n++] = 0xff; stub[n++] = 0x25; stub[n++] = 0; stub[n++] = 0; stub[n++] = 0; stub[n++] = 0;
  uint64_t back = (uint64_t)(site + h->len);
  memcpy(stub + n, &back, 8); n += 8;
  uint64_t fn = (uint64_t)h->fn;
  int32_t disp = (int32_t)((stub + n) - (stub + call_disp + 4));
  memcpy(stub + call_disp, &disp, 4);
  memcpy(stub + n, &fn, 8); n += 8;
  FlushInstructionCache(GetCurrentProcess(), stub, n);
  DWORD old;
  if (!VirtualProtect(site, (SIZE_T)h->len, PAGE_EXECUTE_READWRITE, &old)) return 2;
  int32_t rel = (int32_t)(stub - (site + 5));
  site[0] = 0xe9;
  memcpy(site + 1, &rel, 4);
  for (int i = 5; i < h->len; i++) site[i] = 0x90;
  VirtualProtect(site, (SIZE_T)h->len, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, (SIZE_T)h->len);
  logf_("%s: hooked 0x%x", h->name, h->rva);
  return 0;
}

__declspec(dllexport) int fl26_cupdiag_install_at(uintptr_t base, const char* dir)
{
  snprintf(g_dir, sizeof g_dir, "%s", dir ? dir : "");
  g_base = base;
  unsigned char* page = alloc_near(g_base, 0x1000);
  if (!page) { logf_("no memory near the image"); return 1; }
  int bad = 0;
  for (size_t i = 0; i < sizeof HOOKS / sizeof HOOKS[0]; i++)
    bad += put_hook(page + i * 0x80, &HOOKS[i]) != 0;
  {
    static const unsigned char h_site[5] = { 0x48, 0x89, 0x6c, 0x24, 0x70 };  /* mov [rsp+0x70], rbp */
    static const unsigned char h_entry[5] = { 0x48, 0x89, 0x4c, 0x24, 0x08 };  /* mov [rsp+8], rcx */
    static const unsigned char a_site[3] = { 0x4c, 0x89, 0xe1 };                       /* mov rcx, r12 */
    static const unsigned char a_entry[5] = { 0x4c, 0x8d, 0x4c, 0x24, 56 };            /* lea r9, [rsp+56] */
    static const unsigned char h_place[7] = { 0x44, 0x8b, 0x5b, 0x04, 0x41, 0x8b, 0xd3 };  /* mov r11d,[rbx+4]; mov edx,r11d (41 8b d3) */
    static const unsigned char a_place[13] = { 0x4c, 0x89, 0xe9, 0x48, 0x89, 0xda, 0x4d, 0x89, 0xc8, 0x4d, 0x89, 0xd1, 0x90 };
    int pa = put_append_hook(page + 0x800, 0x135030d, h_site, 5, (void*)on_append, 0x28, a_site, sizeof a_site);
    int pe = put_append_hook(page + 0x900, 0x1350290, h_entry, 5, (void*)on_append_entry, 0x20, a_entry, sizeof a_entry);
    int pp = put_append_hook(page + 0xa00, 0x1350cad, h_place, 7, (void*)on_place, 0x28, a_place, sizeof a_place);
    logf_("place: %s", pp ? "0x1350cad is not as expected; not hooked" : "hooked 0x1350cad");
    if (pp) bad++;
    logf_("append entry: %s", pe ? "0x1350290 is not as expected; not hooked" : "hooked 0x1350290");
    if (pe) bad++;
    logf_("append: %s", pa ? "the day append at 0x135030d is not as expected; not hooked" : "hooked 0x135030d (day append)");
    if (pa) bad++;
  }
  logf_("installed: %d of %d probes", (int)(sizeof HOOKS / sizeof HOOKS[0]) - bad,
        (int)(sizeof HOOKS / sizeof HOOKS[0]));
  return bad;
}

BOOL WINAPI DllMain(HINSTANCE module, DWORD reason, LPVOID reserved)
{
  (void)module; (void)reason; (void)reserved;
  return TRUE;
}

__declspec(dllexport) int fl26_cupdiag_install(const char* dir)
{
  return fl26_cupdiag_install_at((uintptr_t)GetModuleHandleW(NULL), dir);
}
