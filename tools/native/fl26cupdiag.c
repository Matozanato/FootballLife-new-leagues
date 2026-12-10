/* fl26cupdiag: read-only probes of the Cup mode draw and start (FL_2027.exe).
 *
 * Logs to modules/fl26cupdiag.log what the game holds when:
 *   draw   0x140b31840  the Cup menu draw (self+0xe0 per group, +0xe4 groups)
 *   pots   0x141556200  builds the groups of a group-stage regulation for the draw
 *   assign 0x14126be60  copies the drawn teams (block+0x1787a48, 32 entries of 0xc4:
 *                       u16 reg at +0x120, 48 team dwords at +0x124) into each regulation
 *   start  0x14126f000  copies each regulation, with its teams at +0x170, to the season block
 * Each site is checked byte by byte before it is hooked; nothing in the game is written
 * except the jump at each entry.
 */
#include <windows.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define OWNER_RVA 0x3705e10u
#define SETUP_OFF 0x1787a48u
#define REC_SZ    0x314u

static char g_dir[MAX_PATH];
static uintptr_t g_base;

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

static int ours(unsigned reg)
{
  return reg == 2288 || (reg >= 2287 && reg <= 2287 + 16 * 1024 && (reg - 2287) % 1024 == 0);
}

static unsigned g_nsched, g_ncount, g_nemit;

static void on_sched(unsigned char* ctx, uint64_t reg)
{
  unsigned r = (unsigned)(reg & 0xffff);
  if (!(g_nsched++ % 500)) logf_("schedule: %u call(s) so far", g_nsched);
  if (ours(r)) logf_("schedule: reg %u ctx=%p", r, (void*)ctx);
}

static void on_count(unsigned char* ctx, uint64_t reg)
{
  unsigned r = (unsigned)(reg & 0xffff);
  if (!(g_ncount++ % 500)) logf_("matchdays: %u call(s) so far", g_ncount);
  if (ours(r)) logf_("matchdays: reg %u ctx=%p", r, (void*)ctx);
}

static void on_emit(unsigned char* ctx, uint64_t reg)
{
  unsigned r = (unsigned)(reg & 0xffff);
  if (!(g_nemit++ % 500)) logf_("emit: %u call(s) so far", g_nemit);
  if (ours(r) && readable(ctx, 0x48))
    logf_("emit: reg %u matchdays=%u legs=%u clubs=%u odd=%u", r, *(uint32_t*)(ctx + 0x38),
          *(uint32_t*)(ctx + 0x3c), *(uint32_t*)(ctx + 0x40), *(uint32_t*)(ctx + 0x44));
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
