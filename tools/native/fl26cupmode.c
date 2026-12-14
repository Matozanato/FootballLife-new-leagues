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
#include <stdlib.h>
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
#define MAX_CUPS   1200        /* group cups are bounded by the signed 8-bit group count (28 + group cups < 128); knockout-only cups (groups = 0) add no parent row */
#define MAX_GROUPS 16
#define EVENT_SZ   0x14
#define EVROW_MAX  4096

typedef struct { uint32_t parent, pad; uint32_t* ids; uint32_t count, pad2; } group_row;
typedef struct { unsigned master, ko, like_master, like_ko, groups, cid; } cup_t;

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

#define MAX_SCREENS 4
static unsigned g_screens[MAX_SCREENS];
static int g_nscreens;

/* A cup drawn as two tables of 16, in boxes of four (see acle_boxes): the AFC Champions League
   Elite (15) and any cup template the file adds with `screen <master>`. Everything else of the
   draw is the cup's own: its groups, its cid and its rows. */
static int acle_master(unsigned master)
{
  if (master == 15) return 1;
  for (int i = 0; i < g_nscreens; i++) if (g_screens[i] == master) return 1;
  return 0;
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
    c.cid = 0;
    unsigned screen;
    if (sscanf(line, " screen %u", &screen) == 1) {
      if (screen && screen < 0xfffe && g_nscreens < MAX_SCREENS) g_screens[g_nscreens++] = screen;
      continue;
    }
    if (sscanf(line, " cup %u %u %u %u %u %u", &c.master, &c.ko, &c.like_master, &c.like_ko, &c.groups, &c.cid) < 5)
      continue;
    if (!c.master || !c.ko || c.groups > MAX_GROUPS || c.ko > 0xfffe || c.master > 0xfffe ||
        (c.groups && c.master + 1024u * c.groups > 0xfffe)) {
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
static int put_evswitch(uintptr_t base, const unsigned char* game, int ngame, const unsigned char* cup, int ncup);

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
  int pn = pn0, gn = GROUP_N, en = en0, added = 0, said_ev = 0, said_clone = 0;

  for (int i = 0; i < ncups; i++) {
    const cup_t* c = &cups[i];
    const unsigned char* tm = find_phase(phases, pn0, c->like_master);
    const unsigned char* tk = find_phase(phases, pn0, c->like_ko);
    unsigned tgroups = 0, tfirst = 0;
    for (int g = 0; g < GROUP_N; g++)
      if (groups[g].parent == c->like_master) { tgroups = groups[g].count; tfirst = groups[g].ids[0]; }
    /* a knockout cup of ours copied from a shipped knockout cup of this list (the Carabao Cup from the FA
       Cup): the template's rounds, which have no Cup mode flag of their own (the list's line sets it) */
    int ko_tpl = 0;
    for (int j = 0; j < ncups && c->groups == 0 && c->master > 177; j++)
      ko_tpl |= cups[j].groups == 0 && cups[j].master == c->like_master && c->like_master == c->like_ko &&
                c->like_master <= 175;
    int festival = c->master>=3831 && c->master<=3835 && c->cid==c->master-659 && tgroups==8;
    int elite = c->master == 15 && c->cid == 8 && c->groups == 2 && tgroups == 8;
    int challenge = c->groups == 5 && c->cid == 1810 && tgroups == 8;
    int caf = c->groups == 4 && (c->cid == 1804 || c->cid == 1805) && tgroups == 8;
    /* the regional championships of tools/fl27_asia_regional.py (AFC, CAF, OFC, CONCACAF; cids
       188-255): up to the template's groups, on one group (3/4), the Asian Cup (nations) or the
       Libertadores (clubs) */
    int asia = c->cid >= 188 && c->cid <= 255 && c->groups && c->groups <= tgroups;
    if (!tm || !tk || (!ko_tpl && (!tm[PLAY_OFF] || !tk[PLAY_OFF])) || (tgroups != c->groups && !elite && !festival && !challenge && !caf && !asia)) {
      logf_("cup %u skipped: template %u/%u is not a playable cup with %u groups",
            c->master, c->like_master, c->like_ko, c->groups);
      continue;
    }
    const unsigned char* em = find_event(events, en0, c->like_master);
    const unsigned char* eg = c->groups ? find_event(events, en0, tfirst) : em;
    const unsigned char* ek = find_event(events, en0, c->like_ko);
    if (!em || !eg || !ek) {
      logf_("cup %u skipped: template %u/%u has no calendar event", c->master, c->like_master, c->like_ko);
      continue;
    }
    const unsigned ours[2] = { c->master, c->ko };
    const unsigned char* like[2] = { tm, tk };
    const int native_ko = c->groups == 0 && c->master <= 177 && c->ko <= 177;
    /* a shipped knockout cup starts on the Libertadores knockout's event (2, the calendar year from
       1 January, the Cup mode hub): its own (event 0, a season from 1 July) put its August-May days
       in the year before the hub, and the Africana's (12) is a fixed 2019 tournament */
    const unsigned char* eko = native_ko || ko_tpl ? find_event(events, en0, 10) : NULL;
    for (int p = 0; p < 2; p++) {          /* a row the table already has for that id is replaced */
      unsigned char* row = (unsigned char*)find_phase(np, pn, ours[p]);
      if (native_ko && row) {   /* shipped knockout cup: its own row (rounds, team count) is right, only the Cup-mode flag is missing */
        row[PLAY_OFF] = 1;
        if (c->master == 1 && c->cid == 1) {
          memset(row + NAME_OFF, 0xff, 8);
          memset(row + INFO_OFF, 0xff, 8);
        }
        continue;
      }
      /* A shipped knockout cup missing from the table (only nine of the catalog's cups have a row of
         their own: the Copa do Brasil and most national cups were not there, so the screen showed them
         with no season and no "Avanzar tiempo"). Its row is cloned from the template like any other cup,
         which is what makes it appear and be played in Cup mode. */
      if (!row) row = np + pn++ * PHASE_SZ;
      memcpy(row, like[p], PHASE_SZ);
      *(uint16_t*)row = (uint16_t)ours[p];
      row[PLAY_OFF] = 1;
      if (native_ko && !(said_clone++ % 64))
        logf_("phases: cup %u (cid %u) has no row of its own; cloned from %u", c->master, c->cid, c->like_master);
      /* the template's name label and League Info lines would show its name and text: without
         them the screens take the cup's own name from its regulation (fl26comptab does the same) */
      memset(row + NAME_OFF, 0xff, 8);
      memset(row + INFO_OFF, 0xff, 8);
    }
    for (unsigned k = 0; k < c->groups; k++) ids[k] = c->master + 1024 * (k + 1);
    for (unsigned k = 0; k < c->groups + 2; k++) {   /* native KO cups keep their phase row, with event 2 (eko above) */
      unsigned id = k == 0 ? c->master : k == c->groups + 1 ? c->ko : ids[k - 1];
      const unsigned char* like = eko ? eko : k == 0 ? em : k == c->groups + 1 ? ek : eg;
      unsigned char* row = (unsigned char*)find_event(ne, en, id);
      if (!row) row = ne + en++ * EVENT_SZ;
      memcpy(row, like, EVENT_SZ);
      *(uint16_t*)row = (uint16_t)id;
      /* the AFCON and the AFC Asian Cup kept the Euro's event (13) from their clone; theirs
         is the one of their own native knockout (12), the one the calendar expects */
      if (c->cid == 35 || c->cid == 36) {
        const unsigned char* own = find_event(events, en0, c->ko);
        if (own) {
          *(uint32_t*)(row + 0x10) = *(const uint32_t*)(own + 0x10);
          if (!said_ev) { said_ev = 1; logf_("events: the AFCON and the AFC Asian Cup take their own event %u", *(const uint32_t*)(own + 0x10)); }
        }
      }
    }
    if (c->groups && gn < 127) {
      /* a shipped master (Asian Cup 44) already has a groups row: repoint it at the new
         group count instead of appending a second row the lookup would never reach */
      int grow = -1;
      for (int g = 0; g < GROUP_N; g++) if (ng[g].parent == c->master) { grow = g; break; }
      if (grow >= 0) { ng[grow].ids = ids; ng[grow].count = c->groups; }
      else { ng[gn].parent = c->master; ng[gn].ids = ids; ng[gn].count = c->groups; gn++; }
    }
    ids += c->groups;
    added++;
    logf_("cup %u/%u added, cloned from %u/%u (%u groups)%s", c->master, c->ko, c->like_master, c->like_ko, c->groups,
          ko_tpl ? ", a shipped knockout's rounds, dated as it from the Cup mode hub" : "");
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
  logf_("installed: %d cup(s), phase table %d entries, group table %d, calendar events %d, %d two-table screen(s)",
        added, pn, gn, en, g_nscreens + 1);
  int sw = put_evswitch(base, events, en0, ne, en);
  if (sw) logf_("events: the switch at %#x is not as expected (%d); every mode reads the extended table", 0x157e77du, sw);
  else logf_("events: the extended table in Cup mode only; any other mode reads the game's %d rows", en0);
  return 0;
}

/* The draw. Cup mode fills the groups from the Groupings screen (0x140b30610 runs the draw
 * 0x140b31840), which a cup of ours never opens: its groups reach the season with no slots and
 * no clubs, so nothing is ever scheduled. 0x14126be60 hands each regulation its clubs (the cup's
 * entries are still on the group stage row when it starts, and it clears them); 0x14126f000 then
 * copies the regulations into the season. So the entries are kept at the first and dealt into the
 * groups at the second: pots in entry order (first quarter pot 1), shuffled, one per group, and
 * the user's club (0x1436f9dc0 -> +0x1d5cc) is put in place of the last one if it is missing.
 * A club is stored as id << 14 | position in the draw, as the game's own draw leaves it. */
#define ASSIGN_RVA   0x126be60u
#define START_RVA    0x126f000u
#define USER_RVA     0x36f9dc0u
#define USER_TEAM    0x1d5ccu
#define EMPTY_RVA    0x351ae44u
#define REC_SZ       0x314u
#define TEAMS_OFF    0x170u
#define SLOTS_OFF    0x30au
#define TEAM_MAX     48

static cup_t g_cups[MAX_CUPS];
static int g_ncups;
static uintptr_t g_base;
#include "fl26layout.h"
static uint32_t g_held[MAX_CUPS][TEAM_MAX];
static int g_nheld[MAX_CUPS];
static uint32_t g_grp[MAX_CUPS][MAX_GROUPS][TEAM_MAX];
static int g_ngrp[MAX_CUPS][MAX_GROUPS];

static unsigned char* find_reg(unsigned char* session, unsigned id)
{
  unsigned char* b = *(unsigned char**)(session + 0x48);
  unsigned char* e = *(unsigned char**)(session + 0x50);
  for (unsigned char* r = b; r && r < e; r += REC_SZ)
    if (*(uint16_t*)r == id) return r;
  return NULL;
}

static unsigned slots_of(const unsigned char* r) { return *(const uint16_t*)(r + SLOTS_OFF) & 0x7f; }

static uint32_t user_team(void)
{
  unsigned char* user = *(unsigned char**)(g_base + USER_RVA);
  if (!user) return 0xffffffffu;
  return *(uint32_t*)(user + USER_TEAM);
}

/* The clubs Cup mode picked, the user's included: 0x14126be60 reads them with 0x140adf660 from
 * `lea rcx, [r15 + disp]` at 0x14126bf97 (r15 = [owner + 0x48], the disp as fl26caps left it):
 * from +0x120, 32 rows of 0xc4 bytes, {u16 regulation, ..., u32 club[48] at +4}. */
#define OWNER_RVA    0x3705e10u
#define SETUP_LEA    0x126bf97u
#define SETUP_ROWS   0x120u
#define SETUP_ROW    0xc4u

static unsigned char* setup_rows(void)
{
  const unsigned char* ins = (const unsigned char*)(g_base + SETUP_LEA);
  if (ins[0] != 0x49 || ins[1] != 0x8d || ins[2] != 0x8f) return NULL;
  uintptr_t owner = *(uintptr_t*)(g_base + OWNER_RVA);
  if (!owner) return NULL;
  unsigned char* block = *(unsigned char**)(owner + 0x48);
  if (!block) return NULL;
  return block + *(const int32_t*)(ins + 3) + SETUP_ROWS;
}

static unsigned char* setup_row(unsigned id, int say)
{
  unsigned char* s = setup_rows();
  if (!s) return NULL;
  uint32_t empty = *(uint32_t*)(g_base + EMPTY_RVA) & 0xffffc000u;
  char line[512];
  size_t q = 0;
  unsigned char* hit = NULL;
  for (int e = 0; e < 32; e++) {
    unsigned char* r = s + e * SETUP_ROW;
    int n = 0;
    for (int k = 0; k < TEAM_MAX; k++) n += (*(uint32_t*)(r + 4 + 4 * k) & 0xffffc000u) != empty;
    if (*(uint16_t*)r && *(uint16_t*)r != 0xffff && q < sizeof line - 24)
      q += (size_t)snprintf(line + q, sizeof line - q, " %u:%d", *(uint16_t*)r, n);
    if (*(uint16_t*)r == id) hit = r;
  }
  if (say) logf_("draw: picked-club rows (regulation:clubs):%s", q ? line : " none");
  return hit;
}

static int cup_mode(void);

/* The national cups' fields (fl26cupnations.txt, one "nations <cup reg> <id> ..." line a
   cup): the draw screen writes its picks under the regulation of the cup it shows, and a cup
   of ours has no row there, so the groups reached the season empty. With this list the groups
   are dealt at ASSIGN, before the season copies them, and the native loop creates their team
   records. */
static unsigned g_nat[MAX_CUPS][TEAM_MAX];
static int g_nnat[MAX_CUPS];
static uint32_t g_senior[2][64];
static int g_nsenior[2];
#include "fl27intercontinental.h"
static uint8_t g_ic_conf[0x40000];
static uint8_t g_acle_place[0x40000];

static void read_nations(void)
{
  char path[MAX_PATH + 32], line[4096];
  memset(g_ic_conf,0,sizeof g_ic_conf);
  snprintf(path,sizeof path,"%sfl26icclubs.txt",g_dir);
  FILE* index=fopen(path,"r");
  if(index) {
    unsigned club,conf,count=0;
    while(fgets(line,sizeof line,index)) {
      if(sscanf(line,"%u %u",&club,&conf)!=2 || !club || club>=0x3ffff || conf<2 || conf>7) continue;
      g_ic_conf[club]=(uint8_t)conf;
      count++;
    }
    fclose(index);
    logf_("Intercontinental: %u club confederations available before ASSIGN",count);
  }
  memset(g_acle_place, 0, sizeof g_acle_place);
  memset(g_nnat, 0, sizeof g_nnat);
  memset(g_nsenior, 0, sizeof g_nsenior);
  snprintf(path, sizeof path, "%sfl26world.txt", g_dir);
  FILE* world = fopen(path, "r");
  if (world) {
    while (fgets(line, sizeof line, world)) {
      int slot, used = 0;
      if (sscanf(line, " nationals slot=%d teams=%n", &slot, &used) != 1 || !used || (slot != 1 && slot != 4)) continue;
      int s = slot == 1;
      char* p = line + used;
      while (g_nsenior[s] < 64) {
        char* end;
        unsigned long id = strtoul(p, &end, 10);
        if (end == p || !id || id >= 0x3ffff) break;
        g_senior[s][g_nsenior[s]++] = (uint32_t)id << 14;
        if (*end != ',') break;
        p = end + 1;
      }
    }
    fclose(world);
  }
  snprintf(path, sizeof path, "%sfl26cupnations.txt", g_dir);
  FILE* f = fopen(path, "r");
  if (!f) return;
  while (fgets(line, sizeof line, f)) {
    unsigned cup, team, place;
    if (sscanf(line, " acle %u %u", &team, &place) == 2 && team < 0x40000 && place < 32) {
      g_acle_place[team] = (uint8_t)(place + 1);
      continue;
    }
    int used = 0;
    if (sscanf(line, " nations %u %n", &cup, &used) < 1 || !used) continue;
    int i = -1;
    for (int k = 0; k < g_ncups; k++) if (g_cups[k].master == cup) i = k;
    if (i < 0) continue;
    g_nnat[i] = 0;
    for (char* q = line + used; *q && g_nnat[i] < TEAM_MAX;) {
      char* end;
      unsigned long v = strtoul(q, &end, 10);
      if (end == q) { q++; continue; }
      if (v && v < 0x40000) g_nat[i][g_nnat[i]++] = (uint32_t)v << 14;
      q = end;
    }
    logf_("nations: cup %u holds %d national team(s) from the file", cup, g_nnat[i]);
  }
  fclose(f);
}

static uint32_t cup_user(void);

static int club_at(const uint32_t* t, int n, uint32_t c);

#include "fl27acle_draw.h"
#define ACLE_MAX 64
static uint32_t g_acle_preview[ACLE_MAX];
static unsigned char g_acle_rows[ACLE_MAX][0x690];
static int g_acle_visible, g_acle_live;
static int g_acle_count = 32, g_acle_groups = 2, g_acle_per = 16;

/* The screen lists what the cup holds: 16, 32 or 64 clubs in one or two groups
   (per group a multiple of four). 32 in two groups keeps the AFC's seeding. */
static int acle_shape(int i)
{
  int count = g_nnat[i] ? g_nnat[i] : g_nheld[i];
  int groups = (int)g_cups[i].groups;
  if (!count || count > ACLE_MAX || (groups != 1 && groups != 2) || count % groups) return 0;
  int per = count / groups;
  if (per < 4 || per % 4 || per > 32) return 0;
  g_acle_count = count;
  g_acle_groups = groups;
  g_acle_per = per;
  return 1;
}

static int acle_config(void)
{
  for (int i = 0; i < g_ncups; i++)
    if (acle_master(g_cups[i].master)) {
      int ok = acle_shape(i);
      if (ok) return i;
    }
  return -1;
}

/* The AFC Champions League Two (2285) uses the Elite's private movie, but its
   eight groups of four are laid out eight boxes on two rows. */
static int acl2_config(void)
{
  for (int i = 0; i < g_ncups; i++) {
    if (g_cups[i].master != 2285 || g_cups[i].groups != 8) continue;
    int count = g_nnat[i] ? g_nnat[i] : g_nheld[i];
    if (count != 32) continue;
    g_acle_count = count;
    g_acle_groups = 8;
    g_acle_per = 4;
    return i;
  }
  return -1;
}

/* The order the screen shows is the one registered: it is made once per field and kept, so a
   redraw (the cursor moving over the boxes) neither re-sorts nor changes what the user saw. */
static uint32_t g_preview_pool[ACLE_MAX], g_preview_user;
static int g_preview_config, g_preview_count, g_preview_groups;

static int acle_field_changed(int config)
{
  const uint32_t* pool = g_nnat[config] ? g_nat[config] : g_held[config];
  return !g_acle_visible || config != g_preview_config || g_acle_count != g_preview_count ||
         g_acle_groups != g_preview_groups || g_preview_user != cup_user() ||
         memcmp(pool, g_preview_pool, (size_t)g_acle_count * sizeof *pool);
}

static void acle_field(uint32_t* draw, const uint32_t* field, uint32_t user)
{
  memcpy(draw, field, (size_t)g_acle_count * sizeof *draw);
  if (user != 0xffffffffu && (user >> 14)) {
    int j = club_at(draw, g_acle_count, user);
    if (j < 0) j = g_acle_place[user >> 14] ? g_acle_place[user >> 14] - 1 : g_acle_count - 1;
    draw[j] = user;
  }
}

static int g_acle_render, g_acle_names;

static void acle_shuffle(uint32_t* draw, uint32_t seed)
{
  for (int g = 0; g < g_acle_groups; g++) {
    uint32_t* block = draw + g * g_acle_per;
    for (int i = g_acle_per - 1; i > 0; i--) {
      seed = seed * 1664525u + 1013904223u;
      int j = (int)((seed >> 8) % (unsigned)(i + 1));
      uint32_t t = block[i]; block[i] = block[j]; block[j] = t;
    }
  }
}

static void acle_preview(int config)
{
  uint32_t user = cup_user();
  const uint32_t* pool = g_nnat[config] ? g_nat[config] : g_held[config];
  g_preview_config = config;
  g_preview_count = g_acle_count;
  g_preview_groups = g_acle_groups;
  g_preview_user = user;
  memcpy(g_preview_pool, pool, (size_t)g_acle_count * sizeof *pool);
  acle_field(g_acle_preview, pool, user);
  if (g_acle_count == 32 && g_acle_groups == 2) acle_draw(g_acle_preview, GetTickCount());
  else acle_shuffle(g_acle_preview, GetTickCount());
  g_acle_visible = 1;
  g_acle_names = 0;
  for (int i=0; i<g_acle_count; i++) {
    unsigned char* rec = g_acle_rows[i];
    uint32_t h = g_acle_preview[i];
    *(uint32_t*)rec = (h & 0xffffc000u) | i;
    rec[0x41d] = (h>>14)==(user>>14) ? 0 : 0xff;
    snprintf((char*)rec+4, 72, "Club %u", h>>14);
  }
  char path[MAX_PATH+32], line[384];
  snprintf(path, sizeof path, "%sfl27acleteams.txt", g_dir);
  FILE* file = fopen(path,"rb");
  if (file) {
    while (fgets(line,sizeof line,file)) {
      char* end;
      unsigned long id = strtoul(line,&end,10);
      if (!id || id>=0x40000 || *end!='\t') continue;
      int i = club_at(g_acle_preview,g_acle_count,(uint32_t)id<<14);
      if (i<0) continue;
      end++;
      size_t n = strcspn(end,"\r\n");
      if (!n || n>=72) continue;
      memcpy(g_acle_rows[i]+4,end,n);
      g_acle_rows[i][4+n]=0;
      g_acle_names++;
    }
    fclose(file);
  }
  logf_("ACLE: native draw user=%u clubs=%d groups=%d per=%d first=%u names=%d", user>>14,
        g_acle_count, g_acle_groups, g_acle_per, g_acle_preview[0]>>14, g_acle_names);
}

static void acle_assign(uint32_t* draw, const uint32_t* field, uint32_t user)
{
  acle_field(draw, field, user);
  int same = g_acle_visible;
  for (int j = 0; same && j < g_acle_count; j++) {
    int k = 0;
    while (k < g_acle_count && (g_acle_preview[k] >> 14) != (draw[j] >> 14)) k++;
    same = k < g_acle_count;
  }
  if (same) memcpy(draw, g_acle_preview, (size_t)g_acle_count * sizeof *draw);
  else if (g_acle_count == 32 && g_acle_groups == 2) acle_draw(draw, GetTickCount());
  else acle_shuffle(draw, GetTickCount());
  g_acle_visible = 0;
}

static void prepare_group_rows(unsigned char* session, int i)
{
  const cup_t* c = &g_cups[i];
  unsigned char* rows = setup_rows();
  unsigned char *reg[8], *dst[8];
  uint32_t field[ACLE_MAX], draw[ACLE_MAX] = {0};
  uint32_t empty = *(uint32_t*)(g_base + EMPTY_RVA);
  uint32_t user = cup_user();
  int free_row = 0;
  int world = c->master == 33790 && c->cid == 3161;
  int on_screen = acle_master(c->master);
  int per = 4, count = world ? 32 : 24;
  if (on_screen) {
    int groups = (int)c->groups;
    count = g_nnat[i] ? g_nnat[i] : g_nheld[i];
    if (groups < 1 || groups > 2 || count > ACLE_MAX || count % groups) return;
    per = count / groups;
    if (per < 4 || per % 4 || per > 32) return;
  }
  if (!rows || (unsigned)count != c->groups * (unsigned)per) return;
  const uint32_t* pool = g_nnat[i] == count ? g_nat[i] : g_held[i];
  if (g_nnat[i] != count && g_nheld[i] != count) return;
  for (int j = 0; j < count; j++) {
    field[j] = pool[j] & 0xffffc000u;
    if (!field[j] || field[j] == (empty & 0xffffc000u) || club_at(field, j, field[j]) >= 0) return;
  }
  int s = c->cid == 36;
  int eligible = world || on_screen ? 0 : g_nsenior[s];
  if (eligible >= 24) {
    if (user != 0xffffffffu && club_at(g_senior[s], eligible, user) < 0) {
      logf_("draw: cup %u user %u outside senior pool", c->master, user >> 14);
      return;
    }
    for (int j = 0, next = 0; j < count; j++) {
      if (club_at(g_senior[s], eligible, field[j]) >= 0) continue;
      while (next < eligible && club_at(field, count, g_senior[s][next]) >= 0) next++;
      if (next == eligible) return;
      field[j] = g_senior[s][next++];
    }
  }
  for (int g = 0; g < count / per; g++) {
    unsigned id = c->master + 1024u * (g + 1);
    reg[g] = find_reg(session, id);
    if (!reg[g]) return;
    dst[g] = setup_row(id, 0);
    unsigned char* src = dst[g] ? dst[g] : setup_row(c->like_master + 1024u * (g + 1), 0);
    if (!dst[g]) {
      while (free_row < 32) {
        unsigned char* r = rows + SETUP_ROW * free_row++;
        uint16_t key = *(uint16_t*)r;
        if (!key || key == 0xffff) { dst[g] = r; break; }
      }
      if (!dst[g]) return;
    }
    for (int k = 0, n = 0; !on_screen && src && k < TEAM_MAX && n < 4; k++) {
      uint32_t h = *(uint32_t*)(src + 4 + 4 * k);
      if (!(h >> 14) || (h >> 14) == (empty >> 14)) continue;
      int j = g * 4 + n++;
      int valid = eligible >= 24 ? club_at(g_senior[s], eligible, h) >= 0 : club_at(field, count, h) >= 0;
      if ((valid || (h >> 14) == (user >> 14)) && club_at(draw, j, h) < 0)
        draw[j] = h;
    }
  }
  if (on_screen) {
    acle_assign(draw, field, user);
    for (int g = (int)c->groups + 1; g <= 8; g++) {
      unsigned char* row = setup_row(c->master + 1024*g, 0);
      if (row) memset(row, 0xff, SETUP_ROW);
    }
  }
  if (user != 0xffffffffu && club_at(draw, count, user) < 0) {
    int j = club_at(field, count, user);
    if (j < 0 || draw[j]) {
      j = count - 1;
      while (j && draw[j]) j--;
    }
    draw[j] = user;
  }
  for (int j = 0, next = 0; j < count; j++) {
    if (!draw[j]) {
      while (next < count && club_at(draw, count, field[next]) >= 0) next++;
      if (next == count) return;
      draw[j] = field[next++];
    }
    if ((draw[j] >> 14) == (user >> 14)) draw[j] = user;
  }
  for (int g = 0; g < count / per; g++) {
    uint32_t* four = draw + per * g;
    *(uint16_t*)dst[g] = *(uint16_t*)reg[g];
    for (int k = 0; k < TEAM_MAX; k++) *(uint32_t*)(dst[g] + 4 + 4 * k) = k < per ? four[k] : empty;
    uint16_t* slots = (uint16_t*)(reg[g] + SLOTS_OFF);
    *slots = (*slots & ~0x7fu) | per;
    logf_("draw: native row %u parent=%u: %u %u %u %u", *(uint16_t*)reg[g], *(uint16_t*)(reg[g] + 0x76),
          four[0] >> 14, four[1] >> 14, four[2] >> 14, four[3] >> 14);
  }
}

/* The Intercontinental's six seeded places, in the order fl26swiss's ic_pair plays them:
 * 2 AFC vs 1 OFC, 0 CAF against that winner, 3 CONMEBOL vs 4 CONCACAF in the Derby of the
 * Americas, then the Challenger Cup, and 5 UEFA straight into the final. The user's club
 * takes its own confederation's place; with no confederation read it keeps a seeded place
 * it already holds, else the old first place. */
static int ic_slot_for_confed(int conf)
{
  switch (conf) {
    case 5: return 0;   /* CAF */
    case 7: return 1;   /* OFC: the opening tie */
    case 3: return 2;   /* AFC */
    case 4: return 3;   /* CONMEBOL: the Derby of the Americas */
    case 6: return 4;   /* CONCACAF: the Derby of the Americas */
    case 2: return 5;   /* UEFA: straight into the final */
    default: return 0;
  }
}

static const char* ic_stage_for_slot(int slot)
{
  switch (slot) {
    case 2:
    case 1: return "opening tie";
    case 0: return "African-Asian-Pacific Cup";
    case 3:
    case 4: return "Derby of the Americas";
    case 5: return "final";
    default: return "unknown";
  }
}

typedef int (*club_confed_fn)(uint32_t);
static int ic_user_confed(uint32_t user)
{
  if(g_ic_conf[user>>14]) return g_ic_conf[user>>14];
  HMODULE m = GetModuleHandleA("fl26swiss.dll");
  club_confed_fn fn = m ? (club_confed_fn)(void*)GetProcAddress(m, "fl26_swiss_club_confed") : NULL;
  return fn ? fn(user) : 0;
}

static int ic_place(uint32_t* field, int n, uint32_t user, int conf)
{
  if (!field || n != 6 || !(user >> 14) || (user>>14)==0x3ffff) return -1;
  int at = club_at(field, n, user);
  int slot = conf >= 2 && conf <= 7 ? ic_slot_for_confed(conf) : at >= 0 ? at : 0;
  if (at < 0) field[slot] = user;
  else if (at != slot) {
    field[at] = field[slot];
    field[slot] = user;
  }
  return slot;
}

__declspec(dllexport) int fl26_cupmode_ic_place(uint32_t* field, int n, uint32_t user, int conf)
{
  return ic_place(field, n, user, conf);
}

static int co_count(unsigned id)
{
  return id==126?36:id==539?20:(id==530 || id==531 || id==533 || id==535)?8:0;
}

static int prepare_finalists(unsigned id, int n)
{
  unsigned char* rows = setup_rows();
  if (!rows) return 0;
  unsigned char* row = setup_row(id, 0);
  int i = 0;
  while (i < g_ncups && g_cups[i].master != id) i++;
  if (i == g_ncups || g_nnat[i] != n) return 0;
  if (!row) for (int j = 0; j < 32; j++) {
    unsigned char* r = rows + SETUP_ROW * j;
    if (*(uint16_t*)r && *(uint16_t*)r != 0xffff) continue;
    row = r;
    *(uint16_t*)row = id;
    memset(row + 4, 0xff, TEAM_MAX * 4);
    break;
  }
  if (!row) return 0;
  uint32_t* picks = (uint32_t*)(row + 4);
  uint32_t field[TEAM_MAX], user = cup_user(), empty = *(uint32_t*)(g_base + EMPTY_RVA);
  int used = 0;
  for (int j = 0; id != 1 && !co_count(id) && j < TEAM_MAX && used < n; j++) {
    uint32_t h = picks[j];
    if ((h >> 14) && (h >> 14) != (empty >> 14) && club_at(field, used, h) < 0) field[used++] = h;
  }
  for (int j = 0; j < n && used < n; j++) {
    uint32_t h = g_nat[i][j];
    if (club_at(field, used, h) < 0) field[used++] = h;
  }
  if (used != n) return 0;
  if (user != 0xffffffffu) {
    if (id == 1 && n == 6) {
      int conf = ic_user_confed(user);
      int slot = ic_place(field, n, user, conf);
      logf_("Intercontinental: user %u confed %d takes place %d (%s)", user >> 14, conf, slot,
            ic_stage_for_slot(slot));
    } else {
      int k = club_at(field, n, user);
      field[k < 0 ? 0 : k] = user;
    }
  }
  for (int j = 0; j < TEAM_MAX; j++) picks[j] = j < n ? field[j] : empty;
  logf_("draw: reg %u prepared %d clubs, user at %d", id, n, club_at(field, n, user));
  return 1;
}

static int finalist_count(unsigned id)
{
  if (co_count(id)) return co_count(id);
  if (id==532 || id==534 || (id>=536 && id<=538)) return 2;
  if (id == 1) return 6;
  return id == 33791 || id == 2361 || (id >= 2418 && id <= 2421) ? 2 : 0;
}

static void prepare_fa_row(unsigned char* row, const uint32_t* entries, int n);

static int big_has(unsigned reg);
static int big_fill(unsigned char* session, const cup_t* c, int i, uint32_t empty);
static int kcup_takes(unsigned reg);

static int u15_active;
static int u15_group(unsigned reg)
{
  if (reg < 3831) return -1;
  unsigned block=(reg-3831)%1024, row=(reg-3831)/1024;
  if (block>=5 || !row || row>(block<3?8:block==3?5:3)) return -1;
  return (int)(block==4?29:block*8)+row-1;
}

static int u15_prepare(unsigned char* session)
{
  if (!find_reg(session,3831)) return 0;
  unsigned char* rows=setup_rows();
  uint32_t field[189], user=cup_user();
  unsigned char* regs[32];
  int n=0, group=0;
  if (!rows) return 0;
  for (int b=0;b<5;b++) {
    int i=0, count=b<3?48:b==3?30:15, per=b==4?5:6;
    while (i<g_ncups && g_cups[i].master!=3831u+b) i++;
    if (i==g_ncups || g_nnat[i]!=count) return 0;
    for (int j=0;j<count;j++) {
      uint32_t h=g_nat[i][j];
      if (!h || club_at(field,n,h)>=0) return 0;
      field[n++]=(h>>14)==(user>>14)?user:h;
      if (j%per) continue;
      unsigned char* r=find_reg(session,3831+b+1024*(1+j/per));
      if (!r || *(uint16_t*)(r+0x76)!=3831+b) {
        logf_("U15: session missing group %d of block %d",1+j/per,b+1);
        return 0;
      }
      regs[group++]=r;
    }
  }
  if (n!=189 || group!=32 || club_at(field,n,user)<0) return 0;
  for (int b=0;b<5;b++) {
    unsigned char* r=find_reg(session,3831+b);
    if (r) *(uint16_t*)(r+SLOTS_OFF)&=~0x7fu;
  }
  for (int g=0,k=0;g<32;g++) {
    int per=g<29?6:5;
    unsigned char* row=rows+g*SETUP_ROW;
    memset(row,0xff,SETUP_ROW);
    *(uint16_t*)row=*(uint16_t*)regs[g];
    memcpy(row+4,field+k,per*sizeof *field);
    k+=per;
    uint16_t* count=(uint16_t*)(regs[g]+SLOTS_OFF);
    *count=(*count&~0x7fu)|per;
  }
  logf_("U15: single draw, 32 groups, 189 teams, user=%u",user>>14);
  return 1;
}

static int u15_start(unsigned char* session)
{
  uint32_t field[189];
  int count=0;
  for (int b=0;b<5;b++) {
    int per=b==4?5:6;
    for (int j=1;j<=(b<3?8:b==3?5:3);j++) {
      unsigned char* r=find_reg(session,3831+b+1024*j);
      if (!r || slots_of(r)!=(unsigned)per) return 0;
      for (int i=0;i<per;i++) {
        uint32_t h=*(uint32_t*)(r+TEAMS_OFF+4*i);
        if (!(h>>14) || (h>>14)==0x3ffff || club_at(field,count,h)>=0) return 0;
        field[count++]=h;
      }
    }
  }
  if (count!=189 || club_at(field,count,cup_user())<0) return 0;
  for (int b=0;b<5;b++)
    for (int j=1;j<=(b<3?8:b==3?5:3);j++)
      find_reg(session,3831+b+1024*j)[0x305]|=1;
  logf_("U15: START 189 distinct teams, 32 groups active");
  return 1;
}

static unsigned g_big_pending;
static void on_assign(unsigned char* session)
{
  if (!cup_mode()) return;
  uint32_t empty = *(uint32_t*)(g_base + EMPTY_RVA) & 0xffffc000u;
  g_big_pending=0;
  u15_active=u15_prepare(session);
  if (u15_active) return;
  for (int i = 0; i < g_ncups; i++) {
    unsigned char* m = find_reg(session, g_cups[i].master);
    g_nheld[i] = 0;
    if (!m) continue;
    unsigned n = slots_of(m);
    for (unsigned k = 0; k < n && k < TEAM_MAX; k++) {
      uint32_t t = *(uint32_t*)(m + TEAMS_OFF + 4 * k) & 0xffffc000u;
      if (t != empty) g_held[i][g_nheld[i]++] = t;
    }
    logf_("draw: cup %u holds %d entries", g_cups[i].master, g_nheld[i]);
    /* A cup of more than 48 clubs (the Carabao's 92): its list is dealt here, before ASSIGN's own
       registration loop reads the regulation -- filling it at START was too late, the loop had run
       and no team record existed (0 of 92 found). */
    if (cup_mode() && big_has(g_cups[i].master) && kcup_takes(g_cups[i].master)) {
      if (big_fill(session, &g_cups[i], i, empty)) g_big_pending=g_cups[i].master;
      continue;
    }
    if (g_cups[i].cid == 8 || g_cups[i].cid == 35 || g_cups[i].cid == 36 || g_cups[i].cid == 3161) {
      prepare_group_rows(session, i);
      continue;
    }
    int finalists = finalist_count(g_cups[i].master);
    if (finalists && prepare_finalists(g_cups[i].master, finalists)) {
      uint16_t* slots = (uint16_t*)(m + SLOTS_OFF);
      *slots = (*slots & ~0x7fu) | finalists;
      if (co_count(g_cups[i].master) || (g_cups[i].master>=530 && g_cups[i].master<=539)) *(uint32_t*)(m+0x84)=3;
      continue;
    }
    for (unsigned g = 0; g < g_cups[i].groups; g++) {
      g_ngrp[i][g] = 0;
      unsigned char* gr = setup_row(g_cups[i].master + 1024 * (g + 1), 0);
      if (!gr) continue;
      for (int k = 0; k < TEAM_MAX; k++) {
        uint32_t t = *(uint32_t*)(gr + 4 + 4 * k) & 0xffffc000u;
        if (t != empty) g_grp[i][g][g_ngrp[i][g]++] = t;
      }
    }
    unsigned char* row = setup_row(g_cups[i].master, 1);
    if (g_cups[i].master == 23 && g_cups[i].cid == 15 && !g_cups[i].groups && n == 44) {
      prepare_fa_row(row, g_held[i], g_nheld[i]);
      logf_("draw: FA Cup kind %u, parent %u, %u slots", *(uint32_t*)(m + 0x84), *(uint16_t*)(m + 0x76), n);
      continue;
    }
    if (!row) {
      /* the draw screen writes the picks under the regulation of the cup it shows (the
         Euro's group stage for the AFCON): one row per group, four clubs each */
      row = setup_row(g_cups[i].like_master, 1);
      if (row) logf_("draw: cup %u takes its picked clubs from reg %u's row", g_cups[i].master, g_cups[i].like_master);
    }
    uint32_t picked[TEAM_MAX];
    int picked_at[TEAM_MAX];
    int np = 0;
    char line[512];
    size_t q = 0;
    if (row) {
      for (int k = 0; k < TEAM_MAX; k++) {
        uint32_t t = *(uint32_t*)(row + 4 + 4 * k) & 0xffffc000u;
        if (t == empty || !t) continue;
        picked_at[np] = k;
        picked[np++] = t;
        if (q < sizeof line - 16) q += (size_t)snprintf(line + q, sizeof line - q, " %u", t >> 14);
      }
    }
    if (!np) {
      logf_("draw: cup %u has no row in the picked clubs", g_cups[i].master);
      continue;
    }
    logf_("draw: cup %u picked %d club(s):%s", g_cups[i].master, np, np ? line : " none");
    {
      /* The picked row stores masked handles (id<<14); the assign step flags the user's
         team record by comparing the whole handle with the user team, so write the user's
         full handle into its row entry before the game's assign runs. */
      uint32_t uf = user_team();
      if (uf == 0xffffffffu) uf = cup_user();  /* national cups: no global yet, the setup list has it */
      if (uf != 0xffffffffu) {
        uint32_t um = uf & 0xffffc000u;
        int at = -1;
        for (int k = 0; k < np; k++) if ((picked[k] & 0xffffc000u) == um) { at = k; break; }
        if (at < 0 && np > 0) { at = np - 1; picked[at] = um; }
        if (at >= 0 && row) {   /* the picks came from the template's group rows: no row to write */
          *(uint32_t*)(row + 4 + 4 * picked_at[at]) = uf;  /* the row may have gaps before it */
          logf_("draw: cup %u user=0x%x full in picked row at %d", g_cups[i].master, uf, at);
        }
      } else {
        logf_("draw: cup %u: user_team unavailable at assign", g_cups[i].master);
      }
    }
    if (np >= g_nheld[i]) {
      memcpy(g_held[i], picked, np * sizeof picked[0]);
      g_nheld[i] = np;
      continue;
    }
    for (int k = 0; k < np; k++) {
      int have = 0;
      for (int j = 0; j < g_nheld[i]; j++) have |= g_held[i][j] == picked[k];
      if (have) continue;
      int last = g_nheld[i] - 1;
      for (int j = last; j >= 0; j--) {
        int also = 0;
        for (int p = 0; p < np; p++) also |= picked[p] == g_held[i][j];
        if (!also) { last = j; break; }
      }
      logf_("draw: cup %u: club %u picked, in place of %u", g_cups[i].master, picked[k] >> 14, g_held[i][last] >> 14);
      g_held[i][last] = picked[k];
    }
  }
}

/* the groups as the game drew them, for tools/fl27_cupmode_check.py */
static void list_groups(const cup_t* c, unsigned char** reg)
{
  for (unsigned g = 0; g < c->groups; g++) {
    char line[256];
    size_t q = 0;
    line[0] = 0;
    for (unsigned k = 0; k < slots_of(reg[g]) && k < TEAM_MAX && q < sizeof line - 12; k++)
      q += (size_t)snprintf(line + q, sizeof line - q, " %u", *(uint32_t*)(reg[g] + TEAMS_OFF + 4 * k) >> 14);
    logf_("draw: cup %u group %u (drawn by the game):%s", c->master, g + 1, line);
  }
}

#define TEAM_REC     0x690u
#define TEAM_USER    0x41du

/* ASSIGN builds the session's list of 0x690-byte team records; START copies it to the season. */
/* A knockout's slots from the picked row: a club is id << 14 | its place in the season's team
   table, and the game finds its record by that place alone (0x1414bca80: table[handle & 0x3fff],
   then checks the id). The picked row keeps the id only (place 0): every club in place 0 pointed
   at one record and the matches were simulated. Slot k gets place k, as a group's slot gets
   g * per + s; the user's club is forced in (last slot when it was not picked) the same way */
static int ko_fill(uint32_t* out, const uint32_t* row, int n, uint32_t empty, uint32_t user)
{
  int nf = 0;
  for (int k = 0; k < n && nf < TEAM_MAX; k++)
    if ((row[k] & 0xffffc000u) != empty) out[nf++] = row[k] & 0xffffc000u;
  if (user != 0xffffffffu && (user & 0xffffc000u) != empty) {
    uint32_t um = user & 0xffffc000u;
    int k = 0;
    while (k < nf && out[k] != um) k++;
    if (nf && k == nf) out[nf - 1] = um;
  }
  for (int k = 0; k < nf; k++) out[k] |= (uint32_t)k;
  return nf;
}

__declspec(dllexport) int fl26_cupmode_ko_fill(uint32_t* out, const uint32_t* row, int n, uint32_t empty, uint32_t user)
{
  return ko_fill(out, row, n, empty, user);
}

/* ---- Cup mode cups of more than 48 clubs (64, 92 ...): fl26cupbig.txt ----
 * Cup mode picks at most 48 clubs (0x140adf660: k < 0x30) and the game's knockout builder makes 16 ties
 * a round record (0x1413f49f0), so a bigger cup is played by fl26swiss's staged cup (kcup), which says it
 * takes one with fl26_swiss_kcup_cupmode(reg). Its clubs come from fl26cupbig.txt
 * (tools/fl27_cupmode_big.py), league by league, `big <cup reg> <league reg> <team id> ...`, the top
 * division first. At the start of the season the cup's regulation gets the user's club, the picked ones
 * and then the list's. ASSIGN uses an extended 96-place buffer for its indexed writes.
 * The second list at +0x234 and the field at +0x230 belong to the game.
 * START makes a team record for each. Once START has copied them to the season's team table (its call of
 * 0x141269090: at 0x14126f770 on one path, the one Cup mode takes, and at 0x14126f976 on the other, both
 * with rcx = the session), the regulation keeps its record but no slot, so the game's builder makes
 * nothing and the kcup makes every round, reading the clubs from fl26_cupmode_big_clubs. */
#define BIG_MAX     102
#define BIG_LG      8
#define BIG_CUPS    8
#define TLIST_CALL  0x126f976u
#define TLIST_CALL2 0x126f770u
#define TLIST_FN    0x1269090u
#define TEAM_REC_FN 0x14bca80u
#define USERS_OFF   0x8cu
typedef struct { unsigned reg; int capacity, nlg; uint16_t lg[BIG_LG]; int n[BIG_LG]; uint32_t id[BIG_LG][BIG_MAX]; } big_t;
static big_t g_big[BIG_CUPS];
static int g_nbig;
static int g_ic_ready;
static unsigned g_big_live;              /* the big cup this Cup mode season holds, else 0 */
#define BIG_FIELD 128
#define WIDE_SLOTS (2 * TEAM_MAX)
static int g_register_extra, g_extra_ok, g_wide_ready;
static unsigned g_wide_written;
static unsigned char* g_wide_owner;
static _Alignas(8) unsigned char g_wide_record[REC_SZ];
_Static_assert(TEAMS_OFF + WIDE_SLOTS * sizeof(uint32_t) <= SLOTS_OFF, "extended list size");
static uint32_t g_big_h[BIG_FIELD];        /* its clubs: full handles */
static uint16_t g_big_lg[BIG_FIELD];       /* the league line of each (0: a club of no line) */
static int g_big_n;
static unsigned big_slots(void) { return g_big_n > WIDE_SLOTS ? WIDE_SLOTS : (unsigned)g_big_n; }
static uint32_t g_big_user;                /* the user's club, first in the list, else 0 */

static void read_cupbig(void)
{
  char path[MAX_PATH + 32];
  static char line[8192];
  snprintf(path, sizeof path, "%sfl26cupbig.txt", g_dir);
  g_nbig = 0;
  FILE* f = fopen(path, "r");
  if (!f) return;
  while (fgets(line, sizeof line, f)) {
    unsigned cup, lg;
    int used = 0;
    int capacity = sscanf(line, " capacity %u %u", &cup, &lg) == 2;
    if (!capacity && (sscanf(line, " big %u %u %n", &cup, &lg, &used) < 2 || !used)) continue;
    if (!cup || cup > 0xfffe || (!capacity && (!lg || lg > 0xfffe))) continue;
    big_t* b = NULL;
    for (int i = 0; i < g_nbig; i++) if (g_big[i].reg == cup) b = &g_big[i];
    if (!b) {
      if (g_nbig == BIG_CUPS) continue;
      b = &g_big[g_nbig++];
      memset(b, 0, sizeof *b);
      b->reg = cup;
    }
    if (capacity) {
      b->capacity = lg > TEAM_MAX && lg <= WIDE_SLOTS && cup != 31 ? (int)lg : -1;
      continue;
    }
    if (b->nlg == BIG_LG) continue;
    int l = b->nlg++;
    b->lg[l] = (uint16_t)lg;
    for (char* q = line + used; *q && b->n[l] < BIG_MAX;) {
      char* end;
      unsigned long v = strtoul(q, &end, 10);
      if (end == q) { q++; continue; }
      if (v && v < 0x40000) b->id[l][b->n[l]++] = (uint32_t)v;
      q = end;
    }
  }
  fclose(f);
}

static big_t* big_of(unsigned reg)
{
  for (int i = 0; i < g_nbig; i++) if (g_big[i].reg == reg) return &g_big[i];
  return NULL;
}
static int big_has(unsigned reg) { return big_of(reg) != NULL; }

static int club_at(const uint32_t* t, int n, uint32_t c)
{
  for (int k = 0; k < n; k++) if ((t[k] & 0xffffc000u) == (c & 0xffffc000u)) return k;
  return -1;
}

/* the big cup's clubs: the user's first, then the picked ones, then the list's league by league, up to
   cap; out[k] = id << 14 | k, lg[k] the league line naming the club (0: none) */
static int big_list(uint32_t* out, uint16_t* lg, int cap, const big_t* b, const uint32_t* picked, int np,
                    uint32_t empty, uint32_t user)
{
  int n = 0;
  empty &= 0xffffc000u;
  if (user != 0xffffffffu && (user & 0xffffc000u) != empty && cap > 0) { out[n] = user & 0xffffc000u; lg[n++] = 0; }
  for (int k = 0; k < np && n < cap; k++) {
    uint32_t t = picked[k] & 0xffffc000u;
    if (t && t != empty && club_at(out, n, t) < 0) { out[n] = t; lg[n++] = 0; }
  }
  for (int l = 0; l < b->nlg; l++)
    for (int j = 0; j < b->n[l]; j++) {
      uint32_t t = b->id[l][j] << 14;
      int at = club_at(out, n, t);
      if (at >= 0) { if (!lg[at]) lg[at] = b->lg[l]; }
      else if (n < cap) { out[n] = t; lg[n++] = b->lg[l]; }
    }
  for (int k = 0; k < n; k++) out[k] |= (uint32_t)k;
  return n;
}

typedef int (*kcup_cm_t)(unsigned);
/* fl26swiss's kcup plays reg in Cup mode */
static int kcup_takes(unsigned reg)
{
  HMODULE m = GetModuleHandleA("fl26swiss.dll");
  kcup_cm_t f = m ? (kcup_cm_t)(void*)GetProcAddress(m, "fl26_swiss_kcup_cupmode") : NULL;
  return f && f(reg);
}

/* the user's club: user_team(), else the first of the cup's user list (setup + 0x8c, which the Compe
   flow 0x1412ef540 reads; user_team() has none yet at the start of a Cup mode season) */
static uint32_t cup_user(void)
{
  uint32_t empty = *(uint32_t*)(g_base + EMPTY_RVA) & 0xffffc000u;
  uint32_t u = user_team();
  if (u != 0xffffffffu && (u & 0xffffc000u) != empty && (u & 0xffffc000u)) return u;
  const unsigned char* ins = (const unsigned char*)(g_base + SETUP_LEA);
  if (ins[0] != 0x49 || ins[1] != 0x8d || ins[2] != 0x8f) return 0xffffffffu;
  uintptr_t owner = *(uintptr_t*)(g_base + OWNER_RVA);
  unsigned char* block = owner ? *(unsigned char**)(owner + 0x48) : NULL;
  if (!block) return 0xffffffffu;
  uint32_t v = *(uint32_t*)(block + *(const int32_t*)(ins + 3) + USERS_OFF);
  return (v & 0xffffc000u) == empty || !(v & 0xffffc000u) ? 0xffffffffu : v;
}

#define RESET_SLOTS_CALL 0x1266b6eu
#define SET_SLOTS_FN     0x14ca080u
typedef void (*set_slots_t)(unsigned char*, unsigned);

static int fa_field(uint32_t* field, const uint32_t* entries, int n, uint32_t empty)
{
  int count = 0;
  for (int k = 0; k < n; k++) {
    uint32_t h = entries[k];
    if (!(h >> 14) || (h >> 14) == (empty >> 14)) continue;
    if (count == 44 || club_at(field, count, h) >= 0) return 0;
    field[count++] = h;
  }
  return count;
}

static void prepare_fa_row(unsigned char* row, const uint32_t* entries, int n)
{
  if (!row) return;
  uint32_t empty = *(uint32_t*)(g_base + EMPTY_RVA);
  uint32_t* picks = (uint32_t*)(row + 4);
  uint32_t field[44];
  int draw = fa_field(field, picks, TEAM_MAX, empty) != 44;
  if (draw && fa_field(field, entries, n, empty) != 44) return;
  uint32_t user = cup_user();
  if (user != 0xffffffffu) {
    int at = club_at(field, 44, user);
    field[at < 0 ? 43 : at] = user;
  }
  if (draw) {
    uint32_t seed = GetTickCount() | 1u;
    for (int k = 43; k > 0; k--) {
      seed = seed * 1103515245u + 12345u;
      int j = (seed >> 16) % (k + 1);
      uint32_t tmp = field[k]; field[k] = field[j]; field[j] = tmp;
    }
  }
  memcpy(picks, field, sizeof field);
  for (int k = 44; k < TEAM_MAX; k++) picks[k] = empty;
  logf_("draw: FA Cup 44 clubs %s, user %u at %d", draw ? "shuffled" : "kept", user >> 14, club_at(field, 44, user));
}

static uint32_t* bracket_pick(unsigned char* setup, uint32_t* out, const uint16_t* reg, const unsigned* pos)
{
  if (!*pos && setup + SETUP_ROWS == setup_rows() && finalist_count(*reg) && cup_mode()) prepare_finalists(*reg, finalist_count(*reg));
  if (*reg == 23 && !*pos && cup_mode()) {
    big_t* england = big_of(272);
    uint32_t entries[TEAM_MAX];
    int n = 0;
    if (england) for (int l = 0; l < england->nlg; l++) {
      if (england->lg[l] != 17 && england->lg[l] != 79) continue;
      for (int j = 0; j < england->n[l] && n < TEAM_MAX; j++) entries[n++] = england->id[l][j] << 14;
    }
    if (n == 44 && setup + SETUP_ROWS == setup_rows()) {
      unsigned char* row = setup_row(23, 0);
      if (!row) for (int k = 0; k < 32; k++) {
        unsigned char* r = setup + SETUP_ROWS + k * SETUP_ROW;
        if (*(uint16_t*)r != 0xffff && *(uint16_t*)r) continue;
        *(uint16_t*)r = 23;
        for (int j = 0; j < TEAM_MAX; j++) *(uint32_t*)(r + 4 + 4 * j) = *(uint32_t*)(g_base + EMPTY_RVA);
        row = r;
        break;
      }
      prepare_fa_row(row, entries, n);
    }
  }
  typedef uint32_t* (*pick_fn)(unsigned char*, uint32_t*, const uint16_t*, const unsigned*);
  return ((pick_fn)(g_base + 0xadf660u))(setup, out, reg, pos);
}

/* ASSIGN's own picker call (0x14126bf9e): the loop that registers each club asks 0x140adf660 for
   slot k, and that reader stops at 48. A cup of more than 48 clubs is served from the list
   big_fill dealt, with up to 96 indexed entries; Brazil adds the last 32 separately. */
static uint32_t* assign_pick(unsigned char* setup, uint32_t* out, const uint16_t* reg, const unsigned* pos)
{
  typedef uint32_t* (*pick_fn)(unsigned char*, uint32_t*, const uint16_t*, const unsigned*);
  if (cup_mode() && g_big_pending==*reg && *pos < (unsigned)g_big_n) { *out = g_big_h[*pos]; return out; }
  return ((pick_fn)(g_base + 0xadf660u))(setup, out, reg, pos);
}
static int put_call(uint32_t rva, const unsigned char* want, void* target);
typedef void* (*register_club_fn)(void*,uint32_t*,uint32_t*,unsigned char*,void*);
static void* register_club(void* session,uint32_t* result,uint32_t* team,unsigned char* flags,void* empty)
{
  register_club_fn add=(register_club_fn)(g_base+0x1266490u);
  void* ret=add(session,result,team,flags,empty);
  if (g_big_pending!=31 || g_big_n!=BIG_FIELD || g_extra_ok || *team!=g_big_h[WIDE_SLOTS-1] || !cup_mode()) return ret;
  uintptr_t owner=*(uintptr_t*)(g_base+OWNER_RVA);
  void* block=owner ? *(void**)(owner+0x48) : NULL;
  for (int k=WIDE_SLOTS;k<BIG_FIELD;k++) {
    unsigned char zero=0;
    uint32_t club=g_big_h[k], handle=0;
    add(session,&handle,&club,&zero,empty);
    if ((handle>>14)!=(g_big_h[k]>>14)) return ret;
    g_big_h[k]=handle;
    if (block) {
      unsigned char* rec=((unsigned char* (*)(void*,uint64_t))(g_base+TEAM_REC_FN))(block,handle);
      if (rec && (*(uint32_t*)rec>>14)==(handle>>14)) rec[0x41d]=0xff;
    }
  }
  g_extra_ok=1;
  return ret;
}

typedef void (*assign_store_fn)(unsigned char*, unsigned, uint32_t);

static void assign_store(unsigned char* reg, unsigned index, uint32_t handle)
{
  assign_store_fn store=(assign_store_fn)(g_base+0x14ca040u);
  if (!g_big_pending || reg!=g_wide_owner || *(uint16_t*)reg!=g_big_pending || !cup_mode()) {
    store(reg,index,handle);
    return;
  }
  unsigned limit=big_slots();
  uint16_t* slots=(uint16_t*)(reg+SLOTS_OFF);
  if (index!=g_wide_written || index>=limit || (handle>>14)!=(g_big_h[index]>>14)) {
    *slots=(*slots & ~0x7fu) | TEAM_MAX;
    g_wide_written=0;
    return;
  }
  store(g_wide_record,index,handle);
  if (index<TEAM_MAX) store(reg,index,handle);
  g_wide_written++;
  if (g_wide_written==TEAM_MAX) *slots=(*slots & ~0x7fu) | (limit>WIDE_SLOTS?WIDE_SLOTS:limit);
  if (g_wide_written==big_slots()) *slots=(*slots & ~0x7fu) | TEAM_MAX;
}

static int put_assign_pick(void* target)
{
  unsigned char* site = (unsigned char*)(g_base + 0x126bf9eu);
  unsigned char cur[5];
  if (site[0] != 0xe8) return 1;
  memcpy(cur, site, sizeof cur);
  int32_t rel;
  memcpy(&rel, cur + 1, 4);
  if ((uintptr_t)(site + 5) + (intptr_t)rel != (uintptr_t)(g_base + 0xadf660u)) return 2;
  return put_call(0x126bf9eu, cur, target);   /* a near stub: the DLL is out of a 32-bit call's reach */
}

/* This call in ASSIGN zeroes a parentless regulation's count after clearing its handles.
   A knockout (record kind 3) is eligible for the native picked-club loop at 0x14126bf56:
   leave it two slots and that loop creates both team records, players and real handles. */
static void reset_draw_slots(unsigned char* reg, unsigned count)
{
  unsigned id=*(uint16_t*)reg;
  if (!count && id && id==g_big_pending && g_big_n>TEAM_MAX && g_big_n<=BIG_FIELD && cup_mode()) {
    *(uint32_t*)(reg+0x84)=3;
    count=TEAM_MAX;
  }
  unsigned co=(id>=530 && id<=539)?finalist_count(id):co_count(id);
  if (!count && co && cup_mode() && prepare_finalists(*(uint16_t*)reg,co)) {
    *(uint32_t*)(reg+0x84)=3;
    count=co;
  }
  if (!count && *(uint16_t*)reg == 1 && slots_of(reg) == 6 && cup_mode() && prepare_finalists(1, 6))
    count = 6;
  if (!count && *(uint16_t*)reg == 23 && slots_of(reg) == 44 && *(uint32_t*)(reg + 0x84) == 3 && cup_mode()) {
    unsigned char* row = setup_row(23, 0);
    uint32_t field[44];
    if (row && fa_field(field, (uint32_t*)(row + 4), TEAM_MAX, *(uint32_t*)(g_base + EMPTY_RVA)) == 44) {
      count = 44;
      logf_("draw: FA Cup keeps 44 slots for native registration");
    }
  }
  if (!count && slots_of(reg) == 2 && *(uint32_t*)(reg + 0x84) == 3 && cup_mode()) {
    unsigned id = *(uint16_t*)reg;
    for (int i = 0; i < g_ncups; i++) {
      const cup_t* c = &g_cups[i];
      if (c->master != id || c->ko != id || c->groups) continue;
      unsigned char* row = setup_row(id, 0);
      if (!row) break;
      uint32_t* picked = (uint32_t*)(row + 4);
      uint32_t empty = *(uint32_t*)(g_base + EMPTY_RVA);
      uint32_t pair[2];
      int n = 0;
      for (int k = 0; k < TEAM_MAX; k++) {
        uint32_t team = picked[k] & 0xffffc000u;
        if (!team || team == (empty & 0xffffc000u) || club_at(pair, n, team) >= 0) continue;
        if (n == 2) { n++; break; }
        pair[n++] = picked[k];
      }
      for (int k = 0; n < 2 && k < g_nheld[i]; k++) {
        uint32_t team = g_held[i][k];
        if (team && club_at(pair, n, team) < 0) pair[n++] = team;
      }
      if (n != 2) break;
      uint32_t user = cup_user();
      if (user != 0xffffffffu && club_at(pair, n, user) < 0) pair[1] = user;
      memcpy(picked, pair, sizeof pair);
      for (int k = 2; k < TEAM_MAX; k++) picked[k] = empty;
      count = 2;
      logf_("draw: cup %u keeps its two finalists for native team registration: %u %u",
            id, pair[0] >> 14, pair[1] >> 14);
      break;
    }
  }
  ((set_slots_t)(g_base + SET_SLOTS_FN))(reg, count);
}

/* START, a big cup of a Cup mode season: its regulation gets its clubs (1 when it did) */
#include "fl27domdraw.h"

static int big_fill(unsigned char* session, const cup_t* c, int i, uint32_t empty)
{
  big_t* b = big_of(c->master);
  if (!b || !kcup_takes(c->master)) return 0;
  unsigned char* r = find_reg(session, c->master);
  if (!r) return 0;
  uint32_t picked[TEAM_MAX];
  int np = 0;
  unsigned char* row = setup_row(c->master, 0);
  if (row) for (int k = 0; k < TEAM_MAX; k++) picked[np++] = *(uint32_t*)(row + 4 + 4 * k);
  else for (int k = 0; k < g_nheld[i] && k < TEAM_MAX; k++) picked[np++] = g_held[i][k];
  uint32_t user = cup_user();
  int limit=c->master==31 ? BIG_FIELD : b->capacity ? b->capacity : 92;
  if (!g_wide_ready || b->capacity<0 || (limit>WIDE_SLOTS && !g_register_extra)) return 0;
  if (domestic.reg==c->master && (domestic.user>>14)==(user>>14)) np=0;
  int n = big_list(g_big_h, g_big_lg, limit, b, picked, np, empty, user);
  if (n!=limit) return 0;
  unsigned slots=TEAM_MAX;
  g_wide_owner=r;
  g_wide_written=0;
  memset(g_wide_record,0,sizeof g_wide_record);
  *(uint16_t*)g_wide_record=(uint16_t)c->master;
  *(uint16_t*)(g_wide_record+SLOTS_OFF)=(uint16_t)(n>WIDE_SLOTS ? WIDE_SLOTS : n);
  g_extra_ok=0;
  for (unsigned k = 0; k < slots; k++) *(uint32_t*)(r + TEAMS_OFF + 4 * k) = g_big_h[k];
  uint16_t* sl = (uint16_t*)(r + SLOTS_OFF);
  *sl = (uint16_t)((*sl & ~0x7fu) | slots);
  g_big_live = 0;
  g_big_n = n;
  g_big_user = n && user != 0xffffffffu && (user & 0xffffc000u) != empty && (g_big_h[0] & 0xffffc000u) == (user & 0xffffc000u)
             ? g_big_h[0] : 0;
  char line[400];
  size_t q = 0;
  line[0] = 0;
  for (int l = 0; l <= b->nlg; l++) {
    unsigned want = l < b->nlg ? b->lg[l] : 0;
    int m = 0;
    for (int k = 0; k < n; k++) m += g_big_lg[k] == want;
    if (m && q < sizeof line - 24) q += (size_t)snprintf(line + q, sizeof line - q, " %u:%d", want, m);
  }
  logf_("big: cup %u reg kind %u parent %u", c->master, *(uint32_t*)(r + 0x84), *(uint16_t*)(r + 0x76));
  logf_("big: cup %u holds %d club(s) for the kcup (user 0x%x first; league:clubs%s), %d picked", c->master, n, user,
        line, np);
  return 1;
}

typedef unsigned char* (*team_rec_t)(void*, uint64_t);
/* A season keeps a record per club; the byte at +0x41d is 0xff for every club but the user's. The
 * calendar stops on the match of the marked club, so with none marked the cup cannot be played nor
 * simulated (Super Cup, FA Cup). The game marks it from its user's-club global, which is still unset
 * while a Cup mode season of ours is built. Marked here, after the records exist, only when no record
 * is marked yet. g_start_user: the club as START saw it. */
static uint32_t g_start_user = 0xffffffffu;
static int g_marked_done;
static int g_euro_scanned;
static void probe_euro_groups(void);

/* At START's end a knockout cup's clubs may have no season record yet (Super Cup: the session
 * list is empty and the table lookup misses), so mark_user above marks nothing. The day loop
 * asks 0x141306b50 whether to stop on the user's match: ask there instead, once the season
 * table (the disp and count fl26caps leaves at 0x1414bcade/0x1414bcb24) holds the record. */
#define MARK_LEA   0x14bcadeu
#define MARK_COUNT 0x14bcb24u
#define MARK_CAP   0x14bb753u
#define STOP_RVA   0x1306b50u

#define MATCH_LOOKUP 0x14bc990u
typedef unsigned char* (*match_lookup_t)(void*, uint64_t);

static int euro_match_reg(unsigned r)
{
  return r == 41 || r == 42 || (r >= 1065 && r <= 6185 && (r - 41) % 1024 == 0);
}

static unsigned char* reg_by_id(unsigned char* block, unsigned id);

/* diagnostic (11/12): the Euro's matches as the day loop sees them, once per season */
static void scan_euro_matches(void)
{
  uintptr_t owner = *(uintptr_t*)(g_base + OWNER_RVA);
  unsigned char* block = owner ? *(unsigned char**)(owner + 0x48) : NULL;
  if (!block) return;
  unsigned char* cal = block + lay_calendar();
  uint32_t size = lay_day_size(), cnt = lay_day_count();
  int ids = lay_day_ids(), n = 0, total = 0, firstd = -1, user = 0;
  int per[8] = { 0 }, firstg[8];
  for (int k = 0; k < 8; k++) firstg[k] = -1;
  char first[160] = "none", ft[16] = "";
  for (int d = 0; d < 365; d++) {
    unsigned char* day = cal + (size_t)d * size;
    unsigned nm = *(uint16_t*)(day + cnt);
    for (unsigned i = 0; i < nm && (int)i < ids; i++) {
      uint32_t id = lay_day_id(day, (int)i);
      if (id == 0xffff || id == 0xffffffffu) continue;
      unsigned char* m = ((match_lookup_t)(g_base + MATCH_LOOKUP))(block, id);
      if (!m) continue;
      total++;
      unsigned r = *(uint16_t*)(m + 4);
      if (r == 1 || r == 748 || (r >= 33790 && r <= 41982 && (r - 33790) % 1024 == 0))
        logf_("FIFA: calendar reg=%u kind=%u day=%d clubs=%u,%u", r, m[6], d,
              *(uint32_t*)(m + 0x14) >> 14, *(uint32_t*)(m + 0x18) >> 14);
      if (!euro_match_reg(r)) continue;
      uint32_t dt = *(uint32_t*)(m + 8), h = *(uint32_t*)(m + 0x14), w = *(uint32_t*)(m + 0x18);
      unsigned char* rh = ((team_rec_t)(g_base + TEAM_REC_FN))(block, h);
      unsigned char* rw = ((team_rec_t)(g_base + TEAM_REC_FN))(block, w);
      int bh = rh && (*(uint32_t*)rh & 0xffffc000u) == (h & 0xffffc000u) ? rh[TEAM_USER] : -1;
      int bw = rw && (*(uint32_t*)rw & 0xffffc000u) == (w & 0xffffc000u) ? rw[TEAM_USER] : -1;
      if ((bh >= 0 && bh != 0xff) || (bw >= 0 && bw != 0xff)) user++;
      if ((h >> 14) == (g_start_user >> 14) || (w >> 14) == (g_start_user >> 14)) {
        static int said;
        if (said++ < 6) logf_("euro scan: user club match reg %u day %d: %u (%d) v %u (%d)", r, d, h >> 14, bh, w >> 14, bw);
      }
      {
        int gi = (r == 41) ? 0 : (r == 42) ? 1 : (r >= 1065 && (r - 41) % 1024 == 0) ? 2 + (int)((r - 1065) / 1024) : -1;
        if (gi >= 0 && gi < 8) { per[gi]++; if (firstg[gi] < 0) firstg[gi] = d; }
      }
      if (firstd < 0) {
        firstd = d;
        snprintf(ft, sizeof ft, "%04u-%02u-%02u", dt & 0xffff, (dt >> 16) & 0xff, dt >> 24);
        snprintf(first, sizeof first, "reg %u: %u (%d) v %u (%d)", r, h >> 14, bh, w >> 14, bw);
      }
      n++;
    }
  }
  logf_("euro scan: %d Euro match(es) of %d in calendar, first day %d (%s) %s, %d with a user's club", n, total, firstd, ft, first, user);
  logf_("euro scan: capacity %d ids a day, first Euro day holds %d", ids, (firstd >= 0) ? *(unsigned short*)(cal + (size_t)firstd * size + cnt) : -1);
  {
    static const unsigned short gr[6] = { 1065, 2089, 3113, 4137, 5161, 6185 };
    for (int k = 0; k < 6; k++) {
      unsigned char* r = reg_by_id(block, gr[k]);
      int ok = r && *(uint16_t*)r == gr[k];
      char miss[128];
      size_t mq = 0;
      miss[0] = 0;
      if (ok) for (int s2 = 0; s2 < (int)slots_of(r); s2++) {
        uint32_t h = *(uint32_t*)(r + TEAMS_OFF + 4 * s2);
        unsigned char* t = ((team_rec_t)(g_base + TEAM_REC_FN))(block, h);
        if (!t || (*(uint32_t*)t & 0xffffc000u) != (h & 0xffffc000u))
          mq += (size_t)snprintf(miss + mq, sizeof miss - mq, " %u@%u", h >> 14, h & 0x3fff);
      }
      logf_("euro scan: session reg %u %s slots=%u sin ficha:%s", gr[k], ok ? "ok" : "no",
            ok ? slots_of(r) : 0, mq ? miss : " ninguno");
    }
  }
  logf_("euro scan: groups master=%d(day %d) ko=%d g1=%d(%d) g2=%d(%d) g3=%d(%d) g4=%d(%d) g5=%d(%d) g6=%d(%d)",
        per[0], firstg[0], per[1], per[2], firstg[2], per[3], firstg[3], per[4], firstg[4], per[5], firstg[5], per[6], firstg[6], per[7], firstg[7]);
}

/* diagnostic (11/12): the national cups of the module (AFCON, AFC Asian Cup) as the day loop
   sees them: matches per group, first day, and the ones of the user's club */
static void scan_national_cups(void)
{
  static const struct { const char* name; unsigned master, ko, g[6]; } C[2] = {
    { "AFCON", 33800, 46, { 34824, 35848, 36872, 37896, 38920, 39944 } },
    { "ASIA",  44,    45, { 1068, 2092, 3116, 4140, 5164, 6188 } },
  };
  uintptr_t owner = *(uintptr_t*)(g_base + OWNER_RVA);
  unsigned char* block = owner ? *(unsigned char**)(owner + 0x48) : NULL;
  if (!block) return;
  for (int c = 0; c < 2; c++) {
    unsigned per[6] = { 0 }, first[6], um = 0;
    for (int k = 0; k < 6; k++) first[k] = 0;
    unsigned char* cal = block + lay_calendar();
    uint32_t size = lay_day_size(), cnt = lay_day_count();
    int ids = lay_day_ids();
    for (int d = 0; d < 365; d++) {
      unsigned char* day = cal + (size_t)d * size;
      unsigned nm = *(unsigned short*)(day + cnt);
      for (unsigned i = 0; i < nm && (int)i < ids; i++) {
        uint32_t id = lay_day_id(day, (int)i);
        if (id == 0xffff || id == 0xffffffffu) continue;
        unsigned char* m = ((match_lookup_t)(g_base + MATCH_LOOKUP))(block, id);
        if (!m) continue;
        unsigned r = *(unsigned short*)(m + 4);
        int gi = -1;
        if (r == C[c].master || r == C[c].ko) gi = -1;
        else for (int k = 0; k < 6; k++) if (r == C[c].g[k]) gi = k;
        if (r != C[c].master && r != C[c].ko && gi < 0) continue;
        uint32_t h = *(uint32_t*)(m + 0x14), w = *(uint32_t*)(m + 0x18);
        if ((h >> 14) == (g_start_user >> 14) || (w >> 14) == (g_start_user >> 14)) um++;
        if (gi >= 0) { per[gi]++; if (!first[gi]) first[gi] = d + 1; }
      }
    }
    logf_("cups scan %s: g1=%u(%u) g2=%u(%u) g3=%u(%u) g4=%u(%u) g5=%u(%u) g6=%u(%u), user's club %u",
          C[c].name, per[0], first[0], per[1], first[1], per[2], first[2], per[3], first[3], per[4], first[4], per[5], first[5], um);
    for (int k = 0; k < 6; k++) {
      unsigned char* r = reg_by_id(block, C[c].g[k]);
      int ok = r && *(uint16_t*)r == C[c].g[k];
      uint32_t b308 = ok ? *(uint32_t*)(r + 0x308) : 0, b300 = ok ? *(uint32_t*)(r + 0x300) : 0;
      logf_("cups scan %s: group reg %u %s slots=%u 308=%08x (29..31=%u) 300=%08x", C[c].name, C[c].g[k],
            ok ? "ok" : "no", ok ? slots_of(r) : 0, b308, (b308 >> 29) & 7, b300);
    }
  }
}

typedef void (*ic_tick_fn)(const uint32_t*,uint32_t);

static ic_tick_fn intercontinental_tick(void)
{
  static ic_tick_fn tick;
  if (!tick) {
    HMODULE h = GetModuleHandleA("fl26swiss.dll");
    if (h) tick = (ic_tick_fn)(void*)GetProcAddress(h, "fl26_swiss_ic_user_tick");
  }
  return tick;
}

typedef int (*co_tick_fn)(uint16_t,const uint32_t*,int,int);
static co_tick_fn co_tick;
static uint16_t co_active;

static int ic_registered_field(uint32_t* field, uint32_t user)
{
  uint32_t seeds[6] = {0};
  for (int k = 0; k < 6; k++) {
    int conf = ic_user_confed(field[k]);
    if (conf < 2 || conf > 7) return -1;
    int slot = ic_slot_for_confed(conf);
    if (seeds[slot]) return -1;
    seeds[slot] = field[k];
  }
  int slot = club_at(seeds, 6, user);
  if (slot >= 0) memcpy(field, seeds, sizeof seeds);
  return slot;
}

static char build_knockout(void* ctx, uint16_t reg)
{
  if (u15_active && reg>=764 && reg<=769 && cup_mode()) return 1;
  if (co_active && reg==co_active && cup_mode()) return 1;
  if (reg == 16 && cup_mode()) {
    for (int i = 0; i < g_ncups; i++)
      if (g_cups[i].master == 15 && g_cups[i].cid == 8 && g_nnat[i] == 32) return 1;
  }
  if (reg == 1 && cup_mode() && intercontinental_tick()) {
    uintptr_t owner0 = *(uintptr_t*)(g_base + OWNER_RVA);
    unsigned char* blk0 = owner0 ? *(unsigned char**)(owner0 + 0x48) : NULL;
    unsigned char* r0 = blk0 ? ((void* (*)(void*, uint64_t))(g_base + 0x14bb000u))(blk0, 1) : NULL;
    if (r0 && *(uint16_t*)r0 == 1 && slots_of(r0) == 6) {
      uint32_t field[6];
      int ok = 1;
      for (int k = 0; k < 6; k++) {
        field[k] = *(uint32_t*)(r0 + TEAMS_OFF + 4 * k);
        if (!(field[k] >> 14) || (field[k] >> 14) == 0x3ffff) ok = 0;
      }
      uint32_t user = cup_user();
      int slot = ok ? ic_registered_field(field, user) : -1;
      if (slot >= 0) {
        intercontinental_tick()(field, field[slot]);
        logf_("Intercontinental: field seeded by confederation, user slot %d, five ties requested", slot);
        return 1;
      }
      logf_("Intercontinental: six distinct confederations and registered user required");
    }
  }
  if (reg == 1 && g_big_live == 1 && g_ic_ready && g_big_n == 6 && cup_mode() && intercontinental_tick()) {
    intercontinental_tick()(g_big_h,g_big_user);
    logf_("FIFA: reg 1 reserved for the five seeded ties, native bracket skipped");
    return 1;
  }
  return ((char (*)(void*, uint16_t))(g_base + 0x13f49f0))(ctx, reg);
}

static void on_stop_mark(void* obj)
{
  (void)obj;
  if (u15_active && cup_mode()) {
    static void (*festival)(void);
    if (!festival) {
      HMODULE h=GetModuleHandleA("fl26swiss.dll");
      if (h) festival=(void (*)(void))(void*)GetProcAddress(h,"fl26_swiss_u15_tick");
    }
    if (festival) festival();
  }
  if (g_acle_live && cup_mode()) {
    static void (*tick)(void);
    if (!tick) {
      HMODULE h = GetModuleHandleA("fl26swiss.dll");
      if (h) tick = (void (*)(void))(void*)GetProcAddress(h, "fl26_swiss_acle_tick");
    }
    if (tick) tick();
  }
  if (co_active && co_tick && cup_mode()) co_tick(co_active,NULL,0,0);
  if (g_big_live == 1 && g_big_n == 6 && cup_mode()) {
    ic_tick_fn tick = intercontinental_tick();
    if (tick && g_ic_ready) tick(g_big_h,g_big_user);
  }
  if (!g_euro_scanned && g_start_user != 0xffffffffu && cup_mode()) {
    static int stops;   /* the calendar is laid after the build: scan a few days in */
    if (++stops >= 40) { g_euro_scanned = 1; stops = 0; scan_euro_matches(); scan_national_cups(); }
  }
  if (g_marked_done || g_start_user == 0xffffffffu || !cup_mode()) return;
  const unsigned char* a = (const unsigned char*)(g_base + MARK_LEA);
  const unsigned char* b = (const unsigned char*)(g_base + MARK_COUNT);
  const unsigned char* c = (const unsigned char*)(g_base + MARK_CAP);
  if (a[0] != 0x49 || b[0] != 0x41 || c[0] != 0x81) {
    static int said;
    if (!said++) logf_("user: the season table code is not as expected; no deferred mark");
    g_marked_done = 1;
    return;
  }
  uintptr_t owner = *(uintptr_t*)(g_base + OWNER_RVA);
  unsigned char* block = owner ? *(unsigned char**)(owner + 0x48) : NULL;
  if (!block) return;
  unsigned char* t = block + *(const int32_t*)(a + 3);
  uint32_t n = *(uint32_t*)(block + *(const int32_t*)(b + 3));
  uint32_t cap = *(const uint32_t*)(c + 2);
  if (n > cap) n = cap;
  for (uint32_t k = 0; k < n; k++) {
    unsigned char* e = t + (size_t)k * TEAM_REC;
    if ((*(uint32_t*)e & 0xffffc000u) == (g_start_user & 0xffffc000u)) {
      if (e[TEAM_USER] == 0xff) e[TEAM_USER] = 0;
      g_marked_done = 1;
      logf_("user: club %u marked in the season table at record %u (deferred)", g_start_user >> 14, k);
      return;
    }
  }
}

static void mark_user(unsigned char* session)
{
  uint32_t user = g_start_user;
  if (user == 0xffffffffu) { logf_("user: no club known at START; none marked"); return; }
  unsigned char* b = *(unsigned char**)(session + 0);
  unsigned char* e = *(unsigned char**)(session + 8);
  unsigned char* mine = NULL;
  int n = 0, marked = 0;
  for (unsigned char* r = b; r && r < e; r += TEAM_REC, n++) {
    marked += r[TEAM_USER] != 0xff;
    if ((*(uint32_t*)r & 0xffffc000u) == (user & 0xffffc000u)) mine = r;
  }
  uintptr_t owner = *(uintptr_t*)(g_base + OWNER_RVA);
  unsigned char* block = owner ? *(unsigned char**)(owner + 0x48) : NULL;
  uint32_t handle = mine ? *(uint32_t*)mine : user;
  unsigned char* t = block ? ((team_rec_t)(g_base + TEAM_REC_FN))(block, handle) : NULL;
  if (t && (*(uint32_t*)t & 0xffffc000u) != (user & 0xffffc000u)) t = NULL;
  logf_("user: club %u; %d season record(s), %d marked; its record: session %d, table %d",
        user >> 14, n, marked, mine ? mine[TEAM_USER] : -1, t ? t[TEAM_USER] : -1);
  /* a record marked that is not the user's (the game's own first record, seen on the
     Euro) must not stop the mark: clear it and mark the user's own record instead */
  for (unsigned char* r = b; r && r < e; r += TEAM_REC)
    if (r != mine && r[TEAM_USER] != 0xff) r[TEAM_USER] = 0xff;
  if (mine && mine[TEAM_USER] == 0xff) mine[TEAM_USER] = 0;
  if (t && t[TEAM_USER] == 0xff) t[TEAM_USER] = mine ? mine[TEAM_USER] : 0;
  g_marked_done = (mine && mine[TEAM_USER] != 0xff) || (t && t[TEAM_USER] != 0xff);
  unsigned char* global = *(unsigned char**)(g_base + USER_RVA);
  if (global && *(uint32_t*)(global + USER_TEAM) == 0xffffffffu)
    *(uint32_t*)(global + USER_TEAM) = t ? *(uint32_t*)t : mine ? *(uint32_t*)mine : user;
  if (t) logf_("user: club %u at season handle %#x has user index %u", user >> 14, *(uint32_t*)t, t[TEAM_USER]);
  else logf_("user: club %u has no season table record yet", user >> 14);
}

/* after START's 0x141269090: the clubs have their season records, so the user's is marked; a big
   cup's regulation then keeps no slot */
static void enable_full_groups(unsigned char* session, unsigned master, int ngrp, int per)
{
  unsigned char* groups[8];
  uint32_t clubs[32];
  int n = 0;
  for (int g = 0; g < ngrp; g++) {
    unsigned char* r = find_reg(session, master + 1024 * (g + 1));
    if (!r || *(uint16_t*)(r + 0x76) != master || slots_of(r) != (unsigned)per) return;
    groups[g] = r;
    for (int j = 0; j < per; j++) {
      uint32_t h = *(uint32_t*)(r + TEAMS_OFF + 4 * j);
      if (!(h >> 14) || (h >> 14) == 0x3ffff || club_at(clubs, n, h) >= 0) return;
      clubs[n++] = h;
    }
  }
  for (int g = 0; g < ngrp; g++) {
    unsigned char* r = groups[g];
    logf_("%s: group %u kind=%u active=%d slots=%d", master == 15 ? "ACLE" : "FIFA", *(uint16_t*)r, *(uint32_t*)(r + 0x84), r[0x305] & 1, per);
    r[0x305] |= 1;
  }
}

static void on_teams(unsigned char* session)
{
  if (!cup_mode()) return;
  mark_user(session);
  if (!g_big_live) return;
  unsigned char* r = find_reg(session, g_big_live);
  uintptr_t owner = *(uintptr_t*)(g_base + OWNER_RVA);
  unsigned char* block = owner ? *(unsigned char**)(owner + 0x48) : NULL;
  int ok = 0;
  char bad[200];
  size_t q = 0;
  bad[0] = 0;
  for (int k = 0; k < g_big_n; k++) {
    unsigned char* t = block ? ((team_rec_t)(g_base + TEAM_REC_FN))(block, g_big_h[k]) : NULL;
    if (t && (*(uint32_t*)t & 0xffffc000u) == (g_big_h[k] & 0xffffc000u)) {
      if (g_big_user && (g_big_h[k] & 0xffffc000u) == (g_big_user & 0xffffc000u)) g_big_user = *(uint32_t*)t;
      g_big_h[k] = *(uint32_t*)t;
      ok++;
    }
    else if (q < sizeof bad - 16) q += (size_t)snprintf(bad + q, sizeof bad - q, " %u@%u", g_big_h[k] >> 14, g_big_h[k] & 0x3fff);
  }
  if (r) {
    uint16_t* sl = (uint16_t*)(r + SLOTS_OFF);
    *sl = (uint16_t)(*sl & ~0x7fu);
  }
  if (g_big_live == 1) {
    int debut=ic_debut(g_big_h,g_big_user);
    g_ic_ready=ok==6 && debut>=0 && ic_registered_field(g_big_h,g_big_user)>=0;
    logf_("Intercontinental: user %u debut stage %d, ready=%d",g_big_user>>14,debut+1,g_ic_ready);
  }
  logf_("big: cup %u: %d of %d club(s) found in the season's team table%s%s; its regulation %s",
        g_big_live, ok, g_big_n, q ? ", not:" : "", bad, r ? "keeps no slot (the kcup makes its rounds)" : "is not in the session");
}

/* rcx = the session at START's calls of 0x141269090: the stub (one for both) calls it and then on_teams */
static int put_tlist(unsigned char* stub, unsigned rva)
{
  unsigned char* site = (unsigned char*)(g_base + rva);
  if (site[0] != 0xe8) return 1;
  uintptr_t to = (uintptr_t)(site + 5) + (uintptr_t)(intptr_t)*(const int32_t*)(site + 1);
  if (to != g_base + TLIST_FN) return 2;
  uint64_t fn = (uint64_t)to, mine = (uint64_t)(uintptr_t)on_teams;
  size_t n = 0;
  static const unsigned char a[] = { 0x51, 0x48, 0x83, 0xec, 0x30, 0x48, 0xb8 };
  static const unsigned char b[] = { 0xff, 0xd0, 0x48, 0x89, 0x44, 0x24, 0x28, 0x48, 0x8b, 0x4c, 0x24, 0x30, 0x48, 0xb8 };
  static const unsigned char c[] = { 0xff, 0xd0, 0x48, 0x8b, 0x44, 0x24, 0x28, 0x48, 0x83, 0xc4, 0x30, 0x59, 0xc3 };
  memcpy(stub + n, a, sizeof a); n += sizeof a;
  memcpy(stub + n, &fn, 8); n += 8;
  memcpy(stub + n, b, sizeof b); n += sizeof b;
  memcpy(stub + n, &mine, 8); n += 8;
  memcpy(stub + n, c, sizeof c); n += sizeof c;
  FlushInstructionCache(GetCurrentProcess(), stub, n);
  int64_t rel = (int64_t)(intptr_t)stub - (int64_t)(intptr_t)(site + 5);
  if (rel > 0x7fffffffLL || rel < -0x80000000LL) return 3;
  DWORD old;
  if (!VirtualProtect(site, 5, PAGE_EXECUTE_READWRITE, &old)) return 4;
  int32_t r32 = (int32_t)rel;
  memcpy(site + 1, &r32, 4);
  VirtualProtect(site, 5, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, 5);
  return 0;
}

/* for fl26swiss's kcup: the clubs this Cup mode session put in cup_reg's slots, 0 when none */
__declspec(dllexport) int fl26_cupmode_big_on(uint16_t cup_reg)
{
  return cup_reg && cup_reg == g_big_live && cup_mode() ? g_big_n : 0;
}

/* the big cup this Cup mode season holds, else 0 (kcup 1d2a41c1 called it; 17b4c0a9 calls big_on) */
__declspec(dllexport) int fl26_cupmode_big_reg(void)
{
  return g_big_live && cup_mode() ? (int)g_big_live : 0;
}

/* for fl26swiss's kcup: the user's club in cup_reg this Cup mode season (its full handle), 0 when none --
   in Cup mode the club is not where the Master League keeps it */
__declspec(dllexport) uint32_t fl26_cupmode_big_user(uint16_t cup_reg)
{
  return fl26_cupmode_big_on(cup_reg) ? g_big_user : 0;
}

/* the full handles of league_reg's clubs (0: the clubs of no league line, the user's among them when its
   league has no line) in cup_reg, in list order -- the signature fl26swiss's kcup calls (17b4c0a9) */
__declspec(dllexport) int fl26_cupmode_big_clubs(uint16_t cup_reg, uint16_t league_reg, uint32_t* out, int cap)
{
  if (!out || cap <= 0 || !fl26_cupmode_big_on(cup_reg)) return 0;
  int n = 0;
  for (int k = 0; k < g_big_n && n < cap; k++) if (league_reg==0xffff || g_big_lg[k] == league_reg) out[n++] = g_big_h[k];
  return n;
}

/* the test: read fl26cupbig.txt from dir and make cup reg's list as big_fill does */
__declspec(dllexport) int fl26_cupmode_big_list_at(const char* dir, unsigned reg, uint32_t* out, uint16_t* lg, int cap,
                                                   const uint32_t* picked, int np, uint32_t empty, uint32_t user)
{
  snprintf(g_dir, sizeof g_dir, "%s", dir);
  read_cupbig();
  big_t* b = big_of(reg);
  return b ? big_list(out, lg, cap, b, picked, np, empty, user) : -1;
}

static void log_teams(unsigned char* session, unsigned cup)
{
  unsigned char* b = *(unsigned char**)(session + 0);
  unsigned char* e = *(unsigned char**)(session + 8);
  char line[384];
  size_t q = 0;
  int count = 0;
  line[0] = 0;
  for (unsigned char* r = b; r && r < e; r += TEAM_REC, count++)
    if (count < 12 && q < sizeof line - 24)
      q += (size_t)snprintf(line + q, sizeof line - q, " %u@%u:%u", *(uint32_t*)r >> 14, *(uint32_t*)r & 0x3fff,
                            r[TEAM_USER]);
  logf_("draw: cup %u knockout: the session's %d team record(s) at START (mode %u):%s",
        cup, count, *(uint32_t*)(session + 0x78), line);
}

static void on_start(unsigned char* session)
{
  if (!cup_mode()) return;
  uint32_t empty = *(uint32_t*)(g_base + EMPTY_RVA) & 0xffffc000u;
  co_active=0;
  g_acle_live=0;
  g_ic_ready = 0;
  g_big_live = 0;
  if (!g_big_pending) { g_big_n=0; g_big_user=0; }
  g_start_user = cup_user();
  g_marked_done = 0;
  g_euro_scanned = 0;
  if (u15_active && find_reg(session,3831)) {
    u15_active=u15_start(session);
    if (!u15_active) logf_("U15: START rejected incomplete field");
    return;
  }
  for (int i = 0; i < g_ncups; i++) {
    const cup_t* c = &g_cups[i];
    unsigned groups = c->groups, n = (unsigned)g_nheld[i];
    int count=co_count(c->master);
    if (count && g_nnat[i]==count && cup_mode()) {
      unsigned char* r=find_reg(session,c->master);
      if (!r || slots_of(r)!=count) continue;
      HMODULE h=GetModuleHandleA("fl26swiss.dll");
      co_tick=h?(co_tick_fn)(void*)GetProcAddress(h,"fl26_swiss_co_tick"):NULL;
      if (co_tick && co_tick(c->master,(uint32_t*)(r+TEAMS_OFF),count,1)) {
        co_active=c->master;
        logf_("BetPlay: reg %u registered %d teams",co_active,count);
      }
      continue;
    }
    if (c->master == 1 && c->cid == 1 && g_nnat[i] == 6) {
      unsigned char* r = find_reg(session, 1);
      if (r && slots_of(r) == 6) {
        uint32_t seeds[6], *registered=(uint32_t*)(r+TEAMS_OFF);
        memcpy(seeds,g_nat[i],sizeof seeds);
        if(ic_place(seeds,6,g_start_user,ic_user_confed(g_start_user))<0) continue;
        int j=0;
        for(;j<6;j++) {
          int k=club_at(registered,6,seeds[j]);
          if(k<0) break;
          g_big_h[j]=registered[k];
        }
        if(j!=6) { logf_("Intercontinental: registration differs from seeded field"); continue; }
        memset(g_big_lg, 0, 6 * sizeof(uint16_t));
        g_big_live = 1;
        g_big_n = 6;
        g_big_user = 0;
        for (int k = 0; k < 6; k++)
          if ((g_big_h[k] & 0xffffc000u) == (g_start_user & 0xffffc000u)) g_big_user = g_big_h[k];
      }
      continue;
    }
    if (groups == 0 && big_has(c->master) && kcup_takes(c->master)) {
      unsigned char* r=find_reg(session,c->master);
      if (g_big_pending!=c->master) continue;
      if (r && slots_of(r)==TEAM_MAX && g_wide_written==big_slots() && (c->master!=31 || g_extra_ok)) {
        uint32_t* registered=(uint32_t*)(g_wide_record+TEAMS_OFF);
        int k=0;
        for (;k<(int)big_slots();k++) {
          int j=club_at(registered,(int)big_slots(),g_big_h[k]);
          if (j<0) break;
          g_big_h[k]=registered[j];
        }
        if (k==(int)big_slots()) {
          g_big_live=c->master;
          logf_("wide: reg %u ASSIGN %u/%u, season %d, inline %u",g_big_live,g_wide_written,WIDE_SLOTS,g_big_n,slots_of(r));
          HMODULE sw=GetModuleHandleA("fl26swiss.dll");
          typedef void (*reset_fn)(unsigned);
          reset_fn reset=sw?(reset_fn)(void*)GetProcAddress(sw,"fl26_swiss_kcup_start"):NULL;
          if (reset) reset(g_big_live);
          if (g_big_user) g_big_user=g_big_h[0];
        } else
          logf_("wide: reg %u not ready: %d of %d handles matched",c->master,k,(int)big_slots());
      } else if (r)
        logf_("wide: reg %u not ready: slots=%u written=%u of %d, extra=%d",c->master,slots_of(r),g_wide_written,(int)big_slots(),g_extra_ok);
      g_big_pending=0;
      continue;
    }
    if (groups == 0) {
      /* Knockout cup: on_assign kept the picked clubs, but the assign step cleared the
         master row, so the season copy reaches the builder with no slots and it loops
         resolving entries (FA Cup: 44 picked, no schedule emitted). Deal the held clubs
         back into the regulation's slots, forcing the user's club in, as the group draw
         does. Covers single matches (2 clubs) and two-legged ties alike: the regulation's
         own legs field makes ida/vuelta from the same two slots. */
      unsigned char* r = find_reg(session, c->master);
      if (!r) r = find_reg(session, c->ko);
      if (r && ((n == 2 && slots_of(r) == 2) || c->master == 23)) log_teams(session, c->master);
      if (r && !slots_of(r) && n >= 2) {
        uint32_t full[TEAM_MAX], vals[TEAM_MAX];
        unsigned char* row = setup_row(c->master, 0);
        if (!row) row = setup_row(c->ko, 0);
        if (row) memcpy(vals, row + 4, sizeof vals);
        uint32_t user = cup_user();
        int nf = row ? ko_fill(full, vals, TEAM_MAX, empty, user) : 0;
        const char* from = "picked row";
        if (nf < 2) {   /* no picked row: the held clubs */
          nf = ko_fill(full, g_held[i], (int)(n > TEAM_MAX ? TEAM_MAX : n), empty, user);
          from = "held clubs";
        }
        log_teams(session, c->master);
        if (nf >= 2) {
          uint16_t* sl = (uint16_t*)(r + SLOTS_OFF);
          char line[256];
          size_t q = 0;
          line[0] = 0;
          for (int k = 0; k < nf; k++) {
            *(uint32_t*)(r + TEAMS_OFF + 4 * k) = full[k];
            if (k < 16 && q < sizeof line - 24) q += (size_t)snprintf(line + q, sizeof line - q, " %u@%u", full[k] >> 14, full[k] & 0x3fff);
          }
          *sl = (uint16_t)((*sl & ~0x7fu) | (unsigned)nf);
          logf_("draw: cup %u knockout filled from the %s, %d club(s), club k in place k (user 0x%x):%s", c->master, from, nf, user, line);
        }
      }
      continue;
    }
    unsigned char* reg[MAX_GROUPS];
    int ready = 1, filled = 1;
    for (unsigned g = 0; g < groups; g++) {
      reg[g] = find_reg(session, c->master + 1024 * (g + 1));
      if (!reg[g] || slots_of(reg[g])) ready = 0;
      if (!reg[g] || !slots_of(reg[g])) filled = 0;
    }
    if (filled && c->master == 33790 && c->cid == 3161 && groups == 8) enable_full_groups(session, 33790, 8, 4);
    if (c->master == 15 && c->cid == 8 && groups == 2) {
      if (filled) {
        enable_full_groups(session, 15, 2, 16);
        g_acle_live = (reg[0][0x305] & reg[1][0x305] & 1) && slots_of(reg[0]) == 16 && slots_of(reg[1]) == 16;
        if (g_acle_live) {
          for (int k = 3; k <= 8; k++) {
            unsigned char* old = find_reg(session, 15 + 1024*k);
            if (old && *(uint16_t*)(old+0x76) == 15) old[0x305] &= ~1u;
          }
          list_groups(c, reg);
        }
      }
      continue;
    }
    if (filled) list_groups(c, reg);
    if (!ready) continue;
    int drawn = 1;
    for (unsigned g = 0; g < groups; g++) drawn &= g_ngrp[i][g] > 0 && g_ngrp[i][g] == g_ngrp[i][0];
    uint32_t cu = cup_user() & 0xffffc000u;
    if (drawn) {   /* the game's draw may leave the user out (national cups): redeal then */
      int has_user = !cu || cu == 0xffffc000u;
      for (unsigned g = 0; g < groups && !has_user; g++)
        for (int s2 = 0; s2 < g_ngrp[i][g]; s2++)
          has_user |= (g_grp[i][g][s2] & 0xffffc000u) == cu;
      drawn = has_user;
    }
    if (drawn) {
      unsigned gper = (unsigned)g_ngrp[i][0];
      for (unsigned g = 0; g < groups; g++) {
        uint16_t* sl = (uint16_t*)(reg[g] + SLOTS_OFF);
        *sl = (uint16_t)((*sl & ~0x7fu) | gper);
        char line[256];
        size_t q = 0;
        for (unsigned s2 = 0; s2 < gper; s2++) {
          uint32_t v = g_grp[i][g][s2] | (g * gper + s2);
          *(uint32_t*)(reg[g] + TEAMS_OFF + 4 * s2) = v;
          q += (size_t)snprintf(line + q, sizeof line - q, " %u", v >> 14);
        }
        logf_("draw: cup %u group %u (the game's draw):%s", c->master, g + 1, line);
      }
      continue;
    }
    if (n < 2 * groups) continue;
    unsigned per = n / groups;
    if (per * groups > TEAM_MAX) per = TEAM_MAX / groups;
    n = per * groups;
    uint32_t t[TEAM_MAX];
    memcpy(t, g_held[i], n * sizeof t[0]);
    uint32_t user = user_team() & 0xffffc000u;
    if (user == empty || !user) { uint32_t cu = cup_user(); if (cu != 0xffffffffu) user = cu & 0xffffc000u; }
    if (user != empty) {
      unsigned k = 0;
      while (k < n && t[k] != user) k++;
      if (k == n) t[n - 1] = user;
    }
    uint32_t seed = GetTickCount() | 1;
    for (unsigned p = 0; p < per; p++)
      for (unsigned g = groups - 1; g > 0; g--) {
        seed = seed * 1103515245u + 12345u;
        unsigned j = (seed >> 16) % (g + 1);
        uint32_t x = t[p * groups + g]; t[p * groups + g] = t[p * groups + j]; t[p * groups + j] = x;
      }
    for (unsigned g = 0; g < groups; g++) {
      uint16_t* sl = (uint16_t*)(reg[g] + SLOTS_OFF);
      *sl = (uint16_t)((*sl & ~0x7fu) | per);
      char line[256];
      size_t q = 0;
      for (unsigned s = 0; s < per; s++) {
        uint32_t v = t[s * groups + g] | (g * per + s);
        *(uint32_t*)(reg[g] + TEAMS_OFF + 4 * s) = v;
        q += (size_t)snprintf(line + q, sizeof line - q, " %u", v >> 14);
      }
      logf_("draw: cup %u group %u:%s", c->master, g + 1, line);
    }
  }
}

/* The flow after Select Team: Compe/CompeTypeCheck (0x1412efef0) switches on the cup's id, 1..91
 * only: "group" opens Compe/CompeGroupings (the draw, and its Change screen), "knockout" the
 * bracket, anything else "proceed", straight to the hub, so a cup of ours was never drawn, its
 * groups had no slots and the user's club never got in. Here the id is swapped, for that switch
 * only, for the id of the cup it was cloned from (Libertadores 9 -> 5 ...):
 *   1412eff47  8b 8f disp32        mov ecx, [rdi + cid]   (disp as fl26caps left it)
 *   1412eff4d  ff c9               dec ecx
 *   1412eff4f  83 f9 5a            cmp ecx, 0x5a
 *   1412eff52  0f 87 92 00 00 00   ja 0x1412effea          ("proceed") */
#define TYPE_RVA     0x12eff4du
#define TYPE_LEN     11
#define TYPE_CASES   0x12eff58u
#define TYPE_PROCEED 0x12effeau

static unsigned like_cid(unsigned like_master)
{
  static const unsigned short m[][2] = { {3, 2}, {5, 3}, {9, 5}, {15, 8}, {34, 27}, {41, 33}, {104, 34},
                                         {44, 35}, {46, 36}, {47, 37} };
  for (unsigned i = 0; i < sizeof m / sizeof m[0]; i++) if (m[i][0] == like_master) return m[i][1];
  return 0;
}

/* the template whose draw screen a cup opens: its own, or, for a cup copied from a cup of the list (the
   Carabao Cup from the FA Cup), that cup's (the FA Cup's: the Africana's, cid 36) */
static int pair_screen(unsigned cid);
static unsigned like_screen(const cup_t* c)
{
  if (domestic_reg(c->cid)==c->master || pair_screen(c->cid)) return 5;
  unsigned like = c->like_master;
  for (int hop = 0; hop < 2 && !like_cid(like); hop++) {
    int j = 0;
    while (j < g_ncups && g_cups[j].master != like) j++;
    if (j == g_ncups || g_cups[j].like_master == like) break;
    like = g_cups[j].like_master;
  }
  return like_cid(like);
}

static volatile unsigned g_draw_cid;
static uint16_t g_current_reg;

__declspec(dllexport) unsigned fl26_cupmode_current(void) { return g_current_reg; }

__declspec(dllexport) int fl26_cupmode_acle_layout(void)
{
  if (g_draw_cid==3172) return 3172;
  if (g_draw_cid==3173) return 3173;
  if (g_draw_cid==3174) return 3174;
  if (g_draw_cid==3175) return 3175;
  if (g_draw_cid==1806) return 3176;
  if (g_draw_cid==3177) return 3177;
  return g_draw_cid == 8 ? 1 : g_draw_cid == 36 ? 36 : 0;
}

static unsigned __stdcall type_cid(unsigned cid)
{
  if (cid == 1 && cup_mode()) { g_draw_cid=3174; g_current_reg=1; return 5; }
  g_draw_cid = !cup_mode() ? 0 : cid == 3172 ? 3172 : domestic_reg(cid) ? (domestic_reg(cid)==126 || domestic_reg(cid)==539 ? 3177 : tree_cup(domestic_reg(cid)) ? 3175 : 3173) : cid == 1806 ? 1806 : cid == 8 ? 8 : (cid == 2 || cid == 3 || cid == 174) ? 36 : 0;
  static unsigned said;
  for (int i = 0; i < g_ncups; i++) {
    unsigned to = g_cups[i].cid == cid ? like_screen(&g_cups[i]) : 0;
    if (g_cups[i].cid == cid) g_current_reg = (uint16_t)g_cups[i].master;
    if (to) {
      if (said != cid) logf_("draw: cup %u (cid %u) goes to the draw screen as cid %u", g_cups[i].master, cid, to);
      said = cid;
      return to;
    }
  }
  return cid;
}

__declspec(dllexport) unsigned fl26_cupmode_type_cid(unsigned cid) { return type_cid(cid); }

static int put_type(unsigned char* stub)
{
  static const unsigned char want[TYPE_LEN] = { 0xff, 0xc9, 0x83, 0xf9, 0x5a, 0x0f, 0x87, 0x92, 0x00, 0x00, 0x00 };
  unsigned char* site = (unsigned char*)(g_base + TYPE_RVA);
  if (memcmp(site, want, TYPE_LEN) != 0) return 1;
  static const unsigned char save[] = { 0x50, 0x51, 0x52, 0x41, 0x50, 0x41, 0x51, 0x41, 0x52, 0x41, 0x53,
                                        0x48, 0x83, 0xec, 0x28 };
  static const unsigned char restore[] = { 0x48, 0x83, 0xc4, 0x28, 0x41, 0x5b, 0x41, 0x5a, 0x41, 0x59,
                                           0x41, 0x58, 0x5a, 0x59, 0x89, 0xc1, 0x58 };
  size_t n = 0;
  memcpy(stub + n, save, sizeof save); n += sizeof save;
  stub[n++] = 0xff; stub[n++] = 0x15;
  size_t call_disp = n; n += 4;
  memcpy(stub + n, restore, sizeof restore); n += sizeof restore;
  stub[n++] = 0xff; stub[n++] = 0xc9;
  stub[n++] = 0x83; stub[n++] = 0xf9; stub[n++] = 0x5a;
  stub[n++] = 0x77; stub[n++] = 14;
  stub[n++] = 0xff; stub[n++] = 0x25; memset(stub + n, 0, 4); n += 4;
  uint64_t cases = g_base + TYPE_CASES; memcpy(stub + n, &cases, 8); n += 8;
  stub[n++] = 0xff; stub[n++] = 0x25; memset(stub + n, 0, 4); n += 4;
  uint64_t proceed = g_base + TYPE_PROCEED; memcpy(stub + n, &proceed, 8); n += 8;
  int32_t disp = (int32_t)((stub + n) - (stub + call_disp + 4));
  memcpy(stub + call_disp, &disp, 4);
  uint64_t fn = (uint64_t)(uintptr_t)type_cid; memcpy(stub + n, &fn, 8); n += 8;
  FlushInstructionCache(GetCurrentProcess(), stub, n);
  DWORD old;
  if (!VirtualProtect(site, TYPE_LEN, PAGE_EXECUTE_READWRITE, &old)) return 2;
  int32_t rel = (int32_t)(stub - (site + 5));
  site[0] = 0xe9;
  memcpy(site + 1, &rel, 4);
  for (int i = 5; i < TYPE_LEN; i++) site[i] = 0x90;
  VirtualProtect(site, TYPE_LEN, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, TYPE_LEN);
  return 0;
}

/* The draw's pots and Cup mode's Select Team take their clubs from the slots 0x14150c930(u16
 * regulation, vector<u32>* slots) lists: the cup's own slot, a slot of "other clubs" by region
 * (73 for South America, 69, 30, 70: in the FL27 world slot 73 is the Uzbekistan Pro League and
 * 69 the Egyptian Second Division) and the region's leagues of every tier (0x1414cac20), so the
 * Libertadores and the Sudamericana drew Uzbek clubs and Argentina's regionals. For a cup whose
 * competition id has a slot list in fl26cupconf.txt (`<cid> <group> <slot>,...`, the list
 * Select Team shows), the list is those slots and nothing else -- in Cup mode only: the
 * Libertadores of a Master League keeps the game's pots. */
#define POTSRC_RVA   0x150c930u
#define POTSRC_LEN   10
#define REGBYID_FN   0x14bb000u
#define PUSH_U32_FN  0x47be40u
#define MODE_FN      0x149a470u        /* () -> the mode */
#define MODE_ID_FN   0x149f4f0u        /* (mode) -> 7 in Cup mode */
#define MAX_CONF     2048     /* fl26cupconf.txt: one line per cup of fl26cupmode.txt (957 with every cup) */
#define MAX_CSLOTS   192
typedef unsigned char* (*regbyid_t)(void*, uint64_t);
typedef void* (*push_u32_t)(void*, const uint32_t*);
typedef struct { uint32_t cid; int n; uint16_t slot[MAX_CSLOTS]; int said; } conf_t;
static conf_t g_conf[MAX_CONF];
static int g_nconf;

static void read_cupconf(void)
{
  char path[MAX_PATH + 32], line[4096];
  snprintf(path, sizeof path, "%sfl26cupconf.txt", g_dir);
  FILE* f = fopen(path, "r");
  if (!f) return;
  while (g_nconf < MAX_CONF && fgets(line, sizeof line, f)) {
    unsigned cid, grp;
    int used = 0;
    if (line[0] == '#' || sscanf(line, " %u %u %n", &cid, &grp, &used) < 2 || !used) continue;
    conf_t* c = &g_conf[g_nconf];
    memset(c, 0, sizeof *c);
    c->cid = cid;
    for (char* q = line + used; *q && c->n < MAX_CSLOTS;) {
      char* end;
      unsigned long v = strtoul(q, &end, 10);
      if (end == q) { q++; continue; }
      if (v < 0x10000) c->slot[c->n++] = (uint16_t)v;  /* slot 0 (Europa) counts too */
      q = end;
    }
    if (c->n) g_nconf++;
  }
  fclose(f);
}

typedef void* (*mode_t_)(void);
typedef int (*modeid_t)(void*);

static int cup_mode(void)
{
  void* m = ((mode_t_)(g_base + MODE_FN))();
  return m && ((modeid_t)(g_base + MODE_ID_FN))(m) == 7;
}

/* The calendar's event table is read by 0x14157e760 alone, for the season calendar of every
 * mode: a shipped knockout cup made playable here takes its template's start event (its own,
 * event 0, is behind a Cup mode hub), and the Master League would start the FA Cup on the
 * African Cup of Nations' event. So the lea/mov pair that names the table is replaced by a jump
 * to a stub that asks the mode on every read: the extended copy in Cup mode (7), the game's
 * own rows in any other.
 *   14157e77d  48 8d 3d disp32   lea rdi, [table]
 *   14157e784  bd imm32          mov ebp, rows
 */
#define EVREAD_RVA 0x157e77du
#define EVREAD_LEN 12
static const unsigned char* g_ev_tab;
static uint32_t g_ev_n;
static const unsigned char* g_ev_game;
static const unsigned char* g_ev_cup;
static uint32_t g_ev_ngame, g_ev_ncup;

static void pick_events(uint64_t reg)
{
  /* Cup mode reads the extended copy; in any other mode a regulation above the game's
     own 175 (ours: the AFCON/ASEAN group masters and groups) reads it too, so the Master
     League builds those cups natively while shipped cups keep the game's table */
  int cup = cup_mode() || reg > 175;
  g_ev_tab = cup ? g_ev_cup : g_ev_game;
  g_ev_n = cup ? g_ev_ncup : g_ev_ngame;
}

/* for tools/test_cupmode.py: both tables, and the one a read in the current mode gets */
__declspec(dllexport) int fl26_cupmode_event_tables(const unsigned char** cup, uint32_t* ncup,
                                                    const unsigned char** game, uint32_t* ngame,
                                                    const unsigned char** now, uint32_t* nnow)
{
  if (!g_ev_cup) return 0;
  *cup = g_ev_cup; *ncup = g_ev_ncup; *game = g_ev_game; *ngame = g_ev_ngame;
  pick_events(0);
  *now = g_ev_tab; *nnow = g_ev_n;
  return 1;
}

static int put_evswitch(uintptr_t base, const unsigned char* game, int ngame, const unsigned char* cup, int ncup)
{
  unsigned char* site = (unsigned char*)(base + EVREAD_RVA);
  if (site[0] != 0x48 || site[1] != 0x8d || site[2] != 0x3d || site[7] != 0xbd) return 1;
  if (!game || !cup || ngame <= 0 || ncup <= 0) return 2;
  g_base = base;
  g_ev_game = game; g_ev_ngame = (uint32_t)ngame;
  g_ev_cup = cup;   g_ev_ncup = (uint32_t)ncup;
  g_ev_tab = cup;   g_ev_n = (uint32_t)ncup;
  unsigned char* stub = NULL;
  for (uintptr_t off = 0x10000000; off < 0x70000000 && !stub; off += 0x10000)
    stub = VirtualAlloc((void*)(base - off), 0x100, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!stub) return 3;
  int64_t dist = (int64_t)(intptr_t)stub - (int64_t)(intptr_t)(site + 5);
  if (dist > 0x7fffffffLL || dist < -0x80000000LL) return 4;
  static const unsigned char save[] = { 0x51, 0x52, 0x41, 0x50, 0x41, 0x51, 0x50, 0x41, 0x52, 0x41, 0x53,
                                        0x48, 0x83, 0xec, 0x28 };
  static const unsigned char restore[] = { 0x48, 0x83, 0xc4, 0x28, 0x41, 0x5b, 0x41, 0x5a, 0x58,
                                           0x41, 0x59, 0x41, 0x58, 0x5a, 0x59 };
  size_t n = 0;
  memcpy(stub + n, save, sizeof save); n += sizeof save;
  stub[n++] = 0x48; stub[n++] = 0x89; stub[n++] = 0xd1;              /* mov rcx, rdx (the regulation) */
  stub[n++] = 0xff; stub[n++] = 0x15;
  size_t call_disp = n; n += 4;
  memcpy(stub + n, restore, sizeof restore); n += sizeof restore;
  uint64_t pt = (uint64_t)(uintptr_t)&g_ev_tab, pn = (uint64_t)(uintptr_t)&g_ev_n;
  stub[n++] = 0x48; stub[n++] = 0xbf; memcpy(stub + n, &pt, 8); n += 8;     /* mov rdi, &g_ev_tab */
  stub[n++] = 0x48; stub[n++] = 0x8b; stub[n++] = 0x3f;                    /* mov rdi, [rdi]     */
  stub[n++] = 0x48; stub[n++] = 0xbd; memcpy(stub + n, &pn, 8); n += 8;     /* mov rbp, &g_ev_n   */
  stub[n++] = 0x8b; stub[n++] = 0x6d; stub[n++] = 0x00;                    /* mov ebp, [rbp]     */
  stub[n++] = 0xff; stub[n++] = 0x25; memset(stub + n, 0, 4); n += 4;
  uint64_t back = (uint64_t)(uintptr_t)(site + EVREAD_LEN);
  memcpy(stub + n, &back, 8); n += 8;
  int32_t disp = (int32_t)((stub + n) - (stub + call_disp + 4));
  memcpy(stub + call_disp, &disp, 4);
  uint64_t fn = (uint64_t)(uintptr_t)pick_events;
  memcpy(stub + n, &fn, 8); n += 8;
  FlushInstructionCache(GetCurrentProcess(), stub, n);
  DWORD old;
  if (!VirtualProtect(site, EVREAD_LEN, PAGE_EXECUTE_READWRITE, &old)) return 5;
  int32_t rel = (int32_t)dist;
  site[0] = 0xe9;
  memcpy(site + 1, &rel, 4);
  for (int i = 5; i < EVREAD_LEN; i++) site[i] = 0x90;
  VirtualProtect(site, EVREAD_LEN, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, EVREAD_LEN);
  return 0;
}

static int pots_src(uint64_t reg, void* vec)
{
  if (!cup_mode()) return 0;
  uintptr_t owner = *(uintptr_t*)(g_base + OWNER_RVA);
  unsigned char* block = owner ? *(unsigned char**)(owner + 0x48) : NULL;
  if (!block || !vec) return 0;
  unsigned id = (unsigned)(reg & 0xffff);
  unsigned char* r = ((regbyid_t)(g_base + REGBYID_FN))(block, id);
  if (!r || *(uint16_t*)r != id) return 0;
  uint32_t cid = *(uint32_t*)(r + 0x80);
  for (int i = 0; i < g_nconf; i++) {
    conf_t* c = &g_conf[i];
    if (c->cid != cid) continue;
    for (int k = 0; k < c->n; k++) {
      uint32_t v = c->slot[k];
      ((push_u32_t)(g_base + PUSH_U32_FN))(vec, &v);
    }
    if (c->said < 4) {
      c->said++;
      char line[400];
      size_t q = 0;
      line[0] = 0;
      for (int k = 0; k < c->n && q < sizeof line - 8; k++) q += (size_t)snprintf(line + q, sizeof line - q, " %u", c->slot[k]);
      logf_("pots: regulation %u (cid %u) takes its clubs from the filter's %d slot(s) only:%s", id, cid, c->n, line);
    }
    return 1;
  }
  return 0;
}

static int put_potsrc(unsigned char* stub)
{
  static const unsigned char head[POTSRC_LEN] = { 0x48, 0x89, 0x5c, 0x24, 0x20, 0x66, 0x89, 0x4c, 0x24, 0x08 };
  unsigned char* site = (unsigned char*)(g_base + POTSRC_RVA);
  if (memcmp(site, head, POTSRC_LEN) != 0) return 1;
  static const unsigned char save[] = { 0x51, 0x52, 0x41, 0x50, 0x41, 0x51, 0x50, 0x41, 0x52, 0x41, 0x53,
                                        0x48, 0x83, 0xec, 0x20 };
  static const unsigned char restore[] = { 0x48, 0x83, 0xc4, 0x20, 0x85, 0xc0, 0x41, 0x5b, 0x41, 0x5a, 0x58,
                                           0x41, 0x59, 0x41, 0x58, 0x5a, 0x59 };
  size_t n = 0;
  memcpy(stub + n, save, sizeof save); n += sizeof save;
  stub[n++] = 0xff; stub[n++] = 0x15;
  size_t call_disp = n; n += 4;
  memcpy(stub + n, restore, sizeof restore); n += sizeof restore;
  stub[n++] = 0x74; stub[n++] = 0x01;                 /* jz: not ours, the game's own */
  stub[n++] = 0xc3;                                   /* ours: the list is filled */
  memcpy(stub + n, site, POTSRC_LEN); n += POTSRC_LEN;
  stub[n++] = 0xff; stub[n++] = 0x25; memset(stub + n, 0, 4); n += 4;
  uint64_t back = (uint64_t)(site + POTSRC_LEN);
  memcpy(stub + n, &back, 8); n += 8;
  int32_t disp = (int32_t)((stub + n) - (stub + call_disp + 4));
  memcpy(stub + call_disp, &disp, 4);
  uint64_t fn = (uint64_t)(uintptr_t)pots_src;
  memcpy(stub + n, &fn, 8); n += 8;
  FlushInstructionCache(GetCurrentProcess(), stub, n);
  DWORD old;
  if (!VirtualProtect(site, POTSRC_LEN, PAGE_EXECUTE_READWRITE, &old)) return 2;
  int32_t rel = (int32_t)(stub - (site + 5));
  site[0] = 0xe9;
  memcpy(site + 1, &rel, 4);
  for (int i = 5; i < POTSRC_LEN; i++) site[i] = 0x90;
  VirtualProtect(site, POTSRC_LEN, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, POTSRC_LEN);
  return 0;
}

/* The dates of a shipped knockout cup in Cup mode. 0x14157f810 dates a regulation by its id: a
 * switch (regs 1..0xaf: case byte at 0x1415802e8 + reg - 1, case RVA at 0x1415801ec + 4 * case)
 * whose case for a cup tail-jumps to the cup's own date function:
 *   4c 8d 45 20  48 8b d3  0f b7 cf  48 83 c4 20  5f 5b 5d  e9 rel32
 * which appends {u32 day of the year, u32 round kind, u32 leg} records from a table: the Super Cup
 * (7, 0x14298dee8) on day 222, the FA Cup (23..28, 53, 122, 123, 125: 0x14298e950) from day 251 to
 * 135 of the next year. The Cup mode season is the calendar year from 1 January, so those days fell
 * before the hub and the season build played them: runner-up of the Super Cup, out in the second
 * round of the FA Cup, never a match of the user's. The jump of each such case goes to a stub that
 * runs the cup's function and then, in Cup mode only, lays the records it added from day 62 (4 March,
 * the Sudamericana's first day), in their order (a day before the first is in the next year), the
 * gaps kept but cut to a week. fl26swiss hooks the entry of 0x14157f810 and reaches the switch
 * through its trampoline, so the case still runs; any other mode gets the game's own records. */
#define DSW_IDX    0x15802e8u
#define DSW_JMP    0x15801ecu
#define DSW_TOP    0xafu
#define KO_FIRST   62u
#define KO_GAP     7u
#define KO_MAXREC  64
#define KO_MAXFN   32
static const unsigned char CASE_HEAD[17] = { 0x4c, 0x8d, 0x45, 0x20, 0x48, 0x8b, 0xd3, 0x0f, 0xb7, 0xcf,
                                             0x48, 0x83, 0xc4, 0x20, 0x5f, 0x5b, 0x5d };
static unsigned char g_dsaid[DSW_TOP + 1];

static int ko_native(unsigned id)
{
  for (int i = 0; i < g_ncups; i++)
    if (g_cups[i].groups == 0 && g_cups[i].master == id && id <= DSW_TOP) return 1;
  return 0;
}

/* a knockout cup of ours (above the switch's 175) copied from a shipped knockout cup of the list: the
   template's reg, else 0 */
static unsigned ko_like(unsigned id)
{
  if (id <= DSW_TOP) return 0;
  for (int i = 0; i < g_ncups; i++)
    if (g_cups[i].groups == 0 && g_cups[i].master == id && g_cups[i].like_master == g_cups[i].like_ko &&
        ko_native(g_cups[i].like_master)) return g_cups[i].like_master;
  return 0;
}

/* lays n records (12 bytes, the day first) from KO_FIRST: the order and the gaps of the shipped days,
   a gap cut to KO_GAP; returns the last day */
static unsigned ko_lay(unsigned char* r, size_t n)
{
  uint32_t first = *(uint32_t*)r, rel[KO_MAXREC], uniq[KO_MAXREC], at[KO_MAXREC];
  size_t nu = 0;
  for (size_t i = 0; i < n; i++) {
    uint32_t d = *(uint32_t*)(r + 12 * i);
    rel[i] = d >= first ? d - first : d + 365 - first;
    size_t k = 0;
    while (k < nu && uniq[k] < rel[i]) k++;
    if (k < nu && uniq[k] == rel[i]) continue;
    memmove(uniq + k + 1, uniq + k, (nu - k) * sizeof uniq[0]);
    uniq[k] = rel[i];
    nu++;
  }
  at[0] = 0;
  for (size_t k = 1; k < nu; k++) {
    uint32_t gap = uniq[k] - uniq[k - 1];
    at[k] = at[k - 1] + (gap > KO_GAP ? KO_GAP : gap);
  }
  unsigned last = KO_FIRST;
  for (size_t i = 0; i < n; i++) {
    size_t k = 0;
    while (uniq[k] != rel[i]) k++;
    *(uint32_t*)(r + 12 * i) = KO_FIRST + at[k];
    if (KO_FIRST + at[k] > last) last = KO_FIRST + at[k];
  }
  return last;
}

/* the stub's second call: reg in cx, the vector {begin, end, ...}, its size in bytes before the call */
__declspec(dllexport) void fl26_cupmode_ko_dates(uint64_t reg, unsigned char* vec, uint64_t before)
{
  unsigned id = (unsigned)(reg & 0xffff);
  if (!vec || !cup_mode() || co_count(id) || !(ko_native(id) || ko_like(id))) return;
  unsigned char* b = *(unsigned char**)vec;
  unsigned char* e = *(unsigned char**)(vec + 8);
  if (!b || e <= b) return;
  size_t n = (size_t)(e - b) / 12, n0 = (size_t)before / 12;
  if (n0 >= n || n - n0 > KO_MAXREC) return;
  unsigned char* r = b + 12 * n0;
  uint32_t d0 = *(uint32_t*)r, dl = *(uint32_t*)(r + 12 * (n - n0 - 1));
  unsigned last = ko_lay(r, n - n0);
  static int said_like;
  if (id <= DSW_TOP ? g_dsaid[id] < 2 : said_like < 4) {
    if (id <= DSW_TOP) g_dsaid[id]++; else said_like++;
    logf_("dates: reg %u in Cup mode, %u record(s) from day %u (last %u) laid on days %u..%u", id,
          (unsigned)(n - n0), d0, dl, KO_FIRST, last);
  }
}

static unsigned char* date_stub(unsigned char* at, uintptr_t fn)
{
  static const unsigned char a[] = { 0x53, 0x56, 0x57, 0x48, 0x83, 0xec, 0x30, 0x89, 0xcb, 0x48, 0x89, 0xd6,
                                     0x48, 0x8b, 0x7a, 0x08, 0x48, 0x2b, 0x3a, 0x48, 0xb8 };
  static const unsigned char b[] = { 0xff, 0xd0, 0x48, 0x89, 0x44, 0x24, 0x20, 0x89, 0xd9, 0x48, 0x89, 0xf2,
                                     0x49, 0x89, 0xf8, 0x48, 0xb8 };
  static const unsigned char c[] = { 0xff, 0xd0, 0x48, 0x8b, 0x44, 0x24, 0x20, 0x48, 0x83, 0xc4, 0x30,
                                     0x5f, 0x5e, 0x5b, 0xc3 };
  uint64_t f = fn, g = (uint64_t)(uintptr_t)fl26_cupmode_ko_dates;
  size_t n = 0;
  memcpy(at + n, a, sizeof a); n += sizeof a;
  memcpy(at + n, &f, 8); n += 8;
  memcpy(at + n, b, sizeof b); n += sizeof b;
  memcpy(at + n, &g, 8); n += 8;
  memcpy(at + n, c, sizeof c); n += sizeof c;
  FlushInstructionCache(GetCurrentProcess(), at, n);
  return at + ((n + 15) & ~(size_t)15);
}

/* A cup of ours is above the switch's last case (175): 0x14157f84b `ja 0x14158013b` sends it to the
 * default, which adds no record, so a knockout cup of ours had no date and no match in Cup mode. The
 * jump goes to a stub that asks ko_like_stub: in Cup mode, for a cup copied from a shipped knockout of
 * the list (the Carabao Cup from the FA Cup), the stub of the template's function, which the stub then
 * enters as the template's case does (r8 = rbp + 0x20, rdx = the vector, cx = the cup's own reg: the
 * function reads the cup's own regulation record for its legs) -- its records are laid from the hub as
 * the template's are. Anything else goes on to the default. */
#define DSW_DEFAULT_JA  0x157f84bu
#define DSW_DEFAULT     0x158013bu
static uintptr_t g_kfn[KO_MAXFN], g_kcase[KO_MAXFN];
static unsigned char* g_kstub[KO_MAXFN];
static int g_nkfn, g_nkcase;

static uintptr_t case_of(unsigned id)
{
  unsigned char k = *(const unsigned char*)(g_base + DSW_IDX + id - 1);
  return g_base + (uintptr_t)(intptr_t)*(const int32_t*)(g_base + DSW_JMP + 4u * k);
}

__declspec(dllexport) uintptr_t fl26_cupmode_ko_like_stub(uint64_t reg)
{
  unsigned id = (unsigned)(reg & 0xffff), like = ko_like(id);
  if (!like || !cup_mode()) return 0;
  uintptr_t t = case_of(like);
  for (int i = 0; i < g_nkcase; i++)
    if (g_kcase[i] == t) return t + 22 + (uintptr_t)(intptr_t)*(const int32_t*)(t + 18);
  return 0;
}

static int put_default(uintptr_t base, unsigned char* at)
{
  unsigned char* site = (unsigned char*)(base + DSW_DEFAULT_JA);
  if (site[0] != 0x0f || site[1] != 0x87) return 1;
  if ((uintptr_t)(site + 6) + (uintptr_t)(intptr_t)*(const int32_t*)(site + 2) != base + DSW_DEFAULT) return 2;
  static const unsigned char a[] = { 0x48, 0x83, 0xec, 0x30, 0x48, 0x89, 0x44, 0x24, 0x28, 0x89, 0xf9, 0x48, 0xb8 };
  static const unsigned char b[] = { 0xff, 0xd0, 0x49, 0x89, 0xc3, 0x48, 0x8b, 0x44, 0x24, 0x28, 0x48, 0x83, 0xc4, 0x30,
                                     0x4d, 0x85, 0xdb, 0x74, 0x14,
                                     0x4c, 0x8d, 0x45, 0x20, 0x48, 0x8b, 0xd3, 0x0f, 0xb7, 0xcf, 0x48, 0x83, 0xc4, 0x20,
                                     0x5f, 0x5b, 0x5d, 0x41, 0xff, 0xe3,
                                     0xff, 0x25, 0x00, 0x00, 0x00, 0x00 };
  uint64_t f = (uint64_t)(uintptr_t)fl26_cupmode_ko_like_stub, d = (uint64_t)(base + DSW_DEFAULT);
  size_t n = 0;
  memcpy(at + n, a, sizeof a); n += sizeof a;
  memcpy(at + n, &f, 8); n += 8;
  memcpy(at + n, b, sizeof b); n += sizeof b;
  memcpy(at + n, &d, 8); n += 8;
  FlushInstructionCache(GetCurrentProcess(), at, n);
  int64_t rel = (int64_t)(intptr_t)at - (int64_t)(intptr_t)(site + 6);
  if (rel > 0x7fffffffLL || rel < -0x80000000LL) return 3;
  DWORD old;
  if (!VirtualProtect(site, 6, PAGE_EXECUTE_READWRITE, &old)) return 4;
  int32_t r32 = (int32_t)rel;
  memcpy(site + 2, &r32, 4);
  VirtualProtect(site, 6, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, 6);
  return 0;
}

static void install_dates(uintptr_t base, unsigned char* page, size_t cap)
{
  uintptr_t* fns = g_kfn;
  uintptr_t* cases = g_kcase;
  unsigned char** stubs = g_kstub;
  int nf = 0, nc = 0, bad = 0;
  unsigned char* next = page;
  for (int i = 0; i < g_ncups; i++) {
    unsigned id = g_cups[i].master;
    if (g_cups[i].groups || id < 1 || id > DSW_TOP || co_count(id)) continue;
    unsigned char k = *(const unsigned char*)(base + DSW_IDX + id - 1);
    uintptr_t t = base + (uintptr_t)(intptr_t)*(const int32_t*)(base + DSW_JMP + 4u * k);
    const unsigned char* code = (const unsigned char*)t;
    int seen = 0;
    for (int j = 0; j < nc; j++) seen |= cases[j] == t;
    if (seen) continue;
    if (nc == KO_MAXFN) break;
    if (memcmp(code, CASE_HEAD, sizeof CASE_HEAD) || code[17] != 0xe9) {
      logf_("dates: reg %u's case at %#llx is not as expected; its dates stay the game's", id,
            (unsigned long long)(t - base));
      bad++;
      continue;
    }
    uintptr_t fn = t + 22 + (uintptr_t)(intptr_t)*(const int32_t*)(code + 18);
    int j = 0;
    while (j < nf && fns[j] != fn) j++;
    if (j == nf) {
      if (nf == KO_MAXFN || (size_t)(next - page) + 0x60 > cap) break;
      fns[nf] = fn;
      stubs[nf] = next;
      next = date_stub(next, fn);
      nf++;
    }
    int64_t rel = (int64_t)(intptr_t)stubs[j] - (int64_t)(t + 22);
    if (rel > 0x7fffffffLL || rel < -0x80000000LL) { bad++; continue; }
    DWORD old;
    if (!VirtualProtect((void*)(t + 18), 4, PAGE_EXECUTE_READWRITE, &old)) { bad++; continue; }
    int32_t r32 = (int32_t)rel;
    memcpy((void*)(t + 18), &r32, 4);
    VirtualProtect((void*)(t + 18), 4, old, &old);
    FlushInstructionCache(GetCurrentProcess(), (void*)t, 22);
    cases[nc++] = t;
  }
  g_nkfn = nf;
  g_nkcase = nc;
  logf_("dates: %d case(s) of the date switch, %d function(s), laid from day %u in Cup mode%s", nc, nf, KO_FIRST,
        bad ? " (some cases left as they were)" : "");
  int nlike = 0;
  for (int i = 0; i < g_ncups; i++) nlike += ko_like(g_cups[i].master) != 0;
  if (!nlike) return;
  int e = (size_t)(next - page) + 0x60 > cap ? 5 : put_default(base, next);
  if (e) logf_("dates: the switch's default at %#x is not as expected (%d); %d cup(s) of ours stay undated", DSW_DEFAULT_JA, e, nlike);
  else logf_("dates: %d knockout cup(s) of ours dated as the shipped cup they copy, in Cup mode", nlike);
}

typedef struct { uint32_t rva; const char* head; int len; void* fn; const char* name; } hook_t;

static const hook_t HOOKS[] = {
  { ASSIGN_RVA, "\x48\x8b\xc4\x55\x41\x54", 6, (void*)on_assign, "assign" },
  { START_RVA,  "\x48\x89\x4c\x24\x08\x55", 6, (void*)on_start,  "start" },
};

static int put_hook(unsigned char* stub, const hook_t* h)
{
  unsigned char* site = (unsigned char*)(g_base + h->rva);
  if (memcmp(site, h->head, (size_t)h->len) != 0) return 1;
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
  int32_t disp = (int32_t)((stub + n) - (stub + call_disp + 4));
  memcpy(stub + call_disp, &disp, 4);
  uint64_t fn = (uint64_t)h->fn;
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
  return 0;
}

/* FL_2027.exe ends the Groupings screen's init in a cave (0x1426da7a0) that closes the screen at
 * once for competitions 2 and 3: the Champions and Europa League were drawn and the table of 36 was
 * never shown nor editable. In Cup mode that close is dropped; any other mode keeps it.
 *   1426da7b8  e8 23 6a 76 fe   call 0x140e411e0   (screen, 1) */
#define SKIP_CALL  0x26da7b8u
#define CLOSE_FN   0xe411e0u
typedef void (*close_t)(void*, int);

static void keep_league_draw(void* screen, int result)
{
  if (cup_mode()) { logf_("draw: the league phase draw stays on screen"); return; }
  ((close_t)(g_base + CLOSE_FN))(screen, result);
}

/* The screen builds two pages of groups for any competition but 2, 5 and 48: first its play-off
 * ties (the call below), then its group stage. For the Europa League the page shown as "Group A"
 * was the eight ties of regulation 188, and the season then never reached a match; the Conference
 * has the same with 189. In Cup mode that first page is left empty for both, as the game itself
 * does for the Champions League.
 *   140b2ef5f  e8 9c 33 a1 00   call 0x141542300   (vector<u16>* out, int* cid, int phase) */
#define PAGE_CALL  0xb2ef5fu
#define PAGE2_CALL 0xb2f128u
#define PHASE_FN   0x1542300u
typedef void (*phase_t)(void*, const int*, int);

/* the second page call (0x140b2f128, phase 2): the AFCON's group page, built with the
   Euro's cid so it lists six groups instead of the native knockout's pages */
static void page_groups(void* out, const int* cid, int phase)
{
  if (cup_mode() && domestic_reg(*cid)) {
    int ref=5;
    ((phase_t)(g_base+PHASE_FN))(out,&ref,phase);
    return;
  }
  if (cup_mode() && *cid == 36) { int c33 = 33; ((phase_t)(g_base + PHASE_FN))(out, &c33, phase); return; }
  ((phase_t)(g_base + PHASE_FN))(out, cid, phase);
}

static void first_page(void* out, const int* cid, int phase)
{
  if (cup_mode() && domestic_reg(*cid)) {
    int ref=5;
    ((phase_t)(g_base+PHASE_FN))(out,&ref,phase);
    return;
  }
  if (cup_mode() && *cid == 36) { int c33 = 33; ((phase_t)(g_base + PHASE_FN))(out, &c33, phase); return; }
  if (cup_mode() && (*cid == 3 || *cid == 174)) {
    logf_("draw: competition %d draws its league phase only", *cid);
    return;
  }
  ((phase_t)(g_base + PHASE_FN))(out, cid, phase);
}

/* turns the 5-byte call at rva into a call of ours */
static int put_call(uint32_t rva, const unsigned char* want, void* target)
{
  unsigned char* site = (unsigned char*)(g_base + rva);
  if (memcmp(site, want, 5) != 0) return 1;
  unsigned char* stub = NULL;
  for (uintptr_t off = 0x20000000; !stub && off < 0x78000000; off += 0x00400000)
    stub = VirtualAlloc((void*)(g_base + off), 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!stub) return 2;
  stub[0] = 0xff; stub[1] = 0x25; memset(stub + 2, 0, 4);
  uint64_t fn = (uint64_t)(uintptr_t)target;
  memcpy(stub + 6, &fn, 8);
  FlushInstructionCache(GetCurrentProcess(), stub, 14);
  DWORD old;
  if (!VirtualProtect(site, 5, PAGE_EXECUTE_READWRITE, &old)) return 3;
  int32_t rel = (int32_t)(stub - (site + 5));
  memcpy(site + 1, &rel, 4);
  VirtualProtect(site, 5, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, 5);
  return 0;
}

/* The league phase on the draw screen. It is one group of 36 and a box of the screen has four
 * rows, so the screen showed four clubs. The data stays one group; only the view is cut into nine
 * boxes of four:
 *   - the layout of the Champions and Conference League is the Europa League's (12 boxes);
 *   - while the screen draws (0x140b31330), its two vectors (+0x90 groups, +0xa8 pages) point at
 *     nine views of the one group, and the boxes are titled with their places;
 *   - the cursor's (box, row) is read as club box*4 + row of the one group, and the cursor goes
 *     back to box row/4 after a club was changed. */
#define BOX_ROWS    4
#define BOXES_MAX   16
#define DRAW_FN     0xb31330u
#define FOCUSGRP_FN 0xb2f920u
#define FOCUSROW_FN 0xe3d120u
#define FOCUSBOX_FN 0xe3d130u
#define SETFOCUS_FN 0xe411f0u
#define ROOT_FN     0xe3dc90u
#define SETTEXT_FN  0xe48bf0u
#define LAYOUT_SITE 0xca521fu     /* 8b 83 c4 00 00 00   mov eax, [rbx+0xc4]: the layout's switch */
#define COUNT_SLOT  0x2722888u    /* the screen's "clubs in a group" method: 36 for 2 and 3, else 4 */
#define COUNT_FN    0x26da5c0u

typedef struct { uint16_t id; uint16_t pad[3]; uint32_t* b; uint32_t* e; uint32_t* cap; } view_t;
typedef struct { uint16_t* b; uint16_t* e; uint16_t* cap; } page_t;
typedef struct { void* b; void* e; void* cap; } span_t;
typedef void  (*screen_t)(void*);
typedef int   (*screeni_t)(void*);
typedef unsigned (*screenu_t)(void*);
typedef void  (*focus_t)(void*, int, int, char, float, float);
typedef void* (*root_t)(void*);
typedef void* (*child_t)(void*, const char*);
typedef void  (*text_t)(void*, const void*, int, int);

static int league_cid(const unsigned char* screen)
{
  int c = *(const int*)(screen + 0xc4);
  return (c == 2 || c == 3 || c == 174) && cup_mode();
}

/* the one big group the screen shows, NULL on any other screen */
static view_t* league_group(unsigned char* screen)
{
  if (!league_cid(screen)) return NULL;
  span_t* groups = (span_t*)(screen + 0x90);
  span_t* pages = (span_t*)(screen + 0xa8);
  uint32_t cur = *(uint32_t*)(screen + 0xe8);
  view_t* g = (view_t*)groups->b;
  size_t ng = (size_t)((view_t*)groups->e - g);
  if (!g || !ng || !pages->b || cur >= (size_t)((page_t*)pages->e - (page_t*)pages->b)) return NULL;
  page_t* page = (page_t*)pages->b + cur;
  if (page->e - page->b != 1) return NULL;
  view_t* found = g;
  for (size_t i = 0; i < ng; i++) if (g[i].id == page->b[0]) { found = &g[i]; break; }
  size_t n = (size_t)(found->e - found->b);
  return n > BOX_ROWS && n <= BOX_ROWS * BOXES_MAX ? found : NULL;
}

static void* child_of(void* widget, const char* name)
{
  void* list = (unsigned char*)widget + 0x98;
  return ((child_t)(*(void***)list)[1])(list, name);
}

static int elite_columns(unsigned char* screen)
{
  if (*(int*)(screen + 0xc4) != 8) return 0;
  void* root = ((root_t)(g_base + ROOT_FN))(screen);
  if (!root) return 0;
  void* west = child_of(root, "p_team_0");
  void* east = child_of(root, "p_team_1");
  if (!west || !east || !child_of(west, "c_team_15") || !child_of(east, "c_team_15")) return 0;
  return 1;
}

/* One group of 36 in a single panel: the private conference36.bin carries c_team_0..35. */
static int league_panel(unsigned char* screen)
{
  int cid = *(int*)(screen + 0xc4);
  if ((cid != 2 && cid != 3 && cid != 174) || !cup_mode()) return 0;
  char path[MAX_PATH];
  snprintf(path, sizeof path, "%sfl27acle\\conference36.bin", g_dir);
  if (GetFileAttributesA(path) == INVALID_FILE_ATTRIBUTES) return 0;
  void* root = ((root_t)(g_base + ROOT_FN))(screen);
  void* panel = root ? child_of(root, "p_team_0") : NULL;
  return panel && child_of(panel, "c_team_35") ? 1 : 0;
}

static int u15_render, u15_first;
static int pair_preview(unsigned char* screen);
static int tree_preview(unsigned char* screen);
static unsigned char* tree_record(uint32_t handle);
static int pair_cup(int cid);
static int ic_render, title_final;
static unsigned ic_seen;
static const char* const ic_title[5]={"1 Previa","2 Africa-Asia-Oceania","3 Las Americas","4 Challenger","5 Final"};
static unsigned char ic_records[10][0x690];

static void title_boxes(unsigned char* screen, int boxes, int clubs)
{
  void* root = ((root_t)(g_base + ROOT_FN))(screen);
  for (int k = 0; root && k < boxes; k++) {
    char name[16];
    snprintf(name, sizeof name, "p_team_%d", k);
    void* box = child_of(root, name);
    void* title = box ? child_of(box, "groupName") : NULL;
    if (!title) continue;
    struct { char buf[16]; uint64_t size, cap; } text = { { 0 }, 0, 15 };
    const char* longer = NULL;   /* more than the string holds inline: it points at the text */
    int last = (k + 1) * BOX_ROWS;
    snprintf(text.buf, sizeof text.buf, "Fase Liga %d-%d", k * BOX_ROWS + 1, last < clubs ? last : clubs);
    if (clubs == 36 && boxes == 1) snprintf(text.buf, sizeof text.buf, "Fase Liga (36)");
    int acl2 = acl2_config();
    if (acl2 >= 0 && *(int*)(screen + 0xc4) == (int)g_cups[acl2].cid) {
      snprintf(text.buf, sizeof text.buf, "Grupo %c", 'A' + k);
    } else {
    int acle = acle_config();
    if (acle >= 0 && *(int*)(screen + 0xc4) == (int)g_cups[acle].cid) {
      if (boxes == 2 && clubs == 32 && g_cups[acle].cid == 8) {
        snprintf(text.buf, sizeof text.buf, "Zona %s (16)", k ? "Este" : "Oeste");
      } else if (g_acle_groups == 2) {
        int per_box = g_acle_per / 4;
        int zone = per_box ? k / per_box : 0;
        snprintf(text.buf, sizeof text.buf, "%c - %s %d", 'A'+k, zone ? "Este" : "Oeste",
                 per_box ? k % per_box + 1 : 1);
      } else {
        int last = (k + 1) * BOX_ROWS;
        snprintf(text.buf, sizeof text.buf, "Fase Liga %d-%d", k * BOX_ROWS + 1,
                 last < clubs ? last : clubs);
      }
    }
    }
    if (domestic.render) snprintf(text.buf,sizeof text.buf,"%s",domestic.title[k]);
    if (ic_render) {
      if (strlen(ic_title[k]) < sizeof text.buf) snprintf(text.buf,sizeof text.buf,"%s",ic_title[k]);
      else longer = ic_title[k];
    }
    if (title_final) snprintf(text.buf,sizeof text.buf,"Final");
    if (u15_render) {
      int j=u15_first+k%4;
      if (k<4) snprintf(text.buf,sizeof text.buf,"Grupo %s%c  %d/8",j<26?"":"A",'A'+j%26,1+u15_first/4);
      else snprintf(text.buf,sizeof text.buf,"%s%c  4-%d   L/R",j<26?"":"A",'A'+j%26,j==8 || j==21 || j==26?5:6);
    }
    text.size = strlen(longer ? longer : text.buf);
    if (longer) {
      memcpy(text.buf, &longer, sizeof longer);
      text.cap = text.size;
    }
    ((text_t)(g_base + SETTEXT_FN))(title, &text, 0, 0);
  }
}

static int elite_view(unsigned char* screen, view_t** zones)
{
  if (*(int*)(screen + 0xc4) != 8 || !cup_mode()) return 0;
  span_t* groups = (span_t*)(screen + 0x90);
  span_t* pages = (span_t*)(screen + 0xa8);
  view_t* g = groups->b;
  page_t* page = pages->b;
  if (!g || (view_t*)groups->e - g != 2 || !page || (page_t*)pages->e - page != 1 ||
      !page->b || page->e - page->b != 2) return 0;
  for (int i = 0; i < 2; i++) {
    zones[i] = g + (g[0].id == page->b[i] ? 0 : 1);
    if (zones[i]->id != page->b[i] || !zones[i]->b || zones[i]->e - zones[i]->b != 16) return 0;
  }
  return zones[0] != zones[1];
}

static unsigned char u15_records[189][0x690];
static uint32_t u15_handles[189];

static void draw_rows(unsigned char* screen,const view_t* views,int n,int capacity)
{
  typedef void* (*row_fn)(void*,int);
  typedef void (*visible_fn)(void*,char,int);
  void* root=((root_t)(g_base+ROOT_FN))(screen);
  if (!root) return;
  for (int k=0;k<8;k++) {
    char name[16];
    snprintf(name,sizeof name,"p_team_%d",k);
    void* box=child_of(root,name);
    if (!box) continue;
    int count=k<n?(int)(views[k].e-views[k].b):0;
    ((visible_fn)(g_base+0xe4c240))(box,count>0,2);
    if (!count) continue;
    for (int i=0;i<capacity;i++) {
      void* row=((row_fn)(g_base+0xe5a790))(box,i);
      if (row) ((visible_fn)(g_base+0xe4c240))(row,i<count,2);
    }
  }
}

static int u15_preview(unsigned char* screen)
{
  if (*(int*)(screen+0xc4)!=3172 || !cup_mode()) return 0;
  static const uint8_t order[32]={0,1,2,3,4,5,6,7,30,8,9,10,11,12,13,14,15,16,17,18,19,31,20,21,22,23,29,24,25,26,27,28};
  span_t* groups=(span_t*)(screen+0x90);
  span_t* pages=(span_t*)(screen+0xa8);
  unsigned cur=*(uint32_t*)(screen+0xe8);
  if (!pages->b || cur>=(size_t)((page_t*)pages->e-(page_t*)pages->b)) return 0;
  page_t* original=(page_t*)pages->b+cur;
  if (!original->b || original->e<=original->b) return 0;
  uint32_t user=cup_user();
  if (!u15_handles[0]) {
    char path[MAX_PATH+32],line[256];
    snprintf(path,sizeof path,"%sfl27u15.txt",g_dir);
    FILE* f=fopen(path,"rb");
    if (!f) return 0;
    int n=0;
    while (n<189 && fgets(line,sizeof line,f)) {
      unsigned id;
      int used=0;
      if (sscanf(line,"%u %n",&id,&used)!=1 || !used || !id || id>=0x3ffff) break;
      int b=n<144?n/48:n<174?3:4;
      int i=0;
      while (i<g_ncups && g_cups[i].master!=3831u+b) i++;
      int pos=n-(b==4?174:b*48);
      if (i==g_ncups || pos>=g_nnat[i] || g_nat[i][pos]!=(id<<14)) break;
      uint32_t h=(id<<14)|n;
      u15_handles[n]=h;
      *(uint32_t*)u15_records[n]=h;
      line[strcspn(line,"\r\n")]=0;
      snprintf((char*)u15_records[n]+4,72,"%.71s",line+used);
      n++;
    }
    fclose(f);
    if (n!=189) { u15_handles[0]=0; return 0; }
  }
  int at=club_at(u15_handles,189,user);
  for (int i=0;i<189;i++) u15_records[i][0x41d]=i==at?0:0xff;
  static uint32_t last_user;
  static uintptr_t last_screen;
  if (last_user!=user || last_screen!=(uintptr_t)screen) {
    int g=at<0?0:at<174?at/6:29+(at-174)/5;
    for (int j=0;j<32;j++) if (order[j]==g) u15_first=j&~3;
  }
  last_user=user;
  last_screen=(uintptr_t)screen;
  void* root=((root_t)(g_base+ROOT_FN))(screen);
  void* panel=root?child_of(root,"p_team_0"):NULL;
  int six=panel && child_of(panel,"c_team_5");
  int boxes=six?4:8;
  view_t views[8]={0};
  uint16_t ids[8];
  for (int k=0;k<boxes;k++) {
    int g=order[u15_first+k%4];
    int start=g<29?6*g:174+5*(g-29);
    ids[k]=k?(uint16_t)(0xff00+k):original->b[0];
    views[k].id=ids[k];
    views[k].b=u15_handles+start+3*(k/4);
    int count=six?(g>=29?5:6):((g>=29 && k>=4)?2:3);
    views[k].cap=views[k].e=views[k].b+count;
  }
  page_t page={ids,ids+boxes,ids+boxes};
  span_t keep=*groups,old=*pages;
  *groups=(span_t){views,views+boxes,views+boxes};
  *pages=(span_t){&page,&page+1,&page+1};
  *(uint32_t*)(screen+0xe8)=0;
  u15_render=1;
  ((screen_t)(g_base+DRAW_FN))(screen);
  draw_rows(screen,views,boxes,six?6:4);
  title_boxes(screen,boxes,189);
  logf_("U15: page %d/8, %d team lookups, user %u, %d panels",1+u15_first/4,u15_render-1,user>>14,boxes);
  u15_render=0;
  *groups=keep;
  *pages=old;
  *(uint32_t*)(screen+0xe8)=cur;
  return 1;
}

static int domestic_preview(unsigned char* screen)
{
  int reg=domestic_reg(*(int*)(screen+0xc4));
  if (!reg || !cup_mode() || !domestic_plan(reg,cup_user())) return 0;
  g_current_reg=(uint16_t)reg;
  span_t* groups=(span_t*)(screen+0x90);
  span_t* pages=(span_t*)(screen+0xa8);
  unsigned cur=*(uint32_t*)(screen+0xe8);
  if (!pages->b || cur>=(size_t)((page_t*)pages->e-(page_t*)pages->b)) return 0;
  page_t* p=(page_t*)pages->b+cur;
  if (!p->b || p->e<=p->b) return 0;
  if (tree_cup(reg)) return tree_preview(screen);
  view_t views[8]={0};
  uint16_t ids[8];
  int page=domestic.page,boxes=0,capacity=8;
  int grouping=reg==31 || reg==272;
  int rows=grouping?8:4;
  int betplay=reg==126 || reg==539;
  int knockout=reg==126 && page==2;
  for (int k=0;k<(betplay?2:grouping?4:8);k++) {
    int first,count;
    char* label=domestic.title[k];
    if (betplay) {
      if (knockout) {
        first=20+8*k;
        count=8;
        snprintf(label,16,"Llave %d-%d",1+4*k,4+4*k);
      } else {
        first=(page*2+k)*5;
        count=5;
        snprintf(label,16,"Grupo %c",'A'+page*2+k);
      }
      capacity=knockout?8:5;
    } else {
      first=page*32+rows*k;
      count=first<domestic.n?(domestic.n-first<rows?domestic.n-first:rows):0;
      snprintf(label,16,"Grupo %d %d/%d",page*4+k+1,page+1,domestic.pages);
    }
    if (!count || first+count>domestic.n) break;
    ids[k]=k?(uint16_t)(0xff00+k):p->b[0];
    views[k].id=ids[k];
    views[k].b=domestic.clubs+first;
    views[k].cap=views[k].e=views[k].b+count;
    boxes++;
  }
  if (!boxes) return 0;
  page_t current={ids,ids+boxes,ids+boxes};
  span_t oldg=*groups,oldp=*pages;
  *groups=(span_t){views,views+boxes,views+boxes};
  *pages=(span_t){&current,&current+1,&current+1};
  *(uint32_t*)(screen+0xe8)=0;
  domestic.render=1;
  ((screen_t)(g_base+DRAW_FN))(screen);
  draw_rows(screen,views,boxes,capacity);
  title_boxes(screen,boxes,domestic.n);
  logf_("draw plan: reg %d page %d/%d rows=%d",reg,page+1,domestic.pages,domestic.render-1);
  domestic.render=0;
  *groups=oldg; *pages=oldp;
  *(uint32_t*)(screen+0xe8)=cur;
  return 1;
}
__declspec(dllexport) int fl26_cupmode_draw_turn(unsigned char* screen,int step)
{
  int cid=*(int*)(screen+0xc4);
  if (!cup_mode() || (step!=1 && step!=-1)) return 0;
  if (cid==3172) {
    u15_first=(u15_first+32+4*step)%32;
    return u15_preview(screen);
  }
  int reg=domestic_reg(cid);
  if (!reg || reg!=domestic.reg || domestic.pages<2) return 0;
  domestic.page=(domestic.page+domestic.pages+step)%domestic.pages;
  return domestic_preview(screen);
}

static int draw_keys(void)
{
  typedef SHORT (WINAPI *key_fn)(int);
  typedef DWORD (WINAPI *pad_fn)(DWORD,void*);
  static key_fn key;
  static pad_fn pad;
  static int checked;
  static unsigned connected;
  static ULONGLONG rescan;
  if (!checked) {
    checked=1;
    HMODULE u=GetModuleHandleA("user32.dll");
    if (u) key=(key_fn)(void*)GetProcAddress(u,"GetAsyncKeyState");
    const char* names[]={"xinput1_3.dll","xinput1_4.dll","xinput9_1_0.dll"};
    for (int i=0;i<3 && !pad;i++) {
      HMODULE h=GetModuleHandleA(names[i]);
      if (h) pad=(pad_fn)(void*)GetProcAddress(h,"XInputGetState");
    }
    logf_("draw input: keyboard=%d xinput=%d",key!=NULL,pad!=NULL);
  }
  int keys=0;
  if (key) {
    if ((key('L')|key(VK_PRIOR)|key(VK_LEFT))&0x8000) keys|=1;
    if ((key('R')|key(VK_NEXT)|key(VK_RIGHT))&0x8000) keys|=2;
  }
  ULONGLONG now=GetTickCount64();
  int scan=now>=rescan;
  if (scan) rescan=now+3000;
  unsigned before=connected;
  for (unsigned i=0;pad && i<4;i++) {
    if (!scan && !(connected&(1u<<i))) continue;
    uint32_t data[4]={0};
    if (pad(i,data)) { connected&=~(1u<<i); continue; }
    connected|=1u<<i;
    if ((data[1]&0x104) || ((data[1]>>16)&255)>160) keys|=1;
    if ((data[1]&0x208) || (data[1]>>24)>160) keys|=2;
  }
  if (before!=connected) logf_("draw input: connected pads mask=%u",connected);
  return keys;
}

static void draw_poll(unsigned char* screen,int source)
{
  static int prev, seen[2];
  int cid=*(int*)(screen+0xc4);
  if ((cid!=3172 && !domestic_reg(cid)) || screen[0xc8] || !cup_mode()) return;
  if (!seen[source] || seen[source]==60) logf_("draw input: cid=%d source=%d frame=%d",cid,source,seen[source]);
  if (seen[source]<61) seen[source]++;
  int keys=draw_keys();
  int edge=keys&~prev;
  prev=keys;
  if (edge==1 || edge==2) {
    int ok=fl26_cupmode_draw_turn(screen,edge==1?-1:1);
    logf_("draw input: cid=%d direction=%d rendered=%d",cid,edge,ok);
  }
}

static int draw_update(unsigned char* screen)
{
  int state=((screeni_t)(g_base+0xb317e0))(screen);
  if (!state) draw_poll(screen,0);
  return state;
}

#include "fl27icdraw.h"
#include "fl27treedraw.h"

static void draw_frame(unsigned char* screen)
{
  ((screen_t)(g_base+0xb2ee30))(screen);
  static unsigned char* drawn;
  int cid=*(int*)(screen+0xc4);
  if (screen[0xc8] || !cup_mode() || (cid!=1 && pair_cup(cid)<0)) drawn=NULL;
  else if (screen!=drawn && (cid==1 ? ic_preview(screen) : pair_preview(screen))) drawn=screen;
  draw_poll(screen,1);
}

static void draw_controls(void)
{
  static const uint32_t slots[]={0x269a688,0x2722760,0x27229f0,0x2729948};
  int count=0;
  for (int i=0;i<4;i++) for (int j=0;j<2;j++) {
    uintptr_t* slot=(uintptr_t*)(g_base+slots[i]-(j?0x18:0));
    DWORD old;
    if (*slot!=g_base+(j?0xb2ee30:0xb317e0) || !VirtualProtect(slot,8,PAGE_READWRITE,&old)) continue;
    *slot=j?(uintptr_t)draw_frame:(uintptr_t)draw_update;
    VirtualProtect(slot,8,old,&old);
    count++;
  }
  logf_("draw controls: %d/8 frame and update slots",count);
}

static unsigned char* acle_draw_record(void* block, uint32_t handle)
{
  if (ic_render) {
    unsigned k=handle&0x3fff;
    if (k<10 && *(uint32_t*)ic_records[k]==handle) {
      ic_seen|=1u<<k;
      return ic_records[k];
    }
  }
  if (pair_render) {
    unsigned k=handle&0x3fff;
    if (k<2 && pair_handles[k]==handle) return pair_records[k];
  }
  if (domestic.render) {
    unsigned char* placeholder=tree_record(handle);
    if (placeholder) return placeholder;
  }
  if (domestic.render) {
    unsigned i=handle&0x3fff;
    if (i<(unsigned)domestic.n && domestic.clubs[i]==handle) {
      domestic.render++;
      return domestic.records[i];
    }
  }
  if (u15_render) {
    unsigned i=handle&0x3fff;
    if (i<189 && u15_handles[i]==handle) { u15_render++; return u15_records[i]; }
  }
  if (g_acle_render) {
    int i = club_at(g_acle_preview,32,handle);
    if (i>=0) {
      g_acle_render++;
      return g_acle_rows[i];
    }
  }
  return ((team_rec_t)(g_base + TEAM_REC_FN))(block,handle);
}

static void draw_groups(unsigned char* screen, int elite)
{
  g_acle_render = elite && g_acle_visible;
  ((screen_t)(g_base + DRAW_FN))(screen);
  if (g_acle_render) logf_("ACLE: native rows rendered=%d/32",g_acle_render-1);
  g_acle_render = 0;
}

#define ACLE_BOXES 16
static uint32_t g_acle_box_ids[ACLE_MAX];

static int acle_boxes(unsigned char* screen)
{
  if (!cup_mode()) return 0;
  int config = acle_config();
  if (config < 0 || *(int*)(screen + 0xc4) != (int)g_cups[config].cid) return 0;
  int width = g_acle_count == 32 && g_acle_groups == 2 && elite_columns(screen) ? 16 : 4;
  int boxes = g_acle_count / width;
  if (boxes < 1 || boxes > BOXES_MAX) return 0;
  if (acle_field_changed(config)) acle_preview(config);
  static view_t views[BOXES_MAX];
  static uint16_t ids[BOXES_MAX];
  static page_t page;
  span_t* groups = (span_t*)(screen + 0x90);
  span_t* pages = (span_t*)(screen + 0xa8);
  uint32_t cur = *(uint32_t*)(screen + 0xe8);
  uint16_t real = 15;
  if (pages->b && (page_t*)pages->e > (page_t*)pages->b &&
      cur < (uint32_t)((page_t*)pages->e - (page_t*)pages->b)) {
    page_t* p = (page_t*)pages->b + cur;
    if (p->b && p->e > p->b) real = p->b[0];
  }
  for (int k = 0; k < boxes; k++) {
    ids[k] = k ? (uint16_t)(0xff00 + k) : real;
    views[k].id = ids[k];
    for (int i = 0; i < width; i++) g_acle_box_ids[width*k+i] = *(uint32_t*)g_acle_rows[width*k+i];
    views[k].b = &g_acle_box_ids[width*k];
    views[k].e = views[k].cap = views[k].b + width;
  }
  page.b = ids; page.e = page.cap = ids + boxes;
  span_t keep_groups = *groups, keep_pages = *pages;
  groups->b = views; groups->e = groups->cap = views + boxes;
  pages->b = &page; pages->e = pages->cap = &page + 1;
  *(uint32_t*)(screen + 0xe8) = 0;
  draw_groups(screen, 1);
  title_boxes(screen, boxes, g_acle_count);
  *groups = keep_groups; *pages = keep_pages;
  *(uint32_t*)(screen + 0xe8) = cur;
  static int last_boxes;
  if (last_boxes != boxes) logf_("ACLE: %d boxes for %d clubs in %d group(s)", boxes, g_acle_count, g_acle_groups);
  last_boxes = boxes;
  return boxes;
}

static int acl2_boxes(unsigned char* screen)
{
  if (!cup_mode()) return 0;
  int config = acl2_config();
  if (config < 0 || *(int*)(screen + 0xc4) != (int)g_cups[config].cid) return 0;
  if (acle_field_changed(config)) acle_preview(config);
  static view_t views[8];
  static uint16_t ids[8];
  static page_t page;
  for (int k = 0; k < 8; k++) {
    ids[k] = k ? (uint16_t)(0xff00 + k) : 15;
    views[k].id = ids[k];
    for (int i = 0; i < 4; i++) g_acle_box_ids[4*k+i] = *(uint32_t*)g_acle_rows[4*k+i];
    views[k].b = &g_acle_box_ids[4*k];
    views[k].e = views[k].cap = views[k].b + 4;
  }
  page.b = ids; page.e = page.cap = ids + 8;
  span_t* groups = (span_t*)(screen + 0x90);
  span_t* pages = (span_t*)(screen + 0xa8);
  uint32_t cur = *(uint32_t*)(screen + 0xe8);
  span_t keep_groups = *groups, keep_pages = *pages;
  groups->b = views; groups->e = groups->cap = views + 8;
  pages->b = &page; pages->e = pages->cap = &page + 1;
  *(uint32_t*)(screen + 0xe8) = 0;
  draw_groups(screen, 1);
  draw_rows(screen, views, 8, 16);
  title_boxes(screen, 8, 32);
  *groups = keep_groups; *pages = keep_pages;
  *(uint32_t*)(screen + 0xe8) = cur;
  static int said;
  if (!said++) logf_("AFC Two: eight groups of four in the Elite layout");
  return 8;
}

/* Champions and Europa League, Cup mode: the game opens their league-phase draw but never
   asks for the fold; the 36 clubs of the native league row are shown as they came. Draw them
   here, once per field, by writing the same permutation back into the row the screen reads. */
static void league_sort(unsigned char* screen, view_t* g, int cid)
{
  size_t n = (size_t)(g->e - g->b);
  if ((cid != 2 && cid != 3) || n != 36) return;
  int k = cid == 2 ? 0 : 1;
  static uint32_t drawn[2], hash[2];
  uint32_t h = 2166136261u;
  for (size_t i = 0; i < n; i++) h = (h ^ (g->b[i] >> 14)) * 16777619u;
  if (drawn[k] && hash[k] == h) return;
  uint32_t rows[64], seed = GetTickCount() * 2654435761u + (uint32_t)cid;
  memcpy(rows, g->b, n * sizeof rows[0]);
  for (size_t i = n - 1; i > 0; i--) {
    seed = seed * 1664525u + 1013904223u;
    size_t j = (size_t)((seed >> 8) % (i + 1));
    uint32_t t = rows[i]; rows[i] = rows[j]; rows[j] = t;
  }
  memcpy(g->b, rows, n * sizeof rows[0]);
  h = 2166136261u;
  for (size_t i = 0; i < n; i++) h = (h ^ (g->b[i] >> 14)) * 16777619u;
  drawn[k] = 1;
  hash[k] = h;
  logf_("draw: %s League phase sorted, 36 clubs (Cup mode)", cid == 2 ? "Champions" : "Europa");
}

static void league_redraw(unsigned char* screen);
static void draw_again(unsigned char* screen)
{
  if (*(int*)(screen+0xc4)==3172 && fl26_cupmode_draw_turn(screen,1)) return;
  if (*(int*)(screen+0xc4)==1 && cup_mode() && ic_preview(screen)) return;
  if (domestic_reg(*(int*)(screen+0xc4)) && cup_mode()) {
    domestic.reg=0;
    if (domestic_preview(screen)) return;
  }
  league_redraw(screen);
}

static void league_redraw(unsigned char* screen)
{
  if (u15_preview(screen) || domestic_preview(screen) || ic_preview(screen) || pair_preview(screen)) return;
  if (acle_boxes(screen) > 0) return;
  if (acl2_boxes(screen) > 0) return;
  view_t* zones[2];
  int elite = elite_view(screen, zones);
  view_t* g = league_group(screen);
  if (!g && !elite) { ((screen_t)(g_base + DRAW_FN))(screen); return; }
  if (g) league_sort(screen, g, *(int*)(screen + 0xc4));
  static view_t views[BOXES_MAX];
  static uint16_t ids[BOXES_MAX];
  static page_t page;
  int clubs = elite ? 32 : (int)(g->e - g->b);
  if (g && clubs == 36 && league_panel(screen)) {
    draw_groups(screen, 0);
    title_boxes(screen, 1, clubs);
    static int once;
    if (!once++) logf_("draw: one league group, 36 clubs in a single panel");
    return;
  }
  int boxes = (clubs + BOX_ROWS - 1) / BOX_ROWS;
  span_t* groups = (span_t*)(screen + 0x90);
  span_t* pages = (span_t*)(screen + 0xa8);
  uint32_t cur = *(uint32_t*)(screen + 0xe8);
  /* the first id stays the real one: the title method reads the competition from it */
  uint16_t real = ((page_t*)pages->b)[cur].b[0];
  for (int k = 0; k < boxes; k++) {
    ids[k] = k ? (uint16_t)(0xff00 + k) : real;
    views[k].id = ids[k];
    if (elite) {
      views[k].b = zones[k / 4]->b + (k % 4) * BOX_ROWS;
      views[k].e = views[k].cap = views[k].b + BOX_ROWS;
      continue;
    }
    views[k].b = g->b + k * BOX_ROWS;
    views[k].e = views[k].cap = k + 1 < boxes ? views[k].b + BOX_ROWS : g->e;
  }
  page.b = ids; page.e = page.cap = ids + boxes;
  span_t keep_groups = *groups, keep_pages = *pages;
  groups->b = views; groups->e = groups->cap = views + boxes;
  pages->b = &page; pages->e = pages->cap = &page + 1;
  *(uint32_t*)(screen + 0xe8) = 0;
  draw_groups(screen,elite);
  title_boxes(screen, boxes, clubs);
  *groups = keep_groups; *pages = keep_pages;
  *(uint32_t*)(screen + 0xe8) = cur;
  static int said;
  if (!said++) logf_("draw: the league phase of %d clubs shown in %d boxes", clubs, boxes);
}

static page_t* elite_quartets(unsigned char* screen)
{
  if (*(int*)(screen + 0xc4) != 8 || !cup_mode()) return NULL;
  span_t* groups = (span_t*)(screen + 0x90);
  span_t* pages = (span_t*)(screen + 0xa8);
  view_t* g = groups->b;
  page_t* page = pages->b;
  if (!g || (view_t*)groups->e - g != 8 || !page || (page_t*)pages->e - page != 1 ||
      !page->b || page->e - page->b != 8 || !elite_columns(screen)) return NULL;
  for (int i = 0; i < 8; i++)
    if (!g[i].b || g[i].e - g[i].b != 4) return NULL;
  return page;
}

static unsigned league_focus_group(unsigned char* screen)
{
  if (league_panel(screen)) return ((page_t*)((span_t*)(screen + 0xa8))->b)[0].b[0];
  view_t* zones[2];
  if (elite_view(screen, zones)) {
    int box = ((screeni_t)(g_base + FOCUSBOX_FN))(screen);
    if (box >= 0 && box < 2 && elite_columns(screen)) return zones[box]->id;
    if (box >= 0 && box < 8) return zones[box/4]->id;
  }
  page_t* page = elite_quartets(screen);
  if (page) {
    int zone = ((screeni_t)(g_base + FOCUSBOX_FN))(screen);
    int row = ((screeni_t)(g_base + FOCUSROW_FN))(screen);
    if ((unsigned)zone < 2 && (unsigned)row < 16) return page->b[zone * 4 + row / 4];
  }
  if (!league_group(screen)) return ((screenu_t)(g_base + FOCUSGRP_FN))(screen);
  return ((page_t*)((span_t*)(screen + 0xa8))->b)[*(uint32_t*)(screen + 0xe8)].b[0];
}

static int league_focus_row(unsigned char* screen)
{
  int row = ((screeni_t)(g_base + FOCUSROW_FN))(screen);
  if (league_panel(screen)) return row;
  if ((unsigned)row < 16 && elite_quartets(screen)) return row % 4;
  view_t* g = league_group(screen);
  view_t* zones[2];
  if (row >= 0 && elite_view(screen, zones)) {
    int box = ((screeni_t)(g_base + FOCUSBOX_FN))(screen);
    if (elite_columns(screen)) return row;
    if (box >= 0 && box < 8) return (box%4)*4 + row;
  }
  int box = g ? ((screeni_t)(g_base + FOCUSBOX_FN))(screen) : -1;
  if (row < 0 || box < 0) return row;
  int club = box * BOX_ROWS + row, clubs = (int)(g->e - g->b);
  return club < clubs ? club : clubs - 1;
}

static void league_set_focus(unsigned char* screen, int box, int row, char now, float a, float b)
{
  view_t* zones[2];
  if (league_panel(screen)) { box = 0; }
  else if ((unsigned)box < 8 && (unsigned)row < 4 && elite_quartets(screen)) {
    row += (box % 4) * 4;
    box /= 4;
  } else if (box >= 0 && box < 2 && row >= 0 && row < 16 && elite_view(screen, zones) && !elite_columns(screen)) {
    box = box*4 + row/4; row %= 4;
  } else if (row >= 0 && league_group(screen)) { box = row / BOX_ROWS; row %= BOX_ROWS; }
  ((focus_t)(g_base + SETFOCUS_FN))(screen, box, row, now, a, b);
}

static int league_layout(unsigned char* screen)
{
  int c = *(int*)(screen + 0xc4);
  if (!cup_mode()) return c;
  if (c==1 || domestic_reg(c)) return 5;
  int acle = acle_config();
  /* the two-table cups use the league phase's layout: one column of boxes of four that scrolls,
     as the Champions League's 36 do, so all 16 of each table can be reached */
  if (acle >= 0 && c == (int)g_cups[acle].cid) return 3;
  return (c == 2 || c == 174) ? 3 : c;
}

static unsigned league_count(unsigned char* screen)
{
  if (!cup_mode()) return ((screenu_t)(g_base + COUNT_FN))(screen);
  int acle = acle_config();
  if (acle >= 0 && *(int*)(screen + 0xc4) == (int)g_cups[acle].cid) return g_acle_per;
  if (*(int*)(screen + 0xc4) == 174) return 36;
  return ((screenu_t)(g_base + COUNT_FN))(screen);
}

/* all sites or none: a screen half patched would read clubs that are not there */
static int put_league_view(void)
{
  static const struct { uint32_t site, fn; void* ours; } CALLS[] = {
    { 0xb30485, DRAW_FN, (void*)league_redraw }, { 0xb307b0, DRAW_FN, (void*)league_redraw },
    { 0xb30937, DRAW_FN, (void*)league_redraw }, { 0xb3097a, DRAW_FN, (void*)league_redraw },
    { 0xb30a04, DRAW_FN, (void*)draw_again },
    { 0xb308d7, FOCUSGRP_FN, (void*)league_focus_group }, { 0xb30a57, FOCUSGRP_FN, (void*)league_focus_group },
    { 0xb30ab0, FOCUSGRP_FN, (void*)league_focus_group }, { 0xb30b1a, FOCUSGRP_FN, (void*)league_focus_group },
    { 0xb308e4, FOCUSROW_FN, (void*)league_focus_row }, { 0xb30a64, FOCUSROW_FN, (void*)league_focus_row },
    { 0xb30aa2, FOCUSROW_FN, (void*)league_focus_row }, { 0xb30b2d, FOCUSROW_FN, (void*)league_focus_row },
    { 0xb303d5, SETFOCUS_FN, (void*)league_set_focus }, { 0xb305ae, SETFOCUS_FN, (void*)league_set_focus },
  };
  static const unsigned char layout_want[6] = { 0x8b, 0x83, 0xc4, 0x00, 0x00, 0x00 };
  const size_t ncalls = sizeof CALLS / sizeof CALLS[0];
  unsigned char want[sizeof CALLS / sizeof CALLS[0]][5];
  for (size_t i = 0; i < ncalls; i++) {
    int32_t rel = (int32_t)(CALLS[i].fn - (CALLS[i].site + 5));
    want[i][0] = 0xe8;
    memcpy(want[i] + 1, &rel, 4);
    if (memcmp((void*)(g_base + CALLS[i].site), want[i], 5) != 0) return 1;
  }
  unsigned char* layout = (unsigned char*)(g_base + LAYOUT_SITE);
  uint64_t* slot = (uint64_t*)(g_base + COUNT_SLOT);
  if (memcmp(layout, layout_want, sizeof layout_want) != 0 || *slot != g_base + COUNT_FN) return 2;
  unsigned char* stub = NULL;
  for (uintptr_t off = 0x20000000; !stub && off < 0x78000000; off += 0x00400000)
    stub = VirtualAlloc((void*)(g_base + off), 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!stub) return 3;
  stub[0] = 0x48; stub[1] = 0x89; stub[2] = 0xd9;                  /* mov rcx, rbx */
  stub[3] = 0xff; stub[4] = 0x25; memset(stub + 5, 0, 4);          /* jmp league_layout */
  uint64_t fn = (uint64_t)(uintptr_t)league_layout;
  memcpy(stub + 9, &fn, 8);
  FlushInstructionCache(GetCurrentProcess(), stub, 17);
  DWORD old;
  if (!VirtualProtect(layout, sizeof layout_want, PAGE_EXECUTE_READWRITE, &old)) return 4;
  int32_t rel = (int32_t)(stub - (layout + 5));
  layout[0] = 0xe8; memcpy(layout + 1, &rel, 4); layout[5] = 0x90;
  VirtualProtect(layout, sizeof layout_want, old, &old);
  FlushInstructionCache(GetCurrentProcess(), layout, sizeof layout_want);
  if (!VirtualProtect(slot, 8, PAGE_READWRITE, &old)) return 5;
  *slot = (uint64_t)(uintptr_t)league_count;
  VirtualProtect(slot, 8, old, &old);
  for (size_t i = 0; i < ncalls; i++)
    if (put_call(CALLS[i].site, want[i], CALLS[i].ours)) return 6;
  return 0;
}

/* The group screen's ctor hides every box from +0xe0 on (0x140ca55d1: r14d = [rbx+0xe0], then
 * SHOW (box,0,2) for boxes r14d..count-1). For a league phase +0xe0 is 1 (one group of 36), so
 * the boxes the redraw cuts into nine views are already hidden before they are drawn. Start
 * that loop at box 9 for the league-phase competitions (cid 2/3/174) in Cup mode; +0xe0 itself
 * still says one group everywhere else. The cave preserves the volatile registers (six pushes:
 * the stack alignment a call needs is unchanged) and asks league_hide_from for the start. */
#define HIDELOOP_RVA 0xca55d1u
static int league_hide_from(unsigned char* screen)
{
  int cid = *(int*)(screen + 0xc4);
  int e0 = *(int*)(screen + 0xe0);
  int cup = cup_mode();
  int ret = (cup && (cid == 2 || cid == 3 || cid == 174)) ? 9 : e0;
  if (cup && cid==1) ret=5;
  if (cup && cid==1810) ret=5;   /* AFC Challenge League: only its five groups are drawn */
  if (cup && pair_screen(cid)) ret=1;
  if (cup && domestic_reg(cid)) { domestic.reg=0; ret=tree_cup(domestic_reg(cid)) ? 8 : 4; }
  if (cup && league_panel(screen)) ret = 1;
  int acle = acle_config();
  if (cup && acle >= 0 && cid == (int)g_cups[acle].cid) {
    ret = elite_columns(screen) ? 2 : g_acle_count / 4;
  }
  /* A national cup's Select Team fixes the mode's user team; the screen's own draw
     (0x140b302b0) runs on entry only while that field still holds the empty sentinel
     (0xffffffff), as it does for every club cup in Cup mode, and the Euro never drew.
     The draw takes the user's team from the setup list (setup + 0x8c), so restore the
     sentinel for the national group cups (World Cup 27, Euro 33, Copa América 34,
     Asian Cup 35); START's mark reads the setup list when the field is unset. */
  if (cup) {   /* every draw screen of the mode: the Libertadores had the same fault as the Euro and the UEFA cups */
    uint32_t ut = user_team();
    static int nsaid;
    if (nsaid++ < 40) logf_("draw: competition %d user team %#x, setup user %#x", cid, ut, cup_user());
    if (ut != 0xffffffffu) {
      unsigned char* global = *(unsigned char**)(g_base + USER_RVA);
      if (global) *(uint32_t*)(global + USER_TEAM) = 0xffffffffu;
      logf_("draw: competition %d unsettled so its draw runs on entry (its team was %#x)", cid, ut);
    }
  }
  static int said;
  if (said++ < 20) {
    void* root = ((root_t)(g_base + ROOT_FN))(screen);
    int cnt = root ? (int)((screenu_t)(g_base + 0xe5a7b0))(root) : -1;
    logf_("boxes: cid=%d e0=%d cup=%d cnt=%d ret=%d", cid, e0, cup, cnt, ret);
  }
  return ret;
}

static int put_boxes(void)
{
  static const unsigned char want[7] = { 0x44, 0x8b, 0xb3, 0xe0, 0x00, 0x00, 0x00 }; /* mov r14d, [rbx+0xe0] */
  unsigned char* site = (unsigned char*)(g_base + HIDELOOP_RVA);
  if (memcmp(site, want, sizeof want) != 0) return 1;
  unsigned char* cave = NULL;
  for (uintptr_t off = 0x20000000; !cave && off < 0x78000000; off += 0x00400000)
    cave = VirtualAlloc((void*)(g_base + off), 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!cave) return 2;
  unsigned char* c = cave;
  size_t n = 0;
  c[n++] = 0x51; c[n++] = 0x52;                                    /* push rcx, rdx */
  c[n++] = 0x41; c[n++] = 0x50; c[n++] = 0x41; c[n++] = 0x51;      /* push r8, r9 */
  c[n++] = 0x41; c[n++] = 0x52; c[n++] = 0x41; c[n++] = 0x53;      /* push r10, r11 */
  c[n++] = 0x48; c[n++] = 0x8b; c[n++] = 0xcb;                    /* mov rcx, rbx */
  /* call [rip+slot]: the helper sits farther than a rel32 from the cave, as in put_hook */
  size_t call_at = n;
  c[n++] = 0xff; c[n++] = 0x15; size_t call_disp = n; memset(c + n, 0, 4); n += 4;
  c[n++] = 0x44; c[n++] = 0x8b; c[n++] = 0xf0;                    /* mov r14d, eax */
  c[n++] = 0x41; c[n++] = 0x5b; c[n++] = 0x41; c[n++] = 0x5a;      /* pop r11, r10 */
  c[n++] = 0x41; c[n++] = 0x59; c[n++] = 0x41; c[n++] = 0x58;      /* pop r9, r8 */
  c[n++] = 0x5a; c[n++] = 0x59;                                   /* pop rdx, rcx */
  int32_t rel = (int32_t)((uintptr_t)(site + 7) - (uintptr_t)(c + n + 5));
  c[n++] = 0xe9; memcpy(c + n, &rel, 4); n += 4;                  /* jmp back past the mov */
  int32_t slot_disp = (int32_t)(n - (call_at + 6));
  memcpy(c + call_disp, &slot_disp, 4);
  uint64_t fn = (uint64_t)(uintptr_t)(void*)league_hide_from;
  memcpy(c + n, &fn, 8); n += 8;                                  /* the pointer slot the call loads */
  FlushInstructionCache(GetCurrentProcess(), cave, n);
  DWORD old;
  if (!VirtualProtect(site, 7, PAGE_EXECUTE_READWRITE, &old)) return 3;
  rel = (int32_t)((uintptr_t)cave - (uintptr_t)(site + 5));
  site[0] = 0xe9; memcpy(site + 1, &rel, 4); site[5] = 0x90; site[6] = 0x90;
  VirtualProtect(site, 7, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, 7);
  return 0;
}

/* The day placement (0x141350b40) takes each match's round and leg to a day from the date entries
   {day, round, leg} its competition's date function returned. The Euro's third group is regulation
   3113, which the Finalissima's ko also uses, and its date entries are that cup's (rounds 46/47):
   no match of the group found a day, none reached the calendar, and the user's day loop never
   stopped. Hooked right after the match's word is read (0x141350cad): in Cup mode a group of the
   Euro whose entries are not {_, 0, 2} {_, 1, 2} gets the first group's days. */
#define PLACE_RVA 0x1350cadu
#define PLACE_DATES_CALL 0x1350c80u
#define FIXTURE_DATES_FN 0x157f810u
#define PUSH_DATE_FN 0x1586640u

static void place_group_dates(uint16_t reg, void* vec)
{
  if (((reg>=3831 && reg<=3835) || u15_group(reg)>=0) && cup_mode()) {
    for (int j=0;j<5;j++) {
      uint32_t record[3]={62+3*j,j,2};
      ((void (*)(void*,const uint32_t*))(g_base+PUSH_DATE_FN))(vec,record);
    }
    return;
  }
  if (reg==1 && cup_mode() && intercontinental_tick()) {
    for(int i=0;i<5;i++) {
      if(i==2) continue;
      uint32_t record[3]={ic_day(i),ic_kind[i],2};
      ((void (*)(void*,const uint32_t*))(g_base+PUSH_DATE_FN))(vec,record);
    }
    return;
  }
  if (co_count(reg) && cup_mode()) {
    HMODULE h=GetModuleHandleA("fl26swiss.dll");
    typedef int (*dates_fn)(uint16_t,void*,int);
    dates_fn dates=h?(dates_fn)(void*)GetProcAddress(h,"fl26_swiss_co_dates"):NULL;
    uint32_t records[15][3];
    int n=dates?dates(reg,records,15):0;
    for(int i=0;i<n;i++) ((void (*)(void*,const uint32_t*))(g_base+PUSH_DATE_FN))(vec,records[i]);
    if(n) return;
  }
  int world = reg >= 33790 && reg <= 41982 && (reg - 33790) % 1024 == 0;
  if ((reg == 15 || reg == 1039 || reg == 2063 || reg == 16) && cup_mode() && acle_config() >= 0) {
    for (unsigned j = 0; j < (reg == 16 ? 5u : 8u); j++) {
      uint32_t record[3];
      acle_date(1, reg == 16, j, record);
      ((void (*)(void*, const uint32_t*))(g_base + PUSH_DATE_FN))(vec, record);
    }
    return;
  }
  unsigned master = world ? 33790 : reg >= 34824 ? 33800 : 44;
  if ((reg == 33791 || reg == 748 || finalist_count(reg) == 2) && cup_mode()) {
    static const uint32_t betplay[][3] = { {62, 53, 0}, {69, 53, 1} };
    static const uint32_t knockout[][3] = { {194, 46, 2}, {194, 47, 2}, {198, 51, 2}, {202, 52, 2}, {206, 53, 2} };
    static const uint32_t final[][3] = { {62, 53, 2} };
    int two=reg==33791 || (reg>=532 && reg<=538);
    const uint32_t (*records)[3] = two ? betplay : reg == 748 ? knockout : final;
    int n = two ? 2 : reg == 748 ? 5 : 1;
    for (int j = 0; j < n; j++)
      ((void (*)(void*, const uint32_t*))(g_base + PUSH_DATE_FN))(vec, records[j]);
    return;
  }
  unsigned offset = reg - master;
  if ((!world && offset < 1024) || offset > (world ? 8192u : 6144u) || offset % 1024 || !cup_mode()) {
    ((void (*)(uint16_t, void*))(g_base + FIXTURE_DATES_FN))(reg, vec);
    return;
  }
  static const uint32_t dates[3][3] = { {184, 0, 2}, {187, 1, 2}, {190, 2, 2} };
  for (int j = 0; j < 3; j++)
    ((void (*)(void*, const uint32_t*))(g_base + PUSH_DATE_FN))(vec, dates[j]);
  static unsigned seen;
  unsigned bit = !offset ? 1u << 20 : 1u << ((world ? 12 : master == 44 ? 0 : 6) + offset / 1024 - 1);
  if (!(seen & bit)) {
    seen |= bit;
    logf_("dates: group %u at placement, rounds 0..2 on 184/187/190", reg);
  }
}

static void on_place(const unsigned char* comp, const unsigned char* match, unsigned char* vec, uint64_t cnt)
{
  (void)match;
  static unsigned saved[9];
  static int have;
  if (!cup_mode() || !comp || !vec || cnt < 3) return;
  unsigned reg = *(const unsigned short*)comp;
  if (reg < 1065 || reg > 6185 || (reg - 41) % 1024 != 0) return;
  unsigned* v = (unsigned*)vec;
  if (v[1] == 0 && v[2] == 2 && v[4] == 1 && v[5] == 2) { memcpy(saved, v, sizeof saved); have = 1; return; }
  if (!have) return;
  memcpy(v, saved, sizeof saved);
  static int said;
  if (said++ < 3) logf_("dates: Euro group reg %u had another competition's dates; the first group's days used", reg);
}

static int put_place(unsigned char* stub)
{
  static const unsigned char head[7] = { 0x44, 0x8b, 0x5b, 0x04, 0x41, 0x8b, 0xd3 };  /* mov r11d,[rbx+4]; mov edx,r11d */
  unsigned char* site = (unsigned char*)(g_base + PLACE_RVA);
  if (memcmp(site, head, sizeof head) != 0) return 1;
  size_t n = 0;
  stub[n++] = 0x50; stub[n++] = 0x51; stub[n++] = 0x52;                    /* push rax, rcx, rdx */
  stub[n++] = 0x41; stub[n++] = 0x50; stub[n++] = 0x41; stub[n++] = 0x51;  /* push r8, r9 */
  stub[n++] = 0x41; stub[n++] = 0x52; stub[n++] = 0x41; stub[n++] = 0x53;  /* push r10, r11 */
  stub[n++] = 0x4c; stub[n++] = 0x89; stub[n++] = 0xe9;                    /* mov rcx, r13 (the competition) */
  stub[n++] = 0x48; stub[n++] = 0x89; stub[n++] = 0xda;                    /* mov rdx, rbx (the match) */
  stub[n++] = 0x4d; stub[n++] = 0x89; stub[n++] = 0xc8;                    /* mov r8, r9 (the entries) */
  stub[n++] = 0x4d; stub[n++] = 0x89; stub[n++] = 0xd1;                    /* mov r9, r10 (their count) */
  stub[n++] = 0x48; stub[n++] = 0x83; stub[n++] = 0xec; stub[n++] = 0x28;  /* sub rsp, 0x28: 7 pushes, the site is aligned */
  stub[n++] = 0xff; stub[n++] = 0x15;
  size_t call_disp = n; n += 4;
  stub[n++] = 0x48; stub[n++] = 0x83; stub[n++] = 0xc4; stub[n++] = 0x28;  /* add rsp, 0x28 */
  stub[n++] = 0x41; stub[n++] = 0x5b; stub[n++] = 0x41; stub[n++] = 0x5a;
  stub[n++] = 0x41; stub[n++] = 0x59; stub[n++] = 0x41; stub[n++] = 0x58;
  stub[n++] = 0x5a; stub[n++] = 0x59; stub[n++] = 0x58;
  memcpy(stub + n, head, sizeof head); n += sizeof head;
  stub[n++] = 0xff; stub[n++] = 0x25; memset(stub + n, 0, 4); n += 4;
  uint64_t back = (uint64_t)(uintptr_t)(site + sizeof head);
  memcpy(stub + n, &back, 8); n += 8;
  int32_t disp = (int32_t)((stub + n) - (stub + call_disp + 4));
  memcpy(stub + call_disp, &disp, 4);
  uint64_t fn = (uint64_t)(uintptr_t)on_place;
  memcpy(stub + n, &fn, 8); n += 8;
  FlushInstructionCache(GetCurrentProcess(), stub, n);
  int64_t rel = (int64_t)(intptr_t)stub - (int64_t)(intptr_t)(site + 5);
  if (rel > 0x7fffffffLL || rel < -0x80000000LL) return 2;
  DWORD old;
  if (!VirtualProtect(site, sizeof head, PAGE_EXECUTE_READWRITE, &old)) return 3;
  int32_t r32 = (int32_t)rel;
  site[0] = 0xe9; memcpy(site + 1, &r32, 4); site[5] = 0x90; site[6] = 0x90;
  VirtualProtect(site, sizeof head, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, sizeof head);
  return 0;
}

static int put_stopmark(void)
{
  static const hook_t h = { STOP_RVA, "\x48\x83\xec\x28\x48\x8b\x41\x18", 8, (void*)on_stop_mark, "stopmark" };
  unsigned char* stub = NULL;
  for (uintptr_t off = 0x20000000; !stub && off < 0x78000000; off += 0x00400000)
    stub = VirtualAlloc((void*)(g_base + off), 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!stub) return 2;
  return put_hook(stub, &h);
}

/* The group-stage date function (0x141582350, shared by the Euro/World Cup/America/Asia
   cases) appends records whose day is an absolute timestamp of the shipped tournament
   (the Euro's are 2024): in a Cup mode season they fall before the hub and the build
   plays them all, so the day loop never stops. In Cup mode only, relaid on the day of
   the year: the builder lays them in the current cycle as in any other foreign cup. */
#define GDATE_RVA 0x1582350u
static void gdates_fix(uint64_t reg, unsigned char* vec)
{
  (void)reg;
  if (!vec || !cup_mode()) return;
  unsigned char* b = *(unsigned char**)vec;
  unsigned char* e = *(unsigned char**)(vec + 8);
  if (!b || e <= b) return;
  size_t n = (size_t)(e - b) / 12;
  int moved = 0;
  for (size_t i = 0; i < n; i++) {
    uint32_t* d = (uint32_t*)(b + i * 12);
    if (*d > 100000u) { *d = (*d / 86400u) % 365u; moved++; }
  }
  if (moved) {
    static int said;
    if (said++ < 8) logf_("dates: %d group-stage record(s) relaid on days of year in Cup mode", moved);
  }
}

/* Entry trampoline for the group-stage date function (0x141582350), which the builder
   calls directly per group: run its copied head, plant our fixup as the return address
   and jump into its body with the frame untouched; on the way back the fixup relaid the
   records and the original return address goes back in. (Calling the entry from a wrapper
   recursed until the stack overflowed, seen 11/12.) */
static int put_gdates(unsigned char* stub)
{
  static const unsigned char want[5] = { 0x48, 0x89, 0x5c, 0x24, 0x20 };  /* mov [rsp+0x20], rbx */
  unsigned char* site = (unsigned char*)(g_base + GDATE_RVA);
  if (memcmp(site, want, 5)) return 1;
  uint64_t cont = (uint64_t)(uintptr_t)(site + 5);
  /* reg/vec in r12/r13 and the caller's r14 in r15: all preserved by the function, and
     its own r14 save slot keeps the original return address we plant it in */
  size_t n = 0;
  memcpy(stub + n, want, 5); n += 5;                                       /* the head, as the game has it */
  stub[n++] = 0x49; stub[n++] = 0x89; stub[n++] = 0xf5;                    /* mov rbp, r14 (the function preserves rbp; r15 it uses as scratch) */
  stub[n++] = 0x49; stub[n++] = 0x89; stub[n++] = 0xcc;                    /* mov r12, rcx */
  stub[n++] = 0x49; stub[n++] = 0x89; stub[n++] = 0xd5;                    /* mov r13, rdx */
  stub[n++] = 0x4c; stub[n++] = 0x8b; stub[n++] = 0x34; stub[n++] = 0x24;  /* mov r14, [rsp] (return address) */
  uint64_t fixup = (uint64_t)(uintptr_t)(stub + 37);
  stub[n++] = 0x48; stub[n++] = 0xb8; memcpy(stub + n, &fixup, 8); n += 8; /* mov rax, fixup */
  stub[n++] = 0x48; stub[n++] = 0x89; stub[n++] = 0x04; stub[n++] = 0x24;  /* mov [rsp], rax */
  stub[n++] = 0xe9;
  int64_t jrel = (int64_t)cont - (int64_t)(uintptr_t)(stub + n + 4);
  if (jrel > 0x7fffffffLL || jrel < -0x80000000LL) return 2;
  int32_t j32 = (int32_t)jrel;
  memcpy(stub + n, &j32, 4); n += 4;                                       /* jmp orig+5 */
  uint64_t fix = (uint64_t)(uintptr_t)gdates_fix;
  stub[n++] = 0x4c; stub[n++] = 0x89; stub[n++] = 0xe1;                    /* mov rcx, r12 */
  stub[n++] = 0x4c; stub[n++] = 0x89; stub[n++] = 0xea;                    /* mov rdx, r13 */
  stub[n++] = 0x48; stub[n++] = 0xb8; memcpy(stub + n, &fix, 8); n += 8;
  stub[n++] = 0xff; stub[n++] = 0xd0;                                      /* call rax */
  stub[n++] = 0x4c; stub[n++] = 0x89; stub[n++] = 0xf0;                    /* mov rax, r14 (original return) */
  stub[n++] = 0x49; stub[n++] = 0x89; stub[n++] = 0xef;                    /* mov r14, rbp */
  stub[n++] = 0x48; stub[n++] = 0x89; stub[n++] = 0x44; stub[n++] = 0x24; stub[n++] = 0xf8;  /* mov [rsp-8], rax */
  stub[n++] = 0xc3;
  FlushInstructionCache(GetCurrentProcess(), stub, n);
  int64_t rel = (int64_t)(intptr_t)stub - (int64_t)(intptr_t)(site + 5);
  if (rel > 0x7fffffffLL || rel < -0x80000000LL) return 2;
  DWORD old;
  if (!VirtualProtect(site, 5, PAGE_EXECUTE_READWRITE, &old)) return 3;
  int32_t r32 = (int32_t)rel;
  site[0] = 0xe9;
  memcpy(site + 1, &r32, 4);
  VirtualProtect(site, 5, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, 5);
  return 0;
}

static unsigned char* reg_by_id(unsigned char* block, unsigned id)
{
  return block ? ((regbyid_t)(g_base + REGBYID_FN))(block, id) : NULL;
}

/* probe (11/12): the event rows of the Euro's six groups, to see why one never reaches
   the calendar */
static void probe_euro_groups(void)
{
  logf_("probe: day size %u bytes, ids %d a day, day count %u", lay_day_size(), lay_day_ids(), lay_day_count());
  const unsigned char* events = g_ev_cup;
  uint32_t nev = g_ev_ncup;
  static const unsigned short g[6] = { 1065, 2089, 3113, 4137, 5161, 6185 };
  uintptr_t owner = *(uintptr_t*)(g_base + OWNER_RVA);
  unsigned char* block = owner ? *(unsigned char**)(owner + 0x48) : NULL;
  for (int k = 0; k < 6; k++) {
    const unsigned char* row = NULL;
    for (uint32_t i = 0; i < nev; i++)
      if (*(const uint16_t*)(events + (size_t)i * 0x14) == g[k]) { row = events + (size_t)i * 0x14; break; }
    char ev[80];
    size_t q = 0;
    ev[0] = 0;
    if (row) for (int b = 0; b < 0x14 && q < sizeof ev - 4; b++) q += (size_t)snprintf(ev + q, sizeof ev - q, "%02x", row[b]);
    else snprintf(ev, sizeof ev, "sin fila");
    unsigned char* r = block ? ((regbyid_t)(g_base + REGBYID_FN))(block, g[k]) : NULL;
    logf_("probe: group %u event=%s reg=%s slots=%u", g[k], ev,
          r && *(uint16_t*)r == g[k] ? "ok" : "no", r && *(uint16_t*)r == g[k] ? slots_of(r) : 0);
  }
}

/* The group screen sizes its grid from the competition's team count: [block+0x1787ab0]
   >> 2 boxes (a box holds four). The Euro's 24 teams give six; the AFCON (cid 36) and the
   AFC Asian Cup (cid 35) now hold 24 too but the game still counts their old fields, so the
   panel showed three and four boxes with the rest of the groups off screen. This reads the
   same byte and forces six boxes for those two, in Cup mode only. */
#define BOX_SITE 0xca5256u
static int put_group_boxes(void)
{
  unsigned char* site = (unsigned char*)(g_base + BOX_SITE);
  static const unsigned char want[6] = { 0x89, 0x83, 0xe0, 0x00, 0x00, 0x00 };  /* mov [rbx+0xe0], eax */
  if (memcmp(site, want, 6) != 0) {
    logf_("boxes: bytes at %#x are %02x %02x %02x %02x %02x %02x", BOX_SITE,
          site[0], site[1], site[2], site[3], site[4], site[5]);
    return 1;
  }
  unsigned char* cave = NULL;
  for (uintptr_t off = 0x20000000; !cave && off < 0x78000000; off += 0x00400000)
    cave = VirtualAlloc((void*)(g_base + off), 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!cave) return 2;
  size_t n = 0;
  cave[n++] = 0x81; cave[n++] = 0xbb; cave[n++] = 0xc4; cave[n++] = 0x00; cave[n++] = 0x00; cave[n++] = 0x00;
  cave[n++] = 0x23; cave[n++] = 0x00; cave[n++] = 0x00; cave[n++] = 0x00;  /* cmp [rbx+0xc4], 35 */
  cave[n++] = 0x74; cave[n++] = 0x0e;
  cave[n++] = 0x81; cave[n++] = 0xbb; cave[n++] = 0xc4; cave[n++] = 0x00; cave[n++] = 0x00; cave[n++] = 0x00;
  cave[n++] = 0x24; cave[n++] = 0x00; cave[n++] = 0x00; cave[n++] = 0x00;  /* cmp [rbx+0xc4], 36 */
  cave[n++] = 0x75; cave[n++] = 0x07;
  cave[n++] = 0xb8; cave[n++] = 0x06; cave[n++] = 0x00; cave[n++] = 0x00; cave[n++] = 0x00;  /* mov eax, 6 */
  memcpy(cave + n, want, 6); n += 6;                                  /* mov [rbx+0xe0], eax */
  cave[n++] = 0xe9;                                                   /* jmp 0xca525c */
  int64_t back = (int64_t)(intptr_t)(site + 6) - (int64_t)(intptr_t)(cave + n + 4);
  if (back > 0x7fffffffLL || back < -0x80000000LL) return 3;
  int32_t b32 = (int32_t)back;
  memcpy(cave + n, &b32, 4); n += 4;
  FlushInstructionCache(GetCurrentProcess(), cave, n);
  DWORD old;
  if (!VirtualProtect(site, 6, PAGE_EXECUTE_READWRITE, &old)) return 4;
  int32_t rel = (int32_t)((intptr_t)cave - (intptr_t)(site + 5));
  site[0] = 0xe9;
  memcpy(site + 1, &rel, 4);
  site[5] = 0x90;
  VirtualProtect(site, 6, old, &old);
  FlushInstructionCache(GetCurrentProcess(), site, 6);
  return 0;
}

/* The size table of 0x1412f0a60 sets the competition's team count byte, and with it the
   boxes of the group panel: the Euro 24 (six), the AFC Asian Cup 16 (four) and the AFCON
   14 (three and a half). Both now hold 24 senior teams, so their immediates are raised to
   24; the Copa America stays at 16, as its field is. */
#define SIZE_ASIA  0x12f0c5fu
#define SIZE_AFR   0x12f0c7bu
static int put_field_sizes(void)
{
  unsigned char* a = (unsigned char*)(g_base + SIZE_ASIA);
  unsigned char* b = (unsigned char*)(g_base + SIZE_AFR);
  /* c6 83 <disp32> imm8: the displacement is a block offset the caps set may rewrite,
     the opcode and the value are what this patch is about */
  if (a[0] != 0xc6 || a[1] != 0x83 || b[0] != 0xc6 || b[1] != 0x83) {
    logf_("sizes: bytes at %#x: %02x %02x .. %02x; at %#x: %02x %02x .. %02x", SIZE_ASIA, a[0], a[1], a[6], SIZE_AFR, b[0], b[1], b[6]);
    return 1;
  }
  if (a[6] != 0x18 && a[6] != 0x10) return 2;
  if (b[6] != 0x18 && b[6] != 0x0e) return 2;
  DWORD old;
  if (!VirtualProtect(a, 7, PAGE_EXECUTE_READWRITE, &old)) return 3;
  a[6] = 0x18;   /* the AFC Asian Cup's six groups of four */
  VirtualProtect(a, 7, old, &old);
  if (!VirtualProtect(b, 7, PAGE_EXECUTE_READWRITE, &old)) return 4;
  b[6] = 0x18;   /* the AFCON's six groups of four */
  VirtualProtect(b, 7, old, &old);
  FlushInstructionCache(GetCurrentProcess(), a, 7);
  FlushInstructionCache(GetCurrentProcess(), b, 7);
  return 0;
}

static void install_draw(uintptr_t base)
{
  g_base = base;
  g_ncups = read_cups(g_cups);
  unsigned char* page = NULL;
  for (uintptr_t off = 0x20000000; !page && off < 0x78000000; off += 0x00400000)
    page = VirtualAlloc((void*)(base + off), 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
  if (!page || g_ncups <= 0) { logf_("draw: not installed"); return; }
  int bad = 0;
  for (size_t i = 0; i < sizeof HOOKS / sizeof HOOKS[0]; i++)
    if (put_hook(page + i * 0x80, &HOOKS[i])) { bad++; logf_("draw: %s at %#x is not as expected", HOOKS[i].name, HOOKS[i].rva); }
  if (!bad) logf_("draw: installed for %d cup(s)", g_ncups);
  static const unsigned char date_call[] = { 0xe8, 0x8b, 0xeb, 0x22, 0x00 };
  if (memcmp((void*)(base + PUSH_DATE_FN), "\x48\x89\x5c\x24\x08\x57\x48\x83\xec\x20\x48\x8b\xd9\x48\x8b\xfa", 16) ||
      put_call(PLACE_DATES_CALL, date_call, (void*)place_group_dates))
    logf_("dates: unexpected placement code; national group dates unchanged");
  else logf_("dates: AFCON/AFC single-leg group dates installed at placement");
  static const unsigned char ko_call[] = { 0xe8, 0x82, 0x87, 0x04, 0x00 };
  logf_("FIFA: seeded knockout dispatch status=%d", put_call(0x13ac269, ko_call, (void*)build_knockout));
  static const unsigned char bracket_call[] = { 0xe8, 0x03, 0xc1, 0xfa, 0xff };
  if (put_call(0xb33558u, bracket_call, (void*)bracket_pick))
    logf_("draw: FA Cup bracket call not found");
  else logf_("draw: FA Cup bracket ready");
  static const unsigned char add_club[]={0xe8,0xad,0xa4,0xff,0xff};
  g_register_extra=!put_call(0x126bfdeu,add_club,(void*)register_club);
  static const unsigned char store_call[]={0xe8,0x4e,0xe0,0x25,0x00};
  int store_status=put_call(0x126bfedu,store_call,(void*)assign_store);
  int pick_status=put_assign_pick((void*)assign_pick);
  g_wide_ready=!store_status && !pick_status;
  logf_("wide: ASSIGN %u slots, store=%d picker=%d",WIDE_SLOTS,store_status,pick_status);
  if (!g_wide_ready)
    logf_("big: the ASSIGN picker call at %#x is not as expected; more than 48 clubs stay out", 0x126bf9eu);
  else logf_("big: ASSIGN registers the whole cup (the picker call is served from the list)");
  static const unsigned char reset_call[] = { 0xe8, 0x0d, 0x35, 0x26, 0x00 };
  if (put_call(RESET_SLOTS_CALL, reset_call, (void*)reset_draw_slots))
    logf_("draw: the slot reset at %#x is not as expected; native registration unchanged", RESET_SLOTS_CALL);
  else logf_("draw: two-club knockout finals use native team registration in Cup mode");
  logf_("dates: the group-stage date hook is off (it crashed on 11/12); the Euro keeps the game's days");
  {
    unsigned char* pstub = NULL;
    for (uintptr_t off = 0x20000000; !pstub && off < 0x78000000; off += 0x00400000)
      pstub = VirtualAlloc((void*)(g_base + off), 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    int pe = pstub ? put_place(pstub) : 9;
    logf_("dates: %s", pe ? "the day placement at 0x1350cad is not as expected; the Euro's third group keeps its dates"
                          : "the Euro's groups all take the first group's days when their own entries are another cup's");
  }
  probe_euro_groups();
  read_cupbig();
  read_nations();
  int e = put_tlist(page + 0x100, TLIST_CALL), e2 = put_tlist(page + 0x100, TLIST_CALL2);
  if (e || e2) logf_("big: the team list calls at %#x/%#x are not as expected (%d/%d); no cup of more than 48 clubs, no user mark",
                     TLIST_CALL2, TLIST_CALL, e2, e);
  else if (g_nbig) logf_("big: %d cup(s) of fl26cupbig.txt can hold up to %d clubs, when fl26swiss's kcup takes them", g_nbig, BIG_MAX);
  install_dates(base, page + 0x400, 0xc00);
  int typed = 0;
  for (int i = 0; i < g_ncups; i++) typed += g_cups[i].cid && like_screen(&g_cups[i]);
  if (!typed) logf_("draw: no cup line names its cid; the draw screen stays the game's");
  else if (put_type(page + 0x200)) logf_("draw: the type check at %#x is not as expected; no draw screen", TYPE_RVA);
  else logf_("draw: %d cup(s) open the draw screen", typed);
  read_cupconf();
  if (!g_nconf) logf_("pots: no cup of fl26cupconf.txt has a slot list; the pots stay the game's");
  else if (put_potsrc(page + 0x300)) logf_("pots: the slot list at %#x is not as expected; the pots stay the game's", POTSRC_RVA);
  else logf_("pots: %d cup(s) draw from their filter's slots only", g_nconf);
  static const unsigned char skip[5] = { 0xe8, 0x23, 0x6a, 0x76, 0xfe };
  static const unsigned char page_call[5] = { 0xe8, 0x9c, 0x33, 0xa1, 0x00 };
  int kept = put_call(SKIP_CALL, skip, (void*)keep_league_draw);
  if (kept) logf_("draw: the screen's end at %#x is not as expected (%d); the league phase draw stays skipped", SKIP_CALL, kept);
  else logf_("draw: Champions and Europa League show their draw in Cup mode");
  static const unsigned char page_call2[5] = { 0xe8, 0xd3, 0x31, 0xa1, 0x00 };
  int paged2 = put_call(PAGE2_CALL, page_call2, (void*)page_groups);
  if (paged2) logf_("draw: the groups page at %#x is not as expected (%d); the AFCON keeps its native pages", PAGE2_CALL, paged2);
  else logf_("draw: the AFCON (cid 36) builds its pages as the Euro's in Cup mode");
  int paged = put_call(PAGE_CALL, page_call, (void*)first_page);
  if (paged) logf_("draw: the page list at %#x is not as expected (%d); Europa and Conference keep their ties", PAGE_CALL, paged);
  else logf_("draw: Europa and Conference League draw their league phase only in Cup mode");
  static const unsigned char lookup[] = {0xe8,0xd7,0xb8,0x98,0x00};
  logf_("ACLE: native row lookup status=%d", put_call(0xb311a4, lookup, (void*)acle_draw_record));
  int viewed = put_league_view();
  if (!viewed) draw_controls();
  if (viewed) logf_("draw: the screen is not as expected (%d); the league phase shows one box", viewed);
  else logf_("draw: the league phase shows all its clubs in Cup mode");
  int fsz = put_field_sizes();
  if (fsz) logf_("sizes: the team-count table at %#x/%#x is not as expected (%d)", SIZE_ASIA, SIZE_AFR, fsz);
  else logf_("sizes: the AFC Asian Cup and the AFCON keep their native field (16)");
  /* the grid count is the game's again: with the native 16-team field the AFC Asian Cup has
     four groups, and forcing six left two empty boxes on the draw screen */
  int boxed = put_boxes();
  if (boxed) logf_("draw: the box hide loop at %#x is not as expected (%d); the league phase boxes stay hidden", HIDELOOP_RVA, boxed);
  else logf_("draw: the league phase hides its boxes only from box 9 in Cup mode");
  int stopped = put_stopmark();
  if (stopped) logf_("user: the day-loop check at %#x is not as expected (%d); the user's club is marked at START only", STOP_RVA, stopped);
  else logf_("user: the user's club is also marked when its season record appears");
}

__declspec(dllexport) int fl26_cupmode_install(const char* dir)
{
  uintptr_t base = (uintptr_t)GetModuleHandleW(NULL);
  int status = fl26_cupmode_install_at(base, dir);
  if (status == 0) {
    install_draw(base);
  }
  return status;
}

/* the test hands a copy of the pieces the draw reads */
__declspec(dllexport) void fl26_cupmode_draw_at(uintptr_t base, const char* dir)
{
  snprintf(g_dir, sizeof g_dir, "%s", dir);
  install_draw(base);
}
