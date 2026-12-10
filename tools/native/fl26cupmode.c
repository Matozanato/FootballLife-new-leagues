/* fl26cupmode: make added cups playable in Cup mode (FL_2027.exe).
 *
 * Cup mode only loads the phases listed in a table built into the exe (165 entries of 0x108
 * bytes, docs/research/fl27-modo-copa.md). This copies that table to a bigger one, adds for
 * each cup in fl26cupmode.txt a clone of a native cup of the same shape with our regulation ids,
 * does the same for the table that maps a group stage to its groups, and points the game's ten
 * instructions at the copies. fl26comptab has already moved the phase table (one row per added
 * league), so the table and its row count are read from the instructions themselves, and this
 * module must load after it. Nothing is written unless every instruction and the templates are
 * as expected.
 *
 *   cup <group stage reg> <knockout reg> <template group reg> <template ko reg> <groups>
 *
 * The groups are the regulations <group stage reg> + 1024 * (1 .. <groups>).
 *
 * The calendar (0x141314fc0) starts a competition only on the day of its event: a second table of
 * the exe (0x1426d2490, 251 rows of 0x14 bytes {u16 reg, ..., u32 event id at +0x10}, read only by
 * 0x14157e760) says which event starts which regulation. A cup with no row is never handed to the
 * season builder (0x1413156e0, in Cup mode it builds only the listed ids) and the days run on with
 * nothing to play. So each cup also gets the template's rows there: group stage, every group, knockout.
 */
#include <windows.h>
#include <stdarg.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#define PHASE_MIN  165
#define PHASE_MAX  8192
#define PHASE_SZ   0x108
#define PLAY_OFF   0x28
#define NAME_OFF   0x38
#define INFO_OFF   0x44
#define GROUPS_RVA 0x297d800u
#define GROUP_N    28
#define GROUP_SZ   0x18
#define MAX_CUPS   90          /* the group count is a signed 8-bit immediate: 28 + 90 < 128 */
#define MAX_GROUPS 16
#define EVENT_SZ   0x14
#define EVROW_MAX  4096

typedef struct { uint32_t parent, pad; uint32_t* ids; uint32_t count, pad2; } group_row;
typedef struct { unsigned master, ko, like_master, like_ko, groups; } cup_t;

static char g_dir[MAX_PATH];

static void logf_(const char* fmt, ...)
{
  char path[MAX_PATH + 32];
  snprintf(path, sizeof path, "%sfl26cupmode.log", g_dir);
  FILE* f = fopen(path, "a");
  if (!f) return;
  va_list ap;
  va_start(ap, fmt);
  vfprintf(f, fmt, ap);
  va_end(ap);
  fputc('\n', f);
  fclose(f);
}

static int read_cups(cup_t* out)
{
  char path[MAX_PATH + 32], line[256];
  snprintf(path, sizeof path, "%sfl26cupmode.txt", g_dir);
  FILE* f = fopen(path, "r");
  if (!f) return -1;
  int n = 0;
  while (n < MAX_CUPS && fgets(line, sizeof line, f)) {
    cup_t c;
    if (sscanf(line, " cup %u %u %u %u %u", &c.master, &c.ko, &c.like_master, &c.like_ko, &c.groups) != 5)
      continue;
    if (!c.master || !c.ko || c.groups < 1 || c.groups > MAX_GROUPS || c.ko > 0xfffe ||
        c.master + 1024u * c.groups > 0xfffe) {
      logf_("cup rejected: %u %u", c.master, c.ko);
      continue;
    }
    out[n++] = c;
  }
  fclose(f);
  return n;
}

static const unsigned char* find_phase(const unsigned char* t, int n, unsigned id)
{
  for (int i = 0; i < n; i++)
    if (*(const uint16_t*)(t + i * PHASE_SZ) == id) return t + i * PHASE_SZ;
  return NULL;
}

/* `same` is how many leading bytes must match: all of them, or only the opcode where
   fl26comptab has rewritten the operand */
static const unsigned char* find_event(const unsigned char* t, int n, unsigned id)
{
  for (int i = 0; i < n; i++)
    if (*(const uint16_t*)(t + i * EVENT_SZ) == id) return t + i * EVENT_SZ;
  return NULL;
}

typedef struct { uint32_t rva; const char* bytes; int len, at, width, what, same; } site_t;
enum { TO_PHASES, TO_GROUPS, N_PHASES, N_GROUPS, TO_EVENTS, N_EVENTS };

static const site_t SITES[] = {
  { 0x14fdbda, "\x4c\x8d\x25\x1f\x03\x00\x02", 7, 3, 4, TO_PHASES, 3 },
  { 0x14fdd71, "\x48\x8d\x05\x88\x01\x00\x02", 7, 3, 4, TO_PHASES, 3 },
  { 0x14fde07, "\x4c\x8d\x35\xf2\x00\x00\x02", 7, 3, 4, TO_PHASES, 3 },
  { 0x14fdc4a, "\x81\xfe\xa5\x00\x00\x00",     6, 2, 4, N_PHASES, 2 },
  { 0x14fdd60, "\x81\xf9\xa5\x00\x00\x00",     6, 2, 4, N_PHASES, 2 },
  { 0x14fde1b, "\x41\xbc\xa5\x00\x00\x00",     6, 2, 4, N_PHASES, 2 },
  { 0x14fe1e0, "\xb8\xa5\x00\x00\x00",         5, 1, 4, N_PHASES, 1 },
  { 0x14fdbe7, "\x4c\x8d\x3d\x22\xfc\x47\x01", 7, 3, 4, TO_GROUPS, 7 },
  { 0x14fdf7a, "\x48\x8d\x2d\x8f\xf8\x47\x01", 7, 3, 4, TO_GROUPS, 7 },
  { 0x14fdc3b, "\x41\x83\xfb\x1c",             4, 3, 1, N_GROUPS, 4 },
  { 0x14fdf81, "\x41\xbf\x1c\x00\x00\x00",     6, 2, 4, N_GROUPS, 6 },
  { 0x157e77d, "\x48\x8d\x3d\x0c\x3d\x15\x01", 7, 3, 4, TO_EVENTS, 3 },
  { 0x157e784, "\xbd\xfb\x00\x00\x00",         5, 1, 4, N_EVENTS, 1 },
};
#define N_SITES ((int)(sizeof SITES / sizeof SITES[0]))

static unsigned char* alloc_near(uintptr_t base, size_t size)
{
  for (uintptr_t off = 0x20000000; off < 0x78000000; off += 0x00400000) {
    unsigned char* p = VirtualAlloc((void*)(base + off), size, MEM_COMMIT | MEM_RESERVE, PAGE_READWRITE);
    if (p) return p;
  }
  return NULL;
}

/* base is the image base of the game; the test passes a copy of the pieces it needs */
__declspec(dllexport) int fl26_cupmode_install_at(uintptr_t base, const char* dir)
{
  static int done = 0;
  if (done) return 0;
  snprintf(g_dir, sizeof g_dir, "%s", dir);
  cup_t cups[MAX_CUPS];
  int ncups = read_cups(cups);
  if (ncups <= 0) { logf_("no cups in fl26cupmode.txt (%d)", ncups); return 1; }

  const unsigned char* phases = NULL;
  const unsigned char* events = NULL;
  int pn0 = 0, en0 = 0;
  for (int i = 0; i < N_SITES; i++) {
    const site_t* s = &SITES[i];
    const unsigned char* at = (const unsigned char*)(base + s->rva);
    int ok = !memcmp(at, s->bytes, (size_t)s->same);
    if (ok && s->what == TO_PHASES) {
      int32_t disp;
      memcpy(&disp, at + s->at, 4);
      const unsigned char* t = at + s->len + disp;
      if (!phases) phases = t;
      ok = t == phases;
    }
    if (ok && s->what == N_PHASES) {
      int32_t n;
      memcpy(&n, at + s->at, 4);
      if (!pn0) pn0 = n;
      ok = n == pn0 && n >= PHASE_MIN && n <= PHASE_MAX;
    }
    if (ok && s->what == TO_EVENTS) {
      int32_t disp;
      memcpy(&disp, at + s->at, 4);
      events = at + s->len + disp;
    }
    if (ok && s->what == N_EVENTS) {
      memcpy(&en0, at + s->at, 4);
      ok = en0 >= 251 && en0 <= EVROW_MAX;
    }
    if (!ok) {
      logf_("site %#x is not as expected; nothing changed", s->rva);
      return 2;
    }
  }

  const group_row* groups = (const group_row*)(base + GROUPS_RVA);
  const unsigned char* liber = find_phase(phases, pn0, 9);
  if (!liber || !liber[PLAY_OFF]) { logf_("the phase table is not filled yet; nothing changed"); return 3; }
  logf_("phase table found with %d rows", pn0);

  size_t psz = (size_t)(pn0 + 2 * MAX_CUPS) * PHASE_SZ;
  size_t gsz = (size_t)(GROUP_N + MAX_CUPS) * GROUP_SZ;
  size_t isz = (size_t)MAX_CUPS * MAX_GROUPS * sizeof(uint32_t);
  size_t esz = (size_t)(en0 + MAX_CUPS * (2 + MAX_GROUPS)) * EVENT_SZ;
  unsigned char* block = alloc_near(base, psz + gsz + isz + esz);
  if (!block) { logf_("no memory near the game"); return 4; }
  unsigned char* np = block;
  group_row* ng = (group_row*)(block + psz);
  uint32_t* ids = (uint32_t*)(block + psz + gsz);
  memcpy(np, phases, (size_t)pn0 * PHASE_SZ);
  memcpy(ng, groups, (size_t)GROUP_N * GROUP_SZ);
  unsigned char* ne = block + psz + gsz + isz;
  memcpy(ne, events, (size_t)en0 * EVENT_SZ);
  int pn = pn0, gn = GROUP_N, en = en0, added = 0;

  for (int i = 0; i < ncups; i++) {
    const cup_t* c = &cups[i];
    const unsigned char* tm = find_phase(phases, pn0, c->like_master);
    const unsigned char* tk = find_phase(phases, pn0, c->like_ko);
    unsigned tgroups = 0, tfirst = 0;
    for (int g = 0; g < GROUP_N; g++)
      if (groups[g].parent == c->like_master) { tgroups = groups[g].count; tfirst = groups[g].ids[0]; }
    if (!tm || !tk || !tm[PLAY_OFF] || !tk[PLAY_OFF] || tgroups != c->groups) {
      logf_("cup %u skipped: template %u/%u is not a playable cup with %u groups",
            c->master, c->like_master, c->like_ko, c->groups);
      continue;
    }
    const unsigned char* em = find_event(events, en0, c->like_master);
    const unsigned char* eg = find_event(events, en0, tfirst);
    const unsigned char* ek = find_event(events, en0, c->like_ko);
    if (!em || !eg || !ek) {
      logf_("cup %u skipped: template %u/%u has no calendar event", c->master, c->like_master, c->like_ko);
      continue;
    }
    const unsigned ours[2] = { c->master, c->ko };
    const unsigned char* like[2] = { tm, tk };
    for (int p = 0; p < 2; p++) {          /* a row the table already has for that id is replaced */
      unsigned char* row = (unsigned char*)find_phase(np, pn, ours[p]);
      if (!row) row = np + pn++ * PHASE_SZ;
      memcpy(row, like[p], PHASE_SZ);
      *(uint16_t*)row = (uint16_t)ours[p];
      /* the template's name label and League Info lines would show its name and text: without
         them the screens take the cup's own name from its regulation (fl26comptab does the same) */
      memset(row + NAME_OFF, 0xff, 8);
      memset(row + INFO_OFF, 0xff, 8);
    }
    for (unsigned k = 0; k < c->groups; k++) ids[k] = c->master + 1024 * (k + 1);
    for (unsigned k = 0; k < c->groups + 2; k++) {
      unsigned id = k == 0 ? c->master : k == c->groups + 1 ? c->ko : ids[k - 1];
      const unsigned char* like = k == 0 ? em : k == c->groups + 1 ? ek : eg;
      unsigned char* row = (unsigned char*)find_event(ne, en, id);
      if (!row) row = ne + en++ * EVENT_SZ;
      memcpy(row, like, EVENT_SZ);
      *(uint16_t*)row = (uint16_t)id;
    }
    ng[gn].parent = c->master;
    ng[gn].ids = ids;
    ng[gn].count = c->groups;
    gn++;
    ids += c->groups;
    added++;
    logf_("cup %u/%u added, cloned from %u/%u (%u groups)", c->master, c->ko, c->like_master, c->like_ko, c->groups);
  }
  if (!added) { VirtualFree(block, 0, MEM_RELEASE); return 5; }

  DWORD old[N_SITES];
  for (int i = 0; i < N_SITES; i++)
    if (!VirtualProtect((void*)(base + SITES[i].rva), (SIZE_T)SITES[i].len, PAGE_EXECUTE_READWRITE, &old[i])) {
      logf_("cannot write at %#x; nothing changed", SITES[i].rva);
      return 6;
    }
  for (int i = 0; i < N_SITES; i++) {
    const site_t* s = &SITES[i];
    unsigned char* at = (unsigned char*)(base + s->rva);
    int32_t v;
    if (s->what == TO_PHASES)      v = (int32_t)((intptr_t)np - (intptr_t)(at + s->len));
    else if (s->what == TO_GROUPS) v = (int32_t)((intptr_t)ng + 0x10 - (intptr_t)(at + s->len));
    else if (s->what == TO_EVENTS) v = (int32_t)((intptr_t)ne - (intptr_t)(at + s->len));
    else if (s->what == N_PHASES)  v = pn;
    else if (s->what == N_EVENTS)  v = en;
    else                           v = gn;
    memcpy(at + s->at, &v, (size_t)s->width);
    VirtualProtect(at, (SIZE_T)s->len, old[i], &old[i]);
    FlushInstructionCache(GetCurrentProcess(), at, (SIZE_T)s->len);
  }
  done = 1;
  logf_("installed: %d cup(s), phase table %d entries, group table %d, calendar events %d", added, pn, gn, en);
  return 0;
}

__declspec(dllexport) int fl26_cupmode_install(const char* dir)
{
  return fl26_cupmode_install_at((uintptr_t)GetModuleHandleW(NULL), dir);
}
